<!-- Salida generada por thesaurus_builder.py; no editar manualmente. -->

Versión de estrategia: `2.0-candidate`. Formulada: 2026-09-10. Estado: Candidata no ejecutada; supersedida por las formulaciones posteriores.

# Modelo conceptual y consultas por plataforma

Conserva la relación de RQ1 y refina únicamente la modalidad. ScienceDirect separa las ramas de resultado en subconsultas que se unen y deduplican para conservar todos los conceptos dentro de su límite de ocho operadores booleanos.

```text
(("artificial intellig*" OR "machine learn*" OR "deep learn*") AND ((hyperspectral* OR multispectral* OR spectroscop* OR "image analys*" OR "image process*" OR "digital imag*" OR "RGB imag*" OR "computer vision" OR "machine vision" OR camera* OR photograph* OR "image-based" OR "vision-based") OR (imag* NEAR/3 (fruit* OR vegetable* OR horticultur* OR plant* OR crop* OR leaf OR leaves OR orchard*))) AND (predict* OR quantif*) AND (horticultur* OR fruit* OR vegetable*) AND (((diseas* OR pathogen* OR infect*) AND (sever* OR "disease index" OR "lesion area" OR "affected area")) OR ("internal quality" OR "nutritional quality" OR "nutritional composition" OR "nutrient content" OR "macronutrient content" OR "micronutrient content" OR "protein content" OR "carbohydrate content" OR "lipid content" OR "vitamin content" OR "mineral content" OR Brix OR "soluble solid*" OR "dry matter") OR ("yield predic*" OR "yield estimat*")))
```

## Perfiles por plataforma

| Perfil | Bases | Operadores booleanos |
|---|---|---:|
| `refined-expanded` | scopus, wos | 52 |
| `refined-standard` | ieee | 53 |
| `refined-core` | sciencedirect | 7-8 |
