# 📍 Lugares del grupo, 🪫 batería baja y 🕐 "llego a tal hora" (Hugo, 31-dic-2026, a partir de Life360): dos Rumbo contra un servidor de mentira.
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
        print('lugares')
        await A.evaluate("mv(-54.80,-68.30,15)")
        await B.evaluate("showLugares()");await asyncio.sleep(.3);await B.fill('#lugn','Club')
        await B.evaluate("()=>{lastFix.lat=-54.81;lastFix.lon=-68.30;}");await B.click('[data-act=src][data-k=me]');await B.click('[data-act=add]');await asyncio.sleep(.3)
        ok('Club' in await B.inner_text('#sheet'),'Hugo agrega "Club"')
        d=os.environ.get('RUMBO_SHOT')
        if d:await B.screenshot(path=d+'/av1.png')
        await ida();ok(await A.evaluate("lugAll().map(l=>l.n).join()")=='Club','a Elisa le aparece el lugar')
        P=await B.evaluate("(()=>{const l=lugAll()[0];return [l.lat,l.lon]})()")
        await A.evaluate("mv(-54.80,-68.30,15)");await A.evaluate("P=>mv(P[0],P[1],15)",P);await A.evaluate("mv(-54.80,-68.30,30)");await ida()
        ok(not await B.evaluate("hay('llegó a Club')"),'pasar 15 segundos por ahí no cuenta')
        await A.evaluate("P=>mv(P[0],P[1],40)",P);await ida()
        ok(await B.evaluate("hay('Elisa llegó a Club')"),'llega y se queda: "Elisa llegó a Club"');ok('en Club' in await panel(B),'en su fila: 📍 en Club')
        n=await B.evaluate("__t.filter(m=>/llegó a Club/.test(m)).length");await A.evaluate("P=>mv(P[0]+.0011,P[1],60)",P);await ida()
        ok(n==1 and not await B.evaluate("hay('salió de Club')"),'a 20 m del borde no rebota')
        CAE['v']=True;await A.evaluate("mv(-54.80,-68.30,40)");await asyncio.sleep(.3);CAE['v']=False
        await reloj(300000);await A.evaluate("GD.retryT=0;gdFlushPend()");await ida()
        t=await B.evaluate("__t.find(m=>/salió de Club/.test(m))||''");print('   ',t);ok('a las' in t,'sin señal: sale después, con la hora en que fue')
        print('batería')
        await A.evaluate("SH.bat=14;shTick(lastFix,true)");await ida();ok(await B.evaluate("hay('Elisa tiene 14 % de batería')"),'14 %: avisa');ok('batería baja' in await panel(B),'y se ve en la fila')
        await A.evaluate("SH.bat=12;shTick(lastFix,true)");await ida();ok(not await B.evaluate("hay('12 %')"),'12 %: no repite')
        await A.evaluate("SH.bat=4;shTick(lastFix,true)");await ida();ok(await B.evaluate("hay('4 % de batería')"),'4 %: avisa de nuevo')
        print('llego a tal hora')
        await A.evaluate("showEta()");await asyncio.sleep(.2);await A.click('[data-act=lug]');await A.click('[data-act=in][data-k="60"]')
        if d:await A.screenshot(path=d+'/av2.png')
        await A.click('[data-act=go]');await ida()
        ok(await B.evaluate("hay('Elisa llega a las')") and 'llega' in await panel(B),'Hugo ve la hora de llegada');ok('Llegás' in await panel(A),'Elisa la ve en su panel')
        # un pedido de ayuda no lo pisa nada de esto
        await A.evaluate("gdPost('help',{id:'h1'})");await ida();await A.evaluate("gdSend({k:'av',sid:gdMyId(),nm:'Elisa',w:'in',n:'Club',t:Date.now()})");await ida()
        ok(await B.evaluate("[...GRP.people.values()].some(p=>p.ck&&p.ck.st==='help')"),'los avisos nuevos no tapan un pedido de ayuda')
        await A.evaluate("gdPost('ok',{id:'h1'})");await ida()
        await reloj(80*60000);await B.evaluate("gdTick()");ok(not await B.evaluate("hay('no avisó que llegó')"),'20 min después de la hora: todavía dentro de la tolerancia')
        CAE['v']=True;await B.evaluate("__off+=12*60000;gdTick();grpPanel()");t=await panel(B);print('   ',t[:230])
        ok(await B.evaluate("hay('Elisa no avisó que llegó')") and 'no avisó que llegó' in t,'pasada la tolerancia salta el atraso, aunque no haya conexión')
        if d:await B.evaluate("closeSheet()");await asyncio.sleep(.6);await B.screenshot(path=d+'/av3.png')
        ok('no avisó que llegó' in await B.evaluate("gdMsg([...GRP.people.values()].find(p=>p.eta))"),'el mensaje del protocolo dice atraso, no "necesita ayuda"')
        # llegada sin señal: queda guardada y sale al volver, también si se recarga la página
        await A.evaluate("etaEnd('ok')");await asyncio.sleep(.3);ok('todavía no salió' in await panel(A),'"Llegué" sin señal: avisa que no salió')
        CAE['v']=False;off=await A.evaluate("__off");await A.evaluate("grpPoll(false)");await asyncio.sleep(.3);await ida()
        ok(await B.evaluate("hay('✅ Elisa llegó a Club')") and 'no avisó' not in await panel(B),'al volver la señal se manda solo y se apaga el atraso');ok(await A.evaluate("S.etaMine===null"),'y se limpia')
        # llegada automática al lugar
        await A.evaluate("mv(-54.80,-68.30,30);etaSet({to:'Club',lug:lugAll()[0].id,at:Date.now()+3600e3,gr:30})");await ida();await B.evaluate("__t.length=0")
        await A.evaluate("P=>mv(P[0],P[1],40)",P);await ida();ok(await B.evaluate("hay('✅ Elisa llegó a Club')"),'con un lugar elegido, la llegada se avisa sola')
        # quien entra después lo ve, sin que le suene
        await A.evaluate("etaSet({to:'Casa',at:Date.now()+7200e3,gr:30})");await ida();C=await nuevo();await C.evaluate("o=>{__off=o}",await B.evaluate("__off"))
        await C.evaluate("async k=>{await grpJoin('rumbo-gAV12',k);clearInterval(GRP.poll)}",k);ok('a Casa' in await panel(C) and await C.evaluate("lugAll().length")==1 and not await C.evaluate("hay('llega a las')"),'el que se suma después ve lugares y llegadas, sin avisos viejos')
        await A.evaluate("grpLeave()");await asyncio.sleep(.4);await B.evaluate("grpPoll(false)");await asyncio.sleep(.2);ok(await B.evaluate("hay('canceló su aviso')"),'si sale del grupo, se cancela y se avisa')
        print('ERRORES JS:',errs[:3] or 'ninguno');ok(not errs,'sin errores');await b.close()
    srv.shutdown()
asyncio.run(main())
