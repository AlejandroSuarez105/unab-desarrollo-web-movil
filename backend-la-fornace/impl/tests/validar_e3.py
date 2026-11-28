"""Evaluacion 3: ejecuta las pruebas de los recorridos criticos DESDE EL FRONTEND (navegador real) y guarda la evidencia de cada una.

Uso (modo local, con el sistema levantado y la semilla cargada):
    python tests/validar_e3.py RUN01
Lo normal es usar: python probar_todo.py --e3=RUN01 (deja el sistema en el estado inicial, corre esto y arma el zip).

Por cada prueba se guarda: captura de pantalla, las solicitudes que hizo el navegador con su respuesta (metodo, URL, estado, X-Request-Id
y cuerpo recortado; sin cabeceras de sesion y sin el cuerpo de /auth, que lleva claves y tokens), las lineas de log del backend con el
mismo requestId y una consulta a MongoDB para comprobar el efecto sobre los datos.
Todo queda en informe-evaluacion-3/evidencias/<RUN>/ con un registro-<RUN>.md y registro-<RUN>.json."""
import sys, os, re, json, time, platform, subprocess, pathlib, datetime
import pymongo
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
from h import *

RUN_ID = sys.argv[1] if len(sys.argv) > 1 else 'RUN00'
FRONT = 'http://127.0.0.1:8080'
IMPL = pathlib.Path(__file__).resolve().parents[1]
CARPETA = IMPL.parent / 'informe-evaluacion-3' / 'evidencias' / RUN_ID
CARPETA.mkdir(parents=True, exist_ok=True)
db = pymongo.MongoClient('mongodb://127.0.0.1:27017', serverSelectionTimeoutMS=4000)
ESCRITORIO = {'width': 1366, 'height': 768}
MOVIL = {'width': 390, 'height': 844}


def ahora():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')     # hora local con zona horaria


def version():
    try:
        c = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=IMPL, capture_output=True, text=True).stdout.strip()
        sucio = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no', '--', '.'], cwd=IMPL, capture_output=True, text=True).stdout.strip()
        return (c or 'sin-git') + (' (con cambios sin commit)' if sucio else '')
    except Exception:
        return 'sin-git'


def clp(texto):
    return int(re.sub(r'[^0-9]', '', texto or '0') or 0)


def servicio(accion, nombre):
    """Detiene o reinicia un servicio del modo local (para las pruebas de falla y recuperacion)."""
    r = subprocess.run([sys.executable, str(IMPL / 'scripts' / 'stack.py'), accion, nombre], cwd=IMPL, capture_output=True, text=True)
    time.sleep(1)
    return r.stdout.strip()


class Bloqueada(Exception):
    """No se pudo preparar la prueba (por ejemplo, no se pudo iniciar sesion): no se sabe si el criterio se cumple."""


# ---------------- registro de la ejecucion ----------------
PRUEBAS = []
contador = {'e': 0}


class Prueba:
    def __init__(self, pid, flujo, ca, titulo, viewport, esperado):
        self.d = dict(id=pid, flujo=flujo, criterio=ca, titulo=titulo, viewport=f"{viewport['width']}x{viewport['height']}",
                      esperado=esperado, observado='', estado='no ejecutada', motivo='', requestIds=[], referencia='', evidencias=[], inicio=ahora())
        self.red = []

    def evidencia(self, tipo, nombre, contenido=None, pagina=None):
        contador['e'] += 1
        eid = f'E{contador["e"]:02d}'
        archivo = f'{eid}-{self.d["id"]}-{nombre}'
        if pagina is not None:
            pagina.screenshot(path=str(CARPETA / archivo), full_page=False)
        else:
            (CARPETA / archivo).write_text(contenido if isinstance(contenido, str) else json.dumps(contenido, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
        self.d['evidencias'].append({'id': f'{RUN_ID}-{eid}', 'tipo': tipo, 'archivo': archivo})

    def escuchar(self, pagina):
        """Guarda las llamadas del navegador al API Gateway con su respuesta. No guarda cabeceras (ahi va el token) ni los
        cuerpos de /auth (login y registro llevan la clave y el token). Los cuerpos largos se recortan y queda anotado."""
        def recortar(texto):
            return texto if len(texto) <= 1500 else texto[:1500] + f' ...(recortado: {len(texto)} caracteres en total)'

        def alResponder(r):
            if '/api/v1/' not in r.url:
                return
            x = {'hora': ahora(), 'metodo': r.request.method, 'url': r.url, 'estado': r.status, 'X-Request-Id': r.headers.get('x-request-id')}
            if '/auth/' in r.url:
                x['cuerpos'] = 'no se guardan (ruta de autenticacion)'
            else:
                try:
                    if r.request.post_data: x['enviado'] = recortar(r.request.post_data)
                    x['respuesta'] = recortar(r.text())
                except Exception:
                    x['respuesta'] = '(no disponible: la pagina ya habia cambiado)'
            self.red.append(x)
        pagina.on('response', alResponder)

    def guardar_red(self):
        if self.red:
            self.evidencia('solicitudes y respuestas (navegador)', 'solicitudes-y-respuestas.json', self.red)
            for x in self.red:
                if x['X-Request-Id'] and x['X-Request-Id'] not in self.d['requestIds']:
                    self.d['requestIds'].append(x['X-Request-Id'])

    def guardar_logs(self, rid, nombre='logs.txt'):
        time.sleep(1)
        lineas = [f'{f.replace(".log", ""):20} {l}' for f, l in sorted(lineas_log(rid), key=lambda x: x[0])]
        self.evidencia('logs del backend', nombre, f'# lineas con requestId {rid}\n' + '\n'.join(lineas))

    def cerrar(self, ok, observado):
        self.d['observado'] = observado
        self.d['estado'] = 'aprobada' if ok else 'fallida'


def correr(p, fn):
    print(f'-> {p.d["id"]} {p.d["titulo"]} ({p.d["viewport"]})', flush=True)
    p.d['inicio'] = ahora()          # hora real de inicio de esta prueba (el plan se arma antes de empezar)
    try:
        fn(p)
    except Bloqueada as e:
        p.d['estado'], p.d['motivo'] = 'bloqueada', str(e)[:300]
    except Exception as e:
        p.d['estado'], p.d['motivo'] = 'fallida', f'la prueba se detuvo: {type(e).__name__}: {str(e)[:250]}'
        if not p.d['observado']: p.d['observado'] = 'no se completo el procedimiento'
    p.d['fin'] = ahora()
    PRUEBAS.append(p.d)
    print(f'   {p.d["estado"].upper()}  {p.d["observado"][:160]} {p.d["motivo"][:160]}', flush=True)


# ---------------- acciones en la interfaz ----------------
def entrar(pg, correo):
    pg.goto(FRONT + '/index.html')
    if pg.locator('.navbar-toggler').is_visible():
        pg.click('.navbar-toggler'); pg.wait_for_timeout(400)
    pg.click('button.icono-boton[data-bs-target="#modalLogin"]'); pg.wait_for_selector('#modalLogin.show')
    pg.fill('#modalLogin [name=correo]', correo); pg.fill('#modalLogin [name=password]', cred()[correo])
    pg.click('#modalLogin button[type=submit]')
    fin = time.time() + 15
    while time.time() < fin and not pg.evaluate("sessionStorage.getItem('fornace_token')"):
        pg.wait_for_timeout(200)
    if not pg.evaluate("sessionStorage.getItem('fornace_token')"):
        raise Bloqueada(f'no se pudo iniciar sesion con {correo}')


def agregar_dos_productos(pg):
    pg.goto(FRONT + '/menu.html'); pg.wait_for_selector('#grilla-productos .card-producto button')
    ids = []
    for i in (0, 1):
        b = pg.locator('#grilla-productos .card-producto button').nth(i)
        ids.append(re.search(r"'(prod_\d+)'", b.get_attribute('onclick')).group(1))
        b.click()
    return ids


def esperar_texto(pg, selector, seg=15):
    fin = time.time() + seg
    while time.time() < fin:
        if pg.locator(selector).count() and pg.locator(selector).first.is_visible() and pg.inner_text(selector).strip():
            return pg.inner_text(selector).strip()
        pg.wait_for_timeout(200)
    return ''


def sin_scroll(pg):
    """En movil la pagina no debe desplazarse hacia el lado (todo cabe en el ancho de la pantalla)."""
    ancho, visible = pg.evaluate('[document.documentElement.scrollWidth, window.innerWidth]')
    return ancho <= visible + 1


def stock(ids):
    return {i: db['inventory_db'].productos.find_one({'id': i}, {'_id': 0, 'stock': 1})['stock'] for i in ids}


def pedido_bd(pid):
    p = db['orders_db'].pedidos.find_one({'id': pid}, {'_id': 0, 'id': 1, 'cuentaId': 1, 'estado': 1, 'total': 1, 'items.productoId': 1, 'items.cantidad': 1})
    return p


# ---------------- pruebas ----------------
def pr_catalogo(viewport):
    def fn(p):
        pg = ctx(viewport).new_page(); p.escuchar(pg)
        pg.goto(FRONT + '/menu.html'); pg.wait_for_selector('#grilla-productos .card-producto')
        tarjetas = pg.locator('#grilla-productos .card-producto')
        ui = [(tarjetas.nth(i).locator('h3').inner_text().strip(), clp(tarjetas.nth(i).locator('.precio').inner_text())) for i in range(tarjetas.count())]
        p.evidencia('captura', 'menu.png', pagina=pg); p.guardar_red()
        bd = sorted((x['nombre'], x['precio']) for x in db['inventory_db'].productos.find({'retirado': False, 'categoria': {'$ne': 'combo'}}, {'_id': 0, 'nombre': 1, 'precio': 1}))
        p.evidencia('consulta a la base', 'bd-productos.json', {'consulta': "inventory_db.productos {retirado:false, categoria != combo}", 'resultado': bd})
        rid = next((x['X-Request-Id'] for x in p.red if '/products' in x['url']), None)
        if rid: p.guardar_logs(rid)
        ok = sorted(ui) == bd and len(ui) > 0 and any(x['estado'] == 200 and '/products' in x['url'] for x in p.red)
        extra = ''
        if viewport == MOVIL:
            cabe = sin_scroll(pg); ok = ok and cabe; extra = f'; sin desplazamiento horizontal={cabe}'
        p.cerrar(ok, f'pantalla muestra {len(ui)} productos; base tiene {len(bd)}; nombres y precios iguales={sorted(ui) == bd}; GET /products -> '
                     + ', '.join(str(x['estado']) for x in p.red if '/products' in x['url']) + extra)
        pg.close()
    return fn


def pr_catalogo_caido(p):
    c = ctx(ESCRITORIO)
    pg = c.new_page(); p.escuchar(pg)
    pg.goto(FRONT + '/menu.html'); pg.wait_for_selector('#grilla-productos .card-producto button')
    pg.locator('#grilla-productos .card-producto button').first.click()          # un producto en el carrito antes de la falla
    servicio('stop', 'inventory')
    try:
        p.red.clear()
        pg.goto(FRONT + '/menu.html'); esperar_texto(pg, '#grilla-productos', 10); pg.wait_for_timeout(300)
        texto = pg.inner_text('body')
        p.evidencia('captura', 'menu-sin-inventory.png', pagina=pg)
        pg.goto(FRONT + '/carrito.html'); esperar_texto(pg, '#lista-carrito', 10); pg.wait_for_timeout(300)
        carrito = pg.inner_text('#lista-carrito')
        total_visible = pg.locator('#resumen-carrito').is_visible()
        p.evidencia('captura', 'carrito-sin-inventory.png', pagina=pg); p.guardar_red()
        rid = next((x['X-Request-Id'] for x in p.red if '/products' in x['url']), None)
        if rid: p.guardar_logs(rid)
        aviso = 'no disponible' in texto.lower() or 'intenta de nuevo' in texto.lower()
        dice_vacio = 'No hay productos disponibles por ahora' in texto
        aviso_carrito = 'no disponible' in carrito.lower()
        estado = [x['estado'] for x in p.red if '/products' in x['url']]
        p.cerrar(aviso and not dice_vacio and 503 in estado and aviso_carrito,
                 f'GET /products -> {estado}; menu: mensaje de error visible={aviso}, la grilla dice "No hay productos disponibles por ahora"={dice_vacio}; '
                 f'carrito: mensaje de error={aviso_carrito}, resumen con total visible={total_visible}')
        pg.close()
    finally:
        servicio('restart', 'inventory')


def pr_catalogo_recupera(p):
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    pg.goto(FRONT + '/menu.html'); pg.wait_for_selector('#grilla-productos .card-producto', timeout=20000)
    n = pg.locator('#grilla-productos .card-producto').count()
    p.evidencia('captura', 'menu-recuperado.png', pagina=pg); p.guardar_red()
    p.cerrar(n > 0, f'con inventory-service reiniciado el menu vuelve a mostrar {n} productos')
    pg.close()


def pr_compra(viewport, cuenta):
    def fn(p):
        pg = ctx(viewport).new_page(); p.escuchar(pg)
        entrar(pg, cuenta)
        ids = agregar_dos_productos(pg)
        antes = stock(ids)
        pg.goto(FRONT + '/carrito.html'); pg.wait_for_selector('#lista-carrito .item-carrito')
        fin = time.time() + 10
        while time.time() < fin and not pg.input_value('#form-entrega [name=calle]'): pg.wait_for_timeout(200)
        total_ui = clp(pg.inner_text('#carrito-total'))
        cabe = sin_scroll(pg)
        p.evidencia('captura', 'carrito.png', pagina=pg)
        with pg.expect_response(lambda r: r.url.endswith('/api/v1/orders') and r.request.method == 'POST', timeout=20000) as info:
            pg.click('#btn-confirmar')
        rid = info.value.headers.get('x-request-id')
        pg.wait_for_url(re.compile(r'.*/pagar/.*'), timeout=20000)
        p.evidencia('captura', 'pasarela.png', pagina=pg)
        pg.click('button[value=aprobado]'); pg.wait_for_url(re.compile(r'.*pago-retorno\.html.*'), timeout=20000)
        pid = re.search(r'pedido=([\w-]+)', pg.url).group(1)
        msg = esperar_texto(pg, '#pr-estado.alert-success', 25)
        cabe = cabe and sin_scroll(pg)
        p.evidencia('captura', 'retorno.png', pagina=pg); p.guardar_red()
        p.d['referencia'] = pid
        p.guardar_logs(rid, 'logs-crear-pedido.txt')
        # verificacion independiente: otra sesion del navegador y la base de datos
        pg2 = ctx(viewport).new_page()
        entrar(pg2, cuenta); pg2.goto(FRONT + '/mis-pedidos.html'); pg2.wait_for_selector('#mp-lista .resumen-total')
        tarjeta = pg2.locator('#mp-lista .resumen-total', has_text=pid)
        en_lista = tarjeta.count() == 1 and 'Pagado' in tarjeta.inner_text()
        p.evidencia('captura', 'mis-pedidos-otra-sesion.png', pagina=pg2)
        bd = pedido_bd(pid); despues = stock(ids)
        ventas = db['payments_db'].ventas.count_documents({'pedidoId': pid})
        p.evidencia('consulta a la base', 'bd-pedido.json', {'orders_db.pedidos': bd, 'payments_db.ventas (cantidad)': ventas,
                                                            'inventory_db.productos stock antes': antes, 'stock despues': despues})
        ok = bool('Pago confirmado' in msg and en_lista and bd and bd['estado'] == 'pagado' and bd['total'] == total_ui and ventas == 1
                  and all(despues[i] == antes[i] - 1 for i in ids))
        extra = ''
        if viewport == MOVIL:
            ok = ok and cabe; extra = f'; carrito y retorno sin desplazamiento horizontal={cabe}'
        p.cerrar(ok, f'pedido {pid}: pantalla "{msg[:40]}"; total carrito={total_ui}, total en base={bd and bd["total"]}; estado en base={bd and bd["estado"]}; '
                     f'ventas={ventas}; stock {antes} -> {despues}; visible como Pagado en otra sesion={en_lista}' + extra)
        pg.close(); pg2.close()
    return fn


def pr_fuera_cobertura(viewport):
    def fn(p):
        pg = ctx(viewport).new_page(); p.escuchar(pg)
        entrar(pg, 'pedro@ejemplo.cl')
        agregar_dos_productos(pg)
        antes = db['orders_db'].pedidos.count_documents({})
        pg.goto(FRONT + '/carrito.html'); pg.wait_for_selector('#lista-carrito .item-carrito')
        pg.wait_for_timeout(1500)
        pg.fill('#form-entrega [name=comuna]', 'Providencia')
        pg.click('#btn-confirmar')
        aviso = esperar_texto(pg, '#aviso-error', 15)
        pg.locator('#aviso-error').scroll_into_view_if_needed()
        p.evidencia('captura', 'carrito-fuera-de-cobertura.png', pagina=pg); p.guardar_red()
        despues = db['orders_db'].pedidos.count_documents({})
        rid = next((x['X-Request-Id'] for x in p.red if x['url'].endswith('/orders') and x['metodo'] == 'POST'), None)
        if rid: p.guardar_logs(rid)
        p.evidencia('consulta a la base', 'bd-conteo-pedidos.json', {'orders_db.pedidos antes': antes, 'despues': despues})
        estado = [x['estado'] for x in p.red if x['url'].endswith('/orders')]
        ok = '3 km' in aviso and despues == antes and 422 in estado
        extra = ''
        if viewport == MOVIL:
            cabe = sin_scroll(pg); ok = ok and cabe; extra = f'; sin desplazamiento horizontal={cabe}'
        p.cerrar(ok, f'POST /orders -> {estado}; mensaje: "{aviso}"; pedidos en la base {antes} -> {despues}' + extra)
        pg.close()
    return fn


def pr_reintento(p):
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'pedro@ejemplo.cl')
    antes = db['orders_db'].pedidos.count_documents({})
    # el mismo pedido enviado dos veces con la misma Idempotency-Key (como un reintento o un doble clic)
    r = pg.evaluate("""async () => {
        const clave = 'reintento' + Date.now();
        const cuerpo = {items: [{productoId: 'prod_002', cantidad: 1}]};
        const h = {headers: {'Idempotency-Key': clave}};
        const uno = await api('POST', '/orders', cuerpo, h).then(x => x.id).catch(e => 'error ' + e.status + ' ' + e.codigo);
        const dos = await api('POST', '/orders', cuerpo, h).then(x => x.id).catch(e => 'error ' + e.status + ' ' + e.codigo);
        return [uno, dos];
    }""")
    pg.wait_for_timeout(500); p.guardar_red()
    despues = db['orders_db'].pedidos.count_documents({})
    for x in p.red:
        if x['metodo'] == 'POST': p.guardar_logs(x['X-Request-Id'], f'logs-{x["X-Request-Id"]}.txt')
    p.evidencia('consulta a la base', 'bd-conteo-pedidos.json', {'respuestas (id de pedido)': r, 'orders_db.pedidos antes': antes, 'despues': despues})
    p.d['referencia'] = r[0]
    p.cerrar(r[0] == r[1] and r[0].startswith('ped_') and despues == antes + 1, f'primer envio -> {r[0]}, segundo envio -> {r[1]}; pedidos en la base {antes} -> {despues}')
    pg.close()


def pr_pedido_sin_inventory(p):
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'pedro@ejemplo.cl')
    agregar_dos_productos(pg)
    antes = db['orders_db'].pedidos.count_documents({})
    pg.goto(FRONT + '/carrito.html'); pg.wait_for_selector('#lista-carrito .item-carrito'); pg.wait_for_timeout(1500)
    servicio('stop', 'inventory')
    try:
        pg.click('#btn-confirmar')
        aviso = esperar_texto(pg, '#aviso-error', 20)
        p.evidencia('captura', 'carrito-sin-inventory.png', pagina=pg)
        medio = db['orders_db'].pedidos.count_documents({})
    finally:
        servicio('restart', 'inventory')
    # recuperacion: mismo carrito, se vuelve a confirmar
    pg.click('#btn-confirmar'); pg.wait_for_url(re.compile(r'.*/pagar/.*'), timeout=20000)
    p.evidencia('captura', 'reintento-ok-pasarela.png', pagina=pg); p.guardar_red()
    despues = db['orders_db'].pedidos.count_documents({})
    for x in p.red:
        if x['url'].endswith('/orders') and x['metodo'] == 'POST': p.guardar_logs(x['X-Request-Id'], f'logs-{x["X-Request-Id"]}.txt')
    p.evidencia('consulta a la base', 'bd-conteo-pedidos.json', {'antes': antes, 'con inventory caido': medio, 'despues de reintentar': despues})
    estado = [x['estado'] for x in p.red if x['url'].endswith('/orders') and x['metodo'] == 'POST']
    p.cerrar(bool(aviso) and medio == antes and despues == antes + 1,
             f'POST /orders -> {estado}; mensaje con inventory caido: "{aviso}"; pedidos {antes} -> {medio} (caido) -> {despues} (al reintentar)')
    pg.close()


def pr_detalle(viewport, cuenta):
    def fn(p):
        pg = ctx(viewport).new_page(); p.escuchar(pg)
        entrar(pg, cuenta)
        pg.goto(FRONT + '/mis-pedidos.html'); pg.wait_for_selector('#mp-lista .resumen-total')
        primero = pg.locator('#mp-lista .resumen-total').first
        pid = primero.locator('strong').first.inner_text().strip()
        p.d['referencia'] = pid
        primero.locator('button:has-text("Ver detalle")').click()
        pg.wait_for_selector('#md-cuerpo .badge', timeout=15000); pg.wait_for_timeout(900)
        cuerpo = pg.inner_text('#md-cuerpo')
        p.evidencia('captura', 'detalle.png', pagina=pg); p.guardar_red()
        rid = next((x['X-Request-Id'] for x in p.red if x['url'].endswith('/graphql')), None)
        if rid: p.guardar_logs(rid)
        bd = pedido_bd(pid)
        p.evidencia('consulta a la base', 'bd-pedido.json', {'orders_db.pedidos': bd})
        nombres = {'pendiente_pago': 'Pendiente de pago', 'pagado': 'Pagado', 'anulado': 'Anulado', 'en_preparacion': 'En preparación'}
        gql_ = [x for x in p.red if x['url'].endswith('/graphql')]
        coincide = bd is not None and nombres.get(bd['estado'], bd['estado']) in cuerpo and f"{bd['total']:,}".replace(',', '.') in cuerpo
        ok = coincide and len(gql_) == 1 and gql_[0]['estado'] == 200
        extra = ''
        if viewport == MOVIL:
            cabe = sin_scroll(pg); ok = ok and cabe; extra = f'; sin desplazamiento horizontal={cabe}'
        p.cerrar(ok, f'pedido {pid}: estado en base={bd and bd["estado"]}, total en base={bd and bd["total"]}; el detalle muestra ese estado y total={coincide}; '
                     f'llamadas GraphQL={len(gql_)}' + extra)
        pg.close()
    return fn


def pr_ajeno(p):
    ped = db['orders_db'].pedidos.find_one({'cuentaId': 'cta_0001'}, sort=[('creadoEn', -1)])
    if not ped: raise Bloqueada('no hay un pedido de camila para usar como recurso ajeno')
    pid = ped['id']; p.d['referencia'] = pid
    antes = pedido_bd(pid)
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'pedro@ejemplo.cl')
    pg.goto(FRONT + '/mis-pedidos.html'); pg.wait_for_selector('#mp-lista')
    r = pg.evaluate("""async (id) => {
        const ver = await api('GET', '/orders/' + id).then(() => 'vio el pedido').catch(e => e.status + ' ' + e.codigo);
        const g = await gql('query($id:ID!){resumenPedido(id:$id){id estado total}}', {id});
        const anular = await api('POST', '/orders/' + id + '/cancel', {motivo: 'prueba de acceso ajeno'}).then(() => 'anulo').catch(e => e.status + ' ' + e.codigo);
        return {rest: ver, graphql: g.errors ? g.errors[0].extensions.code : 'devolvio datos', anular};
    }""", pid)
    pg.wait_for_timeout(500); p.guardar_red()
    for x in p.red:
        if pid in x['url'] or x['url'].endswith('/graphql'): p.guardar_logs(x['X-Request-Id'], f'logs-{x["X-Request-Id"]}.txt')
    despues = pedido_bd(pid)
    p.evidencia('consulta a la base', 'bd-pedido-ajeno.json', {'respuestas': r, 'antes': antes, 'despues': despues})
    ok = r['rest'] == '404 NO_ENCONTRADO' and r['graphql'] == 'NO_ENCONTRADO' and r['anular'].startswith('404') and antes == despues
    p.cerrar(ok, f'pedro intenta ver y anular {pid} (de camila): REST {r["rest"]}, GraphQL {r["graphql"]}, anular {r["anular"]}; pedido sin cambios={antes == despues}')
    pg.close()


def pr_sin_sesion(p):
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    pg.goto(FRONT + '/mis-pedidos.html'); pg.wait_for_timeout(1500)
    redirigido = 'index.html?login=1' in pg.url
    p.evidencia('captura', 'sin-sesion.png', pagina=pg)
    # sesion expirada: se inicia sesion y luego la sesion se vence en la base (como si hubieran pasado los 15 minutos)
    entrar(pg, 'camila@ejemplo.cl')
    pg.goto(FRONT + '/mis-pedidos.html'); pg.wait_for_selector('#mp-lista .resumen-total')
    db['auth_db'].sesiones.update_many({'cuentaId': 'cta_0001', 'activa': True}, {'$set': {'expiraEn': '2000-01-01T00:00:00Z'}})
    sesiones = list(db['auth_db'].sesiones.find({'cuentaId': 'cta_0001'}, {'_id': 0, 'cuentaId': 1, 'activa': 1, 'expiraEn': 1}))
    p.evidencia('consulta a la base', 'bd-sesiones.json', {'auth_db.sesiones de cta_0001 (sin el hash del token)': sesiones})
    pg.reload(); aviso = esperar_texto(pg, '#mp-error', 15)
    token = pg.evaluate("sessionStorage.getItem('fornace_token')")
    p.evidencia('captura', 'sesion-expirada.png', pagina=pg); p.guardar_red()
    x401 = [x for x in p.red if x['estado'] == 401]
    if x401: p.guardar_logs(x401[-1]['X-Request-Id'])
    p.cerrar(redirigido and 'venció' in aviso and token is None and bool(x401),
             f'sin sesion: redirige a {pg.url if not redirigido else "index.html?login=1"}; sesion vencida: mensaje "{aviso}", token borrado={token is None}, respuestas 401={len(x401)}')
    pg.close()


def pr_rol(p):
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'pedro@ejemplo.cl')
    pg.goto(FRONT + '/panel.html'); pg.wait_for_timeout(1500)
    fuera = 'panel.html' not in pg.url
    hoy = time.strftime('%Y-%m-%d')
    r = pg.evaluate("async (d) => api('GET', `/admin/reports/sales?desde=${d}&hasta=${d}`).then(() => 'vio el reporte').catch(e => e.status + ' ' + e.codigo)", hoy)
    pg.wait_for_timeout(400)
    p.evidencia('captura', 'cliente-en-panel.png', pagina=pg); p.guardar_red()
    x = [y for y in p.red if '/reports/' in y['url']]
    if x: p.guardar_logs(x[0]['X-Request-Id'])
    p.cerrar(fuera and r == '403 SIN_PERMISO', f'cliente abre panel.html: termina en {pg.url.split("/")[-1]}; pide el reporte de ventas: {r}')
    pg.close()


def pr_graphql_inventory_caido(p):
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'camila@ejemplo.cl')
    pg.goto(FRONT + '/mis-pedidos.html'); pg.wait_for_selector('#mp-lista .resumen-total')
    servicio('stop', 'inventory')
    try:
        pg.locator('#mp-lista button:has-text("Ver detalle")').first.click()
        fin = time.time() + 15
        while time.time() < fin and pg.inner_text('#md-cuerpo').strip() in ('', 'Cargando…'): pg.wait_for_timeout(200)
        pg.wait_for_timeout(900)                      # termina la animacion del modal antes de la captura
        cuerpo = pg.inner_text('#md-cuerpo')
        p.evidencia('captura', 'detalle-sin-inventory.png', pagina=pg)
        resp = pg.evaluate("async () => { const id = document.querySelector('#mp-lista strong').textContent; "
                           "const g = await gql('query($id:ID!){resumenPedido(id:$id){id estado items{nombre producto{nombre}}}}', {id}); "
                           "return {conDatos: !!(g.data && g.data.resumenPedido), errores: (g.errors||[]).map(e => e.extensions.code + ' ' + (e.extensions.sistema||''))}; }")
    finally:
        servicio('restart', 'inventory')
    p.guardar_red()
    rid = next((x['X-Request-Id'] for x in p.red if x['url'].endswith('/graphql')), None)
    if rid: p.guardar_logs(rid)
    p.evidencia('respuesta graphql', 'graphql-parcial.json', resp)
    avisa = 'no disponible' in cuerpo.lower() or 'incompleto' in cuerpo.lower() or 'no pudimos' in cuerpo.lower()
    p.cerrar(avisa, f'GraphQL devolvio datos parciales={resp["conDatos"]} con errores {resp["errores"]}; la pantalla avisa que falta informacion={avisa}')
    pg.close()


def pr_graphql_limite(p):
    ped = db['orders_db'].pedidos.find_one({'cuentaId': 'cta_0001'}, sort=[('creadoEn', -1)])
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'camila@ejemplo.cl')
    pg.goto(FRONT + '/mis-pedidos.html'); pg.wait_for_selector('#mp-lista')
    completo = ('resumenPedido(id:"%s"){id estado estadoPago total creadoEn expiraEn boletaDisponible direccionEntrega{calle comuna referencia} '
                'historialEstados{estado fecha} items{productoId nombre cantidad precioUnitario producto{id nombre categoria descripcion precio imagen disponible}}}') % ped['id']
    r = pg.evaluate("async (q) => { const g = await gql(q); return {datos: g.data || null, codigos: (g.errors||[]).map(e => e.extensions.code)}; }",
                    'query{a:%s b:%s c:%s}' % (completo, completo, completo))
    pg.wait_for_timeout(400); p.guardar_red()
    rid = next((x['X-Request-Id'] for x in p.red if x['url'].endswith('/graphql')), None)
    if rid: p.guardar_logs(rid)
    p.evidencia('respuesta graphql', 'graphql-limite.json', r)
    p.cerrar('LIMITE_COSTO' in r['codigos'] and not r['datos'], f'consulta con 3 alias del detalle completo: codigos={r["codigos"]}, datos={r["datos"]}')
    pg.close()


def pr_pago_repetido(p):
    """El cliente vuelve atras desde el retorno y aprueba otra vez: la plataforma envia un segundo aviso firmado del mismo pago."""
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'camila@ejemplo.cl')
    ids = agregar_dos_productos(pg)
    antes = stock(ids)
    pg.goto(FRONT + '/carrito.html'); pg.wait_for_selector('#lista-carrito .item-carrito')
    fin = time.time() + 10
    while time.time() < fin and not pg.input_value('#form-entrega [name=calle]'): pg.wait_for_timeout(200)
    pg.click('#btn-confirmar'); pg.wait_for_url(re.compile(r'.*/pagar/.*'), timeout=20000)
    pg.click('button[value=aprobado]'); pg.wait_for_url(re.compile(r'.*pago-retorno\.html.*'), timeout=20000)
    pid = re.search(r'pedido=([\w-]+)', pg.url).group(1); p.d['referencia'] = pid
    esperar_texto(pg, '#pr-estado.alert-success', 25)
    pg.go_back(); pg.wait_for_selector('button[value=aprobado]', timeout=15000)
    p.evidencia('captura', 'pasarela-de-nuevo.png', pagina=pg)
    pg.click('button[value=aprobado]'); pg.wait_for_url(re.compile(r'.*pago-retorno\.html.*'), timeout=20000)
    msg = esperar_texto(pg, '#pr-estado.alert-success', 25)
    p.evidencia('captura', 'retorno-segundo-aviso.png', pagina=pg); p.guardar_red()
    time.sleep(1)
    pago = db['payments_db'].pagos.find_one({'pedidoId': pid}, {'_id': 0, 'id': 1, 'estado': 1, 'monto': 1})
    eventos = list(db['payments_db'].eventos.find({'pagoId': pago['id']}, {'_id': 0, 'eventoId': 1, 'estado': 1, 'monto': 1, 'recibidoEn': 1}))
    ventas = db['payments_db'].ventas.count_documents({'pedidoId': pid})
    bd = pedido_bd(pid); despues = stock(ids)
    p.evidencia('consulta a la base', 'bd-pago-repetido.json', {'payments_db.pagos': pago, 'payments_db.eventos (avisos recibidos)': eventos,
                                                                'payments_db.ventas (cantidad)': ventas, 'orders_db.pedidos': bd, 'stock antes': antes, 'stock despues': despues})
    desde = p.d['inicio'][:19]          # los logs usan la hora local sin zona
    avisos = []
    try:
        for l in open(LOGS / 'payments-service.log', encoding='utf-8', errors='ignore'):
            j = json.loads(l)
            if j.get('evento') == 'acceso' and j.get('ruta') == '/payments/webhook' and j.get('ts', '') >= desde: avisos.append(j['requestId'])
    except Exception:
        pass
    for n, rid in enumerate(avisos, 1):
        p.d['requestIds'].append(rid); p.guardar_logs(rid, f'logs-aviso-{n}.txt')
    ok = (len(eventos) == 2 and ventas == 1 and pago['estado'] == 'aprobado' and bd['estado'] == 'pagado' and 'Pago confirmado' in msg
          and all(despues[i] == antes[i] - 1 for i in ids))
    p.cerrar(ok, f'pedido {pid}: avisos de pago recibidos={len(eventos)}; ventas={ventas}; pago {pago["estado"]}; pedido {bd["estado"]}; stock {antes} -> {despues}')
    pg.close()


def pr_graphql_campo(p):
    ped = db['orders_db'].pedidos.find_one({'cuentaId': 'cta_0001'}, sort=[('creadoEn', -1)])
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'camila@ejemplo.cl')
    pg.goto(FRONT + '/mis-pedidos.html'); pg.wait_for_selector('#mp-lista')
    r = pg.evaluate("async (id) => { const g = await gql('query($id:ID!){resumenPedido(id:$id){id total clienteNombre}}', {id}); "
                    "return {datos: g.data ? g.data.resumenPedido : null, codigos: (g.errors||[]).map(e => e.extensions.code)}; }", ped['id'])
    pg.wait_for_timeout(400); p.guardar_red()
    rid = next((x['X-Request-Id'] for x in p.red if x['url'].endswith('/graphql')), None)
    if rid: p.guardar_logs(rid)
    p.evidencia('respuesta graphql', 'graphql-campo.json', r)
    p.d['referencia'] = ped['id']
    p.cerrar('CAMPO_NO_AUTORIZADO' in r['codigos'] and not r['datos'],
             f'cliente pide clienteNombre (solo para el personal) de su pedido {ped["id"]}: codigos={r["codigos"]}, datos={r["datos"]}')
    pg.close()


def pr_mi_cuenta_parcial(p):
    """Mi cuenta junta clients (perfil) y orders (pedidos) en una consulta GraphQL: si orders no responde, el perfil igual se muestra."""
    pg = ctx(ESCRITORIO).new_page(); p.escuchar(pg)
    entrar(pg, 'camila@ejemplo.cl')
    servicio('stop', 'orders')
    try:
        pg.goto(FRONT + '/mi-cuenta.html')
        fin = time.time() + 15
        while time.time() < fin and not pg.input_value('#form-perfil [name=nombreCompleto]'): pg.wait_for_timeout(200)
        pg.wait_for_timeout(1000)
        nombre = pg.input_value('#form-perfil [name=nombreCompleto]'); pedidos_txt = pg.inner_text('#mc-pedidos')
        p.evidencia('captura', 'mi-cuenta-sin-orders.png', pagina=pg)
    finally:
        servicio('restart', 'orders')
    pg.reload()
    fin = time.time() + 15
    while time.time() < fin and 'ped_' not in pg.inner_text('#mc-pedidos'): pg.wait_for_timeout(300)
    recuperado = pg.inner_text('#mc-pedidos')
    p.evidencia('captura', 'mi-cuenta-recuperada.png', pagina=pg); p.guardar_red()
    for x in p.red:
        if x['url'].endswith('/graphql'): p.guardar_logs(x['X-Request-Id'], f'logs-{x["X-Request-Id"]}.txt')
    perfil_bd = db['clients_db'].clientes.find_one({'cuentaId': 'cta_0001'}, {'_id': 0, 'nombreCompleto': 1})
    p.evidencia('consulta a la base', 'bd-perfil.json', {'clients_db.clientes (nombre)': perfil_bd})
    ok = bool(nombre) and nombre == perfil_bd['nombreCompleto'] and 'No pudimos cargar tus pedidos' in pedidos_txt and 'ped_' in recuperado
    p.cerrar(ok, f'con orders detenido: perfil "{nombre}" (igual a la base={nombre == perfil_bd["nombreCompleto"]}), pedidos: "{pedidos_txt[:50]}"; '
                 f'al volver orders: pedidos visibles={"ped_" in recuperado}')
    pg.close()


# ---------------- ejecucion ----------------
inicio = ahora()
with sync_playwright() as pw:
    chrome = os.environ.get('CHROME_PATH') or ('/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)
    nav = pw.chromium.launch(**({'executable_path': chrome} if chrome else {}), args=['--no-sandbox'])
    contextos = []

    def ctx(vp):
        """Contexto nuevo = sesion nueva del navegador (sessionStorage y localStorage vacios). El movil es emulado."""
        c = nav.new_context(ignore_https_errors=True, viewport=vp, **({'is_mobile': True, 'has_touch': True} if vp == MOVIL else {}))
        contextos.append(c)
        return c

    E, M = ESCRITORIO, MOVIL
    plan = [
        Prueba('PR01', 'F01', 'CA01', 'Catalogo: la pantalla muestra los productos de la base (escritorio)', E, 'el menu lista los mismos nombres y precios que inventory_db; GET /products 200'),
        Prueba('PR02', 'F01', 'CA02', 'Catalogo con inventory-service detenido (menu y carrito)', E, 'GET /products 503; el menu muestra un mensaje de error y no dice que no hay productos; el carrito muestra el error en vez de quedar en blanco'),
        Prueba('PR03', 'F01', 'CA03', 'Catalogo se recupera al volver inventory-service', E, 'al reiniciar inventory el menu vuelve a mostrar productos sin reiniciar el frontend'),
        Prueba('PR04', 'F04', 'CA04', 'Compra completa: pedido, pago y verificacion en otra sesion (escritorio)', E, 'pantalla "Pago confirmado"; pedido pagado en orders_db con el total del carrito; 1 venta; stock -1 por producto; visible como Pagado en otra sesion'),
        Prueba('PR05', 'F04', 'CA05', 'Pedido con comuna fuera de cobertura', E, 'POST /orders 422; mensaje de cobertura (3 km) en el carrito; no se crea pedido'),
        Prueba('PR06', 'F04', 'CA06', 'Reintento del mismo pedido con la misma Idempotency-Key', E, 'los dos envios devuelven el mismo pedido; la base suma un solo pedido'),
        Prueba('PR07', 'F04', 'CA07', 'Confirmar pedido con inventory-service detenido y reintentar al volver', E, 'mensaje de error en el carrito y ningun pedido creado; al volver el servicio, el mismo carrito crea un pedido'),
        Prueba('PR08', 'F05', 'CA08', 'Detalle del pedido propio por GraphQL coincide con la base (escritorio)', E, 'una llamada GraphQL 200; el detalle muestra el mismo estado y total que orders_db'),
        Prueba('PR09', 'F05', 'CA09', 'Otro cliente intenta ver y anular un pedido ajeno', E, 'REST 404 NO_ENCONTRADO, GraphQL NO_ENCONTRADO, anular 404; el pedido no cambia en la base'),
        Prueba('PR10', 'F05', 'CA10', 'Sin sesion y con sesion vencida', E, 'sin sesion redirige a iniciar sesion; con sesion vencida responde 401, borra el token y muestra "Tu sesion vencio"'),
        Prueba('PR11', 'F05', 'CA11', 'Cliente intenta entrar al panel y pedir el reporte de ventas', E, 'el panel lo devuelve al inicio; el reporte responde 403 SIN_PERMISO'),
        Prueba('PR12', 'F05', 'CA12', 'Detalle por GraphQL con inventory-service detenido', E, 'la pantalla avisa que falta informacion; no muestra el detalle como si estuviera completo'),
        Prueba('PR13', 'F05', 'CA13', 'Consulta GraphQL que supera el limite de costo', E, 'error LIMITE_COSTO y sin datos'),
        Prueba('PR14', 'F01', 'CA01', 'Catalogo: la pantalla muestra los productos de la base (movil)', M, 'igual que PR01 en 390x844'),
        Prueba('PR15', 'F04', 'CA04', 'Compra completa (movil)', M, 'igual que PR04 en 390x844'),
        Prueba('PR16', 'F05', 'CA08', 'Detalle del pedido propio por GraphQL (movil)', M, 'igual que PR08 en 390x844'),
        Prueba('PR17', 'F04', 'CA05', 'Pedido con comuna fuera de cobertura (movil)', M, 'igual que PR05 en 390x844, con el mensaje visible y sin desplazamiento horizontal'),
        Prueba('PR18', 'F04', 'CA26', 'El cliente vuelve a la pasarela y aprueba otra vez el mismo pago', E, 'se reciben 2 avisos firmados del mismo pago; 1 sola venta; pago aprobado; pedido pagado; stock baja una sola vez'),
        Prueba('PR19', 'F05', 'CA27', 'Cliente pide por GraphQL un campo reservado al personal', E, 'error CAMPO_NO_AUTORIZADO y sin datos'),
        Prueba('PR20', 'F07', 'CA28', 'Mi cuenta con orders-service detenido y al volver', E, 'el perfil (clients) se muestra igual que en la base; la seccion de pedidos dice que no se pudieron cargar; al volver orders se ven los pedidos'),
    ]
    funciones = {'PR01': pr_catalogo(E), 'PR02': pr_catalogo_caido, 'PR03': pr_catalogo_recupera, 'PR04': pr_compra(E, 'camila@ejemplo.cl'),
                 'PR05': pr_fuera_cobertura(E), 'PR06': pr_reintento, 'PR07': pr_pedido_sin_inventory, 'PR08': pr_detalle(E, 'camila@ejemplo.cl'),
                 'PR09': pr_ajeno, 'PR10': pr_sin_sesion, 'PR11': pr_rol, 'PR12': pr_graphql_inventory_caido, 'PR13': pr_graphql_limite,
                 'PR14': pr_catalogo(M), 'PR15': pr_compra(M, 'camila@ejemplo.cl'), 'PR16': pr_detalle(M, 'camila@ejemplo.cl'),
                 'PR17': pr_fuera_cobertura(M), 'PR18': pr_pago_repetido, 'PR19': pr_graphql_campo, 'PR20': pr_mi_cuenta_parcial}
    solo = [a for a in sys.argv[2:] if a.startswith('PR')]
    for p in plan:
        if solo and p.d['id'] not in solo: continue
        correr(p, funciones[p.d['id']])
        for c in contextos: c.close()
        contextos.clear()
    navegador = f'Chromium {nav.version} (Playwright, sin interfaz)'
    nav.close()

# ---------------- registro ----------------
def version_de(cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0]
    except Exception: return '?'
env = {'mongodb': 'MongoDB ' + db.server_info().get('version', '?'),
       'vault': ' '.join(version_de([os.environ.get('VAULT_BIN', 'vault'), 'version']).split()[:2]).rstrip(','),
       'activemq': pathlib.Path(os.environ.get('ACTIVEMQ_HOME', '?')).name}
reg = {'ejecucion': RUN_ID, 'version': version(), 'inicio': inicio, 'fin': ahora(), 'ejecutor': os.environ.get('EJECUTOR', os.environ.get('USERNAME', os.environ.get('USER', '?'))),
       'entorno': {'sistema': platform.platform(), 'python': platform.python_version(), 'navegador': navegador, 'modo': 'local (scripts/stack.py): cada servicio es un proceso del equipo',
                   'mongodb': env['mongodb'], 'vault': env['vault'], 'activemq': env['activemq'],
                   'viewports': 'escritorio 1366x768; movil 390x844 emulado (Chromium, is_mobile)'},
       'pruebas': PRUEBAS}
(CARPETA / f'registro-{RUN_ID}.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding='utf-8')
cuenta = {k: sum(1 for x in PRUEBAS if x['estado'] == k) for k in ('aprobada', 'fallida', 'bloqueada', 'no ejecutada')}
md = [f'# Registro de ejecución {RUN_ID}', '',
      f'- Versión: `{reg["version"]}`', f'- Inicio: {reg["inicio"]} · Fin: {reg["fin"]}', f'- Ejecutor: {reg["ejecutor"]}',
      f'- Sistema: {reg["entorno"]["sistema"]} · Python {reg["entorno"]["python"]}', f'- Navegador: {navegador}',
      f'- Modo: {reg["entorno"]["modo"]} ({reg["entorno"]["mongodb"]}, {reg["entorno"]["vault"]}, {reg["entorno"]["activemq"]})',
      f'- Viewports: {reg["entorno"]["viewports"]}', '',
      f'Resultado: {cuenta["aprobada"]} aprobadas, {cuenta["fallida"]} fallidas, {cuenta["bloqueada"]} bloqueadas, {cuenta["no ejecutada"]} no ejecutadas.', '',
      '| Prueba | Flujo | CA | Viewport | Estado | Resultado observado | Referencia | Evidencias |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
for x in PRUEBAS:
    obs = (x['observado'] + (' · ' + x['motivo'] if x['motivo'] else '')).replace('|', '/')
    md.append(f"| {x['id']} | {x['flujo']} | {x['criterio']} | {x['viewport']} | {x['estado']} | {obs} | {x['referencia'] or ''} {' '.join(x['requestIds'][:3])} | "
              + '<br>'.join(f"[{e['id']}]({e['archivo']})" for e in x['evidencias']) + ' |')
md += ['', '## Esperado por prueba', ''] + [f"- **{x['id']}** ({x['titulo']}): {x['esperado']}" for x in PRUEBAS]
(CARPETA / f'registro-{RUN_ID}.md').write_text('\n'.join(md), encoding='utf-8')
print(f'\n{RUN_ID}: {cuenta}  ->  {CARPETA}')
