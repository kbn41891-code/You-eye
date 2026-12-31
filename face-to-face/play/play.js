// The 3D room inside the app. The room is its own page in a frame; this gives it the phone's music, voices, ear and a live browser to stand in front of.
(() => {
  const A = window.AND; if (!A) return; const X = () => window.APPX || {}, $ = i => document.getElementById(i), el = (t, p) => Object.assign(document.createElement(t), p);
  let box = null, frame = null, talking = 0, wasPlaying = false, webOpen = false; const hist = {}, VOICE = { Ana: 'Luna', You: 'Luna', Leo: 'Leo', Mia: 'Rosie', Sam: 'Miles' };
  const play = () => frame && frame.contentWindow && frame.contentWindow.PLAY, ui = () => play() && play().ui;
  document.head.append(el('style', { textContent: '#play{position:fixed;top:0;right:0;bottom:0;left:0;z-index:40;background:#2b2f36}#play[hidden]{display:none}#play iframe{position:absolute;top:0;left:0;width:100%;height:100%;border:0;background:transparent;color-scheme:normal}#play .x{position:absolute;left:12px;top:112px;min-height:44px;padding:0 16px;border:0;border-radius:22px;background:#1b1e23cc;color:#fff;font:600 16px system-ui,sans-serif}html.see,html.see body{background:transparent!important}html.see body>*:not(#play){visibility:hidden!important}html.see #play{background:transparent}html.see #play .x{display:none}' }));
  const see = on => { document.documentElement.classList.toggle('see', on); if (!on) document.documentElement.classList.remove('using'); };
  const asked = {}; let n_ = 0; const ask = f => new Promise((ok, no) => { const id = String(++n_), t = setTimeout(() => { delete asked[id]; no(Error('slow')); }, 8000); asked[id] = v => { clearTimeout(t); ok(v); }; f(id); });
  const live = typeof A.pageOpen === 'function' ? {
    open(u) { webOpen = true; see(true); A.pageOpen(u); }, close() { if (!webOpen) return; webOpen = false; see(false); A.pageDo('close'); }, back() { A.pageDo('back'); }, run: code => ask(id => A.pageRun(id, code)), grab: (x, y, w, h) => ask(id => A.pageGrab(id, x, y, w, h)).then(u => u || Promise.reject(Error('none'))), use(on) { document.documentElement.classList.toggle('using', on); A.pageDo(on ? 'use' : 'people'); }
  } : null;
  const HOST = window.PlayHost = {
    browser: live, paged() { }, shared() { },
    now() { const s = window.SONGNOW; if (!talking) wasPlaying = s && s.title && !webOpen ? !!s.playing : !!A.playing(); return { playing: wasPlaying, title: s && s.title || '', artist: s && s.artist || '' }; },
    music(k, q = '') { if (k === 'ask') return ui().music(); if (k === 'find') return A.find(q); if (k === 'video') return A.video(q); if (k === 'page') return A.page(q); if (k === 'toggle') k = HOST.now().playing ? 'pause' : 'play'; if (/^(next|back|play|pause)$/.test(k) && A.ctl && A.ctl(k, '') === 'ok') return; A.cmd(k); },
    words: t => APP.cmd(t),
    hearing: () => { const m = $('mic'); return !!m && m.getAttribute('aria-pressed') === 'true'; }, listen() { const m = $('mic'); if (m) m.click(); },
    async think(text, name) {
      const B = window.Brains; if (!(B ? B.ready(name) : window.Mind && Mind.ready())) return ''; const h = hist[name] = hist[name] || []; h.push({ role: 'user', content: text }); if (h.length > 16) h.splice(0, h.length - 16); while (h[0].role !== 'user') h.shift();
      const a = await (B ? B.ask : Mind.ask)((B ? B.style(name) + '\n\n' : '') + 'You are ' + name + ', a grown-up in a small 3D room with a radio, a crate, a stool and a computer. Answer in one or two short spoken sentences, with no markup.', h, { name }); const t = String(a || '').replace(/\[\[[^\]]*\]\]/g, '').trim(); if (t) h.push({ role: 'assistant', content: t }); else h.pop(); return t;
    },
    // The mouth follows the real sound: how loud each hundredth of a second is
    say(text, sex, name) {
      if (X().muted && X().muted() || !window.Kit || Kit.state === 'bad') return null; let env = null, t0 = 0, over = false; const x = X(), mine = ++say_; talking++; x.ears && x.ears(false); Kit.stop();
      const v = Kit.list.find(v => v.name === VOICE[name]) || Kit.list.find(v => v.sx === sex), done = (async () => { try { Kit.wake(); await Kit.start(); const m = await Kit.make(text, v, 1); if (mine !== say_ || !box || box.hidden) return; const n = 240, e = new Float32Array(Math.ceil(m.w.length / n)); let top = .01; for (let i = 0; i < e.length; i++) { let s = 0; for (let j = i * n; j < Math.min(m.w.length, i * n + n); j++) s += m.w[j] * m.w[j]; e[i] = Math.sqrt(s / n); if (e[i] > top) top = e[i]; } for (let i = 0; i < e.length; i++) e[i] /= top; await Kit.play(m, 1, at => { t0 = at; env = e; }); } catch (e) { console.log('voice ' + (e && e.message || e)); } finally { over = true; talking--; if (!talking) setTimeout(() => { if (!talking && x.ears) x.ears(true); }, 250); } })();
      return { done, level: () => over || !env ? 0 : env[Math.floor((performance.now() / 1000 - t0) * 100)] || 0 };
    },
    more: [['Change in a snap', () => { Play.close(); window.Snap && Snap.open(); }], ['Home builder', () => { Play.close(); window.House && House.menu(); }], ['Friends', () => { Play.close(); window.Social && Social.show(); }], ['Music and truck', () => { Play.close(); $('musb') && $('musb').click(); }], ['Leave the room', () => Play.close()]]
  };
  let say_ = 0;
  const shared = () => { const u = A.pageShared ? A.pageShared() : ''; if (!u) return; if (!window.Web) return Play.open().then(() => HOST.shared(u)); let n = 0; const i = setInterval(() => { if (!document.getElementById('send').disabled && !SNAPX.busy()) { clearInterval(i); Web.open(u); } else if (++n > 400) clearInterval(i); }, 200); };
  const Play = window.Play = {
    get on() { return !!box && !box.hidden; }, shared, got(id, v) { if (window.Web && Web.got(id, v)) return; const f = asked[id]; delete asked[id]; if (f) f(v); }, paged(p) { if (window.TV && TV.on) return TV.paged(p); if (window.Web && Web.on) Web.paged(p); else HOST.paged(p); },
    open() {
      if (window.TV) TV.close(); if (window.Web) Web.close(); if (!box) { box = el('div', { id: 'play' }); frame = el('iframe', { title: 'The room', src: 'play/index.html' }); const x = el('button', { type: 'button', className: 'x', textContent: 'Leave', onclick: () => Play.close() }); box.append(frame, x); document.body.append(box); }
      box.hidden = false; if (X().rest) X().rest(true); return new Promise((ok, no) => { let n = 0; const i = setInterval(() => { if (play()) { clearInterval(i); ok(); } else if (++n > 400) { clearInterval(i); no(Error('slow')); } }, 150); });
    },
    close() { if (!Play.on) return; say_++; window.Kit && Kit.stop(); if (ui()) { ui().using(false); ui().off(); } live && live.close(); box.hidden = true; if (X().rest) X().rest(false); },
    back() { if (window.Brains && Brains.back()) return true; if (window.Menu && Menu.back()) return true; if (window.TV && TV.back()) return true; if (window.Web && Web.back()) return true; if (!Play.on) return false; if (!(ui() && ui().back())) Play.close(); return true; },
    /** What was typed or said. true: the room took it */
    take(t) { if (window.TV && TV.take(t)) return true; if (!Play.on) { if (window.Web && Web.take(t)) return true; if (/^\s*(let'?s )?(open|go to|enter|show me) (the |our )?(3 ?d |three d )room\b/i.test(t)) { Play.open(); return true; } return false; } if (/\b(leave|close) (the )?room\b/i.test(t)) { Play.close(); return true; } if (ui()) ui().hear(t); return true; }
  };
  const b = el('button', { type: 'button', id: 'playb', textContent: '3D room', onclick: () => Play.open() }); ($('house') || $('whole') || $('top').lastChild).after(b); setTimeout(shared, 0);
})();
