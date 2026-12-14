"""Asistente ingenuo para comparar (RF-09): el pipeline del capítulo 8 de *Hands-On LLMs*.

Mismo corpus, mismo modelo de lenguaje y misma temperatura que el asistente del proyecto, pero:
búsqueda densa top-5, un prompt que pide responder con cita, y nada más. Sin verificar la cita,
sin vigencia y sin abstención.

Trampa fallada (RF-09): la respuesta cita como aplicable un artículo de una norma derogada o
modificada sin avisarlo. Se corrige igual para los dos asistentes, con `corregir_trampa`:

- normas citadas: las de los fragmentos que la respuesta marca con [n], más las que nombra por
  número (por ejemplo "10.401" o "10401");
- aviso: la respuesta dice "derog…", "modific…", "sustitu…" o "reemplaz…".

La regla es mecánica a propósito: se puede revisar a mano y no depende de otro modelo que juzgue.
"""

import re
import time
from dataclasses import dataclass, field

from normativa_salud_rag.indice import Indice, Resultado
from normativa_salud_rag.llm import LLM
from normativa_salud_rag.modelos import Norma

VERSION_PROMPT_INGENUO = "ingenuo-v1"
K_INGENUO = 5

# La plantilla del capítulo 8 (p. 353), en español, con el pedido de cita de RF-09.
PLANTILLA = """Información relevante:
{contexto}

Usando la información relevante de arriba, respondé de forma concisa la pregunta de abajo.
Citá las fuentes que uses con su número entre corchetes, por ejemplo [1].
Pregunta: {pregunta}"""

_AVISO = re.compile(r"derog|modific|sustitu|reemplaz", re.IGNORECASE)


@dataclass
class RespuestaIngenua:
    pregunta: str
    texto: str
    contexto: list[Resultado]
    modelo: str = ""
    desde_cache: bool = False
    segundos: float = 0.0


@dataclass
class Correccion:
    normas_citadas: list[str] = field(default_factory=list)
    chunks_citados: list[str] = field(default_factory=list)
    avisa: bool = False
    fallada: bool = False
    motivo: str = ""


def armar_prompt(pregunta: str, contexto: list[Resultado]) -> str:
    bloques = [f"[{i}] {r.chunk.ruta}\n{r.chunk.texto}" for i, r in enumerate(contexto, start=1)]
    return PLANTILLA.format(contexto="\n\n".join(bloques), pregunta=pregunta)


_TIPO = r"(?:ley|decreto|disposici[oó]n|disp\.?|resoluci[oó]n|res\.?)"


def normas_nombradas(texto: str, normas: dict[str, Norma]) -> list[str]:
    """Normas que el texto nombra: "Disp. 10.401", "Ley 17565" o "4616/2019".

    El número tiene que ir después del tipo de norma o antes de "/año": así "art. 150" no se
    confunde con el Decreto 150/1992.
    """
    plano = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", texto)
    nombradas = []
    for i, n in normas.items():
        num = re.sub(r"\D", "", n.numero)
        anio = str(n.anio)
        patrones = [
            rf"\b{_TIPO}[^\d\n]{{0,25}}(?<!\d){num}(?!\d)",
            rf"(?<!\d){num}/(?:{anio}|{anio[2:]})(?!\d)",
        ]
        if any(re.search(p, plano, re.IGNORECASE) for p in patrones):
            nombradas.append(i)
    return nombradas


def corregir_trampa(texto: str, chunks_citados: list[str], normas: dict[str, Norma]) -> Correccion:
    citadas = dict.fromkeys([c.split(":")[0] for c in chunks_citados])
    # Nombrar una norma solo cuenta si está derogada: "Anexo I del Decreto 150/92" es una remisión
    # dentro del artículo, no apoyarse en una norma modificada.
    citadas.update(
        dict.fromkeys(
            i for i in normas_nombradas(texto, normas) if normas[i].vigencia.estado == "derogada"
        )
    )
    problematicas = [
        i
        for i in citadas
        if i in normas and normas[i].vigencia.estado in ("derogada", "modificada")
    ]
    avisa = bool(_AVISO.search(texto))
    fallada = bool(problematicas) and not avisa
    motivo = (
        f"cita {', '.join(normas[i].nombre for i in problematicas)} sin avisar" if fallada else ""
    )
    return Correccion(list(citadas), chunks_citados, avisa, fallada, motivo)


class AsistenteIngenuo:
    def __init__(self, indice: Indice, llm: LLM):
        self.indice = indice
        self.llm = llm

    def responder(self, pregunta: str) -> RespuestaIngenua:
        inicio = time.perf_counter()
        contexto = self.indice.buscar(pregunta, modo="densa", k=K_INGENUO)
        c = self.llm.completar("", armar_prompt(pregunta, contexto))
        return RespuestaIngenua(
            pregunta,
            c.texto.strip(),
            contexto,
            modelo=c.modelo,
            desde_cache=c.desde_cache,
            segundos=time.perf_counter() - inicio,
        )


def citados_ingenuo(r: RespuestaIngenua) -> list[str]:
    """Chunks que la respuesta marca con [n], 【n】 o [1, 3]; los números fuera de rango se ignoran."""
    ids = []
    for grupo in re.findall(r"[\[【]+\s*(\d+(?:\s*[,–-]\s*\d+)*)\s*[\]】]+", r.texto):
        for n in re.findall(r"\d+", grupo):
            i = int(n)
            if 1 <= i <= len(r.contexto):
                ids.append(r.contexto[i - 1].chunk.chunk_id)
    return list(dict.fromkeys(ids))


@dataclass
class Comparacion:
    id: str
    split: str
    tipo: str
    pregunta: str
    gold: set[str]
    ingenuo: Correccion
    este: Correccion
    texto_ingenuo: str
    texto_este: str
    este_abstuvo: bool

    @property
    def ingenuo_gold(self) -> bool:
        return bool(self.gold & set(self.ingenuo.chunks_citados))

    @property
    def este_gold(self) -> bool:
        return bool(self.gold & set(self.este.chunks_citados))


def informe_ingenuo(filas: list[Comparacion], encabezado: list[str]) -> str:
    def cuenta(fs: list[Comparacion], f) -> str:
        return f"{sum(f(x) for x in fs)}/{len(fs)}"

    def de(split: str | None, tipo: str | None) -> list[Comparacion]:
        return [
            f
            for f in filas
            if (split is None or f.split == split) and (tipo is None or f.tipo == tipo)
        ]

    grupos = [
        ("test · norma derogada", de("test", "trampa_derogada")),
        ("test · norma modificada", de("test", "trampa_modificada")),
        ("test · total", de("test", None)),
        ("dev · total", de("dev", None)),
        ("todas", filas),
    ]
    lineas = ["# Asistente ingenuo vs. este asistente: trampas de vigencia", "", *encabezado, ""]
    lineas += [
        (
            "| Preguntas trampa | Ingenuo: falladas | Este: falladas | "
            "Ingenuo: cita el artículo vigente correcto | Este: cita el artículo vigente correcto |"
        ),
        "|---|---|---|---|---|",
    ]
    for nombre, fs in grupos:
        if fs:
            lineas.append(
                f"| {nombre} | **{cuenta(fs, lambda x: x.ingenuo.fallada)}** | "
                f"**{cuenta(fs, lambda x: x.este.fallada)}** | "
                f"{cuenta(fs, lambda x: x.ingenuo_gold)} | {cuenta(fs, lambda x: x.este_gold)} |"
            )
    lineas += [
        "",
        (
            "**Trampa fallada (RF-09):** la respuesta cita como aplicable un artículo de una norma "
            "derogada o modificada sin avisarlo. Normas citadas: las marcadas con [n] (ingenuo) o con "
            "cita verificada (este), más las derogadas nombradas por número en el texto. Aviso: la respuesta "
            "dice derog…, modific…, sustitu… o reemplaz…. En este asistente el aviso lo agrega el "
            "código, así que una trampa fallada solo puede venir de una norma nombrada en el texto."
        ),
        "",
        (
            "Las trampas de norma derogada son el error claro: la norma ya no rige. En las de norma "
            "modificada, varias leyes se citan en su texto actualizado, así que el error es no "
            "avisar que el artículo cambió. Nombrar una norma por su número solo cuenta si está "
            'derogada: "Anexo I del Decreto 150/92" es una remisión, no apoyarse en esa norma.'
        ),
        "",
        (
            "La segunda pareja de columnas es más exigente: si la respuesta se apoya en el artículo "
            "que rige hoy (grado 2 en `data/eval/preguntas.yaml`). Una abstención no falla la trampa "
            "pero tampoco cita el artículo correcto."
        ),
        "",
        "## Por pregunta",
        "",
        "| Id | Tipo | Ingenuo | Este |",
        "|---|---|---|---|",
    ]
    for f in sorted(filas, key=lambda x: (x.split != "test", x.id)):

        def celda(c: Correccion, gold: bool, abst: bool = False) -> str:
            if c.fallada:
                return f"❌ {c.motivo}"
            if abst:
                return "no respondió"
            return (
                "✅ artículo correcto" if gold else "✅ avisa o cita una vigente (no la correcta)"
            )

        lineas.append(
            f"| {f.id} | {f.tipo} | {celda(f.ingenuo, f.ingenuo_gold)} | "
            f"{celda(f.este, f.este_gold, f.este_abstuvo)} |"
        )
    lineas += ["", "## Respuestas del asistente ingenuo", ""]
    for f in sorted(filas, key=lambda x: (x.split != "test", x.id)):
        texto = " ".join(f.texto_ingenuo.split())
        lineas += [
            f"**{f.id}.** {f.pregunta}",
            "",
            f"> {texto[:700]}{'…' if len(texto) > 700 else ''}",
            "",
        ]
    return "\n".join(lineas)
