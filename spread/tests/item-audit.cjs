// Every item in the catalogue, used by a host with a worker in front: did anything happen, and no errors?
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text().slice(0,200))});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
const r=await p.evaluate(()=>{const out={none:[],ok:0,err:[]};
  for(const k of Object.keys(ITEMS)){try{
    settings.chosen=true;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;TUNE.touch=0;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];
    const h=makeHuman('worker',1500,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;h.face=1;G.lastDir=1;const h2=makeHuman('worker',1470,{});h2.y=0;G.npcs.push(h2);infect(h2,null);h2.twitch=0;
    const n=makeHuman('worker',1540,{});n.y=0;n.face=1;n.state='type';G.npcs.push(n);
    for(let i=0;i<30;i++){G.input={x:0,y:0};step(1/60);}
    const snap=()=>JSON.stringify([n.alive,n.infected,n.state,n.stagger>0,JSON.stringify(n.st||{}),n.wound>G.time,Math.round(n.x),LV.zones.length,G.hosts.length,G.hosts.map(q=>q.alive),h.res,G.flash,G.reachBoost]);
    const before=snap(),fx0=G.fx.length;h.gear={type:k,ammo:3};
    const def=ITEMS[k];
    if(def.cat==='melee') strike(controllable()); else useGear(controllable());
    let changed=false;for(let i=0;i<180;i++){G.input={x:0,y:0};step(1/60);if(snap()!==before||G.fx.length>fx0){changed=true;break;}}
    if(changed)out.ok++;else out.none.push(k+'('+def.cat+')');
  }catch(e){out.err.push(k+': '+String(e).slice(0,120));}}
  return out;});
console.log(JSON.stringify(r,null,1));console.log(errs.slice(0,6));await b.close();})();
