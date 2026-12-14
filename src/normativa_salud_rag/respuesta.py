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
from dataclasses import dataclass, field
from typing import Literal

from normativa_salud_rag.indice import Indice, Resultado
from normativa_salud_rag.llm import LLM
from normativa_salud_rag.modelos import Norma

VERSION_PROMPT = "respuesta-v1"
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
2. Respaldá la respuesta con al menos una cita textual: copiá del fragmento una frase exacta de \
al menos 8 palabras seguidas, sin cambiar ninguna palabra, sin resumirla y sin puntos \
suspensivos, e indicá de qué fragmento es ("c1", "c2"…).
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


# --- armado del contexto ---


def armar_contexto(
    pregunta: str, resultados: list[Resultado], normas: dict[str, Norma], indice: Indice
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
    return (vigentes + viejos)[:MAX_CONTEXTO]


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
    ):
        self.indice = indice
        self.normas = normas
        self.llm = llm
        self.umbral = umbral

    def responder(self, pregunta: str) -> Respuesta:
        inicio = time.perf_counter()
        r = self._responder(pregunta)
        r.segundos = time.perf_counter() - inicio
        return r

    def _responder(self, pregunta: str) -> Respuesta:
        encontrados = self.indice.buscar(pregunta, modo="rerank", k=K_CONTEXTO)
        if not encontrados or max(r.puntaje for r in encontrados) < self.umbral:
            return Respuesta(
                pregunta,
                "sin_respuesta",
                contexto=encontrados,
                motivo="ningún artículo se parece lo suficiente a la pregunta",
            )
        contexto = armar_contexto(pregunta, encontrados, self.normas, self.indice)
        completado = self.llm.completar(SISTEMA, mensaje_usuario(pregunta, contexto, self.normas))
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
            base.citas.append(verificar_en_contexto(fuente, texto, contexto))

        if not base.texto or not base.citas_validas:
            base.estado, base.motivo = "sin_cita", "ninguna cita se pudo verificar en el artículo"
            return base
        base.estado = "responde"
        norma_de = {r.chunk.chunk_id: r.chunk.id_norma for r in contexto}
        ids_normas = dict.fromkeys(norma_de[c.chunk_id] for c in base.citas_validas)
        base.avisos = [aviso_vigencia(self.normas.get(i), self.normas) for i in ids_normas]
        return base
