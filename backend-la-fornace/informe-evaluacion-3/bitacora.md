# Bitácora de integración

## Incrementos

| Incremento | Fecha | Versión o commit | Flujo | Diferencia de contrato encontrada | Cambio realizado | Prueba asociada | Estado | Siguiente acción |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| I0 Línea base | 2026-11-11 | `72f8a2d` | Todos | — | Backend seguro y frontend de 12 páginas de la Unidad 2, ya conectados al API Gateway. | Unidad 2: 193/193 local y 28/28 Docker Compose | Cerrado | Validar desde el frontend con criterios y evidencias unidas. |
| I1 Logs por contenedor | 2026-11-21 | `db32693` (subido junto con I2) | F01, F04, F05 | — | Cada contenedor escribe una línea por decisión, con el mismo `requestId`: el gateway pide validación a Auth y enruta, Auth valida el token, el backend acepta o rechaza el secreto, y orders e inventory registran sus cambios en la base. | `compose.py evidencia` (7 llamadas) y video de seguimiento | Cerrado | Usar esos logs como evidencia en PR01–PR20. |
| I2 Contratos y protocolo | 2026-11-22 | `db32693` (v3.0) | Todos | Ninguna: 35 llamadas del frontend, todas con ruta y verbo publicados en el gateway ([contratos](contratos-frontend-backend.md)) | `scripts/revisar_contratos.py` más la revisión a mano de campos y errores, protocolo v1 (CA01–CA28), `tests/validar_e3.py` (PR01–PR20), `probar_todo.py --e3` y `scripts/resumen_e3.py`. | RUN01 (2026-11-27): 18/20 | Cerrado | Corregir INC-01 e INC-02. |
| I3 Correcciones | 2026-11-27 | `039af58` (v3.1) | F01, F05 | — | INC-01: el catálogo y el carrito muestran el error con Reintentar. INC-02: el detalle avisa cuando GraphQL trae datos parciales. Solo cambian `frontend/js/main.js` y `frontend/mis-pedidos.html`. | RUN02 y RUN03: 20/20 | Cerrado | Regresión completa. |
| I4 Cierre | 2026-11-27 | `039af58` | Todos | — | Sin cambios de código. | RUN04: 193/193 local y 28/28 Compose | Cerrado | Resultados, indicadores y matriz con `resumen_e3.py`. |

## Incidencias

| ID | Ejecución y evidencia de origen | Impacto | Causa (confirmada o hipótesis) | Corrección | Versión | Nueva ejecución | Regresión | Estado final |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INC-01 | RUN01, PR02 (RUN01-E05 a E08) | Con inventory caído el menú dice "No hay productos disponibles por ahora" y el carrito queda en blanco con total $0. El cliente no sabe que es una falla pasajera. | Confirmada: `cargarCatalogo()` devolvía una lista vacía cuando fallaba y las pantallas no distinguían error de menú vacío. | Guardar el error (`ERROR_CATALOGO`) y mostrarlo en menú, combos y carrito con Reintentar. | `039af58` | RUN02 y RUN03, PR02 aprobada (RUN02-E05, E06) | RUN04 sin cambios: 221/221 | Cerrada |
| INC-02 | RUN01, PR12 (RUN01-E50 a E53) | Con inventory caído el detalle del pedido se ve completo, sin avisar que faltan datos. | Confirmada: `verDetalle` usaba `data` e ignoraba `errors` cuando venían juntos. | Aviso "Parte de la información no está disponible ahora" si llega `SUBSISTEMA_NO_DISPONIBLE`. | `039af58` | RUN02 y RUN03, PR12 aprobada (RUN02-E50) | RUN04 sin cambios: 221/221 | Cerrada |
| OBS-01 | RUN01-E05 | Los avisos de error salen en verde, igual que los de éxito. No rompe ningún criterio. | Confirmada: `mostrarToast()` tiene un solo estilo. | No se corrigió en esta unidad. | — | — | — | Abierta (mejora) |

Los resultados de RUN01 no se borran ni se mezclan con los de la versión corregida. Solo cuentan como evidencia las ejecuciones hechas con el stack declarado (MongoDB, Vault, ActiveMQ Classic 6.2 y los servicios del proyecto).

## Cambios del protocolo

| Versión | Fecha | Cambio | Motivo | Pruebas a repetir |
| --- | --- | --- | --- | --- |
| v1 | 2026-11-22 | Versión inicial (CA01–CA28, PR01–PR20). | — | — |

El protocolo no cambió entre RUN01 y RUN03: la versión v3.1 corrigió el sistema, no las pruebas.
