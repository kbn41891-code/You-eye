// B takes a host back off a switch even when nobody else is free, and in solo mode; the last free host still can't be left.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{settings.chosen=true;settings.padChecked=true;show('menu')});await p.waitForTimeout(400);
const r=await p.evaluate(()=>{const o={};
  const setup=n=>{newWorld(buildOutbreak(7));G.mode='play';G.intro.done=true;show('play');G.npcs=[];
    G.hosts=[...Array(n).keys()].map(i=>{const h=makeHuman('worker',600+i*30);h.infected=true;h.state='host';h.y=groundAt(h.x);return h});G.leader=G.hosts[0];G.squad='all';G.cam.x=620;};
  let I={};Input.setSim(()=>{const r=I;I={x:0};return r});const run=f=>{for(let i=0;i<f;i++){G.input=Input.read();step(1/60)}};
  // all hosts held: B frees one
  setup(2);G.hosts.forEach(h=>{h.held=true});run(2);I={x:0,hold:true};run(3);o.allHeldFreed=G.hosts.filter(h=>!h.held).length;
  // solo: leader left on switch, now leading another far away; B frees the held one near the screen middle
  setup(2);G.squad='solo';G.hosts[0].held=true;G.hosts[1].x=1400;G.leader=G.hosts[1];run(2);I={x:0,hold:true};run(3);o.soloFreed=!G.hosts[0].held;
  // solo: B leaves the leader on the spot when another host exists
  setup(2);G.squad='solo';G.leader=G.hosts[0];run(2);I={x:0,hold:true};run(3);o.soloLeft=G.hosts.filter(h=>h.held).length;
  // one host only: cannot stay behind
  setup(1);run(2);I={x:0,hold:true};run(3);o.lastStays=G.hosts[0].held?'held(bad)':'free';
  return o;});
console.log(JSON.stringify(r),errs);await b.close()})();
