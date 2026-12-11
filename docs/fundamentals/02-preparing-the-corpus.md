# 2. Preparing the corpus (done once)

Before answering anything, the regulations have to be downloaded, cut into pieces, annotated and
turned into a searchable index.

```text
argentina.gob.ar ──► 1. ingest ──► 2. chunk by article ──► 3. validity metadata
                                                              │
                                   5. FAISS index ◄── 4. embeddings
```

## Step 1: Ingestion (download the regulations)

We download the official text from `argentina.gob.ar/normativa`.

| Tool | Role |
|---|---|
| `httpx` | Makes the web requests |
| `tenacity` | Retries when the site returns a 500 error or times out (never on 404) |
| `beautifulsoup4` + `lxml` | Extracts the text from the HTML page |
| `pyyaml` | Reads `data/corpus.yaml`, the list of regulations to download |

**Why carefully:** the site asks for at most one request every 10 seconds (`Crawl-delay: 10`) and we
respect it. We use a generic User-Agent and only fetch the regulations in the corpus. Raw HTML is
cached in `data/raw/` so nothing is downloaded twice.

## Step 2: Chunking (cut into pieces)

An LLM cannot read all 15 regulations on every question, and searching inside long texts works
poorly. So documents are cut into **chunks**.

The book shows several strategies (p. 330–333, figures 8-7 to 8-10):

- one vector per document vs. **multiple vectors per document**;
- fixed-size chunks (e.g. 300 tokens) with **overlap** so ideas are not cut in half;
- adding the document title to each chunk.

**Our decision: one chunk per article.** We need to cite "Disposition 4616/2019, Article 5", so the
article is the natural unit. Very long articles are split by sub-sections (*incisos*).

Each chunk is prefixed with its path, so it keeps its context:

```text
Disp. ANMAT 4616/2019 > Annex I > Art. 5
<article text>
```

The evaluation compares this against fixed-size chunks with overlap (the *chunking ablation*), so the
decision is measured, not assumed.

## Step 3: Validity metadata

Each regulation gets `amended_by` and `repealed_by` fields, from the public Infoleg dataset
(datos.gob.ar). For the regulations used in the validity traps we also record **which articles** each
amendment changed (`affected_articles`); otherwise the warning would appear on articles that never
changed.

**This is not done by AI.** It is reference data verified by hand (the `curador-normativo` agent
helps). It is the heart of the project: if this data is wrong, the system passes its own evaluation
while being wrong.

## Step 4: Embeddings (text → numbers)

An **embedding** is a list of numbers (384 in our case) that represents the **meaning** of a text.
Texts that talk about the same thing get similar numbers even if they use different words:
"import an unregistered drug" and "exceptional access to medicines" end up **close** to each other.

| Choice | Why |
|---|---|
| Model `intfloat/multilingual-e5-small` | Understands Spanish, small, runs on a Mac Intel without a GPU, free and local |
| Library `sentence-transformers` | Standard way to load and run embedding models |
| Prefixes `query:` / `passage:` | e5 was trained that way; without them it performs worse |
| Normalized vectors | So that inner product = cosine similarity |

The query and the documents must live in the **same embedding space** (p. 320). If the model changes,
the index is rebuilt: the index stores model name + corpus hash + chunking version in a manifest.

## Step 5: The index (FAISS)

`FAISS` (from Meta) answers "which stored vectors are closest to this one?" quickly. We use
`IndexFlatIP`: exact search with inner product over normalized vectors (= exact cosine).

**Why not a vector database** (Chroma, Qdrant, Pinecone…)? The book explains (p. 333–334) that vector
databases help when you add/delete vectors often or need filtering at scale. We have a static corpus
of a few hundred chunks: exact search in memory is enough, simpler to explain, and filters by validity
run in plain Python.

Next: [3. Answering a question](03-answering-a-question.md)
