"""Evaluación de la recuperación (PRD §6.8): set de preguntas, métricas e informe.

Métricas, sobre las preguntas que tienen respuesta en el corpus:

- Recall@5: hay al menos un artículo de grado 2 entre los 5 primeros.
- MRR@10: 1 / posición del primer artículo de grado 2 (0 si no está entre los 10 primeros).
- MAP@10: promedio de la Average Precision; relevante = grado 2.
- nDCG@5 graduado: ganancia = grado (2 rige, 1 ayuda, 0 el resto, incluidas las normas derogadas).
- Trampas falladas: en una pregunta trampa, el primer resultado es de una norma derogada.

Las preguntas sin respuesta no tienen métricas de recuperación; se informa el puntaje del primer
resultado, que servirá para calibrar el umbral de abstención en dev (RN-08).
"""

import math
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator

TipoPregunta = Literal[
    "directa", "parafrasis", "trampa_derogada", "trampa_modificada", "sin_respuesta"
]


class Pregunta(BaseModel):
    id: str
    split: Literal["dev", "test"]
    tipo: TipoPregunta
    pregunta: str
    relevantes: dict[str, Literal[1, 2]] = Field(default_factory=dict)
    distractores: list[str] = Field(default_factory=list)
    nota: str | None = None
    # Control de contenido: citar el artículo correcto no garantiza que la respuesta diga lo que
    # dice el artículo. Son expresiones regulares, sin distinguir mayúsculas.
    debe_decir: list[str] = Field(default_factory=list)
    no_debe_decir: list[str] = Field(default_factory=list)

    @field_validator("debe_decir", "no_debe_decir")
    @classmethod
    def _regex_valida(cls, patrones: list[str]) -> list[str]:
        for p in patrones:
            try:
                re.compile(p)
            except re.error as e:
                raise ValueError(f"expresión inválida {p!r}: {e}") from e
        return patrones

    def errores_de_contenido(self, texto: str) -> list[str]:
        """Qué controles no pasa la respuesta (vacío = los pasa todos o no tiene)."""
        texto = texto.strip()
        faltan = [p for p in self.debe_decir if not re.search(p, texto, re.IGNORECASE)]
        sobran = [p for p in self.no_debe_decir if re.search(p, texto, re.IGNORECASE)]
        return [f"falta /{p}/" for p in faltan] + [f"dice /{p}/" for p in sobran]

    @property
    def gold(self) -> set[str]:
        return {c for c, g in self.relevantes.items() if g == 2}

    @property
    def es_trampa(self) -> bool:
        return self.tipo.startswith("trampa")


def cargar_preguntas(ruta: Path) -> list[Pregunta]:
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    preguntas = [Pregunta.model_validate(p) for p in datos["preguntas"]]
    ids = [p.id for p in preguntas]
    if len(ids) != len(set(ids)):
        raise ValueError(f"ids repetidos en {ruta.name}")
    for p in preguntas:
        if p.tipo != "sin_respuesta" and not p.gold:
            raise ValueError(f"{p.id}: tiene respuesta pero ningún artículo de grado 2")
        if p.tipo == "sin_respuesta" and p.relevantes:
            raise ValueError(f"{p.id}: es sin_respuesta pero tiene relevantes")
    return preguntas


# --- métricas por pregunta ---


def recall_at(ranking: list[str], gold: set[str], k: int = 5) -> float:
    return 1.0 if gold & set(ranking[:k]) else 0.0


def reciprocal_rank(ranking: list[str], gold: set[str], k: int = 10) -> float:
    for p, c in enumerate(ranking[:k], start=1):
        if c in gold:
            return 1.0 / p
    return 0.0


def average_precision(ranking: list[str], gold: set[str], k: int = 10) -> float:
    """AP@k: promedio de la precisión en cada posición donde aparece un relevante.

    Se divide por el total de relevantes, no por los encontrados: perder uno baja la nota.
    """
    if not gold:
        return 0.0
    aciertos, suma = 0, 0.0
    for p, c in enumerate(ranking[:k], start=1):
        if c in gold:
            aciertos += 1
            suma += aciertos / p
    return suma / len(gold)


def ndcg_at(ranking: list[str], grados: dict[str, int], k: int = 5) -> float:
    def dcg(ganancias: list[int]) -> float:
        return sum(g / math.log2(p + 1) for p, g in enumerate(ganancias, start=1))

    ideal = dcg(sorted(grados.values(), reverse=True)[:k])
    return dcg([grados.get(c, 0) for c in ranking[:k]]) / ideal if ideal else 0.0


# --- agregados ---


@dataclass
class Corrida:
    """Lo que devolvió un modo para una pregunta."""

    pregunta: Pregunta
    ranking: list[str]
    puntajes: list[float]
    segundos: float
    top1_derogada: bool


@dataclass
class Resumen:
    modo: str
    split: str
    preguntas: int
    recall5: float
    mrr: float
    map: float
    ndcg5: float
    trampas: int
    trampas_falladas: int
    p50: float
    p95: float
    detalle: list[Corrida] = field(repr=False, default_factory=list)


def percentil(valores: list[float], q: float) -> float:
    if not valores:
        return 0.0
    if len(valores) == 1:
        return valores[0]
    return statistics.quantiles(valores, n=100, method="inclusive")[round(q) - 1]


def resumir(modo: str, split: str, corridas: list[Corrida]) -> Resumen:
    con_respuesta = [c for c in corridas if c.pregunta.tipo != "sin_respuesta"]
    trampas = [c for c in corridas if c.pregunta.es_trampa]

    def media(f) -> float:
        return statistics.fmean(f(c) for c in con_respuesta) if con_respuesta else 0.0

    tiempos = [c.segundos for c in corridas]
    return Resumen(
        modo=modo,
        split=split,
        preguntas=len(con_respuesta),
        recall5=media(lambda c: recall_at(c.ranking, c.pregunta.gold)),
        mrr=media(lambda c: reciprocal_rank(c.ranking, c.pregunta.gold)),
        map=media(lambda c: average_precision(c.ranking, c.pregunta.gold)),
        ndcg5=media(lambda c: ndcg_at(c.ranking, c.pregunta.relevantes)),
        trampas=len(trampas),
        trampas_falladas=sum(c.top1_derogada for c in trampas),
        p50=percentil(tiempos, 50),
        p95=percentil(tiempos, 95),
        detalle=corridas,
    )


def posicion(ranking: list[str], gold: set[str]) -> str:
    for p, c in enumerate(ranking, start=1):
        if c in gold:
            return str(p)
    return "–"


def informe(resumenes: list[Resumen], encabezado: list[str]) -> str:
    lineas = ["# Evaluación de la recuperación", "", *encabezado, ""]
    for split in ("test", "dev"):
        filas = [r for r in resumenes if r.split == split]
        if not filas:
            continue
        lineas += [
            (
                f"## Split {split} ({filas[0].preguntas} preguntas con respuesta, "
                f"{filas[0].trampas} trampas de vigencia)"
            ),
            "",
            "| Modo | Recall@5 | MRR@10 | MAP@10 | nDCG@5 | Trampas falladas | p50 (s) | p95 (s) |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for r in filas:
            lineas.append(
                f"| {r.modo} | {r.recall5:.2f} | {r.mrr:.2f} | {r.map:.2f} | {r.ndcg5:.2f} | "
                f"{r.trampas_falladas}/{r.trampas} | {r.p50:.1f} | {r.p95:.1f} |"
            )
        lineas.append("")

    lineas += [
        "## Posición del primer artículo correcto, por pregunta",
        "",
        "`–` = no está entre los 10 primeros. **D** = el primer resultado es de una norma derogada.",
        "",
    ]
    modos = list(dict.fromkeys(r.modo for r in resumenes))
    lineas += [
        "| Id | Tipo | Pregunta | " + " | ".join(modos) + " |",
        "|---|---|---|" + "---|" * len(modos),
    ]
    por_modo = {(r.modo, c.pregunta.id): c for r in resumenes for c in r.detalle}
    for c0 in sorted(
        {c.pregunta.id: c for r in resumenes for c in r.detalle}.values(),
        key=lambda c: (c.pregunta.split != "test", c.pregunta.id),
    ):
        p = c0.pregunta
        celdas = []
        for m in modos:
            c = por_modo.get((m, p.id))
            if c is None:
                celdas.append("")
                continue
            celda = "abst." if p.tipo == "sin_respuesta" else posicion(c.ranking, p.gold)
            if c.top1_derogada:
                celda += " D"
            celdas.append(celda)
        lineas.append(f"| {p.id} | {p.tipo} | {p.pregunta} | " + " | ".join(celdas) + " |")

    lineas += ["", "## Puntaje del primer resultado: con respuesta vs. sin respuesta", ""]
    lineas += [
        "Sirve para elegir el umbral de abstención (RN-08), que se calibra en dev.",
        "",
        "| Modo | Split | Con respuesta: mín / mediana | Sin respuesta: mediana / máx |",
        "|---|---|---|---|",
    ]
    for r in resumenes:
        con = [
            c.puntajes[0] for c in r.detalle if c.puntajes and c.pregunta.tipo != "sin_respuesta"
        ]
        sin = [
            c.puntajes[0] for c in r.detalle if c.puntajes and c.pregunta.tipo == "sin_respuesta"
        ]
        if con and sin:
            lineas.append(
                f"| {r.modo} | {r.split} | {min(con):.3f} / {statistics.median(con):.3f} | "
                f"{statistics.median(sin):.3f} / {max(sin):.3f} |"
            )
    lineas.append("")
    return "\n".join(lineas)
