import cv2,numpy as np,glob,sys
cols=int(sys.argv[3]) if len(sys.argv)>3 else 12;C=[]
for o in sys.argv[2].split(','):
  L=sorted(glob.glob(o+'_*.jpg'),key=lambda f:int(f.split('_')[-1][:-4]));m=int(sys.argv[4]) if len(sys.argv)>4 else 24
  if len(L)>m:L=[L[int(i*len(L)/m)] for i in range(m)]
  c=[cv2.resize(cv2.imread(f),(156,280)) for f in L]
  while len(c)%cols:c.append(np.zeros((280,156,3),np.uint8))
  C+=c
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(C[i:i+cols]) for i in range(0,len(C),cols)]))
