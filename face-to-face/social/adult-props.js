// Original, stylized adult-accessory sprites. These are 2D overlays attached to the existing 3D skeleton.
(() => {
  'use strict';
  const install = () => {
  if (!window.Work || typeof Work.draw !== 'function') return;
  const assets = {
    adult_wand: {
      label: 'Wand massager', size: .30,
      svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 360"><defs><linearGradient id="g" x2="1"><stop stop-color="#303344"/><stop offset=".48" stop-color="#8991a8"/><stop offset="1" stop-color="#252938"/></linearGradient><linearGradient id="h"><stop stop-color="#d8b9d0"/><stop offset="1" stop-color="#8b5b85"/></linearGradient></defs><rect x="42" y="92" width="36" height="238" rx="18" fill="url(#g)" stroke="#c8cbd5" stroke-width="4"/><ellipse cx="60" cy="77" rx="45" ry="66" fill="url(#h)" stroke="#e7d6e5" stroke-width="5"/><rect x="50" y="265" width="20" height="12" rx="6" fill="#d9dce6"/><circle cx="60" cy="298" r="7" fill="#d8b9d0"/></svg>'
    },
    adult_bullet: {
      label: 'Compact massager', size: .16,
      svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 240"><defs><linearGradient id="g" x2="1"><stop stop-color="#303344"/><stop offset=".5" stop-color="#a7aabd"/><stop offset="1" stop-color="#34394b"/></linearGradient></defs><path d="M50 8 C78 8 89 38 78 72 L69 207 Q50 235 31 207 L22 72 C11 38 22 8 50 8Z" fill="url(#g)" stroke="#e0dce7" stroke-width="5"/><circle cx="50" cy="183" r="8" fill="#d9b4d1"/></svg>'
    },
    adult_ring: {
      label: 'Accessory ring', size: .18,
      svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 180"><defs><linearGradient id="g"><stop stop-color="#373b50"/><stop offset=".5" stop-color="#c5c8d6"/><stop offset="1" stop-color="#555a70"/></linearGradient></defs><circle cx="90" cy="90" r="58" fill="none" stroke="url(#g)" stroke-width="25"/><circle cx="90" cy="90" r="58" fill="none" stroke="#e4e1ec" stroke-opacity=".65" stroke-width="4"/><rect x="78" y="12" width="24" height="22" rx="7" fill="#9c6e98"/></svg>'
    },
    adult_cuff: {
      label: 'Soft cuff', size: .20,
      svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 140"><defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="#c7a4c2"/><stop offset=".5" stop-color="#70516f"/><stop offset="1" stop-color="#392e42"/></linearGradient></defs><rect x="12" y="28" width="176" height="84" rx="34" fill="url(#g)" stroke="#e6d5e5" stroke-width="6"/><path d="M32 43H168M32 97H168" stroke="#eadce8" stroke-opacity=".5" stroke-width="5"/><circle cx="100" cy="70" r="10" fill="#d7c5d9"/></svg>'
    }
  };
  const slots = Object.freeze({
    hand_left: { joint: 'wrist.L', offset: [0, 0, .025] },
    hand_right: { joint: 'wrist.R', offset: [0, 0, .025] },
    mouth: { joint: 'head', offset: [0, -.105, .115] },
    genital: { joint: 'root', offset: [0, -.20, .025] }
  });
  const ready = {};
  for (const [id, a] of Object.entries(assets)) {
    ready[id] = Work.draw(id, a.svg, a.size);
  }
  window.AdultPropAssets = Object.freeze({
    assets: Object.freeze(assets),
    slots,
    has(id) { return !!assets[id] && ready[id] === true; },
    list() { return Object.keys(assets).filter(id => ready[id] === true); }
  });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install, { once: true });
  else install();
})();