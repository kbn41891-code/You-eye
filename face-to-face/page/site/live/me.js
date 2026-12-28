// Two ways to run the character yourself: type an action, or be them live (your face and lips move theirs).
(() => {
  const X = window.SNAPX; if (!X || !window.Live) return; const $ = (t, o = {}, ...k) => { const e = Object.assign(document.createElement(t), o); e.append(...k.filter(Boolean)); return e; };
  // ---- actions: plain words to the movements this character has
  const SAME = [[/\bsmil|grin|cheese/, 'smile'], [/\bnod|say yes|agree/, 'small nod'], [/shak\w* .{0,12}head|say no\b|disagree/, 'shake head'], [/\bwink/, 'wink'], [/\bkiss|blow a kiss/, 'kiss'], [/roll\w* .{0,8}eyes/, 'roll eyes'], [/\blaugh|crack\w* up/, 'laugh'], [/\bcry|\bweep|\bsob/, 'sob'], [/yawn|tired|sleepy/, 'yawn'], [/sigh/, 'sigh'], [/\bwave|say (hi|hello|bye)/, 'wave'], [/\bspin|twirl|turn around/, 'turn around'], [/\bjump|celebrat|cheer/, 'jump for joy'], [/snap\w* .{0,10}finger|finger snap/, 'snap'], [/take a bow|\bbow|curtsy/, 'bow'], [/look (left)/, 'glance left'], [/look (right)/, 'glance right'], [/look down/, 'glance down'], [/look (a)?round/, 'look around'], [/shiver|cold|freez/, 'shiver'], [/lean (in|forward|close)/, 'lean in'], [/lean back/, 'lean back'], [/breath/, 'deep breath'], [/surpris|shock|startl|jump scare/, 'startle'], [/angry|mad\b|glar|stare/, 'glare'], [/pout|sulk/, 'pout'], [/whistl/, 'whistle'], [/chew|eat/, 'chew'], [/lip bite|bit\w* .{0,8}lip/, 'bite lip'], [/tongue|lick/, 'lick lips'], [/head ?bang|rock out/, 'head bang'], [/\bsway/, 'sway'], [/danc/, 'dance'], [/stand|whole body|full body/, 'whole body'], [/face|close.?up|sit/, 'close-up']];
  const can = () => { const n = new Set(Object.keys(X.ACT)); if (X.bodies()) for (const v of Object.values(X.MOVE)) n.add(v[0]); return n; };
  const find = raw => {
    const s = raw.toLowerCase().replace(/[^\p{L}\p{N} '-]/gu, ' ').replace(/\s+/g, ' ').trim().replace(/^(please |now |you |i |and |then |quickly |slowly |happily )+/, ''), n = can(); if (!s) return null;
    if (n.has(s)) return s; if (X.bodies()) { for (const v of Object.values(X.MOVE)) if (v[1].test(s) && !/roll|head/.test(s)) return v[0]; }
    const stem = w => w.replace(/(ing|es|s|e)$/, ''), words = s.split(' ').map(stem); let best = null; for (const k of n) { const q = k.split(' ').map(stem); if (q.every(w => words.includes(w)) && (!best || q.length > best.split(' ').length)) best = k; } if (best) return best;
    for (const [r, k] of SAME) if (r.test(s) && (n.has(k) || (X.bodies() && /body|close/.test(k)))) return k; const f = Object.keys(X.FEEL).find(k => new RegExp('\\b' + k.slice(0, 5)).test(s)); return f ? f + ' 1' : null;
  };
  /** "wave, then spin and smile" -> three movements in a row. Returns what it couldn't do. */
  const list = text => text.split(/,|;|\.|\bthen\b|\band\b|&/i).map(t => t.trim()).filter(Boolean).slice(0, 8);
  const run = (text, out) => { const no = []; for (const t of list(text)) { const k = find(t); if (!k) { no.push(t); continue; } if (out) out(k); else X.mark(k); } return no; };
  const sorry = no => 'I can’t do “' + no[0].slice(0, 40) + '” yet. ' + (X.bodies() ? 'Try dance, wave, spin, bow, clap or jump.' : 'I only have my face and shoulders so far. Try nod, wink, grin, laugh, sway or look around.');

  // ---- being them, live
  let me = null; const lamp = $('div', { id: 'onair', hidden: true }, $('i'), $('span')); document.body.append(lamp);
  const WHY = { NotAllowedError: 'I need the camera or microphone for this, and this page isn’t allowed to use them here.', NotFoundError: 'I can’t find a camera or microphone on this device.', NotReadableError: 'Another app is using the camera or microphone. Close it and try again.' };
  const stop = () => { if (me) me.stop(); me = null; lamp.hidden = true; if (b) b.setAttribute('aria-pressed', false); X.live(false); };
  const start = async () => { if (me) return stop(); X.live(true); lamp.hidden = false; lamp.lastChild.textContent = 'Starting your camera…'; b.setAttribute('aria-pressed', true); const m = me = new Live.Me({}); try { await m.start(); if (me !== m) return; if (m.cam && window.Whole && Whole.on) X.note('Stand back so the camera sees all of you.'); lamp.lastChild.textContent = m.cam ? 'Being you. Nothing is sent.' : 'Following your voice. Nothing is sent.'; } catch (e) { console.log('live', e.name, e.message); if (me === m) { stop(); X.note(WHY[e.name] || 'I couldn’t start that. Try again.'); } } };
  window.LIVEQ = q => { const p = me && me.on && me.at(); return p ? Live.over(q, p) : q; };

  // ---- the tabs above the box you type in
  const f = document.getElementById('f'), say = document.getElementById('say'), t1 = $('button', { type: 'button', textContent: 'Say' }), t2 = $('button', { type: 'button', textContent: 'Action' }), b = $('button', { type: 'button', id: 'beme', textContent: 'Be me' }), tabs = $('div', { id: 'tabs' }, t1, t2, b), quick = $('div', { id: 'quick', hidden: true }); b.setAttribute('aria-pressed', false); b.title = 'Your face and voice move the character';
  const set = on => { Act.on = on; t1.setAttribute('aria-pressed', !on); t2.setAttribute('aria-pressed', on); say.placeholder = on ? 'Type an action, like wave or spin' : 'Say something'; say.setAttribute('aria-label', say.placeholder); quick.hidden = !on; if (on && !quick.children.length) for (const k of (X.bodies() ? ['dance', 'wave', 'turn around', 'clap', 'bow', 'jump for joy', 'shrug', 'laugh'] : ['grin', 'wink', 'small nod', 'laugh', 'sway', 'look around', 'kiss', 'head bang'])) { const q = $('button', { type: 'button', textContent: k[0].toUpperCase() + k.slice(1) }); q.onclick = () => Act.go(k); quick.append(q); } };
  const Act = window.Act = { on: false, find, run, list, can, sorry, go(t) { const no = run(t); if (no.length) X.note(sorry(no)); return no; }, take(t) { if (!Act.on && /^\s*(?:\*(.+)\*|\((.+)\))\s*$/.test(t)) return !Act.go(t.replace(/[*()]/g, '')).length || true; if (!Act.on) return false; Act.go(t); return true; }, live: () => me, stop };
  t1.onclick = () => set(false); t2.onclick = () => { set(true); say.focus(); }; b.onclick = start; f.before(tabs, quick); set(false);
  document.addEventListener('visibilitychange', () => { if (document.hidden && me) stop(); });
})();
