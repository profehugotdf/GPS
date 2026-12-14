"""Ruta larga con una ciudad pesada en una punta (Hugo, 14-dic: de la Ciudad de México a Celaya "dice ruta calculada pero
no muestra la ruta"): la zona de la ciudad se comía la memoria, la del medio quedaba afuera y no había camino.
Ahora entran todas con las rutas principales y se completan las de las puntas mientras alcance; si no hay camino, se avisa."""
import asyncio, http.server, threading, functools, os
from playwright.async_api import async_playwright
SITE = os.environ.get('RUMBO_SITE', '.')
def ok(c, m):
    print(('  ✔ ' if c else '  ✘ ') + m); assert c, m
SETUP = """async()=>{
  const la=20,kx=111320*Math.cos(la*Math.PI/180),P=km=>[la,+(-99+(-km*1000)/kx).toFixed(6)];   // la autopista va hacia el oeste
  /* autopista de 0 a 200 km, un punto cada 2 km, con ids de nodo seguidos (las zonas se tocan en los km 20 y 180) */
  const mw=(k0,k1)=>{const n=[],p=[];for(let k=k0;k<=k1;k+=2){n.push(1000+k);p.push(...P(k));}return {id:'m'+k0,t:{highway:'motorway',name:'Autopista'},n,p};};
  /* la "ciudad": muchas calles chicas (pesa mucho) */
  const barrio=(k0,k1,id0,cnt)=>{const w=[];for(let i=0;i<cnt;i++){const n=[],p=[];const y=la+(i+1)*0.0005;for(let j=0;j<40;j++){n.push(id0+i*100+j);p.push(+y.toFixed(6),+(-99-(k0+(k1-k0)*j/39)*1000/kx).toFixed(6));}w.push({id:'r'+id0+i,t:{highway:'residential',name:'Calle '+i},n,p});}return w;};
  const bb=(k0,k1)=>({s:la-.05,n:la+.05,e:-99-(k0*1000)/kx,w:-99-(k1*1000)/kx});
  const nets=[{id:'cdad',bb:bb(0,20),ways:[mw(0,20),...barrio(0,20,100000,60)]},{id:'medio',bb:bb(20,180),ways:[mw(20,180)]},{id:'otra',bb:bb(180,200),ways:[mw(180,200),...barrio(180,200,900000,10)]}];
  for(const n of nets){n.date=Date.now();n.hz=[];await DB.put('kv','net:'+n.id,n);}
  netsChanged();
  const pts=n=>n.ways.reduce((s,w)=>s+w.p.length/2,0);
  window.T={P,pts:nets.map(pts)};
  netBudget=()=>T.pts[0]+T.pts[2]+20;     // alcanza para la ciudad y la otra punta completas, pero no para el medio también
}"""
async def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8819), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page(viewport={'width': 412, 'height': 860}); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.add_init_script("navigator.geolocation.watchPosition=(ok)=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};window.confirm=()=>true;")
        await pg.goto('http://127.0.0.1:8819/index.html'); await pg.wait_for_function('!!window.__ok')
        await pg.evaluate(SETUP)
        print('   puntos por zona (ciudad, medio, otra):', await pg.evaluate("T.pts"))
        r = await pg.evaluate("""async()=>{const a=T.P(1),z=T.P(199),from={lat:a[0],lon:a[1]},to={lat:z[0],lon:z[1]};
          const g=await ensureGraph({center:a,route:{from,to}}),r=findRoute(g,'car',from,to,'fast');
          return {err:r.err||null,km:r.dist?Math.round(r.dist/1000):0,info:g.longInfo};}""")
        print('   ', r)
        ok(not r['err'] and 195 <= r['km'] <= 200, 'saliendo desde la ciudad pesada la ruta llega a la otra punta (%s km)' % r['km'])
        ok(r['info']['full'] >= 1, 'la ciudad de la salida va completa (%s)' % r['info'])
        # sin ningún camino: se avisa (antes decía "Ruta calculada" y no mostraba nada)
        t = await pg.evaluate("""async()=>{await DB.del('kv','net:medio');netsChanged();const a=T.P(1),z=T.P(199);
          const msgs=[];const t0=toast;toast=(m)=>{msgs.push(m);};
          lastFix={lat:a[0],lon:a[1],t:Date.now(),acc:5};RT.from=null;RT.to={lat:z[0],lon:z[1],label:'B'};
          await calcRoutes(await ensureGraph());toast=t0;return msgs.join(' | ');}""")
        print('   avisos:', t)
        ok('No encontré un camino' in t and 'Ruta calculada' not in t, 'sin camino dice por qué en vez de "Ruta calculada"')
        print('ERRORES JS:', errs or 'ninguno'); ok(not errs, 'sin errores de JS')
        await b.close()
    srv.shutdown()
asyncio.run(main())
