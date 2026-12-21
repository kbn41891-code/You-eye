// Split up / everyone with me. D-pad down: only the host you have moves; hosts with jobs do them, the rest wait,
// and nobody loses the signal for being apart. D-pad up: every host drops its job and follows you.
// Giving jobs in the pause does not split up: the rest keep following, and a host with a job keeps it.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
await p.addInitScript(()=>{});
const out={};
await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];
  for(const x of [1500,1520,1540,1560]){const h=makeHuman('worker',x,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}});
await p.waitForTimeout(300);
const key=async k=>{await p.keyboard.down(k);await p.waitForTimeout(70);await p.keyboard.up(k);await p.waitForTimeout(90);};
const xs=()=>p.evaluate(()=>G.hosts.map(h=>Math.round(h.x)));
// split up with host 2 as the one you have, walk right for 3 s
await p.evaluate(()=>{G.leader=G.hosts[2];});await key('KeyT');out.squad=await p.evaluate(()=>G.squad);
const a=await xs();await p.keyboard.down('KeyD');await p.waitForTimeout(3000);await p.keyboard.up('KeyD');const b2=await xs();
out.moved=b2.map((x,i)=>x-a[i]);
await p.waitForTimeout(6000);out.alive=await p.evaluate(()=>G.hosts.filter(h=>h.alive).length);
// rally: all follow again
await key('KeyG');out.squad2=await p.evaluate(()=>G.squad);
const c=await xs();await p.keyboard.down('KeyA');await p.waitForTimeout(2500);await p.keyboard.up('KeyA');const d=await xs();out.moved2=d.map((x,i)=>x-c[i]);
// pause, give host 0 a job, resume: still 'all', host 0 keeps its job
await key('Escape');await p.evaluate(()=>{const P=Plan.state();P.x=G.hosts[0].x;P.y=G.hosts[0].y-40;});await key('Space');
await p.evaluate(()=>{const P=Plan.state();P.x=G.hosts[0].x-120;P.y=G.hosts[0].y-5;});await key('Space');await key('Escape');
out.afterPlan=await p.evaluate(()=>({squad:G.squad,leader:G.hosts.indexOf(G.leader),job:!!G.hosts[0].job}));
// D-pad on a controller: Up = rally, Down = split
out.names=await p.evaluate(()=>{const m={};for(const a of ['rally','split'])m[a]=bindsFor(a).join(' ');return m;});
console.log(JSON.stringify(out,null,1));console.log(errs);await b.close();})();
