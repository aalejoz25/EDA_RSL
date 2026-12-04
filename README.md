# EDA_RSL

Repositorio de una revisión sistemática de literatura sobre inteligencia artificial y datos visuales o espectrales para estudiar enfermedades, severidad, calidad interna y rendimiento en cultivos hortícolas. Su producto final es un artículo de revisión preparado para publicación en una revista MDPI.

## Organización

| Ruta | Función |
|---|---|
| `anteproyecto/` | Documentos académicos de contexto; no son el protocolo ni validan la búsqueda |
| `analisis_RSL_2/` | Flujo canónico vigente desde la estrategia de búsqueda hasta el traspaso al artículo |
| `analisis_RSL/` | Legado, entradas históricas, resultados incompatibles y artefactos de ejecución archivados |
| `articulo_revision/` | Manuscrito MDPI, figuras y registro histórico de Elicit |
| `referencias/` | Bibliografías usadas por el manuscrito y el gestor bibliográfico |

El flujo ejecutable se inicia desde `analisis_RSL_2/`. Su [`README.md`](analisis_RSL_2/README.md) define las etapas, entradas inmutables, auditorías y criterios de avance. `analisis_RSL/` no debe usarse para nuevas ejecuciones.

## Estado

- Protocolo de la RSL: autónomo `v1.4`, no registrado externamente; el anteproyecto queda como contexto.
- Estrategia de búsqueda vigente: `v2.2-candidate`, ejecutada en las cuatro plataformas y seleccionada como instantánea operativa para continuar el flujo.
- Exportes completos `v2.2-candidate`: Scopus 592, IEEE 85, Web of Science 414 y ScienceDirect 38; 1.129 registros en total.
- Corpus operativo: 766 referencias únicas en `analisis_RSL_2/ingestion_runs/ingest_20260914_v22_candidate/unique_records.csv`.
- Análisis: `analisis_referencias_final.ipynb` ya describió el corpus identificado y volverá a ejecutarse sobre los estudios primarios incluidos, identificando explícitamente cada población.
- Cribado previo: documentado solo por el informe histórico de Elicit; no existe un ledger versionado de decisiones individuales para el corpus vigente.
- Recuperación documental inicial: 622 referencias verificadas, 19 probables y 125 no recuperadas, consolidadas en `analisis_RSL_2/full_text/ledger_runs/consolidate_20261009_after_official_plan/`.
- Etapa actual: cribado asistido por Elicit de los 766 títulos y resúmenes, con supervisión humana. Los incluidos o inciertos pasarán a elegibilidad a texto completo; la extracción y el riesgo de sesgo no se realizarán desde metadatos.
- Producto final: manuscrito de revisión MDPI en desarrollo; debe actualizarse con el corpus operativo y los conteos PRISMA auditables.

No se deben mezclar pilotos, corpus históricos ni instantáneas de tópicos. Las decisiones metodológicas y limitaciones están documentadas en `analisis_RSL_2/metodologia_busqueda/`.

## Alcance de esta rama

Aquí se versionan el método, los scripts, las pruebas, los notebooks sin salidas y el borrador en LaTeX. Los corpus de trabajo, vocabularios de terceros, exportes, registros de ejecución, PDFs y ajustes locales de acceso señalados en la documentación permanecen en el entorno de investigación. El flujo completo requiere esas entradas locales; esta rama no distribuye copias de los artículos ni reemplaza el historial local.
