# 01. The environment works, with a test that proves it

**Status:** done, commit `d1cff75` (2026-12-11). Trello card #5.

## What was asked

Install the tools the assistant needs (embedding model, BM25, FAISS, reranker) with versions that
work on this Mac, and prove with a test that they work together.

## What I did

1. Wrote `pyproject.toml` from `docs/STACK.md` and let `uv` resolve it into `uv.lock`.
2. Pinned Python to 3.12 (`.python-version`).
3. Wrote `tests/test_humo.py`, a *smoke test* in four parts:
   - FAISS `IndexFlatIP` on normalized vectors returns exactly the cosine similarity;
   - BM25 finds a rare term (`GLN`) that a meaning-based search could miss;
   - e5-small + FAISS finds the right passage **without sharing keywords** with the question;
   - the reranker scores the relevant pair higher than the irrelevant one.
4. Hit a crash (`Segmentation fault`) when both models were loaded in the same process. Found the
   cause, fixed it in `tests/conftest.py`, and documented it in `docs/STACK.md`.
5. When you came back ("¿en qué quedamos?"), before answering I read `git status`, the Trello board
   and **ran the tests again**, so the status I reported was checked, not remembered.
6. After your OK: checked that the company name appears nowhere, committed, moved the card to
   "Done" and ticked the last cycle step.

Commands you can run yourself:

```bash
uv sync                      # installs exactly what uv.lock says
uv run pytest                # fast tests (<1 s), no models
uv run pytest -m modelos     # loads both models (~30 s), no download
```

## Why

| Decision | Reason | Rejected alternative |
|---|---|---|
| Python 3.12, not 3.13 | torch 2.2.2 is the last version with packages for Intel Macs, and it has none for 3.13 | Newer torch: does not install on this machine |
| `numpy<2` | torch 2.2.2 was compiled against numpy 1.x; numpy 2 breaks it at import time | — |
| `transformers<5` | `uv` happily resolves 5.x, but it fails at runtime with torch 2.2.2 (tested) | Trusting the resolver: "it installs" ≠ "it works" |
| A lock file (`uv.lock`) | `pyproject.toml` says what is *acceptable*; the lock says what was *actually installed and tested*. Anyone gets the same versions | Only `pyproject.toml`: two installs a month apart can differ |
| `OMP_NUM_THREADS=1` | torch, faiss and scikit-learn each ship their own OpenMP library. Two copies in one process collide and crash. One thread avoids the collision | Reinstalling from conda: heavier, and the problem is understood |
| Test markers (`modelos`, `red`) | Slow tests and tests that need internet do not run by default, so `pytest` stays fast and works offline | One test suite for everything: nobody runs a 1-minute suite often |
| `HF_HUB_OFFLINE=1` in model tests | The test must prove the models are already cached, not download 3 GB silently | — |

## What you learn

- **Pin what you tested, not what resolves.** A resolver checks declared compatibility; only running
  the code checks real compatibility. `transformers 5` is the example.
- **A smoke test checks that the pieces work together**, not that the logic is right. It is the
  cheapest way to know the environment is healthy after any version change.
- **Cosine similarity = inner product of normalized vectors.** That is why `IndexFlatIP` +
  `normalize_L2` is the exact cosine search the book uses.
- **BM25 needs enough documents.** With 2 documents, a term present in one of them gets `idf = 0`
  and scores nothing. Small test corpora lie; the test uses 3.
- **A crash that only happens when two things are combined** usually means shared native resources
  (here, OpenMP). Test each piece alone, then together: that is how the cause was found.
