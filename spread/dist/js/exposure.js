'use strict';
// SPREAD: how the parasite gets in.
// A healthy, alert person who sees the hive coming cannot simply be grabbed. They have to be exposed first:
//   hurt   a cut, burn, bad fall, broken glass underfoot or a blow leaves an open wound for a while
//   out    knocked out, asleep, stunned or blinded
//   busy   absorbed in their work with their back to the hive (and not glancing round)
//   fed    they eat or drink something the parasite has been in: food on desks, the coffee pot, the water cooler
//   splash infected blood or spores in the face (sprays, darts, bursting hosts) always works
// The creator's "Infect anyone by touch" switch turns all of this off.

const WORK_STATES = ['idle', 'type', 'mop', 'clipboard', 'inspect', 'exitLift', 'snack', 'sweep'];
const WAY_TEXT = {
  touch: 'Infect', hurt: 'Infect through the wound', out: 'Infect while they are out cold', stun: 'Infect while they are dazed',
  blind: 'Infect while they cannot see', busy: 'Infect while their back is turned'
};
function wound(b, t = 9) { if (!b || b.infected || !b.alive || b.type === 'specimen') return; if (!(b.wound > G.time)) b.cuts = (b.cuts || 0) + 1; b.wound = Math.max(b.wound || 0, G.time + t); }
// why this person could be infected by this host right now (null: they are not exposed)
function exposure(n, h) {
  if (!infectable(n) || isCritter(n)) return null;
  if (TUNE.touch) return 'touch';
  if (n.wound > G.time) return 'hurt';
  if (n.state === 'out') return 'out';
  const s = n.st || {};
  if (s.stun > 0 || s.drowsy > 0 || n.stagger > .3) return 'stun';
  if (s.blind > 0) return 'blind';
  if (n.type === 'specimen') return null;
  // the one minding the dish keeps turning round to check it: never absorbed enough to miss a worm
  const busy = (WORK_STATES.includes(n.state) && !(n.state === 'inspect' && !G.intro.done)) || n.lure;
  if (busy && !n.looking && (!h || sgn(h.x - n.x) !== n.face)) return 'busy';
  return null;
}
// what it takes, said briefly, when the hive reaches for someone who is not exposed
function whyNot(n) {
  if (n.type === 'guard' && !n.suitOff || n.armor) return 'Protective suit. The hive cannot get in.';
  if (n.type === 'specimen') return 'It is too strong to take awake: stun it, burn it or knock it down first';
  return pickFrom(['They would see it coming. Wait until their back is turned.', 'Not while they are watching. Hurt them, catch them busy, or get into their food.',
    'Healthy and alert: no way in. A cut, a fall or a spiked drink would do it.']);
}
// the hive reached for someone who saw it coming
function rebuff(n, h) {
  n.face = sgn(h.x - n.x) || n.face; n.scared = Math.max(n.scared || 0, (n.scared || 0) + .55); n.looking = 0;
  h.vx = -sgn(n.x - h.x) * 90; h.stagger = Math.max(h.stagger, .25);
  hint(whyNot(n), 2.4, true); Sound.fx.shove(panOf(n.x));
}

// ---------- food and drink ----------
// [name, what the hive does to it, servings, refills]
const FOODS = {
  mug: ['Coffee mug', 'Slip into the coffee', 1], tea: ['Mug of tea', 'Drip into the tea', 1], sandwich: ['Half-eaten sandwich', 'Crawl into the sandwich', 1],
  lunchbox: ['Lunch box', 'Get into the lunch', 1], donuts: ['Box of doughnuts', 'Ooze into the jam', 3], waterbottle: ['Water bottle', 'Slip into the water bottle', 1],
  cooler: ['Water cooler', 'Seed the water cooler', 4], fruit: ['Fruit bowl', 'Burrow into an apple', 2], noodles: ['Cup noodles', 'Swim into the noodles', 1],
  yoghurt: ['Yoghurt pot', 'Settle into the yoghurt', 1], pizza: ['Pizza box', 'Hide under the cheese', 3], soda: ['Can of soda', 'Slide into the can', 1],
  coffeepot: ['Coffee pot', 'Spike the pot', 4], biscuits: ['Biscuit tin', 'Coat the biscuits', 3]
};
for (const k in FOODS) {
  const [name, label, serves] = FOODS[k];
  DEVICES[k] = { name, food: true, serves, label: d => d.eaten ? '' : d.tainted ? '' : label, use: (d, act) => taint(d, act) };
}
function taint(d, act) {
  if (d.eaten) { hint('Nothing left', 1, true); return; }
  if (d.tainted) { hint('Already in it. Now wait for someone to get hungry.', 1.6, true); return; }
  const h = act.slice().sort((a, b) => Math.abs(a.x - d.x) - Math.abs(b.x - d.x))[0];
  const watcher = G.npcs.find(n => n.alive && !n.infected && n.type !== 'specimen' && sees(n, h.x, h.y) > .35 && !(n.st && n.st.blind > 0));
  h.shoving = .3; h.face = sgn(d.x - h.x) || h.face;
  if (watcher) { watcher.scared += .7; d.eaten = true; hint('Someone saw that. They bin it.', 2, true); Sound.fx.clank(panOf(d.x)); return; }
  d.tainted = true; d.left = FOODS[d.type][2]; G.stats.tainted = (G.stats.tainted || 0) + 1;
  hint(pickFrom(['Done. Now wait for someone to get hungry.', 'In. Somebody will want that soon.', 'Patience: they always come back for it.']), 2.2, true);
  Sound.fx.splash(panOf(d.x));
  // a free hint of when: the owner is reminded
  const owner = G.npcs.filter(n => n.alive && !n.infected && WORK_STATES.includes(n.state) && Math.abs(n.x - d.x) < 600).sort((a, b) => Math.abs(a.x - d.x) - Math.abs(b.x - d.x))[0];
  if (owner) owner.hunger = Math.min(owner.hunger || 99, rand(4, 11));
}
// staff get hungry now and then and go to the nearest food; anyone who eats something the hive is in, turns
function snackStep(n, dt) {
  if (n.infected || n.type === 'guard' || n.type === 'specimen') return null;
  if (n.sickT && G.time > n.sickT) { n.sickT = 0; if (infectable(n)) { infect(n, null); n.twitch = 1.8; hint(pickFrom(['They ate it.', 'They drank it.', 'Lunch is served.']), 1.6, true); } return null; }
  const S = n.snack;
  if (!S) {
    if (!WORK_STATES.includes(n.state) || n.state === 'snack' || n.lure) return null;
    n.hunger = (n.hunger ?? rand(14, 50)) - dt;
    if (n.hunger > 0) return null;
    n.hunger = rand(25, 70);
    const d = (LV.devices || []).filter(q => DEVICES[q.type].food && !q.eaten && Math.abs(q.x - n.x) < 520 && !walled(q.x, n.x) && !annexBetween(q.x, n.x)).sort((a, b) => Math.abs(a.x - n.x) - Math.abs(b.x - n.x))[0];
    if (!d) return null;
    n.snack = { d, phase: 'walk', t: 0, was: n.state, home: n.x }; n.state = 'snack';
    return 0;
  }
  if (n.state !== 'snack') { n.snack = null; return null; }   // something more urgent came up
  S.t += dt;
  if (S.phase === 'walk') {
    const dx = S.d.x - n.x; n.face = sgn(dx) || n.face;
    if (Math.abs(dx) < 18 || S.t > 10) { S.phase = 'eat'; S.t = 0; n.sip = 2.2; }
    return Math.abs(dx) < 18 ? 0 : sgn(dx) * 70;
  }
  if (S.phase === 'eat') {
    n.face = sgn(S.d.x - n.x) || n.face;
    if (S.t > 2.2) {
      const d = S.d;
      if (d.tainted && !d.eaten) { n.sickT = G.time + rand(1.5, 3.5); d.left--; }
      else if (!d.tainted) d.left = (d.left ?? FOODS[d.type][2]) - 1;
      if ((d.left ?? 1) <= 0) d.eaten = true;
      S.phase = 'back'; S.t = 0;
    }
    return 0;
  }
  // walk back to work
  const dx = S.home - n.x;
  if (Math.abs(dx) < 6 || S.t > 10) { n.state = S.was; n.snack = null; return 0; }
  n.face = sgn(dx); return sgn(dx) * 70;
}
const annexBetween = (a, b) => !!annexOf(a) !== !!annexOf(b);

// ---------- accidents that open people up ----------
// slipping on a wet, oily, icy or slimy floor; broken glass underfoot; a hard fall
function accidentStep(n, dt) {
  if (n.infected || n.type === 'specimen' || n.state === 'out') return;
  const moving = Math.abs(n.vx) > 45 && n.ground;
  if (moving && slickAt(n.x) && Math.random() < dt * (n.state === 'flee' ? 1.6 : .7)) {
    n.stagger = 1.4; n.vy = -150; n.ground = false; n.fly = true; n.vx *= .4; wound(n, 9); n.state = 'out'; n.outT = rand(1.8, 3.2); n.scared = Math.max(0, n.scared - .4);
    Sound.fx.land(panOf(n.x), .8); Sound.fx.splash(panOf(n.x));
    if (Math.abs(n.x - G.cam.x) < 700) hint(pickFrom(['They slipped and cracked their head.', 'Down hard on the wet floor.', 'A nasty fall. Blood.']), 1.8, true);
  }
  if (moving && zoneAt(n.x, 'glass') && !(n.wound > G.time) && Math.random() < dt * 3) {
    wound(n, 10); n.stagger = .6; Sound.fx.glass(panOf(n.x), false);
    if (Math.abs(n.x - G.cam.x) < 700) hint('Broken glass. They cut themselves.', 1.6, true);
  }
}
function glassAt(x, w = 70) { zone('glass', x - w, x + w, 45); }

// ---------- patient zero: the first way in ----------
// The bench by the dish has a couple of things on it, different every run. The parasite crawls out
// only while the researcher looks away; if they see it move, they flick it back into the dish.
const INTRO_ITEMS = {
  mug: { name: 'coffee mug', label: 'Slip into the coffee', food: true },
  tea: { name: 'mug of tea', label: 'Drip into the tea', food: true },
  sandwich: { name: 'sandwich', label: 'Crawl into the sandwich', food: true },
  scalpel: { name: 'scalpel', label: 'Nudge the scalpel to the edge' },
  slide: { name: 'glass slides', label: 'Push the slides off the bench' },
  beaker: { name: 'flask of growth medium', label: 'Tip the flask over the edge' },
  fly: { name: 'fly', label: 'Cling to the fly' },
  rat: { name: 'lab rat', label: 'Squeeze through the bars into the rat' }
};
// What happens in the lab is different every run. Some of it is luck landing beside the dish; most of it is
// somewhere else in the room, and some runs nothing comes to you at all. The text only says what happened.
const introStaff = () => G.npcs.filter(n => infectable(n) && !isCritter(n) && n.type !== 'guard' && n.type !== 'specimen' && n.x < 1100 && n.state !== 'out');
const INTRO_EVENTS = {
  coffee: (I, r) => { introPut(I, pickFrom(['mug', 'mug', 'tea']), 'A mug goes down on the bench.', 26); },
  lunch: (I, r) => { introPut(I, 'sandwich', 'Someone leaves half a sandwich on the bench.', 22); },
  tools: (I, r) => { const k = pickFrom(['scalpel', 'slide', 'beaker']); introPut(I, k, k === 'scalpel' ? 'A scalpel, left on the bench.' : k === 'slide' ? 'A tray of glass slides, set down near the edge.' : 'A full flask, right at the edge.', 30); },
  fly: (I, r) => { const it = introPut(I, 'fly', 'A fly.', 13); if (it) { it.fly = true; it.x = LV.dish + (Math.random() < .5 ? -150 : 150); it.y = -120; it.tx = LV.dish + rand(-40, 40); } },
  ratcage: (I, r) => { const it = introPut(I, 'rat', 'Someone parks the rat cage by the dish.', 24, LV.dish - 56); if (it) it.cage = true; },
  // the far bench gets a drink or a snack: worth the crawl, if you can get there unseen
  farfood: (I, r) => { const x = pickFrom([640, 700, 720]); const d = { type: pickFrom(['mug', 'tea', 'noodles', 'soda', 'donuts']), x, id: 'if' + Math.round(I.t * 10), y: -60 }; (LV.devices = LV.devices || []).push(d); hint('Across the lab, someone puts down a ' + DEVICES[d.type].name.toLowerCase() + '.', 2.2, true); },
  // an experiment goes wrong: the fume hood vents, and everyone in the room is on the floor for a while
  gas: (I, r) => {
    zone('gas', 60, 1000, 18); for (const n of introStaff()) { n.state = 'out'; n.outT = rand(16, 24); n.scared = 0; }
    hint('The fume hood alarm. A green haze rolls out across the lab and they go down one by one.', 3.2, true); Sound.fx.alarmHit && Sound.fx.alarmHit(panOf(500)); I.away = 1e9;
  },
  // someone takes a jolt off an instrument
  shock: (I, r) => {
    const n = pickFrom(introStaff().filter(q => q !== r).concat(r ? [r] : [])); if (!n) return;
    n.state = 'out'; n.outT = rand(5, 8); wound(n, 24); n.stagger = 1; for (let i = 0; i < 14; i++) G.particles.push({ kind: 'spark', x: n.x + rand(-10, 10), y: n.y - 70, vx: rand(-200, 200), vy: rand(-220, 0), size: 1.5, life: .5 });
    Sound.fx.zap && Sound.fx.zap(panOf(n.x)); hint('A crack and a smell of burning. Someone is down by the instruments, twitching.', 2.8, true);
  },
  // a cut, and they are too busy with it to watch anything else
  cut: (I, r) => {
    const n = pickFrom(introStaff()); if (!n) return;
    wound(n, 30); n.stagger = .6; if (n === r) I.away = 6;
    Sound.fx.glass(panOf(n.x), false); hint('Someone swears and shakes a bleeding hand.', 2.4, true);
  },
  // something spills on the floor; somebody will walk through it
  spill: (I, r) => { const x = rand(380, 880); zone('slime', x - 50, x + 60, 50); hint('Something spills across the floor and nobody mops it.', 2.4, true); Sound.fx.splash && Sound.fx.splash(panOf(x)); },
  // the one at the dish is called away
  errand: (I, r) => {
    if (!r) return; r.sweepWas = 'inspect'; r.state = 'sweep'; r.sweepX = 960; r.sweepT = rand(10, 18); r.noLean = true; r.sweeping = false;
    hint('A phone rings by the door. They go to get it.', 2.2, true);
  },
  nothing: () => {}
};
function introPut(I, type, text, life, at) {
  const spots = [LV.dish - 52, LV.dish + 40, LV.dish - 30, LV.dish + 24];
  const x = at != null ? at : spots.find(x => !I.items.some(it => !it.gone && !it.used && Math.abs(it.x - x) < (it.cage ? 26 : 16)));
  if (x == null) return null;
  const it = { type, x, born: I.t, life: life + rand(-4, 6) }; I.items.push(it);
  hint(text, 2.2, true); return it;
}
function introSetup(I) {
  I.items = [];
  // now and then something is already there; mostly the bench is bare
  if (Math.random() < .08) I.items.push({ type: 'rat', x: LV.dish - 56, cage: true, born: 0, life: 999 });
  if (Math.random() < .25) { const k = pickFrom(['mug', 'tea', 'sandwich', 'scalpel', 'slide', 'beaker']); I.items.push({ type: k, x: I.items.length ? LV.dish + 40 : (Math.random() < .5 ? LV.dish - 52 : LV.dish + 40), born: 0, life: rand(14, 30) }); }
  // then a few things happen, in a random order at random times, sometimes long apart
  const pool = ['coffee', 'lunch', 'tools', 'fly', 'ratcage', 'farfood', 'farfood', 'gas', 'shock', 'cut', 'cut', 'spill', 'errand', 'errand', 'nothing', 'nothing'].sort(() => Math.random() - .5);
  let t = rand(5, 16); I.events = [];
  const k = 2 + Math.floor(Math.random() * 3), picked = [];
  for (const e of pool) { if (picked.length >= k) break; if (e === 'gas' && Math.random() < .5) continue; if (!picked.includes(e) || e === 'nothing') picked.push(e); }
  for (const e of picked) { I.events.push({ k: e, at: t }); t += rand(9, 26); }
  I.watchT = rand(2.5, 4); I.away = 0; I.leanT = rand(6, 12);
}
// things come and go on the bench; the fly never sits still
function introWorld(I, r, dt) {
  trapStep(I, r, dt);
  for (const e of I.events || []) if (!e.done && I.t >= e.at) { e.done = true; INTRO_EVENTS[e.k](I, r); }
  for (const it of I.items) {
    if (it.gone || it.used) continue;
    if (it.fly) {
      it.ft = (it.ft || 0) - dt;
      if (it.ft <= 0) { it.ft = rand(.6, 2.2); it.tx = Math.random() < .25 ? LV.dish + rand(-180, 180) : LV.dish + rand(-50, 46); }
      it.x = lerp(it.x, it.tx, clamp(dt * 2.5, 0, 1)); it.y = lerp(it.y || -60, Math.abs(it.x - it.tx) > 8 ? -70 - Math.sin(I.t * 7) * 6 : -53, clamp(dt * 5, 0, 1));
    }
    if (I.t - it.born > it.life && !(I.hidden === it) && !it.trap && !it.falling) {
      it.gone = true;
      hint(it.fly ? 'The fly buzzes off.' : it.cage ? 'They wheel the rat cage away.' : INTRO_ITEMS[it.type].food ? 'They take their ' + INTRO_ITEMS[it.type].name + ' away.' : 'Someone tidies the bench.', 1.6, true);
    }
  }
}
function introWatcher() { return G.npcs.find(n => n.state === 'inspect' && Math.abs(n.x - LV.dish) < 140 && !n.infected); }
// ---------- the parasite on its own ----------
// Out of a host it is a worm the length of a finger: it cannot hurt anyone. It can hide, wait, ride something,
// set a small trap or nudge things into motion, and slip inside a person only when they leave a way open:
// a cut, a mouthful of tainted food, out cold, or bent over their work with their back to it.
const BENCH_TOP = -52;
function introBenches() { return LV.decor.filter(d => d.type === 'bench' && d.x < 1100); }
// where a worm can actually climb: the bench's legs (drawn by labTable)
function benchLegs(b) { return [b.x + 7, b.w > 140 ? b.x + b.w - 78 : b.x + b.w - 7]; }
function nearestLeg(x) { const b = benchAt(x); if (!b) return null; return benchLegs(b).reduce((a, l) => Math.abs(l - x) < Math.abs(a - x) ? l : a); }
function benchAt(x) { return introBenches().find(b => x > b.x + 3 && x < b.x + b.w - 3); }
// anyone (not only the one at the dish) who would notice a worm crawling where it should not be
function introSpotter(I, moving, r) {
  if (!moving) return null;
  const onFloor = I.py > -10, inDish = !onFloor && Math.abs(I.px - LV.dish) < 15;
  if (inDish) return null;
  if (r && I.away <= 0 && !onFloor && Math.abs(r.x - I.px) < 260) return r;
  for (const n of G.npcs) {
    if ((n === r && !onFloor) || n.infected || isCritter(n) || !n.alive || n.state === 'out' || n.type === 'specimen') continue;
    const d = Math.abs(n.x - I.px);
    if (d < (onFloor ? 130 : 280) && sees(n, I.px, n.y) >= 1 && !n.sweeping && !(n.snack && n.snack.phase === 'eat')) return n;
  }
  return null;
}
const PARASITE_WAY = {
  hurt: ['Into the cut', 'Into the wound'], out: ['Into the mouth while they are out', 'In through the nose while they are out'],
  stun: ['In while they are dazed'], blind: ['In while they cannot see'],
  busy: ['Up the back of the trousers while they are bent over', 'Up a trouser leg while they work', 'Into an ear while their back is turned']
};
function introStep(dt, inp) {
  const I = G.intro; I.t += dt;
  if (I.dead) return;
  if (!I.items) { introSetup(I); I.py = BENCH_TOP; }
  // somebody got infected some other way (tainted food, a reanimated body): the hive has begun
  if (G.hosts.length) { I.done = true; I.hidden = null; save('contact'); return; }
  const r = introWatcher();
  if (I.leap) { I.leap.t += dt; if (I.leap.t > .42) { const T = I.leap.target; I.leap = null; if (T.alive && !T.infected) { I.done = true; infect(T, null); T.twitch = 1.7; extraHosts(T); save('contact'); } } return; }
  if (I.hidden) {   // inside the food or drink: wait for someone to have it
    const it = I.hidden;
    if (I.grab) { const n = I.grab.n; I.grab = null; if (n.alive && !n.infected) { n.state = 'walkback'; hint('They lost it.', 1.4, true); } }   // hidden inside: whoever was reaching for it gives up
    if (it.dev) { if (it.dev.eaten && !G.hosts.length && !G.npcs.some(n => n.sickT)) { I.hidden = null; I.py = BENCH_TOP; } return; }
    if (r) { if (!it.sip && I.t - it.at > it.wait) { it.sip = .001; r.face = sgn(it.x - r.x) || -1; r.sip = 2; I.away = 0; } }
    if (it.sip) { it.sip += dt; if (it.sip > 1.6 && r) { I.done = true; infect(r, null); r.twitch = 1.9; r.sip = 0; it.gone = true; extraHosts(r); save('contact'); hint('They never even looked.', 2, true); } }
    return;
  }
  introWorld(I, r, dt);
  if (I.fly) return introFly(I, r, dt, inp);
  if (I.toss) {   // picked up and carried back to the dish: it moves through the air, it does not jump there
    const T = I.toss; T.t += dt; const k = smooth(clamp(T.t / T.d, 0, 1));
    I.px = lerp(T.x0, T.x1, k); I.py = lerp(T.y0, T.y1, k) - Math.sin(k * Math.PI) * T.arc;
    if (T.t >= T.d) { I.toss = null; I.px = T.x1; I.py = T.y1; Sound.fx.twitch(panOf(I.px)); }
    I.act = null; return;
  }
  if (I.vy != null) {   // falling off a bench: real gravity, a small bounce, then it is on the floor
    const prevY = I.py; I.vy += 1100 * dt; I.py += I.vy * dt; I.px = clamp(I.px + (I.fvx || 0) * dt, 30, 1000);
    const land = !I.fallFront && benchAt(I.px) && prevY <= BENCH_TOP + .5 ? BENCH_TOP : 0;
    if (I.py >= land) { I.py = land; if (I.vy > 160) { I.vy = -I.vy * .18; Sound.fx.twitch(panOf(I.px)); } else { I.vy = null; I.fvx = 0; I.fallFront = false; } }
    I.act = null; return;
  }
  if (r) {
    // the researcher watches the dish, turns to the monitor, and now and then leans in for a closer look
    if (I.away > 0) { I.away -= dt; r.face = 1; r.looking = 0; if (I.away <= 0) { I.watchT = rand(2.5, 5); r.face = -1; } }
    else { I.watchT -= dt; r.face = -1; if (I.watchT <= 0 && I.t > 3) { I.away = rand(2.4, 4.6); } }
    if (!I.lean) { I.leanT -= dt; if (I.leanT <= 0 && I.away <= 0) { I.lean = 1.3; r.leanIn = true; } }
    else { I.lean -= dt; if (I.lean <= 0) { I.lean = 0; r.leanIn = false; I.leanT = rand(7, 12); } }
  } else { I.away = 1; }   // nobody at the dish: they are off somewhere
  // moving: stick / keys, or toward what the cursor picked
  let ix = inp.x || 0;
  if (!ix && I.goal != null) { const d = I.goal - I.px; ix = Math.abs(d) > 3 ? clamp(d / 12, -1, 1) : 0; if (!ix) I.goal = null; }
  const onFloor = I.py > -10;
  // climbing up a bench leg takes a while and is easy to spot
  const wantUp = onFloor && benchAt(I.px) && ((inp.y > .7 && Math.abs(inp.x || 0) < .5) || (I.goalY != null && I.goalY < -10 && (I.goal == null || Math.abs(I.goal - I.px) < 8)));
  if (I.climb != null) { I.climb += dt; ix = 0; I.py = lerp(0, BENCH_TOP, clamp(I.climb / 1.3, 0, 1)); if (I.climb >= 1.3) { I.climb = null; I.py = BENCH_TOP; I.goalY = null; } }
  else if (wantUp || I.legGo != null) {   // crawl to the nearest leg first, then up it: it never floats up through the air
    if (I.legGo == null) I.legGo = nearestLeg(I.px);
    if (I.legGo == null || !onFloor) I.legGo = null;
    else if (Math.abs(I.legGo - I.px) <= 1.5) { I.px = I.legGo; I.legGo = null; I.climb = 0; ix = 0; }
    else if (!ix || sgn(ix) === sgn(I.legGo - I.px)) ix = sgn(I.legGo - I.px);
    else I.legGo = null;   // the player turned away: forget it
  }
  if (I.climb == null) {
    if (Math.abs(ix) > .05) I.face = sgn(ix);
    I.px = clamp(I.px + ix * (onFloor ? 24 : 26) * dt, 30, 1000);   // a worm is slow: crossing a lab takes a while
    if (!onFloor && !benchAt(I.px)) { I.vy = 0; I.fvx = ix * 30; I.goalY = null; Sound.fx.twitch(panOf(I.px)); if (!I.droppedOnce) { I.droppedOnce = true; hint('Off the edge. The floor is cold.', 2, true); } }
  }
  // dropping off the front of a bench: down on the stick, or the cursor picked something on the floor
  if (I.climb == null && I.py < -10 && ((inp.y < -.7 && Math.abs(inp.x || 0) < .5) || (I.goalY != null && I.goalY > -10 && (I.goal == null || Math.abs(I.goal - I.px) < 6)))) { I.vy = -60; I.fvx = 0; I.fallFront = true; ix = ix || .1; if (I.goal == null) I.goalY = null; }
  const moving = Math.abs(ix) > .05 || I.climb != null;
  const who = introSpotter(I, moving, r);
  // seen: they come for it. A bare hand has to actually reach it, so a worm seen from across the room
  // has a few seconds to get out of sight, back into the dish, or somewhere they cannot get to.
  if (who && I.t > 2 && !I.grab && who.state !== 'grab') {
    I.grab = { n: who, t: 0, lost: 0 }; who.prevState = who.state; who.prevFace = who.face; who.home = who.x; who.state = 'grab'; who.scared = 0;
    hint(Math.abs(who.x - I.px) > 60 ? 'Seen. They are coming for it.' : 'Seen. A hand comes down.', 1.6, true);
  }
  let grabbed = null;
  if (I.grab) {
    const gb = I.grab, n = gb.n; gb.t += dt;
    const inDish = I.py < -10 && Math.abs(I.px - LV.dish) < 15;
    const seen = n.alive && !n.infected && sees(n, I.px, n.y) >= 1;
    gb.lost = seen && !inDish ? 0 : gb.lost + dt;
    if (!n.alive || n.infected || gb.lost > 1.4 || gb.t > 9) { if (n.alive && !n.infected) { n.state = 'walkback'; hint(inDish ? 'They see it back in the dish and leave it.' : 'They lost it.', 1.6, true); } I.grab = null; }
    else if (Math.abs(n.x - I.px) < 26 && (I.py > -10 || n.type !== 'critter')) { grabbed = n; I.grab = null; n.state = 'walkback'; }
  }
  if (grabbed) { const who = grabbed;
    I.goal = null; I.climb = null; I.legGo = null; I.caught = (I.caught || 0) + 1; who.scared = 0; who.face = sgn(I.px - who.x) || who.face;
    if (I.caught >= 3) { I.dead = true; who.shoving = .5; spray(I.px, I.py - 2, 20, 0, false, .4); Sound.fx.splat(panOf(I.px)); hint(I.py > -10 ? 'A boot comes down. That was the parasite.' : 'A gloved thumb comes down. That was the parasite.', 3, true); return; }
    I.vy = null; I.toss = { t: 0, d: .9 + Math.abs(I.px - LV.dish) / 900, x0: I.px, y0: I.py, x1: LV.dish, y1: BENCH_TOP, arc: 30 + Math.abs(I.px - LV.dish) * .08 }; I.away = 0; I.watchT = 3.5;
    hint(I.caught > 1 ? 'Seen again. They reach for the bleach.' : who === r ? 'Seen. Flicked back into the dish.' : 'Spotted, scooped up, dropped back in the dish.', 2.4, true);
  }
  // what A does here
  const watching = r && I.away <= 0;
  const onF = I.py > -10;
  const near = !onF ? I.items.find(it => !it.used && !it.gone && Math.abs(it.x - I.px) < 13 && (!it.fly || it.y > -60)) : null;
  let act = null;
  if (TUNE.touch && I.t > 3.2) { const t = r || G.npcs.find(n => infectable(n) && !isCritter(n)); if (t) act = ['Make contact', () => { I.leap = { t: 0, from: [I.px, I.py - 30], target: t }; }]; }
  if (!act) {   // a person who has left a way in, within a worm's reach
    for (const n of G.npcs) {
      if (!infectable(n) || isCritter(n) || n.type === 'specimen') continue;
      const e = exposure(n, { x: I.px, face: 1 }); if (!e || e === 'touch') continue;
      const reach = e === 'hurt' ? (onF ? 24 : 62) : onF ? 22 : -1;
      if (reach >= 0 && Math.abs(n.x - I.px) < reach) {
        if (n.wayE !== e) { n.wayE = e; n.wayText = pickFrom(PARASITE_WAY[e] || ['Get inside']); }
        act = [n.wayText, () => { I.leap = { t: 0, from: [I.px, I.py - 3], target: n }; }]; break;
      }
    }
  }
  if (!act && near) {
    if (near.fly || near.cage) act = [INTRO_ITEMS[near.type].label, () => useIntroItem(near, r)];   // nobody minds a fly or a rat
    else if (near.trap) act = ['Leave it set. Wait.', null];
    else if (!watching) act = [INTRO_ITEMS[near.type].label, () => useIntroItem(near, r)];
    else act = ['Wait until they look away', null];
  }
  if (!act) {   // food and drink anywhere in the lab
    const fd = (LV.devices || []).find(d => DEVICES[d.type].food && !d.eaten && !d.tainted && Math.abs(d.x - I.px) < 16);
    if (fd) {
      const seen = watching && Math.abs(fd.x - r.x) < 260;
      act = [seen ? 'Wait until they look away' : DEVICES[fd.type].label(fd), seen ? null : () => {
        fd.tainted = true; I.hidden = { dev: fd }; hint('Inside.', 1.4, true);
        const eater = G.npcs.filter(n => infectable(n) && !isCritter(n) && n.type !== 'guard').sort((p, q) => Math.abs(p.x - fd.x) - Math.abs(q.x - fd.x))[0]; if (eater) eater.hunger = rand(5, 12);
      }];
    }
  }
  if (!act && onF) { const body = G.corpses.find(c => c.h && !c.h.infected && !isCritter(c.h) && !c.raised && Math.abs(c.pts.hip.x - I.px) < 26); if (body) act = ['Into the body', () => { reanimate(body, null); }]; }
  if (!act && onF && benchAt(I.px) && I.legGo == null && I.climb == null) act = ['Climb the bench leg', () => { I.legGo = nearestLeg(I.px); }];
  I.act = act;
  if (I.goal != null && near && act && act[1] && Math.abs(I.goal - near.x) < 14) { act[1](); I.goal = null; Sound.fx.twitch(panOf(I.px)); return; }
  if (act && I.t > 2.5) hint(btnName('interact') + '  ' + act[0], .2, true);
  else if (I.t > 3 && I.t < 7) hint('The dish.', .2, true);
  if ((inp.interact || inp.jump) && act && act[1]) { act[1](); Sound.fx.twitch(panOf(I.px)); }
}
// using what turned up: never an attack, only a nudge that sets something going
function useIntroItem(it, r) {
  const T = INTRO_ITEMS[it.type]; it.used = true; const I = G.intro;
  if (it.fly) { I.fly = { x: it.x, y: (it.y || -60) - 6, t: 0, it, vx: 0, vy: -30 }; return; }
  if (it.cage) {
    const c = makeCritter('rat', LV.dish - 80); c.y = 0; G.npcs.push(c); infect(c, null); c.twitch = 1; G.leader = c;
    it.gone = true; I.done = true; extraHosts(c); save('contact');
    hint('A rat.', 1.6, true); return;
  }
  if (T.food) { I.hidden = it; it.at = I.t; it.wait = rand(1.5, 3.5); hint('Inside.', 1.4, true); return; }
  if (it.type === 'scalpel') {   // a trap: blade up by where their hand goes. They may cut themselves. They may notice.
    it.used = false; it.trap = true; it.armT = rand(3, 9); hint('Blade up.', 1.4, true); return;
  }
  // over the edge: glass or a slick puddle on the floor, and someone has to deal with it
  it.falling = .001;
  setTimeout0(() => {
    if (it.type === 'slide') { glassAt(it.x + 10, 34); Sound.fx.glass(panOf(it.x), true); }
    else { zone('slime', it.x - 50, it.x + 70, 60); }
    it.gone = true;
    const n = G.npcs.filter(q => infectable(q) && !isCritter(q) && q.type !== 'guard' && q.state !== 'out' && q.state !== 'sweep').sort((p, q) => Math.abs(p.x - it.x) - Math.abs(q.x - it.x))[0];
    if (n && it.type === 'slide') { n.sweepWas = n.state; n.state = 'sweep'; n.sweepX = it.x + (n.x > it.x ? 26 : -6); n.sweepT = rand(6, 9); n.sweepCut = Math.random() < .45; n.sweeping = false; }
    hint(it.type === 'slide' ? 'Glass across the floor.' : 'A slick across the floor.', 1.8, true);
  }, .7);
}
// a trap left on the bench goes off, or doesn't
function trapStep(I, r, dt) {
  for (const it of I.items) if (it.trap && !it.gone && r) {
    it.armT -= dt; if (it.armT > 0) continue;
    it.gone = true;
    if (Math.random() < .65) { wound(r, 30); r.stagger = .4; hint('They reach across without looking and open a finger on the blade.', 2.4, true); Sound.fx.glass(panOf(it.x), false); }
    else { hint('They spot the blade, tut, and put it away. Nothing.', 2, true); }
  }
}
// someone kneels to clear up a mess: bent over, back to the room, maybe a cut hand
function sweepStep(n, dt) {
  const d = n.sweepX - n.x;
  if (Math.abs(d) > 5 && !n.sweeping) { n.face = sgn(d); return sgn(d) * 66; }
  n.sweeping = true; n.leanIn = !n.noLean; n.face = n.sweepX + 10 > n.x ? 1 : -1; n.sweepT -= dt;
  if (n.sweepCut && n.sweepT < 3) { n.sweepCut = false; wound(n, 30); hint('They pick up a shard and it opens their palm.', 2, true); Sound.fx.glass(panOf(n.x), false); }
  if (n.sweepT <= 0) { n.sweeping = false; n.leanIn = false; n.noLean = false; if (n.sweepWas === 'inspect') { n.state = 'walkin'; n.target = LV.dish + 52; } else n.state = n.sweepWas || 'idle'; }
  return 0;
}
// riding the fly: quick and free, but it buzzes, and a face does not like a fly
function introFly(I, r, dt, inp) {
  const F = I.fly; F.t += dt;
  const A = btnName('interact');
  if (!F.told) { F.told = true; hint(Input.steerOn() ? 'Clinging to a fly. Point where it goes. ' + A + ' when it is by an ear. ' + btnName('hold') + ' lets go.' : 'Clinging to a fly. Steer it with the stick (up and down too). ' + A + ' by an ear. ' + btnName('hold') + ' lets go.', 4, true); }
  // steering: the stick moves it in two dimensions; on the cursor, it flies toward where you point
  let ax = inp.x || 0, ay = -(inp.y || 0);
  if (!ax && !ay && Input.steerOn() && G.will && Input.cursor.moved) { const dx = G.will.x - F.x, dy = G.will.y - F.y, d = Math.hypot(dx, dy); if (d > 6) { ax = dx / Math.max(d, 40); ay = dy / Math.max(d, 40); } }
  const sp = 120;
  F.vx = lerp(F.vx || 0, ax * sp, clamp(dt * 5, 0, 1)); F.vy = lerp(F.vy || 0, ay * sp, clamp(dt * 5, 0, 1));
  F.x = clamp(F.x + F.vx * dt, 40, 990); F.y = clamp(F.y + F.vy * dt, -250, -14);
  F.hy = Math.sin(F.t * 11) * 2.5;   // the buzz, drawn only
  // let go: B, or the fly tires
  if (F.t > 42 && !I.flyWarn) { I.flyWarn = true; hint('The fly is tiring of you.', 1.6, true); }
  if (inp.hold || F.t > 50) { I.fly = null; I.px = F.x; I.py = F.y; I.vy = 0; I.fvx = F.vx * .3; hint(F.t > 50 ? 'It shakes you off.' : 'You let go.', 1.6, true); return; }
  // who is close: the ear is open from behind or the side; in front of a face they see it, and swat
  let best = null, bd = 34;
  for (const n of G.npcs) {
    if (!infectable(n) || isCritter(n) || n.type === 'specimen') continue;
    const J = pose(n, G.time), hx = J.head ? J.head[0] : n.x, hy = J.head ? J.head[1] : n.y - 80 * n.H;
    const d = Math.hypot(F.x - hx, (F.y - hy) * .8);
    const front = n.state !== 'out' && sgn(F.x - n.x) === n.face && Math.abs(F.x - n.x) > 4;
    if (front && d < 70) { n.annoy = (n.annoy || 0) + dt; } else n.annoy = Math.max(0, (n.annoy || 0) - dt * .6);
    if (n.annoy > .9 && !n.swat) { n.swat = .55; hint('They see the fly. A hand comes up.', 1.2, true); }
    if (n.swat) { n.swat -= dt; if (n.swat <= 0) { n.swat = 0; n.annoy = 0;
      if (Math.hypot(F.x - hx, F.y - hy) < 46) { if (Math.random() < .5) { I.dead = true; I.fly = null; Sound.fx.splat(panOf(hx)); hint('A slap. The fly, and the parasite on it, are a smear on their palm.', 3, true); return; }
        F.vx = sgn(F.x - hx || 1) * 380; F.vy = -160; hint('Swatted away. Still holding on.', 1.6, true); } } }
    if (d < bd) { bd = d; best = { n, front, hx, hy }; }
  }
  let act = null;
  if (best && F.t > 1.2) {
    if (best.front) act = ['They would see it. Go round behind.', null];
    else act = ['Into an ear', () => { const n = best.n; I.fly = null; I.leap = { t: .3, from: [F.x, F.y], target: n }; }];
  }
  I.act = act;
  if (!F.armed) { if (!inp.interact && !inp.jump) F.armed = true; }   // the press that grabbed the fly does not also use it
  if (act && F.t > 1.2) hint((act[1] ? A + '  ' : '') + act[0], .2, true);
  if (F.armed && (inp.interact || inp.jump) && act && act[1]) act[1]();
}
// a tiny timer that runs on the game clock (no real timers: the game can pause)
function setTimeout0(f, t) { (G.later = G.later || []).push({ f, at: G.time + t }); }
function laterStep() { const L = G.later; if (!L || !L.length) return; for (let i = L.length - 1; i >= 0; i--) if (G.time >= L[i].at) { const f = L[i].f; L.splice(i, 1); f(); } }

// ---------- the dead get up ----------
// Anyone who died (an accident, a press, a fall, a guard's bullet) is a way in: a body has no defences.
function bodyNear(act, r = 60) {
  let best = null, bd = r;
  for (const c of G.corpses) { const h = c.h; if (!h || h.infected || isCritter(h) || h.shell || c.raised || (c.burnt || 0) > .8) continue; const x = c.pts.hip.x, d = Math.min(...act.map(a => Math.abs(a.x - x))); if (d < bd && c.pts.hip.y > -60) { bd = d; best = c; } }
  return best;
}
function reanimate(c, src) {
  const o = c.h, x = c.pts.hip.x;
  const n = makeHuman(o.type, x, { H: o.H, W: o.W }); n.hair = o.hair; n.glasses = o.glasses; n.access = o.access;
  n.state = 'cower'; n.y = groundAt(x); n.burnt = c.burnt || 0; n.limp = 1;
  c.raised = true; G.corpses = G.corpses.filter(q => q !== c);
  G.npcs.push(n); infect(n, src); n.twitch = 2.4; n.dead = false;
  hint(pickFrom(['It gets back up.', 'The body twitches, then stands.', 'Dead staff make obedient hosts.']), 1.8, true);
  if (G.stats) G.stats.raised = (G.stats.raised || 0) + 1;
}
// waiting pays: in the first lab, sooner or later something goes wrong by itself
function introAccident(I, r) {
  I.waitT = (I.waitT ?? rand(22, 40)) - 1 / 60;
  if (I.waitT > 0 || I.accident) return;
  I.accident = pickFrom(['cut', 'slip', 'drop']);
  if (I.accident === 'cut') { wound(r, 30); r.stagger = .5; hint('They nick a thumb on a broken slide. Blood.', 2.4, true); Sound.fx.glass(panOf(r.x), false); }
  else if (I.accident === 'slip') { wound(r, 30); r.stagger = 1.4; r.vy = -120; r.ground = false; hint('They slip on spilt media and crack an elbow on the bench.', 2.4, true); Sound.fx.land(panOf(r.x), .8); }
  else { glassAt(r.x - 30, 40); wound(r, 30); hint('A flask slips and shatters. They pick up the pieces with bare hands.', 2.4, true); Sound.fx.glass(panOf(r.x), true); }
  I.away = 3.5;
}
