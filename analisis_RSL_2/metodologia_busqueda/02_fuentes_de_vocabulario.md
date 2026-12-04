# Paso 2. Fuentes de vocabulario

## Método

La estrategia combina vocabulario controlado para descubrir conceptos y relaciones con términos libres que representan las preguntas y criterios del protocolo. Los tesauros apoyan la selección terminológica, pero Scopus, WoS, IEEE Xplore y ScienceDirect no comparten un mecanismo único de explosión de descriptores.

Esta combinación sigue la recomendación de usar encabezamientos de materia y texto libre, y de combinar con `OR` una variedad suficiente de términos dentro de cada concepto sin multiplicar innecesariamente los bloques `AND` [1]. El desarrollo de una estrategia principal y su traducción a cada plataforma se documentan por separado porque campos, operadores y truncamientos no son intercambiables [2]. PRISMA-S exige conservar las estrategias completas y sus límites tal como se ejecutaron [3].

Por ello, cada término debe conservar:

- Concepto y faceta.
- Forma preferida.
- Sinónimos y variantes ortográficas.
- Relación (`BT`, `NT`, `RT`, `UF`).
- Fuente terminológica.
- Decisión de inclusión/exclusión y justificación.
- Plataformas donde se usa.

## Fuentes

### IEEE Thesaurus

- Recurso local: `analisis_RSL_2/concepts_files/ieee-thesaurus.pdf`.
- Uso: IA, ML, visión por computador, procesamiento de imágenes, redes neuronales, sensores y fusión.
- Limitación: no cubre con igual profundidad enfermedad vegetal, horticultura o composición nutricional.
- Versión local: julio de 2025. En las páginas 337-338, `Machine learning` tiene como término más amplio (`BT`) `Artificial intelligence` y como término más específico (`NT`) `Deep learning`.

### NALT

- Recurso local: `analisis_RSL_2/concepts_files/nalt.rdf`.
- Uso: agricultura, cultivos, horticultura, enfermedades, rendimiento y calidad alimentaria.
- Limitación: un descriptor NALT no se convierte automáticamente en término indexado de las plataformas consultadas; se traduce a lenguaje libre.

### AGROVOC

- Uso posible: contraste internacional de conceptos agrícolas y equivalencias multilingües.
- Estado: pendiente de registrar versión/fecha y evidencia de consulta. No existe una descarga AGROVOC versionada en el repositorio.
- Regla: no participa en la justificación de `v1.9` y no debe citarse como fuente validada mientras no exista registro de la consulta.

### Lenguaje libre

Se añaden expresiones no siempre representadas como descriptores, por ejemplo `lesion area`, `disease index`, `internal quality` y `yield prediction`. Su inclusión se justifica por la operacionalización del protocolo y por la recomendación metodológica de combinar encabezamientos con variantes de texto libre [1,2]. Algoritmos, métricas y términos de validación se reservan para extracción.

La auditoría término por término de la estrategia vigente se conserva en [`term_provenance.csv`](term_provenance.csv). `verified` indica una relación comprobada en el recurso señalado; `justified_free_text` identifica una expresión derivada del protocolo y respaldada metodológicamente como texto libre, sin atribuirla a un tesauro.

## Decisión sobre AI, ML y DL

ISO/IEC 22989:2022 establece terminología y conceptos del campo de la inteligencia artificial [4]. El IEEE Thesaurus documenta `Machine learning` bajo `Artificial intelligence` y `Deep learning` bajo `Machine learning`. El bloque T de `v1.9` usa esas tres familias; quimiometría y PLSR se conservan para elegibilidad y extracción. NALT respalda `nutrient content`, proteínas, carbohidratos, lípidos, vitaminas y minerales; `content` los vincula con composición del producto.

La inclusión explícita no supone que todas las técnicas de IA sean elegibles: siguen siendo obligatorios modalidad, tarea, dominio y una rama de resultado. Tampoco se enumeran algoritmos, porque esa lista sería inestable y se extraerá de los estudios. En ScienceDirect se conserva `machine learning` como representante del concepto por el límite comprobado de ocho operadores; esta reducción debe declararse como adaptación de plataforma y no presentarse como equivalencia literal.

## Correcciones frente al constructor exploratorio histórico

- El antiguo flujo con `include_related=True` solo incorporaba relaciones `RT` inmediatas. La estrategia canónica evita depender de esa expansión e incluye explícitamente HSI, multiespectral y NIR en el bloque M.
- Faltan conceptos centrales: multimodalidad, fusión de datos/sensores, IoT, variables ambientales, segmentación, cuantificación, quimiometría y PLSR.
- Abreviaturas aisladas como `AI`, `IA`, `K`, `Ca`, `Fe`, `RF`, `CV`, `TPC` o `TFC` se excluyen de la primera formulación por ambigüedad. Solo se reincorporarán si las pruebas muestran ganancia neta de sensibilidad.
- Frases construidas para organizar el tesauro, como `nutrition or quality outcomes`, no se buscan literalmente porque es improbable que representen lenguaje de autor.
- Las métricas y limitaciones se usan para extracción, no como facetas obligatorias.

## Referencias metodológicas

1. Lefebvre et al. Capítulo 4 del *Cochrane Handbook*, versión 6.5.1, actualizado en marzo de 2025.
2. Bramer et al. 2018. DOI: <https://doi.org/10.5195/jmla.2018.283>.
3. Rethlefsen et al. 2021, PRISMA-S. DOI: <https://doi.org/10.1186/s13643-020-01542-z>.
4. ISO/IEC 22989:2022. <https://www.iso.org/standard/74296.html>.
