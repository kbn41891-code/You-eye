# adds friends, rooms and the owner's own AI to an app page folder made by mkapp.py:  mksocial.py <page folder>
import sys,os,shutil
W=sys.argv[1];D=os.path.dirname(os.path.abspath(__file__))+'/'
for f in('minds.js','net.js','room.js','friends.js','social.css'):shutil.copy(D+f,W+'/'+f)
os.makedirs(W+'/place',exist_ok=True)
for f in os.listdir(D+'place') if os.path.isdir(D+'place') else []:shutil.copy(D+'place/'+f,W+'/place/'+f)
open(W+'/config.js','w').write('// The Friends server this app uses. Leave empty to let each person type it in.\nwindow.SERVER=%r;\n'%os.environ.get('SERVER',''))
def ed(p,*rs):
  s=open(W+'/'+p).read()
  for a,b in rs:
    assert s.count(a)==1,(p,s.count(a),a[:100]);s=s.replace(a,b)
  open(W+'/'+p,'w').write(s)
ed('index.html',
 ('<script src="app.js"></script>','<link rel="stylesheet" href="social.css"><script src="config.js"></script><script src="app.js"></script><script src="minds.js"></script><script src="net.js"></script><script src="room.js"></script><script src="friends.js"></script>'),
 ('text=text.trim();if(!text||busy)return;',"text=text.trim();if(text&&window.Room&&Room.now){say.value='';heard=prefix='';spoke=false;const k=APP.cmd(text);if(k&&k[0]!='ask')APP.press(k.join(' '));else Room.speak(text);return}if(!text||busy)return;"),
 ('\nif(window.TEST)window.T_={',"""
Object.assign(APPX,{tracks:trackOf,muted:()=>!voice,hush:()=>hushMe(),rest(on){if(on){hushMe();alive=false;if(bv&&bod)bv.pause()}else{alive=!!form;if(bv&&bod)bv.resume()}},
 avatar(){const w=who();if(bod)return{kind:'body',id:bod.id,sex:bod.sx,voice:voiceOf(),look:{w:bset.w,h:bset.h,col:bset.col}};if(!form)return{kind:'face',id:w.id,sex:w.sx,voice:voiceOf()};const{a,name,hello,...look}=form;for(const k in look)if(look[k]==null||typeof look[k]=='function')delete look[k];const o=CAST.find(q=>q.id==a);if(o&&o.of){look.col={...look.col,cloth:look.colour||(look.col||{}).cloth}}delete look.colour;delete look.dressed;return{kind:'face',id:o&&o.of||a,sex:w.sx,voice:voiceOf(),look}}});try{Social.start()}catch(e){console.log('friends',e.message)}
if(window.TEST)window.T_={"""))
ed('app.js',("let text=await APP.think(said);","let text=await APP.think(said);if(/Talk with Claude/.test(text)&&window.Mind&&(window.Brains?Brains.ready():Mind.ready()))try{const bn=window.APPX&&APPX.who&&APPX.who()||'',nm=bn||(JSON.parse(localStorage.getItem('avatar')||'{}').name)||'the avatar';text=await(window.Brains?Brains.ask:Mind.ask)((window.Brains?Brains.style()+'\\n\\n':'')+'You are face to face with your owner in a phone app that also plays their music. Your owner\\'s instructions for who you are:\\n'+(Mind.cfg.rules||'Be warm, curious and playful.')+'\\nKeep replies to one to three spoken sentences.',m.map(x=>({role:x.role,content:Mind.cfg.who=='claude'&&!bn?x.content:x.content.replace(/You are Claude/g,'You are '+nm)})),{name:bn})||'[[calm .4]] I’d rather not answer that one.'}catch(e){text='[[calm .4]] '+e.message}"),)
# a body can be drawn with nothing behind it, so several people can stand in one room
ed('body.js',("window.Body=(cv)=>{","window.Body=(cv,opt={})=>{"),
 ("if(cut>.5)c=me;","if(cut>.5){c=me;vec2 z=max(-u,u-1.);if(max(z.x,z.y)>0.||b.y<0.)a1=0.;a1=smoothstep(.06,.94,a1);}"),
 ("f('cut',0);gl.drawArrays","f('cut',opt.clear?1:0);if(opt.clear){gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT)}gl.drawArrays"))
