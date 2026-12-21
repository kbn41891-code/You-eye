// Builds many Outbreak facilities and grows them deep, checking every room type appears and nothing throws.
const fs = require('fs'), vm = require('vm');
const el = () => ({ style: {}, classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, dataset: {} });
const sb = { console, Math, document: { getElementById: () => null, querySelectorAll: () => [], createElement: () => el() }, window: {}, navigator: {}, addEventListener() {}, matchMedia: () => ({ matches: false }), devicePixelRatio: 1, innerWidth: 1280, innerHeight: 720,
  localStorage: { m: {}, getItem(k) { return this.m[k] ?? null; }, setItem(k, v) { this.m[k] = v; }, removeItem() {} }, performance: { now: () => 0 }, requestAnimationFrame() {} };
vm.createContext(sb);
for (const f of ['core', 'world', 'actors', 'game', 'items', 'props', 'exposure', 'creatures', 'gen', 'world2']) vm.runInContext(fs.readFileSync(`dist/js/${f}.js`, 'utf8'), sb, { filename: f + '.js' });
vm.runInContext(`
const seen = {}; let errs = 0, rooms = 0, annexes = 0, layersMax = 0, devs = {}, props = {};
for (let s = 1; s <= 60; s++) {
  try {
    const L = buildOutbreak(s); newWorld(L); G.mode = 'play'; G.intro.done = true;
    let k = 0; while (!L.finished && k++ < 200) L.grow();
    for (const r of L.rooms) seen[r.type] = (seen[r.type] || 0) + 1;
    rooms += L.rooms.length; annexes += (L.annexes || []).length; layersMax = Math.max(layersMax, L.endLayer);
    for (const d of L.devices) devs[d.type] = 1; for (const p of L.props) props[p.type] = 1;
    // a few seconds of simulation with a hive in a random room
    const r = L.rooms[Math.floor(L.rooms.length / 2)];
    G.hosts = [0, 1, 2, 3].map(i => { const h = makeHuman('worker', r.x0 + 60 + i * 30); h.infected = true; h.state = 'host'; return h; });
    G.npcs = L.npcs.filter(q => Math.abs(q.x - r.x0) < 3000).map(makeNpc);
    for (let t = 0; t < 600; t++) { G.input = { x: t % 300 < 200 ? 1 : 0, jump: t % 90 === 0, interact: t % 45 === 0, strike: t % 70 === 0, use: false, hold: false }; step(1 / 60); }
  } catch (e) { errs++; console.log('seed', s, e.stack.split('\\n').slice(0, 3).join(' | ')); }
}
console.log('rooms per facility', (rooms / 60).toFixed(1), 'annexes', (annexes / 60).toFixed(1), 'deepest end layer', layersMax);
console.log(JSON.stringify(seen));
console.log('device types', Object.keys(devs).length, 'prop types', Object.keys(props).length);
console.log('errors', errs);
`, sb);
