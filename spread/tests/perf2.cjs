const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(800);
const r=await p.evaluate(()=>{G.mode="play";newWorld(buildStory());G.intro.done=true;G.hosts=[];for(let i=0;i<10;i++){const h=makeHuman('worker',2150+i*18);h.infected=true;G.hosts.push(h)}G.cam.x=2300;for(let i=0;i<70;i++)step(1/60);
const m=q=>{R.quality=q;const t0=performance.now();for(let i=0;i<60;i++)render();return +((performance.now()-t0)/60).toFixed(1)};const a=m(1),c=m(.55);window.grade=()=>{};return {full:a,low:c,fullNoGrade:m(1),lowNoGrade:m(.55)}});
console.log(r,errs);await b.close()})();
