"""🔄 Pasar correcciones entre la web y el APK (Hugo, 14-dic, issue #9): solo edit: y wpt:, gana lo más nuevo de cada lado,
lo borrado también se borra, se ve un resumen antes de aplicar y el archivo se abre directo (openIncoming)."""
import asyncio, http.server, threading, functools, os, json
from playwright.async_api import async_playwright
SITE = os.environ.get('RUMBO_SITE', '.')
def ok(c, m):
    print(('  ✔ ' if c else '  ✘ ') + m); assert c, m
async def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8818), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        async def abrir():
            ctx = await b.new_context(viewport={'width': 412, 'height': 860}); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.add_init_script("navigator.geolocation.watchPosition=(ok)=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};window.confirm=()=>true;")
            await pg.goto('http://127.0.0.1:8818/index.html'); await pg.wait_for_function('!!window.__ok')
            await pg.evaluate("shareFile=async(n,t)=>{window.__file={n,t}};")
            return pg
        W = await abrir(); A = await abrir()   # dos navegadores = dos teléfonos (o la web y el APK)
        E = lambda i, n, extra='': "{id:'%s',type:'path',kind:'calle',name:'%s',pts:[[-54.8,-68.3],[-54.801,-68.301]]%s}" % (i, n, extra)
        # la app ya tenía de una copia vieja: e1 (igual), e2 (vieja, sin fecha), e3 (se va a borrar en la web), e4 (la cambia la app después)
        await A.evaluate("""async()=>{SYNC.quiet++;for(const e of [%s,%s,%s,%s])await DB.put('kv','edit:'+e.id,e);SYNC.quiet--;}""" % (E('e1','Uno'), E('e2','Dos'), E('e3','Tres'), E('e4','Cuatro')))
        await W.evaluate("""async()=>{SYNC.quiet++;for(const e of [%s,%s,%s,%s])await DB.put('kv','edit:'+e.id,e);SYNC.quiet--;
          const e2=%s;await DB.put('kv','edit:e2',e2);                 // la web cambió e2 (ahora con fecha)
          await DB.del('kv','edit:e3');                                // y borró e3
          const n=%s;await DB.put('kv','edit:n1',n);                   // y calcó una nueva
          await DB.put('kv','wpt:p1',{id:'p1',lat:-54.8,lon:-68.3,type:'punto',name:'Mirador',t:1});
          await new Promise(r=>setTimeout(r,20));}""" % (E('e1','Uno'), E('e2','Dos'), E('e3','Tres'), E('e4','Cuatro'), E('e2','Dos corregida'), E('n1','Nueva')))
        await A.evaluate("async()=>{await new Promise(r=>setTimeout(r,30));await DB.put('kv','edit:e4',%s);}" % E('e4','Cuatro de la app'))   # la app cambió e4 después
        await W.evaluate("syncExport()"); await W.wait_for_function("!!window.__file")
        f = await W.evaluate("window.__file"); j = json.loads(f['t'])
        ok(f['n'].startswith('rumbo-correcciones-') and f['n'].endswith('.json') and j['tipo'] == 'rumbo-correcciones', 'Mandar arma el archivo de correcciones (%s)' % f['n'])
        ok(all(x['k'].startswith(('edit:', 'wpt:')) for x in j['items']) and 'edit:e3' in j['del'], 'lleva solo correcciones y puntos, y lo borrado')
        # en la app: abrirlo desde WhatsApp/Archivos (openIncoming) muestra el resumen
        await A.evaluate("t=>openIncoming('rumbo-correcciones.json',t)", f['t']); await A.wait_for_timeout(400)
        t = await A.evaluate("$('#sheet')?$('#sheet').innerText.replace(/\\n/g,' | '):document.body.innerText.slice(0,600)"); print('   resumen:', t[:400])
        ok('Recibir correcciones' in t and 'Nuevas' in t and 'Borradas' in t, 'abrir el archivo muestra el resumen antes de aplicar')
        P = await A.evaluate("async t=>{const P=await syncPlan(JSON.parse(t));return {n:P.nuevas.map(x=>x.k),c:P.cambia.map(x=>x.k),b:P.borra,q:P.quedan,i:P.iguales};}", f['t']); print('   plan:', P)
        ok(sorted(P['n']) == ['edit:n1', 'wpt:p1'] and P['c'] == ['edit:e2'] and P['b'] == ['edit:e3'], 'nuevas: n1 y el punto · cambiada: e2 · borrada: e3')
        ok(P['q'] == ['edit:e4'] and P['i'] >= 1, 'e4 queda como está en la app (la cambiaste ahí después); e1 ya estaba igual')
        # sin tocar nada todavía
        ok(await A.evaluate("DB.has('kv','edit:e3')"), 'antes de Aplicar no cambia nada')
        await A.click('[data-act=go]'); await A.wait_for_timeout(500)
        r = await A.evaluate("""async()=>({e2:(await DB.get('kv','edit:e2')).name,e3:await DB.has('kv','edit:e3'),e4:(await DB.get('kv','edit:e4')).name,n1:await DB.has('kv','edit:n1'),
          p1:await DB.has('kv','wpt:p1'),mk:!!wptMk.p1,del:Object.keys((await DB.get('kv','sync:del'))||{})})""")
        print('   app:', r)
        ok(r['e2'] == 'Dos corregida' and not r['e3'] and r['e4'] == 'Cuatro de la app' and r['n1'] and r['p1'] and r['mk'], 'Aplicar: agrega, cambia, borra y respeta lo más nuevo de acá; el punto aparece en el mapa')
        ok('edit:e3' in r['del'], 'lo borrado allá queda anotado acá también')
        # de vuelta: la app manda a la web → e4 de la app llega, e3 no revive
        await A.evaluate("window.__file=null;syncExport()"); await A.wait_for_function("!!window.__file")
        f2 = await A.evaluate("window.__file.t")
        P2 = await W.evaluate("async t=>{const P=await syncPlan(JSON.parse(t));await syncApply(P);return {c:P.cambia.map(x=>x.k),n:P.nuevas.map(x=>x.k)}}", f2); print('   vuelta:', P2)
        r2 = await W.evaluate("async()=>({e4:(await DB.get('kv','edit:e4')).name,e3:await DB.has('kv','edit:e3')})")
        ok(r2['e4'] == 'Cuatro de la app' and not r2['e3'] and P2['n'] == [], 'en la otra dirección llega el cambio de la app y lo borrado no revive')
        # otra vez: ya está todo igual
        await W.evaluate("t=>syncPreview(JSON.parse(t),'x.json')", f2); await W.wait_for_timeout(300)
        ok('Ya está todo igual' in await W.evaluate("document.body.innerText"), 'pasarlo de nuevo dice que ya está todo igual')
        # restaurar una copia completa no cuenta como cambio nuevo
        await W.evaluate("async()=>{await restoreBackup({kv:[{k:'edit:z',v:{id:'z',type:'path',kind:'calle',name:'Z',t:5,pts:[[-54.8,-68.3],[-54.801,-68.301]]}}]});}")
        ok(await W.evaluate("(async()=>!(await DB.get('kv','edit:z')).mt)()"), 'lo que entra con la copia completa no se marca como cambiado ahora')
        await W.wait_for_timeout(800)   # que termine de dibujar (en GitHub va más lento)
        print('ERRORES JS:', errs or 'ninguno'); ok(not errs, 'sin errores de JS')
        await b.close()
    srv.shutdown()
asyncio.run(main())
