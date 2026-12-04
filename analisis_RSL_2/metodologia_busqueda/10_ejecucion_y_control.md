# Paso 10. Ejecución y control de cambios

## Ejecución completa para consolidación

Por cada fuente:

1. Abrir la interfaz/plataforma definida.
2. Copiar la ecuación congelada, no reconstruirla manualmente.
3. Aplicar solo filtros protocolarios.
4. Registrar fecha/hora, base, plataforma, versión y ecuación exacta.
5. Registrar resultados informados antes de exportar.
6. Exportar metadatos completos en el formato acordado.
7. Nombrar el archivo con fuente, versión y fecha ISO.
8. Calcular SHA-256.
9. Verificar que el número importado concuerde con el exportado o explicar la diferencia.

Ejemplo:

```text
scopus_v1.9_2026-08-20_part-001.csv
wos_v1.9_2026-08-20_part-001.xlsx
ieee_v1.9_2026-08-20_part-001.csv
sciencedirect_v1.9_2026-08-20_part-001.bib
```

## Registro mínimo

`search_log.csv` debe contener:

```text
search_run_id,search_family_id,subquery_id,source_type,database,platform,
searched_at_utc,query_version,query_exact,date_range,languages,document_types,
other_filters,results_reported,export_file,export_format,records_exported,
sha256,responsible,status,notes
```

## Playwright

`academic_search.py` es un asistente de ejecución, no la fuente metodológica. `--canonical` obtiene la consulta única adaptada a la base. Cada plataforma genera una corrida y deja vacíos `search_family_id` y `subquery_id`. No debe:

- Alterar la ecuación ni omitir sus facetas obligatorias.
- Corregir o simplificar silenciosamente la consulta.
- Evadir SSO, MFA, CAPTCHA, paywalls o límites.
- Interpretar una descarga parcial como corpus completo.

Con `--wait-for-login`, una verificación humana mantiene la ventana abierta hasta `--verification-timeout` para permitir resolución manual. La automatización solo comprueba que el mensaje de bloqueo desaparezca y después reanuda la búsqueda; no hace clic ni completa el reto.

Los exportes se registran por separado en `search_export_log.csv`, porque una corrida puede requerir varias partes. IEEE admite exportación oficial automatizada solo para conjuntos pequeños y con conteo confirmado; las demás plataformas permanecen supervisadas mientras no exista validación equivalente.

## Versionado

Cada cambio de estrategia debe registrar:

- Versión anterior y nueva.
- Fecha y responsable.
- Término, operador, campo o filtro modificado.
- Evidencia que motivó el cambio.
- Efecto sobre alineación, procedencia terminológica, sintaxis y conteos.
- Si afecta corridas previas y exige repetirlas.

No sobrescribir exportes ni eliminar consultas descartadas. Marcar su estado (`candidate`, `piloted`, `approved`, `superseded`, `executed`).

## Actualización

Para actualizar la RSL, conservar la estrategia aprobada y documentar si se repite todo el periodo o se usa un intervalo incremental. Si cambia una ecuación por evolución terminológica o de plataforma, evaluar si la búsqueda completa debe repetirse para mantener comparabilidad.

## Control de avance

La captura y consolidación pueden comenzar cuando la versión esté congelada, las cuatro plataformas hayan aceptado la sintaxis y existan conteos auditables. Antes de ingerir se debe resolver:

- Verificación final de los formatos oficiales de exportación por plataforma.
- Permiso institucional para automatización asistida con Playwright.
- Exportación completa de cada conjunto, incluida la conciliación de partes y conteos.

Las cuatro consultas `v2.2-candidate` fueron aceptadas y ejecutadas. Sus exportes se conciliaron y la ingesta aislada produjo el corpus operativo de 766 registros únicos. Esto no convierte los registros recuperados en estudios incluidos.

Las versiones anteriores se conservan para reproducibilidad. Si una actualización futura cambia una ecuación, debe crear una nueva versión, repetir las corridas afectadas y mantener intactos los exportes e ingestas existentes.
