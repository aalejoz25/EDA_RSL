# Extracción y riesgo de sesgo

La extracción y las preguntas de riesgo de sesgo se ejecutan después del cribado por metadatos y de la elegibilidad a texto completo, dentro del proyecto supervisado de Elicit. No se extraen estas variables desde títulos o resúmenes. Este directorio conserva los resultados exportados o reconstruidos cuando `screening/primary_studies.csv` esté disponible.

La extracción deberá cubrir todos los estudios primarios incluidos y conservar `canonical_id` y, cuando varios reportes describan el mismo estudio, un `study_id`. Se registrarán cultivo, enfermedad o resultado, modalidad, uso de fusión/IoT, dataset, ground truth, partición, validación externa, preprocesamiento, modelo, métricas, contexto de laboratorio o campo, limitaciones y disponibilidad de datos/código.

El riesgo de sesgo se documentará por dominio con juicio, justificación, evidencia, revisor y verificador. Debe examinar como mínimo representatividad del dataset, ground truth, fuga o duplicación entre particiones, aumento de datos, desbalance, métricas, baselines, validación externa y reproducibilidad. Cuartil, citaciones e índice H no son medidas de riesgo de sesgo ni criterios de inclusión.

Los CSV se crearán únicamente a partir de la extracción real de Elicit y deberán registrar responsable, fecha, configuración, versión disponible y estado de supervisión.
