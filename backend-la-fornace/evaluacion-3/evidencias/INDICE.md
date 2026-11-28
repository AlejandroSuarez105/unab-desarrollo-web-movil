# Índice de evidencias

Una carpeta por ejecución (`RUN01`, `RUN02`…). Dentro:

- `registro-RUNxx.md`: una fila por prueba con su estado, lo observado y los enlaces a sus evidencias. Arriba, el commit, la fecha y hora con zona, quién la ejecutó, el navegador y las versiones de MongoDB, Vault y ActiveMQ.
- `registro-RUNxx.json`: lo mismo, para que `scripts/resumen_e3.py` arme los resultados y la matriz.
- `Enn-PRxx-descripcion`: cada evidencia. El número es único dentro de la ejecución, así que `RUN02-E15` identifica un solo archivo. Tipos: captura (`.png`), solicitudes y respuestas del navegador (`solicitudes-y-respuestas.json`), logs del backend (`logs*.txt`) y consultas a la base (`bd-*.json`).
- `salida-consola.txt`: lo que mostró el script mientras corría.

Las evidencias de RUN01 (versión v3.0) se conservan tal cual, con sus fallas, y no se mezclan con las de la versión corregida.

Complemento: el video de seguimiento muestra los mismos logs por contenedor en Docker Compose (`impl/GUIA-EVIDENCIA-CONTENEDORES.md`).
