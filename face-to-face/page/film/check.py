#!/usr/bin/env python
"""Score whole-body clips and make contact sheets.
  python check.py <clips dir> [stills dir] [-o out dir] [-j 2] [--fresh]
Clips <person>_<movement>[_take].mp4 (searched recursively), stills <person>_<seed>.jpg (default: the clips dir).
Writes out/scores.json, out/<person>.jpg (all movements, worst first) and out/pages/<person>_NN.jpg (same, two movements a page).
Already measured clips are reused unless changed; the limits in LIM are re-applied every run, so they can be tuned cheaply.
Models: YuNet (MIT) + SFace (Apache-2.0) from OpenCV; MediaPipe face/pose/hand landmarkers (Apache-2.0)."""
import os,sys,json,glob,time,argparse
os.environ.setdefault('OPENCV_LOG_LEVEL','ERROR');os.environ.setdefault('GLOG_minloglevel','2');os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','3')
import cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor,as_completed
from multiprocessing import get_context
HERE=os.path.dirname(os.path.abspath(__file__));MOD=HERE+'/models/';FACE=HERE+'/../../human/face.task'
VER=5 # raise when a measurement changes, so old results are redone
QUIET={'idle','idle2','listen'};CLOSED=QUIET|{'talk','talk2'}
TURNS={'spin'};COVERS={'palm','spin'}
# movements where the person's own right hand / both hands must come up (wrist rise, in torso lengths above its start)
RISE={'wave':('r',.5),'point':('r',.4),'thumbs':('r',.35),'think':('r',.6),'heart':('r',.35),'press1':('r',.7),'press2':('r',.4),'press3':('r',.1),'swipe':('r',.35),'palm':('r',.7),
 'talk':('b',.12),'clap':('b',.3),'arms':('b',.25),'dance2':('b',.8),'stretch':('b',1.),'jump':('b',.6)}
# name:(look limit, fail limit, bad direction, what it means). None = that level is never given
LIM={
'loop_mean':(3.5,7,'>','first/last/still differ overall'),
'loop_spot':(28,55,'>','first/last/still differ in one place'),
'cut':(3,5,'>','sudden jump between two frames'),
'identity':(.65,.45,'<','face stops looking like the first frame'),
'still_identity':(.6,.4,'<','face differs from the still'),
'colour':(3.5,7,'>','background colour/brightness drifts'),
'skin':(9,18,'>','face colour drifts'),
'exposure':(.07,.16,'>','wall brightens, dims or tints'),
'flicker':(1.5,3.5,'>','brightness flickers'),
'moved':(.03,.012,'<','barely moves'),
'restless':(.18,.4,'>','moves too much for a quiet clip'),
'frozen_s':(.7,1.5,'>','picture stands still (seconds)'),
'no_face':(.05,.2,'>','face not found'),
'head_out':(.02,.15,'>','head cut off by the frame'),
'hand_out':(.05,None,'>','hand leaves the frame'),
'extra_hand':(.12,None,'>','more than two hands seen'),
'extra_person':(.15,None,'>','second body seen'),
'mouth_open':(.12,.35,'>','lips part though they should stay closed'),
'mouth_move':(.012,.03,'>','lips move though they should stay still'),
'action':(1,None,'<','expected hand did not rise enough'),
}
def read(p):
  v=cv2.VideoCapture(p);F=[]
  while 1:
    ok,f=v.read()
    if not ok:break
    F.append(f)
  fps=v.get(5) or 16;v.release();return F,fps
_m={}
def models():
  if _m:return _m
  cv2.setNumThreads(1)
  import mediapipe as mp
  from mediapipe.tasks import python as P;from mediapipe.tasks.python import vision as V
  B=lambda f:P.BaseOptions(model_asset_path=f)
  _m.update(mp=mp,V=V,B=B,det=cv2.FaceDetectorYN.create(MOD+'yunet.onnx','',(480,640),.6),rec=cv2.FaceRecognizerSF.create(MOD+'sface.onnx',''),
    lips=V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=B(FACE))),
    hand=V.HandLandmarker.create_from_options(V.HandLandmarkerOptions(base_options=B(MOD+'hand.task'),num_hands=4,min_hand_detection_confidence=.6,min_hand_presence_confidence=.6)))
  return _m
def img(m,bgr):return m['mp'].Image(image_format=m['mp'].ImageFormat.SRGB,data=np.ascontiguousarray(bgr[...,::-1]))
def face(m,f):
  h,w=f.shape[:2];m['det'].setInputSize((w,h));d=m['det'].detect(f)[1]
  return None if d is None or not len(d) else max(d,key=lambda x:x[2]*x[3])
def ident(m,f,d):e=m['rec'].feature(m['rec'].alignCrop(f,d))[0].copy();return e/np.linalg.norm(e)
def turned(d):
  a,b,n=d[4:6],d[6:8],d[8:10];return abs(n[0]-(a[0]+b[0])/2)>.28*max(np.hypot(*(a-b)),1)
def mouth(m,f,d):
  h,w=f.shape[:2];x,y,bw,bh=d[:4];s=max(bw,bh)*.8;cx,cy=x+bw/2,y+bh/2;c=f[int(max(0,cy-s)):int(min(h,cy+s)),int(max(0,cx-s)):int(min(w,cx+s))]
  if min(c.shape[:2])<16:return None
  k=384/max(c.shape[:2]);r=m['lips'].detect(img(m,cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)))
  if not r.face_landmarks:return None
  q=np.array([[p.x*c.shape[1],p.y*c.shape[0]] for p in r.face_landmarks[0]]);D=lambda a,b:float(np.hypot(*(q[a]-q[b])));H=D(10,152)
  return D(13,14)/H,D(61,291)/H
def small(f):return cv2.GaussianBlur(cv2.resize(f,(240,320),interpolation=cv2.INTER_AREA),(0,0),1.5).astype('f4')
def apart(a,b):
  d=np.abs(a-b).mean(2);return float(d.mean()),float(cv2.blur(d,(16,16)).max())
def count_hands(m,f):
  h,w=f.shape[:2];s=int(w*2/3);H=[]
  for y in np.linspace(0,h-s,3).astype(int):
    for x in(0,w-s):
      t=f[y:y+s,x:x+s];r=m['hand'].detect(img(m,t))
      for l in r.hand_landmarks:
        p=np.array([[q.x*s+x,q.y*s+y] for q in l]);c=p.mean(0);z=np.ptp(p,0).max()
        if z<12 or z>.3*h:continue
        if all(np.hypot(*(c-c2))>.7*max(z,z2) for c2,z2 in H):H.append((c,z))
  return H
def measure(a):
  p,stills,strip=a;t0=time.time();m=models();name=os.path.basename(p)[:-4];q=name.split('_');who,mv=q[0],q[1] if len(q)>1 else '?'
  F,fps=read(p);n=len(F);R={'person':who,'movement':mv,'frames':n};M={}
  if n<10:return dict(R,metrics={},notes=['unreadable or too short'])
  h,w=F[0].shape[:2];R['size']=[w,h];R['fps']=fps;N=[];G=[small(f) for f in F]
  # loop
  c=[apart(G[0],G[-1])];st=None
  if stills:
    I=[(s,cv2.imread(s)) for s in stills];I=[(s,cv2.resize(i,(w,h),interpolation=cv2.INTER_AREA)) for s,i in I if i is not None]
    if I:
      s,st=min(I,key=lambda i:apart(small(i[1]),G[0])[0]);g=small(st);R['still']=os.path.basename(s);c+=[apart(g,G[0]),apart(g,G[-1])]
  if st is None:N.append('no still found: loop checked first against last only')
  M['loop_mean'],M['loop_spot']=max(x[0] for x in c),max(x[1] for x in c);R['loop_pairs']=[[round(v,2) for v in x] for x in c]
  # frame to frame
  d=np.array([np.abs(b-a).mean() for a,b in zip(G,G[1:])])
  z=[(d[i]/max(np.median(np.r_[d[max(0,i-4):i],d[i+1:i+5]]),1.2),i) for i in range(len(d))];M['cut'],i=max(z);M['cut']=float(M['cut']);R['cut_frame']=int(i)+1
  run=best=0
  for x in d:run=run+1 if x<.06 else 0;best=max(best,run)
  M['frozen_s']=best/fps
  away=np.array([(np.abs(g-G[0]).mean(2)>18).mean() for g in G]);M['restless' if mv in QUIET else 'moved']=float(away.max())
  # colour: the two side strips of wall, median so an arm passing through does not count
  k=w//14;L=[cv2.cvtColor((np.hstack([f[:int(h*.6),:k],f[:int(h*.6),-k:]])).astype('f4')/255,cv2.COLOR_BGR2LAB) for f in F]
  C=np.array([np.median((l-L[0]).reshape(-1,3),0) for l in L]);sm=np.array([np.median(C[max(0,i-2):i+3],0) for i in range(n)]);M['colour']=float(np.linalg.norm(sm,axis=1).max())
  # the same wall strips as a ratio, so dimming also shows on a dark wall
  X=np.array([np.median(np.hstack([f[:int(h*.6),:k],f[:int(h*.6),-k:]]).reshape(-1,3).astype('f4'),0)+3 for f in F]);X=np.log(X/X[0]);X=np.array([np.median(X[max(0,i-2):i+3],0) for i in range(n)]);M['exposure']=float(np.abs(X).max())
  Y=np.array([np.median(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)[::3,::3].astype('f4')-cv2.cvtColor(F[i-1],cv2.COLOR_BGR2GRAY)[::3,::3]) if i else 0 for i,f in enumerate(F)]);W=np.r_[0,np.diff(C[:,0])*2.55]
  def flick(x):return float(max(min(abs(x[i]),abs(x[i+1])) if x[i]*x[i+1]<0 else 0 for i in range(1,n-1)))  # up then straight back down
  M['flicker']=max(flick(W),flick(Y))
  # face
  idx=list(range(0,n,2));idx+=[n-1] if idx[-1]!=n-1 else [];D={i:face(m,F[i]) for i in idx};miss=[i for i in idx if D[i] is None]
  if mv not in COVERS:M['no_face']=len(miss)/len(idx)
  elif len(miss)>.8*len(idx):M['no_face']=1.
  if D[0] is not None:
    front=[i for i in idx if D[i] is not None and not turned(D[i])];E={i:ident(m,F[i],D[i]) for i in front};e0=E.get(0,ident(m,F[0],D[0]));s=sorted((float(e0@e),i) for i,e in E.items())
    if s:M['identity']=float(np.mean([x[0] for x in s[:3]]));R['identity_worst_frame']=s[0][1]
    if st is not None and (ds:=face(m,st)) is not None:M['still_identity']=float(ident(m,st,ds)@e0)
    def skin(i):
      x,y,bw,bh=D[i][:4];c=F[i][int(max(0,y+bh*.35)):int(y+bh*.75),int(max(0,x+bw*.2)):int(x+bw*.8)];return np.median(cv2.cvtColor(c.astype('f4')/255,cv2.COLOR_BGR2LAB).reshape(-1,3),0)
    if mv not in COVERS and len(front)>4:
      K=np.array([skin(i) for i in front]);K=np.array([np.median(K[max(0,i-1):i+2],0) for i in range(len(K))]);M['skin']=float(np.linalg.norm(K-K[0],axis=1).max())
    M['head_out']=float(np.mean([D[i][1]-.18*D[i][3]<0 or D[i][0]<0 or D[i][0]+D[i][2]>w for i in idx if D[i] is not None]))
    if mv in CLOSED:
      O=[x for i in front if (x:=mouth(m,F[i],D[i]))]
      if len(O)>4:O=np.array(O);M['mouth_open']=float((O[:,0]>.03).mean());M['mouth_move']=float(max(np.std(O[:,0]),np.std(O[:,1])*.6));R['mouth_gap_max']=round(float(O[:,0].max()),4)
      else:N.append('mouth could not be measured')
  else:N.append('no face in the first frame')
  # body. a fresh tracker for each clip
  V=m['V'];B={}
  with V.PoseLandmarker.create_from_options(V.PoseLandmarkerOptions(base_options=m['B'](MOD+'pose.task'),running_mode=V.RunningMode.VIDEO,num_poses=2)) as T:
    two=0
    for i in idx:
      r=T.detect_for_video(img(m,F[i]),int(i*1000/fps)).pose_landmarks
      if r:
        A=[np.array([[l.x*w,l.y*h,l.visibility] for l in b]) for b in r];A.sort(key=lambda b:-np.ptp(b[:,1]));B[i]=A[0]
        if len(A)>1 and abs(A[1][[11,12],0].mean()-A[0][[11,12],0].mean())>.12*w:two+=1
  M['extra_person']=two/len(idx);R['body_seen']=round(len(B)/len(idx),2);out={}
  if len(B)>4:
    for s,wr,ix in(('r',16,20),('l',15,19)):
      # only trust a hand that the model could clearly see at some point
      vis=[b[wr,2] for b in B.values()];x=[(b[ix,0]<2 or b[ix,0]>w-2 or b[ix,1]<2 or b[ix,1]>h-2) for b in B.values()]
      if np.max(vis)>.6:out[s]=float(np.mean(x))
    if out:M['hand_out']=max(out.values());R['hand_out']={k:round(v,2) for k,v in out.items()}
    else:N.append('arms not visible: hand-leaving check skipped')
    if mv in RISE and out:
      side,need=RISE[mv];b0=B[min(B)];tl=max(1,abs(b0[[23,24],1].mean()-b0[[11,12],1].mean()));up={s:max((b0[wr,1]-b0[[11,12],1].mean()-(b[wr,1]-b[[11,12],1].mean()))/tl for b in B.values()) for s,wr in(('r',16),('l',15))}
      R['hand_rise']={k:round(float(v),2) for k,v in up.items()};M['action']=float((up['r'] if side=='r' else min(up.values()))/need)
  else:N.append('body not found: reach and hand-leaving checks skipped')
  J=[i for i in range(0,n,max(1,n//13))];H=[]
  for i in J:
    f=B[min(B,key=lambda q:abs(q-i))] if B else None;feet=None if f is None else f[27:33][f[27:33,2]>.5][:,:2]  # bare feet can look like hands
    H.append(sum(feet is None or not len(feet) or np.hypot(*(feet-c).T).min()>.06*h for c,_ in count_hands(m,F[i])))
  M['extra_hand']=float(np.mean([x>2 for x in H]));R['hands_counted']=[int(x) for x in H]
  # strip: ten frames, then face, right hand and left hand close up
  sel=np.linspace(0,n-1,10).round().astype(int);tw=198;th=round(tw*h/w);rows=[[],[],[],[]]
  sw=np.median([np.hypot(*(b[11,:2]-b[12,:2])) for b in B.values()]) if B else w*.3;side=int(np.clip(sw*.75,70,200))
  def crop(f,c,s):
    if c is None or not np.isfinite(c).all():return np.full((tw,tw,3),40,'u1')
    f=cv2.copyMakeBorder(f,s,s,s,s,cv2.BORDER_CONSTANT,value=(40,40,40));x,y=(np.clip(c,0,[w,h])+s-s/2).astype(int);return cv2.resize(f[y:y+s,x:x+s],(tw,tw),interpolation=cv2.INTER_CUBIC)
  for i in sel:
    f=F[i];j=min(idx,key=lambda k:abs(k-i));dd=D[j];b=B.get(j);t=cv2.resize(f,(tw,th),interpolation=cv2.INTER_AREA);cv2.putText(t,str(i),(4,14),0,.45,(255,255,255),1,cv2.LINE_AA);rows[0].append(t)
    rows[1].append(crop(f,None if dd is None else dd[:2]+dd[2:4]/2,int(max(40,dd[3]*1.4)) if dd is not None else 80))
    for r,q in((2,(16,18,20)),(3,(15,17,19))):rows[r].append(crop(f,None if b is None else b[list(q),:2].mean(0),side))
  cv2.imwrite(strip,np.vstack([np.hstack(r) for r in rows]),[1,92])
  return dict(R,metrics={k:round(float(v),4) for k,v in M.items()},notes=N,seconds=round(time.time()-t0,1))
def judge(r):
  bad={};pts=0
  for k,v in r['metrics'].items():
    lo,hi,s,why=LIM[k];o=(lambda a,b:a>b) if s=='>' else (lambda a,b:a<b)
    if hi is not None and o(v,hi):bad[k]='fail'
    elif o(v,lo):bad[k]='look'
    x=(v/lo if s=='>' else lo/max(v,lo/5));pts+=min(x,5)**2
  if not r['metrics'] or 'no face in the first frame' in r['notes']:bad['unusable']='fail'
  r['flags']=bad;r['verdict']='fail' if 'fail' in bad.values() else 'look' if bad else 'pass';r['badness']=round(pts/max(1,len(r['metrics'])),2)
  r['why']=[f"{LIM[k][3] if k in LIM else 'clip unusable'} ({k} {r['metrics'].get(k,'')})" for k in sorted(bad,key=lambda k:bad[k])]
RANK={'fail':0,'look':1,'pass':2};COL={'fail':(60,60,230),'look':(40,170,240),'pass':(90,180,70)}
def pin(n):
  def busy():return {int(l.split()[0][3:]):sum(map(int,l.split()[1:4])) for l in open('/proc/stat') if l[:3]=='cpu' and l[3].isdigit()}
  try:
    a=busy();time.sleep(.5);b=busy();os.sched_setaffinity(0,sorted(os.sched_getaffinity(0),key=lambda c:b[c]-a[c])[:n])
  except Exception:pass
def hush():
  # the models print hundreds of harmless warning lines
  os.dup2(os.open(os.devnull,os.O_WRONLY),2)
def main():
  A=argparse.ArgumentParser();A.add_argument('clips');A.add_argument('stills',nargs='?');A.add_argument('-o');A.add_argument('-j',type=int,default=2);A.add_argument('--fresh',action='store_true');a=A.parse_args()
  root=os.path.abspath(a.clips);sd=os.path.abspath(a.stills or a.clips);out=os.path.abspath(a.o or HERE+'/out/'+os.path.basename(root));os.makedirs(out+'/strips',exist_ok=True);os.makedirs(out+'/pages',exist_ok=True)
  C=sorted(p for p in glob.glob(root+'/**/*.mp4',recursive=True) if '_' in os.path.basename(p) and not p.startswith(out+'/'))
  if not C:sys.exit('no <person>_<movement>.mp4 clips in '+root)
  js=out+'/scores.json';old={}
  if os.path.exists(js) and not a.fresh:old={r['clip']:r for r in json.load(open(js))['clips']}
  J=[];R=[]
  for p in C:
    k=os.path.relpath(p,root);who=os.path.basename(p).split('_')[0];st=sorted(glob.glob(f'{sd}/{who}_*.jpg')+glob.glob(f'{sd}/{who}.jpg'));strip=f"{out}/strips/{k[:-4].replace('/','__')}.jpg"
    key=[VER,os.path.getmtime(p),os.path.getsize(p),[[os.path.basename(s),os.path.getmtime(s)] for s in st]]
    if k in old and old[k].get('key')==key and os.path.exists(strip):R.append(old[k])
    else:J.append((k,key,(p,st,strip)))
  t0=time.time();pin(a.j)
  if J:
    with ProcessPoolExecutor(a.j,mp_context=get_context('spawn'),initializer=hush) as X:
      fu={X.submit(measure,j[2]):j for j in J}
      for i,f in enumerate(as_completed(fu)):
        k,key,arg=fu[f]
        try:r=f.result()
        except Exception as e:r=dict(person=os.path.basename(k).split('_')[0],movement=(os.path.basename(k)[:-4].split('_')+['?'])[1],metrics={},notes=['could not be checked: '+repr(e)[:200]])
        R.append(dict(clip=k,key=key,**r));print(f"{i+1}/{len(J)} {k} {r.get('seconds')}s",file=sys.stderr,flush=True)
  for r in R:judge(r)
  used={}
  for r in R:
    r['notes']=[x for x in r['notes'] if not x.startswith('this person')]
    if r.get('still'):used.setdefault(r['person'],set()).add(r['still'])
  for r in R:
    if len(used.get(r['person'],()))>1:r['notes'].append('this person has clips from different stills ('+r.get('still','?')+' here): they will not chain')
  R.sort(key=lambda r:(RANK[r['verdict']],-r['badness']));best={}
  for r in sorted(R,key=lambda r:(-RANK[r['verdict']],r['badness'])):
    if r['verdict']!='fail':best.setdefault(r['person'],{}).setdefault(r['movement'],r['clip'])
  json.dump(dict(limits={k:dict(look=v[0],fail=v[1],bad_if=v[2],meaning=v[3]) for k,v in LIM.items()},count={v:sum(r['verdict']==v for r in R) for v in RANK},best=best,clips=R),open(js,'w'),indent=1)
  P={}
  for r in R:P.setdefault(r['person'],[]).append(r)
  for who,rs in P.items():
    T=[]
    for g in glob.glob(f'{out}/pages/{who}_*.jpg'):os.remove(g)
    for r in rs:
      s=cv2.imread(f"{out}/strips/{r['clip'][:-4].replace('/','__')}.jpg");s=np.full((60,1980,3),40,'u1') if s is None else s;b=np.full((52,s.shape[1],3),25,'u1');cv2.rectangle(b,(0,0),(14,52),COL[r['verdict']],-1)
      cv2.putText(b,f"{r['clip'][:-4]}  {r['verdict'].upper()}  badness {r['badness']}   rows: frame, face, their right hand, their left hand",(24,20),0,.55,(255,255,255),1,cv2.LINE_AA);cv2.putText(b,('; '.join(r['why']+r['notes']) or 'nothing flagged - still check fingers')[:210],(24,42),0,.45,(200,200,200),1,cv2.LINE_AA);T.append(np.vstack([b,s]))
    W=max(t.shape[1] for t in T);T=[cv2.copyMakeBorder(t,0,0,0,W-t.shape[1],cv2.BORDER_CONSTANT) for t in T];full=np.vstack(T);k=min(1,65000/full.shape[0]);cv2.imwrite(f'{out}/{who}.jpg',full if k==1 else cv2.resize(full,None,fx=k,fy=k),[1,85])
    for i in range(0,len(T),2):cv2.imwrite(f'{out}/pages/{who}_{i//2+1:02d}.jpg',np.vstack(T[i:i+2]),[1,88])
  for r in R:print(f"{r['verdict']:4} {r['badness']:6} {r['clip']:28} {'; '.join(r['why']+r['notes'])}")
  print(f"{len(R)} clips, {len(J)} measured in {time.time()-t0:.0f}s -> {js}")
if __name__=='__main__':main()
