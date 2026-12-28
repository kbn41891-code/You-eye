// The house you build, as a place to be together. The builder runs in its own frame, so neither app gets in the other's way.
(() => {
  const X = window.SNAPX; if (!X || !window.Whole) return; const $ = (t, o = {}) => Object.assign(document.createElement(t), o), src = new URL('.', document.currentScript.src).href, B = document.body;
  let f = null, loading = null, wasWhole = false; const link = () => f && f.contentWindow && f.contentWindow.HomeLink, top = document.getElementById('top');
  const bar = $('div', { id: 'hbar', hidden: true }), btn = (t, fn) => { const b = $('button', { type: 'button', textContent: t, onclick: fn }); bar.append(b); return b; };
  const out = btn('Go inside', () => { const i = out.textContent === 'Go inside'; link().go(i ? 'in' : 'yard'); House.where(i); }); btn('Build', () => House.build()); btn('Stay here', () => House.keep()); btn('Leave house', () => House.close()); top.after(bar);
  const open_ = $('button', { type: 'button', id: 'house', textContent: 'House' }); (document.getElementById('whole') || top.lastChild).after(open_);
  const load = () => loading = loading || new Promise((r, j) => { f = $('iframe', { id: 'hframe', title: 'Your house', src: src + 'index.html' }); const t = setTimeout(() => j(Error('slow')), 45000), i = setInterval(() => { if (link()) { clearTimeout(t); clearInterval(i); r(); } }, 150); f.onerror = () => { clearInterval(i); j(Error('frame')); }; document.getElementById('c').after(f); }).catch(e => { loading = null; if (f) f.remove(); f = null; throw e; });
  const lift = () => { const m = document.querySelector('main'), l = link(); if (l) l.up(m ? innerHeight - (document.getElementById('f').getBoundingClientRect().top) + 10 : 200); };
  const House = window.House = {
    on: false, async open() { if (House.on) return; open_.disabled = true; X.note('Opening your house…'); try { wasWhole = Whole.on; if (!await Whole.open()) throw Error('body'); await load(); B.classList.add('house'); Whole.me.clear(true); if (!link().start(document.getElementById('pup'))) throw Error('3d'); House.on = true; bar.hidden = false; House.where(false); lift(); X.note(''); } catch (e) { console.log('house', e.message); B.classList.remove('house'); if (Whole.me) Whole.me.clear(false); X.note('The house couldn’t open on this device.'); } finally { open_.disabled = false; } },
    close() { if (!House.on) return; House.on = false; link().stop(); bar.hidden = true; B.classList.remove('house', 'building'); Whole.me.clear(false); if (!wasWhole) Whole.close(); },
    build() { B.classList.add('building'); link().build(); }, visit() { B.classList.remove('building'); if (House.on) { link().start(document.getElementById('pup')); House.where(false); lift(); } },
    where(i) { out.textContent = i ? 'Go outside' : 'Go inside'; },
    /** the phone's Back button. true: used */
    back() { if (!House.on) return false; if (B.classList.contains('building')) { const w = f.contentWindow; if (!(w.appBack && w.appBack())) House.visit(); } else House.close(); return true; },
    /** after the character is drawn */
    paint() { const l = link(); if (l) l.paint(); }, get walking() { const l = link(); return !!(l && l.moving); },
    async keep() { const c = link().shot(); await Whole.house(c); House.close(); await Whole.open(); X.note('This is our place now.'); },
    /** what someone said, when we're at the house. true: handled */
    take(t) { if (/^\s*(let'?s )?(go to|open|show me|visit|see) (my|the|our) (house|home)\b/i.test(t) && !House.on) { House.open(); return true; } if (!House.on) return false; if (/\b(leave|close) (the )?house\b/i.test(t)) { House.close(); return true; } if (/\bstay here\b/i.test(t)) { House.keep(); return true; } const r = link().tell(t); if (!r) return false; if (/come on in/i.test(r.say)) House.where(true); if (/out front/i.test(r.say)) House.where(false); X.say(t, r.say); return true; }
  };
  open_.onclick = () => House.open(); addEventListener('resize', () => House.on && lift());
})();
