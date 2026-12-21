'use strict';
// SPREAD: small animals the parasite can move into, ducts and high places only they reach,
// and the facility's security: scanners that sniff out infection, clearance badges, keycards.

// ---------- creatures ----------
// A rat or a bird is a body like any other, only small. To take one, a host has to be next to it:
// a strand of the hive moves into the animal; the person it came from stays a host. Rats fit through ducts;
// birds fly (jump flaps, holding jump glides). Staff do not look twice at either. A rat's bite is a wound.
const CRITTERS = {
  rat: { name: 'Lab rat', label: 'Take over the rat', H: .2, W: .5, speed: 1.35, jump: .62, weight: .15, col: '#8a8078' },
  cat: { name: 'Lab cat', label: 'Take over the cat', H: .34, W: .7, speed: 1.55, jump: .85, weight: .3, col: '#3c3a38', hunts: true },
  bird: { name: 'Pigeon', label: 'Take over the bird', H: .2, W: .42, speed: 1.1, jump: 0, weight: .1, flies: true, col: '#6a7480' }
};
const isCritter = h => !!(h && CRITTERS[h.type]);
function makeCritter(type, x, o = {}) {
  const c = makeHuman('worker', x, { state: 'critter', face: o.face || (Math.random() < .5 ? 1 : -1) });
  const T = CRITTERS[type]; c.type = type; c.H = T.H; c.W = T.W; c.weight = T.weight; c.glasses = false; c.home = x; c.range = o.range || 160;
  if (o.y != null) { c.y = o.y; c.perch = o.y; }
  return c;
}
// what a loose animal does: rats scurry and pause, birds strut and flutter up to a perch
function critterWander(n, dt) {
  const T = CRITTERS[n.type];
  if (n.type === 'cat') { const w = catHunt(n, dt); if (w !== null) return w; }
  n.wT = (n.wT ?? rand(.5, 2)) - dt;
  if (n.wT <= 0) { n.wT = n.type === 'rat' ? rand(.4, 2.2) : rand(1, 3.5); n.wDir = Math.random() < .35 ? 0 : (Math.random() < .5 ? -1 : 1); if (Math.abs(n.x - n.home) > n.range) n.wDir = sgn(n.home - n.x); }
  // anything big moving close sends it off
  const big = [...G.hosts, ...G.npcs].find(b => b !== n && !isCritter(b) && b.alive && Math.abs(b.x - n.x) < 50 && Math.abs(b.vx) > 120);
  if (big) { n.wDir = sgn(n.x - big.x) || 1; n.wT = .8; if (T.flies && n.ground) { n.vy = -420; n.ground = false; } }
  if (T.flies && n.ground && Math.random() < dt * .25) { n.vy = -380; n.ground = false; }
  if (T.flies && !n.ground && n.vy > 60) n.vy = 60;   // flutter down
  if (n.wDir) n.face = n.wDir;
  return (n.wDir || 0) * (n.type === 'rat' ? 120 : 50);
}
// the parasite leaves a host for an animal
function takeCritter(c, h) {
  const J = pose(h, G.time);
  G.fx.push({ kind: 'tendril', a: h, b: c, t: 0 });
  spray(J.neck[0], J.neck[1], 12, sgn(c.x - h.x), false, .5);
  // a strand of the hive goes into the animal; the person stays a host (nobody dies for it)
  h.stagger = Math.max(h.stagger || 0, .35); h.vx = 0;
  c.state = 'host'; infect(c, null); c.twitch = .5; G.leader = c;
  if (G.stats) G.stats.critters = (G.stats.critters || 0) + 1;
  hint(c.type === 'cat' ? 'A cat. Fast, a high jump, and nobody stamps on it. Too big for the ducts.' : c.type === 'rat' ? 'A rat. Small enough for the ducts. ' + btnName('strike') + ' bites an ankle open, or leaves droppings in food; ' + btnName('interact') + ' goes in through the bite.' : 'A bird. ' + btnName('jump') + ' to flap, hold to glide, ' + btnName('strike') + ' to drop on someone.', 4, true);
}
function creaturesStep(dt) {
  dropsStep(dt); extendStep(dt);
  // loose animals get their own small AI inside npcStep (critterWander); here: bird hosts' flight
  for (const h of G.hosts) if (h.type === 'bird' && h.alive && !h.dying) { h.airJ = 0; if (!h.ground && h.vy > 140) h.vy = 140; }
}

// ---------- ducts ----------
// A duct is a grille at the foot of a wall: small bodies pass, people and props do not.
const fitsDuct = h => h.H < .5 && h.type !== 'cat';

// ---------- security: scanners, clearance, keycards ----------
const CLEAR = { red: '#c83030', blue: '#3a6ad0', amber: '#e0a020' };
// a walk-through scanner arch: an infected body passing under it sets off the alarm and locks the next shutter
DEVICES.scanArch = { name: 'Bio-scanner arch', label: '', powered: true, fragile: false, step: (d, dt) => {
  d.cd = Math.max(0, (d.cd || 0) - dt); d.flag = Math.max(0, (d.flag || 0) - dt);
  if (d.off > 0 || d.broken || d.cd > 0) return;
  const wet = zoneAt(d.x, 'water') || zoneAt(d.x, 'live');
  if (wet && !d.shorted) { d.shorted = true; d.off = 1e9; shockAt(d.x, -10, 1.5); hint('Water in the scanner: it shorts out', 2, true); return; }
  for (const h of controllable()) if (Math.abs(h.x - d.x) < 12 && !isCritter(h) && h.vx * (d.dir || 1) > 5) {   // it checks people going in
    if (G.badge > 0) { G.badge--; d.cd = 10; hint('The security badge clears the hive through the scanner', 2, true); Sound.fx.ui(); break; }
    d.cd = 6; d.flag = 2; G.alarm = 1; Sound.fx.alarmHit(panOf(d.x));
    const b = LV.barriers.filter(q => q.kind === 'shutter' && (q.x - d.x) * (h.face || 1) > 0 && Math.abs(q.x - d.x) < 900).sort((p, q) => Math.abs(p.x - d.x) - Math.abs(q.x - d.x))[0];
    if (b) b.lockT = 9;
    hint(pickFrom(['The scanner flags the infection. Lockdown.', 'Bio-scanner: contaminated personnel. Alarm.']), 2.6, true);
    witness(d.x, 1.5);
    break;
  }
} };
// a card reader beside a clearance door: a host with that clearance (or a keycard in that colour) opens it
DEVICES.reader = { name: 'Card reader', powered: true, label: d => { const b = barrier(d.door); return b && !b.locked ? 'Swipe for ' + d.access + ' clearance' : ''; }, use: (d, act) => {
  const b = barrier(d.door); if (!b) return;
  const who = act.find(h => h.access === d.access);
  if (who || (G.cards && G.cards[d.access] > 0)) {
    if (!who) G.cards[d.access]--;
    b.locked = true; Sound.fx.machine(panOf(d.x)); hint((who ? 'Their badge works' : 'The keycard works') + ': ' + d.access + ' clearance', 1.8, true); d.usedN = 0; d.used = false;
  } else { Sound.fx.alarmHit(panOf(d.x)); hint('ACCESS DENIED: needs ' + d.access + ' clearance. Someone in here has it.', 2.4, true); d.usedN = 0; d.used = false; }
} };
// colour keycards (found on cleared staff, in lockers and desks)
for (const c of Object.keys(CLEAR)) ITEMS['card_' + c] = { name: c[0].toUpperCase() + c.slice(1) + ' keycard', cat: 'buff', buff: { card: c }, tip: 'Opens ' + c + ' clearance doors once', icon: ['card', '#e8e8e8', CLEAR[c]] };
ITEM_POOLS.buff.push('card_red', 'card_blue', 'card_amber');
const _applyBuff = applyBuff;
applyBuff = function (type, act) { const b = ITEMS[type].buff; if (b.card) { (G.cards = G.cards || {})[b.card] = (G.cards[b.card] || 0) + 1; hint(ITEMS[type].name + ': opens ' + b.card + ' doors once', 2.2, true); Sound.fx.ui(); return; } return _applyBuff(type, act); };
// staff with a handheld scanner spot infection fast, glance round more and are harder to catch unaware
function scannerStep(n, nearest, nd, dt) {
  if (!n.scanner || !nearest || n.infected) return;
  if (isCritter(nearest)) return;   // a scanner reads people: an animal carrying it walks past (it has other troubles)
  if (nd < 150 && Math.abs((nearest.y || 0) - (n.y || 0)) < 70 && sees(n, nearest.x, nearest.y) > 0) {   // a handheld scanner reads what is at its own level
    n.scanT = (n.scanT || 0) + dt; n.scanBeep = (n.scanBeep || 0) - dt;
    if (n.scanBeep <= 0) { n.scanBeep = .35; Sound.fx.ui(); }
    if (n.scanT > .7 && n.waved > G.time) { n.scanT = 0; return; }
    if (n.scanT > .7 && G.badge > 0 && n.type === 'guard') { G.badge--; n.waved = G.time + 30; n.scanT = 0; n.scared = 0; hint('The guard checks the badge and waves the hive through', 2.2, true); Sound.fx.ui(); return; }
    if (n.scanT > .7) { n.scared = Math.max(n.scared, 1.3); G.alarm = 1; hint(n.type === 'guard' ? 'The guard\'s scanner reads the infection.' : 'Their scanner reads the infection.', 2, true); n.scanT = 0; if (n.type === 'guard' && (n.state === 'patrol' || n.state === 'guard')) n.state = 'hunter'; }
  } else n.scanT = Math.max(0, (n.scanT || 0) - dt);
}
// when someone with clearance dies their badge is a pickup
function dropBadge(h) { if (h.access && !h.infected) dropItem('card_' + h.access, h.x); }

// ---------- things you can use: devices, doors, animals ----------
function devLabel(d) { const D = DEVICES[d.type]; const l = typeof D.label === 'function' ? D.label(d) : D.label; if (!l) return ''; if (D.once && d.used) return ''; if (D.uses && (d.usedN || 0) >= D.uses) return ''; if (d.broken) return ''; return l; }
function nearDevice(act) {
  if (!act.length) return null;
  const dist = x => Math.min(...act.map(h => Math.abs(h.x - x)));
  const reachY = (y) => act.some(h => Math.abs((h.y - 60 * h.H) - y) < 90 + (isCritter(h) ? 40 : 0));
  let best = null, bd = 1e9;
  for (const d of LV.devices || []) { const lb = devLabel(d), dd = dist(d.x); if (lb && dd < 56 && dd < bd && reachY(d.y || -60)) { bd = dd; best = { o: d, kind: 'device', label: lb, box: [d.x - 18, (d.y || -60) - 26, d.x + 18, (d.y || -60) + 22] }; } }
  for (const a of LV.annexes || []) {
    const inside = act.some(h => annexOf(h.x) === a);
    const x = inside ? a.x0 + 70 : a.door, dd = dist(x);
    if (dd < 60 && dd < bd) { bd = dd; best = { o: a, kind: 'annex', label: inside ? 'Back out to the corridor' : 'Go through: ' + (a.title || 'side room').toLowerCase(), box: [x - 30, -120, x + 30, 0] }; }
  }
  for (const c of G.npcs) if (isCritter(c) && c.alive) { const dd = dist(c.x); if (dd < 50 && dd < bd && act.some(h => !isCritter(h))) { bd = dd; best = { o: c, kind: 'critter', label: CRITTERS[c.type].label, box: [c.x - 16, c.y - 22, c.x + 16, c.y + 2] }; } }
  return best;
}
function useNear(dv, act) {
  if (dv.kind === 'device') return useDevice(dv.o, act);
  if (dv.kind === 'annex') { const inside = act.some(h => annexOf(h.x) === dv.o); return goThrough(dv.o, !inside, act); }
  if (dv.kind === 'critter') { const h = act.filter(q => !isCritter(q)).sort((a, b) => Math.abs(a.x - dv.o.x) - Math.abs(b.x - dv.o.x))[0]; if (h) takeCritter(dv.o, h); }
}
// switch which host the camera and the cursor's "follow" ride with (RS / V)
function swapBody(act, dir = 1) {
  if (!act.length) return;
  // cycle by where they stand: right stick click to the next host on the right, left stick click to the left
  const row = act.slice().sort((a, b) => a.x - b.x || a.id - b.id);
  let i = row.indexOf(G.leader);
  if (i < 0) { const mid = row.reduce((s, h) => s + h.x, 0) / row.length; i = row.reduce((bi, h, k) => Math.abs(h.x - mid) < Math.abs(row[bi].x - mid) ? k : bi, 0); i -= dir; }
  G.leader = row[(i + dir + row.length) % row.length];
  const who = isCritter(G.leader) ? CRITTERS[G.leader.type].name.toLowerCase() : G.leader.type === 'guard' ? 'the guard' : G.leader.type === 'researcher' ? 'the researcher' : G.leader.type === 'tech' ? 'the technician' : 'a worker';
  hint('Following ' + who + '  (' + (row.indexOf(G.leader) + 1) + ' of ' + row.length + ')', 1.2, true); Sound.fx.ui();
}
// a ceiling bio-sniffer that sweeps a whole area every few seconds. Anything infected inside it at the pulse
// is flagged, unless it is masked: in smoke, foam or gas, under water, chilled (no heat signature) or a small animal.
function masked(h) { return isCritter(h) || headUnder(h) || zoneAt(h.x, 'smoke') || zoneAt(h.x, 'foam') || (zoneAt(h.x, 'gas') && zoneAt(h.x, 'gas').temp) || (h.st && h.st.chill > 0); }
DEVICES.areaScan = { name: 'Area bio-scanner', label: '', powered: true, fragile: true, step: (d, dt) => {
  if (d.off > 0 || d.broken) { d.phase = 0; return; }
  d.period = d.period || 6; d.phase = ((d.phase || rand(0, 3)) + dt);
  d.warn = d.phase > d.period - 1.2;   // a rising tone and a red sweep line before the pulse
  if (d.warn && !d.warned) { d.warned = true; if (Math.abs(d.x - G.cam.x) < 900) Sound.fx.ui(); }
  if (d.phase < d.period) return;
  d.phase = 0; d.warned = false; d.pulse = .5;
  const caught = controllable().filter(h => Math.abs(h.x - d.x) < d.r && !masked(h));
  if (!caught.length) return;
  G.alarm = 1; Sound.fx.alarmHit(panOf(d.x)); d.flag = 2;
  for (const b of LV.barriers) if (b.kind === 'shutter' && Math.abs(b.x - d.x) < d.r + 200) b.lockT = 8;
  hint(pickFrom(['The area scanner reads the infection. Lockdown.', 'Bio-sweep: infection detected in this sector.']), 2.6, true);
  if (!G.npcs.some(n => n.type === 'guard' && n.state === 'hunter' && Math.abs(n.x - d.x) < 1200)) { const gd = makeNpc({ type: 'guard', x: d.x + d.r, state: 'hunter', face: -1, extra: { post: -1 } }); gd.scanner = true; G.npcs.push(gd); }
} };
// the lunch trolley: a courier wheels it through the checkpoint into the break room now and then.
// Get into it unseen before it leaves and everything it delivers is spiked; nobody scans the sandwiches.
DEVICES.foodcart = { name: 'Lunch trolley', label: d => d.tainted || d.done || d.go ? '' : 'Get into the lunch trolley', use: (d, act) => {
  const h = act.slice().sort((a, b) => Math.abs(a.x - d.x) - Math.abs(b.x - d.x))[0];
  const watcher = G.npcs.find(n => n.alive && !n.infected && !isCritter(n) && sees(n, h.x, h.y) > .35 && !(n.st && n.st.blind > 0));
  if (watcher) { watcher.scared += .7; hint('The courier saw that. They wheel it off to be cleaned.', 2, true); d.done = true; return; }
  d.tainted = true; d.wait = Math.min(d.wait, rand(3, 6)); hint('In the lunch. It goes to the break room soon, straight past the scanner.', 2.6, true); Sound.fx.splash(panOf(d.x));
}, step: (d, dt) => {
  if (d.done) return;
  const cour = G.npcs.find(n => n.courierId === d.npc);
  if (!d.go) { const near = controllable().some(h => Math.abs(h.x - d.x) < 1000); if (near) d.wait -= dt; if (d.wait <= 0 && cour && cour.state === 'courier') { d.go = true; d.dir = sgn(d.to - d.x); hint('The lunch trolley is on its way', 1.4, true); } return; }
  if (!cour || cour.state !== 'courier') { d.go = false; d.done = true; return; }   // the courier was scared off: the trolley stays
  d.x += d.dir * 52 * dt; d.rattle = (d.rattle || 0) - dt; if (d.rattle <= 0) { d.rattle = .5; Sound.fx.push(panOf(d.x)); }
  if ((d.to - d.x) * d.dir <= 0) {
    d.x = d.to; d.go = false; d.done = true; cour.state = 'type'; cour.home = cour.x;
    for (const [k, dx] of [['pizza', -40], ['donuts', 40], ['coffeepot', 90]]) LV.devices.push({ type: k, x: Math.round(d.x + dx), y: -60, tainted: d.tainted, left: FOODS[k][2], id: 'd' + (++uid) });
    for (const n of G.npcs) if (n.alive && !n.infected && Math.abs(n.x - d.x) < 700 && WORK_STATES.includes(n.state)) n.hunger = rand(2, 8);
    hint('Lunch in the break room.', 1.6, true);
  }
} };

// ---------- more machinery the generator places ----------
// a live cable dangling in a flooded basin: everyone in the water is shocked while the power is on
DEVICES.livecable = { name: 'Live cable', label: '', powered: true, step: (d, dt) => {
  const p = LV.pools[d.pool]; if (!p) return;
  d.live = !(d.off > 0) && !d.broken && p.water < groundAt((p.x0 + p.x1) / 2) - 20;
  if (!d.live) return;
  d.t = (d.t || 0) - dt;
  if (Math.abs(d.x - G.cam.x) < 1100 && Math.random() < dt * 8) G.particles.push({ x: rand(p.x0 + 40, p.x1 - 40), y: p.water - 1, vx: rand(-150, 150), vy: -rand(40, 200), size: 1, life: .25, kind: 'spark' });
  for (const b of [...G.hosts, ...G.npcs]) if (b.alive && !b.dying && b.x > p.x0 && b.x < p.x1 && b.y > p.water + 2 && !resists(b, 'shock')) {
    status(b, 'shock', .8); b.zap = (b.zap || 0) + dt;
    if (b.zap > 3.5 * TUNE.toughness) { b.zap = 0; if (b.infected) kill(b, 'fire'); else toRagdoll(b, pose(b, G.time), 0, -80); }
  }
  if (d.t <= 0) { d.t = .9; if (Math.abs(d.x - G.cam.x) < 900) Sound.fx.zap(panOf(d.x)); }
} };
// cages: open one and the animal inside gets out (and can be taken)
DEVICES.ratcage = { name: 'Rat cage', label: 'Open the cage', once: true, use: d => { const c = makeCritter('rat', d.x + 10); c.y = -50; c.ground = false; G.npcs.push(c); Sound.fx.clank(panOf(d.x)); hint('A rat drops out of the cage', 1.4, true); } };
DEVICES.birdcage = { name: 'Bird cage', label: 'Open the cage', once: true, use: d => { const c = makeCritter('bird', d.x + 10); c.y = -60; c.vy = -300; c.ground = false; G.npcs.push(c); Sound.fx.gust(panOf(d.x)); } };
// a wall fan high up in a duct: whatever flies into it is shredded, and sprays the room below
DEVICES.ductfan = { name: 'Duct fan', label: '', powered: true, step: (d, dt) => {
  if (d.off > 0 || d.broken) return; d.spin = (d.spin || 0) + dt * 30;
  const y = d.y || -230;
  for (const b of [...G.hosts, ...G.npcs]) if (b.alive && !b.dying && isCritter(b) && Math.abs(b.x - d.x) < 26 && Math.abs(b.y - 10 - y) < 30) {
    const inf = b.infected; spray(d.x, y, inf ? 160 : 40, 0, inf, 2.6); spray(d.x, y, inf ? 60 : 10, 1, inf, 1.6); spray(d.x, y, inf ? 60 : 10, -1, inf, 1.6);
    Sound.fx.grinder(panOf(d.x)); G.cam.shake = 8; b.dying = null; b.alive = false; G.hosts = G.hosts.filter(q => q !== b); G.npcs = G.npcs.filter(q => q !== b);
    witness(d.x, 1.2, 0);
    if (inf) hint('The fan sprays it over everyone below.', 2.2, true);
  }
} };
// a bird host's droppings: Strike drops one. It lands in food (spiking it) or in someone's eyes.
function birdDrop(h) {
  if ((h.dropCd || 0) > G.time) return; h.dropCd = G.time + 1.6;
  (G.drops = G.drops || []).push({ x: h.x, y: h.y - 6, vx: h.vx * .3, vy: 40 });
  Sound.fx.drip();
}
function dropsStep(dt) {
  const D = G.drops; if (!D || !D.length) return;
  for (let i = D.length - 1; i >= 0; i--) {
    const p = D[i]; p.vy += 1200 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
    let done = false;
    for (const n of G.npcs) if (n.alive && !isCritter(n) && Math.abs(n.x - p.x) < 9 * n.W && p.y > n.y - 104 * n.H && p.y < n.y - 70 * n.H) {
      done = true;
      if (infectable(n) && n.face !== 0 && (sees(n, p.x, n.y) > 0 || Math.random() < .5)) { infect(n, null); hint('Right in the eye.', 1.6, true); }
      else { n.scared += .3; n.face = -n.face; hint('Splat. They wipe it off, disgusted.', 1.4, true); }
      break;
    }
    if (!done) for (const d of LV.devices || []) if (DEVICES[d.type].food && !d.eaten && Math.abs(d.x - p.x) < 14 && p.y > (d.y || -60) - 6) { done = true; d.tainted = true; d.left = FOODS[d.type][2]; hint('Right in the ' + DEVICES[d.type].name.toLowerCase() + '.', 1.6, true); break; }
    if (!done && p.y >= groundAt(p.x)) { done = true; G.decals && G.decals.push({ x: p.x, y: 0, r: 3, c: 'rgba(220,220,200,.6)' }); }
    if (done) D.splice(i, 1);
  }
}

// ---------- the endless facility ----------
// Rooms are built ahead of the hive as it goes. Each stairwell down closes behind the whole hive:
// a new layer, harder than the last. Somewhere far below there is a way out.
function extendStep(dt) {
  if (!LV.grow) return;
  const act = controllable().filter(h => !annexOf(h.x)); if (!act.length) return;
  const front = Math.max(...act.map(h => h.x));
  let guard = 0;
  while (!LV.finished && LV.right - front < 3400 && guard++ < 3) {
    const [n0, d0] = LV.grow();
    for (let i = n0; i < LV.npcs.length; i++) G.npcs.push(makeNpc(LV.npcs[i]));
    WORLD.right = 9e6;
  }
  // which layer the hive is on; seal the stairwell once everyone is through
  const piv = G.pivot != null ? G.pivot : front, k = LV.depthAt(piv);
  if (k > (G.depth || 1)) {
    G.depth = k; hint('LEVEL -' + k + '  ·  ' + LV.layerName(k), 3.5, true); Sound.fx.machine(panOf(piv)); if (typeof newFloor === "function") newFloor(k, piv);
    try { const best = +localStorage.getItem('spread.best') || 0; if (k > best) localStorage.setItem('spread.best', k); } catch (e) {}
    if (G.stats) G.stats.bestDepth = Math.max(G.stats.bestDepth || 0, k);
  }
  for (const ds of LV.descents || []) {
    if (ds.closed) continue;
    const b = barrier(ds.seal); if (!b) continue;
    const all = living().filter(h => !annexOf(h.x)), past = all.filter(h => h.x > b.x + 70);
    // hosts pinned to a switch or shut in behind a door don't hold the stairwell open forever
    const stuck = all.filter(h => h.x <= b.x + 70 && (h.held || walled(h.x, b.x)));
    if (past.length && past.length + stuck.length === all.length && (!stuck.length || (ds.waitT = (ds.waitT || 0) + 1 / 60) > 6)) {
      ds.closed = true; b.locked = false;
      if (stuck.length) { for (const h of stuck) { h.held = false; toRagdoll(h, pose(h, G.time), 0, 0); } hint(stuck.length + (stuck.length > 1 ? ' hosts' : ' host') + ' left behind', 2.5, true); }
      pruneBehind(b.x - 30);
    } else if (!stuck.length) ds.waitT = 0;
  }
}
function pruneBehind(cut) {
  const keep = o => o.x == null || o.x >= cut || o.x >= ANNEX_BASE - 1000;
  const keepR = o => (o.x1 != null ? o.x1 : o.x) >= cut;
  G.npcs = G.npcs.filter(keep); G.corpses = G.corpses.filter(c => c.pts.hip.x >= cut);
  for (const k of ['props', 'devices', 'pickups', 'lights', 'decor', 'tanks', 'vents', 'presses', 'buttons', 'grinders', 'magnets', 'pads', 'npcs', 'notes', 'jars', 'vans', 'rare', 'ladders']) if (LV[k]) LV[k] = LV[k].filter(keep);
  for (const k of ['fans', 'conveyors', 'zones', 'sprayers']) if (LV[k]) LV[k] = LV[k].filter(keepR);
  LV.drones = LV.drones.filter(d => d.x1 >= cut);
  LV.barriers = LV.barriers.filter(b => b.x >= cut - 60 || b.x >= ANNEX_BASE - 1000 || b.kind === 'seal');
  LV.plates = LV.plates.filter(keep); LV.scales = LV.scales.filter(keep);
  G.decals = (G.decals || []).filter(keep);
}

// someone whose scanner flagged an animal chases it and tries to stamp on it; lose them in a duct, smoke or a crowd
function stompStep(n, dt) {
  const a = n.stompOn; n.stompT -= dt;
  if (!a || !a.alive || a.dying || n.stompT <= 0 || masked(a) || Math.abs(a.x - n.x) > 320 || Math.abs(a.y - n.y) > 120) {
    n.state = n.stompWas && n.stompWas !== 'stomp' ? n.stompWas : 'mop'; n.stompOn = null; if (a && a.alive && !a.dying) hint('They lost it.', 1.2, true); return 0; }
  n.face = sgn(a.x - n.x) || n.face; n.scared = 0;
  if (Math.abs(a.x - n.x) < 20 && a.ground !== false && (n.stompCd || 0) <= 0) {
    n.stompCd = .8; n.shoving = .35; Sound.fx.shove(panOf(a.x));
    if (Math.random() < .45) { kill(a, 'crit', { vx: 0, vy: -60, spin: 0 }); hint('A heel comes down.', 1.6, true); n.state = n.stompWas || 'mop'; n.stompOn = null; return 0; }
    a.vx = sgn(a.x - n.x) * 260; a.vy = -150; a.ground = false; hint('It darts out from under the shoe.', 1.2, true);
  }
  n.stompCd = Math.max(0, (n.stompCd || 0) - dt);
  return sgn(a.x - n.x) * 105;
}

// ---------- the lab cat ----------
// It hunts small animals, the hive's own rats and birds included: no scanner reads a rat, but a cat does not need one.
// It stalks, then sprints, then pounces. A rat that runs (double-tap) can outpace it; a duct grille is too small for it.
function catHunt(n, dt) {
  n.catCd = Math.max(0, (n.catCd || 0) - dt);
  if (n.catCd > 0) { n.prey = null; return 0; }   // eating, or washing
  let prey = n.prey;
  if (!prey || !prey.alive || prey.dying || Math.abs(prey.x - n.x) > 380 || prey.y < n.y - 70) {
    prey = null; let bd = 300;
    for (const c of [...G.npcs, ...G.hosts]) if (c !== n && c.alive && !c.dying && (c.type === 'rat' || c.type === 'bird') && c.y > n.y - 60 && Math.abs(c.y - n.y) < 80) {
      if (LV.barriers.some(b => b.duct && b.open < .78 && (b.x - n.x) * (b.x - c.x) < 0)) continue;   // behind a grille
      const d = Math.abs(c.x - n.x); if (d < bd) { bd = d; prey = c; }
    }
    if (prey && prey !== n.prey && prey.infected && Math.abs(prey.x - G.cam.x) < 700) { hint('The cat has seen you.', 1.6, true); Sound.fx.twitch && Sound.fx.twitch(panOf(n.x)); }
    n.prey = prey;
  }
  if (!prey) return null;
  const d = prey.x - n.x, ad = Math.abs(d); n.face = sgn(d) || n.face;
  if (ad < 16 && Math.abs(prey.y - n.y) < 26) {   // caught
    kill(prey, 'crit', { vx: n.face * 120, vy: -120, spin: n.face * 90 }); n.catCd = rand(6, 10); n.prey = null;
    if (prey.infected) hint(pickFrom(['The cat. That was a host.', 'Claws, then teeth. The cat has it.']), 2, true);
    return 0;
  }
  // pounce from close in
  if (ad < 60 && n.ground && (n.pounceCd || 0) <= 0) { n.vy = -330; n.ground = false; n.pounceCd = 1.3; return sgn(d) * 260; }
  n.pounceCd = Math.max(0, (n.pounceCd || 0) - dt);
  const spd = ad > 140 ? 65 : 215;   // a slow creep, then a burst
  return sgn(d) * spd * (n.ground ? 1 : 1.2);
}
// people treat an animal running loose as a pest: a stamp for a rat, a swipe for a bird near their face.
// No alarm about infection (nothing reads it); it is just a dangerous place to be small.
function pestStep(n, dt) {
  if (n.type === 'specimen' || n.state === 'out' || n.state === 'stomp' || n.state === 'flee' || n.state === 'cower' || n.infected || isCritter(n)) return;
  n.pestCd = Math.max(0, (n.pestCd || 0) - dt);
  if (n.pestCd > 0) return;
  const J = pose(n, G.time), hy = J.head ? J.head[1] : n.y - 80 * n.H;
  for (const c of G.hosts) {
    if (!isCritter(c) || !c.alive || c.dying || c.type === 'cat') continue;
    const dx = Math.abs(c.x - n.x); if (dx > 120 || sees(n, c.x, c.y) <= 0) continue;
    if (c.type === 'bird' && !c.ground) {   // in their face: a swipe
      if (dx < 34 && Math.abs(c.y - hy) < 34) { n.pestCd = 2.5; n.shoving = .3; n.face = sgn(c.x - n.x) || n.face; Sound.fx.shove(panOf(c.x));
        if (Math.random() < .35) { kill(c, 'crit', { vx: n.face * 300, vy: -60, spin: 200 }); hint('Swatted out of the air.', 1.6, true); }
        else { c.vx = n.face * 340; c.vy = -120; c.stagger = .5; hint('A swipe. It tumbles away.', 1.2, true); } }
      continue;
    }
    if (!c.ground) continue;
    // a rat (or a bird on the floor) near their feet: they notice, then try to stamp on it
    n.pestT = (n.pestT || 0) + dt;
    if (n.pestT > .7) { n.pestT = 0; n.pestCd = 9; n.stompWas = n.state; n.state = 'stomp'; n.stompT = n.type === 'guard' ? 5 : 3.5; n.stompOn = c;
      hint(pickFrom(['"Rat!" They go for it.', 'They spot it and lift a foot.', '"Get it, get it!"']), 1.6, true); }
    return;
  }
  n.pestT = Math.max(0, (n.pestT || 0) - dt);
}

// ---------- the facility fights back: soldiers, containment teams, visitors ----------
// Soldiers (from the security core down) are guards with rifles: once the alarm is on and they can see a host,
// they aim (a red line, a moment to get out of it) and fire. Containment teams come in when an alarm goes off
// from level -3 down: sealed suits and flame lances. Fire is the one thing the parasite cannot come back from,
// so water, foam and sprinklers matter. Visitors on the upper floors panic quickly and scream.
function forcesStep(n, nearest, nd, dt) {
  if (n.infected || !n.alive || n.dying) return;
  if (n.civilian && n.scared > .2 && n.state !== 'flee' && n.state !== 'out') n.scared += dt * .35;
  if (n.civilian && n.state === 'flee' && !n.screamed) { n.screamed = true; witness(n.x, 1.2, n.y); Sound.fx.ui && Sound.fx.ui(); }
  if (n.soldier) {
    n.fireCd = Math.max(0, (n.fireCd || 0) - dt);
    const t = G.alarm && !(n.st && (n.st.stun > 0 || n.st.blind > 0)) && n.stagger <= 0 ? G.hosts.filter(h => h.alive && !h.dying && Math.abs(h.x - n.x) < 520 && Math.abs(h.y - n.y) < 120 && !walled(h.x, n.x) && sees(n, h.x, h.y) >= 1).sort((a, b) => Math.abs(a.x - n.x) - Math.abs(b.x - n.x))[0] : null;
    if (t && n.fireCd <= 0) {
      n.aimT = (n.aimT || 0) + dt; n.aimAt = t; n.face = sgn(t.x - n.x) || n.face;
      if (n.aimT > .75) { n.aimT = 0; n.fireCd = 1.8; const J = pose(n, G.time), hx = J.handF[0], hy = J.handF[1];
        (G.proj = G.proj || []).push({ x: hx, y: hy, vx: sgn(t.x - n.x) * 1400, vy: (t.y - 55 - hy) * 2.2, grav: 0, item: 'pistol', owner: n, life: .6, trail: 'spark' });
        Sound.fx.shoot(panOf(n.x)); G.cam.shake = Math.max(G.cam.shake, 3); witness(n.x, 1, n.y); }
    } else { n.aimT = 0; n.aimAt = null; }
  }
  if (n.flamer) {
    n.flameCd = Math.max(0, (n.flameCd || 0) - dt); n.flameT = Math.max(0, (n.flameT || 0) - dt);
    const inRange = nearest && nd < 130 && Math.abs(nearest.y - n.y) < 60 && sgn(nearest.x - n.x) === n.face && !(n.st && n.st.stun > 0);
    // a hiss and a blue pilot flame first: a moment to get out of the way
    if (inRange && n.flameCd <= 0 && !(n.flameT > 0)) { n.windT = (n.windT || 0) + dt; if (n.windT < dt * 1.5) Sound.fx.twitch(panOf(n.x)); if (n.windT > .6) { n.windT = 0; n.flameT = 1.0; n.flameCd = 2.8; Sound.fx.gust(panOf(n.x)); } } else if (!inRange) n.windT = 0;
    if (n.flameT > 0) {
      const dir = n.face || 1, J = pose(n, G.time);
      for (let i = 0; i < 3; i++) G.particles.push({ x: J.handF[0], y: J.handF[1], vx: dir * rand(260, 420), vy: rand(-60, 30), size: rand(5, 10), life: rand(.25, .4), kind: 'flame' });
      for (const b of G.hosts) if (b.alive && !b.dying && (b.x - n.x) * dir > 0 && Math.abs(b.x - n.x) < 120 && Math.abs(b.y - n.y) < 60) status(b, 'burn', 1.2);
      for (const p of LV.props || []) if ((p.x - n.x) * dir > 0 && Math.abs(p.x - n.x) < 120) heatProp(p, dt);
    }
  }
}
// an alarm deep enough down brings a containment team in from ahead
let _alarmWas = 0;
function containmentStep(dt) {
  if (LV.mode !== 'outbreak' || !G.intro || !G.intro.done) { _alarmWas = G.alarm; return; }
  G.teamCd = Math.max(0, (G.teamCd || 0) - dt);
  const front = frontHost(living()); if (!front) { _alarmWas = G.alarm; return; }
  const depth = LV.depthAt ? LV.depthAt(front.x) : 1;
  if (G.alarm && !_alarmWas && depth >= 3 && G.teamCd <= 0 && !annexOf(front.x)) {
    G.teamCd = 45;
    // they come in along the corridor, on the hive's side of anything that would stop them walking up to it
    const reachTo = d => { let x = front.x; for (let k = 0; k < 38; k++) { const nx = x + d * 20; if (walled(front.x, nx) || (LV.tanks || []).some(t => !t.burst && Math.abs(t.x - nx) < 70) || inPool(nx) || groundAt(nx) < front.y - 60) break; x = nx; } return x; };
    let dir = G.lastDir || 1, x = reachTo(dir); if (Math.abs(x - front.x) < 300) { dir = -dir; x = reachTo(dir); }
    if (Math.abs(x - front.x) >= 200) for (let i = 0; i < 2; i++) { const t = makeNpc({ type: 'guard', x: x - dir * i * 40, state: 'hunter', face: -dir, extra: { look: 'hazmat', flamer: true, need: 9, post: -1 } }); t.y = groundAt(t.x); G.npcs.push(t); }
    announce(pickFrom(['Containment team to sector ' + (depth * 7 + 3) + '. Purge authorised.', 'Biohazard. Containment team deploying.', 'All staff clear the corridor. Containment in progress.']));
  }
  _alarmWas = G.alarm;
}

// the PA: the facility talks to itself. Words appear as a subtitle, the voice is muffled by the ceiling.
function announce(text) { G.paT = G.time; Sound.fx.pa && Sound.fx.pa(Math.min(18, Math.round(text.length / 4))); hint('PA:  ' + text, 3.2, true); }
