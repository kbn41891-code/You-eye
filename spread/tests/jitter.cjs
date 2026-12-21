// Idle stability: hosts must not flip direction (the "shaking") when the player isn't moving them.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const out={};
for (const mode of ['controller','xbox']) for (const cur of [null,-300,0,150,450]) {
const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.addInitScript(m=>{navigator.getGamepads=()=>[];localStorage.setItem('spread-rebuild-settings-v1',JSON.stringify({controls:m,chosen:true,padChecked:true}));},mode);
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
await p.evaluate(()=>{G.mode='play';newWorld(buildStory());show('play');G.intro.done=true;for(let i=0;i<5;i++){const h=makeHuman(i%2?'worker':'researcher',1500+i*22);h.infected=true;G.hosts.push(h)}});
await p.waitForTimeout(2500);
let start=null;if(cur!==null){start=await p.evaluate(()=>Math.round(G.hosts[0].x));const L=await p.evaluate(()=>Input.lead);await p.mouse.move(Math.max(120,Math.min(1150,640+cur)),L[1]);}
await p.waitForTimeout(cur!==null?5000:600);const moved=start===null?0:await p.evaluate(s=>Math.round(G.hosts[0].x)-s,start);
const r=await p.evaluate(()=>new Promise(res=>{const flips=G.hosts.map(()=>0),lastS=G.hosts.map(h=>Math.sign(h.vx)),x0=G.hosts.map(h=>h.x);let n=0;const id=setInterval(()=>{G.hosts.forEach((h,i)=>{const s=Math.abs(h.vx)>3?Math.sign(h.vx):0;if(s&&lastS[i]&&s!==lastS[i])flips[i]++;if(s)lastS[i]=s});if(++n>=200){clearInterval(id);res({flips,drift:G.hosts.map((h,i)=>Math.round(h.x-x0[i])),vx:G.hosts.map(h=>Math.round(h.vx))})}},16)}));
r.walked=moved;out[mode+(cur===null?'':'@'+cur)]=r;if(errs.length)out.errs=errs;await p.close();}
console.log(JSON.stringify(out,null,0).replace(/\},/g,'},\n'));await b.close()})();
