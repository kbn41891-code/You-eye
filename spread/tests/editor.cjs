const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
// a fake shared store standing in for the artifact database
await p.addInitScript(()=>{const store={},subs={};const snap=(k)=>({exists:k in store,data:()=>JSON.parse(JSON.stringify(store[k])),metadata:{fromCache:false}});
 const doc=k=>({get:async()=>snap(k),set:async v=>{if(window.READONLY)throw Object.assign(new Error('not_writer'),{code:'not_writer'});store[k]=JSON.parse(JSON.stringify(v));(subs[k]||[]).forEach(f=>f(snap(k)))},onSnapshot:(f)=>{(subs[k]=subs[k]||[]).push(f);setTimeout(()=>f(snap(k)),50);return()=>{}}});
 window.claude={use:async n=>n==='db'?{doc,collection:()=>({onSnapshot:f=>{setTimeout(()=>f({docs:[],metadata:{fromCache:false}}),50);return()=>{}}})}:null};window.STORE=store;});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(800);
await p.click('#editorBtn');await p.waitForTimeout(300);
const st=()=>p.$eval('#edStatus',e=>e.textContent), tab=async n=>{await p.click(`#edTabs button:text-is("${n}")`);await p.waitForTimeout(80);};
console.log('1',await st());
await tab('Hive stats');await p.$eval('#ed_walk',e=>{e.value=160;e.oninput()});
await tab('Rules');await p.$eval('#ed_t_1_0',e=>{e.checked=false;e.onchange()});
await tab('Share');await p.fill('#ed_note','Test note');
console.log('2',await st(),'TUNE.walk',await p.evaluate(()=>TUNE.walk));
await p.click('#edSave');await p.waitForTimeout(300);console.log('3',await st());
await p.screenshot({path:'shots/editor.png'});
await tab('Hive stats');await p.$eval('#ed_walk',e=>{e.value=80;e.oninput()});await tab('Share');await p.click('#edSave');await p.waitForTimeout(300);
console.log('4',await st(),await p.evaluate(()=>JSON.stringify({cur:STORE['tuning/current'].cfg.walk,hist:STORE['tuning/history'].list.map(h=>h.cfg.walk)})));
await p.click('#edUndo');await p.waitForTimeout(300);console.log('5',await st(),await p.evaluate(()=>TUNE.walk));
await p.click('#edUndo');await p.waitForTimeout(300);console.log('6',await st(),await p.evaluate(()=>TUNE.walk));
await p.click('#edUndo');await p.waitForTimeout(300);console.log('7',await st());
await p.evaluate(()=>window.READONLY=true);await tab('Hive stats');await p.$eval('#ed_walk',e=>{e.value=120;e.oninput()});await tab('Share');await p.click('#edSave');await p.waitForTimeout(300);console.log('8',await st());
// keyboard navigation through the editor
await tab('Hive stats');for(let i=0;i<11;i++){await p.keyboard.press('ArrowDown');await p.waitForTimeout(40)}
await p.keyboard.press('ArrowRight');await p.waitForTimeout(60);
console.log('9 sel',await p.evaluate(()=>{const s=document.querySelector('#editor .sel');return s&&s.textContent.slice(0,40)}));
await p.click('#edClose');await p.waitForTimeout(200);
await p.click('#outbreak');await p.waitForTimeout(300);await p.click('#briefGo');await p.waitForTimeout(1500);
console.log('note visible',await p.$eval('#note',e=>e.textContent));
console.log('errors',errs);await b.close()})();
