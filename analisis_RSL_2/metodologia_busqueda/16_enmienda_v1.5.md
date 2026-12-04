# Paso 16. Enmienda derivada de la validación IEEE

## Motivo

La revisión humana de 25 registros IEEE `v1.4` evidenció dos discrepancias entre elegibilidad y búsqueda:

1. El protocolo admite ahora detección y conteo cuando son precursores explícitos de severidad, calidad interna o rendimiento, pero el bloque P solo buscaba predicción o cuantificación.
2. PLSR y quimiometría supervisada se consideran analítica predictiva elegible sobre datos espectrales, pero el bloque T solo buscaba AI/ML/DL.

Estas decisiones se tomaron después de observar la muestra. No se aplican retroactivamente como si hubieran sido prospectivas: se registran como enmienda y requieren una nueva versión de estrategia.

## Decisiones de alcance

- Se mantienen cultivos hortícolas y hortofrutícolas; café, agarwood y otros cultivos forestales o de plantación permanecen fuera.
- Un estudio multimódulo satisface M si utiliza imágenes o espectroscopía en al menos un módulo y evalúa una rama objetivo.
- La ausencia de modalidad en título/resumen se clasifica `uncertain`, no se presume inclusión.
- PLSR/quimiometría supervisada aplicada a predicción espectral es elegible aunque el resumen no use las etiquetas AI/ML/DL.
- Detección o conteo solo son elegibles cuando están vinculados explícitamente con severidad, calidad interna o rendimiento; la detección aislada continúa excluida.

## Cambio de estrategia

- T añade `chemometric*` y `PLSR` en expanded; `chemometrics` y `PLSR` en standard.
- P añade `detect*` y `count*` en expanded; `detection` y `counting` en standard.
- El perfil core de ScienceDirect conserva su reducción de ocho operadores y se declara incapaz de representar literalmente toda la ampliación.
- La estrategia pasa de `v1.4` a `v1.5`; los conteos y la precisión de `v1.4` quedan como evidencia diagnóstica supersedida.

## Resultado adjudicado de IEEE v1.4

- Incluidos: 15.
- Excluidos: 7.
- Inciertos: 3.
- Precisión confirmada diagnóstica: 68,2 % (IC Wilson 95 %: 47,3-83,6 %).
- Precisión conservadora diagnóstica: 60,0 % (IC Wilson 95 %: 40,7-76,6 %).

La versión `v1.5` requería nuevos pilotos porque modificó la estrategia y no podía reutilizar los conteos de `v1.4`.
