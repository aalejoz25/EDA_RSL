# Paso 22. Búsqueda y exportes definitivos v1.9

## Propósito y alcance

Este documento registra cómo se obtuvieron las referencias de Scopus, IEEE Xplore, Web of Science Core Collection y ScienceDirect para la instantánea definitiva de identificación `v1.9`. Conserva las ecuaciones exactas, fechas, ausencia de filtros, conteos informados por cada plataforma, opciones de exportación y ubicación de los archivos originales. Está preparado como fuente para redactar los métodos y resultados de identificación del artículo de revisión.

La estrategia `v1.9` fue formulada el 2026-08-20 y se mantuvo sin cambios durante la captura definitiva. Las búsquedas se realizaron mediante acceso institucional de la Universidad Distrital Francisco José de Caldas. Cuando la plataforma exigió autenticación o verificación, esta se resolvió manualmente; la automatización supervisada no eludió SSO, MFA, CAPTCHA ni límites de descarga.

No se aplicaron filtros de fecha, idioma, tipo documental ni área temática. En consecuencia, los conteos corresponden a todo el periodo cubierto por cada fuente hasta la fecha de ejecución. La duración del cultivo, el carácter primario del estudio y los demás criterios de elegibilidad se evaluarán durante el cribado, no mediante filtros bibliográficos.

## Resumen de la captura

| Fuente o base | Plataforma e interfaz | Fecha definitiva | Campo de búsqueda | Registros | Formato oficial | Partes |
|---|---|---:|---|---:|---|---:|
| Scopus | Scopus Advanced Search | 2026-09-08 | `TITLE-ABS-KEY` | 653 | CSV, todos los campos disponibles | 1 |
| IEEE Xplore | IEEE Xplore Command Search | 2026-08-20 | `All Metadata` | 89 | CSV, todos los campos disponibles | 1 |
| Web of Science Core Collection | Web of Science Advanced Search | 2026-09-08 | `TS` (Topic) | 449 | Excel `.xls`, `Full Record` | 1 |
| ScienceDirect | ScienceDirect Advanced Search | 2026-09-08 | Title, abstract or author-specified keywords | 310 | BibTeX | 4 |
| **Total antes de deduplicar** |  |  |  | **1.501** |  | **7 archivos** |

Los conteos piloto del 2026-08-20 fueron 636 en Scopus, 89 en IEEE Xplore, 445 en Web of Science y 301 en ScienceDirect. La captura definitiva repitió la búsqueda completa, sin forzar los conteos anteriores. Los aumentos de 17 registros en Scopus, 4 en Web of Science y 9 en ScienceDirect se atribuyen a la actualización de las bases entre ambas fechas. Esto debe describirse como una diferencia temporal de indexación, no como un cambio de ecuación.

## Scopus

### Ecuación ejecutada

```text
TITLE-ABS-KEY(("artificial intellig*" OR "machine learn*" OR "deep learn*") AND (imag* OR hyperspectral* OR multispectral* OR spectroscop*) AND (predict* OR quantif*) AND (horticultur* OR fruit* OR vegetable*) AND (((diseas* OR pathogen* OR infect*) AND (sever* OR "disease index" OR "lesion area" OR "affected area")) OR ("internal quality" OR "nutritional quality" OR "nutritional composition" OR "nutrient content" OR "macronutrient content" OR "micronutrient content" OR "protein content" OR "carbohydrate content" OR "lipid content" OR "vitamin content" OR "mineral content" OR Brix OR "soluble solid*" OR "dry matter") OR ("yield predic*" OR "yield estimat*")))
```

### Procedimiento de obtención

1. Se abrió `Scopus Advanced Search` mediante el acceso institucional.
2. Se pegó la ecuación completa en el editor de búsqueda avanzada y se ejecutó sin filtros adicionales.
3. La plataforma informó 653 documentos.
4. Se seleccionó el conjunto completo y se eligió `Export` > `CSV` con todos los campos bibliográficos disponibles, 45 campos en esta exportación.
5. La interfaz informó que el CSV había sido generado. El proxy institucional bloqueó la recuperación del objeto desde la página por CORS, por lo que se descargó el mismo archivo oficial desde la URL firmada temporal emitida por Scopus, sin reconstruir ni transformar el contenido.
6. Se verificaron 653 registros y se calculó su SHA-256.

Archivo:

`csv/search_exports/definitive/v1.9/scopus_v1.9_canonical_scopus_20260908T182818Z_canonical_part-001.csv`

SHA-256: `a283266bf0e104affe34f1a7b4f0eb00f7a5411937be89e7897a4b4a56997251`.

Corrida: `scopus_20260908T182116Z_canonical`.

## IEEE Xplore

### Ecuación ejecutada

```text
(("All Metadata":"artificial intelligence" OR "All Metadata":"machine learning" OR "All Metadata":"deep learning") AND ("All Metadata":imaging OR "All Metadata":spectroscopy OR "All Metadata":hyperspectral OR "All Metadata":multispectral) AND ("All Metadata":prediction OR "All Metadata":quantification) AND ("All Metadata":horticulture OR "All Metadata":fruit OR "All Metadata":vegetable) AND (("All Metadata":disease AND ("All Metadata":severity OR "All Metadata":"disease index" OR "All Metadata":"lesion area" OR "All Metadata":"affected area")) OR ("All Metadata":"internal quality" OR "All Metadata":"nutritional quality" OR "All Metadata":"nutritional composition" OR "All Metadata":"nutrient content" OR "All Metadata":"macronutrient content" OR "All Metadata":"micronutrient content" OR "All Metadata":"protein content" OR "All Metadata":"carbohydrate content" OR "All Metadata":"lipid content" OR "All Metadata":"vitamin content" OR "All Metadata":"mineral content" OR "All Metadata":Brix OR "All Metadata":"soluble solids" OR "All Metadata":"dry matter") OR ("All Metadata":"yield prediction" OR "All Metadata":"yield estimation")))
```

IEEE recibió formas exactas sin truncamiento porque Command Search limita los comodines. Esta adaptación corresponde al perfil `standard` de la misma estrategia conceptual.

### Procedimiento de obtención

1. Se abrió `IEEE Xplore Command Search` mediante el acceso institucional.
2. Se pegó la ecuación con el prefijo `All Metadata` aplicado a cada término y se ejecutó sin filtros adicionales.
3. La plataforma informó 89 resultados.
4. Se exportaron los 89 resultados a CSV con todos los campos disponibles.
5. Se verificó la correspondencia 89/89 y se calculó el SHA-256.

Archivo:

`csv/search_exports/definitive/v1.9/ieee_v1.9_canonical_ieee_20260820T030442387304Z_canonical_part-001.csv`

SHA-256: `6a548d759126f6845887c51d8644999a3e4bcb989c7c388230550717f3fb9af3`.

Corrida: `ieee_20260820T030442387304Z_canonical`.

## Web of Science Core Collection

### Ecuación ejecutada

```text
TS=(("artificial intellig*" OR "machine learn*" OR "deep learn*") AND (imag* OR hyperspectral* OR multispectral* OR spectroscop*) AND (predict* OR quantif*) AND (horticultur* OR fruit* OR vegetable*) AND (((diseas* OR pathogen* OR infect*) AND (sever* OR "disease index" OR "lesion area" OR "affected area")) OR ("internal quality" OR "nutritional quality" OR "nutritional composition" OR "nutrient content" OR "macronutrient content" OR "micronutrient content" OR "protein content" OR "carbohydrate content" OR "lipid content" OR "vitamin content" OR "mineral content" OR Brix OR "soluble solid*" OR "dry matter") OR ("yield predic*" OR "yield estimat*")))
```

### Procedimiento de obtención

1. Se abrió `Web of Science Core Collection` > `Advanced Search` mediante el acceso institucional.
2. Se pegó la ecuación completa con la etiqueta de campo `TS=` y se ejecutó sin filtros adicionales.
3. La plataforma informó 449 resultados.
4. En la exportación se indicó el rango completo 1-449, formato Excel y contenido `Full Record`.
5. Web of Science entregó el archivo oficial con el nombre `savedrecs.xls`; se conservó su formato `.xls` sin conversión manual.
6. Se verificaron 449 filas y 72 columnas y se calculó el SHA-256.

Archivo:

`csv/search_exports/definitive/v1.9/wos_v1.9_canonical_wos_20260908T184307Z_canonical_part-001.xls`

SHA-256: `8a4da81e8358a431c06f97cef720da09aff77c9f1eb0a8597624e4a35a9f7801`.

Corrida: `wos_20260908T183723Z_canonical`.

## ScienceDirect

### Ecuación ejecutada

```text
("machine learning" AND (imaging OR spectroscopy) AND crop AND prediction AND ("disease severity" OR quality OR nutrition OR yield))
```

La ecuación se ejecutó en el campo `Title, abstract or author-specified keywords`. ScienceDirect limita la consulta a ocho operadores booleanos; por ello recibió el perfil `core`, con `machine learning`, `crop` y términos de resultado representativos. Esta adaptación no es literalmente equivalente a los perfiles de Scopus, IEEE o Web of Science y debe declararse como limitación de la búsqueda.

### Procedimiento de obtención

1. Se abrió `ScienceDirect Advanced Search` mediante el acceso institucional.
2. Se pegó la ecuación en `Title, abstract or author-specified keywords` y se ejecutó sin filtros adicionales.
3. La plataforma informó 310 resultados.
4. Se configuró la visualización en 100 resultados por página. Como ScienceDirect solo seleccionó los registros visibles, se repitió la selección y la opción `Export` > `Export citation to BibTeX` en cada página.
5. Se exportaron los rangos 1-100, 101-200, 201-300 y 301-310 en cuatro archivos oficiales.
6. Se contaron 100, 100, 100 y 10 entradas BibTeX, respectivamente, para una conciliación total de 310/310.

Archivos y SHA-256:

| Rango | Archivo | SHA-256 |
|---:|---|---|
| 1-100 | `sciencedirect_v1.9_canonical_sciencedirect_20260908T185017Z_canonical_part-001.bib` | `249c096f6af5df285a71cebfdcac928e23504dd7eccea9da12f3c3302da4dceb` |
| 101-200 | `sciencedirect_v1.9_canonical_sciencedirect_20260908T185017Z_canonical_part-002.bib` | `5f65869c1c9d9905542834daae121e587b9b7a9a172b9f80511d76798e109a6a` |
| 201-300 | `sciencedirect_v1.9_canonical_sciencedirect_20260908T185017Z_canonical_part-003.bib` | `3bbaa22d828bac3b0c53a86c193018a7f71868aef2e735adf041e6c2f21387b6` |
| 301-310 | `sciencedirect_v1.9_canonical_sciencedirect_20260908T185017Z_canonical_part-004.bib` | `70bbbddb6bf911129469be3838a781e16808be13712c8007c951e26c5ed0cbe4` |

Todos se encuentran bajo `csv/search_exports/definitive/v1.9/`.

Corrida: `sciencedirect_20260908T184900Z_canonical`.

## Consolidación y deduplicación

Los siete archivos oficiales se procesaron de forma aislada, sin incorporar exportes históricos ni pilotos:

```shell
python ingest_references.py \
  --no-historical \
  --export-dir csv/search_exports/definitive/v1.9 \
  --run-id ingest_20260908_v19_definitive \
  --no-publish-legacy
```

La ingesta produjo 1.501 registros normalizados y 1.124 referencias únicas después de fusionar 377 duplicados. Se conservaron 21 registros sin DOI y no se presentaron conflictos de deduplicación ni de fusión pendientes. El corpus maestro es:

`ingestion_runs/ingest_20260908_v19_definitive/unique_records.csv`

SHA-256: `195358871b12a5e7233b2d6cdff2ab7277843e4413447992a9131b0e8c608fa3`.

Estos 1.124 registros representan el corpus identificado y deduplicado, no el número de estudios incluidos. Los conteos de cribado, elegibilidad e inclusión deberán derivarse posteriormente de los ledgers correspondientes.

## Texto base para el artículo

> Se realizaron búsquedas en Scopus, IEEE Xplore, Web of Science Core Collection y ScienceDirect mediante el acceso institucional de la Universidad Distrital Francisco José de Caldas. La estrategia v1.9 se adaptó a la sintaxis y capacidad de cada plataforma y se ejecutó sin restricciones de fecha, idioma, tipo documental ni área temática. IEEE Xplore se consultó el 20 de agosto de 2026, mientras que Scopus, Web of Science y ScienceDirect se actualizaron mediante una búsqueda completa el 8 de septiembre de 2026. Se identificaron 653 registros en Scopus, 89 en IEEE Xplore, 449 en Web of Science y 310 en ScienceDirect, para un total de 1.501 registros antes de la deduplicación. Los metadatos se exportaron en CSV para Scopus e IEEE Xplore, Excel con contenido Full Record para Web of Science y BibTeX en cuatro lotes para ScienceDirect. La normalización y deduplicación deterministas fusionaron 377 registros duplicados y conservaron 1.124 referencias únicas para el cribado.

Este párrafo debe complementarse en el manuscrito con las fechas de cobertura de las bases, el proceso de cribado, los revisores, las razones de exclusión y los conteos PRISMA derivados de los ledgers. No debe afirmarse cumplimiento de PRISMA 2020 o PRISMA-S hasta completar y verificar sus listas de comprobación.

## Trazabilidad

- Ecuaciones generadas: `metodologia_busqueda/ecuaciones_generadas/`.
- Ejecuciones exactas y conteos: `search_automation/search_log.csv`.
- Partes, rangos, formatos, tamaños y hashes: `search_automation/search_export_log.csv`.
- Exportes originales: `csv/search_exports/definitive/v1.9/`.
- Manifiesto de ingesta: `ingestion_runs/ingest_20260908_v19_definitive/manifest.json`.
- Auditoría de deduplicación: `ingestion_runs/ingest_20260908_v19_definitive/deduplication_audit.csv`.
