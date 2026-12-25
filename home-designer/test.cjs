const P = require('./plan.js'), assert = require('assert');
let n = 0;
function check(d, tag) {
  const an = P.analyse(d);
  // rooms tile without overlap
  for (const a of d.rooms) for (const b of d.rooms) if (a !== b && a.f === b.f) assert(!(a.x < b.x + b.w && b.x < a.x + a.w && a.z < b.z + b.d && b.z < a.z + a.d), `${tag}: ${a.name} overlaps ${b.name}`);
  assert(an.front, tag + ': no front door');
  // every room reachable on its floor
  an.floors.forEach(({ g, runs }, f) => {
    const ids = d.rooms.map((r, i) => r.f === f ? i + 1 : 0).filter(Boolean), seen = new Set([ids[0]]); let grew = true;
    while (grew) { grew = false; for (const r of runs) if (r.a && r.b && r.holes.length && seen.has(r.a) !== seen.has(r.b)) { seen.add(r.a); seen.add(r.b); grew = true; } }
    assert.strictEqual(seen.size, ids.length, `${tag}: floor ${f} has unreachable rooms`);
    for (const r of runs) for (const h of r.holes) assert(h.c - h.w / 2 >= r.s && h.c + h.w / 2 <= r.e, tag + ': opening leaves its wall');
    // roofs cover all exposed area exactly
    const rs = P.roofRects(d, an, f), up = an.floors[f + 1]?.g;
    for (let z = an.b.z0; z < an.b.z1; z++) for (let x = an.b.x0; x < an.b.x1; x++) {
      const i = (z + 160) * 320 + x + 160, want = !!g[i] && !(up && up[i]), got = rs.some(r => x >= r.x0 && x < r.x1 && z >= r.z0 && z < r.z1);
      assert.strictEqual(got, want, `${tag}: roof hole at ${x},${z}`);
    }
  });
  for (const i of d.items) assert(d.rooms.some(r => P.inRoom(i, r)), tag + ': stray ' + i.k);
  n++;
}
for (const k in P.STYLES) check(P.fromStyle(k), k);
for (const shape of P.PICK.shape) for (const p in P.PLANS) { const d = P.fromStyle('modern'); d.rooms = P.layout(P.PLANS[p], shape); d.items = P.furnishAll(d); check(d, shape + '/' + p); }
for (let b = 1; b <= 8; b++) for (let a = 1; a <= 6; a++) for (let f = 1; f <= 4; f++) for (const shape of P.PICK.shape) { const d = P.fromStyle('barn'); d.rooms = P.layout(P.program(b, a, f, ['garage', 'office']), shape); d.items = P.furnishAll(d); check(d, `${b}b${a}a${f}f ${shape}`); }
// hostile or broken input becomes a valid design
for (const bad of [null, {}, { rooms: 'x', items: [null, { k: 'nope' }], wallCol: '<img>', pitch: 'NaN' }, { rooms: [{ w: 1e9, x: -1e9, type: '<b>' }], extras: [{ parts: [{ s: 'evil', w: 'q' }] }] }]) { const d = P.cleanDesign(bad); assert(d.rooms.length); assert(/^#/.test(d.wallCol)); assert(isFinite(d.pitch)); P.analyse(d); n++; }
const w = P.readWords('A two story red brick tudor with 4 bedrooms, 3 baths, blue door, pool and a garage in the snow, no fence');
assert.strictEqual(w.out.style, 'tudor'); assert.strictEqual(w.out.wallMat, 'brick'); assert.strictEqual(w.out.door, '#4f7ea8'); assert.strictEqual(w.out.place, 'snow'); assert.strictEqual(w.out.pool, true); assert.strictEqual(w.out.fence, false);
assert.strictEqual(w.out.roomList.filter(r => r[1] === 'bedroom').length, 4);
console.log(n + ' designs passed');
// ---------- estimate ----------
const E = require('./estimate.js'), near = (a, b, t = .01) => assert(Math.abs(a - b) <= t, `${a} is not ${b}`);
{ // one 40×30 room worked by hand
  const d = P.cleanDesign({ ...P.STYLES.barn, roof: 'gable', roofMat: 'shingle', pitch: .5, overhang: 1, height: 9, base: 2, rooms: [{ id: 'a', name: 'Hall', type: 'living', f: 0, x: -20, z: -15, w: 40, d: 30 }] }), t = E.takeoff(d);
  near(t.m.footprint, 1200); near(t.m.ext, 140); near(t.m.inner, 0); near(t.m.roof, (1200 + 140) * Math.sqrt(1.25), .5);
  const holes = t.an.floors[0].runs.flatMap(r => r.holes).reduce((s, h) => s + h.w * (h.y1 - h.y0), 0); near(t.m.siding, 140 * 9 - holes + 30 * 7.5, .01); near(t.m.drywall, 140 * 9 - holes + 1200, .01);
  near(t.q.concrete, (140 * (16 / 12) * (8 / 12) + 140 * (8 / 12) * 3.5) / 27 * 1.05, .01); near(t.q.subfloor, 1200 / 32 * 1.1, .01);
}
for (const k in P.STYLES) {
  const d = P.fromStyle(k), e = E.estimate(d); for (const l of e.lines) assert(isFinite(l.total) && l.qty > 0, k + ' ' + l.k);
  near(e.lines.reduce((s, l) => s + l.total, 0), e.M + e.L, .5); near(e.direct + e.soft + e.profit + e.contingency, e.total, .01);
  console.log(k.padEnd(14), Math.round(e.m.cond) + ' sq ft', '$' + Math.round(e.total).toLocaleString(), '$' + Math.round(e.total / e.m.cond) + '/sq ft', E.timeline(e).weeks + ' wk');
  assert(E.csv(d, e).includes('Total'));
}
{ const d = P.fromStyle('cabin'), a = E.estimate(d); d.est.diy.frame = true; const b = E.estimate(d); assert(b.phase.frame.L === 0 && b.total < a.total); d.est.prices.studs = [100, 0]; const c = E.estimate(d).lines.find(l => l.k === 'studs'); near(c.total, c.qty * 100); }
near(E.calc(`12' 6 1/2" + 3' 4"`).v, 15.875); assert.strictEqual(E.ftIn(15.875), `15' 10 1/2"`); near(E.calc(`12' x 10' 6"`).v, 126); assert.strictEqual(E.calc(`12' x 10' 6"`).dim, 2); near(E.calc('3/4" * 4').v, .25); near(E.calc(`(10' + 2') ÷ 4`).v, 3); near(E.calc(`√(3'×3' + 4'×4')`).v, 5); near(E.calc('1 m').v, 3.2808, .001); near(E.calc(`10' 6 - 6"`).v, 10); near(E.calc('100 / 8').v, 12.5); assert.strictEqual(E.ftIn(11.9999), `12' 0"`);
for (const bad of ['', '5 +', `5' + 3`, '4/0', '(2', 'abc']) assert.throws(() => E.calc(bad), undefined, bad);
const run = k => { const [, f, fn] = E.CALCS[k]; return fn(Object.fromEntries(f.map(x => [x[0], x[2]]))); };
for (const k in E.CALCS) assert(run(k).every(r => !/NaN|Infinity/.test(r[0])), k);
assert.strictEqual(run('slab')[0][0], '6.52'); assert.strictEqual(run('stairs')[0][0], 14); assert.strictEqual(run('loan')[0][0], '$2,023'); assert.strictEqual(run('square')[0][0], `20' 0"`); assert.strictEqual(run('board')[0][0], '120');
console.log('estimate and calculators passed');
