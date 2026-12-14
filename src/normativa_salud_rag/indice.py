"""Índice de búsqueda (PRD §6.4): BM25 + FAISS con e5-small, fusión RRF y rerank con bge-reranker.

Cuatro modos, para la ablación de la fase 2:

- `bm25`: palabras exactas (números de norma, siglas).
- `densa`: significado (e5-small, prefijos `query:` / `passage:`, IndexFlatIP sobre vectores
  normalizados = coseno).
- `hibrida`: las dos listas fusionadas con RRF, `1 / (60 + posición)`; no necesita calibrar escalas.
- `rerank`: los 8 primeros por significado y los 4 primeros por palabras exactas (sin repetir),
  releídos junto con la pregunta por un cross-encoder. No se toman de la fusión RRF porque, en una
  pregunta coloquial, el ruido de BM25 empuja los aciertos densos (puestos 1–8) al puesto 20–25.

Los vectores se guardan en data/index/ junto con una huella (versión del chunking, modelo y hash de
los chunks). Si la huella no coincide, el índice se rearma: nunca se sirven vectores viejos.
Los modelos se cargan recién cuando un modo los necesita; los tests inyectan modelos falsos.
"""

import hashlib
import json
import logging
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

# torch trae su OpenMP (libiomp5) y faiss otro (libomp). En macOS x86_64, si faiss se carga primero
# y hay más de un hilo, el proceso muere con "Segmentation fault". Cargando torch primero, 2 hilos
# funcionan (verificado 3 de 3 veces) y el rerank baja de ~23 s a ~14 s. Los tests fijan 1 hilo.
os.environ.setdefault("OMP_NUM_THREADS", "2")

import torch  # noqa: F401, I001  (tiene que ir antes que faiss)
import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from normativa_salud_rag.chunking import VERSION_CHUNKING
from normativa_salud_rag.modelos import Chunk

log = logging.getLogger(__name__)

Modo = Literal["bm25", "densa", "hibrida", "rerank"]
MODOS: tuple[Modo, ...] = ("bm25", "densa", "hibrida", "rerank")

MODELO_EMBEDDINGS = "intfloat/multilingual-e5-small"
MODELO_RERANKER = "BAAI/bge-reranker-v2-m3"
# El reranker lee hasta 256 tokens del par pregunta + artículo. La mitad de los artículos tiene
# menos de 115 tokens y solo 74 de 367 pasan de 256: el ahorro es un 19 %, no la mitad,
# y los puntajes casi no cambian. Comparación controlada: 1,05 s por par contra 1,29 s. Ver log 08.
MAX_TOKENS_RERANK = 256
K_RRF = 60
PROFUNDIDAD = 50  # cuántos resultados de cada lista entran a la fusión
CANDIDATOS_DENSA = 8  # el rerank cuesta ~1,4 s por candidato en la Mac Intel (2 hilos)
CANDIDATOS_BM25 = 4

RE_PUNTO_DE_MILES = re.compile(r"(?<=\d)\.(?=\d{3}\b)")
RE_TOKEN = re.compile(r"[a-z0-9]+")


class Codificador(Protocol):
    def encode(self, textos: list[str], **kwargs) -> np.ndarray: ...


class Releedor(Protocol):
    def predict(self, pares: list[tuple[str, str]], **kwargs) -> np.ndarray: ...


def tokenizar(texto: str) -> list[str]:
    """Minúsculas, sin tildes ni puntuación; los números quedan enteros.

    "Ley 17.818" y "ley 17818" dan los mismos tokens: en las preguntas el punto de miles aparece o no.
    "4616/2019" da ["4616", "2019"].
    """
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
    return RE_TOKEN.findall(RE_PUNTO_DE_MILES.sub("", sin_tildes.lower()))


def rrf(listas: list[list[int]], k: int = K_RRF) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion: cada posición p (desde 1) suma 1 / (k + p).

    Empates: gana el que apareció antes (orden estable), así el resultado es determinista.
    """
    puntajes: dict[int, float] = {}
    for lista in listas:
        for p, i in enumerate(lista, start=1):
            puntajes[i] = puntajes.get(i, 0.0) + 1.0 / (k + p)
    return sorted(puntajes.items(), key=lambda x: -x[1])


def texto_para_indice(c: Chunk, titulos: dict[str, str]) -> str:
    """Lo que leen los buscadores: el título de la norma, la ruta y el texto.

    El título va aparte de la ruta porque muchos artículos no nombran el tema: el art. 4 de la
    Disp. 4616/2019 dice "SOLICITANTES" y nunca "acceso de excepción" (cap. 8: título en cada chunk).
    """
    titulo = titulos.get(c.id_norma)
    return f"{titulo}\n{c.texto_indexado}" if titulo else c.texto_indexado


def huella(chunks: list[Chunk], textos: list[str], modelo: str = MODELO_EMBEDDINGS) -> str:
    h = hashlib.sha256(f"{VERSION_CHUNKING}|{modelo}\n".encode())
    for c, t in zip(chunks, textos, strict=True):
        h.update(c.chunk_id.encode() + b"\0" + t.encode() + b"\n")
    return h.hexdigest()


@dataclass
class Resultado:
    posicion: int
    chunk: Chunk
    puntaje: float


class Indice:
    def __init__(
        self,
        chunks: list[Chunk],
        directorio: Path,
        codificador: Codificador | None = None,
        releedor: Releedor | None = None,
        titulos: dict[str, str] | None = None,
    ):
        if not chunks:
            raise ValueError("No hay chunks para indexar. Corré `normativa trocear`.")
        self.chunks = chunks
        self.textos = [texto_para_indice(c, titulos or {}) for c in chunks]
        self.directorio = directorio
        self._codificador = codificador
        self._releedor = releedor
        self.bm25 = BM25Okapi([tokenizar(t) for t in self.textos])
        self._faiss: faiss.Index | None = None
        self.rearmado = False

    # --- modelos, cargados recién cuando hacen falta ---

    def codificador(self) -> Codificador:
        if self._codificador is None:
            from sentence_transformers import SentenceTransformer

            self._codificador = SentenceTransformer(MODELO_EMBEDDINGS, device="cpu")
        return self._codificador

    def releedor(self) -> Releedor:
        if self._releedor is None:
            from sentence_transformers import CrossEncoder

            self._releedor = CrossEncoder(
                MODELO_RERANKER, max_length=MAX_TOKENS_RERANK, device="cpu"
            )
        return self._releedor

    # --- índice denso persistido ---

    @property
    def _ruta_faiss(self) -> Path:
        return self.directorio / "densa.faiss"

    @property
    def _ruta_meta(self) -> Path:
        return self.directorio / "meta.json"

    def densa(self) -> faiss.Index:
        if self._faiss is not None:
            return self._faiss
        esperada = huella(self.chunks, self.textos)
        if self._ruta_meta.exists() and self._ruta_faiss.exists():
            meta = json.loads(self._ruta_meta.read_text(encoding="utf-8"))
            if meta.get("huella") == esperada:
                self._faiss = faiss.read_index(str(self._ruta_faiss))
                return self._faiss
            log.info("Los chunks cambiaron desde el último índice: se rearma.")
        self._faiss = self._armar_densa(esperada)
        self.rearmado = True
        return self._faiss

    def _armar_densa(self, huella_actual: str) -> faiss.Index:
        log.info("Calculando %d vectores con %s…", len(self.chunks), MODELO_EMBEDDINGS)
        vectores = self.codificador().encode(
            [f"passage: {t}" for t in self.textos],
            normalize_embeddings=True,
            batch_size=16,
            show_progress_bar=False,
        )
        vectores = np.ascontiguousarray(vectores, dtype="float32")
        indice = faiss.IndexFlatIP(vectores.shape[1])
        indice.add(vectores)
        self.directorio.mkdir(parents=True, exist_ok=True)
        faiss.write_index(indice, str(self._ruta_faiss))
        self._ruta_meta.write_text(
            json.dumps(
                {
                    "huella": huella_actual,
                    "version_chunking": VERSION_CHUNKING,
                    "modelo": MODELO_EMBEDDINGS,
                    "chunks": len(self.chunks),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return indice

    # --- búsqueda ---

    def _lista_bm25(self, pregunta: str, n: int) -> list[tuple[int, float]]:
        puntajes = self.bm25.get_scores(tokenizar(pregunta))
        orden = np.argsort(-puntajes, kind="stable")[:n]
        return [(int(i), float(puntajes[i])) for i in orden if puntajes[i] > 0]

    def _lista_densa(self, pregunta: str, n: int) -> list[tuple[int, float]]:
        indice = self.densa()
        consulta = self.codificador().encode(
            [f"query: {pregunta}"], normalize_embeddings=True, show_progress_bar=False
        )
        puntajes, ids = indice.search(np.asarray(consulta, dtype="float32"), n)
        return [(int(i), float(s)) for i, s in zip(ids[0], puntajes[0], strict=True) if i >= 0]

    def candidatos(self, pregunta: str) -> list[int]:
        """Los que relee el reranker: cada búsqueda aporta los suyos, así ninguna tapa a la otra."""
        densos = [i for i, _ in self._lista_densa(pregunta, CANDIDATOS_DENSA)]
        exactos = [i for i, _ in self._lista_bm25(pregunta, CANDIDATOS_BM25)]
        return list(dict.fromkeys(densos + exactos))

    def buscar(self, pregunta: str, modo: Modo = "rerank", k: int = 5) -> list[Resultado]:
        if modo not in MODOS:
            raise ValueError(f"Modo desconocido: {modo}. Opciones: {', '.join(MODOS)}")
        if modo == "bm25":
            lista = self._lista_bm25(pregunta, k)
        elif modo == "densa":
            lista = self._lista_densa(pregunta, k)
        elif modo == "hibrida":
            lista = rrf(
                [
                    [i for i, _ in self._lista_bm25(pregunta, PROFUNDIDAD)],
                    [i for i, _ in self._lista_densa(pregunta, PROFUNDIDAD)],
                ]
            )[:k]
        else:
            candidatos = self.candidatos(pregunta)
            puntajes = self.releedor().predict(
                [(pregunta, self.textos[i]) for i in candidatos],
                batch_size=1,  # sin relleno: los artículos van de 20 a 500 tokens
                show_progress_bar=False,
            )
            orden = np.argsort(-np.asarray(puntajes), kind="stable")[:k]
            lista = [(candidatos[j], float(puntajes[j])) for j in orden]
        return [
            Resultado(posicion=p, chunk=self.chunks[i], puntaje=s)
            for p, (i, s) in enumerate(lista[:k], start=1)
        ]

    def buscar_en_norma(self, pregunta: str, id_norma: str, k: int = 2) -> list[Resultado]:
        """Los mejores artículos de una sola norma (para seguir la cadena de derogaciones).

        Candidatos: los 4 más cercanos por significado y los 2 de palabras exactas, solo de esa
        norma; después los relee el reranker, igual que en `buscar`. Pocos a propósito: cada
        artículo releído cuesta ~1,5 s en esta Mac.
        """
        propios = {i for i, c in enumerate(self.chunks) if c.id_norma == id_norma}
        if not propios:
            return []
        todos = len(self.chunks)
        densos = [i for i, _ in self._lista_densa(pregunta, todos) if i in propios][:4]
        exactos = [i for i, _ in self._lista_bm25(pregunta, todos) if i in propios][:2]
        candidatos = list(dict.fromkeys(densos + exactos))
        puntajes = self.releedor().predict(
            [(pregunta, self.textos[i]) for i in candidatos],
            batch_size=1,
            show_progress_bar=False,
        )
        orden = np.argsort(-np.asarray(puntajes), kind="stable")[:k]
        return [
            Resultado(posicion=p, chunk=self.chunks[candidatos[j]], puntaje=float(puntajes[j]))
            for p, j in enumerate(orden, start=1)
        ]


def cargar_chunks(ruta: Path) -> list[Chunk]:
    if not ruta.exists():
        raise FileNotFoundError(f"No existe {ruta}. Corré `normativa trocear`.")
    with ruta.open(encoding="utf-8") as f:
        return [Chunk.model_validate_json(linea) for linea in f if linea.strip()]
