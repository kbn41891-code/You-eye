# corrected pictures into the page: putfix.py <k> <n>
import sys,re,json,glob,base64,cv2,numpy as np
k,n=int(sys.argv[1]),int(sys.argv[2]);th={};cr={};sc={}
b64=lambda im,q:'data:image/webp;base64,'+base64.b64encode(cv2.imencode('.webp',im,[cv2.IMWRITE_WEBP_QUALITY,q])[1]).decode()
from light import SKL
for f in sorted(glob.glob('site.b4/p/*.js'))[k::n]:
  t=open(f).read()
  def one(m):
    i=m[1];q=json.loads(m[2]);im=cv2.imread(f'fix/{i}.png');da,db,g=json.load(open(f'fix/{i}.json'));old=len(q['img']);q['img']=b64(im,78)
    a=cv2.imdecode(np.frombuffer(base64.b64decode(q['atl'].split(',')[1]),'u1'),cv2.IMREAD_UNCHANGED);L=cv2.cvtColor(a[...,:3].astype('f4')/255,cv2.COLOR_BGR2LAB);cold=np.array([da,db]);c=np.clip(cold,-22,22)*.45;L[...,1]+=c[0];L[...,2]+=c[1];L[...,0]=np.clip(L[...,0]*(1+(np.clip(g,.8,1.5)-1)*.5),0,96);o=(np.clip(cv2.cvtColor(L,cv2.COLOR_LAB2BGR),0,1)*255).astype('u1');q['atl']=b64(np.dstack([o,a[...,3]]) if a.shape[2]==4 else o,88)
    pt=np.array(q['pts'],'f4').reshape(-1,3)[:,:2]/8;I=np.linalg.norm((pt[33]+pt[133]-pt[263]-pt[362])/2);mn=min(im.shape[:2])
    def cut(cx,cy,ww,hh,W,Hh,qq=62):
      x0,y0=int(cx-ww/2),int(cy-hh/2);P_=cv2.copyMakeBorder(im,300,300,300,300,cv2.BORDER_REPLICATE)[y0+300:y0+300+int(hh),x0+300:x0+300+int(ww)];return b64(cv2.resize(P_,(W,Hh),interpolation=cv2.INTER_AREA),qq)
    e=(pt[33]+pt[263])/2;no=pt[4]*.6+pt[168]*.4;mo=(pt[13]+pt[14])/2;fc=(pt[10]+pt[152])/2;fh=np.linalg.norm(pt[10]-pt[152]);z=min(fh*1.5,mn)
    th[i]=cut(fc[0],fc[1]-fh*.03,z,z,96,96,60);cr[i]=[cut(e[0],e[1]-I*.08,I*2.1,I*1.05,128,64,55),cut(no[0],no[1],I*1.25,I*1.25,76,76,55),cut(mo[0],mo[1],I*1.5,I*.75,116,58,55)]
    L=cv2.cvtColor(im.astype('f4')/255,cv2.COLOR_BGR2LAB);r=int(fh*.03);A=np.array([[np.median(L[max(0,int(pt[j,1])-r):int(pt[j,1])+r+1,max(0,int(pt[j,0])-r):int(pt[j,0])+r+1].reshape(-1,3),0) for j in ab] for ab in SKL]);v=A.reshape(-1,3);sc[i]=[round(float(x),1) for x in(np.median(abs(A[:9,0,0]-A[:9,1,0])),v[:,0].std(),np.hypot(v[:,1].std(),v[:,2].std()),np.median(v[:,0]))]+[int(x) for x in np.median(np.array([im[int(pt[j,1]),int(pt[j,0])] for ab in SKL[:5] for j in ab]),0)[::-1]]
    return 'PEOPLE.got("'+i+'",'+json.dumps(q,separators=(',',':'))+');'
  open(f.replace('site.b4','site'),'w').write(re.sub(r'PEOPLE\.got\("([^"]+)",(\{.*?\})\);',one,t))
json.dump([th,cr,sc],open(f'/dev/shm/t{k}.json','w'));print(k,len(th))
