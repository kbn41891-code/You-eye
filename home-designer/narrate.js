/* The narrator: reads each step out loud when something is put back together, and in the lessons. What it reads is different for every item, so it is spoken live: by a Claude voice where the page has one, else by the device's own */
const spoken = t => String(t).replace(/(\d)\s*[×x]\s*(?=\d)/g, '$1 by ').replace(/(\d)\s*(?:in\.|″|")(?=\W|$)/g, '$1 inches').replace(/(\d)\s*(?:ft\.?|′)(?=\W|$)/g, '$1 feet').replace(/(\d)\s*mm\b/g, '$1 millimeters').replace(/(\d)\s*cm\b/g, '$1 centimeters').replace(/\blbs?\b\.?/g, 'pounds').replace(/°/g, ' degrees').replace(/#(?=\d)/g, 'number ').replace(/[*_<>[\]{}|\\]/g, ' ').replace(/\s+/g, ' ').trim();
/* Some browsers go quiet in the middle of a long reading, so it is read a sentence or two at a time */
const spokenBits = t => { const out = []; for (const s of spoken(t).match(/[^.!?]+(?:[.!?]+(?=\s|$)|$|[.!?])+\s*/g) || []) { const q = s.trim(); if (!q) continue; if (out.length && (out[out.length - 1] + ' ' + q).length < 170) out[out.length - 1] += ' ' + q; else out.push(q); } return out; };
const narrate = typeof document === 'undefined' ? null : (() => {
  const PH = window.HomeApp?.speak ? window.HomeApp : null, SS = window.speechSynthesis || null; let muted = false, turn = 0, until = 0, on = false, last = '', told = false, CV = null; if (!PH) window.claude?.use?.('tts').then(t => { CV = t; }, () => { }); try { muted = localStorage.getItem('hb.mute') === '1'; } catch { }
  const voice = () => { const v = SS.getVoices().filter(v => /^en/i.test(v.lang)), best = v.filter(v => /US/i.test(v.lang)); return best.find(v => /natural|online|google|samantha|aria|jenny/i.test(v.name)) || best[0] || v[0] || null; };
  const stop = () => { turn++; on = false; try { PH ? PH.hush() : SS?.cancel(); } catch { } if (CV) CV.stop().catch(() => { }); };
  const none = why => { on = false; if (!told) { told = true; window.hb?.tv?.toast(why || 'This browser has no reading voice, so the steps are shown in words only'); } };
  function say(t) {
    stop(); last = t; if (muted || window.hb?.tour?.on || !t) return false; const me = turn, bits = spokenBits(t); if (!bits.length) return false; on = true; until = performance.now() + 4000 + bits.join(' ').length * 110;
    if (PH) { try { PH.speak(bits.join(' ')); } catch { on = false; } return on; }
    // someone who stopped the voice, or turned it off for this page, is not read to another way
    if (CV) { CV.speak(bits.join(' ').slice(0, 1990), { language: 'en' }).then(() => { if (me === turn) on = false; }, e => { if (me !== turn) return; if (e?.code === 'stopped') on = false; else if (e?.code === 'not_granted') none('Reading aloud is turned off for this page, so the steps are shown in words only'); else device(me, bits); }); return true; }
    return device(me, bits);
  }
  function device(me, bits) {
    if (!SS) { none(); return false; }
    const go = i => { if (me !== turn) return; if (i >= bits.length) { on = false; return; } const u = new SpeechSynthesisUtterance(bits[i]), v = voice(); if (v) u.voice = v; u.lang = v?.lang || 'en-US'; let begun = false; u.onstart = () => { begun = true; }; u.onend = () => go(i + 1); u.onerror = e => { if (me !== turn) return; if (/interrupted|canceled/.test(e.error)) { on = false; return; } none(); }; SS.speak(u); if (!i) setTimeout(() => { if (me === turn && !begun && on && !SS.speaking) none(); }, 3500); };
    setTimeout(() => go(0), 60); return true; // a cancel and a new reading in the same moment can lose the new one
  }
  const busy = () => { if (on && performance.now() > until) on = false; if (on && PH && performance.now() > until - 1e9) { try { if (!PH.speaking()) on = false; } catch { on = false; } } return on; };
  const row = () => `<div class="row" style="margin-top:10px"><button class="chip" data-voice="again">Read it again</button><button class="chip" data-voice="mute" aria-pressed="${muted}">${muted ? 'Narrator is off' : 'Mute narrator'}</button></div>`;
  const mute = v => { muted = v; try { localStorage.setItem('hb.mute', v ? '1' : '0'); } catch { } if (v) stop(); document.querySelectorAll('[data-voice=mute]').forEach(b => { b.setAttribute('aria-pressed', v); b.textContent = v ? 'Narrator is off' : 'Mute narrator'; }); };
  document.addEventListener('click', e => { const k = e.target.closest?.('[data-voice]')?.dataset.voice; if (!k) return; if (k === 'mute') { const v = !muted, t = last; mute(v); if (!v) say(t); } if (k === 'again') { if (muted) mute(false); say(last); } });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); }); addEventListener('pagehide', stop); SS?.getVoices();
  return { say, stop, busy, row, mute, get muted() { return muted; }, get last() { return last; } };
})();
if (typeof module !== 'undefined') module.exports = { spoken, spokenBits };
