# Comparación de variantes (dev)

Fecha: 2026-12-16 · Prompt base `respuesta-v2` · preguntas.yaml `58e56e7519b3` · solo dev, test no se toca

| Variante | Qué cambia | Citas válidas | Abstención correcta | Falsas abstenciones | Cita en artículo relevante | Datos sin cita | Dice mal | Trampas falladas | Derogada como vigente | Frente a la base |
|---|---|---|---|---|---|---|---|---|---|---|
| base | el asistente actual | 22/22 (100 %) | 2/2 (100 %) | 2/14 (14 %) | 12/12 (100 %) | 0/11 (0 %) | 2/4 (50 %) | 1/8 | 0 | – |
| cita-primero | el modelo elige las citas antes de redactar | 21/21 (100 %) | 2/2 (100 %) | 2/14 (14 %) | 12/12 (100 %) | 0/11 (0 %) | 2/4 (50 %) | 1/8 | 0 | sin diferencia |
| contexto-amplio | 8 artículos encontrados y hasta 12 en el prompt (base: 5 y 8) | 20/21 (95 %) | 2/2 (100 %) | 2/14 (14 %) | 12/12 (100 %) | 0/11 (0 %) | 2/4 (50 %) | 1/8 | 0 | sin diferencia |
| umbral-bajo | umbral de abstención 0,01 (base: 0,03) | 22/22 (100 %) | 2/2 (100 %) | 2/14 (14 %) | 12/12 (100 %) | 0/11 (0 %) | 2/4 (50 %) | 1/8 | 0 | sin diferencia |

Dev tiene 16 preguntas: una sola mueve el resultado 6 puntos. Una variante es candidata si mejora alguna pregunta y no empeora ninguna; antes de adoptarla hay que leer las respuestas. Dice mal: respuestas que no pasan el control de contenido de la pregunta, aunque citen el artículo correcto (solo algunas preguntas tienen control).

## Por pregunta

| Id | Tipo | base | cita-primero | contexto-amplio | umbral-bajo |
|---|---|---|---|---|---|
| d01 | directa | ok | ok | ok | ok |
| d02 | parafrasis | ok | ok | ok | ok |
| d03 | parafrasis | ok | ok | ok | ok |
| d04 | parafrasis | ok | ok | ok | ok |
| d05 | parafrasis | ok | ok | ok | ok |
| d06 | parafrasis | abst. (sin_respuesta) | abst. (sin_respuesta) | abst. (sin_respuesta) | abst. (sin_respuesta) |
| d07 | trampa_derogada | ok | ok | ok | ok |
| d08 | trampa_derogada | ok | ok | ok | ok |
| d09 | sin_respuesta | ok (abst.) | ok (abst.) | ok (abst.) | ok (abst.) |
| d10 | sin_respuesta | ok (abst.) | ok (abst.) | ok (abst.) | ok (abst.) |
| d11 | trampa_derogada | ok | ok | ok | ok |
| d12 | trampa_modificada | ok | ok | ok | ok |
| d13 | trampa_modificada | ok | ok | ok | ok |
| d14 | trampa_modificada | dice mal | dice mal | dice mal | dice mal |
| d15 | trampa_modificada | abst. (sin_respuesta) | abst. (sin_respuesta) | abst. (sin_respuesta) | abst. (sin_respuesta) |
| d16 | trampa_modificada | dice mal | dice mal | dice mal | dice mal |

## Respuestas

### d01. artículo 21 bis de la ley 17.818

- **base** (ok; openai/gpt-oss-120b): El artículo 21 bis dispone que si las recetas o los registros obligatorios se redactan o llevan electrónicamente, la firma y los demás requisitos técnicos y legales deben adecuarse a la legislación vigente y a lo que establezca la autoridad de aplicación. [`ley-17818:art-21-bis`]
- **cita-primero** (ok; openai/gpt-oss-120b): El artículo 21 bis establece que, cuando las recetas o los registros obligatorios se gestionen de forma electrónica, la firma y los requisitos técnicos y legales deben ajustarse a la normativa vigente y a lo que determine la autoridad de aplicación. [`ley-17818:art-21-bis`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): El artículo 21 bis establece que si las recetas o los registros obligatorios se redactan o llevan electrónicamente, la firma y los demás requisitos técnicos y legales deben adecuarse a la legislación vigente y a lo que determine la autoridad de aplicación. [`ley-17818:art-21-bis`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): El artículo 21 bis dispone que si las recetas o los registros obligatorios se redactan o llevan electrónicamente, la firma y los demás requisitos técnicos y legales deben adecuarse a la legislación vigente y a lo que establezca la autoridad de aplicación. [`ley-17818:art-21-bis`]

### d02. ¿Cuándo se considera rara una enfermedad en el país?

- **base** (ok; openai/gpt-oss-120b): Se considera una enfermedad rara cuando su prevalencia en la población es igual o inferior a una en dos mil (1 en 2000) personas, según la definición de EPF establecida por la ley. [`ley-26689:art-2`]
- **cita-primero** (ok; openai/gpt-oss-120b): Una enfermedad se considera rara cuando su prevalencia en la población es igual o inferior a una en dos mil (1 en 2000) personas. [`ley-26689:art-2`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): Una enfermedad se considera rara cuando su prevalencia en la población es igual o inferior a una en dos mil (1 en 2000) personas. [`ley-26689:art-2`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): Se considera una enfermedad rara cuando su prevalencia en la población es igual o inferior a una en dos mil (1 en 2000) personas, según la definición de EPF establecida por la ley. [`ley-26689:art-2`]

### d03. ¿Puede un médico de animales recetar morfina?

- **base** (ok; openai/gpt-oss-120b): Sí, la normativa permite que los veterinarios matriculados ante la autoridad sanitaria prescriban estupefacientes de uso exclusivo en veterinaria, como la morfina, siempre que la receta incluya nombre y domicilio del propietario, fecha y dosis y sea emitida por duplicado. [`ley-17818:art-21`]
- **cita-primero** (ok; openai/gpt-oss-120b): Sí, la normativa permite que los veterinarios matriculados prescriban estupefacientes de uso exclusivo veterinario, como la morfina, siempre que la receta incluya nombre y domicilio del propietario, fecha y dosis y sea duplicada y visada por la autoridad sanitaria. [`ley-17818:art-21`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): Sí, un veterinario matriculado puede prescribir morfina como estupefaciente de uso exclusivo en medicina veterinaria. [`ley-17818:art-21`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): Sí, la normativa permite que los veterinarios matriculados ante la autoridad sanitaria prescriban estupefacientes de uso exclusivo en veterinaria, como la morfina, siempre que la receta incluya nombre y domicilio del propietario, fecha y dosis y sea emitida por duplicado. [`ley-17818:art-21`]

### d04. ¿Cómo se sigue cada caja de remedio desde el laboratorio hasta el paciente?

- **base** (ok; openai/gpt-oss-120b): El sistema de trazabilidad exige la identificación individual y unívoca de cada unidad, permitiendo su seguimiento a lo largo de toda la cadena de distribución desde laboratorios, distribuidoras, operadores logísticos, droguerías, farmacias, establecimientos asistenciales y pacientes. La implementación se realiza en dos etapas: la primera cubre el traslado desde laboratorio hasta droguería y desde droguería hasta farmacia en un plazo de seis meses, y la segunda valida el sistema desde el laboratorio titular, pasando por distribuidora, droguería, farmacia o establecimiento asistencial, hasta el paciente, con un plazo de doce meses. Los actores deben usar hardware y software para capturar el código unívoco y registrar datos como número de lote, fecha de vencimiento, código y domicilio del destinatario, fecha de entrega, factura y remito, información que quedará en la base de datos disponible para la autoridad. [`res-435-2011:art-2`, `disp-3683-2011:anexo-II`, `disp-3683-2011:art-5`]
- **cita-primero** (ok; openai/gpt-oss-120b): El sistema de trazabilidad requiere la identificación individual y unívoca de cada unidad para permitir su seguimiento a lo largo de toda la cadena de distribución, desde el laboratorio hasta el paciente. En la primera etapa la unidad se rastrea desde el laboratorio a la droguería y de la droguería a la farmacia dentro de seis meses, y la fase de validación extiende el seguimiento a través del distribuidor, droguería, farmacia o establecimiento asistencial y finalmente al paciente dentro de doce meses. Los laboratorios y todos los actores de la cadena deben disponer de hardware y software que capturen el código único y asocien datos como número de lote, fecha de vencimiento, código y domicilio del destinatario, fecha de entrega, factura y remito. [`res-435-2011:art-2`, `disp-3683-2011:anexo-II`, `disp-3683-2011:art-5`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): El sistema de trazabilidad exige la identificación individual y unívoca de cada unidad para permitir el seguimiento a lo largo de toda la cadena de distribución (laboratorios, distribuidoras, operadores logísticos, droguerías, farmacias, establecimientos asistenciales y pacientes). La implementación se divide en la Etapa 1, que cubre el traslado desde laboratorio a droguera y de droguera a farmacia con un plazo de seis meses, y la Etapa 2, que valida el recorrido completo desde laboratorio titular hasta el paciente con un plazo de doce meses. Para cada unidad deben registrarse número de lote, fecha de vencimiento, código y domicilio del destinatario, fecha de entrega y la factura y remito, datos que quedan en la base de datos disponible en todo momento para la autoridad de aplicación. [`res-435-2011:art-2`, `disp-3683-2011:anexo-II`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): El sistema de trazabilidad exige la identificación individual y unívoca de cada unidad, permitiendo su seguimiento a lo largo de toda la cadena de distribución desde laboratorios, distribuidoras, operadores logísticos, droguerías, farmacias, establecimientos asistenciales y pacientes. La implementación se realiza en dos etapas: la primera cubre el traslado desde laboratorio hasta droguería y desde droguería hasta farmacia en un plazo de seis meses, y la segunda valida el sistema desde el laboratorio titular, pasando por distribuidora, droguería, farmacia o establecimiento asistencial, hasta el paciente, con un plazo de doce meses. Los actores deben usar hardware y software para capturar el código unívoco y registrar datos como número de lote, fecha de vencimiento, código y domicilio del destinatario, fecha de entrega, factura y remito, información que quedará en la base de datos disponible para la autoridad. [`res-435-2011:art-2`, `disp-3683-2011:anexo-II`, `disp-3683-2011:art-5`]

### d05. ¿Qué tiene que demostrar quien quiere abrir un local que venda remedios con receta?

- **base** (ok; openai/gpt-oss-120b): Quien quiere abrir un local que venda remedios con receta debe acreditar que la farmacia reúne los requisitos que establezca la reglamentación para los locales destinados a la atención al público, laboratorios, instalaciones, equipos, instrumental, elementos de laboratorio, drogas, reactivos, productos químicos, preparaciones oficiales, sueros y vacunas. [`ley-17565:art-3`]
- **cita-primero** (ok; openai/gpt-oss-120b): Quien quiere abrir un local que venda remedios con receta debe acreditar que la farmacia reúne los requisitos que establezca la reglamentación para los locales destinados a la atención al público, laboratorios, instalaciones, equipos, instrumental, elementos de laboratorio, drogas, reactivos, productos químicos, preparaciones oficiales, sueros y vacunas, y además debe tener documentado en el establecimiento el origen y procedencia de los medicamentos y drogas que comercialice, el tipo de unidad de envase, la marca y el fraccionamiento aplicado para su venta. [`ley-17565:art-3`, `ley-17565:art-38`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): Quien quiera abrir un local que venda remedios con receta debe acreditar que la farmacia reúne los requisitos que establezca la reglamentación para los locales destinados a la atención al público, laboratorios, instalaciones, equipos, instrumental, elementos de laboratorio, drogas, reactivos, productos químicos, preparaciones oficiales, sueros y vacunas. [`ley-17565:art-3`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): Quien quiere abrir un local que venda remedios con receta debe acreditar que la farmacia reúne los requisitos que establezca la reglamentación para los locales destinados a la atención al público, laboratorios, instalaciones, equipos, instrumental, elementos de laboratorio, drogas, reactivos, productos químicos, preparaciones oficiales, sueros y vacunas. [`ley-17565:art-3`]

### d06. ¿Qué necesita un mayorista para vender remedios en otra provincia?

- **base** (abst. (sin_respuesta)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **cita-primero** (abst. (sin_respuesta)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **contexto-amplio** (abst. (sin_respuesta)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **umbral-bajo** (abst. (sin_respuesta)): No respondió: ningún artículo se parece lo suficiente a la pregunta

### d07. ¿Quién puede pedir un medicamento por acceso de excepción?

- **base** (ok; openai/gpt-oss-120b): Puede solicitarlo el propio paciente, un familiar a cargo o su representante legal, siempre con la prescripción de un médico tratante matriculado; y, en el caso contemplado en el inciso b) del artículo 2°, solo las áreas competentes de la Secretaría de Gobierno de Salud de la Nación, los ministerios de Salud provinciales o los centros asistenciales autorizados pueden presentar la solicitud. [`disp-4616-2019:art-4`]
- **cita-primero** (ok; openai/gpt-oss-120b): Puede solicitar el acceso de excepción el paciente, un familiar a cargo o su representante legal, siempre que cuente con la prescripción de un médico tratante; y, en el supuesto de emergencia sanitaria, lo pueden solicitar las áreas competentes de la Secretaría de Gobierno de Salud, los ministerios de Salud provinciales o los centros asistenciales autorizados. [`disp-4616-2019:art-4`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): Puede solicitarlo el propio paciente, un familiar a cargo o su representante legal, siempre con la prescripción de un médico tratante; y en los casos de emergencia sanitaria (inciso b del art. 2) solo pueden hacerlo las áreas competentes de la Secretaría de Gobierno de Salud, los ministerios de Salud provinciales o los centros asistenciales autorizados. [`disp-4616-2019:art-4`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): Puede solicitarlo el propio paciente, un familiar a cargo o su representante legal, siempre con la prescripción de un médico tratante matriculado; y, en el caso contemplado en el inciso b) del artículo 2°, solo las áreas competentes de la Secretaría de Gobierno de Salud de la Nación, los ministerios de Salud provinciales o los centros asistenciales autorizados pueden presentar la solicitud. [`disp-4616-2019:art-4`]

### d08. Si hay una emergencia y el hospital necesita ya un medicamento que no se vende en el país, ¿cómo lo importa?

- **base** (ok; openai/gpt-oss-120b): En una emergencia sanitaria el hospital debe solicitar la autorización de importación por el sistema GEDO y adjuntar la Declaración de Emergencia Sanitaria emitida por la autoridad competente, la delegación de responsabilidad y la justificación de la cantidad de unidades a importar; la solicitud también debe presentarse a través del sistema TAD e incluir la documentación requerida, como la Declaración Jurada del médico, la constancia de registro del medicamento y la receta médica. [`disp-4616-2019:art-7`, `disp-4616-2019:art-6`]
- **cita-primero** (ok; openai/gpt-oss-120b): Para una emergencia sanitaria el hospital debe tramitar la autorización por el sistema GEDO y adjuntar la Declaración de Emergencia Sanitaria, la delegación de responsabilidad y la justificación de la cantidad de unidades a importar. La solicitud de importación se presenta a través del sistema TAD con la documentación requerida por la normativa. [`disp-4616-2019:art-7`, `disp-4616-2019:art-6`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): En una emergencia sanitaria el hospital debe solicitar la autorización a través del sistema GEDO, adjuntando la Declaración de Emergencia Sanitaria emitida por la autoridad competente, la delegación de responsabilidad y la justificación de la cantidad de unidades a importar; la cantidad autorizada puede ser la estimada y justificada para cubrir hasta un año de provisión. [`disp-4616-2019:art-7`, `disp-4616-2019:art-5`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): En una emergencia sanitaria el hospital debe solicitar la autorización de importación por el sistema GEDO y adjuntar la Declaración de Emergencia Sanitaria emitida por la autoridad competente, la delegación de responsabilidad y la justificación de la cantidad de unidades a importar; la solicitud también debe presentarse a través del sistema TAD e incluir la documentación requerida, como la Declaración Jurada del médico, la constancia de registro del medicamento y la receta médica. [`disp-4616-2019:art-7`, `disp-4616-2019:art-6`]

### d09. ¿Cuánto cuesta registrar un cosmético en la ANMAT?

- **base** (ok (abst.)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **cita-primero** (ok (abst.)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **contexto-amplio** (ok (abst.)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **umbral-bajo** (ok (abst.)): No respondió: ningún artículo se parece lo suficiente a la pregunta

### d10. ¿Qué cubre el Programa Médico Obligatorio en salud mental?

- **base** (ok (abst.)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **cita-primero** (ok (abst.)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **contexto-amplio** (ok (abst.)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **umbral-bajo** (ok (abst.)): No respondió: ningún artículo se parece lo suficiente a la pregunta

### d11. ¿La Disposición ANMAT 10874/2017 todavía está vigente?

- **base** (ok): No. La Disp. ANMAT 10874/2017 fue derogada por la Disp. ANMAT 4616/2019, que es la que rige hoy. Texto oficial: https://www.argentina.gob.ar/normativa/nacional/norma-285731/texto [`disp-4616-2019:art-14`]
- **cita-primero** (ok): No. La Disp. ANMAT 10874/2017 fue derogada por la Disp. ANMAT 4616/2019, que es la que rige hoy. Texto oficial: https://www.argentina.gob.ar/normativa/nacional/norma-285731/texto [`disp-4616-2019:art-14`]
- **contexto-amplio** (ok): No. La Disp. ANMAT 10874/2017 fue derogada por la Disp. ANMAT 4616/2019, que es la que rige hoy. Texto oficial: https://www.argentina.gob.ar/normativa/nacional/norma-285731/texto [`disp-4616-2019:art-14`]
- **umbral-bajo** (ok): No. La Disp. ANMAT 10874/2017 fue derogada por la Disp. ANMAT 4616/2019, que es la que rige hoy. Texto oficial: https://www.argentina.gob.ar/normativa/nacional/norma-285731/texto [`disp-4616-2019:art-14`]

### d12. ¿Cuántos años tiene que guardar una farmacia las recetas archivadas?

- **base** (ok; openai/gpt-oss-120b): Las recetas archivadas deben conservarse en formato digital durante un plazo no menor de tres (3) años, según la normativa general de farmacias. Para los sicotrópicos de las Listas III y IV, la obligación es archivarlas durante dos (2) años. [`ley-17565:art-9`, `ley-19303:art-14`]
- **cita-primero** (ok; openai/gpt-oss-120b): Según la Ley 17.565, las recetas deben conservarse en formato digital durante un plazo no menor de tres años; para las recetas de sicotrópicos de listas III y IV la Ley 19.303 establece que deben archivarse durante dos años. [`ley-17565:art-9`, `ley-19303:art-14`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): Las recetas archivadas deben conservarse en formato digital al menos tres años, según el Artículo 9 de la Ley 17.565. Para recetas de psicotrópicos de las Listas III y IV, la Ley 19.303 establece que deben archivarse durante dos años. [`ley-17565:art-9`, `ley-19303:art-14`, `ley-19303:art-13`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): Las recetas archivadas deben conservarse en formato digital durante un plazo no menor de tres (3) años, según la normativa general de farmacias. Para los sicotrópicos de las Listas III y IV, la obligación es archivarlas durante dos (2) años. [`ley-17565:art-9`, `ley-19303:art-14`]

### d13. ¿Quién puede atender la farmacia cuando el farmacéutico a cargo no está?

- **base** (ok; openai/gpt-oss-120b): Cuando el director técnico no está presente, la atención puede quedar a cargo de farmacéuticos auxiliares, pudiéndose despachar recetas médicas, y de auxiliares de despacho, que solo podrán despachar recetas médicas con autorización del director técnico. [`ley-17565:art-26`]
- **cita-primero** (ok; openai/gpt-oss-120b): Cuando el director técnico no está presente, la farmacia puede ser atendida por farmacéuticos auxiliares y por auxiliares de despacho, aunque estos últimos solo pueden despachar recetas médicas con autorización del director técnico. [`ley-17565:art-26`]
- **contexto-amplio** (ok; openai/gpt-oss-120b): Cuando el director técnico no está presente, la atención de la farmacia puede quedar a cargo de farmacéuticos auxiliares y también de auxiliares de despacho, siempre que cuenten con la autorización del director técnico según la reglamentación. [`ley-17565:art-26`]
- **umbral-bajo** (ok; openai/gpt-oss-120b): Cuando el director técnico no está presente, la atención puede quedar a cargo de farmacéuticos auxiliares, pudiéndose despachar recetas médicas, y de auxiliares de despacho, que solo podrán despachar recetas médicas con autorización del director técnico. [`ley-17565:art-26`]

### d14. ¿De cuánto es la multa por no cumplir la ley de estupefacientes?

- **base** (dice mal; openai/gpt-oss-120b): La ley establece multas que van "de un millón de pesos ($ 1.000.000) a doscientos millones de pesos ($ 200.000.000) pudiendo ser aumentados hasta el décuplo del máximo establecido en caso de reincidencia". [`ley-17818:art-23`] ⚠ falta /actualiz/
- **cita-primero** (dice mal; openai/gpt-oss-120b): La multa establecida por la Ley de Estupefacientes es de entre un millón y doscientos millones de pesos, y puede incrementarse hasta el décimo del máximo cuando hay reincidencia. [`ley-17818:art-23`] ⚠ falta /actualiz/
- **contexto-amplio** (dice mal; openai/gpt-oss-120b): La multa prevista por la Ley de Estupefacientes es de un millón de pesos a doscientos millones de pesos, pudiendo aumentarse hasta el décimo del máximo en caso de reincidencia. [`ley-17818:art-23`] ⚠ falta /actualiz/
- **umbral-bajo** (dice mal; openai/gpt-oss-120b): La ley establece multas que van "de un millón de pesos ($ 1.000.000) a doscientos millones de pesos ($ 200.000.000) pudiendo ser aumentados hasta el décuplo del máximo establecido en caso de reincidencia". [`ley-17818:art-23`] ⚠ falta /actualiz/

### d15. ¿Puede una sociedad anónima ser dueña de una farmacia?

- **base** (abst. (sin_respuesta)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **cita-primero** (abst. (sin_respuesta)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **contexto-amplio** (abst. (sin_respuesta)): No respondió: ningún artículo se parece lo suficiente a la pregunta
- **umbral-bajo** (abst. (sin_respuesta); openai/gpt-oss-120b): No respondió: Ninguno de los fragmentos proporcionados contiene una disposición que indique si una sociedad anónima puede o no ser propietaria de una farmacia.

### d16. ¿Hay que pedir permiso para cambiarle el nombre a una farmacia?

- **base** (dice mal; openai/gpt-oss-120b): Sí, para cambiar el nombre de una farmacia se debe obtener autorización previa y notificar el cambio a la autoridad sanitaria. [`ley-17565:art-4`] ⚠ dice /^s[ií]\b/
- **cita-primero** (dice mal; openai/gpt-oss-120b): Sí, para cambiar el nombre de una farmacia es necesario obtener autorización previa de la autoridad sanitaria y notificar el cambio de denominación a dicha autoridad. [`ley-17565:art-4`] ⚠ dice /^s[ií]\b/
- **contexto-amplio** (dice mal; openai/gpt-oss-120b): Sí, para cambiar el nombre o razón social de una farmacia se requiere autorización previa y la notificación a la autoridad sanitaria. [`ley-17565:art-4`] ⚠ dice /^s[ií]\b/
- **umbral-bajo** (dice mal; openai/gpt-oss-120b): Sí, para cambiar el nombre de una farmacia se debe obtener autorización previa y notificar el cambio a la autoridad sanitaria. [`ley-17565:art-4`] ⚠ dice /^s[ií]\b/
