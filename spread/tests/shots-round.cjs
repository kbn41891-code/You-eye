// screenshots of this round's changes: bird deck, cracked and broken glass, drone with power cut
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(800);
await p.click('#outbreak');await p.waitForTimeout(400);await p.click('#briefGo');await p.waitForTimeout(2500);
await p.evaluate(()=>{
  G.intro.done=true; const x0=600; G.npcs=G.npcs.filter(n=>n.x>4000);
  G.hosts=[0,1,2,3].map(i=>{const h=makeHuman('worker',x0+40+i*26);h.infected=true;h.state='host';return h});
  LV.steps.push({x0:x0+260,x1:x0+420,y:-130,high:true,noPad:true,deck:true}); LV.plates.push({x:x0+350,target:'gl1',y:-130});
  const bd=makeCritter('bird',x0+330); bd.infected=true; bd.state='host'; bd.y=-130; G.hosts.push(bd);
  LV.barriers.push({id:'gl1',kind:'glass',x:x0+560,h:150,open:0,cracks:3.5});
  LV.barriers.push({id:'gl2',kind:'glass',x:x0+760,h:150,open:1,broken:true}); glassAt(x0+760,60);
  LV.drones.push({x0:x0+850,x1:x0+1100,x:x0+900,speed:.6,offset:0,gate:'gl1',door:x0+1400,off:1e9});
  LV.drones.push({x0:x0+250,x1:x0+500,x:x0+300,speed:.6,offset:2,gate:'gl1',door:x0+1400});
  G.cam.x=x0+480;
});
await p.waitForTimeout(1800);await p.screenshot({path:'shots/new/10-round.png'});
console.log(JSON.stringify(await p.evaluate(()=>({hostsUnderDeck:G.hosts.filter(h=>!isCritter(h)).map(h=>[Math.round(h.x),Math.round(h.y)]),bird:G.hosts.filter(isCritter).map(h=>[Math.round(h.x),Math.round(h.y)])}))));
// walk right under the deck: hosts must pass beneath it
await p.keyboard.down('KeyD');await p.waitForTimeout(2600);await p.keyboard.up('KeyD');
console.log(JSON.stringify(await p.evaluate(()=>G.hosts.filter(h=>!isCritter(h)).map(h=>[Math.round(h.x),Math.round(h.y)]))));
await p.screenshot({path:'shots/new/11-under-deck.png'});
console.log('errors',errs);await b.close();})();
