# Informe de evaluación

Fecha: 2026-12-14 · corpus de 15 normas (corte 2026-12-13), 367 fragmentos (`articulo-v2`) ·
`data/eval/preguntas.yaml` `0d4436b54ffd` · prompt `respuesta-v2` · reranker con 256 tokens ·
modelo de Groq `openai/gpt-oss-120b`, temperatura 0.

Este informe resume y comenta los tres informes que genera el código. Los números salen de ellos, sin
retoques:

| Informe | Comando | Qué mide |
| --- | --- | --- |
| [eval-recuperacion.md](eval-recuperacion.md) | `uv run normativa evaluar` | si el artículo correcto aparece entre los primeros, con 4 formas de buscar |
| [eval-respuestas.md](eval-respuestas.md) | `uv run normativa evaluar-respuestas` | citas, abstención, vigencia y tiempo de la respuesta final |
| [eval-ingenuo.md](eval-ingenuo.md) | `uv run normativa comparar-ingenuo` | trampas de vigencia: asistente común vs. este |

## El set

47 preguntas armadas por el autor, cada una con el artículo que la responde, verificado leyendo el
texto oficial. No son preguntas reales de usuarios.

| | dev (para ajustar) | test (para medir) |
| --- | --- | --- |
| Preguntas | 11 | 36 |
| Trampas de vigencia | 3 | 13 (7 derogada, 6 modificada) |
| Sin respuesta en el corpus | 2 | 7 |

El umbral de abstención, los candidatos del reranker y el prompt se ajustaron mirando solo dev.
**Excepción:** la verificación de citas se corrigió después de ver 4 citas rechazadas en test (un error
de tipeo de la fuente y citas asignadas al fragmento equivocado). La corrección es general, pero el
número de citas válidas en test queda algo optimista. **Segunda excepción:** las preguntas "¿sigue
vigente X?" pasaron a responderse con la lista de normas (bitácora 12) después de ver fallar t07 en
test. Para que la próxima vez se pueda ajustar sin mirar test se sumó d11, su par en dev.

## 1. Trampas de vigencia: el resultado central

| Split test | Asistente común: falladas | Este: falladas |
| --- | --- | --- |
| Norma derogada | 5 de 7 | 0 de 7 |
| Norma modificada | 6 de 6 | 0 de 6 |

- **Derogadas.** Es el error grave: la norma ya no rige. El asistente común responde con la
  Disp. 10401/2016 o la 10874/2017; por ejemplo, dice que el acceso de excepción cubre 60 días (hoy son
  90 o 180) y que la 10401/2016 "sigue vigente".
- **Modificadas.** Es menos contundente. El asistente común suele dar el contenido correcto, porque
  varias leyes se publican con el texto actualizado; lo que falla es no avisar que el artículo cambió.
  En este asistente el aviso lo pone siempre el código, así que su 0 es por construcción.
- **Citar el artículo que rige hoy** es más exigente: 10 de 13 este, 9 de 13 el común. El común
  acierta más en las modificadas (5 contra 3); este, en las derogadas (7 contra 4).

## 2. Recuperación (split test, 29 preguntas con respuesta)

| Forma de buscar | Recall@5 | MRR@10 | nDCG@5 | Trampas: primer resultado derogado |
| --- | --- | --- | --- | --- |
| Palabras exactas (BM25) | 0,38 | 0,27 | 0,29 | 6 de 13 |
| Significado (e5-small) | 0,69 | 0,54 | 0,55 | 5 de 13 |
| Las dos combinadas | 0,59 | 0,44 | 0,46 | 6 de 13 |
| Combinadas + reranker | **0,72** | **0,67** | **0,67** | 4 de 13 |

Objetivo de Recall@5: 0,85. **No se alcanza.** Combinar sin relectura empeora frente a la búsqueda
por significado sola: BM25 aporta poco en preguntas con otras palabras que la ley. El reranker
recupera la diferencia.

Las 4 trampas donde la búsqueda deja una derogada primero se corrigen en la etapa de respuesta, que
sigue la cadena 10401 → 10874 → 4616 y busca también en la norma vigente.

## 3. Respuestas (split test)

| Qué se mide | Resultado | Objetivo |
| --- | --- | --- |
| Citas del modelo que están literalmente en el artículo | 42 de 44 (95 %) | ≥ 95 % |
| Respuestas con algún número que no está en sus citas | 0 de 27 | se reporta |
| Se abstiene cuando no hay respuesta | 7 de 7 | ≥ 90 % |
| Se abstiene aunque había respuesta | 1 de 29 (3 %) | ≤ 15 % |
| Cita un artículo relevante | 24 de 28 | se reporta |
| Norma derogada presentada como vigente | 0 | 0 |
| Tiempo por pregunta, p50 / p95 | 15,0 s / 27,9 s | p95 ≤ 15 s |

Una cita que no está en el artículo nunca se muestra: el código la descarta y, si no queda ninguna, el
asistente se abstiene. El 95 % mide al modelo, no lo que ve el usuario. Las citas que arma el código
(respuestas de vigencia) no entran: medirían al código.

**Prompt v2 (tarea 13): una cita por cada dato.** Con v1 el modelo a veces sumaba un dato de otro
inciso sin citarlo (d07: "en caso de emergencia…", con una sola cita sobre el paciente). v2 pide una
cita por dato y que no ponga lo que no puede citar. Se ajustó mirando solo dev y se midió test una vez:

| Test | v1 | v2 |
| --- | --- | --- |
| Citas por respuesta | 1,3 (34 en 27) | 1,6 (44 en 27) |
| Citas válidas | 33 de 34 (97 %) | 42 de 44 (95 %) |
| Respuestas con un número fuera de sus citas | 1 de 27 | 0 de 27 |
| Abstenciones, artículo relevante, trampas | sin cambios | sin cambios |

"Número fuera de sus citas" es una medida barata y parcial: no ve datos escritos con palabras, como
el de d07. Medir cada afirmación necesita un juez automático, que todavía no está.

Los tiempos son de la corrida con v2, donde las preguntas de test llamaron de nuevo al modelo.

## Fallos analizados (test)

| Id | Qué pasa | Por qué |
| --- | --- | --- |
| t10, t11 | cita otro artículo de la misma ley | la búsqueda no trae el artículo correcto (la multa de la Ley 17.565; la receta electrónica de estupefacientes) |
| t23 | se abstiene aunque había respuesta | el artículo correcto queda 6.º y el puntaje no pasa el umbral |
| t25, t26, t29 | cita otro artículo | el correcto no está entre los 10 primeros candidatos |

## Tiempo

El reranker es casi todo el tiempo: relee hasta 12 candidatos de hasta 256 tokens en CPU (Mac Intel, sin
GPU). Recortarlo a 256 tokens bajó un 19 % el tiempo por par sin cambiar los aciertos (bitácora 08).
Para preguntas ya hechas, `preguntar` guarda también la búsqueda (vector de la pregunta y puntajes del
releedor): repetirla tarda 3 s en total, de los cuales 2,9 s son cargar torch y faiss (bitácora 11).
Las evaluaciones no usan esa caché, así que los tiempos de esta tabla son los de una pregunta nueva.

## Lo que este informe no tiene todavía

- Intervalos por bootstrap: con 13 trampas y 29 preguntas, cada pregunta mueve varios puntos.
- Ablación del troceo (por artículo vs. tamaño fijo con solapamiento).
- Juez LLM de fidelidad sobre una muestra.
- Curva del umbral de abstención (el umbral 0,03 se eligió a mano en dev).
