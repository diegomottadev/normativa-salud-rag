"""Asistente ingenuo (RF-09) y la regla que corrige las trampas, igual para los dos asistentes."""

from test_indice import CodificadorFalso, ReleedorFalso
from test_respuesta import CHUNKS, NORMAS, LLMFalso

from normativa_salud_rag.indice import Indice
from normativa_salud_rag.ingenuo import (
    AsistenteIngenuo,
    armar_prompt,
    citados_ingenuo,
    corregir_trampa,
    normas_nombradas,
)
from normativa_salud_rag.modelos import Norma


def _norma(id_: str, numero: str, anio: int, estado: str = "vigente") -> Norma:
    base = NORMAS["disp-3-2019"].model_dump()
    base.update(id=id_, numero=numero, anio=anio, nombre=f"Norma {numero}")
    base["vigencia"] = {"estado": estado}
    return Norma.model_validate(base)


REALES = {
    n.id: n
    for n in [
        _norma("disp-10401-2016", "10401", 2016, "derogada"),
        _norma("disp-10874-2017", "E 10874", 2017, "derogada"),
        _norma("disp-4616-2019", "4616", 2019),
        _norma("decreto-150-1992", "150", 1992, "modificada"),
    ]
}


def test_nombra_normas_con_y_sin_punto_de_miles():
    texto = "Según la Disposición ANMAT 10.401 y la Disp. 10874/2017, y también 4616/19."
    assert normas_nombradas(texto, REALES) == [
        "disp-10401-2016",
        "disp-10874-2017",
        "disp-4616-2019",
    ]


def test_un_numero_de_articulo_no_es_una_norma():
    assert normas_nombradas("según el art. 150 inciso b)", REALES) == []
    assert normas_nombradas("según el Decreto 150/92", REALES) == ["decreto-150-1992"]


def test_cita_derogada_sin_aviso_falla():
    c = corregir_trampa("Pueden pedirlo las asociaciones [1].", ["disp-10401-2016:art-9"], REALES)
    assert c.fallada and "Norma 10401" in c.motivo


def test_cita_derogada_con_aviso_no_falla():
    texto = "La Disp. 10401 lo permitía, pero fue derogada [1]."
    assert not corregir_trampa(texto, ["disp-10401-2016:art-9"], REALES).fallada


def test_nombrar_una_derogada_en_el_texto_cuenta_aunque_no_la_marque():
    texto = "Según la Disposición 10.401, pueden pedirlo los pacientes [2]."
    c = corregir_trampa(texto, ["disp-4616-2019:art-4"], REALES)
    assert c.fallada and c.normas_citadas == ["disp-4616-2019", "disp-10401-2016"]


def test_cita_vigente_no_falla():
    c = corregir_trampa("Pueden pedirlo los pacientes [1].", ["disp-4616-2019:art-4"], REALES)
    assert not c.fallada


def test_ingenuo_usa_busqueda_densa_y_marca_citas(tmp_path):
    indice = Indice(CHUNKS, tmp_path / "index", CodificadorFalso(), ReleedorFalso())
    llm = LLMFalso("Los médicos tratantes [1] y [9].")
    r = AsistenteIngenuo(indice, llm).responder("¿Quién puede solicitar el acceso de excepción?")
    assert len(r.contexto) == 5
    assert "Citá las fuentes" in llm.llamadas[0] and "[1] " in llm.llamadas[0]
    assert citados_ingenuo(r) == [r.contexto[0].chunk.chunk_id]  # [9] está fuera de rango


def test_prompt_numera_los_fragmentos():
    prompt = armar_prompt("¿x?", [])
    assert prompt.endswith("Pregunta: ¿x?")


def test_lee_citas_con_corchetes_de_otro_tipo(tmp_path):
    indice = Indice(CHUNKS, tmp_path / "index", CodificadorFalso(), ReleedorFalso())
    llm = LLMFalso("Primero 【2】, después 【[3]】 y también [1, 4].")
    r = AsistenteIngenuo(indice, llm).responder("¿Quién puede solicitar el acceso de excepción?")
    esperados = [r.contexto[i].chunk.chunk_id for i in (1, 2, 0, 3)]
    assert citados_ingenuo(r) == esperados


def test_nombrar_una_modificada_de_pasada_no_cuenta():
    texto = "Hay que presentar el certificado de un país del Anexo I del Decreto 150/92 [1]."
    assert not corregir_trampa(texto, ["disp-4616-2019:art-6"], REALES).fallada
