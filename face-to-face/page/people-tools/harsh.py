# how patchy each corrected face still is: spread of light over bare skin at cheek size
import sys,re,json,glob,cv2,numpy as np
from light import people
k=int(sys.argv[1]);o={}
for f in sorted(glob.glob('site.b4/p/*.js'))[k::4]:
  for i,q in people(f):
    im=cv2.imread(f'fix/{i}.png');p=np.array(q['pts'],'f4').reshape(-1,3)[:,:2]/8;h=np.linalg.norm(p[10]-p[152]);s=200/h;c=p[:468].mean(0)
    M=np.float32([[s,0,130-c[0]*s],[0,s,130-c[1]*s]]);a=cv2.warpAffine(im,M,(260,260),flags=cv2.INTER_AREA);P=(p*s+M[:,2]).astype('f4')
    L=cv2.cvtColor(a.astype('f4')/255,cv2.COLOR_BGR2LAB)[...,0];m=np.zeros((260,260),'u1')
    for R in([117,118,119,120,100,142,203,206,216,192,213,147,123],[346,347,348,349,329,371,423,426,436,416,433,376,352],[109,10,338,337,336,9,107,108]):cv2.fillConvexPoly(m,cv2.convexHull(P[R]).astype('i4'),1)
    b=cv2.GaussianBlur(L,(0,0),3);g=cv2.GaussianBlur(L,(0,0),22);v=b[m>0];o[i]=[round(float(x),1) for x in(v.std(),np.percentile(v,95)-np.percentile(v,5),(b-g)[m>0].std())]
json.dump(o,open(f'/dev/shm/h{k}.json','w'))
