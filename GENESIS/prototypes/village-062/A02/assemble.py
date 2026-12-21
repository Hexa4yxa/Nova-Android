"""Build a temporary #49 candidate. Change only the embedded map rendering."""
import ast
import base64
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / 'NOVA62.py'
BASE = 'd1cfa508440b6a6be39d6036b024d376f550ae5d2804e725d114634b7acdb8b6'


def build():
    raw = SOURCE.read_bytes()
    if sha256(raw).hexdigest() != BASE:
        raise ValueError('Unexpected 0.62 source. Recheck the map hooks before porting.')
    start, html = raw.decode().split('HTML = r"""')
    html, end = html.split('"""', 1)
    original = html
    layer = (HERE/'layer.js').read_text(encoding='utf8')
    for name in ('atlas', 'terrain'):
        data = base64.b64encode((HERE/(name+'.webp')).read_bytes()).decode()
        layer = layer.replace('@'+name.upper()+'@', 'data:image/webp;base64,'+data)

    def edit(old, new):
        nonlocal html
        if html.count(old) != 1:
            raise ValueError('Map hook mismatch: '+old)
        html = html.replace(old, new)

    edit('function fences(s){', layer+'\nfunction fences(s){')
    edit('if(s.gate&&i===13)continue;', 'if((s.gate&&i===13)||parcelA02.wall(s,i))continue;')
    edit('if(i<s.damage&&j%3===1)', 'if(parcelA02.damage(s,i)&&j%3===1)')
    edit("i<s.damage?'#a36143'", "parcelA02.damage(s,i)?'#a36143'")
    edit(' const r=rng(22419);', ' canvas.dataset.a02Fence=s.fence<=8?"absent":s.damage>0?"broken":"intact";\n const r=rng(22419);')
    edit(' building(280,100,', ' parcelA02.land();\n building(280,100,')
    edit('let [x,y]=homeSlots[j];building(', "if(j===0&&parcelA02.ready&&parcelA02.stage(s)==='house')continue;let [x,y]=homeSlots[j];building(")
    edit('if(!s.done)construction(460,290,s.progress,.95);',
         'if(!s.done){if(!parcelA02.ready)construction(460,290,s.progress,.95);}')
    edit(' if(s.school)building(290,323,', ' parcelA02.plot(s);\n if(s.school)building(290,323,')
    edit('const step=walking&&s.running?', 'if(!parcelA02.worker(p,walking,s)){\n const step=walking&&s.running?')
    edit(" if(p.carry){g.save();g.translate(8,-4);", " }\n if(p.carry){g.save();g.translate(8,-4);")
    edit('const key=[visualMode,s.trees,', 'const key=[visualMode,parcelA02.ready,s.frame58,s.trees,')
    edit("tag(460,329,s.done?'Дом':'Стройка'", 'tag(460,parcelA02.ready&&s.fence>8&&!(s.house_levels[0]>1)?311:329,parcelA02.label(s)')
    if html[html.index('let techTreeKey='):] != original[original.index('let techTreeKey='):]:
        raise ValueError('Unexpected edit outside renderer')
    candidate = start+'HTML = r"""'+html+'"""'+end
    def logic(src):
        tree = ast.parse(src)
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0],'id',None)=='HTML':
                node.value = ast.Constant('')
        return ast.dump(tree)
    if logic(candidate) != logic(raw.decode()):
        raise ValueError('Non-HTML change')
    return candidate.encode()


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: python assemble.py /temporary/directory/game.py')
    data=build()
    with Path(sys.argv[1]).open('xb') as out:
        out.write(data)
    print('A02',sha256(data).hexdigest(),'non-HTML AST unchanged')
