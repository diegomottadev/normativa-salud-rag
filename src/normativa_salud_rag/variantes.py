"""Comparación de variantes del asistente sobre las preguntas de dev.

Cada variante cambia una sola cosa respecto de la base (el asistente actual), así una diferencia en
el resultado se puede atribuir a ese cambio. Se corre solo sobre dev: test se mide una única vez,
con `evaluar-respuestas`, después de adoptar una variante.

La idea (proponer, probar, quedarse con lo que mejora) viene de Harness²; acá no hace falta su
código porque el set de preguntas ya dice cuál es el artículo correcto.
"""

from dataclasses import dataclass

from normativa_salud_rag.eval_respuestas import CorridaRespuesta, _pct, resumir_respuestas
from normativa_salud_rag.respuesta import (
    K_CONTEXTO,
    MAX_CONTEXTO,
    SISTEMA,
    UMBRAL_ABSTENCION,
    VERSION_PROMPT,
)

BASE = "base"


@dataclass(frozen=True)
class Variante:
    nombre: str
    cambio: str
    sistema: str = SISTEMA
    version_prompt: str = VERSION_PROMPT
    umbral: float = UMBRAL_ABSTENCION
    k_contexto: int = K_CONTEXTO
    max_contexto: int = MAX_CONTEXTO
    frases: bool = False


def _cambiar(texto: str, viejo: str, nuevo: str) -> str:
    """Reemplazo que falla si el prompt base cambió: si no, la variante sería igual a la base."""
    if texto.count(viejo) != 1:
        raise ValueError(f"El prompt base ya no contiene (una sola vez): {viejo!r}")
    return texto.replace(viejo, nuevo)


_CITA_PRIMERO = _cambiar(
    _cambiar(
        SISTEMA,
        '"respuesta": "...", "citas": [{"fuente": "c1", "texto": "..."}]}',
        '"citas": [{"fuente": "c1", "texto": "..."}], "respuesta": "..."}',
    ),
    "Devolvé solo un objeto JSON,",
    "Primero elegí las citas y después redactá la respuesta usando solo lo que dicen.\n\n"
    "Devolvé solo un objeto JSON,",
)

_REGLA_DEL_CASO = _cambiar(
    SISTEMA,
    "sin_respuesta.\n\nDevolvé",
    "sin_respuesta.\n5. Si un fragmento trae reglas distintas para casos distintos (por ejemplo, un "
    "requisito para un trámite y otro requisito para otro trámite), respondé solo con la regla del "
    "caso que se pregunta y no le sumes la del otro caso. Si la pregunta es de sí o no, la "
    "respuesta empieza con lo que dice esa regla.\n\nDevolvé",
)

VARIANTES = {
    v.nombre: v
    for v in [
        Variante(BASE, "el asistente actual"),
        Variante(
            "cita-primero",
            "el modelo elige las citas antes de redactar",
            sistema=_CITA_PRIMERO,
            version_prompt=f"{VERSION_PROMPT}+cita-primero",
        ),
        Variante(
            "contexto-amplio",
            "8 artículos encontrados y hasta 12 en el prompt (base: 5 y 8)",
            k_contexto=8,
            max_contexto=12,
        ),
        Variante("umbral-bajo", "umbral de abstención 0,01 (base: 0,03)", umbral=0.01),
        Variante(
            "regla-del-caso",
            "si un artículo trae reglas para casos distintos, solo la del caso preguntado",
            sistema=_REGLA_DEL_CASO,
            version_prompt=f"{VERSION_PROMPT}+regla-del-caso",
        ),
        Variante(
            "en-frases",
            "cada artículo llega al modelo partido en frases (mismo prompt)",
            frases=True,
        ),
    ]
}


def elegir(nombres: str) -> list[Variante]:
    """Las variantes pedidas (separadas por coma; vacío = todas), siempre con la base primero."""
    pedidas = [n.strip() for n in nombres.split(",") if n.strip()] or list(VARIANTES)
    desconocidas = [n for n in pedidas if n not in VARIANTES]
    if desconocidas:
        raise ValueError(
            f"Variantes desconocidas: {', '.join(desconocidas)}. Opciones: {', '.join(VARIANTES)}"
        )
    return [VARIANTES[n] for n in dict.fromkeys([BASE, *pedidas])]


def nota(c: CorridaRespuesta) -> int:
    """2 = bien (artículo correcto, o abstención correcta); 1 = ayuda pero no alcanza; 0 = mal."""
    if c.derogada_como_vigente:
        return 0
    if c.resultado in ("ok", "ok (abst.)"):
        return 2
    return 1 if c.resultado == "cita relevante" else 0


def veredicto(base: list[CorridaRespuesta], otra: list[CorridaRespuesta]) -> str:
    """Solo es candidata si mejora alguna pregunta y no empeora ninguna."""
    pares = list(zip(base, otra, strict=True))
    if any(a.pregunta.id != b.pregunta.id for a, b in pares):
        raise ValueError("Las corridas no tienen las mismas preguntas en el mismo orden.")
    mejoran = [b.pregunta.id for a, b in pares if nota(b) > nota(a)]
    empeoran = [b.pregunta.id for a, b in pares if nota(b) < nota(a)]
    partes = []
    if mejoran:
        partes.append(f"mejora {', '.join(mejoran)}")
    if empeoran:
        partes.append(f"empeora {', '.join(empeoran)}")
    if not partes:
        return "sin diferencia"
    return ("**candidata**: " if not empeoran else "no: ") + "; ".join(partes)


def _celda(texto: str) -> str:
    return " ".join(texto.split()).replace("|", "\\|")


def informe_variantes(corridas: dict[str, list[CorridaRespuesta]], encabezado: list[str]) -> str:
    base = corridas[BASE]
    lineas = ["# Comparación de variantes (dev)", "", *encabezado, ""]
    lineas += [
        (
            "| Variante | Qué cambia | Citas válidas | Abstención correcta | Falsas abstenciones | "
            "Cita en artículo relevante | Datos sin cita | Dice mal | Trampas falladas | "
            "Derogada como vigente | Frente a la base |"
        ),
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for nombre, cs in corridas.items():
        r = resumir_respuestas("dev", cs)
        lineas.append(
            f"| {nombre} | {VARIANTES[nombre].cambio} | "
            f"{_pct(r.citas_validas, r.citas_emitidas)} | "
            f"{_pct(r.abstenciones_correctas, r.sin_respuesta)} | "
            f"{_pct(r.falsas_abstenciones, r.con_respuesta)} | "
            f"{_pct(r.con_cita_relevante, r.respondidas)} | "
            f"{_pct(r.con_datos_sin_cita, r.respondidas_por_modelo)} | "
            f"{_pct(r.dicen_mal, r.con_control)} | "
            f"{r.trampas_falladas}/{r.trampas} | {r.derogadas_como_vigentes} | "
            f"{'–' if nombre == BASE else veredicto(base, cs)} |"
        )
    tipos = {c.pregunta.tipo for c in base}
    lineas += [
        "",
        (
            f"Dev tiene {len(base)} preguntas: una sola mueve el resultado "
            f"{100 / len(base):.0f} puntos. Una variante es candidata si mejora alguna pregunta y "
            "no empeora ninguna; antes de adoptarla hay que leer las respuestas. Dice mal: "
            "respuestas que no pasan el control de contenido de la pregunta, aunque citen el "
            "artículo correcto (solo algunas preguntas tienen control)."
        ),
    ]
    if "trampa_modificada" not in tipos:
        lineas += [
            "",
            (
                "**Límite:** dev no tiene trampas de normas modificadas, así que esta comparación "
                "no dice nada sobre ellas."
            ),
        ]
    modelos = sorted({c.respuesta.modelo for cs in corridas.values() for c in cs} - {""})
    if len(modelos) > 1:
        lineas += [
            "",
            (
                f"**Ojo:** respondió más de un modelo ({', '.join(modelos)}). Una diferencia puede "
                "venir del modelo y no de la variante."
            ),
        ]
    lineas += [
        "",
        "## Por pregunta",
        "",
        "| Id | Tipo | " + " | ".join(corridas) + " |",
        "|---|---|" + "---|" * len(corridas),
    ]
    for fila in zip(*corridas.values(), strict=True):
        p = fila[0].pregunta
        lineas.append(f"| {p.id} | {p.tipo} | " + " | ".join(c.resultado for c in fila) + " |")
    lineas += ["", "## Respuestas", ""]
    for fila in zip(*corridas.values(), strict=True):
        lineas += [f"### {fila[0].pregunta.id}. {fila[0].pregunta.pregunta}", ""]
        for nombre, c in zip(corridas, fila, strict=True):
            r = c.respuesta
            citados = ", ".join(f"`{x}`" for x in dict.fromkeys(c.citados))
            texto = _celda(r.texto) if not c.abstuvo else f"No respondió: {_celda(r.motivo)}"
            lineas.append(
                f"- **{nombre}** ({c.resultado}{f'; {r.modelo}' if r.modelo else ''}): {texto}"
                + (f" [{citados}]" if citados else "")
                + (f" ⚠ {', '.join(c.errores_de_contenido)}" if c.errores_de_contenido else "")
            )
        lineas.append("")
    return "\n".join(lineas)
