// The parasite's look: green, full tendrils, bigger hosts, mid-dash and mid-slam.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(1000);
await p.evaluate(()=>{applyTune({hue:140,marks:3,pallor:.35,hostSize:1.2,dash:450,slam:1,seq:['tanks']});newWorld(buildOutbreak(3));G.mode='play';G.intro.done=true;show('play');
 const x0=LV.rooms[1].x0;G.npcs=G.npcs.filter(n=>Math.abs(n.x-x0-400)<500);
 G.hosts=[];[0,1,2,3,4].forEach(i=>{const h=makeHuman(['researcher','worker','tech','worker','researcher'][i],x0+80+i*45);G.npcs.push(h);infect(h);});G.cam.x=x0+300;G.cam.zoom=1.15;});
await p.waitForTimeout(1500);await p.screenshot({path:'shots/look-green.png'});
await p.evaluate(()=>{G.input=null;Input.setSim(()=>({x:1,dash:true,jumpHeld:true}));});await p.waitForTimeout(120);await p.evaluate(()=>Input.setSim(()=>({x:1,jumpHeld:true})));await p.waitForTimeout(60);
await p.screenshot({path:'shots/look-dash.png'});await p.evaluate(()=>Input.setSim(null));
console.log('errors',errs);await b.close()})();
