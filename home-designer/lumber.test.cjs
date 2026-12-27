const L = require('./lumber.js'), assert = require('assert'), near = (a, b, t = .01, m = '') => assert(Math.abs(a - b) <= t, `${m} ${a} is not ${b}`);
const count = (m, s, l) => m.filter(x => x.s === s && Math.abs(x.l - l) < .01).length, W = o => ({ id: 'w', k: 'wall', x: 0, y: 0, z: 0, r: 0, ...L.KINDS.wall.make, op: [], ...o });
{ // 16 ft wall, 8 ft high, 16 in. spacing: 13 studs at 7' 7 1/2", three 16 ft plates
  const { m, q } = L.parts(W({ s: '2x4', l: 16, h: 8 })); assert.equal(count(m, '2x4', 7.625), 13); assert.equal(count(m, '2x4', 16), 3); assert.equal(m.length, 16); near(q.osb, 128 / 32 * 1.1); near(q.drywall, 4.4);
}
{ // a door cuts the bottom plate and brings 2 kings, 2 jacks and a doubled header
  const w = W({ s: '2x4', l: 16, h: 8, op: [{ id: 'd', t: 'door', x: 0, w: 3, h: 82 / 12, sill: 0 }] }), { m, q } = L.parts(w); assert.equal(count(m, '2x4', 6.5), 2, 'plate halves'); assert.equal(count(m, '2x4', 82 / 12 - .125), 2, 'jacks'); assert.equal(count(m, '2x10', 3.25), 2, 'header'); assert.equal(q.extdoor, 1); near(q.osb, (128 - 20.5) / 32 * 1.1);
  for (const x of m) { const lo = x.c[0] - x.d[0] / 2, hi = x.c[0] + x.d[0] / 2, y0 = x.c[1] - x.d[1] / 2, y1 = x.c[1] + x.d[1] / 2; assert(!(lo < 1.49 && hi > -1.49 && y0 < 6.79 && y1 > .01), 'board across the doorway'); assert(y0 > -.001 && y1 < 8.001 && lo > -8.001 && hi < 8.001, 'board outside the wall'); }
}
{ // floor 16×12: 13 joists, 2 rims, 6 sheets
  const p = { id: 'f', k: 'floor', x: 0, y: 0, z: 0, r: 0, ...L.KINDS.floor.make, l: 16, w: 12, block: false }, { m, q } = L.parts(p); assert.equal(count(m, '2x10', 11.75), 13); assert.equal(count(m, '2x10', 16), 2); near(q.subfloor, 6.48);
}
{ // gable 24 wide at 6/12, no overhang: rafter is 11' 11 1/4" of run times 1.118
  const p = { id: 'g', k: 'gable', x: 0, y: 0, z: 0, r: 0, ...L.KINDS.gable.make, l: 32, w: 24, oh: 0, cj: false, ends: false }, { m, q } = L.parts(p); assert.equal(m.filter(x => x.rx).length, 50); near(m.find(x => x.rx).l, (12 - 1 / 16) * Math.sqrt(1.25), .001); near(q.r_shingle, 24 * 32 * Math.sqrt(1.25) / 100 * 1.1);
}
{ const p = { id: 's', k: 'slab', x: 0, z: 0, r: 0, ...L.KINDS.slab.make, l: 24, w: 20, t: 4, edge: 4 }; near(L.parts(p).q.concrete, 24 * 20 / 3 / 27 * 1.05); }
{ // hip roof: every rafter reaches the same plane
  const p = { id: 'h', k: 'hip', x: 0, y: 0, z: 0, r: 0, ...L.KINDS.hip.make, l: 32, w: 24, cj: false }; for (const x of L.parts(p).m.filter(x => x.rx && Math.abs(x.rx - Math.atan(.5)) < 1e-6)) { const inset = Math.min(16 - Math.abs(x.c[0]), 12 - Math.abs(x.c[2])); near(x.c[1], inset * .5 + 7.25 / 24 / Math.cos(x.rx) - .02, .02, 'hip'); }
}
{ // packing: nothing lost, nothing over-filled
  const cuts = []; for (let i = 0; i < 400; i++) cuts.push(1 + (i * 37 % 150) / 10); for (const w of ['auto', ...L.STOCK]) { const b = L.pack(cuts, w); assert.equal(b.reduce((s, x) => s + x.cuts.length, 0), 400); for (const x of b) assert(x.cuts.reduce((s, c) => s + c, 0) <= x.len + 1e-6); }
  assert.equal(L.pack([7.625, 7.625, 7.625], 8).length, 3); assert.equal(L.pack([4, 4], 8).length, 2, 'the saw cut counts'); assert.deepEqual(L.pack([3.9, 3.9], 'auto').map(x => x.len), [8]);
}
for (const k of ['shed', 'garage', 'house']) { const b = L.starter(k), r = L.bill(b); assert.equal(L.floating(b).length, 0, k + ' floats: ' + L.floating(b).map(p => p.k)); assert(r.lines.every(l => isFinite(l.total) && l.qty > 0)); k === 'garage' ? assert.match(r.warn.join('|'), /^The 16' 0" opening needs a beam sized[^|]*$/) : assert.deepEqual(r.warn, [], k); if (k === 'garage') assert(!r.lines.some(l => /2×8/.test(l.label))); if (k === 'house') { assert.deepEqual(r.warn, []); assert(r.cuts['2x10'].every(l => l <= 16.01)); b.pieces = b.pieces.filter(p => p.k !== 'beam'); assert.equal(L.bill(b).warn.length, 1, 'missing beam is reported'); continue; } near(r.lines.reduce((s, l) => s + l.M, 0), r.M); near(r.M + r.L + r.tax + r.spare, r.total); b.labour = true; const c = L.bill(b); console.log(k, Math.round(r.total), 'with labour', Math.round(c.total), r.boards + ' boards', r.warn); assert.deepEqual(JSON.parse(JSON.stringify(L.cleanBuild(JSON.parse(JSON.stringify(b))))), JSON.parse(JSON.stringify(b)), 'save and load ' + k); }
{ // taller walls carry the roof; stock choice changes what is bought; own price is used
  const b = L.starter('shed'), ws = b.pieces.filter(p => p.k === 'wall'), roof = b.pieces.at(-1), y = roof.y, was = L.topOf(ws[0]); ws.forEach(w => w.h = 10); L.lift(b, ws, was); near(roof.y, y + 2); b.stock['2x4'] = 12; assert(L.bill(b).lines.filter(l => l.k === '2x4').every(l => /12 ft/.test(l.label))); b.prices['2x4'] = [1, 0]; near(L.bill(b).lines.find(l => l.k === '2x4').mat, 12);
}
for (const bad of [null, 5, {}, { pieces: [{ k: 'wall', l: 'x', op: [{ t: 'door', w: 1e9 }], s: 'zzz' }, { k: '__proto__' }, null], prices: { __proto__: 1, '2x4': ['a'] } }]) assert(isFinite(L.bill(L.cleanBuild(bad)).total));
for (const k in L.KINDS) { const p = { id: 'a', x: 0, y: 0, z: 0, r: 0, k, ...JSON.parse(JSON.stringify(L.KINDS[k].make)) }; for (const [l, w, h] of [[.5, .5, .5], [60, 60, 20], [3, 40, 8]]) { for (const [f, v] of [['l', l], ['w', w], ['h', h]]) if (f in p) p[f] = v; for (const x of L.parts(p).m) assert([...x.c, ...x.d, x.l].every(isFinite) && x.d.every(v => v > 0), k + JSON.stringify(x)); assert(L.box(p).every(isFinite)); } }
{ // basement and in-ground house
  const b = L.starter('basement'), r = L.bill(b), c = L.bill(L.starter('house')); assert.equal(L.floating(b).length, 0, L.floating(b).map(p => p.k).join()); assert.deepEqual(r.warn, []); assert(!b.pieces.some(p => p.k === 'crawl' || p.k === 'pier')); near(L.topOf(b.pieces[0]), -7); for (const k of ['membrane', 'fdrain', 'fill', 'well']) assert(r.q[k] > 0, k); const v = 36 * 28 * (7 + 1 / 3) / 27; assert(r.q.dig > v && r.q.dig < v * 1.15, 'dig ' + r.q.dig); assert(r.total > c.total);
  const w = b.pieces[1]; near(L.parts({ ...w, op: [], l: 27, h: 8, t: 12 }).q.concrete, 8 * 1.05); const f = b.pieces.find(p => p.k === 'floor'); near(L.topOf(w), f.y);
  const e = L.starter('inground'), q = L.bill(e); assert.equal(L.floating(e).length, 0); assert.equal(q.warn.length, 1); assert(/engineer/.test(q.warn[0])); for (const k of ['soil', 'berm', 'rmem', 'shoring']) assert(q.q[k] > 0, k); near(q.q.soil, 44 * 28 * 1.5 / 27 * 1.15); assert(!q.q.areaway && !q.q.well); e.pieces = e.pieces.filter(p => !(p.k === 'cwall' && !p.proof)); assert.equal(L.bill(e).warn.length, 2);
  for (const x of [b, e]) near(L.bill(L.cleanBuild(JSON.parse(JSON.stringify(x)))).total, L.bill(x).total, .5); console.log('basement', Math.round(r.total), 'without', Math.round(c.total), 'inground', Math.round(q.total));
}
console.log('ground-up building passed');
