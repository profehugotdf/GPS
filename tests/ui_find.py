"""Buscar sin internet: si las calles encontradas solo TIENEN la palabra en el nombre (Hugo, 14-dic: buscó "Querétaro" y le dio
la "Autopista México-Querétaro", así que el destino quedó en el borde de lo bajado), arriba se ofrece buscar la ciudad por internet."""
import asyncio, http.server, threading, functools, os, importlib.util
from playwright.async_api import async_playwright
SITE = os.environ.get('RUMBO_SITE', '.')
spec = importlib.util.spec_from_file_location('ui_land', os.path.join(os.path.dirname(__file__), 'ui_land.py'))
SETUP = open(spec.origin, encoding='utf8').read().split('SETUP = """')[1].split('"""')[0]
def ok(c, m):
    print(('  ✔ ' if c else '  ✘ ') + m); assert c, m
async def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8817), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page(viewport={'width': 412, 'height': 860}); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.add_init_script("navigator.geolocation.watchPosition=(ok)=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};window.confirm=()=>true;")
        await pg.goto('http://127.0.0.1:8817/index.html'); await pg.wait_for_function('!!window.__ok')
        await pg.evaluate(SETUP)
        await pg.evaluate("async()=>{await putNet();lastFix={lat:T.A[0],lon:T.A[1],t:Date.now(),acc:5};await ensureGraph();await showFind();}")
        async def buscar(q):
            await pg.evaluate("q=>{const i=$('#fq');i.value=q;i.dispatchEvent(new Event('input'));}", q); await pg.wait_for_timeout(500)
            return await pg.evaluate("({txt:$('#fres').innerText.replace(/\\n/g,' | '),web:!!$('#fres [data-act=web]'),calles:document.querySelectorAll('#fres [data-act=fr]').length})")
        r = await buscar('Rode'); print('   "Rode":', r)
        ok(r['calles'] >= 1 and r['web'] and 'Buscar por internet' in r['txt'], 'la calle solo contiene la palabra: arriba ofrece buscar la ciudad o el lugar')
        r = await buscar('Rodeo'); print('   "Rodeo":', r)
        ok(r['calles'] >= 1 and not r['web'], 'si la calle se llama exactamente así, no hace falta el aviso')
        print('ERRORES JS:', errs or 'ninguno'); ok(not errs, 'sin errores de JS')
        await b.close()
    srv.shutdown()
asyncio.run(main())
