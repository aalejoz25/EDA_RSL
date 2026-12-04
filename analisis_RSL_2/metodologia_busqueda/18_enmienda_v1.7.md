# Paso 18. Reunificación en una consulta por plataforma

## Motivo

La estrategia `v1.6` restituyó correctamente la composición nutricional, pero propuso ejecutar severidad, calidad/nutrición y rendimiento como consultas separadas. Esa división no era necesaria para responder RQ1-RQ5 y habría multiplicado corridas, exportes y duplicados entre ramas.

## Decisión

- Se conserva el modelo `T AND M AND P AND H AND ((D AND S) OR Q OR Y)`.
- `AND` conecta las facetas nucleares y los componentes enfermedad-severidad.
- `OR` conecta los tres resultados porque un estudio es elegible si evalúa al menos uno; exigirlos mediante `AND` cambiaría el alcance a estudios que midan simultáneamente severidad, calidad y rendimiento.
- Cada plataforma recibe una consulta y produce un exporte oficial.
- La pertenencia a severidad, calidad/nutrición, rendimiento o múltiples ramas se codifica durante el cribado y la extracción.

## Efecto

La estrategia pasa de `v1.6` a `v1.7`. `v1.6` no fue pilotada ni exportada y queda como decisión intermedia documentada. Los conteos `v1.5` no se transfieren a `v1.7`; deben repetirse cuatro pilotos sin filtros.

ScienceDirect conserva una adaptación representativa de ocho operadores. Incluye tecnología, modalidad, dominio, predicción y los resultados `disease severity`, `quality`, `nutrition` y `yield`, pero no reproduce literalmente todos los términos de Q. Esta diferencia se documenta como limitación de plataforma.
