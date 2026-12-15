# 12. "Is rule X still in force?" is answered from the verified data

**Status:** done (2026-12-14), waiting for your commit. Trello card #17.

## What was asked

After task 09, one trap still failed: t07, "¿Sigue vigente la Disposición ANMAT 10401/2016?". The
assistant abstained, because the answer is not in an article of the rule in force: it is the
derogation chain that `data/corpus.yaml` already stores, verified by hand.

## What I did

- **`norma_consultada`** (`respuesta.py`): a question is about validity when it has a validity word
  (`vigen`, `derog`, `en vigor`, `sigue rigiendo`) **and names exactly one rule**. Two named rules
  ("¿la 10401 o la 4616?") go to normal search.
- **`normas_nombradas`** moved from `ingenuo.py` to `corpus.py` (it is about the corpus, and both the
  naive grader and the assistant use it). New option `sueltos=True` also accepts a bare number
  ("la 10401"), only with 4+ digits: short numbers (150, 435) look like article numbers.
- **`responder_vigencia`**: builds the answer from data, with no LLM call:
  - in force → "Sí", with the verification date and the official link;
  - modified → "Sí, con modificaciones", listing what modified it;
  - repealed → follows the chain and **cites the article that repeals each rule**, found in the
    corpus (an article of the repealing rule that says "Deróga…" and names the repealed one). For
    10401: 10874/2017 art. 16 and 4616/2019 art. 14, both literal quotes checked like any other;
  - not verified → falls back to normal search; it is never presented as in force.
- Checked against the 47 questions: only t07 takes the new path.
- **New dev question d11** ("¿La Disp. 10874/2017 todavía está vigente?"), so this path is not
  validated only with a test question.

## Results

- "¿Sigue vigente la Disposición ANMAT 10401/2016?" now answers in 0.0 s, with no LLM call: "No. … fue
  derogada por la Disp. ANMAT 10874/2017. La 10874/2017 también fue derogada, por la Disp. ANMAT
  4616/2019, que es la que rige hoy", plus both repealing articles quoted.
- Traps, this assistant citing the article in force (test): repealed rules 7/7 (was 6/7). Failed traps
  still 0/13; the naive assistant still fails 11/13.
- Answers (test): false abstentions 1/29 (was 2/29); relevant citation 24/28.
- **A measurement trap I almost fell into.** The first rerun showed model citations 35/36 (97 %): the
  two quotes built by code were being counted as the model's. Now `Respuesta.por_datos` marks those
  answers and the report leaves them out of the citation and latency metrics. Model citations are
  33/34 (97 %), but that is not a better model: t07, which had one invalid model citation, simply no
  longer reaches the model. The report says so.
- **A second, older bug in the same report.** "Latency of a new question" counted abstentions that
  never called the model. Now only real, uncached model calls count.

## Why

- The validity of a rule is a *fact we already verified*, not something to retrieve and paraphrase.
  Asking an LLM to restate it only adds a way to get it wrong.
- Citing the repealing article keeps the product's rule: every answer shows a literal, checkable
  quote. "No, it was repealed" without the article would be asking the user to trust us.
- Narrow detection on purpose: a false positive would replace a content answer with a validity
  answer. Better to miss some validity questions (they still go through normal search) than to
  hijack others.

## What you learn

- **Route by question type before retrieval** when part of the answers is structured data. This is
  the simplest form of "routing" from the RAG literature, added because a question in the set failed
  for exactly that reason, as the PRD requires.
- **Disclose where an idea came from.** The fix was inspired by a test question, so t07 now passing is
  partly test leakage. The report says so, and d11 gives dev a twin to tune on next time.
