/* Settings, messages from the phone to the Xbox, and which way the right stick turns */
const VERSION = '0.24', cleanNotes = v => (Array.isArray(v?.list) ? v.list : []).filter(n => n && typeof n.t === 'string' && n.t.trim() && typeof n.i === 'string' && /^[a-z0-9]{4,20}$/.test(n.i)).slice(0, 12).map(n => ({ i: n.i, t: n.t.trim().slice(0, 1500), at: +n.at || 0, from: String(n.from || '').slice(0, 20) }));
if (typeof module !== 'undefined') module.exports = { cleanNotes, VERSION };
if (typeof document !== 'undefined') (() => {
  const LSG = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, LSS = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { } }, safe = t => String(t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const XB = /xbox/i.test(navigator.userAgent), PH = !!window.HomeApp, say = t => window.hb?.tv?.toast(t), short = (t, n) => t.length > n ? t.slice(0, n - 1).trim() + '…' : t; let me = LSG('hb.me', ''); if (!/^[a-z0-9]{6,}$/.test(me)) { me = Math.random().toString(36).slice(2, 12); LSS('hb.me', me); }
  const box = document.createElement('dialog'); box.id = 'set-dlg'; document.body.append(box);

  /* ---------- messages ---------- */
  let notes = [], sending = false, draft = '', card = null, waiting = null; const seen = new Set(LSG('hb.noteseen', [])), look = i => { seen.add(i); LSS('hb.noteseen', [...seen].slice(-60)); };
  window.gotNotes = v => {
    const was = new Set(notes.map(n => n.i)); notes = cleanNotes(v).sort((p, q) => q.at - p.at); if (box.open) draw(); const n = notes.find(n => n.from !== me && !seen.has(n.i) && !was.has(n.i) && Math.abs(Date.now() - n.at) < 36e5); if (!n) return; look(n.i);
    if (window.tour?.on) { waiting = n; return; } if (window.tvField?.()) { window.tvIn(n.t); return say('Put in from your phone'); } pop(n);
  };
  window.noteLater = () => { if (waiting) { const n = waiting; waiting = null; pop(n); } };
  async function send(t) {
    t = t.trim(); if (!t || sending) return; const d = window.hb?.tv?.notes(); if (!d) return say('Sending needs the online version, signed in'); sending = true; draw(); const n = { i: Math.random().toString(36).slice(2, 12), t: t.slice(0, 1500), at: Date.now(), from: me }; look(n.i);
    try { await d.set({ kind: 'notes', list: [n, ...notes].slice(0, 12) }); notes = [n, ...notes].slice(0, 12); draft = ''; say('Sent. Look at your Xbox'); } catch (e) { console.error(e); say('That did not send. Please try again'); } sending = false; draw();
  }
  async function drop(i) { const d = window.hb?.tv?.notes(), was = notes; notes = notes.filter(n => n.i !== i); draw(); try { await d.set({ kind: 'notes', list: notes }); } catch { notes = was; draw(); say('That could not be removed. Please try again'); } }
  /* An open box to put it in: the one being typed in, or the search box on screen */
  const field = () => { const a = document.activeElement, d = [...document.querySelectorAll('dialog[open]')].filter(x => x !== box).pop(); if (a?.matches?.('textarea,input[type=text],input[type=search],input:not([type])') && !box.contains(a)) return a; return d?.querySelector('#xall-q,#ap-what,#acc-q') || null; };
  const shut = () => { card?.remove(); card = null; }, put = html => { shut(); card = document.createElement('div'); card.className = 'popcard'; card.setAttribute('role', 'dialog'); card.innerHTML = html; const top = [...document.querySelectorAll('dialog[open]')].pop(); (top || document.body).append(card); return card; };
  function pop(n) {
    const f = field(); put(`<b>From your phone</b><p>${safe(short(n.t, 220))}</p><div class="row">${f ? '<button class="go" data-n="fill">Put it in the box</button>' : ''}<button ${f ? '' : 'class="go"'} data-n="find">Look it up</button><button data-n="ask">Give it to Claude</button><button data-n="no">Keep it for later</button></div>`);
    card.onclick = e => { const k = e.target.closest('[data-n]')?.dataset.n; e.stopPropagation(); if (k) { shut(); use(k, n, f); } };
  }
  function use(k, n, f) {
    if (k === 'no') return say('It is in Settings, under From your phone'); if (k === 'fill') { if (f?.isConnected) { f.value = n.t; f.dispatchEvent(new Event('input', { bubbles: true })); f.scrollIntoView({ block: 'nearest' }); } return; }
    document.querySelectorAll('dialog[open]').forEach(d => d.close()); setTimeout(() => k === 'find' ? window.hb.tv.addNamed(n.t) : window.hb.tv.tellClaude(n.t), 60); // the box that closed tidies up first
  }
  window.noteChips = () => notes.length ? `<div class="row" style="margin-bottom:8px">${notes.slice(0, 3).map(n => `<button class="chip" data-note="${n.i}">${safe(short(n.t, 34))}</button>`).join('')}</div>` : ''; window.noteText = i => notes.find(n => n.i === i)?.t || '';

  /* ---------- the right stick ---------- */
  const flips = () => { const w = window.stickWay; return `<button class="chip" data-set="flipx" aria-pressed="${w.x < 0}">Flip left and right</button><button class="chip" data-set="flipy" aria-pressed="${w.y < 0}">Flip up and down</button>`; };
  function stickCard() { const c = put(`<b>Try the right stick now</b><p>Does the view turn the way you want? If not, flip it until it feels right.</p><div class="row">${flips()}<button class="go" data-set="ok">It feels right</button></div>`); c.onclick = e => { const k = e.target.closest('[data-set]')?.dataset.set; e.stopPropagation(); if (k === 'ok') { LSS('hb.stickok', 1); shut(); } else if (k) { window.flipStick(k.slice(4)); stickCard(); } }; }
  window.askStick = () => { if (!LSG('hb.stickok', 0) && !window.tour?.on && !document.querySelector('dialog[open]') && !document.getElementById('yard').hidden) stickCard(); };

  /* ---------- the page ---------- */
  function draw() {
    const on = !!window.hb?.tv?.notes(), list = notes.length ? notes.map(n => `<div class="note"><span>${safe(short(n.t, 160))}</span><span class="row">${XB || n.from !== me ? `<button class="chip" data-use="${n.i}">Use it</button>` : ''}<button class="chip" data-drop="${n.i}">Remove</button></span></div>`).join('') : '';
    const y = box.scrollTop; box.innerHTML = `<h2>Settings</h2><div class="row"><button class="go" data-tour="menu">Watch the tutorial</button></div>
      ${on ? XB ? `<h3>From your phone</h3>${list || '<p class="soft">Nothing yet. On your phone, open Home builder, tap Settings, and send a link or some words. It pops up here.</p>'}` : `<h3>Send to my Xbox</h3><p class="soft">Paste a link, or type an item or what you want built. It pops up on the Xbox when Home builder is open there.</p><textarea id="note-t" rows="3" maxlength="1500" aria-label="Link or words to send" placeholder="Paste a link or type here">${safe(draft)}</textarea><div class="row" style="margin-top:8px"><button class="go" data-set="send" ${sending ? 'disabled' : ''}>${sending ? 'Sending…' : 'Send'}</button></div>${list}` : PH ? '' : '<h3>Send to my Xbox</h3><p class="soft">This needs your Claude account. It shows up here once you are connected.</p>'}
      ${window.hb?.tv?.detailRow() || ''}
      <h3>Right stick on the controller</h3><div class="row">${flips()}</div><p class="soft" style="margin-top:8px">Changes right away. Close this and try it.</p>
      <h3>Narrator</h3><div class="row"><button class="chip" data-voice="mute" aria-pressed="${narrate.muted}">${narrate.muted ? 'Narrator is off' : 'Mute narrator'}</button></div><p class="soft" style="margin-top:8px">Reads the steps when something goes back together, and in lessons.</p>
      <h3>TV and controller</h3><div class="row"><button class="chip" data-set="tv">Button list and TV help</button>${innerWidth >= 860 ? `<button class="chip" data-set="big" aria-pressed="${window.tvBig()}">Big letters</button>` : ''}</div>
      <div class="row" style="margin-top:20px"><button class="go" data-set="close">Close</button></div><p class="soft" style="margin:14px 0 0">Version ${VERSION}</p>`; box.scrollTop = y;
  }
  window.openSettings = () => { draw(); if (box.open) return; window.tour?.on ? box.show() : box.showModal(); box.scrollTop = 0; };
  box.addEventListener('input', e => { if (e.target.id === 'note-t') draft = e.target.value; });
  box.addEventListener('click', e => { if (e.target === box) return box.close(); const s = e.target.closest('button')?.dataset; if (!s) return; if (s.use) { const n = notes.find(n => n.i === s.use); box.close(); if (n) setTimeout(() => pop(n), 60); } if (s.drop) drop(s.drop); if (s.set === 'close') box.close(); if (s.set === 'send') send(draft); if (s.set === 'tv') { box.close(); window.tvBox(); } if (s.set === 'big') { window.tvSetBig(!window.tvBig()); draw(); } if (/^flip/.test(s.set || '')) { window.flipStick(s.set.slice(4)); LSS('hb.stickok', 1); draw(); } });
  document.getElementById('b-set').onclick = window.openSettings; document.addEventListener('click', e => { if (e.target.closest?.('[data-settings]')) { document.querySelectorAll('dialog[open]').forEach(d => d.close()); window.openSettings(); } });
})();
