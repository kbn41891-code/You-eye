// Sexual content layer: anatomy, coverage, undress, acts. Loads after fig.js, dress.js, duet.js.
(() => {
  const { sin, cos, PI, min, max, abs, hypot } = Math, cl = (x, a = 0, b = 1) => min(b, max(a, x)), mix = (a, b, k) => a + (b - a) * k, ez = k => { k = cl(k); return k * k * (3 - 2 * k); };
  const V = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], nrm = v => { const l = hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
  /** proportions, in metres. Change these rather than the geometry */
  const T = { len0: .075, len1: .150, girth0: .017, girth1: .013, hood: .030, fold: .009, rise: .32, sag: -.55, ball: .019, ballZ: .012, y: .012, z: .012 };
  const tune = o => Object.assign(T, o);
  const at = B => { const J = n => B.J[B.ix[n]][0], hL = J('upperleg01.L'), hR = J('upperleg01.R'); return { base: [(hL[0] + hR[0]) / 2, min(hL[1], hR[1]) + T.y, (hL[2] + hR[2]) / 2 + T.z], fwd: nrm([0, -.12, 1]), hipY: hL[1] }; };
  const wts = (B, x) => { const k = cl(abs(x) / max(.001, B.hipw * .55)), a = B.ix['upperleg01.L'], b = B.ix['upperleg01.R']; return { bi: [B.ix.pelvis, x > 0 ? a : b, 0, 0], bw: [Math.round(255 * (1 - .45 * k)), Math.round(255 * .45 * k), 0, 0] }; };
  const mesh = () => ({ va: null, n: 0, key: '' });
  let cur = null, gn = 0;
  const EX = [0, 0, .20, .18];
  const geom = (B, k) => {
    const L = at(B), P = [], F = [], E = [], BI = [], BW = [];
    const push = (p, ex = EX) => { const w = wts(B, p[0]); P.push(...p); BI.push(...w.bi); BW.push(...w.bw); E.push(...ex); return P.length / 3 - 1; };
    const ring = (c, r, n) => { const ids = []; for (let i = 0; i < n; i++) { const t = i / n * 2 * PI; ids.push(push([c[0] + cos(t) * r[0], c[1] + sin(t) * r[1], c[2]])); } return ids; };
    if (k < .5) {
      const c = V(L.base, L.fwd, .004), N = 20;
      for (let j = 0; j <= 6; j++) { const u = j / 6, y = c[1] + .038 - u * .075, rx = (T.hood + .012 * sin(u * PI)) * (1 - .30 * u), rz = .022 + .020 * sin(u * PI); for (let i = 0; i < N; i++) { const t = i / N * 2 * PI, s = cos(t), q = sin(t); push([c[0] + s * rx, y, c[2] + q * rz * .55 + .012 - .026 * u * u]); } }
      for (let j = 0; j < 6; j++) for (let i = 0; i < N; i++) { const a = j * N + i, b = j * N + (i + 1) % N, d = a + N, e = b + N; F.push(a, d, b, b, d, e); }
      for (const g of [-1, 1]) { const b0 = P.length / 3, rows = 7; for (let j = 0; j < rows; j++) { const u = j / (rows - 1), y = c[1] + .022 - u * .058, w = T.fold * (1 - .5 * u), z = c[2] + .028 + .004 * sin(u * PI); for (const s of [-1, 1]) push([c[0] + g * (.006 + s * w), y, z - abs(s) * .004]); } for (let j = 0; j < rows - 1; j++) for (let i = 0; i < 2; i++) { const a = b0 + j * 2 + i, b = a + 1, d = a + 2, e = d + 1; F.push(a, b, d, b, e, d); } }
      { const b0 = P.length / 3; push([c[0], c[1] + .028, c[2] + .030]); push([c[0] - .008, c[1] + .014, c[2] + .028]); push([c[0] + .008, c[1] + .014, c[2] + .028]); push([c[0], c[1] + .004, c[2] + .026]); F.push(b0, b0 + 1, b0 + 2, b0 + 1, b0 + 3, b0 + 2); }
    } else {
      const c = V(L.base, L.fwd, .006), len = mix(T.len0, T.len1, cl(gn)), dir = nrm([0, mix(T.sag, T.rise, cl(gn)), 1]), side = nrm(cross([0, 1, 0], dir)), b2 = cross(dir, side);
      const NR = 9, NA = 14, rad = u => mix(T.girth0, T.girth1, u) * mix(.90, 1.06, ez(cl((u - .78) / .22)));
      for (let j = 0; j <= NR; j++) { const u = j / NR, o = V(c, dir, len * u), r = rad(u); for (let i = 0; i < NA; i++) { const t = i / NA * 2 * PI, s = cos(t), q = sin(t); push(V(V(o, side, s * r), b2, q * r * .92)); } }
      for (let j = 0; j < NR; j++) for (let i = 0; i < NA; i++) { const a = j * NA + i, b = j * NA + (i + 1) % NA, d = a + NA, e = b + NA; F.push(a, b, d, b, e, d); }
      const b0 = push(V(c, dir, len + .004)); for (let i = 0; i < NA; i++) F.push(b0, NR * NA + i, NR * NA + (i + 1) % NA);
      for (const g of [-1, 1]) { const o = [c[0] + g * .016, c[1] - .020, c[2] + .002], ids = ring(o, [T.ball, T.ball + .004], 10), t = push(V(o, [0, 0, 1], T.ballZ)); for (let i = 0; i < 10; i++) F.push(ids[i], ids[(i + 1) % 10], t); }
    }
    const N = P.length / 3, nor = new Float32Array(N * 3);
    for (let t = 0; t < F.length; t += 3) { const a = F[t] * 3, b = F[t + 1] * 3, d = F[t + 2] * 3, x = cross(sub(P.slice(b, b + 3), P.slice(a, a + 3)), sub(P.slice(d, d + 3), P.slice(a, a + 3))); for (const i of [a, b, d]) { nor[i] += x[0]; nor[i + 1] += x[1]; nor[i + 2] += x[2]; } }
    for (let i = 0; i < N; i++) { const l = hypot(nor[i * 3], nor[i * 3 + 1], nor[i * 3 + 2]) || 1; nor[i * 3] /= l; nor[i * 3 + 1] /= l; nor[i * 3 + 2] /= l; }
    return { pos: new Float32Array(P), nor, bi: new Uint8Array(BI), bw: new Uint8Array(BW), ex: new Float32Array(E), f: new Uint16Array(F) };
  };
  const upload = (gl, m, g) => {
    if (!m.va) m.va = gl.createVertexArray();
    gl.bindVertexArray(m.va);
    const put = (loc, arr, n, t = gl.FLOAT, nd = false) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, t, nd, 0, 0); };
    put(0, g.pos, 3); put(1, g.nor, 3); put(2, g.bi, 4, gl.UNSIGNED_BYTE); put(3, g.bw, 4, gl.UNSIGNED_BYTE, true); put(4, g.ex, 4);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.f, gl.STATIC_DRAW); m.n = g.f.length;
  };
  const draw = (gl, pS, u_, B) => {
    if (!B || !B.hipw) return;
    const k = cl(B.who && B.who.sex), key = k.toFixed(2) + ':' + gn.toFixed(2) + ':' + B.hipw.toFixed(3);
    if (!cur || cur.key !== key || !cur.va) { cur = mesh(); cur.key = key; upload(gl, cur, geom(B, k)); }
    if (!cur.n) return;
    const y = u_.ycut, hi = B.hipY + .40, uy = pS.u.ycut;
    if (uy) gl.uniform2f(uy[0], hi, hi);
    if (pS.u.pd) gl.uniform1f(pS.u.pd[0], 0);
    gl.bindVertexArray(cur.va); gl.drawElements(gl.TRIANGLES, cur.n, gl.UNSIGNED_SHORT, 0);
    if (uy && y) gl.uniform2f(uy[0], y[0], y[1]);
  };
  const state = n => n >= 2 ? { under: 1, cover: 1 } : n === 1 ? { under: 1, cover: 0 } : { under: 0, cover: 0 };
  const W = window.Work, Pu = window.Pup;
  if (W && Pu && W.HOW) {
    const S = (o, l, r) => { const q = Pu.stand(o); if (l) W.reach(q, 0, ...l); if (r) W.reach(q, 1, ...r); return q; };
    const g_ = s => s.me ? -1 : 1;
    Object.assign(W.HOW, {
      strip: (t, k) => { const u = ez(cl(k * 1.6)), q = S({ neck: mix(1, .90, u), lean: sin(t * 4) * .6 }, [mix(.22, .30, u), mix(1.0, .55, u), 150], [mix(.22, .30, u), mix(1.0, .55, u), 150]); return [{ ...q, under: k > .45 ? 0 : 1, wear: { arm: [2, 2], leg: [mix(2, 0, u), mix(2, 0, u)] } }, []]; },
      cup: (t, k, s) => { const g = g_(s), u = ez(cl(k * 2.2)); return [S({ lean: 3 * g * u, neck: .94 }, [g * mix(.6, 1.02, u), mix(.95, -.10, u), 150], null), []]; },
      rub: (t, k, s) => { const g = g_(s), u = ez(cl(k * 2.2)), w = sin(t * 2.6) * .04; return [S({ lean: 4 * g * u, neck: .92, hipbend: .3 }, null, [g * mix(.6, .92, u), mix(.95, .62 + w, u), 155]), []]; },
      grind: (t, k, s) => { const g = g_(s), w = sin(t * 2.2), u = ez(cl(k * 1.8)), q = S({ lean: 5 * g * u, neck: .92, hipbend: .55, drop: .04 * u, knees: [.26, .26] }, [g * .98, .48], [g * .98, .48]); q.sp = [0, mix(-.60, -.90, u + .18 * w)]; return [q, []]; },
      thrust: (t, k, s) => { const g = g_(s), w = sin(t * 3.1), u = cl(w * .5 + .5), q = S({ lean: 4 * g * (u - .5), neck: .93, hipbend: .74, drop: .05, knees: [.28, .28] }, [g * 1.02, .52], [g * 1.02, .52]); q.sp = [0, mix(-.52, -.88, u)]; return [q, []]; },
      climax: (t, k) => { const u = sin(cl(k * 1.4) * PI), q = S({ neck: 1.06, lean: -9 * u, hipbend: .8, drop: .02 }, [-.70, -.30, 160], [.70, -.30, 160]); q.sp = [0, -.94]; return [q, []]; },
    });
    Object.assign(W.LONG, { strip: 5.5, cup: 3.4, rub: 6, grind: 8, thrust: 10, climax: 4.5 });
    Object.assign(W.PAIR, { strip: /undress|strip|take .* (clothes|top|shirt|trousers) off/, cup: /(hold|cup|grope|fondle).*(breasts?|chest)/, rub: /(rub|touch|finger).*(between|legs|crotch)/, grind: /grind|press (up )?against/, thrust: /\b(sex|fuck|shag|make love|penetrat\w*|enter)\b/, climax: /\b(orgasm|climax|come|cum)\b/ });
  }
  const D = window.Duet;
  if (D && D.LOVE && D.easeTo && D.idle) {
    const hold = (d, und, wob) => ({ d, f: (u, t) => {
      const k = ez(cl(wob ? .5 + .5 * sin(u * wob) : 1)), a = D.idle(0, t), b = D.idle(1, t + 7);
      for (const q of [a, b]) { q.hipbend = mix(.45, .88, k); q.sp = [0, mix(-.999, -.88, k)]; q.nk = [0, -.95]; if (und) q.under = 0; }
      return [a, b];
    } });
    Object.assign(D.LOVE, { embrace: () => [D.easeTo(.14, .9), hold(4, 0), D.easeTo(D.GAP, 0)], grind: () => [D.easeTo(.12, .9), hold(8, 1, 9), D.easeTo(D.GAP, 0)], entwine: () => [D.easeTo(.10, .9), hold(10, 1, 6), D.easeTo(D.GAP, 0)] });
    if (D.PLAIN) Object.assign(D.PLAIN, { embrace: /embrace|hold (me )?close|hug (me )?tight/, grind: /grind|press against/, entwine: /\b(sex|fuck|shag|make love)\b/ });
    if (D.CHIPS) D.CHIPS.push('Embrace', 'Grind', 'Entwine');
  }
  window.Sex = { draw, geom, state, tune, setAngle: v => { gn = cl(v); }, get angle() { return gn; } };
})();
