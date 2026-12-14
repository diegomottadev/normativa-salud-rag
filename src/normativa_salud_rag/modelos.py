"""Modelos de datos del corpus: la norma (lo que dice corpus.yaml) y el chunk (un pedazo indexable)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

EstadoVigencia = Literal["vigente", "modificada", "derogada", "desconocida"]


class Vigencia(BaseModel):
    """Estado de la norma completa, verificado a mano en la fuente oficial.

    `desconocida` significa "no verificado": nunca se muestra como vigente.
    """

    estado: EstadoVigencia
    modificada_por: list[str] = Field(default_factory=list)
    derogada_por: str | None = None
    verificado: date | None = None
    fuente: str | None = None
    nota: str | None = None


class Norma(BaseModel):
    id: str = Field(
        pattern=r"^[a-z0-9-]+$", description="Identificador propio, estable: disp-4616-2019"
    )
    nombre: str = Field(description="Cómo se cita: 'Disp. ANMAT 4616/2019'")
    tipo: str
    numero: str
    anio: int
    organismo: str
    infoleg_id: int
    url: str = Field(description="Página oficial del texto que se descarga")
    texto: Literal["original", "actualizado"]
    titulo: str
    articulos_esperados: int = Field(gt=0, description="Contados a mano en la página oficial")
    vigencia: Vigencia


TipoChunk = Literal["considerandos", "articulo", "anexo"]


class Chunk(BaseModel):
    chunk_id: str
    id_norma: str
    tipo: TipoChunk
    ruta: str = Field(description="Norma > Capítulo > Anexo > Art. N")
    articulo: int | None = None
    sufijo: str | None = Field(default=None, description="bis, ter… si el artículo es intercalado")
    parte: str | None = Field(
        default=None, description="Rango de incisos si el artículo se dividió"
    )
    texto: str = Field(description="Texto literal de la fuente (contra esto se verifica la cita)")
    notas: list[str] = Field(
        default_factory=list, description="Notas editoriales de Infoleg (no son texto de la norma)"
    )
    url: str

    @property
    def texto_indexado(self) -> str:
        """Lo que ven los buscadores: la ruta antepuesta al texto (cap. 8: título en cada chunk)."""
        return f"{self.ruta}\n{self.texto}"
