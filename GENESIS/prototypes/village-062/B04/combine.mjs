// Compile both reviewed previews against the exact same untouched B03 input.
// Copy only the warehouse renderer and its one call into the tested map.
import {readFileSync, writeFileSync, mkdtempSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
const [input, output] = process.argv.slice(2);
const hash = s => createHash('sha256').update(s).digest('hex');
const tmp = mkdtempSync(join(tmpdir(), 'b03-visuals-'));
function checked(name, expected) {
  const path = join(tmp, name+'.py');
  execFileSync(process.execPath,[fileURLToPath(new URL('./'+name+'/preview.mjs',import.meta.url)),input,path]);
  const src=readFileSync(path,'utf8');
  if(hash(src)!==expected) throw new Error('Unreviewed preview '+name);
  return src;
}
try {
  const map=checked('residents','aa247f7fc02dbe7860a4dd1a0d1508238b1143a4a95982774df4e1f5c42faa6b');
  const stock=checked('stock','41db25f781826f6baa7cf3f9488122d6a6a951c418147c220e1f20baeb6540db');
  const base=readFileSync(input,'utf8');
  const begin=base.indexOf('function worksStock62(text){');
  const stop=base.indexOf('function worksDiscovery62(',begin);
  const old=base.slice(begin,stop);
  const layer=stock.slice(begin,stock.indexOf('function worksDiscovery62(',begin));
  function insert(s) {
    return s.replace(old,()=>layer).replace('s.db58.map(worksStock62)','stockRows62(s.db58)');
  }
  if(begin<0 || stop<=begin || insert(base)!==stock || map.split(old).length!==2)
    throw new Error('Warehouse change overlaps another renderer');
  const result=insert(map);
  writeFileSync(output,result,{flag:'wx'});
  console.log('COMBINED',hash(result));
} finally { rmSync(tmp,{recursive:true,force:true}); }
