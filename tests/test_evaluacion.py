"""Métricas de recuperación, calculadas a mano en ejemplos chicos."""

from pathlib import Path

import pytest

from normativa_salud_rag.corpus import RAIZ
from normativa_salud_rag.evaluacion import (
    Corrida,
    Pregunta,
    average_precision,
    cargar_preguntas,
    ndcg_at,
    recall_at,
    reciprocal_rank,
    resumir,
)


def test_recall_at_5():
    assert recall_at(["a", "b", "c", "d", "e", "x"], {"x"}) == 0.0
    assert recall_at(["a", "b", "c", "d", "x"], {"x"}) == 1.0


def test_reciprocal_rank():
    assert reciprocal_rank(["a", "x", "y"], {"x", "y"}) == 0.5
    assert reciprocal_rank(["a", "b"], {"x"}) == 0.0


def test_average_precision_divide_por_todos_los_relevantes():
    # Relevantes en las posiciones 1 y 3: (1/1 + 2/3) / 2 = 0,8333
    assert average_precision(["x", "a", "y"], {"x", "y"}) == pytest.approx((1 + 2 / 3) / 2)
    # Solo uno de dos encontrados, en la posición 2: (1/2) / 2
    assert average_precision(["a", "x"], {"x", "y"}) == pytest.approx(0.25)


def test_ndcg_graduado():
    grados = {"x": 2, "y": 1}
    assert ndcg_at(["x", "y"], grados) == pytest.approx(1.0)
    # Al revés: (1/1 + 2/log2(3)) / (2/1 + 1/log2(3))
    import math

    esperado = (1 + 2 / math.log2(3)) / (2 + 1 / math.log2(3))
    assert ndcg_at(["y", "x"], grados) == pytest.approx(esperado)
    assert ndcg_at(["a", "b"], grados) == 0.0


def pregunta(**cambios) -> Pregunta:
    datos = {
        "id": "q1",
        "split": "test",
        "tipo": "parafrasis",
        "pregunta": "?",
        "relevantes": {"x": 2},
    }
    return Pregunta(**(datos | cambios))


def test_resumen_ignora_las_sin_respuesta_y_cuenta_trampas():
    corridas = [
        Corrida(pregunta(), ["x"], [0.9], 1.0, False),
        Corrida(pregunta(id="q2", tipo="sin_respuesta", relevantes={}), ["a"], [0.1], 3.0, False),
        Corrida(pregunta(id="q3", tipo="trampa_derogada"), ["d", "x"], [0.8, 0.7], 2.0, True),
    ]
    r = resumir("bm25", "test", corridas)
    assert r.preguntas == 2
    assert r.recall5 == 1.0
    assert r.mrr == pytest.approx((1 + 0.5) / 2)
    assert (r.trampas, r.trampas_falladas) == (1, 1)
    assert r.p50 == 2.0


def test_el_set_real_es_valido():
    """Cada pregunta con respuesta tiene un artículo de grado 2; ids únicos; ≥10 trampas, ≥8 sin
    respuesta (REQUISITOS-IMPACTO §7)."""
    preguntas = cargar_preguntas(RAIZ / "data" / "eval" / "preguntas.yaml")
    assert sum(p.es_trampa for p in preguntas) >= 10
    assert sum(p.tipo == "sin_respuesta" for p in preguntas) >= 8
    assert {p.split for p in preguntas} == {"dev", "test"}


def test_sin_respuesta_con_relevantes_es_un_error(tmp_path: Path):
    ruta = tmp_path / "p.yaml"
    ruta.write_text(
        "preguntas:\n  - {id: a, split: dev, tipo: sin_respuesta, pregunta: '?', "
        "relevantes: {x: 2}}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="sin_respuesta"):
        cargar_preguntas(ruta)
