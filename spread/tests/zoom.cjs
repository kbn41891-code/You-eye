// zoom in: only hosts on screen take orders; the ones cut off wait and do not lose the signal; zoom out: all again
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;settings.controls='controller';syncSettings();show('menu')});await p.waitForTimeout(300);
await p.evaluate(()=>{TUNE.touch=1;newWorld(buildOutbreak(4));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>3000);
  for(let i=0;i<6;i++){const h=makeHuman('worker',300+i*90,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}
  window.__s={x:0,y:0}; Input.setSim(()=>{const r=window.__s; window.__s=Object.assign({},r,{zoomIn:false,zoomOut:false}); return r;});});
await p.waitForTimeout(1500);
const st=()=>p.evaluate(()=>({zoom:+G.cam.zoom.toFixed(2),ctrl:controllable().length,all:G.hosts.length,xs:G.hosts.map(h=>Math.round(h.x)+(h.outView?'w':'')).join(' ')}));
const a0=await st();
await p.evaluate(()=>{window.__s={x:0,y:0,zoomIn:true};}); await p.waitForTimeout(150); await p.evaluate(()=>{window.__s={x:0,y:0,zoomIn:true};}); await p.waitForTimeout(2500);
const a1=await st(); await p.screenshot({path:'shots/new/zoom-close.png'});
await p.evaluate(()=>{window.__s={x:1,y:0};}); await p.waitForTimeout(2500); await p.evaluate(()=>{window.__s={x:0,y:0};});
const a2=await st();
await p.evaluate(()=>{window.__s={x:0,y:0,zoomOut:true};}); await p.waitForTimeout(150); await p.evaluate(()=>{window.__s={x:0,y:0,zoomOut:true};}); await p.waitForTimeout(2000);
const a3=await st();
console.log(JSON.stringify({auto:a0,zoomed:a1,walkedRight:a2,zoomedOut:a3,dead:await p.evaluate(()=>G.hosts.filter(h=>!h.alive||h.dying).length)},null,1));
console.log(errs);await b.close();})();
