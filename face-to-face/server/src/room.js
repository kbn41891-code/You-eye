// One shared room: who is in it, where they stand, whose turn it is to speak, and the shared song queue.
// Conversations pass through and are never stored here.
import { DurableObject } from 'cloudflare:workers';
import { rid, text, word, num, song, allows, Bucket } from './util.js';

const AWAY = 30e3, TURN = 25e3, MAX_TALKS = 3;

/** Steps of a job as other phones may show them: known shapes only, short, and nothing but plain words. */
const jobSteps = L => (Array.isArray(L) ? L : []).slice(0, 16).map(s => { if (!s || typeof s !== 'object') return null; const how = word(s.how); if (!how) return null; const o = { how }; for (const k of ['p', 'q', 'on']) if (word(s[k])) o[k] = word(s[k]); const say = text(s.say, 70); if (say) o.say = say; if (Number.isFinite(s.n)) o.n = num(s.n, 1, 20, 4); return o; }).filter(Boolean);
export class Room extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); this.sql = ctx.storage.sql; this.buckets = new Map(); this.asks = new Map();
    this.sql.exec(`CREATE TABLE IF NOT EXISTS here(uid TEXT PRIMARY KEY, info TEXT, x REAL, act TEXT, feel TEXT, away INTEGER, since INTEGER);
      CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);`);
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong'));
    // Turns live in memory: if the server restarts mid-sentence, the floor is simply free again.
    this.floors = new Map(); this.waiting = []; this.spoken = []; this.run = 0; this.peers = new Map(); this.streams = new Map(); this.adultScene = null;
  }
  get(k, or) { const r = this.sql.exec('SELECT v FROM kv WHERE k=?', k).toArray()[0]; return r ? JSON.parse(r.v) : or; }
  put(k, v) { this.sql.exec('INSERT OR REPLACE INTO kv VALUES(?,?)', k, JSON.stringify(v)); }
  hub() { return this.env.HUB.get(this.env.HUB.idFromName('hub')); }
  people() { return this.sql.exec('SELECT * FROM here ORDER BY since').toArray().map(r => ({ ...r, info: JSON.parse(r.info), feel: r.feel && JSON.parse(r.feel) })); }
  person(uid) { return this.people().find(p => p.uid === uid); }
  hidden(a, b) { return a.info.blocks.includes(b.uid) || b.info.blocks.includes(a.uid); }

  /** One person as another is allowed to see them. */
  seen(p, by) {
    const fr = p.info.friends.includes(by.uid), self = p.uid === by.uid, i = p.info;
    return { id: p.uid, name: i.name, x: p.x, act: p.act || '', feel: p.feel || null, away: !!p.away, ...(self || allows(i.privacy.avatar, fr, true) ? { avatar: i.avatar } : {}), ...(self || allows(i.privacy.music, fr, true) ? { music: i.music || null } : {}), heeds: self || allows(i.privacy.talk, fr, true) };
  }
  to(uid, m) { for (const ws of this.ctx.getWebSockets(uid)) try { ws.send(JSON.stringify(m)); } catch { } }
  /** Sends to everyone who may see `from`; `make` can shape it for each person. */
  cast(from, make, self = false) { const all = this.people(), me = from && all.find(p => p.uid === from); for (const p of all) if (!p.away && (self || p.uid !== from) && !(me && this.hidden(me, p))) { const m = typeof make === 'function' ? make(p) : make; if (m) this.to(p.uid, m); } }
  snapshot(uid) {
    const me = this.person(uid), room = this.get('room', {});
    return { t: 'room', you: uid, room: { id: room.id, title: room.title, owner: room.owner, settings: room.settings }, people: this.people().filter(p => !this.hidden(me, p)).map(p => this.seen(p, me)), queue: this.get('queue', []), now: this.get('now', null), clock: Date.now(), floors: [...this.floors].map(([talk, f]) => ({ talk, id: f.uid })) };
  }

  async fetch(req) {
    const uid = req.headers.get('x-uid'), id = new URL(req.url).pathname.split('/').pop(), a = await this.hub().admit(uid, id);
    if (a.error) return new Response(JSON.stringify(a), { status: 403 });
    const was = this.person(uid), all = this.people();
    if (!was && all.length >= a.room.settings.max) return new Response(JSON.stringify({ error: 'This room is full.' }), { status: 403 });
    this.put('room', a.room);
    for (const old of this.ctx.getWebSockets(uid)) { old.serializeAttachment({ uid, gone: true }); try { old.send('{"t":"moved"}'); old.close(4000, 'opened again'); } catch { } }
    const [client, server] = Object.values(new WebSocketPair()); this.ctx.acceptWebSocket(server, [uid]); server.serializeAttachment({ uid });
    const info = JSON.stringify({ ...a.user, music: a.music });
    if (was) this.sql.exec('UPDATE here SET info=?, away=NULL WHERE uid=?', info, uid);
    else this.sql.exec('INSERT INTO here VALUES(?,?,?,?,?,NULL,?)', uid, info, this.spot(all.map(p => p.x)), '', '', Date.now());
    server.send(JSON.stringify(this.snapshot(uid)));
    this.peers.clear(); const me = this.person(uid); this.cast(uid, p => ({ t: was ? 'back' : 'join', person: this.seen(me, p) }));
    this.run = 0; await this.hub().entered(uid, id); await this.arm();
    return new Response(null, { status: 101, webSocket: client, headers: { 'sec-websocket-protocol': 'f2f' } });
  }
  /** The widest gap between the people already standing. */
  spot(xs) { const s = [0, ...xs, 1].sort((a, b) => a - b); for (const g of [.28, .72, .5, .12, .88]) if (xs.every(x => Math.abs(x - g) > .15)) return g; let best = 0, at = .5; for (let i = 1; i < s.length; i++) { const edge = i === 1 || i === s.length - 1, g = (s[i] - s[i - 1]) * (edge ? 1.2 : 1); if (g > best) { best = g; at = edge ? (i === 1 ? s[1] * .35 : 1 - (1 - s[i - 1]) * .35) : (s[i] + s[i - 1]) / 2; } } return Math.min(.94, Math.max(.06, at)); }

  // ---- called by the hub
  async refresh(uid, a) { // a privacy, avatar, song or friendship change; or no longer welcome
    const p = this.person(uid); if (!p) return; this.peers.clear();
    if (a.error) { this.to(uid, { t: 'out', why: a.error }); for (const ws of this.ctx.getWebSockets(uid)) ws.close(4003, 'out'); return this.leave(uid); }
    const before = JSON.stringify(this.get('room')); this.put('room', a.room); this.sql.exec('UPDATE here SET info=? WHERE uid=?', JSON.stringify({ ...a.user, music: a.music }), uid);
    if (before !== JSON.stringify(a.room)) for (const o of this.people()) this.to(o.uid, this.snapshot(o.uid));
    const blocks = JSON.stringify(p.info.blocks) !== JSON.stringify(a.user.blocks);
    if (blocks) for (const o of this.people()) this.to(o.uid, this.snapshot(o.uid));
    else { const me = this.person(uid); this.cast(uid, o => ({ t: 'person', person: this.seen(me, o) }), true); }
  }
  async shut(why) { for (const p of this.people()) this.to(p.uid, { t: 'out', why }); for (const ws of this.ctx.getWebSockets()) { const { uid } = ws.deserializeAttachment() || {}; ws.serializeAttachment({ uid, gone: true }); ws.close(4003, 'closed'); } for (const p of this.people()) await this.hub().left(p.uid, this.get('room', {}).id); await this.wipe(); }
  async wipe() { this.sql.exec('DELETE FROM here'); this.sql.exec('DELETE FROM kv'); this.floors.clear(); this.waiting = []; await this.ctx.storage.deleteAlarm(); }

  // ---- the live connection
  async webSocketMessage(ws, raw) {
    const { uid, gone } = ws.deserializeAttachment() || {}; if (!uid || gone) return;
    if (raw instanceof ArrayBuffer) return this.relay(ws, uid, raw);
    if (typeof raw !== 'string' || raw.length > 4000) return ws.close(1009, 'too big');
    let m; try { m = JSON.parse(raw); } catch { return; } if (!m || typeof m !== 'object') return;
    let b = this.buckets.get(uid); if (!b) this.buckets.set(uid, b = { any: new Bucket(60, 12), say: new Bucket(6, .5) });
    const no = error => ws.send(JSON.stringify({ t: 'no', n: m.n, error }));
    if (!b.any.take()) return no('Slow down a little.');
    const me = this.person(uid); if (!me) return;
    const S = this.get('room', {}).settings || {}, boss = S.dj === 'all' || this.get('room', {}).owner === uid;
    switch (m.t) {
      case 'move': { const x = num(m.x, .03, .97, me.x); this.sql.exec('UPDATE here SET x=? WHERE uid=?', x, uid); return this.cast(uid, { t: 'move', id: uid, x }); }
      case 'act': { const act = word(m.act); if (act) { this.sql.exec('UPDATE here SET act=? WHERE uid=?', m.hold ? act : '', uid); this.cast(uid, { t: 'act', id: uid, act, with: word(m.with), hold: !!m.hold }); } return; }
      case 'job': { // a whole job acted out, step by step. Only names of moves and things are passed on
        const steps = jobSteps(m.steps); if (!steps.length) return; if (!b.say.take()) return no('One moment before the next action.'); return this.cast(uid, { t: 'job', id: uid, steps });
      }
      case 'ask': { // acting with, or as, someone else's character: its owner decides
        const to = this.aim(me, m.to), how = word(m.how), kind = m.kind === 'as' ? 'as' : 'with', steps = kind === 'as' ? jobSteps(m.steps) : [], p = word(m.p); if (!to || (kind === 'with' ? !how : !steps.length)) return no('They can’t do that right now.'); if (!b.say.take()) return no('One moment before the next action.');
        if (this.person(to).away) return no('They’re not here right now.'); const id = rid(8); for (const [k, v] of this.asks) if (v.till < Date.now() || v.from === uid && v.to === to) this.asks.delete(k); this.asks.set(id, { from: uid, to, how, p, kind, steps, till: Date.now() + 30000 });
        return this.to(to, { t: 'ask', id, from: uid, kind, how, p, steps });
      }
      case 'answer': { const a = this.asks.get(m.id); if (!a || a.to !== uid || a.till < Date.now()) return; this.asks.delete(m.id); if (!this.aim(me, a.from)) return; if (!m.yes) return this.to(a.from, { t: 'refused', by: uid }); if (a.kind === 'as') return this.cast(uid, { t: 'job', id: uid, steps: a.steps }, true);
        const both = [this.person(a.from), me]; for (const o of this.people()) if (both.every(p => !this.hidden(o, p))) this.to(o.uid, { t: 'pair', a: a.from, b: uid, how: a.how, p: a.p, at: Date.now() + 600 }); return; }
      case 'adult_request': {
        if (this.adultScene && this.adultScene.expires < Date.now()) this.stopAdultScene('The invitation expired.');
        if (this.adultScene) return no('An adult scene is already pending or active in this room.');
        if (m.adultConfirmed !== true || m.consent !== true) return no('You must explicitly self-confirm that you are 18 or older and consent to this scene.');
        const ids = [...new Set([uid, ...(Array.isArray(m.participants) ? m.participants.slice(0, 9).map(x => text(x, 24)) : [])])];
        const host = this.person(uid); if (ids.some(id => !id || !this.person(id) || this.person(id).away || (id !== uid && this.hidden(host, this.person(id))))) return no('Every selected participant must be present and mutually visible in this room.');
        const cap = Math.round(num(m.intensityMax, 0, 5, 2)), sceneId = rid(8);
        this.adultScene = { id: sceneId, host: uid, participants: ids, consents: { [uid]: { adultConfirmed: true, intensityMax: cap } }, active: false, expires: Date.now() + 60000 };
        for (const id of ids) if (id !== uid) this.to(id, { t: 'adult_invite', sceneId, from: uid, hostName: host.info.name, intensityMax: cap, expires: this.adultScene.expires });
        this.to(uid, { t: 'adult_pending', sceneId, participants: ids });
        return;
      }
      case 'adult_answer': {
        const scene = this.adultScene;
        if (!scene || scene.id !== text(m.sceneId, 24) || scene.active || scene.expires < Date.now() || !scene.participants.includes(uid)) return no('That adult-scene invitation has expired.');
        if (m.yes !== true || m.adultConfirmed !== true || m.consent !== true) { this.stopAdultScene('A participant declined or withdrew consent.'); return; }
        scene.consents[uid] = { adultConfirmed: true, intensityMax: Math.round(num(m.intensityMax, 0, 5, 0)) };
        const ready = scene.participants.filter(id => !!scene.consents[id]);
        for (const id of scene.participants) this.to(id, { t: 'adult_progress', sceneId: scene.id, host: scene.host, ready, total: scene.participants.length });
        return;
      }
      case 'adult_start': {
        const scene = this.adultScene;
        if (!scene || scene.id !== text(m.sceneId, 24) || scene.host !== uid || scene.expires < Date.now()) return no('The adult scene is not available to start.');
        if (scene.participants.some(id => !scene.consents[id])) return no('Every participant must accept and self-confirm adult status first.');
        scene.active = true;
        scene.intensityMax = Math.min(...scene.participants.map(id => scene.consents[id].intensityMax));
        for (const id of scene.participants) this.to(id, { t: 'adult_active', sceneId: scene.id, participants: scene.participants, intensityMax: scene.intensityMax });
        return;
      }
      case 'adult_choreo': {
        const scene = this.adultScene;
        if (!scene || !scene.active || scene.id !== text(m.sceneId, 24) || !scene.participants.includes(uid)) return no('There is no active adult scene for this choreography request.');
        const actId = text(m.actId, 40), ids = [...new Set(Array.isArray(m.participants) ? m.participants.slice(0, 2).map(x => text(x, 24)) : [])];
        if (actId !== 'partner_slow_dance' || ids.length !== 2 || !ids.includes(uid) || ids.some(id => !scene.participants.includes(id) || !scene.consents[id])) return no('Synchronized choreography requires exactly two currently consenting scene participants.');
        const at = Math.round(num(m.at, Date.now() + 300, Date.now() + 5000, Date.now() + 1200));
        for (const id of scene.participants) this.to(id, { t: 'adult_choreo', sceneId: scene.id, actId, participants: ids, at });
        return;
      }
      case 'adult_revoke': case 'adult_stop': {
        const scene = this.adultScene;
        if (scene && scene.participants.includes(uid)) this.stopAdultScene(m.t === 'adult_revoke' ? 'A participant withdrew consent.' : 'A participant stopped the scene.');
        return;
      }
      case 'feel': { const feel = { name: word(m.name), v: num(m.v, 0, 1, .5) }; if (feel.name) { this.sql.exec('UPDATE here SET feel=? WHERE uid=?', JSON.stringify(feel), uid); this.cast(uid, { t: 'feel', id: uid, ...feel }); } return; }
      case 'together': { const act = word(m.act); if (act) { this.run = 0; this.cast(uid, { t: 'together', by: uid, act, at: Date.now() + 700 }, true); } return; } // everyone at once
      case 'owner': { // something the person themself says
        const say = text(m.text, 400); if (!say) return; if (!b.say.take()) return no('One moment before the next line.');
        this.run = 0; this.quietTold = false; const to = this.aim(me, m.to), talk = this.talk(uid, to);
        return this.cast(uid, p => ({ t: 'say', from: uid, by: 'owner', to, talk, text: say, id: this.nextId(), heed: this.heeds(p, me) }), true);
      }
      case 'live': this.run = 0; if (!m.on) this.streams.delete(uid); return this.cast(uid, { t: 'live', id: uid, on: !!m.on });
      case 'want': return this.want(me, this.aim(me, m.to), m.n, S);
      case 'say': { // an avatar's own line; only while it holds the turn
        const f = [...this.floors].find(([, v]) => v.uid === uid); if (!f) return no('Not your turn.');
        const say = text(m.text, 600), [talk, v] = f; if (!say) return this.free(talk, uid);
        this.spoken.push(Date.now()); this.run++;
        this.cast(uid, p => ({ t: 'say', from: uid, by: 'avatar', to: v.to, talk, text: say, id: this.nextId(), heed: this.heeds(p, me) }), true);
        v.till = Date.now() + Math.min(TURN, 1500 + say.length * 75); v.said = true; return this.arm();
      }
      case 'done': { const f = [...this.floors].find(([, v]) => v.uid === uid); if (f) return this.free(f[0], uid); this.waiting = this.waiting.filter(w => w.uid !== uid); return; }
      case 'queue': { const s = song(m.song), q = this.get('queue', []); if (!s) return; if (q.length >= 50) return no('The queue is full.'); q.push({ id: rid(6), title: s.title, artist: s.artist, by: uid }); this.put('queue', q); this.cast(null, { t: 'queue', queue: q }); if (!this.get('now', null)) this.next(); return; }
      case 'unqueue': { const q = this.get('queue', []), i = q.findIndex(s => s.id === m.id); if (i < 0 || !(boss || q[i].by === uid)) return no('You can’t remove that one.'); q.splice(i, 1); this.put('queue', q); return this.cast(null, { t: 'queue', queue: q }); }
      case 'next': { // the first phone to report the end moves everyone on; later reports of the same song are ignored
        const now = this.get('now', null); if (m.after && (!now || now.id !== m.after)) return; if (!m.after && !boss) return no('Only the room’s owner can change songs.'); return this.next(); }
      case 'stop': if (!boss) return no('Only the room’s owner can change songs.'); this.put('now', null); return this.cast(null, { t: 'now', now: null, clock: Date.now() });
      case 'leave': ws.serializeAttachment({ uid, gone: true }); ws.close(1000, 'bye'); return this.leave(uid);
    }
  }
  stopAdultScene(reason = 'The scene stopped.') {
    const scene = this.adultScene; if (!scene) return;
    this.adultScene = null;
    for (const id of scene.participants) this.to(id, { t: 'adult_stopped', sceneId: scene.id, reason: text(reason, 120) });
  }
  /** Somebody's own voice and movements, live. Passed straight on, never kept. */
  relay(ws, uid, raw) {
    if (raw.byteLength > 4000 || raw.byteLength < 9) return ws.close(1009, 'too big'); const u = new Uint8Array(raw); if (u[0] !== 2) return;
    let b = this.streams.get(uid); if (!b) this.streams.set(uid, b = new Bucket(25, 10)); if (!b.take()) return; // about 8 a second are sent
    const now = Date.now(); let p = this.peers.get(uid); if (!p || now - p.at > 3000) { const all = this.people(), me = all.find(q => q.uid === uid); if (!me) return; const id = new TextEncoder().encode(uid); this.peers.set(uid, p = { at: now, id, to: all.filter(q => q.uid !== uid && !q.away && !this.hidden(me, q)).map(q => q.uid) }); }
    const o = new Uint8Array(1 + p.id.length + u.length); o[0] = p.id.length; o.set(p.id, 1); o.set(u, 1 + p.id.length); for (const to of p.to) for (const w of this.ctx.getWebSockets(to)) try { w.send(o); } catch { }
  }
  nextId() { return this.lineId || (this.lineId = rid(6), queueMicrotask(() => { this.lineId = null; }), this.lineId); }
  aim(me, to) { const p = typeof to === 'string' && this.person(to); return p && p.uid !== me.uid && !this.hidden(me, p) ? p.uid : ''; }
  talk(a, b) { return b ? [a, b].sort().join('~') : 'all'; }
  /** Whether p's avatar is allowed to answer `me`. */
  heeds(p, me) { return p.uid !== me.uid && allows(p.info.privacy.talk, p.info.friends.includes(me.uid), true); }

  // ---- turns: one voice at a time in each conversation, a few conversations at once, and a stop before AIs talk forever
  async want(me, to, n, S) {
    const no = (error, why) => this.to(me.uid, { t: 'no', n, error, why });
    if (!S.ai) return no('Avatars are quiet in this room.', 'off');
    if (to && !this.heeds(this.person(to), me)) return no('They’ve chosen not to talk.', 'closed');
    const now = Date.now(); this.spoken = this.spoken.filter(t => now - t < 60e3);
    if (this.run + this.floors.size >= S.run) { if (!this.quietTold) { this.quietTold = true; this.cast(null, { t: 'quiet', why: 'run' }); } return no('Waiting for a person to say or do something.', 'run'); }
    if (this.spoken.length + this.floors.size >= S.perMinute) return no('The room is talking enough for now.', 'pace');
    if ([...this.floors.values()].some(f => f.uid === me.uid)) return no('Already your turn.', 'yours');
    const talk = this.talk(me.uid, to), busy = this.floors.get(talk);
    if (busy || this.floors.size >= MAX_TALKS) { if (!this.waiting.some(w => w.uid === me.uid)) this.waiting.push({ uid: me.uid, to, n }); return; }
    this.floors.set(talk, { uid: me.uid, to, till: now + TURN }); this.cast(me.uid, { t: 'floor', talk, id: me.uid, to }); this.to(me.uid, { t: 'go', n, talk, to }); return this.arm();
  }
  async free(talk, uid) {
    const f = this.floors.get(talk); if (!f || f.uid !== uid) return; this.floors.delete(talk); this.cast(null, { t: 'floor', talk, id: '' });
    const w = this.waiting; this.waiting = []; for (const x of w) { const p = this.person(x.uid); if (p && !p.away) await this.want(p, x.to, x.n, this.get('room', {}).settings || {}); }
  }
  next() { const q = this.get('queue', []), s = q.shift() || null, now = s && { ...s, at: Date.now() + 4000 }; this.put('queue', q); this.put('now', now); this.cast(null, { t: 'now', now, queue: q, clock: Date.now() }); }

  // ---- leaving, dropped connections, and tidying
  async webSocketClose(ws) { await this.gap(ws); }
  async webSocketError(ws) { await this.gap(ws); }
  async gap(ws) { // a dropped connection keeps its place for a while, so a tunnel or a lift doesn't end the visit
    const { uid, gone } = ws.deserializeAttachment() || {}; if (!uid || gone) return; this.stopAdultScene('A participant disconnected; consent was withdrawn.'); ws.serializeAttachment({ uid, gone: true });
    if (!this.person(uid)) return; this.sql.exec('UPDATE here SET away=? WHERE uid=?', Date.now(), uid); this.cast(uid, { t: 'away', id: uid });
    for (const [talk, f] of [...this.floors]) if (f.uid === uid) await this.free(talk, uid);
    await this.arm();
  }
  async leave(uid) {
    this.stopAdultScene('A participant left the room; consent was withdrawn.');
    const me = this.person(uid); if (!me) return; this.peers.clear(); this.streams.delete(uid); this.cast(uid, { t: 'leave', id: uid }); this.sql.exec('DELETE FROM here WHERE uid=?', uid); this.buckets.delete(uid); this.waiting = this.waiting.filter(w => w.uid !== uid);
    for (const [talk, f] of [...this.floors]) if (f.uid === uid) await this.free(talk, uid);
    const id = this.get('room', {}).id; await this.hub().left(uid, id);
    if (!this.people().length) { const gone = await this.hub().emptied(id); if (gone) await this.wipe(); else { this.floors.clear(); this.put('now', null); await this.ctx.storage.deleteAlarm(); } }
  }
  /** One alarm, set for whatever is due first; none while the room is empty. */
  async arm() {
    const due = [...this.floors.values()].map(f => f.till), ps = this.people(); for (const p of ps) if (p.away) due.push(p.away + AWAY); if (ps.length) due.push(Date.now() + 120e3);
    if (due.length) await this.ctx.storage.setAlarm(Math.max(Date.now() + 50, Math.min(...due))); else await this.ctx.storage.deleteAlarm();
  }
  async alarm() {
    const now = Date.now(); for (const [talk, f] of [...this.floors]) if (f.till <= now) await this.free(talk, f.uid);
    for (const ws of this.ctx.getWebSockets()) { const { uid, gone } = ws.deserializeAttachment() || {}, seen = this.ctx.getWebSocketAutoResponseTimestamp(ws); if (!gone && seen && now - seen.getTime() > 100e3) { await this.gap(ws); try { ws.close(4002, 'silent'); } catch { } } }
    const live = new Set(this.ctx.getWebSockets().filter(w => !(w.deserializeAttachment() || {}).gone).map(w => (w.deserializeAttachment() || {}).uid));
    for (const p of this.people()) { if (!p.away && !live.has(p.uid)) this.sql.exec('UPDATE here SET away=? WHERE uid=?', now, p.uid); else if (p.away && now - p.away >= AWAY) await this.leave(p.uid); }
    await this.arm();
  }
}
