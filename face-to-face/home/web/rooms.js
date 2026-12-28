/* Rooms: areas you can stretch, with walls that move together and fixtures laid out so a person can use them.
   Clear space follows common US practice: 15 in. from the middle of a toilet to anything beside it, 24 in. in front. */
if (typeof module !== 'undefined') Object.assign(globalThis, require('./plan.js'), require('./estimate.js'), require('./lumber.js'));
// [label, fixtures to try in order, builds its own walls, floor tint]
const ROOMS = {
  bath: ['Bathroom', [['tub', 'toilet', 'vanity'], ['shower', 'toilet', 'vanity']], true, '#a9d3e3'], half: ['Half bath', [['toilet', 'vanity']], true, '#b9dcdc'],
  bed: ['Bedroom', [['bed', 'dresser'], ['bed'], ['single', 'dresser'], ['single']], true, '#d9c8ea'], kitchen: ['Kitchen', [['fridge', 'cabinets', 'ksink', 'stove'], ['fridge', 'ksink', 'stove']], false, '#f3d9a4'],
  living: ['Living room', [['sofa', 'roundtable'], ['sofa']], false, '#cfe3bb'], laundry: ['Laundry', [['washer', 'heater'], ['washer']], true, '#d7d9dd'], gun: ['Gun room', [['gunsafe', 'gunrack', 'bench', 'ammo'], ['gunsafe', 'gunrack', 'ammo'], ['gunsafe', 'gunrack'], ['gunsafe']], true, '#cdbf9f'], panic: ['Panic room', [['single', 'toilet', 'supplies', 'cams', 'airfilter'], ['toilet', 'supplies', 'cams', 'airfilter'], ['supplies', 'cams', 'airfilter'], ['supplies', 'cams']], true, '#b8c1ca'], other: ['Room', [[]], true, '#e6dccb'],
};
Object.setPrototypeOf(ROOMS, null);
// clear space: [each side, in front]
const NEED = { toilet: [.45, 2], vanity: [0, 2.5], tub: [0, 2], shower: [0, 2], bed: [1.5, 2], single: [0, 2], dresser: [0, 2.5], fridge: [0, 3], ksink: [0, 3], stove: [0, 3], cabinets: [0, 3], washer: [0, 3], heater: [0, 2], sofa: [0, 2], roundtable: [0, 0], gunsafe: [0, 2.5], guncab: [0, 2], gunrack: [0, 2], ammo: [0, 1.5], bench: [0, 2.5], supplies: [0, 1.5], cams: [0, 1.5], airfilter: [0, 1], hidetable: [0, 1], hidebench: [0, 1.5], hidenight: [0, 1], hideshelf: [0, 1], hidemirror: [0, 1.5] };
const LOOSE = ['roundtable', 'sofa', 'hidetable'], PRIVATE = ['bath', 'half', 'bed', 'laundry', 'gun', 'panic'], hits = (a, b, e = .03) => a[0] < b[2] - e && b[0] < a[2] - e && a[1] < b[3] - e && b[1] < a[3] - e;
const isInner = q => q.k === 'wall' ? !q.osb && q.clad === 'none' : q.k === 'cwall' && !q.proof, alongX = q => Math.abs(Math.cos(q.r * Math.PI / 180)) > .7;
const wallsAt = (b, y) => b.pieces.filter(q => (q.k === 'wall' || q.k === 'cwall') && q.r % 90 === 0 && q.y < y + 1 && topOf(q) > y + 2);
const span2 = q => { const a = area2(q), x = alongX(q); return x ? { x, c: q.z, lo: a.x0, hi: a.x1, h: (a.z1 - a.z0) / 2 } : { x, c: q.x, lo: a.z0, hi: a.z1, h: (a.x1 - a.x0) / 2 }; };
const rectOf = q => { const a = area2(q); return [a.x0, a.z0, a.x1, a.z1]; };
const spin = (x, z, r, x0, z0, x1, z1) => { const c = r === 0 ? 1 : r === 180 ? -1 : 0, s = r === 90 ? 1 : r === 270 ? -1 : 0, p = [x + x0 * c + z0 * s, z - x0 * s + z0 * c], q = [x + x1 * c + z1 * s, z - x1 * s + z1 * c]; return [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[0], q[0]), Math.max(p[1], q[1])]; };
const sizeOf = i => i.f === 'cabinets' ? [i.l || 4, FIT[i.f][2]] : fitSize(i).slice(0, 2);
/* The space a fixture needs. More than one entry means any one of them will do */
function needs(i) { const [w, d] = sizeOf(i), [s, f] = NEED[i.f], R = (a, c) => spin(i.x, i.z, i.r, a, -d / 2, c, d / 2 + f); return i.f === 'tub' ? [R(-w / 2, -w / 2 + 2.2), R(w / 2 - 2.2, w / 2)] : i.f === 'bed' ? [R(-w / 2 - s, w / 2 + s), R(-w / 2, w / 2 + 2), R(-w / 2 - 2, w / 2)] : [R(-w / 2 - s, w / 2 + s)]; }
const bodyOf = i => { const [w, d] = sizeOf(i); return spin(i.x, i.z, i.r, -w / 2, -d / 2, w / 2, d / 2); };
/* Walls that stand at an angle, as small squares, with the floor cut off behind a corner wall. And the floor their doors need */
const angled = (b, y) => b.pieces.filter(q => q.k === 'wall' && q.r % 90 !== 0 && q.y < y + 1 && topOf(q) > y + 2);
function slants(b, y) {
  const out = []; for (const q of angled(b, y)) { const a = q.r * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), n = Math.max(1, Math.ceil(q.l / .4)); for (let i = 0; i < n; i++) { const u = (i + .5) / n * q.l - q.l / 2, x = q.x + u * c, z = q.z - u * s; out.push([x - .22, z - .22, x + .22, z + .22]); }
    if (q.cc) { const { cx, cz, sx, sz, n } = q.cc, k = Math.max(2, Math.ceil(n / .4)); for (let i = 0; i < k; i++) { const x0 = cx + sx * n * i / k, x1 = cx + sx * n * (i + 1) / k, z1 = cz + sz * n * (1 - i / k); out.push([Math.min(x0, x1), Math.min(cz, z1), Math.max(x0, x1), Math.max(cz, z1)]); } } } return out;
}
const slantDoors = (b, y) => angled(b, y).flatMap(q => q.op.filter(o => ['door', 'open', 'barn'].includes(o.t)).flatMap(o => { const a = q.r * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), h = o.w / 2 * .75, at = []; for (const d of [-1.7, -.6, .6, 1.7]) for (const u of o.w > 4 ? [-o.w / 4, 0, o.w / 4] : [0]) { const v = o.x + u, x = q.x + v * c + d * s, z = q.z - v * s + d * c; at.push([x - h, z - h, x + h, z + h]); } return at; }));
/* Floor that must stay open at each doorway */
const doorways = (b, y) => [...slantDoors(b, y), ...wallsAt(b, y).flatMap(q => q.op.filter(o => ['door', 'open', 'barn'].includes(o.t)).map(o => spin(q.x, q.z, q.r, o.x - o.w / 2, -2.5, o.x + o.w / 2, 2.5)))];
const fitsAt = (b, y) => b.pieces.filter(p => p.k === 'fit' && NEED[p.f] && p.r % 90 === 0 && Math.abs(baseY(p) - y) < .3);
/* Fixtures nobody could use as they stand */
function crowded(b) {
  return b.pieces.filter(p => p.k === 'fit' && NEED[p.f] && p.r % 90 === 0).filter(p => { const y = baseY(p), me = bodyOf(p), solid = [...wallsAt(b, y).map(rectOf), ...slants(b, y), ...fitsAt(b, y).filter(q => q !== p).map(bodyOf)]; return solid.some(r => hits(me, r, .06)) || doorways(b, y).some(r => hits(me, r, .06)) || needs(p).every(n => solid.some(r => hits(n, r, .06))); });
}
/* Where a thing let go of really goes: the closest spot to it that works. Clear of walls, doorways and other things, with room to use it.
   hug: how near a wall counts as meaning the wall, in feet. Returns how far it moved, or -1 when nothing close by works */
const FREE = new Set(['rug', 'curtains', 'light', 'outlet', 'panel', 'wire', 'pipe', 'drain', 'duct', 'camera', 'cams', 'airfilter', 'hideshelf', 'hidemirror', 'rifle', 'shotgun', 'pistol']);
const nestles = p => p?.k === 'fit' && !FREE.has(p.f) && !p.mt && !YARD.has(p.f) && !/^tv(flat|tilt|arm|ceil)$/.test(p.f);
function nestle(b, p, hug = .5, reach = 6) {
  if (!nestles(p)) return 0; const y = baseY(p), tall = q => fitSize(q)[2] || 1, top = p.y + tall(p), ax = p.r % 90 === 0, room = p.f in NEED && ax, x0 = p.x, z0 = p.z, r0 = p.r;
  const walls = wallsAt(b, y).map(rectOf), sl = slants(b, y), near = r => r[0] < x0 + 14 && r[2] > x0 - 14 && r[1] < z0 + 14 && r[3] > z0 - 14, doors = doorways(b, y).filter(near);
  const rest = b.pieces.filter(q => q !== p && nestles(q) && q.y < top - .05 && q.y + tall(q) > p.y + .05), box4 = q => q.r % 90 === 0 ? bodyOf(q) : rectOf(q), others = rest.map(box4).filter(near), solid = [...walls, ...sl].filter(near).concat(others);
  /* things that can be used now must stay that way */
  const all = [...walls, ...sl, ...others], keep = rest.filter(q => q.f in NEED && q.r % 90 === 0 && near(bodyOf(q))).map(q => { const me = bodyOf(q); return needs(q).filter(n => !all.some(r => r.some((v, i) => Math.abs(v - me[i]) > .001) && hits(n, r, .06))); }).filter(l => l.length);
  const spun = !ax && (() => { const a = p.r * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), [w, d] = sizeOf(p); return (r, x, z) => { const X = (r[0] + r[2]) / 2 - x, Z = (r[1] + r[3]) / 2 - z, hx = (r[2] - r[0]) / 2, hz = (r[3] - r[1]) / 2, C = Math.abs(c), S = Math.abs(s); return Math.abs(X * c - Z * s) < w / 2 + hx * C + hz * S - .06 && Math.abs(X * s + Z * c) < d / 2 + hx * S + hz * C - .06; }; })();
  const body = () => ax ? bodyOf(p) : rectOf(p), clear = () => { const me = body(), hit = r => hits(me, r, .04) && (!spun || spun(r, p.x, p.z)); return !solid.some(hit) && !doors.some(hit) && (!room || needs(p).some(n => !solid.some(r => hits(n, r, .06)))) && keep.every(l => l.some(n => !hits(n, me, .06))); };
  /* never through a wall to the other side of it */
  const thru = (x, z) => walls.some(r => { if (x0 > r[0] && x0 < r[2] && z0 > r[1] && z0 < r[3]) return false; let a = 0, c = 1; for (const [o, d, lo, hi] of [[x0, x - x0, r[0], r[2]], [z0, z - z0, r[1], r[3]]]) { if (Math.abs(d) < 1e-9) { if (o < lo || o > hi) return false; continue; } const t = [(lo - o) / d, (hi - o) / d].sort((m, n) => m - n); a = Math.max(a, t[0]); c = Math.min(c, t[1]); } return a < c; });
  const best = r => {
    p.r = r; p.x = x0; p.z = z0; const me = body(), grow = room ? needs(p).concat([me]) : [me], X = new Set([x0]), Z = new Set([z0]); for (const s of solid.concat(doors)) for (const g of grow) { X.add(s[0] + x0 - g[2]); X.add(s[2] + x0 - g[0]); Z.add(s[1] + z0 - g[3]); Z.add(s[3] + z0 - g[1]); }
    const xs = [...X].filter(v => Math.abs(v - x0) <= reach), zs = [...Z].filter(v => Math.abs(v - z0) <= reach); if (!ax) for (let i = 1; i < 12; i++) for (const s of [-1, 1]) { xs.push(x0 + s * i * .25); zs.push(z0 + s * i * .25); }
    const at = []; for (const x of xs) for (const z of zs) { const d = Math.hypot(x - x0, z - z0); if (d <= reach) at.push([d, x, z]); } at.sort((m, n) => m[0] - n[0]); for (const [d, x, z] of at.slice(0, 6000)) { p.x = x; p.z = z; if (clear() && !thru(x, z)) return [d, x, z, r]; } return null;
  };
  let got = best(r0); /* let go of facing the wrong way: turned so its back is to the wall, when that is what makes it work close by */
  if (room && !LOOSE.includes(p.f) && !(got && got[0] < 1.6)) for (const t of [180, 90, 270]) { const g = best((r0 + t) % 360); if (g && g[0] + 1.5 < (got ? got[0] : 99)) got = [g[0] + 1.5, ...g.slice(1)]; }
  if (!got) { p.x = x0; p.z = z0; p.r = r0; return -1; } [, p.x, p.z, p.r] = got;
  if (hug > 0 && ax) for (const k of ['x', 'z']) { const me = body(), i = k === 'x' ? 0 : 1, j = 1 - i; let g = null; for (const w of walls) if (w[j] < me[j + 2] - .1 && w[j + 2] > me[j] + .1) for (const v of [w[i + 2] - me[i], w[i] - me[i + 2]]) if (Math.abs(v) <= hug && (g === null || Math.abs(v) < Math.abs(g))) g = v; if (g) { const was = p[k]; p[k] += g; if (!clear()) p[k] = was; } }
  return Math.hypot(p.x - x0, p.z - z0) + (p.r === r0 ? 0 : 1);
}
const edgesOf = p => [p.x - p.l / 2, p.z - p.w / 2, p.x + p.l / 2, p.z + p.w / 2]; // left, back, right, front
const setEdges = (p, e) => { p.l = e[2] - e[0]; p.w = e[3] - e[1]; p.x = (e[0] + e[2]) / 2; p.z = (e[1] + e[3]) / 2; };
const within = (p, x, z) => { const e = edgesOf(p); return x > e[0] && x < e[2] && z > e[1] && z < e[3]; };
const roomOf = (b, p) => b.pieces.find(q => q.k === 'room' && !q.r && Math.abs(q.y - baseY(p)) < .3 && within(q, p.x, p.z)), fitsIn = (b, m) => fitsAt(b, m.y).filter(p => within(m, p.x, p.z));
/* Walls standing on one side of a room. i: 0 left, 1 back, 2 right, 3 front */
function sideWalls(b, m, i, tol = .3) { const e = edgesOf(m), x = i % 2 === 1, lo = e[x ? 0 : 1], hi = e[x ? 2 : 3]; return wallsAt(b, m.y).filter(q => { const s = span2(q); return s.x === x && Math.abs(s.c - e[i]) < tol && Math.min(s.hi, hi) - Math.max(s.lo, lo) > .4; }); }
/* Clear floor between the faces of the walls */
function inner(b, m) { const e = edgesOf(m); return e.map((v, i) => sideWalls(b, m, i, .7).reduce((a, q) => { const s = span2(q); return i < 2 ? Math.max(a, s.c + s.h) : Math.min(a, s.c - s.h); }, v)); }
/* Find a place for every fixture with its clear space. Returns [{f,x,z,r}] or null */
function solve(b, m, items, cap = 2500, face) {
  const R = inner(b, m), doors = doorways(b, m.y).filter(d => hits(d, R)), backs = wallsAt(b, m.y).map(rectOf), solid = [...backs, ...slants(b, m.y)].filter(r => hits(r, R)), out = []; let tries = 0; const B = [];
  const go = n => {
    if (n === items.length) return true; const it = items[n], [w, d] = sizeOf(it), cs = [];
    for (const [r, L] of [[0, R[2] - R[0]], [90, R[3] - R[1]], [270, R[3] - R[1]], [180, R[2] - R[0]]]) if (n || face === undefined || r === face) for (let u = w / 2; u <= L - w / 2 + .001; u = u >= L - w / 2 - .001 ? 1e9 : Math.min(u + .25, L - w / 2)) {
      const c = { ...it, r, x: r === 0 || r === 180 ? R[0] + u : r === 90 ? R[0] + d / 2 : R[2] - d / 2, z: r === 90 || r === 270 ? R[1] + u : r === 0 ? R[1] + d / 2 : R[3] - d / 2 }, me = bodyOf(c); if (++tries > cap) return false; if (!LOOSE.includes(c.f)) { const g = spin(c.x, c.z, c.r, -w / 2 + .1, -d / 2 - .3, w / 2 - .1, -d / 2); if (!backs.some(k => k[0] < g[0] + .05 && k[2] > g[2] - .05 && k[1] < g[1] + .3 && k[3] > g[3] - .3 && hits(g, k))) continue; }
      if (me[0] < R[0] - .02 || me[1] < R[1] - .02 || me[2] > R[2] + .02 || me[3] > R[3] + .02 || doors.some(k => hits(me, k)) || solid.some(k => hits(me, k)) || B.some(o => hits(me, o))) continue;
      const N = needs(c).filter(k => k[0] > R[0] - .02 && k[1] > R[1] - .02 && k[2] < R[2] + .02 && k[3] < R[3] + .02 && !B.some(o => hits(k, o)) && !solid.some(o => hits(k, o))); if (!N.length || !out.every((o, i) => o.N.some(k => !hits(k, me) && !B.some((q, j) => j !== i && hits(k, q))))) continue; c.N = N;
      const near = Math.min(u - w / 2, L - w / 2 - u, ...out.map((o, i) => { const k = B[i]; if (o.r !== r) return 9; return r % 180 ? Math.max(me[1] - k[3], k[1] - me[3]) : Math.max(me[0] - k[2], k[0] - me[2]); })); c.B = me; cs.push([near + (out.length && out[out.length - 1].r !== r ? .6 : 0), c]);
    }
    cs.sort((a, c) => a[0] - c[0]); for (const [, c] of cs.slice(0, 16)) { out.push(c); B.push(c.B); if (go(n + 1)) return true; out.pop(); B.pop(); if (tries > cap) return false; } return false;
  }; return go(0) ? out : null;
}
/* Places a door could go in this room's inside walls, best first, never opening into another private room */
function doorSpots(b, m, side) {
  const e = edgesOf(m), R = inner(b, m), out = [], floors = b.pieces.filter(q => (q.k === 'slab' || q.k === 'floor') && Math.abs(topOf(q) - m.y) < .3);
  for (const i of side === undefined ? [3, 2, 0, 1] : [side]) for (const q of sideWalls(b, m, i)) { if (!isInner(q)) continue; const s = span2(q), lo = Math.max(s.lo, R[s.x ? 0 : 1]), hi = Math.min(s.hi, R[s.x ? 2 : 3]); for (const w of [32 / 12, 2.5, 28 / 12]) for (let u = lo + w / 2 + .3; u <= hi - w / 2 - .299; u += .25) {
    const o = i < 2 ? -1.6 : 1.6, [x, z] = s.x ? [u, e[i] + o] : [e[i] + o, u]; if (!floors.some(f => { const a = area2(f); return x > a.x0 && x < a.x1 && z > a.z0 && z < a.z1; }) || b.pieces.some(r => r.k === 'room' && r !== m && PRIVATE.includes(r.use) && !(r.use === 'bed' && ['gun', 'panic'].includes(m.use)) && Math.abs(r.y - m.y) < .3 && within(r, x, z))) continue;
    const a = q.r * Math.PI / 180, lx = s.x ? (u - q.x) * Math.cos(a) : -(u - q.z) * Math.sin(a); if (q.op.some(k => k.t !== 'door' && Math.abs(k.x - lx) < (k.w + w) / 2 + .3)) continue; out.push({ q, x: lx, w }); } }
  return out;
}
const doorsOf = (b, m) => [0, 1, 2, 3].flatMap(i => sideWalls(b, m, i).flatMap(q => { const s = span2(q), e = edgesOf(m), a = q.r * Math.PI / 180; return q.op.filter(o => { const u = s.x ? q.x + o.x * Math.cos(a) : q.z - o.x * Math.sin(a); return o.t === 'door' && u > e[s.x ? 0 : 1] && u < e[s.x ? 2 : 3]; }).map(o => ({ q, o })); }));
/* Lay the fixtures out again, sliding the door along if that is what it takes. True when everything fits */
function setOut(b, m, items = fitsIn(b, m), side, quick) {
  const list = items.slice().sort((p, q) => sizeOf(q)[0] * sizeOf(q)[1] - sizeOf(p)[0] * sizeOf(p)[1]), use = s => { s.forEach((c, i) => Object.assign(list[i], { x: c.x, z: c.z, r: c.r, y: m.y + (HANG[list[i].f] || 0) })); return true; }, plain = list.map(p => ({ f: p.f, l: p.l })); const cap = quick ? 700 : 2500; let s = solve(b, m, plain, cap); if (s) return use(s);
  const ds = doorsOf(b, m).filter(d => isInner(d.q)); if (ds.length !== 1) return false; const { q, o } = ds[0], was = { ...o }; q.op = q.op.filter(k => k !== o); if (solve(b, m, plain, cap)) for (const d of doorSpots(b, m, side).filter((_, i) => i % (quick ? 5 : 2) === 0)) { d.q.op.push(o); o.x = d.x; o.w = d.w; if (s = solve(b, m, plain, cap)) return use(s); d.q.op.pop(); } Object.assign(o, was); q.op.push(o); return false;
}
/* Turn what is in a room by a quarter: the biggest thing goes on the next wall round that works, and the rest is set out to suit. The walls stay put */
function turnLayout(b, m) {
  const list = fitsIn(b, m).sort((p, q) => sizeOf(q)[0] * sizeOf(q)[1] - sizeOf(p)[0] * sizeOf(p)[1]); if (!list.length) return false;
  for (const k of [90, 180, 270]) { const s = solve(b, m, list.map(p => ({ f: p.f, l: p.l })), 6000, (list[0].r + k) % 360); if (s) { s.forEach((c, i) => Object.assign(list[i], { x: c.x, z: c.z, r: c.r, y: m.y + (HANG[list[i].f] || 0) })); return true; } } return false;
}
/* Slide everything that lies on one line: walls on it, walls that end at it, and the rooms on both sides */
function shiftEdge(b, x, e0, lo, hi, y, d) {
  const ws = wallsAt(b, y), on = ws.filter(q => { const s = span2(q); return s.x === x && Math.abs(s.c - e0) < .3 && Math.min(s.hi, hi) - Math.max(s.lo, lo) > .4; }); if (on.some(q => !isInner(q))) return 0;
  for (const q of on) { const s = span2(q); lo = Math.min(lo, s.lo); hi = Math.max(hi, s.hi); } const rooms = b.pieces.filter(m => m.k === 'room' && Math.abs(m.y - y) < .3).filter(m => !m.r).map(m => { const e = edgesOf(m), [j, k] = x ? [1, 3] : [0, 2], [u, v] = x ? [0, 2] : [1, 3], i = Math.abs(e[j] - e0) < .3 ? j : Math.abs(e[k] - e0) < .3 ? k : -1; return i >= 0 && Math.min(e[v], hi) - Math.max(e[u], lo) > .4 ? { m, i, e, fits: fitsIn(b, m) } : null; }).filter(Boolean);
  const ends = ws.filter(q => !on.includes(q)).map(q => { const s = span2(q); if (s.x === x || s.c < lo - .3 || s.c > hi + .3) return null; const g = Math.abs(s.hi - e0) < .4 ? 1 : Math.abs(s.lo - e0) < .4 ? -1 : 0; return g ? { q, g, len: s.hi - s.lo } : null; }).filter(Boolean);
  for (const r of rooms) { const size = x ? r.m.w : r.m.l; d = r.i > 1 ? Math.max(d, 2.5 - size) : Math.min(d, size - 2.5); } for (const n of ends) d = n.g > 0 ? Math.max(d, .5 - n.len) : Math.min(d, n.len - .5); if (Math.abs(d) < 1e-6) return 0;
  for (const q of on) q[x ? 'z' : 'x'] += d; for (const { q, g } of ends) endMove(q, x ? 'z' : 'x', g, d * g);
  for (const r of rooms) { const e = r.e.slice(); e[r.i] += d; for (const p of r.fits) { const k = bodyOf(p); if (Math.abs((r.i === 0 ? k[0] : r.i === 1 ? k[1] : r.i === 2 ? k[2] : k[3]) - e0) < .5) p[x ? 'z' : 'x'] += d; } setEdges(r.m, e); r.m.l = Math.max(r.m.l, .5); }
  fixCorners(b); for (const r of rooms) if (r.fits.length) { const c = crowded(b); if (r.fits.some(p => c.includes(p))) setOut(b, r.m, r.fits); } return d;
}
/* Push one end of a wall out by dd; the other end and its openings stay put */
function endMove(q, wx, g, dd) { q.l += dd; q[wx] += dd / 2 * g; const a = q.r * Math.PI / 180, dir = Math.sign((wx === 'x' ? Math.cos(a) : -Math.sin(a)) * g); for (const o of q.op) o.x -= dd / 2 * dir; }
const sideOut = (b, m, i) => sideWalls(b, m, i, .7).some(q => !isInner(q));
function moveSide(b, m, i, out) { const e = edgesOf(m), x = i % 2 === 1; return shiftEdge(b, x, e[i], e[x ? 0 : 1], e[x ? 2 : 3], m.y, i < 2 ? -out : out); }
/* Grow a room as little as possible until its fixtures work. Changes b only when it succeeds */
function makeRoom(b, m, swap = true) {
  const items = fitsIn(b, m); if (setOut(b, m, items)) return true; const sx = [0, 2].filter(i => !sideOut(b, m, i)), sz = [1, 3].filter(i => !sideOut(b, m, i)), plans = [];
  for (let dx = 0; dx <= 5; dx += .5) for (let dz = 0; dz <= 5; dz += .5) if ((dx || dz) && dx + dz <= 7.5) for (const i of dx ? sx : [0]) for (const j of dz ? sz : [1]) plans.push([dx, dz, i, j]); plans.sort((p, q) => p[0] * m.w + p[1] * m.l - q[0] * m.w - q[1] * m.l);
  const I = inner(b, m), need = items.reduce((a, p) => a + sizeOf(p)[0] * sizeOf(p)[1], 0) * 1.6, before = crowded(b).filter(p => !items.includes(p)).length; for (const [dx, dz, i, j] of plans.filter(p => (I[2] - I[0] + p[0]) * (I[3] - I[1] + p[1]) > need).slice(0, 160)) { const c = JSON.parse(JSON.stringify(b)), n = c.pieces.find(p => p.id === m.id), its = c.pieces.filter(p => items.some(q => q.id === p.id)); if (dx) moveSide(c, n, i, dx); if (dz) moveSide(c, n, j, dz); if (setOut(c, n, its, undefined, true) && crowded(c).filter(p => !its.includes(p)).length <= before) { b.pieces = c.pieces; return true; } }
  const tub = swap && items.find(p => p.f === 'tub'); if (tub) { tub.f = 'shower'; if (makeRoom(b, m, false)) return true; tub.f = 'tub'; } return false;
}
/* Add a room: missing inside walls, a door that leads somewhere sensible, and fixtures that fit */
function addRoom(b, o) {
  const use = ROOMS[o.use] ? o.use : 'other', y = o.y ?? levelFor(b, 'wall'), m = { id: uid(), k: 'room', use, r: 0, x: o.x || 0, z: o.z || 0, y, l: Math.max(3, o.l || 10), w: Math.max(3, o.w || 10) }, e = edgesOf(m), made = [], base = b.pieces.filter(q => (q.k === 'slab' || q.k === 'floor') && Math.abs(topOf(q) - y) < .3).map(area2);
  if (base.length) { const B = [Math.min(...base.map(a => a.x0)), Math.min(...base.map(a => a.z0)), Math.max(...base.map(a => a.x1)), Math.max(...base.map(a => a.z1))]; for (const i of [0, 1]) { const len = Math.min(e[i + 2] - e[i], B[i + 2] - B[i]); if (e[i] < B[i]) { e[i] = B[i]; e[i + 2] = B[i] + len; } if (e[i + 2] > B[i + 2]) { e[i + 2] = B[i + 2]; e[i] = B[i + 2] - len; } } }
  for (const i of [0, 1, 2, 3]) { const c = wallsAt(b, y).map(span2).filter(s => s.x === (i % 2 === 1) && Math.min(s.hi, e[s.x ? 2 : 3]) - Math.max(s.lo, e[s.x ? 0 : 1]) > .4).sort((p, q) => Math.abs(p.c - e[i]) - Math.abs(q.c - e[i]))[0]; if (c && Math.abs(c.c - e[i]) < 1) e[i] = c.c; } setEdges(m, e); b.pieces.push(m); made.push(m);
  const h = wallsAt(b, y)[0]?.h || 8, t = wide('2x4') / 2; if (o.walls ?? ROOMS[use][2]) for (const i of [1, 3, 0, 2]) {
    const x = i % 2 === 1, lo = e[x ? 0 : 1], hi = e[x ? 2 : 3], cover = wallsAt(b, y).map(span2).filter(s => s.x === x && Math.abs(s.c - e[i]) < .7).sort((p, q) => p.lo - q.lo); let at = lo; const gaps = []; for (const s of cover) { if (s.lo > at + 1) gaps.push([at, s.lo]); at = Math.max(at, s.hi); } if (hi > at + 1) gaps.push([at, hi]);
    for (let [p, q] of gaps) { const cross = v => wallsAt(b, y).map(span2).find(s => s.x !== x && Math.abs(s.c - v) < .3 && s.lo < e[i] + .3 && s.hi > e[i] - .3); const a = cross(p), c = cross(q); p = a ? a.c + a.h : p === lo && x ? p - t : p; q = c ? c.c - c.h : q === hi && x ? q + t : q; if (q - p < .5) continue; const n = newPiece(b, 'wall', { x: 0, z: 0 }, { s: '2x4', osb: false, clad: 'none', ins: false, dry: 'both', h, y, l: q - p, r: x ? 0 : 90, x: x ? (p + q) / 2 : e[i], z: x ? e[i] : (p + q) / 2 }); b.pieces.push(n); made.push(n); }
  }
  const side = { left: 0, back: 1, right: 2, front: 3 }[o.door], items = f => f.map(k => ({ id: uid(), k: 'fit', f: k, r: 0, x: m.x, z: m.z, y: y + (HANG[k] || 0), l: k === 'cabinets' ? 4 : 10 })); let door = null;
  if (o.door !== 'none' && (o.walls ?? ROOMS[use][2]) && !doorsOf(b, m).length) { const ds = doorSpots(b, m, side); if (!ds.length && side !== undefined) ds.push(...doorSpots(b, m)); if (ds.length) { door = { id: uid(), t: 'door', x: ds[0].x, w: ds[0].w, h: Math.min(82 / 12, ds[0].q.h - .4), sill: 0 }; ds[0].q.op.push(door); } }
  const sets = o.items ? [o.items.filter(f => NEED[f])] : ROOMS[use][1]; let ok = false, grew = false; for (const f of sets) { const its = items(f); if (setOut(b, m, its, door && side)) { b.pieces.push(...its); made.push(...its); ok = true; break; } }
  if (!ok) { const its = items(sets[0]); b.pieces.push(...its); made.push(...its); ok = grew = makeRoom(b, m); } secure(b, b.pieces.find(q => q.id === m.id)); const live = made.map(p => b.pieces.find(q => q.id === p.id)).filter(Boolean); return { room: live[0], made: live, ok, grew };
}
/* Gun rooms get a door that looks like a bookcase, panic rooms a steel one with steel in the walls. The show side faces out */
function secure(b, m) { const st = { gun: 'dcase', panic: 'dsteel' }[m.use]; if (!st) return; for (const i of [0, 1, 2, 3]) for (const q of sideWalls(b, m, i)) if (isInner(q) && q.k === 'wall') { if (m.use === 'panic') q.arm = true; const a = q.r * Math.PI / 180, out = i % 2 ? Math.cos(a) * (i === 3 ? 1 : -1) : Math.sin(a) * (i === 2 ? 1 : -1); for (const d of doorsOf(b, m)) if (d.q === q && !d.o.st) { d.o.st = st; if (out < 0) d.o.fl = true; } } }
/* The walled space around a point, as a room, for builds made before rooms existed */
function roomAt(b, p) {
  const e = [-1e9, -1e9, 1e9, 1e9]; for (const s of wallsAt(b, p.y).map(span2)) { const u = s.x ? p.x : p.z, v = s.x ? p.z : p.x; if (u < s.lo - .2 || u > s.hi + .2) continue; const i = s.x ? 1 : 0; if (s.c <= v) e[i] = Math.max(e[i], s.c); else e[i + 2] = Math.min(e[i + 2], s.c); } if (e.some(v => Math.abs(v) > 1e8) || (e[2] - e[0]) * (e[3] - e[1]) > 260) return null;
  const m = { id: uid(), k: 'room', use: 'other', r: 0, y: p.y }; setEdges(m, e); const f = fitsIn(b, m).map(q => q.f); m.use = f.includes('tub') || f.includes('shower') ? 'bath' : f.includes('toilet') ? 'half' : f.includes('stove') || f.includes('ksink') ? 'kitchen' : f.includes('bed') || f.includes('single') ? 'bed' : 'other'; return m;
}
function fixLayout(b, p) { let m = p.k === 'room' ? p : roomOf(b, p); if (!m) { m = roomAt(b, p); if (!m) return false; b.pieces.push(m); } const id = m.id, ok = makeRoom(b, m); return ok ? b.pieces.find(q => q.id === id) : false; }
/* Swap what a room is for: old fixtures out, new ones in */
function outfit(b, m, use) { const gone = fitsIn(b, m); b.pieces = b.pieces.filter(p => !gone.includes(p)); m.use = use; const mk = f => f.map(k => ({ id: uid(), k: 'fit', f: k, r: 0, x: m.x, z: m.z, y: m.y + (HANG[k] || 0), l: k === 'cabinets' ? 4 : 10 })); for (const f of ROOMS[use][1]) { const its = mk(f); if (setOut(b, m, its)) { b.pieces.push(...its); secure(b, m); return true; } } b.pieces.push(...mk(ROOMS[use][1][0])); const ok = makeRoom(b, m), n = b.pieces.find(q => q.id === m.id); if (n) secure(b, n); return ok; }
/* An empty part of the floor for a new room, corners first */
function roomSpot(b, use, y) {
  const S = { bath: [8.5, 5.7], half: [6, 5], bed: [11, 11], kitchen: [12, 9], living: [13, 11], laundry: [8.5, 6], gun: [10, 8], panic: [10, 9], other: [10, 10] }[use], bs = b.pieces.filter(q => (q.k === 'slab' || q.k === 'floor') && Math.abs(topOf(q) - y) < .3).sort((p, q) => q.l * q.w - p.l * p.w); if (!bs.length) return null; const busy = [...b.pieces.filter(q => q.k === 'room' && Math.abs(q.y - y) < .3).map(edgesOf), ...wallsAt(b, y).filter(isInner).map(rectOf)];
  for (const k of [1, .85, .7]) for (const B of bs.map(area2)) for (const [l, w] of [[S[0] * k, S[1] * k], [S[1] * k, S[0] * k]]) { const L = B.x1 - B.x0, W = B.z1 - B.z0; if (l > L || w > W) continue; const xs = [B.x0, B.x1 - l], zs = [B.z0, B.z1 - w]; for (let x = B.x0 + 1; x < B.x1 - l; x++) xs.push(x); for (let z = B.z0 + 1; z < B.z1 - w; z++) zs.push(z); for (const z of zs) for (const x of xs) if (!busy.some(r => hits(r, [x, z, x + l, z + w], .35))) return { x: x + l / 2, z: z + w / 2, l, w }; } return null;
}
/* ---------- cutting a corner off ----------
   A corner wall runs slantwise between two walls that met at a corner. It remembers both (cc: their ids, the old corner, which way each one runs, how much was cut),
   so it stays joined when either of them moves */
const nearC = (s, v) => Math.abs(s.lo - v) < .8 ? 1 : Math.abs(s.hi - v) < .8 ? -1 : 0;
/* The corners at the ends of a wall: { a, b, cx, cz, sx, sz, name } or { why } */
function cornersOf(b, p) {
  if (p.k !== 'wall' || p.pony || p.r % 90) return []; const s = span2(p), ws = wallsAt(b, p.y).filter(q => q.k === 'wall' && !q.pony && q !== p && Math.abs(q.y - p.y) < .3), out = [];
  for (const g of [1, -1]) { const end = g > 0 ? s.lo : s.hi, q = ws.find(q => { const t = span2(q); return t.x !== s.x && Math.abs(t.c - end) < .8 && t.lo < s.c + .8 && t.hi > s.c - .8; }); if (!q) continue; const t = span2(q), d = nearC(t, s.c), C = s.x ? [t.c, s.c] : [s.c, t.c], S = s.x ? [g, d] : [d, g], name = s.x ? (g > 0 ? 'left' : 'right') : g > 0 ? 'back' : 'front', third = ws.some(w => w !== q && hits(rectOf(w), [C[0] - .5, C[1] - .5, C[0] + .5, C[1] + .5]));
    out.push(!d ? { name, why: 'through' } : third ? { name, why: 'third' } : isInner(p) !== isInner(q) ? { name, why: 'through' } : { name, a: s.x ? p.id : q.id, b: s.x ? q.id : p.id, cx: C[0], cz: C[1], sx: S[0], sz: S[1] }); }
  return out;
}
/* The corners of a room that can be cut */
function roomCorners(b, m) { const e = edgesOf(m), out = []; for (const i of [1, 3]) for (const q of sideWalls(b, m, i, .7)) for (const c of cornersOf(b, q)) if (!c.why) { const l = Math.abs(c.cx - e[0]) < .8 && c.sx > 0, r1 = Math.abs(c.cx - e[2]) < .8 && c.sx < 0; if ((l || r1) && Math.abs(c.cz - e[i]) < .8 && c.sz === (i === 1 ? 1 : -1)) out.push({ ...c, name: (i === 1 ? 'Back' : 'Front') + (l ? ' left' : ' right'), out: !isInner(q) }); } return out.sort((p, q) => p.out - q.out); }
/* Put one end of a wall at v without moving what is in it. dir: which way the wall runs from that end */
function setEnd(q, dir, v) { const s = span2(q), d = dir > 0 ? s.lo - v : v - s.hi; if (Math.abs(d) > 1e-6) endMove(q, s.x ? 'x' : 'z', -dir, d); }
const slantAt = (c, n) => ({ x: c.cx + c.sx * n / 2, z: c.cz + c.sz * n / 2, r: (Math.atan2(-c.sx, -c.sz) * 180 / Math.PI + 360) % 360, l: n * Math.SQRT2 });
/* Cut a corner off and put a wall across it, with a door unless door is false. Returns { wall } or { why } */
function cutCorner(b, c, o = {}) {
  const was = JSON.stringify(b.pieces), n0 = crowded(b).length; let first = null; for (const n of o.n ? [o.n] : [3, 2.75, 2.5, 2.25]) { b.pieces = JSON.parse(was); const g = cutAt1(b, c, { ...o, n }); if (!g.wall) return first || (b.pieces = JSON.parse(was), g); g.tight = crowded(b).length > n0; if (!g.tight) return g; first ||= { ...g, pieces: b.pieces }; }
  b.pieces = first.pieces; return first;
}
function cutAt1(b, c, { door = true, n: want = 3 } = {}) {
  const A = b.pieces.find(q => q.id === c.a), B = b.pieces.find(q => q.id === c.b), ends = [[A, c.sx, c.cx], [B, c.sz, c.cz]]; if (!A || !B) return { why: 'gone' }; let n = Math.min(want, ...ends.map(([q]) => q.l - 1)), moved = null; const less = door ? 2 : 1;
  for (const [q, dir, at] of ends) { const s = span2(q), a = q.r * Math.PI / 180, k = s.x ? Math.cos(a) : -Math.sin(a), mid = s.x ? q.x : q.z; for (const o of q.op.slice().sort((o, r) => Math.abs(mid + o.x * k - at) - Math.abs(mid + r.x * k - at))) { const free = Math.abs(mid + o.x * k - at) - frameHole(o).w / 2 - .4; if (free >= n) continue; if (door && !moved && (o.t === 'door' || o.t === 'open') && o.w < 4) { moved = { q, o }; continue; } n = Math.min(n, free); } }
  if (n < less) return { why: 'small' }; n = Math.floor(n * 4) / 4; if (moved) moved.q.op = moved.q.op.filter(o => o !== moved.o); const { op, id, cc, ...mk } = JSON.parse(JSON.stringify(A)), w = { ...mk, id: uid(), op: [], ...slantAt(c, n), cc: { a: c.a, b: c.b, cx: c.cx, cz: c.cz, sx: c.sx, sz: c.sz, n } }; for (const [q, dir, at] of ends) setEnd(q, dir, at + dir * n); b.pieces.push(w);
  if (door) { const room = w.l - .75, kd = isInner(w) ? 'panel' : 'front', o = moved ? { ...moved.o, x: 0 } : { id: uid(), t: 'door', x: 0, w: 0, h: 0, sill: 0, kd }; if (!moved) { const [dw, dh] = OPENKINDS[kd][5].map(s => holeFor(kd, s)).find(s => s[0] <= room) || [Math.max(1.8, room), 82.5 / 12]; o.w = dw; o.h = Math.min(dh, w.h - .4); } else o.w = Math.min(o.w, room); w.op.push(o); }
  for (const m of b.pieces.filter(m => m.k === 'room' && Math.abs(m.y - w.y) < .3 && within(m, w.x, w.z))) { const bad = crowded(b), f = fitsIn(b, m); if (f.some(q => bad.includes(q))) setOut(b, m, f); } return { wall: w };
}
/* Take a corner wall out and bring the two walls back together */
function uncut(b, w) { const c = w.cc, A = b.pieces.find(q => q.id === c?.a), B = b.pieces.find(q => q.id === c?.b); b.pieces = b.pieces.filter(q => q !== w); if (!A || !B || A.r % 90 || B.r % 90) return; const h = span2(B).h, k = span2(A).h; setEnd(A, c.sx, c.cx - c.sx * h); setEnd(B, c.sz, c.cz + c.sz * k); }
/* Keep corner walls joined after anything moves */
function fixCorners(b) {
  for (const w of b.pieces) if (w.cc) {
    const c = w.cc, A = b.pieces.find(q => q.id === c.a), B = b.pieces.find(q => q.id === c.b), was = slantAt(c, c.n); if (A && B && A.r % 90 && Math.abs((A.r - B.r) % 90) < .01) continue; if (!A || !B || A.r % 90 || B.r % 90 || !span2(A).x || span2(B).x || Math.abs(A.y - B.y) > .3 || Math.abs(((w.r - was.r + 540) % 360) - 180) > .5) { delete w.cc; continue; }
    const cx = span2(B).c, cz = span2(A).c, dx = cx - c.cx, dz = cz - c.cz; let n = c.n; if (Math.abs(dx) + Math.abs(dz) > .001) { const same = Math.hypot(w.x - was.x - dx, w.z - was.z - dz) < .02; if (!same && Math.hypot(w.x - was.x, w.z - was.z) > .02) { delete w.cc; continue; } c.cx = cx; c.cz = cz; }
    else if (Math.abs(w.l - was.l) > .01) n = w.l / Math.SQRT2; else n = Math.round((c.sx * (w.x - cx) + c.sz * (w.z - cz)) * 4) / 4;
    const s = [[A, c.sx, cx], [B, c.sz, cz]], most = Math.min(...s.map(([q, d, v]) => { const t = span2(q), far = d > 0 ? t.hi - v : v - t.lo, a = q.r * Math.PI / 180, k = t.x ? Math.cos(a) : -Math.sin(a), mid = t.x ? q.x : q.z; return Math.min(far - .6, ...q.op.map(o => Math.abs(mid + o.x * k - v) - o.w / 2 - .3)); })), least = Math.max(1, ...w.op.map(o => (o.w + .75) / Math.SQRT2)); if (most < .5) { delete w.cc; continue; }
    c.n = n = clamp(n, Math.min(least, most), most); Object.assign(w, slantAt(c, n)); for (const [q, d, v] of s) setEnd(q, d, v + d * n); for (const o of w.op) { const lim = Math.max(0, w.l / 2 - o.w / 2 - .3); o.x = clamp(o.x, -lim, lim); }
  }
}
globalThis.keepCorners = fixCorners;
/* Turn a wall. When one end touches another wall it swings on that end, like a door */
function turnWall(b, p, r, pivot = 0) { const a = p.r * Math.PI / 180, x = p.x + pivot * p.l / 2 * Math.cos(a), z = p.z - pivot * p.l / 2 * Math.sin(a), n = ((Math.round(r * 10) / 10 % 360) + 360) % 360, c = n * Math.PI / 180; p.r = n; if (pivot) { p.x = x - pivot * p.l / 2 * Math.cos(c); p.z = z + pivot * p.l / 2 * Math.sin(c); } }
const endTouches = (b, p, side) => { const a = p.r * Math.PI / 180, x = p.x + side * p.l / 2 * Math.cos(a), z = p.z - side * p.l / 2 * Math.sin(a); return b.pieces.some(q => { if (q === p || q.k !== 'wall' && q.k !== 'cwall' || Math.abs(q.y - p.y) > .5) return false; const t = q.r * Math.PI / 180, dx = x - q.x, dz = z - q.z, u = dx * Math.cos(t) - dz * Math.sin(t), v = dx * Math.sin(t) + dz * Math.cos(t); return Math.abs(u) < q.l / 2 + .5 && Math.abs(v) < .6; }); };
if (typeof module !== 'undefined') module.exports = { nestle, bodyOf, hits, turnLayout, cornersOf, roomCorners, cutCorner, uncut, fixCorners, turnWall, endTouches, slants, wallsAt, span2, outfit, roomSpot, ROOMS, crowded, addRoom, moveSide, makeRoom, fixLayout, setOut, fitsIn, inner, doorsOf, shiftEdge, roomOf, edgesOf, isInner, sideOut };
