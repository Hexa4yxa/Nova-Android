"""Disposable 0.62 game, genuine actions, save reload and optional touch Chromium."""
import argparse
import copy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
from urllib.request import urlopen

from assemble import build


def scenario(source):
    def boot():
        spec = importlib.util.spec_from_file_location("game_a02", source)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        assert mod.P.parent == source.parent
        return mod

    g = boot()
    assert not g.loaded_save62
    scenes = []
    g.s.update(gemma_enabled=False, wood=6, boards=12, food=110)
    g.s['stock58']['Топор'] = 1

    def snapshot(label, stage, fence='absent'):
        scenes.append((label, stage, fence, copy.deepcopy(g.s)))

    def act(name, place='site'):
        person = g.s['people'][3]
        x, y = g.places[place]
        person.update(x=x, y=y, where=place)
        return g.apply(person, name, name)

    def restart():
        nonlocal g
        keys = 'frame58 progress houses house_levels done boards fence damage'.split()
        old = [copy.deepcopy(g.s[k]) for k in keys]
        g.save()
        g = boot()
        assert g.loaded_save62 and [g.s[k] for k in keys] == old

    assert not (g.s['houses'] or g.s['progress'] or g.s['frame58'])
    snapshot('empty', 'empty')
    act('field:создать:Каркас')
    assert g.s['frame58'] and g.s['wood'] == g.s['progress'] == 0
    snapshot('frame', 'frame')
    for placed in (4, 8, 12):
        act('take', 'mill')
        assert g.s['people'][3]['carry'] == 4 and g.s['boards'] == 12-placed
        assert g.s['progress'] == placed-4 and not g.s['houses']
        if placed == 4:
            snapshot('delivery', 'frame')
        act('build')
        assert not g.s['people'][3]['carry']
        if placed < 12:
            assert g.s['progress'] == placed and not g.s['houses']
            if placed == 4:
                restart()
            snapshot('laid'+str(placed), 'frame')
    assert g.s['houses'] == 1 and g.s['house_levels'][0] == 1 and g.s['done']
    assert not g.s['frame58'] and not g.s['progress']
    snapshot('house', 'house')
    # Independent fixture for a full defended perimeter. Damage and repair
    # are produced by the real boundary and actions, never by the renderer.
    g.s.update(defense=True, fence=16, gate=True, gate_closed=True,
               fire=0, watch=0, threat=1, boards=1, clock_hours=18)
    assert g.s['damage'] == 0
    snapshot('intact', 'house', 'intact')
    g.clock_boundary(18, False)
    assert g.s['damage'] == 1
    snapshot('hit', 'house', 'broken')
    restart()
    snapshot('reload', 'house', 'broken')
    act('take', 'mill')
    assert g.s['people'][3]['carry'] == 1 and g.s['damage'] == 1
    act('build')
    assert g.s['damage'] == g.s['boards'] == g.s['people'][3]['carry'] == 0
    snapshot('fixed', 'house', 'intact')
    return g, scenes


def expose(g, world):
    with g.lock:
        g.s = copy.deepcopy(world)
        g.state_cache = None
        g.state_cache_at = 0


def mobile(g, scenes, url):
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height in ((360, 720), (412, 915)):
            expose(g, scenes[0][3])
            page = browser.new_page(viewport=dict(width=width, height=height),
                                    is_mobile=True, has_touch=True, service_workers='block')
            errors = []
            page.on('pageerror', lambda err: errors.append(str(err)))
            def local(route):
                if route.request.url.startswith(url+'/'):
                    route.continue_()
                else:
                    errors.append(route.request.url[:80])
                    route.abort()
            page.route('**/*', local)
            page.goto(url, wait_until='domcontentloaded')
            expect(page.locator('#map')).to_have_attribute('data-a02', 'empty', timeout=15000)
            page.locator('#full').tap()
            expect(page.locator('#full')).to_have_text('Выйти')
            page.locator('#resetzoom').tap()
            expect(page.locator('#resetzoom')).to_have_text('К поселению')
            page.wait_for_function("""() => {
                const w=$('mapwrap').getBoundingClientRect(), m=canvas.getBoundingClientRect();
                return m.width<=w.width+.5 && m.height<=w.height+.5;
            }""")
            def tap(x, y):
                r = page.locator('#map').bounding_box()
                page.touchscreen.tap(r['x']+x*r['width']/600, r['y']+y*r['height']/680)
            def pixels(x, y, w, h):
                return page.evaluate("""([x,y,w,h])=>{
                    const z=ground.width/600, c=document.createElement('canvas');
                    c.width=w*z;c.height=h*z;
                    c.getContext('2d').drawImage(ground,-x*z,-y*z);
                    return c.toDataURL();
                }""", [x, y, w, h])
            camera = page.locator('#map').bounding_box()
            plots, walls = {}, {}
            for label, stage, fence, world in scenes:
                expose(g, world)
                page.evaluate('refresh()')
                page.wait_for_function("""([a,b,p,c]) => canvas.dataset.a02===a &&
                    canvas.dataset.a02Fence===b && state.progress===p && state.people[3].carry===c""",
                    arg=[stage, fence, world['progress'], world['people'][3]['carry']])
                assert page.locator('#map').bounding_box() == camera, label
                plots[label] = pixels(415, 215, 90, 75)
                walls[label] = pixels(430, 318, 115, 32)
                if label == 'house':
                    page.wait_for_function("""() => mapPeople.some(v=>v.p.id===3 &&
                        Math.abs(v.x-467)<2 && Math.abs(v.y-299)<2) && performance.now()>mapSilentTap61""")
                    tap(467, 292)
                    expect(page.locator('#edit')).to_be_visible()
                    assert page.evaluate('editing===3')
                    expect(page.locator('#houseinfo')).not_to_be_visible()
                    page.locator('#close').tap()
                    tap(438, 247)
                    expect(page.locator('#housetitle')).to_contain_text('Дом 1')
                    expect(page.locator('#houseinfo')).to_be_visible()
                    page.locator('#houseinfo button').tap()
            assert len({plots[k] for k in ('empty', 'frame', 'house')}) == 3
            assert plots['frame'] == plots['delivery'] == plots['laid4'] == plots['laid8']
            assert walls['intact'] != walls['hit'] == walls['reload']
            assert walls['fixed'] == walls['intact']
            assert not errors, errors
            page.close()
            print('PASS', width, height, 'fixed camera, pixels, touch priority, local requests')
        browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--chromium', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        os.environ['HOME'] = folder
        source = Path(folder)/'game.py'
        source.write_bytes(build())
        print('Candidate SHA256', sha256(source.read_bytes()).hexdigest())
        g, scenes = scenario(source)
        with g.NovaHTTPServer(('127.0.0.1', 0), g.H) as server:
            url = 'http://127.0.0.1:'+str(server.server_port)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for label, stage, fence, world in scenes:
                    expose(g, world)
                    with urlopen(url+'/state', timeout=5) as response:
                        state = json.load(response)
                    for key in ('frame58','progress','houses','house_levels','damage','fence'):
                        assert state[key] == world[key], (label, key)
                    print(label, stage, state['progress'], fence, state['damage'])
                if args.chromium:
                    mobile(g, scenes, url)
            finally:
                server.shutdown()
                thread.join()


if __name__ == '__main__':
    main()
