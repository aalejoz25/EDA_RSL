# Paso 5. Adaptación a Scopus

## Fuente y salida

El renderizador de `thesaurus_builder.py` envuelve la consulta única en `TITLE-ABS-KEY(...)` y parentiza todos los conceptos.

Ecuaciones literales generadas:

- [`ecuaciones_generadas/scopus.md`](ecuaciones_generadas/scopus.md)

Estado: perfil `expanded` `1.9` ejecutado sin filtros, 636 resultados, corrida `scopus_20260820T023154134023Z_canonical`. Se mantuvo la composición nutricional con parámetros calificados mediante `content`. No se produjo exporte.

## Justificación

`TITLE-ABS-KEY` aproxima la búsqueda a título, resumen y palabras clave, campos comparables con las otras fuentes. No se agregan filtros de área, métricas ni operadores de proximidad antes del piloto.

## Validaciones pendientes

- Comprobar truncamiento dentro de frases entrecomilladas.
- Medir ruido de truncamientos amplios y términos de severidad.
- Revisar precisión y términos responsables del ruido antes de considerar filtros temáticos.
- Registrar límites prácticos observados en la interfaz suscrita.

## Autenticación para exportar

Scopus requiere dos niveles distintos de acceso:

1. Autenticación institucional mediante el proxy de la Universidad Distrital para consultar la base suscrita.
2. Inicio de sesión en una cuenta personal de Elsevier dentro de Scopus para habilitar `Export`.

La presencia de resultados no demuestra que la cuenta Elsevier esté autenticada. Antes de iniciar una captura se debe confirmar visualmente la sesión personal y solo entonces seleccionar el conjunto completo, formato CSV y todos los campos bibliográficos disponibles. Si falta esa sesión, registrar el intento sin archivo y no atribuir el fallo al timeout de Playwright.
