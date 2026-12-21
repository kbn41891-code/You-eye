// The facility as a place: notes read when a host walks past, one specimen jar per floor, the PA, the look ahead on a
// new floor, delivery vans at the loading dock, and each of the four rare rooms (forced here; about 1 in 100 normally).
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;show('menu')});await p.waitForTimeout(400);
const r=await p.evaluate(()=>{const o={};
  let notes=0,jars=0,vans=0,rare=0,gold=0,rooms=0;for(let s=1;s<=100;s++){const L=buildOutbreak(s,{endless:true});for(let i=0;i<14&&!L.finished;i++)L.grow();notes+=L.notes.length;jars+=L.jars.length;vans+=L.vans.length;rare+=L.rare.length;gold+=L.goldStrain?1:0;rooms+=L.rooms.length;}
  o.gen={notes,jars,vans,rare,gold,rooms};
  const run=s=>{for(let i=0;i<s*60;i++){G.input={x:0,y:0};step(1/60)}};
  const play=(L,x)=>{newWorld(L);G.mode='play';show('play');G.intro.done=true;G.hosts=[0,1].map(i=>{const h=makeHuman('worker',x+i*20);h.infected=true;h.state='host';h.y=groundAt(h.x);return h});G.leader=G.hosts[0];};
  // a note
  let L=buildOutbreak(4,{endless:true});for(let i=0;i<8;i++)L.grow();const n=L.notes[0];play(L,n.x-80);G.hosts.forEach(h=>h.x=n.x+3);run(.2);o.note=[n.read,G.stats.notes,G.notice.slice(0,40)];
  const j=L.jars.find(q=>q.y===0)||L.jars[0];G.hosts[0].x=j.x;G.hosts[0].y=j.y;run(.2);o.jar=[j.taken,G.stats.jars];
  // a van
  L=buildOutbreak(1,{endless:true});let v=null;for(let i=0;i<30&&!v;i++){L.grow();v=L.vans[0];}
  if(v){play(L,v.x-300);v.next=.1;const n0=G.npcs.length;run(.5);o.van=[G.npcs.length-n0,v.left,G.notice.slice(0,30)];G.cam.x=v.x;run(1);}
  // a new floor
  L=buildOutbreak(2,{endless:true});for(let i=0;i<14;i++)L.grow();const d=L.descents[0];play(L,d.x+200);G.hosts.forEach(h=>h.x=d.x+300);run(.3);o.reveal=[!!G.reveal,G.depth,G.notice.slice(0,50)];run(3);o.revealOver=!G.reveal;
  // ambient PA
  G.paNext=.05;G.alarm=0;run(.2);o.pa=G.notice.slice(0,40);
  // forced rare rooms
  o.rare={};for(const k of ['party','asleep','loose','frozen']){window.__forceRare=k;const L2=buildOutbreak(5,{endless:true});for(let i=0;i<4;i++)L2.grow();window.__forceRare=null;const rr=L2.rare[0];
    if(!rr){o.rare[k]='none';continue;}play(L2,rr.x-500);run(.3);const near=G.npcs.filter(q=>Math.abs(q.x-rr.x)<500);
    o.rare[k]={told:rr.told,cake:LV.devices.some(d=>d.type==='cake'),asleep:near.filter(q=>q.state==='out').length,specimen:near.some(q=>q.type==='specimen'),ice:LV.zones.some(z=>z.frozenRoom)};
    if(k==='party'){G.cam.x=rr.x;G.cam.zoom=1;}}
  window.__forceGold=true;const L3=buildOutbreak(9);window.__forceGold=false;play(L3,1500);run(.3);o.gold=[LV.goldStrain,G.notice.slice(0,30)];
  return o;});
await p.screenshot({path:'shots/new/world2.png'});
console.log(JSON.stringify(r));console.log('errors',errs.slice(0,5));await b.close();})();
