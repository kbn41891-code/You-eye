// Several separate phones, each with its own account, against the real server runtime (wrangler dev).
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import WebSocket from 'ws';

const PORT = 8790 + Math.floor(Math.random() * 200), URL_ = `http://127.0.0.1:${PORT}`; let srv;
const wait = ms => new Promise(r => setTimeout(r, ms));
before(async () => {
  srv = spawn('npx', ['wrangler', 'dev', '--port', PORT, '--inspector-port', '0', '--persist-to', mkdtempSync(tmpdir() + '/f2f-')], { cwd: new URL('..', import.meta.url).pathname, detached: true, env: { ...process.env, WRANGLER_SEND_METRICS: 'false', CI: '1' } });
  let log = ''; srv.stdout.on('data', d => log += d); srv.stderr.on('data', d => log += d); srv.log = () => log;
  for (let i = 0; i < 120; i++) { try { if ((await fetch(URL_)).ok) return; } catch { } await wait(250); } throw Error('server did not start: ' + log.slice(-800));
});
after(() => { const bad = srv.log().match(/.*(Uncaught|ERROR|Error:).*/g); if (bad) { console.log('SERVER LOG', bad.slice(0, 6)); process.exitCode = 1; } try { process.kill(-srv.pid); } catch { } });

class Line { // one live connection that remembers what it heard
  constructor(path, secret) { this.got = []; this.n = 0; this.ws = new WebSocket(URL_.replace('http', 'ws') + path, ['f2f', secret]); this.ws.on('message', d => { const s = '' + d; if (s !== 'pong') this.got.push(JSON.parse(s)); }); this.open = new Promise((r, j) => { this.ws.on('open', r); this.ws.on('unexpected-response', (_, res) => { let b = ''; res.on('data', d => b += d); res.on('end', () => j(Object.assign(Error(b), { status: res.statusCode }))); }); this.ws.on('error', j); }); this.open.catch(() => { }); this.ws.on('close', c => { this.closed = c; }); }
  async see(f, ms = 3000) { const t0 = Date.now(); for (; ;) { const i = this.got.findIndex(f); if (i >= 0) return this.got.splice(i, 1)[0]; if (Date.now() - t0 > ms) throw Error('never saw it; heard ' + JSON.stringify(this.got).slice(0, 700)); await wait(15); } }
  type(t, ms) { return this.see(m => m.t === t, ms); }
  async none(f, ms = 350) { await wait(ms); assert.equal(this.got.find(f), undefined); }
  send(m) { this.ws.send(JSON.stringify(m)); }
  async ask(m) { const n = ++this.n; this.send({ ...m, n }); return this.see(x => x.n === n && (x.t === 'ok' || x.t === 'no')); }
  close() { this.ws.close(); }
}
const post = async (p, b) => { const r = await fetch(URL_ + p, { method: 'POST', body: JSON.stringify(b) }); return { status: r.status, ...(await r.json()) }; };
let seq = 0;
async function phone(over = {}) {
  const name = `u${process.pid}_${++seq}`, me = await post('/v1/signup', { name, avatar: { name: 'A' + seq, kind: 'body', id: 'w1', voice: 'k:Bella', ...over } }); assert.ok(me.secret, JSON.stringify(me));
  const hub = new Line('/v1/hub', me.secret); await hub.open; await hub.type('hello'); return { ...me, hub, join: async id => { const r = new Line('/v1/room/' + id, me.secret); await r.open; r.snap = await r.type('room'); return r; } };
}
const befriend = async (a, b) => { await a.hub.ask({ t: 'add', name: b.name }); await b.hub.type('ask'); await b.hub.ask({ t: 'accept', id: a.id }); await a.hub.type('friend'); };
const room = async (a, o = {}) => (await a.hub.ask({ t: 'make', title: 'Den', kind: 'friends', ...o })).room;

// signup is limited to 10 accounts at a time per address, so the tests share these people
let A, B, C;
test('accounts: create, name rules, recovery, wrong secret', async () => {
  A = await phone(); B = await phone(); C = await phone();
  assert.match((await post('/v1/signup', { name: A.name })).error, /taken/); assert.ok((await post('/v1/signup', { name: 'no spaces!' })).error);
  const bad = new Line('/v1/hub', 'nope'); await assert.rejects(bad.open, e => e.status === 401);
  assert.ok((await post('/v1/recover', { name: C.name, recovery: 'wrong' })).error);
  const c2 = await post('/v1/recover', { name: C.name, recovery: C.recovery }); assert.equal(c2.id, C.id); assert.notEqual(c2.secret, C.secret);
  await assert.rejects(new Line('/v1/hub', C.secret).open, e => e.status === 401);
  Object.assign(C, c2); C.hub = new Line('/v1/hub', C.secret); await C.hub.open; await C.hub.type('hello');
  C.join = async id => { const r = new Line('/v1/room/' + id, C.secret); await r.open; r.snap = await r.type('room'); return r; };
});
test('friends: find, ask, accept, presence', async () => {
  assert.equal((await A.hub.ask({ t: 'find', q: B.name })).found[0].id, B.id);
  await befriend(A, B); const st = await A.hub.ask({ t: 'state' }); assert.equal(st.friends[0].id, B.id); assert.equal(st.friends[0].on, true);
  await B.hub.ask({ t: 'privacy', privacy: { find: 'no' } }); assert.equal((await A.hub.ask({ t: 'find', q: B.name })).found.length, 0);
});
test('music: friends see it, strangers and the private setting do not', async () => {
  await B.hub.ask({ t: 'music', music: { title: 'Dreams', artist: 'Fleetwood Mac', album: 'Rumours', playing: true } });
  const p = await A.hub.see(m => m.t === 'presence' && m.music); assert.deepEqual(p.music, { title: 'Dreams', artist: 'Fleetwood Mac', album: 'Rumours', playing: true });
  await C.hub.none(m => m.t === 'presence' && m.id === B.id);
  await B.hub.ask({ t: 'privacy', privacy: { music: 'nobody' } }); const q = await A.hub.see(m => m.t === 'presence' && !('music' in m)); assert.equal(q.on, true); A.hub.got = [];
  await B.hub.ask({ t: 'music', music: { title: 'Secret song', playing: true } }); await A.hub.none(m => JSON.stringify(m).includes('Secret'));
  await B.hub.ask({ t: 'privacy', privacy: { music: 'friends' } });
});
test('rooms: both avatars appear, move, gesture; strangers kept out; invitation lets one in', async () => {
  const r = await room(A), a = await A.join(r.id), b = await B.join(r.id);
  assert.deepEqual(b.snap.people.map(p => p.id).sort(), [A.id, B.id].sort()); assert.equal(b.snap.people.find(p => p.id === A.id).avatar.id, 'w1');
  const j = await a.type('join'); assert.equal(j.person.id, B.id); assert.ok(Math.abs(j.person.x - a.snap.people[0].x) > .15);
  b.send({ t: 'move', x: .8 }); assert.equal((await a.type('move')).x, .8); b.send({ t: 'act', act: 'dance', hold: true }); const d = await a.type('act'); assert.deepEqual([d.id, d.act], [B.id, 'dance']);
  a.send({ t: 'together', act: 'dance' }); const g1 = await a.type('together'), g2 = await b.type('together'); assert.equal(g1.at, g2.at);
  await assert.rejects(new Line('/v1/room/' + r.id, C.secret).open, e => e.status === 403);
  await A.hub.ask({ t: 'privacy', privacy: { avatar: 'friends' } });
  await befriend(A, C); await A.hub.ask({ t: 'invite', room: r.id, to: C.id }); await C.hub.type('invite'); const c = await C.join(r.id);
  assert.ok(c.snap.people.find(p => p.id === A.id).avatar); await A.hub.ask({ t: 'unfriend', id: C.id });
  const hid = await c.see(m => (m.t === 'person' && m.person.id === A.id && !m.person.avatar)); assert.ok(hid.person.name); await A.hub.ask({ t: 'privacy', privacy: { avatar: 'room' } });
  for (const x of [a, b, c]) x.send({ t: 'leave' }); await wait(400); assert.equal((await A.hub.ask({ t: 'rooms' })).rooms.find(x => x.id === r.id), undefined); // temporary room is gone
});
test('conversation: one voice at a time, the right speaker, permission to answer, separate talks', async () => {
  const r = await room(A, { kind: 'public', settings: { run: 40, perMinute: 30 } }), a = await A.join(r.id), b = await B.join(r.id), c = await C.join(r.id);
  b.send({ t: 'say', text: 'out of turn' }); assert.match((await b.type('no')).error, /turn/);
  a.send({ t: 'want', n: 1 }); await a.type('go'); b.send({ t: 'want', n: 2 }); await b.none(m => m.t === 'go');
  a.send({ t: 'say', text: 'Hello all', from: C.id }); const h = await b.type('say'); assert.deepEqual([h.from, h.by, h.talk, h.text], [A.id, 'avatar', 'all', 'Hello all']); // a faked sender is ignored
  a.send({ t: 'done' }); await b.type('go'); b.send({ t: 'say', text: 'Hi' }); assert.equal((await a.see(m => m.t === 'say' && m.text === 'Hi')).from, B.id); b.send({ t: 'done' });
  await wait(100); for (const x of [a, b, c]) x.got = [];
  a.send({ t: 'want', to: B.id, n: 3 }); const g = await a.type('go'); c.send({ t: 'want', n: 4 }); const g2 = await c.type('go'); assert.notEqual(g.talk, g2.talk); // two talks at once
  a.send({ t: 'say', text: 'just us' }); c.send({ t: 'say', text: 'everyone' }); const s1 = await b.see(m => m.text === 'just us'), s2 = await b.see(m => m.text === 'everyone'); assert.equal(s1.to, B.id); assert.equal(s2.talk, 'all'); a.send({ t: 'done' }); c.send({ t: 'done' });
  await B.hub.ask({ t: 'privacy', privacy: { talk: 'friends' } }); await wait(150); b.got = []; // C is not B's friend
  c.send({ t: 'owner', text: 'hey B' }); assert.equal((await b.see(m => m.text === 'hey B')).heed, false); a.send({ t: 'owner', text: 'hey from A' }); assert.equal((await b.see(m => m.text === 'hey from A')).heed, true);
  c.got = []; c.send({ t: 'want', to: B.id, n: 5 }); assert.equal((await c.see(m => m.n === 5)).why, 'closed'); await B.hub.ask({ t: 'privacy', privacy: { talk: 'everyone' } });
  for (const x of [a, b, c]) x.send({ t: 'leave' }); await wait(200);
});
test('limits: AIs stop after a run and start again when a person speaks', async () => {
  const r = await room(A, { settings: { run: 3, perMinute: 30 } }), a = await A.join(r.id), b = await B.join(r.id);
  for (let i = 0; i < 3; i++) { const x = i % 2 ? b : a; x.send({ t: 'want', n: 10 + i }); await x.type('go'); x.send({ t: 'say', text: 'line ' + i }); x.send({ t: 'done' }); await wait(60); }
  b.send({ t: 'want', n: 20 }); assert.equal((await b.see(m => m.n === 20)).why, 'run'); await a.type('quiet');
  a.send({ t: 'owner', text: 'go on' }); await wait(80); b.send({ t: 'want', n: 21 }); await b.see(m => m.t === 'go' && m.n === 21); b.send({ t: 'done' });
  await A.hub.ask({ t: 'change', room: r.id, settings: { ai: false } }); await a.see(m => m.t === 'room' && m.room.settings.ai === false); a.send({ t: 'want', n: 22 }); assert.equal((await a.see(m => m.n === 22)).why, 'off');
  for (const x of [a, b]) x.send({ t: 'leave' }); await wait(200);
});
test('shared TV: anyone may run it, late comers get it, junk is refused', async () => {
  const r = await room(A), a = await A.join(r.id), b = await B.join(r.id), tv = { svc: 'netflix', url: 'https://www.netflix.com/watch/1', title: 'A film', pos: 12, playing: true, rate: 1, zoom: 1, zx: .5, zy: .5 };
  a.send({ t: 'tv', tv, do: 'play' }); const m = await b.see(x => x.t === 'tv'); assert.equal(m.by, A.id); assert.equal(m.do, 'play'); assert.equal(m.tv.pos, 12); assert.equal(m.tv.by, A.id); assert.ok(m.tv.at > 0);
  await wait(150); const seen = async w => (await w.hub.ask({ t: 'rooms' })).rooms.find(x => x.id === r.id); let l = await seen(B); assert.deepEqual(l.tv, { svc: 'netflix', title: 'A film' }); assert.equal(l.pals.length, 1, 'a friend is told who is watching what'); await A.hub.ask({ t: 'privacy', privacy: { music: 'nobody' } }); l = await seen(B); assert.ok(!l.tv && !l.pals, 'unless they keep it to themselves'); await A.hub.ask({ t: 'privacy', privacy: { music: 'friends' } });
  await a.type('tv'); b.send({ t: 'tv', tv: { ...tv, playing: false, pos: 30, secret: 'my password' }, do: 'pause' }); const p = await a.see(x => x.t === 'tv'); assert.equal(p.by, B.id); assert.equal(p.tv.playing, false); assert.ok(!JSON.stringify(p).includes('password'), 'only known fields pass');
  await b.type('tv'); for (const url of ['javascript:alert(1)', 'file:///etc/passwd', 'intent://x#Intent;end']) { b.send({ t: 'tv', tv: { ...tv, url }, do: 'open' }); await wait(80); } assert.ok(!a.got.some(x => /javascript:|file:|intent:/.test(JSON.stringify(x))), 'bad addresses never reach a friend');
  b.close(); await wait(150); const b2 = await B.join(r.id); assert.equal(b2.snap.tv.svc, 'netflix'); a.send({ t: 'tv', tv: null, do: 'close' }); assert.equal((await b2.see(x => x.t === 'tv' && !x.tv)).tv, null);
});
test('pointer and marker on the shared TV reach everybody else, tidied up, and are not kept', async () => {
  const r = await room(A), a = await A.join(r.id), b = await B.join(r.id);
  a.send({ t: 'draw', k: 'point', p: [.5, .25], note: 'secret' }); const m = await b.see(x => x.t === 'draw'); assert.equal(m.by, A.id); assert.deepEqual(m.p, [.5, .25]); assert.ok(!('note' in m)); await a.none(x => x.t === 'draw');
  b.send({ t: 'draw', k: 'line', id: 's1', p: [0, 0, 9, 'x', .2] }); const l = await a.see(x => x.t === 'draw'); assert.deepEqual(l.p, [0, 0, 1.5, 0]); assert.equal(l.id, 's1'); b.send({ t: 'draw', k: 'evil', p: [] }); await a.none(x => x.t === 'draw');
  b.close(); await wait(150); const b2 = await B.join(r.id); assert.ok(!JSON.stringify(b2.snap).includes('draw')); for (const x of [a, b2]) x.send({ t: 'leave' }); await wait(200);
});
test('shared queue: same song and start time for all, one advance per song, owner-only DJ', async () => {
  const r = await room(A), a = await A.join(r.id), b = await B.join(r.id);
  b.send({ t: 'queue', song: { title: 'One' } }); const n1 = await a.see(m => m.t === 'now' && m.now), n2 = await b.see(m => m.t === 'now' && m.now); assert.deepEqual(n1.now, n2.now); assert.equal(n1.now.title, 'One');
  a.send({ t: 'queue', song: { title: 'Two' } }); a.send({ t: 'queue', song: { title: 'Three' } }); await wait(100); a.send({ t: 'next', after: n1.now.id }); b.send({ t: 'next', after: n1.now.id }); assert.equal((await b.see(m => m.t === 'now' && m.now && m.now.title === 'Two')).queue.length, 1); await b.none(m => m.t === 'now' && m.now && m.now.title === 'Three');
  await A.hub.ask({ t: 'change', room: r.id, settings: { dj: 'owner' } }); await wait(100); b.got = []; b.send({ t: 'next', n: 5 }); assert.match((await b.see(m => m.n === 5)).error, /owner/);
  for (const x of [a, b]) x.send({ t: 'leave' }); await wait(200);
});
test('dropped connection: place kept, comes back clean, no doubles, floor released', async () => {
  const r = await room(A, { keep: true }), a = await A.join(r.id), b = await B.join(r.id); b.send({ t: 'move', x: .77 }); await a.type('move'); b.send({ t: 'want', n: 1 }); await b.type('go');
  b.ws.terminate(); await a.type('away'); await a.see(m => m.t === 'floor' && m.id === ''); const b2 = await B.join(r.id); await a.type('back'); assert.equal(b2.snap.people.length, 2); assert.equal(b2.snap.people.find(p => p.id === B.id).x, .77);
  const b3 = await B.join(r.id); await b2.type('moved'); a.got = []; b2.got = []; b2.send({ t: 'move', x: .11 }); await a.none(m => m.t === 'move'); a.send({ t: 'move', x: .4 }); await b3.type('move'); assert.equal(b2.got.length, 0); b3.send({ t: 'move', x: .3 }); assert.equal((await a.type('move')).x, .3); await a.none(m => m.t === 'leave' || m.t === 'away');
  const again = await Promise.all([1, 2, 3, 4].map(() => B.join(r.id).catch(e => e))); await wait(400); const last = await A.join(r.id); assert.equal(last.snap.people.length, 2); assert.equal(last.snap.people.filter(p => p.away).length, 0); void again;
  for (const l of [last]) l.send({ t: 'leave' }); await wait(200); assert.ok((await A.hub.ask({ t: 'rooms' })).rooms.find(x => x.id === r.id)); // a kept room stays
  await A.hub.ask({ t: 'remove', room: r.id }); await wait(200);
});
test('block: neither sees nor hears the other', async () => {
  const r = await room(A, { kind: 'public' }), a = await A.join(r.id), b = await B.join(r.id), c = await C.join(r.id);
  await B.hub.ask({ t: 'block', id: C.id }); await b.see(m => m.t === 'room' && !m.people.some(p => p.id === C.id)); c.got = []; b.got = [];
  b.send({ t: 'owner', text: 'psst' }); await a.see(m => m.text === 'psst'); await c.none(m => m.text === 'psst'); c.send({ t: 'move', x: .5 }); await b.none(m => m.t === 'move'); await B.hub.ask({ t: 'unblock', id: C.id });
  for (const x of [a, b, c]) x.send({ t: 'leave' }); await wait(200);
});
test('private things never travel: instructions, keys, recovery codes', async () => {
  await B.hub.ask({ t: 'avatar', avatar: { name: 'Bea', kind: 'body', id: 'w2', instructions: 'SECRET-RULES', key: 'sk-SECRET', persona: 'SECRET-P' } });
  const r = await room(A), a = await A.join(r.id), b = await B.join(r.id); b.send({ t: 'want', n: 1, instructions: 'SECRET-X' }); await b.type('go'); b.send({ t: 'say', text: 'hi', instructions: 'SECRET-Y' }); await a.see(m => m.t === 'say');
  const all = JSON.stringify([a.got, a.snap, await A.hub.ask({ t: 'state' }), await B.hub.ask({ t: 'state' })]); assert.ok(!all.includes('SECRET')); for (const s of [B.secret, B.recovery]) assert.ok(!all.includes(s)); assert.ok(all.includes('Bea'));
  for (const x of [a, b]) x.send({ t: 'leave' }); await wait(200);
});
test('rough input is refused and nothing breaks; deleting an account removes it', async () => {
  for (const m of ['{', '[]', 'null', '{"t":"constructor"}', '{"t":"__proto__"}', '{"t":"add"}', '{"t":"music","music":7}', '{"t":"make","settings":"x"}', '{"t":"change","room":{}}']) C.hub.ws.send(m); await wait(300); assert.ok((await C.hub.ask({ t: 'state' })).me);
  assert.ok((await C.hub.ask({ t: 'forget', sure: 'wrong' })).error); await C.hub.ask({ t: 'forget', sure: C.name }); await assert.rejects(new Line('/v1/hub', C.secret).open, e => e.status === 401);
  let refused = 0; for (let i = 0; i < 70; i++) A.hub.send({ t: 'state', n: 9000 + i }); await wait(600); refused = A.hub.got.filter(m => m.t === 'no' && /Slow/.test(m.error)).length; assert.ok(refused > 10);
  let limited = false; for (let i = 0; i < 14 && !limited; i++) limited = (await post('/v1/signup', { name: 'zz' })).status === 429; assert.ok(limited);
});
