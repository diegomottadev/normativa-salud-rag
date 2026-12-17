# 14. Try several versions of the assistant and keep the best one

**Status:** done (2026-12-17), commit `524534d`. Trello card #19.

## What was asked

After looking at Google's harness2 (a research framework that proposes variants of an agent, probes
them and keeps the best), the decision was not to install it, but to borrow the idea: a command that
runs several versions of the assistant on the same questions and says whether any of them is better.
Then: write trap questions for dev, add a check on *what* the answer says, and rerun the comparison.

## What I did

1. **Variants as data** (`variantes.py`): `base` (the current assistant, prompt v2), `cita-primero`
   (the prompt asks for the quote before the explanation), `contexto-amplio` (8 search results and up
   to 12 passages for the model, instead of the defaults) and `umbral-bajo` (the model is called even
   when the search score is low, 0.01). `Asistente` takes the prompt, `k_contexto` and `max_contexto`
   as parameters, with the old values as defaults, so nothing changes for the normal path.
2. **Command `comparar-variantes`** (`--variantes a,b`): runs **dev only** and writes
   `reports/comparacion-variantes.md`. A variant is a candidate only if it improves something and
   worsens nothing; test is measured once, with `evaluar-respuestas`, after adopting one.
3. **Five trap questions in dev** (d12–d16, `trampa_modificada`): archived prescriptions, who must
   attend the pharmacy, the narcotics fine, whether a corporation can own a pharmacy, changing the
   pharmacy's name. All chunk ids were checked to exist, and none shares a grade-2 article with test.
4. **Content check:** a question can carry `debe_decir` / `no_debe_decir` (regular expressions,
   validated when loaded). An answer that fails it is marked **"dice mal"** (says it wrong), a new
   column in both reports. Before, an answer with a valid quote counted as good even if its
   conclusion was wrong.
5. **Result on 16 dev questions:**

| Dev | base | cita-primero | contexto-amplio | umbral-bajo |
| --- | --- | --- | --- | --- |
| Valid quotes | 22/22 | = | 20/21 | = |
| Correct abstention | 2/2 | = | = | = |
| False abstentions | 2/14 | = | = | = |
| Says it wrong (of 4 checked) | 2/4 | = | = | = |
| Traps failed | 1/8 | = | = | = |
| Verdict | — | no difference | no difference | no difference |

No variant beats the base, so prompt v2 stays and test was not measured again.

## Why

- **Variants only on dev.** If variants are chosen by looking at test, test stops measuring anything.
  The cost is that dev is small, so "no difference" means "no difference we can see", not "equal".
- **"Improves something and worsens nothing"** is strict on purpose: with 16 questions, trading one
  metric for another is noise more often than progress.
- **Content checks only where the law is unambiguous.** d03 (can a vet prescribe morphine?) was left
  without a check: morphine is in List I of Ley 17.818 and art. 21 lets vets prescribe narcotics for
  veterinary use, so the "yes" is probably right; only the wording is loose.

## What you learn

- **A null result is a result.** The comparison says the problems are not in the knobs that were
  tried. The four questions that fail in every variant show where they are:
  - d06 and d15: the search does not bring the right article. Lowering the threshold does not help
    (with `umbral-bajo` the model is called for d15 and still abstains).
  - d14: gives the 1982 fine amounts without saying they are updated by later rules.
  - d16: says a name change needs prior authorization; art. 4 only asks to notify.
- **A citation check is not a content check.** d14 and d16 had valid quotes and passed as good until
  the content check existed.
- **Read the outputs, again.** In d14, `cita-primero` and `contexto-amplio` say the fine can rise to
  "a tenth" (*décimo*) of the maximum; the law says *tenfold* (*décuplo*). The report shows them as
  "no difference" because the check did not name that word. Metrics only see what they were told to see.

## Pending

- Fix d16 (prompt: keep the rule that applies apart from the neighbouring ones) and d14 (say when an
  amount is old and updated elsewhere); fix the search for d06 and d15.
- Add a check for *décuplo* to d14.
- Regenerate `reports/eval-respuestas.md`: its dev row still has the 11 old questions (test did not
  change).
- Your review of the question set, d12–d16 included, before freezing test.
