# 4. Evaluation: how we know it works

Without numbers this is one more demo. With numbers it is engineering, and it is what a hiring
manager or technical reviewer looks at first.

## The test set

About 40 hand-written questions (`eval/retrieval.jsonl`), each with its correct article and official
URL, verified against the source. It includes:

- **≥10 validity traps:** the "obvious" answer is an amended or repealed regulation;
- **≥8 unanswerable questions:** not covered by the corpus, so the system must abstain;
- a **dev / test split:** the abstention threshold and the prompt are tuned on dev; results are
  reported on test, which is frozen beforehand. Tuning on the test set would inflate the numbers.

The book calls these *relevance judgments* and a *test suite* (p. 341–348).

## Retrieval metrics

| Metric | Question it answers | Source |
|---|---|---|
| **Recall@5** | Is the correct article among the top 5? | Standard IR metric (not in the book) |
| **MRR** | At which position does the first correct article appear? (1/rank, averaged) | Standard IR metric (not in the book) |
| **Average Precision / MAP** | Are the relevant results near the top? Penalizes them appearing lower | The book's main metric (figures 8-20 to 8-22) |
| **nDCG@5** | Like MAP, but relevance can be graded | Book (p. 348) |

**Our extra:** nDCG graded by validity: 2 = correct article in force, 1 = same regulation or the one
that amends it, 0 = repealed version. A system that retrieves the old version **loses points**.

All metrics are written by hand in `eval/metricas.py`, with a test that reproduces the Average
Precision examples from the book.

## Generation metrics

| Metric | Target |
|---|---|
| Valid citations (`quote in chunk`) | ≥ 95 % |
| Correct abstentions | ≥ 90 % |
| False abstentions (abstaining when the answer existed) | ≤ 15 % |
| Validity traps failed | 0 / 10 |
| Citation recall and faithfulness (LLM-as-a-judge on a sample) | reported |

False abstentions matter: a system that always abstains would score 100 % on correct abstentions.

The book lists the axes for evaluating RAG answers (p. 357–358): fluency, perceived utility, citation
recall and citation precision. Citation precision is checked deterministically here; the rest uses an
LLM judge on a sample, checked against a human review of 10 cases.

## Ablation

Remove one piece at a time and measure:

| Variant | Recall@5 | MRR | MAP |
|---|---|---|---|
| Dense only | | | |
| BM25 only | | | |
| Hybrid | | | |
| Hybrid + rerank | | | |

Plus a chunking ablation: per article vs. fixed size with overlap. If a piece does not improve the
numbers, it does not earn its place.

## The naive baseline

The chapter-8 pipeline as-is: dense search + "answer with a citation", with no citation check, no
validity and no abstention. Same corpus, same LLM, same temperature, same questions.

A trap is **failed** when the answer cites an amended or repealed article as applicable without a
warning. The headline of the README is this comparison.

## Honesty rules

- Publish the real number even if it misses the target, with the failures analyzed.
- With ~40 questions, report bootstrap confidence intervals; if two variants overlap, do not claim one
  is better.
- Everything regenerates with one command (`uv run normativa eval`), and two runs give identical
  numbers.

Next: [5. Tech stack and constraints](05-tech-stack.md)
