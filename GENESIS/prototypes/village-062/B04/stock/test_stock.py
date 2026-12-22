"""Render a B03 control and a stock-only preview with identical temporary worlds."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch


def fixture(path):
    random.seed(31)
    spec = importlib.util.spec_from_file_location('stock_test', path)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    assert not g.loaded_save62
    g.s.update(gemma_enabled=False, stock58={}, known58={})
    for field in g.BASE58.values():
        g.s[field] = 0
    p = g.s['people'][0]
    frames = {}
    def snap(key):
        frames[key] = deepcopy(g.s)
    snap('empty')
    for item in ('Ягоды', 'Грибы'):
        g.do58(p, 'field:искать:' + item)
        g.do58(p, 'field:добыть:' + item)
        assert g.qty58(item) == 0 and p['carry'] == 3
        snap('carrying-' + item)
        g.do58(p, 'unload58')
        assert g.qty58(item) == 3 and not p['carry']
        snap('delivered-' + item)
    assert g.s['food'] == 6
    # Supply non-food reference rows on both copies to verify unchanged logs.
    g.s.update(wood=7, boards=4, ore=1, iron=2, knowledge=5)
    snap('full')
    for left in range(5, -1, -1):
        g.apply(p, 'eat', 'Поесть')
        assert g.s['food'] == left
        assert g.qty58('Грибы') == max(0, left-3)
        assert g.qty58('Ягоды') == min(3, left)
        snap('food-' + str(left))
    return g, frames


def browser_checks(browser, g, frames, url, label, width, height, out):
    page = browser.new_page(viewport=dict(width=width, height=height), is_mobile=True,
                            has_touch=True, service_workers='block')
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    def offline(route):
        if route.request.url.startswith(url+'/'):
            route.continue_()
        else:
            errors.append(route.request.url[:80])
            route.abort()
    page.route('**/*', offline)
    stock = page.locator('#db58')
    def show(key, initial=False):
        with g.lock:
            g.s = deepcopy(frames[key])
            g.state_cache_at = 0
            g.state_cache = None
            rows = g.db58()
        if initial:
            page.goto(url, wait_until='domcontentloaded')
            page.wait_for_function('() => !!state && state.db58')
            page.locator('#openStores61').tap()
        else:
            page.evaluate('refresh()')
        if label == 'after':
            rows = [r for r in rows if int(r.split(' ×', 1)[1].split(' · ')[0]) > 0] or ['Склад пуст']
        page.wait_for_function("""rows => JSON.stringify(Array.from(document.querySelectorAll('#db58 p'),
            x=>x.textContent))===JSON.stringify(rows)""", arg=rows, timeout=6000)
        assert stock.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        return rows

    data = show('full', True)
    for kind in ('berries','mushrooms'):
        svg = page.locator('#db58 svg[data-work-art="'+kind+'"]')
        assert svg.count() == 1 and svg.bounding_box()['width'] == 21
        if label == 'after':
            assert svg.locator('image').count() == 1
            page.evaluate("""async key => {
              const icon = document.querySelector('#db58 [data-work-art="'+key+'"] image');
              const i = new Image(); i.src = icon.getAttribute('href'); await i.decode();
              if(i.naturalWidth!==84 || i.naturalHeight!==84) throw Error('Bad art');
            }""",kind)
    logs = page.locator('#db58 [data-work-art="logs"]').evaluate('s=>s.outerHTML')
    page.locator('#allStores61').evaluate("s=>s.scrollIntoView({block:'start'})")
    page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
    size = stock.bounding_box()['height']
    page.screenshot(path=out/f'{label}-{width}.png')
    if label == 'after':
        for key in frames:
            show(key)
            for kind, item in [('berries','Ягоды'),('mushrooms','Грибы')]:
                assert stock.locator('[data-work-art="'+kind+'"]').count() == int(g.qty58(item)>0)
        assert show('empty') == ['Склад пуст']
    assert not errors, errors
    page.close()
    print('PASS', label, width, height, 'stock height', size, 'offline', flush=True)
    return data, size, logs


def main():
    paths = [Path(x).resolve() for x in sys.argv[1:3]]
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for path in paths:
        with TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp):
            g, frames = fixture(path)
            print(path.name, sha256(path.read_bytes()).hexdigest(), len(frames), 'states')
    if '--engine-only' in sys.argv:
        return
    from playwright.sync_api import sync_playwright
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for label, path in zip(('before','after'), paths):
            with TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp):
                g, frames = fixture(path)
                with g.NovaHTTPServer(('127.0.0.1',0),g.H) as server:
                    thread = Thread(target=server.serve_forever, daemon=True)
                    thread.start()
                    try:
                        for width, height in ((360,720),(412,915)):
                            result = browser_checks(browser,g,frames,
                                f'http://127.0.0.1:{server.server_port}',label,width,height,out)
                            if label == 'before':
                                results[width] = result
                            else:
                                old = results[width]
                                assert result[0] == old[0] and result[2] == old[2]
                                assert result[1] <= old[1], (result[1], old[1])
                    finally:
                        server.shutdown()
                        thread.join()
        browser.close()
    print('PASS identical counts and logs, no extra height, delivery, consumption, empty stock')


if __name__ == '__main__':
    main()
