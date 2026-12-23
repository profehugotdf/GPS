/* corre servidor/rumbo-grupo.js en Node, con SQLite haciendo de base D1 (para las pruebas) */
import http from 'node:http';import {readFileSync} from 'node:fs';import {DatabaseSync} from 'node:sqlite';
const src=readFileSync(new URL('../../servidor/rumbo-grupo.js',import.meta.url),'utf8');
const W=(await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'))).default;
const db=new DatabaseSync(':memory:');
const st=(q,a=[])=>({bind:(...b)=>st(q,b),all:async()=>({results:db.prepare(q).all(...a)}),run:async()=>{const r=db.prepare(q).run(...a);return {meta:{last_row_id:Number(r.lastInsertRowid)}};}});
const DB={prepare:q=>st(q),batch:async l=>{for(const x of l)await x.run();}};
http.createServer(async(q,r)=>{
  const c=[];for await(const x of q)c.push(x);
  const o=await W.fetch(new Request('http://x'+q.url,{method:q.method,headers:q.headers,body:c.length?Buffer.concat(c):undefined}),{DB});
  r.writeHead(o.status,Object.fromEntries(o.headers));r.end(Buffer.from(await o.arrayBuffer()));
}).listen(0,'127.0.0.1',function(){console.log(this.address().port);});
