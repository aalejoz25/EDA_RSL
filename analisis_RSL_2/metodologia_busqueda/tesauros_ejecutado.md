<!-- Salida ejecutada de tesauros.ipynb; no editar manualmente. -->

# Tesauros y formulación de ecuaciones de búsqueda

Este notebook es la vista ejecutable de la estrategia de búsqueda de la RSL. **No define términos ni ecuaciones propias**: importa la fuente canónica `thesaurus_builder.py`, permite inspeccionarla y comprueba que su salida documental esté sincronizada.

## Responsabilidades

- `thesaurus_builder.py`: define bloques, términos, procedencia, justificaciones, familias y adaptación por plataforma.
- `tesauros.ipynb`: inspecciona y valida interactivamente la estrategia canónica.
- `metodologia_busqueda/`: documenta las decisiones y conserva los MD generados.
- `academic_search.py`: ejecuta en navegador una ecuación previamente aprobada; no formula la estrategia.

La dependencia es unidireccional: este notebook depende del módulo Python; el módulo no depende del notebook.

## Método terminológico

La estrategia combina vocabulario controlado y lenguaje libre:

1. IEEE Thesaurus para conceptos tecnológicos.
2. NALT para agricultura, cultivos, enfermedad, rendimiento y calidad.
3. AGROVOC como fuente pendiente de verificación y registro de versión.
4. Lenguaje libre documentado para expresiones no cubiertas suficientemente por los tesauros.

Los tesauros apoyan la selección y auditoría de términos. Scopus, Web of Science, IEEE Xplore y ScienceDirect no comparten un mecanismo de explosión de descriptores; por eso los términos se serializan explícitamente como lenguaje libre.

Metodología completa: `analisis_RSL_2/metodologia_busqueda/README.md`.

```python
from pathlib import Path

from thesaurus_builder import (
    build_project_strategy,
    render_expression,
    render_strategies,
    write_generated_docs,
)

strategy = build_project_strategy()
print(f"Estrategia v{strategy.version}, formulada el {strategy.formulated_on}")
print(f"{len(strategy.blocks)} bloques; una consulta por plataforma")
```

**Salida**

```text
Estrategia v1.9, formulada el 2026-08-20
8 bloques; una consulta por plataforma
```

## Bloques, procedencia y justificación

Esta celda muestra exactamente los bloques que alimentan las ecuaciones. Cualquier cambio debe hacerse primero en `build_project_strategy()`.

```python
for block in strategy.blocks.values():
    print(f"\n[{block.key}] {block.name}")
    print("Fuentes:", ", ".join(block.sources))
    print("Justificación:", block.rationale)
    print(render_expression(block.expression, "generic", strategy.blocks))
```

**Salida**

```text

[T] Inteligencia artificial y analítica
Fuentes: ISO/IEC 22989:2022, IEEE Thesaurus, julio de 2025, lenguaje libre
Justificación: Alinea AI con ML/DL; quimiometría, PLSR y los demás algoritmos se identifican durante el cribado y la extracción.
("artificial intellig*" OR "machine learn*" OR "deep learn*")

[H] Dominio hortícola y hortofrutícola
Fuentes: NALT local, lenguaje libre
Justificación: Representa el dominio elegible sin enumerar especies; el ciclo de cultivo se clasifica durante la extracción.
(horticultur* OR fruit* OR vegetable*)

[D] Enfermedad y estrés biótico
Fuentes: NALT local, lenguaje libre
Justificación: Usa términos paraguas de enfermedad y estrés biótico sin enumerar patógenos.
(diseas* OR pathogen* OR infect*)

[M] Imágenes para evaluación no destructiva
Fuentes: IEEE Thesaurus, julio de 2025, NALT local, lenguaje libre
Justificación: Cubre de forma compacta imágenes y espectroscopía sin enumerar dispositivos o partes de la planta.
(imag* OR hyperspectral* OR multispectral* OR spectroscop*)

[Q] Calidad nutricional e interna
Fuentes: NALT local, lenguaje libre
Justificación: Cubre calidad fisicoquímica y composición nutricional, incluidos macro y micronutrientes.
("internal quality" OR "nutritional quality" OR "nutritional composition" OR "nutrient content" OR "macronutrient content" OR "micronutrient content" OR "protein content" OR "carbohydrate content" OR "lipid content" OR "vitamin content" OR "mineral content" OR Brix OR "soluble solid*" OR "dry matter")

[P] Tarea de predicción o cuantificación
Fuentes: IEEE Thesaurus, julio de 2025, NALT local, lenguaje libre
Justificación: Cubre las tareas objetivo; detección y conteo se evalúan como precursores durante el cribado sin ampliar por sí solos la recuperación.
(predict* OR quantif*)

[S] Severidad y área afectada
Fuentes: NALT local, lenguaje libre
Justificación: Operacionaliza la rama de severidad definida en el protocolo mediante daño y área afectada.
(sever* OR "disease index" OR "lesion area" OR "affected area")

[Y] Rendimiento
Fuentes: NALT local, lenguaje libre
Justificación: Operacionaliza la rama de predicción o estimación de rendimiento definida en el protocolo.
("yield predic*" OR "yield estimat*")
```

## Consulta por plataforma

Seleccione una plataforma para inspeccionar la consulta adaptada que se documenta en `metodologia_busqueda/ecuaciones_generadas/`.

```python
database = "scopus"  # scopus, wos, ieee o sciencedirect

print("Justificación:", strategy.rationale)
for subquery_id, query in render_strategies(database, strategy):
    print(f"\n[{subquery_id}]\n{query}")
```

**Salida**

```text
Justificación: Consulta única por plataforma: tecnología, modalidad, tarea y dominio son obligatorios; severidad, calidad/composición nutricional y rendimiento son resultados alternativos.

[canonical]
TITLE-ABS-KEY(("artificial intellig*" OR "machine learn*" OR "deep learn*") AND (imag* OR hyperspectral* OR multispectral* OR spectroscop*) AND (predict* OR quantif*) AND (horticultur* OR fruit* OR vegetable*) AND (((diseas* OR pathogen* OR infect*) AND (sever* OR "disease index" OR "lesion area" OR "affected area")) OR ("internal quality" OR "nutritional quality" OR "nutritional composition" OR "nutrient content" OR "macronutrient content" OR "micronutrient content" OR "protein content" OR "carbohydrate content" OR "lipid content" OR "vitamin content" OR "mineral content" OR Brix OR "soluble solid*" OR "dry matter") OR ("yield predic*" OR "yield estimat*")))
```

## Verificación de documentación generada

Este notebook regenera los MD y luego verifica su sincronización. Ejecútelo de forma reproducible desde `analisis_RSL_2/`:

```shell
python render_tesauros.py
python thesaurus_builder.py --check-docs
```

```python
output_dir = Path("metodologia_busqueda/ecuaciones_generadas")
updated_documents = write_generated_docs(output_dir, check=False)
print("Documentos regenerados:", ", ".join(updated_documents) if updated_documents else "sin cambios")
stale_documents = write_generated_docs(output_dir, check=True)
assert not stale_documents, f"Documentación desactualizada: {stale_documents}"
print("Documentación sincronizada con thesaurus_builder.py")
```

**Salida**

```text
Documentos regenerados: sin cambios
Documentación sincronizada con thesaurus_builder.py
```

## Continuación del flujo

1. Conservar alcance, periodo, idiomas y tipos documentales documentados.
2. Registrar cualquier cambio futuro y regenerar los MD.
3. Mantener las consultas y corridas ejecutadas en `search_log.csv`.
4. Cribar en Elicit los 766 títulos y resúmenes, conservando `canonical_id`, y reservar el texto completo para elegibilidad, extracción y riesgo de sesgo.

La presencia de una ecuación en este notebook no demuestra su ejecución; cada corrida se acredita mediante los registros y manifiestos correspondientes.
