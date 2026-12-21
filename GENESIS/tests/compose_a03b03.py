"""Apply exact reviewed A03 assembler to B03 over tested maintenance engine."""
import ast
import importlib.util
from hashlib import sha256
from pathlib import Path
import sys

identity, entry, output = map(Path,sys.argv[1:])
raw=identity.read_bytes()
assert sha256(raw).hexdigest()=='6e5d6641ba5c5048b839025eeff5651b93abf3ed23a276ada0ebd666f2a44685'
spec=importlib.util.spec_from_file_location('a03_exact',entry)
a03=importlib.util.module_from_spec(spec);spec.loader.exec_module(a03)
a03.SOURCE=identity.resolve()
a03.BASE=sha256(raw).hexdigest()
ready=a03.build().decode()
a='<ul><li>Замысел третьего этажа'
assert ready.count(a)==1
ready=ready.replace(a,'<ul><li>Новая карта показывает, как участок превращается в деревню.</li><li>Замысел третьего этажа')
def no_html(text):
    node=ast.parse(text)
    for item in node.body:
        if isinstance(item,ast.Assign) and getattr(item.targets[0],'id',None)=='HTML':
            item.value=ast.Constant('')
    return ast.dump(node)
assert no_html(ready)==no_html(raw.decode())
with output.open('xb') as out:out.write(ready.encode())
print('A03B03',sha256(ready.encode()).hexdigest(),'bytes',len(ready.encode()),'outside HTML exactly B03')
