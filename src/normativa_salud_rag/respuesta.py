"""Respuesta con cita verificada y vigencia (PRD §6.5–6.7).

Reparto de responsabilidades:
- El modelo de lenguaje solo redacta y elige la frase que respalda la respuesta.
- El código comprueba que esa frase esté en el artículo (`cita in chunk`, ≥ 8 palabras). Sin cita
  verificable no se muestra respuesta.
- La vigencia la pone el código desde la lista de normas, nunca el modelo.
- Si un artículo encontrado es de una norma derogada, se sigue la cadena `derogada_por` hasta la
  norma que rige y se suman sus mejores artículos al contexto. Así la respuesta puede apoyarse en
  la norma vigente aunque la búsqueda haya puesto arriba la derogada.
- Si el mejor puntaje del releedor está debajo del umbral, ni se llama al modelo: no hay respuesta.
"""

import json
import re
import time
import unicodedata
from dataclasses import dataclass, field, replace
from typing import Literal

from normativa_salud_rag.corpus import normas_nombradas
from normativa_salud_rag.indice import Indice, Resultado
from normativa_salud_rag.llm import LLM
from normativa_salud_rag.modelos import Chunk, Norma

VERSION_PROMPT = "respuesta-v2"  # v2: una cita por cada dato (tarea 13)
# Menor puntaje del releedor con respuesta en dev (0,033), redondeado hacia abajo. Ver log 07.
UMBRAL_ABSTENCION = 0.03
MIN_PALABRAS_CITA = 8
K_CONTEXTO = 5
K_REEMPLAZO = 3
MAX_CONTEXTO = 8

Estado = Literal["responde", "sin_respuesta", "sin_cita"]

SISTEMA = """Sos un asistente que responde preguntas sobre normativa sanitaria argentina usando \
SOLO los fragmentos de normas que se te dan. Reglas:

1. Respondé en español, en 1 a 3 oraciones. No interpretes casos particulares ni des \
asesoramiento legal: decí lo que dice la norma.
2. Cada dato de la respuesta (plazo, cantidad, requisito, excepción, organismo) tiene que estar \
en una cita textual. Una cita es una frase copiada exacta del fragmento, de al menos 8 palabras \
seguidas, sin cambiar ninguna palabra, sin resumirla y sin puntos suspensivos, con el fragmento \
de donde sale ("c1", "c2"…). Usá una cita por dato si están en frases distintas. Si un dato no \
lo podés respaldar con una cita así, no lo pongas en la respuesta.
3. Los fragmentos marcados DEROGADA ya no rigen. Si un fragmento vigente responde, usá ese. Si \
solo una norma derogada trata el tema, decilo en la respuesta.
4. Si ningún fragmento responde la pregunta, no la respondas con conocimiento propio: devolvé \
sin_respuesta.

Devolvé solo un objeto JSON, con una de estas dos formas:
{"sin_respuesta": false, "respuesta": "...", "citas": [{"fuente": "c1", "texto": "..."}]}
{"sin_respuesta": true, "motivo": "..."}"""


@dataclass
class Cita:
    fuente: str
    texto: str
    chunk_id: str | None
    valida: bool
    motivo: str = ""


@dataclass
class Respuesta:
    pregunta: str
    estado: Estado
    texto: str = ""
    citas: list[Cita] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    contexto: list[Resultado] = field(default_factory=list)
    motivo: str = ""
    modelo: str = ""
    desde_cache: bool = False
    segundos: float = 0.0
    # Respondida con la lista de normas, sin modelo (preguntas de vigencia). Sus citas las arma el
    # código: no cuentan en la métrica de citas del modelo ni en los tiempos.
    por_datos: bool = False

    @property
    def citas_validas(self) -> list[Cita]:
        return [c for c in self.citas if c.valida]


# --- verificación de la cita ---

_COMILLAS = str.maketrans({"“": '"', "”": '"', "«": '"', "»": '"', "‘": "'", "’": "'"})


def normalizar(texto: str) -> str:
    """Iguala espacios, comillas y mayúsculas: la cita tiene que ser literal en todo lo demás."""
    t = unicodedata.normalize("NFC", texto).translate(_COMILLAS)
    return " ".join(t.split()).casefold()


def verificar_cita(cita: str, texto_chunk: str) -> tuple[bool, str]:
    limpia = normalizar(cita).strip(" \"'.,;:")
    if "..." in limpia or "…" in limpia:
        return False, "tiene puntos suspensivos"
    if len(limpia.split()) < MIN_PALABRAS_CITA:
        return False, f"menos de {MIN_PALABRAS_CITA} palabras"
    # Se comparan las letras sin espacios: la fuente oficial tiene erratas como "sicotrópicasy"
    # (falta un espacio), y copiarlas corregidas no cambia lo que dice la norma.
    if limpia.replace(" ", "") not in normalizar(texto_chunk).replace(" ", ""):
        return False, "no está en el artículo"
    return True, ""


def verificar_en_contexto(fuente: str, texto: str, contexto: list[Resultado]) -> Cita:
    """Busca la cita primero en el fragmento que indicó el modelo y después en los demás.

    Si la frase es literal pero el modelo indicó otro fragmento, la cita vale y queda asignada al
    artículo donde está de verdad: lo que se muestra es siempre ese artículo.
    """
    m = re.fullmatch(r"c(\d+)", fuente)
    indicado = int(m.group(1)) - 1 if m and 1 <= int(m.group(1)) <= len(contexto) else None
    orden = ([indicado] if indicado is not None else []) + [
        i for i in range(len(contexto)) if i != indicado
    ]
    motivo = "fuente inexistente" if indicado is None else ""
    for i in orden:
        valida, por_que = verificar_cita(texto, contexto[i].chunk.texto)
        if valida:
            nota = "" if i == indicado else f"estaba en c{i + 1}, no en {fuente}"
            return Cita(fuente, texto, contexto[i].chunk.chunk_id, True, nota)
        if i == indicado:
            motivo = por_que
    return Cita(fuente, texto, None, False, motivo or "no está en ningún fragmento")


# --- datos sin cita: números de la respuesta que ninguna cita válida respalda ---

_REFERENCIAS = [
    # nombres de normas: "Disposición ANMAT 4616/2019", "Ley 17.565", "Decreto 150/92"
    re.compile(
        r"\b(?:ley|decreto|disposici[oó]n|disp|resoluci[oó]n|res)\b\.?[^\d\n]{0,25}[\d.]+(?:/\d{2,4})?",
        re.IGNORECASE,
    ),
    # artículos, incisos y anexos: "Art. 5", "artículo 21 bis", "inciso 3"
    re.compile(r"\b(?:art(?:[íi]culo)?s?|inc(?:iso)?s?|anexos?)\b\.?\s*[\dIVX]+", re.IGNORECASE),
    re.compile(r"\d+/\d{2,4}"),  # "4616/2019"
]
_NUMERO = re.compile(r"\d+(?:\.\d{3})*")


def _numeros(texto: str) -> set[str]:
    return {m.group(0).replace(".", "") for m in _NUMERO.finditer(texto)}


def datos_sin_cita(r: Respuesta) -> list[str]:
    """Números de la respuesta (plazos, cantidades) que no aparecen en ninguna cita válida.

    Es una aproximación barata y determinista a "afirmación sin respaldo": no ve datos escritos
    con palabras, pero un número que no está en lo citado no se puede comprobar leyendo la cita.
    Los nombres de normas y de artículos no cuentan como datos.
    """
    texto = r.texto
    for patron in _REFERENCIAS:
        texto = patron.sub(" ", texto)
    citado = (
        set().union(*(_numeros(c.texto) for c in r.citas_validas)) if r.citas_validas else set()
    )
    vistos = dict.fromkeys(m.group(0).replace(".", "") for m in _NUMERO.finditer(texto))
    return [n for n in vistos if n not in citado]


# --- vigencia, decidida por el código ---


def norma_que_rige(id_norma: str, normas: dict[str, Norma]) -> str | None:
    """Sigue `derogada_por` hasta una norma que no esté derogada (o que no esté en el corpus)."""
    actual, vistos = id_norma, set()
    while actual in normas and normas[actual].vigencia.estado == "derogada":
        siguiente = normas[actual].vigencia.derogada_por
        if not siguiente or siguiente in vistos:
            return None
        vistos.add(actual)
        actual = siguiente
    return actual if actual != id_norma else None


def etiqueta_vigencia(n: Norma | None, normas: dict[str, Norma]) -> str:
    if n is None:
        return "vigencia sin verificar"
    v = n.vigencia
    if v.estado == "derogada":
        rige = norma_que_rige(n.id, normas)
        por = normas[v.derogada_por].nombre if v.derogada_por in normas else v.derogada_por
        texto = f"DEROGADA por {por}" if por else "DEROGADA"
        if rige and rige != v.derogada_por and rige in normas:
            texto += f"; hoy rige {normas[rige].nombre}"
        return texto
    if v.estado == "modificada":
        return "vigente con modificaciones"
    if v.estado == "vigente":
        return "vigente"
    return "vigencia sin verificar"


def aviso_vigencia(n: Norma | None, normas: dict[str, Norma]) -> str:
    if n is None:
        return "La norma citada no está en la lista verificada: su vigencia no se conoce."
    v = n.vigencia
    if v.estado == "derogada":
        return f"⚠ {n.nombre} está {etiqueta_vigencia(n, normas)}. Lo citado no es norma vigente."
    if v.estado == "modificada":
        cambios = ", ".join(v.modificada_por) or "normas posteriores"
        base = f"{n.nombre} fue modificada (por {cambios})."
        if n.texto == "actualizado":
            return base + " Se cita el texto actualizado publicado en Infoleg."
        return base + " Se cita el texto original: el artículo puede haber cambiado."
    if v.estado == "vigente":
        fecha = f" (verificado el {v.verificado.isoformat()})" if v.verificado else ""
        return f"{n.nombre} está vigente{fecha}."
    return f"{n.nombre}: vigencia sin verificar. No se presenta como vigente."


# --- preguntas sobre la vigencia de una norma: se responden con los datos, sin modelo ---

RE_PREGUNTA_VIGENCIA = re.compile(r"vigen|derog|en vigor|sigue rigiendo", re.IGNORECASE)
RE_DEROGA = re.compile(r"der[oó]g", re.IGNORECASE)


def norma_consultada(pregunta: str, normas: dict[str, Norma]) -> Norma | None:
    """La norma por cuya vigencia se pregunta, o None.

    Hace falta una palabra de vigencia ("vigente", "derogada", "en vigor") y exactamente una norma
    nombrada. Si nombra dos o más, la pregunta es otra cosa y la resuelve la búsqueda.
    """
    if not RE_PREGUNTA_VIGENCIA.search(pregunta):
        return None
    nombradas = normas_nombradas(pregunta, normas, sueltos=True)
    return normas[nombradas[0]] if len(nombradas) == 1 else None


def articulo_que_deroga(derogada: Norma, por: str, chunks: list[Chunk]) -> Chunk | None:
    """El artículo de la norma `por` que dice "Derógase la <derogada>"."""
    for c in chunks:
        if (
            c.id_norma == por
            and RE_DEROGA.search(c.texto)
            and normas_nombradas(c.texto, {derogada.id: derogada})
        ):
            return c
    return None


def responder_vigencia(
    pregunta: str, n: Norma, normas: dict[str, Norma], chunks: list[Chunk]
) -> Respuesta:
    v = n.vigencia

    def nombre(i: str) -> str:
        return normas[i].nombre if i in normas else i

    r = Respuesta(pregunta, "responde", por_datos=True)
    if v.estado == "desconocida":
        r.estado, r.motivo = "sin_respuesta", f"la vigencia de la {n.nombre} no está verificada"
        return r
    if v.estado == "vigente":
        fecha = f" (verificado el {v.verificado.isoformat()})" if v.verificado else ""
        r.texto = f"Sí. La {n.nombre} está vigente según la fuente oficial{fecha}."
    elif v.estado == "modificada":
        cambios = ", ".join(v.modificada_por) or "normas posteriores"
        r.texto = f"Sí, con modificaciones. La {n.nombre} sigue vigente, pero fue modificada por {cambios}."
    else:
        partes, actual, vistos = [], n, set()
        while actual.vigencia.estado == "derogada" and actual.vigencia.derogada_por:
            por = actual.vigencia.derogada_por
            if por in vistos:
                break
            vistos.add(por)
            if actual is n:
                partes.append(f"No. La {n.nombre} fue derogada por la {nombre(por)}")
            else:
                partes.append(f"La {actual.nombre} también fue derogada, por la {nombre(por)}")
            articulo = articulo_que_deroga(actual, por, chunks)
            if articulo is not None:
                valida, motivo = verificar_cita(articulo.texto, articulo.texto)
                r.citas.append(
                    Cita(articulo.chunk_id, articulo.texto, articulo.chunk_id, valida, motivo)
                )
                r.contexto.append(Resultado(len(r.contexto) + 1, articulo, 1.0))
            if por not in normas:
                break
            actual = normas[por]
        rige = norma_que_rige(n.id, normas)
        if rige and rige == por:
            final = ", que es la que rige hoy."
        else:
            final = f". Hoy rige la {nombre(rige)}." if rige else "."
        r.texto = ". ".join(partes) + final
    r.texto += f" Texto oficial: {n.url}"
    # Avisos de las normas citadas, como en cualquier respuesta; sin citas, el de la consultada.
    citadas = [c.chunk_id.split(":")[0] for c in r.citas_validas]
    ids = dict.fromkeys(citadas or [n.id])
    r.avisos = [aviso_vigencia(normas.get(i), normas) for i in ids]
    return r


# --- armado del contexto ---


def armar_contexto(
    pregunta: str,
    resultados: list[Resultado],
    normas: dict[str, Norma],
    indice: Indice,
    maximo: int = MAX_CONTEXTO,
) -> list[Resultado]:
    """Los encontrados, más los mejores artículos de la norma que reemplazó a cada derogada.

    Orden: primero lo que no está derogado (por puntaje), al final lo derogado.
    """
    presentes = {r.chunk.chunk_id for r in resultados}
    extra: list[Resultado] = []
    derogadas = dict.fromkeys(
        r.chunk.id_norma
        for r in resultados
        if r.chunk.id_norma in normas and normas[r.chunk.id_norma].vigencia.estado == "derogada"
    )
    for id_norma in derogadas:
        rige = norma_que_rige(id_norma, normas)
        if not rige:
            continue
        for r in indice.buscar_en_norma(pregunta, rige, k=K_REEMPLAZO):
            if r.chunk.chunk_id not in presentes:
                presentes.add(r.chunk.chunk_id)
                extra.append(r)

    def derogado(r: Resultado) -> bool:
        n = normas.get(r.chunk.id_norma)
        return n is not None and n.vigencia.estado == "derogada"

    vigentes = sorted(
        (r for r in [*resultados, *extra] if not derogado(r)), key=lambda r: -r.puntaje
    )
    viejos = [r for r in resultados if derogado(r)]
    return (vigentes + viejos)[:maximo]


# Fin de frase: salto de línea, o punto / punto y coma seguido de mayúscula. No corta en "Art. 4"
# ni en "N° 70/2023 B.O. 21/12/2023", porque ahí sigue un número.
_FIN_DE_FRASE = re.compile(r"\n+|(?<=[.;])\s+(?=[A-ZÁÉÍÓÚÑ¿(])")


def en_frases(contexto: list[Resultado]) -> list[Resultado]:
    """Cada artículo partido en sus frases, una por fragmento, con el mismo `chunk_id`.

    Un artículo puede traer reglas distintas para casos distintos (Ley 17.565 art. 4: cambiar las
    prestaciones pide autorización; cambiar el nombre, solo aviso). En frases separadas el modelo
    las ve como dos reglas. La cita se sigue asignando al artículo entero.
    """
    salida: list[Resultado] = []
    for r in contexto:
        frases = [f.strip() for f in _FIN_DE_FRASE.split(r.chunk.texto) if f.strip()]
        if len(frases) < 2:
            salida.append(r)
            continue
        for j, f in enumerate(frases, start=1):
            parte = r.chunk.model_copy(update={"texto": f, "ruta": f"{r.chunk.ruta}, frase {j}"})
            salida.append(replace(r, chunk=parte))
    return salida


def mensaje_usuario(pregunta: str, contexto: list[Resultado], normas: dict[str, Norma]) -> str:
    bloques = []
    for i, r in enumerate(contexto, start=1):
        n = normas.get(r.chunk.id_norma)
        bloques.append(f"[c{i}] {r.chunk.ruta} ({etiqueta_vigencia(n, normas)})\n{r.chunk.texto}")
    return f"Pregunta: {pregunta}\n\nFragmentos:\n\n" + "\n\n".join(bloques)


# --- lectura de la salida del modelo ---


def leer_json(texto: str) -> dict | None:
    sin_cercos = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
    try:
        datos = json.loads(sin_cercos)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", sin_cercos, re.DOTALL)
        if not m:
            return None
        try:
            datos = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
    return datos if isinstance(datos, dict) else None


class Asistente:
    def __init__(
        self,
        indice: Indice,
        normas: dict[str, Norma],
        llm: LLM,
        umbral: float = UMBRAL_ABSTENCION,
        sistema: str = SISTEMA,
        k_contexto: int = K_CONTEXTO,
        max_contexto: int = MAX_CONTEXTO,
        frases: bool = False,
    ):
        self.indice = indice
        self.normas = normas
        self.llm = llm
        self.umbral = umbral
        self.sistema = sistema
        self.k_contexto = k_contexto
        self.max_contexto = max_contexto
        self.frases = frases

    def responder(self, pregunta: str) -> Respuesta:
        inicio = time.perf_counter()
        r = self._responder(pregunta)
        r.segundos = time.perf_counter() - inicio
        return r

    def _responder(self, pregunta: str) -> Respuesta:
        consultada = norma_consultada(pregunta, self.normas)
        if consultada is not None and consultada.vigencia.estado != "desconocida":
            return responder_vigencia(pregunta, consultada, self.normas, self.indice.chunks)
        encontrados = self.indice.buscar(pregunta, modo="rerank", k=self.k_contexto)
        if not encontrados or max(r.puntaje for r in encontrados) < self.umbral:
            return Respuesta(
                pregunta,
                "sin_respuesta",
                contexto=encontrados,
                motivo="ningún artículo se parece lo suficiente a la pregunta",
            )
        contexto = armar_contexto(
            pregunta, encontrados, self.normas, self.indice, self.max_contexto
        )
        # Lo que ve el modelo; la respuesta guarda y muestra los artículos enteros.
        mostrado = en_frases(contexto) if self.frases else contexto
        completado = self.llm.completar(
            self.sistema, mensaje_usuario(pregunta, mostrado, self.normas)
        )
        base = Respuesta(
            pregunta,
            "sin_respuesta",
            contexto=contexto,
            modelo=completado.modelo,
            desde_cache=completado.desde_cache,
        )
        datos = leer_json(completado.texto)
        if datos is None:
            base.estado, base.motivo = "sin_cita", "el modelo no devolvió JSON válido"
            return base
        if datos.get("sin_respuesta") is True:
            base.motivo = str(datos.get("motivo", "el modelo no encontró la respuesta"))
            return base

        base.texto = str(datos.get("respuesta", "")).strip()
        for c in datos.get("citas") or []:
            if not isinstance(c, dict):
                continue
            fuente, texto = str(c.get("fuente", "")).strip(" []"), str(c.get("texto", ""))
            base.citas.append(verificar_en_contexto(fuente, texto, mostrado))

        if not base.texto or not base.citas_validas:
            base.estado, base.motivo = "sin_cita", "ninguna cita se pudo verificar en el artículo"
            return base
        base.estado = "responde"
        norma_de = {r.chunk.chunk_id: r.chunk.id_norma for r in contexto}
        ids_normas = dict.fromkeys(norma_de[c.chunk_id] for c in base.citas_validas)
        base.avisos = [aviso_vigencia(self.normas.get(i), self.normas) for i in ids_normas]
        return base
