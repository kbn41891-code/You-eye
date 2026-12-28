# body/pack.py, same numbers out, but frames stream through (3 masks in memory, not the whole clip) and broken clips raise an error
import sys,cv2,numpy as np,subprocess,os
R=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,R);os.chdir(R);cv2.setNumThreads(1)
from lm import L,mp
from mediapipe.tasks import python as P;from mediapipe.tasks.python import vision as V
S=V.ImageSegmenter.create_from_options(V.ImageSegmenterOptions(base_options=P.BaseOptions(model_asset_path='seg/multi.tflite'),output_confidence_masks=True))
MH=216
class Bad(Exception):pass
def seg(rgb):
  h,w=rgb.shape[:2];r=S.segment(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb)))
  m=[cv2.resize(x.numpy_view().squeeze(),(w,h),interpolation=cv2.INTER_CUBIC) for x in r.confidence_masks[1:6]]
  q=np.stack([m[0],m[1]+m[2],m[3]+m[4]],-1).clip(0,1);g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype('f4')/255;bx=lambda a:cv2.blur(a,(11,11));mg=bx(g);vg=bx(g*g)-mg**2
  for c in range(3):
    p=q[...,c].astype('f4');a=(bx(g*p)-mg*bx(p))/(vg+4e-4);b=bx(p)-a*mg;q[...,c]=(bx(a)*g+bx(b)).clip(0,1)
  return q
def face(rgb,box):
  x0,y0,x1,y1=box;c=rgb[y0:y1,x0:x1];k=512/max(c.shape[:2]);c=cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC);r=L.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(c)))
  if not r.face_landmarks:return None
  return np.array([[p.x*c.shape[1]/k+x0,p.y*c.shape[0]/k+y0] for p in r.face_landmarks[0]])
def pack(src,dst,enc,W=480,H=640):
  v=cv2.VideoCapture(src)
  if not v.isOpened():raise Bad('cannot open the clip')
  want=int(v.get(cv2.CAP_PROP_FRAME_COUNT));fps=v.get(cv2.CAP_PROP_FPS)
  if abs(fps-16)>.05:raise Bad(f'{fps:.2f} frames a second, the page needs 16')
  # thread count is fixed because x264's bytes depend on it; 6 is what ffmpeg picks by itself on 4 cores (plain -threads would also change the colour conversion)
  ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H+MH}','-r','16','-i','-','-c:v','libx264',*enc,'-x264-params','threads=6','-pix_fmt','yuv420p','-movflags','+faststart','-an','-f','mp4',dst],stdin=subprocess.PIPE)
  def put(f,m):
    o=np.zeros((H+MH,W,3),'u1');o[:H]=cv2.resize(f,(W,H),interpolation=cv2.INTER_AREA) if f.shape[:2]!=(H,W) else f
    s=cv2.resize(m,(W//3,MH),interpolation=cv2.INTER_AREA)
    for c in range(3):o[H:,c*W//3:(c+1)*W//3]=(s[...,c:c+1]*255).astype('u1')
    ff.stdin.write(o.tobytes())
  try:
    T=[];box=None;q=[];n=0
    while 1:
      ok,f=v.read()
      if not ok:break
      h,w=f.shape[:2];rgb=cv2.cvtColor(f,cv2.COLOR_BGR2RGB);p=face(rgb,box) if box else None
      if p is None:p=face(rgb,(int(w*.15),0,int(w*.85),int(h*.5)))
      if p is not None:
        c=p.mean(0);s=np.ptp(p[:,1])*.95;box=[int(max(0,c[0]-s)),int(max(0,c[1]-s)),int(min(w,c[0]+s)),int(min(h,c[1]+s))]
        T.append([*p[61],*p[291],*((p[13]+p[14])/2),*p[152],*p[1],*((p[33]+p[133])/2),*((p[263]+p[362])/2),abs(p[14]-p[13])[1]])
      else:T.append(None)
      q.append((f,seg(rgb)));n+=1
      if n==2:put(*q[0])
      if n>2:put(q[1][0],(q[0][1]+2*q[1][1]+q[2][1])/4);q.pop(0)
    if n<2 or n<want:raise Bad(f'only {n} of {want} frames readable')
    put(*q[-1]);ff.stdin.close()
    if ff.wait():raise Bad('encoder failed')
  finally:
    if ff.poll() is None:ff.kill();ff.wait()
  ok=[t for t in T if t];miss=n-len(ok)
  if not ok:raise Bad('no face found in any frame')
  last=ok[0]
  for i in range(n):
    if T[i] is None:T[i]=last
    last=T[i]
  T=np.array(T,'f4');Q=np.pad(T,((1,1),(0,0)),'edge');k=np.array([1,2,1])/4;T=Q[:-2]*k[0]+Q[1:-1]*k[1]+Q[2:]*k[2];T[:,0::2][:,:7]/=w;T[:,1::2]/=h
  return n,miss,[[round(float(x),4) for x in r] for r in T]
def job(src,dst,enc,webm):
  try:
    r=pack(src,dst+'.part',enc)
    if webm:
      if subprocess.run(['ffmpeg','-y','-loglevel','error','-i',dst+'.part','-c:v','libvpx','-b:v','3M','-deadline','realtime','-f','webm',dst+'.webm.part']).returncode:raise Bad('webm encoder failed')
      os.replace(dst+'.webm.part',dst[:-3]+'webm')
    os.replace(dst+'.part',dst);return r,None
  except Exception as e:return None,f'{e}' if isinstance(e,Bad) else f'{type(e).__name__}: {e}'
  finally:
    for x in('.part','.webm.part'):
      if os.path.exists(dst+x):os.remove(dst+x)
