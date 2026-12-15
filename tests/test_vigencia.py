"""Preguntas de vigencia ("¿sigue vigente la X?"): se responden con la lista verificada, sin modelo."""

import pytest
from test_indice import CodificadorFalso, ReleedorFalso

from normativa_salud_rag.corpus import normas_nombradas
from normativa_salud_rag.indice import Indice
from normativa_salud_rag.modelos import Chunk, Norma
from normativa_salud_rag.respuesta import Asistente, norma_consultada, responder_vigencia


def norma(id_: str, nombre: str, numero: str, anio: int, estado: str, **vig) -> Norma:
    return Norma.model_validate(
        {
            "id": id_,
            "nombre": nombre,
            "tipo": nombre.split()[0],
            "numero": numero,
            "anio": anio,
            "organismo": "ANMAT",
            "infoleg_id": 1,
            "url": f"https://example.org/{id_}",
            "texto": "original",
            "titulo": "Acceso de excepción",
            "articulos_esperados": 1,
            "vigencia": {"estado": estado, **vig},
        }
    )


NORMAS = {
    n.id: n
    for n in [
        norma(
            "disp-10401-2016",
            "Disp. ANMAT 10401/2016",
            "10401",
            2016,
            "derogada",
            derogada_por="disp-10874-2017",
        ),
        norma(
            "disp-10874-2017",
            "Disp. ANMAT 10874/2017",
            "10874",
            2017,
            "derogada",
            derogada_por="disp-4616-2019",
        ),
        norma(
            "disp-4616-2019",
            "Disp. ANMAT 4616/2019",
            "4616",
            2019,
            "vigente",
            verificado="2026-12-11",
        ),
        norma(
            "ley-17565-1967",
            "Ley 17.565",
            "17.565",
            1967,
            "modificada",
            modificada_por=["Ley 26.567"],
        ),
        norma("res-435-2011", "Res. 435/2011", "435", 2011, "desconocida"),
    ]
}


def ch(id_norma: str, art: str, texto: str) -> Chunk:
    return Chunk(
        chunk_id=f"{id_norma}:art-{art}",
        id_norma=id_norma,
        tipo="articulo",
        ruta=f"{NORMAS[id_norma].nombre} > Art. {art}",
        articulo=int(art),
        texto=texto,
        url=f"https://example.org/{id_norma}",
    )


CHUNKS = [
    ch("disp-10401-2016", "1", "Créase el régimen de acceso de excepción a medicamentos."),
    ch(
        "disp-10874-2017",
        "16",
        "ARTÍCULO 16.- Derógase la Disposición ANMAT Nro. 10.401/16 y sus "
        "Anexos, que serán reemplazados por lo aprobado por la presente disposición.",
    ),
    ch(
        "disp-4616-2019",
        "14",
        "ARTÍCULO 14°.- DEROGACIÓN DEL RÉGIMEN PREVIO\nDerógase la Disposición ANMAT N° 10874/17.",
    ),
    ch("ley-17565-1967", "1", "La preparación de recetas solo puede hacerse en farmacias."),
]


# --- qué norma nombra la pregunta ---


def test_nombrada_con_numero_suelto():
    assert normas_nombradas("¿Sigue vigente la 10401?", NORMAS, sueltos=True) == ["disp-10401-2016"]
    assert normas_nombradas("¿Sigue vigente la 10401?", NORMAS) == []


def test_los_numeros_cortos_sueltos_no_cuentan():
    assert normas_nombradas("¿está vigente el artículo 435?", NORMAS, sueltos=True) == []


@pytest.mark.parametrize(
    "pregunta",
    [
        "¿Sigue vigente la Disposición ANMAT 10401/2016?",
        "¿La disp 10874 está derogada?",
        "vigencia de la ley 17565",
        "¿Está en vigor la 4616?",
    ],
)
def test_reconoce_preguntas_de_vigencia(pregunta):
    assert norma_consultada(pregunta, NORMAS) is not None


@pytest.mark.parametrize(
    "pregunta",
    [
        "¿Qué dice la Disposición 4616/2019 sobre los plazos?",  # nombra una norma, no pregunta vigencia
        "¿Qué norma está vigente para el acceso de excepción?",  # no nombra ninguna
        "¿La 10401 o la 4616 está vigente?",  # nombra dos: que lo resuelva la búsqueda
    ],
)
def test_no_confunde_otras_preguntas(pregunta):
    assert norma_consultada(pregunta, NORMAS) is None


# --- la respuesta ---


def test_derogada_sigue_la_cadena_y_cita_los_articulos_que_derogan():
    r = responder_vigencia("¿Sigue vigente la 10401?", NORMAS["disp-10401-2016"], NORMAS, CHUNKS)
    assert r.estado == "responde"
    assert r.texto.startswith("No.")
    assert (
        "Disp. ANMAT 10874/2017" in r.texto
        and "Disp. ANMAT 4616/2019, que es la que rige hoy" in r.texto
    )
    assert [c.chunk_id for c in r.citas_validas] == [
        "disp-10874-2017:art-16",
        "disp-4616-2019:art-14",
    ]
    assert r.modelo == ""  # no pasó por el modelo de lenguaje
    assert any("DEROGADA" in a for a in r.avisos)


def test_vigente_dice_desde_cuando_se_verifico():
    r = responder_vigencia("¿vigente?", NORMAS["disp-4616-2019"], NORMAS, CHUNKS)
    assert r.estado == "responde"
    assert r.texto.startswith("Sí.") and "2026-12-11" in r.texto
    assert r.citas == []


def test_modificada_nombra_las_modificaciones():
    r = responder_vigencia("¿vigente?", NORMAS["ley-17565-1967"], NORMAS, CHUNKS)
    assert r.texto.startswith("Sí, con modificaciones.") and "Ley 26.567" in r.texto


def test_sin_verificar_no_se_presenta_como_vigente():
    r = responder_vigencia("¿vigente?", NORMAS["res-435-2011"], NORMAS, CHUNKS)
    assert r.estado == "sin_respuesta" and r.texto == ""
    assert "no está verificada" in r.motivo


def test_el_asistente_no_llama_al_modelo_para_la_vigencia(tmp_path):
    class SinModelo:
        def completar(self, *_):
            raise AssertionError("no debía llamar al modelo")

    indice = Indice(CHUNKS, tmp_path, CodificadorFalso(), ReleedorFalso())
    r = Asistente(indice, NORMAS, SinModelo()).responder("¿Sigue vigente la Disp. 10401/2016?")
    assert r.estado == "responde" and r.texto.startswith("No.")


def test_las_citas_armadas_por_el_codigo_no_cuentan_como_del_modelo():
    from normativa_salud_rag.eval_respuestas import CorridaRespuesta, resumir_respuestas
    from normativa_salud_rag.evaluacion import Pregunta

    r = responder_vigencia("¿vigente la 10401?", NORMAS["disp-10401-2016"], NORMAS, CHUNKS)
    assert r.por_datos
    p = Pregunta(
        id="t07",
        split="test",
        tipo="trampa_derogada",
        pregunta=r.pregunta,
        relevantes={"disp-10874-2017:art-16": 2},
    )
    s = resumir_respuestas("test", [CorridaRespuesta(p, r, NORMAS)])
    assert s.citas_emitidas == 0 and s.citas_validas == 0
    assert s.llamadas_nuevas == 0


def test_una_abstencion_sin_llamar_al_modelo_no_es_una_llamada_nueva():
    from normativa_salud_rag.eval_respuestas import CorridaRespuesta, resumir_respuestas
    from normativa_salud_rag.evaluacion import Pregunta
    from normativa_salud_rag.respuesta import Respuesta

    r = Respuesta("¿x?", "sin_respuesta", segundos=12.0)
    p = Pregunta(id="t30", split="test", tipo="sin_respuesta", pregunta="¿x?")
    assert resumir_respuestas("test", [CorridaRespuesta(p, r, NORMAS)]).llamadas_nuevas == 0
