/* Plays the tutorial: a voice, the words, and a finger that works the real app on a practice lot */
if (typeof document !== 'undefined') (() => {
  const $i = q => document.querySelector(q), lsg = k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, lss = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { } }, STOP = {}, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const menu = document.createElement('dialog'), card = document.createElement('section'), ring = document.createElement('div'), hand = document.createElement('div'); menu.id = 'tour-dlg'; card.id = 'tour'; card.hidden = true; card.setAttribute('aria-label', 'Tutorial'); ring.id = 'tour-ring'; hand.id = 'tour-hand'; ring.hidden = hand.hidden = true; hand.innerHTML = '<svg viewBox="0 0 24 24"><path d="M8 2.2c-.9 0-1.6.7-1.6 1.6v10L4.6 12c-.7-.7-1.7-.7-2.3 0-.6.6-.6 1.5 0 2.2l5.2 6.3c.7.9 1.7 1.3 2.8 1.3h5c2.6 0 4.7-2.1 4.7-4.700V11.400c0-.9-.7-1.600-1.500-1.600s-1.500.7-1.500 1.500c0-1-.7-1.700-1.600-1.700s-1.600.7-1.600 1.600c0-1.100-.7-1.800-1.600-1.800s-1.600.7-1.600 1.600V3.800C10.600 2.900 9 2.200 8 2.200z"/></svg>';
  document.body.append(menu, card, ring, hand); const at = { x: innerWidth / 2, y: innerHeight / 2 }, sound = new Audio(), clips = new Map(); let run = null, muted = lsg('hb.tourmute') === true, target = null, frame = 0, keepFocus = null;
  const secs = (s, i, pad) => VOICETIMES[`${s.id}-${i}${pad && s.steps[i].pad ? 'p' : ''}`] || (s.steps[i].say.split(' ').length / 2.6), pads = () => !!window.tvPad?.on || /xbox/i.test(navigator.userAgent), mins = n => n < 55 ? 'Under a minute' : `${Math.max(1, Math.round(n / 60))} min`, whole = s => s.steps.reduce((n, _, i) => n + secs(s, i, pads()), 0);

  /* ---------- the list ---------- */
  function drawMenu() {
    const done = new Set(lsg('hb.toured') || []); menu.innerHTML = `<h2>Tutorial</h2><p class="soft">It runs in the app itself, on a practice lot. Your own builds are not touched.</p><div class="row" style="margin-bottom:8px"><button class="go" data-t="all">Watch it all, ${Math.round(TOUR.reduce((n, s) => n + whole(s), 0) / 60)} minutes</button></div><h3>Or pick a section</h3>${TOUR.map((s, i) => `<button class="tourrow" data-t="${i}"><span>${done.has(s.id) ? '<svg viewBox="0 0 24 24" role="img" aria-label="Watched"><path d="m5 13 4.500 4.500L19 7"/></svg>' : ''}</span><span><b>${s.name}</b><small>${s.what}</small></span><small>${mins(whole(s))}</small></button>`).join('')}<div class="row" style="margin-top:16px"><button class="chip" data-t="close">Close</button></div>`;
  }
  const openMenu = () => { if (run) stop(); document.querySelectorAll('dialog[open]').forEach(d => d.close()); drawMenu(); menu.showModal(); menu.scrollTop = 0; };
  document.addEventListener('click', e => { if (e.target.closest?.('[data-tour=menu]') && !run) openMenu(); });
  menu.addEventListener('click', e => { if (e.target === menu) return menu.close(); const k = e.target.closest('[data-t]')?.dataset.t; if (!k) return; menu.close(); if (k === 'close') return; unlock(); k === 'all' ? start(0, true) : start(+k, false); });

  /* ---------- sound ---------- */
  /* the browser only lets a page make sound after a press, so a silent bit is played inside that press */
  const unlock = () => { try { sound.src = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA='; sound.play().catch(() => { }); } catch { } };
  const clip = n => { if (!clips.has(n)) { clips.set(n, fetch(`voice/${n}.mp3`).then(r => { if (!r.ok) throw Error(r.status); return r.blob(); }).then(q => URL.createObjectURL(q.type === 'audio/mpeg' ? q : new Blob([q], { type: 'audio/mpeg' }))).catch(() => null)); if (clips.size > 8) { const k = clips.keys().next().value; clips.get(k).then(u => u && URL.revokeObjectURL(u)); clips.delete(k); } } return clips.get(n); };
  const nameOf = (s, i) => `${s.id}-${i}${pads() && s.steps[i].pad ? 'p' : ''}`;
  async function speak(me, n) { const u = await clip(n); if (me.dead || run !== me || me.voice !== n) return; if (!u) { me.quiet = true; return paint(); } sound.src = u; sound.currentTime = 0; me.t = Math.min(me.t, .3); me.loaded = true; if (!muted && !me.paused) play(me); }
  const play = me => sound.play().then(() => { me.blocked = false; paint(); }, e => { if (e?.name === 'AbortError') return; me.blocked = true; paint(); });

  /* ---------- the finger ---------- */
  const rect = q => { const e = typeof q === 'string' ? [...document.querySelectorAll(q)].find(x => x.offsetParent !== null || x.getClientRects().length) : q; return e?.isConnected ? e : null; };
  const spot = e => { const r = e.getBoundingClientRect(); return [r.left + Math.min(r.width / 2, 200), r.top + r.height / 2]; };
  function loop() { frame = requestAnimationFrame(loop); const e = target && rect(target); ring.hidden = !e; if (e) { const r = e.getBoundingClientRect(); ring.style.transform = `translate(${Math.max(1, r.left - 5)}px,${Math.max(1, r.top - 5)}px)`; ring.style.width = Math.min(innerWidth - 2, r.right + 5) - Math.max(1, r.left - 5) + 'px'; ring.style.height = Math.min(innerHeight - 2, r.bottom + 5) - Math.max(1, r.top - 5) + 'px'; } hand.style.transform = `translate(${at.x - 16}px,${at.y - 3}px)`; }

  /* What a step can do. Every wait stops at once when the person goes on, back or out */
  function hands(me) {
    const live = () => { if (me.dead) throw STOP; }, tick = () => new Promise(r => requestAnimationFrame(r));
    const wait = async ms => { live(); let t = 0, p = performance.now(); while (t < ms && !me.fast) { await tick(); live(); const n = performance.now(); if (!me.paused) t += Math.min(80, n - p); p = n; } }, H = window.hb.tour;
    const glideTo = async (x, y, ms = 420) => { hand.hidden = false; const a = at.x, b = at.y; let t = 0, p = performance.now(); if (!me.fast && !calm) while (t < ms) { await tick(); live(); const n = performance.now(); if (!me.paused) t += Math.min(60, n - p); p = n; if (me.fast) break; const f = Math.min(1, t / ms), e = f * f * (3 - 2 * f); at.x = a + (x - a) * e; at.y = b + (y - b) * e; } at.x = x; at.y = y; };
    const find = async q => { for (let i = 0; i < 40; i++) { const e = rect(q); if (e) return e; await tick(); live(); } if (window.HomeApp) { if (!me.away) { me.away = true; paint(); } return null; } console.warn('tutorial: nothing at', q, me.now); (window.tourMissed = window.tourMissed || []).push(me.now + ' ' + q); return null; };
    const show = async q => { const e = await find(q); if (!e) return null; for (let q = e.parentElement; q; q = q.parentElement) { const r = e.getBoundingClientRect(), s = q.getBoundingClientRect(), o = getComputedStyle(q); if (/auto|scroll/.test(o.overflowY)) q.scrollTop += r.top + r.height / 2 - s.top - q.clientHeight / 2; if (/auto|scroll/.test(o.overflowX)) q.scrollLeft += r.left + r.width / 2 - s.left - q.clientWidth / 2; } /* only the panel moves, never the page */ await tick(); live(); return rect(q) || e; };
    const t = {
      get b() { return window.hb.b; }, wait, cam: () => ({ ...window.hb.cam }), look: o => H.look(o), all: () => H.all(), pick: p => { if (p) H.pick(p); }, put: n => H.put(n), apart: s => H.apart(s), nextPart: () => window.hb.tv.nextPart(1),
      at: async f => { while (me.t < me.len * f && !me.fast) { await tick(); live(); } live(); },
      move: async q => { const e = await show(q); if (!e) return; target = q; await glideTo(...spot(e), 260); },
      point: async (q, f = 1) => { const e = await show(q); if (!e) return; target = q; if (e.id === 'b-stage' || e.getBoundingClientRect().width > innerWidth * .8) { hand.hidden = true; } else await glideTo(...spot(e)); await t.at(f); target = null; },
      tap: async q => { const e = await show(q); if (!e) return; target = q; await glideTo(...spot(e)); hand.classList.add('press'); await wait(260); hand.classList.remove('press'); target = null; const now = rect(q) || e; if (now.id === 'b-set') window.openSettings(); else now.click(); await wait(240); },
      slide: async d => { const s = $i('.app:not([hidden]) .sheet'), y0 = s.scrollTop; for (let i = 1; i <= 24 && !me.fast; i++) { s.scrollTop = y0 + d * i / 24; await wait(22); } s.scrollTop = y0 + d; },
      type: async (q, text) => { const e = await show(q); if (!e) return; target = q; await glideTo(...spot(e)); for (let i = 1; i <= text.length && !me.fast; i++) { e.value = text.slice(0, i); await wait(45); } e.value = text; e.dispatchEvent(new Event('input', { bubbles: true })); target = null; },
      range: async (q, v) => { const e = await show(q); if (!e) return; target = q; const a = +e.value; for (let i = 1; i <= 30; i++) { const x = rect(q); if (!x) break; x.value = a + (v - a) * i / 30; x.dispatchEvent(new Event('input', { bubbles: true })); const r = x.getBoundingClientRect(); hand.hidden = false; at.x = r.left + r.width * x.value / 100; at.y = r.top + r.height / 2; await wait(28); } target = null; },
      path: async (e, pts, ms = 900) => { live(); await glideTo(...pts[0]); hand.classList.add('press'); window.tvHand.down(e, ...pts[0]); let ended = false; try { for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], n = me.fast ? 2 : Math.max(2, Math.round(ms / (pts.length - 1) / 16)); for (let k = 1; k <= n; k++) { at.x = x0 + (x1 - x0) * k / n; at.y = y0 + (y1 - y0) * k / n; window.tvHand.move(at.x, at.y); if (!me.fast) await wait(14); else await tick(); } } await wait(120); live(); window.tvHand.up(at.x, at.y); ended = true; } finally { hand.classList.remove('press'); if (!ended) window.hb.tour.quiet(); } await wait(150); },
      drag: async (q, dx, dy) => { const e = await find(q); if (!e) return; const [x, y] = spot(e); await t.path(e, [[x, y], [x + dx, y + dy]]); },
      dragPiece: async (dx, dy) => { const p = window.hb.b.pieces.find(p => p.id === window.hb.sel); if (!p) return; const s = pix(window.hb.toWorld(p, 0, .8, 0)); await t.path($i('#b-gl'), [s, [s[0] + dx, s[1] + dy]]); },
      swipe: async (dx, dy) => { const r = $i('#b-stage').getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height * .82; await t.path($i('#b-gl'), [[x - dx / 2, y - dy / 2], [x + dx / 2, y + dy / 2]]); },
      pull: async (x0, z0, x1, z1) => { await wait(900); const a = pix([x0, 5, z0]), s = H.stud(...a) || [x0, 1.7, z0], b = pix([s[0] + x1 - x0, s[1], s[2] + z1 - z0]); await t.path($i('#b-gl'), [a, b], 1500); },
      loop: async () => { const r = $i('#b-stage').getBoundingClientRect(), n = 26, x = r.left + r.width / 2, y = r.top + r.height * .52; await t.path($i('#b-gl'), Array.from({ length: n + 1 }, (_, i) => [x + Math.cos(i / n * 6.3) * Math.min(70, r.width * .2), y + Math.sin(i / n * 6.3) * r.height * .16]), 1500); },
      spin: async f => { const th = window.hb.cam.th; H.look({ th: th + .9 }); await t.at(f / 2); H.look({ th: th - .5 }); await t.at(f); H.look({ th }); },
      near: async () => { const p = window.hb.b.pieces.find(p => p.id === window.hb.sel); if (p) { H.near(p); await wait(600); } },
      done: async () => { const e = rect('#b-sheet [data-do=done]'); if (e) { e.click(); await wait(200); } },
      shut: async () => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); await wait(200); },
    }; return t;
  }
  const pix = p => { const s = window.hb.site.px(p), r = document.getElementById('b-stage').getBoundingClientRect(); return [s[0] + r.left, s[1] + r.top]; };

  /* ---------- playing ---------- */
  function paint() {
    if (!run) return; const s = TOUR[run.sec], st = s.steps[run.i], last = run.i === s.steps.length - 1 && !(run.all && run.sec < TOUR.length - 1);
    card.innerHTML = `<div class="in"><div class="top"><span>${s.name}</span><span>${run.i + 1} of ${s.steps.length}</span></div><p role="status">${pads() && st.pad || st.say}${run.away ? ' <span style="color:#ffd84a">This is in the online version, not in this test app.</span>' : ''}</p><div class="bar"><i></i></div><div class="btns"><button data-k="back" id="tour-back" ${run.i || run.all && run.sec ? '' : 'disabled'}>Back</button><button data-k="pause" id="tour-pause">${run.paused ? 'Play' : 'Pause'}</button><button class="go" data-k="next" id="tour-next">${last ? 'Finish' : 'Next'}</button><button data-k="mute" id="tour-mute">${run.blocked ? 'Turn on sound' : muted ? 'Sound on' : 'Mute'}</button><button data-k="stop" id="tour-stop">Close</button></div></div>`;
    const z = document.documentElement; z.style.setProperty('--tour', card.getBoundingClientRect().height + 'px');
  }
  let snaps = []; // how the lot looked before each step, for Back
  async function start(sec, all) {
    if (run) end(); if (!window.hb?.site) return window.hb?.tv?.toast('The tutorial needs the 3D view, and this browser cannot show it'); narrate.stop(); window.hb.tour.start(); document.documentElement.classList.add('touring'); card.hidden = false; cancelAnimationFrame(frame); loop(); play1(sec, 0, all);
  }
  async function play1(sec, i, all, snap) {
    if (run) { run.dead = true; sound.pause(); } target = null; ring.hidden = true; hand.classList.remove('press'); hand.hidden = true; const s = TOUR[sec], me = run = { sec, i, all, t: 0, len: 1, paused: false, fast: false, dead: false, now: s.id + '-' + i }; me.len = secs(s, i, pads()); me.voice = nameOf(s, i); paint();
    try { document.querySelectorAll('dialog[open]').forEach(d => { if (!snap && i) return; d.close(); }); if (snap) window.hb.tour.back(snap); else if (!i) { snaps = []; window.hb.tour.put(s.put); } snaps[i] = window.hb.tour.keep(); } catch (e) { console.error(e); }
    clearTimeout(me.clock); let was = performance.now(); (function clock() { if (me.dead) return; const n = performance.now(); if (!me.paused && !document.hidden) me.t += Math.min(200, n - was) / 1000; was = n; const b = card.querySelector('.bar i'); if (b) b.style.width = Math.min(100, me.t / me.len * 100) + '%'; requestAnimationFrame(clock); })();
    speak(me, me.voice); if (i + 1 < s.steps.length) clip(nameOf(s, i + 1)); const t = hands(me);
    try { await s.steps[i].go(t); await t.at(1); await t.wait(550); } catch (e) { if (e === STOP) return; console.error('tutorial', me.now, e); (window.tourMissed = window.tourMissed || []).push(me.now + ' ' + e.message); try { await t.at(1); } catch { return; } }
    if (me.dead) return; onward(me);
  }
  function onward(me) {
    const s = TOUR[me.sec]; if (me.i < s.steps.length - 1) return play1(me.sec, me.i + 1, me.all); lss('hb.toured', [...new Set([...(lsg('hb.toured') || []), s.id])]);
    if (me.all && me.sec < TOUR.length - 1) return play1(me.sec + 1, 0, true); const all = me.all; stop(); if (all) window.hb.tv.toast('That is the whole tutorial. Watch any part again from Settings'); else openMenu();
  }
  /* Next: finish what this step shows without waiting, so the next one starts from the right place */
  function skip(d) {
    const me = run; if (!me || me.fast) return; if (d > 0) { sound.pause(); me.paused = false; me.fast = true; return; } if (me.i) return play1(me.sec, me.i - 1, me.all, snaps[me.i - 1]); if (me.all && me.sec) return play1(me.sec - 1, 0, true); play1(me.sec, 0, me.all, snaps[0]);
  }
  function end() { if (!run) return; run.dead = true; run = null; sound.pause(); cancelAnimationFrame(frame); card.hidden = ring.hidden = hand.hidden = true; target = null; document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.documentElement.classList.remove('touring'); window.toolsUp?.(); window.hb.tour.stop(); }
  function stop() { if (!run) return; end(); window.noteLater?.(); }
  function pause(on) { if (!run) return; run.paused = on; on ? sound.pause() : !muted && run.loaded && run.t < run.len && play(run); paint(); }
  card.addEventListener('click', e => { const k = e.target.closest('[data-k]')?.dataset.k; if (!k || !run) return; if (k === 'stop') stop(); if (k === 'next') skip(1); if (k === 'back') skip(-1); if (k === 'pause') pause(!run.paused); if (k === 'mute') { if (run.blocked) { sound.currentTime = Math.min(run.t, sound.duration || run.t); return play(run); } muted = !muted; lss('hb.tourmute', muted); if (muted) sound.pause(); else if (run.loaded && !run.paused && run.t < run.len) { sound.currentTime = run.t; play(run); } paint(); } });
  /* The app belongs to the tutorial's finger while it plays, so real touches only reach the buttons at the bottom */
  for (const n of ['pointerdown', 'pointermove', 'pointerup', 'mousedown', 'click', 'touchstart', 'touchmove', 'wheel', 'contextmenu']) addEventListener(n, e => { if (!run || !e.isTrusted || e.target.closest?.('#tour')) return; e.stopImmediatePropagation(); if (e.cancelable) e.preventDefault(); }, { capture: true, passive: false });
  addEventListener('keydown', e => { if (!run || !e.isTrusted) return; if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); return stop(); } if (e.target.closest?.('#tour') && /^(Enter| |Tab)$/.test(e.key)) return; if (e.key === 'Tab') return; e.stopImmediatePropagation(); if (e.key === ' ') { e.preventDefault(); pause(!run.paused); } if (e.key === 'ArrowRight') skip(1); if (e.key === 'ArrowLeft') skip(-1); }, true);
  document.addEventListener('visibilitychange', () => { if (document.hidden && run && !run.paused) pause(true); }); addEventListener('resize', () => run && paint());
  window.tour = { get on() { return !!run; }, stop, skip, menu: openMenu, start, get state() { return run && { sec: run.sec, i: run.i, t: run.t, len: run.len, paused: run.paused, blocked: !!run.blocked, playing: !sound.paused, audio: sound.duration }; }, fast: () => { if (run) run.fast = true; } };
})();
