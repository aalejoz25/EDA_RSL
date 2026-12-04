# Paso 4. Ecuación conceptual y perfiles

## Fuente canónica

La combinación lógica, los bloques compactos y los perfiles se definen en `analisis_RSL_2/thesaurus_builder.py`. La salida vigente está en [`ecuaciones_generadas/01_ecuacion.md`](ecuaciones_generadas/01_ecuacion.md).

## Modelo lógico

La versión congelada `1.9` ejecuta una consulta por plataforma:

```text
T AND M AND P AND H AND ((D AND S) OR Q OR Y)
```

- T: inteligencia artificial, machine learning o deep learning; PLSR/quimiometría se evalúan durante el cribado.
- M: imágenes o espectroscopía.
- P: predicción o cuantificación; detección/conteo vinculados se evalúan durante el cribado.
- H: dominio hortícola, frutas o vegetales.
- D AND S: enfermedad acompañada de severidad o área afectada.
- Q: calidad interna fisicoquímica o nutricional.
- Y: predicción o estimación de rendimiento.

Los sinónimos de una faceta se combinan con `OR`; las facetas nucleares se combinan con `AND`. Severidad, calidad/nutrición y rendimiento son alternativas dentro de la misma consulta. Los estudios que aborden más de una rama se clasificarán durante el cribado, sin duplicar exportes. Algoritmos, especies, sensores, métricas, IoT y fusión se clasifican durante la extracción.

## Perfiles

| Perfil | Bases | Política |
|---|---|---|
| `expanded` | Scopus, WoS | Raíces truncadas y vocabulario compacto |
| `standard` | IEEE Xplore | Formas exactas y expansión moderada |
| `core` | ScienceDirect | Ocho operadores y términos representativos |

Los perfiles conservan la misma relación lógica, pero no son cadenas literales idénticas. El renderizador falla si una base no tiene exactamente un perfil o si el perfil core excede su presupuesto; nunca recorta términos silenciosamente.

En `expanded` y `standard`, T contiene AI, ML y DL. El perfil `core` usa `machine learning` y resultados representativos porque añadir todas las formas excedería el límite de ocho operadores de ScienceDirect. Esta adaptación debe declararse como limitación.

RQ2-RQ5 se responden mediante extracción de métodos, modalidades, métricas, diseño, datos y validación. `search_family_id` y `subquery_id` quedan vacíos en las corridas canónicas `1.9`.

## Control de sincronización

```shell
python render_tesauros.py
python thesaurus_builder.py --check-docs
```

Las pruebas comprueban estructura, asignación de perfiles, ausencia de algoritmos específicos, sintaxis por plataforma y límite de ScienceDirect.

## Candidata v2.0

`v2.0-candidate` conserva el mismo modelo lógico y refina M mediante vocabulario IEEE y proximidad contextual. Scopus, WoS e IEEE mantienen una ecuación por plataforma. ScienceDirect separa las tres ramas de resultado en nueve subconsultas por su límite de ocho operadores; su unión deduplicada representa la estrategia de esa plataforma. Véanse [`23_enmienda_candidata_v2.0.md`](23_enmienda_candidata_v2.0.md) y [`ecuaciones_candidatas_v2.0/`](ecuaciones_candidatas_v2.0/).
