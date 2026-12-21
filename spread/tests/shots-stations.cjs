// Screenshots of the four combined puzzles, staged mid-solve.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(1200);
const plan=await p.evaluate(()=>{const want=['highSwitch','gasGuards','twoKeys','acidWalk'],got={};for(let s=1;s<400&&Object.keys(got).length<want.length;s++){const L=buildOutbreak(s);for(const r of L.rooms)if(want.includes(r.type)&&!got[r.type])got[r.type]=[s,r.x0];}return got;});
for(const [type,[seed,x0]] of Object.entries(plan)){
  await p.evaluate(([seed,x0,type])=>{
    newWorld(buildOutbreak(seed)); G.mode='play'; G.intro.done=true; show('play');
    G.npcs=G.npcs.filter(n=>Math.abs(n.x-x0-500)<700);
    let xs=[x0+120,x0+160,x0+200,x0+240,x0+280];
    if(type==='acidWalk'){const st=LV.steps.filter(s=>s.x0>=x0-80&&s.x0<x0+800);xs=[st[0].x0+40,st[0].x0+110,st[1].x0+30,st[1].x0+90,st[1].x1+20];}
    G.hosts=xs.map((x,i)=>{const h=makeHuman(['researcher','worker','tech','worker','researcher'][i],x);h.infected=true;h.state='host';h.y=groundAt(x);return h});
    if(type==='highSwitch'){const pl=LV.plates.find(q=>q.y&&q.x>x0);const h=G.hosts[0];h.x=pl.x;h.y=pl.y;h.held=true;h.task=pl;pl.kind='plate';G.hosts[1].x=pl.x-150;G.hosts[1].y=pl.y;const pad=LV.pads.find(q=>q.high&&q.x>x0);G.hosts[2].x=pad.x+90;G.hosts[2].y=-170;G.hosts[2].ground=false;G.hosts[2].vy=-100;G.hosts[2].vx=250;G.hosts[3].x=pl.x+260;G.hosts[4].x=pl.x+200;}
    if(type==='twoKeys'){const ps=LV.plates.filter(q=>q.x>x0&&q.x<x0+600);ps.forEach((pl,i)=>{const h=G.hosts[i];h.x=pl.x;h.held=true;h.task=pl;pl.kind='plate';});G.hosts.slice(2).forEach((h,i)=>h.x=ps[1].x+220+i*40);}
    if(type==='gasGuards'){const t=LV.tanks.find(q=>q.need&&q.x>x0);G.hosts.forEach((h,i)=>h.x=t.x-150+i*28);t.hp=1;smashTank(t,null);}
    G.cam.x=x0+(type==='acidWalk'?420:480);G.cam.zoom=1;
  },[seed,x0,type]);
  await p.waitForTimeout(type==='gasGuards'?2500:1300);
  await p.screenshot({path:`shots/outbreak/st-${type}.png`});
}
console.log(JSON.stringify(plan));console.log('errors',errs);await b.close()})();
