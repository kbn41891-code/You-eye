// Nothing just changes: getting out of shoes, rolling sleeves and trouser legs, going off to change and coming back.
// Dress.plan(from, to) -> { len, at(t) } ; from/to: { bare: 0|1, leg: 0..2, arm: 0..2 } (where the hem sits: 1 knee or elbow, 2 ankle or wrist)
(() => {
  const mix = (a, b, k) => a + (b - a) * k, cl = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), ez = k => { k = cl(k); return k * k * (3 - 2 * k); }, both = v => [v, v];
  /** a pose going down on one knee (side: the knee on the ground), leaning over the other foot */
  const kneel = (k, side, lean = 0) => { const g = side ? -1 : 1, q = Pup.stand({ drop: .52 * k, neck: mix(1, .94, k) }); q.kneel = k; q.kside = side; q.sp = [g * .10 * lean, -mix(.999, .58, lean * k)]; q.nk = [g * .10 * lean, -mix(.999, .74, lean * k)]; q.hipbend = .9; return q; };
  /** played by the same player as the jobs. o: {end, step} */
  class Act { constructor(len, f, o = {}) { this.len = len; this.f = f; this.o = o; this.t = null; this.fresh = true; } at(now) { if (this.t === null) this.t = now; const u = now - this.t; if (u >= this.len) { this.over = true; this.o.end && this.o.end(); return null; } if (this.o.mid && u >= this.len / 2 && !this.midway) { this.midway = true; this.o.mid(); } return this.f(u); } }
  const plan = (from, to) => {
    const P = [], w = { bare: both(from.bare), leg: both(from.leg), arm: both(from.arm) }; let last = null; // last knee down
    const add = (d, f) => P.push({ d, f }), snap = () => ({ bare: w.bare.slice(), leg: w.leg.slice(), arm: w.arm.slice() });
    const down = side => { if (last === side) return; const was = last, s = snap(), l = P.length ? P[P.length - 1].loose : null; if (was !== null) add(.55, u => ({ ...kneel(1 - ez(u), was, 1 - ez(u)), wear: s })); if (side !== null) add(.75, u => ({ ...kneel(ez(u), side, ez(u)), wear: s })); last = side; };
    const L0 = [from.bare ? 1 : null, from.bare ? 1 : null], loose = L0.slice(); const keep = f => { const l = loose.slice(), p = P[P.length - 1], g = p.f; p.f = u => ({ loose: l, ...g(u) }); };
    const D = (d, f) => { add(d, f); keep(); };
    const go = side => { const n = P.length; down(side); const l = loose.slice(); for (let i = n; i < P.length; i++) { const g = P[i].f; P[i].f = u => ({ ...g(u), loose: l }); } };
    // sleeves first, standing up: the other hand takes the cuff and pushes it along the arm
    if (Math.abs(from.arm - to.arm) > .05) for (const i of [0, 1]) { const g = i ? 1 : -1, a0 = from.arm, a1 = to.arm, s = snap(), o = 1 - i, pose = k => { const q = Pup.stand({ neck: .96 }); Work.reach(q, i, g * mix(.62, .16, k), mix(1.55, .72, k)); q.nk = [g * .10 * k, -mix(.999, .93, k)]; return q; }, touch = (u, k) => { const t = [null, null]; t[o] = { arm: i, u: cl(u, .22, 1.9), k, d: [0, .035, .055] }; return t; };
      D(.55, u => ({ ...pose(ez(u)), wear: s, touch: touch(a0, ez(u)) })); D(1.25, u => { const a = mix(a0, a1, ez(u)), r = s.arm.slice(); r[i] = a; return { ...pose(1), wear: { ...s, arm: r }, touch: touch(a, 1), grip: i ? [.8, .3] : [.3, .8] }; }); w.arm[i] = a1; const s2 = snap(); D(.45, u => ({ ...pose(1 - ez(u)), wear: s2, touch: touch(a1, 1 - ez(u)) })); }
    // then one leg at a time: shoe, and trouser leg
    const shoe = from.bare !== to.bare, leg = Math.abs(from.leg - to.leg) > .05;
    if (shoe || leg) for (const i of [1, 0]) { const side = 1 - i, g = i ? 1 : -1; go(side);
      const T = (t, k) => [0, 1].map(j => ({ ...t, k, d: [(j ? 1 : -1) * .055, (t.dy || 0), t.dz ?? .02], pole: [(j ? 1 : -1) * 1, -.1, .1] })), P1 = () => kneel(1, side, 1);
      const legs = () => { if (!leg) return; const a0 = from.leg, a1 = to.leg, s = snap(); D(.45, u => ({ ...P1(), wear: s, touch: T({ leg: i, u: cl(a0, .5, 1.9) }, ez(u)) })); D(1.5, u => { const e = u * 3, j = Math.min(2, e | 0), a = mix(a0, a1, (j + ez(e - j)) / 3), r = s.leg.slice(); r[i] = a; return { ...P1(), wear: { ...s, leg: r }, touch: T({ leg: i, u: a }, 1), grip: [.75, .75] }; }); w.leg[i] = a1; const s2 = snap(); D(.35, u => ({ ...P1(), wear: s2, touch: T({ leg: i, u: a1 }, 1 - ez(u)) })); };
      const shoes = () => { if (!shoe) return; const off = to.bare, s = snap(), th = (k, dz = -.03) => { const t = T({ shoe: i, dy: .035, dz }, k); t[1 - i].k *= .0; return t; }; const wOff = snap(); wOff.bare[i] = 1; const at = v => { const l = loose.slice(); l[i] = v; return l; };
        if (off) { D(.45, u => ({ ...P1(), wear: s, touch: T({ shoe: i, dy: .03 }, ez(u)) })); add(1.15, u => ({ ...P1(), wear: wOff, loose: at(ez(u)), touch: th(1), grip: [.7, .7] })); loose[i] = 1; w.bare[i] = 1; D(.35, u => ({ ...P1(), wear: wOff, touch: th(1 - ez(u)) })); }
        else { D(.45, u => ({ ...P1(), wear: wOff, touch: th(ez(u)) })); add(1.15, u => ({ ...P1(), wear: wOff, loose: at(1 - ez(u)), touch: th(1), grip: [.7, .7] })); loose[i] = null; w.bare[i] = 0; const s2 = snap(); D(.35, u => ({ ...P1(), wear: s2, touch: T({ shoe: i, dy: .03 }, 1 - ez(u)) })); } };
      if (to.bare) { shoes(); legs(); } else { legs(); shoes(); } }
    go(null); if (!P.length) return null; let len = 0; for (const p of P) { p.t = len; len += p.d; }
    return { len, at(t) { t = cl(t, 0, len - 1e-4); const p = P.find(p => t < p.t + p.d) || P[P.length - 1]; return p.f((t - p.t) / p.d); }, end: { wear: snap(), loose: loose.slice() } };
  };
  /** out of the picture and back: s from 0 (here) to 1 (gone) or 1 to 2 (back again) */
  const OUT = 1.7, away = (t, len, dir = 1) => { const go = t < OUT, u = go ? t / OUT : (t - OUT) / OUT, k = go ? u : 1 - u, tk = cl(k / .16); return { ...Pup.idle(t), clip: 'walk', ct: t % len, sx: dir * 1.05 * (k < .1 ? k * k * 5 : k - .05) / .95, yaw3: dir * (go ? 1 : -1) * Math.PI / 2 * ez(tk) }; };
  // ---- a shirt or trousers, off and on, by hand. u: 0 worn, 1 held out in front. What is worn underneath (a T-shirt and shorts) never comes off
  const key = (u, K) => { let i = 0; while (i < K.length - 2 && u > K[i + 1][0]) i++; const a = K[i], b = K[i + 1], k = ez((u - a[0]) / (b[0] - a[0])); return a[1].map ? a[1].map((v, j) => mix(v, b[1][j], k)) : mix(a[1], b[1], k); };
  const both_ = (d, k = 1, pole) => [0, 1].map(i => { const g = i ? 1 : -1; return { n: 'root', k, d: [g * d[0], d[1], d[2]], pole: pole ? [g * pole[0], pole[1], pole[2]] : [g, -.5, -.2] }; }), HOLD = [.17, .25, .38], LOW = [.13, .12, .34], GR = [.8, .8];
  const shirt = (u, base) => { const d = key(u, [[0, [.24, -.10, .04]], [.14, [.17, -.03, .15]], [.44, [.19, .34, .20]], [.60, [.22, .74, .22]], [.74, [.20, .95, .14]], [.86, [.20, .86, .34]], [1, HOLD]]), dip = Math.sin(Math.PI * cl((u - .40) / .36)); const q = Pup.stand({ lean: Math.sin(u * 9) * 1.2, neck: mix(1, .88, dip) }); return { ...q, zoomed: .84, touch: both_(d, ez(u / .14), key(u, [[0, [1, -.5, -.2]], [.3, [1, .1, .1]], [.6, [1, .3, .3]], [1, [1, -.6, 0]]])), grip: GR, cloth: { [base ? 'u' : 't']: { g: key(u, [[0, 0], [.15, 0], [.46, 1], [.76, 1], [.92, 0], [1, 0]]), l: key(u, [[0, 0], [.46, 0], [.74, .64], [1, .64]]), h: key(u, [[0, 0], [.72, 0], [.92, 1], [1, 1]]), f: 0 } } }; };
  const step = (i, k) => { const l = [[7, 3], [7, 3]]; l[i] = [mix(7, 11, k), mix(3, 1, k), mix(1, .45, k), mix(1, .96, k)]; const lift = [0, 0]; lift[i] = k; return { l, plant: i ? [1, 0] : [0, 1], lift }; };
  const trousers = (u, base) => { const low = key(u, [[0, 0], [.10, 0], [.42, 1], [.82, 1], [1, 0]]), st = [.46, .64].map(a => Math.sin(Math.PI * cl((u - a) / .18))), i = st[0] > st[1] ? 1 : 0, k = Math.max(...st), s = a => key(u, [[0, 0], [.10, 0], [.42, 1.8], [a, 1.8], [a + .11, 3], [1, 3]]), h = a => key(u, [[0, 0], [a + .07, 0], [a + .17, 1], [1, 1]]); const q = Pup.stand({ drop: .26 * low, neck: mix(1, .8, low), ...(k > .02 ? step(i, k) : {}), plant: k > .02 ? (i ? [1, 0] : [0, 1]) : [1, 1] }); q.sp = [0, -mix(.999, .34, low)]; q.nk = [0, -mix(.999, .62, low)]; q.hipbend = .9;
    return { ...q, touch: both_(key(u, [[0, [.24, -.10, .04]], [.10, [.18, .03, .08]], [.42, [.15, -.46, .30]], [.82, [.15, -.44, .34]], [1, HOLD]]), ez(u / .10), [1, .1, -.1]), grip: GR, cloth: { [base ? 'u' : 'b']: { s: [s(.64), s(.46)], h: [h(.64), h(.46)], f: 0 } } }; };
  const DUR = { top: 3.4, bot: 4.8, fold: 1.1 };
  /** the whole thing, one garment after the other. off: what comes off, in order; then it is folded. on: the same backwards. Gives {len, at} */
  const garment = (what, on) => { const P = [], have = {}; const w = on ? what.slice().reverse() : what, L = DUR;
    // everything is worked out for taking off, and played backwards for putting on
    w.forEach((n, j) => { const before = w.slice(0, j), after = {}; const base = { ...(w.includes('top') ? {} : {}) }; const g = (c, f) => { const o = { ...(c || {}) }; for (const b of before) o[b === 'top' ? 't' : 'b'] = b === 'top' ? { g: 0, l: 0, h: 1, f: 1, off: !f } : { s: [3, 3], h: [1, 1], f: 1, off: !f }; return o; };
      // what came off before lies folded out of the way until the hands are free
      P.push({ d: L[n], f: u => { const q = (n === 'top' ? shirt : trousers)(u); return { ...q, cloth: g(q.cloth, u > .999) }; } }); P.push({ d: L.fold, f: u => { const k = ez(u), q = Pup.stand({ neck: mix(1, .93, Math.sin(Math.PI * k)) }); return { ...q, touch: both_(HOLD.map((v, i) => mix(v, LOW[i], k)), 1, [1, -.6, 0]), grip: GR, cloth: g(n === 'top' ? { t: { g: 0, l: 0, h: 1, f: k } } : { b: { s: [3, 3], h: [1, 1], f: k } }) }; } }); });
    let len = 0; for (const p of P) { p.t = len; len += p.d; } const at = t => { t = cl(t, 0, len - 1e-4); const p = P.find(p => t < p.t + p.d) || P[P.length - 1]; return p.f((t - p.t) / p.d); }; return { len, at: t => at(on ? len - t : t) }; };
  /** folded and carried in front, whatever the legs are doing */
  const carried = (q, what) => ({ ...q, touch: both_(LOW, 1, [1, -.6, 0]), grip: GR, cloth: { ...(what.includes('top') && { t: { g: 0, l: 0, h: 1, f: 1 } }), ...(what.includes('bot') && { b: { s: [3, 3], h: [1, 1], f: 1 } }) } });
  /** the T-shirt and shorts underneath, off and on by hand. on = 1 puts it back */
  const base = on => { const w = on ? ['bot', 'top'] : ['top', 'bot'], Q2 = []; let len = 0;
    for (const n of w) { const f = n === 'top' ? shirt : trousers;
      Q2.push({ d: DUR[n], f: u => ({ ...f(u, true), under: 0 }) });
      Q2.push({ d: DUR.fold, f: u => { const k = ez(u), q = Pup.stand({ neck: mix(1, .93, Math.sin(Math.PI * k)) }); return { ...q, touch: both_(HOLD.map((v, i) => mix(v, LOW[i], k)), 1, [1, -.6, 0]), grip: GR, under: 0 }; } }); }
    for (const q of Q2) { q.t = len; len += q.d; }
    const at = t => { t = cl(t, 0, len - 1e-4); const q = Q2.find(q => t < q.t + q.d) || Q2[Q2.length - 1]; return q.f((t - q.t) / q.d); };
    return { len, at: t => at(on ? len - t : t), end: { under: on ? 1 : 0 } };
  };
  window.Dress = { plan, away, OUT, Act, garment, carried, shirt, trousers, base };
})();
