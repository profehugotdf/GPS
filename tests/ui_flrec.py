"""Modo vuelo: la llegada (o cualquier parte programada) arranca aunque ya hubiera una grabación andando (Hugo, 13-dic: "puse ayer a grabar
el aterrizaje y no empezó a grabar los últimos 200 km"; tenía una grabación a mano en otra disciplina, que no sumaba puntos).
Lo de antes se guarda como está y empieza la del vuelo como ✈️ Avión."""
import asyncio,http.server,threading,functools,os
from playwright.async_api import async_playwright
SITE=os.environ.get('RUMBO_SITE','.')
def ok(c,m):
    print(('  ✔ ' if c else '  ✘ ')+m);assert c,m
async def main():
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',8817),functools.partial(http.server.SimpleHTTPRequestHandler,directory=SITE));threading.Thread(target=srv.serve_forever,daemon=True).start()
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch();pg=await b.new_page(viewport={'width':412,'height':860});pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script("navigator.geolocation.watchPosition=(ok)=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};window.confirm=()=>true;")
        await pg.goto('http://127.0.0.1:8817/index.html');await pg.wait_for_function('!!window.__ok')
        await pg.evaluate("showMoreMenu()");await pg.wait_for_timeout(300)
        await pg.evaluate("S.flDest='SAWH';S.flApprKm=200");await pg.evaluate("document.querySelector('[data-act=fly]').click()");await pg.wait_for_timeout(600)
        # una grabación a mano en 🚶 (como la de Hugo), con unos puntos en el aeropuerto de salida
        await pg.evaluate("""async()=>{S.act='walk';await startRec();let t=Date.now()-60000;
          for(let i=0;i<8;i++){window.__ok({coords:{latitude:-34.82+i*0.0003,longitude:-58.53,accuracy:5,altitude:20,speed:1.2,heading:0},timestamp:t});t+=5000;}}""")
        await pg.wait_for_timeout(300)
        r0=await pg.evaluate("({st:REC.state,n:REC.pts.length,act:REC.act})");print('   antes:',r0)
        ok(r0['st']=='rec' and r0['n']>1 and r0['act']=='walk','hay una grabación a mano andando, en otra disciplina')
        await pg.evaluate("FL.auto='down';flDraw()")
        # volando hacia Ushuaia: lejos todavía (300 km) → no pasa nada; a 190 km → arranca la llegada
        await pg.evaluate("""()=>{let t=Date.now()-3000;for(const la of [-52.15,-52.16]){window.__ok({coords:{latitude:la,longitude:-68.3,accuracy:8,altitude:5000,speed:200,heading:180},timestamp:t});t+=1000;}flDraw();}""")
        await pg.wait_for_timeout(300)
        ok(await pg.evaluate("!FL.autoOn&&REC.act==='walk'"),'a 300 km todavía no hace nada')
        await pg.evaluate("""()=>{let t=Date.now()-1500;for(const la of [-53.13,-53.14]){window.__ok({coords:{latitude:la,longitude:-68.3,accuracy:8,altitude:4000,speed:200,heading:180},timestamp:t});t+=1000;}flDraw();}""")
        await pg.wait_for_function("FL.autoOn&&REC.state==='rec'&&REC.act==='plane'",timeout=10000)
        r=await pg.evaluate("""async()=>{const ts=(await DB.all('kv','track:'));return {tr:ts.map(t=>[t.name,t.act,t.pts.length]),act:REC.act,auto:FL.auto}}""")
        print('   después:',r)
        ok(any(n.startswith('Grabación antes del vuelo') and a=='walk' and k>1 for n,a,k in r['tr']),'lo que se grababa antes quedó guardado como estaba')
        ok(r['act']=='plane' and r['auto']=='down','y empezó la grabación de la llegada como ✈️ Avión')
        await pg.evaluate("FL.auto=null;FL.autoOn=0;endRec();flStop()")
        ok(not errs,'sin errores JS: %s'%errs[:2])
        await b.close()
    srv.shutdown()
asyncio.run(main())
