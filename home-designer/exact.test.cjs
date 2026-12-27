// node exact.test.cjs: only the item that was asked for may pass
const assert = require('assert'), { modelsIn, notSame, cleanNear, withSource, itemPage } = require('./exact.js'), P = (says, url = 'https://maker.com/x') => [{ url, title: 'Manual', says }];
const ok = (brand, model, says, o) => ({ found: true, exact: true, asked: { brand, model }, brand, model, proof: P(says), ...o });
assert.deepEqual(modelsIn('Whirlpool WDT750SAKZ 24in 120V 80x40cm 14+1 dishwasher (DCD771C2)'), ['wdt750sakz', 'dcd771c2']);
assert.equal(notSame('Whirlpool WDT750SAKZ dishwasher', ok('Whirlpool', 'WDT750SAKZ', 'Whirlpool dishwasher WDT750SAKZ parts')), '');
assert.equal(notSame('Whirlpool WDT750SAK dishwasher', ok('Whirlpool', 'WDT750SAK', 'Whirlpool WDT750SAKZ0', { model: 'WDT750SAKZ0' })), ''); // run code after it
// the two swaps that really happened
const tub = 'ROKAWO 59" 2 Person Corner Whirlpool Bathtub, Hydrotherapy Jets & LED'; assert.match(notSame(tub, { ...ok('ROKAWO', '59 inch corner whirlpool', 'American Standard 6060LC'), brand: 'American Standard', model: '6060LC' }), /only found one by American Standard, not the ROKAWO/); assert.match(notSame(tub, { ...ok('ROKAWO', 'corner tub', 'x'), exact: false }), /could not find the exact ROKAWO/);
assert(notSame('YHKJLYH Wall-Mounted Folding Table', { ...ok('YHKJLYH', 'Folding Table', 'wall desk'), brand: 'Generic' })); assert(notSame('YHKJLYH Folding Table', ok('YHKJLYH', 'Folding Table', 'some desk instructions'))); // claims it, but the page does not say it
assert(notSame('Whirlpool WDT750SAKZ', ok('Whirlpool', 'WDT730PAHZ', 'Whirlpool WDT730PAHZ'))); assert(notSame('Whirlpool WDT750SAKZ', { ...ok('Whirlpool', 'WDT750SAKZ', 'Whirlpool'), proof: [] }));
assert.match(notSame('dishwasher', { found: false, vague: true }), /many different items/); assert(notSame('washing machine', ok('', '', 'Whirlpool'))); assert.match(notSame('X', { found: false, why: 'No manual is published.' }), /^No manual is published\. I stopped/); assert(notSame('X', null));
assert.equal(notSame('red maple tree', { found: true, exact: true, sitemade: true, proof: P('How to plant a red maple') }), ''); assert(notSame('folding desk', { found: true, exact: true, sitemade: true, proof: P('desk') }));
assert.equal(notSame('My tub', { found: true, exact: true }, true), ''); assert.deepEqual(cleanNear(['A 1', 'A 1', '', null, ' B  2 ']), ['A 1', 'B 2']);
assert.equal(withSource([{ seen: true, src: 'https://a.b/c' }, { seen: true }, { seen: false, src: 'https://a.b/c' }]).length, 1); assert.equal(withSource([{ seen: true }, { seen: false }], true).length, 1);
for (const u of ['https://www.wayfair.com/home-improvement/sb2/whirlpool-bathtubs-on-sale-c1840897.html', 'https://www.amazon.com/s?k=tub', 'https://www.homedepot.com/b/Bath/N-5yc', 'https://x.com/', 'http://x.com/p/1', 'zz']) assert.equal(itemPage(u), false, u);
for (const u of ['https://www.amazon.com/YHKJLYH-Table/dp/B0GS8WXKM9', 'https://www.homedepot.com/p/Tub/3123', 'https://www.lowes.com/pd/x/5001', 'https://shop.com/collections/tubs/products/a1', 'https://www.wayfair.com/home-improvement/pdp/tub-w0001.html']) assert.equal(itemPage(u), true, u);
console.log('exact ok');
