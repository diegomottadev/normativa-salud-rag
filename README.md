# normativa-salud-rag

Asistente que responde preguntas sobre la **normativa sanitaria argentina** (ANMAT, acceso de excepción
a medicamentos, enfermedades poco frecuentes, farmacias, psicotrópicos y estupefacientes) con
**cita textual del artículo exacto** y **aviso de vigencia** cuando la norma fue modificada o derogada.

> Un RAG común cita con seguridad un artículo que ya no rige. Este no: o muestra una cita comprobada
> y su vigencia, o se abstiene.

## Resultado central

Las 16 preguntas trampa del set de evaluación tienen una respuesta "obvia" que sale de una norma
derogada o modificada. Se les hicieron a dos asistentes con **el mismo modelo** (Groq, temperatura 0)
y **las mismas 15 normas**:

- **Asistente común:** el pipeline del capítulo 8 de *Hands-On Large Language Models*. Busca los 5
  artículos más parecidos y le pide al modelo que responda citando.
- **Este asistente:** búsqueda híbrida con rerank, sigue la cadena de derogaciones, comprueba cada cita
  en código y pone el aviso de vigencia desde los datos, nunca desde el modelo.

| Preguntas trampa (split test) | Asistente común: falladas | Este: falladas |
| --- | --- | --- |
| La norma "obvia" está **derogada** | **5 de 7** | **0 de 7** |
| La norma "obvia" fue **modificada** | 6 de 6 | 0 de 6 |

Fallar una trampa es citar una norma derogada o modificada sin avisarlo. La regla de corrección es la
misma para los dos y está escrita en [`ingenuo.py`](src/normativa_salud_rag/ingenuo.py). El informe
completo, con todas las respuestas del asistente común, está en
[`reports/eval-ingenuo.md`](reports/eval-ingenuo.md).

**Un ejemplo.** *"¿Para cuántos días de tratamiento se autoriza la importación por acceso de excepción?"*

- **Asistente común:** "como máximo, un tratamiento de **60 días corridos**". El dato sale de la
  Disp. ANMAT 10401/2016, derogada en 2017.
- **Este asistente:**

```text
La importación por acceso de excepción se autoriza para cubrir como máximo 90 días corridos en
tratamientos cortos y cualquier tratamiento oncológico, y 180 días corridos en tratamientos prolongados
(excepto oncológicos).

  «se autorizará la cantidad adecuada para cubrir un periodo máximo de 90 (NOVENTA) días corridos»
  — Disp. ANMAT 4616/2019 > Art. 5
    https://www.argentina.gob.ar/normativa/nacional/norma-323854/texto
  «se autorizará la cantidad adecuada para cubrir un periodo máximo de 180 (CIENTO OCHENTA) días corridos»
  — Disp. ANMAT 4616/2019 > Art. 5
    https://www.argentina.gob.ar/normativa/nacional/norma-323854/texto

Vigencia: Disp. ANMAT 4616/2019 está vigente (verificado el 2026-12-11).

Muestra lo que dice la norma; no es asesoramiento legal.
```

A *"¿Sigue vigente la Disposición ANMAT 10401/2016?"* el asistente común responde **"Sí"**. Este
responde al instante, sin modelo de lenguaje, desde la lista de normas verificada: "No. Fue derogada
por la Disp. 10874/2017, que también fue derogada, por la Disp. 4616/2019, que es la que rige hoy", y
cita los dos artículos que derogan.

## Las demás métricas

Medidas sobre el split test (36 preguntas; ver las dos excepciones en "Límites honestos"). Detalle y criterios en
[`reports/eval.md`](reports/eval.md).

| Qué se mide | Resultado | Objetivo |
| --- | --- | --- |
| Citas del modelo que están literalmente en el artículo | 42 de 44 (95 %) | ≥ 95 % ✅ |
| Respuestas con algún número que no está en sus citas | 0 de 27 | se reporta |
| Se abstiene cuando las normas no responden | 7 de 7 | ≥ 90 % ✅ |
| Se abstiene aunque había respuesta | 1 de 29 (3 %) | ≤ 15 % ✅ |
| Norma derogada presentada como vigente | 0 | 0 ✅ |
| El artículo correcto está entre los 5 primeros | 72 % | 85 % ❌ |
| Tiempo por pregunta (Mac Intel, sin GPU) | 16 s típico, 28 s el peor | 15 s el peor ❌ |

Una pregunta ya hecha (por ejemplo, las del guion de la demo) tarda **3 s** en total, con la misma
respuesta: se guardan la respuesta del modelo, el vector de la pregunta y los puntajes del releedor, y
no se carga ningún modelo. Casi todo ese tiempo es arrancar torch y faiss.

## Cómo funciona

1. **Corpus verificado a mano:** 15 normas nacionales. De cada una, la vigencia y quién la modifica o
   deroga, comprobado en la página oficial ([`data/corpus.yaml`](data/corpus.yaml)).
2. **Un fragmento por artículo** (367 en total), con la ruta `Norma > Capítulo > Artículo`.
   Contempla artículos "bis", anexos, listas de sustancias y erratas de numeración de la fuente.
3. **Búsqueda híbrida:** BM25 (palabras exactas, como "21 bis") + embeddings `multilingual-e5-small`
   en FAISS (significado), y un reranker `bge-reranker-v2-m3` que relee los candidatos. Todo local.
4. **Cadena de derogaciones:** si aparece una norma derogada, se busca también en la que la reemplazó
   (10401/2016 → 10874/2017 → 4616/2019).
5. **Respuesta con cita:** el modelo (Groq) devuelve la respuesta y la frase exacta que la respalda. El
   código comprueba que la frase esté en el artículo. Sin cita comprobada, no hay respuesta.
6. **Vigencia y abstención por código:** el aviso sale de los datos del corpus; si el mejor artículo
   no alcanza el umbral, el asistente dice que no encontró la respuesta.

> Muestra lo que dice la normativa publicada, con cita. **No es asesoramiento legal.**

## Probarlo

Requiere Python 3.12 y [uv](https://docs.astral.sh/uv/). Las respuestas usan una clave gratuita de
[Groq](https://console.groq.com/keys).

```bash
uv sync
cp .env.example .env          # y completar GROQ_API_KEY
uv run normativa ingestar     # descarga las 15 normas (respeta Crawl-delay: 10 s)
uv run normativa trocear      # un fragmento por artículo
uv run normativa preguntar "¿Quién puede pedir un medicamento por acceso de excepción?"

uv run normativa buscar "pregunta"   # solo la búsqueda, sin modelo de lenguaje
uv run normativa evaluar             # recuperación: reports/eval-recuperacion.md
uv run normativa evaluar-respuestas  # respuestas:   reports/eval-respuestas.md
uv run normativa comparar-ingenuo    # trampas:      reports/eval-ingenuo.md
uv run pytest                        # pruebas rápidas, con modelos falsos
```

Cada llamada al modelo queda en caché (`data/cache/llm/`): repetir una evaluación no gasta cuota.
`preguntar` y `buscar` guardan además la búsqueda (`data/cache/`); las evaluaciones no, para medir
el tiempo real.

## Qué falta

- **Video de la demo** (60 s) sobre respuestas reales.
- Medir con un juez automático si cada afirmación (no solo cada número) está en sus citas.
- Bajar el tiempo de una pregunta nueva a 15 s.
- Ablación del troceo (por artículo vs. tamaño fijo), intervalos por bootstrap y juez LLM.
- Interfaz web (`web/`, template Babylon React): existe, pero todavía usa datos simulados.

## Límites honestos

- **El set de evaluación lo armó el autor** (47 preguntas, 16 trampas, 9 sin respuesta), sin preguntas
  reales de usuarios. Las 36 de test no se usaron para ajustar nada, con dos excepciones
  documentadas que las hacen algo optimistas: un arreglo en la verificación de citas y la respuesta
  directa a "¿sigue vigente X?", que salió de una pregunta de test (t07).
- Los anexos que la fuente publica solo en PDF (por ejemplo, el listado de enfermedades poco
  frecuentes) no están indexados.
- Solo normativa nacional, con fecha de corte 2026-12-13.

## Documentación

- [docs/PRD.md](docs/PRD.md): requisitos del producto. Caso de negocio: una distribuidora de
  medicamentos (gerenciamiento farmacéutico, drogas huérfanas).
- [docs/FUNDAMENTOS.md](docs/FUNDAMENTOS.md): el capítulo 8 de *Hands-On Large Language Models*
  (Alammar y Grootendorst) aplicado a textos legales, y lo que el capítulo no modela: **el tiempo**.
- [docs/STACK.md](docs/STACK.md): versiones y lo descartado.
- [docs/fundamentals/log/](docs/fundamentals/log/README.md): bitácora de cada tarea, qué se hizo, por
  qué y qué se aprende (en inglés).

## Estructura

```text
src/normativa_salud_rag/
  modelos.py          # norma, vigencia y fragmento
  corpus.py           # lectura de data/corpus.yaml (normas y vigencia)
  ingest.py           # descarga con Crawl-delay, reintentos y caché
  chunking.py         # un fragmento por artículo
  indice.py           # BM25 + FAISS + rerank
  respuesta.py        # contexto, cita comprobada, vigencia y abstención
  ingenuo.py          # asistente común (cap. 8) y regla de corrección de trampas
  llm.py              # Groq con caché en disco y cambio de modelo si se agota la cuota
  evaluacion.py       # métricas de recuperación
  eval_respuestas.py  # métricas de respuestas
  cli.py              # comando `normativa`
data/corpus.yaml      # las 15 normas, verificadas a mano
data/eval/preguntas.yaml  # set de evaluación (dev / test)
reports/              # informes generados
web/                  # interfaz (todavía con datos simulados)
```

## Historia

La v0.1 era una auditoría de la documentación pública de una empresa del sector. El sitio tiene 10
páginas (~4.100 palabras): entra entero en un prompt y RAG no aportaba nada. Ver PRD, sección 11.
