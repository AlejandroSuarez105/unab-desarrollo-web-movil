# Evaluación 3: integración frontend–backend y validación con evidencias

Pizzería La Fornace (Caso 19). Equipo: Alejandro Suarez y Álvaro Asencios. Desarrollo Web y Móvil, NRC 8481.

Este es el informe de la Unidad 3. Lo demás del expediente está en esta misma carpeta:

| Archivo | Qué tiene |
| --- | --- |
| [`fichas-de-prueba.md`](fichas-de-prueba.md) | Una ficha por prueba (PR01 a PR20) y el protocolo manual para revisar la interfaz en escritorio y móvil. |
| [`contratos-frontend-backend.md`](contratos-frontend-backend.md) | Cada llamada del frontend comparada con la ruta del API Gateway. |
| [`bitacora.md`](bitacora.md) | Incrementos, versiones e incidencias. |
| `matriz-trazabilidad.xlsx` | Requisito → flujo → pantalla → rol → servicio → criterio → prueba → ejecución → evidencia → conclusión. La arma `impl/scripts/resumen_e3.py` desde los registros. |
| `resultados.md` | Resultados por ejecución y por prueba, indicadores y conclusión por requisito. También lo arma `resumen_e3.py`. |
| [`evidencias/`](evidencias/) | Una carpeta por ejecución (RUN01, RUN02…), con su registro y sus evidencias numeradas. |
| [`guion-defensa.md`](guion-defensa.md) | Cómo mostrar en la defensa la versión, un flujo crítico, un rechazo, una conclusión con su cadena de evidencias y una corrección. |

Código: [`../impl/`](../impl/). Las pruebas de esta unidad están en `impl/tests/validar_e3.py` y se corren con `python probar_todo.py --e3=RUN01`.

---

## 1. Caso y alcance

La Fornace vende pizzas por internet en Maipú. El cliente arma su pedido, paga en una plataforma externa y el local prepara y despacha. El personal (administrador, dueño, cajero virtual y encargado de despachos) usa un panel interno.

En esta unidad validamos que el frontend responsivo y el backend seguro de la Unidad 2 funcionan juntos de punta a punta. Para cada flujo comprobamos la acción en la pantalla, la llamada al API Gateway, lo que decidió el backend, el cambio en la base de datos y lo que vuelve a mostrar la pantalla. Usamos el mismo `requestId` (`X-Request-Id`) para unir esas fuentes.

Están en alcance los 15 flujos del inventario (sección 3), que cubren los requisitos RF1 a RF14 del caso. Validamos a fondo tres recorridos críticos:

| Recorrido | Por qué es crítico | Qué cubre |
| --- | --- | --- |
| F01 Consultar el catálogo | Es la puerta de entrada: si falla, nadie puede comprar. | Lectura; inventory. |
| F04 Comprar (pedido y pago) | Mueve plata, stock y la orden de despacho. Un error deja cobros sin pedido o pedidos sin stock. | Cambio persistente de estado; orders, inventory, clients, payments. |
| F05 Ver mis pedidos y su detalle | Muestra datos personales y montos. Un error expone pedidos de otras personas. | Acceso protegido; agregación GraphQL de orders e inventory. |

Además, PR20 prueba Mi cuenta (F07), que es la otra pantalla que junta dos sistemas por GraphQL (clients y orders). Los demás flujos se validan con las suites automáticas de la Unidad 2 (secciones 3 y 4) y con la regresión completa.

## 2. Línea base

### 2.1 Versión inicial

| Parte | Versión | Estado al empezar la unidad |
| --- | --- | --- |
| Frontend de la Evaluación 1 | `frontend-la-fornace/` (5 páginas) | Datos fijos en `js/data.js`, carrito en `localStorage`, login y pedido simulados. No llama a ningún backend. |
| Backend y frontend integrado de la Evaluación 2 | Commit `72f8a2d` en GitHub (`backend-la-fornace/`), 2026-11-11 | 12 páginas en `impl/frontend/` que ya llaman al API Gateway. Resultado de la Unidad 2: 193/193 pruebas en modo local y 28/28 en Docker Compose. |

O sea, la integración del catálogo, el carrito, el login y el pedido con la API real ya se hizo en la Unidad 2. Lo que faltaba era **validarla desde el frontend** con criterios definidos antes, evidencias que se puedan unir entre sí y escenarios de falla vistos en la pantalla. Las pruebas automáticas de la Unidad 2 eran en su mayoría por API. El recorrido con navegador (`e2e_frontend.py`, 27 casos) comprobaba la pantalla, pero no la cruzaba con los logs ni con la base de datos.

### 2.2 Problemas y limitaciones conocidos al empezar

| ID | Limitación | Efecto en las conclusiones |
| --- | --- | --- |
| L01 | Pago (Servipag o banco) y correo son **dobles de prueba** propios (`pasarela_prueba` y `correo_prueba`). Mantienen el contrato, la clave y la firma HMAC del aviso. | Solo se concluye sobre el contrato simulado. No hay interoperabilidad probada con Servipag ni con un proveedor de correo real. |
| L02 | Vault en modo desarrollo (secretos en memoria). | La gestión de secretos se prueba, pero no la operación de un Vault productivo. |
| L03 | En modo local, MongoDB corre sin usuarios. En Docker Compose sí exige usuario por sistema (Unidad 2, CMP-DB). | Las pruebas de esta unidad corren en modo local. El aislamiento de bases solo está probado en Compose. |
| L04 | El token de sesión se guarda en `sessionStorage`. | Un XSS podría leerlo. Se mitiga con escape de textos y una CSP. |
| L05 | Stack del curso (FastAPI, Node, MongoDB) en vez de Oracle y .NET. | Desviación declarada en la Unidad 2. |
| L06 | Datos ficticios y pocos (12 productos, 6 cuentas). | No se concluye nada sobre volumen ni concurrencia. |
| L07 | El móvil se prueba con emulación de Chromium, no en un teléfono. | Se concluye sobre el diseño responsivo en ese tamaño, no sobre dispositivos reales. |
| L08 | Las pruebas las escribimos nosotros mismos, que también hicimos el sistema. | Para bajar ese sesgo, lo esperado se fijó antes de ejecutar y los resultados los decide el script, no una persona. |

### 2.3 Componentes: reales, dobles y condicionales

| Componente | Tipo | Versión |
| --- | --- | --- |
| Frontend (HTML, Bootstrap 5.3.3, JS) | Real | `impl/frontend` |
| API Gateway, Auth Service, clients, inventory, orders, payments, dispatch, notifications | Reales, propios | FastAPI |
| GraphQL Gateway | Real, propio | Node + Apollo Server 5 |
| Administrador de secretos | Real | HashiCorp Vault 1.18.5 (modo desarrollo) |
| Base de datos | Real | MongoDB 7.0 |
| Cola de despacho | Real | ActiveMQ Classic 6.2.0 (STOMP) |
| Plataforma de pago | Doble de prueba (L01) | `pasarela_prueba` |
| Proveedor de correo | Doble de prueba (L01) | `correo_prueba` |
| Analítica y gRPC | No aplican | Se mantiene la decisión de la Unidad 2 (Módulo 9, ADR-01 a ADR-03): un solo local, reporte de 1 o 2 consultas al día. El reporte de 92 días respondió en p95 de unos 40 ms con 13.800 ventas. Nada de esta unidad cambia esa carga. |

### 2.4 Ficha del entorno

| Dato | Valor |
| --- | --- |
| Equipo | Notebook con Windows 11, el mismo de la Unidad 2 |
| Modo de ejecución | Local: cada servicio es un proceso del equipo; MongoDB, Vault y ActiveMQ son los programas reales instalados. Docker Compose se usa para la regresión de contenedores (28 pruebas) y para el video. |
| Versiones | Python 3.14, Node 26, Java 17, MongoDB 7.0.45, Vault 1.18.5, ActiveMQ 6.2.0. Cada registro de ejecución anota las versiones que realmente corrieron. |
| Navegador | Chromium de Playwright 1.63, sin interfaz. Cada registro anota la versión exacta. |
| Viewports | Escritorio 1366×768. Móvil 390×844, **emulado** en Chromium (`is_mobile`), no es un teléfono real. |
| Zona horaria | La del equipo (Chile). Los registros guardan la hora con su desfase. |
| Configuración | Sin secretos en el repositorio. `vault_init.py` genera valores al azar en cada arranque y `.env.example` solo tiene nombres. |
| Migraciones | No hay. MongoDB no tiene esquema fijo y cada servicio crea sus índices al arrancar. |
| Límites del gateway | Durante las pruebas automáticas se multiplican por 50 (`RL_FACTOR=50`), igual que en la Unidad 2, porque el script inicia sesión muchas veces seguidas. |

### 2.5 Cuentas, datos y restauración

`scripts/seed.py` carga 12 productos y 6 cuentas ficticias: `admin`, `dueno`, `cajero`, `despachos`, `camila` (cliente) y `pedro` (cliente), todas `@ejemplo.cl`. Las contraseñas se generan al azar y quedan en `impl/.run/credenciales-demo.json`, que no se sube al repositorio.

Para volver al estado inicial, `python probar_todo.py --e3=RUNxx` hace todo antes de cada ejecución: detiene el sistema, borra las bases `*_db` y los logs, levanta todo, carga la semilla y corre las pruebas. A mano sería:

```
python scripts/stack.py down --todo
python scripts/stack.py up
python scripts/seed.py
```

### 2.6 Recorrido de una solicitud

El navegador solo conoce el API Gateway. Los demás componentes no se llaman desde el navegador (en Docker Compose, además, están en una red privada sin puertos publicados).

```mermaid
sequenceDiagram
    participant N as Navegador (frontend :8080)
    participant G as API Gateway (:8443)
    participant A as Auth Service
    participant V as Vault
    participant O as orders
    participant I as inventory
    participant C as clients
    participant M as MongoDB
    participant Y as payments
    participant P as Pasarela de prueba
    Note over G,V: al arrancar, cada componente lee sus secretos de Vault con su propio token
    N->>G: POST /api/v1/orders (Bearer, Idempotency-Key)
    G->>A: /internal/introspect (secreto de par)
    A->>M: busca la sesión (auth_db)
    A-->>G: token válido, cuenta y rol
    G->>O: POST /orders (X-Gateway-Secret, X-Request-Id)
    O->>C: datos del cliente (secreto de par)
    O->>I: reserva de stock (secreto de par)
    I->>M: descuenta stock (inventory_db)
    O->>M: guarda el pedido (orders_db)
    O-->>G: 201 pedido
    G-->>N: 201 + X-Request-Id
    N->>G: POST /api/v1/orders/{id}/payments
    G->>Y: inicia el pago
    Y->>P: crea el cobro (clave de API)
    Y-->>N: urlPago (a través del gateway)
    N->>P: paga (doble de prueba)
    P->>G: aviso firmado HMAC
    G->>Y: aviso (payments verifica la firma y registra la venta)
    Y->>O: confirma el pago; orders publica la orden en la cola de despacho
```

El diagrama completo de componentes es el [10.1 de la Unidad 2](../diagramas/diagrama-10-1-implementacion.png).

## 3. Inventario de flujos

Criticidad según el efecto de un fallo: **alta** si toca plata, stock, datos personales o permisos; **media** si afecta la operación pero se puede corregir a mano; **baja** si es informativo. Estado inicial: el resultado de la Unidad 2 (commit `72f8a2d`). Los criterios CA14 a CA25 se comprueban con pruebas automáticas que ya existían; sus IDs están en la tabla.

| Flujo | Requisito | Objetivo del usuario | Rol | Pantalla | Servicios | Datos afectados | Criticidad | Estado inicial | Dependencia externa | CA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **F01** | RF1, RF7 | Ver el menú con precios | Visitante | P01 Inicio, P02 Menú | GW → inventory (S06), REST | Lectura de `productos` | Alta: sin catálogo no hay ventas | Integrado; validado por API (CT-S06) y pantalla (E2E-01, E2E-02) | — | CA01–CA03 |
| F02 | RF5, RF6, RF11 | Crear cuenta y confirmar el correo | Visitante | P08, P09 | GW → clients → auth → notifications | `clientes`, `cuentas`, `tokens` | Alta: datos personales | Integrado (E2E-03 a E2E-06) | Correo: doble | CA14 |
| F03 | RF12 | Iniciar y cerrar sesión | Todos | P06 | GW → auth (S01, S02) | `sesiones`, `intentos` | Alta: puerta de los permisos | Integrado (E2E-07, CT-S01, T-AUT) | — | CA15 |
| **F04** | RF1, RF2, RF4, RF8 | Comprar: pedir y pagar | Cliente | P03 Carrito, P10 Pago | GW → orders → clients, inventory; payments; pasarela; cola → dispatch | `pedidos`, `reservas`, `productos.stock`, `pagos`, `ventas` | Alta: plata y stock | Integrado (E2E-08 a E2E-10) | Pago: doble | CA04–CA07, CA26 |
| **F05** | RF3, RF12 | Ver mis pedidos y su detalle | Cliente | P11 Mis pedidos | GW → orders (S13); GW → GraphQL → orders + inventory | Lectura de `pedidos` y `productos` | Alta: datos personales y montos | Integrado (E2E-11, T-GQL) | — | CA08–CA10, CA12, CA13, CA27 |
| F06 | RF3 | Anular un pedido propio | Cliente | P11 | GW → orders (S15) → inventory, payments | `pedidos`, stock | Media | Integrado (E2E-15, CT-S15) | — | CA16 |
| F07 | RF5 | Ver y editar mi perfil | Cliente | P12 Mi cuenta | GW → GraphQL (clients + orders); GW → clients (S24, S25) | `clientes` | Media: datos personales | Integrado (E2E-13, CT-S24, CT-S25) | — | CA17, CA28 |
| F08 | RF8 | Ver la boleta | Cliente | P11 | GW → payments (S23) | Lectura de `ventas` | Media | Integrado (E2E-12, CT-S23) | Correo: doble | CA18 |
| F09 | RF7, RF10 | Mantener productos y stock | Administrador, dueño | P13 | GW → inventory (S07–S11) | `productos`, `movimientos` | Media | Integrado (CT-S07 a CT-S11) | — | CA19 |
| F10 | RF4 | Ver pedidos y ventas de la caja | Cajero, administrador | P14 | GW → orders (S16, S17), payments (S22) | Lectura y estado de `pedidos` | Media | Integrado (CT-S16, CT-S17, CT-S22) | — | CA20 |
| F11 | RF13 | Recibir e imprimir órdenes de despacho | Encargado de despachos | P15 | orders → ActiveMQ → dispatch; GW → dispatch (S18, S19) | `ordenes` | Alta: sin orden no se cocina | Integrado (E2E-17, E2E-18, CMP-07) | — | CA21 |
| F12 | RF6, RF10 | Mantener clientes | Administrador | P16 | GW → clients (S26–S29) → auth | `clientes`, `cuentas` | Media | Integrado (CT-S26 a CT-S29) | Correo: doble | CA22 |
| F13 | RF10, RF12 | Mantener usuarios del personal | Administrador | P17 | GW → auth (S30–S33) | `cuentas` | Alta: define permisos | Integrado (CT-S30 a CT-S33, E2E-22) | — | CA23 |
| F14 | RF9 | Ver el reporte de ventas | Dueño, administrador | P18 | GW → payments (S34) | Lectura de resúmenes | Media | Integrado (E2E-20, CT-S34) | — | CA11, CA24 |
| F15 | RF14 | Enviar un mensaje de contacto | Visitante | P05 | GW → notifications (S35) | `mensajes` | Baja | Integrado (E2E-14, CT-S35) | — | CA25 |

Responsable de cada flujo: ver la sección 11.

## 4. Criterios de aceptación y protocolo

Protocolo **v1**, del 2026-11-22, revisado por los dos integrantes antes de ejecutar. Si después cambia un criterio, se anota en la bitácora con el motivo y se repiten las pruebas afectadas. No se borra un criterio para convertir un fallo en aprobado.

### 4.1 Recorridos críticos

Cada recorrido tiene un caso de éxito, uno de rechazo y uno de falla, límite o recuperación. Las pruebas parten desde el frontend, salvo cuando el escenario es justamente saltarse la pantalla: PR06, PR09, PR11, PR13 y PR19 llaman al API desde la misma página, con la sesión del navegador.

| CA | Criterio observable | Pruebas | Riesgo que cubre |
| --- | --- | --- | --- |
| CA01 | El menú muestra los mismos nombres y precios que `inventory_db.productos` (no retirados, sin combos) y `GET /products` responde 200. | PR01 (escritorio), PR14 (móvil) | Que la pantalla muestre datos locales o viejos. |
| CA02 | Con inventory detenido, `GET /products` responde 503. El menú muestra un mensaje de error, no un menú vacío como si no hubiera productos, y el carrito muestra el error en vez de quedar en blanco. | PR02 | Que una falla se vea como "no hay productos" o como un carrito vacío. |
| CA03 | Al volver inventory, recargar el menú muestra los productos sin reiniciar nada más. | PR03 | Que el sistema no se recupere solo. |
| CA04 | Comprar muestra "Pago confirmado". En `orders_db` el pedido queda `pagado` con el mismo total del carrito, hay exactamente 1 venta en `payments_db`, el stock baja 1 por producto y en otra sesión el pedido aparece como Pagado. | PR04 (escritorio), PR15 (móvil) | Cobro sin pedido, total distinto, stock mal descontado. |
| CA05 | Con una comuna fuera de cobertura, `POST /orders` responde 422, el carrito muestra el mensaje de 3 km y no se crea pedido. | PR05 | Aceptar pedidos que no se pueden despachar. |
| CA06 | Si el mismo pedido se envía dos veces con la misma `Idempotency-Key`, las dos respuestas tienen el mismo pedido y la base suma solo uno. | PR06 | Pedidos duplicados por doble clic o reintento. |
| CA07 | Con inventory detenido, confirmar muestra un error y no crea pedido. Al volver el servicio, el mismo carrito sí crea el pedido. | PR07 | Pedido a medias cuando falla una dependencia. |
| CA08 | El detalle del pedido usa una sola llamada GraphQL (200) y muestra el mismo estado y total que `orders_db`. | PR08 (escritorio), PR16 (móvil) | Detalle distinto de lo guardado. |
| CA09 | Otro cliente que pide ver o anular un pedido ajeno recibe 404 `NO_ENCONTRADO` (REST y GraphQL) y el pedido no cambia. | PR09 | Ver o tocar pedidos de otra persona. |
| CA10 | Sin sesión, "Mis pedidos" manda a iniciar sesión. Con la sesión vencida, el API responde 401, el frontend borra el token y muestra "Tu sesión venció". | PR10 | Pantallas protegidas sin sesión válida. |
| CA11 | Un cliente que abre el panel vuelve al inicio, y el reporte de ventas le responde 403 `SIN_PERMISO`. | PR11 | Escalada de rol. |
| CA12 | Si GraphQL responde datos parciales porque inventory no responde, la pantalla avisa que falta información en vez de mostrarlo como completo. | PR12 | Mostrar información incompleta como válida. |
| CA13 | Una consulta GraphQL que supera el costo máximo (600) responde `LIMITE_COSTO` sin datos. | PR13 | Consultas abusivas. |
| CA26 | Si el cliente vuelve a la pasarela y aprueba otra vez, llegan dos avisos firmados del mismo pago, pero queda una sola venta, el pago aprobado y el stock descontado una sola vez. | PR18 | Cobro o venta duplicados por reintento. |
| CA27 | Un cliente que pide por GraphQL un campo reservado al personal (`clienteNombre`) recibe `CAMPO_NO_AUTORIZADO` sin datos. | PR19 | Permisos por campo en la agregación. |
| CA28 | En Mi cuenta (clients + orders por GraphQL), si orders no responde, el perfil se muestra igual que en la base y la sección de pedidos avisa que no se pudo cargar. Al volver orders, los pedidos aparecen. | PR20 | Una falla de un sistema que tumba toda la pantalla, o datos faltantes sin aviso. |

En móvil (PR14 a PR17) se exige además que la página no se desplace hacia el lado: todo debe caber en los 390 px.

### 4.2 Otros flujos

| CA | Criterio | Pruebas (ya existentes, se corren en la regresión) |
| --- | --- | --- |
| CA14 | El registro deja la cuenta pendiente y envía el correo. Sin confirmar no se puede entrar. El enlace se usa una sola vez. | E2E-03 a E2E-06, CT-S03, CT-S04, CT-S05 |
| CA15 | El login guarda el token solo en `sessionStorage`. 5 intentos fallidos bloquean 15 minutos. El logout revoca la sesión. | E2E-07, CT-S01, CT-S02, T-DAT-13, GW-RL-SENSIBLE |
| CA16 | El cliente anula su pedido pendiente con motivo y el stock vuelve. Un pedido ajeno da 404. | E2E-15, CT-S15, T-AUT-03 |
| CA17 | Mi cuenta muestra el perfil y los últimos pedidos, y guarda los cambios del perfil. | E2E-13, CT-S24, CT-S25 |
| CA18 | La boleta existe solo para pedidos pagados del propio cliente. | E2E-12, CT-S23, T-AUT-04 |
| CA19 | Solo administrador y dueño crean, editan, retiran y cambian el stock de productos. | CT-S07 a CT-S11, T-AUT-05 |
| CA20 | Cajero y administrador ven pedidos y ventas. Los cambios de estado siguen el orden permitido. | CT-S16, CT-S17, CT-S22, T-AUT-07 |
| CA21 | La orden llega a despacho por la cola, sin precios, y se puede imprimir. | E2E-17, E2E-18, CT-S18, CT-S19, CMP-07 (Docker Compose) |
| CA22 | El administrador registra, edita y da de baja clientes, y los pedidos se conservan. | CT-S26 a CT-S29 |
| CA23 | El administrador crea y edita usuarios del personal, sin ver contraseñas ni hashes. | CT-S30 a CT-S33, E2E-22 |
| CA24 | El reporte por período lo ven solo el dueño y el administrador. | E2E-20, CT-S34, T-AUT-09 |
| CA25 | El mensaje de contacto se guarda y se confirma en pantalla. | E2E-14, CT-S35 |

### 4.3 Cómo se decide el resultado

- **Aprobada**: se cumple todo lo esperado. Un rechazo previsto (403, 404, 422) es aprobado si el sistema rechaza bien.
- **Fallida**: algo esperado no se cumple, o la prueba se cae en un paso de la pantalla.
- **Bloqueada**: no se pudo preparar la prueba (por ejemplo, no se pudo iniciar sesión). No dice nada del criterio.
- **No ejecutada**: no se corrió. Se anota el motivo.
- **Intermitente**: si una misma prueba da resultados distintos en las ejecuciones de la misma versión, no se cuenta como aprobada, se informa como intermitente y se abre una incidencia. Un requisito con un criterio intermitente no cuenta como demostrado.
- **Requisito demostrado**: todos sus criterios demostrados en la versión final. Un criterio está demostrado si todas sus pruebas quedaron aprobadas: las PR en las dos ejecuciones finales y las de la regresión en RUN04. Si solo algunas, queda parcialmente demostrado.
- Primero se registra lo observado y después se interpreta. El script escribe lo observado en cada fila.
- **Rendimiento**: en esta unidad no fijamos metas de tiempo ni de carga, así que no sacamos conclusiones de rendimiento. Las mediciones de la Unidad 2 siguen siendo de esa versión.

### 4.4 Qué evidencia guarda cada prueba

Cada prueba deja en `evidencias/RUNxx/` archivos numerados (`E01`, `E02`…) que comparten el `X-Request-Id` o el número de pedido:

- **Captura** de la pantalla en el momento de la verificación.
- **Solicitudes y respuestas** que hizo el navegador al API Gateway: método, URL, estado, `X-Request-Id` y el cuerpo, recortado a 1.500 caracteres si es más largo (queda anotado). No se guardan cabeceras, porque ahí va el token, ni los cuerpos de `/auth`, porque llevan la clave y el token.
- **Logs del backend** con ese `requestId`: gateway, Auth y cada sistema que participó.
- **Consulta a la base**, antes y después cuando la prueba cambia datos.

Después de cada ejecución revisamos que no hubiera claves, tokens ni valores de Vault en los archivos de evidencia.

### 4.5 Plan de ejecuciones

| Ejecución | Versión | Qué se corre | Para qué |
| --- | --- | --- | --- |
| RUN01 | v3.0 (línea base + pruebas) | PR01–PR20 | Primera medición. |
| RUN02 y RUN03 | v3.1 (con correcciones, si las hay) | PR01–PR20, cada una desde el estado inicial | Dos ejecuciones independientes de la versión final. |
| RUN04 | v3.1 | `python probar_todo.py`: 193 pruebas locales y 28 de Docker Compose | Regresión de todos los flujos, incluidos F02, F03 y F06 a F15. |

Después, `python scripts/resumen_e3.py --base RUN01 --final RUN02 RUN03 --regresion RUN04` arma `resultados.md` y la matriz con esas ejecuciones. Usa solo resultados de la regresión posteriores a RUN02 y RUN03.

## 5. Integración incremental

La bitácora completa está en [`bitacora.md`](bitacora.md). Al empezar la unidad comparamos las 35 llamadas del frontend con las rutas del gateway ([`contratos-frontend-backend.md`](contratos-frontend-backend.md)) y no encontramos diferencias de ruta ni de verbo. Los campos, tipos y errores de cada ruta se comprueban en las pruebas de la sección 4.

## 6. Ejecuciones y resultados

*Se completa con RUN01 a RUN04.*

## 7. Incidencias y correcciones

*Se completa con lo que encuentren las ejecuciones.*

## 8. Indicadores

*Se calcula con los resultados de la versión final.*

## 9. Conclusiones y limitaciones

*Se escribe con los resultados.*

## 10. Cómo reproducir

Desde `impl/`, con MongoDB corriendo como servicio y Vault y ActiveMQ en el equipo (`probar_todo.py` los busca solo):

```
python probar_todo.py --e3=RUN01        # estado inicial + PR01 a PR20 + ENVIAR-E3-RUN01.zip
python probar_todo.py                   # regresión completa: 193 local + 28 Docker Compose
python scripts/revisar_contratos.py     # contratos frontend ↔ gateway
python scripts/resumen_e3.py --base RUN01 --final RUN02 RUN03 --regresion RUN04   # resultados, indicadores y matriz
```

La primera vez, `probar_todo.py` crea `.venv` e instala las dependencias. El navegador lo instala Playwright (`python -m playwright install chromium`).

Para repetir una sola prueba con el sistema levantado: `python tests/validar_e3.py RUN99 PR04`.

Partes manuales: aceptar los certificados en el navegador solo hace falta para mirar la página a mano (el script no lo necesita), y el protocolo de revisión visual en escritorio y móvil está al final de [`fichas-de-prueba.md`](fichas-de-prueba.md).

## 11. Contribuciones

*Se completa con los aportes de cada integrante (commits, ejecuciones y revisiones).*
