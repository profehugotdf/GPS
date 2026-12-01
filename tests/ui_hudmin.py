"""Panel de grabación achicado (Hugo, 1-dic: "más vista del mapa reduciendo el tamaño del panel blanco").
Tocar el tiempo o la distancia lo achica o lo agranda (se recuerda); si nunca se eligió, va achicado mientras Guiarme está andando."""
import asyncio, http.server, threading, functools, os
from playwright.async_api import async_playwright
SITE = os.environ.get('RUMBO_SITE', '.')
def ok(c, m):
    print(('  ✔ ' if c else '  ✘ ') + m); assert c, m
async def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8816), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page(viewport={'width': 412, 'height': 860}); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.add_init_script("navigator.geolocation.watchPosition=(ok)=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};")
        await pg.goto('http://127.0.0.1:8816/index.html'); await pg.wait_for_function('!!window.__ok')
        r = await pg.evaluate("""()=>{const H=()=>Math.round($('#hud').getBoundingClientRect().height),M=()=>$('#hud').classList.contains('min');
          $('#hud').classList.add('on');const c=$('#hCirc');c.hidden=false;c.innerHTML='<span>Circuito</span><span>Tramo</span><b>12:01.9</b><span>🏆 11:20.0</span><span>Circuito · largada</span>';
          delete S.hudMin;NAV.on=false;hudMinApply();const a={m:M(),h:H()};
          NAV.on=true;hudMinApply();const g={m:M(),h:H()};
          $('#hT').parentNode.click();const t1={m:M(),s:S.hudMin};
          NAV.on=false;hudMinApply();const t2=M();
          $('#hD').parentNode.click();const t3={m:M(),s:S.hudMin};
          NAV.on=false;delete S.hudMin;hudMinApply();return {a,g,t1,t2,t3};}""")
        print('   ', r)
        ok(not r['a']['m'] and r['g']['m'], 'sin elegir nada: grande al grabar, achicado mientras guía')
        ok(r['g']['h'] < r['a']['h'] * 0.65, 'achicado ocupa mucho menos (%d px contra %d)' % (r['g']['h'], r['a']['h']))
        ok(not r['t1']['m'] and r['t1']['s'] is False and not r['t2'], 'tocar el tiempo lo agranda y queda elegido aunque termine la guía')
        ok(r['t3']['m'] and r['t3']['s'] is True, 'tocar la distancia lo vuelve a achicar')
        ok(not errs, 'sin errores JS: %s' % errs[:2])
        await b.close()
    srv.shutdown()
asyncio.run(main())
