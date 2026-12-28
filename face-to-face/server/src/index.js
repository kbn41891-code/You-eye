// The front door. Every request goes to the hub (accounts, friends, presence) or to one room.
import { json } from './util.js';
export { Hub } from './hub.js';
export { Room } from './room.js';

const hubOf = env => env.HUB.get(env.HUB.idFromName('hub'));
// A sign-in secret travels as a WebSocket sub-protocol, so it never appears in an address or a log.
const secretOf = req => (req.headers.get('sec-websocket-protocol') || '').split(',').map(s => s.trim())[1] || '';

export default {
  async fetch(req, env) {
    const path = new URL(req.url).pathname;
    if (req.method === 'OPTIONS') return new Response(null, { headers: { 'access-control-allow-origin': '*', 'access-control-allow-methods': 'POST', 'access-control-allow-headers': 'content-type' } });
    if (path === '/') return json({ face_to_face: 1 });
    if (req.method === 'POST' && (path === '/v1/signup' || path === '/v1/recover')) {
      if (+(req.headers.get('content-length') || 0) > 4000) return json({ error: 'too big' }, 413);
      let body; try { body = await req.json(); } catch { return json({ error: 'bad request' }, 400); }
      const r = await hubOf(env)[path.slice(4)](body, req.headers.get('cf-connecting-ip') || 'local');
      return json(r, r.error ? r.status || 400 : 200);
    }
    if (req.headers.get('upgrade') !== 'websocket') return json({ error: 'not found' }, 404);
    const uid = await hubOf(env).who(secretOf(req));
    if (!uid) return json({ error: 'signed out' }, 401);
    const pass = target => { const h = new Headers(req.headers); h.set('x-uid', uid); return target.fetch(new Request(req, { headers: h })); };
    if (path === '/v1/hub') return pass(hubOf(env));
    const m = /^\/v1\/room\/([A-Za-z0-9_-]{6,24})$/.exec(path);
    if (!m) return json({ error: 'not found' }, 404);
    // Checked before the room wakes, so strangers can't stir it.
    const ok = await hubOf(env).admit(uid, m[1]);
    if (ok.error) return json(ok, 403);
    return pass(env.ROOM.get(env.ROOM.idFromName(m[1])));
  },
};
