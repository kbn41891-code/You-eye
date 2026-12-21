'use strict';
// SPREAD 3D: a real-time 3D scene (Three.js, MIT) under the 2D layer.
//  - back layer (2D canvas): sky and the far city, seen only where there is no wall
//  - 3D: walls, floor, ceiling, pillars, pipes, raised floors, light fixtures, real spot lights with shadows, fog,
//    and every person as a lit, shadow-casting 3D body driven by the same poses the game already computes
//  - the play plane (2D drawn into a texture, lit by the 3D lights): benches, machines, doors, props, items
//  - front layer (2D canvas): particles, parasite, water, light shafts, marks, HUD, menus
// Off with Settings > Graphics: Classic, or by itself when the browser has no WebGL.
const R3 = { ok: false, lv: null, chunks: new Map(), bodies: new Map(), lightObjs: new Map(), frame: 0 };
const V3 = (x, y, z = 0) => new THREE.Vector3(x, -y, z);
const SEG = 400, BACK_Z = -150, FRONT_Z = 95, PLANE_Z = -14;

function use3D() { return R3.ok && settings.gfx !== 'classic'; }

function setup3D() {
  if (!window.THREE || settings.gfx === 'classic' || R3.ok || R3.tried) return;
  R3.tried = true;
  try {
    const host = $('scene');
    const bg = document.createElement('canvas'); bg.id = 'scenebg'; bg.className = 'layer3d';
    const c3 = document.createElement('canvas'); c3.id = 'scene3d'; c3.className = 'layer3d';
    host.parentNode.insertBefore(bg, host); host.parentNode.insertBefore(c3, host);
    R3.bg = bg; R3.bgG = bg.getContext('2d'); R3.c3 = c3;
    const rd = new THREE.WebGLRenderer({ canvas: c3, antialias: true, alpha: true, powerPreference: 'high-performance' });
    rd.setClearColor(0x000000, 0);
    rd.shadowMap.enabled = true; rd.shadowMap.type = THREE.PCFSoftShadowMap;
    rd.toneMapping = THREE.ACESFilmicToneMapping; rd.toneMappingExposure = .95;
    rd.outputColorSpace = THREE.SRGBColorSpace;
    R3.rd = rd;
    const sc = new THREE.Scene(); R3.scene = sc;
    sc.fog = new THREE.FogExp2(0x101418, .00042);
    R3.cam = new THREE.PerspectiveCamera(24, 16 / 9, 20, 9000);
    R3.hemi = new THREE.HemisphereLight(0x9aaab0, 0x141a1e, .9); sc.add(R3.hemi);
    R3.amb = new THREE.AmbientLight(0x30383c, .6); sc.add(R3.amb);
    // the play plane
    R3.pc = document.createElement('canvas'); R3.pg = R3.pc.getContext('2d');
    R3.ptex = new THREE.CanvasTexture(R3.pc); R3.ptex.colorSpace = THREE.SRGBColorSpace; R3.ptex.generateMipmaps = false; R3.ptex.minFilter = THREE.LinearFilter;
    R3.plane = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshStandardMaterial({ map: R3.ptex, transparent: true, alphaTest: .03, roughness: .82, metalness: .05 }));
    R3.plane.receiveShadow = true; R3.plane.renderOrder = 1; sc.add(R3.plane);
    // a pool of lights: the nearest fixtures get real spot lights, three of them cast shadows
    R3.spots = [];
    for (let i = 0; i < 9; i++) {
      const s = new THREE.SpotLight(0xffffff, 0, 1100, .62, .75, 0); s.castShadow = i < 3;
      if (s.castShadow) { s.shadow.mapSize.set(1024, 1024); s.shadow.bias = -.0006; s.shadow.normalBias = .6; s.shadow.camera.near = 40; s.shadow.camera.far = 1200; }
      sc.add(s); sc.add(s.target); R3.spots.push(s);
    }
    R3.glows = [];
    for (let i = 0; i < 7; i++) { const p = new THREE.PointLight(0xffffff, 0, 520, 0); sc.add(p); R3.glows.push(p); }
    R3.texWall = makeTex('wall'); R3.texFloor = makeTex('floor');
    R3.mat = {};
    R3.unitCyl = new THREE.CylinderGeometry(1, 1, 1, 12, 1);
    R3.taper = new THREE.CylinderGeometry(1, .82, 1, 16, 1);
    R3.coat = new THREE.CylinderGeometry(1, 1.32, 1, 18, 1, true);
    R3.sphere = new THREE.SphereGeometry(1, 18, 12);
    R3.cap = new THREE.SphereGeometry(1, 18, 8, 0, Math.PI * 2, 0, Math.PI / 2);
    R3.box = new THREE.BoxGeometry(1, 1, 1);
    R3.disc = new THREE.CircleGeometry(1, 20);
    R3.ok = true; resize3D(); addEventListener('resize', resize3D);
  } catch (e) { console.warn('3D unavailable, using classic graphics', e); R3.ok = false; }
}
function resize3D() {
  if (!R3.ok) return;
  R3.rd.setPixelRatio(R.dpr); R3.rd.setSize(R.W, R.H, false);
  const grew = R3.pc.width !== R.c.width || R3.pc.height !== R.c.height;
  R3.bg.width = R.c.width; R3.bg.height = R.c.height; R3.pc.width = R.c.width; R3.pc.height = R.c.height;
  if (grew && R3.ptex) R3.ptex.dispose();   // WebGL2 keeps a texture's first size: a new size needs a fresh upload
  R3.cam.aspect = R.W / R.H; R3.cam.updateProjectionMatrix();
}

// procedural textures: concrete panels for walls, worn wet concrete for floors (drawn once)
function makeTex(kind) {
  const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d');
  const n = (a, b) => { const s = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return s - Math.floor(s); };
  if (kind === 'wall') {
    x.fillStyle = '#8c9294'; x.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 9000; i++) { const v = 110 + n(i, 1) * 60 | 0; x.fillStyle = `rgba(${v},${v + 4},${v + 6},.16)`; x.fillRect(n(i, 2) * 512, n(i, 3) * 512, 2 + n(i, 4) * 6, 2 + n(i, 5) * 6); }
    for (let i = 0; i < 26; i++) { const sx = n(i, 7) * 512, sy = n(i, 8) * 512, g2 = x.createRadialGradient(sx, sy, 0, sx, sy, 30 + n(i, 9) * 90); g2.addColorStop(0, 'rgba(40,34,26,.22)'); g2.addColorStop(1, 'rgba(40,34,26,0)'); x.fillStyle = g2; x.fillRect(0, 0, 512, 512); }
    for (let i = 0; i < 40; i++) { const sx = n(i, 11) * 512; x.fillStyle = 'rgba(30,26,20,.12)'; x.fillRect(sx, n(i, 12) * 512, 1.5 + n(i, 13) * 2, 40 + n(i, 14) * 160); }   // drip stains
    x.fillStyle = 'rgba(20,24,26,.75)'; x.fillRect(0, 0, 512, 5); x.fillRect(0, 0, 5, 512); x.fillRect(254, 0, 3, 512);
    x.fillStyle = 'rgba(255,255,255,.08)'; x.fillRect(5, 5, 512, 2); x.fillRect(5, 5, 2, 512);
    for (const [px, py] of [[20, 20], [236, 20], [276, 20], [492, 20], [20, 492], [236, 492], [276, 492], [492, 492]]) { x.fillStyle = 'rgba(15,18,20,.6)'; x.beginPath(); x.arc(px, py, 4, 0, 7); x.fill(); }
  } else {
    x.fillStyle = '#5b6264'; x.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 14000; i++) { const v = 60 + n(i, 21) * 70 | 0; x.fillStyle = `rgba(${v},${v + 3},${v + 4},.2)`; x.fillRect(n(i, 22) * 512, n(i, 23) * 512, 1 + n(i, 24) * 4, 1 + n(i, 25) * 4); }
    for (let i = 0; i < 18; i++) { const sx = n(i, 27) * 512, sy = n(i, 28) * 512, g2 = x.createRadialGradient(sx, sy, 0, sx, sy, 40 + n(i, 29) * 120); g2.addColorStop(0, 'rgba(18,20,20,.35)'); g2.addColorStop(1, 'rgba(18,20,20,0)'); x.fillStyle = g2; x.fillRect(0, 0, 512, 512); }
    x.fillStyle = 'rgba(15,18,20,.7)'; x.fillRect(0, 0, 512, 3); x.fillRect(0, 0, 3, 512);
    x.strokeStyle = 'rgba(200,180,60,.55)'; x.lineWidth = 10; x.setLineDash([60, 40]); x.beginPath(); x.moveTo(0, 470); x.lineTo(512, 470); x.stroke();
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}
// body surfaces: woven cloth, skin with pores and blotches, hair in strands, scuffed leather. Light greys, so each
// person's colour multiplies through them; the same canvas also gives the bump so light catches the grain.
function bodyTex(kind) {
  R3.btex = R3.btex || {};
  if (R3.btex[kind]) return R3.btex[kind];
  const S = 256, c = document.createElement('canvas'); c.width = c.height = S; const x = c.getContext('2d');
  const n = (a, b) => { const v = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return v - Math.floor(v); };
  let rep = [1, 1];
  if (kind === 'cloth') {
    x.fillStyle = '#d4d4d4'; x.fillRect(0, 0, S, S);
    for (let y = 0; y < S; y += 4) for (let i = 0; i < S; i += 4) {   // a plain weave: warp and weft threads crossing
      const over = ((y + i) / 4) % 2, v = 200 + n(i, y) * 18 | 0;
      x.fillStyle = `rgb(${v},${v},${v})`; if (over) x.fillRect(i, y + .5, 4, 3); else x.fillRect(i + .5, y, 3, 4);
      x.fillStyle = 'rgba(0,0,0,.08)'; if (over) x.fillRect(i, y + 3.5, 4, .5); else x.fillRect(i + 3.5, y, .5, 4);
    }
    for (let i = 0; i < 26; i++) { const g = x.createRadialGradient(n(i, 3) * S, n(i, 4) * S, 0, n(i, 3) * S, n(i, 4) * S, 20 + n(i, 5) * 50); g.addColorStop(0, `rgba(${n(i, 6) < .5 ? '0,0,0' : '255,255,255'},.06)`); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, S, S); }   // wear and soiling
    rep = [4, 3];
  } else if (kind === 'skin') {
    x.fillStyle = '#e2dcd8'; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 40; i++) { const g = x.createRadialGradient(n(i, 1) * S, n(i, 2) * S, 0, n(i, 1) * S, n(i, 2) * S, 10 + n(i, 3) * 40); g.addColorStop(0, `rgba(${150 + n(i, 4) * 40 | 0},${140 + n(i, 5) * 30 | 0},${135 + n(i, 6) * 30 | 0},.12)`); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, S, S); }
    for (let i = 0; i < 9000; i++) { x.fillStyle = `rgba(90,70,70,${.04 + n(i, 7) * .08})`; x.fillRect(n(i, 8) * S, n(i, 9) * S, 1, 1); }   // pores
    rep = [2, 2];
  } else if (kind === 'hair') {
    x.fillStyle = '#8a8a8a'; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 1400; i++) { const v = 90 + n(i, 1) * 140 | 0, x0 = n(i, 2) * S, y0 = n(i, 3) * S; x.strokeStyle = `rgba(${v},${v},${v},.55)`; x.lineWidth = .6 + n(i, 4); x.beginPath(); x.moveTo(x0, y0); x.quadraticCurveTo(x0 + (n(i, 5) - .5) * 14, y0 + 30, x0 + (n(i, 6) - .5) * 10, y0 + 60 + n(i, 7) * 40); x.stroke(); }
    rep = [3, 1];
  } else {   // leather
    x.fillStyle = '#9a9a9a'; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 6000; i++) { const v = 110 + n(i, 1) * 60 | 0; x.fillStyle = `rgba(${v},${v},${v},.3)`; x.fillRect(n(i, 2) * S, n(i, 3) * S, 1 + n(i, 4) * 2, 1); }
    for (let i = 0; i < 30; i++) { x.strokeStyle = 'rgba(230,230,230,.25)'; x.lineWidth = 1; x.beginPath(); const a = n(i, 5) * S, b = n(i, 6) * S; x.moveTo(a, b); x.lineTo(a + (n(i, 7) - .5) * 30, b + (n(i, 8) - .5) * 10); x.stroke(); }   // scuffs
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  const b = new THREE.CanvasTexture(c); b.wrapS = b.wrapT = THREE.RepeatWrapping; b.repeat.set(rep[0], rep[1]);
  return (R3.btex[kind] = { map: t, bump: b });
}
function bodyMat(kind, o = {}) {
  const T = bodyTex(kind);
  const base = { map: T.map, bumpMap: T.bump, metalness: 0 };
  if (kind === 'cloth') return new THREE.MeshPhysicalMaterial(Object.assign(base, { roughness: .9, bumpScale: .9, sheen: .6, sheenRoughness: .75, sheenColor: new THREE.Color(.5, .5, .5) }, o));
  if (kind === 'skin') return new THREE.MeshPhysicalMaterial(Object.assign(base, { roughness: .6, bumpScale: .4, sheen: .2, sheenRoughness: .6, sheenColor: new THREE.Color(.45, .42, .4) }, o));
  if (kind === 'hair') return new THREE.MeshStandardMaterial(Object.assign(base, { roughness: .68, bumpScale: 2.5 }, o));
  return new THREE.MeshStandardMaterial(Object.assign(base, { roughness: .5, bumpScale: 1 }, o));
}
const setC = (col, c, k = 1) => col.setRGB(clamp(c[0] * k, 0, 255) / 255, clamp(c[1] * k, 0, 255) / 255, clamp(c[2] * k, 0, 255) / 255);
const col3 = (c, k = 1) => new THREE.Color(clamp(c[0] * k, 0, 255) / 255, clamp(c[1] * k, 0, 255) / 255, clamp(c[2] * k, 0, 255) / 255);
function themeMat(th, kind) {
  const key = kind + ':' + th.name + ':' + (th.tint || []).join(',');
  if (R3.mat[key]) return R3.mat[key];
  const t = th.tint || [120, 130, 130], w = th.wall || [80, 90, 92];
  let m;
  if (kind === 'wall') m = new THREE.MeshStandardMaterial({ map: R3.texWall.clone(), bumpMap: R3.texWall, bumpScale: 1.4, color: col3(mix(t, w, .55), 1.45), roughness: .88, metalness: 0 });
  else if (kind === 'floor') m = new THREE.MeshStandardMaterial({ map: R3.texFloor.clone(), color: col3(mix(t, [100, 108, 110], .55), 1.05), roughness: .34, metalness: .18 });
  else if (kind === 'ceil') m = new THREE.MeshStandardMaterial({ color: col3(mix(t, [30, 34, 36], .75), .5), roughness: .95 });
  else if (kind === 'steel') m = new THREE.MeshStandardMaterial({ color: col3(mix(t, [70, 80, 84], .6), .9), roughness: .45, metalness: .65 });
  else if (kind === 'pipe') m = new THREE.MeshStandardMaterial({ color: col3(mix(t, [74, 88, 92], .5)), roughness: .4, metalness: .7 });
  else m = new THREE.MeshStandardMaterial({ color: 0x333333 });
  if (m.map) { m.map.needsUpdate = true; }
  return (R3.mat[key] = m);
}
function boxAt(mat, x0, x1, y0, y1, z0, z1, shadows = true) {   // world coords: y up is negative
  const m = new THREE.Mesh(R3.box, mat);
  m.scale.set(Math.max(.5, x1 - x0), Math.max(.5, Math.abs(y1 - y0)), Math.max(.5, z1 - z0));
  m.position.set((x0 + x1) / 2, -(y0 + y1) / 2, (z0 + z1) / 2);
  m.castShadow = shadows; m.receiveShadow = true; return m;
}
function uvScale(m, sx, sy) { if (m.material.map) { m.material = m.material.clone(); m.material.map = m.material.map.clone(); m.material.map.repeat.set(sx, sy); m.material.map.needsUpdate = true; if (m.material.bumpMap) { m.material.bumpMap = m.material.bumpMap.clone(); m.material.bumpMap.repeat.set(sx, sy); m.material.bumpMap.needsUpdate = true; } } }

// one 400-unit slice of the facility, built when the camera comes near and dropped when it is far
function buildChunk(i) {
  const grp = new THREE.Group(), x0 = i * SEG, x1 = x0 + SEG, th = themeAt(x0 + SEG / 2);
  const C = WORLD.ceiling;
  if (!th.outdoor) {
    const wall = boxAt(themeMat(th, 'wall'), x0, x1, C, 2, BACK_Z - 20, BACK_Z, false); uvScale(wall, SEG / 256, (-C) / 256); wall.castShadow = false; grp.add(wall);
    const ceil = boxAt(themeMat(th, 'ceil'), x0, x1, C - 70, C, BACK_Z - 20, FRONT_Z + 40, false); grp.add(ceil);
    // skirting, a dado rail and two pipe runs along the wall
    grp.add(boxAt(themeMat(th, 'steel'), x0, x1, -16, 0, BACK_Z, BACK_Z + 6, false));
    grp.add(boxAt(themeMat(th, 'steel'), x0, x1, -98, -92, BACK_Z, BACK_Z + 4, false));
    for (const [py, pr, pz] of [[-395, 11, BACK_Z + 22], [-368, 6, BACK_Z + 14]]) {
      const p = new THREE.Mesh(R3.unitCyl, themeMat(th, 'pipe')); p.scale.set(pr, SEG + 2, pr); p.rotation.z = Math.PI / 2; p.position.set((x0 + x1) / 2, -py, pz); p.castShadow = true; grp.add(p);
    }
    // a pillar every other slice, standing out from the wall
    if (i % 2 === 0) { const px = x0 + 40 + hash(i * 3.7) * 80; grp.add(boxAt(themeMat(th, 'steel'), px, px + 34, C, 0, BACK_Z, BACK_Z + 40)); grp.add(boxAt(themeMat(th, 'steel'), px - 8, px + 42, C, C + 26, BACK_Z, BACK_Z + 50)); }
    // ceiling beams coming toward the camera
    for (let x = Math.ceil(x0 / 200) * 200; x < x1; x += 200) grp.add(boxAt(themeMat(th, 'steel'), x - 9, x + 9, C, C + 30, BACK_Z, FRONT_Z + 40));
  }
  // the floor, with holes where the basins are
  for (const [a, b] of floorSpans(x0, x1)) { const f = boxAt(themeMat(th, 'floor'), a, b, 0, 260, BACK_Z - 20, FRONT_Z, false); uvScale(f, (b - a) / 220, 1); f.receiveShadow = true; grp.add(f); }
  for (const p of LV.pools) if (p.x1 > x0 && p.x0 < x1) {   // basin walls and bed
    const a = Math.max(x0, p.x0), b = Math.min(x1, p.x1), d = p.depth || 120;
    grp.add(boxAt(themeMat(th, 'steel'), a, b, d, d + 30, BACK_Z - 20, FRONT_Z, false));
    grp.add(boxAt(themeMat(th, 'wall'), a, b, 0, d, BACK_Z - 20, BACK_Z, false));
  }
  // raised floors and catwalks
  for (const s of LV.steps) if (s.x0 < x1 && s.x1 >= x0 && s.x0 >= x0) grp.add(stepMesh(s, th));
  return grp;
}
function stepMesh(s, th) {
  const g2 = new THREE.Group(), steel = themeMat(th, 'steel');
  if (s.deck) {
    g2.add(boxAt(steel, s.x0, s.x1, s.y, s.y + 9, -46, 30));
    for (const x of [s.x0 + 8, s.x1 - 8]) for (const z of [-40, 22]) g2.add(boxAt(steel, x - 3, x + 3, s.y + 9, 0, z - 3, z + 3));
    for (let x = s.x0 + 12; x < s.x1 - 6; x += 22) g2.add(boxAt(steel, x - 1, x + 1, s.y - 28, s.y, -44, -42, false));   // railing at the back: it never hides who is on it
    g2.add(boxAt(steel, s.x0, s.x1, s.y - 30, s.y - 27, -45, -41, false));
  } else {
    const b = boxAt(steel, s.x0, s.x1, s.y, 0, -70, 46); g2.add(b);
    g2.add(boxAt(new THREE.MeshStandardMaterial({ color: 0x8a7230, roughness: .6 }), s.x0, s.x1, s.y, s.y + 5, -70, 46.5, false));
  }
  return g2;
}
function chunksStep() {
  if (R3.lv !== LV) { for (const [, gr] of R3.chunks) R3.scene.remove(gr); R3.chunks.clear(); for (const [, o] of R3.lightObjs) R3.scene.remove(o); R3.lightObjs.clear(); R3.lv = LV; R3.nSteps = -1; R3.nPools = -1; }
  if (LV.steps.length !== R3.nSteps || LV.pools.length !== R3.nPools) {   // the facility grew or changed shape: rebuild what is near
    R3.nSteps = LV.steps.length; R3.nPools = LV.pools.length; for (const [, gr] of R3.chunks) R3.scene.remove(gr); R3.chunks.clear();
  }
  const ci = Math.floor(G.cam.x / SEG), span = Math.ceil(1500 / SEG) + 1 + Math.ceil((1 / Math.max(.4, G.cam.zoom)) * 2);
  for (let i = ci - span; i <= ci + span; i++) if (!R3.chunks.has(i)) { const gr = buildChunk(i); R3.chunks.set(i, gr); R3.scene.add(gr); }
  for (const [i, gr] of R3.chunks) if (Math.abs(i - ci) > span + 3) { R3.scene.remove(gr); gr.traverse(o => { if (o.geometry && o.geometry !== R3.box && o.geometry !== R3.unitCyl) o.geometry.dispose(); }); R3.chunks.delete(i); }
}

// ---------- people ----------
function bodyParts(h) {
  const grp = new THREE.Group(), mk = (geo, mat) => { const m = new THREE.Mesh(geo, mat); m.castShadow = true; m.receiveShadow = true; grp.add(m); return m; };
  const M = () => bodyMat('cloth');
  const mats = { skin: bodyMat('skin'), shirt: M(), pants: M(), shoe: bodyMat('leather'), sleeve: M(), coat: bodyMat('cloth', { side: THREE.DoubleSide }), helmet: new THREE.MeshStandardMaterial({ roughness: .38, metalness: .1 }), armor: bodyMat('leather', { roughness: .6 }), hair: bodyMat('hair'), torso: M() };
  const P = {
    torso: mk(R3.taper, mats.torso), hair: mk(R3.cap, mats.hair), brim: mk(R3.unitCyl, mats.helmet), pelvis: mk(R3.sphere, mats.pants), coat: mk(R3.coat, mats.coat), neck: mk(R3.unitCyl, mats.skin), head: mk(R3.sphere, mats.skin), helmet: mk(R3.cap, mats.helmet),
    uaF: mk(R3.unitCyl, mats.sleeve), laF: mk(R3.unitCyl, mats.sleeve), haF: mk(R3.sphere, mats.skin), uaB: mk(R3.unitCyl, mats.sleeve), laB: mk(R3.unitCyl, mats.sleeve), haB: mk(R3.sphere, mats.skin),
    elF: mk(R3.sphere, mats.sleeve), elB: mk(R3.sphere, mats.sleeve), shF: mk(R3.sphere, mats.sleeve), shB: mk(R3.sphere, mats.sleeve),
    ulF: mk(R3.unitCyl, mats.pants), llF: mk(R3.unitCyl, mats.pants), ulB: mk(R3.unitCyl, mats.pants), llB: mk(R3.unitCyl, mats.pants), knF: mk(R3.sphere, mats.pants), knB: mk(R3.sphere, mats.pants),
    shoeF: mk(R3.box, mats.shoe), shoeB: mk(R3.box, mats.shoe),
  };
  for (const k of ['haF', 'haB', 'elF', 'elB', 'shF', 'shB', 'knF', 'knB', 'neck', 'brim', 'hair', 'shoeF', 'shoeB']) P[k].castShadow = false;   // small parts: no shadow pass, far fewer draws
  const blob = new THREE.Mesh(R3.disc, new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: .35, depthWrite: false }));
  blob.rotation.x = -Math.PI / 2; blob.renderOrder = 2;
  return { grp, P, mats, blob, key: '' };
}
// a pool of scratch vectors, reused for every body every frame (no garbage on the console)
const VP = []; let vpi = 0;
const PV = (x, y, z) => (VP[vpi] || (VP[vpi] = new THREE.Vector3())).set(x, y, z) && VP[vpi++];
const PC = v => PV(v.x, v.y, v.z);
const ZAX = new THREE.Vector3(0, 0, 1);
const UP = new THREE.Vector3(0, 1, 0), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _d = new THREE.Vector3();
function segTo(m, a, b, r, r2) {   // stretch a unit cylinder from a to b
  _d.subVectors(b, a); const len = Math.max(.1, _d.length());
  m.position.addVectors(a, b).multiplyScalar(.5); m.scale.set(r, len, r2 ?? r); m.quaternion.setFromUnitVectors(UP, _d.divideScalar(len));
}
function hexA(c) { return c && c.startsWith && c.startsWith('#') ? hex(c) : null; }
function body3D(h, J, o = {}) {
  let B = R3.bodies.get(h);
  if (!B) { B = bodyParts(h); R3.bodies.set(h, B); R3.scene.add(B.grp); R3.scene.add(B.blob); }
  B.seen = R3.frame; B.grp.visible = true; vpi = 0;
  const S = o.src || h;   // a corpse record carries its person in .h: looks, size and skin come from them
  const lk = LOOKS[S.look] || LOOKS[S.type] || LOOKS.worker, W = S.W || 1, burnt = o.burnt || 0, d = J.dir || 1;
  const pale = S.infected ? TUNE.pallor : 0, dis = S.disc > 0 ? clamp(S.disc / 5, 0, .5) : 0, shade = burnt ? 1 - burnt * .85 : 1;
  const key = [lk === LOOKS.worker ? 'w' : S.look || S.type, pale, dis.toFixed(2), burnt.toFixed(2), o.dead ? 1 : 0].join('|');
  if (key !== B.key) {   // colours only change now and then
    B.key = key;
    const set = (m, c, k = 1) => { const v = hexA(c) || [70, 74, 76]; m.color.copy(col3(v, k * shade * (m.map ? 1.22 : 1))); };   // the textures are light grey: lift the colour back
    const skin = S.infected ? mix(hex(lk.skin), [146, 156, 148], clamp(.35 + pale * .3, 0, .8)) : mix(hex(lk.skin), [190, 196, 192], dis * .6);   // infected: a sick grey, never a pink balloon
    B.mats.skin.color.copy(col3(skin, shade * 1.12));
    set(B.mats.shirt, lk.shirt); set(B.mats.pants, lk.pants); set(B.mats.shoe, lk.shoe); set(B.mats.sleeve, lk.coat || lk.armor || lk.shirt);
    set(B.mats.coat, lk.coat || lk.shirt); set(B.mats.helmet, lk.helmet || lk.hat || '#333333'); set(B.mats.armor, lk.armor || lk.shirt);
    set(B.mats.torso, lk.armor || lk.vest || lk.overall || lk.shirt); if (lk.overall) set(B.mats.pants, lk.overall);
    set(B.mats.hair, ['#1d1a18', '#3a2a1e', '#5e4e38', '#7c7a74'][S.hair || 0], .9);
    B.mats.skin.emissive.setRGB(0, 0, 0);   // no glow: in the dark any red emissive turns heads pink
  }
  const P = B.P, zb = ((S.id || 0) * 37 % 5 - 2) * 2.5;
  const q = (k, z) => { const p = J[k]; return PV(p[0], -p[1], zb + z); };
  const neck = q('neck', 0), hip = q('hip', 0), head = q('head', 0);
  const tdir = _a.subVectors(neck, hip), tl = tdir.length() || 1;
  const sh = (z) => PV(J.neck[0] + (J.hip[0] - J.neck[0]) * .1, -(J.neck[1] + (J.hip[1] - J.neck[1]) * .1), zb + z);
  const arm = lk.armor ? 1.2 : 1, sw = 8.8 * W * arm;
  segTo(P.torso, PC(hip).addScaledVector(tdir, -.04), PC(neck).addScaledVector(tdir, .04), sw, sw * .62);
  P.torso.rotateY(0);
  P.pelvis.position.copy(hip); P.pelvis.scale.set(8 * W, 6 * W, 5.6 * W);
  if (lk.coat) { P.coat.visible = true; const bot = PC(hip).addScaledVector(tdir, -.62); segTo(P.coat, bot, PC(neck).addScaledVector(tdir, -.08), sw * 1.04, sw * .7); }
  else P.coat.visible = false;
  const hr = 7.4 * W;
  P.head.position.copy(head); P.head.scale.set(hr * .92, hr * 1.12, hr * .95);
  segTo(P.neck, neck, head, 2.8 * W);
  const cover = lk.helmet || lk.hat;
  if (cover) { P.helmet.visible = true; P.helmet.position.copy(head); P.helmet.position.y += hr * .12; P.helmet.scale.set(hr * 1.1, hr * (lk.hat ? .95 : 1.1), hr * 1.1); } else P.helmet.visible = false;
  if (lk.hat) { P.brim.visible = true; P.brim.position.copy(head); P.brim.position.x += d * hr * .25; P.brim.position.y += hr * .14; P.brim.scale.set(hr * 1.32, 1.1, hr * 1.22); P.brim.quaternion.identity(); } else P.brim.visible = false;
  if (!cover && !o.dead) { P.hair.visible = true; P.hair.position.copy(head); P.hair.position.x -= d * hr * .08; P.hair.position.y += hr * .05; P.hair.scale.set(hr * .97, hr * 1.14, hr * 1.0); P.hair.quaternion.setFromAxisAngle(ZAX, d * .25); } else P.hair.visible = false;
  const zF = 6.5 * W * d, zB = -6.5 * W * d;   // the front limbs are nearer the camera when facing right... both sides get depth
  const armS = (u, l, hd, el, shm, e, hn, z) => { const s0 = sh(z), e0 = q(e, z), h0 = q(hn, z); segTo(u, s0, e0, 2.9 * W * arm); segTo(l, e0, h0, 2.5 * W * arm); el.position.copy(e0); el.scale.setScalar(2.7 * W * arm); shm.position.copy(s0); shm.scale.setScalar(3.4 * W * arm); hd.position.copy(h0); hd.scale.set(3 * W, 3.3 * W, 2.6 * W); };
  armS(P.uaF, P.laF, P.haF, P.elF, P.shF, 'elbowF', 'handF', Math.abs(zF) + 1);
  armS(P.uaB, P.laB, P.haB, P.elB, P.shB, 'elbowB', 'handB', -Math.abs(zB) - 1);
  const legS = (u, l, kn, shoe, k, f, z, toe) => {
    const h0 = PV(J.hip[0], -J.hip[1], zb + z), k0 = q(k, z), f0 = q(f, z);
    segTo(u, h0, k0, 4.5 * W); segTo(l, k0, f0, 3.5 * W); kn.position.copy(k0); kn.scale.setScalar(4 * W);
    shoe.position.copy(f0); shoe.position.x += d * 3.2 * W; shoe.position.y += 1.2; shoe.scale.set(11.5 * W, 5 * W, 6.4 * W); shoe.rotation.set(0, 0, (toe || 0) * (d > 0 ? -1 : 1) * .6);
  };
  legS(P.ulF, P.llF, P.knF, P.shoeF, 'kneeF', 'footF', 3.6 * W, J.toeF);
  legS(P.ulB, P.llB, P.knB, P.shoeB, 'kneeB', 'footB', -3.6 * W, J.toeB);
  // a soft contact shadow under the feet
  const gy = groundAt(h.x), k = clamp(1 - (gy - (o.dead ? J.hip[1] : h.y)) / 300, .15, 1);
  B.blob.visible = true; B.blob.position.set(o.dead ? J.hip[0] : h.x, -gy + .6, zb); B.blob.scale.set(17 * W * k, 9 * W * k, 1); B.blob.material.opacity = .42 * k;
}
function bodiesStep(l, r) {
  const vis = h => h.x > l - 80 && h.x < r + 80;
  for (const c of G.corpses) if (!CRITTERS[c.h.type] && c.pts.hip.x > l - 100 && c.pts.hip.x < r + 100) body3D(c, ragdollJoints(c), { dead: true, burnt: c.burnt, src: c.h });
  for (const n of G.npcs) if (vis(n) && !CRITTERS[n.type]) body3D(n, pose(n, G.time));
  for (const h of G.hosts) if (vis(h) && !CRITTERS[h.type]) body3D(h, pose(h, G.time));
  for (const [h, B] of R3.bodies) if (B.seen !== R3.frame) {
    if (R3.frame - (B.seen || 0) > 600 || !(G.hosts.includes(h) || G.npcs.includes(h) || G.corpses.includes(h))) { R3.scene.remove(B.grp); R3.scene.remove(B.blob); B.grp.traverse(o => o.material && o.material.dispose && o.material.dispose()); B.blob.material.dispose(); R3.bodies.delete(h); }
    else { B.grp.visible = false; B.blob.visible = false; }
  }
}

// ---------- light ----------
function lightsStep(sb) {
  const bright = settings.brightness / 100, cx = G.cam.x;
  R3.hemi.color.copy(col3(mix(sb.ambient, [150, 165, 170], .5), 1.6 * bright)); R3.hemi.groundColor.copy(col3(sb.ambient, .35));
  R3.hemi.intensity = .22 + sb.out * .4; R3.amb.color.copy(col3(sb.ambient, 1.2 * bright)); R3.amb.intensity = .18;
  R3.scene.fog.color.copy(col3(sb.fog, .35)); R3.scene.fog.density = .00016 + (1 - sb.out) * .00008;
  // fixtures: an emissive housing for each ceiling light, created once per level
  const near = LV.lights.filter(L => Math.abs(L.x - cx) < 1500);
  for (const L of near) if (!R3.lightObjs.has(L)) {
    const fx = new THREE.Group();
    const hous = boxAt(new THREE.MeshStandardMaterial({ color: 0x1b2124, roughness: .5, metalness: .6 }), L.x - 50, L.x + 50, L.y - 10, L.y, -40, 20, false); fx.add(hous);
    const tube = boxAt(new THREE.MeshBasicMaterial({ color: col3(L.c, 1.3) }), L.x - 44, L.x + 44, L.y, L.y + 4, -34, 14, false); tube.castShadow = false; fx.add(tube); fx.userData.tube = tube;
    for (const dx of [-40, 40]) fx.add(boxAt(new THREE.MeshStandardMaterial({ color: 0x15191b }), L.x + dx - 1, L.x + dx + 1, WORLD.ceiling, L.y - 10, -12, -10, false));
    R3.lightObjs.set(L, fx); R3.scene.add(fx);
  }
  const ranked = near.map(L => { const fl = L.flick ? (noise1(G.time * 9 + L.x) > L.flick * .55 ? 1 : .25) : 1; L.cur = fl; return L; })
    .sort((a, b) => Math.abs(a.x - cx) - Math.abs(b.x - cx));
  R3.spots.forEach((s, i) => {
    const L = ranked[i];
    if (!L) { s.intensity = 0; s.visible = false; return; }
    s.visible = true; setC(s.color, L.c); s.intensity = 4.2 * (L.cur ?? 1) * bright;
    s.position.set(L.x, -L.y - 8, 10); s.target.position.set(L.x + 10, 0, -95);   // aimed down and back: a pool on the floor that climbs the wall
    s.distance = Math.max(700, L.r * 1.9);
  });
  for (const [L, fx] of R3.lightObjs) { if (Math.abs(L.x - cx) > 2200) { R3.scene.remove(fx); R3.lightObjs.delete(L); continue; } setC(fx.userData.tube.material.color, L.c, .35 + (L.cur ?? 1) * 1.1); }
  // coloured glows from machines: tanks, alarms, furnaces, vents, grinders, monitors
  const gl = [];
  const add = (x, y, c, a, r = 420) => { if (Math.abs(x - cx) < 1300) gl.push({ x, y, c, a, r }); };
  for (const t of LV.tanks) if (!t.burst) add(t.x, -170, TANK_RGB(t), .9, 320);
  if (G.alarm) for (const p of LV.posts) add(p.x, -380, [255, 40, 30], (Math.sin(G.time * 6 + p.x) + 1) / 2 * 2.2, 900);
  for (const v of LV.vents) { if (ventActive(v, G.mtime)) add(v.x, -120, [255, 130, 50], 2.4, 700); else if (ventWarning(v, G.mtime)) add(v.x, -20, [255, 120, 40], 1, 260); }
  for (const gr of LV.grinders) if (gr.run > 0) add(gr.x, -150, [255, 90, 60], gr.run, 500);
  for (const d of LV.decor) { if (d.type === 'furnaces') add(d.x + d.w / 2, -170, [255, 110, 40], 1.4, 600); else if (d.type === 'bench' && d.monitor) add(d.monitor + 17, -70, [90, 200, 190], .6, 180); else if (d.type === 'servers') add(d.x + d.w / 2, -120, [90, 220, 140], .7, 320); else if (d.type === 'dish' && !G.intro.done) add(d.x, -60, [220, 70, 70], .8 + Math.sin(G.time * 3) * .3, 160); }
  for (const f of G.fx) if (f.kind === 'tendril' && f.b) add(f.b.x, f.b.y - 70, [220, 40, 50], 1.5 * (1 - f.t), 200);
  for (const z of LV.zones) if (z.kind === 'acid') add((z.x0 + z.x1) / 2, -10, [190, 230, 60], .7, 320);
  gl.sort((a, b) => b.a - a.a || Math.abs(a.x - cx) - Math.abs(b.x - cx));
  R3.glows.forEach((p, i) => { const q = gl[i]; if (!q) { p.intensity = 0; return; } setC(p.color, q.c); p.intensity = q.a * 1.2 * bright; p.distance = q.r; p.position.set(q.x, -q.y, 30); });
}

// ---------- decals on the floor: real stains in perspective ----------
function decalsStep(l, r) {
  if (!R3.decals) { R3.decals = new THREE.InstancedMesh(R3.disc, new THREE.MeshStandardMaterial({ color: 0x5a0a10, roughness: .25, transparent: true, opacity: .8, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }), 400); R3.decals.renderOrder = 2; R3.decals.frustumCulled = false; R3.decals.receiveShadow = true; R3.scene.add(R3.decals); }
  if (!R3.dtmp) R3.dtmp = { m: new THREE.Matrix4(), q: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2), s: new THREE.Vector3(), p: new THREE.Vector3() };
  const { m, q, s, p } = R3.dtmp;
  let n = 0;
  for (const d of G.decals) { if (n >= 400) break; if (d.x < l - 40 || d.x > r + 40 || d.y < -6 || d.y > 6) continue; p.set(d.x, .35 + n * .002, ((d.x * 7.3) % 40) - 20); s.set(d.r * 1.9, d.r * 1.3, 1); m.compose(p, q, s); R3.decals.setMatrixAt(n++, m); }
  R3.decals.count = n; R3.decals.instanceMatrix.needsUpdate = true;
}

// ---------- the frame ----------
function render3D() {
  R3.frame++;
  const sb = sectionBlend(G.cam.x), Z = R.S * G.cam.zoom;
  R.frameShake = [G.cam.shake ? rand(-G.cam.shake, G.cam.shake) : 0, G.cam.shake ? rand(-G.cam.shake, G.cam.shake) : 0];
  // back: sky and the far city
  g = R3.bgG; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, R3.bg.width, R3.bg.height); drawSky(sb); drawFar(sb);
  // the play plane: everything that stands at the back of the play area
  g = R3.pg; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, R3.pc.width, R3.pc.height);
  worldT(1); const [l, r] = viewX(1);
  for (const d of LV.decor) { const w = d.w || 260; if (d.x + w + 120 > l && d.x - 160 < r) (DECOR[d.type] || (() => {}))(d, l, r); }
  drawDevicesBack(l, r);
  for (const p of LV.pools) if (l < p.x1 + 50 && r > p.x0 - 50) drawBasin(p);
  for (const ld of LV.ladders || []) if (ld.x > l - 40 && ld.x < r + 40) drawLadder(ld);
  if (typeof drawWorld2 === 'function') drawWorld2(l, r);
  drawZones(l, r);
  for (const d of G.decals) if (d.x > l - 20 && d.x < r + 20 && (d.y < -6 || d.y > 6)) { if (d.glass) ell(d.x, d.y, d.r * .5, d.r * 1.4, 'rgba(120,14,22,.55)'); else ell(d.x, d.y, d.r * 1.8, d.r * .45, d.c ? rgb(d.c, .55) : 'rgba(110,12,20,.7)'); }
  drawDevicesFloor(l, r);
  for (const s of LV.drones) if (s.x > l - 100 && s.x < r + 100) drawDrone(s);
  drawIntroItems();
  R3.ptex.needsUpdate = true;
  // 3D
  const t = G.time || 0, hx = (noise1(t * .35) - .5) * 5 + (noise1(t * 1.1 + 40) - .5) * 1.2, hy = (noise1(t * .3 + 9) - .5) * 3.5;
  const sx = R.frameShake[0] + hx, sy = R.frameShake[1] + hy;
  const cx = G.cam.x - sx / Z, cy = G.cam.y - sy / Z, tanH = Math.tan(R3.cam.fov * Math.PI / 360), D = (R.H / 2) / (Z * tanH);
  R3.cam.position.set(cx, -cy, D); R3.cam.lookAt(cx, -cy, 0); R3.cam.far = D + 3000; R3.cam.near = Math.max(10, D * .15); R3.cam.updateProjectionMatrix();
  const k = (D - PLANE_Z) / D; R3.plane.position.set(cx, -cy, PLANE_Z); R3.plane.scale.set(R.W / Z * k, R.H / Z * k, 1);
  chunksStep(); lightsStep(sb); bodiesStep(l, r); decalsStep(l, r);
  R3.rd.render(R3.scene, R3.cam);
  // front: the 2D layer on top
  g = R.g; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, R.c.width, R.c.height);
  worldT(1);
  { const c = typeof controllable === 'function' ? controllable() : [];
    const L = G.leader && c.includes(G.leader) ? G.leader : null;
    Input.lead = L ? [R.W / 2 + (L.x - G.cam.x) * Z, R.H / 2 + (L.y - 50 - G.cam.y) * Z] : c.length ? [R.W / 2 + (c.reduce((a, h) => a + h.x, 0) / c.length - G.cam.x) * Z, R.H / 2 + (c[0].y - 50 - G.cam.y) * Z] : null; }
  const vis = h => h.x > l - 80 && h.x < r + 80;
  for (const c of G.corpses) if (CRITTERS[c.h.type] && c.pts.hip.x > l - 100 && c.pts.hip.x < r + 100) drawBody(ragdollJoints(c), c.h, { dead: true, burnt: c.burnt });
  for (const n of G.npcs) if (vis(n) && CRITTERS[n.type]) drawBody(pose(n, G.time), n);
  for (const h of G.hosts) if (vis(h) && CRITTERS[h.type]) drawBody(pose(h, G.time), h);
  frontMarks(vis);
  drawProjectiles();
  drawParasite(); drawTendrils(); drawParticles(false);
  drawWater(l, r);
  drawDark(l, r);
  volumetrics(sb);
  fog(sb);
  drawFocus(); drawLeader(); drawEntries();
  foreground();
  rain(sb);
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.drawImage(R.vig, 0, 0);
  g.globalAlpha = .7; g.fillStyle = g.createPattern(R.grain, 'repeat'); g.save(); g.translate(rand(0, 160), rand(0, 160)); g.fillRect(-160, -160, R.c.width + 320, R.c.height + 320); g.restore(); g.globalAlpha = 1;
  drawScreenFx();
  drawWill(); Plan.draw();
  const lb = G.mode === 'play' ? (!G.intro.done ? 1 - clamp((G.intro.t - 3) / 2, 0, .6) : G.ending ? clamp(G.ending.t / 2, 0, 1) : 0) : 0;
  if (lb > 0) { const bh = R.c.height * .1 * lb; g.fillStyle = '#000'; g.fillRect(0, 0, R.c.width, bh); g.fillRect(0, R.c.height - bh, R.c.width, bh); }
  R.frameShake = null;
}
// what used to sit on the bodies in 2D: kit, speech marks, ? and !, infection marks
function frontMarks(vis) {
  for (const n of G.npcs) if (vis(n) && (n.soldier || n.flamer) && n.alive && !n.infected) {
    const J = pose(n, G.time), d = n.face || 1, hx = J.handF[0], hy = J.handF[1];
    if (n.soldier) { line(hx - d * 8, hy + 2, hx + d * 26, hy - 1, '#1a1d1e', 4); rect(hx - d * 2 - 3, hy, 6, 7, '#1a1d1e');
      if (n.aimAt && n.aimT > 0) { g.globalAlpha = .25 + .6 * clamp(n.aimT / .75, 0, 1); line(hx + d * 26, hy - 1, n.aimAt.x, n.aimAt.y - 55, '#ff2a1a', 1); g.globalAlpha = 1; } }
    if (n.flamer) { line(hx - d * 4, hy, hx + d * 22, hy - 2, '#2a2c2a', 3); ell(hx + d * 24, hy - 2, n.flameT > 0 ? 4 : n.windT > 0 ? 3 : 1.6, n.flameT > 0 ? 3 : 2, n.flameT > 0 ? '#ffb040' : '#5ab0ff'); }
  }
  for (const n of G.npcs) if (vis(n) && n.talk && n.alive && !n.infected) {
    const x = n.x + n.face * 14, y = n.y - 112 * n.H - 2; g.fillStyle = 'rgba(225,225,215,.55)';
    for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(x + n.face * i * 6, y - (Math.sin(G.time * 6 + i) + 1) * 1.5, 1.7, 0, 7); g.fill(); }
  }
  for (const n of G.npcs) if (vis(n) && G.mode === 'play' && !CRITTERS[n.type]) {
    const alert = ['alert', 'flee', 'hunt', 'cower'].includes(n.state), sus = clamp(n.scared, 0, 1);
    if (!alert && sus < .15) continue;
    const x = n.x, y = n.y - 112 * n.H - 6;
    g.font = 'bold 22px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    if (alert) { g.fillStyle = `rgba(230,60,50,${n.state === 'cower' ? .55 : .95})`; g.fillText('!', x, y); continue; }
    g.fillStyle = 'rgba(220,220,210,.28)'; g.fillText('?', x, y);
    g.save(); g.beginPath(); g.rect(x - 10, y - 18 + 18 * (1 - sus), 20, 18 * sus + 2); g.clip(); g.fillStyle = 'rgba(240,190,70,.95)'; g.fillText('?', x, y); g.restore();
  }
  if (G.mode === 'play') for (const n of [...G.npcs, ...G.hosts]) if (vis(n)) drawMarks(n);
}
function show3D(on) { if (!R3.ok) return; R3.c3.style.display = on ? '' : 'none'; R3.bg.style.display = on ? '' : 'none'; }
