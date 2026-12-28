# picture of a standing person on a plain wall -> cut-out, part masks and joints. prep.py out_dir name=file ...
import sys,json,cv2,numpy as np,mediapipe as mp,os
from mediapipe.tasks import python as T;from mediapipe.tasks.python import vision as Vn
S='/tmp/claude-0/s/203006417670/scratchpad/';o=sys.argv[1];os.makedirs(o,exist_ok=True)
PO=Vn.PoseLandmarker.create_from_options(Vn.PoseLandmarkerOptions(base_options=T.BaseOptions(model_asset_path=S+'crew/stage/pose.task')))
SG=Vn.ImageSegmenter.create_from_options(Vn.ImageSegmenterOptions(base_options=T.BaseOptions(model_asset_path=S+'human/site/snap/seg.tflite'),output_confidence_masks=True,output_category_mask=False))
im_=lambda a:mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(a[:,:,::-1]))
def guided(I,p,r,e):
  b=lambda x:cv2.boxFilter(x,-1,(r,r));mI,mp_=b(I),b(p);a=(b(I*p)-mI*mp_)/(b(I*I)-mI*mI+e);return np.clip(b(a)*I+b(mp_-a*mI),0,1)
def planes(im):
  h,w=im.shape[:2];acc=np.zeros((h,w,6),np.float32);n=np.zeros((h,w,1),np.float32);s=w
  for(y,k)in[(int(y),s)for y in np.linspace(0,h-s,4)]+[(0,None)]:
    if k is None:
      q=max(h,w);c=np.full((q,q,3),190,np.uint8);x0=(q-w)//2;c[:h,x0:x0+w]=im;m=SG.segment(im_(c)).confidence_masks;f=np.dstack([cv2.resize(z.numpy_view().squeeze(),(q,q)) for z in m])[:h,x0:x0+w];acc+=f*.35;n+=.35
    else:
      c=im[y:y+k];f=np.dstack([cv2.resize(z.numpy_view().squeeze(),(w,k)) for z in SG.segment(im_(c)).confidence_masks]);acc[y:y+k]+=f;n[y:y+k]+=1
  return acc/n
D={}
for a in sys.argv[2:]:
  n,f=a.split('=');im=cv2.imread(f);r=PO.detect(im_(im))
  if not r.pose_landmarks:print(n,'nobody');continue
  P=r.pose_landmarks[0];h,w=im.shape[:2];sc=1100/h if h>1100 else 1;im=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA);h,w=im.shape[:2];F=planes(im);g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
  al=1-F[:,:,0]
  # the wall is plain: what differs from the wall next to it belongs to the person
  L=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32);out=(cv2.dilate((al>.25).astype(np.uint8),np.ones((25,25)))==0).astype(np.float32);k=(0,0);wl=cv2.GaussianBlur(L*out[...,None],k,60)/(cv2.GaussianBlur(out,k,60)[...,None]+1e-4);d=np.linalg.norm((L-wl)*[.6,1.3,1.3],axis=2);near=cv2.dilate((al>.5).astype(np.uint8),np.ones((13,13)));sure=cv2.erode((al>.8).astype(np.uint8),np.ones((9,9)));al2=np.where(sure>0,1,np.clip((d-7)/16,0,1)*near);al=np.maximum(np.minimum(al,1)*.35+al2*.65,sure);al=guided(g,al.astype(np.float32),9,1e-4);al=np.clip((al-.18)/.64,0,1)
  # one person: drop loose bits
  c,lb,st,_=cv2.connectedComponentsWithStats((al>.4).astype(np.uint8));al*=cv2.dilate((lb==1+np.argmax(st[1:,4])).astype(np.uint8),np.ones((7,7)))
  sk=guided(g,(F[:,:,2]+F[:,:,3]),9,4e-4);cl=guided(g,np.clip(F[:,:,4]+F[:,:,5],0,1),9,4e-4);t=sk+cl+1e-3;sk,cl=sk/t,cl/t
  ys,xs=np.where(al>.3);y0,y1=max(0,ys.min()-8),min(h,ys.max()+9);x0,x1=max(0,xs.min()-8),min(w,xs.max()+9)
  # colour of the person carried just past the edge, so no wall shows around them
  inn=(al>.93).astype(np.float32);q=cv2.GaussianBlur(im.astype(np.float32)*inn[...,None],k,4)/(cv2.GaussianBlur(inn,k,4)[...,None]+1e-3);far=cv2.GaussianBlur(im.astype(np.float32)*inn[...,None],k,30)/(cv2.GaussianBlur(inn,k,30)[...,None]+1e-3);ok=np.clip(cv2.GaussianBlur(inn,k,4)*8,0,1)[...,None];q=q*ok+far*(1-ok);e=np.clip((al-.6)/.35,0,1)[...,None];im=(im*e+q*(1-e)).clip(0,255).astype(np.uint8)
  m=np.dstack([cl,sk,al])[y0:y1,x0:x1];im=im[y0:y1,x0:x1];H,W=im.shape[:2]
  cv2.imwrite(f'{o}/{n}.jpg',im,[1,86]);cv2.imwrite(f'{o}/{n}m.webp',cv2.resize((m*255).astype(np.uint8),(W*2//3,H*2//3),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,80])
  D[n]=dict(w=W,h=H,P=[[round(p.x*w-x0,1),round(p.y*h-y0,1)] for p in P],skin=[round(float(v)/255,3) for v in im[(m[...,1]>.9)&(m[...,2]>.95)].mean(0)[::-1]],vis=round(min(P[i].visibility for i in(15,16,27,28)),2));print(n,W,H,D[n]['vis'],os.path.getsize(f'{o}/{n}.jpg')//1024,'KB')
json.dump(D,open(o+'/d.json','w'))
