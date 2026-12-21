// Reloading the game must keep the learned controller map and custom bindings (they used to be wiped on every load).
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const c=await b.newContext();const p=await c.newPage();
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(800);
await p.evaluate(()=>{settings.padChecked=true;settings.padMap={A:0,B:1};settings.binds=settings.binds||{};settings.binds.__test='k:KeyQ';storeSettings()});
await p.reload();await p.waitForTimeout(800);
const r=await p.evaluate(()=>({v:settings.controlsV,padChecked:settings.padChecked,padMap:!!settings.padMap,binds:!!(settings.binds&&settings.binds.__test)}));
console.log(JSON.stringify(r),r.padChecked&&r.padMap&&r.binds?'PASS':'FAIL');await b.close()})();
