// Pause commands for a group: X on empty floor takes every host on screen, RT picks a formation, A on the floor sends them
// there in it. Getting into someone takes time, and they tear free if they turn round.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
const out={};
await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];LV.plates.length=0;
  for(const x of [1500,1515,1530,1545]){const h=makeHuman('worker',x,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}});
await p.waitForTimeout(2500);
const key=async k=>{await p.keyboard.down(k);await p.waitForTimeout(70);await p.keyboard.up(k);await p.waitForTimeout(150);};
await key('Escape');
await p.evaluate(()=>{const P=Plan.state();P.x=G.cam.x;P.y=G.cam.y-200;});await key('KeyE');out.chosen=await p.evaluate(()=>Plan.state().sels.length);
await key('ShiftLeft');out.formation=await p.evaluate(()=>G.formation);
await p.evaluate(()=>{const P=Plan.state();P.x=G.hosts[0].x+230;P.y=groundAt(P.x)-5;});
await p.screenshot({path:'shots/new/formation.png'});
await key('Space');out.jobs=await p.evaluate(()=>G.hosts.map(h=>h.job&&Math.round(h.job.x)));
await key('Escape');await p.waitForTimeout(6000);
const xs=await p.evaluate(()=>G.hosts.map(h=>Math.round(h.x)).sort((a,b)=>a-b));out.xs=xs;out.gaps=xs.slice(1).map((x,i)=>x-xs[i]);
// getting in: a busy worker with their back turned
const e=await p.evaluate(async()=>{TUNE.touch=0;G.formation='tight';G.squad='all';for(const h of G.hosts){h.job=null;h.held=false;}
  const h=G.hosts[0];const n=makeHuman('worker',h.x+20,{});n.y=0;n.face=1;n.state='type';G.npcs.push(n);
  const way=exposure(n,h);startEntry(n,h);await new Promise(r=>setTimeout(r,250));const early=n.infected;
  await new Promise(r=>setTimeout(r,2200));return {way,early,later:n.infected};});
out.entry=e;
// they turn round halfway: torn free
out.torn=await p.evaluate(async()=>{const h=G.hosts[1];const n=makeHuman('worker',h.x+20,{});n.y=0;n.face=1;n.state='type';G.npcs.push(n);
  startEntry(n,h);await new Promise(r=>setTimeout(r,500));n.face=-1;n.looking=1;n.state='alert';await new Promise(r=>setTimeout(r,2000));return {infected:n.infected,state:n.state,hostFree:!h.latched};});
console.log(JSON.stringify(out,null,1));console.log(errs);await b.close();})();
