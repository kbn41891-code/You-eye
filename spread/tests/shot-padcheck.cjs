const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
await p.addInitScript(()=>{navigator.getGamepads=()=>[];});
await p.goto('file://'+process.cwd()+'/dist/index.html');await p.waitForTimeout(400);
await p.click('#howXbox');await p.waitForTimeout(300);await p.mouse.click(640,600);await p.waitForTimeout(600);
await p.screenshot({path:'shots/new/button-check.png'});await b.close();})();
