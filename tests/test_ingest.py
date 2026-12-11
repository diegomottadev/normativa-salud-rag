"""Descarga (RF-01) sin red: un servidor falso (httpx.MockTransport) y un reloj falso."""

import itertools

import httpx
import pytest

from normativa_salud_rag.ingest import Descargador, ErrorDefinitivo, IngestaIncompleta
from normativa_salud_rag.modelos import Norma, Vigencia

PAGINA = (
    "<html><article><h2>Texto original de la norma</h2><p>ARTÍCULO 1° — Uno.</p></article></html>"
)


def norma(i: int) -> Norma:
    return Norma(
        id=f"norma-{i}",
        nombre=f"Norma {i}",
        tipo="Disposición",
        numero=str(i),
        anio=2020,
        organismo="ANMAT",
        infoleg_id=i,
        url=f"https://www.argentina.gob.ar/normativa/nacional/norma-{i}/texto",
        texto="original",
        titulo="Prueba",
        articulos_esperados=1,
        vigencia=Vigencia(estado="vigente"),
    )


class Reloj:
    """Reloj falso: dormir() avanza el tiempo al instante y registra la espera."""

    def __init__(self):
        self.t = 1000.0
        self.esperas: list[float] = []

    def __call__(self) -> float:
        return self.t

    def dormir(self, segundos: float) -> None:
        self.esperas.append(segundos)
        self.t += segundos


def descargador(tmp_path, respuestas: dict[int, list[int]], reloj: Reloj, pedidos: list):
    """`respuestas[i]` = códigos HTTP que devuelve la norma i, en orden (el último se repite)."""

    def manejar(request: httpx.Request) -> httpx.Response:
        pedidos.append((reloj.t, str(request.url)))
        i = int(str(request.url).split("norma-")[1].split("/")[0])
        codigos = respuestas[i]
        codigo = codigos.pop(0) if len(codigos) > 1 else codigos[0]
        return httpx.Response(codigo, text=PAGINA if codigo == 200 else "error")

    cliente = httpx.Client(transport=httpx.MockTransport(manejar))
    return Descargador(tmp_path, cliente=cliente, reloj=reloj, dormir=reloj.dormir)


def test_entre_pedidos_pasan_al_menos_10_segundos(tmp_path):
    reloj, pedidos = Reloj(), []
    d = descargador(tmp_path, {1: [200], 2: [200], 3: [200]}, reloj, pedidos)
    d.descargar_todas([norma(1), norma(2), norma(3)])
    instantes = [t for t, _ in pedidos]
    assert len(instantes) == 3
    assert all(b - a >= 10 for a, b in itertools.pairwise(instantes))


def test_reintenta_un_error_500_y_respeta_la_pausa(tmp_path):
    reloj, pedidos = Reloj(), []
    d = descargador(tmp_path, {1: [500, 503, 200]}, reloj, pedidos)
    ruta = d.descargar(norma(1))
    assert len(pedidos) == 3
    assert "Texto original de la norma" in ruta.read_text(encoding="utf-8")
    instantes = [t for t, _ in pedidos]
    assert all(b - a >= 10 for a, b in itertools.pairwise(instantes))


def test_un_404_no_se_reintenta(tmp_path):
    reloj, pedidos = Reloj(), []
    d = descargador(tmp_path, {1: [404]}, reloj, pedidos)
    with pytest.raises(ErrorDefinitivo, match="404"):
        d.descargar(norma(1))
    assert len(pedidos) == 1


def test_una_pagina_que_no_es_una_norma_es_un_error(tmp_path):
    reloj, pedidos = Reloj(), []
    d = descargador(tmp_path, {1: [200]}, reloj, pedidos)
    d.cliente = httpx.Client(
        transport=httpx.MockTransport(lambda r: httpx.Response(200, text="<p>Buscador</p>"))
    )
    with pytest.raises(ErrorDefinitivo, match="no tiene el texto de una norma"):
        d.descargar(norma(1))


def test_si_falta_una_norma_sigue_con_las_demas_y_dice_cual_falta(tmp_path):
    reloj, pedidos = Reloj(), []
    d = descargador(tmp_path, {1: [200], 2: [500], 3: [200]}, reloj, pedidos)
    with pytest.raises(IngestaIncompleta) as e:
        d.descargar_todas([norma(1), norma(2), norma(3)])
    assert list(e.value.fallidas) == ["norma-2"]
    assert "norma-2" in str(e.value) and "HTTP 500" in str(e.value)
    assert (tmp_path / "norma-1.html").exists() and (tmp_path / "norma-3.html").exists()
    assert not (tmp_path / "norma-2.html").exists()
    assert len([u for _, u in pedidos if "norma-2/" in u]) == 3  # se reintentó antes de rendirse


def test_lo_ya_descargado_no_se_vuelve_a_pedir(tmp_path):
    reloj, pedidos = Reloj(), []
    d = descargador(tmp_path, {1: [200]}, reloj, pedidos)
    d.descargar(norma(1))
    d.descargar(norma(1))
    assert len(pedidos) == 1


def test_un_error_de_red_se_reintenta(tmp_path):
    reloj, intentos = Reloj(), []

    def manejar(request):
        intentos.append(1)
        if len(intentos) < 2:
            raise httpx.ConnectTimeout("timeout", request=request)
        return httpx.Response(200, text=PAGINA)

    d = Descargador(
        tmp_path,
        cliente=httpx.Client(transport=httpx.MockTransport(manejar)),
        reloj=reloj,
        dormir=reloj.dormir,
    )
    d.descargar(norma(1))
    assert len(intentos) == 2


def test_la_pausa_vale_tambien_entre_dos_corridas(tmp_path):
    reloj, pedidos = Reloj(), []
    descargador(tmp_path, {1: [200], 2: [200]}, reloj, pedidos).descargar(norma(1))
    reloj.t += 3  # otra corrida del comando, 3 s después
    descargador(tmp_path, {1: [200], 2: [200]}, reloj, pedidos).descargar(norma(2))
    assert pedidos[1][0] - pedidos[0][0] >= 10
