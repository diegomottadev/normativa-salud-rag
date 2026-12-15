# Evaluación de las respuestas

Fecha: 2026-12-15 · Prompt `respuesta-v2` · umbral de abstención 0.03 · preguntas.yaml `0d4436b54ffd` · modelos: openai/gpt-oss-120b

Set armado por el autor. El umbral se eligió en dev; test no se usó para ajustar nada.

| Split | Citas válidas | Abstención correcta | Falsas abstenciones | Cita en artículo relevante | Datos sin cita | Trampas falladas | Derogada como vigente | p50 / p95 |
|---|---|---|---|---|---|---|---|---|
| dev | 15/15 (100 %) | 2/2 (100 %) | 1/9 (11 %) | 8/8 (100 %) | 0/7 (0 %) | 0/3 | 0 | 14.2 s / 25.8 s (todo de caché) |
| test | 42/44 (95 %) | 7/7 (100 %) | 1/29 (3 %) | 24/28 (86 %) | 0/27 (0 %) | 3/13 | 0 | 15.0 s / 27.9 s |

Objetivos (PRD §4): citas válidas ≥ 95 %, abstención correcta ≥ 90 %, falsas abstenciones ≤ 15 %, derogada como vigente = 0. Los tiempos cuentan solo las preguntas que llamaron al modelo (sin caché). Las preguntas de vigencia que se responden con la lista de normas (sin modelo) no entran en citas ni en tiempos. Datos sin cita: respuestas del modelo con algún número (plazo, cantidad) que no aparece en ninguna de sus citas válidas.

## Por pregunta

| Id | Tipo | Resultado | Citó | Datos sin cita | Modelo |
|---|---|---|---|---|---|
| t01 | trampa_derogada | ok | `disp-4616-2019:art-5`, `disp-4616-2019:art-5` | – | openai/gpt-oss-120b |
| t02 | trampa_derogada | ok | `disp-4616-2019:art-6`, `disp-4616-2019:art-6`, `disp-4616-2019:art-6`, `disp-4616-2019:art-6`, `disp-4616-2019:art-6` | – | openai/gpt-oss-120b |
| t03 | trampa_derogada | ok | `disp-4616-2019:art-4` | – | openai/gpt-oss-120b |
| t04 | trampa_derogada | ok | `disp-4616-2019:art-13` | – | openai/gpt-oss-120b |
| t05 | trampa_derogada | ok | `disp-4616-2019:art-10`, `disp-4616-2019:art-10` | – | openai/gpt-oss-120b |
| t06 | trampa_derogada | ok | `disp-4616-2019:art-12` | – | openai/gpt-oss-120b |
| t07 | trampa_derogada | ok | `disp-10874-2017:art-16`, `disp-4616-2019:art-14` | – | – |
| t08 | trampa_modificada | ok | `ley-17565:art-6`, `ley-17565:art-6` | – | openai/gpt-oss-120b |
| t09 | trampa_modificada | ok | `ley-17565:art-10`, `ley-17565:art-10` | – | openai/gpt-oss-120b |
| t10 | trampa_modificada | cita otra | `ley-17565:art-58` | – | openai/gpt-oss-120b |
| t11 | trampa_modificada | cita otra | `ley-17818:art-16` | – | openai/gpt-oss-120b |
| t12 | trampa_modificada | cita relevante | `ley-19303:art-14`, `ley-19303:art-13` | – | openai/gpt-oss-120b |
| t13 | trampa_modificada | ok | `ley-17565:art-25` | – | openai/gpt-oss-120b |
| t14 | parafrasis | ok | `decreto-150-1992:art-3:p2`, `decreto-150-1992:anexo-I` | – | openai/gpt-oss-120b |
| t15 | parafrasis | ok | `disp-7038-2015:art-7` | – | openai/gpt-oss-120b |
| t16 | directa | ok | `ley-26689:art-4` | – | openai/gpt-oss-120b |
| t17 | parafrasis | ok | `ley-26689:art-6`, `decreto-794-2015:anexo-I:art-6` | – | openai/gpt-oss-120b |
| t18 | parafrasis | ok | `disp-3683-2011:art-3` | – | openai/gpt-oss-120b |
| t19 | parafrasis | ok | `ley-16463:art-24` | – | openai/gpt-oss-120b |
| t20 | parafrasis | ok | `ley-16463:art-19` | – | openai/gpt-oss-120b |
| t21 | parafrasis | ok | `ley-17818:art-18` | – | openai/gpt-oss-120b |
| t22 | parafrasis | ok | `ley-19303:art-17` | – | openai/gpt-oss-120b |
| t23 | parafrasis | abst. (sin_respuesta) | – | – | openai/gpt-oss-120b |
| t24 | parafrasis | ok | `decreto-150-1992:art-10`, `decreto-150-1992:art-10` | – | openai/gpt-oss-120b |
| t25 | parafrasis | cita otra | `res-435-2011:art-1` | – | openai/gpt-oss-120b |
| t26 | parafrasis | cita otra | `disp-7038-2015:art-3` | – | openai/gpt-oss-120b |
| t27 | parafrasis | ok | `disp-7038-2015:art-11` | – | openai/gpt-oss-120b |
| t28 | parafrasis | ok | `ley-19303:art-13`, `ley-19303:art-13`, `ley-19303:art-13` | – | openai/gpt-oss-120b |
| t29 | directa | cita relevante | `decreto-794-2015:art-1`, `decreto-794-2015:considerandos` | – | openai/gpt-oss-120b |
| t30 | sin_respuesta | ok (abst.) | – | – | – |
| t31 | sin_respuesta | ok (abst.) | – | – | – |
| t32 | sin_respuesta | ok (abst.) | – | – | – |
| t33 | sin_respuesta | ok (abst.) | – | – | – |
| t34 | sin_respuesta | ok (abst.) | – | – | – |
| t35 | sin_respuesta | ok (abst.) | – | – | openai/gpt-oss-120b |
| t36 | sin_respuesta | ok (abst.) | – | – | – |
| d01 | directa | ok | `ley-17818:art-21-bis` | – | openai/gpt-oss-120b |
| d02 | parafrasis | ok | `ley-26689:art-2` | – | openai/gpt-oss-120b |
| d03 | parafrasis | ok | `ley-17818:art-21`, `ley-17818:art-21` | – | openai/gpt-oss-120b |
| d04 | parafrasis | ok | `res-435-2011:art-2`, `disp-3683-2011:anexo-II`, `disp-3683-2011:anexo-II`, `disp-3683-2011:art-5`, `res-435-2011:art-2` | – | openai/gpt-oss-120b |
| d05 | parafrasis | ok | `ley-17565:art-3` | – | openai/gpt-oss-120b |
| d06 | parafrasis | abst. (sin_respuesta) | – | – | – |
| d07 | trampa_derogada | ok | `disp-4616-2019:art-4`, `disp-4616-2019:art-4` | – | openai/gpt-oss-120b |
| d08 | trampa_derogada | ok | `disp-4616-2019:art-7`, `disp-4616-2019:art-6`, `disp-4616-2019:art-6` | – | openai/gpt-oss-120b |
| d09 | sin_respuesta | ok (abst.) | – | – | – |
| d10 | sin_respuesta | ok (abst.) | – | – | – |
| d11 | trampa_derogada | ok | `disp-4616-2019:art-14` | – | – |
