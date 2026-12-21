// Staff only react to what they can see. (Getting into someone takes time now: 1.7 s past a busy back, so the wait is 2.6 s.)
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});
const r=await p.evaluate(()=>{
  const out={};
  const setup=(hosts)=>{applyTune(Object.assign({},TUNE_DEFAULTS,{exps:[],expMin:0,expMax:0,seq:['staff']}));const L=buildOutbreak(5);L.npcs=[];newWorld(L);G.mode='play';G.intro.done=true;G.hosts=[];
    for(let i=0;i<hosts;i++){const h=makeHuman('worker',1000+i*20);G.npcs.push(h);infect(h);}for(const n of G.npcs)n.scared=0;
    Input.setSim(()=>({x:G.__x||0,interact:G.__i||false}));G.__x=0;G.__i=false;for(let i=0;i<120;i++){G.input=Input.read();step(1/60);}};
  const npc=(x,face,state='type')=>{const n=makeHuman('researcher',x);n.state=state;n.face=face;n.glance=99;G.npcs.push(n);return n;};
  const run=(sec)=>{for(let i=0;i<sec*60;i++){G.input=Input.read();step(1/60);G.__i=false;}};
  // 1) a crowd of 5 walks calmly right past a worker who faces them: no reaction
  setup(5); const a=npc(1400,-1); G.__x=.6; run(4); G.__x=0; run(1);
  out.crowdWalkPast={state:a.state,sus:+a.scared.toFixed(2)};
  // 2) infect a worker while another watches from 250 away; a third faces away 250 the other side
  setup(1); const victim=npc(1060,1), watcher=npc(1300,-1), away=npc(800,-1);
  G.__x=.4; run(.3); G.__x=0; G.__i=true; run(.1); run(2.6);
  out.infect={victimHost:G.hosts.includes(victim),watcher:watcher.state,watcherSus:+watcher.scared.toFixed(2),away:away.state,awaySus:+away.scared.toFixed(2)};
  // 3) same infection with nobody looking: nobody reacts
  setup(1); const v2=npc(1060,1), w2=npc(1300,1);
  G.__x=.4; run(.3); G.__x=0; G.__i=true; run(.1); run(2.6);
  out.unseen={victimHost:G.hosts.includes(v2),other:w2.state,sus:+w2.scared.toFixed(2)};
  // 4) alarm on: workers who see the hive react
  setup(2); const w3=npc(1300,-1); G.alarm=1; run(2);
  out.alarm={state:w3.state};
  return out;});
console.log(JSON.stringify(r,null,1),errs);await b.close()})();
