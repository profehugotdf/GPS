"""🌫️ Niebla de exploración (Hugo, 22-dic, issue #6): el mapa se descubre por donde pasás; en auto no cuenta;
se guarda y se vuelve a cargar; se puede descubrir con los recorridos guardados; la tesela queda tapada salvo lo recorrido."""
import asyncio, http.server, threading, functools, os
from playwright.async_api import async_playwright
SITE = os.environ.get('RUMBO_SITE', '.')
def ok(c, m):
    print(('  ✔ ' if c else '  ✘ ') + m); assert c, m
async def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8820), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page(viewport={'width': 412, 'height': 860}); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.add_init_script("navigator.geolocation.watchPosition=(ok)=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};window.confirm=()=>true;")
        await pg.goto('http://127.0.0.1:8820/index.html'); await pg.wait_for_function('!!window.__ok')
        # caminata de 500 m hacia el este en Ushuaia, un punto cada 5 s a 1,4 m/s
        r = await pg.evaluate("""async()=>{await fogPrender(true);const la=-54.8,lo0=-68.3,k=111320*Math.cos(la*Math.PI/180);let t=Date.now();
          for(let m=0;m<=500;m+=7){fogFix({lat:la,lon:lo0+m/k,acc:5,speed:1.4,t:t+=5000});}
          const a=fogArea(),n=FOG.n;
          const lejos=fogHas(...fogXY(la+0.01,lo0)),medio=fogHas(...fogXY(la,lo0+250/k)),borde=fogHas(...fogXY(la+20/111320,lo0+250/k)),fuera=fogHas(...fogXY(la+45/111320,lo0+250/k));
          return {a,n,lejos,medio,borde,fuera,chip:$('#fogChip').textContent,hoy:FOG.hoy};}""")
        print('   caminata:', r)
        ok(r['medio'] and r['borde'] and not r['fuera'] and not r['lejos'], 'descubre el camino y 30 m a los costados, no más')
        ok(28000 < r['a'] < 36000, 'unos 500 m × 60 m de ancho = %.0f m²' % r['a'])
        ok('🌫️' in r['chip'] and 'hoy' in r['chip'], 'el chip muestra lo descubierto (%s)' % r['chip'])
        # en auto (más de 43 km/h) no cuenta
        r2 = await pg.evaluate("""()=>{const n0=FOG.n;for(let i=0;i<20;i++)fogFix({lat:-54.81,lon:-68.3+i*0.001,acc:5,speed:20,t:Date.now()+i*1000});return FOG.n-n0;}""")
        ok(r2 == 0, 'en auto no descubre nada')
        # la tesela del mapa: tapada lejos, destapada sobre el camino
        px = await pg.evaluate("""()=>{const z=17,la=-54.8,lo=-68.3+250/(111320*Math.cos(la*Math.PI/180)),n=2**z,s=Math.sin(la*Math.PI/180);
          const X=(lo+180)/360*n,Y=(.5-Math.log((1+s)/(1-s))/(4*Math.PI))*n,c={x:Math.floor(X),y:Math.floor(Y),z};
          const cv=document.createElement('canvas');cv.width=cv.height=256;fogDrawTile(cv,c);const g=cv.getContext('2d');
          const px=Math.floor((X-c.x)*256),py=Math.floor((Y-c.y)*256),a=(x,y)=>g.getImageData(Math.max(0,Math.min(255,x)),Math.max(0,Math.min(255,y)),1,1).data[3];
          return {camino:a(px,py),lejos:a(px,(py+120)%256)};}""")
        print('   tesela:', px)
        ok(px['camino'] < 20 and px['lejos'] > 180, 'la tesela queda tapada salvo por donde pasaste')
        # se guarda y se vuelve a cargar
        r3 = await pg.evaluate("""async()=>{await fogGuardar();const n=FOG.tiles.size,a=fogArea();FOG.tiles.clear();FOG.cells.clear();FOG.loaded=false;await fogCargar();return {n,m:FOG.tiles.size,a,b:fogArea()};}""")
        ok(r3['n'] == r3['m'] and abs(r3['a'] - r3['b']) < 1, 'se guarda y se vuelve a cargar igual (%d bloques)' % r3['m'])
        # descubrir con recorridos guardados: el de a pie sí, el de auto no (salvo que se pida)
        r4 = await pg.evaluate("""async()=>{await fogBorrar();const la=-54.82,P=(i,dx)=>[la,-68.3+dx*i,Date.now()+i*1000];
          await DB.put('kv','track:pie',{id:'pie',act:'foot',pts:Array.from({length:30},(_,i)=>P(i,0.0002))});
          await DB.put('kv','track:auto',{id:'auto',act:'car',pts:Array.from({length:30},(_,i)=>[la-0.01,-68.3+0.0002*i,0])});
          const r=await fogDeTracks(false);const pie=fogHas(...fogXY(la,-68.3+0.002)),auto=fogHas(...fogXY(la-0.01,-68.3+0.002));
          const r2=await fogDeTracks(true);const auto2=fogHas(...fogXY(la-0.01,-68.3+0.002));return {nt:r.nt,pie,auto,nt2:r2.nt,auto2};}""")
        print('   recorridos:', r4)
        ok(r4['pie'] and not r4['auto'] and r4['nt'] == 1, 'descubre con el recorrido a pie y no con el de auto')
        ok(r4['auto2'] and r4['nt2'] == 2, 'con el tilde de auto, también el de auto')
        # la pantalla
        await pg.evaluate("showMoreMenu()"); await pg.click('[data-act=fog]'); await pg.wait_for_timeout(300)
        t = await pg.evaluate("document.body.innerText")
        ok('Niebla de exploración' in t and 'Descubrir con mis recorridos guardados' in t, 'Más → 🌫️ Explorar abre la pantalla')
        await pg.screenshot(path=os.path.join(os.environ.get('RUMBO_BUILD', '.'), 'fog.png'))
        print('ERRORES JS:', errs or 'ninguno'); ok(not errs, 'sin errores de JS')
        await b.close()
    srv.shutdown()
asyncio.run(main())
