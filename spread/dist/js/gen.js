'use strict';
// SPREAD rebuild: Outbreak mode. A new facility every run, built from a seed: rooms, machines, staff,
// gear, a mutation and a few "experiments" that bend the rules. Same seed, same facility.

const EXPERIMENTS = [
  { id: 'lowgrav', group: 'g', name: 'Low gravity', text: 'Someone turned gravity down to 45%.', apply: e => { e.gravity = .45; e.jump = .8; } },
  { id: 'heavy', group: 'g', name: 'Heavy gravity', text: 'Everything weighs half as much again.', apply: e => { e.gravity = 1.5; e.jump = 1.12; } },
  { id: 'volatile', name: 'Volatile strain', text: 'Hosts explode when they die. So do their neighbours, nearly.', apply: e => { e.explode = true; } },
  { id: 'conga', name: 'Conga line', text: 'Each host copies the one before it, a beat late.', apply: e => { e.conga = .11; } },
  { id: 'rebel', name: 'Contrarian', text: 'Your third host insists on walking the other way.', apply: e => { e.rebel = true; } },
  { id: 'hiccups', name: 'Hiccups', text: 'The hive has hiccups. Hosts hop at random.', apply: e => { e.hiccups = true; } },
  { id: 'mopped', group: 'floor', name: 'Freshly mopped', text: 'Every floor is wet. Nobody can stop.', apply: e => { e.slippery = true; } },
  { id: 'glue', group: 'floor', name: 'Glue spill', text: 'The floors are tacky. Nobody slips, nobody runs, and nobody jumps far.', apply: e => { e.sticky = true; e.jump = .82; } },
  { id: 'bouncy', group: 'floor', name: 'Rubber floors', text: 'The floors were replaced with something bouncy.', apply: e => { e.bounce = .6; } },
  { id: 'paranoid', group: 'fear', name: 'Paranoid staff', text: 'Staff panic at the slightest thing.', apply: e => { e.npcFear = 1.7; } },
  { id: 'oblivious', group: 'fear', name: 'Oblivious staff', text: 'Staff barely notice the hive. Headphones, mostly.', apply: e => { e.npcFear = .3; } },
  { id: 'hazmat', name: 'Hazmat drill', text: 'A third of the staff are in sealed suits today.', apply: e => { e.armor = .34; } },
  { id: 'fragile', name: 'Brittle bones', text: 'Hosts break on short falls and single shoves.', apply: e => { e.fragile = true; } },
  { id: 'spores', name: 'Spore bloom', text: 'Dead hosts keep sneezing infection.', apply: e => { e.spores = true; } },
  { id: 'giants', group: 'size', name: 'Growth hormone', text: 'Everyone is a quarter bigger.', apply: e => { e.size = 1.22; } },
  { id: 'tiny', group: 'size', name: 'Shrink ray', text: 'Everyone is a fifth smaller.', apply: e => { e.size = .8; } },
  { id: 'drunk', name: 'Spiked coffee', text: 'The hive cannot walk in a straight line.', apply: e => { e.drunk = true; } },
  { id: 'magnets', name: 'Metal plates', text: 'Everyone had a metal plate fitted. Magnets take them all.', apply: e => { e.magnetAll = true; } },
  { id: 'sprinters', name: 'Fitness week', text: 'Staff run half as fast again.', apply: e => { e.npcSpeed = 1.5; } },
  { id: 'turbo', name: 'Adrenal strain', text: 'Hosts move a third faster.', apply: e => { e.speed = 1.3; } },
  { id: 'gills', group: 'w', name: 'Gills', text: 'Hosts can stay under twice as long.', apply: e => { e.water = 2; } },
  { id: 'aqua', group: 'w', name: 'Hydrophobic', text: 'Hosts drown in half the time.', apply: e => { e.water = .5; } },
  { id: 'leaky', name: 'Leaky strain', text: 'Every wound sprays twice as much infection.', apply: e => { e.spray = 2; } }
];

function buildOutbreak(seed) {
  seed = seed >>> 0;
  const rnd = mulberry(seed * 2654435761 + 17), L = emptyLevel('outbreak', seed);
  const pick = a => a[Math.floor(rnd() * a.length)], rr = (a, b) => a + rnd() * (b - a), ri = (a, b) => Math.floor(rr(a, b + 1));
  const chance = p => rnd() < p;
  // experiments first: some rooms read them
  const lohi = (a, b) => ri(Math.min(a, b), Math.max(a, b));
  const forced = TUNE.exps.length > 0;
  const pool = EXPERIMENTS.filter(e => forced ? TUNE.exps.includes(e.id) : tuneOn('exp:' + e.id)), groups = new Set(), n = forced ? pool.length : lohi(TUNE.expMin, TUNE.expMax);
  while (L.expList.length < n && pool.length) {
    const e = pool.splice(Math.floor(rnd() * pool.length), 1)[0];
    if (e.group && groups.has(e.group)) continue; if (e.group) groups.add(e.group);
    e.apply(L.exp); L.expList.push({ id: e.id, name: e.name, text: e.text });
  }
  const abilities = Object.keys(ABILITIES).filter(a => tuneOn('ability:' + a));
  L.ability = abilities.length ? pick(abilities) : null;
  if (TUNE.mutation === 'none') L.ability = null; else if (ABILITIES[TUNE.mutation]) L.ability = TUNE.mutation;
  let x = 0, hive = 1, ids = 0, gearLeft = lohi(TUNE.gearMin, TUNE.gearMax);
  const gearTypes = Object.keys(GEAR).filter(k => tuneOn('gear:' + k)); if (!gearTypes.length) gearLeft = 0;
  const id = k => k + (++ids);
  const metal = () => L.exp.magnetAll;
  const staff = (x0, x1, count, types = ['researcher', 'worker', 'tech'], opts = {}) => {
    for (let i = 0; i < count; i++) {
      let px = rr(x0, x1); for (let k = 0; k < 6 && (L.pools.some(p => px > p.x0 - 20 && px < p.x1 + 20) || L.vents.some(v => Math.abs(v.x - px) < 70) || L.presses.some(p => Math.abs(p.x - px) < 60)); k++) px = rr(x0, x1);
      const type = pick(types);
      B.npc(L, type, Math.round(px), opts.state || pick(['type', 'mop', 'clipboard', 'idle', 'inspect', 'type']), chance(.5) ? 1 : -1, opts.extra);
      if (!(L.exp.armor && (type === 'worker' || type === 'tech') && hash(Math.round(px) * .37 + seed) < L.exp.armor)) hive += .75;
    }
  };
  const lights = (x0, x1, c, k = 2) => { for (let i = 0; i < k; i++) B.light(L, Math.round(lerp(x0, x1, (i + .5) / k) + rr(-40, 40)), c, rr(360, 470), chance(.18) ? rr(.3, .9) : 0, -360 - ri(0, 25)); };
  const door = (x0, h) => B.decor(L, 'door', x0 - 10, { h });
  let cont = false;   // true while a room carries on into its next puzzle: same theme, a doorway instead of a new section
  const room = (type, w, theme) => { const x0 = x; L.rooms.push(cont ? { x0, type, part: true } : { x0, type }); if (cont) B.decor(L, 'door', x0 - 10, { h: 210 }); else B.theme(L, x0, theme); x += w; return x0; };
  const sign = (x0, text, c) => B.decor(L, 'sign', x0, { text, c });
  const gear = (x0) => { if (gearLeft > 0 && !L.pools.some(p => x0 > p.x0 && x0 < p.x1)) { gearLeft--; L.pickups.push({ x: Math.round(x0), gear: pick(gearTypes) }); } };
  const LABEL = ['SAMPLE', 'DO NOT OPEN', 'SUBJECT', 'BATCH 7', 'HANDLE GENTLY', 'LIVE', '???'];

  const ROOMS = {
    staff() {
      const theme = pick(['office', 'bio', 'cold', 'lab']), w = ri(820, 1000), x0 = room('staff', w, theme);
      const deco = { office: () => { B.decor(L, 'obsWindows', x0 + 100, { w: w - 200 }); B.decor(L, 'lockers', x0 + 160, { n: ri(3, 5) }); B.decor(L, 'notice', x0 + w - 300); },
        bio: () => B.decor(L, 'pods', x0 + 120, { w: w - 240 }), cold: () => B.decor(L, 'freezer', x0 + 120, { w: w - 260 }), lab: () => { B.decor(L, 'labWindows', x0 + 60, { w: w - 120 }); B.decor(L, 'hood', x0 + w - 280); } };
      deco[theme](); B.decor(L, 'bench', x0 + 340, { w: 160, monitor: x0 + 380 }); if (chance(.5)) B.decor(L, 'servers', x0 + 560, { w: 140 });
      sign(x0 + 40, pick(['STAFF ROOM', 'BREAK ROOM', 'ANALYSIS', 'COLD STORE', 'GROWTH']));
      lights(x0, x0 + w, theme === 'cold' ? LIGHT.blue : theme === 'bio' ? LIGHT.bio : LIGHT.office, 3);
      staff(x0 + 250, x0 + w - 120, ri(2, 4));
      if (chance(.7)) gear(x0 + rr(200, w - 200));
    },
    grinder() {
      const w = 1000, x0 = room('grinder', w, 'industrial');
      if (hive < 2) { staff(x0 + 120, x0 + 200, 1); }
      const gx = x0 + 300; L.grinders.push({ x: gx, busy: 0, run: 0, dir: 1 }); B.decor(L, 'stairs', gx - 120);
      const bid = id('glass'); B.barrier(L, bid, gx + 140, 'glass', 150); L.buttons.push({ x: gx + 510, barrier: bid });
      B.decor(L, 'belt', gx + 330, { w: 220 }); B.decor(L, 'bench', gx + 220, { w: 110, monitor: gx + 245 });
      staff(gx + 180, gx + 380, ri(2, 4)); hive--; sign(x0 + 80, 'RECLAMATION');
      lights(x0, x0 + w, LIGHT.sodium, 2);
    },
    plate() {
      const w = ri(700, 820), x0 = room('plate', w, 'lock'), sid = id('shutter');
      L.plates.push({ x: x0 + 220, target: sid }); B.barrier(L, sid, x0 + 660, 'shutter', 270); hive--;
      B.decor(L, 'racks', x0 + 60, { w: w - 120 }); sign(x0 + 360, 'LOCK ' + 'ABCDEFG'[ri(0, 6)]);
      lights(x0, x0 + w, LIGHT.office, 2);
    },
    reservoir() {
      const w = ri(1250, 1500), x0 = room('reservoir', w, 'flood'), p0 = x0 + 200, p1 = x0 + w - 60;
      L.valves.push({ x: x0 + 90, pool: L.pools.length }); L.pools.push({ x0: p0, x1: p1, slope: 120, depth: 158, water: 0 }); hive--;
      sign(x0 + 240, 'RESERVOIR ' + ri(1, 9)); lights(x0, x0 + w, LIGHT.green, 3);
    },
    vents() {
      const k = ri(2, 3), w = 300 + k * 270, x0 = room('vents', w, 'furnace'), period = rr(2.4, 3.1);
      B.decor(L, 'furnaces', x0 + 60, { w: w - 120 });
      for (let i = 0; i < k; i++) L.vents.push({ x: Math.round(x0 + 250 + i * (w - 400) / Math.max(1, k - 1)), period: period * rr(.85, 1.15), offset: rr(0, 3), on: rr(.8, 1.0) });
      sign(x0 + 120, 'INCINERATION', '#e0b090'); lights(x0, x0 + w, LIGHT.fire, 2);
    },
    fans() {
      const w = ri(900, 1100), x0 = room('fans', w, 'industrial'), fid = id('fan'), cyc = chance(.5);
      const f = { id: fid, x0: x0 + 260, x1: x0 + w - 60, dir: -1, strength: cyc ? rr(140, 190) : rr(170, 240), x: x0 + w - 60 };
      if (cyc) Object.assign(f, { period: rr(5, 7), on: rr(1.6, 2.4), offset: rr(0, 4) }); else L.plates.push({ x: x0 + 110, target: fid }), hive--;
      L.fans.push(f); B.decor(L, 'pipes', x0 + 60, { w: w - 120 }); B.decor(L, 'hazard', f.x0, { w: f.x1 - f.x0 });
      sign(x0 + 40, 'AIR HANDLING'); lights(x0, x0 + w, LIGHT.white, 2);
    },
    magnet() {
      const w = ri(850, 1000), x0 = room('magnet', w, 'lock'), mid = id('mag');
      const m = { id: mid, x: x0 + 360, y: -330, range: 150, period: rr(5, 7), on: rr(2.4, 3.2), offset: rr(0, 4) };
      L.magnets.push(m); B.barrier(L, id('magdoor'), x0 + 620, 'magdoor', 260, { magnet: mid });
      B.decor(L, 'cages', x0 + 80, { w: 180 }); B.decor(L, 'crates', x0 + w - 220, { n: 3 });
      sign(x0 + 160, 'FIELD LAB', '#a8c0ff'); lights(x0, x0 + w, LIGHT.blue, 2);
      if (chance(.5)) staff(x0 + 700, x0 + w - 60, 1, ['worker']);
    },
    tanks() {
      const w = ri(950, 1150), x0 = room('tanks', w, pick(['containment', 'bio', 'lab'])), k = ri(2, 3);
      const fx = ['gas', 'slime', 'acid', 'jelly', 'specimen', 'lowg'];
      for (let i = 0; i < k; i++) { const tx = x0 + 200 + i * (w - 380) / Math.max(1, k - 1); L.tanks.push({ x: Math.round(tx), hp: 3, fx: pick(fx), label: pick(LABEL) }); }
      staff(x0 + 150, x0 + w - 100, ri(2, 3), ['researcher', 'tech', 'researcher']);
      sign(x0 + 60, pick(['SPECIMENS', 'CONTAINMENT C', 'STABILITY TRIALS']), '#e8c8c0'); lights(x0, x0 + w, LIGHT.white, 3);
      if (chance(.5)) gear(x0 + w - 150);
    },
    press() {
      const w = ri(950, 1100), x0 = room('press', w, 'industrial'), sp = chance(.5) ? -50 : 45;
      L.conveyors.push({ x0: x0 + 180, x1: x0 + w - 120, speed: sp });
      const k = ri(2, 3); for (let i = 0; i < k; i++) L.presses.push({ x: Math.round(x0 + 330 + i * (w - 560) / Math.max(1, k - 1)), period: rr(3.2, 4.2), offset: rr(0, 3) });
      B.decor(L, 'hazard', x0 + 180, { w: w - 300 }); sign(x0 + 60, 'COMPACTION'); lights(x0, x0 + w, LIGHT.sodium, 2);
    },
    platforms() {
      const w = ri(900, 1100), x0 = room('platforms', w, pick(['industrial', 'cold', 'office']));
      let px = x0 + 200; const hgt = Math.round(L.exp.gravity > 1 ? rr(32, 38) : rr(36, 44));
      L.steps.push({ x0: px, x1: px + 220, y: -hgt }); px += 220;
      L.steps.push({ x0: px, x1: px + 200, y: -hgt - ri(6, 12) }); px += 200 + ri(0, 1) * 60;
      L.pads.push({ x: px + 40, vx: 260, vy: -560 });
      L.steps.push({ x0: px + 200, x1: px + 380, y: -hgt });
      staff(x0 + 210, x0 + 400, 1); B.decor(L, 'crates', x0 + 60, { n: 2 });
      sign(x0 + 440, 'MIND THE STEP'); lights(x0, x0 + w, LIGHT.white, 2);
    },
    scale() {
      const w = ri(800, 950), x0 = room('scale', w, 'lock'), sid = id('shutter'), need = hive >= 9 ? 3 : 2;
      L.scales.push({ x: x0 + 260, target: sid, need }); B.barrier(L, sid, x0 + 640, 'shutter', 270);
      if (chance(.6)) { L.grinders.push({ x: x0 + 470, busy: 0, run: 0, dir: -1 }); }
      hive -= need; B.decor(L, 'mural', x0 + 60, { w: 260, text: 'WEIGH IN' }); lights(x0, x0 + w, LIGHT.office, 2);
    },
    decon() {
      const w = ri(850, 1000), x0 = room('decon', w, 'bio'), did = id('decon');
      L.sprayers.push({ id: did, x: x0 + 300, dir: 1, range: 280, period: rr(4, 5), on: rr(1.2, 1.7), offset: rr(0, 3) });
      if (chance(.5)) { L.plates.push({ x: x0 + 170, target: did }); hive--; }
      B.decor(L, 'pods', x0 + 660, { w: 240 }); lights(x0, x0 + w, LIGHT.bio, 2);
      if (chance(.4)) L.tanks.push({ x: x0 + w - 120, hp: 3, fx: 'specimen', label: 'LIVE' });
    },
    drone() {
      const w = ri(1000, 1150), x0 = room('drone', w, pick(['office', 'cold'])), gid = id('gate');
      L.drones.push({ x0: x0 + 200, x1: x0 + w - 300, x: x0 + 200, speed: rr(.5, .8), offset: rr(0, 6), gate: gid, door: x0 + w + 300 });
      B.barrier(L, gid, x0 + w - 110, 'shutter', 270, { locked: true, open: 1 });
      dev('fusebox', x0 + 120); if (chance(.6)) item(x0 + rr(60, 180), ['smoke', 'flashbang', 'emp']);
      B.decor(L, 'servers', x0 + 120, { w: 280 }); staff(x0 + 300, x0 + w - 300, ri(1, 2));
      sign(x0 + 40, 'SECURITY GRID', '#ffb0a0'); lights(x0, x0 + w, LIGHT.cold, 2);
    },
    // a switch on a high ledge: launch up to it, leave a host there, everyone else drops down past the shutter
    highSwitch() {
      const w = ri(1000, 1150), x0 = room('highSwitch', w, pick(['industrial', 'lock'])), sid = id('shutter');
      const px = x0 + 220, top = -ri(100, 115);
      L.pads.push({ x: px, vx: 250, vy: -660, high: true });
      L.steps.push({ x0: px + 60, x1: px + 440, y: top, high: true });
      L.plates.push({ x: px + 300, target: sid, y: top }); B.barrier(L, sid, px + 600, 'shutter', 270); hive--;
      staff(px + 680, x0 + w - 60, 1, ['worker', 'tech']);
      B.decor(L, 'crates', x0 + 40, { n: 2 }); B.decor(L, 'hazard', px - 30, { w: 60 });
      sign(px + 140, 'MAINTENANCE ONLY'); lights(x0, x0 + w, LIGHT.white, 2);
    },
    // guards who will not budge for any crowd: break the gas tank over them, then walk past while they sleep
    gasGuards() {
      const w = ri(1000, 1150), x0 = room('gasGuards', w, 'containment'), gx = x0 + 520, k = Math.min(6, ri(2, 3) + TUNE.guardBonus);
      L.tanks.push({ x: gx - 110, hp: 3, fx: 'gas', label: 'SEDATIVE', span: 320, need: true });
      for (let i = 0; i < k; i++) B.npc(L, 'guard', gx + i * 55, 'guard', -1, { post: -1, need: 99 });
      B.decor(L, 'booth', gx + 170); B.decor(L, 'cages', x0 + 80, { w: 160 });
      sign(x0 + 60, 'HOLDING', '#e8c8c0'); lights(x0, x0 + w, LIGHT.cold, 2);
    },
    // two switches, one shutter: it opens only while both are held
    twoKeys() {
      const w = ri(900, 1050), x0 = room('twoKeys', w, 'lock'), sid = id('shutter');
      L.plates.push({ x: x0 + 170, target: sid }); L.plates.push({ x: x0 + 430, target: sid });
      prop(pick(['crate', 'sandbag', 'crateM']), x0 + 95);   // something heavy enough to stand in for a host
      B.barrier(L, sid, x0 + w - 330, 'shutter', 270, { needAll: true }); hive -= 2;
      staff(x0 + w - 250, x0 + w - 60, ri(1, 2), ['researcher', 'tech']);
      B.decor(L, 'racks', x0 + 60, { w: w - 220 }); sign(x0 + 290, 'TWO-PERSON RULE'); lights(x0, x0 + w, LIGHT.office, 2);
    },
    // an acid spill with catwalks over it: hop the gaps, do not stand in it
    acidWalk() {
      const w = ri(1050, 1250), x0 = room('acidWalk', w, pick(['bio', 'industrial'])), a0 = x0 + 220, a1 = x0 + w - 200;
      const hgt = Math.round(L.exp.gravity > 1 ? rr(30, 36) : rr(34, 42));
      L.zones.push({ kind: 'acid', x0: a0, x1: a1 });
      let px = a0 - 60;
      while (px < a1 - 40) { const len = ri(150, 230); L.steps.push({ x0: px, x1: Math.min(a1 + 60, px + len), y: -hgt - ri(0, 8) }); px += len + ri(36, 52); }
      L.steps[L.steps.length - 1].x1 = a1 + 60;
      B.decor(L, 'hazard', a0, { w: a1 - a0 }); sign(x0 + 60, 'SPILL', '#e0f080'); lights(x0, x0 + w, LIGHT.green, 3);
    }
  };

  // ---------- dressing every room: things to find, eat, push and use ----------
  const prop = (type, px, o) => { const p = makeProp(type, Math.round(px), o); p.y = groundAtL(px); L.props.push(p); return p; };
  const groundAtL = px => { for (const s of L.steps) if (px >= s.x0 && px < s.x1) return s.y; return 0; };
  const dev = (type, px, o = {}) => { const d = Object.assign({ type, x: Math.round(px), id: id('d') }, o); if (DEVICES[type] && DEVICES[type].init) DEVICES[type].init(d); L.devices.push(d); return d; };
  const SNACKS = ['mug', 'tea', 'sandwich', 'lunchbox', 'donuts', 'waterbottle', 'fruit', 'noodles', 'yoghurt', 'soda', 'biscuits'];
  const food = (bx) => dev(pick(SNACKS), bx, { y: -60 });
  const ALL_ITEMS = Object.keys(ITEMS).filter(k => ITEMS[k].cat !== 'legacy' ? tuneOn('item:' + k) : tuneOn('gear:' + k));
  const item = (px, pool) => { const list = pool ? pool.filter(k => ALL_ITEMS.includes(k)) : ALL_ITEMS; if (list.length && !L.pools.some(p => px > p.x0 && px < p.x1)) L.pickups.push({ x: Math.round(px), gear: pick(list) }); };
  const WALL_DEV = ['fusebox', 'firealarm', 'lights', 'intercom', 'sprinkler', 'extcabinet', 'medkit', 'pa', 'shower'];
  const FLOOR_DEV = ['vending', 'coffee', 'locker', 'toolboard', 'chemshelf', 'radio', 'printer', 'centrifuge', 'autoclave', 'freezer', 'dewarTap', 'gasmain', 'breaker', 'cooler'];
  const PROPS_COMMON = ['crate', 'crate', 'box', 'box', 'barrelW', 'barrelF', 'cart', 'chairR', 'cabinet', 'sandbag', 'cooler', 'propane', 'cylinder', 'spool', 'pallet', 'mattress', 'battery', 'dewar', 'ice', 'barrelA', 'ball', 'crateM'];
  const free = (px, r = 70) => !L.pools.some(p => px > p.x0 - r && px < p.x1 + r) && !L.vents.some(v => Math.abs(v.x - px) < r) && !L.presses.some(p => Math.abs(p.x - px) < r + 20) && !L.pads.some(p => Math.abs(p.x - px) < r) && !L.barriers.some(b => Math.abs(b.x - px) < r) && !L.grinders.some(g => Math.abs(g.x - px) < r + 60) && !L.steps.some(s => px > s.x0 - 30 && px < s.x1 + 30) && !L.devices.some(d => Math.abs(d.x - px) < 40) && !(L.annexes || []).some(a => Math.abs(a.door - px) < 90);
  const dress = (x0, w, o = {}) => {
    // a little of everything, different every room
    const n = ri(1, 3) + (o.more || 0);
    for (let i = 0; i < n; i++) { const px = x0 + rr(120, w - 120); if (free(px, 50)) prop(pick(PROPS_COMMON), px); }
    if (chance(.75)) { const px = x0 + rr(140, w - 140); if (free(px)) dev(pick(WALL_DEV), px); }
    if (chance(.55)) { const px = x0 + rr(140, w - 140); if (free(px)) dev(pick(FLOOR_DEV), px); }
    if (chance(.35)) item(x0 + rr(150, w - 150));
  };
  // a bench with a meal on it: the classic way in
  const lunchBench = (bx) => { B.decor(L, 'bench', bx - 20, { w: 150, monitor: bx + 70 }); food(bx); if (chance(.5)) food(bx + 50); };

  // ---------- side rooms ----------
  let annexN = 0;
  const ANNEX = {
    store: ['STORES', ax => { dev('locker', ax + 220); dev('toolboard', ax + 330); prop('crate', ax + 450); prop('crate', ax + 500); item(ax + 560); if (chance(.5)) dev('locker', ax + 620, { item: pick(ITEM_POOLS.melee) }); }],
    canteen: ['CANTEEN', ax => { lunchBench(ax + 250); lunchBench(ax + 450); dev('coffee', ax + 600); staffAt(ax + 260, ax + 560, ri(1, 2)); if (chance(.5)) dev('vending', ax + 680); }],
    medbay: ['MEDICAL', ax => { dev('medkit', ax + 220); dev('medkit', ax + 400); item(ax + 300, ITEM_POOLS.buff); item(ax + 480, ITEM_POOLS.buff); staffAt(ax + 350, ax + 550, 1); }],
    armory: ['SECURITY', ax => { dev('armory', ax + 250); dev('locker', ax + 360, { item: pick(['card_red', 'card_blue', 'card_amber', 'badge', 'keycard']) }); item(ax + 470, ['pistol', 'taser', 'baton', 'flashbang', 'pepper', 'tranq']); if (chance(.5)) B.npc(L, 'guard', ax + 560, 'guard', -1, { post: -1, need: 3 }); }],
    vivarium: ['VIVARIUM', ax => { for (let i = 0; i < ri(2, 4); i++) critterAt(chance(.6) ? 'rat' : 'bird', ax + 220 + i * 90); if (chance(.5)) critterAt('cat', ax + 600, { range: 120 }); dev('ratcage', ax + 520, { y: -60 }); B.decor(L, 'bench', ax + 480, { w: 120 }); dev('birdcage', ax + 400, { y: -60 }); if (chance(.5)) dev('incubator', ax + 680); staffAt(ax + 300, ax + 600, 1, ['tech']); }],
    chem: ['CHEM STORE', ax => { dev('chemshelf', ax + 220); dev('chemshelf', ax + 330); prop('barrelF', ax + 460); prop('barrelA', ax + 510); item(ax + 580, ITEM_POOLS.thrown); }],
    server: ['SERVERS', ax => { B.decor(L, 'servers', ax + 160, { w: 260 }); dev('terminal', ax + 500); dev('fusebox', ax + 600); if (chance(.5)) dev('locker', ax + 650, { item: pick(['card_red', 'card_blue', 'card_amber']) }); }],
    office: ['OFFICE', ax => { lunchBench(ax + 220); dev('printer', ax + 420); dev('radio', ax + 500); staffAt(ax + 200, ax + 600, ri(1, 2), ['researcher', 'worker']); if (chance(.4)) item(ax + 560, ['card_red', 'card_blue', 'card_amber', 'keycard', 'labcoat']); }]
  };
  const staffAt = (a, b, k, types, opts) => staff(a, b, k, types, opts);
  const critterAt = (type, px, o = {}) => B.npc(L, type, Math.round(px), 'critter', 1, o);
  const annex = (doorX, kind) => {
    const [title, fill] = ANNEX[kind || pick(Object.keys(ANNEX))], w = ri(720, 860), ax = ANNEX_BASE + (annexN++) * 2400;
    const a = { x0: ax, w, door: Math.round(doorX), title }; (L.annexes = L.annexes || []).push(a);
    B.barrier(L, id('aw'), ax + 22, 'wall', 400); B.barrier(L, id('aw'), ax + w - 22, 'wall', 400);
    B.theme(L, ax - 300, pick(['lab', 'office', 'cold', 'bio']));
    B.light(L, ax + w * .35, LIGHT.office, 380, chance(.3) ? .5 : 0); B.light(L, ax + w * .75, LIGHT.office, 360);
    fill(ax); return a;
  };
  const maybeAnnex = (x0, w, p = .4, kind) => { if (!chance(p)) return; for (let k = 0; k < 6; k++) { const dx = x0 + rr(150, w - 260); if (free(dx, 110) && free(dx + 110, 60)) { annex(dx, kind); return; } } };

  // ---------- puzzle rooms (several ways through each; none of them is just walking past) ----------
  Object.assign(ROOMS, {
    // a press line across the corridor: jam one with something steel, cut its power, or time it
    pressJam() {
      const w = ri(1000, 1150), x0 = room('pressJam', w, 'industrial'), k = ri(2, 3);
      for (let i = 0; i < k; i++) L.presses.push({ x: Math.round(x0 + 400 + i * 150), period: rr(1.6, 2.2), offset: rr(0, 2), room: x0 });
      prop(pick(['crateM', 'cabinet', 'crateM']), x0 + 250);
      dev('fusebox', x0 + 160, { presses: true });
      B.decor(L, 'hazard', x0 + 340, { w: k * 150 + 60 }); sign(x0 + 60, 'STAMPING'); lights(x0, x0 + w, LIGHT.sodium, 2); dress(x0 + 400 + k * 150, w - 400 - k * 150);
    },
    // live cable in a flooded basin: float crates across, cut the power, wear rubber gloves, or fly
    liveWater() {
      const w = ri(1250, 1450), x0 = room('liveWater', w, 'flood'), p0 = x0 + 260, p1 = x0 + w - 160;
      L.pools.push({ x0: p0, x1: p1, slope: 90, depth: 150, water: 0, live: true });
      dev('livecable', (p0 + p1) / 2, { pool: L.pools.length - 1 }); if (chance(.5)) dev('pump', p0 - 70);
      dev('fusebox', x0 + 120);
      prop('crate', x0 + 200); prop(pick(['crate', 'pallet', 'mattress']), p0 - 50); if (chance(.6)) prop('crate', p1 + 60);
      if (chance(.5)) item(x0 + 160, ['rubbergloves']); else maybeAnnex(x0, 240, 1, 'store');
      sign(x0 + 40, 'DANGER: LIVE', '#f0e060'); lights(x0, x0 + w, LIGHT.green, 3);
    },
    // a switch on top of a tall stack of shelving: a bird flies up, or stack crates and climb
    birdLoft() {
      const w = ri(1050, 1200), x0 = room('birdLoft', w, pick(['industrial', 'lock'])), sid = id('shutter');
      const lx = x0 + 420, top = -ri(124, 134);
      L.steps.push({ x0: lx, x1: lx + 160, y: top, high: true, noPad: true, deck: true });
      L.plates.push({ x: lx + 90, target: sid, y: top }); B.barrier(L, sid, x0 + w - 220, 'shutter', 270);
      for (let i = 0; i < ri(1, 3); i++) critterAt('bird', lx + 30 + i * 40, { perch: true });
      if (chance(.4)) critterAt('cat', x0 + 140, { range: 200 });
      prop('crate', x0 + 180); prop('crate', x0 + 260); if (chance(.5)) prop('box', x0 + 320);
      dev('hoist', lx - 80);
      L.ladders.push({ x: lx + 14, top, up: chance(.65), side: 1 });   // usually pulled up: a bird (or a stack of crates) gets someone up to let it down
      B.decor(L, 'racks', lx - 40, { w: 240 }); sign(x0 + 60, 'HIGH BAY'); lights(x0, x0 + w, LIGHT.white, 2);
      hive--;
    },
    // a sealed door with a grille at its foot and its controls on the far side
    ductLab() {
      const w = ri(950, 1100), x0 = room('ductLab', w, pick(['lab', 'bio'])), sid = id('shutter'), sx = x0 + w - 300;
      B.barrier(L, sid, sx, 'shutter', 270, { duct: true });
      L.buttons.push({ x: sx + 120, barrier: sid });
      const acc = pick(Object.keys(CLEAR)); dev('reader', sx - 60, { access: acc, door: sid });
      dev('ratcage', x0 + 260, { y: -60 }); B.decor(L, 'bench', x0 + 200, { w: 160 }); B.decor(L, 'cages', x0 + 80, { w: 100 });
      if (chance(.6)) critterAt('rat', x0 + 400);
      if (chance(.4)) critterAt('cat', sx + 200, { range: 90 });   // waiting past the grille: the rat route is not free
      staffAt(x0 + 320, sx - 120, 1, ['researcher'], { extra: { access: acc, wary: true } });
      if (chance(.5)) lunchBench(x0 + 480);
      maybeAnnex(x0, sx - x0 - 100, .5, pick(['server', 'office', 'store']));
      staffAt(sx + 60, x0 + w - 40, 1, ['worker', 'tech']);
      sign(x0 + 40, 'RESTRICTED: ' + acc.toUpperCase(), CLEAR[acc]); lights(x0, x0 + w, LIGHT.cold, 2);
    },
    // a security checkpoint: a scanner arch on the way through, a break room beyond fed by a lunch trolley
    checkpoint() {
      const w = ri(1500, 1700), x0 = room('checkpoint', w, 'lock'), ax = x0 + 520, sid = id('shutter');
      dev('scanArch', ax); B.barrier(L, sid, ax + 160, 'shutter', 270, { locked: true, open: 1 });
      const brk = ax + 520;
      lunchBench(brk); dev('fusebox', brk + 55); dev('coffee', brk + 220);
      staffAt(brk - 60, brk + 360, ri(2, 3), ['researcher', 'worker', 'tech']);
      const cour = makeCourier(x0 + 310); dev('foodcart', x0 + 260, { to: brk - 40, wait: rr(20, 40), npc: cour });
      B.npc(L, 'guard', ax - 120, 'guard', 1, { post: -1, need: 4, scanner: true });
      if (layer >= 3) dev('areaScan', brk + 100, { r: 260, period: rr(5, 7) }); if (chance(.5)) dev('ductfan', brk + 150, { y: -230 });
      if (chance(.5)) dev('ratcage', x0 + 150, { y: -60 }), B.decor(L, 'bench', x0 + 100, { w: 120 }); else critterAt('rat', x0 + 160);
      sign(x0 + 60, 'CHECKPOINT', '#ffb0a0'); sign(brk + 20, 'BREAK ROOM'); lights(x0, x0 + w, LIGHT.office, 4);
    },
    // a clearance door: someone in here has the badge; or a keycard is somewhere close
    clearance() {
      const w = ri(950, 1100), x0 = room('clearance', w, pick(['office', 'lab'])), sid = id('shutter'), sx = x0 + w - 220, acc = pick(Object.keys(CLEAR));
      B.barrier(L, sid, sx, 'shutter', 270); dev('reader', sx - 50, { access: acc, door: sid });
      staffAt(x0 + 200, sx - 120, 1, ['researcher', 'tech'], { extra: { access: acc, wary: true, scanner: chance(layer >= 2 ? .5 : .3) } });
      staffAt(x0 + 200, sx - 120, ri(0, 2));
      lunchBench(x0 + 320); if (chance(.6)) prop('cooler', x0 + 560);
      if (chance(.6)) maybeAnnex(x0, sx - x0 - 100, 1, pick(['office', 'server', 'armory']));
      else item(x0 + rr(150, 300), ['card_' + acc]);
      sign(x0 + 60, acc.toUpperCase() + ' CLEARANCE', CLEAR[acc]); lights(x0, x0 + w, LIGHT.office, 3); dress(x0, sx - x0 - 100);
    },
    // a guard walking a beat with a scanner, a ceiling sweep, and plenty of ways to hide or distract
    patrol() {
      const w = ri(1100, 1300), x0 = room('patrol', w, pick(['office', 'cold', 'lock']));
      B.npc(L, 'guard', x0 + w / 2, 'patrol', 1, { post: -1, need: 4, scanner: true });
      if (layer >= 2 || chance(.4)) dev('areaScan', x0 + w / 2 + rr(-200, 200), { r: rr(220, 300), period: rr(5.5, 7.5) });
      dev(pick(['lights', 'coffee', 'radio', 'printer']), x0 + rr(150, 300));
      item(x0 + rr(120, 260), ['smoke', 'extinguisher', 'nitrogen', 'cryo', 'flashbang', 'tincan', 'alarmclock']);
      staffAt(x0 + 200, x0 + w - 120, ri(1, 3)); dress(x0, w);
      sign(x0 + 60, 'PATROLLED', '#ffb0a0'); lights(x0, x0 + w, LIGHT.cold, 3);
    },
    // a watched corridor: cameras that sound the alarm if they catch a fit, a swing or a weapon;
    // a laser tripwire across the floor (jump it, cut the power or throw an EMP; animals pass under it); a turret that wakes with the alarm.
    // Ways through: the fuse box kills all of it; the terminal blinds cameras for thirty seconds; or keep calm and time the sweep.
    security() {
      const w = ri(1250, 1400), x0 = room('security', w, pick(['lock', 'office'])), lz = x0 + 640;
      dev('fusebox', x0 + 130); dev('terminal', x0 + 300);
      dev('camera', x0 + 460); dev('camera', x0 + 900);
      dev('laser', lz); B.decor(L, 'hazard', lz - 30, { w: 60 });
      if (layer >= 3 || chance(.5)) dev('turret', x0 + w - 260);
      if (chance(.6)) item(x0 + rr(160, 260), ['emp', 'smoke', 'waterballoon', 'badge']);
      staffAt(x0 + 760, x0 + w - 120, ri(0, 2));
      if (chance(.5)) B.npc(L, 'guard', x0 + w - 180, 'patrol', -1, { post: -1, need: 4, scanner: true });
      sign(x0 + 60, 'MONITORED AREA', '#ffb0a0'); lights(x0, x0 + w, LIGHT.cold, 3);
    },
    // specimen containment: incubators behind glass. Release what is inside and it hates everyone;
    // the bilge pump drains the flooded pit; a bird cage and a duct fan overhead.
    containment() {
      const w = ri(1200, 1350), x0 = room('containment', w, pick(['bio', 'lab'])), p0 = x0 + 520, p1 = x0 + 760;
      dev('window', x0 + 200); dev('window', x0 + 330); dev('incubator', x0 + 260); if (chance(.5)) dev('incubator', x0 + 140);
      L.pools.push({ x0: p0, x1: p1, slope: 60, depth: 120, water: 0 }); dev('pump', p0 - 60);
      prop(pick(['crate', 'pallet']), p0 - 120);
      dev('birdcage', x0 + 880, { y: -60 }); B.decor(L, 'bench', x0 + 840, { w: 120 });
      dev('ductfan', x0 + 1000, { y: -230 });
      staffAt(x0 + 820, x0 + w - 100, ri(1, 3), ['researcher', 'tech']);
      sign(x0 + 60, 'CONTAINMENT', '#c8e0a0'); lights(x0, x0 + w, LIGHT.green, 3);
    },
    // a catwalk over a patrolled floor: climb up and walk over the guard's head (a scanner only reads what is at its level);
    // the switch that opens the far shutter is up there too. The far ladder hangs raised until someone walks up to it.
    catwalk() {
      const w = ri(1250, 1400), x0 = room('catwalk', w, 'industrial'), sid = id('shutter'), top = -ri(146, 156), d0 = x0 + 260, d1 = x0 + w - 330;
      L.steps.push({ x0: d0, x1: d1, y: top, high: true, noPad: true, deck: true });
      L.ladders.push({ x: d0 + 14, top, up: false, side: 1 }); L.ladders.push({ x: d1 - 14, top, up: true, side: -1 });
      L.plates.push({ x: (d0 + d1) / 2, target: sid, y: top }); B.barrier(L, sid, x0 + w - 200, 'shutter', 270);
      B.npc(L, 'guard', (d0 + d1) / 2, 'patrol', 1, { post: -1, need: 4, scanner: true });
      if (chance(.5)) prop('crate', x0 + 160);
      staffAt(x0 + 120, d0 - 30, ri(1, 2));   // always someone to bring along: one host has to stay on the plate up there
      sign(x0 + 60, 'MAINTENANCE WALK'); lights(x0, x0 + w, LIGHT.sodium, 3);
    },
    // a loading bay: heavy things, a conveyor and a gap; push, ride, stack
    loading() {
      const w = ri(1050, 1200), x0 = room('loading', w, 'industrial'), sid = id('shutter');
      L.conveyors.push({ x0: x0 + 200, x1: x0 + 520, speed: chance(.5) ? 45 : -45 });
      L.scales.push({ x: x0 + 640, target: sid, need: 3 }); B.barrier(L, sid, x0 + w - 220, 'shutter', 270);
      prop('cabinet', x0 + 260); prop('sandbag', x0 + 330); prop('crate', x0 + 420); prop('crateM', x0 + 480);
      dev('hoist', x0 + 560); sign(x0 + 60, 'LOADING BAY'); lights(x0, x0 + w, LIGHT.sodium, 2);
    }
  });
  const makeCourier = (px) => { const nid = 'c' + (++ids); B.npc(L, pick(['worker', 'tech']), Math.round(px), 'courier', 1, { courierId: nid }); return nid; };
  // spice the existing rooms with things that open other solutions
  const SPICE = {
    plate: (x0, w) => { if (chance(.7)) prop(pick(['crate', 'crateM', 'sandbag', 'cabinet']), x0 + 120); },
    scale: (x0, w) => { prop(pick(['cabinet', 'crateM', 'sandbag']), x0 + 120); if (chance(.5)) prop('crate', x0 + 170); },
    twoKeys: (x0, w) => { if (chance(.6)) prop(pick(['crate', 'sandbag', 'crateM']), x0 + 110); },
    highSwitch: (x0, w) => { if (chance(.5)) critterAt('bird', x0 + 120); },
    gasGuards: (x0, w) => { dev(pick(['coffee', 'radio', 'intercom', 'lights']), x0 + 200); if (chance(.5)) prop('barrelF', x0 + 300); },
    drone: (x0, w) => { if (chance(.5)) prop('crate', x0 + 260); },
    reservoir: (x0, w) => { if (chance(.5)) prop('crate', x0 + 150); },
    staff: (x0, w) => { lunchBench(x0 + rr(150, 300)); if (chance(.4)) dev('coffee', x0 + w - 200); maybeAnnex(x0, w, .5); },
    tanks: (x0, w) => { maybeAnnex(x0, w, .3, 'chem'); },
    grinder: (x0, w) => { if (chance(.5)) lunchBench(x0 + 700); }
  };

  // ---------- the start: the petri dish lab ----------
  { const x0 = room('start', 1000, 'lab');
    L.dish = 300;
    B.decor(L, 'labWindows', 40, { w: 960 }); B.decor(L, 'bench', 140, { w: 320, monitor: 160 }); B.decor(L, 'dish', 300);
    B.decor(L, 'hood', 500); B.decor(L, 'bench', 600, { w: 150, monitor: 640 }); B.decor(L, 'tank', 820, { h: 170 }); sign(1010, 'LAB ' + ri(1, 12));
    B.light(L, 180, LIGHT.cold); B.light(L, 560, LIGHT.cold, 420, .6); B.light(L, 880, LIGHT.cold, 360);
    B.npc(L, TUNE.zero, 600, 'walkin', -1, { target: 352 });
    B.npc(L, 'researcher', 655, 'type'); B.npc(L, pick(['tech', 'worker', 'researcher']), 840, 'clipboard', -1); hive += 2;
    food(690); if (chance(.5)) dev(pick(['coffee', 'radio']), 760);
  }
  // ---------- the facility, built ahead of the hive as it goes, layer under layer ----------
  const LAYERS = ['UPPER LABS', 'COLD STORAGE', 'BIO WING', 'RECLAMATION', 'SECURITY CORE', 'CONTAINMENT', 'DEEP HOLDING', 'SUBLEVEL 8', 'THE ROOTS', 'SUBLEVEL 10', 'SUBLEVEL 11', 'SUBLEVEL 12'];
  let hazards = HAZARD_ROOMS.filter(r => tuneOn('room:' + r)); if (!hazards.length) hazards = ['staff'];
  const NEW_ROOMS = [['pressJam', 1], ['liveWater', 2], ['birdLoft', 1], ['ductLab', 1], ['checkpoint', 2], ['clearance', 1], ['patrol', 2], ['loading', 1], ['security', 2], ['containment', 2], ['catwalk', 1]].filter(([r]) => tuneOn('room:' + r));
  const gains = ['tanks', 'grinder', 'staff', 'drone'].filter(r => r === 'staff' || tuneOn('room:' + r));
  const used = {};
  let layer = 1, inLayer = 0, roomNo = 0, perLayer = ri(5, 7);
  const endless = !TUNE.seq.length;
  const endLayer = endless ? ri(7, 11) : 1;
  const buildRoom = () => {
    const parts = lohi(TUNE.stationsMin, TUNE.stationsMax);
    for (let j = 0; j < parts; j++) {
      let t;
      cont = j > 0;
      const opts = [...hazards.map(h => [h, 1]), ...NEW_ROOMS.filter(([, l]) => l <= layer)];
      if (hive < 5 || j === 0) t = chance(.4) ? 'staff' : pick(gains);
      else { for (let k = 0; k < 12; k++) { t = pick(opts)[0]; if ((used[t] || 0) < 2 + layer || k > 8) break; } }
      if ((t === 'scale' || t === 'loading') && hive < 7) t = 'staff';
      if (t === 'twoKeys' && hive < 6) t = 'plate';
      if ((t === 'grinder' || t === 'plate' || t === 'highSwitch' || t === 'birdLoft' || t === 'catwalk') && hive < 3) t = 'staff';
      if (t !== 'staff' && !ROOMS[t]) t = 'staff';
      if (t !== 'staff' && HAZARD_ROOMS.includes(t) && !tuneOn('room:' + t)) t = 'staff';
      used[t] = (used[t] || 0) + 1; const before = hive, rx = x; ROOMS[t]();
      if (SPICE[t]) SPICE[t](rx, x - rx);
      if (!['staff', 'checkpoint', 'clearance', 'patrol', 'security', 'catwalk'].includes(t) && chance(.5)) dress(rx, x - rx);
      if (hive === before && !gains.includes(t)) hive -= .5;
    }
    cont = false; roomNo++; inLayer++;
  };
  // going down: stairs, a door that shuts behind the whole hive, a new layer
  const descend = () => {
    const w = 700, x0 = room('descent', w, pick(['industrial', 'lock'])); layer++; inLayer = 0; perLayer = ri(5, 7) + Math.floor(layer / 3);
    B.decor(L, 'stairs', x0 + 200); B.decor(L, 'panels', x0 + 340, { w: 300 });
    sign(x0 + 80, 'LEVEL -' + layer, '#e8d8a0'); lights(x0, x0 + w, LIGHT.sodium, 2);
    const d = B.barrier(L, id('seal'), x0 + 40, 'wall', 400, { seal: true, open: 1, locked: true, layer, name: LAYERS[(layer - 1) % LAYERS.length] });
    d.kind = 'seal';
    L.descents = L.descents || []; L.descents.push({ x: x0, layer, name: LAYERS[(layer - 1) % LAYERS.length], seal: d.id });
    // harder from here down
    L.layerAt = L.layerAt || []; L.layerAt.push([x0, layer]);
  };
  const exitRoom = () => {
    const w = 900, x0 = room('exitLock', w, 'containment'), need = Math.max(2, Math.min(3, Math.floor(hive - 1)));
    B.decor(L, 'panels', x0 + 10, { w: w - 20 });
    L.elevators.push({ x: x0 + 140, trigger: x0 + 10, spawn: [pick(['worker', 'tech']), 'researcher'] }); hive += 2;
    const guards = Math.min(7, ri(1, 3) + TUNE.guardBonus + (endless ? 2 : 0));
    for (let i = 0; i < guards; i++) B.npc(L, 'guard', x0 + 560 + i * 50, 'guard', -1, { post: L.posts.length, scanner: endless });
    L.posts.push({ x: x0 + 600, door: x0 + 720, need: Math.max(2, Math.min(5, guards + 1)), alarm: x0 + 10 });
    B.decor(L, 'booth', x0 + 480); door(x0 + 720, 230);
    B.barrier(L, 'exit', x0 + 800, 'heavy', 280, { need });
    sign(x0 + 220, endless ? 'SURFACE ACCESS' : 'EXIT', '#e8c8c0'); lights(x0, x0 + w, LIGHT.white, 2);
    B.theme(L, x, 'exterior'); L.rooms.push({ x0: x, type: 'outside' });
    B.decor(L, 'exterior', x, { w: 950 }); B.light(L, x + 300, [240, 175, 105], 520, .15, -330);
    L.end = x + 580; L.right = x + 910; L.finished = true;
  };
  // the far wall moves on as the facility is built
  const endWall = B.barrier(L, 'endwall', x + 40, 'wall', 400);
  const grow = () => {
    if (L.finished) return false;
    if (!endless) { for (const t of TUNE.seq) { cont = false; ROOMS[t](); if (SPICE[t]) SPICE[t](x - 900, 900); } exitRoom(); return true; }
    if (inLayer >= perLayer) { if (layer >= endLayer) { exitRoom(); return true; } descend(); }
    // difficulty climbs with depth
    TUNE_LAYER.guardBonus = Math.floor((layer - 1) / 2); TUNE_LAYER.wary = clamp((layer - 1) * .12, 0, .8); TUNE_LAYER.scanners = clamp(.4 + (layer - 1) * .15, 0, .9);   // handheld scanners from the first floor
    const n0 = L.npcs.length; buildRoom();
    // who works on this floor: visitors on the upper floors, soldiers from the security core down
    for (let i = n0; i < L.npcs.length; i++) { const s = L.npcs[i], hh = hash(s.x * .29 + seed * 1.7);
      if (s.type === 'guard' && layer >= 5 && hh < .5) s.extra = Object.assign({}, s.extra, { look: 'soldier', soldier: true, scanner: true, need: 7 });
      else if (layer <= 2 && ['researcher', 'worker', 'tech'].includes(s.type) && !(s.extra && (s.extra.access || s.extra.courierId)) && hh < .14) s.extra = Object.assign({}, s.extra, { look: 'civilian', civilian: true }); }
    for (let i = n0; i < L.npcs.length; i++) { const s = L.npcs[i]; if (layer > 1 && s.type !== 'guard' && !CRITTERS[s.type] && hash(s.x * .71 + seed) < TUNE_LAYER.wary) s.extra = Object.assign({}, s.extra, { wary: true }); if (s.type !== 'guard' && !CRITTERS[s.type] && hash(s.x * .53 + seed) < TUNE_LAYER.scanners * .5) s.extra = Object.assign({}, s.extra, { scanner: true }); }
    L.right = x + 60; endWall.x = x + 40;
    return true;
  };
  L.end = 1e9; L.right = x + 60;
  // build a few rooms ahead now; the rest as the hive gets near
  for (let i = 0; i < (endless ? 3 : 1); i++) grow();
  L.depthAt = (px) => { let l = 1; for (const [x0, k] of L.layerAt || []) if (px >= x0) l = k; return l; };
  L.layerName = k => LAYERS[(k - 1) % LAYERS.length];
  L.endLayer = endLayer;
  L.grow = () => { const n0 = L.npcs.length, d0 = L.devices.length; const ok = grow(); L.themes.sort((a, b) => a.x - b.x); fixLedges(L); return [n0, d0, ok]; };
  L.themes.sort((a, b) => a.x - b.x);
  fixLedges(L);
  return L;
}
const TUNE_LAYER = { guardBonus: 0, wary: 0, scanners: 0 };

// Every ledge must be passable both ways. Where a step is too tall to jump onto from one side,
// put a launch pad at its foot on that side that only fires toward the ledge.
function fixLedges(L) {
  const g = x => { for (const s of L.steps) if (x >= s.x0 && x < s.x1) return s.y; return 0; };
  const jh = Math.pow(TUNE.jump * (L.exp.jump || 1), 2) / (2 * TUNE.gravity * (L.exp.gravity || 1)) * .85;
  const add = (x, dir) => { if (L.pads.some(p => Math.abs(p.x - x) < 130)) return; if (g(x) !== 0) return; L.pads.push({ x, vx: dir * 230, vy: -660, oneWay: dir, auto: true }); };
  for (const s of L.steps.slice()) {
    if (s.noPad || s.padded) continue; s.padded = true;
    if (g(s.x1 + 4) - s.y > jh) add(s.x1 + 46, -1);     // from the right, walking left
    if (g(s.x0 - 4) - s.y > jh) add(s.x0 - 46, 1);      // from the left, walking right
  }
}
function randomSeed() { return ((Math.floor(Math.random() * 1e9) ^ Date.now()) >>> 0) % 1000000; }
