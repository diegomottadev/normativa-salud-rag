# 08. A faster reranker, measured carefully

**Status:** done (2026-12-14), commit `79af18a`. You accepted the current time for the demo. Trello card #13.
Lessons behind it: [4. Evaluation](../04-evaluation.md).

## What was asked

"sí, hacé el commit y seguí", after task 07. The biggest gap left against the PRD was time: about
22 s per answer (worst 41 s) against a 15 s target. Almost all of it is the reranker
(`bge-reranker-v2-m3`), which reads every candidate article together with the question.

## What I did, in order

### 1. Looked at the machine and the data first

- The Mac is an Intel i5-5257U from 2015: **2 physical cores**. The code already uses 2 threads, so
  "more threads" was not an option.
- Article length in reranker tokens: median 115; 74 of 367 articles are longer than 256 and 24
  longer than 512. So cutting at 256 only shortens one article in five.

### 2. Compared three options on the same pairs

On the candidates of the 10 dev questions (114 question/article pairs):

| Option | Time per pair | Score change vs. current |
|---|---|---|
| current (512 tokens) | 3.25 s | — |
| int8 compressed model (`quantize_dynamic`) | 2.33 s | mean 0.018, max 0.227 |
| read only 256 tokens | 1.69 s | mean 0.008, max 0.186 |

256 tokens won on both columns, so I applied it (`MAX_TOKENS_RERANK = 256` in `indice.py`).

### 3. The full evaluation disagreed with itself

Then I ran both evaluations on all 46 questions. Quality held, but the times made no sense: the
retrieval evaluation said the reranker was now *slower* (p50 17 s vs. 15 s), and the answer
evaluation said it was faster (p50 16 s vs. 22 s). The first comparison in step 2 had also
measured the current setting at 3.25 s per pair, while earlier runs gave about 1.3 s.

The reason: these runs were hours apart, and the machine's load changes. A difference of a few
seconds between runs at different times is noise, not the change.

### 4. A controlled comparison

Same process, same model loaded once, same 127 pairs (candidates of 12 test questions), alternating
512 and 256 for three rounds, in the order 512/256, 256/512, 512/256 so that a slow moment hits
both:

| Round | 512 tokens | 256 tokens |
|---|---|---|
| 0 | 164.4 s | 133.3 s |
| 1 | 162.2 s | 130.8 s |
| 2 | 173.4 s | 133.9 s |
| **median per pair** | **1.29 s** | **1.05 s** |

256 tokens is **19 % faster**, consistently in all three rounds. That is real, but far from the
"half" of step 2.

### 5. Quality with 256 tokens (full set)

| | 512 tokens | 256 tokens |
|---|---|---|
| Recall@5 rerank, test | 0.72 | 0.72 |
| MRR@10 rerank, test | 0.68 | 0.67 |
| nDCG@5 rerank, test | 0.68 | 0.67 |
| Valid citations, test | 34/35 | 33/35 |
| Correct abstention, test | 7/7 | 7/7 |
| False abstentions, test | 2/29 | 2/29 |
| Failed traps, test | 4/13 | 4/13 |
| Derogated shown as in force | 0 | 0 |

The answers changed in a few questions because the context changed, so the model wrote new ones
(one fewer valid citation is within what a new answer can vary). In dev, d06 now falls below the
abstention threshold (its best score went from 0.033 to 0.003) and is not answered; it was
answered wrongly before ("cites another article").

## Verification

- `uv run pytest`: 84 passed. `ruff`: clean.
- `reports/eval-recuperacion.md` and `reports/eval-respuestas.md` regenerated with 256 tokens.

## Result against the target

Rerank alone goes from about 15 s to about 12–13 s per question. With the derogation chain and the
model, a full answer is still around 16–22 s depending on the load: **the 15 s target is still not
met** on this machine.

## Decisions for you

The remaining options, from cheapest to most work:

1. **Fewer candidates** (12 → 8): about a third less time, but it can lose articles; it has to be
   measured against Recall@5.
2. **A smaller multilingual reranker** (for example a MiniLM cross-encoder, ~5× smaller): much
   faster, probably less accurate in Spanish legal text; needs a download and a full measurement.
3. **Accept the time for the demo**: the PRD already says the demo uses precomputed real answers
   (§12, decision 2), and cached answers take seconds. The 15 s target would be reported as not met,
   with the number.

My recommendation is 3 for now, plus trying 1 later on dev only, because the demo does not depend on
live speed and the other two risk the accuracy that the project is about.

## What you learn

- **Measure the hardware before optimizing.** With 2 physical cores, "use more threads" was never
  going to help, and that took one command to know.
- **Look at your data's shape.** Most articles were already shorter than the cut, which explains
  why the saving was 19 % and not 50 %.
- **Benchmarks on a shared laptop lie unless they are controlled.** Two runs hours apart can differ
  more than the change you are measuring. Same process, same inputs, alternating order and several
  rounds give a number you can trust; the first quick benchmark overstated the gain 2.5 times.
- **Speed changes are quality changes too.** Cutting the input changed the reranker scores a
  little, which moved one dev question below the abstention threshold. Re-running the evaluation
  after a "pure speed" change is what catches that.
