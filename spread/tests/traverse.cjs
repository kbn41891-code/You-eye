// Walk a hive of 6 right through every Outbreak room type with steps/pads, then all the way back.
// Nobody may be left behind or die from the terrain.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});
const res=await p.evaluate(()=>{try{
  const out=[];
  for (const seed of [66]) { const seq=[];
    applyTune(Object.assign({},TUNE_DEFAULTS,{exps:[],expMin:0,expMax:0}));
    const L=buildOutbreak(seed);
    // strip the enemies, shutters and hazards so the test is only about terrain
    L.npcs=[];L.zones=[];L.vents=[];L.presses=[];L.sprayers=[];L.drones=[];L.pools.forEach(p=>p.water=0);L.grinders=[];L.fans=[];L.magnets=[];for(const b of L.barriers){b.open=1;b.locked=true;b.kind='shutter';b.forceOpen=1}
    newWorld(L);G.mode='play';G.intro.done=true;G.hosts=[];
    const x0=(L.rooms[1]||L.rooms[0]).x0+20;
    for(let i=0;i<6;i++){const h=makeHuman('worker',x0+i*18);G.npcs.push(h);infect(h);}
    G.__dir=0;for(let i=0;i<300;i++){G.input=Input.read();step(1/60);}
    const end=L.rooms[L.rooms.length-1].x0-100;
    Input.setSim(()=>({x:G.__dir||0}));
    const run=(dir,lim,goal)=>{G.__dir=dir;let t=0;while(t<lim){G.input=Input.read();step(1/60);const bad=G.hosts.find(h=>!isFinite(h.x));if(bad)return {nan:t,h:Object.fromEntries(Object.entries(bad).filter(([k,v])=>typeof v==='number'))};t+=1/60;const xs=controllable().map(h=>h.x);if(xs.length&&(dir>0?Math.min(...xs)>goal:Math.max(...xs)<goal))break;}G.__dir=0;for(let i=0;i<120;i++){G.input=Input.read();step(1/60);}return {t:Math.round(t),alive:living().length,xs:controllable().map(h=>Math.round(h.x)),deaths:G.corpses.length}};
    out.push({seed,stats:G.stats.deaths,rooms:L.rooms.map(r=>r.type).join(),forward:run(1,240,end),back:run(-1,240,x0+60)});
  }
  return out;}catch(e){return e.stack}});
console.log(JSON.stringify(res,null,1),errs);await b.close()})();
