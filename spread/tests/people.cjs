// Staff act like people: in the opening the researcher leaves the dish on their own within ~15 s (chat or stroll) and comes back;
// across a facility, idle staff chat and stroll, and stop as soon as there is an alarm.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;show('menu')});await p.waitForTimeout(400);
const r=await p.evaluate(()=>{const o={};let I={x:0};Input.setSim(()=>I);const run=s=>{for(let i=0;i<s*60;i++){G.input=Input.read();step(1/60)}};
  const firstAway=[];
  for(let s=1;s<=8;s++){newWorld(buildOutbreak(s));G.mode='play';show('play');G.intro.t=0;introSetup(G.intro);G.intro.events=[];
    let t=0,left=null,back=false,here=false;for(;t<40;t+=.25){run(.25);const w=introWatcher();if(w)here=true;if(here&&!w&&left==null)left=t;if(left!=null&&w&&t>left+1){back=true;break}}
    firstAway.push([left,back]);}
  o.introLeft=firstAway;
  newWorld(buildOutbreak(3,{endless:true}));for(let i=0;i<3;i++)LV.grow();G.mode='play';G.intro.done=true;show('play');
  G.hosts=[];const seen={chat:0,stroll:0};for(let i=0;i<60*60;i++){G.input=Input.read();step(1/60);if(i%30===0)for(const n of G.npcs){if(n.state==='chat')seen.chat++;if(n.state==='stroll')seen.stroll++;}}
  o.facility=seen;G.alarm=1;run(1);o.afterAlarm=G.npcs.filter(n=>n.state==='chat'||n.state==='stroll').length;
  return o;});
console.log(JSON.stringify(r));console.log('errors',errs.slice(0,5));await b.close()})();
