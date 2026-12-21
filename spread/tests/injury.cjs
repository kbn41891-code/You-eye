// Injuries without health bars: shoves hurt an arm or a leg; a hurt arm drops its gear and pushes less;
// a second leg injury crawls (slow, no jumping); a field dressing fixes it all.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;show('menu')});await p.waitForTimeout(400);
const r=await p.evaluate(()=>{TUNE.toughness=3;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);LV.pickups=[];
  const h=makeHuman('worker',1500);h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;G.leader=h;const g=makeNpc({type:'guard',x:1470,state:'guard'});
  let I={x:0,y:0};Input.setSim(()=>I);const run=s=>{for(let i=0;i<s*60;i++){G.input=Input.read();step(1/60)}};run(.3);
  const o={};const speed=()=>{const x0=h.x;I={x:1,y:0};run(1);I={x:0,y:0};const d=h.x-x0;run(.5);return Math.round(d);};
  o.v0=speed();h.gear={type:'pipe',ammo:3};injure(h,'arm');o.arm=[h.armHurt,!h.gear,LV.pickups.length,weightOf(h)];
  injure(h,'leg');o.limp=h.limp;o.v1=speed();injure(h,'leg');o.crawl=h.crawl;o.v2=speed();
  const y0=h.y;I={x:0,y:0,jump:true,jumpHeld:true};run(.1);I={x:0,y:0};run(.4);o.jumped=Math.round(y0-h.y);
  G.cam.x=h.x;G.cam.zoom=1.6;run(.2);
  applyBuff('bandage',[h]);o.cured=[h.limp,h.crawl,h.armHurt];
  // a shove from a guard hurts a limb
  const h2=makeHuman('worker',1600);h2.y=0;G.npcs.push(h2);infect(h2,null);shove(g,h2);o.shoveHurts=!!(h2.armHurt||h2.limp);
  return o;});
await p.screenshot({path:'shots/new/injury.png'});
console.log(JSON.stringify(r));console.log('errors',errs.slice(0,5));await b.close();})();
