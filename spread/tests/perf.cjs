const {chromium,devices}=require('playwright');
(async()=>{const b=await chromium.launch();
for (const [label,opts] of [['1080p',{viewport:{width:1920,height:1080}}],['phone',{...devices['Pixel 7 landscape']}]]) {
const ctx=await b.newContext(opts);const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.addInitScript(()=>{window.__pad={id:'Xbox Wireless Controller',connected:true,mapping:'standard',axes:[0,0,0,0],buttons:Array.from({length:17},()=>({pressed:false,value:0}))};navigator.getGamepads=()=>[window.__pad];});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(800);
const press=async i=>{await p.evaluate(i=>__pad.buttons[i].pressed=true,i);await p.waitForTimeout(60);await p.evaluate(i=>__pad.buttons[i].pressed=false,i);await p.waitForTimeout(60)};
const status=await p.textContent('#padStatus');
// controller: down to Settings, A, check, B back, then A on New Game
await press(13);await press(13);await press(0);const inSettings=await p.evaluate(()=>UI.screen);await press(1);const back=await p.evaluate(()=>UI.screen);
await press(12);await press(12);await press(0);await p.waitForTimeout(4200);await press(2);await p.waitForTimeout(1500);
const hosts=await p.evaluate(()=>G.hosts.length);
await p.evaluate(()=>__pad.axes[0]=1);await p.waitForTimeout(1500);await p.evaluate(()=>__pad.axes[0]=0);
const moved=await p.evaluate(()=>Math.round(G.hosts[0].x));
await press(9);const paused=await p.evaluate(()=>UI.screen);await press(1);const resumed=await p.evaluate(()=>UI.screen);
// render cost in the busiest scene
const ms=await p.evaluate(()=>{G.hosts=[];for(let i=0;i<10;i++){const h=makeHuman('worker',2150+i*18);h.infected=true;G.hosts.push(h)}G.cam.x=2300;kill(G.hosts[9],'grinder');for(let i=0;i<70;i++)step(1/60);const t0=performance.now();for(let i=0;i<60;i++)render();return ((performance.now()-t0)/60).toFixed(1)});
console.log(label,{status,inSettings,back,hosts,moved,paused,resumed,renderMs:ms,touchVisible:await p.isVisible('#touch'),controls:await p.evaluate(()=>settings.controls),errs});
await ctx.close();}
await b.close()})();
