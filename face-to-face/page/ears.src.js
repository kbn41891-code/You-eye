// ---- Listening: tap Talk once and just talk. It hears you, notices when you've finished, answers, then listens again. ----
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let dictOn=false,micHeard=false,hearing=false,talking=false,heard='',hush=0,rec=null,srBad=!SR,dictBad=false,hold=false,deaf=0,quick=0,noteT=0,micOK=false,why=[],watch=0;
try{hold=localStorage.getItem('hold')=='1'}catch{}
const log_=x=>{why.push(x);why=why.slice(-6)};
function note(t,ms,chk){clearTimeout(noteT);$('note').textContent=t||'';if(t&&chk){const b=document.createElement('button');b.type='button';b.textContent='Check my microphone';b.onclick=micCheck;$('note').append(' ',b)}$('note').hidden=!t;if(t&&ms)noteT=setTimeout(()=>note(''),ms)}
let opening=false;
// ---- Trigger word: the microphone can stay open, but nothing counts as talking to me until these words are heard.
let wakeW='trigger word',wakeOn=true,awake=false,gate=true,cutN=-1,wakeT=0;try{wakeW=localStorage.getItem('wakeW')||wakeW;wakeOn=localStorage.getItem('wakeOn')!='0'}catch{}
const keepWake=()=>{try{localStorage.setItem('wakeW',wakeW);localStorage.setItem('wakeOn',wakeOn?'1':'0')}catch{}};
const plain=s=>s.toLowerCase().normalize('NFD').replace(/[^\p{L}\p{N}]/gu,''),apart=(a,b)=>{let p=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){const q=[i];for(let j=1;j<=b.length;j++)q[j]=Math.min(p[j]+1,q[j-1]+1,p[j-1]+(a[i-1]!=b[j-1]));p=q}return p[b.length]};
const ALSO={claude:['cloud','clawed','claud','clod','klaud','clode']};
// Finds the trigger in what was heard, allowing for small mishearings. Gives the number of words up to its end, or -1.
const spot=W=>{const k=plain(wakeW),n=wakeW.trim().split(/\s+/).length,max=k.length<5?0:k.length<9?1:2;let best=-1,bd=99,from=-1;for(let i=0;i<W.length&&(from<0||i<=from+1);i++)for(let m=1;m<=n+1&&i+m<=W.length;m++){const w=plain(W.slice(i,i+m).map(x=>x[0]).join('')),d=w==k||(ALSO[k]||[]).includes(w)?0:w[0]==k[0]?apart(w,k):99;if(d<=max&&d<bd){bd=d;best=i+m;if(from<0)from=i}}return best};
const lm=()=>{mode=wakeOn&&!awake?(mode=='listening'?'idle':mode):'listening'};
const doze=()=>{clearTimeout(wakeT);awake=false;gate=true;cutN=-1};
const napSoon=()=>{clearTimeout(wakeT);wakeT=setTimeout(()=>{if(busy||!awake||say.value.trim())return;doze();if(rec){skip=seen}heard='';lm();showTalk()},9000)};
// What is left of the words once everything up to the trigger is dropped; null while still waiting for it.
const past=t=>{if(!wakeOn||awake&&!gate)return t;const W=[...t.matchAll(/[\p{L}\p{N}'’]+/gu)],n=spot(W);if(n>=0)cutN=n;else if(!awake)return null;
 if(!awake){awake=true;mode='listening';look=[0,0];nextLook=T+2.5;acts.push([T,[.9,x=>({br:.4*hump(x),lid:-.07*hump(x),drop:14*hump(x)})]]);napSoon();showTalk()}
 return W[cutN]?t.slice(W[cutN].index):''};
// Anything that breaks is said on the page, not swallowed.
addEventListener('error',e=>{if(e.message&&!/ResizeObserver|Script error/.test(e.message))note('Something on this page broke: '+e.message.slice(0,140))});
const showTalk=()=>{mic.textContent=opening&&!hearing?'Opening the mic…':hearing&&!busy?(wakeOn&&!awake?'Waiting… (stop)':'Listening… (stop)'):talking?(busy?'Answering… (stop)':'Tap to talk'):'Talk';mic.setAttribute('aria-pressed',hearing&&!busy);mic.classList.toggle('dozing',hearing&&!busy&&wakeOn&&!awake);say.placeholder=hearing&&!busy?(wakeOn&&!awake?'Say “'+wakeW+'”, then talk':'Listening… just talk'):'Say something'};
// Tries the microphone directly and says in plain words what stands in the way.
async function micCheck(){stopEars();mic.textContent='Checking…';note('Checking your microphone. Say something…');let m='',code='';const md=navigator.mediaDevices;
 if(!md||!md.getUserMedia){code='no-api';m='This app gives pages no microphone at all. Open this page at claude.ai in Chrome or Edge.'}
 else try{const s=await Promise.race([md.getUserMedia({audio:true}),wait(9000).then(()=>{throw{name:'no-answer',message:''}})]),x=new(window.AudioContext||window.webkitAudioContext)(),a=x.createAnalyser(),d=new Float32Array(1024),name=(s.getAudioTracks()[0]||{}).label||'your microphone';x.resume().catch(()=>{});x.createMediaStreamSource(s).connect(a);let top=0;for(let i=0;i<40;i++){await wait(100);a.getFloatTimeDomainData(d);for(const v of d)top=Math.max(top,Math.abs(v))}s.getTracks().forEach(q=>q.stop());x.close();
  if(top<.004){code='silent';m='The page is allowed to use “'+name+'”, but no sound is coming from it. Check that it isn’t muted and that it’s the microphone you mean.'}
  else{code='mic-ok';m='Your microphone works here (“'+name+'”). '+(SR||dict?'The part that turns speech into words is what’s failing in this browser. Chrome or Edge at claude.ai should work.':'This browser has nothing that turns speech into words. Chrome or Edge at claude.ai does.')}srBad=!SR;dictBad=false}
 catch(e){code=e.name;const s=/system/i.test(e.message);m=e.name=='no-answer'?'This app never answered when I asked for the microphone, so it can’t listen here. Open this page in Chrome or Edge itself, signed in to claude.ai.':e.name=='NotFoundError'?'No microphone was found on this device.':e.name=='NotReadableError'?'Another app is using the microphone. Close it and try again.':s?'Your computer or phone is blocking the microphone for this browser. Allow it in the device’s privacy settings, then reload.':'The microphone isn’t allowed for this page. If a question just appeared, choose Allow. Otherwise open the site settings beside the address, allow the microphone for claude.ai, and check this page’s own Permissions menu.'}
 showTalk();note(m+' [code: '+[code,SR?'sr':'no-sr',dict?'dict':'no-dict',...why].join(', ')+']')}
const BLOCK='I can’t hear you: the microphone is blocked. In your browser, open the site settings beside the address (claude.ai), allow the microphone, reload, then tap Talk. Also check this page’s own Permissions menu.';
const NONE='This app doesn’t let a page listen. Open this page at claude.ai in Chrome, Edge or Safari, tap Talk once, and I’ll hear you hands-free. You can still type here.';
// Heard words join whatever is already in the box, so corrections are never overwritten.
let prefix='',skip=0,seen=0,due=0,spoke=false;
const words=t=>{if(busy||performance.now()<deaf)return false;t=past(t.trim());if(t===null)return false;t=t.trim();if(!t)return false;clearTimeout(wakeT);say.value=(prefix.trim()+' '+t).trim();say.scrollLeft=say.scrollWidth;spoke=true;mode='listening';return true};
const disarm=()=>{clearInterval(hush);due=0;$('send').textContent='Send'};
// Sends by itself after a pause, counting down on the Send button. Touching the text starts the wait again.
const arm=ms=>{disarm();due=performance.now()+ms;const tick=()=>{if(busy||!say.value.trim()){disarm();return}const left=due-performance.now();if(left<=0){disarm();const t=say.value.trim();if(matchMedia('(pointer:coarse)').matches)say.blur();talk(t);return}$('send').textContent='Send '+Math.ceil(left/1000)};hush=setInterval(tick,100);tick()};
const PAUSE_=()=>document.body.classList.contains('bare')?1600:3000,EDIT=5000;
const editing=()=>{if(busy||!spoke)return;prefix=say.value;skip=seen;heard='';if(wakeOn&&!awake)awake=true;gate=false;if(say.value.trim())arm(EDIT);else{disarm();napSoon()}};
for(const k of['input','keydown','pointerdown','focus','select','compositionupdate'])say.addEventListener(k,()=>setTimeout(editing));
document.addEventListener('selectionchange',()=>{if(document.activeElement==say&&due&&(say.selectionStart!=say.value.length||say.selectionEnd!=say.selectionStart))editing()});
function listen(tap){talking=true;if(hearing||busy&&!tap){showTalk();return}if(!srBad)return hearSR(tap);if(dict&&!dictBad)return hearDict(tap);talking=false;showTalk();note(SR||dictBad?BLOCK:NONE,0,true)}
function hearSR(tap){if(rec){const q=rec;rec=null;try{q.abort()}catch{}}if(tap){opening=true;note('Opening the microphone. If you’re asked, choose Allow.')}
 // Some apps accept the request and then never answer it.
 const dead=()=>{if(rec!=r)return;if(!document.hasFocus()&&++late<8){watch=setTimeout(dead,1500);return}log_('sr:no-answer');rec=null;hearing=opening=false;srBad=true;try{r.abort()}catch{}if(dict&&!dictBad)hearDict(tap);else{talking=false;srBad=!SR;showTalk();micCheck()}};let late=0;clearTimeout(watch);watch=setTimeout(dead,3500);
 const r=rec=new SR;let err='',got=false,t0=performance.now();r.continuous=true;r.interimResults=true;r.lang=navigator.language||'en-US';heard='';gate=!awake;skip=seen=0;prefix=say.value;
 r.onstart=()=>{if(rec!=r)return;opening=false;hearing=micOK=true;if(!busy)lm();note('');try{localStorage.removeItem('asked')}catch{}showTalk();clearTimeout(watch);watch=setTimeout(()=>{if(rec!=r||got||busy)return;log_('quiet');if(dict&&!dictBad&&!micHeard){srBad=true;talking=false;rec=null;hearing=false;try{r.abort()}catch{}showTalk();note('Nothing is reaching me this way. Tap Talk again and I’ll try another.',0,true)}else if(!micHeard)note('I’m listening, but I haven’t heard any words yet.',0,true)},12000)};
 r.onresult=e=>{if(rec!=r)return;got=micHeard=true;quick=0;if(!busy&&!$('note').hidden)note('');let f='',q='';seen=e.results.length;for(let i=skip;i<e.results.length;i++){const x=e.results[i];if(x.isFinal)f+=x[0].transcript+' ';else q+=x[0].transcript}if(words(f+q)){if(q)arm(PAUSE_()+600);else{acts.push([T,[.8,x=>({drop:18*hump(x),br:.3*hump(x)})]]);arm(PAUSE_())}}else if(wakeOn&&!awake&&!q&&e.results.length-skip>2)skip=seen-1};
 r.onerror=e=>{err=e.error;if(err!='no-speech'&&err!='aborted')log_('sr:'+err)};
 r.onend=()=>{if(rec!=r)return;clearTimeout(watch);opening=false;rec=null;hearing=false;if(mode=='listening')mode='idle';
  if((err=='not-allowed'||err=='service-not-allowed')&&!tap){showTalk();note('Tap Talk or my face, and I’ll start listening.');return}
  if(err=='not-allowed'||err=='service-not-allowed'){srBad=true;talking=false;showTalk();if(dict&&!dictBad)note('Tap Talk once more and I’ll try another way of hearing you.',0,true);else{note(BLOCK,0,true);srBad=!SR}return}
  if(err=='audio-capture'){talking=false;showTalk();note('I can’t find a microphone. Plug one in or turn it on, then tap Talk.');return}
  quick=performance.now()-t0<1200?quick+1:0;if(err=='network'||err=='language-not-supported'||quick>5){srBad=true;quick=0;talking=false;if(dict&&!dictBad)note('Tap Talk once more and I’ll try another way of hearing you.',0,true);else{note('Your browser’s speech service isn’t answering.',0,true);srBad=!SR}showTalk();return}
  showTalk();if(talking&&!busy){prefix=say.value;skip=seen=0;if(spoke&&say.value.trim()&&!due)arm(PAUSE_());setTimeout(()=>{if(talking&&!busy&&!hearing)listen(false)},250)}};
 try{if(tap)localStorage.setItem('asked',Date.now());r.start()}catch(e){rec=null;srBad=true;if(dict)hearDict(tap);else{talking=false;note(BLOCK,0,true)}}showTalk()}
function hearDict(tap){heard='';prefix=say.value;hearing=false;opening=true;dictOn=false;let go;try{go=dict.start()}catch(e){go=Promise.reject(e||{code:'threw'})}hearing=true;opening=true;gate=!awake;lm();mic.textContent='Opening the mic…';note('Opening the microphone. If you’re asked, choose Allow.');
 clearTimeout(watch);let late=0;const dead=()=>{if(dictOn||!hearing||rec)return;if(!document.hasFocus()&&++late<8){watch=setTimeout(dead,1500);return}log_('dict:no-answer');dictBad=true;hearing=opening=talking=false;dict.stop().catch(()=>{});showTalk();micCheck()};watch=setTimeout(dead,6000);
 go.then(()=>{clearTimeout(watch);opening=false;dictOn=micOK=true;note('');showTalk()},e=>{const k=e&&e.code;log_('dict:'+k);clearTimeout(watch);opening=false;if(dictBad)return;hearing=false;if(mode=='listening')mode='idle';
  if(k=='no_gesture'){if(!hold){hold=true;try{localStorage.setItem('hold','1')}catch{}}note('Tap Talk or my face once more. After that I’ll keep listening.')}
  else if(k=='not_granted'){talking=false;srBad=!SR;note(BLOCK,0,true)}else if(k=='unavailable'){dictBad=true;talking=false;srBad=!SR;note(NONE,0,true)}
  else if(k=='dismissed'){talking=false;note('Tap Talk again and choose Allow, so I can hear you.')}else if(k!='stopped'){talking=false;note('The microphone is busy just now. Wait a moment, then tap Talk.')}showTalk()})}
const readyDict=d=>{dict=d;
 d.onPartial(({text})=>{if(!hearing||rec)return;if(text&&words(heard+' '+text))arm(PAUSE_()+600)});
 d.onFinal(({text})=>{if(!hearing||rec||busy||performance.now()<deaf)return;heard=(heard+text).trim();if(words(heard)){acts.push([T,[.8,x=>({drop:18*hump(x),br:.3*hump(x)})]]);arm(PAUSE_())}else if(wakeOn&&!awake)heard=heard.split(/\s+/).slice(-3).join(' ')});
 d.onState(({state,reason})=>{if(state!='idle'||!hearing||rec||reason=='stopped')return;hearing=false;sysVoice=false;if(mode=='listening')mode='idle';if(reason=='viewer_stopped')talking=false;else if(reason=='not_granted'){talking=false;note(BLOCK,0,true)}else if(talking)note('Tap my face or Talk to carry on.');showTalk()})};
// While I answer, don't listen to myself. A microphone that needs a tap each time is kept open and ignored instead.
const restEars=()=>{disarm();doze();heard='';if(rec){const r=rec;rec=null;hearing=false;try{r.abort()}catch{}}else if(hearing&&dict){if(hold)sysVoice=true;else{hearing=false;dict.stop().catch(()=>{})}}showTalk()};
const resumeEars=()=>{showTalk();if(!talking)return;if(rec){const q=rec;rec=null;hearing=false;try{q.abort()}catch{}}if(hearing){deaf=performance.now()+600;heard='';lm();showTalk();return}if(!micOK){note('Tap Talk or my face, and I’ll start listening.');return}setTimeout(()=>{if(talking&&!hearing&&!busy)listen(false)},280)};
const stopEars=()=>{clearTimeout(watch);doze();opening=false;talking=false;sysVoice=false;disarm();if(rec){const r=rec;rec=null;try{r.abort()}catch{}}else if(hearing&&dict)dict.stop().catch(()=>{});hearing=false;heard='';if(mode=='listening')mode='idle';note('');showTalk()};
// A tap always opens the microphone at once, even over my own greeting; browsers only allow it from a tap.
const hushMe=()=>{Kit.stop();if(tts)tts.stop().catch(()=>{});if(window.speechSynthesis)speechSynthesis.cancel()};
mic.onclick=()=>{if(talking&&(hearing||busy&&micOK)){stopEars();return}kept=null;if(!voiceSet)setVoice(true);if(busy)hushMe();if(srBad&&(!dict||dictBad))srBad=!SR;listen(true)};
vb.onclick=()=>{if(voice){setVoice(false);kept=null;return}setVoice(true);if(lastSaid&&!busy&&!hearing)kept=lastSaid;if(!talking&&!busy){if(srBad&&(!dict||dictBad)){release();return}kept=null;listen(true)}else release()};
// Saying yes to the microphone can reload the page: carry on from there.
try{const a=+localStorage.getItem('asked');localStorage.removeItem('asked');if(a&&Date.now()-a<90000){talking=true;note('Thanks. Now tap Talk and start talking.')}}catch{}
