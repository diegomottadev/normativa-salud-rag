# normativa-salud-rag

Asistente que responde preguntas sobre la **normativa sanitaria argentina** (ANMAT, acceso de excepción
a medicamentos, enfermedades poco frecuentes, distribución, trazabilidad, psicotrópicos) con
**cita textual del artículo exacto** y **aviso de vigencia** cuando la norma citada fue modificada o derogada.

> Un RAG común cita con seguridad un artículo que ya no rige. Este no: o muestra la cita verificable
> y su vigencia, o se abstiene.

## Resultado central

El baseline es el pipeline del capítulo 8 de *Hands-On Large Language Models* (búsqueda densa + prompt
con contexto). Las dos versiones se corren sobre el mismo set, que incluye trampas de vigencia: preguntas
cuya respuesta "obvia" es una norma modificada o derogada.

| | Pipeline del capítulo (baseline) | Este sistema |
| --- | --- | --- |
| Trampas de vigencia falladas | X / 10 | objetivo 0 / 10 |
| Citas verificadas literalmente | — | objetivo ≥ 95 % |
| Abstención correcta / falsas abstenciones | no se abstiene | objetivo ≥ 90 % / ≤ 15 % |

> **En construcción:** la tabla se completa con números reales al terminar la fase 3, y se regenera con
> `uv run normativa eval`. Hasta entonces no hay GIF ni demo: la web usa datos simulados.

Requisitos del producto: [docs/PRD.md](docs/PRD.md). Caso de negocio: una distribuidora de
medicamentos (gerenciamiento farmacéutico, drogas huérfanas).

## Qué hace

1. **Ingesta:** descarga las normas del corpus desde `argentina.gob.ar/normativa` (Crawl-delay 10 s, reintentos, caché).
2. **Chunking por artículo:** cada artículo es un chunk con ruta `Norma > Anexo > Artículo`.
3. **Metadatos de vigencia:** `modificada_por` / `derogada_por` (dataset Base Infoleg, datos.gob.ar).
4. **Recuperación:** BM25 + embeddings locales (FAISS) → reranker local → top 5.
5. **Respuesta con cita textual:** el modelo devuelve la frase exacta + norma + artículo; el código verifica `cita in chunk`.
6. **Vigencia:** si la norma citada fue modificada o derogada, la respuesta lo dice.
7. **Abstención:** si la normativa indexada no responde, lo dice.

> Muestra lo que dice la normativa publicada, con cita. **No es asesoramiento legal.**

## La idea simple

**Cita textual + verificación con `in`.** Gratis, determinística y sin gastar cuota: reemplaza a un juez
LLM para el chequeo principal. Sin cita verificable, no hay respuesta.

## Evaluación

- `eval/retrieval.jsonl`: ~40 preguntas con el artículo correcto, armadas a mano y verificadas contra la
  fuente oficial. Al menos 10 **trampas de vigencia** y 8 preguntas **sin respuesta** en el corpus.
  Split dev (calibración del umbral y del prompt) / test (se reporta). Set armado por el autor, sin
  preguntas reales de usuarios.
- **Recuperación:** ablación densa / BM25 / híbrida / híbrida + rerank, con Recall@5, MRR y MAP, más
  **nDCG@5 graduado por vigencia** (2 = artículo vigente, 1 = misma norma o la que la modifica,
  0 = versión derogada). Ablación de chunking: por artículo vs. tamaño fijo con overlap.
- **Generación:** citas verificadas (`cita in chunk`), abstención correcta y falsas abstenciones (umbral
  elegido con una curva), vigencia correcta, citation recall y faithfulness con juez LLM sobre una muestra.
- **Informe:** `reports/eval.md`, con intervalos por bootstrap, latencia por etapa en CPU y los fallos
  analizados.

## Fundamentos

El proyecto aplica el capítulo 8 (*Semantic Search and RAG*) de *Hands-On Large Language Models*
(Alammar y Grootendorst) a textos legales, el dominio que el propio libro marca como difícil para la
búsqueda densa, y le agrega lo que el capítulo no modela: **el tiempo** (vigencia).

[docs/FUNDAMENTOS.md](docs/FUNDAMENTOS.md) tiene la cobertura del capítulo con páginas, las figuras del
libro reproducidas con datos propios y las decisiones frente al libro: FAISS sin base vectorial, citas
verificadas en código en lugar de las nativas de Cohere, Groq en lugar de Phi-3 local, pipeline sin
LangChain y sin RAG avanzado hasta que el set lo pida.

Para aprender el proyecto desde cero (en inglés): [docs/fundamentals/](docs/fundamentals/README.md).

## Qué robamos (y cómo lo simplificamos)

| De | Idea | Nuestra versión |
| --- | --- | --- |
| NotebookLM | Cita = fragmento textual con link a la fuente | Frase exacta + norma + artículo + URL oficial |
| RAGFlow | Chunking que respeta la estructura | Un chunk por artículo, sin OCR |
| Anthropic Contextual Retrieval | Anteponer contexto a cada chunk | Anteponer `Norma > Anexo > Artículo` sin llamar al LLM |
| Intercom Fin | Detectar contenido contradictorio | Conflictos entre normas → casi siempre una modifica a otra → vigencia |
| Kapa.ai / Inkeep | Agrupar preguntas sin respuesta | Lista de preguntas sin cobertura en el corpus (qué normas sumar) |

**Fuera a propósito:** query rewriting, multi-query, multi-hop, routing y agentic RAG (cada uno entra
solo si falla una pregunta del set por esa causa), fine-tuning de embeddings (solo si la ablación muestra
fallas con términos como RAEM-NR o GLN), base vectorial (cientos de chunks: FAISS exacto alcanza) y demo
online en vivo (GIF + respuestas precalculadas reales).

## Estructura

```text
src/normativa_salud_rag/
  ingest.py      # descarga + chunking por artículo + metadatos
  index.py       # BM25 + FAISS + rerank
  answer.py      # respuesta con cita textual, vigencia y abstención
  prompts/       # un archivo por prompt, versionados
data/            # normas descargadas y chunks (no se versiona)
eval/            # sets de evaluación + PROMPTS_LOG.md
docs/PRD.md      # requisitos del producto
docs/REQUISITOS-IMPACTO.md  # debate PO × analista funcional: MVP, RF/RN, vidriera
docs/FUNDAMENTOS.md         # base en el capítulo 8 de Hands-On LLMs
docs/fundamentals/           # curso paso a paso del proyecto (en inglés)
.claude/agents/  # subagentes: rag-prompt-engineer, curador-normativo, product-owner, analista-funcional
.claude/skills/  # skills de rol: analista-producto, ingeniero-rag
```

## Stack

Detalle, versiones verificadas y lo descartado: [docs/STACK.md](docs/STACK.md).

- **LLM:** Groq (plan gratis) vía `langchain-groq`, con fallback entre modelos (patrón de `lookprice/modelos.py`).
- **Embeddings (local):** `intfloat/multilingual-e5-small` (o `BAAI/bge-m3`).
- **Reranker (local):** `BAAI/bge-reranker-v2-m3`.
- **Búsqueda:** `rank-bm25` + `faiss-cpu`.
- **Frontend (después de las métricas):** template Babylon React 9.0.0 (PrimeReact 9 + PrimeFlex 3), consumiendo la API FastAPI.
- **Cuota:** caché en disco de cada llamada al LLM y ejecución reanudable.
- **Datos:** solo normativa pública. Nada de datos internos de empresas.

## Historia

v0.1 era una auditoría de la documentación pública de una empresa del sector. El sitio tiene 10 páginas (~4.100
palabras): entra entero en un prompt y RAG no aportaba nada. Ver PRD, sección 11.
