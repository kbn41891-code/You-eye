// node tv.test.cjs: controller sticks, jumping between buttons, and what one screen may tell another
const assert = require('assert'), { stickOf, nextSpot, cleanView } = require('./tv.js');
assert.deepEqual(stickOf(.1, .1), [0, 0]); assert.deepEqual(stickOf(NaN, undefined), [0, 0]); { const [x, y] = stickOf(1, 1); assert(Math.hypot(x, y) <= 1.0001 && x > .6); } assert(stickOf(.3, 0)[0] < stickOf(.8, 0)[0]);
const s = [{ x: 100, y: 0, n: 'right' }, { x: 60, y: 90, n: 'off' }, { x: 0, y: 80, n: 'down' }]; assert.equal(nextSpot([0, 0], s, [1, 0]).n, 'right'); assert.equal(nextSpot([0, 0], s, [0, 1]).n, 'down'); assert.equal(nextSpot([0, 0], s, [-1, 0]), null);
const v = { kind: 'live', from: 'a', on: true, build: 'b1', cam: { th: 1, ph: 1, r: 9999, x: 0, y: 0, z: 0 }, sel: 'q', layer: 'x', tab: {}, ap: 7 }, c = cleanView(v); assert.equal(c.cam.r, 280); assert.equal(c.layer, 'covered'); assert.equal(c.tab, null); assert.equal(c.ap, 1); for (const bad of [null, {}, { ...v, on: false }, { ...v, cam: { ...v.cam, x: 'x' } }, { ...v, build: 3 }]) assert.equal(cleanView(bad), null);
console.log('tv ok');
