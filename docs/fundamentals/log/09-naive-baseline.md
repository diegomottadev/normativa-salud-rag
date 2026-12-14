# 09. The naive assistant versus this one: validity traps

**Status:** done (2026-12-14), waiting for your commit. Trello card #14.
Lessons behind it: [4. Evaluation](../04-evaluation.md), [FUNDAMENTOS.md](../../FUNDAMENTOS.md).

## What was asked

"continúa", after task 08. The PRD's central claim (§2) is that the chapter 8 pipeline of
*Hands-On LLMs* (dense search + prompt) cites derogated or modified regulations as if they were in
force, and this system does not, reproducible with one command. Until now we only had our own
number. This task builds the naive assistant and measures both on the same trap questions.

## What I did, in order

### 1. The naive assistant, exactly as RF-09 defines it

`src/normativa_salud_rag/ingenuo.py`:

- same corpus, same chunks, same Groq model, temperature 0;
- dense search only, top 5 (`Indice.buscar(modo="densa")`);
- the chapter 8 prompt template (p. 353) in Spanish, plus "cite the sources with [n]";
- no citation check, no validity, no abstention.

The only change needed outside was `GroqLLM(json=False)`, because the naive prompt asks for free
text, and skipping an empty system message. Its answers go to the same cache under their own prompt
version (`ingenuo-v1`).

### 2. One mechanical rule to grade both

A trap fails (RF-09) when the answer cites as applicable an article of a derogated or modified
regulation without warning. `corregir_trampa` applies the same rule to both assistants:

- **cited regulations:** the fragments marked with `[n]` (naive) or with a verified quote (this
  one), plus the **derogated** regulations named by number in the text;
- **warning:** the text says "derog…", "modific…", "sustitu…" or "reemplaz…". In this assistant the
  validity line is added by the code, so it counts.

I chose a rule over a second language model as judge: anyone can check it by reading the answer, it
gives the same result every time, and it costs nothing.

### 3. Reading the answers by hand found two errors in the rule

The first run said 12 of 15 failed for the naive assistant. Reading every answer showed:

1. The model sometimes cites with `【4】` instead of `[4]`. Those citations were invisible to the
   rule. Now it reads `[n]`, `【n】`, `【[n]】` and `[1, 3]`.
2. "Anexo I del Decreto 150/92" counted as relying on a modified regulation. It is a reference
   inside the article, not a source. Now naming a regulation by number only counts if it is
   derogated.

Both fixes apply to both assistants, have tests, and the answers were the same ones (from the
cache); only the grading changed. The result went from 12/15 to 13/15 for the naive assistant
(fix 1 found more citations of derogated articles than fix 2 removed) and stayed at 0/15 for this
one.

### 4. Results (`reports/eval-ingenuo.md`)

| Trap questions | Naive: failed | This one: failed | Naive: cites the right article in force | This one: cites the right article in force |
|---|---|---|---|---|
| test, derogated regulation | **5/7** | **0/7** | 4/7 | 6/7 |
| test, modified regulation | **6/6** | **0/6** | 5/6 | 3/6 |
| test, total | **11/13** | **0/13** | 9/13 | 9/13 |
| dev, total | 2/2 | 0/2 | 1/2 | 2/2 |

The clearest case is t07, "¿Sigue vigente la Disposición ANMAT 10401/2016?". The naive assistant
answers: "Sí. La Disposición ANMAT 10401/2016 sigue vigente…". It was derogated in 2017. This
assistant does not answer that question (a known limit from task 07), which is wrong in a safer way.

### 5. Reading the numbers honestly

- **Derogated regulations are the strong claim.** 5 of 7 against 0 of 7 in test (7 of 9 against
  0 of 9 with dev). Here the naive assistant gives a rule that no longer applies.
- **Modified regulations are weaker.** Several laws are quoted in their updated text, so the naive
  answer is often right in content. What it fails to do is warn that the article changed. On
  these, the naive assistant even cites the right article more often (5 of 6 against 3 of 6),
  because this one's chain does not help with modifications. Our 0/6 comes from the code always
  adding the warning.
- **0 failures is partly by construction.** The warning is added by code, so this assistant can
  only fail if its text names a derogated regulation. That is the design, not luck, and the report
  says so.
- The set is small (15 traps) and written by the author: the numbers show a clear difference, not a
  precise rate.

## Verification

- `uv run pytest`: 94 passed (10 new in `tests/test_ingenuo.py`).
- `ruff`: clean.
- `uv run normativa comparar-ingenuo` reproduces the report. All naive answers are printed in the
  report so anyone can check the grading.

## What you learn

- **A baseline makes a claim checkable.** "Never cites a derogated regulation as in force" means
  little alone; "5 of 7 for the standard pipeline, 0 of 7 here" is a result.
- **Grade both systems with the same rule**, and write the rule down. Otherwise the comparison
  measures your grading, not the systems.
- **Read the outputs before trusting a metric.** Two parsing errors moved the number; both were
  found only by reading the answers, not by the tests I had written beforehand.
- **Split the claim by how strong it is.** Mixing derogated and modified traps would hide that
  the naive assistant is often right on content for modified laws. Showing them apart makes the
  strong part believable.
