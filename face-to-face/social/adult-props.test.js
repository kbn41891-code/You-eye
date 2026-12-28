import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';

const source = await readFile(new URL('./adult-props.js', import.meta.url), 'utf8');

test('registers four original accessory sprites and four named attachment slots', () => {
  const drawn = [];
  const window = { Work: { draw(id, svg, size) { drawn.push({ id, svg, size }); return true; } } };
  const document = { readyState: 'complete', addEventListener() {} };
  vm.runInNewContext(source, { window, document, Work: window.Work, Object });
  assert.deepEqual(drawn.map(x => x.id).sort(), ['adult_bullet','adult_cuff','adult_ring','adult_wand']);
  assert.ok(drawn.every(x => x.svg.startsWith('<svg') && x.svg.endsWith('</svg>') && x.svg.length < 6000));
  assert.deepEqual(Object.keys(window.AdultPropAssets.slots).sort(), ['genital','hand_left','hand_right','mouth']);
  assert.equal(window.AdultPropAssets.has('adult_wand'), true);
  assert.equal(window.AdultPropAssets.has('unknown'), false);
});
