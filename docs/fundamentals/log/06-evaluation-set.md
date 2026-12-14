# 06. Evaluation set and first measurement of the four search modes

**Status:** done (2026-12-14), commit `cdb9fb9`; waiting for your review of the questions. Trello
card #11.
Lessons behind it: [4. Evaluation](../04-evaluation.md).

## What was asked

"cuando termines todo sigue con la siguiente tarea", while task 05 was being closed. The next item
in phase 2 of the PRD is the evaluation set and the ablation table. The requirements
(REQUISITOS-IMPACTO §7) ask for about 40 questions, at least 10 validity traps, at least 8 questions
the corpus cannot answer, and a dev/test split. They also say the set is built by you and the
curator: **the questions are a proposal until you review them.**

## What I did, in order

### 1. Wrote the questions from the articles, not from the search results

I read the article list of the 15 regulations and the full text of each article I used as an
answer. Each question was written **before** running any search on it, in words different from the
regulation's when possible ("prepagas" for "entidades de medicina prepaga", "psicofármaco" for
"sicotrópico").

`data/eval/preguntas.yaml`: **46 questions**.

| | dev | test |
|---|---|---|
| Direct or rephrased | 6 | 16 |
| Trap: derogated regulation looks right | 2 | 7 |
| Trap: article replaced or added by another regulation | 0 | 6 |
| No answer in the corpus | 2 | 7 |
| **Total** | **10** | **36** |

- **dev** holds the 7 questions used to design the index in task 05, plus 3 more. It can be used
  to tune things like the abstention threshold, the prompt or the number of candidates.
- **test** has not been used to tune anything. It should be frozen once you have reviewed it.

Each answer is a list of articles with a grade: **2** = answers and is in force; **1** = same
regulation, helps but is not enough. Anything not listed counts as 0, which includes every article
of a derogated regulation.

A trap found while reading: **the regime in force (Disp. 4616/2019) no longer lets civil
associations import medicines for their members**. The two derogated dispositions did (10874 art. 8,
10401 art. 9). A text search that finds those answers "yes", and the correct answer is "not
anymore" (question t03).

### 2. Metrics and the `evaluar` command

`src/normativa_salud_rag/evaluacion.py` and `uv run normativa evaluar`:

| Metric | What it says |
|---|---|
| Recall@5 | The right article is among the first 5 |
| MRR@10 | How high the first right article is (1 = first, 0.5 = second…) |
| MAP@10 | Like MRR, but it also counts the other right articles when there are several |
| nDCG@5 | Like MAP, but with grades: a grade-2 article weighs more than a grade-1 |
| Failed traps | In a trap question, the first result belongs to a derogated regulation |
| p50 / p95 | Typical and worst-case (95 %) time per question |

Each metric has a test with an example worked out by hand (`tests/test_evaluacion.py`). Another
test checks that the real set meets the minimums: at least 10 traps and 8 no-answer questions,
and an article of grade 2 in every answerable question.

### 3. Results (`reports/eval-recuperacion.md`)

Test split, 29 answerable questions, 13 traps:

| Mode | Recall@5 | MRR@10 | MAP@10 | nDCG@5 | Failed traps | p50 | p95 |
|---|---|---|---|---|---|---|---|
| bm25 | 0.38 | 0.27 | 0.27 | 0.29 | 6/13 | 0.0 s | 0.0 s |
| densa | 0.69 | 0.54 | 0.53 | 0.55 | 5/13 | 0.0 s | 0.1 s |
| hibrida | 0.59 | 0.44 | 0.43 | 0.46 | 6/13 | 0.0 s | 0.1 s |
| **rerank** | **0.72** | **0.68** | **0.68** | **0.68** | **4/13** | 15.1 s | 21.9 s |

**What the numbers say:**

1. **The reranker is the best mode on every metric**, and its biggest gain is *position*. It
   finds a few more answers than dense search (Recall 0.72 vs. 0.69), and it puts them first
   (MRR 0.68 vs. 0.54). When it finds the answer, it is at rank 1 in 18 of 21 questions.
2. **The PRD target (Recall@5 ≥ 0.85) is not met: 0.72.** This is the honest starting point.
3. **RRF fusion makes things worse than dense search alone** (0.59 vs. 0.69). It is the same effect
   seen in task 05: on questions in everyday words, BM25 contributes noise. Task 05 was designed
   on dev questions, and test confirms it on questions that were not used for anything.
4. **BM25 alone is weak** (0.38), but it beats the reranker in t01 and t23 (rank 1 vs. 2 and 6),
   where the exact words of the regulation are in the question.
5. **Validity traps: 4 of 13 failed by the best mode, 2 of 2 in dev.** Search by text alone prefers
   the derogated regulations: they use the same words as the question, and there are two of them
   against one in force. This is the case the PRD is built around, and the answer layer (phase 3)
   has to solve it.
6. **Latency: p50 15 s, p95 22 s** with the reranker, above the 15 s target. The first question
   also pays for loading the models.

**The misses of the best mode (test),** in case they point to the next improvement:

| Question | What happened |
|---|---|
| t02 documents for exceptional access | The derogated dispositions win; 4616 art. 6 does not reach the top 10 |
| t03 associations | Only the derogated ones speak of associations; the answer is the *absence* of a rule |
| t07 is 10401 still in force? | The question names the regulation, and its own articles win |
| t10 fine for a pharmacy | Five regulations have fines; Ley 17.565 art. 45 does not stand out |
| t25 who controls traceability | "ANMAT" is in almost every article; the right one does not stand out |
| t26 change of technical director | Ley 17.565 speaks of technical directors many times; the 7038 article is lost |
| t29 what Decreto 794/2015 creates | The question is vague; its arts. 2 and 3 do not reach the top 10 |
| t23 what the pharmacist in charge must display | Rank 6, just outside: other articles about the technical director come first |

### 4. Two runs, same results

The command was run twice. The metrics and the per-question positions came out identical; only
the times change. See "Verification".

## Verification

- `uv run pytest`: 57 passed (7 new for the metrics and the set). `ruff check` and
  `ruff format --check`: clean.
- `normativa evaluar` twice: the two reports are identical except for the times (rerank p95 in
  test: 20.9 s and 21.9 s). The report in the repo is from the second run.

## Decisions for you

1. **Review the questions** (`data/eval/preguntas.yaml`) before the test split is frozen. In
   particular, the answers chosen for t03 (associations: "not anymore"), t07 and t29.
2. **Validity in retrieval.** The traps fail for real (4/13 in test), as predicted. This confirms
   the recommendation from task 05: solve it in the answer layer, following the derogation chain
   in the corpus.

## What you learn

- **Split before measuring.** The 7 questions used to design the index gave rerank 0.75 in dev.
  The 29 that were never used gave 0.72. The gap is small here, but without the split there would
  be no way to know.
- **A good reranker raises the position more than the recall.** It can only reorder what reaches
  it, so the first stage decides the ceiling.
- **A fusion is only as good as its worst list.** RRF helps when both lists are reasonable. When one
  is noise, it is better to give each list its own quota of candidates.
- **The trap metric is binary and harsh, on purpose.** The first result is what a hurried reader
  would take, and if it comes from a derogated regulation, the answer is wrong even if the right
  article is second.
