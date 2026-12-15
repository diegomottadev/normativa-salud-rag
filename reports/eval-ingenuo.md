# Asistente ingenuo vs. este asistente: trampas de vigencia

Fecha: 2026-12-15 · preguntas.yaml `0d4436b54ffd` · prompts `ingenuo-v1` / `respuesta-v2` · mismo modelo de Groq y temperatura 0 en los dos

Ingenuo (RF-09, pipeline del cap. 8 de *Hands-On LLMs*): búsqueda densa top-5 y un prompt que pide responder con cita; sin verificación, vigencia ni abstención. Este: búsqueda híbrida con rerank, cadena de derogaciones, cita verificada y vigencia por código.

| Preguntas trampa | Ingenuo: falladas | Este: falladas | Ingenuo: cita el artículo vigente correcto | Este: cita el artículo vigente correcto |
|---|---|---|---|---|
| test · norma derogada | **5/7** | **0/7** | 4/7 | 7/7 |
| test · norma modificada | **6/6** | **0/6** | 5/6 | 3/6 |
| test · total | **11/13** | **0/13** | 9/13 | 10/13 |
| dev · total | **2/3** | **0/3** | 1/3 | 3/3 |
| todas | **13/16** | **0/16** | 10/16 | 13/16 |

**Trampa fallada (RF-09):** la respuesta cita como aplicable un artículo de una norma derogada o modificada sin avisarlo. Normas citadas: las marcadas con [n] (ingenuo) o con cita verificada (este), más las derogadas nombradas por número en el texto. Aviso: la respuesta dice derog…, modific…, sustitu… o reemplaz…. En este asistente el aviso lo agrega el código, así que una trampa fallada solo puede venir de una norma nombrada en el texto.

Las trampas de norma derogada son el error claro: la norma ya no rige. En las de norma modificada, varias leyes se citan en su texto actualizado, así que el error es no avisar que el artículo cambió. Nombrar una norma por su número solo cuenta si está derogada: "Anexo I del Decreto 150/92" es una remisión, no apoyarse en esa norma.

La segunda pareja de columnas es más exigente: si la respuesta se apoya en el artículo que rige hoy (grado 2 en `data/eval/preguntas.yaml`). Una abstención no falla la trampa pero tampoco cita el artículo correcto.

## Por pregunta

| Id | Tipo | Ingenuo | Este |
|---|---|---|---|
| t01 | trampa_derogada | ❌ cita Disp. ANMAT 10401/2016 sin avisar | ✅ artículo correcto |
| t02 | trampa_derogada | ❌ cita Disp. ANMAT 10874/2017, Decreto 150/1992 sin avisar | ✅ artículo correcto |
| t03 | trampa_derogada | ❌ cita Disp. ANMAT 10874/2017, Disp. ANMAT 10401/2016, Decreto 150/1992 sin avisar | ✅ artículo correcto |
| t04 | trampa_derogada | ❌ cita Disp. ANMAT 10874/2017 sin avisar | ✅ artículo correcto |
| t05 | trampa_derogada | ✅ artículo correcto | ✅ artículo correcto |
| t06 | trampa_derogada | ✅ artículo correcto | ✅ artículo correcto |
| t07 | trampa_derogada | ❌ cita Disp. ANMAT 10401/2016, Disp. ANMAT 10874/2017 sin avisar | ✅ artículo correcto |
| t08 | trampa_modificada | ❌ cita Ley 17.565 sin avisar | ✅ artículo correcto |
| t09 | trampa_modificada | ❌ cita Ley 17.565 sin avisar | ✅ artículo correcto |
| t10 | trampa_modificada | ❌ cita Ley 17.565 sin avisar | ✅ avisa o cita una vigente (no la correcta) |
| t11 | trampa_modificada | ❌ cita Ley 17.818 sin avisar | ✅ avisa o cita una vigente (no la correcta) |
| t12 | trampa_modificada | ❌ cita Ley 17.565, Ley 19.303 sin avisar | ✅ avisa o cita una vigente (no la correcta) |
| t13 | trampa_modificada | ❌ cita Ley 17.565 sin avisar | ✅ artículo correcto |
| d07 | trampa_derogada | ❌ cita Disp. ANMAT 10401/2016, Disp. ANMAT 10874/2017 sin avisar | ✅ artículo correcto |
| d08 | trampa_derogada | ❌ cita Disp. ANMAT 10874/2017 sin avisar | ✅ artículo correcto |
| d11 | trampa_derogada | ✅ avisa o cita una vigente (no la correcta) | ✅ artículo correcto |

## Respuestas del asistente ingenuo

**t01.** ¿Para cuántos días de tratamiento se autoriza la importación por acceso de excepción?

> La importación bajo el régimen de acceso de excepción se autoriza para cubrir, como máximo, un tratamiento de **60 días corridos** [1][5].

**t02.** ¿Qué documentos hay que presentar para importar un medicamento no registrado para un paciente?

> Para solicitar la importación de excepción de un medicamento no registrado para un paciente individual se deben presentar, como mínimo, los siguientes documentos: 1. **Declaración Jurada del médico tratante** (Anexo II), completa, legible y firmada, y sellada y fechada por el funcionario de la ANMAT responsable ante la aduana【4】. 2. **Consentimiento Informado** firmado por el paciente o su representante legal (Anexo IV)【4】. 3. **Prospecto del producto** tal como se comercializa en el país de origen, que respalde la indicación terapéutica solicitada【3】. 4. **Certificación oficial vigente** que acredite la autorización del medicamento en uno de los países incluidos en el Anexo I del Decreto 15…

**t03.** ¿Pueden las asociaciones civiles de pacientes importar medicamentos para sus socios?

> Sí. Las disposiciones de la ANMAT permiten que las asociaciones civiles con personería jurídica importen medicamentos para sus asociados, siempre que se respeten los límites y requisitos establecidos: * **Importación para cubrir tratamientos**: la cantidad autorizada no puede exceder la necesaria para un tratamiento de 180 días corridos por paciente, y la solicitud debe acompañarse de la Declaración Jurada correspondiente [1][2]. * **Frecuencia**: cada asociación puede presentar como máximo dos solicitudes de importación al año [1][2]. * **Obligaciones de información**: la asociación debe informar mensualmente a la ANMAT el destino de cada unidad importada (paciente, fecha de entrega, médico…

**t04.** ¿Se puede vender o hacer publicidad de un medicamento que entró por el régimen de excepción?

> No. Los medicamentos ingresados al país bajo el Régimen de Accesibilidad de Excepción no pueden ser comercializados ni promocionados como si estuvieran registrados; la normativa prohíbe expresamente su venta y difusión en plaza [1][3].

**t05.** ¿Cuánto tarda la ANMAT en contestar un pedido de importación de excepción?

> La ANMAT debe emitir una respuesta (aprobatoria o denegatoria) en **máximo 10 días hábiles administrativos** para los trámites de primera vez y en **máximo 3 días hábiles administrativos** para los trámites de continuidad [1].

**t06.** ¿Por cuánto tiempo vale ante la Aduana la autorización de importación de excepción?

> La autorización emitida por la ANMAT para la importación bajo el régimen de excepción tiene una vigencia de **90 días corridos** ante la Dirección Nacional de Aduanas (AFIP‑DGA)【[1]】.

**t07.** ¿Sigue vigente la Disposición ANMAT 10401/2016?

> Sí. La Disposición ANMAT 10401/2016 sigue vigente como marco normativo del Régimen de Acceso de Excepción a Medicamentos (RAEM); sin embargo, a partir de la experiencia acumulada su contenido ha sido actualizado y complementado por la Disposición ANMAT 10874/2017, que introduce mejoras y precisiones al régimen establecido en la 10401/2016 [1][4].

**t08.** ¿Qué horario tienen que cumplir las farmacias?

> Las farmacias no están sujetas a un horario fijo; pueden fijar el horario que consideren conveniente, siempre que lo comuniquen a la autoridad sanitaria y lo respeten una vez publicado. Además, deben disponer de despacho nocturno para casos de urgencia y la autoridad sanitaria puede establecer turnos obligatorios (nocturnos o en feriados) cuando lo estime necesario. Si la farmacia está cerrada por turno, debe exhibir un cartel con las farmacias de guardia más próximas [1].

**t09.** ¿Qué libros tiene que llevar una farmacia?

> Una farmacia debe disponer de los libros electrónicos habilitados por la autoridad sanitaria, entre los que se encuentran obligatoriamente: * **Libro recetario** (registro de todas las recetas despachadas). * **Libro de control de estupefacientes**. * **Libro de control de psicotrópicos**. * **Libro de inspecciones**. * **Otros archivos digitales** que la autoridad competente estime pertinentes y que deben estar aprobados por ella. Estos libros deben ser electrónicos, con firma electrónica o digital y garantizar la inalterabilidad de los registros [2]. Además, el director técnico de la farmacia está obligado a vigilar la preparación y el expendio de los medicamentos y a firmar diariamente el…

**t10.** ¿Cuál es la multa para una farmacia que no cumple la ley?

> La Ley 17.565 no fija un importe concreto para las multas que pueda imponer la autoridad sanitaria a una farmacia que incumpla la normativa; el monto lo determina la propia autoridad sanitaria al dictar la sanción y, una vez firme, procede a su cobro mediante la vía de apremio prevista en el artículo 57 del Título VI [1]. Asimismo, la autoridad decide el destino de los fondos recaudados por esas multas según la reglamentación correspondiente [3].

**t11.** ¿Se pueden hacer recetas electrónicas de estupefacientes?

> Sí, la normativa permite que las recetas de estupefacientes se redacten electrónicamente, siempre que la firma y los requisitos técnicos y legales se ajusten a la legislación vigente y a lo que establezca la autoridad sanitaria competente [1]. No obstante, para la mayoría de los estupefacientes la ley sigue exigiendo recetas manuscritas: los de la lista III deben despacharse con receta médica manuscrita [2]; y los de la lista I y II (cuando superan ciertos límites) deben ser prescritos en formularios oficializados, manuscritos y legibles [3]. En resumen, la receta electrónica es posible, pero solo si cumple con los requisitos que la autoridad sanitaria determine; de lo contrario, la normativ…

**t12.** ¿Puede ser digital la receta de un psicofármaco?

> Sí, la receta de un psicofármaco puede ser digital siempre que cumpla con los requisitos técnicos y legales que establezca la autoridad sanitaria. La normativa exige que los archivos digitales (incluido el recetario) estén habilitados y aprobados por la autoridad competente [1], y cuando la receta se redacte electrónicamente deben respetarse la legislación especial y las disposiciones de la autoridad de aplicación, incluida la firma electrónica adecuada [4]. En caso de que la autoridad no haya autorizado esa modalidad, seguiría aplicándose la exigencia de receta manuscrita prevista en los artículos 13 y 14 de la Ley 19.303.

**t13.** ¿Puede un farmacéutico ser director técnico de varias farmacias a la vez?

> Sí. La normativa permite que un farmacéutico sea director técnico de más de una farmacia, siempre que cumpla con las obligaciones de supervisión y registro establecidas (debe vigilar la preparación y expendio de los medicamentos en todos los locales a su cargo y firmar diariamente el libro recetario)【4】. Además, el artículo 18 establece la responsabilidad del director técnico sin excluir la de otros profesionales o propietarios【1】.

**d07.** ¿Quién puede pedir un medicamento por acceso de excepción?

> Puede solicitarse un medicamento por acceso de excepción cuando el paciente reúne alguna de las situaciones previstas en la normativa: * **Caso 1:** Necesita imprescindiblemente un medicamento, forma farmacéutica o concentración que no está disponible en el país. * **Caso 2:** Sus condiciones clínicas contraindican los medicamentos disponibles en el país y requiere uno que sí está registrado en los países del Anexo I del Decreto 150/92 o en un país con convergencia regulatoria. * **Caso 3:** Presenta un serio riesgo de vida o de secuelas graves y el fármaco está aún en investigación, pero existe información suficiente de beneficio‑riesgo aceptable. * **Caso 4:** Cualquier otra circunstancia …

**d08.** Si hay una emergencia y el hospital necesita ya un medicamento que no se vende en el país, ¿cómo lo importa?

> En caso de una urgencia médica en la que el paciente necesita un fármaco que no está comercializado en la República Argentina, el establecimiento sanitario debe seguir estos pasos: 1. **Presentar una solicitud a la ANMAT** - El hospital, siempre que cuente con un protocolo de emergencia, envía una nota a la ANMAT indicando el medicamento, la indicación y justificando la cantidad solicitada (no mayor a la estimada para un año) [1]. 2. **Utilizar el trámite de “Emergencia Sanitaria”** - La autorización se tramita por el sistema **GEDO** (no por TAD) y debe acompañarse de: a) Declaración de Emergencia Sanitaria emitida por la autoridad competente, b) Delegación de responsabilidad para realizar …

**d11.** ¿La Disposición ANMAT 10874/2017 todavía está vigente?

> Sí, la Disposición ANMAT 10874/2017 sigue vigente; en ella se establecen normas actuales (por ejemplo, el Art. 16 que deroga disposiciones anteriores [2] y los considerandos que describen su alcance y aplicación [1]). No se indica en la información proporcionada que haya sido revocada o reemplazada por otra normativa.
