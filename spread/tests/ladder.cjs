// Ladders: up on the stick at the foot climbs, the hive follows its leader up; a raised ladder at the far end drops
// when someone walks up to it; down climbs back down. A scanner guard below does not read hosts on the catwalk.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;show('menu')});await p.waitForTimeout(500);
const r=await p.evaluate(()=>{let seed=0,x0=0;for(let s=1;s<300&&!seed;s++){const L=buildOutbreak(s,{endless:true});for(let i=0;i<10;i++)L.grow();const rm=L.rooms.find(q=>q.type==='catwalk');if(rm){seed=s;x0=rm.x0;}}
  newWorld(buildOutbreak(seed,{endless:true}));for(let i=0;i<10;i++)LV.grow();G.mode='play';G.intro.done=true;show('play');
  const l0=LV.ladders.filter(l=>l.x>x0&&l.x<x0+1500).sort((a,b)=>a.x-b.x);const [la,lb]=l0;
  G.npcs=G.npcs.filter(n=>Math.abs(n.x-x0-600)<900);const guard=G.npcs.find(n=>n.type==='guard'&&n.x>x0);
  G.hosts=[0,1,2,3].map(i=>{const h=makeHuman('worker',la.x-40-i*22);h.infected=true;h.state='host';h.y=groundAt(h.x);h.order=i;return h});G.leader=G.hosts[0];
  let I={x:0,y:0};Input.setSim(()=>I);const run=s=>{for(let i=0;i<s*60;i++){G.input=Input.read();step(1/60)}};
  I={x:1,y:0};run(.5);I={x:0,y:1};run(3);I={x:0,y:0};run(3);
  const o={seed,ladders:l0.length,raised:lb.up,top:la.top};
  o.allUp=G.hosts.map(h=>Math.round(h.y));
  // walk along the catwalk past the guard to the far ladder
  G.alarm=0;I={x:1,y:0};run(7);I={x:0,y:0};run(.6);o.farDropped=!lb.up;o.alarmFromScanner=!!G.alarm;o.xs=G.hosts.map(h=>Math.round(h.x-lb.x));
  I={x:0,y:-1};run(3);I={x:0,y:0};run(3);o.allDown=G.hosts.map(h=>Math.round(h.y));o.alive=G.hosts.filter(h=>h.alive).length;
  G.cam.x=lb.x-200;return o;});
await p.waitForTimeout(600);await p.screenshot({path:'shots/new/ladder.png'});
console.log(JSON.stringify(r));console.log('errors',errs.slice(0,5));await b.close();})();
