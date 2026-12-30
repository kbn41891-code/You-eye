# the user's Home Builder, unpacked from their own app -> site/home, with three small hooks added. Their files are otherwise unchanged.
import shutil,os
S='/tmp/claude-0/s/203006417670/scratchpad/';W=S+'human/site/home/';shutil.rmtree(W,ignore_errors=True);shutil.copytree(S+'hb/web',W);assert os.path.getsize(S+'hb/web/builder.js')==374087,'the builder changed: check the line numbers below'
def ed(p,L):
  s=open(W+p).read()
  for a,b in L:
    assert s.count(a)==1,(p,s.count(a),a[:80]);s=s.replace(a,b)
  open(W+p,'w').write(s)
ed('app.js',[("  if (window.claude?.use) { const dl = await claude.use('downloads');","  if (window.HomeApp?.picture) { const r = new FileReader(); r.onload = () => HomeApp.picture(name, blob.type || type || 'application/octet-stream', String(r.result).split(',')[1] || ''); r.readAsDataURL(blob); return; }\n  if (window.claude?.use) { const dl = await claude.use('downloads');"),
 ('window.hd = { world, orbit, walk, get d() { return d; } };','''window.hd = { world, orbit, walk, get d() { return d; }, get mode() { return mode; }, knows: t => readWords(t, d).did.length > 0, say: t => toast(t), setMode, enter, blocked, toFloor: f => { floor = f; world.setView(mode, f); }, wake: () => { dirty = true; }, stats: () => stats(d), cost: () => money(estimate(d).total),
    ground: (x, z) => { const h = world.home, c = h.an.floors[floor] && cell(h.an.floors[floor].g, Math.floor(x), Math.floor(z)), sp = d.porch !== 'none' && porchSpan(d, h.an); return c || sp && x > sp.x0 && x < sp.x1 && z > sp.p - 1 && z < sp.p + sp.dp ? d.base + floor * h.LH : 0; },
    tell: t => { const { out, did } = readWords(t, d), M = { brick: '#9c4b38', stone: '#a39a8c', log: '#8a5f3c', stucco: '#e8dcc4', concrete: '#a9aaa6', metal: '#8d979e' }; if (out.wallMat && !out.wallCol && M[out.wallMat] && !out.style) out.wallCol = out.wallCol2 = M[out.wallMat]; if (did.length) { apply({ set: out, rooms: out.roomList }); did.rooms = !!out.roomList; } return did; } };'''),
 ("  if (!world || !dirty && mode !== 'walk') return;","  if (window.HomeLink?.tick(dt)) dirty = true; if (!world || !dirty && mode !== 'walk') return;"),
 ("sample = null; words(text, 'Claude is not allowed here, so I matched the words I know. ');","words(text, '');")])
ed('index.html',[('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&display=swap">','<link rel="stylesheet" href="font.css">'),('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','three.min.js')])
# the narrator is the character you are with. The 80 MB voice file of the web page is left out
ed('narrate.js',[("const PH = window.HomeApp?.speak ? window.HomeApp : null","const PH = window.HomeVoice || (window.HomeApp?.speak ? window.HomeApp : null)"),("device: PH ? 'this phone' : 'this device'","device: window.HomeVoice ? 'your character' : PH ? 'this phone' : 'this device'"),("lost = navigator.deviceMemory < 4 ||","lost = !!window.HomeVoice || navigator.deviceMemory < 4 ||")])
shutil.rmtree(W+'voice/talk',ignore_errors=True)
ed('index.html',[('<script src="tv.js"></script>','<script src="tv.js"></script>\n<script src="link.js"></script>\n<script src="use.js"></script>\n<script src="make.js"></script>')])
import re
b=open(W+'builder.js').read().split('\n');auto={28,631,632,673};native={9,12,600,620,637,665,666,973,980}
for n in range(1,len(b)+1):
  if n in native:continue
  b[n-1]=re.sub(r'\bAPP\b','NOAUTO' if n in auto else 'NOAI',b[n-1])
assert b[8].startswith('const APP = window.HomeApp || null;');b[8]=b[8].replace('const APP = window.HomeApp || null;','const APP = window.HomeApp || null, NOAI = !!APP && !window.claude, NOAUTO = !!APP && !window.claude?.direct;')
b='\n'.join(b);x="ask: [window.HomeApp ? 'Learn' : 'Ask'";assert b.count(x)==1;b=b.replace(x,"ask: [window.HomeApp && !window.claude ? 'Learn' : 'Ask'")
x="window.hb = { site, cam,";assert b.count(x)==1;b=b.replace(x,"window.hb = { site, cam, wake: () => { dirty = true; }, get still() { return !act && !glide; }, get stage() { return stage; }, say: t => toast(t), ask: t => { prompt = t; return ask().then(() => reply); },")
def one(x,y):
  global b
  assert b.count(x)==1,(b.count(x),x);b=b.replace(x,y)
one("this.sel.renderOrder = 9;","this.sel.renderOrder = 9; Object.defineProperty(this.sel.material, 'visible', { get: () => !document.documentElement.matches('.using,.making'), set() {} });")
one("window.hb = { site, cam,","window.hb = { site, cam, spec: p => lookOf(p), look: (p, pics) => lookUp(askName(p), pics, { piece: p.id }), looking: () => (finding ? 1 : 0) + waiting.length, title: p => pieceName(p), draw: (p, raw) => { const x = cleanAcc(raw, raw.size), u = window.HomeUse?.clean(raw.use); if (x) SPECS[outKey(askName(p))] = cleanSpec({ ...x, ...(u && { use: u }), t: +raw.t || 1 }); return !!x; }, add: p => { const was = JSON.stringify(b); b.pieces.push(p); sel = opSel = grp = null; commit(was); rise = null; const q = b.pieces.find(x => x.id === p.id); noLook(id, specKey(askName(q)), true); return q; }, keep: p => { const k = outKey(askName(p)), x = SPECS[k]; if (x) putSpec(id, k, x, 0); save(); }, nolook: p => { stopJob(specKey(askName(p))); }, job: () => finding ? finding.msg : '', pick: i => { sel = i; opSel = null; grp = null; render(); }, rising: () => { if (window.HomeMake && HomeMake.now) return HomeMake.now; const g = play ? play.grow : rise ? rise.grow : null, i = g && Object.keys(g).filter(k => g[k] < 1)[0]; return i ? b.pieces.find(p => p.id === i) || null : null; }, get step() { return play && play.steps[play.i] ? play.steps[play.i].op : null; }, get playing() { return !!play; },")
one("play.span = clamp(got.reduce((n, p) => n + parts(p).m.length, 0) * 45, 1100, 6000);","play.span = clamp(Object.keys(play.grow).length * 1500, 5200, 26000);")
one("function commit(was, key) {","/* Something added by hand goes up piece by piece too, while the character builds it */\nlet rise = null; function commit(was, key) { if (!play && window.HomeLink?.crew) { const had = new Set(JSON.parse(was).pieces.map(p => p.id)), f = b.pieces.filter(p => !had.has(p.id)); if (f.length && had.size + f.length === b.pieces.length) rise = { grow: Object.fromEntries(f.map(p => [p.id, 0])), t: 0, span: clamp(f.length * 1300, 4200, 14000) }; }")
one("  if (play) { const ids = Object.keys(play.grow);","  if (rise && !play) { const ids = Object.keys(rise.grow).filter(i => b.pieces.some(p => p.id === i)); rise.t += dt; ids.forEach((i, n) => { rise.grow[i] = clamp(rise.t / rise.span * ids.length - n, 0, 1); }); if (!ids.length || rise.t >= rise.span || act) rise = null; site.sync(); dirty = true; }\n  if (play) { const ids = Object.keys(play.grow);")
one("const upto = play?.grow?.[p.id],","const upto = (play || rise)?.grow?.[p.id],")
one("x = cleanAcc(raw, arr(raw?.size)); if (!x) return;","x = cleanAcc(raw, arr(raw?.size)); if (!x) return; { const u = window.HomeUse?.clean(raw.use); if (u) x.use = u; }")
assert b.count("'Asking Claude…'")==2;b=b.replace("'Asking Claude…'","'Asking ' + (window.claude?.who || 'Claude') + '…'")
one("this.scene.add(g.o); }","this.scene.add(g.o); window.HomeMake?.face(p, g.o); }")
open(W+'builder.js','w').write(b)
# how a thing is really used comes back with its drawing, and is kept with it
ed('explode.js',[('"parts":[{"n":"piece name","s":[shapes]}],"sources":[{"title":"","url":"https://..."}]}\nInches: x across','"parts":[{"n":"piece name","s":[shapes]}],${window.HomeUse ? HomeUse.ASK + "," : ""}"sources":[{"title":"","url":"https://..."}]}${window.HomeUse ? HomeUse.ASKHOW : ""}\nInches: x across'),
 ("...(s.rough === true && { rough: true }), t: +s.t || 1 } : null; }","...(s.rough === true && { rough: true }), ...(window.HomeUse?.clean(s.use) && { use: HomeUse.clean(s.use) }), t: +s.t || 1 } : null; }")])
ed('index.html',[('<script src="three.min.js"></script>','<script src="brain.js"></script>\n<script src="three.min.js"></script>')])
for f in('brain.js','link.js','use.js','make.js','house.js','house.css'):shutil.copy(S+'home/'+f,W)
