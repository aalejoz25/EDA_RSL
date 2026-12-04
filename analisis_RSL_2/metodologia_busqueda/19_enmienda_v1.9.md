# Paso 19. Depuración para el rango operativo

## Motivo

La consulta monolítica `v1.7` devolvió 2.000 registros en Scopus y 1.271 en WoS, por encima de la referencia operativa de 600-700 registros por fuente. `v1.8` calificó los componentes nutricionales mediante `content`, pero el piloto diagnóstico de Scopus aún devolvió 1.694 resultados. Esto mostró que el aumento principal provenía de la ampliación introducida en `v1.5` por quimiometría/PLSR y detección/conteo.

## Cambios

- Q conserva composición nutricional, macro y micronutrientes, pero usa frases como `protein content`, `vitamin content` y `mineral content` para exigir que el componente sea un parámetro del estudio.
- T recupera mediante AI/ML/DL. Quimiometría supervisada y PLSR siguen siendo métodos elegibles y variables de extracción, pero no amplían por sí solos la búsqueda.
- P recupera predicción y cuantificación. Detección y conteo explícitamente vinculados a un resultado siguen siendo elegibles durante el cribado, pero dejan de actuar como términos globales.
- Se conserva una consulta por plataforma y la relación de resultados `(D AND S) OR Q OR Y`.

## Pilotos sin filtros

| Fuente | Resultados `v1.9` | Corrida válida |
|---|---:|---|
| Scopus | 636 | `scopus_20260820T023154134023Z_canonical` |
| IEEE Xplore | 89 | `ieee_20260820T023222584517Z_canonical` |
| Web of Science | 445 | `wos_20260820T023345545512Z_canonical` |
| ScienceDirect | 301 | `sciencedirect_20260820T023222702972Z_canonical` |

Scopus vuelve al rango esperado y ninguna fuente lo supera. `v1.9` queda congelada para captura y consolidación y sus resultados se preservan como antecedente reproducible de las estrategias posteriores.
