# Requisitos para el impacto — debate PO × analista funcional

| Campo | Valor |
|---|---|
| Fecha | 2026-12-11 |
| Participantes | Product Owner (`.claude/agents/product-owner.md`) y analista funcional (`.claude/agents/analista-funcional.md`) |
| Formato | Tres rondas: postura inicial, respuesta cruzada y anclaje en el libro; síntesis del moderador |
| Base teórica | *Hands-On Large Language Models* (Alammar y Grootendorst), cap. 8 "Semantic Search and RAG" (+ caps. 6, 7 y 10) |
| Pregunta | ¿Qué necesita el proyecto para tener el mayor impacto al mostrarlo y conseguir una contratación? |

## 1. Diagnóstico compartido

El repo es un buen PRD con una fachada. `src/` solo tiene `__init__.py`, y `eval/`, `data/` y `reports/` están vacíos. La tabla de ablación del README tiene todas las celdas en "–", y `web/` funciona, pero sobre `simulado.js`, que además usa normas que **no están en el corpus del PRD** (Ley 26.529, 17.132, 26.657 y 25.326).

**Lo que lleva a una contratación no es la UI. Es una afirmación verificable:**

> "Un RAG común cita como vigente una norma modificada o derogada X de cada 10 veces. Este sistema, 0 de 10. Y lo podés reproducir con un comando."

## 2. Visión y momento wow

**Relato:** *"Tomé el pipeline del capítulo 8 de Hands-On LLMs tal cual, lo llevé al dominio que el propio
libro dice que le cuesta (textos legales, p. 329–330) y medí dónde se rompe: no sabe de tiempo."* El
baseline ingenuo **es** el pipeline del capítulo (búsqueda densa + prompt `stuff`).

**Visión:** un asistente de normativa sanitaria que nunca cita un artículo que ya no rige: o muestra la cita verificada con su vigencia, o se abstiene.

**Wow (los primeros 15 s del GIF):** pantalla partida, con la pregunta *"¿Qué necesito para importar un medicamento no registrado para un paciente?"*.

- **Izquierda, RAG ingenuo:** cita la Disp. 10401/2016 con total seguridad, aunque fue derogada en 2017.
- **Derecha, este sistema:** muestra la cita resaltada de la norma vigente (Disp. 4616/2019), el link oficial y el aviso **"La Disp. 10401/2016 fue derogada por la 10874/2017, a su vez derogada por la 4616/2019"**.
- **Cierre:** una pregunta fuera del corpus, que el sistema contesta con "Sin respuesta en la normativa indexada".

La demo se arma sobre la cadena **10401/2016 → derogada por 10874/2017 → derogada por 4616/2019 (vigente)**, verificada en los textos oficiales el 2026-12-11 (art. 16 de la 10874/2017 y art. 14 de la 4616/2019). El régimen 2025 se suma solo si el curador lo confirma con fuente oficial.

## 3. MVP consolidado (MoSCoW)

| Prioridad | Ítems |
|---|---|
| **Must** | Corpus de 12–15 normas con **fecha de corte** visible · cadena de acceso de excepción verificada · ingesta (RF-01) · chunking por artículo auditado (RF-02) · búsqueda híbrida BM25 + densa con RRF y ablación de 4 variantes (RF-03) · **rerank en la evaluación**, con caché de scores (en la demo en vivo, opcional) · contrato `Respuesta` (RF-04) · verificación de cita (RF-05) · vigencia decidida por código (RF-06) · informe reproducible (RF-07) · **baseline ingenuo (RF-09)** · **ablación de chunking, 2 variantes (RF-10)** · **MAP + AP con los ejemplos del libro (RF-11)** · **nDCG@5 graduado por vigencia** · **reindexado si cambia el modelo (RN-07)** · **curva del umbral (RN-08)** · set de 40 preguntas dividido dev/test · fallback de cuota sin stacktrace · `simulado.js` alineado con el corpus · README con la tabla "ingenuo vs. este" y GIF real |
| **Should** | Two-stage configurable con latencia por etapa (RF-12) · evaluación RAG con juez LLM (RF-13) · clasificar cada fallo como recuperación o generación · API FastAPI + página Consulta conectada (RF-08), **después** de tener los números · página Normas con la vigencia · log de abstenciones (JSONL, sin UI) · CI con badge, con tests que no usen red ni Groq · informe con 5 fallos analizados · bootstrap |
| **Could** | Fluency y perceived utility con revisión humana de 10 respuestas · tercera variante de chunking (sin prefijo de ruta) · demo con preguntas de ejemplo **precalculadas reales** servidas estáticas · régimen 2025 · lista de preguntas sin cobertura · validación externa del set · post en LinkedIn |
| **Won't** | Fine-tuning de embeddings y RAG avanzado (query rewriting, multi-query, multi-hop, query routing, agentic RAG): cada uno entra solo si falla una pregunta del set por esa causa · detección general de conflictos no explicados por modificación · normativa provincial · página Estado · demo online en vivo con reranker · datos internos de la empresa |

## 4. Requisitos funcionales

| Id | Requisito | Criterio de aceptación |
|---|---|---|
| RF-01 | Ingesta | Cada norma de `corpus.yaml` tiene su HTML en `data/raw/`, el log muestra ≥10 s entre pedidos y el comando falla con un error explícito si falta alguna |
| RF-02 | Chunking por artículo | En 5 normas auditadas, chunks = artículos, y la tabla "esperados vs. obtenidos" va en el informe. Cada chunk lleva `Norma > Anexo > Art. N` y su `id_norma` |
| RF-03 | Recuperación híbrida | Recall@5 ≥ 0,85 sobre el split test y la tabla de ablación completa con `make eval` |
| RF-04 | Contrato `Respuesta` | Schema Pydantic `{estado ∈ respondida/abstencion/error, texto, citas[{chunk_id, cita, norma, articulo, url, vigencia}], aviso_legal}`, el mismo en CLI y API, con test de contrato |
| RF-05 | Verificación de cita | Una cita adulterada devuelve `abstencion` (con test) |
| RF-06 | Vigencia por código | Si el LLM dice "vigente" sobre un chunk modificado, la salida igual muestra el badge (con test) |
| RF-07 | Informe reproducible | `reports/eval.md` incluye hash del corpus y del prompt, bootstrap y latencia p50/p95, y dos corridas dan los mismos números |
| RF-08 | UI Consulta | Pasa un checklist de 4 escenarios contra la API real: (a) respondida con cita, link, badge y aviso; (b) trampa con el badge de la modificadora; (c) "Sin respuesta" sin cita; (d) API caída o 429 con mensaje legible. Fuera del criterio: estilos, responsive y otras páginas |
| RF-10 | Ablación de chunking | Tabla con Recall@5 y MAP para: por artículo con ruta vs. tamaño fijo con overlap (300/50). Cap. 8, "Dividir textos largos en chunks" |
| RF-11 | MAP y Average Precision | `eval/metricas.py` reproduce en un test los ejemplos de AP del libro (fig. 8-20 a 8-23) y la tabla del README muestra Recall@5, MRR y MAP |
| RF-12 | Two-stage retrieval | N candidatos de la primera etapa y top-k configurables y registrados. Se compara rerank sobre 10 vs. 30 candidatos y se informa la latencia por etapa (fig. 8-14 con números) |
| RF-13 | Evaluación RAG (Liu et al.) | En el informe, citation precision (`in`) y citation recall + faithfulness (juez LLM sobre ~15–30 respuestas), con n, método y acuerdo juez vs. humano en 10 casos |
| RF-09 | Baseline ingenuo | Mismo corpus, mismo LLM, misma temperatura, búsqueda densa top-5 y prompt "respondé con cita", sin verificación, vigencia ni abstención. **Trampa fallada:** cita como aplicable un artículo modificado o derogado sin avisar. El resultado va en el README |

## 5. Reglas de negocio

| Id | Regla |
|---|---|
| RN-01 | **Cita válida:** subcadena literal (con espacios y comillas normalizados) de ≥8 palabras del chunk citado, y ese chunk está entre los recuperados |
| RN-02 | **Vigencia:** los estados posibles son `vigente`, `modificada`, `derogada` y `desconocida`, y `desconocida` nunca se muestra como vigente. Base por norma, más el campo `articulos_afectados`, curado a mano **solo para las normas de las ≥10 trampas**. Con ese dato el aviso es preciso ("Art. 5 sustituido por Disp. X"); sin él es genérico ("la norma tiene modificaciones; verificá el artículo"). El informe dice qué % de los avisos fueron genéricos |
| RN-03 | **Abstención:** el top-1 está por debajo del umbral calibrado **en dev**, o ninguna cita cumple RN-01, o la única cita válida es de una norma derogada sin chunk de su reemplazante |
| RN-04 | **Modificadora y modificada:** si se recuperan las dos, se muestran las dos y se marca cuál prevalece |
| RN-05 | **Texto original:** si el chunk es el texto original de una norma modificada, se muestra el aviso "texto original" |
| RN-06 | **Aviso legal y fecha de corte** en toda salida, incluidas las abstenciones |
| RN-07 | **Reindexado:** el índice guarda modelo, hash del corpus y versión del chunking. Si cualquiera de esos datos cambia, se reconstruye (con test). Consulta y documentos tienen que estar en el mismo espacio de embeddings (cap. 8, p. 320) |
| RN-08 | **Umbral con curva:** el umbral se elige sobre dev con la curva abstención correcta vs. respuestas perdidas, y el gráfico se publica (la limitación del libro "siempre devuelve algo", p. 328) |

## 6. Requisitos no funcionales

- **Latencia:** p95 ≤ 15 s en frío en la Mac Intel; ≤ 2 s con caché caliente para las preguntas del guion de la demo.
- **Costo:** $0. El informe reporta cuántas llamadas a Groq hizo cada corrida.
- **Reproducibilidad:** `uv sync && uv run normativa eval` funciona en una máquina limpia y dos corridas dan métricas idénticas.
- **Trazabilidad:** cada respuesta registra modelo, versión del prompt, hash del corpus y chunk_ids.

## 7. Set de evaluación

- 40 preguntas: **≥10 trampas de vigencia**, **≥8 sin respuesta** en el corpus y ≈10 en el split dev para calibrar. El split test se congela antes de calibrar el umbral y el prompt.
- Lo arman Diego y el curador. Cada pregunta tiene su artículo gold con URL oficial, verificado por el curador.
- El informe declara: "set armado por el autor, sin preguntas reales de usuarios".

## 8. Métricas que se publican

| Métrica | Objetivo | Dónde |
|---|---|---|
| **Trampas de vigencia falladas: ingenuo vs. este** | este = 0/10 | README, primera pantalla |
| Recall@5, MRR y **MAP** por variante | ≥ 0,85 Recall@5 (híbrida + rerank) | README |
| nDCG@5 graduado por vigencia (2 vigente / 1 misma norma o modificadora / 0 derogada) | — | README (milla extra) |
| Citas verificadas literalmente | ≥ 95 % | README |
| Abstención correcta | ≥ 90 % | README |
| Falsas abstenciones | ≤ 15 % | README |
| Latencia p50/p95 y costo | ≤ 15 s · $0 | Informe |
| Ablación de chunking, citation recall, faithfulness, latencia por etapa, intervalos bootstrap | — | Informe |
| Tiempo ahorrado | Solo con la fórmula y los supuestos a la vista, rotulado como estimación | Pitch |

**Regla:** se publica el número real aunque no alcance el objetivo, junto con el análisis de fallos. No se ajusta el umbral sobre el set de test.

## 9. Casos borde que destruyen la credibilidad

1. Cita la Disp. 10401/2016 como vigente.
2. Marca una derogación parcial como si toda la norma estuviera vigente, o toda derogada.
3. Responde un inciso modificado con el texto original, sin aviso.
4. Responde una pregunta fuera de dominio en lugar de abstenerse.
5. La cita está "verificada" pero pertenece a otro artículo (falla de chunking).
6. Con la cuota de Groq agotada en vivo, tira un stacktrace.
7. Responde con seguridad una pregunta ambigua.
8. Por una fuente caída durante la ingesta, el corpus queda incompleto sin aviso.

Cada uno tiene que tener al menos un caso en el set o un test.

## 10. La vidriera

| Artefacto | Qué tiene que verse |
|---|---|
| README | Frase pitch, GIF y la tabla de 3 filas "ingenuo vs. este" en la primera pantalla. Después la ablación, el diagrama de arquitectura, las limitaciones conocidas (vigencia a nivel norma fuera de las trampas, set armado por el autor) y "qué decidí no hacer" |
| GIF de 60 s | Pantalla partida (vigencia) → abstención → click al link oficial, con subtítulos |
| `reports/eval.md` | Metodología, set, ablación con bootstrap, auditoría de chunking, 5 fallos analizados y latencia |
| Pitch para la empresa | Una página: riesgo evitado, tiempo ahorrado (con su fórmula) y fase 2 |
| Post en LinkedIn | Gancho: "Le pregunté a un RAG común por una norma de ANMAT y me citó una derogada" |

**Prohibido:** publicar GIFs, capturas o demos hechos sobre `simulado.js`. La build de la demo falla si no hay API real ni respuestas precalculadas con hash del corpus.

## 11. Cambios propuestos al PRD

- Sumar el baseline ingenuo (RF-09), la falsa abstención como métrica, el RNF de latencia, la fecha de corte y el guion de la demo.
- Abstención correcta: subir el objetivo de ≥80 % a ≥90 % y sumar falsas abstenciones ≤15 %.
- Corpus: bajar de 15–25 normas a 12–15.
- "Detectar conflictos" pasa a ser parte de la vigencia (RN-04).
- Vigencia: base por norma, más `articulos_afectados` curado en las normas de las trampas.
- Fase 4, "hecho cuando": README con GIF real + tabla con números + informe publicado.
- Congelar `web/` (salvo alinear el simulado) hasta tener números de RF-03, RF-05 y RF-06.

## 12. Base en el libro

### Trazabilidad

| Requisito | Concepto del libro | Dónde |
|---|---|---|
| RF-02 Chunking por artículo + ruta | Varios vectores por documento; agregar el título al chunk | Cap. 8, p. 330–333, fig. 8-7 a 8-10 |
| RF-03 Híbrida + rerank | Dense retrieval, BM25, hybrid search, reranking, cross-encoder (monoBERT), two-stage | Cap. 8, p. 319–340. El libro justifica BM25 en textos legales (p. 329–330) |
| RF-03 FAISS | Nearest neighbor search vs. vector databases | Cap. 8, p. 324 y 333–334 |
| RN-03 / RN-08 Abstención | "Siempre devuelve algo" (masa de la Luna); umbral de similitud | Cap. 8, p. 321 y 328–329 |
| RF-04 Contrato | Verificación de la salida, salida estructurada | Cap. 6 |
| RF-05 / RN-01 Cita | Grounded generation, citas | Cap. 8, p. 349–352. Verificar con `in` es milla extra |
| Prompt RAG | Plantilla de prompt con `context` | Cap. 8, p. 353–354 |
| RF-07 / RF-11 Evaluación | Relevance judgments, test suite, MAP, nDCG | Cap. 8, p. 341–348 |
| RF-09 Baseline | Comparar sistema 1 vs. sistema 2 con el mismo set | Cap. 8, fig. 8-17 a 8-19 |
| RF-13 Evaluación RAG | Fluency, perceived utility, citation recall/precision; LLM-as-a-judge, Ragas | Cap. 8, "Evaluación de RAG" (p. 357–358) |
| Reproducibilidad | Parámetros de generación deterministas | Cap. 6 |
| Vigencia (RF-06, RN-02, RN-04, RN-05), ingesta, UI, aviso legal | — | **Milla extra** |

**Corrección:** Recall@k, MRR, *lost in the middle* y "depurá primero el retriever" **no están en el capítulo 8**.
En el README y en `.claude/skills/ingeniero-rag/SKILL.md` tienen que figurar como "métricas IR estándar,
además del libro", no como contenido del capítulo.

### Figuras del libro reproducidas con datos propios

| Reproducción | Origen en el libro | Costo |
|---|---|---|
| Consulta con sigla (`RAEM-NR`, `4616/2019`) donde BM25 gana y la densa falla, y una parafraseada donde pasa lo contrario, con su rerank | Ejemplo densa vs. BM25 vs. rerank (p. 326–341) | Bajo |
| "Masa de la Luna" propia: pregunta fuera del corpus con score alto + curva del umbral | p. 328 | Bajo-medio |
| Fig. 8-14 con latencias reales por etapa | Pipeline de dos etapas | Bajo |
| Bi-encoder vs. cross-encoder: latencia por par y aporte a Recall@5 | Comparación del capítulo | Bajo |
| AP de las figuras + AP de una consulta real donde el ingenuo pone primero la versión derogada | Fig. 8-20 a 8-23 | Muy bajo |
| nDCG sin vs. con rerank | MIRACL: 36,5 → 62,8 en nDCG@10 (p. 340) | Cero extra |

### Desvíos a propósito (sección "Decisiones frente al libro" del README)

- **FAISS exacto (`IndexFlatIP` normalizado) sin base vectorial:** el corpus es estático y de cientos de chunks; los filtros por vigencia se aplican en Python.
- **Sin citas nativas de Cohere:** Groq no las tiene, así que se pide la frase textual + `[cN]` y el código la verifica con `in`. Es más estricto que una cita que nadie verifica.
- **Groq en vez de Phi-3 local:** en CPU sin GPU no da una latencia de demo. Embeddings y reranker siguen siendo locales, como en el libro.
- **Sin `RetrievalQA` de LangChain:** el pipeline se arma a mano para poder señalar cada etapa.
- **Sin RAG avanzado, Ragas ni fine-tuning:** entran solo si falla una pregunta del set por esa causa.

### Cómo evitar que parezca un proyecto de tutorial

1. En el README va primero el problema y el número de vigencia; el libro aparece recién en "Fundamentos". La tabla "Cobertura del capítulo 8" pasa al informe.
2. Nada de datos de juguete: cada figura reproducida usa normativa argentina real.
3. Mostrar dónde el libro se queda corto y cómo se resolvió: no modela el tiempo → vigencia; el modelo local pierde las citas → `[cN]` + `in`; dominio legal → BM25 medido.
4. Presentar el baseline como "el pipeline del capítulo" y mostrar en un número cuánto pierde.

Vocabulario del libro para el README y el informe: dense retrieval · lexical search / BM25 · hybrid search ·
reranking · cross-encoder · two-stage retrieval · chunking (multiple vectors per document, overlapping
chunks) · nearest neighbor search vs. vector database · relevance judgments · average precision · MAP ·
nDCG · grounded generation · RAG prompt template · citation recall / precision · fluency · perceived
utility · faithfulness · answer relevance · LLM-as-a-judge.

## 13. Decisiones de Diego (2026-12-11)

Las cuatro se aprobaron como proponían los agentes y ya están en el PRD (sección 12):

1. La demo se arma sobre **10401/2016 → 10874/2017 → 4616/2019** (corregida el 2026-12-11: dos derogaciones, no una modificación); el régimen 2025 no la bloquea.
2. **Sin demo online en vivo:** GIF + preguntas de ejemplo con respuestas precalculadas reales.
3. Se cura **`articulos_afectados`** a mano para las normas de las trampas; la métrica se llama "vigencia correcta".
4. La tabla de cobertura del capítulo 8 sale del README y pasa a [FUNDAMENTOS.md](FUNDAMENTOS.md).
