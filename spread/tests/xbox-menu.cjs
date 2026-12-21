// Xbox browser menus: D-pad moves the highlight, A (a click on empty space) chooses it; pointing at an option highlights it
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.addInitScript(()=>{navigator.getGamepads=()=>[];localStorage.setItem('spread-rebuild-settings-v1',JSON.stringify({controls:'xbox',chosen:true,padChecked:true}));});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.evaluate(()=>{if(UI.screen==='howto'){settings.chosen=true;settings.padChecked=true;show('menu')}});await p.waitForTimeout(600);
const key=async k=>p.evaluate(([k,c])=>{for(const t of ['keydown','keyup']){const e=new KeyboardEvent(t,{key:k,bubbles:true});Object.defineProperty(e,'keyCode',{get:()=>c});document.dispatchEvent(e)}},[k,{GamepadDPadDown:204,GamepadDPadUp:203}[k]]);
const out={};
await key('GamepadDPadDown');await key('GamepadDPadDown');await p.waitForTimeout(100);
out.sel=await p.evaluate(()=>items()[UI.index]);
await p.mouse.click(1150,650);await p.waitForTimeout(200);out.afterA=await p.evaluate(()=>UI.screen);
const bb=await p.locator('#back').boundingBox();await p.mouse.move(bb.x+20,bb.y+10);await p.waitForTimeout(100);out.hoverSel=await p.evaluate(()=>items()[UI.index]);
await p.mouse.click(1200,80);await p.waitForTimeout(200);out.backByA=await p.evaluate(()=>UI.screen);
out.errs=errs;console.log(JSON.stringify(out));await b.close()})();
