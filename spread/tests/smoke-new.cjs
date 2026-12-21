const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message+' '+(e.stack||'').split('\n')[1]));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(800);
await p.click('#outbreak');await p.waitForTimeout(400);await p.click('#briefGo');await p.waitForTimeout(6000);
await p.screenshot({path:'shots/new/01-intro.png'});
console.log('intro', await p.evaluate(()=>JSON.stringify({items:G.intro.items,act:G.intro.act&&G.intro.act[0],away:G.intro.away})));
// a test room with everything
await p.evaluate(()=>{
  G.intro.done=true; const x0=600; G.cam.x=x0+400;
  G.npcs=G.npcs.filter(n=>n.x>3000);
  G.hosts=[0,1,2].map(i=>{const h=makeHuman('worker',x0+40+i*30);h.infected=true;h.state='host';return h});
  LV.props=(LV.props||[]); for (const [t,x] of [['crate',x0+160],['crateM',x0+220],['barrelF',x0+280],['cart',x0+350],['ice',x0+420],['ball',x0+470],['cabinet',x0+520]]) LV.props.push(makeProp(t,x));
  LV.devices=(LV.devices||[]); for (const [t,x,o] of [['mug',x0+600,{y:-60}],['sandwich',x0+630,{y:-60}],['vending',x0+700],['scanArch',x0+780],['areaScan',x0+900,{r:200}],['reader',x0+980,{access:'red',door:'zz'}],['fusebox',x0+1040],['locker',x0+1090],['foodcart',x0+1160,{to:x0+1500,wait:99}]]) LV.devices.push(Object.assign({type:t,x,id:'d'+(++uid)},o||{}));
  const w=makeNpc({type:'researcher',x:x0+640,state:'type',face:1}); w.access='red'; w.scanner=true; G.npcs.push(w);
  const gd=makeNpc({type:'guard',x:x0+850,state:'patrol',face:-1}); gd.scanner=true; G.npcs.push(gd);
  G.npcs.push(makeCritter('rat',x0+300)); G.npcs.push(makeCritter('bird',x0+330));
  LV.pickups.push({x:x0+120,gear:'bat'},{x:x0+90,gear:'molotov'});
  zone('water',x0+700,x0+760,99); zone('glass',x0+560,x0+590,99); zone('fire',x0+1000,x0+1060,99);
  LV.barriers.push({id:'zz',kind:'shutter',x:x0+1010,h:120,open:0});
  LV.barriers.push({id:'ww',kind:'wall',x:x0+1250,h:400,open:0,duct:true});
});
await p.waitForTimeout(1500);await p.screenshot({path:'shots/new/02-room.png'});
console.log(await p.evaluate(()=>{const r=[];const h=G.hosts[0];
  // strike, pick up, throw
  G.hosts.forEach(q=>q.x=LV.pickups[LV.pickups.length-2].x); pickUp(controllable()); r.push('gear '+(G.hosts.find(q=>q.gear)||{gear:{}}).gear.type);
  return r.join(' | ')}));
await p.keyboard.press('KeyR');await p.waitForTimeout(500);
await p.evaluate(()=>{const c=controllable()[0];c.gear={type:'molotov',ammo:2};c.face=1;useItem(c)});await p.waitForTimeout(1500);
await p.screenshot({path:'shots/new/03-fire.png'});
console.log('props',await p.evaluate(()=>LV.props.map(q=>q.type+'@'+Math.round(q.x)+','+Math.round(q.y)).join(' ')));
console.log('catalogue', await p.evaluate(()=>catalogueCount()+' items='+Object.keys(ITEMS).length+' props='+Object.keys(PROP_TYPES).length+' devices='+Object.keys(DEVICES).length));
console.log('errors',errs.slice(0,10));await b.close()})();
