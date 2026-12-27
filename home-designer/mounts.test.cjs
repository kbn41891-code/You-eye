// node mounts.test.cjs: TVs on walls, arms and ceilings
const assert = require('assert'); Object.assign(globalThis, require('./plan.js'), require('./estimate.js'), require('./lumber.js'), require('./rooms.js'), require('./mounts.js'), require('./blocks.js'));
const near = (a, b, m) => assert(Math.abs(a - b) < .02, `${m}: ${a} not ${b}`), mk = (kind, at = {}) => { const b = EMPTY(); addBlock(b, BLOCKS.shed); settle(b); const tv = { id: 'tv1', k: 'fit', f: 'tv', l: 10, x: at.x ?? 0, z: at.z ?? -2, y: topOf(b.pieces.find(p => p.k === 'floor' || p.k === 'slab')), r: 0 }; b.pieces.push(tv); return [b, tv, hangTv(b, tv, kind)]; };
for (const kind of ['tvflat', 'tvtilt', 'tvarm']) {
  const [b, tv, ok] = mk(kind); assert(ok, kind); const m = mountOf(b, tv), w = b.pieces.find(q => q.id === tv.wl); assert(m && w && !w.pony); const [u, v] = alongOf(w, tv.x, tv.z), [, mv] = alongOf(w, m.x, m.z); assert(v < 0, 'inside the building'); assert(Math.abs(mv) < Math.abs(v), 'the mount is behind the screen');
  near(Math.abs(v), box(w)[1] / 2 + .05 + gapFor(tv) + fitSize(tv)[1] / 2, kind + ' off the wall'); assert(Math.abs(u) + fitSize(tv)[0] / 2 < w.l / 2); const facing = tv.r * Math.PI / 180; const [, out] = alongOf(w, tv.x + Math.sin(facing), tv.z + Math.cos(facing)); assert(out < v, 'faces the room');
  settle(b); const was = JSON.stringify(b); settle(b); settle(b); assert(JSON.stringify(b) === was, 'settling again moves nothing'); const c = cleanBuild(JSON.parse(was)); settle(c); assert.equal(c.pieces.filter(isMount).length, 1); near(c.pieces.find(p => p.id === 'tv1').x, tv.x, 'saved and loaded');
  assert(bill(b).lines.some(l => l.k === 'f_' + kind && l.qty === 1), 'the mount is on the list'); near(baseY(tv), underY(b), 'its floor');
}
function underY(b) { return topOf(b.pieces.find(p => p.k === 'floor' || p.k === 'slab')); }
{ // openings are skipped, other walls too
  const [b, tv] = mk('tvflat'); const w = b.pieces.find(q => q.id === tv.wl); w.l = 20; w.op = [{ id: 'o1', t: 'window', x: 0, w: 3, h: 3, sill: 3 }]; for (const u of [-9, -4, -1, 0, 1, 4, 9]) { const a = w.r * Math.PI / 180; tv.x = w.x + u * Math.cos(a) - Math.sin(a) * .8; tv.z = w.z - u * Math.sin(a) - Math.cos(a) * .8; if (seatTv(b, tv, true) && tv.wl === w.id) assert(Math.abs(alongOf(w, tv.x, tv.z)[0]) >= 1.5 + 2.4, 'clear of the window at ' + u); }
  const q = EMPTY(), t = { id: 't', k: 'fit', f: 'tv', l: 10, x: 0, z: 0, y: 0, r: 0 }; q.pieces.push(t); assert.equal(hangTv(q, t, 'tvflat'), false); assert(!t.mt && q.pieces.length === 1, 'nothing left behind when there is no wall');
}
{ // arm swings, flat goes to another wall, ceiling reaches the ceiling
  let [b, tv] = mk('tvarm'); const r0 = tv.r; turnTv(b, tv); assert.equal((tv.r - r0 + 360) % 360, 45); settle(b); assert.equal((tv.r - r0 + 360) % 360, 45); turnTv(b, tv); assert.equal((tv.r - r0 + 360) % 360, 315); turnTv(b, tv); assert.equal(tv.r, r0);
  [b, tv] = mk('tvflat'); const w0 = tv.wl; assert.equal(turnTv(b, tv), 'wall'); assert.notEqual(tv.wl, w0); settle(b);
  [b, tv] = mk('tvceil', { z: 0 }); const m = mountOf(b, tv), top = topOf(b.pieces.find(p => p.k === 'wall' && !p.pony)); near(topOf(m), top, 'pole to the ceiling'); near(topOf(tv), top - 1, 'hangs a foot down'); tv.y -= 1; settle(b); near(topOf(mountOf(b, tv)), top, 'the pole gets longer');
  tv.x += 2; settle(b); near(mountOf(b, tv).x, tv.x, 'follows');
}
{ // copies, taking away
  const [b, tv] = mk('tvflat'), g = b.pieces[0].g; tv.g = g; settle(b); mountOf(b, tv).pr = { name: 'Mount A', price: 50 }; const id = copyBlock(b, g); settle(b); const two = b.pieces.filter(isMount); assert.equal(two.length, 2); assert(two.every(m => m.pr?.name === 'Mount A' && tvOf(b, m)), 'a copied building keeps its own mount'); assert.notEqual(two[0].on, two[1].on);
  dropMount(b, mountOf(b, tv)); settle(b); assert(!tv.mt); near(tv.y, underY(b), 'back on the floor'); assert.equal(b.pieces.filter(isMount).length, 1); b.pieces = b.pieces.filter(p => !isTv(p)); settle(b); assert.equal(b.pieces.filter(isMount).length, 0);
  assert(isTv({ k: 'fit', f: 'thing', lk: 'Samsung 65 inch OLED TV' })); assert(!isTv({ k: 'fit', f: 'thing', lk: 'TV stand' })); turnBy(b, [id], 45); settle(b);
}
{ const [b, tv] = mk('tvflat'); tv.g = b.pieces[0].g; settle(b); turnBy(b, [tv.g], 45); settle(b); const w = b.pieces.find(q => q.id === tv.wl); near(Math.abs(alongOf(w, tv.x, tv.z)[1]), box(w)[1] / 2 + .05 + gapFor(tv) + fitSize(tv)[1] / 2, 'on a building at 45'); }
console.log('mounts ok');
