# normativa-salud-rag

Asistente que responde preguntas sobre la **normativa sanitaria argentina** (ANMAT, acceso de excepción
a medicamentos, enfermedades poco frecuentes, distribución, trazabilidad, psicotrópicos) con
**cita textual del artículo exacto** y **aviso de vigencia** cuando la norma citada fue modificada o derogada.

> Un RAG común cita con seguridad un artículo que ya no rige. Este no: o muestra la cita verificable
> y su vigencia, o se abstiene.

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

## Qué robamos (y cómo lo simplificamos)

| De | Idea | Nuestra versión |
| --- | --- | --- |
| NotebookLM | Cita = fragmento textual con link a la fuente | Frase exacta + norma + artículo + URL oficial |
| RAGFlow | Chunking que respeta la estructura | Un chunk por artículo, sin OCR |
| Anthropic Contextual Retrieval | Anteponer contexto a cada chunk | Anteponer `Norma > Anexo > Artículo` sin llamar al LLM |
| Intercom Fin | Detectar contenido contradictorio | Conflictos entre normas → casi siempre una modifica a otra → vigencia |
| Kapa.ai / Inkeep | Agrupar preguntas sin respuesta | Lista de preguntas sin cobertura en el corpus (qué normas sumar) |

## Cobertura del capítulo 8 (Hands-On Large Language Models)

| Concepto | Dónde |
| --- | --- |
| Dense retrieval + FAISS (`IndexFlatIP`) | `index.py` |
| Embeddings asimétricos (`query:` / `passage:` en e5) | `index.py` |
| Chunking: por artículo vs. tamaño fijo + overlap | `ingest.py` + ablación |
| Búsqueda híbrida (BM25 + densa) | `index.py` |
| Reranking con cross-encoder | `index.py` |
| "Siempre devuelve algo" → umbral + abstención | `answer.py` |
| Plantilla de prompt + generación anclada con citas | `answer.py` + `prompts/` |
| Filtrado por metadatos (vigencia, organismo, año) | `index.py` |
| Evaluación de recuperación: Recall@5, MRR, nDCG@5, MAP | `eval/` |
| Citation precision (verificación `in` + juez LLM sobre una muestra) | `eval/` |

**Fuera a propósito:** multi-hop y agentic (solo si aparecen preguntas que encadenan normas y la
recuperación simple falla), fine-tuning de embeddings (solo si la ablación muestra fallas con términos
como RAEM-NR o GLN), query rewriting (solo si la evaluación lo pide), base vectorial (cientos de chunks:
FAISS exacto alcanza).

## Evaluación

- `eval/retrieval.jsonl`: ~40 preguntas con el artículo correcto, armado a mano. Incluye preguntas
  **sin respuesta** en el corpus y preguntas sobre **normas modificadas**.
- Tabla de ablación (resultado central):

| Variante | Recall@5 | MRR | nDCG@5 |
| --- | --- | --- | --- |
| Solo densa | – | – | – |
| Solo BM25 | – | – | – |
| Híbrida | – | – | – |
| Híbrida + rerank | – | – | – |

- Generación: % citas válidas, abstención correcta, vigencia correcta, juez LLM sobre ~30 respuestas.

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
.claude/agents/  # subagentes: rag-prompt-engineer, curador-normativo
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
