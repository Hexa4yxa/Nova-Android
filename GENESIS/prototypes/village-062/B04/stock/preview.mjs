// Input and output are separate files. The player's game and saves stay untouched.
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
const [base,target] = process.argv.slice(2);
const read = file => readFileSync(new URL(file,import.meta.url));
const input = readFileSync(base,'utf8');
const hash = createHash('sha256').update(input).digest('hex');
if (hash !== '3ae32c6410435ac4d304f8f2762867fa21b61d19e3496aad37467939b11283ed')
  throw new Error('Expected exact B03');
let layer = read('stock.js').toString();
for (const name of ['berries','mushrooms'])
  layer = layer.replace('@'+name.toUpperCase()+'@','data:image/webp;base64,'+read(name+'.webp').toString('base64'));
const start = input.indexOf('function worksStock62(text){');
const end = input.indexOf('function worksDiscovery62(', start);
const hook = 's.db58.map(worksStock62)';
if (start < 0 || end < start || input.split(hook).length !== 2) throw new Error('Stock hooks changed');
const result = input.slice(0,start) + layer + input.slice(end).replace(hook,'stockRows62(s.db58)');
writeFileSync(target,result,{flag:'wx'});
