# Enmienda de cribado mixto por metadatos y texto completo

Fecha: 2026-10-13.

## Justificación

Después de intentar recuperar legalmente el texto completo de los 766 registros únicos, el ledger vigente conserva 622 PDF verificados, 19 probables pendientes de revisión humana y 125 informes no recuperados. Las rutas abiertas, repositorios, editoriales y accesos institucionales disponibles fueron auditados sin evadir paywalls, autenticación, CAPTCHA ni límites. Exigir PDF antes del cribado eliminaría de forma no científica el 16,3 % del corpus y produciría sesgo por disponibilidad.

Esta enmienda cambia el soporte documental del cribado, no la pregunta, los criterios de elegibilidad ni la unidad de inclusión. Se adopta antes de observar decisiones de elegibilidad del corpus vigente.

## Flujo en dos fases

1. Los 766 registros se criban por título y resumen. Elicit puede asistir la clasificación después de importar el archivo RIS, pero la decisión final requiere supervisión humana. Las decisiones permitidas son `include`, `exclude` y `uncertain`, con una razón estandarizada y trazabilidad a `canonical_id`.
2. Los registros `include` o `uncertain` pasan a evaluación de texto completo. Se usan automáticamente solo PDF `verified`; los `probable` requieren confirmación humana. Para los candidatos sin PDF se continúa la búsqueda mediante biblioteca, préstamo interbibliotecario o autores. Si el informe no se recupera, se registra como `report_not_retrieved`, no como exclusión por contenido.

La extracción, el riesgo de sesgo y la síntesis se realizan únicamente con estudios cuya elegibilidad se confirme a texto completo. El resumen no se usa para inferir datasets, particiones, métricas, validación externa ni otros datos ausentes.

## Uso de Elicit

La documentación oficial de Elicit permite importar archivos RIS y BIB con títulos, autores y resúmenes para cribado y extracción basada en esos campos: <https://support.elicit.com/en/articles/14744236-upload-paper-titles-abstracts-ris-and-bib-files>. El paquete de importación contiene los 766 registros y una tabla local de conciliación. Como Elicit solo lee título, autores y resumen desde RIS/BIB, `canonical_id`, estado documental y decisiones se reconcilian fuera de la plataforma.

Elicit no impone el criterio de inclusión, no elimina registros por puntuación y no limita la síntesis a un top-N. Se deben exportar sus recomendaciones y conservar configuración, fecha, preguntas, versión disponible y verificación humana.

## Reglas PRISMA

- Los 766 registros cuentan como cribados solo cuando exista una decisión registrada para cada uno.
- Los 125 sin PDF no cuentan como excluidos durante el cribado inicial.
- Los informes buscados y no recuperados se reportan por separado.
- Las exclusiones a texto completo requieren una razón basada en el documento evaluado.
- Los conteos se derivan de los ledgers, no del informe narrativo de Elicit.

## Artefactos

- `screening_runs/elicit_metadata_20261013/elicit_title_abstract_import.ris`: títulos, autores y resúmenes para importar.
- `screening_runs/elicit_metadata_20261013/elicit_metadata_screening_queue.csv`: conciliación local de los 766 registros con su estado documental.
- `screening_decisions.csv`: se creará después de una ejecución real y revisión humana; no se crea vacío.
- `full_text_decisions.csv`: se creará durante la evaluación de texto completo; no se crea vacío.
