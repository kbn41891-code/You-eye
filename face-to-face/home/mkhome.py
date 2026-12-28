# the user's Home Builder, unpacked from their own app -> site/home, with three small hooks added. Their files are otherwise unchanged.
import shutil,os
S='/tmp/claude-0/s/203006417670/scratchpad/';W=S+'human/site/home/';shutil.rmtree(W,ignore_errors=True);shutil.copytree(S+'hb/x/assets/www',W)
def ed(p,L):
  s=open(W+p).read()
  for a,b in L:
    assert s.count(a)==1,(p,s.count(a),a[:80]);s=s.replace(a,b)
  open(W+p,'w').write(s)
ed('app.js',[('window.hd = { world, orbit, walk, get d() { return d; } };','''window.hd = { world, orbit, walk, get d() { return d; }, setMode, enter, blocked, toFloor: f => { floor = f; world.setView(mode, f); }, wake: () => { dirty = true; }, stats: () => stats(d), cost: () => money(estimate(d).total),
    ground: (x, z) => { const h = world.home, c = h.an.floors[floor] && cell(h.an.floors[floor].g, Math.floor(x), Math.floor(z)), sp = d.porch !== 'none' && porchSpan(d, h.an); return c || sp && x > sp.x0 && x < sp.x1 && z > sp.p - 1 && z < sp.p + sp.dp ? d.base + floor * h.LH : 0; },
    tell: t => { const { out, did } = readWords(t, d), M = { brick: '#9c4b38', stone: '#a39a8c', log: '#8a5f3c', stucco: '#e8dcc4', concrete: '#a9aaa6', metal: '#8d979e' }; if (out.wallMat && !out.wallCol && M[out.wallMat] && !out.style) out.wallCol = out.wallCol2 = M[out.wallMat]; if (did.length) { apply({ set: out, rooms: out.roomList }); did.rooms = !!out.roomList; } return did; } };'''),
 ("  if (!world || !dirty && mode !== 'walk') return;","  if (window.HomeLink?.tick(dt)) dirty = true; if (!world || !dirty && mode !== 'walk') return;"),
 ("if (mode !== 'plan' && (dirty || go2)) world.draw(); dirty = !!go2;","if (mode !== 'plan' && (dirty || go2)) world.draw(); dirty = !!go2;")])
ed('index.html',[('<script src="tv.js"></script>','<script src="tv.js"></script>\n<script src="link.js"></script>')])
for f in('link.js','house.js','house.css'):shutil.copy(S+'home/'+f,W)
