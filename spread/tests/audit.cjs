// Every device, ability, experiment, buff and thrown item: use it, look for errors, and check it appears in generated levels.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text().slice(0,200))});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
const r=await p.evaluate(()=>{const out={devErr:[],abErr:[],exErr:[],buffNone:[],thrownNone:[],neverDev:[],neverItem:[],neverProp:[],neverEx:[]};
  const setup=(seed)=>{settings.chosen=true;newWorld(buildOutbreak(seed||6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];
    const hs=[];for(let i=0;i<3;i++){const h=makeHuman('worker',1500-i*30,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;h.face=1;hs.push(h);}G.lastDir=1;
    const n=makeHuman('worker',1580,{});n.y=0;n.state='type';G.npcs.push(n);const gd=makeNpc({type:'guard',x:1700,state:'guard',face:-1});G.npcs.push(gd);
    LV.props.push(makeProp('crate',1620));for(let i=0;i<20;i++)step(1/60);return {hs,n};};
  const run=s=>{for(let i=0;i<s*60;i++){G.input={x:0,y:0};step(1/60);}};
  for(const k of Object.keys(DEVICES)){try{const {hs}=setup();const d={type:k,x:1530,y:-120,dir:1,door:null,access:'red'};const D=DEVICES[k];if(D.init)D.init(d);LV.devices.push(d);if(k==='armory')hs[0].gear={type:'crowbar',ammo:5};useDevice(d,controllable());run(3);}catch(e){out.devErr.push(k+': '+String(e).slice(0,140));}}
  for(const k of Object.keys(ABILITIES)){try{setup();LV.ability=k;G.abilityCd=0;useGear(controllable());run(3);}catch(e){out.abErr.push(k+': '+String(e).slice(0,140));}}
  for(const e of EXPERIMENTS){try{settings.chosen=true;newWorld(buildOutbreak(7,{exp:e.id}));G.mode='play';show('play');run(4);}catch(er){out.exErr.push((e.id||e.name)+': '+String(er).slice(0,140));}}
  for(const k of Object.keys(ITEMS)){const d=ITEMS[k];if(d.cat!=='buff')continue;try{const {hs}=setup();const a=JSON.stringify([hs.map(h=>[h.res,h.armorHits,h.st]),G.cards,G.keys,G.badge,G.reachBoost]);hs.forEach(h=>{h.limp=1;h.st={burn:1}});const a2=JSON.stringify([hs.map(h=>[h.res,h.armorHits,h.st]),G.cards,G.keys,G.badge,G.reachBoost]);LV.pickups.push({x:1500,gear:k});pickUp(controllable());const c=JSON.stringify([hs.map(h=>[h.res,h.armorHits,h.st]),G.cards,G.keys,G.badge,G.reachBoost]);if(c===a2)out.buffNone.push(k);}catch(e){out.buffNone.push(k+' ERR '+e);}}
  for(const k of Object.keys(ITEMS)){const d=ITEMS[k];if(d.cat!=='thrown')continue;try{const {hs}=setup();let hit=false;const orig=d.impact;d.impact=function(){hit=true;return orig&&orig.apply(this,arguments);};hs[0].gear={type:k,ammo:3};useGear(controllable());run(3);d.impact=orig;if(!hit)out.thrownNone.push(k);}catch(e){out.thrownNone.push(k+' ERR '+e);}}
  // what generated levels contain
  const sd=new Set(),si=new Set(),sp=new Set(),se=new Set();
  for(let s=1;s<=60;s++){try{const L=buildOutbreak(s);(L.devices||[]).forEach(d=>sd.add(d.type));(L.pickups||[]).forEach(q=>si.add(q.gear));(L.props||[]).forEach(q=>{sp.add(q.type);if(q.contents)si.add(q.contents)});(L.devices||[]).forEach(d=>{if(d.item)si.add(d.item)});if(L.exp)se.add(L.exp.id||L.exp);if(L.experiment)se.add(L.experiment.id||L.experiment)}catch(e){out.devErr.push('gen '+s+': '+e)}}
  try{const L=buildStory();(L.devices||[]).forEach(d=>sd.add(d.type));(L.pickups||[]).forEach(q=>si.add(q.gear));(L.props||[]).forEach(q=>sp.add(q.type));}catch(e){}
  out.neverDev=Object.keys(DEVICES).filter(k=>!sd.has(k));out.neverProp=Object.keys(PROP_TYPES).filter(k=>!sp.has(k));
  out.neverItem=Object.keys(ITEMS).filter(k=>!si.has(k));out.neverEx=EXPERIMENTS.map(e=>e.id||e.name).filter(k=>!se.has(k));out.expSample=[...se].slice(0,5);
  return out;});
console.log(JSON.stringify(r,null,1));console.log('errors',errs.slice(0,8));await b.close();})();
