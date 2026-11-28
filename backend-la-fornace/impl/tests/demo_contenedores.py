"""Demo para la evidencia por contenedor: hace algunas llamadas y guarda las lineas de log de cada contenedor que tienen el mismo requestId.
Docker: python scripts/compose.py evidencia     Local: python tests/demo_contenedores.py
Resultado: tests/evidencia/demo-contenedores.txt"""
import sys, os, json, time, random
sys.path.insert(0, os.path.dirname(__file__))
from h import *

api = Api()
n = random.randint(1000, 9999)
salida = []

def mostrar(titulo, rid):
    time.sleep(1)
    salida.append(f'===== {titulo} (requestId {rid}) =====')
    for archivo, linea in sorted(lineas_log(rid), key=lambda x: x[0]):   # agrupado por contenedor, en el orden en que se escribio
        j = json.loads(linea)
        datos = ' '.join(f'{k}={v}' for k, v in j.items() if k not in ('ts', 'servicio', 'requestId'))
        salida.append(f'{j["servicio"]:18} {datos}')
    salida.append('')

# 1) login del cliente
rid = f'demo-login-{n}'
r = api.req('POST', '/auth/login', json={'correo': 'camila@ejemplo.cl', 'password': cred()['camila@ejemplo.cl']}, headers={'X-Request-Id': rid})
token = r.json()['access_token']
mostrar(f'Login del cliente -> {r.status_code}', rid)

# 2) crear un pedido (pasa por gateway, auth, orders, inventory y clients)
rid = f'demo-pedido-{n}'
r = api.req('POST', '/orders', token, json={'items': [{'productoId': 'prod_002', 'cantidad': 1}]}, headers={'X-Request-Id': rid})
pedido = r.json()['id']
mostrar(f'Crear pedido -> {r.status_code}', rid)

# 3) consultar el pedido
rid = f'demo-consulta-{n}'
r = api.req('GET', f'/orders/{pedido}', token, headers={'X-Request-Id': rid})
mostrar(f'Consultar pedido -> {r.status_code}', rid)

# 4) cliente pide el reporte de ventas (no tiene el rol)
rid = f'demo-sinpermiso-{n}'
hoy = time.strftime('%Y-%m-%d')
r = api.req('GET', f'/admin/reports/sales?desde={hoy}&hasta={hoy}', token, headers={'X-Request-Id': rid})
mostrar(f'Cliente pide reporte de ventas -> {r.status_code}', rid)

# 5) token inventado
rid = f'demo-tokenfalso-{n}'
r = api.req('GET', '/orders', 'token-inventado-123456789', headers={'X-Request-Id': rid})
mostrar(f'Token inventado -> {r.status_code}', rid)

# 6) llamar directo a orders-service sin pasar por el gateway (sin secreto)
rid = f'demo-directo-{n}'
with cli() as c:
    r = c.get(base('orders') + f'/orders/{pedido}', headers={'X-Request-Id': rid})
mostrar(f'Llamada directa a orders-service sin secreto -> {r.status_code}', rid)

# 7) llamar directo con el secreto de otro sistema
rid = f'demo-secretomalo-{n}'
with cli() as c:
    r = c.get(base('orders') + f'/orders/{pedido}', headers={'X-Request-Id': rid, 'X-Gateway-Secret': secreto('services/gateway-to-clients')['actual']})
mostrar(f'Llamada directa a orders-service con secreto de otro sistema -> {r.status_code}', rid)

texto = '\n'.join(salida)
print(texto)
os.makedirs(os.path.join(os.path.dirname(__file__), 'evidencia'), exist_ok=True)
open(os.path.join(os.path.dirname(__file__), 'evidencia', 'demo-contenedores.txt'), 'w', encoding='utf-8').write(texto)
print('guardado en tests/evidencia/demo-contenedores.txt')
