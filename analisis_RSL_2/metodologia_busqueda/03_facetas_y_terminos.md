# Paso 3. Facetas y términos

## Fuente canónica

Los bloques, términos, relaciones booleanas, fuentes terminológicas y justificaciones se definen en `analisis_RSL_2/thesaurus_builder.py`. `build_project_strategy()` conserva `v1.9`; `build_refined_candidate_strategy()` define `v2.0-candidate` sin promoverla.

La salida documental se genera en:

- [`ecuaciones_generadas/00_bloques.md`](ecuaciones_generadas/00_bloques.md)
- [`ecuaciones_candidatas_v2.0/00_bloques.md`](ecuaciones_candidatas_v2.0/00_bloques.md)

No copie aquí listas de términos. Una copia manual podría divergir del código y romper la trazabilidad entre formulación, documentación y ejecución.

## Método de selección

Cada bloque combina:

1. Formas preferidas identificadas mediante IEEE Thesaurus y NALT; AGROVOC no participa en `v1.9`.
2. Sinónimos y términos más específicos útiles como lenguaje libre.
3. Expresiones de texto libre necesarias para operacionalizar preguntas y criterios cuando no existe un descriptor suficiente.
4. Exclusión inicial de abreviaturas ambiguas cuando no aportan precisión suficiente.

Los tesauros se usan para desarrollar y auditar el vocabulario; las plataformas no realizan una explosión común de descriptores. Por eso el script serializa explícitamente cada término libre.

## Política de truncamiento y perfiles `1.9`

El perfil expanded compacta variantes morfológicas mediante raíces revisables, por ejemplo `machine learn*`, `hyperspectral*`, `pathogen*`, `quantif*`, `sever*`, `yield predic*` y `horticultur*`. Cada raíz representa formas del mismo concepto; no sustituye facetas ni convierte métricas de evaluación en requisitos.

El bloque tecnológico de recuperación incluye `artificial intellig*`, `machine learn*` y `deep learn*`. PLSR y quimiometría permanecen como métodos elegibles y de extracción. Q incorpora calidad fisicoquímica y composición nutricional mediante términos paraguas y parámetros calificados por `content`. La procedencia individual se registra en `term_provenance.csv`.

- Scopus y WoS usan el perfil `expanded` con comodines.
- IEEE Xplore usa el perfil `standard` con formas exactas.
- ScienceDirect usa el perfil `core`, sin comodines y con un máximo de ocho operadores.
- Toda expansión específica se define en `_render_term`; no se modifica manualmente al ejecutar.

## Regla de modificación

Todo cambio debe hacerse primero en `build_project_strategy()`, actualizar versión/fecha cuando corresponda y ejecutar:

```shell
python render_tesauros.py
python thesaurus_builder.py --check-docs
```

La revisión del cambio debe comparar alineación con el protocolo, procedencia terminológica, sintaxis y conteos de prueba, no solo el tamaño de la ecuación.
