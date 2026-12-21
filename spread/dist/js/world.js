'use strict';
// SPREAD rebuild: levels as data. Story mode is one fixed level; Outbreak mode builds a new one every run (gen.js).
const WORLD = { left: 70, right: 7660, ceiling: -430 };
const THEMES = {
  lab:         { tint: [24, 34, 44], fog: '#5d7f8a', ambient: '#2a3a46', wall: [64, 72, 76] },
  office:      { tint: [22, 30, 38], fog: '#56707a', ambient: '#25323c', wall: [62, 68, 72] },
  industrial:  { tint: [34, 28, 24], fog: '#7a6a58', ambient: '#352b24', wall: [70, 64, 56] },
  lock:        { tint: [26, 30, 34], fog: '#5e6a70', ambient: '#272e34', wall: [58, 64, 68] },
  flood:       { tint: [18, 34, 40], fog: '#4f7f88', ambient: '#1e3238', wall: [52, 66, 70] },
  furnace:     { tint: [40, 24, 16], fog: '#8a5a3a', ambient: '#3a2418', wall: [62, 48, 40] },
  containment: { tint: [36, 20, 22], fog: '#6f4a4c', ambient: '#301c1e', wall: [86, 92, 94] },
  cold:        { tint: [20, 30, 46], fog: '#7f9fbf', ambient: '#22324a', wall: [70, 82, 96] },
  bio:         { tint: [22, 36, 24], fog: '#6a8f5f', ambient: '#203424', wall: [54, 68, 56] },
  exterior:    { tint: [14, 20, 34], fog: '#41566f', ambient: '#1a2436', wall: [20, 24, 30], outdoor: true }
};
let LV = null;
// Tuning that the shared editor can change. Defaults reproduce the designed game exactly.
const HAZARD_ROOMS = ['grinder', 'plate', 'reservoir', 'vents', 'fans', 'magnet', 'tanks', 'press', 'platforms', 'scale', 'decon', 'drone', 'highSwitch', 'gasGuards', 'twoKeys', 'acidWalk'];
// [section, key, label, lo, hi, step, kind]; kind: undefined = slider, 'toggle' = on/off, 'number' = typed number, 'hue' = colour wheel
const TUNE_FIELDS = [
  ['Difficulty', 'toughness', 'Host toughness (falls, acid, fire, shoves)', .4, 2.5, .1], ['Difficulty', 'lungs', 'Breath under water', .4, 3, .1],
  ['Difficulty', 'staffFear', 'How easily staff panic', 0, 3, .1], ['Difficulty', 'staffSpeed', 'Staff speed', .5, 2, .1],
  ['Difficulty', 'pace', 'Machine speed (vents, presses, fans)', .6, 1.6, .05], ['Difficulty', 'guardBonus', 'Extra guards', 0, 4, 1],
  ['Difficulty', 'startHosts', 'Extra hosts at the start', 0, 8, 1], ['Difficulty', 'ironman', 'No checkpoints: losing the hive starts a new run from the dish (off = checkpoints)', 0, 1, 1, 'toggle'], ['Difficulty', 'touch', 'Infect anyone by touch (no need to expose them first)', 0, 1, 1, 'toggle'],
  ['Hive stats', 'walk', 'Walking speed', 60, 200, 4], ['Hive stats', 'sprint', 'Running speed', 120, 360, 5], ['Hive stats', 'jump', 'Jump strength', 250, 600, 10],
  ['Hive stats', 'gravity', 'Gravity', 600, 2000, 25], ['Hive stats', 'accel', 'Grip (how fast hosts start and stop)', 4, 30, 1], ['Hive stats', 'air', 'Steering in the air', 0, 1, .05],
  ['Hive stats', 'reach', 'How far the hive can stretch', 250, 800, 10], ['Hive stats', 'hostSize', 'Host size', .7, 1.4, .05],
  ['Moves', 'airJumps', 'Jumps in the air', 0, 3, 1], ['Moves', 'dash', 'Dash (RB / C key, 0 = off)', 0, 700, 25], ['Moves', 'glide', 'Glide when holding jump (0 = off)', 0, 300, 10],
  ['Moves', 'slam', 'Ground slam (down + jump in the air) stuns staff and cracks tanks', 0, 1, 1, 'toggle'], ['Moves', 'varJump', 'Short hop when jump is tapped', 0, 1, 1, 'toggle'],
  ['Mutations', 'cooldown', 'Mutation recovery time', .2, 3, .1], ['Mutations', 'ammo', 'Gear ammo multiplier', .5, 5, .5],
  ['Mutations', 'gearMin', 'Least gear in a run', 0, 8, 1], ['Mutations', 'gearMax', 'Most gear in a run', 0, 10, 1],
  ['Look', 'hue', 'Parasite colour', 0, 359, 1, 'hue'], ['Look', 'marks', 'How much the parasite shows (0 none – 3 tendrils)', 0, 3, 1], ['Look', 'pallor', 'Host pallor', 0, 1, .05],
  ['Stage', 'seed', 'Facility seed (0 = new every run)', 0, 999999, 1, 'number'],
  ['Stage', 'roomsMin', 'Fewest rooms', 1, 12, 1], ['Stage', 'roomsMax', 'Most rooms', 1, 14, 1],
  ['Stage', 'stationsMin', 'Fewest puzzles per room', 1, 4, 1], ['Stage', 'stationsMax', 'Most puzzles per room', 1, 5, 1],
  ['Stage', 'expMin', 'Fewest experiments', 0, 6, 1], ['Stage', 'expMax', 'Most experiments', 0, 8, 1]
];
// one-word choices: [section, key, label, options]
const TUNE_CHOICES = [
  ['Look', 'zero', 'Patient zero', ['researcher', 'worker', 'tech']],
  ['Mutations', 'mutation', 'Mutation', ['random', 'none', 'rupture', 'pounce', 'shriek', 'lash']]
];
const TUNE_DEFAULTS = { toughness: 1, lungs: 1, staffFear: 1, staffSpeed: 1, pace: 1, guardBonus: 0, startHosts: 0, ironman: 1, touch: 0,
  walk: 104, sprint: 205, jump: 380, gravity: 1250, accel: 15, air: .6, reach: 430, hostSize: 1,
  airJumps: 0, dash: 0, glide: 0, slam: 0, varJump: 1, cooldown: 1, ammo: 1, gearMin: 2, gearMax: 4,
  hue: 355, marks: 1, pallor: .12, seed: 0, roomsMin: 5, roomsMax: 7, stationsMin: 2, stationsMax: 3, expMin: 2, expMax: 3,
  zero: 'researcher', mutation: 'random', seq: [], exps: [], off: [], note: '' };
const DIFFICULTY = {
  Gentle: { toughness: 2, lungs: 2, staffFear: .6, staffSpeed: .8, pace: .8, guardBonus: 0, startHosts: 3, ironman: 0, cooldown: .5, ammo: 2, gearMin: 3, gearMax: 6 },
  Normal: { toughness: 1, lungs: 1, staffFear: 1, staffSpeed: 1, pace: 1, guardBonus: 0, startHosts: 0, ironman: 1, cooldown: 1, ammo: 1, gearMin: 2, gearMax: 4 },
  Hard: { toughness: .75, lungs: .8, staffFear: 1.4, staffSpeed: 1.2, pace: 1.15, guardBonus: 1, startHosts: 0, ironman: 1, cooldown: 1.4, ammo: 1, gearMin: 1, gearMax: 2 },
  Brutal: { toughness: .5, lungs: .6, staffFear: 2, staffSpeed: 1.5, pace: 1.3, guardBonus: 2, startHosts: 0, ironman: 1, cooldown: 2, ammo: .5, gearMin: 0, gearMax: 1 }
};
const STAGE_PARTS = ['staff', ...HAZARD_ROOMS];
let TUNE = JSON.parse(JSON.stringify(TUNE_DEFAULTS));
// Shared data is untrusted: keep only known keys, numbers inside their ranges, known words, short text.
function cleanTune(c) {
  const t = JSON.parse(JSON.stringify(TUNE_DEFAULTS)); if (!c || typeof c !== 'object') return t;
  for (const [, k, , lo, hi, step] of TUNE_FIELDS) if (typeof c[k] === 'number' && isFinite(c[k])) t[k] = Math.min(hi, Math.max(lo, step >= 1 ? Math.round(c[k]) : c[k]));
  for (const [, k, , opts] of TUNE_CHOICES) if (opts.includes(c[k])) t[k] = c[k];
  if (Array.isArray(c.off)) t.off = c.off.filter(x => typeof x === 'string' && x.length < 40).slice(0, 80);
  if (Array.isArray(c.seq)) t.seq = c.seq.filter(x => STAGE_PARTS.includes(x)).slice(0, 40);
  if (Array.isArray(c.exps)) t.exps = c.exps.filter(x => typeof x === 'string' && x.length < 20).slice(0, 8);
  if (typeof c.note === 'string') t.note = c.note.slice(0, 100);
  return t;
}
function applyTune(c) { TUNE = cleanTune(c); }
const tuneOn = id => !TUNE.off.includes(id);
function mulberry(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const EXP_DEFAULT = { gravity: 1, speed: 1, jump: 1, water: 1, spray: 1, bounce: 0, explode: false, conga: 0, rebel: false, hiccups: false, slippery: false, npcFear: 1, armor: 0, fragile: false, spores: false, size: 1, npcSpeed: 1, drunk: false, magnetAll: false, sticky: false };
function emptyLevel(mode, seed) {
  return {
    mode, seed, rooms: [], themes: [], pools: [], vents: [], grinders: [], barriers: [], buttons: [], plates: [], valves: [],
    elevators: [], posts: [], fans: [], magnets: [], tanks: [], conveyors: [], presses: [], steps: [], ladders: [], pads: [], scales: [], sprayers: [], drones: [], pickups: [], ability: null,
    lights: [], decor: [], npcs: [], zones: [], props: [], devices: [], annexes: [], dish: 300, end: 0, exp: Object.assign({}, EXP_DEFAULT), expList: []
  };
}
function themeAt(x) { let t = LV.themes[0]; for (const q of LV.themes) if (x >= q.x) t = q; return t; }
function poolAt(x) { for (const p of LV.pools) if (x > p.x0 && x < p.x1) return p; return null; }
function groundAt(x) {
  for (const p of LV.pools) if (x > p.x0 && x < p.x1) { const a = x - p.x0, b = p.x1 - x; return Math.min(p.depth, a * p.depth / p.slope, b * p.depth / p.slope); }
  for (const s of LV.steps) if (!s.deck && x >= s.x0 && x < s.x1) return s.y;   // a deck stands on legs: bodies walk under it
  return 0;
}
function ventPhase(v, time) { return ((time + v.offset) % v.period + v.period) % v.period; }
function ventActive(v, time) { return ventPhase(v, time) < v.on; }
function ventWarning(v, time) { return ventPhase(v, time) > v.period - .55; }
function cycleOn(d, time) { if (d.off) return false; if (!d.period) return true; return ((time + d.offset) % d.period + d.period) % d.period < d.on; }

// ---------- builders shared by both modes ----------
const B = {
  theme(L, x, id) { L.themes.push(Object.assign({ x, id }, THEMES[id])); },
  light(L, x, c, r = 420, flick = 0, y = -360) { L.lights.push({ x, y, c, r, cone: true, flick }); },
  npc(L, type, x, state, face = 1, extra) { L.npcs.push({ type, x, state, face, extra }); },
  barrier(L, id, x, kind, h, o = {}) { const b = Object.assign({ id, x, open: 0, kind, h }, o); L.barriers.push(b); return b; },
  decor(L, type, x, o = {}) { L.decor.push(Object.assign({ type, x }, o)); }
};
const LIGHT = { cold: [190, 225, 230], office: [175, 205, 210], sodium: [230, 170, 110], green: [140, 200, 200], fire: [210, 150, 110], white: [215, 220, 225], blue: [170, 200, 240], bio: [170, 220, 150] };

// ---------- Story: the designed facility ----------
function buildStory() {
  const L = emptyLevel('story', 0);
  [['lab', 0], ['office', 1000], ['industrial', 2000], ['lock', 2900], ['flood', 3700], ['furnace', 5000], ['containment', 5850], ['exterior', 6750]].forEach(([id, x]) => B.theme(L, x, id));
  L.rooms = [0, 1000, 2000, 2900, 3700, 5000, 5850, 6750].map((x, i) => ({ x0: x, type: 'story' + i }));
  L.pools.push({ x0: 3860, x1: 4960, slope: 120, depth: 158, water: 0 });
  L.vents.push({ x: 5290, period: 2.9, offset: 0, on: 1.05 }, { x: 5510, period: 2.9, offset: 1.15, on: 1.05 }, { x: 5730, period: 2.3, offset: 1.8, on: 1.05 });
  L.grinders.push({ x: 2300, busy: 0, run: 0 });
  B.barrier(L, 'partition', 2440, 'glass', 150);
  B.barrier(L, 'shutter', 3500, 'shutter', 270);
  B.barrier(L, 'heavy', 6650, 'heavy', 280, { need: 3 });
  L.buttons.push({ x: 2810, barrier: 'partition' });
  L.plates.push({ x: 3060, target: 'shutter' });
  L.valves.push({ x: 3770, pool: 0 });
  L.posts.push({ x: 6455, door: 6560, need: 4, alarm: 5860 });
  L.elevators.push({ x: 5985, trigger: 5860, spawn: ['worker', 'researcher'] });
  L.end = 7330; L.right = 7660;
  // lights
  B.light(L, 180, LIGHT.cold); B.light(L, 560, LIGHT.cold, 420, .6); B.light(L, 880, LIGHT.cold, 360);
  for (let x = 1150; x < 2000; x += 300) B.light(L, x, LIGHT.office, 360, x === 1750 ? .9 : 0);
  B.light(L, 2150, LIGHT.sodium, 460, 0, -380); B.light(L, 2600, LIGHT.sodium, 460, .3, -380);
  B.light(L, 3080, LIGHT.office, 380); B.light(L, 3420, LIGHT.office, 340, .5);
  B.light(L, 3800, LIGHT.green, 420, 0, -380); B.light(L, 4300, LIGHT.green, 480, .25, -390); B.light(L, 4800, LIGHT.green, 420, 0, -380);
  B.light(L, 5100, LIGHT.fire, 300, 0, -380); B.light(L, 5800, LIGHT.fire, 300, 0, -380);
  B.light(L, 6050, LIGHT.white, 420, 0, -380); B.light(L, 6420, LIGHT.white, 460, 0, -380);
  B.light(L, 7050, [240, 175, 105], 520, .15, -330);
  // decor
  B.decor(L, 'labWindows', 40, { w: 960 }); B.decor(L, 'bench', 140, { w: 320, monitor: 160 }); B.decor(L, 'dish', 300);
  B.decor(L, 'hood', 500); B.decor(L, 'bench', 600, { w: 150, monitor: 640 }); B.decor(L, 'tank', 800, { h: 170 }); B.decor(L, 'tank', 910, { h: 180, w: 58 });
  B.decor(L, 'door', 990); B.decor(L, 'sign', 1010, { text: 'LAB 3' });
  B.decor(L, 'obsWindows', 1110, { w: 880 }); B.decor(L, 'lockers', 1300); B.decor(L, 'bucket', 1215); B.decor(L, 'bench', 1700, { w: 140, monitor: 1735 }); B.decor(L, 'notice', 1560);
  B.decor(L, 'sign', 1880, { text: 'PROCESSING' }); B.decor(L, 'door', 1990);
  B.decor(L, 'stairs', 2180); B.decor(L, 'bench', 2520, { w: 110, monitor: 2545 }); B.decor(L, 'belt', 2630, { w: 220 }); B.decor(L, 'sign', 2080, { text: 'RECLAMATION' });
  B.decor(L, 'racks', 2960, { w: 500 }); B.decor(L, 'sign', 3300, { text: 'LOCK B' });
  B.decor(L, 'inflow', 4280); B.decor(L, 'ladder', 4840); B.decor(L, 'sign', 3900, { text: 'RESERVOIR 2' });
  B.decor(L, 'furnaces', 5060, { w: 780 }); B.decor(L, 'sign', 5200, { text: 'INCINERATION', c: '#e0b090' });
  B.decor(L, 'panels', 5860, { w: 890 }); B.decor(L, 'booth', 6330); B.decor(L, 'door', SPOT_GUARD_DOOR - 50, { h: 230 }); B.decor(L, 'sign', 6120, { text: 'CONTAINMENT', c: '#e8c8c0' });
  B.decor(L, 'exterior', 6750, { w: 950 });
  // people
  B.npc(L, 'researcher', 600, 'walkin', -1, { target: 352 });
  B.npc(L, 'researcher', 655, 'type'); B.npc(L, 'tech', 840, 'clipboard', -1);
  B.npc(L, 'worker', 1260, 'mop'); B.npc(L, 'researcher', 1520, 'clipboard'); B.npc(L, 'worker', 1760, 'type');
  B.npc(L, 'tech', 2130, 'inspect'); B.npc(L, 'worker', 2565, 'type'); B.npc(L, 'tech', 2655, 'mop', -1); B.npc(L, 'worker', 2745, 'clipboard', -1);
  B.npc(L, 'guard', 6400, 'guard', -1, { post: 0 }); B.npc(L, 'guard', 6455, 'guard', -1, { post: 0 }); B.npc(L, 'guard', 6510, 'guard', -1, { post: 0 });
  return L;
}
const SPOT_GUARD_DOOR = 6560;
