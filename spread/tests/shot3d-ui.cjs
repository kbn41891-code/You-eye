const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.gfx='3d';settings.padChecked=true;show('menu')});await p.waitForTimeout(1500);
await p.screenshot({path:'shots/new/3d-menu.png'});
await p.evaluate(()=>{newWorld(buildOutbreak(11));G.mode='play';show('play');});await p.waitForTimeout(1200);await p.evaluate(()=>show('pause'));await p.waitForTimeout(800);await p.screenshot({path:'shots/new/3d-pause.png'});
await p.evaluate(()=>show('settings'));await p.waitForTimeout(500);await p.screenshot({path:'shots/new/3d-settings.png'});
let ed=null;try{await p.evaluate(()=>{ Editor.open('pause');});await p.waitForTimeout(1500);await p.screenshot({path:'shots/new/3d-editor.png'});ed=true}catch(e){ed=e.message}
console.log(JSON.stringify({ed,errs}));await b.close()})();
