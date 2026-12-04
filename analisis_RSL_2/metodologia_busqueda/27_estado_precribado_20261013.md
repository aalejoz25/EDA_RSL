# Estado de referencia antes del cribado

Fecha de corte: 2026-10-13.

Este documento congela el estado alcanzado antes de iniciar decisiones de cribado sobre el corpus `v2.2-candidate`. No sustituye manifiestos ni ledgers: los vincula para evitar que los resultados históricos, las corridas de identificación y la revisión vigente se mezclen.

## Alcance vigente

La revisión estudia evidencia primaria empírica sobre inteligencia artificial basada en imágenes o espectroscopía para cuantificar severidad de enfermedades o predecir calidad interna y rendimiento en cultivos hortícolas y hortofrutícolas. IoT y fusión multimodal se extraen como características; no son requisitos de inclusión. Revisiones, surveys y estudios bibliométricos se conservan como evidencia secundaria para contexto y snowballing.

## Trabajo completado

| Etapa | Resultado verificable | Evidencia principal |
|---|---|---|
| Protocolo y criterios | Protocolo autónomo `1.4`, no registrado externamente; preguntas y elegibilidad documentadas | `01_alcance_y_preguntas.md` |
| Estrategia | `v2.2-candidate`, una ecuación adaptada por plataforma | `25_enmienda_candidata_v2.2.md` y `ecuaciones_candidatas_v2.2/` |
| Búsqueda y exportación | Scopus 592, IEEE 85, WoS 414, ScienceDirect 38; total bruto 1.129 | `search_automation/search_log.csv` y `csv/search_exports/candidate/v2.2/` |
| Ingesta | 1.129 registros normalizados sin títulos ni años ausentes | `ingestion_runs/ingest_20260914_v22_candidate/` |
| Deduplicación | 363 duplicados fusionados; 766 registros únicos | `deduplication_audit.csv` y `unique_records.csv` de la corrida |
| Enriquecimiento | Crossref/OpenAlex y SJR ejecutados sin alterar el corpus maestro | `enrichment_runs/enrich_20260916_v22_candidate_sjr2025/` |
| Análisis de identificación | 766 registros y 766 resúmenes; bibliometría, LDA, clustering, NER e IMRaD | `analysis_runs/enrich_20260916_v22_candidate_sjr2025/identification_20260917_api_metrics/` |
| Recuperación documental | 622 PDF verificados, 19 probables, 125 no recuperados | `full_text/ledger_runs/consolidate_20261009_after_official_plan/full_text_ledger.csv` |
| Último reintento | 18 referencias prioritarias y 32 URL: 16 denegaciones, 5 errores HTTP, 9 no PDF y 2 sin candidato HTTPS; 0 PDF nuevos | `full_text/retrieval_runs/retrieve_20261013_priority1_final_retry/` |
| Preparación de Elicit | RIS y cola local con 766 títulos, autores y resúmenes | `screening_runs/elicit_metadata_20261013/` |
| Enmienda del proceso | Cribado inicial por metadatos y elegibilidad posterior a texto completo | `26_enmienda_cribado_mixto_metadatos_texto_completo.md` |

Los 641 archivos disponibles representan cobertura documental previa al cribado, no estudios incluidos. Los 125 no recuperados permanecen dentro de los 766 registros que deben cribarse.

## Decisión metodológica vigente

1. Cribar los 766 registros por título y resumen con asistencia de Elicit y supervisión humana.
2. Registrar una decisión `include`, `exclude` o `uncertain` y una razón por cada `canonical_id`.
3. Llevar todos los `include` y `uncertain` a elegibilidad a texto completo.
4. Usar automáticamente solo PDF `verified`; revisar los `probable` y continuar recuperación dirigida para candidatos sin texto.
5. Registrar un candidato inaccesible como `report_not_retrieved`, no como exclusión temática.
6. Ejecutar extracción y riesgo de sesgo solo para estudios primarios confirmados a texto completo.
7. Derivar PRISMA desde los ledgers y no desde el informe narrativo ni la puntuación de Elicit.

Elicit no puede imponer un top-N, decidir inclusión sin supervisión ni convertir cuartil, citaciones, disponibilidad de PDF o capacidad técnica en criterios de elegibilidad.

## Artefactos preparados para el siguiente paso

- `screening_runs/elicit_metadata_20261013/elicit_title_abstract_import.ris`: entrada para Elicit; contiene 766 títulos, autores y resúmenes.
- `screening_runs/elicit_metadata_20261013/elicit_metadata_screening_queue.csv`: tabla maestra para reconciliar resultados con `canonical_id` y estado documental.
- `screening_runs/elicit_metadata_20261013/manifest.json`: conteos, limitaciones y SHA-256.
- `screening/README.md`: esquema de los ledgers que se crearán únicamente después de decisiones reales.
- `20_consolidacion_y_elicit.md`: preguntas y reglas de cribado, elegibilidad y extracción.

## Trabajo todavía no ejecutado

- No existe una decisión de cribado vigente para ninguno de los 766 registros.
- No existen `screening_decisions.csv` ni `full_text_decisions.csv`.
- No se ha separado el corpus en estudios primarios, evidencia secundaria y excluidos.
- No se han ejecutado extracción ni riesgo de sesgo sobre el corpus vigente.
- No existen conteos PRISMA posteriores a identificación y deduplicación.
- Las tablas y conclusiones sustantivas del manuscrito proceden del antecedente histórico de 80 fuentes y están marcadas como provisionales.

## Siguiente paso operativo

El siguiente paso es **iniciar el cribado de título y resumen de los 766 registros en Elicit**:

1. Crear un proyecto nuevo para la actualización `v2.2-candidate` y registrar fecha, plan, versión visible y responsable.
2. Importar `screening_runs/elicit_metadata_20261013/elicit_title_abstract_import.ris` desde `Library > Upload`.
3. Confirmar que Elicit reconoce 766 referencias y que cada una dispone de título, autores y resumen; documentar duplicados o fallos de importación antes de decidir.
4. Configurar las preguntas de cribado de `20_consolidacion_y_elicit.md` y probarlas en una muestra de calibración revisada por una persona.
5. Ajustar redacción o reglas solo durante la calibración y registrar cualquier cambio antes del cribado completo.
6. Ejecutar el cribado completo sin top-N y exportar las recomendaciones disponibles.
7. Reconciliar la exportación con `elicit_metadata_screening_queue.csv` por título normalizado y DOI cuando esté disponible.
8. Crear `screening/screening_decisions.csv` con decisión final, razón, evidencia, responsable, fecha, sugerencia de Elicit y estado de revisión humana.

El criterio de cierre de esta etapa es disponer de exactamente 766 `canonical_id` únicos con decisión final o conflicto explícito; solo entonces se inicia la elegibilidad a texto completo.

## Controles antes de avanzar

- No excluir registros por ausencia de PDF o por falta de DOI.
- Revisar humanamente todos los `exclude` y `uncertain` sugeridos por automatización.
- Mantener separada la clasificación del tipo de evidencia de la decisión de pertinencia.
- No extraer datasets, métricas, validación o riesgo de sesgo desde resúmenes.
- Conservar preguntas, configuración, exportes, fecha y versión disponible de Elicit.
- No actualizar conteos PRISMA ni resultados del manuscrito hasta reconciliar el ledger completo.
