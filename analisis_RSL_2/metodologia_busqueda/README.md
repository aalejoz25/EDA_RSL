# Expediente metodológico de búsqueda

Este directorio documenta, paso a paso, la formulación, validación, ejecución y actualización de las búsquedas de la RSL. Su propósito es separar las decisiones metodológicas de las celdas ejecutables y mantener trazabilidad conforme a PRISMA-S.

## Estado

- Protocolo autónomo: `v1.4`, formulado antes de los exportes definitivos y no registrado externamente.
- Estrategia anterior: `v1.9`, ejecutada y preservada como antecedente reproducible.
- Estrategia vigente: `v2.2-candidate`, ejecutada y deduplicada en 766 únicos; corpus operativo para el cribado.
- Cribado vigente: dos fases, título/resumen para 766 registros y texto completo para incluidos o inciertos; enmienda del 2026-10-13.
- Inicio del expediente metodológico: 2026-08-18; estrategia definitiva `v1.9` formulada el 2026-08-20.
- Exportes completos para consolidación: 1.501 registros en siete archivos oficiales; ingesta definitiva completada.
- Producto final: artículo de revisión para publicación en MDPI.

Una ecuación incluida aquí no debe presentarse como ejecutada hasta que exista una fila correspondiente en `search_log.csv` con fecha, plataforma, consulta exacta, filtros, conteo y exporte.

## Fuente única de verdad

`analisis_RSL_2/thesaurus_builder.py` define las estrategias versionadas, incluidos bloques, lógica, perfiles y renderizadores. `tesauros.ipynb` documenta su generación. Los archivos de `ecuaciones_generadas/`, `ecuaciones_candidatas_v2.0/`, `ecuaciones_candidatas_v2.1/`, `ecuaciones_candidatas_v2.2/` y `tesauros_ejecutado.md` no se editan manualmente.

```shell
python render_tesauros.py
python thesaurus_builder.py --check-docs
python thesaurus_builder.py --strategy v2.0-candidate --output-dir metodologia_busqueda/ecuaciones_candidatas_v2.0
python thesaurus_builder.py --strategy v2.0-candidate --output-dir metodologia_busqueda/ecuaciones_candidatas_v2.0 --check-docs
python thesaurus_builder.py --strategy v2.2-candidate --output-dir metodologia_busqueda/ecuaciones_candidatas_v2.2 --check-docs
```

`legacy/strategy/static.py` conserva una estrategia histórica y no es fuente canónica. `tesauros.ipynb` es el orquestador ejecutable, pero tampoco redefine la estrategia: depende de `thesaurus_builder.py`.

## Flujo documentado

0. [`00_evaluacion_ecuaciones.md`](00_evaluacion_ecuaciones.md): evaluación de alineación, correcciones y decisiones pendientes.
1. [`01_alcance_y_preguntas.md`](01_alcance_y_preguntas.md): protocolo autónomo, preguntas y criterios de elegibilidad.
2. [`02_fuentes_de_vocabulario.md`](02_fuentes_de_vocabulario.md): uso de IEEE Thesaurus y NALT, lenguaje libre y exclusión actual de AGROVOC.
3. [`03_facetas_y_terminos.md`](03_facetas_y_terminos.md): bloques conceptuales y decisiones término a término; auditoría en [`term_provenance.csv`](term_provenance.csv).
4. [`04_ecuacion_unica.md`](04_ecuacion_unica.md): modelo lógico y consulta única por plataforma.
5. [`05_scopus.md`](05_scopus.md): adaptación candidata a Scopus.
6. [`06_web_of_science.md`](06_web_of_science.md): adaptación candidata a Web of Science.
7. [`07_ieee_xplore.md`](07_ieee_xplore.md): adaptación candidata a IEEE Xplore.
8. [`08_sciencedirect.md`](08_sciencedirect.md): adaptación compacta candidata para ScienceDirect.
9. [`09_validacion_piloto.md`](09_validacion_piloto.md): alineación, respaldo terminológico, sintaxis y ejecución piloto.
10. [`10_ejecucion_y_control.md`](10_ejecucion_y_control.md): exportes, logs, versiones y criterios de congelación.
11. [`11_links_consulta.md`](11_links_consulta.md): enlaces de consulta por convenio, estado de verificación y seguridad de sesiones.
12. [`12_resultados_piloto.md`](12_resultados_piloto.md): conteos, cambios de interfaz, bloqueos y acciones del primer piloto.
13. [`13_ingesta_unificada.md`](13_ingesta_unificada.md): exportes, normalización, deduplicación y CSV unificado.
16. [`16_enmienda_v1.5.md`](16_enmienda_v1.5.md): decisiones adjudicadas y ampliación prospectiva posterior a `v1.4`.
17. [`17_enmienda_v1.6.md`](17_enmienda_v1.6.md): restitución de composición nutricional y separación de ramas.
18. [`18_enmienda_v1.7.md`](18_enmienda_v1.7.md): reunificación de las ramas en una consulta por plataforma.
19. [`19_enmienda_v1.9.md`](19_enmienda_v1.9.md): depuración terminológica y pilotos dentro del rango operativo.
20. [`20_consolidacion_y_elicit.md`](20_consolidacion_y_elicit.md): consolidación, recuperación documental y cribado mixto asistido con Elicit.
21. [`21_diagrama_flujo.md`](21_diagrama_flujo.md): diagrama integral desde el protocolo y los exportes hasta los análisis, PRISMA y el manuscrito.
22. [`22_busqueda_y_exportes_definitivos_v1.9.md`](22_busqueda_y_exportes_definitivos_v1.9.md): ecuaciones ejecutadas, procedimiento de exportación, conteos definitivos y texto base para el artículo.
23. [`23_enmienda_candidata_v2.0.md`](23_enmienda_candidata_v2.0.md): refinamiento alineado con RQ1, tesauros y estimación retrospectiva.
24. [`24_enmienda_candidata_v2.1.md`](24_enmienda_candidata_v2.1.md): consulta única por base y corrida candidata supersedida.
25. [`25_enmienda_candidata_v2.2.md`](25_enmienda_candidata_v2.2.md): estrategia ejecutada y corpus operativo vigente para cribado.
26. [`26_enmienda_cribado_mixto_metadatos_texto_completo.md`](26_enmienda_cribado_mixto_metadatos_texto_completo.md): cribado inicial de los 766 títulos/resúmenes y elegibilidad posterior a texto completo.
27. [`27_estado_precribado_20261013.md`](27_estado_precribado_20261013.md): corte de referencia con trabajo completado, artefactos, pendientes y siguiente paso operativo.

## Salidas generadas

- [`tesauros_ejecutado.md`](tesauros_ejecutado.md)
- [`ecuaciones_generadas/00_bloques.md`](ecuaciones_generadas/00_bloques.md)
- [`ecuaciones_generadas/01_ecuacion.md`](ecuaciones_generadas/01_ecuacion.md)
- [`ecuaciones_generadas/scopus.md`](ecuaciones_generadas/scopus.md)
- [`ecuaciones_generadas/wos.md`](ecuaciones_generadas/wos.md)
- [`ecuaciones_generadas/ieee.md`](ecuaciones_generadas/ieee.md)
- [`ecuaciones_generadas/sciencedirect.md`](ecuaciones_generadas/sciencedirect.md)
- [`ecuaciones_candidatas_v2.0/`](ecuaciones_candidatas_v2.0/): candidata no ejecutada y supersedida.
- [`ecuaciones_candidatas_v2.1/`](ecuaciones_candidatas_v2.1/): candidata ejecutada y supersedida.
- [`ecuaciones_candidatas_v2.2/`](ecuaciones_candidatas_v2.2/): ecuaciones del corpus operativo vigente.

## Principio de diseño

Se define una consulta conceptual común: tecnología, imágenes/espectroscopía, tarea analítica y dominio hortofrutícola son nucleares; enfermedad y severidad, calidad interna fisicoquímica o nutricional, y rendimiento son resultados alternativos. La duración del cultivo se confirma durante el cribado. Scopus y WoS usan el perfil expanded con raíces truncadas, IEEE el perfil standard con formas exactas y ScienceDirect el perfil core de ocho operadores.

Las corridas anteriores permanecen como pilotos, antecedentes o candidatas supersedidas y no deben mezclarse con el corpus vigente. El universo que se someta a cribado será la unión deduplicada de los cuatro exportes oficiales de `v2.2-candidate`: 766 referencias identificadas, todavía no clasificadas como estudios incluidos.

## Referencias metodológicas y de plataforma

- PRISMA-S: <https://doi.org/10.1186/s13643-020-01542-z>
- PRISMA 2020: <https://doi.org/10.1136/bmj.n71>
- PRISMA-P: <https://doi.org/10.1186/2046-4053-4-1>
- Desarrollo y traducción de estrategias: <https://doi.org/10.5195/jmla.2018.283>
- Cochrane Handbook, capítulo 4: <https://training.cochrane.org/handbook/current/chapter-04>
- ISO/IEC 22989:2022: <https://www.iso.org/standard/74296.html>
- Scopus, búsqueda avanzada: <https://service.elsevier.com/app/answers/detail/a_id/11365/supporthub/scopus/>
- Web of Science, operadores: <https://webofscience.zendesk.com/hc/en-us/articles/20016122409105-Search-Operators>
- IEEE Xplore, Command Search: <https://ieeexplore.ieee.org/Xplorehelp/searching-ieee-xplore/command-search>
- ScienceDirect, búsqueda avanzada: <https://service.elsevier.com/app/answers/detail/a_id/25974/supporthub/sciencedirect/>
