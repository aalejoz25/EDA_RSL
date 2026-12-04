# Evaluación de las ecuaciones de búsqueda

Fecha de evaluación: 2026-08-14

Enmienda: 2026-08-18. La estrategia candidata `1.0` conserva las facetas iniciales y evita exigir simultáneamente todos los resultados: IA/modelado, imágenes, enfermedad, tarea analítica y cultivo son obligatorios; severidad, calidad nutricional/interna y rendimiento son resultados alternativos. Se depuraron términos generales después de comparar 3.678 resultados con una versión de mayor precisión.

Enmienda: 2026-08-19. La estrategia candidata `1.3` conserva un modelo por facetas y ramas, elimina algoritmos y especies específicos y usa perfiles `expanded`, `standard` y `core`. Los pilotos sin filtros devolvieron 598 resultados en Scopus, 421 en WoS, 80 en IEEE y 334 en ScienceDirect.

Enmienda: 2026-08-19. `1.4` corrige la discrepancia entre preguntas formuladas en términos de inteligencia artificial y un bloque T limitado a ML/DL. Los perfiles `expanded` y `standard` incorporan `artificial intelligence`, respaldado por ISO/IEC 22989:2022 y por la jerarquía AI > ML > DL del IEEE Thesaurus de julio de 2025. ScienceDirect conserva ML como representante por su límite de ocho operadores. El piloto sin filtros devolvió 619 resultados en Scopus, 86 en IEEE Xplore, 437 en WoS y 334 en ScienceDirect; estos conteos pertenecen exclusivamente a `1.4`.

Enmienda metodológica: 2026-08-19. El alcance y la elegibilidad pasan a depender exclusivamente del protocolo autónomo `01_alcance_y_preguntas.md`. Los documentos de formulación académica previos dejan de funcionar como fuente de validación. Los tesauros respaldan términos y relaciones, mientras la ejecución piloto comprueba la aceptación sintáctica y el volumen recuperado.

Enmienda: 2026-08-20. `1.6` restituye composición nutricional dentro de Q y ejecuta el modelo como tres subconsultas por plataforma: severidad, calidad/nutrición y rendimiento. La unión final se deduplicará; los conteos monolíticos `1.5` son diagnósticos supersedidos.

Enmienda: 2026-08-20. Antes de pilotar `1.6`, `1.7` reunifica los resultados alternativos en una consulta por plataforma. Esto mantiene la correspondencia con RQ1-RQ5 y evita duplicar corridas y exportes; la clasificación por resultado se traslada al cribado.

Piloto: 2026-08-20. Las consultas `1.7` sin filtros devolvieron 2.000 registros en Scopus, 275 en IEEE Xplore, 1.271 en Web of Science y 301 en ScienceDirect. Los conteos prueban ejecución y volumen, no la exhaustividad de la recuperación.

Enmienda y piloto: 2026-08-20. `1.8` calificó los parámetros nutricionales, pero aún devolvió 1.694 registros Scopus. `1.9` retiró quimiometría/PLSR y detección/conteo como términos expansores, sin excluirlos de elegibilidad. Los pilotos sin filtros devolvieron 636 en Scopus, 89 en IEEE, 445 en WoS y 301 en ScienceDirect.

## Fuentes revisadas

- `analisis_RSL_2/metodologia_busqueda/01_alcance_y_preguntas.md`
- `analisis_RSL_2/metodologia_busqueda/02_fuentes_de_vocabulario.md`
- `analisis_RSL_2/metodologia_busqueda/term_provenance.csv`
- `analisis_RSL_2/tesauros.ipynb`
- `analisis_RSL_2/thesaurus_builder.py`
- `analisis_RSL/legacy/historical_implementation/strategy/static.py`
- `articulo_revision/articulo_plantilla_ES.tex`

Esta evaluación analiza el código, los documentos guardados y las corridas registradas. Los conteos piloto por plataforma demuestran la ejecución y permiten comparar el volumen de las versiones, pero no prueban exhaustividad.

La formulación metodológica derivada de esta evaluación se documenta paso a paso en `analisis_RSL_2/metodologia_busqueda/README.md`. Ante diferencias, prevalece el expediente versionado más reciente y debe registrarse una enmienda.

## Alineación del alcance

El producto final es un artículo de revisión sistemática preparado para publicación en MDPI. RQ1 delimita directamente el universo de interés: estudios empíricos de IA que usan imágenes o espectroscopía para cuantificar severidad o predecir calidad interna o rendimiento en cultivos hortícolas y hortofrutícolas.

La ecuación reproduce esa elegibilidad mediante cuatro conceptos nucleares y tres ramas de resultado. RQ2-RQ5 caracterizan métodos, modalidades, métricas, validez y brechas. Sus algoritmos, métricas y limitaciones no se imponen como bloques `AND`, porque pueden aparecer solo en el texto completo y reducirían la recuperación sin definir elegibilidad.

La duración del ciclo no restringe la búsqueda ni la inclusión: se extrae para permitir subgrupos de anuales, bianuales y perennes. IoT y fusión se analizan cuando acompañan imágenes o espectroscopía; los estudios exclusivamente IoT quedan fuera del alcance definido.

## Cómo se generan actualmente

La configuración vigente establece una dependencia unidireccional y verificable:

1. `thesaurus_builder.py` define bloques, términos, procedencia, justificación, ecuación conceptual y renderizadores.
2. `tesauros.ipynb` importa esa estrategia; no redefine vocabulario ni conserva ecuaciones manuales.
3. `render_tesauros.py` ejecuta las celdas del notebook en orden y exporta su código y salidas a `metodologia_busqueda/tesauros_ejecutado.md`.
4. Durante la ejecución, el notebook regenera los MD de bloques, ecuación y plataformas bajo `metodologia_busqueda/ecuaciones_generadas/`.
5. `python thesaurus_builder.py --check-docs` falla si esos MD no coinciden con la estrategia Python.

`ThesaurusBuilder` y `RelationType` permanecen en el módulo como constructor genérico para explorar relaciones BT/NT/RT/UF, pero no participan en `v1.9` ni son importados por el notebook. La ruta canónica usa `SearchStrategy`, `SearchProfile`, `SearchSubquery`, `SearchBlock` y el árbol booleano `AllOf`/`AnyOf`.

`legacy/strategy/static.py` conserva ecuaciones históricas y no participa en el flujo vigente.

## Estado de las correcciones

| Hallazgo histórico | Tratamiento vigente |
|---|---|
| Consulta monolítica amplia | `1.9` conserva una consulta por plataforma y califica parámetros nutricionales para controlar menciones incidentales |
| IA declarada pero no buscada | `expanded` y `standard` incluyen AI/ML/DL y quimiometría/PLSR; `core` conserva ML por el límite de ScienceDirect |
| Composición nutricional incompleta | Q incluye términos paraguas, macro y micronutrientes y categorías principales |
| WoS sin `TS=` | El renderizador canónico genera `TS=(...)` |
| IEEE sin campos | El perfil standard genera `All Metadata` y fue aceptado por Command Search |
| ScienceDirect con sintaxis Scopus | Sustituida por una adaptación explícita de ocho operadores |
| HSI/NIR no alcanzados por relaciones `RT` | Representados mediante `hyperspectral*`, `multispectral*` y `spectroscop*` en el perfil expanded |
| Ausencia de fusión/IoT | Se extraen y clasifican cuando aparecen; no son condiciones obligatorias de `1.9` |
| Algoritmos como restricción | Se retiraron CNN, SVM, random forest y otros algoritmos; se clasifican durante la extracción |
| Enfermedad, severidad y rendimiento simultáneos | Enfermedad solo es obligatoria en la rama de severidad; calidad y rendimiento son alternativas |
| Abreviaturas ambiguas | Excluidas salvo dentro de contextos booleanos fuertes |

## Cobertura de las preguntas

| Pregunta | Cobertura de la estrategia | Uso posterior |
|---|---|---|
| RQ1. Evidencia empírica | Consulta común y criterios de elegibilidad | Cribado de título, resumen y texto completo |
| RQ2. Métodos y modalidades | Extracción y subgrupos | Familias de IA, sensores, fusión e IoT complementario |
| RQ3. Desempeño | Extracción, no búsqueda | Formulario por tarea y esquema de validación |
| RQ4. Validez y aplicación | Extracción y riesgo de sesgo | Referencia, particiones, validación externa y campo/laboratorio |
| RQ5. Brechas | Resultado de la síntesis | Matriz de cantidad, calidad, consistencia y aplicabilidad |

Persisten decisiones metodológicas: validar frases truncadas por plataforma, comprobar cultivos nombrados sin términos hortícolas, definir cobertura regional/bilingüe y decidir si se añaden SciELO, AGRIS u otras fuentes. Ser bilingüe en vocabulario no sustituye incluir fuentes regionales.

## Estrategia vigente

Ejecutar una consulta adaptada a cada plataforma:

```text
IA/modelado AND imágenes/espectroscopía AND tarea analítica
AND dominio hortofrutícola
AND ((enfermedad AND severidad) OR calidad interna/nutricional OR rendimiento)
```

Las alternativas del último renglón permanecen unidas mediante `OR`. Los perfiles cambian campos, términos representativos y truncamiento dentro del mismo modelo lógico. ScienceDirect usa ocho operadores; IEEE formas exactas; Scopus y WoS raíces truncadas.

Las métricas, limitaciones metodológicas, condiciones de campo/laboratorio y estándares deben definirse en el formulario de extracción. La comparación de efectividad debe estratificarse por tarea:

- Clasificación: sensibilidad/recall, especificidad, precision, F1, balanced accuracy, MCC, AUROC y matriz de confusión; accuracy solo con distribución de clases.
- Detección: mAP por umbral IoU, precision, recall y velocidad/latencia.
- Segmentación/severidad: IoU/Jaccard, Dice, error de área/severidad, acuerdo por clase/escala y, cuando proceda, MAE/RMSE.
- Regresión de rendimiento/calidad: MAE, RMSE, R2 en datos independientes, sesgo, intervalos de incertidumbre y normalización del error.
- Espectroscopía/quimiometría: R2 de calibración, validación cruzada y predicción externa por separado; RMSEC/RMSECV/RMSEP, RPD/RPIQ, sesgo y método de referencia de laboratorio.
- Implementación: validación externa, desempeño por sitio/temporada/cultivar, latencia, memoria, energía, costo y robustez ambiental.

## Criterios para confirmar el vacío de conocimiento

La ausencia de resultados en una ecuación no prueba por sí sola un vacío. Para sustentar las conclusiones y la agenda futura del artículo, la síntesis debe documentar:

1. **Existencia:** cuántos estudios primarios abordan directa y parcialmente el problema y cuáles son recientes.
2. **Calidad:** si sus diseños, datos de referencia, particiones y validaciones permiten confiar en los resultados.
3. **Consistencia:** si los hallazgos convergen o permanecen contradictorios.
4. **Aplicabilidad:** qué cultivos, enfermedades, sensores y condiciones de campo están subrepresentados.
5. **Frontera no resuelta:** qué relación causal o predictiva, no solo qué combinación tecnológica, falta demostrar.
6. **Viabilidad de maestría:** disponibilidad y licencias de datos, acceso a sensores/laboratorio/campo, capacidad de cómputo, tiempo y posibilidad de obtener un estándar de referencia.
7. **Evaluabilidad:** hipótesis, baselines, métricas y validación independiente con los que podría refutarse o respaldarse la contribución.

El artículo debe apoyar sus brechas mediante una matriz de decisión, no mediante selección por popularidad. Cada brecha candidata debe valorarse por relevancia científica, evidencia previa, novedad, impacto, recursos y riesgo. Como agenda futura puede proponerse una relación comprobable, por ejemplo severidad cuantificada -> rendimiento/calidad en un cultivo y contexto definidos, sin afirmar que ese desarrollo experimental fue realizado por la RSL.

## Decisiones posteriores a la identificación

1. Cribar los 766 registros del corpus operativo `v2.2-candidate` con los criterios del protocolo.
2. Registrar cualquier cambio futuro de cadena como nueva versión y repetir las corridas afectadas.
3. Definir antes de la síntesis los criterios de la matriz que sustentará brechas e implicaciones.
