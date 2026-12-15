"""Datos (números) de la respuesta que no aparecen en ninguna de sus citas válidas."""

from normativa_salud_rag.respuesta import Cita, Respuesta, datos_sin_cita


def resp(texto: str, *citas: str) -> Respuesta:
    return Respuesta(
        "¿?", "responde", texto=texto, citas=[Cita("c1", c, "x:art-1", True) for c in citas]
    )


CITA_90 = "se autorizará la cantidad adecuada para cubrir un periodo máximo de 90 (NOVENTA) días"


def test_dato_citado_no_cuenta():
    assert datos_sin_cita(resp("Se autoriza hasta 90 días.", CITA_90)) == []


def test_dato_sin_cita():
    r = resp("Hasta 90 días, o 180 días para tratamientos prolongados.", CITA_90)
    assert datos_sin_cita(r) == ["180"]


def test_nombres_de_normas_y_articulos_no_son_datos():
    r = resp(
        "Según la Disposición ANMAT 4616/2019, Art. 5, y la Ley 17.565, hasta 90 días.", CITA_90
    )
    assert datos_sin_cita(r) == []


def test_punto_de_miles():
    r = resp("La multa llega a 1.000.000 de pesos.", "multa de hasta 1000000 de pesos según la ley")
    assert datos_sin_cita(r) == []


def test_las_citas_invalidas_no_respaldan():
    r = Respuesta(
        "¿?", "responde", texto="Hasta 90 días.", citas=[Cita("c1", CITA_90, None, False)]
    )
    assert datos_sin_cita(r) == ["90"]


def test_el_resumen_cuenta_respuestas_con_datos_sin_cita():
    from normativa_salud_rag.eval_respuestas import CorridaRespuesta, resumir_respuestas
    from normativa_salud_rag.evaluacion import Pregunta

    p = Pregunta(id="d1", split="dev", tipo="parafrasis", pregunta="¿?", relevantes={"x:art-1": 2})
    buena = resp("Hasta 90 días.", CITA_90)
    mala = resp("Hasta 90 días, o 180 en tratamientos largos.", CITA_90)
    for r in (buena, mala):
        r.modelo = "falso"
    s = resumir_respuestas("dev", [CorridaRespuesta(p, buena, {}), CorridaRespuesta(p, mala, {})])
    assert (s.con_datos_sin_cita, s.respondidas_por_modelo) == (1, 2)
