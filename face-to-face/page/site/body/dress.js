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
  window.Dress = { plan, away, OUT, Act };
})();
