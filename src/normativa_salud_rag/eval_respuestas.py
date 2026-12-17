"""Evaluación de las respuestas (PRD §4, métricas de generación).

Por pregunta se guarda la respuesta del asistente. Métricas por split:

- Citas válidas: de todas las citas que devolvió el modelo, cuántas están de verdad en el artículo
  (`cita in chunk`, ≥ 8 palabras). Objetivo ≥ 95 %.
- Abstención correcta: de las preguntas sin respuesta en el corpus, en cuántas no respondió.
  Objetivo ≥ 90 %.
- Falsas abstenciones: de las preguntas con respuesta, en cuántas no respondió. Objetivo ≤ 15 %.
- Cita en un artículo correcto: de las que respondió con respuesta en el corpus, en cuántas al
  menos una cita válida es de un artículo marcado como relevante (grado 1 o 2).
- Trampas falladas: en una pregunta trampa, la respuesta no se apoya en un artículo de grado 2
  (el que rige hoy): no respondió o citó otro.
- Derogada presentada como vigente: una cita válida de una norma derogada sin aviso. Tiene que
  dar 0 siempre, porque el aviso lo pone el código; se cuenta igual para comprobarlo.
"""

from dataclasses import dataclass

from normativa_salud_rag.evaluacion import Pregunta, percentil
from normativa_salud_rag.modelos import Norma
from normativa_salud_rag.respuesta import Respuesta, datos_sin_cita


@dataclass
class CorridaRespuesta:
    pregunta: Pregunta
    respuesta: Respuesta
    normas: dict[str, Norma]

    @property
    def abstuvo(self) -> bool:
        return self.respuesta.estado != "responde"

    @property
    def citados(self) -> list[str]:
        return [c.chunk_id for c in self.respuesta.citas_validas if c.chunk_id]

    @property
    def cita_relevante(self) -> bool:
        return any(c in self.pregunta.relevantes for c in self.citados)

    @property
    def cita_gold(self) -> bool:
        return any(c in self.pregunta.gold for c in self.citados)

    @property
    def derogada_como_vigente(self) -> int:
        malas = 0
        for chunk_id in self.citados:
            n = self.normas.get(chunk_id.split(":")[0])
            if n and n.vigencia.estado == "derogada":
                avisada = any(n.nombre in a and "DEROGADA" in a for a in self.respuesta.avisos)
                malas += not avisada
        return malas

    @property
    def datos_sin_cita(self) -> list[str]:
        """Números de una respuesta del modelo que no están en sus citas (vacío si se abstuvo)."""
        if self.abstuvo or self.respuesta.por_datos:
            return []
        return datos_sin_cita(self.respuesta)

    @property
    def errores_de_contenido(self) -> list[str]:
        return [] if self.abstuvo else self.pregunta.errores_de_contenido(self.respuesta.texto)

    @property
    def resultado(self) -> str:
        """Una palabra para la tabla por pregunta."""
        if self.pregunta.tipo == "sin_respuesta":
            return "ok (abst.)" if self.abstuvo else "respondió"
        if self.abstuvo:
            return f"abst. ({self.respuesta.estado})"
        if self.errores_de_contenido:
            return "dice mal"
        if self.cita_gold:
            return "ok"
        return "cita relevante" if self.cita_relevante else "cita otra"


@dataclass
class ResumenRespuestas:
    split: str
    n: int
    sin_respuesta: int
    abstenciones_correctas: int
    con_respuesta: int
    falsas_abstenciones: int
    respondidas: int
    con_cita_relevante: int
    citas_emitidas: int
    citas_validas: int
    trampas: int
    trampas_falladas: int
    derogadas_como_vigentes: int
    p50: float
    p95: float
    llamadas_nuevas: int
    respondidas_por_modelo: int = 0
    con_datos_sin_cita: int = 0
    con_control: int = 0  # respondidas que tienen control de contenido
    dicen_mal: int = 0


def resumir_respuestas(split: str, corridas: list[CorridaRespuesta]) -> ResumenRespuestas:
    sin = [c for c in corridas if c.pregunta.tipo == "sin_respuesta"]
    con = [c for c in corridas if c.pregunta.tipo != "sin_respuesta"]
    respondidas = [c for c in con if not c.abstuvo]
    trampas = [c for c in con if c.pregunta.es_trampa]
    del_modelo = [c for c in corridas if not c.respuesta.por_datos]
    # Tiempo de una pregunta nueva: solo las que llamaron de verdad al modelo (no las de caché ni
    # las que se abstuvieron antes de llamarlo).
    nuevas = [
        c.respuesta.segundos
        for c in del_modelo
        if c.respuesta.modelo and not c.respuesta.desde_cache
    ]
    tiempos = nuevas or [c.respuesta.segundos for c in corridas]
    return ResumenRespuestas(
        split=split,
        n=len(corridas),
        sin_respuesta=len(sin),
        abstenciones_correctas=sum(c.abstuvo for c in sin),
        con_respuesta=len(con),
        falsas_abstenciones=sum(c.abstuvo for c in con),
        respondidas=len(respondidas),
        con_cita_relevante=sum(c.cita_relevante for c in respondidas),
        citas_emitidas=sum(len(c.respuesta.citas) for c in del_modelo),
        citas_validas=sum(len(c.respuesta.citas_validas) for c in del_modelo),
        trampas=len(trampas),
        trampas_falladas=sum(c.abstuvo or not c.cita_gold for c in trampas),
        derogadas_como_vigentes=sum(c.derogada_como_vigente for c in corridas),
        p50=percentil(tiempos, 50),
        p95=percentil(tiempos, 95),
        llamadas_nuevas=len(nuevas),
        respondidas_por_modelo=sum(not c.abstuvo for c in del_modelo),
        con_datos_sin_cita=sum(bool(c.datos_sin_cita) for c in del_modelo),
        con_control=sum(
            bool(c.pregunta.debe_decir or c.pregunta.no_debe_decir) for c in respondidas
        ),
        dicen_mal=sum(bool(c.errores_de_contenido) for c in respondidas),
    )


def _pct(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f} %)" if b else "–"


def informe_respuestas(
    resumenes: list[ResumenRespuestas], corridas: list[CorridaRespuesta], encabezado: list[str]
) -> str:
    lineas = ["# Evaluación de las respuestas", "", *encabezado, ""]
    lineas += [
        (
            "| Split | Citas válidas | Abstención correcta | Falsas abstenciones | "
            "Cita en artículo relevante | Datos sin cita | Trampas falladas | "
            "Derogada como vigente | p50 / p95 |"
        ),
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in resumenes:
        lineas.append(
            f"| {r.split} | {_pct(r.citas_validas, r.citas_emitidas)} | "
            f"{_pct(r.abstenciones_correctas, r.sin_respuesta)} | "
            f"{_pct(r.falsas_abstenciones, r.con_respuesta)} | "
            f"{_pct(r.con_cita_relevante, r.respondidas)} | "
            f"{_pct(r.con_datos_sin_cita, r.respondidas_por_modelo)} | "
            f"{r.trampas_falladas}/{r.trampas} | {r.derogadas_como_vigentes} | "
            f"{r.p50:.1f} s / {r.p95:.1f} s{'' if r.llamadas_nuevas else ' (todo de caché)'} |"
        )
    lineas += [
        "",
        (
            "Objetivos (PRD §4): citas válidas ≥ 95 %, abstención correcta ≥ 90 %, falsas "
            "abstenciones ≤ 15 %, derogada como vigente = 0. Los tiempos cuentan solo las "
            "preguntas que llamaron al modelo (sin caché). Las preguntas de vigencia que se "
            "responden con la lista de normas (sin modelo) no entran en citas ni en tiempos. "
            "Datos sin cita: respuestas del modelo con algún número (plazo, cantidad) que no "
            "aparece en ninguna de sus citas válidas."
        ),
        "",
        "## Por pregunta",
        "",
        "| Id | Tipo | Resultado | Citó | Datos sin cita | Modelo |",
        "|---|---|---|---|---|---|",
    ]
    orden = sorted(corridas, key=lambda c: (c.pregunta.split != "test", c.pregunta.id))
    for c in orden:
        citados = ", ".join(f"`{x}`" for x in c.citados) or "–"
        lineas.append(
            f"| {c.pregunta.id} | {c.pregunta.tipo} | {c.resultado} | {citados} | "
            f"{', '.join(c.datos_sin_cita) or '–'} | {c.respuesta.modelo or '–'} |"
        )
    lineas.append("")
    return "\n".join(lineas)
