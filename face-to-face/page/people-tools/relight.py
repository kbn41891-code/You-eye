# natural, even light on every (invented) face: colour casts, coloured lamps and one-sided light are taken out; skin keeps its own tone.  relight.py <k> <n>
import sys,json,glob,os,base64,cv2,numpy as np
from light import people,OV
T={1:(73,13,17),2:(67,14,21),3:(58,15,24),4:(46,16,24),5:(35,13,18)}
B=lambda a,s:cv2.GaussianBlur(a,(0,0),float(s))
LIPS=[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146];EL=[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7];ER=[362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382];BL=[70,63,105,66,107,55,65,52,53,46];BR=[300,293,334,296,336,285,295,282,283,276]
def nat(L,tone):
  """the skin colour this person should have in plain daylight: their own, kept near what is natural for it"""
  t=T[tone];return np.array([np.clip(L[0],t[0]-9,t[0]+7),np.clip(L[1],t[1]-3.5,t[1]+4),np.clip(L[2],t[2]-4,t[2]+5)],'f4')
def fix(im,p,mk,tone):
  hh_,ww_=im.shape[:2]
  if hh_!=ww_: # wide pictures: only the square round the face is worked on
    z=min(hh_,ww_);x=int(np.clip(p[:468,0].mean()-z/2,0,ww_-z));y=int(np.clip(p[:468,1].mean()-z/2,0,hh_-z));mk2=cv2.resize(mk,(ww_,hh_))[y:y+z,x:x+z];o,e=fix(im[y:y+z,x:x+z],p-[x,y],mk2,tone);r=im.copy();r[y:y+z,x:x+z]=o;return r,e
  H=im.shape[0];s=480/H;sm=cv2.resize(im,(480,480),interpolation=cv2.INTER_AREA).astype('f4')/255;P=p*s;fh=np.linalg.norm(P[10]-P[152]);L=cv2.cvtColor(sm,cv2.COLOR_BGR2LAB)
  poly=lambda ix,g=0:cv2.dilate(cv2.fillPoly(np.zeros((480,480),'u1'),[P[ix].astype('i4')],1),np.ones((2*g+1,2*g+1)))if g else cv2.fillPoly(np.zeros((480,480),'u1'),[P[ix].astype('i4')],1)
  m=cv2.resize(mk,(480,480)).astype('f4')/255;hair,skin=m[...,2],m[...,1]  # BGR of the stored mask: r hair, g skin
  oval=poly(OV);feat=np.clip(poly(LIPS,2)+poly(EL,4)+poly(ER,4)+poly(BL,3)+poly(BR,3),0,1);sk=((oval*(1-feat)>0)&(hair<.4)|(skin>.75)&(hair<.2)&(feat==0)).astype('f4');sk=cv2.erode(sk,np.ones((3,3)))
  fc=(oval*(1-feat)>0)&(sk>0);C=L[fc];ch=np.hypot(C[:,1],C[:,2]);hu=np.degrees(np.arctan2(C[:,2],C[:,1]));ok=(hu>28)&(hu<82)&(C[:,0]>12)
  me=np.median(C[ok] if ok.mean()>.25 else C,0);me[0]=np.percentile(C[:,0],58);tg=nat(me,tone)
  def low(x,sg):w=B(sk,sg);a=B(x*sk,sg)/np.maximum(w,1e-4);w2=B(sk,sg*4);b=B(x*sk,sg*4)/np.maximum(w2,1e-4);u=np.clip(w/.12,0,1);return a*u+b*(1-u)
  # light: what one side has over the other goes, the rest is softened
  l=low(L[...,0],fh*.075);ax=P[152]-P[10];ax/=np.linalg.norm(ax);n=np.array([ax[1],-ax[0]]);c=P[[168,1,152,10]].mean(0);yy,xx=np.mgrid[:480,:480].astype('f4');d=(xx-c[0])*n[0]+(yy-c[1])*n[1];mir=cv2.remap(l,(xx-2*d*n[0]).astype('f4'),(yy-2*d*n[1]).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
  sym=np.sqrt(np.maximum(l,4)*np.maximum(mir,4));sym=np.maximum(sym,.55*sym+.45*np.maximum(l,mir));g=(sym/np.maximum(l,4))**.85*(tg[0]/np.maximum(sym,4))**.55;g=np.clip(g,.62,2.4)
  da=[]
  for j in(1,2):
    q=low(L[...,j],fh*.035);da.append((tg[j]+(q-np.median(q[fc]))*(.22 if j==1 else .15))-q)
  near=np.clip(B(np.maximum(oval.astype('f4'),sk),fh*.02)*1.15,0,1);big=lambda x:cv2.resize(x,(H,H),interpolation=cv2.INTER_CUBIC)
  F=im.astype('f4')/255;X=cv2.cvtColor(F,cv2.COLOR_BGR2LAB);w=big(near);ha=big(np.clip(hair,0,1));w=np.clip(w*(1-.65*np.clip(ha-.3,0,1)),0,1);G=1+(big(g)-1)*w;l0=X[...,0].copy();X[...,0]=np.clip(l0*G,0,97)
  top=np.clip((X[...,0]-(tg[0]+13))/20,0,1)*w*big(oval.astype('f4'));X[...,0]-=top*(X[...,0]-(tg[0]+13))*.55
  sk2=np.clip(w-big(cv2.GaussianBlur(np.clip(poly(EL)+poly(ER),0,1).astype('f4'),(0,0),1))*.45,0,1);lp=big(cv2.GaussianBlur(poly(LIPS).astype('f4'),(0,0),1.5))
  for j in(1,2):
    v=X[...,j]+big(da[j-1])*sk2;sp=tg[j];r=v-sp;lim=9 if j==1 else 9;soft=np.sign(r)*np.where(abs(r)>lim,lim+(abs(r)-lim)*.25,abs(r));X[...,j]=v+(sp+soft-v)*np.clip(sk2-lp,0,1)
  # coloured light on hair and at its edge; dyed hair stays
  hc=L[hair>.7]
  if len(hc)>200:
    h_=np.degrees(np.arctan2(hc[:,2],hc[:,1]))%360;c_=np.hypot(hc[:,1],hc[:,2]);cold=((h_>95)&(h_<335)&(c_>7)).mean()
    if cold<.45:
      hh=np.degrees(np.arctan2(X[...,2],X[...,1]))%360;co=big(np.clip(B(cv2.dilate((hair>.35).astype('f4'),np.ones((7,7))),3),0,1))*np.clip((hh-95)/20,0,1)*np.clip((345-hh)/15,0,1)*np.clip(1-w*.5,0,1)
      for j in(1,2):X[...,j]*=1-.85*co
  o=np.clip(cv2.cvtColor(X,cv2.COLOR_LAB2BGR),0,1)
  e=np.mean([[float(np.median(z[max(0,int(P[i,1])-14):int(P[i,1])+15,max(0,int(P[i,0])-14):int(P[i,0])+15])) for z in(*da,g)] for i in(468,473)],0)
  return (o*255).astype('u1'),e
def score(im,p):
  L=cv2.cvtColor(im.astype('f4')/255,cv2.COLOR_BGR2LAB)
  P=p;return L
if __name__=='__main__':
  k,n=int(sys.argv[1]),int(sys.argv[2]);os.makedirs('fix',exist_ok=True);M=json.load(open('site/snap/cast.json'));import re
  for f in sorted(glob.glob('site.b4/p/*.js'))[k::n]:
    t=open(f).read();ms=dict(re.findall(r'MASKS\|\|\{\}\)\["([^"]+)"\]="([^"]+)"',t))
    for i,q in people(f):
      if os.path.exists(f'fix/{i}.json') and not os.environ.get('AGAIN'):continue
      im=cv2.imdecode(np.frombuffer(base64.b64decode(q['img'].split(',')[1]),'u1'),1);p=np.array(q['pts'],'f4').reshape(-1,3)[:,:2]/8
      mk=ms.get(i) or None
      if not mk:
        ALL=dict(re.findall(r'"?([\w]+)"?:"(data:image/webp[^"]+)"',open('site/masks.js').read()));mk=ALL.get(i)
      if not mk:print('no mask',i);continue
      mk=cv2.imdecode(np.frombuffer(base64.b64decode(mk.split(',')[1]),'u1'),1);tone=int(M.get(i,{}).get('t',2));o,e=fix(im,p,mk,tone);cv2.imwrite(f'fix/{i}.png',o);json.dump([float(x) for x in e],open(f'fix/{i}.json','w'))
  print('ok',k)
