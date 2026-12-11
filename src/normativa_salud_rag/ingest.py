"""Descarga de las normas del corpus desde argentina.gob.ar/normativa.

Reglas (PRD §6.1 y §7, RF-01):
- un pedido cada `crawl_delay` segundos (robots.txt del sitio: Crawl-delay: 10), también entre reintentos
  y entre dos corridas seguidas del comando;
- reintento ante error 5xx o falla de red; nunca ante 404 (un 404 es un id mal anotado);
- caché en disco: lo ya descargado no se vuelve a pedir;
- si al final falta alguna norma, error explícito con la lista de las que faltan.
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from normativa_salud_rag.modelos import Norma

log = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (compatible; normativa-rag/0.1)"  # genérico: no identifica a nadie
MARCAS_DE_NORMA = ("Texto original de la norma", "Texto actualizado de la norma")


class ErrorTransitorio(Exception):
    """Error que puede pasar solo (5xx, timeout, conexión): se reintenta."""


class ErrorDefinitivo(Exception):
    """Error que no se arregla reintentando (404, página que no es una norma)."""


class IngestaIncompleta(Exception):
    def __init__(self, fallidas: dict[str, str]):
        self.fallidas = fallidas
        detalle = "; ".join(f"{i}: {motivo}" for i, motivo in fallidas.items())
        super().__init__(f"Faltan {len(fallidas)} norma(s): {detalle}")


@dataclass
class Descargador:
    dir_raw: Path
    cliente: httpx.Client = field(
        default_factory=lambda: httpx.Client(
            headers={"User-Agent": USER_AGENT}, timeout=30.0, follow_redirects=True
        )
    )
    crawl_delay: float = 10.0
    intentos: int = 3
    reloj: Callable[[], float] = time.time  # hora real: se compara entre corridas del comando
    dormir: Callable[[float], None] = time.sleep

    @property
    def marca_ultimo_pedido(self) -> Path:
        """La hora del último pedido queda en disco: la pausa vale también entre dos corridas."""
        return self.dir_raw / ".ultimo_pedido"

    def ruta_cache(self, norma: Norma) -> Path:
        return self.dir_raw / f"{norma.id}.html"

    def descargar_todas(self, normas: list[Norma]) -> list[Path]:
        """Descarga lo que falta. Si alguna norma no se pudo bajar, levanta IngestaIncompleta."""
        self.dir_raw.mkdir(parents=True, exist_ok=True)
        rutas, fallidas = [], {}
        for norma in normas:
            try:
                rutas.append(self.descargar(norma))
            except (ErrorTransitorio, ErrorDefinitivo) as e:
                log.error("%s: %s", norma.id, e)
                fallidas[norma.id] = str(e)
        if fallidas:
            raise IngestaIncompleta(fallidas)
        return rutas

    def descargar(self, norma: Norma) -> Path:
        destino = self.ruta_cache(norma)
        if destino.exists():
            log.info("%s: en caché (%s)", norma.id, destino.name)
            return destino

        reintentos = Retrying(
            stop=stop_after_attempt(self.intentos),
            retry=retry_if_exception_type(ErrorTransitorio),
            wait=wait_exponential(multiplier=5, max=60),
            sleep=self.dormir,
            reraise=True,
        )
        html = reintentos(self._pedir, norma)

        # Escritura atómica: un archivo a medio escribir nunca cuenta como caché.
        temporal = destino.with_suffix(".tmp")
        temporal.write_text(html, encoding="utf-8")
        temporal.replace(destino)
        return destino

    def _pedir(self, norma: Norma) -> str:
        self._respetar_crawl_delay()
        log.info("GET %s (%s)", norma.url, norma.id)
        try:
            r = self.cliente.get(norma.url)
        except httpx.TransportError as e:  # timeout, conexión rechazada, DNS…
            raise ErrorTransitorio(f"falla de red: {e!r}") from e
        if r.status_code >= 500:
            raise ErrorTransitorio(f"HTTP {r.status_code}")
        if r.status_code != 200:
            raise ErrorDefinitivo(f"HTTP {r.status_code} en {norma.url}")
        if not any(m in r.text for m in MARCAS_DE_NORMA):
            raise ErrorDefinitivo(f"la página no tiene el texto de una norma: {norma.url}")
        return r.text

    def _respetar_crawl_delay(self) -> None:
        marca = self.marca_ultimo_pedido
        if marca.exists():
            espera = self.crawl_delay - (self.reloj() - float(marca.read_text()))
            if espera > 0:
                log.info("esperando %.1f s (Crawl-delay)", espera)
                self.dormir(min(espera, self.crawl_delay))
        marca.parent.mkdir(parents=True, exist_ok=True)
        marca.write_text(repr(self.reloj()))
