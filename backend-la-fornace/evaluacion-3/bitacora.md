# Bitácora de integración

## Incrementos

| Incremento | Fecha | Versión o commit | Flujo | Diferencia de contrato encontrada | Cambio realizado | Prueba asociada | Estado | Siguiente acción |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| I0 Línea base | 2026-11-11 | `72f8a2d` | Todos | — | Backend seguro y frontend de 12 páginas de la Unidad 2, ya conectados al API Gateway. | Unidad 2: 193/193 local y 28/28 Docker Compose | Cerrado | Validar desde el frontend con criterios y evidencias unidas. |
| I1 Logs por contenedor | 2026-11-21 | se anota al subir | F01, F04, F05 | — | Cada contenedor escribe una línea por decisión, con el mismo `requestId`: el gateway pide validación a Auth y enruta, Auth valida el token, el backend acepta o rechaza el secreto, y orders e inventory registran sus cambios en la base. | `compose.py evidencia` (7 llamadas) y video de seguimiento | Cerrado | Usar esos logs como evidencia en PR01–PR20. |
| I2 Contratos y protocolo | 2026-11-22 | v3.0, se anota al subir | Todos | Ninguna: 35 llamadas del frontend, todas con ruta y verbo publicados en el gateway ([contratos](contratos-frontend-backend.md)) | `scripts/revisar_contratos.py` (rutas y verbos) más la revisión a mano de campos y errores, protocolo v1 (CA01–CA28), `tests/validar_e3.py` (PR01–PR20), `probar_todo.py --e3` y `scripts/resumen_e3.py`. | RUN01 | En curso | Ejecutar RUN01 en el equipo con MongoDB, Vault y ActiveMQ reales. |
| I3 Correcciones | | v3.1 | | | Según las incidencias de RUN01. | Prueba que falló + regresión | Pendiente | |

## Incidencias

| ID | Ejecución y evidencia de origen | Impacto | Causa (confirmada o hipótesis) | Corrección | Versión | Nueva ejecución | Regresión | Estado final |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | | |

Se completa con lo que encuentre RUN01. Los resultados de RUN01 no se borran ni se mezclan con los de la versión corregida. Solo cuentan como evidencia las ejecuciones hechas con el stack declarado (MongoDB 7, Vault, ActiveMQ Classic 6.2 y los servicios del proyecto).

## Cambios del protocolo

| Versión | Fecha | Cambio | Motivo | Pruebas a repetir |
| --- | --- | --- | --- | --- |
| v1 | 2026-11-22 | Versión inicial (CA01–CA28, PR01–PR20). | — | — |
