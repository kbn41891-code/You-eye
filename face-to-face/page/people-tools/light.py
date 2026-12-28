# look at the light on every face: light.py <k> <n>  -> /tmp measures; colour casts, one-sided and coloured light
import sys,json,re,glob,base64,cv2,numpy as np
out={}
OV=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
SKL=[(50,280),(205,425),(117,346),(36,266),(207,427),(69,299),(108,337),(212,432),(187,411),(151,151),(195,195),(199,199)]
def people(f):
  for m in re.finditer(r'PEOPLE\.got\("([^"]+)",(\{.*?\})\);',open(f).read()):yield m[1],json.loads(m[2])
if __name__=='__main__':
  k,n=int(sys.argv[1]),int(sys.argv[2])
  F=sorted(glob.glob('site/p/*.js'))[k::n]
  for f in F:
    for i,q in people(f):
      im=cv2.imdecode(np.frombuffer(base64.b64decode(q['img'].split(',')[1]),'u1'),1);p=np.array(q['pts'],'f4').reshape(-1,3)[:,:2]/8
      L=cv2.cvtColor(im.astype('f4')/255,cv2.COLOR_BGR2LAB);r=int(np.linalg.norm(p[10]-p[152])*.025);g=lambda j:np.median(L[max(0,int(p[j,1])-r):int(p[j,1])+r+1,max(0,int(p[j,0])-r):int(p[j,0])+r+1].reshape(-1,3),0)
      A=np.array([[g(a),g(b)] for a,b in SKL]);v=A.reshape(-1,3);h=np.degrees(np.arctan2(v[:,2],v[:,1]));c=np.hypot(v[:,1],v[:,2])
      out[i]=dict(med=[round(float(x),1) for x in np.median(v,0)],minb=round(float(np.percentile(v[:,2],10)),1),mina=round(float(np.percentile(v[:,1],10)),1),maxa=round(float(np.percentile(v[:,1],90)),1),maxb=round(float(np.percentile(v[:,2],90)),1),lr=round(float(np.median(abs(A[:9,0,0]-A[:9,1,0]))),1),lrc=round(float(np.median(np.hypot(*(A[:9,0,1:]-A[:9,1,1:]).T))),1),sdL=round(float(v[:,0].std()),1),keys=list(q)if len(out)<1 else 0,sz=im.shape[0])
  json.dump(out,open(f'/dev/shm/l{k}.json','w'))
