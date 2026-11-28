# Guion para la defensa

Notas del equipo para seguir el orden de la pauta. Todo se hace desde `backend-la-fornace/impl`.

Antes de entrar, levantar el sistema (modo local, con Docker apagado):

```
python scripts/stack.py down --todo
python scripts/stack.py up
python scripts/seed.py
```

Si `stack.py` no encuentra Vault o ActiveMQ, definir antes `$env:VAULT_BIN` y `$env:ACTIVEMQ_HOME` con las rutas del equipo (`probar_todo.py --e3` las muestra al empezar, en las líneas `VAULT_BIN =` y `ACTIVEMQ_HOME =`). Lo que se ejecute en la defensa se guarda con otro nombre (`DEF01`, `DEF02`…), así no se tocan RUN01 a RUN04.

## 1. Versión, entorno y alcance (1 minuto)

- `git log --oneline -4` muestra la línea base `72f8a2d`, la v3.0 y la v3.1.
- Cabecera de `evidencias/RUN02/registro-RUN02.md`: commit, fecha y hora, navegador y versiones de MongoDB, Vault y ActiveMQ.
- Reales y dobles: README 2.3. El pago y el correo son dobles de prueba (L01).
- Limitaciones: README 2.2 (L01 a L08).

## 2. Flujo crítico que elija el profesor

| Si elige | Se corre | Qué mostrar |
| --- | --- | --- |
| Catálogo | `python tests/validar_e3.py DEF01 PR01` | Captura del menú, `GET /products` con su `X-Request-Id`, logs del gateway e inventory, productos en la base. |
| Compra | `python tests/validar_e3.py DEF01 PR04` | Carrito, pasarela, "Pago confirmado"; logs del `POST /orders` (gateway → auth → orders → clients e inventory); pedido pagado, 1 venta y stock -1 en la base. |
| Mis pedidos | `python tests/validar_e3.py DEF01 PR04 PR08` | Detalle por GraphQL igual a la base; una sola llamada `POST /graphql`; logs de GraphQL, orders e inventory. |

Abrir `evidencias/DEF01/registro-DEF01.md` y seguir los enlaces. También se puede hacer a mano en `http://127.0.0.1:8080` con F12 → Red y buscar el `X-Request-Id` en `.run/logs/`:

```
Select-String req_XXXX .run\logs\*.log
```

## 3. Rechazo o falla controlada

- **Pedido ajeno** (`PR09`): Pedro recibe 404, igual que un pedido que no existe, y el pedido de Camila no cambia. Protege los datos de otros clientes. La decisión la toma orders, no el frontend.
- **Servicio caído** (`PR02`, `PR07`): con inventory detenido la pantalla avisa, no se crea un pedido a medias y, al volver el servicio, el mismo carrito funciona.

## 4. Reconstruir una conclusión

Ejemplo: "RF2 demostrado" en `resultados.md`.

1. RF2 → criterios CA04, CA05, CA07 y CA26 (README 4.1).
2. CA04 → pruebas PR04 y PR15 (`fichas-de-prueba.md`).
3. PR04 → aprobada en RUN02 y RUN03 (`resultados.md`, prueba por prueba).
4. RUN02 → evidencias de PR04 en `registro-RUN02.md`: captura del retorno, solicitudes y respuestas, logs del `POST /orders` con su `requestId` y la consulta del pedido y la venta en la base.
5. Límite: el pago es contra el doble de prueba (L01).

## 5. Una corrección y su validación

INC-01 (catálogo con inventory caído):

1. RUN01, PR02 fallida: el menú decía "No hay productos disponibles" y el carrito quedaba en blanco (capturas en `evidencias/RUN01/`).
2. Causa: `cargarCatalogo()` en `frontend/js/main.js` guardaba una lista vacía cuando fallaba y las pantallas la mostraban como menú vacío.
3. Corrección en el commit v3.1: se guarda el error y el menú, los combos y el carrito lo muestran con un botón Reintentar.
4. RUN02 y RUN03, PR02 aprobada. PR01, PR03, PR04 y la regresión RUN04 siguen aprobadas.

## 6. Aportes

Cada uno explica lo que hizo (README, sección 11) y lo muestra en los commits.
