"""Chunking por artículo (RF-02) sobre una página de ejemplo con las trampas de las páginas reales."""

import functools
import operator
from pathlib import Path

import pytest

from normativa_salud_rag import chunking
from normativa_salud_rag.chunking import extraer_lineas, trocear
from normativa_salud_rag.modelos import Norma, Vigencia

HTML = (Path(__file__).parent / "fixtures" / "norma_ejemplo.html").read_text(encoding="utf-8")


def norma(**cambios) -> Norma:
    datos = {
        "id": "disp-1-2020",
        "nombre": "Disp. 1/2020",
        "tipo": "Disposición",
        "numero": "1",
        "anio": 2020,
        "organismo": "ANMAT",
        "infoleg_id": 1,
        "url": "https://www.argentina.gob.ar/normativa/nacional/norma-1/texto",
        "texto": "original",
        "titulo": "Régimen de prueba",
        "articulos_esperados": 5,
        "vigencia": Vigencia(estado="vigente"),
    }
    return Norma(**(datos | cambios))


@pytest.fixture(scope="module")
def chunks():
    return trocear(norma(), HTML)


def articulos(chunks):
    return [c for c in chunks if c.tipo == "articulo" and ":anexo-" not in c.chunk_id]


def test_un_chunk_por_articulo_y_en_orden(chunks):
    assert [c.articulo for c in articulos(chunks)] == [1, 2, 3, 4, 5]


def test_encabezados_partidos_se_reconocen(chunks):
    por_art = {c.articulo: c for c in articulos(chunks)}
    assert por_art[2].texto.startswith("Art. 2º —")
    assert por_art[3].texto.startswith("Art. 3º —")


def test_una_mencion_a_otro_articulo_no_corta_el_texto(chunks):
    art3 = next(c for c in chunks if c.chunk_id == "disp-1-2020:art-3")
    assert "Artículo 5 de la Ley 17.565" in art3.texto


def test_la_ruta_lleva_norma_capitulo_y_articulo(chunks):
    art4 = next(c for c in chunks if c.chunk_id == "disp-1-2020:art-4")
    assert art4.ruta == "Disp. 1/2020 > CAPITULO II: TRÁMITE > Art. 4"
    assert art4.texto_indexado.startswith(art4.ruta + "\n")


def test_las_notas_de_infoleg_van_aparte(chunks):
    art1 = next(c for c in chunks if c.chunk_id == "disp-1-2020:art-1")
    assert art1.notas == [
        "(Nota Infoleg: Por Circular N° 9/2021 se establece que el plazo podrá extenderse.)"
    ]
    assert all("Nota Infoleg" not in c.texto for c in chunks)


def test_queda_afuera_lo_que_no_es_la_norma(chunks):
    todo = "\n".join(c.texto for c in chunks)
    for ajeno in (
        "Menú del sitio",
        "pie de página",
        "Sanción:",
        "e. 04/06/2020",
        "Archivos anexos",
        "(pdf)",
    ):
        assert ajeno not in todo


def test_considerandos_y_anexo_con_texto(chunks):
    ids = [c.chunk_id for c in chunks]
    assert ids[0] == "disp-1-2020:considerandos"
    anexo = next(c for c in chunks if c.tipo == "anexo")
    assert anexo.chunk_id == "disp-1-2020:anexo-I"
    assert anexo.ruta == "Disp. 1/2020 > Anexo I"
    assert "DECLARACIÓN JURADA" in anexo.texto


def test_un_articulo_largo_se_divide_por_incisos_sin_perder_texto(monkeypatch):
    completo = next(c for c in trocear(norma(), HTML) if c.chunk_id == "disp-1-2020:art-4")
    monkeypatch.setattr(chunking, "LIMITE_PALABRAS", 12)
    chunks = trocear(norma(), HTML)
    partes = [c for c in chunks if c.articulo == 4 and c.tipo == "articulo"]
    assert len(partes) > 1
    assert [c.parte for c in partes] == [f"{k}/{len(partes)}" for k in range(1, len(partes) + 1)]
    assert partes[1].texto.startswith(("a)", "b)"))
    # Unidas, las partes reconstruyen el artículo completo.
    assert "\n".join(p.texto for p in partes) == completo.texto


def test_un_inciso_que_solo_pasa_el_limite_se_divide_por_parrafo(monkeypatch):
    monkeypatch.setattr(chunking, "LIMITE_PALABRAS", 4)
    lineas = [
        "intro uno",
        "a) dos tres",
        "cuatro cinco",
        "b) seis",
    ]  # el inciso a) tiene 5 palabras
    partes = chunking._empaquetar(lineas, lambda l: l[1:2] == ")")
    assert partes == [["intro uno"], ["a) dos tres"], ["cuatro cinco", "b) seis"]]
    assert functools.reduce(operator.iadd, partes, []) == lineas


HTML_2 = (Path(__file__).parent / "fixtures" / "norma_ejemplo_2.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def chunks_2():
    return trocear(norma(id="ley-1-1968", nombre="Ley 1", articulos_esperados=6), HTML_2)


def por_id(chunks, chunk_id):
    return next(c for c in chunks if c.chunk_id == chunk_id)


def test_articulo_bis_es_su_propio_chunk(chunks_2):
    bis = por_id(chunks_2, "ley-1-1968:art-2-bis")
    assert (bis.articulo, bis.sufijo) == (2, "bis")
    assert (
        bis.ruta == "Ley 1 > TITULO I — De las Farmacias > CAPITULO I - GENERALIDADES > Art. 2 bis"
    )
    assert bis.texto.startswith("Artículo 2 bis.-")
    assert "bis" not in por_id(chunks_2, "ley-1-1968:art-2").texto


def test_articulo_mal_numerado_en_la_fuente_toma_su_lugar(chunks_2):
    # Ley 17.565: entre el 46 y el 48 la fuente dice "Artículo 17.". Si el encabezado que sigue es
    # el esperado + 1, el mal numerado es el esperado: no se pierden los artículos siguientes.
    numerados = [c.articulo for c in articulos(chunks_2) if c.sufijo is None]
    assert numerados == [1, 2, 3, 4, 5, 6]
    assert por_id(chunks_2, "ley-1-1968:art-4").texto.startswith("Artículo 3. — La autoridad")


def test_un_titulo_nuevo_cierra_el_capitulo_anterior(chunks_2):
    # Ley 17.565: sin esto, el art. 46 (sanciones) quedaba bajo "CAPITULO III — De la Dirección Técnica".
    assert por_id(chunks_2, "ley-1-1968:art-1").ruta == (
        "Ley 1 > TITULO I — De las Farmacias > CAPITULO I - GENERALIDADES > Art. 1"
    )
    assert (
        por_id(chunks_2, "ley-1-1968:art-5").ruta
        == "Ley 1 > TITULO II — De la Prescripción > Art. 5"
    )


def test_nota_infoleg_de_varias_lineas_queda_entera_aparte(chunks_2):
    art5 = por_id(chunks_2, "ley-1-1968:art-5")
    assert art5.texto == "Artículo 5. — Las acciones prescriben a los cinco años."
    assert len(art5.notas) == 1
    assert art5.notas[0].endswith("- Resolución Nº 885/1976 B.O. 01/09/1976.)")


def test_encabezado_sin_espacio_antes_del_numero(chunks_2):
    assert por_id(chunks_2, "ley-1-1968:art-6").texto == "ARTICULO6.- Comuníquese."


def test_listas_anexas_son_anexos_propios(chunks_2):
    lista1 = por_id(chunks_2, "ley-1-1968:anexo-lista-I")
    assert lista1.ruta == "Ley 1 > Lista I"
    assert lista1.texto.splitlines() == [
        "LISTAS",
        "ENUMERACION DE LOS ESTUPEFACIENTES INCLUIDOS EN LA LISTA I",
        "Acetilmetadol",
    ]
    assert "Codeína" in por_id(chunks_2, "ley-1-1968:anexo-lista-II").texto
    assert "LISTAS" not in por_id(chunks_2, "ley-1-1968:art-6").texto


def test_sin_marca_de_inicio_usa_todo_el_article():
    html = "<article><p>ARTÍCULO 1° — Único.</p></article>"
    assert extraer_lineas(html) == ["ARTÍCULO 1° — Único."]
