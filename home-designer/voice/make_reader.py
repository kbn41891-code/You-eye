"""Makes reader.js, the voice built into the app. python3 make_reader.py <unpacked npm package mespeak 2.0.2>"""
import json, os, re, sys
p = sys.argv[1]; read = lambda f: open(os.path.join(p, f), encoding='utf8', errors='replace').read(); small = lambda f: json.dumps(json.loads(read(f)), separators=(',', ':'))
out = """/* The narrator's own voice, for devices whose browser cannot read out loud. Made by make_reader.py from meSpeak 2.0.2 (Norbert Landsteiner) and eSpeak (Jonathan Duddington), GNU GPL v3: https://github.com/mikolalysenko/mespeak
   Runs as a worker, or as a plain script where workers are not allowed. homeReader(text) gives a WAV file */
(function (root) {
let engine = null; const make = (module, require) => {
%s
return module.exports; }, first = module => {
%s
engine = module.exports; };
first({});
const config = %s, sounds = %s;
// the engine loses its files after a few readings, so each one gets a fresh copy
root.homeReader = t => { const m = make({ exports: {} }, () => engine); m.loadConfig(config); m.loadVoice(sounds); return m.speak(String(t), { voice: 'en/en-us', variant: 'f5', speed: 150, pitch: 42, wordgap: 1, rawdata: 'array' }); };
if (typeof document === 'undefined' && typeof postMessage === 'function') { root.onmessage = e => { let a = null; try { a = root.homeReader(e.data.t); } catch (x) { } const b = a ? new Uint8Array(a).buffer : null; postMessage({ n: e.data.n, b }, b ? [b] : []); }; postMessage({ ready: 1 }); }
})(typeof self !== 'undefined' ? self : globalThis);
""" % (re.sub(r"console\.(log|warn)\('meSpeak: Not in browser[^\n]*", '', read('src/index.js')), read('src/ESpeak.js'), small('src/mespeak_config.json'), small('voices/en/en-us.json'))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reader.js'), 'w', encoding='utf8').write(out)
