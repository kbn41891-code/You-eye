// What makes a person look awake: blinking, eyes and head that follow someone, a mouth that moves with speech, a hand that reaches a thing.
import * as T from 'three';
const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), Q = () => new T.Quaternion(), away = () => Math.random() - .5;

export class Alive {
  constructor(o, forward) {
    this.o = o; this.faces = []; o.traverse(m => { if (m.morphTargetDictionary) this.faces.push(m); });
    this.shape = { blink: 0, open: 0, smile: 0, purse: 0, brows: 0 }; this.next = 1 + Math.random() * 3; this.shut = -1; this.glance = V(); this.glanceT = 0; this.w = 0; this.reachW = 0;
    const b = n => o.getObjectByName(n); this.head = b('Head'); this.eyes = [b('LeftEye'), b('RightEye')]; this.arm = ['RightUpperArm', 'RightLowerArm', 'RightHand'].map(b);
    o.updateMatrixWorld(true); for (const x of [this.head, ...this.eyes]) x.ahead = forward.clone().applyQuaternion(x.getWorldQuaternion(Q()).invert());
  }
  // The mixer only writes a bone when its move changes it, so the turn added last time has to come off first
  start(b) { if (b.mine && b.quaternion.equals(b.mine)) b.quaternion.copy(b.plain); b.plain = b.quaternion.clone(); }
  turn(b, q, k = 1) { // turn a bone in the world
    b.parent.updateWorldMatrix(true, false); const p = b.parent.getWorldQuaternion(Q()), full = p.clone().invert().multiply(q).multiply(p).multiply(b.quaternion); b.quaternion.slerp(full, k); b.mine = b.quaternion.clone(); b.updateWorldMatrix(false, true);
  }
  aim(b, at, most, k) {
    const f = b.ahead.clone().applyQuaternion(b.getWorldQuaternion(Q())), to = at.clone().sub(b.getWorldPosition(V())).normalize(), a = f.angleTo(to); if (a > 1e-4) this.turn(b, Q().slerp(Q().setFromUnitVectors(f, to), Math.min(1, most / a)), k);
  }
  /** at: a point to look at or null, body: which way the body faces, level: how loud the voice is now, 0 to 1 */
  tick(dt, at, body, level, smile, reach) {
    this.next -= dt; if (this.next < 0) { this.shut = 0; this.next = 2 + Math.random() * 4; } if (this.shut >= 0) { this.shut += dt / .17; if (this.shut > 1) this.shut = -1; }
    const s = this.shape, ease = (k, to, r) => { s[k] += (to - s[k]) * Math.min(1, dt * r); }; s.blink = this.shut < 0 ? 0 : Math.sin(Math.PI * this.shut); this.t = (this.t || 0) + dt;
    ease('open', Math.min(.6, level * .75), 28); ease('purse', level > .05 ? Math.max(0, Math.sin(this.t * 9)) * .35 : 0, 14); ease('smile', level > .05 ? smile * .5 : smile, 5); ease('brows', level > .05 ? .25 + .35 * Math.sin(this.t * 2.3) : 0, 5);
    for (const m of this.faces) for (const k in s) m.morphTargetInfluences[m.morphTargetDictionary[k]] = s[k];
    for (const b of [this.head, ...this.eyes, this.arm[0], this.arm[1]]) this.start(b);
    this.o.updateMatrixWorld(true);
    if ((this.glanceT -= dt) < 0) { this.glanceT = .6 + Math.random() * 2; this.glance.set(away() * .1, away() * .05, away() * .1); }
    const to = at && at.clone().sub(this.head.getWorldPosition(V())), can = to && to.length() < 6 && to.setY(0).angleTo(body) < 1.35; this.w += ((can ? 1 : 0) - this.w) * Math.min(1, dt * 4); if (can) this.last = at.clone();
    if (this.last && this.w > .01) { this.aim(this.head, this.last, .85, this.w * .75); const p = this.last.clone().add(this.glance); for (const e of this.eyes) this.aim(e, p, .5, this.w); }
    this.reachW += ((reach ? 1 : 0) - this.reachW) * Math.min(1, dt * 7); if (reach) this.goal = reach.clone(); if (this.goal && this.reachW > .01) this.reach(this.goal, this.reachW);
  }
  reach(goal, k) { // bends the elbow to the right distance, then swings the arm so the hand lands on the point
    const [u, l, h] = this.arm, P = b => b.getWorldPosition(V()), s = P(u), e = P(l), w = P(h), a = e.distanceTo(s), b = w.distanceTo(e), d = Math.min(goal.distanceTo(s), (a + b) * .985), clamp = x => Math.acos(Math.max(-1, Math.min(1, x)));
    const now = s.clone().sub(e).angleTo(w.clone().sub(e)), want = clamp((a * a + b * b - d * d) / (2 * a * b)), axis = s.clone().sub(e).cross(w.clone().sub(e)); if (axis.lengthSq() < 1e-8) axis.set(1, 0, 0); axis.normalize();
    this.turn(l, Q().setFromAxisAngle(axis, want - now), k); const s2 = P(u), w2 = P(h); this.turn(u, Q().setFromUnitVectors(w2.sub(s2).normalize(), goal.clone().sub(s2).normalize()), k);
  }
}
