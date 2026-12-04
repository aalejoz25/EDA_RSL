# Paso 20. Consolidación, recuperación documental y Elicit

## Decisión de flujo

El flujo adopta dos niveles documentales. Primero se criban por título y resumen los 766 registros deduplicados, sin exigir PDF. Después, los registros incluidos o inciertos pasan a elegibilidad a texto completo, extracción y riesgo de sesgo. La recuperación documental se ejecuta en paralelo y continúa de forma dirigida para los candidatos. La ausencia de PDF, la capacidad operativa y la puntuación de la herramienta no funcionan como criterios de exclusión.

La decisión está formalizada en `26_enmienda_cribado_mixto_metadatos_texto_completo.md`. No modifica la pregunta, los criterios de elegibilidad ni la unidad de inclusión; evita sesgo por disponibilidad documental después de que la recuperación exhaustiva dejara 622 PDF verificados, 19 probables y 125 informes no recuperados.

## Secuencia

1. Exportar los cuatro conjuntos completos de `v2.2-candidate` en sus formatos oficiales.
2. Registrar cada archivo, parte, rango, conteo y SHA-256 en `search_export_log.csv`.
3. Ejecutar la ingesta aislada con `--no-historical`.
4. Reconciliar filas importadas, duplicados, campos faltantes y conflictos antes de publicar el CSV unificado.
5. Congelar `unique_records.csv` y usar `canonical_id` como identificador entre todas las etapas posteriores.
6. Enriquecer metadatos necesarios para localizar y validar los documentos, sin usarlos como criterio de inclusión.
7. Intentar recuperar legalmente el texto completo de las 766 referencias y registrar cada resultado en `full_text/pdf_retrieval_log.csv`.
8. Validar la correspondencia entre PDF y referencia, su versión documental, licencia, integridad y SHA-256.
9. Importar en Elicit los 766 títulos, autores y resúmenes desde `screening_runs/elicit_metadata_20261013/elicit_title_abstract_import.ris`.
10. Cribar título/resumen y clasificar el tipo de evidencia con decisiones `include`, `exclude` o `uncertain`, conservando supervisión humana y conciliación local por `canonical_id`.
11. Llevar todos los registros `include` y `uncertain` a evaluación de texto completo. Usar automáticamente solo PDF `verified`, revisar manualmente los `probable` y continuar biblioteca, préstamo o contacto con autores para los candidatos sin texto.
12. Registrar como `report_not_retrieved`, no como exclusión temática, todo informe candidato que no pueda recuperarse.
13. Confirmar estudios primarios y evidencia secundaria mediante texto completo; registrar cada exclusión con una razón principal específica.
14. Ejecutar extracción y preguntas de riesgo de sesgo solo sobre estudios primarios elegibles a texto completo, con verificación humana de las respuestas de Elicit.
15. Generar y conservar el informe de Elicit, su configuración, población, exportes y SHA-256 cuando las condiciones de la plataforma lo permitan.
16. Materializar `screening_decisions.csv`, `full_text_decisions.csv`, `primary_studies.csv`, `secondary_studies.csv`, `extraction_matrix.csv` y `risk_of_bias.csv` desde resultados reales, sin crear ledgers vacíos.
17. Ejecutar `analysis_corpus.py` y el notebook sobre el corpus maestro con etapa `included_primary` y `screening/primary_studies.csv` para producir el análisis descriptivo final.
18. Elaborar la síntesis y el manuscrito a partir de la evidencia verificada y el análisis final; generar PRISMA desde los ledgers reconciliados por registro.

Para Scopus, el paso 1 comienza con autenticación institucional y, separadamente, inicio de sesión en una cuenta personal de Elsevier. La consulta puede ejecutarse sin la segunda sesión, pero la exportación no debe intentarse hasta confirmar que `Export` está habilitado para la cuenta.

## Límites

- Elicit asiste el cribado y la extracción; las decisiones finales pertenecen al proceso supervisado y se conservan en los ledgers locales.
- No se limita el corpus a las referencias mejor puntuadas ni a un top-N.
- Una referencia que Elicit no procese permanece en el corpus con estado explícito.
- Una exclusión por título/resumen puede basarse en metadatos suficientes; una exclusión a texto completo exige que el informe haya sido evaluado.
- La falta de PDF no es una razón de exclusión. Los informes candidatos no recuperados se reportan por separado en PRISMA.
- La carga en Elicit no sustituye `screening_decisions.csv`, `full_text_decisions.csv` ni los conteos PRISMA.
- El informe PDF de Elicit es un insumo de síntesis y redacción, pero no sustituye los ledgers porque puede no exponer todas las exclusiones, razones o registros no procesados necesarios para PRISMA.
- La ejecución ya realizada post-deduplicación es una línea base del corpus identificado; solo la ejecución post-elegibilidad puede describirse como análisis de estudios incluidos.
- Zotero y los PDFs son capas de gestión documental vinculadas por `canonical_id`; no crean un corpus alternativo.
- La extracción y el riesgo de sesgo requieren texto completo y verificación humana; la plataforma no sustituye la ejecución posterior de `analysis_corpus.py` y `analisis_referencias_final.ipynb`.
- Si se modifica una ecuación en una actualización futura, se crea una nueva versión y se repite la captura sin sobrescribir corridas anteriores.

## Preguntas de cribado por título y resumen

1. ¿Qué tipo de estudio es: primario empírico, revisión sistemática/metaanálisis, revisión narrativa/survey, bibliométrico, protocolo/editorial/capítulo u otro?
2. ¿El estudio aborda un cultivo hortícola u hortofrutícola?
3. ¿Utiliza IA, aprendizaje automático, aprendizaje profundo o un método predictivo elegible?
4. ¿Utiliza imágenes, visión o espectroscopía?
5. ¿Declara cuantificación de severidad, predicción de calidad interna o estimación de rendimiento?
6. ¿El resumen indica datos, experimento, validación y resultados cuantitativos originales?
7. ¿La recomendación es `include`, `exclude` o `uncertain`, y qué fragmento del título o resumen la sustenta?

Las respuestas negativas o ambiguas que no estén sustentadas por metadatos suficientes se clasifican `uncertain`; no se infiere información ausente.

## Preguntas de elegibilidad y extracción a texto completo

1. ¿El informe confirma que es un estudio primario empírico dentro del cultivo, tecnología, modalidad y resultado elegibles?
2. ¿Qué dataset, ground truth, partición, validación, modelo y métricas utiliza?
3. ¿Evalúa severidad, calidad interna o rendimiento y en qué condiciones de laboratorio o campo?
4. ¿Existe riesgo de fuga de datos, falta de validación externa, desbalance u otra limitación metodológica?
5. ¿La decisión final es incluir o excluir y qué página o sección sustenta la decisión y los datos extraídos?

## Salida de Elicit

La salida esperada combina las recomendaciones exportadas de Elicit con ledgers locales supervisados. El informe PDF, cuando se genere, sirve para estructurar la redacción, pero no define por sí solo la población incluida. `screening_decisions.csv` cubre los 766 registros; `full_text_decisions.csv` cubre todos los candidatos; la lista reconciliada con `canonical_id` define `primary_studies.csv`; y solo la extracción verificada a texto completo sustenta tablas, figuras y conclusiones.
