// The last round of Xbox bug reports, as checks:
// 1. Edge sending the controller as keys: the D-pad's up never infects, A (Enter) jumps instead of pausing,
//    B (Escape) leaves a host instead of pausing.  2. Taking over an animal keeps the person a host.
// 3. The pause on a controller: LB+RB opens it, RB flips through hosts, A on a worker orders the infection,
//    and after resuming the host sneaks up behind and gets in. Other hosts keep following you.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const out={};
{ const ctx=await b.newContext({viewport:{width:1280,height:720},userAgent:'Mozilla/5.0 (Windows NT 10.0; Win64; x64; Xbox; Xbox Series X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0'});
  const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.addInitScript(()=>{navigator.getGamepads=()=>[];localStorage.setItem('spread-rebuild-settings-v1',JSON.stringify({chosen:true,padChecked:true,controlsV:4}));});
  await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(500);
  await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];LV.plates.length=0;
    for(const x of [1500,1520]){const h=makeHuman('worker',x,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}
    const n=makeHuman('worker',1545,{});n.y=0;n.face=1;n.state='type';G.npcs.push(n);window.__n=n;});
  await p.waitForTimeout(300);
  const key=async(k)=>{await p.keyboard.down(k);await p.waitForTimeout(80);await p.keyboard.up(k);await p.waitForTimeout(150);};
  await key('ArrowUp');out.dpadUpInfects=await p.evaluate(()=>!!(__n.latchedBy||__n.infected));out.screenAfterUp=await p.evaluate(()=>UI.screen);
  await key('Enter');out.enterIs=await p.evaluate(()=>[UI.screen,G.hosts.some(h=>!h.ground||h.jumping)]);
  await p.waitForTimeout(600);
  await key('Escape');out.escapeIs=await p.evaluate(()=>[UI.screen,G.hosts.some(h=>h.held)]);
  out.errs=errs; await ctx.close(); }
{ const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
  await p.addInitScript(()=>{const btn=()=>({pressed:false,value:0});window.__pad={id:'Xbox Wireless Controller (STANDARD GAMEPAD)',index:0,connected:true,mapping:'standard',axes:[0,0,0,0],buttons:Array.from({length:17},btn)};navigator.getGamepads=()=>[window.__pad];
    localStorage.setItem('spread-rebuild-settings-v1',JSON.stringify({chosen:true,padChecked:true,controlsV:4}));});
  await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(500);
  await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];LV.plates.length=0;
    for(const x of [1500,1520,1540]){const h=makeHuman('worker',x,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}
    const n=makeHuman('worker',1720,{});n.y=0;n.face=1;n.state='walkin';n.target=1900;G.npcs.push(n);window.__n=n;
    const r=makeCritter?null:null;});
  await p.waitForTimeout(2000);
  const btn=async(i,ms=120)=>{await p.evaluate(i=>{__pad.buttons[i]={pressed:true,value:1}},i);await p.waitForTimeout(ms);await p.evaluate(i=>{__pad.buttons[i]={pressed:false,value:0}},i);await p.waitForTimeout(160);};
  await p.evaluate(()=>{__pad.buttons[4]={pressed:true,value:1};__pad.buttons[5]={pressed:true,value:1}});await p.waitForTimeout(150);await p.evaluate(()=>{__pad.buttons[4]={pressed:false,value:0};__pad.buttons[5]={pressed:false,value:0}});await p.waitForTimeout(200);
  out.paused=await p.evaluate(()=>UI.screen);
  await btn(5);await btn(5);out.flipped=await p.evaluate(()=>G.hosts.indexOf(Plan.state().sel));
  // stick the pointer onto the worker
  for(let k=0;k<40;k++){const d=await p.evaluate(()=>{const P=Plan.state();return __n.x-P.x;});if(Math.abs(d)<8)break;await p.evaluate(d=>{__pad.axes[0]=Math.sign(d)*.9},d);await p.waitForTimeout(40);}
  await p.evaluate(()=>{__pad.axes[0]=0});await p.waitForTimeout(80);
  out.pointerOn=await p.evaluate(()=>Plan.state().hover.kind);
  await btn(0);out.job=await p.evaluate(()=>{const h=Plan.state().sel;return h&&h.job&&h.job.kind});
  await p.screenshot({path:'shots/new/plan-pad.png'});
  await p.evaluate(()=>{__pad.buttons[4]={pressed:true,value:1};__pad.buttons[5]={pressed:true,value:1}});await p.waitForTimeout(150);await p.evaluate(()=>{__pad.buttons[4]={pressed:false,value:0};__pad.buttons[5]={pressed:false,value:0}});await p.waitForTimeout(200);
  out.resumed=await p.evaluate(()=>UI.screen);
  // others follow the stick left while the ordered one goes about its job
  const x0=await p.evaluate(()=>G.hosts.map(h=>h.x));await p.evaluate(()=>{__pad.axes[0]=-1});await p.waitForTimeout(1500);await p.evaluate(()=>{__pad.axes[0]=0});
  out.othersFollowed=await p.evaluate(x0=>G.hosts.slice(0,3).filter(h=>!h.job&&!h.latched).map((h,i)=>Math.round(h.x-x0[G.hosts.indexOf(h)])),x0);
  await p.waitForTimeout(9000);
  out.infected=await p.evaluate(()=>__n.infected);out.hosts=await p.evaluate(()=>G.hosts.length);
  // taking over an animal keeps the person a host
  out.animal=await p.evaluate(()=>{const h=G.hosts.find(h=>!isCritter(h));const c=makeHuman('rat',h.x+20,{});c.y=0;G.npcs.push(c);const n0=G.hosts.length;takeCritter(c,h);return {personAlive:h.alive&&G.hosts.includes(h),ratHost:c.infected,hosts:G.hosts.length-n0};});
  out.errs2=errs; }
console.log(JSON.stringify(out,null,1));await b.close();})();
