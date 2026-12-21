'use strict';
// SPREAD: the facility as a place. Notes left on walls (what the staff knew), specimen jars hidden one per floor,
// a PA system that talks to itself, a look ahead when the hive reaches a new floor, delivery vans at the loading
// docks, and rare things that turn up about once in a hundred rooms.

// ---------- what the staff wrote down ----------
// Origins are never explained. The notes only show what people here saw, guessed and were told.
const NOTES = [
  [1, 'Whiteboard: "DISH 7: DO NOT AGITATE. It moves toward warmth, not light. Logged by night shift."'],
  [1, 'Memo: "Reminder: all biological waste goes in the RED bins. The grey bins go to the canteen compost."'],
  [1, 'Sticky note: "Who keeps leaving the coffee pot on next to the sample hood??"'],
  [1, 'Lab book, page torn: "...the core sample came up with it already inside. Four hundred metres of rock, and it was alive."'],
  [1, 'Poster: "SEE SOMETHING? SAY SOMETHING. Unusual behaviour in colleagues must be reported to Security."'],
  [2, 'Clipboard: "Cold store 3 temperature drift again. Specimens fine. Better than fine."'],
  [2, 'Memo: "To all staff: the twitching reported in Cold Storage is a known side effect of the booster. Nothing to worry about."'],
  [2, 'Whiteboard: "Response to cold: dormant. Response to heat: aggressive. Response to fire: none survive. KEEP THE BURNERS."'],
  [2, 'Note in a locker: "If you are reading this I did not make it to the lift. Do not trust anyone who stops blinking."'],
  [3, 'Lab book: "Subject 12 followed subject 9 across the room. They had never met. They walked in step."'],
  [3, 'Memo: "Funding confirmed. Whatever this is, the client wants more of it, and wants it obedient."'],
  [3, 'Whiteboard: "HIVE RANGE ~ grows with numbers. Isolate one and it fails within minutes. ISOLATE. ISOLATE. ISOLATE."'],
  [3, 'Sticky note: "the rats got in again. the rats are not acting like rats."'],
  [4, 'Maintenance log: "Grinder 2 jammed with something that kept moving after it stopped. Flushed to reclamation."'],
  [4, 'Memo: "Reclamation is closed to all staff until further notice. Do not drink from the taps on this level."'],
  [4, 'Whiteboard: "Water slows it. Water does not kill it. Thirty seconds under and they come apart."'],
  [5, 'Security briefing: "Rifles are authorised below Level 4. Aim for the ones that move together."'],
  [5, 'Duty roster: "Containment teams rotate every six hours. Nobody does a double shift. Nobody."'],
  [5, 'Note taped to a monitor: "Camera 14 keeps showing people standing still in the dark. When I go and look, nobody is there."'],
  [6, 'Containment log: "Batch 40 breached. Purged. Batch 41 breached. Purged. Batch 42 is watching us through the glass."'],
  [6, 'Memo, stamped CONFIDENTIAL: "Origin remains undetermined. Three hypotheses. None of them are good."'],
  [7, 'Scrawled on a wall: "IT WANTS TO GO UP"'],
  [7, 'Lab book, last page: "It is not trying to escape. It is trying to reach the city."'],
  [8, 'Evacuation order: "Sublevels 8 and below are sealed. Personnel remaining below are presumed lost."'],
  [9, 'Scratched into the paint: "the roots go everywhere. under the whole city."']
];
const RARE = {
  party: 'Somebody is having a birthday. Everyone is crowded round the cake.',
  asleep: 'The night shift never woke up. Everyone in here is asleep at their post.',
  loose: 'Something already got out of its tank in here. It is not on anyone\'s side.',
  frozen: 'The heating failed in this room. Everything is iced over.'
};
const PA_AMBIENT = [
  'Doctor Halvorsen to Lab Four, please. Doctor Halvorsen.',
  'Reminder: the canteen closes at fourteen hundred.',
  'Would the owner of a grey hatchback please move it from the loading dock.',
  'All staff: routine bio-sweep this afternoon. Remain at your stations.',
  'Maintenance to the cold store. Maintenance to the cold store.',
  'This is a drill. Please disregard any alarms in the next ten minutes.',
  'Visitors must be accompanied at all times.',
  'Lost property: one security badge, found near the checkpoint.'
];

// ---------- the generator: notes, jars, vans, rare rooms ----------
FOODS.cake = ['Birthday cake', 'Burrow into the icing', 6];
DEVICES.cake = { name: 'Birthday cake', food: true, serves: 6, label: d => d.eaten || d.tainted ? '' : 'Burrow into the icing', use: (d, act) => taint(d, act) };
function dressFacility(L, from) {
  const seed = L.seed || 1, rnd = (k) => hash(seed * 3.17 + k * 1.913);
  L.notes = L.notes || []; L.jars = L.jars || []; L.vans = L.vans || []; L.rare = L.rare || [];
  const rooms = L.rooms, skip = ['start', 'descent', 'exitLock', 'outside'];
  for (let i = from; i < rooms.length; i++) {
    const rm = rooms[i]; if (skip.includes(rm.type)) continue;
    const x0 = rm.x0, x1 = rooms[i + 1] ? rooms[i + 1].x0 : x0 + 1000, w = x1 - x0, layer = L.depthAt ? L.depthAt(x0 + 10) : 1;
    if (rm.type === 'loading') L.vans.push({ x: Math.round(x0 + w - 380), next: 8 + rnd(x0 + 11) * 10, left: 2, t: 0 });   // the loading dock gets deliveries
    if (rm.part) continue;
    // a note on the wall, one room in three
    if (rnd(x0) < .34) {
      const pool = NOTES.filter(n => n[0] <= layer && n[0] >= layer - 2), used = new Set(L.notes.map(n => n.text));
      const pick = pool.filter(n => !used.has(n[1])); const n = (pick.length ? pick : pool)[Math.floor(rnd(x0 + 7) * (pick.length || pool.length))];
      if (n) L.notes.push({ x: Math.round(x0 + 140 + rnd(x0 + 3) * (w - 280)), text: n[1], kind: n[1].startsWith('Whiteboard') ? 'board' : n[1].startsWith('Poster') ? 'poster' : 'memo' });
    }
    // about one room in a hundred is something you have not seen before
    const roll = (typeof window !== 'undefined' && window.__forceRare) ? 0 : rnd(x0 + 29);
    if (roll < .01 && ['staff', 'patrol', 'clearance', 'tanks', 'plate', 'scale'].includes(rm.type)) {
      const kinds = Object.keys(RARE), kind = (typeof window !== 'undefined' && window.__forceRare && RARE[window.__forceRare]) ? window.__forceRare : kinds[Math.floor(rnd(x0 + 31) * kinds.length)];
      const cx = x0 + Math.round(w * .5);
      L.rare.push({ x: cx, kind });
      if (kind === 'party') { L.devices.push({ type: 'cake', x: cx, y: -60, id: 'cake' + cx }); L.decor.push({ type: 'bench', x: cx - 70, w: 150 }); for (let k = 0; k < 5; k++) L.npcs.push({ type: ['researcher', 'worker', 'tech', 'researcher', 'worker'][k], x: cx - 150 + k * 70 + (k > 1 ? 70 : 0), state: 'idle', face: k < 2 ? 1 : -1 }); }
      if (kind === 'asleep') for (const s of L.npcs) if (s.x > x0 && s.x < x1 && !CRITTERS[s.type] && s.type !== 'specimen') { s.state = 'out'; s.extra = Object.assign({}, s.extra, { asleep: true }); }
      if (kind === 'loose') L.npcs.push({ type: 'specimen', x: cx + 160, state: 'hunt', face: -1 });
      if (kind === 'frozen') { L.frozen = L.frozen || []; L.frozen.push([x0 + 60, x1 - 60]); }
    }
  }
  // one specimen jar per floor, tucked somewhere: up on a deck, in a side room, or at the back of a room
  const layers = new Set(rooms.slice(from).map(r => L.depthAt ? L.depthAt(r.x0 + 10) : 1));
  for (const k of layers) {
    if (L.jars.some(j => j.layer === k)) continue;
    const decks = L.steps.filter(s => s.deck && (L.depthAt ? L.depthAt(s.x0) : 1) === k), ann = (L.annexes || []).filter(a => (L.depthAt ? L.depthAt(a.door) : 1) === k);
    if (decks.length) { const s = decks[Math.floor(rnd(k * 13) * decks.length)]; L.jars.push({ x: Math.round(s.x1 - 30), y: s.y, layer: k }); }
    else if (ann.length) { const a = ann[Math.floor(rnd(k * 17) * ann.length)]; L.jars.push({ x: Math.round(a.x0 + a.w - 90), y: 0, layer: k }); }
    else { const rs = rooms.filter(r => !skip.includes(r.type) && (L.depthAt ? L.depthAt(r.x0 + 10) : 1) === k); if (rs.length > 1) { const r = rs[rs.length - 1]; L.jars.push({ x: Math.round(r.x0 + 60), y: 0, layer: k }); } }
  }
}
// wrap the generator so every facility (and every room it grows later) gets dressed
{ const _build = buildOutbreak;
  buildOutbreak = function (seed, o) {
    const L = _build(seed, o); L.seed = L.seed || seed; dressFacility(L, 0); L._dressed = L.rooms.length;
    // about one run in a hundred is a rare strain
    L.goldStrain = (typeof window !== 'undefined' && window.__forceGold) || hash(seed * 7.77 + 1.3) < .01;
    const grow = L.grow;
    if (grow) L.grow = () => { const r = grow(); dressFacility(L, L._dressed || 0); L._dressed = L.rooms.length; return r; };
    return L;
  };
}

// ---------- at run time ----------
function world2Step(dt) {
  if (!LV || !G.intro || !G.intro.done || G.ending) return;
  const act = living(), st = G.stats || {};
  // reading the notes: a host walking past one reads it out
  for (const n of LV.notes || []) if (!n.read && act.some(h => !isCritter(h) && Math.abs(h.x - n.x) < 30 && h.y > -40)) { n.read = true; st.notes = (st.notes || 0) + 1; hint(n.text, 5, true); Sound.fx.ui(); }
  // a ladder under the hive: say how to use it
  if (settings.hints && !G.notice) for (const l of LV.ladders || []) { const h = act.find(q => !isCritter(q) && !q.climbL && Math.abs(q.x - l.x) < 16); if (!h) continue;
    if (l.up && h.y > l.top + 20) hint('The ladder is pulled up. Someone has to get up there and let it down', .4, true);
    else if (!l.up && h.y > l.top + 20) hint(btnName('up') + '  Climb the ladder', .4, true); else if (Math.abs(h.y - l.top) < 6) hint(btnName('down') + '  Climb down', .4, true); break; }
  // specimen jars
  for (const j of LV.jars || []) if (!j.taken && act.some(h => Math.abs(h.x - j.x) < 22 && Math.abs(h.y - j.y) < 30)) {
    j.taken = true; st.jars = (st.jars || 0) + 1; hint(pickFrom(['A specimen jar. Something inside it turns to face the hive.', 'A specimen jar, labelled in a hand that shook. It is warm.', 'Another jar. The thing inside is the same as the parasite. Older.']), 3, true);
    Sound.fx.infect(panOf(j.x)); G.fx.push({ kind: 'ring', x: j.x, y: j.y - 20, r: 50, t: 0, dur: .5, c: [200, 40, 50] });
  }
  // rare rooms: tell the player once, as they arrive
  for (const r of LV.rare || []) if (!r.told && act.some(h => Math.abs(h.x - r.x) < 600)) { r.told = true; st.rare = (st.rare || 0) + 1; hint('Rare: ' + RARE[r.kind], 4, true); }
  for (const [a, b] of LV.frozen || []) { if (!LV.zones.some(z => z.frozenRoom === a)) LV.zones.push({ kind: 'ice', x0: a, x1: b, frozenRoom: a, born: G.time }); }
  // delivery vans at the loading dock
  for (const v of LV.vans || []) {
    if (v.t > 0) { v.t -= dt; if (v.t <= 0 && v.spawned) v.gone = true; continue; }
    if (v.left <= 0 || !act.some(h => Math.abs(h.x - v.x) < 1300)) continue;
    v.next -= dt; if (v.next > 0) continue;
    v.left--; v.next = 40 + Math.random() * 30; v.t = 6; v.spawned = true; v.gone = false;
    for (let k = 0; k < 2; k++) { const n = makeNpc({ type: k ? 'worker' : 'tech', x: v.x + 30 + k * 26, state: 'walkin', face: -1 }); n.target = v.x - 160 - k * 70; n.y = groundAt(n.x); G.npcs.push(n); }
    hint('A delivery van backs up to the dock. Two more people.', 2.4, true); Sound.fx.machine(panOf(v.x));
  }
  // the PA: now and then, and when an alarm first goes off on the upper floors
  G.paNext = (G.paNext == null ? 50 + Math.random() * 40 : G.paNext) - dt;
  if (G.paNext <= 0 && LV.mode === 'outbreak' && !G.alarm) { G.paNext = 70 + Math.random() * 70; announce(pickFrom(PA_AMBIENT)); }
  if (G.alarm && !G.paAlarmWas && !(G.time - (G.paT || -99) < 8) && LV.mode === 'outbreak') announce(pickFrom(['Security to ' + LV.layerName(G.depth || 1) + '. Code red.', 'Attention: contamination alert. Remain where you are.', 'All personnel: lock down your sections.']));
  G.paAlarmWas = G.alarm;
  // the rare strain: a golden shimmer off every host, and the hive holds together further
  if (LV.goldStrain) { if (!G.goldTold) { G.goldTold = true; hint('Rare strain: this parasite is not like the others. It glitters.', 4, true); } G.reachBoost = Math.max(G.reachBoost || 0, G.time + 1); if (Math.random() < dt * 6) { const h = act[Math.floor(Math.random() * act.length)]; if (h) G.particles.push({ x: h.x + rand(-8, 8), y: h.y - rand(20, 90) * h.H, vx: rand(-20, 20), vy: -rand(10, 40), size: 1, life: .6, kind: 'spark' }); } }
}
// a new floor: the camera looks ahead for a moment, and the PA greets nobody in particular
function newFloor(k, x) {
  G.reveal = { t: 0, x: x + (G.lastDir || 1) * 900 };
  announce(pickFrom(['Welcome to ' + LV.layerName(k) + '. Please keep your badge visible.', LV.layerName(k) + ': restricted area. Authorised personnel only.', 'You are entering ' + LV.layerName(k) + '. Mind the step.']));
}

// ---------- drawing ----------
function drawWorld2(l, r) {
  for (const n of LV.notes || []) if (n.x > l - 60 && n.x < r + 60) {
    if (n.kind === 'board') { rect(n.x - 46, -168, 92, 58, '#d8dcd8'); rect(n.x - 48, -170, 96, 3, '#6a7074'); rect(n.x - 48, -110, 96, 3, '#6a7074');
      for (let k = 0; k < 4; k++) line(n.x - 38, -156 + k * 11, n.x - 38 + 30 + hash(n.x + k) * 44, -156 + k * 11 + (hash(n.x * k) - .5) * 3, k === 2 ? 'rgba(170,40,40,.7)' : 'rgba(40,60,90,.7)', 1.5); }
    else if (n.kind === 'poster') { rect(n.x - 22, -178, 44, 60, '#b8a070'); rect(n.x - 18, -172, 36, 14, '#7a2a2a'); for (let k = 0; k < 3; k++) rect(n.x - 15, -152 + k * 9, 30, 3, 'rgba(40,30,20,.5)'); }
    else { rect(n.x - 10, -140, 20, 26, '#e0dcc8'); ell(n.x, -138, 2, 2, '#a02a2a'); for (let k = 0; k < 4; k++) rect(n.x - 7, -132 + k * 5, 14, 1.5, 'rgba(40,40,40,.45)'); }
    if (!n.read) { g.globalAlpha = .25 + .15 * Math.sin(G.time * 2 + n.x); ell(n.x, -140, 30, 30, 'rgba(230,220,180,.15)'); g.globalAlpha = 1; }
  }
  for (const j of LV.jars || []) if (!j.taken && j.x > l - 30 && j.x < r + 30) {
    const y = j.y; rect(j.x - 7, y - 22, 14, 22, 'rgba(170,200,190,.35)'); rect(j.x - 8, y - 25, 16, 4, '#4a5254');
    const k = Math.sin(G.time * 1.7 + j.x); line(j.x - 3, y - 6, j.x + 2, y - 12 + k * 2, 'rgba(150,20,30,.95)', 3); ell(j.x, y - 12, 9, 9, 'rgba(200,40,50,.12)');
  }
  for (const v of LV.vans || []) if (v.t > 0 && v.x > l - 200 && v.x < r + 200) {   // seen through the dock door, backed up to the bay
    const k = smooth(clamp((6 - v.t) / 1.2, 0, 1)) * smooth(clamp(v.t / 1, 0, 1)), x = v.x + 40 + (1 - k) * 160;
    g.globalAlpha = .9 * k; rect(x - 10, -150, 150, 112, '#c8ccc8'); rect(x - 10, -150, 150, 8, '#9aa0a0'); rect(x + 110, -132, 26, 30, '#3a4a54'); ell(x + 20, -36, 14, 14, '#1a1c1e'); ell(x + 110, -36, 14, 14, '#1a1c1e'); rect(x - 10, -60, 6, 10, '#d04030'); g.globalAlpha = 1;
  }
  for (const r2 of LV.rare || []) if (r2.kind === 'party' && r2.x > l - 200 && r2.x < r + 200) {
    for (let k = 0; k < 9; k++) { const x = r2.x - 120 + k * 30; ell(x, -196 + Math.sin(k) * 4, 7, 9, ['#c04050', '#4070c0', '#d0b040'][k % 3]); line(x, -187, x + 2, -160, 'rgba(200,200,200,.4)', 1); }
  }
  for (const d of LV.devices || []) if (d.type === 'cake' && !d.eaten && d.x > l - 40 && d.x < r + 40) { rect(d.x - 16, -74, 32, 14, '#e8d8d0'); rect(d.x - 16, -76, 32, 4, '#f0e8f0'); for (let k = 0; k < 4; k++) { rect(d.x - 11 + k * 7, -84, 2, 8, '#e0e0f0'); ell(d.x - 10 + k * 7, -86, 1.5, 2.5, '#ffc040'); } }
}
