"""Índice de búsqueda: tokenización, RRF, huella e índice persistido.

Los tests sin marca usan modelos falsos (rápidos y deterministas). Los marcados `modelos` usan e5 y
el reranker reales sobre los chunks de data/processed/ (uv run pytest -m modelos).
"""

import hashlib

import numpy as np
import pytest

from normativa_salud_rag.indice import (
    Indice,
    ReleedorConCache,
    cargar_chunks,
    huella,
    rrf,
    texto_para_indice,
    tokenizar,
)
from normativa_salud_rag.modelos import Chunk


def chunk(i: str, texto: str, norma: str = "ley-1-2000") -> Chunk:
    return Chunk(
        chunk_id=f"{norma}:art-{i}",
        id_norma=norma,
        tipo="articulo",
        ruta=f"Ley 1 > Art. {i}",
        articulo=int(i) if i.isdigit() else None,
        texto=texto,
        url="https://example.org/norma-1/texto",
    )


CHUNKS = [
    chunk("1", "El régimen de acceso de excepción permite importar medicamentos no registrados."),
    chunk("2", "La trazabilidad de medicamentos usa el código GLN de cada establecimiento."),
    chunk("3", "Las farmacias deben tener un director técnico farmacéutico."),
    chunk("4", "Se incorpora la receta electrónica para estupefacientes de la Ley 17.818."),
]


class CodificadorFalso:
    """Bolsa de palabras con hashing a 64 dimensiones, normalizada: determinista y sin modelos."""

    llamadas = 0

    def encode(self, textos, normalize_embeddings=True, **_):
        CodificadorFalso.llamadas += 1
        m = np.zeros((len(textos), 64), dtype="float32")
        for f, t in enumerate(textos):
            for tok in tokenizar(t.split(": ", 1)[-1]):
                m[f, int(hashlib.md5(tok.encode()).hexdigest(), 16) % 64] += 1
        return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)


class ReleedorFalso:
    """Puntúa por palabras compartidas con la pregunta."""

    def predict(self, pares, **_):
        return np.array([len(set(tokenizar(p)) & set(tokenizar(t))) for p, t in pares], float)


@pytest.fixture
def indice(tmp_path):
    return Indice(CHUNKS, tmp_path / "index", CodificadorFalso(), ReleedorFalso())


# --- tokenización ---


def test_tokenizar_saca_tildes_y_mayusculas():
    assert tokenizar("Régimen de ACCESO de Excepción") == [
        "regimen",
        "de",
        "acceso",
        "de",
        "excepcion",
    ]


def test_tokenizar_une_el_punto_de_miles():
    assert tokenizar("Ley 17.818") == tokenizar("ley 17818") == ["ley", "17818"]


def test_tokenizar_separa_numero_y_anio():
    assert tokenizar("Disp. 4616/2019, art. 21 bis") == ["disp", "4616", "2019", "art", "21", "bis"]


# --- RRF ---


def test_rrf_suma_las_dos_listas():
    fusion = dict(rrf([[7, 8], [8, 9]]))
    assert fusion[8] == pytest.approx(1 / 62 + 1 / 61)
    assert fusion[7] == pytest.approx(1 / 61)
    assert max(fusion, key=fusion.get) == 8


def test_rrf_desempata_por_orden_de_aparicion():
    assert [i for i, _ in rrf([[3, 1], [1, 3]])] == [3, 1]


# --- búsqueda ---


@pytest.mark.parametrize("modo", ["bm25", "densa", "hibrida", "rerank"])
def test_los_cuatro_modos_responden(indice, modo):
    resultados = indice.buscar("trazabilidad de medicamentos con GLN", modo=modo, k=2)
    assert [r.posicion for r in resultados] == [1, 2]
    assert resultados[0].chunk.chunk_id == "ley-1-2000:art-2"


def test_bm25_encuentra_el_numero_de_ley_sin_punto(indice):
    assert indice.buscar("ley 17818", modo="bm25")[0].chunk.chunk_id == "ley-1-2000:art-4"


def test_bm25_sin_coincidencias_no_devuelve_nada(indice):
    assert indice.buscar("xyzzy", modo="bm25") == []


def test_el_rerank_relee_candidatos_de_las_dos_busquedas(indice, monkeypatch):
    """Un acierto que solo encuentra una de las dos búsquedas igual llega al reranker."""
    from normativa_salud_rag import indice as modulo

    monkeypatch.setattr(modulo, "CANDIDATOS_DENSA", 1)
    monkeypatch.setattr(modulo, "CANDIDATOS_BM25", 1)
    monkeypatch.setattr(indice, "_lista_densa", lambda q, n: [(2, 0.9), (0, 0.8)][:n])
    monkeypatch.setattr(indice, "_lista_bm25", lambda q, n: [(3, 9.0), (2, 5.0)][:n])
    assert indice.candidatos("x") == [2, 3]


def test_modo_desconocido(indice):
    with pytest.raises(ValueError, match="Modo desconocido"):
        indice.buscar("algo", modo="vectorial")


def test_mismos_chunks_mismos_resultados(tmp_path):
    a = Indice(CHUNKS, tmp_path / "a", CodificadorFalso(), ReleedorFalso())
    b = Indice(CHUNKS, tmp_path / "b", CodificadorFalso(), ReleedorFalso())
    for modo in ("bm25", "densa", "hibrida", "rerank"):
        ra = [(r.chunk.chunk_id, r.puntaje) for r in a.buscar("medicamentos", modo=modo)]
        rb = [(r.chunk.chunk_id, r.puntaje) for r in b.buscar("medicamentos", modo=modo)]
        assert ra == rb


# --- índice persistido ---


def test_el_indice_guardado_se_reutiliza(tmp_path):
    Indice(CHUNKS, tmp_path, CodificadorFalso()).densa()
    segundo = Indice(CHUNKS, tmp_path, CodificadorFalso())
    segundo.densa()
    assert not segundo.rearmado


def test_si_los_chunks_cambian_se_rearma(tmp_path):
    Indice(CHUNKS, tmp_path, CodificadorFalso()).densa()
    cambiados = CHUNKS[:-1] + [chunk("4", "Texto nuevo del artículo 4.")]
    otro = Indice(cambiados, tmp_path, CodificadorFalso())
    assert otro.densa().ntotal == 4
    assert otro.rearmado


def test_la_huella_cambia_con_el_texto():
    otros = CHUNKS[:-1] + [chunk("4", "otro")]
    textos = [c.texto_indexado for c in CHUNKS]
    assert huella(CHUNKS, textos) != huella(otros, [c.texto_indexado for c in otros])
    assert huella(CHUNKS, textos) == huella(list(CHUNKS), list(textos))


def test_el_titulo_de_la_norma_entra_al_indice(tmp_path):
    """El art. 3 no dice "farmacia habilitada"; el título de su norma sí."""
    titulos = {"ley-1-2000": "Ejercicio de la farmacia habilitada"}
    con = Indice(CHUNKS, tmp_path / "con", CodificadorFalso(), titulos=titulos)
    assert texto_para_indice(CHUNKS[0], titulos).startswith("Ejercicio de la farmacia habilitada\n")
    assert con.buscar("habilitada", modo="bm25")
    assert not Indice(CHUNKS, tmp_path / "sin", CodificadorFalso()).buscar(
        "habilitada", modo="bm25"
    )


def test_cambiar_el_titulo_rearma_el_indice(tmp_path):
    Indice(CHUNKS, tmp_path, CodificadorFalso()).densa()
    otro = Indice(CHUNKS, tmp_path, CodificadorFalso(), titulos={"ley-1-2000": "Título nuevo"})
    otro.densa()
    assert otro.rearmado


def test_sin_chunks_avisa(tmp_path):
    with pytest.raises(ValueError, match="normativa trocear"):
        Indice([], tmp_path)


# --- con los modelos reales y el corpus real ---


@pytest.fixture(scope="module")
def indice_real(tmp_path_factory):
    from normativa_salud_rag.corpus import DIR_PROCESSED, cargar_corpus

    ruta = DIR_PROCESSED / "chunks.jsonl"
    if not ruta.exists():
        pytest.skip("Falta data/processed/chunks.jsonl (correr `normativa trocear`)")
    titulos = {n.id: n.titulo for n in cargar_corpus()}
    return Indice(cargar_chunks(ruta), tmp_path_factory.mktemp("index"), titulos=titulos)


@pytest.mark.modelos
def test_real_21_bis_primero(indice_real):
    r = indice_real.buscar("artículo 21 bis de la ley 17.818", modo="rerank")
    assert r[0].chunk.chunk_id == "ley-17818:art-21-bis"


@pytest.mark.modelos
def test_real_pregunta_con_otras_palabras(indice_real):
    """Ni "veterinario" ni "estupefaciente" aparecen en la pregunta."""
    r = indice_real.buscar("¿Puede un médico de animales recetar morfina?", modo="rerank")
    assert r[0].chunk.chunk_id == "ley-17818:art-21"


# --- caché de la relectura ---


class ReleedorContador(ReleedorFalso):
    def __init__(self):
        self.pares_leidos = 0

    def predict(self, pares, **kw):
        self.pares_leidos += len(pares)
        return super().predict(pares, **kw)


def test_la_cache_devuelve_el_mismo_puntaje_sin_releer(tmp_path):
    real = ReleedorContador()
    cache = ReleedorConCache(lambda: real, tmp_path / "rerank.json", firma="m|256")
    pares = [("acceso de excepción", "acceso de excepción a medicamentos"), ("a", "b c")]
    primero = cache.predict(pares)
    segundo = ReleedorConCache(lambda: real, tmp_path / "rerank.json", firma="m|256").predict(pares)
    assert real.pares_leidos == 2
    assert list(primero) == list(segundo)


def test_la_cache_no_carga_el_modelo_si_tiene_todo(tmp_path):
    ReleedorConCache(ReleedorFalso, tmp_path / "r.json", firma="m").predict([("a", "a b")])

    def no_cargar():
        raise AssertionError("no debía cargar el modelo")

    assert list(ReleedorConCache(no_cargar, tmp_path / "r.json", firma="m").predict([("a", "a b")]))


def test_la_cache_solo_relee_los_pares_nuevos(tmp_path):
    real = ReleedorContador()
    cache = ReleedorConCache(lambda: real, tmp_path / "r.json", firma="m")
    cache.predict([("a", "x"), ("a", "y")])
    r = cache.predict([("a", "y"), ("a", "a z"), ("a", "x")])
    assert real.pares_leidos == 3
    assert list(r) == [0.0, 1.0, 0.0]


def test_otra_configuracion_del_releedor_no_usa_la_cache(tmp_path):
    real = ReleedorContador()
    ReleedorConCache(lambda: real, tmp_path / "r.json", firma="m|256").predict([("a", "a")])
    ReleedorConCache(lambda: real, tmp_path / "r.json", firma="m|512").predict([("a", "a")])
    assert real.pares_leidos == 2


def test_el_indice_con_cache_da_los_mismos_resultados(tmp_path):
    sin = Indice(CHUNKS, tmp_path / "a", CodificadorFalso(), ReleedorFalso())
    con = Indice(
        CHUNKS, tmp_path / "b", CodificadorFalso(), ReleedorFalso(), cache_busqueda=tmp_path
    )
    q = "receta electrónica de estupefacientes"
    esperado = [(r.chunk.chunk_id, r.puntaje) for r in sin.buscar(q)]
    for _ in range(2):
        assert [(r.chunk.chunk_id, r.puntaje) for r in con.buscar(q)] == esperado


def test_el_vector_de_la_pregunta_se_guarda(tmp_path):
    q = "receta electrónica de estupefacientes"
    a = Indice(CHUNKS, tmp_path / "i", CodificadorFalso(), ReleedorFalso(), cache_busqueda=tmp_path)
    esperado = [(r.chunk.chunk_id, r.puntaje) for r in a.buscar(q, modo="densa")]
    a.buscar(q)
    antes = CodificadorFalso.llamadas
    b = Indice(CHUNKS, tmp_path / "i", CodificadorFalso(), ReleedorFalso(), cache_busqueda=tmp_path)
    assert [(r.chunk.chunk_id, r.puntaje) for r in b.buscar(q, modo="densa")] == esperado
    b.buscar(q)
    assert CodificadorFalso.llamadas == antes
