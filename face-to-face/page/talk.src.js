// Words appear as the lips form them, and the face changes on the word where the feeling does.
const MOUTH=/^\s*mouth\s*:\s*/i,now_=()=>performance.now()/1000;
function teller(p){let src='',i=0,done=false,shown='',res,hold=0,held_=false;const end=new Promise(r=>res=r);
 const step=()=>{if(held_)return;const now=now_();
  while(i<src.length&&now>=hold-.05){if(src.startsWith('[[',i)){const e=src.indexOf(']]',i);if(e<0){if(!done)break;i=src.length;break}const m=src.slice(i+2,e);i=e+2;while(src[i]==' '&&(!shown||/\s$/.test(shown)))i++;if(MOUTH.test(m)){held_=true;mouthe(m.replace(MOUTH,'')).then(()=>{held_=false;hold=0;if(src.slice(i).replace(TAG,'').trim()||!done){if(!shown.trim())p.remove();p=line('');shown=''}});return}mark(m);if(shown)hold=Math.max(hold,now)+.12;continue}
   if(src[i]=='['&&i==src.length-1&&!done)break;const sp=/^\s+/.exec(src.slice(i));if(sp){shown+=sp[0];i+=sp[0].length;continue}
   let w=/^[^\s]+/.exec(src.slice(i))[0];const b=w.indexOf('[[');if(b>0)w=w.slice(0,b);if(!done&&i+w.length>=src.length)break;
   i+=w.length;shown+=w;hold=lips.word(w,Math.max(now+.03,hold),1.06)+Lips.PAUSE(w);mode='speaking';quiet=T+(hold-now)+.18;p.textContent=shown;log.scrollTop=log.scrollHeight}
  if(done&&i>=src.length&&now>=hold){p.textContent=shown.trim();if(!shown.trim()&&src.includes('[[')&&MOUTH.test(src.split('[[').pop()))p.remove();clearInterval(id);res()}};
 const id=setInterval(step,30);return{set:s=>{src=s},finish:s=>{src=s;done=true;return end}}}
// Mouth a phrase without sound, slowly enough to read, and keep the words hidden until asked for.
async function mouthe(t){t=t.trim().slice(0,300);if(!t)return;const d=document.createElement('div'),s=document.createElement('span'),a=document.createElement('button'),b=document.createElement('button');d.className='lips';s.textContent='(mouthing silently)';a.type=b.type='button';a.textContent='Watch again';b.textContent='Show the words';b.onclick=()=>{s.textContent=t;b.remove()};d.append(s,a,b);log.append(d);log.scrollTop=log.scrollHeight;
 const play=async()=>{lips.clear();clear=1.12;const at=now_()+.45,e=lips.text(t,at,1.75);mode='speaking';quiet=T+(e-at)+.7;look=[0,0];nextLook=quiet;await wait((e-at+.8)*1000);clear=1};
 a.onclick=()=>{if(!busy){busy=true;play().then(()=>{busy=false;mode='idle'})}};await play()}

let lastSaid=null,kept=null,touched=false,onLine=null,onPos=null,sysVoice=false;
// Which voice suits which face. The voices have no published gender, so a change you make is kept for every woman or every man.
const RANK={f:['airy','glassy','rounded','buttery'],m:['buttery','rounded','glassy','airy']};let vpick={},pace={};try{vpick=JSON.parse(localStorage.getItem('vpick')||'{}');pace=JSON.parse(localStorage.getItem('pace')||'{}')}catch{}
const who=()=>form&&CAST.find(q=>q.id==form.a)||CAST[0],voiceOf=()=>{const w=who(),p=vpick[w.sx];return p&&(p[1]!=':'||(p[0]=='k'?kitOK():sysAll().some(v=>'s:'+v.name==p)))?p:RANK[w.sx][[...w.id].reduce((a,c)=>a+c.charCodeAt(0),0)%2]},rateOf=()=>{const a=who().age;return(a>74?.90:a>60?.95:a<34?1.04:1)*(1+chr.vr*.25)};
const kitOK=()=>!(tts&&tts.off)&&!!window.Kit&&Kit.state!='bad'&&!!window.Worker&&!!window.WebAssembly&&!!(window.AudioContext||window.webkitAudioContext);
// Device voices for a woman or a man, best suited to this person's age and build first
const kitList=sx=>{if(!kitOK())return[];const w=who(),want=(sx=='f'?232:168)-(w.age-35)*(sx=='f'?.9:1.1)-((form&&form.sh||{}).weight||0)*18;return Kit.list.filter(v=>v.sx==sx).sort((a,b)=>Math.abs(a.hz-want)-Math.abs(b.hz-want)).map(v=>'k:'+v.name)};
const canSpeak=()=>!!tts&&!tts.off||hasSys()||kitOK();
const hasSys=()=>!(tts&&tts.off)&&!!window.speechSynthesis&&!!window.SpeechSynthesisUtterance;
const sents=t=>{const o=[];for(const x of t.match(/[^.!?…]+(?:[.!?…]+["'”’)]*|$)\s*/g)||[t]){if(o.length&&(o[o.length-1].length<14||x.trim().length<4))o[o.length-1]+=x;else o.push(x)}return o.map(x=>x.trim()).filter(Boolean)};
// Speaks a reply, forming each word on the lips in time with the sound. Throws if no sound could start.
async function aloud(text,p){const ls=parts(text),said=ls.filter(l=>l.text).flatMap(l=>sents(l.text).map((t,i)=>({text:t,mark:i?'':l.mark})));let shown=0;if(!said.length){ls.forEach(l=>mark(l.mark));return}
 const before=p?p.textContent:'',show=n=>{for(;shown<=n;shown++)if(said[shown].mark)mark(said[shown].mark);if(p){p.textContent=(before?before+' ':'')+said.slice(0,shown).map(l=>l.text).join(' ');log.scrollTop=log.scrollHeight}};
 if(voiceOf()[0]=='k'&&voiceOf()[1]==':'){let up=Kit.state=='on';if(!up){Kit.onPct=p=>note('Getting my voice ready… '+p+'%');note('Getting my voice ready…');try{await Kit.start();up=true;note('')}catch{note('That voice can’t run in this browser, so I’ll use another.',5000)}}
  if(up){const v=Kit.list.find(x=>'k:'+x.name==voiceOf()),pit=1+chr.vp*.14,rate=rateOf()/pit,s0=Kit.stops,mk=n=>said[n]?Kit.make(said[n].text.slice(0,420),v,rate).catch(()=>null):null;let next=mk(0),cut=false;
   for(let n=0;n<said.length;n++){const m=await next;if(Kit.stops!=s0||!voice){cut=true;break}if(!m){if(!shown)throw{code:'unavailable'};show(n);await wait(said[n].text.length*55);next=mk(n+1);continue}next=mk(n+1);
    const heard_=await Kit.play(m,pit,at=>{show(n);mode='speaking';lips.clear();lips.ipa(m.c,m.d,at+m.lead/pit,.025/pit);quiet=T+m.w.length/24000/pit+.4});if(!heard_&&!shown)throw{code:'unavailable'};if(Kit.stops!=s0){cut=true;break}}
   lips.stop(now_()+.05);if(cut&&voice&&!shown)throw{code:'stopped'};if(!ls[ls.length-1].text)mark(ls[ls.length-1].mark);if(p){p.textContent=(before?before+' ':'')+said.map(l=>l.text).join(' ');log.scrollTop=log.scrollHeight}quiet=T;return}}
 if(tts&&!tts.off&&!sysVoice&&voiceOf()[1]!=':'){const v=voiceOf(),rate=rateOf(),key=v+rate;let est=0,ms=0,base=0,cur=-1;const learn=()=>{if(cur>=0&&est>.5&&ms>400){const k=cl(ms/1000/est,.6,1.8);pace[key]=pace[key]?pace[key]*.6+k*.4:k;try{localStorage.setItem('pace',JSON.stringify(pace))}catch{}}};
  onLine=id=>{const n=+id;if(!said[n]||n<shown&&n<=cur)return;learn();cur=n;ms=0;show(n);lips.clear();base=now_()+.05;const k=pace[key]||1.08/rate,w=said[n].text.split(/\s+/).pop();est=(lips.text(said[n].text,base,k)-base)/k-Lips.PAUSE(w)};
  onPos=e=>{if(+e.id!=cur)return;ms=e.ms;const d=now_()+.02-e.ms/1000-base;if(Math.abs(d)>.045&&e.ms>0){lips.shift(d*.7);base+=d*.7}};
  try{await tts.speak(said.map((l,n)=>({text:l.text.slice(0,1900),id:String(n),voice:v,rate})),{voice:v,rate});learn()}catch(e){if(e&&e.code=='not_granted'){tts.off=true;note('Speaking aloud is turned off for this page. You can turn it back on in its Permissions menu.')}if(!shown)throw e}finally{onLine=onPos=null;lips.stop(now_()+.05)}}
 else for(let n=0;n<said.length;n++){const ok=await utter(said[n].text,()=>show(n));if(!ok){if(!shown)throw{code:'unavailable'};break}if(!voice)break}
 if(!ls[ls.length-1].text)mark(ls[ls.length-1].mark);if(p){p.textContent=(before?before+' ':'')+said.map(l=>l.text).join(' ');log.scrollTop=log.scrollHeight}quiet=T}
// The browser's own voice, for places where Claude's voices aren't offered or can't run beside the microphone.
const FEM=/female|\b(woman|samantha|victoria|karen|moira|tessa|fiona|serena|kate|susan|allison|ava|zoe|nicky|joelle|noelle|zira|jenny|aria|michelle|sonia|libby|hazel|heera|catherine|linda|emma|amber|nancy|jane|sara|natasha|clara|neerja|emily|molly|leah|luna|rosa|yan|asilia|imani|ezinne|heather|veena|isha|stephanie|martha|matilda|kathy|shelley|sandy|flo|grandma)\b|google us english/i,MAS=/\bmale\b|\b(man|daniel|alex|tom|aaron|arthur|gordon|rishi|oliver|nathan|evan|lee|jamie|david|mark|guy|ryan|george|james|christopher|eric|roger|steffan|brian|andrew|thomas|william|liam|prabhat|connor|mitchell|wayne|luke|sam|abeo|elimu|chilemba|richard|sean|ravi|fred|ralph|reed|rocko|eddy|grandpa)\b/i,
 ODD=/albert|bad news|good news|bahh|bells|boing|bubbles|cellos|wobble|jester|organ|superstar|trinoids|whisper|zarvox|junior|deranged|hysterical|princess|\bana\b|maisie|child|kid/i,STIFF=/eddy|\bflo\b|grandma|grandpa|\breed\b|rocko|sandy|shelley|\bfred\b|ralph|kathy|espeak|compact/i;
const nameOf=v=>v.name.replace(/^(Microsoft|Google)\s+/,'').replace(/\s*(Online)?\s*\((Natural|Enhanced|Premium)\).*$/i,'').replace(/\s+-\s+English.*$/i,''),sexOf=v=>FEM.test(v.name)?'f':MAS.test(v.name)?'m':'';
const good=v=>(/natural|premium|neural/i.test(v.name)?3:/enhanced|google|siri/i.test(v.name)?2:STIFF.test(v.name)?0:1)+(/^en[-_](us|gb)/i.test(v.lang)?.5:0);
// Every English voice this browser offers that suits a woman or a man, most natural first
const sysAll=()=>{try{return hasSys()?[...speechSynthesis.getVoices()].filter(v=>/^en/i.test(v.lang)&&!ODD.test(v.name)):[]}catch{return[]}},sysList=sx=>sysAll().filter(v=>sexOf(v)==sx).sort((a,b)=>good(b)-good(a)).map(v=>'s:'+v.name).filter((v,i,a)=>a.indexOf(v)==i);
if(window.speechSynthesis&&speechSynthesis.addEventListener)speechSynthesis.addEventListener('voiceschanged',()=>showVoice());
const sysPick=()=>{const w=who(),L=sysList(w.sx),p=voiceOf(),n=p[1]==':'&&p[0]=='s'?p:L[0],v=n?sysAll().find(v=>'s:'+v.name==n):null;return{v:v||null,sure:!!v}};
const utter=(t,begin)=>new Promise(res=>{const u=new SpeechSynthesisUtterance(t),{v,sure}=sysPick();if(v){u.voice=v;u.lang=v.lang}u.rate=rateOf();u.pitch=(sure?1:who().sx=='f'?1.35:.75)*(1+chr.vp*.25);let on=false,over=false;const fin=ok=>{if(over)return;over=true;clearTimeout(g);lips.stop(now_()+.05);res(ok)};const g=setTimeout(()=>{if(!on){speechSynthesis.cancel();fin(false)}},2500);
 u.onstart=()=>{on=true;begin();mode='speaking';quiet=Infinity;lips.clear();lips.text(t,now_()+.05,1.05/u.rate)};u.onboundary=e=>{if(e.name&&e.name!='word')return;lips.cut(now_());lips.text(t.slice(e.charIndex),now_()+.01,1.05/u.rate)};u.onend=()=>fin(on);u.onerror=()=>fin(on);speechSynthesis.speak(u)});
// A reply can hold speech and silent mouthing in turn.
const chunks=s=>{const o=[];let i=0;for(const m of s.matchAll(/\[\[\s*mouth\s*:\s*([^\]]*)\]\]/gi)){if(s.slice(i,m.index).trim())o.push({say:s.slice(i,m.index)});o.push({lips:m[1]});i=m.index+m[0].length}if(s.slice(i).trim()||!o.length)o.push({say:s.slice(i)});return o};
// Claude's voices can take a while to load; wait for them a little before settling for another.
let ttsIn=null;const ttsLoad=()=>tts?Promise.resolve():Promise.race([ttsIn||Promise.resolve(),wait(6000)]),active=()=>touched;
async function express(text,p,tell){lastSaid=text;kept=null;
 if(voice&&!active()){kept=text;showVoice();await(tell||teller(p)).finish(text);felt=T;if(touched&&kept){busy=false;release()}return}
 if(voice)await ttsLoad();
 if(voice&&canSpeak()){let failed=false;for(const c of chunks(text)){if(c.lips){await mouthe(c.lips);p=null;continue}if(!p)p=bare(c.say).trim()?line(''):null;if(!bare(c.say).trim()){parts(c.say).forEach(l=>mark(l.mark));continue}
   let ok=false;for(let n=0;n<6;n++)try{await aloud(c.say,p);ok=true;break}catch(e){const k=e&&e.code;if(k=='busy'&&n<5){await wait(350);continue}if(k=='stopped'){p.textContent=bare(c.say).trim();ok=true;break}if(k=='no_gesture')kept=text;break}
   if(!ok){showVoice();await teller(p).finish(c.say)}}showVoice();felt=T;return}
 if(voice)kept=text;showVoice();await(tell||teller(p)).finish(text);felt=T}
// Browsers keep a page silent until it's touched, so a greeting waits for the first tap or key press.
const release=async()=>{if(!kept||!voice||busy)return;const t=kept.replace(/\[\[\s*mouth\s*:[^\]]*\]\]/gi,'');kept=null;showVoice();busy=true;restEars();await ttsLoad();if(canSpeak())for(let i=0;i<4;i++)try{await aloud(t,null);break}catch(e){if(!e||e.code!='no_gesture'&&e.code!='busy')break;await wait(300);if(!voice)break}busy=false;$('send').disabled=false;resumeEars()};
addEventListener('click',e=>{touched=true;if(voice&&voiceOf()[0]=='k'&&voiceOf()[1]==':')Kit.wake();if(e.target.closest&&e.target.closest('#panel'))return;if(e.target.closest&&e.target.closest('button,input,.lips'))return;if(busy)hushMe();if(talking&&!hearing&&!(busy&&micOK)){kept=null;listen(true);return}if(busy)return;if(kept)release()},true);addEventListener('keydown',e=>{touched=true;if(!hearing&&e.target!=say)release()},true);
// Next voice for the same person: closest matches first, and none comes back until all have been heard.
let tried={id:'',v:[]};
const suited=()=>{const w=who(),R=tts&&!tts.off?RANK[w.sx]:[];return[...R.slice(0,2),...kitList(w.sx),...sysList(w.sx),...R.slice(2)]},called=v=>v[0]=='k'&&v[1]==':'?v.slice(2):v[1]==':'?nameOf({name:v.slice(2)}):v[0].toUpperCase()+v.slice(1);
const nextVoice=()=>{const w=who(),L=suited(),cur=voiceOf();if(tried.id!=w.id)tried={id:w.id,v:[]};if(!tried.v.includes(cur))tried.v.push(cur);let v=L.find(x=>!tried.v.includes(x));if(!v){tried.v=[cur];v=L.find(x=>x!=cur)||cur}if(!tried.v.includes(v))tried.v.push(v);vpick[w.sx]=v;try{localStorage.setItem('vpick',JSON.stringify(vpick))}catch{}return called(v)+' ('+tried.v.length+' of '+Math.max(L.length,tried.v.length)+')'};
$('other').onclick=()=>{const n=nextVoice();Kit.wake();if(panelOpen)fill();if(busy){note('Voice: '+n+', from my next reply.',4000);return}note('Voice: '+n,4000);kept='How does this voice sound on me?';release()};
