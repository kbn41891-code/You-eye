"""Packs the narrator's voice small enough to send to a phone. python3 pack.py <folder with the supertonic-2 files> <out folder>. Needs pip install onnx numpy.
Big tables of numbers are kept as 8 bits with one scale for every 64, and talker.js turns them back"""
import onnx, numpy as np, json, os, sys
from onnx import numpy_helper as nh, TensorProto as T
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); big = bytearray(); info = {}; err = []
for f in ['duration_predictor','text_encoder','vector_estimator','vocoder']:
    m = onnx.load(f'{src}/{f}.onnx'); off = 0; parts = []; start = len(big)
    del m.metadata_props[:]; m.graph.doc_string = ''
    for n in m.graph.node: n.doc_string = ''
    del m.graph.value_info[:]
    for t in m.graph.initializer:
        if t.data_type != T.FLOAT: continue
        a = nh.to_array(t).astype('<f4').ravel()
        if a.size < 1024: continue
        n = a.size; pad = np.zeros(-(-n // 64) * 64, 'f4'); pad[:n] = a; b = pad.reshape(-1, 64); s = np.abs(b).max(1) / 127; s[s == 0] = 1; q = np.round(b / s[:, None]).astype('i1'); err.append((float(((q * s[:, None] - b) ** 2).sum()), float((b ** 2).sum())))
        big += s.astype('<f4').tobytes() + q.tobytes(); parts.append(n)
        t.ClearField('raw_data'); t.ClearField('float_data'); t.data_location = T.EXTERNAL
        for k, v in (('location', f + '.bin'), ('offset', str(off)), ('length', str(n * 4))): e = t.external_data.add(); e.key = k; e.value = v
        off += n * 4
    while len(big) % 4: big += b'\0'
    raw = m.SerializeToString(); g = len(big); big += raw
    while len(big) % 4: big += b'\0'
    info[f] = {'at': start, 'parts': parts, 'model': [g, len(raw)], 'floats': off // 4}; print(f, len(parts), off, len(raw))
print('noise dB', 10 * np.log10(sum(e[1] for e in err) / sum(e[0] for e in err)))
S = 24 * 1024 * 1024; files = []
for i in range(0, len(big), S): files.append(f'talk{len(files)}.bin'); open(f'{out}/{files[-1]}', 'wb').write(big[i:i + S])
ix = json.load(open(f'{src}/unicode_indexer.json')); vs = {}
for v in ('F1','F2','F3','F4','F5','M1','M2','M3'):
    d = json.load(open(f'{src}/{v}.json')); np.concatenate([np.array(d['style_ttl']['data'], '<f4').ravel(), np.array(d['style_dp']['data'], '<f4').ravel()]).tofile(f'{out}/{v}.bin')
json.dump({'size': len(big), 'piece': S, 'files': files, 'models': info, 'letters': ix[:384], 'more': {str(c): ix[c] for c in range(0x2010, 0x2040) if ix[c] >= 0}}, open(f'{out}/talk.json', 'w'), separators=(',', ':')); print(len(big), files)
