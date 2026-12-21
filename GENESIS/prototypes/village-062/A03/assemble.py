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
    layer = (HERE/'village.js').read_text(encoding='utf8')
    for name in ('village', 'valley', 'river'):
        data = base64.b64encode((HERE/(name+'.webp')).read_bytes()).decode()
        layer = layer.replace('@'+name.upper()+'@', 'data:image/webp;base64,'+data)

    def edit(old, new):
        nonlocal html
        if html.count(old) != 1:
            raise ValueError('Map hook mismatch: '+old)
        html = html.replace(old, new)

    edit('function terrain(s){', layer+'\nfunction terrain(s){')
    edit(' if(baseQuality!==visualMode)baseTerrain();',
         ' if(village03.ready){const screen=g;g=ground.getContext("2d",{alpha:false});'
         'try{resetTransform();village03.paint(s)}finally{g=screen}return}\n'
         ' if(baseQuality!==visualMode)baseTerrain();')
    edit("pref('labels','yes')", "pref('labels','no')")
    edit('const step=walking&&s.running?', 'if(!village03.personArt(p,walking,s)){\n const step=walking&&s.running?')
    edit(" if(p.carry){g.save();g.translate(8,-4);", " }\n if(p.carry){g.save();g.translate(8,-4);")
    edit('const key=[visualMode,s.trees,', 'const key=[visualMode,village03.ready,s.frame58,s.trees,')
    edit('[d.item,d.done]', '[d.item,d.done,d.archived,d.tech_id]')
    edit("tag(460,329,s.done?'Дом':'Стройка'", "tag(460,315,s.done?'Дом':s.frame58||s.progress?'Каркас':'Участок'")
    edit('function waterFX(s){', '''function waterFX(s){
 if(village03.ready){
   if(s.regions.river?.found && s.running)
     for(const [x,y] of [[272,472],[356,516],[256,558],[105,627]]){
       const t=(animTime/1800+x)%1;
       oval(x-11*t,y+4*t,4,.72,rgb(233,255,249,.45*Math.sin(t*Math.PI)),-.3)
     }
   return
 }''')
    edit('function wheelFX(s){', "function wheelFX(s){if(village03.ready&&!village03.active(s,'wheel_mill52'))return;")
    edit("  oval(242,94,17,17,'#594b35');",
         "  g.save();if(village03.ready){g.translate(237,65);g.scale(.68,.93);g.translate(-242,-94)}"
         "oval(242,94,17,17,'#594b35');")
    edit(' }\n lastWheelTime=animTime;', ' g.restore()}\n lastWheelTime=animTime;')
    edit('y-88*k-t*34','y-(village03.ready?([0,76,84,101][s.house_levels[i]]):88*k)-t*34')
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
    print('A03',sha256(data).hexdigest(),'non-HTML AST unchanged')
