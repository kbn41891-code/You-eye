// A random player on a controller for a few minutes of game time across several facilities: buttons, sticks,
// the pause and its orders. Looks for errors and stuck states (NaN positions, hosts latched or on a job forever).
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text().slice(0,200))});
await p.addInitScript(()=>{const btn=()=>({pressed:false,value:0});window.__pad={id:'Xbox Wireless Controller (STANDARD GAMEPAD)',index:0,connected:true,mapping:'standard',axes:[0,0,0,0],buttons:Array.from({length:17},btn)};navigator.getGamepads=()=>[window.__pad];
  localStorage.setItem('spread-rebuild-settings-v1',JSON.stringify({chosen:true,padChecked:true,controlsV:4}));});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(500);
const report=[];
for(const seed of [3,8,12,21]){
  await p.evaluate(s=>{settings.chosen=true;settings.padChecked=true;newWorld(buildOutbreak(s));G.mode='play';show('play');G.intro.done=true;
    for(let i=0;i<5;i++){const h=makeHuman('worker',300+i*20,{});h.y=groundAt(h.x);G.npcs.push(h);infect(h,null);h.twitch=0;}},seed);
  const r=await p.evaluate(async()=>{const P=__pad,R=Math.random,stuck={};let maxLatch=0,maxJob=0,nan=0,plans=0;
    const press=(i,on)=>{P.buttons[i]={pressed:on,value:on?1:0}};
    for(let t=0;t<1500;t++){   // ~25 s real time, at 60 steps a second
      if(t%9===0){for(let i=0;i<16;i++)if(i!==8&&i!==9)press(i,R()<(i===4||i===5?.06:.12));P.axes[0]=R()<.75?(R()<.6?1:-1)*R():0;P.axes[1]=R()<.2?(R()<.5?1:-1):0;P.axes[3]=R()<.1?(R()<.5?1:-1):0;}
      if(UI.screen==='plan')plans++;
      if(UI.screen!=='play'&&UI.screen!=='plan'&&R()<.05){resume();}
      await new Promise(r=>setTimeout(r,16));
      for(const h of G.hosts){if(!isFinite(h.x)||!isFinite(h.y))nan++;if(h.latched){stuck[h.id]=(stuck[h.id]||0)+1;maxLatch=Math.max(maxLatch,stuck[h.id]);}else stuck[h.id]=0;if(h.job)maxJob=Math.max(maxJob,h.job.t);}
    }
    for(let i=0;i<17;i++)press(i,false);P.axes=[0,0,0,0];if(UI.screen!=='play')resume();
    return {hosts:G.hosts.length,nan,maxLatchFrames:maxLatch,maxJobT:Math.round(maxJob),plans,screen:UI.screen,dead:G.stats?Object.values(G.stats.deaths||{}).reduce((a,b)=>a+b,0):0};});
  report.push(Object.assign({seed},r));}
console.log(JSON.stringify(report,null,0));console.log('errors',errs.slice(0,8));await b.close();})();
