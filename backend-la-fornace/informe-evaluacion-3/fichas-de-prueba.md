# Fichas de prueba (protocolo v1, 2026-11-22)

Las 20 pruebas de los recorridos críticos. Las corre `impl/tests/validar_e3.py` en este orden, en una misma ejecución que parte desde el estado inicial (`python probar_todo.py --e3=RUNxx`). Cada ejecución escribe lo observado y las evidencias en `evidencias/RUNxx/`. Lo esperado se fijó antes de ejecutar.

Entorno común: modo local, versión registrada en cada ejecución (commit), navegador Chromium de Playwright, datos de `scripts/seed.py`.

## PR01

| Campo | Contenido |
| --- | --- |
| Identificación | PR01 · flujo F01 · RF1, RF7 · CA01 · Escritorio 1366×768 |
| Precondiciones | Visitante sin sesión. Semilla recién cargada (12 productos). inventory activo. |
| Procedimiento | 1. Abrir `menu.html`. 2. Leer nombre y precio de cada tarjeta. |
| Resultado esperado | El menú lista los mismos nombres y precios que `inventory_db.productos` (no retirados, sin combos). `GET /api/v1/products` responde 200. |
| Verificación | Captura del menú; solicitudes y respuestas del navegador con `X-Request-Id`; logs con ese requestId (gateway e inventory); consulta a `inventory_db.productos`. |
| Restauración | No cambia datos. |

## PR02

| Campo | Contenido |
| --- | --- |
| Identificación | PR02 · flujo F01 · RF1 · CA02 · Escritorio 1366×768 |
| Precondiciones | Visitante. inventory detenido por el script (`stack.py stop inventory`). |
| Procedimiento | 1. Con inventory activo, agregar un producto al carrito. 2. Detener inventory. 3. Abrir `menu.html` y esperar 1,5 s. 4. Abrir `carrito.html` y esperar 1,5 s. 5. Reiniciar inventory al terminar, aunque la prueba falle. |
| Resultado esperado | `GET /products` responde 503. El menú muestra un mensaje de error comprensible y no dice "No hay productos disponibles por ahora". El carrito muestra el mensaje de error en vez de quedar en blanco. |
| Verificación | Capturas del menú y del carrito; solicitudes y respuestas con su estado; logs del gateway con el requestId del 503. |
| Restauración | El script reinicia inventory. |

## PR03

| Campo | Contenido |
| --- | --- |
| Identificación | PR03 · flujo F01 · RF1 · CA03 · Escritorio 1366×768 |
| Precondiciones | Justo después de PR02, con inventory reiniciado. |
| Procedimiento | 1. Abrir `menu.html` en una sesión nueva del navegador. |
| Resultado esperado | El menú vuelve a mostrar productos sin reiniciar el frontend ni el gateway. |
| Verificación | Captura; solicitudes y respuestas del navegador. |
| Restauración | No cambia datos. |

## PR04

| Campo | Contenido |
| --- | --- |
| Identificación | PR04 · flujo F04 · RF1, RF2, RF4, RF8 · CA04 · Escritorio 1366×768 |
| Precondiciones | Cuenta `camila@ejemplo.cl` (cliente, con dirección en Maipú). Stock inicial de la semilla. |
| Procedimiento | 1. Iniciar sesión en el modal. 2. Agregar los dos primeros productos del menú. 3. Ir al carrito y anotar el total. 4. Confirmar. 5. En la pasarela de prueba, Aprobar. 6. Leer el mensaje de retorno. 7. Abrir otra sesión del navegador, iniciar sesión y abrir Mis pedidos. |
| Resultado esperado | Mensaje "Pago confirmado". En `orders_db` el pedido queda `pagado` con el mismo total que mostró el carrito. Exactamente 1 venta del pedido en `payments_db.ventas`. El stock de cada producto baja en 1. En la otra sesión el pedido aparece como Pagado. |
| Verificación | Capturas (carrito, pasarela, retorno, mis pedidos en la otra sesión); solicitudes y respuestas; logs del `POST /orders` por su requestId; consulta a pedidos, ventas y stock antes y después. El número de pedido une todo. |
| Restauración | La siguiente ejecución parte de la semilla (`--e3` borra las bases). |

## PR05

| Campo | Contenido |
| --- | --- |
| Identificación | PR05 · flujo F04 · RF2 · CA05 · Escritorio 1366×768 |
| Precondiciones | Cuenta `pedro@ejemplo.cl`. |
| Procedimiento | 1. Iniciar sesión. 2. Agregar dos productos. 3. En el carrito, cambiar la comuna a "Providencia". 4. Confirmar. |
| Resultado esperado | `POST /orders` responde 422 `FUERA_DE_COBERTURA`. El carrito muestra "Solo despachamos dentro de 3 km del local". La cantidad de pedidos en la base no cambia. |
| Verificación | Captura; solicitudes y respuestas; logs por requestId; conteo de `orders_db.pedidos` antes y después. |
| Restauración | No crea datos. |

## PR06

| Campo | Contenido |
| --- | --- |
| Identificación | PR06 · flujo F04 · RF1 · CA06 · Escritorio 1366×768 |
| Precondiciones | Cuenta `pedro@ejemplo.cl` con sesión iniciada en el navegador. |
| Procedimiento | 1. Desde la página, con la sesión del navegador, enviar dos veces `POST /orders` con el mismo cuerpo y la misma `Idempotency-Key`. |
| Resultado esperado | Las dos respuestas traen el mismo número de pedido. La base suma un solo pedido. |
| Verificación | Llamadas con sus requestId; logs de cada envío; conteo de pedidos antes y después. |
| Restauración | El pedido pendiente vence solo a los 15 minutos. |

## PR07

| Campo | Contenido |
| --- | --- |
| Identificación | PR07 · flujo F04 · RF1, RF2 · CA07 · Escritorio 1366×768 |
| Precondiciones | Cuenta `pedro@ejemplo.cl`. Carrito con dos productos. |
| Procedimiento | 1. Con el carrito listo, detener inventory. 2. Confirmar y leer el error. 3. Reiniciar inventory. 4. Confirmar otra vez el mismo carrito. |
| Resultado esperado | Primer intento: error en el carrito y ningún pedido nuevo. Segundo intento: llega a la pasarela y se crea exactamente un pedido. |
| Verificación | Capturas de los dos intentos; solicitudes y respuestas (503 y 201); logs de ambos `POST /orders`; conteo de pedidos en los tres momentos. |
| Restauración | El script reinicia inventory. |

## PR08

| Campo | Contenido |
| --- | --- |
| Identificación | PR08 · flujo F05 · RF3, RF12 · CA08 · Escritorio 1366×768 |
| Precondiciones | Cuenta `camila@ejemplo.cl` con el pedido pagado de PR04. |
| Procedimiento | 1. Iniciar sesión. 2. Abrir Mis pedidos. 3. Ver detalle del primer pedido. |
| Resultado esperado | Una sola llamada `POST /graphql` con 200. El detalle muestra el mismo estado y total que `orders_db`. |
| Verificación | Captura del detalle; solicitudes y respuestas; logs de gateway, GraphQL, orders e inventory con el requestId; consulta del pedido. |
| Restauración | No cambia datos. |

## PR09

| Campo | Contenido |
| --- | --- |
| Identificación | PR09 · flujo F05 · RF12 · CA09 · Escritorio 1366×768 |
| Precondiciones | Pedido de camila (de PR04). Cuenta `pedro@ejemplo.cl`. |
| Procedimiento | 1. Iniciar sesión como Pedro. 2. Desde la página, con su sesión, pedir el pedido de Camila por REST y por GraphQL, e intentar anularlo. |
| Resultado esperado | REST 404 `NO_ENCONTRADO`, GraphQL `NO_ENCONTRADO`, anular 404, igual que un pedido que no existe. El pedido de Camila no cambia en la base. |
| Verificación | Llamadas; logs por requestId; el pedido en la base antes y después. |
| Restauración | No cambia datos. |

## PR10

| Campo | Contenido |
| --- | --- |
| Identificación | PR10 · flujo F05 · RF12 · CA10 · Escritorio 1366×768 |
| Precondiciones | Sin sesión; después, cuenta `camila@ejemplo.cl`. |
| Procedimiento | 1. Sin sesión, abrir `mis-pedidos.html`. 2. Iniciar sesión y abrir Mis pedidos. 3. Vencer las sesiones de Camila en `auth_db.sesiones` (fecha de vencimiento en el pasado, como si pasaran los 15 minutos). 4. Recargar. |
| Resultado esperado | Paso 1: redirige a `index.html?login=1`. Paso 4: el API responde 401, el frontend borra el token y muestra "Tu sesión venció". |
| Verificación | Capturas de los dos casos; las sesiones en la base después de vencerlas (sin el hash del token); solicitudes y respuestas (401); logs del 401. |
| Restauración | Las sesiones vencidas no se reutilizan: la prueba siguiente inicia sesión de nuevo. |

## PR11

| Campo | Contenido |
| --- | --- |
| Identificación | PR11 · flujo F14 · RF9, RF12 · CA11 · Escritorio 1366×768 |
| Precondiciones | Cuenta `pedro@ejemplo.cl` (cliente). |
| Procedimiento | 1. Abrir `panel.html`. 2. Desde la página, pedir el reporte de ventas de hoy. |
| Resultado esperado | El panel devuelve al inicio. El reporte responde 403 `SIN_PERMISO`. |
| Verificación | Captura; solicitudes y respuestas; logs del gateway con la denegación. |
| Restauración | No cambia datos. |

## PR12

| Campo | Contenido |
| --- | --- |
| Identificación | PR12 · flujo F05 · RF3 · CA12 · Escritorio 1366×768 |
| Precondiciones | Cuenta `camila@ejemplo.cl` con pedidos. inventory detenido por el script. |
| Procedimiento | 1. Abrir Mis pedidos. 2. Detener inventory. 3. Ver detalle. 4. Reiniciar inventory. |
| Resultado esperado | GraphQL devuelve el pedido con error `SUBSISTEMA_NO_DISPONIBLE` en los productos. La pantalla avisa que falta información y no muestra el detalle como si estuviera completo. |
| Verificación | Captura; respuesta GraphQL (códigos de error); logs. |
| Restauración | El script reinicia inventory. |

## PR13

| Campo | Contenido |
| --- | --- |
| Identificación | PR13 · flujo F05 · RF12 · CA13 · Escritorio 1366×768 |
| Precondiciones | Cuenta `camila@ejemplo.cl`. |
| Procedimiento | 1. Desde la página, con su sesión, enviar una consulta con tres alias del detalle completo. |
| Resultado esperado | Error `LIMITE_COSTO` y ningún dato. |
| Verificación | Respuesta GraphQL; solicitudes y respuestas; logs. |
| Restauración | No cambia datos. |

## PR14

| Campo | Contenido |
| --- | --- |
| Identificación | PR14 · flujo F01 · RF1, RF7 · CA01 · Móvil 390×844 (emulado) |
| Precondiciones | Igual que PR01. |
| Procedimiento | Igual que PR01. |
| Resultado esperado | Igual que PR01. En móvil se exige además que la página no se desplace hacia el lado (`scrollWidth ≤ innerWidth`). |
| Verificación | Igual que PR01. |
| Restauración | Igual que PR01. |

## PR15

| Campo | Contenido |
| --- | --- |
| Identificación | PR15 · flujo F04 · RF1, RF2, RF4, RF8 · CA04 · Móvil 390×844 (emulado) |
| Precondiciones | Igual que PR04, después de las anteriores. |
| Procedimiento | Igual que PR04, abriendo el menú plegable para iniciar sesión. |
| Resultado esperado | Igual que PR04, en el carrito y en el retorno. En móvil se exige además que la página no se desplace hacia el lado (`scrollWidth ≤ innerWidth`). |
| Verificación | Igual que PR04. |
| Restauración | Igual que PR04. |

## PR16

| Campo | Contenido |
| --- | --- |
| Identificación | PR16 · flujo F05 · RF3, RF12 · CA08 · Móvil 390×844 (emulado) |
| Precondiciones | Igual que PR08. |
| Procedimiento | Igual que PR08. |
| Resultado esperado | Igual que PR08. En móvil se exige además que la página no se desplace hacia el lado (`scrollWidth ≤ innerWidth`). |
| Verificación | Igual que PR08. |
| Restauración | Igual que PR08. |

## PR17

| Campo | Contenido |
| --- | --- |
| Identificación | PR17 · flujo F04 · RF2 · CA05 · Móvil 390×844 (emulado) |
| Precondiciones | Igual que PR05. |
| Procedimiento | Igual que PR05, en el teléfono. |
| Resultado esperado | Igual que PR05: el mensaje de cobertura se ve en la pantalla del teléfono. En móvil se exige además que la página no se desplace hacia el lado (`scrollWidth ≤ innerWidth`). |
| Verificación | Igual que PR05. |
| Restauración | Igual que PR05. |

## PR18

| Campo | Contenido |
| --- | --- |
| Identificación | PR18 · flujo F04 · RF2, RF4 · CA26 · Escritorio 1366×768 |
| Precondiciones | Cuenta `camila@ejemplo.cl`. |
| Procedimiento | 1. Comprar y aprobar el pago como en PR04. 2. En el retorno, volver atrás con el navegador a la pasarela. 3. Presionar otra vez "Aprobar pago". |
| Resultado esperado | La plataforma envía un segundo aviso firmado del mismo pago. En `payments_db.eventos` quedan 2 avisos; hay 1 sola venta; el pago sigue aprobado; el pedido, pagado; el stock bajó una sola vez. |
| Verificación | Capturas de la pasarela y del segundo retorno; consulta a pagos, avisos, ventas y stock; logs de los dos avisos (los envía la pasarela, así que se buscan en el log de payments por hora). |
| Restauración | La siguiente ejecución parte de la semilla. |

## PR19

| Campo | Contenido |
| --- | --- |
| Identificación | PR19 · flujo F05 · RF12 · CA27 · Escritorio 1366×768 |
| Precondiciones | Cuenta `camila@ejemplo.cl` con un pedido propio. |
| Procedimiento | 1. Desde la página, con su sesión, pedir por GraphQL el campo `clienteNombre` (solo para el personal) de su propio pedido. |
| Resultado esperado | Error `CAMPO_NO_AUTORIZADO` y ningún dato. |
| Verificación | Respuesta GraphQL; solicitudes y respuestas; logs. |
| Restauración | No cambia datos. |

## PR20

| Campo | Contenido |
| --- | --- |
| Identificación | PR20 · flujo F07 · RF5, RF12 · CA28 · Escritorio 1366×768 |
| Precondiciones | Cuenta `camila@ejemplo.cl`. orders detenido por el script. |
| Procedimiento | 1. Iniciar sesión. 2. Detener orders. 3. Abrir Mi cuenta. 4. Reiniciar orders y recargar. |
| Resultado esperado | Con orders detenido: el perfil (de clients) se muestra igual que en `clients_db` y la sección de pedidos dice "No pudimos cargar tus pedidos ahora". Al volver orders, aparecen los pedidos. |
| Verificación | Capturas de los dos momentos; nombre en `clients_db.clientes`; solicitudes y respuestas GraphQL y sus logs. |
| Restauración | El script reinicia orders. |

## Protocolo manual de la interfaz responsiva

Es una guía de apoyo para revisar a mano y para la defensa: no cuenta como prueba ni entra en los indicadores (las pruebas de móvil son PR14–PR17). Se hace con Chrome, con el sistema levantado (`stack.py up` y `seed.py`) y después de aceptar los certificados de `https://127.0.0.1:8443` y `https://127.0.0.1:9201`.

| Paso | Escritorio (ventana de 1366×768) | Móvil (F12 → modo dispositivo, 390×844) |
| --- | --- | --- |
| 1. Menú | Se ven las tarjetas en varias columnas, con precio y botón Agregar. | Una columna; el menú de navegación queda plegado en el botón ☰. |
| 2. Iniciar sesión como Camila | El botón está en la barra. | Abrir ☰ y luego "Iniciar sesión". El modal cabe en la pantalla. |
| 3. Carrito | Dirección precargada, total y botón Confirmar visibles. | Igual, sin desplazamiento hacia el lado. |
| 4. Cambiar la comuna a "Providencia" y confirmar | Mensaje rojo de cobertura (3 km). | El mismo mensaje se lee completo. |
| 5. Comprar y aprobar el pago | "Pago confirmado". | "Pago confirmado". |
| 6. Mis pedidos → Ver detalle | El modal muestra estado, total, productos e historial. | El modal cabe en el ancho y se puede cerrar. |

Se anota en la bitácora: fecha, navegador, tamaño, quién lo hizo y lo que no se cumplió. Es una revisión visual: no reemplaza a las pruebas automáticas ni prueba un teléfono real.
