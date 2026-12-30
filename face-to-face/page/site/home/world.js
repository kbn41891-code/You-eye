/* Turns a design (see plan.js) into a three.js scene. Geometry is merged by material, so a whole home is a few dozen draw calls. */
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const colorCache = {};
const lin = c => colorCache[c] || (colorCache[c] = new THREE.Color(c).convertSRGBToLinear());
const shade = (c, k) => { const n = parseInt(c.slice(1), 16), f = v => Math.round(clamp(v * k, 0, 255)); return '#' + [n >> 16, n >> 8 & 255, n & 255].map(v => f(v).toString(16).padStart(2, '0')).join(''); };
const mix = (a, b, t) => { const p = parseInt(a.slice(1), 16), q = parseInt(b.slice(1), 16); return '#' + [16, 8, 0].map(s => Math.round((p >> s & 255) * (1 - t) + (q >> s & 255) * t).toString(16).padStart(2, '0')).join(''); };
const rng = s => () => { s = s * 16807 % 2147483647; return s / 2147483647; };

/* ---------- surface textures: one 256px tile is 8 feet ---------- */
const TILE = 8;
const PAINTERS = {
  siding(g) { for (let y = 0; y < 256; y += 21.33) { g.fillStyle = 'rgba(0,0,0,.28)'; g.fillRect(0, y, 256, 2.5); g.fillStyle = 'rgba(0,0,0,.05)'; g.fillRect(0, y + 2.5, 256, 7); } },
  board(g) { for (let x = 0; x < 256; x += 42.67) { g.fillStyle = 'rgba(0,0,0,.28)'; g.fillRect(x + 6, 0, 2.5, 256); g.fillStyle = 'rgba(0,0,0,.12)'; g.fillRect(x, 0, 1.5, 256); } },
  brick(g, r) { g.fillStyle = '#ddd4c8'; g.fillRect(0, 0, 256, 256); for (let j = 0; j < 16; j++) for (let i = -1; i < 8; i++) { const k = 175 + r() * 70; g.fillStyle = `rgb(${k},${k},${k})`; g.fillRect(i * 32 + (j % 2 ? 16 : 0) + 1, j * 16 + 1, 30, 14); } },
  stone(g, r) { g.fillStyle = '#9a9a9a'; g.fillRect(0, 0, 256, 256); for (let j = 0; j < 8; j++) { let x = -r() * 30; while (x < 256) { const w = 28 + r() * 40, k = 190 + r() * 65; g.fillStyle = `rgb(${k},${k},${k})`; g.fillRect(x + 1.5, j * 32 + 1.5, Math.min(w - 3, 256 - x), 29); x += w; } } },
  shingle(g, r) { for (let j = 0; j < 12; j++) for (let i = -1; i < 12; i++) { const k = 195 + r() * 60; g.fillStyle = `rgb(${k},${k},${k})`; g.fillRect(i * 21.33 + (j % 2 ? 10.6 : 0), j * 21.33, 20, 21); g.fillStyle = 'rgba(0,0,0,.3)'; g.fillRect(i * 21.33 + (j % 2 ? 10.6 : 0), j * 21.33 + 19, 21, 2.5); } },
  slate(g, r) { PAINTERS.shingle(g, r); },
  tile(g) { for (let j = 0; j < 8; j++) for (let i = 0; i < 12; i++) { const x = i * 21.33, q = g.createLinearGradient(x, 0, x + 21.33, 0); q.addColorStop(0, '#777'); q.addColorStop(.5, '#fff'); q.addColorStop(1, '#777'); g.fillStyle = q; g.fillRect(x, j * 32, 21.33, 32); g.fillStyle = 'rgba(0,0,0,.3)'; g.fillRect(x, j * 32 + 28, 21.33, 4); } },
  metal(g) { for (let x = 0; x < 256; x += 42.67) { g.fillStyle = 'rgba(0,0,0,.3)'; g.fillRect(x, 0, 2, 256); g.fillStyle = 'rgba(0,0,0,.1)'; g.fillRect(x + 2, 0, 4, 256); } },
  thatch(g, r) { for (let i = 0; i < 2600; i++) { const k = 120 + r() * 135; g.strokeStyle = `rgba(${k},${k},${k},.7)`; const x = r() * 256, y = r() * 256; g.beginPath(); g.moveTo(x, y); g.lineTo(x + r() * 6 - 3, y + 18); g.stroke(); } },
  grass(g, r) { for (let i = 0; i < 3500; i++) { const k = 150 + r() * 105; g.fillStyle = `rgba(${k},${k},${k},.6)`; g.fillRect(r() * 256, r() * 256, 2, 4); } },
  stucco(g, r) { for (let i = 0; i < 3000; i++) { g.fillStyle = `rgba(0,0,0,${r() * .07})`; g.fillRect(r() * 256, r() * 256, 3, 3); } },
  concrete(g, r) { PAINTERS.stucco(g, r); g.strokeStyle = 'rgba(0,0,0,.25)'; g.lineWidth = 2; g.strokeRect(0, 0, 256, 128); g.strokeRect(0, 128, 256, 128); g.fillStyle = 'rgba(0,0,0,.3)'; for (const x of [30, 226]) for (const y of [30, 98, 158, 226]) { g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); } },
  log(g) { for (let y = 0; y < 256; y += 32) { const q = g.createLinearGradient(0, y, 0, y + 32); q.addColorStop(0, '#555'); q.addColorStop(.35, '#fff'); q.addColorStop(.8, '#bbb'); q.addColorStop(1, '#444'); g.fillStyle = q; g.fillRect(0, y, 256, 32); } },
  wood(g, r) { for (let i = 0; i < 12; i++) { const k = 205 + r() * 50, y = i * 21.33; g.fillStyle = `rgb(${k},${k},${k})`; g.fillRect(0, y, 256, 21.33); g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(0, y, 256, 1.5); g.fillRect(r() * 250, y, 1.5, 21); } },
  floortile(g) { g.fillStyle = 'rgba(0,0,0,.22)'; for (let i = 0; i < 256; i += 64) { g.fillRect(i, 0, 3, 256); g.fillRect(0, i, 256, 3); } },
  carpet(g, r) { for (let i = 0; i < 5000; i++) { g.fillStyle = `rgba(0,0,0,${r() * .13})`; g.fillRect(r() * 256, r() * 256, 2, 2); } },
};
class Materials {
  constructor() { this.m = {}; this.night = 0; }
  get(k) {
    if (this.m[k]) return this.m[k];
    let m;
    if (k === 'glass') m = new THREE.MeshStandardMaterial({ color: 0x8fb0bc, roughness: .04, metalness: .5, envMapIntensity: 1.2, transparent: true, opacity: .52, depthWrite: false, side: THREE.DoubleSide, emissive: 0xffb65c, emissiveIntensity: 0 });
    else if (k === 'water') m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .08, metalness: .25 });
    else if (k === 'pool') m = new THREE.MeshStandardMaterial({ color: 0x2f9cc4, roughness: .07, metalness: .2, transparent: true, opacity: .55, depthWrite: false, side: THREE.DoubleSide });
    else if (k === 'mesh') m = new THREE.MeshLambertMaterial({ color: 0x3a4146, transparent: true, opacity: .2, depthWrite: false, side: THREE.DoubleSide });
    else if (k === 'lens') m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .05, metalness: .1, transparent: true, opacity: .42, depthWrite: false, side: THREE.DoubleSide });
    else m = k.startsWith('cast:') && window.HomeShape ? HomeShape.mat(k) : surface(k);
    return this.m[k] = m;
  }
}

/* ---------- collects boxes, quads and round shapes, then merges them ---------- */
class Kit {
  constructor(fine = 0) { this.m = {}; this.fine = fine; } // fine: 0 plain, 1 rounded edges, 2 every small thing
  buf(k) { return this.m[k] || (this.m[k] = { p: [], n: [], c: [], u: [], i: [] }); }
  quad(k, col, a, b, c, d, hint, uv) { // corners in order; hint = roughly which way it faces
    const o = this.buf(k), n = V().subVectors(b, a).cross(V().subVectors(d, a)); if (n.lengthSq() < 1e-9) n.crossVectors(V().subVectors(c, b), V().subVectors(d, b));
    if (n.lengthSq() < 1e-9) return; n.normalize(); const flip = n.dot(hint) < 0; if (flip) n.negate();
    const s = o.p.length / 3, cl = lin(col), ax = Math.abs(n.x), ay = Math.abs(n.y), az = Math.abs(n.z);
    [a, b, c, d].forEach((v, i) => { o.p.push(v.x, v.y, v.z); o.n.push(n.x, n.y, n.z); o.c.push(cl.r, cl.g, cl.b); if (uv) o.u.push(uv[i][0] / TILE, uv[i][1] / TILE); else if (ay > ax && ay > az) o.u.push(v.x / TILE, v.z / TILE); else if (ax > az) o.u.push(v.z / TILE, v.y / TILE); else o.u.push(v.x / TILE, v.y / TILE); });
    o.i.push(...(flip ? [s, s + 2, s + 1, s, s + 3, s + 2] : [s, s + 1, s + 2, s, s + 2, s + 3]));
  }
  /* a box a by b by c placed by a matrix, edges eased */
  block(k, col, a, b, c, M, r) { if (Math.min(a, b, c) < 1e-5) return; roundBox(this.buf(k), k.split('|')[1], col, 0, 0, 0, a / 2, b / 2, c / 2, r ?? this.ease(k, a, b, c), null, M); }
  /* sheets that meet edge to edge stay square, so no groove shows where they join */
  ease(k, a, b, c) { return !this.fine || /^([scrie]|glass|ground)\|/.test(k) ? 0 : k[0] === 'w' ? Math.min(.011, Math.min(a, b, c) * .2) : Math.min(.05, Math.min(a, b, c) * .16); }
  box(k, col, x0, y0, z0, x1, y1, z1, top) {
    const thin = Math.min(x1 - x0, y1 - y0, z1 - z0), tex = k.slice(k.indexOf('|') + 1); if (thin < (this.fine ? 1e-4 : .001)) return; const ez = this.ease(k, x1 - x0, y1 - y0, z1 - z0); if (ez || LAID[tex]) return roundBox(this.buf(k), tex, col, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2, ez, top);
    const o = this.buf(k), cl = lin(col), tc = lin(top || col);
    const f = (n, pts, c) => { const s = o.p.length / 3; for (const [x, y, z] of pts) { o.p.push(x, y, z); o.n.push(...n); o.c.push(c.r, c.g, c.b); o.u.push((n[0] ? z : x) / TILE, (n[1] ? z : y) / TILE); } o.i.push(s, s + 1, s + 2, s, s + 2, s + 3); };
    f([0, 0, 1], [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], cl); f([0, 0, -1], [[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]], cl);
    f([1, 0, 0], [[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]], cl); f([-1, 0, 0], [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], cl);
    f([0, 1, 0], [[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]], tc); f([0, -1, 0], [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]], cl);
  }
  geo(k, col, g, mtx, su = 1, sv = 1) {
    const o = this.buf(k), s = o.p.length / 3, cl = lin(col); if (mtx) g.applyMatrix4(mtx); const p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv;
    const lay = LAID[k.slice(k.indexOf('|') + 1)]; let A = 0; if (lay) { g.computeBoundingBox(); const q = g.boundingBox.getSize(V()).toArray(); A = q.indexOf(Math.max(...q)); }
    for (let i = 0; i < p.count; i++) { o.p.push(p.getX(i), p.getY(i), p.getZ(i)); o.n.push(n.getX(i), n.getY(i), n.getZ(i)); o.c.push(cl.r, cl.g, cl.b); if (lay) { const q = [p.getX(i), p.getY(i), p.getZ(i)], N = [n.getX(i), n.getY(i), n.getZ(i)].map(Math.abs), B = [(A + 1) % 3, (A + 2) % 3].sort((a, b) => N[a] - N[b])[0]; o.u.push(q[A] / lay[0], q[B] / lay[1]); } else o.u.push(u ? u.getX(i) * su : 0, u ? u.getY(i) * sv : 0); }
    if (g.index) for (let i = 0; i < g.index.count; i++) o.i.push(g.index.getX(i) + s); else for (let i = 0; i < p.count; i++) o.i.push(i + s);
    g.dispose();
  }
  cyl(k, col, x, y, z, r0, r1, h, seg = 12) { this.geo(k, col, new THREE.CylinderGeometry(r1, r0, h, seg), new THREE.Matrix4().makeTranslation(x, y + h / 2, z), 2 * Math.PI * Math.max(r0, r1) / TILE, h / TILE); }
  ball(k, col, x, y, z, rx, ry = rx, rz = rx, d = 1) { this.geo(k, col, new THREE.IcosahedronGeometry(1, d), new THREE.Matrix4().makeScale(rx, ry, rz).setPosition(x, y, z)); }
  flush(mats) {
    const g = new THREE.Group();
    for (const k in this.m) {
      const o = this.m[k]; if (!o.i.length) continue; const [part, tex] = k.split('|'), b = new THREE.BufferGeometry();
      b.setAttribute('position', new THREE.Float32BufferAttribute(o.p, 3)); b.setAttribute('normal', new THREE.Float32BufferAttribute(o.n, 3)); b.setAttribute('color', new THREE.Float32BufferAttribute(o.c, 3)); b.setAttribute('uv', new THREE.Float32BufferAttribute(o.u, 2)); b.setIndex(o.i);
      const m = new THREE.Mesh(b, mats.get(tex)); m.userData.part = part; m.castShadow = !/^(glass|pool|mesh)$/.test(tex) && part !== 'glass' && part !== 'ground' && part !== 'far'; m.receiveShadow = part !== 'far' && part !== 'glass'; g.add(m);
    }
    return g;
  }
}

/* ---------- furniture, drawn with its back at -z ---------- */
const HIGH = { sofa: 2.8, armchair: 2.9, coffee: 1.4, tv: 4.4, fireplace: 4.5, fridge: 6, bed: 2, single: 2, dresser: 2.9, roundtable: 2.5, desk: 4.1, toilet: 2.8, vanity: 2.8, tub: 1.8, shower: 6.8 }; // how tall each one is
function drawItem(kit, it, d, y, H, top) {
  const [, W, D] = ITEMS[it.k], cs = [1, 0, -1, 0][it.r], sn = [0, 1, 0, -1][it.r], w = W / 2, q = D / 2, wood = d.wood, dark = shade(wood, .7), fab = d.fabric, acc = d.accent, P = 'item|plain', white = '#f6f6f4', steel = '#b9bec3', ink = '#26282b';
  const at = (x, z) => [it.x + x * cs + z * sn, it.z - x * sn + z * cs];
  const b = (x0, y0, z0, x1, y1, z1, c, k = P) => { const [p, r] = at(x0, z0), [s, t] = at(x1, z1); kit.box(k, c, Math.min(p, s), y + y0, Math.min(r, t), Math.max(p, s), y + y1, Math.max(r, t)); };
  const c = (x, y0, z, r0, r1, h, col, k = P, sg = 12) => { const [p, r] = at(x, z); kit.cyl(k, col, p, y + y0, r, r0, r1, h, sg); };
  const o = (x, y0, z, rx, ry, rz, col) => { const [p, r] = at(x, z); kit.ball(P, col, p, y + y0, r, it.r % 2 ? rz : rx, ry, it.r % 2 ? rx : rz); };
  const legs = (h, col, i = .15) => { for (const a of [-1, 1]) for (const e of [-1, 1]) b(a * (w - i) - .1, 0, e * (q - i) - .1, a * (w - i) + .1, h, e * (q - i) + .1, col); };
  const chair = (x, z, dir, axis = 'z') => { // seat facing the table
    b(x - .75, 1.35, z - .75, x + .75, 1.55, z + .75, wood); for (const a of [-.65, .65]) for (const e of [-.65, .65]) b(x + a - .07, 0, z + e - .07, x + a + .07, 1.4, z + e + .07, dark);
    axis === 'z' ? b(x - .75, 1.5, z + dir * .7 - .07, x + .75, 3, z + dir * .7 + .07, wood) : b(x + dir * .7 - .07, 1.5, z - .75, x + dir * .7 + .07, 3, z + .75, wood);
  };
  if (NICE[it.k]) { const t = new Kit(kit.fine || (detail.v ? 1 : 0)); NICE[it.k](t, w, q, HIGH[it.k] || 3, { wood, fabric: fab, accent: acc, paint: d.paint, H }); return pour(kit, t, new THREE.Matrix4().makeRotationY(it.r * Math.PI / 2).setPosition(it.x, y, it.z), 'item'); }
  switch (it.k) {
    case 'sofa': b(-w, .3, -q, w, 1.3, q, fab); b(-w, 1.3, -q, w, 2.7, -q + .8, fab); for (const a of [-1, 1]) b(a > 0 ? w - .6 : -w, 1.3, -q, a > 0 ? w : -w + .6, 2, q, fab); for (const a of [-1, 1]) { b(a > 0 ? .04 : -w + .65, 1.3, -q + .8, a > 0 ? w - .65 : -.04, 1.65, q + .05, shade(fab, 1.12)); b(a * 2 - .55, 1.6, -q + .8, a * 2 + .55, 2.5, -q + 1.1, acc); } break;
    case 'armchair': b(-w, .4, -q, w, 1.4, q, acc); b(-w, 1.4, -q, w, 2.9, -q + .7, acc); b(-w, 1.4, -q, -w + .5, 2.1, q, acc); b(w - .5, 1.4, -q, w, 2.1, q, acc); break;
    case 'coffee': b(-w, 1.2, -q, w, 1.4, q, wood); legs(1.2, dark); break;
    case 'tv': b(-w, .3, -q, w, 1.6, q, wood); b(-w + .4, 2, -.1, w - .4, 4.4, .08, ink, 'item|gloss'); b(-.4, 1.6, -.2, .4, 2, .2, ink); break;
    case 'rug': b(-w, .02, -q, w, .08, q, mix(acc, '#ffffff', .25), 'item|carpet'); b(-w + .5, .08, -q + .5, w - .5, .1, q - .5, mix(fab, '#ffffff', .45), 'item|carpet'); break;
    case 'fireplace': b(-w, 0, -q, w, 4.4, q - .3, '#b6aea2', 'item|stone'); b(-w * .8, 4.6, -q, w * .8, H, 0, '#b6aea2', 'item|stone'); b(-w - .2, 4.4, -q, w + .2, 4.7, q, wood); b(-1.4, .4, q - .3, 1.4, 2.9, q - .22, '#1b1512'); for (const x of [-.6, 0, .6]) c(x, .5, q - .15, .28, 0, x ? 1 : 1.5, '#ff8a2b', P, 5); break;
    case 'bookcase': b(-w, 0, -q, w, 6.6, -q + .1, dark); for (const x of [-w, w - .12]) b(x, 0, -q, x + .12, 6.6, q, wood); for (let s = 0; s < 6; s++) { b(-w, s * 1.28, -q, w, s * 1.28 + .12, q, wood); if (s < 5) { let x = -w + .2, i = s * 3; while (x < w - .6) { const t = .16 + (i * 7 % 5) * .05; b(x, s * 1.28 + .12, -q + .15, x + t, s * 1.28 + .8 + (i * 5 % 4) * .08, q - .2, [acc, fab, '#d8c9a8', '#3f4a55', '#7a8f6a'][i % 5]); x += t + .03; i++; if (i % 9 === 0) x += .5; } } } break;
    case 'plant': c(0, 0, 0, .5, .65, 1.1, '#c98b62'); o(0, 2.4, 0, .85, 1.3, .85, '#5d8a4e'); o(.3, 3.3, .1, .55, .8, .55, '#74a35c'); break;
    case 'lamp': c(0, 0, 0, .5, .5, .1, ink); c(0, 0, 0, .05, .05, 4.8, ink); c(0, 4.6, 0, .7, .45, 1, '#ffe9b8'); break;
    case 'piano': b(-w, .1, -q, w, 4, -q + 1.1, ink, 'item|gloss'); b(-w, 1.9, -q + 1.1, w, 2.3, .2, ink, 'item|gloss'); b(-w + .2, 2.3, -q + 1.2, w - .2, 2.36, .1, white); b(-1.2, 1.3, .5, 1.2, 1.6, q, acc); b(-1.1, 0, .6, 1.1, 1.3, q - .1, ink); break;
    case 'table': b(-w + .8, 2.35, -1.6, w - .8, 2.55, 1.6, wood); for (const a of [-1, 1]) for (const e of [-1, 1]) b(a * 2.3 - .12, 0, e * 1.3 - .12, a * 2.3 + .12, 2.35, e * 1.3 + .12, dark); for (const x of [-1.6, 0, 1.6]) { chair(x, -2.35, -1); chair(x, 2.35, 1); } c(0, 2.55, 0, .25, .35, .7, acc); break;
    case 'roundtable': c(0, 2.3, 0, 1.5, 1.5, .18, wood, P, 20); c(0, 0, 0, .7, .15, 2.3, dark); chair(-1.7, 0, -1, 'x'); chair(1.7, 0, 1, 'x'); break;
    case 'counter': b(-w, .3, -q, w, 2.9, q - .1, mix(d.paint, wood, .45)); b(-w, 2.9, -q, w, 3.05, q, '#e9e7e2', 'item|gloss'); b(-1.1, 3.06, -.5, .9, 3.08, .55, steel, 'item|gloss'); b(-.15, 3.05, -.85, 0, 4, -.7, steel, 'item|gloss'); b(-w, 4.9, -q, w, 7.2, -q + 1.1, mix(d.paint, wood, .45)); for (let x = -w + 1.5; x < w; x += 1.5) b(x - .02, .4, q - .1, x + .02, 2.8, q - .07, dark); break;
    case 'stove': b(-w, 0, -q, w, 3, q - .05, steel, 'item|gloss'); b(-w + .3, .9, q - .05, w - .3, 2.1, q, ink, 'item|gloss'); for (const x of [-.65, .65]) for (const z of [-.45, .5]) c(x, 3, z, .38, .38, .06, ink); b(-w, 5.3, -q, w, 5.9, .3, steel, 'item|gloss'); b(-.5, 5.9, -q, .5, H, -q + .9, steel, 'item|gloss'); break;
    case 'fridge': b(-w, 0, -q, w, 6, q - .1, '#cfd3d6', 'item|gloss'); b(-w, 2.2, q - .12, w, 2.26, q - .08, ink); b(w - .4, 2.6, q - .1, w - .3, 4.6, q + .05, ink); break;
    case 'island': b(-w, 0, -q + .1, w, 2.9, .6, acc); b(-w - .1, 2.9, -q, w + .1, 3.08, 1.2, '#e9e7e2', 'item|gloss'); for (const x of [-2, 0, 2]) { c(x, 0, 1.6, .5, .1, 2.1, dark); c(x, 2.1, 1.6, .55, .55, .18, wood); } break;
    case 'bed': case 'single': { const m = it.k === 'bed' ? 2.6 : w - .1; b(-m, .4, -q + .2, m, 1.1, q, wood); b(-m, 0, -q, m, 3.7, -q + .25, wood); b(-m + .1, 1.1, -q + .25, m - .1, 1.9, q - .1, white); b(-m, 1.3, -q + 2.3, m, 2.02, q, acc); b(-m, 1.95, -q + 2.1, m, 2.06, -q + 3, white); for (const x of m > 2 ? [-1.25, 1.25] : [0]) b(x - 1, 1.9, -q + .4, x + 1, 2.35, -q + 1.7, white); if (m > 2) for (const a of [-1, 1]) { b(a * 3.2 - .5, 0, -q, a * 3.2 + .5, 1.8, -q + 1.2, wood); c(a * 3.2, 1.8, -q + .6, .1, .1, .7, ink); c(a * 3.2, 2.4, -q + .6, .4, .25, .6, '#ffe9b8'); } break; }
    case 'wardrobe': b(-w, 0, -q, w, 7, q, wood); b(-.03, .3, q, .03, 6.8, q + .02, ink); for (const x of [-.25, .2]) b(x, 3, q, x + .06, 4, q + .08, steel); break;
    case 'dresser': b(-w, .3, -q, w, 2.9, q, wood); for (const v of [1.1, 1.95]) b(-w, v, q, w, v + .04, q + .02, ink); b(-1.2, 3.3, -q, 1.2, 5.8, -q + .1, '#cfe0e4', 'item|gloss'); break;
    case 'desk': b(-w, 2.3, -q, w, 2.45, -q + 2.1, wood); for (const x of [-w, w - .15]) b(x, 0, -q, x + .15, 2.3, -q + 2, dark); b(-1.1, 2.9, -q + .4, 1.1, 4.1, -q + .48, ink, 'item|gloss'); b(-.1, 2.45, -q + .4, .1, 3, -q + .5, ink); b(-.8, 1.5, .5, .8, 1.75, 1.9, fab); b(-.7, 1.75, 1.75, .7, 3.4, 1.95, fab); c(0, 0, 1.2, .8, .1, 1.5, ink); break;
    case 'toilet': b(-w, 1.2, -q, w, 2.8, -q + .7, white); c(0, 0, .3, .45, .75, 1.35, white); c(0, 1.35, .3, .78, .78, .1, white); break;
    case 'vanity': b(-w, .3, -q, w, 2.6, q - .1, wood); b(-w, 2.6, -q, w, 2.75, q, white, 'item|gloss'); c(0, 2.75, .1, .4, .6, .3, white, 'item|gloss'); b(-w + .2, 3.7, -q, w - .2, 6.4, -q + .1, '#cfe0e4', 'item|gloss'); break;
    case 'tub': b(-w, 0, -q, w, 1.8, -q + .3, white); b(-w, 0, q - .3, w, 1.8, q, white); b(-w, 0, -q, -w + .4, 1.8, q, white); b(w - .4, 0, -q, w, 1.8, q, white); b(-w + .4, 0, -q + .3, w - .4, 1.3, q - .3, '#a9d6df', 'item|gloss'); break;
    case 'shower': b(-w, 0, -q, w, .25, q, white); b(-w, .25, q - .06, w, 6.8, q, '#9fc0cc', 'glass|glass'); b(-.05, 3, -q, .05, 6.9, -q + .1, steel); b(-.3, 6.8, -q, .3, 6.95, -q + 1, steel); break;
    case 'washer': for (const a of [-1.2, 1.2]) { b(a - 1.15, 0, -q, a + 1.15, 3, q, white); const [p, r] = at(a, q); kit.geo(P, '#5d6a73', new THREE.CylinderGeometry(.7, .7, .1, 18), new THREE.Matrix4().makeRotationY(it.r * Math.PI / 2).multiply(new THREE.Matrix4().makeRotationX(Math.PI / 2)).setPosition(p, y + 1.6, r)); } break;
    case 'stairs': if (top) { b(-w, .02, -q, w, .06, q, '#2b2520'); for (let x = -w; x <= w; x += 1.1) b(x - .06, 0, q - .1, x + .06, 3, q, wood); b(-w, 3, q - .15, w, 3.2, q + .05, wood); } else { const n = 12; for (let i = 0; i < n; i++) b(-w + i * W / n, 0, -q, -w + (i + 1) * W / n, (i + 1) * H / n, q, i % 2 ? wood : shade(wood, .93)); } break;
    case 'pooltable': b(-w, 2, -q, w, 2.9, q, wood); b(-w + .4, 2.9, -q + .4, w - .4, 2.93, q - .4, '#2f7a5a'); for (const a of [-1, 1]) for (const e of [-1, 1]) b(a * (w - .6) - .25, 0, e * (q - .6) - .25, a * (w - .6) + .25, 2, e * (q - .6) + .25, dark); for (const [x, z, col] of [[-1.8, 0, white], [1.5, 0, '#c8302b'], [1.9, .25, '#e6b52c'], [1.9, -.25, '#2b4f9a']]) o(x, 3.05, z, .13, .13, .13, col); break;
    case 'treadmill': b(-w, 0, -q, w, .6, q, ink); b(-w + .4, .6, -q + 1, w - .4, .65, q, '#45494d'); for (const x of [-w, w - .15]) b(x, .6, -q + .6, x + .15, 4, -q + .8, steel); b(-w, 3.8, -q + .3, w, 4.5, -q + .7, ink); break;
    case 'weights': b(-.5, 1.3, -q, .5, 1.6, q, ink); for (const z of [-1.6, 1.6]) b(-.1, 0, z - .1, .1, 1.3, z + .1, steel); b(-w, 3.1, -1.3, w, 3.2, -1.2, steel); for (const x of [-1.9, 1.75]) b(x, 2.3, -2.1, x + .15, 4, -.4, ink); for (const x of [-1.1, 1]) b(x, 0, -1.4, x + .1, 3.1, -1.2, steel); break;
    case 'car': b(-w + .3, 1, -q, w - .3, 2.8, q, acc, 'item|gloss'); b(-w + .7, 2.8, -q + 2.2, w - .7, 4.5, q - 4.6, '#2b343b', 'item|gloss'); b(-w + .7, 4.5, -q + 2.4, w - .7, 4.65, q - 5, acc, 'item|gloss'); for (const a of [-1, 1]) for (const z of [-q + 2.8, q - 2.8]) b(a * (w - .55) - .4, 0, z - 1.05, a * (w - .55) + .4, 2, z + 1.05, ink); for (const x of [-2, 2]) b(x - .5, 2, q, x + .5, 2.4, q + .05, '#fff3cf'); break;
    case 'bench': b(-w, 1.4, -q, w, 1.7, q, wood); legs(1.4, dark); b(-w + .2, 1.7, -q + .1, w - .2, 1.95, q - .1, acc); break;
  }
}

/* ---------- roofs ---------- */
function roofOver(kit, d, r, y, o, minor, walls, api) { // o = overhang per side {l,r,b,f}
  const W = r.x1 - r.x0, D = r.z1 - r.z0, cap = minor ? (Math.min(W, D) < 12 ? 3 : 7.5) : 99, tex = d.roofMat === 'grass' ? 'grass' : d.roofMat, RK = 'roof|' + tex, col = d.roofCol, up = V(0, 1, 0);
  let type = d.roof; if (minor && ['dome', 'butterfly', 'battlement'].includes(type)) type = 'flat';
  const panel = (a, b, c, e, n) => { if (!d.solar || api.solar) return; api.solar = true; const L = (s, t) => a.clone().lerp(b, s).lerp(e.clone().lerp(c, s), t).addScaledVector(n, .3); for (let i = 0; i < 5; i++) for (let j = 0; j < 2; j++) { const s = .15 + i * .14, t = .2 + j * .3; kit.quad('roof|gloss', '#1d2f55', L(s, t), L(s + .13, t), L(s + .13, t + .28), L(s, t + .28), n); } };
  if (['flat', 'battlement', 'dome'].includes(type)) {
    const e = type === 'flat' ? 1 : 0; kit.box(RK, d.trim, r.x0 - o.l * e, y, r.z0 - o.b * e, r.x1 + o.r * e, y + .9, r.z1 + o.f * e, col); api.top = Math.max(api.top, y + 1);
    if (type === 'dome') { const h = Math.min(W, D) * .42; kit.geo('roof|gloss', col, new THREE.SphereGeometry(1, 36, 14, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.Matrix4().makeScale(W / 2 * .97, h, D / 2 * .97).setPosition((r.x0 + r.x1) / 2, y + .8, (r.z0 + r.z1) / 2)); api.top = y + h; }
    else panel(V(r.x0, y + 1.6, r.z0 + 2), V(r.x1, y + 1.6, r.z0 + 2), V(r.x1, y + .9, r.z1 - 2), V(r.x0, y + .9, r.z1 - 2), up);
    return;
  }
  const X0 = r.x0 - o.l, X1 = r.x1 + o.r, Z0 = r.z0 - o.b, Z1 = r.z1 + o.f, hipish = ['hip', 'mansard', 'pagoda'].includes(type);
  const interp = (P, u) => { for (let i = 1; i < P.length; i++) if (u <= P[i][0] || i === P.length - 1) { const [a, b] = [P[i - 1], P[i]]; return a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0] || 1); } return P[P.length - 1][1]; };
  if (hipish) {
    const s = Math.min(X1 - X0, Z1 - Z0) / 2; let h = Math.min(cap, s * d.pitch), P;
    if (type === 'hip') P = [[0, 0], [s, h]];
    else if (type === 'mansard') { const q = Math.min(2.6, s * .4), m = minor ? 3 : 8; P = [[0, 0], [q, m], [s, m + (s - q) * .18]]; }
    else P = [[0, 0], [s * .15, h * .05], [s * .35, h * .22], [s * .6, h * .5], [s * .85, h * .85], [s, h * 1.08]];
    const y0 = y - interp(P, Math.max(o.l, o.r, o.b, o.f) - .62); api.top = Math.max(api.top, y0 + P[P.length - 1][1]);
    const loop = ([i, h]) => [V(X0 + i, y0 + h, Z0 + i), V(X1 - i, y0 + h, Z0 + i), V(X1 - i, y0 + h, Z1 - i), V(X0 + i, y0 + h, Z1 - i)];
    let run = 0;
    for (let k = 1; k < P.length; k++) {
      const a = loop(P[k - 1]), b = loop(P[k]), len = Math.hypot(P[k][0] - P[k - 1][0], P[k][1] - P[k - 1][1]);
      [[0, 1, V(0, .3, -1), 'x'], [1, 2, V(1, .3, 0), 'z'], [2, 3, V(0, .3, 1), 'x'], [3, 0, V(-1, .3, 0), 'z']].forEach(([i, j, n, ax]) => { const n2 = n.clone().setY(1); kit.quad(RK, col, a[i], a[j], b[j], b[i], n2, [[a[i][ax], run], [a[j][ax], run], [b[j][ax], run + len], [b[i][ax], run + len]]); if (i === 2 && !minor && k === P.length - 1) panel(a[3], a[2], b[2], b[3], V(0, .8, .6)); });
      run += len;
    }
    const e0 = y0 - .5, e1 = y0 + .04, T = 'trim|plain', t = d.trim;
    if (o.b) kit.box(T, t, X0, e0, Z0, X1, e1, r.z0); if (o.f) kit.box(T, t, X0, e0, r.z1, X1, e1, Z1); if (o.l) kit.box(T, t, X0, e0, r.z0, r.x0, e1, r.z1); if (o.r) kit.box(T, t, r.x1, e0, r.z0, X1, e1, r.z1);
    return;
  }
  // ridge roofs: one profile pushed along the ridge
  const alongX = type === 'aframe' ? false : W >= D, [U0, U1, oL, oR, N0, N1, n0, n1] = alongX ? [Z0, Z1, o.b, o.f, X0, X1, o.l, o.r] : [X0, X1, o.l, o.r, Z0, Z1, o.b, o.f];
  const S = U1 - U0, s = S / 2; let h = Math.min(cap, s * d.pitch), P;
  if (type === 'shed') { h = Math.min(cap, S * Math.min(d.pitch, .25)); P = [[0, 0], [S, h]]; }
  else if (type === 'butterfly') { h = s * Math.min(d.pitch, .3); P = [[0, h], [s, 0], [S, h]]; }
  else if (type === 'gambrel') { const a = Math.min(cap * .6, s * .62), b = a + s * .3; P = [[0, 0], [s * .35, a], [s, b], [S - s * .35, a], [S, 0]]; }
  else if (type === 'barrel') { P = []; for (let i = 0; i <= 14; i++) { const t = Math.PI * i / 14; P.push([s - Math.cos(t) * s, Math.sin(t) * Math.min(cap, s * .62)]); } }
  else P = [[0, 0], [s, h], [S, 0]];
  const y0 = y - Math.min(interp(P, oL - .62), interp(P, S - oR + .62)), at = (u, v, h) => alongX ? V(v, y0 + h, U0 + u) : V(U0 + u, y0 + h, v), wk = 'wall|' + d.wallMat2, T = 'trim|plain', TH = .5;
  api.top = Math.max(api.top, y0 + Math.max(...P.map(p => p[1])));
  let run = 0; const out = alongX ? V(1, 0, 0) : V(0, 0, 1), neg = out.clone().negate(), side = alongX ? V(0, 0, 1) : V(1, 0, 0);
  for (let k = 1; k < P.length; k++) {
    const [a, ha] = P[k - 1], [b, hb] = P[k], len = Math.hypot(b - a, hb - ha), q = [at(a, N0, ha), at(a, N1, ha), at(b, N1, hb), at(b, N0, hb)];
    const vs = a < s ? [run, run + len] : [run + len, run]; kit.quad(RK, col, ...q, up, [[N0, vs[0]], [N1, vs[0]], [N1, vs[1]], [N0, vs[1]]]);
    const lo = q.map(p => p.clone().setY(p.y - TH)); kit.quad(T, shade(d.trim, .85), ...lo, V(0, -1, 0));
    kit.quad(T, d.trim, q[0], q[3], lo[3], lo[0], neg); kit.quad(T, d.trim, q[1], q[2], lo[2], lo[1], out);
    if (k === 1) kit.quad(T, d.trim, q[0], q[1], lo[1], lo[0], side.clone().negate()); if (k === P.length - 1) kit.quad(T, d.trim, q[3], q[2], lo[2], lo[3], side);
    if (!minor && k === P.length - 1 && type !== 'aframe') panel(q[3], q[2], q[1], q[0], V(0, .8, alongX ? .6 : 0));
    // end walls
    const c0 = Math.max(a, oL), c1 = Math.min(b, S - oR);
    if (c1 > c0) { const h0 = interp(P, c0), h1 = interp(P, c1), f = y - y0; for (const [v, n] of [[N0 + n0 - .4, neg], [N1 - n1 + .4, out]]) kit.quad(wk, d.wallCol2, at(c0, v, f), at(c1, v, f), at(c1, v, Math.max(f, h1 - .05)), at(c0, v, Math.max(f, h0 - .05)), n); }
  }
  for (const [u, n] of [[oL, side.clone().negate()], [S - oR, side]]) { const e = u === oL ? u - .4 : u + .4, hh = interp(P, e) - .06; if (y0 + hh > y + .2) kit.quad(wk, d.wallCol2, at(e, N0 + n0 - .4, y - y0), at(e, N1 - n1 + .4, y - y0), at(e, N1 - n1 + .4, hh), at(e, N0 + n0 - .4, hh), n); }
  if (type === 'aframe' && !minor) for (const [v, n] of [[N0 + n0, neg], [N1 - n1, out]]) for (const [u, e] of [[oL, 0], [S - oR, S]]) kit.quad(wk, d.wallCol2, at(u, v, y - y0), at(u, v, -y0 + .05), at(e, v, 0), at(e, v, 0), n); // triangles beside the walls
  if (d.timber && !minor && type === 'gable') { const v = N1 - n1 + .5; for (let u = oL + 3; u < S - oR; u += 3.5) { const hh = interp(P, u) - .5, p = at(u, v, 0); if (y0 + hh > y + .5) kit.box(T, d.trim, p.x - .3, y, p.z - .3, p.x + .3, y0 + hh, p.z + .12); } }
}

/* ---------- the whole home ---------- */
function buildHome(d, mats) {
  const an = analyse(d), root = new THREE.Group(), H = d.height, LH = an.LH, B = d.base, api = { top: 0, solar: false }, solids = [], lv = [];
  const wallOf = f => f ? [d.wallMat2, d.wallCol2] : [d.wallMat, d.wallCol], add = (kit, tag) => { const g = kit.flush(mats); g.userData = tag; root.add(g); return g; };
  const site = new Kit(), doors = new Kit(), T = 'trim|plain';
  const top = B + an.nF * LH - 1;
  for (let f = 0; f < an.nF; f++) {
    const kit = new Kit(), its = new Kit(), roof = new Kit(), ceil = new Kit(), y = B + f * LH, { g, runs } = an.floors[f], sol = []; solids.push(sol);
    d.rooms.forEach((r, i) => { // floors and ceilings
      if (r.f !== f) return;
      const bare = r.type === 'garage', m = r.floorMat || (bare ? 'concrete' : r.type === 'bath' || r.type === 'laundry' ? 'tile' : d.floorMat), key = { tile: 'floortile', stone: 'stone', wood: 'wood', carpet: 'carpet', concrete: 'stucco' }[m], col = { tile: '#e3e1db', stone: '#c4bcae', wood: mix(d.wood, '#ffffff', .22), carpet: mix(d.fabric, '#ffffff', .5), concrete: '#b9b8b4' }[m];
      let n = 0; for (let z = r.z; z < r.z + r.d; z++) for (let x = r.x; x < r.x + r.w; x++) if (cell(g, x, z) === i + 1) n++;
      const xs = [], zs = []; for (let x = r.x; x <= r.x + r.w; x++) xs.push(x); for (let z = r.z; z <= r.z + r.d; z++) zs.push(z);
      const rects = n === r.w * r.d ? [{ x0: r.x, x1: r.x + r.w, z0: r.z, z1: r.z + r.d }] : n ? cover((x, z) => cell(g, x, z) === i + 1, xs, zs) : [];
      for (const q of rects) { kit.box('floor|' + key, col, q.x0, y - 1, q.z0, q.x1, y, q.z1); ceil.box('ceiling|plain', '#fbfaf7', q.x0, y + H - .06, q.z0, q.x1, y + H - .01, q.z1); }
    });
    const cut = '#57504a';
    for (const r of runs) {
      const ext = !r.a || !r.b, sgn = !r.b ? 1 : -1, len = r.e - r.s; // sgn: outward direction
      const rb = (k, key, col, q0, q1, y0, y1, n0, n1, tc) => { const a = r.p + sgn * n0, b = r.p + sgn * n1, lo = Math.min(a, b), hi = Math.max(a, b); r.ax === 'x' ? k.box(key, col, lo, y + y0, q0, hi, y + y1, q1, tc) : k.box(key, col, q0, y + y0, lo, q1, y + y1, hi, tc); };
      const pieces = (s, e, y0, y1, fn) => { let q = s; for (const h of r.holes) { const a = h.c - h.w / 2, b = h.c + h.w / 2; fn(q, a, y0, y1); if (h.y0 > y0) fn(a, b, y0, h.y0); if (h.y1 < y1) fn(a, b, h.y1, y1); q = b; } fn(q, e, y0, y1); };
      const own = (q, n) => r.ax === 'x' ? cell(g, n > 0 ? r.p : r.p - 1, q) : cell(g, q, n > 0 ? r.p : r.p - 1);
      for (const [idx, dir] of [[r.a, -1], [r.b, 1]]) { // dir: which side of the line this skin sits on
        if (!idx) continue; const rm = d.rooms[idx - 1], col = rm.paint || (rm.type === 'bath' ? mix(d.paint, '#dfeef0', .6) : d.paint);
        pieces(r.s, r.e, 0, H, (q0, q1, a, b) => rb(kit, 'inner|plain', col, q0, q1, a, b, 0, dir * sgn * .22, b === H ? cut : col));
      }
      if (ext) {
        const [wm, wc] = wallOf(f), tex = wm;
        const s = !own(r.s - 1, 1) && !own(r.s - 1, -1) ? r.s - .4 : r.s, e = !own(r.e, 1) && !own(r.e, -1) ? r.e + .4 : r.e;
        pieces(s, e, f ? -1 : 0, H, (q0, q1, a, b) => rb(kit, 'wall|' + tex, wc, q0, q1, a, b, 0, .4, b === H ? cut : wc));
        if (!['log', 'concrete', 'metal'].includes(wm)) { if (s < r.s) rb(kit, T, d.trim, s - .06, s + .5, 0, H, .38, .47); if (e > r.e) rb(kit, T, d.trim, e - .5, e + .06, 0, H, .38, .47); }
        if (!f) { if (B > 0 && B <= 4.5) rb(kit, 'base|stone', '#a39c92', s, e, -B - .2, 0, 0, .5); }
        if (f) rb(kit, T, d.trim, s, e, -1, -.35, .4, .5);
        if (d.timber) { const free = (a, b) => r.holes.every(h => b < h.c - h.w / 2 - .35 || a > h.c + h.w / 2 + .35); for (const v of [0, H - .6]) if (v || !r.holes.some(h => h.y0 < 1)) rb(kit, T, d.trim, s, e, v, v + .5, .4, .52); const n = Math.max(1, Math.round(len / 4)); for (let i = 0; i <= n; i++) { const q = r.s + len * i / n; if (free(q - .25, q + .25)) rb(kit, T, d.trim, q - .25, q + .25, 0, H, .4, .52); } }
      }
      pieces(r.s, r.e, 0, H, (q0, q1, a, b) => { if (a < 4 && b > 1 && q1 > q0) sol.push(r.ax === 'x' ? [r.p, q0, r.p, q1] : [q0, r.p, q1, r.p]); });
      for (const h of r.holes) {
        const a = h.c - h.w / 2, b = h.c + h.w / 2, n0 = -.3, n1 = ext ? .52 : .3, tw = h.k === 'open' ? .25 : .32, tc = ext ? d.trim : mix(d.paint, '#ffffff', .6);
        if (h.k !== 'open' || !ext) { rb(kit, T, tc, a - tw, a + .06, h.y0, h.y1 + tw, n0, n1); rb(kit, T, tc, b - .06, b + tw, h.y0, h.y1 + tw, n0, n1); rb(kit, T, tc, a, b, h.y1 - .06, h.y1 + tw, n0, n1); }
        if (h.k === 'win') {
          rb(kit, T, tc, a - tw, b + tw, h.y0 - .25, h.y0 + .06, n0, n1 + .15); rb(kit, 'glass|glass', '#ffffff', a, b, h.y0, h.y1, .04, .1);
          const W = h.w, Y = h.y1 - h.y0, bars = (nv, nh, t) => { for (let i = 1; i < nv; i++) rb(kit, T, tc, a + W * i / nv - t, a + W * i / nv + t, h.y0, h.y1, .02, .2); for (let i = 1; i < nh; i++) rb(kit, T, tc, a, b, h.y0 + Y * i / nh - t, h.y0 + Y * i / nh + t, .02, .2); };
          ({ grid: () => bars(2, Y > 3 ? 3 : 1, .06), plain: () => bars(1, 2, .07), wide: () => bars(W > 5 ? 3 : 2, 1, .08), tall: () => bars(1, 2, .08), glasswall: () => bars(Math.max(1, Math.round(W / 4)), 1, .09), arched: () => bars(2, Y > 3 ? 2 : 1, .06), diamond: () => bars(5, Math.round(Y / .7), .025), slit: () => {} })[d.window]();
          if (d.window === 'arched' && ext && h.y1 + W / 2 < H - .1) {
            const c = [r.ax === 'x' ? r.p + sgn * .45 : h.c, y + h.y1, r.ax === 'x' ? h.c : r.p + sgn * .45], rot = new THREE.Matrix4().makeRotationY(r.ax === 'x' ? sgn * Math.PI / 2 : sgn > 0 ? 0 : Math.PI);
            kit.geo('glass2|gloss', '#5b7480', new THREE.CircleGeometry(W / 2, 14, 0, Math.PI), rot.clone().setPosition(...c)); kit.geo(T, tc, new THREE.TorusGeometry(W / 2 + .1, .16, 5, 14, Math.PI), rot.clone().setPosition(...c));
          }
          if (d.shutters && ext && h.y0 > 1 && Y > 3 && W < 5) for (const [q0, q1] of [[a - tw - 1.15, a - tw - .05], [b + tw + .05, b + tw + 1.15]]) if (q0 > r.s && q1 < r.e) { rb(kit, 'shutter|plain', d.shutterCol, q0, q1, h.y0, h.y1, .4, .54); for (let v = h.y0 + .4; v < h.y1 - .3; v += .5) rb(kit, 'shutter|plain', shade(d.shutterCol, .8), q0 + .15, q1 - .15, v, v + .1, .54, .58); }
        } else if (h.k === 'front') {
          rb(doors, 'door|plain', d.door, a, b, 0, h.y1, .1, .3); for (const [v0, v1] of [[.6, 3], [3.5, 6.4]]) for (const q of [a + .35, h.c + .12]) rb(doors, 'door|plain', shade(d.door, .8), q, q + h.w / 2 - .47, v0, v1, .3, .34); rb(doors, 'door|gloss', '#d8b45a', b - .4, b - .2, 3, 3.5, .3, .5);
        } else if (h.k === 'slide') { rb(doors, 'glass|glass', '#ffffff', a, b, 0, h.y1, .05, .12); rb(doors, T, tc, h.c - .1, h.c + .1, 0, h.y1, .02, .22); }
        else if (h.k === 'garage') { rb(doors, 'door|plain', mix(d.trim, '#ffffff', .25), a, b, 0, h.y1, .05, .2); for (let v = 1.8; v < 7; v += 1.8) rb(doors, 'door|plain', shade(mix(d.trim, '#ffffff', .25), .75), a, b, v, v + .08, .2, .23); if (h.w > 14) rb(kit, T, d.trim, h.c - .5, h.c + .5, 0, h.y1, 0, .5); }
      }
    }
    for (const it of d.items) if (it.f === f) drawItem(its, it, d, y, H - .1, it.k === 'stairs' && f === an.nF - 1);
    // roof over whatever has nothing above it
    const upg = an.floors[f + 1]?.g, rects = roofRects(d, an, f), yr = y + H, near = (x0, z0, x1, z1) => { if (!upg) return false; for (let x = x0; x < x1; x++) for (let z = z0; z < z1; z++) if (cell(upg, x, z)) return true; return false; };
    for (const r of rects) {
      const adj = { l: near(r.x0 - 1, r.z0, r.x0, r.z1), r: near(r.x1, r.z0, r.x1 + 1, r.z1), b: near(r.x0, r.z0 - 1, r.x1, r.z0), f: near(r.x0, r.z1, r.x1, r.z1 + 1) }, minor = f < an.nF - 1 && Object.values(adj).some(Boolean);
      const reach = d.roof === 'aframe' && !minor ? (yr - .1) / d.pitch : d.overhang, o = {}; for (const k in adj) o[k] = adj[k] ? 0 : d.roof === 'aframe' && (k === 'b' || k === 'f') ? 2.5 : reach;
      roofOver(roof, d, r, yr, o, minor, wallOf, api);
    }
    if (d.roof === 'battlement' || d.roof === 'flat' && d.overhang < .6) { // parapet
      const g2 = new Uint8Array(GN * GN); for (const r of rects) for (let z = r.z0; z < r.z1; z++) for (let x = r.x0; x < r.x1; x++) g2[(z + GO) * GN + x + GO] = 1;
      if (upg) for (let i = 0; i < g2.length; i++) if (upg[i]) g2[i] = 2;
      const [wm, wc] = wallOf(f), hh = d.roof === 'flat' ? 2 : 2.8;
      for (const r of runsOf(g2, an.b)) { if (r.a === 2 || r.b === 2) continue; const n = r.a ? 1 : -1, q = (a, b, y0, y1) => { const lo = Math.min(r.p - n * .5, r.p + n * .5), hi = lo + 1; r.ax === 'x' ? roof.box('wall|' + wm, wc, lo, y0, a, hi, y1, b) : roof.box('wall|' + wm, wc, a, y0, lo, b, y1, hi); }; q(r.s - .5, r.e + .5, yr, yr + hh); if (d.roof === 'battlement') for (let s = r.s - .5; s < r.e; s += 3.4) q(s, Math.min(s + 1.8, r.e + .5), yr + hh, yr + hh + 1.8); }
      api.top = Math.max(api.top, yr + hh);
    }
    lv.push({ walls: add(kit, { f }), items: add(its, { f }), roof: add(roof, { f }), ceil: add(ceil, { f }) });
  }
  const over = new Kit(), yard = new Kit(), b = an.b, fr = an.front, W = d.wood;
  // stilts
  if (B > 4.5) { const g = an.floors[0].g; for (let x = b.x0; x <= b.x1; x += 9) for (let z = b.z0; z <= b.z1; z += 9) { const p = Math.min(x, b.x1 - 1), q = Math.min(z, b.z1 - 1); if (cell(g, p, q)) site.box('base|plain', shade(W, .85), p, 0, q, p + .9, B - 1, q + .9); } }
  // columns
  const column = (k, x, z, y0, y1, big = 1) => { if (d.columns === 'round') { k.cyl('trim|plain', d.trim, x, y0, z, .5 * big, .42 * big, y1 - y0, 16); for (const v of [y0, y1 - .35]) k.box(T, d.trim, x - .7 * big, v, z - .7 * big, x + .7 * big, v + .35, z + .7 * big); } else { const s = d.columns === 'timber' ? .32 : .45, c = d.columns === 'timber' ? shade(W, .8) : d.trim; k.box(T, c, x - s * big, y0, z - s * big, x + s * big, y1, z + s * big); if (d.columns === 'square') k.box('base|stone', '#b3aa9d', x - .8, y0, z - .8, x + .8, y0 + 2.4, z + .8); } };
  const steps = (k, x, z, w, y) => { const n = Math.max(1, Math.ceil(y / .62)); for (let i = 0; i < n; i++) { const yy = y * (n - i) / (n + 1); if (yy > .05) k.box('base|stucco', '#c3bdb3', x - w / 2, 0, z + i, x + w / 2, yy, z + i + 1); } return z + n; };
  const rail = (k, x0, z0, x1, z1, y, col) => { const n = Math.max(1, Math.round(Math.max(x1 - x0, z1 - z0) / .55)); for (let i = 0; i <= n; i++) { const x = x0 + (x1 - x0) * i / n, z = z0 + (z1 - z0) * i / n; k.box(T, col, x - .07, y, z - .07, x + .07, y + 2.9, z + .07); } k.box(T, col, x0 - .13, y + 2.8, z0 - .13, x1 + .13, y + 3.05, z1 + .13); };
  let pathZ = b.z1 + 2, doorX = 0, porch = null;
  if (fr && fr.ax === 'z' && fr.a) {
    const sp = porchSpan(d, an), { p, c, dp, grand, x0, x1 } = sp; doorX = c;
    if (d.porch === 'none') { site.box('base|stucco', '#c3bdb3', c - 2.6, 0, p + .4, c + 2.6, Math.max(.15, B - .05), p + 3.5); pathZ = steps(site, c, p + 3.5, 5, B); }
    else {
      porch = { x0, x1, z0: p, z1: p + dp }; site.box('deck|wood', mix(W, '#ffffff', .25), x0, Math.max(0, B - .7), p + .4, x1, Math.max(.2, B - .04), p + dp); if (B > 1 && B <= 4.5) site.box('base|stone', '#a39c92', x0 + .2, 0, p + .4, x1 - .2, B - .7, p + dp - .2);
      const y1 = grand ? top : B + Math.min(d.height - 1, 9.6), y2 = d.roof === 'flat' || d.roof === 'battlement' || d.roof === 'dome' || grand ? y1 : Math.max(B + 7, y1 - 1.7), n = Math.max(1, Math.round((x1 - x0) / (grand ? 7 : 9))), flat = y1 === y2;
      const xs = []; for (let i = 0; i <= n; i++) { let x = x0 + .7 + (x1 - x0 - 1.4) * i / n; if (Math.abs(x - c) < 2.6 && i && i < n) x = c + (x < c ? -2.8 : 2.8); xs.push(x); column(over, x, p + dp - .8, B, y2 - .4, grand ? 1.7 : 1); if (B > 4.5) site.box('base|plain', shade(W, .85), x - .4, 0, p + dp - 1.2, x + .4, B - .7, p + dp - .4); }
      if (B > 1.3 && !grand) { for (let i = 1; i < xs.length; i++) if (!(xs[i - 1] < c && xs[i] > c)) rail(over, xs[i - 1], p + dp - .8, xs[i], p + dp - .8, B, d.columns === 'timber' ? shade(W, .8) : d.trim); }
      over.box(T, d.trim, x0, y2 - .5, p + dp - 1.2, x1, y2, p + dp - .4);
      if (grand) { const w2 = (x1 - x0) / 2, pc = Math.min(.45, 7 / w2), y0 = top, L = x0 - 1, R = x1 + 1, Z = p + dp, col = d.roofCol, M = (L + R) / 2, hh = (R - L) / 2 * pc; over.box(T, d.trim, L, y0 - .4, p - 1, R, y0 + .7, Z + .6); for (const [q, n] of [[L, V(-1, 1, 0)], [R, V(1, 1, 0)]]) over.quad('roof|' + d.roofMat, col, V(q, y0 + .7, p - 8), V(q, y0 + .7, Z + 1), V(M, y0 + .7 + hh, Z + 1), V(M, y0 + .7 + hh, p - 8), n); over.quad(T, d.trim, V(L, y0 + .7, Z + .5), V(R, y0 + .7, Z + .5), V(M, y0 + .7 + hh, Z + .5), V(M, y0 + .7 + hh, Z + .5), V(0, 0, 1)); over.quad(T, shade(d.trim, .88), V(L + 3, y0 + 1.2, Z + .55), V(R - 3, y0 + 1.2, Z + .55), V(M, y0 + .3 + hh, Z + .55), V(M, y0 + .3 + hh, Z + .55), V(0, 0, 1)); }
      else if (flat) over.box('roof|plain', d.trim, x0 - .6, y1, p + .3, x1 + .6, y1 + .7, p + dp + .8, d.roofCol);
      else { const z0 = p + .35, z1 = p + dp + 1, l = x0 - .6, r = x1 + .6, dn = V(0, -.4, 0), q = [V(l, y1 + .4, z0), V(r, y1 + .4, z0), V(r, y2 - .1, z1), V(l, y2 - .1, z1)], lo = q.map(v => v.clone().add(dn)); over.quad('roof|' + d.roofMat, d.roofCol, ...q, V(0, 1, 0), [[l, 8], [r, 8], [r, 0], [l, 0]]); over.quad(T, d.trim, ...lo, V(0, -1, 0)); for (const [i, j, n] of [[3, 2, V(0, 0, 1)], [0, 3, V(-1, 0, 0)], [1, 2, V(1, 0, 0)]]) over.quad(T, d.trim, q[i], q[j], lo[j], lo[i], n); }
      pathZ = steps(site, c, p + dp, grand ? 12 : 6, B);
    }
  }
  // balcony
  const bal = an.floors[1]?.runs.find(r => r.isBalcony);
  if (bal) { const c = bal.holes.find(h => h.k === 'slide').c, y = B + LH, z = bal.p + .4, w = 5; const k = lv[1].walls, kb = new Kit(); kb.box('deck|wood', mix(W, '#ffffff', .2), c - w, y - .6, z, c + w, y - .05, z + 4.5); const rc = d.trim; rail(kb, c - w + .1, z + 4.4, c + w - .1, z + 4.4, y, rc); rail(kb, c - w + .1, z, c - w + .1, z + 4.4, y, rc); rail(kb, c + w - .1, z, c + w - .1, z + 4.4, y, rc); const g = kb.flush(mats); while (g.children.length) k.add(g.children[0]); }
  // chimney
  if (d.chimney) { const r = an.floors[0].runs.filter(r => r.ax === 'x' && !r.a && r.e - r.s > 5).sort((p, q) => p.p - q.p)[0]; if (r) { const z = clamp((r.s + r.e) / 2 + 2, r.s + 2.5, r.e - 2.5), x = r.p, t = Math.min(api.top + 2.5, top + 26), m = d.wallMat === 'stone' || d.wallMat === 'log' ? ['stone', '#a79c8d'] : ['brick', '#9c5a45']; over.box('chimney|' + m[0], m[1], x - 2.7, 0, z - 2.4, x - .42, B + 6, z + 2.4); over.box('chimney|' + m[0], m[1], x - 2.6, B + 6, z - 1.6, x - .42, t, z + 1.6); over.box('chimney|plain', '#77716a', x - 2.9, t, z - 1.9, x - .1, t + .5, z + 1.9); for (const e of [-.7, .7]) over.cyl('chimney|plain', '#b0694a', x - 1.5, t + .5, z + e, .45, .38, 1.2); } }
  // towers
  if (d.towers) {
    const pts = d.rooms.filter(r => r.f === 0 && r.type !== 'garage').flatMap(r => [[r.x, r.z], [r.x + r.w, r.z], [r.x, r.z + r.d], [r.x + r.w, r.z + r.d]]), cast = d.roof === 'battlement', R = cast ? 6 : 5, seen = [];
    for (const [sx, sz] of [[-1, 1], [1, 1], [-1, -1], [1, -1]].slice(0, d.towers)) {
      const c = pts.slice().sort((p, q) => q[0] * sx + q[1] * sz - p[0] * sx - p[1] * sz)[0]; if (seen.some(s => s[0] === c[0] && s[1] === c[1])) continue; seen.push(c);
      const x = c[0] + sx * R * .4, z = c[1] + sz * R * .4, t = top + (cast ? 9 : 3.5), [m, col] = wallOf(an.nF > 1 ? 1 : 0); over.cyl('wall|' + (cast ? 'stone' : m), cast ? d.wallCol : col, x, 0, z, R, R, t, 24); over.cyl(T, d.trim, x, t, z, R + .5, R + .5, .6, 24);
      const a0 = Math.atan2(sx, sz); for (let f = 0; f < an.nF + (cast ? 1 : 0); f++) for (const da of [-.85, 0, .85]) { const w = cast ? .9 : 2, h = Math.min(5, d.height - 4), mm = new THREE.Matrix4().makeRotationY(a0 + da); const p = (r, y) => mm.clone().setPosition(x + Math.sin(a0 + da) * r, y, z + Math.cos(a0 + da) * r); const y = B + f * LH + 2.4 + h / 2; if (y + h / 2 > t - .3) continue; over.geo(T, d.trim, new THREE.BoxGeometry(w + .6, h + .6, .5), p(R - .1, y)); over.geo('glass2|gloss', '#5b7480', new THREE.BoxGeometry(w, h, .5), p(R - .02, y)); }
      if (cast) { over.cyl('wall|stone', d.wallCol, x, t + .6, z, R + .5, R + .5, 1.4, 24); for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; over.geo('wall|stone', d.wallCol, new THREE.BoxGeometry(1.7, 1.8, 1), new THREE.Matrix4().makeRotationY(a).setPosition(x + Math.sin(a) * R, t + 2.9, z + Math.cos(a) * R)); } if (sx < 0) { over.cyl(T, '#5b4a3a', x, t + 2, z, .12, .12, 12, 6); over.box('trim|plain', d.accent, x, t + 10.5, z - .05, x + 5, t + 13.6, z + .05); } }
      else if (d.roof === 'dome') over.geo('roof|gloss', d.roofCol, new THREE.SphereGeometry(R + .3, 24, 10, 0, 7, 0, Math.PI / 2), new THREE.Matrix4().makeTranslation(x, t + .5, z));
      else { const h = R * clamp(d.pitch * 1.9, .5, 2.6); over.cyl('roof|' + d.roofMat, d.roofCol, x, t + .6, z, R + 1.3, .05, h, 24); over.cyl(T, d.trim, x, t + .4 + h, z, .15, .02, 2.2, 6); }
    }
  }
  // back garden
  const bk = an.floors[0].runs.find(r => r.isBack); let backZ = b.z0;
  if (d.deck) { const c = bk ? (bk.s + bk.e) / 2 : 0, z = bk ? bk.p - .4 : b.z0 - .4, y = Math.max(.3, B - .05); site.box('deck|wood', mix(W, '#ffffff', .2), c - 10, y - .5, z - 12, c + 10, y, z); if (B > 1) { for (const x of [c - 9.5, c, c + 9.5]) site.box('deck|plain', shade(W, .8), x - .3, 0, z - 11.8, x + .3, y - .5, z - 11.2); rail(site, c - 9.8, z - 11.8, c - 9.8, z, y, d.trim); rail(site, c + 9.8, z - 11.8, c + 9.8, z, y, d.trim); rail(site, c - 9.8, z - 11.8, c + 4, z - 11.8, y, d.trim); const n = Math.ceil(B / .62); for (let i = 0; i < n; i++) site.box('deck|wood', W, c + 5, 0, z - 13 - i, c + 9.5, y * (n - i) / (n + 1), z - 12 - i); } backZ = z - 12; }
  if (d.pool) { const z1 = backZ - 6 - (d.deck ? B * 1.6 : 0), z0 = z1 - 14, c = clamp(bk ? (bk.s + bk.e) / 2 : 0, -12, 12); yard.box('pool|stucco', '#ddd5c6', c - 18, 0, z0 - 4, c + 18, .22, z1 + 4); yard.box('pool|water', '#3fb6cf', c - 13, .2, z0, c + 13, .3, z1); for (const [x0, q0, x1, q1] of [[-13.8, z0 - .8, 13.8, z0], [-13.8, z1, 13.8, z1 + .8], [-13.8, z0, -13, z1], [13, z0, 13.8, z1]]) yard.box('pool|plain', '#f4efe4', c + x0, .2, q0, c + x1, .5, q1); for (const x of [-8, -3, 5]) { yard.box('pool|plain', '#ffffff', c + x, .8, z0 - 3.6 - 3, c + x + 2.2, 1.1, z0 - 1.6); yard.box('pool|plain', d.accent, c + x + .1, 1.1, z0 - 6.4, c + x + 2.1, 1.35, z0 - 1.8); } backZ = z0 - 8; }
  // front garden
  const street = b.z1 + 48, lawn = d.place !== 'mars', garage = an.floors[0].runs.filter(r => r.isGarage && r.ax === 'z' && r.a), clear = [];
  if (d.path) { yard.box('ground|stone', '#d5cdbf', doorX - 2.2, 0, pathZ, doorX + 2.2, .12, street); clear.push([doorX - 3, doorX + 3]); }
  for (const r of garage) { const h = r.holes.find(h => h.k === 'garage'); yard.box('ground|concrete', '#bdbab4', h.c - h.w / 2 - 1, 0, r.p + .4, h.c + h.w / 2 + 1, .1, street); if (B > .3) yard.quad('ground|concrete', '#bdbab4', V(h.c - h.w / 2, B, r.p + .4), V(h.c + h.w / 2, B, r.p + .4), V(h.c + h.w / 2, .1, r.p + 4 + B * 4), V(h.c - h.w / 2, .1, r.p + 4 + B * 4), V(0, 1, 0)); clear.push([h.c - h.w / 2 - 2, h.c + h.w / 2 + 2]); }
  if (lawn) { yard.box('ground|stucco', '#c9c5bb', -400, 0, street, 400, .14, street + 5); yard.box('ground|stucco', '#6d6e70', -400, 0, street + 5, 400, .08, street + 27); for (let x = -396; x < 400; x += 16) yard.box('ground|plain', '#e8dfb8', x, .08, street + 15.7, x + 8, .1, street + 16.3); }
  const R = rng(77), free = x => clear.every(([a, c]) => x < a || x > c);
  if (d.garden) {
    const dry = d.place === 'desert', greens = dry ? ['#8d9a5b', '#a3a568'] : d.place === 'snow' ? ['#5c7a66', '#dfe8ea'] : ['#4f7f45', '#6b9a4f', '#7fae5c'], blooms = [d.accent, '#f3d25e', '#ffffff', '#e58fb0'];
    for (const r of an.floors[0].runs) { if (r.ax !== 'z' || !r.a || r.b || r.isGarage) continue; for (let x = r.s + 1.2; x < r.e - .8; x += 2 + R() * .8) { const z = (porch && x > porch.x0 - 1 && x < porch.x1 + 1 && r.p === porch.z0 ? porch.z1 : r.p) + 2; if (!free(x) || Math.abs(x - doorX) < 4) continue; const s = .9 + R() * .7; yard.ball('plant|plain', greens[R() * greens.length | 0], x, s * .7, z, s * 1.1, s, s); for (let i = 0; i < 4; i++) yard.ball('plant|plain', blooms[R() * 4 | 0], x + R() * 2 - 1, .45 + R() * .3, z + 1.3 + R(), .22, .22, .22, 0); } }
  }
  if (d.fence) { const z = b.z1 + 32, x0 = b.x0 - 16, x1 = b.x1 + 16, z0 = Math.min(backZ - 4, b.z0 - 26), c = ['log', 'stone'].includes(d.wallMat) ? shade(W, .95) : '#ffffff', post = (x, z) => yard.box('fence|plain', c, x - .2, 0, z - .08, x + .2, 3.4, z + .08), bar = (a, b, q, side) => { for (const v of [.9, 2.5]) side ? yard.box('fence|plain', c, q - .06, v, a, q + .06, v + .25, b) : yard.box('fence|plain', c, a, v, q - .06, b, v + .25, q + .06); }; let s = x0; for (let x = x0; x <= x1; x += .9) if (free(x)) post(x, z); for (const [a, e] of clear.slice().sort((p, q) => p[0] - q[0])) { if (a > s) bar(s, a, z); s = Math.max(s, e); } if (s < x1) bar(s, x1, z); for (const x of [x0, x1]) { bar(z0, z, x, true); for (let q = z0; q < z; q += 1.5) post(x, q); } bar(x0, x1, z0); for (let x = x0; x <= x1; x += 1.5) post(x, z0); }
  // anything imagined that the settings cannot make
  const ex = new Kit(); for (const g of d.extras || []) for (const p of g.parts) { const m = new THREE.Matrix4().compose(V(p.x, p.y + p.h / 2, p.z), new THREE.Quaternion().setFromEuler(new THREE.Euler(p.rx * Math.PI / 180, p.ry * Math.PI / 180, p.rz * Math.PI / 180)), V(p.w, p.h, p.d)); ex.geo('extra|plain', p.c, { box: () => new THREE.BoxGeometry(1, 1, 1), cylinder: () => new THREE.CylinderGeometry(.5, .5, 1, 18), cone: () => new THREE.ConeGeometry(.5, 1, 18), sphere: () => new THREE.SphereGeometry(.5, 18, 12) }[p.s](), m); }
  add(site, { k: 'site' }); add(yard, { k: 'yard' }); add(ex, { k: 'extra' });
  return { root, an, lv, over: add(over, { k: 'over' }), doors: add(doors, { k: 'doors' }), solids, top: Math.max(api.top, d.towers ? top + (d.roof === 'battlement' ? 14 : 3.5 + 5 * clamp(d.pitch * 1.9, .5, 2.6)) : 0), backZ, street, clear, LH, B };
}

/* ---------- surroundings ---------- */
const PLACES = {
  meadow: { g: '#86a85c', sky: ['#4b98dc', '#dcedf2'] }, forest: { g: '#64813f', sky: ['#5b9ccc', '#d9e8e4'] }, mountains: { g: '#7f9a5a', sky: ['#3f86cf', '#dbe9f3'] }, desert: { g: '#dcb27a', sky: ['#4f9ad6', '#f6e4c6'] },
  beach: { g: '#ecd9aa', sky: ['#2f93dd', '#d7f0f4'] }, snow: { g: '#f1f5f9', sky: ['#7ba7cf', '#edf2f6'] }, lake: { g: '#7f9f56', sky: ['#5698d2', '#e4eef0'] }, mars: { g: '#b8623c', sky: ['#a2603f', '#ecc093'] },
};
function buildPlace(d, h, mats) {
  const k = new Kit(), far = new Kit(), R = rng(4242), b = h.an.b, p = d.place, X = Math.max(-b.x0, b.x1);
  k.geo('ground|carpet', PLACES[p].g, new THREE.CircleGeometry(700, 48), new THREE.Matrix4().makeRotationX(-Math.PI / 2), 170, 170);
  const waterZ = h.backZ - 26;
  if (p === 'beach') { k.box('ground|water', '#3aa7bd', -700, -1, -700, 700, .12, waterZ); k.box('ground|plain', '#f7fbf8', -700, 0, waterZ, 700, .1, waterZ + 1.6); }
  if (p === 'lake') k.geo('ground|water', '#4d93a8', new THREE.CircleGeometry(1, 48), new THREE.Matrix4().makeTranslation(-40, .1, waterZ - 95).multiply(new THREE.Matrix4().makeRotationX(-Math.PI / 2)).scale(V(210, 95, 1)));
  const range = { mountains: [22, 110, '#7f92a5', 1], snow: [18, 80, '#a9bccd', 1], lake: [18, 55, '#7b9a86', 0], mars: [16, 60, '#a5573a', 0], forest: [16, 42, '#5f8068', 0], desert: [10, 45, '#c78a5c', 0], meadow: [14, 26, '#8fb07a', 0] }[p];
  if (range) for (let i = 0; i < range[0]; i++) { const a = Math.PI * (.95 + 1.1 * (i + R() * .6) / range[0]), dist = 420 + R() * 110, ht = range[1] * (.6 + R() * .8), r = ht * (range[1] < 60 ? 2.6 : 1.3), x = Math.cos(a) * dist, z = Math.sin(a) * dist, tw = R() * 3; const m = () => new THREE.Matrix4().makeRotationY(tw); const seg = range[1] < 50 ? 14 : 6; far.geo('far|plain', shade(range[2], .92 + R() * .16), new THREE.ConeGeometry(r, ht, seg, 1).toNonIndexed(), m().setPosition(x, ht / 2 - 1, z)); if (range[3]) far.geo('far|plain', '#f7fafc', new THREE.ConeGeometry(r * .36, ht * .36, seg).toNonIndexed(), m().setPosition(x, ht * .825 - .6, z)); }
  const bad = (x, z) => x > b.x0 - 14 && x < b.x1 + 14 && z > h.backZ - 8 && z < b.z1 + 20 || z > b.z1 && Math.abs(x) < X + 16 || z > h.street - 8 && z < h.street + 34 || h.clear.some(([a, c]) => x > a - 6 && x < c + 6 && z > 0) || p === 'beach' && z < waterZ + 8 || p === 'lake' && ((x + 40) / 220) ** 2 + ((z - waterZ + 95) / 105) ** 2 < 1;
  const palm = (x, z, s) => { for (let i = 0; i < 5; i++) k.cyl('plant|plain', i % 2 ? '#a5835b' : '#97764f', x + i * i * .12 * s, i * 3.6 * s, z, .7 * s, .6 * s, 3.7 * s, 7); const cx = x + 3 * s, y = 18 * s; for (let i = 0; i < 9; i++) { const a = i * .7; k.geo('plant|plain', i % 2 ? '#5b9148' : '#72a657', new THREE.ConeGeometry(.9 * s, 9 * s, 4), new THREE.Matrix4().makeRotationY(a).multiply(new THREE.Matrix4().makeRotationX(1.85)).setPosition(cx + Math.sin(a) * 4 * s, y - 1.2 * s, z + Math.cos(a) * 4 * s)); } };
  const pine = (x, z, s, snow) => { k.cyl('plant|plain', '#6e4f36', x, 0, z, .8 * s, .6 * s, 4 * s, 7); for (let i = 0; i < 4; i++) { const r = (5.6 - i * 1.2) * s, y = (3 + i * 4.2) * s; k.cyl('plant|plain', snow ? '#4d6f60' : ['#3f6b45', '#4a7a4c'][i % 2], x, y, z, r, .1, 6.5 * s, 9); if (snow) k.cyl('plant|plain', '#f7fafc', x, y + 2.7 * s, z, r * .62, .05, 4 * s, 9); } };
  const round = (x, z, s) => { k.cyl('plant|plain', '#7b5a3e', x, 0, z, .9 * s, .6 * s, 8 * s, 7); const c = ['#5f8f45', '#75a552', '#88b45c'][R() * 3 | 0]; k.ball('plant|plain', c, x, 13 * s, z, 6 * s, 5.6 * s, 6 * s); k.ball('plant|plain', shade(c, 1.12), x + 2.6 * s, 16 * s, z + 1.2 * s, 4 * s); k.ball('plant|plain', shade(c, .88), x - 3.2 * s, 11.5 * s, z + 1.5 * s, 3.8 * s); };
  const cactus = (x, z, s) => { const g = '#5f8a55'; k.cyl('plant|plain', g, x, 0, z, 1 * s, .9 * s, 11 * s, 9); for (const e of [-1, 1]) { k.box('plant|plain', g, x + (e < 0 ? -3 : 0) * s, (e < 0 ? 4 : 5.5) * s, z - .55 * s, x + (e < 0 ? 0 : 3) * s, (e < 0 ? 5.1 : 6.6) * s, z + .55 * s); k.cyl('plant|plain', g, x + e * 3 * s, (e < 0 ? 4 : 5.5) * s, z, .6 * s, .55 * s, 4 * s, 8); } };
  const rock = (x, z, s) => k.ball('plant|plain', shade({ mars: '#9a4f30', beach: '#b3a68f' }[p] || '#9b9a94', .85 + R() * .3), x, s, z, 2.6 * s, 2 * s, 2.2 * s, 0);
  let n = d.trees, guard = 900; while (n > 0 && guard--) { const a = R() * Math.PI * 2, r = X + 18 + R() * R() * 170, x = Math.cos(a) * r, z = Math.sin(a) * r; if (bad(x, z)) continue; const s = .8 + R() * .6; n--; p === 'desert' ? (R() < .7 ? cactus : palm)(x, z, s) : p === 'beach' ? palm(x, z, s) : p === 'mars' ? rock(x, z, s * 2) : p === 'snow' ? pine(x, z, s, true) : p === 'forest' || p === 'mountains' ? (R() < .8 ? pine : round)(x, z, s) : (R() < .8 ? round : pine)(x, z, s); }
  for (let i = 0; i < 14; i++) { const x = R() * 300 - 150, z = R() * 220 - 150; if (!bad(x, z) && p !== 'meadow') rock(x, z, .4 + R() * .7); }
  const g = new THREE.Group(); g.add(k.flush(mats), far.flush(mats)); return g;
}

class World {
  constructor(canvas, small) {
    detail.on.push(() => { if (this.d) { this.mats = new Materials(); this.build(this.d); } });
    this.r = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); this.r.outputEncoding = THREE.sRGBEncoding; this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFSoftShadowMap;
    this.scene = new THREE.Scene(); this.mats = new Materials(); this.cam = new THREE.PerspectiveCamera(42, 1, .3, 1600); this.view = { mode: 'outside', floor: 0 };
    this.sun = new THREE.DirectionalLight(0xffffff, 1); this.sun.castShadow = true; this.sun.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048); this.sun.shadow.normalBias = .25; this.sun.shadow.bias = -.0004; this.hemi = new THREE.HemisphereLight(0xffffff, 0x888888, .5); this.lamp = new THREE.PointLight(0xffe2b8, 0, 45, 1.2); this.scene.add(this.sun, this.sun.target, this.hemi, this.lamp);
    this.skyC = document.createElement('canvas'); this.skyC.width = 8; this.skyC.height = 256; this.skyT = new THREE.CanvasTexture(this.skyC); this.skyT.encoding = THREE.sRGBEncoding;
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(1200, 24, 24), new THREE.MeshBasicMaterial({ map: this.skyT, side: THREE.BackSide, fog: false, depthWrite: false })); this.scene.add(this.sky);
    const R = rng(9), s = []; for (let i = 0; i < 700; i++) { const a = R() * 7, e = Math.asin(R()); s.push(Math.cos(a) * Math.cos(e) * 1100, Math.sin(e) * 1100 + 20, Math.sin(a) * Math.cos(e) * 1100); }
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(s, 3)); this.stars = new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xffffff, size: 2.2, sizeAttenuation: false, transparent: true, fog: false })); this.scene.add(this.stars);
    this.disc = new THREE.Mesh(new THREE.SphereGeometry(26, 20, 14), new THREE.MeshBasicMaterial({ fog: false })); this.scene.add(this.disc); this.pm = new THREE.PMREMGenerator(this.r);
  }
  drop(g) { if (g) { this.scene.remove(g); g.traverse(o => o.geometry && o.geometry.dispose()); } }
  build(d) {
    this.drop(this.home?.root); this.drop(this.place); this.d = d; this.home = buildHome(d, this.mats); this.place = buildPlace(d, this.home, this.mats); this.scene.add(this.home.root, this.place);
    const b = this.home.an.b; this.size = Math.max(b.x1 - b.x0, b.z1 - b.z0, 20); this.setView(this.view.mode, Math.min(this.view.floor, this.home.an.nF - 1)); this.light();
  }
  setView(mode, floor) {
    this.view = { mode, floor }; const h = this.home; if (!h) return; const cutaway = mode === 'inside';
    h.lv.forEach((l, f) => { const on = !cutaway || f <= floor; l.walls.visible = l.items.visible = on; l.roof.visible = !cutaway || f < floor; l.ceil.visible = mode === 'walk'; }); h.over.visible = !cutaway; h.doors.visible = mode === 'outside';
    this.lampOn();
  }
  lampOn() { const n = this.mats.night; const w = this.view.mode === 'walk'; this.hemi.groundColor.copy(lin(w ? mix('#8d8f98', '#efe6da', 1 - n) : mix(PLACES[this.d.place].g, '#8a8580', .5))); this.hemi.intensity = (.26 + .42 * (1 - n)) * (w ? 1.15 : 1); this.lamp.intensity = this.view.mode === 'walk' ? .35 + n * .5 : this.view.mode === 'inside' ? n * .9 : 0; if (this.view.mode === 'inside') this.lamp.position.set(0, this.home.B + this.view.floor * this.home.LH + 22, 0); }
  light() {
    const { time, place } = this.d, a = (time - 6) / 12 * Math.PI, el = Math.sin(a), day = clamp(el * 4 + .15, 0, 1), dusk = clamp(1 - Math.abs(el) * 3.2, 0, 1), night = 1 - clamp(el * 5 + .75, 0, 1), P = PLACES[place];
    const m2 = place === 'mars', warm = m2 ? ['#54607a', '#8fb0c0'] : ['#3f4f93', '#f7a567'], dark = ['#080e26', '#273056'], top = mix(mix(dark[0], P.sky[0], day), warm[0], dusk * .75), hor = mix(mix(dark[1], P.sky[1], day), warm[1], dusk * (el > -.25 ? .85 : .2));
    const g = this.skyC.getContext('2d'), q = g.createLinearGradient(0, 0, 0, 256); q.addColorStop(0, top); q.addColorStop(.3, mix(top, hor, .35)); q.addColorStop(.5, hor); q.addColorStop(1, hor); g.fillStyle = q; g.fillRect(0, 0, 8, 256); this.skyT.needsUpdate = true;
    this.scene.fog = new THREE.Fog(new THREE.Color(hor).convertSRGBToLinear(), 220, 900); const up = el > -.04, sEl = up ? Math.max(el, .12) : .75, dir = V(up ? -Math.cos(a) * .95 : -.5, sEl, up ? .62 : .5).normalize();
    const c = this.home.an.b, t = this.sun.target.position.set((c.x0 + c.x1) / 2, 0, (c.z0 + c.z1) / 2), S = this.size * .95 + 26; this.sun.position.copy(t).addScaledVector(dir, 220); const sc = this.sun.shadow.camera; sc.left = sc.bottom = -S; sc.right = sc.top = S; sc.near = 20; sc.far = 460; sc.updateProjectionMatrix();
    this.sun.color.copy(lin(up ? mix('#fff4e2', '#ffa865', dusk) : '#9fb4e6')); this.sun.intensity = up ? .35 + .55 * day : .22; this.hemi.color.copy(lin(mix(hor, '#ffffff', .55)));
    this.disc.position.copy(dir).multiplyScalar(1000); this.disc.material.color.copy(lin(up ? mix('#fffbe8', '#ffd28a', dusk) : '#e8ecf6')); this.stars.material.opacity = night; this.stars.visible = night > .05; this.mats.night = night; const gl = this.mats.get('glass'); gl.emissiveIntensity = night * .95; gl.opacity = .62 + night * .25;
    const s2 = new THREE.Scene(); s2.add(new THREE.Mesh(this.sky.geometry, new THREE.MeshBasicMaterial({ map: this.skyT, side: THREE.BackSide }))); this.env?.dispose(); this.env = this.pm.fromScene(s2, 0, 1, 2000); this.scene.environment = this.env.texture; this.lampOn();
  }
  resize(w, h, dpr) { this.r.setPixelRatio(dpr); this.r.setSize(w, h, false); this.cam.aspect = w / h; this.cam.updateProjectionMatrix(); }
  orbit(o) { const y = o.y; this.cam.position.set(o.x + Math.sin(o.th) * Math.sin(o.ph) * o.r, y + Math.cos(o.ph) * o.r, o.z + Math.cos(o.th) * Math.sin(o.ph) * o.r); this.cam.lookAt(o.x, y, o.z); }
  draw() { this.sky.position.copy(this.cam.position); this.r.render(this.scene, this.cam); }
}
