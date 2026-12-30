// The hub: who people are, who their friends are, who is around, and which rooms exist.
import { DurableObject } from 'cloudflare:workers';
import { json, rid, hash, text, avatar, song, privacy, pick, num, allows, Bucket, PRIVACY_DEFAULT } from './util.js';

const NAME = /^[a-z0-9_]{3,20}$/;
const ROOM_KINDS = ['private', 'friends', 'public'];

export class Hub extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.music = new Map(); this.rooms = new Map(); this.tvs = new Map(); // what is playing and where people are; rebuilt from the live connections
    this.buckets = new Map(); this.doors = new Map();
    this.sql.exec(`
      CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, name TEXT UNIQUE, secret TEXT UNIQUE, recovery TEXT, avatar TEXT, privacy TEXT, made INTEGER);
      CREATE TABLE IF NOT EXISTS links(a TEXT, b TEXT, kind TEXT, PRIMARY KEY(a,b));  -- kind: asked | friend | block
      CREATE INDEX IF NOT EXISTS links_b ON links(b);
      CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY, owner TEXT, title TEXT, kind TEXT, keep INTEGER, settings TEXT, made INTEGER, used INTEGER);
      CREATE TABLE IF NOT EXISTS invites(room TEXT, uid TEXT, PRIMARY KEY(room,uid));`);
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong'));
    for (const ws of ctx.getWebSockets()) { const a = ws.deserializeAttachment() || {}; if (a.music) this.music.set(a.uid, a.music); if (a.room) this.rooms.set(a.uid, a.room); if (a.room && a.tv) this.tvs.set(a.room, a.tv); }
  }
  one(q, ...v) { return this.sql.exec(q, ...v).toArray()[0]; }
  all(q, ...v) { return this.sql.exec(q, ...v).toArray(); }
  user(id) { const u = this.one('SELECT * FROM users WHERE id=?', id); return u && { ...u, avatar: JSON.parse(u.avatar), privacy: JSON.parse(u.privacy) }; }
  link(a, b) { return this.one('SELECT kind FROM links WHERE a=? AND b=?', a, b)?.kind; }
  friends(id) { return this.all("SELECT b FROM links WHERE a=? AND kind='friend'", id).map(r => r.b); }
  blocked(a, b) { return this.link(a, b) === 'block' || this.link(b, a) === 'block'; }
  sock(id) { return this.ctx.getWebSockets(id)[0]; }
  send(id, m) { for (const ws of this.ctx.getWebSockets(id)) try { ws.send(JSON.stringify(m)); } catch { } }

  // ---- accounts: no email and no password. The phone holds a long random secret; a recovery code moves the account to a new phone.
  door(ip) { let b = this.doors.get(ip); if (!b) { if (this.doors.size > 5000) this.doors.clear(); this.doors.set(ip, b = new Bucket(10, 1 / 60)); } return b.take(); }
  async signup(b, ip) {
    if (!this.door(ip)) return { error: 'Too many tries. Wait a few minutes.', status: 429 };
    const name = text(b.name, 40).toLowerCase();
    if (!NAME.test(name)) return { error: 'Use 3 to 20 letters, numbers or underscores.' };
    const id = rid(9), secret = rid(32), recovery = rid(15), s = await hash(secret), r = await hash(recovery);
    if (this.one('SELECT id FROM users WHERE name=?', name)) return { error: 'That name is taken.' };
    this.sql.exec('INSERT INTO users VALUES(?,?,?,?,?,?,?)', id, name, s, r, JSON.stringify(avatar(b.avatar)), JSON.stringify(PRIVACY_DEFAULT), Date.now());
    return { id, name, secret, recovery };
  }
  async recover(b, ip) {
    if (!this.door(ip)) return { error: 'Too many tries. Wait a few minutes.', status: 429 };
    const r = await hash(text(b.recovery, 60)), secret = rid(32), recovery = rid(15), s = await hash(secret), n = await hash(recovery);
    const u = this.one('SELECT id,name FROM users WHERE name=? AND recovery=?', text(b.name, 40).toLowerCase(), r);
    if (!u) return { error: 'That name and recovery code don’t match.' };
    this.sql.exec('UPDATE users SET secret=?, recovery=? WHERE id=?', s, n, u.id);
    for (const ws of this.ctx.getWebSockets(u.id)) ws.close(4001, 'signed in elsewhere');
    return { ...u, secret, recovery };
  }
  async who(secret) { return secret ? this.one('SELECT id FROM users WHERE secret=?', await hash(secret))?.id : null; }

  // ---- what others may see
  card(id, viewer, sameRoom = false) {
    const u = this.user(id); if (!u) return null;
    const fr = this.link(viewer, id) === 'friend', mine = id === viewer;
    return { id, name: u.name, ...(mine || allows(u.privacy.avatar, fr, sameRoom) ? { avatar: u.avatar } : {}) };
  }
  presence(id, viewer) {
    const u = this.user(id), fr = this.link(viewer, id) === 'friend'; if (!u || !fr) return null;
    const on = !!this.sock(id), room = this.rooms.get(id), r = on && room && this.room(room);
    return { id, on, ...(on && allows(u.privacy.music, true, false) ? { music: this.music.get(id) || null } : {}), ...(r && !this.may(viewer, r) ? { room: { id: r.id, title: r.title } } : {}) };
  }
  tell(id) { for (const f of this.friends(id)) if (this.sock(f)) this.send(f, { t: 'presence', ...this.presence(id, f) }); }
  state(id) {
    const u = this.user(id), of = (kind, col, other) => this.all(`SELECT ${other} x FROM links WHERE ${col}=? AND kind=?`, id, kind).map(r => r.x);
    return {
      me: { id, name: u.name, avatar: u.avatar, privacy: u.privacy },
      friends: this.friends(id).map(f => ({ ...this.card(f, id), ...this.presence(f, id) })),
      asks: of('asked', 'b', 'a').map(x => this.card(x, id)), asked: of('asked', 'a', 'b').map(x => this.card(x, id)),
      blocked: of('block', 'a', 'b').map(x => ({ id: x, name: this.user(x)?.name })), rooms: this.list(id),
    };
  }

  // ---- rooms
  room(id) { const r = this.one('SELECT * FROM rooms WHERE id=?', id); return r && { ...r, settings: JSON.parse(r.settings) }; }
  may(uid, r) { // '' when allowed, otherwise the reason
    if (uid === r.owner) return '';
    if (this.blocked(uid, r.owner)) return 'You can’t join this room.';
    if (r.kind === 'public' || this.one('SELECT 1 FROM invites WHERE room=? AND uid=?', r.id, uid)) return '';
    if (r.kind === 'friends' && this.link(uid, r.owner) === 'friend') return '';
    return r.kind === 'friends' ? 'This room is for friends of its owner.' : 'This room is invitation only.';
  }
  settings(v, was = { place: 'lounge', ai: true, perMinute: 12, run: 16, dj: 'all', max: 6 }) {
    v = v || {};
    return { place: pick(v.place, ['lounge', 'club', 'park', 'beach', 'rooftop'], was.place), ai: typeof v.ai === 'boolean' ? v.ai : was.ai, perMinute: Math.round(num(v.perMinute, 1, 30, was.perMinute)), run: Math.round(num(v.run, 2, 60, was.run)), dj: pick(v.dj, ['all', 'owner'], was.dj), max: Math.round(num(v.max, 2, 8, was.max)) };
  }
  inside(room) { return [...this.rooms].filter(([u, r]) => r === room && this.sock(u)).map(([u]) => u); }
  list(uid) {
    return this.all("SELECT * FROM rooms WHERE owner=?1 OR kind='public' OR id IN (SELECT room FROM invites WHERE uid=?1) OR (kind='friends' AND owner IN (SELECT b FROM links WHERE a=?1 AND kind='friend')) ORDER BY used DESC LIMIT 60", uid)
      .filter(r => !this.may(uid, r)).map(r => ({ id: r.id, title: r.title, kind: r.kind, keep: !!r.keep, mine: r.owner === uid, owner: this.user(r.owner)?.name, here: this.inside(r.id).length, ...this.show(uid, r.id), settings: JSON.parse(r.settings) }));
  }
  /** what is on a room's TV, and which of your friends are there watching it */
  show(uid, id) { const tv = this.tvs.get(id), f = tv && this.friends(uid), pals = tv ? this.inside(id).filter(u => f.includes(u) && this.user(u).privacy.music !== 'nobody').map(u => { const c = this.card(u, uid); return (c.avatar || {}).name || c.name; }) : []; return pals.length ? { tv: { svc: tv.svc, title: tv.title }, pals } : {}; }
  watching(id, tv) { if (tv) this.tvs.set(id, tv); else this.tvs.delete(id); for (const u of this.inside(id)) this.mark(u, { tv: tv || undefined }); }
  /** Asked by the front door and by the room itself. */
  admit(uid, id) {
    const r = this.room(id); if (!r) return { error: 'That room is gone.' };
    const no = this.may(uid, r); if (no) return { error: no };
    const u = this.user(uid);
    return { user: { id: uid, name: u.name, avatar: u.avatar, privacy: u.privacy, friends: this.friends(uid), blocks: this.all("SELECT b x FROM links WHERE a=?1 AND kind='block' UNION SELECT a x FROM links WHERE b=?1 AND kind='block'", uid).map(r => r.x) }, room: { id, owner: r.owner, title: r.title, kind: r.kind, settings: r.settings }, music: this.music.get(uid) || null };
  }
  entered(uid, id) { this.rooms.set(uid, id); this.mark(uid, { room: id, tv: this.tvs.get(id) }); this.sql.exec('UPDATE rooms SET used=? WHERE id=?', Date.now(), id); this.tell(uid); }
  left(uid, id) {
    if (this.rooms.get(uid) === id) { this.rooms.delete(uid); this.mark(uid, { room: undefined, tv: undefined }); this.tell(uid); }
  }
  /** A room with no one left in it: a temporary one is removed. */
  emptied(id) { this.tvs.delete(id); const r = this.room(id); if (r && !r.keep) { this.dropRoom(id); return true; } return false; }
  dropRoom(id) { this.sql.exec('DELETE FROM rooms WHERE id=?', id); this.sql.exec('DELETE FROM invites WHERE room=?', id); }
  mark(uid, v) { for (const ws of this.ctx.getWebSockets(uid)) ws.serializeAttachment({ ...(ws.deserializeAttachment() || {}), ...v }); }
  /** Something about this person changed: the room they are in should know too. */
  async nudge(uid) { const id = this.rooms.get(uid); if (id) await this.env.ROOM.get(this.env.ROOM.idFromName(id)).refresh(uid, this.admit(uid, id)); }

  // ---- the live connection
  async fetch(req) {
    const uid = req.headers.get('x-uid'), [client, server] = Object.values(new WebSocketPair());
    for (const old of this.ctx.getWebSockets(uid)) { old.serializeAttachment({ uid, gone: true }); try { old.send('{"t":"moved"}'); old.close(4000, 'opened again'); } catch { } }
    this.ctx.acceptWebSocket(server, [uid]); server.serializeAttachment({ uid, room: this.rooms.get(uid) });
    server.send(JSON.stringify({ t: 'hello', ...this.state(uid) })); this.tell(uid);
    return new Response(null, { status: 101, webSocket: client, headers: { 'sec-websocket-protocol': 'f2f' } });
  }
  async webSocketMessage(ws, raw) {
    const { uid, gone } = ws.deserializeAttachment() || {}; if (!uid || gone) return;
    if (typeof raw !== 'string' || raw.length > 6000) return ws.close(1009, 'too big');
    let b = this.buckets.get(uid); if (!b) this.buckets.set(uid, b = new Bucket(40, 4));
    let m; try { m = JSON.parse(raw); } catch { return; } if (!m || typeof m !== 'object') return;
    const reply = r => ws.send(JSON.stringify({ t: r && r.error ? 'no' : 'ok', n: m.n, ...r }));
    if (!b.take()) return reply({ error: 'Slow down a little.' });
    const f = Object.hasOwn(ACTS, m.t) && ACTS[m.t]; if (!f) return reply({ error: 'unknown' });
    try { reply(await f.call(this, uid, m) || {}); } catch (e) { console.error(m.t, e); reply({ error: 'That didn’t work.' }); }
  }
  webSocketClose(ws) { this.drop(ws); }
  webSocketError(ws) { this.drop(ws); }
  drop(ws) {
    const { uid, gone } = ws.deserializeAttachment() || {}; if (!uid || gone) return;
    ws.serializeAttachment({ uid, gone: true });
    if (this.ctx.getWebSockets(uid).some(w => w !== ws && !(w.deserializeAttachment() || {}).gone)) return;
    this.music.delete(uid); this.buckets.delete(uid);
    for (const f of this.friends(uid)) this.send(f, { t: 'presence', id: uid, on: false });
  }
}

// Everything a signed-in phone can ask for.
const ACTS = {
  state(uid) { return this.state(uid); },
  find(uid, m) {
    const q = text(m.q, 20).toLowerCase(); if (q.length < 2) return { found: [] };
    return { found: this.all("SELECT id,privacy FROM users WHERE name LIKE ? ESCAPE '\\' AND id<>? ORDER BY length(name) LIMIT 30", q.replace(/[\\%_]/g, c => '\\' + c) + '%', uid).filter(u => JSON.parse(u.privacy).find === 'yes' && !this.blocked(uid, u.id)).slice(0, 12).map(u => ({ ...this.card(u.id, uid), link: this.link(uid, u.id) || '' })) };
  },
  add(uid, m) { // by id from a search, or by exact name (which works even for people who hide from search)
    const o = m.id ? this.user(text(m.id, 20)) : (r => r && this.user(r.id))(this.one('SELECT id FROM users WHERE name=?', text(m.name, 20).toLowerCase()));
    if (!o || o.id === uid || this.blocked(uid, o.id)) return { error: 'No one by that name.' };
    if (this.link(uid, o.id) === 'friend') return { already: true };
    if (this.link(o.id, uid) === 'asked') return ACTS.accept.call(this, uid, { id: o.id });
    if (this.all("SELECT 1 FROM links WHERE a=? AND kind='asked'", uid).length >= 100) return { error: 'You have too many requests waiting.' };
    this.sql.exec("INSERT OR REPLACE INTO links VALUES(?,?,'asked')", uid, o.id); this.send(o.id, { t: 'ask', from: this.card(uid, o.id) });
    return { asked: this.card(o.id, uid) };
  },
  async accept(uid, m) {
    const id = text(m.id, 20); if (this.link(id, uid) !== 'asked') return { error: 'That request is gone.' };
    this.sql.exec("INSERT OR REPLACE INTO links VALUES(?1,?2,'friend'),(?2,?1,'friend')", uid, id);
    this.send(id, { t: 'friend', friend: { ...this.card(uid, id), ...this.presence(uid, id) } });
    await this.nudge(uid); await this.nudge(id); // they may already share a room
    return { friend: { ...this.card(id, uid), ...this.presence(id, uid) } };
  },
  async unfriend(uid, m) { // also refuses or takes back a request
    const id = text(m.id, 20); this.sql.exec("DELETE FROM links WHERE kind<>'block' AND ((a=?1 AND b=?2) OR (a=?2 AND b=?1))", uid, id);
    this.send(id, { t: 'unfriend', id: uid }); await this.nudge(uid); await this.nudge(id); return { gone: id };
  },
  async block(uid, m) {
    const id = text(m.id, 20); if (!this.user(id) || id === uid) return { error: 'No one by that name.' };
    this.sql.exec('DELETE FROM links WHERE a=? AND b=? AND kind<>\'block\'', id, uid); this.sql.exec("INSERT OR REPLACE INTO links VALUES(?,?,'block')", uid, id);
    this.send(id, { t: 'unfriend', id: uid }); await this.nudge(uid); await this.nudge(id); return { gone: id };
  },
  async unblock(uid, m) { this.sql.exec("DELETE FROM links WHERE a=? AND b=? AND kind='block'", uid, text(m.id, 20)); await this.nudge(uid); return {}; },
  async avatar(uid, m) { this.sql.exec('UPDATE users SET avatar=? WHERE id=?', JSON.stringify(avatar(m.avatar)), uid); await this.nudge(uid); return {}; },
  async privacy(uid, m) { const p = privacy(m.privacy, this.user(uid).privacy); this.sql.exec('UPDATE users SET privacy=? WHERE id=?', JSON.stringify(p), uid); this.tell(uid); await this.nudge(uid); return { privacy: p }; },
  async music(uid, m) {
    const s = song(m.music); if (JSON.stringify(s) === JSON.stringify(this.music.get(uid) || null)) return {};
    if (s) this.music.set(uid, s); else this.music.delete(uid);
    this.mark(uid, { music: s }); if (this.user(uid).privacy.music !== 'nobody') { this.tell(uid); } await this.nudge(uid); return {};
  },
  make(uid, m) {
    if (this.all('SELECT 1 FROM rooms WHERE owner=?', uid).length >= 20) return { error: 'You already have 20 rooms. Remove one first.' };
    const id = rid(9), now = Date.now(); this.sql.exec('INSERT INTO rooms VALUES(?,?,?,?,?,?,?,?)', id, uid, text(m.title, 40) || 'My room', pick(m.kind, ROOM_KINDS, 'friends'), m.keep ? 1 : 0, JSON.stringify(this.settings(m.settings)), now, now);
    return { room: this.list(uid).find(r => r.id === id) };
  },
  async change(uid, m) {
    const r = this.room(text(m.room, 24)); if (!r || r.owner !== uid) return { error: 'Only the owner can change a room.' };
    this.sql.exec('UPDATE rooms SET title=?,kind=?,keep=?,settings=? WHERE id=?', text(m.title, 40) || r.title, pick(m.kind, ROOM_KINDS, r.kind), typeof m.keep === 'boolean' ? +m.keep : r.keep, JSON.stringify(this.settings(m.settings, r.settings)), r.id);
    for (const u of this.inside(r.id)) await this.nudge(u); return { room: this.list(uid).find(x => x.id === r.id) };
  },
  async remove(uid, m) {
    const r = this.room(text(m.room, 24)); if (!r || r.owner !== uid) return { error: 'Only the owner can remove a room.' };
    this.dropRoom(r.id); await this.env.ROOM.get(this.env.ROOM.idFromName(r.id)).shut('The owner closed this room.'); return { gone: r.id };
  },
  invite(uid, m) {
    const r = this.room(text(m.room, 24)), to = text(m.to, 20); if (!r || this.may(uid, r)) return { error: 'You can’t invite people to that room.' };
    if (r.kind === 'private' && r.owner !== uid) return { error: 'Only the owner can invite people to a private room.' };
    if (this.link(uid, to) !== 'friend') return { error: 'You can only invite friends.' };
    this.sql.exec('INSERT OR IGNORE INTO invites VALUES(?,?)', r.id, to);
    if (this.sock(to)) this.send(to, { t: 'invite', from: this.card(uid, to), room: { id: r.id, title: r.title } });
    return { sent: !!this.sock(to) };
  },
  rooms(uid) { return { rooms: this.list(uid) }; },
  async forget(uid, m) { // deletes the account and everything stored about it
    if (m.sure !== this.user(uid).name) return { error: 'Type your name to confirm.' };
    for (const r of this.all('SELECT id FROM rooms WHERE owner=?', uid)) await ACTS.remove.call(this, uid, { room: r.id });
    for (const f of this.friends(uid)) this.send(f, { t: 'unfriend', id: uid });
    const at = this.rooms.get(uid); if (at) await this.env.ROOM.get(this.env.ROOM.idFromName(at)).refresh(uid, { error: 'gone' });
    this.sql.exec('DELETE FROM links WHERE a=?1 OR b=?1', uid); this.sql.exec('DELETE FROM invites WHERE uid=?', uid); this.sql.exec('DELETE FROM users WHERE id=?', uid); this.music.delete(uid);
    return { forgotten: true };
  },
};
