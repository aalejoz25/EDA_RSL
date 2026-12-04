# Paso 23. Enmienda candidata v2.0

## Estado

- Fecha de formulación: 2026-09-10.
- Estado: piloto de conteos ejecutado; supersedida por `v2.1-candidate`.
- Estrategia anterior: `v1.9`, conservada sin cambios junto con sus exportes y su ingesta definitiva.
- Motivo: evaluar una recuperación más precisa antes de iniciar el cribado completo.

La aspiración operativa fue obtener aproximadamente 700-800 registros únicos después de deduplicar. Ese intervalo no define la pertinencia de la ecuación ni autoriza a retirar términos hasta alcanzar un número conveniente.

## Correspondencia con las preguntas

RQ1 continúa determinando la recuperación. No cambian el objetivo, la población, las ramas de resultado ni los criterios de elegibilidad:

```text
T AND M AND P AND H AND ((D AND S) OR Q OR Y)
```

| Bloque | Elemento de RQ1 | Decisión v2.0 candidata |
|---|---|---|
| T | IA, ML o DL | Sin cambios |
| M | Imágenes o espectroscopía | Se refina el vocabulario; sigue siendo obligatorio |
| P | Predicción o cuantificación | Sin cambios |
| H | Cultivo hortícola u hortofrutícola | Sin cambios |
| D AND S | Enfermedad y severidad | Sin cambios |
| Q | Calidad interna fisicoquímica o nutricional | Sin cambios |
| Y | Predicción o estimación de rendimiento | Sin cambios |

RQ2-RQ5 continúan reservadas para extracción y síntesis. IoT, fusión, algoritmos, métricas y diseños de validación no se convierten en intersecciones obligatorias.

## Justificación terminológica

La raíz aislada `imag*` de `v1.9` se sustituye por términos más específicos de adquisición, procesamiento y visión. IEEE Thesaurus de julio de 2025 respalda `Computer vision` (p. 116), `Cameras` (p. 76), `Digital images`/`Digital imaging` (p. 158), `Hyperspectral imaging` (p. 273), `Image analysis` y su término más amplio `Image processing` (pp. 279-281), y `Machine vision` como término de `Image processing` relacionado con `Image analysis` (p. 338). `Multispectral imaging` y `Spectroscopy` ya estaban verificados en la procedencia de `v1.9`.

Las expresiones `RGB imaging`, `image-based`, `vision-based` y las combinaciones de `imag*` próximas a contexto vegetal se registran como lenguaje libre justificado. No se atribuyen al tesauro. Su función es conservar lenguaje de autor observado en estudios potencialmente pertinentes sin restituir `imag*` como raíz independiente.

El detalle se conserva en [`term_provenance_v2.0_candidate.csv`](term_provenance_v2.0_candidate.csv). Los bloques no modificados heredan la auditoría de [`term_provenance.csv`](term_provenance.csv).

## Adaptación por plataforma

- Scopus usa `TITLE-ABS-KEY`, proximidad `W/3` y limita a artículos y trabajos de congreso conforme a los criterios de inclusión.
- Web of Science usa `TS`, proximidad `NEAR/3` y limita a `Article` o `Proceedings Paper`.
- IEEE Xplore usa formas exactas en `All Metadata`; la proximidad se traduce en frases de contexto y los tipos `Journals` y `Conferences` se seleccionan en la interfaz.
- ScienceDirect conserva su límite de ocho operadores. Para no sustituir Q por el término ambiguo `quality`, separa severidad, siete grupos exhaustivos de calidad y rendimiento en nueve subconsultas. Sus exportes se unen y deduplican antes de comparar conteos.

Las ecuaciones se generan desde `thesaurus_builder.py` en [`ecuaciones_candidatas_v2.0/`](ecuaciones_candidatas_v2.0/). Su presencia no demuestra ejecución.

## Diagnóstico retrospectivo

Sobre los metadatos de `v1.9`, no sobre resultados de una búsqueda nueva, variantes del bloque M refinado y la exclusión de tipos documentales explícitamente no elegibles retuvieron aproximadamente 760-795 de los 1.124 registros únicos. La forma final evita además la raíz ambigua `photo*`, que podría recuperar `photosynthesis`, y usa `photograph*`; por ello no se le atribuye un conteo puntual antes del piloto.

Estas cifras solo sirven para seleccionar la candidata que se someterá a piloto. No predicen el conteo de las plataformas: los campos indexados, stemming, proximidad, cambios de cobertura y registros que no estaban en `v1.9` pueden producir diferencias importantes.

## Criterios de evaluación

1. Verificar en cada interfaz campos, comillas, truncamiento, proximidad y filtros realmente aplicados.
2. Ejecutar las búsquedas completas como piloto y registrar ecuación exacta, fecha, filtros y conteo, sin sobrescribir `v1.9`.
3. Unir y deduplicar los exportes piloto para conocer el total único real.
4. Comparar conteos y cobertura relativa con `v1.9` sin alterar la consulta para forzar un tamaño específico.

## Piloto de conteos

Scopus Advanced Search aceptó el 2026-09-10 la ecuación completa con `TITLE-ABS-KEY`, proximidad `W/3` y `(DOCTYPE(ar) OR DOCTYPE(cp))`. Informó 550 documentos, frente a 653 en la captura `v1.9` del 2026-09-08. La corrida quedó registrada como `scopus_20260910T194217165109Z_canonical` en `search_automation/search_log.csv`.

IEEE Xplore Command Search aceptó la adaptación exacta y devolvió 84 resultados antes del filtro. Al aplicar `Content Type: Conferences OR Journals`, el conjunto quedó en 82, frente a 89 en `v1.9`. La corrida filtrada quedó registrada como `ieee_20260910T194559816174Z_canonical`.

Web of Science Core Collection aceptó la ecuación con `TS`, `NEAR/3` y `DT=(Article OR Proceedings Paper)` después de completar manualmente la verificación humana requerida por la plataforma. Informó 373 resultados, frente a 449 en la captura definitiva `v1.9`. La corrida quedó registrada como `wos_20260910T201112266112Z_canonical`. El ejecutor automatizado produjo antes dos intentos fallidos con `Server.unexpectedError`; no se interpretaron como conteos cero y se conservan en el log para auditoría.

ScienceDirect aceptó las nueve subconsultas con `Article type: Research articles`. Los conteos fueron: severidad 2; calidad interna/Brix 16; sólidos solubles/materia seca 42; calidad nutricional 0; nutrientes/macronutrientes 0; micronutrientes/proteína 0; carbohidratos/lípidos 0; vitaminas/minerales 0; y rendimiento 18. Las nueve corridas están registradas en `search_automation/search_log.csv`. La suma bruta interna es 78. La unión de los enlaces PII visibles en la interfaz produjo 66 artículos distintos: se observaron 11 coincidencias entre calidad interna/Brix y sólidos solubles/materia seca, y una coincidencia adicional entre sólidos solubles/materia seca y rendimiento. Este valor es un diagnóstico de interfaz; los exportes oficiales siguen siendo necesarios para construir el corpus piloto auditable.

| Fuente | Conteo candidato aplicado | Referencia `v1.9` | Diferencia |
|---|---:|---:|---:|
| Scopus | 550 | 653 | -103 |
| IEEE Xplore | 82 | 89 | -7 |
| Web of Science | 373 | 449 | -76 |
| ScienceDirect | 66 PII distintos (78 por subconsulta) | 310 | -244 |
| **Total bruto entre fuentes** | **1.071** | **1.501** | **-430** |

Los 1.071 registros son la suma por fuente después de resolver únicamente los solapamientos internos observables de ScienceDirect; todavía contienen duplicados entre bases. `v2.0-candidate` no continuó a exportación y quedó supersedida por la formulación de consulta única de `v2.1-candidate`.
