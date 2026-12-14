# PRD — Asistente de normativa sanitaria con citas

| Campo | Valor |
|---|---|
| Estado | Borrador v0.3 (requisitos para el impacto, ver [REQUISITOS-IMPACTO.md](REQUISITOS-IMPACTO.md)) |
| Fecha | 2026-12-11 (v0.2: 2026-11-27) |
| Base teórica | *Hands-On Large Language Models* (Alammar y Grootendorst), cap. 8 — ver [FUNDAMENTOS.md](FUNDAMENTOS.md) |
| Caso de negocio | Distribuidora de medicamentos ("la empresa"): distribución, gerenciamiento farmacéutico, drogas huérfanas |

## 0. Cambio de enfoque (v0.1 → v0.2)

La v0.1 era una auditoría del sitio público de la empresa. La fase 0 mostró que el sitio tiene 10 páginas
y ~4.100 palabras: entra entero en un prompt y RAG no aporta nada (ver sección 11).

**Nuevo enfoque:** un asistente que responde preguntas sobre la **normativa sanitaria argentina que
regula el negocio de la empresa** (acceso de excepción a medicamentos, enfermedades poco frecuentes,
distribución, trazabilidad, psicotrópicos), con **cita textual al artículo exacto** y aviso de
**vigencia** cuando una norma fue modificada o derogada.

## 1. Problema

La regulación que aplica a la empresa está repartida en decenas de leyes, decretos y disposiciones de
ANMAT que se modifican entre sí (por ejemplo, el régimen de acceso de excepción cambió en 2016, 2017,
2019 y posiblemente 2025). Hoy, responder "¿qué necesito para importar un medicamento no registrado
para un paciente?" exige saber qué norma rige, cuál está vigente y en qué artículo está.

Un error acá no es un chatbot que se equivoca: es una importación rechazada, un sumario de ANMAT o
un paciente sin tratamiento.

## 2. Propuesta

Un asistente (CLI primero) que:

- responde en español con **cita textual + norma + artículo + link oficial**;
- **avisa la vigencia**: si la norma citada fue modificada o derogada, lo dice y muestra cuál la reemplaza;
- **se abstiene** cuando la normativa indexada no responde la pregunta;
- cuando recupera una norma y la que la modifica, **muestra las dos** y marca cuál prevalece (los conflictos
  entre normas se tratan como vigencia).

Y un informe de evaluación con métricas reales: es lo que convierte un demo en algo creíble.

**Afirmación central (verificable):** el pipeline del capítulo 8 de *Hands-On LLMs* (búsqueda densa + prompt)
cita como vigente una norma modificada o derogada X de cada 10 trampas; este sistema, 0 de 10, y se
reproduce con un comando.

## 3. Usuarios

| Usuario | Qué necesita |
|---|---|
| **Área regulatoria / calidad de la empresa** | Encontrar rápido el artículo vigente que aplica |
| **Atención a pacientes** de la empresa — fase 2 | Responder consultas frecuentes con respaldo normativo |
| **CEO** | Ver en 5 minutos que el sistema es confiable y dónde ahorra tiempo o riesgo |
| **Evaluador técnico** | Metodología y métricas verificables |

## 4. Métricas de éxito

| Métrica | Objetivo inicial |
|---|---|
| **Trampas de vigencia falladas: baseline ingenuo vs. este sistema** | este = 0/10 |
| Recall@5 (híbrida + rerank), con MRR y MAP por variante | ≥ 0,85 |
| nDCG@5 graduado por vigencia (2 vigente / 1 misma norma o modificadora / 0 derogada) | se reporta |
| Citas válidas (`cita in chunk`, ≥8 palabras) | ≥ 95 % |
| Abstención correcta | ≥ 90 % |
| Falsas abstenciones | ≤ 15 % |
| Latencia p95 por consulta (Mac Intel, sin GPU) | ≤ 15 s en frío; ≤ 2 s con caché para el guion de la demo |
| Costo | $0 (Groq plan gratis + modelos locales) |

Se publica el número real aunque no llegue al objetivo, con el análisis de fallos. El umbral se calibra en
el split dev y se reporta en test.

## 5. Corpus inicial (~12–15 normas, con fecha de corte visible)

Fuente: páginas oficiales `argentina.gob.ar/normativa/nacional/<id>/texto` (+ metadatos de
modificaciones del dataset Base Infoleg en datos.gob.ar). Ids y vigencia verificados en `data/corpus.yaml`: 15 normas al 2026-12-13 (las de la tabla, salvo las dos marcadas como fuera). Prioridad: la cadena completa de acceso de excepción.
La demo se arma sobre la cadena **Disp. 10401/2016 → derogada por Disp. 10874/2017 → derogada por Disp. 4616/2019 (vigente)**: dos derogaciones seguidas, verificadas en los textos oficiales (art. 16 de la 10874/2017 y art. 14 de la 4616/2019). El régimen 2025 entra solo si se confirma con fuente oficial; al 2026-12-11 Infoleg no registra cambios en la 4616/2019.

| Tema | Normas |
|---|---|
| Marco general | Ley 16.463 (medicamentos), Decreto 150/92, Ley 17.565 (farmacia) |
| Enfermedades poco frecuentes | Ley 26.689, Decreto 794/2015, Res. 641/2021 (listado) |
| Acceso de excepción (ex uso compasivo) | Disp. 10401/2016 (RAEM), Disp. 10874/2017 (RAEM-NR), Disp. 4616/2019; régimen 2025: **fuera** (Infoleg no lo registra al 2026-12-11) |
| Distribución | Disp. 7038/2015 (tránsito interjurisdiccional), Disp. 2069/2018 (BPD); Disp. 72/2026: **fuera** (da de baja a firmas puntuales; su anexo está solo en el Boletín Oficial) |
| Trazabilidad | Res. MS 435/2011, Disp. 3683/2011 |
| Sustancias controladas | Ley 17.818 (estupefacientes), Ley 19.303 (psicotrópicos) |

## 6. Alcance

### Dentro (MVP)

1. **Ingesta:** descarga de las normas del corpus respetando `Crawl-delay: 10`, con reintentos (hay errores 500) y caché en disco.
2. **Chunking por artículo:** cada artículo es un chunk, con ruta `Norma > Anexo > Artículo` antepuesta. Artículos largos: división por incisos.
3. **Metadatos:** tipo, número, año, organismo, URL, `modificada_por`, `derogada_por`.
4. **Índice:** BM25 + FAISS (`IndexFlatIP`) con `multilingual-e5-small` (prefijos `query:`/`passage:`), fusión, rerank con `bge-reranker-v2-m3`, top 5.
5. **Respuesta:** chunks con ID (`[c12]`), salida con estado, respuesta, **cita textual**, norma y artículo.
6. **Verificación:** `cita in chunk` en código. Sin cita verificable, no hay respuesta.
7. **Vigencia:** la decide el código, no el LLM. Estados `vigente` / `modificada` / `derogada` / `desconocida` (nunca se muestra como vigente). Base por norma + `articulos_afectados` curado a mano para las normas de las trampas; sin ese dato, aviso genérico.
8. **Evaluación:** set de ~40 preguntas con artículo correcto (≥10 trampas de vigencia, ≥8 sin respuesta), dividido dev/test; **baseline ingenuo** (el pipeline del cap. 8) sobre el mismo set; ablación de recuperación (densa / BM25 / híbrida / + rerank) y de chunking (por artículo vs. tamaño fijo con overlap); MAP, nDCG y curva del umbral de abstención.
9. **Operación con cuota:** caché de llamadas al LLM, ejecución reanudable, fallback entre modelos de Groq.

### Fuera (y por qué)

- **Asesoramiento legal:** el sistema muestra lo que dice la norma con cita; no interpreta casos.
- **Interfaz web:** después de tener métricas (congelada hasta entonces; ningún GIF ni captura sobre datos simulados). Cuando se haga, usa el template **Babylon React 9.0.0** (PrimeReact 9, PrimeFlex 3, React 18, react-router 6) y consume la API FastAPI.
- **RAG avanzado (rewriting, multi-query, multi-hop, routing, agentic):** cada uno entra solo si falla una pregunta del set por esa causa.
- **Demo online en vivo:** la demo usa GIF + preguntas de ejemplo con respuestas precalculadas reales.
- **Conflictos no explicados por una modificación:** fuera del MVP.
- **Normativa provincial:** solo nacional en el MVP.
- **Datos internos de la empresa:** fase 2, con autorización.
- **Fine-tuning de embeddings:** solo si la ablación muestra fallas con términos técnicos.

## 7. Requisitos no funcionales

- **Fidelidad y vigencia sobre fluidez:** ante la duda, abstenerse.
- **Aviso visible:** "Información de normativa publicada; no constituye asesoramiento legal."
- **Reproducibilidad:** `temperature=0`, caché versionada por corpus; `uv run normativa eval` en máquina limpia da métricas idénticas.
- **Reindexado:** el índice guarda modelo + hash del corpus + versión del chunking y se reconstruye si cambian.
- **Trazabilidad:** cada respuesta registra modelo, versión del prompt, hash del corpus y chunk_ids.
- **Latencia:** ver sección 4.
- **Uso respetuoso de la fuente:** `Crawl-delay` de 10 s, solo las normas del corpus, User-Agent genérico.
- **Portabilidad:** Mac Intel sin GPU (Python 3.12, torch 2.2.2). Stack completo: [STACK.md](STACK.md).

## 8. Riesgos

| Riesgo | Mitigación |
|---|---|
| Citar una norma derogada como vigente | Metadatos de modificaciones + chequeo obligatorio + casos en el set de evaluación |
| "Texto original" vs. texto actualizado | Preferir texto actualizado si existe; si no, marcarlo |
| Errores 500 / páginas caídas | Reintentos con espera + caché |
| Términos técnicos (RAEM-NR, GLN, BPD) mal recuperados por embeddings | BM25 en la búsqueda híbrida; medirlo en la ablación |
| Cuota de Groq | Caché + tandas + fallback |
| Que parezca asesoramiento legal | Aviso fijo, siempre con cita y link |

## 9. Fases

| Fase | Entregable | Hecho cuando |
|---|---|---|
| 0. Exploración | Sitio de la empresa revisado | ✅ Hecho: no alcanza (sección 11) |
| 1. Corpus | Lista de normas con ids verificados + ingesta + chunking por artículo | Corpus descargado y en chunks |
| 2. Recuperación | Índice + set de evaluación + tabla de ablación | Tabla con números reales |
| 3. Respuesta | Respuesta con cita + verificación + vigencia | Métricas de generación medidas |
| 4. Pitch | README con la tabla "ingenuo vs. este" + GIF real de 60 s + `reports/eval.md` + propuesta para atención a pacientes | Los tres publicados con números reales |
| 5. (Opcional) Datos internos | Procedimientos de atención a pacientes, con autorización | Aprobado |

## 10. Preguntas abiertas

- ¿Qué preguntas reales recibe el área regulatoria o atención a pacientes? (para el set de evaluación)
- ¿Hay texto actualizado (consolidado) disponible para todas las normas del corpus?
- ¿El régimen de acceso de excepción de 2025 reemplazó a la Disp. 4616/2019? Al 2026-12-11 Infoleg no lo registra. (No bloquea la demo.)
- ~~¿Qué artículos de la 10401/2016 modificó exactamente la 4616/2019?~~ Resuelta (2026-12-11): no hubo modificación parcial sino dos derogaciones completas (10401 → 10874 → 4616). `articulos_afectados` queda para modificaciones parciales reales (por ejemplo, Decreto 150/92, art. 3 y 5).
- ¿`multilingual-e5-small` o `bge-m3`? Se decide con la ablación.

## 11. Resultado de la fase 0 (2026-11-27)

- Sitio de la empresa: 10 páginas en el sitemap, ~4.100 palabras (~1.500 son noticias), ~40 chunks.
  Entra completo en un prompt: RAG no aporta nada.
- Otro sitio relacionado no responde y la búsqueda web no devuelve información adicional.
- Fuente alternativa verificada: `argentina.gob.ar/normativa` permite rastreo (`Crawl-delay: 10`);
  normas de 1.000–4.000 palabras; una página devolvió error 500.

## 12. Decisiones del 2026-12-11

Resultado del debate PO × analista funcional ([REQUISITOS-IMPACTO.md](REQUISITOS-IMPACTO.md)), aprobado por Diego:

1. La demo se arma sobre la cadena **10401/2016 → 10874/2017 → 4616/2019** (corregida el 2026-12-11: son dos derogaciones, no una modificación); el régimen 2025 no la bloquea.
2. **Sin demo online en vivo:** GIF + preguntas de ejemplo con respuestas precalculadas reales.
3. Se cura a mano **`articulos_afectados`** para las normas de las trampas de vigencia.
4. La tabla de cobertura del capítulo 8 sale del README y pasa a [FUNDAMENTOS.md](FUNDAMENTOS.md).
