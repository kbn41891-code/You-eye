/* The app: state, undo, saving, the bottom sheet, the plan editor, camera control and the Claude helper. */
{
const $ = id => document.getElementById(id), esc = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const stage = $('stage'), sheet = $('sheet'), plan = $('plan'), dlg = $('dlg'), nice = s => (s = s.replace(/_/g, ' '), s[0].toUpperCase() + s.slice(1));
let d, id, tab = 'imagine', mode = 'outside', floor = 0, sel = null, planEdit = 'rooms', hist = [], fut = [], world = null, dirty = true, shut = false;
let build = 'cost', openPhase = null, calcKey = 'feet', calcVals = {}, feet = `12' 6 1/2" + 3' 4"`, prompt = '', reply = '', busy = null, photoIn = null;
const orbit = { th: .55, ph: 1.28, r: 120, x: 0, y: 8, z: 0 }, walk = { x: 0, z: 0, yaw: Math.PI, pitch: 0, y: 6 };

/* ---------- toast ---------- */
let tt; const toast = s => { $('toast').textContent = s; $('toast').hidden = false; clearTimeout(tt); tt = setTimeout(() => $('toast').hidden = true, 3200); };

/* ---------- saving: this browser first, then the person's private storage so it follows them ---------- */
let homes = {}, db = null, uidv = null, saveT, chain = Promise.resolve();
const LS = { get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } } };
function save() {
  const json = JSON.stringify(d); homes[id] = { json, name: d.name, wall: d.wallCol, roof: d.roofCol, updated: Date.now(), synced: homes[id]?.synced }; LS.set('hd.homes', homes); LS.set('hd.cur', id);
  clearTimeout(saveT); saveT = setTimeout(() => push(id), 1500);
}
function push(i) { const h = homes[i]; if (!db || !h) return; const { json, name, wall, roof, updated } = h; chain = chain.then(() => db.doc('data/users/' + uidv + '/' + i).set({ json, name, wall, roof, updated })).then(() => { if (homes[i]) { homes[i].synced = true; LS.set('hd.homes', homes); } }).catch(() => { }); }
async function connect() {
  if (!window.claude?.use) return; const [a, u] = await Promise.all([claude.use('db'), claude.use('user')]); if (!a || !u) return; uidv = await u.id(); if (!uidv) return; db = a;
  const snap = await db.collection('data/users/' + uidv).get(), there = new Set(), touched = hist.length;
  for (const s of snap.docs) { const v = s.data(); if (v.kind === 'build') continue; there.add(s.id); if (typeof v.json === 'string' && !(homes[s.id]?.updated >= v.updated)) homes[s.id] = { ...v, synced: true }; }
  if (!snap.metadata?.fromCache) for (const i in homes) if (homes[i].synced && !there.has(i) && i !== id) delete homes[i];
  LS.set('hd.homes', homes); for (const i in homes) if (!there.has(i) && (i !== id || !fresh)) push(i);
  if (!touched && homes[id] && homes[id].json !== JSON.stringify(d)) open(id); else if (!touched && fresh && there.size) open(Object.keys(homes).filter(i => i !== id).sort((p, q) => homes[q].updated - homes[p].updated)[0] || id);
}
let fresh = false;
function open(i) { if (!homes[i]) return; try { d = cleanDesign(JSON.parse(homes[i].json)); } catch { return toast('That home could not be opened'); } id = i; fresh = false; LS.set('hd.cur', id); hist = []; fut = []; sel = null; floor = 0; refresh(true); }
function start(home, name) { d = home; if (name) d.name = name; id = 'h' + uid() + uid(); hist = []; fut = []; sel = null; floor = 0; fresh = false; save(); refresh(true); }

/* ---------- changes and undo ---------- */
let lastKey, lastT = 0;
function change(fn, o = {}) {
  const now = Date.now(), was = JSON.stringify(d); fn(d); if (JSON.stringify(d) === was) return;
  if (!(o.key && o.key === lastKey && now - lastT < 900)) { hist.push(was); if (hist.length > 80) hist.shift(); } lastKey = o.key; lastT = now; fut = []; fresh = false; save(); refresh(false, o);
}
const step = (a, b) => { if (!a.length) return; b.push(JSON.stringify(d)); d = JSON.parse(a.pop()); lastKey = null; if (sel && ![...d.rooms, ...d.items].some(x => x.id === sel)) sel = null; save(); refresh(); };
$('undo').onclick = () => step(hist, fut); $('redo').onclick = () => step(fut, hist);
let need = 0;
function refresh(fit, o = {}) { // o.quiet keeps the sheet as it is while a slider moves
  floor = Math.min(floor, floorsOf(d) - 1); head(); if (!o.quiet) draw(); if (mode === 'plan') drawPlan();
  need = Math.max(need, o.light ? 1 : 2); if (fit) need = 3; dirty = true;
}
function head() { const s = stats(d); $('hname').textContent = d.name; $('hstat').textContent = `${s.beds} bed, ${s.baths} bath, ${s.sq.toLocaleString('en-US')} sq ft`; $('undo').disabled = !hist.length; $('redo').disabled = !fut.length; }

/* ---------- view modes ---------- */
function setMode(m) {
  if (m !== 'plan' && !world) { toast('This device cannot show 3D here. The plan and estimate still work.'); m = 'plan'; }
  const was = mode; mode = m; document.querySelectorAll('#modes button').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === m)); plan.toggleAttribute('hidden', m !== 'plan'); $('stick').hidden = m !== 'walk';
  if (m === 'walk' && was !== 'walk') enter(); if (m !== 'walk' && world) { world.cam.fov = 42; world.cam.updateProjectionMatrix(); if (was === 'walk' || m !== was && m !== 'plan') fitCam(); }
  if (m === 'plan') drawPlan(); pills(); world?.setView(m === 'plan' ? 'outside' : m, floor); dirty = true;
}
function pills() { const n = floorsOf(d), f = $('floors'); f.hidden = n < 2 || mode === 'outside'; f.innerHTML = Array.from({ length: n }, (_, i) => `<button data-floor="${i}" aria-pressed="${i === floor}">Floor ${i + 1}</button>`).join(''); }
$('modes').onclick = e => { const m = e.target.dataset.mode; if (m) setMode(m); };
$('floors').onclick = e => { const f = e.target.dataset.floor; if (f === undefined) return; floor = +f; sel = null; pills(); if (mode === 'walk') enter(); if (mode === 'plan') drawPlan(); else world?.setView(mode, floor); if (tab === 'rooms') draw(); dirty = true; };
function fitCam() { const h = world.home, b = h.an.b, a = world.cam.aspect, inside = mode === 'inside'; orbit.x = (b.x0 + b.x1) / 2; orbit.z = (b.z0 + b.z1) / 2; orbit.y = inside ? h.B + floor * h.LH : h.top * .42; const w = Math.hypot(b.x1 - b.x0, b.z1 - b.z0) * .5 + (inside ? 2 : 5), v = inside ? w * .8 : Math.max(h.top * .62, w * .5), t = Math.tan(21 * Math.PI / 180); orbit.r = Math.max(w / (t * a), v / t) * (inside ? .95 : 1) + (inside ? 8 : 6); orbit.ph = inside ? .62 : 1.28; orbit.th = inside ? .25 : .55; }
function enter() { // stand inside the front door, looking in
  const rs = d.rooms.filter(r => r.f === floor), an = world.home.an; world.cam.fov = 68; world.cam.updateProjectionMatrix(); if (!rs.length) return;
  if (!floor && an.front?.a && an.front.ax === 'z') { walk.x = an.front.holes.find(h => h.k === 'front').c; walk.z = an.front.p - 2.5; walk.yaw = Math.PI; }
  else { const r = rs.find(r => r.type === 'hall') || rs[0]; walk.x = r.x + r.w / 2 - (r.w > 16 ? 7 : 0); walk.z = r.z + r.d / 2 + (r.type === 'hall' ? 1.6 : 0); walk.yaw = Math.PI / 2; } walk.pitch = -.04;
}
function blocked(x, z) { return world.home.solids[floor].some(([a, b, c, e]) => x > a - .95 && x < c + .95 && z > b - .95 && z < e + .95); }
function moveWalk(dt) {
  let fx = stickV.x, fy = stickV.y; if (keys.ArrowUp || keys.w) fy = -1; if (keys.ArrowDown || keys.s) fy = 1; if (keys.a) fx = -1; if (keys.d) fx = 1; if (keys.ArrowLeft) walk.yaw += dt * 1.8; if (keys.ArrowRight) walk.yaw -= dt * 1.8;
  const v = 9 * dt, s = Math.sin(walk.yaw), c = Math.cos(walk.yaw), dx = (-fy * s - fx * c) * v, dz = (-fy * c + fx * s) * v, out = blocked(walk.x, walk.z); if (out || !blocked(walk.x + dx, walk.z)) walk.x += dx; if (out || !blocked(walk.x, walk.z + dz)) walk.z += dz;
  const g = world.home.an.floors, on = f => cell(g[f].g, Math.floor(walk.x), Math.floor(walk.z)), b = world.home.an.b; walk.x = clamp(walk.x, b.x0 - 90, b.x1 + 90); walk.z = clamp(walk.z, b.z0 - 90, b.z1 + 90); if (floor && !on(floor)) { walk.x -= dx; walk.z -= dz; }
  const sp = d.porch !== 'none' && porchSpan(d, world.home.an), porch = sp && walk.x > sp.x0 && walk.x < sp.x1 && walk.z > sp.p - 1 && walk.z < sp.p + sp.dp, ty = 5.4 + (on(floor) || porch ? d.base + floor * world.home.LH : 0); walk.y += (ty - walk.y) * Math.min(1, dt * 9);
  const cam = world.cam; cam.position.set(walk.x, walk.y, walk.z); cam.lookAt(walk.x + s * Math.cos(walk.pitch), walk.y + Math.sin(walk.pitch), walk.z + c * Math.cos(walk.pitch)); world.lamp.position.set(walk.x, walk.y + 1.5, walk.z); return fx || fy || Math.abs(ty - walk.y) > .01;
}

/* ---------- touch: one finger turns, two fingers zoom and slide, a tap picks ---------- */
const ptr = new Map(), keys = {}, stickV = { x: 0, y: 0 }; let pinch = null, moved = 0;
stage.addEventListener('pointerdown', e => { if (e.target.closest('.pill,.fullbtn,#stick') || mode === 'plan') return; stage.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); if (ptr.size === 1) moved = 0; pinch = null; });
stage.addEventListener('pointermove', e => {
  const p = ptr.get(e.pointerId); if (!p || !world) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
  if (mode === 'walk') { walk.yaw += dx * .006; walk.pitch = clamp(walk.pitch + dy * .005, -1.1, 1.1); }
  else if (ptr.size === 1) { orbit.th -= dx * .007; orbit.ph = clamp(orbit.ph - dy * .006, .06, 1.53); }
  else { const [a, b] = [...ptr.values()], now = [Math.hypot(a[0] - b[0], a[1] - b[1]), (a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; if (pinch) { orbit.r = clamp(orbit.r * pinch[0] / now[0], 14, 420); const k = orbit.r * .0016, mx = (now[1] - pinch[1]) * k, my = (now[2] - pinch[2]) * k, s = Math.sin(orbit.th), c = Math.cos(orbit.th); orbit.x = clamp(orbit.x - mx * c - my * s, -90, 90); orbit.z = clamp(orbit.z + mx * s - my * c, -90, 90); } pinch = now; }
  dirty = true;
});
const lift = e => { if (ptr.delete(e.pointerId) && e.type === 'pointerup' && moved < 8 && !ptr.size && mode !== 'plan') tap(e); pinch = null; };
stage.addEventListener('pointerup', lift); stage.addEventListener('pointercancel', lift);
stage.addEventListener('wheel', e => { if (mode === 'plan' || mode === 'walk') return; e.preventDefault(); orbit.r = clamp(orbit.r * Math.exp(e.deltaY * .001), 14, 420); dirty = true; }, { passive: false });
addEventListener('keydown', e => { if ($('app').hidden || e.target.closest?.('input,textarea,select')) return; if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? step(fut, hist) : step(hist, fut); return; } keys[e.key.length === 1 ? e.key.toLowerCase() : e.key] = true; dirty = true; if (tab === 'rooms' && sel && (e.key === 'Delete' || e.key === 'Backspace')) act('del'); }); addEventListener('keyup', e => { delete keys[e.key.length === 1 ? e.key.toLowerCase() : e.key]; }); addEventListener('blur', () => { for (const k in keys) delete keys[k]; });
const stick = $('stick'), knob = $('knob'), stickMove = e => { const r = stick.getBoundingClientRect(); let x = (e.clientX - r.left - 56) / 44, y = (e.clientY - r.top - 56) / 44; const l = Math.max(1, Math.hypot(x, y)); stickV.x = x / l; stickV.y = y / l; knob.style.transform = `translate(${stickV.x * 32}px,${stickV.y * 32}px)`; dirty = true; };
stick.onpointerdown = e => { stick.setPointerCapture(e.pointerId); stickMove(e); }; stick.onpointermove = e => { if (stick.hasPointerCapture(e.pointerId)) stickMove(e); }; stick.onpointerup = stick.onpointercancel = () => { stickV.x = stickV.y = 0; knob.style.transform = ''; };
function tap(e) {
  if (!world || mode === 'walk') return; const r = $('gl').getBoundingClientRect(), rc = new THREE.Raycaster(); rc.setFromCamera({ x: (e.clientX - r.left) / r.width * 2 - 1, y: 1 - (e.clientY - r.top) / r.height * 2 }, world.cam);
  const list = []; world.home.root.traverseVisible(o => o.isMesh && list.push(o)); const h = rc.intersectObjects(list, false)[0]; if (!h) return; const part = h.object.userData.part;
  if (mode === 'inside') { const v = cell(world.home.an.floors[floor].g, Math.floor(h.point.x), Math.floor(h.point.z)); if (v) { sel = d.rooms[v - 1].id; planEdit = 'rooms'; go('rooms', true); } return; }
  const to = { wall: 'walls', roof: 'roof', trim: 'details', door: 'details', shutter: 'details', glass: 'details', chimney: 'features', deck: 'features', pool: 'features', fence: 'features', base: 'details' }[part]; if (to) { go('outside', true); $('s-' + to)?.scrollIntoView({ block: 'start' }); }
}

/* ---------- plan editor ---------- */
let pv = null, drag = null;
const room = () => d.rooms.find(r => r.id === sel), item = () => d.items.find(r => r.id === sel);
function drawPlan() {
  const W = stage.clientWidth || 360, Hh = stage.clientHeight || 300; if (!drag || !pv) { const b = bounds(d.rooms), pad = 7, w = b.x1 - b.x0 + pad * 2, h = b.z1 - b.z0 + pad * 2 + 5, t = floorsOf(d) > 1 ? 50 : 0, k = Math.max(w / W, h / (Hh - 58 - t)); pv = { x: (b.x0 + b.x1) / 2 - W * k / 2, z: b.z0 - pad - t * k - ((Hh - 58 - t) * k - h) / 2, k }; }
  const { x, z, k } = pv, an = analyse(d), F = an.floors[floor], s = [], fs = 13 * k, X = an.b, ink = 'var(--ink)'; plan.setAttribute('viewBox', `${x} ${z} ${W * k} ${Hh * k}`);
  s.push(`<defs><pattern id="gr" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M5 0H0V5" fill="none" stroke="var(--line)" stroke-width="${k}"/></pattern></defs><rect x="${x}" y="${z}" width="${W * k}" height="${Hh * k}" fill="url(#gr)"/>`);
  if (floor) for (const r of d.rooms) if (r.f === floor - 1) s.push(`<rect x="${r.x}" y="${r.z}" width="${r.w}" height="${r.d}" fill="var(--line)" opacity=".45"/>`);
  for (const r of d.rooms) if (r.f === floor) s.push(`<rect x="${r.x}" y="${r.z}" width="${r.w}" height="${r.d}" fill="${TYPES[r.type].tint}" ${r.id === sel ? 'stroke="var(--acc)"' : ''} stroke-width="${3 * k}"/>`);
  for (const r of F.runs) { const ext = !r.a || !r.b, t = ext ? .7 : .4, L = (a, b, c, w) => r.ax === 'x' ? `<line x1="${r.p}" x2="${r.p}" y1="${a}" y2="${b}" stroke="${c}" stroke-width="${w}"/>` : `<line y1="${r.p}" y2="${r.p}" x1="${a}" x2="${b}" stroke="${c}" stroke-width="${w}"/>`; s.push(L(r.s - t / 2, r.e + t / 2, '#2f1f3d', t)); for (const h of r.holes) { const a = h.c - h.w / 2, b = h.c + h.w / 2; s.push(L(a, b, h.k === 'win' ? '#7fc4dc' : h.k === 'garage' ? '#b9b2bf' : h.k === 'front' ? '#e2562a' : '#fffaf0', h.k === 'win' ? t * .6 : t + .08)); } }
  for (const i of d.items) if (i.f === floor) { const [w, h] = footprint(i), on = i.id === sel; s.push(`<g opacity="${planEdit === 'items' ? 1 : .4}"><rect x="${i.x - w / 2}" y="${i.z - h / 2}" width="${w}" height="${h}" rx=".3" fill="${on ? '#ffd9c7' : '#ffffffc0'}" stroke="${on ? '#c63f17' : '#6b5f75'}" stroke-width="${(on ? 3 : 1.2) * k}"/>${on ? `<text x="${i.x}" y="${i.z + fs * .35}" font-size="${fs}" text-anchor="middle" fill="#221a2b" font-weight="700">${ITEMS[i.k][0]}</text>` : ''}</g>`); }
  if (planEdit === 'rooms') for (const r of d.rooms) if (r.f === floor) { const wide = r.w / k, fits = r.name.length * 6.9 < wide, cx = r.x + r.w / 2, cy = r.z + r.d / 2; if (fits || r.id === sel) s.push(`<text x="${cx}" y="${cy}" font-size="${fs}" text-anchor="middle" fill="#221a2b" font-weight="700">${esc(r.name)}</text>`); if (wide > 48 || r.id === sel) s.push(`<text x="${cx}" y="${cy + fs * 1.15}" font-size="${fs}" text-anchor="middle" fill="#221a2b">${r.w}×${r.d}</text>`); }
  const dim = (a, b, c, t, v) => v ? `<path d="M${c} ${a}V${b}M${c - .7} ${a}h1.4M${c - .7} ${b}h1.4" stroke="${ink}" stroke-width="${k}" fill="none"/><text transform="translate(${c - 4 * k} ${(a + b) / 2}) rotate(-90)" font-size="${fs}" text-anchor="middle" fill="${ink}">${t}</text>` : `<path d="M${a} ${c}H${b}M${a} ${c - .7}v1.4M${b} ${c - .7}v1.4" stroke="${ink}" stroke-width="${k}" fill="none"/><text x="${(a + b) / 2}" y="${c - 4 * k}" font-size="${fs}" text-anchor="middle" fill="${ink}">${t}</text>`;
  s.push(dim(X.x0, X.x1, X.z0 - 2.5, X.x1 - X.x0 + ' ft'), dim(X.z0, X.z1, X.x0 - 2.5, X.z1 - X.z0 + ' ft', 1), `<text x="${(X.x0 + X.x1) / 2}" y="${X.z1 + 2 + fs}" font-size="${fs}" text-anchor="middle" fill="${ink}">Front, street side</text>`);
  const r = room(); if (r && planEdit === 'rooms' && r.f === floor) for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) s.push(`<circle cx="${r.x + a * r.w}" cy="${r.z + b * r.d}" r="${9 * k}" fill="#fff" stroke="#c63f17" stroke-width="${3 * k}"/>`);
  plan.innerHTML = s.join('');
}
const planAt = e => { const r = plan.getBoundingClientRect(); return [pv.x + (e.clientX - r.left) * pv.k, pv.z + (e.clientY - r.top) * pv.k]; };
plan.addEventListener('pointerdown', e => {
  if (drag) return; plan.setPointerCapture(e.pointerId); const [x, z] = planAt(e), was = JSON.stringify(d); let r = room();
  if (planEdit === 'rooms') {
    if (r && r.f === floor) { const c = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([a, b]) => [Math.hypot(r.x + a * r.w - x, r.z + b * r.d - z), a, b]).sort((p, q) => p[0] - q[0])[0]; if (c[0] < Math.min(24 * pv.k, Math.max(9 * pv.k, Math.min(r.w, r.d) * .45))) { drag = { t: 'size', a: c[1], b: c[2], x, z, o: { ...r }, was }; return; } }
    const v = cell(gridOf(d.rooms, floor), Math.floor(x), Math.floor(z)); r = v ? d.rooms[v - 1] : null; sel = r?.id || null; if (r) drag = { t: 'room', x, z, o: { ...r }, was, items: d.items.filter(i => inRoom(i, r)).map(i => [i, i.x, i.z]) };
  } else { const m = 6 * pv.k, i = d.items.filter(i => i.f === floor).reverse().sort((p, q) => { const a = footprint(p), b = footprint(q); return a[0] * a[1] - b[0] * b[1]; }).find(i => { const [w, h] = footprint(i); return Math.abs(i.x - x) < w / 2 + m && Math.abs(i.z - z) < h / 2 + m; }); sel = i?.id || null; if (i) drag = { t: 'item', x, z, o: { ...i }, was }; }
  drawPlan(); draw();
});
plan.addEventListener('pointermove', e => {
  if (!drag) return; const [x, z] = planAt(e), dx = x - drag.x, dz = z - drag.z, o = drag.o; if (Math.hypot(dx, dz) < 5 * pv.k && !drag.on) return; drag.on = true;
  if (drag.t === 'item') { const i = item(), [w, h] = footprint(i); i.x = Math.round((o.x + dx) * 4) / 4; i.z = Math.round((o.z + dz) * 4) / 4; const r = d.rooms.find(r => inRoom(i, r)); if (r) { i.x = clamp(i.x, r.x + Math.min(w, r.w) / 2 + .3, r.x + r.w - Math.min(w, r.w) / 2 - .3); i.z = clamp(i.z, r.z + Math.min(h, r.d) / 2 + .3, r.z + r.d - Math.min(h, r.d) / 2 - .3); } return drawPlan(); }
  const r = room(), oth = d.rooms.filter(q => q !== r && Math.abs(q.f - r.f) < 2), xs = oth.flatMap(q => [q.x, q.x + q.w]), zs = oth.flatMap(q => [q.z, q.z + q.d]), snap = (v, a) => { v = Math.round(v); const n = a.slice().sort((p, q) => Math.abs(p - v) - Math.abs(q - v))[0]; return n !== undefined && Math.abs(n - v) <= 1 ? n : v; };
  if (drag.t === 'room') { let nx = snap(o.x + dx, xs), nz = snap(o.z + dz, zs); if (nx === Math.round(o.x + dx)) nx = snap(o.x + dx + r.w, xs) - r.w; if (nz === Math.round(o.z + dz)) nz = snap(o.z + dz + r.d, zs) - r.d; r.x = clamp(nx, -80, 80 - r.w); r.z = clamp(nz, -80, 80 - r.d); for (const [i, a, b] of drag.items) { i.x = a + r.x - o.x; i.z = b + r.z - o.z; } }
  else { if (drag.a) r.w = clamp(snap(o.x + o.w + dx, xs) - r.x, 4, 60); else { const v = clamp(snap(o.x + dx, xs), o.x + o.w - 60, o.x + o.w - 4); r.x = v; r.w = o.x + o.w - v; } if (drag.b) r.d = clamp(snap(o.z + o.d + dz, zs) - r.z, 4, 60); else { const v = clamp(snap(o.z + dz, zs), o.z + o.d - 60, o.z + o.d - 4); r.z = v; r.d = o.z + o.d - v; } }
  drawPlan();
});
const drop = e => { if (!drag) return; const g = drag; drag = null; if (!g.on) return; if (e.type === 'pointercancel') { d = JSON.parse(g.was); return refresh(); } if (g.t === 'size') for (const i of d.items) if (inRoom(i, g.o)) keepIn(i, room()); const now = d; d = JSON.parse(g.was); change(() => { d = now; }); };
plan.addEventListener('pointerup', drop); plan.addEventListener('pointercancel', drop);
function keepIn(i, r) { const [w, h] = footprint(i); i.x = clamp(i.x, r.x + Math.min(w, r.w) / 2, r.x + r.w - Math.min(w, r.w) / 2); i.z = clamp(i.z, r.z + Math.min(h, r.d) / 2, r.z + r.d - Math.min(h, r.d) / 2); }
function checks() {
  const an = analyse(d), out = []; an.floors.forEach(({ g, runs }, f) => {
    d.rooms.forEach((r, i) => { if (r.f !== f) return; let own = 0, air = 0; const lo = an.floors[f - 1]?.g; for (let z = r.z; z < r.z + r.d; z++) for (let x = r.x; x < r.x + r.w; x++) { if (cell(g, x, z) === i + 1) { own++; if (lo && !cell(lo, x, z)) air++; } } if (own < r.w * r.d) out.push(`${r.name} overlaps another room.`); if (air > r.w * r.d * .12) out.push(`${r.name} hangs past the floor below. It would need extra support.`); if (own && r.type === 'bedroom' && !runs.some(w => (w.a === i + 1 || w.b === i + 1) && w.holes.some(h => h.k === 'win' || h.k === 'slide'))) out.push(`${r.name} has no window. Bedrooms normally need one as an escape route.`); });
    const ids = d.rooms.map((r, i) => r.f === f ? i + 1 : 0).filter(Boolean), seen = new Set(ids.slice(0, 1)); for (let n = 0; n < ids.length; n++) for (const r of runs) if (r.a && r.b && r.holes.length && (seen.has(r.a) || seen.has(r.b))) { seen.add(r.a); seen.add(r.b); } for (const i of ids) if (!seen.has(i)) out.push(`${d.rooms[i - 1].name} has no door to the rest of floor ${f + 1}.`);
  }); return out;
}

/* ---------- sheet building blocks ---------- */
const ICON = { imagine: 'M5 19 15 9M14 4v3M18.500 5.500l-2 2M20 10h-3M9 4l.8 2.200L12 7l-2.200.8L9 10l-.8-2.200L6 7l2.200-.8z', style: 'M4 11 12 4l8 7M6 10v10h12V10M10 20v-5h4v5', outside: 'M4 5h13v5H4zM17 7h3v5h-8v3M10.500 15h3v5h-3z', rooms: 'M4 4h16v16H4zM4 12h7M11 4v4M11 12v8M15 12h5', scene: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2.500M12 19.500V22M2 12h2.500M19.500 12H22M5 5l1.700 1.700M17.300 17.300 19 19M19 5l-1.700 1.700M6.700 17.300 5 19', build: 'M6 3h12v18H6zM9 6.500h6v3H9zM9 13h.01M12 13h.01M15 13h.01M9 17h.01M12 17h.01M15 17h.01' };
const TABS = { imagine: 'Imagine', style: 'Style', outside: 'Outside', rooms: 'Rooms', scene: 'Scene', build: 'Cost' };
$('tabs').innerHTML = Object.keys(TABS).map(k => `<button role="tab" data-tab="${k}"><svg class="i" viewBox="0 0 24 24"><path d="${ICON[k]}"/></svg>${TABS[k]}</button>`).join('');
$('tabs').onclick = e => { const t = e.target.closest('button')?.dataset.tab; if (t) t === tab && !shut && innerWidth < 860 ? (shut = true, draw()) : go(t); };
function go(t, stay) { const same = t === tab; tab = t; shut = false; if (!stay) { if (t === 'rooms' && mode === 'outside') setMode('plan'); else if (['style', 'outside', 'scene'].includes(t) && mode !== 'outside') setMode('outside'); else if (t === 'build' && mode === 'walk') setMode('outside'); } draw(); if (!same) sheet.scrollTop = 0; }
const NAMES = { siding: 'Lap siding', board: 'Vertical board', log: 'Logs', plain: 'Smooth', glasswall: 'Glass wall', wide: 'Wide', aframe: 'A-frame', L: 'L shape', U: 'U shape', full: 'Full width', entry: 'Over the door', grand: 'Grand columns', none: 'None', mars: 'Mars', grass: 'Living grass' };
const label = v => NAMES[v] || nice(v);
const picks = (key, vals = PICK[key], cur = d[key]) => `<div class="side">${vals.map(v => `<button class="chip" data-set="${key}" data-v="${v}" aria-pressed="${cur === v}">${label(v)}</button>`).join('')}</div>`;
const SW = { wallCol: ['#f7f5ef', '#e3d3b4', '#a9d3da', '#6f7f5f', '#a4553f', '#96291f', '#22344f', '#4b4e55'], roofCol: ['#33373c', '#4b4e55', '#5a4636', '#b8562f', '#3f5a48', '#77797c', '#dfe5e6', '#96291f'], trim: ['#ffffff', '#efe3c8', '#26282b', '#40291b', '#6b4427', '#7d786e'], door: ['#a33a2a', '#1f2c3d', '#d9822b', '#3f7a5a', '#2a8c8c', '#5b3820', '#f0cf6a', '#22252a'], paint: ['#f7f7f5', '#f3eee4', '#eed2b0', '#d9c6cf', '#cfe0d6', '#c9d8e6', '#c9c2b4', '#4a5560'], accent: ['#c4553a', '#d9822b', '#2c6f8f', '#4f6b57', '#8d2f4c', '#b08a3e', '#2a8c8c', '#22252a'], wood: ['#c9a77a', '#b58a5e', '#9c6b43', '#7a4a28', '#4a2c18', '#d9d2c6'], fabric: ['#8896a3', '#6d7278', '#d8cfc0', '#3f7f7a', '#5f4a78', '#7fa08a', '#b0543a', '#2f3e4e'] };
SW.wallCol2 = SW.wallCol; SW.shutterCol = SW.door;
const colors = (key, cur = d[key], attr = 'data-set') => `<div class="side">${(SW[key.split('.').pop()] || SW.paint).map(c => `<button class="sw" style="background:${c}" ${attr}="${key}" data-v="${c}" aria-pressed="${cur === c}" aria-label="Colour ${c}"></button>`).join('')}<label class="sw any" title="Any colour"><input type="color" id="c-${key.replace('.', '-')}" data-color="${key}" value="${cur}" aria-label="Any colour"></label></div>`;
const FEET = v => v + ' ft', SHOW = { pitch: v => Math.round(v * 12) + ' in 12', overhang: FEET, height: FEET, base: FEET, time: v => { const m = Math.round(v * 60) % 1440, h = Math.floor(m / 60); return (h % 12 || 12) + ':' + String(m % 60).padStart(2, '0') + (h < 12 ? ' am' : ' pm'); }, region: v => v + '%', profit: v => v + '%', contingency: v => v + '%', tax: v => v + '%', soft: v => v + '%' };
const slider = (key, text, lo, hi, st, cur = d[key], est) => `<label class="num">${text}<output id="o-${key}">${(SHOW[key] || String)(cur)}</output><input type="range" id="r-${key}" ${est ? 'data-est' : 'data-num'}="${key}" min="${lo}" max="${hi}" step="${st}" value="${cur}"></label>`;
const flag = (key, text) => `<button class="chip" data-flag="${key}" aria-pressed="${d[key]}">${text}</button>`;

const VIEWS = {
  imagine: () => `<h2>What are you imagining?</h2><form id="ask"><textarea id="prompt" rows="3" maxlength="1500" placeholder="A two-story brick home with a turret, 4 bedrooms, a big kitchen and a pool, in the snow">${esc(prompt)}</textarea><div class="row" style="margin-top:10px"><button class="go" id="send" ${busy ? 'disabled' : ''}>${busy ? 'Designing…' : 'Design it'}</button>${busy ? '<button type="button" class="chip" data-act="stop">Stop</button>' : `<label class="chip" style="display:grid;place-items:center;cursor:pointer" ${canSee ? '' : 'hidden'}>${photoIn ? 'Photo added' : 'Copy a photo'}<input type="file" id="file" accept="image/*" style="position:absolute;opacity:0;width:1px;height:1px"></label><button type="button" class="chip" data-act="random">Surprise me</button>`}</div></form>${reply ? `<div class="say" role="status">${esc(reply)}</div>` : ''}<h3>Try asking for</h3><div class="row">${['Make it feel like a fairy tale', 'Add two more bedrooms', 'A glass home on a lake at sunset', 'Cut the cost', 'A treehouse village with rope bridges'].map(t => `<button class="chip" data-idea="${esc(t)}">${t}</button>`).join('')}</div>`,
  style: () => `<h2>Pick a style</h2><p class="soft">Your rooms stay as they are. Undo brings the old look back.</p><div class="styles">${Object.entries(STYLES).map(([k, s]) => `<button data-style="${k}" aria-pressed="${d.style === k}"><i id="t-${k}" ${thumbs[k] ? `style="background-image:url(${thumbs[k]})"` : ''}></i>${s.label}</button>`).join('')}</div>`,
  outside: () => `<h3 id="s-walls">Walls</h3>${picks('wallMat')}${colors('wallCol')}<h3>Upper walls and gables</h3>${picks('wallMat2', PICK.wallMat, d.wallMat2)}${colors('wallCol2')}
    <h3 id="s-roof">Roof</h3>${picks('roof')}<h3>Roof covering</h3>${picks('roofMat')}${colors('roofCol')}${slider('pitch', 'Slope', .1, 1.8, .05)}${slider('overhang', 'Overhang', 0, 6, .5)}
    <h3 id="s-details">Windows</h3>${picks('window')}<h3>Front door</h3>${colors('door')}<h3>Trim</h3>${colors('trim')}${d.shutters ? `<h3>Shutters</h3>${colors('shutterCol')}` : ''}${slider('height', 'Ceiling height', 8, 16, .5)}${slider('base', 'Raised off the ground', 0, 10, .5)}
    <h3 id="s-features">Porch</h3>${picks('porch')}<h3>Columns</h3>${picks('columns')}<h3>Features</h3><div class="row">${[['shutters', 'Shutters'], ['timber', 'Timber framing'], ['chimney', 'Chimney'], ['balcony', 'Balcony'], ['deck', 'Back deck'], ['pool', 'Pool'], ['garden', 'Flower beds'], ['path', 'Path'], ['fence', 'Fence'], ['solar', 'Solar panels']].map(f => flag(...f)).join('')}</div>${d.balcony && floorsOf(d) < 2 ? '<p class="soft" style="margin-top:8px">The balcony appears once the home has a second floor.</p>' : ''}${slider('towers', 'Towers', 0, 4, 1)}`,
  rooms() {
    const r = planEdit === 'rooms' && room(), it = planEdit === 'items' && item(), top = `<div class="row" style="margin-bottom:14px"><button class="chip" data-edit="rooms" aria-pressed="${planEdit === 'rooms'}">Rooms</button><button class="chip" data-edit="items" aria-pressed="${planEdit === 'items'}">Furniture</button></div>`;
    if (r) return top + `<label class="soft" for="rname">Room name</label><input id="rname" type="text" maxlength="24" value="${esc(r.name)}" data-room="name"><div class="fields" style="margin-top:10px"><label>Width, ft<input id="rw" type="number" inputmode="numeric" min="4" max="60" value="${r.w}" data-room="w"></label><label>Depth, ft<input id="rd" type="number" inputmode="numeric" min="4" max="60" value="${r.d}" data-room="d"></label></div><div class="row" style="margin-top:12px"><button class="chip" data-act="furnish">Furnish again</button><button class="chip" data-act="turn">Turn</button><button class="chip" data-act="copy">Copy</button><button class="chip warn" data-act="del">Delete</button></div><h3>Used as</h3><div class="side">${Object.entries(TYPES).map(([k, t]) => `<button class="chip" data-roomset="type" data-v="${k}" aria-pressed="${r.type === k}">${t.label}</button>`).join('')}</div><h3>Wall paint</h3>${colors('room.paint', r.paint || d.paint, 'data-roomcol')}<h3>Floor</h3><div class="side">${PICK.floorMat.map(k => `<button class="chip" data-roomset="floorMat" data-v="${k}" aria-pressed="${r.floorMat === k}">${label(k)}</button>`).join('')}</div>`;
    if (it) return top + `<h2>${ITEMS[it.k][0]}</h2><div class="row"><button class="chip" data-act="turn">Turn</button><button class="chip" data-act="copy">Copy</button><button class="chip warn" data-act="del">Delete</button></div>`;
    if (planEdit === 'items') return top + `<p class="soft">Tap a piece on the plan to move or turn it. Pick one below to add it to floor ${floor + 1}.</p><div class="row">${Object.entries(ITEMS).map(([k, i]) => `<button class="chip" data-additem="${k}">${i[0]}</button>`).join('')}</div><h3>Every room</h3><button class="chip" data-act="furnishall">Furnish the whole home again</button>`;
    const w = checks(), s = stats(d); return top + `<p class="soft">Tap a room to change it. Drag to move it, or drag a corner to resize.</p>${w.length ? `<p class="warn">${w.slice(0, 4).map(esc).join('<br>')}</p>` : ''}<h3>Add a room to floor ${floor + 1}</h3><div class="row">${Object.entries(TYPES).map(([k, t]) => `<button class="chip" data-addroom="${k}">${t.label}</button>`).join('')}</div>
      <h3>Start a new layout</h3><div class="fields">${[['nb', 'Bedrooms', s.beds || 1, 1, 8], ['na', 'Bathrooms', s.baths || 1, 1, 6], ['nf', 'Floors', s.floors, 1, 4]].map(([i, l, v, a, b]) => `<label>${l}<select id="${i}">${Array.from({ length: b - a + 1 }, (_, n) => `<option ${n + a === v ? 'selected' : ''}>${n + a}</option>`).join('')}</select></label>`).join('')}<label>Shape<select id="ns">${PICK.shape.map(v => `<option value="${v}" ${d.shape === v ? 'selected' : ''}>${label(v)}</option>`).join('')}</select></label></div><div class="row" style="margin-top:10px"><button class="chip" data-toggle="garage" aria-pressed="${wantGarage}">Garage</button><button class="go" data-act="relayout">Make this layout</button></div>
      <h3>Interior style</h3><p class="soft">Wall paint</p>${colors('paint')}<p class="soft">Floors</p>${picks('floorMat')}<p class="soft">Accent</p>${colors('accent')}<p class="soft">Wood</p>${colors('wood')}<p class="soft">Fabric</p>${colors('fabric')}`;
  },
  scene: () => `<h3>Where is it?</h3>${picks('place')}${slider('time', 'Time of day', 0, 24, .25)}<div class="row">${[['Sunrise', 6.75], ['Midday', 12], ['Sunset', 17.75], ['Night', 21.5]].map(([l, t]) => `<button class="chip" data-time="${t}" aria-pressed="${d.time === t}">${l}</button>`).join('')}</div>${slider('trees', d.place === 'mars' ? 'Rocks' : 'Trees', 0, 40, 1)}${d.extras.length ? `<h3>Special things Claude built</h3>${d.extras.map((g, i) => `<div class="home"><span style="flex:1;padding:12px 0">${esc(g.name)}</span><button class="chip warn" data-rmextra="${i}">Remove</button></div>`).join('')}` : ''}`,
  build() {
    const top = `<div class="side" style="margin-bottom:12px">${[['cost', 'Cost'], ['materials', 'Materials'], ['time', 'Timeline'], ['calc', 'Calculators']].map(([k, l]) => `<button class="chip" data-build="${k}" aria-pressed="${build === k}">${l}</button>`).join('')}</div>`; if (build === 'calc') return top + calcView();
    const e = estimate(d), big = Math.max(...Object.values(e.phase).map(p => p.total)), E = d.est;
    if (build === 'cost') return top + `<div class="sum"><b>${money(e.total)}</b><span class="soft">about ${money(e.total / Math.max(1, e.m.cond))} per sq ft, land not included</span></div><div class="bars">${Object.entries(PHASES).filter(([k]) => e.phase[k]).map(([k, l]) => { const p = e.phase[k]; return `<button data-phase="${k}"><span>${l}</span><b>${money(p.total)}</b><u><i style="width:${p.M / big * 100}%"></i><em style="width:${p.L / big * 100}%"></em></u></button>`; }).join('')}</div><p class="soft key"><i style="background:var(--acc)"></i>Materials&ensp; <i style="background:light-dark(#2f1f3d,#b99acf)"></i>Labour</p>
      ${[['Materials', e.M], ['Labour', e.L], ['Sales tax on materials', e.tax], ['Design, permits and fees', e.soft], ['Builder overhead and profit', e.profit], ['Contingency', e.contingency]].map(([a, b]) => `<div class="line"><span>${a}</span><span>${money(b)}</span></div>`).join('')}
      <h3>Finish level</h3><div class="row">${['basic', 'standard', 'premium'].map(q => `<button class="chip" data-quality="${q}" aria-pressed="${E.quality === q}">${nice(q)}</button>`).join('')}</div>${slider('region', 'Local prices, 100% is the US average', 50, 250, 5, E.region, 1)}${slider('tax', 'Sales tax', 0, 20, .25, E.tax, 1)}${slider('soft', 'Design, permits and fees', 0, 30, 1, E.soft, 1)}${slider('profit', 'Builder overhead and profit', 0, 50, 1, E.profit, 1)}${slider('contingency', 'Contingency', 0, 50, 1, E.contingency, 1)}
      <h3>Work you will do yourself</h3><p class="soft">Takes the labour cost out.</p><div class="row">${Object.entries(PHASES).filter(([k]) => e.phase[k]).map(([k, l]) => `<button class="chip" data-diy="${k}" aria-pressed="${!!E.diy[k]}">${l}</button>`).join('')}</div><p class="soft" style="margin-top:16px">Prices are round US planning figures, not quotes. Tap any item under Materials to use your own. ${d.extras.length ? 'Special things Claude built are not priced. ' : ''}Beam sizes, foundations and code checks need a local engineer or building department.</p>`;
    if (build === 'materials') return top + `<div class="row"><button class="go" data-act="csv">Save the list</button><button class="chip" data-act="copylist">Copy</button></div><p class="soft" style="margin-top:10px">Tap an item to set your own price. Waste is already added to sheets, cladding, roofing and flooring.</p>${Object.entries(PHASES).filter(([k]) => e.phase[k]).map(([k, l]) => `<h3 id="p-${k}">${l}</h3>${e.lines.filter(x => x.ph === k).map(x => `<button class="line" data-price="${x.pk}"><b>${esc(x.label)}</b><span>${money(x.total)}</span><span class="soft">${(x.qty.toLocaleString('en-US') + ' ' + unitName(x)).trim()}, ${x.own ? 'your price' : '$' + f2(x.mat) + ' material + $' + f2(x.lab) + ' labour'}</span></button>`).join('')}`).join('')}<h3>Measurements used</h3>${[['Living space', f1(e.m.cond) + ' sq ft'], ['Garage', f1(e.m.garage) + ' sq ft'], ['Ground floor footprint', f1(e.m.footprint) + ' sq ft'], ['Outside walls', f1(e.m.ext) + ' ft long'], ['Inside walls', f1(e.m.inner) + ' ft long'], ['Wall finish area, openings removed', f1(e.m.siding) + ' sq ft'], ['Roof surface', f1(e.m.roof) + ' sq ft'], ['Drywall surface', f1(e.m.drywall) + ' sq ft'], ['Glass', f1(e.m.glass) + ' sq ft']].map(([a, b]) => `<div class="line"><span>${a}</span><span>${b}</span></div>`).join('')}`;
    const t = timeline(e); return top + `<div class="sum"><b>${t.weeks} weeks</b><span class="soft">about ${f1(t.weeks / 4.345)} months of building</span></div><div class="gantt" style="margin-top:12px">${t.rows.map(r => `<div><span>${r.label}</span><b>${r.weeks} ${r.weeks === 1 ? 'week' : 'weeks'}</b><u><i style="left:${r.start / t.weeks * 100}%;width:${r.weeks / t.weeks * 100}%"></i></u></div>`).join('')}</div><p class="soft" style="margin-top:12px">Based on one crew per trade, with time for inspections and gaps between trades. Design and permits come first and often take a few months more.</p>`;
  },
};
const unitName = x => x.qty === 1 || !['each', 'sheet', 'job', 'square', 'gallon', 'ton'].includes(x.unit) ? (x.unit === 'each' ? '' : x.unit) : x.unit === 'each' ? '' : x.unit + 's';
function calcView() {
  const c = CALCS[calcKey], list = `<div class="side" style="margin-bottom:12px"><button class="chip" data-calc="feet" aria-pressed="${calcKey === 'feet'}">Feet and inches</button>${Object.entries(CALCS).map(([k, v]) => `<button class="chip" data-calc="${k}" aria-pressed="${calcKey === k}">${v[0]}</button>`).join('')}</div>`;
  if (!c) return list + `<input id="feet" type="text" inputmode="none" autocomplete="off" aria-label="Calculation" value="${esc(feet)}" style="font-size:22px;font-weight:600"><div class="out" id="out" role="status">${feetOut()}</div><div class="keys">${['7', '8', '9', '÷', '⌫', '4', '5', '6', '×', 'C', '1', '2', '3', '−', '(', '0', '.', '/', '+', ')', "'", '"', 'space', '√', 'm'].map(k => `<button data-key="${esc(k)}" aria-label="${{ '⌫': 'Delete', C: 'Clear', "'": 'feet', '"': 'inches' }[k] || k}">${k === "'" ? 'ft' : k === '"' ? 'in' : k === 'C' ? 'Clear' : k}</button>`).join('')}</div><p class="soft" style="margin-top:10px">Multiply two lengths for area, three for volume. For 6½ inches enter 6, space, 1/2, in.</p>`;
  const v = calcVals[calcKey] || (calcVals[calcKey] = Object.fromEntries(c[1].map(f => [f[0], f[2]]))); return list + `<div class="fields">${c[1].map(f => `<label>${f[1]}${f[3] ? ', ' + f[3] : ''}<input id="k-${f[0]}" type="number" inputmode="decimal" step="any" min="0" data-field="${f[0]}" value="${v[f[0]]}"></label>`).join('')}</div><div class="out" id="out" role="status">${calcOut()}</div>`;
}
const outRows = r => r.map(([a, b]) => `<div><b>${esc(a)}</b><span>${esc(b)}</span></div>`).join('');
function feetOut() { try { return outRows(describe(calc(feet))); } catch (e) { return `<p class="soft">${esc(feet.trim() ? e.message : 'Enter a measurement')}</p>`; } }
function calcOut() { const r = CALCS[calcKey][2](calcVals[calcKey]); return r.some(x => /NaN|∞|Infinity/.test(x[0])) ? '<p class="soft">Fill in every box with a number above 0.</p>' : outRows(r); }
let wantGarage = false, canSee = false;
function draw() {
  document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.tab === tab)); sheet.classList.toggle('shut', shut && innerWidth < 860); sheet.classList.toggle('tall', tab === 'build');
  const y = sheet.scrollTop, sc = [...sheet.querySelectorAll('.side')].map(e => e.scrollLeft), v = sheet.dataset.v, now = tab + build + calcKey + planEdit + (sel || ''); const fid = document.activeElement?.closest?.('#sheet') && document.activeElement.id; sheet.innerHTML = VIEWS[tab](); if (v === now) { sheet.scrollTop = y; [...sheet.querySelectorAll('.side')].forEach((e, i) => e.scrollLeft = sc[i] || 0); if (fid) $(fid)?.focus({ preventScroll: true }); } sheet.dataset.v = now;
  if (tab === 'style') makeThumbs();
}

/* ---------- sheet events ---------- */
sheet.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; const s = b.dataset, v = s.v;
  if (s.set) change(() => { d[s.set] = v; if (s.set === 'roof') { if (v === 'aframe') d.pitch = Math.max(1.4, d.pitch); else if (d.pitch > 1.35) d.pitch = .7; if (v === 'battlement') d.overhang = 0; } });
  else if (s.flag) change(() => { d[s.flag] = !d[s.flag]; });
  else if (s.time) change(() => { d.time = +s.time; }, { light: true });
  else if (s.style) change(() => { const { label: l, shape, ...x } = STYLES[s.style], keep = { rooms: d.rooms, items: d.items, extras: d.extras, est: d.est, shape: d.shape, name: d.name }; if (Object.values(STYLES).some(q => q.label + ' home' === d.name)) keep.name = l + ' home'; d = { ...BASE, ...x, ...keep, style: s.style }; });
  else if (s.idea) { prompt = s.idea; ask(); }
  else if (s.edit) { planEdit = s.edit; sel = null; if (mode !== 'plan') setMode('plan'); drawPlan(); draw(); }
  else if (s.roomset) change(() => { const r = room(), old = TYPES[r.type].label; r[s.roomset] = v; if (s.roomset === 'type') { if (r.name.startsWith(old)) r.name = TYPES[v].label; refurnish(r); } });
  else if (s.roomcol) change(() => { room().paint = v; });
  else if (s.addroom) addRoom(s.addroom);
  else if (s.additem) change(() => { const b0 = d.rooms.filter(r => r.f === floor).sort((p, q) => q.w * q.d - p.w * p.d)[0]; if (!b0) return; const i = { id: uid(), k: s.additem, f: floor, x: b0.x + b0.w / 2, z: b0.z + b0.d / 2, r: 0 }; d.items.push(i); sel = i.id; if (mode !== 'plan') setMode('plan'); });
  else if (s.toggle) { wantGarage = !wantGarage; b.setAttribute('aria-pressed', wantGarage); }
  else if (s.rmextra) change(() => { d.extras.splice(+s.rmextra, 1); });
  else if (s.build) { build = s.build; draw(); sheet.scrollTop = 0; } else if (s.phase) { build = 'materials'; draw(); $('p-' + s.phase).scrollIntoView(); }
  else if (s.quality) change(() => { d.est.quality = s.quality; }, { light: true }); else if (s.diy) change(() => { d.est.diy[s.diy] ? delete d.est.diy[s.diy] : d.est.diy[s.diy] = true; }, { light: true });
  else if (s.price) priceBox(s.price); else if (s.calc) { calcKey = s.calc; draw(); }
  else if (s.key) { const k = s.key; feet = k === 'C' ? '' : k === '⌫' ? feet.slice(0, -1) : feet + (k === 'space' ? ' ' : /[÷×−+]/.test(k) ? ' ' + k + ' ' : k); $('feet').value = feet; $('out').innerHTML = feetOut(); }
  else if (s.act) act(s.act);
});
sheet.addEventListener('input', e => {
  const t = e.target, s = t.dataset;
  if (s.num) { const v = +t.value; $('o-' + s.num).textContent = (SHOW[s.num] || String)(v); change(() => { d[s.num] = v; }, { key: s.num, quiet: true, light: s.num === 'time' }); }
  else if (s.est) { const v = +t.value; $('o-' + s.est).textContent = v + '%'; change(() => { d.est[s.est] = v; }, { key: s.est, quiet: true, light: true }); const b = sheet.querySelector('.sum b'); if (b) b.textContent = money(estimate(d).total); }
  else if (s.color) change(() => { if (s.color === 'room.paint') room().paint = t.value; else d[s.color] = t.value; }, { key: s.color, quiet: true });
  else if (s.field) { calcVals[calcKey][s.field] = t.value === '' ? NaN : +t.value; $('out').innerHTML = calcOut(); }
  else if (t.id === 'feet') { feet = t.value; $('out').innerHTML = feetOut(); } else if (t.id === 'prompt') prompt = t.value;
});
sheet.addEventListener('change', e => {
  const t = e.target, s = t.dataset; if (s.est || s.num || s.color) return draw(); if (t.id === 'file') { photoIn = t.files[0] || null; if (photoIn && !prompt.trim()) prompt = 'Design a home that looks like this photo'; return draw(); }
  if (s.room) change(() => { const r = room(), old = { ...r }; if (s.room === 'name') r.name = t.value.trim().slice(0, 24) || r.name; else { const v = Math.round(+t.value); if (v) r[s.room] = clamp(v, 4, 60); for (const i of d.items) if (inRoom(i, old)) keepIn(i, r); } });
});
sheet.addEventListener('submit', e => { e.preventDefault(); ask(); });
function refurnish(r) { d.items = d.items.filter(i => !inRoom(i, r)); d.items.push(...furnish(d, r)); }
function addRoom(type) {
  change(() => { // beside the widest side of this floor
    const rs = d.rooms.filter(r => r.f === floor), base = rs.length ? rs : d.rooms.filter(r => r.f === floor - 1), b = bounds(base), [w, h] = { garage: [22, 22], bath: [8, 9], entry: [9, 9], hall: [5, 14], laundry: [8, 8], storage: [7, 7], living: [18, 15] }[type] || [13, 13], nm = TYPES[type].label, n = d.rooms.filter(r => r.type === type).length;
    let spot = null; const g = gridOf(d.rooms, floor), free = (x, z) => { for (let j = z; j < z + h; j++) for (let i = x; i < x + w; i++) if (cell(g, i, j)) return false; return true; }, under = floor ? gridOf(d.rooms, floor - 1) : null;
    const touch = (x, z) => { let t = 0; for (let j = z; j < z + h; j++) t += !!cell(g, x - 1, j) + !!cell(g, x + w, j); for (let i = x; i < x + w; i++) t += !!cell(g, i, z - 1) + !!cell(g, i, z + h); if (under) for (let j = z; j < z + h; j++) for (let i = x; i < x + w; i++) t += cell(under, i, j) ? .3 : -.3; if (z + h > b.z1) t -= 6; return t; };
    let best = -1e9; for (let x = b.x0 - w; x <= b.x1; x++) for (let z = b.z0 - h; z <= b.z1; z++) if (x > -80 && z > -80 && x + w < 80 && z + h < 80 && free(x, z)) { const t = touch(x, z); if (t > best) { best = t; spot = [x, z]; } }
    if (!spot) return toast('There is no space left on this floor'); const r = { id: uid(), name: n ? `${nm} ${n + 1}` : nm, type, f: floor, x: spot[0], z: spot[1], w, d: h }; d.rooms.push(r); d.items.push(...furnish(d, r)); sel = r.id; planEdit = 'rooms';
  }); if (mode === 'outside' || mode === 'walk') setMode('plan');
}
function act(a) {
  const r = planEdit === 'rooms' ? room() : null, it = planEdit === 'items' ? item() : null;
  if (a === 'del') change(() => { if (r) { if (d.rooms.length < 2) return toast('A home needs at least one room'); d.items = d.items.filter(i => !inRoom(i, r)); d.rooms = d.rooms.filter(q => q !== r); const fs = [...new Set(d.rooms.map(q => q.f))].sort(); for (const q of [...d.rooms, ...d.items]) q.f = Math.max(0, fs.indexOf(q.f)); } else if (it) d.items = d.items.filter(i => i !== it); sel = null; });
  if (a === 'turn') change(() => { if (it) { it.r = (it.r + 1) % 4; const q = d.rooms.find(q => inRoom(it, q)); if (q) keepIn(it, q); } else if (r) { d.items = d.items.filter(i => !inRoom(i, r)); [r.w, r.d] = [r.d, r.w]; d.items.push(...furnish(d, r)); } });
  if (a === 'copy') change(() => { if (it) { const n = { ...it, id: uid(), x: it.x + 1.5, z: it.z + 1.5 }; d.items.push(n); sel = n.id; } else if (r) { const n = { ...r, id: uid(), x: clamp(r.x + r.w, -80, 80 - r.w), name: r.name.slice(0, 19) + ' copy' }; d.rooms.push(n); d.items.push(...furnish(d, n)); sel = n.id; } });
  if (a === 'furnish') change(() => refurnish(r)); if (a === 'furnishall') change(() => { d.items = furnishAll(d); });
  if (a === 'relayout') change(() => { const g = i => +$(i).value; d.shape = $('ns').value; d.rooms = layout(program(g('nb'), g('na'), g('nf'), wantGarage ? ['garage'] : []), d.shape); d.items = furnishAll(d); sel = null; floor = 0; pills(); });
  if (a === 'random') surprise(); if (a === 'stop') busy?.abort(); if (a === 'csv') file(d.name + ' materials.csv', csv(d, estimate(d)), 'text/csv');
  if (a === 'copylist') navigator.clipboard.writeText(estimate(d).lines.map(l => `${l.label}: ${l.qty} ${unitName(l)}`.trim()).join('\n')).then(() => toast('Materials list copied'), () => toast('Copying was blocked here'));
}
function surprise() { const ks = Object.keys(STYLES), R = a => a[Math.random() * a.length | 0], k = R(ks), o = STYLES[R(ks)], h = fromStyle(k, R(Object.keys(PLANS))); h.name = R(['Fern', 'Harbour', 'Juniper', 'Lantern', 'Copper', 'Willow', 'Stargazer', 'Maple', 'Heron']) + ' ' + R(['House', 'Lodge', 'Hall', 'Retreat', 'Cottage', 'Place']); if (Math.random() < .6) Object.assign(h, { door: o.door, accent: o.accent, window: o.window }); h.place = R(PICK.place); h.time = R([7, 10, 13, 17.75, 21]); change(() => { const est = d.est; d = { ...h, est }; sel = null; floor = 0; }); reply = `${h.name}: ${STYLES[k].label}, ${h.place}. Undo goes back.`; draw(); need = 3; dirty = true; }
function priceBox(pk) {
  const l = estimate(d).lines.find(x => x.pk === pk), own = d.est.prices[pk]; dlg.innerHTML = `<h2>${esc(l.label)}</h2><p class="soft">Price for each ${l.unit === 'each' ? 'one' : l.unit}. Your price is used exactly as entered.</p><form method="dialog" id="pf"><div class="fields"><label>Material, $<input id="pm" type="number" inputmode="decimal" step="any" min="0" value="${+l.mat.toFixed(2)}"></label><label>Labour, $<input id="pl" type="number" inputmode="decimal" step="any" min="0" value="${+l.lab.toFixed(2)}"></label></div><div class="row" style="margin-top:14px"><button class="go" value="ok">Use this price</button>${own ? '<button class="chip" value="reset">Use the default</button>' : ''}<button class="chip" value="no">Cancel</button></div></form>`;
  $('pf').onsubmit = e => { const v = e.submitter?.value; if (v === 'ok') { const a = $('pm').value, b = $('pl').value; if (a === '' || b === '' || +a < 0 || +b < 0) { e.preventDefault(); return toast('Enter both prices'); } change(() => { d.est.prices[pk] = [+a, +b]; }, { light: true }); } else if (v === 'reset') change(() => { delete d.est.prices[pk]; }, { light: true }); }; dlg.showModal();
}

/* ---------- homes, pictures and files ---------- */
$('homes').onclick = () => {
  const list = Object.entries(homes).sort((a, b) => b[1].updated - a[1].updated), hex = c => isHex(c) ? c : '#cccccc';
  dlg.innerHTML = `<h2>Your homes</h2><label class="soft" for="nm">Name of this home</label><input id="nm" type="text" maxlength="40" value="${esc(d.name)}"><div style="margin:10px 0">${list.map(([i, h]) => `<div class="home"><button data-open="${esc(i)}"><svg class="h" viewBox="0 0 44 38"><path d="M7 17h30v20H7z" fill="${hex(h.wall)}" stroke="#0003"/><path d="M2 18 22 2l20 16z" fill="${hex(h.roof)}"/></svg><span><b>${esc(h.name)}</b>${i === id ? '<br><span class="soft">Open now</span>' : ''}</span></button>${i === id ? '' : `<button class="chip warn" data-rm="${esc(i)}">Delete</button>`}</div>`).join('')}</div><div class="row"><button class="go" data-new="1">New home</button><button class="chip" data-dup="1">Duplicate</button><button class="chip" data-x="1">Close</button></div><p class="soft" style="margin:12px 0 0">${db ? 'Saved to your account and private to you.' : 'Saved in this browser only.'}</p>`;
  dlg.showModal();
};
dlg.addEventListener('change', e => { if (e.target.id === 'nm' && e.target.value.trim()) change(() => { d.name = e.target.value.trim(); }, { light: true }); });
dlg.addEventListener('click', e => {
  if (e.target === dlg) return dlg.close(); const b = e.target.closest('button'), s = b?.dataset; if (!s) return;
  if (s.open) { open(s.open); setMode(mode); dlg.close(); } else if (s.new) { start(fromStyle('farmhouse', 'medium'), 'New home'); dlg.close(); go('style'); } else if (s.dup) { start(JSON.parse(JSON.stringify(d)), d.name.slice(0, 34) + ' copy'); dlg.close(); toast('Duplicated'); } else if (s.x) dlg.close();
  else if (s.rm) { if (b.textContent !== 'Really?') { b.textContent = 'Really?'; return; } const i = s.rm; delete homes[i]; LS.set('hd.homes', homes); if (db) chain = chain.then(() => db.doc('data/users/' + uidv + '/' + i).delete()).catch(() => toast('Could not delete it from your account')); b.closest('.home').remove(); }
});
async function file(name, data, type) {
  name = name.replace(/[^\w .-]/g, ''); const blob = data instanceof Blob ? data : new Blob([data], { type });
  if (window.HomeApp?.picture) { const r = new FileReader(); r.onload = () => HomeApp.picture(name, blob.type || type || 'application/octet-stream', String(r.result).split(',')[1] || ''); r.readAsDataURL(blob); return; }
  if (window.claude?.use) { const dl = await claude.use('downloads'); if (!dl) return toast('Saving files is not available here'); try { await dl.save({ filename: name, data: blob }); } catch { toast('Not saved'); } return; }
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
$('photo').onclick = () => { if (mode === 'plan') { const c = plan.cloneNode(true); c.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); c.removeAttribute('hidden'); c.setAttribute('width', stage.clientWidth * 2); c.setAttribute('height', stage.clientHeight * 2); const v = n => ({ '--ink': '#221a2b', '--line': '#ddd7e2', '--acc': '#c63f17' }[n]); return file(d.name + ' plan.svg', c.outerHTML.replace(/var\((--\w+)\)/g, (_, n) => v(n)), 'image/svg+xml'); } if (!world) return; world.draw(); $('gl').toBlob(b => b && file(d.name + '.png', b)); };

/* ---------- style pictures, rendered from the real presets ---------- */
const thumbs = {}; let thumbing = false;
function makeThumbs() {
  if (thumbing || !world) return; thumbing = true; const c = document.createElement('canvas'); let w; try { w = new World(c, true); } catch { return; } w.resize(264, 198, 1); const ks = Object.keys(STYLES);
  const next = () => { const k = ks.shift(); if (!k) { w.r.dispose(); w.r.forceContextLoss(); return; } const h = fromStyle(k); w.build(h); const b = w.home.an.b, sz = Math.hypot(b.x1 - b.x0, b.z1 - b.z0); w.orbit({ x: 0, y: w.home.top * .42, z: 0, th: .55, ph: 1.3, r: Math.max(sz * .5 / (.384 * 1.333), w.home.top * .6 / .384) + 10 }); w.draw(); thumbs[k] = c.toDataURL('image/jpeg', .82); const el = $('t-' + k); if (el) el.style.backgroundImage = `url(${thumbs[k]})`; setTimeout(next, 30); }; setTimeout(next, 60);
}

/* ---------- Claude designs from words; a small word reader takes over when Claude is not there ---------- */
let sample; const ready = window.claude?.use ? claude.use('sample').then(async s => { sample = s = meter.count(s); try { canSee = !!(s && (await s.limits()).images); } catch { } if (canSee && tab === 'imagine' && !busy) draw(); return s; }) : Promise.resolve(null);
const brief = () => {
  const { rooms, items: _i, extras, est: _e, ...look } = d, e = estimate(d); 
  return `You are the architect inside a 3D home design app. Change the home below to match the request. Reply with one JSON object and nothing else.

Keys, all optional except "say":
"say": one or two plain sentences on what you changed, or a direct answer if they asked a question. Say so if part of the request cannot be done.
"style": start from a preset look, one of ${Object.keys(STYLES).join(', ')}. Use when they want a new overall look.
"set": settings to change. Choices: ${['wallMat', 'roof', 'roofMat', 'window', 'porch', 'columns', 'place', 'floorMat'].map(k => `${k}: ${PICK[k].join('|')}`).join('; ')}. wallMat2 takes the same values as wallMat and covers upper floors and gables. Colours as #rrggbb: ${COLORS.join(', ')}. True or false: ${FLAGS.join(', ')}. Numbers: ${Object.entries(NUMS).map(([k, r]) => `${k} ${r[0]}-${r[1]}`).join(', ')}. name: a short name for the home. pitch is rise over run. time is the hour.
"rooms": the FULL new room list, only when rooms are added, removed or resized: [[name, type, square feet, floor from 0], ...]. Types: ${Object.keys(TYPES).filter(t => t !== 'hall').join(', ')}. The app arranges them and adds halls and stairs.
"shape": with rooms, one of ${PICK.shape.join(', ')}.
"roomEdits": [{"id", "name"?, "paint"? colour, "floorMat"?}] for single rooms.
"extras": things no setting covers (a treehouse, bridge, statue, giant mushroom, moat, spaceship fins), built from simple shapes: [{"name", "parts":[{"s":"box|cylinder|cone|sphere","x","y","z","w","h","d","rx","ry","rz","c":"#rrggbb"}]}]. Feet and degrees. x is left to right, z is towards the street, y is the height of the part's underside. Up to 80 parts each. Make them recognisable and well proportioned, resting on the ground or attached to the house, not in the way of the front door.
"removeExtras": [names].

Be bold: for an imaginative request use style, colours, place, time and extras together.

Home now: ${JSON.stringify(look)}
Rooms: ${JSON.stringify(rooms.map(r => [r.id, r.name, r.type, r.w * r.d, r.f]))}
House outline: x ${world ? `${world.home.an.b.x0} to ${world.home.an.b.x1}, z ${world.home.an.b.z0} to ${world.home.an.b.z1}, about ${Math.round(world.home.top)} ft tall` : 'centred on 0'}.
Extras: ${JSON.stringify(extras.map(x => x.name))}
Estimated cost: ${money(e.total)}. Largest parts: ${Object.entries(e.phase).sort((a, b) => b[1].total - a[1].total).slice(0, 5).map(([k, p]) => PHASES[k] + ' ' + money(p.total)).join(', ')}.`;
};
function apply(o) {
  const set = cleanLook({ ...(o.set || {}) }), list = (Array.isArray(o.rooms) ? o.rooms : []).filter(r => Array.isArray(r) && r[1] in TYPES).slice(0, 40).map(r => [String(r[0]).slice(0, 24), r[1], +r[2] || 120, Math.round(+r[3]) || 0]);
  change(() => {
    if (STYLES[o.style]) { const { label: l, shape, ...x } = STYLES[o.style]; d = { ...d, ...BASE, ...x, name: d.name, shape: d.shape, style: o.style }; } Object.assign(d, set);
    if (PICK.shape.includes(o.shape)) d.shape = o.shape; if (list.length) { d.rooms = layout(list, d.shape); d.items = furnishAll(d); sel = null; floor = 0; }
    for (const e of Array.isArray(o.roomEdits) ? o.roomEdits : []) { const r = d.rooms.find(r => r.id === e?.id); if (!r) continue; if (typeof e.name === 'string' && e.name.trim()) r.name = e.name.trim().slice(0, 24); if (isHex(e.paint)) r.paint = e.paint; if (PICK.floorMat.includes(e.floorMat)) r.floorMat = e.floorMat; }
    if (Array.isArray(o.removeExtras)) d.extras = d.extras.filter(x => !o.removeExtras.includes(x.name)); if (o.extras) { const add = cleanExtras(o.extras); d.extras = [...d.extras.filter(x => !add.some(a => a.name === x.name)), ...add].slice(-12); }
  }); pills();
}
window.shrinkPhoto = (f, max) => shrink(f, max);
async function shrink(f, max = 1200) { const u = URL.createObjectURL(f), im = new Image(); try { await new Promise((y, n) => { im.onload = y; im.onerror = n; im.src = u; }); const k = Math.min(1, max / Math.max(im.width, im.height)), c = document.createElement('canvas'); c.width = im.width * k; c.height = im.height * k; c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); return await new Promise(y => c.toBlob(y, 'image/jpeg', .85)); } finally { URL.revokeObjectURL(u); } }
async function ask() {
  const text = prompt.trim(); if (busy) return; if (!text) return toast('Describe the home first'); busy = new AbortController(); const at = id; tab = 'imagine'; reply = ''; draw(); if (mode === 'plan' || mode === 'walk') setMode('outside');
  try {
    const s = sample !== undefined ? sample : await Promise.race([ready, new Promise(r => setTimeout(r, 5000))]);
    if (s) {
      const o = { signal: busy.signal, modelTier: 'default', cache: false }; if (photoIn && canSee) o.images = [await shrink(photoIn)];
      const { text: t } = await s(brief() + '\n\nRequest: ' + text, o), a = t.indexOf('{'), z = t.lastIndexOf('}'); let r; try { r = JSON.parse(t.slice(a, z + 1)); } catch { throw { code: 'unreadable' }; }
      if (at !== id) return; apply(r); reply = String(r.say || 'Done.').slice(0, 900); prompt = ''; photoIn = null;
    } else words(text, '');
  } catch (e) { if (busy.signal.aborted) reply = 'Stopped. Nothing was changed.'; else if (e?.code === 'rate_limited') reply = 'Claude is at your usage limit for now. Try again later, or use the Style and Outside tabs.'; else if (e?.code === 'unreadable') reply = 'The design came back incomplete, so nothing was changed. Try again, or ask for a little less at once.'; else if (e?.code === 'not_granted') { words(text, ''); } else reply = 'Claude could not be reached, so nothing was changed. Please try again.'; }
  finally { busy = null; draw(); need = 3; dirty = true; }
}
function words(text, pre) { const { out, did } = readWords(text, d); if (!did.length) { reply = pre + 'I could not match that. Try a style, a colour, a place or a number of bedrooms.'; return; } apply({ set: out, rooms: out.roomList }); reply = pre + 'Changed: ' + did.join(', ') + '.'; prompt = ''; }

/* ---------- main loop: draws only when something moved ---------- */
let last = 0, sized = '';
function frame(t) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (t - last) / 1000); last = t; const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return; const key = w + 'x' + h; if (key !== sized) { const first = !sized; sized = key; world?.resize(w, h, Math.min(devicePixelRatio || 1, 2)); if (mode === 'plan') drawPlan(); if (world?.home && !first && mode !== 'walk') { const k = { ...orbit }; fitCam(); orbit.th = k.th; orbit.ph = k.ph; } dirty = true; }
  if (window.HomeLink?.tick(dt)) dirty = true; if (!world || !dirty && mode !== 'walk') return;
  if (need) { const n = need; need = 0; if (n === 1 && world.home) { world.d = d; world.light(); } else world.build(d); if (mode === 'plan') world.setView('outside', 0); else world.setView(mode, floor); if (n === 3) fitCam(); }
  let go2 = false; if (mode === 'walk') go2 = moveWalk(dt); else world.orbit(orbit); if (mode !== 'plan' && (dirty || go2)) world.draw(); dirty = !!go2;
}
function boot(s = {}) {
  homes = LS.get('hd.homes') || {}; const cur = LS.get('hd.cur'); try { if (s.d) { d = cleanDesign(s.d); id = s.id; tab = TABS[s.tab] ? s.tab : tab; prompt = s.prompt || ''; build = s.build || build; calcKey = s.calcKey || calcKey; calcVals = s.calcVals || {}; feet = s.feet ?? feet; } else if (homes[cur]) { d = cleanDesign(JSON.parse(homes[cur].json)); id = cur; } } catch { d = null; }
  if (!d) { d = fromStyle('craftsman', 'medium'); d.name = 'My first home'; id = 'h' + uid() + uid(); fresh = true; }
  try { if (!window.THREE) throw 0; world = new World($('gl')); window.hd = { world, orbit, walk, get d() { return d; }, get mode() { return mode; }, knows: t => readWords(t, d).did.length > 0, say: t => toast(t), setMode, enter, blocked, toFloor: f => { floor = f; world.setView(mode, f); }, wake: () => { dirty = true; }, stats: () => stats(d), cost: () => money(estimate(d).total),
    ground: (x, z) => { const h = world.home, c = h.an.floors[floor] && cell(h.an.floors[floor].g, Math.floor(x), Math.floor(z)), sp = d.porch !== 'none' && porchSpan(d, h.an); return c || sp && x > sp.x0 && x < sp.x1 && z > sp.p - 1 && z < sp.p + sp.dp ? d.base + floor * h.LH : 0; },
    tell: t => { const { out, did } = readWords(t, d), M = { brick: '#9c4b38', stone: '#a39a8c', log: '#8a5f3c', stucco: '#e8dcc4', concrete: '#a9aaa6', metal: '#8d979e' }; if (out.wallMat && !out.wallCol && M[out.wallMat] && !out.style) out.wallCol = out.wallCol2 = M[out.wallMat]; if (did.length) { apply({ set: out, rooms: out.roomList }); did.rooms = !!out.roomList; } return did; } }; $('boot').hidden = true; } catch (e) { console.error(e); world = null; $('boot').textContent = 'This browser cannot show 3D. The plan, estimate and calculators still work.'; }
  head(); draw(); need = 3; setMode(world ? 'outside' : 'plan'); requestAnimationFrame(frame); connect().catch(() => { });
  window.designState = () => ({ d, id, tab, prompt, build, calcKey, calcVals, feet });
}
window.bootDesigner = boot; // builder.js opens this screen the first time it is wanted
}
