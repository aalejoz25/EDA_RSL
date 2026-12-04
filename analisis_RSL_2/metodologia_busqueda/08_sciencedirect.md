# Paso 8. Adaptación a ScienceDirect

## Fuente y salida

La adaptación compacta se define como perfil `core` dentro de `SearchStrategy.profiles`; ScienceDirect no recibe la sintaxis de Scopus ni una reducción automática.

Ecuaciones literales generadas:

- [`ecuaciones_generadas/sciencedirect.md`](ecuaciones_generadas/sciencedirect.md)

Estado: perfil `core` `1.9` ejecutado sin filtros en **Title, abstract, or author-specified keywords**, 301 resultados, corrida `sciencedirect_20260820T023222702972Z_canonical`. La cadena core no cambió frente a `1.7` por su límite de ocho operadores. No se produjo exporte.

## Justificación

En la interfaz avanzada debe elegirse **Title, abstract, or author-specified keywords**. La consulta usa ocho operadores y representa los resultados mediante `disease severity OR quality OR nutrition OR yield`; no equivale literalmente al vocabulario expanded.

ScienceDirect es una plataforma de texto completo de editor y debe reportarse como tal, no como índice bibliográfico multidisciplinar.

## Reglas de ejecución

- Registrar una corrida y su ecuación exacta.
- Dejar vacíos `search_family_id` y `subquery_id`.
- Verificar límites y capacidad real de exportación.
- No usar el campo general de texto completo para intentar imitar título/resumen/palabras clave.

## Adaptación candidata v2.0

La cadena amplia de `v1.9` no se reutiliza en la candidata. `v2.0-candidate` divide severidad, calidad interna/nutricional y rendimiento en nueve subconsultas exhaustivas, cada una con ocho operadores como máximo. Deben ejecutarse y exportarse por separado, conservar `subquery_id`, aplicar `Article type: Research articles` y deduplicarse antes de informar el conteo de ScienceDirect. Las cadenas exactas están en [`ecuaciones_candidatas_v2.0/sciencedirect.md`](ecuaciones_candidatas_v2.0/sciencedirect.md).
