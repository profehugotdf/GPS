"""🌗 Día y noche en el globo (Hugo, 15-dic: "Quisiera ver la línea de luz y sombra en la vista de globo terráqueo"):
el punto subsolar sale bien para fechas conocidas, el lado de noche se ve oscuro y el de día no, y la línea se dibuja."""
import asyncio, os
from playwright.async_api import async_playwright
BUILD = os.environ.get('RUMBO_BUILD', '.')
def ok(c, m):
    print(('  ✔ ' if c else '  ✘ ') + m); assert c, m
async def main():
    errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'])
        pg = await b.new_page(viewport={'width': 390, 'height': 800}); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + BUILD + '/harness_globe.html'); ev = pg.evaluate
        # fechas conocidas: solsticios (declinación ±23,44°) y la ecuación del tiempo de noviembre (sol ~16 min adelantado → −4° a las 12 UT)
        r = await ev("""['2026-06-21T12:00:00Z','2026-12-21T12:00:00Z','2026-11-03T12:00:00Z'].map(t=>{const p=subsolar(Date.parse(t));return [+p.lat.toFixed(2),+p.lon.toFixed(2)];})""")
        print('   subsolar:', r)
        ok(abs(r[0][0] - 23.44) < .05 and abs(r[1][0] + 23.44) < .05, 'solsticios: el sol sobre los trópicos')
        ok(abs(r[2][1] + 4.1) < .3 and abs(r[2][0] + 15.2) < .3, '3-nov a las 12 UT: sol a 15,2° S y 4,1° O (ecuación del tiempo)')
        # globo: el sol fijo arriba de lon 0 (12 UT del equinoccio); se mira el lado de día y el de noche con la misma textura
        await ev("map._z=5;GB.sol=true;openGlobe()"); await pg.wait_for_function("GB.tex===true", timeout=30000)
        async def brillo(lon):
            return await ev("""(lon)=>{GB.solC={t:Date.now()+1e9,lat:0,lon:0,v:gbC(0,0)};gbSetView(0,lon*rad,0);GB.D=3.2;GB.hint=false;GB.dirty=false;gbDraw();
              const gl=GB.gl,cv=document.getElementById('gbGL'),w=cv.width,h=cv.height,px=new Uint8Array(4*41*41);gl.readPixels((w>>1)-20,(h>>1)-20,41,41,gl.RGBA,gl.UNSIGNED_BYTE,px);
              let s=0;for(let i=0;i<px.length;i+=4)s+=px[i]+px[i+1]+px[i+2];return s/(41*41*3);}""", lon)
        dia = await brillo(0); noche = await brillo(180)
        await ev("GB.sol=false"); noche0 = await brillo(180); await ev("GB.sol=true")
        print('   brillo al centro: de día %.0f · de noche %.0f · ese mismo lado sin día y noche %.0f' % (dia, noche, noche0))
        ok(noche < noche0 * .45, 'el lado de noche se ve oscuro')
        ok(dia > noche * 2, 'el lado de día se ve claro')
        # la línea: mirando el borde día/noche (lon 90) se dibuja en la capa
        n = await ev("""()=>{gbSetView(0,90*rad,0);GB.dirty=false;gbDraw();const c=document.getElementById('gbOv'),x=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
          let n=0;for(let i=0;i<x.length;i+=4)if(x[i]>230&&x[i+1]>180&&x[i+1]<225&&x[i+2]<130&&x[i+3]>150)n++;return n;}""")
        ok(n > 300, 'la línea dorada de luz y sombra se dibuja (%d px)' % n)
        t = await ev("(()=>{lastFix=null;GB.solC={t:Date.now()+1e9,lat:0,lon:0,v:gbC(0,0)};gbSelect({lat:0,lon:10});const a=document.getElementById('gbp').innerText;gbSelect({lat:0,lon:170});return [a,document.getElementById('gbp').innerText];})()")
        print('   tocar:', t)
        ok('de día' in t[0] and 'de noche' in t[1], 'al tocar un punto dice si es de día o de noche')
        await pg.screenshot(path=os.path.join(BUILD, 'globo_sol.png'))
        print('ERRORES JS:', errs or 'ninguno'); ok(not errs, 'sin errores de JS')
        await b.close()
asyncio.run(main())
