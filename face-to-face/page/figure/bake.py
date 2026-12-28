# the CC0 MakeHuman body -> one compact file: adult shapes only, always clothed (skin that clothes cover is left out of the file)
import numpy as np,json,os,re,struct
M='/home/user/makehumancommunity/makehuman/makehuman/data/';D=os.path.dirname(os.path.abspath(__file__))+'/'
V=[];T=[];F=[];g=''
for l in open(M+'3dobjs/base.obj'):
  p=l.split()
  if not p:continue
  if p[0]=='v':V.append([float(x) for x in p[1:4]])
  elif p[0]=='vt':T.append([float(x) for x in p[1:3]])
  elif p[0]=='g':g=p[1]
  elif p[0]=='f':q=[tuple(int(i)-1 for i in x.split('/')[:2]) for x in p[1:]];F.append((g,q))
V=np.array(V);T=np.array(T);rig=json.load(open(M+'rigs/default.mhskel'));W=json.load(open(M+'rigs/default_weights.mhw'))['weights']
# ---- bones kept; the others hand their share to the nearest one kept
B=rig['bones'];J=rig['joints'];keep=['root','spine05','spine04','spine03','spine02','spine01','neck01','neck02','neck03','head','jaw','eye.L','eye.R']
for s in 'LR':
  keep+=[f'{b}.{s}' for b in ['clavicle','shoulder01','upperarm01','upperarm02','lowerarm01','lowerarm02','wrist','metacarpal1','metacarpal2','metacarpal3','metacarpal4','pelvis','upperleg01','upperleg02','lowerleg01','lowerleg02','foot','toe2-1']]+[f'finger{i}-{k}.{s}' for i in range(1,6) for k in(1,2,3)]
def up(b):
  if re.match(r'toe\d',b):return 'toe2-1.'+b[-1]
  while b not in keep:b=B[b]['parent']
  return b
par={b:None if b=='root' else (up(B[b]['parent']) if not b.startswith('toe') else 'foot.'+b[-1]) for b in keep}
order=[];
def add(b):
  if b in order:return
  if par[b]:add(par[b])
  order.append(b)
for b in keep:add(b)
ix={b:i for i,b in enumerate(order)};N=len(V);A=np.zeros((N,len(order)),np.float32)
for b,L in W.items():
  for v,w in L:A[v,ix[up(b)]]+=w
# ---- which surfaces: the clothes shell replaces the skin beneath it
G=lambda *n:[q for g,q in F if g in n]
tight=G('helper-tights');body=G('body');skirt=G('helper-skirt');hair=G('helper-hair')
print({k:len(v) for k,v in dict(body=body,tight=tight,skirt=skirt,hair=hair).items()})
tv=sorted({i for q in tight for i,_ in q});print('tights y',V[tv].min(0),V[tv].max(0));hv=sorted({i for q in hair for i,_ in q});print('hair',V[hv].min(0),V[hv].max(0),'all',V.min(0),V.max(0))
json.dump(dict(order=order,par=par),open(D+'b.json','w'));np.savez(D+'b.npz',V=V,T=T,A=A)
print(order,len(order));print({k:J[k][:3] for k in list(J)[:2]})
# ---- faces kept
arms={ix[b] for b in order if re.match(r'(upperarm|lowerarm|wrist|meta|finger|shoulder01)',b)};cen=lambda q:V[[i for i,_ in q]].mean(0)
def shown(q):
  c=cen(q);b=np.argmax(A[[i for i,_ in q]].sum(0))
  if b in arms:return abs(c[0])>2.05
  if c[1]>4.9:return True
  return c[1]<-3.2   # knees and below; hips, thighs and trunk only exist as clothes
bodyF=[q for q in body if shown(q)];eyes=G('helper-l-eye','helper-r-eye');lash=[q for g,q in F if 'eyelashes' in g];teeth=G('helper-upper-teeth','helper-lower-teeth');tongue=G('helper-tongue')
sets=dict(skin=bodyF,cloth=tight,skirt=skirt,hair=hair,eyes=eyes,lash=lash,mouth=teeth+tongue)
# the clothes shell carries no weights of its own in some spots: borrow from the nearest skin
bv=np.array(sorted({i for q in body for i,_ in q}));none=np.where(A.sum(1)<.01)[0];dd2=((V[none][:,None]-V[bv][None])**2).sum(-1);k=np.argpartition(dd2,4,1)[:,:4];d=np.sqrt(np.take_along_axis(dd2,k,1))
for n,dd,kk in zip(none,d,k):w=1/(dd+.02);A[n]=(A[bv[kk]]*w[:,None]).sum(0)/w.sum()
jl=[]
for b in order:
  src=b;h=J[B[src]['head']];t=J[B[src]['tail']];jl.append([h,t])
vm={};out=[];geo={}
def vid(p):
  if p not in vm:vm[p]=len(out);out.append(p)
  return vm[p]
for n,L in sets.items():
  tri=[]
  for q in L:
    a=[vid(p) for p in q];tri+=[a[0],a[1],a[2]]+([a[0],a[2],a[3]] if len(a)>3 else [])
  geo[n]=tri
extra=sorted({i for h,t in jl for i in h+t});ev=[vid((i,-1)) for i in extra];em=dict(zip(extra,ev))
o=np.array([p[0] for p in out]);uv=np.array([T[p[1]] if p[1]>=0 else [0,0] for p in out]);a=A[o];top=np.argsort(-a,1)[:,:4];w=np.take_along_axis(a,top,1);w/=w.sum(1,keepdims=True)+1e-9
def tgt(f):
  D_=np.zeros((N,3))
  for l in open(M+'targets/macrodetails/'+f+'.target'):
    p=l.split()
    if len(p)==4 and p[0].isdigit():D_[int(p[0])]=[float(x) for x in p[1:]]
  return D_[o]
names=[];TT=[]
for s in('female','male'):
  for g_ in('young','old'):
    for m,wt in(('average','average'),('average','max'),('average','min'),('max','average'),('min','average')):names.append(f'{s[0]}{g_[0]}_{m[:3]}m_{wt[:3]}w');TT.append(tgt(f'universal-{s}-{g_}-{m}muscle-{wt}weight'))
    for r in('african','asian','caucasian'):names.append(f'{s[0]}{g_[0]}_{r[:3]}');TT.append(tgt(f'{r}-{s}-{g_}'))
    for h in('max','min'):names.append(f'{s[0]}{g_[0]}_{h}h');TT.append(tgt(f'height/{s}-{g_}-averagemuscle-averageweight-{h}height'))
blob=b'';head={'n':len(out),'bones':order,'parent':[-1 if par[b] is None else ix[par[b]] for b in order],'joints':[[[em[i] for i in h],[em[i] for i in t]] for h,t in jl],'targets':names,'parts':[]}
def put(k,arr):
  global blob
  arr=np.ascontiguousarray(arr);head['parts'].append([k,str(arr.dtype),len(blob),arr.size]);blob+=arr.tobytes();blob+=b'\0'*(-len(blob)%4)
put('pos',np.round(V[o]*2000).astype(np.int16));put('uv',np.round(uv*65535).clip(0,65535).astype(np.uint16));put('bi',top.astype(np.uint8));put('bw',np.round(w*255).astype(np.uint8));put('src',o.astype(np.uint16))
for n in geo:put('f_'+n,np.array(geo[n],np.uint16))
put('tg',np.round(np.array(TT)*2000).clip(-32767,32767).astype(np.int16))
h=json.dumps(head,separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(D+'site/body.bin','wb').write(struct.pack('<I',len(h))+h+blob);import gzip;print(len(out),{n:len(geo[n])//3 for n in geo},'bytes',len(blob),'zipped',len(gzip.compress(blob)),names[:10],np.abs(np.array(TT)).max())
