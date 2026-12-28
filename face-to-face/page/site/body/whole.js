// The whole person on the page: any face in the cast gets a body that stands, moves, acts, and copies you.
(() => {
  const X = window.SNAPX; if (!X || !window.Pup || !window.BODYSET) return; const $ = (t, o = {}) => Object.assign(document.createElement(t), o), pic = src => new Promise((r, j) => { const i = new Image; i.onload = () => r(i); i.onerror = () => j(Error('picture')); i.src = src; });
  const at = new URL('.', document.currentScript.src).href, c = $('canvas', { id: 'pup' }), main = document.getElementById('c'); main.after(c);
  let on = false, fit = null, last = null, O, H, me = null;
  const MV = Pup.MOVES, WORDS = { wave: /^(wave|say (hi|hello|bye)|greet)/, 'wave both hands': /both hands|two hands/, clap: /clap|applau/, shrug: /shrug/, point: /point/, 'cross arms': /(cross|fold).*arm/, 'hand on heart': /heart|touched/, 'think it over': /think|ponder/, bow: /\bbow\b|curtsy/, stretch: /stretch/, flex: /flex|muscle/, facepalm: /face ?palm/, 'hold up a hand': /\bstop\b|halt|hold up|high.?five/, 'jump for joy': /jump|celebrat|cheer|hop/, dance: /^danc|groove|boogie|little dance/, 'dance big': /dance (big|hard|wild|again|more|crazy)|hip.?hop|party/, twist: /twist/, 'march on the spot': /march|walk|run\b|jog/, squat: /squat|crouch|sit down|duck/, 'star jumps': /star jump|jumping jack|exercise|work ?out/, kick: /kick/, 'hands on hips': /hips/, 'hands up': /hands up|hands in the air|surrender|raise .*(hands|arms)/, disco: /disco|saturday/, 'turn side to side': /turn|spin|twirl/ };
  /** the body nearest in colouring, build and sex to this face */
  const choose = f => { const p = X.cast.find(q => q.id === f.a) || {}, src = X.cast.find(q => q.id === p.of) || p, t = (window.TONES || {})[src.id] || 3, w = (f.sh && f.sh.weight || 0) + (Whole.weight || 0), b = w > .22 ? 'big' : w < -.12 ? 'slim' : 'avg'; return Object.entries(BODYSET).map(([id, d]) => [Math.abs(d.t - (t || 3)) * 1.4 + (d.sx === src.sx ? 0 : 50) + (d.b === b ? 0 : 1) + Math.abs(d.age - (src.age || 35)) / 40 + ((src.id || '').charCodeAt(3) + id.length + d.n) % 5 * .12, id]).sort((a, b) => a[0] - b[0])[0][1]; };
  const load = async id => { const d = BODYSET[id], [img, mask] = await Promise.all([pic(at + 'b/' + id + '.jpg'), pic(at + 'b/' + id + 'm.webp')]); return { img, mask, w: d.w, h: d.h, J: Pup.from33(d.P.map(([x, y]) => ({ x, y }))) }; };
  const REST = () => ({ t: 0, shutL: 0, shutR: 0, wide: 0, low: 0, br: 0, ba: 0, mc: .2, smirk: 0, open: 0, pucker: 0, spread: 0, up: 0, dn: 0, tuck: 0, brow1: 0, puffc: 0, scr: 0, jawx: 0, zoom: 0, shrug: 0, tx: 0, tip: 0, tongue: 0, press: 0, yaw: 0, pitch: 0, roll: 0, ty: 0, breath: 0, gx: 0, gy: 0, pup: .35, fl: 0, tear: 0, warm: 0, li: 0 });
  /** plain shirt colour, when there's no photo of the clothes */
  const tint = (hex, b) => { const m = /^#?(..)(..)(..)$/.exec(hex); if (!m || !b) return null; const n = 8, img = new ImageData(n, n), info = new ImageData(n, n); for (let i = 0; i < n * n * 4; i += 4) { for (let k = 0; k < 3; k++) img.data[i + k] = parseInt(m[k + 1], 16); info.data[i] = info.data[i + 3] = 255; } const k = n / b.h, J = {}; for (const q in b.J) J[q] = q === 'see' ? b.J[q] : q === 'nose' ? b.J[q].map(v => v * k) : b.J[q].map(p => p.map(v => v * k)); return { img, info, J, w: n, h: n, skinY: .5, short: true }; };
  /** one person as a moving whole: the same class for you on the page and for everyone in a room */
  class Actor {
    constructor(c, o = {}) { this.c = c; this.o = o; this.moves = []; this.sm = 0; this.pu = Pup.Puppet(c, { clear: o.clear }); this.hc = $('canvas', { className: 'puphead' }); document.body.append(this.hc); this.hv = View(this.hc); if (!this.pu || !this.hv) throw Error('gl'); this.phase = Math.random() * 50; }
    clear(y) { this.o.clear = y; this.pu.clear(y); }
    go(n) { if (!MV[n]) return false; if (this.moves.length < 6) this.moves.push(n); return true; }
    /** act out a list of steps, objects and all */
    do(steps, o) { this.moves = []; this.cur = null; this.job = new Work.Job(steps, o); this.from = this.base; this.at = performance.now() / 1000; } stop() { if (this.job) { const j = this.job; this.job = null; this.from = this.base; this.at = performance.now() / 1000; j.o.end && !j.over && j.o.end(); } }
    work(t) { const j = this.job, p = j.at(t); if (j.fresh) { j.fresh = false; this.from = this.base; this.at = t; } if (j.over && this.job === j) this.job = null; return p; }
    has(n) { return !!MV[n]; } get busy() { return !!this.job || !!this.cur || this.moves.length > 0; }
    async set(f, fit) {
      const k = JSON.stringify([f.a, f.parts, f.sh, f.col, f.flip]) + (fit ? fit.id : ''); if (k === this.key) return; const mine = this.tok = (this.tok || 0) + 1; this.key = k;
      try { H = H || await import(at + 'head.mjs'); const id = choose(f), p = await PEOPLE.load(f.a) || X.cast.find(q => q.id === f.a); const [b, h] = await Promise.all([id === this.bid ? null : load(id), H.headOf(f, X.cast.find(q => q.id === f.a) || p, MASKS[f.a])]); if (mine !== this.tok || this.dead) return; await this.hv.set({ ...f }); if (mine !== this.tok || this.dead) return;
        if (b) { this.pu.body(b); this.bid = id; } this.pu.dress(fit || (f.col && f.col.cloth ? tint(f.col.cloth, this.pu.shape) : null)); this.hc.style.width = h.W / 2 + 'px'; this.hc.style.height = h.H / 2 + 'px'; this.raw = h.raw; this.hv.draw({ ...REST(), raw: h.raw }); this.pu.head({ canvas: this.hc, ...h }); } catch (e) { this.key = ''; throw e; }
    }
    /** q: the face now; o: {live: bones from a camera, foot, zoom} */
    frame(q, o = {}) {
      if (!this.pu.ready || !this.raw) return; const t = performance.now() / 1000, live = o.live, L = live ? 1 : 0; let p; if (L !== this.was) { this.from = this.base; this.at = t; this.was = L; }
      if (this.cur && (t - this.cur.t > MV[this.cur.n][0] || live)) { this.cur = null; this.from = this.base; this.at = t; } if (!this.cur && this.moves.length && !live) { this.cur = { n: this.moves.shift(), t }; this.from = this.base; this.at = t; }
      this.sm += ((q.talk || 0) - this.sm) * .06; const s = t + this.phase; p = live || (o.walking && !this.cur ? MV['march on the spot'][1](t) : null) || (this.job && !live ? this.work(t) : null) || (this.cur ? MV[this.cur.n][1](t - this.cur.t) : this.dancing ? MV['dance big'][1](t) : Pup.lerpQ(Pup.idle(s), Pup.talk(s), Math.min(1, this.sm * 1.2)));
      if (this.from && t - this.at < .38) { const k = (t - this.at) / .38; const had = p.props, z = p.zoomed; p = Pup.lerpQ(this.from, p, k * k * (3 - 2 * k)); p.props = had; p.zoomed = z; } this.base = p; if (p.zoomed && !live) this.far = (this.far || 1) + (p.zoomed - (this.far || 1)) * .08; else this.far = (this.far || 1) + (1 - (this.far || 1)) * .08;
      this.hv.draw({ ...q, raw: this.raw, zoom: 0, tx: 0, ty: 0, shrug: 0, breath: 0, roll: 0 }); this.pu.draw({ ...p, nk: [p.nk[0] + q.roll * -.25 * (live ? 0 : 1), p.nk[1]], roll: (p.roll || 0) + (live ? 0 : q.roll), foot: o.foot || 0, zoom: (o.zoom || 1) * (o.near ? 1 : this.far || 1) });
    }
    free() { this.dead = true; for (const c of [this.c, this.hc]) { const g = c.getContext('webgl2'), x = g && g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); } this.hc.remove(); }
  }
  const place = async n => { let u = at + 'r/' + n + '.jpg'; if (n === 'house') { u = null; try { u = localStorage.getItem('houseplace'); } catch { } if (!u) return place('park'); } me.pu.room(await pic(u)); Whole.room = n; try { localStorage.setItem('place', n); } catch { } };
  const sync = async () => { const f = X.form(); if (!f) return; if (!me) { me = new Actor(c); let r = 'park'; try { r = localStorage.getItem('place') || r; } catch { } await place(r); } return me.set(f, fit && fit.of === f.a ? fit : null); };
  const btn = document.getElementById('whole'), show = () => { btn.hidden = false; btn.textContent = on ? 'Close-up' : 'Whole body'; };
  const open = async () => { if (on) return true; X.note('Getting up…'); try { await sync(); on = Whole.on = true; document.body.classList.add('pup'); X.note(''); show(); return true; } catch (e) { console.log('whole', e.message); X.note('I couldn’t load my whole body just now. Check your connection and try again.'); return false; } };
  const close = () => { on = Whole.on = false; if (me) { me.moves = []; me.cur = null; } document.body.classList.remove('pup'); show(); };
  const Hs = () => !!(window.House && House.on);
  let n_ = 1; const go = n => me && me.go(n);
  /** called for every picture of the page, in place of the close-up */
  const frame = q => { if (!(n_++ % 24)) Whole.sync(); const m = window.Act && Act.live(); if (me) me.frame(q, { live: m && m.bones && performance.now() - m.bonesAt < 900 ? m.bones : null, foot: Hs() ? 0 : document.body.classList.contains('bare') ? 0 : .2, zoom: Hs() ? .8 : 1, near: Hs(), walking: Hs() && House.walking }); if (Hs()) House.paint(); };
  const Whole = window.Whole = {
    on: false, open, close, toggle: () => on ? close() : open(), frame, sync: () => on ? sync().catch(() => { }) : null, go, place, places: ['park', 'lounge', 'club', 'beach', 'rooftop'], MOVE: Object.fromEntries(Object.keys(WORDS).map(n => [n, [n, WORDS[n]]])), Actor, get busy() { return !!me && me.busy; }, get me() { return me; },
    /** act out a whole job from plain words. How many steps, or 0 when there's nothing to act */
    async perform(text, o = {}) { if (!window.Work) return 0; const M = window.Mind, app = !!window.AND, ask = M && M.ready() ? t => M.ask('Follow the request exactly. Answer with only the JSON.', [{ role: 'user', content: t }], { max: 8000 }) : app ? null : async t => { const s = await claude.use('sample'); return (await s(t, { modelTier: 'default', cache: false })).text; }; const q = Work.quick(text); if (!q && ask) X.note('Working out how…'); const steps = await Work.plan(text, ask); if (!steps.length) return 0; if (!await open()) return 0; Whole.job(steps, o); return steps.length; },
    job(steps, o = {}) { if (!me) return; const n = steps.length; me.do(steps, { ...o, step: (s, i) => { if (!o.quiet && s.say) X.note((n > 1 ? `${i + 1} of ${n}: ` : '') + s.say); o.step && o.step(s, i); }, end: () => { if (!o.quiet) X.note(''); o.end && o.end(); } }); }, stop() { if (me) me.stop(); },
    /** words in double brackets, from Claude or the Action tab. true: done, null: not mine */
    mark(k) { if (/^(whole body|stand( up)?|get up|full body)$/.test(k)) { open(); return true; } if (/^(close-?up|face only)$/.test(k)) { close(); return true; } if (!MV[k]) return null; if (!on) { if (X.ACT[k] && k === 'shrug') return null; open().then(y => y && go(k)); return true; } return go(k); },
    text: () => `\n- They can see your whole body${on ? ' right now' : ''}. Body movements, each in its own mark: ${Object.keys(MV).map(k => '[[' + k + ']]').join(' ')}. [[whole body]] stands you up, [[close-up]] brings back your face. When they ask you to move, do it with the closest of these, several in a row for a routine.${window.Work ? ' For anything done with things, from hammering a nail to baking a cake, building a shed or playing guitar, use [[act out: plain words for the whole job]] once: the objects appear in your hands and you act out every step in order, so keep what you say short.' : ' If none is close, say so and offer the nearest.'}`,
    /** this phone's own outfit, for your avatar in a room */
    outfit: v => fit && me && X.form() && (fit.of === X.form().a) ? fit : null,
    /** a picture of the house you built, to stand in front of */
    async house(cv) { const u = cv.toDataURL('image/jpeg', .82); try { localStorage.setItem('houseplace', u); localStorage.setItem('place', 'house'); } catch { } if (me) me.pu.room(await pic(u)); Whole.room = 'house'; },
    rewear(of) { if (fit) fit.of = of; },
    /** a photo of someone: their outfit goes on this character. false when there isn't enough of them in the picture */
    async wear(src, of) { try { O = O || await import(at + 'outfit.mjs'); const o = await O.outfit(src); if (!o) return false; fit = o; fit.of = of; fit.id = ++n_; return true; } catch (e) { console.log('outfit', e.message); return false; } }
  };
  show(); btn.onclick = async () => { btn.disabled = true; try { if (on) close(); else await open(); } finally { btn.disabled = false; } };
})();
