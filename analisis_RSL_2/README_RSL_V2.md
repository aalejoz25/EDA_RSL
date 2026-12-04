# RSL v2: estado metodológico y trazabilidad

## Propósito

Este documento es la bitácora metodológica viva de la segunda implementación de la revisión sistemática de literatura. Explica, en lenguaje general, qué se ha hecho, qué resultados intermedios existen y qué etapas siguen pendientes. Los comandos, identificadores, huellas digitales y demás detalles de reproducción se conservan en `README.md` y en los manifiestos de cada corrida.

La denominación **RSL v2** identifica el flujo técnico y metodológico desarrollado en `analisis_RSL_2/`. La estrategia `v2.2-candidate` es la instantánea operativa vigente para continuar el proceso; su nombre conserva el sufijo histórico con el que se ejecutaron y trazaron las búsquedas.

Última actualización: **2026-10-13**.

## Estado actual

| Etapa | Estado verificable | Artefacto principal |
|---|---|---|
| Protocolo, alcance y criterios | Formulados; protocolo `1.4` | `metodologia_busqueda/01_alcance_y_preguntas.md` |
| Estrategia `v2.2-candidate` | Piloto y captura completos; seleccionada para continuar el flujo | `metodologia_busqueda/25_enmienda_candidata_v2.2.md` |
| Búsquedas bibliográficas | Ejecutadas en cuatro plataformas el 2026-09-14 | `search_automation/search_log.csv` |
| Exportación | 1.129 registros exportados y trazados | `csv/search_exports/candidate/v2.2/` |
| Ingesta y normalización | Completa | `ingestion_runs/ingest_20260914_v22_candidate/` |
| Deduplicación | Completa; 766 registros únicos | `deduplication_audit.csv` |
| Enriquecimiento Crossref/OpenAlex | Completo para la corrida actual | `enrichment_runs/enrich_20260916_v22_candidate_sjr2025/` |
| SJR y cuartiles SCImago | Ranking 2025 conciliado por ISSN | `scimago_runs/scimago_2025_v22_candidate/` |
| Análisis de identificación | Ejecutado sobre 766 registros; línea base de auditoría | `analysis_runs/enrich_20260916_v22_candidate_sjr2025/identification_20260917_api_metrics/` |
| Recuperación y validación de texto completo | Completada como búsqueda exhaustiva inicial: 622 verificadas, 19 probables y 125 no recuperadas | `full_text/ledger_runs/consolidate_20261009_after_official_plan/` |
| Preparación del cribado por metadatos | Completa: RIS y cola de 766 títulos/resúmenes | `screening_runs/elicit_metadata_20261013/` |
| Clasificación y cribado inicial con Elicit | Preparado, todavía no ejecutado | No existen `screening/screening_decisions.csv` ni informe actual |
| Extracción de variables de los estudios | No iniciada | Sin matriz actual |
| Riesgo de sesgo y síntesis | No iniciados | Sin artefactos actuales |

El análisis ejecutado hasta ahora describe el universo identificado y deduplicado. No representa estudios incluidos y no sustituye decisiones humanas de elegibilidad.

## Alcance de la revisión

El objetivo es sintetizar evidencia empírica sobre métodos de inteligencia artificial basados en imágenes o espectroscopía para:

- Cuantificar severidad de enfermedades.
- Predecir calidad interna, fisicoquímica o nutricional.
- Predecir o estimar rendimiento en cultivos hortícolas y hortofrutícolas.

La relación conceptual de la pregunta principal es:

```text
T AND M AND P AND H AND ((D AND S) OR Q OR Y)
```

| Bloque | Concepto |
|---|---|
| `T` | Inteligencia artificial, aprendizaje automático o profundo |
| `M` | Imágenes, HSI, multiespectral o espectroscopía |
| `P` | Predicción, estimación o cuantificación |
| `H` | Cultivo hortícola, fruta o vegetal |
| `D AND S` | Enfermedad y severidad o área afectada |
| `Q` | Calidad interna, fisicoquímica o nutricional |
| `Y` | Rendimiento |

IoT y fusión multimodal se extraerán como características complementarias. Un estudio exclusivamente IoT sin imágenes ni espectroscopía queda fuera del alcance actual.

## Criterios de elegibilidad previstos

Se incluirán estudios primarios empíricos, artículos o trabajos de congreso en inglés o español, que usen IA con imágenes o espectroscopía y evalúen cuantitativamente al menos una de las tres ramas de resultado.

Se excluirán revisiones, metaanálisis, surveys, estudios bibliométricos, editoriales, protocolos y capítulos sin evidencia primaria. Estos documentos se conservarán separadamente para contexto y búsqueda por referencias o citas. También se excluirán estudios sin evaluación empírica, fuera del dominio hortícola, sin IA, sin imágenes o espectroscopía, o sin vínculo con severidad, calidad interna o rendimiento.

Los criterios completos y sus enmiendas están en `metodologia_busqueda/01_alcance_y_preguntas.md`.

## Diseño de la búsqueda

Los términos se construyeron mediante vocabulario controlado y lenguaje libre. Las fuentes locales vigentes son IEEE Thesaurus y NALT; la estrategia, facetas y ecuaciones se generan desde `thesaurus_builder.py` y se documentan mediante `tesauros.ipynb` y `render_tesauros.py`.

La estrategia `v2.2-candidate` conserva una consulta por plataforma. No se aplicaron filtros de fecha, idioma, área ni tipo documental. ScienceDirect requirió una adaptación de ocho operadores booleanos:

```text
"machine learning" AND (imaging OR spectroscopy) AND
(horticulture OR fruit OR vegetable) AND
("disease severity" OR "internal quality" OR "yield prediction")
```

Las ecuaciones completas por plataforma están en `metodologia_busqueda/ecuaciones_candidatas_v2.2/` y la justificación de la enmienda está en `metodologia_busqueda/25_enmienda_candidata_v2.2.md`.

## Ejecución de búsquedas y exportación

Las cuatro búsquedas se ejecutaron de forma supervisada el **2026-09-14**.

| Plataforma | Registros |
|---|---:|
| Scopus | 592 |
| IEEE Xplore | 85 |
| Web of Science Core Collection | 414 |
| ScienceDirect | 38 |
| **Total bruto** | **1.129** |

En Scopus, IEEE Xplore y Web of Science se comprobó que los archivos conservados de la versión anterior correspondían a la misma búsqueda y no habían cambiado; por ello se reutilizaron sin presentarlos como descargas nuevas. ScienceDirect se exportó en dos formatos y se eligió BibTeX para integrar sus resultados. Los identificadores exactos de búsqueda y exportación están en los registros técnicos.

| Plataforma | Formato ingerido | Archivo lógico |
|---|---|---|
| Scopus | CSV | `scopus_v2.2_candidate_20260914_part-001.csv` |
| IEEE Xplore | CSV | `ieee_v2.2_candidate_20260914_part-001.csv` |
| Web of Science | XLS | `wos_v2.2_candidate_20260914_part-001.xls` |
| ScienceDirect | BibTeX | `sciencedirect_v2.2-candidate_..._part-001.bib` |

Los archivos originales se conservan bajo `csv/search_exports/candidate/v2.2/`. Los datos necesarios para comprobar su origen e integridad están en los registros de búsqueda y en el manifiesto de ingesta.

## Integración y eliminación de duplicados

Los archivos de las cuatro plataformas se reunieron en un solo conjunto. Primero se conservaron los datos originales y su procedencia; después se unificaron nombres de campos y formatos para poder comparar las referencias de manera consistente.

Los duplicados se identificaron principalmente por DOI y por otros identificadores bibliográficos. Cuando estos no estaban disponibles, se compararon título, primer autor y año. Los registros repetidos se fusionaron sin perder la información aportada por cada plataforma, mientras que los registros sin DOI permanecieron en el corpus.

| Métrica | Resultado |
|---|---:|
| Archivos ingeridos | 4 |
| Registros brutos | 1.129 |
| Registros normalizados | 1.129 |
| Duplicados fusionados | 363 |
| Registros únicos | **766** |
| Títulos ausentes | 0 |
| Años ausentes | 0 |
| DOI válidos en registros brutos | 1.110 |
| DOI ausentes en registros brutos | 19 |
| DOI inválidos | 0 |

La contribución primaria después de la fusión fue: Scopus 592, IEEE Xplore 54, Web of Science 108 y ScienceDirect 12. La procedencia secundaria de los grupos fusionados permanece disponible en los archivos de auditoría.

El conjunto resultante está en `ingestion_runs/ingest_20260914_v22_candidate/unique_records.csv`. Su huella digital y los controles detallados están en el manifiesto de la corrida.

## Evidencia del proceso de integración

| Archivo | Función |
|---|---|
| `raw_records.csv` | Referencias tal como fueron recibidas y su procedencia |
| `normalized_records.csv` | Referencias organizadas bajo una estructura común |
| `unique_records.csv` | Conjunto de referencias sin duplicados |
| `deduplication_audit.csv` | Evidencia de cuáles registros se fusionaron y por qué |
| `field_merge_audit.csv` | Evidencia de la información conservada en cada fusión |
| `quality_report.csv` | Resumen de controles y conteos |
| `manifest.json` | Información técnica para reproducir y verificar la corrida |

## Enriquecimiento bibliométrico

Después de eliminar duplicados se consultaron Crossref y OpenAlex para completar información bibliográfica y obtener indicadores descriptivos. Esta etapa creó un archivo nuevo y no alteró el conjunto original de 766 referencias. Los 19 registros sin DOI se conservaron y no fueron descartados.

Los resultados están en `enrichment_runs/enrich_20260916_v22_candidate_sjr2025/`.

| Resultado | Conteo |
|---|---:|
| Registros preservados | 766 |
| Registros con DOI | 747 |
| Crossref `ok` | 702 |
| OpenAlex `ok` | 712 |
| Registros con índice H de autores | 694 |
| Relaciones publicación-autor | 3.634 |
| Relaciones con índice H de autor | 3.633 |
| Fuentes únicas con índice H OpenAlex | 181 |
| Registros con índice H de fuente | 581 |
| Registros con SJR 2025 | 552 |
| Registros con cuartil válido Q1-Q4 | 547 |

Quedaron documentados 83 casos que no pudieron completarse automáticamente: 19 registros sin DOI, 35 DOI no encontrados en OpenAlex y 29 relaciones entre referencias y revistas sin coincidencia en SCImago.

Las métricas bibliométricas son dinámicas y descriptivas. No se usan para decidir inclusión, pertinencia, riesgo de sesgo ni calidad metodológica.

## SJR y cuartiles

Para evitar consultas repetidas, el ranking anual 2025 de SCImago se obtuvo una sola vez mediante acceso autorizado. Luego se compararon localmente las revistas del corpus con ese listado, usando el ISSN como identificador principal.

| Resultado | Conteo |
|---|---:|
| Filas del ranking anual | 32.193 |
| Fuentes OpenAlex evaluadas | 181 |
| Fuentes con ISSN | 166 |
| Fuentes conciliadas por ISSN | 161 |
| Fuentes con cuartil Q1-Q4 | 157 |

La evidencia de esta etapa está en `scimago_runs/scimago_2025_v22_candidate/`, junto con el listado original, las coincidencias encontradas y los casos pendientes.

## Análisis de la fase de identificación

El notebook `analisis_referencias_final.ipynb` se ejecutó sobre las 766 referencias enriquecidas. La ejecución se completó sin errores y sus tablas y figuras están en `analysis_runs/enrich_20260916_v22_candidate_sjr2025/identification_20260917_api_metrics/`.

Los análisis realizados incluyen:

- Cobertura del enriquecimiento.
- Distribuciones y estadísticos de citas, índices H, SJR y cuartiles.
- Estados de acceso abierto y cruce con cuartiles.
- Relaciones descriptivas entre los indicadores recopilados.
- Producción temporal, autores, fuentes, colaboración y leyes bibliométricas.
- Modelado LDA y visualización interactiva.
- Clustering semántico.
- Reconocimiento de entidades nombradas.
- Análisis retórico IMRaD e integración multidimensional.

No se adoptó el ordenamiento histórico de artículos por cuartil e índice H. Ese procedimiento confundía prestigio bibliométrico con relevancia y no corresponde a los criterios de elegibilidad.

## Estado de la recuperación y el cribado

La recuperación documental exhaustiva inicial terminó; el cribado de la RSL v2 todavía no ha producido decisiones. En este momento:

- No existe `screening/screening_decisions.csv`.
- No existen decisiones actuales de inclusión, exclusión o incertidumbre para los 766 registros.
- No se ha clasificado todavía el tipo de evidencia de todo el corpus.
- No se ha ejecutado revisión humana de exclusiones o casos inciertos.
- Hay 622 PDF verificados, 19 probables pendientes de revisión humana y 125 informes no recuperados.
- El RIS de Elicit contiene 766 títulos, autores y resúmenes completos y está listo para importación.
- No existe `screening/primary_studies.csv`.
- No se conocen todavía los números finales de estudios primarios incluidos.

El informe histórico de Elicit en `../articulo_revision/revision_elicit.txt` corresponde a un corpus anterior: registra 113 fuentes cargadas, 101 incluidas o extraídas y 80 usadas en el informe. No contiene una tabla versionada de decisiones y no se transfiere al cribado v2.

## Procedimiento de recuperación y cribado vigente

1. Conservar el ledger documental de las 766 referencias con procedencia, versión, licencia, ruta, SHA-256 y causa de ausencia.
2. Importar en Elicit `screening_runs/elicit_metadata_20261013/elicit_title_abstract_import.ris`, que contiene los 766 títulos, autores y resúmenes.
3. Clasificar tipo de evidencia y cribar título/resumen con decisiones `include`, `exclude` o `uncertain`, sin imponer un top-N y con revisión humana.
4. Reconciliar por `canonical_id` las recomendaciones exportadas y crear `screening/screening_decisions.csv` solo a partir de decisiones reales.
5. Llevar todos los registros `include` y `uncertain` a elegibilidad a texto completo. Usar los PDF `verified`, revisar los `probable` y continuar búsqueda dirigida para candidatos entre los 125 no recuperados.
6. Registrar los candidatos que sigan sin texto como `report_not_retrieved`; la falta de PDF no constituye exclusión temática.
7. Confirmar estudios primarios, evidencia secundaria y exclusiones con razones específicas en `full_text_decisions.csv`.
8. Ejecutar extracción y riesgo de sesgo únicamente sobre estudios primarios confirmados a texto completo; verificar manualmente las respuestas y citas de Elicit.
9. Conservar configuración, exportes, informe disponible y SHA-256; materializar `primary_studies.csv`, `secondary_studies.csv`, `extraction_matrix.csv` y `risk_of_bias.csv`.
10. Ejecutar `analysis_corpus.py` y `analisis_referencias_final.ipynb` con etapa `included_primary`, elaborar la síntesis y generar PRISMA desde los ledgers.

Elicit asiste dos fases diferenciadas: cribado por título/resumen de todo el corpus y análisis de texto completo de los candidatos disponibles. El investigador parametriza, supervisa y conserva la decisión final. Elicit no ejecuta el análisis descriptivo Python, no debe imponer un top-N y su informe no sustituye los ledgers. Los metadatos permiten cribar, pero no sustentan extracción, riesgo de sesgo ni conclusiones atribuidas al texto completo.

## Conteos disponibles para PRISMA

Están disponibles conteos de identificación, deduplicación y cobertura documental previa al cribado. No debe completarse todavía el resto del diagrama PRISMA: las 766 búsquedas documentales anticipadas no se contabilizan como informes buscados después del cribado hasta conocer qué registros pasan esa fase.

| Concepto | Estado o conteo |
|---|---:|
| Registros identificados en bases | 1.129 |
| Duplicados fusionados antes del cribado | 363 |
| Registros únicos disponibles para cribado | 766 |
| Registros cribados | No ejecutado |
| Registros excluidos por título/resumen | No disponible |
| Cobertura documental previa al cribado | 622 verificados, 19 probables, 125 no recuperados |
| Informes buscados después del cribado | Pendiente de las decisiones `include`/`uncertain` |
| Informes no recuperados para elegibilidad | Pendiente de la población candidata |
| Informes evaluados a texto completo | No ejecutado |
| Estudios primarios incluidos | No disponible |

Los conteos definitivos deberán calcularse a partir de los registros de decisiones, no escribirse manualmente en el manuscrito.

## Cadena de trazabilidad vigente

```text
búsquedas por plataforma
  -> archivos originales
  -> referencias organizadas y sin duplicados
  -> información bibliográfica complementaria
  -> análisis descriptivo de identificación como línea base
  -> recuperación documental inicial: 622 verificados, 19 probables, 125 no recuperados
  -> [etapa actual] cribado de 766 títulos/resúmenes en Elicit con supervisión humana
  -> [pendiente] elegibilidad a texto completo de incluidos/inciertos
  -> [pendiente] extracción y riesgo de sesgo de estudios primarios confirmados
  -> [pendiente] informe PDF y corpus primario/secundario resultante
  -> [pendiente] análisis descriptivo Python del corpus primario
  -> [pendiente] síntesis y manuscrito desde el informe; PRISMA desde ledgers
```

## Próximos pasos

- Importar en Elicit el RIS de 766 títulos/resúmenes y registrar la configuración de la ejecución.
- Configurar la clasificación de tipo de estudio y los criterios de pertinencia para decisiones `include`, `exclude` o `uncertain`.
- Exportar y reconciliar todas las recomendaciones con `canonical_id`; revisar exclusiones e incertidumbres.
- Revisar los 19 PDF `probable` que correspondan a candidatos y continuar recuperación dirigida solo para candidatos entre los 125 faltantes.
- Evaluar a texto completo todos los incluidos/inciertos y registrar exclusiones con una razón específica.
- Conservar el informe PDF final de Elicit y su manifiesto de ejecución.
- Crear los ledgers cuando comiencen las decisiones reales.
- Mantener evidencia secundaria separada de los estudios primarios.
- Derivar los conteos PRISMA desde los registros de decisiones.

## Reglas para actualizar este documento

- Actualizar la fecha y la tabla de estado cuando finalice una etapa real.
- Añadir conteos solo cuando exista un archivo o manifiesto que los sustente.
- No marcar cribado, elegibilidad o extracción como completos por haber ejecutado el EDA.
- No reemplazar una corrida previa; crear una nueva y registrar su ubicación, fecha y huella digital.
- Registrar cambios de alcance o búsqueda como enmiendas prospectivas.
- Mantener separados registros, reportes y estudios.
- Añadir cada cambio a la bitácora siguiente.

## Bitácora de cambios

| Fecha | Versión del documento | Cambio |
|---|---|---|
| 2026-10-13 | 0.8 | Recuperación documental actualizada a 622 verificadas, 19 probables y 125 no recuperadas; se adopta cribado inicial de 766 títulos/resúmenes y elegibilidad posterior a texto completo. |
| 2026-09-22 | 0.7 | Auditoría local en seco de rutas documentales para las 766 referencias; identifica 290 candidatos con enlace PDF y tres registros sin ruta local. |
| 2026-09-21 | 0.6 | Cribado, elegibilidad, separación, extracción y preguntas de riesgo de sesgo se consolidan como una única ejecución integral en Elicit. |
| 2026-09-21 | 0.5 | El informe PDF de Elicit se incorpora como insumo central de síntesis y manuscrito; PRISMA se deriva de su reconciliación con ledgers por registro. |
| 2026-09-21 | 0.4 | Recuperación de textos completos antes de Elicit; clasificación de tipo, cribado y extracción asistida preceden al análisis final del corpus primario. |
| 2026-09-21 | 0.3 | Selección de `v2.2-candidate` como corpus operativo y avance del flujo al inicio del cribado. |
| 2026-09-17 | 0.2 | Simplificación de la descripción del procedimiento; los detalles técnicos quedan remitidos a la guía de reproducción y a los manifiestos. |
| 2026-09-17 | 0.1 | Creación del estado vivo; documenta protocolo, `v2.2-candidate`, 1.129 registros brutos, 766 únicos, enriquecimiento, SCImago 2025, EDA de identificación y ausencia de cribado actual. |
