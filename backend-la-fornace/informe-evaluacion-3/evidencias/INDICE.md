# Índice de evidencias

| Carpeta | Versión | Qué es | Resultado |
| --- | --- | --- | --- |
| [`RUN01/`](RUN01/registro-RUN01.md) | v3.0 `db32693` | Línea base: PR01–PR20 | 18 aprobadas, 2 fallidas (PR02, PR12) |
| [`RUN02/`](RUN02/registro-RUN02.md) | v3.1 `039af58` | Primera ejecución final | 20 aprobadas |
| [`RUN03/`](RUN03/registro-RUN03.md) | v3.1 `039af58` | Segunda ejecución final | 20 aprobadas |
| [`RUN04/`](RUN04/) | v3.1 `039af58` | Regresión completa (`probar_todo.py`) | 193/193 local, 28/28 Compose |

Para encontrar una evidencia: `RUN02-E15` es el archivo `E15-…` dentro de `RUN02/`.

Cada carpeta RUN01 a RUN03 tiene:

- `registro-RUNxx.md`: una fila por prueba con su estado, lo observado y los enlaces a sus evidencias. Arriba, el commit, la fecha y hora con zona, quién la ejecutó, el navegador y las versiones de MongoDB, Vault y ActiveMQ.
- `registro-RUNxx.json`: lo mismo, para que `scripts/resumen_e3.py` arme los resultados y la matriz.
- `Enn-PRxx-descripcion`: cada evidencia. El número es único dentro de la ejecución, así que `RUN02-E15` identifica un solo archivo. Tipos: captura (`.png`), solicitudes y respuestas del navegador (`solicitudes-y-respuestas.json`), logs del backend (`logs*.txt`) y consultas a la base (`bd-*.json`).
- `salida-consola.txt`: lo que mostró el script mientras corría.

RUN04 guarda la salida de la batería completa (`resumen-pruebas.txt`, `entorno.txt` y la consola de cada parte). Los resultados por prueba están en `impl/tests/resultados/*.json` y las capturas del recorrido e2e y de Compose en `impl/tests/evidencia/`.

Las evidencias de RUN01 (versión v3.0) se conservan tal cual, con sus fallas, y no se mezclan con las de la versión corregida.

Complemento: el video de seguimiento muestra los mismos logs por contenedor en Docker Compose (`impl/GUIA-EVIDENCIA-CONTENEDORES.md`).
