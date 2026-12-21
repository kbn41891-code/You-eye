// Every kind of job the pause can give, on real generated facilities: a host 60 px away is ordered to it and the
// game is stepped for up to 20 s. Reports, per kind, how many got done.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text().slice(0,200))});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(500);
const res=await p.evaluate(()=>{
  const tally={},fails=[];
  const run=(seed,pick)=>{ settings.chosen=true;newWorld(buildOutbreak(seed));G.mode='play';show('play');G.intro.done=true;TUNE.touch=0;
    const T=pick();if(!T)return null;
    // keep it simple: nobody else around to get in the way
    G.npcs=G.npcs.filter(n=>Math.abs(n.x-T.x)>700||n===T.o);
    const sx=T.x-60, mk=x=>{const h=makeHuman('worker',x,{});h.y=groundAt(x);G.npcs.push(h);infect(h,null);h.twitch=0;return h;};
    const h=mk(sx), h2=mk(sx-30); G.cam.x=T.x;
    const hv=Plan._under(T.x,T.y);if(!hv||hv.kind==='go'||hv.kind==='host')return {kind:T.kind,skip:hv&&hv.kind};
    const before=T.before();Plan._assign(h,hv);if(!h.job)return {kind:T.kind,refused:true};
    for(let i=0;i<60*20;i++){G.input={x:0,y:0};step(1/60);if(T.done(before,h))return {kind:T.kind,ok:true,t:i/60};}
    return {kind:T.kind,ok:false,fail:h.jobFail,job:h.job&&h.job.kind,hx:Math.round(h.x),tx:Math.round(T.x),alive:h.alive};
  };
  const kinds={
    plate:()=>{const q=LV.plates[0];return q&&{kind:'plate',x:q.x,y:(q.y||0)-4,o:q,before:()=>0,done:()=>q.on};},
    valve:()=>{const q=LV.valves[0];return q&&{kind:'valve',x:q.x,y:-58,o:q,before:()=>0,done:(b,h)=>h.held&&h.task===q};},
    button:()=>{const q=LV.buttons.find(b=>!barrier(b.barrier).locked);return q&&{kind:'button',x:q.x,y:-57,o:q,before:()=>0,done:()=>barrier(q.barrier).locked};},
    tank:()=>{const q=LV.tanks.find(t=>!t.burst);return q&&{kind:'tank',x:q.x,y:-150,o:q,before:()=>q.hp,done:b=>q.hp<b||q.burst};},
    device:()=>{const q=(LV.devices||[]).find(d=>devLabel(d)&&d.x>400);return q&&{kind:'device:'+q.type,x:q.x,y:q.y||-60,o:q,before:()=>JSON.stringify(q,(k,v)=>typeof v==='object'&&v&&k?undefined:v),done:(b,h)=>!h.job&&JSON.stringify(q,(k,v)=>typeof v==='object'&&v&&k?undefined:v)!==b};},
    pickup:()=>{const q=(LV.pickups||[]).find(p=>!p.taken);return q&&{kind:'pickup',x:q.x,y:-10,o:q,before:()=>0,done:()=>q.taken};},
    worker:()=>{const q=G.npcs.find(n=>infectable(n)&&!isCritter(n)&&n.x>600&&n.type!=='guard');return q&&{kind:'infect:'+q.state,x:q.x,y:q.y-50,o:q,before:()=>0,done:()=>q.infected};},
    critter:()=>{const q=G.npcs.find(n=>isCritter(n)&&n.alive&&!n.infected);return q&&{kind:'animal:'+q.type,x:q.x,y:q.y-8,o:q,before:()=>0,done:()=>q.infected};},
  };
  const out=[];
  for(let seed=1;seed<=14;seed++)for(const k in kinds){let r;try{r=run(seed,kinds[k]);}catch(e){r={kind:k,err:String(e).slice(0,160)};}if(r)out.push(r);}
  for(const r of out){const k=r.kind.split(':')[0];tally[k]=tally[k]||{ok:0,n:0};if(r.skip!==undefined||r.refused){tally[k].skip=(tally[k].skip||0)+1;continue;}tally[k].n++;if(r.ok)tally[k].ok++;else fails.push(r);}
  return {tally,fails:fails.slice(0,25)};});
console.log(JSON.stringify(res.tally));for(const f of res.fails)console.log(JSON.stringify(f));console.log(errs.slice(0,5));await b.close();})();
