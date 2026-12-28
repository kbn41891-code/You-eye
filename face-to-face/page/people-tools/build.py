# how full each face is (jaw and cheek width against its length, compared with others of the same sex) -> build of the body
import json,re,glob,numpy as np
from light import people
C={}
for f in('people.js','people2.js'):
  for m in re.finditer(r'\{"id":"(\w+)".*?\}',open('site/'+f).read()):
    s=re.search(r'"sx":"(.)"',m[0]);C[m[1]]=s[1] if s else 'f'
R={}
for f in glob.glob('site/p/*.js'):
  for i,q in people(f):
    p=np.array(q['pts'],'f4').reshape(-1,3)/8;d=lambda a,b:np.linalg.norm(p[a]-p[b]);R[i]=(d(172,397)*.6+d(58,288)*.4+d(136,365)*.5)/d(10,152)
W={}
for s in 'fm':
  K=[i for i in R if C.get(i,'f')==s];v=np.array([R[i] for i in K]);z=(v-np.median(v))/(np.percentile(v,84)-np.percentile(v,16))*2
  for i,a in zip(K,z):W[i]=round(float(np.clip(a*.30,-.5,.85)),2)
t=re.sub(r'PEOPLE\.full=.*\n','',open('site/people2.js').read());open('site/people2.js','w').write(t+'PEOPLE.full='+json.dumps(W,separators=(',',':'))+';\n');v=np.array(list(W.values()));print(len(W),np.percentile(v,[2,16,50,84,98]),sorted(W,key=W.get)[-8:],sorted(W,key=W.get)[:6])
