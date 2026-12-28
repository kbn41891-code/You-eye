/* How finely everything is drawn: surfaces that catch the light, rounded edges, small hardware, and less of it far away.
   Low is plain and quick, Medium adds the surfaces and rounded edges, High adds every nail, lap and screw up close. */
const DETAILS = ['Low', 'Medium', 'High'], DETAILNOTE = ['Fastest. For older phones and tablets.', 'Real-looking surfaces, and soft shadows when you hold still. Good for an Xbox.', 'The most detail. Hold still for a second or two and the picture sharpens, with soft shadows.'];
const detail = {
  picked: false, v: 2,
  start() { let s = null; try { s = JSON.parse(localStorage.getItem('hb.detail')); } catch { } const n = navigator, weak = (n.deviceMemory || 8) <= 3 || (n.hardwareConcurrency || 8) <= 3; this.picked = [0, 1, 2].includes(s); this.v = this.picked ? s : weak || /xbox/i.test(n.userAgent) ? 1 : 2; },
  set(v, own = true) { this.v = v; if (own) { this.picked = true; try { localStorage.setItem('hb.detail', JSON.stringify(v)); } catch { } } this.late = 0; for (const f of this.on) f(); }, on: [],
  /* Moving around should stay smooth. When it does not, and nobody chose a setting, go down one */
  late: 0, watch(ms) { if (this.picked || !this.v) return false; this.late = ms > 48 && ms < 400 ? this.late + 1 : Math.max(0, this.late - 2); if (this.late < 45) return false; this.set(this.v - 1, false); return true; },
  /* how fine to draw something d feet away on a view h pixels high: 0 plain, 1 rounded, 2 everything */
  level(d, h, was = 0) { if (!this.v) return 0; const px = h / (.728 * Math.max(d, .01)), at = this.v === 2 ? 26 : 90; return px > (was === 2 ? at * .8 : at) ? 2 : this.v === 2 && px < (was ? 4 : 5) ? 0 : 1; },
};
detail.start();

/* ---------- surfaces ---------- */
// roughness, how much it is metal, how strongly it mirrors the room, picture on it
const SURFACES = { plain: [.62, 0, .45], gloss: [.2, .12, .8], steel: [.32, .72, 1.4], chrome: [.08, 1, 1.25], rubber: [.95, 0, .25], cloth: [.96, 0, .3, 'weave'], hide: [.5, 0, .5, 'pores'], grain: [.58, 0, .4, 'grain'], china: [.1, 0, .8], lcd: [.05, .1, 1], glow: [.6, 0, .3], osb: [.85, 0, .3, 'osb'] };
const BUMPS = { siding: .6, board: .7, brick: 1, stone: 1.1, shingle: .9, slate: .9, tile: 1.2, metal: .8, thatch: .9, grass: .8, stucco: 1.2, concrete: .7, log: 1.3, wood: .4, floortile: .5, carpet: 1, weave: .9, pores: .5, grain: .35, osb: .6 }, ROUGH = { metal: [.4, .5, .9], floortile: [.3, 0, .6], wood: [.6, 0, .35], tile: [.7, 0, .35], slate: [.7, 0, .4] };
const FINEPAINT = {
  grain(g, r) { g.fillStyle = '#ececec'; g.fillRect(0, 0, 256, 256); for (let i = 0; i < 300; i++) { const y = r() * 256, k = 120 + r() * 90; g.strokeStyle = `rgba(${k},${k},${k},${.1 + r() * .28})`; g.lineWidth = .4 + r() * 1.3; for (const o of [-256, 0, 256]) { g.beginPath(); g.moveTo(0, y + o); g.bezierCurveTo(85, y + o + r() * 5 - 2.5, 170, y + o + r() * 5 - 2.5, 256, y + o); g.stroke(); } } for (let i = 0; i < 2; i++) { const x = 40 + r() * 176, y = 30 + r() * 196; for (let q = 7; q > 0; q -= 1.6) { g.strokeStyle = `rgba(95,95,95,${.55 - q * .05})`; g.beginPath(); g.ellipse(x, y, q * 1.1, q * 2, 0, 0, 7); g.stroke(); } } },
  osb(g, r) { g.fillStyle = '#d8d8d8'; g.fillRect(0, 0, 256, 256); for (let i = 0; i < 900; i++) { const k = 165 + r() * 90; g.save(); g.translate(r() * 256, r() * 256); g.rotate(r() * 3.14); g.fillStyle = `rgba(${k},${k},${k},.75)`; g.fillRect(-9, -3, 18, 6); g.restore(); } },
  weave(g) { g.fillStyle = '#d6d6d6'; g.fillRect(0, 0, 256, 256); for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) { const k = (x + y) % 2 ? 255 : 222; g.fillStyle = `rgb(${k},${k},${k})`; (x + y) % 2 ? g.fillRect(x * 4, y * 4 + .5, 4, 3) : g.fillRect(x * 4 + .5, y * 4, 3, 4); } },
  pores(g, r) { for (let i = 0; i < 5000; i++) { g.fillStyle = `rgba(0,0,0,${r() * .16})`; g.beginPath(); g.arc(r() * 256, r() * 256, .6 + r() * 1.6, 0, 7); g.fill(); } },
};
/* feet along and across that one picture covers, for surfaces laid out by themselves */
const LAID = { grain: [4, 1], cloth: [.6, .6], hide: [1, 1], osb: [4, 4] };
/* Which way every spot faces, worked out from light and dark. Mortar is a warm gray and sits low */
function bumpMap(c) {
  const n = c.width, d = c.getContext('2d').getImageData(0, 0, n, n).data, H = new Float32Array(n * n), o = document.createElement('canvas'); o.width = o.height = n; const g = o.getContext('2d'), q = g.createImageData(n, n);
  for (let i = 0; i < n * n; i++) H[i] = d[i * 4] - d[i * 4 + 2] > 6 ? .3 : d[i * 4] / 255; const at = (x, y) => H[(y + n) % n * n + (x + n) % n];
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const X = (at(x - 1, y) - at(x + 1, y)) * 1.6, Y = (at(x, y + 1) - at(x, y - 1)) * 1.6, l = 1 / Math.hypot(X, Y, 1), i = (y * n + x) * 4; q.data[i] = (X * l + 1) * 127.5; q.data[i + 1] = (Y * l + 1) * 127.5; q.data[i + 2] = (l + 1) * 127.5; q.data[i + 3] = 255; }
  g.putImageData(q, 0, 0); return o;
}
/* The picture for a surface, in light and dark only: the color comes from the thing itself */
function skinOf(name) {
  const big = detail.v ? 512 : 256, c = document.createElement('canvas'); c.width = c.height = big; const g = c.getContext('2d'); g.scale(big / 256, big / 256); g.fillStyle = '#fff'; g.fillRect(0, 0, 256, 256); (PAINTERS[name] || FINEPAINT[name])(g, rng(name.length * 977 + name.charCodeAt(0)));
  const tex = (c, color) => { const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (color) t.encoding = THREE.sRGBEncoding; return t; }; return [tex(c, true), detail.v ? tex(bumpMap(c)) : null];
}
function surface(k) {
  const s = SURFACES[k], pic = s ? s[3] : PAINTERS[k] ? k : null, [map, bump] = pic ? skinOf(pic) : [null, null], [rough, metal, env] = s || ROUGH[k] || [.88, 0, .3];
  if (!detail.v) return k === 'gloss' || k === 'steel' || k === 'chrome' || k === 'lcd' ? new THREE.MeshStandardMaterial({ vertexColors: true, roughness: Math.max(.2, rough), metalness: metal * .4 }) : new THREE.MeshLambertMaterial({ vertexColors: true, map });
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: rough, metalness: metal, envMapIntensity: env, map }); if (bump) { m.normalMap = bump; m.normalScale.setScalar(BUMPS[pic] || .6); } return m;
}
/* A bright room for things to mirror: pale walls, a sky above, two windows and a dark floor */
function roomLight(r) {
  const s = new THREE.Scene(), put = (g, c, k, x, y, z) => { const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: lin(c).clone().multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, y, 0); s.add(m); return m; }, ball = new THREE.SphereGeometry(20, 32, 20), p = ball.attributes.position, col = [];
  for (let i = 0; i < p.count; i++) { const y = p.getY(i) / 20, c = y > 0 ? lin('#dfe8ec').clone().lerp(lin('#a9c8dc'), y) : lin('#a59c8c').clone().lerp(lin('#6d6a60'), Math.min(1, -y * 2)); c.multiplyScalar(y > 0 ? .85 : .6); col.push(c.r, c.g, c.b); } ball.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); s.add(new THREE.Mesh(ball, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
  put(new THREE.PlaneGeometry(9, 12), '#fff6e6', 4.5, 13, 8, 8); put(new THREE.PlaneGeometry(4, 12), '#eef6ff', 2.6, -14, 6, 4); put(new THREE.PlaneGeometry(14, 3), '#ffffff', 1.6, 0, 9, -14);
  const g = new THREE.PMREMGenerator(r), t = g.fromScene(s, .02, .1, 100).texture; g.dispose(); s.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); return t;
}

/* ---------- shapes with rounded edges ---------- */
/* A box in its own space, a by b by c, with edges rounded by r. One ring of thin faces shares the big faces' corners, so light rolls over the edge and it costs no extra points */
const CUBE = (() => { const f = [], P = [[0, 0, 1], [0, 0, -1], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0]], U = [[1, 0, 0], [-1, 0, 0], [0, 0, -1], [0, 0, 1], [1, 0, 0], [1, 0, 0]], W = [[0, 1, 0], [0, 1, 0], [0, 1, 0], [0, 1, 0], [0, 0, -1], [0, 0, 1]], id = {}, pts = [], ix = [];
  P.forEach((n, i) => { for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const v = n.map((q, k) => q + U[i][k] * s + W[i][k] * t); id[i + '|' + v] = pts.length; pts.push({ n, v }); } f.push(i); });
  const tri = (a, b, c) => { const N = [0, 1, 2].map(k => pts[a].n[k] + pts[b].n[k] + pts[c].n[k]), at = i => pts[i].v.map((q, k) => q * (pts[i].n[k] ? 1 : .8)), [A, B, C] = [at(a), at(b), at(c)], e = B.map((q, k) => q - A[k]), g = C.map((q, k) => q - A[k]), x = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]]; ix.push(...(x[0] * N[0] + x[1] * N[1] + x[2] * N[2] > 0 ? [a, b, c] : [a, c, b])); };
  for (let i = 0; i < 6; i++) { const s = i * 4; tri(s, s + 1, s + 2); tri(s, s + 2, s + 3); for (let j = i + 1; j < 6; j++) { if (P[i].every((q, k) => q === -P[j][k])) continue; const ax = [0, 1, 2].find(k => !P[i][k] && !P[j][k]), e = [-1, 1].map(o => { const v = P[i].map((q, k) => q + P[j][k]); v[ax] = o; return v; }); const [a, b, c, d] = [id[i + '|' + e[0]], id[i + '|' + e[1]], id[j + '|' + e[1]], id[j + '|' + e[0]]]; tri(a, b, c); tri(a, c, d); } }
  for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) tri(id[(z > 0 ? 0 : 1) + '|' + [x, y, z]], id[(x > 0 ? 2 : 3) + '|' + [x, y, z]], id[(y > 0 ? 4 : 5) + '|' + [x, y, z]]); return { pts, ix }; })();
/* put one into a buffer. at: middle, half sizes, top: another color for the top */
function roundBox(o, tex, col, x, y, z, a, b, c, r, top, M) {
  const s = o.p.length / 3, cl = lin(col), tc = top ? lin(top) : cl, h = [a, b, c], at = [x, y, z], lay = LAID[tex], long = lay && (a >= b && a >= c ? 0 : b >= c ? 1 : 2), v = V(), n = V(), N3 = M && new THREE.Matrix3().getNormalMatrix(M);
  for (const q of CUBE.pts) { const p = q.v.map((e, k) => at[k] + e * (q.n[k] ? h[k] : h[k] - r)); let u; const ax = q.n[0] ? 0 : q.n[1] ? 1 : 2; if (lay) { const A = ax === long ? (long + 1) % 3 : long, B = 3 - ax - A; u = [p[A] / lay[0] + at[(long + 1) % 3] * .37 + at[(long + 2) % 3] * .19, p[B] / lay[1] + (at[0] + at[2]) * .61]; } else u = [(ax === 0 ? p[2] : p[0]) / TILE, (ax === 1 ? p[2] : p[1]) / TILE];
    v.set(...p); n.set(...q.n); if (M) { v.applyMatrix4(M); n.applyMatrix3(N3).normalize(); } o.p.push(v.x, v.y, v.z); o.n.push(n.x, n.y, n.z); const k = q.n[1] > 0 ? tc : cl; o.c.push(k.r, k.g, k.b); o.u.push(u[0], u[1]); }
  for (const i of CUBE.ix) o.i.push(i + s);
}
/* A box whose corners are big curves, like a fridge or a phone */
function softBox(a, b, c, r, m = 4) {
  const T = []; for (let i = 0; i <= m; i++) T.push(1 - Math.tan((1 - i / m) * Math.PI / 4)); const side = h => { const q = T.map(t => -h + r * t); if (h - r > 1e-6) return q.concat(q.map(v => -v).reverse()); return q.concat(q.slice(0, -1).map(v => -v).reverse()); }, h = [a, b, c], p = [], n = [], ix = [], u = [];
  for (let ax = 0; ax < 3; ax++) for (const s of [-1, 1]) { const A = (ax + 1) % 3, B = (ax + 2) % 3, X = side(h[A]), Y = side(h[B]), f = p.length / 3; for (const y of Y) for (const x of X) { const q = [0, 0, 0]; q[ax] = s * h[ax]; q[A] = x; q[B] = y; const i = q.map((v, k) => clamp(v, r - h[k], h[k] - r)), d = q.map((v, k) => v - i[k]), l = Math.hypot(...d) || 1; for (let k = 0; k < 3; k++) { p.push(i[k] + d[k] / l * r); n.push(d[k] / l); } u.push(x / TILE, y / TILE); } for (let j = 0; j < Y.length - 1; j++) for (let i = 0; i < X.length - 1; i++) { const q = f + j * X.length + i, w = X.length; ix.push(...(s > 0 ? [q, q + 1, q + w + 1, q, q + w + 1, q + w] : [q, q + w + 1, q + 1, q, q + w, q + w + 1])); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(ix); return g;
}
/* A round bar or cone standing along y, its two rims eased by e. lo, hi: 0 where another one carries on from that end */
function roundBar(r0, r1, h, seg, e, lo = 1, hi = 1) {
  const e0 = lo && Math.min(e, r0 * .45), e1 = hi && Math.min(e, r1 * .45), sl = (r0 - r1) / h, f = 1 / Math.hypot(1, sl), R = [[0, -h / 2, 0, -1], [r0 - e0, -h / 2, 0, -1], [r0, -h / 2 + e0, f, sl * f], [r1, h / 2 - e1, f, sl * f], [r1 - e1, h / 2, 0, 1], [0, h / 2, 0, 1]], p = [], n = [], u = [], ix = [];
  R.forEach(([r, y, nr, ny], j) => { for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2, s = Math.sin(a), c = Math.cos(a); p.push(r * s, y, r * c); n.push(nr * s, ny, nr * c); u.push(i / seg, j / 5); } }); for (let j = 0; j < 5; j++) for (let i = 0; i < seg; i++) { const a = j * (seg + 1) + i, b = a + seg + 1; if (R[j][0] > 1e-9) ix.push(a, a + 1, b + 1); if (R[j + 1][0] > 1e-9) ix.push(a, b + 1, b); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(ix); return g;
}
/* Let light run smoothly over shallow bends of a cut-out shape, and stay crisp at real corners */
function smoothBends(g) {
  const p = g.attributes.position, m = p.count, F = [], by = new Map(), a = V(), b = V(), c = V(), N = new Float32Array(m * 3); for (let i = 0; i < m; i += 3) { a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1).sub(a); c.fromBufferAttribute(p, i + 2).sub(a); const n = b.clone().cross(c), l = n.length(); F.push([n.divideScalar(l || 1), l]); }
  const key = i => Math.round(p.getX(i) * 2e4) + '|' + Math.round(p.getY(i) * 2e4) + '|' + Math.round(p.getZ(i) * 2e4); for (let i = 0; i < m; i++) { const k = key(i); (by.get(k) || by.set(k, []).get(k)).push(i / 3 | 0); } for (let i = 0; i < m; i++) { const [f] = F[i / 3 | 0]; a.set(0, 0, 0); for (const j of by.get(key(i))) if (F[j][0].dot(f) > .64) a.addScaledVector(F[j][0], F[j][1]); if (a.lengthSq() < 1e-20) a.copy(f); a.normalize().toArray(N, i * 3); } g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); return g;
}
/* A flat piece cut to an outline, its edges eased */
function cutPiece(pts, th, fine) {
  const s = new THREE.Shape(); pts.forEach(([x, y], i) => i ? s.lineTo(x, y) : s.moveTo(x, y)); if (!fine) { const g = new THREE.ExtrudeGeometry(s, { depth: th, bevelEnabled: false }); return g.index ? g.toNonIndexed() : g; }
  let e = 1e9; pts.forEach((p, i) => { const q = pts[(i + 1) % pts.length], l = Math.hypot(p[0] - q[0], p[1] - q[1]); if (l > 1e-6) e = Math.min(e, l); }); const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), w = Math.min(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)), r = Math.min(th * .22, e * .3, w * .06); if (!(r > 1e-6)) return cutPiece(pts, th, 0);
  let g = new THREE.ExtrudeGeometry(s, { depth: th - 2 * r, bevelEnabled: true, bevelThickness: r, bevelSize: r, bevelOffset: -r, bevelSegments: 1 }); if (g.index) g = g.toNonIndexed(); g.translate(0, 0, r); return smoothBends(g);
}
/* Square, flat letters for names and labels, as strokes on a grid 4 wide and 6 high */
const STROKES = { A: '002640|1333', B: '00063645443303|3342413000', C: '4536160501103041', D: '00062644422000', E: '46060040|0333', F: '460600|0333', G: '45361605011030414323', H: '0006|4046|0343', I: '2620', J: '4641301001', K: '0006|460340', L: '060040', M: '0006234640', N: '00064046', O: '100105163645413010', P: '00063645443303', Q: '100105163645413010|2240', R: '00063645443303|2340', S: '453616050413334241301001', T: '0646|2620', U: '060110304146', V: '062046', W: '0610233046', X: '0046|0640', Y: '062346|2320', Z: '06460040', 0: '100105163645413010', 1: '152620', 2: '05163645440040', 3: '05163645443313|334241301001', 4: '30360242', 5: '460603334241301001', 6: '36160501103041423303', 7: '064610', 8: '13040516364544331302011030414233', 9: '43130405163645413010', '-': '1333', '/': '0046', '+': '1333|2224', '.': '2021' };
const FACES = { front: [0, 0], back: [Math.PI, 0], right: [Math.PI / 2, 0], left: [-Math.PI / 2, 0], top: [0, -Math.PI / 2] };
function letters(k, key, col, words, x, y, z, h, face) {
  const M = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(FACES[face][1], FACES[face][0], 0, 'YXZ')).setPosition(x, y, z), u = h / 6, step = u * 5.6, W = (words.length * 5.6 - 1.6) * u, Z = h * .02;
  [...words.toUpperCase()].forEach((ch, i) => { for (const run of (STROKES[ch] || '').split('|')) for (let j = 0; j + 3 < run.length; j += 2) { const [a, b, c, d] = [0, 1, 2, 3].map(q => +run[j + q] * u), l = Math.hypot(c - a, d - b); if (!l) continue; const m = M.clone().multiply(new THREE.Matrix4().makeRotationZ(Math.atan2(d - b, c - a)).setPosition(i * step - W / 2 + (a + c) / 2, (b + d) / 2 - h / 2, 0)); k.block(key, col, l + u * .8, u * .8, Z * 2, m); } });
}

/* ---------- small things on a house ---------- */
/* nail head: a flat six-sided dot. n: 0 x, 1 y, 2 z, s: which way it faces */
function nailHead(k, x, y, z, n, s, r = .014, col = '#8d9398') { const o = k.buf('w|steel'), i = o.p.length / 3, c = lin(col); for (let j = 0; j < 6; j++) { const a = j * Math.PI / 3, u = Math.cos(a) * r, v = Math.sin(a) * r, p = [x, y, z]; p[n] += s * .003; p[(n + 1) % 3] += u; p[(n + 2) % 3] += v; o.p.push(...p); const N = [0, 0, 0]; N[n] = s; o.n.push(...N); o.c.push(c.r, c.g, c.b); o.u.push(0, 0); } for (let j = 1; j < 5; j++) o.i.push(...(s > 0 ? [i, i + j, i + j + 1] : [i, i + j + 1, i + j])); }
/* The nails, hangers, ties and plates that hold a frame together */
function fastenings(k, p, m, b) {
  const Z = '#aeb5b9', [L, W] = b, dot = (...a) => nailHead(k, ...a);
  for (const x of m) { const [a, h, d] = x.d, [X, Y, z] = x.c;
    if (p.k === 'wall') {
      if (h > a && h > d && !x.rx && !x.rz) { for (const s of [-1, 1]) for (const e of [-1, 1]) { dot(X + s * a / 2, Y - h / 2 + .09, z + e * d * .3, 0, s); dot(X + s * a / 2, Y + h / 2 - .09, z + e * d * .3, 0, s); } }
      else if (h > .2 && a > h) for (let q = -a / 2 + .12; q < a / 2; q += 1) for (const e of [-1, 1]) for (const s of [-1, 1]) dot(X + q, Y + e * h * .32, z + s * d / 2, 2, s); else if (Y > p.h - .15) for (let q = -a / 2 + .1; q < a / 2; q += 1.333) dot(X + q, Y + h / 2, z + (Math.round(q / 1.333) % 2 ? .07 : -.07), 1, 1);
    } else if (p.k === 'floor' && d > a && d > 3) for (const s of [-1, 1]) { const e = z + s * d / 2, out = Math.abs(e) > W / 2 - .2; if (!out) continue; for (const y of [.2, .5, .8]) dot(X, y * h, s * W / 2, 2, s); for (const q of [-1, 1]) { k.box('w|steel', Z, X + q * a / 2 - (q < 0 ? .008 : 0), .01, e - (s > 0 ? .14 : 0), X + q * a / 2 + (q > 0 ? .008 : 0), h * .75, e + (s > 0 ? 0 : .14)); for (const y of [.2, .4, .6]) dot(X + q * (a / 2 + .008), y * h, e - s * .07, 0, q, .012); } k.box('w|steel', Z, X - a / 2, -.008, e - (s > 0 ? .14 : 0), X + a / 2, 0, e + (s > 0 ? 0 : .14)); }
    else if (p.k === 'post') { for (const [w, q] of [[a / 2 + .012, d / 2 + .012]]) k.box('w|steel', Z, X - w, 0, z - q, X + w, .02, z + q); for (const s of [-1, 1]) { k.box('w|steel', Z, X + s * a / 2 - (s < 0 ? .012 : 0), 0, z - d * .4, X + s * a / 2 + (s > 0 ? .012 : 0), .35, z + d * .4); for (const y of [.1, .25]) for (const e of [-1, 1]) dot(X + s * (a / 2 + .012), y, z + e * d * .22, 0, s, .022); } }
    else if (p.k === 'beam') { for (let q = -a / 2 + .15; q < a / 2; q += 1) for (const e of [-1, 1]) for (const s of [-1, 1]) dot(X + q, Y + e * h * .33, z + s * d / 2, 2, s); }
    else if ((p.k === 'cwall' || p.k === 'crawl') && a > d) for (let q = -a / 2 + .5; q < a / 2; q += 6) { k.box('w|steel', Z, X + q - .06, Y + h / 2, z - .06, X + q + .06, Y + h / 2 + .012, z + .06); k.cyl('w|steel', '#8d9398', X + q, Y + h / 2 + .012, z, .036, .036, .04, 6); k.cyl('w|steel', '#8d9398', X + q, Y + h / 2 + .05, z, .02, .02, .07, 8); }
  }
  if (['gable', 'shed', 'hip'].includes(p.k)) {
    const xs = new Map(); for (const x of m) if (x.rx && !x.nm && Math.abs(Math.sin(x.ry || 0)) < .01) { const X = x.c[0], s = Math.sign(x.c[2]) || 1; xs.set(X.toFixed(3) + '|' + (p.k === 'shed' ? 0 : s), [X, s, x]); }
    for (const [X, s, x] of xs.values()) { const t = x.d[0] / 2; if (Math.abs(X) > L / 2) continue; for (const e of p.k === 'shed' ? [1] : [s]) { k.box('w|steel', Z, X + t, -.14, e * W / 2 - (e > 0 ? .12 : 0), X + t + .008, .34, e * W / 2 + (e > 0 ? 0 : .12)); for (const y of [-.1, -.05, .2, .28]) dot(X + t + .008, y, e * (W / 2 - .06), 0, 1, .012); } }
    if (p.truss) { const T = new Set(m.filter(x => x.nc && !x.rx && x.d[2] > 3).map(x => x.c[0])), H = W / 2 * p.p / 12; for (const X of T) for (const s of [-1, 1]) for (const [y, z, a, c] of [[.18, W / 2 - .6, .18, .4], [.18, -W / 2 + .6, .18, .4], [H - .05, 0, .22, .3], [.15, 0, .15, .3]]) k.box('w|steel', Z, X + s * .063 - .006, y - a, z - c, X + s * .063 + .006, y + a, z + c); }
  }
}
/* One course of siding or shingles: the bottom edge stands out over the one below. at(u, v, o): where a spot is, o feet off the surface */
function lapQuad(k, key, col, at, u0, u1, v0, U0, U1, v1, o, hint, uv) { if (u1 - u0 < .004 && U1 - U0 < .004) return; k.quad(key, col, at(u0, v0, o), at(u1, v0, o), at(U1, v1, .004), at(U0, v1, .004), hint, uv && uv.top); k.quad(key, shade(col, .8), at(u0, v0, 0), at(u1, v0, 0), at(u1, v0, o), at(u0, v0, o), at(0, v0 - 1, 0).sub(at(0, v0, 0)), uv && uv.lip); }
const LAPS = new Set(['siding', 'shingle', 'slate']), COURSE = 8 / 12; // the height of one row, the same as in the pictures
/* Laps over one flat stretch of wall, cut to the same courses all the way along */
function lapWall(k, key, col, x0, x1, y0, y1, z) { for (let i = Math.floor(y0 / COURSE + 1e-6); i * COURSE < y1 - .004; i++) { const a = Math.max(y0, i * COURSE), c = Math.min(y1, (i + 1) * COURSE); lapQuad(k, key, col, (u, v, o) => V(u, v, z + o), x0, x1, a, x0, x1, c, .035 * (1 - (a - i * COURSE) / COURSE) + .004, V(0, 0, 1)); } }
/* The same on a gable end. half(y): how far the wall reaches each way at that height */
function lapGable(k, key, col, x, out, top, half) { for (let i = 0; i * COURSE < top - .02; i++) { const a = i * COURSE, c = Math.min(top, a + COURSE), [l0, r0] = half(a), [l1, r1] = half(c); lapQuad(k, key, col, (u, v, o) => V(x + out * o, v, u), l0, r0, a, l1, r1, c, .035, V(out, 0, 0)); } }
/* Battens standing over the seams of board siding */
function battens(k, key, col, x0, x1, y0, y1, z) { for (let i = Math.ceil((x0 - .05) / (8 / 6)); i * 8 / 6 < x1 - .02; i++) { const x = i * 8 / 6 + .23; if (x > x0 + .1 && x < x1 - .1) k.box(key.replace(/\|.*/, '|plain'), col, x - .1, y0, z, x + .1, y1, z + .05); } }
/* An opening from before kinds were added is drawn as the common one */
const COMMON = { window: 'double', door: 'front', garage: 'raised' };
/* Heights, measured out from the middle of a roof, where its rows begin. sl: slope length for each foot across */
const rowsOf = (E, sl) => { const o = []; for (let v = COURSE; v < 2 * E * sl; v += COURSE) o.push(E - v / sl); return o; };
/* Casing, sill and drip cap around a window, outside at z and inside at zi */
function trimWindow(k, x0, x1, y0, y1, z, zi, T, Ti, cased, h) {
  const P = 'o|plain', t = .28, B = (c, a, u, za, b, v, zb) => k.box(P, c, a, Math.max(.01, u), Math.min(za, zb), b, Math.min(h, v), Math.max(za, zb)); if (!cased) { B(T, x0 - t, y0 - .05, z, x0, y1 + t, z + .07); B(T, x1, y0 - .05, z, x1 + t, y1 + t, z + .07); B(T, x0, y1, z, x1, y1 + t, z + .07); }
  B(T, x0 - t - .06, y0 - .14, z - .02, x1 + t + .06, y0 - .02, z + .2); B(T, x0 - t, y0 - .4, z, x1 + t, y0 - .14, z + .06); B(T, x0 - t - .04, y1 + t, z, x1 + t + .04, y1 + t + .05, z + .13);
  B(Ti, x0 - .24, y0 - .03, zi, x0, y1 + .24, zi - .05); B(Ti, x1, y0 - .03, zi, x1 + .24, y1 + .24, zi - .05); B(Ti, x0, y1, zi, x1, y1 + .24, zi - .05); B(Ti, x0 - .32, y0 - .09, zi + .1, x1 + .32, y0 - .02, zi - .16); B(Ti, x0 - .24, y0 - .33, zi, x1 + .24, y0 - .09, zi - .05);
}
/* Metal along the edges of a roof and caps over its ridges */
function roofEdges(k, p, { L, W, E, y, X, N, col, trim, e, fine }) {
  const K = 'r|plain', q = (c, a, b, d, f, h) => k.quad(K, c, a, b, d, f, h), eave = (a, b, h) => { const dn = v => v.clone().setY(v.y - .16), o = h.clone().multiplyScalar(.13), a1 = a.clone().add(o), b1 = b.clone().add(o); for (const v of [a, b, a1, b1]) v.y += .012; q(trim, a, b, b1, a1, V(0, 1, 0)); q(trim, ...[a, b, b1, a1].map(v => v.clone().setY(v.y - .01)), V(0, -1, 0)); q(trim, a1, b1, dn(b1), dn(a1), h); }; // over the top of the outside board, so no light slips in behind it
  if (p.k === 'hip') { for (const s of [-1, 1]) { eave(V(N, y(E), s * E), V(X, y(E), s * E), V(0, 0, s)); eave(V(s * X, y(E), -E), V(s * X, y(E), E), V(s, 0, 0)); } }
  else { for (const s of p.k === 'shed' ? [1] : [-1, 1]) eave(V(N, y(E), s * E), V(X, y(E), s * E), V(0, 0, s)); if (p.k === 'shed') eave(V(N, y(-E), -E), V(X, y(-E), -E), V(0, 0, -1)); for (const [x, s] of [[N, -1], [X, 1]]) for (const f of p.k === 'shed' ? [1] : [-1, 1]) eave(V(x, y(E), f * E), V(x, y(p.k === 'shed' ? -E : 0), p.k === 'shed' ? -E : 0), V(s, 0, 0)); }
  if (p.k === 'shed' || p.cover === 'grass' || p.cover === 'none') return; const dark = shade(col, .9), key = p.cover === 'metal' || p.cover === 'plain' ? K : 'r|stucco', w = .42;
  /* a cap folds over the line from a to b. s1, s2: which way each half lies */
  const cap = (a, b, s1, s2) => { const n = fine > 1 && p.cover !== 'metal' ? Math.max(1, Math.round(a.distanceTo(b) / .45)) : 1, at = (t, s, o) => a.clone().lerp(b, t).add(s).add(V(0, o, 0)), O = V(0, 0, 0); for (let i = 0; i < n; i++) for (const s of [s1, s2]) { const c = shade(dark, .94 + (i * 7 % 5) * .03); k.quad(key, c, at(i / n, O, .17), at((i + 1) / n, O, n > 1 ? .13 : .17), at((i + 1) / n, s, n > 1 ? .05 : .08), at(i / n, s, .09), V(0, 1, 0)); if (n > 1) k.quad(key, shade(c, .7), at(i / n, O, .17), at(i / n, s, .09), at(i / n, s, 0), at(i / n, O, 0), a.clone().sub(b)); } };
  const top = y(0), fall = y(0) - y(1); if (p.k === 'gable') cap(V(N, top, 0), V(X, top, 0), V(0, -fall * w, w), V(0, -fall * w, -w));
  else { if (e > .05) cap(V(-e, top, 0), V(e, top, 0), V(0, -fall * w, w), V(0, -fall * w, -w)); for (const a of [-1, 1]) for (const c of [-1, 1]) cap(V(a * X, y(E), c * E), V(a * e, top, 0), V(-a * w * 1.4, 0, 0), V(0, 0, -c * w * 1.4)); }
}
/* A round knob or a lever, both sides of a door. z0, z1: its two faces */
function doorKnob(k, x, y, z0, z1, c, { lever = 0, bolt = false } = {}) {
  const up = new THREE.Matrix4().makeRotationX(Math.PI / 2), K = 'o|steel'; for (const [z, s] of [[z1, 1], [z0, -1]]) { const put = (r, l, d, yy = y) => k.geo(K, c, roundBar(r, r, l, 20, .008), up.clone().setPosition(x, yy, z + s * d)); put(.11, .03, .015); put(.04, .16, .1);
    if (lever) k.block(K, c, .36, .07, .05, new THREE.Matrix4().setPosition(x + lever * .14, y, z + s * .17), .02); else k.geo(K, c, new THREE.SphereGeometry(1, 20, 14), new THREE.Matrix4().makeScale(.1, .1, .075).setPosition(x, y, z + s * .2)); if (bolt) { put(.095, .05, .025, y + .5); s > 0 ? k.block(K, shade(c, .4), .012, .05, .004, new THREE.Matrix4().setPosition(x, y + .5, z + .052)) : k.block(K, c, .035, .12, .05, new THREE.Matrix4().setPosition(x, y + .5, z - .07)); } }
}
/* Three hinges down the edge of a door at x, on the side it swings to. s: which way the door lies from there */
function hinges(k, x, y0, y1, z, s, c = '#b9bec3') { const n = y1 - y0 > 7.2 ? 4 : 3; for (let i = 0; i < n; i++) { const y = y0 + .6 + (y1 - y0 - 1.3) * i / (n - 1); k.geo('o|steel', c, roundBar(.022, .022, .34, 10, .005), new THREE.Matrix4().setPosition(x, y, z)); k.block('o|steel', c, .1, .32, .008, new THREE.Matrix4().setPosition(x + s * .055, y, z)); if (k.fine > 1) for (const q of [-.1, 0, .1]) k.block('o|steel', '#7d8387', .016, .016, .004, new THREE.Matrix4().setPosition(x + s * .07, y + q, z + .006)); } }
