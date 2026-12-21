// The opening plays differently each run. A simple player: watches, takes chances that come to the dish,
// crawls out to food or to anyone who leaves a way in, and only moves while nobody is looking.
const fs = require('fs'), vm = require('vm');
const el = () => ({ style: {}, classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, dataset: {} });
const sb = { console, Math, document: { getElementById: () => null, querySelectorAll: () => [], createElement: () => el() }, window: {}, navigator: {}, addEventListener() {}, matchMedia: () => ({ matches: false }), devicePixelRatio: 1, innerWidth: 1280, innerHeight: 720,
  localStorage: { m: {}, getItem(k) { return this.m[k] ?? null; }, setItem(k, v) { this.m[k] = v; }, removeItem() {} }, performance: { now: () => 0 }, requestAnimationFrame() {}, setTimeout() {} };
vm.createContext(sb);
for (const f of ['core', 'world', 'actors', 'game', 'items', 'props', 'exposure', 'creatures', 'gen', 'world2']) vm.runInContext(fs.readFileSync(`dist/js/${f}.js`, 'utf8'), sb, { filename: f + '.js' });
const N = +process.argv[2] || 60;
const out = vm.runInContext(`(() => {
  const ways = {}, events = {}, errs = []; let done = 0, dead = 0, tsum = 0, INP = {}; Input.setSim(() => { const r = INP; INP = {}; return Object.assign({ x: 0, y: 0 }, r); });
  const safe = (x) => { const I = G.intro, r = introWatcher(); if (r && I.away <= .8 && Math.abs(r.x - x) < 300) return false; const fl = I.py > -10; return !G.npcs.some(n => n !== r && !n.infected && n.alive && n.state !== 'out' && !isCritter(n) && Math.abs(n.x - x) < (fl ? 150 : 300) && sees(n, x, n.y) >= .9); };
  for (let s = 1; s <= ${N}; s++) {
    try {
      TUNE.touch = 0; newWorld(buildOutbreak(s)); G.mode = 'play';
      for (let t = 0; t < 150 * 60 && !G.intro.done && !G.intro.dead; t++) {
        const I = G.intro; let inp = { x: 0 }; I.goal = null;
        if (I.act && I.act[1] && !/Climb/.test(I.act[0])) inp.interact = G.time % .3 < 1 / 60;
        else if (I.fly) { const r = introWatcher(); if (r) { const J = pose(r, G.time), tx = r.x - r.face * 14, ty = J.head[1]; const far = Math.abs(tx - I.fly.x) > 6; inp.x = far ? Math.sign(tx - I.fly.x) : 0; inp.y = sgn(I.fly.y - (far && Math.abs(r.x - I.fly.x) < 50 ? ty - 60 : ty)) * (Math.abs(I.fly.y - ty) > 6 || far ? 1 : 0); } }
        else if (I.items && !I.hidden && !I.leap) {
          // a target: something on the dish bench, an exposed person, then food anywhere
          let tx = null, floor = false;
          const it = I.items.find(q => !q.used && !q.gone && !q.trap && (!q.fly || q.y > -60) && (q.fly || q.cage || Math.abs(q.x - LV.dish) < 70));
          if (it) tx = it.x;
          const ex = G.npcs.find(n => infectable(n) && !isCritter(n) && exposure(n, { x: I.px, face: 1 }));
          if (tx == null && ex) { tx = ex.x - ex.face * 14; floor = true; }
          const fd = (LV.devices || []).find(d => DEVICES[d.type].food && !d.eaten && !d.tainted && d.x < 1000);
          if (tx == null && fd && I.t > 25) tx = fd.x;
          if (tx != null && safe(I.px + Math.sign(tx - I.px) * 10)) {
            if (floor && I.py < -10 && !benchAt(I.px)) inp.x = Math.sign(tx - I.px);
            else if (floor && I.py < -10) inp.y = -1;
            else if (!floor && tx != null && I.py > -10 && benchAt(tx) && benchAt(I.px) && Math.abs(tx - I.px) < 60) inp.y = 1;
            else inp.x = Math.abs(tx - I.px) > 4 ? Math.sign(tx - I.px) : 0;
          }
        }
        INP = inp; G.input = Input.read(); step(1 / 60);
      }
      if (!G.intro.done && !G.intro.dead) errs.push('NONE ' + s + ' px=' + Math.round(G.intro.px) + ' py=' + Math.round(G.intro.py) + ' caught=' + (G.intro.caught||0) + ' hidden=' + !!G.intro.hidden + ' ev=' + (G.intro.events||[]).map(e=>e.k).join(',') + ' npcs=' + G.npcs.filter(n=>n.x<1100).map(n=>n.type+'@'+Math.round(n.x)+':'+n.state+'/f'+n.face+'/'+(exposure(n,{x:G.intro.px,face:1})||'-')).join(' '));
      const I = G.intro; for (const e of I.events || []) if (e.done) events[e.k] = (events[e.k] || 0) + 1;
      const used = (I.items || []).find(i => i.used || i.trap);
      const way = I.dead ? 'dead' : !I.done ? 'none' : G.hosts.some(h => h.type === 'rat') ? 'rat' : used ? used.type : (G.hosts[0] && G.hosts[0].wayE) || 'other';
      ways[way] = (ways[way] || 0) + 1; if (I.done) { done++; tsum += I.t; } if (I.dead) dead++;
    } catch (e) { errs.push(s + ': ' + e.stack.split('\\n').slice(0, 3).join(' ')); }
  }
  return JSON.stringify({ done, dead, avgT: Math.round(tsum / Math.max(1, done)), ways, events, errs: errs.slice(0, 12) });
})()`, sb);
console.log(out);
