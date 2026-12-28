# real recorded people (CMU motion library, free for any use) -> compact world turns per bone. moves.py
import numpy as np,json,os,re,subprocess,struct,sys
R='/home/user/una-dinosauria/cmu-mocap/';D=os.path.dirname(os.path.abspath(__file__))+'/'
# name: clip, from s, to s, flags (l loops)
C=json.load(open(D+'clips.json'));need=sorted({c[0] for c in C.values()});files=[f'data/{int(n.split("_")[0]):03d}/{n}.bvh' for n in need];miss=[f for f in files if not os.path.exists(R+f)]
if miss:subprocess.run(['git','checkout','-q','HEAD','--']+miss,cwd=R,check=True)
MAP=dict(hips='Hips',sp1='LowerBack',sp2='Spine',sp3='Spine1',neck='Neck1',head='Head',shL='LeftShoulder',uaL='LeftArm',faL='LeftForeArm',haL='LeftHand',shR='RightShoulder',uaR='RightArm',faR='RightForeArm',haR='RightHand',thL='LeftUpLeg',caL='LeftLeg',ftL='LeftFoot',toL='LeftToeBase',thR='RightUpLeg',caR='RightLeg',ftR='RightFoot',toR='RightToeBase')
def rot(ax,a):
  a=np.radians(a);c,s=np.cos(a),np.sin(a);o=np.zeros(a.shape+(3,3));i=dict(X=(1,2),Y=(2,0),Z=(0,1))[ax];k='XYZ'.index(ax);o[...,k,k]=1;o[...,i[0],i[0]]=c;o[...,i[1],i[1]]=c;o[...,i[0],i[1]]=-s;o[...,i[1],i[0]]=s;return o
def load(f):
  L=open(f).read().split();i=0;st=[];J=[];cur=None;ch=[]
  while L[i]!='MOTION':
    t=L[i]
    if t in('ROOT','JOINT'):J.append([L[i+1],st[-1] if st else -1,None,None]);cur=len(J)-1;i+=2;continue
    if t=='End':cur=None;i+=2;continue
    if t=='{':st.append(cur if cur is not None else -2)
    elif t=='}':st.pop();cur=st[-1] if st else None
    elif t=='OFFSET':
      if cur is not None and st[-1]==cur:J[cur][2]=np.array([float(x) for x in L[i+1:i+4]])
      i+=4;continue
    elif t=='CHANNELS':n=int(L[i+1]);J[cur][3]=(len(ch),L[i+2:i+2+n]);ch+=L[i+2:i+2+n];i+=2+n;continue
    i+=1
  n=int(L[i+2]);dt=float(L[i+5]);X=np.array(L[i+6:],float).reshape(n,-1);return J,X,dt
def world(J,X):
  G={};P={}
  for k,(nm,pa,off,(c0,cs)) in enumerate(J):
    r=np.tile(np.eye(3),(len(X),1,1));t=np.tile(off,(len(X),1))
    for m,c in enumerate(cs):
      if c.endswith('rotation'):r=r@rot(c[0],X[:,c0+m])
      else:t[:,'XYZ'.index(c[0])]=X[:,c0+m]
    if pa<0:G[nm]=r;P[nm]=t
    else:pn=J[pa][0];G[nm]=G[pn]@r;P[nm]=P[pn]+np.einsum('nij,nj->ni',G[pn],t)
  return G,P
def quat(M):
  o=np.zeros((len(M),4))
  for n,m in enumerate(M):
    t=np.trace(m)
    if t>0:s=np.sqrt(t+1)*2;q=[(m[2,1]-m[1,2])/s,(m[0,2]-m[2,0])/s,(m[1,0]-m[0,1])/s,s/4]
    else:
      i=int(np.argmax(np.diag(m)));j,k=(i+1)%3,(i+2)%3;s=np.sqrt(max(1e-9,1+m[i,i]-m[j,j]-m[k,k]))*2;q=[0,0,0,(m[k,j]-m[j,k])/s];q[i]=s/4;q[j]=(m[j,i]+m[i,j])/s;q[k]=(m[k,i]+m[i,k])/s
    o[n]=q
  return o
FPS=20;blob=b'';head={'fps':FPS,'bones':list(MAP),'clips':{}};rest=None
DEF=None;bad=[];U=[]
if os.path.exists(D+'foot.json'):DEF={k:np.array(v) for k,v in json.load(open(D+'foot.json')).items()}
for name,(f,a,b,*fl) in C.items():
  J,X,dt=load(R+f'data/{int(f.split("_")[0]):03d}/{f}.bvh');X=X[1:];n=len(X);b=min(b or n*dt,n*dt);t=np.arange(a,b,1/FPS);k=np.clip((t/dt).round().astype(int),0,n-1);G,P=world(J,X[k]);
  if rest is None:rest={j[0]:j for j in J}
  # facing: the first moments look at the camera
  h=G['Hips'];fw=h[:max(3,len(h)//12)]@np.array([0,0,1.]);an=np.degrees(np.arctan2(fw[:,0].mean(),fw[:,2].mean()));Y=rot('Y',np.array([-an]))[0] if 'k' not in fl else np.eye(3)
  p=P['Hips']@Y.T;leg=np.linalg.norm(rest['LeftLeg'][2])*0+7.0;Q=[]
  # a foot at rest on the floor is flat: take out each recording's own tilt
  for sd in('Left','Right'):
    toe=P[sd+'ToeBase'];ank=P[sd+'Foot'];sp=np.linalg.norm(np.gradient(toe,axis=0),axis=1)+np.linalg.norm(np.gradient(ank,axis=0),axis=1);hgt=ank[:,1]+toe[:,1];still=(hgt<np.percentile(hgt,30)+.5)&(sp<np.percentile(sp,45)+1e-6)
    ul=np.einsum('nji,j->ni',G[sd+'Foot'][still],np.array([0,1.,0]));u=np.median(ul,0) if len(ul)>3 else np.array([0,1.,0]);u/=np.linalg.norm(u)
    U.append(u)
    if DEF is not None and u@DEF[sd]<.975:u=DEF[sd];bad.append(name)
    v=np.cross([0,1,0],u);c=u[1];K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);A=np.eye(3)+K+K@K/(1+c);G[sd+'Foot']=G[sd+'Foot']@A;tl=np.einsum('nji,njk->nik',G[sd+'Foot'],G[sd+'ToeBase']);G[sd+'ToeBase']=G[sd+'Foot']@np.eye(3)
  floor=min(P[x][:,1].min() for x in('LeftToeBase','RightToeBase','LeftFoot','RightFoot','LeftHand','RightHand'));p[:,0]-=p[0,0];p[:,2]-=p[0,2];p[:,1]-=floor
  for e in MAP.values():
    q=quat(Y@G[e])
    for i in range(1,len(q)):
      if (q[i]*q[i-1]).sum()<0:q[i]=-q[i]
    Q.append(q)
  Q=np.stack(Q,1);arr=np.round(Q*32767).astype(np.int16);pp=np.round(p/6.5*2000).clip(-32767,32767).astype(np.int16) # legs of about 6.5+6.9 units; 1 = one thigh
  if 'l' in fl: # ends where it began
    m=min(8,len(arr)//4);w=np.linspace(0,1,m)[:,None,None]
    q1=arr[-m:].astype(float);q0=arr[:1].astype(float);s=np.sign((q1*q0).sum(-1,keepdims=True));arr[-m:]=np.round(q1*s*(1-w)+q0*w)
  head['clips'][name]=[len(blob),len(arr),''.join(fl)];blob+=arr.tobytes()+pp.tobytes();blob+=b'\0'*(-len(blob)%4)
head['off']={k:list(np.round(rest[{'hips':'LowerBack'}.get(k,v)][2],4)) for k,v in MAP.items()};ch={}
for k,v in MAP.items():
  c=[j for j in rest.values() if j[1]>=0 and list(rest.values())[j[1]][0]==v]
  c=[j for j in c if np.linalg.norm(j[2])>1e-3];ch[k]=list(np.round(c[0][2]/np.linalg.norm(c[0][2]),5)) if c else None
head['dir']=ch;h=json.dumps(head,separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(D+'site/moves.bin','wb').write(struct.pack('<I',len(h))+h+blob);import gzip;print(len(C),'clips',sum(v[1] for v in head['clips'].values())/FPS,'s',len(blob)//1024,'KB zipped',len(gzip.compress(blob))//1024,ch)

if DEF is None:
  m=[np.median(np.array(U[i::2]),0) for i in(0,1)];json.dump({'Left':list(m[0]/np.linalg.norm(m[0])),'Right':list(m[1]/np.linalg.norm(m[1]))},open(D+'foot.json','w'));print(open(D+'foot.json').read())
print('typical used for',sorted(set(bad)))
