// an infected rat is read by a handheld scanner; the scanner holder goes to stamp on it; scanners from the first floor
const fs = require('fs'), vm = require('vm');
const el = () => ({ style: {}, classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, dataset: {} });
const sb = { console, Math, document: { getElementById: () => null, querySelectorAll: () => [], createElement: () => el() }, window: {}, navigator: {}, addEventListener() {}, matchMedia: () => ({ matches: false }), devicePixelRatio: 1, innerWidth: 1280, innerHeight: 720,
  localStorage: { m: {}, getItem(k) { return this.m[k] ?? null; }, setItem(k, v) { this.m[k] = v; }, removeItem() {} }, performance: { now: () => 0 }, requestAnimationFrame() {}, setTimeout() {} };
vm.createContext(sb);
for (const f of ['core', 'world', 'actors', 'game', 'items', 'props', 'exposure', 'creatures', 'gen', 'world2']) vm.runInContext(fs.readFileSync(`dist/js/${f}.js`, 'utf8'), sb, { filename: f + '.js' });
console.log(vm.runInContext(`(() => { const out = {}; Input.setSim(() => ({ x: 0, y: 0 }));
  const setup = (s) => { TUNE.touch = 0; newWorld(buildOutbreak(s)); G.mode = 'play'; G.intro.done = true; G.alarm = 0; G.hosts = []; G.npcs = G.npcs.filter(n => n.x > 6000); };
  // 1. a cat hunts the hive's rat (standing still); scanners ignore the rat
  let catKills = 0, scanAlarm = 0;
  for (let s = 1; s <= 5; s++) { setup(s);
    const rat = makeCritter('rat', 3000); rat.y = groundAt(3000); G.npcs.push(rat); infect(rat, null); G.leader = rat;
    const cat = makeCritter('cat', 3250); cat.y = groundAt(3250); G.npcs.push(cat);
    const t = makeNpc({ type: 'tech', x: 2700, state: 'type', face: 1 }); t.y = groundAt(2700); t.scanner = true; G.npcs.push(t);
    for (let i = 0; i < 60 * 10 && rat.alive && !rat.dying; i++) { G.input = Input.read(); step(1 / 60); }
    if (!rat.alive || rat.dying) catKills++; if (G.alarm) scanAlarm++; }
  out.catCatchesStillRat = catKills + '/5'; out.scannerAlarmsOnRat = scanAlarm + '/5';
  // 2. a running rat gets away from the cat
  let escapes = 0;
  for (let s = 1; s <= 5; s++) { setup(s);
    const rat = makeCritter('rat', 3000); rat.y = groundAt(3000); G.npcs.push(rat); infect(rat, null); G.leader = rat;
    const cat = makeCritter('cat', 3200); cat.y = groundAt(3200); G.npcs.push(cat);
    Input.setSim(() => ({ x: -1, y: 0, sprint: true }));
    for (let i = 0; i < 60 * 4 && rat.alive && !rat.dying; i++) { G.input = Input.read(); step(1 / 60); }
    Input.setSim(() => ({ x: 0, y: 0 }));
    if (rat.alive && !rat.dying) escapes++; }
  out.runningRatEscapes = escapes + '/5';
  // 3. a worker sees the rat by their feet and tries to stamp on it (no alarm)
  let stomps = 0, alarms = 0;
  for (let s = 1; s <= 5; s++) { setup(s);
    const rat = makeCritter('rat', 3000); rat.y = groundAt(3000); G.npcs.push(rat); infect(rat, null); G.leader = rat;
    const w = makeNpc({ type: 'worker', x: 3070, state: 'mop', face: -1 }); w.y = groundAt(3070); G.npcs.push(w);
    let st = false; for (let i = 0; i < 60 * 8 && rat.alive && !rat.dying; i++) { G.input = Input.read(); step(1 / 60); if (w.state === 'stomp') st = true; }
    stomps += st; alarms += !!G.alarm; }
  out.workerStomps = stomps + '/5'; out.alarms = alarms + '/5';
  // 4. a bird in someone's face gets swatted
  setup(2); const bird = makeCritter('bird', 3000); G.npcs.push(bird); infect(bird, null); G.leader = bird;
  const w2 = makeNpc({ type: 'worker', x: 3022, state: 'mop', face: -1 }); w2.y = groundAt(3022); G.npcs.push(w2);
  const J = pose(w2, G.time); bird.y = J.head[1]; bird.ground = false; bird.vy = 0;
  let sw = false; for (let i = 0; i < 60 * 2; i++) { bird.vy = 0; bird.y = pose(w2, G.time).head[1]; bird.x = 3000; G.input = Input.read(); step(1 / 60); if (w2.pestCd > 0) { sw = true; break; } }
  out.birdSwatted = sw;
  // 5. cats in the facility
  let cats = 0; for (let s = 1; s <= 20; s++) { newWorld(buildOutbreak(s)); cats += G.npcs.filter(n => n.type === 'cat').length; }
  out.catsIn20Facilities = cats;
  return JSON.stringify(out); })()`, sb));
