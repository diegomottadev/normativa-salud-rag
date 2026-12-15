# 13. Every fact in the answer has its own quote

**Status:** done (2026-12-15), waiting for your commit. Trello card #18.

## What was asked

The answer always shows at least one verified quote, but the model sometimes added a fact from another
clause without quoting it. Example (dev, d07): "who can request exceptional access?" → the patient
(quoted) **and**, in emergencies, the health ministries (not quoted). A reader cannot check that part.

## What I did

1. **A cheap, deterministic measure first.** `datos_sin_cita` (`respuesta.py`): numbers in the answer
   (days, amounts, deadlines) that appear in none of its valid quotes. Rule names ("Disp. 4616/2019",
   "Ley 17.565") and article references ("Art. 5") are not facts and are removed first. New column
   "Datos sin cita" in `reports/eval-respuestas.md`.
2. **Baseline with prompt v1** (all answers from cache, no quota): dev 0/7, test 1/27. The measure
   barely fires, and it misses d07, because "emergencies" has no number. So I also read every dev
   answer by hand.
3. **Prompt v2** (`VERSION_PROMPT = "respuesta-v2"`): rule 2 now says every fact (deadline, amount,
   requirement, exception, body) must be inside a literal quote, one quote per fact if they are in
   different sentences, and *a fact you cannot quote does not go in the answer*.
4. **Dev only:** 15/15 valid quotes (was 7/7, i.e. twice as many quotes), d07 now quotes the emergency
   clause, no new abstentions. Adopted.
5. **Test, measured once:**

| Test | v1 | v2 |
| --- | --- | --- |
| Quotes per answer | 1.3 | 1.6 |
| Valid quotes | 33/34 (97 %) | 42/44 (95 %) |
| Answers with a number outside their quotes | 1/27 | 0/27 |
| Abstentions, relevant article, traps | — | unchanged |

The naive comparison was rerun: still 0/13 failed traps for this assistant.

## Why

- Asking for "at least one quote" lets the model quote the easy part and paraphrase the rest. Tying the
  rule to *each fact*, and allowing it to drop what it cannot quote, moves the trade-off towards
  verifiability. A shorter, fully quoted answer is better here than a complete, partly unverifiable one.
- Tuning on dev and measuring test once keeps the test numbers honest. The cost is that dev is small
  (7 answered questions), so the evidence is thin; that is stated.

## What you learn

- **Build the measure before the fix, then check the measure itself.** My metric said dev was
  already perfect (0/7) while d07 clearly had an unquoted fact. A proxy that only sees numbers is
  useful but partial; reading the outputs found what it missed.
- **A ratio can drop while quality goes up.** Valid quotes went from 97 % to 95 % because the model
  now writes more quotes (44 vs 34), and invalid ones are discarded before the user sees them. The
  number of unsupported facts is the one that matters for the user.
- Measuring every claim properly needs an LLM judge (citation recall). That stays as pending work.
  Live example after v2, the README question: the answer says "90 days for short treatments **and any
  oncology treatment**", but the two quotes only contain "90 (NOVENTA) días" and "180 (CIENTO OCHENTA)
  días". The oncology condition is right (it is in the same article) but not inside a quote. v2 also
  dropped the one-year emergency case it used to mention, which is the trade-off of "do not write what
  you cannot quote".
