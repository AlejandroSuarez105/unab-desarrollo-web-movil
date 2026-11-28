# Evidencia por contenedor

Cada solicitud tiene un `requestId`. El gateway lo pasa a los demás contenedores y todos lo escriben en su log, así se puede seguir una misma llamada por todos lados. En los logs no van tokens, contraseñas ni valores de secretos (solo el nombre del secreto).

Primero, en la carpeta `impl`:

```
python scripts/compose.py up
python scripts/compose.py semilla
python scripts/compose.py evidencia
```

`evidencia` hace unas llamadas de prueba (login, pedido, consulta, un cliente pidiendo algo que no puede, un token inventado y dos llamadas directas a `orders-service` sin pasar por el gateway) y muestra las líneas de log de cada contenedor. También las guarda en `tests/evidencia/demo-contenedores.txt`. Ahí salen los `requestId` que se usan abajo (por ejemplo `demo-pedido-1234`).

## 1. Frontend

1. Abrir una vez `https://127.0.0.1:8443/api/v1/products` y aceptar el certificado.
2. Abrir `http://127.0.0.1:8080`, apretar F12 y entrar a la pestaña **Red** (Network).
3. Iniciar sesión con `camila@ejemplo.cl` (la clave está en `.run/credenciales-demo.json`) y hacer un pedido.
4. Clic en la solicitud `orders`: la URL es `https://127.0.0.1:8443/api/v1/orders` (el API Gateway) y en la respuesta viene `X-Request-Id`.

Con ese `X-Request-Id` se puede buscar la misma compra en los logs: `docker compose logs | Select-String req_...`

## 2. API Gateway

```
docker compose logs api-gateway | Select-String secreto_leido_de_vault
docker compose logs api-gateway | Select-String demo-pedido-1234
```

- `secreto_leido_de_vault`: al arrancar lee sus secretos desde Vault.
- `pide_validacion_auth`: le pide a Auth Service que valide el token.
- `auth_responde`: Auth dice si el token es válido y qué rol tiene.
- `enrutado`: manda la llamada al sistema que corresponde (`destino=orders`) con su secreto (`services/gateway-to-orders`).

Con `demo-sinpermiso-1234` sale `acceso_denegado` y no hay `enrutado`.

## 3. Auth Service

```
docker compose logs auth-service | Select-String demo-pedido-1234
```

- `secreto_aceptado`: revisa que quien pregunta es el gateway.
- `db_consulta`: busca la sesión en `auth_db`.
- `token_validado`: `valido=True` con la cuenta y el rol. Con `demo-tokenfalso-1234` sale `valido=False`.

Esto pasa antes del `enrutado` del gateway.

## 4. Backend

```
docker compose logs orders-service | Select-String "demo-pedido-1234|demo-directo-1234|demo-secretomalo-1234"
```

- Desde el gateway: `secreto_aceptado llamador=api-gateway`.
- Directo sin secreto: `secreto_rechazado motivo=no trae X-Gateway-Secret` y responde 401.
- Directo con el secreto de otro sistema: `secreto_rechazado motivo=X-Gateway-Secret no coincide con Vault` y responde 401.

## 5. Persistencia

```
docker compose logs orders-service inventory-service | Select-String "demo-pedido-1234|demo-consulta-1234"
```

- `orders-service`: `db_insercion base=orders_db coleccion=pedidos` al crear y `db_consulta` al consultar.
- `inventory-service`: `db_actualizacion base=inventory_db coleccion=productos cambio=descuenta stock`.

En modo local (sin Docker) es igual con `python tests/demo_contenedores.py`, y los logs están en `.run/logs/`.
