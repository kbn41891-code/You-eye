# mkset.py: chosen cut-outs (pup/full) -> site/body/b + body/set.js, plus each face's skin tone 1..5 so the body matches
import json,sys,shutil,os,re,cv2,numpy as np,glob
S='/tmp/claude-0/s/203006417670/scratchpad/';B=S+'human/site/body/'
C=json.load(open(S+'human/site/snap/cast.json'));T={k:x['t'] for k,x in C.items()}
print('faces per tone',np.bincount(list(T.values()))[1:])
if len(sys.argv)>1:
  D=json.load(open(sys.argv[1]+'/d.json'));o={}
  shutil.rmtree(B+'b',ignore_errors=True);os.makedirs(B+'b')
  for n,d in D.items():
    m=re.match(r'([fm])(\d)_(slim|avg|big)_(\d+)',n);t=int(m[2]);b=m[3];s=int(m[4]);age=[27,38,52][((t-1)+len(b)+s)%3]
    for e in('.jpg','m.webp','c.webp'):shutil.copy(f'{sys.argv[1]}/{n}{e}',B+'b/')
    o[n]=dict(w=d['w'],h=d['h'],P=d['P'],t=t,sx=m[1],b=b,age=age,n=n,c=1,hv=d['hv'],col=[int(v) for v in cv2.imread(f'{sys.argv[1]}/{n}.jpg')[int(d['P'][11][1]*.55+d['P'][23][1]*.45)][int((d['P'][11][0]+d['P'][12][0])/2)-15:][:30].mean(0)[::-1]])
  open(B+'set.js','w').write('window.BODYSET='+json.dumps(o,separators=(',',':'))+';window.TONES='+json.dumps(T,separators=(',',':'))+';\n');print(len(o),'bodies',sum(os.path.getsize(f) for f in glob.glob(B+'b/*'))//1024,'kB')
