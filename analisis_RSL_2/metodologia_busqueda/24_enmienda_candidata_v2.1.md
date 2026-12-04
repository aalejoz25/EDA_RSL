# Paso 24. Enmienda candidata v2.1

## Estado

- Fecha de formulación: 2026-09-14.
- Estado: exportación e ingesta ejecutadas; supersedida por `v2.2-candidate`.
- Antecedentes: `v1.9` permanece congelada y `v2.0-candidate` conserva sus conteos piloto.
- Decisión: evaluar una sola ecuación por base de datos, sin filtros por tipo de producción académica.

## Cambio metodológico

La ecuación conceptual se mantiene:

```text
T AND M AND P AND H AND ((D AND S) OR Q OR Y)
```

Scopus, Web of Science e IEEE Xplore conservan las adaptaciones conceptuales de `v2.0-candidate`, pero se retiran `DOCTYPE`, `DT` y los filtros de interfaz por tipo documental. Los tipos de publicación se clasificarán durante el cribado y no durante la identificación.

ScienceDirect admite como máximo ocho operadores booleanos. Para ejecutar una sola ecuación se adopta prospectivamente esta forma compacta:

```text
("machine learning" AND (imaging OR spectroscopy) AND crop AND (prediction OR quantification) AND (severity OR quality OR yield))
```

La consulta contiene exactamente ocho operadores. `severity`, `quality` y `yield` representan las tres ramas de resultado, pero son términos más amplios que las expresiones de las otras plataformas. `machine learning` y `crop` actúan como términos paraguas para conservar espacio booleano. La delimitación específica a cultivos hortícolas se completa durante el cribado. Esta adaptación amplió excesivamente el conjunto de ScienceDirect y motivó la enmienda `v2.2-candidate`.

Las cuatro ecuaciones exactas se generan desde `thesaurus_builder.py` en [`ecuaciones_candidatas_v2.1/`](ecuaciones_candidatas_v2.1/). Su generación no demuestra ejecución.

## Evaluación requerida

1. Ejecutar una sola ecuación en cada interfaz sin filtros de fecha, idioma, área ni tipo documental.
2. Registrar ecuación, fecha y conteo por base sin sobrescribir corridas anteriores.
3. Exportar los cuatro conjuntos y deduplicarlos globalmente. **Completado.**
4. Comparar conteos y cobertura relativa con `v1.9` y `v2.0-candidate`.

## Piloto de conteos

Las cuatro interfaces aceptaron el 2026-09-14 una sola ecuación sin filtros de fecha, idioma, área ni tipo documental:

| Fuente | Resultados |
|---|---:|
| Scopus | 592 |
| IEEE Xplore | 85 |
| Web of Science Core Collection | 414 |
| ScienceDirect | 353 |
| **Total bruto entre fuentes** | **1.444** |

La primera adaptación compacta de ScienceDirect empleó `horticulture` y recuperó solo 14 resultados. Se rechazó antes de fijar la candidata porque exigir ese término literal redujo excesivamente la sensibilidad. Su sustitución prospectiva por el término paraguas `crop` recuperó 353 resultados con el mismo número de operadores. El cambio amplía el dominio y exige excluir cultivos no hortícolas durante el cribado.

## Exportación e ingesta candidata

Los cuatro conjuntos se exportaron el 2026-09-14 bajo `csv/search_exports/candidate/v2.1/`. Scopus entregó un CSV de 592 filas y 45 columnas; IEEE Xplore, un CSV de 85 filas y 28 columnas; Web of Science, un Excel de 414 filas y 72 columnas con contenido `Full Record`; y ScienceDirect, cuatro lotes de 100, 100, 100 y 53 registros. Para ScienceDirect se conservaron tanto los RIS originales como los BibTeX oficiales equivalentes; la ingesta utiliza BibTeX porque es el formato canónico admitido por `ingest_references.py`. Cada archivo, rango, tamaño y SHA-256 quedó vinculado con su `search_run_id` en `search_automation/search_export_log.csv`.

La ejecución aislada fue:

```bash
python ingest_references.py \
  --no-historical \
  --export-dir csv/search_exports/candidate/v2.1 \
  --run-id ingest_20260914_v21_candidate \
  --no-publish-legacy
```

El manifiesto auditable quedó en `ingestion_runs/ingest_20260914_v21_candidate/manifest.json`. La ingesta procesó 1.444 registros, fusionó 351 duplicados y produjo **1.093 registros únicos**. El control de calidad registró cero títulos ausentes, cero años ausentes, 19 DOI ausentes y cero DOI inválidos.

| Combinación de fuentes en el registro único | Registros |
|---|---:|
| ScienceDirect | 339 |
| Scopus + Web of Science | 289 |
| Scopus | 261 |
| Web of Science | 108 |
| IEEE Xplore | 53 |
| Scopus + IEEE Xplore | 26 |
| Scopus + Web of Science + ScienceDirect | 11 |
| Scopus + IEEE Xplore + Web of Science | 5 |
| IEEE Xplore + Web of Science | 1 |

Una comparación determinista mediante los `canonical_id` producidos por la misma versión de deduplicación encontró 998 registros compartidos con el corpus congelado `v1.9`, 126 presentes solo en `v1.9` y 95 presentes solo en `v2.1-candidate`. Esta comparación describe cobertura relativa; los 126 registros ausentes deben revisarse humanamente para determinar su pertinencia.

El corpus de 1.093 registros únicos se conserva como una corrida reproducible, pero la estrategia quedó supersedida por `v2.2-candidate`, que refinó la adaptación de ScienceDirect.
