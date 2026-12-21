// ---------- pause = plan ----------
// LB + RB (or View on a PC, Esc on a keyboard) freezes the world. Nothing covers it: a pointer (left stick, D-pad or mouse) picks one of your
// hosts, then a job for it: infect a worker, stand on a switch, use a machine, go somewhere and wait.
// Every host carries its job out when play goes on; the rest of the hive stays with you.
const FORMATIONS = [
  { id: 'tight', name: 'Tight', gap: 16, note: 'shoulder to shoulder' },
  { id: 'spread', name: 'Spread out', gap: 52, note: 'wide apart: harder to catch them all, easier to be seen' },
  { id: 'line', name: 'Single file', gap: 30, note: 'one behind the other' },
  { id: 'flank', name: 'Flank', gap: 18, note: 'half each side of the spot' }
];
const formation = () => FORMATIONS.find(f => f.id === G.formation) || FORMATIONS[0];
// where each of n hosts stands around a spot, approaching from dir
function formationSpots(x, n, dir) {
  const f = formation(), out = [];
  for (let i = 0; i < n; i++) {
    if (f.id === 'line') out.push(x - dir * i * f.gap);
    else if (f.id === 'flank') { const side = i % 2 ? 1 : -1, k = i >> 1; out.push(x + side * (70 + k * f.gap)); }
    else out.push(x + (i - (n - 1) / 2) * f.gap);
  }
  return out;
}
const JOB_TEXT = { infect: 'Infect', hold: 'Hold the switch', use: 'Use', go: 'Wait here' };
const Plan = (() => {
  let P = null;
  const now = () => performance.now() / 1000;
  const mouseKey = () => Input.cursor.moved + ',' + Input.cursor.x + ',' + Input.cursor.y;
  const alive = () => G.hosts.filter(h => h.alive && !h.dying);
  const Z = () => R.S * G.cam.zoom;
  const toScreen = (x, y) => [R.W / 2 + (x - G.cam.x) * Z(), R.H / 2 + (y - G.cam.y) * Z()];
  function open() {
    if (!G.intro.done) { P = { x: G.cam.x, y: G.cam.y, sel: null, hover: null, mouseT: mouseKey(), msg: '', msgT: 0, intro: true }; G.plan = P; look(); bar(); return; }
    const L = G.leader && G.leader.alive ? G.leader : controllable()[0] || alive()[0];
    P = { x: L ? L.x : G.cam.x, y: L ? L.y - 60 * L.H : G.cam.y, sel: null, sels: [], hover: null, mouseT: mouseKey(), msg: '', msgT: 0, cam0: G.cam.x };
    if (alive().length === 1) { P.sel = alive()[0]; P.sels = [P.sel]; }
    G.plan = P; look(); bar();
  }
  function close() {
    // you take control of the last host you gave an order to: the camera rides with it, the hive gathers round it,
    // and if it has a job, touching the stick or A takes it over
    if (P && P.last && P.last.alive && !P.last.dying && !P.last.held && !P.last.job) { G.leader = P.last; hint('You have this host', 1.4, true); }
    G.plan = null; P = null; bar();
  }
  // what the pointer is on, and what a job there would be
  function under(wx, wy) {
    const hit = (o, pad) => Math.abs(o.x - wx) < 20 * o.W + pad && wy > o.y - 108 * o.H - 8 && wy < o.y + 16;
    const hs = alive().filter(h => hit(h, 22)).sort((a, b) => Math.abs(a.x - wx) - Math.abs(b.x - wx));
    if (hs.length) return { kind: 'host', o: hs[0], x: hs[0].x, y: hs[0].y };
    const nb = (list, r, ok, yOf = q => q.y || 0, up = 320) => (list || []).filter(q => ok(q) && Math.abs(q.x - wx) < r && wy > yOf(q) - up && wy < yOf(q) + 30).sort((a, b) => Math.abs(a.x - wx) - Math.abs(b.x - wx))[0];
    let o;
    if ((o = G.npcs.filter(n => infectable(n) && !isCritter(n) && hit(n, 22)).sort((a, b) => Math.abs(a.x - wx) - Math.abs(b.x - wx))[0])) return { kind: 'infect', o, x: o.x, y: o.y, label: 'Infect this one' };
    if ((o = G.npcs.find(n => isCritter(n) && n.alive && !n.infected && hit(n, 16)))) return { kind: 'use', o, x: o.x, y: o.y - 8, label: 'Take over the ' + (CRITTERS[o.type] ? CRITTERS[o.type].name.toLowerCase() : 'animal') };
    // everything else: whichever is nearest the pointer (an item by a tank, a button by a door, ...)
    const C = [], add = (o, x, y, r, c) => { const d = Math.abs(x - wx) / r + Math.abs(y - wy) / 140; if (Math.abs(x - wx) < r && Math.abs(y - wy) < 170) C.push(Object.assign({ o, x, y, d }, c)); };
    for (const c of G.corpses || []) if (c.h && !c.h.infected && !isCritter(c.h) && !c.raised) add(c, c.pts.hip.x, c.pts.hip.y, 40, { kind: 'use', label: 'Reanimate the body', body: true });
    for (const q of LV.annexes || []) add(q, q.door, -60, 34, { kind: 'use', label: 'Go through: ' + (q.title || 'side room').toLowerCase(), annex: true });
    for (const q of LV.plates) add(Object.assign(q, { kind: 'plate' }), q.x, (q.y || 0) - 4, 44, { kind: 'hold', label: 'Stand on the switch and stay' });
    for (const q of LV.valves) add(Object.assign(q, { kind: 'valve' }), q.x, -58, 30, { kind: 'hold', label: 'Turn the valve and stay' });
    for (const q of LV.scales) add(Object.assign(q, { kind: 'scale' }), q.x, 0, 60, { kind: 'hold', label: 'Stand on the scale (' + q.need + ' needed)' });
    for (const q of LV.buttons) if (!barrier(q.barrier).locked) add(q, q.x, -57, 26, { kind: 'use', label: 'Press the button' });
    for (const q of LV.tanks) if (!q.burst) add(q, q.x, -150, 46, { kind: 'use', label: 'Smash the tank' });
    for (const q of LV.pickups || []) if (!q.taken) add(q, q.x, -10, 30, { kind: 'use', label: 'Pick up the ' + (GEAR[q.gear] ? GEAR[q.gear].name.toLowerCase() : 'item') });
    for (const q of LV.devices || []) if (devLabel(q)) add(q, q.x, q.y || -60, 32, { kind: 'use', label: devLabel(q) });
    for (const q of LV.grinders) if (!q.busy) add(q, q.x, -140, 90, { kind: 'use', label: 'Walk into the machine (kills the host)' });
    if (C.length) { C.sort((p, q) => p.d - q.d); const c = C[0]; delete c.d; return c; }
    return { kind: 'go', x: wx, y: groundAt(wx), label: 'Go here and wait' };
  }
  function look() { P.hover = under(P.x, P.y); }
  function say(m) { P.msg = m; P.msgT = now(); Sound.fx.ui(); }
  function assign(h, hv) {
    if (hv.kind === 'go' && Math.abs(hv.x - h.x) < 12) { h.job = null; h.held = false; h.task = null; say('Back with the hive'); return; }
    if (hv.kind === 'infect' && isCritter(h) && h.type !== 'rat') { say('This body cannot infect anyone. Pick another host'); return; }
    if (hv.kind === 'use' && isCritter(h) && (hv.o && (LV.pickups.includes(hv.o) || (G.corpses || []).includes(hv.o) || (hv.o.type && CRITTERS[hv.o.type])))) { say('An animal cannot do that. Pick a person'); return; }
    if (hv.kind === 'hold' && alive().filter(q => q !== h && !q.job).length < 1) { say('Someone has to stay with you: the last host cannot leave'); return; }
    P.gave = true; say(JOB_TEXT[hv.kind] + ': set. It starts when you resume.');
    h.held = false; h.task = null; if (G.leader === h) G.leader = null;
    h.job = { kind: hv.kind, o: hv.o && hv.kind !== 'go' ? hv.o : null, x: hv.x, t: 0, body: hv.body, annex: hv.annex };
  }
  // a group order: the spot (or the job) for one, the rest form up round it in the chosen formation
  function groupOrder(hv) {
    const hs = P.sels.filter(h => h.alive && !h.dying);
    if (hs.length >= alive().length && alive().length > 1 && hv.kind === 'hold') { say('Someone has to stay with you'); return; }
    let rest = hs.slice(), x = hv.x;
    if (hv.kind !== 'go') {
      const ok = h => !(isCritter(h) && (hv.kind === 'infect' ? h.type !== 'rat' : hv.o && (LV.pickups.includes(hv.o) || (G.corpses || []).includes(hv.o))));
      const doer = rest.filter(ok).sort((a, b) => Math.abs(a.x - hv.x) - Math.abs(b.x - hv.x))[0];
      if (!doer) { say('None of these can do that'); return; }
      assign(doer, hv); rest = rest.filter(h => h !== doer);
    }
    const dir = sgn(hv.x - rest.reduce((s, h) => s + h.x, 0) / Math.max(1, rest.length)) || 1;
    const spots = formationSpots(hv.kind === 'go' ? x : x - dir * 60, rest.length, dir);
    rest.sort((a, b) => a.x - b.x); const order = spots.slice().sort((a, b) => a - b);
    rest.forEach((h, i) => { h.held = false; h.task = null; if (G.leader === h) G.leader = null; h.job = { kind: 'go', o: null, x: order[i], t: 0 }; });
    P.gave = true; P.last = hs[0]; say(hs.length + ' hosts: ' + (hv.kind === 'go' ? 'go there' : hv.label.toLowerCase()) + ' · ' + formation().name);
  }
  function tick(inp) {
    if (!P) open();
    // pointer: the stick or D-pad moves it, the mouse sets it
    const sp = 560 / Z() / 60;
    if (inp.x || inp.y) { P.x += inp.x * sp; P.y -= inp.y * sp; }
    if (mouseKey() !== P.mouseT) { P.mouseT = mouseKey(); [P.x, P.y] = screenToWorld(Input.cursor.x, Input.cursor.y); }
    // at the edge of the screen, the view slides along
    const [sx] = toScreen(P.x, P.y), edge = sx < R.W * .06 ? -1 : sx > R.W * .94 ? 1 : 0;
    if (edge) G.cam.x += edge * 420 / Z() / 60;
    const half = R.W / 2 / Z(), halfY = R.H / 2 / Z();
    P.x = clamp(P.x, G.cam.x - half + 6, G.cam.x + half - 6); P.y = clamp(P.y, G.cam.y - halfY + 6, G.cam.y + halfY - 6);
    const clicks = Input.clicks.splice(0);
    look();
    let a = inp.confirm;
    if (clicks.length) { const c = clicks[clicks.length - 1]; [P.x, P.y] = screenToWorld(c.x, c.y); look(); a = true; }
    const hv = P.hover;
    if (inp.pause) { if (settings.controls === 'phone') { show('pause'); return; } resume(); return; }   // phone: ☰ is the only way to the full menu (settings, restart, quit)
    if (inp.swap || inp.swapBack) { show('pause'); return; }    // a stick click: the menu (settings, restart, quit)
    const rt = inp.sprint && !P.rtWas; P.rtWas = inp.sprint;
    if (a) {
      if (hv.kind === 'host') { if (P.sels.length === 1 && P.sels[0] === hv.o) { P.sels = []; P.sel = null; } else { P.sels = [hv.o]; P.sel = hv.o; P.last = hv.o; } Sound.fx.ui(); }
      else if (P.sels.length > 1) groupOrder(hv);
      else if (P.sel) { assign(P.sel, hv); P.last = P.sel; }
      else say(P.intro ? 'No hosts yet: the parasite has to get into someone first' : 'Choose one of your hosts first (' + btnName('strike') + ' / ' + btnName('dash') + ' flip through them)');
    }
    if (inp.strike || inp.dash) {   // RB / LB: next / previous host, chosen on its own, the pointer jumps to it
      const row = alive().filter(h => !P.intro).sort((p, q) => p.x - q.x || p.id - q.id);
      if (row.length) { let i = row.indexOf(P.sel); i = i < 0 ? (inp.strike ? 0 : row.length - 1) : (i + (inp.strike ? 1 : -1) + row.length) % row.length;
        const h = row[i]; P.sels = [h]; P.sel = h; P.last = h; P.x = h.x; P.y = h.y - 50 * h.H; G.cam.x = clamp(G.cam.x, h.x - R.W / 2 / Z() + 60, h.x + R.W / 2 / Z() - 60); look(); Sound.fx.ui(); }
    }
    if (inp.interact) {   // X: add the host under the pointer to the group, or every host on screen
      if (hv.kind === 'host') { const i = P.sels.indexOf(hv.o); if (i >= 0) P.sels.splice(i, 1); else P.sels.push(hv.o); P.sel = P.sels[P.sels.length - 1] || null; if (P.sel) P.last = P.sel; say(P.sels.length + ' chosen'); }
      else { const half = R.W / 2 / Z(); P.sels = alive().filter(h => Math.abs(h.x - G.cam.x) < half); P.sel = P.sels[0] || null; say(P.sels.length + ' chosen: every host on screen'); }
    }
    if (rt) { const i = FORMATIONS.indexOf(formation()); G.formation = FORMATIONS[(i + 1) % FORMATIONS.length].id; say('Formation: ' + formation().name + ' (' + formation().note + ')'); }   // RT: next formation
    if (inp.use) {   // Y: call back: the chosen hosts, or everyone
      const hs = P.sels.length ? P.sels : alive(); let n = 0;
      for (const h of hs) if (h.job || h.held) { h.job = null; h.held = false; h.task = null; n++; }
      say(n ? (P.sels.length ? n + ' back with the hive' : 'Everyone back with you (' + n + ' called back)') : 'Nobody to call back');
    }
    if (inp.hold) { if (P.sels.length) { P.sels = []; P.sel = null; Sound.fx.ui(); } else { resume(); return; } }   // B: let go of the choice, then resume
    bar();
  }
  // phones: in frozen time a tap on the world points and chooses (like a click), a drag slides the view
  { const T = { id: null };
    const el = $('game');
    if (el && el.addEventListener) {
      el.addEventListener('pointerdown', e => { if (e.pointerType !== 'touch' || UI.screen !== 'plan' || !P || (e.target.closest && e.target.closest('button'))) return; T.id = e.pointerId; T.x = e.clientX; T.y = e.clientY; T.cam = G.cam.x; T.moved = false; }, true);
      el.addEventListener('pointermove', e => { if (e.pointerId !== T.id || !P) return; const dx = e.clientX - T.x; if (Math.abs(dx) > 12) T.moved = true; if (T.moved) G.cam.x = T.cam - dx / Z(); }, true);
      const up = e => { if (e.pointerId !== T.id) return; T.id = null; if (!T.moved && P && UI.screen === 'plan') { Input.clicks.push({ x: e.clientX, y: e.clientY }); if (Input.clicks.length > 4) Input.clicks.shift(); } };
      el.addEventListener('pointerup', up, true); el.addEventListener('pointercancel', e => { if (e.pointerId === T.id) T.id = null; }, true);
    }
  }
  function bar() {
    const el = $('plan'); if (!el) return;
    el.classList.toggle('hidden', !P);
    if (!P) return;
    const A = btnName('jump'), B = btnName('hold'), X = btnName('interact'), Y = btnName('use'), V = Input.usingPad() ? 'LB + RB' : 'Esc';
    const hv = P.hover, sel = P.sel;
    let top;
    if (P.intro) top = 'Paused. No hosts to command yet';
    else if (P.sels.length > 1) top = hv.kind === 'host' ? A + '  Choose only this one' : A + '  ' + P.sels.length + ' hosts: ' + (hv.kind === 'go' ? 'go here' : hv.label.toLowerCase()) + ' (' + formation().name + ')';
    else if (!sel) top = hv && hv.kind === 'host' ? A + '  Choose this host' : 'Point at one of your hosts';
    else if (hv.kind === 'host') top = hv.o === sel ? A + '  Unchoose' : A + '  Choose this one instead';
    else top = A + '  ' + hv.label;
    $('planTop').textContent = top;
    const jobs = alive().filter(h => h.job).length, waiting = alive().filter(h => h.held && !h.job).length;
    $('planInfo').textContent = (P.msg && now() - P.msgT < 2.5 ? P.msg : (jobs ? jobs + ' with a job' : 'No jobs yet') + (waiting ? ' · ' + waiting + ' waiting' : ''));
    const RB = btnName('strike'), LB = btnName('dash'), RT = btnName('sprint'), Ypad = btnName('use');
    if (settings.controls === 'phone') { $('planKeys').textContent = 'Tap a host, then tap where it goes or what to do  ·  drag to look around  ·  S / D flip through hosts  ·  X add to group  ·  F formation: ' + formation().name + '  ·  Y call back  ·  B ' + (P.sels.length ? 'unchoose' : 'resume') + '  ·  ☰ menu'; return; }
    $('planKeys').textContent = 'Stick: pointer  ·  ' + LB + ' / ' + RB + ' flip through hosts  ·  ' + X + ' add to group  ·  ' + RT + ' formation: ' + formation().name + '  ·  ' + Ypad + ' call back  ·  ' + B + ' ' + (P.sels.length ? 'unchoose' : 'resume') + '  ·  stick click: menu';
  }
  function draw() {
    if (!P) return;
    const d = R.dpr, t = now();
    g.save(); g.setTransform(d, 0, 0, d, 0, 0);
    // every host: a ring, and its job as a line to where it will go
    for (const h of alive()) {
      const [hx, hy] = toScreen(h.x, h.y), on = P.sels.includes(h), j = h.job;
      if (j) {
        const tx = j.o ? j.o.x : j.x, [jx, jy] = toScreen(tx, j.o ? (j.o.y || 0) : groundAt(tx));
        g.strokeStyle = on ? 'rgba(255,120,120,.9)' : 'rgba(230,90,90,.55)'; g.lineWidth = 2; g.setLineDash([5, 6]); g.lineDashOffset = -t * 30;
        g.beginPath(); g.moveTo(hx, hy - 6); g.quadraticCurveTo((hx + jx) / 2, Math.min(hy, jy) - 40, jx, jy - 4); g.stroke(); g.setLineDash([]);
        g.fillStyle = 'rgba(240,110,110,.95)'; g.beginPath(); g.arc(jx, jy - 4, 4, 0, Math.PI * 2); g.fill();
        g.font = '12px Arial'; g.textAlign = 'center'; g.fillStyle = 'rgba(255,215,210,.95)'; g.fillText(JOB_TEXT[j.kind], jx, jy - 14);
      }
      const r = 16 * h.W * Z() / 2 + 8;
      g.strokeStyle = on ? `rgba(255,240,240,${.85 + Math.sin(t * 6) * .1})` : h.held ? 'rgba(200,170,120,.6)' : 'rgba(230,80,90,.5)'; g.lineWidth = on ? 2.6 : 1.6;
      g.beginPath(); g.ellipse(hx, hy + 1, r, r * .28, 0, 0, Math.PI * 2); g.stroke();
      if (h.held && !j) { g.font = '11px Arial'; g.textAlign = 'center'; g.fillStyle = 'rgba(230,205,160,.8)'; g.fillText(h.task ? 'holding' : 'waiting', hx, hy + 18); }
    }
    // the pointer, and what it is on
    const hv = P.hover;
    if (hv && hv.kind !== 'go') { const [ox, oy] = toScreen(hv.x, hv.y); g.strokeStyle = hv.kind === 'host' ? 'rgba(150,210,255,.85)' : 'rgba(255,150,140,.9)'; g.lineWidth = 1.6; g.beginPath(); g.arc(ox, oy - 20, 22 + Math.sin(t * 5) * 2, 0, Math.PI * 2); g.stroke(); }
    if (P.sel && P.sels.length === 1 && hv && hv.kind !== 'host') { const [hx, hy] = toScreen(P.sel.x, P.sel.y), [px, py] = toScreen(P.x, P.y); g.strokeStyle = 'rgba(255,200,200,.35)'; g.lineWidth = 1.2; g.setLineDash([2, 6]); g.beginPath(); g.moveTo(hx, hy - 6); g.lineTo(px, py); g.stroke(); g.setLineDash([]); }
    if (P.sels.length > 1 && hv && hv.kind === 'go') { const n = P.sels.length, dir = sgn(hv.x - P.sels.reduce((s, h) => s + h.x, 0) / n) || 1;
      for (const sx of formationSpots(hv.x, n, dir)) { const [qx, qy] = toScreen(sx, groundAt(sx)); g.strokeStyle = 'rgba(255,190,180,.7)'; g.lineWidth = 1.4; g.beginPath(); g.ellipse(qx, qy, 9, 3, 0, 0, Math.PI * 2); g.stroke(); } }
    const [px, py] = toScreen(P.x, P.y);
    g.strokeStyle = 'rgba(0,0,0,.7)'; g.lineWidth = 4; cross(px, py); g.strokeStyle = 'rgba(255,235,230,.95)'; g.lineWidth = 2; cross(px, py);
    g.restore();
  }
  function cross(x, y) { g.beginPath(); g.arc(x, y, 9, 0, Math.PI * 2); g.moveTo(x - 15, y); g.lineTo(x - 5, y); g.moveTo(x + 5, y); g.lineTo(x + 15, y); g.moveTo(x, y - 15); g.lineTo(x, y - 5); g.moveTo(x, y + 5); g.lineTo(x, y + 15); g.stroke(); }
  return { open, close, tick, draw, active: () => !!P, state: () => P, _assign: (h, hv) => { const q = P; if (!P) P = { sels: [], msg: '' }; assign(h, hv); if (!q) P = null; }, _under: (x, y) => under(x, y) };
})();

// a host with a job walks to it by itself and does it
function jobMove(h) {
  const j = h.job;
  if (j.o && !j.body && !j.annex && (j.o.alive === false || j.o.dead || j.o.taken || j.o.burst || (j.kind === 'infect' && !infectable(j.o)))) { h.job = null; return 0; }
  if (j.body && j.o.raised) { h.job = null; return 0; }
  const tx = j.body ? j.o.pts.hip.x : j.annex ? j.o.door : j.kind === 'infect' ? j.o.x - (j.o.face || 1) * 16 : j.o ? j.o.x + (j.kind === 'hold' && j.o.kind === 'valve' ? 14 : 0) : j.x, dx = tx - h.x;   // an infect job comes up behind them
  const reach = j.kind === 'infect' ? 24 : j.kind === 'use' ? 16 : 6;
  j.t += 1 / 60; if (h.jobCd > 0) { h.jobCd -= 1 / 60; return 0; }
  // an infect job has to get round to their back: standing in front of them is not "there"
  const behindOK = j.kind !== 'infect' || Math.abs(dx) < 10 || ((h.x - j.o.x) * (j.o.face || 1) < 0 && Math.abs(h.x - j.o.x) < 30);
  if (Math.abs(dx) < reach && behindOK && (h.ground || h.type === 'bird')) {
    // an infect job waits close by for an opening (back turned, busy, stunned) instead of being seen
    if (j.kind === 'infect' && !exposure(j.o, h) && (sees(j.o, h.x, h.y) >= 1 || (j.o.looking && (j.o.glance || 0) < (ENTRY_TIME.sneak || 2) + .2))) {   // a quick glance away is not long enough
      j.t -= 1 / 60 * .5; j.wait = (j.wait || 0) + 1 / 60; if (j.wait > 12) { h.job = null; hint('No opening came: they kept facing it. The host gave up', 2, true); } return 0; }
    doJob(h); return 0; }
  if (j.t > 30) { h.job = null; h.held = true; h.jobFail = j.kind; hint('A host could not get there and is waiting', 2, true); return 0; }
  return sgn(dx) * clamp(Math.abs(dx) / 40, .35, 1);
}
function doJob(h) {
  const j = h.job; h.job = null; h.vx *= .3;
  // done: it comes back to the hive
  if (j.kind === 'infect') { if (infectable(j.o)) startEntry(j.o, h); return; }   // straight in: from behind, unseen, it takes its time
  if (j.kind === 'use' && j.o) {
    if (LV.buttons.includes(j.o)) { barrier(j.o.barrier).locked = true; Sound.fx.machine(panOf(j.o.x)); return; }
    if (LV.tanks.includes(j.o)) { smashTank(j.o, [h]); if (!j.o.burst) { h.job = j; j.t = 0; h.jobCd = .5; } return; }   // keeps at it until the glass goes
    if (LV.pickups.includes(j.o)) { const all = LV.pickups; LV.pickups = [j.o]; pickUp([h]); const added = LV.pickups.filter(q => q !== j.o); LV.pickups = all.concat(added); return; }   // exactly the item it was sent for
    if ((LV.devices || []).includes(j.o)) { useNear({ kind: 'device', o: j.o }, [h]); return; }
    if (j.body) { reanimate(j.o, h); return; }
    if (j.annex) { goThrough(j.o, true, [h]); return; }
    if (j.o.type && CRITTERS[j.o.type]) { takeCritter(j.o, h); return; }
  }
  interact([h]);
  h.held = true; h.task = j.kind === 'hold' ? j.o : null;
  if (j.kind === 'hold') Sound.fx.valve(panOf(h.x));
}

// the progress of getting in, as a thin arc over the person
function drawEntries() {
  if (!G.entries || !G.entries.length) return;
  worldT(1);
  for (const e of G.entries) { const n = e.n, k = clamp(e.t / e.need, 0, 1), x = n.x, y = n.y - 112 * n.H;
    g.strokeStyle = 'rgba(0,0,0,.5)'; g.lineWidth = 4; g.beginPath(); g.arc(x, y, 8, 0, Math.PI * 2); g.stroke();
    g.strokeStyle = 'rgba(230,70,80,.95)'; g.lineWidth = 2.5; g.beginPath(); g.arc(x, y, 8, -Math.PI / 2, -Math.PI / 2 + k * Math.PI * 2); g.stroke(); }
}
