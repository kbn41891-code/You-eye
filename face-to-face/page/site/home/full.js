/* Full screen: drop the tabs and tools to one slim bar at the bottom. Pull the bar up, or tap it, to bring them back */
if (typeof document !== 'undefined') (() => {
  const both = ['yard', 'app'].map(id => document.getElementById(id)), set = (el, on) => { if (el.classList.contains('full') === on) return; const st = el.querySelector('.stage'), shape = () => st.clientWidth / Math.max(1, st.clientHeight), was = shape(); el.classList.toggle('full', on); if (el.id === 'yard' && window.hb && was) hb.cam.r = Math.min(280, Math.max(.2, hb.cam.r * was / shape())); /* the same width stays in view */ el.querySelector('.fullbtn').setAttribute('aria-pressed', on); if (on) el.querySelector('.pull').focus({ preventScroll: true }); };
  for (const el of both) {
    const bar = el.querySelector('.pull'), tabs = el.querySelector('.tabs'); let y0 = null, at = null; el.querySelector('.fullbtn').onclick = () => set(el, !el.classList.contains('full')); const rest = () => { y0 = null; bar.style.transform = ''; };
    bar.onpointerdown = e => { y0 = e.clientY; bar.setPointerCapture?.(e.pointerId); }; bar.onpointermove = e => { if (y0 === null) return; const up = y0 - e.clientY; bar.style.transform = `translateY(${-Math.max(0, Math.min(36, up))}px)`; if (up > 36) { rest(); set(el, false); } }; bar.onpointerup = bar.onpointercancel = rest; bar.onclick = () => set(el, false);
    tabs.addEventListener('pointerdown', e => { at = [e.clientX, e.clientY]; }); addEventListener('pointermove', e => { if (at && e.clientY - at[1] > 28 && Math.abs(e.clientX - at[0]) < 40) { at = null; set(el, true); } }); for (const n of ['pointerup', 'pointercancel']) addEventListener(n, () => { at = null; }); tabs.addEventListener('click', e => { if (e.target.closest('button')) set(el, false); });
  }
  window.toolsUp = () => both.forEach(el => set(el, false)); window.pullSay = t => { both[0].querySelector('.pull span').textContent = t; };
})();
