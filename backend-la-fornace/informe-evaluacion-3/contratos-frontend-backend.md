# Contratos frontend ↔ API Gateway

Salida de `scripts/revisar_contratos.py`. Busca en el frontend cada llamada `api("VERBO", "/ruta")` y `gql(...)` y la compara con la tabla de rutas del gateway (`common/fornace/routes.json`). Los campos y errores de cada ruta se comprueban en las pruebas PR01–PR20 y en las suites de la Unidad 2.

Llamadas del frontend: 35. Coinciden con una ruta publicada: 35. Sin ruta: 0.

| Llamada del frontend | Archivo | Ruta del gateway | Sistema y ruta interna | Acceso y roles | Resultado |
| --- | --- | --- | --- | --- | --- |
| GET /admin/clients | panel.js | R27 S27 | clients /admin/clients | autenticada administrador | coincide |
| POST /admin/clients | panel.js | R26 S26 | clients /admin/clients | autenticada administrador | coincide |
| PUT /admin/clients/{id} | panel.js | R28 S28 | clients /admin/clients/{id} | autenticada administrador | coincide |
| DELETE /admin/clients/{id} | panel.js | R29 S29 | clients /admin/clients/{id} | autenticada administrador | coincide |
| GET /admin/dispatch-orders | panel.js | R18 S18 | dispatch /admin/dispatch-orders | autenticada administrador,encargado_despachos | coincide |
| GET /admin/dispatch-orders/{id}/print | panel.js | R19 S19 | dispatch /admin/dispatch-orders/{pedidoId}/print | autenticada administrador,encargado_despachos | coincide |
| GET /admin/orders | panel.js | R16 S16 | orders /admin/orders | autenticada administrador,cajero_virtual,encargado_despachos | coincide |
| PATCH /admin/orders/{id}/status | panel.js | R17 S17 | orders /admin/orders/{id}/status | autenticada administrador,encargado_despachos | coincide |
| GET /admin/products | panel.js | R07 S07 | inventory /admin/products | autenticada administrador,dueno | coincide |
| GET /admin/reports/sales | panel.js | R34 S34 | payments /admin/reports/sales | autenticada administrador,dueno | coincide |
| GET /admin/sales | panel.js | R22 S22 | payments /admin/sales | autenticada administrador,cajero_virtual | coincide |
| GET /admin/users | panel.js | R31 S31 | auth /admin/users | autenticada administrador | coincide |
| POST /admin/users | panel.js | R30 S30 | auth /admin/users | autenticada administrador | coincide |
| PUT /admin/users/{id} | panel.js | R32 S32 | auth /admin/users/{id} | autenticada administrador | coincide |
| DELETE /admin/users/{id} | panel.js | R33 S33 | auth /admin/users/{id} | autenticada administrador | coincide |
| POST /auth/login | api.js | R01 S01 | auth /auth/login | anonima  | coincide |
| POST /auth/logout | api.js | R02 S02 | auth /auth/logout | autenticada administrador,cajero_virtual,cliente,dueno,encargado_despachos | coincide |
| POST /auth/register | registro.html | R03 S03 | clients /clients/register | anonima  | coincide |
| POST /auth/resend-verification | confirmar-correo.html | R05 S05 | auth /auth/resend-verification | anonima  | coincide |
| POST /auth/verify-email | confirmar-correo.html | R04 S04 | auth /auth/verify-email | anonima  | coincide |
| GET /clients/me | main.js, mi-cuenta.html | R24 S24 | clients /clients/me | autenticada cliente | coincide |
| PUT /clients/me | mi-cuenta.html | R25 S25 | clients /clients/me | autenticada cliente | coincide |
| POST /contact-messages | main.js | R35 S35 | notifications /contact-messages | anonima  | coincide |
| POST /graphql | mi-cuenta.html, mis-pedidos.html | R36 GQL | graphql /graphql | autenticada administrador,cajero_virtual,cliente,dueno,encargado_despachos | coincide |
| POST /orders | main.js | R12 S12 | orders /orders | autenticada cliente | coincide |
| GET /orders | mis-pedidos.html | R13 S13 | orders /orders | autenticada cliente | coincide |
| GET /orders/{id} | mis-pedidos.html, pago-retorno.html | R14 S14 | orders /orders/{id} | autenticada administrador,cajero_virtual,cliente,encargado_despachos | coincide |
| POST /orders/{id}/cancel | mis-pedidos.html | R15 S15 | orders /orders/{id}/cancel | autenticada cliente | coincide |
| POST /orders/{id}/payments | main.js | R20 S20 | payments /orders/{id}/payments | autenticada cliente | coincide |
| GET /orders/{id}/receipt | mis-pedidos.html | R23 S23 | payments /orders/{id}/receipt | autenticada administrador,cajero_virtual,cliente | coincide |
| GET /products | main.js, panel.js | R06 S06 | inventory /products | anonima  | coincide |
| POST /products | panel.js | R08 S08 | inventory /products | autenticada administrador,dueno | coincide |
| PUT /products/{id} | panel.js | R09 S09 | inventory /products/{id} | autenticada administrador,dueno | coincide |
| DELETE /products/{id} | panel.js | R10 S10 | inventory /products/{id} | autenticada administrador,dueno | coincide |
| PUT /products/{id}/stock | panel.js | R11 S11 | inventory /products/{id}/stock | autenticada administrador,dueno | coincide |

Rutas del gateway que el frontend no usa (1): `POST /payments/webhook`. `POST /payments/webhook` no la usa el navegador: la llama la plataforma de pago.

## Campos, tipos y errores

Esto lo revisamos a mano, leyendo lo que usa el frontend y lo que devuelve cada servicio. Cada fila se comprueba en una prueba.

| Contrato | Lo que usa el frontend | Lo que devuelve el backend | Se comprueba en |
| --- | --- | --- | --- |
| Formato de error | `error.codigo`, `error.mensaje`, `error.requestId` (`js/api.js`) | `err_body()` en `common/fornace/base.py`, igual en todos los sistemas | PR05, PR07, PR10 (el mensaje trae el código de soporte) |
| Inicio de sesión (S01) | `access_token`, `rol`, `nombre` | `access_token`, `token_type`, `expires_in`, `rol`, `nombre` | Todas las pruebas que inician sesión |
| Catálogo (S06) | `id`, `nombre`, `categoria`, `descripcion`, `precio` (número), `imagen`, `disponible`, `destacado` (inicio) | Los mismos campos; `precio` entero en pesos | PR01, PR14 (nombre y precio contra la base) |
| Crear pedido (S12) | `id` | `id`, `estado`, `items`, `total`, `direccionEntrega`, `creadoEn`, `expiraEn` | PR04, PR06 |
| Iniciar pago (S20) | `urlPago` | `pagoId`, `estado`, `urlPago`, `expiraEn` | PR04, PR18 |
| Detalle por GraphQL | `data.resumenPedido` y `errors[].extensions.code` | Esquema de `services/graphql_gateway/schema.js`; códigos `NO_ENCONTRADO`, `SUBSISTEMA_NO_DISPONIBLE`, `LIMITE_COSTO`, `CAMPO_NO_AUTORIZADO` | PR08, PR09, PR12, PR13, PR19 |
| Sesión vencida | Con 401 borra el token y avisa | El gateway responde 401 `TOKEN_INVALIDO` | PR10 |
