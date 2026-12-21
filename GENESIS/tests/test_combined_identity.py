from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import urlopen
import json, os, subprocess, sys

path=Path(sys.argv[1]).resolve()
with TemporaryDirectory(prefix='nova62-build-') as home:
    os.environ['HOME']=home
    metadata=json.loads(subprocess.check_output([sys.executable,str(path),'--build-info'],text=True))
    assert metadata==dict(version='0.62',build='B03',archive='NOVA_GENESIS_062_B03.zip')
    assert not list(Path(home).iterdir()), 'Build metadata must not touch user files'
    spec=spec_from_file_location('nova62',path)
    game=module_from_spec(spec);spec.loader.exec_module(game)
    with game.NovaHTTPServer(('127.0.0.1',0),game.H) as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            base=f'http://127.0.0.1:{server.server_address[1]}'
            get=lambda url:urlopen(base+url,timeout=5).read().decode()
            health=json.loads(get('/health'))
            assert all(health[k]==v for k,v in metadata.items())
            html=get('/')
            assert html.count('id="buildBadge62">v0.62 · B03</small>')==1
            assert '__NOVA_BUILD__' not in html and 'id="whatsNew62"' in html
            assert json.loads(get('/state'))['turn']==game.s['turn']
            if '--chromium' in sys.argv:
                from playwright.sync_api import sync_playwright
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(args=['--no-sandbox'])
                    for width,height in [(320,640),(360,720),(390,844)]:
                        page=browser.new_page(viewport=dict(width=width,height=height),has_touch=True,is_mobile=True)
                        page.goto(base)
                        badge=page.locator('#buildBadge62');badge.wait_for()
                        assert badge.inner_text()=='v0.62 · B03'
                        assert badge.bounding_box()['y']<60
                        page.wait_for_function("document.getElementById('version').textContent.includes(' / Д')")
                        assert badge.inner_text()=='v0.62 · B03' and not page.locator('#version').inner_text().startswith('v0.62')
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                        page.locator('[data-tab=more]').tap()
                        detail=page.locator('#whatsNew62')
                        assert detail.get_attribute('open') is None
                        detail.locator('summary').tap()
                        assert detail.evaluate('(e)=>e.open') and detail.locator('li').count()==4
                        assert 'Версия 0.62 · сборка B03' in detail.inner_text()
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                        page.close()
                    browser.close()
                print('PASS: visible build before and after state, collapsed/open change notes, no horizontal overflow on 320/360/390')
        finally:server.shutdown();worker.join()
    assert not list(Path(home).iterdir()), 'Read-only server fixtures must not write saves'
print('PASS: side-effect-free build metadata and native HTTP /health, /state, /')
