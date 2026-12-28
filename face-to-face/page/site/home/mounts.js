/* TV mounts: a TV can stand on the floor, bolt to a wall or hang from the ceiling. The TV leads and its mount follows.
   On the TV: mt which mount, wl the wall it is on, sw how far a swing arm is turned, hi how high it hangs above the floor.
   On the mount: on the TV it holds, sz its width, depth and height */
if (typeof module !== 'undefined') Object.assign(globalThis, require('./estimate.js'), require('./lumber.js'));
const MOUNTS = { tvflat: 'Flat on a wall', tvtilt: 'Tilts down', tvarm: 'Swing arm', tvceil: 'From the ceiling' }, isMount = p => p?.k === 'fit' && Object.hasOwn(MOUNTS, p.f);
const nameOfTv = p => p.pr?.name || p.lk || '', isTv = p => p?.k === 'fit' && (p.f === 'tv' || p.f === 'thing' && /\b(tv|television|oled|qled)\b/i.test(nameOfTv(p)) && !/stand|mount|bracket|console|cabinet|table|remote|cable|antenna/i.test(nameOfTv(p)));
const mountOf = (b, tv) => b.pieces.find(q => q.on === tv.id && isMount(q)), tvOf = (b, m) => m?.on ? b.pieces.find(q => q.id === m.on) : null;
/* A TV and its mount move as one, whichever of the two is held */
const tvPair = (b, p) => { const tv = isMount(p) ? tvOf(b, p) : p?.mt ? p : null; return tv && [tv, ...[mountOf(b, tv)].filter(Boolean)]; };
const alongOf = (q, x, z) => { const a = q.r * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return [(x - q.x) * c - (z - q.z) * s, (x - q.x) * s + (z - q.z) * c]; };
const outOf = (q, u, v) => { const a = q.r * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return [q.x + u * c + v * s, q.z - u * s + v * c]; };
const tenK = v => Math.round(v * 1e4) / 1e4 || 0; // so settling twice moves nothing
const gapFor = tv => tv.mt === 'tvflat' ? .1 : tv.mt === 'tvtilt' ? .22 : tv.sw ? Math.min(2.6, fitSize(tv)[0] / 2 * Math.sin(Math.abs(tv.sw) * Math.PI / 180) + .35) : .4;
const underTv = (b, p) => { const f = b.pieces.filter(q => ['floor', 'slab', 'crawl'].includes(q.k) && topOf(q) <= p.y + .05).filter(q => { const [u, v] = alongOf(q, p.x, p.z); return Math.abs(u) <= q.l / 2 && Math.abs(v) <= q.w / 2; }).map(topOf); return f.length ? Math.max(...f) : 0; };
const wallsBy = (b, y) => b.pieces.filter(q => (q.k === 'wall' || q.k === 'cwall') && !q.pony && q.y < y && topOf(q) > y);
function ceilingOver(b, tv, floor) {
  const f = b.pieces.filter(q => q.k === 'floor' && q.y > floor + 5).filter(q => { const [u, v] = alongOf(q, tv.x, tv.z); return Math.abs(u) <= q.l / 2 && Math.abs(v) <= q.w / 2; }).map(q => q.y); if (f.length) return Math.min(...f);
  const w = wallsBy(b, floor + 3).map(q => { const [u, v] = alongOf(q, tv.x, tv.z); return [Math.hypot(Math.max(0, Math.abs(u) - q.l / 2), v), topOf(q)]; }).sort((p, q) => p[0] - q[0]); return w.length ? w[0][1] : floor + 8;
}
/* The free spot on one side of a wall that is nearest to u. Doors, windows and other walls are in the way */
function clearOn(b, q, s, tv, u) {
  const [w, d, h] = fitSize(tv), lim = q.l / 2 - w / 2 - .1, y0 = tv.y - q.y, no = (q.op || []).filter(o => o.sill < y0 + h && o.sill + o.h > y0).map(o => [o.x - o.w / 2 - w / 2 - .1, o.x + o.w / 2 + w / 2 + .1]); if (lim < 0) return null;
  for (const t of wallsBy(b, tv.y + h / 2)) { if (t === q) continue; const e = [-1, 1].map(k => alongOf(q, ...outOf(t, k * t.l / 2, 0))), a = e[0][1] * s, c = e[1][1] * s, at = .5; if ((a - at) * (c - at) > 0) continue; const x = e[0][0] + (e[1][0] - e[0][0]) * (Math.abs(c - a) < .01 ? .5 : (at - a) / (c - a)), g = box(t)[1] / 2 + w / 2 + .08; no.push([x - g, x + g]); }
  const ok = v => Math.abs(v) <= lim + .001 && !no.some(n => v > n[0] + .001 && v < n[1] - .001), v0 = Math.max(-lim, Math.min(lim, u)); return [v0, -lim, lim, ...no.flat()].filter(ok).sort((p, r) => Math.abs(p - u) - Math.abs(r - u))[0] ?? null;
}
const sideOf = (q, v) => (q.k === 'cwall' ? q.proof || q.berm : q.osb || q.clad !== 'none') ? (v > .3 ? 1 : -1) : v >= 0 ? 1 : -1;
/* Put a TV flat to the nearest wall with room for it. It keeps its own wall unless it is being dragged. False when no wall fits */
function seatTv(b, tv, free) {
  if (!tv.mt || tv.mt === 'tvceil') return true; const [, d, h] = fitSize(tv), spots = [];
  for (const q of wallsBy(b, tv.y + h / 2)) { const [u, v] = alongOf(q, tv.x, tv.z), s = sideOf(q, v), at = clearOn(b, q, s, tv, u); if (at === null) continue; const far = Math.hypot(at - u, v); spots.push({ q, s, at, far: far - (!free && q.id === tv.wl && far < 6 ? 100 : 0) }); }
  const t = spots.sort((p, r) => p.far - r.far)[0]; if (!t || t.far > 40) { delete tv.wl; return false; } return putOn(tv, t, d);
}
function putOn(tv, { q, s, at }, d) { const face = q.r + (s > 0 ? 0 : 180), a = (face + (tv.sw || 0)) * Math.PI / 180, [x, z] = outOf(q, at, s * (box(q)[1] / 2 + .05 + gapFor(tv))); tv.x = tenK(x + Math.sin(a) * d / 2); tv.z = tenK(z + Math.cos(a) * d / 2); tv.r = ((face + (tv.sw || 0)) % 360 + 360) % 360; tv.wl = q.id; return true; }
/* Turn a mounted TV. On a swing arm or the ceiling it swings 45 degrees. Flat on a wall it can only go to the next wall round */
function turnTv(b, tv) {
  if (tv.mt === 'tvceil') { tv.r = (tv.r + 45) % 360; return 'turned'; } if (tv.mt === 'tvarm') { tv.sw = { 0: 45, 45: -45 }[tv.sw || 0] || 0; if (!tv.sw) delete tv.sw; seatTv(b, tv); return 'turned'; }
  const d = fitSize(tv)[1], s0 = tv.r, list = wallsBy(b, tv.y + 1).filter(q => q.id !== tv.wl).map(q => { const [u, v] = alongOf(q, tv.x, tv.z), s = sideOf(q, v), at = clearOn(b, q, s, tv, u), t = ((q.r + (s > 0 ? 0 : 180) - s0) % 360 + 360) % 360; return { q, s, at, t, far: at === null ? 1e9 : Math.hypot(at - u, v) }; }).filter(t => t.at !== null && t.far < 40 && t.t > 5);
  list.sort((p, q) => Math.round(p.t) - Math.round(q.t) || p.far - q.far); return list[0] ? putOn(tv, list[0], d) && 'wall' : 'stuck';
}
/* Hang a TV, or stand it back on the floor when kind is empty. False when there is no wall with room */
function hangTv(b, tv, kind) {
  const floor = underTv(b, tv), was = { ...tv }; delete tv.sw; b.pieces = b.pieces.filter(q => q.on !== tv.id || q.f === kind);
  if (!kind) { delete tv.mt; delete tv.wl; delete tv.hi; tv.y = floor; if (was.wl) { const a = (was.r - (was.sw || 0)) * Math.PI / 180, d = fitSize(tv)[1] / 2 - fitSize(was)[1] / 2 + .1; tv.x += Math.sin(a) * d; tv.z += Math.cos(a) * d; tv.r = ((was.r - (was.sw || 0)) % 360 + 360) % 360; } return true; }
  tv.mt = kind; const h = fitSize(tv)[2]; if (kind === 'tvceil') { delete tv.wl; if (was.mt !== 'tvceil') tv.y = Math.max(floor + 2, ceilingOver(b, tv, floor) - 1 - h); } else if (!was.mt || was.mt === 'tvceil') tv.y = floor + Math.max(1.5, 3.7 - h / 2);
  if (!seatTv(b, tv)) { for (const k of Object.keys(tv)) delete tv[k]; Object.assign(tv, was); return false; } holdTvs(b); return true;
}
/* Keep every mount on its TV: make the ones that are missing, drop the ones left over, and set where each one goes */
function holdTvs(b) {
  const tvs = b.pieces.filter(p => p.mt && !isMount(p)); if (!tvs.length && !b.pieces.some(isMount)) return b; for (const m of b.pieces) if (m.on && !isMount(m)) delete m.on; const got = new Map(), spare = [], gone = new Set();
  for (const m of b.pieces.filter(isMount)) { const tv = tvs.find(t => t.id === m.on && t.mt === m.f); tv && !got.has(tv) ? got.set(tv, m) : spare.push(m); }
  for (const m of spare) { const tv = tvs.filter(t => !got.has(t) && t.mt === m.f).sort((p, q) => Math.hypot(p.x - m.x, p.z - m.z) - Math.hypot(q.x - m.x, q.z - m.z))[0]; if (tv) { m.on = tv.id; got.set(tv, m); } else gone.add(m); }
  if (gone.size) b.pieces = b.pieces.filter(p => !gone.has(p));
  for (const tv of tvs) {
    seatTv(b, tv); const [w, d, h] = fitSize(tv), floor = underTv(b, tv); tv.hi = Math.max(0, tv.y - floor); let m = got.get(tv); if (!m) { m = { id: uid(), k: 'fit', f: tv.mt, l: 10, on: tv.id }; b.pieces.push(m); } if (tv.g) m.g = tv.g; else delete m.g;
    const a = tv.r * Math.PI / 180, bx = tv.x - Math.sin(a) * d / 2, bz = tv.z - Math.cos(a) * d / 2, pw = m.pr?.w / 12 || 9, ph = m.pr?.h / 12 || 9;
    if (tv.mt === 'tvceil') { const top = Math.max(tv.y + h * .5 + .8, ceilingOver(b, tv, floor)), y = tv.y + h / 2 - .4; m.sz = [Math.min(pw, 1.3, w * .7), .36, top - y]; Object.assign(m, { x: bx - Math.sin(a) * .18, z: bz - Math.cos(a) * .18, y, r: tv.r }); }
    else { const g = gapFor(tv), f = (tv.r - (tv.sw || 0)) * Math.PI / 180, mh = Math.min(ph, 1.3, h * .7); m.sz = [Math.min(pw, tv.mt === 'tvarm' ? 1.5 : 2, w * .7), g, mh]; m.sw = tv.sw || 0; Object.assign(m, { x: bx - Math.sin(f) * g / 2, z: bz - Math.cos(f) * g / 2, y: tv.y + h / 2 - mh / 2, r: ((tv.r - (tv.sw || 0)) % 360 + 360) % 360 }); }
  } return b;
}
/* Taking a mount away stands its TV back on the floor */
const dropMount = (b, m) => { const tv = tvOf(b, m); return tv ? hangTv(b, tv, null) : (b.pieces = b.pieces.filter(q => q !== m), true); };
const mountSay = (b, tv) => { const h = fitSize(tv)[2], mid = ftIn(tv.hi + h / 2); return `The middle of the screen is ${mid} above the floor. ` + (tv.mt === 'tvceil' ? 'Bolt the plate into a ceiling joist, or into blocking between two joists, never just the drywall.' : 'Bolt it into two wall studs, never just the drywall. An outlet behind the screen hides the cords.'); };
if (typeof module !== 'undefined') module.exports = { MOUNTS, isMount, isTv, mountOf, tvOf, tvPair, seatTv, turnTv, hangTv, holdTvs, dropMount, mountSay, gapFor, wallsBy, alongOf };
