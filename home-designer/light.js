/* The outdoors for the build view: sky, lawn, daylight, and a picture that sharpens itself while nothing moves.
   Works on Medium and High. On Low, only the sky and lawn are used. */
const HAZE = '#dbe6e6', SUN_AT = [-62, 68, 58];
/* Soft noise that repeats from left to right */
function cloudNoise(seed) { const r = rng(seed), T = Float32Array.from({ length: 4096 }, () => r()), s = v => v * v * (3 - 2 * v); return (x, y, wrap) => { const X = Math.floor(x), Y = Math.floor(y), u = s(x - X), v = s(y - Y), at = (i, j) => T[(((i % wrap) + wrap) % wrap * 57 + j * 131 & 4095)]; return (at(X, Y) * (1 - u) + at(X + 1, Y) * u) * (1 - v) + (at(X, Y + 1) * (1 - u) + at(X + 1, Y + 1) * u) * v; }; }
/* All the way around, from straight up to just under the horizon: blue, thin clouds, and a far line of trees */
function skyPicture() {
  const w = 1024, h = 512, c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), q = g.createImageData(w, h), N = cloudNoise(4242), hex = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16)), stops = [[0, hex('#2f73ba')], [.5, hex('#4f94d2')], [.82, hex('#93c1e4')], [1, hex(HAZE)]];
  for (let y = 0; y < h; y++) { const t = Math.min(1, y / (h * .9)), i = stops.findIndex((s, j) => j && t <= s[0]), [a, p] = stops[i - 1], [b, r] = stops[i], f = (t - a) / (b - a), el = (1 - t) * 1.5, base = p.map((v, k) => v + (r[k] - v) * f), thin = clamp(el * 4, 0, 1) * clamp((1.25 - el) * 2, 0, 1), up = 1.4 / (el + .22);
    for (let x = 0; x < w; x++) { let d = 0; if (thin > 0) { let a = .5, m = 8; for (let o = 0; o < 5; o++) { d += a * N(x / w * m, up * m * .32 + o * 9, m); a *= .5; m *= 2; } } const k = clamp((d - .53) * 4.2, 0, 1) * thin * .9, o = (y * w + x) * 4; for (let j = 0; j < 3; j++) q.data[o + j] = base[j] + ((j === 2 ? 252 : 250) - base[j]) * k; q.data[o + 3] = 255; } }
  g.putImageData(q, 0, 0); const H = h * .9; // the horizon
  for (const [col, up, m, s] of [['#a9c0c6', 20, 14, 3], ['#8aa596', 13, 40, 17], ['#6d8a63', 8, 90, 29]]) { g.fillStyle = col; g.beginPath(); g.moveTo(0, h); for (let x = 0; x <= w; x += 2) { const v = N(x / w * m, s, m) * .7 + N(x / w * m * 6, s + 5, m * 6) * .3; g.lineTo(x, H + 3 - up * (.35 + v * .8)); } g.lineTo(w, h); g.fill(); }
  const f = g.createLinearGradient(0, H - 4, 0, H + 8); f.addColorStop(0, HAZE + '00'); f.addColorStop(1, HAZE + '66'); g.fillStyle = f; g.fillRect(0, H - 4, w, h); const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; t.wrapS = THREE.RepeatWrapping; t.minFilter = THREE.LinearFilter; t.generateMipmaps = false; return t;
}
function skyDome(map) { const g = new THREE.SphereGeometry(500, 48, 24, 0, Math.PI * 2, 0, Math.PI / 2 / .9), m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map, side: THREE.BackSide, fog: false, depthWrite: false, toneMapped: false })); m.renderOrder = -5; m.frustumCulled = false; return m; }
/* What shiny things outdoors mirror: the same sky, a sun, and grass below */
function dayLight(r, map) {
  const s = new THREE.Scene(), d = skyDome(map); d.scale.setScalar(.1); d.material.color.setScalar(.95); const low = new THREE.Mesh(new THREE.CircleGeometry(60, 24), new THREE.MeshBasicMaterial({ color: lin('#8a9468').clone().multiplyScalar(.75) })), sun = new THREE.Mesh(new THREE.SphereGeometry(3.6, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(26, 23, 18) })); low.rotation.x = -Math.PI / 2; low.position.y = -4; sun.position.set(...SUN_AT).normalize().multiplyScalar(38); s.add(d, low, sun);
  const g = new THREE.PMREMGenerator(r), t = g.fromScene(s, .015, .1, 200).texture; g.dispose(); s.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); return t;
}
/* Mown grass, seen from above. One picture covers 7 feet */
function lawnPicture() {
  const n = 512, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'), r = rng(77); g.fillStyle = '#6f8a49'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 15000; i++) { const x = r() * n, y = r() * n, a = r() * 7, l = 5 + r() * 11, k = r(), t = i / 15000; g.strokeStyle = `hsla(${74 + k * 26},${30 + r() * 20}%,${22 + t * 24 + r() * 10}%,.75)`; g.lineWidth = .8 + r() * 1.1; for (const X of x > n - 16 ? [x, x - n] : x < 16 ? [x, x + n] : [x]) for (const Y of y > n - 16 ? [y, y - n] : y < 16 ? [y, y + n] : [y]) { g.beginPath(); g.moveTo(X, Y); g.lineTo(X + Math.cos(a) * l, Y + Math.sin(a) * l); g.stroke(); } }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.encoding = THREE.sRGBEncoding; t.anisotropy = 3; return t;
}
/* The lawn, with a faint measuring grid: a line every foot up close, every ten feet from farther off */
const LAWN = `
  vec3 far = mapTexelToLinear(texture2D(map, lot * .021)).rgb, close = mapTexelToLinear(texture2D(map, lot / 7.)).rgb;
  vec3 mean = vec3(.165, .235, .072); float patches = dot(far, vec3(1.)) / dot(mean, vec3(1.));
  vec3 grass = close * mix(1., patches, .55); float wide = max(fwidth(lot.x), fwidth(lot.y));
  vec2 w1 = fwidth(lot), a1 = abs(fract(lot - .5) - .5) / max(w1, vec2(.02)), a10 = abs(fract(lot / 10. - .5) - .5) * 10. / max(w1, vec2(.02));
  float one = (1. - min(min(a1.x, a1.y), 1.)) * .1 * (1. - smoothstep(.04, .16, wide)), ten = (1. - min(min(a10.x, a10.y), 1.)) * .17 * (1. - smoothstep(.25, 1.2, wide));
  diffuseColor.rgb = mix(mix(grass, vec3(.8, .86, .7), max(one, ten)), vec3(.56, .62, .53) + max(one, ten) * .3, calm); // calm: a plain floor behind something taken apart`;
/* Bright things ease into white instead of cutting off */
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\(\s*vec3 color\s*\)\s*\{\s*return color;\s*\}/, 'vec3 CustomToneMapping(vec3 color) { color *= toneMappingExposure; vec3 over = max(color - .62, 0.); return min(color, vec3(.62)) + .38 * over / (over + .38); }');

/* While nothing moves, the same view is drawn many times with the sun and the sky's light in slightly different places, and averaged:
   soft shadows, shade under eaves and in corners, clean edges. Any movement goes straight back to the quick picture */
class Still {
  constructor(r) { this.r = r; const x = r.extensions, web2 = r.capabilities.isWebGL2; this.ok = web2 ? !!x.get('EXT_color_buffer_float') || !!x.get('EXT_color_buffer_half_float') : false; this.n = 0; this.slow = 0; this.lost = 0;
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.mat = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, a: { value: 1 } }, vertexShader: 'varying vec2 v; void main() { v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 v; uniform sampler2D t; uniform float a; void main() { gl_FragColor = vec4(texture2D(t, v).rgb, a); }', transparent: true, depthTest: false, depthWrite: false, toneMapped: false }); this.quad = new THREE.Scene(); const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); q.frustumCulled = false; this.quad.add(q); }
  get most() { return this.ok && this.lost < 2 ? [0, 32, 72][detail.v] : 0; }
  moved() { this.n = 0; this.slow = 0; this.off = false; this.stale = !!this.fence; this.since = performance.now(); }
  size() { const s = this.r.getDrawingBufferSize(new THREE.Vector2()); if (this.one && this.one.width === s.x && this.one.height === s.y) return; this.free(); const o = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }; this.one = new THREE.WebGLRenderTarget(s.x, s.y, { ...o, encoding: THREE.sRGBEncoding }); this.sum = new THREE.WebGLRenderTarget(s.x, s.y, { ...o, type: THREE.HalfFloatType, depthBuffer: false }); this.n = 0; }
  free() { this.one?.dispose(); this.sum?.dispose(); this.one = this.sum = null; }
  lay(from, to, a) { const r = this.r, was = r.autoClear, clip = r.clippingPlanes; r.autoClear = false; r.clippingPlanes = []; this.mat.uniforms.t.value = from.texture; this.mat.uniforms.a.value = a; r.setRenderTarget(to); r.render(this.quad, this.cam); r.setRenderTarget(null); r.autoClear = was; r.clippingPlanes = clip; }
  /* One more look. aim(u, v, sky) puts the light somewhere; put() sets it back. True while there is more to do */
  step(scene, cam, aim, put) {
    const gl = this.r.getContext(); if (this.fence) { const s = gl.clientWaitSync(this.fence, 0, 0), took = performance.now() - this.sent; if (s === gl.TIMEOUT_EXPIRED && took < 3000) return true; gl.deleteSync(this.fence); this.fence = null; if (!this.force && !this.stale) { this.slow = took > 160 ? 3 : took > 70 ? this.slow + 1 : Math.max(0, this.slow - 1); if (this.slow > 2) { this.off = true; this.lost++; return false; } } this.stale = false; } // one look at a time, so a slow device never falls behind
    if (this.off || this.n >= this.most || !this.n && !this.force && performance.now() - this.since < (this.lost ? 5000 : 180)) return false;
    this.size(); const i = this.n, f = v => v - Math.floor(v), hal = (n, b) => { let q = 0, k = 1 / b; while (n > 0) { q += n % b * k; n = Math.floor(n / b); k /= b; } return q; }, w = this.one.width, h = this.one.height;
    cam.setViewOffset(w, h, hal(i + 1, 2) - .5, hal(i + 1, 3) - .5, w, h); aim(f(.5 + i * .7548777), f(.5 + i * .5698403), i % 3 === 2); this.r.setRenderTarget(this.one); this.r.clear(); this.r.render(scene, cam); this.r.setRenderTarget(null); cam.clearViewOffset(); put(); this.lay(this.one, this.sum, 1 / (i + 1)); this.n++; this.fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); this.sent = performance.now(); gl.flush();
    if (this.n >= this.most) { this.lay(this.sum, null, 1); return false; } if (this.n >= 14 && this.n % 2 === 0) this.lay(this.sum, null, .22); return true;
  }
}
