# Paso 7. Adaptación a IEEE Xplore

## Fuente y salida

El renderizador de `thesaurus_builder.py` aplica `"All Metadata":` a cada término del árbol booleano.

Ecuaciones literales generadas:

- [`ecuaciones_generadas/ieee.md`](ecuaciones_generadas/ieee.md)

Estado: perfil `standard` `1.9` ejecutado sin filtros, 89 resultados, corrida `ieee_20260820T023222584517Z_canonical`. Se esperaron 20 segundos para permitir que la interfaz completara el conteo. No se produjo exporte.

## Justificación

IEEE Xplore es relevante para arquitecturas, sensores, IoT y despliegue. El uso de metadatos evita depender del texto completo y busca cubrir título, resumen y términos de indexación disponibles.

## Validaciones obligatorias

IEEE es la adaptación con mayor incertidumbre. Antes de producir archivos `.txt` se debe:

- Confirmar en Command Search el nombre y la puntuación literal del campo.
- Probar comodines dentro y fuera de frases.
- Verificar límites de términos y anidamiento.
- Comparar `All Metadata` con `Document Title`, `Abstract`, `Author Keywords` e `Index Terms`.
- Copiar al log la consulta realmente aceptada por la interfaz.

Si la interfaz modifica la serialización, debe corregirse el renderizador; no se editará el MD generado.

El primer piloto confirmó un máximo de 10 comodines totales. La adaptación `v0.2` eliminó comodines de IEEE y usó formas preferidas no truncadas. `v1.9` conserva formas exactas; esta diferencia debe reportarse como limitación sintáctica.
