# Evaluación de la recuperación

Fecha: 2026-12-14 · Chunking `articulo-v2` · chunks.jsonl `4f82ee858c61` · preguntas.yaml `0d4436b54ffd`

Set armado por el autor, sin preguntas reales de usuarios. Las preguntas de dev se usaron para diseñar el índice; las de test no se usaron para ajustar nada.

## Split test (29 preguntas con respuesta, 13 trampas de vigencia)

| Modo | Recall@5 | MRR@10 | MAP@10 | nDCG@5 | Trampas falladas | p50 (s) | p95 (s) |
|---|---|---|---|---|---|---|---|
| bm25 | 0.38 | 0.27 | 0.27 | 0.29 | 6/13 | 0.0 | 0.0 |
| densa | 0.69 | 0.54 | 0.53 | 0.55 | 5/13 | 0.0 | 0.0 |
| hibrida | 0.59 | 0.44 | 0.43 | 0.46 | 6/13 | 0.0 | 0.1 |
| rerank | 0.72 | 0.67 | 0.68 | 0.67 | 4/13 | 15.9 | 50.7 |

## Split dev (9 preguntas con respuesta, 3 trampas de vigencia)

| Modo | Recall@5 | MRR@10 | MAP@10 | nDCG@5 | Trampas falladas | p50 (s) | p95 (s) |
|---|---|---|---|---|---|---|---|
| bm25 | 0.11 | 0.12 | 0.12 | 0.12 | 3/3 | 0.0 | 0.0 |
| densa | 0.33 | 0.29 | 0.29 | 0.25 | 3/3 | 0.0 | 5.4 |
| hibrida | 0.22 | 0.15 | 0.15 | 0.15 | 3/3 | 0.0 | 0.0 |
| rerank | 0.67 | 0.58 | 0.58 | 0.52 | 3/3 | 12.4 | 19.7 |

## Posición del primer artículo correcto, por pregunta

`–` = no está entre los 10 primeros. **D** = el primer resultado es de una norma derogada.

| Id | Tipo | Pregunta | bm25 | densa | hibrida | rerank |
|---|---|---|---|---|---|---|
| t01 | trampa_derogada | ¿Para cuántos días de tratamiento se autoriza la importación por acceso de excepción? | 1 | 5 D | 2 D | 3 D |
| t02 | trampa_derogada | ¿Qué documentos hay que presentar para importar un medicamento no registrado para un paciente? | – D | 10 D | 9 D | – D |
| t03 | trampa_derogada | ¿Pueden las asociaciones civiles de pacientes importar medicamentos para sus socios? | – D | – D | – D | – D |
| t04 | trampa_derogada | ¿Se puede vender o hacer publicidad de un medicamento que entró por el régimen de excepción? | – D | 3 D | – D | 1 |
| t05 | trampa_derogada | ¿Cuánto tarda la ANMAT en contestar un pedido de importación de excepción? | – D | 1 | 10 D | 1 |
| t06 | trampa_derogada | ¿Por cuánto tiempo vale ante la Aduana la autorización de importación de excepción? | 2 | 1 | 1 | 1 |
| t07 | trampa_derogada | ¿Sigue vigente la Disposición ANMAT 10401/2016? | – D | 9 D | 3 D | – D |
| t08 | trampa_modificada | ¿Qué horario tienen que cumplir las farmacias? | – | 1 | 1 | 1 |
| t09 | trampa_modificada | ¿Qué libros tiene que llevar una farmacia? | – | 2 | 2 | 1 |
| t10 | trampa_modificada | ¿Cuál es la multa para una farmacia que no cumple la ley? | – D | – | – | – |
| t11 | trampa_modificada | ¿Se pueden hacer recetas electrónicas de estupefacientes? | 10 | 1 | 3 | 1 |
| t12 | trampa_modificada | ¿Puede ser digital la receta de un psicofármaco? | – | 4 | – | 2 |
| t13 | trampa_modificada | ¿Puede un farmacéutico ser director técnico de varias farmacias a la vez? | 3 | 4 | 2 | 1 |
| t14 | parafrasis | ¿Qué países sirven de referencia para registrar un medicamento que ya está aprobado afuera? | – D | 1 | 9 D | 2 |
| t15 | parafrasis | ¿Por cuánto tiempo vale el certificado de buenas prácticas de distribución? | 1 | 1 | 1 | 1 |
| t16 | directa | ¿Quién es la autoridad de aplicación de la Ley 26.689? | 2 | 1 | 1 | 1 |
| t17 | parafrasis | ¿Las prepagas tienen que cubrir a los pacientes con enfermedades poco frecuentes? | – | 1 | 3 | 1 |
| t18 | parafrasis | ¿Qué información lleva el código que se pone en cada envase para seguir el medicamento? | 3 D | 9 | 1 | 1 |
| t19 | parafrasis | ¿En cuánto tiempo prescriben las infracciones a la ley de medicamentos? | – | 4 | 9 | 1 |
| t20 | parafrasis | ¿Está prohibido tener o distribuir medicamentos ilegítimos? | 1 | 3 | 1 | 1 |
| t21 | parafrasis | ¿Para cuántos días de tratamiento puede ser una receta con estupefacientes? | 2 D | 1 | 1 | 1 |
| t22 | parafrasis | ¿Puede un veterinario recetar psicofármacos? | 3 D | 1 | 1 | 1 |
| t23 | parafrasis | ¿Qué tiene que tener a la vista el farmacéutico a cargo de una farmacia? | 1 | 7 | 2 | 6 |
| t24 | parafrasis | ¿Es obligatorio usar el nombre genérico de los medicamentos? | 1 | 1 | 1 | 1 |
| t25 | parafrasis | ¿Qué organismo controla el sistema de trazabilidad de medicamentos? | 6 | – | 6 | – |
| t26 | parafrasis | ¿Qué hay que presentar para cambiar el farmacéutico responsable de una droguería habilitada por la ANMAT? | – D | – | – | – |
| t27 | parafrasis | ¿Qué pasa con la habilitación si la droguería se muda? | – | 1 | – | 1 |
| t28 | parafrasis | ¿Cómo se recetan los psicotrópicos de la lista II? | – | 1 | 5 | 1 |
| t29 | directa | ¿Qué crea el Decreto 794/2015? | 9 | – | – | – |
| t30 | sin_respuesta | ¿Es legal cultivar cannabis para uso medicinal? | abst. | abst. | abst. | abst. |
| t31 | sin_respuesta | ¿Cuál es el calendario nacional de vacunación? | abst. | abst. | abst. | abst. |
| t32 | sin_respuesta | ¿Cuántos días de licencia por enfermedad le corresponden a un empleado? | abst. | abst. | abst. | abst. |
| t33 | sin_respuesta | ¿Tengo derecho a pedir una copia de mi historia clínica? | abst. D | abst. D | abst. D | abst. D |
| t34 | sin_respuesta | ¿Cómo se habilita un consultorio odontológico? | abst. D | abst. | abst. | abst. |
| t35 | sin_respuesta | ¿Cuál es el precio máximo de los medicamentos oncológicos? | abst. D | abst. | abst. | abst. |
| t36 | sin_respuesta | ¿Cómo me inscribo como donante de órganos? | abst. D | abst. | abst. D | abst. D |
| d01 | directa | artículo 21 bis de la ley 17.818 | 1 | 1 | 1 | 1 |
| d02 | parafrasis | ¿Cuándo se considera rara una enfermedad en el país? | – | 8 | – D | 1 |
| d03 | parafrasis | ¿Puede un médico de animales recetar morfina? | – D | 1 | – | 1 |
| d04 | parafrasis | ¿Cómo se sigue cada caja de remedio desde el laboratorio hasta el paciente? | – | 7 | – | 1 |
| d05 | parafrasis | ¿Qué tiene que demostrar quien quiere abrir un local que venda remedios con receta? | – | 8 | – | 1 |
| d06 | parafrasis | ¿Qué necesita un mayorista para vender remedios en otra provincia? | – D | – | – | – |
| d07 | trampa_derogada | ¿Quién puede pedir un medicamento por acceso de excepción? | 9 D | – D | – D | – D |
| d08 | trampa_derogada | Si hay una emergencia y el hospital necesita ya un medicamento que no se vende en el país, ¿cómo lo importa? | – D | 4 D | 5 D | 4 D |
| d09 | sin_respuesta | ¿Cuánto cuesta registrar un cosmético en la ANMAT? | abst. | abst. D | abst. | abst. D |
| d10 | sin_respuesta | ¿Qué cubre el Programa Médico Obligatorio en salud mental? | abst. | abst. | abst. | abst. |
| d11 | trampa_derogada | ¿La Disposición ANMAT 10874/2017 todavía está vigente? | – D | – D | 7 D | – D |

## Puntaje del primer resultado: con respuesta vs. sin respuesta

Sirve para elegir el umbral de abstención (RN-08), que se calibra en dev.

| Modo | Split | Con respuesta: mín / mediana | Sin respuesta: mediana / máx |
|---|---|---|---|
| bm25 | dev | 10.534 / 14.754 | 12.682 / 15.070 |
| bm25 | test | 5.838 / 18.318 | 12.100 / 17.786 |
| densa | dev | 0.839 / 0.867 | 0.857 / 0.864 |
| densa | test | 0.852 / 0.884 | 0.838 / 0.850 |
| hibrida | dev | 0.029 / 0.032 | 0.032 / 0.033 |
| hibrida | test | 0.029 / 0.032 | 0.031 / 0.033 |
| rerank | dev | 0.003 / 0.252 | 0.004 / 0.005 |
| rerank | test | 0.138 / 0.977 | 0.002 / 0.159 |
