'use strict';
// SPREAD rebuild: rendering. Layered parallax, light map (multiply), volumetric beams, fog, wet reflections,
// faceless characters, ragdolls, water, fire. Everything is drawn in code: no image assets.
const LQ = 4; // light map resolution divisor (soft light upsamples well)
const R = { c: null, g: null, W: 960, H: 540, dpr: 1, S: 1, lc: null, lg: null, vig: null, grain: null, Z: 1 };
function setupRender() {
  R.c = $('scene'); R.g = R.c.getContext('2d');
  R.lc = document.createElement('canvas'); R.lg = R.lc.getContext('2d');
  R.grain = document.createElement('canvas'); R.grain.width = R.grain.height = 160;
  const gg = R.grain.getContext('2d'), id = gg.createImageData(160, 160);
  for (let i = 0; i < id.data.length; i += 4) { const v = Math.random() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 22; }
  gg.putImageData(id, 0, 0);
  resizeRender(); addEventListener('resize', resizeRender);
  if (typeof setup3D === 'function') setup3D();
}
function resizeRender() {
  R.W = innerWidth; R.H = innerHeight;
  let d = Math.min(devicePixelRatio || 1, 1.5); if (R.W * d > 1920) d = 1920 / R.W; d *= R.quality || 1;
  R.dpr = d; R.c.width = Math.round(R.W * d); R.c.height = Math.round(R.H * d);
  R.lc.width = Math.ceil(R.W / LQ); R.lc.height = Math.ceil(R.H / LQ);
  R.S = Math.min(R.H / 540, R.W / 700) * 1.24;
  R.vig = document.createElement('canvas'); R.vig.width = R.c.width; R.vig.height = R.c.height;
  const v = R.vig.getContext('2d'), w = R.vig.width, h = R.vig.height, gr = v.createRadialGradient(w * .5, h * .48, h * .25, w * .5, h * .5, Math.max(w, h) * .72);
  gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(.6, 'rgba(2,4,6,.35)'); gr.addColorStop(1, 'rgba(1,2,3,.92)'); v.fillStyle = gr; v.fillRect(0, 0, w, h);
  if (typeof resize3D === 'function') resize3D();
}
const rgb = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
const mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
const hex = s => [parseInt(s.slice(1, 3), 16), parseInt(s.slice(3, 5), 16), parseInt(s.slice(5, 7), 16)];
function sectionBlend(x) {
  const T = LV.themes, pack = q => ({ tint: q.tint, ambient: hex(q.ambient), fog: hex(q.fog), wall: q.wall, out: q.outdoor ? 1 : 0 });
  for (let i = 0; i < T.length - 1; i++) {
    const a = T[i], b = T[i + 1];
    if (x < b.x - 150) return pack(a);
    if (x < b.x + 150) { const t = smooth((x - (b.x - 150)) / 300), A = pack(a), Bq = pack(b); return { tint: mix(A.tint, Bq.tint, t), ambient: mix(A.ambient, Bq.ambient, t), fog: mix(A.fog, Bq.fog, t), wall: mix(A.wall, Bq.wall, t), out: lerp(A.out, Bq.out, t) }; }
  }
  return pack(T[T.length - 1]);
}
function themeSpans(l, r) { // [x0, x1, theme] pieces of the level that overlap the view
  const T = LV.themes, out = [];
  for (let i = 0; i < T.length; i++) { const x0 = T[i].x, x1 = i + 1 < T.length ? T[i + 1].x : WORLD.right + 600; if (x1 > l && x0 < r) out.push([Math.max(l, x0), Math.min(r, x1), T[i]]); }
  return out;
}
function floorSpans(a, b) { // pieces of [a, b] that are solid floor (not a basin)
  let segs = [[a, b]];
  for (const p of LV.pools) segs = segs.flatMap(([x0, x1]) => p.x1 <= x0 || p.x0 >= x1 ? [[x0, x1]] : [[x0, p.x0], [p.x1, x1]].filter(([u, v]) => v > u));
  return segs;
}
const outAt = x => themeAt(x).outdoor ? 1 : 0;

// ---------- primitive helpers (world space) ----------
let g;
function rect(x, y, w, h, c) { g.fillStyle = c; g.fillRect(x, y, w, h); }
function line(x, y, X, Y, c, w = 1) { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.moveTo(x, y); g.lineTo(X, Y); g.stroke(); }
function poly(pts, c) { g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]); g.closePath(); g.fillStyle = c; g.fill(); }
function ell(x, y, rx, ry, c, rot = 0) { g.beginPath(); g.ellipse(x, y, Math.max(.1, rx), Math.max(.1, ry), rot, 0, Math.PI * 2); g.fillStyle = c; g.fill(); }
function lin(x, y, X, Y, stops) { const f = g.createLinearGradient(x, y, X, Y); for (const [o, c] of stops) f.addColorStop(o, c); return f; }
function rad(x, y, r, stops) { const f = g.createRadialGradient(x, y, 0, x, y, r); for (const [o, c] of stops) f.addColorStop(o, c); return f; }
function panel(x, y, w, h, base, edge = '#00000055') { rect(x, y, w, h, base); line(x, y + .5, x + w, y + .5, '#ffffff12', 1); line(x, y + h - .5, x + w, y + h - .5, edge, 1.5); }
function pipeH(x0, x1, y, r, c) { rect(x0, y - r, x1 - x0, r * 2, lin(0, y - r, 0, y + r, [[0, '#0b0f12'], [.3, c], [.55, '#ffffff22'], [.75, c], [1, '#05080a']])); }
function pipeV(x, y0, y1, r, c) { rect(x - r, y0, r * 2, y1 - y0, lin(x - r, 0, x + r, 0, [[0, '#0b0f12'], [.3, c], [.5, '#ffffff1c'], [.7, c], [1, '#05080a']])); }
function stripes(x, y, w, h, a = '#8a7230', b = '#15181a') { g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); rect(x, y, w, h, b); g.fillStyle = a; for (let i = -h; i < w; i += 16) { g.beginPath(); g.moveTo(x + i, y + h); g.lineTo(x + i + 8, y + h); g.lineTo(x + i + 8 + h, y); g.lineTo(x + i + h, y); g.fill(); } g.restore(); }

// ---------- camera transforms ----------
function worldT(f = 1, cam = G.cam) {
  const Z = R.S * lerp(1, cam.zoom, f) * (f < 1 ? lerp(.82, 1, f) : 1), d = R.dpr;
  const t = G.time || 0, hx = (noise1(t * .35) - .5) * 5 + (noise1(t * 1.1 + 40) - .5) * 1.2, hy = (noise1(t * .3 + 9) - .5) * 3.5;   // handheld drift
  const fs = R.frameShake, sx = (fs ? fs[0] : cam.shake ? rand(-cam.shake, cam.shake) : 0) * f + hx * f, sy = (fs ? fs[1] : cam.shake ? rand(-cam.shake, cam.shake) : 0) * f + hy * f;
  g.setTransform(d * Z, 0, 0, d * Z, d * (R.W / 2 - cam.x * f * Z + sx), d * (R.H / 2 - cam.y * Z * lerp(.6, 1, f) + sy));
  return Z;
}
function viewX(f = 1) { const Z = R.S * lerp(1, G.cam.zoom, f) * (f < 1 ? lerp(.82, 1, f) : 1); return [G.cam.x * f - R.W / 2 / Z, G.cam.x * f + R.W / 2 / Z, Z]; }

// ---------- background layers ----------
function drawSky(sb) {
  g.setTransform(R.dpr, 0, 0, R.dpr, 0, 0);
  const t = sb.tint, out = sb.out;
  const top = mix(mix(t, [8, 10, 14], .5), [10, 16, 30], out), bot = mix(t, [30, 38, 52], out);
  g.fillStyle = lin(0, 0, 0, R.H, [[0, rgb(top)], [.65, rgb(bot)], [1, rgb(mix(bot, [0, 0, 0], .4))]]); g.fillRect(0, 0, R.W, R.H);
}
function drawFar(sb) {
  const f = .28; worldT(f); const [l, r] = viewX(f); const t = sb.tint, out = sb.out;
  const dark = rgb(mix(t, [4, 6, 8], .55)), dark2 = rgb(mix(t, [6, 8, 10], .35));
  if (out < 1) {
    g.globalAlpha = 1 - out;
    for (let c = Math.floor(l / 230) - 1; c < r / 230 + 1; c++) {
      const x = c * 230, k = hash(c * 3.1 + LV.seed * .01), k2 = hash(c * 7.7);
      if (k < .35) { const h = 260 + k2 * 140; rect(x + 30, -h, 110, h + 120, dark); ell(x + 85, -h, 55, 18, dark); rect(x + 40, -h * .6, 90, 6, dark2); }
      else if (k < .6) { rect(x, -380, 230, 8, dark2); for (let i = 0; i < 6; i++) line(x + i * 40, -372, x + i * 40 + 40, -330, dark2, 3); rect(x, -330, 230, 6, dark2); }
      else if (k < .8) { const h = 300 + k2 * 160; rect(x + 80, -h, 28, h + 100, dark); rect(x + 60, -h, 68, 14, dark); }
      else { for (let i = 0; i < 4; i++) rect(x + 20 + i * 48, -200 - hash(c + i) * 120, 30, 320, dark); }
      if (k2 > .55) { const bl = (Math.sin(G.time * (1 + k * 2) + c) > .6) ? .9 : .25; ell(x + 60 + k * 100, -180 - k2 * 150, 1.8, 1.8, `rgba(200,80,60,${bl})`); }
    }
    g.globalAlpha = 1;
  }
  if (out > 0) { // the city beyond the fence
    g.globalAlpha = out;
    for (let c = Math.floor(l / 70) - 1; c < r / 70 + 1; c++) {
      const x = c * 70, k = hash(c * 1.37 + 9), h = 120 + k * 330 + (hash(c * .3) > .85 ? 200 : 0);
      rect(x, -h - 20, 62, h + 200, '#0b111b');
      for (let wy = -h; wy < -30; wy += 14) for (let wx = 6; wx < 56; wx += 11) if (hash(c * 31 + wy * .7 + wx) > .72) rect(x + wx, wy, 5, 7, `rgba(${220 + k * 30 | 0},${170 + k * 40 | 0},110,${.25 + hash(wx + wy) * .5})`);
      if (k > .9) ell(x + 30, -h - 24, 2, 2, Math.sin(G.time * 3 + c) > 0 ? '#ff4b3a' : '#5a1a14');
    }
    g.fillStyle = lin(0, -320, 0, 40, [[0, 'rgba(90,60,50,0)'], [1, 'rgba(120,80,60,.25)']]); g.fillRect(l, -320, r - l, 360);
    g.globalAlpha = 1;
  }
}
function drawMid(sb) {
  if (sb.out >= 1) return;
  const f = .62; worldT(f); const [l, r] = viewX(f); const t = sb.tint;
  g.globalAlpha = 1 - sb.out;
  const wall = rgb(mix(t, [10, 12, 14], .2));
  rect(l - 10, -470, r - l + 20, 520, wall);
  for (let c = Math.floor(l / 320) - 1; c < r / 320 + 1; c++) {
    const x = c * 320, k = hash(c * 5.3);
    rect(x + 40, -300, 200, 150, rgb(mix(t, [0, 0, 0], .4)));
    rect(x + 46, -294, 188, 138, lin(0, -294, 0, -156, [[0, rgb(mix(t, [120, 150, 160], .35))], [1, rgb(mix(t, [40, 50, 56], .3))]]));
    if (k > .35) {
      const px = x + 70 + ((G.time * (12 + k * 20) + k * 300) % 160), bob = Math.abs(Math.sin(G.time * 5 + c)) * 2;
      const sil = rgb(mix(t, [6, 8, 10], .2));
      ell(px, -222 - bob, 5, 6, sil); rect(px - 5, -215 - bob, 10, 26, sil); rect(px - 4, -190, 3, 22, sil); rect(px + 1, -190, 3, 22, sil);
    }
    line(x + 140, -294, x + 140, -156, wall, 4); line(x + 46, -225, x + 234, -225, wall, 3);
    pipeH(x, x + 320, -360, 9, rgb(mix(t, [60, 70, 76], .5)));
    if (k > .7) { g.save(); g.translate(x + 280, -110); g.rotate(G.time * (2 + k)); for (let i = 0; i < 4; i++) { g.rotate(Math.PI / 2); ell(14, 0, 16, 5, rgb(mix(t, [30, 36, 40], .5))); } g.restore(); }
  }
  g.globalAlpha = 1;
}

// ---------- the room (play layer, behind actors) ----------
function drawRoom(sb) {
  worldT(1); const [l, r] = viewX(1);
  for (const [a, b, th] of themeSpans(l - 20, r + 20)) {
    if (th.outdoor) continue;
    const t = th.tint, wallC = rgb(mix(t, th.wall, .5)), wallD = rgb(mix(t, th.wall.map(v => v * .47), .5)), seam = rgb(mix(t, [20, 24, 26], .5));
    rect(a, WORLD.ceiling - 40, b - a, 60, '#07090b');
    rect(a, WORLD.ceiling + 20, b - a, -WORLD.ceiling - 20, lin(0, WORLD.ceiling, 0, 0, [[0, wallD], [.5, wallC], [1, wallD]]));
    for (let x = Math.ceil(a / 120) * 120; x < b; x += 120) { line(x, WORLD.ceiling + 20, x, -2, seam, 2); if (hash(x) > .7) rect(x + 10, -140 + hash(x * 3) * 80, 30 + hash(x * 5) * 60, 4 + hash(x * 7) * 30, 'rgba(20,16,10,.25)'); }
    rect(a, -96, b - a, 4, seam); rect(a, -60, b - a, 60, lin(0, -60, 0, 0, [[0, wallD], [1, '#0b0e10']]));
    pipeH(a, b, -395, 11, '#3d4a50'); pipeH(a, b, -370, 5, '#5a4a3a');
    for (let x = Math.ceil(a / 400) * 400; x < b; x += 400) rect(x - 6, -405, 12, 30, '#1a2024');
  }
  for (const d of LV.decor) { const w = d.w || 260; if (d.x + w + 120 > l && d.x - 160 < r) (DECOR[d.type] || (() => {}))(d, l, r); }
  drawDevicesBack(l, r);
  // floor
  for (const [a, b, th] of themeSpans(l - 10, r + 10)) for (const [x0, x1] of floorSpans(a, b)) {
    const t = th.tint, outdoor = th.outdoor;
    rect(x0, 0, x1 - x0, 220, lin(0, 0, 0, 220, [[0, outdoor ? '#2b3238' : rgb(mix(t, [92, 104, 108], .5))], [.05, outdoor ? '#1c2228' : rgb(mix(t, [56, 64, 68], .5))], [1, '#06080a']]));
    for (let x = Math.ceil(x0 / 90) * 90; x < x1; x += 90) line(x, 1, x - 50, 220, 'rgba(0,0,0,.25)', 1.5);
    line(x0, 18, x1, 18, 'rgba(0,0,0,.25)', 1); line(x0, 56, x1, 56, 'rgba(0,0,0,.2)', 1.5);
  }
  for (const p of LV.pools) if (l < p.x1 + 50 && r > p.x0 - 50) drawBasin(p);
  for (const s of LV.steps) if (s.x1 > l && s.x0 < r) drawStep(s);
  for (const ld of LV.ladders || []) if (ld.x > l - 40 && ld.x < r + 40) drawLadder(ld);
  if (typeof drawWorld2 === "function") drawWorld2(l, r);
  drawZones(l, r);
  for (const d of G.decals) if (d.x > l - 20 && d.x < r + 20) {
    if (d.glass) ell(d.x, d.y, d.r * .5, d.r * 1.4, 'rgba(120,14,22,.55)');
    else if (d.c) ell(d.x, d.y, d.r * 1.8, d.r * .45, rgb(d.c, .55));
    else ell(d.x, d.y, d.r * 1.8, d.r * .45, d.chunk ? 'rgba(70,10,14,.85)' : 'rgba(110,12,20,.7)');
  }
  drawDevicesFloor(l, r);
}
function drawBasin(P) {
  poly([[P.x0, 0], [P.x0 + P.slope, P.depth], [P.x1 - P.slope, P.depth], [P.x1, 0], [P.x1, 240], [P.x0, 240]], '#14191c');
  g.fillStyle = lin(0, 0, 0, P.depth, [[0, '#4a5554'], [1, '#232b2c']]);
  g.beginPath(); g.moveTo(P.x0, 0); g.lineTo(P.x0 + P.slope, P.depth); g.lineTo(P.x1 - P.slope, P.depth); g.lineTo(P.x1, 0); g.lineTo(P.x1, -6); g.lineTo(P.x0, -6); g.closePath(); g.fill();
  rect(P.x0 + P.slope, P.depth, P.x1 - P.x0 - P.slope * 2, 4, '#0e1314');
  for (let x = P.x0 + 160; x < P.x1 - 160; x += 140) rect(x, P.depth - 18 - hash(x) * 10, 30 + hash(x * 3) * 40, 18 + hash(x) * 10, '#1d2526');
  g.fillStyle = 'rgba(30,60,50,.35)'; for (let x = P.x0; x < P.x1; x += 30) { const gy = groundAt(x); if (gy > P.water + 4) g.fillRect(x, gy - 3, 30, 3); }
  // inflow from the ceiling and a ladder out
  const ix = P.x0 + 420;
  pipeH(P.x0 + 300, ix + 10, -250, 14, '#3a4848'); pipeV(P.x1 - 60, -420, -20, 12, '#334042');
  for (let y = -10; y < P.depth - 4; y += 18) line(P.x1 - 120, y, P.x1 - 96, y, '#4a5658', 2);
  if (P.water < P.depth - 20 && LV.valves.some(v => LV.pools[v.pool] === P && G.hosts.some(h => h.held && h.task === v))) {
    g.fillStyle = lin(0, -250, 0, P.water, [[0, 'rgba(150,200,210,.35)'], [1, 'rgba(150,200,210,.1)']]); g.fillRect(ix, -244, 14, 244 + P.water);
  }
}
// a steel ladder up to a deck; a raised one hangs from the top until someone up there lets it down
function drawLadder(ld) {
  const top = ld.top, bot = ld.up ? top + 64 : groundAt(ld.x), x = ld.x;
  const col = '#3a4448', hi = 'rgba(150,160,164,.55)';
  rect(x - 13, top - 30, 3, bot - top + 30, col); rect(x + 10, top - 30, 3, bot - top + 30, col);
  line(x - 12, top - 30, x - 12, bot, hi, 1); line(x + 11, top - 30, x + 11, bot, hi, 1);
  for (let y = top - 22; y < bot - 4; y += 16) { rect(x - 10, y, 20, 3, '#2c3438'); line(x - 10, y, x + 10, y, hi, 1); }
  if (ld.up) { rect(x - 15, top - 4, 30, 5, '#1c2224'); rect(x - 4, bot - 6, 8, 6, '#b08a2a'); }   // the latch
}
function drawStep(s) {
  if (s.deck) {   // a mezzanine on legs, with a ladder that only small things and wings can use
    const top = s.y, w = s.x1 - s.x0;
    rect(s.x0, top, w, 10, lin(0, top, 0, top + 10, [[0, '#50595c'], [1, '#262d30']])); stripes(s.x0, top, w, 4);
    for (const x of [s.x0 + 6, s.x1 - 12]) rect(x, top + 10, 6, -top - 10, '#20272a');
    for (let x = s.x0 + 10; x < s.x1 - 10; x += 16) line(x, top, x, top - 26, 'rgba(110,120,124,.6)', 1.5);
    line(s.x0, top - 26, s.x1, top - 26, 'rgba(130,140,144,.7)', 2);
    return;
  }
  const top = s.y, w = s.x1 - s.x0;
  rect(s.x0, top, w, -top + 4, lin(0, top, 0, 0, [[0, '#4a5457'], [.12, '#353e41'], [1, '#1a2022']]));
  stripes(s.x0, top, w, 6);
  for (let x = s.x0 + 20; x < s.x1 - 10; x += 40) line(x, top + 10, x, -2, 'rgba(0,0,0,.3)', 2);
  line(s.x0, top, s.x0, 0, '#0b0e10', 2); line(s.x1, top, s.x1, 0, '#0b0e10', 2);
}
function drawZones(l, r) {
  for (const z of LV.zones) {
    if (z.x1 < l || z.x0 > r) continue;
    const age = clamp((G.time - (z.born || -9)) / .8, 0, 1), cx = (z.x0 + z.x1) / 2, hw = (z.x1 - z.x0) / 2 * age;
    if (z.kind === 'slime') { ell(cx, 1, hw, 5, 'rgba(120,210,180,.35)'); for (let i = 0; i < 6; i++) ell(cx + (hash(i + z.x0) - .5) * hw * 1.6, 0, 16, 2, 'rgba(220,255,240,.35)'); }
    else if (z.kind === 'acid') { ell(cx, 1, hw, 5, 'rgba(190,220,50,.45)'); for (let i = 0; i < 8; i++) { const bx = cx + (hash(i * 3 + z.x0) - .5) * hw * 1.7, k = (G.time * 1.5 + i * .37) % 1; ell(bx, -1 - k * 3, 2 + k * 3, 1.4 + k * 2, `rgba(220,255,120,${.6 - k * .6})`); } }
    else if (z.kind === 'jelly') { ell(cx, 0, hw, 6 + Math.sin(G.time * 6) * 1.5, 'rgba(225,120,205,.42)'); ell(cx - hw * .3, -2, hw * .4, 2, 'rgba(255,220,250,.35)'); }
    else if (z.kind !== 'lowg' && z.kind !== 'gas') drawZone2(z, cx, hw);
    else if (z.kind === 'lowg') { g.fillStyle = lin(0, -400, 0, 0, [[0, 'rgba(150,170,235,0)'], [1, 'rgba(150,170,235,.08)']]); g.fillRect(z.x0, -420, z.x1 - z.x0, 420); }
  }
}

// ---------- decoration, by type ----------
// Scale: a person is about 92 units tall, so a metre is about 51 units. Furniture is drawn to that.
const M = 51;
function labTable(x, w, y = -47) {   // a steel lab bench, ~0.92 m
  rect(x - 2, y - 5, w + 4, 5, '#8d9a99'); rect(x - 2, y, w + 4, 2.5, '#3a4446'); line(x - 2, y - 4.5, x + w + 2, y - 4.5, 'rgba(255,255,255,.18)', 1);
  const cab = w > 140;   // long benches get a cabinet bank
  if (cab) { rect(x + w - 74, y + 3, 68, -y - 5, '#323c40'); for (let i = 0; i < 2; i++) { rect(x + w - 71 + i * 33, y + 6, 30, -y - 11, '#3a464a'); rect(x + w - 58 + i * 33, y + 9, 6, 1.6, '#1c2426'); } }
  rect(x + 5, y + 2, 4, -y - 2, '#2e383c'); rect(x + (cab ? w - 80 : w - 9), y + 2, 4, -y - 2, '#2e383c');
  rect(x + 5, -9, (cab ? w - 82 : w - 10), 2.5, '#262e31'); rect(x + 3, -2, 8, 2, '#1a2023'); rect(x + w - 11, -2, 8, 2, '#1a2023');
}
function monitor(x, y, w = 34, h = 22, on = true) {   // y is the bench top
  const top = y - h - 7;
  rect(x, top, w, h, '#1a2125'); rect(x + 2, top + 2, w - 4, h - 4, on ? '#143236' : '#0b1012');
  if (on) for (let i = 0; i < 4; i++) rect(x + 5, top + 5 + i * 3.6, (w - 12) * hash(x + i + Math.floor(G.time * 2)), 1.1, '#64b0a8');
  rect(x + w / 2 - 1.5, top + h, 3, 6, '#20282c'); rect(x + w / 2 - 7, y - 2, 14, 2, '#20282c');
  rect(x + w + 6, y - 3, 16, 3, '#20282c');   // keyboard
}
function glassware(x, y) {
  rect(x, y - 16, 6, 16, 'rgba(170,200,205,.45)'); rect(x, y - 16, 6, 1.4, 'rgba(230,250,250,.6)'); rect(x + 1, y - 6, 4, 6, 'rgba(90,170,150,.5)');
  rect(x + 10, y - 10, 5, 10, 'rgba(180,200,205,.4)'); rect(x + 11, y - 4, 3, 4, 'rgba(200,120,110,.45)');
  poly([[x + 20, y], [x + 31, y], [x + 27.5, y - 9], [x + 27.5, y - 15], [x + 23.5, y - 15], [x + 23.5, y - 9]], 'rgba(170,200,205,.4)'); rect(x + 21.5, y - 4, 8, 4, 'rgba(120,180,200,.45)');
}
function tank(x, y, h, w = 64) {
  rect(x - w / 2 - 6, y - 14, w + 12, 14, '#2a3236'); rect(x - w / 2 - 6, y + h, w + 12, 16, '#2a3236');
  rect(x - w / 2, y, w, h, lin(x - w / 2, 0, x + w / 2, 0, [[0, 'rgba(40,90,80,.7)'], [.5, 'rgba(90,150,130,.55)'], [1, 'rgba(30,70,60,.75)']]));
  const s = Math.sin(G.time * .6 + x) * 3;
  g.globalAlpha = .55; ell(x, y + h * .32 + s, 6, 7.5, '#1c2a26'); rect(x - 5, y + h * .32 + 6 + s, 10, h * .28, '#1c2a26'); g.globalAlpha = 1;
  for (let i = 0; i < 3; i++) { const by = y + h - ((G.time * 30 + i * 40 + x) % h); ell(x - 15 + i * 14, by, 1.6, 1.6, 'rgba(200,240,220,.5)'); }
  rect(x - w / 2 + 6, y, 4, h, 'rgba(255,255,255,.18)');
}
function doorFrame(x, h = 112, w = 58) {
  rect(x - 7, -h - 8, w + 14, 8, '#262e32'); rect(x - 7, -h, 7, h, '#2c3438'); rect(x + w, -h, 7, h, '#2c3438');
  rect(x, -h, w, h, '#0b0e10'); rect(x + 4, -h + 4, w - 8, h * .42, '#11171a'); rect(x + 8, -h + 8, w - 16, h * .25, 'rgba(90,120,125,.18)');
  rect(x + w - 10, -h * .48, 6, 2, '#5a6466'); rect(x, -3, w, 3, '#05080a');
  rect(x + w / 2 - 14, -h - 26, 28, 10, '#1d4a2c'); g.fillStyle = '#7ee09a'; g.font = 'bold 6px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('EXIT', x + w / 2, -h - 21);
}
function sign(x, y, w, h, text, c = '#c9d0cc') { rect(x, y, w, h, '#1a2023'); g.fillStyle = c; g.font = `bold ${h * .55}px Arial`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, x + w / 2, y + h / 2 + 1); }
function shelfUnit(x, w = 70, h = 110) {
  rect(x, -h, 3, h, '#3a4446'); rect(x + w - 3, -h, 3, h, '#3a4446');
  for (let i = 0; i < 4; i++) { const y = -h + 4 + i * (h - 8) / 3; rect(x, y, w, 3, '#47524f');
    if (i < 3) for (let k = 0; k < 4; k++) { const bw = 10 + hash(x + i * 7 + k) * 8, bh = 8 + hash(x * 3 + i + k) * 14; if (hash(x + k * 5 + i) > .3) rect(x + 5 + k * 16, y + (h - 8) / 3 - bh, bw, bh, ['#5a5440', '#3e4a4e', '#6a5a3c', '#4a3f30'][(i + k) % 4]); } }
}
const DECOR = {
  labWindows(d) { for (let x = d.x; x < d.x + d.w - 30; x += 150) { rect(x, -210, 120, 120, '#1c262b'); rect(x + 4, -206, 112, 112, lin(0, -206, 0, -94, [[0, '#3c4e54'], [1, '#222e33']])); line(x + 60, -206, x + 60, -94, '#1c262b', 3); rect(x - 2, -92, 124, 4, '#2c363a'); } },
  bench(d) { labTable(d.x, d.w); if (d.monitor) monitor(d.monitor, -52); if (d.w > 120) glassware(d.x + d.w * .42, -52); },
  dish(d) {
    ell(d.x, -53, 17, 3.4, 'rgba(190,210,205,.75)'); ell(d.x, -54.2, 15, 2.6, '#4b2c32'); ell(d.x, -55, 13.5, 1.8, 'rgba(160,90,90,.25)');
    ell(d.x - 4, -55, 6, 1, 'rgba(255,255,255,.35)');
    glassware(d.x + 26, -52); rect(d.x - 44, -60, 9, 8, '#56646a'); rect(d.x - 43, -61, 7, 1.4, '#7a8a8e');
  },
  hood(d) {   // fume hood on a base cabinet
    rect(d.x, -47, 82, 47, '#2b3538'); rect(d.x + 4, -43, 35, 39, '#323e42'); rect(d.x + 43, -43, 35, 39, '#323e42');
    rect(d.x - 2, -52, 86, 5, '#7f8c8c');
    rect(d.x, -128, 82, 76, '#36444a'); rect(d.x + 6, -120, 70, 44, 'rgba(110,150,150,.32)'); line(d.x + 6, -97, d.x + 76, -97, 'rgba(200,230,230,.25)', 1);
    rect(d.x, -136, 82, 8, '#2a3438'); pipeV(d.x + 41, WORLD.ceiling, -136, 7, '#3a464a'); glassware(d.x + 24, -52);
  },
  tank(d) { const h = Math.min(d.h, 130); tank(d.x, -24 - h, h, Math.min(d.w || 50, 50)); },
  door(d) { doorFrame(d.x, 112); },
  sign(d) { const w = Math.max(80, d.text.length * 11 + 14); sign(d.x, d.y || -330, w, 22, d.text, d.c); },
  obsWindows(d) { for (let x = d.x; x < d.x + d.w - 40; x += 210) { rect(x, -180, 170, 100, '#1b2428'); rect(x + 5, -175, 160, 90, 'rgba(70,95,100,.35)'); line(x + 85, -175, x + 85, -85, '#1b2428', 3); rect(x - 3, -82, 176, 4, '#2c363a'); } },
  lockers(d) { for (let i = 0; i < (d.n || 4); i++) { const x = d.x + i * 24; rect(x, -94, 22, 94, '#3d4a4c'); rect(x, -94, 22, 2, '#56625f'); for (let k = 0; k < 4; k++) rect(x + 5, -86 + k * 3, 12, 1.2, '#1c2426'); rect(x + 16, -52, 2, 9, '#8a9494'); line(x + 22, -94, x + 22, 0, '#1c2426', 1.5); } },
  bucket(d) { rect(d.x, -17, 18, 17, '#4b5a5c'); rect(d.x - 1, -18, 20, 2, '#5d6c6e'); line(d.x + 9, -17, d.x + 20, -78, '#5d5040', 2); },
  notice(d) { rect(d.x, -118, 40, 50, '#c8c0a8'); for (let i = 0; i < 5; i++) rect(d.x + 4, -111 + i * 8, 26 + hash(i + d.x) * 8, 1.6, '#6b665a'); rect(d.x + 17, -121, 6, 4, '#a03030'); },
  stairs(d) {   // a steel stair up to the hopper
    for (let i = 0; i < 26; i++) rect(d.x + i * 4.6, -i * 9.4 - 9.4, 12, 3, '#4b5558');
    line(d.x, -60, d.x + 120, -304, '#3a4446', 2.5); line(d.x + 8, -12, d.x + 128, -256, '#2e383a', 3);
    for (let i = 0; i < 6; i++) line(d.x + i * 22, -60 - i * 45, d.x + i * 22 + 8, -12 - i * 45, '#3a4446', 1.5);
  },
  belt(d) { rect(d.x, -40, d.w, 40, '#3c4648'); for (let i = 0; i < d.w / 24 - 0.5; i++) ell(d.x + 10 + i * 24, -20, 9, 9, '#1f2627'); rect(d.x + 60, -60, 30, 20, '#6a5a3c'); rect(d.x + 130, -56, 24, 16, '#6a5a3c'); },
  racks(d) { for (let x = d.x; x < d.x + d.w - 60; x += 110) shelfUnit(x, 74, 112); },
  inflow() {}, ladder() {},
  furnaces(d) {
    for (let x = d.x; x < d.x + d.w - 60; x += 190) {
      rect(x, -270, 120, 220, '#2a2522'); rect(x + 10, -250, 100, 160, '#120c0a');
      const glow = .35 + noise1(G.time * 3 + x) * .4; rect(x + 14, -240, 92, 6, `rgba(255,120,40,${glow})`); rect(x + 14, -110, 92, 14, `rgba(255,140,50,${glow * .8})`);
      for (let i = 0; i < 5; i++) rect(x + 14 + i * 20, -234, 4, 120, '#1c1512');
      rect(x - 6, -50, 132, 50, '#1f1a17'); rect(x - 6, -50, 132, 3, '#3a2f28');
    }
  },
  panels(d) { for (let x = d.x; x < d.x + d.w - 20; x += 110) { rect(x + 2, -400, 106, 398, '#5a6264'); rect(x + 2, -66, 106, 14, '#7a2a2a'); line(x + 2, -400, x + 2, 0, '#4b5354', 2); for (let y = -380; y < -80; y += 60) rect(x + 8, y, 94, 1.5, '#4b5354'); } },
  booth(d) { rect(d.x, -122, 46, 122, '#3d4647'); rect(d.x + 5, -110, 36, 36, 'rgba(120,170,170,.3)'); rect(d.x - 2, -126, 50, 5, '#2b3334'); rect(d.x - 4, -60, 54, 4, '#5a6264'); },
  crates(d) { for (let i = 0; i < (d.n || 3); i++) { const x = d.x + i * 46, h = 36 + hash(d.x + i) * 30; rect(x, -h, 42, h, '#4a3f30'); line(x, -h, x + 42, 0, '#2c251c', 2); line(x + 42, -h, x, 0, '#2c251c', 2); rect(x, -h, 42, 3, '#5c5040'); } },
  cages(d) { for (let x = d.x; x < d.x + d.w; x += 70) for (let r = 0; r < 2; r++) { const y = -56 - r * 56; rect(x, y, 62, 50, 'rgba(10,12,14,.5)'); for (let i = 0; i <= 6; i++) line(x + i * 10.3, y, x + i * 10.3, y + 50, '#59625f', 1.2); rect(x, y - 2, 62, 4, '#3a4244'); if (hash(x + r) > .55) ell(x + 20 + hash(x * r) * 20, y + 44, 6, 3.5, '#2a2420'); } },
  freezer(d) { for (let x = d.x; x < d.x + d.w - 70; x += 96) { rect(x, -116, 84, 116, '#9aa8b4'); rect(x + 4, -112, 76, 108, '#c8d6e0'); rect(x + 68, -70, 4, 22, '#5a6670'); rect(x + 4, -24, 76, 4, '#8a98a4'); rect(x + 30, -104, 24, 8, '#2a5a8a'); } for (let i = 0; i < 30; i++) ell(d.x + hash(i) * d.w, -380 + hash(i * 5) * 40, 5, 2, 'rgba(230,240,255,.4)'); },
  pods(d) { for (let x = d.x; x < d.x + d.w; x += 120) { ell(x + 50, -150, 38, 58, 'rgba(70,120,70,.45)'); ell(x + 50, -150, 33, 53, 'rgba(120,180,110,.25)'); rect(x + 14, -92, 72, 92, '#2a3a2c'); rect(x + 10, -96, 80, 6, '#3a4c3c'); rect(x + 42, -226, 16, 26, '#2a3a2c'); g.globalAlpha = .5; ell(x + 50, -152 + Math.sin(G.time + x) * 3, 9, 13, '#18241a'); rect(x + 44, -142 + Math.sin(G.time + x) * 3, 12, 30, '#18241a'); g.globalAlpha = 1; } },
  servers(d) { for (let x = d.x; x < d.x + d.w; x += 50) { rect(x, -104, 44, 104, '#1c2226'); rect(x, -104, 44, 3, '#2c3438'); for (let y = -98; y < -8; y += 9) { rect(x + 4, y, 36, 6.5, '#262e33'); ell(x + 35, y + 3, 1.2, 1.2, hash(x + y + Math.floor(G.time * 4)) > .5 ? '#5fe08a' : '#2a4a32'); } } },
  pipes(d) { for (let i = 0; i < 4; i++) pipeH(d.x, d.x + d.w, -300 + i * 34, 9 - i, ['#3e4a4e', '#4a3e34', '#34403a', '#44484c'][i]); for (let x = d.x + 40; x < d.x + d.w; x += 220) { pipeV(x, -300, 0, 10, '#3a4448'); g.save(); g.translate(x, -62); g.rotate(.3); rect(-10, -2.5, 20, 5, '#8a3a2c'); g.restore(); } },
  mural(d) { rect(d.x, -320, d.w, 200, '#20282c'); g.fillStyle = '#3c4a50'; g.font = 'bold 54px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(d.text || 'SAFETY FIRST', d.x + d.w / 2, -220); },
  hazard(d) { stripes(d.x, -12, d.w, 12, '#8a7230', '#15181a'); },
  exterior(d, l, r) {
    const a = Math.max(d.x + 10, l), b = Math.min(r, d.x + d.w);
    for (let x = Math.floor(a / 26) * 26; x < b; x += 26) { line(x, -170, x + 26, -10, '#151b22', 1); line(x + 26, -170, x, -10, '#151b22', 1); }
    for (let x = Math.floor(a / 260) * 260; x < b; x += 260) rect(x, -190, 6, 190, '#11161c');
    line(a, -170, b, -170, '#11161c', 3);
    rect(d.x + 294, -340, 8, 340, '#141a20'); rect(d.x + 270, -346, 40, 8, '#141a20');
    rect(d.x, -440, 14, 440, '#0b0f12');
    for (let x = d.x + 150; x < d.x + d.w; x += 180) ell(x + hash(x) * 80, 6, 40 + hash(x * 3) * 40, 3, 'rgba(160,170,190,.15)');
  }
};

// ---------- machines ----------
function lamp(x, y, on, r = 5) { ell(x, y, r, r, on ? '#5fae7e' : '#b23c34'); }
function drawGrinder(gr) {
  const x = gr.x, run = gr.run > 0;
  rect(x - 90, -250, 190, 250, lin(x - 90, 0, x + 100, 0, [[0, '#2a3134'], [.4, '#56605f'], [1, '#202628']]));
  poly([[x - 70, -250], [x + 80, -250], [x + 55, -175], [x - 45, -175]], '#14191b');
  stripes(x - 90, -265, 190, 15);
  for (let i = 0; i < 2; i++) { g.save(); g.translate(x - 20 + i * 44, -150); g.rotate((run ? 14 : 2) * G.time * (i ? -1 : 1)); for (let k = 0; k < 10; k++) { g.rotate(Math.PI / 5); rect(-3, 14, 6, 10, '#2c3233'); } ell(0, 0, 16, 16, '#3b4445'); ell(0, 0, 6, 6, '#141819'); g.restore(); }
  rect(x - 60, -128, 130, 20, '#0d1112'); rect(x + 100, -40, 30, 40, '#30383a');
  pipeV(x, -420, -265, 18, '#3e4a4e');
  ell(x + 82, -232, 6, 6, run ? '#ff5a3c' : '#7a2c22');
  poly([[x + 100, -160], [x + 135, -150], [x + 135, -140], [x + 100, -140]], '#2b3133');
}
function drawBarrier(b) {
  if (b.kind === 'wall') return drawWall(b);
  if (b.kind === 'glass' && b.broken) {
    rect(b.x - 10, -b.h - 330, 20, 30, '#1a2023'); rect(b.x - 9, -8, 18, 8, '#2a3236');
    for (let i = 0; i < 5; i++) { const y = -8 - hash(i + b.x) * 26; poly([[b.x - 6, -8], [b.x - 6 + hash(i * 3) * 12, y], [b.x + 6, -8]], 'rgba(170,205,210,.3)'); }
    return;
  }
  if (b.kind === 'glass') {
    const py = -b.h - b.open * 300;
    if (b.cracks && b.open < .5) { g.save(); g.strokeStyle = 'rgba(225,240,245,.55)'; g.lineWidth = 1; g.beginPath(); const cy = py + b.h * .55; for (let i = 0; i < Math.min(14, b.cracks * 3); i++) { const a = hash(i * 7 + b.x) * 6.28, r = 8 + hash(i * 13) * b.h * .4; g.moveTo(b.x, cy); g.lineTo(b.x + Math.cos(a) * 6, cy + Math.sin(a) * r); } g.stroke(); g.restore(); }
    rect(b.x - 10, -b.h - 330, 20, 30, '#1a2023');
    rect(b.x - 6, py, 12, b.h, 'rgba(150,190,195,.22)'); line(b.x - 6, py, b.x - 6, py + b.h, 'rgba(200,230,235,.35)', 1.5); rect(b.x - 9, py + b.h - 8, 18, 8, '#2a3236');
  } else if (b.kind === 'heavy') {
    const bottom = -b.open * b.h;
    rect(b.x - 40, -b.h - 40, 80, 40, '#262c2e'); rect(b.x - 42, -b.h, 12, b.h, '#30383a'); rect(b.x + 30, -b.h, 12, b.h, '#30383a');
    g.save(); g.beginPath(); g.rect(b.x - 30, -b.h, 60, b.h); g.clip();
    rect(b.x - 30, bottom - b.h, 60, b.h, lin(b.x - 30, 0, b.x + 30, 0, [[0, '#3a4244'], [.5, '#5b6466'], [1, '#30383a']]));
    stripes(b.x - 30, bottom - 22, 60, 22); for (let y = bottom - b.h; y < bottom - 22; y += 40) rect(b.x - 30, y, 60, 3, '#1f2526');
    g.restore();
    if (b.need) { g.fillStyle = '#d8c070'; g.font = 'bold 16px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('×' + b.need, b.x, -b.h - 20); }
  } else {
    const mag = b.kind === 'magdoor';
    rect(b.x - 24, -b.h - 30, 48, 30, '#262e31'); rect(b.x - 26, -b.h, 8, b.h, '#2b3336'); rect(b.x + 18, -b.h, 8, b.h, '#2b3336');
    const bottom = -b.open * b.h;
    g.save(); g.beginPath(); g.rect(b.x - 18, -b.h, 36, b.h); g.clip();
    for (let y = bottom - b.h; y < bottom; y += 18) { rect(b.x - 18, y, 36, 16, mag ? '#5a5f6e' : '#4b5659'); rect(b.x - 18, y + 14, 36, 2, '#1b2123'); }
    stripes(b.x - 18, bottom - 14, 36, 14, mag ? '#3f6aa0' : '#8a7230');
    g.restore();
    lamp(b.x, -b.h - 15, b.open > .7 && !(b.lockT > 0));
    if (b.lockT > 0) ell(b.x, -b.h - 15, 9, 9, `rgba(255,40,30,${(Math.sin(G.time * 14) + 1) * .3})`);
  }
}
function targetX(id) { const o = [...LV.barriers, ...LV.fans, ...LV.magnets, ...LV.sprayers].find(q => q.id === id); return o ? o.x : null; }
function drawButton(b) { pipeV(b.x, -260, -72, 3, '#2a3236'); rect(b.x - 10, -72, 20, 30, '#2c3437'); rect(b.x - 10, -72, 20, 2, '#46524f'); lamp(b.x, -57, barrier(b.barrier).locked, 5); }
function drawPlate(p) {
  const on = p.on || false;
  if (p.y) { g.save(); g.translate(0, p.y); drawPlate(Object.assign({}, p, { y: 0, on })); g.restore(); return; }
  rect(p.x - 36, -4, 72, 6, '#3a4446'); rect(p.x - 30, -6, 60, 3, on ? '#5fae7e' : '#8c3a32');
  const tx = targetX(p.target); if (tx != null) { line(p.x + 36 * sgn(tx - p.x), -2, tx - 30 * sgn(tx - p.x), -2, '#1c2224', 3); line(tx - 30 * sgn(tx - p.x), -2, tx - 30 * sgn(tx - p.x), -200, '#1c2224', 3); }
}
function drawValve(v) {
  const P = LV.pools[v.pool];
  pipeV(v.x, -420, -58, 7, '#3a4a4c'); pipeH(Math.min(v.x, P.x0 + 30), Math.max(v.x, P.x0 + 30), -40, 7, '#3a4a4c'); pipeV(P.x0 + 30, -40, 0, 7, '#3a4a4c');
  g.save(); g.translate(v.x, -58); g.rotate(P.water * .08); g.strokeStyle = '#8a3a2c'; g.lineWidth = 3; g.beginPath(); g.arc(0, 0, 11, 0, Math.PI * 2); g.stroke(); for (let i = 0; i < 3; i++) { g.rotate(Math.PI / 3); line(-11, 0, 11, 0, '#8a3a2c', 2); } ell(0, 0, 3, 3, '#5a2a20'); g.restore();
}
function drawVent(v) {
  const warm = ventActive(v, G.mtime) ? 1 : ventWarning(v, G.mtime) ? .6 : .15;
  rect(v.x - 34, -6, 68, 8, '#191312'); for (let i = 0; i < 6; i++) rect(v.x - 30 + i * 11, -5, 5, 5, `rgba(255,${110 + warm * 60 | 0},40,${warm})`);
  pipeV(v.x, -420, -330, 10, '#3a2f2a'); rect(v.x - 22, -330, 44, 18, '#2a201c');
}
function liftOpen(e) { return e.t ? clamp((e.t - 1.6) * 1.2, 0, 1) * (e.t > 6 ? clamp(1 - (e.t - 6), 0, 1) : 1) : 0; }
function drawElevator(e) {
  const open = liftOpen(e), x = e.x;
  rect(x - 42, -128, 84, 128, '#2d3536'); rect(x - 36, -120, 72, 120, open > 0 ? '#c9d2cf' : '#3b4546');
  rect(x - 36, -120, 36 * (1 - open), 120, '#59625f'); rect(x + 36 * open, -120, 36 * (1 - open), 120, '#59625f');
  line(x, -120, x, 0, 'rgba(0,0,0,' + (1 - open) * .5 + ')', 1); rect(x - 20, -146, 40, 12, '#1a2023'); ell(x, -140, 4, 3, e.t && !e.done ? '#ffb24a' : '#5a4a2a'); rect(x + 46, -66, 8, 14, '#2c3437'); ell(x + 50, -60, 2, 2, '#c8a060');
}
function drawPost(p) { if (G.alarm) for (const dx of [-495, -155, 185]) { const x = p.x + dx, a = (Math.sin(G.time * 6 + x) + 1) / 2; ell(x, -410, 9, 6, `rgba(255,${40 + a * 40 | 0},30,${.4 + a * .6})`); } }
function drawFan(f) {
  const on = cycleOn(f, G.mtime), hx = f.dir > 0 ? f.x0 : f.x1;
  f.spin = (f.spin || 0) + (on ? 1 : .05) * 0.35;
  rect(hx - 30, -300, 60, 300, '#262e31'); rect(hx - 40 * f.dir - 10, -290, 20, 280, '#1c2224');
  g.save(); g.translate(hx, -150); g.scale(.32, 1);
  ell(0, 0, 130, 130, '#111618'); g.rotate(f.spin);
  for (let i = 0; i < 6; i++) { g.rotate(Math.PI / 3); ell(64, 0, 62, 18, '#4a5457'); }
  ell(0, 0, 22, 22, '#2c3437'); g.restore();
  for (let y = -270; y < -20; y += 26) line(hx - 6, y, hx + 6, y, '#0a0d0e', 3);
  lamp(hx, -316, !on, 6);
  stripes(Math.min(f.x0, f.x1), -6, Math.abs(f.x1 - f.x0), 6, '#4a5a70', '#15181a');
}
function drawMagnet(m) {
  const on = cycleOn(m, G.mtime);
  pipeV(m.x, WORLD.ceiling, m.y - 40, 8, '#3a4044');
  rect(m.x - 70, m.y - 40, 140, 40, '#30363a');
  for (let i = 0; i < 10; i++) rect(m.x - 64 + i * 13, m.y - 36, 10, 32, on ? '#c07a3a' : '#7a5232');
  rect(m.x - 76, m.y, 152, 10, '#5a6266'); rect(m.x - 76, m.y + 10, 152, 3, '#1c2022');
  lamp(m.x + 84, m.y - 20, !on, 5);
  if (m.period) { const ph = ((G.mtime + m.offset) % m.period + m.period) % m.period; rect(m.x - 60, m.y - 52, 120 * (on ? 1 - ph / m.on : (ph - m.on) / (m.period - m.on)), 4, on ? '#6aa0ff' : '#5a6266'); }
}
const TANK_RGB = t => TANK_FX[t.fx].color;
function drawTank(t) {
  const x = t.x, h = 210, y = -70 - h, w = 70, c = TANK_RGB(t);
  rect(x - w / 2 - 8, -70, w + 16, 70, '#2a3236'); rect(x - w / 2 - 8, y - 16, w + 16, 16, '#2a3236'); pipeV(x, WORLD.ceiling, y - 16, 7, '#343c40');
  if (!t.burst) {
    rect(x - w / 2, y, w, h, lin(x - w / 2, 0, x + w / 2, 0, [[0, rgb(c.map(v => v * .4), .8)], [.5, rgb(c, .55)], [1, rgb(c.map(v => v * .35), .85)]]));
    const lvl = t.leak ? clamp(1 - (t.crack || 0) * .12, .5, 1) : 1; rect(x - w / 2, y, w, h * (1 - lvl), 'rgba(10,14,16,.6)');
    if (t.fx === 'specimen') { g.globalAlpha = .75; const s = Math.sin(G.time * .5 + x) * 3; ell(x, y + 70 + s, 16, 19, '#2a1414'); rect(x - 15, y + 85 + s, 30, 80, '#2a1414'); ell(x - 18, y + 100 + s, 8, 30, '#2a1414', .3); ell(x + 18, y + 100 + s, 8, 30, '#2a1414', -.3); g.globalAlpha = 1; if (hash(Math.floor(G.time * 2) + x) > .93) { G.cam.shake = Math.max(G.cam.shake, .8); } }
    else for (let i = 0; i < 4; i++) { const by = y + h - ((G.time * 26 + i * 50 + x) % h); ell(x - 18 + i * 12, by, 2, 2, rgb(c.map(v => Math.min(255, v + 80)), .6)); }
    rect(x - w / 2 + 6, y, 4, h, 'rgba(255,255,255,.2)');
    // cracks
    g.strokeStyle = 'rgba(230,245,245,.75)'; g.lineWidth = 1.2;
    for (let k = 0; k < (t.crack || 0); k++) { const cx = x + (hash(k * 7 + x) - .5) * w * .7, cy = y + 60 + hash(k * 3 + x) * 120; g.beginPath(); g.moveTo(cx, cy); for (let s = 0; s < 4; s++) g.lineTo(cx + (hash(k + s * 9) - .5) * 40, cy + (hash(k * 2 + s * 5) - .5) * 40); g.stroke(); }
  } else {
    g.fillStyle = 'rgba(170,200,205,.45)';
    g.beginPath(); g.moveTo(x - w / 2, -70); for (let i = 0; i <= 8; i++) g.lineTo(x - w / 2 + i * w / 8, -70 - 14 - hash(i + x) * 40); g.lineTo(x + w / 2, -70); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(x - w / 2, y); for (let i = 0; i <= 8; i++) g.lineTo(x - w / 2 + i * w / 8, y + 10 + hash(i * 3 + x) * 30); g.lineTo(x + w / 2, y); g.closePath(); g.fill();
  }
  rect(x - 22, -54, 44, 14, '#161b1d'); g.fillStyle = rgb(c); g.font = 'bold 9px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(t.burst ? '—' : t.label || 'SAMPLE', x, -47);
}
function drawConveyor(c) {
  rect(c.x0, -14, c.x1 - c.x0, 14, '#2a3033'); rect(c.x0, -16, c.x1 - c.x0, 3, '#141819');
  const off = ((G.time * c.speed) % 30 + 30) % 30;
  g.save(); g.beginPath(); g.rect(c.x0, -16, c.x1 - c.x0, 16); g.clip();
  for (let x = c.x0 - 30 + off; x < c.x1 + 30; x += 30) { const d = sgn(c.speed); line(x, -12, x + 8 * d, -7, '#6a6a40', 2); line(x + 8 * d, -7, x, -2, '#6a6a40', 2); }
  g.restore();
  for (let x = c.x0 + 10; x < c.x1; x += 40) ell(x, -6, 4, 4, '#121618');
}
function drawPress(p) {
  const ph = p.ph || 0, down = ph < .3, k = down ? 1 : ph < .3 + .9 ? 1 - (ph - .3) / .9 : 0;
  const warn = ph > p.period - .6;
  let y = lerp(-290, -8, down ? 1 : k * k); if (p.jam) y = Math.min(-290 + 30, p.jam - 2);
  rect(p.x - 52, WORLD.ceiling, 104, 90, '#2a3033'); stripes(p.x - 52, WORLD.ceiling + 90, 104, 10);
  pipeV(p.x - 22, WORLD.ceiling + 100, y - 20, 9, '#5a6468'); pipeV(p.x + 22, WORLD.ceiling + 100, y - 20, 9, '#5a6468');
  rect(p.x - 46, y - 24, 92, 24, '#4a5457'); rect(p.x - 46, y - 4, 92, 4, '#1a1e20');
  rect(p.x - 46, -6, 92, 6, '#20262a');
  ell(p.x + 60, WORLD.ceiling + 40, 6, 6, warn ? (Math.sin(G.time * 30) > 0 ? '#ff4a30' : '#6a1a12') : '#5a2a22');
}
function drawPad(p) {
  const k = p.kick || 0, c = k > 0 ? 1 : .4 + Math.sin(G.time * 4 + p.x) * .2;
  rect(p.x - 30, -8, 60, 8, '#262c2e'); rect(p.x - 26, -10 - k * 30, 52, 5, '#6a7478');
  for (let i = 0; i < 3; i++) line(p.x - 18 + i * 18, -6, p.x - 18 + i * 18 + (k ? 0 : 4), -10 - k * 30, '#9aa2a4', 1.5);
  for (const d of p.oneWay ? [p.oneWay] : [-1, 1]) for (let i = 0; i < 3; i++) { const ax = p.x + (p.oneWay ? -12 : d * 6) + i * (p.oneWay ? 10 : 7) * d; line(ax, -2, ax + 5 * d, -5, `rgba(255,200,80,${c})`, 2); line(ax + 5 * d, -5, ax, -8, `rgba(255,200,80,${c})`, 2); }
}
function drawScale(s) {
  const sink = (s.sink || 0) * 10;
  rect(s.x - 56, -4 + sink * .3, 112, 8, '#3d4649'); rect(s.x - 50, -8 + sink, 100, 5, s.on ? '#5fae7e' : '#7a7448');
  pipeV(s.x + 88, -140, 0, 3, '#2a3236'); rect(s.x + 70, -140, 36, 36, '#1d2326'); ell(s.x + 88, -122, 14, 14, '#c8c8b8');
  const a = -Math.PI * .75 + clamp((s.weight || 0) / s.need, 0, 1.1) * Math.PI * 1.5; line(s.x + 88, -122, s.x + 88 + Math.cos(a) * 11, -122 + Math.sin(a) * 11, '#a02a20', 2);
  g.fillStyle = '#d8d0a0'; g.font = 'bold 10px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText((s.weight || 0) + '/' + s.need, s.x + 88, -95);
  const tx = targetX(s.target); if (tx != null) line(s.x + 88, -10, tx, -10, '#1c2224', 2);
}
function drawSprayer(s) {
  const on = cycleOn(s, G.mtime);
  rect(s.x - 16, -300, 32, 300, '#4a5458'); stripes(s.x - 16, -300, 32, 14, '#2f7a6a');
  for (let y = -270; y < -20; y += 50) { rect(s.x + s.dir * 12, y, s.dir * 14, 10, '#2a3033'); }
  lamp(s.x, -316, !on, 6);
  sign(s.x - 50, -360, 100, 20, 'DECON', '#9fe0d0');
}
function drawDrone(s) {
  const y = s.off > 0 ? -300 : -330 + Math.sin(G.time * 2 + s.offset) * 8, hot = s.cool > 0;
  ell(s.x, y, 26, 10, '#262c30'); rect(s.x - 34, y - 14, 68, 4, '#3a4246');
  for (const dx of [-30, 30]) ell(s.x + dx, y - 14, 18 + Math.sin(G.time * 60) * 4, 2, 'rgba(150,160,170,.5)');
  ell(s.x, y + 8, 6, 5, s.off > 0 ? '#3a3a36' : hot ? '#ff4030' : '#fff0c0');
}
// gear lying around: a glint from afar, a glow and a label as the hive gets close, an X badge when it can be taken
function pickupNear(p) { let d = 1e9; for (const h of controllable()) d = Math.min(d, Math.abs(h.x - p.x)); return d; }
function drawPickup(p) {
  if (p.taken) return;
  const d = pickupNear(p), near = clamp(1 - (d - 60) / 200, 0, 1), ready = d < 60, pulse = (Math.sin(G.time * 4 + p.x) + 1) / 2;
  const y = -24 + Math.sin(G.time * 3 + p.x) * 3, k = GEAR[p.gear];
  rect(p.x - 20, -7, 40, 7, '#262c2e'); rect(p.x - 20, -7, 40, 1.5, near > 0 ? `rgba(232,200,120,${.4 + near * .5})` : '#3a4446');
  if (near > 0) { g.fillStyle = rad(p.x, y, 46, [[0, `rgba(255,220,140,${.22 * near + .1 * pulse * near})`], [1, 'rgba(255,220,140,0)']]); g.fillRect(p.x - 46, y - 46, 92, 92); }
  g.save(); g.translate(p.x, y); if (near > 0) { g.shadowColor = `rgba(255,215,130,${.9 * near})`; g.shadowBlur = 10 + pulse * 6; } drawGearIcon(p.gear, 1.25); g.restore();
  if (near <= 0) { const t = (G.time * .6 + hash(p.x)) % 2.4; if (t < .35) { const a = Math.sin(t / .35 * Math.PI); line(p.x - 7 * a + 6, y - 6, p.x + 7 * a + 6, y - 6, `rgba(255,240,200,${a})`, 1.2); line(p.x + 6, y - 6 - 7 * a, p.x + 6, y - 6 + 7 * a, `rgba(255,240,200,${a})`, 1.2); } return; }
  g.globalAlpha = near;
  const by = -60 - pulse * 4; poly([[p.x - 5, by - 6], [p.x + 5, by - 6], [p.x, by]], '#e8c878');
  g.fillStyle = '#f0e2b0'; g.font = 'bold 9px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(k.name.toUpperCase(), p.x, -46);
  g.globalAlpha = 1;
}
function drawGearIcon(type, s = 1) {
  g.save(); g.scale(s, s);
  if (type === 'rifle') { rect(-14, -3, 26, 6, '#3a4246'); rect(8, -2, 10, 3, '#5a6266'); rect(-6, 2, 4, 7, '#2a3034'); ell(-2, -5, 5, 3, 'rgba(200,40,60,.9)'); }
  else if (type === 'grenade') { ell(0, 0, 6, 7, '#6a2a30'); rect(-2, -10, 4, 4, '#3a4246'); ell(0, 0, 3, 3, 'rgba(255,120,140,.7)'); }
  else if (type === 'prod') { rect(-14, -2, 24, 4, '#2a3034'); rect(10, -3, 6, 6, '#d8c050'); line(16, -3, 20, -6, '#9ad0ff', 1.3); line(16, 3, 20, 6, '#9ad0ff', 1.3); }
  else if (type === 'blower') { rect(-12, -6, 16, 12, '#c07a3a'); poly([[4, -4], [18, -8], [18, 8], [4, 4]], '#8a5a2a'); }
  else if (type === 'gasnade') { ell(0, 0, 6, 7, '#4a6a3a'); rect(-2, -10, 4, 4, '#3a4246'); ell(0, 0, 3, 3, 'rgba(180,230,120,.7)'); }
  else drawItemIcon(type);
  g.restore();
}
function drawDevicesBack(l, r) {
  const vis = (x, w = 200) => x + w > l && x - w < r;
  for (const gr of LV.grinders) if (vis(gr.x)) drawGrinder(gr);
  for (const e of LV.elevators) if (vis(e.x)) drawElevator(e);
  for (const t of LV.tanks) if (vis(t.x)) drawTank(t);
  for (const f of LV.fans) if (f.x1 > l - 100 && f.x0 < r + 100) drawFan(f);
  for (const s of LV.sprayers) if (vis(s.x)) drawSprayer(s);
  for (const v of LV.valves) drawValve(v);
  for (const b of LV.buttons) if (vis(b.x)) drawButton(b);
  for (const b of LV.barriers) if (vis(b.x)) drawBarrier(b);
  for (const p of LV.presses) if (vis(p.x)) drawPress(p);
  for (const m of LV.magnets) if (vis(m.x)) drawMagnet(m);
  for (const p of LV.posts) drawPost(p);
  drawAnnexes(l, r); drawDevices(l, r);
}
function drawDevicesFloor(l, r) {
  const vis = (x, w = 200) => x + w > l && x - w < r;
  for (const v of LV.vents) if (vis(v.x)) drawVent(v);
  for (const p of LV.plates) if (vis(p.x, 800)) drawPlate(p);
  for (const c of LV.conveyors) if (c.x1 > l && c.x0 < r) drawConveyor(c);
  for (const p of LV.pads) if (vis(p.x)) drawPad(p);
  for (const s of LV.scales) if (vis(s.x, 800)) drawScale(s);
  for (const p of LV.pickups || []) if (vis(p.x)) drawPickup(p);
  drawProps(l, r);
}
// ---------- characters ----------
const parC = (a, l = 30) => `hsla(${TUNE.hue},72%,${l}%,${a})`;   // the parasite's colour, chosen in the creator
const charr = (c, k) => k > 0 ? rgb(mix(hex(c), [22, 16, 14], k)) : c;
const OUTLINE = 'rgba(5,7,9,.82)';
// a tapered limb segment with rounded ends; drawn twice (outline, then fill) by the callers
function seg(a, b, w1, w2, col) {
  const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, px = -dy / l, py = dx / l;
  g.fillStyle = col; g.beginPath();
  g.moveTo(a[0] + px * w1, a[1] + py * w1); g.lineTo(b[0] + px * w2, b[1] + py * w2); g.lineTo(b[0] - px * w2, b[1] - py * w2); g.lineTo(a[0] - px * w1, a[1] - py * w1); g.closePath(); g.fill();
  g.beginPath(); g.arc(a[0], a[1], w1, 0, Math.PI * 2); g.arc(b[0], b[1], w2, 0, Math.PI * 2); g.fill();
}
function limb(a, b, c, w, col, w2) {   // shoulder/hip -> elbow/knee -> hand/foot, tapering
  const u = w / 2, m = (w2 || w * .86) / 2, e = m * .78;
  seg(a, b, u + .9, m + .9, OUTLINE); seg(b, c, m + .9, e + .9, OUTLINE);
  seg(a, b, u, m, col); seg(b, c, m, e, col);
}
function shoeAt(f, d, ang, col, W) {
  g.save(); g.translate(f[0], f[1]); g.scale(d, 1); g.rotate(ang || 0);
  g.fillStyle = OUTLINE; g.beginPath(); g.moveTo(-4.2 * W, 1); g.lineTo(-4.2 * W, -4.6); g.quadraticCurveTo(2 * W, -6.4, 6 * W, -3.4); g.quadraticCurveTo(10.6 * W, -2.4, 10.4 * W, 1); g.closePath(); g.fill();
  g.fillStyle = col; g.beginPath(); g.moveTo(-3.4 * W, .2); g.lineTo(-3.4 * W, -3.8); g.quadraticCurveTo(2 * W, -5.4, 6 * W, -2.6); g.quadraticCurveTo(9.6 * W, -1.8, 9.5 * W, .2); g.closePath(); g.fill();
  rect(-3.4 * W, -.6, 12.9 * W, 1.1, 'rgba(0,0,0,.45)');
  g.restore();
}
function hand(p, W, col) { ell(p[0], p[1], 2.9 * W + .8, 3.3 * W + .8, OUTLINE); ell(p[0], p[1], 2.9 * W, 3.3 * W, col); }
function drawBody(J, h, o = {}) {
  if (CRITTERS[h.type]) return drawCritter(J, h, o);
  const lk = LOOKS[h.look] || LOOKS[h.type] || LOOKS.worker, W = h.W, H = h.H, burnt = o.burnt || 0, d = J.dir || 1, sq = J.squash || 1;
  const pale = h.infected ? TUNE.pallor : 0, dis = h.disc > 0 ? clamp(h.disc / 5, 0, .5) : 0;
  const C = c => c ? charr(c, burnt) : c, shade = (c, k) => rgb(mix(hex(c.startsWith('#') ? c : '#333333'), [8, 10, 12], k));
  const skin = C(rgb(mix(hex(lk.skin), [190, 196, 192], dis * .6 - pale * .4)));
  const pants = C(lk.pants), shirt = C(lk.shirt), shoe = C(lk.shoe);
  const sleeve = lk.coat ? C(lk.coat) : lk.armor ? C(lk.armor) : shirt;
  // back arm, back leg (in shadow)
  limb(J.neck, J.elbowB, J.handB, 6 * W, shade(sleeve, .38), 5 * W); hand(J.handB, W, shade(skin.startsWith('#') ? skin : '#8a908a', .35));
  limb(J.hip, J.kneeB, J.footB, 9.6 * W, shade(pants, .32), 7 * W); shoeAt(J.footB, d, J.toeB, shade(shoe, .2), W);
  // torso: shoulders, waist, hips
  const nx = J.neck[0], ny = J.neck[1], hx = J.hip[0], hy = J.hip[1], tx = hx - nx, ty = hy - ny, tl = Math.hypot(tx, ty) || 1, ux = tx / tl, uy = ty / tl, px = -uy, py = ux;
  const arm = lk.armor ? 1.25 : 1, sw = 9.6 * W * sq * arm, ww = 7.2 * W * sq * arm, hw = 8 * W * sq * (lk.armor ? 1.1 : 1);
  const P = (t, s) => [nx + tx * t + px * s, ny + ty * t + py * s];
  const torso = (grow) => {
    const s1 = P(.12, sw + grow), s2 = P(.12, -sw - grow), w1 = P(.66, ww + grow), w2 = P(.66, -ww - grow), h1 = P(1.04, hw + grow), h2 = P(1.04, -hw - grow), n1 = P(-.04, sw * .5 + grow), n2 = P(-.04, -sw * .5 - grow);
    g.beginPath(); g.moveTo(n1[0], n1[1]); g.quadraticCurveTo(P(-.02, sw + grow)[0], P(-.02, sw + grow)[1], s1[0], s1[1]);
    g.quadraticCurveTo(P(.4, sw * .98 + grow)[0], P(.4, sw * .98 + grow)[1], w1[0], w1[1]); g.lineTo(h1[0], h1[1]);
    g.quadraticCurveTo(P(1.12, 0)[0], P(1.12, 0)[1], h2[0], h2[1]); g.lineTo(w2[0], w2[1]);
    g.quadraticCurveTo(P(.4, -sw * .98 - grow)[0], P(.4, -sw * .98 - grow)[1], s2[0], s2[1]); g.quadraticCurveTo(P(-.02, -sw - grow)[0], P(-.02, -sw - grow)[1], n2[0], n2[1]); g.closePath();
  };
  torso(1.1); g.fillStyle = OUTLINE; g.fill();
  torso(0); g.fillStyle = lin(P(.5, sw)[0], P(.5, sw)[1], P(.5, -sw)[0], P(.5, -sw)[1], [[0, shirt], [1, shade(shirt, .35)]]); g.fill();
  g.save(); torso(0); g.clip();
  if (lk.overall) { const ov = C(lk.overall); poly([P(.3, sw * .8), P(1.1, hw * 1.2), P(1.1, -hw * 1.2), P(.3, -sw * .8)], ov); line(...P(0, sw * .45), ...P(.32, sw * .55), ov, 2.2); rect(...P(.5, -2), 3, 3, '#8a8a70'); }
  if (lk.vest) { poly([P(0, sw * 1.2), P(1, hw * 1.2), P(1, -hw * 1.2), P(0, -sw * 1.2)], C(lk.vest)); line(...P(.45, sw * 1.2), ...P(.45, -sw * 1.2), 'rgba(220,210,120,.55)', 1.6); }
  if (lk.armor) { const ar = C(lk.armor); poly([P(.05, sw * 1.2), P(.92, hw * 1.2), P(.92, -hw * 1.2), P(.05, -sw * 1.2)], ar); for (let k = .3; k < .9; k += .2) line(...P(k, sw), ...P(k, -sw), '#0c0f0d', 1.2); }
  line(...P(1, hw * 1.3), ...P(1, -hw * 1.3), 'rgba(0,0,0,.35)', 2);   // belt line
  g.restore();
  if (lk.coat) {   // lab coat: opens over the legs and trails with movement
    const spd = o.dead ? 0 : (h.an ? h.an.spd : 0), sway = clamp(-spd * .045, -8, 8), flap = o.dead ? 0 : Math.sin(G.time * 9 + h.id) * clamp(Math.abs(spd) / 200, 0, 1) * 2;
    const len = 30 * H, coat = C(lk.coat), bot = [hx + ux * len, hy + uy * len];
    const pts = [P(.02, sw * 1.06), [hx + px * hw * 1.45 + ux * len + sway + flap, hy + py * hw * 1.45 + uy * len], [bot[0] + sway * .8, bot[1] + 2], [hx - px * hw * 1.45 + ux * len + sway * .55 - flap, hy - py * hw * 1.45 + uy * len], P(.02, -sw * 1.06)];
    g.beginPath(); pts.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.closePath(); g.lineWidth = 2; g.strokeStyle = OUTLINE; g.lineJoin = 'round'; g.stroke();
    g.fillStyle = lin(P(.5, sw)[0], P(.5, sw)[1], P(.5, -sw)[0], P(.5, -sw)[1], [[0, coat], [.7, shade(coat, .18)], [1, shade(coat, .4)]]); g.fill();
    line(...P(.08, sw * .15), bot[0] + sway * .7 + px * 2, bot[1] + py * 2, 'rgba(0,0,0,.22)', 1);   // the opening
    poly([P(-.02, -4 * W), P(.24, 0), P(-.02, 4 * W)], shade(lk.shirt, .2));   // collar
    rect(...P(.36, sw * .62), 4 * W, 1.4, 'rgba(0,0,0,.25)');   // pocket
  }
  // front leg
  limb(J.hip, J.kneeF, J.footF, 10 * W, pants, 7.4 * W); shoeAt(J.footF, d, J.toeF, shoe, W);
  // neck and head (faceless)
  const hx2 = J.head[0], hy2 = J.head[1], ang = Math.atan2(hx2 - nx, ny - hy2);
  seg([nx, ny], [lerp(nx, hx2, .6), lerp(ny, hy2, .6)], 3 * W + .8, 2.6 * W + .8, OUTLINE); seg([nx, ny], [lerp(nx, hx2, .6), lerp(ny, hy2, .6)], 3 * W, 2.6 * W, shade(skin.startsWith('#') ? skin : '#8a908a', .15));
  if (h.infected && !burnt && TUNE.marks > 0) { g.strokeStyle = parC(.75, 26); g.lineWidth = .9; g.beginPath(); g.moveTo(nx - 2, ny); g.quadraticCurveTo(nx + 2, ny - 5, hx2 - 2, hy2 + 3); g.moveTo(nx + 1.5, ny); g.quadraticCurveTo(nx + 5, ny - 3, hx2 + 3, hy2 + 5); g.stroke(); }
  const hr = 7.4 * H;
  g.save(); g.translate(hx2, hy2); g.rotate(ang); g.scale(sq, 1);
  ell(0, 0, hr * .92 + 1, hr * 1.14 + 1, OUTLINE);
  ell(0, 0, hr * .92, hr * 1.14, skin);
  g.save(); g.beginPath(); g.ellipse(0, 0, hr * .92, hr * 1.14, 0, 0, Math.PI * 2); g.clip();
  ell(-hr * .35 * d, -hr * .4, hr * .5, hr * .7, 'rgba(255,255,255,.13)');   // top light
  ell(hr * .55 * d, hr * .45, hr * .55, hr * .7, 'rgba(0,0,0,.2)');          // jaw shadow
  ell(hr * .55 * d, hr * .05, hr * .35, hr * .5, 'rgba(0,0,0,.08)');         // the faceless front, barely there
  g.restore();
  ell(-hr * .15 * d, hr * .05, hr * .14, hr * .24, 'rgba(0,0,0,.18)');        // ear
  if (lk.helmet && !h.suitOff) { ell(0, -1.5, hr * 1.2, hr * 1.3, C(lk.helmet)); ell(-hr * .3 * d, -hr * .6, hr * .5, hr * .3, 'rgba(255,255,255,.1)'); rect(d > 0 ? 0 : -hr * 1.1, -hr * .4, hr * 1.1, hr * .5, burnt ? '#111' : 'rgba(120,190,190,.55)'); }
  else if (lk.hat && h.type === 'worker') { g.beginPath(); g.ellipse(0, -hr * .45, hr * 1.06, hr * .86, 0, Math.PI, 0); g.fillStyle = C(lk.hat); g.fill(); rect(-hr * 1.25, -hr * .5, hr * 2.5, 2, C(lk.hat)); rect(-hr * .2, -hr * 1.28, hr * .4, hr * .8, shade(lk.hat, .2)); }
  else if (h.type === 'tech') { g.beginPath(); g.ellipse(0, -hr * .5, hr * .98, hr * .76, 0, Math.PI, 0); g.fillStyle = C('#2c3236'); g.fill(); rect(0, -hr * .55, hr * 1.35 * d, 2, C('#2c3236')); }
  else if (h.hair) { const hc = C(['#2a2622', '#3a2e26', '#1c1c1c'][h.hair - 1] || '#2a2622'); g.beginPath(); g.ellipse(-.8 * d, -hr * .32, hr * .98, hr * .96, 0, Math.PI * .95, Math.PI * 2.05); g.fillStyle = hc; g.fill(); if (h.hair === 2) ell(-hr * .88 * d, -hr * .45, hr * .38, hr * .38, hc); if (h.hair === 3) rect(-hr * .98 * (d > 0 ? 1 : -.1), -hr * .3, hr * .45, hr * 1.25, hc); }
  if (h.glasses) { line(hr * .15 * d, -hr * .1, hr * .95 * d, -hr * .1, 'rgba(20,24,26,.9)', 1.2); ell(hr * .7 * d, -hr * .05, hr * .2, hr * .16, 'rgba(180,220,230,.25)'); }
  if (h.twitch > 0 && !o.dead) ell(0, 0, hr * 1.35, hr * 1.55, parC(.18, 40));
  if (h.infected && !burnt && TUNE.marks >= 2) { ell(-hr * .55 * d, -hr * .55, hr * .32, hr * .28, parC(.9, 30)); ell(-hr * .2 * d, -hr * .95, hr * .22, hr * .2, parC(.85, 36)); }
  g.restore();
  // front arm and hand
  limb(J.neck, J.elbowF, J.handF, 6.4 * W, sleeve, 5.2 * W);
  hand(J.handF, W, skin);
  // the parasite showing: growths on the back, tendrils that never stop moving
  if (h.infected && !burnt && TUNE.marks >= 2 && !o.dead) {
    const bx = lerp(nx, hx, .3) - d * 7 * W, by = lerp(ny, hy, .3);
    ell(bx, by, 4.5 * W, 5 * W, parC(.9, 28)); ell(bx + d * 2, by + 9, 3.4 * W, 3.6 * W, parC(.85, 34));
    if (TUNE.marks >= 3) for (let j = 0; j < 3; j++) {
      const t = G.time * (1.6 + j * .4) + h.id + j * 2, len = (22 + j * 7) * H;
      g.strokeStyle = parC(.8, 30 + j * 4); g.lineWidth = 2.2 - j * .5; g.beginPath(); g.moveTo(bx, by);
      g.bezierCurveTo(bx - d * len * .5, by - len * .3 + Math.sin(t) * 6, bx - d * len * .8 + Math.cos(t * 1.3) * 6, by - len * .9, bx - d * len * (.6 + Math.sin(t * .7) * .3), by - len * 1.2 + Math.cos(t) * 5); g.stroke();
    }
  }
  // the parasite showing through: worms leaving a drowning host
  if (h.infected && h.wet > settings.water / 3 && !o.dead) {
    const n = Math.floor(2 + h.wet / settings.water * 7);
    for (let j = 0; j < n; j++) {
      const base = j % 2 ? J.neck : [lerp(nx, hx, .5), lerp(ny, hy, .5)], k = (G.time * 3 + j * 1.7) % 1, len = 10 + (h.wet / settings.water) * 26;
      g.strokeStyle = parC(.85 - k * .3, 35); g.lineWidth = 1.3; g.beginPath(); g.moveTo(base[0], base[1]);
      g.bezierCurveTo(base[0] + Math.sin(G.time * 5 + j) * len * .5, base[1] - len * .3, base[0] + Math.cos(G.time * 4 + j) * len * .8, base[1] - len * .2 * k, base[0] + Math.sin(G.time * 7 + j * 3) * len, base[1] - len * .8 * (j % 3 ? 1 : -.4)); g.stroke();
    }
  }
  if (h.type === 'specimen') { const m = 'rgba(120,40,44,.9)'; ell(lerp(nx, hx, .3) - 6 * d, lerp(ny, hy, .3) - 4, 9 * W, 7 * W, m); ell(nx - 8 * d, ny - 2, 6 * W, 5 * W, m); ell(J.handF[0], J.handF[1], 6 * W, 6 * W, '#5a2a2a'); for (let j = 0; j < 3; j++) { g.strokeStyle = 'rgba(150,30,44,.8)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(nx, ny); g.quadraticCurveTo(nx - 14 * d + Math.sin(G.time * 4 + j) * 6, ny - 14, nx - 20 * d + Math.cos(G.time * 3 + j) * 8, ny - 4 + j * 6); g.stroke(); } }
  if (h.armor && h.type !== 'guard' && !o.dead) { g.save(); g.translate(hx2, hy2); g.rotate(ang); ell(0, -1, hr * 1.32, hr * 1.45, burnt ? '#3a3020' : 'rgba(210,190,70,.92)'); rect(d > 0 ? 0 : -hr * 1.15, -hr * .5, hr * 1.15, hr * .7, 'rgba(110,170,180,.7)'); g.restore(); }
  if (h.gear && !o.dead) { g.save(); g.translate(J.handF[0], J.handF[1]); g.scale(d, 1); drawGearIcon(h.gear.type, 1); g.restore(); }
  if (burnt > .2 && o.dead) for (let i = 0; i < 4; i++) { const p = [J.hip, J.neck, J.kneeF, J.elbowB][i]; if (noise1(G.time * 2 + i + h.id) > .55) ell(p[0] + 2, p[1], 1.4, 1.4, 'rgba(255,120,40,.8)'); }
}
function drawGrinderVictim(h) { // nothing special; the body is drawn normally until it is consumed
  drawBody(pose(h, G.time), h);
}

// ---------- water, fire, particles ----------
function drawWater(l, r) {
  for (const P of LV.pools) {
    if (r < P.x0 || l > P.x1) continue;
    const s = P.water; if (s >= P.depth - 2) continue;
    const xa = P.x0 + P.slope * s / P.depth, xb = P.x1 - P.slope * s / P.depth;
    g.fillStyle = lin(0, s, 0, P.depth, [[0, 'rgba(60,110,115,.52)'], [.4, 'rgba(26,70,78,.72)'], [1, 'rgba(10,34,40,.9)']]);
    g.beginPath(); g.moveTo(xa, s); for (let x = xa; x <= xb; x += 10) g.lineTo(x, s + Math.sin(x * .03 + G.time * 1.8) * 1.6); g.lineTo(P.x1 - P.slope, P.depth); g.lineTo(P.x0 + P.slope, P.depth); g.closePath(); g.fill();
    g.strokeStyle = 'rgba(190,225,225,.5)'; g.lineWidth = 1.6; g.beginPath(); for (let x = xa; x <= xb; x += 10) { const y = s + Math.sin(x * .03 + G.time * 1.8) * 1.6; x === xa ? g.moveTo(x, y) : g.lineTo(x, y); } g.stroke();
    for (let i = 0; i < 40; i++) { const x = xa + hash(i * 3.3) * (xb - xa), y = s + 8 + hash(i * 7.1) * (P.depth - s - 10); if (y < groundAt(x)) line(x, y, x + 14 + Math.sin(G.time + i) * 6, y + Math.sin(G.time * 1.3 + i) * 2, 'rgba(160,220,215,.08)', 2); }
  }
}
function drawFire() {
  for (const v of LV.vents) {
    if (Math.abs(v.x - G.cam.x) > 1400 || !ventActive(v, G.mtime)) continue;
    const ph = ventPhase(v, G.mtime), k = ph < .15 ? ph / .15 : ph > v.on - .2 ? clamp((v.on - ph) / .2, 0, 1) : 1;
    for (let i = 0; i < 7; i++) {
      const w = (30 - i * 3) * (.8 + noise1(G.time * 9 + i) * .4), hgt = (300 - i * 22) * k * (.85 + noise1(G.time * 7 + i * 3) * .3), sx = Math.sin(G.time * 11 + i) * 6;
      g.fillStyle = lin(0, 0, 0, -hgt, [[0, 'rgba(255,240,180,.55)'], [.3, 'rgba(255,150,50,.45)'], [.75, 'rgba(200,60,20,.25)'], [1, 'rgba(120,20,10,0)']]);
      g.beginPath(); g.moveTo(v.x - w + sx, 0); g.quadraticCurveTo(v.x - w * .6 + sx * 2, -hgt * .6, v.x + sx * 3, -hgt); g.quadraticCurveTo(v.x + w * .6 + sx * 2, -hgt * .6, v.x + w + sx, 0); g.fill();
    }
  }
}
function drawFields() { // additive: wind streaks, magnetic field, decon mist, searchlights, shots
  for (const f of LV.fans) if (cycleOn(f, G.mtime) && Math.abs((f.x0 + f.x1) / 2 - G.cam.x) < 1400) {
    for (let i = 0; i < 26; i++) { const span = f.x1 - f.x0, x = f.x0 + ((hash(i * 3.7) * span + G.time * f.dir * (420 + hash(i) * 300)) % span + span) % span, y = -20 - hash(i * 5.1) * 270; line(x, y, x - f.dir * 60, y + Math.sin(G.time * 3 + i) * 3, 'rgba(200,220,230,.13)', 1.4); }
  }
  for (const m of LV.magnets) if (cycleOn(m, G.mtime) && Math.abs(m.x - G.cam.x) < 1400) {
    g.strokeStyle = 'rgba(110,160,255,.22)'; g.lineWidth = 1.5;
    for (let i = 1; i <= 4; i++) { const k = (G.time * .8 + i / 4) % 1; g.beginPath(); g.ellipse(m.x, m.y + 10, m.range * k, 300 * k, 0, 0, Math.PI); g.stroke(); }
    if (Math.random() < .5) { const a = rand(-m.range, m.range); line(m.x + a * .3, m.y + 12, m.x + a * .3 + rand(-14, 14), m.y + 40, 'rgba(170,210,255,.7)', 1.2); }
  }
  for (const s of LV.drones) if (Math.abs(s.x - G.cam.x) < 1400 && !(s.off > 0)) {
    const y = -322 + Math.sin(G.time * 2 + s.offset) * 8, c = s.cool > 0 ? [255, 60, 40] : [255, 240, 190];
    g.fillStyle = lin(0, y, 0, 0, [[0, rgb(c, .25)], [1, rgb(c, .06)]]);
    g.beginPath(); g.moveTo(s.x - 5, y); g.lineTo(s.x + 5, y); g.lineTo(s.x + 34, 0); g.lineTo(s.x - 34, 0); g.closePath(); g.fill();
    ell(s.x, 0, 36, 5, rgb(c, .3));
  }
  for (const f of G.fx) {
    const a = 1 - f.t / (f.dur || .9);
    if (f.kind === 'beam') { line(f.x0, f.y0, f.x1, f.y1, `rgba(255,70,90,${a * .8})`, 5 * a); line(f.x0, f.y0, f.x1, f.y1, `rgba(255,220,220,${a})`, 1.5); }
    else if (f.kind === 'zap') { g.strokeStyle = `rgba(160,210,255,${a})`; g.lineWidth = 2; g.beginPath(); g.moveTo(f.x0, f.y0); for (let k = 1; k <= 6; k++) g.lineTo(lerp(f.x0, f.x1, k / 6) + (k < 6 ? rand(-10, 10) : 0), lerp(f.y0, f.y1, k / 6) + (k < 6 ? rand(-10, 10) : 0)); g.stroke(); }
    else if (f.kind === 'ring') { g.strokeStyle = rgb(f.c || [255, 80, 100], a * .7); g.lineWidth = 4 * a; g.beginPath(); g.ellipse(f.x, f.y, f.r * (1 - a * .7), f.r * .6 * (1 - a * .7), 0, 0, Math.PI * 2); g.stroke(); }
    else if (f.kind === 'gust') { for (let i = 0; i < 10; i++) { const y = f.y - 60 + i * 12, len = 200 * (1 - a) + 30; line(f.x, y, f.x + f.dir * len, y + rand(-6, 6), `rgba(220,230,240,${a * .35})`, 2); } }
  }
}
function drawParticles(additive) {
  for (const p of G.particles) {
    const a = clamp(p.life * 2, 0, 1);
    if (!additive) {
      if (p.kind === 'blood') ell(p.x, p.y, p.size, p.size * .75, p.transfer ? `rgba(175,24,38,${a})` : `rgba(110,14,22,${a})`);
      else if (p.kind === 'chunk') { g.save(); g.translate(p.x, p.y); g.rotate(p.rot); rect(-p.size, -p.size * .6, p.size * 2, p.size * 1.2, 'rgba(80,12,18,.95)'); g.restore(); }
      else if (p.kind === 'smoke') ell(p.x, p.y, p.size * (2 - p.life * .3), p.size * (2 - p.life * .3), `rgba(24,22,22,${a * .25})`);
      else if (p.kind === 'bubble') ell(p.x, p.y, p.size, p.size, `rgba(200,235,235,${a * .5})`);
      else if (p.kind === 'fluid') ell(p.x, p.y, p.size, p.size * .8, rgb(p.c, a * .85));
      else if (p.kind === 'shard') { g.save(); g.translate(p.x, p.y); g.rotate(p.rot); poly([[-4, -2], [5, 0], [-2, 3]], `rgba(200,225,230,${a * .8})`); g.restore(); }
      else if (p.kind === 'gas') ell(p.x, p.y, p.size, p.size * .7, `rgba(150,200,100,${a * .09})`);
      else if (p.kind === 'mistpuff') ell(p.x, p.y, p.size, p.size * .8, `rgba(190,240,235,${a * .14})`);
      else if (p.kind === 'acidsmoke') ell(p.x, p.y, p.size, p.size, `rgba(200,230,90,${a * .14})`);
      else if (p.kind === 'nade') { ell(p.x, p.y, 5, 6, p.c ? rgb(p.c) : '#6a2a30'); }
    } else {
      if (p.kind === 'flame') ell(p.x, p.y, p.size, p.size * 1.4, `rgba(255,${120 + p.life * 120 | 0},40,${a * .6})`);
      else if (p.kind === 'spark') line(p.x, p.y, p.x - p.vx * .02, p.y - p.vy * .02, `rgba(255,210,120,${a})`, 1.3);
      else if (p.kind === 'blood' && p.transfer) ell(p.x, p.y, p.size * 2.4, p.size * 2.4, `rgba(200,30,40,${a * .12})`);
      else if (p.kind === 'mote') ell(p.x, p.y, p.size, p.size, `rgba(180,200,255,${a * .5})`);
    }
  }
}
function drawTendrils() {
  for (const f of G.fx) {
    if (f.kind !== 'tendril' || !f.a || !f.b) continue;
    const A = pose(f.a, G.time).handF, B = pose(f.b, G.time).neck, a = 1 - f.t / .9;
    g.strokeStyle = `rgba(170,24,40,${a})`; g.lineWidth = 2;
    for (let k = 0; k < 3; k++) { g.beginPath(); g.moveTo(A[0], A[1]); g.bezierCurveTo(lerp(A[0], B[0], .3) + Math.sin(G.time * 20 + k) * 8, A[1] - 12 - k * 5, lerp(A[0], B[0], .7) + Math.cos(G.time * 17 + k) * 8, B[1] - 10, B[0], B[1]); g.stroke(); }
  }
}
function drawParasite() {
  const I = G.intro; if (!I || I.done) return;
  let x = I.px, y = (I.py != null ? I.py : -52) - 4.5, s = .7;
  if (I.hidden || I.dead || I.fly) return;
  if (I.leap) { const k = clamp(I.leap.t / .42, 0, 1), T = pose(I.leap.target, G.time).handF; x = lerp(I.leap.from[0], T[0], k); y = lerp(I.leap.from[1], T[1], k) - Math.sin(k * Math.PI) * 50; s = .9; }
  g.save(); g.translate(x, y); if (I.climb != null && !I.leap) g.rotate(-Math.PI / 2 * clamp(I.climb / .25, 0, 1) * (1 - clamp((I.climb - 1.05) / .25, 0, 1))); if (I.face < 0) g.scale(-1, 1); g.scale(s, s); g.lineCap = 'round';
  g.strokeStyle = '#2a0a10'; g.lineWidth = 4; g.beginPath(); for (let i = 0; i < 20; i++) { const px = -10 + i, py = Math.sin(i * .55 + G.time * 6) * 2.2; i ? g.lineTo(px, py) : g.moveTo(px, py); } g.stroke();
  g.strokeStyle = "#b02a3c"; g.lineWidth = 2.6; g.stroke();
  g.strokeStyle = 'rgba(255,170,170,.5)'; g.lineWidth = .8; g.stroke();
  ell(10, Math.sin(19 * .55 + G.time * 6) * 2.2, 2.6, 2.1, '#5a1420');
  g.restore();
}

// ---------- lighting ----------
function lightMap(sb) {
  const lg = R.lg, w = R.lc.width, h = R.lc.height, Z = R.S * G.cam.zoom;
  const toS = (x, y) => [(R.W / 2 + (x - G.cam.x) * Z) / LQ, (R.H / 2 + (y - G.cam.y) * Z) / LQ];
  const bright = settings.brightness / 100, near = x => Math.abs(x - G.cam.x) < 1500;
  lg.globalCompositeOperation = 'source-over'; lg.fillStyle = rgb(sb.ambient.map(v => clamp(v * 1.2 * bright, 0, 255))); lg.fillRect(0, 0, w, h);
  lg.globalCompositeOperation = 'lighter';
  const spot = (x, y, r, c, a = 1) => { const [sx, sy] = toS(x, y), rr = r * Z / LQ; if (sx < -rr || sx > w + rr) return; const f = lg.createRadialGradient(sx, sy, 0, sx, sy, rr); f.addColorStop(0, rgb(c, .9 * a * bright)); f.addColorStop(.45, rgb(c, .35 * a * bright)); f.addColorStop(1, rgb(c, 0)); lg.fillStyle = f; lg.fillRect(sx - rr, sy - rr, rr * 2, rr * 2); };
  for (const L of LV.lights) {
    if (!near(L.x)) continue;
    const fl = L.flick ? (noise1(G.time * 9 + L.x) > L.flick * .55 ? 1 : .25) : 1; L.cur = fl;
    spot(L.x, L.y + 260, L.r * .92, L.c, fl * 1.25); spot(L.x, L.y + 30, L.r * .45, L.c, fl); spot(L.x + 60, -10, L.r * .38, L.c, fl * .3);
  }
  for (const v of LV.vents) if (near(v.x)) { if (ventActive(v, G.mtime)) spot(v.x, -120, 700, [255, 130, 50], 1.1); else if (ventWarning(v, G.mtime)) spot(v.x, -20, 200, [255, 120, 40], .6); }
  for (const d of LV.decor) if (near(d.x)) {
    if (d.type === 'furnaces') for (let x = d.x; x < d.x + d.w - 60; x += 190) spot(x + 60, -170, 260, [255, 110, 40], .35 + noise1(G.time * 3 + x) * .2);
    else if (d.type === 'bench' && d.monitor) spot(d.monitor + 17, -70, 110, [90, 200, 190], .5);
    else if (d.type === 'tank') spot(d.x, -100, 170, [90, 200, 160], .5);
    else if (d.type === 'dish' && !G.intro.done) spot(d.x, -56, 70, [220, 70, 70], .4 + Math.sin(G.time * 3) * .15);
    else if (d.type === 'exterior') spot(d.x + d.w + 200, -200, 1600, [200, 140, 110], .35);
    else if (d.type === 'servers') spot(d.x + d.w / 2, -120, 260, [90, 220, 140], .35);
    else if (d.type === 'pods') spot(d.x + d.w / 2, -190, 300, [120, 220, 120], .4);
  }
  if (G.alarm) for (const p of LV.posts) for (const dx of [-495, -155, 185]) spot(p.x + dx, -380, 520, [255, 40, 30], (Math.sin(G.time * 6 + p.x + dx) + 1) / 2 * .8);
  for (const gr of LV.grinders) if (near(gr.x)) { if (gr.run > 0) spot(gr.x, -150, 420, [255, 90, 60], gr.run / 3); spot(gr.x + 82, -232, 70, [255, 60, 40], .8); }
  for (const e of LV.elevators) if (e.t > 1.6 && e.t < 7) spot(e.x, -110, 300, [255, 240, 210], .8);
  for (const t of LV.tanks) if (near(t.x) && !t.burst) spot(t.x, -170, 220, TANK_RGB(t), .55);
  for (const p of LV.pickups || []) if (!p.taken && near(p.x)) spot(p.x, -24, 70 + clamp(1 - (pickupNear(p) - 60) / 200, 0, 1) * 60, [255, 210, 130], .5);
  for (const m of LV.magnets) if (near(m.x) && cycleOn(m, G.mtime)) spot(m.x, m.y + 40, 320, [110, 150, 255], .6);
  for (const s of LV.drones) if (near(s.x) && !(s.off > 0)) spot(s.x, -10, 120, s.cool > 0 ? [255, 60, 40] : [255, 240, 190], .9);
  for (const s of LV.sprayers) if (near(s.x) && cycleOn(s, G.mtime)) spot(s.x + s.dir * 120, -150, 260, [150, 230, 220], .4);
  for (const z of LV.zones) if (near(z.x0)) { if (z.kind === 'acid') spot((z.x0 + z.x1) / 2, -10, 260, [190, 230, 60], .4); if (z.kind === 'gas') spot((z.x0 + z.x1) / 2, -80, 300, [150, 200, 90], .25 * clamp(z.life / 3, 0, 1)); }
  for (const f of G.fx) { if (f.kind === 'tendril' && f.b) spot(f.b.x, f.b.y - 70, 160, [220, 40, 50], 1 - f.t); if (f.kind === 'beam') spot(f.x1, f.y1, 140, [255, 60, 80], 1 - f.t / f.dur); if (f.kind === 'zap') spot(f.x1, f.y1, 140, [150, 200, 255], 1 - f.t / f.dur); }
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'multiply'; g.imageSmoothingEnabled = true;
  g.drawImage(R.lc, 0, 0, R.c.width, R.c.height); g.globalCompositeOperation = 'source-over';
}
function volumetrics(sb) {
  worldT(1); g.globalCompositeOperation = 'lighter'; const bright = settings.brightness / 100;
  for (const L of LV.lights) {
    if (!L.cone || Math.abs(L.x - G.cam.x) > 1100) continue;
    const a = .07 * (L.cur ?? 1) * bright;
    g.fillStyle = lin(0, L.y, 0, L.y + 420, [[0, rgb(L.c, a * 1.6)], [1, rgb(L.c, 0)]]);
    g.beginPath(); g.moveTo(L.x - 40, L.y + 6); g.lineTo(L.x + 40, L.y + 6); g.lineTo(L.x + 170, L.y + 430); g.lineTo(L.x - 170, L.y + 430); g.closePath(); g.fill();
    rect(L.x - 46, L.y - 4, 92, 6, rgb(L.c, .9 * (L.cur ?? 1)));
    ell(L.x, L.y + 2, 80, 16, rgb(L.c, .12 * (L.cur ?? 1)));
    if (L.y < 0 && !inPool(L.x) && !(typeof use3D === 'function' && use3D())) { g.fillStyle = lin(0, 4, 0, 70, [[0, rgb(L.c, .14 * (L.cur ?? 1))], [1, rgb(L.c, 0)]]); g.fillRect(L.x - 34, 2, 68, 70); }
  }
  for (let i = 0; i < 60; i++) { const x = G.cam.x - 700 + ((hash(i) * 1400 + G.time * (6 + i % 5)) % 1400), y = -380 + ((hash(i * 3) * 420 + Math.sin(G.time * .3 + i) * 20) % 420); ell(x, y, .9, .9, 'rgba(220,230,230,.18)'); }
  drawParticles(true); drawFire(); drawFields();
  g.globalCompositeOperation = 'source-over';
}
function fog(sb) {
  worldT(.85); const [l, r] = viewX(.85); g.globalCompositeOperation = 'screen';
  for (let i = 0; i < 6; i++) {
    const x = l + ((i * 397 + G.time * (8 + i * 3)) % (r - l + 800)) - 400, y = -60 - (i % 3) * 90;
    g.fillStyle = rad(x, y, 420, [[0, rgb(sb.fog, .055)], [1, rgb(sb.fog, 0)]]); g.fillRect(x - 420, y - 420, 840, 840);
  }
  g.fillStyle = lin(0, -120, 0, 40, [[0, rgb(sb.fog, 0)], [1, rgb(sb.fog, .11)]]); g.fillRect(l, -120, r - l, 200);
  g.globalCompositeOperation = 'source-over';
}
function foreground() {
  const f = 1.45; worldT(f); const [l, r] = viewX(f);
  for (let c = Math.floor(l / 520) - 1; c < r / 520 + 1; c++) {
    const x = c * 520 + hash(c) * 200, k = hash(c * 9.1);
    if (outAt(x / f)) { if (k > .5) rect(x, -500, 10, 600, '#040506'); continue; }
    if (k < .22) { rect(x, -500, 32, 700, '#05070a'); rect(x - 6, -60, 58, 14, '#0a0d10'); }
    else if (k < .75) { line(x, -500, x + 40 + Math.sin(G.time * .5 + c) * 6, -120, '#06080a', 4); line(x + 20, -500, x + 70 + Math.sin(G.time * .4 + c) * 6, -200, '#06080a', 2.5); }
    else { rect(x, -500, 160, 30, '#05070a'); rect(x + 60, -470, 20, 120, '#05070a'); }
  }
}
// highlights: what X / B would use now (brackets, glow, button badge) and faint marks on other things in reach
const KEY_COL = { X: [90, 150, 240], B: [220, 80, 70] };
function brackets(b, pad, len, col, w) {
  const [x0, y0, x1, y1] = [b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad], L = Math.min(len, (x1 - x0) / 2, (y1 - y0) / 2);
  g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round'; g.beginPath();
  for (const [x, y, sx, sy] of [[x0, y0, 1, 1], [x1, y0, -1, 1], [x0, y1, 1, -1], [x1, y1, -1, -1]]) { g.moveTo(x, y + sy * L); g.lineTo(x, y); g.lineTo(x + sx * L, y); }
  g.stroke();
}
function drawFocus() {
  if (G.mode !== 'play' || UI.screen !== 'play') return;
  worldT(1); const t = G.time;
  for (const b of G.nearby || []) brackets(b, 4, 7, `rgba(230,225,210,${.16 + Math.sin(t * 2 + b[0]) * .05})`, 1.2);
  const f = G.focus; if (!f) return;
  const c = KEY_COL[f.key] || [230, 220, 190], pulse = (Math.sin(t * 5) + 1) / 2, b = f.box;
  g.globalCompositeOperation = 'lighter';
  const cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, rr = Math.max(b[2] - b[0], b[3] - b[1]) * .7 + 20;
  g.fillStyle = rad(cx, cy, rr, [[0, rgb(c, .1 + pulse * .05)], [1, rgb(c, 0)]]); g.fillRect(cx - rr, cy - rr, rr * 2, rr * 2);
  g.globalCompositeOperation = 'source-over';
  brackets(b, 5 + pulse * 2, 9, rgb(mix(c, [255, 255, 255], .45), .85), 1.8);
  if (!f.key) return;   // nothing to press here: just the marks
  const bx = cx, by = b[1] - 16 - pulse * 2;
  ell(bx, by, 8.5, 8.5, 'rgba(8,11,13,.9)'); g.strokeStyle = rgb(c); g.lineWidth = 1.6; g.beginPath(); g.arc(bx, by, 8.5, 0, Math.PI * 2); g.stroke();
  g.fillStyle = rgb(mix(c, [255, 255, 255], .6)); g.font = 'bold 10px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(btnName(f.key === 'B' ? 'hold' : 'interact'), bx, by + .5);
}
function rain(sb) {
  const a = sb.out; if (a <= 0) return;
  g.setTransform(R.dpr, 0, 0, R.dpr, 0, 0); g.strokeStyle = `rgba(170,185,210,${.28 * a})`; g.lineWidth = 1; g.beginPath();
  for (let i = 0; i < 160; i++) { const x = (hash(i) * R.W + G.time * 90) % R.W, y = (hash(i * 3) * R.H + G.time * (700 + hash(i * 5) * 300)) % R.H; g.moveTo(x, y); g.lineTo(x - 3, y + 14); }
  g.stroke();
}

// ---------- frame ----------
// ---------- post: bloom + colour grade ----------
function grade(sb) {
  const W = R.c.width, H = R.c.height;
  if ((R.quality || 1) > .7 && 'filter' in g) {   // bloom: bright areas, blurred small, added back
    if (!R.bl) { R.bl = document.createElement('canvas'); R.blg = R.bl.getContext('2d'); }
    const bw = Math.max(1, W >> 3), bh = Math.max(1, H >> 3);
    if (R.bl.width !== bw || R.bl.height !== bh) { R.bl.width = bw; R.bl.height = bh; }
    const b = R.blg; b.globalCompositeOperation = 'copy'; b.filter = 'brightness(.62) contrast(3.2) saturate(1.3) blur(1.6px)'; b.drawImage(R.c, 0, 0, bw, bh); b.filter = 'none';
    g.save(); g.globalCompositeOperation = 'lighter'; g.globalAlpha = .4; g.imageSmoothingEnabled = true; g.drawImage(R.bl, 0, 0, W, H); g.restore();
  }
  // split tone: cool, sickly highs; deep blue-green shadows; slight crush at the floor
  g.save(); g.globalCompositeOperation = 'soft-light';
  const am = sb.ambient, tint = `rgba(${40 + am[0] * .3 | 0},${70 + am[1] * .3 | 0},${80 + am[2] * .3 | 0},.55)`;
  const f = g.createLinearGradient(0, 0, 0, H); f.addColorStop(0, tint); f.addColorStop(.55, 'rgba(128,128,128,.0)'); f.addColorStop(1, 'rgba(10,16,20,.6)');
  g.fillStyle = f; g.fillRect(0, 0, W, H); g.restore();
  // gentle lift of the blacks so silhouettes read like a film print
  g.save(); g.globalCompositeOperation = 'screen'; g.fillStyle = 'rgb(9,11,12)'; g.fillRect(0, 0, W, H); g.restore();
}
function screenToWorld(sx, sy) { const Z = R.S * G.cam.zoom; return [G.cam.x + (sx - R.W / 2) / Z, G.cam.y + (sy - R.H / 2) / Z]; }
function drawLeader() {   // the host the player chose: a faint pulse under its feet, brighter while paused
  const L = G.leader; if (!L || !controllable().includes(L)) return;
  worldT(1);
  const a = (UI.screen === 'pause' ? .55 : .18) + Math.sin(G.time * 4) * .06;
  g.save(); g.globalCompositeOperation = 'lighter';
  g.strokeStyle = `rgba(220,70,80,${a})`; g.lineWidth = 2; g.beginPath(); g.ellipse(L.x, groundAt(L.x) + 1, 22 * L.W, 5, 0, 0, Math.PI * 2); g.stroke();
  g.restore();
}
function drawWill() {   // Xbox browser mode: the cursor drawn as the parasite's intent
  const hv = G.hover; if (!hv || G.mode !== 'play' || UI.screen !== 'play') return;
  const Z = R.S * G.cam.zoom, d = R.dpr, t = G.time;
  const sx = R.W / 2 + (hv.x - G.cam.x) * Z, sy = R.H / 2 + (hv.y - G.cam.y) * Z;
  const on = hv.kind !== 'none' && hv.kind !== 'dish', col = hv.kind === 'host' ? [120, 200, 255] : [235, 60, 70];
  g.save(); g.setTransform(d, 0, 0, d, 0, 0);
  // a thread of the parasite from the hive to the marker
  if (Input.lead && G.intro.done) {
    const [lx, ly] = Input.lead, mx = (lx + sx) / 2, my = Math.min(ly, sy) - 40 - Math.abs(sx - lx) * .08;
    g.strokeStyle = rgb(col, .22); g.lineWidth = 1.4; g.setLineDash([3, 7]); g.lineDashOffset = -t * 30;
    g.beginPath(); g.moveTo(lx, ly); g.quadraticCurveTo(mx, my, sx, sy); g.stroke(); g.setLineDash([]);
  }
  g.globalCompositeOperation = 'lighter';
  const r = on ? 38 + Math.sin(t * 6) * 4 : 24;
  const gl = g.createRadialGradient(sx, sy, 0, sx, sy, r * 2.2); gl.addColorStop(0, rgb(col, on ? .45 : .28)); gl.addColorStop(1, rgb(col, 0));
  g.fillStyle = gl; g.fillRect(sx - r * 2.2, sy - r * 2.2, r * 4.4, r * 4.4);
  g.globalCompositeOperation = 'source-over';
  // wriggling tendrils around the core
  for (let i = 0; i < 7; i++) {
    const a = i / 7 * Math.PI * 2 + t * (on ? 1.6 : .7), len = r * (.9 + .25 * Math.sin(t * 5 + i * 2));
    g.strokeStyle = rgb(col.map(v => v * .8), .9); g.lineWidth = 3.2; g.lineCap = 'round';
    g.beginPath(); g.moveTo(sx + Math.cos(a) * 4, sy + Math.sin(a) * 4);
    g.quadraticCurveTo(sx + Math.cos(a + .5) * len * .6, sy + Math.sin(a + .5) * len * .6, sx + Math.cos(a + .2 * Math.sin(t * 7 + i)) * len, sy + Math.sin(a + .2 * Math.sin(t * 7 + i)) * len);
    g.stroke();
  }
  g.fillStyle = '#1a0507'; g.beginPath(); g.arc(sx, sy, 8, 0, Math.PI * 2); g.fill();
  g.fillStyle = rgb(col, .95); g.beginPath(); g.arc(sx, sy, 4.8, 0, Math.PI * 2); g.fill();
  // what A will do here
  if (hv.label) {
    const txt = 'A  ' + hv.label; g.font = '600 19px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const w = g.measureText(txt).width + 28, ty = sy - r - 30;
    g.fillStyle = 'rgba(6,9,10,.82)'; g.fillRect(sx - w / 2, ty - 17, w, 34);
    g.fillStyle = rgb(col, .9); g.fillRect(sx - w / 2, ty - 17, 3, 34);
    g.fillStyle = '#e6ecea'; g.fillText(txt, sx + 2, ty + 1);
  }
  g.restore();
}
function render() {
  if (typeof setup3D === 'function' && settings.gfx !== 'classic' && !R3.ok && !R3.tried) { setup3D(); if (R3.ok && typeof resize3D === 'function') resize3D(); }
  if (typeof use3D === 'function' && use3D()) { show3D(true); return render3D(); }
  if (typeof show3D === 'function') show3D(false);
  R.frameShake = null;
  g = R.g; const sb = sectionBlend(G.cam.x);
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1;
  drawSky(sb); drawFar(sb); drawMid(sb); drawRoom(sb);
  worldT(1); const [l, r] = viewX(1);
  { const c = typeof controllable === 'function' ? controllable() : [], Z = R.S * G.cam.zoom;
    const L = G.leader && c.includes(G.leader) ? G.leader : null;
    Input.lead = L ? [R.W / 2 + (L.x - G.cam.x) * Z, R.H / 2 + (L.y - 50 - G.cam.y) * Z] : c.length ? [R.W / 2 + (c.reduce((a, h) => a + h.x, 0) / c.length - G.cam.x) * Z, R.H / 2 + (c[0].y - 50 - G.cam.y) * Z] : null; }
  const vis = h => h.x > l - 80 && h.x < r + 80;
  // reflections on the wet floor
  g.save(); g.beginPath(); for (const [a, b] of floorSpans(l, r)) g.rect(a, 0, b - a, 160); g.clip();
  g.globalAlpha = .17; g.scale(1, -1);
  for (const n of G.npcs) if (vis(n) && n.y > -60) drawBody(pose(n, G.time), n);
  for (const h of G.hosts) if (vis(h) && h.y > -60) drawBody(pose(h, G.time), h);
  g.restore(); g.globalAlpha = 1; worldT(1);
  for (const h of [...G.npcs, ...G.hosts]) if (vis(h)) { const gy = groundAt(h.x), k = clamp(1 - (gy - h.y) / 300, .2, 1); ell(h.x, gy + 1, 18 * h.W * k, 4 * k, `rgba(0,0,0,${.35 * k})`); }
  for (const c of G.corpses) if (c.pts.hip.x > l - 100 && c.pts.hip.x < r + 100) drawBody(ragdollJoints(c), c.h, { dead: true, burnt: c.burnt });
  for (const n of G.npcs) if (vis(n)) drawBody(pose(n, G.time), n);
  for (const n of G.npcs) if (vis(n) && (n.soldier || n.flamer) && n.alive && !n.infected) {   // their kit: a rifle, a flame lance and its tank
    const J = pose(n, G.time), d = n.face || 1, hx = J.handF[0], hy = J.handF[1];
    if (n.soldier) { line(hx - d * 8, hy + 2, hx + d * 26, hy - 1, '#1a1d1e', 4); rect(hx - d * 2 - 3, hy, 6, 7, '#1a1d1e');
      if (n.aimAt && n.aimT > 0) { g.globalAlpha = .25 + .6 * clamp(n.aimT / .75, 0, 1); line(hx + d * 26, hy - 1, n.aimAt.x, n.aimAt.y - 55, '#ff2a1a', 1); g.globalAlpha = 1; } }
    if (n.flamer) { rect(J.neck[0] - d * 16, J.neck[1] + 4, 9, 26, '#6a6e5a'); line(hx - d * 4, hy, hx + d * 22, hy - 2, '#2a2c2a', 3); if (n.flameT > 0) ell(hx + d * 24, hy - 2, 4, 3, '#ffb040'); else ell(hx + d * 23, hy - 2, n.windT > 0 ? 3.5 : 1.6, n.windT > 0 ? 2.5 : 1.6, '#5aa0ff'); }
  }
  for (const n of G.npcs) if (vis(n) && n.talk && n.alive && !n.infected) {   // chatting: a small speech mark over whoever is talking
    const x = n.x + n.face * 14, y = n.y - 112 * n.H - 2; g.fillStyle = 'rgba(225,225,215,.55)';
    for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(x + n.face * i * 6, y - (Math.sin(G.time * 6 + i) + 1) * 1.5, 1.7, 0, 7); g.fill(); }
  }
  for (const n of G.npcs) if (vis(n) && G.mode === 'play' && !CRITTERS[n.type]) {   // what the staff think: ? filling up, ! when they know
    const alert = ['alert', 'flee', 'hunt', 'cower'].includes(n.state), sus = clamp(n.scared, 0, 1);
    if (!alert && sus < .15) continue;
    const x = n.x, y = n.y - 112 * n.H - 6;
    g.font = 'bold 22px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    if (alert) { g.fillStyle = `rgba(230,60,50,${n.state === 'cower' ? .55 : .95})`; g.fillText('!', x, y); continue; }
    g.fillStyle = 'rgba(220,220,210,.28)'; g.fillText('?', x, y);
    g.save(); g.beginPath(); g.rect(x - 10, y - 18 + 18 * (1 - sus), 20, 18 * sus + 2); g.clip(); g.fillStyle = 'rgba(240,190,70,.95)'; g.fillText('?', x, y); g.restore();
  }
  for (const h of G.hosts) if (vis(h)) drawBody(pose(h, G.time), h);
  if (G.mode === 'play') for (const n of [...G.npcs, ...G.hosts]) if (vis(n)) drawMarks(n);
  drawProjectiles(); drawIntroItems();
  for (const s of LV.drones) if (s.x > l - 100 && s.x < r + 100) drawDrone(s);
  drawParasite(); drawTendrils(); drawParticles(false);
  drawWater(l, r);
  drawDark(l, r);
  lightMap(sb);
  volumetrics(sb);
  fog(sb);
  drawFocus(); drawLeader(); drawEntries();
  foreground();
  rain(sb);
  g.setTransform(1, 0, 0, 1, 0, 0);
  grade(sb);
  g.drawImage(R.vig, 0, 0);
  g.globalAlpha = .9; g.fillStyle = g.createPattern(R.grain, 'repeat'); g.save(); g.translate(rand(0, 160), rand(0, 160)); g.fillRect(-160, -160, R.c.width + 320, R.c.height + 320); g.restore(); g.globalAlpha = 1;
  drawScreenFx();
  drawWill(); Plan.draw();
  const lb = G.mode === 'play' ? (!G.intro.done ? 1 - clamp((G.intro.t - 3) / 2, 0, .6) : G.ending ? clamp(G.ending.t / 2, 0, 1) : 0) : 0;
  if (lb > 0) { const bh = R.c.height * .1 * lb; g.fillStyle = '#000'; g.fillRect(0, 0, R.c.width, bh); g.fillRect(0, R.c.height - bh, R.c.width, bh); }
}
