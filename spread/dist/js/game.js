'use strict';
// SPREAD rebuild: rules of the world. Works on any level (Story or a generated Outbreak run).
const G = {
  mode: 'menu', paused: false, time: 0, mtime: 0, hosts: [], npcs: [], corpses: [], particles: [], decals: [], fx: [],
  flags: {}, intro: null, ending: null, cam: { x: 520, y: -150, zoom: 1, shake: 0 }, alarm: 0, over: 0, notice: '',
  checkpoint: null, input: {}, stats: null, hist: [], lastDir: 1
};

const X = () => LV.exp;
const ableBody = h => h.alive && !h.dying && !h.held && h.twitch <= 0 && h.stagger <= 0 && !h.mag && !h.fly;
const isControl = h => ableBody(h) && !h.job && !h.latched;   // a host with its own job (set while paused) is not steered
const living = () => G.hosts.filter(h => h.alive && !h.dying);
// zoomed in: only the hosts on screen. Split up ("own jobs"): only the host you have; the rest do their jobs or wait.
const controllable = () => {
  const c = G.hosts.filter(h => isControl(h) && !h.outView);
  if (G.squad !== 'solo') return c;
  if (G.leader && c.includes(G.leader)) return [G.leader];
  if (G.leader && G.leader.alive && !G.leader.dying && G.leader.job) return [];
  G.leader = c.slice().sort((a, b) => Math.abs(a.x - G.cam.x) - Math.abs(b.x - G.cam.x))[0] || null;
  return G.leader ? [G.leader] : [];
};
const squadPool = () => G.hosts.filter(h => h.alive && !h.dying && !(h.held && h.task));   // who you can switch to when split up
const barrier = id => LV.barriers.find(b => b.id === id);
const panOf = x => clamp((x - G.cam.x) / 650, -1, 1);
const isMetal = h => X().magnetAll || h.type === 'worker' || h.type === 'guard' || !!h.armor;
const weightOf = h => (h.weight || 1) * (h.armHurt ? .6 : 1) * (h.crawl ? .5 : 1);   // a hurt arm pushes and lifts less
function walled(a, b) { const lo = Math.min(a, b), hi = Math.max(a, b); return LV.barriers.some(B => B.open < .5 && B.x > lo && B.x < hi); }
function inPool(x) { return !!poolAt(x); }
// ---------- awareness: staff only react to what they can see ----------
// 1 = in plain view (in front, in range, nothing in the way), .6 = close enough to hear behind them, 0 = unseen
function sees(n, x, y = n.y) {
  if (!n.alive || n.type === 'specimen' || n.state === 'out') return 0;
  const d = Math.abs(x - n.x); if (d > 470 || Math.abs(y - n.y) > 170 || walled(n.x, x)) return 0;
  if (d < 70) return .6 + .4 * (sgn(x - n.x) === n.face);
  return sgn(x - n.x) === n.face ? 1 - Math.max(0, d - 300) / 340 : 0;
}
// something suspicious happened at x: everyone who can see it gets more suspicious
function witness(x, amount, y) { for (const o of G.npcs) { const s = sees(o, x, y); if (s > 0) o.scared = Math.max(o.scared, Math.min(1.4, o.scared + amount * s)); } }
function feetWet(h) { const p = poolAt(h.x); return !!p && h.y > p.water + 4; }
function headUnder(h) { const p = poolAt(h.x); return !!p && h.y - 80 * h.H > p.water; }
function zoneAt(x, kind) { for (const z of LV.zones) if (z.kind === kind && x > z.x0 && x < z.x1 && (z.life === undefined || z.life > 0)) return z; return null; }
function stat(kind) { if (G.stats) G.stats.deaths[kind] = (G.stats.deaths[kind] || 0) + 1; }
const TASK_LISTS = { plate: () => LV.plates, valve: () => LV.valves, scale: () => LV.scales };

// ---------- setup ----------
function newWorld(level) {
  LV = level || buildStory(); WORLD.right = LV.mode === 'outbreak' ? 9e6 : LV.right || 7660; uid = 0; G.depth = 1; G.proj = []; G.drops = []; G.later = []; G.dark = []; G.cards = {}; G.keys = 0; G.badge = 0; G.reachBoost = 0; G.flash = 0; G.fade = 0;
  LV.props = LV.props || []; LV.devices = LV.devices || []; LV.annexes = LV.annexes || [];
  G.hosts = []; G.corpses = []; G.particles = []; G.decals = []; G.fx = []; G.hist = []; G.entries = []; G.squad = 'all';
  G.flags = { saved: {} }; G.leader = null; G.walkTo = null; G.will = null; G.willMove = 0; G.clickHold = 0; G.alarm = 0; G.over = 0; G.ending = null; G.lastDir = 1;
  G.stats = { infected: 0, deaths: {}, start: G.time, mode: LV.mode, seed: LV.seed, smashed: 0, launched: 0, magnets: 0 };
  G.npcs = LV.npcs.map(s => makeNpc(s));
  G.intro = { t: 0, px: LV.dish - 6, py: -52, leap: null, done: false };
  G.cam = { x: LV.dish + 40, y: -150, zoom: 1.05, shake: 0 };
}
function makeNpc(s) {
  if (CRITTERS[s.type]) { const c = makeCritter(s.type, s.x, s.extra || {}); if (s.extra && s.extra.perch) { c.perch = true; } return c; }
  const h = makeHuman(s.type, s.x, { state: s.state, face: s.face, extra: s.extra });
  if (X().size !== 1) { h.H *= X().size; h.W *= X().size; }
  if (s.armor || (X().armor && (s.type === 'worker' || s.type === 'tech') && s.state !== 'walkin' && hash(s.x * .37 + LV.seed) < X().armor)) h.armor = true;
  if (s.type === 'specimen') { h.H = 1.32; h.W = 1.5; h.weight = 3; }
  return h;
}

// ---------- checkpoints ----------
const KEEP = ['id', 'type', 'x', 'y', 'face', 'infected', 'held', 'H', 'W', 'hair', 'glasses', 'state', 'home', 'target', 'hits', 'limp', 'armHurt', 'crawl', 'armor', 'weight', 'post', 'rebel', 'order', 'gear', 'suitOff', 'need', 'access', 'scanner', 'wary'];
function pack(h) {
  const o = {}; for (const k of KEEP) if (h[k] !== undefined) o[k] = h[k];
  if (h.task && TASK_LISTS[h.task.kind]) o.task = { k: h.task.kind, i: TASK_LISTS[h.task.kind]().indexOf(h.task) };
  return o;
}
function unpack(o) {
  const h = makeHuman(o.type, o.x); const t = o.task; delete o.task; Object.assign(h, o);
  h.task = t && t.i >= 0 ? TASK_LISTS[t.k]()[t.i] : null;
  h.vx = h.vy = 0; h.ground = true; h.twitch = 0; h.wet = 0; h.disc = 0; h.stagger = 0; h.an = null; h.mag = false; h.fly = false; h.mist = 0; h.acid = 0;
  return h;
}
function deviceState() {
  return {
    barriers: LV.barriers.filter(b => b.locked).map(b => b.id), pools: LV.pools.map(p => p.water), tanks: LV.tanks.map(t => [t.hp, t.burst ? 1 : 0]),
    elevators: LV.elevators.map(e => e.done ? 1 : 0), posts: LV.posts.map(p => p.cleared ? 1 : 0), pickups: LV.pickups.map(p => [p.x, p.gear, p.taken ? 1 : 0]), zones: LV.zones.filter(z => z.life === undefined).map(z => [z.kind, z.x0, z.x1])
  };
}
function save(tag) {
  if (G.flags.saved[tag]) return; G.flags.saved[tag] = true;
  G.checkpoint = {
    tag, mode: LV.mode, seed: LV.seed, hosts: living().filter(h => !h.mag && !h.fly).map(pack), npcs: G.npcs.filter(n => n.alive && !n.infected && !n.mag && !n.fly).map(pack),
    dev: deviceState(), flags: JSON.parse(JSON.stringify(G.flags)), alarm: G.alarm, decals: G.decals.slice(-120), stats: JSON.parse(JSON.stringify(G.stats))
  };
  // only Story progress is kept between visits; an Outbreak run lives and dies in one sitting
  if (LV.mode === 'story') try { localStorage.setItem(SAVE_KEY, JSON.stringify(G.checkpoint)); } catch (e) {}
}
function storySave() { try { const c = JSON.parse(localStorage.getItem(SAVE_KEY) || 'null'); return c && c.mode === 'story' && c.dev ? c : null; } catch (e) { return null; } }
function levelFor(mode, seed) { return mode === 'outbreak' ? buildOutbreak(seed) : buildStory(); }
function restore(c = G.checkpoint) {
  if (!c) { const m = LV ? LV.mode : 'story', s = LV ? LV.seed : 0, st = G.stats; newWorld(levelFor(m, s)); if (st) { G.stats.deaths = st.deaths; G.stats.restarts = (st.restarts || 0) + 1; } return; }
  G.checkpoint = c;
  newWorld(levelFor(c.mode, c.seed));
  G.intro.done = true;
  G.hosts = c.hosts.map(o => unpack(Object.assign({}, o))); G.npcs = c.npcs.map(o => unpack(Object.assign({}, o)));
  const d = c.dev;
  for (const id of d.barriers) { const b = barrier(id); if (b) { b.locked = true; b.open = 1; } }
  d.pools.forEach((w, i) => { if (LV.pools[i]) LV.pools[i].water = w; });
  d.tanks.forEach(([hp, burst], i) => { const t = LV.tanks[i]; if (t) { t.hp = hp; t.burst = !!burst; } });
  d.elevators.forEach((done, i) => { const e = LV.elevators[i]; if (e && done) { e.done = true; e.t = 99; e.spawned = true; } });
  d.posts.forEach((cl, i) => { if (LV.posts[i] && cl) LV.posts[i].cleared = true; });
  if (d.pickups) LV.pickups = d.pickups.map(([x, gear, taken]) => ({ x, gear, taken: !!taken }));
  for (const [kind, x0, x1] of d.zones) if (!LV.zones.some(z => z.kind === kind && z.x0 === x0)) LV.zones.push({ kind, x0, x1 });
  G.flags = JSON.parse(JSON.stringify(c.flags)); G.alarm = c.alarm; G.decals = (c.decals || []).slice();
  if (c.stats) { G.stats = JSON.parse(JSON.stringify(c.stats)); G.stats.restarts = (G.stats.restarts || 0) + 1; }
  uid = Math.max(0, ...G.hosts.map(h => h.id), ...G.npcs.map(h => h.id));
  const xs = G.hosts.map(h => h.x); G.cam.x = xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 500; G.cam.zoom = 1;
}

// ---------- infection ----------
function infectable(n) { return n.alive && !n.infected && (n.type !== 'guard' || n.suitOff) && !n.armor && n.state !== 'retreat'; }
function infect(n, src) {
  if (!n.alive || n.infected || (n.type === 'guard' && !n.suitOff) || n.armor) return;
  if (TUNE.hostSize !== 1 && !n.grown) { n.H *= TUNE.hostSize; n.W *= TUNE.hostSize; n.grown = true; }
  // armed people let go of their weapons as they turn: the hive does not use guns, but someone else can pick them up
  if (n.type === 'guard' && !isCritter(n)) { const w = n.soldier ? 'pistol' : n.flamer ? 'torch' : pickFrom(['baton', 'taser']); LV.pickups.push({ x: Math.round(n.x + (n.face || 1) * 16), gear: w, dropT: G.time }); n.gearDropped = w; }
  if (G.mode === 'play' && Math.abs(n.x - G.cam.x) < 900) Input.rumble(.25, .55, 140);
  n.infected = true; n.state = 'host'; n.twitch = 1.15; n.held = false; n.vx = 0; n.disc = 0; n.order = G.stats.infected++;
  if (X().rebel && n.order === 2) n.rebel = true;
  G.npcs = G.npcs.filter(p => p !== n); G.hosts.push(n);
  const J = pose(n, G.time);
  // the way in decides what it looks like: a person bleeds at the neck as it takes them; an animal just twitches;
  // a rat's bite is a nip at the ankle, not a fountain
  if (isCritter(n)) {}
  else if (src && isCritter(src)) spray(n.x + sgn(src.x - n.x) * 4, n.y - 8, 3, 0, false, .3);
  else spray(J.neck[0], J.neck[1], 18, 0, false);
  if (src) G.fx.push({ kind: 'tendril', a: src, b: n, t: 0 });
  Sound.fx.infect(panOf(n.x));
  witness(n.x, 1.2, n.y);   // seeing someone get infected gives the hive away
}
function spray(x, y, count, dir, transfer, power = 1) {
  if (transfer) count = Math.round(count * X().spray);
  for (let i = 0; i < count; i++) {
    const vx = dir ? dir * rand(140, 440) * power : rand(-90, 90) * power, vy = rand(-420, -110) * (dir ? power : .6 * power);
    G.particles.push({ x: x + rand(-4, 4), y: y + rand(-4, 4), vx, vy, size: rand(1.2, 3.6), life: rand(1.4, 2.6), transfer, kind: 'blood' });
  }
}
function chunks(x, y, count, dir) { for (let i = 0; i < count; i++) G.particles.push({ x, y, vx: dir * rand(60, 300) + rand(-60, 60), vy: rand(-380, -120), size: rand(2.5, 5), life: rand(2, 3.5), kind: 'chunk', rot: rand(0, 6), spin: rand(-12, 12) }); }

// ---------- deaths ----------
const SLOW_DEATHS = { disconnect: 1.7, drown: 1.3, fire: 1.1, mist: 1.2, acid: 1.4 };
function kill(h, kind, o = {}) {
  if (!h.alive || h.dying) return;
  h.held = false; h.task = null; h.lifting = false;
  if (h.infected) stat(kind);
  if (SLOW_DEATHS[kind]) {
    h.dying = { kind, t: 0, dur: SLOW_DEATHS[kind] };
    if (kind === 'fire') { h.burnt = .2; Sound.fx.burn(panOf(h.x)); }
    if (kind === 'acid') { h.burnt = .1; Sound.fx.burn(panOf(h.x)); }
    return;
  }
  if (kind === 'grinder') { h.dying = { kind, t: 0, dur: 1.15, x0: h.x, g: o.g }; return; }
  const J = pose(h, G.time);
  toRagdoll(h, J, o.vx ?? h.vx, o.vy ?? -60, { spin: o.spin });
  if (kind === 'crush') { spray(h.x, h.y - 60, 60, sgn(rand(-1, 1)), true, .8); spray(h.x, h.y - 60, 30, 0, false); G.cam.shake = 10; Sound.fx.splat(panOf(h.x)); }
}
function toRagdoll(h, J, vx, vy, o = {}) {
  const wasHost = h.infected;
  h.alive = false; h.dying = null;
  if (isCritter(h)) { spray(h.x, h.y - 6, 14, 0, h.infected, .5); chunks(h.x, h.y - 6, 2, 1); G.hosts = G.hosts.filter(x => x !== h); G.npcs = G.npcs.filter(x => x !== h); if (G.leader === h) G.leader = null; return; }
  dropBadge(h);
  const rd = makeRagdoll(h, J, vx, vy, { burnt: h.burnt, spin: o.spin });
  G.corpses.push(rd); if (G.corpses.length > 50) G.corpses.shift();
  G.hosts = G.hosts.filter(x => x !== h); G.npcs = G.npcs.filter(x => x !== h);
  Sound.fx.collapse(panOf(h.x), inPool(h.x));
  if (wasHost && G.mode === 'play') Input.rumble(.7, .5, 220);
  if (X().explode && wasHost) burstHost(h.x, h.y - 50);
}
function burstHost(x, y) {
  G.cam.shake = 14; Sound.fx.boom(panOf(x)); spray(x, y, 35, 0, true, .9); chunks(x, y, 8, 1); chunks(x, y, 8, -1);
  for (let i = 0; i < 14; i++) G.particles.push({ x, y, vx: rand(-200, 200), vy: rand(-300, -60), size: rand(8, 16), life: rand(.3, .6), kind: 'flame' });
  for (const h of [...G.hosts, ...G.npcs]) { const d = Math.abs(h.x - x); if (d < 90 && h.alive && !h.dying) { h.vx = sgn(h.x - x || 1) * (520 - d * 2); h.vy = -420 + d; h.ground = false; h.stagger = .7; h.fly = true; } }
  for (const r of G.corpses) { const d = Math.abs(r.pts.hip.x - x); if (d < 180) { r.frozen = false; r.still = 0; for (const k of RD_KEYS) { r.pts[k].px -= sgn(r.pts[k].x - x || 1) * (9 - d * .04); r.pts[k].py += 7; } } }
  for (const t of LV.tanks) if (!t.burst && Math.abs(t.x - x) < 120) { t.hp = 1; smashTank(t, null); }
}
function stepDying(h, dt) {
  const d = h.dying; d.t += dt;
  if (d.kind === 'grinder') {
    const gr = d.g, gx = gr.x - 34, dir = gr.dir || 1;
    if (d.t < .55) { h.x = lerp(d.x0, gx, smooth(d.t / .55)); h.face = sgn(gx - d.x0) || 1; h.vx = (gx - d.x0) / .55; }
    else if (d.t < 1.0) { const k = smooth((d.t - .55) / .45); h.x = lerp(gx, gr.x - 4, k); h.y = lerp(0, -168, k); h.ground = false; h.vy = -50; }
    if (d.t >= d.dur) {
      h.alive = false; G.hosts = G.hosts.filter(x => x !== h);
      spray(gr.x + 12, -226, 170, dir, 2, 1);   // the grinder's fountain is strong: whoever it soaks turns, a moment later spray(gr.x, -220, 40, -dir, false, .5); spray(gr.x, -200, 30, 0, false);
      chunks(gr.x + 10, -220, 14, dir);
      G.cam.shake = 16; gr.run = 3; Sound.fx.grinder(panOf(gr.x));
      witness(gr.x, 1.3);
      if (X().explode) burstHost(gr.x, -200);
    }
    return;
  }
  h.vx = lerp(h.vx, d.kind === 'fire' ? h.face * 70 : 0, dt * 3);
  if (d.kind === 'fire' && Math.random() < .6) G.particles.push({ x: h.x + rand(-8, 8), y: h.y - rand(10, 90), vx: rand(-20, 20), vy: rand(-120, -60), size: rand(2, 5), life: rand(.4, .9), kind: 'flame' });
  if ((d.kind === 'acid' || d.kind === 'mist') && Math.random() < .4) G.particles.push({ x: h.x + rand(-10, 10), y: h.y - rand(10, 80), vx: rand(-10, 10), vy: -rand(20, 50), size: rand(4, 9), life: rand(.8, 1.6), kind: d.kind === 'acid' ? 'acidsmoke' : 'mistpuff' });
  if (d.t >= d.dur) {
    const J = pose(h, G.time);
    toRagdoll(h, J, h.vx + (d.kind === 'disconnect' ? h.face * 40 : 0), d.kind === 'fire' ? -120 : -30, { spin: d.kind === 'fire' ? rand(-80, 80) : 0 });
  }
}

// ---------- the hive ----------
function hiveInput(h, inp) {
  let x = inp.x || 0;
  if (X().conga && h.order > 0) { const lag = Math.min(G.hist.length - 1, Math.round(h.order * X().conga * 60)); if (lag > 0) x = G.hist[G.hist.length - 1 - lag]; }
  if (h.rebel) x = -x;
  if (X().drunk) x = clamp(x + (noise1(G.time * .8 + h.id * 7) - .5) * 1.1 * (x ? 1 : .4), -1, 1);
  return x;
}
const waterLimit = () => settings.water * X().water * TUNE.lungs;
const zoneGravity = x => zoneAt(x, 'lowg') ? .35 : 1;
function hiveStep(dt, inp) {
  const act = controllable(), all = living();
  if (inp.x) G.lastDir = sgn(inp.x);

  G.hist.push(inp.x || 0); if (G.hist.length > 600) G.hist.shift();
  if (inp.hold) { if (act.length) holdAction(act, all); else takeBack(all); }
  if (inp.interact && act.length) interact(act);
  if (inp.use && act.length) useGear(act);
  if (inp.strike && act.length) strike(act);
  if (inp.swap || inp.swapBack) { swapBody(G.squad === 'solo' ? squadPool() : act, inp.swap ? 1 : -1); if (G.squad === 'solo' && G.leader) { if (G.leader.held && !G.leader.task) G.leader.held = false; } }
  // the two group commands: everyone with me, or everyone to their own job
  if (inp.rally) rally();
  if (inp.split) splitUp();
  // zoom: closer means a smaller part of the hive under your control (the rest wait where they are)
  if (inp.zoomIn || inp.zoomOut) { const z0 = G.zoomLvl || 0; G.zoomLvl = inp.zoomIn ? (z0 + 1) % 3 : Math.max(0, z0 - 1);
    if (G.zoomLvl !== z0) { Sound.fx.ui(); if (!G.zoomLvl) { for (const h of G.hosts) h.outView = false; hint('Whole hive', 1, true); } else hint('Zoom ' + (G.zoomLvl === 1 ? 'in' : 'close') + ': only the hosts on screen follow you', 1.6, true); } }
  if (X().hiccups && act.length && Math.random() < dt * .35) { const h = act[Math.floor(Math.random() * act.length)]; if (h.ground && !feetWet(h)) { h.vy = -TUNE.jump * .75; h.ground = false; h.hic = .4; Sound.fx.twitch(panOf(h.x)); } }
  // a hive made only of hosts left on switches lets the last one go
  if (!act.length && all.length && all.every(h => h.held)) { const h = all[all.length - 1]; h.held = false; h.task = null; }
  // a host left waiting (not on a switch) is picked up again when the hive comes back past it
  for (const h of all) if (h.held && !h.task && !h.job && act.length) {
    const d = Math.min(...act.map(a => Math.abs(a.x - h.x) + (Math.abs(a.y - h.y) > 60 ? 999 : 0)));
    if (d > 150) h.awayFar = true; else if (h.awayFar && d < 55) { h.held = false; h.awayFar = false; hint('A waiting host rejoins the hive', 1.4, true); }
  }
  // where the group is: the host you follow, or the middle of the hive
  { const xs = act.map(h => h.x).sort((a, b) => a - b); G.groupX = G.leader && (act.includes(G.leader) || G.leader.job) ? G.leader.x : xs.length ? xs[xs.length >> 1] : null; }
  const moving = all.filter(isControl), mean = moving.length ? moving.reduce((s, h) => s + h.x, 0) / moving.length : 0;
  const grav = TUNE.gravity * X().gravity;
  const gapF = { spread: 50, line: 28 }[G.formation] || 14;   // how far apart the hive walks (the formation chosen while paused)
  for (const h of all) {
    h.twitch = Math.max(0, h.twitch - dt); h.stagger = Math.max(0, h.stagger - dt); h.shoving = Math.max(0, (h.shoving || 0) - dt); h.hic = Math.max(0, (h.hic || 0) - dt);
    const control = act.includes(h);   // zoomed in, a host off screen waits; split up, only the one you have moves
    const wet = feetWet(h), pool = poolAt(h.x);
    let max = (inp.sprint && !h.job && !X().sticky ? TUNE.sprint : TUNE.walk) * X().speed * (X().sticky ? .8 : 1) * (isCritter(h) ? CRITTERS[h.type].speed : 1);
    if (wet) max *= .45; if (h.limp > 0) max *= .55; if (h.crawl) max *= .5; if (h.weight > 1) max *= .85;
    if (zoneAt(h.x, 'gas')) max *= .6;
    if (h.wet > waterLimit() * .33) max *= clamp(1 - (h.wet / waterLimit() - .33) * 1.1, .25, 1);
    statusStep(h, dt); zonesOnBody(h, dt);
    max *= statusSpeed(h);
    let mv = control ? statusInput(h, hiveInput(h, inp)) : 0;
    // a straggler catches up: with the stick still it walks back to the group; walking the group's way it goes faster
    let catchUp = false;
    { const gd = G.groupX == null ? 0 : Math.abs(G.groupX - h.x);
      if (gd > 100 + act.length * gapF * .65) h.straggle = true; else if (gd < 30 + act.length * gapF * .45) h.straggle = false; }   // once it starts back, it comes all the way
    if (control && G.squad !== 'solo' && h.straggle && G.groupX != null && !X().conga && annexOf(h.x) === annexOf(G.groupX)) {
      const toward = sgn(G.groupX - h.x);
      if (!mv) mv = toward * .85; if (sgn(mv) === toward) catchUp = true;
    }
    const onJob = !control && h.job && ableBody(h);
    if (onJob) mv = jobMove(h);
    // a host drifting out of the hive's reach walks back by itself
    if (control && !mv && G.pivot != null && h.disc > 0 && !annexOf(h.x) && Math.abs(G.pivot - h.x) > 40) mv = Math.sign(G.pivot - h.x) * .8;
    // a follower whose leader went up (or down) a ladder heads for that ladder instead of standing under the deck;
    // it steers like walking, so it hops or shoves whatever is in the way
    if (control && LV.ladders && LV.ladders.length && !h.climbL && !isCritter(h)) {
      const lead = G.leader && act.includes(G.leader) && G.leader !== h ? G.leader : null;
      if (lead && !isCritter(lead)) {
        const up = lead.y < h.y - 40, dn = lead.y > h.y + 40;
        const l2 = up || dn ? LV.ladders.filter(l => !l.up && Math.abs(l.x - h.x) < 700 && Math.abs(lead.x - l.x) < 700 && (up ? h.y > l.top + 20 && (lead.y < l.top + 6 || lead.climbL === l) : Math.abs(h.y - l.top) < 6 && (lead.y > l.top + 40 || lead.climbL === l))).sort((a, b) => Math.abs(a.x - h.x) - Math.abs(b.x - h.x))[0] : null;
        if (l2) { const d = l2.x - h.x; mv = Math.abs(d) > 6 ? sgn(d) * (Math.abs(d) > 40 ? .9 : .5) : 0; h.toLadder = l2; } else h.toLadder = null;
      } else h.toLadder = null;
    }
    // auto-hop: walking into a ledge low enough to jump climbs it, so nobody is left stuck behind a step
    if ((control || onJob) && mv && h.ground && !(h.jbuf > 0) && !feetWet(h)) {
      const ahead = h.x + sgn(mv) * 16, rise = h.y - groundAt(ahead), jh = Math.pow(TUNE.jump * X().jump, 2) / (2 * TUNE.gravity * X().gravity);
      if (rise > 12 && rise < jh * .92) { h.jbuf = .1 + ((h.order || 0) % 4) * .03; h.autoHop = true; }
    }
    // clamber: pushing at something that will not move for a moment means climbing over it
    const ahead = (control || onJob) && mv && h.ground && LV.props.length ? (h.push && G.time - h.push.t < .1 && h.push.d === sgn(mv) ? h.push.p : propBlock(h.x + sgn(mv) * 4, h)) : null;
    if (ahead && ahead.vx * sgn(mv) < 8 /* still, or coming back at us on a belt */) {
      h.push = { p: ahead, d: sgn(mv), t: G.time };
      h.pushT = (h.pushT || 0) + dt;
      if (h.pushT > .45) {
        const p = h.push.p;
        // a stack that will not budge: keep leaning on it and the top of it comes down
        const stack = LV.props.filter(q => !q.gone && Math.abs(q.x - p.x) < (q.w + p.w) / 2 + 4).sort((a, b) => (a.y - a.h) - (b.y - b.h));
        const top = stack[0] || p, rise = h.y - (top.y - top.h);
        if (p.gone || !LV.props.includes(p)) h.pushT = 0;   // it broke or was cleared away
        else if (rise > 0 && rise < 90) { h.vy = -Math.sqrt(2 * TUNE.gravity * X().gravity * (rise + 14)); h.ground = false; h.autoHop = true; h.vx = sgn(mv) * 60; h.pushT = 0; }
        else if (h.pushT > 1.1 && stack.length > 1) { top.vx = sgn(mv) * 230; top.vy = -160; top.ground = false; top.x += sgn(mv) * 6; Sound.fx.clank(panOf(top.x)); h.pushT = 0; }
        else if (h.pushT > 1.4 && rise > 0 && rise < 150) { h.vy = -Math.sqrt(2 * TUNE.gravity * X().gravity * (rise + 14)); h.ground = false; h.autoHop = true; h.vx = sgn(mv) * 60; h.pushT = 0; }   // a slow scramble up
      }
    } else h.pushT = 0;
    if (mv && moving.length > 1 && !X().conga) max *= clamp(1 - (h.x - mean) * sgn(mv) / 360, .7, 1.3);
    if (catchUp) max *= 1.45;
    let grip = (mv ? TUNE.accel : TUNE.accel * 1.3) * (1 + (h.id % 3) * .05); if (!h.ground) grip *= TUNE.air;
    const slick = !X().sticky && (X().slippery || slickAt(h.x));
    if (slick) grip *= .09;
    // dash: a short burst the way the stick points (RB, C key, D on the phone)
    h.dashCd = Math.max(0, (h.dashCd || 0) - dt);
    if (control && inp.dash && TUNE.dash > 0 && h.dashCd <= 0 && !wet) { h.dashT = .17; h.dashCd = .6; h.dashDir = mv ? sgn(mv) : h.face; if (!h.ground) h.vy = Math.min(h.vy, 0); if (!(G.time - (G.dashSndT || -9) < .1)) { Sound.fx.gust(panOf(h.x)); G.dashSndT = G.time; } }
    if (h.dashT > 0) { h.dashT -= dt; h.vx = h.dashDir * TUNE.dash; if (!h.ground) h.vy = Math.min(h.vy, 60); h.face = h.dashDir; if (Math.random() < .5) G.particles.push({ x: h.x - h.dashDir * 10, y: h.y - rand(20, 80) * h.H, vx: -h.dashDir * 60, vy: 0, size: rand(3, 6), life: .3, kind: 'smoke' });
      for (const n of G.npcs) if (n.alive && !n.stagger && Math.abs(n.x - h.x) < 28 && Math.abs(n.y - h.y) < 60 && n.type !== 'specimen') { n.stagger = .9; n.vx = h.dashDir * 160; if (n.state !== 'out' && n.type !== 'guard') n.state = 'cower'; } }
    else if (h.stagger > 0 || h.fly) h.vx = lerp(h.vx, 0, clamp(dt * (h.ground ? 2.5 : .3), 0, 1));
    else if (!h.mag) h.vx = lerp(h.vx, mv * max, clamp(dt * grip, 0, 1));
    if (control && Math.abs(mv) > .1) h.face = sgn(mv);
    if (zoneAt(h.x, 'slime') && control && h.ground && Math.abs(h.vx) > 70 && Math.random() < dt * .6) { h.stagger = .7; h.vy = -170; h.ground = false; h.slip = 1; Sound.fx.splash(panOf(h.x)); }
    const spot = h.held && h.task ? h.task : null;
    if (spot) { h.x = lerp(h.x, spot.x + (spot.kind === 'valve' ? 14 : 0), clamp(dt * 4, 0, 1)); if (spot.kind === 'valve') h.face = -1; }
    // jumping: a short ripple through the hive, a buffer so an early press still counts, a moment of grace after a ledge
    h.coy = h.ground ? .1 : Math.max(0, (h.coy || 0) - dt);
    if (h.ground) { h.airJ = 0; if (h.vy >= 0) { h.jumping = false; if (!(h.jbuf > 0)) h.autoHop = false; } }
    if (control && inp.jump && h.type === 'bird') { h.vy = Math.min(h.vy, -330); h.ground = false; h.fly = false; h.jbuf = 0; if (Math.random() < .5) Sound.fx.gust(panOf(h.x)); }
    else if (control && inp.jump && !wet) {
      if (!h.ground && h.coy <= 0 && TUNE.slam && (inp.y || 0) < -.5) { if (!h.slamming) { h.slamming = true; h.vy = Math.max(h.vy, 950); h.jbuf = 0; } }
      else if (!h.ground && h.coy <= 0 && (h.airJ || 0) < TUNE.airJumps) { h.airJ = (h.airJ || 0) + 1; h.vy = -TUNE.jump * X().jump * .88; h.jumping = true; h.fly = false; h.jbuf = 0; for (let i = 0; i < 6; i++) G.particles.push({ x: h.x + rand(-10, 10), y: h.y, vx: rand(-90, 90), vy: rand(10, 60), size: rand(3, 6), life: .4, kind: 'smoke' }); Sound.fx.twitch(panOf(h.x)); }
      else h.jq = .001 + ((h.order || 0) % 5) * .012;
    }
    if (h.jq > 0) { h.jq -= dt; if (h.jq <= 0) h.jbuf = .13; }
    if (h.jbuf > 0) { h.jbuf -= dt; if ((h.ground || h.coy > 0) && (control || onJob) && !wet && h.type !== 'bird' && !h.crawl) { h.vy = -TUNE.jump * X().jump * (h.type === 'rat' ? CRITTERS.rat.jump : 1); h.ground = false; h.coy = 0; h.jbuf = 0; h.jumping = true; } }
    // let go of jump early for a short hop; hold it while falling to glide
    if (control && !h.ground && h.vy < 0 && h.jumping && TUNE.varJump && !inp.jumpHeld && !(G.clickHold > 0) && !h.autoHop) h.vy += grav * 1.4 * dt;
    if (control && !h.ground && TUNE.glide > 0 && inp.jumpHeld && h.vy > TUNE.glide && !h.slamming) { h.vy = Math.max(TUNE.glide - grav * dt, h.vy * .55); h.gliding = true; } else h.gliding = false;
    // ladders: up on the stick at the foot of one climbs it, down at the top climbs down; the hive follows the one it is with
    if (!isCritter(h) && ableBody(h) && !h.held) {
      if (!h.climbL && (control || onJob)) {
        const want = control ? (inp.y || 0) : 0;
        const lad = (LV.ladders || []).find(l => !l.up && Math.abs(h.x - l.x) < 16);
        const lead0 = G.leader && act.includes(G.leader) ? G.leader : (act.find(o => o.climbL) || frontHost(act)), lead = lead0 && lead0 !== h ? lead0 : null;
        const follow = lad && control && lead && (lead.climbL === lad || (lead.y < lad.top + 6 && Math.abs(lead.x - lad.x) < 700)) && h.y > lad.top + 20;
        const followDown = lad && control && lead && (lead.climbL === lad || (lead.y > lad.top + 40 && Math.abs(lead.x - lad.x) < 700)) && Math.abs(h.y - lad.top) < 6;
        if (lad && h.y > lad.top + 4 && (want > .5 || follow)) { h.climbL = lad; h.climbDir = -1; }
        else if (lad && Math.abs(h.y - lad.top) < 6 && (want < -.5 || followDown)) { h.climbL = lad; h.climbDir = 1; }
      }
      if (h.climbL) {
        const l = h.climbL, spd = 95 * (h.armHurt ? .45 : 1) * (h.limp > 0 ? .7 : 1);
        let dir = h.climbDir; if (control && Math.abs(inp.y || 0) > .5) dir = (inp.y > 0 ? -1 : 1); else if (control && G.leader === h) dir = 0;
        h.x = lerp(h.x, l.x, clamp(dt * 12, 0, 1)); h.vx = 0; h.vy = 0; h.ground = false; h.coy = 0;
        if (dir) { h.y += dir * spd * dt; h.climbPh = (h.climbPh || 0) + dt * 9; if (Math.random() < dt * 3) Sound.fx.step && Sound.fx.step(panOf(h.x), .25); }
        const bottom = groundAt(l.x);
        if (h.y <= l.top) { h.y = l.top; h.climbL = null; h.ground = true; h.vx = (l.side || 1) * 40; }
        else if (h.y >= bottom) { h.y = bottom; h.climbL = null; h.ground = true; }
        else if (control && inp.jump) { h.climbL = null; h.vy = -160; h.vx = (h.face || 1) * 120; }   // jump off
        if (h.climbL) { G.flags.climbed = 1; continue; }
      }
    }
    devicesOnBody(h, dt, true);
    if (!h.mag) { h.vy += (wet ? 520 : grav * zoneGravity(h.x) * (h.type === 'bird' ? .55 : 1)) * dt; if (wet) h.vy = Math.min(h.vy, 110); if (h.type === 'bird' && inp.jumpHeld && h.vy > 40) h.vy = 40; }
    moveBody(h, dt, true);
    if (!h.alive) continue;
    if (!h.held && !isCritter(h)) for (const o of all) if (o !== h && !o.held && !isCritter(o) && act.includes(o) === control && Math.abs(o.x - h.x) < gapF && Math.abs(o.y - h.y) < 40) { const nx = h.x + sgn(h.x - o.x || h.id - o.id) * Math.min(.8 + gapF * .01, (gapF - Math.abs(o.x - h.x)) * .06); if (!LV.barriers.some(B => (B.open < .78 || B.lockT > 0) && !(B.duct && fitsDuct(h)) && Math.abs(nx - B.x) < 12.5)) h.x = nx; }
    if (headUnder(h)) { if (!(h.res && h.res.lungs > G.time)) h.wet += dt; if (h.wet >= waterLimit()) kill(h, 'drown'); }
    else h.wet = Math.max(0, h.wet - dt * 1.6);
    if (wet && Math.random() < dt * 2) G.particles.push({ x: h.x + rand(-6, 6), y: pool.water, vx: 0, vy: -rand(10, 30), size: rand(1, 2.4), life: rand(.5, 1), kind: 'bubble' });
    for (const v of LV.vents) if (ventActive(v, G.mtime) && Math.abs(h.x - v.x) < 34 && h.y > -300) kill(h, 'fire');
    let misted = false;
    for (const s of LV.sprayers) if (cycleOn(s, G.mtime) && (h.x - s.x) * s.dir > -10 && Math.abs(h.x - s.x) < s.range) misted = true;
    h.mist = misted ? (h.mist || 0) + dt : Math.max(0, (h.mist || 0) - dt);
    if (h.mist > 1.3 * TUNE.toughness) kill(h, 'mist');
    const acid = zoneAt(h.x, 'acid') && h.ground && h.y > -4;
    h.acid = acid ? (h.acid || 0) + dt : Math.max(0, (h.acid || 0) - dt * .5);
    if (h.acid > TUNE.toughness) h.limp = 1; if (h.acid > 3.2 * TUNE.toughness) kill(h, 'acid');
  }
  for (const h of G.hosts.filter(h => h.dying)) { stepDying(h, dt); if (h.alive && h.dying) moveBody(h, dt, false); }
  // the hive's reach
  const live = living(), act2 = controllable();
  if (live.length) {
    const ref = act2.length ? act2 : live;
    const pivot = ref.reduce((s, h) => s + effX(h.x), 0) / ref.length; G.pivot = pivot;
    const range = (TUNE.reach + (live.reduce((s, h) => s + weightOf(h), 0) - 1) * 85) * (G.reachBoost > G.time ? 1.6 : 1); G.reachRange = range;
    for (const h of live) {
      if (h.outView || h.job || h.held || (G.squad === 'solo' && !act2.includes(h))) { h.disc = Math.max(0, h.disc - dt * 2); continue; }   // cut off by the zoom, on a job, left waiting or split up: it holds on
      if (Math.abs(effX(h.x) - pivot) > range) { h.disc += dt; if (h.disc > 8) kill(h, 'disconnect'); else if (h.disc < dt * 1.5) hint('A host is losing the signal: bring the hive closer', 2.5, true); }
      else h.disc = Math.max(0, h.disc - dt * 2);
    }
  }
}

// forces from machines on any body, hosts and staff alike
function devicesOnBody(h, dt, host) {
  h.wind = 0;
  for (const f of LV.fans) if (cycleOn(f, G.mtime) && h.x > f.x0 && h.x < f.x1) h.wind += f.dir * f.strength / weightOf(h) * (h.held ? .3 : 1);
  for (const c of LV.conveyors) if (h.ground && h.x > c.x0 && h.x < c.x1 && !h.held) h.wind += c.speed;
  let pulled = false;
  for (const m of LV.magnets) if (cycleOn(m, G.mtime) && isMetal(h) && Math.abs(h.x - m.x) < m.range) {
    if (!h.mag && host && G.stats) G.stats.magnets++;
    pulled = true; h.mag = true; h.ground = false; h.held = false; h.task = null;
    h.vx = lerp(h.vx, (m.x - h.x) * 3, clamp(dt * 4, 0, 1)); h.vy = lerp(h.vy, (m.y + 20 + 96 * h.H - h.y) * 5, clamp(dt * 5, 0, 1));
    if (Math.random() < dt * .6) Sound.fx.clank(panOf(h.x));
  }
  if (!pulled && h.mag) { h.mag = false; h.fly = true; }
  for (const p of LV.pads) if (h.ground && Math.abs(h.x - p.x) < 24 && !h.mag) {
    const pdir = h.vx < -25 ? -1 : h.vx > 25 ? 1 : Math.sign(p.vx) || 1;   // pads throw you the way you are going, so every pad route works both ways
    if (p.oneWay && pdir !== p.oneWay) continue;
    h.vy = p.vy * Math.sqrt(TUNE.gravity * X().gravity / 1250); h.vx = pdir * Math.abs(p.vx); h.ground = false; h.fly = true; h.y -= 2; p.kick = .3;
    if (host && G.stats) G.stats.launched++; Sound.fx.boing(panOf(h.x));
  }
}
function laddersStep(dt) {
  for (const l of LV.ladders || []) if (l.up) {
    const up = G.hosts.some(h => h.alive && !h.dying && Math.abs(h.x - l.x) < 34 && Math.abs(h.y - l.top) < 8);
    l.dropT = up ? (l.dropT || 0) + dt : 0;
    if (l.dropT > .35) { l.up = false; Sound.fx.clank(panOf(l.x), true); G.cam.shake = Math.max(G.cam.shake, 3); hint('The ladder rattles down: everyone can climb now', 2, true); }
  }
}
function moveBody(h, dt, collide) {
  const ox = h.x; let nx = h.x + (h.vx + (h.wind || 0)) * dt;
  if (collide) for (const b of LV.barriers) {
    if (b.open > .78 && !(b.lockT > 0)) continue;
    if (b.duct && fitsDuct(h)) continue;
    if (b.kind === 'shutter' && b.keyed && h.infected && G.keys > 0 && Math.abs(h.x - b.x) < 30) { G.keys--; b.locked = true; hint('The keycard opens it', 1.4, true); Sound.fx.machine(panOf(b.x)); }
    if (ox <= b.x - 12 && nx > b.x - 12) { nx = b.x - 12; h.vx = Math.min(0, h.vx); }
    if (ox >= b.x + 12 && nx < b.x + 12) { nx = b.x + 12; h.vx = Math.max(0, h.vx); }
  }
  if (groundAt(nx) < h.y - 16) { nx = ox; if (!h.ground) h.vx *= -.2; else h.vx = 0; }   // a ledge too tall to walk up
  if (LV.props && LV.props.length && nx !== ox) {
    const pb = propBlock(nx, h);
    if (pb) { if (collide && h.infected) h.push = { p: pb, d: sgn(nx - ox), t: G.time }; nx = ox; h.vx = h.ground ? 0 : h.vx * -.2; }
  }
  if (h.onProp && !h.onProp.gone && h.ground) nx += h.onProp.vx * dt;   // ride whatever you stand on
  h.x = clamp(nx, WORLD.left, WORLD.right);
  h.y += h.vy * dt;
  if (h.y < WORLD.ceiling + 100 * h.H) { h.y = WORLD.ceiling + 100 * h.H; h.vy = Math.max(0, h.vy); }
  const gy = floorAt(h.x, h.y - h.vy * dt);
  if (h.y >= gy || (h.ground && gy - h.y < 7 && h.vy >= 0)) {
    const v = h.vy;
    if (!h.ground && v > 0) {
      const gel = zoneAt(h.x, 'jelly'), bounce = gel ? .82 : X().bounce;
      if (bounce && v > 240) { h.y = gy; h.vy = -v * bounce; h.ground = false; if (v > 320) Sound.fx.boing(panOf(h.x)); return; }
      if (h.slamming) { h.slamming = false; h.y = gy; h.vy = 0; h.ground = true; h.fly = false; slamImpact(h); return; }
      const fragile = X().fragile, tough = Math.sqrt(TUNE.toughness), limpAt = (fragile ? 560 : 900) * tough, dieAt = (fragile ? 820 : 1250) * tough;
      if (h.infected && v > dieAt) { h.y = gy; kill(h, 'fall', { vy: -60, vx: h.vx }); return; }
      if (!h.infected && v > dieAt + 150 && h.alive && h.type !== 'specimen') { h.y = gy; toRagdoll(h, pose(h, G.time), h.vx, -60); return; }
      if (h.infected && v > limpAt) injure(h, 'leg');
      if (!h.infected && v > 520) { wound(h, 10); h.stagger = Math.max(h.stagger || 0, .8); }
    }
    h.y = gy; h.vy = 0; h.ground = true; h.fly = false; h.onProp = gy < groundAt(h.x) - 1 ? propUnder(h.x, gy) : null;
  } else { h.ground = false; h.onProp = null; }
}
// the floor under a body, counting the tops of props it is above
function floorAt(x, y) {
  let g = groundAt(x); const P = LV.props;
  for (const s of LV.steps) if (s.deck && x >= s.x0 && x < s.x1 && y <= s.y + 10 && s.y < g) g = s.y;
  if (P && P.length) for (const p of P) if (!p.gone && x > p.x - p.w / 2 - 5 && x < p.x + p.w / 2 + 5) { const t = p.y - p.h; if (t < g && y <= t + 10) g = t; }
  return g;
}
function propUnder(x, top) { for (const p of LV.props || []) if (!p.gone && Math.abs(p.y - p.h - top) < 2 && x > p.x - p.w / 2 - 6 && x < p.x + p.w / 2 + 6) return p; return null; }
// a prop standing in the way of a body at x (a body above its top walks over it)
function propBlock(x, h) {
  for (const p of LV.props) if (!p.gone && x > p.x - p.w / 2 - 7 && x < p.x + p.w / 2 + 7 && h.y > p.y - p.h + 10 && h.y - 90 * h.H < p.y && Math.abs(h.x - p.x) >= p.w / 2 + 6) return p;
  return null;
}
// B with nobody free (every host is on a switch, or the one you lead is): take back the one you lead, else the one nearest the middle of the screen
function takeBack(all) {
  const hs = all.filter(h => h.held && h.alive && !h.dying); if (!hs.length) return;
  const h = hs.includes(G.leader) ? G.leader : hs.slice().sort((a, b) => Math.abs(a.x - G.cam.x) - Math.abs(b.x - G.cam.x))[0];
  h.held = false; h.task = null; h.awayFar = false; G.leader = h; Sound.fx.valve(panOf(h.x)); hint('Host taken back off the switch', 1.4, true);
}
function holdAction(act, all) {
  // on a weigh gate that is not yet down, B always adds weight instead of taking it back
  // (counting only what will stay on it: pinned hosts and props, not the hive walking across)
  const fixedW = s => all.filter(h => h.held && Math.abs(h.x - s.x) < 52).reduce((w, h) => w + weightOf(h), 0) + propWeightNear(s.x, 60);
  const sc = LV.scales.find(s => fixedW(s) < s.need && act.some(a => Math.abs(a.x - s.x) < 110));
  if (sc) {
    if (act.length < 2) { hint('The last host cannot stay behind', 1.5, true); return; }
    const h = act.slice().sort((p, q) => Math.abs(p.x - sc.x) - Math.abs(q.x - sc.x))[0];
    sc.kind = 'scale'; h.held = true; h.vx = 0; h.task = sc; Sound.fx.valve(panOf(h.x)); return;
  }
  // let a host go, or leave one on a switch: whichever the hive is standing closer to
  let best = null, bd = 120;
  for (const h of all) if (h.held) for (const a of act) { const d = Math.abs(a.x - h.x); if (d < bd) { bd = d; best = h; } }
  // split up, you may be leading someone else across the room: a host on a switch near the middle of the screen can still be taken back
  if (!best && G.squad === 'solo') for (const h of all) if (h.held) { const d = Math.abs(h.x - G.cam.x) * .4; if (d < bd) { bd = d; best = h; } }
  const spots = [];
  for (const p of LV.plates) { p.kind = 'plate'; if (!all.some(h => h.held && h.task === p)) spots.push(p); }
  for (const v of LV.valves) { v.kind = 'valve'; if (!all.some(h => h.held && h.task === v)) spots.push(v); }
  for (const s of LV.scales) { s.kind = 'scale'; spots.push(s); }
  let pick = null, task = null, pd = 90;
  // only a body that is actually up there can hold a high switch; the one being followed goes first
  for (const s of spots) for (const a of act) { const d = Math.abs(a.x - s.x) + (Math.abs(a.y - (s.y || 0)) > 50 ? 1e4 : 0) - (a === G.leader ? 25 : 0); if (d < pd) { pd = d; pick = a; task = s; } }
  if (best && (!task || bd <= pd)) { best.held = false; best.task = null; Sound.fx.valve(panOf(best.x)); return; }
  if (act.length < 2 && all.filter(h => isControl(h) && h !== (pick || act[0])).length < 1) { hint('The last host cannot stay behind', 1.5, true); return; }
  if (!pick) { const dir = G.lastDir || 1; pick = act.slice().sort((a, b) => (a.x - b.x) * dir)[0]; }
  pick.held = true; pick.vx = 0; pick.task = task;
  Sound.fx.valve(panOf(pick.x));
}
function interact(act) {
  const dist = x => Math.min(...act.map(h => Math.abs(h.x - x)));
  let target = null, td = 66, refuse = null;
  for (const n of G.npcs) {
    if (!infectable(n)) continue;
    if (isCritter(n) || n.latchedBy) continue;
    for (const h of act) { const d = Math.abs(h.x - n.x); if (d < td && Math.abs(h.y - n.y) < 70) { if (exposure(n, h)) { td = d; target = [n, h]; } else if (!refuse) refuse = [n, h]; } }
  }
  if (target) { startEntry(target[0], target[1]); return; }
  const dv = nearDevice(act), dvx = dv ? (dv.box[0] + dv.box[2]) / 2 : 0;
  const pk = LV.pickups.filter(p => !p.taken && act.some(h => !isCritter(h) && Math.abs(h.x - p.x) < 60)).map(p => dist(p.x)).sort((a, b) => a - b)[0];
  // whatever is nearest gets the press: an item on the floor, or the animal / machine beside it
  if (!(dv && pk != null && dist(dvx) + 6 < pk) && pickUp(act)) return;
  const opts = [];
  for (const gr of LV.grinders) if (!gr.busy && dist(gr.x) < 100) opts.push({ x: gr.x, kind: 'grinder', d: gr });
  for (const b of LV.buttons) if (!barrier(b.barrier).locked && dist(b.x) < 84) opts.push({ x: b.x, kind: 'button', d: b });
  for (const b of LV.barriers) if (b.kind === 'heavy' && !b.locked && dist(b.x) < 150) opts.push({ x: b.x, kind: 'heavy', d: b });
  for (const t of LV.tanks) if (!t.burst && dist(t.x) < 62) opts.push({ x: t.x, kind: 'tank', d: t });
  // whatever is nearest the hive gets the press: a machine, a switch, a tank (a rat at a far-side button, hosts by a reader)
  const near = opts.filter(o => o.kind !== 'heavy').map(o => dist(o.x)).sort((a, b) => a - b)[0];
  if (dv && !(near != null && near < dist(dvx) + 25)) { useNear(dv, act); return; }   // the room's own switches and tanks win ties
  const body = bodyNear(act); if (body && !opts.length) { reanimate(body, act[0]); return; }
  if (!opts.length && refuse) { rebuff(refuse[0], refuse[1]); return; }
  if (!opts.length) { if (G.npcs.some(n => n.alive && ((n.type === 'guard' && !n.suitOff) || n.armor) && dist(n.x) < 70)) hint('Protective suit. The hive cannot get in.', 2, true); return; }
  if (body && !opts.some(o => dist(o.x) < 40)) { reanimate(body, act[0]); return; }
  const focus = G.cam.x - (G.lastDir || 1) * 70;
  opts.sort((a, b) => (dist(a.x) - dist(b.x)) * 2 + Math.abs(a.x - focus) - Math.abs(b.x - focus));
  const o = opts[0];
  if (o.kind === 'grinder') {
    const h = act.slice().sort((a, b) => Math.abs(a.x - o.x) - Math.abs(b.x - o.x))[0];
    kill(h, 'grinder', { g: o.d }); o.d.busy = 1.6;
  } else if (o.kind === 'button') { barrier(o.d.barrier).locked = true; Sound.fx.machine(panOf(o.x)); }
  else if (o.kind === 'tank') smashTank(o.d, act);
  else {
    const hv = o.d, crew = act.filter(h => Math.abs(h.x - hv.x) < 150), w = crew.reduce((s, h) => s + weightOf(h), 0);
    for (const h of crew) h.lifting = true;
    const guarded = G.npcs.some(n => n.alive && n.type === 'guard' && (n.state === 'guard' || n.state === 'hunter') && Math.abs(n.x - hv.x) < 500);
    if (w >= hv.need && !guarded) { hv.lift = true; Sound.fx.machine(panOf(hv.x)); }
    else { hv.strain = .8; hint(w < hv.need ? 'Too heavy for so few (' + w + ' of ' + hv.need + ')' : 'Not while they hold the line', 2, true); Sound.fx.clank(panOf(hv.x)); }
  }
}
const TANK_FX = {
  gas: { color: [150, 200, 100], name: 'sleeping gas' }, slime: { color: [120, 210, 180], name: 'lubricant' }, acid: { color: [200, 225, 60], name: 'acid' },
  jelly: { color: [225, 120, 205], name: 'bounce gel' }, specimen: { color: [150, 50, 50], name: 'a specimen' }, lowg: { color: [150, 170, 235], name: 'gravity serum' }
};
// ground slam landing: knocks nearby staff over and cracks tanks
function slamImpact(h) {
  G.cam.shake = Math.max(G.cam.shake, 7); Sound.fx.press(panOf(h.x));
  for (let i = 0; i < 14; i++) G.particles.push({ x: h.x + rand(-30, 30), y: h.y - 2, vx: rand(-260, 260), vy: rand(-180, -40), size: rand(3, 7), life: rand(.4, .8), kind: 'smoke' });
  G.fx.push({ kind: 'ring', x: h.x, y: h.y - 10, r: 110, t: 0, dur: .35, c: [200, 200, 190] });
  for (const n of G.npcs) if (n.alive && Math.abs(n.x - h.x) < 110 && Math.abs(n.y - h.y) < 80 && n.type !== 'specimen') { n.stagger = 1.6; n.vx = sgn(n.x - h.x) * 140; if (n.state !== 'out' && n.state !== 'retreat' && n.type !== 'guard') n.state = 'cower'; }
  for (const t of LV.tanks) if (!t.burst && Math.abs(t.x - h.x) < 70) smashTank(t, null);
}
function smashTank(t, act) {
  t.hp--; t.crack = (t.crack || 0) + 1; G.cam.shake = Math.max(G.cam.shake, 4); Sound.fx.glass(panOf(t.x), t.hp <= 0);
  if (act) { const h = act.slice().sort((a, b) => Math.abs(a.x - t.x) - Math.abs(b.x - t.x))[0]; h.shoving = .3; h.face = sgn(t.x - h.x) || 1; }
  for (let i = 0; i < 8; i++) G.particles.push({ x: t.x + rand(-20, 20), y: -120 + rand(-40, 40), vx: rand(-200, 200), vy: rand(-200, 0), size: 1.5, life: .6, kind: 'spark' });
  // a leak through the crack
  if (t.hp > 0) { t.leak = true; return; }
  t.burst = true; if (G.stats) G.stats.smashed++; glassAt(t.x, 90);
  const c = TANK_FX[t.fx].color;
  for (let i = 0; i < 70; i++) G.particles.push({ x: t.x + rand(-25, 25), y: -150 + rand(-60, 60), vx: rand(-280, 280), vy: rand(-280, 40), size: rand(2, 4.5), life: rand(.8, 1.6), kind: 'fluid', c });
  for (let i = 0; i < 16; i++) G.particles.push({ x: t.x + rand(-25, 25), y: -150 + rand(-60, 60), vx: rand(-320, 320), vy: rand(-320, -40), size: rand(2, 4), life: rand(1, 2), kind: 'shard', rot: rand(0, 6), spin: rand(-16, 16) });
  hint('The tank held ' + TANK_FX[t.fx].name, 2.5, true);
  if (t.fx === 'specimen') { const s = makeNpc({ type: 'specimen', x: t.x, state: 'hunt', face: -1 }); s.stagger = 1; G.npcs.push(s); Sound.fx.roar(panOf(t.x)); return; }
  const span = t.span || 240;
  LV.zones.push({ kind: t.fx, x0: t.x - span, x1: t.x + span, life: t.fx === 'gas' ? 14 : undefined, born: G.time });
}

// ---------- staff being people: they wander off, chat, stretch, then go back to work ----------
const CHAT_LINES = ['"...and he just left it running all weekend."', '"Did you sign off on batch nine?"', '"I am not doing another night shift."', '"Is the canteen still closed?"',
  '"Something smells off in here."', '"They want the report by Friday. Friday!"', '"Have you seen my pen? The good one?"', '"My kid has the flu again."',
  '"Don\'t touch the dish. Seriously."', '"Who keeps moving the centrifuge?"', '"Coffee machine\'s broken. Again."', '"Did you hear something in the vents?"'];
const peopleOK = n => ['researcher', 'worker', 'tech'].includes(n.type) && n.alive && !n.infected && !n.latchedBy && n.ground !== false && !(n.scared > .2) && !(n.wound > G.time) && !n.sickT &&
  !n.access && !n.courierId && !n.snack && !n.held && !n.st?.stun;
function peopleStep(n, dt, nd) {
  if (G.alarm || !peopleOK(n)) { n.routineT = null; return; }
  const intro = G.intro && !G.intro.done && G.mode === 'play';
  const idleState = n.state === 'type' || n.state === 'idle' || (intro && n.state === 'inspect');
  if (!idleState) return;
  if (n.routineT == null) n.routineT = intro && n.state === 'inspect' ? rand(4, 8) : rand(10, 30);
  n.routineT -= dt; if (n.routineT > 0) return;
  n.routineT = intro ? rand(14, 24) : rand(18, 40);
  if (!intro && nd < 260) return;   // not with the hive right there: they would notice it
  n.prevState = n.state; n.prevFace = n.face; n.home = n.x;
  const mates = G.npcs.filter(m => m !== n && peopleOK(m) && (m.state === 'type' || m.state === 'idle' || m.state === 'inspect') && Math.abs(m.x - n.x) < 380 && Math.abs(m.x - n.x) > 30 && Math.abs(m.y - n.y) < 30 && !walled(n.x, m.x) && !annexBetween(n.x, m.x) && !(intro && LV.dish != null && Math.abs(m.x - LV.dish) < 220));   // in the opening, only someone away from the bench
  if (mates.length && Math.random() < .6) {
    const m = pickFrom(mates), side = sgn(n.x - m.x) || 1, t = rand(5, 9);
    n.state = 'chat'; n.chat = { m, x: m.x + side * 42, t, lead: true };
    m.prevState = m.state; m.prevFace = m.face; m.home = m.x; m.state = 'chat'; m.chat = { m: n, x: m.x, t: t + 3, lead: false, wait: true }; m.routineT = rand(18, 40);
  } else {
    // in the opening they drift away from the dish, not toward the bench where the worm is
    let tx = n.x + (intro && LV.dish != null ? (sgn(n.x - LV.dish) || 1) : Math.random() < .5 ? -1 : 1) * (intro ? rand(330, 480) : rand(70, 200));
    if (walled(n.x, tx) || annexBetween(n.x, tx) || Math.abs(groundAt(tx) - n.y) > 6) tx = n.x - (tx - n.x);
    if (walled(n.x, tx) || annexBetween(n.x, tx) || Math.abs(groundAt(tx) - n.y) > 6) { n.state = n.prevState; return; }
    n.state = 'stroll'; n.stroll = { x: tx, look: intro ? rand(5, 9) : rand(2.5, 5), t: 0, noTurn: intro };
  }
}
function chatStep(n, dt) {
  if (!n.chat) { n.state = 'idle'; n.talk = 0; return 0; }
  const c = n.chat, m = c.m;
  const back = () => { n.chat = null; n.talk = 0; if (n.prevState === 'inspect') { n.state = 'walkin'; n.target = LV.dish + 52; } else { n.state = 'walkback'; } };
  if (!m || !m.alive || m.infected || m.state !== 'chat' || G.alarm || n.scared > .2) { back(); return 0; }
  const d = c.x - n.x;
  if (c.lead && Math.abs(d) > 4 && !c.there) { c.walkT = (c.walkT || 0) + dt; if (c.walkT > 9) { back(); return 0; } n.face = sgn(d); return sgn(d) * 58; }
  if (c.lead && !c.there) { c.there = true; m.chat.wait = false; }
  if (c.wait) { n.face = sgn(m.x - n.x) || n.face; return 0; }   // the one being visited turns to watch them come over
  n.face = sgn(m.x - n.x) || n.face; c.t -= dt;
  n.talk = ((Math.floor(G.time * 1.3) + (c.lead ? 0 : 1)) % 2 === 0) ? 1 : 0;   // they take turns
  if (c.lead && !c.said && Math.abs(n.x - G.cam.x) < 500 && Math.random() < dt * .5) { c.said = true; hint(pickFrom(CHAT_LINES), 2.4, true); }
  if (c.t <= 0) { if (c.lead && m.chat) m.chat.t = Math.min(m.chat.t, 0); back(); }
  return 0;
}
function strollStep(n, dt) {
  if (!n.stroll) { n.state = 'idle'; return 0; }
  const S = n.stroll, d = S.x - n.x;
  if (G.alarm || n.scared > .2) { n.stroll = null; n.state = n.prevState === 'inspect' ? 'walkin' : 'walkback'; if (n.state === 'walkin') n.target = LV.dish + 52; return 0; }
  if (!S.arrived && Math.abs(d) > 4) { S.walkT = (S.walkT || 0) + dt; if (S.walkT > 9) S.arrived = true; else { n.face = sgn(d); return sgn(d) * 45; } }
  S.arrived = true; S.t += dt;
  if (S.t > S.look * .5 && !S.turned && !S.noTurn) { S.turned = true; n.face = -n.face; }   // look around a bit
  if (S.t > S.look) { n.stroll = null; if (n.prevState === 'inspect') { n.state = 'walkin'; n.target = LV.dish + 52; } else n.state = 'walkback'; }
  return 0;
}
// ---------- staff ----------
function npcStep(dt) {
  const act = controllable();
  const sprinting = act.length && Math.abs(act[0].an ? act[0].an.spd : 0) > 150;
  const fear = X().npcFear * TUNE.staffFear, spd = X().npcSpeed * TUNE.staffSpeed * (X().sticky ? .75 : 1);
  for (const n of G.npcs) if (n.bloodT && G.time > n.bloodT) { n.bloodT = 0; if (infectable(n)) { infect(n, null); n.twitch = 1.6; hint('The blood got in.', 1.6, true); } }
  for (const n of G.npcs) {
    if (!n.alive) continue;
    n.shoveCd = Math.max(0, n.shoveCd - dt); n.shoving = Math.max(0, (n.shoving || 0) - dt); n.scared = Math.max(0, n.scared - dt * (G.alarm ? .02 : .08)); n.stagger = Math.max(0, (n.stagger || 0) - dt);
    let nearest = null, nd = 1e9; for (const h of act) { const d = Math.abs(h.x - n.x); if (d < nd && Math.abs(h.y - n.y) < 160) { nd = d; nearest = h; } }
    statusStep(n, dt); zonesOnBody(n, dt);
    if (n.state === 'out' && n.outT > 0) { n.outT -= dt; if (n.outT <= 0 && n.type !== 'specimen') { n.state = 'cower'; n.hurt = 0; } }
    let want = 0;
    if (zoneAt(n.x, 'gas') && !(n.res && n.res.drowsy > G.time) && n.type !== 'specimen' && n.state !== 'out' && n.state !== 'retreat') { n.state = 'out'; n.scared = 0; }
    peopleStep(n, dt, nd);
    if (n.state !== 'chat' && n.talk) n.talk = 0;
    switch (n.state) {
      case 'chat': want = chatStep(n, dt) * spd; break;
      case 'stroll': want = strollStep(n, dt) * spd; break;
      case 'sweep': want = sweepStep(n, dt); break;
      case 'stomp': want = stompStep(n, dt); break;
      case 'grab': { const I = G.intro, d = I.px - n.x; if (!I || I.done || !I.grab || I.grab.n !== n) { n.state = 'walkback'; break; } n.face = sgn(d) || n.face; want = Math.abs(d) < 14 ? 0 : sgn(d) * 88; break; }   // after the worm: it has to be reached by hand
      case 'walkback': { const d = n.home - n.x; if (Math.abs(d) < 4) { n.state = n.prevState === 'chat' || n.prevState === 'stroll' ? 'idle' : n.prevState || 'idle'; n.face = n.prevFace || n.face; } else { want = sgn(d) * 55; n.face = sgn(d); } break; }
      case 'walkin': { const d = n.target - n.x; const w0 = Math.abs(d) < 3 && Math.abs(n.target - LV.dish) < 140 && G.intro && !G.intro.done && typeof introWatcher === 'function' ? introWatcher() : null;
        if (w0 && w0 !== n) { if (!(n.home > LV.dish + 200)) n.home = LV.dish + 260 + (n.id % 5) * 40; if (!n.prevState || n.prevState === 'inspect') n.prevState = 'idle'; n.prevFace = 1; n.state = 'walkback'; }   // only one person watches the dish in the opening: a second one would never look away
        else if (Math.abs(d) < 3) { n.state = 'inspect'; n.face = -1; } else { want = sgn(d) * 62; n.face = sgn(d); } break; }
      case 'mop': want = Math.sin(G.time * .5 + n.id) * 18; break;
      case 'guard': case 'hunter': {
        if (n.state === 'hunter' && nearest && nd > 40) { n.face = sgn(nearest.x - n.x); want = n.face * 95 * spd; }
        if (nearest && nd < 52 && n.shoveCd <= 0 && !(n.st && (n.st.stun > 0 || n.st.blind > 0)) && n.stagger <= 0) shove(n, nearest);
        const post = LV.posts[n.post], cx = post ? post.x : n.x, need = post ? post.need : (n.need || 3);
        const crowd = act.filter(h => Math.abs(h.x - cx) < 300).reduce((s, h) => s + weightOf(h), 0);
        if (crowd >= need) {
          if (post) { post.cleared = true; for (const g of G.npcs) if (g.post === n.post && g.state === 'guard') { g.state = 'retreat'; g.target = post.door; g.scared = 1; } }
          else { n.state = 'retreat'; n.target = n.x + (nearest ? sgn(n.x - nearest.x) : 1) * 1200; }
        }
        break;
      }
      case 'retreat': { const d = n.target - n.x; n.face = sgn(d); want = sgn(d) * 170; if (Math.abs(d) < 10 || n.x <= WORLD.left + 2 || n.x >= WORLD.right - 2 || (Math.abs(n.vx) < 5 && n.fleeT > 1)) { n.alive = false; n.gone = true; } n.fleeT = (n.fleeT || 0) + dt; break; }
      case 'alert': { n.alertT -= dt; if (nearest) n.face = sgn(nearest.x - n.x); if (n.alertT <= 0) { n.state = 'flee'; n.fleeT = 0; } break; }
      case 'flee': {
        n.fleeT += dt; const away = nearest ? sgn(n.x - nearest.x) : n.face; n.face = away; want = away * 175 * spd;
        const nx = n.x + want * dt; let blocked = nx <= WORLD.left + 4 || nx >= WORLD.right - 4 || groundAt(nx) < n.y - 16;
        for (const b of LV.barriers) if (b.open < .78 && ((n.x < b.x - 13 && nx >= b.x - 13) || (n.x > b.x + 13 && nx <= b.x + 13))) blocked = true;
        if (inPool(nx) || LV.vents.some(v => Math.abs(nx - v.x) < 60) || LV.pads.some(p => Math.abs(nx - p.x) < 40) || LV.presses.some(p => Math.abs(nx - p.x) < 50)) blocked = true;
        if (blocked || n.fleeT > 3.5) { n.state = 'cower'; want = 0; }
        break;
      }
      case 'courier': { const c = (LV.devices || []).find(q => q.npc === n.id); if (c && c.go) { const tx = c.x - 34 * c.dir; want = clamp((tx - n.x) * 5, -110, 110); n.face = c.dir; } else if (c) n.face = sgn(c.x - n.x) || n.face; break; }
      case 'patrol': {   // a guard walking a beat with a handheld scanner
        if (n.stagger > 0) break;
        n.beat = n.beat || { a: n.home - 260, b: n.home + 260, dir: n.face || 1, wait: 0 };
        if (n.beat.wait > 0) { n.beat.wait -= dt; if (n.beat.wait <= 0) { n.beat.dir *= -1; } break; }
        n.face = n.beat.dir; want = n.beat.dir * 60 * spd;
        const end = n.beat.dir > 0 ? n.beat.b : n.beat.a, nx = n.x + want * dt;
        if ((end - n.x) * n.beat.dir < 0 || groundAt(nx) < n.y - 16 || LV.barriers.some(b => b.open < .78 && Math.abs(b.x - nx) < 14)) { want = 0; n.beat.wait = rand(1.2, 3); }
        if (nearest && nd < 52 && G.alarm && n.shoveCd <= 0) shove(n, nearest);
        break;
      }
      case 'exitLift': { const d = n.target - n.x; if (Math.abs(d) < 4) n.state = 'type'; else { want = sgn(d) * 70; n.face = sgn(d); } break; }
      case 'hunt': {
        if (n.stagger > 0 || !nearest) break;
        n.face = sgn(nearest.x - n.x); want = n.face * 150 * spd;
        if (nd < 46 && n.shoveCd <= 0 && !(n.st && n.st.stun > 0)) slam(n, nearest);
        break;
      }
    }
    if (isCritter(n)) want = critterWander(n, dt);
    const lw = isCritter(n) ? null : lureStep(n, dt); if (lw !== null) want = lw;
    if (!isCritter(n)) scannerStep(n, nearest, nd, dt);
    if (!isCritter(n)) forcesStep(n, nearest, nd, dt);
    if (!isCritter(n) && G.intro.done) pestStep(n, dt);
    if (G.intro.done || n.state !== 'inspect') { const sw = snackStep(n, dt); if (sw !== null) want = sw; accidentStep(n, dt); }   // the lab goes on living around the dish
    want *= statusSpeed(n); if (n.st && n.st.stun > 0) want = 0;
    const working = ['idle', 'type', 'mop', 'clipboard', 'inspect', 'exitLift', 'snack'].includes(n.state);
    if (working && n.type !== 'guard' && n.type !== 'specimen' && (n.state !== 'inspect' || G.intro.done)) {
      // glance around now and then, so the hive has to time its moves
      n.glance = (n.glance || rand(6, 12)) - dt;
      if (n.glance <= 0) { if (n.looking) { n.face = n.looking; n.looking = 0; n.glance = rand(7, 15); } else { n.looking = n.face; n.face = -n.face; n.glance = rand(1.4, 2.4); } }
      // evidence they can see right now
      if (nearest && !isCritter(nearest)) {
        const s2 = sees(n, nearest.x, nearest.y) * (nearest.res && nearest.res.disguise > G.time ? .25 : 1);
        if (sprinting && nd < 260) n.scared += dt * .45 * s2 * fear;                 // someone running at them
        if (G.alarm) n.scared += dt * 1.6 * s2;                                      // the alarm makes everyone look twice
        if (nearest.twitch > 0 || nearest.dashT > 0) n.scared += dt * .8 * s2 * fear; // an obvious fit or lunge
      }
      for (const c of G.corpses) if (c.pts && Math.abs(c.pts.hip.x - n.x) < 300) { const s3 = sees(n, c.pts.hip.x); if (s3) n.scared += dt * .3 * s3 * fear; }
      if (fear > 0 && n.scared >= 1 * Math.max(.4, 1 / fear) && nearest && !isCritter(nearest)) { n.state = 'alert'; n.alertT = (.45 + Math.random() * .4) / Math.max(.5, fear); n.looking = 0; if (G.stats) G.stats.spotted = (G.stats.spotted || 0) + 1; }
    }
    if (n.fly || n.mag) n.vx = lerp(n.vx, 0, clamp(dt * .3, 0, 1)); else n.vx = lerp(n.vx, want, clamp(dt * 8, 0, 1));
    // anyone chasing the hive can hop up a low step instead of standing at the foot of it
    if ((n.state === 'hunter' || n.state === 'hunt') && n.ground && Math.abs(want) > 20 && !isCritter(n)) { const rise = n.y - groundAt(n.x + sgn(want) * 16); if (rise > 12 && rise < 70) { n.vy = -Math.sqrt(2 * TUNE.gravity * X().gravity * (rise + 16)); n.ground = false; n.vx = sgn(want) * 90; } }
    devicesOnBody(n, dt, false);
    if (!n.mag) n.vy += TUNE.gravity * X().gravity * zoneGravity(n.x) * dt;
    moveBody(n, dt, true);
    if (!n.alive) continue;
    for (const v of LV.vents) if (ventActive(v, G.mtime) && Math.abs(n.x - v.x) < 34) { n.burnt = .4; toRagdoll(n, pose(n, G.time), n.vx, -100); break; }
    if (!n.alive) continue;
    if (n.type === 'specimen') for (const s of LV.sprayers) if (cycleOn(s, G.mtime) && (n.x - s.x) * s.dir > -10 && Math.abs(n.x - s.x) < s.range) { n.mist = (n.mist || 0) + dt; if (n.mist > 1.6) { toRagdoll(n, pose(n, G.time), 0, -40); break; } }
    if (n.alive && zoneAt(n.x, 'acid') && n.ground && n.y > -4 && n.type !== 'specimen') { n.acid = (n.acid || 0) + dt; if (n.acid > 3) { n.burnt = .3; toRagdoll(n, pose(n, G.time), 0, -40); } }
  }
  G.npcs = G.npcs.filter(n => n.alive);
}
function absorb(h) { if (h.armorHits > 0) { h.armorHits--; G.fx.push({ kind: 'ring', x: h.x, y: h.y - 60, r: 40, t: 0, dur: .3, c: [230, 230, 200] }); return true; } return false; }
function shove(g, h) {
  if (Math.abs(h.y - g.y) > 60) return;   // out of reach: up on a catwalk, a loft or a ladder
  g.shoveCd = .9; g.shoving = .35; g.face = sgn(h.x - g.x);
  if (!absorb(h)) h.hits++; h.stagger = .55; h.vx = sgn(h.x - g.x) * 430; h.vy = -160; h.ground = false;
  Sound.fx.shove(panOf(h.x));
  if (h.hits >= Math.max(1, Math.round(3 * TUNE.toughness)) || X().fragile) kill(h, 'crit', { vx: sgn(h.x - g.x) * 380, vy: -200, spin: sgn(h.x - g.x) * 120 });
  else injure(h, Math.random() < .5 ? 'arm' : 'leg');
  G.alarm = 1;
}
// no health bar: injuries show in how a host moves. A hurt leg limps; a second one and it crawls.
// A hurt arm hangs: it drops what it carries, pushes and lifts less and climbs slowly.
function injure(h, part) {
  if (!h.alive || h.dying || isCritter(h)) return;
  if (part === 'arm' && !h.armHurt) {
    h.armHurt = true;
    if (h.gear) { LV.pickups.push({ x: Math.round(h.x + (h.face || 1) * 18), gear: h.gear.type, dropT: G.time }); hint('A hurt arm: it drops what it was carrying', 1.8, true); h.gear = null; }
  } else if (h.limp > 0) { if (!h.crawl) { h.crawl = true; hint('Both legs gone: it drags itself along', 1.8, true); } }
  else h.limp = 1;
}
function slam(s, h) {
  s.shoveCd = 1.5; s.shoving = .5; const dir = sgn(h.x - s.x) || 1;
  if (!absorb(h)) h.hits++; h.stagger = 1; h.fly = true; h.vx = dir * rand(380, 600); h.vy = -rand(340, 520); h.ground = false; G.cam.shake = 8;
  Sound.fx.shove(panOf(h.x)); Sound.fx.roar(panOf(s.x));
  if (h.hits >= Math.max(1, Math.round(3 * TUNE.toughness)) || X().fragile) kill(h, 'crit', { vx: dir * 520, vy: -380, spin: dir * 160 });
  else injure(h, 'leg');
}

// ---------- machines, water, particles ----------
function heldOn(id) {
  const b = LV.barriers.find(q => q.id === id);
  if (b && b.needAll) { const ps = LV.plates.filter(p => p.target === id); return ps.length > 0 && ps.every(p => p.on); }
  return LV.plates.some(p => p.on && p.target === id) || LV.scales.some(s => s.on && s.target === id);
}
function worldStep(dt) {
  for (const gr of LV.grinders) { gr.busy = Math.max(0, gr.busy - dt); gr.run = Math.max(0, gr.run - dt); }
  for (const p of LV.plates) p.on = G.hosts.some(h => h.alive && !h.dying && h.held && h.task === p) || propWeightNear(p.x, 40, p.y || 0) >= .9;
  for (const s of LV.scales) {
    let w = 0;
    for (const h of G.hosts) if (h.alive && !h.dying && h.ground && Math.abs(h.x - s.x) < 52) w += weightOf(h);
    for (const h of G.npcs) if (h.alive && h.ground && Math.abs(h.x - s.x) < 52) w += weightOf(h);
    for (const r of G.corpses) if (Math.abs(r.pts.hip.x - s.x) < 52 && r.pts.hip.y > -40) w += 1;
    w += Math.round(propWeightNear(s.x, 60) * 10) / 10;
    s.weight = w; s.on = w >= s.need; s.sink = lerp(s.sink || 0, Math.min(1, w / s.need), clamp(dt * 4, 0, 1));
  }
  for (const f of LV.fans) f.off = heldOn(f.id) !== !!f.cut || f.offT > 0;
  for (const m of LV.magnets) m.off = heldOn(m.id) !== !!m.cut || m.offT > 0;
  for (const s of LV.sprayers) s.off = heldOn(s.id);
  for (const p of LV.pads) p.kick = Math.max(0, (p.kick || 0) - dt);
  for (const b of LV.barriers) {
    const prev = b.open;
    b.lockT = Math.max(0, (b.lockT || 0) - dt);
    if (b.kind === 'glass') b.open = b.broken ? 1 : clamp(b.open + (b.locked ? dt * .9 : 0), 0, 1);
    else if (b.kind === 'heavy') {
      if (b.lift) { b.open = clamp(b.open + dt * .65, 0, 1); if (b.open >= 1) { b.locked = true; b.lift = false; for (const h of G.hosts) h.lifting = false; } }
      else if (!b.locked) { b.strain = Math.max(0, (b.strain || 0) - dt); if (b.strain <= 0) for (const h of G.hosts) if (Math.abs(h.x - b.x) < 160) h.lifting = false; b.open = b.strain > 0 ? .05 + Math.sin(G.time * 30) * .01 : 0; }
    } else if (b.kind === 'magdoor') {
      const m = LV.magnets.find(q => q.id === b.magnet); b.open = clamp(b.open + (m && cycleOn(m, G.mtime) ? dt * 1.6 : -dt * 2.2), 0, 1);
    } else {
      const want = b.locked || heldOn(b.id);
      if (b.lockT > 0) b.open = clamp(b.open - dt * 2.5, 0, 1); else b.open = clamp(b.open + (want ? dt * 1.1 : -dt * 1.7), 0, 1);
    }
    if (b.open < prev && b.open < .55 && b.kind !== 'glass') for (const h of [...G.hosts, ...G.npcs]) if (h.alive && !h.dying && Math.abs(h.x - b.x) < 15 && h.y > -40) { if (h.infected) kill(h, 'crush', { vx: 0, vy: 40 }); else toRagdoll(h, pose(h, G.time), 0, 40); }
    if (b.kind !== 'glass' && Math.floor(b.open * 12) !== Math.floor(prev * 12)) Sound.fx.clank(panOf(b.x));
  }
  for (const v of LV.valves) if (G.hosts.some(h => h.alive && !h.dying && h.held && h.task === v)) { const p = LV.pools[v.pool]; p.water = Math.min(p.depth - 16, p.water + dt * 15); if (Math.random() < dt * 3) Sound.fx.valve(panOf(v.x)); }
  // presses come down on a rhythm and crush what stands under them
  for (const p of LV.presses) {
    if (p.room != null && LV.devices.some(d => d.presses && d.cut && Math.abs(d.x - p.x) < 700)) { p.down = false; p.ph = 1; continue; }
    const jam = (LV.props || []).find(q => !q.gone && Math.abs(q.x - p.x) < 30 + q.w / 2 && q.y > -10 && PROP_TYPES[q.type].hp >= 8);
    p.jam = jam ? jam.y - jam.h : 0;
    if (jam) { if (!p.jamTold) { p.jamTold = true; hint('The press jams on the ' + PROP_TYPES[jam.type].name.toLowerCase(), 2, true); Sound.fx.clank(panOf(p.x)); } p.down = false; continue; }
    const ph = ((G.mtime + p.offset) % p.period + p.period) % p.period, down = ph < .3, was = p.down; p.down = down; p.ph = ph;
    if (down && !was) for (const q of LV.props || []) if (!q.gone && Math.abs(q.x - p.x) < 30 + q.w / 2) breakProp(q, 'crush');
    if (down && !was) {
      Sound.fx.press(panOf(p.x)); if (Math.abs(p.x - G.cam.x) < 500) G.cam.shake = Math.max(G.cam.shake, 6);
      for (const h of [...G.hosts, ...G.npcs]) if (h.alive && !h.dying && Math.abs(h.x - p.x) < 34 && h.y > -70) {
        if (h.infected) kill(h, 'crush', { vx: 0, vy: 60 }); else { spray(h.x, h.y - 40, 40, 0, false); toRagdoll(h, pose(h, G.time), 0, 60); }
      }
    }
  }
  // searchlight drones: being seen locks the gate and calls security
  for (const s of LV.drones) {
    s.x = lerp(s.x0, s.x1, (Math.sin(G.time * s.speed + s.offset) + 1) / 2); s.cool = Math.max(0, (s.cool || 0) - dt);
    if (s.off > 0) { s.seen = false; continue; }
    s.seen = controllable().some(h => Math.abs(h.x - s.x) < 34 && !zoneAt(h.x, 'gas') && !masked(h));
    if (s.cool <= 0 && s.seen) {
      s.cool = 8; G.alarm = 1; const b = barrier(s.gate); if (b) b.lockT = 6; Sound.fx.alarmHit(panOf(s.x));
      hint('Spotted. Security is coming.', 2.5, true);
      const g = makeNpc({ type: 'guard', x: s.door, state: 'hunter', face: -1, extra: { post: -1 } }); G.npcs.push(g);
    }
  }
  for (const z of LV.zones) if (z.life !== undefined) z.life -= dt;
  LV.zones = LV.zones.filter(z => z.life === undefined || z.life > -1);
  for (const t of LV.tanks) if (t.leak && !t.burst && Math.random() < dt * 14) G.particles.push({ x: t.x + rand(-6, 6), y: -110 + rand(-20, 20), vx: rand(-40, 40), vy: rand(-30, 10), size: rand(1.5, 2.5), life: 1.2, kind: 'fluid', c: TANK_FX[t.fx].color });
  stepParticles(dt);
  for (const v of LV.vents) {
    if (Math.abs(v.x - G.cam.x) > 1400) continue;
    if (ventWarning(v, G.mtime) && Math.random() < dt * 22) G.particles.push({ x: v.x + rand(-14, 14), y: -4, vx: rand(-90, 90), vy: rand(-260, -120), size: 1.4, life: .4, kind: 'spark' });
    if (ventActive(v, G.mtime)) { for (let i = 0; i < 3; i++) G.particles.push({ x: v.x + rand(-22, 22), y: rand(-20, -4), vx: rand(-30, 30), vy: rand(-520, -300), size: rand(4, 9), life: rand(.35, .7), kind: 'flame' }); if (Math.random() < dt * 8) G.particles.push({ x: v.x + rand(-20, 20), y: -rand(60, 260), vx: rand(-20, 20), vy: -rand(20, 60), size: rand(6, 14), life: rand(1.5, 3), kind: 'smoke' }); }
    if (ventPhase(v, G.mtime) < ventPhase(v, G.mtime - TUNE.pace / 60)) Sound.fx.fireBurst(panOf(v.x));
  }
  for (const gr of LV.grinders) if (Math.abs(gr.x - G.cam.x) < 1200 && Math.random() < dt * (gr.run > 0 ? 40 : 3)) G.particles.push({ x: gr.x + rand(-40, 40), y: -150, vx: rand(-200, 200), vy: rand(-300, -100), size: 1.3, life: .5, kind: 'spark' });
  for (const z of LV.zones) if (Math.abs((z.x0 + z.x1) / 2 - G.cam.x) < 1200) {
    if (z.kind === 'gas' && Math.random() < dt * 30 * clamp(z.life / 4, 0, 1)) G.particles.push({ x: rand(z.x0, z.x1), y: -rand(0, 170), vx: rand(-15, 15), vy: -rand(2, 12), size: rand(22, 44), life: rand(2, 4), kind: 'gas' });
    else if (z.kind === 'acid' && Math.random() < dt * 5) G.particles.push({ x: rand(z.x0, z.x1), y: -2, vx: 0, vy: -rand(20, 40), size: rand(3, 7), life: rand(.6, 1.2), kind: 'acidsmoke' });
    else if (z.kind === 'lowg' && Math.random() < dt * 8) G.particles.push({ x: rand(z.x0, z.x1), y: -rand(0, 300), vx: 0, vy: -rand(5, 20), size: rand(1, 2), life: rand(1.5, 3), kind: 'mote' });
  }
  for (const s of LV.sprayers) if (cycleOn(s, G.mtime) && Math.abs(s.x - G.cam.x) < 1200) for (let i = 0; i < 2; i++) G.particles.push({ x: s.x + s.dir * rand(0, s.range * .2), y: -rand(150, 260), vx: s.dir * rand(240, 420), vy: rand(30, 140), size: rand(10, 22), life: rand(.5, .9), kind: 'mistpuff' });
  for (const r of G.corpses) {
    stepRagdoll(r, dt);
    if (r.burnt && r.age < 12 && Math.random() < dt * 4 * (1 - r.age / 12)) G.particles.push({ x: r.pts.hip.x + rand(-10, 10), y: r.pts.hip.y - 6, vx: rand(-8, 8), vy: -rand(20, 40), size: rand(4, 10), life: rand(1.5, 3), kind: 'smoke' });
    if (X().spores && r.h.infected && r.age < 20 && Math.random() < dt * .5) spray(r.pts.neck.x, r.pts.neck.y, 6, 0, true, 1.4);
    for (const f of LV.fans) if (cycleOn(f, G.mtime) && r.pts.hip.x > f.x0 && r.pts.hip.x < f.x1) { r.frozen = false; r.still = 0; for (const k of RD_KEYS) r.pts[k].px -= f.dir * f.strength * .00045; }
    for (const m of LV.magnets) if (cycleOn(m, G.mtime) && isMetal(r.h) && Math.abs(r.pts.hip.x - m.x) < m.range) { r.frozen = false; r.still = 0; for (const k of RD_KEYS) { r.pts[k].py += .9; r.pts[k].px += (r.pts[k].x - m.x) * .004; } }
    for (const p of LV.pads) if (Math.abs(r.pts.hip.x - p.x) < 24 && r.pts.hip.y > -20) { r.frozen = false; r.still = 0; for (const k of RD_KEYS) { r.pts[k].py += p.vy / 60; r.pts[k].px -= p.vx / 60; } p.kick = .3; Sound.fx.boing(panOf(p.x)); }
    for (const p of LV.presses) if (p.down && p.ph < 1 / 60 && Math.abs(r.pts.hip.x - p.x) < 40) { spray(r.pts.hip.x, r.pts.hip.y - 10, 30, 0, X().spores, .6); for (const k of RD_KEYS) r.pts[k].y = Math.max(r.pts[k].y, -6); }
  }
  for (const f of G.fx) f.t += dt; G.fx = G.fx.filter(f => f.t < .9);
}
const FLOATERS = { flame: 40, ember: 10, smoke: 10, acidsmoke: 10, mistpuff: 4, gas: 2, mote: 0 };
function stepParticles(dt) {
  for (const p of G.particles) {
    p.life -= dt;
    if (p.kind === 'nade') {
      const ox = p.x; p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 900 * X().gravity * dt;
      for (const b of LV.barriers) if (b.open < .78 && p.y > -b.h * (1 - b.open) && ((ox < b.x && p.x >= b.x) || (ox > b.x && p.x <= b.x))) { p.x = ox; p.vx *= -.4; }
      const gy = groundAt(p.x);
      if (p.y > gy) { p.y = gy; if (p.vy > 240) { p.vy *= -.35; p.vx *= .6; Sound.fx.clank(panOf(p.x)); } else p.life = 0; }
      if (p.life > 0 && p.life < 3.8 && G.npcs.some(n => n.alive && Math.abs(n.x - p.x) < 14 * n.W && p.y > n.y - 96 * n.H)) p.life = 0;
      if (p.life <= 0) detonate(p);
      continue;
    }
    if (FLOATERS[p.kind] !== undefined) {
      for (const f of LV.fans) if (cycleOn(f, G.mtime) && p.x > f.x0 && p.x < f.x1) p.vx = lerp(p.vx, f.dir * f.strength * 1.4, dt * 2);
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy -= FLOATERS[p.kind] * dt; continue;
    }
    if (p.kind === 'bubble') { p.y += p.vy * dt; continue; }
    if (p.kind === 'spark') { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 900 * dt; if (p.y > groundAt(p.x)) p.life = 0; continue; }
    for (const f of LV.fans) if (cycleOn(f, G.mtime) && p.x > f.x0 && p.x < f.x1) p.vx += f.dir * 900 * dt;
    const ox = p.x; p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 760 * dt * X().gravity * zoneGravity(p.x); if (p.rot !== undefined) p.rot += p.spin * dt;
    for (const b of LV.barriers) if (b.open < .78 && p.y > -b.h * (1 - b.open) && ((ox < b.x && p.x >= b.x) || (ox > b.x && p.x <= b.x))) {
      p.x = b.x - sgn(p.vx) * 2; p.vx *= -.25; if (b.kind === 'glass' && G.decals.length < 400 && p.kind === 'blood') G.decals.push({ x: b.x, y: p.y, r: p.size * 1.6, glass: true }); p.transfer = false;
    }
    // infected blood on someone is a chance, not a certainty: a few drops may get in (in the eyes, a cut) and
    // take hold a few seconds later. Nobody turns on the spot.
    if (p.transfer) for (const n of G.npcs) if (infectable(n) && Math.abs(n.x - p.x) < 13 * n.W && p.y > n.y - 96 * n.H && p.y < n.y + 4) {
      const strong = p.transfer === 2; p.transfer = false; n.bloodHits = (n.bloodHits || 0) + 1;
      if (!n.bloodT && (strong || Math.random() < (n.wound > G.time ? .3 : .06))) n.bloodT = G.time + (strong ? rand(.8, 2) : rand(3, 6));
      break; }
    const pool = poolAt(p.x), gy = pool ? Math.min(groundAt(p.x), pool.water) : groundAt(p.x);
    if (p.y > gy) {
      if (pool && gy === pool.water && pool.water < pool.depth) { p.life = 0; continue; }
      if (p.kind === 'shard' && Math.abs(p.vy) > 120) { p.y = gy; p.vy *= -.3; p.vx *= .5; continue; }
      p.y = gy; p.life = Math.min(p.life, .05);
      if (G.decals.length < 500 && p.kind !== 'shard') G.decals.push({ x: p.x, y: gy, r: p.size * rand(1.2, 2.4), chunk: p.kind === 'chunk', c: p.c });
      p.transfer = false;
    }
  }
  G.particles = G.particles.filter(p => p.life > 0);
  if (G.particles.length > 900) G.particles.splice(0, G.particles.length - 900);
}

// ---------- the opening ----------
// difficulty: the hive can start bigger
function extraHosts(zero) {
  if (LV.mode !== 'outbreak') return;
  for (let i = 0; i < TUNE.startHosts; i++) {
    const n = makeHuman(['worker', 'tech', 'researcher'][i % 3], zero.x + 30 + i * 22); n.face = -1;
    if (X().size !== 1) { n.H *= X().size; n.W *= X().size; }
    G.npcs.push(n); infect(n, zero); n.twitch = 1.2 + i * .1;
  }
}
// ---------- progress ----------
function milestones() {
  const act = controllable(); if (!act.length) return;
  const maxX = Math.max(...act.map(h => h.x));
  LV.rooms.forEach((r, i) => { if (i > 0 && maxX > r.x0 + 40 && act.every(h => h.x > r.x0 - 380)) save('room' + i); });
  for (const p of LV.posts) if (maxX > p.alarm && !G.alarm) G.alarm = 1;
  for (const e of LV.elevators) if (!e.t && maxX > e.trigger) e.t = .001;
  if (maxX > LV.end && !G.ending) G.ending = { t: 0 };
}
function elevatorStep(dt) {
  for (const e of LV.elevators) {
    if (!e.t || e.done) continue;
    e.t += dt;
    if (e.t > 2.4 && !e.spawned) {
      e.spawned = true;
      e.spawn.forEach((type, i) => G.npcs.push(makeNpc({ type, x: e.x + i * 8, state: 'exitLift', face: i % 2 ? 1 : -1, extra: { target: e.x + (i % 2 ? 70 : -55) + i * 4 } })));
      Sound.fx.clank(panOf(e.x));
    }
    if (e.t > 6) e.done = true;
  }
}

// ---------- hints ----------
let hintT = 0;
function hint(s, dur = .2, force = false) { if (!settings.hints && !force) return; G.notice = s; hintT = Math.max(hintT, dur); }
// What the hive could use right now, in the order X / B would act on it; drawn highlighted and named in the prompt.
// box: [x0, y0, x1, y1] in world units.
// ---------- the cursor as the parasite's will (Xbox browser mode) ----------
// The browser's cursor is the parasite's intent. A marker is drawn where it is; it snaps onto anything
// it can act on (a worker to infect, a host to follow, a machine to use). The hive walks toward the marker.
// A acts on whatever the marker is on (walking there first if needed); on empty space A jumps.
function hoverStep() {
  G.hover = null; Input.aim = null;
  if (!Input.steerOn() || !Input.cursor.moved || !R.S) { G.will = null; return; }
  // the will is a point in the world: it is set where the cursor points whenever the cursor moves,
  // and keeps sliding while the cursor is pushed against the edge of the screen
  const cu = Input.cursor, edge = cu.x < innerWidth * .07 ? -1 : cu.x > innerWidth * .93 ? 1 : 0;
  if (!G.will || cu.moved !== G.willT || edge) { const [wx, wy] = screenToWorld(cu.x, cu.y); G.will = { x: wx + edge * 60, y: wy }; G.willT = cu.moved; }
  const cx = G.will.x, cy = G.will.y, Z = R.S * G.cam.zoom, snap = 70 / Z;
  const act = controllable(), cands = [];
  const add = (kind, o, x, y, label) => { const d = Math.hypot(x - cx, (y - cy) * .8); if (d < snap) cands.push({ kind, o, x, y, label, d }); };
  if (!G.intro.done) {
    const I = G.intro, r = introWatcher();
    if (r && I.act && I.act[1] && /cut|face/.test(I.act[0])) add('contact', r, r.x, r.y - 55 * r.H, I.act[0]);
    for (const it of I.items || []) if (!it.used && !it.gone) add('introItem', it, it.x, it.fly ? (it.y || -60) : -60, INTRO_ITEMS[it.type].label);
    // out of the dish the whole lab is in play: food anywhere, people (from below), the dead
    for (const d of LV.devices || []) if (DEVICES[d.type].food && !d.eaten && !d.tainted && Math.abs(d.x - I.px) < 700) add('introGo', d, d.x, -58, DEVICES[d.type].name);
    for (const n of G.npcs) if (infectable(n) && !isCritter(n) && Math.abs(n.x - I.px) < 700) add('introGo', n, n.x, n.y - 30 * n.H, n.state === 'out' ? 'Out cold' : n.type === 'researcher' ? 'Researcher' : n.type === 'tech' ? 'Technician' : 'Worker');
    for (const c of G.corpses) if (c.h && !c.h.infected && !isCritter(c.h)) add('introGo', c, c.pts.hip.x, -8, 'A body');
    add('dish', null, LV.dish, -60, '');
  } else {
    for (const h of act) add('host', h, h.x, h.y - 50 * h.H, h === G.leader ? 'Follow the whole hive' : 'Follow this host');
    for (const n of G.npcs) if (infectable(n) && !isCritter(n)) { const w = act.map(h => exposure(n, h)).find(Boolean); add('npc', n, n.x, n.y - 50 * n.H, w ? WAY_TEXT[w] : n.type === 'guard' && !n.suitOff ? 'Suited: no way in' : 'Not exposed yet'); }
    for (const d of LV.devices || []) { const D = DEVICES[d.type], lb = devLabel(d); if (lb && !d.broken) add('use', d, d.x, (d.y || -60), lb); }
    for (const a of LV.annexes || []) { if (act.some(h => annexOf(h.x) === a)) add('use', a, a.x0 + 70, -60, 'Back out'); else add('use', a, a.door, -60, 'Go through the door'); }
    for (const c of G.npcs) if (isCritter(c) && c.alive) add('use', c, c.x, c.y - 10, CRITTERS[c.type].label);
    for (const c of G.corpses) if (c.h && !c.h.infected && !CRITTERS[c.h.type] && !c.h.shell && (c.burnt || 0) <= .8) add('use', c, c.pts.hip.x, c.pts.hip.y - 10, 'Reanimate the body');
    const f = G.focus; if (f) add('use', f.o, (f.box[0] + f.box[2]) / 2, (f.box[1] + f.box[3]) / 2, f.label);
    for (const p of LV.pickups || []) if (!p.taken) add('use', p, p.x, -20, 'Pick up');
    for (const t of LV.tanks) if (!t.burst) add('use', t, t.x, -100, 'Smash the tank');
    for (const b of LV.buttons) if (!barrier(b.barrier).locked) add('use', b, b.x, -57, 'Press');
    for (const gr of LV.grinders) if (!gr.busy) add('use', gr, gr.x, -120, 'Feed a host to the machine');
  }
  cands.sort((p, q) => p.d - q.d);
  G.hover = cands[0] || { kind: 'none', x: cx, y: cy, label: '' };
}
// walk the hive toward the will (world space, so the camera following the hive never makes it chase)
function willStep(inp) {
  const hv = G.hover; if (!hv || inp.x || UI.screen !== 'play' || !G.intro.done) { G.willMove = 0; return; }
  if (hv.kind === 'host') { G.willMove = 0; return; }       // pointing at your own hive: stand still
  const c = controllable(); if (!c.length) return;
  const lx = G.leader && c.includes(G.leader) ? G.leader.x : c.reduce((a, h) => a + h.x, 0) / c.length;
  const tx = hv.kind === 'none' ? hv.x : hv.x - Math.sign(hv.x - lx) * 30;   // stop just short of a target
  const d = tx - lx, start = G.willMove ? 14 : 34;            // hysteresis: no twitching around the point
  if (Math.abs(d) < start) { G.willMove = 0; return; }
  G.willMove = Math.sign(d);
  inp.x = Math.sign(d) * clamp(Math.abs(d) / 160, .3, 1); inp.fromCursor = true;
  if (Math.abs(d) > 520) inp.sprint = true;
}
function pickAt(wx, wy) {
  const hit = h => Math.abs(h.x - wx) < 20 * h.W + 10 && wy > h.y - 108 * h.H && wy < h.y + 10;
  return { host: controllable().find(hit), npc: G.npcs.find(n => hit(n) && !n.dead) };
}
function cursorClicks(inp) {
  const list = Input.clicks.splice(0); if (!list.length) return;
  for (const c of list) {
    if (UI.screen === 'pause') { const [wx, wy] = screenToWorld(c.x, c.y), { host } = pickAt(wx, wy); if (host) { G.leader = host; Sound.fx.ui(); } continue; }
    if (!G.intro.done) {   // before the hive: a click on the parasite (or on the thing it is next to) acts; anywhere else sets where it crawls
      const I = G.intro, hv = G.hover, [wx, wy] = screenToWorld(c.x, c.y);
      if (I.fly) { inp.interact = true; continue; }
      const onIt = Math.hypot(wx - I.px, (wy - (I.py || 0)) * .7) < 34;
      if (onIt || (hv && hv.kind === 'contact') || (hv && I.act && I.act[1] && Math.abs(hv.x - I.px) < 30)) { inp.interact = true; continue; }
      const tx = hv && (hv.kind === 'introItem' || hv.kind === 'introGo') ? hv.x : wx, ty = hv && (hv.kind === 'introItem' || hv.kind === 'introGo') ? hv.y : wy;
      I.goal = clamp(tx, 30, 1000); I.goalY = ty < -34 && benchAt(I.goal) ? BENCH_TOP : 0;
      continue;
    }
    const hv = G.hover;
    if (hv && hv.kind === 'host') { G.leader = hv.o === G.leader ? null : hv.o; hint(G.leader ? 'Following this host' : 'Following the whole hive', 1.4, true); continue; }
    if (hv && (hv.kind === 'npc' || hv.kind === 'use')) {
      if (G.focus && G.focus.o === hv.o) inp.interact = true;      // already in reach: do it now
      else { G.walkTo = { x: hv.x, o: hv.o, t: 0 }; Sound.fx.ui(); }   // walk there, then do it
      continue;
    }
    inp.jump = true; G.clickHold = .24;
  }
}
function walkToStep(inp, dt) {
  const w = G.walkTo; if (!w) return;
  w.t += dt;
  const c = controllable(); if (!c.length || w.t > 8) { G.walkTo = null; return; }
  if (w.o && G.focus && G.focus.o === w.o) { inp.interact = true; G.walkTo = null; return; }   // arrived: act
  if (w.o && w.o.dead) { G.walkTo = null; return; }
  if (w.o && w.o.x != null) w.x = w.o.x;
  const lx = c.reduce((a, h) => a + h.x, 0) / c.length;
  if (inp.x && !inp.fromCursor) { G.walkTo = null; return; }      // the player took over
  if (Math.abs(w.x - lx) < 20 && !w.o) { G.walkTo = null; return; }
  inp.x = Math.sign(w.x - lx) * (Math.abs(w.x - lx) > 160 ? 1 : .6); inp.fromCursor = false;
}
function focusStep() {
  const act = controllable(); G.focus = null; G.nearby = [];
  if (!act.length || G.mode !== 'play' || !G.intro.done) return null;
  const dist = x => Math.min(...act.map(h => Math.abs(h.x - x)));
  const near = (x, d) => dist(x) < d;
  const find = (list, d, ok = () => true) => list.find(o => ok(o) && near(o.x, d));
  const pick = (o, box, key, label) => ({ o, box, key, label });
  let o, f = null;
  const npc = G.npcs.filter(n => infectable(n) && near(n.x, 66) && act.some(h => exposure(n, h))).sort((a, b) => dist(a.x) - dist(b.x))[0];
  const dv = nearDevice(act);
  if (npc) { const h = act.slice().sort((a, b) => Math.abs(a.x - npc.x) - Math.abs(b.x - npc.x))[0]; f = pick(npc, [npc.x - 16 * npc.W, npc.y - 100 * npc.H, npc.x + 16 * npc.W, npc.y], 'X', WAY_TEXT[exposure(npc, h)] || 'Infect'); }
  else {
    // the X prompt shows what a press would do: the nearest usable thing, as interact() decides
    const cands = [];
    if (act.some(h => !isCritter(h))) { const q = (LV.pickups || []).filter(p => !p.taken && act.some(h => !isCritter(h) && Math.abs(h.x - p.x) < 60)).sort((p1, p2) => dist(p1.x) - dist(p2.x))[0]; if (q) { const c = act.find(h => h.gear); cands.push({ d: dist(q.x) - 6, f: pick(q, [q.x - 22, -40, q.x + 22, 0], 'X', 'Pick up the ' + GEAR[q.gear].name.toLowerCase() + (c ? ' (drops the ' + GEAR[c.gear.type].name.toLowerCase() + ')' : '') + '  ·  or walk past') }); } }
    if (dv) cands.push({ d: dist((dv.box[0] + dv.box[2]) / 2), f: pick(dv.o, dv.box, 'X', dv.label) });
    if ((o = find(LV.grinders, 100, g => !g.busy))) cands.push({ d: dist(o.x) - 25, f: pick(o, [o.x - 92, -266, o.x + 102, 0], 'X', act.length > 1 ? 'Feed a host to the machine' : 'Feed the last host to the machine') });
    if ((o = find(LV.buttons, 84, b => !barrier(b.barrier).locked))) cands.push({ d: dist(o.x) - 25, f: pick(o, [o.x - 11, -73, o.x + 11, -41], 'X', 'Press') });
    if ((o = find(LV.tanks, 62, t => !t.burst))) cands.push({ d: dist(o.x) - 25, f: pick(o, [o.x - 43, -296, o.x + 43, 0], 'X', 'Smash the tank') });
    if ((o = bodyNear(act))) { const x = o.pts.hip.x; cands.push({ d: cands.length ? 40 : 0, f: pick(o, [x - 40, -30, x + 40, 0], 'X', 'Reanimate the body') }); }
    cands.sort((p1, p2) => p1.d - p2.d); if (cands.length) f = cands[0].f;
  }
  if (f) { /* chosen above */ }
  // B prompts only when B would really do it; otherwise say what is missing, with no button shown
  else if ((o = find(LV.plates, 90, p => !p.on))) { const box = [o.x - 37, (o.y || 0) - 8, o.x + 37, (o.y || 0) + 1];
    if (!act.some(h => Math.abs(h.y - (o.y || 0)) <= 50)) f = pick(o, box, '', 'Too high. Something has to get up there and stay');
    else if (act.length < 2) f = pick(o, box, '', 'Needs a weight left on it: push a crate on, or bring a second host to leave here');
    else f = pick(o, box, 'B', 'Leave a host on the switch'); }
  else if ((o = find(LV.valves, 90, v => LV.pools[v.pool].water < 60))) f = pick(o, [o.x - 13, -71, o.x + 13, -45], act.length < 2 ? '' : 'B', act.length < 2 ? 'A host has to stay at the valve: bring a second one' : 'Leave a host at the valve');
  else if ((o = find(LV.scales, 90, s => !s.on))) f = pick(o, [o.x - 57, -10, o.x + 57, 4], act.length < 2 ? '' : 'B', (act.length < 2 ? 'Too light alone. Bring more hosts or push a crate on  ' : 'Weigh it down  ') + o.weight + ' / ' + o.need);
  else if ((o = find(LV.barriers, 150, b => b.kind === 'heavy' && !b.locked))) f = pick(o, [o.x - 42, -o.h, o.x + 42, 0], 'X', 'Lift together (' + o.need + ')');
  else { const hh = G.hosts.find(h => h.held && act.some(a => Math.abs(h.x - a.x) < 110)); if (hh) f = pick(hh, [hh.x - 16, hh.y - 100 * hh.H, hh.x + 16, hh.y], 'B', 'Take the host back'); }
  G.focus = f;
  // fainter marks on anything usable a little further off
  const add = (list, ok, box) => { for (const q of list) if (ok(q) && near(q.x, 300) && (!f || f.o !== q)) G.nearby.push(box(q)); };
  add(G.npcs, n => infectable(n) && act.some(h => exposure(n, h)), n => [n.x - 16 * n.W, n.y - 100 * n.H, n.x + 16 * n.W, n.y]);
  add(LV.buttons, b => !barrier(b.barrier).locked, q => [q.x - 11, -73, q.x + 11, -41]);
  add(LV.tanks, t => !t.burst, q => [q.x - 43, -296, q.x + 43, 0]);
  add(LV.plates, p => !p.on, q => [q.x - 37, (q.y || 0) - 8, q.x + 37, (q.y || 0) + 1]);
  add(LV.valves, v => LV.pools[v.pool].water < 60, q => [q.x - 13, -71, q.x + 13, -45]);
  add(LV.scales, s => !s.on, q => [q.x - 57, -10, q.x + 57, 4]);
  add(LV.grinders, g => !g.busy, q => [q.x - 92, -266, q.x + 102, 0]);
  return f;
}
function contextHints() {
  const f = focusStep();
  if (!f || !settings.hints || hintT > .25) return;
  hint((f.key ? btnName(f.key === 'B' ? 'hold' : 'interact') + '  ' : '') + f.label);
}

// ---------- camera ----------
function cameraStep(dt) {
  const c = G.cam;
  if (!G.intro.done) {
    const k = smooth(clamp(G.intro.t / 4.5, 0, 1));
    const I = G.intro, fx = I.fly ? I.fly.x : I.px, roam = Math.abs(fx - LV.dish) > 90 || I.py > -10 || I.fly;
    // the camera stays on the dish while the parasite is in it, and eases over to follow when it goes exploring:
    // one blend, moved slowly, so climbing or dropping never jolts the view
    I.camK = clamp((I.camK || 0) + (roam ? dt : -dt) * .7, 0, 1); const ck = smooth(I.camK);
    const fy = I.fly ? I.fly.y + 40 : (I.py != null ? I.py : -52);
    const tx = lerp(LV.dish + 30 - k * 10, fx, ck), ty = lerp(-150, -95, k) + ck * ((fy + 52) * .55), tz = lerp(1.0, lerp(1.9, 1.55, ck), k);
    c.x = lerp(c.x, tx, clamp(dt * 1.6, 0, 1)); c.y = lerp(c.y, ty, clamp(dt * 1.4, 0, 1)); c.zoom = lerp(c.zoom, tz, clamp(dt * 1.2, 0, 1));
  } else if (G.ending) {
    const k = smooth(clamp(G.ending.t / 6, 0, 1));
    c.x = lerp(c.x, LV.end + 380, dt * .6); c.y = lerp(c.y, -260, dt * .5); c.zoom = lerp(c.zoom, .55, dt * .45 * (1 + k));
  } else {
    const act = controllable(), ref = act.length ? act : living();
    if (G.reveal) { G.reveal.t += dt; if (G.reveal.t > 2.6 || (G.reveal.t > .4 && G.input && Math.abs(G.input.x || 0) > .3)) G.reveal = null; }   // moving the stick cuts it short   // a new floor: a slow look ahead, then back
    if (G.reveal && G.reveal.t < 2.2) { c.x = lerp(c.x, G.reveal.x, clamp(dt * 1.1, 0, 1)); c.zoom = lerp(c.zoom, .7, clamp(dt * .9, 0, 1)); c.y = lerp(c.y, -190, clamp(dt, 0, 1)); }
    else if (ref.length) {
      const xs = ref.map(h => h.x), avg = xs.reduce((a, b) => a + b, 0) / xs.length, mean = G.leader && (ref.includes(G.leader) || G.leader.job) ? lerp(avg, G.leader.x, .75) : avg, span = Math.max(...xs) - Math.min(...xs);
      const my = Math.min(0, ref.reduce((a, h) => a + h.y, 0) / ref.length);
      c.x = lerp(c.x, mean + (G.lastDir || 1) * 70, clamp(dt * 2.2, 0, 1));
      c.y = lerp(c.y, -150 + my * .7 + (G.zoomLvl || 0) * 38, clamp(dt * 2, 0, 1));   // closer in, keep the feet in frame
      const auto = clamp(1.28 - span * .0007 - (living().length - 1) * .035, .62, 1.28), zl = G.zoomLvl || 0;
      c.zoom = lerp(c.zoom, zl ? clamp(Math.max(auto, .9) * (zl === 1 ? 1.4 : 1.9), 1, 2.3) : auto, dt * 1.4);
    }
  }
  c.shake = Math.max(0, c.shake - dt * 18);
  // which hosts are on screen: zoomed in, the ones outside the view stop taking orders
  if ((G.zoomLvl || 0) > 0 && typeof R !== 'undefined' && R.S && R.W) {
    const half = R.W / 2 / (R.S * c.zoom) - 12;
    for (const h of G.hosts) h.outView = Math.abs(h.x - c.x) > half;
    if (!G.hosts.some(h => !h.outView && isControl(h))) { const near = G.hosts.filter(isControl).sort((a, b) => Math.abs(a.x - c.x) - Math.abs(b.x - c.x))[0]; if (near) near.outView = false; }
  }
}

// ---------- one tick ----------
function step(dt) {
  const inp = G.input;
  G.time += dt; G.mtime += dt * TUNE.pace;
  if (hintT > 0) hintT -= dt; else G.notice = '';
  laterStep();
  hoverStep(); cursorClicks(inp); willStep(inp); if (G.clickHold > 0) G.clickHold -= dt;
  if (G.leader && !controllable().includes(G.leader) && !(G.leader.alive && !G.leader.dying && G.leader.job)) G.leader = null;
  walkToStep(inp, dt);
  if (!G.intro.done) introStep(dt, inp);
  hiveStep(dt, G.intro.done && !G.ending ? inp : { x: 0, y: 0 });
  entryStep(dt);
  npcStep(dt);
  elevatorStep(dt);
  worldStep(dt);
  zonesStep(dt); projStep(dt); propsStep(dt); devicesStep(dt); laddersStep(dt); containmentStep(dt); if (typeof world2Step === "function") world2Step(dt); creaturesStep(dt);
  if (G.flash > 0) G.flash = Math.max(0, G.flash - dt * 1.5); if (G.fade > 0) G.fade = Math.max(0, G.fade - dt * 1.4);
  gearStep(dt);
  if (G.intro.done) { milestones(); contextHints(); }
  if (G.ending) { G.ending.t += dt; for (const h of G.hosts) if (isControl(h)) { h.vx = lerp(h.vx, 55, dt * 2); h.face = 1; } }
  for (const h of G.hosts) animate(h, dt); for (const n of G.npcs) animate(n, dt);
  cameraStep(dt);
  const carriers = G.hosts.length || G.particles.some(p => p.transfer) || (!G.intro.done && !G.intro.dead);
  if (!carriers) { G.over += dt; if (G.over > 1.6) { G.over = 0; if (LV.mode === 'outbreak' && TUNE.ironman) { const r = (G.stats.restarts || 0) + 1, best = Math.max(G.stats.bestDepth || 0, G.depth || 0); newWorld(buildOutbreak(TUNE.seed || (Math.random() * 1e6 | 0))); G.stats.restarts = r; G.stats.bestDepth = best; G.mode = 'play'; hint('The hive is gone. A new dish, a new facility.', 3, true); } else if (typeof onHiveLost === 'function') onHiveLost(); else restore(); } } else G.over = Math.max(0, G.over - dt * 2);
}

function onFootstep(h, speed) {
  if (Math.abs(h.x - G.cam.x) > 800 || G.mode !== 'play') return;
  Sound.fx.step(panOf(h.x), feetWet(h), clamp(speed / 200, 0, 1) + (h.type === 'guard' || h.type === 'specimen' ? .5 : 0), Math.max(1, G.hosts.length));
}
function onLand(h, air) { if (air > .25 && Math.abs(h.x - G.cam.x) < 800 && G.mode === 'play') { if (h === G.leader && air > .45) Input.rumble(clamp(air * .5, .15, .6), .2, 90); Sound.fx.land(panOf(h.x), clamp(air, 0, 1)); if (feetWet(h)) Sound.fx.splash(panOf(h.x)); } }
function audioEnv() {
  const cx = G.cam.x, lead = controllable()[0], near = (x, r) => clamp(1 - Math.abs(cx - x) / r, 0, 1), mx = a => a.length ? Math.max(...a) : 0;
  const th = themeAt(cx);
  return {
    on: G.mode === 'play' && !G.paused || G.mode === 'menu',
    indoor: !th.outdoor,
    grind: mx(LV.grinders.map(g => near(g.x, 800) * (g.run > 0 ? 1 : .35))),
    water: mx(LV.pools.map(p => near((p.x0 + p.x1) / 2, 900) * (p.water < p.depth - 20 ? 1 : .3))),
    fire: mx(LV.vents.map(v => near(v.x, 700) * (ventActive(v, G.mtime) ? 1 : .2))),
    wind: mx([...LV.fans.map(f => near(f.x, 800) * (cycleOn(f, G.mtime) ? 1 : 0)), ...LV.sprayers.map(s => near(s.x, 600) * (cycleOn(s, G.mtime) ? .5 : 0))]),
    hum: mx(LV.magnets.map(m => near(m.x, 700) * (cycleOn(m, G.mtime) ? 1 : 0))),
    rain: th.outdoor ? 1 : 0,
    alarm: !!(G.alarm && G.mode === 'play' && (LV.posts.some(p => near(p.x, 900) > 0) || LV.drones.some(s => near(s.x, 900) > 0))),
    underwater: !!(lead && headUnder(lead)),
    lonely: G.mode === 'play' && G.intro.done && living().length === 1
  };
}

// ---------- gear and mutations (Outbreak) ----------
// Everything here hits whoever is in the way, the hive included.
const ABILITIES = {
  rupture: { name: 'Rupture', cd: 9, tip: 'The front host bursts: anyone right beside it may catch it a few seconds later' },
  pounce: { name: 'Pounce', cd: 6, tip: 'The front host leaps and lands on whoever is there' },
  shriek: { name: 'Shriek', cd: 10, tip: 'Staff freeze in terror; hosts nearby stagger' },
  lash: { name: 'Lash', cd: 7, tip: 'A tendril drags the nearest person into the hive' }
};
function friendly(h, vx, vy) { if (h.alive && !h.dying) { if (absorb(h)) { h.vx = vx * .5; h.vy = vy * .5; h.ground = false; h.fly = true; h.stagger = .6; return; } kill(h, 'friendly', { vx, vy, spin: vx * .2 }); } }
function bodiesNear(x, y, r, except) { return [...G.hosts, ...G.npcs].filter(b => b !== except && b.alive && !b.dying && Math.abs(b.x - x) < r && Math.abs(b.y - 50 - y) < r); }
function carrier(act) { const dir = G.lastDir || 1, c = act.filter(h => h.gear); return c.sort((a, b) => (b.x - a.x) * dir)[0] || null; }
function frontHost(act) { const dir = G.lastDir || 1; return act.slice().sort((a, b) => (b.x - a.x) * dir)[0]; }
function pickUp(act) {
  for (const p of LV.pickups) {
    if (p.taken) continue;
    const h = act.filter(a => !isCritter(a) && (!a.armHurt || ITEMS[p.gear].cat === 'buff') && Math.abs(a.x - p.x) < 60).sort((a, b) => Math.abs(a.x - p.x) - Math.abs(b.x - p.x))[0];
    if (!h) continue;
    const def = ITEMS[p.gear]; p.taken = true; G.stats.items = (G.stats.items || 0) + 1;
    (G.seenItems = G.seenItems || {})[p.gear] = 1;
    if (def.cat === 'buff') { applyBuff(p.gear, act); return true; }
    if (h.gear) LV.pickups.push({ x: h.x - h.face * 30, gear: h.gear.type });
    h.gear = { type: p.gear, ammo: Math.max(1, Math.round(def.ammo * TUNE.ammo)) };
    const how = def.cat === 'melee' ? btnName('strike') + ' swings it' : btnName('use') + ' uses it';
    hint(def.name + ' · ' + how + (def.tip ? ' · ' + def.tip : ''), 3.5, true); Sound.fx.clank(panOf(h.x));
    return true;
  }
  return false;
}
function useGear(act) {
  const c = carrier(act);
  if (c) { c.gearT = G.time; if (ITEMS[c.gear.type].cat === 'legacy') fireGear(c); else useItem(c); witness(c.x, .9, c.y); return; }
  const ab = LV.ability; if (!ab) return;
  if ((G.abilityCd || 0) > 0) { hint(ABILITIES[ab].name + ' recovering', 1, true); return; }
  G.abilityCd = ABILITIES[ab].cd * TUNE.cooldown; useAbility(ab, act); witness(act[0].x, 1.1, act[0].y);
}
function fireGear(c) {
  const type = c.gear.type, dir = c.face || 1, J = pose(c, G.time), hx = J.handF[0], hy = J.handF[1];
  c.gear.ammo--; c.shoving = .25; G.stats.shots = (G.stats.shots || 0) + 1;
  if (type === 'rifle') {
    let end = hx + dir * 620;
    for (const b of LV.barriers) if (b.open < .78 && (b.x - hx) * dir > 0 && Math.abs(b.x - hx) < Math.abs(end - hx)) end = b.x;
    const hit = [...G.hosts, ...G.npcs].filter(b => b !== c && b.alive && !b.dying && (b.x - hx) * dir > -6 && Math.abs(b.x - hx) < Math.abs(end - hx) && hy > b.y - 100 * b.H && hy < b.y + 4).sort((a, b) => Math.abs(a.x - hx) - Math.abs(b.x - hx));
    for (const b of hit) {
      if (b.type === 'guard' && !b.suitOff || b.armor) { end = b.x; b.stagger = .6; b.vx = dir * 200; Sound.fx.clank(panOf(b.x)); break; }
      spray(b.x, hy, 14, dir, false, .6);
      if (b.infected) friendly(b, dir * 420, -160); else if (b.type === 'specimen') { b.stagger = 1; b.vx = dir * 260; } else infect(b, null);
    }
    for (const t of LV.tanks) if (!t.burst && (t.x - hx) * dir > 0 && Math.abs(t.x - hx) < Math.abs(end - hx)) smashTank(t, null);
    G.fx.push({ kind: 'beam', x0: hx, y0: hy, x1: end, y1: hy, t: 0, dur: .35 }); spray(end, hy, 16, -dir, false, .5);
    Sound.fx.shoot(panOf(hx)); G.cam.shake = Math.max(G.cam.shake, 4);
  } else if (type === 'grenade' || type === 'gasnade') {
    G.particles.push({ kind: 'nade', x: hx, y: hy, vx: dir * 380 + c.vx * .5, vy: -330, life: 4, size: 5, gas: type === 'gasnade', c: type === 'gasnade' ? [74, 106, 58] : [106, 42, 48], owner: c });
    Sound.fx.twitch(panOf(hx));
  } else if (type === 'prod') {
    let from = c, x0 = hx, y0 = hy; const hitSet = new Set([c]);
    let next = [...G.npcs, ...G.hosts].filter(b => !hitSet.has(b) && b.alive && !b.dying && (b.x - c.x) * dir > 0 && Math.abs(b.x - c.x) < 110).sort((a, b) => Math.abs(a.x - c.x) - Math.abs(b.x - c.x))[0];
    for (let k = 0; k < 6 && next; k++) {
      const b = next; hitSet.add(b); const by = b.y - 60 * b.H;
      G.fx.push({ kind: 'zap', x0, y0, x1: b.x, y1: by, t: 0, dur: .4 }); x0 = b.x; y0 = by;
      if (b.infected) friendly(b, sgn(b.x - from.x) * 200, -120);
      else { b.stagger = 2.2; if (b.type === 'guard' || b.armor) { b.suitOff = true; b.armor = false; if (b.state === 'guard' || b.state === 'hunter') b.state = 'cower'; } else if (b.state !== 'out' && b.type !== 'specimen') b.state = 'cower'; }
      from = b;
      next = [...G.npcs, ...G.hosts].filter(o => !hitSet.has(o) && o.alive && !o.dying && Math.abs(o.x - b.x) < 150).sort((p, q) => Math.abs(p.x - b.x) - Math.abs(q.x - b.x))[0];
    }
    if (hitSet.size === 1) G.fx.push({ kind: 'zap', x0: hx, y0: hy, x1: hx + dir * 50, y1: hy + rand(-10, 10), t: 0, dur: .25 });
    Sound.fx.zap(panOf(hx));
  } else if (type === 'blower') {
    for (const b of [...G.hosts, ...G.npcs]) if (b !== c && b.alive && !b.dying && (b.x - c.x) * dir > 0 && Math.abs(b.x - c.x) < 300) {
      const k = 1 - Math.abs(b.x - c.x) / 300; b.vx = dir * (300 + 520 * k) / weightOf(b); b.vy = -(180 + 260 * k) / weightOf(b); b.ground = false; b.fly = true; b.stagger = .5; b.held = false; b.task = null;
    }
    for (const r of G.corpses) if ((r.pts.hip.x - c.x) * dir > 0 && Math.abs(r.pts.hip.x - c.x) < 300) { r.frozen = false; r.still = 0; for (const k of RD_KEYS) { r.pts[k].px -= dir * 9; r.pts[k].py += 6; } }
    for (const p of G.particles) if ((p.x - c.x) * dir > 0 && Math.abs(p.x - c.x) < 300) p.vx += dir * 500;
    G.fx.push({ kind: 'gust', x: hx, y: hy, dir, t: 0, dur: .6 }); Sound.fx.gust(panOf(hx));
  }
  if (c.gear.ammo <= 0) { hint(GEAR[type].name + ' is empty', 1.5, true); c.gear = null; }
}
function detonate(p) {
  const x = p.x, y = p.y - 20;
  G.fx.push({ kind: 'ring', x, y, r: 170, t: 0, dur: .6, c: p.gas ? [150, 210, 100] : [255, 70, 90] });
  if (p.gas) { LV.zones.push({ kind: 'gas', x0: x - 170, x1: x + 170, life: 10, born: G.time }); Sound.fx.gust(panOf(x)); return; }
  Sound.fx.boom(panOf(x)); G.cam.shake = Math.max(G.cam.shake, 10);
  spray(x, y, 90, 0, true, 1.7); chunks(x, y, 4, 1); chunks(x, y, 4, -1);
  for (const b of bodiesNear(x, y, 170)) {
    const d = Math.abs(b.x - x), dir = sgn(b.x - x) || 1;
    if (b.infected) { if (d < 75) friendly(b, dir * 480, -380); else { b.vx = dir * 360; b.vy = -260; b.ground = false; b.fly = true; b.stagger = .6; } }
    else if (infectable(b)) infect(b, null);
    else { b.vx = dir * 300; b.vy = -200; b.ground = false; b.fly = true; b.stagger = .8; }
  }
  for (const t of LV.tanks) if (!t.burst && Math.abs(t.x - x) < 120) smashTank(t, null);
}
function useAbility(ab, act) {
  const f = G.leader && act.includes(G.leader) ? G.leader : frontHost(act), dir = G.lastDir || 1;   // the host you have, else the one in front
  if (ab === 'rupture') {
    if (act.length < 2) { hint('The last host cannot burst', 1.5, true); G.abilityCd = 0; return; }
    // a burst, not a bomb: the blood reaches the people right beside it, and only some of it takes
    const J = pose(f, G.time); spray(J.neck[0], J.neck[1], 45, 0, true, .8); spray(J.neck[0], J.neck[1], 18, dir, true, .55); chunks(f.x, f.y - 60, 6, dir);
    G.fx.push({ kind: 'ring', x: f.x, y: f.y - 60, r: 70, t: 0, dur: .5 }); Sound.fx.grinder(panOf(f.x)); G.cam.shake = 12;
    kill(f, 'rupture', { vx: 0, vy: -200 });
  } else if (ab === 'pounce') {
    f.vx = dir * 520; f.vy = -520; f.ground = false; f.pounce = true; f.fly = true; Sound.fx.twitch(panOf(f.x));
  } else if (ab === 'shriek') {
    G.fx.push({ kind: 'ring', x: f.x, y: f.y - 80, r: 420, t: 0, dur: .8, c: [255, 120, 140] }); Sound.fx.roar(panOf(f.x)); G.cam.shake = 6;
    for (const n of G.npcs) if (Math.abs(n.x - f.x) < 420 && !walled(n.x, f.x)) { n.stagger = 2.5; if (n.state !== 'out' && n.type !== 'specimen') n.state = 'cower'; if (n.state === 'hunt') n.stagger = 1.2; }
    for (const h of act) if (h !== f && Math.abs(h.x - f.x) < 110) h.stagger = .7;
  } else if (ab === 'lash') {
    const n = G.npcs.filter(o => infectable(o) && Math.abs(o.x - f.x) < 300 && !walled(o.x, f.x)).sort((a, b) => Math.abs(a.x - f.x) - Math.abs(b.x - f.x))[0];
    if (!n) { hint('Nobody in reach', 1, true); G.abilityCd = 1; return; }
    n.vx = sgn(f.x - n.x) * 520; n.vy = -240; n.ground = false; n.fly = true; n.stagger = .9; n.state = 'cower';
    G.fx.push({ kind: 'tendril', a: f, b: n, t: 0 }); Sound.fx.infect(panOf(n.x));
    // anyone standing between gets knocked aside
    for (const h of act) if (h !== f && (h.x - f.x) * (n.x - f.x) > 0 && Math.abs(h.x - f.x) < Math.abs(n.x - f.x)) { h.stagger = .5; h.vy = -150; h.ground = false; }
  }
}
function gearStep(dt) {
  G.abilityCd = Math.max(0, (G.abilityCd || 0) - dt);
  for (const h of G.hosts) if (h.pounce && h.alive && !h.dying && h.ground) {
    h.pounce = false; G.cam.shake = Math.max(G.cam.shake, 6); Sound.fx.land(panOf(h.x), 1);
    for (const b of bodiesNear(h.x, h.y - 50, 46, h)) { if (b.infected) friendly(b, h.face * 200, -100); else if (infectable(b)) infect(b, h); else { b.stagger = 1; b.vx = h.face * 260; } }
  }
}

// D-pad up: every host drops what it is doing and follows you (switch holders too)
function rally() {
  G.squad = 'all'; let n = 0;
  for (const h of G.hosts) if (h.alive && !h.dying) { if (h.job || h.held) n++; h.job = null; h.held = false; h.task = null; h.straggle = true; }
  hint('Everyone, with me' + (n ? ' (' + n + ' called back)' : ''), 1.6, true); Sound.fx.ui();
}
// D-pad down: split up. Hosts with a job go and do it, the rest wait where they are; you keep only the host you follow
function splitUp() {
  if (!G.leader || !G.leader.alive) { const c = G.hosts.filter(isControl); G.leader = c.sort((a, b) => Math.abs(a.x - G.cam.x) - Math.abs(b.x - G.cam.x))[0] || null; }
  G.squad = 'solo';
  const jobs = G.hosts.filter(h => h.alive && h.job).length;
  hint('Split up: ' + (jobs ? jobs + ' off to their jobs, ' : '') + 'you have one host. ' + btnName('rally') + ' brings everyone back', 2.4, true); Sound.fx.ui();
}

// ---------- getting in takes time ----------
// Infecting someone is not instant. The host latches on and the parasite works its way in: quicker into someone
// out cold, slowest past a turned back. If they turn round and see it before it is done, they tear free.
const ENTRY_TIME = { out: .8, stun: 1.0, hurt: 1.2, blind: 1.3, busy: 1.7, sneak: 2.0, touch: 0 };   // sneak: from behind, unseen, while they walk
function startEntry(n, h) {
  const way = exposure(n, h) || 'sneak', need = ENTRY_TIME[way] != null ? ENTRY_TIME[way] : 1.3;
  if (!need) { infect(n, h); return; }
  (G.entries = G.entries || []).push({ n, h, t: 0, need, way });
  n.latchedBy = h; h.latched = true; h.vx = 0; h.face = sgn(n.x - h.x) || h.face;
  hint(way === 'busy' ? 'Getting in. If they turn round, it is over' : 'Getting in…', 1.4, true); Sound.fx.twitch(panOf(n.x));
}
function entryStep(dt) {
  if (!G.entries || !G.entries.length) return;
  for (const e of G.entries) {
    const { n, h } = e, done = () => { e.gone = true; n.latchedBy = null; h.latched = false; };
    if (!n.alive || n.infected || !h.alive || h.dying || n.gone) { done(); continue; }
    if (Math.abs(n.x - h.x) > 34) h.x += sgn(n.x - h.x) * Math.min(Math.abs(n.x - h.x) - 30, 90 * dt);   // it holds on
    h.vx = 0; h.face = sgn(n.x - h.x) || h.face;
    if (e.way === 'sneak' ? sees(n, h.x, h.y) >= 1 : !exposure(n, h)) { done(); rebuff(n, h); n.state = n.state === 'out' ? n.state : 'alert'; n.alertT = 1.2; witness(n.x, .8, n.y); hint('They felt it and tore free.', 2, true); continue; }
    e.t += dt;
    if (Math.random() < dt * 8) G.particles.push({ x: n.x + rand(-6, 6), y: n.y - rand(40, 90) * n.H, vx: rand(-30, 30), vy: rand(-40, 10), size: rand(1, 2.2), life: .5, kind: 'blood' });
    if (e.t >= e.need) { done(); infect(n, h); }
  }
  G.entries = G.entries.filter(e => !e.gone);
}
