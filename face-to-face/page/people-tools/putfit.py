import json,shutil,sys
B='../human/site/body/';F=json.load(open('out/fit.json'));p=B+'set.js';s=open(p).read().split('\n//fit')[0]
open(p,'w').write(s+'\n//fit: every outfit photo measured limb by limb\n{const F='+json.dumps(F,separators=(',',':'))+';for(const k in F)BODYSET[k].fit=F[k]}\n')
for n in F:shutil.copy(f'out/{n}c.webp',B+'b/')
