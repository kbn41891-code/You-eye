if (process.env.DBGK) { const __kw = kill; kill = function (h, why, ...a) { if (h && h.infected) console.log('   KILL', why, Math.round(h.x), Math.round(h.y), h.held ? 'held' : '', new Error().stack.split('\n').slice(2, 5).map(x => x.trim()).join(' < ')); return __kw(h, why, ...a); }; }
let I = {}; Input.setSim(() => { const r = I; I = Object.assign({}, I, { jump: false, interact: false, hold: false, use: false, strike: false }); return r; });
let T = 0, LIMIT = 0;
class Stuck extends Error {}
function tick(n = 1) { for (let i = 0; i < n; i++) { G.input = Input.read(); step(1 / 60); T += 1 / 60; if (T > LIMIT) throw new Stuck('time limit'); } }
const act = () => controllable();
const center = () => { const a = act().map(h => h.x).sort((p, q) => p - q); return a.length ? a[a.length >> 1] : NaN; };
const minX = () => { const xs = act().map(h => h.x).sort((a, b) => a - b); return xs.length ? xs[Math.floor((xs.length - 1) * .25)] : -1e9; }, maxX = () => Math.max(...act().map(h => h.x));
let restarts0 = 0;
const restarted = () => (G.stats.restarts || 0) !== restarts0;
class Restart extends Error {}
function until(cond, inputFn, maxSec, label) {
  let t = 0;
  while (!cond()) {
    if (restarted()) throw new Restart(label);
    I = Object.assign({ x: 0, sprint: false }, inputFn && act().length ? inputFn() : {}); tick(); t += 1 / 60;
    if (t > maxSec) { if (process.env.DBGS) { for (const h of act()) console.log('   H', Math.round(h.x), h.push && h.push.p.type, h.push && (G.time - h.push.t).toFixed(2), h.push && h.push.d, h.push && Math.round(h.push.p.vx), (h.pushT || 0).toFixed(2), h.ground, Math.round(h.vy), JSON.stringify(I)); const c = center(); console.log('  STUCK', label, 'hosts', act().map(h => Math.round(h.x) + '/' + Math.round(h.y) + (h.ground ? 'g' : 'a') + ' vx' + Math.round(h.vx)).join(' '), '\n   props', (LV.props || []).filter(p => Math.abs(p.x - c) < 250).map(p => p.type + '@' + Math.round(p.x) + '/' + Math.round(p.y) + ' w' + Math.round(p.w || 0) + ' h' + Math.round(p.h || 0)).join(' '), '\n   bars', LV.barriers.filter(b => Math.abs(b.x - c) < 250).map(b => b.kind + '@' + Math.round(b.x) + ' o' + (b.open || 0).toFixed(2)).join(' '), '\n   steps', LV.steps.filter(b => Math.abs(b.x0 - c) < 300).map(b => Math.round(b.x0) + '-' + Math.round(b.x1) + ' h' + b.h).join(' '), '\n   conv', LV.conveyors.filter(b => b.x0 < c + 300 && b.x1 > c - 300).map(b => Math.round(b.x0) + '-' + Math.round(b.x1)).join(' ')); } throw new Stuck(label); }
  }
  I = { x: 0 };
}
function press(k) { I = { x: 0, [k]: true }; tick(1); I = { x: 0 }; tick(2); }
function walkTo(x, sprint = false, maxSec = 30) { until(() => act().length && Math.abs(center() - x) < 16, () => ({ x: sgn(x - center()), sprint }), maxSec, 'walk ' + Math.round(x)); tick(10); }
function walkNear(x) { const nearest = () => act().reduce((a, b) => Math.abs(b.x - x) < Math.abs(a.x - x) ? b : a); until(() => act().length && Math.abs(nearest().x - x) < 22, () => ({ x: sgn(x - nearest().x) }), 25, 'near ' + Math.round(x)); tick(15); }
function waitFor(cond, s, label) { until(cond, null, s, label); }
const phase = (d) => ((G.mtime + d.offset) % d.period + d.period) % d.period;
function infectBetween(x0, x1) {
  for (let k = 0; k < 25; k++) {
    if (!act().length) return;
    const c = center();
    const t = G.npcs.filter(n => infectable(n) && n.x > x0 && n.x < x1 && !walled(c, n.x) && Math.abs(n.y - act()[0].y) < 60 && n.type !== 'specimen').sort((a, b) => Math.abs(a.x - c) - Math.abs(b.x - c))[0];
    if (!t) return;
    try {
      until(() => !t.alive || t.infected || act().some(h => Math.abs(h.x - t.x) < 48), () => ({ x: sgn(t.x - center()), jump: G.time % .5 < 1 / 60 && LV.steps.some(s => Math.abs(s.x0 - center()) < 60) }), 14, 'reach');
    } catch (e) { if (e instanceof Stuck && T < LIMIT) { t.botSkip = true; continue; } throw e; }
    // they have to be exposed first: catch them from behind, or knock them down
    for (let s = 0; s < 6 && t.alive && !t.infected && !act().some(h => exposure(t, h)); s++) { press('strike'); tick(22); }
    if (!t.infected && t.alive) press('interact');
    tick(75);
  }
}
const nearestDev = (type, x, r = 900, ok = () => true) => LV.devices.filter(d => d.type === type && Math.abs(d.x - x) < r && ok(d)).sort((a, b) => Math.abs(a.x - x) - Math.abs(b.x - x))[0];
function useAt(x, ok, s = 6) { walkNear(x); until(ok, () => ({ x: 0, interact: G.time % .5 < 1 / 60 }), s, 'use @' + Math.round(x)); }
function fightGuards() { const g = G.npcs.find(n => n.type === 'guard' && n.state === 'hunter' && act().some(h => Math.abs(h.x - n.x) < 70)); if (g) { for (let k = 0; k < 6 && g.alive && g.state === 'hunter'; k++) { press('strike'); tick(20); } } }
function leaveAnnex() { const inA = act().map(h => annexOf(h.x)).find(Boolean); if (inA) { walkTo(inA.x0 + 75); until(() => !act().some(h => annexOf(h.x)), () => ({ x: 0, interact: G.time % .5 < 1 / 60 }), 5, 'leave side room'); } }
function botTakeCritter(type, nearX) {
  leaveAnnex();
  const own = G.hosts.find(h => h.type === type && h.alive && !h.dying && Math.abs(h.x - nearX) < 900); if (own) return own;
  let c = G.npcs.filter(n => n.type === type && n.alive && !n.infected && !walled(center(), n.x)).sort((a, b) => Math.abs(a.x - nearX) - Math.abs(b.x - nearX))[0];
  if (!c) { const cage = nearestDev(type + 'cage', nearX, 1500, d => !d.used); if (!cage) return null; useAt(cage.x, () => cage.used || act().some(h => annexOf(h.x))); leaveAnnex(); if (!cage.used) useAt(cage.x, () => cage.used); tick(60); c = G.npcs.filter(n => n.type === type && n.alive && !n.infected && !walled(center(), n.x)).sort((a, b) => Math.abs(a.x - nearX) - Math.abs(b.x - nearX))[0]; }
  if (process.env.DBG3) console.log('  critter', type, c && Math.round(c.x), c && Math.round(c.y), 'cage', JSON.stringify(nearestDev(type + 'cage', nearX, 1500)), 'hosts', act().map(h => Math.round(h.x)).join(','));
  if (!c) return null;
  until(() => !c.alive || c.infected || act().some(h => !isCritter(h) && Math.abs(h.x - c.x) < 40), () => ({ x: sgn(c.x - center()) }), 15, 'reach ' + type);
  for (let k = 0; k < 4 && !c.infected; k++) { const h = act().filter(q => !isCritter(q)).sort((a, b) => Math.abs(a.x - c.x) - Math.abs(b.x - c.x))[0]; if (h) { const d = c.x - h.x; if (Math.abs(d) > 30) { until(() => Math.abs(c.x - h.x) < 30 || !c.alive, () => ({ x: sgn(c.x - h.x) * .6 }), 3, 'close in'); } } press('interact'); if (process.env.DBG3) console.log('   press ->', G.notice, '| nd', JSON.stringify((nearDevice(act()) || {}).label), 'npcs near', G.npcs.filter(n => Math.abs(n.x - c.x) < 80).map(n => n.type + ':' + n.state + ':' + exposure(n, act()[0])).join(' '), 'pick', LV.pickups.filter(p => !p.taken && Math.abs(p.x - c.x) < 80).length); tick(30); }
  tick(40);
  if (process.env.DBG3) console.log('  after', c.infected, c.alive, Math.round(c.x), 'hosts', act().map(h => Math.round(h.x) + (isCritter(h) ? 'C' : '')).join(','), 'focus', G.focus && G.focus.label);
  return c.infected ? c : null;
}
// obstacles in order, each with a test for "behind us" and a way through
function obstacles() {
  const o = [];
  for (const g of LV.grinders) { const glass = LV.barriers.find(b => b.kind === 'glass' && b.x > g.x && b.x < g.x + 400); if (glass) o.push({ key: g.x, x: g.x - 100, kind: 'grinder', g, glass, done: () => glass.locked && minX() > glass.x + 10 }); }
  for (const p of LV.plates) if (p.y) { const b = barrier(p.target), pad = LV.pads.find(q => q.high && q.x < p.x && q.x > p.x - 400); const lad = (LV.ladders || []).filter(l => !l.up && Math.abs(l.top - p.y) < 8 && l.x < p.x && l.x > p.x - 900).sort((a, c) => c.x - a.x)[0];
    if (lad) o.push({ key: lad.x - 60, x: lad.x - 60, kind: 'ladder', p, b, lad, far: (LV.ladders || []).find(l => l !== lad && Math.abs(l.top - p.y) < 8 && l.x > p.x && l.x < p.x + 900), done: () => minX() > b.x + 20 });
    else if (pad) o.push({ key: pad.x, x: pad.x - 80, kind: 'high', p, b, pad, done: () => minX() > b.x + 20 }); else o.push({ key: p.x - 300, x: p.x - 300, kind: 'loft', p, b, done: () => minX() > b.x + 20 }); }
  for (const P of LV.pools) if (P.live) o.push({ key: P.x0 - 150, x: P.x0 - 150, kind: 'live', P, done: () => minX() > P.x1 + 10 });
  for (const b of LV.barriers) if (b.duct && b.kind === 'shutter') o.push({ key: b.x - 400, x: b.x - 400, kind: 'duct', b, done: () => minX() > b.x + 20 });
  for (const d of LV.devices) if (d.type === 'scanArch') o.push({ key: d.x - 300, x: d.x - 300, kind: 'checkpoint', d, done: () => minX() > d.x + 200 });
  for (const d of LV.devices) if (d.type === 'reader' && !LV.barriers.some(b => b.id === d.door && b.duct)) { const b = barrier(d.door); if (b) o.push({ key: d.x - 250, x: d.x - 250, kind: 'reader', d, b, done: () => minX() > b.x + 20 }); }
  for (const s of LV.barriers) if (s.kind === 'seal' && s.open > .5) o.push({ key: s.x, x: s.x - 40, kind: 'seal', s, done: () => minX() > s.x + 80 });
  for (const b of LV.barriers) if (b.needAll) { const ps = LV.plates.filter(p => p.target === b.id); o.push({ key: ps[0].x, x: ps[0].x - 40, kind: 'twoKeys', ps, b, done: () => minX() > b.x + 20 }); }
  for (const t of LV.tanks) if (t.need) { const gs = G.npcs.filter(n => n.need && Math.abs(n.x - t.x) < 400), gx = Math.max(t.x + 200, ...gs.map(n => n.x)); o.push({ key: t.x, x: t.x - 60, kind: 'gas', t, gx, done: () => minX() > gx + 40 }); }
  for (const p of LV.plates) if (!p.y && !(barrier(p.target) || {}).needAll) { const b = barrier(p.target); o.push({ key: p.x, x: p.x - 40, kind: 'plate', p, b, done: () => b ? minX() > b.x + 20 : p.on || minX() > p.x + 600 }); }
  for (const v of LV.valves) { const P = LV.pools[v.pool]; o.push({ key: v.x, x: v.x - 40, kind: 'valve', v, P, done: () => minX() > P.x1 + 10 }); }
  for (const v of LV.vents) o.push({ key: v.x, x: v.x - 120, kind: 'vent', v, done: () => minX() > v.x + 45 });
  for (const f of LV.fans) o.push({ key: f.x0, x: f.x0 - 50, kind: 'fan', f, done: () => minX() > f.x1 + 10 });
  for (const m of LV.magnets) { const d = LV.barriers.find(b => b.magnet === m.id); o.push({ key: m.x - m.range, x: m.x - m.range - 60, kind: 'magnet', m, d, done: () => minX() > d.x + 20 }); }
  for (const p of LV.presses) o.push({ key: p.x, x: p.x - 110, kind: 'press', p, done: () => minX() > p.x + 45 });
  if (LV.steps.length) { const groups = []; for (const s of LV.steps) { if (s.high) continue; const g = groups.find(q => s.x0 - q.x1 < 400); if (g) g.x1 = Math.max(g.x1, s.x1); else groups.push({ x0: s.x0, x1: s.x1 }); } for (const g of groups) o.push({ key: g.x0, x: g.x0 - 60, kind: 'steps', s: g, done: () => minX() > g.x1 + 10 }); }
  for (const s of LV.scales) { const b = barrier(s.target); o.push({ key: s.x, x: s.x - 80, kind: 'scale', s, b, done: () => minX() > b.x + 20 }); }
  for (const s of LV.sprayers) o.push({ key: s.x, x: s.x - 90, kind: 'spray', s, done: () => minX() > s.x + s.range + 20 });
  for (const d of LV.drones) { const b = barrier(d.gate); o.push({ key: d.x0, x: d.x0, kind: 'drone', d, b, done: () => minX() > b.x + 20 }); }
  for (const b of LV.barriers) if (b.kind === 'heavy') o.push({ key: b.x - 400, x: b.x - 400, kind: 'heavy', b, done: () => b.locked && minX() > b.x + 20 });
  return o.sort((a, b) => a.key - b.key);
}
const plateFor = id => LV.plates.find(p => p.target === id);
const H = {
  grinder(o) {
    const across = () => act().filter(h => h.x > o.glass.x);
    const btn = LV.buttons.find(b => b.barrier === o.glass.id);
    if (act().length < 2 && !o.glass.broken) { walkTo(o.glass.x - 30); for (let k = 0; k < 14 && !o.glass.broken; k++) { press('strike'); tick(24); } until(() => minX() > o.glass.x + 20, () => ({ x: 1 }), 8, 'through broken glass'); }
    if (o.glass.broken) { until(() => minX() > o.glass.x + 20, () => ({ x: 1 }), 8, 'through broken glass'); }
    for (let i = 0; i < 3 && !across().length; i++) { walkTo(o.g.x - 70); press('interact'); tick(240); }
    if (!across().length) throw new Stuck('no host across glass');
    // infect the far room with the hosts that are over there
    for (let k = 0; k < 8; k++) {
      const a = across(); if (!a.length) throw new Stuck('lost far side');
      const c = a.reduce((s, h) => s + h.x, 0) / a.length;
      const t = G.npcs.filter(n => infectable(n) && n.x > o.glass.x && n.x < btn.x + 250).sort((p, q) => Math.abs(p.x - c) - Math.abs(q.x - c))[0];
      if (!t) break;
      until(() => !t.alive || t.infected || across().some(h => Math.abs(h.x - t.x) < 48), () => { const a = across(); const c = a.reduce((s, h) => s + h.x, 0) / a.length; return { x: sgn(t.x - c) }; }, 12, 'far npc');
      if (t.alive && !t.infected) press('interact'); tick(75);
    }
    if (process.env.DBG) { const a = across(); console.log('  BTN', btn.x, a.map(h => Math.round(h.x)).join(','), 'groundAt', groundAt(btn.x), LV.steps.filter(q => q.x1 > btn.x - 300 && q.x0 < btn.x + 300)); }
    until(() => o.glass.locked, () => { const a = across(); if (!a.length) return {}; const n = a.reduce((p, q) => Math.abs(q.x - btn.x) < Math.abs(p.x - btn.x) ? q : p); if (process.env.DBG3 && G.time % .5 < 1 / 60) console.log('   btn', G.notice, btn.x, Math.round(n.x), act().map(h => Math.round(h.x)).join(','), G.focus && G.focus.label); return Math.abs(n.x - btn.x) < 30 ? { x: 0, interact: G.time % .5 < 1 / 60 } : { x: sgn(btn.x - n.x) }; }, 20, 'button');
    tick(90); walkTo(o.glass.x + 80);
  },
  plate(o) {
    if (!o.p.on) { walkNear(o.p.x); press('hold'); tick(10); if (!o.p.on) throw new Stuck('plate not held'); }
    if (o.b) { waitFor(() => o.b.open > .95, 4, 'shutter'); walkTo(o.b.x + 110); }
    else walkTo(o.p.x + 100);
  },
  high(o) {
    for (let k = 0; k < 5 && !act().some(h => h.y < o.p.y + 6); k++) { walkTo(o.pad.x - 90); until(() => act().some(h => h.y < o.p.y + 6 && h.ground), () => ({ x: 1 }), 4, 'launch'); }
    if (!o.p.on) {
      const up = () => act().filter(h => h.y < o.p.y + 6);
      until(() => up().some(h => Math.abs(h.x - o.p.x) < 22), () => { const u = up(); if (!u.length) return {}; const n = u.reduce((a, b) => Math.abs(b.x - o.p.x) < Math.abs(a.x - o.p.x) ? b : a); return { x: sgn(o.p.x - n.x) }; }, 10, 'up to plate');
      press('hold'); tick(10); if (!o.p.on) throw new Stuck('high plate not held');
    }
    waitFor(() => o.b.open > .95, 4, 'high shutter'); walkTo(o.b.x + 110);
  },
  // up the ladder, the hive follows; stand someone on the plate up there; walk to the far ladder (it drops) and climb down
  ladder(o) {
    const top = o.lad.top, onTop = () => act().filter(h => h.y < top + 6);
    walkTo(o.lad.x);
    const near = () => act().reduce((a, b) => Math.abs(b.x - o.lad.x) < Math.abs(a.x - o.lad.x) ? b : a); G.leader = near();
    until(() => act().length && onTop().length >= Math.ceil(act().length * .75) && !act().some(h => h.climbL), () => { const L = G.leader; if (process.env.DBGL && G.time % 1 < 1 / 60) console.log('   c', Math.round(o.lad.x), act().map(h => Math.round(h.x) + ',' + Math.round(h.y) + (h.climbL ? 'C' : '') + (h === G.leader ? 'L' : '') + (h.ground ? 'g' : 'a') + ' tl' + (h.toLadder ? 1 : 0)).join(' '), G.npcs.filter(n => n.type === 'guard' && Math.abs(n.x - o.lad.x) < 800).map(n => Math.round(n.x) + n.state).join(' '));
      return L && !L.climbL && L.y > top + 6 && Math.abs(L.x - o.lad.x) > 8 ? { x: sgn(o.lad.x - L.x) * .5, y: 1 } : { y: 1 }; }, 40, 'climb');
    G.leader = onTop()[0] || G.leader;
    if (!o.p.on) {
      until(() => onTop().some(h => Math.abs(h.x - o.p.x) < 22), () => { const u = onTop(); if (!u.length) return {}; const n = u.reduce((a, b) => Math.abs(b.x - o.p.x) < Math.abs(a.x - o.p.x) ? b : a); return { x: sgn(o.p.x - n.x) }; }, 10, 'deck plate');
      const hn = onTop().reduce((a, b) => Math.abs(b.x - o.p.x) < Math.abs(a.x - o.p.x) ? b : a); G.leader = hn;
      press('hold'); tick(10); if (process.env.DBGL) console.log('  deck', Math.round(o.p.x), Math.round(hn.x), Math.round(hn.y), o.p.y, hn.job && hn.job.kind, o.p.on);
      if (!o.p.on) throw new Stuck('deck plate not held');
      G.leader = act().find(h => h !== hn) || G.leader;
    }
    const dump = (t) => process.env.DBGL && console.log('   ' + t, G.hosts.filter(h=>h.alive).map(h => (h.held?'H':'')+(h.task?'T'+h.task.x:'')+(h.job?'J':'')).join('|'), act().map(h => Math.round(h.x) + ',' + Math.round(h.y) + (h.climbL ? 'C' : '') + (h === G.leader ? 'L' : '') + (h.job ? 'J' : '')).join(' '), 'far', o.far && Math.round(o.far.x), o.far && o.far.up, 'bar', Math.round(o.b.x), o.b.open.toFixed(2), G.npcs.filter(n => n.type === 'guard' && Math.abs(n.x - o.lad.x) < 1200).map(n => Math.round(n.x) + n.state).join(' '));
    dump('plate');
    waitFor(() => o.b.open > .95, 4, 'deck shutter'); dump('open');
    if (o.far) {
      until(() => !o.far.up && act().some(h => Math.abs(h.x - o.far.x) < 30), () => ({ x: sgn(o.far.x - center()) }), 15, 'far ladder'); dump('far');
      until(() => act().length && act().every(h => h.y > -8 && !h.climbL), () => ({ y: -1 }), 20, 'climb down'); dump('down');
    }
    walkTo(o.b.x + 110);
  },
  twoKeys(o) {
    // short of hosts: shove the crate onto the first key
    const p0 = o.ps[0], box = (LV.props || []).filter(q => !q.gone && q.mass >= .9 && q.x < p0.x && q.x > p0.x - 260).sort((a, b) => b.x - a.x)[0];
    if (act().length < 3 && box && propWeightNear(p0.x, 40) < .9) {
      walkTo(box.x - box.w / 2 - 20);
      try { until(() => propWeightNear(p0.x, 40) >= .9 || box.x > p0.x + 30, () => ({ x: Math.abs(box.x - p0.x) < 8 ? 0 : 1 }), 12, 'push onto key'); } catch (e) { if (!(e instanceof Stuck)) throw e; }
      if (box.x > p0.x + 8) until(() => box.x < p0.x + 6, () => ({ x: center() < box.x ? 1 : -1 }), 8, 'pull back');
    }
    for (const p of o.ps) if (!p.on) { walkNear(p.x); press('hold'); tick(10); if (!p.on) throw new Stuck('key not held'); }
    waitFor(() => o.b.open > .95, 4, 'two-key shutter'); walkTo(o.b.x + 110);
  },
  gas(o) {
    if (!o.t.burst) { walkNear(o.t.x - 12); until(() => o.t.burst, () => { if (process.env.DBG3 && G.time % .4 < 1 / 60) console.log('   gas', G.notice, Math.round(o.t.x), act().map(h => Math.round(h.x)).join(','), JSON.stringify((nearDevice(act()) || {}).label)); return { x: 0, interact: G.time % .4 < 1 / 60 }; }, 8, 'smash gas'); tick(60); }
    until(() => minX() > o.gx + 50, () => ({ x: 1 }), 20, 'past sleepers');
  },
  valve(o) {
    walkNear(o.v.x); press('hold'); waitFor(() => o.P.water > o.P.depth - 20, 20, 'drain'); press('hold'); tick(20);
    walkTo(o.P.x1 + 40, false, 50);
  },
  vent(o) {
    walkTo(o.v.x - 110);
    waitFor(() => { const p = ventPhase(o.v, G.mtime); return p > o.v.on + .03 && p < o.v.on + .25; }, 6, 'vent timing');
    until(() => minX() > o.v.x + 60, () => ({ x: 1, sprint: true }), 5, 'cross vent');
  },
  fan(o) {
    walkTo(o.f.x0 - 40);
    if (o.f.period) waitFor(() => { const p = phase(o.f); return p > o.f.on && p < o.f.on + .3; }, 9, 'fan off');
    until(() => minX() > o.f.x1 + 20, () => ({ x: 1, sprint: true }), 25, 'cross fan');
  },
  magnet(o) {
    const m = o.m;
    if (center() < m.x - m.range - 40) walkTo(m.x - m.range - 130);
    waitFor(() => { const p = phase(m); return p > m.on && p < m.on + .3; }, 10, 'magnet off'); tick(20);
    until(() => center() > m.x + m.range + 30, () => ({ x: 1, sprint: true }), 6, 'under magnet');
    waitFor(() => o.d.open > .85, 10, 'magdoor');
    until(() => minX() > o.d.x + 30, () => ({ x: 1, sprint: true }), 4, 'through magdoor');
  },
  press(o) {
    const fb = LV.devices.find(d => d.presses && Math.abs(d.x - o.p.x) < 700);
    if (fb && !fb.cut) useAt(fb.x, () => fb.cut);
    if (fb && fb.cut) { until(() => minX() > o.p.x + 50, () => ({ x: 1 }), 10, 'past dead press'); return; }
    walkTo(o.p.x - 110);
    waitFor(() => phase(o.p) > 1.22 && phase(o.p) < 1.4, 6, 'press timing');
    until(() => minX() > o.p.x + 50, () => ({ x: 1, sprint: true }), 6, 'under press');
  },
  steps(o) { until(() => minX() > o.s.x1 + 20, () => ({ x: 1, jump: G.time % .35 < 1 / 60 }), 30, 'steps'); },
  scale(o) {
    walkTo(o.s.x);
    const fixed = () => G.hosts.filter(h => h.held && h.alive && Math.abs(h.x - o.s.x) < 52).reduce((w, h) => w + weightOf(h), 0) + propWeightNear(o.s.x, 60);
    for (let k = 0; k < 8 && fixed() < o.s.need && act().length > 1; k++) { press('hold'); tick(20); }
    if (!o.s.on) throw new Stuck('scale ' + o.s.weight + '/' + o.s.need);
    waitFor(() => o.b.open > .95, 4, 'scale door'); walkTo(o.b.x + 110);
  },
  spray(o) {
    if (o.s.off) { walkTo(o.s.x + o.s.range + 60); return; }
    walkTo(o.s.x - 90);
    waitFor(() => { const p = phase(o.s); return p > o.s.on && p < o.s.on + .2; }, 8, 'decon off');
    until(() => minX() > o.s.x + o.s.range + 20, () => ({ x: 1, sprint: true }), 5, 'through decon');
  },
  drone(o) {
    const fb = nearestDev('fusebox', o.d.x0, 500, d => !d.cut); if (fb && fb.x < o.d.x0 + 100) useAt(fb.x, () => fb.cut);
    until(() => minX() > o.b.x + 20, () => ({ x: o.b.lockT > 0 && center() > o.b.x - 120 ? 0 : 1 }), 40, 'drone gate');
  },
  loft(o) {
    if (process.env.DBG3) console.log('  loft', o.p.x, o.b.x, 'birds', G.npcs.filter(n => n.type === 'bird').map(n => Math.round(n.x) + '/' + Math.round(n.y) + (n.alive ? '' : 'X') + (n.infected ? 'I' : '')).join(' '));
    const bird = botTakeCritter('bird', o.p.x);
    if (!bird) throw new Stuck('no bird');
    if (process.env.DBG3) { let k = 0; const f = () => { if (k++ % 30 === 0) console.log('   bird', Math.round(bird.x), Math.round(bird.y), bird.ground, Math.round(bird.vy), isControl(bird), bird.held, bird.fly, bird.mag, bird.twitch, bird.stagger); }; G._dbgf = f; }
    until(() => (G._dbgf && G._dbgf(), true) && bird.alive && Math.abs(bird.x - o.p.x) < 20 && bird.y <= o.p.y + 2 && bird.ground, () => { const over = Math.abs(bird.x - o.p.x) < 30; return { x: Math.abs(bird.x - o.p.x) > 10 ? sgn(o.p.x - bird.x) : 0, jump: (over ? bird.y > o.p.y - 4 && bird.vy > 0 : bird.y > o.p.y - 50) && G.time % .25 < 1 / 60, jumpHeld: !over }; }, 20, 'fly up');
    G.leader = bird; press('hold'); tick(10); if (process.env.DBG3) console.log('   hold', bird.held, bird.task === o.p, bird.task && bird.task.kind, JSON.stringify(o.p), G.notice); if (!o.p.on) throw new Stuck('loft plate');
    waitFor(() => o.b.open > .95, 4, 'loft shutter'); until(() => minX() > o.b.x + 20, () => ({ x: 1 }), 20, 'through loft');
  },
  live(o) {
    const fb = nearestDev('fusebox', o.P.x0, 600, d => !d.cut); if (fb) useAt(fb.x, () => fb.cut);
    until(() => minX() > o.P.x1 + 10, () => ({ x: 1 }), 50, 'wade');
  },
  duct(o) {
    const btn = LV.buttons.find(b => b.barrier === o.b.id);
    const rat = botTakeCritter('rat', o.b.x - 300); if (!rat) throw new Stuck('no rat');
    if (process.env.DBG3) console.log('   rat', Math.round(rat.x), Math.round(rat.y), rat.alive, rat.infected, rat.held, rat.twitch, rat.stagger, rat.mag, rat.fly, rat.dying, 'btn', btn.x, JSON.stringify(LV.barriers.filter(b => Math.abs(b.x - btn.x) < 300)), rat.H, 'ctl', rat.H, fitsDuct(rat), barrier(o.b.id).lockT, barrier(o.b.id).duct, groundAt(btn.x - 100), isControl(rat), G.hosts.includes(rat), G.npcs.includes(rat), rat.type, rat.state);
    G.dbgRat = !!process.env.DBG3; until(() => !rat.alive || rat.x > btn.x - 10, () => { if (process.env.DBG3 && G.time % 1 < 1 / 60) console.log('    rf', Math.round(rat.x), Math.round(rat.vx), living().includes(rat), G.mode, G.over, G.time.toFixed(2)); return { x: 1 }; }, 15, 'rat through'); G.dbgRat = false;
    until(() => !rat.alive || Math.abs(rat.x - btn.x) < 25, () => ({ x: sgn(btn.x - rat.x) * .6 }), 5, 'rat to button');
    for (let k = 0; k < 4 && o.b.open < .5; k++) { press('interact'); tick(20); if (process.env.DBG3) console.log('   duct press', G.notice, 'rat', Math.round(rat.x), rat.alive, rat.infected, isControl(rat), 'btn', btn.x, 'locked', o.b.locked, 'open', o.b.open); }
    waitFor(() => o.b.open > .95, 5, 'duct shutter'); until(() => minX() > o.b.x + 20, () => ({ x: 1 }), 20, 'through duct door');
  },
  checkpoint(o) {
    const cart = nearestDev('foodcart', o.d.x, 700), fb = nearestDev('fusebox', o.d.x + 500, 400);
    if (cart && !cart.tainted && !cart.done && !cart.go) { walkTo(cart.x - 34); press('interact'); }
    if (cart && cart.tainted) waitFor(() => cart.done && G.hosts.some(h => h.x > o.d.x + 200), 70, 'lunch');
    if (fb && !fb.cut && act().some(h => h.x > o.d.x + 200)) until(() => fb.cut, () => ({ x: 0, interact: G.time % .5 < 1 / 60 }), 5, 'fuse from inside');
    tick(30);
    until(() => minX() > o.d.x + 200, () => { fightGuards(); return { x: 1 }; }, 30, 'through checkpoint');
  },
  reader(o) {
    const acc = o.d.access;
    if (!o.b.locked && !act().some(h => h.access === acc) && !(G.cards[acc] > 0)) {
      const t = G.npcs.find(n => n.access === acc && n.alive && !n.infected);
      if (t) { infectBetween(t.x - 5, t.x + 5); }
    }
    if (!o.b.locked) { try { useAt(o.d.x, () => o.b.locked, 6); } catch (e) { if (!(e instanceof Stuck)) throw e; walkNear(o.d.x - 20); for (let k = 0; k < 10 && !o.b.locked; k++) { press('strike'); tick(26); } } }
    waitFor(() => o.b.open > .95, 4, 'reader door'); until(() => minX() > o.b.x + 20, () => ({ x: 1 }), 20, 'through reader door');
  },
  seal(o) { until(() => minX() > o.s.x + 80, () => ({ x: 1 }), 30, 'down the stairs'); },
  heavy(o) {
    const post = LV.posts[0], e = LV.elevators[0];
    walkTo(o.b.x - 380); tick(60 * 4);
    infectBetween(o.b.x - 900, o.b.x - 150);
    until(() => !G.npcs.some(n => n.type === 'guard' && n.state === 'guard'), () => ({ x: sgn((post ? post.x : o.b.x) - 200 - center()) }), 15, 'guards');
    walkTo(o.b.x - 60);
    until(() => o.b.locked, () => ({ x: 0, interact: G.time % 1 < 1 / 60 }), 8, 'lift ' + act().length + '/' + o.b.need);
    walkTo(o.b.x + 80);
  }
};
const results = []; let pass = 0;
for (let seed = FIRST; seed < FIRST + COUNT; seed++) {
  const L = buildOutbreak(seed); newWorld(L); G.mode = 'play'; T = 0; LIMIT = 60 * 22; restarts0 = 0; TUNE.ironman = 0;
  let status = 'ok', note = '', fails = {};
  try {
    until(() => G.intro.t > 3.4 && G.npcs.some(n => n.state === 'inspect' && Math.abs(n.x - LV.dish) < 120), null, 15, 'researcher');
    // the way in: wait for a look away, crawl to the first thing on the bench, use it (or wait for an accident)
    const safe = (x) => { const Q = G.intro, r = introWatcher(); if (r && Q.away <= .8 && Math.abs(r.x - x) < 300) return false; const fl = Q.py > -10; return !G.npcs.some(n => n !== r && !n.infected && n.alive && n.state !== 'out' && !isCritter(n) && Math.abs(n.x - x) < (fl ? 150 : 300) && sees(n, x, n.y) >= .9); };
    for (let tries = 0; tries < 6 && !G.intro.done; tries++) { if (G.intro.dead) { I = { x: 0 }; tick(200); }
    for (let t = 0; t < 150 * 60 && !G.intro.done && !G.intro.dead; t++) {
      const Q = G.intro; let inp = { x: 0 }; Q.goal = null;
      if (Q.act && Q.act[1] && !/Climb/.test(Q.act[0])) inp.interact = G.time % .3 < 1 / 60;
      else if (Q.fly) { const r = introWatcher(); if (r) { const J = pose(r, G.time), tx = r.x - r.face * 14, ty = J.head[1]; const far = Math.abs(tx - Q.fly.x) > 6; inp.x = far ? Math.sign(tx - Q.fly.x) : 0; inp.y = sgn(Q.fly.y - (far && Math.abs(r.x - Q.fly.x) < 50 ? ty - 60 : ty)) * (Math.abs(Q.fly.y - ty) > 6 || far ? 1 : 0); } }
      else if (Q.items && !Q.hidden && !Q.leap) {
        let tx = null, floor = false;
        const it = Q.items.find(q => !q.used && !q.gone && !q.trap && (!q.fly || q.y > -60) && (q.fly || q.cage || Math.abs(q.x - LV.dish) < 70));
        if (it) tx = it.x;
        const ex = G.npcs.find(n => infectable(n) && !isCritter(n) && exposure(n, { x: Q.px, face: 1 }));
        if (tx == null && ex) { tx = ex.x - ex.face * 14; floor = true; }
        const fd = (LV.devices || []).find(d => DEVICES[d.type].food && !d.eaten && !d.tainted && d.x < 1000);
        if (tx == null && fd && Q.t > 25) tx = fd.x;
        if (tx != null && safe(Q.px + Math.sign(tx - Q.px) * 10)) {
          if (floor && Q.py < -10 && !benchAt(Q.px)) inp.x = Math.sign(tx - Q.px);
          else if (floor && Q.py < -10) inp.y = -1;
          else if (!floor && Q.py > -10 && benchAt(tx) && benchAt(Q.px) && Math.abs(tx - Q.px) < 60) inp.y = 1;
          else inp.x = Math.abs(tx - Q.px) > 4 ? Math.sign(tx - Q.px) : 0;
        }
      }
      I = inp; tick();
    }
    }
    if (!G.intro.done) throw new Stuck('way in');
    restarts0 = G.stats.restarts || 0; waitFor(() => act().length >= 1, 4, 'first host');
    for (let loop = 0; loop < 300 && !G.ending && (G.depth || 1) < GOAL; loop++) {
      try {
        restarts0 = G.stats.restarts || 0; if (process.env.DBG2) console.log('  t', Math.round(T), 'depth', G.depth, 'pivot', Math.round(G.pivot), 'hosts', act().map(h => Math.round(h.x)).join(','));
        if (!act().length) { tick(30); continue; }
        const inA = act().map(h => annexOf(h.x)).find(Boolean);
        if (inA) { walkTo(inA.x0 + 75); until(() => !act().some(h => annexOf(h.x)), () => ({ x: 0, interact: G.time % .5 < 1 / 60 }), 5, 'leave side room'); continue; }
        const next = obstacles().find(o => !o.done());
        infectBetween(minX() - 400, next ? next.x + 20 : LV.end);
        if (!next) { until(() => G.ending || (G.depth || 1) >= GOAL || obstacles().some(o => !o.done()), () => ({ x: 1 }), 30, 'onward'); continue; }
        H[next.kind](next);
        if (!next.done()) until(next.done, () => ({ x: 1 }), 8, next.kind + ' finish');
      } catch (e) {
        if (e instanceof Restart) continue;
        if (e instanceof Stuck && T < LIMIT) { const k = e.message; fails[k] = (fails[k] || 0) + 1; if (fails[k] > 3) throw e; I = { x: 0 }; tick(60); continue; }
        throw e;
      }
    }
    if (!G.ending && (G.depth || 1) < GOAL) throw new Stuck('never reached level -' + GOAL);
    pass++;
  } catch (e) {
    status = 'FAIL'; if (process.env.DBG) console.log('  hosts', G.hosts.map(h => h.type + '@' + Math.round(h.x) + ',' + Math.round(h.y) + (h.held ? 'H' : '') + (isControl(h) ? '' : '!')).join(' '), '\n  npcs', G.npcs.map(n => n.type + '@' + Math.round(n.x) + ':' + n.state + (n.armor ? 'A' : '')).join(' '), '\n  plates', JSON.stringify(LV.plates.map(p => [p.x, p.target, p.on])), 'vents', LV.vents.map(v => Math.round(v.x)).join(','), 'heldTask', G.hosts.filter(h => h.held).map(h => h.task ? h.task.kind + '@' + h.task.x : 'none').join(','), '\n  next', (obstacles().find(o => !o.done()) || {}).kind, (obstacles().find(o => !o.done()) || {}).x, 'barriers', LV.barriers.map(b => b.id + '@' + b.x + ':' + b.open.toFixed(2)).join(' '));
    status = 'FAIL'; note = e.message + (e instanceof Stuck ? '' : ' ' + (e.stack || '').split('\n').slice(1, 4).join(' '));
  }
  const fr = obstacles().find(o => !o.done()); note += ' depth=' + (G.depth || 1) + (status === 'FAIL' && fr ? ' at=' + fr.kind : '');
  const room = LV.rooms.filter(r => r.x0 < Math.max(0, ...G.hosts.map(h => h.x))).pop();
  const deaths = Object.entries(G.stats.deaths).map(([k, v]) => k + ':' + v).join(' ');
  console.log(`seed ${seed} ${status} ${Math.round(T)}s restarts=${G.stats.restarts || 0} hosts=${living().length} infected=${G.stats.infected} room=${room && room.type} [${LV.rooms.filter(r => r.x0 < Math.max(0, ...G.hosts.map(h => h.x)) + 3000).map(r => r.type).join(',')}] {${LV.expList.map(e => e.id).join(',')}} ${deaths} ${note}`);
}
console.log(`PASSED ${pass}/${COUNT}`);
