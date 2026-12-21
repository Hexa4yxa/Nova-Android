// Build a disposable map preview. Refuse other revisions and any overwrite.
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const [base, target] = process.argv.slice(2);
const read = file => readFileSync(new URL(file,import.meta.url));
let source = readFileSync(base,'utf8');
if (createHash('sha256').update(source).digest('hex') !==
    '3ae32c6410435ac4d304f8f2762867fa21b61d19e3496aad37467939b11283ed')
  throw new Error('Expected exact B03');
const start = source.indexOf('const village03 = (() => {');
const end = source.indexOf('function terrain(s){',start);
if (start < 0 || end <= start) throw new Error('A03 map missing');
let art = source.slice(start,end);
function inject(hook, text) {
  if (art.split(hook).length !== 2) throw new Error('Unexpected hook ' + hook);
  art = art.replace(hook, () => text);
}
const loads = ['builder','child','farmer','lumberjack'].map(key =>
  "load(portraits."+key+",'data:image/webp;base64,"+read(key+'.webp').toString('base64')+"')");
inject('Promise.all([load(atlas,', read('preview.js').toString() +
       '\n  Promise.all([' + loads.join(',') + ',load(atlas,');
inject('function personArt(p,walking,s){',
       'function personArt(p,walking,s,scale){\n    if(previewPerson(p,walking,s,scale)) return true;');
inject('paint,personArt,active};','paint,personArt,active,pickCostume};');
let page = source.slice(0,start)+art+source.slice(end);
for (const [hook, replacement] of [
  ['village03.personArt(p,walking,s)', 'village03.personArt(p,walking,s,k)'],
  ['let q=mapPeople.reduce(', 'const hit=village03.pickCostume(mapPeople,x,y);if(hit){editById(hit.id);return}let q=mapPeople.reduce(']
]) {
  if (page.split(hook).length!==2) throw new Error('Tap hook mismatch');
  page = page.replace(hook,replacement);
}
writeFileSync(target,page,{flag:'wx'});
