/* Construction takeoff, cost estimate, timeline and jobsite calculators.
   Default prices are round US planning figures, not quotes. Every one can be changed in the app. */
if (typeof module !== 'undefined') Object.assign(globalThis, require('./plan.js'), { cell: (g, x, z) => g[(z + 160) * 320 + x + 160] });

// key: [phase, label, unit, material $ per unit, labour $ per unit, finish? (scales with the quality setting)]
const BOOK = {
  clear: ['site', 'Clear and grade the site', 'sq ft', .15, .85], dig: ['site', 'Excavation', 'cu yd', 0, 32], util: ['site', 'Water, sewer and power hook-ups', 'job', 6000, 7000], bins: ['site', 'Waste containers', 'each', 550, 0],
  gravel: ['found', 'Gravel base, 4 in.', 'cu yd', 45, 25], concrete: ['found', 'Concrete, footings, walls and slabs', 'cu yd', 175, 145], rebar: ['found', 'Rebar, #4', 'ft', .85, .75], barrier: ['found', 'Vapour barrier', 'sq ft', .2, .15], piers: ['found', 'Timber piles or piers', 'each', 420, 520],
  studs: ['frame', 'Wall studs, 16 in. spacing', 'each', 5.5, 9], plates: ['frame', 'Top and bottom plates', 'ft', .85, 1.1], headers: ['frame', 'Doubled headers', 'ft', 4.5, 4], joists: ['frame', 'Floor joists, 16 in. spacing', 'ft', 3.4, 2.2], subfloor: ['frame', 'Subfloor sheets, 4×8', 'sheet', 34, 26], sheath: ['frame', 'Wall sheathing sheets, 4×8', 'sheet', 20, 22], rafters: ['frame', 'Rafters, 24 in. spacing', 'ft', 2.8, 3.4], roofdeck: ['frame', 'Roof sheathing sheets, 4×8', 'sheet', 24, 30], hardware: ['frame', 'Connectors, nails and adhesive', 'sq ft', 1.1, 0], stairs: ['frame', 'Staircase', 'each', 2200, 1800, 1],
  roofing: ['roof', 'Roofing', 'square', 0, 0], under: ['roof', 'Underlayment', 'square', 28, 22], drip: ['roof', 'Drip edge and flashing', 'ft', 1.6, 2.2], gutters: ['roof', 'Gutters and downspouts', 'ft', 5, 6],
  wrap: ['shell', 'House wrap', 'sq ft', .18, .25], cladA: ['shell', 'Exterior wall finish', 'sq ft', 0, 0], cladB: ['shell', 'Upper wall finish', 'sq ft', 0, 0], extpaint: ['shell', 'Exterior paint', 'gallon', 48, 190], window: ['shell', 'Windows', 'each', 520, 230, 1], frontdoor: ['shell', 'Front door', 'each', 1500, 550, 1], slider: ['shell', 'Sliding glass doors', 'each', 1700, 650, 1], garagedoor: ['shell', 'Garage doors with opener', 'each', 1700, 650, 1], exttrim: ['shell', 'Exterior trim', 'ft', 2.6, 3],
  plumb: ['mep', 'Plumbing points, pipe and labour', 'each', 420, 1050], heater: ['mep', 'Water heater', 'each', 1100, 750], hvac: ['mep', 'Heating and cooling', 'ton', 2900, 2300], duct: ['mep', 'Ductwork', 'sq ft', 1.4, 2.4], outlets: ['mep', 'Outlets and switches', 'each', 16, 85], lights: ['mep', 'Light points', 'each', 70, 110, 1], panel: ['mep', 'Electrical panel, 200 A', 'each', 950, 1500], wire: ['mep', 'Cable', 'ft', .75, .9],
  batts: ['inside', 'Wall insulation', 'sq ft', .85, .6], blown: ['inside', 'Ceiling insulation', 'sq ft', 1, .6], drywall: ['inside', 'Drywall sheets, 4×8', 'sheet', 15, 52], mud: ['inside', 'Joint compound', 'gallon', 6, 0], paint: ['inside', 'Interior paint, 2 coats', 'gallon', 40, 160], fwood: ['inside', 'Wood flooring', 'sq ft', 6, 4.5, 1], ftile: ['inside', 'Tile flooring', 'sq ft', 5, 9, 1], fcarpet: ['inside', 'Carpet', 'sq ft', 3.2, 1.4, 1], fconcrete: ['inside', 'Polished or sealed concrete', 'sq ft', 1.2, 3], fstone: ['inside', 'Stone flooring', 'sq ft', 12, 11, 1], walltile: ['inside', 'Bathroom wall tile', 'sq ft', 6, 13, 1], intdoor: ['inside', 'Interior doors', 'each', 230, 170, 1], base: ['inside', 'Baseboard and casing', 'ft', 1.9, 2.8, 1],
  cabinets: ['fit', 'Cabinets', 'ft', 330, 95, 1], counters: ['fit', 'Countertops', 'sq ft', 58, 28, 1], appliances: ['fit', 'Appliance set', 'each', 5200, 450, 1], toilet: ['fit', 'Toilets', 'each', 320, 230, 1], vanity: ['fit', 'Vanities and taps', 'each', 750, 380, 1], tub: ['fit', 'Tubs and showers', 'each', 1150, 850, 1], sink: ['fit', 'Kitchen sinks and taps', 'each', 520, 330, 1], fireplace: ['fit', 'Fireplaces', 'each', 3200, 2200, 1],
  porch: ['out', 'Porch and roof', 'sq ft', 34, 38], columns: ['out', 'Porch columns', 'each', 280, 220], balcony: ['out', 'Balcony', 'sq ft', 45, 55], deck: ['out', 'Deck', 'sq ft', 19, 21], pool: ['out', 'Swimming pool', 'sq ft', 95, 110], drive: ['out', 'Driveway and paths', 'sq ft', 5, 5], fence: ['out', 'Fence', 'ft', 16, 18], chimney: ['out', 'Chimney', 'ft', 190, 260], tower: ['out', 'Tower', 'sq ft', 130, 170], solar: ['out', 'Solar panels, 400 W', 'each', 480, 520], plants: ['out', 'Trees and planting', 'each', 140, 110],
};
const PHASES = { site: 'Site work', found: 'Foundation', frame: 'Framing', roof: 'Roof', shell: 'Walls, windows and doors', mep: 'Plumbing, electrical and air', inside: 'Interior finishes', fit: 'Kitchen, baths and fittings', out: 'Outside' };
const CLAD = { siding: ['Lap siding', 3.2, 4.8, 1], board: ['Board and batten', 4.2, 5.5, 1], brick: ['Brick', 9, 15], stone: ['Stone veneer', 17, 20], stucco: ['Stucco', 3.2, 7.5, 1], shingle: ['Wood shingle', 6.5, 8.5], log: ['Log siding', 9, 8], concrete: ['Board-formed concrete finish', 12, 17], metal: ['Metal panel', 7, 7], plain: ['Smooth panel', 4, 5, 1] };
const ROOFING = { shingle: ['Asphalt shingles', 130, 170], tile: ['Clay or concrete tile', 480, 520], metal: ['Standing-seam metal', 480, 470], thatch: ['Thatch', 1100, 1500], slate: ['Slate', 1100, 900], grass: ['Living roof', 1000, 800], plain: ['Flat roof membrane', 260, 330] };
const SHEET = 32, WASTE = 1.1;

function takeoff(d) {
  const an = analyse(d), H = d.height, nF = an.nF, q = {}, room = {}, add = (k, n) => { if (n > 0) q[k] = (q[k] || 0) + n; };
  const m = { floors: [], ext: 0, inner: 0, glass: 0 }, peri = [], area = [], openings = { win: 0, in: 0, slide: 0, garage: 0, front: 0 };
  let studs = 0, plates = 0, headers = 0, dry = 0, bathWall = 0, base = 0, outs = 0, cond = 0, garageA = 0, roofPlan = 0, eave = 0; const net = [0, 0];
  for (let f = 0; f < nF; f++) {
    const { g, runs } = an.floors[f], up = an.floors[f + 1]?.g; let A = 0, L = 0, I = 0;
    const own = {}; for (let z = an.b.z0; z < an.b.z1; z++) for (let x = an.b.x0; x < an.b.x1; x++) { const v = cell(g, x, z); if (!v) continue; A++; own[v] = (own[v] || 0) + 1; if (!(up && cell(up, x, z))) roofPlan++; }
    for (const v in own) { const r = d.rooms[v - 1]; room[r.id] = own[v]; if (r.type === 'garage') { garageA += own[v]; add('fconcrete', own[v]); } else { cond += own[v]; add('f' + (r.floorMat || (['bath', 'laundry'].includes(r.type) ? 'tile' : d.floorMat)), own[v] * WASTE); } dry += own[v]; }
    const wallOf = {};
    for (const r of runs) {
      const len = r.e - r.s, ext = !r.a || !r.b, hole = r.holes.reduce((s, h) => s + h.w * (h.y1 - h.y0), 0), doors = r.holes.filter(h => h.y0 === 0).reduce((s, h) => s + h.w, 0);
      studs += Math.ceil(len / (4 / 3)) + 1 + r.holes.length * 2 + (ext ? 1 : 0); plates += len * 3; headers += r.holes.reduce((s, h) => s + h.w + .5, 0);
      if (ext) { L += len; net[f ? 1 : 0] += len * (H + (f ? 1 : 0)) - hole; } else I += len;
      for (const v of [r.a, r.b]) if (v) { dry += len * H - hole; base += len - doors; wallOf[v] = (wallOf[v] || 0) + len; if (d.rooms[v - 1].type === 'bath') bathWall += len * 4; }
      for (const h of r.holes) { if (h.k in openings) openings[h.k]++; if (h.k === 'win' || h.k === 'slide') m.glass += h.w * (h.y1 - h.y0); }
    }
    for (const v in wallOf) outs += Math.ceil(wallOf[v] / 10) + 1; // about one outlet every 12 ft of wall, plus switches
    area.push(A); peri.push(L); m.ext += L; m.inner += I; m.floors.push({ area: A, ext: L, inner: I });
    if (!up) eave += L;
    if (up) for (const r of roofRects(d, an, f)) eave += Math.min(r.x1 - r.x0, r.z1 - r.z0) < 1 ? 0 : (r.x1 - r.x0 + r.z1 - r.z0);
  }
  // roof: plan area plus the overhang, stretched by the slope
  const p = d.pitch, sl = v => Math.sqrt(1 + v * v), factor = { gable: sl(p), hip: sl(p), aframe: sl(p), pagoda: sl(p) * 1.06, shed: sl(Math.min(p, .25)), butterfly: sl(Math.min(p, .3)), gambrel: 1.45, mansard: 1.5, barrel: 1.3, dome: 1.5, flat: 1, battlement: 1 }[d.roof];
  const reach = d.roof === 'aframe' ? 2.5 : d.overhang, roofA = (roofPlan + eave * reach + (d.roof === 'aframe' ? 2 * (an.b.z1 - an.b.z0) * ((d.base + nF * an.LH - 1) / p) : 0)) * factor;
  let gableA = 0; if (['gable', 'gambrel', 'barrel', 'aframe', 'shed', 'butterfly'].includes(d.roof)) { const rs = roofRects(d, an, nF - 1); rs.forEach((r, i) => { const s = Math.min(r.x1 - r.x0, r.z1 - r.z0), rise = d.roof === 'shed' ? s * Math.min(p, .25) : s / 2 * (d.roof === 'gambrel' ? .92 : d.roof === 'barrel' ? 1.2 : d.roof === 'butterfly' ? Math.min(p, .3) : p); gableA += s * rise / 2 * (i ? 1 : 2); }); }
  net[1] += gableA;
  const A0 = area[0], L0 = peri[0], onSlab = d.base < 1, stilts = d.base > 4.5, framed = area.slice(1).reduce((a, b) => a + b, 0) + (onSlab ? 0 : A0 - garageA);
  // ground
  add('clear', A0 * 2.5); add('util', 1); add('bins', Math.ceil((cond + garageA) / 700));
  const slabA = onSlab ? A0 : garageA, yd = cf => cf / 27; let conc = yd(slabA * 4 / 12);
  if (stilts) { const n = Math.ceil(A0 / 81) + Math.ceil(L0 / 18); add('piers', n); conc += yd(n * 3.14 * 1 * 3); add('dig', yd(n * 3.14 * 1.5 * 3.5)); }
  else { const wallH = onSlab ? 1.5 : d.base + 1.5; conc += yd(L0 * (16 / 12) * (8 / 12)) + yd(L0 * (8 / 12) * wallH); add('dig', yd(L0 * 2.5 * 2.5) + yd(slabA * .67)); add('rebar', L0 * 2 + L0 * 2); }
  add('rebar', slabA); add('gravel', yd(slabA * 4 / 12) * WASTE); add('barrier', (stilts ? 0 : A0) * WASTE); add('concrete', conc * 1.05);
  // frame
  add('studs', Math.ceil(studs * 1.05)); add('plates', plates * 1.05); add('headers', headers); add('joists', framed * .75 * WASTE + (framed ? (m.ext) : 0)); add('subfloor', framed / SHEET * WASTE); add('sheath', (net[0] + net[1]) / SHEET * WASTE); add('rafters', roofA / 2 * WASTE); add('roofdeck', roofA / SHEET * WASTE); add('hardware', cond + garageA); add('stairs', nF - 1);
  add('roofing', roofA / 100 * WASTE); add('under', roofA / 100 * WASTE); add('drip', eave); add('gutters', d.roof === 'gable' || d.roof === 'gambrel' ? eave * .6 : eave);
  add('wrap', (net[0] + net[1]) * WASTE); const oneClad = d.wallMat === d.wallMat2; add('cladA', (net[0] + (oneClad ? net[1] : 0)) * WASTE); if (!oneClad) add('cladB', net[1] * WASTE);
  add('extpaint', ((CLAD[d.wallMat][3] ? net[0] : 0) + (CLAD[d.wallMat2][3] ? net[1] : 0)) * 2 / 350);
  add('window', openings.win); add('frontdoor', openings.front); add('slider', openings.slide); add('garagedoor', openings.garage); add('exttrim', eave + openings.win * 14);
  // services
  const n = k => d.items.filter(i => i.k === k).length, types = t => d.rooms.filter(r => r.type === t).length, baths = types('bath'), kitchens = types('kitchen');
  const toilets = Math.max(n('toilet'), baths), vans = Math.max(n('vanity'), baths), tubs = Math.max(n('tub') + n('shower'), baths ? 1 : 0), laundry = types('laundry') || n('washer') ? 1 : 0;
  add('plumb', toilets + vans + tubs + kitchens * 2 + laundry + 2); add('heater', baths + kitchens ? Math.ceil(baths / 3) || 1 : 0); add('hvac', Math.max(1.5, Math.ceil(cond / 600 * 2) / 2)); add('duct', cond); add('outlets', outs); add('lights', d.rooms.reduce((s, r) => s + Math.max(1, Math.round(r.w * r.d / 90)), 0) + 3); add('panel', 1); add('wire', (cond + garageA) * 1.4);
  // inside
  add('batts', net[0] + net[1]); add('blown', roofPlan); add('drywall', dry / SHEET * WASTE); add('mud', dry * .01); add('paint', dry * 2 / 350); add('walltile', bathWall * WASTE); add('intdoor', openings.in); add('base', base * WASTE + (openings.in * 2 + openings.win + openings.slide) * 15);
  const cab = d.items.filter(i => i.k === 'counter' || i.k === 'island').reduce((s, i) => s + (i.k === 'counter' ? 6 * 1.6 : 6), 0) || kitchens * 16; add('cabinets', cab); add('counters', cab * 2.1); add('appliances', kitchens); add('sink', kitchens); add('toilet', toilets); add('vanity', vans); add('tub', tubs); add('fireplace', n('fireplace') || (d.chimney ? 1 : 0));
  // outside
  const sp = d.porch !== 'none' && porchSpan(d, an); if (sp) { add('porch', (sp.x1 - sp.x0) * sp.dp); add('columns', Math.max(2, Math.round((sp.x1 - sp.x0) / (sp.grand ? 7 : 9)) + 1) * (sp.grand ? 2.5 * nF : 1)); }
  if (d.balcony && nF > 1) add('balcony', 45); if (d.deck) add('deck', 240); if (d.pool) add('pool', 364);
  const gd = d.rooms.filter(r => r.type === 'garage' && r.f === 0).reduce((s, r) => s + r.w * 46, 0); add('drive', gd + (d.path ? 4.4 * 44 : 0));
  if (d.fence) add('fence', 2 * (an.b.x1 - an.b.x0 + 32) + 2 * (an.b.z1 - an.b.z0 + 58)); if (d.chimney) add('chimney', d.base + nF * an.LH + Math.min(26, 6 + p * 12)); add('tower', d.towers * 78 * (nF + .4)); if (d.solar) add('solar', 14); if (d.garden) add('plants', 12 + Math.round(d.trees / 5));
  return { q, m: { ...m, cond, garage: garageA, footprint: A0, roof: roofA, siding: net[0] + net[1], drywall: dry, windows: openings.win, baths, nF, room }, an };
}
const WHOLE = new Set(['each', 'sheet', 'job']);
function estimate(d) {
  const e = d.est || cleanEst(), t = takeoff(d), Q = { basic: .75, standard: 1, premium: 1.7 }[e.quality], lines = [], phase = {};
  for (const k in BOOK) {
    if (!t.q[k]) continue; let [ph, label, unit, mat, lab, fin] = BOOK[k];
    if (k === 'roofing') [label, mat, lab] = ROOFING[d.roofMat]; if (k === 'cladA') [label, mat, lab] = CLAD[d.wallMat]; if (k === 'cladB') { [label, mat, lab] = CLAD[d.wallMat2]; label += ', upper floors'; }
    if (k === 'window') { const each = t.m.glass / Math.max(1, t.m.windows); mat = Math.round(180 + each * 26); lab = Math.round(130 + each * 7); }
    const pk = k === 'roofing' ? 'roofing_' + d.roofMat : k === 'cladA' ? 'clad_' + d.wallMat : k === 'cladB' ? 'clad_' + d.wallMat2 : k, own = e.prices[pk] || [];
    // prices you type in are used exactly; defaults move with area and finish level
    mat = own[0] ?? mat * (fin ? Q : 1) * (1 + (e.region / 100 - 1) * .4); lab = own[1] ?? lab * e.region / 100;
    const qty = WHOLE.has(unit) ? Math.ceil(t.q[k] - 1e-6) : Math.ceil(t.q[k] * 10 - 1e-6) / 10, diy = !!e.diy[ph], M = qty * mat, L = diy ? 0 : qty * lab;
    lines.push({ k, pk, ph, label, unit, qty, mat, lab, M, L, total: M + L, own: own[0] != null || own[1] != null }); const p = phase[ph] || (phase[ph] = { M: 0, L: 0, work: 0, total: 0 }); p.M += M; p.L += L; p.work += qty * lab; p.total += M + L;
  }
  const M = lines.reduce((s, l) => s + l.M, 0), L = lines.reduce((s, l) => s + l.L, 0), tax = M * e.tax / 100, direct = M + L + tax, soft = direct * e.soft / 100, profit = (direct + soft) * e.profit / 100, contingency = (direct + soft + profit) * e.contingency / 100;
  return { ...t, lines, phase, M, L, tax, direct, soft, profit, contingency, total: direct + soft + profit + contingency };
}
/* Rough schedule: labour value divided by what one crew earns in a week, times 2.2 for inspections, drying and gaps between trades. */
function timeline(est) {
  const slack = 2.2, crew = { site: 11000, found: 11000, frame: 13000, roof: 11000, shell: 11000, mep: 13000, inside: 14000, fit: 9000, out: 11000 }, lap = { roof: .25, shell: .4, mep: .5, inside: .3, fit: .5, out: .7 }, out = []; let end = 0;
  for (const k in PHASES) { const p = est.phase[k]; if (!p) continue; const w = Math.max(1, Math.round(p.work * slack / crew[k])), start = Math.max(0, Math.round(end - w * (lap[k] || 0))); out.push({ k, label: PHASES[k], start, weeks: w }); end = Math.max(end, start + w); }
  return { rows: out, weeks: end };
}
function csv(d, est) {
  const c = v => { v = String(v); if (/^[=+\-@]/.test(v)) v = "'" + v; return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }, n = v => v.toFixed(2);
  const rows = [['Phase', 'Item', 'Quantity', 'Unit', 'Material each', 'Labour each', 'Material', 'Labour', 'Total'], ...est.lines.map(l => [PHASES[l.ph], l.label, l.qty, l.unit, n(l.mat), n(l.lab), n(l.M), n(l.L), n(l.total)]), [], ...[['Materials', est.M], ['Labour', est.L], ['Sales tax', est.tax], ['Design, permits and fees', est.soft], ['Builder overhead and profit', est.profit], ['Contingency', est.contingency], ['Total, land not included', est.total]].map(([a, b]) => ['', a, '', '', '', '', '', '', n(b)])];
  return [[d.name], ...rows].map(r => r.map(c).join(',')).join('\r\n');
}

/* ---------- feet-and-inches arithmetic ---------- */
function ftIn(ft, den = 16) { const neg = ft < 0; let n = Math.round(Math.abs(ft) * 12 * den); const f = Math.floor(n / (12 * den)); n -= f * 12 * den; const i = Math.floor(n / den); let a = n - i * den, b = den; while (a && a % 2 === 0) { a /= 2; b /= 2; } return (neg ? '-' : '') + (f ? f + "' " : '') + (i || !a ? i : '') + (a ? (i ? ' ' : '') + a + '/' + b : '') + '"'; }
/* Reads 12' 6 1/2" + 3.5ft × 2. Keeps track of length, area and volume. Returns {v, dim} in feet. */
function calc(text) {
  const s = text.replace(/[×x*]/gi, '*').replace(/[÷]/g, ':').replace(/[’′]/g, "'").replace(/[”″]|''/g, '"').replace(/−/g, '-'), U = { "'": 1, ft: 1, feet: 1, '"': 1 / 12, in: 1 / 12, yd: 3, m: 3.280839895, cm: .03280839895, mm: .003280839895 };
  let i = 0; const ws = () => { while (/\s/.test(s[i] || '')) i++; }, fail = m => { throw new Error(m); }, take = re => { ws(); const m = s.slice(i).match(re); if (m) { i += m[0].length; return m; } };
  const amount = () => { // 6 1/2, 6-1/2, 3/4 or 6.5
    let m = take(/^(\d+)[ -]+(\d+)\/(\d+)/); if (m) return +m[3] ? +m[1] + m[2] / m[3] : fail('A fraction cannot have 0 underneath');
    m = take(/^(\d+)\/(\d+)/); if (m) return +m[2] ? m[1] / m[2] : fail('A fraction cannot have 0 underneath'); m = take(/^(\d+\.?\d*|\.\d+)/); return m ? +m[1] : null; };
  const unit = () => { const m = take(/^(feet|ft|yd|mm|cm|in|m|'|")/i); return m && m[1].toLowerCase(); };
  const atom = () => {
    if (take(/^\(/)) { const v = sum(); take(/^\)/) || fail('A bracket is not closed'); return v; } if (take(/^-/)) { const v = atom(); return { v: -v.v, dim: v.dim }; } if (take(/^√/)) { const v = atom(); if (v.v < 0 || v.dim % 2) fail('√ needs an area or a plain number'); return { v: Math.sqrt(v.v), dim: v.dim / 2 }; }
    const a = amount(); if (a === null) fail('Enter a number'); const u = unit(); if (!u) return { v: a, dim: 0 }; let v = a * U[u];
    if (U[u] === 1) { const keep = i, b = amount(); if (b !== null) { const w = unit(); if (w === '"' || w === 'in' || !w && /^\s*($|[+*:)\-])/.test(s.slice(i))) v += b / 12; else i = keep; } } return { v, dim: 1 };
  };
  const prod = () => { let a = atom(); for (;;) { const o = take(/^[*:/]/); if (!o) return a; const b = atom(); if (o[0] === '*') a = { v: a.v * b.v, dim: a.dim + b.dim }; else { if (!b.v) fail('Cannot divide by 0'); a = { v: a.v / b.v, dim: a.dim - b.dim }; } } };
  function sum() { let a = prod(); for (;;) { const o = take(/^[+-]/); if (!o) return a; const b = prod(); if (a.dim !== b.dim) fail('Add lengths to lengths, areas to areas'); a = { v: o[0] === '+' ? a.v + b.v : a.v - b.v, dim: a.dim }; } }
  const r = sum(); ws(); if (i < s.length) fail('Cannot read “' + s.slice(i) + '”'); return r;
}
const f1 = v => (Math.round(v * 10) / 10).toLocaleString('en-US'), f2 = v => (Math.round(v * 100) / 100).toLocaleString('en-US'), up = v => Math.ceil(v - 1e-9).toLocaleString('en-US');
function describe({ v, dim }) { return dim === 0 ? [[f2(v), 'number']] : dim === 1 ? [[ftIn(v), 'feet and inches'], [f2(v), 'feet'], [f2(v * 12), 'inches'], [f2(v * .3048), 'metres']] : dim === 2 ? [[f2(v), 'square feet'], [f2(v / 9), 'square yards'], [f2(v * .09290304), 'square metres'], [f2(v / 43560), 'acres']] : dim === 3 ? [[f2(v), 'cubic feet'], [f2(v / 27), 'cubic yards'], [f2(v * .028316847), 'cubic metres'], [f2(v * 7.48051945), 'US gallons']] : [[f2(v), 'feet to the power ' + dim]]; }

/* ---------- jobsite calculators: fields [id, label, start value, unit], then the working ---------- */
const money = v => '$' + Math.round(v).toLocaleString('en-US');
const CALCS = {
  slab: ['Concrete slab', [['l', 'Length', 24, 'ft'], ['w', 'Width', 20, 'ft'], ['t', 'Thickness', 4, 'in'], ['x', 'Extra for waste', 10, '%']], v => { const c = v.l * v.w * v.t / 12 * (1 + v.x / 100); return [[f2(c / 27), 'cubic yards of concrete'], [up(c / .6), '80 lb bags'], [up(c / .45), '60 lb bags'], [f2(v.l * v.w * 4 / 12 / 27), 'cubic yards of gravel, 4 in. deep'], [up((Math.ceil(v.l / 1.5) + 1) * v.w + (Math.ceil(v.w / 1.5) + 1) * v.l), 'feet of rebar, 18 in. grid']]; }],
  footing: ['Footings and post holes', [['l', 'Footing length', 100, 'ft'], ['w', 'Footing width', 16, 'in'], ['t', 'Footing depth', 8, 'in'], ['n', 'Round holes', 0, ''], ['d', 'Hole width', 12, 'in'], ['h', 'Hole depth', 36, 'in']], v => { const c = v.l * v.w * v.t / 144 + v.n * Math.PI * (v.d / 24) ** 2 * v.h / 12; return [[f2(c / 27), 'cubic yards of concrete'], [up(c / .6), '80 lb bags'], [up(v.l * 2 * 1.1), 'feet of rebar, two rows with laps']]; }],
  wall: ['Stud wall', [['l', 'Wall length', 20, 'ft'], ['h', 'Wall height', 8, 'ft'], ['s', 'Stud spacing', 16, 'in'], ['o', 'Doors and windows', 1, ''], ['c', 'Corners', 2, '']], v => { const n = Math.ceil(v.l * 12 / v.s - 1e-9) + 1 + v.o * 2 + v.c * 2; return [[up(n), 'studs, with extras for openings and corners'], [up(v.l * 3), 'feet of plate, 1 bottom and 2 top'], [up(v.l * v.h / 32 * 1.1), 'sheathing sheets for one side'], [f1(v.l * v.h), 'square feet of wall']]; }],
  roof: ['Roof and rafters', [['l', 'Building length', 40, 'ft'], ['w', 'Building width', 28, 'ft'], ['p', 'Rise in inches per foot', 6, ''], ['o', 'Overhang', 1, 'ft'], ['s', 'Rafter spacing', 16, 'in']], v => { const k = Math.hypot(12, v.p) / 12, run = v.w / 2, a = (v.l + 2 * v.o) * (v.w + 2 * v.o) * k; return [[ftIn((run + v.o) * k), 'rafter length with overhang, before ridge deduction'], [ftIn(run * v.p / 12), 'ridge height above the wall'], [f1(Math.atan(v.p / 12) * 180 / Math.PI) + '°', 'roof angle'], [up((Math.ceil(v.l * 12 / v.s) + 1) * 2), 'rafters'], [f1(a), 'square feet of roof'], [f1(a / 100 * 1.1), 'squares of roofing with 10% waste'], [up(a * 1.1 / 100 * 3), 'bundles of shingles'], [up(a / 32 * 1.1), 'roof sheathing sheets'], [f2(Math.hypot(12 * Math.SQRT2, v.p)), 'inches of hip or valley per 12 in. of run']]; }],
  stairs: ['Stairs', [['h', 'Floor to floor', 108, 'in'], ['r', 'Tallest riser allowed', 7.75, 'in'], ['t', 'Tread depth', 10, 'in']], v => { const n = Math.ceil(v.h / v.r - 1e-9), run = (n - 1) * v.t; return [[n, 'risers'], [ftIn(v.h / n / 12), 'height of each riser'], [n - 1, 'treads'], [ftIn(run / 12), 'total run'], [ftIn(Math.hypot(v.h, run + v.t) / 12), 'stringer length'], [f1(Math.atan(v.h / n / v.t) * 180 / Math.PI) + '°', 'stair angle']]; }],
  drywall: ['Drywall', [['l', 'Room length', 14, 'ft'], ['w', 'Room width', 12, 'ft'], ['h', 'Ceiling height', 8, 'ft'], ['o', 'Doors and windows area', 35, 'sq ft']], v => { const a = 2 * (v.l + v.w) * v.h - v.o + v.l * v.w; return [[up(a / 32 * 1.1), 'sheets, 4×8, with 10% waste'], [up(a / 48 * 1.1), 'sheets, 4×12, with 10% waste'], [f1(a * .01), 'gallons of joint compound'], [up(a * 1.1), 'screws, about'], [up(a * .38), 'feet of tape']]; }],
  paint: ['Paint', [['l', 'Room length', 14, 'ft'], ['w', 'Room width', 12, 'ft'], ['h', 'Ceiling height', 8, 'ft'], ['o', 'Doors and windows area', 35, 'sq ft'], ['c', 'Coats', 2, ''], ['g', 'Coverage per gallon', 350, 'sq ft']], v => { const a = 2 * (v.l + v.w) * v.h - v.o; return [[f1(a * v.c / v.g), 'gallons for the walls'], [f1(v.l * v.w * v.c / v.g), 'gallons for the ceiling'], [f1(a), 'square feet of wall']]; }],
  floor: ['Flooring and tile', [['l', 'Room length', 14, 'ft'], ['w', 'Room width', 12, 'ft'], ['a', 'Tile length', 12, 'in'], ['b', 'Tile width', 24, 'in'], ['x', 'Extra for waste', 10, '%'], ['p', 'Price per sq ft', 5, '$']], v => { const a = v.l * v.w * (1 + v.x / 100); return [[f1(a), 'square feet to buy'], [up(a * 144 / v.a / v.b), 'tiles'], [money(a * v.p), 'material cost'], [f1(2 * (v.l + v.w)), 'feet of baseboard before doors']]; }],
  brick: ['Brick and block', [['l', 'Wall length', 20, 'ft'], ['h', 'Wall height', 8, 'ft'], ['o', 'Openings area', 20, 'sq ft']], v => { const a = Math.max(0, v.l * v.h - v.o); return [[up(a * 6.86 * 1.05), 'modular bricks, 5% waste'], [up(a * 6.86 * 1.05 / 125), 'bags of mortar mix, 80 lb, for brick (about)'], [up(a * 1.125 * 1.05), 'concrete blocks, 8×8×16'], [f1(a), 'square feet of wall']]; }],
  deck: ['Deck', [['l', 'Length', 16, 'ft'], ['w', 'Depth from house', 12, 'ft'], ['b', 'Board width', 5.5, 'in'], ['g', 'Gap', .125, 'in'], ['s', 'Joist spacing', 16, 'in']], v => { const n = Math.ceil(v.w * 12 / (v.b + v.g)); return [[n, 'rows of boards'], [up(n * v.l * 1.1), 'feet of decking with 10% waste'], [Math.ceil(v.l * 12 / v.s) + 1, 'joists'], [up(n * (Math.ceil(v.l * 12 / v.s) + 1) * 2), 'screws']]; }],
  fill: ['Gravel, soil and mulch', [['l', 'Length', 30, 'ft'], ['w', 'Width', 10, 'ft'], ['d', 'Depth', 3, 'in'], ['t', 'Tons per cubic yard', 1.4, '']], v => { const y = v.l * v.w * v.d / 12 / 27; return [[f2(y), 'cubic yards'], [f2(y * v.t), 'tons'], [up(y * 27 / 2), 'bags, 2 cubic feet']]; }],
  board: ['Lumber', [['n', 'Pieces', 10, ''], ['t', 'Thickness', 2, 'in'], ['w', 'Width', 6, 'in'], ['l', 'Length', 12, 'ft'], ['p', 'Price per board foot', 1.2, '$']], v => { const b = v.n * v.t * v.w * v.l / 12; return [[f1(b), 'board feet'], [f1(v.n * v.l), 'linear feet'], [money(b * v.p), 'cost']]; }],
  square: ['Diagonal and square-up', [['a', 'Side A', 12, 'ft'], ['b', 'Side B', 16, 'ft']], v => { const h = Math.hypot(v.a, v.b); return [[ftIn(h), 'diagonal; equal diagonals mean square corners'], [f2(v.a * v.b), 'square feet'], [ftIn(2 * (v.a + v.b)), 'perimeter'], [f1(Math.atan2(v.a, v.b) * 180 / Math.PI) + '°', 'angle opposite side A']]; }],
  loan: ['Loan payment', [['a', 'Total cost', 400000, '$'], ['d', 'Down payment', 20, '%'], ['r', 'Yearly interest', 6.5, '%'], ['y', 'Years', 30, '']], v => { const P = v.a * (1 - v.d / 100), r = v.r / 1200, n = v.y * 12, m = r ? P * r / (1 - (1 + r) ** -n) : P / n; return [[money(m), 'each month, before tax and insurance'], [money(P), 'borrowed'], [money(m * n - P), 'total interest'], [money(v.a - P), 'down payment']]; }],
};
if (typeof module !== 'undefined') module.exports = { takeoff, estimate, timeline, csv, calc, ftIn, describe, CALCS, BOOK, CLAD, ROOFING };
