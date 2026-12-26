// node names.test.cjs: the page's scripts share one scope, so no two may define the same name
const fs = require('fs'), vm = require('vm'), html = fs.readFileSync(__dirname + '/index.html', 'utf8'), all = [...html.matchAll(/<script src="([a-z]+\.js)"/g)].map(m => m[1]);
new vm.Script(all.map(f => `/* ${f} */\n` + fs.readFileSync(__dirname + '/' + f, 'utf8')).join('\n;\n')); console.log('names ok', all.length);
