# python3 make.py [--hours 10.5] [--seeds w1:0,m1:1] [--people w1,m1] [--moves idle,talk] [--done DIR_OF_FINISHED_CLIPS] -> run_a.py, run_b.py
import argparse,glob,os,re
B=os.path.dirname(os.path.abspath(__file__));T=open(B+'/tmpl.py').read()
a=argparse.ArgumentParser();a.add_argument('--hours',type=float,default=10.5,help='whole job, decoding included');a.add_argument('--seed',type=int,default=7)
a.add_argument('--seeds',default='',help='which still to use per person, default 0');a.add_argument('--people',default='');a.add_argument('--moves',default='');a.add_argument('--done',default='');a=a.parse_args()
P=re.findall(r"^'([wm]\d+)':",T,re.M);G=re.findall(r"^ '(\w+)':",T,re.M)
KS=['idle','talk','listen','wave','press1','press2','press3','idle2','talk2','think','shrug','thumbs','laugh','point','heart','arms','clap','dance','snap','swipe','palm','bow','dance2','stretch','jump','spin']
assert sorted(KS)==sorted(G),set(KS)^set(G)
if a.moves:KS=a.moves.split(',')
W=a.people.split(',') if a.people else P
assert set(KS)<=set(G) and set(W)<=set(P)
sd={k:int(v) for k,v in(x.split(':') for x in a.seeds.split(',') if x)}
# 16 fps, always 4n+1. Long, changing or whole-body movements keep the 81 frames the model was trained on
FR={k:81 for k in G};FR.update({k:65 for k in('wave','thumbs','point','heart','clap','palm','bow','jump')});FR.update({k:57 for k in('press1','press2','press3','swipe','shrug','snap')})
assert all(v%4==1 for v in FR.values())
skip=[os.path.basename(f)[:-4] for f in glob.glob(a.done+'/*_*.mp4')] if a.done else []
cost=lambda F:(lambda r:.5*r+.5*r*r)(((F-1)//4+1)/21)
# w1,m1 -> a, w2,m2 -> b, ...: each person stays whole, both jobs get men and women
pairs={};[pairs.setdefault(w[1:],[]).append(w) for w in W];half=[[],[]]
for i,p in enumerate(pairs.values()):half[i%2]+=p
for n,ws in zip('ab',half):
  if not ws:print('run_'+n,'nobody left');continue
  sk=[s for s in skip if s.split('_')[0] in ws and s.split('_')[1] in KS];t=T
  for k,v in dict(WHO={w:sd.get(w,0) for w in ws},KS=KS,SKIP=sk,LIMIT=a.hours,SEED=a.seed,FRAMES={k:FR[k] for k in KS}).items():t=t.replace(f'__{k}__',repr(v))
  assert not re.search('__(WHO|KS|SKIP|LIMIT|SEED|FRAMES)__',t);f=f'{B}/run_{n}.py';open(f,'w').write(t);compile(t,f,'exec')
  J=[(w,g) for w in ws for g in KS if f'{w}_{g}' not in sk];u=sum(cost(FR[g]) for _,g in J)
  print(f,' '.join(ws),len(J),'clips = work of',round(u),'full-length ones')
