/* Whole buildings as one piece: made from a short description, then moved, turned, copied and joined together.
   Every building is still real boards, so the material list stays right. Pieces of one building share p.g */
if (typeof module !== 'undefined') Object.assign(globalThis, require('./plan.js'), require('./estimate.js'), require('./lumber.js'));
// ready-made buildings. x runs left to right as you face that side from outside
const BLOCKS = {
  modern: { name: 'Modern studio', l: 20, w: 12, h: 7.5, roof: 'shed', p: 2, high: 'front', clad: 'board', cover: 'metal', col: '#4a4c4c', trim: '#1d1f20', rcol: '#26282a', open: [{ side: 'front', t: 'barn', x: 0 }, { side: 'front', t: 'window', x: -6.5, w: 2.5, h: 3.5 }, { side: 'front', t: 'window', x: 6.5, w: 2.5, h: 3.5 }], band: [{ x: -6.5, w: 2.5 }, { x: 0, w: 5.5 }, { x: 6.5, w: 2.5 }] },
  studio: { name: 'Gable studio', l: 24, w: 12, h: 8, roof: 'gable', p: 5, clad: 'board', cover: 'shingle', col: '#dcdcd4', trim: '#ffffff', rcol: '#3a3c3f', open: [{ side: 'front', t: 'door', x: 1 }, { side: 'front', t: 'window', x: -6, w: 3, h: 4 }, { side: 'front', t: 'window', x: 7, w: 3, h: 4 }, { side: 'back', t: 'window', x: 0, w: 3, h: 4 }] },
  shed: { name: 'Garden shed', l: 12, w: 8, h: 7, roof: 'gable', p: 6, clad: 'siding', cover: 'shingle', col: '#8f3b2e', trim: '#ffffff', rcol: '#4a4c50', open: [{ side: 'front', t: 'barn', x: 0, w: 5 }] },
  garage: { name: 'One-car garage', l: 24, w: 14, h: 9, roof: 'gable', p: 5, base: 'slab', clad: 'siding', cover: 'shingle', col: '#9aa0a5', trim: '#ffffff', rcol: '#3a3c3f', open: [{ side: 'left', t: 'garage', x: 0, w: 9, h: 7 }, { side: 'front', t: 'door', x: -6 }, { side: 'front', t: 'window', x: 5, w: 3, h: 3.5 }] },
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
  const hole = (p, o, d = {}) => { if (!o || !OPEN_NEW[o.t || d.t]) return; const t = o.t || d.t, D = { ...OPEN_NEW[t], ...d }, w = n(o.w, 1, Math.max(1, p.l - 1), Math.min(D.w, p.l - 1)), sill = t === 'window' ? n(o.sill, 0, p.h - .9, Math.min(D.sill, p.h - .9)) : 0, q = { id: uid(), t, w, sill, h: Math.min(n(o.h, .5, 12, D.h), p.h - sill - .35), x: clamp(n(o.x, -40, 40, 0), -p.l / 2 + w / 2 + .3, p.l / 2 - w / 2 - .3) }; if (q.h >= .3 && p.op.every(r => Math.abs(r.x - q.x) > (r.w + w) / 2 + .15)) p.op.push(q); };
  for (const o of (Array.isArray(s.open) ? s.open : []).slice(0, 24)) { const i = SIDES.indexOf(o?.side); if (i >= 0) hole(ws[i], o); }
  const top = topOf(ws[0]), roof = { y: top, p: pitch, oh: n(s.oh, 0, 3, .75), s: '2x6', cover, col: rcol, clad: look.clad, wcol: look.col, ins: done, ends: true };
  if (s.roof === 'shed') { const f = s.high !== 'back'; put('shed', { ...roof, x: 0, z: 0, l: L, w: W, r: f ? 180 : 0 }); const t = wide('2x4'), hi = put('wall', { x: 0, z: (f ? 1 : -1) * (W / 2 - t / 2), r: f ? 0 : 180, y: top, l: L, h: Math.max(.5, (W - t) * pitch / 12), s: '2x4', hd: '2x4', ins: done, dry: done ? 'one' : 'none', pony: true, pt: false, ...look }); for (const o of (Array.isArray(s.band) ? s.band : []).slice(0, 12)) hole(hi, { ...o, t: 'window' }, { w: 2.5, h: Math.max(.5, hi.h - .75), sill: .35 }); }
  else if (s.roof === 'hip') { delete roof.ends; put('hip', { ...roof, x: 0, z: 0, l: L, w: W }); } else put('gable', { ...roof, x: 0, z: 0, l: L, w: W, truss: W > 16 });
  const P = n(s.porch, 0, 14, 0); if (P >= 3) { const z = W / 2 + P / 2, fy = s.base === 'slab' ? y : (legs(L, P, z, true), base.y); if (s.base === 'slab') put('slab', { l: L, w: P, x: 0, z }); else put('floor', { l: L, w: P, x: 0, z, y: fy, s: '2x8', block: false }); const rise = P * 1.5 / 12, by = Math.max(y + 6, top - rise - .9), bw = wide('2x8'), m = Math.max(1, Math.ceil(L / 8)); for (let i = 0; i <= m; i++) put('post', { x: -L / 2 + .3 + (L - .6) * i / m, z: W / 2 + P - .3, y, h: by - bw - y, s: '4x4' }); put('beam', { l: L, x: 0, z: W / 2 + P - .3, y: by - bw, s: '2x8', n: 2 }); put('shed', { ...roof, x: 0, z, l: L, w: P, y: by, p: 1.5, oh: 0, ins: false, ends: false }); }
  for (const p of v.pieces) { p.g = g; for (const k of ['col', 'trim', 'wcol']) if (p[k] === undefined) delete p[k]; } moveBlock(v, g, at.x || 0, at.z || 0); return { g, name: String(s.name || 'Building').slice(0, 40), pieces: v.pieces };
}
const partsOf = (b, g) => b.pieces.filter(p => p.g === g), blocksOf = b => [...new Set(b.pieces.map(p => p.g).filter(Boolean))];
const baseOf = (b, g) => partsOf(b, g).filter(p => p.k === 'slab' || p.k === 'floor').sort((p, q) => q.l * q.w - p.l * p.w || p.y - q.y)[0];
/* Footprint: floors and slabs, or everything when there are none */
function blockRect(b, g) { const ps = partsOf(b, g), f = ps.filter(p => ['slab', 'floor', 'crawl'].includes(p.k)), a = (f.length ? f : ps).map(area2); return { x0: Math.min(...a.map(q => q.x0)), x1: Math.max(...a.map(q => q.x1)), z0: Math.min(...a.map(q => q.z0)), z1: Math.max(...a.map(q => q.z1)) }; }
const clash = (p, q, e = .1) => p.x0 < q.x1 - e && q.x0 < p.x1 - e && p.z0 < q.z1 - e && q.z0 < p.z1 - e;
function moveBlock(b, g, dx, dz) { for (const p of partsOf(b, g)) { p.x += dx; p.z += dz; } }
function turnBlock(b, g) { const f = blockRect(b, g), cx = (f.x0 + f.x1) / 2, cz = (f.z0 + f.z1) / 2; for (const p of partsOf(b, g)) { const dx = p.x - cx, dz = p.z - cz; p.x = cx + dz; p.z = cz - dx; if (p.k === 'room') [p.l, p.w] = [p.w, p.l]; else p.r = (p.r + 90) % 360; } }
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
function settle(b) {
  const gs = blocksOf(b); if (!gs.length) return; const f = Object.fromEntries(gs.map(g => [g, blockRect(b, g)]));
  for (const p of b.pieces) if (!p.g && KINDS[p.k].stage !== 'base') { const a = area2(p), g = gs.find(g => a.x0 > f[g].x0 - .7 && a.x1 < f[g].x1 + .7 && a.z0 > f[g].z0 - .7 && a.z1 < f[g].z1 + .7); if (g) p.g = g; } // rooms and fittings added inside go with it
  for (const r of b.pieces) if (r.g && (r.k === 'shed' || r.k === 'gable')) {
    if (r.k === 'shed') for (const q of b.pieces) if (q.pony && q.g === r.g && Math.abs(q.y - r.y) < .1) { q.h = Math.max(.5, (r.w - wide(q.s)) * r.p / 12); for (const o of q.op) { o.sill = Math.min(o.sill, Math.max(.2, q.h - .9)); o.h = clamp(o.h, .2, Math.max(.2, q.h - o.sill - .3)); } }
    const a = r.r * Math.PI / 180; for (const [k, d] of [['e0', -1], ['e1', 1]]) { const u = d * (r.l / 2 + .4), x = r.x + u * Math.cos(a), z = r.z - u * Math.sin(a); r[k] = gs.some(g => g !== r.g && x > f[g].x0 && x < f[g].x1 && z > f[g].z0 && z < f[g].z1); } } // no overhang into the building next door
}
const overlaps = b => { const gs = blocksOf(b), f = gs.map(g => blockRect(b, g)); return gs.some((g, i) => gs.some((h, j) => j > i && clash(f[i], f[j], .3))); };
if (typeof module !== 'undefined') module.exports = { BLOCKS, block, addBlock, copyBlock, turnBlock, moveBlock, blockRect, touching, join, joined, settle, blocksOf, partsOf, baseOf, overlaps };
