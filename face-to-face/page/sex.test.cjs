const { chromium } = require('playwright');
const SHOTS = { naked: { under: 0, cover: 0, wear: { arm: [0, 0], leg: [0, 0] }, cloth: null }, underwear: { under: 1, cover: 0, cloth: null }, dressed: { under: 1, cover: 1 } };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 480, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8000/');
  await p.waitForFunction(() => window.Y && window.Y.ready && window.Sex, null, { timeout: 30000 });
  for (const [n, o] of Object.entries(SHOTS)) { await p.evaluate(q => { NOSOLID = 1; NOHAIR = 1; Y.draw(q); }, o); await p.screenshot({ path: `sex-${n}.png` }); }
  for (const a of [0, 1]) { await p.evaluate(v => { Sex.setAngle(v); Y.draw(SHOTS.naked); }, a); await p.screenshot({ path: `sex-angle-${a}.png` }); }
  const r = await p.evaluate(() => ({ acts: ['strip', 'cup', 'rub', 'grind', 'thrust', 'climax'].filter(k => !Work.HOW[k]), duet: ['embrace', 'grind', 'entwine'].filter(k => !Duet.LOVE[k]), verts: Sex.geom(Y.shape, 0).pos.length / 3, vertsM: Sex.geom(Y.shape, 1).pos.length / 3 }));
  console.log(JSON.stringify({ ...r, errs, pass: !r.acts.length && !r.duet.length && r.verts > 100 && !errs.length }, null, 2));
  await b.close();
})();
