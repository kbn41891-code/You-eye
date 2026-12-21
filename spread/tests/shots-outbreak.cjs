const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(1200);
await p.click('#outbreak');await p.waitForTimeout(600);await p.screenshot({path:'shots/outbreak/00-brief.png'});
await p.click('#briefGo');await p.waitForTimeout(3000);await p.screenshot({path:'shots/outbreak/01-start.png'});
// find a seed for each room type and stage a moment there
const plan=await p.evaluate(()=>{const want=['grinder','fans','magnet','tanks','press','platforms','scale','decon','drone','vents','reservoir','staff'],got={};for(let s=1;s<400&&Object.keys(got).length<want.length;s++){const L=buildOutbreak(s);for(const r of L.rooms)if(want.includes(r.type)&&!got[r.type])got[r.type]=[s,r.x0];}return got;});
let i=2;
for(const [type,[seed,x0]] of Object.entries(plan)){
  await p.evaluate(([seed,x0,type])=>{
    newWorld(buildOutbreak(seed)); G.mode='play'; G.intro.done=true; show('play');
    const xs=[x0+330,x0+370,x0+410,x0+450,x0+490];
    G.npcs=G.npcs.filter(n=>Math.abs(n.x-x0-500)<700);
    G.hosts=xs.map((x,i)=>{const h=makeHuman(['researcher','worker','tech','worker','researcher'][i],x);h.infected=true;h.state='host';h.y=groundAt(x);return h});
    G.cam.x=x0+480;G.cam.zoom=1;
    if(type==='tanks'){const t=LV.tanks[0];t.hp=1;smashTank(t,null);LV.tanks[1]&&(LV.tanks[1].crack=2,LV.tanks[1].hp=1,LV.tanks[1].leak=true);}
    if(type==='staff'){G.hosts[4].gear={type:'rifle',ammo:3};G.hosts[4].face=1;G.lastDir=1;}
    if(type==='scale'){const s=LV.scales[0];G.hosts.slice(0,2).forEach(h=>{h.x=s.x;h.held=true;h.task=s;});}
    if(type==='drone'){const d=LV.drones[0];d.cool=3;}
  },[seed,x0,type]);
  if(type==='staff'){await p.waitForTimeout(500);await p.evaluate(()=>fireGear(G.hosts[4]));await p.waitForTimeout(150);}
  else if(type==='magnet'){await p.evaluate(()=>{const m=LV.magnets[0];G.time+= (m.period-((G.time+m.offset)%m.period+m.period)%m.period)+.1;G.hosts.forEach((h,i)=>h.x=m.x-60+i*30)});await p.waitForTimeout(1500);}
  else await p.waitForTimeout(1300);
  await p.screenshot({path:`shots/outbreak/${String(i++).padStart(2,'0')}-${type}.png`});
}
// finish report
await p.evaluate(()=>{G.stats.deaths={friendly:3,grinder:2,crush:1};G.stats.infected=14;G.stats.launched=2;report();show('finish')});await p.waitForTimeout(300);
await p.screenshot({path:'shots/outbreak/99-report.png'});
console.log(JSON.stringify(plan));console.log('errors',errs);await b.close()})();
