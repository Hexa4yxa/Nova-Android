"""Real NOVA route smoke in Chromium with disposable synthetic world state."""
import json
import os
from pathlib import Path
import argparse
import copy
import queue
import tempfile
import threading
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser()
parser.add_argument('source',type=Path)
parser.add_argument('--screenshots',type=Path)
args=parser.parse_args()
os.environ['NOVA_STRATEGY_SOURCE']=str(args.source.resolve(strict=True))
screens=args.screenshots
if screens:screens.mkdir(parents=True,exist_ok=True)
from test_housing_strategy_acceptance import StrategyAcceptance,g

qa=StrategyAcceptance()
def update(**values):
    with g.lock:
        g.s.update(values)
        g.state_cache_at=0

def visible_in_pane(page,pane,selector):
    return page.locator(selector).evaluate('el => {const r=el.getBoundingClientRect(), p=el.closest(".pane").getBoundingClientRect();return r.top>=p.top && r.bottom<=p.bottom}')

def panel_layout(page,pane,rows):
    return page.locator(pane).evaluate("""(panel, rows) => {
      const p=panel.getBoundingClientRect();
      const cards=[...panel.querySelectorAll(rows)].map(x=>x.getBoundingClientRect()).filter(x=>x.height);
      return {visiblePanelPx:Math.round(p.height),scrollContentPx:panel.scrollHeight,
          firstRowTopPx:cards.length?Math.round(cards[0].top-p.top):null,
          fullRows:cards.filter(x=>x.top>=p.top&&x.bottom<=p.bottom).length,
          rowHeightPx:cards.length?Math.round(cards[0].height):null,
          directDetails:panel.querySelectorAll(':scope > details').length};
    }""",rows)

def real_pinch_round_trip(page):
    # Same two native CDP pointers as the isolated pinch smoke.
    cdp=page.context.new_cdp_session(page)
    def metrics():
        return page.evaluate("""() => {
          const m=document.querySelector('#map').getBoundingClientRect();
          const v=document.querySelector('#mapwrap').getBoundingClientRect();
          return {l:m.left,t:m.top,w:m.width,h:m.height,x:v.left+v.width/2,y:v.top+v.height/2,scale:visualViewport.scale};
        }""")
    def pinch_at(x,y,start,end):
        def fingers(r):
            return [{'x':x-r,'y':y,'id':1},{'x':x+r,'y':y,'id':2}]
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':fingers(start)})
        for i in range(1,7):
            cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':fingers(start+(end-start)*i/6)})
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    old=metrics(); x,y=old['x'],old['y']
    assert old['h']>0 and abs(old['w']/old['h']-600/680)<.005
    focal=((x-old['l'])/old['w'],(y-old['t'])/old['h'])
    pinch_at(x,y,42,78)
    new=metrics()
    assert new['w']>old['w']*1.5,(old,new)
    assert abs((x-new['l'])/new['w']-focal[0])<.028,(old,new)
    assert abs((y-new['t'])/new['h']-focal[1])<.028,(old,new)
    assert new['scale']==old['scale']==1
    pinch_at(x,y,78,38)
    back=metrics()
    assert abs(back['w']-old['w'])<=2,(old,back)
    expect(page.locator('dialog[open]')).to_have_count(0)
    cdp.detach()

with tempfile.TemporaryDirectory() as d:
    g.P=Path(d)/'save.json'; g.AUDIT=Path(d)/'audit.jsonl'
    qa.setUp()
    update(done=False,houses=0,house_levels=[],wood=2,boards=0)
    with g.NovaHTTPServer(('127.0.0.1',8160),g.H) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        url='http://127.0.0.1:8160'
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch()
                for width,height in ((320,640),(390,844)):
                    qa.setUp()
                    update(done=False,houses=0,house_levels=[],wood=2,boards=6,next_plan=1000)
                    builder=next(q for q in g.s['people'] if q['role']=='строитель')
                    builder.update(cargo_role='строитель',carry=3)
                    g.brain_task=None
                    page=browser.new_page(viewport=dict(width=width,height=height),is_mobile=True,has_touch=True,service_workers='block')
                    errors=[]; page.on('pageerror',lambda e: errors.append(str(e)))
                    page.route("**/*",lambda route: route.continue_() if route.request.url.startswith(url+"/") else route.abort())
                    page.goto(url,wait_until='domcontentloaded')
                    expect(page.locator('#status')).to_contain_text('Пауза')
                    expect(page.locator('#resetzoom')).to_have_text('Сброс вида')
                    expect(page.locator('#observer60-open')).to_have_text('Сводка поселения')
                    page.wait_for_function("""() => {
                      const m=document.querySelector('#map').getBoundingClientRect();
                      return m.width>=document.querySelector('#mapwrap').clientWidth-.5;
                    }""")
                    real_pinch_round_trip(page)
                    assert page.locator('#pane-world #recoverMap').count()==0
                    assert page.locator('#pane-world #ask').count()==0
                    expect(page.locator('#ask')).not_to_be_visible()
                    expect(page.locator('#stockBoards61')).to_have_text('6 склад')
                    expect(page.locator('#stockBoardsRoad61')).to_have_text('3 в пути')
                    expect(page.locator('#stats')).not_to_contain_text('Деревья')
                    assert page.evaluate("""() => document.querySelector('#stats').getBoundingClientRect().bottom
                      <= document.querySelector('#mapwrap').getBoundingClientRect().top+1""")
                    page.locator('#openStores61').tap()
                    expect(page.locator('#pane-work')).to_be_visible()
                    expect(page.locator('#allStores61')).to_have_attribute('open','')
                    expect(page.locator('#db58')).to_contain_text('Доски ×6')
                    assert page.locator('#db58').count()==1
                    page.locator('[data-tab=world]').tap()
                    page.locator('#observer60-open').tap()
                    expect(page.locator('#observer60')).to_be_visible()
                    expect(page.locator('#milestone61')).to_be_visible()
                    expect(page.locator('#milestone61-era')).to_have_text('Сейчас · У истоков')
                    expect(page.locator('#milestone61-next')).to_have_text('Достроить первый дом')
                    expect(page.locator('#milestone61-steps li')).to_have_text([
                        'Не хватает · Каркас','Не хватает · Уложено досок: 0/12'])
                    expect(page.locator('#observer60-project')).not_to_be_visible()
                    update(frame58=True,progress=9)
                    expect(page.locator('#milestone61-steps li')).to_have_text([
                        'Готово · Каркас','Не хватает · Уложено досок: 9/12'])
                    update(done=True,houses=1,house_levels=[1],frame58=False,progress=0)
                    expect(page.locator('#milestone61-era')).to_have_text('Сейчас · Первое поселение')
                    expect(page.locator('#milestone61-next')).to_have_text('Обработка железа и ремёсла')
                    expect(page.locator('#milestone61-steps')).not_to_be_visible()
                    expect(page.locator('#observer60-project')).to_be_visible()
                    page.locator('#observer60-close').tap()
                    update(done=False,houses=0,house_levels=[],frame58=False,progress=0)
                    full=page.locator('#full')
                    full.tap()
                    expect(full).to_have_text('Выйти')
                    expect(page.locator('#screen61-speed')).to_be_visible()
                    expect(page.locator('#stats')).not_to_be_visible()
                    page.wait_for_function('''() => {
                        const wrap=document.querySelector('#mapwrap'), map=document.querySelector('#map');
                        const a=wrap.getBoundingClientRect(), b=map.getBoundingClientRect();
                        return a.height>innerHeight*.82&&b.height>=a.height-.5&&b.width>a.width
                          &&Math.abs(b.width/b.height-600/680)<.005;
                    }''')
                    real_pinch_round_trip(page)
                    scroll=page.locator('#mapwrap')
                    scroll.evaluate('(w)=>{w.scrollLeft=0}')
                    before=scroll.evaluate('(w)=>w.scrollLeft')
                    area=scroll.bounding_box()
                    x=area['x']+area['width']*.76
                    y=area['y']+area['height']*.55
                    cdp=page.context.new_cdp_session(page)
                    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
                    for i in range(1,13):
                        x-=area['width']*.043
                        cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y}]})
                        page.wait_for_timeout(22)
                    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
                    page.wait_for_function('(v)=>document.querySelector("#mapwrap").scrollLeft>v+12',arg=before)
                    # A tap during Chromium's momentum scroll stops the fling instead
                    # of activating its target. Wait for the native swipe to settle.
                    page.evaluate("""() => new Promise(resolve=>{
                      const w=document.querySelector('#mapwrap');
                      let last=w.scrollLeft, stable=performance.now();
                      const frame=(now)=>{
                        if(Math.abs(w.scrollLeft-last)>.25){last=w.scrollLeft;stable=now}
                        if(now-stable>240)resolve();else requestAnimationFrame(frame);
                      };
                      requestAnimationFrame(frame);
                    })""")
                    if screens:page.screenshot(path=str(screens/f'map-{width}.png'))
                    page.locator('#resetzoom').tap()
                    expect(page.locator('#resetzoom')).to_have_text('К поселению')
                    page.wait_for_function('''() => {
                        const w=document.querySelector('#mapwrap').getBoundingClientRect();
                        const m=document.querySelector('#map').getBoundingClientRect();
                        return m.width<=w.width+.5&&m.height<=w.height+.5;
                    }''')
                    full.tap()
                    expect(full).to_have_text('Экран')
                    expect(page.locator('#stats')).to_be_visible()
                    page.locator('#pane-world').evaluate("(e)=>{e.requestFullscreen=()=>Promise.reject(new Error('test fallback'))}")
                    full.tap()
                    expect(full).to_have_text('Выйти')
                    expect(page.locator('#stats')).not_to_be_visible()
                    page.keyboard.press('Escape')
                    expect(full).to_have_text('Экран')
                    expect(page.locator('#resetzoom')).to_have_text('Сброс вида')
                    expect(page.locator('#stats')).to_be_visible()
                    page.locator('[data-tab=work]').click()
                    expect(page.locator('#work')).to_contain_text('Дом № 1')
                    expect(page.locator('#work')).to_contain_text('Каркас ещё не готов')
                    expect(page.locator('#work svg[data-work-art="house"]')).to_have_count(1)
                    assert visible_in_pane(page,'work','#work .waCard61')
                    if screens:page.screenshot(path=str(screens/f'works-{width}.png'))
                    expect(page.locator('#discoverMeta61')).not_to_contain_text('Сегодня')
                    update(known58={'Камень':dict(day=g.s['day']+1,name=g.s['people'][0]['name'])})
                    expect(page.locator('#discoverMeta61')).to_have_text('Сегодня: 1')
                    page.locator('summary').filter(has_text='Открытия').first.click()
                    expect(page.locator('#discover61')).to_contain_text('Камень')
                    update(day=g.s['day']+1)
                    expect(page.locator('#discoverMeta61')).to_have_text('1')
                    with g.lock:
                        g.s['known58']['Ягоды']=dict(day=g.s['day'],name='Лина')
                        g.s['known58']['Грибы']=dict(day=g.s['day'],name='Савр')
                        g.s['stock58'].update({'Ягоды':4,'Грибы':2})
                        g.s['ideas58']['Пробная идея']=dict(place='forest',tool='Пресс',purpose='ремесло',sampled59=False)
                        g.state_cache_at=0
                    expect(page.locator('#discover61')).to_contain_text('на складе 4')
                    expect(page.locator('#ideas58')).to_contain_text('Гипотезы, не проверено: Пробная идея')
                    page.locator('#allStores61').evaluate('(e)=>e.open=true')
                    for key in ('berries','mushrooms','logs'):
                        art=page.locator(f'#db58 svg[data-work-art="{key}"]')
                        expect(art).to_have_count(1)
                        expect(art).to_have_attribute('aria-hidden','true')
                        assert art.bounding_box()['width']<=22
                    assert page.locator('#pane-work').evaluate('node => node.scrollWidth<=node.clientWidth+1')
                    with g.lock:
                        g.gemma_health=('ready','Доступна',time.monotonic())
                        g.generation52.update(success=False,error='',seconds=0)
                        g.state_cache_at=0
                    page.locator('[data-tab=ai]').click()
                    expect(page.locator('#aiActivity61')).to_have_text('Модель на связи')
                    expect(page.locator('#gemmastatus')).to_have_text('Ждём первый ответ')
                    expect(page.locator('#aiConnectionJump61')).not_to_be_visible()
                    expect(page.locator('#master')).to_contain_text('Принятого плана пока нет')
                    assert visible_in_pane(page,'ai','#master')
                    expect(page.locator('#aiDiagnostics61')).not_to_have_attribute('open','')
                    expect(page.locator('#sync53')).not_to_be_visible()
                    with g.lock:
                        g.generation52.update(success=True,error='',seconds=.1)
                        g.state_cache_at=0
                    expect(page.locator('#gemmastatus')).to_have_text('Модель уже ответила.')
                    expect(page.locator('#master')).not_to_contain_text('Ответ принят')
                    with g.lock:
                        g.gemma_health=('offline','Нет ответа от порта 8090',time.monotonic())
                        g.state_cache_at=0
                    expect(page.locator('#aiActivity61')).to_have_text('Модель не на связи')
                    page.locator('#aiConnectionJump61').tap()
                    expect(page.locator('#aiConnection61')).to_have_attribute('open','')
                    expect(page.get_by_role('button',name='Проверить генерацию')).to_be_visible()
                    expect(page.locator('a[href="/ai-audit"]')).not_to_be_visible()
                    page.locator('#manualRequest61 > summary').click()
                    expect(page.locator('#ask')).to_be_visible()
                    with page.expect_response(lambda r:r.url.endswith('/ask') and r.request.method=='POST') as manual:
                        page.locator('#ask').click()
                    assert manual.value.ok,manual.value.status
                    expect(page.locator('#reply')).to_contain_text('Просьба передана')
                    page.locator('#aiDiagnostics61 > summary').click()
                    qa.setUp()
                    with g.lock:
                        g.gemma_health=('ready','Доступна',time.monotonic())
                        qa.submit('Снабжение','Доставить еду','По профессии')
                        farmer=next(q for q in g.s['people'] if q['role']=='фермер')
                        farmer.update(carry=5,cargo_role='фермер')
                        before=copy.deepcopy(g.s)
                        g.apply(farmer,'supply','Доставить еду')
                        g.record_effects(before,'supply',farmer)
                        assert g.s['director']['effects']['еда доставлена']==5
                        g.state_cache_at=0
                    expect(page.locator('#master')).to_contain_text('Доставлено еды: 5')
                    expect(page.locator('#master')).to_contain_text('Ответ принят')
                    expect(page.locator('#master')).not_to_contain_text('+5')
                    expect(page.locator('#aiConnectionJump61')).not_to_be_visible()
                    expect(page.locator('#master')).to_contain_text('Снабжение')
                    page.locator('#pane-ai').evaluate('(e)=>e.scrollTop=0')
                    ai_layout=panel_layout(page,'#pane-ai',':scope > section')
                    print('LAYOUT',width,'AI',ai_layout,flush=True)
                    assert ai_layout['directDetails']==1 and ai_layout['scrollContentPx']<=ai_layout['visiblePanelPx']+1,ai_layout
                    assert visible_in_pane(page,'ai','.waResult61')
                    if screens:page.screenshot(path=str(screens/f'ai-{width}.png'))
                    page.locator('#aiDiagnostics61 > summary').tap()
                    page.locator('#planDetails61 > summary').tap()
                    expect(page.locator('#planDetails61')).to_have_attribute('open','')
                    update(boards=6)
                    expect(page.locator('#planDetails61')).to_have_attribute('open','')
                    page.locator('#aiDiagnostics61 > summary').tap()
                    update(clock_hours=g.s['director']['until53'])
                    expect(page.locator('#master')).to_contain_text('По прошлому плану')
                    expect(page.locator('#master')).not_to_contain_text('Ответ принят')
                    page.locator('#aiDiagnostics61 > summary').click()
                    expect(page.locator('#planDetailsBody61')).to_contain_text('НЕ АКТИВЕН')
                    with page.expect_response(lambda r:r.url.endswith('/gemma') and r.request.method=='POST') as change:
                        page.locator('#gemmatoggle').click()
                    assert change.value.ok, change.value.status
                    expect(page.locator('#aiActivity61')).to_have_text('Модель выключена')
                    expect(page.locator('#master')).to_contain_text('Принятого плана пока нет')
                    page.locator('#aiExports61 > summary').tap()
                    expect(page.get_by_role('link',name='Скачать журнал ответов Gemma')).to_be_visible()
                    expect(page.locator('#aiDiagnostics61 a[href="/ai-audit"]')).to_be_visible()
                    expect(page.locator('#aiDiagnostics61 a[href="/report"]')).to_be_visible()
                    page.locator('#aiDiagnostics61 summary').filter(has_text='Тесты в отдельном мире').click()
                    expect(page.get_by_role('link',name='Открыть результат теста')).to_have_attribute('href','/test')
                    technical='180 · Gemma · технический ответ без события'
                    built='2 · По плану · Савр — Строить · Дом готов (план №1 · строительство)'
                    update(log=[technical,built,'Открытие · Горы · найдено 3','Ночь: волков замечено 2',
                               'День 4 · Семья ждёт ребёнка · Лина и Савр'])
                    page.locator('[data-tab=mind]').tap()
                    overview=page.locator('#journal61-events')
                    expect(overview).to_contain_text('Новый дом готов')
                    expect(overview).to_contain_text('Горы')
                    expect(overview).to_contain_text('У поселения замечены волки')
                    expect(overview.locator('.j61-date')).to_have_text(['Без указанного дня','День 4'])
                    expect(overview).not_to_contain_text(technical)
                    expect(page.locator('#journal61-all')).not_to_have_attribute('open','')
                    expect(page.locator('#journal61-mind')).not_to_have_attribute('open','')
                    if screens:page.screenshot(path=str(screens/f'journal-{width}.png'))
                    page.locator('#journal61-all > summary').tap()
                    expect(page.locator('#log')).to_contain_text(technical)
                    expect(page.locator('#log')).to_contain_text(built)
                    page.locator('#filter').select_option('important')
                    expect(page.locator('#log')).not_to_contain_text(technical)
                    expect(page.locator('#log')).to_contain_text(built)
                    page.locator('#journal61-mind > summary').tap()
                    expect(page.locator('#journal61-mind a[href="/mind"]')).to_be_visible()
                    for export in ('/mind','/report','/ai-audit','/test'):
                        result=page.request.get(url+export)
                        assert result.ok and result.headers['content-type'].startswith('text/plain'), (export,result.status)
                    with g.lock:
                        residents=copy.deepcopy(g.s['people'])
                        template=next(q for q in residents if q['role']=='фермер')
                        builder=next(q for q in residents if q['role']=='строитель')
                        builder.update(action='Уложить доски',acted49='14:20',day_off=False,carry=0)
                        seed=copy.deepcopy(builder)
                        for i in range(5,22):
                            newcomer=copy.deepcopy(seed if i==20 else template)
                            newcomer.update(id=96+i,name=f'Проверка {i}',age=31,home=None,parents=[],
                                            partner=None,mentor=None,carry=0,action='Спать дома' if i==20 else 'Доставил еду')
                            residents.append(newcomer)
                        toren=next(q for q in residents if q['id']==0)
                        toren.update(action='Доставил брёвна',acted49='13:20',last_reason='Правила · склад ждёт древесину',
                                     hunger=58,energy=54,memory=['Доставлены брёвна'])
                        toren['skill'].update({'Порог А':19.9,'Порог Б':20,'Порог В':40,'Порог Г':75})
                        residents[-1].update(age=10,role='ученик',specialty='ученик',parents=[0],
                                             birth_day=1,action='ожидает',memory=[],acted49='',skill={})
                        update(people=residents[:-1],boards=0,frame58=True,done=False,houses=0,house_levels=[],food=20,gemma_enabled=True)
                        qa.submit('Снабжение','Доставить еду','По профессии')
                        g.active=dict(i=0,label='Несёт новый груз',x=110,y=110,dest='mill',source='Правила')
                        g.state_cache_at=0
                    page.locator('[data-tab=people]').tap()
                    cards=page.locator('#pane-people .person')
                    expect(cards).to_have_count(20)
                    update(people=residents)
                    expect(cards).to_have_count(21)
                    resident_layout=panel_layout(page,'#pane-people','.person')
                    print('LAYOUT',width,'RESIDENTS',resident_layout,flush=True)
                    assert resident_layout['firstRowTopPx']<145 and resident_layout['rowHeightPx']>=44,resident_layout
                    assert resident_layout['directDetails']==1,resident_layout
                    expect(page.locator('#residentfilters61')).not_to_have_attribute('open','')
                    expect(page.locator('#residentfilters61 > summary')).to_have_text('Семьи и поколения')
                    page.locator('#residentfilters61 > summary').tap()
                    expect(page.locator('#peoplesort')).to_be_visible()
                    page.locator('#generationgroup > summary').tap()
                    expect(page.locator('#birth_rate')).to_be_visible()
                    new_rate='2' if page.locator('#birth_rate').input_value()=='0' else '0'
                    with page.expect_response(lambda r:r.url.endswith('/birth_rate') and r.request.method=='POST') as birth:
                        page.locator('#birth_rate').select_option(new_rate)
                    assert birth.value.ok,birth.value.status
                    page.locator('#residentfilters61 > summary').tap()
                    expect(page.locator('#pane-people svg[data-portrait="toren"]')).to_have_count(1)
                    expect(page.locator('#pane-people .person svg[data-portrait]')).to_have_count(21)
                    page.locator('#pane-people .person:has(svg[data-portrait="toren"])').tap()
                    expect(page.locator('#edit')).to_be_visible()
                    expect(page.locator('#name')).to_have_text('Торен')
                    expect(page.locator('#residentPortrait61 svg')).to_have_attribute('data-portrait','toren')
                    expect(page.locator('#residenttask')).to_contain_text('Поручение:')
                    expect(page.locator('#residenttask')).not_to_contain_text('Поручение: Нет')
                    expect(page.locator('#residenttask')).to_contain_text('Выполняет: Несёт новый груз')
                    expect(page.locator('#residenttask')).to_contain_text('Последнее действие: Доставил брёвна')
                    expect(page.locator('#residenttask')).to_contain_text('Почему тогда: Правила · склад ждёт древесину')
                    expect(page.locator('#details .vital').filter(has_text='Голод')).to_contain_text('58%')
                    expect(page.locator('#details .vital').filter(has_text='Силы')).to_contain_text('54%')
                    expect(page.locator('#residentbody > details')).to_have_count(2)
                    expect(page.locator('#residentSkills61')).not_to_have_attribute('open','')
                    expect(page.locator('#residentLife61')).not_to_have_attribute('open','')
                    first_view=page.locator('#residentbody').evaluate("""b => {
                      const body=b.getBoundingClientRect();
                      return {viewport:b.clientHeight, content:b.scrollHeight,
                          statsVisible:document.querySelector('#details').getBoundingClientRect().bottom<=body.bottom+1,
                          foldsVisible:document.querySelector('#residentLife61').getBoundingClientRect().bottom<=body.bottom+1};
                      }""")
                    print('LAYOUT',width,'CARD',first_view,flush=True)
                    assert first_view['statsVisible'] and first_view['foldsVisible'],first_view
                    if screens:page.screenshot(path=str(screens/f'resident-{width}.png'))
                    page.locator('#residentSkills61 > summary').tap()
                    expect(page.locator('#residentfamily')).to_contain_text('Дети: Проверка 21')
                    expect(page.locator('#residentskills')).to_be_visible()
                    snapshot=page.request.get(url+'/state').json()
                    assert snapshot['skill_ranks61']==[[0,'Новичок'],[20,'Ученик'],[40,'Умелец'],[75,'Мастер']]
                    saved_points=next(q['skill'] for q in snapshot['people'] if q['id']==0)
                    for name,points,rank in [('Порог А','19,9','Новичок'),('Порог Б','20','Ученик'),
                                             ('Порог В','40','Умелец'),('Порог Г','75','Мастер')]:
                        row=page.locator('#residentskills .residentSkill61').filter(has_text=name)
                        expect(row.locator('.skillPoints61')).to_have_text(points+' балл.')
                        expect(row.locator('.skillRank61')).to_have_text(rank)
                    expect(page.locator('#residentSkillRanks61')).to_contain_text('Мастер с 75')
                    after_read=page.request.get(url+'/state').json()
                    assert next(q['skill'] for q in after_read['people'] if q['id']==0)==saved_points
                    with g.lock:
                        toren['skill']['Порог А']=20
                        g.state_cache_at=0
                    row=page.locator('#residentskills .residentSkill61').filter(has_text='Порог А')
                    expect(row.locator('.skillPoints61')).to_have_text('20 балл.')
                    expect(row.locator('.skillRank61')).to_have_text('Ученик')
                    page.locator('#residentSkills61 > summary').tap()
                    page.locator('#residentLife61 > summary').tap()
                    expect(page.locator('#memory')).to_contain_text('Доставлены брёвна')
                    expect(page.locator('#threshold')).to_contain_text('не меняет правила голода, сна или отдыха')
                    old_text=page.locator('#profile').input_value()
                    expect(page.locator('#residentProfile61')).to_have_text(old_text)
                    edited='Собирай древесину по действующему поручению.'
                    page.locator('#profile').fill(edited)
                    page.locator('#style').select_option('careful')
                    with page.expect_response(lambda r:r.url.endswith('/profile') and r.request.method=='POST') as profile:
                        page.locator('#save').tap()
                    assert profile.value.ok,profile.value.status
                    expect(page.locator('#residentProfile61')).to_have_text(edited)
                    page.locator('#close').tap()
                    with g.lock:
                        g.active=None
                        g.state_cache_at=0
                    page.locator('#peoplequery').fill('Проверка 21')
                    expect(cards).to_have_count(1)
                    expect(cards.first).to_contain_text('Проверка 21')
                    cards.first.tap()
                    expect(page.locator('#edit')).to_be_visible()
                    expect(page.locator('#name')).to_have_text('Проверка 21')
                    expect(page.locator('#residentPortrait61 svg')).to_have_attribute('data-portrait','sprout')
                    expect(page.locator('#residenttask')).to_contain_text('Пока не записано')
                    expect(page.locator('#residentSkillRanks61')).not_to_be_visible()
                    page.locator('#residentSkills61 > summary').tap()
                    expect(page.locator('#residentskills')).to_contain_text('Навыков пока нет')
                    expect(page.locator('#residentskills .skillRank61')).to_have_count(0)
                    page.locator('#residentSkills61 > summary').tap()
                    page.locator('#residentLife61 > summary').tap()
                    expect(page.locator('#memory')).to_contain_text('Пока нет записей')
                    page.locator('#close').tap()
                    page.locator('#peoplequery').fill('Проверка 18')
                    expect(cards).to_have_count(1)
                    cards.first.tap()
                    expect(page.locator('#residentPortrait61 svg')).to_have_attribute('data-portrait','grain')
                    page.locator('#close').tap()
                    page.locator('#peoplequery').fill('')
                    page.locator('#peoplestatus').select_option('blocked')
                    expect(cards).to_have_count(1)
                    expect(cards.first).to_contain_text('Жду доски с лесопилки')
                    expect(cards.first).not_to_contain_text('Проверка 20')
                    page.locator('[data-tab=more]').tap()
                    expect(page.locator('#pane-more #recoverMap')).to_have_text('Восстановить карту')
                    page.locator('#recoverMap').tap()
                    expect(page.locator('#quality')).to_have_value('eco')
                    assert page.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
                    assert not errors,errors
                    print(f'{width}x{height}: milestones, stock and catalog, fullscreen and Escape, native pinch and pan, Works artwork, truthful AI, Journal, resident portraits/cards/ranks, recovery and HTTP exports passed')
                    page.close()
                browser.close()
        finally:
            server.shutdown(); thread.join()
