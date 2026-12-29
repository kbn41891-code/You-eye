// The delivered room, played in a browser. Same content list, same measured moves as the Unity project.
import * as T from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { Alive } from './alive.js';
import { host, beat, speak } from './sound.js';
import { menus } from './menus.js';
import { shop } from './shop.js';
const { items, assets, models } = window.GAME, $ = id => document.getElementById(id);
const HAND_THERE = 1.6, HAND_REACH = .7, SIT_BACK = .33, BODY = .24, REACH = 1.4;
const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), flat = v => (v.y = 0, v), wait = s => new Promise(r => timers.push({ s, r })), timers = [];
const gl = new T.WebGLRenderer({ canvas: $('c'), antialias: true, alpha: true });
gl.shadowMap.enabled = true; gl.shadowMap.type = T.PCFSoftShadowMap; gl.toneMapping = T.ACESFilmicToneMapping;
const scene = new T.Scene(), cam = new T.PerspectiveCamera(55, 1, .05, 60); const SKY = scene.background = new T.Color('#aebccb'); let own = null;
scene.add(new T.HemisphereLight('#dfe9f5', '#7a6a58', 1.7));
const sun = new T.DirectionalLight('#fff1dc', 2.6); sun.position.set(3, 8, -4); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0004; sun.shadow.normalBias = .03;
Object.assign(sun.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, far: 20 }); scene.add(sun);
const ground = new T.Mesh(new T.PlaneGeometry(50, 50), new T.MeshStandardMaterial({ color: '#7f8a72', roughness: 1 })); ground.rotation.x = -Math.PI / 2; ground.position.y = -.101; ground.receiveShadow = true; scene.add(ground);

const shade = new T.Mesh(ground.geometry, new T.ShadowMaterial({ opacity: .35 })); shade.rotation.x = -Math.PI / 2; shade.receiveShadow = true; shade.visible = false; scene.add(shade);
// Where this is drawn the canvas is clear, so whatever lies behind the page shows: the browser
const HOLE = new T.MeshBasicMaterial({ color: 0, transparent: true, opacity: 0, blending: T.NoBlending });
const things = [], walls = []; let behind = false, lens = 0; let room = null, me = null, mine = null, near = null, held = null, glide = null, clock = 0, sayTill = 0, now = 0;
const say = (t, s = 5) => { $('say').textContent = t; $('say').style.opacity = 1; sayTill = now + s; };

class Person {
  constructor(o, clips, a, item) {
    this.o = o; this.item = item; this.clips = {}; this.alive = new Alive(o, V(Math.sin(o.rotation.y), 0, Math.cos(o.rotation.y))); this.smile = .15; this.voice = null; this.look = null; this.reach = null; this.mix = new T.AnimationMixer(o); this.act = {}; this.v = V(); this.busy = false; this.speed = { walk: a.walk || 1.4, run: a.run || 3.5 };
    for (const c of clips) this.add(c);
    for (const n of ['idle', 'walk', 'run']) if (this.act[n]) { this.act[n].play(); this.act[n].setEffectiveWeight(n === 'idle' ? 1 : 0); }
    this.one = null; this.oneW = 0; this.hand = o.getObjectByName('RightHand');
  }
  add(c, scale = 1) { // a move that ends somewhere else really takes the person there, so nobody jumps back
    c = c.clone(); const t = c.tracks.find(t => t.name === 'Hips.position'); c.go = [0, 0]; if (t) { const v = t.values = t.values.slice(), n = v.length / 3; if (n > 2 && !['idle', 'walk', 'run'].includes(c.name)) c.go = [v[n * 3 - 3] - v[0], v[n * 3 - 1] - v[2]]; for (let i = 0; i < n; i++) { const k = t.times[i] / c.duration; v[i * 3] -= c.go[0] * k; v[i * 3 + 2] -= c.go[1] * k; for (let j = 0; j < 3; j++) v[i * 3 + j] *= scale; } if (c.name === 'idle') this.hip = v[1]; }
    this.clips[c.name] = c; this.act[c.name] = this.mix.clipAction(c);
  }
  stop() { if (this.one) this.left = Math.min(this.left, .25); }
  async say(text) { const v = this.voice = speak(text, this.item.asset === 'leo' || this.item.asset === 'sam' ? 'm' : 'f', this.item.name); say(this.item.name + ': ' + text, 4 + text.length * .05); this.smile = .5; await v.done; if (this.voice === v) { this.voice = null; this.smile = .15; } }
  get front() { return V(Math.sin(this.o.rotation.y), 0, Math.cos(this.o.rotation.y)); }
  get eyes() { return this.alive.head.getWorldPosition(V()).add(V(0, .08, 0)); }
  play(name, loose = false) { // once, start to end. loose: the player may walk out of it
    const a = this.act[name]; if (!a) return Promise.resolve(false); this.loose = loose; this.now = name;
    this.busy = true; this.one = a; this.left = a.getClip().duration; a.reset().setLoop(T.LoopOnce); a.clampWhenFinished = true; a.play(); a.setEffectiveWeight(0);
    return new Promise(r => { this.done = r; });
  }
  step(wish, run, dt, turn = true) {
    const want = wish.clone().multiplyScalar(run ? this.speed.run : this.speed.walk), d = want.sub(this.v), m = 9 * dt; if (d.length() > m) d.setLength(m); this.v.add(d);
    const from = this.o.position.clone(); this.o.position.addScaledVector(this.v, dt); keepOut(this); this.o.position.clampLength(0, 12); // the edge of the yard
    const real = this.o.position.distanceTo(from) / Math.max(dt, 1e-4); if (turn && this.v.length() > .1) this.face(this.v, dt); this.pace = (this.pace || 0) + (real - (this.pace || 0)) * Math.min(1, dt * 12);
  }
  face(v, dt, rate = 9.4) { const a = Math.atan2(v.x, v.z); let d = (a - this.o.rotation.y) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; const m = rate * dt; this.o.rotation.y += Math.max(-m, Math.min(m, d)); return Math.abs(d) < .03; }
  async goTo(spot, way) { // walks there, then turns
    this.busy = true; const end = now + 5; let dt;
    for (;;) { dt = await frame(); const l = flat(spot.clone().sub(this.o.position)), n = l.length(); if (n < .05 || now > end) break; this.step(l.multiplyScalar(3).clampLength(0, 1), false, dt, n > .25); }
    this.v.set(0, 0, 0); const ok = flat(spot.clone().sub(this.o.position)).length() < .15; if (ok) while (!this.face(way, dt = await frame(), 5)); this.busy = false; return ok;
  }
  tick(dt) {
    if (!this.busy && this !== me) this.pace = 0; if (this.busy && this.v.length() < .01) this.pace = (this.pace || 0) * .8;
    const p = this.pace || 0, w = this.speed.walk, r = this.speed.run, k = p < w ? p / w : 1, j = p > w ? Math.min(1, (p - w) / (r - w)) : 0;
    if (this.one) { this.left -= dt; this.oneW = Math.min(1, this.oneW + dt * 4); if (this.left < .25) this.oneW = Math.min(this.oneW, Math.max(0, this.left * 4)); this.one.setEffectiveWeight(this.oneW); { const c = this.clips[this.now], r = this.o.rotation.y, k = dt / c.duration, x = c.go[0] * k, z = c.go[1] * k; if (x || z) { this.o.position.x += x * Math.cos(r) + z * Math.sin(r); this.o.position.z += z * Math.cos(r) - x * Math.sin(r); keepOut(this); } } if (this.left <= 0) { this.one.stop(); this.one = null; this.oneW = 0; this.busy = false; this.done(true); } }
    const rest = 1 - this.oneW; for (const [n, x] of [['idle', 1 - k], ['walk', k * (1 - j)], ['run', j]]) this.act[n] && this.act[n].setEffectiveWeight(x * rest); this.mix.update(dt);
    const other = behind ? cam.position : this === me ? near && near.person ? near.person.eyes : null : me.eyes; this.alive.tick(dt, (typeof this.look === 'function' ? this.look() : this.look) || other, this.front, this.voice ? this.voice.level() : 0, this.one && /dance|salsa|macarena|charleston|robot|laugh|wave/.test(this.now) ? .7 : this.smile, typeof this.reach === 'function' ? this.reach() : this.reach);
  }
}
const DANCES = ['freestyle dance', 'twist dance', 'macarena', 'robot', 'charleston', 'salsa'];
const buy = shop({ host, wait, frame: () => frame(), scene, cam, get behind() { return behind; } });
const ui = menus({ buy, host, beat, say, atRadio, party, be, things, use: () => use(), get me() { return me; }, get mine() { return mine; }, get held() { return held; }, get near() { return near; }, set near(t) { near = t; }, DANCES, music: () => music, screenOn, screenOff, get behind() { return behind; } });
const framers = [], frame = () => new Promise(r => framers.push(r));
function keepOut(p) { // the body is a circle; walls and things are boxes, people are circles
  const q = p.o.position;
  if (behind) { const n = Math.hypot(q.x, q.z); if (n > 3) { q.x *= 3 / n; q.z *= 3 / n; } } else for (const [ax, az, bx, bz] of walls) { const ex = bx - ax, ez = bz - az, k = Math.max(0, Math.min(1, ((q.x - ax) * ex + (q.z - az) * ez) / (ex * ex + ez * ez || 1))), dx = q.x - ax - ex * k, dz = q.z - az - ez * k, d = Math.hypot(dx, dz); if (d < BODY && d > 1e-6) { q.x += dx * (BODY / d - 1); q.z += dz * (BODY / d - 1); } }
  for (const b of things.filter(t => t.solid && t.box).map(t => t.box)) { const x = Math.max(b.min.x, Math.min(b.max.x, q.x)), z = Math.max(b.min.z, Math.min(b.max.z, q.z)), dx = q.x - x, dz = q.z - z, d = Math.hypot(dx, dz); if (d >= BODY) continue;
    if (d > 1e-5) { q.x = x + dx / d * BODY; q.z = z + dz / d * BODY; } else { const e = [[q.x - b.min.x, -1, 0], [b.max.x - q.x, 1, 0], [q.z - b.min.z, 0, -1], [b.max.z - q.z, 0, 1]].sort((m, n) => m[0] - n[0])[0]; q.x += e[1] * (e[0] + BODY); q.z += e[2] * (e[0] + BODY); } }
  for (const t of [...things.map(t => t.person), me]) if (t && t !== p && p.o.position.y === t.o.position.y) { const d = flat(q.clone().sub(t.o.position)), n = d.length(); if (n < BODY * 2 && n > 1e-5) q.add(d.multiplyScalar((BODY * 2 - n) / n)); }
}
const boxOf = o => new T.Box3().setFromObject(o);
const middle = t => t.person ? t.o.position.clone() : t.box.getCenter(V());
function nearest() {
  const f = V(Math.sin(me.o.rotation.y), 0, Math.cos(me.o.rotation.y)); let best = null, least = REACH;
  for (const t of things) { if (!(t.item.actions || []).length || !t.o.visible) continue; const c = t.person ? t.o.position.clone() : t.box.clampPoint(me.o.position, V()), d = flat(c.sub(me.o.position)), n = d.length(); if (n < least && (n < .4 || d.dot(f) / n > .2)) { best = t; least = n; } } return best;
}
async function use() {
  if (me.busy) return; if (held) return putDown(); const t = near; if (!t) return; const can = a => t.item.actions.includes(a), way = flat(middle(t).sub(me.o.position)).normalize();
  if (t.item.text && !t.person) say(t.item.name + ': ' + t.item.text);
  if (can('pick_up')) { if (!await me.goTo(middle(t).addScaledVector(way, -HAND_REACH).setY(0), way)) return; const p = me.play('pick up'); await wait(HAND_THERE); t.solid = false; me.hand.attach(t.o); held = t; t.high = t.box.max.y - t.box.min.y; t.wide = Math.min(t.box.max.x - t.box.min.x, t.box.max.z - t.box.min.z) / 2; await wait(1); scene.attach(t.o); t.carry = 0; await p; }
  else if (can('sit')) { t.solid = false; if (await me.goTo(middle(t).addScaledVector(way, -SIT_BACK).setY(0), way.clone().negate())) await me.play('sit down'); while (flat(middle(t).sub(me.o.position)).length() < .6) await frame(); t.solid = true; }
  else if (can('talk')) { me.goTo(me.o.position.clone(), way); t.person.stop(); while (t.person.busy) await frame(); await t.person.goTo(t.o.position.clone(), way.clone().negate()); const first = !t.met; t.met = true; if (first) t.person.play(t.item.move); t.person.say(first ? t.item.text : pick(['Good to see you.', 'What shall we do?', 'I like it here.'])); ui.talk(t); }
  else if (can('music')) { if (await atRadio(t)) ui.music(); }
  else if (can('browse')) { if (await atRadio(t)) ui.computer(); }
  else if (can('play_move')) me.play(t.item.move);
  else me.goTo(me.o.position.clone(), way);
}
function carry(t, dt) { // hangs level beside the leg, top edge in the hand
  t.carry = Math.min(1, t.carry + dt * 1.6); const r = me.o.rotation.y, h = me.hand.getWorldPosition(V()), out = t.wide * .75; h.x -= Math.cos(r) * out; h.z += Math.sin(r) * out; h.y = Math.max(0, h.y - .08 - t.high);
  const k = t.carry >= 1 ? 1 : 1 - Math.pow(1 - t.carry, dt * 14); t.o.position.lerp(h, k); t.o.quaternion.slerp(new T.Quaternion().setFromEuler(new T.Euler(0, r + Math.PI / 2, 0)), k);
}
const pick = a => a[Math.random() * a.length | 0];
/** Walks to the front of the radio and puts a hand on it */
async function atRadio(t = things.find(t => t.item.actions.includes('music')), then) {
  const c = t.box.getCenter(V()), f = V(Math.sin(t.o.rotation.y), 0, Math.cos(t.o.rotation.y)); if (!await me.goTo(c.clone().addScaledVector(f, .5).setY(0), f.clone().negate())) return false; me.busy = true; me.look = c; me.reach = c.clone().addScaledVector(f, .07).add(V(0, .04, 0)); await wait(.65); then && then(); await wait(.35); me.reach = null; await wait(.3); me.look = null; me.busy = false; return true;
}
/** The computer's screen shows the real browser; then it grows until it is the whole background, and everyone comes to stand in front of it */
const computer = () => things.find(t => t.item.actions.includes('browse'));
async function screenOn(then) {
  const t = computer(); if (!t || behind || held || me.busy || !await atRadio(t, then)) return false; let glass; t.o.traverse(m => { if (m.isMesh && m.material.name === 'screen') glass = m; }); glass.plain = glass.plain || glass.material; glass.material = HOLE; t.glass = glass; me.busy = true; document.documentElement.classList.add('see');
  const c = boxOf(glass).getCenter(V()), f = V(Math.sin(t.o.rotation.y), 0, Math.cos(t.o.rotation.y)), p0 = cam.position.clone(), q0 = cam.quaternion.clone(), p1 = c.clone().addScaledVector(f, .16), q1 = new T.Quaternion().setFromRotationMatrix(new T.Matrix4().lookAt(p1, c, V(0, 1, 0)));
  await wait(.5); for (let k = 0; k < 1;) { k = Math.min(1, k + await frame() / 1.1); const s = k * k * (3 - 2 * k); own = [p0.clone().lerp(p1, s), q0.clone().slerp(q1, s)]; }
  behind = true; for (const o of [room, ground, ...things.filter(t => !t.person).map(t => t.o)]) o.visible = false; for (const t of things) if (!t.person) t.solid = false; shade.visible = true; scene.background = null; document.body.classList.add('behind'); me.o.position.y = 0;
  const all = [me, ...things.map(t => t.person).filter(Boolean)]; yaw = Math.PI; pitch = .04; own = null; glide = { from: cam.position.clone(), q: cam.quaternion.clone(), t: 0 }; me.busy = false;
  all.forEach((p, i) => { p.stop(); p.home = V((i % 2 ? 1 : -1) * (.36 + .72 * (i >> 1)), 0, (i >> 1) * -.35); const go = () => p.busy ? setTimeout(go, 60) : p.goTo(p.home, V(0, 0, 1)); go(); }); return true;
}
function screenOff() {
  if (!behind) return; behind = false; buy.drop(); const t = computer(); if (t.glass) t.glass.material = t.glass.plain; for (const o of [room, ground, ...things.map(t => t.o)]) o.visible = true; for (const t of things) if (!t.person) t.solid = true; shade.visible = false; scene.background = SKY; document.body.classList.remove('behind'); document.documentElement.classList.remove('see'); glide = { from: cam.position.clone(), q: cam.quaternion.clone(), t: 0 }; for (const p of [me, ...things.map(t => t.person)]) p && keepOut(p);
}
let music = false, danced = {};
function party(on) { music = on; for (const t of things) if (t.person && !on && DANCES.includes(t.person.now)) t.person.stop(); if (!on && me && DANCES.includes(me.now)) me.stop(); }
function partyTick() { // whoever has nothing to do dances while the music plays
  if (!music) return; for (const t of things) { const p = t.person; if (!p || p.busy || p.voice || p.prop || p.trying || near === t || p.o.position.distanceTo(me.o.position) > 7) continue; let d; do d = pick(DANCES); while (d === danced[t.item.id]); danced[t.item.id] = d; p.play(d); }
}
/** You go on as someone else in the room; the one you were stays, as a person of their own */
function be(t) {
  if (me.busy || held) return false; things.splice(things.indexOf(t), 1); things.push({ item: { ...mine, actions: ['talk'], move: 'big wave', text: mine.text || 'That was fun. Your turn to be you.' }, o: me.o, person: me }); glide = { from: cam.position.clone(), q: cam.quaternion.clone(), t: 0 }; me.pace = 0; me.v.set(0, 0, 0); me = t.person; mine = t.item; me.stop(); yaw = me.o.rotation.y; say('You are ' + mine.name + ' now.'); return true;
}
async function putDown() {
  const p = me.play('pick up'), t = held; await wait(HAND_THERE); held = null;
  const q0 = t.o.quaternion.clone(), e = new T.Euler().setFromQuaternion(q0, 'YXZ'), q1 = new T.Quaternion().setFromEuler(new T.Euler(0, e.y, 0)), y0 = t.o.position.y;
  for (let k = 0; k < 1;) { k = Math.min(1, k + await frame() * 4); t.o.position.y = y0 * (1 - k * k); t.o.quaternion.slerpQuaternions(q0, q1, k); }
  t.carry = undefined; t.o.updateMatrixWorld(true); t.box = boxOf(t.o); t.solid = true; await p;
}
// ---- hands on the glass, or keys and mouse
const key = {}, touch = {}; let yaw = 0, pitch = .2, stick = null;
addEventListener('keydown', e => { if (e.target.closest && e.target.closest('input,dialog')) return; key[e.key.toLowerCase()] = 1; if (e.key.toLowerCase() === 'e' && !e.repeat) use(); }); addEventListener('keyup', e => key[e.key.toLowerCase()] = 0); addEventListener('blur', () => { for (const k in key) key[k] = 0; });
const c = $('c'); let tap = null; c.addEventListener('pointerdown', e => { tap = { x: e.clientX, y: e.clientY, t: performance.now() }; }); c.addEventListener('pointerup', e => { if (tap && behind && performance.now() - tap.t < 350 && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) < 10) ui.tapped(e.clientX, e.clientY); tap = null; });
c.addEventListener('pointerdown', e => { try { c.setPointerCapture(e.pointerId); } catch { } const left = e.pointerType !== 'mouse' && e.clientX < innerWidth / 2; touch[e.pointerId] = { x: e.clientX, y: e.clientY, left }; if (left) stick = { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 }; });
c.addEventListener('pointermove', e => { const t = touch[e.pointerId]; if (!t) return; if (stick && stick.id === e.pointerId) { stick.dx = e.clientX - stick.x; stick.dy = e.clientY - stick.y; } else if (!t.left) { yaw -= (e.clientX - t.x) * .006; pitch = Math.max(-.15, Math.min(1, pitch + (e.clientY - t.y) * .005)); } t.x = e.clientX; t.y = e.clientY; });
for (const n of ['pointerup', 'pointercancel']) c.addEventListener(n, e => { delete touch[e.pointerId]; if (stick && stick.id === e.pointerId) stick = null; });
$('use').addEventListener('click', use);
const size = () => { gl.setPixelRatio(Math.min(devicePixelRatio, 2)); gl.setSize(innerWidth, innerHeight, false); cam.aspect = innerWidth / innerHeight; cam.fov = cam.aspect < 1 ? 68 : 55; cam.updateProjectionMatrix(); }; addEventListener('resize', size); size();

const ray = new T.Raycaster();
function view() {
  const eye = me.o.position.clone().add(V(.36 * lens, 1.45, 0)), way = V(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)); lens += ((behind ? 1 : 0) - lens) * .08; let d = 3.2 + 1.9 * lens; ray.set(eye, way); ray.far = d; const h = room && !behind && ray.intersectObject(room, true)[0]; if (h) d = Math.max(.35, h.distance - .2);
  if (own) { cam.position.copy(own[0]); cam.quaternion.copy(own[1]); return; }
  cam.position.copy(eye).addScaledVector(way, d); cam.lookAt(eye);
  if (glide) { const k = glide.t * glide.t * (3 - 2 * glide.t); cam.position.lerpVectors(glide.from, cam.position.clone(), k); cam.quaternion.slerpQuaternions(glide.q, cam.quaternion.clone(), k); if (glide.t >= 1) glide = null; }
}
function drive(dt) {
  let x = (key.d || key.arrowright ? 1 : 0) - (key.a || key.arrowleft ? 1 : 0), y = (key.w || key.arrowup ? 1 : 0) - (key.s || key.arrowdown ? 1 : 0), run = !!key.shift;
  if (stick) { const k = Math.hypot(stick.dx, stick.dy) / 55; if (k > .15) { const m = Math.min(1, k) / k / 55; x = stick.dx * m; y = -stick.dy * m; run = k > 1.5; } }
  const w = V(-x * Math.cos(yaw) + y * Math.sin(yaw), 0, x * Math.sin(yaw) + y * Math.cos(yaw)).clampLength(0, 1); if (me.one && me.loose && w.length() > .2) me.stop(); if (!me.busy) me.step(w, run, dt);
}
let last = 0;
function loop(ms) {
  const dt = Math.min(.05, (ms - last) / 1000 || .016); last = ms; tick(dt); view(); gl.render(scene, cam); requestAnimationFrame(loop);
}
function tick(dt) {
  now += dt; for (const r of framers.splice(0)) r(dt); for (let i = timers.length; i--;) if ((timers[i].s -= dt) <= 0) timers.splice(i, 1)[0].r();
  if (glide) glide.t = Math.min(1, glide.t + dt / .9); drive(dt); partyTick(); me.tick(dt); for (const t of things) t.person && t.person.tick(dt); buy.tick(dt); if (held && held.carry !== undefined) { me.o.updateMatrixWorld(true); carry(held, dt); }
  near = me.busy ? null : held || nearest(); const b = $('use'), label = !near ? '' : held ? 'Put down' : ({ pick_up: 'Pick up', sit: 'Sit', talk: 'Talk to ' + near.item.name, look: 'Look', music: 'Radio', browse: 'Computer' })[near.item.actions[0]] || near.item.name; b.hidden = !label; if (label && b.textContent !== label) b.textContent = label;
  if (now > sayTill) $('say').style.opacity = 0; const k = stick || { x: 84, y: innerHeight - (behind ? 136 : 96), dx: 0, dy: 0 }, l = Math.hypot(k.dx, k.dy) || 1, m = Math.min(1, 50 / l);
  $('ring').style.cssText = `left:${k.x}px;top:${k.y}px`; $('knob').style.cssText = `left:${k.x + k.dx * m}px;top:${k.y + k.dy * m}px`;
}
(async () => {
  say('Loading the room…'); const load = new GLTFLoader(), kit = Object.fromEntries(assets.map(a => [a.id, a]));
  for (const i of items) {
    const g = await load.parseAsync(Uint8Array.from(atob(models[i.asset]), c => c.charCodeAt(0)).buffer, ''), o = g.scene;
    o.position.set(-i.x, i.y, i.z); o.rotation.y = -i.turn * Math.PI / 180; // Unity counts x the other way
    o.traverse(m => { if (m.isMesh) { m.castShadow = i.kind !== 'environment'; m.receiveShadow = true; m.frustumCulled = !m.isSkinnedMesh; } }); scene.add(o); o.updateMatrixWorld(true);
    if (i.kind === 'environment') { room = o; walls.push(...wallsOf(o)); continue; }
    if (i.kind === 'character') { const p = new Person(o, g.animations, kit[i.asset], i); if (i.player) { me = p; mine = i; yaw = o.rotation.y; } else things.push({ item: i, o, person: p }); } else things.push({ item: i, o, box: boxOf(o), solid: true });
  }
  { const all = [me, ...things.map(t => t.person).filter(Boolean)], pool = {}; for (const p of all) for (const n in p.clips) pool[n] = pool[n] || [p.clips[n], p.hip]; for (const p of all) for (const n in pool) if (!p.clips[n]) { const c = pool[n][0].clone(), [x, z] = pool[n][0].go; p.add(c, p.hip / pool[n][1]); p.clips[n].go = [x, z]; } }
  say('Left thumb walks, right thumb looks around. Or use W A S D, the mouse and E.'); window.PLAY = { buy, cam, get me() { return me; }, get music() { return music; }, get behind() { return behind; }, screenOn, screenOff, be, party, ui, hear: ui.hear, things, use, tick, view, shoot: (a, b) => { if (!a) return void (own = null); const c = cam.clone(); c.position.copy(a); c.lookAt(b); own = [a, c.quaternion.clone()]; }, walls, held: () => held, near: () => near, stick: s => stick = s }; requestAnimationFrame(loop);
})().catch(e => say('The room could not load: ' + e.message));
function wallsOf(o) { // each upright face at body height, seen from above, is a line to stay away from
  const out = {}; o.traverse(m => { if (!m.isMesh) return; const p = m.geometry.attributes.position, ix = m.geometry.index, at = i => V().fromBufferAttribute(p, ix.getX(i)).applyMatrix4(m.matrixWorld);
    for (let i = 0; i < ix.count; i += 3) { const t = [at(i), at(i + 1), at(i + 2)], n = t[1].clone().sub(t[0]).cross(t[2].clone().sub(t[0])).normalize(), y = t.map(v => v.y); if (Math.abs(n.y) > .3 || Math.max(...y) < .3 || Math.min(...y) > 1.6) continue;
      const [a, b] = [[t[0], t[1]], [t[1], t[2]], [t[2], t[0]]].sort((c, d) => Math.hypot(d[0].x - d[1].x, d[0].z - d[1].z) - Math.hypot(c[0].x - c[1].x, c[0].z - c[1].z))[0]; out[[a.x, a.z, b.x, b.z].map(v => v.toFixed(2)).join()] = [a.x, a.z, b.x, b.z]; } }); return Object.values(out);
}
