/* Servidor de Rumbo para el grupo en vivo, el guardián y el seguimiento.
   Es un Worker de Cloudflare con una base D1 enlazada con el nombre DB. Cómo instalarlo: servidor/README.md
   Solo guarda texto cifrado (la clave viaja en el link y nunca llega acá) y lo borra a las 24 h.
   POST /<tema>                          guarda un mensaje
   GET  /<tema>/json?poll=1&since=all|N  mensajes del tema (todos, o los posteriores al N), uno por línea
   GET  /v1/health                       ¿anda el servidor y la base? */
const GUARDA_S = 24 * 3600, MAX = 32768, TEMA = /^rumbo-[\w-]{4,60}$/;
const ORIGEN = /^(https:\/\/profehugotdf\.github\.io|(https?|capacitor):\/\/localhost(:\d+)?)$/;
let lista = false;
async function preparar(db) {
  if (lista) return;
  await db.batch([
    db.prepare('CREATE TABLE IF NOT EXISTS m (id INTEGER PRIMARY KEY AUTOINCREMENT, tema TEXT NOT NULL, t INTEGER NOT NULL, txt TEXT NOT NULL)'),
    db.prepare('CREATE INDEX IF NOT EXISTS m_tema ON m (tema, id)')
  ]);
  lista = true;
}
export default {
  async fetch(req, env) {
    const origen = req.headers.get('Origin') || '';
    const cab = { 'Cache-Control': 'no-store', 'Vary': 'Origin' };
    if (ORIGEN.test(origen)) cab['Access-Control-Allow-Origin'] = origen;
    const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { ...cab, 'Content-Type': 'application/json' } });
    if (req.method === 'OPTIONS')
      return new Response(null, { status: 204, headers: { ...cab, 'Access-Control-Allow-Methods': 'GET, POST', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Max-Age': '86400' } });
    if (origen && !ORIGEN.test(origen)) return json({ error: 'origen no permitido' }, 403);
    if (!env.DB) return json({ healthy: false, error: 'falta enlazar la base D1 con el nombre DB' }, 500);
    try {
      await preparar(env.DB);
      const url = new URL(req.url), [tema, que] = url.pathname.slice(1).split('/');
      const ahora = Math.floor(Date.now() / 1000);
      if (tema === 'v1' && que === 'health') {
        await env.DB.prepare('SELECT id FROM m LIMIT 1').all();
        return json({ healthy: true });
      }
      if (!TEMA.test(tema)) return json({ error: 'tema no válido' }, 404);
      if (req.method === 'POST' && !que) {
        const txt = await req.text();
        if (!txt || txt.length > MAX) return json({ error: 'mensaje vacío o muy largo' }, 413);
        const r = await env.DB.prepare('INSERT INTO m (tema, t, txt) VALUES (?, ?, ?)').bind(tema, ahora, txt).run();
        /* limpieza: cada tanto, no en cada mensaje */
        if (Math.random() < 0.01) await env.DB.prepare('DELETE FROM m WHERE t < ?').bind(ahora - GUARDA_S).run();
        return json({ id: String(r.meta.last_row_id), event: 'message' });
      }
      if (req.method === 'GET' && que === 'json') {
        const s = url.searchParams.get('since') || 'all', desde = /^\d+$/.test(s) ? Number(s) : 0;
        const { results } = await env.DB.prepare('SELECT id, t, txt FROM m WHERE tema = ? AND id > ? AND t >= ? ORDER BY id LIMIT 5000').bind(tema, desde, ahora - GUARDA_S).all();
        return new Response(results.map(x => JSON.stringify({ id: String(x.id), time: x.t, event: 'message', message: x.txt })).join('\n'), { headers: { ...cab, 'Content-Type': 'application/x-ndjson' } });
      }
      return json({ error: 'no existe' }, 404);
    } catch (e) {
      return json({ healthy: false, error: String(e && e.message || e) }, 503);
    }
  }
};
