# 10. The front page shows the real results

**Status:** done (2026-12-14), waiting for your commit. Trello card #15.

## What was asked

Phase 4 of the PRD: a README whose first screen shows the "naive vs. this" table with real numbers, plus
a single `reports/eval.md`. The 60-second GIF is left for Diego to record.

## What I did

- Rewrote `README.md`: the trap table (5/7 vs 0/7 derogated, 6/6 vs 0/6 modified), one real example
  side by side (naive says "60 days", which comes from a repealed rule; this one says 90/180 days with
  the quote and the validity line), the other metrics against their targets, how to run it, what is
  missing and honest limits. Removed the old file layout (`index.py`, `answer.py`, `prompts/`) that
  never existed.
- Wrote `reports/eval.md`: a hand-written summary of the three generated reports. Every number is
  copied from them; it adds the set composition, the failure analysis per question and what is not
  measured yet.

## Why

- A recruiter or a CEO reads the first screen and stops. The claim ("a common RAG cites repealed rules;
  this one does not") has to be there with a number and a concrete example, not "X / 10".
- Targets that are not met stay in the table with ❌. Hiding them would make the ✅ ones worthless.

## What you learn

- **Check every sentence of a README against a run.** I had told Diego that cached answers come back
  "in seconds". Running the example showed 43 s *with* cache: the cache stores only the LLM answer; the
  local search and reranker run every time. The README now says so, and "cache the search for the demo
  questions" became a pending item. A wrong claim in the first page costs more than a missed target.
- **Separate "by construction" from "measured".** This assistant's 0/6 on modified rules comes from the
  code always adding the warning. The report says it, so nobody reads it as the model being smarter.
- **A summary report should point to the generated ones**, not recompute: one source for each number.
