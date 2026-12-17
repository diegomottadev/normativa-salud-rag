"""Variantes del asistente y su comparación, sin red ni modelos."""

import pytest
from test_respuesta import NORMAS, TEXTO_VIGENTE, LLMFalso, indice  # noqa: F401

from normativa_salud_rag.eval_respuestas import CorridaRespuesta
from normativa_salud_rag.evaluacion import Pregunta
from normativa_salud_rag.respuesta import SISTEMA, Asistente, Cita, Respuesta
from normativa_salud_rag.variantes import (
    BASE,
    VARIANTES,
    _cambiar,
    elegir,
    informe_variantes,
    veredicto,
)

GOLD = "disp-3-2019:art-4"


def corrida(id_: str, citado: str | None, modelo: str = "m") -> CorridaRespuesta:
    p = Pregunta(id=id_, split="dev", tipo="parafrasis", pregunta="¿x?", relevantes={GOLD: 2})
    if citado is None:
        return CorridaRespuesta(p, Respuesta("¿x?", "sin_respuesta", motivo="no está"), NORMAS)
    r = Respuesta("¿x?", "responde", texto="Sí.", modelo=modelo)
    r.citas = [Cita("c1", TEXTO_VIGENTE, citado, True)]
    return CorridaRespuesta(p, r, NORMAS)


def test_la_base_va_siempre_primero_y_sin_repetir():
    assert [v.nombre for v in elegir("umbral-bajo, base")] == [BASE, "umbral-bajo"]
    assert [v.nombre for v in elegir("")] == list(VARIANTES)


def test_variante_desconocida():
    with pytest.raises(ValueError, match="no-existe"):
        elegir("no-existe")


def test_cada_variante_cambia_una_sola_cosa():
    base = VARIANTES[BASE]
    for v in VARIANTES.values():
        cambios = [
            v.sistema != base.sistema,
            v.umbral != base.umbral,
            (v.k_contexto, v.max_contexto) != (base.k_contexto, base.max_contexto),
            v.frases != base.frases,
        ]
        assert sum(cambios) == (v.nombre != BASE)
        assert (v.version_prompt != base.version_prompt) == (v.sistema != base.sistema)


def test_cambiar_falla_si_el_prompt_base_ya_no_tiene_el_texto():
    with pytest.raises(ValueError):
        _cambiar(SISTEMA, "texto que no está", "x")


def test_veredicto():
    bien, mal = corrida("a", GOLD), corrida("a", None)
    bien_b, mal_b = corrida("b", GOLD), corrida("b", None)
    assert veredicto([mal, bien_b], [bien, bien_b]) == "**candidata**: mejora a"
    assert veredicto([mal, bien_b], [bien, mal_b]) == "no: mejora a; empeora b"
    assert veredicto([bien], [bien]) == "sin diferencia"
    with pytest.raises(ValueError):
        veredicto([bien], [bien_b])


def test_informe_avisa_limites_y_mezcla_de_modelos():
    texto = informe_variantes(
        {BASE: [corrida("a", None)], "umbral-bajo": [corrida("a", GOLD, "m1")]}, ["x"]
    )
    assert "**candidata**: mejora a" in texto and "No respondió: no está" in texto
    assert "dev no tiene trampas de normas modificadas" in texto
    assert "más de un modelo" not in texto
    mezcla = informe_variantes(
        {BASE: [corrida("a", GOLD, "m1")], "umbral-bajo": [corrida("a", GOLD, "m2")]}, ["x"]
    )
    assert "más de un modelo (m1, m2)" in mezcla


def test_el_asistente_usa_los_parametros_de_la_variante(indice):  # noqa: F811
    class Espia(LLMFalso):
        def completar(self, sistema, usuario):
            self.sistema = sistema
            return super().completar(sistema, usuario)

    llm = Espia({"sin_respuesta": True, "motivo": "x"})
    pregunta = "¿Quién puede solicitar el acceso de excepción?"
    Asistente(indice, NORMAS, llm, sistema="otro", max_contexto=1).responder(pregunta)
    assert llm.sistema == "otro"
    assert "[c1]" in llm.llamadas[0] and "[c2]" not in llm.llamadas[0]
    Asistente(indice, NORMAS, llm, umbral=float("inf")).responder(pregunta)
    assert len(llm.llamadas) == 1


def test_cita_bien_pero_dice_mal():
    p = Pregunta(
        id="a",
        split="dev",
        tipo="trampa_modificada",
        pregunta="¿Hay que pedir permiso?",
        relevantes={GOLD: 2},
        debe_decir=["notific"],
        no_debe_decir=[r"^s[ií]\b"],
    )

    def con(texto: str) -> CorridaRespuesta:
        r = Respuesta(p.pregunta, "responde", texto=texto, modelo="m")
        r.citas = [Cita("c1", TEXTO_VIGENTE, GOLD, True)]
        return CorridaRespuesta(p, r, NORMAS)

    mal, bien = con("Sí, hay que notificar."), con("No, alcanza con notificarlo.")
    assert mal.cita_gold and mal.resultado == "dice mal" and bien.resultado == "ok"
    assert con("No.").errores_de_contenido == ["falta /notific/"]
    assert veredicto([mal], [bien]) == "**candidata**: mejora a"
    assert "1/1 (100 %)" in informe_variantes({BASE: [mal]}, ["x"])


def test_control_con_expresion_invalida():
    with pytest.raises(ValueError, match="expresión inválida"):
        Pregunta(id="a", split="dev", tipo="directa", pregunta="x", debe_decir=["("])
