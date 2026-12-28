# invented adults with a wide spread of age, build, height, colouring and dress
P={
'w1':'a 34 year old woman with light brown skin and shoulder-length dark wavy hair behind her ears, average build, rust knit jumper and blue jeans',
'm1':'a 38 year old man with olive skin, short dark hair, clean-shaven, average build, plain navy crew-neck jumper and grey trousers',
'w2':'a 58 year old woman with fair skin and short silver hair, slim build, forest green blouse and dark trousers',
'm2':'a 30 year old man with very dark skin and close-cropped hair, clean-shaven, athletic build, cream overshirt over a white t-shirt and brown trousers',
'w3':'a 41 year old plus-size woman with fair freckled skin and long auburn hair tied back, full soft build, teal wrap dress with sleeves',
'm3':'a 52 year old heavy-set man with light skin, balding grey hair, clean-shaven, big belly, blue checked shirt and jeans',
'w4':'a 27 year old tall slender woman with very dark skin and short natural hair, mustard polo-neck top and black trousers',
'm4':'a 27 year old slim man with East Asian features and black hair with a side parting, clean-shaven, white shirt with rolled sleeves and dark trousers',
'w5':'a 45 year old woman with South Asian features and long straight black hair behind her shoulders, medium curvy build, burgundy blazer over a black top and black trousers',
'm5':'a 66 year old man with brown skin and white short hair, clean-shaven, lean build, grey cardigan over a pale blue shirt and beige trousers',
'w6':'a 31 year old muscular woman with tan skin and blonde hair in a high ponytail, charcoal short-sleeved sports t-shirt and navy joggers',
'm6':'a 35 year old very muscular broad man with light brown skin and a shaved head, clean-shaven, olive green t-shirt and black jeans',
'w7':'a 72 year old short woman with East Asian features and grey bobbed hair, small build, lilac cardigan over a white blouse and grey trousers',
'm7':'a 44 year old man with South Asian features and thick wavy black hair, clean-shaven, stocky build, maroon jumper and dark jeans',
'w8':'a 38 year old woman with East Asian features and shoulder-length black hair behind her ears, slim build, light blue denim shirt and white trousers',
'm8':'a 29 year old man with pale skin and curly ginger hair, clean-shaven, lanky build, bottle-green hoodie and jeans',
'w9':'a 50 year old Black woman with long braids tied back, full-figured build, bright orange blouse and dark green skirt',
'm9':'a 48 year old Latino man with silver-streaked dark hair, clean-shaven, average build, charcoal suit jacket over an open white shirt',
'w10':'a 29 year old woman with Middle Eastern features and thick dark curly hair pinned back, average build, pink sweatshirt and light jeans',
'm10':'a 33 year old big-framed Pacific Islander man with short black curls, clean-shaven, heavy strong build, black polo shirt and khaki trousers',
'w11':'a 36 year old woman with pale skin, dark pixie-cut hair, petite build, black and white striped long-sleeved top and red trousers',
'm11':'a 75 year old man with fair wrinkled skin and thin white hair, clean-shaven, slightly stooped slim build, brown tweed jacket and tie',
'w12':'a 33 year old woman with light brown skin and long straight honey-brown hair behind her shoulders, tall build, white shirt and high-waisted tan trousers',
'm12':'a 40 year old man with fair skin and shoulder-length dark blond hair tied back, clean-shaven, lean build, denim shirt over a grey t-shirt and black trousers'}
T='Candid full-colour photograph of {d}. Standing upright facing the camera straight on, framed from mid-thigh up, clear space above the head, both arms relaxed at the sides, both hands completely visible in frame, looking directly into the lens, calm neutral expression, lips closed, mouth relaxed. Plain warm-grey studio wall behind, empty space on both sides. Soft window daylight, 50mm lens, sharp focus, visible skin pores, natural unretouched skin, true to life colours, ordinary imaginary adult.'
import subprocess,sys,os,json,time,gc,traceback,copy,shutil
T0=time.time()
subprocess.run([sys.executable,'-m','pip','install','-q','-U','diffusers','transformers','accelerate','safetensors','huggingface_hub','gguf','ftfy','bitsandbytes','peft','imageio-ffmpeg'],check=True)
os.environ['PYTORCH_CUDA_ALLOC_CONF']='expandable_segments:True';C='/tmp/hf';W='/kaggle/working/'
import torch,numpy as np;from PIL import Image
say=lambda *a:print(round(time.time()-T0),*a,flush=True)
def free():gc.collect();torch.cuda.empty_cache()
import glob
# ---- movement: every clip starts and ends on the same still
from diffusers import WanTransformer3DModel,GGUFQuantizationConfig,AutoencoderKLWan;from transformers import UMT5EncoderModel,AutoTokenizer;from huggingface_hub import hf_hub_download as dl;import ftfy
R='Wan-AI/Wan2.2-I2V-A14B-Diffusers';G={
 'idle':'stands still breathing calmly with closed lips, looking at the viewer, shifting weight slightly, tiny natural movements, arms relaxed at the sides',
 'idle2':'stands relaxed with closed lips, looks briefly to one side, then back to the viewer, and settles the shoulders, arms at the sides',
 'talk':'keeps the lips closed and gestures naturally with both hands at waist height as if explaining something, palms open, small nods, then lowers both hands to the sides',
 'talk2':'keeps the lips closed and makes one emphatic gesture with the right hand, then an open gesture with the left hand, then lowers both hands to the sides',
 'listen':'listens closely with closed lips, tilts the head, nods slowly twice, leans in very slightly, then straightens',
 'wave':'raises the right hand to shoulder height and waves hello with an open palm and a warm smile, then lowers the arm back to the side',
 'shrug':'shrugs with both shoulders and turns both palms up, raising the eyebrows, then relaxes back to standing',
 'point':'raises the right arm and points straight at the viewer with the index finger and a playful smile, then lowers the arm',
 'thumbs':'raises the right hand in front of the chest, gives a clear thumbs up with a grin, then lowers the arm',
 'clap':'claps both hands together in front of the chest several times, smiling with delight, then lowers the arms',
 'arms':'folds both arms across the chest and looks at the viewer with a raised eyebrow, then unfolds the arms and lowers them',
 'think':'brings the right hand to the chin and looks up thoughtfully, then lowers the hand and looks at the viewer',
 'laugh':'bursts out laughing, shoulders shaking, one hand on the stomach, then calms down and lowers the hand',
 'heart':'places the right hand flat on the chest over the heart with a touched smile, then lowers the hand',
 'bow':'bows politely from the waist, then stands up straight again',
 'dance':'dances happily to upbeat music, stepping side to side, hips and shoulders moving, arms swinging in rhythm, then comes back to standing still',
 'dance2':'dances energetically, arms raised overhead, bouncing and swinging the hips to the beat, then lowers the arms and stands still',
 'spin':'turns around in a full circle on the spot, showing the back, and comes back to face the viewer',
 'stretch':'stretches both arms high above the head with a small yawn, then lowers the arms',
 'jump':'jumps for joy pumping both fists in the air, landing softly, then lowers the arms',
 'press1':'raises the right arm out to the side with the hand at head height, taps an invisible button in the air once with the index finger while looking at the finger, then lowers the arm',
 'press2':'reaches the right arm out to the side with the hand at chest height, taps an invisible button in the air once with the index finger while looking at the finger, then lowers the arm',
 'press3':'reaches the right arm out to the side with the hand at waist height, taps an invisible button in the air once with the index finger while looking at the finger, then lowers the arm',
 'snap':'raises the right hand to shoulder height, snaps the fingers once with a confident smile, then lowers the arm back to the side',
 'swipe':'raises the right hand to chest height and swipes it sideways through the air in one quick flick, watching the hand, then lowers the arm',
 'palm':'covers the face with the right palm in embarrassment, shakes the head, then lowers the hand with a rueful smile'}
TXT='Static locked-off camera, plain studio wall. The person {g}. Fluid realistic human motion with natural weight and timing, correct anatomy, five fingers on each hand, same face and clothes throughout, photorealistic.'
# WHO: person -> still seed, KS: movements (most important first), SKIP: clips already made, LIMIT: hours for the WHOLE job, decoding included
WHO=__WHO__;KS=__KS__;SKIP=set(__SKIP__);SEED=__SEED__;LIMIT=min(__LIMIT__,11.5)*3600;CORE=7
FR=__FRAMES__ # frames per movement at 16 fps, 4n+1; anything missing gets 81
H,Wd=640,480
#--LOGIC (no torch in here: tested on a plain machine)
import threading,queue
from concurrent.futures import ThreadPoolExecutor
def frames(g):
  n=int(FR.get(g,81));return max(17,(n-1)//4*4+1)
def plan(who,ks,skip=()):
  # the first CORE movements for everyone, then the rest one whole person at a time
  o=[(w,g) for w in who for g in ks[:CORE]]+[(w,g) for w in who for g in ks[CORE:]]
  return [(w,g,frames(g)) for w,g in o if f'{w}_{g}' not in skip]
def cost(F):r=((F-1)//4+1)/21;return .5*r+.5*r*r # filming: half linear in length, half attention (quadratic)
def dcost(F):return F/81
class Clock: # seconds for one 81-frame unit; worst of the last few seen, so the plan errs on the safe side
  def __init__(s,guess):s.g=guess;s.l=[]
  def add(s,sec,c):s.l=(s.l+[sec/c])[-5:]
  def __call__(s):return max(s.l) if s.l else s.g
CH,CL,CD=Clock(240),Clock(240),Clock(110);PEND={} # PEND: clip -> [frames, still needs the low model]
LK=threading.Lock();FAIL={};FATAL=[]
def finish_at(now,F=None):
  # when would everything be decoded, if one more clip of F frames were started now?
  with LK:p=list(PEND.values())
  a=now+(cost(F)*CH() if F else 0);b=max(a,now+sum(cost(f)*CL() for f,l in p if l))+(cost(F)*CL() if F else 0)
  return b+(sum(dcost(f) for f,_ in p)+(dcost(F) if F else 0))*CD()/2+CD()+60
def attempt(fn,name,n=2):
  # retry once; free() runs after the except block so an out-of-memory error lets go of its tensors first
  s=name.split()[-1] # stage: high, low, keep, decode; three clips lost in a row at one stage ends filming
  for t in range(n):
    try:r=fn();FAIL[s]=0;return r
    except Exception as e:say(name,'ERR',type(e).__name__,str(e)[:300]);traceback.print_exc()
    free()
  FAIL[s]=FAIL.get(s,0)+1
  if FAIL[s]>=3:FATAL.append(name)
  return None
Q=queue.Queue(3);D=queue.Queue()
def high_loop(jobs,make):
  try:
    for w,g,F in jobs:
      if FATAL:say('STOP: too many failures in a row',FATAL);break
      if finish_at(time.time()-T0,F)>LIMIT:say('time budget reached before',f'{w}_{g}');break
      k=f'{w}_{g}';t=time.time();x=attempt(lambda:make(w,g,F),k+' high')
      if x is None:continue
      s=time.time()-t;CH.add(s,cost(F))
      with LK:PEND[k]=[F,True]
      say('high',k,F,'frames',round(s),'s');Q.put((k,g,F,x))
  finally:Q.put(None)
def low_loop(refine,keep):
  while 1:
    j=Q.get()
    if j is None:return
    k,g,F,x=j;t=time.time();z=attempt(lambda:refine(*j),k+' low')
    if z is None or attempt(lambda:(keep(k,z),1)[1],k+' keep') is None:
      with LK:PEND.pop(k,None)
      continue
    s=time.time()-t;CL.add(s,cost(F))
    with LK:PEND[k][1]=False
    say('low',k,round(s),'s, all decoded by about',round(finish_at(time.time()-T0)/60),'min');D.put(k)
def decode_loop(dev,show):
  while 1:
    k=D.get()
    if k is None:D.put(None);return # pass the end marker on to the other decoder
    F=PEND[k][0]
    if time.time()-T0+dcost(F)*CD()>LIMIT+600:say('no time to decode',k,'(kept as lat_ file)');continue
    t=time.time();ok=attempt(lambda:show(dev,k),k+' decode')
    if ok:
      s=time.time()-t;CD.add(s,dcost(F));say('saved',k,F,'frames',round(s),'s on',dev)
    with LK:PEND.pop(k,None)
#--END LOGIC
JOBS=plan(WHO,KS,SKIP);say(len(JOBS),'clips to make, budget',LIMIT/3600,'h');assert JOBS
assert all(g in G for g in KS),'unknown movement';assert torch.cuda.device_count()==2,'needs 2 GPUs'
def get(r,f):
  for t in range(4):
    try:return dl(r,f,cache_dir=C)
    except Exception as e:
      say('download',f,str(e)[:200])
      if t==3:raise
      time.sleep(10*(t+1))
GF=lambda k:('QuantStack/Wan2.2-I2V-A14B-GGUF',f'{k}Noise/Wan2.2-I2V-A14B-{k}Noise-Q4_K_M.gguf')
LF=lambda k:('lightx2v/Wan2.2-Lightning',f'Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1/{k.lower()}_noise_model.safetensors')
DP=ThreadPoolExecutor(2);DF={(k,n):DP.submit(get,*f(k)) for k in('High','Low') for n,f in(('g',GF),('l',LF))} # weights arrive while text and stills are prepared
f32=torch.float32
V=[AutoencoderKLWan.from_pretrained(R,subfolder='vae',torch_dtype=f32,cache_dir=C).eval() for _ in(0,1)] # one decoder per GPU
mu=torch.tensor(V[0].config.latents_mean,dtype=f32).view(1,16,1,1,1);sd=torch.tensor(V[0].config.latents_std,dtype=f32).view(1,16,1,1,1)
still=lambda w:sorted(glob.glob(f'/kaggle/input/**/{w}_{WHO[w]}.jpg',recursive=True))[0]
missing=[w for w in WHO if not glob.glob(f'/kaggle/input/**/{w}_{WHO[w]}.jpg',recursive=True)]
if missing:say('NO STILL FOR',missing);JOBS=[j for j in JOBS if j[0] not in missing];assert JOBS,'no stills at all: is the stills job attached?'
def cond(w,F): # runs on GPU 1 only
  im=Image.open(still(w)).convert('RGB').resize((Wd,H),Image.LANCZOS);x=torch.tensor(np.array(im)).permute(2,0,1).to(f32)/127.5-1;v=torch.zeros(1,3,F,H,Wd,dtype=f32);v[0,:,0]=x;v[0,:,-1]=x
  with torch.no_grad():z=V[1].encode(v.to(1)).latent_dist.mode().cpu()
  z=(z-mu)/sd;m=torch.zeros(1,F,H//8,Wd//8,dtype=f32);m[:,0]=1;m[:,-1]=1;m=torch.cat([m[:,:1].repeat(1,4,1,1),m[:,1:]],1).view(1,-1,4,H//8,Wd//8).transpose(1,2);return torch.cat([m,z],1)
VT=[f32];VH={}
def vae_on(i,dt):
  if dt==f32:return V[i].to(i)
  if i not in VH:VH[i]=copy.deepcopy(V[i]).to(i,dt) # a copy: the fp32 weights stay exact
  return VH[i]
def pixels(i,z,dt):
  # whole picture at once: no tile seams and about 40% less work; falls back to tiles only if memory runs out
  v=vae_on(i,dt)
  for t in(0,1):
    try:
      with torch.no_grad():return ((v.decode((z.to(f32)*sd+mu).to(i,dt)).sample[0].float().clamp(-1,1)+1)*127.5)
    except torch.cuda.OutOfMemoryError:
      if t or v.use_tiling:raise
    say('decoder',i,'switches to tiles');free();v.enable_tiling()
def psnr(a,b):return float(10*torch.log10(65025/((a-b)**2).mean((0,2,3)).max().clamp_min(1e-9))) # worst frame
def warm():
  # time the decoder now, so the time budget rests on a real number; use fp16 only if it is visually identical
  V[1].to(1);z=cond(JOBS[0][0],81)[:,4:];r={}
  for d in(f32,):
    t=time.time();r[d]=pixels(1,z,d).cpu();say('decoder test',d,round(time.time()-t),'s')
    if d==f32:s32=time.time()-t
    else:
      s16=time.time()-t;q=psnr(r[f32],r[d]);good=bool(torch.isfinite(r[d]).all()) and q>50 and s16<s32
      if good:VT[0]=d
      CD.add((s16 if good else s32)+8,1);say('fp16 decoder PSNR',round(q,1),'use it' if good else 'stay fp32')
  VH.clear();free()
def bail(*a):
  traceback.print_exception(*a);[p.shutdown(wait=False,cancel_futures=True) for p in(DP,CP)] # do not sit through queued work after a fatal error
sys.excepthook=bail
class Now: # one thing at a time on the graphics cards until both models are loaded: side by side it crashed with an illegal memory access
  def submit(s,f,*a):
    r=concurrent.futures.Future()
    try:r.set_result(f(*a))
    except Exception as e:say('ERR',type(e).__name__,str(e)[:300]);r.set_exception(e)
    return r
  def shutdown(s,**k):pass
import concurrent.futures
CP=Now();WF=CP.submit(warm);say('warm');CF={}
for w,g,F in JOBS:
  if (w,F) not in CF:CF[w,F]=CP.submit(cond,w,F)
for i in(0,1):V[i].to('cpu')
free();say('stills encoded')
# ---- text: reused from an earlier job if its text.pt is attached and the wording is the same
E={}
for f in glob.glob('/kaggle/input/**/text.pt',recursive=True):
  try:
    o=torch.load(f,map_location='cpu');E.update({k:o[g] for k,g in G.items() if g in o})
  except Exception as e:say('text cache',str(e)[:200])
if any(k not in E for k in KS):
  tok=AutoTokenizer.from_pretrained(R,subfolder='tokenizer',cache_dir=C)
  te=UMT5EncoderModel.from_pretrained(R,subfolder='text_encoder',torch_dtype=torch.float16,cache_dir=C,device_map={'':0})
  with torch.no_grad():
    for k,g in G.items():
      q=tok([ftfy.fix_text(TXT.format(g=g))],padding='max_length',max_length=512,truncation=True,return_tensors='pt');n=int(q.attention_mask.sum());h=te(q.input_ids.to(0),q.attention_mask.to(0)).last_hidden_state.float();h[:,n:]=0;E[k]=h.cpu().half()
  del te,h;free()
torch.save({G[k]:v for k,v in E.items()},W+'text.pt')
assert all(bool(torch.isfinite(E[k]).all()) and float(E[k].abs().max())>0 for k in KS),'text encoder gave bad numbers';say('text')
def load(kind,dev,sub):
  f=DF[kind,'g'].result()
  m=WanTransformer3DModel.from_single_file(f,quantization_config=GGUFQuantizationConfig(compute_dtype=torch.float16),config=R,subfolder=sub,torch_dtype=torch.float16)
  from diffusers.loaders.lora_conversion_utils import _convert_non_diffusers_wan_lora_to_diffusers as cv;from safetensors.torch import load_file
  m.load_lora_adapter(cv(load_file(DF[kind,'l'].result())),prefix='transformer',adapter_name='x')
  # the LoRA file is fp32 and stays fp32 beside GGUF weights: slower, and it doubles the biggest buffers (out of memory at 81 frames)
  n=0
  for a,p in m.named_parameters():
    if 'lora_' in a:p.data=p.data.to(torch.float16);p.requires_grad_(False);n+=1
  assert n==800,f'LoRA not fully attached: {n} of 800'
  return m.to(dev).eval()
S=[1.,.9375,.8333333,.625,0.]
import imageio_ffmpeg
def save(x,f):
  a=x.round().byte().permute(1,2,3,0).cpu().numpy();t='/tmp/part_'+os.path.basename(f);ff=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{Wd}x{H}','-r','16','-i','-','-c:v','libx264','-crf','14','-pix_fmt','yuv420p',t],stdin=subprocess.PIPE);ff.communicate(a.tobytes())
  if ff.returncode:raise RuntimeError('ffmpeg failed')
  shutil.move(t,f)
def step(m,dev,x,c,e,i):
  with torch.no_grad():v=m(hidden_states=torch.cat([x,c],1).to(dev,torch.float16),timestep=torch.tensor([S[i]*1000],device=dev,dtype=f32),encoder_hidden_states=e.to(dev),return_dict=False)[0].float().cpu()
  if not bool(torch.isfinite(v).all()):raise RuntimeError('model gave NaN')
  return x+(S[i+1]-S[i])*v
M={}
def make(w,g,F):
  x=torch.randn(1,16,(F-1)//4+1,H//8,Wd//8,generator=torch.Generator().manual_seed(SEED),dtype=f32);c=CF[w,F].result()
  for i in(0,1):x=step(M['hi'],0,x,c,E[g],i)
  return x
def refine(k,g,F,x):
  c=CF[k[:-len(g)-1],F].result()
  for i in(2,3):x=step(M['lo'],1,x,c,E[g],i)
  return x
def keep(k,z):torch.save(z.half(),f'{W}lat_{k}.pt') # 3 MB; survives a crash, removed once the clip is saved
def show(dev,k):
  z=torch.load(f'{W}lat_{k}.pt',map_location='cpu');p=pixels(dev,z,VT[0])
  if not bool(torch.isfinite(p).all()):
    if VT[0]==f32:raise RuntimeError('decoder gave NaN')
    say('fp16 decoder NaN, back to fp32');VT[0]=f32;p=pixels(dev,z,f32)
  save(p,f'{W}{k}.mp4');os.remove(f'{W}lat_{k}.pt');return True
# latents an earlier job had no time to decode, if that job is attached
for f in glob.glob('/kaggle/input/**/lat_*.pt',recursive=True):
  k=os.path.basename(f)[4:-3];j=[j for j in JOBS if f'{j[0]}_{j[1]}'==k]
  if j:shutil.copy(f,f'{W}lat_{k}.pt');JOBS.remove(j[0]);PEND[k]=[j[0][2],False];D.put(k)
mem=lambda:subprocess.run('nvidia-smi --query-gpu=memory.used --format=csv,noheader; free -g | sed -n 2p',shell=True)
M['hi']=load('High',0,'transformer');say('high loaded')
# helpers are daemon threads: if loading fails here the job ends at once instead of hanging and burning quota
if WF.exception():say('decoder test ERR',str(WF.exception())[:300])
th=threading.Thread(target=high_loop,args=(JOBS,make),daemon=True);th.start()
for f in list(CF.values()):
  if f.exception():say('still ERR',str(f.exception())[:300])
V[1].to('cpu');free();M['lo']=load('Low',1,'transformer_2');say('low loaded');mem()
tl=threading.Thread(target=low_loop,args=(refine,keep),daemon=True);tl.start()
# when the high model has no more work its GPU starts decoding while the low model finishes
th.join();M.pop('hi');free();say('high finished');d0=threading.Thread(target=decode_loop,args=(0,show),daemon=True);d0.start()
tl.join();M.pop('lo');free();D.put(None);say('low finished');mem();d1=threading.Thread(target=decode_loop,args=(1,show),daemon=True);d1.start()
d0.join();d1.join();n=len(glob.glob(W+'*.mp4'));el=time.time()-T0
say('END',n,'clips,',len(glob.glob(W+'lat_*.pt')),'undecoded,',round(el/60/max(n,1),2),'min per clip overall')
