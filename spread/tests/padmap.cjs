// A controller that reports its own layout (as Edge on Xbox can): scrambled buttons, sticks on other axes and
// inverted, triggers and the D-pad as axes. The Button check learns it; then the game reads it correctly.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();
const ctx=await b.newContext({viewport:{width:1280,height:720},userAgent:'Mozilla/5.0 (Windows NT 10.0; Win64; x64; Xbox; Xbox Series X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0'});
const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.addInitScript(()=>{const btn=()=>({pressed:false,value:0});
  window.__pad={id:'Odd Controller',index:0,connected:true,mapping:'',axes:[0,0,0,0,-1,-1,0,0,0,1.29],buttons:Array.from({length:16},btn)};
  navigator.getGamepads=()=>[window.__pad];});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(600);
// the layout of this odd controller
const BTN={A:15,B:0,X:12,Y:3,LB:6,RB:7,View:10,LS:13,RS:14}, AX={LT:[4,1],RT:[5,1]}, HAT={Up:-1,Right:-.43,Down:.14,Left:.71};
const STICK={lx:[2,-1],ly:[3,-1],rx:[0,1],ry:[1,1]};   // [axis, which sign is right/down]
const set=(f)=>p.evaluate(f);
const press=async(name)=>{
  if(BTN[name]!=null){await p.evaluate(i=>{__pad.buttons[i]={pressed:true,value:1}},BTN[name]);await p.waitForTimeout(150);await p.evaluate(i=>{__pad.buttons[i]={pressed:false,value:0}},BTN[name]);}
  else if(AX[name]){await p.evaluate(([i,v])=>{__pad.axes[i]=v},AX[name]);await p.waitForTimeout(150);await p.evaluate(i=>{__pad.axes[i]=-1},AX[name][0]);}
  else if(HAT[name]!=null){await p.evaluate(v=>{__pad.axes[9]=v},HAT[name]);await p.waitForTimeout(150);await p.evaluate(()=>{__pad.axes[9]=1.29});}
  else if(STICK[name]){await p.evaluate(([i,s])=>{__pad.axes[i]=s},STICK[name]);await p.waitForTimeout(150);await p.evaluate(i=>{__pad.axes[i]=0},STICK[name][0]);}
  await p.waitForTimeout(250);};
const out={};
out.screen=await p.evaluate(()=>UI.screen);
out.ask0=await p.textContent('#pcAsk');
for(const n of ['A','B','X','Y','LB','RB','LT','RT','LS','RS','Up','Down','Left','Right','lx','ly','rx','ry']) await press(n);
await p.waitForTimeout(300);
out.done=await p.textContent('#pcAsk');
out.map=await p.evaluate(()=>JSON.stringify(settings.padMap));
await p.waitForTimeout(2500);out.after=await p.evaluate(()=>UI.screen);
// play: push the left stick right (axis 2, negative on this controller): the hive walks right
await p.evaluate(()=>{TUNE.touch=1;newWorld(buildOutbreak(6));G.mode='play';show('play');G.intro.done=true;G.npcs=G.npcs.filter(n=>n.x>9000);
  for(let i=0;i<2;i++){const h=makeHuman('worker',1480+i*30,{});h.y=0;G.npcs.push(h);infect(h,null);h.twitch=0;} LV.pickups=[];});
await p.waitForTimeout(500);
const x0=await p.evaluate(()=>G.hosts[0].x);await p.evaluate(()=>{__pad.axes[2]=-1});await p.waitForTimeout(800);await p.evaluate(()=>{__pad.axes[2]=0});
out.stickRight=Math.round(await p.evaluate(()=>G.hosts[0].x)-x0);
// A (raw 15, which a standard reading would call D-pad right) jumps and does not walk
const x1=await p.evaluate(()=>G.hosts[0].x);await p.evaluate(()=>{__pad.buttons[15]={pressed:true,value:1}});await p.waitForTimeout(120);
out.aJumps=await p.evaluate(()=>G.hosts.some(h=>!h.ground));await p.evaluate(()=>{__pad.buttons[15]={pressed:false,value:0}});await p.waitForTimeout(900);
out.aWalked=Math.round(await p.evaluate(()=>G.hosts[0].x)-x1);
// D-pad up on the hat: no infect/use, just "up"
out.inputs=await p.evaluate(async()=>{__pad.buttons[12]={pressed:true,value:1};await new Promise(r=>setTimeout(r,60));const a=Object.assign({},G.input);__pad.buttons[12]={pressed:false,value:0};return {x_is_interact:a.interact||'(edge passed)'}});
// every learned control comes through under its right name (the next token heard)
const hear=async(on,off)=>{await p.evaluate(()=>{window.__heard=null;Input.capture(t=>{window.__heard=t})});await p.evaluate(on);await p.waitForTimeout(150);const t=await p.evaluate(()=>window.__heard);await p.evaluate(off);await p.waitForTimeout(150);return t;};
out.heard={X:await hear(()=>{__pad.buttons[12]={pressed:true,value:1}},()=>{__pad.buttons[12]={pressed:false,value:0}}),
  LT:await hear(()=>{__pad.axes[4]=1},()=>{__pad.axes[4]=-1}), RT:await hear(()=>{__pad.axes[5]=1},()=>{__pad.axes[5]=-1}),
  LS:await hear(()=>{__pad.buttons[13]={pressed:true,value:1}},()=>{__pad.buttons[13]={pressed:false,value:0}}),
  RSDown:await hear(()=>{__pad.axes[1]=1},()=>{__pad.axes[1]=0}), DUp:await hear(()=>{__pad.axes[9]=-1},()=>{__pad.axes[9]=1.29}),
  DLeft:await hear(()=>{__pad.axes[9]=.71},()=>{__pad.axes[9]=1.29})};
// the stick pushed up climbs (y>0), not down
out.stickUpY=await p.evaluate(async()=>{__pad.axes[3]=1;await new Promise(r=>setTimeout(r,80));const y=Input.read().y;__pad.axes[3]=0;return y;});
// View pauses
// on Xbox, View is Edge's: it must not pause. Both bumpers together pause, without a dash or a strike.
await p.evaluate(()=>{__pad.buttons[10]={pressed:true,value:1}});await p.waitForTimeout(120);await p.evaluate(()=>{__pad.buttons[10]={pressed:false,value:0}});await p.waitForTimeout(200);
out.viewIgnored=await p.evaluate(()=>UI.screen);
await p.evaluate(()=>{TUNE.dash=420;G.hosts.forEach(h=>{h.dashT=0;h.dashCd=0});});
await p.evaluate(()=>{__pad.buttons[6]={pressed:true,value:1}});await p.waitForTimeout(30);await p.evaluate(()=>{__pad.buttons[7]={pressed:true,value:1}});await p.waitForTimeout(150);
out.chordPauses=await p.evaluate(()=>UI.screen);out.noDash=await p.evaluate(()=>G.hosts.every(h=>!(h.dashT>0)&&!(h.dashCd>0)));
await p.evaluate(()=>{__pad.buttons[6]={pressed:false,value:0};__pad.buttons[7]={pressed:false,value:0}});await p.waitForTimeout(200);
await p.evaluate(()=>{__pad.buttons[6]={pressed:true,value:1};__pad.buttons[7]={pressed:true,value:1}});await p.waitForTimeout(150);await p.evaluate(()=>{__pad.buttons[6]={pressed:false,value:0};__pad.buttons[7]={pressed:false,value:0}});await p.waitForTimeout(200);
out.chordResumes=await p.evaluate(()=>UI.screen);
// LB alone still dashes (dash switched on for this check)
await p.evaluate(()=>{TUNE.dash=420});
await p.evaluate(()=>{__pad.buttons[6]={pressed:true,value:1}});await p.waitForTimeout(150);out.lbDash=await p.evaluate(()=>G.hosts.some(h=>h.dashCd>0));await p.evaluate(()=>{__pad.buttons[6]={pressed:false,value:0}});
console.log(JSON.stringify(out,null,1));console.log(errs);await b.close();})();
