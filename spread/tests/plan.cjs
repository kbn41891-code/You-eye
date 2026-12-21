// Pause = plan: the world freezes, a pointer gives one host a job (stand on a switch), another goes to wait;
// on resume they carry it out while the rest stay with the player.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.addInitScript(()=>{localStorage.setItem('spread-settings',JSON.stringify({chosen:true,padChecked:true,controlsV:3}));});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(500);
await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);
  for(let i=0;i<3;i++){const h=makeHuman('worker',1480+i*30,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;}
  LV.plates.length=0;LV.plates.push({x:1640,y:0,kind:'plate'});LV.pickups=[];});
await p.waitForTimeout(2500);
const key=async k=>{await p.keyboard.down(k);await p.waitForTimeout(70);await p.keyboard.up(k);await p.waitForTimeout(90);};
const out={};
await key('Escape'); out.screen=await p.evaluate(()=>UI.screen);
const t0=await p.evaluate(()=>G.time); await p.waitForTimeout(400); out.frozen=await p.evaluate(t=>G.time===t,t0);
out.bar=await p.evaluate(()=>!$('plan').classList.contains('hidden'));
// pick host 0 with the mouse, then click the plate
const scr=(x,y)=>p.evaluate(([x,y])=>{const Z=R.S*G.cam.zoom;return [R.W/2+(x-G.cam.x)*Z,R.H/2+(y-G.cam.y)*Z]},[x,y]);
const h0=await p.evaluate(()=>[G.hosts[0].x,G.hosts[0].y-40]);let s=await scr(...h0);await p.mouse.click(s[0],s[1]);await p.waitForTimeout(150);
out.sel=await p.evaluate(()=>Plan.state().sel===G.hosts[0]);
s=await scr(1640,-4);out.s=s;out.c0=await p.evaluate(()=>Input.cursor.moved);await p.mouse.move(s[0],s[1]);out.c1=await p.evaluate(()=>[Input.cursor.moved,Input.cursor.x]);await p.waitForTimeout(120);out.hoverPlate=await p.evaluate(()=>[Plan.state().hover.kind,Math.round(Plan.state().x),Math.round(Plan.state().y),G.hosts.map(h=>Math.round(h.x)),Math.round(G.cam.x),R.S,G.cam.zoom]);
await p.mouse.click(s[0],s[1]);await p.waitForTimeout(150);
out.job=await p.evaluate(()=>G.hosts[0].job&&G.hosts[0].job.kind);
// host 1 with the keyboard pointer: move it onto host 1 (W/A/S/D move it), Space chooses
await p.evaluate(()=>{const P=Plan.state();P.x=G.hosts[1].x;P.y=G.hosts[1].y-40;});await key('Space');
out.sel1=await p.evaluate(()=>Plan.state().sel===G.hosts[1]);
await p.keyboard.down('KeyA');await p.waitForTimeout(500);await p.keyboard.up('KeyA');await p.waitForTimeout(60);
out.ptrMoved=await p.evaluate(()=>Math.round(G.hosts[1].x-Plan.state().x));
await key('Space'); out.job1=await p.evaluate(()=>G.hosts[1].job&&G.hosts[1].job.kind);
out.text=await p.textContent('#planTop');
await p.screenshot({path:'shots/new/plan.png'});
// a stick click opens the menu; B goes back to the plan; Esc resumes
await key('KeyV'); out.menu=await p.evaluate(()=>UI.screen); await key('KeyQ'); out.back=await p.evaluate(()=>UI.screen);
await key('Escape'); out.resumed=await p.evaluate(()=>UI.screen);
const hx2=await p.evaluate(()=>G.hosts[2].x);
await p.waitForTimeout(4000);
out.after=await p.evaluate(()=>({h0:[Math.round(G.hosts[0].x),G.hosts[0].held,G.hosts[0].task&&G.hosts[0].task.kind],plateOn:LV.plates[0].on,h1:[Math.round(G.hosts[1].x),G.hosts[1].held],job0:!!G.hosts[0].job}));
out.h2followedLast=await p.evaluate(x=>Math.round(G.hosts[2].x-x),hx2);
// a host with a job keeps it: moving the stick does not pull it off
await key('Escape');await p.evaluate(()=>{const P=Plan.state();P.x=G.hosts[2].x;P.y=G.hosts[2].y-40;});out.pre=await p.evaluate(()=>[Plan.state().x,G.hosts.map(h=>[Math.round(h.x),Math.round(h.y),h.held,h.alive])]);await key('Space');out.post=await p.evaluate(()=>[Plan.state().x,Plan.state().hover.kind]);
await p.evaluate(()=>{const P=Plan.state();P.x=G.hosts[2].x-130;P.y=G.hosts[2].y-5;});await key('Space');out.dbg=await p.evaluate(()=>[UI.screen,Plan.state()&&G.hosts.indexOf(Plan.state().last),Plan.state()&&G.hosts.indexOf(Plan.state().sel),!!G.hosts[2].job,G.hosts[2].held,G.notice]);await key('Escape');out.dbg2=await p.evaluate(()=>[G.hosts.indexOf(G.leader),!!G.hosts[2].job,G.notice]);
out.leaderNotOnJob=await p.evaluate(()=>!(G.leader&&G.leader.job));
await p.keyboard.down('KeyA');await p.waitForTimeout(300);await p.keyboard.up('KeyA');
out.jobKept=await p.evaluate(()=>!!G.hosts[2].job||G.hosts[2].held);
// an infect job: a worker further on, facing away
out.infect=await p.evaluate(async()=>{TUNE.touch=1;const n=makeHuman('worker',G.hosts[2].x+260,{});n.y=0;n.face=1;n.state='work';G.npcs.push(n);const h=G.hosts[2];h.job={kind:'infect',o:n,x:n.x,t:0};
  await new Promise(r=>setTimeout(r,5000));return {infected:!!n.infected,hosts:G.hosts.length,jobLeft:!!h.job,nx:Math.round(n.x),hx:Math.round(h.x),state:n.state,alive:n.alive,notice:G.notice,exp:exposure(n,h)};});
console.log(JSON.stringify(out,null,1));console.log(errs);await b.close();})();
