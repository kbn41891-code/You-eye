// Builds many Outbreak facilities and drives each with random input, watching for errors.
// node tests/fuzz.cjs [runs] [seconds]
const fs = require('fs'), vm = require('vm');
const runs = +process.argv[2] || 100, secs = +process.argv[3] || 40;
let st = 99;
const M = Object.create(Math); M.random = () => { st = (st * 1664525 + 1013904223) >>> 0; return st / 4294967296; };
const el = () => ({ style: {}, classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, dataset: {} });
const sb = { console, Math: M, document: { getElementById: () => null, querySelectorAll: () => [], createElement: () => el() }, window: {}, navigator: {}, addEventListener() {}, matchMedia: () => ({ matches: false }), devicePixelRatio: 1, innerWidth: 1280, innerHeight: 720,
  localStorage: { m: {}, getItem(k) { return this.m[k] ?? null; }, setItem(k, v) { this.m[k] = v; }, removeItem(k) { delete this.m[k]; } }, performance: { now: () => 0 }, requestAnimationFrame() {}, setTimeout() {} };
vm.createContext(sb);
for (const f of ['core', 'world', 'actors', 'game', 'items', 'props', 'exposure', 'creatures', 'gen', 'world2']) vm.runInContext(fs.readFileSync(`dist/js/${f}.js`, 'utf8'), sb, { filename: f + '.js' });
sb.RUNS = runs; sb.SECS = secs;
vm.runInContext(`
const counts = {}, exps = {}; let errors = 0, widths = [];
for (let s = 1; s <= RUNS; s++) {
  try {
    const L = buildOutbreak(s); widths.push(L.right);
    for (const r of L.rooms) counts[r.type] = (counts[r.type] || 0) + 1; for (const e of L.expList) exps[e.id] = (exps[e.id] || 0) + 1;
    const L2 = buildOutbreak(s); if (JSON.stringify(L2.rooms) !== JSON.stringify(L.rooms) || JSON.stringify(L2.expList) !== JSON.stringify(L.expList)) throw new Error('seed not deterministic');
    newWorld(L); G.mode = 'play';
    let I = {}; Input.setSim(() => I);
    for (let t = 0; t < SECS * 60; t++) {
      const r = Math.random();
      I = { x: t % 400 < 330 ? 1 : -1, sprint: r < .3, jump: r < .02, interact: r > .9, hold: r > .985, use: r > .975 && r < .985 };
      if (!G.intro.done) I.interact = G.intro.t > 3.5;
      G.input = Input.read(); step(1 / 60);
      for (const h of [...G.hosts, ...G.npcs]) if (!isFinite(h.x) || !isFinite(h.y)) throw new Error('NaN body ' + h.type);
    }
    if (G.checkpoint) { restore(); for (let t = 0; t < 120; t++) { G.input = {}; step(1 / 60); } }
  } catch (e) { errors++; console.log('seed', s, 'ERROR', e.stack.split('\\n').slice(0, 4).join(' | ')); if (errors > 5) break; }
}
console.log('rooms', JSON.stringify(counts)); console.log('experiments', JSON.stringify(exps));
console.log('length', Math.min(...widths), '-', Math.max(...widths), ' errors', errors);
`, sb);
