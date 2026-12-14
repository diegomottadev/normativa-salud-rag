# 04. Complete the list of regulations (15), verified and split by article

**Status:** done (2026-12-13), commit `81c5a4f` (2026-12-14). Trello card #9.

## What was asked

"Continue with whichever is most convenient." Completing the corpus comes first because everything
after it (the index, the evaluation questions, the demo) is built on top of this list. You approved
the proposal with "continuá trabajando".

## What I did, in order

### 1. Found each regulation's official page and opened it

A web search gave the Infoleg id of each candidate; then I **downloaded and read** three pages per
regulation from `argentina.gob.ar/normativa`: the original text, the updated text (when the site
offers it) and the list of regulations that modify it. 33 pages plus 4 more for Ley 16.463's long
list, always **10 s apart**, saved to a scratch folder (not to the project).

### 2. Decided the validity of each one from the official "modified by" list

| Regulation | Text used | Validity (verified 2026-12-13) | How it was decided |
|---|---|---|---|
| Ley 16.463 (medicines) | original | in force | 221 related norms, all 5 pages read: regulations and ANMAT acts that *apply* it; none replaces or repeals an article; no updated text exists |
| Ley 17.565 (pharmacies) | **updated** | amended | the updated text itself notes each change: Ley 19.451, 22.728, 26.567, Decreto 2284/1991 and **Decreto 70/2023** (more than 20 articles replaced or repealed) |
| Decreto 794/2015 (regulates Ley 26.689) | original | in force | 5 related norms, none changes its text |
| Res. MS 641/2021 (list of rare diseases) | updated | amended | Res. 307/2023 **replaced its Annex I** (the list). The annex is only in the Boletín Oficial: the system can say *which* rule approves the list, not whether a given disease is on it |
| Disp. ANMAT 7038/2015 (interjurisdictional distribution) | original | in force | 8 related norms: Disp. 2069/2018, a fee change and acts against specific companies |
| Disp. ANMAT 2069/2018 (good distribution practices) | original | in force | 1 related norm (a company suspension). The practices document is a PDF annex: not downloaded |
| Res. MS 435/2011 (traceability) | original | in force | 12 related norms: the ANMAT dispositions that roll the system out in stages |
| Disp. ANMAT 3683/2011 (traceability, stage 1) | **updated** | amended | Disp. 10564/2016 replaced 6 articles |
| Ley 17.818 (narcotics) | **updated** | amended | Ley 18.346, 22.599, 27.553 (added art. 21 *bis*, electronic prescriptions) |
| Ley 19.303 (psychotropics) | **updated** | amended | Ley 19.678, 20.179, 22.597, 27.553 (added art. 18 *bis*) |

**The pending item from task 02 is closed:** Ley 26.689 goes from *unknown* to **in force**. Its 16
related norms were read one by one. One regulates it (Decreto 794/2015), one approves the list of
diseases (Res. 641/2021), and the rest create programs, councils or medicine baskets. None changes
the law's text.

**Two candidates stayed out,** with the reason written in the PRD:

- **The "2025 regime"** for exceptional access does not appear in Infoleg (checked in task 02).
- **Disp. ANMAT 72/2026** is not a general rule. According to the Boletín Oficial notice found by the
  search, it withdraws the authorization of specific companies, and its annex is only in the
  Boletín. I did not open its page: the search result was enough to see that it does not belong in
  a corpus of rules.

### 3. Counted the articles of each one before touching the parser

I listed each regulation's article headings and read the sequence: 27, 62, 7, 3, 20, 5, 10, 15, 33
and 36. Reading them showed four formats the parser had never seen:

| New trap | Where | What would have happened | What the code does now |
|---|---|---|---|
| `Artículo 21 bis.-` | Ley 17.818, Ley 19.303 | glued to art. 21: a citation of "art. 21" would show text from another article | its own chunk, `art-21-bis`, path `Art. 21 bis` |
| The source numbers "**Artículo 17.**" the article between 46 and 48 | Ley 17.565 (a typo on the official page) | the parser waits for 47, never sees it, and **articles 47 to 62 vanish** into art. 46 | a misnumbered heading is accepted as the expected one only if it has a strict heading shape *and* the next heading is the expected + 1 |
| An Infoleg note that spans 20 paragraphs (lists of resolutions) | Ley 19.303 | only the first line was recognized as a note; the other 19 went into the text of art. 36 | the note continues until its parenthesis closes |
| Annexed lists of substances without the word "ANEXO" (`ENUMERACION DE LOS ESTUPEFACIENTES INCLUIDOS EN LA LISTA I`) | Ley 17.818 | ~100 substance names inside art. 33 ("Comuníquese") | each list is its own annex: `Lista I`, `Lista II`, `Lista III` |

Each trap was first written into a new test page (`tests/fixtures/norma_ejemplo_2.html`) and its
test **failed** (5 red tests) before the fix.

### 4. The audit passed; reading the result found one more problem

Audit: **15 of 15 regulations match**, 367 chunks, the largest one 398 words (limit: 400). But
the audit only counts articles. Reading the chunks of Ley 17.565, I saw that art. 46 (sanctions)
had the path `CAPITULO III — De la Dirección Técnica`. That law groups its chapters under **titles**
(`TITULO IV — De las Sanciones`) and the parser did not know them, so the last chapter it had seen
stayed in the path for the rest of the law. For the search engine that is false context. Now:
`Ley 17.565 > TITULO IV — De las Sanciones > Art. 46`. A new test covers it.

### 5. Checked that nothing old changed

The previous parser (from the last commit) and the new one produced **identical** chunks for the 5
original regulations (id, path, text and notes). The chunking version goes from `articulo-v1` to
`articulo-v2`, because the new regulations do chunk differently.

```bash
uv run normativa ingestar    # downloads only the 10 new ones (the other 5 are cached)
uv run normativa trocear     # 367 chunks, articulo-v2
uv run normativa auditar     # 15 of 15 → reports/auditoria-chunking.md (new column: "bis")
uv run pytest                # 30 tests, no internet
```

## Why

| Decision | Reason | Rejected alternative |
|---|---|---|
| Read all 221 related norms of Ley 16.463 before calling it "in force" | "In force" is shown to the user; it needs a source. Reading the descriptions took 4 requests | Calling it *unknown* without looking, or *in force* from memory |
| Use the updated text whenever the site offers it | Decreto 70/2023 repealed whole articles of Ley 17.565: the original text would answer with rules that no longer exist | Always the original |
| Misnumbered heading: strict shape + look ahead to the next heading | Fixes the real typo without accepting references like "Artículo 5 de la Ley…" as headings (they have no dash right after the number) | A per-regulation exception list in `corpus.yaml` (works once, teaches nothing to the parser) |
| `bis` articles are counted apart | `articulos_esperados` stays "numbered articles", comparable to a hand count; the report shows the *bis* separately | Counting 21 bis as an extra article (the count would stop matching the numbering) |
| Res. 641/2021 enters although its list is a PDF | It answers a real question ("which rule approves the list of rare diseases, and was it replaced?") and is a validity trap (annex replaced in 2023) | Leaving it out because the annex is not text |
| No agents | One website, one request every 10 s: parallel agents would not be faster and would break the rule | Two agents in parallel |

## What you learn

- **The official source has typos too.** "Artículo 17." between 46 and 48 is on the government's
  page. A strict parser loses 16 articles silently; a hand count catches it. Ground truth means
  reading it, not trusting it.
- **An audit checks what it counts, and nothing else.** 15 of 15 was true and the paths were still
  wrong. After a green audit, read a few real chunks.
- **"Complements" is not "amends".** Most of the 221 norms linked to Ley 16.463 *apply* it (cancel a
  registration, suspend a product); none changes its text. Infoleg's relations page mixes both: the
  description tells them apart.
- **Each new format becomes a test before the fix.** The second test page now holds the traps of
  this task, as the first one holds those of task 02.
- **A refactor is proven by comparison.** Old and new parser, same input, identical output for the
  5 regulations that already worked.
