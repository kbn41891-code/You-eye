# judge the new full-length people: whole body in frame, arms clear of the trunk, both legs apart. contact sheet + metrics
import sys,glob,cv2,json,numpy as np,mediapipe as mp,os
from mediapipe.tasks import python as T;from mediapipe.tasks.python import vision as Vn
S='/tmp/claude-0/s/203006417670/scratchpad/';D=sys.argv[1]
PO=Vn.PoseLandmarker.create_from_options(Vn.PoseLandmarkerOptions(base_options=T.BaseOptions(model_asset_path=S+'crew/stage/pose.task'),num_poses=2))
o={};cells=[]
for f in sorted(glob.glob(D+'/*.jpg')):
  im=cv2.imread(f);h,w=im.shape[:2];r=PO.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(im[:,:,::-1])));n=os.path.basename(f)[:-4];P=r.pose_landmarks
  if not P:o[n]=dict(ok=False);continue
  P=P[0];q=lambda i:np.array([P[i].x*w,P[i].y*h]);ang=lambda a,b:abs(np.degrees(np.arctan2(q(b)[0]-q(a)[0],q(b)[1]-q(a)[1])))
  ua=[ang(12,14),ang(11,13)];fa=[ang(14,16),ang(13,15)];sw=np.linalg.norm(q(11)-q(12));foot=max(P[31].y,P[32].y,P[29].y,P[30].y);head=P[0].y;gap=abs(q(27)[0]-q(28)[0])/sw;ht=(foot*h-(q(0)[1]-.45*sw))/sw
  ok=len(r.pose_landmarks)==1 and min(ua)>18 and max(ua)<75 and min(fa)>12 and foot<.985 and head>.05 and gap>.35;o[n]=dict(ok=bool(ok),ua=[round(x) for x in ua],fa=[round(x) for x in fa],foot=round(foot,2),gap=round(gap,2),ratio=round(ht,2))
  c=cv2.resize(im,(150,int(150*h/w)));cv2.putText(c,n+(' ok' if ok else ' NO'),(3,14),0,.42,(0,120,0) if ok else (0,0,255),1);cells.append(c)
H=max(c.shape[0] for c in cells);cells=[cv2.copyMakeBorder(c,0,H-c.shape[0],0,0,0) for c in cells];k=15
while len(cells)%k:cells.append(np.zeros_like(cells[0]))
cv2.imwrite(S+'pup/pick.png',np.vstack([np.hstack(cells[i:i+k]) for i in range(0,len(cells),k)]));json.dump(o,open(S+'pup/pick.json','w'))
print(sum(v['ok'] for v in o.values()),'of',len(o));print({k:v for k,v in o.items() if not v['ok']})
