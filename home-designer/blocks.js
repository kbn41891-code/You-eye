/* Whole buildings as one piece: made from a short description, then moved, turned, copied and joined together.
   Every building is still real boards, so the material list stays right. Pieces of one building share p.g */
if (typeof module !== 'undefined') Object.assign(globalThis, require('./plan.js'), require('./estimate.js'), require('./lumber.js'));
// ready-made buildings. x runs left to right as you face that side from outside
const BLOCKS = {
  modern: { name: 'Slant roof shed', l: 20, w: 12, h: 7.5, roof: 'shed', p: 2, high: 'front', clad: 'board', cover: 'metal', col: '#4a4c4c', trim: '#1d1f20', rcol: '#26282a', open: [{ side: 'front', t: 'barn', x: 0 }, { side: 'front', t: 'window', x: -6.5, w: 2.5, h: 3.5 }, { side: 'front', t: 'window', x: 6.5, w: 2.5, h: 3.5 }], band: [{ x: -6.5, w: 2.5 }, { x: 0, w: 5.5 }, { x: 6.5, w: 2.5 }] },
  shed: { name: 'Peaked roof shed', l: 12, w: 8, h: 7, roof: 'gable', p: 6, clad: 'siding', cover: 'shingle', col: '#8f3b2e', trim: '#ffffff', rcol: '#4a4c50', open: [{ side: 'front', t: 'barn', x: 0, w: 5 }] },
  barn: { name: 'Barn roof shed', l: 16, w: 12, h: 7, roof: 'barn', p: 6, clad: 'board', cover: 'shingle', col: '#7a3328', trim: '#ffffff', rcol: '#3a3c3f', open: [{ side: 'front', t: 'barn', x: 0, w: 6 }, { side: 'front', t: 'window', x: -5.5, w: 2, h: 3 }, { side: 'front', t: 'window', x: 5.5, w: 2, h: 3 }] },
  studio: { name: 'Finished studio', l: 24, w: 12, h: 8, roof: 'gable', p: 5, clad: 'board', cover: 'shingle', col: '#dcdcd4', trim: '#ffffff', rcol: '#3a3c3f', open: [{ side: 'front', t: 'door', x: 1 }, { side: 'front', t: 'window', x: -6, w: 3, h: 4 }, { side: 'front', t: 'window', x: 7, w: 3, h: 4 }, { side: 'back', t: 'window', x: 0, w: 3, h: 4 }] },
  garage: { name: 'One-car garage', l: 24, w: 14, h: 9, roof: 'gable', p: 5, base: 'slab', clad: 'siding', cover: 'shingle', col: '#9aa0a5', trim: '#ffffff', rcol: '#3a3c3f', open: [{ side: 'left', t: 'garage', x: 0, w: 9, h: 7 }, { side: 'front', t: 'door', x: -6 }, { side: 'front', t: 'window', x: 5, w: 3, h: 3.5 }] },
  garage2: { name: 'Two-car garage', l: 24, w: 24, h: 9, roof: 'gable', p: 5, base: 'slab', clad: 'siding', cover: 'shingle', col: '#c9b892', trim: '#ffffff', rcol: '#54575e', open: [{ side: 'left', t: 'garage', x: 0, w: 16, h: 7 }, { side: 'front', t: 'door', x: -7 }, { side: 'front', t: 'window', x: 5, w: 3, h: 3.5 }] },
  lean: { name: 'Lean-to', l: 12, w: 8, h: 7, roof: 'shed', p: 3, high: 'front', clad: 'siding', cover: 'metal', col: '#5d7358', trim: '#ffffff', rcol: '#54575e', open: [{ side: 'front', t: 'door', x: -3 }, { side: 'front', t: 'window', x: 2.5, w: 3, h: 3 }] },
  cabin: { name: 'Cabin with porch', l: 20, w: 14, h: 8, roof: 'gable', p: 9, porch: 6, clad: 'board', cover: 'metal', col: '#7da2ab', trim: '#ffffff', rcol: '#2b2d2f', open: [{ side: 'front', t: 'door', x: 0 }, { side: 'front', t: 'window', x: -6, w: 3, h: 4 }, { side: 'front', t: 'window', x: 6, w: 3, h: 4 }, { side: 'left', t: 'window', x: 0, w: 3, h: 4 }, { side: 'right', t: 'window', x: 0, w: 3, h: 4 }] },
  room: { name: 'Plain box', l: 12, w: 12, h: 8, roof: 'gable', p: 5, clad: 'siding', cover: 'shingle', col: '#eef0ee', trim: '#ffffff', rcol: '#54575e', open: [{ side: 'front', t: 'window', x: 0, w: 4, h: 4 }] },
};
Object.setPrototypeOf(BLOCKS, null);
const SIDES = ['front', 'back', 'right', 'left'];
/* Turn a description into pieces. Anything odd in it is clamped or ignored */
function block(s0, at = { x: 0, z: 0 }) {
  const s = s0 && typeof s0 === 'object' ? s0 : {}, n = (v, a, c, z) => typeof v !== 'boolean' && v !== null && v !== '' && isFinite(v) ? clamp(+v, a, c) : z, hex = v => typeof v === 'string' && isHex(v) ? v : undefined, v = EMPTY(), g = 'g' + uid(), L = n(s.l, 6, 80, 20), W = n(s.w, 6, 40, 12), H = n(s.h, 6, 14, 8), pitch = n(s.p, .5, 18, 5), look = { clad: CLAD[s.clad] ? s.clad : 'siding', col: hex(s.col), trim: hex(s.trim) }, cover = ROOFING[s.cover] ? s.cover : 'shingle', rcol = hex(s.rcol);
  const put = (k, o) => { const p = newPiece(v, k, { x: 0, z: 0 }, o); v.pieces.push(p); return p; }, legs = (l, w, z, front) => { const bw = wide('2x8'), rows = front ? [w / 2 - .125] : [w / 2 - .125, -w / 2 + .125, ...(w > 12 ? [0] : [])], m = Math.max(1, Math.ceil((l - 1) / 8)); for (const r of rows) { for (let i = 0; i <= m; i++) put('pier', { x: -l / 2 + .5 + (l - 1) * i / m, z: z + (r ? r - Math.sign(r) * .375 : 0), y: 0, h: .5, depth: 2.5 }); put('beam', { l, x: 0, z: z + r, y: .5, s: '2x8', n: 2 }); } return .5 + bw; };
  const base = s.base === 'slab' ? put('slab', { l: L, w: W, x: 0, z: 0 }) : put('floor', { l: L, w: W, x: 0, z: 0, y: legs(L, W, 0), s: '2x8' }), y = topOf(base), done = s.finished !== false, ws = wallsAround(v, base, { s: '2x4', h: H, ins: done, dry: done ? 'one' : 'none', ...look }); v.pieces.push(...ws);
  const hole = (p, o, d = {}) => { if (!o || !OPEN_NEW[o.t || d.t]) return; const t = o.t || d.t, D = { ...OPEN_NEW[t], ...d }, w = n(o.w, 1, Math.max(1, p.l - 1), Math.min(D.w, p.l - 1)), sill = t === 'window' ? n(o.sill, 0, p.h - .9, Math.min(D.sill, p.h - .9)) : 0, q = { id: uid(), t, w, sill, h: Math.min(n(o.h, .5, 12, D.h), p.h - sill - (p.pony ? .35 : w > 3.2 ? .75 : .55)), x: clamp(n(o.x, -40, 40, 0), -p.l / 2 + w / 2 + .3, p.l / 2 - w / 2 - .3) }; if (q.h >= .3 && p.op.every(r => Math.abs(r.x - q.x) > (r.w + w) / 2 + .15)) p.op.push(q); };
  for (const o of (Array.isArray(s.open) ? s.open : []).slice(0, 24)) { const i = SIDES.indexOf(o?.side); if (i >= 0) hole(ws[i], o); }
  const top = topOf(ws[0]), roof = { y: top, p: pitch, oh: n(s.oh, 0, 3, .75), s: '2x6', cover, col: rcol, clad: look.clad, wcol: look.col, ins: done, ends: true };
  if (s.roof === 'shed') { const f = s.high !== 'back'; put('shed', { ...roof, x: 0, z: 0, l: L, w: W, r: f ? 180 : 0 }); const t = wide('2x4'), hi = put('wall', { x: 0, z: (f ? 1 : -1) * (W / 2 - t / 2), r: f ? 0 : 180, y: top, l: L, h: Math.max(.5, (W - t) * pitch / 12), s: '2x4', hd: '2x4', ins: done, dry: done ? 'one' : 'none', pony: true, pt: false, ...look }); for (const o of (Array.isArray(s.band) ? s.band : []).slice(0, 12)) hole(hi, { ...o, t: 'window' }, { w: 2.5, h: Math.max(.5, hi.h - .75), sill: .35 }); }
  else if (s.roof === 'barn') { const lo = { ...roof, oh: 0, p: 20, x: 0, z: 0, l: L, w: 3 }; put('gable', { ...roof, oh: .35, p: Math.min(pitch, 10), x: 0, z: 0, l: L, w: W * .6, truss: W > 26, gam: 'hi' }); for (const r of [0, 180]) put('shed', { ...lo, r, gam: 'lo' }); for (const r of [90, 270]) put('wall', { x: 0, z: 0, r, y: top, l: W * .6, h: 3, s: '2x4', hd: '2x4', ins: done, dry: done ? 'one' : 'none', pony: true, pt: false, ...look, gam: 'end' }); for (const x of [-1, 1]) put('beam', { l: L, x: 0, z: x, y: top, s: '2x8', n: 2, gam: 'tie' }); for (let i = 0; i < 4; i++) put('post', { x: 0, z: 0, y: top, h: 1, s: '4x4', gam: 'leg' }); for (const p of v.pieces) p.g = g; barnRoof(v, g); }
  else if (s.roof === 'hip') { delete roof.ends; put('hip', { ...roof, x: 0, z: 0, l: L, w: W }); } else put('gable', { ...roof, x: 0, z: 0, l: L, w: W, truss: W > 16 });
  const P = n(s.porch, 0, 14, 0); if (P >= 3) { const z = W / 2 + P / 2, fy = s.base === 'slab' ? y : (legs(L, P, z, true), base.y); if (s.base === 'slab') put('slab', { l: L, w: P, x: 0, z }); else put('floor', { l: L, w: P, x: 0, z, y: fy, s: '2x8', block: false }); const rise = P * 1.5 / 12, by = Math.max(y + 6, top - rise - .9), bw = wide('2x8'), m = Math.max(1, Math.ceil(L / 8)); for (let i = 0; i <= m; i++) put('post', { x: -L / 2 + .3 + (L - .6) * i / m, z: W / 2 + P - .3, y, h: by - bw - y, s: '4x4' }); put('beam', { l: L, x: 0, z: W / 2 + P - .3, y: by - bw, s: '2x8', n: 2 }); put('shed', { ...roof, x: 0, z, l: L, w: P, y: by, p: 1.5, oh: 0, ins: false, ends: false }); }
  for (const p of v.pieces) { p.g = g; for (const k of ['col', 'trim', 'wcol']) if (p[k] === undefined) delete p[k]; } moveBlock(v, g, at.x || 0, at.z || 0); return { g, name: String(s.name || 'Building').slice(0, 40), pieces: v.pieces };
}
/* A barn roof is a steep roof on each side with a flatter one on top. This keeps the parts fitted to the building's size */
function barnRoof(b, g) {
  const ps = b.pieces.filter(p => p.g === g && p.gam), hi = ps.find(p => p.gam === 'hi'), lo = ps.filter(p => p.gam === 'lo'); if (!hi || lo.length !== 2) return; const f = blockRect(b, g), a = hi.r * Math.PI / 180, x = Math.abs(Math.cos(a)) > .7, L = x ? f.x1 - f.x0 : f.z1 - f.z0, W = x ? f.z1 - f.z0 : f.x1 - f.x0, cx = (f.x0 + f.x1) / 2, cz = (f.z0 + f.z1) / 2, u = W * .2, y = lo[0].y, rise = u * 20 / 12 + wide(lo[0].s) * slope(20) - wide(hi.s) * slope(hi.p);
  const at = (p, lx, lz, o) => Object.assign(p, { x: cx + lx * Math.cos(a) + lz * Math.sin(a), z: cz - lx * Math.sin(a) + lz * Math.cos(a) }, o); at(hi, 0, 0, { l: L, w: W - 2 * u, y: y + rise });
  lo.forEach((p, i) => at(p, 0, (i ? -1 : 1) * (W - u) / 2, { r: (hi.r + i * 180) % 360, l: L, w: u, p: 20, y })); ps.filter(p => p.gam === 'end').forEach((p, i) => at(p, (i ? -1 : 1) * (L - wide(p.s)) / 2, 0, { r: (hi.r + (i ? 270 : 90)) % 360, l: W - 2 * u - .6, h: rise, y })); ps.filter(p => p.gam === 'leg').forEach((p, i) => at(p, (i % 2 ? -1 : 1) * (L / 2 - .15), (i > 1 ? -1 : 1) * (W / 2 - u - .15), { r: hi.r, h: Math.max(.25, rise - wide('2x8')), y })); ps.filter(p => p.gam === 'tie').forEach((p, i) => at(p, 0, (i ? -1 : 1) * (W / 2 - u - .15), { r: hi.r, l: L, y: y + rise - wide(p.s) }));
}
/* After a building gets smaller, keep doors and windows inside their walls. Doors win over windows */
function tidyOpenings(b, g) {
  for (const p of partsOf(b, g)) if (p.op?.length && !isRoof(p)) { const keep = []; for (const o of [...p.op].sort((q, r) => (q.t === 'window') - (r.t === 'window'))) { const w = Math.min(o.w, p.l - 1); if (w < 1) continue; const x = clamp(o.x, -p.l / 2 + w / 2 + .3, p.l / 2 - w / 2 - .3); if (keep.every(q => Math.abs(q.x - x) >= (q.w + w) / 2 + .15)) { o.w = w; o.x = x; keep.push(o); } } p.op = keep; }
}
/* Copy one building into a house shape and open the walls between the copies */
const SHAPES = { two: ['Two in a row', ['right']], three: ['Three in a row', ['right', 'right']], L: ['L shape', ['right', 'back']], T: ['T shape', ['right', 'right', '1back']], U: ['U shape', ['right', 'right', '2back', '0back']], square: ['Square', ['right', 'back', '0back']] };
function arrange(b, g, k) {
  const ids = [g]; for (const s of SHAPES[k][1]) { const n = /^\d/.test(s) ? +s[0] : ids.length - 1; ids.push(copyBlock(b, ids[n], s.replace(/^\d/, ''))); }
  const done = new Set(); for (const i of ids) for (const t of touching(b, i)) { const key = [t.p.id, t.q.id].sort().join(); if (!ids.includes(t.g) || done.has(key) || joined(b, t)) continue; done.add(key); join(b, t); } settle(b); return ids;
}
const partsOf = (b, g) => b.pieces.filter(p => p.g === g), blocksOf = b => [...new Set(b.pieces.map(p => p.g).filter(Boolean))];
const baseOf = (b, g) => partsOf(b, g).filter(p => p.k === 'slab' || p.k === 'floor').sort((p, q) => q.l * q.w - p.l * p.w || p.y - q.y)[0];
/* Footprint: floors and slabs, or everything when there are none */
function blockRect(b, g) { const ps = partsOf(b, g), f = ps.filter(p => ['slab', 'floor', 'crawl'].includes(p.k)), a = (f.length ? f : ps).map(area2); return { x0: Math.min(...a.map(q => q.x0)), x1: Math.max(...a.map(q => q.x1)), z0: Math.min(...a.map(q => q.z0)), z1: Math.max(...a.map(q => q.z1)) }; }
const clash = (p, q, e = .1) => p.x0 < q.x1 - e && q.x0 < p.x1 - e && p.z0 < q.z1 - e && q.z0 < p.z1 - e;
function moveBlock(b, g, dx, dz) { for (const p of partsOf(b, g)) { p.x += dx; p.z += dz; } }
function turnBlock(b, g) { turnBlocks(b, [g]); }
/* Turn several buildings a quarter turn around their shared middle, so they stay joined */
function turnBlocks(b, gs) { const fs = gs.map(g => blockRect(b, g)), cx = (Math.min(...fs.map(f => f.x0)) + Math.max(...fs.map(f => f.x1))) / 2, cz = (Math.min(...fs.map(f => f.z0)) + Math.max(...fs.map(f => f.z1))) / 2; for (const p of b.pieces) if (p.g && gs.includes(p.g)) { const dx = p.x - cx, dz = p.z - cz; p.x = cx + dz; p.z = cz - dx; if (p.k === 'room') [p.l, p.w] = [p.w, p.l]; else p.r = (p.r + 90) % 360; } }
/* ---------- buildings at any angle ----------
   A building set at 45 degrees is straightened for a moment while it is changed, then set back exactly as it was, so everything that works on a straight one works on it */
const tidyR = r => { const v = Math.round((((r % 360) + 360) % 360) * 1e6) / 1e6; return v >= 360 ? 0 : v; }, tiltOf = (b, g) => { const sum = {}; let best = 0, ps = partsOf(b, g), ws = ps.filter(p => p.k === 'wall' && !p.pony && (p.osb || p.clad !== 'none')); for (const p of ws.length ? ws : ps.filter(p => ['slab', 'floor', 'crawl', 'gable', 'hip', 'shed'].includes(p.k))) { const a = tidyR(p.r) % 90; sum[a] = (sum[a] || 0) + p.l; if (sum[a] > (sum[best] || 0)) best = a; } return best; };
const spinner = deg => { const q = ((deg % 360) + 360) % 360, a = q * Math.PI / 180, c = q % 90 ? Math.cos(a) : [1, 0, -1, 0][q / 90], s = q % 90 ? Math.sin(a) : [0, 1, 0, -1][q / 90]; return (x, z) => [x * c + z * s, z * c - x * s]; };
const swing = (p, deg, f) => { [p.x, p.z] = f(p.x, p.z); p.r = tidyR(p.r + deg); if (p.cc) [p.cc.cx, p.cc.cz] = f(p.cc.cx, p.cc.cz); };
/* Do something with the whole site turned so that anything tilted by t stands square */
function inFrame(b, t, fn) {
  if (!t) return fn(b); const key = p => [p.x, p.z, p.r, p.cc?.cx, p.cc?.cz].join(), back = new Map(), f = spinner(-t), g = spinner(t); for (const p of b.pieces) { const o = { x: p.x, z: p.z, r: p.r, cx: p.cc?.cx, cz: p.cc?.cz }; swing(p, -t, f); back.set(p.id, [key(p), o]); }
  try { return fn(b); } finally { for (const p of b.pieces) { const w = back.get(p.id); if (w && w[0] === key(p)) { p.x = w[1].x; p.z = w[1].z; p.r = w[1].r; if (p.cc) { p.cc.cx = w[1].cx; p.cc.cz = w[1].cz; } } else swing(p, t, g); } }
}
/* Turn buildings by any angle about their shared middle. Eight turns of 45 come back to the start */
function turnBy(b, gs, deg) {
  const f = b.pieces.filter(p => gs.includes(p.g) && ['slab', 'floor', 'crawl'].includes(p.k)), ps = f.length ? f : b.pieces.filter(p => gs.includes(p.g)), A = ps.reduce((s, p) => s + p.l * (p.w || 1), 0) || 1, cx = ps.reduce((s, p) => s + p.x * p.l * (p.w || 1), 0) / A || 0, cz = ps.reduce((s, p) => s + p.z * p.l * (p.w || 1), 0) / A || 0, go = spinner(deg), at = (x, z) => { const [u, v] = go(x - cx, z - cz); return [cx + u, cz + v]; };
  for (const p of b.pieces) if (gs.includes(p.g)) { swing(p, deg, at); if (p.k === 'room') while (p.r >= 90) { p.r = tidyR(p.r - 90); [p.l, p.w] = [p.w, p.l]; } }
  for (const w of b.pieces) if (w.cc && gs.includes(w.g)) { const c = w.cc, t = tiltOf(b, w.g), A = b.pieces.find(q => q.id === c.a); if (!A) continue; const a = tidyR(A.r - t); if (a % 180) { [c.a, c.b] = [c.b, c.a]; } const s = tidyR(w.r - t); [c.sx, c.sz] = ({ 225: [1, 1], 45: [-1, -1], 135: [-1, 1], 315: [1, -1] })[s] || [c.sx, c.sz]; }
}
/* Every building standing against this one, and against those */
function structureOf(b, g) { const ids = [g]; for (const i of ids) for (const t of touching(b, i)) if (!ids.includes(t.g)) ids.push(t.g); return ids; }
/* Turn one building by itself: its doorways to the neighbours are closed, and it steps aside if it would overlap */
function turnAlone(b, g, deg = 90) {
  for (const t of touching(b, g)) if (joined(b, t)) for (const q of [t.p, t.q]) { const lo = Math.min(along(q, t.x, t.lo), along(q, t.x, t.hi)), hi = Math.max(along(q, t.x, t.lo), along(q, t.x, t.hi)); q.op = q.op.filter(o => o.t !== 'open' || o.x < lo || o.x > hi); if (q.clad === 'none' && !q.op.some(o => o.t === 'open')) q.clad = b.pieces.find(p => p.g === q.g && p.k === 'wall' && p.osb && p.clad !== 'none')?.clad || 'siding'; }
  turnBy(b, [g], deg); const others = blocksOf(b).filter(q => q !== g).map(q => blockRect(b, q)), f = blockRect(b, g), X = [0], Z = [0]; for (const o of others) { X.push(o.x1 - f.x0, o.x0 - f.x1); Z.push(o.z1 - f.z0, o.z0 - f.z1); }
  let best = null; for (const x of X) for (const z of Z) { const m = { x0: f.x0 + x, x1: f.x1 + x, z0: f.z0 + z, z1: f.z1 + z }, d = Math.hypot(x, z); if ((!best || d < best[2]) && !others.some(o => clash(m, o, .02))) best = [x, z, d]; } if (best) moveBlock(b, g, best[0], best[1]);
}
/* A second one, touching the first on the side you choose (or further along if something is there) */
function copyBlock(b, g, side = 'right') {
  const n = JSON.parse(JSON.stringify(partsOf(b, g))), id = 'g' + uid(), f = blockRect(b, g), dir = { right: [1, 0], left: [-1, 0], front: [0, 1], back: [0, -1] }[side] || [1, 0]; for (const p of n) { p.id = uid(); p.g = id; for (const o of p.op || []) o.id = uid(); } b.pieces.push(...n); moveBlock(b, id, dir[0] * (f.x1 - f.x0), dir[1] * (f.z1 - f.z0));
  for (let i = 0; i < 40; i++) { const m = blockRect(b, id), hit = blocksOf(b).filter(q => q !== id).map(q => blockRect(b, q)).find(q => clash(m, q)); if (!hit) break; moveBlock(b, id, dir[0] > 0 ? hit.x1 - m.x0 : dir[0] < 0 ? hit.x0 - m.x1 : 0, dir[1] > 0 ? hit.z1 - m.z0 : dir[1] < 0 ? hit.z0 - m.z1 : 0); }
  b.mods[id] = b.mods[g] || 'Building'; return id;
}
/* Put a new building beside what is there, touching the last building when there is one */
function addBlock(b, spec, at) {
  const n = block(spec), gs = blocksOf(b); b.pieces.push(...n.pieces); b.mods[n.g] = n.name; const f = blockRect(b, n.g); if (at) moveBlock(b, n.g, at.x, at.z); else if (b.pieces.length > n.pieces.length) { const o = b.pieces.filter(p => p.g !== n.g), last = gs.length ? blockRect(b, gs[gs.length - 1]) : null, x = last ? last.x1 : Math.max(...o.map(p => area2(p).x1)) + 4, z = last ? (last.z0 + last.z1) / 2 : 0; moveBlock(b, n.g, x - f.x0, z - (f.z0 + f.z1) / 2); for (let i = 0; i < 40; i++) { const m = blockRect(b, n.g), hit = blocksOf(b).filter(q => q !== n.g).map(q => blockRect(b, q)).find(q => clash(m, q)); if (!hit) break; moveBlock(b, n.g, hit.x1 - m.x0, 0); } } return n.g;
}
const axis = q => { const a = area2(q), x = Math.abs(Math.cos(q.r * Math.PI / 180)) > .7; return x ? { x, c: q.z, lo: a.x0, hi: a.x1, h: (a.z1 - a.z0) / 2 } : { x, c: q.x, lo: a.z0, hi: a.z1, h: (a.x1 - a.x0) / 2 }; };
/* Pairs of outside walls from different buildings that stand against each other */
function touching(b, g) {
  const ws = b.pieces.filter(p => p.k === 'wall' && p.g && !p.pony && p.r % 90 === 0 && (p.osb || p.clad !== 'none')), out = []; for (const p of ws.filter(p => p.g === g)) for (const q of ws) { if (q.g === g || Math.abs(p.y - q.y) > .3) continue; const s = axis(p), t = axis(q), lo = Math.max(s.lo, t.lo), hi = Math.min(s.hi, t.hi); if (s.x === t.x && Math.abs(s.c - t.c) < s.h + t.h + .4 && Math.abs(s.c - t.c) > .05 && hi - lo > 3) out.push({ p, q, g: q.g, lo, hi, x: s.x }); } return out;
}
const along = (q, x, u) => { const a = q.r * Math.PI / 180; return x ? (u - q.x) * Math.cos(a) : -(u - q.z) * Math.sin(a); };
const joined = (b, t) => t.p.op.some(o => o.t === 'open' && t.q.op.some(k => { const a = t.p.r * Math.PI / 180, c = t.q.r * Math.PI / 180, u = t.x ? t.p.x + o.x * Math.cos(a) : t.p.z - o.x * Math.sin(a), v = t.x ? t.q.x + k.x * Math.cos(c) : t.q.z - k.x * Math.sin(c); return k.t === 'open' && Math.abs(u - v) < .6; }));
/* Cut a walk-through in both walls. Windows and doors that would face the other building are taken out */
function join(b, t, width = 5) {
  const mid = (t.lo + t.hi) / 2, w = clamp(width, 2.5, t.hi - t.lo - 1.2); for (const q of [t.p, t.q]) { const a = along(q, t.x, t.lo), c = along(q, t.x, t.hi), lo = Math.min(a, c), hi = Math.max(a, c); q.op = q.op.filter(o => o.x + o.w / 2 < lo || o.x - o.w / 2 > hi); q.op.push({ id: uid(), t: 'open', x: along(q, t.x, mid), w, h: Math.min(82 / 12, q.h - .75), sill: 0 }); if (t.hi - t.lo > q.l * .9) q.clad = 'none'; }
}
/* Keep things that belong together matched after any change */
function settle(b) { for (const t of tiltsOf(b)) inFrame(b, t, () => { globalThis.keepCorners?.(b); settleBlocks(b); if (!t) settleSkies(b); sizeHeaders(b, p => !p.g || tiltOf(b, p.g) === 0); }); globalThis.holdTvs?.(b); return b; }
const tiltsOf = b => [0, ...new Set(blocksOf(b).map(g => tiltOf(b, g)).filter(Boolean))]; globalThis.sizeAll = b => { for (const t of tiltsOf(b)) inFrame(b, t, () => sizeHeaders(b, p => !p.g || tiltOf(b, p.g) === 0)); return b; };
function settleBlocks(b) {
  const gs = blocksOf(b).filter(g => !tiltOf(b, g)); if (!gs.length) return; const f = Object.fromEntries(gs.map(g => [g, blockRect(b, g)]));
  for (const p of b.pieces) if (!p.g && KINDS[p.k].stage !== 'base') { const a = area2(p), g = gs.find(g => a.x0 > f[g].x0 - .7 && a.x1 < f[g].x1 + .7 && a.z0 > f[g].z0 - .7 && a.z1 < f[g].z1 + .7); if (g) p.g = g; } // rooms and fittings added inside go with it
  for (const g of gs) barnRoof(b, g);
  for (const r of b.pieces) if (gs.includes(r.g) && (r.k === 'shed' || r.k === 'gable')) {
    if (r.k === 'shed') for (const q of b.pieces) if (q.pony && !q.gam && q.g === r.g && Math.abs(q.y - r.y) < .1) { q.h = Math.max(.5, (r.w - wide(q.s)) * r.p / 12); for (const o of q.op) { o.sill = Math.min(o.sill, Math.max(.2, q.h - .9)); o.h = clamp(o.h, .2, Math.max(.2, q.h - o.sill - .3)); } }
    const a = r.r * Math.PI / 180; for (const [k, d] of [['e0', -1], ['e1', 1]]) { const u = d * (r.l / 2 + .4), x = r.x + u * Math.cos(a), z = r.z - u * Math.sin(a); r[k] = gs.some(g => g !== r.g && x > f[g].x0 && x < f[g].x1 && z > f[g].z0 && z < f[g].z1); } } // no overhang into the building next door
}
const overlaps = b => { const gs = blocksOf(b), f = gs.map(g => blockRect(b, g)), T = gs.map(g => tiltOf(b, g)); return gs.some((g, i) => gs.some((h, j) => j > i && clash(f[i], f[j], .3) && (!T[i] && !T[j] || [T[i], T[j]].every(t => inFrame(b, t, () => clash(blockRect(b, g), blockRect(b, h), .3)))))); };
if (typeof module !== 'undefined') module.exports = { tiltOf, inFrame, turnBy, spinner, turnBlocks, structureOf, turnAlone, SHAPES, arrange, tidyOpenings, BLOCKS, block, addBlock, copyBlock, turnBlock, moveBlock, blockRect, touching, join, joined, settle, blocksOf, partsOf, baseOf, overlaps };
