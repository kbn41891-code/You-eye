// Things on the web page behind everybody: found, taken out of the page by hand, made solid, worn or used, and put back.
// What the page says is only ever shown as text or matched against words. Nobody here presses a button that buys, pays or signs up.
import * as T from 'three';
const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), BAR = 56;

// ---- runs inside the web page
function probe(x, y) {
  const vv = window.visualViewport || { offsetLeft: 0, offsetTop: 0, width: innerWidth, height: innerHeight }, M = window.__room = window.__room || { n: 0, m: new Map() }, out = [];
  const add = e => { const r = e.getBoundingClientRect(), a = (r.left - vv.offsetLeft) / vv.width, b = (r.top - vv.offsetTop) / vv.height, w = r.width / vv.width, h = r.height / vv.height, cx = Math.max(0, a), cy = Math.max(0, b), cw = Math.min(1, a + w) - cx, ch = Math.min(1, b + h) - cy;
    if (r.width < 48 || r.height < 48 || cw < w * .6 || ch < h * .6 || w * h > .8 || getComputedStyle(e).visibility === 'hidden') return; if (x >= 0 && (x < cx || x > cx + cw || y < cy || y > cy + ch)) return;
    let under = 0; for (const [u, v] of [[.5, .5], [.2, .5], [.8, .5], [.5, .2], [.5, .85]]) { const o = document.elementFromPoint(r.left + r.width * u, r.top + r.height * v); if (!o || o === e) continue; let k = e; while (k && !k.contains(o)) k = k.parentElement; const q = k && k.getBoundingClientRect(); if (!q || q.width * q.height > r.width * r.height * 6) under++; } if (under > 1) return; // a banner or a pop-up lies over it
    let t = e.alt || e.getAttribute('aria-label') || '', p = '', k = e; if (/^(image|photo|picture|product image|slide)?\s*\d* ?(of \d+)?$/i.test(t.trim())) t = ''; for (let i = 0; i < 6 && k; i++, k = k.parentElement) { const s = (k.innerText || '').trim(); if (s.length > 600) break; if (!p) { const m = /(?:[$€£₹]|USD ?)\s?\d[\d.,]*/.exec(s); if (m) p = m[0]; } if (t.length < 6 && s.length > 5) t = s.split('\n').find(l => l.trim().length > 5) || t; if (p && t.length > 5) break; }
    if (!e.__room) { e.__room = ++M.n; } M.m.set(e.__room, e); const A = e.closest('a[href]'); out.push({ id: e.__room, x: cx, y: cy, w: cw, h: ch, title: t.replace(/\s+/g, ' ').trim().slice(0, 140), price: p.slice(0, 20), link: !!(A && /^https?:/.test(A.href)) }); };
  for (const e of document.images) add(e); return JSON.stringify(out.sort((a, b) => x >= 0 ? a.w * a.h - b.w * b.h : a.y - b.y || a.x - b.x).slice(0, 40));
}
function hide(id, on) { const e = window.__room && window.__room.m.get(id); if (!e) return '0'; const r = e.getBoundingClientRect(); for (const o of new Set([e, ...document.images])) { const q = o.getBoundingClientRect(); if (o === e || Math.abs(q.left - r.left) + Math.abs(q.top - r.top) + Math.abs(q.width - r.width) + Math.abs(q.height - r.height) < 8) { if (on) { if (o.__was === undefined) o.__was = o.style.opacity; o.style.opacity = '.12'; } else if (o.__was !== undefined) { o.style.opacity = o.__was; delete o.__was; } } } return '1'; }
function blocked() { let n = 0; for (const [x, y] of [[.5, .3], [.5, .5], [.5, .7], [.25, .5], [.75, .5]]) for (let e = document.elementFromPoint(innerWidth * x, innerHeight * y); e; e = e.parentElement || (e.getRootNode && e.getRootNode().host)) { const p = getComputedStyle(e).position, r = e.getBoundingClientRect(); if ((p === 'fixed' || e.tagName === 'DIALOG' && e.open) && r.width * r.height > innerWidth * innerHeight * .2) { n++; break; } } return n > 2 ? '1' : '0'; }
function settle(id) { const e = window.__room && window.__room.m.get(id); if (!e) return '0'; const r = e.getBoundingClientRect(), d = r.top + r.height / 2 - innerHeight * .5; scrollBy({ top: d, behavior: 'smooth' }); return String(d / innerHeight); }
function follow(id) { const e = window.__room && window.__room.m.get(id), a = e && e.closest('a[href]'); if (!a || !/^https?:/.test(a.href) || /\b(buy|checkout|cart|basket|pay|order|subscribe|sign.?(in|up|out)|log.?(in|out)|delete)\b/i.test((a.innerText || '') + ' ' + (a.getAttribute('aria-label') || '') + ' ' + new URL(a.href).pathname.replace(/[-_/]/g, ' '))) return '0'; location.href = a.href; return '1'; }
function roll(d) { scrollBy({ top: d * innerHeight * .7, behavior: 'smooth' }); return '1'; }

// ---- what sort of thing it is, from its name
const KINDS = [
  ['hat', .30, /\b(hats?|caps?|beanies?|helmets?|fedoras?|berets?|visors?|crowns?|headbands?|snapbacks?|headwear)\b/], ['glasses', .15, /\b(sun)?glasses|goggles|eyewear\b/],
  ['shoes', .30, /\b(shoes?|sneakers?|boots?|trainers?|sandals?|heels|loafers|slippers)\b/], ['legs', .95, /\b(jeans|trousers|pants|chinos|joggers|sweatpants|leggings|shorts|skirt)\b/],
  ['top', .66, /\b(t-?shirts?|tees?|shirts?|hoodies?|sweaters?|sweatshirts?|jumpers?|jackets?|coats?|blazers?|blouses?|cardigans?|polos?|vests?|dress(es)?|tops?|pullovers?|henleys?|tank tops?|(short|long)[- ]sleeves?|(crew|v)[- ]?necks?|crews?(?! ?socks?))\b/],
  ['drink', .22, /\b(mugs?|cups?|bottles?|tumblers?|water|soda|coffee|tea|juice|drinks?|flasks?|glass)\b/], ['phone', .15, /\b((smart|cell|mobile)?phones?|iphone|galaxy|pixel)\b/],
  ['big', 1.0, /\b(chairs?|sofas?|couch(es)?|tables?|desks?|beds?|lamps?|shel(f|ves)|bookcase|cabinets?|tv|television|bikes?|bicycles?|mattress|grill|vacuum)\b/],
  ['ball', .24, /\b((basket|foot|soccer|volley|base)?balls?)\b/], ['long', .95, /\b(guitars?|ukuleles?|violins?|bats?|umbrellas?|brooms?|rackets?|golf clubs?|swords?)\b/], ['thing', .26, /./]
];
const NOT = /\b(lingerie|underwear|bras?|pant(y|ies)|thongs?|bikinis?|adult|sex|sexy|nude|naked|vibrators?|dildos?)\b/i;
export const kindOf = t => { const s = t.toLowerCase().replace(/\b(phone|laptop) (case|stand|holder)\b/, 'case').replace(/\b(for|with|compatible) .*$/, m => m.length > t.length * .8 ? m : ''); let best = null; for (const [k, size, r] of KINDS) { const m = [...s.matchAll(new RegExp(r, 'g'))].pop(); if (k !== 'thing' && m && (!best || m.index > best.at)) best = { kind: k, size, at: m.index }; } return best || { kind: 'thing', size: .26 }; };
export const okay = t => !NOT.test(t);

// ---- a picture becomes a solid thing
export async function cutOut(url, see = false, N = 256) {
  const i = new Image(); i.src = url; await i.decode(); const k = Math.min(1, N / Math.max(i.width, i.height)), w = Math.max(8, Math.round(i.width * k)), h = Math.max(8, Math.round(i.height * k)), c = Object.assign(document.createElement('canvas'), { width: w, height: h }), x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(i, 0, 0, w, h);
  const D = x.getImageData(0, 0, w, h), d = D.data, edge = []; for (let a = 0; a < w; a++) edge.push(a, a + (h - 1) * w); for (let b = 0; b < h; b++) edge.push(b * w, b * w + w - 1);
  const mid = n => { const v = edge.map(e => d[e * 4 + n]).sort((a, b) => a - b); return v[v.length >> 1]; }, bg = [mid(0), mid(1), mid(2)], far = e => Math.max(Math.abs(d[e * 4] - bg[0]), Math.abs(d[e * 4 + 1] - bg[1]), Math.abs(d[e * 4 + 2] - bg[2])), pale = e => { const r = d[e * 4], g = d[e * 4 + 1], b = d[e * 4 + 2]; return see && Math.max(r, g, b) - Math.min(r, g, b) < 22 && Math.min(r, g, b) > Math.min(...bg) - 75; } /* a frame's soft shadow is not part of it */, plain = edge.filter(e => far(e) < 26).length / edge.length > .6;
  if (plain) { const seen = new Uint8Array(w * h), q = edge.filter(e => far(e) < 26); for (const e of q) seen[e] = 1; while (q.length) { const e = q.pop(), a = e % w; for (const n of [a ? e - 1 : -1, a < w - 1 ? e + 1 : -1, e - w, e + w]) if (n >= 0 && n < w * h && !seen[n] && (far(n) < 18 || pale(n))) { seen[n] = 1; q.push(n); } } const near = e => { const a = e % w; for (const n of [a ? e - 1 : -1, a < w - 1 ? e + 1 : -1, e - w, e + w]) if (n >= 0 && n < w * h && seen[n] === 1) return true; return false; }; for (let r = 0; r < 2; r++) { const rim = []; for (let e = 0; e < w * h; e++) if (!seen[e] && near(e)) rim.push(e); for (const e of rim) seen[e] = 1; } // the photo's own pale edge
    for (let e = 0; e < w * h; e++) { if (seen[e]) d[e * 4 + 3] = 0; else if (see && (far(e) < 18 || pale(e))) d[e * 4 + 3] = 50; } }
  if (plain) { // only the thing itself: badges, small print and dots beside it go
    const id = new Int32Array(w * h), size = [0]; for (let s = 0; s < w * h; s++) if (!id[s] && d[s * 4 + 3] > 40) { const k = size.length, q = [s]; id[s] = k; let n = 0; while (q.length) { const e = q.pop(), a = e % w; n++; for (const v of [a ? e - 1 : -1, a < w - 1 ? e + 1 : -1, e - w, e + w]) if (v >= 0 && v < w * h && !id[v] && d[v * 4 + 3] > 40) { id[v] = k; q.push(v); } } size.push(n); }
    const top = Math.max(...size); for (let e = 0; e < w * h; e++) if (id[e] && size[id[e]] < top * .25) d[e * 4 + 3] = 0;
  }
  let x0 = w, x1 = 0, y0 = h, y1 = 0, solid = 0; for (let e = 0; e < w * h; e++) if (d[e * 4 + 3] > 40) { const a = e % w, b = e / w | 0; x0 = Math.min(x0, a); x1 = Math.max(x1, a); y0 = Math.min(y0, b); y1 = Math.max(y1, b); solid++; } if (solid < w * h * .01) { x0 = y0 = 0; x1 = w - 1; y1 = h - 1; for (let e = 0; e < w * h; e++) d[e * 4 + 3] = 255; } x.putImageData(D, 0, 0);
  const W = x1 - x0 + 1, H = y1 - y0 + 1, o = Object.assign(document.createElement('canvas'), { width: W, height: H }), y = o.getContext('2d', { willReadFrequently: true }); y.drawImage(c, -x0, -y0);
  const P = y.getImageData(0, 0, W, H).data, count = {}; for (let b = H * .25 | 0; b < H * .75; b += 2) for (let a = W * .3 | 0; a < W * .7; a += 2) { const e = (b * W + a) * 4; if (P[e + 3] < 200) continue; const n = [P[e] >> 5, P[e + 1] >> 5, P[e + 2] >> 5].join(), g = count[n] = count[n] || [0, 0, 0, 0]; g[0]++; for (let j = 0; j < 3; j++) g[j + 1] += P[e + j]; }
  const g = Object.values(count).sort((a, b) => b[0] - a[0])[0] || [1, 128, 128, 128], tex = new T.CanvasTexture(o); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4; return { w: W, h: H, pixels: P, tex, plain, colour: new T.Color().setRGB(g[1] / g[0] / 255, g[2] / g[0] / 255, g[3] / g[0] / 255, T.SRGBColorSpace) };
}
/** Round where the picture is wide, thin at its edge. The longest side is one metre; whoever uses it scales it. */
export function solid(p, fat) {
  const N = 36, top = Math.max(p.w, p.h), nx = Math.max(4, Math.round(N * p.w / top)), ny = Math.max(4, Math.round(N * p.h / top)), sx = nx + 1, on = new Float32Array(sx * (ny + 1)), at = (a, b) => b * sx + a;
  for (let b = 0; b <= ny; b++) for (let a = 0; a <= nx; a++) on[at(a, b)] = p.pixels[(Math.min(p.h - 1, Math.round(b / ny * (p.h - 1))) * p.w + Math.min(p.w - 1, Math.round(a / nx * (p.w - 1)))) * 4 + 3] > 40 ? 99 : 0;
  const g = (a, b) => a < 0 || b < 0 || a > nx || b > ny ? 0 : on[at(a, b)]; let most = 1; for (let r = 0; r < 2; r++) for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const a = r ? nx - i : i, b = r ? ny - j : j, s = r ? 1 : -1; if (on[at(a, b)]) on[at(a, b)] = Math.min(on[at(a, b)], g(a + s, b) + 1, g(a, b + s) + 1, g(a + s, b + s) + 1.4, g(a - s, b + s) + 1.4); }
  for (const v of on) if (v < 99) most = Math.max(most, v); const pos = [], uv = [], ix = [], q = p.plain ? 1 : 0;
  for (const s of [1, -1]) for (let b = 0; b <= ny; b++) for (let a = 0; a <= nx; a++) { const k = Math.min(1, Math.max(0, on[at(a, b)] - 1) / Math.max(1, most - 1)); pos.push((a / nx - .5) * p.w / top, (.5 - b / ny) * p.h / top, s * fat * (q ? Math.sqrt(1 - (1 - k) ** 2) : 1) / 2); uv.push(a / nx, 1 - b / ny); }
  const half = sx * (ny + 1); for (let b = 0; b < ny; b++) for (let a = 0; a < nx; a++) { const i = at(a, b), c = [i, i + 1, i + sx, i + sx + 1]; if (!c.some(v => on[v])) continue; ix.push(c[0], c[2], c[1], c[1], c[2], c[3]); ix.push(...[c[0], c[1], c[2], c[1], c[3], c[2]].map(v => v + half)); }
  const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); geo.setIndex(ix); geo.computeVertexNormals();
  const m = new T.Mesh(geo, new T.MeshStandardMaterial({ map: p.tex, alphaTest: .12, transparent: true, roughness: .6, side: T.DoubleSide })); m.castShadow = true; m.frustumCulled = false; return m;
}

// ---- clothes: the new cloth covers the old one from one end to the other as the hands go along
const PARTS = { top: { mesh: ['Top'], up: false, clip: 'put on a jacket' }, legs: { mesh: ['Trousers'], up: true, clip: 'pick up' }, shoes: { mesh: ['LeftShoe', 'RightShoe'], up: true, clip: 'pick up' } };
const BLANK = new T.DataTexture(new Uint8Array(4), 1, 1); BLANK.needsUpdate = true;
const layer = () => ({ map: { value: BLANK }, colour: { value: new T.Color() }, box: { value: new T.Vector4(0, 0, 1, 1) }, on: { value: 0 } });
function cloth(m, side, up) {
  if (m.cloth) return m.cloth; m.geometry.computeBoundingBox(); const b = m.geometry.boundingBox, A = layer(), B = layer(), edge = { value: up ? -9 : 9 }, U = { side: { value: side ? 1 : 0 }, up: { value: up ? 1 : 0 }, edge }; for (const [n, l] of [['A', A], ['B', B]]) for (const k in l) U[k + n] = l[k];
  m.material = m.material.clone(); m.material.onBeforeCompile = s => { Object.assign(s.uniforms, Object.fromEntries(Object.entries(U).map(([k, v]) => ['c_' + k, v])));
    s.vertexShader = 'varying vec3 cP;varying vec3 cN;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\ncP=position;cN=normal;');
    s.fragmentShader = 'varying vec3 cP;varying vec3 cN;uniform float c_side,c_up,c_edge,c_onA,c_onB;uniform sampler2D c_mapA,c_mapB;uniform vec3 c_colourA,c_colourB;uniform vec4 c_boxA,c_boxB;\nvec3 wear(sampler2D t,vec3 k,vec4 b){vec2 q=(mix(cP.xy,cP.zy,c_side)-b.xy)/b.zw;vec4 c=texture2D(t,q);float f=mix(smoothstep(.05,.35,cN.z),smoothstep(.1,.4,abs(cN.x)),c_side)*step(0.,q.x)*step(q.x,1.)*step(0.,q.y)*step(q.y,1.)*smoothstep(.5,.9,c.a);return mix(k,c.rgb,f);}\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\nif(c_onA>.5)diffuseColor.rgb=wear(c_mapA,c_colourA,c_boxA);if(c_onB>.5&&(c_up>.5?cP.y<c_edge:cP.y>c_edge))diffuseColor.rgb=wear(c_mapB,c_colourB,c_boxB);'); };
  m.material.customProgramCacheKey = () => 'cloth'; m.material.needsUpdate = true; return m.cloth = { A, B, edge, box: b, up, lo: b.min.y - .02, hi: b.max.y + .02 };
}
const copy = (a, b) => { for (const k in a) a[k].value = b[k].value; };

export function shop(G) {
  const { host, wait, frame, scene } = G, live = host && host.browser, out = new Set(), run = (f, ...a) => live.run(`(${f})(${a.map(v => JSON.stringify(v)).join(',')})`);
  const list = async (x = -1, y = -1) => { try { const L = JSON.parse(await run(probe, x, y)); return (Array.isArray(L) ? L : []).filter(i => [i.x, i.y, i.w, i.h].every(Number.isFinite)).map(i => ({ ...i, id: +i.id, title: String(i.title || 'something'), price: String(i.price || ''), link: !!i.link })); } catch { return []; } };
  const short = t => { const w = t.replace(/[,|(–—].*$/, '').split(' '); return w.slice(0, 5).join(' '); };
  const spot = (i, z) => { const c = G.cam, H = innerHeight - BAR, p = V((i.x + i.w / 2) * 2 - 1, 1 - (BAR + (i.y + i.h / 2) * H) / innerHeight * 2, .5).unproject(c).sub(c.position), k = (z - c.position.z) / p.z, at = c.position.clone().addScaledVector(p, k); return { at, tall: i.h * H / innerHeight * 2 * Math.tan(c.fov * Math.PI / 360) * at.distanceTo(c.position), wide: i.w * innerWidth / innerHeight * 2 * Math.tan(c.fov * Math.PI / 360) * at.distanceTo(c.position) }; };
  const bone = (p, n) => p.o.getObjectByName(n), mesh = (p, n) => { let r = null; p.o.traverse(m => { if (!r && m.isSkinnedMesh && (m.name === n || m.parent.name === n)) r = m; }); return r; };
  const onto = (p, o, name, at) => { const b = bone(p, name), s = mesh(p, 'Hair').skeleton, inv = s.boneInverses[s.bones.indexOf(b)], m = new T.Matrix4().compose(at, new T.Quaternion(), o.scale).premultiply(inv); b.add(o); m.decompose(o.position, o.quaternion, o.scale); };
  const idle = async p => { p.stop(); while (p.busy) await frame(); };

  /** Where the thing in a hand is, every frame: upright, facing where the body faces */
  function tick(dt) {
    for (const p of out) { const t = p.prop; if (!t || !t.inHand) continue; const h = p.hand.getWorldPosition(V()), f = p.front, s = t.size, goal = h.addScaledVector(f, .03).add(V(0, t.tall * s * (t.kind === 'long' ? .12 : .18), 0)); t.k = Math.min(1, t.k + dt * 2.4); const k = t.k * t.k * (3 - 2 * t.k);
      t.o.position.lerpVectors(t.from, goal, k); t.o.scale.setScalar(t.big + (s - t.big) * k); t.spin = (t.spin || 0) + (t.show ? dt * .9 : 0); t.o.quaternion.slerp(new T.Quaternion().setFromEuler(new T.Euler(0, p.o.rotation.y + (t.show ? Math.sin(t.spin) * .6 : 0), 0)), Math.min(1, dt * 8)); }
  }
  const shoulder = p => p.alive.arm[0].getWorldPosition(V()), infront = (p, d, y) => shoulder(p).addScaledVector(p.front, d).add(V(0, y, 0));

  async function take(p, i) { // walk under it, turn to the page, reach in, draw it out
    if (p.prop) await back(p); if (!okay(i.title)) { p.say('I’ll pass on that one.'); return null; } await idle(p); const s0 = spot(i, p.o.position.z - .5), x = Math.max(-1.35, Math.min(1.35, s0.at.x)); await p.goTo(V(x - .12, 0, p.o.position.z), V(0, 0, -1)); if (!G.behind) return null;
    let pic; try { pic = await cutOut(await live.grab(i.x, i.y, i.w, i.h), kindOf(i.title).kind === 'glasses'); } catch { p.say('I can’t get hold of that one.'); p.goTo(p.o.position.clone(), V(0, 0, 1)); return null; }
    const k = kindOf(i.title), fat = { top: .10, legs: .10, glasses: .05, phone: .06, hat: .75, shoes: .3, ball: 1, drink: .4, long: .09 }[k.kind] || (pic.plain ? .3 : .08), o = solid(pic, fat), s = spot(i, p.o.position.z - .5), size = Math.min(k.size, k.kind === 'big' ? .9 : 1);
    o.scale.setScalar(Math.max(s.tall, s.wide) * Math.max(pic.w, pic.h) / 256); o.position.copy(s.at); scene.add(o); run(hide, i.id, true); p.busy = true; p.look = s.at.clone(); p.reach = s.at.clone(); await wait(.7);
    p.prop = { o, i, pic, kind: k.kind, size, tall: pic.h / Math.max(pic.w, pic.h), big: o.scale.x, from: o.position.clone(), k: 0, inHand: true, id: i.id }; out.add(p); await wait(.25); p.reach = () => infront(p, .34, -.12); await wait(.35); p.busy = false; await p.goTo(p.o.position.clone(), V(0, 0, 1)); p.look = null; return p.prop;
  }
  async function back(p) { // the same way round: turn, reach, and it is in the page again
    const t = p.prop; if (!t) return; await idle(p); if (t.on) { p.reach = () => p.alive.head.getWorldPosition(V()).add(V(0, .16, 0)); await wait(.5); scene.attach(t.o); t.from = t.o.position.clone(); t.big = t.o.scale.x; t.k = .6; t.inHand = true; t.on = false; }
    if (!t.inHand) { p.prop = null; out.delete(p); return; } if (G.behind) { await p.goTo(p.o.position.clone(), V(0, 0, -1)); p.busy = true; const g = p.o.position.clone().add(V(-.1, 1.55, -.5)); p.reach = g; await wait(.45); t.inHand = false; const a = t.o.position.clone(), z = t.o.scale.x; for (let k = 0; k < 1;) { k = Math.min(1, k + await frame() * 3); t.o.position.lerpVectors(a, g.clone().add(V(0, .1, -.3)), k); t.o.scale.setScalar(z * (1 - k * .98)); } }
    scene.remove(t.o); t.o.geometry.dispose(); run(hide, t.id, false).catch(() => { }); p.prop = null; out.delete(p); p.reach = null; await wait(.2); p.busy = false; if (G.behind) await p.goTo(p.o.position.clone(), V(0, 0, 1));
  }
  async function dress(p, t) { // the cloth goes on along with the hands
    const P = PARTS[t.kind], C = P.mesh.map(n => cloth(mesh(p, n), t.kind === 'shoes', P.up)); for (const c of C) { if (c.B.on.value) copy(c.A, c.B); const b = c.box, w = t.pic.w / t.pic.h, h = b.max.y - b.min.y; c.edge.value = c.up ? c.lo : c.hi; c.B.map.value = t.pic.tex; c.B.colour.value = t.pic.colour; c.B.on.value = 1; if (t.kind === 'shoes') c.B.box.value = new T.Vector4(b.min.z, b.min.y, b.max.z - b.min.z, h); else c.B.box.value = new T.Vector4(-h * w / 2, b.min.y, h * w, h); }
    p.reach = null; const move = p.play(P.clip); await sweep(p, C, t, true); await move;
  }
  async function sweep(p, C, t, on) { const long = Math.max(1.2, Math.min(3.2, (p.one ? p.one.getClip().duration : 2) * .7)), s0 = t && t.o.scale.x; for (let k = 0; k < 1;) { k = Math.min(1, k + await frame() / long); const e = on ? k : 1 - k; for (const c of C) c.edge.value = c.up ? c.lo + (c.hi - c.lo) * e : c.hi - (c.hi - c.lo) * e; if (t) { t.size = Math.max(.001, s0 * (1 - k)); } } if (t) { t.inHand = false; scene.remove(t.o); } }
  async function undress(p) { if (p.prop) await back(p); for (const k in PARTS) { const P = PARTS[k], C = P.mesh.map(n => mesh(p, n).cloth).filter(c => c && c.B.on.value); if (!C.length) continue; await idle(p); for (const c of C) c.A.on.value = 0; const m = p.play(P.clip); await sweep(p, C, null, false); for (const c of C) c.B.on.value = 0; await m; } }

  const LINES = { top: ['How does it look?', 'It fits. I like it.'], legs: ['These feel good.', 'What do you think?'], shoes: ['Comfortable. I could walk all day.', 'Nice pair.'], hat: ['Does it suit me?', 'I think I can pull this off.'], glasses: ['How do I look?', 'Very cool.'], drink: ['That hits the spot.', 'Feels good in the hand.'], phone: ['Hello? It’s for you.', 'Nice screen.'], ball: ['Good bounce, I bet.', 'Want a game?'], big: ['It’s lighter than it looks.', 'Where shall we put it?'], long: ['I could get used to this.'], thing: ['Not bad at all.', 'Well made. I like it.'] };
  async function use(p, i) {
    if (p.trying) return; p.trying = true; try {
      const t = await take(p, i); if (!t) return; if (!G.behind) return back(p); t.show = true; p.look = () => t.o.position.clone(); p.say((i.price ? short(i.title) + ', ' + i.price + '. ' : short(i.title) + '. ') + 'Let me try.'); await wait(1.5); t.show = false; p.look = null;
      if (PARTS[t.kind]) { await dress(p, t); run(hide, t.id, false).catch(() => { }); p.prop = null; out.delete(p); }
      else if (t.kind === 'hat' || t.kind === 'glasses') { const b = mesh(p, 'Hair').geometry; b.computeBoundingBox(); const e = mesh(p, 'Lash').geometry; e.computeBoundingBox(); const H = b.boundingBox, L = e.boundingBox, hat = t.kind === 'hat', w = t.pic.w / Math.max(t.pic.w, t.pic.h), wide = hat ? (H.max.x - H.min.x) * 1.32 : .152, size = Math.min(wide / w, hat ? .34 : .2);
        p.reach = () => p.alive.head.getWorldPosition(V()).addScaledVector(p.front, .1).add(V(0, hat ? .22 : .09, 0)); await wait(.75); t.inHand = false; const g = hat ? V(0, H.max.y - .085 + t.tall * size / 2, (H.max.z + H.min.z) / 2) : V(0, (L.max.y + L.min.y) / 2, L.max.z + .018); t.o.scale.setScalar(size); t.o.material.depthWrite = true; onto(p, t.o, 'Head', g); t.on = true; await wait(.25); p.reach = null; }
      else if (t.kind === 'drink' || t.kind === 'phone') { p.reach = null; await p.play(t.kind === 'drink' ? 'drink soda' : 'phone'); p.reach = () => infront(p, .3, -.2); }
      else if (t.kind === 'big') p.reach = () => infront(p, .42, -.3); else { t.show = true; await wait(1.4); t.show = false; }
      if (G.behind && p.home) await p.goTo(p.home, V(0, 0, 1));
      const s = LINES[t.kind]; p.say(s[Math.random() * s.length | 0]);
    } finally { p.trying = false; }
  }
  async function open(p, i) { await idle(p); const s = spot(i, p.o.position.z - .5); await p.goTo(V(Math.max(-1.35, Math.min(1.35, s.at.x)) - .12, 0, p.o.position.z), V(0, 0, -1)); p.busy = true; p.look = p.reach = s.at; await wait(.7); const r = await run(follow, i.id).catch(() => '0'); await wait(.3); p.reach = p.look = null; p.busy = false; await p.goTo(p.o.position.clone(), V(0, 0, 1)); if (r !== '1') p.say('That one is for you to press. Tap Use the page.'); }
  async function scroll(p, d) { if (p.trying) return; await idle(p); await p.goTo(p.o.position.clone(), V(0, 0, -1)); p.busy = true; const a = p.o.position.clone().add(V(-.15, d > 0 ? 1.2 : 1.65, -.5)); p.reach = a; await wait(.4); run(roll, d); for (let k = 0; k < 1;) { k = Math.min(1, k + await frame() * 2.2); p.reach = a.clone().add(V(0, d * .45 * k, 0)); } await wait(.15); p.reach = null; p.busy = false; await p.goTo(p.o.position.clone(), V(0, 0, 1)); }
  /** the item on the page that fits the words best */
  async function named(words) { const W = words.toLowerCase().split(/[^a-z0-9]+/).filter(w => w.length > 2 && !/^(the|that|this|try|out|put|and|with|for|get|some|thing|item|one)$/.test(w)), L = await list(); let best = null, most = 0; for (const i of L) { const t = i.title.toLowerCase(), n = W.reduce((a, w) => a + (t.includes(w.replace(/s$/, '')) ? 1 : 0), 0); if (n > most) { most = n; best = i; } } return best || (W.length ? null : L.find(i => i.w * i.h > .02) || L[0] || null); }
  const drop = () => { for (const p of [...out]) { const t = p.prop; if (t.on) continue; scene.remove(t.o); p.prop = null; out.delete(p); p.reach = null; p.look = null; } };
  return { live: !!(live && live.run), list, use, back, undress, open, scroll, named, tick, drop, spot, okay, short, get out() { return out; } };
}
