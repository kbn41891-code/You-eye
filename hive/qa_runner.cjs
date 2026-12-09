// Automated game QA in headless Chromium (master concept §11).
// usage: node qa_runner.cjs <game.html> [acceptance-tests.json] [out-dir]
// Prints a JSON report on stdout. Every check is passed / failed / unverified; nothing is assumed.
'use strict';
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const [, , htmlPath, testsPath, outDir] = process.argv;
const tests = testsPath && fs.existsSync(testsPath) ? JSON.parse(fs.readFileSync(testsPath, 'utf8')) : [];
const KEYS = ['left', 'right', 'up', 'down', 'action'];
const METHODS = ['state', 'reset', 'step', 'press', 'release', 'pause'];
const report = { checks: [], metrics: {}, console_errors: [], page_errors: [], external_requests: [] };
const add = (name, status, detail, severity = 'major') => report.checks.push({ name, status, detail, severity });

function get(obj, p) {
  return p.split('.').reduce((o, k) => (o == null ? undefined : o[k]), obj);
}
function judge(exp, before, after) {
  const a = get(after, exp.path), b = get(before, exp.path), v = exp.value;
  switch (exp.op) {
    case '==': return JSON.stringify(a) === JSON.stringify(v);
    case '!=': return JSON.stringify(a) !== JSON.stringify(v);
    case '>': return a > v;
    case '>=': return a >= v;
    case '<': return a < v;
    case '<=': return a <= v;
    case 'increased': return typeof a === 'number' && typeof b === 'number' && a > b;
    case 'decreased': return typeof a === 'number' && typeof b === 'number' && a < b;
    case 'changed': return JSON.stringify(a) !== JSON.stringify(b);
    case 'unchanged': return JSON.stringify(a) === JSON.stringify(b);
    default: throw new Error(`unknown op ${exp.op}`);
  }
}
function validStep(s) {
  if (!s || typeof s !== 'object') return false;
  if ('press' in s || 'release' in s) return KEYS.includes(s.press ?? s.release);
  if ('step' in s) return Number.isInteger(s.step) && s.step >= 0 && s.step <= 20000;
  return false;
}

(async () => {
  const browser = await chromium.launch();
  try {
    const context = await browser.newContext({ viewport: { width: 1000, height: 800 } });
    // Games must be self-contained: block and record any network access.
    await context.route('**/*', (route) => {
      const u = route.request().url();
      if (/^(file|data|blob|about):/.test(u)) return route.continue();
      report.external_requests.push(u);
      return route.abort();
    });
    const page = await context.newPage();
    page.on('console', (m) => { if (m.type() === 'error') report.console_errors.push(m.text().slice(0, 500)); });
    page.on('pageerror', (e) => report.page_errors.push(String((e && e.message) || e).slice(0, 500)));

    try {
      await page.goto('file://' + path.resolve(htmlPath), { waitUntil: 'load', timeout: 15000 });
      add('page loads', 'passed', 'document loaded', 'critical');
    } catch (e) {
      add('page loads', 'failed', String(e.message || e), 'critical');
      return;
    }

    const hasContract = await page
      .waitForFunction((M) => window.GAME_TEST && M.every((k) => typeof window.GAME_TEST[k] === 'function'), METHODS, { timeout: 5000 })
      .then(() => true, () => false);
    if (!hasContract) {
      const present = await page.evaluate(() => window.GAME_TEST ? Object.keys(window.GAME_TEST) : null);
      add('test contract present', 'failed', `window.GAME_TEST ${present ? 'has only ' + present.join(', ') : 'is missing'}; needs ${METHODS.join(', ')}`, 'critical');
      return;
    }
    add('test contract present', 'passed', METHODS.join(', '), 'critical');

    // Real-time loop: the game must advance on its own (frame counter rises in wall-clock time).
    const f0 = await page.evaluate(() => { try { return window.GAME_TEST.state().frame; } catch (e) { return 'ERR ' + e; } });
    await page.waitForTimeout(1000);
    const f1 = await page.evaluate(() => { try { return window.GAME_TEST.state().frame; } catch (e) { return 'ERR ' + e; } });
    if (typeof f0 === 'number' && typeof f1 === 'number') {
      report.metrics.realtime_frames_per_second = f1 - f0;
      add('runs in real time', f1 > f0 ? 'passed' : 'failed', `state().frame went ${f0} -> ${f1} in 1s`);
    } else {
      add('runs in real time', 'failed', `state().frame is not a number (${f0}, ${f1})`);
    }

    await page.evaluate(() => window.GAME_TEST.pause());

    // State shape.
    const shape = await page.evaluate(() => {
      try {
        window.GAME_TEST.reset(1);
        const s = window.GAME_TEST.state();
        return { ok: true, s: JSON.parse(JSON.stringify(s)) };
      } catch (e) { return { ok: false, error: String(e.stack || e) }; }
    });
    if (!shape.ok) add('state is valid', 'failed', shape.error, 'critical');
    else {
      const s = shape.s, problems = [];
      if (typeof s.score !== 'number' || !isFinite(s.score)) problems.push('score must be a finite number');
      if (typeof s.status !== 'string') problems.push('status must be a string');
      if (s.status !== 'playing') problems.push(`reset() must start play (status is ${JSON.stringify(s.status)})`);
      add('state is valid', problems.length ? 'failed' : 'passed', problems.join('; ') || `keys: ${Object.keys(s).join(', ')}`, 'critical');
    }

    // Controls: which inputs change the game state.
    const inp = await page.evaluate((KEYS) => {
      const G = window.GAME_TEST, out = {};
      try {
        G.reset(1); G.step(30); const base = JSON.stringify(G.state());
        for (const k of KEYS) { G.reset(1); G.press(k); G.step(30); G.release(k); out[k] = JSON.stringify(G.state()) !== base; }
        return { ok: true, out };
      } catch (e) { return { ok: false, error: String(e.stack || e) }; }
    }, KEYS);
    if (!inp.ok) add('controls respond', 'failed', inp.error);
    else {
      const live = KEYS.filter((k) => inp.out[k]);
      report.metrics.responsive_keys = live;
      add('controls respond', live.length ? 'passed' : 'failed', `keys that change state: ${live.join(', ') || 'none'}`);
    }

    // Determinism: same seed + same inputs => same state (needed for reproducible bugs).
    const det = await page.evaluate((KEYS) => {
      const G = window.GAME_TEST;
      const run = () => {
        G.reset(7);
        for (let i = 0; i < 40; i++) { const k = KEYS[(i * 7) % KEYS.length]; G.press(k); G.step(15); G.release(k); }
        return JSON.stringify(G.state());
      };
      try { const a = run(), b = run(); return { ok: true, same: a === b }; } catch (e) { return { ok: false, error: String(e.stack || e) }; }
    }, KEYS);
    add('deterministic replay', det.ok && det.same ? 'passed' : 'failed',
      det.ok ? (det.same ? 'identical state after 600 replayed frames' : 'state differs between identical replays (unseeded randomness or hidden state)') : det.error);

    // Monkey test: long random play must never throw or corrupt the score.
    const monkey = await page.evaluate((KEYS) => {
      const G = window.GAME_TEST; let seed = 12345, frame = 0, restarts = 0;
      const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
      try {
        G.reset(3);
        for (; frame < 3000; frame += 10) {
          const k = KEYS[Math.floor(rnd() * KEYS.length)];
          if (rnd() < 0.5) G.press(k); else G.release(k);
          G.step(10);
          const s = G.state();
          if (typeof s.score !== 'number' || !isFinite(s.score)) return { ok: false, error: `score became ${s.score} at frame ${frame}` };
          if (s.status !== 'playing') { restarts++; G.reset(3 + restarts); }
        }
        return { ok: true, restarts };
      } catch (e) { return { ok: false, error: `frame ${frame}: ${String(e.stack || e).slice(0, 400)}` }; }
    }, KEYS);
    add('3000-frame random play', monkey.ok ? 'passed' : 'failed', monkey.ok ? `no errors; ${monkey.restarts} game(s) ended and restarted` : monkey.error);

    // Visual output.
    const vis = await page.evaluate(() => {
      try {
        window.GAME_TEST.reset(1); window.GAME_TEST.step(60);
        const c = [...document.querySelectorAll('canvas')].sort((a, b) => b.width * b.height - a.width * a.height)[0];
        if (!c) return { ok: false, error: 'no <canvas> element' };
        const t = document.createElement('canvas'); t.width = 64; t.height = 64;
        const x = t.getContext('2d'); x.drawImage(c, 0, 0, 64, 64);
        const d = x.getImageData(0, 0, 64, 64).data, set = new Set();
        for (let i = 0; i < d.length; i += 4) set.add((d[i] << 16) | (d[i + 1] << 8) | d[i + 2]);
        return { ok: true, colors: set.size, size: `${c.width}x${c.height}` };
      } catch (e) { return { ok: false, error: String(e.stack || e) }; }
    });
    add('renders to canvas', vis.ok && vis.colors >= 3 ? 'passed' : 'failed',
      vis.ok ? `${vis.size} canvas, ${vis.colors} distinct colours in a 64x64 sample` : vis.error);
    if (outDir) {
      fs.mkdirSync(outDir, { recursive: true });
      await page.screenshot({ path: path.join(outDir, 'screenshot.png') });
      report.screenshot = path.join(outDir, 'screenshot.png');
    }

    // Performance of one update+render (headless, software rendering: indicative only).
    const perf = await page.evaluate(() => {
      try {
        const G = window.GAME_TEST, t = []; G.reset(1);
        // Browsers coarsen performance.now(), so time batches of 10 frames.
        for (let i = 0; i < 40; i++) { const a = performance.now(); for (let j = 0; j < 10; j++) G.step(1); t.push((performance.now() - a) / 10); }
        t.sort((a, b) => a - b); return { ok: true, p50: t[20], p95: t[38] };
      } catch (e) { return { ok: false, error: String(e.stack || e) }; }
    });
    if (perf.ok) {
      report.metrics.step_ms = { p50: +perf.p50.toFixed(3), p95: +perf.p95.toFixed(3) };
      add('frame time', perf.p95 < 8 ? 'passed' : 'failed', `p95 ${perf.p95.toFixed(2)} ms per frame (budget 8 ms, headless CPU)`, 'minor');
    } else add('frame time', 'failed', perf.error, 'minor');

    // Design acceptance tests from the think tank.
    for (const t of tests) {
      const name = `acceptance: ${t.name}`;
      if (!Array.isArray(t.steps) || !Array.isArray(t.expect) || !t.steps.every(validStep) || !t.expect.length) {
        add(name, 'unverified', 'test is malformed and could not be run'); continue;
      }
      const r = await page.evaluate((steps) => {
        const G = window.GAME_TEST;
        try {
          G.reset(1); const before = JSON.parse(JSON.stringify(G.state()));
          for (const s of steps) { if ('press' in s) G.press(s.press); else if ('release' in s) G.release(s.release); else G.step(s.step); }
          return { ok: true, before, after: JSON.parse(JSON.stringify(G.state())) };
        } catch (e) { return { ok: false, error: String(e.stack || e) }; }
      }, t.steps);
      if (!r.ok) { add(name, 'failed', r.error); continue; }
      try {
        const bad = t.expect.filter((e) => !judge(e, r.before, r.after));
        add(name, bad.length ? 'failed' : 'passed', bad.length
          ? bad.map((e) => `${e.path} ${e.op} ${e.value ?? ''}: was ${JSON.stringify(get(r.before, e.path))}, now ${JSON.stringify(get(r.after, e.path))}`).join('; ')
          : t.expect.map((e) => `${e.path} ${e.op} ${e.value ?? ''}`).join('; '));
      } catch (e) { add(name, 'unverified', String(e.message || e)); }
    }
  } finally {
    // Checks that cover the whole session.
    if (report.checks.length) {
      const errs = [...report.page_errors, ...report.console_errors];
      add('no runtime errors', errs.length ? 'failed' : 'passed', errs.length ? errs.slice(0, 5).join(' | ') : 'no console or page errors', 'critical');
      add('self-contained', report.external_requests.length ? 'failed' : 'passed',
        report.external_requests.length ? `tried to load: ${report.external_requests.slice(0, 5).join(', ')}` : 'no network requests', 'major');
    }
    await browser.close();
    process.stdout.write(JSON.stringify(report));
  }
})().catch((e) => { process.stdout.write(JSON.stringify({ fatal: String(e.stack || e), checks: [] })); process.exit(1); });
