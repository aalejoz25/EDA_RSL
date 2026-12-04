# Cribado y elegibilidad

Este directorio alojará los ledgers estructurados de cribado cuando exista una nueva ejecución. No se crean CSV vacíos: cada artefacto debe nacer de decisiones reales y conservar identificadores estables.

Artefactos previstos:

- `screening_decisions.csv`: decisión de pertinencia, revisor, razón, fuente de evidencia y supervisión humana.
- `full_text_decisions.csv`: recuperación, evaluación a texto completo y razón principal de exclusión.
- `secondary_studies.csv`: revisiones y otras fuentes usadas solo para contexto y snowballing.
- `primary_studies.csv`: estudios primarios incluidos en la síntesis.
- `elicit_processing_log.csv`: `canonical_id`, estado de carga, fecha, configuración disponible, sugerencia, evidencia citada, fallo y estado de revisión humana.
- `elicit_review_report.pdf`: informe de revisión sistemática generado por la nueva ejecución de Elicit, cuando su almacenamiento esté permitido.
- `elicit_report_manifest.json`: fecha, configuración, población cargada, archivos exportados, SHA-256 y condiciones de conservación del informe.

El antecedente de Elicit permanece en `../../articulo_revision/revision_elicit.txt` y `.pdf`: registra 113 fuentes cargadas, 101 incluidas/extractadas y 80 usadas en el informe, pero no permite reconstruir decisiones individuales y no sustituye estos ledgers.

La nueva ejecución recibe las 766 referencias únicas de `ingest_20260914_v22_candidate`. La enmienda `../metodologia_busqueda/26_enmienda_cribado_mixto_metadatos_texto_completo.md` establece un cribado inicial por título y resumen para todo el corpus y una evaluación posterior a texto completo para los registros incluidos o inciertos. Los registros sin PDF, con conflictos documentales o que Elicit no procese permanecen identificados y no se consideran excluidos por defecto.

El paquete `../screening_runs/elicit_metadata_20261013/` contiene un RIS con los 766 títulos, autores y resúmenes, y una cola CSV para reconciliar cada registro con `canonical_id` y el estado de recuperación documental. Elicit admite oficialmente RIS/BIB para cribado basado en esos campos, pero actualmente no lee otros campos del archivo; por ello, la conciliación y las decisiones maestras permanecen en los ledgers locales.

La primera fase clasifica tipo de evidencia y pertinencia con decisiones `include`, `exclude` o `uncertain`. Los registros `include` y `uncertain` pasan a elegibilidad a texto completo. Solo después se realizan extracción y riesgo de sesgo; un resumen no sustenta esas tareas. Los informes que no puedan recuperarse se registran como buscados y no recuperados, no como exclusiones por contenido.

Elicit podrá generar un informe PDF a partir de los criterios configurados y los estudios seleccionados. Ese informe será un insumo para la síntesis y el manuscrito, junto con los resultados estructurados y verificados. Los estudios seleccionados deben conservar `canonical_id` o poder identificarse por DOI y título para construir el corpus del análisis descriptivo final y los conteos PRISMA.

Elicit no puede imponer un top-N, descartar silenciosamente registros ni ejecutar el análisis descriptivo final. La clasificación, las decisiones, la extracción y las preguntas de riesgo de sesgo se parametrizan y supervisan por el investigador dentro de Elicit. Sus preguntas, configuración disponible, respuestas, citas, sugerencias, fallos y PDF final deben conservarse o, cuando no puedan versionarse, registrarse mediante manifiesto y SHA-256.

`canonical_id` debe conservarse en todos los ledgers, el inventario Zotero y el manifiesto de recuperación PDF. `primary_studies.csv` seleccionará por identificador las filas del `unique_records.csv` maestro durante la ejecución final de `analisis_referencias_final.ipynb`; la ejecución previa sobre todo `unique_records.csv` se conserva únicamente como línea base de identificación.
