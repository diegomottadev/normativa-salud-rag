# 5. Tech stack and constraints

## The constraints that drive every choice

| Constraint | Consequence |
|---|---|
| **$0 cost** | Free Groq tier for the LLM; local embeddings and reranker; no paid APIs or managed databases |
| **Mac Intel, 2 cores, no GPU** | PyTorch 2.2.2 (last version for macOS x86_64) → Python 3.12; small models; few reranked candidates |
| **One person building it** | Simple, linear pipeline; no frameworks that hide the steps |
| **Groq quota** | Disk cache for every LLM call, model fallback, resumable runs |
| **Small corpus** (12–15 regulations, a few hundred chunks) | Exact FAISS in memory, no vector database |
| **Reproducible metrics** | `temperature=0`, pinned versions in `uv.lock`, versioned cache |

## The stack

| Layer | Tool | What it does | Why this one |
|---|---|---|---|
| Language | Python 3.12 | — | Required by torch 2.2.2 on Mac Intel |
| Environment | `uv` | Dependencies, lock file, running commands | Fast, one tool for everything |
| Ingestion | `httpx`, `tenacity`, `beautifulsoup4`, `lxml` | Download, retry, parse HTML | Simple and well known |
| Data models | `pydantic` | Defines Norm, Chunk, Citation, Answer | Same schema for CLI and API; easy to test |
| Embeddings | `sentence-transformers` + `multilingual-e5-small` | Text → vectors | Spanish, small, local, free |
| Dense search | `faiss-cpu` (`IndexFlatIP`) | Nearest neighbors | Exact, in memory, no server |
| Lexical search | `rank-bm25` | Keyword ranking | Catches acronyms and numbers |
| Reranker | `BAAI/bge-reranker-v2-m3` (cross-encoder) | Precise re-ordering | Multilingual; measured in the ablation |
| LLM | Groq via `langchain-groq` | Writes the answer and the quote | Fast and free; only `ChatGroq` is used from LangChain |
| CLI | `typer` | `normativa ask "…"`, `normativa eval` | First interface; fast to test and evaluate |
| Config | `pydantic-settings` | API key and settings from `.env` | Secrets stay out of the repo |
| API | FastAPI + uvicorn | `POST /preguntas` | Later, to connect the web app |
| Web | Babylon React template (PrimeReact) | UI in `web/` | Already there; connected only after the metrics exist |
| Tests and lint | `pytest`, `ruff` | Quality | Standard |

## Built by hand on purpose

These are a few lines each, and explaining them is part of the project's value:

- RRF fusion (`1 / (60 + rank)`);
- the LLM cache (one JSON file per call, keyed by a hash of model + prompt + versions);
- index persistence with a manifest that forces a rebuild if the model or corpus changes;
- model fallback on HTTP 429;
- citation check (`quote in chunk`) and the validity logic;
- all metrics (Recall@k, MRR, MAP, nDCG, bootstrap).

## Left out on purpose

| Option | Why not |
|---|---|
| Vector database (Chroma, Qdrant, pgvector…) | A few hundred chunks: exact FAISS is enough |
| Full LangChain, LlamaIndex, Haystack, agents | They hide chunking, fusion and reranking, which are exactly what we evaluate |
| Paid embedding or rerank APIs (OpenAI, Cohere) | $0 cost |
| Local LLM (e.g. Phi-3, the book's example) | Too slow without a GPU for a demo |
| Advanced RAG: query rewriting, multi-query, multi-hop, routing, agentic (p. 355–357) | Each one is added only if a test question fails for that reason |
| Fine-tuning embeddings | Only if the ablation shows failures on domain terms (RAEM-NR, GLN) |
| RAGAS / DeepEval | The main metric is deterministic; the LLM judge is a small custom prompt |
| Live online demo | A GIF plus precomputed real answers instead |
| Docker | Adds nothing for a local, single-machine MVP |

## Known pitfalls (already hit)

- `transformers` 5.x breaks with torch 2.2.2 even though `uv` resolves it: pin `transformers<5`.
- `numpy` must stay below 2 (torch 2.2.2 was compiled against 1.x).
- The reranker costs ~1 s per article on this CPU: rerank 10–15 candidates and cache its scores.
- First run downloads ~0.5 GB (e5) + ~2.3 GB (reranker). Do it once, never in tests.

Full versions and details: [../STACK.md](../STACK.md).

Next: [6. Roadmap](06-roadmap.md)
