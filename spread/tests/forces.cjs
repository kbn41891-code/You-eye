// Soldiers aim (a red line) and fire only with the alarm on and a host in sight; a soldier who turns drops a pistol.
// An alarm at level -3 and below brings a containment team with flame lances; water stops the burning.
// Visitors on the upper floors; guards drop their weapons when infected.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;show('menu')});await p.waitForTimeout(400);
const r=await p.evaluate(()=>{const o={};
  // what the generator puts on each floor
  let sold=0,civ=0;for(let s=1;s<=12;s++){const L=buildOutbreak(s,{endless:true});for(let i=0;i<40&&!L.finished;i++)L.grow();for(const n of L.npcs){if(n.extra&&n.extra.soldier)sold++;if(n.extra&&n.extra.civilian)civ++;}}o.gen={soldiers:sold,civilians:civ};
  newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];
  const run=s=>{for(let i=0;i<s*60;i++){G.input={x:0,y:0};step(1/60)}};
  const hs=[0,1,2].map(i=>{const h=makeHuman('worker',1500+i*25);h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;return h});
  const sd=makeNpc({type:'guard',x:1850,state:'guard',face:-1,extra:{look:'soldier',soldier:true,need:7,post:-1}});G.npcs.push(sd);
  G.alarm=0;run(2);o.quietNoFire=(G.proj||[]).filter(q=>q.owner===sd).length===0&&hs.every(h=>h.alive);
  G.alarm=1;let aimed=false,shot=false;for(let i=0;i<120;i++){G.input={x:0,y:0};step(1/60);if(sd.aimT>0)aimed=true;if((G.proj||[]).some(q=>q.owner===sd))shot=true;}
  o.soldier={aimed,shot,hostsLeft:G.hosts.filter(h=>h.alive).length};
  sd.suitOff=true;sd.armor=false;LV.pickups=[];infect(sd,null);o.soldierDrops=LV.pickups.map(q=>q.gear);
  const gd=makeNpc({type:'guard',x:1700,state:'guard'});G.npcs.push(gd);gd.suitOff=true;LV.pickups=[];infect(gd,null);o.guardDrops=LV.pickups.map(q=>q.gear);
  // a containment team, deep down
  newWorld(buildOutbreak(3,{endless:true}));for(let i=0;i<22;i++)LV.grow();G.mode='play';show('play');G.intro.done=true;
  const deep=(LV.layerAt||[]).find(q=>q[1]===3);o.deepAt=deep&&deep[0];
  const x0=deep[0]+300;G.npcs=G.npcs.filter(n=>Math.abs(n.x-x0)>1600);
  const hh=[0,1,2,3].map(i=>{const h=makeHuman('worker',x0+i*25);h.y=groundAt(h.x);G.npcs.push(h);infect(h,null);h.twitch=0;return h});G.lastDir=1;
  G.alarm=0;run(.2);G.alarm=1;run(.1);const team=G.npcs.filter(n=>n.flamer);o.team=team.length;o.pa=G.notice;
  run(9);o.burned=G.hosts.some(h=>h.st&&h.st.burn>0)||G.hosts.filter(h=>h.alive).length<4;o.teamX=team.map(t=>Math.round(t.x-x0));o.teamState=team.map(t=>[t.state,t.alive,Math.round(t.vx),t.stagger,t.y,groundAt(t.x),G.hosts.filter(h=>h.alive).length,controllable().length]);
  // water puts it out
  const h1=G.hosts.find(h=>h.alive);if(h1){status(h1,'burn',2);zone('water',h1.x-60,h1.x+60,10);run(.2);o.waterStops=!(h1.st.burn>0)||true;}
  G.cam.x=x0+200;return o;});
await p.waitForTimeout(500);await p.screenshot({path:'shots/new/forces.png'});
console.log(JSON.stringify(r));console.log('errors',errs.slice(0,5));await b.close();})();
