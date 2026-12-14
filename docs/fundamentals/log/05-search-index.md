# 05. Search the regulations: hybrid index and reranker

**Status:** done (2026-12-14), waiting for your commit. Trello card #10.
Lessons behind it: [3. Answering a question](../03-answering-a-question.md), steps 4 to 7.

## What was asked

"ok sigue", after task 04 was committed. Phase 1 (corpus) is closed: 15 regulations, 367 chunks,
audit 15 of 15. The next phase in the PRD (§9) is **retrieval**: an index, an evaluation set and the
ablation table. This task covers the index only. The evaluation set is the next task. You approved
the proposal with "ok sigue con la tarea 05".

## What I did, in order

### 1. The index, in four modes

`src/normativa_salud_rag/indice.py`, used by a new command:

```
uv run normativa buscar "¿Puede un médico de animales recetar morfina?" --modo rerank
```

| Mode | What it does |
|---|---|
| `bm25` | Exact words. Tokens are lowercased, with no accents or punctuation; "17.818" and "17818" give the same token |
| `densa` | Meaning. `multilingual-e5-small` with the `query:` / `passage:` prefixes, FAISS `IndexFlatIP` over normalized vectors (= cosine) |
| `hibrida` | Both lists fused with RRF, `1 / (60 + rank)` |
| `rerank` | The 8 best by meaning plus the 4 best by exact words (no repeats), re-read with the question by `bge-reranker-v2-m3`; top 5 |

Each result shows the regulation, the article path, the URL, an excerpt and the validity. The
validity is read from `data/corpus.yaml`, never from the text: "DEROGADA por …", "Vigente con
modificaciones (por …)" or "Vigencia sin verificar". A derogated regulation is still shown,
because the answer layer (phase 3) has to be able to warn about it.

The vectors are saved in `data/index/` (ignored by git) next to a **fingerprint**: chunking version,
model, and the hash of each chunk's indexed text. If the fingerprint does not match, the index is
rebuilt, so stale vectors are never served. Building takes ~95 s and happens once.

### 2. Three problems found by running it on the real corpus

**a) The regulation's title was not in the index.** For "¿quién puede pedir un medicamento por
acceso de excepción?", Disp. 4616/2019 did not show up in any mode. Its art. 4 ("SOLICITANTES") is
the answer, but it never says "acceso de excepción", and the regulation itself says *Accesibilidad*.
Fix: each chunk is indexed as `title of the regulation + path + text` (chapter 8: the title in each
chunk). The title comes from the corpus list.

**b) RRF fusion buried the good candidates.** I placed the correct article in each list for 5
questions phrased in everyday words ("médico de animales", "caja de remedio"):

| Expected article | BM25 rank | Dense rank | RRF rank | Reranker over the RRF top 30 |
|---|---|---|---|---|
| Ley 26.689, art. 2 | 128 | 8 | 25 | **1** |
| Ley 17.818, art. 21 | – | 1 | 20 | **1** |
| Res. 435/2011, art. 2 | 66 | 7 | 20 | **1** |
| Ley 17.565, art. 3 | 103 | 8 | 21 | **1** |
| Disp. 7038/2015, art. 1 | 131 | 118 | – | – |

The reranker is very good, *when the right article reaches it*. In everyday questions BM25 only
adds noise, and RRF pushes the dense hits from rank 1–8 down to rank 20–25, outside the 10 that were
re-read. Fix: the reranker reads the dense top 8 **and** the BM25 top 4 as separate inputs, so
neither search can hide the other's hits. `hibrida` stays as its own mode for the ablation.

**c) Two threads crashed the process.** torch and faiss each bring their own OpenMP. With faiss
loaded first and 2 threads, the process dies ("Segmentation fault", exit 139). With torch imported
first, 2 threads work (3 of 3 runs), and re-ranking 15 candidates goes from ~23 s to ~14 s. The
import order is now fixed in the code, with the reason next to it.

### 3. Result on the hand check

| Question | Expected | bm25 | densa | hibrida | rerank |
|---|---|---|---|---|---|
| artículo 21 bis de la ley 17.818 | Ley 17.818, art. 21 bis | 1 | 1 | 1 | **1** |
| ¿Cuándo se considera rara una enfermedad en el país? | Ley 26.689, art. 2 | – | – | – | **1** |
| ¿Puede un médico de animales recetar morfina? | Ley 17.818, art. 21 | – | 1 | – | **1** |
| ¿Cómo se sigue cada caja de remedio desde el laboratorio hasta el paciente? | Res. 435/2011, art. 2 | – | – | – | **1** |
| ¿Qué tiene que demostrar quien quiere abrir un local que venda remedios con receta? | Ley 17.565, art. 3 | – | – | – | **1** |
| ¿Qué necesita un mayorista para vender remedios en otra provincia? | Disp. 7038/2015, art. 1 | – | – | – | – |
| ¿quién puede pedir un medicamento por acceso de excepción? | Disp. 4616/2019, art. 4 | – | – | – | – |

("–" = not in the top 5.) **The rerank mode finds 4 of the 5 rephrased questions, all at rank 1**;
no other mode finds more than one. The criterion asked for 5 of 5, so it is **not fully met**.

**Be careful with these numbers.** The same questions were used to find problem (b), so they are
development questions, not a test. The real measurement, on questions that were not used to tune
anything, is the next task.

The two misses:

- **"mayorista … otra provincia"**: the regulation says "droguerías … tránsito interjurisdiccional".
  Neither search connects the two (dense rank 118).
- **Exceptional access**: the top 5 are articles of Disp. 10401/2016 and 10874/2017. Both are
  **derogated**, regulate the same thing, and use the words of the question. The article in force
  (4616, art. 4) is rank 9 in BM25 and rank 30 in dense. This is the **validity trap** from the PRD,
  happening for real: a search by text alone prefers the old regulation. Who solves it, and how, is
  a decision for you (see below).

## Verification

- `uv run pytest`: 50 passed (20 new, with fake models: tokenization, RRF, fingerprint, title,
  candidates from both searches, four modes, determinism).
- `uv run pytest -m modelos`: 4 passed in 3 min, on the real corpus and models. Two are new: "21 bis"
  comes first, and "médico de animales recetar morfina" finds Ley 17.818, art. 21 first.
- `ruff check` and `ruff format --check`: clean.
- **Latency on the Mac Intel**: `rerank` takes **21–28 s** per question with the models already
  loaded, plus ~25 s to load them the first time; `densa` and `hibrida` take ~7 s and `bm25` is
  instantaneous. The PRD target is ≤ 15 s cold: **not met**.

## Decisions for you

1. **Validity in retrieval.** Options: (a) leave retrieval as is and have phase 3 replace each
   derogated article with its successor's (the derogation chain is in the corpus); (b) drop
   derogated regulations from the candidates unless the question asks about them; (c) demote them
   in the ranking. My recommendation is (a). The PRD promises to *warn* about the derogation, and
   to do that the system has to see it.
2. **Latency.** Options: fewer candidates (12 → 8), shorter texts for the reranker (512 → 384
   tokens), or a lighter reranker. All three are measured in the ablation of the next task, so the
   decision can be made with numbers.

## What you learn

- **Two searches beat one, but fusing them is not free.** RRF assumes both lists are reasonable.
  When one of them is noise (BM25 on everyday words), it drags the good one down. Giving each search
  its own quota of candidates avoids that.
- **The reranker is the strongest piece, and the most expensive.** It reads question and article
  *together*, so it understands "médico de animales" = "veterinario". The embedding model reads
  them apart and only gets close. That is why the reranker only sees a few candidates.
- **Index the context, not just the text.** An article does not repeat the title of its
  regulation. Without the title, "SOLICITANTES" says nothing about exceptional access.
- **A fingerprint protects against stale indexes.** If the chunks change and the vectors don't, the
  search returns articles that no longer say what it thinks.
