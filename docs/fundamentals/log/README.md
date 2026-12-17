# Build log: what was done at each step, and why

The lessons (1–6) explain the ideas. This log follows the actual build: one file per task, written
as the task moves through its cycle. Each entry answers four questions:

1. **What was asked:** your request, in your words.
2. **What I did:** the steps, in order, with the commands that matter.
3. **Why:** the reasoning behind each decision, and the alternatives that were rejected.
4. **What you learn:** the concept you can take to another project.

## How every task moves

Every task goes through the same five steps, and the Trello card moves with it:

| Step | What happens | Who decides |
|---|---|---|
| **propose** | I write the card: what changes, how you will notice it, acceptance criteria | Claude |
| **gate OK** | You read the proposal and approve it, or change it | **You** |
| **apply** | I write the code and tests | Claude |
| **verify** | Tests run, criteria are checked one by one, against real data | Claude |
| **commit** | You approve, and only then the change is saved to git | **You** |

The two gates exist so that nothing gets built that you did not ask for, and nothing gets saved that
you did not see.

## Entries

| # | Task | Status |
|---|---|---|
| 01 | [The environment works, with a test that proves it](01-environment.md) | Done (commit `d1cff75`) |
| 02 | [Download the regulations and split them by article](02-ingestion-and-chunking.md) | Done (commit `1ccf1d7`) |
| 03 | [The documents tell the demo chain correctly](03-correct-the-demo-chain.md) | Done |
| 04 | [Complete the list of regulations (15)](04-complete-the-corpus.md) | Done (commit `81c5a4f`) |
| 05 | [Search the regulations: hybrid index and reranker](05-search-index.md) | Done (commit `9b9bb5d`) |
| 06 | [Evaluation set and first measurement of the four search modes](06-evaluation-set.md) | Done (commit `cdb9fb9`), waiting for your review of the questions |
| 07 | [Answer with a verified citation and a validity warning](07-answer-with-citation.md) | Done (commit `7241a46`) |
| 08 | [A faster reranker, measured carefully](08-faster-reranker.md) | Done (commit `79af18a`) |
| 09 | [The naive assistant versus this one: validity traps](09-naive-baseline.md) | Done (commit `a06ca6c`) |
| 10 | [The front page shows the real results](10-readme-with-results.md) | Done (commit `0fde56c`) |
| 11 | [A repeated question answers in 3 seconds](11-cache-the-search.md) | Done (commit `c84271e`) |
| 12 | ["Is rule X still in force?" is answered from the verified data](12-validity-questions.md) | Done (commit `128e2bc`) |
| 13 | [Every fact in the answer has its own quote](13-one-citation-per-fact.md) | Done (commit `d1ddb30`) |
| 14 | [Try several versions of the assistant and keep the best one](14-compare-variants.md) | Done (commit `524534d`) |
