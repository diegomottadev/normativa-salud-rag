# 6. Roadmap: what gets built, and what each step teaches

Each step is built, shown and explained, and the next one starts only after approval.

## Phase 1: the corpus

| Step | What | What you learn |
|---|---|---|
| 1. Environment | Recreate `.venv` on Python 3.12 (it is on 3.13), write `pyproject.toml` from STACK.md, smoke test: load e5, search FAISS, score with BM25 | Why versions are pinned; what a lock file is |
| 2. Corpus list | `data/corpus.yaml` with 12–15 regulations and verified official ids, built with the `curador-normativo` agent. The chain 10401/2016 → 10874/2017 → 4616/2019 (two repeals; first 5 regulations done in [log 02](log/02-ingestion-and-chunking.md)). Nothing filled in from memory | What *ground truth* is, and why an error there lets the system pass its own evaluation |
| 3. Download | `ingest.py`: one request every 10 s, retries, cache | Respectful, robust data collection |
| 4. Chunking | One chunk per article; audit 5 regulations by hand (chunks = articles?) | Chunking: the first decision that defines RAG quality |
| 5. Tests and commit | Tests for all of the above | — |

**Done when:** the real regulations are downloaded, split by article, with validity annotated.

## Phase 2: retrieval

Index (embeddings + FAISS + BM25 + RRF + reranker), the 40-question test set, and the ablation table
with real numbers. *You learn:* dense vs. lexical search, two-stage retrieval, retrieval metrics.

## Phase 3: answers

Grounded generation with Groq, citation check, validity warning, abstention threshold, the naive
baseline, and the generation metrics. *You learn:* prompting for RAG, deterministic verification,
evaluating generated answers.

## Phase 4: showcase

README with the "baseline vs. this system" table, a 60-second GIF, the evaluation report
(`reports/eval.md`), the web app connected to the real API, and a one-page pitch.

Full requirements: [../PRD.md](../PRD.md) and [../REQUISITOS-IMPACTO.md](../REQUISITOS-IMPACTO.md).
