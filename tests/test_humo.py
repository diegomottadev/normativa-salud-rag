"""Prueba de humo del entorno: las piezas del stack se importan y funcionan juntas.

- Los tests rápidos (sin marca) no cargan modelos y corren siempre.
- Los tests marcados `modelos` cargan e5-small y el reranker desde la caché local de Hugging Face.
  Correrlos con: uv run pytest -m modelos
"""

import os

import faiss
import numpy as np
import pytest
from rank_bm25 import BM25Okapi

PASAJES = [
    "Régimen de acceso de excepción a medicamentos no registrados para un paciente determinado.",
    "Buenas prácticas de distribución de medicamentos y tránsito interjurisdiccional.",
    "Sistema nacional de trazabilidad de medicamentos con código GLN.",
]


def test_faiss_indexflatip_con_vectores_normalizados_es_coseno():
    """IndexFlatIP sobre vectores normalizados devuelve exactamente la similitud coseno."""
    rng = np.random.default_rng(0)
    docs = rng.normal(size=(5, 8)).astype("float32")
    consulta = rng.normal(size=(1, 8)).astype("float32")
    faiss.normalize_L2(docs)
    faiss.normalize_L2(consulta)

    indice = faiss.IndexFlatIP(8)
    indice.add(docs)
    scores, ids = indice.search(consulta, 5)

    cosenos = docs @ consulta[0]
    assert ids[0][0] == int(np.argmax(cosenos))
    np.testing.assert_allclose(np.sort(scores[0])[::-1], np.sort(cosenos)[::-1], rtol=1e-5)


def test_bm25_encuentra_una_sigla():
    """BM25 premia la coincidencia exacta de un término raro (por eso va en la búsqueda híbrida).

    Con 3 documentos: en un corpus de 2, un término presente en la mitad tiene idf = 0 (ver STACK.md).
    """
    bm25 = BM25Okapi([p.lower().split() for p in PASAJES])
    scores = bm25.get_scores(["trazabilidad", "gln"])
    assert int(np.argmax(scores)) == 2


@pytest.fixture(scope="module")
def sin_red():
    """Los modelos tienen que salir de la caché local, sin descargar nada."""
    anterior = os.environ.get("HF_HUB_OFFLINE")
    os.environ["HF_HUB_OFFLINE"] = "1"
    yield
    if anterior is None:
        os.environ.pop("HF_HUB_OFFLINE", None)
    else:
        os.environ["HF_HUB_OFFLINE"] = anterior


@pytest.mark.modelos
def test_e5_mas_faiss_recupera_el_pasaje_por_significado(sin_red):
    """La consulta no comparte palabras clave con el pasaje correcto: lo encuentra por significado."""
    from sentence_transformers import SentenceTransformer

    modelo = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu")
    docs = modelo.encode([f"passage: {p}" for p in PASAJES], normalize_embeddings=True)
    consulta = modelo.encode(
        ["query: ¿cómo importo un remedio que no está aprobado en el país para un enfermo?"],
        normalize_embeddings=True,
    )
    assert docs.shape == (3, 384)

    indice = faiss.IndexFlatIP(docs.shape[1])
    indice.add(np.asarray(docs, dtype="float32"))
    _, ids = indice.search(np.asarray(consulta, dtype="float32"), 3)
    assert ids[0][0] == 0


@pytest.mark.modelos
def test_reranker_puntua_mas_alto_el_par_relevante(sin_red):
    from sentence_transformers import CrossEncoder

    reranker = CrossEncoder("BAAI/bge-reranker-v2-m3", max_length=512, device="cpu")
    pregunta = "¿Qué régimen permite importar un medicamento no registrado para un paciente?"
    scores = reranker.predict([(pregunta, PASAJES[0]), (pregunta, PASAJES[1])])
    assert scores[0] > scores[1]
