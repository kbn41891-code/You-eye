// Live voice packets: passed on to those who may see you, never to someone you've blocked, never faster or bigger than allowed.
import { test, before, after } from 'node:test'; import assert from 'node:assert/strict'; import { spawn } from 'node:child_process'; import { mkdtempSync } from 'node:fs'; import { tmpdir } from 'node:os'; import WebSocket from 'ws';
const PORT = 9100 + Math.floor(Math.random() * 200), U = `http://127.0.0.1:${PORT}`, wait = ms => new Promise(r => setTimeout(r, ms)); let srv;
before(async () => { srv = spawn('npx', ['wrangler', 'dev', '--port', PORT, '--inspector-port', '0', '--persist-to', mkdtempSync(tmpdir() + '/f2f-')], { cwd: new URL('..', import.meta.url).pathname, detached: true, env: { ...process.env, WRANGLER_SEND_METRICS: 'false', CI: '1' } }); for (let i = 0; i < 120; i++) { try { if ((await fetch(U)).ok) return; } catch { } await wait(250); } throw Error('no server'); });
after(() => { try { process.kill(-srv.pid); } catch { } });
const post = async (p, b) => (await fetch(U + p, { method: 'POST', body: JSON.stringify(b) })).json();
const line = (path, secret) => new Promise((r, j) => { const ws = new WebSocket(U.replace('http', 'ws') + path, ['f2f', secret]), l = { ws, got: [], raw: [], n: 0, send: m => ws.send(JSON.stringify(m)), ask: async m => { const n = ++l.n; l.send({ ...m, n }); for (let i = 0; i < 200; i++) { const x = l.got.find(q => q.n === n); if (x) return x; await wait(15); } throw Error('no answer'); } }; ws.on('message', (d, bin) => { if (bin) l.raw.push(new Uint8Array(d)); else if ('' + d !== 'pong') l.got.push(JSON.parse(d)); }); ws.on('open', () => r(l)); ws.on('close', c => { l.closed = c; }); ws.on('error', j); });
test('live voice', async () => {
  const P = []; for (const n of ['ann', 'bob', 'cat']) { const a = await post('/v1/signup', { name: n + PORT, avatar: { kind: 'face', id: 'a', sex: 'f', name: n } }); P.push({ ...a, hub: await line('/v1/hub', a.secret) }); }
  for (const p of P) { const h = await (async () => { for (let i = 0; i < 100; i++) { const m = p.hub.got.find(q => q.t === 'me' || q.you); if (m) return m; await wait(20); } })(); p.id = p.id || h && (h.id || h.you && h.you.id || h.you); }
  for (const p of P.slice(1)) { await P[0].hub.ask({ t: 'add', id: p.id }); await p.hub.ask({ t: 'accept', id: P[0].id }); }
  const made = await P[0].hub.ask({ t: 'make', title: 'Live', kind: 'friends' }), id = made.room && made.room.id; assert.ok(id, JSON.stringify(made));
  const L = []; for (const p of P) { try { L.push(await line('/v1/room/' + id, p.secret)); } catch (e) { L.push(null); } } const [a, b, c] = L; assert.ok(a && b, 'two in the room'); await wait(300);
  const pk = new Uint8Array(400); pk[0] = 2; a.send({ t: 'live', on: true }); a.ws.send(pk); await wait(300); assert.equal(b.raw.length, 1); assert.equal(b.raw[0].length, 401 + b.raw[0][0]); assert.equal(b.raw[0][1 + b.raw[0][0]], 2); assert.equal(a.raw.length, 0, 'not back to the sender'); assert.ok(b.got.some(m => m.t === 'live' && m.on));
  for (let i = 0; i < 120; i++) a.ws.send(pk); await wait(500); assert.ok(b.raw.length < 45, 'flood held back: ' + b.raw.length); assert.ok(b.raw.length > 15);
  const bad = new Uint8Array(100); b.ws.send(bad); await wait(150); const n = a.raw.length; assert.equal(n, 0, 'unknown packets dropped');
  const uid = new TextDecoder().decode(b.raw[0].slice(1, 1 + b.raw[0][0])); if (c) { const was = c.raw.length; assert.ok(was > 0); await P[2].hub.ask({ t: 'block', id: uid }); await wait(400); const before = c.raw.length; await wait(2500); a.ws.send(pk); await wait(300); assert.equal(c.raw.length, before, 'blocked: nothing arrives'); }
  a.ws.send(new Uint8Array(5000)); await wait(300); assert.equal(a.closed, 1009);
});
