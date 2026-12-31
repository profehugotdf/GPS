# 📍 Estoy acá, ❓ ¿Dónde estás?, posición aproximada bajo techo y 🚗 auto (Hugo, 31-dic-2026: encontrarse en un shopping).
import asyncio,json,os
from playwright.async_api import async_playwright
SITE=os.environ.get('RUMBO_SITE','.')
import http.server,threading,functools
def ok(c,m):
    print(('  ✔ ' if c else '  ✘ ')+m);assert c,m
STORE=[];CAE={'v':False}
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
async def main():
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=SITE));threading.Thread(target=srv.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{srv.server_address[1]}/index.html';errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch()
        async def handler(route):
            q=route.request;u=q.url.split('workers.dev/')[1];topic=u.split('/')[0].split('?')[0]
            if CAE['v']:await route.abort();return
            H={'Access-Control-Allow-Origin':'*'}
            if q.method=='POST':
                STORE.append({'id':str(len(STORE)+1),'topic':topic,'message':q.post_data});await route.fulfill(status=200,body='{}',headers=H);return
            s=u.split('since=')[1] if 'since=' in u else 'all';n=0 if s=='all' else int(s)
            await route.fulfill(status=200,headers=H,body='\n'.join(json.dumps({'id':x['id'],'event':'message','message':x['message']}) for x in STORE if x['topic']==topic and int(x['id'])>n))
        async def nuevo():
            c=await b.new_context(viewport={'width':412,'height':860},service_workers='block');await c.route('https://rumbo-grupo.hugo-corbalan.workers.dev/**',handler)
            await c.route(lambda u:'127.0.0.1' not in u and 'workers.dev' not in u,lambda r:r.abort())
            p=await c.new_page();p.on('pageerror',lambda e:errs.append(str(e)))
            await p.add_init_script("""(()=>{const D=Date.now.bind(Date);window.__off=0;Date.now=()=>D()+window.__off;navigator.geolocation.watchPosition=ok=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};navigator.getBattery=undefined;})()""")
            await p.goto(url);await p.wait_for_function('typeof grpJoin==="function"&&!!window.__ok')
            await p.evaluate("""()=>{const t=window.toast;window.__t=[];const o=new MutationObserver(()=>{});const f=toast;window.__pt=f;toast=(m,ms)=>{__t.push(m);return f(m,ms)};
              clearInterval(GRP.poll);window.mv=(la,lo,s)=>{for(let i=0;i<=s;i+=5){__off+=5000;const f={lat:la,lon:lo,acc:6,t:Date.now(),speed:null};lastFix=f;shTick(f);gdOnFix(f);}};
              window.hay=x=>__t.some(m=>m.includes(x));}""")
            return p
        A=await nuevo();B=await nuevo()
        k=await A.evaluate("(async()=>{const r=b64u.enc(crypto.getRandomValues(new Uint8Array(16)));await grpJoin('rumbo-gAV12',r);await grpShareMe('Elisa','meet');clearInterval(GRP.poll);return r})()")
        await B.evaluate("async k=>{await grpJoin('rumbo-gAV12',k);await grpShareMe('Hugo','meet');clearInterval(GRP.poll);mv(-54.83,-68.33,10)}",k)
        async def ida():
            for p in (A,B):
                await p.wait_for_function("!SH.sending&&!GD.busy&&!AV.busy",timeout=8000)
            m=max([await p.evaluate('__off') for p in (A,B)])   # la misma hora en los dos teléfonos
            for p in (A,B):await p.evaluate('m=>{__off=m}',m)
            for p in (A,B):await p.evaluate("grpPoll(false)")
            await asyncio.sleep(.25)
        async def reloj(ms):
            for p in (A,B):await p.evaluate("ms=>{__off+=ms}",ms)
        panel=lambda p:p.evaluate("(grpPanel(),$('#grp').innerText.replace(/\\n/g,' | '))")
        d=os.environ.get('RUMBO_SHOT')
        gps="""window.gps=(la,lo,acc,s)=>{for(let i=0;i<=s;i+=5){__off+=5000;const f={lat:la,lon:lo,acc,t:Date.now(),speed:null};lastFix=f;lastFixWall=Date.now();shTick(f);gdOnFix(f);}}"""
        for p in (A,B):await p.evaluate(gps)
        E="[...GRP.people.values()].find(p=>p.meta&&p.meta.name==='Elisa')"
        print('posición aproximada')
        await A.evaluate("gps(-54.8300,-68.3300,8,30)");await ida();n=await B.evaluate(E+".pts.length")
        await A.evaluate("gps(-54.8303,-68.3305,90,30)");await ida();ok(await B.evaluate("!"+E+".ap"),'los primeros 45 s sin buena señal no manda nada')
        await A.evaluate("gps(-54.8303,-68.3305,90,60)");await ida()
        t=await panel(B);print('   ',t[:260]);ok('por acá, ±90 m' in t,'bajo techo: "por acá, ±90 m"')
        ok(await B.evaluate(E+".pts.length")==n,'el punto malo no entra en el recorrido')
        m=len(STORE);await A.evaluate("gps(-54.8303,-68.3305,92,240)");await ida();ok(len(STORE)-m<=2,f'quieta casi no gasta ({len(STORE)-m} envíos en 4 min)')
        m=len(STORE);await A.evaluate("gps(-54.8303,-68.3305,900,400)");await asyncio.sleep(.2);ok(len(STORE)==m,'con 900 m de error no manda')
        print('¿dónde estás? y estoy acá')
        await A.evaluate("gps(-54.8303,-68.3305,90,5)");await ida();await B.evaluate("grpPanel()");await B.click('#grp [data-g=dnd]');await ida()
        ok(await A.evaluate("hay('Hugo pregunta dónde estás')"),'a Elisa le llega la pregunta')
        t=await panel(A);ok('📍 Contestar' in t,'con botón para contestar');ok('le preguntaste' in await panel(B),'a Hugo le queda "le preguntaste"')
        if d:await A.screenshot(path=d+'/aca1.png')
        await A.evaluate("GRP.min=true");ok('Contestar' in await panel(A),'se ve aunque el panel esté achicado');await A.evaluate("GRP.min=false;grpPanel()")
        await A.click('#grp .gal [data-g=aca]');await A.click('[data-act=piso][data-k="2"]');await A.fill('#acat','<b>Librería</b>');await A.click('[data-act=piso][data-k="3"]')
        ok(await A.input_value('#acat')=='<b>Librería</b>','cambiar de piso no borra lo escrito')
        if d:await asyncio.sleep(.4);await A.screenshot(path=d+'/aca2.png')
        await A.click('[data-act=go]');await ida()
        t=await panel(B);print('   ',t[:330]);ok(await B.evaluate("hay('Elisa está en 3.er piso · <b>Librería</b>')") and '3.er piso · <b>Librería</b>' in t,'Hugo ve el piso y el local, como texto')
        ok('le preguntaste' not in t and 'Contestar' not in await panel(A),'la pregunta se da por contestada');ok('Avisaste' in await panel(A),'Elisa ve lo que avisó')
        ok(await B.evaluate("!"+E+".ck"),'no usa los avisos de ayuda')
        if d:await B.evaluate("closeSheet()");await asyncio.sleep(.6);await B.screenshot(path=d+'/aca3.png')
        await A.evaluate("gps(-54.8340,-68.3300,8,40)");await ida();ok('Librería' not in await panel(B),'si se va lejos, deja de valer')
        CAE['v']=True;await A.evaluate("acaSend({piso:0,txt:'Café'})");await asyncio.sleep(.3);t=await panel(A);ok('todavía no salió' in t,'sin señal: lo dice')
        CAE['v']=False;await A.evaluate("gdFlushPend()");await ida();ok('Planta baja · Café' in await panel(B),'y sale al volver')
        await A.evaluate("grpPanel()");await A.click('#grp [data-g=acaoff]');await ida();ok('Café' not in await panel(B),'"Me moví" lo borra')
        print('sin GPS en ningún momento')
        C=await nuevo();await C.evaluate("o=>{__off=o}",await B.evaluate("__off"));await C.evaluate("async k=>{await grpJoin('rumbo-gAV12',k);await grpShareMe('Ana','meet');clearInterval(GRP.poll);await acaSend({piso:-1,txt:'Cochera'})}",k)
        await ida();t=await panel(B);ok('Ana' in t and '1.º subsuelo · Cochera' in t,'igual se ve dónde avisó');ok(not await C.evaluate("hay('Elisa está en')"),'quien entra después no recibe avisos viejos con sonido')
        await B.evaluate("grpPanel()");await B.click('#grp [data-g=dnd]');await asyncio.sleep(.2);ok('Ana' in await B.inner_text('#sheet') and 'Elisa' in await B.inner_text('#sheet'),'con varios, pregunta a quién');await B.evaluate("closeSheet()")
        print('auto')
        await B.evaluate("gps(-54.8310,-68.3310,10,10);gps(-54.8311,-68.3312,120,20);showAuto()");t=await B.inner_text('#sheet');ok('última posición buena' in t or '±10 m' in t,'en la cochera usa la última posición buena')
        await B.click('[data-act=piso][data-k="-2"]');await B.fill('#autot','B14')
        if d:await asyncio.sleep(.4);await B.screenshot(path=d+'/aca4.png')
        await B.click('[data-act=go]');await ida()
        ok(await B.evaluate("S.auto.pos[0]===-54.831&&S.auto.piso===-2"),'queda guardado con piso y sector');ok('Auto de Hugo: 2.º subsuelo · B14' in await panel(A),'Elisa lo ve')
        await B.evaluate("gps(-54.8330,-68.3300,8,10);showAuto()")
        if d:await asyncio.sleep(.4);await B.screenshot(path=d+'/aca5.png')
        await B.click('[data-act=ir]');ok(await B.evaluate("TGT.on&&TGT.lat===-54.831"),'"Llevame" pone la flecha al auto')
        await B.evaluate("showAuto()");await B.click('[data-act=del]');await B.click('[data-act=del]');await ida();ok(await B.evaluate("!S.auto") and 'Auto de' not in await panel(A),'"Ya lo busqué" lo borra en los dos')
        await B.evaluate("grpLeave();showAuto()");await B.fill('#autot','Calle');await B.click('[data-act=go]');ok(await B.evaluate("S.auto.txt==='Calle'&&!S.auto.topic"),'sin grupo también anda, y queda solo en el teléfono')
        print('ERRORES JS:',errs[:3] or 'ninguno');ok(not errs,'sin errores');await b.close()
    srv.shutdown()
asyncio.run(main())
