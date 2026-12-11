# 02. Download the regulations and split them by article

**Status:** done and verified, waiting for your commit OK. Trello card #6.
Lessons behind it: [2. Preparing the corpus](../02-preparing-the-corpus.md), steps 1 and 2.

## What was asked

The next step after the environment: download the regulations and cut them into one piece per
article, so they can be searched. You approved two decisions at the gate: **5 regulations now**
(the rest in another task) and **`reports/` out of `.gitignore`** so the audit is public.

## What I did, in order

### 1. Verified each regulation on the official site before writing anything

I searched each one, then **opened the official page** (`argentina.gob.ar/normativa/nacional/norma-<id>/texto`)
and read the article that matters. Nothing was filled in from memory.

**The first finding changed the project's story.** The PRD said the demo chain was
"Disp. 10401/2016 → Disp. 4616/2019 (modified it)". The official texts say something different:

```text
Disp. 10401/2016 (RAEM)
   └─ repealed by art. 16 of Disp. 10874/2017 (RAEM-NR)
          └─ repealed by art. 14 of Disp. 4616/2019   ← in force (Infoleg lists no change)
```

It is not one *amendment*, it is **two repeals in a row**. For the project this is better news: a
naive RAG that cites the 2016 or 2017 text is citing a regulation that no longer exists at all.
The PRD still has to be corrected (a new card was created for that, outside this task).

The 5 regulations, in `data/corpus.yaml`:

| Regulation | Why it is in | Validity (verified 2026-12-11) |
|---|---|---|
| Disp. ANMAT 10401/2016 | Start of the demo chain | repealed |
| Disp. ANMAT 10874/2017 | Middle of the chain | repealed |
| Disp. ANMAT 4616/2019 | The regime in force | in force |
| Ley 26.689 | Rare diseases (the company's business) | **unknown**: 16 related norms not reviewed yet |
| Decreto 150/1992 | General framework, cited by the three dispositions | amended; downloaded as **updated text** |

"Unknown" is a valid answer: the rule is that an unverified regulation is never shown as in force.

### 2. Looked at the real HTML before writing the parser

I downloaded the 5 pages to a scratch folder (10 s apart) and inspected them. Each page had a trap:

| Trap found | Where | What the code does |
|---|---|---|
| `Art. 8º` split in two lines ("Art" + ". 8º —") by the HTML markup | Decreto 150 | Builds one line per **paragraph** (block element), not per text node; plus a fallback that rejoins a split heading |
| Headings in 5 formats: `ARTÍCULO 1° —`, `ARTÍCULO 1°.-`, `ARTICULO 7º` (no dash), `Art. 10.`, `ARTÍCULO 3º PROMOCIÓN` | All | One regex for all of them |
| Infoleg editorial notes **in the middle of the text**: "(Nota Infoleg: Por Circular N° 5/2017 … el plazo podrá extenderse…)" | 10401, Decreto 150 | Kept **apart** (`Chunk.notas`): they are not the regulation's text, but they announce changes |
| Page header (dates, Boletín) and footer ("Antecedentes normativos", "Archivos anexos", "e. 04/06/2019 N° …") | All | Cut out |
| Annexes with real text (forms, country lists) vs. annexes only as PDF | 10401, 150 vs. 10874, 4616 | Text annexes become chunks; PDF annexes are not downloaded (written in `corpus.yaml`) |
| Chapters ("CAPITULO V: COMERCIO EXTERIOR") | Decreto 150 | Go into the path: `Decreto 150/1992 > CAPITULO V… > Art. 14` |
| A paragraph starting with "Artículo 5 de la Ley…" (a reference, not a heading) | possible anywhere | A heading only counts if its number is **the next expected one** (1, 2, 3…) |

### 3. The audit caught a real bug on the first run

First version of the parser: **10401/2016 gave 7 articles out of 15, Decreto 150 gave 10 of 23.**
Cause: I stopped reading at the first "Nota Infoleg", thinking it was the footer; it was an inline
note. Without the hand count, those 8 + 13 missing articles would have gone silently into the
index, and the evaluation would have blamed the search. After the fix: **5 of 5 regulations match**.

### 4. Tests, then the real run

- 24 tests without internet in under 1 second: a small HTML page that reproduces every trap above,
  a fake HTTP server (`httpx.MockTransport`) and a **fake clock** (so "wait 10 s" takes 0 s).
- Real run: 5 pages downloaded, **exactly 10 s apart** in the log, second run downloads nothing,
  105 chunks, audit 5/5. Report: [`reports/auditoria-chunking.md`](../../../reports/auditoria-chunking.md).
- A wrong id against the real site: `HTTP 404`, no retry, error message names the missing
  regulation, exit code 1.

### 5. The verification found one more hole

Running the command twice in a row, the second request went out **6 s** after the first: the
10 s pause lived in memory and was lost between runs. Fix: the time of the last request is saved
to disk (`data/raw/.ultimo_pedido`). Checked against the real site: the second run waited 9 s.

Commands you can run yourself:

```bash
uv run normativa ingestar     # download (10 s between requests, cached)
uv run normativa trocear      # split → data/processed/chunks.jsonl
uv run normativa auditar      # hand count vs. obtained → reports/auditoria-chunking.md
uv run pytest                 # 24 tests, no internet
uv run pytest -m red          # 1 test against the real site
```

## Why

| Decision | Reason | Rejected alternative |
|---|---|---|
| Verify every id by opening the page | `corpus.yaml` is ground truth: an error there makes the system pass its own evaluation while wrong. The PRD error above proves it | Trusting the PRD or memory |
| Retry 5xx / network errors, never 404 | A 500 is transient (phase 0 saw one). A 404 means the id is wrong; retrying only hides it | Retrying everything |
| Fail loudly if one is missing, but download the rest | Edge case 8: a silently incomplete corpus. Continuing saves the others; failing at the end makes it visible | Stopping at the first error |
| Atomic cache write (`.tmp` → rename) | A half-written file never counts as downloaded | Writing directly |
| One line per paragraph | Inline tags (links, bold) do not split a sentence in two | `get_text("\n")`, which split "Art. 8º" |
| Sequential article numbers | A reference to another article at the start of a paragraph does not cut the text | Accepting any heading-like line |
| Infoleg notes apart | The citation check (`quote in chunk`) must only accept the regulation's own words | Leaving them in the text, or deleting them (they carry validity info) |
| 400-word limit, split by sub-section (*inciso*), then by paragraph | The reranker reads up to 512 tokens; longer chunks get truncated. Max chunk today: 398 words | Fixed-size windows (that is the *ablation* variant, not the main one) |
| Updated text when the site offers it (Decreto 150) | PRD risk "original vs. updated text": the updated one already includes the amendments | Always the original |

## What you learn

- **Ground truth is verified, not assumed.** The PRD itself had the chain wrong; one look at the
  official article fixed it.
- **Look at the real data before writing the parser.** Every rule in `chunking.py` comes from
  something seen in a real page, and the test page reproduces each one.
- **An audit with an independent count catches silent failures.** The parser did not crash; it
  just lost 21 articles. Only "expected vs. obtained" made it visible.
- **Test time-dependent code with a fake clock**, and network code with a fake server: the 10 s rule
  is tested in milliseconds.
- **State that must survive between runs goes to disk.** The pause worked inside one run and failed
  between two; only running the real command twice showed it.
- **Chunking is the first quality decision of a RAG:** a lost or merged article is an answer the
  system can never give, no matter how good the search is.
