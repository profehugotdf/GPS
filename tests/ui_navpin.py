"""Guiando una ruta, tocar un punto del mapa deja pasar por ahí o cambiar el destino (Hugo, 13-nov:
"quisiera que si ya me está dirigiendo en una ruta pueda seleccionar un punto, para pasar por ahí o cambiar de destino")."""
import asyncio, http.server, threading, functools, os, importlib.util
from playwright.async_api import async_playwright
SITE = os.environ.get('RUMBO_SITE', '.')
spec = importlib.util.spec_from_file_location('ui_land', os.path.join(os.path.dirname(__file__), 'ui_land.py'))
SETUP = open(spec.origin, encoding='utf8').read().split('SETUP = """')[1].split('"""')[0]   # la misma red de prueba: Recta (600 m), Rodeo (800 m) y Lateral
def ok(c, m):
    print(('  ✔ ' if c else '  ✘ ') + m); assert c, m
async def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8815), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page(viewport={'width': 412, 'height': 860}); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.add_init_script("navigator.geolocation.watchPosition=(ok)=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};window.confirm=()=>true;")
        await pg.goto('http://127.0.0.1:8815/index.html'); await pg.wait_for_function('!!window.__ok')
        await pg.evaluate(SETUP)
        await pg.evaluate("""async()=>{await putNet();startWatch=async()=>{};keepAwake=()=>{};navSay=t=>{(window.__dijo=window.__dijo||[]).push(t)};pinEle=async()=>({why:'x'});
          lastFix={lat:T.A[0],lon:T.A[1],t:Date.now(),acc:5};
          RT.from={lat:T.A[0],lon:T.A[1],label:'A'};RT.to={lat:T.B[0],lon:T.B[1],label:'B'};S.routeMode='car';S.pref='fast';
          const g=await ensureGraph();await calcRoutes(g);RT.sel='car';await startNav();}""")
        await pg.wait_for_timeout(300)
        d0 = await pg.evaluate("Math.round(NAV.N.route.dist)")
        ok(await pg.evaluate("NAV.on") and 590 <= d0 <= 610, 'guiando por la Recta (%d m)' % d0)
        # tocar el mapa sobre el Rodeo
        r = await pg.evaluate("""async()=>{const p=T.P(300,100);await onMapTap({latlng:{lat:p[0],lng:p[1]}});
          const v=id=>!$('#'+id).hidden;return {pin:!$('#pin').hidden,via:v('pinNavVia'),to:v('pinNavTo'),go:v('pinGo'),from:v('pinFrom'),tgt:v('pinTgt'),txt:$('#pinTxt').textContent};}""")
        print('   ', r)
        ok(r['pin'] and r['via'] and r['to'], 'guiando, tocar el mapa abre la tarjeta con "Pasar por acá" y "Cambiar el destino"')
        ok(not r['go'] and not r['from'] and not r['tgt'], 'y sin los botones que no van durante la guía')
        await pg.evaluate("$('#pinNavVia').click()"); await pg.wait_for_function("!NAV.busy&&$('#pin').hidden"); await pg.wait_for_timeout(200)
        r = await pg.evaluate("({d:Math.round(NAV.N.route.dist),via:!!NAV.via,dest:NAV.dest.label,on:NAV.on,dijo:(window.__dijo||[]).join(' | '),km:$('#nvKm').textContent})")
        print('   ', r)
        ok(r['on'] and r['via'] and 780 <= r['d'] <= 820 and r['dest'] == 'B', 'Pasar por acá: la guía sigue al mismo destino pero por el Rodeo (%d m)' % r['d'])
        ok('Pasando por' in r['dijo'], 'lo dice en voz alta y actualiza la tarjeta (%s)' % r['km'])
        # 🚗 la velocidad a la que vas, en la tarjeta (Hugo, 13-dic)
        sp = await pg.evaluate("""async()=>{const p=T.P(0,0);navOnFix({lat:p[0],lon:p[1],acc:5,t:Date.now(),speed:16.7});const a=$('#nvSp').textContent;
          NAV.spT=Date.now()-11000;navSpUpd();const b=$('#nvSp').textContent;navOnFix({lat:p[0],lon:p[1],acc:5,t:Date.now(),speed:16.7});
          const r=$('#nvSp').getBoundingClientRect(),c=$('#nav').getBoundingClientRect();return {a,b,ok:r.right<=c.right+1&&r.width>30};}""")
        print('   ', sp)
        ok(sp['a'] == '60km/h' and sp['b'] == '–' and sp['ok'], 'la tarjeta de Guiarme dice a qué velocidad vas (60 km/h) y una raya si el GPS no da nada hace rato')
        await pg.screenshot(path=os.path.join(os.environ.get('RUMBO_BUILD','.'),'nav_vel.png'),clip={'x':0,'y':0,'width':412,'height':260})
        # 🧭 brújula en la tarjeta de Guiarme (Hugo, 14-dic): andando, rumbo del GPS; parado, la brújula del teléfono
        c = await pg.evaluate("""async()=>{S.navCmp='norte';const a=T.A;lastFix={lat:a[0],lon:a[1],t:Date.now(),acc:5,speed:10,brg:90};navCmpUpd();
          const e=$('#nvCmp'),m=e.querySelector('circle[fill="#ff3b30"]'),g=e.querySelector('g[transform]');
          const r={txt:e.innerText,src:e.dataset.src,up:e.dataset.up,dx:+m.getAttribute('cx'),rot:g.getAttribute('transform')};
          lastFix=Object.assign({},lastFix,{speed:0});ORI.comp=200;ORI.compT=Date.now();navCmpUpd();r.txt2=e.innerText;r.src2=e.dataset.src;
          lastFix=Object.assign({},lastFix,{speed:10,brg:90});const min0=$('#nav').classList.contains('min');e.click();await new Promise(q=>setTimeout(q,50));
          r.up3=e.dataset.up;r.rot3=e.querySelector('g[transform]').getAttribute('transform');r.min=$('#nav').classList.contains('min')!==min0;r.set=S.navCmp;
          e.click();r.set2=S.navCmp;return r;}""")
        print('   brújula:', c)
        ok(c['src'] == 'gps' and '90° E' in c['txt'] and c['up'] == 'norte' and c['rot'] == 'rotate(90.0 50 50)', 'andando hacia el este: la brújula marca 90° E con el rumbo del GPS')
        ok(c['dx'] > 85, 'el punto rojo del destino queda al este (adelante)')
        ok(c['src2'] == 'brujula' and '200° S' in c['txt2'], 'parado usa la brújula del teléfono (200° S)')
        ok(c['set'] == 'rumbo' and c['up3'] == 'rumbo' and c['rot3'] == 'rotate(0.0 50 50)' and not c['min'], 'un toque: rumbo arriba (la flecha para arriba) sin achicar la tarjeta')
        ok(c['set2'] == 'norte', 'otro toque: norte arriba')
        await pg.screenshot(path=os.path.join(os.environ.get('RUMBO_BUILD','.'),'nav_cmp.png'),clip={'x':0,'y':0,'width':412,'height':260})
        # 📍 siguiendo la posición: el punto va al centro de lo libre (debajo de la tarjeta de Guiarme, arriba del dock) y sin cambiar el zoom
        c = await pg.evaluate("""async()=>{const F=freeArea(),m=$('#map').getBoundingClientRect(),n=$('#nav').getBoundingClientRect(),d=$('#dock').getBoundingClientRect();
          const llamadas=[];const c0=centerMe;centerMe=(ll,z)=>{llamadas.push(z===undefined?'sin zoom':z);};$('#fLoc').click();centerMe=c0;
          return {top:Math.round(F.top),bot:Math.round(F.bot),dy:F.dy,navB:Math.round(n.bottom),dockT:Math.round(d.top),mT:Math.round(m.top),mB:Math.round(m.bottom),llamadas};}""")
        print('   centro libre:', c)
        ok(abs(c['top'] - c['navB']) <= 1 and abs(c['bot'] - c['dockT']) <= 1, 'lo libre va de abajo de la tarjeta de Guiarme (%d) al dock (%d)' % (c['top'], c['bot']))
        ok(abs(c['dy'] - ((c['top'] + c['bot']) / 2 - (c['mT'] + c['mB']) / 2)) <= 1 and c['dy'] > 20, 'el punto va %d px más abajo que el centro del mapa, en el medio de lo libre' % c['dy'])
        ok(c['llamadas'] == ['sin zoom'], 'el botón de centrar no cambia el zoom')
        # te salís de la ruta: el recálculo sigue pasando por el punto; al pasar por él, se olvida
        r = await pg.evaluate("""async()=>{NAV.lastRecalc=0;const p=T.P(0,40);await navRecalc({lat:p[0],lon:p[1]});const d1=Math.round(NAV.N.route.dist),v1=!!NAV.via;
          const q=T.P(300,100);navOnFix({lat:q[0],lon:q[1],acc:5,t:Date.now(),speed:5});return {d1,v1,v2:!!NAV.via};}""")
        ok(r['v1'] and r['d1'] > 700 and not r['v2'], 'un recálculo sigue pasando por el punto (%d m) y al pasar por ahí se olvida' % r['d1'])
        # cambiar el destino a la punta de la Lateral
        await pg.evaluate("""async()=>{lastFix={lat:T.A[0],lon:T.A[1],t:Date.now(),acc:5};await onMapTap({latlng:{lat:T.L[0],lng:T.L[1]}});}""")
        await pg.evaluate("$('#pinNavTo').click()"); await pg.wait_for_function("!NAV.busy&&$('#pin').hidden"); await pg.wait_for_timeout(200)
        r = await pg.evaluate("({d:Math.round(NAV.N.route.dist),dest:[NAV.dest.lat,NAV.dest.lon],L:T.L,to:[RT.to.lat,RT.to.lon],via:!!NAV.via,on:NAV.on,dijo:(window.__dijo||[]).join(' | ')})")
        print('   ', r)
        ok(r['on'] and r['dest'] == r['L'] and r['to'] == r['L'] and 390 <= r['d'] <= 410 and not r['via'], 'Cambiar el destino: la guía ahora va al punto tocado (%d m)' % r['d'])
        ok('Nuevo destino' in r['dijo'], 'y avisa "Nuevo destino"')
        # un punto sin camino: queda la ruta de antes
        r = await pg.evaluate("""async()=>{const f0=findRoute;findRoute=()=>({err:'nopath'});const ok=await navCambiar({dest:{lat:T.la+0.2,lon:T.lo0+0.2,label:'lejos'}});findRoute=f0;return {ok,dest:[NAV.dest.lat,NAV.dest.lon],L:T.L,on:NAV.on,d:Math.round(NAV.N.route.dist)};}""")
        ok(not r['ok'] and r['dest'] == r['L'] and r['on'] and 390 <= r['d'] <= 410, 'si no hay camino al punto nuevo, sigue con la ruta de antes')
        await pg.evaluate("endNav()")
        r = await pg.evaluate("""async()=>{const p=T.P(300,100);await onMapTap({latlng:{lat:p[0],lng:p[1]}});const v=id=>!$('#'+id).hidden;return {go:v('pinGo'),nv:v('pinNavVia'),nt:v('pinNavTo')};}""")
        ok(r['go'] and not r['nv'] and not r['nt'], 'sin guía, la tarjeta del punto vuelve a ser la de siempre')
        # grabando (sin guiar) con la ruta calculada en pantalla: tocar el mapa deja elegir "Pasar por" (Hugo, 10-dic)
        r = await pg.evaluate("""async()=>{hidePin();lastFix={lat:T.A[0],lon:T.A[1],t:Date.now(),acc:5};
          RT.from={lat:T.A[0],lon:T.A[1],label:'A'};RT.to={lat:T.B[0],lon:T.B[1],label:'B'};const g=await ensureGraph();await calcRoutes(g);RT.sel='car';
          const s0=REC.state;REC.state='rec';const p=T.P(300,100);await onMapTap({latlng:{lat:p[0],lng:p[1]}});
          const v=id=>!$('#'+id).hidden,a={pin:v('pin'),via:v('pinVia'),nv:v('pinNavVia')};hidePin();
          const r0=RT.res;RT.res=null;await onMapTap({latlng:{lat:p[0],lng:p[1]}});const b=v('pin');RT.res=r0;REC.state=s0;hidePin();return {a,b};}""")
        print('   ', r)
        ok(r['a']['pin'] and r['a']['via'] and not r['a']['nv'], 'grabando con la ruta en pantalla: tocar el mapa abre el punto con "↦ Pasar por"')
        ok(not r['b'], 'grabando sin ruta, un toque en el mapa no abre nada (como antes)')
        ok(not errs, 'sin errores JS: %s' % errs[:2])
        await b.close()
    srv.shutdown()
asyncio.run(main())
