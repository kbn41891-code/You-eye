s=open('page0.html').read()
def r(a,b,n=1):
  global s
  assert s.count(a)==n,(s.count(a),a[:80]);s=s.replace(a,b)
def cut(a,b,new):
  global s
  i=s.index(a);j=s.index(b,i);s=s[:i]+new+s[j:]
r('<script src="face.js">','<script src="lips.js"></script><script src="face.js">')
# ---- layout
r('<button type="button" id="mic" aria-pressed="false" hidden>Mic</button><button id="send" disabled>Send</button><button type="button" id="voice" aria-pressed="false" hidden>Voice off</button></form>','<button id="send" disabled>Send</button></form><div id="row"><button type="button" id="mic" aria-pressed="false">Talk</button><button type="button" id="voice" aria-pressed="false">Voice off</button><button type="button" id="other" hidden>New voice</button></div>')
r('<form id="f">','<p id="note" role="status" hidden></p><form id="f">')
r("#send{","#send{min-width:84px}#row{display:flex;gap:8px;margin-top:8px}#mic{flex:2}#voice,#other{flex:1}#mic[aria-pressed=true]{animation:hear 1.6s ease-in-out infinite}@keyframes hear{50%{box-shadow:0 0 0 7px rgba(216,80,60,.28)}}@media(prefers-reduced-motion:reduce){#mic[aria-pressed=true]{animation:none}}\n#note button{height:40px;font-size:15px;margin-left:4px}#note{margin:0 0 8px;font-size:16px;line-height:1.35;color:#ffe0b4}\n#log .lips{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px}#log .lips span{font-size:21px;line-height:1.4}#log .lips button{height:44px;font-size:16px}\n#voice[aria-pressed=true]{background:rgba(46,50,78,.74);border-color:#fbdcc8;color:#fbdcc8}\n#send{")
r("main,#log,form{transition","main,#log,form,#voice,#other{transition")
r("body.bare form{opacity:.38}body.bare form:hover,body.bare form:focus-within{opacity:1}","body.bare form{display:none}body.bare #voice,body.bare #other{opacity:.38}body.bare #row button:hover,body.bare #row button:focus-visible{opacity:1}body.bare #mic{background:rgba(14,18,34,.55)}body.bare #mic[aria-pressed=true]{background:#b8301f}")
r("form{gap:8px;flex-wrap:wrap}input{flex:1 0 70%}#mic{order:1;flex:1}#voice{order:2;flex:1}","#row button{padding:0 10px;font-size:16px;flex:1 1 auto}")
# ---- frame: the lips
cut(" if(speaking&&T<=quiet){if(T>nextBeak)","\n const go=(k,v,s)",""" const L=window.TEST&&window.VIS||lips.at(performance.now()/1000);if(speaking&&T<=quiet&&!still){g.drop+=9*Math.sin(T*2.3)*Math.sin(T*.9)*(.5+g.en);g.tilt+=.025*Math.sin(T*1.1)}
 talkA+=((L.on||speaking?1:0)-talkA)*(1-Math.exp(-dt*9));""")
r("let T=0,last=0,","const lips=new Lips.Track();let talkA=0,clear=1,T=0,last=0,")
r("go('open',Math.max(beak,g.mo*(speaking?.4:1)),24)","go('open',g.mo*(1-talkA),14)")
r("mc=cl((N('mc')-.10)*.95,-1.1,1.1)","mc=cl((N('mc')-.10)*.95,-1.1,1.1)*(1-talkA*(.38+.4*cl(L.o,0,1)))*(1-.8*L.m*talkA)")
r("open:Math.pow(open,1.1)*.78,pucker:cl(pk+(A.pk||0),0,1.2)*(1-.6*Math.max(0,mc)),press:cl(-ba*.7+(S.br<-.2?.2:0),0,1)*(1-cl(open*5,0,1)),","open:Math.pow(open,1.1)*.78*(1-L.m)+L.j*.80*clear,pucker:cl(L.o*clear+(A.pk||0),0,1.25)*(1-.4*Math.max(0,mc)),spread:cl(L.w*clear,0,1.2),up:L.u*clear,dn:L.d*clear,tuck:cl(L.f,0,1),tip:L.t,tongue:L.h,press:Math.max(cl(L.m,0,1)*.9,cl(-ba*.7+(S.br<-.2?.2:0),0,1)*(1-cl(open*5,0,1))*(1-talkA)),")
r("beak=0,nextBeak=0,asleep=true,pk=0,pkT=0;","asleep=true;")
# ---- people
r("return Math.abs(l(p.tn)-l(q.tn))<42}","return p.sx==q.sx&&Math.abs(l(p.tn)-l(q.tn))<42}")
r("async function embody(f){c.classList.remove('on');await wait(alive?1100:0);if(view)await view.set(f);","async function embody(f){c.classList.remove('on');lips.clear();const got=Promise.all([PEOPLE.load(f.a),f.b?PEOPLE.load(f.b).catch(()=>{f.b=null}):0]).catch(async()=>{f.b=null;f.a=CAST.find(q=>q.id!=f.a&&q.sx==CAST.find(o=>o.id==f.a).sx).id;await PEOPLE.load(f.a)});await wait(alive?1100:0);await got;if(view)await view.set(f);")
r("mains=deal.slice(0,5)","mains=deal.slice(0,8)");r("deal.slice(5).map(q=>q.id+': '+q.desc)","deal.slice(8).map(q=>q.id+': '+q.desc)")
# ---- mouthing silently
r("- If you want to look like someone else,","- You can mouth words silently for them to lip-read: [[mouth: the words]]. Your lips form them slowly with no sound, and the words stay hidden until they tap to see them. Use it when they ask you to mouth something, to talk without sound, or to play at lip-reading: put a short phrase in it and don't also say it aloud or give it away. If they guess, tell them honestly whether they got it.\n- If you want to look like someone else,")
r("You can't see or hear them; you receive their words as text.","You can't see them. You receive their words as text, sometimes transcribed from speech, so allow for misheard words.")
# ---- teller, voice, listening
cut("// Words arrive at the pace of speech","// A quick first reaction",open('talk.src.js').read())
cut("$('f').onsubmit=","say.oninput=","$('f').onsubmit=e=>{e.preventDefault();disarm();const t=say.value;heard='';if(busy||!t.trim())return;talk(t)};\n")
cut("// Voice is a conversation: it listens","if(window.claude&&claude.use){",open('ears.src.js').read())
i=s.index("if(window.claude&&claude.use){\n claude.use('tts')");j=s.index("// ---- Start:",i)
s=s[:i]+"""if(window.claude&&claude.use){
 ttsIn=claude.use('tts').then(t=>{if(!t)return;tts=t;showVoice();if(t.soundButton)t.soundButton($('snd')).then(o=>{$('snd').hidden=!o;if(o)t.onSound&&t.onSound(({on})=>{if(on&&kept)release()})}).catch(()=>{});
  t.onState(({state})=>{if(state=='speaking'){mode='speaking';quiet=Infinity}else if(state=='idle')quiet=T});t.onLine(({id})=>onLine&&onLine(id));if(t.onPosition)t.onPosition(e=>onPos&&onPos(e))}).catch(()=>{});
 claude.use('dictation').then(d=>{if(d)readyDict(d)}).catch(()=>{})}
showVoice();showTalk();

"""+s[j:]
r("lastSaid=text;kept=null;","lastSaid=text;kept=null;",0) if False else None
# talk(): stop listening while answering, carry on afterwards
r("async function talk(text,spoken){","async function talk(text){")
r("say.value='';if(tts)tts.stop();line(text,true);","say.value='';heard=prefix='';spoke=false;restEars();if(tts)tts.stop().catch(()=>{});if(window.speechSynthesis)speechSynthesis.cancel();lips.clear();line(text,true);")
r("aloud=voice&&tts,tell=aloud?null:teller(p)","loud=voice&&canSpeak(),tell=loud?null:teller(p)")
r("if(spoken&&convo&&voice&&dict)listen(false)}","resumeEars()}")
r("await express(hello,p);busy=false;$('send').disabled=false}","await express(hello,p);busy=false;$('send').disabled=false;resumeEars()}")
r("if(change){await wait(700);become(line(''));return}","if(change){await wait(700);become(line(''));return}")
r("await express(full,p,tell)","await express(full,p,tell);if(!p.textContent)p.remove()")
r("if(making)return;making=true;busy=true;","if(making)return;making=true;busy=true;restEars();")
r("say.onblur=()=>{if(mode=='listening'&&!hearing)mode='idle'}","say.onblur=()=>{if(mode=='listening'&&!hearing)mode='idle'}")
r("try{voice=localStorage.getItem('voice')=='1'}catch{}","let voiceSet=false;try{const v=localStorage.getItem('voice');voiceSet=v!==null;voice=v=='1'}catch{}")
r("const setVoice=v=>{voice=v;","const setVoice=v=>{voice=v;voiceSet=true;");r("if(!v&&tts)tts.stop()};","if(!v){if(tts)tts.stop().catch(()=>{});if(window.speechSynthesis)speechSynthesis.cancel()}};")
r("vb.setAttribute('aria-pressed',voice)};","vb.setAttribute('aria-pressed',voice);$('other').hidden=!(voice&&canSpeak())};")
r("window.T_={feel,embody,act,","window.T_={feel,embody,act,lips,mouthe,talk,")
r("full=full.replace(/\\[\\[\\s*become\\s*\\]\\]/ig,'').trim();","full=full.replace(/\\[\\[\\s*become\\s*\\]\\]/ig,'').trim();if(/\\[\\[\\s*new voice\\s*\\]\\]/i.test(full)){full=full.replace(/\\[\\[\\s*new voice\\s*\\]\\]/ig,'').trim();nextVoice()}")
r("- If you want to look like someone else,","- If they ask for a different voice, put [[new voice]] in your reply: you stay the same person and speak that reply in the next best matching voice.\n- If you want to look like someone else,")
# marks may hold a mouth: phrase
r("const bare=","const bare=") if s.count("const bare=")==1 else None
r('<script src="lips.js">','<script src="masks.js"></script><script src="thumbs.js"></script><script src="crops.js"></script><script src="voices.js"></script><script src="lips.js">')
r('<button type="button" id="again" hidden>Be someone else</button></div>','<button type="button" id="make" aria-pressed="false" hidden>Customize</button><button type="button" id="again" hidden>Be someone else</button></div><section id="panel" aria-label="Customize this person" hidden><div class="bar"><button type="button" id="pluck">Surprise me</button><button type="button" id="pdone">Done</button></div><div id="ptabs" class="bar"></div><div id="pbody"></div><div id="pfin" hidden></div></section>')
r("$('again').hidden=false","$('again').hidden=$('make').hidden=false",2)
r("\n:focus-visible{","""
#panel{position:absolute;z-index:3;inset:0 0 0 auto;width:min(420px,100%);background:#141a2c;border-left:1px solid #3a4160;padding:14px 16px;display:flex;flex-direction:column;gap:12px}
.bar{display:flex;gap:8px;align-items:center;overflow-x:auto;scrollbar-width:none;flex:none;padding:3px}.wrap{flex-wrap:wrap}#panel>.bar:first-child{justify-content:space-between}#pluck{background:#fbdcc8;color:#1b2036;border-color:#fbdcc8}
#pbody{overflow-y:auto;flex:1;display:flex;flex-direction:column;gap:12px;padding:2px 4px 20px;scrollbar-width:thin;scrollbar-color:#6d6480 transparent}#pbody>*{flex:none}#panel h3{font:500 18px/1.3 Newsreader,Georgia,serif;margin:8px 0 0}#panel .pill{height:44px;font-size:16px;padding:0 14px;flex:none}#panel .pill[aria-pressed=true]{background:#fbdcc8;color:#1b2036;border-color:#fbdcc8}.grow{flex:1!important;text-align:left}
.faces{display:grid;grid-template-columns:repeat(auto-fill,minmax(62px,1fr));gap:8px}#panel .face{height:auto;min-width:0;padding:0;border-radius:12px;overflow:hidden;border:2px solid transparent;aspect-ratio:1}.faces.eyes,.faces.brows,.faces.mouth{grid-template-columns:repeat(auto-fill,minmax(104px,1fr))}#panel .eyes .face,#panel .brows .face,#panel .mouth .face{aspect-ratio:2}#pbody p{margin:0;font-size:16px;color:#d6c8cf}.ghost{position:absolute;inset:0;width:100%;height:100%;transition:opacity 1.1s;pointer-events:none}.ghost.gone{opacity:0}body.making .ghost{display:none}.face img{width:100%;height:100%;object-fit:cover;display:block}#panel .face[aria-pressed=true]{border-color:#fbdcc8}
#pfin[hidden]{display:none}#mic.dozing[aria-pressed=true]{background:#2a2740;color:#f4e9e4;border-color:#fbdcc8;box-shadow:none;animation:none}#pfin{display:flex;gap:8px;align-items:center;border-top:1px solid #3a4160;padding-top:12px;flex:none}#pfin p{margin:0;flex:1;font-size:16px;color:#d6c8cf}#panel .go{background:#fbdcc8;color:#1b2036;border-color:#fbdcc8;margin-left:auto}.sl{display:grid;grid-template-columns:auto 1fr auto;column-gap:10px;align-items:center;font-size:15px}.sl b{grid-column:1/-1;font-weight:500;font-size:16px}.sl span{color:#c9bfc9;min-width:46px}.sl span:last-child{text-align:right}.sl input{height:36px;padding:0;border:0;background:none;accent-color:#fbdcc8;width:100%}
.sw{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.sw b{flex:0 0 100%;font-weight:500}#panel .dot{width:44px;min-width:44px;height:44px;padding:0;border:2px solid #4a5170}#panel .dot[aria-pressed=true]{border-color:#fff;box-shadow:0 0 0 3px #fbdcc8}.sw input{flex:none;width:52px;height:44px;padding:4px;border-radius:12px}
textarea{font:inherit;color:#fdf1e8;background:rgba(46,50,78,.74);border:1px solid #8f869e;border-radius:16px;padding:10px 16px;resize:vertical;width:100%}
#make[aria-pressed=true]{border-color:#fbdcc8;color:#fbdcc8}@media(min-width:821px){body.making #c,body.making main{right:min(420px,100%);width:auto}body.making #c{width:calc(100% - 420px)}body.making main{padding-inline:24px}body.making #top{right:436px}}
@media(max-width:820px){#panel{gap:8px;inset:40% 0 0;width:100%;border-left:0;border-top:1px solid #3a4160;border-radius:20px 20px 0 0;padding:10px 12px}body.making #c{height:41%}#pfin{padding-top:8px}#pfin .pill{padding:0 12px}#pbody{gap:8px;padding-bottom:8px}body.making main,body.making #top{display:none}}
:focus-visible{""")
r("#top button{height:44px}}","#top button{height:44px;font-size:15px;padding:0 11px}#top{gap:4px}}")
# more movement
r(",dance:[3.4,",""",
 'raise left brow':[1.6,x=>({brow1:-1*held(x),br:.3*held(x)})],'raise right brow':[1.6,x=>({brow1:held(x),br:.3*held(x)})],'wiggle brows':[1.5,x=>({br:1.0*Math.abs(wave(x,1.5))})],
 'small nod':[.8,x=>({drop:20*hump(x)})],'slow nod':[2.2,x=>({drop:44*hump(x),shut:.35*hump(x)})],'chin up':[1.4,x=>({drop:-40*held(x)})],'double take':[1.8,x=>({turn:x<.35?.5*hump(x/.35):0,ex:x<.35?.22*hump(x/.35):0,br:x>.35?1.1*held((x-.35)/.65):0,lid:x>.35?-.2*held((x-.35)/.65):0,zoom:x>.35?.05*held((x-.35)/.65):0})],
 'look around':[4,x=>({turn:.5*Math.sin(x*Math.PI*2)*held(x),ex:.24*Math.sin(x*Math.PI*2+.4)*held(x)})],'glance left':[1.3,x=>({ex:-.25*held(x),turn:-.12*held(x)})],'glance right':[1.3,x=>({ex:.25*held(x),turn:.12*held(x)})],'glance down':[1.4,x=>({ey:.20*held(x),lid:.34*held(x),drop:14*held(x)})],'side eye':[2,x=>({ex:.29*held(x),turn:-.22*held(x),lid:.25*held(x),mc:-.2*held(x)})],
 squint:[1.8,x=>({lid:.32*held(x),low:.55*held(x),ba:-.35*held(x)})],'widen eyes':[1.4,x=>({lid:-.28*held(x),br:.55*held(x)})],'slow blink':[1.3,x=>({shut:hump(x)})],'flutter lashes':[1.5,x=>({shut:.8*Math.abs(Math.sin(x*Math.PI*5))*held(x),tilt:-.08*held(x),mc:.3*held(x)})],
 'scrunch nose':[1.3,x=>({scr:held(x),low:.4*held(x)})],sneer:[1.8,x=>({scr:.8*held(x),sm:.8*held(x),ba:-.5*held(x)})],sniff:[.9,x=>({scr:.55*Math.abs(wave(x,1)),drop:-8*hump(x)})],
 'puff cheeks':[1.8,x=>({puffc:held(x),press:.7*held(x),lid:-.1*held(x)})],'blow out':[1.6,x=>({puffc:x<.45?held(x/.45):0,pk:x>.4?.8*held((x-.4)/.6):0,open:x>.45?.10*held((x-.45)/.55):0,drop:14*hump(x)})],'bite lip':[1.8,x=>({tuck:.95*held(x),mc:.18*held(x)})],'lick lips':[1.2,x=>({open:.10*held(x),tongue:held(x),tip:.5*held(x)})],'press lips':[1.5,x=>({press:held(x),mc:-.1*held(x)})],'clench jaw':[1.5,x=>({press:.6*held(x),jawx:.12*wave(x,2),ba:-.3*held(x)})],'jaw side to side':[1.8,x=>({jawx:wave(x,2),open:.12*held(x)})],
 chew:[2.6,x=>({jawx:.7*wave(x,4),open:.07*Math.abs(wave(x,4)),press:.4*held(x)})],whistle:[2.2,x=>({pk:1.1*held(x),open:.05*held(x),br:.3*held(x)})],grin:[2.4,x=>({mc:1.15*held(x),open:.10*held(x),low:.6*held(x),spread:.5*held(x)})],giggle:[1.8,x=>({open:.16*Math.abs(Math.sin(x*28))*held(x),mc:.85*held(x),low:.6*held(x),drop:9*Math.sin(x*28)*held(x),shrug:.25*Math.abs(Math.sin(x*28))*held(x)})],sob:[2.6,x=>({ba:1*held(x),mc:-.9*held(x),low:.5*held(x),lid:.3*held(x),drop:(24+8*Math.sin(x*30))*held(x),shrug:.3*Math.abs(Math.sin(x*15))*held(x)})],cringe:[1.8,x=>({spread:.9*held(x),mc:-.35*held(x),open:.05*held(x),ba:.4*held(x),low:.5*held(x),turn:.2*held(x),shrug:.4*held(x)})],
 shrug:[1.7,x=>({shrug:held(x),br:.7*held(x),mc:-.35*held(x),tilt:.12*held(x)})],'deep breath':[3.4,x=>({shrug:.45*hump(x),drop:-18*hump(x),shut:x>.45?.7*held((x-.45)/.55):0})],'lean in':[2.6,x=>({zoom:.16*held(x),drop:8*held(x),br:.2*held(x)})],'lean back':[2.4,x=>({zoom:-.025*held(x),drop:-20*held(x)})],sway:[3.4,x=>({tx:.11*wave(x,2),tilt:.09*wave(x,2)})],'head bang':[2.6,x=>({drop:62*Math.abs(wave(x,3)),shut:.5*held(x),mc:.3*held(x)})],'neck roll':[3.2,x=>({tilt:.30*Math.sin(x*Math.PI*2)*held(x),drop:34*(1-Math.cos(x*Math.PI*2))/2*held(x),shut:.8*held(x)})],startle:[1.1,x=>({br:1.1*held(x),lid:-.28*held(x),zoom:-.02*hump(x),shrug:.6*hump(x),open:.2*hump(x)})],groove:[4,x=>({tx:.10*wave(x,4),drop:22*Math.abs(wave(x,4)),shrug:.35*Math.abs(wave(x,4)),mc:.5*hump(x),tilt:.12*wave(x,2)})],dance:[3.4,""")
r("const mark=s=>{","const mark=s=>{const ch_=/change\\s*:(.*)$/i.exec(s);if(ch_)change_(ch_[1]);")
# timing taken from studies of people: blinks 17 a minute at rest and 26 when talking, quick to shut and slower to open; more eye contact when listening than when speaking
r("nextBlink=T+(r()<.15?.35:(2.2+r()*4)/(.6+g.en*.8))","nextBlink=T+(r()<.10?.38:(mode=='speaking'?2.3:mode=='thinking'?5:3.5)*(.4+1.35*r()))")
r("bl+=dt/.26;b=Math.sin(Math.min(bl,1)*Math.PI)**.8;","bl+=dt/.29;b=bl<.27?ease(bl/.27):bl<.38?1:1-ease((bl-.38)/.62);")
r("const hump=","const ease=x=>{x=cl(x,0,1);return x*x*(3-2*x)},hump=")
r(":r()<.7?[0,0]:[(r()-.5)*.13,(r()-.5)*.07];nextLook=T+(away?.8:1.3)+r()*2.2/(.6+g.en)}",":[0,0];const P=cl((mode=='speaking'?.62:.78)+(chr.gaze-.6)*.55,.2,.98),off=!away&&(look0^=1)&&r()<1.6*(1-P);if(off)look=[(r()<.5?-1:1)*(.07+.10*r()),r()<.6?.05+.06*r():-.06*r()];nextLook=T+(away?.8+r()*1.4:off?.5+r()*1.1:1.2+r()*2.6*P)}if(mode=='speaking'&&quiet-T<.7)look=[0,0];if(T>nextFix){fix=[(r()-.5)*.022,(r()-.5)*.016];nextFix=T+.25+r()*.9}if(chr.hab.length&&T>nextHab&&!making){if(!acts.length){const h=HABIT[chr.hab[r()*chr.hab.length|0]];act(h[1][r()*h[1].length|0]);nextHab=T+h[0]*(.55+.9*r())/Math.sqrt(chr.hab.length)}else nextHab=T+2}")
r("asleep=true;\nfunction frame","asleep=true,look0=0,fix=[0,0],nextFix=1,beat=0,browBeat=0,lastBeat=0;\nfunction frame")
r("const g={...feeling},r=Math.random;","const g={...feeling},r=Math.random;for(const k of K)if(k!='tear'&&k!='pup')g[k]=REST[k]+(g[k]-REST[k])*chr.expr;")
r("a=(sp?1:li?.8:.5)*(.55+g.en*.6)","a=(sp?1:li?.8:.5)*(.55+g.en*.6)*(.5+chr.rest)")
# head and brows land on the stressed sounds
r(" talkA+=((L.on||speaking?1:0)-talkA)",""" if(speaking&&!still){const n=performance.now()/1000;for(let i=lips.s.length;i--;){const q=lips.s[i];if(q.c<n)break;if(q.a==1&&q.c<n+.06&&q.c>lastBeat+.42&&V_.has(q.k)){lastBeat=q.c;if(r()<.62)beat=(.5+.7*r())*(.6+chr.expr*.4);if(r()<.30)browBeat=.6+.5*r();break}}}beat*=Math.exp(-dt*5.5);browBeat*=Math.exp(-dt*3.2);bB+=(beat-bB)*(1-Math.exp(-dt*20));bW+=(browBeat-bW)*(1-Math.exp(-dt*14));g.drop+=bB*24;g.br+=bW*.42;
 talkA+=((L.on||speaking?1:0)-talkA)""")
r("let breathe=0;requestAnimationFrame(frame);","let breathe=0,bB=0,bW=0;const V_=new Set('AA AE AH AO EH IH IY UW UH OW ER'.split(' '));requestAnimationFrame(frame);")
r("pup:2.6,puff:3,","pup:2.6,puff:3,mc:g.mc>S.mc?3.6:2.4,low:3.4,br:7,")
r("wob=still?0:1,","wob=still?0:.55+chr.rest*.9,")
r("gx=look[0]+g.gx,gy=look[1]+g.gy;","gx=look[0]+g.gx+fix[0],gy=look[1]+g.gy+fix[1];")
r("tip:L.t,tongue:L.h,press:Math.max(","brow1:(A.brow1||0)*(form.flip?-1:1),puffc:A.puffc||0,scr:A.scr||0,jawx:A.jawx||0,zoom:A.zoom||0,shrug:A.shrug||0,tx:(A.tx||0)*(form.flip?-1:1),tip:Math.max(L.t,A.tip||0),tongue:Math.max(L.h,A.tongue||0),press:Math.max(A.press||0,")
r("spread:cl(L.w*clear,0,1.2)","spread:cl(L.w*clear+(A.spread||0),0,1.2)");r("tuck:cl(L.f,0,1)","tuck:cl(L.f+(A.tuck||0),0,1)")
# the look
r("// ---- Conversation ----",open('look.src.js').read()+"// ---- Conversation ----")
r("if(m.role!='user')line(","if(m.role!='user')line(")
r("- If you want to look like someone else,","- You can change your own parts while they watch, whenever they ask (\"switch your nose\", \"give me curlier hair\", \"look older\") or when you feel like it: [[change: nose another]]. Parts: hair (brings its own clothes and place), face, eyes, brows, nose, mouth; after the part write 'another', or words for what to look for such as hair curly grey, hair long red, face older, or 'own' to go back. Also clothes with a colour (clothes blue), and shapes from -1 to 1: face fullness, face width, jaw, chin, nose width, nose length, lips, mouth width, eyes, eye spacing, brows (nose width .4). Several at once are separated by commas. Give only what changes, and put the mark where in your words it should happen.\n- If you want to look like someone else,")
r("Don't bring up your appearance unless they do.","Don't bring up your appearance unless they do.${charText()}")
r('"name": a short phrase for who you are now','"parts": an object giving some of "face", "eyes", "brows", "nose", "mouth" each the id of whoever it comes from; use it nearly always, choosing from the people it can blend with, so you become someone who isn\'t listed, "change": optional small shape changes from -1 to 1 such as "jaw .3, lips .2, clothes teal", "name": a short phrase for who you are now')
r("if(raw){been=","if(raw&&typeof w.change=='string'){const o=form,q=view;f.col={};f.sh={};f.parts=f.parts||{};form=f;change_.quiet=true;change_(w.change);change_.quiet=false;Object.assign(f,form);form=o}if(raw){been=")
r("if(tts)tts.stop().catch(()=>{});if(window.speechSynthesis)speechSynthesis.cancel();lips.clear();line(text,true);","hushMe();lips.clear();line(text,true);")
r("if(!v){if(tts)tts.stop().catch(()=>{});if(window.speechSynthesis)speechSynthesis.cancel()}","if(!v)hushMe()")
r("asleep=true;if(tts)tts.stop();","asleep=true;hushMe();")
r("window.T_={","window.T_={wear,chance,change_,panel,get form(){return form},set form(f){form=f},get chr(){return chr},ACT,view,")
r("Type or speak; ask it to wink, nod or laugh.","Mix and match face, hair, eyes, clothes, voice, attitude and mannerisms. Type or speak; ask it to wink, nod or laugh.")
r(" const N=(k,b=S[k])=>"," if(window.TEST&&window.POSE)Object.assign(A,ACT[POSE][1](window.AT||.42));\n const N=(k,b=S[k])=>")
r('"blend" mixes another person\'s features into the face, so you become someone new who is neither.','"parts" gives you other people\'s real features, so you become someone new.');r('"blend": id or null, "amount": 0.2 to 0.55, ','')
r("bb=ok(w.blend,can)?w.blend:raw&&w.blend===null||!can.length?null:can[0].id,f={a,b:bb,k:bb?cl(+w.amount||.2+rnd()*.35,.1,.55):0,","pts=(()=>{const o={},g=w.parts&&typeof w.parts=='object'?w.parts:null;if(!g)return deal_(a);for(const[k]of PART)if(k!='hair'&&g[k]&&g[k]!=a&&!WHOLE.has(a)&&!WHOLE.has(g[k])&&CAST.some(q=>q.id==g[k]&&q.sx==A.sx&&Math.abs(lumi(q)-lumi(A))<75))o[k]=g[k];return o})(),f={a,b:null,k:0,parts:pts,")
r("(form.b?', with features mixed in from '+CAST.find(q=>q.id==form.b).desc:'')","(Object.keys(form.parts||{}).length?', with '+Object.entries(form.parts).map(([k,v])=>k+' from '+(CAST.find(q=>q.id==v)||{}).desc).join('; '):'')")
r("if(view)await view.set(f);form=f;","if(view)await view.set(f);shownHead=f.a;form=f;")
r(" view.draw({t:T,"," view.draw(lastDraw={t:T,")
# whole people
r("// ---- Conversation ----",open('whole.src.js').read()+"// ---- Conversation ----")
r('<script src="voices.js">','<script src="bodies.js"></script><script src="body.js"></script><script src="voices.js">')
r('<canvas id="c" ','<canvas id="body" role="img" aria-label=""></canvas><canvas id="c" ')
r('<button type="button" id="again" hidden>','<button type="button" id="whole" hidden>Whole body</button><button type="button" id="again" hidden>')
r("#c{opacity:0;","#body{position:absolute;inset:0;width:100%;height:100%;opacity:0;pointer-events:none;transition:opacity .8s}#body.on{opacity:1}.faces.tall{grid-template-columns:repeat(auto-fill,minmax(76px,1fr))}#panel .tall .face{aspect-ratio:3/4}#c{opacity:0;")
r("body.making #c{height:41%}","body.making #c,body.making #body{height:41%}#top{max-width:100%;overflow-x:auto;scrollbar-width:none}#top button{flex:none}")
r("body.making #c{width:calc(100% - 420px)}","body.making #c,body.making #body{width:calc(100% - 420px)}")
r(" view.draw(lastDraw={t:T,"," (bod?bdraw:vdraw)({t:T,")
r("function frame(now){","const vdraw=q=>view.draw(lastDraw=q),bdraw=q=>bv.draw({...q,talk:talkA,foot:document.body.classList.contains('bare')||making||panelOpen?0:.24,zoom:bset.zoom,warm:0,li:0});\nfunction frame(now){")
r("const act=k=>{","const act=k=>{if(bmark(k))return true;")
r("const who=()=>","const who=()=>bod||")
r("$('again').hidden=$('make').hidden=false","$('again').hidden=$('make').hidden=false;showWhole()",2)
r("unless they do.${charText()}","unless they do.${charText()}${bodyText()}")
r("function change_(t){if(!form)return;","function change_(t){if(!form)return;if(bod&&!change_.quiet){const x=/(?:cloth(?:es)?|outfit)\\s*[:=]?\\s*([a-z ]+|#\\w+)/i.exec(t),h=x&&(x[1][0]=='#'?x[1]:NAMED[x[1].trim().toLowerCase().split(' ').pop()]);if(h){bset.col={cloth:h};bapply()}return}")
r("async function embody(f){","async function embody(f){if(bod)sitClose();")
r("const TABS={","const BODS=window.BODIES||[];const TABS={...(BODS.length?{Body:b=>bodyTab(b)}:{}),")
r("window.T_={wear,","window.T_={wear,stand,sitClose,bmove,get bod(){return bod},get bv(){return bv},bset,")
r('hidden>Be someone else</button>','hidden>Someone else</button>')
r("#top button{height:44px;font-size:15px;padding:0 11px}","#top button{height:44px;font-size:15px;padding:0 7px}")
r("const finBar=s=>{const b=$('pfin');b.textContent='';if(","const finBar=s=>{const b=$('pfin');b.textContent='';if(bod||tab=='Body'||")
r("$('again').onclick=()=>{if(!busy)become(","$('again').onclick=()=>{if(bod){if(busy)return note('One moment, I’m still talking.',2500);const o=BODS.filter(q=>q!=bod);if(o.length)stand(o[rnd()*o.length|0].id);return}if(!busy)become(")
# ---- Snap: change to look like a photo of you
r('<script src="people.js">','<link rel="stylesheet" href="snap/snap.css"><link rel="stylesheet" href="live/live.css"><link rel="stylesheet" href="body/whole.css"><link rel="stylesheet" href="home/house.css"><script src="people.js">')
r('<script src="face.js">','<script src="people2.js"></script><script src="face.js">')
r("text=text.trim();if(!text||busy)return;","text=text.trim();if(!text||busy)return;if(window.Snap&&Snap.said(text)){say.value='';heard=prefix='';spoke=false;restEars();Snap.open();return}if(window.House&&House.take(text)){say.value='';heard=prefix='';spoke=false;return}if(window.Act&&Act.take(text)){say.value='';heard=prefix='';spoke=false;return}")
r('const vdraw=q=>view.draw(lastDraw=q),bdraw=q=>bv.draw({...q,','const vdraw=q=>{lastDraw=window.LIVEQ?LIVEQ(q):q;if(window.Whole&&Whole.on){Whole.frame({...lastDraw,talk:talkA});return}view.draw(lastDraw)},bdraw=q=>bv.draw({...(window.LIVEQ?LIVEQ(q):q),')
r("\nif(window.TEST)window.T_={","""\nwindow.SNAPX={async say(q,t){if(busy)return;busy=true;hushMe();restEars();if(q)line(q,true);const p=line('');mode='idle';try{await express(t,p)}finally{busy=false;resumeEars()}},ACT,get MOVE(){return BODS.length||!window.Whole?MOVE:Whole.MOVE},FEEL,mark,form:()=>form,bodies:()=>BODS.length>0||!!window.Whole,note:t=>note(t,4000),live(on){if(on){hushMe();restEars()}},cast:CAST,fits:id=>fits(id,false),whole:id=>WHOLE.has(id),busy:()=>making||busy,camera:!!window.AND,async wear(f){if(bod){const q=CAST.find(q=>q.id==f.a),o=BODS.filter(b=>b.sx==q.sx).sort((x,y)=>Math.abs(x.age-q.age)-Math.abs(y.age-q.age))[0];if(o){bset.col={...f.col};if(o!=bod)await stand(o.id);bapply();return}}form={...form,col:f.col,sh:f.sh};await wear(f.a,f.parts)}};{for(const u of['snap/snap.js','small2.js','body/set.js','body/fig.js','body/dress.js','body/puppet.js','act/work.js','body/whole.js','body/duet.js','body/sex.js','body/wardrobe-menu.js','home/house.js','live/live.js','live/me.js']){const s=document.createElement('script');s.src=u;s.async=false;document.body.append(s)}}
if(window.TEST)window.T_={""")
r("const bmark=k=>{if(!BODS.length)return false;","const bmark=k=>{if(window.Whole&&!BODS.length){const w=Whole.mark(k);if(w!=null)return w}if(!BODS.length)return false;")
r("const showWhole=()=>{const b=$('whole');","const showWhole=()=>{if(window.Whole&&!BODS.length)return;const b=$('whole');")
r("const bodyText=()=>!BODS.length?'':","const bodyText=()=>!BODS.length?(window.Whole?Whole.text():''):")
r("const mark=s=>{","const mark=s=>{const ao=/^\\s*act out\\s*:\\s*(.+)$/i.exec(s);if(ao&&window.Whole&&window.Work){Whole.perform(ao[1]);return}")
open('site/index.html','w').write(s)
