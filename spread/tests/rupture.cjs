// Rupture: the burst reaches only the people right beside it, and only some catch it, a few seconds later.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
const res={at0:0,near:0,mid:0,far:0,trials:12};
for(let t=0;t<12;t++){
  const r=await p.evaluate(async()=>{settings.chosen=true;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];
    for(const x of [1500,1515]){const h=makeHuman('worker',x,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}
    const ns=[1545,1600,1700,1850].map(x=>{const n=makeHuman('worker',x,{});n.y=0;n.state='type';n.face=1;G.npcs.push(n);return n;});
    G.lastDir=1;G.leader=null;useAbility('rupture',controllable());await new Promise(r=>setTimeout(r,100));const at0=ns.filter(n=>n.infected).length;
    await new Promise(r=>setTimeout(r,7500));return {at0,inf:ns.map(n=>n.infected?1:0)};});
  res.at0+=r.at0;res.near+=r.inf[0];res.mid+=r.inf[1]+r.inf[2];res.far+=r.inf[3];}
console.log(JSON.stringify(res));console.log(errs);await b.close();})();
