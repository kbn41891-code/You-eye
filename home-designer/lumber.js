/* Ground-up building: each piece is worked out as real boards, sheets and pours.
   The 3D view draws these same boards, so what you see is what gets counted. Feet everywhere; y = 0 is the ground. */
if (typeof module !== 'undefined') Object.assign(globalThis, require('./plan.js'), require('./estimate.js'), require('./yard.js'), require('./openings.js'));
const IN = 1 / 12;
// size: [label, thickness in, width in, $ per foot, labour $ per foot]
const LUMBER = {
  '1x4': ['1×4', .75, 3.5, .9, 1.5], '1x6': ['1×6', .75, 5.5, 1.3, 1.5], '2x4': ['2×4', 1.5, 3.5, .55, 1], '2x6': ['2×6', 1.5, 5.5, .85, 1.1], '2x8': ['2×8', 1.5, 7.25, 1.15, 1.3], '2x10': ['2×10', 1.5, 9.25, 1.6, 1.5], '2x12': ['2×12', 1.5, 11.25, 2.1, 1.7],
  '2x4t': ['2×4 treated', 1.5, 3.5, .8, 1], '2x6t': ['2×6 treated', 1.5, 5.5, 1.2, 1.1], '2x8t': ['2×8 treated', 1.5, 7.25, 1.6, 1.3], '2x10t': ['2×10 treated', 1.5, 9.25, 2.2, 1.5], '2x12t': ['2×12 treated', 1.5, 11.25, 2.9, 1.7], '4x4': ['4×4 treated', 3.5, 3.5, 1.9, 2], '4x6': ['4×6 treated', 3.5, 5.5, 2.9, 2.2], '6x6': ['6×6 treated', 5.5, 5.5, 4.5, 2.6], lvl: ['LVL 1¾×11⅞', 1.75, 11.875, 7.5, 2.5], ij: ['I-joist 11⅞', 2.3, 11.875, 3.6, 1.3],
};
if (typeof module !== 'undefined') globalThis.LUMBER = LUMBER;
const STOCK = [8, 10, 12, 14, 16, 20], KERF = .125 * IN;
// everything that is not a board: [stage, label, unit, material $, labour $]
const GOODS = {
  dig: ['base', 'Digging', 'cu yd', 0, 32], concrete: ['base', 'Concrete', 'cu yd', 175, 110], gravel: ['base', 'Gravel', 'cu yd', 45, 25], rebar: ['base', 'Rebar, #4', 'ft', .85, .75], barrier: ['base', 'Vapour barrier', 'sq ft', .2, .15], forms: ['base', 'Form boards', 'ft', 1.2, 2.5], bolts: ['base', 'Anchor bolts', 'each', 2.5, 4], bases: ['floor', 'Post bases', 'each', 18, 12],
  subfloor: ['floor', 'Subfloor, ¾ in. 4×8', 'sheet', 34, 26], fins: ['floor', 'Floor insulation', 'sq ft', 1, .6],
  osb: ['walls', 'Wall sheathing, 4×8', 'sheet', 20, 22], wrap: ['walls', 'House wrap', 'sq ft', .18, .25], ins: ['walls', 'Wall insulation', 'sq ft', .85, .6], drywall: ['walls', 'Drywall, ½ in. 4×8', 'sheet', 15, 52], mud: ['walls', 'Joint compound', 'gallon', 14, 0],
  window: ['walls', 'Windows', 'sq ft', 38, 14], door: ['walls', 'Inside doors', 'each', 230, 170], extdoor: ['walls', 'Outside doors', 'each', 700, 350], garage: ['walls', 'Garage doors', 'sq ft', 15, 6],
  truss: ['roof', 'Factory roof trusses', 'ft of span', 7, 3], deck: ['roof', 'Roof sheathing, 4×8', 'sheet', 24, 30], felt: ['roof', 'Underlayment', 'sq ft', .28, .22], drip: ['roof', 'Drip edge', 'ft', 1.6, 2.2], ties: ['roof', 'Rafter ties', 'each', 1.2, 3], cins: ['roof', 'Ceiling insulation', 'sq ft', 1, .6], cdry: ['roof', 'Ceiling drywall, 4×8', 'sheet', 15, 58],
  dcase: ['walls', 'Hidden bookcase door', 'each', 1900, 450], dmirror: ['walls', 'Hidden mirror door', 'each', 1100, 350], dpanel: ['walls', 'Hidden wall panel door', 'each', 750, 450], dsteel: ['walls', 'Steel security door', 'each', 2900, 700], arm: ['walls', 'Steel sheets inside walls, 4×8', 'sheet', 210, 90],
  barndoor: ['walls', 'Double barn doors', 'each', 750, 380], membrane: ['base', 'Waterproofing', 'sq ft', 1.6, 2.2], foam: ['base', 'Foam board insulation', 'sq ft', 1.3, .7], fdrain: ['base', 'Foundation drain and gravel', 'ft', 6, 7], fill: ['base', 'Putting earth back', 'cu yd', 0, 18], berm: ['base', 'Earth against the walls', 'cu yd', 12, 16], well: ['base', 'Window well with drain', 'each', 650, 900], areaway: ['base', 'Outside steps down to a door', 'each', 3500, 5000], furring: ['walls', 'Furring strips', 'ft', .6, .9],
  shoring: ['roof', 'Forms and props for concrete roof', 'sq ft', 3, 7], rmem: ['roof', 'Roof waterproofing and drain mat', 'sq ft', 3.2, 3], rfoam: ['roof', 'Roof foam insulation, 4 in.', 'sq ft', 2.6, .8], soil: ['roof', 'Soil on the roof', 'cu yd', 28, 30], sod: ['roof', 'Grass', 'sq ft', .8, 1],
  nails: ['more', 'Framing nails', 'lb', 2.6, 0], snails: ['more', 'Sheathing nails', 'lb', 2.8, 0], screws: ['more', 'Drywall screws', 'lb', 6, 0], fl_vinyl: ['finish', 'Vinyl plank flooring', 'sq ft', 3.2, 2.5], fl_wood: ['finish', 'Hardwood flooring', 'sq ft', 7, 5], fl_carpet: ['finish', 'Carpet and pad', 'sq ft', 3.4, 1.2], fl_tile: ['finish', 'Floor tile', 'sq ft', 4.5, 9], paint: ['finish', 'Inside paint, two coats', 'gallon', 38, 90], trim: ['finish', 'Baseboard and door and window trim', 'ft', 1.4, 2.6], ply: ['more', 'Plywood, ¾ in. 4×8', 'sheet', 48, 20], osbs: ['more', 'OSB, 4×8', 'sheet', 20, 18], drys: ['more', 'Loose drywall, 4×8', 'sheet', 15, 45],
};
for (const k in CLAD) GOODS['c_' + k] = ['walls', CLAD[k][0], 'sq ft', CLAD[k][1], CLAD[k][2]];
for (const k in ROOFING) GOODS['r_' + k] = ['roof', ROOFING[k][0], 'square', ROOFING[k][1], ROOFING[k][2]];
// fittings: [label, width, depth, height, material $, labour $, unit, drawing from the furniture set]
const FIT = {
  toilet: ['Toilet', 1.6, 2.4, 2.8, 320, 650, 'each', 'toilet'], vanity: ['Bathroom sink', 2.5, 1.8, 2.8, 600, 750, 'each', 'vanity'], tub: ['Bathtub', 5, 2.5, 1.8, 900, 1300, 'each', 'tub'], shower: ['Shower', 3, 3, 6.8, 1150, 1500, 'each', 'shower'],
  cabinets: ['Kitchen cabinets and top', 6, 2.1, 3, 450, 120, 'ft'], ksink: ['Kitchen sink', 2.6, 2.1, 3, 700, 850, 'each', 0], stove: ['Stove', 2.6, 2.2, 3, 900, 150, 'each', 'stove'], fridge: ['Fridge', 3, 2.5, 6, 1400, 60, 'each', 'fridge'], washer: ['Washer and dryer', 4.8, 2.4, 3, 1500, 300, 'each', 'washer'], washer1: ['Washing machine', 2.3, 2.5, 3.3, 800, 150, 'each'], dryer: ['Dryer', 2.3, 2.6, 3.3, 750, 150, 'each'], dishwasher: ['Dishwasher', 2, 2, 2.85, 650, 250, 'each'], microwave: ['Microwave', 2.5, 1.4, 1.4, 250, 0, 'each'],
  heater: ['Water heater', 1.8, 1.8, 5, 1100, 750, 'each'], hvac: ['Heating and cooling unit', 3, 2.5, 5, 6500, 4500, 'each'], panel: ['Electrical panel', 1.2, .4, 2.6, 950, 1500, 'each'], outlet: ['Outlet or switch', .3, .15, .4, 16, 85, 'each'], light: ['Light', 1, 1, .4, 70, 110, 'each'],
  wire: ['Electrical cable', 10, .1, .1, .75, .9, 'ft'], pipe: ['Water pipe', 10, .1, .1, 1.6, 6, 'ft'], drain: ['Drain pipe', 10, .3, .3, 3.2, 11, 'ft'], duct: ['Air duct', 10, 1, .7, 9, 13, 'ft'],
  fireplace: ['Fireplace', 5, 1.6, 4.5, 3200, 2200, 'each', 'fireplace'],
  // gun storage, furniture with a hidden compartment, and what goes in a panic room
  thing: ['Item', 2, 2, 2, 0, 0, 'each'],
  gunsafe: ['Gun safe', 2.5, 2.2, 5, 900, 200, 'each'], guncab: ['Gun cabinet', 2.7, 1.2, 6.2, 700, 50, 'each'], gunrack: ['Gun rack wall', 4, .6, 5, 450, 120, 'each'], ammo: ['Ammo cabinet', 1.5, 1.2, 3, 250, 40, 'each'], bench: ['Workbench', 5, 2.2, 5, 450, 80, 'each'], rifle: ['Rifle', 3.4, .2, .65, 800, 0, 'each'], shotgun: ['Shotgun', 3.9, .2, .5, 500, 0, 'each'], pistol: ['Handgun', .65, .12, .45, 550, 0, 'each'],
  hidetable: ['Coffee table with hidden storage', 4, 2, 1.5, 600, 0, 'each'], hidebench: ['Bench with hidden storage', 4, 1.6, 1.6, 500, 0, 'each'], hidenight: ['Nightstand with hidden storage', 1.8, 1.4, 2.1, 350, 0, 'each'], hideshelf: ['Shelf with hidden storage', 3.2, .8, .5, 220, 60, 'each'], hidemirror: ['Mirror with hidden cabinet', 1.7, .4, 4.7, 300, 80, 'each'],
  cams: ['Security screens', 3.5, 1.2, 2.5, 650, 250, 'each'], camera: ['Security camera', .4, .5, .4, 90, 110, 'each'], supplies: ['Emergency supplies', 3, 1.4, 6, 400, 0, 'each'], airfilter: ['Safe room air filter', 1.6, 1.2, 2, 1800, 500, 'each'],
  // furniture shows whether a room works; it is not counted in the cost
  bed: ['Queen bed', 5.2, 6.8, 2, 0, 0, 'each', 'bed'], single: ['Single bed', 3.4, 6.6, 2, 0, 0, 'each', 'single'], dresser: ['Dresser', 4, 1.6, 2.9, 0, 0, 'each', 'dresser'], sofa: ['Sofa', 6.5, 3, 2.7, 0, 0, 'each', 'sofa'], roundtable: ['Table and chairs', 4.6, 4.6, 2.5, 0, 0, 'each', 'roundtable'],
  tv: ['TV and stand', 5, 1.5, 4.4, 0, 0, 'each', 'tv'], armchair: ['Armchair', 3, 3, 2.9, 0, 0, 'each', 'armchair'], coffee: ['Coffee table', 4, 2, 1.4, 0, 0, 'each', 'coffee'], desk: ['Desk and chair', 4.6, 4, 4.1, 0, 0, 'each', 'desk'], rug: ['Rug', 8, 6, .1, 0, 0, 'each', 'rug'], curtains: ['Curtains', 4, .3, 7, 0, 0, 'each'],
};
/* Width, depth and height of a fitting: the picked product's own size when it has one */
/* DOORS: kinds of door that hide a room or protect it. HANG: how high off the floor things on a wall go */
const DOORS = { dcase: 'Bookcase', dmirror: 'Mirror', dpanel: 'Hidden in the wall', dsteel: 'Steel security' }, HANG = { hideshelf: 4.5, hidemirror: 1.2, cams: 2.8, camera: 7, airfilter: 4.5 }, GUNS = new Set(['rifle', 'shotgun', 'pistol']), SECRET = ['gunsafe', 'guncab', 'gunrack', 'ammo', 'bench', 'rifle', 'shotgun', 'pistol', 'hidetable', 'hidebench', 'hidenight', 'hideshelf', 'hidemirror', 'cams', 'camera', 'supplies', 'airfilter']; Object.setPrototypeOf(DOORS, null);
const baseY = p => p.y - (p.k === 'fit' && HANG[p.f] || 0);
/* A new gun goes on the next free row of a gun rack, if there is one */
function seatGun(b, p) { for (const r of b.pieces.filter(q => q.k === 'fit' && q.f === 'gunrack')) for (let i = 4; i >= 0; i--) { const y = r.y + .5 + i * .85; if (b.pieces.some(q => q.k === 'fit' && GUNS.has(q.f) && Math.abs(q.y - y) < .3 && Math.hypot(q.x - r.x, q.z - r.z) < 1.2)) continue; const a = r.r * Math.PI / 180, d = fitSize(r)[1] / 2 + .08; return Object.assign(p, { x: r.x + Math.sin(a) * d, z: r.z + Math.cos(a) * d, y, r: r.r }); } while (b.pieces.some(q => q.k === 'fit' && GUNS.has(q.f) && Math.abs(q.y - p.y) < .3 && Math.abs(q.x - p.x) < 3 && Math.abs(q.z - p.z) < .8)) p.z += 1; return p; }
const fitSize = p => { const f = FIT[p.f], r = p.pr || {}; return [STRETCHY.has(p.f) ? p.l : r.w ? r.w / 12 : f[1], r.d ? r.d / 12 : f[2], r.h ? r.h / 12 : f[3]]; };
Object.assign(FIT, YARDFIT); Object.assign(GOODS, YARDGOODS, OPENGOODS);
for (const k in FIT) GOODS['f_' + k] = [YARD.has(k) ? 'yard' : 'more', FIT[k][0], FIT[k][6], FIT[k][4], FIT[k][5]];
const STRETCHY = new Set(['wire', 'pipe', 'drain', 'duct', 'cabinets']);
const KINDS = {
  slab: { stage: 'base', label: 'Concrete slab', make: { l: 32, w: 24, t: 4, edge: 12, y: .4 } }, crawl: { stage: 'base', label: 'Foundation walls', make: { l: 32, w: 24, h: 1.5, depth: 2, t: 8, y: 0 } }, cwall: { stage: 'base', label: 'Concrete wall', make: { l: 16, h: 8, t: 8, plate: true, proof: true, foam: true, berm: false, fur: false, op: [] } }, strip: { stage: 'base', label: 'Footing', make: { l: 16, w: 16 * IN, t: 8, y: -1 } }, pier: { stage: 'base', label: 'Concrete pier', make: { dia: 12, h: .5, depth: 3, y: 0 } },
  floor: { stage: 'floor', label: 'Floor frame', make: { l: 32, w: 24, s: '2x10', sp: 16, sub: true, block: true, ins: false, lap: true } }, beam: { stage: 'floor', label: 'Beam', make: { l: 16, s: '2x10', n: 3 } }, post: { stage: 'floor', label: 'Post', make: { h: 8, s: '6x6' } }, stairs: { stage: 'floor', label: 'Stairs', make: { h: 9, w: 3 } },
  wall: { stage: 'walls', label: 'Wall', make: { l: 16, h: 8, s: '2x6', sp: 16, pt: false, hd: '2x10', ah: true, osb: true, clad: 'siding', ins: true, dry: 'one', pony: false, arm: false, op: [] } },
  room: { stage: 'walls', label: 'Room', make: { l: 10, w: 10, use: 'other' } },
  gable: { stage: 'roof', label: 'Gable roof', make: { l: 32, w: 24, p: 6, oh: 1, s: '2x8', sp: 16, truss: false, cj: true, lap: true, ends: true, e0: false, e1: false, deck: true, cover: 'shingle', ins: true } }, hip: { stage: 'roof', label: 'Hip roof', make: { l: 32, w: 24, p: 6, oh: 1, s: '2x8', sp: 16, cj: true, lap: true, deck: true, cover: 'shingle', ins: true } }, earth: { stage: 'roof', label: 'Earth-covered roof', make: { l: 32, w: 24, t: 12, soil: 1.5, foam: true } }, shed: { stage: 'roof', label: 'Shed roof', make: { l: 16, w: 12, p: 3, oh: 1, s: '2x8', sp: 16, ends: false, e0: false, e1: false, deck: true, cover: 'metal', ins: false } },
  board: { stage: 'more', label: 'Board', make: { l: 8, s: '2x4', lay: 'flat', tilt: 0 } }, sheet: { stage: 'more', label: 'Sheet', make: { l: 8, w: 4, m: 'ply', up: false } }, fit: { stage: 'more', label: 'Fitting', make: { f: 'toilet' } },
  ...YARDKINDS,
};
const STAGES = { base: 'Foundation', floor: 'Floor', walls: 'Walls', roof: 'Roof', yard: 'Porch, pool and yard', finish: 'Inside finishes', more: 'Boards and fittings' };
for (const t of [LUMBER, GOODS, FIT, KINDS, CLAD, ROOFING]) Object.setPrototypeOf(t, null); // so odd names in saved data never match
const thick = s => LUMBER[s][1] * IN, wide = s => LUMBER[s][2] * IN;
const slope = p => Math.hypot(12, p) / 12;

/* What a piece is made of. m: boards {s, l, c centre, d size, rx, ry, sp may be spliced}; q: other goods; r: rectangles of finish drawn when covered */
function parts(p) {
  const m = [], q = {}, add = (k, n) => { if (n > 0) q[k] = (q[k] || 0) + n; };
  const B = (s, l, c, d, o) => { if (l > .02) m.push({ s, l, c, d, ...o }); }, out = { m, q, turn: false };
  // one joist, or two that overlap a foot over the middle support when the width is more than 16 ft
  const span = (p, x, W, b, t, J) => { if (p.lap && W > 16) for (const a of [-1, 1]) { const l = J / 2 + .5; B(p.s, l, [x + (x > 0 ? -1 : 1) * (a < 0 ? 0 : t), b / 2, a * (J / 2 - l / 2)], [t, b, l]); } else B(p.s, J, [x, b / 2, 0], [t, b, J]); };
  // boards laid along x: flat (wide side down) or on edge
  const alongX = (s, x0, x1, y, z, flat, o) => B(s, x1 - x0, [(x0 + x1) / 2, y + (flat ? thick(s) : wide(s)) / 2, z], [x1 - x0, flat ? thick(s) : wide(s), flat ? wide(s) : thick(s)], { sp: true, ...o });
  const at = (len, sp, t) => { const a = []; for (let x = -len / 2 + t / 2; x < len / 2 - t; x += sp * IN) a.push(x); a.push(len / 2 - t / 2); return a; };
  if (KINDS[p.k].stage === 'yard') { yardParts(p, B, add, thick, wide); return out; }
  if (p.k === 'slab') {
    const t = p.t * IN, e = p.edge * IN, v = p.l * p.w * t + (p.l * 2 + p.w * 2) * 1 * Math.max(0, e - t); add('concrete', v / 27 * 1.05); add('gravel', p.l * p.w * 4 * IN / 27 * 1.1); add('barrier', p.l * p.w * 1.1); add('dig', (p.l * p.w * .5 + (p.l + p.w) * 2 * Math.max(0, e - t)) / 27); add('forms', (p.l + p.w) * 2);
    add('rebar', (Math.ceil(p.l / 2) + 1) * p.w + (Math.ceil(p.w / 2) + 1) * p.l + (p.l + p.w) * 4);
    if (p.y + t < -1) add('dig', (p.l + 4) * (p.w + 4) * -p.y / 27); // a hole with 2 ft of working room all round
  } else if (p.k === 'cwall') {
    const t = p.t * IN, op = p.op.filter(o => o.w < p.l - .5).map(o => ({ ...o, x: clamp(o.x, -p.l / 2 + o.w / 2 + .2, p.l / 2 - o.w / 2 - .2) })).sort((a, c) => a.x - c.x), net = Math.max(0, p.l * p.h - op.reduce((s, o) => s + o.w * o.h, 0)), deep = Math.max(0, Math.min(p.h, -p.y)), up = Math.max(0, p.y + p.h);
    add('concrete', net * t / 27 * 1.05); add('rebar', net * 1.4 * (p.t > 9 ? 2 : 1)); add('forms', p.l * 2 * p.h / 4); if (p.proof) { add('membrane', net * 1.1); add('fdrain', p.l); add('fill', p.l * 2 * deep / 27); } if (p.foam) add('foam', net * 1.05); if (p.fur) { add('furring', net * .85); add('drywall', net / 32 * 1.1); add('mud', net * .01); }
    if (p.berm) { const R = up * 1.5; add('berm', (p.l * up * R / 2 + R * R * up / 3 * 1.33) / 27); } for (const o of op) { if (o.t !== 'open' && !o.pr) add(goodFor(o, true), goodQty(o)); if (p.proof && p.y + o.sill < -.3) add(o.t === 'window' ? 'well' : 'areaway', 1); }
    if (p.plate) { alongX('2x6t', -p.l / 2, p.l / 2, p.h, 0, true); add('bolts', Math.ceil(p.l / 6) + 1); } out.op = op;
  } else if (p.k === 'earth') {
    const A = p.l * p.w; add('concrete', A * p.t * IN / 27 * 1.05); add('rebar', A * 4); add('shoring', A); add('rmem', A * 1.15); if (p.foam) add('rfoam', A * 1.05); add('soil', A * p.soil / 27 * 1.15); if (p.soil) add('sod', A * 1.05);
  } else if (p.k === 'crawl') {
    const per = 2 * (p.l + p.w) - 4 * p.t * IN, H = p.h + p.depth; add('concrete', per * (p.t * IN * H + (p.t + 8) * IN * 8 * IN) / 27 * 1.05); add('dig', per * 2.5 * (p.depth + .67) / 27); add('rebar', per * 2 + per * Math.ceil(H / 2) + per / 4 * H); add('barrier', p.l * p.w * 1.1); add('forms', per * 2); add('bolts', Math.ceil(per / 6) + 4);
    const y = p.h, z = p.w / 2 - wide('2x6t') / 2, x = p.l / 2 - wide('2x6t') / 2; for (const a of [-1, 1]) { alongX('2x6t', -p.l / 2, p.l / 2, y, a * z, true); B('2x6t', p.w - 2 * wide('2x6t'), [a * x, y + thick('2x6t') / 2, 0], [wide('2x6t'), thick('2x6t'), p.w - 2 * wide('2x6t')], { sp: true }); }
  } else if (p.k === 'strip') { add('concrete', p.l * p.w * p.t * IN / 27 * 1.05); add('dig', p.l * (p.w + 1) * Math.max(0, -p.y) / 27); add('rebar', p.l * 2.1); add('forms', p.l * 2); }
  else if (p.k === 'pier') { const a = Math.PI * (p.dia * IN / 2) ** 2; add('concrete', a * (p.h + p.depth) / 27 * 1.05); add('dig', a * 1.4 * p.depth / 27); add('rebar', (p.h + p.depth) * 4); add('bases', 1); }
  else if (p.k === 'floor') {
    const t = thick(p.s), b = wide(p.s), J = p.w - 2 * t; for (const a of [-1, 1]) alongX(p.s, -p.l / 2, p.l / 2, 0, a * (p.w / 2 - t / 2), false);
    const xs = at(p.l, p.sp, t); for (const x of xs) span(p, x, p.w, b, t, J);
    if (p.block && p.w > 8) { const rows = Math.ceil(p.w / 8) - 1; for (let r = 1; r <= rows; r++) for (let i = 1; i < xs.length; i++) { const g = xs[i] - xs[i - 1] - t; B(p.s, g, [(xs[i] + xs[i - 1]) / 2, b / 2, -p.w / 2 + p.w * r / (rows + 1)], [g, b, t]); } }
    if (p.sub) add('subfloor', p.l * p.w / 32 * 1.08); if (p.ins) add('fins', p.l * p.w);
  } else if (p.k === 'beam') { const t = thick(p.s); for (let i = 0; i < p.n; i++) alongX(p.s, -p.l / 2, p.l / 2, 0, (i - (p.n - 1) / 2) * t, false); }
  else if (p.k === 'post') { B(p.s, p.h, [0, p.h / 2, 0], [thick(p.s), p.h, wide(p.s)]); }
  else if (p.k === 'stairs') {
    const n = Math.max(1, Math.ceil(p.h * 12 / 7.75 - 1e-9)), run = 10 * IN, L = (n - 1) * run, rise = p.h / n, S = Math.hypot(L + run, p.h), a = Math.atan2(p.h, L + run), k = p.w > 3.05 ? 4 : 3;
    for (let i = 0; i < k; i++) B('2x12', S, [-p.w / 2 + .06 + i * (p.w - .12) / (k - 1), p.h / 2 - .42, 0], [thick('2x12'), wide('2x12') * .62, S], { rx: a });
    for (let i = 0; i < n - 1; i++) for (const e of [0, 1]) B('2x6', p.w, [0, rise * (i + 1) - .06, L / 2 - i * run - .22 + (e ? .22 : -.22)], [p.w, thick('2x6'), .43]); out.len = L; out.steps = n;
  } else if (p.k === 'wall') {
    const t = thick(p.s), b = wide(p.s), H = p.h, L = p.l, op = p.op.map(o => ({ ...o, x: clamp(o.x, -L / 2 + o.w / 2 + (o.fr ? o.fr.j + o.fr.k : 2) * t, L / 2 - o.w / 2 - (o.fr ? o.fr.j + o.fr.k : 2) * t) })).filter(o => o.w < L - 4 * t + .001).sort((a, c) => a.x - c.x);
    const F = op.map(o => { const fr = o.fr || { s: p.hd, n: 2, j: 1, k: 1 }, q = frameHole(o); return { ...o, x: q.x, w: q.w, fr, e: (fr.j + fr.k) * t, hd: Math.min(fr.flat ? t : wide(fr.s), H - 2 * t - o.sill - o.h) }; }); const bp = p.pt ? p.s.replace(/t?$/, 't') : p.s, bs = LUMBER[bp] ? bp : p.s; let x0 = -L / 2; for (const o of F) if (o.t !== 'window') { alongX(bs, x0, o.x - o.w / 2, 0, 0, true); x0 = o.x + o.w / 2; } alongX(bs, x0, L / 2, 0, 0, true);
    for (const i of [1, 2]) alongX(p.s, -L / 2, L / 2, H - i * t, 0, true);
    const stud = (x, y0, y1) => B(p.s, y1 - y0, [x, (y0 + y1) / 2, 0], [t, y1 - y0, b]), xs = at(L, p.sp, t);
    for (const x of xs) {
      const o = F.find(o => Math.abs(x - o.x) < o.w / 2 + o.e + .4 * t); if (!o) { stud(x, t, H - 2 * t); continue; } if (Math.abs(x - o.x) > o.w / 2 - t / 2) continue;
      const top = o.sill + o.h; if (o.t === 'window' && o.sill > 3 * t) stud(x, t, o.sill - t); if (H - 2 * t - top - o.hd > .2) stud(x, top + o.hd, H - 2 * t);
    }
    for (const o of F) { const top = o.sill + o.h, { s, n, j, k, flat } = o.fr, l = o.w + 2 * j * t, d = thick(s); for (const a of [-1, 1]) { for (let i = 0; i < k; i++) stud(o.x + a * (o.w / 2 + (j + i + .5) * t), t, H - 2 * t); for (let i = 0; i < j; i++) stud(o.x + a * (o.w / 2 + (i + .5) * t), t, top); } if (o.hd > .1) { if (flat) B(s, l, [o.x, top + t / 2, 0], [l, t, wide(s)]); else for (let i = 0; i < n; i++) B(s, l, [o.x, top + o.hd / 2, n === 1 ? 0 : (b - d) * (i / (n - 1) - .5)], [l, o.hd, d]); } if (o.t === 'window') B(p.s, o.w, [o.x, o.sill - t / 2, 0], [o.w, t, b]); const out1 = p.osb || p.clad !== 'none'; if (o.t !== 'open' && !o.pr) { const q = op.find(q => q.id === o.id) || o; add(goodFor(q, out1), goodQty(q)); } if (out1 && kindIn(o) && !['garage', 'barn'].includes(o.t)) { add('flash', 2 * (o.w + o.h) * 1.15); add('seal', (o.w + o.h) / 20); } }
    const net = Math.max(0, L * H - op.reduce((s, o) => s + o.w * o.h, 0)); if (p.osb) { add('osb', net / 32 * 1.1); add('wrap', net * 1.1); } if (p.clad !== 'none') add('c_' + p.clad, net * 1.1); if (p.ins) add('ins', net); if (p.arm) add('arm', net / 32 * 1.1); const n = { none: 0, one: 1, both: 2 }[p.dry]; add('drywall', net * n / 32 * 1.1); add('mud', net * n * .01); if (p.pt) add('bolts', Math.ceil(L / 6) + 1); out.op = op;
  } else if (['gable', 'hip', 'shed'].includes(p.k)) {
    let L = p.l, W = p.w; if (p.k === 'hip' && L < W) { [L, W] = [W, L]; out.turn = true; }
    const k = slope(p.p), s = p.p / 12, t = thick(p.s), b = wide(p.s), oh = p.oh, up = { '2x6': '2x8', '2x8': '2x10', '2x10': '2x12' }[p.s] || p.s, rd = thick(up) / 2, H = W / 2 * s; let area;
    const raf = (yaw, lat, E, run, o = 0, sl = s, ov = oh, size = p.s) => { const u0 = E - run, u1 = E + ov, a = Math.atan(sl), len = (u1 - u0) / Math.cos(a), u = (u0 + u1) / 2, y = (E - u) * sl + b / 2 / Math.cos(a) - .02, c = Math.cos(yaw), n = Math.sin(yaw); B(size, len, [o + lat * c + u * n, y, -lat * n + u * c], [t, b, len], { rx: a, ry: yaw }); };
    const box = (x0, x1, y, z) => { alongX('2x6', x0, x1, y, z, false); };
    if (p.k === 'gable') {
      const R0 = p.e0 ? 0 : oh, R1 = p.e1 ? 0 : oh, xs = at(L, p.sp, t); if (R0 > .3) xs.push(-L / 2 - R0 + t / 2); if (R1 > .3) xs.push(L / 2 + R1 - t / 2); for (const x of xs) { raf(0, x, W / 2, W / 2 - rd); raf(Math.PI, -x, W / 2, W / 2 - rd); }
      if (p.truss) { const n = at(L, p.sp, t); m.forEach(q => { q.nc = true; }); for (const x of n) { B('2x4', W, [x, wide('2x4') / 2, 0], [thick('2x4'), wide('2x4'), W], { nc: true }); for (const a of [-1, 1]) { const u = W / 6, h = (W / 2 - u) * s, r = Math.hypot(u, h); B('2x4', r, [x, h / 2, a * u / 2], [thick('2x4'), r, wide('2x4')], { nc: true, rx: a * Math.atan2(u, h) }); } } add('truss', n.length * W); }
      else alongX(up, -L / 2 - R0, L / 2 + R1, H + b / 2 / Math.cos(Math.atan(s)) - wide(up) / 2, 0, false); for (const a of [-1, 1]) box(-L / 2 - R0, L / 2 + R1, -oh * s - .05, a * (W / 2 + oh + .06));
      if (p.ends) for (const a of [-1, 1]) for (const z of at(W, 16, t)) { const h = (W / 2 - Math.abs(z)) * s - .05; if (h > .4) B('2x4', h, [a * (L / 2 - wide('2x4') / 2), h / 2, z], [wide('2x4'), h, thick('2x4')]); }
      area = 2 * (W / 2 + oh) * k * (L + R0 + R1); add('drip', 2 * (L + R0 + R1) + 4 * (W / 2 + oh) * k); add('ties', at(L, p.sp, t).length * 2); if (p.ends) { add('osb', W * H / 32 * 1.15); add('c_' + (p.clad || 'siding'), W * H * 1.1); }
    } else if (p.k === 'hip') {
      const e = (L - W) / 2; for (const x of L - W > .3 ? at(L - W, p.sp, t) : [0]) { raf(0, x, W / 2, W / 2 - rd); raf(Math.PI, -x, W / 2, W / 2 - rd); } if (L - W > .3) alongX(up, -e, e, H + b / 2 / Math.cos(Math.atan(s)) - wide(up) / 2, 0, false);
      for (const a of [-1, 1]) { raf(a * Math.PI / 2, 0, W / 2, W / 2 - rd, a * e); for (const q of [1, 3]) raf(a * q * Math.PI / 4, 0, W / 2 * Math.SQRT2, W / 2 * Math.SQRT2 - rd * 1.4, a * e, s / Math.SQRT2, oh * Math.SQRT2, up); }
      for (let d0 = p.sp * IN; d0 < W / 2 - .3; d0 += p.sp * IN) for (const a of [-1, 1]) for (const c of [-1, 1]) { const x = a * (L / 2 - d0); raf(c > 0 ? 0 : Math.PI, c > 0 ? x : -x, W / 2, d0 - t); raf(a * Math.PI / 2, c * (W / 2 - d0), W / 2, d0 - t, a * e); }
      for (const a of [-1, 1]) { box(-L / 2 - oh, L / 2 + oh, -oh * s - .05, a * (W / 2 + oh + .06)); B('2x6', W + 2 * oh, [a * (L / 2 + oh + .06), -oh * s - .05 + wide('2x6') / 2, 0], [thick('2x6'), wide('2x6'), W + 2 * oh], { sp: true }); }
      area = (L + 2 * oh) * (W + 2 * oh) * k; add('drip', 2 * (L + W + 4 * oh)); add('ties', Math.ceil(2 * (L + W) / (p.sp * IN)));
    } else {
      const a = Math.atan(s), len = (W + 2 * oh) / Math.cos(a), R0 = p.e0 ? 0 : oh, R1 = p.e1 ? 0 : oh, xs = at(L, p.sp, t); if (R0 > .3) xs.push(-L / 2 - R0 + t / 2); if (R1 > .3) xs.push(L / 2 + R1 - t / 2); if (p.ends) { for (const e of [-1, 1]) for (const z of at(W, 16, t)) { const h = (W / 2 - z) * s - .05; if (h > .3) B('2x4', h, [e * (L / 2 - wide('2x4') / 2), h / 2, z], [wide('2x4'), h, thick('2x4')]); } add('osb', W * W * s / 32 * 1.15); add('c_' + (p.clad || 'siding'), W * W * s * 1.1); } for (const x of xs) B(p.s, len, [x, W / 2 * s + b / 2 / Math.cos(a) - .02, 0], [t, b, len], { rx: a });
      box(-L / 2 - R0, L / 2 + R1, -oh * s, W / 2 + oh + .06); box(-L / 2 - R0, L / 2 + R1, (W + oh) * s, -W / 2 - oh - .06); area = len * (L + R0 + R1); add('drip', 2 * (len + L + R0 + R1)); add('ties', at(L, p.sp, t).length * 2);
    }
    if (p.cj && !p.truss) for (const x of at(L, p.sp, t)) if (Math.abs(x) < L / 2 - .2) span(p, x + t, W, b, t, W);
    if (p.deck) add('deck', area / 32 * 1.1); if (p.cover !== 'none') { add('r_' + p.cover, area / 100 * 1.1); add('felt', area * 1.1); } if (p.ins) add('cins', L * W); if ((p.cj || p.truss) && p.ins) { add('cdry', L * W / 32 * 1.1); add('mud', L * W * .01); } out.area = area; out.L = L; out.W = W; out.H = H;
  } else if (p.k === 'board') { const t = thick(p.s), b = wide(p.s), a = p.tilt * Math.PI / 180; if (p.lay === 'upright') B(p.s, p.l, [0, p.l / 2, 0], [t, p.l, b]); else { const h = p.lay === 'flat' ? t : b, d = p.lay === 'flat' ? b : t; B(p.s, p.l, [0, h / 2 + Math.abs(Math.sin(a)) * p.l / 2, 0], [p.l, h, d], a ? { rz: a } : {}); } }
  else if (p.k === 'sheet') add({ ply: 'ply', osb: 'osbs', dry: 'drys' }[p.m], p.l * p.w / 32);
  else if (p.k === 'fit' && FIT[p.f][4] && !p.pr) add('f_' + p.f, STRETCHY.has(p.f) ? p.l : 1);
  return out;
}
/* Size of the box around a piece, before turning: length x, width z, bottom and top relative to its y */
function box(p) {
  const s = p.s && LUMBER[p.s]; if (KINDS[p.k].stage === 'yard') return yardBox(p);
  switch (p.k) {
    case 'slab': return [p.l, p.w, -Math.max(0, p.edge - p.t) * IN, p.t * IN]; case 'crawl': return [p.l, p.w, -p.depth - 8 * IN, p.h + thick('2x6t')]; case 'cwall': return [p.l, p.t * IN, 0, p.h + (p.plate ? thick('2x6t') : 0)]; case 'room': return [p.l, p.w, 0, .05]; case 'earth': return [p.l, p.w, 0, p.t * IN + p.soil]; case 'strip': return [p.l, p.w, 0, p.t * IN]; case 'pier': return [p.dia * IN, p.dia * IN, -p.depth, p.h];
    case 'floor': return [p.l, p.w, 0, wide(p.s) + (p.sub ? .75 * IN : 0)]; case 'beam': return [p.l, p.n * thick(p.s), 0, wide(p.s)]; case 'post': return [thick(p.s), wide(p.s), 0, p.h]; case 'stairs': return [p.w, (Math.ceil(p.h * 12 / 7.75 - 1e-9) - 1) * 10 * IN, 0, p.h]; case 'wall': return [p.l, wide(p.s), 0, p.h];
    case 'gable': return [p.l, p.w, 0, p.w / 2 * p.p / 12 + 1]; case 'hip': return [p.l, p.w, 0, Math.min(p.l, p.w) / 2 * p.p / 12 + 1]; case 'shed': return [p.l, p.w, 0, p.w * p.p / 12 + 1];
    case 'board': return p.lay === 'upright' ? [s[1] * IN, s[2] * IN, 0, p.l] : [p.l * Math.cos(p.tilt * Math.PI / 180), (p.lay === 'flat' ? s[2] : s[1]) * IN, 0, (p.lay === 'flat' ? s[1] : s[2]) * IN + Math.abs(Math.sin(p.tilt * Math.PI / 180)) * p.l];
    case 'sheet': return p.up ? [p.l, .06, 0, p.w] : [p.l, p.w, 0, .06]; case 'fit': { const [w, d, h] = fitSize(p); return [w, d, 0, h]; }
  }
}
const topOf = p => p.y + box(p)[3];
function area2(p) { const [l, w] = box(p), a = (p.r || 0) * Math.PI / 180, c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a)), X = (l * c + w * s) / 2, Z = (l * s + w * c) / 2; return { x0: p.x - X, x1: p.x + X, z0: p.z - Z, z1: p.z + Z }; }
const over = (a, b, e = .02) => { a = area2(a); b = area2(b); return a.x0 < b.x1 - e && b.x0 < a.x1 - e && a.z0 < b.z1 - e && b.z0 < a.z1 - e; };

/* Fit the cuts into boards you can buy. want = 'auto' or one stock length */
function pack(cuts, want) {
  const cs = cuts.slice().sort((a, b) => b - a), run = L => { const bins = []; for (const c of cs) { let i = -1, best = 1e9; for (let j = 0; j < bins.length; j++) { const r = bins[j].left - c; if (r >= -1e-6 && r < best) { best = r; i = j; } } if (i < 0) { const len = c <= L + 1e-6 ? L : STOCK.find(s => s >= c - 1e-6) || Math.ceil(c / 2 - 1e-6) * 2; bins.push({ len, left: len, cuts: [] }); i = bins.length - 1; } bins[i].left -= c + KERF; bins[i].cuts.push(c); } return bins; };
  const feet = b => b.reduce((s, x) => s + x.len, 0); if (want !== 'auto') return run(want); let best = null; for (const L of STOCK) { const b = run(L); if (!best || feet(b) < feet(best) - 1e-6) best = b; } return best || [];
}
/* The whole job: boards to buy, cut list, other goods, cost */
function bill(b) {
  if (!b.part) sizeHeaders(b); // a bill for part of a build keeps the sizes worked out for the whole of it
  const cuts = {}, q = {}, where = {}, warn = []; let boards = 0, sheets = 0, dry = 0;
  for (const p of b.pieces) {
    const { m, q: g } = parts(p); for (const k in g) q[k] = (q[k] || 0) + g[k]; boards += m.length; const st = KINDS[p.k].stage;
    for (const c of m) { if (c.nc) continue; const S = b.stock[c.s] > 0 ? b.stock[c.s] : 16, l = Math.round(c.l * 192) / 192, list = cuts[c.s] || (cuts[c.s] = []); (where[c.s] || (where[c.s] = {}))[st] = 1; if (c.sp && l > S) { let r = l; while (r > S + .01) { list.push(S); r -= S; } if (r > .05) list.push(r); } else { list.push(l); if (l > 20.01) warn.push(`${KINDS[p.k].label}: needs a ${LUMBER[c.s][0]} that is ${ftIn(l)} long. Lumber yards usually stop at 20 ft, so add a beam or wall in the middle.`); } }
  }
  for (const k of ['osb', 'subfloor', 'deck']) sheets += q[k] || 0; dry = (q.drywall || 0) + (q.cdry || 0); if (boards) q.nails = boards * 7 / 46; if (sheets) q.snails = sheets * 60 / 100; if (dry) q.screws = dry * 32 / 280;
  for (const p of b.pieces) if (p.lap && (p.k === 'floor' || p.cj && !p.truss)) { const hip = p.k === 'hip' && p.l < p.w, w = hip ? p.l : p.w, l = hip ? p.w : p.l; if (w > 16 && !midSupport(b, p, l, w, hip)) warn.push(p.k === 'floor' ? 'The floor frame is wide, so its joists meet in the middle. Put a beam or wall under the middle to hold them.' : 'The ceiling joists meet in the middle. Put a wall or beam under the middle of the roof to hold them.'); }
  for (const p of b.pieces) {
    if (p.k === 'earth') { const s = Math.min(p.l, p.w), turn = p.l < p.w; warn.push('A roof covered in earth is extremely heavy. An engineer must design the roof, walls and footings before anyone builds it.'); if (s > 16 && !midSupport(b, p, Math.max(p.l, p.w), s, turn)) warn.push('The concrete roof spans too far. Put a concrete wall under the middle.'); }
    if (p.k === 'cwall' && p.berm && p.op.length) warn.push('Earth is piled against a wall that has a door or window. Turn the earth off for that wall, or move the opening.');
  }
  for (const p of b.pieces) { if (p.k === 'rwall' && p.h > 4) warn.push('A retaining wall over 4 ft needs an engineer and a permit.'); if (p.k === 'porch' && p.h > 2.5 && !p.con && !p.rail) warn.push('A deck this high needs a railing. Turn the railing on.'); }
  if (b.pieces.some(p => p.k === 'pool' || p.f === 'gpool' || p.f === 'abovepool' && !p.pr) && !b.pieces.some(p => p.k === 'fence')) warn.push('Most towns require a fence with a gate that closes and latches itself around a pool. Call 811 before you dig.');
  for (const p of b.pieces) if (p.k === 'wall') for (const o of p.op) { const w = frameHole(o).w; if (p.ah && o.fr?.eng) warn.push(`The ${ftIn(w)} opening needs a beam sized by a lumber yard or an engineer. Tap it to see why.`); else if (!p.ah && tooSmall(b, p, o)) warn.push(`The header over a ${ftIn(w)} opening may be too small. Tap that wall and turn on Size it for me.`); }
  if (trapped(b).length) warn.push('A bedroom has no window big enough to climb out of in a fire. Tap one of its windows and pick Escape window, or a bigger size.');
  const F = b.fin || {}; if (F.floor || F.trim || F.paint) { // finishes follow the walls that have drywall
    const ws = b.pieces.filter(p => p.k === 'wall' && !p.pony && p.dry !== 'none'); let area = 0, ft = 0; for (const p of b.pieces) if ((p.k === 'slab' || p.k === 'floor' && p.sub) && ws.some(w => Math.abs(w.y - topOf(p)) < .3 && over(p, w))) area += p.l * p.w;
    for (const w of ws) { const n = w.dry === 'both' ? 2 : 1; ft += w.l * n; for (const o of w.op) ft += n * (o.t === 'window' ? 2 * (o.w + o.h) : (o.t === 'garage' ? 0 : 2 * o.h + o.w) - o.w); } if (F.floor && area) q['fl_' + F.floor] = area * 1.1; if (F.trim && ft > 0) q.trim = ft * 1.1; if (F.paint && dry) q.paint = dry * 32 / 1.1 * 2 / 350;
  }
  const lines = [], src = b.src || {}, price = (k, m, l) => { const o = b.prices[k]; return o ? [o[0], o[1], true] : [m, l, false]; }, packs = {}, picked = new Map(), unpriced = new Set();
  for (const p of b.pieces) if (p.k === 'fit') { if (p.pr) { const k = p.f + JSON.stringify(p.pr); picked.has(k) ? picked.get(k).n++ : picked.set(k, { p, n: 1 }); } else if (!FIT[p.f][4]) unpriced.add(FIT[p.f][0]); }
  for (const s in LUMBER) if (cuts[s]) { const bins = packs[s] = pack(cuts[s], b.stock[s] > 0 ? b.stock[s] : 'auto'), by = {}; for (const x of bins) by[x.len] = (by[x.len] || 0) + 1; const [mat, lab, own] = price(s, LUMBER[s][3], LUMBER[s][4]); for (const L of Object.keys(by).map(Number).sort((a, c) => a - c)) { const one = b.prices[s + '@' + L]; lines.push({ k: s, len: L, src: src[s + '@' + L], st: Object.keys(STAGES).find(k => where[s][k]), lumber: true, label: `${LUMBER[s][0]} × ${L} ft`, qty: by[L], unit: by[L] === 1 ? 'board' : 'boards', mat: one ? one[0] : mat * L, lab: (one ? one[1] : lab) * L, own: own || !!one }); } }
  for (const k in GOODS) if (q[k]) { const [st, label, unit, m, l] = GOODS[k], [mat, lab, own] = price(k, m, l), n = ['sheet', 'each'].includes(unit) ? Math.ceil(q[k] - 1e-6) : Math.ceil(q[k] * 10 - 1e-6) / 10; lines.push({ k, st, label, qty: n, unit: unit === 'each' ? '' : ['sheet', 'square', 'gallon'].includes(unit) && n !== 1 ? unit + 's' : unit, mat, lab, own, src: own ? src[k] : undefined }); }
  for (const { p, n } of picked.values()) lines.push({ k: 'f_' + p.f, pick: p.id, st: YARD.has(p.f) ? 'yard' : 'more', label: isAny(p) ? p.pr.name : FIT[p.f][0], qty: n, unit: '', mat: p.pr.price, lab: b.prices['f_' + p.f]?.[1] ?? FIT[p.f][5], own: true, src: p.pr });
  { const got = new Map(); for (const p of b.pieces) for (const o of p.op || []) if (o.pr) { const k = goodFor(o, isOut(p)), id = k + JSON.stringify(o.pr); got.has(id) ? got.get(id).n++ : got.set(id, { k, o, n: 1 }); } for (const { k, o, n } of got.values()) lines.push({ k, op: o.id, st: 'walls', label: GOODS[k][1], qty: n, unit: '', mat: o.pr.price, lab: (b.prices[k]?.[1] ?? GOODS[k][4]) * goodQty(o), own: true, src: o.pr }); }
  { const acc = new Map(); for (const p of b.pieces) for (const a of p.acc || []) { const k = a.name + a.price; acc.has(k) ? acc.get(k).n++ : acc.set(k, { p, a, n: 1 }); } let i = 0; for (const { p, a, n } of acc.values()) lines.push({ k: 'acc' + i++, pick: p.id, st: 'more', label: a.name, qty: n, unit: '', mat: a.price, lab: 0, own: a.price > 0, src: a }); }
  for (const x of b.extra) lines.push({ k: 'x_' + x.id, st: 'more', label: x.name, qty: x.qty, unit: '', mat: x.price, lab: 0, own: true, custom: x.id, src: x.store || x.url ? { store: x.store, url: x.url, date: x.date, ...(x.pic && { pic: x.pic }) } : undefined });
  for (const l of lines) { l.M = l.qty * l.mat; l.L = b.labour ? l.qty * l.lab : 0; l.total = l.M + l.L; }
  const work = (b.work || []).map(w => ({ ...w, total: w.hours ? w.hours * w.rate : w.rate })), M = lines.reduce((s, l) => s + l.M, 0), L = lines.reduce((s, l) => s + l.L, 0) + work.reduce((s, w) => s + w.total, 0), tax = M * b.tax / 100, fee = (M + L) * (b.fee || 0) / 100, spare = (M + L + tax) * b.spare / 100; return { work, fee, unpriced: [...unpriced], lines, cuts, packs, q, M, L, tax, spare, total: M + L + tax + spare + fee, warn: [...new Set(warn)], boards };
}
/* What a wall holds up: which row of the header table, and how wide the building is */
function wallLoad(b, p) {
  const top = topOf(p), up = b.pieces.filter(q => (q.k === 'floor' || ['gable', 'hip', 'shed', 'earth'].includes(q.k)) && q.y > top - .15 && over(p, q)), roofs = up.filter(q => q.k !== 'floor'), floors = up.filter(q => q.k === 'floor'), out = p.osb || p.clad !== 'none';
  if (roofs.some(q => q.k === 'earth')) return { row: 0, W: 40, eng: 'earth' }; const levels = new Set(floors.map(q => Math.round(q.y))).size;
  if (!up.length) { if (!out || p.pony) return { row: null, W: 0 }; const a = b.pieces.filter(q => q.k === 'wall' && Math.abs(q.y - p.y) < .5 && (q.osb || q.clad !== 'none') && (!p.g || q.g === p.g)).map(area2), X = Math.max(...a.map(q => q.x1)) - Math.min(...a.map(q => q.x0)), Z = Math.max(...a.map(q => q.z1)) - Math.min(...a.map(q => q.z0)), W = Math.min(X, Z); return { row: 0, W: W < 3 ? 24 : Math.min(36, W), guess: true }; }
  let edge = false, mid = false, W = 0; for (const q of up) {
    const turn = q.k === 'hip' && q.l < q.w, w = q.k === 'hip' ? Math.min(q.l, q.w) : q.w, l = q.k === 'hip' ? Math.max(q.l, q.w) : q.l, a = (q.r + (turn ? 90 : 0)) * Math.PI / 180, flat = Math.abs(Math.cos((p.r || 0) * Math.PI / 180 - a)) > .7, dz = Math.abs((p.x - q.x) * Math.sin(a) + (p.z - q.z) * Math.cos(a)); W = Math.max(W, q.gam ? gamWide(b, q) : w);
    if (q.k === 'hip') { if (flat ? dz > w / 2 - 1.5 : Math.abs((p.x - q.x) * Math.cos(a) - (p.z - q.z) * Math.sin(a)) > l / 2 - 1.5) edge = true; else if (flat && dz < 2 && q.lap && w > 16) mid = true; } else if (flat && dz > w / 2 - 1.5) edge = true; else if (flat && dz < 2 && w > 16 && q.lap && !q.truss && (q.k === 'floor' || q.cj)) mid = true;
  }
  if (!edge && !mid) return { row: null, W }; if (levels > 2) return { row: 4, W, eng: 'tall' }; if (!edge) return { row: levels > 1 ? 'in1' : 'in0', W, inside: true };
  const held = floors.every(q => midSupport(b, q, q.l, q.w)); return { row: levels ? levels * 2 - (held ? 1 : 0) : 0, W, inside: !out };
}
/* A barn roof is made of several pieces: its whole width counts */
function gamWide(b, q) { const a = b.pieces.filter(r => r.gam && r.g === q.g && !['wall', 'floor'].includes(r.k)).map(area2), x = Math.abs(Math.sin(q.r * Math.PI / 180)) > .7, [lo, hi] = x ? ['x0', 'x1'] : ['z0', 'z1']; return Math.max(...a.map(r => r[hi])) - Math.min(...a.map(r => r[lo])); }
const roomOver = (p, o) => p.h - 2 * thick(p.s) - o.sill - o.h;
/* Size every header, and the studs beside it, for what is on the wall now */
function sizeHeaders(b) { for (const p of b.pieces) if (p.k === 'wall' && p.op.length) { if (!p.ah) { for (const o of p.op) delete o.fr; continue; } const need = wallLoad(b, p); for (const o of p.op) o.fr = pickHeader(frameHole(o).w, need, roomOver(p, o), p.s, b.site); } return b; }
/* What was picked for one opening and why, in plain words */
function headerSay(b, p, o) {
  if (p.k !== 'wall') return 'This is a concrete wall. The steel and concrete over the opening need an engineer.'; const need = wallLoad(b, p), w = frameHole(o).w, holds = need.row === null ? 'This wall does not hold up the roof or a floor' : `This wall holds ${typeof need.row === 'string' ? need.row === 'in0' ? 'one floor or ceiling' : 'two floors' : ['the roof', 'the roof and a floor', 'the roof and a floor', 'the roof and two floors', 'the roof and two floors'][need.row]}`, wide1 = need.row === null ? '' : `, in a building ${ftIn(need.W)} wide${typeof need.row === 'string' ? '' : ` with up to ${b.site?.snow || 30} pounds of snow`}`, each = n => `${n} short ${n === 1 ? 'stud' : 'studs'}`;
  if (!p.ah) { const m = headerMax(p.hd, need, roomOver(p, o), b.site), bad = tooSmall(b, p, o, need); return `You picked a doubled ${LUMBER[p.hd][0]} header with one short stud on each side. ${holds}${wide1}. ${m ? bad ? `The code table allows that size up to ${ftIn(m.max)}${m.j > 1 ? ` and asks for ${m.j} short studs on each side` : ''}. Tap the wall and turn on Size it for me.` : 'That is big enough by the code table.' : need.row === null ? '' : 'The code table does not cover this one, so have it checked.'}`; }
  const f = o.fr || pickHeader(w, need, roomOver(p, o), p.s, b.site), L = LUMBER[f.s][0], what = f.flat ? `one ${L} laid flat` : f.n === 1 ? `one ${L}` : f.n === 2 ? `a doubled ${L}` : `${f.n} ${L} boards side by side`;
  if (f.eng) return `${{ earth: 'An earth roof is too heavy for a wood header', tall: 'More than two floors sit on this wall', wide: 'The building is wider than the code table covers', span: roomOver(p, o) < .6 ? 'There is not enough height above it for a big enough header. Lower the opening or make the wall taller' : 'It is too wide for normal boards' }[f.eng]}. The app drew ${what} so it is counted, but a lumber yard or engineer must size this beam.`;
  return `Header: ${what}, on ${each(f.j)} and ${f.k} full ${f.k === 1 ? 'stud' : 'studs'} at each end. ${holds}${wide1}${need.guess ? '. There is no roof yet, so this plans for one' : ''}.${f.max ? ` That size is good for openings up to ${ftIn(f.max)}.` : ''}`;
}
function tooSmall(b, p, o, need = wallLoad(b, p)) { if (need.row === null || need.guess) return false; if (need.eng) return true; const m = headerMax(p.hd, need, roomOver(p, o), b.site); return !!m && (m.max < frameHole(o).w - .02 || m.j > 1); }
/* Bedrooms with no window or outside door that a person could climb out of */
const opAt = (p, o) => { const a = p.r * Math.PI / 180; return [p.x + o.x * Math.cos(a), p.z - o.x * Math.sin(a)]; };
const openingsOf = (b, m) => b.pieces.filter(p => (p.k === 'wall' || p.k === 'cwall') && Math.abs(p.y - m.y) < 1).flatMap(p => p.op.filter(o => { const [x, z] = opAt(p, o), a = area2(m); return x > a.x0 - .8 && x < a.x1 + .8 && z > a.z0 - .8 && z < a.z1 + .8; }).map(o => ({ p, o })));
const isOut = p => p.k === 'cwall' ? p.proof : p.osb || p.clad !== 'none';
const trapped = b => b.pieces.filter(m => m.k === 'room' && m.use === 'bed' && !openingsOf(b, m).some(({ p, o }) => isOut(p) && canEscape(o, p.y)));
function midSupport(b, p, l, w, hip) {
  const along = Math.abs(Math.cos(((p.r || 0) + (hip ? 90 : 0)) * Math.PI / 180)) > .7, a = area2(p), mid = along ? (a.z0 + a.z1) / 2 : (a.x0 + a.x1) / 2; let got = 0;
  for (const q of b.pieces) { if (q === p || !['beam', 'wall', 'cwall', 'crawl', 'strip'].includes(q.k) || Math.abs(topOf(q) - p.y) > .1) continue; const c = area2(q), [s, e, u, v] = along ? [c.z0, c.z1, c.x0, c.x1] : [c.x0, c.x1, c.z0, c.z1]; if (q.k !== 'crawl' && s < mid + .5 && e > mid - .5) got += v - u; }
  return got > l * .6;
}
/* A new thing for the yard: a porch goes against the house, the rest on free ground beside it unless a place was given */
function newYard(b, k, at, o) {
  const { side, ...q0 } = o, p = { id: uid(), k, x: 0, z: 0, y: 0, r: 0, ...JSON.parse(JSON.stringify(KINDS[k].make)), ...q0 }, given = 'x' in o && 'z' in o, bases = b.pieces.filter(q => (q.k === 'floor' || q.k === 'slab') && topOf(q) > -1), low = bases.filter(q => topOf(q) < Math.min(...bases.map(topOf)) + 1), clear = (m, list, e = .1) => !list.some(q => { const r = area2(q); return m.x0 < r.x1 - e && r.x0 < m.x1 - e && m.z0 < r.z1 - e && r.z0 < m.z1 - e; });
  if (k === 'porch' && low.length && !given) {
    const h = largest(low), f = area2(h), all = ['front', 'back', 'right', 'left'], first = all.includes(side) ? side : 'front', others = b.pieces.filter(q => q !== h && ['floor', 'slab', 'porch', 'pool'].includes(q.k) && !(q.k !== 'porch' && q.k !== 'pool' && topOf(q) < -1)); if (!('h' in o)) p.h = Math.max(p.con ? .35 : .6, Math.min(8, topOf(h) - (p.con ? .1 : .04))); if (topOf(h) > 2.6 && !p.con) p.rail = true;
    for (const s of [first, ...all.filter(x => x !== first)]) { const X = s === 'right' || s === 'left', L = X ? f.z1 - f.z0 : f.x1 - f.x0, q = { ...p, l: 'l' in o ? p.l : Math.min(40, Math.max(6, L)), r: { front: 0, right: 90, back: 180, left: 270 }[s] }; q.x = X ? s === 'right' ? f.x1 + q.w / 2 : f.x0 - q.w / 2 : (f.x0 + f.x1) / 2; q.z = X ? (f.z0 + f.z1) / 2 : s === 'front' ? f.z1 + q.w / 2 : f.z0 - q.w / 2; if (clear(area2(q), others)) return q; }
  }
  if (k === 'porch' && !low.length && !('free' in o)) p.free = true; if (k === 'pool' && p.d2 < p.d1) p.d2 = p.d1; if (p.f === 'gpool') p.y = .1 - fitSize(p)[2]; if (given) return p;
  const solid = b.pieces.filter(q => q.k !== 'room' && !(q.k === 'fit' && !YARD.has(q.f)) && !(p.k === 'fit' && q.k === 'area' && q.sf !== 'asphalt')), house = b.pieces.filter(q => KINDS[q.k].stage !== 'yard' && !(q.k === 'fit' && YARD.has(q.f)) || q.k === 'porch'), a = house.length ? house.map(area2) : [], f = a.length ? { x0: Math.min(...a.map(q => q.x0)), x1: Math.max(...a.map(q => q.x1)), z0: Math.min(...a.map(q => q.z0)), z1: Math.max(...a.map(q => q.z1)) } : { x0: 0, x1: 0, z0: 0, z1: 0 };
  if (!solid.length) return p; const spun = k === 'fit' && !('r' in o), half = s => { if (spun) p.r = { front: 0, right: 90, back: 180, left: 270 }[s]; const m = area2(p); return [(m.x1 - m.x0) / 2, (m.z1 - m.z0) / 2]; }, cx = (f.x0 + f.x1) / 2, cz = (f.z0 + f.z1) / 2, g0 = k === 'pool' || /pool$/.test(p.f) ? 8 : k === 'area' ? 0 : 3, order = k === 'area' && !/asphalt|lawn/.test(p.sf) || /pool|hottub|fire|grill|kitchen|patio|lounge|umbrella/.test(p.f || k) ? ['back', 'right', 'left', 'front'] : ['front', 'right', 'back', 'left'];
  for (let gap = g0; gap < 120; gap += 4) for (const s of order) for (const d of [0, 6, -6, 12, -12, 20, -20, 30, -30]) { const [X, Z] = half(s); p.x = s === 'right' ? f.x1 + gap + X : s === 'left' ? f.x0 - gap - X : cx + d; p.z = s === 'front' ? f.z1 + gap + Z : s === 'back' ? f.z0 - gap - Z : cz + d; if (clear(area2(p), solid, gap ? -.05 : .02)) return p; }
  return p;
}
/* Where a new piece belongs */
function levelFor(b, k) {
  const tops = f => b.pieces.filter(f).map(topOf), max = a => a.length ? Math.max(...a) : null, st = KINDS[k].stage, base = p => KINDS[p.k].stage === 'base', walls = p => p.k === 'wall' || p.k === 'cwall', floors = p => p.k === 'floor' || p.k === 'slab';
  if (st === 'base') return KINDS[k].make.y; if (st === 'roof') return max(tops(walls)) ?? max(tops(p => floors(p) || base(p))) ?? 0; const f = max(tops(floors)), w = max(tops(walls));
  if (k === 'floor') return w ?? max(tops(p => base(p) || p.k === 'beam')) ?? 0; if (k === 'beam') { const c = max(tops(p => p.k === 'cwall')); return c === null ? max(tops(base)) ?? 0 : c - wide('2x10'); } if (k === 'post') return max(tops(p => base(p) && p.k !== 'cwall')) ?? 0; return f ?? max(tops(base)) ?? 0;
}
const largest = a => a.slice().sort((p, q) => q.l * q.w - p.l * p.w)[0];
function newPiece(b, k, at = { x: 0, z: 0 }, o = {}) {
  if (KINDS[k].stage === 'yard' || k === 'fit' && YARD.has(o.f)) return newYard(b, k, at, o);
  const mk = JSON.parse(JSON.stringify(KINDS[k].make)), p = { id: uid(), k, x: Math.round(at.x), z: Math.round(at.z), r: 0, ...mk, ...o }; if (!('y' in o)) p.y = levelFor(b, k);
  if (k === 'fit' && STRETCHY.has(p.f)) p.l = FIT[p.f][1]; if (k === 'fit' && !('y' in o)) { p.y += HANG[p.f] || 0; if (GUNS.has(p.f)) return seatGun(b, p); } const on = p => Math.abs(topOf(p) - y0) < .05, y0 = p.y;
  if (k === 'floor' || ['gable', 'hip', 'shed', 'earth'].includes(k)) { const under = b.pieces.filter(q => (q.k === 'wall' || q.k === 'cwall' || q.k === 'crawl' || q.k === 'floor') && on(q)); if (under.length) { const a = under.map(area2), X0 = Math.min(...a.map(q => q.x0)), X1 = Math.max(...a.map(q => q.x1)), Z0 = Math.min(...a.map(q => q.z0)), Z1 = Math.max(...a.map(q => q.z1)); if (X1 - X0 > 3 && Z1 - Z0 > 3) { p.x = (X0 + X1) / 2; p.z = (Z0 + Z1) / 2; p.l = X1 - X0; p.w = Z1 - Z0; if (k === 'gable' && p.w > p.l) { [p.l, p.w] = [p.w, p.l]; p.r = 90; } } } }
  if (k === 'earth' && !('y' in o)) { const c = b.pieces.filter(q => q.k === 'cwall' && q.plate && on(q)); if (c.length) { c.forEach(q => { q.plate = false; }); p.y = topOf(c[0]); } } // concrete sits straight on concrete
  if (k === 'post' && !('h' in o)) { const a = b.pieces.filter(q => q.y > p.y + 1), y = [a.filter(q => q.k === 'beam'), a.filter(q => q.k === 'floor')].find(q => q.length); if (y) p.h = Math.min(...y.map(q => q.y)) - p.y; }
  if (k === 'stairs' && !('h' in o)) { const a = b.pieces.filter(q => q.k === 'floor' && topOf(q) > p.y + 2).map(topOf); if (a.length) p.h = Math.min(...a) - p.y; }
  if (k === 'wall') p.pt = onConcrete(b, p);
  return p;
}
const onConcrete = (b, p) => b.pieces.some(q => ['slab', 'crawl', 'cwall', 'strip'].includes(q.k) && Math.abs(topOf(q) - p.y) < .05 && over(p, q));
function wallsAround(b, base, o = {}) {
  const k = o.k || 'wall', y = topOf(base), s = o.s || '2x6', t = k === 'cwall' ? (o.t || 8) * IN : wide(s), out = [], a = area2(base), l = a.x1 - a.x0, w = a.z1 - a.z0, cx = (a.x0 + a.x1) / 2, cz = (a.z0 + a.z1) / 2, mk = (x, z, r, len, op) => out.push(newPiece(b, k, { x: 0, z: 0 }, { x, z, r, y, l: len, ...(k === 'wall' && { s }), op, ...o }));
  mk(cx, cz + w / 2 - t / 2, 0, l, []); mk(cx, cz - w / 2 + t / 2, 180, l, []); mk(cx + l / 2 - t / 2, cz, 90, w - 2 * t, []); mk(cx - l / 2 + t / 2, cz, 270, w - 2 * t, []); return out;
}
/* A dug-in slab with concrete walls. Takes the place of low foundation walls when the house already has them */
function basement(b, o = {}, at = { x: 0, z: 0 }) {
  const old = largest(b.pieces.filter(p => p.k === 'crawl')), top = old ? topOf(old) - thick('2x6t') : 1, down = -(o.depth || 7), g = old || { x: at.x, z: at.z, r: 0, l: o.l || 32, w: o.w || 24 }, out = [];
  const slab = newPiece(b, 'slab', { x: 0, z: 0 }, { x: g.x, z: g.z, r: g.r, l: g.l, w: g.w, t: 4, edge: 14, y: down - 4 * IN }); out.push(slab, ...wallsAround(b, slab, { k: 'cwall', h: top - down }));
  if (old) for (const p of b.pieces.filter(p => p.k === 'pier' && over(old, p))) out.push(newPiece(b, 'post', { x: 0, z: 0 }, { x: p.x, z: p.z, y: down, h: topOf(p) - down })); b.pieces = [...out, ...b.pieces.filter(p => p !== old && !(old && p.k === 'pier' && over(old, p)))]; return out;
}
const OPEN_NEW = { door: { w: 3, h: 82 / 12, sill: 0 }, window: { w: 4, h: 4, sill: 34 / 12 }, garage: { w: 9, h: 7, sill: 0 }, barn: { w: 6, h: 82 / 12, sill: 0 }, open: { w: 5, h: 82 / 12, sill: 0 } };
Object.setPrototypeOf(OPEN_NEW, null);
function addOpening(p, t, kd) { // first clear spot, middle outwards
  const n = { id: uid(), t, ...OPEN_NEW[t] }; if (OPENKINDS[kd]?.[0] === t) { const [w, h] = holeFor(kd, OPENKINDS[kd][5][0]); Object.assign(n, { w, h, kd }); if (t === 'window') n.sill = Math.max(kd === 'transom' ? 82.5 / 12 : .3, Math.min(p.h - h - .9, 82.5 / 12 - h)); if (n.sill + h > p.h - .4) n.sill = Math.max(.3, p.h - h - .6); }
  const room = p.l - n.w - .6; if (room < 0) return null; if (p.k === 'cwall' && t === 'window' && p.y < -2) { n.w = 3; n.sill = 3.5; } n.h = Math.min(n.h, p.h - n.sill - .4); for (let i = 0; i <= room * 2; i++) { const x = (i % 2 ? 1 : -1) * Math.ceil(i / 2) * .5; if (Math.abs(x) <= room / 2 && p.op.every(o => Math.abs(o.x - x) > (o.w + n.w) / 2 + .5)) { n.x = x; p.op.push(n); return n; } } return null;
}
/* Anything floating, or sticking out with nothing below */
function floating(b) { return b.pieces.filter(p => { if (/base|yard/.test(KINDS[p.k].stage) || ['fit', 'board', 'sheet', 'room'].includes(p.k)) return false; if (Math.abs(p.y) < .05) return false; return !b.pieces.some(q => q !== p && Math.abs(topOf(q) - p.y) < .06 && over(p, q)); }); }
function dropDown(b, p) { const t = b.pieces.filter(q => q !== p && !['gable', 'hip', 'shed', 'room'].includes(q.k) && KINDS[q.k].stage !== 'more' && !['pool', 'fence', 'rwall'].includes(q.k) && over(p, q)).map(q => standOn(q) ?? topOf(q)); const lower = t.filter(v => v <= p.y + .01); return lower.length ? Math.max(...lower) : t.length ? Math.min(...t) : 0; }
/* Change how tall something is and carry everything standing on it */
function lift(b, ps, was) { const now = Math.max(...ps.map(topOf)), dy = now - was; if (Math.abs(dy) < 1e-6) return; for (const q of b.pieces) if (!ps.includes(q) && q.g === ps[0].g && q.y >= was - .05) q.y += dy; }

const EMPTY = () => ({ name: 'My build', pieces: [], stock: {}, prices: {}, extra: [], mods: {}, src: {}, fin: { floor: '', paint: false, trim: false }, work: [], fee: 0, quote: { biz: '', phone: '', client: '', note: '', show: 'full' }, labour: false, tax: 7, spare: 10, site: { snow: 30, wind: false } });
function starter(kind) {
  const b = EMPTY(), put = (k, o) => { const p = newPiece(b, k, { x: 0, z: 0 }, o); b.pieces.push(p); return p; };
  if (kind === 'shed') { b.name = 'Garden shed'; const s = put('slab', { l: 12, w: 10, edge: 8 }); const w = wallsAround(b, s, { s: '2x4', ins: false, dry: 'none' }); b.pieces.push(...w); addOpening(w[0], 'door'); addOpening(w[2], 'window'); put('gable', { s: '2x6', cj: false, ins: false }); }
  if (kind === 'garage') { b.name = 'Two-car garage'; const s = put('slab', { l: 24, w: 24 }); const w = wallsAround(b, s, { h: 9, s: '2x4', ins: false, dry: 'none' }); b.pieces.push(...w); const g = addOpening(w[0], 'garage'); g.w = 16; g.x = 0; addOpening(w[2], 'door'); addOpening(w[1], 'window'); put('gable', { ins: false, p: 5, truss: true, sp: 24, s: '2x4' }); }
  if (kind === 'house') { b.name = 'Small house'; put('crawl', { l: 32, w: 24 }); const y = topOf(b.pieces[0]) - wide('2x10'); for (const x of [-8, 0, 8]) put('pier', { x, h: y }); put('beam', { l: 30.6, y }); const f = put('floor', { y: topOf(b.pieces[0]) }); const w = wallsAround(b, f); b.pieces.push(...w); const dr = addOpening(w[0], 'door'); dr.x = 0; for (const x of [-10, 10]) w[0].op.push({ id: uid(), t: 'window', x, w: 5, h: 4, sill: 34 / 12 }); for (const x of [-10, 0, 10]) w[1].op.push({ id: uid(), t: 'window', x, w: 3, h: 4, sill: 34 / 12 }); addOpening(w[2], 'window'); addOpening(w[3], 'window'); const i = { s: '2x4', osb: false, clad: 'none', ins: false, dry: 'both' }; const a = put('wall', { ...i, l: 31, x: 0, z: 0 }); addOpening(a, 'door'); const c = put('wall', { ...i, l: 11.3, x: 4, z: -5.85, r: 90 }); addOpening(c, 'door'); put('gable', {}); }
  if (kind === 'basement') { const h = starter('house'); h.name = 'House with basement'; const [s, front, , right] = basement(h); addOpening(right, 'window'); const st = newPiece(h, 'stairs', { x: 0, z: 0 }, { x: -9, z: -6, y: topOf(s), r: 90 }); h.pieces.push(st); return h; }
  if (kind === 'inground') { b.name = 'In-ground house'; const s = put('slab', { l: 44, w: 28, edge: 18 }), w = wallsAround(b, s, { k: 'cwall', h: 9, t: 10, fur: true }); b.pieces.push(...w); for (const i of [1, 2, 3]) w[i].berm = true; const op = w[0].op; op.push({ id: uid(), t: 'door', x: 0, w: 3, h: 82 / 12, sill: 0 }); for (const x of [-16, -7, 7, 16]) op.push({ id: uid(), t: 'window', x, w: 6, h: 5, sill: 22 / 12 }); const m = put('cwall', { y: topOf(s), l: 42, x: 0, z: 0, h: 9, proof: false, foam: false }); m.op.push(...[-14, 0, 14].map(x => ({ id: uid(), t: 'door', x, w: 3, h: 82 / 12, sill: 0 }))); put('earth', {}); }
  return sizeHeaders(b);
}
/* Where a price came from. Only a plain https link is kept */
const source = r => ({ name: String(r.name ?? '').slice(0, 90), store: String(r.store ?? '').slice(0, 40), url: /^https:\/\/\S{1,500}$/.test(r.url) ? r.url : '', date: /^\d{4}-\d\d-\d\d$/.test(r.date) ? r.date : '', ...(typeof r.pic === 'string' && r.pic.length < 40000 && /^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(r.pic) && { pic: r.pic }) });
function cleanBuild(o) {
  const b = EMPTY(), n = (v, a, c, z) => typeof v !== 'boolean' && v !== null && v !== '' && isFinite(v) ? clamp(+v, a, c) : z; if (!o || typeof o !== 'object') return b; if (typeof o.name === 'string' && o.name.trim()) b.name = o.name.trim().slice(0, 40);
  const R = { l: [.25, 200], w: [.1, 200], h: [.1, 40], t: [2, 48], edge: [0, 60], depth: [0, 12], dia: [4, 48], p: [0, 24], oh: [0, 6], sp: [8, 48], n: [1, 6], tilt: [-89, 89], soil: [0, 6], hh: [6, 16], d1: [1, 12], d2: [1, 14], x: [-300, 300], z: [-300, 300], y: [-20, 100], r: [-3600, 3600] };
  b.pieces = (Array.isArray(o.pieces) ? o.pieces : []).slice(0, 800).filter(p => p && KINDS[p.k]).map(p => {
    const q = { id: String(p.id || uid()).replace(/\W/g, '').slice(0, 16) || uid(), k: p.k, x: 0, z: 0, y: 0, r: 0, ...JSON.parse(JSON.stringify(KINDS[p.k].make)), ...(p.k === 'fit' && { f: FIT[p.f] ? p.f : 'toilet', l: 10 }) };
    for (const f in R) if (f in q) q[f] = n(p[f], ...R[f], q[f]); for (const f in q) if (typeof q[f] === 'boolean' && typeof p[f] === 'boolean') q[f] = p[f]; for (const f in YARDOPT) if (f in q && YARDOPT[f].includes(p[f])) q[f] = p[f]; for (const f of ['s', 'hd']) if (f in q && LUMBER[p[f]]) q[f] = p[f]; q.r = ((q.r % 360) + 360) % 360;
    if (q.k === 'wall' || q.k === 'cwall') { if (q.k === 'wall') { if (p.clad === 'none' || CLAD[p.clad]) q.clad = p.clad; if (['none', 'one', 'both'].includes(p.dry)) q.dry = p.dry; } q.op = (Array.isArray(p.op) ? p.op : []).slice(0, 30).filter(a => a && OPEN_NEW[a.t]).map(a => ({ id: String(a.id || uid()).replace(/\W/g, ''), t: a.t, x: n(a.x, -100, 100, 0), w: n(a.w, 1, 40, 3), h: n(a.h, .5, 20, 4), sill: n(a.sill, 0, 20, 0), ...(a.t === 'door' && DOORS[a.st] ? { st: a.st } : kindIn(a) && { kd: a.kd }), ...(a.fl === true && { fl: true }), ...(a.gr === true && { gr: true }), ...(a.hs === 'l' && { hs: 'l' }), ...(isHex(a.fc) && { fc: a.fc }), ...(a.pr && typeof a.pr === 'object' && isFinite(parseFloat(a.pr.price)) && a.t !== 'open' && { pr: { ...source(a.pr), price: n(a.pr.price, 0, 1e6, 0), ...(a.pr.w > 0 && a.pr.h > 0 && { w: n(a.pr.w, 3, 480, 36), h: n(a.pr.h, 3, 240, 36) }) } }) })); if (q.k === 'wall') { q.ah = p.ah === true; const c = p.cc; if (c && typeof c === 'object' && [c.sx, c.sz].every(v => v === 1 || v === -1) && [c.cx, c.cz].every(v => Math.abs(v) <= 300) && c.n > 0 && c.n < 100) q.cc = { a: String(c.a).replace(/\W/g, '').slice(0, 16), b: String(c.b).replace(/\W/g, '').slice(0, 16), cx: +c.cx, cz: +c.cz, sx: c.sx, sz: c.sz, n: +c.n }; } }
    if (q.k === 'fit' && GUNS.has(q.f) && Array.isArray(p.acc)) { const a = p.acc.filter(x => x && typeof x === 'object' && x.name).slice(0, 24).map(x => ({ ...source(x), price: n(x.price, 0, 1e6, 0), slot: String(x.slot ?? '').slice(0, 40) })); if (a.length) q.acc = a; }
    if (q.k === 'fit' && typeof p.lk === 'string' && p.lk.trim()) q.lk = p.lk.trim().slice(0, 160); if (q.k === 'room' && /^(bath|half|bed|kitchen|living|laundry|gun|panic|other)$/.test(p.use)) q.use = p.use; if ('cover' in q && (p.cover === 'none' || ROOFING[p.cover])) q.cover = p.cover; if (['flat', 'edge', 'upright'].includes(p.lay) && 'lay' in q) q.lay = p.lay; if (['lo', 'hi', 'end', 'tie', 'leg'].includes(p.gam)) q.gam = p.gam; if (typeof p.g === 'string' && /^\w{1,16}$/.test(p.g)) q.g = p.g; for (const f of ['col', 'trim', 'wcol', 'ic']) if (typeof p[f] === 'string' && isHex(p[f])) q[f] = p[f]; if ('ends' in q && CLAD[p.clad]) q.clad = p.clad; if (['ply', 'osb', 'dry'].includes(p.m) && 'm' in q) q.m = p.m; if (q.k === 'fit' && p.pr && typeof p.pr === 'object' && !STRETCHY.has(q.f) && isFinite(parseFloat(p.pr.price))) { q.pr = { ...source(p.pr), price: n(p.pr.price, 0, 1e6, 0) }; for (const f of ['w', 'd', 'h']) if (p.pr[f] > 0) q.pr[f] = n(p.pr[f], .3, 900, 24); if (isHex(p.pr.col)) q.pr.col = p.pr.col; } return q;
  });
  for (const p of b.pieces) if (p.g && !Object.hasOwn(b.mods, p.g)) b.mods[p.g] = String(o.mods && Object.hasOwn(o.mods, p.g) ? o.mods[p.g] : 'Building').slice(0, 40);
  for (const s in LUMBER) if (STOCK.includes(o.stock?.[s])) b.stock[s] = o.stock[s]; const okKey = k => LUMBER[k] || GOODS[k] || (([s, l]) => LUMBER[s] && l > 0 && l <= 60)(k.split('@')); for (const k in o.src || {}) if (okKey(k) && o.src[k]) b.src[k] = source(o.src[k]); for (const k in o.prices || {}) if (okKey(k) && Array.isArray(o.prices[k])) b.prices[k] = [n(o.prices[k][0], 0, 1e6, 0), n(o.prices[k][1], 0, 1e6, 0)];
  b.extra = (Array.isArray(o.extra) ? o.extra : []).slice(0, 200).filter(Boolean).map(x => ({ id: String(x.id || uid()).replace(/\W/g, ''), name: String(x.name || 'Item').slice(0, 60), qty: n(x.qty, 0, 1e6, 1), price: n(x.price, 0, 1e6, 0), ...(({ store, url, date, pic }) => ({ store, url, date, ...(pic && { pic }) }))(source(x)) })); b.work = (Array.isArray(o.work) ? o.work : []).slice(0, 60).filter(Boolean).map(x => ({ id: String(x.id || uid()).replace(/\W/g, ''), name: String(x.name || 'Labor').slice(0, 60), hours: n(x.hours, 0, 1e5, 0), rate: n(x.rate, 0, 1e6, 0) })); b.fee = n(o.fee, 0, 60, 0); if (['vinyl', 'wood', 'carpet', 'tile'].includes(o.fin?.floor)) b.fin.floor = o.fin.floor; for (const k of ['paint', 'trim']) b.fin[k] = o.fin?.[k] === true; for (const [k, m] of [['biz', 60], ['phone', 40], ['client', 60], ['note', 800]]) b.quote[k] = String(o.quote?.[k] ?? '').slice(0, m); if (['full', 'split', 'total'].includes(o.quote?.show)) b.quote.show = o.quote.show; b.labour = o.labour === true; b.tax = n(o.tax, 0, 30, 7); b.spare = n(o.spare, 0, 60, 10); if ([50, 70].includes(o.site?.snow)) b.site.snow = o.site.snow; b.site.wind = o.site?.wind === true; return sizeHeaders(b);
}
if (typeof module !== 'undefined') module.exports = { DOORS, HANG, GUNS, SECRET, baseY, fitSize, source, STAGES, OPEN_NEW, slope, over, FIT, STRETCHY, wide, thick, LUMBER, GOODS, KINDS, STOCK, parts, box, topOf, area2, pack, bill, newPiece, wallsAround, addOpening, starter, cleanBuild, wallLoad, sizeHeaders, headerSay, trapped, isOut, openingsOf, roomOver, floating, dropDown, lift, EMPTY, levelFor, basement, IN };
