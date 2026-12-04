# Paso 25. Enmienda candidata v2.2

## Estado

- Fecha de formulación: 2026-09-14.
- Estado: piloto, exportación, ingesta aislada y análisis de identificación completados; corpus operativo vigente para cribado.
- Antecedente: `v2.1-candidate` produjo 1.444 registros brutos y 1.093 únicos, por encima del intervalo operativo de 700 a 800 registros únicos antes del cribado.
- Decisión: mantener una sola ecuación por base y no aplicar filtros por tipo documental.

## Justificación

La unión de Scopus, IEEE Xplore y Web of Science en `v2.1-candidate` contiene 754 registros únicos. ScienceDirect añadió 339 registros exclusivos porque su adaptación compacta empleó `crop` y los resultados genéricos `severity`, `quality` y `yield`. Estos términos recuperaron estudios de cultivos extensivos, suelo, clima y seguridad alimentaria alejados del alcance hortícola de la revisión.

La reducción no se realizará mediante truncamiento, fechas, idioma, áreas, tipos documentales ni orden de relevancia. Se aumenta prospectivamente la especificidad conceptual de ScienceDirect y se conservan sin cambios las ecuaciones `v2.1-candidate` de las otras tres bases.

## Adaptación de ScienceDirect

```text
"machine learning" AND (imaging OR spectroscopy) AND (horticulture OR fruit OR vegetable) AND ("disease severity" OR "internal quality" OR "yield prediction")
```

La consulta contiene exactamente ocho operadores booleanos. Sustituye `crop` por el dominio `horticulture OR fruit OR vegetable` y exige frases de resultado coherentes con las tres ramas de la pregunta. `disease severity` e `internal quality` incorporan el resultado cuantificado; `yield prediction` incorpora tanto tarea como resultado. La compactación y sus posibles pérdidas por sinónimos alternativos deben reportarse como limitación de la plataforma.

## Criterios de evaluación

1. Ejecutar una sola ecuación por interfaz sin filtros de fecha, idioma, área ni tipo documental.
2. Registrar los cuatro conteos con nuevos `search_run_id` sin sobrescribir `v2.1-candidate`.
3. Si los conteos justifican continuar, exportar a un directorio candidato nuevo y deduplicar de forma aislada.
4. Evaluar el intervalo de 700 a 800 sobre registros únicos, no sobre la suma bruta entre fuentes.

Las ecuaciones exactas se generan desde `thesaurus_builder.py` en [`ecuaciones_candidatas_v2.2/`](ecuaciones_candidatas_v2.2/).

## Resultados del piloto

Las cuatro búsquedas se ejecutaron de forma supervisada el 2026-09-14 sin filtros de fecha, idioma, área ni tipo documental:

| Base | `search_run_id` | Resultados |
|---|---|---:|
| Scopus | `scopus_20260914T160630767944Z_canonical` | 592 |
| IEEE Xplore | `ieee_20260914T160630989373Z_canonical` | 85 |
| Web of Science Core Collection | `wos_20260914T160631201463Z_canonical` | 414 |
| ScienceDirect | `sciencedirect_20260914T160631389119Z_canonical` | 38 |
| **Suma bruta** | | **1.129** |

Scopus, IEEE Xplore y Web of Science reprodujeron los conteos de `v2.1-candidate`, como se esperaba porque sus ecuaciones no cambiaron. ScienceDirect disminuyó de 353 a 38 resultados. La unión previa de las tres bases conservadas contiene 754 registros únicos; por tanto, incluso si los 38 registros de ScienceDirect fueran todos nuevos, el corpus tendría como máximo 792 únicos.

Microsoft SSO se completó manualmente en el perfil persistente; la automatización no interactuó con el reto. ScienceDirect produjo 38 registros tanto en BibTeX como en RIS. El BibTeX canónico de ingesta tiene SHA-256 `75e40fa3c2c44247195658f51fbdb8a357510076b541cc42f390bc77c78faf8d`; el RIS preservado tiene SHA-256 `f15a7e44e86fb1e58ed2dc5cd325dbf01f0a5cf3b11e73264de3d1be2e4c420b`.

## Ingesta y deduplicación

La ejecución aislada se realizó con:

```shell
python ingest_references.py --no-historical \
  --export-dir csv/search_exports/candidate/v2.2 \
  --run-id ingest_20260914_v22_candidate \
  --no-publish-legacy
```

Scopus, IEEE Xplore y Web of Science reutilizaron copias aisladas de los exportes oficiales `v2.1-candidate`, dado que ecuaciones, fecha, conteos y SHA-256 eran idénticos. Esta reutilización se registró explícitamente con estado `reused` en `search_automation/search_export_log.csv`; no se presentó como una nueva descarga.

| Métrica | Resultado |
|---|---:|
| Registros brutos y normalizados | 1.129 |
| Duplicados fusionados | 363 |
| Registros únicos | **766** |
| Registros netos añadidos por ScienceDirect | 12 |
| Títulos ausentes | 0 |
| Años ausentes | 0 |
| DOI ausentes | 19 |
| DOI inválidos | 0 |

El resultado real de 766 registros únicos cumple el intervalo operativo de 700 a 800. `ingestion_runs/ingest_20260914_v22_candidate/unique_records.csv` tiene SHA-256 `4ad21140c1eacbf969089401f980691e69dab95395b8da59365f053dbd20f1af`. La corrida queda seleccionada como corpus operativo para iniciar el cribado; el intervalo describe viabilidad de trabajo y no pertinencia individual ni exhaustividad.
