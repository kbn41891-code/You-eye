// Understands what was said by meaning, on the phone itself: all-MiniLM-L6-v2 (Apache 2.0) turns a sentence into numbers, and the nearest known saying wins.
import * as ort from '../v/ort.js';
const get = async u => { const r = await fetch(new URL(u, import.meta.url)); if (!r.ok) throw Error(u + ' ' + r.status); return new Uint8Array(await r.arrayBuffer()); };
let S, V, E, L;
const ready = (async () => {
  const [w, m, v, t, e] = await Promise.all([get('../v/ort.wasm'), get('wits.onnx'), get('vocab.txt'), get('sayings.txt'), get('sayings.bin').catch(() => null)]), s = b => new TextDecoder().decode(b);
  ort.env.wasm.numThreads = 1; ort.env.wasm.wasmBinary = w; ort.env.logLevel = 'error'; V = new Map(s(v).split('\n').map((x, i) => [x, i]));
  L = s(t).trim().split('\n').flatMap(l => { const i = l.indexOf(':'); return l.slice(i + 1).split(' / ').map(x => [l.slice(0, i), x.trim()]); });
  S = await ort.InferenceSession.create(m, { executionProviders: ['wasm'] });
  if (e && e.length === L.length * 384) { const q = new Int8Array(e.buffer); E = new Float32Array(q.length); for (let i = 0; i < L.length; i++) { let n = 0; for (let j = 0; j < 384; j++) n += q[i * 384 + j] ** 2; n = Math.sqrt(n); for (let j = 0; j < 384; j++) E[i * 384 + j] = q[i * 384 + j] / n; } }
  else { E = new Float32Array(L.length * 384); for (let i = 0; i < L.length; i++) E.set(await vec(L[i][1]), i * 384); }
})();
const cut = s => { const o = [101]; for (const w of s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").match(/[a-z0-9]+|[^\sa-z0-9]/g) || []) { let i = 0; const p = []; while (i < w.length) { let j = w.length, k; for (; j > i; j--) if ((k = V.get((i ? '##' : '') + w.slice(i, j))) !== undefined) break; if (j <= i) { p.length = 0; p.push(100); break; } p.push(k); i = j; } o.push(...p); if (o.length > 60) break; } o.push(102); return o; };
async function vec(s) { const t = cut(s), n = t.length, T = a => new ort.Tensor('int64', BigInt64Array.from(a, BigInt), [1, n]), r = await S.run({ input_ids: T(t), attention_mask: T(t.map(() => 1)), token_type_ids: T(t.map(() => 0)) }), h = Object.values(r)[0].data, o = new Float32Array(384); for (let i = 0; i < n; i++) for (let j = 0; j < 384; j++) o[j] += h[i * 384 + j]; let q = 0; for (const x of o) q += x * x; q = Math.sqrt(q); return o.map(x => x / q); }
/** The best few kinds of request for one sentence: [[kind, how sure 0..1, the saying it matched], ...] */
const near = async s => { const v = await vec(s), by = {}; for (let i = 0; i < L.length; i++) { let d = 0; for (let j = 0; j < 384; j++) d += v[j] * E[i * 384 + j]; (by[L[i][0]] = by[L[i][0]] || []).push([d, L[i][1]]); } return Object.entries(by).map(([k, a]) => { a.sort((x, y) => y[0] - x[0]); return [k, a[0][0] * .8 + (a[1] || a[0])[0] * .2, a[0][1]]; }).sort((a, b) => b[1] - a[1]).slice(0, 4); };
let line = Promise.resolve();
onmessage = ({ data: q }) => { line = line.then(async () => { try { await ready; if (q.all) { const o = new Int8Array(E.length); for (let i = 0; i < E.length; i++) o[i] = Math.max(-127, Math.min(127, Math.round(E[i] * 400))); return postMessage({ id: q.id, all: o }); } postMessage({ id: q.id, r: await Promise.all(q.s.map(near)) }); } catch (e) { postMessage({ id: q.id, err: String(e && e.message || e) }); } }); };
