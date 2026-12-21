"""A finished second house, live floor, repair-vs-house, old event and no chosen project."""
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import urlopen
import ast, copy, json, os, subprocess, sys
source=Path(sys.argv[1]); old=Path(sys.argv[2])
def strip_html(path):
    t=ast.parse(path.read_text())
    for x in t.body:
        if isinstance(x,ast.Assign) and getattr(x.targets[0],'id',None)=='HTML':x.value=ast.Constant('')
    return ast.dump(t)
assert strip_html(source)==strip_html(old)
with TemporaryDirectory(prefix='done-next-') as tmp:
    os.environ['HOME']=tmp
    spec=spec_from_file_location('nova',source);g=module_from_spec(spec);spec.loader.exec_module(g)
    w=g.s=g.load(reset=True)
    w.update(day=9,clock_hours=220,houses=1,house_levels=[1],done=True,expand=True,
             frame58=True,progress=8,food=90,wood=20,boards=0,defense=False,threat=0,log=[],turn=11)
    savr=w['people'][3];savr['carry']=4
    result=g.apply(savr,'build','Строить')
    g.note('12 · Правила · Савр — '+result)
    w['turn']=12
    assert w['houses']==2 and 'Дом готов' in result
    w['community_build']=dict(kind='floor',level=2,home=0,cost=8,progress=3)
    stage=g.view()
    w['community_build']=None
    w['damage']=2;w['defense']=True;w['fence']=16;w['gate']=True
    # Damage alone does not assert a new repair order.
    idle_repair=g.view()
    g.active=dict(i=3,act='build',label='Строить',dest='site',source='Правила',x=savr['x'],y=savr['y'])
    real_repair=g.view()
    g.active=None
    savr['carry']=2
    result=g.apply(savr,'build','Строить')
    assert w['damage']==0 and 'Дом готов' not in result
    g.note('13 · Правила · Савр — '+result)
    after=g.view()
    w.update(day=11,log=['План Нова · Начать жильё · утверждено'])
    w['projects']=[];w['queue59']=['Начать жильё']
    archive=g.view()
    empty=copy.deepcopy(archive)
    for p in empty['people']:p['bio58']=[]
    frame_wait=copy.deepcopy(idle_repair)
    frame_wait.update(expand=True,frame58=False,progress=0,damage=0)
    frame_wait['projects']=[dict(item='Пилот',done=False,id=savr['id'],progress=1)]
    unchosen=copy.deepcopy(empty);unchosen.update(done=False,expand=False,frame58=False,progress=0)
    checks=[
     (frame_wait,'Дом №2 готов · день 10','Дом №3 · ожидает каркас'),
     (unchosen,'Нет подтверждённых завершений','Нет открытого проекта'),
     (stage,'Дом №2 готов · день 10','Второй этаж дома №1 · 3/8 досок'),
     (idle_repair,'Дом №2 готов · день 10','Нет открытого проекта'),
     (real_repair,'Дом №2 готов · день 10','Ремонт ограды'),
     (after,'Дом №2 готов · день 10','Нет открытого проекта'),
     (archive,'Дом №2 готов · день 10','Нет открытого проекта'),
     (empty,'Нет подтверждённых завершений','Нет открытого проекта')]
    with g.NovaHTTPServer(('127.0.0.1',0),g.H) as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            base=f'http://127.0.0.1:{server.server_address[1]}'
            html=urlopen(base,timeout=5).read().decode()
            assert 'v0.62 · B03' in html and html.count('id="settlementPulse62"')==1
            fn=html.split("function settlementPulse62(s){",1)[1].split("function renderSettlementPulse62",1)[0]
            if '--chromium' not in sys.argv:
                js='function settlementPulse62(s){'+fn
                js+='\nfor(const [w,a,b] of '+json.dumps(checks)+')require("assert").deepStrictEqual(settlementPulse62(w),[a,b]);'
                subprocess.run(['node','-'],input=js,text=True,check=True)
            else:
                from playwright.sync_api import sync_playwright
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(args=['--no-sandbox'])
                    for width,height in [(320,640),(360,720),(412,915)]:
                        page=browser.new_page(viewport=dict(width=width,height=height),is_mobile=True,has_touch=True)
                        page.route('**/state',lambda route:route.fulfill(json=stage))
                        page.goto(base)
                        pulse=page.locator('#settlementPulse62')
                        pulse.wait_for()
                        for snap,done,next in checks:
                            page.evaluate('renderSettlementPulse62',snap)
                            assert page.locator('#settlementDone62').inner_text()==done
                            assert page.locator('#settlementNext62').inner_text()==next
                        assert pulse.bounding_box()['y']+pulse.bounding_box()['height']<height
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                        page.locator('#observer60-open').tap()
                        page.locator('#observer60').wait_for()
                        page.close()
                    browser.close()
        finally: server.shutdown();worker.join()
print('PASS: real house/repair commits, current floor/no project, saved dated history, delivered B03 rules and HTTP')
