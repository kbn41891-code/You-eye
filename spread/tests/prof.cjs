const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(600);
const r=await p.evaluate(()=>{G.mode='play';G.intro.done=true;G.hosts=[];for(let i=0;i<10;i++){const h=makeHuman('worker',2150+i*18);h.infected=true;G.hosts.push(h)}G.cam.x=2300;for(let i=0;i<70;i++)step(1/60);
 const parts={sky:()=>drawSky(sectionBlend(G.cam.x)),far:()=>drawFar(sectionBlend(G.cam.x)),mid:()=>drawMid(sectionBlend(G.cam.x)),room:()=>drawRoom(sectionBlend(G.cam.x)),light:()=>lightMap(sectionBlend(G.cam.x)),vol:()=>volumetrics(sectionBlend(G.cam.x)),fog:()=>fog(sectionBlend(G.cam.x)),fg:()=>foreground(),
 bodies:()=>{worldT(1);for(const h of G.hosts)drawBody(pose(h,G.time),h)},
 post:()=>{g.setTransform(1,0,0,1,0,0);g.drawImage(R.vig,0,0)},
 grain:()=>{g.setTransform(1,0,0,1,0,0);g.globalAlpha=.9;g.fillStyle=g.createPattern(R.grain,'repeat');g.fillRect(0,0,R.c.width,R.c.height);g.globalAlpha=1}};
 g=R.g;const out={};for(const [k,f] of Object.entries(parts)){f();const t0=performance.now();for(let i=0;i<20;i++)f();out[k]=((performance.now()-t0)/20).toFixed(2)}return out});
console.log(r);await b.close()})();
