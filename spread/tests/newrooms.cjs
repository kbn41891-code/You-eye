// The security corridor and containment room: each device does its job, and the fuse box shuts the watched corridor down.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;show('menu')});await p.waitForTimeout(800);
const plan=await p.evaluate(()=>{const got={};for(let s=1;s<300&&Object.keys(got).length<2;s++){const L=buildOutbreak(s,{endless:true});for(let i=0;i<14;i++)L.grow();for(const r of L.rooms)if((r.type==='security'||r.type==='containment')&&!got[r.type])got[r.type]=[s,r.x0];}return got;});
const res={};
for(const [type,[seed,x0]] of Object.entries(plan)){
 res[type]=await p.evaluate(([seed,x0,type])=>{
  newWorld(buildOutbreak(seed,{endless:true}));for(let i=0;i<14;i++)LV.grow();G.mode='play';G.intro.done=true;show('play');
  G.npcs=G.npcs.filter(n=>Math.abs(n.x-x0-600)<800);
  G.hosts=[0,1,2,3].map(i=>{const h=makeHuman('worker',x0+140+i*28);h.infected=true;h.state='host';h.y=groundAt(h.x);return h});
  G.cam.x=x0+560;G.cam.zoom=1;const run=s=>{for(let i=0;i<s*60;i++){G.input={x:0,y:0};step(1/60)}};run(.5);
  const D=t=>LV.devices.filter(d=>d.type===t&&d.x>x0&&d.x<x0+1500);const o={};
  if(type==='security'){
    const cam=D('camera')[0],las=D('laser')[0],tur=D('turret')[0],fb=D('fusebox')[0];o.has=[!!cam,!!las,!!tur,!!fb];
    // a fit in front of a camera
    G.alarm=0;const h=G.hosts[0];h.x=cam.x+(Math.sin(G.time*.6+cam.x)>0?120:-120);h.twitch=1;run(.1);o.cameraAlarm=!!G.alarm;
    // the tripwire
    G.alarm=0;h.twitch=0;h.x=las.x;h.y=0;run(.05);o.laserAlarm=!!G.alarm;
    G.alarm=0;h.x=las.x;h.y=-80;h.ground=false;DEVICES.laser.step(las,1/60);o.jumpClears=!G.alarm;
    // the turret, only with the alarm on
    if(tur){G.alarm=1;G.proj=[];h.x=tur.x-200;h.y=0;h.ground=true;tur.cd=0;DEVICES.turret.step(tur,1/60);o.turretFires=G.proj.length>0;}
    // power cut
    G.alarm=0;useDevice(fb,G.hosts);run(.1);o.cut=[cam.off>0,las.off>0,tur?tur.off>0:true];h.twitch=1;h.x=cam.x+120;run(.1);h.x=cam.x-120;run(.1);h.x=las.x;h.y=0;run(.1);o.quietAfterCut=!G.alarm;
    G.cam.x=x0+600;
  } else {
    const inc=D('incubator')[0],pump=D('pump')[0],bc=D('birdcage')[0],fan=D('ductfan')[0],pool=LV.pools.find(q=>q.x0>x0&&q.x0<x0+1400);o.has=[!!inc,!!pump,!!bc,!!fan,!!pool];
    const n0=G.npcs.filter(n=>n.type==='specimen').length;useDevice(inc,G.hosts);o.specimen=G.npcs.filter(n=>n.type==='specimen').length>n0;G.npcs=G.npcs.filter(n=>n.type!=='specimen');
    const w0=pool.water;useDevice(pump,G.hosts);run(3);o.pumpDrains=pool.water>w0+20;
    const b0=G.npcs.filter(n=>n.type==='bird').length;useDevice(bc,G.hosts);o.bird=G.npcs.filter(n=>n.type==='bird').length>b0;
    const bird=G.npcs.filter(n=>n.type==='bird').pop();infect(bird,null);bird.x=fan.x;bird.y=fan.y+10;bird.ground=false;const d0=G.drops.length;DEVICES.ductfan.step(fan,1/60);o.fanShreds=!bird.alive;
    G.cam.x=x0+640;
  }
  return o;},[seed,x0,type]);
 await p.waitForTimeout(900);await p.screenshot({path:`shots/new/room-${type}.png`});
}
console.log(JSON.stringify({plan,res}));console.log('errors',errs.slice(0,5));await b.close()})();
