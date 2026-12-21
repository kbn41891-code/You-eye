'use strict';
// SPREAD rebuild: menus, controller navigation, main loop.
const UI = { screen: 'menu', index: 0, last: '' };
const MENUS = {
  menu: ['new', 'outbreak', 'continue', 'settings', 'editorBtn'],
  pause: ['resume', 'restart', 'newRun', 'tune', 'mainMenu', 'layoutBtn'],
  editor: [],
  settings: ['controls', 'padCheckBtn', 'padSetup', 'volume', 'brightness', 'water', 'hints', 'speak', 'rumble', 'gfx3d', 'showInput', 'resetTuning', 'back'],
  pad: [],
  howto: ['howPad', 'howPhone'],
  finish: ['again', 'nextRun', 'exit'],
  brief: ['briefGo', 'briefReroll', 'briefBack']
};
const SLIDERS = { volume: 5, brightness: 5, water: 1 };
let settingsFrom = 'menu';

function show(screen) {
  UI.screen = screen;
  $('menu').classList.toggle('hidden', screen !== 'menu');
  $('panel').classList.toggle('hidden', screen !== 'pause' && screen !== 'settings' && screen !== 'pad');
  $('padActions').classList.toggle('hidden', screen !== 'pad'); if (screen === 'pad') PadSetup.build();
  $('finish').classList.toggle('hidden', screen !== 'finish');
  $('brief').classList.toggle('hidden', screen !== 'brief');
  $('howto').classList.toggle('hidden', screen !== 'howto');
  $('padCheck').classList.toggle('hidden', screen !== 'padcheck');
  $('editor').classList.toggle('hidden', screen !== 'editor');
  $('hud').classList.toggle('hidden', screen !== 'play' || !LV || LV.mode !== 'outbreak');
  $('tapY').classList.toggle('hidden', !LV || LV.mode !== 'outbreak');
  $('newRun').classList.toggle('hidden', !LV || LV.mode !== 'outbreak');
  $('newRun').disabled = !LV || LV.mode !== 'outbreak';
  $('pauseActions').classList.toggle('hidden', screen !== 'pause');
  if (screen === 'pause') drawPadCard();
  $('panel').classList.toggle('pausing', screen === 'pause');
  $('settingActions').classList.toggle('hidden', screen !== 'settings');
  $('panelTitle').textContent = screen === 'settings' ? 'Settings' : screen === 'pad' ? 'Controller setup' : 'Menu';
  $('continue').disabled = !storySave();
  $('game').classList.toggle('playing', screen === 'play');
  $('game').classList.toggle('planning', screen === 'plan');
  UI.index = 0; highlight();
}
// the highlight follows the cursor when it rests on an option
addEventListener('pointerover', e => {
  const el = e.target && e.target.closest && e.target.closest('button,label,select,input'); if (!el) return;
  const id = el.id || (el.querySelector && el.querySelector('input,select') ? el.querySelector('input,select').id : '');
  const i = items().indexOf(id); if (i >= 0 && i !== UI.index) { UI.index = i; highlight(); }
});
function items() { return (MENUS[UI.screen] || []).filter(id => $(id) && !$(id).disabled); }
function highlight() {
  for (const ids of Object.values(MENUS)) for (const id of ids) { const el = $(id); if (el) (el.tagName === 'INPUT' || el.tagName === 'SELECT' ? el.parentElement : el).classList.remove('sel'); }
  const list = items(); if (!list.length) return;
  UI.index = clamp(UI.index, 0, list.length - 1);
  const el = $(list[UI.index]), box = el.tagName === 'INPUT' || el.tagName === 'SELECT' ? el.parentElement : el; box.classList.add('sel'); if (box.scrollIntoView) box.scrollIntoView({ block: 'nearest' });
}
function menuInput(inp) {
  const list = items(); if (!list.length) return;
  if (inp.nav) { UI.index = (UI.index + inp.nav + list.length) % list.length; highlight(); Sound.fx.ui(); }
  const id = list[UI.index], el = $(id);
  if (inp.adjust && SLIDERS[id]) { settings[id] = clamp(settings[id] + inp.adjust * SLIDERS[id], +el.min, +el.max); syncSettings(); }
  if (inp.adjust && id === 'controls') $(id).onclick();
  if (inp.adjust && el.dataset && el.dataset.step) { el.value = clamp(+el.value + inp.adjust * +el.dataset.step, +el.min, +el.max); el.oninput(); }
  if (inp.adjust && el.tagName === 'SELECT') { el.selectedIndex = (el.selectedIndex + inp.adjust + el.options.length) % el.options.length; el.onchange(); }
  if (inp.back) { goBack(); return; }
  if (inp.confirm) { if (el.type === 'checkbox') { el.checked = !el.checked; el.onchange(); } else if (el.type === 'text' || el.type === 'number') el.focus(); else if (el.tagName === 'SELECT') { el.selectedIndex = (el.selectedIndex + 1) % el.options.length; el.onchange(); } else if (el.onclick) el.onclick(); }
}
function goBack() {
  if (UI.screen === 'pad') { PadSetup.stop(); show('settings'); }
  else if (UI.screen === 'settings') show(settingsFrom);
  else if (UI.screen === 'pause') { if (Plan.active()) show('plan'); else resume(); }
  else if (UI.screen === 'finish' || UI.screen === 'brief') toMenu();
  else if (UI.screen === 'editor') Editor.close();
}
function syncSettings() {
  for (const k of Object.keys(SLIDERS)) { $(k).value = settings[k]; $(k + 'Value').textContent = settings[k] + (k === 'water' ? ' s' : k === 'brightness' || k === 'volume' ? '%' : ''); }
  $('hints').checked = settings.hints; $('showInput').checked = !!settings.showInput; $('gfx3d').checked = settings.gfx !== 'classic' && (R3.ok || !R3.tried); $('rumble').checked = settings.rumble !== false; $('speak').checked = settings.speak !== false;
  $('controls').textContent = 'Controls: ' + ({ phone: 'Phone touch', xbox: 'Xbox browser (cursor)' }[settings.controls] || 'Controller / keyboard');
  $('game').classList.toggle('cursor-mode', settings.controls === 'xbox'); Input.armBack();
  $('game').classList.toggle('touch-mode', settings.controls === 'phone');
  storeSettings();
}
function startGame(fresh) {
  const c = storySave();
  if (fresh || !c) { G.checkpoint = null; newWorld(buildStory()); } else restore(c);
  G.mode = 'play'; G.paused = false; show('play'); $('fade').style.opacity = 0; Sound.unlock();
}
// ---------- Outbreak ----------
let nextSeed = null;
function briefRun(seed) {
  nextSeed = seed ?? (TUNE.seed > 0 ? TUNE.seed : randomSeed());
  const L = buildOutbreak(nextSeed), esc = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]);
  $('briefSeed').textContent = 'seed ' + nextSeed;
  const rooms = []; for (const r of L.rooms) if (!['start', 'exitLock', 'outside'].includes(r.type)) { const nm = ROOM_NAMES[r.type] || r.type; if (r.part && rooms.length) rooms[rooms.length - 1] += ' + ' + nm; else rooms.push(nm); }
  const ab = L.ability ? ABILITIES[L.ability] : null;
  $('briefList').innerHTML = L.expList.map(e => `<div><b>${esc(e.name)}</b>${esc(e.text)}</div>`).join('') +
    (ab ? `<div class="ok"><b>Mutation: ${esc(ab.name)}</b>${esc(ab.tip)}. Press Y.</div>` : '') +
    `<div class="gear"><b>Layout</b>${esc(rooms.length)} rooms: ${esc(rooms.join(' → '))} → exit. ${L.pickups.length} piece${L.pickups.length === 1 ? '' : 's'} of gear lying around.</div>`;
  show('brief');
}
const ROOM_NAMES = { staff: 'staff room', grinder: 'grinder', plate: 'switch lock', reservoir: 'reservoir', vents: 'furnace vents', fans: 'wind tunnel', magnet: 'magnet lab', tanks: 'specimen tanks', press: 'compactors', platforms: 'catwalks', scale: 'weigh gate', decon: 'decon hall', drone: 'drone grid', highSwitch: 'high switch', gasGuards: 'sleeping guards', twoKeys: 'two-key lock', acidWalk: 'acid spill' };
function startOutbreak(seed) {
  G.checkpoint = null; newWorld(buildOutbreak(seed));
  G.mode = 'play'; G.paused = false; show('play'); $('fade').style.opacity = 0; Sound.unlock();
}
const DEATH_NAMES = { friendly: 'friendly fire', grinder: 'fed to the grinder', crush: 'crushed', fall: 'fell badly', fire: 'burned', drown: 'drowned', disconnect: 'lost contact', crit: 'beaten', mist: 'decontaminated', acid: 'dissolved', rupture: 'burst on purpose' };
function report() {
  const st = G.stats || { deaths: {} }, esc = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]);
  const deaths = Object.entries(st.deaths).sort((a, b) => b[1] - a[1]);
  const lost = deaths.reduce((s, d) => s + d[1], 0), mins = Math.max(1, Math.round((G.time - st.start) / 60));
  const rows = [`<div><b>${st.infected} infected · ${lost} hosts lost · ${living().length} walked out</b>${mins} minute${mins > 1 ? 's' : ''}${st.restarts ? ' · ' + st.restarts + ' restart' + (st.restarts > 1 ? 's' : '') : ''}</div>`];
  if (deaths.length) rows.push(`<div><b>How they went</b>${deaths.map(([k, v]) => esc(DEATH_NAMES[k] || k) + ' ' + v).join(' · ')}</div>`);
  const odd = [];
  if (st.deaths.friendly) odd.push(`${st.deaths.friendly} host${st.deaths.friendly > 1 ? 's' : ''} killed by the hive itself`);
  if (st.launched) odd.push(`${st.launched} launch${st.launched > 1 ? 'es' : ''}`);
  if (st.magnets) odd.push(`${st.magnets} host${st.magnets > 1 ? 's' : ''} stuck to a magnet`);
  if (st.smashed) odd.push(`${st.smashed} tank${st.smashed > 1 ? 's' : ''} smashed`);
  if (st.notes) odd.push(`${st.notes} note${st.notes > 1 ? 's' : ''} read`);
  if (LV.jars && LV.jars.length) odd.push(`specimen jars ${st.jars || 0} of ${LV.jars.length}`);
  if (st.rare) odd.push(`${st.rare} rare room${st.rare > 1 ? 's' : ''}`);
  if (LV.goldStrain) odd.push('a rare strain');
  if (st.shots) odd.push(`${st.shots} shot${st.shots > 1 ? 's' : ''} fired`);
  if (odd.length) rows.push(`<div class="gear"><b>Highlights</b>${esc(odd.join(' · '))}</div>`);
  if (LV.mode === 'outbreak') rows.push(`<div class="ok"><b>Seed ${LV.seed}</b>${esc(LV.expList.map(e => e.name).join(' · '))}</div>`);
  $('report').innerHTML = rows.join('');
  $('finishText').textContent = LV.mode === 'outbreak' ? 'Another facility falls.' : 'Thank you for playing this build.';
  $('nextRun').classList.toggle('hidden', LV.mode !== 'outbreak'); $('nextRun').disabled = LV.mode !== 'outbreak';
}
function hud() {
  if (!LV || LV.mode !== 'outbreak' || UI.screen !== 'play') return;
  const c = controllable().filter(h => h.gear)[0], ab = LV.ability ? ABILITIES[LV.ability] : null, cd = G.abilityCd || 0;
  const txt = (c ? `${GEAR[c.gear.type].name.toUpperCase()} ×${c.gear.ammo}` : 'NO GEAR') + '<br>' + (ab ? (cd > 0 ? `<span class="cd">${ab.name.toUpperCase()} ${Math.ceil(cd)}</span>` : ab.name.toUpperCase() + ' READY') : '') + `<br><span class="cd">HIVE ${living().length}</span>` + (G.badge > 0 ? `<br><span class="cd">BADGE ×${G.badge}</span>` : '') + (G.keys > 0 ? `<br><span class="cd">KEYCARD ×${G.keys}</span>` : '') + (LV.grow ? `<br><span class="cd">LEVEL -${G.depth || 1} · ${LV.layerName(G.depth || 1)}</span>` : '') + (G.cards && Object.keys(G.cards).some(k => G.cards[k] > 0) ? '<br>' + Object.keys(G.cards).filter(k => G.cards[k] > 0).map(k => `<span style="color:${CLEAR[k]}">■</span>`).join(' ') : '');
  if ($('hud').innerHTML !== txt) $('hud').innerHTML = txt;
}
function resume() { G.paused = false; Plan.close(); show('play'); }
function toMenu() { G.mode = 'menu'; G.paused = false; G.checkpoint = null; newWorld(buildStory()); menuCamera(); show('menu'); }
function menuCamera() { G.cam.x = 560; G.cam.y = -165; G.cam.zoom = 1.02; for (const n of G.npcs) if (n.state === 'walkin') { n.x = n.target; n.state = 'inspect'; } }

$('new').onclick = () => startGame(true);
$('continue').onclick = () => startGame(false);
$('settings').onclick = () => { settingsFrom = 'menu'; show('settings'); };
$('resume').onclick = resume;
$('restart').onclick = () => { restore(); resume(); };
$('layoutBtn').onclick = () => $('padCard').classList.toggle('hidden');
$('tune').onclick = () => { settingsFrom = 'pause'; show('settings'); };
$('mainMenu').onclick = toMenu;
$('again').onclick = () => LV.mode === 'outbreak' ? startOutbreak(LV.seed) : startGame(true);
$('nextRun').onclick = () => briefRun();
$('outbreak').onclick = () => briefRun();
$('newRun').onclick = () => briefRun();
$('briefGo').onclick = () => startOutbreak(nextSeed);
$('briefReroll').onclick = () => briefRun();
$('briefBack').onclick = toMenu;
$('exit').onclick = toMenu;
$('back').onclick = goBack;
$('controls').onclick = () => { settings.controls = settings.controls === 'phone' ? 'controller' : 'phone'; syncSettings(); };
for (const [id, mode] of [['howPad', 'controller'], ['howPhone', 'phone']]) $(id).onclick = () => { settings.controls = mode; settings.chosen = true; syncSettings(); show('menu'); };
$('padCheckBtn').onclick = () => PadCheck.start('settings');
$('padSetup').onclick = () => show('pad');
$('padBack').onclick = goBack;
$('padReset').onclick = () => { settings.binds = null; storeSettings(); PadSetup.build(); };
// ---------- controller setup: live readout + rebinding ----------
const PadSetup = (() => {
  let waiting = null, waitT = 0, justSet = false;
  function label(a) { const b = bindsFor(a), pads = b.filter(t => !t.startsWith('k:')), keys = b.filter(t => t.startsWith('k:')); return pads.concat(keys).slice(0, 4).map(tokenLabel).join(' · '); }
  function build() {
    const list = $('bindList'); list.textContent = '';
    for (const [a, name] of ACTIONS) {
      const b = document.createElement('button'); b.id = 'bind_' + a;
      const n = document.createElement('span'); n.textContent = name; const v = document.createElement('i'); v.textContent = label(a);
      b.append(n, v); b.onclick = () => start(a); list.append(b);
    }
    MENUS.pad = ACTIONS.map(([a]) => 'bind_' + a).concat(['padReset', 'padBack']);
    highlight();
  }
  function start(a) {
    stop(); waiting = a; waitT = performance.now();
    const b = $('bind_' + a); b.classList.add('wait'); b.lastChild.textContent = 'press a button…';
    Input.capture(t => {
      if (!waiting || performance.now() - waitT < 350) return;
      const act = waiting; stop(); justSet = true;
      const binds = {}; for (const [k] of ACTIONS) binds[k] = bindsFor(k).filter(x => x !== t);
      binds[act] = [t].concat(binds[act]);
      settings.binds = binds; storeSettings(); build(); UI.index = MENUS.pad.indexOf('bind_' + act); highlight(); Sound.fx.ui();
    });
  }
  function stop() { waiting = null; Input.capture(null); for (const b of document.querySelectorAll('#bindList .wait')) b.classList.remove('wait'); }
  function tick() {
    if (UI.screen !== 'pad') return;
    if (waiting && performance.now() - waitT > 7000) { stop(); build(); }
    const mode = Input.mode(), m = mode === 'game' ? 'Controller reaches the game directly (stick works)' : mode === 'browser' ? 'Browser is converting the controller to keys (D-pad and buttons work, stick moves the cursor)' : 'No controller signal yet: press a button';
    const txt = m + '\n' + (Input.log.length ? Input.log.join('\n') : '');
    if ($('padLive').textContent !== txt) $('padLive').textContent = txt;
  }
  return { build, stop, tick, waiting: () => { const w = !!waiting || justSet; justSet = false; return w; } };
})();
$('resetTuning').onclick = () => { settings = Object.assign({}, DEFAULTS); syncSettings(); };
for (const k of Object.keys(SLIDERS)) $(k).oninput = () => { settings[k] = +$(k).value; syncSettings(); };
$('hints').onchange = () => { settings.hints = $('hints').checked; syncSettings(); };
$('gfx3d').onchange = () => { settings.gfx = $('gfx3d').checked ? '3d' : 'classic'; if (settings.gfx === '3d' && !R3.ok && typeof setup3D === 'function') setup3D(); syncSettings(); };
$('speak').onchange = () => { settings.speak = $('speak').checked; syncSettings(); if (settings.speak) speakLine('Hints will be read out'); else try { speechSynthesis.cancel(); } catch (e) {} };
$('rumble').onchange = () => { settings.rumble = $('rumble').checked; syncSettings(); if (settings.rumble) Input.rumble(.5, .5, 160); };
$('showInput').onchange = () => { settings.showInput = $('showInput').checked; syncSettings(); };
// the controller readout: what reaches the game, raw and by name, so a wrong button can be traced
function inputReadout() {
  const el = $('inputLog'); el.classList.toggle('hidden', !settings.showInput); if (!settings.showInput) return;
  const r = Input.raw(), i = G.input || {};
  const how = r ? (Input.padLive() ? 'controller reaches the game directly' : 'controller seen, no presses yet') : Input.mode() === 'browser' ? 'only keys from Edge (Game controls off?)' : 'no controller seen';
  const rawB = r ? r.buttons.map((b, k) => b ? k : null).filter(k => k !== null).join(' ') : '';
  const rawA = r ? r.axes.map((v, k) => Math.abs(v) > .2 ? k + ':' + v.toFixed(2) : null).filter(Boolean).join(' ') : '';
  const acts = ['jump', 'interact', 'hold', 'use', 'strike', 'dash', 'sprint', 'swap', 'swapBack', 'zoomIn', 'zoomOut', 'rally', 'split', 'pause'].filter(a => i[a]).join(' ');
  el.textContent = how + (r ? '\n' + r.id.slice(0, 50) + ' (' + (r.mapping || 'own layout') + ')' + (settings.padMap ? ', learned map' : ', no learned map') : '') +
    '\nraw buttons: ' + (rawB || '-') + '   axes: ' + (rawA || '-') + '\nmove ' + (i.x || 0).toFixed(1) + ' / ' + (i.y || 0).toFixed(1) + (acts ? '   now: ' + acts : '') + '\n' + Input.log.slice(0, 5).join('\n');
}

function padStatus() {
  let pads = []; try { pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(Boolean) : []; } catch (e) {}
  const p = pads.find(q => q.mapping === 'standard') || pads[0], el = $('padStatus');
  const bm = Input.mode() === 'browser';
  { const tip = $('xboxTip'); if (tip) tip.classList.toggle('hidden', Input.padLive() || !IS_XBOX_UA()); }
  const txt = bm && !p ? 'Controller buttons reaching the game through the browser · Settings > Controller setup to check' : p ? `Controller connected${pads.length > 1 ? ' (' + pads.length + ' found)' : ''}${p.mapping !== 'standard' ? ' · non-standard layout' : ''}` : navigator.getGamepads ? 'Press any controller button' : 'No controller support in this browser';
  if (el.textContent !== txt) el.textContent = txt; el.classList.toggle('on', !!p);
}
try { navigator.gamepadInputEmulation = 'gamepad'; } catch (e) {}
addEventListener('gamepadconnected', padStatus);

function tick(dt) {
  const inp = Input.read(); G.input = inp;
  if (G.mode === 'menu') {
    G.time += dt; G.mtime += dt; if (!['menu', 'settings', 'pad', 'brief', 'editor', 'howto', 'padcheck'].includes(UI.screen)) show('menu');
    if (UI.screen === 'padcheck') { PadCheck.tick(); return; }
    { const r = Input.raw(); if (r && UI.screen !== 'padcheck' && !settings.padChecked && (r.mapping !== 'standard' || IS_XBOX_UA())) PadCheck.start(UI.screen === 'settings' ? 'settings' : 'menu'); }   // a controller with its own layout: learn it before anything else
    PadSetup.tick(); if (!PadSetup.waiting()) menuInput(inp); npcStep(dt); for (const n of G.npcs) animate(n, dt); worldStep(dt);
  } else if (UI.screen !== 'play') {
    if (UI.screen === 'padcheck') { PadCheck.tick(); return; }
    if (UI.screen === 'plan') { Plan.tick(inp); return; }
    if (UI.screen === 'pause') { cursorClicks({}); Input.clicks.length = 0; }
    PadSetup.tick(); if (!PadSetup.waiting()) menuInput(inp);
  } else {
    // pause: the world freezes and the plan pointer comes up (the full menu is one button away)
    if (inp.pause) { G.paused = true; if (!G.ending) { show('plan'); Plan.open(); } else show('pause'); return; }
    step(dt);
    hud();
    if (G.ending && G.ending.t > 7.5) { report(); show('finish'); if (LV.mode === 'story') try { localStorage.removeItem(SAVE_KEY); } catch (e) {} G.checkpoint = null; }
  }
  Sound.update(audioEnv());
}
let last = performance.now(), acc = 0, frames = 0, slowT = 0;
// the line at the bottom of the screen is also read out, once it has settled; the same line is not repeated for a while
const Speak = { text: '', since: 0, said: new Map(), voice: null };
// browsers only let a page talk after a real press: the first key or tap opens the voice
for (const ev of ['keydown', 'pointerdown']) addEventListener(ev, function prime() { try { if (window.speechSynthesis && window.SpeechSynthesisUtterance) { const u = new SpeechSynthesisUtterance(' '); u.volume = 0; speechSynthesis.speak(u); } } catch (e) {} removeEventListener(ev, prime); }, { once: true });
function speakLine(s) {
  try {
    const ss = window.speechSynthesis; if (!ss || !window.SpeechSynthesisUtterance) return;
    if (!Speak.voice) { const vs = ss.getVoices() || []; Speak.voice = vs.find(v => /^en/i.test(v.lang) && /natural|online/i.test(v.name)) || vs.find(v => /^en/i.test(v.lang)) || null; }
    const said = s.replace(/\bLB\+RB\b/g, 'both bumpers').replace(/\bLB\b/g, 'left bumper').replace(/\bRB\b/g, 'right bumper').replace(/\bLT\b/g, 'left trigger').replace(/\bRT\b/g, 'right trigger').replace(/\bLS\b/g, 'left stick').replace(/\bRS\b/g, 'right stick').replace(/[·•]/g, ',');
    const u = new SpeechSynthesisUtterance(said); if (Speak.voice) u.voice = Speak.voice;
    u.rate = 1; u.pitch = .9; u.volume = clamp((settings.volume ?? 80) / 100, 0, 1);
    ss.cancel(); ss.speak(u);
  } catch (e) {}
}
function speakStep(s) {
  if (settings.speak === false || settings.volume === 0) return;
  const now = performance.now();
  if (s !== Speak.text) { if (!s && Speak.text && UI.screen !== 'play') try { speechSynthesis.cancel(); } catch (e) {} Speak.text = s; Speak.since = now; return; }   // paused or in a menu: stop talking
  if (!s || now - Speak.since < 350) return;
  const last = Speak.said.get(s);
  if (last !== undefined && now - last < 25000) return;
  Speak.said.set(s, now); Speak.since = Infinity; speakLine(s);
}
function frame(now) {
  const dt = Math.min((now - last) / 1000, .1); last = now; acc += dt;
  // a bug in one frame must never freeze the game: log it and keep going
  try { let n = 0; while (acc >= 1 / 60 && n < 5) { tick(1 / 60); acc -= 1 / 60; n++; } if (n === 5) acc = 0; } catch (e) { acc = 0; console.error(e); }
  try { render(); } catch (e) { console.error(e); }
  // big shakes (explosions, grinders, crushes) are felt in the hands too
  { const sh = (G.cam && G.cam.shake) || 0; if (G.mode === 'play' && UI.screen === 'play' && sh > 7 && sh > (G.lastShake || 0) + 3) Input.rumble(clamp(sh / 18, .3, 1), clamp(sh / 30, .2, .7), 200); G.lastShake = sh; }
  // adaptive quality: if frames run slow, render fewer pixels
  slowT = dt > .024 ? slowT + dt : Math.max(0, slowT - dt * .5);
  if (slowT > 2 && (R.quality || 1) > .55) { R.quality = (R.quality || 1) - .15; resizeRender(); slowT = 0; }
  $('message').textContent = G.mode === 'play' && UI.screen === 'play' ? G.notice : '';
  speakStep($('message').textContent);
  $('fade').style.opacity = G.over > 0 ? clamp(G.over / 1, 0, 1) : 0;
  if (++frames % 30 === 0) padStatus();
  if (frames % 6 === 0) inputReadout();
  requestAnimationFrame(frame);
}
// boot
newWorld(buildStory()); menuCamera(); syncSettings(); Input.setupTouch(); setupRender(); show(settings.chosen || IS_XBOX_UA() ? 'menu' : 'howto'); if (!settings.chosen && !IS_XBOX_UA()) UI.index = ['controller', 'phone'].indexOf(settings.controls), highlight(); padStatus();
requestAnimationFrame(frame);

// the controller layout, built from the live bindings so it is always what the buttons really do
function drawPadCard() {
  const el = $('padCard'); if (!el) return;
  const pad = settings.controls !== 'phone', cur = false;
  const b = a => { const n = btnName(a); return '<b class="' + n + '">' + n + '</b>'; };
  const rows = [
    [cur ? '<b>Left stick</b>' : '<b>' + (Input.usingPad() ? 'Left stick' : btnName('left') + ' ' + btnName('right')) + '</b>', cur ? 'Point: the hive walks to the marker · D-pad also moves' : 'Move · up climbs ladders and benches · down climbs down or drops (stick)'],
    [cur ? '<b>A</b>' : b('jump'), cur ? 'Act on what the marker is on (or jump)' : 'Jump · in the dish: act'],
    [b('interact'), 'Infect / use what is highlighted'],
    [b('hold'), 'Leave a host on a switch · take it back'],
    [b('use'), 'Fire gear or a mutation'],
    [b('strike'), 'Strike · bite (rat) · drop (bird)'],
    [b('dash'), 'Dash'],
    [b('sprint'), 'Run (or double-tap a direction)'],
    [b('swapBack') + ' ' + b('swap'), 'Follow the host to the left / right'],
    [b('rally'), 'Everyone follow me (calls back every job)'],
    [b('split'), 'Split up: each host does its own job, you keep one'],
    ['<b>' + (cur || Input.usingPad() ? 'Right stick ↕ / LT' : '+ −') + '</b>', 'Zoom: closer controls only the hosts on screen'],
    ['<b>' + (Input.usingPad() ? 'LB + RB' : 'Esc') + '</b>', 'Freeze and plan: point at a host, ' + btnName('jump') + ', then ' + btnName('jump') + ' on its job · ' + btnName('use') + ' this menu'],
  ];
  const tip = $('pauseTip'); if (tip) tip.classList.toggle('hidden', !Plan.active());
  el.innerHTML = pad ? rows.map(r => '<span>' + r[0] + '</span><span>' + r[1] + '</span>').join('') : '';
}

// ---------- button check: the game learns the controller itself ----------
// Edge on Xbox can report the controller with its own numbering (A where "right" usually is, sticks on other axes,
// triggers and the D-pad as axes). So we ask for each button and stick direction in turn, watch what really moves,
// and read the controller through that map from then on.
const PadCheck = (() => {
  const STEPS = [
    ['A', 'A', 'Jump · choose in menus'], ['B', 'B', 'Leave a host / take it back · back in menus'], ['X', 'X', 'Infect / use'], ['Y', 'Y', 'Fire gear'],
    ['LB', 'LB', 'Dash'], ['RB', 'RB', 'Strike / bite'], ['LT', 'LT  (left trigger)', 'Zoom'], ['RT', 'RT  (right trigger)', 'Run'],
    ['LS', 'Press the LEFT stick in', 'Previous host'], ['RS', 'Press the RIGHT stick in', 'Next host'],
    ['Up', 'D-pad UP', 'Climb · menus'], ['Down', 'D-pad DOWN', 'Drop · menus'], ['Left', 'D-pad LEFT', 'Move'], ['Right', 'D-pad RIGHT', 'Move'],
    ['lx', 'Push the LEFT stick RIGHT', 'Move', 1], ['ly', 'Push the LEFT stick DOWN', 'Move', 1], ['rx', 'Push the RIGHT stick RIGHT', '', 1], ['ry', 'Push the RIGHT stick DOWN', 'Zoom', 1],
  ];
  let i = -1, map = null, base = null, armedT = 0, waitUp = false, back = 'menu', doneT = 0, stepT = 0;
  const now = () => performance.now();
  const usedAxes = () => new Set(Object.values(map.b).filter(s => s.k === 'a').map(s => s.i).concat(['lx', 'ly', 'rx', 'ry'].filter(k => map[k]).map(k => map[k].i)));
  const usedBtns = () => new Set(Object.values(map.b).filter(s => s.k === 'b').map(s => s.i));
  function start(from) { back = from || 'menu'; doneT = 0; i = -1; map = null; base = null; show('padcheck'); draw(); }
  function begin(r) { map = { v: 1, id: r.id, b: {} }; i = 0; base = r; waitUp = true; stepT = now(); draw(); }
  function rest(r) { return r.buttons.every(b => !b) && r.axes.every((v, k) => Math.abs(v - base.axes[k]) < (hatAx(k) ? .1 : .3)); }
  const hatAx = k => Math.abs(base.axes[k]) > 1.05;   // a D-pad hat axis rests outside -1..1; every press moves it at least .28
  function next(note) { i++; waitUp = true; stepT = now(); $('pcNote').textContent = note || ''; Sound.fx.ui(); if (i >= STEPS.length) finish(); else draw(); }
  function finish() {
    settings.padMap = map; settings.binds = null; settings.padChecked = true; storeSettings();
    doneT = now(); $('pcAsk').textContent = 'Done'; $('pcWhat').textContent = 'Your controller is mapped. Pause with LB + RB together; the layout is in its menu (Y).'; $('pcProgress').textContent = ''; $('pcNote').textContent = '';
  }
  function draw() {
    const live = Input.padLive(), r = Input.raw();
    $('pcXbox').classList.toggle('hidden', !!(live || (r && i >= 0)));
    if (i < 0) { $('pcProgress').textContent = ''; $('pcAsk').textContent = r ? 'Let go of everything, then press A' : 'Press any button on the controller'; $('pcWhat').textContent = r ? 'Hold still for a moment first' : 'No controller reaching the game yet'; return; }
    const s = STEPS[i]; $('pcProgress').textContent = (i + 1) + ' of ' + STEPS.length + (s[3] ? '' : ' · a button your controller does not have? wait and it skips');
    $('pcAsk').textContent = s[3] ? s[1] : 'Press ' + s[1]; $('pcWhat').textContent = s[2];
  }
  function tick() {
    const r = Input.raw();
    $('pcHeard').textContent = r ? 'Controller: ' + (r.id || '?').slice(0, 40) + (r.mapping === 'standard' ? ' · standard layout' : ' · its own layout') + ' · pressed: ' + (r.buttons.map((b, k) => b ? '#' + k : '').filter(Boolean).join(' ') || 'nothing') + ' · axes: ' + r.axes.map(v => v.toFixed(1)).join(' ') : (Input.log[0] ? 'Last thing the game heard: ' + Input.log[0] : '');
    if (doneT) { if (now() - doneT > 2200) { doneT = 0; i = -1; show(back === 'settings' ? 'settings' : 'menu'); } return; }
    if (!r) { if (Input.keys.has('k:Escape') || Input.keys.has('k:Backspace')) { i = -1; show(back === 'settings' ? 'settings' : 'menu'); return; } draw(); return; }   // no controller: Esc leaves
    if (i < 0) {   // learn the resting position: everything let go, then A starts it
      if (!base || r.buttons.some(Boolean)) { if (!base && !r.buttons.some(Boolean)) base = r; if (base && r.buttons.some(Boolean)) { const k = r.buttons.findIndex(Boolean); begin(base); map.b.A = { k: 'b', i: k }; next(); } else draw(); return; }
      return;
    }
    if (waitUp) { if (rest(r)) { waitUp = false; armedT = now(); } return; }   // one thing at a time: let go before the next
    if (now() - armedT < 150) return;
    const s = STEPS[i], ub = usedBtns(), ua = usedAxes();
    // which axis moved furthest from rest
    // which axis moved furthest from rest (a stick axis is never reused; a D-pad axis can hold several directions, one value each)
    const stickAx = new Set(['lx', 'ly', 'rx', 'ry'].filter(k => map[k]).map(k => map[k].i));
    const taken = (k, v) => s[3] ? ua.has(k) : stickAx.has(k) || Object.values(map.b).some(q => q.k === 'a' && q.i === k && Math.abs(q.v - v) < .2);
    let ai = -1, ad = 0; r.axes.forEach((v, k) => { const d = Math.abs(v - base.axes[k]); if (d > ad && !taken(k, v)) { ad = d; ai = k; } });
    if (s[3]) {   // a stick direction: the axis that moved, and which way is "right" / "down"
      if (ad > .6) { map[s[0]] = { i: ai, s: Math.sign(r.axes[ai] - base.axes[ai]) }; next(); }
      return;
    }
    const bi = r.buttons.findIndex((b, k) => b && !base.buttons[k] && !ub.has(k));
    if (bi >= 0) { map.b[s[0]] = { k: 'b', i: bi }; next(); return; }
    if (r.buttons.some((b, k) => b && ub.has(k))) { $('pcNote').textContent = 'That one is already mapped. Press ' + s[1] + '.'; waitUp = true; return; }
    if (ad > (hatAx(ai) ? .2 : .6)) { map.b[s[0]] = { k: 'a', i: ai, v: Math.round(r.axes[ai] * 100) / 100, r: base.axes[ai] }; next(); return; }   // a trigger or D-pad that is an axis
    if (now() - stepT > 10000) next('Skipped: nothing came through for ' + s[1] + '.');
  }
  return { start, tick, steps: STEPS, _map: () => map };
})();
