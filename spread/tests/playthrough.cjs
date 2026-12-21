// Bot playthrough of the whole facility using the real game rules (no rendering).
// Run from the project root: node tests/playthrough.cjs   (SPREAD_SEED=n for other random seeds)
const fs = require('fs'), vm = require('vm'), assert = require('assert');
let st = (+process.env.SPREAD_SEED || 7) >>> 0;
const M = Object.create(Math); M.random = () => { st = (st * 1664525 + 1013904223) >>> 0; return st / 4294967296; };
const el = () => ({ style: {}, classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, dataset: {} });
const sandbox = {
  console, Math: M, assert,
  document: { getElementById: () => null, querySelectorAll: () => [], createElement: () => el() },
  window: {}, navigator: {}, addEventListener() {}, matchMedia: () => ({ matches: false }), devicePixelRatio: 1, innerWidth: 1280, innerHeight: 720,
  localStorage: { m: {}, getItem(k) { return this.m[k] ?? null; }, setItem(k, v) { this.m[k] = v; }, removeItem(k) { delete this.m[k]; } },
  performance: { now: () => 0 }, requestAnimationFrame() {}
};
vm.createContext(sandbox);
for (const f of ['core', 'world', 'actors', 'game', 'items', 'props', 'exposure', 'creatures', 'gen', 'world2']) vm.runInContext(fs.readFileSync(`dist/js/${f}.js`, 'utf8'), sandbox, { filename: f + '.js' });
vm.runInContext(`
let I = {}; Input.setSim(() => { const r = I; I = Object.assign({}, I, { jump: false, interact: false, hold: false }); return r; });
let T = 0; const log = [];
function tick(n = 1) { for (let i = 0; i < n; i++) { G.input = Input.read(); step(1 / 60); T += 1 / 60; } }
function act() { return controllable(); }
function lead() { const a = act(); return a.length ? Math.max(...a.map(h => h.x)) : null; }
function center() { const a = act(); return a.reduce((s, h) => s + h.x, 0) / Math.max(1, a.length); }
function until(cond, inputFn, maxSec, label) { let t = 0; while (!cond()) { I = Object.assign({ x: 0, sprint: false }, inputFn ? inputFn() : {}); tick(); t += 1 / 60; if (t > maxSec) throw new Error('timeout: ' + label + ' hosts=' + living().length + ' lead=' + lead() + ' npcs=' + G.npcs.map(n => n.type + '@' + Math.round(n.x) + ':' + n.state).join(',')); } I = { x: 0 }; }
function press(k) { I = { x: 0, [k]: true }; tick(1); I = { x: 0 }; tick(2); }
function walkTo(x, sprint = false, maxSec = 40) { until(() => { const a = act(); return a.length && Math.abs(center() - x) < 14; }, () => ({ x: sgn(x - center()), sprint }), maxSec, 'walk ' + x); tick(20); }
function walkNear(x) { const nearest = () => act().reduce((a, b) => Math.abs(b.x - x) < Math.abs(a.x - x) ? b : a); until(() => Math.abs(nearest().x - x) < 25, () => ({ x: sgn(x - nearest().x) }), 30, 'near ' + x); tick(20); }
function report(tag) { log.push(tag + ': hosts=' + living().length + ' corpses=' + G.corpses.length + ' cp=' + (G.checkpoint && G.checkpoint.tag) + ' t=' + T.toFixed(1)); console.log(log[log.length - 1]); }
function infectBefore(xLimit, xFrom = -1e9) {
  for (let guard = 0; guard < 30; guard++) {
    const targets = G.npcs.filter(n => n.alive && n.type !== 'guard' && n.x < xLimit && n.x > xFrom);
    if (!targets.length) return;
    const c = center(); targets.sort((a, b) => Math.abs(a.x - c) - Math.abs(b.x - c)); const n = targets[0];
    until(() => !n.alive || n.infected || act().some(h => Math.abs(h.x - n.x) < 50), () => ({ x: sgn(n.x - center()) }), 25, 'reach npc ' + n.type + '@' + Math.round(n.x));
    if (!n.infected) press('interact');
    until(() => act().length >= living().length - G.hosts.filter(h => h.held).length, null, 3, 'twitch');
  }
}
TUNE.touch = 1; newWorld(buildStory()); G.mode = 'play';
// 1. the opening
until(() => G.intro.t > 3.4 && G.npcs.some(n => n.state === 'inspect' && n.type === 'researcher'), null, 15, 'researcher arrives');
press('interact'); until(() => G.intro.done && act().length === 1, null, 4, 'first host'); report('contact');
// 2. lab and corridor
infectBefore(2000); report('corridor done');
// 3. grinder hall
infectBefore(2400); walkTo(LV.grinders[0].x - 70);
press('interact'); tick(240); report('after grinder');
const across = () => act().filter(h => h.x > 2450);
if (!across().length) { walkTo(LV.grinders[0].x - 70); press('interact'); tick(240); report('second sacrifice'); }
assert(across().length > 0 || G.hosts.some(h => h.x > 2450), 'spray reached the far workroom');
infectBefore(2900, 2450);
until(() => barrier('partition').open > .95, () => { const a = act().filter(h => h.x > 2450); const c = a.reduce((s, h) => s + h.x, 0) / a.length; return Math.abs(c - LV.buttons[0].x) < 30 ? { x: 0, interact: T % .5 < 1 / 60 } : { x: sgn(LV.buttons[0].x - c) }; }, 20, 'partition');
report('partition open');
// 4. switch room: leave one on the plate
walkNear(LV.plates[0].x); press('hold'); assert(G.hosts.some(h => h.held && h.task && h.task.kind === 'plate'), 'host on plate');
until(() => barrier('shutter').open > .95, null, 3, 'shutter open'); walkTo(3640); report('past shutter');
// 5. flood: leave one at the valve until drained, take it back
walkNear(LV.valves[0].x); press('hold'); assert(G.hosts.some(h => h.held && h.task && h.task.kind === 'valve'), 'host on valve');
until(() => LV.pools[0].water > LV.pools[0].depth - 20, null, 20, 'drain'); press('hold'); assert(!G.hosts.some(h => h.held && h.task && h.task.kind === 'valve'), 'valve host back');
report('drained'); walkTo(5020, false, 60); report('crossed reservoir');
// 6. furnace: wait for each vent, then run
for (const v of LV.vents) {
  walkTo(v.x - 110);
  until(() => { const p = ventPhase(v, G.time); return p > 1.08 && p < 1.3; }, null, 5, 'vent timing');
  until(() => Math.min(...act().map(h => h.x)) > v.x + 60, () => ({ x: 1, sprint: true }), 4, 'cross vent');
}
report('past furnace');
// 7. containment: alarm, elevator, guards, the heavy door
walkTo(5880); tick(60 * 4); infectBefore(6300, 5800); report('elevator workers');
until(() => !G.npcs.some(n => n.type === 'guard' && n.state === 'guard'), () => ({ x: sgn(6250 - center()) }), 15, 'guards retreat');
report('guards gone');
walkTo(barrier('heavy').x - 60); until(() => barrier('heavy').locked, () => ({ x: 0, interact: T % 1 < 1 / 60 }), 8, 'lift'); report('shutter lifted');
// 8. outside
until(() => G.ending, () => ({ x: 1 }), 30, 'reach the end'); tick(60 * 8); report('ending');
assert(G.ending && G.ending.t > 7, 'ending played');
console.log('PLAYTHROUGH PASSED');
`, sandbox, { filename: 'bot' });
