from pathlib import Path
import json,base64
root=Path(__file__).resolve().parent
p=root/'assets/index.html';s=p.read_text()
assert '// r384 — visible consequences' not in s
assert '// r383 — scene-state illustration pass' in s
art={p.stem.removeprefix('r384_'):'data:image/webp;base64,'+base64.b64encode(p.read_bytes()).decode() for p in sorted((root/'assets').glob('r384_*.webp'))}
assert len(art)==18
patch=(root/'r384_patch.js').read_text().replace('__R384_ART__',json.dumps(art,ensure_ascii=False,separators=(',',':')))
anchor='\n})();\n</script></body></html>'
assert s.count(anchor)==1
p.write_text(s.replace(anchor,'\n'+patch+anchor).replace('NOVA RPG r383 — Живые сцены</title>','NOVA RPG r384 — Следы и последствия</title>'))
# Isolated r383 test must stay limited to its own patch.
t=root/'tests/r383_test.js'
if t.exists():
 v=t.read_text().replace("html.lastIndexOf('\\n})();\\n</script>')","html.indexOf('// r384 — visible consequences')")
 t.write_text(v)
print('Embedded',len(art),'unique r384 WebP frames')
