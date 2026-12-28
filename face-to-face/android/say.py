import sys,os,numpy as np
exec(open('mix.py').read().split("sx=sys.argv[1]")[0]);os.makedirs('../app/wav',exist_ok=True)
def rs(w):
  w=np.convolve(w,np.sinc(np.arange(-24,25)*.62)*np.hanning(49)*.62,'same');return np.interp(np.arange(0,len(w)-1,1.5),np.arange(len(w)),w)
L=['trigger word skip this','trigger word pause','trigger word play the next song','trigger word turn it up','trigger word go back','trigger word play dreams by fleetwood mac','trigger word switch your nose','trigger word dance','we should probably get some dinner later on','did you see the game last night it was a close one']
for v,(sx,i) in dict(Bella=('f',2),Bruno=('m',3),Luna=('f',3),Hugo=('m',4)).items():
  for j,t in enumerate(L):
    q=' '.join(re.findall(r"\w+|[^\w\s]",B.phonemize([t+'.'])[0]));ids=[0]+[D[c] for c in q if c in D]+[0];w,_=s.run(None,{'input_ids':np.array([ids]),'style':V[f'expr-voice-{i}-{sx}'][len(t):len(t)+1],'speed':np.array([.85],'f4')});w=rs(w);np.save(f'../app/wav/{v}_{j}.npy',w/abs(w).max()*.5)
import json;json.dump(L,open('../app/wav/L.json','w'))
