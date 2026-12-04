# Paso 11. Links de consulta

Este documento registra los puntos de entrada autorizados por convenio de la Universidad Distrital. Las URLs permiten iniciar la autenticación institucional; no contienen credenciales ni garantizan que una sesión siga vigente.

## Universidad Distrital Francisco José de Caldas

| Base/plataforma | URL institucional | Estado | Configuración Playwright |
|---|---|---|---|
| Scopus | <https://www-scopus-com.bdigital.udistrital.edu.co/pages/search/publications?type=advanced> | SSO verificado; pilotos históricos ejecutados; exportación requiere cuenta personal Scopus | Configurada |
| IEEE Xplore | <https://ieeexplore-ieee-org.bdigital.udistrital.edu.co/Xplore/home.jsp> | Redirección SSO verificada; autenticación del perfil IEEE pendiente | Configurada |
| Web of Science Core Collection | <https://www-webofscience-com.bdigital.udistrital.edu.co/wos/woscc/advanced-search> | Proxy verificado: redirige al SSO institucional | Configurada |
| ScienceDirect | <https://www-sciencedirect-com.bdigital.udistrital.edu.co/search/advanced> | Proxy verificado: redirige al SSO institucional | Configurada |

## Flujo autorizado

1. Abrir la URL institucional con navegador visible.
2. Completar manualmente SSO y MFA.
3. Esperar a que Playwright detecte el formulario de búsqueda.
4. Ejecutar la ecuación canónica durante el piloto.
5. Revisar conteo y resultados antes de exportar.
6. Capturar la descarga oficial y registrar checksum.

Ejemplo:

```shell
python academic_search.py scopus \
  --canonical \
  --acknowledge-terms \
  --wait-for-login \
  --no-review-pause
```

## Seguridad

- Los perfiles se almacenan localmente en `.playwright_profiles/`, excluido por `.gitignore`.
- No guardar usuario, contraseña, códigos MFA, cookies ni tokens en archivos versionados.
- No automatizar el formulario de Microsoft ni otros proveedores de identidad.
- No evadir CAPTCHA, límites de exportación, controles anti-bot o condiciones contractuales.
- Cerrar o eliminar manualmente un perfil local cuando deba revocarse la sesión.

## Pendientes

- Confirmar la ruta de búsqueda avanzada posterior al SSO para Scopus e IEEE.
- Documentar fecha de verificación y comportamiento de cada sesión después del primer acceso satisfactorio.
