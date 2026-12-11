# Fundamentos: el capítulo 8 de *Hands-On Large Language Models*

El proyecto aplica el capítulo 8 (*Semantic Search and Retrieval-Augmented Generation*) de
*Hands-On Large Language Models* (Jay Alammar y Maarten Grootendorst, O'Reilly, 2024) a un dominio real:
la normativa sanitaria argentina. Toma el pipeline del capítulo, lo lleva a textos legales (el dominio que
el propio libro señala como difícil para la búsqueda densa, p. 329–330) y mide dónde se rompe: **el
pipeline no sabe de tiempo**. Este sistema lo resuelve con vigencia.

El baseline ingenuo de la evaluación es el pipeline del capítulo: búsqueda densa + prompt con `context`.

## Cobertura del capítulo 8

| Concepto del capítulo | Dónde | Sección del libro |
| --- | --- | --- |
| Dense retrieval + nearest neighbor search (FAISS `IndexFlatIP`) | `index.py` | p. 319–324 |
| Embeddings: consulta y documentos en el mismo espacio → reindexar si cambia el modelo | `index.py` (manifest con modelo + hash del corpus + versión del chunking) | p. 320 |
| Chunking: un vector vs. varios vectores por documento, overlap, título en el chunk | `ingest.py` + ablación de chunking | p. 330–333, fig. 8-7 a 8-10 |
| Lexical search (BM25) y hybrid search | `index.py` | p. 326–330 |
| Reranking con cross-encoder, two-stage retrieval (first-stage retriever) | `index.py` | p. 336–341, fig. 8-14 |
| "Siempre devuelve algo" → umbral de abstención con curva | `answer.py` | p. 321, 328–329 |
| Nearest neighbor search vs. vector databases | Decisión documentada abajo | p. 333–334 |
| Grounded generation + plantilla de prompt RAG | `answer.py` + `prompts/` | p. 349–354 |
| Relevance judgments, test suite, average precision, MAP, nDCG | `eval/` (`metricas.py` reproduce los ejemplos de AP del libro en un test) | p. 341–348, fig. 8-16 a 8-23 |
| Evaluación de RAG: fluency, perceived utility, citation recall, citation precision; LLM-as-a-judge, faithfulness, answer relevance | `eval/` | p. 357–358 |

**Además del libro** (métricas y prácticas estándar de IR/RAG que el capítulo 8 no trae): Recall@k, MRR,
*lost in the middle*, clasificar cada fallo como recuperación o generación, intervalos por bootstrap.
Salida estructurada y parámetros de generación deterministas: capítulo 6.

## Figuras del libro reproducidas con datos propios

| Reproducción | Origen en el libro |
| --- | --- |
| Consulta con sigla (`RAEM-NR`, `4616/2019`) donde BM25 gana y la densa falla, y una parafraseada donde pasa lo contrario | Densa vs. BM25 vs. rerank (p. 326–341) |
| Pregunta fuera del corpus que igual recibe un score alto + curva del umbral | "Masa de la Luna" (p. 328) |
| Pipeline de dos etapas con la latencia real de cada etapa en CPU | Fig. 8-14 |
| Bi-encoder vs. cross-encoder: latencia por par y aporte a Recall@5 | "Cómo funcionan los modelos de reranking" (p. 340–341) |
| AP de una consulta real donde el baseline pone primero la versión derogada | Fig. 8-20 a 8-23 |
| nDCG sin vs. con rerank | MIRACL: de 36,5 a 62,8 en nDCG@10 (p. 340) |

## Decisiones frente al libro

| El libro | Este proyecto | Por qué |
| --- | --- | --- |
| Base vectorial para agregar/filtrar | FAISS exacto en memoria (`IndexFlatIP` con vectores normalizados = coseno) | Corpus estático de cientos de chunks; los filtros por vigencia se aplican en Python |
| Citas nativas de `co.chat` (Cohere) | Frase textual + id `[cN]`, verificada en código con `in` | Groq no tiene citas nativas; además es más estricto que una cita que nadie verifica |
| Phi-3 local o Cohere como generador | Groq (plan gratis) con caché y fallback; embeddings y reranker locales | Phi-3 en CPU sin GPU no da latencia de demo |
| `RetrievalQA` de LangChain (`chain_type="stuff"`) | Pipeline armado a mano | Poder señalar cada etapa en el código |
| RAG avanzado: query rewriting, multi-query, multi-hop, query routing, agentic RAG (p. 355–357) | Fuera | Cada escalón entra solo si falla una pregunta del set por esa causa |
| Fine-tuning de embeddings (p. 334–336) | Fuera | Solo si la ablación muestra fallas con términos del dominio (RAEM-NR, GLN, BPD) |
| Ragas | Juez propio sobre una muestra | La métrica principal (citation precision) es determinística |

## Milla extra (lo que el libro no hace)

1. **Vigencia como dato de primera clase**, decidida por el código y no por el LLM.
2. **nDCG graduado por vigencia:** 2 = artículo vigente correcto, 1 = misma norma o la que la modifica, 0 = versión derogada.
3. **Citation precision determinística** (`cita in chunk`, ≥8 palabras).
4. **Abstención medida** con curva del umbral y tasa de falsas abstenciones.
5. **Baseline ingenuo** (el pipeline del capítulo) contra trampas de vigencia.
6. **Latencia por etapa** en CPU sin GPU e **intervalos por bootstrap**.
