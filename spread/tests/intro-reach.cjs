// The parasite seen from across the room is not caught on the spot: the person has to walk over and reach it.
// Seen next to someone, it is caught at once. Back in the dish before they get there, they give up.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.addInitScript(()=>{localStorage.setItem('spread-settings',JSON.stringify({chosen:true,padChecked:true,controlsV:3}));});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
const out={};
const setup=async(seed,gap)=>p.evaluate(([seed,gap])=>{settings.chosen=true;settings.padChecked=true;newWorld(buildOutbreak(seed));G.mode='play';show('play');
  introStep(1/60,{x:0,y:0});const I=G.intro;let x0=200;while(x0<1000&&[0,40,80,120,160].some(k=>benchAt(x0-k)||benchAt(x0+k)))x0+=5;I.t=5;I.caught=0;I.grab=null;I.py=0;I.vy=null;I.climb=null;I.legGo=null;I.toss=null;I.fly=null;I.px=x0;
  // one worker on the floor, facing the worm, gap px away; everyone else far off
  for(const n of G.npcs){if(Math.abs(n.x-x0)<900){n.x=3000+Math.random()*500;}}
  const n=makeHuman('worker',x0+gap,{});n.y=0;n.face=-1;n.state='mop';G.npcs.push(n);window.__w=n;return I.caught||0;},[seed,gap]);
// far: 120 px away. Move the worm for a moment.
await setup(3,120);
await p.evaluate(()=>{Input.setSim(()=>({x:-1}))});await p.waitForTimeout(300);
out.farState=await p.evaluate(()=>({inp:JSON.stringify(G.input).slice(0,30),climb:G.intro.climb,leg:G.intro.legGo,toss:!!G.intro.toss,grab:!!G.intro.grab,scr:UI.screen,mode:G.mode,px:G.intro.px,items:!!G.intro.items,caught:G.intro.caught||0,state:__w.state,gap:Math.round(__w.x-G.intro.px)}));
await p.evaluate(()=>{Input.setSim(null)});
await p.waitForTimeout(2500);
out.farLater=await p.evaluate(()=>({caught:G.intro.caught||0,state:__w.state,gap:Math.round(__w.x-G.intro.px)}));
// near: 20 px away
await setup(4,20);
await p.evaluate(()=>{Input.setSim(()=>({x:-1}))});await p.waitForTimeout(300);await p.evaluate(()=>{Input.setSim(null)});await p.waitForTimeout(300);
out.near=await p.evaluate(()=>({caught:G.intro.caught||0,spot:!!introSpotter(G.intro,true,null),sees:sees(__w,G.intro.px,__w.y),sweeping:__w.sweeping,t:G.intro.t,done:G.intro.done,px:G.intro.px,dead:G.intro.dead,wx:__w.x}));
console.log(JSON.stringify(out,null,1));console.log(errs);await b.close();})();
