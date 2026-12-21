try { navigator.gamepadInputEmulation = 'gamepad'; } catch (e) {}   // Xbox browser: controller drives the game, not a mouse cursor
'use strict';
// SPREAD rebuild: core utilities, settings, input (Xbox controller, phone touch, keyboard) and generated audio.
const $ = id => document.getElementById(id);
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const lerp = (a, b, t) => a + (b - a) * t;
const rand = (a, b) => a + Math.random() * (b - a);
const sgn = v => v < 0 ? -1 : 1;
const smooth = t => t * t * (3 - 2 * t);
function hash(n) { n = Math.sin(n * 127.1 + 311.7) * 43758.5453; return n - Math.floor(n); }
function noise1(x) { const i = Math.floor(x), f = x - i; return lerp(hash(i), hash(i + 1), smooth(f)); }

// ---------- settings ----------
const SETTINGS_KEY = 'spread-rebuild-settings-v1', SAVE_KEY = 'spread-rebuild-save-v1';
const touchFirst = (() => { try { return matchMedia('(pointer:coarse)').matches && !matchMedia('(any-pointer:fine)').matches; } catch (e) { return false; } })();
const DEFAULTS = { controls: touchFirst ? 'phone' : 'controller', volume: 80, brightness: 100, water: 30, hints: true, binds: null, chosen: false };
function IS_XBOX_UA() { return /xbox/i.test(navigator.userAgent || ''); }
let settings = Object.assign({}, DEFAULTS);
try { Object.assign(settings, JSON.parse(localStorage.getItem(SETTINGS_KEY) || '{}')); } catch (e) {}
// automated test browsers draw WebGL in software, far slower than any console: they use the flat look unless a test asks for 3D
try { if (navigator.webdriver && !settings.gfx) settings.gfx = 'classic'; } catch (e) {}
// controls v3: no cursor mode; button maps learned from the controller itself (older maps came from the cursor mode and were wrong)
if (settings.controls === 'xbox') settings.controls = 'controller';
if (!(settings.controlsV >= 3)) { settings.controlsV = 3; settings.binds = null; settings.padChecked = false; settings.padMap = null; }
if (settings.controlsV === 3) { settings.controlsV = 4; settings.binds = null; }   // D-pad up / down became the group commands; the learned controller map is kept
function storeSettings() { try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings)); } catch (e) {} }

// ---------- input ----------
// Every source becomes a named token: 'gp:A' (controller, from the Gamepad API *or* the Xbox browser's
// converted key presses), 'k:Space' (keyboard), 'm:click' (a click on the game), 'x:back' (browser back).
// Actions are lists of tokens and can be rebound in Settings > Controller setup.
const IS_XBOX = /xbox/i.test(navigator.userAgent || '');
const PAD_NAMES = ['A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'View', 'Menu', 'LS', 'RS', 'Up', 'Down', 'Left', 'Right', 'Home'];
// The Xbox browser turns controller buttons into key presses (key codes 195-218, key names 'GamepadA' ...)
const XBOX_KEYCODES = { 195: 'A', 196: 'B', 197: 'X', 198: 'Y', 199: 'RB', 200: 'LB', 201: 'LT', 202: 'RT', 203: 'Up', 204: 'Down', 205: 'Left', 206: 'Right', 207: 'Menu', 208: 'View', 209: 'LS', 210: 'RS', 211: 'LSUp', 212: 'LSDown', 213: 'LSRight', 214: 'LSLeft', 215: 'RSUp', 216: 'RSDown', 217: 'RSRight', 218: 'RSLeft' };
const XBOX_KEYNAMES = { GamepadA: 'A', GamepadB: 'B', GamepadX: 'X', GamepadY: 'Y', GamepadRightShoulder: 'RB', GamepadLeftShoulder: 'LB', GamepadLeftTrigger: 'LT', GamepadRightTrigger: 'RT', GamepadDPadUp: 'Up', GamepadDPadDown: 'Down', GamepadDPadLeft: 'Left', GamepadDPadRight: 'Right', GamepadMenu: 'Menu', GamepadView: 'View', GamepadLeftThumbstick: 'LS', GamepadRightThumbstick: 'RS', GamepadLeftThumbstickUp: 'LSUp', GamepadLeftThumbstickDown: 'LSDown', GamepadLeftThumbstickRight: 'LSRight', GamepadLeftThumbstickLeft: 'LSLeft', GamepadRightThumbstickUp: 'RSUp', GamepadRightThumbstickDown: 'RSDown', GamepadRightThumbstickRight: 'RSRight', GamepadRightThumbstickLeft: 'RSLeft' };
const ACTIONS = [
  ['left', 'Move left'], ['right', 'Move right'], ['up', 'Up / climb'], ['down', 'Down / slam'],
  ['jump', 'Jump (also leaps onto a worker)'], ['interact', 'Infect / use'], ['hold', 'Leave or take back a host'],
  ['use', 'Use gear / mutation'], ['strike', 'Strike (hit, bite, swing a weapon)'], ['swap', 'Next host (to the right)'], ['swapBack', 'Previous host (to the left)'], ['zoomIn', 'Zoom in (control only who is on screen; cycles back out)'], ['zoomOut', 'Zoom out'], ['rally', 'Everyone follow me'], ['split', 'Split up: each host to its own job'], ['dash', 'Dash'], ['sprint', 'Run (or double-tap a direction)'], ['pause', 'Pause']
];
const BIND_DEFAULTS = {
  left: ['gp:Left', 'gp:LSLeft', 'k:ArrowLeft', 'k:KeyA'], right: ['gp:Right', 'gp:LSRight', 'k:ArrowRight', 'k:KeyD'],
  up: ['gp:LSUp', 'k:ArrowUp', 'k:KeyW'], down: ['gp:LSDown', 'k:ArrowDown', 'k:KeyS'],
  rally: ['gp:Up', 'k:Digit1', 'k:KeyG'], split: ['gp:Down', 'k:Digit2', 'k:KeyT'],
  jump: ['gp:A', 'k:Space'], interact: ['gp:X', 'k:KeyE', 'k:KeyX'],
  hold: ['gp:B', 'k:KeyQ', 'k:KeyB', 'x:back'], use: ['gp:Y', 'k:KeyF', 'k:KeyY'],
  strike: ['gp:RB', 'k:KeyR', 'k:KeyJ'], swap: ['gp:RS', 'k:KeyV', 'k:Tab'], swapBack: ['gp:LS', 'k:KeyZ'], zoomIn: ['gp:RSUp', 'gp:LT', 'k:Equal', 'k:NumpadAdd'], zoomOut: ['gp:RSDown', 'k:Minus', 'k:NumpadSubtract'],
  dash: ['gp:LB', 'k:KeyC'], sprint: ['gp:RT', 'k:ShiftLeft', 'k:ShiftRight'],
  pause: ['gp:LB+RB', 'gp:View', 'gp:Menu', 'k:KeyP', 'k:Enter', 'k:Escape']   // both bumpers together pause; View too, except on Xbox, where Edge takes View and ☰ for itself
};
// Xbox browser (cursor) mode: B arrives as Escape, so Escape means B; View also pauses.
const cursorMode = () => false;   // the cursor mode is gone: the controller drives the game directly
function defaultsFor(a) {
  const d = BIND_DEFAULTS[a];
  if (a === 'pause' && IS_XBOX_UA()) return d.filter(t => t !== 'gp:View');
  // the D-pad's up and down are the group commands when the controller reaches the game directly; when Edge only
  // sends it as arrow keys, they climb and drop like the stick would
  const live = typeof Input !== 'undefined' && Input.padLive && Input.padLive();
  if (!live && (a === 'up' || a === 'down')) return d.concat(a === 'up' ? ['gp:Up'] : ['gp:Down']);
  if (!live && (a === 'rally' || a === 'split')) return d.filter(t => !t.startsWith('gp:'));   // on Xbox, View makes Edge leave Game controls / go full screen
  if (!cursorMode()) return d;
  if (a === 'hold') return d.concat(['k:Escape']);
  if (a === 'pause') return d.filter(t => t !== 'k:Escape');
  return d;
}
// the name of the button for an action, as the player's own device shows it
function btnName(a) {
  const pad = settings.controls === 'phone' || (typeof Input !== 'undefined' && Input.usingPad && Input.usingPad());
  const b = bindsFor(a), t = pad ? b.find(k => k.startsWith('gp:') && !/^gp:(LS|RS)[A-Z]/.test(k)) : b.find(k => k.startsWith('k:'));
  if (!t) return a === 'interact' ? 'X' : a === 'jump' ? 'A' : '?';
  const v = t.slice(t.indexOf(':') + 1);
  return pad ? ({ Up: 'D-pad ↑', Down: 'D-pad ↓', Left: 'D-pad ←', Right: 'D-pad →', 'LB+RB': 'LB + RB' }[v] || v) : v.replace(/^Key|^Arrow|^Digit/, '').replace(/^Shift(Left|Right)$/, 'Shift').replace('Escape', 'Esc');
}
function bindsFor(a) { const b = settings.binds && settings.binds[a]; return Array.isArray(b) && b.length ? b : defaultsFor(a); }
function tokenLabel(t) {
  if (!t) return '?';
  const [k, v] = [t.slice(0, t.indexOf(':')), t.slice(t.indexOf(':') + 1)];
  if (k === 'gp') return ({ LSLeft: 'Left stick ←', LSRight: 'Left stick →', LSUp: 'Left stick ↑', LSDown: 'Left stick ↓', RSLeft: 'Right stick ←', RSRight: 'Right stick →', RSUp: 'Right stick ↑', RSDown: 'Right stick ↓', Up: 'D-pad ↑', Down: 'D-pad ↓', Left: 'D-pad ←', Right: 'D-pad →', Menu: '☰ Menu', View: '⧉ View', 'LB+RB': 'LB + RB' })[v] || v;
  if (k === 'k') return 'Key ' + v.replace(/^Key|^Arrow/, '').replace('Left', ' left').replace('Right', ' right');
  if (k === 'm') return 'Cursor click';
  if (k === 'x') return 'Browser back';
  return t;
}

const Input = (() => {
  const keys = new Set(), pressed = new Set(), prev = {};
  const log = []; let capture = null;
  const note = s => { log.unshift(s); if (log.length > 6) log.length = 6; };
  const tokensOf = e => {
    const t = [];
    // On Xbox, Edge can hand the controller to the page as plain keys: the D-pad as arrow keys, A as Enter,
    // B as Escape / Back. Read those as the controller buttons they came from, never as keyboard shortcuts.
    if (IS_XBOX_UA()) { const pad = { ArrowUp: 'Up', ArrowDown: 'Down', ArrowLeft: 'Left', ArrowRight: 'Right', Enter: 'A', NumpadEnter: 'A', Escape: 'B', Backspace: 'B', BrowserBack: 'B', GoBack: 'B' }[e.code || e.key] || { Enter: 'A', Escape: 'B', ArrowUp: 'Up', ArrowDown: 'Down', ArrowLeft: 'Left', ArrowRight: 'Right' }[e.key];
      if (pad && !XBOX_KEYNAMES[e.key]) { t.push('gp:' + pad); return t; } }
    if (e.code) t.push('k:' + e.code);
    const name = XBOX_KEYNAMES[e.key] || XBOX_KEYCODES[e.keyCode];
    if (name) t.push('gp:' + name);
    if (!e.code && !name && e.key) t.push('k:' + e.key);
    return t;
  };
  const down = t => { if (!keys.has(t)) { pressed.add(t); if (capture) capture(t); } keys.add(t); };
  addEventListener('keydown', e => {
    if (e.target && /^(text|number|select-one)$/.test(e.target.type)) return;
    const t = tokensOf(e);
    note(`key ${e.key || '?'}${e.code ? ' / ' + e.code : ''} (${e.keyCode})`);
    if (t.length) e.preventDefault();          // keep the browser from scrolling, going back or moving focus
    for (const x of t) down(x);
    Sound.unlock();
  }, true);
  addEventListener('keyup', e => { for (const x of tokensOf(e)) keys.delete(x); }, true);
  addEventListener('blur', () => keys.clear());
  addEventListener('pointerdown', () => Sound.unlock());

  // The Xbox browser's B button can act as "back": catch it here so it never leaves the game.
  let backArmed = false;
  function armBack() {
    if (backArmed || !IS_XBOX_UA()) return; backArmed = true;   // on Xbox, B must never take the browser back out of the game
    try { history.pushState({ spread: 1 }, ''); } catch (e) {}
    addEventListener('popstate', () => {
      note('browser back'); pressed.add('x:back'); if (capture) capture('x:back'); try { history.pushState({ spread: 1 }, ''); } catch (e) {}
    });
  }
  if (typeof setTimeout === 'function') setTimeout(armBack, 0);
  // Cursor (the Xbox browser moves one with the left stick): a click on the game counts as a button,
  // and with "Steer with cursor" the hive walks toward wherever the cursor is.
  const cursor = { x: 0, y: 0, moved: 0 }, clicks = []; let clickT = 0;
  addEventListener('pointermove', e => { if (e.pointerType === 'touch') return; cursor.x = e.clientX; cursor.y = e.clientY; cursor.moved = performance.now(); }, true);
  addEventListener('pointerdown', e => {
    if (e.pointerType === 'touch') return;
    const id = e.target && e.target.id, onGame = id === 'scene' || id === 'game' || id === 'stickZone' || ((id === 'panel' || (e.target.tagName === 'SECTION' && e.target.parentElement && e.target.parentElement.id === 'panel')) && UI.screen === 'pause');
    // menus: A (a click) that lands on nothing clickable chooses the highlighted option
    if (!onGame && typeof UI !== 'undefined' && UI.screen !== 'play' && e.target && e.target.closest && !e.target.closest('button,input,select,label,a,textarea')) {
      note('click in menu: choose highlighted'); pressed.add('m:menuclick'); e.preventDefault();
    }
    if (capture && !onGame && typeof UI !== 'undefined' && UI.screen === 'padcheck') { capture('m:click'); e.preventDefault(); return; }   // button check: A may arrive as a click
    if (onGame) { note('click on game'); pressed.add('m:click'); clicks.push({ x: e.clientX, y: e.clientY }); if (clicks.length > 4) clicks.shift(); clickT = performance.now(); if (capture) { capture('m:click'); e.preventDefault(); } }
  }, true);

  // phone touch layer: floating joystick on the left half, A / X / B and pause on the right
  const touch = { id: null, ox: 0, oy: 0, x: 0, y: 0, run: false, taps: new Set(), held: new Set() };
  function setupTouch() {
    const zone = $('stickZone'), knob = $('stickKnob'), base = $('stickBase');
    if (!zone || !zone.addEventListener) return;
    const R = 58;
    const place = e => {
      let dx = e.clientX - touch.ox, dy = e.clientY - touch.oy; const d = Math.hypot(dx, dy), k = d > R ? R / d : 1; dx *= k; dy *= k;
      touch.x = Math.abs(dx / R) < .12 ? 0 : dx / R; touch.y = Math.abs(dy / R) < .35 ? 0 : -dy / R;
      // run on a phone: push the thumb out past the ring (the ring lights up red); back inside it walks
      touch.run = Math.abs(e.clientX - touch.ox) > R * 1.25; base.classList.toggle('run', touch.run);
      knob.style.transform = `translate(${dx}px,${dy}px)`;
    };
    zone.addEventListener('pointerdown', e => {
      if (touch.id !== null) return; touch.id = e.pointerId; touch.ox = e.clientX; touch.oy = e.clientY;
      base.style.left = e.clientX + 'px'; base.style.top = e.clientY + 'px'; base.classList.add('live');
      try { zone.setPointerCapture(e.pointerId); } catch (err) {} place(e); e.preventDefault(); Sound.unlock();
    });
    zone.addEventListener('pointermove', e => { if (e.pointerId === touch.id) { place(e); e.preventDefault(); } });
    const end = e => { if (e.pointerId !== touch.id) return; touch.id = null; touch.x = touch.y = 0; touch.run = false; knob.style.transform = ''; base.classList.remove('live', 'run'); };
    zone.addEventListener('pointerup', end); zone.addEventListener('pointercancel', end);
    for (const b of document.querySelectorAll('[data-tap]')) {
      b.addEventListener('pointerdown', e => { touch.taps.add(b.dataset.tap); touch.held.add(b.dataset.tap); b.classList.add('down'); e.preventDefault(); e.stopPropagation(); Sound.unlock(); });
      for (const v of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(v, () => { b.classList.remove('down'); touch.held.delete(b.dataset.tap); });
    }
  }

  // Gamepad API: prefer a standard-layout pad, follow the one last pressed, calibrate each axis's rest.
  const rest = new Map(); let lastPad = null, padMode = 'none';
  function pickPad() {
    let pads = [];
    try { pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(p => p && p.connected !== false) : []; } catch (e) { pads = []; }
    if (!pads.length) return null;
    const std = pads.filter(p => p.mapping === 'standard'), pool = std.length ? std : pads;
    const active = pool.find(p => p.buttons.some(b => b && b.pressed));
    if (active) lastPad = active.index;
    return pool.find(p => p.index === lastPad) || pool[0];
  }
  function axis(p, i) {
    if (!p || !p.axes || p.axes.length <= i) return 0;
    const v = +p.axes[i] || 0, k = p.index + ':' + i;
    if (!rest.has(k)) rest.set(k, { base: Math.abs(v) > .3 ? v : 0 });
    const r = rest.get(k);
    if (Math.abs(v) < .1) r.base = 0;   // once it passes the centre it is an ordinary stick
    const d = v - r.base;
    return Math.abs(d) < .2 ? 0 : clamp(d, -1, 1);
  }
  const pressedB = b => !!(b && (b.pressed || b.value > .5));
  const dz = v => Math.abs(v) < .2 ? 0 : clamp(v, -1, 1);
  // a learned source: a raw button, or an axis held near a value (triggers and D-pads can be axes)
  function srcOn(p, src) {
    if (!src) return false;
    if (src.k === 'b') return pressedB(p.buttons[src.i]);
    const v = +p.axes[src.i] || 0;
    if (Math.abs(src.r) > 1.05) {   // a D-pad reported as one "hat" axis: eight positions from -1 (up) clockwise, rest outside the range
      if (Math.abs(v) > 1.05) return false;
      const at = Math.round((v + 1) * 3.5) & 7, want = Math.round((src.v + 1) * 3.5) & 7, d = Math.abs(at - want);
      return Math.min(d, 8 - d) <= 1;   // diagonals count for both directions
    }
    return Math.abs(v - src.r) > .4 && Math.abs(v - src.v) < Math.max(.3, Math.abs(src.v - src.r) * .45);
  }
  function padMapFor(p) { const M = settings.padMap; return M && M.v === 1 && (!M.id || M.id === p.id) ? M : null; }
  function raw() { const p = pickPad(); return p ? { id: p.id, mapping: p.mapping, buttons: p.buttons.map(pressedB), axes: Array.from(p.axes || [], v => +v || 0) } : null; }
  let bumpWait = {}, chordOn = false, chordSent = false;
  let padLive = false, prevAxis = 0, prevAxisX = 0, sim = null, tapDir = 0, tapLast = 0, tapT = -1e9, tapRun = 0;
  const steerOn = () => cursorMode();
  function read() {
    if (sim) { const r = Object.assign({ x: 0, y: 0, jumpHeld: true, strike: false, swap: false, swapBack: false, rally: false, split: false, zoomIn: false, zoomOut: false, dash: false, jump: false, interact: false, hold: false, use: false, sprint: false, pause: false, nav: 0, adjust: 0, confirm: false, back: false }, sim()); return r; }
    const p = pickPad();
    const held = new Set(keys), edges = new Set(pressed);
    // controller buttons and stick directions as tokens
    let lx = 0, ly = 0;
    if (p) {
      // Buttons by name. A controller that reports the standard layout is read as it is. Any other layout
      // (Edge on Xbox can report one) is read through the map the Button check learned from it; until then
      // its buttons are only numbers, so nothing it sends can be mistaken for a stick or a D-pad.
      const M = padMapFor(p), named = {};
      if (M) { for (const name in M.b) named[name] = srcOn(p, M.b[name]); }
      else p.buttons.forEach((b, i) => { const name = p.mapping === 'standard' ? (PAD_NAMES[i] || 'B' + i) : 'B' + i; named[name] = named[name] || pressedB(b); });
      for (const name in named) { const t = 'gp:' + name, v = named[name]; if (v) { held.add(t); if (!prev[t]) { edges.add(t); if (capture) capture(t); note('controller ' + name); } } prev[t] = v; }
      const st = (k, dflt) => M && M[k] ? dz(M[k].s * (+p.axes[M[k].i] || 0)) : (p.mapping === 'standard' || !M ? axis(p, dflt) : 0);
      lx = st('lx', 0); ly = st('ly', 1);
      const rx = st('rx', 2), ry = st('ry', 3);
      for (const [t, v] of [['gp:LSLeft', lx < -.5], ['gp:LSRight', lx > .5], ['gp:LSUp', ly < -.5], ['gp:LSDown', ly > .5], ['gp:RSLeft', rx < -.5], ['gp:RSRight', rx > .5], ['gp:RSUp', ry < -.5], ['gp:RSDown', ry > .5]]) {
        if (v) { held.add(t); if (!prev[t]) { edges.add(t); if (capture) capture(t); } } prev[t] = v;
      }
      padMode = 'game';
      if (p.buttons.some(pressedB) || Math.abs(lx) > .5 || Math.abs(ly) > .5) { if (!padLive) note('controller input reaches the game directly'); padLive = true; }   // real input through the Gamepad API (Edge: Game controls on)
    }
    // both bumpers together: a pause that Edge never takes. A bumper alone waits 70 ms before it counts,
    // so the chord does not also dash or strike.
    { const nowT = performance.now();
      for (const [t, o] of [['gp:LB', 'gp:RB'], ['gp:RB', 'gp:LB']]) if (edges.has(t)) { edges.delete(t); if (held.has(o) && bumpWait[o]) { bumpWait[o] = 0; chordOn = true; } else bumpWait[t] = nowT; }
      if (chordOn && !(held.has('gp:LB') && held.has('gp:RB'))) chordOn = false;
      if (chordOn && !chordSent) { edges.add('gp:LB+RB'); held.add('gp:LB+RB'); chordSent = true; if (capture) capture('gp:LB+RB'); }
      if (!chordOn) chordSent = false;
      for (const t of ['gp:LB', 'gp:RB']) if (bumpWait[t] && nowT - bumpWait[t] > 70) { bumpWait[t] = 0; if (!chordOn) edges.add(t); }
    }
    for (const t of keys) if (t.startsWith('gp:') && padMode !== 'game') padMode = 'browser';
    const H = a => bindsFor(a).some(t => held.has(t)), E = a => bindsFor(a).some(t => edges.has(t));
    // movement: analog stick first (if it reaches the page), then any bound buttons / keys, then touch, then cursor
    let x = 0, y = 0, sprint = H('sprint');
    const dx = (H('right') ? 1 : 0) - (H('left') ? 1 : 0), dy = (H('up') ? 1 : 0) - (H('down') ? 1 : 0);
    if (Math.abs(lx) > .16) { const k = clamp((Math.abs(lx) - .16) / .78, 0, 1); x = sgn(lx) * k * (.55 + .45 * k); }
    else if (dx) x = dx;
    else if (touch.x) { x = touch.x; }
    // run: double-tap a direction (stick, D-pad, keys or touch) and keep holding it; or hold the run button
    { const rx0 = Math.abs(lx) > .16 ? lx : x, dir = rx0 > .5 ? 1 : rx0 < -.5 ? -1 : 0, now = performance.now();   // the run tap reads the raw stick, not the walking curve
      if (dir && dir !== tapDir) { if (dir === tapLast && now - tapT < 320) tapRun = dir; tapLast = dir; tapT = now; }
      if (!dir && Math.abs(rx0) < .2) { if (tapRun && tapDir) tapT = now; tapRun = 0; }
      if (dir && tapRun && dir !== tapRun) tapRun = 0;
      tapDir = dir; if (tapRun) sprint = true; if (touch.run && touch.x) sprint = true; }
    const fromCursor = false;   // cursor steering happens in the game (willStep), in world space
    if (Math.abs(ly) > .35) y = -ly; else if (dy) y = dy; else y = touch.y;
    // menus
    const axisNav = ly < -.55 ? -1 : ly > .55 ? 1 : 0, axisEdge = axisNav !== prevAxis ? axisNav : 0; prevAxis = axisNav;
    const axisAdj = lx < -.6 ? -1 : lx > .6 ? 1 : 0, adjEdge = axisAdj !== prevAxisX ? axisAdj : 0; prevAxisX = axisAdj;
    const t = touch.taps;
    const r = {
      x, y, sprint: sprint || t.has('F'), fromCursor,
      jump: E('jump') || t.has('A'),
      jumpHeld: H('jump') || touch.held.has('A') || (bindsFor('jump').includes('m:click') && performance.now() - clickT < 260),
      dash: E('dash') || t.has('D'),
      strike: E('strike') || t.has('S'),
      swap: E('swap'), swapBack: E('swapBack'), rally: UI.screen === 'play' && E('rally'), split: UI.screen === 'play' && E('split'), zoomIn: E('zoomIn'), zoomOut: E('zoomOut'),
      // (up on the keyboard also uses things; up on a stick never does, so a nudge on the stick cannot infect anyone)
      interact: E('interact') || t.has('X'),   // only the infect / use button infects: never up, on any device
      hold: E('hold') || t.has('B'),
      use: E('use') || t.has('Y'),
      pause: E('pause') || t.has('P'),
      nav: E('up') || edges.has('gp:Up') ? -1 : E('down') || edges.has('gp:Down') ? 1 : axisEdge,
      adjust: E('right') || edges.has('gp:Right') ? 1 : E('left') || edges.has('gp:Left') ? -1 : adjEdge,
      adjustHeld: axisAdj,
      confirm: t.has('A') || edges.has('m:menuclick') || edges.has('gp:A') || edges.has('k:Enter') || edges.has('k:Space') || (E('jump') && !edges.has('m:click')),
      back: edges.has('gp:B') || edges.has('gp:View') || edges.has('k:Escape') || edges.has('k:Backspace') || edges.has('x:back') || E('hold'),
      pad: !!p || padMode === 'browser', padId: p ? p.id : padMode === 'browser' ? 'Xbox browser buttons' : ''
    };
    pressed.clear(); t.clear();
    return r;
  }
  // rumble: both motors through the Gamepad API where the browser offers it (Edge on Xbox does); never more than one pulse in flight
  let rumbleUntil = 0, rumbleLvl = 0;
  function rumble(strong, weak = strong * .6, ms = 120) {
    if (settings.rumble === false) return;
    const nowT = performance.now(), lvl = Math.max(strong, weak);
    if (nowT < rumbleUntil && lvl <= rumbleLvl) return;
    rumbleUntil = nowT + ms; rumbleLvl = lvl;
    try {
      const p = pickPad(); if (!p) return;
      const a = p.vibrationActuator || (p.hapticActuators && p.hapticActuators[0]);
      if (!a) return;
      if (a.playEffect) a.playEffect('dual-rumble', { duration: ms, strongMagnitude: clamp(strong, 0, 1), weakMagnitude: clamp(weak, 0, 1) }).catch(() => {});
      else if (a.pulse) a.pulse(clamp(lvl, 0, 1), ms);
    } catch (e) {}
  }
  return {
    read, setupTouch, rumble, setSim: f => { sim = f; }, usingPad: () => padMode !== 'none', padLive: () => padLive, raw, keys, log, lead: null, aim: null, hold: false, cursor, clicks, steerOn,
    mode: () => padMode, armBack,
    capture: f => { capture = f; }   // Controller setup: receive the next token pressed
  };
})();

// ---------- audio: everything is synthesised, no sampled assets ----------
const Sound = (() => {
  let ac = null, master, muffle, comp, noiseBuf, brownBuf;
  const loops = {};
  let lastStep = 0;
  function unlock() {
    if (!ac) {
      try { ac = new (window.AudioContext || window.webkitAudioContext)(); build(); } catch (e) { ac = null; return; }
    }
    if (ac.state === 'suspended' && ac.resume) ac.resume().catch(() => {});
  }
  function makeNoise(len, brown) {
    const b = ac.createBuffer(1, ac.sampleRate * len, ac.sampleRate), d = b.getChannelData(0); let last = 0;
    for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; if (brown) { last = (last + .02 * w) / 1.02; d[i] = last * 3.5; } else d[i] = w; }
    return b;
  }
  function loop(name, buf, filterType, freq, q, gainV) {
    const src = ac.createBufferSource(); src.buffer = buf; src.loop = true;
    const f = ac.createBiquadFilter(); f.type = filterType; f.frequency.value = freq; f.Q.value = q;
    const g = ac.createGain(); g.gain.value = gainV;
    src.connect(f).connect(g).connect(master); src.start();
    loops[name] = { src, f, g };
  }
  function osc(name, type, freq, gainV, through) {
    const o = ac.createOscillator(); o.type = type; o.frequency.value = freq;
    const g = ac.createGain(); g.gain.value = gainV;
    if (through) { const f = ac.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = through; o.connect(f).connect(g); } else o.connect(g);
    g.connect(master); o.start(); loops[name] = { o, g };
  }
  function build() {
    master = ac.createGain(); master.gain.value = 0;
    muffle = ac.createBiquadFilter(); muffle.type = 'lowpass'; muffle.frequency.value = 18000;
    comp = ac.createDynamicsCompressor();
    master.connect(muffle).connect(comp).connect(ac.destination);
    noiseBuf = makeNoise(2, false); brownBuf = makeNoise(4, true);
    loop('vent', brownBuf, 'bandpass', 320, .7, .16);
    loop('room', brownBuf, 'lowpass', 120, .5, .22);
    osc('hum', 'sine', 50, .018); osc('hum2', 'sine', 100.4, .008);
    loop('grind', noiseBuf, 'lowpass', 260, 2, 0); osc('grindTone', 'sawtooth', 37, 0, 180);
    loop('water', noiseBuf, 'bandpass', 650, 3, 0);
    loop('fire', noiseBuf, 'lowpass', 900, .8, 0);
    loop('rain', noiseBuf, 'highpass', 2600, .4, 0);
    loop('wind', noiseBuf, 'bandpass', 420, .5, 0); osc('maghum', 'sawtooth', 60, 0, 260);
    osc('alarm', 'square', 620, 0, 1400);
    osc('beat', 'sine', 46, 0);
  }
  function level(name, v, tc = .25) { if (ac && loops[name]) loops[name].g.gain.setTargetAtTime(v, ac.currentTime, tc); }
  function update(env) {
    if (!ac) return;
    const now = ac.currentTime, vol = settings.volume / 100;
    master.gain.setTargetAtTime(env.on ? vol * .9 : 0, now, .3);
    muffle.frequency.setTargetAtTime(env.underwater ? 520 : 18000, now, .15);
    level('vent', env.indoor ? .16 : .04); level('room', env.indoor ? .22 : .08);
    level('hum', env.indoor ? .018 : 0); level('hum2', env.indoor ? .008 : 0);
    level('grind', env.grind * .5); level('grindTone', env.grind * .05);
    level('water', env.water * .18); level('fire', env.fire * .5); level('rain', env.rain * .22);
    level('wind', (env.wind || 0) * .32); level('maghum', (env.hum || 0) * .06);
    if (loops.alarm) { loops.alarm.o.frequency.setTargetAtTime(env.alarm && Math.floor(now * 1.6) % 2 ? 480 : 620, now, .01); level('alarm', env.alarm ? .035 : 0, .05); }
    if (loops.beat) { const pulse = (now * 1.1) % 1 < .12 || ((now * 1.1) % 1 > .22 && (now * 1.1) % 1 < .3); level('beat', env.lonely && pulse ? .25 : 0, .02); }
  }
  function burst(filterType, freq, dur, vol, rate = 1, pan = 0, sweep = 0) {
    if (!ac) return;
    try {
      const now = ac.currentTime, s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain();
      s.buffer = noiseBuf; s.playbackRate.value = rate; f.type = filterType; f.frequency.setValueAtTime(freq, now);
      if (sweep) f.frequency.exponentialRampToValueAtTime(Math.max(40, freq * sweep), now + dur);
      g.gain.setValueAtTime(vol, now); g.gain.exponentialRampToValueAtTime(.0008, now + dur);
      let out = s.connect(f).connect(g);
      if (ac.createStereoPanner) { const p = ac.createStereoPanner(); p.pan.value = clamp(pan, -.9, .9); out = out.connect(p); }
      out.connect(master); s.start(now, Math.random() * 1.5); s.stop(now + dur + .05);
    } catch (e) {}
  }
  function tone(type, f0, f1, dur, vol, pan = 0) {
    if (!ac) return;
    try {
      const now = ac.currentTime, o = ac.createOscillator(), g = ac.createGain(); o.type = type;
      o.frequency.setValueAtTime(f0, now); o.frequency.exponentialRampToValueAtTime(Math.max(12, f1), now + dur);
      g.gain.setValueAtTime(vol, now); g.gain.exponentialRampToValueAtTime(.0008, now + dur);
      let out = o.connect(g);
      if (ac.createStereoPanner) { const p = ac.createStereoPanner(); p.pan.value = clamp(pan, -.9, .9); out = out.connect(p); }
      out.connect(master); o.start(now); o.stop(now + dur + .05);
    } catch (e) {}
  }
  const fx = {
    step(pan, wet, heavy, crowd) {
      if (!ac || ac.currentTime - lastStep < .03) return; lastStep = ac.currentTime;
      const v = (.05 + heavy * .05) / Math.sqrt(Math.max(1, crowd));
      burst('lowpass', wet ? 360 : 700 + heavy * 300, wet ? .22 : .13, v * (wet ? .8 : 1), wet ? .5 : rand(.8, 1.1), pan);
      if (wet) burst('bandpass', 900, .25, v * .6, .7, pan);
    },
    land(pan, amt) { burst('lowpass', 500, .35, .12 + amt * .15, .6, pan); },
    infect(pan) { burst('bandpass', 1400, .5, .16, .7, pan, .25); tone('sine', 140, 48, .5, .12, pan); },
    twitch(pan) { burst('highpass', 1800, .12, .05, 1.3, pan); },
    grinder(pan) { burst('lowpass', 1200, 1.2, .5, .5, pan, .15); burst('bandpass', 300, 1.4, .4, .4, pan); tone('sawtooth', 90, 30, 1.2, .2, pan); },
    splat(pan) { burst('bandpass', 700, .4, .18, .6, pan, .4); },
    collapse(pan, wet) { burst('lowpass', wet ? 260 : 380, .6, wet ? .1 : .2, .5, pan); tone('sine', 70, 35, .4, .08, pan); },
    fireBurst(pan) { burst('lowpass', 1600, 1.0, .22, .9, pan, .4); },
    burn(pan) { burst('highpass', 900, 1.2, .22, .6, pan, .5); },
    shove(pan) { burst('lowpass', 900, .18, .2, 1, pan); tone('triangle', 220, 120, .1, .05, pan); },
    clank(pan) { tone('triangle', 180, 90, .5, .12, pan); burst('bandpass', 2400, .3, .08, 1, pan); },
    machine(pan) { tone('sawtooth', 55, 40, 1.6, .1, pan); burst('lowpass', 300, 1.6, .2, .5, pan); },
    valve(pan) { burst('bandpass', 500, .3, .07, .6, pan); },
    splash(pan) { burst('bandpass', 1100, .6, .16, .8, pan, .4); },
    drip() { tone('sine', rand(900, 1500), 400, .12, .02, rand(-.6, .6)); },
    ui() { tone('triangle', 330, 260, .08, .04); },
    shoot(pan) { burst('bandpass', 1800, .25, .25, 1.4, pan, .3); tone('sawtooth', 420, 90, .2, .08, pan); },
    zap(pan) { burst('highpass', 2600, .45, .2, 1.6, pan); tone('square', 900, 300, .35, .05, pan); },
    gust(pan) { burst('bandpass', 700, .8, .22, .8, pan, .3); },
    boom(pan) { burst('lowpass', 700, 1.1, .5, .45, pan, .2); tone('sine', 90, 28, .9, .3, pan); },
    boing(pan) { tone('sine', 160, 520, .28, .12, pan); tone('triangle', 90, 300, .22, .05, pan); },
    glass(pan, big) { burst('highpass', 3200, big ? .9 : .25, big ? .3 : .14, 1.2, pan, .3); tone('triangle', 2400, 1800, .15, .04, pan); if (big) burst('bandpass', 900, .8, .2, .7, pan, .4); },
    roar(pan) { tone('sawtooth', 110, 55, .9, .14, pan); burst('lowpass', 600, .9, .2, .4, pan, .3); },
    press(pan) { burst('lowpass', 400, .5, .45, .5, pan); tone('triangle', 60, 30, .4, .22, pan); burst('bandpass', 2600, .2, .1, 1, pan); },
    push(pan) { burst('lowpass', 220, .25, .06, .5, pan); },
    // the facility PA: a two-note chime, then a muffled voice through a ceiling speaker (syllables of filtered noise)
    pa(n = 10) { if (!ac) return; tone('sine', 660, 660, .35, .05); setTimeout(() => tone('sine', 523, 523, .5, .05), 330);
      for (let i = 0; i < n; i++) setTimeout(() => { burst('bandpass', rand(500, 1100), rand(.09, .18), .05, rand(.6, .9), 0); if (Math.random() < .5) burst('bandpass', rand(1600, 2400), .06, .015, 1, 0); }, 900 + i * rand(110, 170)); },
    alarmHit(pan) { if (!ac) return; tone('square', 880, 880, .25, .05, pan); setTimeout(() => tone('square', 660, 660, .25, .05, pan), 260); }
  };
  return { unlock, update, fx, get ready() { return !!ac; } };
})();
