# Paso 6. Adaptación a Web of Science Core Collection

## Fuente y salida

El renderizador de `thesaurus_builder.py` serializa la consulta única como `TS=(...)`. Esto corrige el generador histórico, que comentaba el uso de `TS` pero no lo incluía en su salida.

Ecuaciones literales generadas:

- [`ecuaciones_generadas/wos.md`](ecuaciones_generadas/wos.md)

Estado: perfil `expanded` `1.9` ejecutado manualmente sin filtros en Chrome del sistema, 445 resultados, corrida `wos_20260820T023345545512Z_canonical`. Se usó el flujo manual por el antecedente reproducido de `Server.unexpectedError` en sesiones gestionadas. No se produjo exporte.

## Justificación

`TS` busca en título, resumen, palabras clave de autor y Keywords Plus. Se evita All Fields para limitar ruido y mantener una cobertura comparable con Scopus.

## Validaciones pendientes

- Probar el efecto de comillas y truncamiento sobre lematización.
- Evaluar `NEAR/x` solo mediante comparación piloto.
- Registrar explícitamente base (`Web of Science Core Collection`) y plataforma (`Web of Science`).
- Confirmar que la interfaz acepta profundidad y longitud de la ecuación.
