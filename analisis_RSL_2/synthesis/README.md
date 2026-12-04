# Síntesis de evidencia

Esta etapa consume el informe PDF generado por la nueva ejecución de Elicit, las extracciones verificadas y el análisis final de los estudios primarios incluidos. El informe de Elicit aporta la estructura narrativa y los hallazgos sintetizados, pero cada afirmación, tabla y denominador debe poder vincularse con `canonical_id`, la evidencia extraída y el texto fuente. Las revisiones y demás evidencia secundaria se utilizarán para contexto y snowballing, no se mezclarán en los denominadores de la síntesis primaria.

La síntesis separará detección/clasificación de cuantificación de severidad, calidad externa de calidad interna, predicción de rendimiento de diagnóstico, modalidades RGB/espectrales/IoT/fusión y validación interna de externa. Las métricas incompatibles no se agregarán sin una transformación y justificación explícitas.

Si la heterogeneidad impide un metaanálisis, el informe de Elicit se validará y transformará en una síntesis narrativa estructurada con resultados individuales, agrupación predefinida, limitaciones, riesgo de sesgo y certeza o confianza en la evidencia. Las tablas, figuras y manifiestos se producirán con procedencia hasta `canonical_id` y `study_id`.
