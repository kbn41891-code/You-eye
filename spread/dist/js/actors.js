'use strict';
// SPREAD rebuild: people. Appearance, procedural animation, skeleton pose and ragdoll deaths.
let uid = 0;
const LOOKS = {
  researcher: { coat: '#c4cccb', shirt: '#7d8a8e', pants: '#2b3337', shoe: '#121618', skin: '#a3aba4' },
  worker:     { coat: null, shirt: '#56656a', pants: '#3f4d51', shoe: '#15191a', skin: '#99a19a', overall: '#4b5b5f', hat: '#8a7744' },
  tech:       { coat: null, shirt: '#6c6a5c', pants: '#34393a', shoe: '#141719', skin: '#9aa29b', vest: '#7a5a2c' },
  guard:      { coat: null, shirt: '#5a6559', pants: '#4b5649', shoe: '#1a1d1b', skin: '#8f9790', armor: '#4f5b50', helmet: '#2c3430' },
  soldier:    { coat: null, shirt: '#3e4436', pants: '#3a4032', shoe: '#141612', skin: '#8f9790', armor: '#3a4234', helmet: '#22281e' },
  hazmat:     { coat: '#b8a23c', shirt: '#b8a23c', pants: '#a8933a', shoe: '#2a2a2a', skin: '#b8a23c', helmet: '#8aa0a2' },
  civilian:   { coat: '#4e4a5c', shirt: '#8a6a5a', pants: '#3a3a44', shoe: '#1a1a1a', skin: '#a3aba4' },
  specimen:   { coat: null, shirt: '#7a6a64', pants: '#5e4e4a', shoe: '#3a2c2a', skin: '#8a7470', overall: null }
};
function makeHuman(type, x, o = {}) {
  const id = ++uid;
  const seed = hash(id * 7.3 + x * .013);
  const h = {
    id, type, x, y: groundAt(x), vx: 0, vy: 0, face: o.face || 1, ground: true,
    alive: true, infected: false, held: false, dying: null,
    H: o.H || (type === 'guard' ? 1.07 : .93 + seed * .15), W: o.W || (type === 'guard' ? 1.25 : .88 + hash(seed * 91) * .32),
    hair: Math.floor(hash(seed * 13) * 4), glasses: type === 'researcher' && hash(seed * 5) > .45,
    // npc behaviour
    state: o.state || 'idle', work: o.work || null, home: x, fear: 0, flee: 0, shoveCd: 0, scared: 0,
    // host condition (no health bars: all shown through the body)
    twitch: 0, wet: 0, disc: 0, hits: 0, stagger: 0, limp: 0, burnt: 0,
    an: null
  };
  return Object.assign(h, o.extra || {});
}

// ---------- animation state (reads kinematics, writes pose fields only) ----------
function animate(h, dt) {
  let a = h.an;
  if (!a) a = h.an = { px: h.x, spd: 0, acc: 0, face: h.face, gait: hash(h.id) * 6, lean: 0, land: 0, push: 0, air: 0, ground: true, step: 0, look: 0 };
  const measured = clamp((h.x - a.px) / Math.max(dt, 1e-4), -420, 420); a.px = h.x;
  const prev = a.spd; a.spd = lerp(a.spd, measured, clamp(dt * 10, 0, 1));
  a.acc = lerp(a.acc, (a.spd - prev) / Math.max(dt, 1e-4), clamp(dt * 6, 0, 1));
  const target = h.face, turn = h.infected || h.state === 'flee' || h.state === 'hunt' ? 12 : 4.2; a.face = clamp(a.face + sgn(target - a.face) * dt * turn, -1, 1); if (Math.abs(target - a.face) < .03) a.face = target;
  const speed = Math.abs(a.spd), vary = 1 + ((h.id * 37) % 7 - 3) * .025;
  a.gait += dt * (speed > 6 ? (2.4 + speed * .03) * vary : 0);
  const run = clamp((speed - 120) / 80, 0, 1), wet = h.wet > 0 ? clamp(h.wet / settings.water, 0, 1) : 0;
  let lean = run * .16 + clamp(a.acc * sgn(a.face) / 2400, -.12, .12) + wet * .1 + (h.infected ? .05 : 0) + (h.held ? .06 : 0);
  if (h.state === 'inspect') lean = .35; if (h.state === 'cower') lean = .45; if (h.state === 'out') lean = .9; if (h.state === 'hunt') lean = .5 + run * .2; if (h.state === 'type') lean = .12;
  if (h.leanIn) lean = .8; if (h.state === 'snack' && h.sip > 0) lean = .1;
  if (h.stagger > 0) lean = -.3;
  if (h.swingT > 0) h.swingT = Math.max(0, h.swingT - dt);
  a.lean = lerp(a.lean, lean, clamp(dt * 7, 0, 1));
  const grounded = h.ground !== false;
  if (!grounded) { a.air += dt; if (a.ground) a.push = 1; }
  else if (!a.ground) { a.land = clamp(.3 + a.air * 1.3, 0, 1); onLand(h, a.air); }
  if (grounded) a.air = 0; a.ground = grounded;
  const beat = Math.floor((a.gait + Math.PI / 2) / Math.PI);
  if (beat !== a.step) { a.step = beat; if (grounded && speed > 20) onFootstep(h, speed); }
  a.land = Math.max(0, a.land - dt * 3.4); a.push = Math.max(0, a.push - dt * 7);
}

// ---------- skeleton pose in world space ----------
function armFK(sh, up, fore, H, lean) {
  const u = 17 * H, f = 16 * H;
  const e = [sh[0] + Math.sin(up + lean) * u, sh[1] + Math.cos(up + lean) * u];
  return [e, [e[0] + Math.sin(up + fore + lean) * f, e[1] + Math.cos(up + fore + lean) * f]];
}
function legIK(hip, foot, l1, l2) {
  const dx = foot[0] - hip[0], dy = foot[1] - hip[1], d = Math.max(1, Math.min(Math.hypot(dx, dy), l1 + l2 - .01));
  const a = Math.atan2(dy, dx), b = Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));
  return [hip[0] + Math.cos(a - b) * l1, hip[1] + Math.sin(a - b) * l1];
}
function pose(h, time) {
  const a = h.an || { spd: 0, face: h.face, gait: 0, lean: 0, land: 0, push: 0 };
  const H = h.H, L = 21.6 * H, speed = Math.abs(a.spd);
  let walk = clamp(speed / 115, 0, 1), run = clamp((speed - 120) / 80, 0, 1);
  const air = h.ground === false, ph = a.gait, id = h.id;
  const d = h.dying, dt = d ? d.t : 0;
  let crouch = Math.max(a.land * 10, a.push * 5) + walk * 1.2 + run * 2.5;
  let lean = a.lean, headTilt = 0, jx = 0, jy = 0;
  const st = h.state;
  if (st === 'cower') crouch = 18 + Math.sin(time * 30 + id) * .6;
  if (st === 'out') crouch = 30 + Math.sin(time * 1.1 + id) * .8;
  if (st === 'hunt') crouch += 9;
  if (d && (d.kind === 'mist' || d.kind === 'acid')) { crouch += smooth(clamp(dt / d.dur, 0, 1)) * 24; lean += dt * .4; }
  if (h.held) crouch += 2;
  if (h.limp > 0) crouch += Math.max(0, Math.sin(ph)) * 4 * walk;
  if (h.crawl && !d && !h.climbL) { crouch += 30; lean += 1.05; }   // dragging itself along
  if (d && d.kind === 'disconnect') { crouch += smooth(clamp(dt / 1.6, 0, 1)) * 20; lean += dt * .25; }
  if (d && d.kind === 'drown') crouch += dt * 8;
  // trembling: infection convulsion, disconnection, late drowning
  let tremble = 0;
  if (h.twitch > 0) tremble = 1.6;
  if (h.disc > 0) tremble = Math.max(tremble, clamp(h.disc / 3, .2, 1) * .9);
  if (d && (d.kind === 'disconnect' || d.kind === 'drown')) tremble = 1.2;
  if (h.wet > settings.water * .66) tremble = Math.max(tremble, .6);
  if (tremble) { jx = (noise1(time * 40 + id) - .5) * 3 * tremble; jy = (noise1(time * 37 + id * 3) - .5) * 2 * tremble; lean += (noise1(time * 23 + id) - .5) * .25 * tremble; headTilt = (noise1(time * 31 + id * 5) - .5) * .9 * tremble; }
  if (h.held) headTilt += .35;
  if (h.infected && !h.held) headTilt += Math.sin(time * .7 + id) * .05 + (hash(Math.floor(time * 1.3 + id)) > .93 ? .25 : 0);
  const bob = air ? 0 : Math.abs(Math.sin(ph)) * (2.2 + run * 1.6) * walk - crouch;
  const stride = 6 + walk * 7 + run * 6, lift = 2 + walk * 3 + run * 5;
  const calm = !air && !d && ['idle', 'type', 'clipboard', 'inspect', 'mop', 'host', 'guard'].includes(st) ? 1 - walk : 0;
  const hipLocal = [jx + Math.sin(time * .45 + id) * 1.3 * calm, -(L * 2 - 1.2) - bob + jy + Math.max(0, Math.sin(time * .9 + id)) * .6 * calm];
  const foot = front => {
    if (h.climbL) { const cp = (h.climbPh || 0) + (front ? 0 : Math.PI); return [front ? 5 : 2, -6 * H - Math.max(0, Math.sin(cp)) * 14 * H]; }   // on a ladder: rung over rung
    if (st === 'cower') return [front ? 9 : -9, 0];
    if (st === 'out') return [front ? 22 : 16, 0];
    if (h.mag) return [(front ? 4 : -4) + Math.sin(time * 9 + id + (front ? 0 : 2)) * 9, -6 + Math.cos(time * 8 + id + (front ? 1 : 3)) * 5];
    if (air) { const rising = (h.vy || 0) < 0; return rising ? [front ? 8 : -3, -14 * H - a.push * 4] : [front ? 7 : -7, -4]; }
    const p = ph + (front ? 0 : Math.PI), s = Math.sin(p), c = Math.cos(p);
    let l = lift; if (h.limp > 0 && !front) l *= .15;
    const fy = walk > .05 && c > 0 ? -c * l : 0;
    return [s * stride * walk + (front ? 2 : -2) * (1 - walk), fy];
  };
  const reach = f => { const dx = f[0] - hipLocal[0], dy = f[1] - hipLocal[1], dd = Math.hypot(dx, dy), m = 2 * L - .3; return dd > m ? [hipLocal[0] + dx / dd * m, hipLocal[1] + dy / dd * m] : f; };
  const fF = reach(foot(1)), fB = reach(foot(0)), kF = legIK(hipLocal, fF, L, L), kB = legIK(hipLocal, fB, L, L);
  // foot roll: heel strike with the toe up, push off with the toe down; pointed toes in the air
  const toe = front => {
    if (air) return (h.vy || 0) < 0 ? .35 : -.15;
    if (walk < .05 || st === 'out') return 0;
    const p = ph + (front ? 0 : Math.PI), s = Math.sin(p), c = Math.cos(p);
    return (c > 0 ? (s < 0 ? .55 * c : -.35 * c) : 0) * walk;
  };
  // upper body
  const T = 30 * H, breathe = Math.sin(time * 1.6 + id) * (1 - walk) * .5;
  const neck = [hipLocal[0] + Math.sin(lean) * T, hipLocal[1] - Math.cos(lean) * T + breathe];
  const hl = lean * .55 + headTilt + (st === 'inspect' || st === 'type' ? .25 : 0);   // the head stays nearer upright than the spine
  const head = [neck[0] + Math.sin(lean * .7 + headTilt * .5) * 3 * H + Math.sin(hl) * 8.5 * H, neck[1] - Math.cos(hl) * 9.5 * H];
  const sh = [neck[0] - Math.sin(lean) * 3, neck[1] + Math.cos(lean) * 3];
  // arm angles (radians from straight down, positive = forward)
  const swing = Math.sin(ph) * walk * (.38 + run * .5);
  let uF = swing, fFa = .22 + walk * .15 + run * .9 + Math.max(0, Math.sin(ph - .8)) * .35 * walk, uB = -swing, fBa = .22 + walk * .15 + run * .9 + Math.max(0, Math.sin(ph + Math.PI - .8)) * .35 * walk;
  const wob = s => Math.sin(time * s + id);
  if (h.sip > 0) { uF = 1.25; fFa = 2.1; }
  else if (h.swingT > 0) { const k = h.swingT / .3; uF = 2.6 * k + .4; fFa = .2; }
  else if (st === 'type') { uF = .95 + wob(9) * .05; fFa = .7; uB = .85 + wob(7) * .06; fBa = .75; }
  else if (st === 'mop') { uF = .75 + wob(2.2) * .35; fFa = .45; uB = .55 + wob(2.2) * .35; fBa = .55; }
  else if (st === 'inspect') { uF = .7; fFa = .9; uB = .2; fBa = .3; }
  else if (st === 'clipboard') { uF = .9; fFa = 1.3; uB = .1; fBa = .2; }
  else if (st === 'cower') { uF = 2.7; fFa = 1.7; uB = 2.5; fBa = 1.8; }
  else if (st === 'shove' || h.shoving > 0) { uF = 1.45; fFa = .05; uB = 1.3; fBa = .1; }
  else if (st === 'alert' || st === 'flee' && walk < .3) { uF = .3; fFa = .9; uB = .1; fBa = .5; }
  if (st === 'out') { uF = .5; fFa = .1; uB = .2; fBa = .1; }
  if (st === 'hunt') { uF = .9 + swing; fFa = .6; uB = .6 - swing; fBa = .7; }
  if (h.held) { uF = .05; fFa = .1; uB = -.05; fBa = .1; if (h.task && h.task.kind === 'valve') { uF = 1.1 + wob(3) * .35; fFa = .9; uB = 1.1 - wob(3) * .35; fBa = .9; } }
  if (h.lifting) { uF = 2.95; fFa = .15; uB = 2.85; fBa = .2; }
  if (h.stagger > 0) { uF = -1.4 + wob(14) * .6; fFa = .4; uB = 1.8 + wob(13) * .6; fBa = .3; }
  if (h.mag) { uF = 3.0 + wob(11) * .5; fFa = .2; uB = 2.8 + wob(10) * .5; fBa = .3; }
  if (h.fly && !h.mag && air) { uF = 2.2 + wob(16) * .8; fFa = .5; uB = -1.2 + wob(15) * .8; fBa = .4; }
  if (h.hic > 0) { uF = 1.6; fFa = 1.8; uB = 1.4; fBa = 1.9; }
  if (h.twitch > 0) { uF += (noise1(time * 30 + id) - .5) * 2; uB += (noise1(time * 27 + id * 2) - .5) * 2; fFa += .6; fBa += .6; }
  if (d) {
    if (d.kind === 'disconnect') { const k = smooth(clamp(dt / .7, 0, 1)); uF = lerp(uF, 2.5, k); fFa = lerp(fFa, 2.3, k); uB = lerp(uB, 2.2, k); fBa = lerp(fBa, 2.5, k); }
    if (d.kind === 'drown') { uF = 2.4 + wob(4) * .5; fFa = .4; uB = 2.1 + wob(3.3) * .5; fBa = .6; }
    if (d.kind === 'fire') { uF = 2.2 + wob(22) * .9; fFa = .4 + wob(17) * .4; uB = 1.6 + wob(19) * 1; fBa = .6; }
    if (d.kind === 'mist' || d.kind === 'acid') { uF = 1.9 + wob(9) * .5; fFa = 1.9; uB = 1.7 + wob(8) * .5; fBa = 2.0; }
    if (d.kind === 'grinder') { uF = 2.6 + wob(18) * .4; fFa = .3; uB = 2.4 + wob(15) * .4; fBa = .3; }
  }
  if (h.climbL && !d) { const cp = h.climbPh || 0; uF = 2.75 + Math.sin(cp) * .3; fFa = .5 + Math.max(0, Math.sin(cp)) * .4; uB = 2.75 - Math.sin(cp) * .3; fBa = .5 + Math.max(0, -Math.sin(cp)) * .4; if (h.armHurt) { uB = .2; fBa = .3; } }
  if (h.crawl && !d && !h.climbL) { uF = -.35 + Math.sin(ph) * .45 * walk; fFa = .25; uB = -.35 - Math.sin(ph) * .45 * walk; fBa = .25; }   // hands clawing at the floor
  if (h.armHurt && !h.climbL && !d && !h.held) { uB = .15 + wob(1.3) * .05; fBa = 1.5; }   // a hurt arm held in against the body
  if (h.wet > settings.water * .4 && !d) { uF += wob(2) * .3 + .4; uB += wob(2.4) * .3 + .3; }
  const [eF, hF] = armFK(sh, uF, fFa, H, lean), [eB, hB] = armFK(sh, uB, fBa, H, lean);
  // to world: facing squash for turns
  const f = a.face, fx = sgn(f) * (.28 + .72 * Math.abs(f));
  const W = p => [h.x + p[0] * fx, h.y + p[1]];
  return {
    head: W(head), neck: W(neck), hip: W(hipLocal), kneeF: W(kF), footF: W(fF), kneeB: W(kB), footB: W(fB),
    elbowF: W(eF), handF: W(hF), elbowB: W(eB), handB: W(hB), dir: sgn(f), squash: Math.abs(fx), toeF: toe(1), toeB: toe(0)
  };
}

// ---------- ragdolls ----------
const RD_KEYS = ['head', 'neck', 'hip', 'kneeF', 'footF', 'kneeB', 'footB', 'elbowF', 'handF', 'elbowB', 'handB'];
const RD_LINKS = [['head', 'neck'], ['neck', 'hip'], ['hip', 'kneeF'], ['kneeF', 'footF'], ['hip', 'kneeB'], ['kneeB', 'footB'],
  ['neck', 'elbowF'], ['elbowF', 'handF'], ['neck', 'elbowB'], ['elbowB', 'handB']];
const RD_MIN = [['head', 'hip', .62], ['neck', 'kneeF', .5], ['neck', 'kneeB', .5], ['hip', 'footF', .35], ['hip', 'footB', .35], ['head', 'handF', .25], ['head', 'handB', .25]];
function makeRagdoll(h, J, vx, vy, opts = {}) {
  const pts = {};
  for (const k of RD_KEYS) pts[k] = { x: J[k][0], y: J[k][1], px: J[k][0] - (vx + rand(-25, 25)) / 60, py: J[k][1] - (vy + rand(-20, 10)) / 60 };
  if (opts.spin) { pts.head.px -= opts.spin / 60; pts.neck.px -= opts.spin * .6 / 60; }
  const rest = RD_LINKS.map(([a, b]) => Math.hypot(pts[a].x - pts[b].x, pts[a].y - pts[b].y));
  const mins = RD_MIN.map(([a, b, k]) => Math.hypot(pts[a].x - pts[b].x, pts[a].y - pts[b].y) * k);
  return { h, pts, rest, mins, still: 0, frozen: false, wet: !!opts.wet, burnt: opts.burnt || 0, age: 0, dir: J.dir };
}
function stepRagdoll(r, dt) {
  r.age += dt; if (r.burnt) r.burnt = Math.min(1, r.burnt + dt * .2);
  if (r.frozen) return;
  let motion = 0;
  const G0 = 1500 * LV.exp.gravity;
  for (const k of RD_KEYS) {
    const p = r.pts[k], pool = poolAt(p.x);
    const inWater = pool && p.y > pool.water;
    const damp = inWater ? .9 : .992, g = inWater ? 160 : G0 * (zoneAt(p.x, 'lowg') ? .35 : 1);
    const vx = (p.x - p.px) * damp, vy = (p.y - p.py) * damp;
    p.px = p.x; p.py = p.y; p.x += vx; p.y += vy + g * dt * dt;
    motion += Math.abs(vx) + Math.abs(vy);
  }
  for (let it = 0; it < 6; it++) {
    RD_LINKS.forEach(([a, b], i) => {
      const A = r.pts[a], B = r.pts[b], dx = B.x - A.x, dy = B.y - A.y, d = Math.hypot(dx, dy) || .001, diff = (d - r.rest[i]) / d * .5;
      A.x += dx * diff; A.y += dy * diff; B.x -= dx * diff; B.y -= dy * diff;
    });
    RD_MIN.forEach(([a, b], i) => {
      const A = r.pts[a], B = r.pts[b], dx = B.x - A.x, dy = B.y - A.y, d = Math.hypot(dx, dy) || .001;
      if (d < r.mins[i]) { const diff = (d - r.mins[i]) / d * .5; A.x += dx * diff; A.y += dy * diff; B.x -= dx * diff; B.y -= dy * diff; }
    });
    for (const k of RD_KEYS) {
      const p = r.pts[k], gy = groundAt(p.x) - (k === 'head' ? 8 : 3);
      if (p.y > gy) { const vy = p.y - p.py, bnc = zoneAt(p.x, 'jelly') ? .8 : LV.exp.bounce; p.y = gy; p.px = p.x - (p.x - p.px) * (bnc ? .8 : .55); if (bnc && vy > 3) p.py = p.y + vy * bnc; }
      if (p.y < WORLD.ceiling) { p.y = WORLD.ceiling; }
      p.x = clamp(p.x, WORLD.left, WORLD.right);
    }
  }
  r.still = motion < .35 ? r.still + 1 : 0;
  if (r.still > 90 && r.age > 1.5) r.frozen = true;
}
function ragdollJoints(r) { const J = { dir: r.dir, squash: 1 }; for (const k of RD_KEYS) J[k] = [r.pts[k].x, r.pts[k].y]; return J; }
