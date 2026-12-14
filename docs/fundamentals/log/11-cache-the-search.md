# 11. A repeated question answers in 3 seconds

**Status:** done (2026-12-14), waiting for your commit. Trello card #16.

## What was asked

The PRD wants the demo questions to answer in about 2 s with cache. While writing the README (task 10)
I found that a repeated question still took ~40 s: the cache only stored the LLM answer.

## What I did

- **Measured first.** Same question three times: 41 s, then 13 s, then 12 s with only the reranker
  scores cached. A profile showed the remaining time was importing `sentence_transformers` (~8 s)
  just to embed the question.
- **`ReleedorConCache`** (`indice.py`): stores the score of each (question, article) pair in
  `data/cache/rerank.json`. The key is sha256 of the reranker signature (model + 256 tokens), the
  question and the full article text, so a changed article or a changed reranker setting never reuses
  an old score. The model is loaded only when some pair is missing.
- **Question vectors** go to `data/cache/consultas.json`, keyed by embedding model + question.
- Both are writes to a temp file + rename, so an interrupted run never leaves a broken JSON.
- Only `preguntar` and `buscar` use this cache. The evaluation commands do not: their latency columns
  must keep measuring a new question.

Result: 41 s → **3.2 s** wall time, identical output (diffed). Inside the assistant it is 0.0 s;
2.9 s is importing torch + faiss, which must stay in that order (log 05: loading faiss first crashes
with 2 threads on this Mac).

## Why

- A cached score is only safe if it is the score you would get again. With `batch_size=1` there is no
  padding, so a pair's score does not depend on which other pairs were in the batch. That is why the
  cache can work per pair instead of per question, and a new question reuses pairs it shares.
- Caching inside the index, not around `responder`, keeps one cache for both `buscar` and `preguntar`
  and survives prompt changes (the LLM cache already handles those).

## What you learn

- **Profile before you optimize.** After caching the obvious cost (the reranker), the next cost was
  not computation at all: it was an import. Library import time is real latency on a CPU laptop.
- **A cache key must contain everything the value depends on**: model, settings and the full input.
  Hashing the article *text*, not its id, means re-chunking can never serve a stale score.
- **Keep measurement paths uncached.** A cache that makes an evaluation faster also makes its timing
  numbers lie.
