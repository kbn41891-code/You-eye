/* The narrator: reads each step out loud when something is put back together, and in the lessons. What it reads is different for every item, so it is spoken live: by a Claude voice where the page has one, else by the device's own */
const spoken = t => String(t).replace(/(\d)\s*[×x]\s*(?=\d)/g, '$1 by ').replace(/(\d)\s*(?:in\.|″|")(?=\W|$)/g, '$1 inches').replace(/(\d)\s*(?:ft\.?|′)(?=\W|$)/g, '$1 feet').replace(/(\d)\s*mm\b/g, '$1 millimeters').replace(/(\d)\s*cm\b/g, '$1 centimeters').replace(/\blbs?\b\.?/g, 'pounds').replace(/°/g, ' degrees').replace(/#(?=\d)/g, 'number ').replace(/[*_<>[\]{}|\\]/g, ' ').replace(/\s+/g, ' ').trim();
/* Some browsers go quiet in the middle of a long reading, so it is read a sentence or two at a time */
const spokenBits = t => { const out = []; for (const s of spoken(t).match(/[^.!?]+(?:[.!?]+(?=\s|$)|$|[.!?])+\s*/g) || []) { const q = s.trim(); if (!q) continue; if (out.length && (out[out.length - 1] + ' ' + q).length < 170) out[out.length - 1] += ' ' + q; else out.push(q); } return out; };
/* Three kinds of voice: Claude's, the device's own, and the one built into the app. A browser can say it is reading and make no sound,
   so a voice that does not start is swapped for the next one, and the person is asked once if they can hear it */
const narrate = typeof document === 'undefined' ? null : (() => {
  const PH = window.HomeApp?.speak ? window.HomeApp : null, SS = window.speechSynthesis || null, NAMES = { claude: 'Claude', device: PH ? 'this phone' : 'this device', app: 'built into the app' }, TEST = 'This is the narrator. If you can hear this, tap Yes.', store = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch { return null; } };
  let muted = store('hb.mute') === '1', turn = 0, until = 0, on = false, last = '', CV = null, off = false, tap = false, heard = store('hb.voice') || '', use = NAMES[heard] ? heard : '', now = '', msg = ''; const bad = new Set();
  if (!PH) window.claude?.use?.('tts').then(t => { CV = t; if (!t) return paint(); /* some phones keep Claude's voice off until its own speaker button is tapped */ t.soundButton?.(null).then(v => { tap = v === true; paint(); }, () => { }); t.onSound?.(e => { const was = tap && msg; if (e.on && was) { msg = ''; paint(); } }); }, () => { });
  const kinds = () => (tap ? ['device', 'app', 'claude'] : ['claude', 'device', 'app']).filter(k => k === 'claude' ? CV && !off : k === 'device' ? PH || SS : true);
  const pick = () => { const l = kinds(); return use && l.includes(use) && !bad.has(use) ? use : l.find(k => !bad.has(k)) || 'app'; };
  const voice = () => { const v = SS.getVoices().filter(v => /^en/i.test(v.lang)), best = v.filter(v => /US/i.test(v.lang)); return best.find(v => /natural|online|google|samantha|aria|jenny/i.test(v.name)) || best[0] || v[0] || null; };
  const stop = () => { turn++; on = false; msg = ''; try { PH ? PH.hush() : SS?.cancel(); } catch { } if (CV) CV.stop().catch(() => { }); if (player) player.pause(); paint(); };
  const tell = t => { msg = t; paint(); };
  function say(t) { if (t !== TEST) last = t || last; stop(); if (muted || window.hb?.tour?.on || !t) return false; const bits = spokenBits(t); if (!bits.length) return false; start(turn, bits, pick()); return true; }
  function start(me, bits, k) {
    const all = bits.join(' '), next = () => { if (me !== turn) return; bad.add(k); if (k === 'app') { on = false; tell('The voice did not start. Turn up the media volume, then tap Read it again.'); return; } try { PH ? PH.hush() : SS?.cancel(); } catch { } start(me, bits, pick()); }, done = () => { if (me === turn) { on = false; msg = ''; paint(); } };
    now = k; on = true; until = performance.now() + 4000 + all.length * 110; msg = ''; paint();
    if (k === 'claude') return claudeSays(me, all, next, done); if (k === 'app') return appSays(me, bits, next, done); PH ? phoneSays(me, all, next) : deviceSays(me, bits, next, done);
  }
  function claudeSays(me, all, next, done) {
    let going = false; const un = CV.onState?.(e => { if (e.state === 'speaking') { going = true; if (me === turn) tell(''); } }) || (() => { }); if (tap) { until += 30000; tell('Tap the speaker button Claude shows in the corner to turn the sound on.'); }
    else if (CV.onState) setTimeout(() => { if (me === turn && on && !going) { un(); CV.stop().catch(() => { }); next(); } }, 9000);
    // someone who stopped the voice, or turned it off for this page, is not read to another way
    CV.speak(all.slice(0, 1990), { language: 'en' }).then(() => { un(); done(); }, e => { un(); if (me !== turn) return; if (e?.code === 'stopped') { on = false; if (!tap) msg = ''; paint(); } else if (e?.code === 'not_granted') { off = true; on = false; tell('Claude\'s voice is turned off for this page. Tap Try another voice to use a different one.'); } else next(); });
  }
  function phoneSays(me, all, next) { try { PH.speak(all); } catch { return next(); } if (all.length > 80) setTimeout(() => { try { if (me === turn && on && !PH.speaking()) next(); } catch { next(); } }, 3500); }
  function deviceSays(me, bits, next, done) {
    let begun = 0; const go = i => { if (me !== turn) return; if (i >= bits.length) return performance.now() - begun < bits.join(' ').length * 12 ? next() : done(); const u = new SpeechSynthesisUtterance(bits[i]), v = voice(); if (v) u.voice = v; u.lang = v?.lang || 'en-US'; u.onstart = () => { begun = begun || performance.now(); }; u.onend = () => begun || i ? go(i + 1) : me === turn && next(); u.onerror = e => { if (me !== turn) return; /interrupted|canceled/.test(e.error) ? done() : next(); }; SS.speak(u); };
    const first = n => { if (me !== turn) return; if (!SS.getVoices().length) return n ? setTimeout(() => first(n - 1), 400) : next(); go(0); setTimeout(() => { if (me === turn && on && !begun) next(); }, 3000); }; setTimeout(() => first(2), 60); // a cancel and a new reading in the same moment can lose the new one
  }
  /* The app's own voice makes a sound file, a few sentences at a time, and plays it like the tutorial's recordings */
  let player = null, maker = null, jobs = 0; const wait = new Map(), SRC = 'voice/reader.js', HUSH = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=';
  const plain = () => new Promise((ok, no) => { if (window.homeReader) return ok(); const s = document.createElement('script'); s.src = SRC; s.onload = ok; s.onerror = no; document.head.append(s); }).then(() => t => Promise.resolve(new Uint8Array(window.homeReader(t)).buffer));
  const getMaker = () => maker = maker || new Promise(ok => { let w, t; const back = () => { clearTimeout(t); try { w?.terminate(); } catch { } ok(plain()); }; try { w = new Worker(SRC); } catch { return back(); } t = setTimeout(back, 15000); w.onerror = back; w.onmessage = e => { if (e.data.ready) { clearTimeout(t); return ok(text => new Promise((y, z) => { const n = ++jobs; wait.set(n, [y, z]); w.postMessage({ n, t: text }); })); } const q = wait.get(e.data.n); wait.delete(e.data.n); if (q) e.data.b ? q[0](e.data.b) : q[1](Error('no sound')); }; }).catch(e => { maker = null; throw e; });
  function appSays(me, bits, next, done) {
    if (!player) player = new Audio(); try { player.src = HUSH; player.play().catch(() => { }); } catch { } // playing something in the same tap lets the real sound play when it is ready
    if (!maker) { until += 20000; tell('Getting the voice ready…'); } let url = ''; const make = i => bits[i] ? getMaker().then(f => me === turn ? f(bits[i]) : null) : null;
    const go = async (i, p) => { try { const b = await p; if (me !== turn || !b) return; const more = make(i + 1); more?.catch(() => { }); if (url) URL.revokeObjectURL(url); url = URL.createObjectURL(new Blob([b], { type: 'audio/wav' })); player.src = url; player.onended = () => { if (me !== turn) return; if (more) return go(i + 1, more); URL.revokeObjectURL(url); done(); }; player.onerror = () => next(); await player.play(); if (me === turn && msg) tell(''); } catch (e) { if (me !== turn || e?.name === 'AbortError') return; if (e?.name === 'NotAllowedError') { on = false; return tell('Tap Read it again to hear it.'); } console.error(e); next(); } }; go(0, make(0));
  }
  const busy = () => { if (on && performance.now() > until) on = false; if (on && PH && now === 'device') { try { if (!PH.speaking()) on = false; } catch { on = false; } } return on; };
  const ask = () => muted ? '' : heard ? '' : `<div class="row" style="margin-top:8px;align-items:center"><span class="soft">Can you hear it?</span><button class="chip" data-voice="yes">Yes</button><button class="chip" data-voice="other">No, try another voice</button></div>`, note = () => msg ? `<p class="soft" role="status" style="margin:8px 0 0">${msg}</p>` : '';
  const muteB = () => `<button class="chip" data-voice="mute" aria-pressed="${muted}">${muted ? 'Narrator is off' : 'Mute narrator'}</button>`;
  const inRow = () => `<div class="row"><button class="chip" data-voice="again">Read it again</button>${muteB()}</div>${note()}${ask()}`, inSet = () => `<div class="row">${muteB()}<button class="chip" data-voice="test">Test the voice</button><button class="chip" data-voice="other">Try another voice</button></div><p class="soft" style="margin:8px 0 0">Voice: ${NAMES[now || pick()]}.</p>${note()}${ask()}`;
  const row = () => `<div data-nar="row" style="margin-top:10px">${inRow()}</div>`, setRow = () => `<div data-nar="set">${inSet()}</div>`;
  function paint() { document.querySelectorAll('[data-nar]').forEach(e => { const h = e.dataset.nar === 'set' ? inSet() : inRow(); if (e._h === h) return; const f = e.contains(document.activeElement) && document.activeElement.dataset.voice; e.innerHTML = e._h = h; if (f) e.querySelector(`[data-voice=${f}]`)?.focus({ preventScroll: true }); }); }
  const mute = v => { muted = v; store('hb.mute', v ? '1' : '0'); if (v) stop(); paint(); };
  document.addEventListener('click', e => { const t = e.target.closest?.('[data-voice]'), k = t?.dataset.voice; if (!k) return; const inside = t.closest('[data-nar]')?.dataset.nar === 'set', words = inside || !last ? TEST : last;
    if (k === 'mute') { const v = !muted; mute(v); if (!v) say(words); } if (k === 'again' || k === 'test') { if (muted) mute(false); bad.clear(); say(words); }
    if (k === 'yes') { heard = use = now || pick(); store('hb.voice', heard); msg = ''; paint(); }
    if (k === 'other') { if (muted) mute(false); const l = kinds(), i = l.indexOf(now || pick()); use = l[(i + 1) % l.length]; heard = ''; store('hb.voice', ''); bad.clear(); say(words); if (l.length < 2) tell('This is the only voice here. Turn up the media volume and check that nothing else has the sound.'); }  if (inside) document.querySelector('[data-nar=set]')?.scrollIntoView({ block: 'nearest' }); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); }); addEventListener('pagehide', stop); SS?.getVoices();
  return { say, stop, busy, row, setRow, mute, get muted() { return muted; }, get last() { return last; }, get voice() { return now; } };
})();
if (typeof module !== 'undefined') module.exports = { spoken, spokenBits };
