// Xbox-like controllers: an extra non-standard entry, and a pad whose axis 0 rests at -1
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const out={};
for (const kind of ['offset','twoPads','normal']) {
const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.addInitScript(k=>{const mk=(i,map,ax)=>({id:'Xbox Controller '+i,index:i,connected:true,mapping:map,axes:ax,buttons:Array.from({length:17},()=>({pressed:false,value:0}))});
window.__pad=mk(k==='twoPads'?1:0,'standard',[k==='offset'?-1:0,0,0,0]);const other=mk(0,'',[-1,-1,1,1]);
navigator.getGamepads=()=>k==='twoPads'?[other,window.__pad]:[window.__pad];},kind);
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(600);
await p.evaluate(()=>{G.mode='play';newWorld(buildStory());show('play');G.intro.done=true;const h=makeHuman('worker',2150);h.infected=true;G.hosts=[h];});
const x0=await p.evaluate(()=>G.hosts.length?G.hosts[0].x:null);
await p.waitForTimeout(1500);const idle=await p.evaluate(()=>G.hosts.length?Math.round(G.hosts[0].x):null);
await p.evaluate(k=>{__pad.axes[0]=1},kind);await p.waitForTimeout(1200);await p.evaluate(()=>__pad.axes[0]=0);
const moved=await p.evaluate(()=>G.hosts.length?Math.round(G.hosts[0].x):null);
out[kind]={x0:Math.round(x0),idle,moved,status:await p.textContent('#padStatus'),errs};await p.close();}
console.log(JSON.stringify(out,null,1));await b.close()})();
