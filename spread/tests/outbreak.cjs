// Bot that plays generated Outbreak facilities with a strategy per room type.
// node tests/outbreak.cjs [firstSeed] [count]      prints one line per seed and a summary
const fs = require('fs'), vm = require('vm');
const first = +process.argv[2] || 1, count = +process.argv[3] || 30;
let st = 5;
const M = Object.create(Math); M.random = () => { st = (st * 1664525 + 1013904223) >>> 0; return st / 4294967296; };
const el = () => ({ style: {}, classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, dataset: {} });
const sb = { console, process, Math: M, document: { getElementById: () => null, querySelectorAll: () => [], createElement: () => el() }, window: {}, navigator: {}, addEventListener() {}, matchMedia: () => ({ matches: false }), devicePixelRatio: 1, innerWidth: 1280, innerHeight: 720,
  localStorage: { m: {}, getItem(k) { return this.m[k] ?? null; }, setItem(k, v) { this.m[k] = v; }, removeItem(k) { delete this.m[k]; } }, performance: { now: () => 0 }, requestAnimationFrame() {}, setTimeout() {} };
vm.createContext(sb);
for (const f of ['core', 'world', 'actors', 'game', 'items', 'props', 'exposure', 'creatures', 'gen', 'world2']) vm.runInContext(fs.readFileSync(`dist/js/${f}.js`, 'utf8'), sb, { filename: f + '.js' });
sb.FIRST = first; sb.COUNT = count; sb.GOAL = +process.env.GOAL || 2;
vm.runInContext(fs.readFileSync(__dirname + '/outbreak-bot.js', 'utf8'), sb, { filename: 'outbreak-bot.js' });
