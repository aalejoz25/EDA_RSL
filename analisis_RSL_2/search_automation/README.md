# Busquedas academicas asistidas con Playwright

Este ejecutor abre la interfaz oficial de Scopus, IEEE Xplore, Web of Science o ScienceDirect, conserva una sesion local por plataforma, completa la ecuacion, ejecuta la busqueda y registra la corrida. No evade login, SSO, MFA, CAPTCHA, paywalls ni limites de exportacion.

## Instalacion

Desde `analisis_RSL_2/`:

```shell
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Verifique primero que la licencia institucional y los terminos de la plataforma permiten el uso previsto. Elsevier puede restringir busquedas o descargas automatizadas aun cuando se use un navegador real.

## Uso

Puede proporcionar una ecuación explícita desde un archivo de texto versionado. Valide la configuración sin abrir el navegador:

```shell
python academic_search.py scopus --query-file queries/scopus.txt --validate-only
```

Para inspeccionar la consulta única de la estrategia canónica:

```shell
python academic_search.py scopus --canonical --validate-only
python academic_search.py sciencedirect --canonical --validate-only
```

`--canonical` resuelve una consulta para la base elegida. Scopus/WoS usan raíces truncadas, IEEE formas exactas y ScienceDirect una expresión core representativa de ocho operadores en **Title, abstract or author-specified keywords**.

Para inspeccionar la candidata sin alterar `v1.9`:

```shell
python academic_search.py scopus --canonical --strategy v2.0-candidate --validate-only
python academic_search.py sciencedirect --canonical --strategy v2.0-candidate --validate-only
python academic_search.py sciencedirect --canonical --strategy v2.0-candidate --subquery severity --validate-only
python academic_search.py sciencedirect --canonical --strategy v2.2-candidate --validate-only
```

ScienceDirect devuelve nueve subconsultas candidatas. En modos manuales que registran un solo conteo, `--subquery` es obligatorio. Los filtros de tipo documental indicados en las ecuaciones generadas deben aplicarse en la interfaz y registrarse literalmente mediante `--filters`.

Ejecute una busqueda visible:

```shell
python academic_search.py scopus \
  --query-file queries/scopus.txt \
  --filters "Sin limites de fecha o idioma" \
  --acknowledge-terms
```

Para capturar un archivo exportado, agregue `--capture-export`. Después de ejecutar la búsqueda, el asistente queda escuchando las descargas: configure manualmente en la interfaz el conjunto completo, formato y campos y confirme allí la descarga. Playwright guardará el archivo y calculará su SHA-256; no hace falta volver a la terminal.

```shell
python academic_search.py wos \
  --query-file queries/wos.txt \
  --capture-export \
  --acknowledge-terms
```

IEEE Xplore y ScienceDirect disponen además de `--auto-export` para conjuntos con conteo confirmado por debajo de `--auto-export-max`. Usa el diálogo oficial, no selecciona resultados parciales y omite la descarga si falta el conteo, es cero o excede el umbral. ScienceDirect admite `--auto-export-format BibTeX` o `RIS`:

```shell
python academic_search.py ieee \
  --canonical \
  --auto-export \
  --auto-export-max 200 \
  --export-fields "CSV oficial IEEE Xplore" \
  --wait-for-login \
  --no-review-pause \
  --acknowledge-terms

python academic_search.py sciencedirect \
  --canonical --strategy v2.2-candidate \
  --auto-export --auto-export-max 50 --auto-export-format BibTeX \
  --wait-for-login --no-review-pause --acknowledge-terms
```

`--canonical` importa por defecto `v1.9` desde `thesaurus_builder.py`; `--strategy` selecciona explícitamente una candidata versionada. `legacy/strategy/static.py` conserva únicamente ecuaciones históricas. `--query` y `--query-file` permiten pruebas explícitas sin redefinir una estrategia.

Para diagnóstico automatizado sin exportación puede usar `--headless --no-login-pause --no-review-pause`. Este modo no resuelve autenticación ni CAPTCHA y no sustituye una corrida supervisada.

Para acceso institucional interactivo, use `--wait-for-login`. El navegador esperará el formulario mientras el usuario completa SSO/MFA. Si después aparece CAPTCHA o verificación humana, también esperará hasta `--verification-timeout` (diez minutos por defecto) para que el usuario la resuelva manualmente y luego continuará. El ejecutor nunca interactúa con el reto. El perfil persistente reutilizará la sesión mientras siga vigente.

En Scopus, el acceso institucional y la cuenta personal Elsevier son autenticaciones diferentes. `--wait-for-login` solo garantiza que el formulario suscrito esté disponible; antes de usar `--capture-export`, confirme visualmente que la cuenta Elsevier inició sesión y que la acción `Export` está habilitada. Un intento sin descarga por falta de esta sesión no debe corregirse aumentando indefinidamente el timeout.

Para diagnosticar un control de búsqueda, `--manual-search` rellena la ecuación y espera que el usuario pulse el botón oficial. Esta modalidad confirmó en WoS que DOCUMENTS y QUERY BUILDER estaban activos, pero el backend devolvió `Server.unexpectedError` incluso con una consulta mínima.

Si una plataforma funciona en Chrome normal pero rechaza todo navegador gestionado por Playwright, use `--system-browser`. El modo copia la ecuación al portapapeles mediante `wl-copy` y abre `google-chrome` sin automatización. El usuario pega, busca y exporta oficialmente; la acción no se registra como ejecutada hasta confirmar conteo y archivo.

```shell
python academic_search.py wos --canonical --system-browser --acknowledge-terms
```

Después de confirmar la ecuación y el conteo en el navegador normal, regístrelos sin simular otra ejecución:

```shell
python academic_search.py wos --canonical --record-manual-count 330 \
  --filters "Sin filtros; ejecución manual en Chrome del sistema"
```

## Artefactos

- `search_automation/search_log.csv`: fecha, plataforma, ecuacion exacta, filtros, conteo detectado, exporte y checksum.
- `search_automation/search_export_log.csv`: una fila por archivo, vinculada con `search_run_id`, tamaño, rango, formato y SHA-256.
- `csv/search_exports/`: árbol de exportes oficiales. Los definitivos aprobados se depositarán en el directorio de la versión finalmente aprobada; no se mueven los pilotos ya registrados.
- `.playwright_profiles/`: cookies y estado local. Esta carpeta se ignora y nunca debe compartirse.

El conteo se extrae de la interfaz como ayuda y puede fallar si cambia el idioma o el sitio. Si el log indica que no fue detectado, compruebelo y complete una correccion auditable; no reemplace silenciosamente la fila original. Los retos humanos conocidos se registran con estado `blocked` y deben resolverse manualmente antes de repetir la corrida.

## Mantenimiento

Los localizadores accesibles y sus alternativas estan en `search_automation/databases.json`. Ante un cambio de interfaz, ajuste primero ese archivo. No agregue selectores destinados a controles anti-bot ni automatice retos de acceso.

## Unificación

Después de descargar exportes, ejecute:

```shell
python ingest_references.py
```

Sin argumentos, el script descubre todos los archivos compatibles bajo `csv/search_exports/`, incluidos pilotos. Si `1.9` es aprobada, use `python ingest_references.py --no-historical --export-dir csv/search_exports/definitive/v1.9 --run-id ingest_YYYYMMDD_v19_definitive`. Los artefactos auditables quedan bajo `ingestion_runs/<run_id>/`.
