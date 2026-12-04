# Flujo de la revisión sistemática

Este directorio concentra la estrategia de búsqueda, los datos bibliográficos, la ingesta determinista, los notebooks analíticos y sus resultados. El alcance vigente estudia IA y datos visuales o espectrales aplicados a enfermedades, severidad, calidad interna y rendimiento en cultivos hortícolas.

El estado metodológico vivo de la implementación v2 se mantiene en [`README_RSL_V2.md`](README_RSL_V2.md). El corte auditable inmediatamente anterior al cribado está en [`metodologia_busqueda/27_estado_precribado_20261013.md`](metodologia_busqueda/27_estado_precribado_20261013.md).

Ejecute scripts y notebooks desde este directorio porque varias rutas siguen siendo relativas al directorio de trabajo.

## Mapa funcional

| Ruta | Responsabilidad | Estado |
|---|---|---|
| `thesaurus_builder.py` | Estrategia y ecuaciones canónicas | Vigente |
| `tesauros.ipynb` / `render_tesauros.py` | Documentación ejecutable de la estrategia | Vigente |
| `ENVIRONMENT.md` / `requirements.txt` | Entorno nominal y dependencias pendientes de fijar | Pendiente de validación |
| `metodologia_busqueda/` | Protocolo, adaptaciones, pilotos y control PRISMA-S | Vigente |
| `academic_search.py` / `search_automation/` | Ejecución asistida y logs de búsqueda/exportación | Vigente |
| `concepts_files/` | Vocabularios IEEE Thesaurus y NALT | Entrada local |
| `csv/search_exports/candidate/v2.2/` | Cuatro exportes oficiales conciliados | Entrada inmutable del flujo vigente |
| `ingest_references.py` | Normalización y deduplicación deterministas | Vigente |
| `ingestion_runs/ingest_20260908_v19_definitive/` | Corpus v1.9, manifiesto y auditorías | Corrida anterior preservada |
| `ingestion_runs/ingest_20260914_v22_candidate/` | Corpus operativo v2.2 de 766 registros únicos | Completo; listo para recuperación documental y Elicit |
| `analysis_corpus.py` | Adapta y valida `unique_records.csv` para el notebook analítico | Vigente |
| `analisis_referencias_final.ipynb` | Análisis bibliométrico, LDA, semántico, NER e IMRaD | Ejecutado sobre v2.2 candidato; análisis de incluidos pendiente |
| `analysis_runs/` | Salidas separadas por corrida de ingesta y población analizada | Se crea al ejecutar |
| `screening/` | Cribado, clasificación de evidencia y elegibilidad | Paquete de metadatos preparado; ejecución pendiente |
| `full_text/` | Recuperación legal y validación de textos completos | 622 verificadas, 19 probables y 125 no recuperadas |
| `extraction/` | Extracción y riesgo de sesgo | Pendiente |
| `synthesis/` | Síntesis estructurada de estudios incluidos | Pendiente |
| `prisma/` | Conteos, diagrama y listas PRISMA | Pendiente |
| `handoff/` | Traspaso de resultados aprobados al artículo | Pendiente |

El material anterior a `v1.9`, los notebooks sustituidos y las instantáneas analíticas incompatibles están archivados en `../analisis_RSL/`. No son dependencias de este flujo.

## Flujo vigente

Diagrama visual y estado operativo: [`metodologia_busqueda/21_diagrama_flujo.md`](metodologia_busqueda/21_diagrama_flujo.md). Las ecuaciones ejecutadas, el procedimiento de exportación por plataforma y los conteos definitivos están consolidados en [`metodologia_busqueda/22_busqueda_y_exportes_definitivos_v1.9.md`](metodologia_busqueda/22_busqueda_y_exportes_definitivos_v1.9.md).

```text
protocolo autónomo v1.4 y criterios de elegibilidad
  -> estrategia v2.2-candidate y perfiles por plataforma
  -> búsquedas y exportes oficiales completos
  -> ingesta, normalización, deduplicación y adjudicación de conflictos
  -> enriquecimiento de metadatos y análisis de identificación como línea base
  -> recuperación y validación de textos completos de los 766 registros
  -> cribado de título/resumen de los 766 registros en Elicit con supervisión humana
  -> elegibilidad a texto completo, extracción y riesgo de sesgo de los candidatos
  -> informe PDF de Elicit y corpus primario/secundario resultante
  -> análisis descriptivo final con analysis_corpus.py y analisis_referencias_final.ipynb
  -> síntesis y manuscrito desde el informe validado; PRISMA desde los ledgers
```

El análisis ya ejecutado describe el universo identificado y deduplicado y se conserva como línea base de auditoría; no representa estudios incluidos ni sustituye el cribado. El análisis principal del artículo volverá a cargar el mismo corpus maestro y lo filtrará por los `canonical_id` de `screening/primary_studies.csv`; así evita reconstruir metadatos desde Zotero y sustenta las figuras y resultados finales. Ambos deben indicar etapa, archivo de entrada y SHA-256.

La entrada canónica del primer análisis es `ingestion_runs/<run_id>/unique_records.csv`, no `referencias_unificado.csv` ni `referencias_exportadas.csv`. Antes de ejecutar el notebook defina la corrida aprobada en la primera celda o mediante:

```shell
RSL_ANALYSIS_INPUT=ingestion_runs/<run_id>/unique_records.csv \
RSL_ANALYSIS_STAGE=identification \
jupyter lab analisis_referencias_final.ipynb
```

Para el análisis final se mantiene el mismo `RSL_ANALYSIS_INPUT` y además se exige el ledger:

```shell
RSL_ANALYSIS_INPUT=ingestion_runs/<run_id>/unique_records.csv \
RSL_ANALYSIS_STAGE=included_primary \
RSL_INCLUDED_IDS=screening/primary_studies.csv \
jupyter lab analisis_referencias_final.ipynb
```

Zotero puede usarse después de la ingesta para gestionar referencias y adjuntos, pero debe conservar `canonical_id`; su exportación manual no reemplaza el corpus maestro. La recuperación de PDF tampoco constituye una decisión de inclusión. Cada ejecución escribe en `analysis_runs/<ingestion_run>/<stage>/` y se detiene si ese directorio ya existe, evitando sobrescribir resultados previos.

La estrategia monolítica `v1.9` y su corrida del 2026-09-08 se conservan como antecedentes reproducibles. Esa ingesta consolidó 1.501 registros en 1.124 referencias únicas y no se mezcla con el corpus operativo actual.

La estrategia [`v2.0-candidate`](metodologia_busqueda/23_enmienda_candidata_v2.0.md) se formuló para refinar la recuperación, manteniendo la lógica de RQ1 y la justificación mediante IEEE Thesaurus, NALT y lenguaje libre documentado. No fue ejecutada y quedó supersedida por las formulaciones posteriores.

La enmienda [`v2.2-candidate`](metodologia_busqueda/25_enmienda_candidata_v2.2.md) conserva una ecuación por base y restringe conceptualmente ScienceDirect sin filtros por tipo documental. La ejecución obtuvo 1.129 registros brutos y la ingesta aislada `ingest_20260914_v22_candidate` produjo 766 únicos. Esta corrida es el corpus operativo vigente para iniciar el cribado; el sufijo `candidate` se conserva porque forma parte de los identificadores y rutas trazados.

## Estado por etapa

| Etapa | Entrada | Salida principal | Estado |
|---|---|---|---|
| 1. Protocolo y estrategia | Preguntas, criterios y vocabularios | Ecuaciones `v2.2-candidate` por plataforma | Completa para el flujo vigente |
| 2. Búsqueda y exportación | Ecuaciones `v2.2-candidate` | 1.129 registros en cuatro archivos | Completa |
| 3. Ingesta y deduplicación | Exportes oficiales | 766 registros únicos | Completa y congelada |
| 4. Enriquecimiento bibliométrico | `unique_records.csv` | `enrichment_runs/<run>/` | Completo para v2.2; no determina elegibilidad |
| 5. Análisis de identificación | `enriched_records.csv` o `unique_records.csv` | `analysis_runs/.../identification/` | Completo para v2.2 |
| 6. Recuperación documental | 766 registros únicos | Ledger consolidado y validación por versión documental | 622 verificadas, 19 probables y 125 no recuperadas |
| 7. Cribado inicial en Elicit | 766 títulos y resúmenes | Decisiones de pertinencia y tipo de evidencia | RIS y cola de conciliación preparados; ejecución pendiente |
| 8. Salida de Elicit | Informe y estudios seleccionados | `primary_studies.csv`, `secondary_studies.csv` y decisiones | Pendiente |
| 9. Análisis descriptivo final | Corpus primario seleccionado | Tablas, resultados y figuras finales | Pendiente |
| 10. Síntesis, PRISMA y manuscrito | Informe Elicit, análisis y decisiones | Síntesis, diagrama, listas y artículo | Pendiente |

No se crean CSV vacíos para etapas pendientes. Cada ledger se crea cuando exista una ejecución real y debe conservar `canonical_id`, responsable, fecha, decisión, evidencia y versión del procedimiento.

La enmienda [`26_enmienda_cribado_mixto_metadatos_texto_completo.md`](metodologia_busqueda/26_enmienda_cribado_mixto_metadatos_texto_completo.md) evita excluir por disponibilidad documental. Los 766 registros se criban primero por título y resumen; solo los candidatos pasan a elegibilidad a texto completo. La extracción y el riesgo de sesgo siguen requiriendo texto completo. El paquete reproducible está en `screening_runs/elicit_metadata_20261013/`.

## Enriquecimiento bibliométrico

`enrich_references.py` consulta Crossref y OpenAlex después de la deduplicación,
usa una caché local y crea una corrida nueva sin modificar `unique_records.csv`.
El notebook `enriquecimiento_referencias.ipynb` permite ejecutar y revisar el
proceso de forma supervisada. Cada corrida contiene:

- `enriched_records.csv`: corpus original más campos bibliométricos.
- `author_metrics.csv`: métricas por autor y publicación.
- `journal_metrics.csv`: métricas por fuente.
- `enrichment_log.csv`: consulta, estado, fecha y uso de caché.
- `unresolved_matches.csv`: registros que requieren revisión.
- `manifest.json`: entrada, hashes, conteos y configuración.

Ejecución mínima desde `analisis_RSL_2/`:

```shell
python enrich_references.py \
  --input ingestion_runs/<run>/unique_records.csv \
  --run-id enrich_YYYYMMDD_<corpus>
```

Defina `CROSSREF_MAILTO` para la identificación ante Crossref y, si está
disponible, `OPENALEX_API_KEY`. Los cuartiles requieren datos anuales de
SCImago y su año explícito. Para recolectarlos desde las fichas públicas por
ISSN, instale Chromium para Playwright una vez y ejecute:

```shell
python -m playwright install chromium
python scrape_scimago.py \
  --input enrichment_runs/<run>/journal_metrics.csv \
  --output-dir scimago_runs/scimago_YYYY_<corpus> \
  --year 2025
```

El recolector abre una sola sesión de navegador y descarga el ranking anual
completo; no visita una página por revista. La conciliación posterior se hace
localmente con pandas por ISSN y genera `scimago_match_log.csv` y
`manifest.json`. También puede recibir una descarga existente mediante
`--raw-csv` y no abrir el navegador. Si SCImago mantiene su comprobación de
navegador, descargue una sola vez el CSV desde `Explore rankings > Download` y
use esa opción. No usa proxies, CAPTCHA ni evasión de
controles. SCImago permite uso no comercial con cita; la fuente y la cita quedan
registradas en el manifiesto. El CSV resultante se integra en una corrida nueva,
sin sobrescribir la anterior:

```shell
python enrich_references.py \
  --input ingestion_runs/<run>/unique_records.csv \
  --run-id enrich_YYYYMMDD_<corpus> \
  --scimago-csv scimago_runs/scimago_2025_<corpus>/scimago_2025.csv \
  --scimago-year 2025
```

Para que el EDA use estas métricas, configure `RSL_ANALYSIS_INPUT` con el
`enriched_records.csv` aprobado. El notebook genera análisis de cobertura,
índice H y cuartiles, pero no los usa para ordenar la elegibilidad ni para
calificar la calidad metodológica.

La sección de métricas API también genera distribuciones y estadísticos de
citas OpenAlex, índices H de autores y fuentes, SJR, estados de acceso abierto,
el cruce acceso abierto-cuartil y correlaciones descriptivas de Spearman. Sus
tablas se guardan como `api_bibliometric_metrics_summary.csv`,
`api_bibliometric_spearman_correlations.csv`, `open_access_status_summary.csv`
y `open_access_by_sjr_quartile.csv`. A diferencia del notebook legado, estas
métricas no se combinan en un ordenamiento de supuesta relevancia.

## Validación

```shell
python render_tesauros.py
python thesaurus_builder.py --check-docs
python -m unittest test_analysis_corpus.py test_audit_full_text_availability.py test_retrieve_openalex_full_text.py test_validate_local_full_text.py test_enrich_references.py test_scrape_scimago.py test_thesaurus_builder.py test_academic_search.py test_ingest_references.py
```

La instalación nominal es `python -m pip install -r requirements.txt`, pero el entorno completo de notebooks aún no es reproducible y requiere dependencias adicionales documentadas en [`ENVIRONMENT.md`](ENVIRONMENT.md). El notebook fue ejecutado de extremo a extremo sobre `v2.2-candidate`; todavía debe repetirse desde un entorno reproducible y, después del cribado, sobre los estudios primarios incluidos.
