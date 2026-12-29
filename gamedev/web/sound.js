// Sound for the room. Inside the app everything goes through the app (YouTube Music, its voices, its microphone); on a plain page the room has its own small beat.
export const host = (() => { try { return parent !== window && parent.PlayHost || null; } catch { return null; } })(); // a page inside a stranger's frame may not look
let ctx = null, timer = 0, step = 0, next = 0;
export const beat = {
  on: false,
  start() {
    try { ctx = ctx || new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); } catch { } this.on = true; if (!ctx) return; next = ctx.currentTime + .05; clearInterval(timer); timer = setInterval(() => { while (next < ctx.currentTime + .2) { hit(step++, next); next += 60 / 108 / 2; } }, 60);
  },
  stop() { this.on = false; clearInterval(timer); }
};
function tone(at, type, from, to, long, loud) { const o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; o.frequency.setValueAtTime(from, at); o.frequency.exponentialRampToValueAtTime(to, at + long); g.gain.setValueAtTime(loud, at); g.gain.exponentialRampToValueAtTime(.001, at + long); o.connect(g).connect(ctx.destination); o.start(at); o.stop(at + long); }
function hit(i, at) { const n = [55, 55, 65.4, 49][(i >> 3) % 4]; if (i % 2 === 0) tone(at, 'sine', 130, 42, .18, .5); if (i % 2) tone(at, 'square', 7000, 5000, .03, .03); if (i % 8 !== 0) tone(at, 'triangle', n * (i % 3 ? 1 : 2), n, .2, .22); if (i % 4 === 2) for (const m of [4, 4.76, 6]) tone(at, 'sine', n * m, n * m, .25, .05); }

/** Says a line. level(): how open the mouth is right now. done: when it is over */
export function speak(text, sex, name) {
  if (host) { try { const r = host.say(text, sex, name); if (r) return r; } catch { } }
  const t0 = performance.now(), long = Math.max(900, text.length * 62); let over = false; const done = new Promise(r => { const end = () => { over = true; r(); };
    try { if (host) throw 0; const all = speechSynthesis.getVoices().filter(v => /^en/i.test(v.lang)), want = sex === 'm' ? /\b(male|david|mark|daniel|james|guy|fred|alex)\b/i : /female|zira|samantha|susan|karen|jenny|aria/i, u = new SpeechSynthesisUtterance(text), v = all.find(v => want.test(v.name)); if (!all.length) throw 0; if (v) u.voice = v; u.pitch = sex === 'm' ? .8 : 1.1; u.onend = u.onerror = end; speechSynthesis.cancel(); speechSynthesis.speak(u); setTimeout(end, long * 2.5); } catch { setTimeout(end, long); } });
  return { done, level: () => { if (over) return 0; const t = (performance.now() - t0) / 1000, c = text[Math.floor(t * 1000 / 62) % text.length] || ' '; return /[\s,.!?]/.test(c) ? .05 : .35 + .5 * Math.abs(Math.sin(t * 13)); } };
}
