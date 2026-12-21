// Creator: tabs, presets, stage builder, shared creations (fake database), playing a creation.
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.addInitScript(()=>{const store={},subs={},csubs=[];const snap=k=>({id:k.split('/').pop(),exists:k in store,data:()=>JSON.parse(JSON.stringify(store[k])),metadata:{fromCache:false}});
 const coll=()=>({docs:Object.keys(store).filter(k=>k.startsWith('creations/')).map(snap),metadata:{fromCache:false}});
 const doc=k=>({get:async()=>snap(k),set:async v=>{if(window.READONLY)throw Object.assign(new Error('not_writer'),{code:'not_writer'});if(k.startsWith('creations/')&&k!=='creations/'+window.UID)throw Object.assign(new Error('not_writer'),{code:'not_writer'});store[k]=JSON.parse(JSON.stringify(v));(subs[k]||[]).forEach(f=>f(snap(k)));if(k.startsWith('creations/'))csubs.forEach(f=>f(coll()))},onSnapshot:f=>{(subs[k]=subs[k]||[]).push(f);setTimeout(()=>f(snap(k)),50);return()=>{}}});
 const collection=n=>({onSnapshot:f=>{csubs.push(f);setTimeout(()=>f(coll()),60);return()=>{}}});
 window.UID='me1';store['creations/other9']={list:[{title:'<b>Someone else</b>',cfg:{airJumps:2,dash:400,seq:['vents','press','bogus'],hue:120,toughness:99},at:5}]};
 window.claude={use:async n=>n==='db'?{doc,collection}:n==='user'?{id:async()=>window.UID}:null};window.STORE=store;});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(800);
await p.click('#editorBtn');await p.waitForTimeout(300);
const st=()=>p.$eval('#edStatus',e=>e.textContent), tab=async n=>{await p.click(`#edTabs button:text-is("${n}")`);await p.waitForTimeout(120);};
await p.click('#edPre_Hard');console.log('hard',await p.evaluate(()=>[TUNE.toughness,TUNE.guardBonus,TUNE.pace].join()));
await p.screenshot({path:'shots/creator-difficulty.png'});
await tab('Moves');await p.$eval('#ed_airJumps',e=>{e.value=1;e.oninput()});await p.$eval('#ed_dash',e=>{e.value=450;e.oninput()});await p.$eval('#ed_slam',e=>{e.checked=true;e.onchange()});
await tab('Look');await p.$eval('#ed_hue',e=>{e.value=140;e.oninput()});await p.$eval('#ed_marks',e=>{e.value=3;e.oninput()});await p.selectOption('#ed_zero','worker');
await p.screenshot({path:'shots/creator-look.png'});
await tab('Stage');await p.selectOption('#ed_addRoom','highSwitch');await p.click('#edSeqAdd');await p.selectOption('#ed_addRoom','staff');await p.click('#edSeqAdd');await p.click('#edSeqAdd');await p.click('#edSeqUp1');
console.log('seq',await p.evaluate(()=>TUNE.seq.join()));
await p.screenshot({path:'shots/creator-stage.png'});
await tab('Creations');await p.waitForTimeout(200);
console.log('list',await p.$$eval('.seqrow span',s=>s.map(x=>x.textContent)));
await p.fill('#ed_title','Green tendrils');await p.click('#edSaveMine');await p.waitForTimeout(300);console.log('saved',await st());
console.log('list2',await p.$$eval('.seqrow span',s=>s.map(x=>x.textContent)));
await p.screenshot({path:'shots/creator-creations.png'});
// play someone else's: values must be cleaned
await p.click('#edPlayC1');await p.waitForTimeout(300);
console.log('played other',await p.evaluate(()=>JSON.stringify({aj:TUNE.airJumps,dash:TUNE.dash,seq:TUNE.seq,t:TUNE.toughness,screen:UI.screen})));
await p.click('#briefGo');await p.waitForTimeout(1200);
console.log('rooms',await p.evaluate(()=>LV.rooms.map(r=>r.type).join()));
// read-only person cannot save
await p.evaluate(()=>{window.READONLY=true;toMenu();});await p.click('#editorBtn');await tab('Creations');await p.click('#edSaveMine');await p.waitForTimeout(200);console.log('readonly',await st());
// keyboard: tabs reachable, select adjusts with arrows
await tab('Look');await p.evaluate(()=>{UI.index=MENUS.editor.indexOf('ed_zero');highlight();});await p.keyboard.press('ArrowRight');await p.waitForTimeout(60);console.log('zero',await p.evaluate(()=>TUNE.zero));
console.log('errors',errs);await b.close()})();
