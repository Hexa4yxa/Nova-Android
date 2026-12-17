from pathlib import Path
import json,base64
root=Path(__file__).resolve().parent
p=root/'assets/index.html';s=p.read_text()
assert '// r383 — scene-state illustration pass' not in s
assets={x.stem.removeprefix('r383_'):'data:image/webp;base64,'+base64.b64encode(x.read_bytes()).decode() for x in sorted((root/'assets').glob('r383_*.webp'))}
patch=(root/'r383_patch.js').read_text().replace('__R383_ART__',json.dumps(assets,ensure_ascii=False,separators=(',',':')))
anchor='\n})();\n</script></body></html>'
assert s.count(anchor)==1
s=s.replace(anchor,'\n'+patch+anchor).replace('NOVA RPG r382 — Лес без противоречий</title>','NOVA RPG r383 — Живые сцены</title>')
p.write_text(s)
# Old isolated tests must evaluate only their own patch, not later hooks.
t=root/'tests/r382_test.js';v=t.read_text();v=v.replace("html.lastIndexOf('\\n})();\\n</script>')","html.indexOf('// r383 — scene-state illustration pass')");t.write_text(v)
print('Embedded',len(assets),'images, bytes',len(s.encode()))
