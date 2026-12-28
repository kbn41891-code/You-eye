// Live: your character as a filter. The camera is read on this device and only moves the character; the picture never leaves it.
// In a room the others get your voice and your character's movements, in step with each other.
(() => {
  const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), KEYS = ['shutL', 'shutR', 'wide', 'low', 'br', 'ba', 'mc', 'smirk', 'open', 'pucker', 'spread', 'up', 'dn', 'tuck', 'puffc', 'scr', 'jawx', 'press', 'yaw', 'pitch', 'roll', 'gx', 'gy', 'talk'], N = KEYS.length, RATE = 16000, FR = 320, LAG = .24;
  const base = new URL('.', document.currentScript.src).href;

  // ---- the face: 52 movement scores from the camera, turned into the character's muscles
  let R; const reader = async () => R = R || (async () => {
    const { FilesetResolver, FaceLandmarker } = await import(base + '../snap/vision_bundle.mjs'), f = await FilesetResolver.forVisionTasks(base + '../snap');
    const mk = delegate => FaceLandmarker.createFromOptions(f, { baseOptions: { modelAssetPath: base + '../snap/face.task', delegate }, runningMode: 'VIDEO', numFaces: 1, outputFaceBlendshapes: true, outputFacialTransformationMatrixes: true });
    try { if (Live.cpu) throw 0; return await mk('GPU'); } catch { return mk('CPU'); }
  })().catch(e => { R = null; throw e; });
  /** scores and head matrix -> the character's face, as the others see it (not mirrored) */
  const face = (b, m, rest) => {
    const v = k => Math.max(0, (b[k] || 0) - (rest ? Math.min(rest[k] || 0, .5) * .85 : 0)), e = k => b[k] || 0, p = {};
    p.shutL = cl((e('eyeBlinkRight') - .28) / .42); p.shutR = cl((e('eyeBlinkLeft') - .28) / .42); // the person's right eye is on the left of the picture
    p.wide = cl((v('eyeWideLeft') + v('eyeWideRight')) * 1.1); p.low = cl((v('eyeSquintLeft') + v('eyeSquintRight')) * .55);
    const up = (v('browOuterUpLeft') + v('browOuterUpRight')) / 2, dn = (v('browDownLeft') + v('browDownRight')) / 2, inn = v('browInnerUp'); p.br = cl(up * 1.2 + inn * .5 - dn * 1.3, -1, 1.2); p.ba = cl(Math.max(0, inn - up * .7) * 1.2 - dn * 1.1, -1, 1);
    const sl = v('mouthSmileLeft'), sr = v('mouthSmileRight'), fr = (v('mouthFrownLeft') + v('mouthFrownRight')) / 2; p.mc = cl((sl + sr) * .62 - fr * 1.3, -1, 1.15); p.smirk = cl((sl - sr) * 1.1, -1, 1);
    const j = v('jawOpen'), shut = v('mouthClose'); p.open = cl((j - shut * .9) * 1.25, 0, 1.1); p.pucker = cl(v('mouthPucker') * .95 + v('mouthFunnel') * .9, 0, 1.25); p.spread = cl((v('mouthStretchLeft') + v('mouthStretchRight')) * .9 + (sl + sr) * .18);
    p.up = cl((v('mouthUpperUpLeft') + v('mouthUpperUpRight')) * .75); p.dn = cl((v('mouthLowerDownLeft') + v('mouthLowerDownRight')) * .75); p.tuck = cl(v('mouthRollLower') * 1.3); p.press = cl((v('mouthPressLeft') + v('mouthPressRight')) * .5 + v('mouthRollUpper') * .8 + shut * 1.2) * (1 - cl(p.open * 4));
    p.puffc = cl(v('cheekPuff') * 1.5); p.scr = cl((v('noseSneerLeft') + v('noseSneerRight')) * .8); p.jawx = cl((v('jawLeft') - v('jawRight')) * 1.4, -1, 1);
    p.gx = cl((e('eyeLookOutLeft') + e('eyeLookInRight') - e('eyeLookInLeft') - e('eyeLookOutRight')) * .5, -1, 1); p.gy = cl((e('eyeLookDownLeft') + e('eyeLookDownRight') - e('eyeLookUpLeft') - e('eyeLookUpRight')) * .45, -1, 1);
    if (m) { p.yaw = cl(Math.atan2(m[8], m[10]) * .8, -.5, .5); p.pitch = cl(Math.asin(cl(-m[9], -1, 1)) * -.8 + .02, -.4, .4); p.roll = cl(Math.atan2(m[1], m[5]) * -.85, -.4, .4); } else p.yaw = p.pitch = p.roll = 0;
    p.talk = cl(p.open * 3); return p;
  };
  const mirror = p => ({ ...p, shutL: p.shutR, shutR: p.shutL, smirk: -p.smirk, jawx: -p.jawx, yaw: -p.yaw, roll: -p.roll, gx: -p.gx });

  // ---- the voice: lips from sound alone, for when the camera is off or can't see you
  const heard = (an, buf, s) => {
    an.getFloatFrequencyData(buf); const hz = an.context.sampleRate / 2 / buf.length, band = (a, b) => { let t = 0; const i0 = Math.max(1, a / hz | 0), i1 = Math.min(buf.length - 1, b / hz | 0); for (let i = i0; i <= i1; i++) t += 10 ** (buf[i] / 10); return t + 1e-12; };
    const f1 = band(180, 450), a = band(450, 1000), f2 = band(1100, 2800), hiss = band(3800, 7600), all = f1 + a + f2 + hiss, db = 10 * Math.log10(all); s.floor = Math.min((s.floor ?? db) + .04, db); s.top = Math.max((s.top ?? db) - .03, db, s.floor + 18);
    const on = cl((db - s.floor - 8) / Math.max(10, s.top - s.floor - 12)), h = cl((hiss / all - .35) * 2.6), open = on * (1 - h) * cl(.16 + a / (f1 + a) * .95), front = cl((f2 / (f1 + a + f2) - .10) * 3), round = cl((.09 - f2 / (f1 + a + f2)) * 11) * on;
    return { on, open: open * .85, spread: on * (front * .75 + h * .5), pucker: round * .8 * (1 - h), up: on * .25 * front, dn: on * (.25 * open + .55 * h), press: on < .06 ? .12 : 0, talk: on > .1 ? 1 : 0 };
  };

  // ---- packets: one every 120 ms, holding the sound and the movements of that same moment
  const ulaw = f => { let x = cl(f, -1, 1) * 32635 | 0; const s = x < 0 ? 128 : 0; x = Math.min(32635, Math.abs(x)) + 132; let e = 7; for (let m = 16384; !(x & m) && e > 0; m >>= 1) e--; return ~(s | e << 4 | x >> e + 3 & 15) & 255; }, line = u => { u = ~u & 255; const e = u >> 4 & 7, x = ((u & 15) << 3) + 132 << e; return (u & 128 ? 132 - x : x - 132) / 32768; };
  const pack = (t, codec, poses, sounds, bones = []) => { const n = 1 + bones.length * 31 + sounds.reduce((s, a) => s + 2 + a.length, 0), o = new Uint8Array(8 + poses.length * (N + 1) + n), d = new DataView(o.buffer); o[0] = 2; o[1] = codec; d.setUint32(2, t >>> 0); o[6] = poses.length; o[7] = sounds.length; let i = 8; for (const q of poses) { o[i++] = cl(q.at - t, 0, 255); for (const k of KEYS) d.setInt8(i++, Math.round(cl((q.p[k] || 0) / 1.3, -1, 1) * 127)); } for (const a of sounds) { d.setUint16(i, a.length); o.set(a, i + 2); i += 2 + a.length; } o[i++] = bones.length; for (const b of bones) { o[i++] = cl(b.at - t, 0, 255); o.set(new Uint8Array(b.b.buffer), i); i += 30; } return o; };
  const unpack = u => { const d = new DataView(u.buffer, u.byteOffset, u.byteLength); if (u[0] !== 2 || u.length < 9) return null; const t = d.getUint32(2), r = { t, codec: u[1], poses: [], sounds: [], bones: [] }; let i = 8; for (let n = u[6]; n--;) { if (i + 1 + N > u.length) return null; const p = {}, at = t + u[i++]; for (const k of KEYS) p[k] = d.getInt8(i++) / 127 * 1.3; r.poses.push({ at, p }); } for (let n = u[7]; n--;) { if (i + 2 > u.length) return null; const l = d.getUint16(i); if (i + 2 + l > u.length) return null; r.sounds.push(u.slice(i + 2, i + 2 + l)); i += 2 + l; } for (let n = u[i++] || 0; n--;) { if (i + 31 > u.length) return null; r.bones.push({ at: t + u[i], b: new Int8Array(u.slice(i + 1, i + 31).buffer) }); i += 31; } return r; };
  const between = (list, now) => { while (list.length > 2 && list[1].at <= now) list.shift(); const a = list[0], b = list[1]; if (!a) return null; if (!b || now <= a.at) return a.p; const k = cl((now - a.at) / Math.max(1, b.at - a.at)), o = {}; for (const q of KEYS) o[q] = (a.p[q] || 0) + ((b.p[q] || 0) - (a.p[q] || 0)) * k; return o; };

  const OPUS = { codec: 'opus', sampleRate: RATE, numberOfChannels: 1 }; let opus; const canOpus = async () => opus ?? (opus = !Live.plain && !!window.AudioEncoder && !!window.AudioDecoder && await AudioEncoder.isConfigSupported({ ...OPUS, bitrate: 24000 }).then(r => r.supported, () => false));

  /** You, live. `send` gets each packet; without it the character only mirrors you. */
  class Me {
    constructor(o = {}) { this.o = o; this.list = []; this.now_ = null; this.poses = []; this.sounds = []; this.hear = {}; }
    async start() {
      const gum = c => navigator.mediaDevices.getUserMedia(c); if (!navigator.mediaDevices?.getUserMedia) throw Object.assign(Error('none'), { name: 'NotAllowedError' });
      if (this.o.voice !== false) this.mic = await gum({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
      if (this.dead) return this.stop();
      if (this.mic) await this.sound();
      if (this.o.camera !== false) try { this.cam = await gum({ video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } } }); } catch (e) { this.nocam = e.name; if (!this.mic) throw e; }
      if (this.dead) return this.stop();
      if (this.cam) { const v = this.v = document.createElement('video'); v.muted = v.playsInline = true; v.srcObject = this.cam; await v.play(); this.seeing = this.see().catch(e => { console.log('live face', e.message); this.nocam = 'reader'; }); }
      this.on = true; const t = () => { if (!this.on) return; this.raf = requestAnimationFrame(t); this.step(); }; t(); return this;
    }
    /** where your body is: every other look, once the whole person is showing */
    async body(v, now) {
      if (!window.Pup || !(this.o.body || window.Whole && Whole.on)) return; if (!this.pl) { if (!this.pw) this.pw = import(base + '../body/outfit.mjs').then(m => m.poseVideo()).then(p => { this.pl = p; }, e => { console.log('live body', e.message); this.pw = 1; }); return; }
      const r = this.pl.detectForVideo(v, now), P = r.landmarks[0], W3 = r.worldLandmarks[0]; if (!P) return; this.P = P; this.st_ = this.st_ || new Pup.Steady; this.bones = this.st_.push(Pup.bones(W3, P, true), now); this.bonesAt = performance.now(); this.bframes = (this.bframes || 0) + 1;
    }
    /** a face far from the camera is looked at through a closer window */
    zoom(v) { const P = this.P, w = v.videoWidth, h = v.videoHeight; if (!P || !this.bones || performance.now() - this.bonesAt > 700) return v; const e = Math.hypot((P[7].x - P[8].x) * w, (P[7].y - P[8].y) * h), s = Math.max(e * 2.6, 60); if (s > Math.min(w, h) * .62) return v; const c = this.zc || (this.zc = Object.assign(document.createElement('canvas'), { width: 288, height: 288 })), g = c.getContext('2d'); g.fillStyle = '#777'; g.fillRect(0, 0, 288, 288); const x = P[0].x * w - s / 2, y = P[0].y * h - s * .55, k = 288 / s; g.drawImage(v, -x * k, -y * k, w * k, h * k); return c; }
    async see() {
      const L = await reader(), v = this.v; let last = -1, n = 0; const rest = {};
      const go = async () => { this.lt = performance.now(); if (!this.on && this.dead) return; const now = performance.now(); if (v.readyState >= 2 && v.currentTime !== last) { last = v.currentTime; if ((this.turn = !this.turn)) await this.body(v, now); const r = L.detectForVideo(this.zoom(v), Math.max(performance.now(), (this.lt || 0) + 1)), c = r.faceBlendshapes && r.faceBlendshapes[0]; if (c) { const b = {}; for (const q of c.categories) b[q.categoryName] = q.score; if (n < 14) { for (const k in b) rest[k] = ((rest[k] || 0) * n + b[k]) / (n + 1); n++; } this.pose = face(b, r.facialTransformationMatrixes[0] && r.facialTransformationMatrixes[0].data, rest); this.seen = now; this.frames = (this.frames || 0) + 1; this.cost = (this.cost || 30) * .9 + (performance.now() - now) * .1; } } this.st = setTimeout(go, Math.max(12, Math.min(90, (this.cost || 30) * .8))); }; go();
    }
    async sound() {
      const c = this.ctx = new (window.AudioContext || webkitAudioContext)({ sampleRate: RATE }), src = c.createMediaStreamSource(this.mic), an = this.an = c.createAnalyser(); an.fftSize = 512; an.smoothingTimeConstant = .35; this.buf = new Float32Array(an.frequencyBinCount); src.connect(an); if (c.state !== 'running') c.resume(); if (!this.o.send) return;
      await c.audioWorklet.addModule(base + 'tap.js'); const w = this.tap = new AudioWorkletNode(c, 'tap', { numberOfOutputs: 1 }); src.connect(w); w.connect(c.destination); this.codec = await canOpus() ? 1 : 0; let k = 0; this.t0 = performance.now(); this.tk = 0;
      if (this.codec) { this.enc = new AudioEncoder({ output: q => { const u = new Uint8Array(q.byteLength); q.copyTo(u); this.push(u); }, error: e => { console.log('voice', e.message); this.codec = 0; } }); this.enc.configure({ ...OPUS, bitrate: 24000, opus: { frameDuration: 20000, application: 'voip' } }); }
      w.port.onmessage = e => { const f = e.data; if (this.hushed) f.fill(0); if (this.codec && this.enc.state === 'configured') { const a = new AudioData({ format: 'f32-planar', sampleRate: RATE, numberOfFrames: FR, numberOfChannels: 1, timestamp: k * 20000, data: f }); this.enc.encode(a); a.close(); } else { const u = new Uint8Array(FR); for (let i = 0; i < FR; i++) u[i] = ulaw(f[i]); this.push(u); } k++; };
    }
    push(u) { this.sounds.push(u); if (this.sounds.length < 6) return; const t = this.tk * 20, s = this.sounds; this.tk += 6; this.sounds = []; const p = this.poses.map(q => ({ at: q.at - this.t0, p: q.p })).filter(q => q.at >= t - 200); this.poses = []; this.o.send(pack(t, this.codec, p.map(q => ({ at: Math.max(t, q.at), p: q.p })).slice(-6), s, this.bones && performance.now() - this.bonesAt < 400 ? [{ at: t + 60, b: Pup.packB(Pup.flipB(this.bones)) }] : [])); }
    /** what the character does at this moment */
    step() {
      const now = performance.now(), fresh = this.pose && now - this.seen < 500; let p; if (this.an) this.sd = heard(this.an, this.buf, this.hear); const a = this.hushed ? null : this.sd;
      if (fresh) p = { ...this.pose }; else { const t = now / 1000; p = { br: a ? a.on * .12 : 0, mc: .15, yaw: .05 * Math.sin(t * .5), pitch: .03 * Math.sin(t * .8) + (a ? a.on * .02 : 0), roll: .02 * Math.sin(t * .37) }; if (now > (this.nb || 0)) { this.nb = now + 2200 + Math.random() * 3000; this.bl = now; } p.shutL = p.shutR = now - this.bl < 170 ? Math.sin((now - this.bl) / 170 * Math.PI) : 0; if (a) Object.assign(p, { open: a.open, spread: a.spread, pucker: a.pucker, up: a.up, dn: a.dn, press: a.press, talk: a.talk }); }
      const o = this.now_ || (this.now_ = {}), q = {}; for (const k of KEYS) { const f = /shut/.test(k) ? .85 : /open|pucker|spread|up|dn|tuck|press/.test(k) ? .6 : .32; o[k] = (o[k] || 0) + ((p[k] || 0) - (o[k] || 0)) * f; q[k] = o[k]; } this.out = q;
      if (this.o.send && now - (this.lp || 0) > 45) { this.lp = now; this.poses.push({ at: now, p: q }); if (this.poses.length > 40) this.poses.shift(); }
    }
    at() { return this.out ? mirror(this.out) : null; }
    stop() { this.dead = true; this.on = false; clearTimeout(this.st); cancelAnimationFrame(this.raf); for (const s of [this.mic, this.cam]) if (s) s.getTracks().forEach(t => t.stop()); if (this.enc && this.enc.state !== 'closed') this.enc.close(); if (this.ctx) this.ctx.close().catch(() => { }); if (this.v) this.v.srcObject = null; }
  }

  /** Somebody else, live: plays their voice and gives their character's face for the same moment. */
  let out; const player = () => { out = out || new (window.AudioContext || webkitAudioContext)(); if (out.state !== 'running') out.resume(); return out; };
  class Them {
    constructor(o = {}) { this.o = o; this.list = []; this.blist = []; this.end = 0; }
    take(u) {
      const m = unpack(u); if (!m) return; const c = player(), now = c.currentTime; this.last = performance.now();
      if (this.off === undefined || this.off + m.t / 1000 < now + .02 || this.off + m.t / 1000 > now + 1.5) { if (this.off !== undefined) this.lag = Math.min(.9, (this.lag || LAG) * 1.35); this.off = now + (this.lag || LAG) - m.t / 1000; this.list = []; } // first packet, or fell behind: line up again
      const lat = (c.outputLatency || c.baseLatency || 0) * 1000, at = t => performance.now() + (this.off + t / 1000 - c.currentTime) * 1000 + lat; for (const q of m.poses) this.list.push({ at: at(q.at), p: q.p }); for (const b of m.bones) this.blist.push({ at: at(b.at), b: Pup.unpackB(b.b) }); if (this.blist.length > 30) this.blist.splice(0, 10); if (this.list.length > 90) this.list.splice(0, 30); if (this.o.muted && this.o.muted()) return;
      if (m.codec === 1) { if (!this.dec || this.dec.state === 'closed') { this.dec = new AudioDecoder({ output: a => { const f = new Float32Array(a.numberOfFrames); a.copyTo(f, { planeIndex: 0, format: 'f32-planar' }); this.play(f, a.sampleRate, a.timestamp / 1e6); a.close(); }, error: e => console.log('hear', e.message) }); this.dec.configure(OPUS); } m.sounds.forEach((s, i) => this.dec.decode(new EncodedAudioChunk({ type: 'key', timestamp: (m.t + i * 20) * 1000, data: s }))); }
      else { const f = new Float32Array(m.sounds.reduce((s, a) => s + a.length, 0)); let i = 0; for (const s of m.sounds) for (const b of s) f[i++] = line(b); this.play(f, RATE, m.t / 1000); }
    }
    play(f, rate, t) { const c = player(), b = c.createBuffer(1, f.length, rate); b.copyToChannel(f, 0); const s = c.createBufferSource(); s.buffer = b; s.connect(this.gain || (this.gain = this.o.to || c.destination)); let at = this.off + t; if (at < c.currentTime - .02) { const d = c.currentTime + .08 - at; this.off += d; at += d; this.lag = Math.min(.9, (this.lag || LAG) * 1.35); this.late = (this.late || 0) + 1; for (const l of [this.list, this.blist]) for (const q of l) q.at += d * 1000; } s.start(Math.max(c.currentTime, at)); this.heard = (this.heard || 0) + f.length / rate; }
    at() { const n = performance.now(); return this.last && n - this.last < 1200 ? between(this.list, n) : null; }
    /** where their body is now, or null when they send none */
    body() { const l = this.blist, n = performance.now(); while (l.length > 2 && l[1].at <= n) l.shift(); const a = l[0], b = l[1]; if (!a || n - (b || a).at > 1200) return null; return b && n > a.at ? Pup.lerpQ(a.b, b.b, cl((n - a.at) / Math.max(1, b.at - a.at))) : a.b; }
    stop() { if (this.dec && this.dec.state !== 'closed') this.dec.close(); this.list = []; }
  }
  /** lay a live face over the character's usual drawing */
  const over = (q, p) => { const o = { ...q }; for (const k of KEYS) o[k] = p[k] || 0; o.brow1 = o.tongue = o.tip = o.fl = 0; return o; };
  const Live = window.Live = { Me, Them, over, mirror, pack, unpack, face, ulaw, line, KEYS, heard, reader, canOpus };
})();
