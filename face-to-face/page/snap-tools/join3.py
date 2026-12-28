# put the new people into the page: names, small pictures, measures
import json,glob,re,numpy as np
S='/tmp/claude-0/s/203006417670/scratchpad/';X=[m for f in sorted(glob.glob(S+'human/more/x?.json')) for m in json.load(open(f))];C={};[C.update(json.load(open(f))) for f in glob.glob(S+'snap/c3_*.json')]
def lab(c):
  v=np.array(c)/255;v=np.where(v>.04045,((v+.055)/1.055)**2.4,v/12.92);x,y,z=(np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]])@v)/[.9505,1,1.089];f=lambda t:t**(1/3) if t>.008856 else 7.787*t+16/116
  return 116*f(y)-16,500*(f(x)-f(y)),200*(f(y)-f(z))
SK=['','fair','light olive','light brown','brown','deep brown']
def hair(c,vol,long):
  if not c or vol<.06:return 'a shaved head'
  L,a,b=lab(c);ch=np.hypot(a,b);n='black' if L<20 else 'grey' if ch<9 and L<62 else 'white' if ch<11 else 'red' if a>17 and L<60 else 'blonde' if L>52 else 'dark brown' if L<33 else 'brown'
  return ('long ' if long>.2 else 'short ' if long<.04 else 'medium-length ')+n+' hair'
def cloth(c):
  if not c:return ''
  L,a,b=lab(c);ch=np.hypot(a,b);h=np.degrees(np.arctan2(b,a))%360
  n=('black' if L<18 else 'dark grey' if L<40 else 'grey' if L<72 else 'white') if ch<10 else 'red' if h<38 or h>345 else ('brown' if L<50 else 'orange') if h<68 else ('olive' if L<50 else 'yellow') if h<105 else 'green' if h<185 else 'teal' if h<225 else 'blue' if h<295 else 'purple' if h<325 else 'pink'
  return ', '+n+' top'
M0=None
cast=[];th={};cr={};M=json.load(open(S+'snap/cast.json'));M={k:{**C[k],'t':v['t']} for k,v in M.items() if '_' not in k}
for v in M.values():v.pop('tone',None)
for m in X:
  q=C.get(m['id'])
  if not isinstance(q,dict):print('no measure',m['id'],q);continue
  q.pop('tone',None);q['t']=m['t'];M[m['id']]=q;bd=m['sx']=='m' and q.get('beard',0)>19
  d=f"{'an' if str(m['age'])[0]=='8' else 'a'} {m['age']} year old {'woman' if m['sx']=='f' else 'man'} with {SK[m['t']]} skin, {hair(q['hair'],q['vol'],q['long'])}{' and a beard' if bd else ''}{cloth(q['cloth'])}"
  cast.append(dict(id=m['id'],tn=m['tn'],desc=d,sx=m['sx'],age=m['age']));th[m['id']]=m['th'];cr[m['id']]=m['cr']
json.dump(M,open(S+'snap/cast.json','w'),separators=(',',':'));J=lambda o:json.dumps(o,separators=(',',':'))
open(S+'human/site/people2.js','w').write('// More people, all generated: none is a real person. Same source and licence as people.js\nPEOPLE.cast.push(...'+J(cast)+');\n')
open(S+'human/site/small2.js','w').write('// Small pictures of the people in people2.js, for choosing\nObject.assign(THUMBS,'+J(th)+');Object.assign(CROPS,'+J(cr)+');\n')
import os;print(len(cast),len(M),[os.path.getsize(S+'human/site/'+f) for f in('people2.js','small2.js')]);[print(c['id'],c['desc']) for c in cast[::33]]
b=sorted((C[m['id']]['beard'],m['id']) for m in X if m['sx']=='m' and isinstance(C.get(m['id']),dict));print(b[::9])
