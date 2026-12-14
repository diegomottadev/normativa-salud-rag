# 07. Answer with a verified citation and a validity warning

**Status:** done and measured with Groq (2026-12-14). Waiting for your commit. Trello card #12.
Lessons behind it: [3. Answering a question](../03-answering-a-question.md), steps 5 to 7.

## What was asked

"sigue", after tasks 05 and 06 were closed and committed. The next phase in the PRD (§9, phase 3) is
the answer: a short answer, the exact sentence from the article that supports it, the regulation, the
article, the official link and a validity warning. The open decision from task 06 was what to do
when a derogated regulation comes out first. My recommendation was to handle it here, in the answer
layer, by following the derogation chain. I took "sigue" as a yes to that.

## What I did, in order

### 1. Split the work: the model writes, the code checks

The PRD says (§6.6 and §6.7) that the citation is checked in code and that validity is decided by
code, never by the model. So the language model has only two jobs: write one to three sentences,
and copy the sentence from the article that supports them. Everything else is code:

| Step | Who does it | Why |
|---|---|---|
| Find the articles | search index (task 05) | already measured |
| Add the articles of the regulation in force | code (`armar_contexto`) | the search puts derogated text first |
| Write the answer and pick the sentence | language model | the only part that needs language |
| Check the sentence is in the article | code (`verificar_cita`) | a model can invent a plausible quote |
| Say whether the regulation is in force | code (`aviso_vigencia`) | from `data/corpus.yaml`, verified by hand |
| Decide not to answer | code (score threshold) and model | two independent safety nets |

### 2. The citation check

`verificar_cita` accepts the quote only if, after making spaces, quote marks and upper/lower case
equal, it appears **literally** inside the article text, has at least 8 words and has no "…". One
changed word is enough to reject it. If no quote passes, the answer is not shown: the assistant says
it could not find the answer. The PRD's rule is "without a verifiable citation, there is no
answer", and this is where it is enforced.

The model is asked for JSON (`{"respuesta": …, "citas": [{"fuente": "c2", "texto": …}]}`), and each
article in the prompt has an id `[c1]`, `[c2]`… A quote pointing to an id that does not exist is
rejected too.

### 3. Following the derogation chain

Task 06 showed the problem: for "who can request a medicine through exceptional access?", the
search puts articles of Disp. 10401/2016 and 10874/2017 on top, and both are derogated. Disp.
4616/2019, the one in force, has different words.

`armar_contexto` now does this: for each derogated regulation among the five found, it follows
`derogada_por` until it reaches one that is not derogated (10401 → 10874 → 4616), searches **only
inside that one** (`Indice.buscar_en_norma`), and adds its best three articles. Then it orders the
context: everything not derogated first, by score, and the derogated articles at the end. The prompt
labels each article with its validity ("DEROGADA por … ; hoy rige …"), so the model knows which one
to prefer.

Measured with the real search models on the six exceptional-access traps (the correct article of
4616 is the "gold"):

| Question | Gold in the 5 found | Gold in the context sent to the model |
|---|---|---|
| d07 who can request | no | **yes** |
| d08 emergency import | yes | yes |
| t01 | yes | yes |
| t02 | no | **yes** |
| t03 civil associations | no | **yes** |
| t07 "is 10401 still in force?" | no | no |

So 5 of 6, against 3 of 6 before. t07 is different: its answer is article 16 of 10874, which is
the one that derogated 10401. The chain jumps straight to 4616 and skips it, because 10874 is also
derogated. I left it as a known limit. The code already knows the answer to "is X in force?"
without a model. It could answer that kind of question directly, and that would be a separate task.

The first version took the best 2 articles from the regulation in force. d07 was still missing:
the right article was third. Now it takes 3, from fewer candidates (4 by meaning, 2 by exact words)
to save time.

### 4. Validity warning, always from the code

`aviso_vigencia` writes one line per cited regulation, from the corpus list:

- in force: "Disp. ANMAT 4616/2019 está vigente (verificado el 2026-12-11)."
- modified: who modified it, and whether the quoted text is the updated one from Infoleg or the
  original (in which case "el artículo puede haber cambiado").
- derogated: "⚠ … está DEROGADA por …; hoy rige …. Lo citado no es norma vigente."
- unknown: "vigencia sin verificar. No se presenta como vigente."

The model never writes the warning. That is why "derogated presented as in force" can be zero by
construction. The evaluation still counts it, to prove it.

### 5. Not answering

There are two ways to abstain:

1. **Before calling the model**, if the best reranker score is below `UMBRAL_ABSTENCION = 0.03`.
   That number comes from dev only: the lowest score of a question with an answer in dev is 0.033
   (report of task 06). In test, questions without an answer have a median of 0.001, so this
   threshold should stop about half of them without spending quota. It is set low on purpose:
   in dev the no-answer questions reach 0.189, above many good answers, so a high threshold would
   reject good answers.
2. **The model** can return `{"sin_respuesta": true}` when the articles do not answer. The prompt
   tells it not to use its own knowledge.

### 6. Quota: cache and fallback

`llm.py` has two pieces:

- `GroqLLM` tries the models in order (`openai/gpt-oss-120b`, `llama-3.3-70b-versatile`,
  `llama-3.1-8b-instant`, configurable with `GROQ_MODELOS`). It moves to the next one **only** on a
  quota or rate-limit error. Any other error is raised, so a bug is not hidden as "out of quota".
- `LLMConCache` saves each answer in `data/cache/llm/` under the hash of the prompt version plus
  the full prompt. The same question with the same articles does not spend quota twice, and an
  evaluation that stops halfway continues where it stopped. The model is not part of the key, so
  an answer from the fallback model is reused too. Changing the prompt means changing
  `VERSION_PROMPT`, which invalidates the cache.

The key is read from `.env` (`GROQ_API_KEY`), never written anywhere. `.env.example` shows the
format. `data/cache/` is in `.gitignore`.

### 7. Commands

- `uv run normativa preguntar "¿Quién puede pedir un medicamento por acceso de excepción?"` prints
  the answer, each quote in «», the article path and link, the validity warning, the fixed line
  "no es asesoramiento legal" and the time.
- `uv run normativa evaluar-respuestas --split test` answers every question and writes
  `reports/eval-respuestas.md` with: valid citations, correct abstentions, false abstentions,
  answers citing a relevant article, failed traps, and "derogated presented as in force".

## Verification

- `uv run pytest`: 84 passed (27 new in `tests/test_respuesta.py`, with a fake language model).
  They cover the citation check (literal, spacing and quotes, one word changed, too short,
  ellipsis), the chain (including a loop), the warnings, the context order, the prompt label,
  abstention by threshold (the model is not called), invalid JSON, cache, missing key, fallback on
  quota, other errors not hidden, and the metrics.
- `ruff check` and `ruff format`: clean.
- With the real search models: the table in step 3.
- Real measurement with Groq (`openai/gpt-oss-120b`), `reports/eval-respuestas.md`. You told me to
  take the key from another project of yours; only that one line was copied into `.env`, which git
  ignores.

### Results

| Split | Valid citations | Correct abstention | False abstentions | Cites a relevant article | Failed traps | Derogated shown as in force |
|---|---|---|---|---|---|---|
| test | 34/35 (97 %) | 7/7 (100 %) | 2/29 (7 %) | 23/27 (85 %) | 4/13 | 0 |
| dev | 11/11 (100 %) | 1/2 (50 %) | 0/8 (0 %) | 7/8 (88 %) | 0/2 | 0 |

PRD targets: valid citations ≥ 95 % (met), correct abstention ≥ 90 % (met in test), false
abstentions ≤ 15 % (met), derogated shown as in force = 0 (met).

- **Traps:** of the 7 traps about the derogated exceptional-access regulations, 6 are answered from
  Disp. 4616/2019, the one in force. In task 06, the search alone put a derogated one first in 4 of
  13 traps; the answers now never present a derogated regulation as in force. The 4 failed traps are
  t07 (see step 3) and three about *modified* laws (t10, t11, t12), where the answer cites another
  article of the same law instead of the one that answers.
- **Time with the model** (first run, no cache): p50 22 s, p95 41 s in test. The model is fast
  (Groq); almost all the time is the reranker.

**Honesty note on the citation check.** The first run gave 31/35 (89 %) valid citations. I looked at
the four rejected ones, which are test questions, and found two problems in the *check*, not in
the model: the official text of Ley 19.303 has a typo with a missing space ("sicotrópicasy") that
the model copied corrected, and some quotes were literal but pointed to the wrong `[cN]`. I changed
the check to compare letters ignoring spaces, and to look for the quote in the other fragments too
(the citation is then shown with the article where it really is). The model answers were the same
(from the cache); only the check changed. A quote with one word changed is still rejected (test
`test_cita_tolera_un_espacio_que_falta_en_la_fuente`). Because I looked at test to find this, the
97 % is slightly optimistic; the next prompt changes will be tuned on dev only.

## Problems found

- **Claims without a citation.** In d07 the answer adds who requests in emergencies, which comes from
  another article, but only quotes the article about the patient. The code checks that each quote
  is real, not that each sentence has a quote. Next step: a prompt that asks for one quote per
  claim, tuned on dev.
- **d10** (dev, no answer in the corpus) was answered, citing articles about rare diseases.

- **Time.** The search alone takes 20 to 85 s per question on this Mac (the reranker reads
  about 17 article/question pairs, ~1.5 s each, more on long articles). The PRD target is 15 s. The
  options are in "Decisions for you".
- **t07** (see step 3).

## Decisions for you

1. **Commit** of this task.
2. **Time.** My recommendation: let the reranker read only the first 256 tokens of each article
   instead of 512 (the start of an article usually says what it is about). That should cut the time
   roughly in half; it has to be measured again with `evaluar` to see what it costs in Recall@5. The
   other options are fewer candidates or a smaller reranker.

## What you learn

- **Split by what each part is good at.** The model is good at writing; the code is good at
  checking. A citation check is one line (`cita in chunk`) and catches the most dangerous error of
  a legal assistant: a quote that sounds right but is not in the law.
- **Validity is data, not language.** Whether a regulation is in force is a fact verified by hand in
  the official source. Asking a model would add a chance of being wrong for no gain.
- **Fix retrieval where you have the knowledge.** The search cannot know that 10401 was replaced,
  but the corpus list does. Using that list to bring in the regulation in force raised the
  traps where the right article reaches the model from 3 to 5 of 6, without touching the
  index.
- **Cache keys decide what is "the same request".** Leaving the model out of the key lets a
  fallback answer be reused; putting the prompt version in it makes sure a new prompt is not
  served old answers.
- **Fake models make the logic testable.** 25 tests run in under 3 seconds without network, key or
  model downloads. The real models are only needed to measure quality, not to check the rules.
