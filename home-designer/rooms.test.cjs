// node rooms.test.cjs
const assert = require('assert'); const L = require('./lumber.js'), R = require('./rooms.js'), copy = o => JSON.parse(JSON.stringify(o));
const shell = (l, w, s = '2x4') => { const b = L.EMPTY(), base = L.newPiece(b, 'slab', { x: 0, z: 0 }, { l, w }); b.pieces.push(base); b.pieces.push(...L.wallsAround(b, base, { s })); return b; }, y = b => L.topOf(b.pieces[0]);
const good = (b, m, t) => { assert.deepEqual(R.crowded(b).map(p => p.f), [], t); const I = R.inner(b, m); for (const p of R.fitsIn(b, m)) { const a = L.area2(p); assert(a.x0 > I[0] - .05 && a.x1 < I[2] + .05 && a.z0 > I[1] - .05 && a.z1 < I[3] + .05, t + ' ' + p.f + ' inside'); } };
{ // the 12 x 24 one bedroom, one bath house
  const b = shell(24, 12), bath = R.addRoom(b, { use: 'bath', x: .75, z: -2, l: 5.5, w: 8, door: 'front' }), bed = R.addRoom(b, { use: 'bed', x: -7, z: 0, l: 10, w: 12, door: 'right' }), k = R.addRoom(b, { use: 'kitchen', x: 7.75, z: -1.5, l: 8.5, w: 9 });
  for (const r of [bath, bed, k]) { assert(r.ok); good(b, r.room, r.room.use); } assert.equal(R.fitsIn(b, bath.room).map(p => p.f).sort().join(), 'toilet,tub,vanity'); assert.equal(R.doorsOf(b, bath.room).length, 1); assert(R.doorsOf(b, bed.room).length >= 1);
  // pulling the bathroom wall moves the wall, the door, the bedroom beside it, and keeps everything usable
  const was = [bath.room.l, bed.room.l], d = R.moveSide(b, bath.room, 0, 1); assert(Math.abs(d + 1) < 1e-6); assert.equal(+(bath.room.l - was[0]).toFixed(3), 1); assert.equal(+(was[1] - bed.room.l).toFixed(3), 1); good(b, bath.room, 'stretched bath'); good(b, bed.room, 'smaller bedroom'); assert.equal(R.moveSide(b, bath.room, 1, 1), 0, 'outside wall stays'); assert.deepEqual(L.cleanBuild(copy(b)).pieces.filter(p => p.k === 'room').map(p => p.use), ['bath', 'bed', 'kitchen']); assert.equal(L.floating(b).length, 0);
}
{ // a bathroom asked for far too small is made big enough
  const b = shell(24, 12), r = R.addRoom(b, { use: 'bath', x: 0, z: -4, l: 4, w: 4 }); assert(r.ok); good(b, r.room, 'grown'); assert(r.room.l * r.room.w > 25);
}
{ // fixtures piled up by hand in a tiny walled space: noticed, then fixed
  const b = shell(24, 12), i = { s: '2x4', osb: false, clad: 'none', ins: false, dry: 'both', y: y(b), h: 8 }; b.pieces.push(L.newPiece(b, 'wall', {}, { ...i, x: -7, z: 0, l: 11.4, r: 90 }), L.newPiece(b, 'wall', {}, { ...i, x: -9.4, z: 0, l: 4.6, r: 0 })); b.pieces.at(-1).op.push({ id: 'd', t: 'door', x: 0, w: 2.67, h: 6.8, sill: 0 });
  for (const [f, x, z] of [['tub', -9.5, -4.4], ['toilet', -9, -3], ['vanity', -9.6, -2]]) b.pieces.push({ id: f, k: 'fit', f, x, z, r: 0, y: y(b), l: 10 }); assert(R.crowded(b).length >= 2); const m = R.fixLayout(b, b.pieces.at(-1)); assert(m, 'fixed'); good(b, m, 'fixed'); assert.equal(m.use, 'bath');
}
{ // many sizes: whatever claims to fit, does; ordinary sizes always fit
  let n = 0, worst = [0]; const t0 = Date.now(); for (const use of ['bath', 'half', 'bed', 'kitchen', 'living', 'laundry']) for (const l of [6, 9, 12]) for (const w of [6, 9, 12]) for (const x of [-9, 0, 9]) { const b = shell(32, 24, '2x6'), t1 = Date.now(), r = R.addRoom(b, { use, x, z: -7, l, w }), took = Date.now() - t1; if (took > worst[0]) worst = [took, use, l, w, x]; n++; if (r.ok) good(b, r.room, [use, l, w, x].join()); else assert(l * w < 82, use + l + 'x' + w + ' should fit'); } console.log(n, 'rooms laid out in', Date.now() - t0, 'ms, slowest', worst.join(' '));
}
{ // gun and panic rooms come with the right door, facing out, on every side, and survive saving
  for (const use of ['gun', 'panic']) for (const door of ['front', 'back', 'left', 'right']) { const b = shell(40, 30, '2x6'), r = R.addRoom(b, { use, x: 0, z: 0, l: 12, w: 11, door }); assert(r.ok, use + door); good(b, r.room, use + door); const { q, o } = R.doorsOf(b, r.room)[0]; assert.equal(o.st, use === 'gun' ? 'dcase' : 'dsteel'); const a = q.r * Math.PI / 180, f = o.fl ? -1 : 1, nx = Math.sin(a) * f, nz = Math.cos(a) * f; assert((q.x - r.room.x) * nx + (q.z - r.room.z) * nz > 1, 'faces out ' + use + door);
    const inn = b.pieces.filter(p => p.k === 'wall' && R.isInner(p)); assert.equal(inn.every(p => p.arm), use === 'panic'); const L2 = L.bill(b).lines; assert(L2.some(l => l.k === o.st) && !L2.some(l => l.k === 'door')); assert.equal(L2.some(l => l.k === 'arm'), use === 'panic'); const c = L.cleanBuild(JSON.parse(JSON.stringify(b))); assert.deepEqual(R.doorsOf(c, c.pieces.find(p => p.k === 'room'))[0].o, o); if (use === 'panic') assert(r.made.some(p => p.f === 'cams' && p.y > y(b) + 2)); }
}
{ // turning a room's contents: everything still fits, walls and doors stay
  const b = L.starter('house'); let n = 0; for (const use of ['bath', 'bed', 'kitchen', 'laundry']) { const c = JSON.parse(JSON.stringify(b)), r = R.addRoom(c, { use, x: 0, z: 0, y: L.topOf(c.pieces.find(p => p.k === 'floor')), l: 13, w: 13 }), m = r.room, was = JSON.stringify(c.pieces.filter(p => p.k === 'wall')), at = R.fitsIn(c, m).map(p => p.r); if (R.turnLayout(c, m)) { n++; assert.equal(JSON.stringify(c.pieces.filter(p => p.k === 'wall')), was); assert.notDeepEqual(R.fitsIn(c, m).map(p => p.r), at); assert.equal(R.crowded(c).filter(p => R.fitsIn(c, m).includes(p)).length, 0, use); } } assert(n >= 3, 'only ' + n + ' turned'); }
console.log('rooms passed');
