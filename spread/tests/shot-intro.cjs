const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;settings.controls='controller';show('menu')});await p.waitForTimeout(500);
await p.evaluate(()=>{TUNE.touch=0;newWorld(buildOutbreak(7));G.mode='play';show('play');G.intro.t=0;introSetup(G.intro);G.intro.events=[{k:'fly',at:1},{k:'ratcage',at:1.5},{k:'coffee',at:2}];});
await p.waitForTimeout(6000);await p.screenshot({path:'shots/new/intro-random.png'});
// out on the floor, crossing the lab
await p.evaluate(()=>{G.intro.items=[];G.intro.events=[];G.intro.py=0;G.intro.px=470;});await p.waitForTimeout(2500);await p.screenshot({path:'shots/new/intro-floor.png'});
await p.evaluate(()=>{INTRO_EVENTS.gas(G.intro,introWatcher());});await p.waitForTimeout(3500);await p.screenshot({path:'shots/new/intro-gas.png'});
console.log(errs);await b.close();})();
