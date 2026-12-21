'use strict';
// SPREAD: drawing for props, devices, food, scanners, animals, side rooms, new floor effects and item icons.

// ---------- item icons, by shape ----------
function drawItemIcon(type) {
  const d = ITEMS[type]; if (!d || !d.icon) { ell(0, 0, 6, 6, '#8a9094'); return; }
  const [shape, c, a] = d.icon, acc = a || '#d8dcdc';
  switch (shape) {
    case 'stick': g.save(); g.rotate(-.5); rect(-15, -2, 30, 4, c); rect(10, -2.5, 6, 5, acc === '#d8dcdc' ? c : acc); g.restore(); break;
    case 'long': g.save(); g.rotate(-.35); rect(-18, -1.5, 36, 3, c); rect(14, -3, 5, 6, acc); g.restore(); break;
    case 'blade': g.save(); g.rotate(-.4); rect(-10, -1.5, 10, 3, '#3a3e42'); poly([[0, -2.5], [13, -1], [14, 1], [0, 2]], c); g.restore(); break;
    case 'axe': g.save(); g.rotate(-.5); rect(-14, -1.5, 26, 3, '#7a5a3a'); poly([[8, -2], [16, -8], [17, 6], [8, 2]], c); g.restore(); break;
    case 'tool': g.save(); g.rotate(-.4); rect(-12, -2, 22, 4, c); rect(8, -5, 6, 10, acc === '#d8dcdc' ? '#6a7074' : acc); g.restore(); break;
    case 'gun': rect(-10, -4, 20, 7, c); rect(-7, 2, 5, 8, '#24282a'); rect(10, -3, 5, 3, '#4a5054'); if (a) rect(-10, -4, 4, 3, a); break;
    case 'can': rect(-5, -9, 10, 17, c); rect(-5, -9, 10, 2, '#c8ccce'); if (a) rect(-5, -2, 10, 3, a); break;
    case 'spray': rect(-4, -6, 8, 14, c); rect(-2, -10, 4, 4, '#2a2e30'); rect(2, -10, 5, 2, '#2a2e30'); break;
    case 'bottle': rect(-4, -5, 8, 13, c); rect(-1.6, -11, 3.2, 6, c); if (a) ell(0, -12, 2.4, 2.4, a); break;
    case 'flask': poly([[-2, -10], [2, -10], [2, -4], [7, 7], [-7, 7], [-2, -4]], 'rgba(200,215,220,.55)'); poly([[-4.5, 1], [4.5, 1], [7, 7], [-7, 7]], c); break;
    case 'jar': rect(-6, -6, 12, 13, c); rect(-6.5, -8, 13, 3, '#8a9094'); break;
    case 'ball': ell(0, 0, 7, 7, c); if (a) ell(-2, -2, 2.6, 2.6, a); break;
    case 'box': rect(-8, -6, 16, 12, c); line(-8, -1, 8, -1, 'rgba(0,0,0,.25)', 1); if (a) rect(-3, -3, 6, 4, a); break;
    case 'syringe': g.save(); g.rotate(-.5); rect(-9, -2, 14, 4, 'rgba(220,230,235,.8)'); rect(-6, -1.5, 9, 3, c); line(5, 0, 12, 0, '#c8d0d4', 1); rect(-12, -3, 3, 6, '#8a9094'); g.restore(); break;
    case 'pill': ell(-3, 0, 4, 3, c); ell(3, 0, 4, 3, '#e8e8e8'); break;
    case 'card': rect(-8, -5, 16, 10, c); if (a) rect(-8, -5, 16, 3, a); break;
    case 'patch': rect(-7, -6, 14, 12, c); line(-7, 0, 7, 0, 'rgba(0,0,0,.2)', 1); break;
    case 'cup': rect(-5, -6, 10, 12, c); line(5, -3, 8, -1, c, 2); line(8, -1, 5, 3, c, 2); break;
    case 'phone': rect(-4, -7, 8, 14, c); if (a) ell(0, -4, 1.6, 1.6, a); break;
    default: ell(0, 0, 6, 6, c);
  }
}

// ---------- floor effects ----------
function drawZone2(z, cx, hw) {
  const fade = z.life !== undefined ? clamp(z.life / 2, 0, 1) : 1;
  switch (z.kind) {
    case 'water': ell(cx, 1, hw, 4, `rgba(120,160,190,${.32 * fade})`); for (let i = 0; i < 5; i++) ell(cx + (hash(i + z.x0) - .5) * hw * 1.6, 0, 20, 1.4, `rgba(210,230,240,${.25 * fade})`); break;
    case 'live': ell(cx, 1, hw, 4, `rgba(150,200,255,${.45 * fade})`); for (let i = 0; i < 6; i++) { const x = cx + (Math.random() - .5) * hw * 1.8; line(x, 0, x + rand(-10, 10), -rand(4, 16), 'rgba(200,230,255,.8)', 1); } break;
    case 'fuel': ell(cx, 1, hw, 4, `rgba(60,50,30,${.55 * fade})`); ell(cx - hw * .2, 0, hw * .5, 1.5, `rgba(160,120,200,${.18 * fade})`); break;
    case 'ice': ell(cx, 1, hw, 5, `rgba(200,235,250,${.5 * fade})`); for (let i = 0; i < 6; i++) { const x = cx + (hash(i * 7 + z.x0) - .5) * hw * 1.7; line(x - 6, 0, x + 6, -2, `rgba(255,255,255,${.5 * fade})`, 1); } break;
    case 'foam': for (let i = 0; i < 12; i++) ell(cx + (hash(i * 5 + z.x0) - .5) * hw * 1.8, -2, 10, 5, `rgba(235,240,238,${.55 * fade})`); break;
    case 'fire': for (let i = 0; i < 9; i++) { const x = cx + (hash(i * 3 + z.x0) - .5) * hw * 1.8, h = 18 + noise1(G.time * 6 + i) * 30; poly([[x - 9, 0], [x + 9, 0], [x + noise1(G.time * 9 + i) * 8 - 4, -h]], `rgba(255,${120 + i * 10},40,${.7 * fade})`); } break;
    case 'smoke': break;   // smoke is particles
    case 'glass': for (let i = 0; i < 14; i++) { const x = cx + (hash(i * 11 + z.x0) - .5) * hw * 1.9, s = .5 + Math.sin(G.time * 3 + i) * .5; poly([[x, 0], [x + 3, -1.5], [x + 5, 0]], `rgba(220,235,240,${.35 + s * .4})`); } break;
  }
}

// ---------- props ----------
function drawProp(p) {
  const T = PROP_TYPES[p.type], x = p.x - p.w / 2, y = p.y - p.h, w = p.w, h = p.h, hit = p.hitT > 0 ? 1 : 0;
  if (p.hitT > 0) p.hitT -= 1 / 60;
  g.save(); if (hit) g.translate(rand(-1.5, 1.5), 0);
  const col = T.col;
  switch (p.type) {
    case 'crate': case 'pallet': rect(x, y, w, h, col); g.strokeStyle = '#4a3420'; g.lineWidth = 2; g.strokeRect(x + 1, y + 1, w - 2, h - 2); if (h > 20) { line(x, y, x + w, y + h, '#5a4026', 3); line(x, y + h, x + w, y, '#5a4026', 3); } break;
    case 'crateM': rect(x, y, w, h, col); rect(x + 3, y + 3, w - 6, h - 6, '#4a5256'); for (let k = 0; k < 4; k++) rect(x + 6 + k * 9, y + 6, 3, h - 12, '#3a4044'); stripes(x, y + h - 6, w, 6); break;
    case 'box': rect(x, y, w, h, col); line(x, y + 6, x + w, y + 6, '#7a6440', 2); rect(x + w / 2 - 3, y, 6, h, 'rgba(200,180,120,.5)'); break;
    case 'barrelW': case 'barrelF': case 'barrelA': rect(x, y, w, h, lin(x, 0, x + w, 0, [[0, '#00000066'], [.35, col], [.6, col], [1, '#00000088']])); rect(x, y + 10, w, 3, '#00000044'); rect(x, y + h - 13, w, 3, '#00000044'); if (p.type === 'barrelF') { g.fillStyle = '#f0d040'; g.font = 'bold 9px Arial'; g.textAlign = 'center'; g.fillText('▲', p.x, y + h / 2 + 3); } if (p.type === 'barrelA') { g.fillStyle = '#20200a'; g.font = 'bold 8px Arial'; g.textAlign = 'center'; g.fillText('☣', p.x, y + h / 2 + 3); } break;
    case 'cylinder': rect(x + 2, y + 6, w - 4, h - 6, lin(x, 0, x + w, 0, [[0, '#123020'], [.4, col], [1, '#0a1a12']])); ell(p.x, y + 6, w / 2 - 2, 5, col); rect(p.x - 3, y - 2, 6, 8, '#8a9094'); break;
    case 'propane': ell(p.x, y + h * .55, w / 2, h * .48, '#d8d8d0'); rect(p.x - 4, y - 3, 8, 6, '#6a7074'); rect(x + 2, y + h - 4, w - 4, 4, '#8a8a80'); break;
    case 'cart': rect(x, y + 4, w, 4, col); rect(x, y + h - 12, w, 4, col); rect(x + 2, y + 4, 3, h - 10, col); rect(x + w - 5, y + 4, 3, h - 10, col); ell(x + 8, y + h - 3, 4, 4, '#1a1e20'); ell(x + w - 8, y + h - 3, 4, 4, '#1a1e20'); break;
    case 'chairR': rect(x + 4, y, w - 8, h * .45, col); rect(x, y + h * .45, w, 5, col); rect(p.x - 2, y + h * .5, 4, h * .35, '#4a4e54'); ell(x + 4, y + h - 3, 3, 3, '#111'); ell(x + w - 4, y + h - 3, 3, 3, '#111'); break;
    case 'sandbag': for (let k = 0; k < 2; k++) ell(x + w * (.28 + k * .44), y + h * .55, w * .26, h * .48, col); break;
    case 'cabinet': rect(x, y, w, h, col); for (let k = 0; k < 4; k++) { rect(x + 3, y + 3 + k * (h - 6) / 4, w - 6, (h - 6) / 4 - 2, '#7a8286'); rect(p.x - 5, y + 8 + k * (h - 6) / 4, 10, 2, '#2a2e30'); } break;
    case 'ice': g.globalAlpha = .85; rect(x, y, w, h, 'rgba(180,225,240,.8)'); rect(x + 3, y + 3, w * .4, 3, 'rgba(255,255,255,.7)'); g.globalAlpha = 1; break;
    case 'spool': case 'ball': ell(p.x, y + h / 2, w / 2, h / 2, col); ell(p.x, y + h / 2, w / 5, h / 5, p.type === 'ball' ? '#9aa2a6' : '#5a4022'); if (p.type === 'ball') ell(p.x - w / 6, y + h / 3, w / 8, h / 10, 'rgba(255,255,255,.35)'); break;
    case 'cooler': rect(x + 2, y, w - 4, h, 'rgba(120,180,230,.55)'); rect(x + 4, y + h * .3, w - 8, h * .7, 'rgba(90,150,220,.55)'); break;
    case 'mattress': rect(x, y, w, h, col); for (let k = 1; k < 5; k++) ell(x + k * w / 5, y + h / 2, 2, 2, '#9a9080'); break;
    case 'battery': rect(x, y, w, h, col); rect(x + 4, y - 3, 5, 3, '#c83030'); rect(x + w - 9, y - 3, 5, 3, '#2a2a2a'); rect(x, y + 4, w, 3, '#e0c040'); break;
    case 'dewar': rect(x + 2, y + 8, w - 4, h - 8, '#c8d0d4'); ell(p.x, y + 8, w / 2 - 2, 6, '#e0e6e8'); rect(p.x - 3, y, 6, 8, '#8a9094'); if (Math.random() < .2) G.particles.push({ x: p.x, y: y, vx: rand(-10, 10), vy: -20, size: rand(4, 8), life: .8, kind: 'mistpuff' }); break;
    default: rect(x, y, w, h, col);
  }
  if (p.heat > .2 && !T.melts) rect(x, y, w, h, `rgba(255,90,30,${clamp(p.heat / 2, 0, .4)})`);
  if (p.leaking && Math.random() < .3) G.particles.push({ x: p.x + rand(-4, 4), y: p.y - p.h * .4, vx: rand(-30, 30), vy: 0, size: 2, life: .6, kind: 'fluid', c: T.leak === 'fuel' ? [70, 60, 30] : T.leak === 'acid' ? [200, 225, 60] : [120, 170, 220] });
  if (p.contents && !p.gone) { g.globalAlpha = .55 + Math.sin(G.time * 3 + p.x) * .25; ell(p.x + w / 2 - 6, y + 6, 3, 3, '#ffd890'); g.globalAlpha = 1; }
  g.restore();
}
function drawProps(l, r) { for (const p of LV.props || []) if (!p.gone && p.x > l - 100 && p.x < r + 100) drawProp(p); }

// ---------- devices ----------
function drawFood(d) {
  const x = d.x, y = (d.y || -60) + 13;   // sits on the bench top (~ -47)
  if (d.eaten) { if (d.type === 'cooler' || d.type === 'coffeepot') {} else { rect(x - 6, y - 2, 12, 2, 'rgba(200,190,170,.5)'); return; } }
  switch (d.type) {
    case 'mug': case 'tea': rect(x - 5, y - 11, 10, 11, d.type === 'mug' ? '#e8e0d0' : '#4a7a9a'); line(x + 5, y - 8, x + 8, y - 6, '#c8c0b0', 2); line(x + 8, y - 6, x + 5, y - 3, '#c8c0b0', 2); if (!d.eaten && Math.random() < .08) G.particles.push({ x: x + rand(-2, 2), y: y - 12, vx: rand(-4, 4), vy: -14, size: rand(2, 4), life: 1, kind: 'mistpuff' }); break;
    case 'sandwich': poly([[x - 10, y], [x + 10, y], [x - 2, y - 9]], '#d8b878'); line(x - 9, y - 1, x + 8, y - 1, '#7ab050', 2); break;
    case 'lunchbox': rect(x - 10, y - 9, 20, 9, '#c84a4a'); rect(x - 4, y - 12, 8, 3, '#2a2e30'); break;
    case 'donuts': case 'pizza': rect(x - 14, y - 4, 28, 4, d.type === 'pizza' ? '#c8a060' : '#e8d0b0'); for (let k = 0; k < 3; k++) ell(x - 8 + k * 8, y - 6, 4, 2.5, d.type === 'pizza' ? '#d8a040' : '#c86a8a'); break;
    case 'waterbottle': rect(x - 3, y - 14, 6, 14, 'rgba(140,190,230,.7)'); rect(x - 2, y - 17, 4, 3, '#3a6ad0'); break;
    case 'soda': rect(x - 3, y - 10, 6, 10, '#c83030'); break;
    case 'fruit': ell(x, y - 2, 11, 3, '#8a8a80'); ell(x - 4, y - 6, 4, 4, '#c83a2a'); ell(x + 3, y - 6, 4, 4, '#7ab040'); ell(x, y - 9, 4, 4, '#e8c040'); break;
    case 'noodles': case 'yoghurt': rect(x - 5, y - 11, 10, 11, d.type === 'noodles' ? '#e8e0c8' : '#f0f0f8'); rect(x - 5, y - 11, 10, 2, '#c83030'); break;
    case 'biscuits': rect(x - 9, y - 8, 18, 8, '#3a5a9a'); ell(x, y - 8, 9, 2, '#4a6aaa'); break;
    case 'cooler': { const yy = d.y || 0; rect(x - 12, yy - 50, 24, 50, '#d8dcd8'); rect(x - 10, yy - 80, 20, 30, d.eaten ? 'rgba(140,180,220,.2)' : 'rgba(110,170,230,.6)'); rect(x - 3, yy - 40, 6, 4, '#3a6ad0'); break; }
    case 'coffeepot': rect(x - 9, y - 16, 18, 16, '#2a2e30'); rect(x - 7, y - 12, 14, 10, d.eaten ? 'rgba(80,50,30,.2)' : 'rgba(80,50,30,.9)'); break;
  }
  if (d.tainted && !d.eaten) { const a = .35 + Math.sin(G.time * 4 + x) * .2; ell(x, y - 6, 6, 4, `rgba(160,30,50,${a})`); }
}
function drawDevice(d) {
  const D = DEVICES[d.type]; if (!D) return;
  if (D.food) return drawFood(d);
  const x = d.x, dead = d.broken || (d.off > 0 && D.powered), y = d.y || -60;
  switch (d.type) {
    case 'fusebox': rect(x - 14, -150, 28, 40, '#4a5054'); rect(x - 12, -148, 24, 36, d.cut ? '#2a2020' : '#3a4044'); line(x, -140, x + (d.cut ? -6 : 6), -124, '#c8c8c0', 3); lamp(x + 8, -144, !d.cut, 2.5); break;
    case 'firealarm': rect(x - 7, -125, 14, 18, '#c82a2a'); rect(x - 4, -120, 8, 6, d.used ? '#5a1a1a' : '#f0f0f0'); break;
    case 'lights': rect(x - 5, -110, 10, 14, '#d8d8d0'); rect(x - 2, -106, 4, 6, d.on === false ? '#8a8a80' : '#4a4a44'); break;
    case 'terminal': case 'printer': rect(x - 18, -47, 36, 4, '#2a2e30'); monitor(x - 14, -47, 28, 20, !dead); break;
    case 'vending': rect(x - 26, -118, 52, 118, '#2a3a5a'); rect(x - 20, -110, 30, 80, dead ? '#141a24' : '#3a5a7a'); for (let k = 0; k < 4; k++) for (let j = 0; j < 3; j++) rect(x - 18 + j * 10, -106 + k * 18, 7, 12, ['#c84a4a', '#e8c040', '#4ab060', '#e8e0d0'][(k + j) % 4]); rect(x + 14, -90, 8, 14, '#1a1e24'); break;
    case 'coffee': rect(x - 14, -72, 28, 25, '#26292b'); rect(x - 10, -66, 20, 14, '#1a1c1e'); rect(x - 6, -60, 12, 10, 'rgba(90,60,30,.9)'); if (Math.random() < .05) G.particles.push({ x, y: -72, vx: 0, vy: -16, size: 3, life: 1, kind: 'mistpuff' }); break;
    case 'radio': rect(x - 12, -60, 24, 13, '#5a4a3a'); ell(x - 5, -54, 4, 4, '#2a2420'); break;
    case 'intercom': case 'pa': rect(x - 8, -130, 16, 24, '#3a4044'); for (let k = 0; k < 4; k++) line(x - 5, -126 + k * 4, x + 5, -126 + k * 4, '#1a1e20', 1.5); break;
    case 'shower': pipeV(x, -260, -200, 3, '#c8c040'); ell(x, -200, 14, 4, '#c8c040'); rect(x + 8, -170, 4, 30, '#c8c040'); break;
    case 'dewarTap': rect(x - 12, -90, 24, 90, '#c8d0d4'); rect(x - 4, -98, 8, 8, '#8a9094'); stripes(x - 12, -30, 24, 6, '#3a6ad0', '#c8d0d4'); break;
    case 'autoclave': rect(x - 28, -110, 56, 110, '#a8b0b4'); ell(x, -60, 18, 18, '#6a7074'); ell(x, -60, 14, 14, '#3a4044'); break;
    case 'centrifuge': rect(x - 16, -64, 32, 17, '#d8dcd8'); ell(x, -64, 13, 3, '#8a9094'); if (d.spin > 0) { ell(x, -64, 13, 3, `rgba(255,255,255,${Math.random() * .6})`); } break;
    case 'gasmain': pipeH(x - 40, x + 40, -30, 6, '#6a8a4a'); ell(x, -30, 10, 10, '#c8302a'); rect(x - 2, -44, 4, 14, '#c8302a'); break;
    case 'breaker': rect(x - 10, -140, 20, 34, '#4a5054'); line(x, -124, x, -124 - 14, '#e0e0d8', 4); break;
    case 'camera': rect(x - 3, WORLD.ceiling + 10, 6, 60, '#2a2e30'); g.save(); g.translate(x, WORLD.ceiling + 74); g.rotate((d.pan || 0) * .6); rect(-12, -6, 24, 12, '#d8dcd8'); ell(12, 0, 4, 4, dead ? '#2a2a2a' : '#c83030'); g.restore(); break;
    case 'turret': rect(x - 12, -260, 24, 18, '#3a4044'); rect(x + (d.aim || 1) * 8 - 3, -254, 18 * (d.aim || 1), 5, '#2a2e30'); ell(x, -251, 4, 4, dead ? '#2a2a2a' : G.alarm ? '#ff3030' : '#3a6a3a'); break;
    case 'laser': if (!dead) { line(x, -6, x, -40, `rgba(255,40,40,${.5 + Math.sin(G.time * 20) * .2})`, 1.5); } rect(x - 4, -44, 8, 6, '#2a2e30'); rect(x - 4, -2, 8, 4, '#2a2e30'); break;
    case 'incubator': case 'freezer': rect(x - 22, -96, 44, 96, d.type === 'freezer' ? '#d8e0e4' : '#c8ccc8'); rect(x - 16, -88, 32, 50, d.used ? '#2a2e30' : d.type === 'freezer' ? '#9ab0c0' : 'rgba(160,200,140,.5)'); break;
    case 'locker': case 'armory': rect(x - 16, -120, 32, 120, d.type === 'armory' ? '#3a4a3a' : '#5a6a74'); line(x, -116, x, -4, '#2a3034', 1.5); rect(x + 4, -64, 3, 10, '#c8c8c0'); if (d.used) rect(x - 16, -120, 14, 120, '#1a1e20'); break;
    case 'medkit': case 'extcabinet': rect(x - 13, -110, 26, 30, d.type === 'medkit' ? '#e8e8e8' : '#c82a2a'); if (d.type === 'medkit') { rect(x - 2, -104, 4, 18, '#c82a2a'); rect(x - 8, -97, 16, 4, '#c82a2a'); } else rect(x - 9, -106, 18, 22, d.used || d.broken ? '#2a1010' : 'rgba(200,220,230,.4)'); break;
    case 'toolboard': rect(x - 30, -150, 60, 60, '#6a5a3a'); for (let k = 0; k < 5; k++) rect(x - 24 + k * 11, -142, 3, 30 + (k % 2) * 10, '#8a9094'); break;
    case 'chemshelf': shelfUnit(x - 35, 70, 110); break;
    case 'window': if (!d.broken) rect(x - 30, -170, 60, 80, 'rgba(150,190,200,.18)'); g.strokeStyle = '#2a3236'; g.lineWidth = 4; g.strokeRect(x - 30, -170, 60, 80); break;
    case 'hoist': pipeV(x, WORLD.ceiling, -200, 3, '#6a7074'); rect(x - 10, -200, 20, 14, '#c8a030'); line(x, -186, x, -120, '#8a9094', 2); break;
    case 'sprinkler': pipeV(x, -200, -80, 4, '#c82a2a'); ell(x, -80, 8, 8, '#c82a2a'); break;
    case 'pump': rect(x - 18, -40, 36, 40, '#3a5a7a'); ell(x, -20, 10, 10, '#2a3a4a'); break;
    case 'scanArch': {
      const flag = d.flag > 0 && Math.sin(G.time * 20) > 0, c = dead ? '#2a2e30' : flag ? '#ff3030' : '#40c080';
      rect(x - 24, -130, 6, 130, '#5a6266'); rect(x + 18, -130, 6, 130, '#5a6266'); rect(x - 24, -136, 48, 10, '#4a5054'); rect(x - 18, -132, 36, 3, c);
      if (!dead) { g.globalAlpha = .18; rect(x - 18, -126, 36, 126, flag ? '#ff4040' : '#40ff90'); g.globalAlpha = 1; }
      break;
    }
    case 'areaScan': {
      rect(x - 16, WORLD.ceiling + 6, 32, 18, '#3a4044'); ell(x, WORLD.ceiling + 26, 8, 5, dead ? '#2a2a2a' : d.warn ? '#ff4030' : '#40c080');
      if (!dead && d.warn) { const k = (d.phase - (d.period - 1.2)) / 1.2; g.globalAlpha = .25; poly([[x, WORLD.ceiling + 26], [x - d.r, 0], [x + d.r, 0]], '#ff3030'); g.globalAlpha = .7; line(x - d.r + k * d.r * 2, 0, x, WORLD.ceiling + 26, '#ff5040', 2); g.globalAlpha = 1; }
      if (d.pulse > 0) { d.pulse -= 1 / 60; g.globalAlpha = d.pulse; poly([[x, WORLD.ceiling + 26], [x - d.r, 0], [x + d.r, 0]], d.flag > 0 ? '#ff2020' : '#60ffb0'); g.globalAlpha = 1; }
      break;
    }
    case 'reader': rect(x - 7, -82, 14, 22, '#2a2e30'); rect(x - 5, -79, 10, 5, CLEAR[d.access] || '#888'); ell(x, -66, 2.5, 2.5, barrier(d.door) && barrier(d.door).locked ? '#40c080' : '#c83030'); break;
    case 'foodcart': rect(x - 30, -44, 60, 4, '#b8c0c4'); rect(x - 30, -18, 60, 4, '#b8c0c4'); rect(x - 28, -40, 3, 30, '#8a9094'); rect(x + 25, -40, 3, 30, '#8a9094'); rect(x - 24, -54, 48, 10, '#e8d8b8'); for (let k = 0; k < 4; k++) ell(x - 18 + k * 12, -55, 5, 3, ['#d8a040', '#c86a8a', '#e8e0d0', '#7ab050'][k]); ell(x - 22, -5, 5, 5, '#1a1e20'); ell(x + 22, -5, 5, 5, '#1a1e20'); if (d.tainted) ell(x, -52, 8, 3, 'rgba(160,30,50,.4)'); break;
    case 'ratcage': case 'birdcage': { rect(x - 18, -66, 36, 19, d.used ? 'rgba(0,0,0,0)' : 'rgba(0,0,0,0)'); g.strokeStyle = '#9aa0a4'; g.lineWidth = 1; for (let k = 0; k <= 6; k++) line(x - 18 + k * 6, -66, x - 18 + k * 6, -47, '#9aa0a4', 1); rect(x - 18, -68, 36, 3, '#8a9094'); if (d.used) line(x + 18, -66, x + 30, -58, '#9aa0a4', 2); break; }
    case 'annexDoor': break;
  }
}
function drawDevices(l, r) { for (const d of LV.devices || []) if (d.x > l - 200 && d.x < r + 200) drawDevice(d); }

// ---------- animals ----------
function drawCritter(J, h, o = {}) {
  const T = CRITTERS[h.type], f = h.face || 1, x = h.x, y = h.y, dead = o.dead, run = Math.abs(h.vx) > 20;
  g.save(); g.translate(x, y); g.scale(f, 1);
  const host = h.infected, col = T.col, tw = h.twitch > 0 ? (Math.random() - .5) * 2 : 0;
  if (h.type === 'rat') {
    const b = run ? Math.sin(G.time * 30) * 1.5 : 0;
    g.strokeStyle = '#c8a8a0'; g.lineWidth = 1.4; g.beginPath(); g.moveTo(-9, -4); g.quadraticCurveTo(-18, -2 + Math.sin(G.time * 8) * 3, -24, -6); g.stroke();
    ell(0 + tw, -6 + b, 11, 6, OUTLINE); ell(0 + tw, -6 + b, 10, 5.2, col); ell(9, -8 + b, 5, 4, col); ell(13, -8 + b, 2, 1.6, '#d8a8a0'); ell(7, -12 + b, 2.2, 2.6, '#d8b0a8'); ell(10.5, -9 + b, 1, 1, host ? parC(1, 50) : '#0a0a0a');
    for (const k of [-6, 5]) line(k, -2 + b, k + (run ? Math.sin(G.time * 30 + k) * 3 : 0), 0, '#d8b0a8', 1.5);
    if (host) ell(-2, -10 + b, 4, 1.4, parC(.6, 35));
  } else if (h.type === 'cat') {   // a lean grey lab cat: low when stalking, stretched when it runs
    const sp = Math.abs(h.vx), crouch = sp > 20 && sp < 100 ? 3 : 0, b = sp > 120 ? Math.sin(G.time * 22) * 2 : 0, air = !h.ground;
    g.strokeStyle = col; g.lineWidth = 2.6; g.lineCap = 'round'; g.beginPath(); g.moveTo(-14, -14 + crouch); g.quadraticCurveTo(-26, -22 + Math.sin(G.time * 3) * 4 - crouch, -24, -32 + crouch * 2); g.stroke();
    ell(tw, -14 + crouch + b * .3, 16, 7.5, OUTLINE); ell(tw, -14 + crouch + b * .3, 15, 6.6, col);
    ell(15, -19 + crouch * 1.4, 7, 6, OUTLINE); ell(15, -19 + crouch * 1.4, 6.2, 5.3, col);
    poly([[11, -23 + crouch * 1.4], [12, -30 + crouch * 1.4], [15.5, -24 + crouch * 1.4]], col); poly([[16, -24 + crouch * 1.4], [19, -30 + crouch * 1.4], [20.5, -22 + crouch * 1.4]], col);
    ell(18, -20 + crouch * 1.4, 1.4, 1.1, host ? parC(1, 50) : '#c8d040');
    for (const [k, ph] of [[-10, 0], [-6, 2], [8, 1], [12, 3]]) { const s2 = air ? -3 : sp > 20 ? Math.sin(G.time * 18 + ph) * 4 : 0; line(k, -9 + crouch, k + s2, 0 + (air ? -4 : 0), col, 2.4); }
    if (host) ell(-2, -20 + crouch, 5, 1.6, parC(.6, 35));
  } else {
    const fl = !h.ground ? Math.sin(G.time * 28) : 0;
    ell(0 + tw, -9, 8, 6, OUTLINE); ell(0 + tw, -9, 7.2, 5.4, col); ell(6, -15, 4, 4, '#5a6470'); poly([[9, -15], [13, -14], [9, -13]], '#d8a040'); ell(7, -16, 1, 1, host ? parC(1, 50) : '#0a0a0a');
    ell(5, -11, 3, 2, '#6a8a7a'); poly([[-6, -9], [-13, -7], [-6, -6]], '#4a5460');
    g.save(); g.translate(-1, -11); g.rotate(-.4 - fl * .9); ell(-4, 0, 7, 2.6, '#7a8490'); g.restore();
    if (h.ground) { line(-1, -4, -2, 0, '#c87a60', 1.2); line(2, -4, 3, 0, '#c87a60', 1.2); }
    if (host) ell(-1, -13, 3.5, 1.2, parC(.6, 35));
  }
  g.restore();
}

// ---------- marks on people: wounds, clearance badges, scanners, status, eating ----------
function drawMarks(n) {
  if (isCritter(n)) return;
  const J = pose(n, G.time), f = J.dir || n.face || 1;
  if (n.wound > G.time && !n.infected) { const a = .55 + Math.sin(G.time * 5 + n.id) * .25; ell(J.neck[0] + f * 2, J.neck[1] + 6, 3, 4, `rgba(150,10,20,${a})`); if (Math.random() < .05) G.particles.push({ x: J.neck[0], y: J.neck[1] + 10, vx: 0, vy: 30, size: 1.4, life: 1, kind: 'blood' }); }
  if (n.access) { const c = J.neck; rect(c[0] - f * 4 - 2.5, c[1] + 10, 5, 7, CLEAR[n.access]); rect(c[0] - f * 4 - 2.5, c[1] + 10, 5, 2, '#e8e8e8'); }
  if (n.scanner && !n.infected) { const hnd = J.handF; rect(hnd[0] - 2, hnd[1] - 8, 5, 10, '#2a2e30'); ell(hnd[0] + .5, hnd[1] - 6, 1.6, 1.6, n.scanT > 0 && Math.sin(G.time * 24) > 0 ? '#ff3030' : '#40c080'); if (n.scanT > 0) { g.globalAlpha = .2; poly([[hnd[0], hnd[1] - 6], [hnd[0] + f * 140, hnd[1] - 50], [hnd[0] + f * 140, hnd[1] + 40]], '#ff4040'); g.globalAlpha = 1; } }
  if (n.sip > 0) { n.sip -= 1 / 60; const hnd = J.handF; rect(hnd[0] - 3, hnd[1] - 9, 6, 8, '#e8e0d0'); }
  const s = n.st; if (s) {
    if (s.stun > 0 || (n.state === 'out' && !n.infected)) for (let k = 0; k < 3; k++) { const a = G.time * 4 + k * 2.1; ell(J.head[0] + Math.cos(a) * 9, J.head[1] - 12 + Math.sin(a) * 3, 1.8, 1.8, '#f0e0a0'); }
    if (s.blind > 0) rect(J.head[0] - 5, J.head[1] - 3, 10, 3, 'rgba(240,240,240,.6)');
    if (s.chill > 0) { g.globalAlpha = .25; ell(n.x, n.y - 50 * n.H, 16 * n.W, 52 * n.H, '#bfe8ff'); g.globalAlpha = 1; }
    if (s.drowsy > 0 && Math.random() < .02) G.particles.push({ x: J.head[0], y: J.head[1] - 10, vx: 10, vy: -20, size: 2, life: 1.2, kind: 'mote' });
  } else if (n.state === 'out' && !n.infected) for (let k = 0; k < 3; k++) { const a = G.time * 4 + k * 2.1; ell(J.head[0] + Math.cos(a) * 9, J.head[1] - 12 + Math.sin(a) * 3, 1.8, 1.8, '#f0e0a0'); }
  if (n.infected && n.armorHits > 0) { g.globalAlpha = .3; ell(n.x, n.y - 50 * n.H, 18 * n.W, 54 * n.H, 'rgba(240,230,190,1)'); g.globalAlpha = 1; }
}

// ---------- side rooms ----------
// from the corridor: a door and a window into the room; inside: walls, a door back out
function drawAnnexFront(a) {
  const x = a.door;
  doorFrame(x - 29);
  // the window shows what is inside, small and dim
  const wx = x + 50, wy = -175, ww = 130, wh = 70;
  rect(wx - 4, wy - 4, ww + 8, wh + 8, '#1a2023'); rect(wx, wy, ww, wh, 'rgba(60,80,86,.9)');
  g.save(); g.beginPath(); g.rect(wx, wy, ww, wh); g.clip();
  const k = ww / a.w;
  for (const n of [...G.npcs, ...G.hosts]) if (annexOf(n.x) === a) { const px = wx + (n.x - a.x0) * k; if (isCritter(n)) ell(px, wy + wh - 3, 2, 1.4, '#3a3632'); else { ell(px, wy + wh - 14, 3, 9, n.infected ? '#5a2a30' : '#1e2628'); ell(px, wy + wh - 26, 2.6, 3, '#1e2628'); } }
  for (const p of LV.pickups) if (!p.taken && annexOf(p.x) === a) { const px = wx + (p.x - a.x0) * k; ell(px, wy + wh - 6, 3, 3, `rgba(255,220,140,${.6 + Math.sin(G.time * 4) * .3})`); }
  for (const d of LV.devices) if (annexOf(d.x) === a && DEVICES[d.type]) { const px = wx + (d.x - a.x0) * k; rect(px - 3, wy + wh - 16, 6, 10, '#2a3438'); }
  rect(wx, wy, ww, wh, 'rgba(140,180,190,.12)'); line(wx + 6, wy + 4, wx + 30, wy + wh - 6, 'rgba(255,255,255,.08)', 6);
  g.restore();
  sign(x - 30, -150, 60, 14, a.title || 'STORE', '#c9d0cc');
}
function drawAnnexInside(a) { doorFrame(a.x0 + 41); sign(a.x0 + 40, -150, 60, 14, 'EXIT', '#9ad0a0'); }
function drawAnnexes(l, r) { for (const a of LV.annexes || []) { if (a.door > l - 300 && a.door < r + 300) drawAnnexFront(a); if (a.x0 + a.w > l && a.x0 < r) drawAnnexInside(a); } }

// a solid wall (side room ends, the facility's far end) with an optional duct grille at its foot
function drawWall(b) {
  rect(b.x - 22, WORLD.ceiling, 44, -WORLD.ceiling, lin(b.x - 22, 0, b.x + 22, 0, [[0, '#1a1e20'], [.5, '#2e3538'], [1, '#1a1e20']]));
  if (b.duct) { rect(b.x - 22, -26, 44, 26, '#0a0c0e'); for (let k = 0; k < 6; k++) line(b.x - 22 + k * 8 + 4, -26, b.x - 22 + k * 8 + 4, 0, '#4a5256', 1.6); rect(b.x - 24, -28, 48, 3, '#5a6266'); }
}

// whole-screen effects: a flashbang's white, a door's fade, dark rooms
function drawScreenFx() {
  const W = R.c.width, H = R.c.height;
  if (G.fade > 0) { g.fillStyle = `rgba(0,0,0,${clamp(G.fade * 1.6, 0, 1)})`; g.fillRect(0, 0, W, H); }
  if (G.flash > 0) { g.fillStyle = `rgba(255,255,250,${clamp(G.flash, 0, 1)})`; g.fillRect(0, 0, W, H); }
}
function drawDark(l, r) { for (const q of G.dark || []) if (q.x1 > l && q.x0 < r) { g.fillStyle = 'rgba(2,3,5,.62)'; g.fillRect(q.x0, WORLD.ceiling - 50, q.x1 - q.x0, -WORLD.ceiling + 200); } }
// a thrown or fired thing in flight
function drawProjectiles() { for (const p of G.proj || []) { const def = ITEMS[p.item]; if (def && def.cat === 'thrown') { g.save(); g.translate(p.x, p.y); g.rotate(G.time * 10); g.scale(.8, .8); drawItemIcon(p.item); g.restore(); } else line(p.x, p.y, p.x - p.vx * .02, p.y - p.vy * .02, def && def.el === 'shock' ? '#c8e0ff' : '#f0e0b0', 2); } }
// the intro's bench: the things that are different every run
function drawIntroItems() {
  const I = G.intro; if (!I || !I.items) return;
  const r = introWatcher();
  for (const it of I.items) {
    if (it.gone) continue;
    let x = it.x, y = -52;
    if (it.sip && r) { const hnd = pose(r, G.time).handF; x = hnd[0]; y = hnd[1] + 4; }
    if (it.falling) { it.falling += 1 / 60; y = Math.min(0, -52 + it.falling * it.falling * 600); x += it.falling * 20; }
    if (it.type === 'mug' || it.type === 'tea') { rect(x - 5, y - 11, 10, 11, it.type === 'mug' ? '#e8e0d0' : '#4a7a9a'); line(x + 5, y - 8, x + 8, y - 6, '#c8c0b0', 2); line(x + 8, y - 6, x + 5, y - 3, '#c8c0b0', 2); if (Math.random() < .06) G.particles.push({ x: x + rand(-2, 2), y: y - 12, vx: rand(-4, 4), vy: -14, size: rand(2, 4), life: 1, kind: 'mistpuff' }); }
    else if (it.type === 'sandwich') { poly([[x - 10, y], [x + 10, y], [x - 2, y - 9]], '#d8b878'); line(x - 9, y - 1, x + 8, y - 1, '#7ab050', 2); }
    else if (it.type === 'scalpel' && it.trap) { rect(x - 8, y - 2, 9, 2, '#3a3e42'); poly([[x + 1, y - 2], [x + 4, y - 10], [x + 6, y - 9], [x + 4, y - 2]], '#e0e8ec'); }
    else if (it.type === 'scalpel') { rect(x - 8, y - 2, 9, 2, '#3a3e42'); poly([[1, y - 2.4], [11, y - 1.6], [11, y - .4], [1, y]].map(p => [x + p[0], p[1]]), '#d0d8dc'); }
    else if (it.type === 'slide') for (let k = 0; k < 3; k++) rect(x - 9 + k * 2, y - 2 - k * 1.5, 16, 1.5, 'rgba(200,225,230,.7)');
    else if (it.type === 'fly') drawFly(x, it.y || -53, false);
    else if (it.type === 'beaker') { poly([[x - 4, y - 16], [x + 4, y - 16], [x + 4, y - 10], [x + 8, y], [x - 8, y], [x - 4, y - 10]], 'rgba(200,225,230,.35)'); poly([[x - 6, y - 4], [x + 6, y - 4], [x + 8, y], [x - 8, y]], 'rgba(220,200,120,.7)'); }
    else if (it.type === 'rat') {   // a wire cage with a rat pacing in it
      rect(x - 16, y - 22, 32, 22, 'rgba(20,24,26,.35)'); for (let k = -14; k <= 14; k += 4) line(x + k, y - 22, x + k, y, 'rgba(170,180,184,.7)', 1);
      line(x - 16, y - 22, x + 16, y - 22, '#a8b0b4', 2); line(x - 17, y, x + 17, y, '#6a7276', 2);
      const rx = x + Math.sin(G.time * 1.3) * 8; ell(rx, y - 4, 6, 3.4, '#8a8078'); ell(rx + 5 * Math.sign(Math.cos(G.time * 1.3)), y - 5, 2.4, 2, '#9a9088'); line(rx - 6, y - 3, rx - 12, y - 1, '#c09a90', 1);
    }
  }
  if (I.fly) drawFly(I.fly.x, I.fly.y + (I.fly.hy || 0), true);
}
function drawFly(x, y, ridden) {
  const f = Math.sin(G.time * 90) * 3;
  ell(x - 2, y - 2 - Math.abs(f) * .3, 3.4, 1.4 + Math.abs(f) * .3, 'rgba(210,220,225,.55)'); ell(x + 2, y - 2 - Math.abs(f) * .3, 3.4, 1.4 + Math.abs(f) * .3, 'rgba(210,220,225,.55)');
  ell(x, y, 2.6, 1.8, '#111'); ell(x + 2.2, y - .2, 1.2, 1.2, '#3a1010');
  if (ridden) line(x - 1, y + 1.5, x - 5, y + 3.5, '#b02a3c', 1.6);
}
