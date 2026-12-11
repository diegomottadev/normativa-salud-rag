# Fundamentals

A from-scratch explanation of what `normativa-salud-rag` is, how it works, which technologies it uses
and why. Read it in order: each lesson builds on the previous one.

| # | Lesson | What you learn |
|---|---|---|
| 1 | [The problem and the idea (RAG)](01-the-problem-and-rag.md) | Why the project exists, what RAG is, and what this project adds to it |
| 2 | [Preparing the corpus](02-preparing-the-corpus.md) | Ingestion, chunking, validity metadata, embeddings, the FAISS index |
| 3 | [Answering a question](03-answering-a-question.md) | Hybrid search, reranking, grounded generation, citation check, validity, abstention |
| 4 | [Evaluation](04-evaluation.md) | Test set, retrieval metrics, ablation, the naive baseline |
| 5 | [Tech stack and constraints](05-tech-stack.md) | Every tool, why it was chosen, and what was left out on purpose |
| 6 | [Roadmap](06-roadmap.md) | What gets built next, step by step, and what each step teaches |
| — | [Build log](log/README.md) | What was actually done at each task, why, and what it teaches |

## The book behind it

The project applies chapter 8 (*Semantic Search and Retrieval-Augmented Generation*) of
**Hands-On Large Language Models** by Jay Alammar and Maarten Grootendorst (O'Reilly, 2024). Page
references in these lessons point to that chapter. The detailed chapter → code map (in Spanish) is in
[../FUNDAMENTOS.md](../FUNDAMENTOS.md).

## Glossary

| Term | Meaning |
|---|---|
| **LLM** | Large Language Model: a model that generates text (Llama, Qwen, GPT…) |
| **RAG** | Retrieval-Augmented Generation: search first, then let the LLM answer using what was found |
| **Chunk** | A piece of a document that is indexed and retrieved on its own. Here: one article of a regulation |
| **Embedding** | A list of numbers that represents the meaning of a text; similar meanings → nearby vectors |
| **Dense retrieval** | Search by meaning, comparing embeddings |
| **BM25 / lexical search** | Search by exact words (keywords, acronyms, numbers) |
| **Hybrid search** | Dense + lexical search, merged into one ranking |
| **RRF** | Reciprocal Rank Fusion: merges rankings with `1 / (60 + rank)` |
| **Bi-encoder** | Encodes query and document separately, then compares. Fast, approximate |
| **Cross-encoder / reranker** | Reads query and document together and scores relevance. Slow, precise |
| **Grounded generation** | The LLM answers only from the retrieved text, and cites it |
| **Hallucination** | The LLM states something not supported by any source |
| **Abstention** | The system says "not in the indexed regulations" instead of answering |
| **Validity (vigencia)** | Whether a regulation or article is still in force, or was amended/repealed |
| **Ablation** | Removing one component at a time to measure what each one contributes |
| **Baseline** | The simple reference system you compare against |
