# Paso 12. Resultados del primer piloto

Fecha: 2026-08-16.

Este archivo conserva el historial de versiones supersedidas. `09_validacion_piloto.md` define la evaluación metodológica vigente.

## Entorno

- Playwright Python: 1.54.0.
- Navegador: Chromium 139, build Playwright 1181.
- Sistema: build fallback Ubuntu 20.04; plataforma anfitriona no soportada oficialmente por Playwright.
- Ejecución: navegador visible para accesos institucionales; headless solo para diagnóstico.
- Registro detallado: `analisis_RSL_2/search_automation/search_log.csv`.

## Scopus

Acceso institucional:

<https://www-scopus-com.bdigital.udistrital.edu.co/pages/search/publications?type=advanced>

La sesión SSO se completó y quedó en el perfil local `.playwright_profiles/scopus`. La interfaz actual usa un editor Monaco con rol `textbox`, nombre `Editor content`, y el botón `data-testid=advanced-search-button`; ambos selectores fueron incorporados al adaptador.

### Conteos sin filtros

| Familia | Resultados informados | Estado |
|---|---:|---|
| F1 Panorama | 114.844 | Ejecutada; no aprobada para exportación |
| F2 Severidad | 151 | Ejecutada; candidata a exportación |
| F3 Calidad espectral | 129 | Ejecutada; candidata a exportación |
| F4 Fusión y rendimiento | 178 | Ejecutada; candidata a exportación |
| F5 Evidencia puente | 19 | Ejecutada; candidata a exportación |

F1 contiene ruido evidente y supera ampliamente la ventana de 2.000 resultados mostrada por la interfaz. Los principales responsables son `agricultur*` y `crop*` dentro de un bloque tecnológico muy amplio. No se debe exportar una muestra de 2.000 como si representara los 114.844 registros. F1 requería revisión terminológica y una delimitación prospectiva coherente con el alcance entonces vigente.

F2-F5 suman 477 ocurrencias antes de deduplicar entre familias. Los conteos son manejables, aunque las familias todavía requieren depuración y consolidación.

### Bloqueo de exportación

Después de seleccionar `All`, Scopus muestra:

> To use this feature you must have a Scopus account. Sign in or create account.

El convenio institucional permite consultar, pero la exportación exige además iniciar sesión con una cuenta personal Scopus. No se sustituyó la exportación oficial por scraping de páginas porque produciría metadatos incompletos y puede contravenir los términos de Elsevier.

## IEEE Xplore

El acceso institucional se completó reutilizando el perfil SSO compartido `.playwright_profiles/scopus`. La interfaz actual exige Command Search, admite como máximo 25 términos por cláusula y limita a 10 los comodines. Por ello se ejecutó la estrategia `v0.2`, que conserva las formas explícitas y elimina los comodines solo en el adaptador IEEE.

| Familia | Resultados informados | Estado |
|---|---:|---|
| F1 Panorama | 34.394 | Ejecutada; no aprobada para exportación |
| F2 Severidad | 131 | Ejecutada; candidata a validación |
| F3 Calidad espectral | 9 | Ejecutada; candidata a validación |
| F4 Fusión y rendimiento | 149 | Ejecutada; candidata a validación |
| F5 Evidencia puente | 26 | Ejecutada; candidata a validación |

El acceso público headless había respondido `Unusual Traffic Detected (Error 418)`. No se intentó evadirlo. Las cinco corridas válidas se hicieron por el acceso institucional y quedaron registradas con versión `0.2`.

## Web of Science

El acceso institucional carga el Query Builder y acepta la ecuación F1, pero Clarivate interrumpe la corrida con:

> There is unusual activity coming from your institution. Please verify you are human to proceed.

La verificación se resolvió manualmente una vez, pero Clarivate volvió a exigirla al enviar F1 mediante Playwright. F1 quedó registrada como `blocked`, sin conteo. No se automatizó ni intentó eludir el reto. F1-F5 requieren ejecución manual en WoS o autorización explícita de otro mecanismo oficial.

## ScienceDirect

El acceso institucional se completó con el perfil SSO compartido. Se ejecutaron las 15 subconsultas de la estrategia `v0.2` porque ScienceDirect limita la complejidad de las ecuaciones.

| Subconsulta | Resultados informados |
|---|---:|
| F1a | 7.168 |
| F1b | 146.353 |
| F1c | 1.690 |
| F2a | 591 |
| F2b | 1.813 |
| F2c | 416 |
| F3a | 1.868 |
| F3b | 12.804 |
| F3c | 686 |
| F4a | 50.398 |
| F4b | 602 |
| F4c | 378 |
| F5a | 8.062 |
| F5b | 1.568 |
| F5c | 494 |

Estos conteos no se deben sumar: las subconsultas se solapan. F1b, F3b y F4a muestran que varios bloques siguen siendo demasiado amplios para exportación final y requieren validación de precisión y refinamiento.

El 2026-08-17 se repitió técnicamente el lote `0.2` en el campo correcto **Title, abstract or author-specified keywords**. Aunque el mecanismo Playwright ejecutó las 15 subconsultas, estas corridas se declararon no elegibles para exportación al fijarse después la regla de que toda consulta debe contener las cinco facetas. La estrategia `0.3` reemplaza esas ecuaciones; los registros del log se conservan como auditoría y no deben mezclarse con el corpus definitivo.

## Piloto con cinco facetas obligatorias (`0.3`)

La estrategia `0.3` exige tecnología, enfermedad, cuantificación/predicción, calidad o rendimiento y dominio hortícola en todas las consultas.

| Fuente | F1 | F2 | F3 | F4 | F5 |
|---|---:|---:|---:|---:|---:|
| Scopus | 18 | 19 | 1 | 2 | Sin conteo detectado |
| IEEE Xplore | 24 | 26 | Sin conteo detectado | 4 | Sin conteo detectado |

IEEE produjo CSV oficiales para F1, F2 y F4 mediante el diálogo de exportación de la plataforma. Los tres archivos, sus hashes y corridas están en `csv/search_exports/` y `search_export_log.csv`.

Las 15 subconsultas ScienceDirect `0.3` devolvieron `No results found` aun después de ampliar sinónimos hasta el máximo de ocho operadores. El resultado es coherente con la intersección obligatoria de las cinco facetas; no se relajó ninguna faceta ni se generaron exportes vacíos.

WoS permanece bloqueado por verificación humana recurrente y Scopus por el requisito de cuenta personal para exportar. Por tanto, los únicos exportes nuevos integrados hasta ahora son los tres de IEEE.

## Enmienda `0.4`

La versión `0.3` garantizaba cinco grupos mínimos, pero no hacía obligatorios en todas las familias la modalidad/fusión y ambos resultados, calidad y rendimiento. El 2026-08-18 se formuló `0.4`, que exige siete grupos en cada ecuación y subconsulta. En consecuencia, todos los conteos y CSV `0.3` de esta sección son pilotos supersedidos: se conservan para auditoría, pero no constituyen la ejecución definitiva de `0.4`.

La automatización ejecutó `0.4` sin filtros en las plataformas accesibles:

| Fuente | Consultas completadas | Resultado |
|---|---:|---|
| Scopus | F1-F5 | 0 en todas |
| IEEE Xplore | F1-F5 | 0 en todas |
| ScienceDirect | F1a-F5c | 0 en las 15 subconsultas |
| Web of Science | F1 | Bloqueada por verificación humana; F2-F5 no intentadas |

No se generaron CSV `0.4` porque no hay resultados exportables en Scopus, IEEE o ScienceDirect y WoS no completó la consulta. Este resultado no autoriza a retirar facetas silenciosamente: cualquier relajación debe ser una nueva versión metodológica explícita.

## Estrategia compacta `0.5`

`0.5` conserva los siete grupos, pero reemplaza listas extensas por raíces generales justificadas mediante tesauros y lenguaje libre. Los comodines se enviaron a Scopus; IEEE recibió expansiones sin asteriscos. ScienceDirect rechazó el primer intento con `Wildcards '*' are not supported`; tras corregir el adaptador, recibió formas exactas compatibles.

| Fuente | F1 | F2 | F3 | F4 | F5 |
|---|---:|---:|---:|---:|---:|
| Scopus | 18 | 22 | 21 | 40 | 58 |
| IEEE Xplore | 13 | 6 | 6 | 19 | 22 |
| ScienceDirect | 0 en F1a-F1c | 0 en F2a-F2c | 0 en F3a-F3c | 0 en F4a-F4c | 0 en F5a-F5c |
| Web of Science | Bloqueada en F1 | No intentada | No intentada | No intentada | No intentada |

Los conteos muestran que la compactación recuperó sensibilidad en Scopus e IEEE sin retirar grupos temáticos. No se exportaron. `0.5` fue supersedida por `0.6` y `referencias_unificado.csv` no representa ninguna de estas dos versiones.

## Ecuación única `0.6`

El 2026-08-18 se eliminó la división F1-F5. `0.6` define una sola ecuación conceptual con siete grupos obligatorios y una serialización por plataforma. Las columnas históricas `search_family_id` y `subquery_id` quedan vacías en sus nuevas corridas.

| Fuente | Consultas previstas | Estado |
|---|---:|---|
| Scopus | 1 | Ejecutada en sesión visible: 58 resultados; exportación exige cuenta personal |
| IEEE Xplore | 1 | Ejecutada en Command Search; conteo no detectado automáticamente y pendiente de verificación |
| ScienceDirect | 1 | Ejecutada en el campo título/resumen/palabras clave: 0 resultados |
| Web of Science | 1 | Advanced Search con `TS=(...)` bloqueada por verificación humana recurrente; sin conteo |

Los intentos headless iniciales fallaron antes de alcanzar los formularios y se conservan en `search_log.csv`. Las repeticiones visibles completaron Scopus, IEEE y ScienceDirect. WoS llegó a Advanced Search, recibió la ecuación `TS=(...)` para recuperar documentos y fue bloqueada por `There is unusual activity coming from your institution`; no se automatizó ni eludió el reto. `0.6` permanece candidata hasta verificar el conteo IEEE, revisar la precisión y resolver WoS. No se generaron exportes `0.6`.

## Enmienda de alcance `0.7`

Después del piloto `0.6` se precisó que la RSL busca, en general, evidencia sobre IA aplicada a imágenes para estimar calidad nutricional o interna de cultivos. `0.7` conserva el vocabulario respaldado por IEEE Thesaurus, NALT y lenguaje libre, pero sustituye las siete facetas anteriores por cuatro conceptos obligatorios:

```text
IA/analítica AND imágenes AND calidad nutricional/interna AND cultivos
```

CNN se incluye como término y variable de extracción, no como requisito exclusivo. Enfermedad, severidad, fusión y rendimiento dejan de restringir la búsqueda. Esta es una enmienda metodológica prospectiva: `0.6` queda supersedida y sus conteos no se combinan con una futura ejecución `0.7`.

El piloto visible sin filtros produjo:

| Fuente | Resultado `0.7` | Estado |
|---|---:|---|
| Scopus | 520 | Ejecutada; pendiente de revisión de precisión |
| IEEE Xplore | No detectado | Ejecutada; verificar visualmente antes de exportar |
| ScienceDirect | No detectado | Ejecutada; ya no informó cero, verificar visualmente |
| Web of Science | No confirmado | La interfaz aceptó el texto, pero no creó una entrada en Session Queries |

En WoS, el ejecutor esperó sin interactuar con el reto. Una auditoría posterior comprobó que las corridas sin conteo permanecieron en Advanced Search y no crearon una entrada en Session Queries; por tanto, el estado histórico `searched` no demuestra ejecución. No se generaron exportes `0.7`.

## Enmienda de alcance `0.8`

La versión histórica `0.8` reincorporó enfermedad/estrés biótico, pero no restauró severidad y rendimiento como condiciones simultáneas:

```text
IA/analítica AND imágenes AND enfermedad/estrés biótico
AND calidad nutricional/interna AND cultivos candidatos de ciclo corto
```

El dominio incluye frutas, verduras, hortalizas y otros cultivos de ciclo corto. Como los metadatos no siempre declaran la duración, la ecuación usa términos agrícolas sensibles y el ciclo corto se confirma como criterio de elegibilidad durante el cribado.

| Fuente | Resultado `0.8` | Estado |
|---|---:|---|
| Scopus | 11 | Ejecutada; pendiente de revisión de precisión |
| IEEE Xplore | 3 | Ejecutada; pendiente de revisión de precisión |
| ScienceDirect | 0 | Ejecutada; sin resultados con la reducción de ocho operadores |
| Web of Science | No confirmado | El estado histórico `searched` fue invalidado por la auditoría posterior |

No se generaron exportes `0.8`. La caída respecto a los 520 resultados Scopus de `0.7` evidencia que exigir simultáneamente enfermedad y calidad nutricional reduce fuertemente la recuperación. La decisión de conservar o ajustar esa intersección debe basarse en la revisión de los resultados, no solo en el volumen.

## Ampliación terminológica `0.9`

`0.9` mantuvo sin cambios la intersección conceptual de `0.8` y amplió únicamente el vocabulario de las facetas que podían no aparecer con sus descriptores generales:

- Imágenes: añade análisis/procesamiento de imagen, fotografía, cámara, datos hiperespectrales o multiespectrales, NIR, espectroscopía y reflectancia.
- Enfermedad: añade fungal, bacterial, viral, virus, blight, mildew, mold/mould, rot, wilt, canker y géneros como Botrytis, Fusarium, Alternaria y Phytophthora.
- Calidad: añade nutritional value, chemical composition, physicochemical properties, fruit/crop quality, azúcares, carbohidratos, proteínas, vitaminas, minerales, clorofila, carotenoides, fenólicos y antioxidantes.

La reducción ScienceDirect conserva las cinco facetas y ocho operadores, usando `image analysis`, `biotic stress` y `physicochemical properties` como alternativas representativas.

| Fuente | Resultado `0.9` | Estado |
|---|---:|---|
| Scopus | 669 | Ejecutada; revisar precisión por posible ruido terminológico |
| IEEE Xplore | No detectado | Ejecutada; verificar visualmente antes de exportar |
| ScienceDirect | 0 | Ejecutada; la reducción de ocho operadores sigue sin recuperar resultados |
| Web of Science | 330 | Ejecutada manualmente en Chrome normal; corrida auditada |

No se generaron exportes `0.9`. El salto de 11 a 669 resultados Scopus confirma que los términos ampliados evitan pérdidas importantes, pero también obliga a revisar una muestra antes de aprobar. `plant health`, `crop quality`, `camera` y `reflectance` son candidatos prioritarios para el análisis de ruido. En WoS, Chromium y Chrome gestionados por Playwright produjeron `Server.unexpectedError`; Chrome normal ejecutó la misma ecuación y devolvió 330 resultados. La corrida `wos_20260819T014246874967Z_canonical` registra la ejecución manual exacta. Una prueba mínima anterior produjo 518.313 resultados, pero no se incorporó porque correspondía únicamente a `TS=("machine learning")`.

## Candidata depurada `1.0`

La revisión histórica del método de facetas corrigió dos problemas de `0.9`: exigir enfermedad y calidad simultáneamente, y usar términos demasiado generales. `1.0` conservó las facetas iniciales:

```text
IA/modelado AND imágenes AND enfermedad AND tarea analítica AND cultivo
AND (severidad OR calidad nutricional/interna OR rendimiento)
```

Se retiraron términos con ruido observado, entre ellos `plant health`, `crop quality`, `camera`, `reflectance`, `assess`, `monitor`, `map`, `chlorophyll` y `moisture`. Se conservaron CNN, PLSR/quimiometría, modalidades visuales/espectrales, enfermedades foliares, cuantificación, analitos nutricionales y rendimiento.

| Fuente | Resultado `1.0` | Ejecución |
|---|---:|---|
| Scopus | 283 | Navegador institucional, sin filtros |
| IEEE Xplore | 79 | Command Search, sin filtros |
| ScienceDirect | 41 | Título/resumen/palabras clave, ocho operadores |
| Web of Science | 94 | Chrome normal, DOCUMENTS > QUERY BUILDER, sin filtros |

Estos son conteos piloto, no identificaciones PRISMA definitivas. No existen exportes `1.0`; la versión quedó supersedida antes de la descarga.

## Acciones requeridas

1. Iniciar sesión con cuenta personal Scopus dentro del perfil ya autenticado institucionalmente antes de intentar una exportación.
2. Ejecutar manualmente WoS si reaparece el reto; no automatizar ni eludir la verificación humana.
3. Exportar oficialmente cada corrida seleccionada con metadatos completos, cantidad y checksum.
4. Repetir la ingesta y deduplicación solo cuando los exportes de una misma versión estén completos y etiquetados.
5. No ejecutar el notebook EDA/RSL con datos mezclados o parciales.

## Enmiendas con ramas y perfiles (`1.1`-`1.2`)

El comportamiento de la rama de severidad en `1.0` motivó el cambio lógico de la versión `1.1`:

```text
T AND M AND P AND H AND ((D AND S) OR Q OR Y)
```

IEEE aceptó esa expansión y devolvió 1.004 resultados. Después, `1.2` parametrizó tres perfiles con vocabulario conceptual, sin algoritmos específicos:

| Fuente | Perfil `1.2` | Resultado sin filtros |
|---|---|---:|
| Scopus | expanded | 9.305 |
| IEEE Xplore | standard | 1.726 |
| Web of Science | expanded | 5.936, ejecución manual |
| ScienceDirect | core | 334 |

`1.2` demostró que los perfiles eran ejecutables, pero `crop*`, términos generales de calidad y rendimiento y una tarea global amplia excedían la capacidad acordada de cribado. No se exportó `1.2`.

Durante estas pruebas se obtuvo un CSV oficial IEEE `1.0` de 79/79 registros, registrado con SHA-256 en `search_export_log.csv`. Se conserva como piloto supersedido y no se mueve al directorio definitivo.

## Candidata compacta por perfiles `1.3`

`1.3` conserva la lógica de ramas, elimina algoritmos y especies específicos y asigna perfiles por capacidad de plataforma:

- `expanded`: Scopus y WoS, con raíces truncadas.
- `standard`: IEEE Xplore, con formas exactas.
- `core`: ScienceDirect, con ocho operadores.

Conteos canónicos sin filtros:

| Fuente | Perfil | Resultados | Corrida |
|---|---|---:|---|
| Scopus | expanded | 598 | `scopus_20260819T183247896286Z_canonical` |
| IEEE Xplore | standard | 80 | `ieee_20260819T183330234600Z_canonical` |
| Web of Science | expanded | 421 | `wos_20260819T183505149811Z_canonical` |
| ScienceDirect | core | 334 | `sciencedirect_20260819T183417382000Z_canonical` |

Los cuatro conteos están por debajo del máximo operativo de 600-700 registros por fuente. Ese límite expresa capacidad de cribado, no demuestra calidad de la ecuación. No existen exportes `1.3`.

## Enmienda terminológica `1.4`

`1.4` supersede `1.3` antes de la ejecución definitiva. Añade `artificial intellig*` al perfil `expanded` y `artificial intelligence` al perfil `standard` para alinear la búsqueda con las preguntas y con la jerarquía AI > ML > DL del IEEE Thesaurus. El perfil `core` conserva su cadena por el límite de ocho operadores.

Conteos canónicos sin filtros:

| Fuente | Perfil | Resultados | Cambio frente a `1.3` | Corrida válida |
|---|---|---:|---:|---|
| Scopus | expanded | 619 | +21 | `scopus_20260819T205036079224Z_canonical` |
| IEEE Xplore | standard | 86 | +6 | `ieee_20260819T205102300777Z_canonical` |
| Web of Science | expanded | 437 | +16 | `wos_20260819T210842581291Z_canonical` |
| ScienceDirect | core | 334 | 0 | `sciencedirect_20260819T205102338366Z_canonical` |

Las sesiones headless no mostraron los formularios institucionales y quedaron registradas como fallidas. Scopus, IEEE y ScienceDirect se ejecutaron después en Chrome visible. En WoS, la sesión gestionada devolvió `Server.unexpectedError` después de la verificación humana; la misma ecuación se ejecutó y confirmó manualmente en Chrome normal. No se descargaron exportes.

Los cuatro conteos permanecen por debajo del máximo operativo de 600-700 resultados por fuente. Esto confirma viabilidad de cribado, pero no exhaustividad.

## Acciones vigentes

1. Auditar los términos responsables del ruido y resolver la procedencia marcada como `pending`.
2. Registrar cualquier enmienda antes de exportar.
3. Descargar metadatos completos únicamente desde las interfaces oficiales y registrar conteos y SHA-256.
4. Ejecutar la ingesta con `--no-historical` solo cuando los cuatro exportes estén completos.

## Ampliación de tareas `1.5`

`1.5` añadió quimiometría/PLSR y detección/conteo como tareas precursoras adjudicadas. Los pilotos monolíticos sin filtros produjeron Scopus 1.638, IEEE Xplore 210, Web of Science 1.045 y ScienceDirect 334. Scopus y WoS excedieron el límite operativo previo; los conteos se conservan como diagnóstico y no autorizan exportes definitivos.

## Enmienda nutricional y tres ramas `1.6`

La composición nutricional, incluidos macro y micronutrientes, se restituyó como parte de Q. Para evitar ampliar la consulta monolítica y para evaluar cada resultado por separado, `1.6` ejecuta `severity`, `quality_nutrition` y `yield` en cada plataforma. Sus pilotos y totales deduplicados están pendientes; véase `17_enmienda_v1.6.md`.

## Reunificación monolítica `1.7`

Antes de pilotar `1.6`, se decidió que RQ1-RQ5 se representan mejor mediante una consulta por plataforma con resultados alternativos unidos por `OR`. `1.7` conserva la composición nutricional ampliada, evita duplicados entre ramas y reduce la ejecución a cuatro consultas. `1.6` no produjo conteos ni exportes.

| Fuente | Perfil | Resultados `1.7` | Corrida válida |
|---|---|---:|---|
| Scopus | expanded | 2.000 | `scopus_20260820T022435900437Z_canonical` |
| IEEE Xplore | standard | 275 | `ieee_20260820T022458682098Z_canonical` |
| Web of Science | expanded | 1.271 | `wos_20260820T022729280820Z_canonical` |
| ScienceDirect | core | 301 | `sciencedirect_20260820T021239897397Z_canonical` |

Todos los pilotos se ejecutaron sin filtros de fecha, idioma o tipo documental. WoS requirió Chrome normal porque la sesión gestionada devolvió `Server.unexpectedError`. No se produjeron exportes. Los volúmenes de Scopus y WoS superan la referencia operativa anterior, pero no se reducirá el alcance únicamente para alcanzar un número conveniente; primero se evaluará precisión y contribución de términos.

## Depuración nutricional diagnóstica `1.8`

`1.8` sustituyó componentes aislados como `protein*` y `mineral*` por parámetros explícitos como `protein content` y `mineral content`. Scopus bajó de 2.000 a 1.694 resultados sin filtros. Como seguía fuera del rango operativo, no se pilotaron las otras plataformas y la versión quedó supersedida.

## Candidata depurada `1.9`

El contraste histórico mostró que la expansión principal había comenzado en `1.5` con quimiometría/PLSR y detección/conteo como términos globales. `1.9` conserva esos métodos y tareas como elegibles y variables de extracción, pero recupera mediante AI/ML/DL y predicción/cuantificación. Mantiene la composición nutricional con parámetros calificados por `content`.

| Fuente | Perfil | Resultados `1.9` | Corrida válida |
|---|---|---:|---|
| Scopus | expanded | 636 | `scopus_20260820T023154134023Z_canonical` |
| IEEE Xplore | standard | 89 | `ieee_20260820T023222584517Z_canonical` |
| Web of Science | expanded | 445 | `wos_20260820T023345545512Z_canonical` |
| ScienceDirect | core | 301 | `sciencedirect_20260820T023222702972Z_canonical` |

Los cuatro pilotos se ejecutaron sin filtros y ninguno supera 700 registros. No se produjeron exportes. El siguiente control es estimar precisión por plataforma y comprobar en la muestra que la calificación `content` conserva estudios nutricionales pertinentes.
