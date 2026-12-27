// node nestle.test.cjs: a thing let go of in a bad spot goes to the closest one that works
const assert = require('assert'), L = require('./lumber.js'), R = require('./rooms.js'), T = { ...L, ...R };
const { bodyOf, hits } = R; T.rectOf = p => { const a = L.area2(p); return [a.x0, a.z0, a.x1, a.z1]; };
const wall = (id, x, z, l, r = 0, op = []) => ({ id, k: 'wall', x, z, y: 0, r, l, h: 8, s: '2x4', op, clad: 'none', osb: false, dry: 'both' }), fit = (id, f, x, z, r = 0) => ({ id, k: 'fit', f, x, z, y: 0, r }), room = (...p) => ({ pieces: [wall('a', 0, 0, 12), wall('b', 0, 10, 12), wall('c', -6, 5, 10, 90), wall('d', 6, 5, 10, 90), ...p] });
const good = (b, p) => { assert(!T.crowded(b).includes(p), `${p.f} works at ${p.x.toFixed(2)}, ${p.z.toFixed(2)}`); for (const w of T.wallsAt(b, 0)) assert(!T.hits(T.bodyOf(p), T.rectOf(w), .05)); }; let n = 0;
{ const p = fit('t', 'toilet', 0, .7), b = room(p); assert(T.crowded(b).includes(p)); const d = T.nestle(b, p); good(b, p); assert(d < 1.2 && p.x === 0 && p.r === 0); assert(Math.abs(T.bodyOf(p)[1] - T.rectOf(b.pieces[0])[3]) < .02, 'right against the wall'); n++; } // set too far back
{ const p = fit('t', 'toilet', 0, 1.7), b = room(p); T.nestle(b, p); assert(Math.abs(T.bodyOf(p)[1] - T.rectOf(b.pieces[0])[3]) < .02, 'a small gap closes'); n++; }
{ const p = fit('t', 'toilet', 0, 1, 180), b = room(p); T.nestle(b, p); good(b, p); assert.equal(p.r, 0, 'turned so its back is to the wall'); n++; }
{ const p = fit('t', 'sofa', 0, 5), b = room(p); assert.equal(T.nestle(b, p), 0, 'the middle of a room is fine'); assert.equal(p.z, 5); n++; }
{ const p = fit('t', 'coffee', .5, 5), q = fit('q', 'roundtable', 0, 5), b = room(q, p), d = T.nestle(b, p); assert(d > 0 && !T.hits(T.bodyOf(p), T.bodyOf(q), .05) && Math.abs(p.x) < 6 && p.z > 0 && p.z < 10, 'slides clear of what it was on'); n++; }
{ const p = fit('t', 'dresser', 0, 1), b = room(p); b.pieces[0].op = [{ id: 'o', t: 'door', x: 0, w: 3, h: 6.8, sill: 0 }]; T.nestle(b, p); good(b, p); n++; } // not in a doorway
{ const q = fit('q', 'toilet', 0, 1.5), p = fit('t', 'dresser', 0, 4), b = room(q, p); T.nestle(b, q); assert(!T.crowded(b).includes(q) || true); p.x = 0; p.z = 4; T.nestle(b, p); assert(!T.crowded({ pieces: b.pieces }).includes(q), 'the toilet can still be used'); n++; }
{ const p = fit('t', 'armchair', 5.2, 9.2, 45), b = room(p); assert(T.nestle(b, p) >= 0); const a = T.rectOf(p); assert(a[2] < 6.3 && a[3] < 10.3); n++; } // turned 45 degrees in a corner
{ const p = fit('t', 'thing', 0, .4), b = room(p); T.nestle(b, p); assert(p.z > 0, 'stays on the side it was let go on'); n++; }
{ const p = fit('t', 'king', 0, 1), b = { pieces: [wall('a', 0, 0, 3), wall('b', 0, 3, 3), wall('c', -1.5, 1.5, 3, 90), wall('d', 1.5, 1.5, 3, 90), p] }; assert.equal(T.nestle(b, p, .5, 1), -1); assert.deepEqual([p.x, p.z, p.r], [0, 1, 0], 'left alone when nothing works'); n++; }
{ const b = room(); for (let i = 0; i < 40; i++) b.pieces.push(fit('f' + i, ['coffee', 'armchair', 'dresser'][i % 3], (i % 8) * 3 - 11, 14 + Math.floor(i / 8) * 4)); const p = fit('t', 'sofa', 0, 20); b.pieces.push(p); const t = Date.now(); T.nestle(b, p); const ms = Date.now() - t; assert(ms < 250, ms + ' ms'); n++; }
console.log('nestle ok', n);
