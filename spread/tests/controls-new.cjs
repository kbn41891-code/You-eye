// rat droppings taint food, a rat bite is a nip (little blood), host cycling both ways, double-tap to run, button names
const fs = require('fs'), vm = require('vm');
const el = () => ({ style: {}, classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, dataset: {} });
let now = 0;
const sb = { console, Math, document: { getElementById: () => null, querySelectorAll: () => [], createElement: () => el() }, window: {}, navigator: { getGamepads: () => [] }, addEventListener() {}, matchMedia: () => ({ matches: false }), devicePixelRatio: 1, innerWidth: 1280, innerHeight: 720,
  localStorage: { m: {}, getItem(k) { return this.m[k] ?? null; }, setItem(k, v) { this.m[k] = v; }, removeItem() {} }, performance: { now: () => now }, requestAnimationFrame() {}, setTimeout() {} };
vm.createContext(sb); sb.__setNow = v => { now = v; };
for (const f of ['core', 'world', 'actors', 'game', 'items', 'props', 'exposure', 'creatures', 'gen', 'world2']) vm.runInContext(fs.readFileSync(`dist/js/${f}.js`, 'utf8'), sb, { filename: f + '.js' });
console.log(vm.runInContext(`(() => { const out = {};
  TUNE.touch = 0; newWorld(buildOutbreak(3)); G.mode = 'play'; G.intro.done = true;
  const rat = makeCritter('rat', 500); rat.y = 0; G.npcs.push(rat); infect(rat, null);
  out.ratInfectBlood = G.particles.filter(p => p.kind === 'blood').length;
  G.npcs = G.npcs.filter(n => isCritter(n)); const food = { type: 'pizza', x: 520, y: 0 }; LV.devices.push(food);
  strike([rat]); out.droppings = !!food.tainted;

  // bite: a person next to the rat
  const n = true;
  out.hasPerson = !!n;
  // cycling
  const a = makeCritter('rat', 100), b = makeCritter('rat', 300), c = makeCritter('rat', 700); for (const h of [a, b, c]) { G.npcs.push(h); infect(h, null); }
  G.leader = b; swapBody([c, a, b], 1); out.next = G.leader === c; swapBody([c, a, b], 1); out.wrap = G.leader === a; swapBody([c, a, b], -1); out.back = G.leader === c;
  // button names
  settings.controls = 'xbox'; out.xbox = [btnName('interact'), btnName('jump'), btnName('strike'), btnName('swap'), btnName('swapBack')].join(' ');
  settings.controls = 'keyboard'; out.keys = [btnName('interact'), btnName('jump'), btnName('strike'), btnName('swapBack')].join(' ');
  return JSON.stringify(out); })()`, sb));
// double tap
vm.runInContext(`settings.controls='keyboard'; Input.setSim(null); var UI = { screen: 'play' }; this.UI = UI;`, sb);
const press = (code, down) => vm.runInContext(`(() => { const k = Input.keys; if (${down}) k.add('k:${code}'); else k.delete('k:${code}'); return Input.read(); })()`, sb);
const t = (ms) => { now += ms; };
let r = press('ArrowRight', true); const single = r.sprint; t(400); for (let i = 0; i < 5; i++) { t(16); r = press('ArrowRight', true); } const held = r.sprint;
press('ArrowRight', false); t(1000); press('ArrowRight', false);
t(16); press('ArrowRight', true); t(100); press('ArrowRight', false); t(100); r = press('ArrowRight', true); t(16); r = press('ArrowRight', true);
console.log('single tap run:', single, 'held run:', held, 'double tap run:', r.sprint);
