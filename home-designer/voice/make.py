"""Makes the tutorial's voice. python3 make.py <folder with kokoro-v1.0.onnx and voices-v1.0.bin>
Needs node, ffmpeg and pip install kokoro-onnx soundfile. Only lines whose words changed are made again."""
import hashlib, json, os, subprocess, sys
import soundfile as sf
from kokoro_onnx import Kokoro
here = os.path.dirname(os.path.abspath(__file__)); models = sys.argv[1]
js = "const{TOUR}=require('../tourtext.js');const o={};for(const s of TOUR)s.steps.forEach((q,i)=>{o[s.id+'-'+i]=q.say;if(q.pad)o[s.id+'-'+i+'p']=q.pad});console.log(JSON.stringify(o))"
lines = json.loads(subprocess.check_output(['node', '-e', js], cwd=here)); part, parts = (int(v) for v in (sys.argv[2] if len(sys.argv) > 2 else '0/1').split('/'))
said = os.path.join(models, 'said'); os.makedirs(said, exist_ok=True); k = None
for n, (name, text) in enumerate(lines.items()):
    if n % parts != part: continue
    mark = hashlib.sha1(text.encode()).hexdigest(); out = os.path.join(here, name + '.mp3'); m = os.path.join(said, name)
    if os.path.exists(out) and os.path.exists(m) and open(m).read() == mark: continue
    k = k or Kokoro(os.path.join(models, 'kokoro-v1.0.onnx'), os.path.join(models, 'voices-v1.0.bin'))
    s, r = k.create(text, voice='af_heart', speed=1.0, lang='en-us'); wav = os.path.join(said, name + '.wav'); sf.write(wav, s, r)
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-ac', '1', '-b:a', '48k', out]); os.remove(wav); open(m, 'w').write(mark)
