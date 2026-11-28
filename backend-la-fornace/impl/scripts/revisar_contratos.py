"""Compara las llamadas que hace el frontend con las rutas que publica el API Gateway (common/fornace/routes.json).
Uso: python scripts/revisar_contratos.py      -> escribe ../informe-evaluacion-3/contratos-frontend-backend.md"""
import re, json, pathlib

IMPL = pathlib.Path(__file__).resolve().parents[1]
rutas = json.load(open(IMPL / 'common/fornace/routes.json', encoding='utf-8'))
publicadas = {(r['verbo'], re.sub(r'\{\w+\}', '{id}', r['externa'].replace('/api/v1', ''))): r for r in rutas}

llamadas = {}
for f in sorted((IMPL / 'frontend').rglob('*')):
    if f.suffix not in ('.js', '.html') or f.name.startswith('bootstrap'): continue
    texto = f.read_text(encoding='utf-8')
    for verbo, ruta, concatena in re.findall(r'api\(\s*"(GET|POST|PUT|PATCH|DELETE)",\s*[`"]([^`"]+)[`"](\s*\+\s*[\w.(]+)?', texto):
        ruta = ruta.split('?')[0] + ('{id}' if concatena else '')        # "/orders/" + id  ->  /orders/{id}
        ruta = re.sub(r'\$\{[^}]+\}', '{id}', ruta)
        llamadas.setdefault((verbo, ruta), set()).add(f.name)
    for ruta in re.findall(r'fetch\(window\.FORNACE\.API \+ `([^`]+)`', texto):       # descarga del documento de impresion
        llamadas.setdefault(('GET', re.sub(r'\$\{[^}]+\}', '{id}', ruta)), set()).add(f.name)
    if 'gql(' in texto and f.name != 'api.js':
        llamadas.setdefault(('POST', '/graphql'), set()).add(f.name)

filas, faltan = [], []
for (verbo, ruta), archivos in sorted(llamadas.items(), key=lambda x: x[0][1]):
    r = publicadas.get((verbo, ruta))
    if r: filas.append(f"| {verbo} {ruta} | {', '.join(sorted(archivos))} | {r['id']} {r['servicio']} | {r['sistema']} {r['interna']} | {r['acceso']} {','.join(r['roles'])} | coincide |")
    else:
        faltan.append((verbo, ruta)); filas.append(f"| {verbo} {ruta} | {', '.join(sorted(archivos))} | — | — | — | **no publicada** |")
sin_uso = sorted(f"{v} {p}" for (v, p) in publicadas if (v, p) not in llamadas)

md = ['# Contratos frontend ↔ API Gateway', '', 'Salida de `scripts/revisar_contratos.py`. Busca en el frontend cada llamada `api("VERBO", "/ruta")` y `gql(...)` '
      'y la compara con la tabla de rutas del gateway (`common/fornace/routes.json`). Los campos y errores de cada ruta se comprueban en las pruebas PR01–PR20 '
      'y en las suites de la Unidad 2.', '',
      f'Llamadas del frontend: {len(llamadas)}. Coinciden con una ruta publicada: {len(llamadas) - len(faltan)}. Sin ruta: {len(faltan)}.', '',
      '| Llamada del frontend | Archivo | Ruta del gateway | Sistema y ruta interna | Acceso y roles | Resultado |', '| --- | --- | --- | --- | --- | --- |'] + filas
md += ['', f'Rutas del gateway que el frontend no usa ({len(sin_uso)}): ' + ', '.join(f'`{x}`' for x in sin_uso) + '. `POST /payments/webhook` no la usa el navegador: la llama la plataforma de pago.', '']
md += ['## Campos, tipos y errores', '', 'Esto lo revisamos a mano, leyendo lo que usa el frontend y lo que devuelve cada servicio. Cada fila se comprueba en una prueba.', '',
       '| Contrato | Lo que usa el frontend | Lo que devuelve el backend | Se comprueba en |', '| --- | --- | --- | --- |',
       '| Formato de error | `error.codigo`, `error.mensaje`, `error.requestId` (`js/api.js`) | `err_body()` en `common/fornace/base.py`, igual en todos los sistemas | PR05, PR07, PR10 (el mensaje trae el código de soporte) |',
       '| Inicio de sesión (S01) | `access_token`, `rol`, `nombre` | `access_token`, `token_type`, `expires_in`, `rol`, `nombre` | Todas las pruebas que inician sesión |',
       '| Catálogo (S06) | `id`, `nombre`, `categoria`, `descripcion`, `precio` (número), `imagen`, `disponible`, `destacado` (inicio) | Los mismos campos; `precio` entero en pesos | PR01, PR14 (nombre y precio contra la base) |',
       '| Crear pedido (S12) | `id` | `id`, `estado`, `items`, `total`, `direccionEntrega`, `creadoEn`, `expiraEn` | PR04, PR06 |',
       '| Iniciar pago (S20) | `urlPago` | `pagoId`, `estado`, `urlPago`, `expiraEn` | PR04, PR18 |',
       '| Detalle por GraphQL | `data.resumenPedido` y `errors[].extensions.code` | Esquema de `services/graphql_gateway/schema.js`; códigos `NO_ENCONTRADO`, `SUBSISTEMA_NO_DISPONIBLE`, `LIMITE_COSTO`, `CAMPO_NO_AUTORIZADO` | PR08, PR09, PR12, PR13, PR19 |',
       '| Sesión vencida | Con 401 borra el token y avisa | El gateway responde 401 `TOKEN_INVALIDO` | PR10 |', '']
destino = IMPL.parent / 'informe-evaluacion-3' / 'contratos-frontend-backend.md'
destino.parent.mkdir(exist_ok=True)
destino.write_text('\n'.join(md), encoding='utf-8')
print(f'{len(llamadas)} llamadas, {len(faltan)} sin ruta -> {destino}')
for x in faltan: print('  sin ruta:', *x)
