<!-- Salida generada por thesaurus_builder.py; no editar manualmente. -->

Versión de estrategia: `2.2-candidate`. Formulada: 2026-09-14. Estado: Piloto, exportación, deduplicación y análisis de identificación completados; corpus operativo vigente para el cribado.

# Bloques generados

## T. Inteligencia artificial y analítica

Fuentes: ISO/IEC 22989:2022, IEEE Thesaurus, julio de 2025, lenguaje libre.

Justificación: Alinea AI con ML/DL; quimiometría, PLSR y los demás algoritmos se identifican durante el cribado y la extracción.

```text
("artificial intellig*" OR "machine learn*" OR "deep learn*")
```

## H. Dominio hortícola y hortofrutícola

Fuentes: NALT local, lenguaje libre.

Justificación: Representa el dominio elegible sin enumerar especies; el ciclo de cultivo se clasifica durante la extracción.

```text
(horticultur* OR fruit* OR vegetable*)
```

## D. Enfermedad y estrés biótico

Fuentes: NALT local, lenguaje libre.

Justificación: Usa términos paraguas de enfermedad y estrés biótico sin enumerar patógenos.

```text
(diseas* OR pathogen* OR infect*)
```

## M. Imágenes y espectroscopía para evaluación no destructiva

Fuentes: IEEE Thesaurus, julio de 2025, pp. 76, 116, 158, 273, 279-281 y 338, lenguaje libre justificado.

Justificación: Sustituye la raíz aislada imag* por descriptores IEEE de adquisición, análisis y visión; la raíz solo se admite próxima a contexto vegetal para reducir usos incidentales.

```text
((hyperspectral* OR multispectral* OR spectroscop* OR "image analys*" OR "image process*" OR "digital imag*" OR "RGB imag*" OR "computer vision" OR "machine vision" OR camera* OR photograph* OR "image-based" OR "vision-based") OR (imag* NEAR/3 (fruit* OR vegetable* OR horticultur* OR plant* OR crop* OR leaf OR leaves OR orchard*)))
```

## Q. Calidad nutricional e interna

Fuentes: NALT local, lenguaje libre.

Justificación: Cubre calidad fisicoquímica y composición nutricional, incluidos macro y micronutrientes.

```text
("internal quality" OR "nutritional quality" OR "nutritional composition" OR "nutrient content" OR "macronutrient content" OR "micronutrient content" OR "protein content" OR "carbohydrate content" OR "lipid content" OR "vitamin content" OR "mineral content" OR Brix OR "soluble solid*" OR "dry matter")
```

## P. Tarea de predicción o cuantificación

Fuentes: IEEE Thesaurus, julio de 2025, NALT local, lenguaje libre.

Justificación: Cubre las tareas objetivo; detección y conteo se evalúan como precursores durante el cribado sin ampliar por sí solos la recuperación.

```text
(predict* OR quantif*)
```

## S. Severidad y área afectada

Fuentes: NALT local, lenguaje libre.

Justificación: Operacionaliza la rama de severidad definida en el protocolo mediante daño y área afectada.

```text
(sever* OR "disease index" OR "lesion area" OR "affected area")
```

## Y. Rendimiento

Fuentes: NALT local, lenguaje libre.

Justificación: Operacionaliza la rama de predicción o estimación de rendimiento definida en el protocolo.

```text
("yield predic*" OR "yield estimat*")
```
