"""Rebuild the exact B03 input in a temporary tree without patching the checkout."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

GENESIS = Path(__file__).resolve().parents[3]
EXPECTED = '3ae32c6410435ac4d304f8f2762867fa21b61d19e3496aad37467939b11283ed'


def compose():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = root / 'GENESIS' / 'NOVA62.py'
        src.parent.mkdir()
        shutil.copyfile(GENESIS / src.name, src)
        for patch, digest in (
            ('062-housing-outcomes-advice', 'd1cfa508440b6a6be39d6036b024d376f550ae5d2804e725d114634b7acdb8b6'),
            ('062-visible-build', 'aa12c8dded768efd27a9430560d91ada82e5974f74d90f7c17917cf6b4ed6bdf'),
        ):
            if sha256(src.read_bytes()).hexdigest() != digest:
                raise ValueError(f'Unexpected source before {patch}')
            subprocess.run(['git', 'apply', GENESIS / 'patches' / (patch + '.patch')], cwd=root, check=True)
        out = root / 'B03.py'
        subprocess.run([sys.executable, GENESIS / 'tests' / 'compose_a03b03.py', src,
                        Path(__file__).resolve().parent.parent / 'A03' / 'assemble.py', out],
                       cwd=root, check=True)
        data = out.read_bytes()
        if sha256(data).hexdigest() != EXPECTED:
            raise ValueError('B03 source hash mismatch')
    # Apply the indoor-state overlay only after verifying the unchanged B03 input.
    source = data.decode('utf-8')
    anchor = "                p['blocked51']"
    if source.count(anchor) != 1:
        raise ValueError('Indoor overlay anchor mismatch')
    source = source.replace(anchor, "                # Physical presence is independent of the assigned household.\n                if dest:\n                    p['inside_home'] = dest if dest.startswith('home') and dest[4:].isdigit() and int(dest[4:]) < s['houses'] and (a in ('eat','rest','care','eldercare') or (a == 'play' and label == 'Играть дома до конца тревоги')) else None\n" + anchor, 1)
    anchor = "        q[\"current_order\"]"
    if source.count(anchor) != 1:
        raise ValueError('Indoor overlay anchor mismatch')
    source = source.replace(anchor, "        indoor=p.get('inside_home')\n        q['inside_home']=indoor if isinstance(indoor,str) and indoor==p.get('where') and indoor.startswith('home') and indoor[4:].isdigit() and int(indoor[4:])<s['houses'] else None\n        if active and i==active['i'] and active.get('dest') and active['dest']!=p.get('where'):\n            q['inside_home']=None\n" + anchor, 1)
    return source.encode('utf-8')


if __name__ == '__main__':
    data = compose()
    with Path(sys.argv[1]).open('xb') as target:
        target.write(data)
