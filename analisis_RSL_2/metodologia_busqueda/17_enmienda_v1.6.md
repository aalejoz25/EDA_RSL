# Paso 17. Enmienda de composición nutricional y separación de ramas

## Motivo

La revisión del alcance confirmó que calidad interna se planteó originalmente también desde la composición nutricional. La estrategia `v1.5` solo representaba Brix, sólidos solubles y materia seca, por lo que omitía resultados elegibles sobre macro y micronutrientes. Además, sus pilotos monolíticos alcanzaron 1.638 registros en Scopus y 1.045 en WoS, por encima de la capacidad operativa acordada.

## Decisiones

- Q abarca calidad fisicoquímica y composición nutricional.
- Se incluyen `nutritional quality`, `nutritional composition`, `nutrient content`, macro y micronutrientes, proteínas, carbohidratos, lípidos, vitaminas y minerales.
- Los términos NALT verificados y las expresiones de lenguaje libre quedan diferenciados en `term_provenance.csv`.
- El modelo conceptual no cambia: `T AND M AND P AND H AND ((D AND S) OR Q OR Y)`.
- La ejecución se divide en `severity`, `quality_nutrition` y `yield`; la identificación final será la unión deduplicada por plataforma y entre plataformas.
- Los conteos se reportarán por rama y como total deduplicado. No se sumarán como si fueran registros únicos.

## Efecto

La estrategia pasa de `v1.5` a `v1.6`. Los conteos monolíticos `v1.5` se conservan como pilotos diagnósticos y no se comparan directamente con una rama individual de `v1.6`. Las doce subconsultas deben pilotarse sin filtros antes de aprobar exportes definitivos.

ScienceDirect utiliza tres adaptaciones representativas de hasta ocho operadores cada una. Su rama `quality_nutrition` usa `quality OR nutrition OR Brix`; por tanto, no equivale literalmente al vocabulario expanded y esta diferencia se documenta como limitación.
