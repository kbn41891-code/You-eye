# puts the 3D room (gamedev's finished page) into an app page folder made by mkapp.py and mksocial.py:  mkplay.py <page folder> [game.html]
import sys,os,re,shutil
W=sys.argv[1];D=os.path.dirname(os.path.abspath(__file__))+'/';G=sys.argv[2] if len(sys.argv)>2 else D+'../../gamedev/out/starter/page/game.html'
os.makedirs(W+'/play',exist_ok=True);shutil.copy(G,W+'/play/index.html');shutil.copy(D+'play.js',W+'/play.js')
g=open(D+'../../gamedev/web/shop.js').read();a=g.index('// ---- runs inside the web page');b=g.index('/** Round where the picture is wide');page=g[a:b].replace('export ','')
page+='\n'+open(D+'page.js').read();t=open(D+'web.js').read();assert t.count('/*PAGE*/')==1 and t.count("/*GRAB*/''")==1;import json;open(W+'/web.js','w').write(t.replace('/*PAGE*/',page).replace("/*GRAB*/''",json.dumps(open(D+'../android/grab.js').read())))
v=re.search(r'versionName="([^"]+)"',open(D+'../android/AndroidManifest.xml').read()).group(1);open(W+'/menu.js','w').write(open(D+'menu.js').read().replace('/*VER*/',v))
s=open(W+'/index.html').read()
def r(a,b):
  global s;assert s.count(a)==1,(s.count(a),a[:90]);s=s.replace(a,b)
r("if(window.House&&House.take(text))","if(window.Brains){Brains.heard(text);if(/^\\s*(open |show )?(the )?brains?( settings)?\\s*$/i.test(text)){Brains.open();say.value='';heard=prefix='';spoke=false;return}}if(window.Play&&Play.take(text)){say.value='';heard=prefix='';spoke=false;return}if(window.House&&House.take(text))")
r("Object.assign(APPX,{tracks:trackOf,","Object.assign(APPX,{ears:on=>on?resumeEars():restEars(),who:()=>keep&&keep.n||'',tracks:trackOf,")
r("'home/house.js',","'home/house.js','play.js','web.js','things.js','tv.js','brains.js','menu.js',")
r("'Listening… just talk'):'Say something'","'Listening… just talk'):window.Web&&Web.on?'Tell me what to do here':'Say something'")
shutil.copy(D+'brains.js',W+'/brains.js');shutil.copy(D+'things.js',W+'/things.js');shutil.copy(D+'couch.webp',W+'/couch.webp');q=open(D+'tv.js').read();assert q.count('/*TVPAGE*/')==1;open(W+'/tv.js','w').write(q.replace('/*TVPAGE*/',open(D+'tvpage.js').read()));open(W+'/index.html','w').write(s)
