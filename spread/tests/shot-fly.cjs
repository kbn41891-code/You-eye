// the fly can be steered in two dimensions and enters only by an ear; a climb is animated, not a jump
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;settings.controls='controller';show('menu')});await p.waitForTimeout(500);
await p.evaluate(()=>{TUNE.touch=0;newWorld(buildOutbreak(7));G.mode='play';show('play');G.intro.t=0;introSetup(G.intro);G.intro.events=[];G.intro.items=[];G.intro.t=5;
  const r=introWatcher(); G.intro.fly={x:LV.dish-40,y:-90,t:0,vx:0,vy:0,told:true,armed:true};
  window.__sim={x:0,y:0}; Input.setSim(()=>window.__sim);});
const log=[];
for(let i=0;i<40;i++){ const st=await p.evaluate(()=>{const F=G.intro.fly,r=introWatcher(); if(!F) return {gone:true,done:G.intro.done,dead:G.intro.dead}; if(!r) return {wait:1};
  const J=pose(r,G.time),tx=r.x-r.face*14,ty=J.head[1]; window.__sim={x:Math.abs(tx-F.x)>6?Math.sign(tx-F.x):0,y:Math.abs(F.y-ty)>5?(F.y>ty?1:-1):0};
  if(Math.abs(tx-F.x)<8&&Math.abs(F.y-ty)<10) window.__sim.interact=true; return {x:Math.round(F.x),y:Math.round(F.y),tx:Math.round(tx),ty:Math.round(ty),act:G.intro.act&&G.intro.act[0]};});
  log.push(st); if(i===12) await p.screenshot({path:'shots/new/intro-fly.png'}); if(st.gone) break; await p.waitForTimeout(150);}
console.log(JSON.stringify(log.filter((_,i)=>i%4==0||log[i].gone)));
await p.screenshot({path:'shots/new/intro-fly-after.png'});
// a climb up the bench leg, sampled: height must change a little each frame
await p.evaluate(()=>{newWorld(buildOutbreak(3));G.mode='play';G.intro.t=0;introSetup(G.intro);G.intro.events=[];G.intro.items=[];G.intro.t=5;G.intro.py=0;G.intro.px=LV.dish+20;G.intro.away=99;G.npcs=G.npcs.filter(n=>n.x>2000);window.__sim={x:0,y:1};});
const ys=[];for(let i=0;i<40;i++){ys.push(await p.evaluate(()=>Math.round(G.intro.px)+','+Math.round(G.intro.py)));if(i==30)await p.screenshot({path:'shots/new/intro-climb.png'});await p.waitForTimeout(130);}
console.log('climb',ys.join(' '));
console.log(errs);await b.close();})();
