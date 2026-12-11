"""Contra la página oficial real. Necesita internet: uv run pytest -m red"""

import pytest

from normativa_salud_rag.chunking import trocear
from normativa_salud_rag.corpus import cargar_corpus
from normativa_salud_rag.ingest import Descargador


@pytest.mark.red
def test_descarga_y_trocea_la_4616_real(tmp_path):
    norma = next(n for n in cargar_corpus() if n.id == "disp-4616-2019")
    ruta = Descargador(tmp_path).descargar(norma)
    chunks = trocear(norma, ruta.read_text(encoding="utf-8"))
    arts = {c.articulo for c in chunks if c.tipo == "articulo"}
    assert arts == set(range(1, norma.articulos_esperados + 1))
