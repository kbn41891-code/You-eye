// The opening: the parasite has to find a way in. Checks each way works with real key presses.
// The bot only crawls when nobody can see it, and stops a moment before the researcher turns back;
// once someone is cut it heads for the wound (any of the staff can spot it and come to pick it up).
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;settings.controls='controller';settings.gfx='classic';show('menu')});await p.waitForTimeout(500);
const res={};
for (const way of ['mug','sandwich','scalpel','slide','wait','caught']) {
  await p.evaluate((way)=>{{let st=9;Math.random=()=>{st=(st*1664525+1013904223)>>>0;return st/4294967296}}TUNE.touch=0;newWorld(buildOutbreak(42));G.mode='play';show('play');G.intro.t=0;introSetup(G.intro);
    if(way!=='wait'&&way!=='caught'){G.intro.items=[{type:way,x:LV.dish-52,born:0,life:999}];} G.intro.events= way==='wait'?[{k:'cut',at:4},{k:'cut',at:14},{k:'cut',at:24}]:[];},way);
  await p.waitForTimeout(3500);
  const t0=Date.now(); let ok=false;
  while(Date.now()-t0<40000){
    const s=await p.evaluate(()=>({done:G.intro.done,dead:G.intro.dead,away:G.intro.away>.4,lean:G.intro.lean>0,px:G.intro.px,act:G.intro.act&&G.intro.act[0],hidden:!!G.intro.hidden,it:G.intro.items[0]&&G.intro.items[0].x,watch:G.intro.away<=0,wx:(G.npcs.filter(n=>n.alive&&!n.infected&&n.wound>G.time).sort((a,b)=>Math.abs(a.x-G.intro.px)-Math.abs(b.x-G.intro.px))[0]||{}).x,safe:G.npcs.every(n=>!n.alive||n.infected||isCritter(n)||sees(n,G.intro.px,n.y)<1)&&!G.npcs.some(n=>n.state==='grab')}));
    if(s.done){ok=true;break} if(s.dead){ok='dead';break}
    if(way==='caught'){ await p.keyboard.down('ArrowLeft'); await p.waitForTimeout(400); await p.keyboard.up('ArrowLeft'); continue; }
    if(s.act&&!/Wait/.test(s.act)){ await p.keyboard.press('KeyE'); await p.waitForTimeout(200); continue; }
    if(way==='wait'&&s.wx!=null&&Math.abs(s.wx-s.px)>220)s.wx=null;   // a patient player waits for an accident close by
    if(s.wx!=null)s.it=s.wx;
    if(s.hidden||(way==='wait'&&s.wx==null)){ await p.waitForTimeout(300); continue; }
    if((s.away||s.wx!=null) && s.safe && Math.abs(s.px-s.it)>8){ const k=s.px>s.it?'ArrowLeft':'ArrowRight'; await p.keyboard.down(k); await p.waitForTimeout(150); await p.keyboard.up(k); }
    else await p.waitForTimeout(150);
  }
  res[way]=ok+' hosts='+(await p.evaluate(()=>G.hosts.length))+' caught='+(await p.evaluate(()=>G.intro.caught||0));
  if(way==='mug') await p.screenshot({path:'shots/new/04-after-mug.png'});
}
console.log(JSON.stringify(res,null,1));console.log('errors',errs.slice(0,5));await b.close()})();
