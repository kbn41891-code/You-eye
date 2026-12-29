// node build.mjs job.json : packs the game code and every model into one page that needs no network
import { build } from 'esbuild';
import { readFileSync, writeFileSync } from 'fs';
const job = JSON.parse(readFileSync(process.argv[2], 'utf8')), here = new URL('.', import.meta.url).pathname;
const r = await build({ entryPoints: [here + 'game.js'], bundle: true, minify: true, write: false, format: 'iife', target: 'es2020' });
const data = { ...job.data, models: Object.fromEntries(Object.entries(job.models).map(([k, f]) => [k, readFileSync(f).toString('base64')])) };
const page = readFileSync(here + 'page.html', 'utf8').replace('/*DATA*/', () => 'window.GAME=' + JSON.stringify(data).replace(/</g, '\\u003c')).replace('/*CODE*/', () => r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script'));
writeFileSync(job.out, page);
