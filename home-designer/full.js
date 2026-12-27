/* Full screen: drop the tabs and tools to one slim bar at the bottom. Pull the bar up, or tap it, to bring them back */
if (typeof document !== 'undefined') (() => {
  const both = ['yard', 'app'].map(id => document.getElementById(id)), set = (el, on) => { if (el.classList.contains('full') === on) return; const st = el.querySelector('.stage'), shape = () => st.clientWidth / Math.max(1, st.clientHeight), was = shape(); el.classList.toggle('full', on); if (el.id === 'yard' && window.hb && was) hb.cam.r = Math.min(280, Math.max(.2, hb.cam.r * was / shape())); /* the same width stays in view */ el.querySelector('.fullbtn').setAttribute('aria-pressed', on); if (on) el.querySelector('.pull').focus({ preventScroll: true }); };
  for (const el of both) {
    const bar = el.querySelector('.pull'), tabs = el.querySelector('.tabs'); el.querySelector('.drop').onclick = () => set(el, true); let y0 = null, at = null; el.querySelector('.fullbtn').onclick = () => set(el, !el.classList.contains('full')); const rest = () => { y0 = null; bar.style.transform = ''; };
    bar.onpointerdown = e => { y0 = e.clientY; bar.setPointerCapture?.(e.pointerId); }; bar.onpointermove = e => { if (y0 === null) return; const up = y0 - e.clientY; bar.style.transform = `translateY(${-Math.max(0, Math.min(36, up))}px)`; if (up > 36) { rest(); set(el, false); } }; bar.onpointerup = bar.onpointercancel = rest; bar.onclick = () => set(el, false);
    tabs.addEventListener('pointerdown', e => { at = [e.clientX, e.clientY]; }); addEventListener('pointermove', e => { if (at && e.clientY - at[1] > 28 && Math.abs(e.clientX - at[0]) < 40) { at = null; set(el, true); } }); for (const n of ['pointerup', 'pointercancel']) addEventListener(n, () => { at = null; }); tabs.addEventListener('click', e => { if (e.target.closest('button')) set(el, false); });
  }
  window.toolsUp = () => both.forEach(el => set(el, false)); window.pullSay = t => { both[0].querySelector('.pull span').textContent = t; both[0].querySelector('.drop span').textContent = /^Pull up/.test(t) ? 'Tools' : t.replace(/: pull up.*$/, ''); };
})();
/* A Close button at the top of every menu. Menus are redrawn often, so it is put back whenever one is */
if (typeof document !== 'undefined') (() => {
  const X = '<svg class="i" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg>', seen = new WeakSet();
  const put = d => { if (d.firstElementChild?.classList.contains('shutrow') || !d.firstElementChild) return; const row = document.createElement('div'), b = document.createElement('button'), r = document.createElement('button'); row.className = 'shutrow'; r.type = b.type = 'button'; r.className = 'meter'; b.className = 'shutx'; b.innerHTML = X + 'Close'; b.onclick = e => { e.stopPropagation(); d.close(); }; if (d.id !== 'meter-dlg') row.append(r); row.append(b); d.prepend(row); meter.paint(); };
  const look = () => document.querySelectorAll('body>dialog').forEach(d => { if (seen.has(d)) return; seen.add(d); new MutationObserver(() => put(d)).observe(d, { childList: true }); put(d); });
  new MutationObserver(look).observe(document.body, { childList: true }); look();
})();
