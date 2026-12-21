'use strict';
// SPREAD: things you can pick up, swing, throw, drink, push or break, and the elements they carry.
// Everything here is data plus a small set of behaviours, so new things are one line each:
//   status effects (shock, stun, burn, chill, drowsy, blind) on any body
//   zones on the floor (water, fuel, fire, ice, live water, smoke, foam, gas, acid, slime, jelly)
//   held items: melee, ranged, sprays, throwables, and consumables that act on pickup
//   strike: every host near someone hits them (RB / R key / tap S)

// ---------- status effects ----------
const STATUS_INFO = {
  shock: 'Shocked: the parasite loses its grip for a moment',
  stun: 'Stunned', burn: 'On fire', chill: 'Frozen stiff', drowsy: 'Drowsy', blind: 'Blinded'
};
function resists(b, el) { return b.res && (b.res[el] || 0) > G.time; }
function status(b, el, t) {
  if (!b || !b.alive || b.dying || t <= 0) return;
  if (resists(b, el)) return;
  b.st = b.st || {};
  if (el === 'burn' && (b.st.wet > 0 || zoneAt(b.x, 'water') || zoneAt(b.x, 'foam'))) return;   // wet things do not catch
  b.st[el] = Math.max(b.st[el] || 0, t);
  if (!b.infected) {   // staff react
    if (el === 'shock' || el === 'stun') { b.stagger = Math.max(b.stagger || 0, t); if (b.state === 'hunter' || b.state === 'hunt') b.shoveCd = Math.max(b.shoveCd || 0, t); }
    if (el === 'burn' && b.state !== 'out') { b.state = 'flee'; b.fleeT = 0; }
    if (el === 'drowsy' && t > 2.2 && b.type !== 'specimen') { b.state = 'out'; b.scared = 0; }
    if (el === 'blind') b.scared = Math.max(0, (b.scared || 0) - .3);
  } else if (el === 'shock' && b === controllable()[0]) hint(STATUS_INFO.shock, 1.6, true);
}
function statusStep(b, dt) {
  const s = b.st; if (!s) return;
  for (const k in s) if (s[k] > 0) s[k] = Math.max(0, s[k] - dt);
  if (s.burn > 0) {
    if (Math.random() < dt * 30) G.particles.push({ x: b.x + rand(-8, 8), y: b.y - rand(20, 90) * b.H, vx: rand(-20, 20), vy: -rand(60, 120), size: rand(4, 8), life: rand(.3, .6), kind: 'flame' });
    b.burnAcc = (b.burnAcc || 0) + dt; b.burnt = Math.min(1, (b.burnt || 0) + dt * .15);
    if (b.infected && b.burnAcc > 3.2 * TUNE.toughness) kill(b, 'fire');
    else if (!b.infected && b.burnAcc > 3.5 && b.type !== 'specimen') { b.burnt = .6; toRagdoll(b, pose(b, G.time), b.vx, -80); }
  } else b.burnAcc = Math.max(0, (b.burnAcc || 0) - dt);
  if (s.shock > 0 && Math.random() < dt * 14) G.particles.push({ x: b.x + rand(-10, 10), y: b.y - rand(20, 90) * b.H, vx: rand(-160, 160), vy: rand(-160, 60), size: 1, life: .25, kind: 'spark' });
  if (s.chill > 0 && Math.random() < dt * 6) G.particles.push({ x: b.x + rand(-10, 10), y: b.y - rand(10, 90) * b.H, vx: 0, vy: -10, size: rand(1, 2), life: .8, kind: 'mote' });
}
// how fast a body may move given its state
function statusSpeed(b) {
  const s = b.st; if (!s) return 1;
  let k = 1;
  if (s.stun > 0) return 0;
  if (s.chill > 0) k *= .45; if (s.drowsy > 0) k *= .6;
  if (b.res && (b.res.speed || 0) > G.time) k *= 1.35;
  return k;
}
// what the parasite's grip does to a host's intent
function statusInput(h, mv) {
  const s = h.st; if (!s) return mv;
  if (s.stun > 0) return 0;
  if (s.burn > 0) return h.face || 1;                                         // panic: runs blindly
  if (s.shock > 0) { const n = noise1(G.time * 3.1 + h.id * 5.3); return n < .33 ? -mv || -h.face * .7 : n > .8 ? 0 : mv * (.4 + Math.random() * .6); }   // scrambled
  if (s.drowsy > 0) return mv * .7 + (noise1(G.time * .9 + h.id) - .5) * .5;
  return mv;
}

// ---------- zones ----------
const ZONE_LIFE = { water: 22, fuel: 30, fire: 7, ice: 18, live: 1.6, smoke: 9, foam: 14, gas: 10, acid: 18, slime: 25, jelly: 25, lowg: 12 };
function zone(kind, x0, x1, life) {
  life = life ?? ZONE_LIFE[kind] ?? 12;
  const z = { kind, x0: Math.round(Math.min(x0, x1)), x1: Math.round(Math.max(x0, x1)), life, born: G.time, temp: true };
  // merge into an overlapping zone of the same kind
  const o = LV.zones.find(q => q.kind === kind && q.temp && q.x1 > z.x0 - 10 && q.x0 < z.x1 + 10);
  if (o) { o.x0 = Math.min(o.x0, z.x0); o.x1 = Math.max(o.x1, z.x1); o.life = Math.max(o.life, life); return o; }
  LV.zones.push(z); return z;
}
function overlaps(a, b) { return a.x1 > b.x0 && a.x0 < b.x1; }
function zonesStep(dt) {
  const Z = LV.zones;
  // elements meet
  for (const f of Z.filter(z => z.kind === 'fire' && z.life > 0)) {
    for (const q of Z) if (q.life > 0 && overlaps(f, q)) {
      if (q.kind === 'fuel') { q.kind = 'fire'; q.life = ZONE_LIFE.fire + 3; Sound.fx.fireBurst(panOf(q.x0)); }
      else if (q.kind === 'gas' && q.temp) { q.life = 0; explode((q.x0 + q.x1) / 2, -40, Math.max(120, (q.x1 - q.x0) / 2), 1); }
      else if (q.kind === 'water' || q.kind === 'foam') { f.life = Math.min(f.life, .2); }
      else if (q.kind === 'ice') { q.kind = 'water'; q.life = ZONE_LIFE.water; }
    }
    for (const p of LV.props || []) if (p.x > f.x0 && p.x < f.x1) heatProp(p, dt);
  }
  for (let i = Z.length - 1; i >= 0; i--) if (Z[i].temp && Z[i].life <= 0) { if (Z[i].kind === 'live') Z[i].kind = 'water', Z[i].life = 6; else Z.splice(i, 1); }
}
// what a zone does to a body standing in it
function zonesOnBody(b, dt) {
  if (b.y < -6) return;   // only the floor
  for (const z of LV.zones) {
    if (b.x < z.x0 || b.x > z.x1 || (z.life !== undefined && z.life <= 0)) continue;
    if (z.kind === 'fire') { status(b, 'burn', 2.5); wound(b, 8); }
    else if (z.kind === 'live') status(b, 'shock', 1.2);
    else if (z.kind === 'water' || z.kind === 'foam') { b.st = b.st || {}; b.st.wet = 2; if (b.st.burn) b.st.burn = 0; }
    else if (z.kind === 'gas' && z.temp) status(b, 'drowsy', 1.5);
    else if (z.kind === 'ice') status(b, 'chill', .4);
  }
}
const slickAt = x => !!(zoneAt(x, 'slime') || zoneAt(x, 'ice') || zoneAt(x, 'fuel'));
// a shock that lands in water lights the whole puddle
function shockAt(x, y, t = 1.4) {
  const w = LV.zones.find(z => z.kind === 'water' && x > z.x0 - 20 && x < z.x1 + 20 && y > -40);
  if (w) { w.kind = 'live'; w.life = ZONE_LIFE.live; for (let i = 0; i < 20; i++) G.particles.push({ x: rand(w.x0, w.x1), y: -rand(0, 6), vx: rand(-200, 200), vy: -rand(40, 220), size: 1, life: .3, kind: 'spark' }); Sound.fx.zap(panOf(x)); }
  for (const b of bodiesNear(x, y, 34)) status(b, 'shock', t);
}

// ---------- blasts ----------
function explode(x, y, r = 150, power = 1, o = {}) {
  G.cam.shake = Math.max(G.cam.shake, 10 + power * 6); Sound.fx.boom(panOf(x));
  G.fx.push({ kind: 'ring', x, y: y - 20, r: r * 1.2, t: 0, dur: .5, c: [255, 170, 90] });
  for (let i = 0; i < 26; i++) G.particles.push({ x, y: y - 20, vx: rand(-420, 420), vy: rand(-520, -80), size: rand(5, 11), life: rand(.3, .7), kind: 'flame' });
  for (let i = 0; i < 16; i++) G.particles.push({ x, y: y - 20, vx: rand(-200, 200), vy: rand(-200, -40), size: rand(10, 20), life: rand(.8, 1.6), kind: 'smoke' });
  for (const b of [...G.hosts, ...G.npcs]) {
    if (!b.alive || b.dying) continue;
    const d = Math.hypot(b.x - x, (b.y - 50) - y); if (d > r) continue;
    const k = 1 - d / r, dir = sgn(b.x - x || 1);
    if (b.infected) { if (k > .45 * (o.soft ? 2 : 1)) friendly(b, dir * 520 * k, -380 * k); else { b.vx = dir * 400 * k; b.vy = -300 * k; b.ground = false; b.fly = true; b.stagger = .6; } }
    else if (b.type === 'guard' && !b.suitOff && k < .6) { b.stagger = 1.6; b.vx = dir * 360 * k; b.suitOff = k > .35; }
    else if (k > .5 && !o.soft) toRagdoll(b, pose(b, G.time), dir * 520 * k, -420 * k);
    else { b.stagger = 1.4; b.vx = dir * 360 * k; b.vy = -280 * k; b.ground = false; b.fly = true; status(b, 'burn', o.noFire ? 0 : 1.2 * k); }
  }
  for (const t of LV.tanks) if (!t.burst && Math.abs(t.x - x) < r) smashTank(t, null);
  for (const p of LV.props || []) if (Math.abs(p.x - x) < r) { damageProp(p, 3 * power, 'blast'); p.vx += sgn(p.x - x || 1) * 300 / p.mass; p.vy -= 260 / p.mass; }
  for (const d of LV.devices || []) if (Math.abs(d.x - x) < r * .8 && DEVICES[d.type].fragile) breakDevice(d);
  if (!o.noFire) zone('fire', x - r * .35, x + r * .35, 4);
  for (const b of G.npcs) if (Math.hypot(b.x - x, b.y - 50 - y) < r * 1.3) wound(b, 12);
  glassAt(x, r * .5);
  witness(x, 1.5, y);
}

// ---------- flying things ----------
// G.proj: { x, y, vx, vy, grav, kind:'bolt'|'arc', item, owner, life }
function launch(owner, item, x, y, vx, vy, grav) { (G.proj = G.proj || []).push({ x, y, vx, vy, grav, item, owner, life: 3 }); }
function projStep(dt) {
  const P = G.proj || []; if (!P.length) return;
  for (let i = P.length - 1; i >= 0; i--) {
    const p = P[i], def = ITEMS[p.item];
    p.life -= dt; p.age = (p.age || 0) + dt; p.vy += p.grav * dt; const ox = p.x; p.x += p.vx * dt; p.y += p.vy * dt;
    if (p.trail) G.particles.push({ x: p.x, y: p.y, vx: 0, vy: 0, size: 2, life: .2, kind: p.trail });
    let hit = null, at = null;
    const lob = def.cat === 'thrown' || def.cat === 'legacy';
    for (const b of [...G.npcs, ...G.hosts]) if (b !== p.owner && !(lob && b.infected) && !(p.age < .12 && b.infected) && b.alive && !b.dying && Math.abs(b.x - p.x) < 12 * b.W + 4 && p.y > b.y - 100 * b.H && p.y < b.y + 2) { hit = b; break; }
    for (const B of LV.barriers) if (B.open < .78 && (ox - B.x) * (p.x - B.x) <= 0) at = 'wall';
    for (const pr of LV.props || []) if (Math.abs(pr.x - p.x) < pr.w / 2 && p.y > pr.y - pr.h && p.y < pr.y) { at = pr; break; }
    const floor = p.y >= groundAt(p.x) - 1;
    if (hit || at || floor || p.life <= 0) {
      P.splice(i, 1);
      const x = hit ? hit.x : p.x, y = Math.min(p.y, groundAt(p.x));
      if (at && at !== 'wall') damageProp(at, def.power || 1, def.el);
      if (def.impact) def.impact(x, y, hit, p);
    }
  }
}

// ---------- the catalogue ----------
// cat: melee (Strike or Y swings it), ranged / spray / thrown (Y), buff (works the moment it is picked up)
// icon: [shape, colour, accent]   shapes: stick blade axe gun long can spray bottle flask jar ball box syringe pill card patch cup tool phone
const hitAll = (x, y, r, f, except) => { for (const b of bodiesNear(x, y, r, except)) f(b); };
const knock = (b, dir, p) => { b.vx = dir * p / weightOf(b); b.vy = -p * .35 / weightOf(b); b.ground = false; b.fly = true; b.stagger = Math.max(b.stagger || 0, .5); b.held = false; b.task = null; };
const zoneAround = (kind, w, life) => (x) => zone(kind, x - w / 2, x + w / 2, life);
const lure = (x, t = 8, r = 700) => { for (const n of G.npcs) if (n.alive && !n.infected && Math.abs(n.x - x) < r && !['flee', 'cower', 'out', 'retreat', 'guard'].includes(n.state)) { n.lure = { x, t }; } Sound.fx.alarmHit && Sound.fx.ui(); };
const sporeBurst = (x, y, r) => { for (const n of G.npcs.slice()) if (infectable(n) && Math.hypot(n.x - x, n.y - 50 - y) < r && !n.bloodT) n.bloodT = G.time + rand(1.5, 3); spray(x, y - 20, 20, 0, true, .7); };   // it takes a moment to take hold
const ITEMS = {
  // ---- the originals ----
  rifle: { name: 'Spore rifle', cat: 'legacy', uses: 3, tip: 'Pierces: infects everyone in the line, kills hosts in the way' },
  grenade: { name: 'Bile grenade', cat: 'legacy', uses: 2, tip: 'Infects a crowd, shreds hosts at the centre' },
  prod: { name: 'Shock prod', cat: 'legacy', uses: 4, tip: 'Chains between bodies, fries suits, does not care whose' },
  blower: { name: 'Leaf blower', cat: 'legacy', uses: 6, tip: 'Blows everyone away. Everyone.' },
  gasnade: { name: 'Gas grenade', cat: 'legacy', uses: 2, tip: 'Puts staff to sleep, slows the hive' },
  // ---- melee: reach, power (knock), stun seconds, element, durability ----
  pipe: { name: 'Lead pipe', cat: 'melee', uses: 12, reach: 52, power: 260, stun: 1.2, icon: ['stick', '#7a8288'] },
  bat: { name: 'Softball bat', cat: 'melee', uses: 10, reach: 56, power: 340, stun: 1.4, icon: ['stick', '#a07a4a'] },
  crowbar: { name: 'Crowbar', cat: 'melee', uses: 14, reach: 50, power: 240, stun: 1, pry: true, tip: 'Also pries open lockers and jammed shutters', icon: ['tool', '#a02a2a'] },
  wrench: { name: 'Pipe wrench', cat: 'melee', uses: 12, reach: 46, power: 230, stun: 1.3, icon: ['tool', '#8a9094'] },
  axe: { name: 'Fire axe', cat: 'melee', uses: 8, reach: 58, power: 300, stun: 1.5, breaks: 3, tip: 'Splits crates, doors and cameras', icon: ['axe', '#c03030'] },
  mop: { name: 'Mop', cat: 'melee', uses: 16, reach: 64, power: 180, stun: .6, zone: 'water', tip: 'Leaves the floor wet', icon: ['stick', '#c8c0a0'] },
  broom: { name: 'Broom', cat: 'melee', uses: 16, reach: 66, power: 200, stun: .7, icon: ['stick', '#b09060'] },
  scalpel: { name: 'Scalpel', cat: 'melee', uses: 6, reach: 34, power: 90, stun: .4, infects: true, tip: 'A nick is enough: the cut person joins the hive', icon: ['blade', '#d0d8dc'] },
  bonesaw: { name: 'Bone saw', cat: 'melee', uses: 8, reach: 40, power: 160, stun: .9, infects: true, icon: ['blade', '#9aa4a8'] },
  baton: { name: 'Stun baton', cat: 'melee', uses: 10, reach: 48, power: 160, stun: 2.4, el: 'shock', icon: ['stick', '#2a2e30', '#e8d860'] },
  cattleprod: { name: 'Cattle prod', cat: 'melee', uses: 8, reach: 60, power: 140, stun: 2.8, el: 'shock', icon: ['long', '#4a5a3a', '#e8d860'] },
  sledge: { name: 'Sledgehammer', cat: 'melee', uses: 6, reach: 54, power: 460, stun: 2, breaks: 4, slow: true, icon: ['axe', '#5a5e60'] },
  shovel: { name: 'Shovel', cat: 'melee', uses: 12, reach: 58, power: 280, stun: 1.2, icon: ['axe', '#6a7074'] },
  ivpole: { name: 'IV pole', cat: 'melee', uses: 10, reach: 72, power: 200, stun: .8, icon: ['long', '#c8d0d4'] },
  chair: { name: 'Folding chair', cat: 'melee', uses: 4, reach: 50, power: 380, stun: 1.8, tip: 'Breaks after a few swings', icon: ['box', '#7a6a5a'] },
  tray: { name: 'Steel tray', cat: 'melee', uses: 8, reach: 42, power: 150, stun: 1, block: true, tip: 'Also blocks one dart', icon: ['card', '#b8c0c4'] },
  keyboard: { name: 'Keyboard', cat: 'melee', uses: 5, reach: 44, power: 170, stun: .9, icon: ['card', '#30343a'] },
  clipboard: { name: 'Clipboard', cat: 'melee', uses: 6, reach: 40, power: 120, stun: .6, icon: ['card', '#b0905a'] },
  torch: { name: 'Welding torch', cat: 'melee', uses: 10, reach: 46, power: 120, stun: .8, el: 'burn', tip: 'Sets things alight', icon: ['tool', '#3a4a6a', '#ff9a30'] },
  chain: { name: 'Length of chain', cat: 'melee', uses: 12, reach: 70, power: 240, stun: 1.1, metal: true, icon: ['long', '#6a7074'] },
  rebar: { name: 'Rebar', cat: 'melee', uses: 12, reach: 60, power: 260, stun: 1.1, icon: ['long', '#7a5a4a'] },
  plank: { name: 'Plank with a nail', cat: 'melee', uses: 7, reach: 58, power: 280, stun: 1.2, icon: ['stick', '#9a7a4a'] },
  extinguisher: { name: 'Fire extinguisher', cat: 'spray', uses: 6, range: 170, el: 'foam', power: 160, tip: 'Puts out fires, blinds, slips', icon: ['can', '#c82a2a'] },
  // ---- ranged: projectiles and beams ----
  nailgun: { name: 'Nail gun', cat: 'ranged', uses: 8, speed: 900, power: 1, stun: .8, knockP: 120, icon: ['gun', '#e8a030'] },
  staplegun: { name: 'Staple gun', cat: 'ranged', uses: 10, speed: 700, power: .5, stun: .5, knockP: 60, icon: ['gun', '#3a6ac8'] },
  rivetgun: { name: 'Rivet gun', cat: 'ranged', uses: 6, speed: 1000, power: 2, stun: 1.2, knockP: 260, icon: ['gun', '#7a7e82'] },
  taser: { name: 'Taser', cat: 'ranged', uses: 4, speed: 650, power: .3, stun: 2.6, el: 'shock', tip: 'Shocks, and lights up any puddle it lands in', icon: ['gun', '#e8d020'] },
  tranq: { name: 'Tranquilliser rifle', cat: 'ranged', uses: 3, speed: 1100, power: .3, stun: 0, el: 'drowsy', elT: 6, icon: ['long', '#4a6a5a'] },
  pistol: { name: 'Security pistol', cat: 'ranged', uses: 6, speed: 1400, power: 3, stun: 1.5, knockP: 300, kills: true, tip: 'Lethal. Loud. Everyone hears it.', loud: 2, icon: ['gun', '#26292b'] },
  flaregun: { name: 'Flare gun', cat: 'ranged', uses: 3, speed: 620, power: 1, stun: .6, el: 'burn', zone: 'fire', loud: 1, icon: ['gun', '#e85030'] },
  dartgun: { name: 'Spore dart gun', cat: 'ranged', uses: 5, speed: 800, power: .2, stun: .3, infects: true, tip: 'Infects at range, through a crowd if you aim well', icon: ['gun', '#8a2a3a'] },
  harpoon: { name: 'Cable harpoon', cat: 'ranged', uses: 3, speed: 900, power: 1, stun: 1, pull: true, tip: 'Drags whoever it hits back to the hive', icon: ['long', '#5a6064'] },
  slingshot: { name: 'Slingshot', cat: 'ranged', uses: 12, speed: 650, power: .6, stun: .7, knockP: 80, arc: 300, icon: ['tool', '#8a6a3a'] },
  // ---- sprays: short cones ----
  pepper: { name: 'Pepper spray', cat: 'spray', uses: 5, range: 130, el: 'blind', elT: 5, tip: 'Blinded staff cannot see the hive', icon: ['spray', '#d04020'] },
  hose: { name: 'Pressure hose', cat: 'spray', uses: 10, range: 220, el: 'water', power: 340, tip: 'Knocks people over and soaks the floor', icon: ['spray', '#3a8ad0'] },
  flamer: { name: 'Weed burner', cat: 'spray', uses: 6, range: 150, el: 'burn', power: 60, icon: ['spray', '#e07020'] },
  acidspray: { name: 'Acid sprayer', cat: 'spray', uses: 5, range: 140, el: 'acid', power: 40, tip: 'Eats suits and leaves a spill', icon: ['spray', '#b8d030'] },
  cryo: { name: 'Cryo spray', cat: 'spray', uses: 6, range: 140, el: 'chill', elT: 5, zone: 'ice', icon: ['spray', '#9ad8f0'] },
  sporemist: { name: 'Spore mister', cat: 'spray', uses: 4, range: 110, el: 'infect', tip: 'Infects everyone in a short cone', icon: ['spray', '#a02a40'] },
  flash: { name: 'Camera flash', cat: 'spray', uses: 6, range: 260, el: 'blind', elT: 3, tip: 'Blinds everyone looking this way', icon: ['phone', '#30343a', '#ffffff'] },
  megaphone: { name: 'Megaphone', cat: 'spray', uses: 4, range: 320, el: 'stun', elT: 1.6, loud: 1.2, tip: 'Freezes staff in front; very loud', icon: ['cup', '#e8e0d0'] },
  laser: { name: 'Laser pointer', cat: 'spray', uses: 8, range: 400, el: 'lure', tip: 'Staff and specimens follow the dot', icon: ['phone', '#30343a', '#ff3030'] },
  // ---- thrown: arcs that do something where they land ----
  molotov: { name: 'Fuel bottle', cat: 'thrown', uses: 2, el: 'burn', impact: (x) => { zone('fire', x - 70, x + 70, 6); zone('fuel', x - 90, x + 90, 6); Sound.fx.glass(panOf(x), true); Sound.fx.fireBurst(panOf(x)); witness(x, 1); }, icon: ['bottle', '#8a6a2a', '#ff8030'] },
  acidbeaker: { name: 'Beaker of acid', cat: 'thrown', uses: 2, impact: (x) => { zone('acid', x - 60, x + 60, 14); Sound.fx.glass(panOf(x), false); for (const b of bodiesNear(x, 0, 70)) if (b.type === 'guard' || b.armor) { b.suitOff = true; b.armor = false; } }, tip: 'Eats through suits', icon: ['flask', '#c8e040'] },
  nitrogen: { name: 'Liquid nitrogen flask', cat: 'thrown', uses: 2, impact: (x) => { zone('ice', x - 80, x + 80, 16); for (const b of bodiesNear(x, 0, 90)) status(b, 'chill', 6); Sound.fx.glass(panOf(x), false); for (let i = 0; i < 20; i++) G.particles.push({ x: x + rand(-60, 60), y: -rand(0, 40), vx: rand(-60, 60), vy: -rand(20, 80), size: rand(8, 16), life: rand(.8, 1.4), kind: 'mistpuff' }); }, icon: ['flask', '#c8e8f8'] },
  smoke: { name: 'Smoke canister', cat: 'thrown', uses: 2, impact: (x) => { zone('smoke', x - 150, x + 150, 10); for (let i = 0; i < 40; i++) G.particles.push({ x: x + rand(-120, 120), y: -rand(0, 120), vx: rand(-30, 30), vy: -rand(5, 30), size: rand(20, 40), life: rand(2, 4), kind: 'smoke' }); }, tip: 'Nobody can see through it', icon: ['can', '#6a7074'] },
  flashbang: { name: 'Flashbang', cat: 'thrown', uses: 1, impact: (x) => { G.flash = 1; for (const n of G.npcs) if (Math.abs(n.x - x) < 420 && !walled(n.x, x)) { status(n, 'blind', 5); status(n, 'stun', 1.5); } Sound.fx.boom(panOf(x)); witness(x, .4); }, icon: ['can', '#3a4a3a', '#ffffff'] },
  emp: { name: 'EMP charge', cat: 'thrown', uses: 1, impact: (x) => { empAt(x, 520); }, tip: 'Kills power nearby: drones, turrets, cameras, shutters, suits', icon: ['box', '#2a3a5a', '#6ab0ff'] },
  magpuck: { name: 'Magnet puck', cat: 'thrown', uses: 2, impact: (x) => { LV.magnets.push({ x, y: -30, range: 200, temp: 6, period: 0, on: 1, offset: 0 }); }, tip: 'A magnet for six seconds wherever it lands', icon: ['ball', '#b03030', '#c8c8c8'] },
  sporedish: { name: 'Petri dish of spores', cat: 'thrown', uses: 2, impact: (x, y) => sporeBurst(x, y, 60), tip: 'Infects whoever it splashes, a moment later', icon: ['jar', '#c84a5a'] },
  bottle: { name: 'Glass bottle', cat: 'thrown', uses: 1, impact: (x, y, hit) => { if (hit) { hit.stagger = 1.4; wound(hit, 10); } glassAt(x, 50); Sound.fx.glass(panOf(x), false); lure(x, 5, 500); }, tip: 'Smashes loudly: staff go to look', icon: ['bottle', '#5a8a5a'] },
  tincan: { name: 'Tin can', cat: 'thrown', uses: 3, impact: (x) => { lure(x, 7, 600); Sound.fx.clank(panOf(x)); }, tip: 'A noise somewhere else', icon: ['can', '#a0a8ac'] },
  alarmclock: { name: 'Alarm clock', cat: 'thrown', uses: 1, impact: (x) => { lure(x, 14, 900); Sound.fx.alarmHit(panOf(x)); }, tip: 'Rings where it lands; staff go to switch it off', icon: ['ball', '#c84040', '#e8e0d0'] },
  brick: { name: 'Brick', cat: 'thrown', uses: 2, power: 2, impact: (x, y, hit) => { if (hit) { hit.stagger = 2; knock(hit, sgn(hit.x - G.hosts[0]?.x || 1), 200); } Sound.fx.clank(panOf(x)); }, icon: ['box', '#9a4a3a'] },
  slimejar: { name: 'Jar of slime', cat: 'thrown', uses: 2, impact: zoneAround('slime', 160, 20), tip: 'Nobody keeps their footing', icon: ['jar', '#78d0b8'] },
  gelvial: { name: 'Bounce gel vial', cat: 'thrown', uses: 2, impact: zoneAround('jelly', 120, 20), icon: ['flask', '#e070c0'] },
  gravvial: { name: 'Gravity serum vial', cat: 'thrown', uses: 1, impact: zoneAround('lowg', 260, 12), icon: ['flask', '#8a9ae8'] },
  sleepvial: { name: 'Sedative vial', cat: 'thrown', uses: 2, impact: (x) => { zone('gas', x - 110, x + 110, 9); }, tip: 'Staff in the cloud fall asleep. Also flammable.', icon: ['flask', '#6a9a4a'] },
  pipebomb: { name: 'Pipe bomb', cat: 'thrown', uses: 1, impact: (x, y) => explode(x, y, 170, 1.3), icon: ['stick', '#5a5e60', '#e04030'] },
  oilcan: { name: 'Oil can', cat: 'thrown', uses: 2, impact: zoneAround('fuel', 180, 30), tip: 'Slippery, and it burns', icon: ['can', '#4a4030'] },
  waterballoon: { name: 'Water bag', cat: 'thrown', uses: 3, impact: (x) => { zone('water', x - 90, x + 90, 20); Sound.fx.splash(panOf(x)); }, tip: 'Wet floors carry shocks', icon: ['ball', '#4a9ae0'] },
  firecracker: { name: 'Firecrackers', cat: 'thrown', uses: 2, impact: (x) => { lure(x, 6, 800); for (let i = 0; i < 18; i++) G.particles.push({ x, y: -10, vx: rand(-200, 200), vy: -rand(100, 300), size: 1, life: .5, kind: 'spark' }); for (const n of G.npcs) if (Math.abs(n.x - x) < 120) status(n, 'stun', .8); }, icon: ['stick', '#d03030'] },
  // ---- consumables: they take effect when picked up ----
  adrenaline: { name: 'Adrenaline shot', cat: 'buff', buff: { armor: 1 }, tip: 'Every host shrugs off one more hit', icon: ['syringe', '#e04040'] },
  bandage: { name: 'Field dressing', cat: 'buff', buff: { cure: true }, tip: 'Fixes limps, burns, acid and shocks', icon: ['patch', '#e8e0d0'] },
  energy: { name: 'Energy drink', cat: 'buff', buff: { speed: 20 }, tip: 'The hive moves faster for a while', icon: ['can', '#40c060'] },
  coffee: { name: 'Thermos of coffee', cat: 'buff', buff: { res: { drowsy: 60 } }, tip: 'Immune to sedatives for a minute', icon: ['cup', '#6a4a30'] },
  rebreather: { name: 'Rebreather', cat: 'buff', buff: { lungs: 60 }, tip: 'Breathe under water for a minute', icon: ['patch', '#3a5a7a'] },
  rubbergloves: { name: 'Rubber gloves', cat: 'buff', buff: { res: { shock: 60 } }, tip: 'Shocks do nothing for a minute', icon: ['patch', '#e8d040'] },
  firefoil: { name: 'Fire blanket', cat: 'buff', buff: { res: { burn: 45 } }, icon: ['patch', '#c0c4c8'] },
  thermal: { name: 'Thermal pack', cat: 'buff', buff: { res: { chill: 60 } }, icon: ['patch', '#e07030'] },
  labcoat: { name: 'Clean lab coat', cat: 'buff', buff: { disguise: 45 }, tip: 'Staff take much longer to get suspicious', icon: ['box', '#e8ecec'] },
  badge: { name: 'Security badge', cat: 'buff', buff: { badge: true }, tip: 'Guards wave the hive through one post', icon: ['card', '#3a6ac8'] },
  calm: { name: 'Beta blockers', cat: 'buff', buff: { calm: true }, tip: 'Hosts stop twitching; nearby staff relax', icon: ['pill', '#a0a0f0'] },
  stim: { name: 'Muscle stim', cat: 'buff', buff: { strong: 40 }, tip: 'Strikes hit twice as hard', icon: ['syringe', '#e8a030'] },
  booster: { name: 'Spore booster', cat: 'buff', buff: { reach: 60 }, tip: 'The hive holds together over a longer distance', icon: ['syringe', '#c83a5a'] },
  painkiller: { name: 'Painkillers', cat: 'buff', buff: { cure: true, armor: 0 }, icon: ['pill', '#e8e8e8'] },
  antacid: { name: 'Neutraliser', cat: 'buff', buff: { res: { acid: 60 } }, tip: 'Acid does nothing for a minute', icon: ['flask', '#e8e8f0'] },
  nutrient: { name: 'Nutrient gel', cat: 'buff', buff: { armor: 1, cure: true }, icon: ['jar', '#e8a8b8'] },
  earplugs: { name: 'Ear defenders', cat: 'buff', buff: { res: { stun: 60 } }, tip: 'Megaphones and flashbangs do nothing', icon: ['patch', '#e0c020'] },
  goggles: { name: 'Safety goggles', cat: 'buff', buff: { res: { blind: 60 } }, icon: ['patch', '#9ad0e8'] },
  keycard: { name: 'Keycard', cat: 'buff', buff: { key: true }, tip: 'Opens the next locked shutter you touch', icon: ['card', '#e8e8e8', '#c83030'] },
  sugar: { name: 'Vending snack', cat: 'buff', buff: { speed: 8, cure: true }, icon: ['box', '#e8c040'] }
};
const GEAR = ITEMS;   // the earlier code reads GEAR[...].name / .tip
for (const k in ITEMS) { const d = ITEMS[k]; d.ammo = d.uses || 1; if (!d.icon) d.icon = null; }
const ITEM_POOLS = {
  melee: Object.keys(ITEMS).filter(k => ITEMS[k].cat === 'melee'),
  ranged: Object.keys(ITEMS).filter(k => ITEMS[k].cat === 'ranged' || ITEMS[k].cat === 'spray'),
  thrown: Object.keys(ITEMS).filter(k => ITEMS[k].cat === 'thrown' || k === 'grenade' || k === 'gasnade'),
  buff: Object.keys(ITEMS).filter(k => ITEMS[k].cat === 'buff'),
  legacy: Object.keys(ITEMS).filter(k => ITEMS[k].cat === 'legacy')
};

// ---------- using things ----------
function applyBuff(type, act) {
  const b = ITEMS[type].buff, now = G.time;
  for (const h of act) {
    h.res = h.res || {}; h.st = h.st || {};
    if (b.armor) h.armorHits = (h.armorHits || 0) + b.armor;
    if (b.cure) { h.limp = 0; h.crawl = false; h.armHurt = false; h.acid = 0; h.mist = 0; for (const k of ['burn', 'shock', 'stun', 'chill', 'drowsy']) h.st[k] = 0; }
    if (b.speed) h.res.speed = now + b.speed;
    if (b.res) for (const k in b.res) h.res[k] = now + b.res[k];
    if (b.lungs) h.res.lungs = now + b.lungs;
    if (b.disguise) h.res.disguise = now + b.disguise;
    if (b.strong) h.res.strong = now + b.strong;
  }
  if (b.reach) G.reachBoost = now + b.reach;
  if (b.badge) G.badge = (G.badge || 0) + 1;
  if (b.key) G.keys = (G.keys || 0) + 1;
  if (b.calm) { for (const n of G.npcs) if (Math.abs(n.x - act[0].x) < 600 && n.state !== 'flee') n.scared = 0; for (const h of act) h.twitch = 0; }
  hint(ITEMS[type].name + (ITEMS[type].tip ? ': ' + ITEMS[type].tip.toLowerCase() : ''), 2.6, true);
  Sound.fx.ui();
}
// the front-most host with something in hand uses it (Y)
function useItem(c) {
  const type = c.gear.type, def = ITEMS[type], dir = c.face || 1, J = pose(c, G.time), hx = J.handF[0], hy = J.handF[1];
  if (def.cat === 'melee') { swing(c, def); return; }
  c.gear.ammo--; c.shoving = .25; G.stats.shots = (G.stats.shots || 0) + 1;
  if (def.loud) witness(c.x, def.loud, c.y);
  if (def.cat === 'ranged') {
    const p = { x: hx, y: hy, vx: dir * def.speed + c.vx * .3, vy: def.arc ? -def.arc : 0, grav: def.arc ? 900 : 0, item: type, owner: c, life: 1.4, trail: def.el === 'burn' ? 'flame' : 'spark' };
    (G.proj = G.proj || []).push(p);
    Sound.fx.shoot(panOf(hx)); if (def.loud > 1) G.cam.shake = Math.max(G.cam.shake, 5);
  } else if (def.cat === 'spray') sprayCone(c, def, dir, hx, hy);
  else if (def.cat === 'thrown') { launch(c, type, hx, hy - 6, dir * 420 + c.vx * .5, -340, 950); Sound.fx.twitch(panOf(hx)); }
  if (c.gear.ammo <= 0) { hint(def.name + ' used up', 1.4, true); c.gear = null; }
}
// what a ranged hit does (called from projStep through ITEMS[type].impact for bolts)
function boltImpact(x, y, hit, p) {
  const def = ITEMS[p.item], dir = sgn(p.vx || 1);
  if (def.zone) zone(def.zone, x - 50, x + 50);
  if (def.el === 'shock') shockAt(x, y, def.stun);
  if (!hit) return;
  if (def.infects && infectable(hit)) { infect(hit, null); return; }
  if (def.pull && p.owner) { hit.vx = sgn(p.owner.x - hit.x) * 420; hit.vy = -120; hit.ground = false; hit.fly = true; hit.stagger = 1.2; return; }
  if (hit.infected) { if (def.kills || def.power >= 2) friendly(hit, dir * 300, -120); else { status(hit, def.el || 'stun', def.stun || .5); } return; }
  if (hit.type === 'guard' && !hit.suitOff && !def.kills && def.el !== 'shock') { hit.stagger = .4; Sound.fx.clank(panOf(x)); return; }
  if (def.kills) { toRagdoll(hit, pose(hit, G.time), dir * 300, -60); witness(x, 1.3, y); return; }
  if (def.el && def.el !== 'shock') status(hit, def.el, def.elT || def.stun || 1);
  if (def.el === 'shock' && (hit.type === 'guard' || hit.armor)) { hit.suitOff = true; hit.armor = false; }
  if (def.stun) status(hit, 'stun', def.stun);
  if (def.knockP) knock(hit, dir, def.knockP);
  if ((def.power || 0) >= .5 || def.el === 'burn') wound(hit, 10);
}
for (const k in ITEMS) if (ITEMS[k].cat === 'ranged') ITEMS[k].impact = boltImpact;
function sprayCone(c, def, dir, hx, hy) {
  const r = def.range, inCone = b => (b.x - c.x) * dir > 0 && Math.abs(b.x - c.x) < r && Math.abs(b.y - c.y) < 70;
  for (let i = 0; i < 18; i++) G.particles.push({ x: hx, y: hy, vx: dir * rand(r * 1.6, r * 2.6), vy: rand(-80, 60), size: rand(4, 9), life: rand(.25, .45), kind: def.el === 'burn' ? 'flame' : def.el === 'water' || def.el === 'foam' ? 'mistpuff' : def.el === 'chill' ? 'mistpuff' : def.el === 'acid' ? 'acidsmoke' : def.el === 'infect' ? 'blood' : 'gas', transfer: def.el === 'infect' });
  for (const b of [...G.npcs, ...G.hosts]) if (b !== c && b.alive && !b.dying && inCone(b)) {
    if (def.el === 'infect') { if (infectable(b)) infect(b, c); continue; }
    if (def.el === 'lure') { if (!b.infected) b.lure = { x: c.x + dir * r, t: 6 }; continue; }
    if (def.el === 'water' || def.el === 'foam') { if (b.st) b.st.burn = 0; if (def.power) knock(b, dir, def.power * (1 - Math.abs(b.x - c.x) / r)); if (def.el === 'foam') status(b, 'blind', 1.5); continue; }
    if (def.el === 'acid') { if (b.type === 'guard' || b.armor) { b.suitOff = true; b.armor = false; } else status(b, 'stun', .6); continue; }
    if (b.infected && def.el === 'stun') continue;   // the hive is not scared of its own noise
    status(b, def.el, def.elT || 2.5);
  }
  if (def.el === 'water') zone('water', c.x + dir * 40, c.x + dir * r, 18);
  if (def.el === 'foam') zone('foam', c.x + dir * 30, c.x + dir * r, 14);
  if (def.el === 'acid') zone('acid', c.x + dir * 60, c.x + dir * r, 10);
  if (def.el === 'burn') zone('fire', c.x + dir * 60, c.x + dir * r, 3);
  if (def.zone && def.el === 'chill') zone(def.zone, c.x + dir * 40, c.x + dir * r, 12);
  if (def.el === 'water') for (const z of LV.zones) if (z.kind === 'fire' && (z.x0 - c.x) * dir < r) z.life = Math.min(z.life, .2);
  for (const p of LV.props || []) if ((p.x - c.x) * dir > 0 && Math.abs(p.x - c.x) < r) { if (def.el === 'burn') heatProp(p, .6); if (def.power) p.vx += dir * def.power / p.mass; }
  if (def.el === 'blind' && def.range > 200) G.flash = .5;
  Sound.fx.gust(panOf(hx));
}
// a melee swing at whatever is in front
function swing(c, def) {
  const dir = c.face || 1, reach = def ? def.reach : 40, strong = c.res && (c.res.strong || 0) > G.time ? 2 : 1;
  c.shoving = .28; c.swingT = .3;
  let hitSomething = false;
  for (const b of [...G.npcs, ...G.hosts]) {
    if (b === c || !b.alive || b.dying || b.infected) continue;
    if ((b.x - c.x) * dir < -6 || Math.abs(b.x - c.x) > reach || Math.abs(b.y - c.y) > 60) continue;
    hitSomething = true;
    if (def && def.infects && infectable(b)) { infect(b, c); continue; }
    const power = (def ? def.power : 150) * strong, stun = (def ? def.stun : .7) * strong;
    if (b.type === 'guard' && !b.suitOff) { b.hurt = (b.hurt || 0) + (def ? 1 : .5) * strong; b.stagger = .5; b.vx = dir * 120; Sound.fx.clank(panOf(b.x)); if (b.hurt >= 4) { b.state = 'out'; b.outT = 12; b.suitOff = true; } continue; }
    if (isCritter(c)) { if (b.type !== 'specimen') { wound(b, 12); status(b, 'stun', .5); b.vx = dir * 60; b.state = b.state === 'out' ? 'out' : 'cower'; } Sound.fx.twitch(panOf(b.x)); hitSomething = true; witness(c.x, .2, c.y); continue; }
    knock(b, dir, power); status(b, 'stun', stun); wound(b, 10);
    if (def && def.el) { if (def.el === 'shock') shockAt(b.x, b.y - 50, def.stun); else status(b, def.el, 2.5); }
    b.hurt = (b.hurt || 0) + (def ? 1.2 : .6) * strong;
    if (b.hurt >= 2.4 && b.type !== 'specimen') { b.state = 'out'; b.outT = 9; b.scared = 0; }   // knocked out: easy to infect
    else if (b.state !== 'out' && b.type !== 'specimen') { b.state = 'cower'; }
    spray(b.x, b.y - 60 * b.H, 4, dir, false, .4);
  }
  for (const p of LV.props || []) if ((p.x - c.x) * dir > -6 && Math.abs(p.x - c.x) < reach + p.w / 2 && Math.abs(p.y - c.y) < 80) { hitSomething = true; damageProp(p, (def && def.breaks) || 1, def && def.el); p.vx += dir * 60 / p.mass; }
  for (const d of LV.devices || []) if ((d.x - c.x) * dir > -6 && Math.abs(d.x - c.x) < reach + 20 && DEVICES[d.type].fragile) { hitSomething = true; breakDevice(d); }
  for (const t of LV.tanks) if (!t.burst && Math.abs(t.x - c.x) < reach + 30 && (t.x - c.x) * dir > -10) { hitSomething = true; smashTank(t, [c]); }
  // a rat cannot swing anything, but it can chew through a cable: lights die, scanners go blind, a fuse box
  // shorts the room, a reader's latch fails open, and a chewed live cable in water is a trap for whoever wades in
  if (c.type === 'rat') for (const d of LV.devices || []) {
    const D = DEVICES[d.type]; if (d.broken || !(D.powered || d.type === 'fusebox') || Math.abs(d.x - c.x) > reach + 24) continue;
    hitSomething = true; d.gnaw = (d.gnaw || 0) + 1; Sound.fx.twitch(panOf(d.x));
    if (d.gnaw < 3) { if (d.gnaw === 1) hint('Teeth in the insulation', 1, true); continue; }
    for (let i = 0; i < 12; i++) G.particles.push({ kind: 'spark', x: d.x + rand(-6, 6), y: (d.y || -60) + 20, vx: rand(-160, 160), vy: rand(-200, 0), size: 1.4, life: .5 });
    Sound.fx.zap && Sound.fx.zap(panOf(d.x));
    if (d.type === 'fusebox') { d.cut = true; const [a, b] = roomOf(d.x); setPower(a, b, true); hint('Chewed through: the room goes dark', 2, true); }
    else if (d.type === 'reader') { breakDevice(d); const b = barrier(d.door); if (b) b.locked = true; hint('The latch fails open', 1.8, true); }
    else if (d.type === 'livecable') { d.exposed = true; if (poolAt(d.x) || zoneAt(d.x, 'water')) shockAt(d.x, -10, 2.4); hint('Bare copper, live', 1.6, true); }
    else { breakDevice(d); hint(D.name + ': dead', 1.4, true); }
  }
  // a card reader can be torn open: the latch fails and the door gives, but it rings straight through to security
  for (const d of LV.devices || []) if (d.type === 'reader' && !d.broken && !isCritter(c) && (d.x - c.x) * dir > -6 && Math.abs(d.x - c.x) < reach + 20) {
    hitSomething = true; d.hits = (d.hits || 0) + (def ? 1.5 : 1) * strong; Sound.fx.clank(panOf(d.x));
    if (d.hits >= 4) { breakDevice(d); const b = barrier(d.door); if (b) b.locked = true; G.alarm = 1; witness(d.x, 1.2, -60); hint('The reader shorts and the door gives. The alarm is ringing', 2.4, true); }
    else if (d.hits >= 2 && !d.warned) { d.warned = true; hint('The casing is coming loose', 1.4, true); }
  }
  // glass partitions crack under blows and finally give: loud, and it leaves shards and a cut hand
  for (const b of LV.barriers) if (b.kind === 'glass' && b.open < .5 && !isCritter(c) && (b.x - c.x) * dir > -6 && Math.abs(b.x - c.x) < reach + 14) {
    hitSomething = true; b.cracks = (b.cracks || 0) + (def ? 1 + (def.breaks || 0) + (def.power || 0) / 150 : .7) * strong;
    Sound.fx.glass(panOf(b.x), b.cracks >= 5); G.cam.shake = Math.max(G.cam.shake, 2);
    if (b.cracks >= 5) { b.open = 1; b.locked = true; b.broken = true; glassAt(b.x, 60); witness(b.x, 1, -60); hint('The glass gives way', 1.6, true); if (!def && Math.random() < .5) wound(c, 8); }
    else if (b.cracks > 2.5 && !b.warned) { b.warned = true; hint('It is cracking. Keep at it, they will hear', 1.8, true); }
  }
  if (def && def.zone) zone(def.zone, c.x + dir * 10, c.x + dir * reach, 16);
  if (hitSomething) { Sound.fx.shove(panOf(c.x)); witness(c.x, .7, c.y); if (def && c.gear) { c.gear.ammo--; if (c.gear.ammo <= 0) { hint(def.name + ' broke', 1.4, true); c.gear = null; } } }
  else Sound.fx.gust && Sound.fx.twitch(panOf(c.x));
}
// Strike: every host close to someone hits them; the one holding a melee weapon uses it
function strike(act) {
  const dir = G.lastDir || 1;
  let n = 0;
  for (const h of act) {
    if (h.type === 'bird') { if (!h.ground) birdDrop(h); continue; }
    // a rat that has nobody to bite leaves droppings in whatever food is under its nose: whoever eats it is taken
    if (h.type === 'rat' && !(h.swingCd > G.time) && !G.npcs.some(b => b.alive && !b.infected && !isCritter(b) && Math.abs(b.x - h.x) < 48 && Math.abs(b.y - h.y) < 60)) {
      const fd = (LV.devices || []).find(d => DEVICES[d.type].food && !d.eaten && !d.tainted && Math.abs(d.x - h.x) < 34);
      if (fd) { fd.tainted = true; if (typeof FOODS !== 'undefined' && FOODS[fd.type]) fd.left = FOODS[fd.type][2]; h.swingCd = G.time + 1; Sound.fx.drip(); witness(h.x, .15, h.y); hint('Droppings in the ' + DEVICES[fd.type].name.toLowerCase() + '. Whoever eats it is next.', 2, true); n++; continue; }
    }
    if (h.swingCd > G.time) continue;
    const wpn = h.gear && ITEMS[h.gear.type].cat === 'melee' ? ITEMS[h.gear.type] : null, reach = wpn ? wpn.reach : 40;
    const near = [...G.npcs].some(b => b.alive && !b.infected && Math.abs(b.x - h.x) < reach + 8 && Math.abs(b.y - h.y) < 60) || (LV.devices || []).some(d => d.type === 'reader' && !d.broken && Math.abs(d.x - h.x) < reach + 20) || (LV.props || []).some(p => Math.abs(p.x - h.x) < reach + p.w / 2 && Math.abs(p.y - h.y) < 80) || (LV.devices || []).some(d => DEVICES[d.type].fragile && Math.abs(d.x - h.x) < reach + 20);
    if (!near && n > 0) continue;   // only the front host swings at air
    if (!near && h !== frontHost(act)) continue;
    const tgt = [...G.npcs].filter(b => b.alive && Math.abs(b.x - h.x) < reach + 8).sort((a, b) => Math.abs(a.x - h.x) - Math.abs(b.x - h.x))[0];
    const pane = LV.barriers.find(b => b.kind === 'glass' && !b.broken && b.open < .5 && Math.abs(b.x - h.x) < reach + 14);
    if (tgt) h.face = sgn(tgt.x - h.x) || dir; else if (pane && h.type !== 'rat') h.face = sgn(pane.x - h.x) || dir; else if ((o2 => o2 && (h.face = sgn(o2.x - h.x) || dir))((LV.devices || []).find(d => d.type === 'reader' && !d.broken && Math.abs(d.x - h.x) < reach + 20))) {} else h.face = dir;
    swing(h, wpn); h.swingCd = G.time + (wpn && wpn.slow ? .7 : .38); n++;
  }
}
// an electromagnetic pulse: everything electric nearby stops
function empAt(x, r) {
  G.fx.push({ kind: 'ring', x, y: -100, r, t: 0, dur: .7, c: [120, 180, 255] }); Sound.fx.zap(panOf(x));
  for (const d of LV.drones) if (Math.abs(d.x - x) < r) d.off = 12;
  for (const d of LV.devices || []) if (Math.abs(d.x - x) < r && DEVICES[d.type].powered) d.off = 12;
  for (const m of LV.magnets) if (Math.abs(m.x - x) < r) m.offT = 8;
  for (const f of LV.fans) if (Math.abs((f.x0 + f.x1) / 2 - x) < r) f.offT = 8;
  for (const b of LV.barriers) if (Math.abs(b.x - x) < r && b.kind === 'shutter' && !b.forceOpen) b.lockT = 6;
  for (const n of G.npcs) if (Math.abs(n.x - x) < r && (n.type === 'guard' || n.armor)) { n.suitOff = true; n.armor = false; status(n, 'stun', 1); }
}
// staff walk to a noise or a coffee machine, look at it, then go back
function lureStep(n, dt) {
  if (!n.lure) return null;
  n.lure.t -= dt; if (n.lure.t <= 0 || ['flee', 'cower', 'out', 'alert', 'retreat'].includes(n.state)) { n.lure = null; return null; }
  const d = n.lure.x - n.x; n.face = sgn(d);
  return Math.abs(d) > 30 ? sgn(d) * 80 : 0;
}

// ---------- catalogue count (for the notes and the Create screen) ----------
function catalogueCount() { return Object.keys(ITEMS).length + Object.keys(PROP_TYPES).length + Object.keys(DEVICES).length + BUILTIN_DEVICES.length; }
const BUILTIN_DEVICES = ['button', 'pressure plate', 'drain valve', 'weigh gate', 'grinder', 'launch pad', 'fan', 'electromagnet', 'magnet door', 'hydraulic press', 'conveyor', 'decon sprayer', 'fire vent', 'searchlight drone', 'gas tank', 'slime tank', 'acid tank', 'bounce gel tank', 'gravity serum tank', 'specimen tank', 'service elevator', 'shutter', 'heavy door', 'glass partition'];
