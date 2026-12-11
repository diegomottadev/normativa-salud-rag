"""La lista de normas (data/corpus.yaml) es válida y coherente consigo misma."""

import pytest

from normativa_salud_rag.corpus import cargar_corpus


@pytest.fixture(scope="module")
def normas():
    return cargar_corpus()


def test_el_corpus_carga_y_los_ids_son_unicos(normas):
    assert len(normas) >= 5
    assert len({n.id for n in normas}) == len(normas)


def test_la_cadena_de_la_demo_esta_completa(normas):
    por_id = {n.id: n for n in normas}
    assert por_id["disp-10401-2016"].vigencia.derogada_por == "disp-10874-2017"
    assert por_id["disp-10874-2017"].vigencia.derogada_por == "disp-4616-2019"
    assert por_id["disp-4616-2019"].vigencia.estado == "vigente"


def test_toda_derogacion_apunta_a_una_norma_del_corpus(normas):
    ids = {n.id for n in normas}
    for n in normas:
        if n.vigencia.estado == "derogada":
            assert n.vigencia.derogada_por in ids, n.id


def test_la_url_corresponde_al_id_de_infoleg_y_al_tipo_de_texto(normas):
    for n in normas:
        sufijo = "actualizacion" if n.texto == "actualizado" else "texto"
        assert n.url.endswith(f"/norma-{n.infoleg_id}/{sufijo}"), n.id
