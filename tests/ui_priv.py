# 🔒 Calles privadas (Hugo, 27-dic-2026, Palas Atenea): solo para salir o llegar; "🔑 Tengo acceso" las habilita; puntas sin calle, punteadas.
import asyncio,http.server,threading,functools,os
from playwright.async_api import async_playwright
SITE=os.environ.get('RUMBO_SITE','.')
def ok(c,m):
    print(('  ✔ ' if c else '  ✘ ')+m);assert c,m
async def main():
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=SITE));threading.Thread(target=srv.serve_forever,daemon=True).start()
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch();pg=await b.new_page(viewport={'width':412,'height':860});pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script("navigator.geolocation.watchPosition=(ok)=>{window.__ok=ok;return 1};navigator.geolocation.clearWatch=()=>{};")
        await pg.goto(f'http://127.0.0.1:{srv.server_address[1]}/index.html');await pg.wait_for_function('!!window.__ok')
        # Obregón (este, x=0) y Los Aztecas (norte, y=0) se cruzan; el barrio (privado) entra desde Obregón y su fondo queda a 30 m de Los Aztecas.
        # Además, un pasaje privado (4) corta camino entre Obregón y Juárez (oeste).
        await pg.evaluate("""async()=>{
          const La=20.53,Lo=-100.84,k=111320*Math.cos(La*Math.PI/180);window.P=(x,y)=>({lat:La+y/110540,lon:Lo+x/k});
          const w=(id,t,n,c)=>({id,t,n,p:c.flatMap(([x,y])=>{const q=P(x,y);return [q.lat,q.lon]})});
          const ways=[w(1,{highway:'primary',name:'Obregón'},[1,2,3,4],[[0,0],[0,-200],[0,-400],[0,-900]]),
            w(2,{highway:'tertiary',name:'Los Aztecas'},[1,5],[[0,0],[-300,0]]),
            w(3,{highway:'residential',name:'Palas Atenea',access:'private'},[2,10,11],[[0,-200],[-120,-200],[-120,-30]]),
            w(6,{highway:'residential',name:'Palas Atenea',access:'private'},[10,12],[[-120,-200],[-180,-200]]),
            w(4,{highway:'service',access:'private'},[3,7],[[0,-400],[-300,-400]]),
            w(5,{highway:'primary',name:'Juárez'},[5,7,8],[[-300,0],[-300,-400],[-300,-900]]),
            w(7,{highway:'residential',access:'no',name:'Cerrada'},[4,8],[[0,-900],[-300,-900]])];
          const a=P(-600,-1200),z=P(300,300);
          await DB.put('kv','net:tst',{id:'tst',bb:{s:a.lat,n:z.lat,w:a.lon,e:z.lon},date:Date.now(),ways,hz:[]});
          lastFix=Object.assign({t:Date.now()},P(0,-300));netsChanged();dropGraph();}""")
        ruta="async([a,b,m])=>{const g=await ensureGraph(),r=findRoute(g,m||'car',P(...a),P(...b),'short');return r.err?r:{d:Math.round(r.dist),off:Math.round(r.offTo),pf:r.privFrom,pt:r.privTo,c:g.pvOk===null};}"
        R=lambda a,b,m='car':pg.evaluate(ruta,[a,b,m])
        r=await R([0,-350],[-125,-60]);print('   ',r)
        ok(r['pt'] and r['off']<10 and abs(r['d']-(150+120+140))<15,'al barrio se entra por Obregón, por la calle privada')
        r=await R([-125,-60],[0,-350]);ok(r['pf'] and not r['pt'],'y se sale por ahí')
        r=await R([0,-380],[-300,-380]);print('   ',r);ok(r['d']>900,'un pasaje privado no se usa para cortar camino')
        r=await R([0,-880],[-300,-880]);ok(r['d']>1500,'access=no sigue cerrada para todos')
        r=await R([-118,-6],[0,-350]);ok(not r['pf'],'parado en la calle pública, no arranca por la privada')
        for m in ('foot','bike'):
            r=await R([0,-350],[-125,-60],m);ok(r['pt'],'igual en modo '+m)
        # un barrio privado sin conexión: se vuelve a la calle pública, no da error
        await pg.evaluate("async()=>{const n=await DB.get('kv','net:tst');const w=n.ways.find(x=>x.id===3);n.ways=n.ways.filter(x=>x.id!==3);await DB.put('kv','net:tst',n);window.__w3=w;netsChanged();dropGraph();}")
        r=await R([0,-350],[-150,-190]);print('   ',r);ok('d' in r and not r['pt'] and r['off']>100,'calle privada suelta: llega hasta la pública más cercana')
        # así se dibuja: punta punteada y aviso
        await pg.evaluate("async()=>{const g=await ensureGraph();const r=findRoute(g,'car',P(0,-350),P(-150,-190),'fast');RT.sel='car';RT.res={car:r};drawRoute(true);window.__n=offNote(r);const q=rtParts(r);window.__o=[q.mid.length,r.coords.length,q.rect.length];}")
        print('   ',await pg.evaluate('[__n,__o]'))
        ok('línea recta' in await pg.evaluate("__n") and await pg.evaluate("__o[2]===1&&__o[0]===__o[1]-1"),'la punta sin calle va punteada y con aviso')
        await pg.evaluate("async()=>{const n=await DB.get('kv','net:tst');n.ways.push(__w3);await DB.put('kv','net:tst',n);netsChanged();dropGraph();}")
        # 🔑 tengo acceso
        hoja="document.querySelector('#sheet').innerText"
        await pg.evaluate("pickWayAt(P(-120,-100))");await pg.wait_for_timeout(600);t=await pg.evaluate(hoja);print('   ',t.replace('\n',' | ')[:420])
        ok('Calle privada' in t and 'todo el barrio (3 tramos)' in t,'la hoja ofrece "Tengo acceso a todo el barrio"')
        d=os.environ.get('RUMBO_SHOT')
        if d:await pg.screenshot(path=d+'/priv.png')
        await pg.click('[data-act=pvall]');await pg.wait_for_timeout(700)
        ok('tengo acceso (3 tramos)' in await pg.evaluate(hoja),'queda en Tus correcciones')
        r=await R([0,-350],[-125,-60]);ok(r['d']<430 and not r['pt'],'con acceso, llega por adentro y ya no avisa')
        r=await R([0,-380],[-300,-380]);ok(r['d']>900,'el otro pasaje privado sigue sin usarse')
        await pg.evaluate("pickWayAt(P(-150,-400))");await pg.wait_for_timeout(600);await pg.click('[data-act=pvseg]');await pg.wait_for_timeout(700)
        r=await R([0,-380],[-300,-380]);print('   ',r);ok(r['d']<360,'marcado con acceso, ese pasaje sí se usa para cortar')
        await pg.evaluate("pickWayAt(P(-150,-400))");await pg.wait_for_timeout(600);await pg.click('[data-act=pvoff]');await pg.wait_for_timeout(700)
        r=await R([0,-380],[-300,-380]);ok(r['d']>900,'"Quitar mi acceso" lo deshace')
        if d:
            await pg.evaluate("async()=>{const g=await ensureGraph();for(const x of (await DB.all('kv','edit:')))await DB.del('kv','edit:'+x.id);dropGraph();const h=await ensureGraph();closeSheet();RT.from=P(0,-350);RT.to=P(-125,-60);RT.res={car:findRoute(h,'car',RT.from,RT.to,'fast')};RT.sel='car';RT.panelOff=null;await drawEdits();drawRoute(true);}");await pg.wait_for_timeout(700);await pg.screenshot(path=d+'/priv2.png')
        print('ERRORES JS:',errs[:3] or 'ninguno');ok(not errs,'sin errores');await b.close()
    srv.shutdown()
asyncio.run(main())
