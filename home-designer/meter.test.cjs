// node meter.test.cjs
const fs = require('fs'), vm = require('vm'), assert = require('assert'); let T = 1e12; const box = {}, c = vm.createContext({ console, Promise, setInterval() { }, window: {}, Date: { now: () => T }, addEventListener() { }, localStorage: { getItem: k => box[k] ?? null, setItem: (k, v) => { box[k] = v; } }, document: { querySelectorAll: () => [], addEventListener() { } } });
vm.runInContext(fs.readFileSync(__dirname + '/meter.js', 'utf8') + ';this.meter=meter', c); const m = c.meter;
(async () => {
  let out = null; const real = async () => { if (out) throw out; return { text: 'x'.repeat(2500) }; }; real.limits = async () => ({ webSearch: 1 }); const f = m.count(real), go = async o => { try { return await f('hi', o); } catch (e) { return e; } finally { await new Promise(r => setImmediate(r)); } };
  assert.equal(m.count(null), null); assert.equal((await f.limits()).webSearch, 1); assert.equal(m.state().pct, 0);
  m.match(20); assert.equal(m.state().pct, 20); for (let i = 0; i < 6; i++) await go({ webSearch: true }); const a = m.state().pct; assert(a > 20 && a < 60); // climbs from the match
  T += 1000; m.match(50); assert.equal(m.state().pct, 50); for (let i = 0; i < 6; i++) await go({ webSearch: true }); assert(Math.abs(m.state().pct - 80) < 2); // 6 took 30% last time, so 6 more take 30%
  out = { code: 'rate_limited' }; await go(); assert.equal(m.state().out, false); // just too fast is not being out
  out = { code: 'rate_limited', reason: 'usage_limit' }; assert.equal((await go()).code, 'rate_limited'); assert.equal(m.state().out, true); assert.equal(m.state().pct, 100);
  T += 5.1 * 3600e3; out = null; assert.equal(m.state().out, false); assert.equal(m.state().pct, 0); for (let i = 0; i < 40; i++) await go({ webSearch: true }); assert(m.state().pct < 100 && !m.state().out); console.log('meter ok');
})();
