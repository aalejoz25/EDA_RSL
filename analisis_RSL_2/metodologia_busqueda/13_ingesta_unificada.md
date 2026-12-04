# Paso 13. Ingesta y unificación bibliográfica

## Fuente ejecutable

`analisis_RSL_2/ingest_references.py` reemplaza la normalización y deduplicación histórica del notebook. No consulta APIs ni depende de métricas dinámicas.

Desde `analisis_RSL_2/`:

Para la ejecución definitiva `v1.9`, no use el descubrimiento general ni mezcle históricos:

```shell
python ingest_references.py \
  --no-historical \
  --export-dir csv/search_exports/definitive/v1.9 \
  --run-id ingest_YYYYMMDD_v19_definitive \
  --no-publish-legacy
```

## Entradas

El flujo incorpora:

- Los cuatro exportes históricos canónicos: `scopus2.csv`, `ieee2.csv`, `wos2.xls` y el BibTeX V2 de ScienceDirect.
- Exportes oficiales nuevos bajo `csv/search_exports/`, identificados por el prefijo de fuente.
- La asociación de cada descarga con `search_run_id` mediante `search_automation/search_export_log.csv`.

No incorpora automáticamente los exportes históricos sin sufijo `2`.

## Transformaciones

1. Conserva cada fila y payload original en `raw_records.csv`.
2. Aplica mapas explícitos por fuente; no usa coincidencia difusa de encabezados.
3. Conserva archivo, hash, fila, fuente, identificador original y corrida.
4. Normaliza DOI, título, primer autor y año sin eliminar ausencias.
5. Agrupa por DOI, identificador de fuente y título-autor-año.
6. Bloquea la unión automática si una clave secundaria contiene DOI válidos distintos.
7. Fusiona campos y conserva todas las fuentes y corridas.
8. Publica `referencias_unificado.csv` con separador `|` para compatibilidad.

## Artefactos por ejecución

Cada directorio `ingestion_runs/<run_id>/` contiene:

- `manifest.json`
- `raw_records.csv`
- `normalized_records.csv`
- `unique_records.csv`
- `deduplication_audit.csv`
- `field_merge_audit.csv`
- `quality_report.csv`
- `dedup_candidates.csv`, cuando existen conflictos
- `referencias_unificado.csv`

La salida publicada solo se reemplaza después de reconciliar todas las filas.

## Ejecución verificada

La corrida definitiva `ingest_20260908_v19_definitive` incorporó exclusivamente los siete archivos oficiales `v1.9` conciliados:

| Métrica | Valor |
|---|---:|
| Archivos ingeridos | 7 |
| Filas originales | 1.501 |
| DOI válidos | 1.480 |
| Registros sin DOI conservados | 21 |
| Filas fusionadas como duplicados | 377 |
| Referencias únicas | 1.124 |

No se generó `dedup_candidates.csv`, porque no hubo conflictos entre DOI válidos para adjudicar. El corpus maestro congelado es `ingestion_runs/ingest_20260908_v19_definitive/unique_records.csv`, SHA-256 `195358871b12a5e7233b2d6cdff2ab7277843e4413447992a9131b0e8c608fa3`.

La corrida `ingest_20260817_v03_complete` incorporó los cuatro insumos históricos y tres exportes IEEE `0.3`. Es una validación técnica del ETL, no el corpus definitivo `v1.9`:

| Métrica | Valor |
|---|---:|
| Archivos ingeridos | 7 |
| Filas originales | 233 |
| DOI válidos | 231 |
| Registros sin DOI conservados | 2 |
| Filas fusionadas como duplicados | 65 |
| Referencias únicas | 168 |

Contribución primaria al CSV compatible: Scopus 50, IEEE 82, Web of Science 11 y ScienceDirect 25. La procedencia completa, incluida la presencia de WoS en grupos cuya fuente primaria es otra, se conserva en `unique_records.csv`.

## Límites actuales

- Scopus todavía exige una cuenta personal para exportar.
- WoS reactiva la verificación humana al enviar mediante Playwright.
- La estrategia compacta por familias `0.5` recuperó resultados en Scopus e IEEE, pero fue supersedida antes de exportarse; ScienceDirect devolvió cero y WoS quedó bloqueada.
- Los tres CSV IEEE `0.3` y el CSV IEEE `1.0` están supersedidos y solo validan el mecanismo de exportación e ingesta.
- Los exportes oficiales completos de la instantánea congelada deben ubicarse bajo `csv/search_exports/definitive/v1.9/` y conservar la base en el nombre. Aquí `definitive` indica que el conjunto exportado está completo, no que todos sus registros sean elegibles ni que la estrategia ya esté aprobada.
- La ingesta aislada deberá usar `--no-historical --export-dir csv/search_exports/definitive/v1.9` para no mezclar pilotos.
- El ingestor admite actualmente Scopus/IEEE CSV, WoS XLS/XLSX y ScienceDirect BibTeX. Si una plataforma entrega otro formato, debe conservarse el original y añadirse un lector probado; no se permite convertirlo manualmente y perder trazabilidad.
- Los campos de H-index, cuartil y otras métricas quedan vacíos en la salida base. El enriquecimiento debe ser una etapa posterior, cacheada y con procedencia.

## Preparación documental y entrega a Elicit

Después de reconciliar la ingesta y deduplicación, `unique_records.csv` será el corpus maestro y `canonical_id` su identificador estable entre análisis, Zotero, PDFs, Elicit y ledgers. `record_id` identifica filas originales y no debe usarse como identificador del registro canónico. El enriquecimiento completa metadatos útiles para localizar y validar los documentos, pero no determina elegibilidad.

Se intentó recuperar y validar legalmente el texto completo de las 766 referencias únicas. Cada intento, PDF, versión, procedencia, licencia, hash y causa de ausencia queda en los logs y el ledger consolidado de `full_text/`. Los registros sin texto completo no se excluyen ni desaparecen: participan en el cribado inicial por título/resumen y conservan su estado documental.

Elicit recibirá primero los títulos, autores y resúmenes de los 766 registros mediante RIS para asistir la clasificación y el cribado. Los registros `include` o `uncertain` pasarán a elegibilidad a texto completo; solo entonces se usarán los PDF validados para extracción y riesgo de sesgo. Sus sugerencias y citas se exportarán y conciliarán con los ledgers; exclusiones, incertidumbres, conflictos y registros no procesados requieren revisión humana. La carga en Elicit no es una categoría PRISMA y no sustituye la decisión de elegibilidad.

La ejecución ya existente de `analisis_referencias_final.ipynb` con etapa `identification` se conserva como línea base del corpus recuperado, no como resultado sustantivo. Tras la elegibilidad se generará `screening/primary_studies.csv` con `canonical_id` y se ejecutará el notebook con `RSL_ANALYSIS_STAGE=included_primary` y `RSL_INCLUDED_IDS=screening/primary_studies.csv`; solo esta ejecución alimentará el análisis final y las figuras de los estudios incluidos.
