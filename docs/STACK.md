# Stack técnico del MVP

| Campo | Valor |
|---|---|
| Estado | v1, verificado en la máquina de desarrollo |
| Fecha | 2026-11-27 |
| Para | Rol `ingeniero-rag` (y quien revise el código) |
| Fuente | [PRD](PRD.md) secciones 6–8 + decisiones de `.claude/skills/ingeniero-rag/SKILL.md` |

Este documento dice **qué usar** para construir el MVP del PRD. Si algo no está acá, no se agrega sin
proponerlo antes (con la medición o la razón que lo justifica) y actualizar este archivo.

## 1. Restricciones que mandan

| Restricción | Consecuencia en el stack |
|---|---|
| Mac Intel x86_64, 2 núcleos, sin GPU | PyTorch **2.2.2** es la última versión con paquetes para macOS x86_64, y solo existe hasta **Python 3.12** |
| Costo $0 | LLM: Groq plan gratis. Embeddings y reranker: locales. Nada de APIs pagas ni bases vectoriales gestionadas |
| Cuota de Groq limitada | Caché en disco de cada llamada + rotación de modelos + corridas reanudables |
| Corpus chico (~15–25 normas, cientos de chunks) | FAISS exacto en memoria; sin base vectorial |
| Fuente con `Crawl-delay: 10` y errores 500 | Cliente HTTP con espera fija, reintentos y caché de páginas |
| Reproducibilidad de las métricas | `temperature=0`, versiones fijadas en `uv.lock`, caché versionada |

## 2. Stack verificado (2026-11-27)

Resuelto con `uv lock` e instalado con `uv sync` en la Mac Intel. Prueba real: e5-small codifica,
FAISS busca y BM25 puntúa. Versiones que resolvió `uv`:

### Base

| Pieza | Versión | Para qué |
|---|---|---|
| Python | **3.12.\*** (`requires-python = "==3.12.*"`) | Lo exige torch 2.2.2 en macOS x86_64 |
| uv | 0.13.x | Entorno, dependencias, lock y ejecución (`uv add`, `uv sync`, `uv run`) |
| Build backend | `uv_build` | Igual que el proyecto hermano `lookprice` |

> ⚠️ La `.venv` actual del repo es **Python 3.13**: hay que recrearla (`uv python pin 3.12 && uv sync`).

### Núcleo RAG

| Pieza | Paquete | Versión | Notas |
|---|---|---|---|
| Tensores | `torch` | **==2.2.2** (fijada) | Última con paquetes para Mac Intel |
| Numérico | `numpy` | **<2** (1.26.4) | torch 2.2.2 está compilado contra numpy 1.x |
| Modelos HF | `transformers` | **<5** (4.57.6) | ⚠️ **transformers 5.x rompe con torch 2.2.2** (`NameError: name 'nn' is not defined` al importar). `uv` no lo detecta porque transformers no declara el mínimo de torch: hay que fijarlo a mano |
| Embeddings + reranker | `sentence-transformers` | <6 (5.7.0) | `SentenceTransformer` (bi-encoder) y `CrossEncoder` (reranker) |
| Búsqueda densa | `faiss-cpu` | 1.16.0 | `IndexFlatIP` sobre vectores normalizados = coseno exacto |
| Búsqueda léxica | `rank-bm25` | 0.2.2 | `BM25Okapi`. Ver nota de tokenización abajo |
| LLM | `langchain-groq` | 1.2.1 | Solo `ChatGroq`; sin agentes de LangChain |

**Modelos locales** (se descargan una vez a la caché de Hugging Face, `HF_HOME`):

| Rol | Modelo | Uso |
|---|---|---|
| Embeddings | `intfloat/multilingual-e5-small` (384 dim) | Prefijos `query:` / `passage:`, `normalize_embeddings=True`. Alternativa a medir en la ablación: `BAAI/bge-m3` |
| Reranker | `BAAI/bge-reranker-v2-m3` (cross-encoder) | Solo sobre los top 20–30 de la etapa híbrida, `max_length=512` |

**Modelos de Groq:** lista configurable por variable de entorno, con el orden de preferencia de
`lookprice/modelos.py` como punto de partida (`qwen/qwen3.8-27b`, `openai/gpt-oss-120b`,
`openai/gpt-oss-20b`). La lista de modelos de Groq cambia: verificá en la consola de Groq antes de fijarla.

### Ingesta

| Pieza | Paquete | Versión | Notas |
|---|---|---|---|
| HTTP | `httpx` | 0.29.0 | Cliente síncrono; User-Agent genérico; 1 pedido cada 10 s |
| Reintentos | `tenacity` | 9.2.1 | Backoff ante 500/timeout; no reintentar 404 |
| HTML | `beautifulsoup4` + `lxml` | 4.15.0 / 6.2.0 | Extraer el texto de `argentina.gob.ar/normativa/.../texto` y cortar por artículo |
| Corpus | `pyyaml` | 6.0.4 | Lee `data/corpus.yaml` (lo mantiene `curador-normativo`) |
| Modelos de datos | `pydantic` | 2.14.4 | Norma, Chunk, Cita, Respuesta: los mismos schemas sirven a la CLI y a la API |

### Interfaces

| Pieza | Paquete | Versión | Cuándo |
|---|---|---|---|
| CLI | `typer` | 0.29.3 | Fase 1 en adelante: es la interfaz del MVP |
| Configuración | `pydantic-settings` | 2.16.3 | `GROQ_API_KEY`, lista de modelos y rutas, desde `.env` (no versionado) |
| API | `fastapi` + `uvicorn` | 0.165.0 / 0.54.0 | Después de la fase 3. Contrato en el skill `ingeniero-rag` |
| Frontend | Babylon React 9.0.0 | — | Ya está en `web/`. Ver [web/README.md](../web/README.md) |

### Desarrollo

| Pieza | Paquete | Versión |
|---|---|---|
| Tests | `pytest` + `pytest-cov` | 9.2.0 / 7.1.0 |
| Lint y formato | `ruff` | 0.17.6 |

## 3. Lo que se construye a mano (sin dependencia)

Son pocas líneas y explicarlas es parte del valor del proyecto:

| Pieza | Dónde | Cómo |
|---|---|---|
| Fusión híbrida | `index.py` | **RRF** (`1 / (60 + rank)`), sin calibrar scores |
| Caché del LLM | `llm.py` | Un JSON por llamada en `data/cache/llm/`, clave = sha256(modelo + prompt + versión del prompt + versión del corpus). Se puede inspeccionar y borrar a mano |
| Caché de páginas | `ingest.py` | HTML crudo en `data/raw/` (no versionado) |
| Persistencia del índice | `index.py` | `faiss.write_index` + `chunks.jsonl` + `manifest.json` con modelo, hash del corpus y versión del chunking; si no coincide, se reconstruye |
| Rotación de modelos | `llm.py` | Patrón de `lookprice/modelos.py`: ante un 429, el modelo queda bloqueado hasta la hora que indica Groq. Se reusa la idea; no se importa |
| Verificación de cita | `answer.py` | `cita in chunk`, normalizando solo espacios y comillas tipográficas |
| Vigencia | `answer.py` | La decide el código con `modificada_por` / `derogada_por` del chunk citado |
| Métricas | `eval/metricas.py` | Recall@k, MRR, MAP, nDCG@k y bootstrap con `numpy`, con tests |

## 4. Descartado (y por qué)

| Opción | Por qué no |
|---|---|
| Base vectorial (Chroma, Qdrant, pgvector…) | Cientos de chunks: FAISS exacto en memoria alcanza y es más fácil de explicar |
| LangChain para recuperación, LangGraph o agentes | El pipeline es lineal y tiene que poder señalarse línea por línea. Solo se usa `langchain-groq` |
| LlamaIndex, Haystack | Mismo motivo: esconden el chunking, la fusión y el rerank, que son justamente lo que se evalúa |
| APIs de embeddings o rerank pagas (OpenAI, Cohere) | Costo $0 |
| Python 3.13 / torch ≥ 2.3 | No hay paquetes para macOS x86_64 |
| transformers 5.x | Rompe con torch 2.2.2 (verificado) |
| ONNX (`fastembed` / `onnxruntime`) | Plan B si torch da problemas; no hace falta hoy |
| RAGAS / DeepEval | La métrica principal es determinística (`in`); el juez LLM sobre una muestra es un prompt propio |
| Docker | No aporta para un MVP local de una sola máquina |

## 5. `pyproject.toml` de referencia

```toml
[project]
name = "normativa-salud-rag"
version = "0.1.0"
requires-python = "==3.12.*"           # torch 2.2.2 no tiene paquetes para 3.13 en macOS x86_64
dependencies = [
    "torch==2.2.2",                    # última versión con paquetes para Mac Intel
    "numpy<2",                         # torch 2.2.2 está compilado contra numpy 1.x
    "transformers<5",                  # transformers 5.x rompe con torch 2.2.2 (verificado)
    "sentence-transformers<6",
    "faiss-cpu>=1.16",
    "rank-bm25>=0.2.2",
    "langchain-groq>=1.2.1",
    "httpx>=0.29",
    "tenacity>=9.2",
    "beautifulsoup4>=4.15",
    "lxml>=6.2",
    "pyyaml>=6.0",
    "pydantic>=2.14",
    "pydantic-settings>=2.16",
    "typer>=0.29",
    "fastapi>=0.165",                  # se usa después de la fase 3
    "uvicorn>=0.54",
]

[project.scripts]
normativa = "normativa_salud_rag.cli:app"

[build-system]
requires = ["uv_build>=0.13.9,<0.14.0"]
build-backend = "uv_build"

[dependency-groups]
dev = ["pytest>=9.2", "pytest-cov>=7.1", "ruff>=0.17"]

[tool.pytest.ini_options]
markers = ["red: necesita red o Groq; no corre por defecto"]
addopts = "-m 'not red'"
```

## 6. Notas de uso que ya costaron tiempo

- **BM25 y tokenización:** `str.split()` no alcanza. Pasá a minúsculas, sacá tildes y puntuación, pero
  **conservá las siglas con guion** (`raem-nr`) y los números de norma (`4616/2019`) como tokens. En un
  corpus de prueba de 2 documentos, `BM25Okapi` da score 0 a un término que aparece en la mitad de
  los documentos (idf = 0): para los tests, usá fixtures con al menos 3 documentos.
- **e5:** sin los prefijos `query:` / `passage:` rinde peor. Se usa el mismo modelo para indexar y para
  consultar; si cambia el modelo, se reconstruye el índice.
- **Latencia medida en esta CPU** (i5-5257U):
  - e5-small: codificar 2 pasajes + 1 consulta y buscar en FAISS tarda ~0,4 s.
  - bge-reranker-v2-m3 (`max_length=512`, `batch_size=8`, artículos de ~130 palabras): **21 s con
    20 pares y 28 s con 30** (~1 s por par). Es el cuello de botella del sistema. Por eso:
    rerankeá **10–15 candidatos** como punto de partida; medí en la ablación si rerankear 10 vs. 30
    cambia Recall@5; probá un reranker más chico (`BAAI/bge-reranker-base`) como variante; y en la
    evaluación usá caché de scores del reranker (clave: modelo + consulta + id de chunk) para no
    recalcularlos en cada corrida. Si la latencia por consulta sigue siendo inaceptable para la demo,
    el plan B es ONNX (sección 4).
- **OpenMP duplicado (macOS):** torch, faiss-cpu y scikit-learn traen cada uno su `libomp`. Con e5 y
  el reranker cargados en el mismo proceso, Python muere con `Segmentation fault` (cada modelo solo
  funciona). Se evita con `OMP_NUM_THREADS=1` fijado **antes** de importar torch o faiss: lo hace
  `tests/conftest.py`, y el código de la aplicación tiene que hacer lo mismo en su punto de entrada.
  Medir en la ablación si un solo hilo encarece la latencia del reranker.
- **Primera ejecución:** descarga ~0,5 GB (e5-small) + ~2,3 GB (reranker) a `HF_HOME`. Hacelo una vez,
  no en los tests.

## 7. Cómo verificar este stack

```bash
uv python pin 3.12
uv sync
uv run python -c "import torch, transformers, sentence_transformers, faiss; print(torch.__version__, transformers.__version__)"
uv run pytest
```

Si cambiás una versión fijada (torch, numpy, transformers), repetí la prueba de humo: cargar e5-small,
codificar, buscar en FAISS y rerankear un par. Que `uv lock` resuelva **no** alcanza (ver transformers 5.x).
