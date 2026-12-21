"""State-based A03 checks with no game save or default user directory."""
import argparse
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from unittest.mock import patch

from assemble import build, HERE

# A02's scenario and touch regression are reused against this candidate.
sys.path.insert(1, str(HERE.parent/'A02'))
from test_plot import expose, scenario, mobile


def villages(g):
    # Start at the default reset, then exercise deliveries and real completion
    # code with synthetic supplies and explicitly assigned projects.
    g.s = s = g.load(reset=True)
    s['gemma_enabled'] = False
    states = {}
    def snap(label):
        states[label] = copy.deepcopy(s)
    def act(name):
        p = s['people'][3]
        place = 'mill' if name == 'take' else 'site'
        x,y = g.places[place]
        p.update(x=x,y=y,where=place)
        g.apply(p,name,name)
    def deliver(n):
        g.add58('Доски', n)
        while s['boards']:
            before = s['boards']
            act('take')
            act('build')
            assert s['boards'] < before
        assert not s['people'][3]['carry']

    snap('start')
    s['stock58']['Топор'] = 1
    for i in range(4):
        if i:
            act('expand')
        for key,n in g.recipe58('Каркас').items():
            g.add58(key,n)
        act('field:создать:Каркас')
        assert s['frame58'] and s['houses'] == i
        snap('frame'+str(i))
        deliver(12)
        assert s['houses'] == i+1 and not s['frame58']
        snap('house'+str(i))
    act('plan_fence')
    deliver(8)
    snap('half')
    deliver(8)
    assert s['fence']==16 and not s['gate']
    snap('perimeter')
    deliver(4)
    assert s['gate'] and not s['gate_closed']
    snap('gate')
    for i in range(4):
        g.start_housing61(('floor',i),'Тест')
        deliver(8)
        assert s['house_levels'][i] == 2
        snap('floor'+str(i))
    s['community_build']=dict(kind='floor',level=3,home=1,cost=12,progress=0,name='Дом № 2')
    deliver(8)
    assert s['house_levels'][1]==2
    snap('pending')
    deliver(4)
    assert s['house_levels']==[2,3,2,2]
    snap('tower')
    for site,(kind,cost) in {'Школа':('school',8),**g.BUILD50}.items():
        s['community_build']=dict(kind=kind,cost=cost,name=site,progress=0)
        deliver(cost)
        snap(kind)
    assert s['school'] and set(s['sites50'])=={'storehouse','yard'}
    s['trees']=18
    snap('logging')
    def tech(key,done=True):
        project=dict(g.tech_recipe(key),id=3,progress=0,done=done,goal='Тест')
        s['projects'].append(project)
        return project
    tech('seed')
    tech('watch')
    tech('reinforce')
    snap('no-extra-structures')
    tech('irrigation')
    snap('irrigated')
    tech('store')
    snap('barn')
    tech('cart')
    tech('saw')
    s['regions']['river']['found']=True
    mill=tech('wheel_mill52',False)
    snap('river')
    mill['done']=True
    snap('town')
    mill['archived']=True
    snap('archived')
    mill['archived']=False
    snap('restored')
    s['gate_closed']=True
    snap('closed')
    s.update(threat=1, clock_hours=18, fire=0, watch=0)
    # This fixture includes reinforce. Select the unblocked raid for the hit test.
    with patch.object(g.random,'random',return_value=.75):
        g.clock_boundary(18,False)
    assert s['damage']==1
    snap('broken')
    deliver(1)
    assert not s['damage']
    snap('repaired')
    return states


def browser_checks(g, states, url, screens):
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for width,height in ((360,720),(412,915)):
            expose(g,states['start'])
            page=browser.new_page(viewport=dict(width=width,height=height),
                                  has_touch=True,is_mobile=True,service_workers='block')
            errors=[]
            def offline(route):
                if route.request.url.startswith(url+'/'):
                    route.continue_()
                else:
                    errors.append(route.request.url[:80])
                    route.abort()
            page.route('**/*',offline)
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.goto(url,wait_until='domcontentloaded')
            page.wait_for_function('() => !!canvas.dataset.a03 && canvas.dataset.a03!=="fallback"')
            assert page.evaluate('!labelsEnabled && !screen61 && zoom===1')
            assert page.evaluate("getComputedStyle($('mapwrap')).backgroundImage.startsWith('url(')")
            camera=page.locator('#map').bounding_box()
            def pixels():
                return page.evaluate("""() => {
                    const c=document.createElement('canvas'); c.width=600; c.height=680;
                    c.getContext('2d').drawImage(ground,0,0,600,680);
                    return c.toDataURL();
                }""")
            last=None
            walls={}
            for label,s in states.items():
                expose(g,s)
                page.evaluate('refresh()')
                expected=dict(homes=s['house_levels'],frame=s['houses'] if s['frame58'] else -1,
                              built=(['school'] if s['school'] else [])+s['sites50'],
                              fence=s['fence'],gate=s['gate'],closed=s['gate'] and s['gate_closed'],
                              damaged=s['damage'],trees=s['trees'],river=s['regions']['river']['found'],
                              water=g.tech_active('wheel_mill52'),barn=g.tech_active('store'),
                              irrigated=g.tech_active('irrigation'))
                page.wait_for_function("""([expected,progress,n])=>{
                    const a=JSON.parse(canvas.dataset.a03);
                    return state.projects.length===n && Object.keys(expected).every(k=>JSON.stringify(a[k])===JSON.stringify(expected[k]))
                        &&(state.community_build?.progress||0)===progress;
                }""",arg=[expected,(s['community_build'] or {}).get('progress',0),len(s['projects'])])
                assert page.locator('#map').bounding_box()==camera,label
                digest=sha256(pixels().encode()).hexdigest()
                assert (last==digest)==(label in ('pending','no-extra-structures')),label
                last=digest
                if label in ('closed','broken','repaired'):
                    walls[label]=digest
                if label in ('start','town'):
                    page.wait_for_function('() => mapPeople.length===4 && mapPeople.every(p=>!p.walking)')
                    if width==412:
                        # Verify the bottom strip has actual scenery, not a flat fill.
                        assert page.evaluate("""async () => {
                            const img=new Image();
                            img.src=getComputedStyle($('mapwrap')).backgroundImage.slice(5,-2);
                            await img.decode();
                            const c=document.createElement('canvas');c.width=600;c.height=1;
                            const ctx=c.getContext('2d');ctx.drawImage(img,0,-921);
                            const data=ctx.getImageData(0,0,600,1).data;
                            const green=data.filter((_,idx)=>idx%4===1);
                            return Math.max(...green)-Math.min(...green)>15
                        }""")
                    if screens:
                        page.screenshot(path=str(screens/f'{label}-{width}.png'))
                        page.locator('#map').screenshot(path=str(screens/f'map-{label}-{width}.png'))
                if label=='town':
                    for x,y,i in [(437,245,1),(345,255,2),(230,224,3),(480,180,4)]:
                        page.touchscreen.tap(camera['x']+x*camera['width']/600,
                                             camera['y']+y*camera['height']/680)
                        expect(page.locator('#houseinfo')).to_be_visible()
                        expect(page.locator('#housetitle')).to_contain_text('Дом '+str(i))
                        page.locator('#houseinfo button').tap()
            assert walls['closed']==walls['repaired']!=walls['broken']
            assert not errors,errors
            print('PASS',width,height,'ordinary portrait',camera,'states',len(states),'4 home taps, offline')
            page.close()
        browser.close()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--chromium',action='store_true')
    parser.add_argument('--screens',type=Path)
    args=parser.parse_args()
    if args.screens:
        args.screens.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        os.environ['HOME']=folder
        source=Path(folder)/'game.py'
        source.write_bytes(build())
        print('SHA256',sha256(source.read_bytes()).hexdigest(),'bytes',source.stat().st_size)
        g, scenes=scenario(source)
        states=villages(g)
        for name,s in states.items():
            expose(g,s)
            view=g.view()
            assert all(view[k]==s[k] for k in ('houses','frame58','house_levels','fence','damage','sites50','school'))
            print(name,view['house_levels'],view['fence'],view['damage'])
        if args.chromium:
            with g.NovaHTTPServer(('127.0.0.1',0),g.H) as server:
                url='http://127.0.0.1:'+str(server.server_port)
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                try:
                    browser_checks(g,states,url,args.screens)
                    mobile(g,scenes,url)
                finally:
                    server.shutdown()
                    thread.join()


if __name__=='__main__':
    main()
