// phone: pushing the stick past its ring runs; frozen time works by touch (buttons shown, tap picks a host and a spot, drag pans, B resumes)
const {chromium,devices}=require('playwright');
(async()=>{const b=await chromium.launch();const ctx=await b.newContext({...devices['Pixel 7 landscape']||{viewport:{width:915,height:412},hasTouch:true,isMobile:true}});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');
await p.evaluate(()=>{settings.controls='phone';settings.chosen=true;settings.gfx='classic';syncSettings&&syncSettings();newWorld(buildOutbreak(4,{endless:true}));G.mode='play';G.intro.done=true;
  const x=LV.rooms[1].x0+150;G.hosts=[0,1,2].map(i=>{const h=makeHuman('worker',x+i*40);h.infected=true;h.state='host';h.y=groundAt(h.x);return h});G.leader=G.hosts[0];G.cam.x=x+40;show('play');});
await p.waitForTimeout(600);
const o={};
const vp=p.viewportSize();
// the stick: a touch on the left half, dragged right a little (walk), then past the ring (run)
const cdp=await ctx.newCDPSession(p);
const touch=async(type,x,y)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y,id:1}]});
const sx=vp.width*.2, sy=vp.height*.6;
await touch('touchStart',sx,sy);await touch('touchMove',sx+40,sy);await p.waitForTimeout(500);
o.walkSprint=await p.evaluate(()=>{const h=G.leader;return {vx:Math.round(Math.abs(h.vx))}});
await touch('touchMove',sx+120,sy);await p.waitForTimeout(700);
o.runSprint=await p.evaluate(()=>{const h=G.leader;return {vx:Math.round(Math.abs(h.vx)),ring:document.getElementById('stickBase').classList.contains('run')}});
await touch('touchEnd');await p.waitForTimeout(300);
// freeze time with the ☰ button
await p.tap('[data-tap="P"]');await p.waitForTimeout(400);
o.screen=await p.evaluate(()=>UI.screen);
o.buttons=await p.evaluate(()=>['A','B','X','S','Y','F'].map(k=>{const e=document.querySelector('[data-tap="'+k+'"]');const r=e.getBoundingClientRect();return k+':'+(r.width>0)}).join(' '));
// tap a host on screen, then tap a spot on the floor
const hs=await p.evaluate(()=>{const Zm=R.S*G.cam.zoom,h=G.hosts[1];return [R.W/2+(h.x-G.cam.x)*Zm,R.H/2+(h.y-50-G.cam.y)*Zm]});
await p.touchscreen.tap(hs[0],hs[1]);await p.waitForTimeout(300);
o.chosen=await p.evaluate(()=>G.plan&&G.plan.sel===G.hosts[1]);
const sp=await p.evaluate(()=>{const Zm=R.S*G.cam.zoom,x=G.hosts[1].x+160;return [R.W/2+(x-G.cam.x)*Zm,R.H/2+(groundAt(x)-20-G.cam.y)*Zm]});
await p.touchscreen.tap(sp[0],sp[1]);await p.waitForTimeout(300);
o.job=await p.evaluate(()=>G.hosts[1].job&&G.hosts[1].job.kind);
// drag pans the view
const c0=await p.evaluate(()=>G.cam.x);
await touch('touchStart',vp.width*.5,vp.height*.4);for(let i=1;i<=6;i++)await touch('touchMove',vp.width*.5-i*30,vp.height*.4);await touch('touchEnd');await p.waitForTimeout(200);
o.panned=Math.round((await p.evaluate(()=>G.cam.x))-c0);
o.stillOneJob=await p.evaluate(()=>G.hosts.filter(h=>h.job).length);
// F: formation; B: unchoose then resume
const f0=await p.evaluate(()=>G.formation||'tight');await p.tap('[data-tap="F"]');await p.waitForTimeout(200);o.formation=f0+'>'+(await p.evaluate(()=>G.formation));
await p.tap('[data-tap="B"]');await p.waitForTimeout(200);await p.tap('[data-tap="B"]');await p.waitForTimeout(300);
o.resumed=await p.evaluate(()=>UI.screen);
// ☰ in frozen time opens the full menu
await p.tap('[data-tap="P"]');await p.waitForTimeout(300);await p.tap('[data-tap="P"]');await p.waitForTimeout(300);o.menu=await p.evaluate(()=>UI.screen);
o.errs=errs;console.log(JSON.stringify(o));
const pass=o.runSprint.vx>o.walkSprint.vx*1.2&&o.runSprint.ring&&o.screen==='plan'&&!/false/.test(o.buttons)&&o.chosen&&o.job==='go'&&Math.abs(o.panned)>40&&o.stillOneJob===1&&!/^(\w+)>\1$/.test(o.formation)&&o.resumed==='play'&&o.menu==='pause'&&!errs.length;
console.log(pass?'PASS':'FAIL');await b.close()})();
