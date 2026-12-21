// Checks the moveset and difficulty settings in the simulation: heights, dash distance, slam effects, glide, short hop.
const fs = require('fs'), vm = require('vm');
let st = 5; const M = Object.create(Math); M.random = () => { st = (st * 1664525 + 1013904223) >>> 0; return st / 4294967296; };
const el = () => ({ style: {}, classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, dataset: {} });
const sb = { console, process, Math: M, document: { getElementById: () => null, querySelectorAll: () => [], createElement: () => el() }, window: {}, navigator: {}, addEventListener() {}, matchMedia: () => ({ matches: false }), devicePixelRatio: 1, innerWidth: 1280, innerHeight: 720,
  localStorage: { m: {}, getItem(k) { return this.m[k] ?? null; }, setItem(k, v) { this.m[k] = v; }, removeItem(k) { delete this.m[k]; } }, performance: { now: () => 0 }, requestAnimationFrame() {}, setTimeout() {} };
vm.createContext(sb);
for (const f of ['core', 'world', 'actors', 'game', 'items', 'props', 'exposure', 'creatures', 'gen', 'world2']) vm.runInContext(fs.readFileSync(`dist/js/${f}.js`, 'utf8'), sb, { filename: f + '.js' });
vm.runInContext(`
let I = {}; Input.setSim(() => { const r = I; I = Object.assign({}, I, { jump: false, dash: false }); return r; });
const T = (n) => { for (let i = 0; i < n; i++) { G.input = Input.read(); step(1 / 60); } };
function setup(cfg, n = 1) {
  applyTune(Object.assign({}, cfg, { exps: ['gills'] , seq: ['staff'] })); newWorld(buildOutbreak(7)); G.mode = 'play'; G.intro.done = true;
  G.npcs = G.npcs.filter(q => q.x > 2000);
  G.hosts = []; for (let i = 0; i < n; i++) { const h = makeHuman('worker', 700 + i * 30); G.npcs.push(h); infect(h); }
  I = { x: 0, jumpHeld: true }; T(100);
}
const peak = (inp, frames = 80) => { const h = G.hosts[0], y0 = h.y; let top = 0; I = Object.assign({ x: 0, jumpHeld: true }, inp); for (let i = 0; i < frames; i++) { T(1); I.jump = false; top = Math.max(top, y0 - h.y); } return Math.round(top); };
const out = {};
setup({}); out.jump = peak({ jump: true });
setup({}); I = { x: 0, jumpHeld: false, jump: true }; T(1); I = { x: 0, jumpHeld: false }; let top = 0; const y0 = G.hosts[0].y; for (let i = 0; i < 80; i++) { T(1); top = Math.max(top, y0 - G.hosts[0].y); } out.shortHop = Math.round(top);
setup({ airJumps: 1 }); I = { x: 0, jumpHeld: true, jump: true }; T(20); I = { x: 0, jumpHeld: true, jump: true }; { let t = 0; const y = 0; for (let i = 0; i < 90; i++) { T(1); I.jump = false; t = Math.max(t, -G.hosts[0].y); } out.doubleJump = Math.round(t); }
setup({ dash: 500 }); { const x0 = G.hosts[0].x; I = { x: 1, dash: true, jumpHeld: true }; T(20); out.dashDist = Math.round(G.hosts[0].x - x0); }
setup({}); { const x0 = G.hosts[0].x; I = { x: 1, jumpHeld: true }; T(20); out.walkDist = Math.round(G.hosts[0].x - x0); }
setup({}); { const h = G.hosts[0]; I = { x: 1, jumpHeld: true }; out.v0 = h.vx; let t = 0; while (!(h.vx >= 100) && t < 60) { T(1); t++; } out.framesTo100 = t; }
setup({ slam: 1 }); { const n = makeHuman('researcher', 760); n.state = 'type'; G.npcs.push(n); LV.tanks.push({ x: 720, hp: 3, fx: 'slime', label: 'X' }); I = { x: 0, jumpHeld: true, jump: true }; T(18); I = { x: 0, y: -1, jumpHeld: true, jump: true }; T(40); out.slam = { npc: n.state + '/' + n.stagger.toFixed(1), tankHp: LV.tanks[LV.tanks.length - 1].hp, hostAlive: G.hosts[0].alive }; }
setup({ glide: 80 }); { const h = G.hosts[0]; I = { x: 0, jumpHeld: true, jump: true }; let maxV = 0; for (let i = 0; i < 70; i++) { T(1); I.jump = false; if (!h.ground) maxV = Math.max(maxV, h.vy); } out.glideMaxFall = Math.round(maxV); }
setup({ startHosts: 4 }); { newWorld(buildOutbreak(7)); G.mode = 'play'; const r = G.npcs.find(n => n.state === 'walkin'); extraHosts(r); out.startHosts = G.hosts.length; }
setup({ hostSize: 1.3 }); out.hostH = G.hosts[0].H.toFixed(2);
setup({ ironman: 1 }); { for (const h of G.hosts) kill(h, 'crit'); T(200); out.ironman = { restarts: G.stats.restarts, introRestarted: !G.intro.done }; }
setup({ mutation: 'lash', zero: 'tech' }); out.mut = LV.ability + '/' + LV.npcs.find(n => n.state === 'walkin').type;
console.log(JSON.stringify(out, null, 1));
`, sb);
