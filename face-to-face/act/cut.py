# object photos on a plain colour -> clean cut-outs. cut.py <folder> [pick.json]  -> site/act/p/*.webp and sheet.png
import cv2,numpy as np,sys,os,json
D=os.path.dirname(os.path.abspath(__file__))+'/';src=sys.argv[1];W=D+'../human/site/act/p/';os.makedirs(W,exist_ok=True)
pick=json.load(open(sys.argv[2])) if len(sys.argv)>2 else {}
names=[l.split('|')[0] for l in open(D+'props.txt') if l.strip()];cells=[]
def cut(p):
  im=cv2.imread(p).astype(np.float32);h,w=im.shape[:2];b=np.concatenate([im[:14].reshape(-1,3),im[-14:].reshape(-1,3),im[:,:14].reshape(-1,3),im[:,-14:].reshape(-1,3)]);bg=np.median(b,0)
  lab=cv2.cvtColor((im/255),cv2.COLOR_BGR2LAB);lb=cv2.cvtColor((bg[None,None]/255),cv2.COLOR_BGR2LAB)[0,0];d=np.hypot(lab[...,1]-lb[1],lab[...,2]-lb[2])+.25*abs(lab[...,0]-lb[0]);far=max(30,np.percentile(np.hypot(lab[...,1]-lb[1],lab[...,2]-lb[2]),97))
  a=np.clip((d-far*.16)/(far*.42),0,1)
  # keep the pieces that matter
  n,l,st,_=cv2.connectedComponentsWithStats((a>.4).astype(np.uint8));big=st[1:,4].max() if n>1 else 1;keep=np.isin(l,[i for i in range(1,n) if st[i,4]>big*.02]);mid=l[int(h*.12):int(h*.88),int(w*.36):int(w*.64)];core={i for i in np.unique(mid) if i and (mid==i).sum()>60};keep&=np.isin(l,list(core)) if core else True
  a*=cv2.dilate(keep.astype(np.uint8),np.ones((5,5)))
  if '/pencil_' in p: # only the warm-coloured pencil itself, plus the lead at its point; not its teal shadow
    a[:,:int(w*.42)]=0;a[:,int(w*.58):]=0;q=((im[...,2]>im[...,0]+25)&(a>.4)).astype(np.uint8);k0=cv2.connectedComponentsWithStats(q);q=(k0[1]==1+np.argmax(k0[2][1:,4])).astype(np.uint8)
    q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8));q=cv2.dilate(q,np.ones((13,1),np.uint8));a*=cv2.GaussianBlur(q.astype(np.float32),(3,3),0)
  # take the backdrop's colour back out of the soft edge and any glow on the object
  A=np.maximum(a,.05)[...,None];c=np.clip((im-bg*(1-A))/A,0,255);g=np.argmax(bg)
  if g==1:c[...,1]=np.minimum(c[...,1],np.maximum(c[...,0],c[...,2])*1.02+4)
  else:
    m=np.minimum(c[...,0],c[...,2]);ex=np.clip(m-c[...,1]*1.05,0,None)*(a<.95);c[...,0]-=ex;c[...,2]-=ex
  a=np.where(a>.93,1,a);ys,xs=np.where(a>.3);y0,y1,x0,x1=max(0,ys.min()-2),ys.max()+3,max(0,xs.min()-2),xs.max()+3;touch=(ys.min()<3)+(ys.max()>h-4)+(xs.min()<3)+(xs.max()>w-4)
  o=np.dstack([c,a*255])[y0:y1,x0:x1];k=min(1,420/max(o.shape[:2]));o=cv2.resize(o,None,fx=k,fy=k,interpolation=cv2.INTER_AREA);return o.clip(0,255).astype(np.uint8),touch
for n in names:
  c=[(s,f'{src}/{n}_{s}.jpg') for s in(4,5,3,1,2) if os.path.exists(f'{src}/{n}_{s}.jpg')]
  if not c:print('missing',n);continue
  r={s:cut(f) for s,f in c};s=pick.get(n) or min(r,key=lambda s:({4:0,5:0,3:1}.get(s,2),r[s][1],s));cv2.imwrite(W+n+'.webp',r[s][0],[cv2.IMWRITE_WEBP_QUALITY,86])
  for q in r:
    o,t=r[q];T=np.full((150,110,3),(150,120,90),np.uint8);k=min(104/o.shape[1],126/o.shape[0]);z=cv2.resize(o,None,fx=k,fy=k,interpolation=cv2.INTER_AREA).astype(float);y,x=(128-z.shape[0])//2,(110-z.shape[1])//2;A=z[...,3:]/255;R=T[y:y+z.shape[0],x:x+z.shape[1]];R[:]=(R*(1-A)+z[...,:3]*A).astype(np.uint8);cv2.putText(T,f'{n[:11]} {q}{"!" if t else ""}',(2,145),0,.37,(255,255,255) if q==s else (0,220,255),1);cells.append(T)
while len(cells)%16:cells.append(np.zeros((150,110,3),np.uint8))
cv2.imwrite(D+'sheet.png',np.vstack([np.hstack(cells[i:i+16]) for i in range(0,len(cells),16)]));print(len(os.listdir(W)),'objects',sum(os.path.getsize(W+f) for f in os.listdir(W))//1024,'KB')
