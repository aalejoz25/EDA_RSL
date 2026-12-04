# Paso 1. Protocolo autónomo: alcance y preguntas

## Estado y función

Este documento es el protocolo de alcance de la RSL y la fuente normativa de sus preguntas, criterios de elegibilidad y conceptos de búsqueda. La revisión se formula como estudio autónomo; documentos académicos o corpus previos pueden aportar contexto histórico, pero no validan ni determinan la ecuación.

- Versión del protocolo: `1.4`, enmendada tras la depuración de términos de recuperación.
- Fecha de formulación: 2026-08-19.
- Estado: formulado antes de los exportes definitivos; no registrado externamente.
- Producto: artículo de revisión sistemática para publicación en MDPI.
- Guías de reporte previstas: PRISMA 2020 y PRISMA-S.

PRISMA 2020 y PRISMA-S son guías de reporte, no certificados de calidad. La formulación anticipada del protocolo se documenta siguiendo el principio de separar preguntas, elegibilidad, búsqueda y síntesis; PRISMA-P aporta una guía referenciable para reportar protocolos [1].

## Objetivo

Sintetizar la evidencia empírica sobre métodos de inteligencia artificial que utilizan imágenes o espectroscopía para cuantificar severidad de enfermedades o predecir calidad interna, incluida la composición nutricional, y rendimiento en cultivos hortícolas y hortofrutícolas, considerando desempeño, diseño de validación, condiciones de aplicación y brechas de conocimiento.

## Preguntas de revisión

- **RQ1, principal:** ¿Qué evidencia empírica existe sobre métodos de inteligencia artificial basados en imágenes o espectroscopía para cuantificar severidad de enfermedades o predecir calidad interna y rendimiento en cultivos hortícolas y hortofrutícolas?
- **RQ2, métodos y modalidades:** ¿Qué familias de IA, modalidades de datos y estrategias de fusión se utilizan para cada tarea y resultado?
- **RQ3, desempeño:** ¿Qué métricas y resultados de desempeño se reportan para severidad, calidad interna y rendimiento, considerando la comparabilidad entre tareas?
- **RQ4, validez y aplicación:** ¿Cómo se diseñan la verdad de referencia, partición de datos, validación interna o externa y evaluación en laboratorio o campo?
- **RQ5, brechas:** ¿Qué limitaciones consistentes y áreas insuficientemente evaluadas permanecen en cultivos, enfermedades, modalidades, resultados y contextos de implementación?

RQ1 determina búsqueda y elegibilidad. RQ2-RQ5 determinan extracción, agrupación y síntesis; sus métricas, algoritmos y limitaciones no se convierten automáticamente en bloques obligatorios porque pueden no aparecer en título, resumen o palabras clave [2,3].

## Correspondencia con la ecuación

| Elemento del protocolo | Bloque | Regla de elegibilidad |
|---|---|---|
| Inteligencia artificial o aprendizaje automático/profundo | T | Obligatorio en la recuperación; PLSR/quimiometría supervisada siguen siendo elegibles en el cribado |
| Imágenes, HSI, multiespectral o espectroscopía | M | Obligatorio |
| Predicción o cuantificación | P | Obligatorio en la recuperación; detección/conteo vinculados siguen siendo elegibles en el cribado |
| Cultivo hortícola, fruta o vegetal | H | Obligatorio |
| Enfermedad y severidad o área afectada | D AND S | Una de tres ramas de resultado |
| Calidad interna, fisicoquímica o composición nutricional | Q | Una de tres ramas de resultado |
| Predicción o estimación de rendimiento | Y | Una de tres ramas de resultado |

La relación resultante es `T AND M AND P AND H AND ((D AND S) OR Q OR Y)` y se ejecuta como una consulta por plataforma. Las ramas son resultados alternativos: no se obliga a que enfermedad aparezca en estudios de calidad o rendimiento ni a que cada estudio evalúe los tres resultados. IoT y fusión se extraen como modalidades complementarias, pero un estudio exclusivamente IoT sin imágenes ni espectroscopía queda fuera del alcance de esta revisión.

## Criterios de inclusión

- Estudio primario empírico con datos, método, evaluación y resultados originales.
- Artículo de revista o trabajo de congreso.
- Publicación en inglés o español.
- Aplicación de IA, ML o DL.
- Uso de imágenes o espectroscopía como fuente de datos, sola o fusionada con otras modalidades.
- Tarea de predicción o cuantificación, o detección/conteo explícitamente vinculados como precursores de una rama objetivo.
- Cultivo o producto hortícola u hortofrutícola.
- Evaluación de al menos una rama: severidad de enfermedad, calidad interna fisicoquímica o nutricional, o rendimiento.

## Criterios de exclusión

- Revisión, metaanálisis, survey, estudio bibliométrico, editorial, protocolo o capítulo sin evidencia primaria; se conservan separadamente para contexto y snowballing.
- Estudio sin evaluación empírica o sin resultados cuantitativos.
- Dominio no agrícola o cultivo no hortícola/hortofrutícola.
- Detección, clasificación o conteo sin vínculo explícito con severidad, área afectada, calidad interna o rendimiento.
- IoT o sensores sin componente de imágenes o espectroscopía.
- Calidad exclusivamente externa o comercial sin una variable interna/fisicoquímica, salvo que contribuya a otra rama elegible.

## Cobertura y subgrupos

- La búsqueda no aplica filtros de fecha, idioma ni tipo documental; la fecha final de cobertura será la fecha de la ejecución definitiva.
- No se usa la duración del ciclo como restricción de búsqueda o exclusión. Cultivos anuales, bianuales y perennes se clasificarán durante la extracción y podrán sintetizarse por separado.
- RGB, HSI, multiespectral, térmica, espectroscopía, IoT y fusión se clasificarán como modalidades; imágenes o espectroscopía siguen siendo obligatorias.
- Severidad, calidad interna y rendimiento se conservarán como síntesis separadas antes de cualquier integración transversal.

## Unidad de evidencia y síntesis

- Unidad de inclusión: estudio primario; reportes múltiples del mismo estudio se vincularán sin doble conteo.
- Evidencia secundaria: contexto y búsqueda por referencias/citas, separada de la síntesis primaria.
- La efectividad no se comparará únicamente mediante accuracy ni entre tareas incompatibles.
- Correlación y capacidad predictiva se extraerán por separado.
- Las brechas se inferirán de cantidad, calidad, consistencia y aplicabilidad de la evidencia, no de la ausencia de resultados en una consulta.

## Enmiendas

Toda modificación de preguntas, elegibilidad o relación entre bloques debe registrar fecha, justificación y efecto sobre la estrategia. Si cambia la cadena de búsqueda, se incrementará su versión y se repetirá el piloto; los conteos de versiones previas no se transferirán.

- **2026-08-20, protocolo 1.1:** se admiten PLSR/quimiometría supervisada y tareas precursoras de detección/conteo vinculadas explícitamente con una rama objetivo. Se mantiene el dominio hortofrutícola y se exige revisión adicional cuando título/resumen no demuestran la modalidad. Esta enmienda origina la estrategia `v1.5`; véase `16_enmienda_v1.5.md`.
- **2026-08-20, protocolo 1.2:** se restituye en Q la composición nutricional originalmente prevista, incluidos macro y micronutrientes. Para controlar el volumen y evaluar cada resultado, la relación conceptual se ejecuta en tres subconsultas que se unirán y deduplicarán. Esta enmienda origina `v1.6`; véase `17_enmienda_v1.6.md`.
- **2026-08-20, protocolo 1.3:** se conserva la relación conceptual, pero se ejecuta como una consulta por plataforma para evitar duplicados entre ramas y simplificar identificación, exportación y reporte PRISMA-S. Esta enmienda origina `v1.7`; véase `18_enmienda_v1.7.md`.
- **2026-08-20, protocolo 1.4:** se califican los componentes nutricionales mediante `content` y se retiran quimiometría/PLSR y detección/conteo como términos de recuperación después de que `v1.7` y `v1.8` excedieran el rango operativo. Su elegibilidad no cambia. Esta enmienda origina `v1.9`; véase `19_enmienda_v1.9.md`.

- **2026-09-10, propuesta sin promover:** se conserva íntegramente la relación de RQ1 y se propone refinar el bloque M mediante descriptores IEEE y proximidad contextual, además de aplicar los tipos documentales ya elegibles. Origina `v2.0-candidate`, pero no cambia aún la versión activa del protocolo ni sustituye `v1.9`; véase `23_enmienda_candidata_v2.0.md`.
- **2026-10-13, enmienda de proceso:** después de una recuperación documental exhaustiva con 622 PDF verificados, 19 probables y 125 informes no recuperados, se adopta cribado inicial por título/resumen para los 766 registros y elegibilidad posterior a texto completo para `include`/`uncertain`. No cambian preguntas, criterios ni unidad de inclusión; se evita excluir por disponibilidad de PDF. Véase `26_enmienda_cribado_mixto_metadatos_texto_completo.md`.

## Referencias metodológicas

1. Moher et al. 2015, PRISMA-P. DOI: <https://doi.org/10.1186/2046-4053-4-1>.
2. Lefebvre et al. 2025, capítulo 4 del *Cochrane Handbook*.
3. Bramer et al. 2018. DOI: <https://doi.org/10.5195/jmla.2018.283>.
