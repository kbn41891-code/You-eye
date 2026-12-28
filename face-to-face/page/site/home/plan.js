/* Design data and floor-plan logic. No drawing here, so it can be tested in Node.
   Units are feet. x runs left to right, z runs back to front (+z is the street), y is up. */
const PICK = {
  wallMat: ['siding', 'board', 'brick', 'stone', 'stucco', 'shingle', 'log', 'concrete', 'metal', 'plain'],
  roof: ['gable', 'hip', 'flat', 'shed', 'butterfly', 'gambrel', 'mansard', 'barrel', 'pagoda', 'dome', 'aframe', 'battlement'],
  roofMat: ['shingle', 'tile', 'metal', 'thatch', 'slate', 'grass', 'plain'],
  window: ['grid', 'plain', 'wide', 'tall', 'glasswall', 'arched', 'diamond', 'slit'],
  porch: ['none', 'entry', 'full', 'grand'],
  columns: ['square', 'round', 'timber'],
  place: ['meadow', 'forest', 'mountains', 'desert', 'beach', 'snow', 'lake', 'mars'],
  shape: ['compact', 'wide', 'deep', 'L', 'U'],
  floorMat: ['wood', 'tile', 'carpet', 'concrete', 'stone'],
};
const FLAGS = ['shutters', 'timber', 'chimney', 'balcony', 'garden', 'path', 'fence', 'pool', 'deck', 'solar'];
const COLORS = ['wallCol', 'wallCol2', 'roofCol', 'trim', 'door', 'shutterCol', 'paint', 'accent', 'wood', 'fabric'];
const NUMS = { pitch: [.1, 1.8], overhang: [0, 6], height: [8, 16], base: [0, 10], towers: [0, 4], trees: [0, 40], time: [0, 24] };

const BASE = {
  name: 'My home', style: 'farmhouse', shape: 'compact',
  wallMat: 'siding', wallCol: '#f4f2ec', wallMat2: 'siding', wallCol2: '#f4f2ec',
  roof: 'gable', roofMat: 'shingle', roofCol: '#4b4e55', pitch: .6, overhang: 1.5,
  trim: '#ffffff', door: '#a33a2a', window: 'grid', shutterCol: '#2f3e4e', height: 9, base: 1.5,
  porch: 'none', columns: 'square', towers: 0,
  shutters: false, timber: false, chimney: false, balcony: false, garden: true, path: true, fence: false, pool: false, deck: false, solar: false,
  place: 'meadow', time: 10, trees: 14,
  paint: '#f3eee4', floorMat: 'wood', wood: '#9c6b43', accent: '#c4553a', fabric: '#8896a3',
};
const same = (m, c) => ({ wallMat: m, wallCol: c, wallMat2: m, wallCol2: c });
const STYLES = {
  modern: { label: 'Modern', ...same('stucco', '#f5f5f3'), wallMat2: 'board', wallCol2: '#8a5a38', roof: 'flat', roofMat: 'plain', roofCol: '#3b3d40', overhang: 2.5, trim: '#26282b', door: '#d9822b', window: 'glasswall', height: 10, base: .5, porch: 'entry', pool: true, deck: true, balcony: true, paint: '#f7f7f5', wood: '#b58a5e', accent: '#d9822b', fabric: '#6d7278' },
  farmhouse: { label: 'Farmhouse', ...same('board', '#f7f5ef'), roof: 'gable', roofMat: 'metal', roofCol: '#33373c', pitch: .85, trim: '#2a2c2f', door: '#8f2f25', porch: 'full', chimney: true, fence: true, accent: '#4f6b57' },
  craftsman: { label: 'Craftsman', ...same('shingle', '#6f7f5f'), wallMat: 'siding', roofCol: '#5a4636', pitch: .45, overhang: 3, trim: '#efe3c8', door: '#8a4a22', porch: 'full', columns: 'square', chimney: true, wood: '#7a4a28', accent: '#b5642c', fabric: '#8c7a55' },
  victorian: { label: 'Victorian', ...same('siding', '#8e6f9e'), wallMat2: 'shingle', wallCol2: '#c98fa3', roofMat: 'slate', roofCol: '#3f4154', pitch: 1.2, trim: '#fff4e2', door: '#6b2140', window: 'tall', height: 11, base: 3, porch: 'full', columns: 'round', towers: 1, chimney: true, fence: true, paint: '#d9c6cf', wood: '#5c3420', accent: '#8d2f4c', fabric: '#5f4a78' },
  colonial: { label: 'Colonial', ...same('brick', '#a4553f'), roof: 'hip', roofMat: 'slate', roofCol: '#4a4d55', pitch: .55, overhang: 1, door: '#1f2c3d', shutters: true, shutterCol: '#1f2c3d', porch: 'entry', columns: 'round', chimney: true, paint: '#e4e0d0', wood: '#6e4326', accent: '#2f4a6b' },
  tudor: { label: 'Tudor', ...same('stucco', '#efe4cb'), wallMat: 'brick', wallCol: '#8e4a36', roofMat: 'slate', roofCol: '#4f4238', pitch: 1.25, overhang: 1.2, trim: '#40291b', door: '#4a2c18', window: 'diamond', timber: true, chimney: true, porch: 'entry', columns: 'timber', paint: '#efe2c6', wood: '#4a2c18', accent: '#7d2b22' },
  mediterranean: { label: 'Mediterranean', ...same('stucco', '#f0d9b0'), roof: 'hip', roofMat: 'tile', roofCol: '#b8562f', pitch: .4, overhang: 2, trim: '#fff3dc', door: '#5b3820', window: 'arched', height: 10, porch: 'full', columns: 'round', pool: true, balcony: true, towers: 1, place: 'beach', floorMat: 'tile', paint: '#f8ecd4', accent: '#2c6f8f' },
  midcentury: { label: 'Mid-century', ...same('board', '#9a5d34'), wallMat: 'stone', wallCol: '#c0ae95', roof: 'butterfly', roofMat: 'plain', roofCol: '#e9e6dd', pitch: .22, overhang: 4, trim: '#2f2b27', door: '#e08a1e', window: 'glasswall', base: .5, pool: true, place: 'desert', wood: '#a2643a', accent: '#e08a1e', fabric: '#3f7f7a' },
  aframe: { label: 'A-frame', ...same('board', '#7c4a2a'), shape: 'deep', roof: 'aframe', roofMat: 'shingle', roofCol: '#2f3a36', pitch: 1.7, trim: '#2b221b', door: '#c8472b', window: 'glasswall', deck: true, chimney: true, place: 'forest', trees: 30, paint: '#d8b98f', accent: '#c8472b' },
  cottage: { label: 'Storybook', ...same('stone', '#d3c1a1'), wallMat2: 'stucco', wallCol2: '#f3e3c2', roof: 'gable', roofMat: 'thatch', roofCol: '#a8854f', pitch: 1.25, overhang: 2, trim: '#6b4427', door: '#3f7a5a', window: 'diamond', shutters: true, shutterCol: '#3f7a5a', chimney: true, fence: true, height: 8, base: .5, paint: '#f7ecd2', accent: '#d2798a', fabric: '#7fa08a' },
  japanese: { label: 'Japanese', ...same('stucco', '#f2ead8'), roof: 'pagoda', roofMat: 'tile', roofCol: '#3c444a', pitch: .75, overhang: 4, trim: '#3b2618', door: '#5a3a22', window: 'grid', timber: true, porch: 'full', columns: 'timber', base: 2, place: 'lake', paint: '#f5efdf', wood: '#6e4a2c', accent: '#a63a2b', fabric: '#b8ae93' },
  castle: { label: 'Castle', ...same('stone', '#a9a59c'), roof: 'battlement', roofMat: 'plain', roofCol: '#6f6b64', overhang: 0, trim: '#7d786e', door: '#4c2d18', window: 'slit', height: 13, base: 1, towers: 4, place: 'mountains', garden: false, floorMat: 'stone', paint: '#c9c2b4', wood: '#4c2d18', accent: '#8a1f2b', fabric: '#6b2a3a' },
  cabin: { label: 'Log cabin', ...same('log', '#9a6436'), roofMat: 'metal', roofCol: '#3f5a48', pitch: .8, overhang: 2.5, trim: '#5b3a1f', door: '#3f5a48', window: 'plain', porch: 'full', columns: 'timber', chimney: true, place: 'snow', trees: 28, paint: '#c99b66', wood: '#7a4a26', accent: '#a8322a', fabric: '#6b5a48' },
  barn: { label: 'Barn', ...same('board', '#96291f'), roof: 'gambrel', roofMat: 'metal', roofCol: '#6f757b', trim: '#ffffff', door: '#ffffff', window: 'plain', height: 11, fence: true, garden: false, accent: '#96291f' },
  chateau: { label: 'Château', ...same('stone', '#e6dac0'), shape: 'U', roof: 'mansard', roofMat: 'slate', roofCol: '#4c5666', overhang: .8, trim: '#fbf5e6', door: '#2f4a6b', window: 'tall', height: 12, base: 2.5, towers: 2, chimney: true, balcony: true, floorMat: 'stone', paint: '#ece4d2', accent: '#b08a3e', fabric: '#90a3b8' },
  adobe: { label: 'Adobe', ...same('stucco', '#c98a5c'), roof: 'flat', roofMat: 'plain', roofCol: '#a9704a', overhang: 0, trim: '#6b4427', door: '#2a8c8c', window: 'plain', porch: 'entry', columns: 'timber', place: 'desert', floorMat: 'tile', paint: '#eed2b0', accent: '#2a8c8c', fabric: '#b0543a' },
  beach: { label: 'Beach house', ...same('siding', '#a9d3da'), roof: 'hip', roofMat: 'metal', roofCol: '#dfe5e6', pitch: .5, overhang: 2.5, door: '#ef7f5c', window: 'wide', base: 7, porch: 'full', deck: true, place: 'beach', shutters: true, shutterCol: '#ffffff', paint: '#f2f8f7', wood: '#c9a77a', accent: '#ef7f5c', fabric: '#6fb0bd' },
  greek: { label: 'Greek revival', ...same('plain', '#fbfaf5'), roofCol: '#77797c', pitch: .4, overhang: 1, door: '#22252a', window: 'tall', height: 12, base: 3, porch: 'grand', columns: 'round', chimney: true, shutters: true, shutterCol: '#2d4038', paint: '#efece0', accent: '#b08a3e' },
  brutalist: { label: 'Brutalist', ...same('concrete', '#a9a7a2'), roof: 'flat', roofMat: 'plain', roofCol: '#8d8b86', overhang: 4, trim: '#33332f', door: '#c93a1f', window: 'wide', height: 11, base: 3, floorMat: 'concrete', paint: '#cfcdc7', accent: '#c93a1f', wood: '#8a5a38', fabric: '#50504c' },
  future: { label: 'Space age', ...same('metal', '#eef1f4'), roof: 'dome', roofMat: 'plain', roofCol: '#dfe6ec', overhang: 1.5, trim: '#4a5560', door: '#ff6a2b', window: 'wide', base: 4, place: 'mars', trees: 0, garden: false, solar: true, towers: 1, floorMat: 'concrete', paint: '#f2f5f8', accent: '#ff6a2b', fabric: '#8fa6bb' },
  hobbit: { label: 'Earth shelter', ...same('stone', '#b7a383'), roof: 'barrel', roofMat: 'grass', roofCol: '#6f9a45', overhang: 2, trim: '#6b4427', door: '#2f7a4a', window: 'arched', height: 8, base: 0, chimney: true, fence: true, paint: '#f0dcb0', wood: '#8a5a30', accent: '#c78a2b', fabric: '#6d8a4c' },
};
const PLANS = { // starter room lists: [name, type, square feet, floor]
  small: [['Living', 'living', 220], ['Kitchen', 'kitchen', 130], ['Bedroom', 'bedroom', 150], ['Bath', 'bath', 60]],
  medium: [['Entry', 'entry', 80], ['Living', 'living', 280], ['Kitchen', 'kitchen', 200], ['Dining', 'dining', 160], ['Office', 'office', 120], ['Bath', 'bath', 50],
    ['Main bedroom', 'bedroom', 230, 1], ['Main bath', 'bath', 90, 1], ['Bedroom 2', 'bedroom', 150, 1], ['Bedroom 3', 'bedroom', 150, 1], ['Bath 2', 'bath', 65, 1]],
  ranch: [['Entry', 'entry', 80], ['Living', 'living', 320], ['Kitchen', 'kitchen', 220], ['Dining', 'dining', 170], ['Main bedroom', 'bedroom', 230], ['Main bath', 'bath', 90], ['Bedroom 2', 'bedroom', 150], ['Bath 2', 'bath', 60], ['Garage', 'garage', 460]],
  grand: [['Great hall', 'entry', 220], ['Living', 'living', 420], ['Kitchen', 'kitchen', 300], ['Dining', 'dining', 280], ['Library', 'office', 220], ['Family room', 'family', 320], ['Bath', 'bath', 70],
    ['Main suite', 'bedroom', 380, 1], ['Main bath', 'bath', 150, 1], ['Bedroom 2', 'bedroom', 220, 1], ['Bedroom 3', 'bedroom', 220, 1], ['Bedroom 4', 'bedroom', 200, 1], ['Bath 2', 'bath', 90, 1]],
};
const STARTER = { modern: 'medium', midcentury: 'ranch', aframe: 'small', cottage: 'small', cabin: 'small', castle: 'grand', chateau: 'grand', greek: 'medium', adobe: 'ranch', hobbit: 'small', japanese: 'ranch', brutalist: 'ranch', future: 'small', beach: 'small', craftsman: 'ranch' };

const TYPES = { // hub: how good the room is to walk through; tint: colour on the plan
  entry: { label: 'Entry', hub: 9, tint: '#f2d9a8' }, hall: { label: 'Hall', hub: 10, tint: '#e9e4da' },
  living: { label: 'Living room', hub: 8, tint: '#f6c79b' }, family: { label: 'Family room', hub: 8, tint: '#f3b79c' },
  kitchen: { label: 'Kitchen', hub: 7, tint: '#f7dd72' }, dining: { label: 'Dining room', hub: 7, tint: '#f0cd8a' },
  bedroom: { label: 'Bedroom', hub: 2, tint: '#b9c6ea' }, bath: { label: 'Bathroom', hub: 0, tint: '#a9dbe3' },
  office: { label: 'Office', hub: 2, tint: '#cdbde6' }, laundry: { label: 'Laundry', hub: 3, tint: '#c5e0dc' },
  gym: { label: 'Gym', hub: 2, tint: '#d9c1cf' }, game: { label: 'Game room', hub: 3, tint: '#e3b4c8' },
  garage: { label: 'Garage', hub: 1, tint: '#cfd0d2' }, sunroom: { label: 'Sunroom', hub: 4, tint: '#cfe5b0' }, storage: { label: 'Storage', hub: 0, tint: '#d8cfc2' },
};
const OPEN = new Set(['living', 'dining', 'kitchen', 'family', 'entry', 'sunroom']);
// Furniture catalogue: label, width, depth (its back is at -depth/2)
const ITEMS = {
  sofa: ['Sofa', 7, 3], armchair: ['Armchair', 3, 3], coffee: ['Coffee table', 4, 2], tv: ['TV stand', 5, 1.5], rug: ['Rug', 8, 6],
  fireplace: ['Fireplace', 5, 1.6], bookcase: ['Bookcase', 4, 1.2], plant: ['Plant', 1.6, 1.6], lamp: ['Floor lamp', 1.4, 1.4], piano: ['Piano', 5, 2.4],
  table: ['Dining table', 7, 6.5], roundtable: ['Small table', 5, 5], counter: ['Counter + sink', 6, 2.1], stove: ['Stove', 2.6, 2.2], fridge: ['Fridge', 3, 2.5], island: ['Island', 6, 4.4],
  bed: ['Double bed', 7.5, 7], single: ['Single bed', 3.4, 6.8], wardrobe: ['Wardrobe', 4.5, 2], dresser: ['Dresser', 4, 1.6], desk: ['Desk + chair', 4.6, 4],
  toilet: ['Toilet', 1.6, 2.4], vanity: ['Vanity', 3, 1.8], tub: ['Bathtub', 5.2, 2.6], shower: ['Shower', 3, 3],
  washer: ['Washer + dryer', 4.8, 2.4], stairs: ['Stairs', 11, 3.2], pooltable: ['Pool table', 8, 4.6], treadmill: ['Treadmill', 2.8, 6], weights: ['Weight bench', 4.5, 4.5], car: ['Car', 6.4, 15], bench: ['Bench', 4, 1.4],
};
const uid = () => Math.random().toString(36).slice(2, 9);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const isHex = c => typeof c === 'string' && /^#[0-9a-f]{6}$/i.test(c);
const floorsOf = d => 1 + Math.max(0, ...d.rooms.map(r => r.f));

/* ---------- make any object, including an AI answer, a safe design ---------- */
function cleanLook(o) {
  const out = {};
  for (const k in PICK) if (k !== 'floorMat' ? PICK[k].includes(o[k]) : PICK.floorMat.includes(o[k])) out[k] = o[k];
  if (PICK.wallMat.includes(o.wallMat2)) out.wallMat2 = o.wallMat2;
  for (const k of COLORS) if (isHex(o[k])) out[k] = o[k];
  for (const k of FLAGS) if (typeof o[k] === 'boolean') out[k] = o[k];
  for (const k in NUMS) if (o[k] !== null && o[k] !== '' && isFinite(o[k])) out[k] = clamp(+o[k], ...NUMS[k]);
  for (const k of ['towers', 'trees']) if (k in out) out[k] = Math.round(out[k]);
  if (typeof o.name === 'string' && o.name.trim()) out.name = o.name.trim().slice(0, 40);
  if (STYLES[o.style]) out.style = o.style;
  return out;
}
function cleanExtras(a) {
  let left = 300;
  return (Array.isArray(a) ? a : []).slice(0, 12).map(g => ({
    name: String(g?.name || 'Extra').slice(0, 40),
    parts: (Array.isArray(g?.parts) ? g.parts : []).slice(0, 80).filter(p => p && left-- > 0).map(p => {
      const n = (v, a, b, z) => isFinite(v) && v !== null ? clamp(+v, a, b) : z;
      return { s: ['box', 'cylinder', 'cone', 'sphere'].includes(p.s) ? p.s : 'box', x: n(p.x, -200, 200, 0), y: n(p.y, -10, 150, 0), z: n(p.z, -200, 200, 0),
        w: n(p.w, .1, 120, 2), h: n(p.h, .1, 120, 2), d: n(p.d, .1, 120, n(p.w, .1, 120, 2)), rx: n(p.rx, -360, 360, 0), ry: n(p.ry, -360, 360, 0), rz: n(p.rz, -360, 360, 0), c: isHex(p.c) ? p.c : '#888888' };
    }),
  })).filter(g => g.parts.length);
}
const EST = { region: 100, quality: 'standard', profit: 18, contingency: 10, tax: 7, soft: 6, prices: {}, diy: {} };
function cleanEst(e) {
  const o = { ...EST, prices: {}, diy: {} }, R = { region: [50, 250], profit: [0, 50], contingency: [0, 50], tax: [0, 20], soft: [0, 30] };
  for (const k in R) if (e && e[k] !== null && e[k] !== '' && isFinite(e[k])) o[k] = clamp(+e[k], ...R[k]);
  if (['basic', 'standard', 'premium'].includes(e?.quality)) o.quality = e.quality;
  for (const k in e?.prices || {}) { const v = e.prices[k]; if (/^\w{1,24}$/.test(k) && Array.isArray(v)) o.prices[k] = [0, 1].map(i => isFinite(v[i]) && v[i] !== null ? clamp(+v[i], 0, 1e6) : null); }
  for (const k in e?.diy || {}) if (/^\w{1,24}$/.test(k) && e.diy[k] === true) o.diy[k] = true;
  return o;
}
function cleanDesign(o) {
  const d = { ...BASE, ...cleanLook(o || {}) };
  const num = (v, a, b, z) => isFinite(v) && v !== null ? clamp(+v, a, b) : z;
  d.rooms = (Array.isArray(o?.rooms) ? o.rooms : []).slice(0, 60).filter(Boolean).map(r => ({
    id: String(r.id || uid()).replace(/\W/g, '').slice(0, 12) || uid(), name: String(r.name || 'Room').slice(0, 24), type: TYPES[r.type] ? r.type : 'storage', f: Math.round(num(r.f, 0, 4, 0)),
    x: Math.round(num(r.x, -80, 80, 0)), z: Math.round(num(r.z, -80, 80, 0)), w: Math.round(num(r.w, 4, 60, 12)), d: Math.round(num(r.d, 4, 60, 12)),
    ...(isHex(r.paint) && { paint: r.paint }), ...(PICK.floorMat.includes(r.floorMat) && { floorMat: r.floorMat }),
  }));
  d.items = (Array.isArray(o?.items) ? o.items : []).slice(0, 400).filter(i => i && ITEMS[i.k]).map(i => ({ id: String(i.id || uid()).replace(/\W/g, ''), k: i.k, f: Math.round(num(i.f, 0, 4, 0)), x: num(i.x, -90, 90, 0), z: num(i.z, -90, 90, 0), r: ((Math.round(num(i.r, -9, 9, 0)) % 4) + 4) % 4 }));
  d.extras = cleanExtras(o?.extras);
  d.est = cleanEst(o?.est);
  if (!d.rooms.length) { d.rooms = layout(PLANS.small, d.shape); d.items = furnishAll(d); }
  return d;
}

/* ---------- turn a list of rooms into a floor plan ---------- */
function slice(list, x, z, len, depth, along) { // fit rooms side by side in a strip
  const total = list.reduce((s, r) => s + r[2], 0), min = 6;
  let sizes = list.map(r => Math.max(min, Math.round(r[2] / total * len)));
  let diff = len - sizes.reduce((a, b) => a + b, 0), guard = 500;
  while (diff && guard--) { const i = sizes.indexOf(diff > 0 ? Math.min(...sizes) : Math.max(...sizes)); sizes[diff > 0 ? sizes.indexOf(Math.max(...sizes)) : i] += Math.sign(diff); diff -= Math.sign(diff); }
  let p = along === 'x' ? x : z;
  return list.map((r, i) => {
    const o = { id: uid(), name: r[0], type: r[1], f: r[3] || 0, ...(along === 'x' ? { x: p, z, w: sizes[i], d: depth } : { x, z: p, w: depth, d: sizes[i] }) };
    p += sizes[i]; return o;
  });
}
function layout(list, shape = 'compact') {
  list = list.filter(r => r[1] !== 'hall').map(r => [r[0], r[1], clamp(r[2] || 120, 35, 1500), clamp(r[3] || 0, 0, 4)]);
  const used = [...new Set(list.map(r => r[3]))].sort(); list.forEach(r => r[3] = used.indexOf(r[3]));
  const most = Math.max(...used.map((_, f) => list.filter(r => r[3] === f && r[1] !== 'garage').length)), need = 7 * Math.ceil(most / 2);
  const nF = used.length, rooms = [], area = l => l.reduce((s, r) => s + r[2], 0);
  const front = { entry: 0, living: 1, dining: 2, office: 3, family: 4 };
  let W0 = 0, D0 = 0;
  for (let f = 0; f < nF; f++) {
    let main = list.filter(r => r[3] === f), wings = [];
    const garages = main.filter(r => r[1] === 'garage'); main = main.filter(r => r[1] !== 'garage');
    if (!main.length) main = [['Hall', 'entry', 120, f]];
    if (f === 0 && (shape === 'L' || shape === 'U') && main.length > 3) {
      const want = area(main) * (shape === 'U' ? .42 : .25);
      const order = main.slice().sort((a, b) => (TYPES[a[1]].hub - TYPES[b[1]].hub) || b[2] - a[2]);
      const take = []; for (const r of order) if (area(take) < want && main.length - take.length > 3) take.push(r);
      main = main.filter(r => !take.includes(r));
      wings = shape === 'U' ? [take.filter((_, i) => i % 2 === 0), take.filter((_, i) => i % 2)] : [take];
    }
    const hall = nF > 1 ? 7 : main.length >= 6 ? 4 : 0;
    const A = area(main), ratio = { compact: 1.5, wide: 2.6, deep: .62, L: 1.6, U: 2 }[shape] || 1.5;
    let D = f ? D0 : clamp(Math.round(Math.sqrt(A / ratio)) + hall, 14, 44);
    let W = Math.max(12, Math.round(A / (D - hall)));
    if (!f && W < need) { W = need; D = clamp(Math.round(A / W) + hall, 14 + hall, 44); }
    if (f) W = shape === 'deep' ? W0 : clamp(W, Math.min(W0, Math.max(16, 7 * Math.ceil(main.length / 2))), W0); else { W0 = W; D0 = D; }
    const x0 = -Math.floor(W / 2), z0 = -Math.floor(D / 2);
    if (main.length <= 2 && !hall) rooms.push(...slice(main, x0, z0, W >= D ? W : D, W >= D ? D : W, W >= D ? 'x' : 'z'));
    else {
      const s = main.slice().sort((a, b) => (front[a[1]] ?? 9) - (front[b[1]] ?? 9)), fr = [], bk = [];
      const cap = Math.max(1, Math.floor(W / 6)); // no strip gets more rooms than fit
      for (const r of s) (area(fr) < A * .42 && fr.length < cap || bk.length >= cap ? fr : bk).push(r);
      if (!bk.length) bk.push(fr.pop());
      const ei = fr.findIndex(r => r[1] === 'entry'); if (ei >= 0 && fr.length > 2) { const e = fr.splice(ei, 1)[0]; fr.splice(Math.floor(fr.length / 2), 0, e); }
      const inner = D - hall, bd = clamp(Math.round(inner * area(bk) / (area(bk) + area(fr))), Math.ceil(inner * .35), Math.floor(inner * .65));
      rooms.push(...slice(bk, x0, z0, W, bd, 'x'));
      if (hall) rooms.push({ id: uid(), name: 'Hall', type: 'hall', f, x: x0, z: z0 + bd, w: W, d: hall });
      rooms.push(...slice(fr, x0, z0 + bd + hall, W, inner - bd, 'x'));
    }
    wings.forEach((w, i) => { if (!w.length) return; const ww = 15, len = Math.max(D + 4, Math.round(area(w) / ww)); rooms.push(...slice(w, i ? x0 - ww : x0 + W, z0, len, ww, 'z')); });
    garages.forEach((g, i) => {
      const gd = 22, gw = clamp(Math.round(g[2] / gd), 13, 34), left = wings.length === 1 || i;
      const lx = Math.min(...rooms.filter(r => r.f === f).map(r => r.x)), rx = Math.max(...rooms.filter(r => r.f === f).map(r => r.x + r.w));
      rooms.push({ id: uid(), name: g[0], type: 'garage', f, x: left ? lx - gw : rx, z: z0 + D - gd - 2, w: gw, d: gd });
    });
  }
  return recentre(rooms);
}
function recentre(rooms, items = []) {
  const b = bounds(rooms), dx = -Math.round((b.x0 + b.x1) / 2), dz = -Math.round((b.z0 + b.z1) / 2);
  for (const r of [...rooms, ...items]) { r.x += dx; r.z += dz; }
  return rooms;
}
function bounds(rooms) {
  if (!rooms.length) return { x0: -5, x1: 5, z0: -5, z1: 5 };
  return { x0: Math.min(...rooms.map(r => r.x)), x1: Math.max(...rooms.map(r => r.x + r.w)), z0: Math.min(...rooms.map(r => r.z)), z1: Math.max(...rooms.map(r => r.z + r.d)) };
}

/* ---------- walls, doors and windows worked out from the rooms ---------- */
const GN = 320, GO = 160;
const cell = (g, x, z) => g[(z + GO) * GN + x + GO];
function gridOf(rooms, f) { // value = index in rooms + 1; a later room wins an overlap
  const g = new Uint8Array(GN * GN);
  rooms.forEach((r, i) => { if (r.f === f) for (let z = r.z; z < r.z + r.d; z++) g.fill(i + 1, (z + GO) * GN + r.x + GO, (z + GO) * GN + r.x + r.w + GO); });
  return g;
}
function runsOf(g, b) { // straight wall runs. ax 'x': the wall stands on x = p and spans z from s to e
  const out = [];
  for (const ax of ['x', 'z']) {
    const [p0, p1, q0, q1] = ax === 'x' ? [b.x0, b.x1, b.z0, b.z1] : [b.z0, b.z1, b.x0, b.x1];
    for (let p = p0; p <= p1; p++) {
      let cur = null;
      for (let q = q0; q <= q1; q++) {
        const a = q === q1 ? 0 : ax === 'x' ? cell(g, p - 1, q) : cell(g, q, p - 1), c = q === q1 ? 0 : ax === 'x' ? cell(g, p, q) : cell(g, q, p);
        if (cur && (a !== cur.a || c !== cur.b)) { cur.e = q; out.push(cur); cur = null; }
        if (!cur && a !== c) cur = { ax, p, s: q, e: 0, a, b: c, holes: [] };
      }
    }
  }
  return out;
}
const WIN = { grid: [3, 5, 2.5], plain: [4, 4.4, 2.8], wide: [7, 3.8, 3.4], tall: [2.8, 6.8, 1.6], glasswall: [0, 0, .3], arched: [3, 4.6, 2], diamond: [3, 4, 3], slit: [1, 4.5, 3.2] };
function analyse(d) {
  const b = bounds(d.rooms), H = d.height, floors = [], nF = floorsOf(d);
  let front = null;
  for (let f = 0; f < nF; f++) {
    const g = gridOf(d.rooms, f), runs = runsOf(g, b), R = i => d.rooms[i - 1], T = i => TYPES[R(i).type];
    const len = r => r.e - r.s, inner = runs.filter(r => r.a && r.b && len(r) >= 3.5), outer = runs.filter(r => !r.a || !r.b);
    const hole = (r, w, y0, y1, k, c) => { w = Math.min(w, len(r) - .8); const h = { c: c ?? (r.s + r.e) / 2, w, y0, y1, k }; r.holes.push(h); return h; };
    // inside doors: connect every room, preferring to pass through halls and living spaces
    const ids = [...new Set(g)].filter(Boolean), best = {};
    for (const r of inner) { const k = Math.min(r.a, r.b) + '-' + Math.max(r.a, r.b); if (!best[k] || len(r) > len(best[k])) best[k] = r; }
    const edges = Object.values(best), left = new Set(ids), order = ids.slice().sort((p, q) => T(q).hub - T(p).hub);
    while (left.size) {
      const start = order.find(i => left.has(i)), seen = new Set([start]); left.delete(start);
      for (;;) {
        let top = null, sc = -1;
        for (const r of edges) for (const [p, q] of [[r.a, r.b], [r.b, r.a]]) if (seen.has(p) && left.has(q) && T(p).hub * 10 + T(q).hub + .5 > sc) { sc = T(p).hub * 10 + T(q).hub + .5; top = [r, q]; }
        if (!top) break;
        seen.add(top[1]); left.delete(top[1]); top[0].link = true;
      }
    }
    for (const r of edges) {
      const p = R(r.a).type, q = R(r.b).type;
      if (OPEN.has(p) && OPEN.has(q) && len(r) >= 6) hole(r, Math.min(len(r) - 3, 12), 0, H - 1.2, 'open');
      else if (r.link) hole(r, OPEN.has(p) && q === 'hall' || OPEN.has(q) && p === 'hall' ? 4.5 : 2.8, 0, 6.9, OPEN.has(p) && q === 'hall' || OPEN.has(q) && p === 'hall' ? 'open' : 'in');
    }
    // outside doors
    const own = r => R(r.a || r.b).type, faces = r => r.ax === 'z' && r.a && !r.b, backs = r => r.ax === 'z' && r.b && !r.a;
    if (f === 0) {
      const rank = { entry: 5, living: 4, family: 3, hall: 3, dining: 2, kitchen: 1.5, garage: -9 };
      const cand = outer.filter(r => len(r) >= 5 && own(r) !== 'garage').map(r => [r, (rank[own(r)] ?? 0) + (faces(r) ? 20 : backs(r) ? 0 : 6) + r.p * .02]).sort((p, q) => q[1] - p[1])[0];
      if (cand) { front = cand[0]; hole(front, 3.4, 0, 7, 'front'); front.isFront = true; }
      const back = outer.filter(r => backs(r) && len(r) >= 8 && r !== front && ['living', 'family', 'kitchen', 'dining', 'sunroom'].includes(own(r))).sort((p, q) => len(q) - len(p))[0];
      if (back) { hole(back, 6, 0, 7, 'slide'); back.isBack = true; }
      d.rooms.forEach((rm, i) => {
        if (rm.type !== 'garage' || rm.f !== 0) return;
        const r = outer.filter(r => (r.a || r.b) === i + 1 && len(r) >= 9 && !r.holes.length).sort((p, q) => (faces(q) - faces(p)) * 100 + (backs(p) - backs(q)) * 50 + len(q) - len(p))[0];
        if (r) { hole(r, Math.min(len(r) - 2, 17), 0, 7.4, 'garage'); r.isGarage = true; }
      });
    }
    if (f === 1 && d.balcony) {
      const r = outer.filter(r => faces(r) && len(r) >= 7).sort((p, q) => Math.abs((p.s + p.e) / 2) - Math.abs((q.s + q.e) / 2) + (q.p - p.p))[0];
      if (r) { hole(r, 5, 0, 7, 'slide'); r.isBalcony = true; }
    }
    // windows
    for (const r of outer) {
      const t = own(r), L = len(r); if (t === 'garage' || t === 'storage' || L < 3) continue;
      let [w, h, y] = WIN[d.window];
      if (t === 'bath') { w = Math.min(w || 3, 2.6); h = 2; y = 4.6; }
      else if (d.window === 'glasswall') { w = Math.min(L - 2, 14); h = H - 1.6; if (r.ax === 'x') { w = Math.min(w, 5); h = 4.5; y = 2.8; } }
      if (t === 'sunroom') { w = L - 1.6; h = H - 2.6; y = 1; }
      w = Math.min(w, L - 1.4); h = Math.min(h, H - y - .9);
      const door = r.holes[0], spans = door ? [[r.s + .4, door.c - door.w / 2 - .5], [door.c + door.w / 2 + .5, r.e - .4]] : [[r.s, r.e]];
      for (const [s, e] of spans) {
        const room = e - s; let ww = w; if (d.window === 'glasswall' && t !== 'bath') ww = Math.min(w, room - .8);
        if (ww < .9 || room < ww + .8) continue;
        const n = t === 'bath' ? 1 : Math.max(1, Math.min(6, Math.floor(room / (ww + (ww > 6 ? 2.5 : 4)))));
        for (let i = 0; i < n; i++) hole(r, ww, y, y + h, 'win', s + room * (i + .5) / n);
      }
      r.holes.sort((p, q) => p.c - q.c);
    }
    floors.push({ g, runs });
  }
  return { b, floors, front, nF, LH: H + 1 };
}
/* Cover a mask with a few large overlapping rectangles; each one gets a roof and together they join up. */
function cover(test, xs, zs) {
  const nx = xs.length - 1, nz = zs.length - 1, m = [], done = [], out = [];
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { m.push(test(xs[i], zs[j]) ? 1 : 0); done.push(0); }
  const at = (x, z) => m[z * nx + x];
  for (let it = 0; it < 14; it++) {
    let best = null, bs = 0;
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      if (!at(i, j)) continue;
      let lim = nx; const fresh = new Array(nx).fill(0);
      for (let k = j; k < nz && at(i, k); k++) {
        let f = 0;
        for (let l = i; l < lim; l++) {
          if (!at(l, k)) { lim = l; break; }
          if (!done[k * nx + l]) fresh[l] += (xs[l + 1] - xs[l]) * (zs[k + 1] - zs[k]);
          f += fresh[l]; const a = (xs[l + 1] - xs[i]) * (zs[k + 1] - zs[j]), sc = f ? f + a * .5 : 0;
          if (sc > bs) { bs = sc; best = [i, j, l, k]; }
        }
      }
    }
    if (!best) break;
    const [i, j, l, k] = best; for (let z = j; z <= k; z++) for (let x = i; x <= l; x++) done[z * nx + x] = 1;
    out.push({ x0: xs[i], x1: xs[l + 1], z0: zs[j], z1: zs[k + 1] });
  }
  return out;
}
function roofRects(d, an, f) {
  const u = a => [...new Set(a)].sort((p, q) => p - q), g = an.floors[f].g, up = an.floors[f + 1]?.g;
  return cover((x, z) => cell(g, x, z) && !(up && cell(up, x, z)), u(d.rooms.flatMap(r => [r.x, r.x + r.w])), u(d.rooms.flatMap(r => [r.z, r.z + r.d])));
}

/* Where the front porch sits; shared by the 3D view and the estimate. */
function porchSpan(d, an) {
  const fr = an.front; if (!fr || fr.ax !== 'z' || !fr.a) return null;
  const g = an.floors[0].g, p = fr.p, c = fr.holes.find(h => h.k === 'front').c; let s = Math.floor(c), e = s + 1;
  const ok = q => { const o = cell(g, q, p - 1); return o && !cell(g, q, p) && d.rooms[o - 1].type !== 'garage'; }; while (ok(s - 1)) s--; while (ok(e)) e++;
  const grand = d.porch === 'grand', hw = grand ? Math.min(16, (e - s) / 2) : d.porch === 'entry' ? 5 : 1e3, dp = grand ? 8 : d.porch === 'entry' ? 5 : 7;
  return { c, p, dp, grand, x0: Math.max(s + (hw > 99 ? .2 : 0), c - hw), x1: Math.min(e - (hw > 99 ? .2 : 0), c + hw) };
}

/* ---------- furniture ---------- */
const SETS = {
  living: ['sofa', 'tv', 'plant', 'armchair', 'bookcase', 'lamp'], family: ['sofa', 'fireplace', 'armchair', 'plant', 'piano'], kitchen: ['counter', 'stove', 'fridge', 'counter'],
  dining: ['plant'], bedroom: ['bed', 'wardrobe', 'dresser', 'plant'], bath: ['tub', 'vanity', 'toilet'], office: ['desk', 'bookcase', 'bookcase', 'plant'], laundry: ['washer', 'counter'],
  gym: ['treadmill', 'weights'], game: ['tv', 'sofa'], entry: ['bench', 'plant'], hall: [], garage: [], sunroom: ['armchair', 'armchair', 'plant', 'plant'], storage: ['wardrobe', 'bookcase'],
};
const CENTRE = { dining: 'table', kitchen: 'island', game: 'pooltable', garage: 'car' };
const footprint = i => { const [, w, d] = ITEMS[i.k]; return i.r % 2 ? [d, w] : [w, d]; };
function furnish(d, room, an = analyse(d)) {
  const out = [], idx = d.rooms.indexOf(room) + 1, busy = [], m = .35;
  for (const r of an.floors[room.f].runs) if (r.a === idx || r.b === idx) for (const h of r.holes) if (h.k !== 'win') // keep doorways clear
    busy.push(r.ax === 'x' ? [r.p - 2.6, h.c - h.w / 2, r.p + 2.6, h.c + h.w / 2] : [h.c - h.w / 2, r.p - 2.6, h.c + h.w / 2, r.p + 2.6]);
  const hit = b => busy.some(q => b[0] < q[2] - .01 && b[2] > q[0] + .01 && b[1] < q[3] - .01 && b[3] > q[1] + .01);
  const x1 = room.x + room.w, z1 = room.z + room.d;
  const add = (k, x, z, r, solid = true) => { const i = { id: uid(), k, f: room.f, x, z, r }; out.push(i); if (solid) { const [w, h] = footprint(i); busy.push([x - w / 2, z - h / 2, x + w / 2, z + h / 2]); } return i; };
  const wall = (k, sides) => {
    const [, w, dp] = ITEMS[k];
    for (const r of sides) {
      const L = r % 2 ? room.d : room.w, D = r % 2 ? room.w : room.d; if (w > L - 2 * m || dp > D - 2 * m) continue;
      const mid = L / 2, big = ['sofa', 'bed', 'tv', 'fireplace', 'piano', 'desk'].includes(k), a = w / 2 + m, z = L - w / 2 - m, tries = [];
      for (let t = 0; a + t <= z; t += .5) tries.push(a + t); tries.push(z);
      if (big) tries.sort((p, q) => Math.abs(p - mid) - Math.abs(q - mid));
      for (const t of tries) {
        const q = r % 2 ? [r === 1 ? room.x + dp / 2 + m : x1 - dp / 2 - m, room.z + t] : [room.x + t, r === 0 ? room.z + dp / 2 + m : z1 - dp / 2 - m];
        const [fw, fd] = r % 2 ? [dp, w] : [w, dp];
        if (!hit([q[0] - fw / 2, q[1] - fd / 2, q[0] + fw / 2, q[1] + fd / 2])) return add(k, q[0], q[1], r);
      }
    }
  };
  const c = CENTRE[room.type], cx = room.x + room.w / 2, cz = room.z + room.d / 2;
  if (c) {
    const place = k => { const turn = c !== 'car' && room.d > room.w ? 1 : 0, need = room.type === 'kitchen' ? 9 : 1.5, [w, h] = footprint({ k, r: turn }); if (room.w >= w + need && room.d >= h + need) { add(k, cx, cz, turn); return true; } };
    if (c === 'car') { if (room.w > 20) { add('car', cx - 4.8, cz, 0); add('car', cx + 4.8, cz, 0); } else place('car'); }
    else if (!place(c) && room.type === 'dining') place('roundtable');
  }
  if (room.type === 'hall' && an.nF > 1 && room.w >= 14) { const s = Math.abs(cx) < 6 ? Math.round(cx) : cx; add('stairs', s, room.z + 1.9, 0); }
  let sofa;
  for (const k of SETS[room.type] || []) {
    const opp = sofa ? [(sofa.r + 2) % 4] : [];
    const it = wall(k, k === 'tv' || k === 'fireplace' ? [...opp, 1, 3, 0, 2] : k === 'sofa' ? (room.w > room.d ? [1, 3, 0, 2] : [0, 2, 1, 3]) : k === 'bed' ? [0, 1, 3, 2] : [0, 1, 3, 2]);
    if (k === 'sofa' && it) { sofa = it; const v = [[0, 1], [1, 0], [0, -1], [-1, 0]][it.r]; const far = Math.min(4, (it.r % 2 ? room.w : room.d) / 2 - 2.5); if (far > 2.5) { add('rug', it.x + v[0] * far, it.z + v[1] * far, it.r, false); add('coffee', it.x + v[0] * far, it.z + v[1] * far, it.r); } }
    if (k === 'bed' && !it) wall('single', [0, 1, 3, 2]);
    if (k === 'tub' && !it) wall('shower', [0, 1, 3, 2]);
  }
  return out;
}
function furnishAll(d) { const an = analyse(d); return d.rooms.flatMap(r => furnish(d, r, an)); }
const inRoom = (i, r) => i.f === r.f && i.x >= r.x && i.x <= r.x + r.w && i.z >= r.z && i.z <= r.z + r.d;

function fromStyle(key, plan) {
  const { label, ...s } = STYLES[key], d = { ...BASE, ...s, style: key, name: label + ' home', extras: [], est: cleanEst() };
  d.rooms = layout(PLANS[plan || STARTER[key] || 'medium'], d.shape); d.items = furnishAll(d); return d;
}
const stats = d => {
  const n = t => d.rooms.filter(r => r.type === t).length; let sq = 0;
  for (let f = 0; f < floorsOf(d); f++) { const g = gridOf(d.rooms, f); for (const v of g) if (v && d.rooms[v - 1].type !== 'garage') sq++; }
  return { beds: n('bedroom'), baths: n('bath'), sq, floors: floorsOf(d) };
};
/* Room list for "4 bedrooms, 3 baths, 2 floors" */
function program(beds, baths, floors, extra = []) {
  const up = floors > 1 ? 1 : 0, l = [['Entry', 'entry', 80], ['Living', 'living', 280], ['Kitchen', 'kitchen', 200], ['Dining', 'dining', 160]];
  if (beds <= 1) { l.splice(3, 1); l.splice(0, 1); }
  for (let i = 0; i < beds; i++) l.push([i ? 'Bedroom ' + (i + 1) : 'Main bedroom', 'bedroom', i ? 150 : 220, up && floors > 2 ? 1 + i % (floors - 1) : up]);
  for (let i = 0; i < baths; i++) l.push([i ? 'Bath ' + (i + 1) : 'Main bath', 'bath', i ? 60 : 85, floors < 2 ? 0 : i === 1 && baths > 2 ? 0 : 1 + i % (floors - 1)]);
  for (const t of extra) l.push([TYPES[t].label, t, { garage: 460, gym: 180, game: 260, office: 130, laundry: 70, sunroom: 170, family: 260 }[t] || 120]);
  return l;
}

/* ---------- plain-word reader, used when Claude is not available ---------- */
const WORDS = { modern: 'modern|contemporary|minimal|sleek', farmhouse: 'farm ?house|country', craftsman: 'craftsman|bungalow', victorian: 'victorian|gingerbread|queen anne', colonial: 'colonial|georgian', tudor: 'tudor|english', mediterranean: 'mediterranean|tuscan|italian|spanish|villa', midcentury: 'mid.?century|retro|palm springs', aframe: 'a.?frame|chalet', cottage: 'cottage|fairy|storybook|cozy|cosy', japanese: 'japan|zen|asian|pagoda', castle: 'castle|medieval|fortress', cabin: 'cabin|log|lodge', barn: 'barn', chateau: 'ch[aâ]teau|french|mansion|palace', adobe: 'adobe|pueblo|santa fe|southwest', beach: 'beach|coastal|stilts', greek: 'greek|plantation|columns|southern', brutalist: 'brutal|concrete', future: 'futur|space|sci.?fi|dome', hobbit: 'hobbit|earth|underground' };
const HUES = { red: '#a5342a', blue: '#4f7ea8', 'navy': '#22344f', green: '#5f7f5a', yellow: '#f0cf6a', white: '#f7f6f2', black: '#2a2b2d', gray: '#9a9ea2', grey: '#9a9ea2', pink: '#eab0b8', purple: '#8566a3', brown: '#7a5236', orange: '#d9793a', teal: '#2f8583', beige: '#e3d3b4', cream: '#f4e9cf', tan: '#cbb08a', gold: '#c79a3a' };
function readWords(text, cur) {
  const t = ' ' + text.toLowerCase() + ' ', out = {}, did = [], has = r => new RegExp('\\b(?:' + r + ')').test(t);
  const no = w => new RegExp('\\b(?:no|without|remove)\\b(?: the| a| any)? (?:' + w + ')').test(t);
  const st = Object.keys(WORDS).find(k => has(WORDS[k])); if (st) { const { label, ...s } = STYLES[st]; Object.assign(out, s, { style: st }); did.push(label + ' style'); }
  const flags = { pool: 'pool|swimming', fence: 'fence|picket', chimney: 'chimney|fireplace', balcony: 'balcony', deck: 'deck|patio', solar: 'solar', garden: 'garden|flowers', shutters: 'shutters', timber: 'timber' };
  for (const k in flags) if (has(flags[k])) { out[k] = !no(flags[k]); did.push((out[k] ? '' : 'no ') + k); }
  if (has('porch|veranda')) { out.porch = no('porch') ? 'none' : 'full'; did.push('porch'); }
  if (has('tower|turret')) { out.towers = no('tower|turret') ? 0 : has('towers|turrets') ? 2 : 1; did.push('tower'); }
  for (const [k, w] of Object.entries({ snow: 'snow|winter', beach: 'beach|ocean|sea\\b', desert: 'desert', forest: 'forest|woods', mountains: 'mountain', lake: 'lake', mars: 'mars|space' })) if (has(w)) { out.place = k; did.push(k + ' setting'); break; }
  if (has('night|sunset|dusk|morning|sunrise')) did.push('time of day');
  if (has('night')) out.time = 21.5; else if (has('sunset|dusk')) out.time = 18.6; else if (has('morning|sunrise')) out.time = 7;
  for (const m of PICK.wallMat) if (m !== 'plain' && has(m) && !(m === 'metal' && has('metal roof')) && !(m === 'log' && !has('logs?\\b'))) { out.wallMat = out.wallMat2 = m; did.push(m + ' walls'); break; }
  for (const h in HUES) {
    const m = t.match(new RegExp('\\b' + h + '\\b[ ,]*(?:\\w+ ){0,2}?(roof|door|shutters|trim)')); if (m) { out[{ roof: 'roofCol', door: 'door', shutters: 'shutterCol', trim: 'trim' }[m[1]]] = HUES[h]; did.push(h + ' ' + m[1]); if (m[1] === 'shutters') out.shutters = true; }
    else if (has(h + '\\b')) { out.wallCol = out.wallCol2 = HUES[h]; did.push(h + ' walls'); }
  }
  const N = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, single: 1 }, num = r => { const m = t.match(new RegExp('(\\d+|' + Object.keys(N).join('|') + ')[ -]*(?:' + r + ')')); return m && (N[m[1]] || +m[1]); };
  const beds = num('bed|br\\b'), baths = num('bath|ba\\b'), fl = num('stor(?:y|ies|ey)|floor|level'), extra = ['garage', 'gym', 'office', 'sunroom', 'laundry'].filter(k => has(k)); if (has('game room')) extra.push('game');
  if (beds || baths || fl || extra.length) {
    const s = cur ? stats(cur) : { beds: 3, baths: 2, floors: 1 }, B = clamp(beds || s.beds || 2, 1, 8), A = clamp(baths || (beds ? Math.ceil(beds / 1.5) : s.baths) || 1, 1, 6), F = clamp(fl || s.floors, 1, 4);
    out.roomList = program(B, A, F, extra); did.push(`${B} bed, ${A} bath, ${F} floor${F > 1 ? 's' : ''}`, ...extra);
  }
  return { out, did };
}
if (typeof module !== 'undefined') module.exports = { isHex, PICK, STYLES, PLANS, layout, analyse, runsOf, cover, roofRects, furnishAll, fromStyle, cleanDesign, readWords, stats, program, porchSpan, floorsOf, uid, bounds, gridOf, clamp, cleanEst, footprint, inRoom, TYPES };
