# Paso 9. Evaluación metodológica y piloto

La evaluación de una estrategia tiene dimensiones distintas. Ninguna fuente aislada permite afirmar que la ecuación está validada:

1. **Alineación conceptual:** correspondencia entre preguntas, elegibilidad, facetas y lógica booleana.
2. **Respaldo terminológico:** descriptores, relaciones y variantes documentados mediante tesauros y texto libre.
3. **Validez sintáctica:** aceptación de campos, operadores, comillas y truncamientos en cada plataforma.
4. **Comportamiento operativo:** conteos, formatos exportables e incidencias observadas en las corridas.

Cochrane recomienda combinar encabezamientos y texto libre, usar pocos conceptos diferentes y una variedad suficiente de términos dentro de cada concepto. Bramer et al. describen el desarrollo de una estrategia principal y su traducción entre bases. PRISMA-S establece cómo reportar de forma reproducible fuentes, estrategias y procesos.

## Alineación conceptual

La matriz de `01_alcance_y_preguntas.md` demuestra la correspondencia entre RQ1, criterios de inclusión y `T AND M AND P AND H AND ((D AND S) OR Q OR Y)`. La relación se ejecuta como una consulta por plataforma. RQ2-RQ5 se reservan para extracción y síntesis.

## Respaldo terminológico

`term_provenance.csv` registra término, faceta, relación, fuente, decisión, perfil y estado de comprobación. IEEE Thesaurus y NALT se usan para desarrollar vocabulario; el lenguaje libre cubre expresiones operativas que no funcionan como descriptores suficientes. Estas expresiones se marcan `justified_free_text` y no se presentan como validadas por un tesauro.

## Piloto por plataforma

1. Ejecutar una consulta por plataforma sin filtros adicionales.
2. Registrar consulta exacta, fecha, plataforma y conteo.
3. Confirmar sintaxis y campo realmente aceptados.
4. Verificar que el conjunto pueda exportarse en el formato previsto y registrar cualquier incidencia.
5. Comparar los conteos con versiones anteriores sin usar un tamaño objetivo como criterio de elegibilidad.
6. Modificar una sola decisión por versión cuando sea posible.

Los cambios no se basarán únicamente en reducir resultados ni en alcanzar un tamaño conveniente. Toda modificación debe conservar la relación con las preguntas y quedar registrada como una nueva versión.

## Estado de evaluación

| Fuente | Sintaxis `1.9` | Conteo | Estado |
|---|---|---:|---|
| Scopus | Sí, expanded | 636 | Pilotada |
| WoS Core Collection | Sí, expanded, en Chrome normal | 445 | Pilotada manualmente |
| IEEE Xplore | Sí, standard | 89 | Pilotada |
| ScienceDirect | Sí, core | 301 | Pilotada |

La estrategia puede congelarse para captura y consolidación cuando las cuatro consultas sean ejecutables, sus conteos estén auditados y los exportes sean conciliables. Esto no autoriza afirmar exhaustividad ni convierte los registros recuperados en estudios incluidos.

## Referencias

- Lefebvre et al. 2025, capítulo 4 del *Cochrane Handbook*.
- Bramer et al. 2018. DOI: <https://doi.org/10.5195/jmla.2018.283>.
- Rethlefsen et al. 2021, PRISMA-S. DOI: <https://doi.org/10.1186/s13643-020-01542-z>.
