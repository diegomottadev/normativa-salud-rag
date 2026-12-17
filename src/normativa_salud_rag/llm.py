"""Cliente del modelo de lenguaje: Groq con caché en disco y cambio de modelo si se agota la cuota.

- La caché guarda cada respuesta bajo el hash del pedido (versión del prompt + texto). La misma
  pregunta con los mismos artículos no vuelve a gastar cuota, y una evaluación cortada se
  reanuda donde quedó.
- La clave del pedido no incluye el modelo: si respondió el de reserva, esa respuesta vale igual.
  El modelo que respondió queda anotado en la caché.
- La clave de Groq se lee de `.env` (GROQ_API_KEY) y nunca se escribe en ningún archivo.
"""

import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger(__name__)

# Groq retiró los llama-3.x de reserva (diciembre 2026); ver `GET /openai/v1/models`.
MODELOS_GROQ = ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b")


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    groq_api_key: str = ""
    groq_modelos: str = ",".join(MODELOS_GROQ)

    @property
    def modelos(self) -> list[str]:
        return [m.strip() for m in self.groq_modelos.split(",") if m.strip()]


@dataclass
class Completado:
    texto: str
    modelo: str
    desde_cache: bool = False


class LLM(Protocol):
    def completar(self, sistema: str, usuario: str) -> Completado: ...


class SinClave(RuntimeError):
    pass


class CuotaAgotada(RuntimeError):
    pass


def _es_cuota(e: Exception) -> bool:
    """Sin cuota, o el modelo ya no existe: en los dos casos conviene probar el siguiente."""
    texto = f"{type(e).__name__} {e}".lower()
    senales = ("ratelimit", "rate limit", "429", "quota", "decommission", "model_not_found")
    return any(s in texto for s in senales)


class GroqLLM:
    """Prueba los modelos en orden; pasa al siguiente solo si el anterior no tiene cuota o no existe."""

    def __init__(self, ajustes: Ajustes | None = None, json: bool = True):
        """`json=False` pide texto libre: lo usa el asistente ingenuo de comparación."""
        self.ajustes = ajustes or Ajustes()
        self.json = json
        if not self.ajustes.groq_api_key:
            raise SinClave("Falta GROQ_API_KEY en .env (ver .env.example).")
        self._clientes: dict = {}

    def _cliente(self, modelo: str):
        if modelo not in self._clientes:
            from langchain_groq import ChatGroq

            self._clientes[modelo] = ChatGroq(
                model=modelo,
                api_key=self.ajustes.groq_api_key,
                temperature=0,
                max_retries=2,
                model_kwargs={"response_format": {"type": "json_object"}} if self.json else {},
            )
        return self._clientes[modelo]

    def completar(self, sistema: str, usuario: str) -> Completado:
        ultimo: Exception | None = None
        for modelo in self.ajustes.modelos:
            try:
                mensajes = [("system", sistema)] if sistema else []
                r = self._cliente(modelo).invoke([*mensajes, ("human", usuario)])
                return Completado(texto=str(r.content), modelo=modelo)
            except Exception as e:
                if not _es_cuota(e):
                    raise
                log.warning("%s sin cuota (%s); pruebo el siguiente.", modelo, type(e).__name__)
                ultimo = e
        raise CuotaAgotada(f"Todos los modelos sin cuota: {self.ajustes.modelos}") from ultimo


class LLMConCache:
    def __init__(self, llm: LLM, directorio: Path, version_prompt: str):
        self.llm = llm
        self.directorio = directorio
        self.version_prompt = version_prompt

    def _ruta(self, sistema: str, usuario: str) -> Path:
        clave = hashlib.sha256(
            f"{self.version_prompt}\x1f{sistema}\x1f{usuario}".encode()
        ).hexdigest()
        return self.directorio / f"{clave[:2]}" / f"{clave}.json"

    def completar(self, sistema: str, usuario: str) -> Completado:
        ruta = self._ruta(sistema, usuario)
        if ruta.exists():
            datos = json.loads(ruta.read_text(encoding="utf-8"))
            return Completado(texto=datos["texto"], modelo=datos["modelo"], desde_cache=True)
        c = self.llm.completar(sistema, usuario)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(
            json.dumps({"modelo": c.modelo, "texto": c.texto}, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        return c
