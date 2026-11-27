# PRD — Asistente de normativa sanitaria con citas

| Campo | Valor |
|---|---|
| Estado | Borrador v0.2 (cambio de enfoque) |
| Fecha | 2026-11-27 |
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
- detecta **conflictos entre normas** (habitualmente, una que modifica a otra) y los muestra.

Y un informe de evaluación con métricas reales: es lo que convierte un demo en algo creíble.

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
| Recall@5 (híbrida + rerank) | ≥ 0,85 |
| Citas válidas (`cita in chunk`) | ≥ 95 % |
| Abstención correcta | ≥ 80 % |
| Vigencia correcta (no cita como vigente algo derogado/modificado sin avisar) | 100 % en el set de evaluación |
| Costo | $0 (Groq plan gratis + modelos locales) |

Son objetivos iniciales; se revisan con los primeros números.

## 5. Corpus inicial (~15–25 normas)

Fuente: páginas oficiales `argentina.gob.ar/normativa/nacional/<id>/texto` (+ metadatos de
modificaciones del dataset Base Infoleg en datos.gob.ar). Pendiente verificar ids y textos vigentes.

| Tema | Normas |
|---|---|
| Marco general | Ley 16.463 (medicamentos), Decreto 150/92, Ley 17.565 (farmacia) |
| Enfermedades poco frecuentes | Ley 26.689, Decreto 794/2015, Res. 641/2021 (listado) |
| Acceso de excepción (ex uso compasivo) | Disp. 10401/2016 (RAEM), Disp. 10874/2017 (RAEM-NR), Disp. 4616/2019, régimen 2025 (a confirmar) |
| Distribución | Disp. 7038/2015 (tránsito interjurisdiccional), Disp. 2069/2018 (BPD), Disp. 72/2026 (validez de certificados) |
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
7. **Vigencia:** si la norma citada tiene `modificada_por`/`derogada_por`, la respuesta lo indica.
8. **Evaluación:** set de ~40 preguntas con artículo correcto (armado a mano), tabla de ablación, juez LLM sobre ~30 respuestas.
9. **Operación con cuota:** caché de llamadas al LLM, ejecución reanudable, fallback entre modelos de Groq.

### Fuera (y por qué)

- **Asesoramiento legal:** el sistema muestra lo que dice la norma con cita; no interpreta casos.
- **Interfaz web:** después de tener métricas. Cuando se haga, usa el template **Babylon React 9.0.0** (PrimeReact 9, PrimeFlex 3, React 18, react-router 6) y consume la API FastAPI.
- **Multi-hop / agentic:** se evalúa si aparecen preguntas que encadenan normas y la recuperación simple falla.
- **Normativa provincial:** solo nacional en el MVP.
- **Datos internos de la empresa:** fase 2, con autorización.
- **Fine-tuning de embeddings:** solo si la ablación muestra fallas con términos técnicos.

## 7. Requisitos no funcionales

- **Fidelidad y vigencia sobre fluidez:** ante la duda, abstenerse.
- **Aviso visible:** "Información de normativa publicada; no constituye asesoramiento legal."
- **Reproducibilidad:** `temperature=0`, caché versionada por corpus.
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
| 4. Pitch | README con métricas + demo de 60 s + propuesta para atención a pacientes | Presentado |
| 5. (Opcional) Datos internos | Procedimientos de atención a pacientes, con autorización | Aprobado |

## 10. Preguntas abiertas

- ¿Qué preguntas reales recibe el área regulatoria o atención a pacientes? (para el set de evaluación)
- ¿Hay texto actualizado (consolidado) disponible para todas las normas del corpus?
- ¿El régimen de acceso de excepción de 2025 reemplazó a la Disp. 4616/2019?
- ¿`multilingual-e5-small` o `bge-m3`? Se decide con la ablación.

## 11. Resultado de la fase 0 (2026-11-27)

- Sitio de la empresa: 10 páginas en el sitemap, ~4.100 palabras (~1.500 son noticias), ~40 chunks.
  Entra completo en un prompt: RAG no aporta nada.
- Otro sitio relacionado no responde y la búsqueda web no devuelve información adicional.
- Fuente alternativa verificada: `argentina.gob.ar/normativa` permite rastreo (`Crawl-delay: 10`);
  normas de 1.000–4.000 palabras; una página devolvió error 500.
