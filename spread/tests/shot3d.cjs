// 3D look: screenshots of the opening lab, an Outbreak room with a hive, and the classic fallback; reports errors and frame time.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error'||m.type()==='warning')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.gfx='3d';settings.padChecked=true;show('menu')});await p.waitForTimeout(600);
const o={ok3d:await p.evaluate(()=>R3.ok)};
await p.evaluate(()=>{newWorld(buildOutbreak(11));G.mode='play';show('play');});await p.waitForTimeout(2500);
await p.screenshot({path:'shots/new/3d-intro.png'});
await p.evaluate(()=>{newWorld(buildOutbreak(4,{endless:true}));for(let i=0;i<3;i++)LV.grow();G.mode='play';G.intro.done=true;show('play');
  const x=LV.rooms[3].x0+200;G.hosts=[0,1,2,3,4].map(i=>{const h=makeHuman(['worker','researcher','tech','guard','worker'][i],x+i*40);h.infected=true;h.state='host';h.y=groundAt(h.x);return h});G.leader=G.hosts[0];G.cam.x=x+100;});
await p.waitForTimeout(2500);await p.screenshot({path:'shots/new/3d-room.png'});
o.ms=await p.evaluate(()=>new Promise(res=>{let n=0,t0=performance.now();const f=()=>{if(++n<30)requestAnimationFrame(f);else res(Math.round((performance.now()-t0)/30))};requestAnimationFrame(f)}));
await p.evaluate(()=>{settings.gfx='classic'});await p.waitForTimeout(800);await p.screenshot({path:'shots/new/3d-classic.png'});
console.log(JSON.stringify(o),errs.slice(0,8));await b.close()})();
