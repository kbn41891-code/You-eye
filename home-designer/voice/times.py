"""After make.py: drops voice files no line uses any more and writes how long each one is to times.js"""
import json, os, subprocess
here = os.path.dirname(os.path.abspath(__file__)); js = "const{TOUR}=require('../tourtext.js');const o=[];for(const s of TOUR)s.steps.forEach((q,i)=>{o.push(s.id+'-'+i);if(q.pad)o.push(s.id+'-'+i+'p')});console.log(JSON.stringify(o))"
names = json.loads(subprocess.check_output(['node', '-e', js], cwd=here)); t = {}
for f in os.listdir(here):
    if f.endswith('.mp3') and f[:-4] not in names: os.remove(os.path.join(here, f))
for n in names: t[n] = round(float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(here, n + '.mp3')])), 2)
open(os.path.join(here, 'times.js'), 'w').write('/* Made by times.py: how many seconds each line of the tutorial takes */\nconst VOICETIMES = ' + json.dumps(t) + ';\n'); print(len(t), 'lines', round(sum(v for k, v in t.items() if not k.endswith('p')) / 60, 1), 'minutes')
