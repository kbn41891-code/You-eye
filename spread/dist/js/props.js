'use strict';
// SPREAD: physics props and the facility's machinery.
// Props are bodies with weight: the hive pushes them (enough hosts for heavy ones), stands and climbs on them,
// they press switches, ride fans and conveyors, float, get lifted by magnets, jam presses, break, burn and explode.
// Devices are things on the wall or floor you use with X / A: power, alarms, lures, dispensers, security.

// ---------- props ----------
// w,h size; mass in "hosts"; flags: wood metal float rolls leak explodes rocket soft melts
const PROP_TYPES = {
  crate: { name: 'Wooden crate', w: 46, h: 42, mass: 1.6, hp: 3, wood: true, float: true, col: '#7a5a36' },
  crateM: { name: 'Steel crate', w: 46, h: 42, mass: 2.6, hp: 99, metal: true, col: '#5a6266' },
  box: { name: 'Cardboard box', w: 32, h: 26, mass: .5, hp: 1, wood: true, float: true, col: '#a08458' },
  barrelW: { name: 'Water drum', w: 32, h: 48, mass: 2, hp: 2, metal: true, leak: 'water', col: '#3a6a9a' },
  barrelF: { name: 'Fuel drum', w: 32, h: 48, mass: 2, hp: 2, metal: true, leak: 'fuel', explodes: 1.2, col: '#a83a2a' },
  barrelA: { name: 'Acid drum', w: 32, h: 48, mass: 2, hp: 2, metal: true, leak: 'acid', col: '#9aa82a' },
  cylinder: { name: 'Gas cylinder', w: 20, h: 54, mass: 1.2, hp: 1, metal: true, rocket: true, col: '#3a7a5a' },
  propane: { name: 'Propane tank', w: 28, h: 40, mass: 1.1, hp: 1, metal: true, explodes: 1, col: '#d8d8d0' },
  cart: { name: 'Lab trolley', w: 60, h: 32, mass: 1, hp: 6, metal: true, rolls: true, col: '#8a949a' },
  chairR: { name: 'Office chair', w: 30, h: 38, mass: .6, hp: 3, rolls: true, col: '#2a2e34' },
  sandbag: { name: 'Sandbags', w: 44, h: 22, mass: 2.2, hp: 4, col: '#8a7a56' },
  cabinet: { name: 'Filing cabinet', w: 34, h: 64, mass: 3, hp: 8, metal: true, col: '#6a7276' },
  ice: { name: 'Block of ice', w: 40, h: 36, mass: 1.8, hp: 3, melts: true, slides: true, float: true, col: '#a8d8e8' },
  spool: { name: 'Cable spool', w: 48, h: 48, mass: 1.4, hp: 4, wood: true, rolls: true, col: '#8a6a3a' },
  ball: { name: 'Steel ball', w: 32, h: 32, mass: 2, hp: 99, metal: true, rolls: true, col: '#7a8286' },
  cooler: { name: 'Water cooler bottle', w: 24, h: 32, mass: .6, hp: 1, leak: 'water', float: true, col: '#6ab0e0' },
  mattress: { name: 'Mattress', w: 76, h: 14, mass: .8, hp: 4, soft: true, float: true, col: '#c8c0b0' },
  pallet: { name: 'Pallet', w: 70, h: 12, mass: .9, hp: 3, wood: true, float: true, col: '#9a7a4a' },
  battery: { name: 'Car battery', w: 26, h: 20, mass: 1.2, hp: 2, metal: true, live: true, col: '#2a2e30' },
  dewar: { name: 'Nitrogen dewar', w: 28, h: 44, mass: 1.4, hp: 1, metal: true, leak: 'ice', col: '#c8d0d4' }
};
function makeProp(type, x, o = {}) { const t = PROP_TYPES[type]; return Object.assign({ type, x, y: 0, vx: 0, vy: 0, w: t.w, h: t.h, mass: t.mass, hp: t.hp, id: 'p' + (++uid) }, o); }
// the top of whatever stands at x (props included); `self` is left out so props can stack
function propTopAt(x, self) {
  let top = 0, hit = null;
  for (const p of LV.props || []) if (p !== self && !p.gone && x > p.x - p.w / 2 && x < p.x + p.w / 2) { const t = p.y - p.h; if (!hit || t < top) { top = t; hit = p; } }
  return hit ? [top, hit] : null;
}
function propBlocking(x, y, self) { for (const p of LV.props || []) if (p !== self && !p.gone && x > p.x - p.w / 2 && x < p.x + p.w / 2 && y > p.y - p.h + 6) return p; return null; }
function propsStep(dt) {
  const P = LV.props; if (!P || !P.length) return;
  const camx = G.cam.x;
  // pushing: hosts that walked into a prop this frame lend their weight
  const pushers = new Map();
  for (const h of G.hosts) if (h.push && G.time - h.push.t < .06 && h.alive) { const e = pushers.get(h.push.p) || { w: 0, d: h.push.d }; e.w += weightOf(h); pushers.set(h.push.p, e); }
  for (const p of P) {
    if (p.gone || Math.abs(p.x - camx) > 2200) continue;
    const T = PROP_TYPES[p.type];
    const e = pushers.get(p);
    if (e) {
      if (e.w >= p.mass * .75) p.vx = lerp(p.vx, e.d * 80 * clamp(e.w / p.mass, .6, 1.4), clamp(dt * 10, 0, 1));
      else if (!p.toldHeavy || G.time - p.toldHeavy > 6) { p.toldHeavy = G.time; hint(`${T.name}: too heavy. Push with ${Math.ceil(p.mass / .75 / (e.w / Math.max(1, controllable().filter(h => h.push && h.push.p === p).length)))} hosts`, 2, true); }
    }
    // fans, conveyors, magnets
    for (const f of LV.fans) if (cycleOn(f, G.mtime) && !(f.offT > 0) && p.x > f.x0 && p.x < f.x1 && p.mass < 2.2) p.vx += f.dir * f.strength * 2.2 / p.mass * dt;
    if (p.ground) for (const c of LV.conveyors) if (p.x > c.x0 && p.x < c.x1) p.vx = lerp(p.vx, c.speed, clamp(dt * 6, 0, 1));
    let held = false;
    if (T.metal || PROP_TYPES[p.type].live) for (const m of LV.magnets) if (cycleOn(m, G.mtime) && !(m.offT > 0) && Math.abs(p.x - m.x) < m.range) {
      held = true; p.vx = lerp(p.vx, (m.x - p.x) * 3, clamp(dt * 4, 0, 1)); p.vy = lerp(p.vy, (m.y + 24 + p.h - p.y) * 5, clamp(dt * 5, 0, 1)); p.ground = false;
    }
    p.mag = held;
    // gravity, water, friction
    const pool = poolAt(p.x);
    if (!held) {
      p.vy += TUNE.gravity * X().gravity * zoneGravity(p.x) * dt;
      if (pool && pool.water < groundAt(p.x) - 2 && p.y > pool.water + p.h * .35) { if (T.float) { p.vy = lerp(p.vy, (pool.water + p.h * .35 - p.y) * 4, clamp(dt * 4, 0, 1)); } else p.vy = Math.min(p.vy, 90); }
    }
    if (p.ground && !e) { const slick = T.slides || T.rolls || slickAt(p.x); p.vx *= Math.pow(slick ? .55 : .0005, dt); if (Math.abs(p.vx) < 2) p.vx = 0; }
    // move, with walls and barriers
    let nx = p.x + p.vx * dt;
    const side = nx + sgn(p.vx) * p.w / 2;
    if (p.vx && groundAt(side) < p.y - 10 && !(held)) { const pb = propTopAt(side, p); if (!pb || pb[0] < p.y - 10) { nx = p.x; p.vx = 0; } }
    for (const b of LV.barriers) if (b.open < .78 && !(b.lockT > 0)) { if (p.x <= b.x - 12 - p.w / 2 && nx > b.x - 12 - p.w / 2) { nx = b.x - 12 - p.w / 2; p.vx = 0; } if (p.x >= b.x + 12 + p.w / 2 && nx < b.x + 12 + p.w / 2) { nx = b.x + 12 + p.w / 2; p.vx = 0; } }
    for (const o of P) if (o !== p && !o.gone && Math.abs(o.y - p.y) < Math.min(o.h, p.h) - 4 && Math.abs(nx - o.x) < (o.w + p.w) / 2 && Math.abs(p.x - o.x) >= (o.w + p.w) / 2 - 1) { nx = p.x; if (Math.abs(p.vx) > 40) o.vx += p.vx * p.mass / o.mass * .6; p.vx = 0; }
    p.x = clamp(nx, WORLD.left + p.w / 2, WORLD.right - p.w / 2);
    const vyWas = p.vy; p.y += p.vy * dt;
    let floor = groundAt(p.x);
    for (const st of LV.steps) if (st.deck && p.x >= st.x0 && p.x < st.x1 && p.y - p.vy / 60 <= st.y + 4 && st.y < floor) floor = st.y;   // props can be hoisted onto a deck
    for (const sx of [p.x - p.w / 2 + 3, p.x, p.x + p.w / 2 - 3]) { const g0 = groundAt(sx); if (g0 < floor) floor = g0; const pt = propTopAt(sx, p); if (pt && pt[0] < floor && pt[1].y > p.y - 2) floor = pt[0]; }
    if (p.y >= floor) {
      if (!p.ground && vyWas > 380) { landProp(p, vyWas); }
      p.y = floor; p.vy = 0; p.ground = true;
    } else p.ground = false;
    // things that act on props
    for (const pd of LV.pads) if (p.ground && Math.abs(p.x - pd.x) < 22) { const d = p.vx < -10 ? -1 : p.vx > 10 ? 1 : Math.sign(pd.vx) || 1; if (pd.oneWay && d !== pd.oneWay) continue; p.vy = pd.vy * .9; p.vx = d * Math.abs(pd.vx) * .8; p.ground = false; pd.kick = .3; Sound.fx.boing(panOf(p.x)); }
    for (const gr of LV.grinders) if (Math.abs(p.x - gr.x) < 40 && p.y > -30) { breakProp(p, 'grind'); gr.run = 1.2; break; }
    if (p.gone) continue;
    for (const v of LV.vents) if (ventActive(v, G.mtime) && Math.abs(p.x - v.x) < 40) heatProp(p, dt);
    if (T.melts && zoneAt(p.x, 'fire')) heatProp(p, dt);
    if (T.live && zoneAt(p.x, 'water')) shockAt(p.x, -10, .8);
    if (p.rocketT > 0) rocketStep(p, dt);
  }
  for (let i = P.length - 1; i >= 0; i--) if (P[i].gone) P.splice(i, 1);
}
function landProp(p, v) {
  Sound.fx.land(panOf(p.x), clamp(v / 900, .2, 1));
  for (const b of [...G.npcs, ...G.hosts]) if (b.alive && !b.dying && Math.abs(b.x - p.x) < p.w / 2 + 8 && b.y >= p.y - 4 && b.y < p.y + 90) {
    if (b.infected) { if (!absorb(b)) b.hits = (b.hits || 0) + 1; b.stagger = 1; } else { status(b, 'stun', 3); wound(b, 12); b.state = b.type === 'specimen' ? b.state : 'out'; b.outT = 8; }
  }
  if (v > 700) damageProp(p, 1, 'fall');
}
function damageProp(p, amount, el) {
  const T = PROP_TYPES[p.type]; if (!T || p.gone) return;
  if (el === 'burn' || el === 'fire') { heatProp(p, .8); return; }
  if (el === 'shock' && T.live) { shockAt(p.x, -10, 1.5); }
  p.hp -= amount; p.hitT = .2;
  if (T.metal && amount < 2 && !T.leak && !T.rocket && !T.explodes) return;
  if (p.hp <= 0) breakProp(p, el);
  else if (T.leak && !p.leaking) { p.leaking = true; zone(T.leak === 'ice' ? 'ice' : T.leak, p.x - 50, p.x + 50); }
  else if (T.rocket && !p.rocketT) { p.rocketT = 2.4; p.rocketDir = sgn(p.x - (controllable()[0] || p).x) || 1; Sound.fx.gust(panOf(p.x)); }
}
function heatProp(p, dt) {
  const T = PROP_TYPES[p.type]; if (!T || p.gone) return;
  p.heat = (p.heat || 0) + dt;
  if (T.explodes && p.heat > .3) return breakProp(p, 'fire');
  if (T.rocket && p.heat > .5 && !p.rocketT) { p.rocketT = 2.4; p.rocketDir = Math.random() < .5 ? -1 : 1; }
  if (T.melts) { p.h = Math.max(6, p.h - dt * 14); p.w = Math.max(10, p.w - dt * 8); if (p.h <= 6) { zone('water', p.x - 40, p.x + 40, 12); p.gone = true; } }
  if (T.wood && p.heat > 1.4) { zone('fire', p.x - p.w / 2 - 10, p.x + p.w / 2 + 10, 5); if (p.heat > 3) breakProp(p, 'fire'); }
}
function breakProp(p, why) {
  if (p.gone) return; const T = PROP_TYPES[p.type]; p.gone = true;
  for (let i = 0; i < 12; i++) G.particles.push({ kind: T.wood ? 'chunk' : 'shard', x: p.x + rand(-p.w / 2, p.w / 2), y: p.y - rand(0, p.h), vx: rand(-220, 220), vy: rand(-320, -60), rot: rand(0, 6), size: rand(2, 5), life: rand(.6, 1.2) });
  Sound.fx[T.metal ? 'clank' : 'glass'](panOf(p.x), true);
  if (T.leak) zone(T.leak === 'ice' ? 'ice' : T.leak, p.x - 90, p.x + 90);
  if (!T.wood && !T.metal && !T.soft) glassAt(p.x, 50);
  if (T.leak === 'ice') for (const b of bodiesNear(p.x, -30, 110)) status(b, 'chill', 5);
  if (T.explodes) explode(p.x, p.y - p.h / 2, 160 * T.explodes, T.explodes);
  if (p.contents) dropItem(p.contents, p.x);
}
function rocketStep(p, dt) {
  p.rocketT -= dt; p.vx = p.rocketDir * 520; p.vy = Math.min(p.vy, -40 + Math.sin(G.time * 20) * 30); p.ground = false;
  G.particles.push({ x: p.x - p.rocketDir * 14, y: p.y - p.h / 2, vx: -p.rocketDir * rand(100, 220), vy: rand(-40, 40), size: rand(6, 12), life: .5, kind: 'smoke' });
  for (const b of [...G.npcs, ...G.hosts]) if (b.alive && !b.dying && Math.abs(b.x - p.x) < 24 && Math.abs(b.y - 50 - (p.y - p.h / 2)) < 60) knock(b, p.rocketDir, 420);
  const wall = LV.barriers.some(b => b.open < .78 && Math.abs(b.x - p.x) < 20) || groundAt(p.x + p.rocketDir * 20) < p.y - p.h;
  if (wall || p.rocketT <= 0) { for (const b of LV.barriers) if (Math.abs(b.x - p.x) < 40 && b.kind === 'glass') b.open = 1; explode(p.x, p.y - p.h / 2, 120, .8); p.gone = true; }
}
// plates and scales count props as weight
function propWeightNear(x, r, y = 0) { let w = 0; for (const p of LV.props || []) if (!p.gone && p.ground && Math.abs(p.x - x) < r && Math.abs(p.y - y) < 8) w += p.mass; return w; }
// drop an item into the world as a pickup
function dropItem(type, x) { LV.pickups.push({ x: Math.round(x), gear: type, dropT: G.time }); }

// ---------- devices ----------
// each: name, label (what X does), use(d, act), optional step(d, dt), powered (cut by fuse boxes / EMP), fragile (strike breaks it)
const roomOf = x => { const an = annexOf(x); if (an) return [an.x0, an.x0 + an.w]; const r = LV.rooms.filter(q => q.x0 <= x).pop(); const i = LV.rooms.indexOf(r); return [r ? r.x0 : 0, LV.rooms[i + 1] ? LV.rooms[i + 1].x0 : x + 1200]; };
const DEVICES = {
  fusebox: { name: 'Fuse box', label: 'Cut the power to this room', use: d => { const [a, b] = roomOf(d.x); setPower(a, b, d.cut = !d.cut); hint(d.cut ? 'Power cut: lights, cameras, turrets, drones and shutters are dead' : 'Power back on', 2.2, true); Sound.fx.machine(panOf(d.x)); }, fragile: false },
  firealarm: { name: 'Fire alarm', label: 'Pull the fire alarm', once: true, use: d => { const [a, b] = roomOf(d.x); evacuate(d.x, 1400); zone('water', a + 40, b - 40, 18); Sound.fx.alarmHit(panOf(d.x)); hint('Sprinklers on; staff evacuate, guards leave their posts', 2.6, true); witness(d.x, .3); } },
  lights: { name: 'Light switch', label: 'Lights off', use: d => { const [a, b] = roomOf(d.x); d.on = !d.on; G.dark = G.dark || []; if (d.on) G.dark = G.dark.filter(q => q.d !== d); else G.dark.push({ x0: a, x1: b, d }); hint(d.on ? 'Lights on' : 'Dark: staff can barely see', 1.6, true); Sound.fx.ui(); }, init: d => { d.on = true; } },
  terminal: { name: 'Terminal', label: 'Hack the terminal', powered: true, use: d => { const sh = LV.barriers.filter(b => (b.kind === 'shutter') && Math.abs(b.x - d.x) < 1400 && b.open < .78).sort((p, q) => Math.abs(p.x - d.x) - Math.abs(q.x - d.x))[0]; if (sh) { sh.forceOpen = 1; sh.open = 1; hint('Shutter override', 1.6, true); } for (const dr of LV.drones) if (Math.abs(dr.x - d.x) < 1400) dr.off = 30; for (const c of LV.devices) if (c.type === 'camera' && Math.abs(c.x - d.x) < 1400) c.off = 30; Sound.fx.machine(panOf(d.x)); } },
  vending: { name: 'Vending machine', label: 'Bang the vending machine', uses: 2, use: d => { dropItem(pickFrom(['sugar', 'energy', 'coffee', 'painkiller', 'tincan', 'bottle']), d.x + 20); Sound.fx.clank(panOf(d.x)); lure(d.x, 3, 300); } },
  coffee: { name: 'Coffee machine', label: 'Start a fresh pot', use: d => { lure(d.x, 16, 900); hint('Staff drift over for coffee', 1.8, true); Sound.fx.machine(panOf(d.x)); } },
  radio: { name: 'Radio', label: 'Turn the radio up', use: d => { lure(d.x, 10, 700); for (const n of G.npcs) if (Math.abs(n.x - d.x) < 700) n.face = sgn(d.x - n.x); Sound.fx.ui(); } },
  intercom: { name: 'Intercom', label: 'Call security away', use: d => { const gd = G.npcs.filter(n => n.type === 'guard' && n.state === 'guard').sort((a, b) => Math.abs(a.x - d.x) - Math.abs(b.x - d.x))[0]; if (gd) { gd.state = 'retreat'; gd.target = gd.x + 1600; gd.scared = 0; hint('A guard is called away', 1.6, true); } else hint('Nobody answers', 1.2, true); } },
  shower: { name: 'Emergency shower', label: 'Rinse off', use: d => { zone('water', d.x - 50, d.x + 50, 10); for (const h of G.hosts) if (Math.abs(h.x - d.x) < 70) { h.acid = 0; h.mist = 0; if (h.st) h.st.burn = h.st.shock = h.st.chill = 0; } Sound.fx.splash(panOf(d.x)); } },
  dewarTap: { name: 'Nitrogen tap', label: 'Open the nitrogen tap', use: d => { zone('ice', d.x - 120, d.x + 120, 16); for (const b of bodiesNear(d.x, -40, 140)) status(b, 'chill', 6); for (let i = 0; i < 24; i++) G.particles.push({ x: d.x + rand(-40, 40), y: -rand(10, 60), vx: rand(-120, 120), vy: -rand(10, 60), size: rand(10, 20), life: rand(1, 1.8), kind: 'mistpuff' }); Sound.fx.gust(panOf(d.x)); } },
  autoclave: { name: 'Autoclave', label: 'Vent the steam', use: d => { for (const b of bodiesNear(d.x, -40, 120)) { status(b, 'burn', .6); b.stagger = 1; } zone('smoke', d.x - 120, d.x + 120, 5); for (let i = 0; i < 30; i++) G.particles.push({ x: d.x, y: -60, vx: rand(-200, 200), vy: -rand(40, 160), size: rand(12, 24), life: rand(.8, 1.6), kind: 'mistpuff' }); Sound.fx.gust(panOf(d.x)); } },
  centrifuge: { name: 'Centrifuge', label: 'Spin it up', use: d => { d.spin = 4; lure(d.x, 5, 500); }, step: (d, dt) => { if (d.spin > 0) { d.spin -= dt; G.cam.shake = Math.max(G.cam.shake, 1.5); if (d.spin <= 0) { dropItem(pickFrom(ITEM_POOLS.thrown), d.x + 30); Sound.fx.glass(panOf(d.x), false); } } } },
  gasmain: { name: 'Gas main', label: 'Open the gas main', use: d => { zone('gas', d.x - 160, d.x + 160, 14); hint('Sedative gas. Do not light it.', 2, true); Sound.fx.gust(panOf(d.x)); } },
  breaker: { name: 'Breaker lever', label: 'Throw the breaker', use: d => { for (const m of LV.magnets) if (Math.abs(m.x - d.x) < 1400) m.off = !m.off; for (const f of LV.fans) if (Math.abs(f.x0 - d.x) < 1400) f.off = !f.off; Sound.fx.machine(panOf(d.x)); hint('Magnets and fans switched', 1.6, true); } },
  camera: { name: 'Security camera', label: '', powered: true, fragile: true, step: (d, dt) => { if (d.off > 0 || d.broken) return; d.pan = Math.sin(G.time * .6 + d.x) ; const look = d.pan > 0 ? 1 : -1; for (const h of watchedHosts()) if ((h.x - d.x) * look > 0 && Math.abs(h.x - d.x) < 420 && (h.twitch > 0 || h.swingT > 0 || h.gear && G.time - (h.gearT || 0) < .5)) { if (!G.alarm) { G.alarm = 1; hint('A camera saw that. Alarm!', 2, true); Sound.fx.alarmHit(panOf(d.x)); } } } },
  turret: { name: 'Sentry turret', label: '', powered: true, fragile: true, step: (d, dt) => { if (d.off > 0 || d.broken || !G.alarm) return; d.cd = (d.cd || 0) - dt; const t = watchedHosts().filter(h => Math.abs(h.x - d.x) < 520 && !walled(h.x, d.x)).sort((a, b) => Math.abs(a.x - d.x) - Math.abs(b.x - d.x))[0]; if (t && d.cd <= 0) { d.cd = 1.6; d.aim = sgn(t.x - d.x); (G.proj = G.proj || []).push({ x: d.x, y: -150, vx: d.aim * 700, vy: (t.y - 50 - (-150)) * 1.2, grav: 0, item: 'taser', owner: d, life: 1.2, trail: 'spark' }); Sound.fx.zap(panOf(d.x)); } } },
  laser: { name: 'Laser tripwire', label: '', powered: true, step: (d, dt) => { if (d.off > 0 || d.broken) return; for (const h of watchedHosts()) if (!isCritter(h) && Math.abs(h.x - d.x) < 6 && h.y > -50) { if (!G.alarm) { G.alarm = 1; hint('Tripwire. Alarm!', 2, true); Sound.fx.alarmHit(panOf(d.x)); } } } },
  incubator: { name: 'Incubator', label: 'Release the specimen', once: true, use: d => { const s = makeNpc({ type: 'specimen', x: d.x + 20, state: 'hunt', face: 1 }); G.npcs.push(s); hint('Something is loose. It hates everyone.', 2, true); Sound.fx.roar(panOf(d.x)); } },
  freezer: { name: 'Sample freezer', label: 'Open the freezer', once: true, use: d => { zone('ice', d.x - 70, d.x + 70, 12); dropItem(pickFrom(['nitrogen', 'cryo', 'thermal', 'sleepvial', 'sporedish']), d.x + 30); } },
  locker: { name: 'Locker', label: 'Open the locker', once: true, use: d => { dropItem(d.item || pickFrom([...ITEM_POOLS.melee, ...ITEM_POOLS.buff]), d.x + 24); Sound.fx.clank(panOf(d.x)); } },
  medkit: { name: 'First aid cabinet', label: 'Raid the first aid cabinet', once: true, use: d => { dropItem(pickFrom(['bandage', 'adrenaline', 'painkiller', 'nutrient', 'calm']), d.x + 20); dropItem(pickFrom(['bandage', 'adrenaline']), d.x - 20); } },
  armory: { name: 'Weapons locker', label: 'Force the weapons locker', once: true, needs: 'pry', use: d => { dropItem(pickFrom(['pistol', 'taser', 'baton', 'flashbang', 'tranq', 'pepper']), d.x + 24); Sound.fx.clank(panOf(d.x)); } },
  toolboard: { name: 'Tool board', label: 'Take a tool', uses: 2, use: d => { dropItem(pickFrom(['pipe', 'crowbar', 'wrench', 'axe', 'sledge', 'nailgun', 'rivetgun', 'torch', 'staplegun', 'chain']), d.x + 20); } },
  chemshelf: { name: 'Chemical shelf', label: 'Grab a bottle', uses: 2, use: d => { dropItem(pickFrom(['acidbeaker', 'molotov', 'nitrogen', 'sleepvial', 'slimejar', 'gelvial', 'gravvial', 'oilcan', 'sporedish']), d.x + 20); } },
  extcabinet: { name: 'Extinguisher cabinet', label: 'Take the extinguisher', once: true, fragile: true, use: d => dropItem('extinguisher', d.x + 20) },
  pa: { name: 'PA microphone', label: 'Scream into the PA', uses: 2, use: d => { for (const n of G.npcs) if (Math.abs(n.x - d.x) < 1400 && !resists(n, 'stun')) status(n, 'stun', 2.2); Sound.fx.roar(panOf(d.x)); witness(d.x, .5); } },
  printer: { name: 'Printer', label: 'Jam the printer', use: d => { lure(d.x, 12, 650); hint('Someone will come to fix that', 1.6, true); Sound.fx.machine(panOf(d.x)); } },
  window: { name: 'Glass panel', label: '', fragile: true },
  hoist: { name: 'Chain hoist', label: 'Work the hoist', use: d => { const p = (LV.props || []).filter(q => Math.abs(q.x - d.x) < 140).sort((a, b) => Math.abs(a.x - d.x) - Math.abs(b.x - d.x))[0]; if (p) { p.vy = -620; p.vx = (d.dir || 1) * 160; p.ground = false; Sound.fx.machine(panOf(d.x)); } else hint('Nothing on the hook', 1.2, true); } },
  sprinkler: { name: 'Sprinkler valve', label: 'Open the sprinklers', use: d => { const [a, b] = roomOf(d.x); zone('water', a + 40, b - 40, 16); for (const z of LV.zones) if (z.kind === 'fire' && z.x1 > a && z.x0 < b) z.life = .2; Sound.fx.splash(panOf(d.x)); } },
  pump: { name: 'Bilge pump', label: 'Run the pump', use: d => { const p = LV.pools.filter(q => Math.abs((q.x0 + q.x1) / 2 - d.x) < 1400)[0]; if (p) { p.pumpT = 6; hint('The basin drains, slowly', 1.6, true); } } },
  annexDoor: { name: 'Door', label: 'Go through the door' }
};
// security sees every host in the room, not only the ones being steered
const watchedHosts = () => G.hosts.filter(h => h.alive && !h.dying && !h.latched);
const pickFrom = a => a[Math.floor(Math.random() * a.length)];
function setPower(a, b, cut) {
  for (const d of LV.devices) if (d.x > a && d.x < b && DEVICES[d.type].powered) d.off = cut ? 1e9 : 0;
  for (const d of LV.drones) if (d.x0 > a - 300 && d.x0 < b) d.off = cut ? 1e9 : 0;
  for (const s of LV.barriers) if (s.x > a && s.x < b && s.kind === 'shutter' && !s.forceOpen && !s.locked) s.lockT = cut ? 1e9 : 0;   // gates already latched open fail open
  G.dark = (G.dark || []).filter(q => q.d && q.d.type !== 'fusebox'); if (cut) G.dark.push({ x0: a, x1: b, d: { type: 'fusebox' } });
}
function evacuate(x, r) {
  for (const n of G.npcs) if (Math.abs(n.x - x) < r && n.alive && n.type !== 'specimen') { n.state = 'retreat'; n.target = n.x + (n.x < x ? -1 : 1) * 1600; n.scared = 0; }
  for (const p of LV.posts) if (Math.abs(p.x - x) < r) p.cleared = true;
}
function breakDevice(d) { if (d.broken) return; d.broken = true; if (d.type === 'window' || d.type === 'extcabinet' || d.type === 'camera') glassAt(d.x, 60); d.off = 1e9; for (let i = 0; i < 10; i++) G.particles.push({ kind: 'spark', x: d.x, y: (d.y || -120), vx: rand(-200, 200), vy: rand(-200, 50), size: 1, life: .4 }); Sound.fx.glass(panOf(d.x), true); }
function devicesStep(dt) {
  for (const d of LV.devices || []) { if (d.off > 0 && d.off < 1e8) d.off -= dt; const D = DEVICES[d.type]; if (D.step) D.step(d, dt); }
  for (const m of LV.magnets) { if (m.offT > 0) m.offT -= dt; if (m.temp !== undefined) { m.temp -= dt; } }
  LV.magnets = LV.magnets.filter(m => m.temp === undefined || m.temp > 0);
  for (const f of LV.fans) if (f.offT > 0) f.offT -= dt;
  for (const p of LV.pools) if (p.pumpT > 0) { p.pumpT -= dt; p.water = Math.min(groundAt((p.x0 + p.x1) / 2), p.water + dt * 20); }
  for (const s of LV.drones) if (s.off > 0 && s.off < 1e8) s.off -= dt;
}
function useDevice(d, act) {
  const D = DEVICES[d.type];
  if (d.broken || (d.off > 0 && D.powered)) { hint(D.name + ' is dead', 1.2, true); return; }
  if (D.once && d.used) { hint('Already used', 1, true); return; }
  if (D.uses && (d.usedN || 0) >= D.uses) { hint('Nothing left', 1, true); return; }
  if (D.needs === 'pry' && !act.some(h => h.gear && ITEMS[h.gear.type].pry) && !act.some(h => h.gear && ITEMS[h.gear.type].breaks)) { hint('Needs a crowbar or an axe', 1.6, true); return; }
  d.used = true; d.usedN = (d.usedN || 0) + 1;
  if (D.use) D.use(d, act);
}
// darkness: staff see less in a dark room
function darkAt(x) { return (G.dark || []).some(q => x > q.x0 && x < q.x1); }

// ---------- side rooms ----------
// A side room is a separate space reached through a door in the back wall. It lives far off along x,
// with walls at both ends; the hive goes through the door together. From the corridor its window shows inside.
const ANNEX_BASE = 2000000;
function annexOf(x) { if (x < ANNEX_BASE - 1000) return null; return (LV.annexes || []).find(a => x >= a.x0 - 40 && x <= a.x0 + a.w + 40) || null; }
// where a body counts as being, for the hive's reach and the camera's bookkeeping
function effX(x) { const a = annexOf(x); return a ? a.door + (x - a.x0 - a.w / 2) * .2 : x; }
function goThrough(a, inward, act) {
  const from = inward ? a.door : a.x0 + 70, to = inward ? a.x0 + 90 : a.door + 30;
  const crew = controllable().filter(h => Math.abs(h.x - from) < 520);
  crew.forEach((h, i) => { h.x = to + i * 13; h.y = groundAt(h.x); h.vx = 0; h.vy = 0; h.ground = true; h.held = false; h.task = null; });
  G.cam.x = to + 80; G.fade = .6; Sound.fx.machine(panOf(to));
  if (inward && !a.seen) { a.seen = true; hint(a.title || 'A side room', 2, true); }
}
