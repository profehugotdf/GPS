# El servidor del grupo (servidor/rumbo-grupo.js) de verdad, corriendo en Node con una base SQLite, contra dos Rumbo.
# También: que un servidor que falla no se muestre como "sin señal" (Hugo, 23-dic-2026: ntfy.sh empezó a rechazar los envíos).
import asyncio,os,subprocess,sys,urllib.request,urllib.error
from playwright.async_api import async_playwright
BUILD=os.environ.get('RUMBO_BUILD','.');T=os.path.dirname(os.path.abspath(__file__))
def ok(c,m):
    print(('  ✔ ' if c else '  ✘ ')+m);assert c,m
if subprocess.run(['node','--experimental-sqlite','-e',"require('node:sqlite')"],capture_output=True).returncode:
    print('Este Node no trae SQLite (hace falta 22.5 o más nuevo): salteada');sys.exit(77)
WEB='https://profehugotdf.github.io'
async def main():
    srv=subprocess.Popen(['node','--experimental-sqlite',os.path.join(T,'lib','servidor_local.mjs')],stdout=subprocess.PIPE,text=True)
    base='http://127.0.0.1:'+srv.stdout.readline().strip()
    def pedir(ruta,cuerpo=None,origen=WEB,metodo=None):
        q=urllib.request.Request(base+ruta,data=cuerpo.encode() if cuerpo is not None else None,headers={'Origin':origen,'Content-Type':'text/plain'},method=metodo)
        try:
            with urllib.request.urlopen(q) as r:return r.status,r.read().decode(),{k.title():v for k,v in r.headers.items()}
        except urllib.error.HTTPError as e:return e.code,e.read().decode(),{k.title():v for k,v in e.headers.items()}
    try:
        s,b,h=pedir('/v1/health');ok(s==200 and '"healthy":true' in b,'health');ok(h.get('Access-Control-Allow-Origin')==WEB,'acepta la web')
        ok(pedir('/v1/health',origen='https://localhost')[2].get('Access-Control-Allow-Origin')=='https://localhost','acepta el APK')
        ok(pedir('/rumbo-gX123',metodo='OPTIONS')[0]==204,'permiso previo del navegador')
        ok(pedir('/rumbo-gX123','x',origen='https://otro.com')[0]==403,'otra página: rechazada')
        ok(pedir('/otracosa','x')[0]==404,'tema que no es de Rumbo: rechazado')
        ok(pedir('/rumbo-gX123','x'*40000)[0]==413,'mensaje enorme: rechazado')
        pedir('/rumbo-gX123','uno');pedir('/rumbo-gOTRO','ajeno');pedir('/rumbo-gX123','dos')
        b=pedir('/rumbo-gX123/json?poll=1&since=all')[1].split('\n');ok(len(b)==2 and 'uno' in b[0] and 'dos' in b[1],'los mensajes del tema, en orden')
        import json;i=json.loads(b[0])['id'];c=pedir('/rumbo-gX123/json?poll=1&since='+i)[1].split('\n');ok(len(c)==1 and 'dos' in c[0],'solo los nuevos')
        async with async_playwright() as pw:
            br=await pw.chromium.launch();ctx=await br.new_context();cae={'v':False}
            async def h2(route):
                q=route.request
                if cae['v']:await route.fulfill(status=503,body='{}',headers={'Access-Control-Allow-Origin':'*'});return
                s,b,_=await asyncio.to_thread(pedir,'/'+q.url.split('workers.dev/')[1],q.post_data,WEB,q.method)
                await route.fulfill(status=s,body=b,headers={'Access-Control-Allow-Origin':'*'})
            await ctx.route('https://rumbo-grupo.hugo-corbalan.workers.dev/**',h2)
            A=await ctx.new_page();B=await ctx.new_page()
            for p in (A,B):await p.goto('file://'+BUILD+'/harness_grp.html')
            k=await A.evaluate("(()=>{window.K=b64u.enc(crypto.getRandomValues(new Uint8Array(16)));return K})()")
            for p,n,lat in ((A,'Ana',-54.80),(B,'Beto',-54.81)):
                await p.evaluate(f"(async()=>{{await grpJoin('rumbo-gREAL','{k}');lastFix={{lat:{lat},lon:-68.3,acc:5,t:T.now}};await grpShareMe('{n}','meet');}})()")
                await p.wait_for_function("!SH.sending&&!SH.queue.length")
            await A.evaluate("grpPoll(false)");await B.evaluate("grpPoll(false)");await asyncio.sleep(.4)
            ok('Beto' in await A.evaluate("$('#grp').innerText") and 'Ana' in await B.evaluate("$('#grp').innerText"),'con el servidor real se ven los dos')
            ok(await A.evaluate("gsrvOk()")=='','la prueba del servidor dice que anda')
            cae['v']=True
            await A.evaluate("(async()=>{T.now+=200000;lastFix={lat:-54.79,lon:-68.3,acc:5,t:T.now};shTick(lastFix,true);})()")
            await A.wait_for_function("SH.fails>0&&!SH.sending")
            await A.evaluate("shPill()");t=await A.evaluate("$('#shpill').textContent");print('   ',t)
            ok('falla el servidor' in t and 'pts guardados' in t and 'sin señal' not in t,'servidor caído: lo dice, no culpa a la señal')
            cae['v']=False;await A.evaluate("shFlush()");await A.wait_for_function("!SH.sending&&!SH.queue.length")
            await A.evaluate("shPill()");ok('en vivo' in await A.evaluate("$('#shpill').textContent"),'al volver, manda lo guardado')
            await br.close()
    finally:srv.kill()
asyncio.run(main())
