import numpy as np,json,glob,sys,time
from vosk import Model,KaldiRecognizer,SetLogLevel
SetLogLevel(-1);m=Model(glob.glob('vm/*')[0]);L=json.load(open('wav/L.json'));r=np.random.default_rng(1);t=np.arange(16000*9)/16000
# made-up music: chords, bass and a beat
mus=sum(np.sin(2*np.pi*f*t*(1+.0)+i)*(.6+.4*np.sin(2*np.pi*.5*t+i)) for i,f in enumerate((110,220,277,330,440,554,659,880)))/8+.5*r.normal(size=t.size)*np.exp(-((t*2)%1)*14)+.7*np.sin(2*np.pi*55*t)*np.exp(-((t*2)%1)*6);mus/=mus.std()
import re
for snr in[None if a=='n' else float(a) for a in sys.argv[1:]]:
  ok=n=fa=0;bad=[]
  for f in sorted(glob.glob('wav/*.npy')):
    j=int(f[:-4].split('_')[1]);w=np.concatenate([np.zeros(8000),np.load(f),np.zeros(16000)])
    if snr is not None:w=w+mus[:len(w)]*w[8000:-16000].std()*10**(-snr/20)
    k=KaldiRecognizer(m,16000);x=(np.clip(w,-1,1)*32000).astype('<i2').tobytes();o=[]
    for i in range(0,len(x),3200):
      if k.AcceptWaveform(x[i:i+3200]):o.append(json.loads(k.Result())['text'])
    o.append(json.loads(k.FinalResult())['text']);h=re.sub(r'trigger ?words?[ -]?(play|skip|pause)(ed|s)?\b',r'trigger word \1',' '.join(o).strip())
    if j<8:n+=1;g=h==L[j];ok+=g;bad+=[] if g else [h]
    else:fa+='trigger' in h
  print('music',snr,'exact',ok,'/',n,'false wakes',fa,'|',bad)
