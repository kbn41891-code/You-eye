# body picture -> its clothes colour carried on over hands, arms, neck and background, with a map of where cloth really is. spread.py <in.jpg> <mask.webp> <out.webp>
import cv2,numpy as np,sys
def spread(im,m,size=820):
  k=min(1,size/im.shape[0]);im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA);m=cv2.resize(m,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_AREA)
  cl=(m[...,0]>200).astype(np.uint8);sk=(m[...,1]>150).astype(np.uint8);n,l,st,_=cv2.connectedComponentsWithStats(cl);cl=np.isin(l,[i for i in range(1,n) if st[i,4]>cl.size*.002]).astype(np.uint8);core=cv2.erode(cl,np.ones((5,5)));
  f=im.astype(np.float32)*core[...,None];w=core.astype(np.float32);out=f.copy();have=w.copy();ff,ww=f,w
  lv=[(f,w)]
  while min(ff.shape[:2])>4:ff=cv2.pyrDown(ff);ww=cv2.pyrDown(ww);lv.append((ff,ww))
  acc=lv[-1][0]/(lv[-1][1][...,None]+1e-4)
  for ff,ww in lv[-2::-1]:
    up=cv2.resize(acc,(ff.shape[1],ff.shape[0]));a=np.clip(ww*2,0,1)[...,None];acc=up*(1-a)+a*ff/(ww[...,None]+1e-4)
  a=cv2.GaussianBlur(core.astype(np.float32),(0,0),1)[...,None];acc=acc*(1-a)+im*a;return acc.clip(0,255).astype(np.uint8),(cv2.GaussianBlur((1-sk*(1-cl)).astype(np.float32),(0,0),1)*255).astype(np.uint8)
if __name__=='__main__':
  im=cv2.imread(sys.argv[1]);m=cv2.imread(sys.argv[2],-1);rgb,a=spread(im,m[...,:3]);cv2.imwrite(sys.argv[3],np.dstack([rgb,np.maximum(a,2)]),[cv2.IMWRITE_WEBP_QUALITY,88]);print(rgb.shape)
