# measures each outfit photo limb by limb (edges of trunk, legs, sleeves) and writes a sharp clothes picture. fit.py <site/body> <outdir>
import cv2,numpy as np,json,sys,os
B,O=sys.argv[1],sys.argv[2];os.makedirs(O,exist_ok=True);t=open(B+'/set.js').read();D=json.JSONDecoder().raw_decode(t[t.index('{'):])[0];R={}
def run(row,x):
  x=int(np.clip(x,0,len(row)-1))
  if not row[x]:
    i=np.where(row)[0]
    if not len(i):return None
    x=i[np.argmin(abs(i-x))]
  a=b=x
  while a>0 and row[a-1]:a-=1
  while b<len(row)-1 and row[b+1]:b+=1
  return a,b
sm=lambda v,s=1.2:cv2.GaussianBlur(np.float32(v).reshape(-1,1),(1,0+1) if 0 else (0,0),s,borderType=cv2.BORDER_REPLICATE).ravel()
def fillout(im,ok):
  f=im.astype(np.float32)*ok[...,None];w=ok.astype(np.float32);lv=[(f,w)]
  while min(f.shape[:2])>4:f=cv2.pyrDown(f);w=cv2.pyrDown(w);lv.append((f,w))
  acc=lv[-1][0]/(lv[-1][1][...,None]+1e-4)
  for f,w in lv[-2::-1]:
    up=cv2.resize(acc,(f.shape[1],f.shape[0]),interpolation=cv2.INTER_LINEAR);a=np.clip(w*3,0,1)[...,None];acc=f/(w[...,None]+1e-4)*a+up*(1-a)
  return acc
for n,d in D.items():
  if not d.get('c'):continue
  im=cv2.imread(f'{B}/b/{n}.jpg');h,w=im.shape[:2];m=cv2.resize(cv2.imread(f'{B}/b/{n}m.webp',-1)[...,:3],(w,h)).astype(np.float32)/255;cl,sk,al=m[...,0],m[...,1],m[...,2]
  P=np.array(d['P']);sh,el,wr,hp,kn,an=[P[[i,i+1]] for i in(11,13,15,23,25,27)] # 0 = their left = picture right
  hem=int(d['hv']*h);on=al>.55;C=(cl>.5)&on;K=(sk>.5)&on;mx=(sh[:,0].mean()+hp[:,0].mean())/2;c0=int(sh[:,0].mean())
  # neckline: first cloth row in the middle
  col=C[:,c0-4:c0+5].mean(1);y=int(sh[:,1].mean()-.10*(hem-sh[0,1]));top=next(i for i in range(max(0,y-40),hem) if col[i:i+6].mean()>.8)
  # trunk rows, from the hem up to the armpit
  rows=[];last=None;pit=None
  for y in range(hem-12,top,-1):
    r=run(on[y],mx)
    if last and r[1]-r[0]>1.17*(last[1]-last[0]):pit=y+1;break
    last=r;rows.append((y,r))
  # crotch: the lowest row where the legs still touch near the top, or by build when they stand close
  hy=hp[:,1].mean();ky=kn[:,1].mean();G=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(0,0),1.2).astype(np.float32);cr=None;hx=hp[:,0].mean()
  for y in range(int(hy),int(ky)):
    if not on[y:y+6,int(hx)-14:int(hx)+15].all(axis=1).any():cr=y;break
  cr0=hy+.21*(ky-hy);cr=int(cr0 if cr is None or cr>hy+.36*(ky-hy) else cr)
  cuff=int(an[:,1].mean()-.035*(an[:,1].mean()-hy))
  T=[];ys=np.linspace(top,hem-8,20);dr=dict(rows)
  for y in ys:
    r=dr.get(int(y)) or dr[min(dr,key=lambda q:abs(q-y))];T.append([(r[0]+r[1])/2,(r[1]-r[0])/2])
  T=np.array(T);T[:,0]=sm(T[:,0]);T[:,1]=sm(T[:,1],.8)
  Hh=[]
  for y in np.linspace(hem+10,cr,8):
    r=run(on[int(y)],hx);Hh.append([(r[0]+r[1])/2,(r[1]-r[0])/2])
  L=[]
  for s in(0,1):
    q=[]
    for y in np.linspace(cr+2,cuff,24):
      yi=int(y);u=(y-hy)/(ky-hy);cx=(hp[s,0]+(kn[s,0]-hp[s,0])*u) if u<1 else kn[s,0]+(an[s,0]-kn[s,0])*(y-ky)/(an[s,1]-ky);mid=(hx+(kn[:,0].mean()-hx)*min(u,1)) if u<1 else kn[:,0].mean()+(an[:,0].mean()-kn[:,0].mean())*(y-ky)/(an[:,1].mean()-ky)
      r=list(run(on[yi],cx) or (cx-9,cx+9))
      # legs side by side: split at the darkest line between them
      if (s==0 and r[0]<mid-6) or (s==1 and r[1]>mid+6):
        a=int(mid)-9;seg=G[yi,a:a+19]+abs(np.arange(19)-9)*1.5;c=a+int(seg.argmin());r[0 if s==0 else 1]=c+(2 if s==0 else -2)
      q.append([(r[0]+r[1])/2,(r[1]-r[0])/2])
    q=np.array(q);q[:,0]=sm(q[:,0]);q[:,1]=sm(q[:,1]);L.append(q.round(1).tolist())
  A=[];E=[]
  for s in(0,1):
    a,b=sh[s],el[s];v=b-a;l=np.hypot(*v);v=v/l;p=np.array([v[1],-v[0]])*(1 if s==0 else -1) # p: up and out
    end=None;q=[]
    samp=lambda M,t,e:M[int(np.clip(a[1]+v[1]*t*l+p[1]*e,0,h-1)),int(np.clip(a[0]+v[0]*t*l+p[0]*e,0,w-1))]
    for t in np.arange(.3,1.1,.01):
      if np.mean([samp(K,t,e) for e in range(-5,6)])>.6:end=t;break
    end=end or .55;E.append(round(float(end),3))
    W=[]
    for t in np.linspace(0,1.95,40): # whole arm, shoulder to wrist
      aa,bb=(a,b) if t<1 else (el[s],wr[s]);tt=t if t<1 else t-1;c=aa+(bb-aa)*tt;vv=(bb-aa)/np.hypot(*(bb-aa));pp=np.array([vv[1],-vv[0]])*(1 if s==0 else -1);r=[]
      for g in(-1,1):
        e=0
        while e<l*.45:
          x_,y_=c+pp*g*e
          if not(0<=x_<w and 0<=y_<h) or not on[int(y_),int(x_)]:break
          e+=.5
        r.append(e)
      W.append(r)
    W=np.array(W);k=max(1,int(end*.72/0.05))
    for g in(0,1):W[:k,g]=np.minimum(W[:k,g],W[k,g]*np.linspace(1.35 if g==0 else 1.25,1,k))
    W=np.stack([sm(W[:,0]),sm(W[:,1])],1);A.append(W.round(1).tolist())
  R[n]=dict(k=[round(float(sh[:,1].mean()),1),round(float(ky),1),round(float(an[:,1].mean()),1)],s=sh.round(1).tolist(),e=el.round(1).tolist(),w=wr.round(1).tolist(),top=top,hem=hem,pit=pit or int(sh[:,1].mean()+.25*(hem-sh[0,1])),cr=cr,cuff=cuff,T=T.round(1).tolist(),H=np.round(Hh,1).tolist(),L=L,A=A,E=E)
  # the picture: shirt, trousers and skin each carried on past their own edges
  e3=np.ones((5,5),np.uint8);solid=cv2.erode((al>.9).astype(np.uint8),e3);yy=np.arange(h)[:,None]*np.ones((1,w));cu=cv2.erode((cl>.7).astype(np.uint8),e3)*solid
  # what shows between the legs is not cloth
  Lb=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32),(0,0),1);bad=np.zeros((h,w),np.uint8);pq=np.linspace(cr+2,cuff,24)
  for s in(0,1):
    c_=np.interp(np.arange(h),pq,[q[0] for q in L[s]]);w_=np.interp(np.arange(h),pq,[q[1] for q in L[s]]);med=np.array([np.median(Lb[y,int(c_[y]-w_[y]*.5):int(c_[y]+w_[y]*.5)+1],0) for y in range(cr,cuff)]);med=cv2.GaussianBlur(med.reshape(-1,1,3).astype(np.float32),(1,0+31),12).reshape(-1,3)
    for i,y in enumerate(range(cr,cuff)):
      x0,x1=int(c_[y]-w_[y]),int(c_[y]+w_[y])+1;k_=(x1-x0)//4;a_=(x0-3,x0+k_) if s==0 else (x1-k_,x1+3);seg=Lb[y,a_[0]:a_[1]];bad[y,a_[0]:a_[1]]|=(np.linalg.norm((seg-med[i])*[.8,2,2],axis=1)>(46 if med[i][0]>90 else 34)).astype(np.uint8)
  cu[cv2.dilate(bad,np.ones((7,5),np.uint8))>0]=0
  up=fillout(im,(cu>0)&(yy<hem-3));lo=fillout(im,(cu>0)&(yy>hem+3)&(yy<cuff));o=np.where((yy<hem)[...,None],up,lo)
  # the right half: what makes the skin of the arms look real (veins, creases, shading), as a change from its own average colour
  ks=cv2.erode((K&(yy>top)).astype(np.uint8),np.ones((3,3)))>0;f=fillout(im,ks);far=cv2.GaussianBlur(im.astype(np.float32)*ks[...,None],(0,0),30)/(cv2.GaussianBlur(ks.astype(np.float32),(0,0),30)[...,None]+1e-3);rt=np.where((cv2.GaussianBlur(ks.astype(np.float32),(0,0),30)>.02)[...,None],f/(far+1),1);rt=np.clip(rt*128,0,255)
  cv2.imwrite(f'{O}/{n}c.webp',np.hstack([o,rt]).clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,90])
  if os.environ.get('SHOW'):
    v=im.copy()
    for y,(c,q) in zip(ys,T):cv2.line(v,(int(c-q),int(y)),(int(c+q),int(y)),(0,0,255),1)
    for y,(c,q) in zip(np.linspace(hem+10,cr,8),Hh):cv2.line(v,(int(c-q),int(y)),(int(c+q),int(y)),(0,255,255),1)
    for s in(0,1):
      for y,(c,q) in zip(np.linspace(cr+2,cuff,24),L[s]):cv2.line(v,(int(c-q),int(y)),(int(c+q),int(y)),(255,120,0) if s else (0,220,0),1)
      for t,(e0,e1) in zip(np.linspace(0,1.95,40),A[s]):
        aa,bb=(sh[s],el[s]) if t<1 else (el[s],wr[s]);c=aa+(bb-aa)*(t if t<1 else t-1);vv=(bb-aa)/np.hypot(*(bb-aa));pp=np.array([vv[1],-vv[0]])*(1 if s==0 else -1);cv2.line(v,tuple((c-pp*e0).astype(int)),tuple((c+pp*e1).astype(int)),(255,0,255) if t<E[s] else (255,255,0),1)
    cv2.imwrite(f'{O}/{n}_v.jpg',v)
json.dump(R,open(O+'/fit.json','w'),separators=(',',':'));print(len(R),{k:(v['E'],v['cr'],v['pit']) for k,v in list(R.items())[:4]})
for n in R: # the colour of the real shoes
  d=D[n];im=cv2.imread(f'{B}/b/{n}.jpg');h,w=im.shape[:2];al=cv2.resize(cv2.imread(f'{B}/b/{n}m.webp',-1)[...,2],(w,h));P=np.array(d['P']);y=int(P[[31,32],1].mean());a=int(P[[27,28],1].mean());m=np.zeros((h,w),bool);m[int(a+.35*(y-a)):int(y),:]=1;m&=al>250;q=im[m].astype(float);l=q.mean(1);v=np.median(q[(l>=np.percentile(l,25))&(l<=np.percentile(l,85))],0)[::-1]/255;R[n]['shoe']=[round(float(x),2) for x in v]
json.dump(R,open(O+'/fit.json','w'),separators=(',',':'));print({k:v['shoe'] for k,v in R.items()})
for n in R: # how bright the shirt and the trousers are on average, so either can be dyed another colour
  o=cv2.imread(f'{O}/{n}c.webp').astype(float);v=R[n];lw=[.11,.59,.3];T=v['T'][10];a=o[v['top']+20:v['hem']-10,int(T[0]-T[1]*.8):int(T[0]+T[1]*.8)]@lw;l=v['L'][0][8];b=o[v['cr']+10:v['cuff']-10,int(l[0]-l[1]*.5):int(l[0]+l[1]*.5)]@lw;v['lum']=[round(float(a.mean()/255),3),round(float(b.mean()/255),3)]
json.dump(R,open(O+'/fit.json','w'),separators=(',',':'));print({k:v['lum'] for k,v in list(R.items())[:6]})
