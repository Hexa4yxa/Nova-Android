"""Real actions and HTTP /state + /report; isolated model/test world."""
from copy import deepcopy
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import urlopen, build_opener, ProxyHandler
import json, os, sys

with TemporaryDirectory() as tmp:
    os.environ['HOME']=tmp
    spec=spec_from_file_location('nova62',sys.argv[1])
    m=module_from_spec(spec); spec.loader.exec_module(m)
    w=m.s=m.load(reset=True)
    w.update(day=249,clock_hours=5984,houses=1,house_levels=[2],done=True,expand=False,food=100,wood=20,
             fence=16,gate=True,defense=True,damage=2,boards=8,community_build=dict(kind='floor',level=3,home=0,cost=12,progress=0))
    w['director']=dict(id=42,focus='Жильё',stock=100,homes=1,damage=2,hits=0,effects={},work=1,other=0,idle=0,actions={'build':1})
    p=w['people'][3]
    def run(a,n=0,account=True):
        p['carry']=n; before=deepcopy(w)
        m.apply(p,a,a)
        if account:m.record_effects(before,a,p)
        return w['director']['effects']
    e=run('build',2)
    assert w['damage']==0 and w['community_build']['progress']==0 and 'новые места на третьем этаже' not in e and e['уложено досок']==2
    e=run('build',7)
    assert w['community_build']['progress']==7 and 'новые места на третьем этаже' not in e
    e=run('saw')
    assert e['распилено досок']==4 and e['уложено досок']==9 and 'доски' not in e
    e=run('build',7) # 5 used, 2 returned to the warehouse
    assert w['house_levels']==[3] and w['houses']==1
    assert e['новые места на третьем этаже']==2 and 'дома' not in e and e['уложено досок']==14
    e=run('build',2)
    assert e['уложено досок']==14 and e['новые места на третьем этаже']==2
    assert w['log'].count('Улучшение · Дом № 1 · 3 этажа, 8 мест')==1
    line=m.outcome(w['director'])
    assert 'дома +0' not in line and 'Третий этаж готов · новых мест: 2' in line
    assert 'Распилено досок: 4' in line and 'Уложено досок: 14' in line
    # Transfer to warehouse is not sawing, and historical board stock data remains readable.
    w['director']['effects']['доски']=3
    assert 'доски +3' in m.effects(w['director'])
    del w['director']['effects']['доски']
    job=w['director']
    job.update(proposed='Жильё',reason='Нужны места',project='',arrival='',fixes=[],until53=w['clock_hours']+4)
    w['director']=None
    m.state_cache=None
    with m.NovaHTTPServer(('127.0.0.1',0),m.H) as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            get=lambda path:build_opener(ProxyHandler({})).open(f'http://127.0.0.1:{server.server_address[1]}'+path,timeout=4).read().decode()
            assert json.loads(get('/state'))['log'].count('Улучшение · Дом № 1 · 3 этажа, 8 мест')==1
            assert 'journal61Event' in get('/') and get('/report').count('третий этаж готов · добавилось 2 места')==1
            assert get('/mind') is not None
            if '--chromium' in sys.argv:
                from playwright.sync_api import sync_playwright
                base=f'http://127.0.0.1:{server.server_address[1]}'
                w['director']=job;m.state_cache=None;m.state_cache_at=0.0
                assert 'Третий этаж готов · новых мест: 2' in get('/report')
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(args=['--no-sandbox'])
                    for width,height in [(320,640),(390,844)]:
                        page=browser.new_page(viewport=dict(width=width,height=height),has_touch=True,is_mobile=True)
                        page.goto(base)
                        page.locator('[data-tab=work]').tap()
                        expect_text=lambda sel,message:page.locator(sel).filter(has_text=message).wait_for()
                        expect_text('#work','третий этаж готов · добавилось 2 места')
                        assert page.locator('#work').inner_text().count('добавилось 2 места')==1
                        page.locator('[data-tab=ai]').tap()
                        expect_text('#master','Третий этаж готов · новых мест: 2')
                        page.locator('[data-tab=mind]').tap()
                        expect_text('#journal61-events','Добавилось 2 места')
                        assert page.locator('#journal61-events').inner_text().count('Добавилось 2 места')==1
                        page.locator('#journal61-all summary').tap()
                        expect_text('#log','Улучшение · Дом № 1 · 3 этажа, 8 мест')
                        page.select_option('#filter','important')
                        expect_text('#log','Улучшение · Дом № 1 · 3 этажа, 8 мест')
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                        page.close()
                    browser.close()
                print('PASS: Chromium 320x640 and 390x844, Works/AI/Journal/legacy raw filter')
        finally:server.shutdown();t.join()
    print('PASS: partial floor, repair only, saw, excess returned, exact completion, no repeats, legacy counter and actual HTTP')
