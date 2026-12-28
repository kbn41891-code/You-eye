# outfit pictures for the 3D body: shirt and trousers filled out separately, and where the shirt ends. outfit.py <folder with d.json> <names...>
import sys,json,cv2,numpy as np
sys.path.insert(0,__file__.rsplit('/',1)[0]);from spread import spread
d=sys.argv[1];D=json.load(open(d+'/d.json'));R={}
for n in sys.argv[2:]:
  im=cv2.imread(f'{d}/{n}.jpg');h,w=im.shape[:2];m=cv2.resize(cv2.imread(f'{d}/{n}m.webp',-1)[...,:3],(w,h));P=D[n]['P'];hip=(P[23][1]+P[24][1])/2;cx=int((P[23][0]+P[24][0])/2);sh=(P[11][1]+P[12][1])/2;b=hip-sh
  L=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32),(0,0),2)[:,cx-45:cx+45];y0,y1=int(hip-.30*b),int(hip+.30*b);g=np.linalg.norm(L[y0+5:y1+5]-L[y0-5:y1-5],axis=2).mean(1);hem=y0+int(g.argmax())
  if g.max()<9:hem=int(hip+.02*b)
  an=int((P[27][1]+P[28][1])/2-.05*b);k=np.ones((9,9),np.uint8);person=cv2.erode((m[...,2]>240).astype(np.uint8),k)
  G=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.int32);t=np.median(G[hem+20:an][person[hem+20:an]>0]);gap=(G>t+55).astype(np.uint8) if t<140 else np.zeros_like(person);gap[:hem+20]=0;gap=cv2.dilate(cv2.morphologyEx(gap,cv2.MORPH_OPEN,np.ones((2,2),np.uint8)),np.ones((9,9),np.uint8));person[gap>0]=0
  def part(a,z):
    q=m.copy();q[...,0]=np.where(person>0,m[...,0],0);q[:a]=0;q[z:]=0;return spread(im,q)
  (u,al),(l,_)=part(0,hem-7),part(hem+9,an);H=u.shape[0];y=round(hem*H/h);o=np.vstack([u[:y],l[y:]])
  cv2.imwrite(f'{d}/{n}c.webp',np.dstack([o,np.maximum(al,2)]),[cv2.IMWRITE_WEBP_QUALITY,88]);R[n]=round(y/H,4);json.dump(R,open(f'{d}/hem_{sys.argv[2]}.json','w'))
