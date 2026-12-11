# 03. The documents tell the demo chain correctly: two repeals, not one amendment

**Status:** done (2026-12-11). Trello card #7.

## What was asked

Task 02 found that the PRD described the demo chain wrongly. This task makes every document tell
the same story as the official texts.

## What I did

1. **Searched every mention** of the three regulations (`10401`, `10874`, `4616`, `RAEM`) across
   docs, agents, skills, code and the web app, instead of fixing only the places I remembered.
2. **Corrected the chain** where it was wrong:

   | File | Before | After |
   |---|---|---|
   | `docs/PRD.md` §5, §10, §12 | "10401/2016 → 4616/2019 (modified)" | "10401/2016 → repealed by 10874/2017 → repealed by 4616/2019 (in force)", with the articles that prove it |
   | `docs/REQUISITOS-IMPACTO.md` (demo script, decisions) | badge "Modificada por Disp. 4616/2019" | warning that names the whole chain and shows the regulation in force |
   | Lessons 1, 3 and 6 | "Amended by Disp. 4616/2019" | the repeal chain; the code follows it up to the regulation in force |
   | `.claude/agents/curador-normativo.md` | an old schema for `corpus.yaml` (`id_norma`, `url_texto`…) | the schema the code actually validates (`modelos.Norma`) |

3. **Closed an open question** of the PRD: *"which articles of 10401 did 4616 modify?"* has no answer
   because nothing was modified partially: both were complete repeals. The per-article field
   (`articulos_afectados`) stays for real partial amendments, like Decreto 150/92 (art. 3 and 5).
4. **Checked what did not need to change:** the edge case "cites Disp. 10401/2016 as in force" is
   still the right trap (even stronger now); the evaluation set does not exist yet (`eval/` is
   empty), so no question had to be rewritten.

## Why

| Decision | Reason |
|---|---|
| Search all mentions, not just the PRD | A fact repeated in 6 files gets fixed in 5 and the 6th keeps lying. The agent's schema was an example: the curator agent would have written `corpus.yaml` in a format the code rejects |
| Keep the history visible ("corrected on 2026-12-11") | A decision you approved changed; the document says so instead of silently rewriting it |
| Do not touch the web app | The PRD freezes the UI until there are real metrics. Noted for later: it shows only the first link of the chain and has no `unknown` state |

## What you learn

- **A repeal chain is not an amendment.** "Amended" means part of the text still applies; "repealed"
  means none of it does. For a validity warning the difference is the whole point.
- **The warning has to follow the chain.** Saying "repealed by 10874/2017" sends the user to another
  repealed regulation. The useful warning ends at the one in force.
- **Documentation drifts like code does:** the same fact copied into many files is a bug waiting to
  happen. Search, do not remember.
