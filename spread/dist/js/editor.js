'use strict';
// SPREAD rebuild: the Creator. Everything a run is made of (difficulty, the hive's stats and moves, mutations,
// the parasite's look, the stage) lives in one settings object, TUNE. Two kinds of saving:
//   creations/{userId}  { list: [{ title, cfg, at }] }   each person's own creations; everyone can browse and play them
//   tuning/current      { cfg, at, rev }                 the version everyone plays by default (edit access only)
//   tuning/history      { list: [{cfg, at}] }            earlier versions of that, for "Undo last update"
// Shared data is untrusted: every cfg goes through cleanTune and every title is set as text.
const Editor = (() => {
  let db = null, uid = null, draft = null, saved = null, savedAt = 0, rev = 0, busy = false, ready = false, from = 'menu', tab = 'Difficulty';
  let creations = [], creationsReady = false;
  const HISTORY_MAX = 15, MINE_MAX = 12, LOCAL_KEY = 'spread-creations';
  const TABS = ['Difficulty', 'Hive stats', 'Moves', 'Mutations', 'Look', 'Stage', 'Rules', 'Creations', 'Share'];
  const ruleGroups = () => [
    ['Rooms that can appear in random stages', HAZARD_ROOMS.map(r => ['room:' + r, ROOM_NAMES[r] || r])],
    ['Experiments that can come up at random', EXPERIMENTS.map(e => ['exp:' + e.id, e.name])],
    ['Mutations a random run can give', Object.entries(ABILITIES).map(([k, a]) => ['ability:' + k, a.name])],
    ['Gear that can turn up', Object.entries(GEAR).map(([k, g]) => ['gear:' + k, g.name])]
  ];
  const el = (tag, props = {}, ...kids) => { const e = document.createElement(tag); Object.assign(e, props); for (const k of kids) e.append(k); return e; };
  const status = t => { $('edStatus').textContent = t; };
  const when = t => t ? new Date(t).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '';
  const same = (a, b) => JSON.stringify(cleanTune(a)) === JSON.stringify(cleanTune(b));
  const fmt = v => Number.isInteger(v) ? String(v) : v.toFixed(2).replace(/0$/, '');
  function describe() {
    if (!ready) return db ? 'Connecting to the shared settings…' : 'Shared saving is not available here: creations are kept on this device.';
    const base = saved ? 'Everyone plays the version saved ' + when(savedAt) + ' by default.' : 'Everyone plays the designed game by default.';
    return base + (same(draft, saved || TUNE_DEFAULTS) ? '' : ' Your changes are live on this device: press Play it to try them.');
  }
  // ---------- building the tabs ----------
  let ids = [];
  const reg = (e, box) => { box.appendChild(e.tagName === 'INPUT' || e.tagName === 'SELECT' ? e.parentElement : e); ids.push(e.id); return e; };
  function slider(box, [, key, name, lo, hi, step, kind]) {
    if (kind === 'toggle') {
      const inp = el('input', { type: 'checkbox', id: 'ed_' + key }); inp.dataset.key = key;
      inp.onchange = () => { draft[key] = inp.checked ? 1 : 0; changed(); };
      el('label', { className: 'check' }, inp, ' ' + name); return reg(inp, box);
    }
    const out = el('output'), inp = el('input', { type: kind === 'number' ? 'number' : 'range', min: lo, max: hi, step, id: 'ed_' + key });
    inp.dataset.step = step; inp.dataset.key = key;
    if (kind === 'hue') inp.className = 'hue';
    inp.oninput = () => { if (inp.value !== '') { draft[key] = +inp.value; changed(); } };
    const lab = el('label', {}, name + ' ', out, inp); if (kind === 'hue') lab.appendChild(el('span', { className: 'swatch', id: 'ed_swatch' }));
    return reg(inp, box);
  }
  function choice(box, [, key, name, opts]) {
    const sel = el('select', { id: 'ed_' + key }); sel.dataset.key = key;
    for (const o of opts) sel.appendChild(el('option', { value: o, textContent: ABILITIES[o] ? ABILITIES[o].name : o[0].toUpperCase() + o.slice(1) }));
    sel.onchange = () => { draft[key] = sel.value; changed(); };
    el('label', {}, name + ' ', sel); return reg(sel, box);
  }
  function button(box, id, text, fn, cls) { const b = el('button', { id, textContent: text, className: cls || '' }); b.onclick = fn; box.appendChild(b); ids.push(id); return b; }
  function heading(box, t) { box.appendChild(el('h3', { textContent: t })); }
  function build() {
    const tabs = $('edTabs'); tabs.textContent = '';
    ids = [];
    TABS.forEach((t, i) => { const b = el('button', { id: 'edTab' + i, textContent: t, className: t === tab ? 'on' : '' }); b.onclick = () => { tab = t; build(); fill(); }; tabs.appendChild(b); ids.push(b.id); });
    const box = $('edFields'); box.textContent = '';
    const fields = TUNE_FIELDS.filter(f => f[0] === tab), choices = TUNE_CHOICES.filter(f => f[0] === tab);
    if (tab === 'Difficulty') {
      heading(box, 'Presets'); const row = el('div', { className: 'presets' }); box.appendChild(row);
      for (const name of Object.keys(DIFFICULTY)) button(row, 'edPre_' + name, name, () => { Object.assign(draft, DIFFICULTY[name]); changed(); status(name + ' difficulty. Fine-tune it below.'); });
      heading(box, 'Fine-tune');
    }
    if (tab === 'Moves') box.appendChild(el('p', { className: 'hint', textContent: 'Dash: ' + btnName('dash') + ' (C on a keyboard, D on a phone). Strike: ' + btnName('strike') + '. Slam: hold down and press jump in the air. Glide: keep holding jump while falling.' }));
    for (const f of choices) choice(box, f);
    for (const f of fields) slider(box, f);
    if (tab === 'Stage') buildStage(box);
    if (tab === 'Rules') buildRules(box);
    if (tab === 'Creations') buildCreations(box);
    if (tab === 'Share') {
      box.appendChild(el('p', { className: 'hint', textContent: 'Saving here changes the game everyone plays by default. Only people with edit access can do it, and Undo always brings back the version before.' }));
      const row = el('div', { className: 'presets' }); box.appendChild(row);
      button(row, 'edSave', 'Save for everyone', save); button(row, 'edUndo', 'Undo last update', undo); button(row, 'edDefaults', 'Back to defaults', defaults);
      heading(box, 'Message on the title screen');
      const inp = el('input', { type: 'text', id: 'ed_note', maxLength: 100, placeholder: 'Optional, up to 100 characters' });
      inp.oninput = () => { draft.note = inp.value; changed(); };
      el('label', {}, inp); reg(inp, box);
    }
    ids.push('edPlay', 'edClose');
    MENUS.editor = ids;
    if (UI.screen === 'editor') { UI.index = Math.min(UI.index, ids.length - 1); highlight(); }
  }
  // the stage builder: an ordered list of rooms; empty means a random facility
  function buildStage(box) {
    heading(box, 'Build the stage room by room');
    box.appendChild(el('p', { className: 'hint', textContent: draft.seq.length ? 'This exact order is played every time (the seed still shuffles the details). Clear it for random rooms.' : 'Empty: the rooms are random, using the sliders above. Add rooms to hand-build the stage.' }));
    const list = el('div', { className: 'seq' }); box.appendChild(list);
    draft.seq.forEach((t, i) => {
      const row = el('div', { className: 'seqrow' }); row.appendChild(el('span', { textContent: (i + 1) + '. ' + (ROOM_NAMES[t] || t) })); list.appendChild(row);
      button(row, 'edSeqUp' + i, '↑', () => { if (i) { [draft.seq[i - 1], draft.seq[i]] = [draft.seq[i], draft.seq[i - 1]]; changed(true); } }, 'mini');
      button(row, 'edSeqDn' + i, '↓', () => { if (i < draft.seq.length - 1) { [draft.seq[i + 1], draft.seq[i]] = [draft.seq[i], draft.seq[i + 1]]; changed(true); } }, 'mini');
      button(row, 'edSeqX' + i, '✕', () => { draft.seq.splice(i, 1); changed(true); }, 'mini');
    });
    const sel = el('select', { id: 'ed_addRoom' });
    for (const t of STAGE_PARTS) sel.appendChild(el('option', { value: t, textContent: ROOM_NAMES[t] || t }));
    sel.onchange = () => {}; el('label', {}, 'Room to add ', sel); reg(sel, box);
    const row = el('div', { className: 'presets' }); box.appendChild(row);
    button(row, 'edSeqAdd', 'Add room', () => { if (draft.seq.length < 40) { draft.seq.push(sel.value); changed(true); } });
    button(row, 'edSeqRand', 'Add 5 random', () => { for (let i = 0; i < 5 && draft.seq.length < 40; i++) draft.seq.push(STAGE_PARTS[Math.floor(Math.random() * STAGE_PARTS.length)]); changed(true); });
    button(row, 'edSeqClear', 'Clear (random rooms)', () => { draft.seq = []; changed(true); });
    heading(box, 'Always these experiments (none ticked: random)');
    EXPERIMENTS.forEach((e, i) => {
      const inp = el('input', { type: 'checkbox', id: 'ed_x_' + i }); inp.dataset.exp = e.id;
      inp.onchange = () => { draft.exps = draft.exps.filter(k => k !== e.id); if (inp.checked) draft.exps.push(e.id); changed(); };
      el('label', { className: 'check', title: e.text }, inp, ' ' + e.name); reg(inp, box);
    });
  }
  function buildRules(box) {
    ruleGroups().forEach(([title, list], gi) => {
      heading(box, title);
      list.forEach(([key, name], i) => {
        const inp = el('input', { type: 'checkbox', id: 'ed_t_' + gi + '_' + i }); inp.dataset.off = key;
        inp.onchange = () => { draft.off = draft.off.filter(k => k !== key); if (!inp.checked) draft.off.push(key); changed(); };
        el('label', { className: 'check' }, inp, ' ' + name); reg(inp, box);
      });
    });
  }
  function buildCreations(box) {
    heading(box, 'Save what you made');
    const name = el('input', { type: 'text', id: 'ed_title', maxLength: 40, placeholder: 'Name it, e.g. Bouncy nightmare' });
    el('label', {}, name); reg(name, box);
    const row = el('div', { className: 'presets' }); box.appendChild(row);
    button(row, 'edSaveMine', 'Save as my creation', saveMine);
    box.appendChild(el('p', { className: 'hint', textContent: db ? 'Creations are shared: everyone who can open this game can browse and play them. Only you can change or delete yours.' : 'Shared saving is not available here, so creations stay on this device.' }));
    heading(box, 'Everyone\'s creations');
    if (!creationsReady && db) { box.appendChild(el('p', { className: 'hint', textContent: 'Loading…' })); return; }
    if (!creations.length) { box.appendChild(el('p', { className: 'hint', textContent: 'Nothing saved yet. Be the first.' })); return; }
    creations.forEach((c, i) => {
      const row = el('div', { className: 'seqrow' });
      row.appendChild(el('span', { textContent: c.title + (c.mine ? '  (yours)' : '') + '  ·  ' + summary(c.cfg) }));
      box.appendChild(row);
      button(row, 'edPlayC' + i, 'Play', () => { draft = cleanTune(c.cfg); changed(); status('Playing "' + c.title + '".'); play(); }, 'mini');
      button(row, 'edLoadC' + i, 'Open', () => { draft = cleanTune(c.cfg); changed(); tab = 'Difficulty'; build(); fill(); status('Opened "' + c.title + '". Change anything, then save it under a new name.'); }, 'mini');
      if (c.mine) button(row, 'edDelC' + i, '✕', () => deleteMine(c), 'mini');
    });
  }
  function summary(c) {
    let diff = 'custom'; for (const [n, p] of Object.entries(DIFFICULTY)) if (Object.entries(p).every(([k, v]) => c[k] === v)) diff = n;
    const moves = [c.airJumps ? (c.airJumps + 1) + '× jump' : '', c.dash ? 'dash' : '', c.glide ? 'glide' : '', c.slam ? 'slam' : ''].filter(Boolean);
    return [diff, c.seq.length ? c.seq.length + ' hand-built rooms' : 'random rooms', moves.join(', ')].filter(Boolean).join(' · ');
  }
  // ---------- showing the draft ----------
  function fill() {
    if (!draft) return;
    for (const [, key, , , , , kind] of TUNE_FIELDS) {
      const inp = $('ed_' + key); if (!inp) continue;
      if (kind === 'toggle') { inp.checked = !!draft[key]; inp.parentElement.classList.toggle('changed', draft[key] !== TUNE_DEFAULTS[key]); continue; }
      if (document.activeElement !== inp) inp.value = draft[key];
      inp.previousSibling.textContent = kind === 'number' ? (draft[key] ? '' : 'random') : fmt(draft[key]);
      inp.parentElement.classList.toggle('changed', draft[key] !== TUNE_DEFAULTS[key]);
    }
    for (const [, key] of TUNE_CHOICES) { const s = $('ed_' + key); if (s) { s.value = draft[key]; s.parentElement.classList.toggle('changed', draft[key] !== TUNE_DEFAULTS[key]); } }
    if ($('ed_swatch')) $('ed_swatch').style.background = `hsl(${draft.hue},72%,30%)`;
    for (const inp of $('edFields').querySelectorAll('input[data-off]')) { inp.checked = !draft.off.includes(inp.dataset.off); inp.parentElement.classList.toggle('changed', !inp.checked); }
    for (const inp of $('edFields').querySelectorAll('input[data-exp]')) inp.checked = draft.exps.includes(inp.dataset.exp);
    if ($('ed_note') && document.activeElement !== $('ed_note')) $('ed_note').value = draft.note || '';
    status(describe());
  }
  function changed(rebuild) { draft = cleanTune(draft); applyTune(draft); if (rebuild) build(); fill(); showNote(); syncTouch(); }
  function showNote() { const n = $('note'); n.textContent = TUNE.note || ''; n.classList.toggle('hidden', !TUNE.note); }
  function syncTouch() { const d = $('tapD'); if (d) d.classList.toggle('hidden', !(TUNE.dash > 0)); }
  function open(back) { from = back || 'menu'; draft = cleanTune(TUNE); show('editor'); build(); fill(); }
  function close() { show(from === 'pause' ? 'pause' : 'menu'); }
  function play() { if (G.mode !== 'menu') toMenu(); briefRun(); }
  // ---------- the default version for everyone ----------
  function received(data) {
    const wasClean = !draft || same(draft, saved || TUNE_DEFAULTS);
    saved = data && data.cfg ? cleanTune(data.cfg) : null; savedAt = data ? data.at || 0 : 0; rev = data ? data.rev || 0 : 0; ready = true;
    if (wasClean) { draft = cleanTune(saved || TUNE_DEFAULTS); applyTune(draft); syncTouch(); }
    showNote(); if (UI.screen === 'editor') fill();
  }
  async function save() {
    if (busy) return;
    if (!db || !ready) { status(db ? 'Still connecting. Try again in a moment.' : 'Shared saving is not available here. Your changes apply on this device only.'); return; }
    if (same(draft, saved || TUNE_DEFAULTS)) { status('Nothing has changed since the last save.'); return; }
    busy = true; status('Saving…');
    try {
      const h = await db.doc('tuning/history').get(), list = h.exists && Array.isArray(h.data().list) ? h.data().list.slice() : [];
      list.push({ cfg: saved || TUNE_DEFAULTS, at: savedAt || 0 }); while (list.length > HISTORY_MAX) list.shift();
      await db.doc('tuning/history').set({ list });
      await db.doc('tuning/current').set({ cfg: cleanTune(draft), at: Date.now(), rev: rev + 1 });
      status('Saved. Everyone now plays this version.');
    } catch (e) { status(refusal(e)); }
    busy = false;
  }
  async function undo() {
    if (busy) return;
    if (!db || !ready) { draft = cleanTune(saved || TUNE_DEFAULTS); changed(); status('Your unsaved changes were dropped.'); return; }
    if (!same(draft, saved || TUNE_DEFAULTS)) { draft = cleanTune(saved || TUNE_DEFAULTS); changed(); status('Your unsaved changes were dropped. Press again to undo the last saved update.'); return; }
    busy = true; status('Undoing…');
    try {
      const h = await db.doc('tuning/history').get(), list = h.exists && Array.isArray(h.data().list) ? h.data().list.slice() : [];
      if (!list.length) { status('There is no earlier update to go back to.'); busy = false; return; }
      const prev = list.pop();
      await db.doc('tuning/current').set({ cfg: cleanTune(prev.cfg), at: prev.at || Date.now(), rev: rev + 1, undone: true });
      await db.doc('tuning/history').set({ list });
      draft = cleanTune(prev.cfg); applyTune(draft);
      status('Undone. Everyone is back on the version from ' + (prev.at ? when(prev.at) : 'the start') + '. ' + list.length + ' earlier version' + (list.length === 1 ? '' : 's') + ' left.');
    } catch (e) { status(refusal(e)); }
    busy = false;
  }
  function refusal(e) {
    const m = String(e && (e.code || e.message) || e);
    if (/not_writer|not_granted|permission|denied|forbidden/i.test(m)) return 'Only people with edit access to this game can save or undo for everyone. Your changes still apply on this device.';
    return 'Could not save just now (' + m.slice(0, 80) + '). Your changes still apply on this device.';
  }
  function defaults() { draft = cleanTune(TUNE_DEFAULTS); changed(); status('Back to the designed defaults. Save to give everyone this version.'); }
  // ---------- creations ----------
  const cleanTitle = t => String(t || '').replace(/[\u0000-\u001f]/g, '').trim().slice(0, 40) || 'Untitled';
  function readList(data) { return data && Array.isArray(data.list) ? data.list.filter(c => c && typeof c === 'object').slice(0, MINE_MAX).map(c => ({ title: cleanTitle(c.title), cfg: cleanTune(c.cfg), at: +c.at || 0 })) : []; }
  function gotCreations(docs) {
    creations = [];
    for (const d of docs) for (const c of readList(d.data)) creations.push(Object.assign(c, { owner: d.id, mine: d.id === uid || d.id === 'local' }));
    creations.sort((a, b) => b.at - a.at); creationsReady = true;
    if (UI.screen === 'editor' && tab === 'Creations') { const f = document.activeElement && document.activeElement.id, v = $('ed_title') ? $('ed_title').value : ''; build(); fill(); if ($('ed_title')) $('ed_title').value = v; if (f === 'ed_title') $('ed_title').focus(); }
  }
  function localDocs() { try { return [{ id: 'local', data: JSON.parse(localStorage.getItem(LOCAL_KEY) || 'null') }]; } catch (e) { return []; } }
  async function myList() {
    if (!db) return readList((localDocs()[0] || {}).data);
    const snap = await db.doc('creations/' + uid).get();
    return readList(snap.exists ? snap.data() : null);
  }
  async function writeMine(list) {
    const data = { list: list.map(c => ({ title: c.title, cfg: c.cfg, at: c.at })) };
    if (!db) { localStorage.setItem(LOCAL_KEY, JSON.stringify(data)); gotCreations(localDocs()); return; }
    await db.doc('creations/' + uid).set(data);
  }
  async function saveMine() {
    if (busy) return;
    if (db && !uid) { status('Still connecting. Try again in a moment.'); return; }
    const title = cleanTitle($('ed_title') && $('ed_title').value);
    busy = true; status('Saving "' + title + '"…');
    try {
      const list = (await myList()).filter(c => c.title !== title);
      list.unshift({ title, cfg: cleanTune(draft), at: Date.now() });
      if (list.length > MINE_MAX) { status('You can keep ' + MINE_MAX + ' creations. Delete one first.'); busy = false; return; }
      await writeMine(list);
      status('Saved "' + title + '".' + (db ? ' Anyone who opens this game can now find it here and play it.' : ' It is kept on this device.'));
    } catch (e) { status(/not_writer|permission|denied|forbidden/i.test(String(e && (e.code || e.message))) ? 'Your access to this game does not allow saving. Ask the owner for edit or contribute access.' : 'Could not save just now: ' + String(e && e.message || e).slice(0, 80)); }
    busy = false;
  }
  async function deleteMine(c) {
    if (busy) return; busy = true;
    try { const list = (await myList()).filter(x => !(x.title === c.title && x.at === c.at)); await writeMine(list); status('Deleted "' + c.title + '".'); }
    catch (e) { status('Could not delete just now: ' + String(e && e.message || e).slice(0, 80)); }
    busy = false;
  }
  // ---------- connecting ----------
  async function connect() {
    try {
      if (!window.claude || typeof window.claude.use !== 'function') { gotCreations(localDocs()); status(describe()); return; }
      const timer = setTimeout(() => { if (!ready) status('The shared settings are taking a while to load.'); }, 10000);
      db = await window.claude.use('db');
      if (!db) { clearTimeout(timer); gotCreations(localDocs()); status(describe()); return; }
      db.doc('tuning/current').onSnapshot(snap => { clearTimeout(timer); if (snap.metadata && snap.metadata.fromCache && !snap.exists) return; received(snap.exists ? snap.data() : null); },
        err => { clearTimeout(timer); ready = true; status('Could not load the shared settings: ' + String(err && err.message || err).slice(0, 80)); });
      try { const user = await window.claude.use('user'); uid = user ? await user.id() : null; } catch (e) { uid = null; }
      db.collection('creations').onSnapshot(snap => { if (snap.metadata && snap.metadata.fromCache && !snap.docs.length) return; gotCreations(snap.docs.map(d => ({ id: d.id, data: d.data() }))); },
        () => { creationsReady = true; });
    } catch (e) { status(describe()); }
  }
  draft = cleanTune(TUNE);
  $('editorBtn').onclick = () => open('menu');
  $('edPlay').onclick = play; $('edClose').onclick = close;
  connect(); syncTouch();
  return { open, close };
})();
