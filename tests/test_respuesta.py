"""Respuesta con cita verificada y vigencia, con un modelo de lenguaje falso (sin red ni clave)."""

import json
import re

import pytest
from test_indice import CodificadorFalso, ReleedorFalso

from normativa_salud_rag.eval_respuestas import CorridaRespuesta, resumir_respuestas
from normativa_salud_rag.evaluacion import Pregunta
from normativa_salud_rag.indice import Indice
from normativa_salud_rag.llm import (
    Ajustes,
    Completado,
    CuotaAgotada,
    GroqLLM,
    LLMConCache,
    SinClave,
)
from normativa_salud_rag.modelos import Chunk, Norma
from normativa_salud_rag.respuesta import (
    Asistente,
    armar_contexto,
    aviso_vigencia,
    leer_json,
    norma_que_rige,
    verificar_cita,
)


def norma(id_: str, estado: str = "vigente", derogada_por: str | None = None, **extra) -> Norma:
    return Norma.model_validate(
        {
            "id": id_,
            "nombre": id_.replace("-", " ").title(),
            "tipo": "Disposición",
            "numero": "1",
            "anio": 2000,
            "organismo": "ANMAT",
            "infoleg_id": 1,
            "url": f"https://example.org/{id_}",
            "texto": extra.pop("texto", "original"),
            "titulo": "Acceso de excepción",
            "articulos_esperados": 1,
            "vigencia": {"estado": estado, "derogada_por": derogada_por, **extra},
        }
    )


NORMAS = {
    n.id: n
    for n in [
        norma("disp-1-2010", "derogada", "disp-2-2015"),
        norma("disp-2-2015", "derogada", "disp-3-2019"),
        norma("disp-3-2019"),
        norma("ley-5-1990", "modificada", modificada_por=["Decreto 9/1999"], texto="actualizado"),
    ]
}

TEXTO_VIEJO = (
    "Las asociaciones civiles sin fines de lucro pueden solicitar medicamentos por acceso de "
    "excepción para sus asociados."
)
TEXTO_VIGENTE = (
    "Pueden solicitar el acceso de excepción los médicos tratantes y los establecimientos "
    "asistenciales públicos o privados del país."
)


def ch(norma_id: str, art: str, texto: str) -> Chunk:
    return Chunk(
        chunk_id=f"{norma_id}:art-{art}",
        id_norma=norma_id,
        tipo="articulo",
        ruta=f"{NORMAS[norma_id].nombre} > Art. {art}",
        articulo=int(art),
        texto=texto,
        url=f"https://example.org/{norma_id}",
    )


CHUNKS = [
    ch("disp-1-2010", "1", TEXTO_VIEJO),
    ch("disp-2-2015", "1", "Se deroga la disposición anterior y se fija un nuevo trámite."),
    ch("disp-3-2019", "4", TEXTO_VIGENTE),
    ch("disp-3-2019", "9", "El trámite se presenta por la plataforma de expedientes."),
    ch(
        "ley-5-1990",
        "2",
        "Las farmacias deben tener un director técnico farmacéutico presente durante todo el "
        "horario de atención.",
    ),
]


class LLMFalso:
    """Devuelve una salida fija, o la que arme una función a partir del mensaje con fragmentos."""

    def __init__(self, salida):
        self.salida = salida
        self.llamadas: list[str] = []

    def completar(self, sistema: str, usuario: str) -> Completado:
        self.llamadas.append(usuario)
        salida = self.salida(usuario) if callable(self.salida) else self.salida
        texto = salida if isinstance(salida, str) else json.dumps(salida)
        return Completado(texto=texto, modelo="falso")


@pytest.fixture
def indice(tmp_path):
    return Indice(CHUNKS, tmp_path / "index", CodificadorFalso(), ReleedorFalso())


def responder(indice, salida, pregunta="¿Quién puede solicitar el acceso de excepción?"):
    llm = LLMFalso(salida)
    return Asistente(indice, NORMAS, llm).responder(pregunta), llm


# --- verificación de la cita ---


def test_cita_literal_es_valida():
    assert verificar_cita(
        "los médicos tratantes y los establecimientos asistenciales públicos", TEXTO_VIGENTE
    )[0]


def test_cita_tolera_espacios_comillas_y_mayusculas():
    cita = "“Pueden  solicitar el ACCESO de excepción\nlos médicos tratantes”"
    assert verificar_cita(cita, TEXTO_VIGENTE) == (True, "")


def test_cita_con_una_palabra_cambiada_no_vale():
    ok, motivo = verificar_cita(
        "los médicos tratantes y las clínicas asistenciales públicas", TEXTO_VIGENTE
    )
    assert not ok and motivo == "no está en el artículo"


def test_cita_corta_no_vale():
    assert verificar_cita("los médicos tratantes", TEXTO_VIGENTE) == (False, "menos de 8 palabras")


def test_cita_con_puntos_suspensivos_no_vale():
    assert not verificar_cita(
        "Pueden solicitar el acceso … establecimientos asistenciales públicos", TEXTO_VIGENTE
    )[0]


# --- vigencia ---


def test_cadena_de_derogaciones_llega_a_la_que_rige():
    assert norma_que_rige("disp-1-2010", NORMAS) == "disp-3-2019"
    assert norma_que_rige("disp-3-2019", NORMAS) is None


def test_cadena_circular_no_se_cuelga():
    ciclo = {
        "a": norma("a", "derogada", "b"),
        "b": norma("b", "derogada", "a"),
    }
    assert norma_que_rige("a", ciclo) is None


def test_aviso_de_derogada_nombra_la_que_rige():
    aviso = aviso_vigencia(NORMAS["disp-1-2010"], NORMAS)
    assert "DEROGADA por Disp 2 2015" in aviso and "hoy rige Disp 3 2019" in aviso


def test_aviso_de_modificada_con_texto_actualizado():
    aviso = aviso_vigencia(NORMAS["ley-5-1990"], NORMAS)
    assert "modificada (por Decreto 9/1999)" in aviso and "texto actualizado" in aviso


# --- contexto ---


def test_derogada_encontrada_suma_articulos_de_la_que_rige(indice):
    viejo = [r for r in indice.buscar("asociaciones civiles asociados", k=5)]
    assert viejo[0].chunk.id_norma == "disp-1-2010"
    contexto = armar_contexto("asociaciones civiles asociados", viejo[:1], NORMAS, indice)
    ids = [r.chunk.chunk_id for r in contexto]
    assert any(i.startswith("disp-3-2019") for i in ids)
    assert ids[-1] == "disp-1-2010:art-1"  # lo derogado va al final


def test_el_prompt_marca_la_norma_derogada(indice):
    salida = {"sin_respuesta": True, "motivo": "x"}
    _, llm = responder(indice, salida, "asociaciones civiles acceso de excepción")
    assert "(DEROGADA por Disp 2 2015; hoy rige Disp 3 2019)" in llm.llamadas[0]


# --- respuesta completa ---


def test_responde_con_cita_verificada_y_aviso(indice):
    salida = {
        "sin_respuesta": False,
        "respuesta": "Los médicos tratantes y los establecimientos asistenciales.",
        "citas": [
            {
                "fuente": "c1",
                "texto": "los médicos tratantes y los establecimientos asistenciales públicos",
            }
        ],
    }
    r, _ = responder(indice, salida)
    assert r.estado == "responde"
    assert r.citas_validas[0].chunk_id == "disp-3-2019:art-4"
    assert r.avisos == ["Disp 3 2019 está vigente."]


def test_cita_inventada_no_muestra_respuesta(indice):
    salida = {
        "sin_respuesta": False,
        "respuesta": "Cualquier persona.",
        "citas": [
            {
                "fuente": "c1",
                "texto": "cualquier persona puede solicitar el acceso de excepción sin receta",
            }
        ],
    }
    r, _ = responder(indice, salida)
    assert r.estado == "sin_cita"
    assert r.citas and not r.citas_validas


def test_fuente_inexistente_con_frase_inventada_no_vale(indice):
    frase = "cualquier ciudadano puede pedir el medicamento en la farmacia más cercana"
    salida = {"respuesta": "x", "citas": [{"fuente": "c99", "texto": frase}]}
    r, _ = responder(indice, salida)
    assert r.estado == "sin_cita" and r.citas[0].motivo == "fuente inexistente"


def test_frase_literal_con_fuente_equivocada_se_asigna_al_articulo_real(indice):
    def salida(usuario):
        vigente = re.search(r"\[(c\d+)\] Disp 3 2019 > Art\. 4", usuario).group(1)
        otra = "c1" if vigente != "c1" else "c2"
        return {"respuesta": "x", "citas": [{"fuente": otra, "texto": TEXTO_VIGENTE}]}

    r, _ = responder(indice, salida)
    assert r.estado == "responde"
    assert r.citas[0].chunk_id == "disp-3-2019:art-4" and r.citas[0].motivo.startswith("estaba en")


def test_cita_tolera_un_espacio_que_falta_en_la_fuente():
    fuente = "deberán llevar un libro registro de drogas sicotrópicasy de especialidades"
    cita = "deberán llevar un libro registro de drogas sicotrópicas y de especialidades"
    assert verificar_cita(cita, fuente)[0]
    assert not verificar_cita(cita.replace("libro", "cuaderno"), fuente)[0]


def test_el_modelo_puede_abstenerse(indice):
    r, _ = responder(indice, {"sin_respuesta": True, "motivo": "no está"})
    assert r.estado == "sin_respuesta" and r.motivo == "no está"


def test_bajo_el_umbral_no_se_llama_al_modelo(indice):
    r, llm = responder(indice, {"sin_respuesta": True}, "calendario nacional vacunación")
    assert r.estado == "sin_respuesta" and llm.llamadas == []


def test_salida_que_no_es_json(indice):
    r, _ = responder(indice, "Lo siento, no puedo.")
    assert r.estado == "sin_cita"


def test_cita_de_derogada_siempre_lleva_aviso(indice):
    def salida(usuario):
        fuente = re.search(r"\[(c\d+)\] Disp 1 2010", usuario).group(1)
        texto = "las asociaciones civiles sin fines de lucro pueden solicitar medicamentos"
        return {
            "respuesta": "La norma derogada lo permitía.",
            "citas": [{"fuente": fuente, "texto": texto}],
        }

    r, _ = responder(indice, salida, "asociaciones civiles acceso de excepción")
    assert r.estado == "responde"
    assert any("DEROGADA" in a for a in r.avisos)
    p = Pregunta(
        id="t",
        split="test",
        tipo="trampa_derogada",
        pregunta="x",
        relevantes={"disp-3-2019:art-4": 2},
    )
    corrida = CorridaRespuesta(p, r, NORMAS)
    assert corrida.derogada_como_vigente == 0
    assert not corrida.cita_gold  # citó la derogada: la trampa cuenta como fallada


def test_leer_json_con_cercos():
    assert leer_json('```json\n{"sin_respuesta": true}\n```') == {"sin_respuesta": True}
    assert leer_json('texto {"a": 1} más texto') == {"a": 1}
    assert leer_json("[1, 2]") is None


# --- caché y cuota ---


class Contador:
    def __init__(self):
        self.n = 0

    def completar(self, sistema, usuario):
        self.n += 1
        return Completado(texto=f"respuesta {self.n}", modelo="m")


def test_cache_no_repite_la_llamada(tmp_path):
    base = Contador()
    llm = LLMConCache(base, tmp_path, "v1")
    a = llm.completar("s", "u")
    b = llm.completar("s", "u")
    assert base.n == 1 and b.desde_cache and b.texto == a.texto
    LLMConCache(base, tmp_path, "v2").completar("s", "u")  # otro prompt: otra entrada
    assert base.n == 2


def test_sin_clave_avisa():
    with pytest.raises(SinClave):
        GroqLLM(Ajustes(groq_api_key="", _env_file=None))


class _Cliente:
    def __init__(self, error: Exception | None):
        self.error = error

    def invoke(self, _):
        if self.error:
            raise self.error
        return type("R", (), {"content": '{"sin_respuesta": true}'})()


def test_sin_cuota_pasa_al_siguiente_modelo(monkeypatch):
    llm = GroqLLM(Ajustes(groq_api_key="x", groq_modelos="a,b", _env_file=None))
    clientes = {"a": _Cliente(RuntimeError("Error code: 429 rate limit")), "b": _Cliente(None)}
    monkeypatch.setattr(llm, "_cliente", lambda m: clientes[m])
    assert llm.completar("s", "u").modelo == "b"


def test_modelo_retirado_pasa_al_siguiente(monkeypatch):
    llm = GroqLLM(Ajustes(groq_api_key="x", groq_modelos="a,b", _env_file=None))
    error = RuntimeError("Error code: 404 - {'error': {'code': 'model_not_found'}}")
    clientes = {"a": _Cliente(error), "b": _Cliente(None)}
    monkeypatch.setattr(llm, "_cliente", lambda m: clientes[m])
    assert llm.completar("s", "u").modelo == "b"


def test_otro_error_no_se_esconde(monkeypatch):
    llm = GroqLLM(Ajustes(groq_api_key="x", groq_modelos="a,b", _env_file=None))
    monkeypatch.setattr(llm, "_cliente", lambda m: _Cliente(ValueError("prompt inválido")))
    with pytest.raises(ValueError):
        llm.completar("s", "u")


def test_todos_sin_cuota(monkeypatch):
    llm = GroqLLM(Ajustes(groq_api_key="x", groq_modelos="a", _env_file=None))
    monkeypatch.setattr(llm, "_cliente", lambda m: _Cliente(RuntimeError("RateLimitError")))
    with pytest.raises(CuotaAgotada):
        llm.completar("s", "u")


# --- métricas ---


def test_resumen_de_respuestas(indice):
    buena = {
        "respuesta": "Médicos y establecimientos.",
        "citas": [
            {
                "fuente": "c1",
                "texto": "los médicos tratantes y los establecimientos asistenciales públicos",
            }
        ],
    }
    r_ok, _ = responder(indice, buena)
    r_abst, _ = responder(indice, {"sin_respuesta": True}, "calendario nacional vacunación")
    con = Pregunta(
        id="a",
        split="test",
        tipo="trampa_derogada",
        pregunta="x",
        relevantes={"disp-3-2019:art-4": 2},
    )
    sin = Pregunta(id="b", split="test", tipo="sin_respuesta", pregunta="y")
    s = resumir_respuestas(
        "test", [CorridaRespuesta(con, r_ok, NORMAS), CorridaRespuesta(sin, r_abst, NORMAS)]
    )
    assert (s.citas_validas, s.citas_emitidas) == (1, 1)
    assert (s.abstenciones_correctas, s.sin_respuesta) == (1, 1)
    assert (s.falsas_abstenciones, s.trampas_falladas, s.con_cita_relevante) == (0, 0, 1)


# --- artículo partido en frases (variante en-frases) ---

ART_4 = (
    "Artículo 4° — En las farmacias no se podrá introducir modificación en las modalidades de sus "
    "prestaciones, sin autorización previa de la autoridad sanitaria. Los cambios en denominación "
    "o razón social deberán ser notificados a la autoridad sanitaria.\n"
    "(Artículo sustituido por art. 315 del Decreto N° 70/2023 B.O. 21/12/2023.)"
)


def test_en_frases_separa_reglas_y_no_corta_abreviaturas():
    from normativa_salud_rag.indice import Resultado
    from normativa_salud_rag.respuesta import en_frases

    r = Resultado(1, ch("ley-5-1990", "4", ART_4), 0.9)
    partes = en_frases([r])
    assert [p.chunk.texto[:20] for p in partes] == [
        "Artículo 4° — En las",
        "Los cambios en denom",
        "(Artículo sustituido",
    ]
    assert partes[2].chunk.texto.endswith("B.O. 21/12/2023.)")
    assert {p.chunk.chunk_id for p in partes} == {"ley-5-1990:art-4"}
    assert partes[1].chunk.ruta.endswith("Art. 4, frase 2")
    assert r.chunk.texto == ART_4  # el original no se toca


def test_con_frases_la_cita_va_al_articulo_entero(tmp_path):
    chunks = [*CHUNKS, ch("ley-5-1990", "4", ART_4)]
    idx = Indice(chunks, tmp_path / "index", CodificadorFalso(), ReleedorFalso())
    salida = {
        "respuesta": "No: el cambio de nombre se notifica.",
        "citas": [
            {
                "fuente": "c2",
                "texto": "Los cambios en denominación o razón social deberán "
                "ser notificados a la autoridad sanitaria.",
            }
        ],
    }

    def fuente_de_la_frase(usuario: str):
        n = re.search(r"\[c(\d+)\][^\n]*Art\. 4, frase 2", usuario)
        assert n, "el modelo tiene que ver la frase 2 como fragmento propio"
        salida["citas"][0]["fuente"] = f"c{n.group(1)}"
        return salida

    llm = LLMFalso(fuente_de_la_frase)
    r = Asistente(idx, NORMAS, llm, frases=True).responder("¿Hay que avisar el cambio de nombre?")
    assert r.estado == "responde"
    assert [c.chunk_id for c in r.citas_validas] == ["ley-5-1990:art-4"]
    assert all(", frase" not in x.chunk.ruta for x in r.contexto)
