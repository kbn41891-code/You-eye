# add filmed people to a site folder: addbody2.py [--workers 3] [--crf 23] [--preset slow] <site> <clips dir> <ext> id...
# clips are named <id>_<clip>.mp4. Run it again whenever clips arrive: finished ones are skipped, new people and movements are added to what is there.
# What was packed from which file is kept beside the site, in <site>.pack.json (not part of the upload).
import sys,os,glob,json,re,time,base64,hashlib,argparse,fcntl,multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor,as_completed
from concurrent.futures.process import BrokenProcessPool
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
def init():
  for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
  sys.stderr.flush();n=os.open(os.devnull,os.O_WRONLY);k=os.dup(2);os.dup2(n,2) # hide the models' start-up chatter
  try:import pack2
  finally:os.dup2(k,2);os.close(n);os.close(k)
def work(*a):
  import pack2;return pack2.job(*a)
def write(f,s):
  with open(f+'.part','w') as o:o.write(s)
  os.replace(f+'.part',f)
def read(f,rx):
  if not os.path.exists(f):return None
  m=re.search(rx,open(f).read(),re.S)
  if not m:sys.exit(f'{f} is not in the expected form; stopping so nothing in it is lost')
  return json.loads(m[1])
def thumb(f):
  import cv2
  ok,im=cv2.VideoCapture(f).read();w=im.shape[1];ok,e=cv2.imencode('.webp',cv2.resize(im[:int(w*1.2)],(150,180),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,75]);return 'data:image/webp;base64,'+base64.b64encode(e).decode()
def main():
  a=argparse.ArgumentParser();a.add_argument('--workers',type=int,default=3);a.add_argument('--crf',default='23');a.add_argument('--preset',default='slow');a.add_argument('site');a.add_argument('src');a.add_argument('ext');a.add_argument('ids',nargs='+');a=a.parse_args()
  site,src=os.path.abspath(a.site),os.path.abspath(a.src);enc=['-preset',a.preset,'-crf',a.crf];webm=a.ext=='webm';t0=time.time()
  if not os.path.isdir(src):sys.exit(f'no such clips folder: {src}')
  from people24 import P
  os.makedirs(site,exist_ok=True);lock=open(site+'.pack.lock','w')
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except OSError:sys.exit('another addbody2 is working on this site')
  sf=site+'.pack.json';state=json.load(open(sf)) if os.path.exists(sf) else {}
  bodies={b['id']:b for b in read(f'{site}/bodies.js',r'window\.BODIES=(.*?);\s*$') or []};tr={};bad=[];jobs=[];skip=0
  for id in dict.fromkeys(a.ids):
    fs=sorted(glob.glob(f'{src}/{glob.escape(id)}_*.mp4'))
    if id not in P:bad.append((id,'not in people24.py'));continue
    tr[id]=read(f'{site}/b/{id}/t.js',r'\]=(\{.*\});\s*$') or {}
    if not fs:bad.append((id,'no clips in the folder'));continue
    os.makedirs(f'{site}/b/{id}',exist_ok=True)
    for f in sorted(fs,key=lambda f:not f.endswith('_idle.mp4')): # standing first: a person can't be shown without it
      k=os.path.basename(f)[len(id)+1:-4];d=f'{site}/b/{id}/{k}.mp4';key=[hashlib.sha1(open(f,'rb').read()).hexdigest(),*enc];s=state.get(f'{id}/{k}')
      if s and s['key']==key and k in tr[id] and os.path.exists(d) and os.path.getsize(d)==s['size'] and (not webm or os.path.exists(d[:-3]+'webm')):skip+=1
      else:jobs.append((id,k,f,d,key))
  def save(id):
    # players need every listed clip to have its file and its track, so only list those
    t=tr[id]={k:tr[id][k] for k in sorted(tr[id],key=lambda k:k+'.mp4') if os.path.exists(f'{site}/b/{id}/{k}.mp4')}
    if t:write(f'{site}/b/{id}/t.js','window.BODYT=window.BODYT||{};BODYT['+json.dumps(id)+']='+json.dumps(t,separators=(',',':'))+';')
    f=f'{src}/{id}_idle.mp4';th=bodies.get(id,{}).get('th')
    if 'idle' in t and os.path.exists(f) and state.get(f'{id}/idle',{}).get('key',[0])[0]==hashlib.sha1(open(f,'rb').read()).hexdigest():th=thumb(f)
    if 'idle' in t and th:d=P[id];bodies[id]=dict(id=id,sx='f' if id[0]=='w' else 'm',age=int(d.split()[1]),desc=d,ks=list(t),th=th)
    else:bodies.pop(id,None)
    # people already on the site keep their place; new ones follow in the order asked for
    out=[bodies[i] for i in order if i in bodies];write(f'{src}/bodies.json',json.dumps(out))
    write(f'{site}/bodies.js','// Whole people and the movements each one has\nwindow.BODIES='+json.dumps(out,separators=(',',':'))+';\n');write(sf,json.dumps(state))
  order=list(dict.fromkeys([*bodies,*tr]));frames=0
  def done(j,r,err):
    nonlocal frames
    id,k,f,d,key=j
    if err:bad.append((f'{id}_{k}',err+(' (older version kept)' if k in tr[id] else '')));print(id,k,'BAD',err,flush=True);return
    n,miss,T=r;frames+=n;tr[id][k]={'t':T};state[f'{id}/{k}']={'key':key,'size':os.path.getsize(d)};save(id);print(id,k,n,'miss',miss,os.path.getsize(d)//1024,'KB',flush=True)
  def run(js,w):
    # returns the clips left over if a worker process dies outright
    left=list(js)
    with ProcessPoolExecutor(w,mp_context=mp.get_context('spawn'),initializer=init) as X:
      try:
        F={X.submit(work,j[2],j[3],enc,webm):j for j in js}
        for x in as_completed(F):r=x.result();left.remove(F[x]);done(F[x],*r)
      except BrokenProcessPool:pass
    return left
  if jobs:
    for j in run(jobs,max(1,min(a.workers,len(jobs)))): # one crashed: take the rest one by one so only the culprit is lost
      if run([j],1):done(j,None,'crashed the packer')
  for id in tr:
    if tr[id] and any(j[0]==id for j in jobs)|(id not in bodies):save(id)
    if tr[id] and id not in bodies:bad.append((id,'no usable idle clip yet, so not listed on the page'))
  s=time.time()-t0;print(f'{len(jobs)} clips to do, {skip} already done, {frames} frames in {s:.1f} s'+(f' = {s/frames:.3f} s a frame' if frames else ''))
  if bad:print('PROBLEMS:');[print(' ',n,'-',e) for n,e in bad];sys.exit(1)
if __name__=='__main__':main()
