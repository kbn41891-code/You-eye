const { chromium } = require('playwright');
const SHOTS = { naked: { under: 0, cover: 0, wear: { arm: [0, 0], leg: [0, 0] }, cloth: null }, underwear: { under: 1, cover: 0, cloth: null }, dressed: { under: 1, cover: 1 } };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader'] }), p = await b.newPage({ viewport: { width: 480, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8000/');
  await p.waitForFunction(() => window.Fig && window.Sex && window.Work && window.Duet, null, { timeout: 30000 });
  await p.evaluate(async () => { window.TEST = true; const c = document.createElement('canvas'); c.width = 480; c.height = 900; document.body.append(c); window.testFig = Fig(c); await testFig.body({ who: { sex: 0 }, look: {} }); });
  for (const [n, o] of Object.entries(SHOTS)) { await p.evaluate(q => testFig.draw(q), o); await p.screenshot({ path: `sex-${n}.png` }); }
  for (const a of [0, 1]) { await p.evaluate(v => { Sex.setAngle(v); testFig.draw(SHOTS.naked); }, a); await p.screenshot({ path: `sex-angle-${a}.png` }); }
  const r = await p.evaluate(async () => {
    const acts = ['strip', 'cup', 'rub', 'grind', 'thrust', 'climax'].filter(k => !Work.HOW[k]), duet = ['embrace', 'grind', 'entwine'].filter(k => !Duet.LOVE[k]);
    const verts = Sex.geom(testFig.shape, 0).pos.length / 3;
    await testFig.body({ who: { sex: 1 }, look: {} });
    const vertsM = Sex.geom(testFig.shape, 1).pos.length / 3;
    return { acts, duet, verts, vertsM };
  });
  console.log(JSON.stringify({ ...r, errs, pass: !r.acts.length && !r.duet.length && r.verts > 100 && r.vertsM > 100 && !errs.length }, null, 2));
  await b.close();
  if (errs.length || r.acts.length || r.duet.length || r.verts <= 100 || r.vertsM <= 100) process.exitCode = 1;
})();
