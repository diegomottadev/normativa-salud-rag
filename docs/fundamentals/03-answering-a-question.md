# 3. Answering a question (every time)

```text
question
  ├─► 6a. dense search (FAISS) ─┐
  └─► 6b. BM25 search ──────────┴─► RRF fusion ─► ~15 candidates
                                                     │
                                  7. reranker (cross-encoder) ─► top 5
                                                     │
                                  8. LLM (Groq) writes answer + exact quote
                                                     │
                                  9. code checks: quote in chunk?
                                 10. code adds validity warning
                                 11. below threshold? → abstain
```

## Step 6: Hybrid search (two ways of searching)

**Dense search (by meaning).** The question is turned into an embedding and FAISS returns the closest
chunks. Good for questions written "in your own words".

**Lexical search, BM25 (by exact words).** The classic keyword ranking (`rank-bm25`). Good for
acronyms and numbers like `RAEM-NR`, `GLN` or `4616/2019`, which embeddings sometimes miss.

The book shows both side by side (p. 326–327) and recommends **hybrid search** (p. 329–330), citing
legal texts as a domain where dense retrieval struggles because the model was not trained on it.

**Fusion with RRF.** Both rankings are merged with Reciprocal Rank Fusion: each chunk scores
`1 / (60 + rank)` in each list, and the scores are added. It needs no calibration between BM25 scores
and cosine similarities, which live on different scales.

**Tokenization detail:** for BM25, lowercase and strip accents and punctuation, but keep hyphenated
acronyms (`raem-nr`) and regulation numbers (`4616/2019`) as single tokens.

## Step 7: Reranking (sort again, more carefully)

Two kinds of models compare texts (p. 336–341):

| | Bi-encoder (step 4) | Cross-encoder (reranker) |
|---|---|---|
| How | Encodes question and article **separately**, compares vectors | Reads question and article **together**, outputs a relevance score |
| Speed | Fast (~0.4 s for a query on this Mac) | Slow (~1 s **per article** on this Mac) |
| Precision | Approximate | High |

So search runs in **two stages** (figure 8-14): the fast first stage brings ~15 candidates, and the
reranker (`BAAI/bge-reranker-v2-m3`) picks the best 5. The book reports a reranker lifting nDCG@10 on
the MIRACL benchmark from 36.5 to 62.8 (p. 340); our ablation measures what it adds here.

## Step 8: Generating the answer (the LLM)

The LLM receives the question and the 5 articles, each with an id (`[c12]`), and an instruction like:
*"answer only from these articles and copy the exact sentence that supports your answer"*. This is
the book's RAG prompt template with a `context` variable (p. 353–354).

| Choice | Why |
|---|---|
| **Groq** (via `langchain-groq`) | Runs open models (Llama, Qwen…) very fast, with a **free tier** |
| Not a local LLM | Without a GPU it would be too slow for a demo |
| Not Cohere's native citations (the book's example) | Groq has none; we ask for the exact quote and verify it ourselves |
| `temperature=0` | Same input → same output; otherwise metrics cannot be reproduced |
| Model fallback | When one model hits its quota (HTTP 429), the next one is used |
| Disk cache | Every LLM call is stored; the same question never spends quota twice |

## Step 9: Citation check (the "simple idea")

The code checks that the quoted sentence **literally appears** in the cited chunk:

```python
quote in chunk_text   # after normalizing whitespace and typographic quotes only
```

The quote must also be at least 8 words long (so "the Ministry" does not count). If the check fails,
the LLM made it up, and **no answer is given**. It is free, instant, and does not depend on another
AI to judge the first one.

## Step 10: Validity warning (decided by code, not by the LLM)

If the cited article has `amended_by` or `repealed_by`, the answer shows a warning such as
**"⚠ Repealed by Disp. 10874/2017, itself repealed by Disp. 4616/2019"**: the code follows the chain
until it reaches the regulation in force, and shows that one. Possible states: `in_force`,
`amended`, `repealed`, `unknown`, and `unknown` is never displayed as in force.

Because the warning comes from metadata, the LLM **cannot forget** to show it. A test proves it: even
if the LLM says "in force" about an amended article, the output still shows the warning.

## Step 11: Abstention

Search **always returns something**, even for "what is the mass of the moon?", which is the book's own
example of this limitation (p. 328). So the system abstains when:

- the best reranker score is below a threshold, chosen with a curve (correct abstentions vs. lost
  answers) on a separate dev split, or
- no quote passes the check, or
- the only valid quote comes from a repealed regulation and its replacement was not retrieved.

Every answer, including abstentions, carries the legal disclaimer and the corpus cut-off date.

Next: [4. Evaluation](04-evaluation.md)
