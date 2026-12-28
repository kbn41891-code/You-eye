"""Where and when the hand is furthest out in a "press" clip.
hand.py [--side left|right|auto] clip.mp4 ...   prints one line per clip: x y t start how
hand.py --site <site folder> [--src <folder of raw clips id_press1.mp4>] [ext]   writes them into b/<id>/t.js as "h":[x,y,t,start]
x,y: fingertip, 0..1 of the picture (a packed clip's mask strip is left out). t: seconds. start: when the arm sets off. left = viewer's left."""
import sys,os,glob,json,cv2,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));_H=None;_P=None
def frames(f):
  v=cv2.VideoCapture(f);fps=v.get(5) or 16;F=[]
  while 1:
    ok,x=v.read()
    if not ok:break
    if x.shape[0]/x.shape[1]>1.6:x=x[:round(x.shape[1]*4/3)] # packed: picture only
    F.append(x)
  return F,fps
def models():
  global _H,_P
  if _H is None:
    from mediapipe.tasks import python as P;from mediapipe.tasks.python import vision as V
    o=lambda n:P.BaseOptions(model_asset_path=os.path.join(HERE,n))
    _H=V.HandLandmarker.create_from_options(V.HandLandmarkerOptions(base_options=o('hand.task'),num_hands=2,min_hand_detection_confidence=.3));_P=V.PoseLandmarker.create_from_options(V.PoseLandmarkerOptions(base_options=o('pose.task')))
  return _H,_P
def by_model(F,sign):
  """fingertip per frame (or None), from the hand finder, else the pose finder's index-finger point. Hand and pose are told apart by which side of the body the wrist belongs to."""
  import mediapipe as mp;H,P=models();C=by_change(F,sign);T=[];hits=0
  for f in F:
    im=mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB)));r=P.detect(im).pose_landmarks;p=None;o=C[len(T)]
    if r:
      q=r[0];w,i=(q[16],q[20]) if sign<0 else (q[15],q[19]) # their right wrist is on the viewer's left
      if max(getattr(i,'visibility',1) or 0,getattr(w,'visibility',1) or 0)>.3:
        p=[i.x,i.y];hits+=1;seen=0
        for h in H.detect(im).hand_landmarks:
          if np.hypot(h[0].x-w.x,h[0].y-w.y)<.10:p=[h[8].x,h[8].y];seen=1
        if not seen and o and 0<sign*(o[0]-p[0])<.14 and abs(o[1]-p[1])<.08:p=o # the pose point stops at the knuckle; the outline reaches the fingertip
    T.append(p)
  return T,hits/len(F)
def by_change(F,sign):
  """no body found (drawn clips): the outermost point, on one side, of what differs from the first frame"""
  h,w=F[0].shape[:2];T=[];b=cv2.GaussianBlur(F[0],(0,0),2).astype(int)
  for f in F:
    d=np.abs(cv2.GaussianBlur(f,(0,0),2).astype(int)-b).max(2)>28;n,l,s,_=cv2.connectedComponentsWithStats(d.astype('u1'));m=np.zeros((h,w),bool)
    for i in range(1,n):
      if s[i,4]>w*h*.0008:m|=l==i
    y,x=np.nonzero(m);k=(x<w*.45) if sign<0 else (x>w*.55);x,y=x[k],y[k]
    if len(x)<40:T.append(None);continue
    e=np.partition(sign*x,-20)[-20]*sign;j=np.abs(x-e)<w*.012;T.append([e/w,float(np.median(y[j]))/h])
  return T
def pick(T,fps,sign):
  ok=[i for i,p in enumerate(T) if p is not None]
  if len(ok)<4:return None
  n=len(T);X=np.stack([np.interp(range(n),ok,[T[i][c] for i in ok]) for c in(0,1)],1);k=min(5,n|1)
  Q=np.pad(X,((2,2),(0,0)),'edge');X=np.median(np.stack([Q[i:n+i] for i in range(5)]),0)
  rest=np.median(X[:3],0);out=sign*(X[:,0]-rest[0]);far=np.hypot(*(X-rest).T);lift=far/max(far.max(),1e-6)
  up=lift>.8 # raised; within that, the tap is where the finger is furthest out
  s=np.convolve(np.pad(sign*X[:,0],1,'edge'),[.25,.5,.25],'valid');i=int(np.argmax(np.where(up,s,-9)))
  a=i
  while a>0 and lift[a]>.08:a-=1
  return X[i],i/fps,max(0,a-1)/fps,far.max()
def find(f,side='left'):
  F,fps=frames(f);best=None
  for sg in {'left':[-1],'right':[1],'auto':[-1,1]}[side]:
    T,rate=by_model(F,sg);r=pick(T,fps,sg) if rate>.6 else None;how='body'
    if r is None or r[3]<.12:
      z=pick(by_change(F,sg),fps,sg)
      if z and z[0] is not None and (r is None or z[3]>r[3]*1.5):r,how=z,'change'
    if r and r[3]>=.15 and (best is None or r[3]>best[0][3]):best=(r,how)
  if not best:return None
  (p,t,a,far),how=best;return [round(float(np.clip(p[0],0,1)),3),round(float(np.clip(p[1],0,1)),3),round(t,2),round(a,2)],how
if __name__=='__main__':
  A=sys.argv[1:];side='left'
  if A[0]=='--side':side=A[1];A=A[2:]
  if A[0]=='--site':
    site=A[1];src=A[3] if '--src' in A else None
    for f in sorted(glob.glob(site+'/b/*/t.js')):
      id=os.path.basename(os.path.dirname(f));s=open(f).read();i=s.index(']=')+2;d=json.loads(s[i:].rstrip().rstrip(';'))
      for k in d:
        if k.startswith('press'):
          r=find(f'{src}/{id}_{k}.mp4' if src else f'{site}/b/{id}/{k}.mp4');print(id,k,r)
          if r:d[k]['h']=r[0]
      open(f,'w').write(s[:i]+json.dumps(d,separators=(',',':'))+';')
  else:
    for f in A:
      r=find(f,side);print(os.path.basename(f),*(r[0]+[r[1]] if r else ['no arm movement found']))
