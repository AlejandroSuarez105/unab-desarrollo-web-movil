"""Evaluacion 3: junta los registros de las ejecuciones y arma los resultados, los indicadores y la matriz de trazabilidad.

Uso:  python scripts/resumen_e3.py --base RUN01 --final RUN02 RUN03 [--regresion RUN04]
  --base       ejecucion de la linea base (antes de corregir)
  --final      ejecuciones independientes de la version final (deben tener el mismo commit)
  --regresion  nombre que se le da a la bateria completa (lee impl/tests/resultados/*.json de esa corrida)
Escribe informe-evaluacion-3/resultados.md y informe-evaluacion-3/matriz-trazabilidad.xlsx. No inventa nada: todo sale de los registros."""
import sys, json, glob, pathlib, argparse

IMPL = pathlib.Path(__file__).resolve().parents[1]
E3 = IMPL.parent / 'informe-evaluacion-3'
ap = argparse.ArgumentParser()
ap.add_argument('--base', required=True)
ap.add_argument('--final', nargs='+', required=True)
ap.add_argument('--regresion', default=None)
a = ap.parse_args()

# ---------------- datos del plan (mismos IDs que el informe) ----------------
FLUJOS = {
    'F01': ('P01 Inicio, P02 Menú', 'Visitante', 'API Gateway → inventory'),
    'F02': ('P08 Registro, P09 Confirmar correo', 'Visitante', 'API Gateway → clients → auth → notifications (correo: doble)'),
    'F03': ('P06 Iniciar sesión', 'Todos', 'API Gateway → auth'),
    'F04': ('P03 Carrito, P10 Pago', 'Cliente', 'API Gateway → orders → clients, inventory; payments; pasarela (doble); ActiveMQ → dispatch'),
    'F05': ('P11 Mis pedidos', 'Cliente', 'API Gateway → orders; API Gateway → GraphQL → orders + inventory'),
    'F06': ('P11 Mis pedidos', 'Cliente', 'API Gateway → orders → inventory, payments'),
    'F07': ('P12 Mi cuenta', 'Cliente', 'API Gateway → GraphQL → clients + orders; API Gateway → clients'),
    'F08': ('P11 Mis pedidos', 'Cliente', 'API Gateway → payments'),
    'F09': ('P13 Productos', 'Administrador, dueño', 'API Gateway → inventory'),
    'F10': ('P14 Pedidos y ventas', 'Cajero, administrador', 'API Gateway → orders, payments'),
    'F11': ('P15 Despacho', 'Encargado de despachos', 'orders → ActiveMQ → dispatch; API Gateway → dispatch'),
    'F12': ('P16 Clientes', 'Administrador', 'API Gateway → clients → auth'),
    'F13': ('P17 Usuarios', 'Administrador', 'API Gateway → auth'),
    'F14': ('P18 Reporte de ventas', 'Dueño, administrador', 'API Gateway → payments'),
    'F15': ('P05 Contacto', 'Visitante', 'API Gateway → notifications'),
}
# CA: (requisitos, flujo, criterio, pruebas). PRxx se leen de los registros; las demas, de las suites de la regresion.
CAS = {
    'CA01': ('RF1 RF7', 'F01', 'El menú muestra los mismos nombres y precios que la base', ['PR01', 'PR14']),
    'CA02': ('RF1', 'F01', 'Con inventory caído el menú y el carrito muestran un error, no quedan vacíos', ['PR02']),
    'CA03': ('RF1', 'F01', 'Al volver inventory el menú se recupera', ['PR03']),
    'CA04': ('RF1 RF2 RF4 RF8', 'F04', 'Compra: pagado en la base con el total del carrito, 1 venta, stock -1, visible en otra sesión', ['PR04', 'PR15']),
    'CA05': ('RF2', 'F04', 'Comuna fuera de cobertura: 422, mensaje y ningún pedido', ['PR05', 'PR17']),
    'CA06': ('RF1', 'F04', 'Reintento con la misma Idempotency-Key: un solo pedido', ['PR06']),
    'CA07': ('RF1 RF2', 'F04', 'Inventory caído al confirmar: error y ningún pedido; al volver, se crea uno', ['PR07']),
    'CA08': ('RF3 RF12', 'F05', 'Detalle por GraphQL igual a la base', ['PR08', 'PR16']),
    'CA09': ('RF12', 'F05', 'Pedido ajeno: 404 en REST y GraphQL, sin cambios', ['PR09']),
    'CA10': ('RF12', 'F05', 'Sin sesión redirige; sesión vencida 401 y aviso', ['PR10']),
    'CA11': ('RF9 RF12', 'F14', 'Cliente no entra al panel; reporte 403', ['PR11']),
    'CA12': ('RF3', 'F05', 'GraphQL parcial: la pantalla avisa que falta información', ['PR12']),
    'CA13': ('RF12', 'F05', 'GraphQL sobre el costo máximo: LIMITE_COSTO', ['PR13']),
    'CA14': ('RF5 RF6 RF11', 'F02', 'Registro pendiente, correo, enlace de un solo uso', ['E2E-03', 'E2E-04', 'E2E-05', 'E2E-06', 'CT-S03', 'CT-S04', 'CT-S05']),
    'CA15': ('RF12', 'F03', 'Token solo en sessionStorage; bloqueo por intentos; logout revoca', ['E2E-07', 'CT-S01', 'CT-S02', 'T-DAT-13', 'GW-RL-SENSIBLE']),
    'CA16': ('RF3', 'F06', 'Anular pedido propio con motivo; ajeno 404', ['E2E-15', 'CT-S15', 'T-AUT-03']),
    'CA17': ('RF5', 'F07', 'Mi cuenta muestra y guarda el perfil', ['E2E-13', 'CT-S24', 'CT-S25']),
    'CA18': ('RF8', 'F08', 'Boleta solo de pedidos pagados propios', ['E2E-12', 'CT-S23', 'T-AUT-04']),
    'CA19': ('RF7 RF10', 'F09', 'Productos y stock solo administrador y dueño', ['CT-S07', 'CT-S08', 'CT-S09', 'CT-S10', 'CT-S11', 'T-AUT-05']),
    'CA20': ('RF4', 'F10', 'Pedidos y ventas de la caja; estados en orden', ['CT-S16', 'CT-S17', 'CT-S22', 'T-AUT-07']),
    'CA21': ('RF13', 'F11', 'Orden de despacho por la cola, sin precios, imprimible', ['E2E-17', 'E2E-18', 'CT-S18', 'CT-S19', 'CMP-07']),
    'CA22': ('RF6 RF10', 'F12', 'Mantener clientes; los pedidos se conservan', ['CT-S26', 'CT-S27', 'CT-S28', 'CT-S29']),
    'CA23': ('RF10 RF12', 'F13', 'Mantener usuarios sin ver contraseñas', ['CT-S30', 'CT-S31', 'CT-S32', 'CT-S33', 'E2E-22']),
    'CA24': ('RF9', 'F14', 'Reporte solo dueño y administrador', ['E2E-20', 'CT-S34', 'T-AUT-09']),
    'CA25': ('RF14', 'F15', 'Mensaje de contacto guardado', ['E2E-14', 'CT-S35']),
    'CA26': ('RF2 RF4', 'F04', 'Aviso de pago repetido: una sola venta', ['PR18']),
    'CA27': ('RF12', 'F05', 'Campo GraphQL reservado: CAMPO_NO_AUTORIZADO', ['PR19']),
    'CA28': ('RF5 RF12', 'F07', 'Mi cuenta con orders caído: perfil visible y aviso; se recupera', ['PR20']),
}
REQUISITOS = [f'RF{i}' for i in range(1, 15)]
# requisitos que dependen de un doble de prueba (L01): la conclusion vale solo para el contrato simulado
LIMITE = {'RF2': 'pago probado contra el doble de prueba (L01)', 'RF8': 'envío del correo probado contra el doble de prueba (L01)',
          'RF11': 'correo probado contra el doble de prueba (L01)'}

# ---------------- lectura de registros ----------------
def registro(run):
    f = E3 / 'evidencias' / run / f'registro-{run}.json'
    if not f.exists(): sys.exit(f'falta {f}')
    return json.load(open(f, encoding='utf-8'))

base = registro(a.base)
finales = [registro(r) for r in a.final]
versiones = {r['version'] for r in finales}
if len(versiones) != 1: print('AVISO: las ejecuciones finales no tienen la misma version:', versiones)
if any('sin commit' in v for v in versiones): print('AVISO: alguna ejecucion final se hizo con cambios sin commit')
version_final = sorted(versiones)[0]

def estados(reg):
    return {p['id']: p for p in reg['pruebas']}

E_BASE = estados(base)
E_FIN = [estados(r) for r in finales]
PRUEBAS = [p['id'] for p in finales[0]['pruebas']]

def consolidado(pid):
    """Regla del protocolo: aprobada solo si se aprobo en todas las ejecuciones finales; distinta entre ejecuciones = intermitente."""
    vals = [e[pid]['estado'] if pid in e else 'no ejecutada' for e in E_FIN]
    if len(set(vals)) > 1: return 'intermitente'
    return vals[0]

REG = {}
if a.regresion:
    # solo cuentan las suites ejecutadas despues de las ejecuciones finales (no los resultados guardados de la Unidad 2)
    import datetime
    desde = min(datetime.datetime.fromisoformat(r['inicio']) for r in finales)
    viejas = []
    for f in glob.glob(str(IMPL / 'tests' / 'resultados' / '*.json')):
        try: d = json.load(open(f, encoding='utf-8'))
        except Exception: continue
        if 'casos' not in d: continue
        cuando = datetime.datetime.fromisoformat(d.get('ejecutado', '2000-01-01T00:00:00Z').replace('Z', '+00:00'))
        if cuando < desde: viejas.append(d['suite']); continue
        for c in d['casos']:
            REG[c['id']] = (c['estado'], d['suite'])
    if viejas: print('AVISO: suites con resultados anteriores a las ejecuciones finales (no se usan):', ', '.join(sorted(viejas)))

def estado_regresion(tid):
    casos = {k: v for k, v in REG.items() if k == tid or k.startswith(tid + '-')}
    if not casos: return 'no ejecutada', ''
    ok = all(v[0] == 'OK' for v in casos.values())
    return ('aprobada' if ok else 'fallida'), ', '.join(sorted({v[1] for v in casos.values()}))

def estado_prueba(tid):
    return consolidado(tid) if tid.startswith('PR') else estado_regresion(tid)[0]

def conclusion_ca(ca):
    est = [estado_prueba(t) for t in CAS[ca][3]]
    if all(e == 'aprobada' for e in est): return 'demostrada'
    if any(e == 'aprobada' for e in est): return 'parcialmente demostrada'
    return 'no demostrada'

# ---------------- indicadores ----------------
con_ca = {r for ca in CAS.values() for r in ca[0].split()}
req_estado = {}
for r in REQUISITOS:
    cs = [conclusion_ca(c) for c, v in CAS.items() if r in v[0].split()]
    req_estado[r] = 'sin criterio' if not cs else ('demostrado' if all(x == 'demostrada' for x in cs) else ('parcialmente demostrado' if any(x != 'no demostrada' for x in cs) else 'no demostrado'))
cons = {p: consolidado(p) for p in PRUEBAS}
cuenta = {k: sum(1 for v in cons.values() if v == k) for k in ('aprobada', 'fallida', 'bloqueada', 'no ejecutada', 'intermitente')}
ejecutadas = cuenta['aprobada'] + cuenta['fallida'] + cuenta['intermitente']
def pct(n, d): return f'{n}/{d} = {100 * n / d:.1f} %' if d else 'no calculable (denominador 0)'
ind = [
    ('Cobertura del diseño', pct(len(con_ca & set(REQUISITOS)), len(REQUISITOS)), 'requisitos RF1–RF14 con criterio y prueba definidos / 14'),
    ('Ejecución del plan (PR01–PR%02d)' % len(PRUEBAS), pct(cuenta['aprobada'] + cuenta['fallida'] + cuenta['intermitente'], len(PRUEBAS)), f"pruebas distintas con resultado / planificadas; bloqueadas {cuenta['bloqueada']}, no ejecutadas {cuenta['no ejecutada']}"),
    ('Aprobación observada', pct(cuenta['aprobada'], ejecutadas), f"aprobadas en todas las ejecuciones finales / ejecutadas; fallidas {cuenta['fallida']}, intermitentes {cuenta['intermitente']}"),
    ('Logro demostrado', pct(sum(1 for v in req_estado.values() if v == 'demostrado'), len(REQUISITOS)), 'requisitos con todos sus criterios demostrados / 14; un requisito parcial no cuenta'),
]

# ---------------- resultados.md ----------------
def fila_run(reg):
    c = {k: sum(1 for p in reg['pruebas'] if p['estado'] == k) for k in ('aprobada', 'fallida', 'bloqueada', 'no ejecutada')}
    return f"| {reg['ejecucion']} | `{reg['version']}` | {reg['inicio']} | {reg['ejecutor']} | {reg['entorno']['navegador']} | {c['aprobada']} | {c['fallida']} | {c['bloqueada']} | {c['no ejecutada']} |"

md = ['# Resultados de las ejecuciones', '', f'Generado por `impl/scripts/resumen_e3.py` a partir de los registros de `evidencias/`. Versión final: `{version_final}`.', '',
      '## Ejecuciones', '', '| Ejecución | Versión | Inicio | Ejecutor | Navegador | Aprobadas | Fallidas | Bloqueadas | No ejecutadas |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |',
      fila_run(base)] + [fila_run(r) for r in finales]
if a.regresion:
    suites = {}
    for k, (e, s_) in REG.items(): suites.setdefault(s_, [0, 0]); suites[s_][1] += 1; suites[s_][0] += e == 'OK'
    md += ['', f'Regresión {a.regresion} (batería completa sobre la versión final): ' + ', '.join(f'{s_} {o}/{t}' for s_, (o, t) in sorted(suites.items()))
           + f'. Total {sum(o for o, t in suites.values())}/{sum(t for o, t in suites.values())}.']
md += ['', '## Prueba por prueba', '', f'| Prueba | Flujo | CA | Viewport | {a.base} (línea base) | ' + ' | '.join(a.final) + ' | Resultado consolidado |',
       '| --- | --- | --- | --- | --- | ' + ' | '.join('---' for _ in a.final) + ' | --- |']
for pid in PRUEBAS:
    p0 = E_FIN[0][pid]
    md.append(f"| {pid} | {p0['flujo']} | {p0['criterio']} | {p0['viewport']} | {E_BASE.get(pid, {}).get('estado', 'no ejecutada')} | "
              + ' | '.join(e.get(pid, {}).get('estado', 'no ejecutada') for e in E_FIN) + f' | {cons[pid]} |')
md += ['', '## Indicadores (versión final)', '', '| Indicador | Valor | Cómo se calcula |', '| --- | --- | --- |'] + [f'| {n} | {v} | {c} |' for n, v, c in ind]
md += ['', 'Los porcentajes describen estas ejecuciones en este entorno; no son probabilidad de éxito en producción.', '',
       '## Requisitos', '', '| Requisito | Criterios | Conclusión | Límite de validez |', '| --- | --- | --- | --- |']
for r in REQUISITOS:
    md.append(f"| {r} | {', '.join(f'{c} ({conclusion_ca(c)})' for c, v in CAS.items() if r in v[0].split())} | {req_estado[r]} | {LIMITE.get(r, 'entorno local, datos ficticios')} |")
(E3 / 'resultados.md').write_text('\n'.join(md) + '\n', encoding='utf-8')

# ---------------- matriz de trazabilidad (Excel) ----------------
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
wb = Workbook(); ws = wb.active; ws.title = 'Trazabilidad'
cab = ['Requisito', 'Flujo', 'Pantalla', 'Rol', 'Servicio o integración', 'Criterio', 'Descripción del criterio', 'Prueba',
       'Ejecución', 'Estado', 'Evidencias', 'Conclusión del criterio', 'Límite de validez']
ws.append(cab)
for ca, (reqs, fl, texto, pruebas) in CAS.items():
    pant, rol, serv = FLUJOS[fl]
    for t in pruebas:
        if t.startswith('PR'):
            ejec = ', '.join(r['ejecucion'] for r in finales)
            est = cons.get(t, 'no ejecutada')
            ev = '; '.join(f"{r['ejecucion']}: " + ', '.join(e['id'] for e in estados(r).get(t, {}).get('evidencias', [])) for r in finales)
        else:
            est, suite = estado_regresion(t)
            ejec = a.regresion or 'no ejecutada'
            ev = f'impl/tests/resultados/{suite}.json' if suite else ''
        lim = '; '.join(LIMITE[r] for r in reqs.split() if r in LIMITE) or 'entorno local, datos ficticios'
        ws.append([reqs, fl, pant, rol, serv, ca, texto, t, ejec, est, ev, conclusion_ca(ca), lim])
for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='8A1F1F')
for fila in ws.iter_rows(min_row=2):
    for c in fila: c.alignment = Alignment(wrap_text=True, vertical='top')
    color = {'aprobada': 'E2F0D9', 'fallida': 'F8D7DA', 'intermitente': 'FFF3CD', 'bloqueada': 'FFF3CD', 'no ejecutada': 'EDEDED'}.get(fila[9].value)
    if color: fila[9].fill = PatternFill('solid', fgColor=color)
for col, w in zip('ABCDEFGHIJKLM', (12, 7, 22, 16, 34, 7, 40, 14, 14, 12, 40, 18, 30)): ws.column_dimensions[col].width = w
ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
w2 = wb.create_sheet('Indicadores'); w2.append(['Indicador', 'Valor', 'Cómo se calcula'])
for x in ind: w2.append(list(x))
for c in w2[1]: c.font = Font(bold=True)
for col, w in zip('ABC', (34, 22, 80)): w2.column_dimensions[col].width = w
wb.save(E3 / 'matriz-trazabilidad.xlsx')
print('\n'.join(f'{n}: {v}' for n, v, _ in ind))
print(f'consolidado: {cuenta}')
print(f'-> {E3 / "resultados.md"} y {E3 / "matriz-trazabilidad.xlsx"}')
