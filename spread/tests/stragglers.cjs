// Hosts left behind come back: a controlled host far behind walks to the group (and catches up while the group
// walks); a host left waiting is picked up when the hive comes back past it; a host on a switch stays.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
const out={};
await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;TUNE.touch=1;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];
  for(const x of [1500,1520,1540,1200]){const h=makeHuman('worker',x,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}
  LV.plates.length=0;LV.plates.push({x:1100,y:0,kind:'plate'});});
await p.waitForTimeout(300);
// a straggler 300 px behind, stick idle
out.gap0=await p.evaluate(()=>Math.round(G.hosts[1].x-G.hosts[3].x));
await p.waitForTimeout(3000);
out.gapIdle=await p.evaluate(()=>Math.round(G.hosts[1].x-G.hosts[3].x));
// walking right: it keeps up
await p.evaluate(()=>{G.hosts[3].x=G.hosts[1].x-300;Input.setSim(()=>({x:1}))});await p.waitForTimeout(3000);await p.evaluate(()=>Input.setSim(null));
out.gapWalking=await p.evaluate(()=>Math.round(G.hosts[1].x-G.hosts[3].x));
// one left waiting, one on the switch; the hive walks away and comes back
await p.evaluate(()=>{const w=G.hosts[0],s=G.hosts[3];w.held=true;w.task=null;s.x=1100;s.held=true;s.task=LV.plates[0];window.__w=w;window.__s=s;});
await p.evaluate(()=>Input.setSim(()=>({x:1})));await p.waitForTimeout(2500);
await p.evaluate(()=>Input.setSim(()=>({x:-1})));await p.waitForTimeout(4500);await p.evaluate(()=>Input.setSim(null));await p.waitForTimeout(300);
out.waiterRejoined=await p.evaluate(()=>!__w.held);out.switchStays=await p.evaluate(()=>__s.held&&LV.plates[0].on);
// jitter: a still hive of 12 does not shuffle
await p.evaluate(()=>{for(let i=0;i<8;i++){const h=makeHuman('worker',1700+i*12,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}for(const h of G.hosts){h.held=false;h.task=null;}});
await p.waitForTimeout(4000);const xs=await p.evaluate(()=>G.hosts.map(h=>h.x));await p.waitForTimeout(1500);
out.stillDrift=Math.round(await p.evaluate(xs=>Math.max(...G.hosts.map((h,i)=>Math.abs(h.x-xs[i]))),xs));
console.log(JSON.stringify(out,null,1));console.log(errs);await b.close();})();
