"""B03 resident controls and the homeN counterexample, in a disposable world.

Run with: python test_residents.py /path/to/candidate.py qa-screens
Use --engine-only to reproduce the location ambiguity without Playwright.
"""
import argparse
import copy
import hashlib
import importlib.util
import os
from pathlib import Path
import random
import tempfile
import threading


def boot(source):
    spec = importlib.util.spec_from_file_location("resident_qa", source)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    assert g.P.parent == source.parent
    return g


def person(world, ident):
    return next(p for p in world["people"] if p["id"] == ident)


def location(p):
    return tuple(p[k] for k in ("where", "x", "y", "home", "target"))


def scenes(source):
    random.seed(20)
    g = boot(source)
    assert not g.loaded_save62
    s = g.s
    # Seed two occupied houses and one pregnancy due on the next day.
    s.update(gemma_enabled=False, houses=2, house_levels=[1, 1], done=True,
             clock_hours=10, food=45, school=True, day=1)
    person(s, 1)["pregnancy52"] = dict(father=0, due=2, name=person(s, 0)["name"])
    g.lifecycle()
    # The child is created by the engine. Set a school-age starting fixture.
    c = person(s, 4)
    assert c["parents"] == [1, 0] and c["age"] == 0
    x, y = g.places["school"]
    c.update(age=10, where="school", x=x, y=y, action="Урок грамоты")
    g.assign_homes()
    assert c["home"] == 0 and person(s, 3)["where"] == "site"
    worlds = {"street": copy.deepcopy(s)}

    def act(label, place, key):
        before = g.s["turn"]
        g.step(resident_id=4)
        p = person(g.s, 4)
        assert not g.error and g.s["turn"] == before + 1, g.error
        assert p["action"].startswith(label) and p["where"] == place, p["action"]
        worlds[key] = copy.deepcopy(g.s)
        print(key, p["action"], location(p), flush=True)
        return location(p)

    outside = act("Играть возле дома", "home0", "by-house")
    g.save()
    g = boot(source)
    assert g.loaded_save62 and location(person(g.s, 4)) == outside
    assert person(g.s, 4)["action"] == "Играть возле дома"
    worlds["reload"] = copy.deepcopy(g.s)
    # Same child at the same address. The game assigns the same location to
    # outdoor play and indoor sleep. Neither action text nor time is occupancy.
    g.s.update(clock_hours=16)
    asleep = act("Спать дома", "home0", "sleep")
    assert outside == asleep == ("home0", 460, 308, 0, None)
    g.s.update(clock_hours=34)
    g.lifecycle()
    act("Учиться грамоте", "school", "school")
    print("BLOCKED: no confirmed indoor transition. Play outside and sleep share location.")
    return g, worlds


def pinch(page):
    cdp = page.context.new_cdp_session(page)
    box = page.locator("#mapwrap").bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    def dispatch(kind, radius=None):
        points = [] if radius is None else [
            dict(x=x - radius, y=y, id=1), dict(x=x + radius, y=y, id=2)]
        cdp.send("Input.dispatchTouchEvent", dict(type=kind, touchPoints=points))
    old = page.locator("#map").bounding_box()["width"]
    for start, end in ((42, 78), (78, 38)):
        dispatch("touchStart", start)
        for i in range(1, 7):
            dispatch("touchMove", start + (end - start) * i / 6)
        dispatch("touchEnd")
        new = page.locator("#map").bounding_box()["width"]
        assert (new > 1.5 * old if end > start else abs(new - old) < 2), (old, new)
        assert page.evaluate("visualViewport.scale === 1 && !document.querySelector('dialog[open]')")
    cdp.detach()


def mobile(g, worlds, url, screens, costumes):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        print("Chromium", browser.version)
        for w, h in ((360, 720), (412, 915)):
            page = browser.new_page(viewport=dict(width=w, height=h), has_touch=True,
                                    is_mobile=True, service_workers="block")
            errors = []
            def local(route):
                if route.request.url.startswith(url + "/"):
                    route.continue_()
                else:
                    errors.append(route.request.url[:100])
                    route.abort()
            page.route("**/*", local)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("websocket", lambda sock: errors.append(sock.url[:100]))

            def show(key):
                world = worlds[key]
                with g.lock:
                    g.s = copy.deepcopy(world)
                    g.state_cache = None
                    g.state_cache_at = 0
                if key == "street":
                    page.goto(url, wait_until="domcontentloaded")
                elif key == "reload":
                    page.reload(wait_until="domcontentloaded")
                else:
                    page.evaluate("refresh()")
                page.wait_for_function("""([turn,action]) => {
                    const child = mapPeople.find(v=>v.p.id===4);
                    return canvas.dataset.a03 && canvas.dataset.a03!=='fallback'
                        && state.turn===turn && child?.p.action===action && !child.walking
                        && mapPeople.some(v=>v.p.id===3) && performance.now()>mapSilentTap61;
                }""", arg=[world["turn"], person(world, 4)["action"]], timeout=20000)
                assert page.evaluate("!labelsEnabled && !screen61 && zoom===1")
                return page.locator("#map").bounding_box()

            camera = show("street")
            def tap(x, y):
                page.touchscreen.tap(camera["x"] + x * camera["width"] / 600,
                                     camera["y"] + y * camera["height"] / 680)

            def visible_resident(ident):
                x, y = page.evaluate("""id=>{
                    const v=mapPeople.find(v=>v.p.id===id);return [v.x,v.y-7]
                }""", ident)
                if ident == 3:
                    assert abs(x - 460) < 43 and 215 < y < 310  # same hit as house 1
                tap(x, y)
                expect(page.locator("#edit")).to_be_visible()
                assert page.evaluate("editing") == ident
                expect(page.locator("#houseinfo")).not_to_be_visible()
                expect(page.locator("#name")).to_have_text(person(g.s, ident)["name"])
                page.locator("#close").tap()

            page.screenshot(path=screens / f"street-{w}.png")
            if costumes:
                # The higher head used to fall through to the roof behind it.
                face, body = {360: ((276,419),(276,435)), 412: ((315,491),(315,509))}[w]
                for pos in (face, body):
                    page.touchscreen.tap(*pos)
                    expect(page.locator("#edit")).to_be_visible()
                    assert page.evaluate("editing") == 3
                    expect(page.locator("#houseinfo")).not_to_be_visible()
                    page.locator("#close").tap()
                # Transparent top-left of the builder's sprite is still roof.
                tap(454,259)
                expect(page.locator("#housetitle")).to_contain_text("Дом 1")
                expect(page.locator("#houseinfo")).to_be_visible()
                page.locator("#houseinfo button").tap()
                print("PASS face, torso, transparent corner over house", w, face, body)
            visible_resident(3)
            visible_resident(4)
            assert show("by-house") == camera
            page.screenshot(path=screens / f"by-house-{w}.png")
            visible_resident(4)
            assert show("reload") == camera
            visible_resident(4)
            tap(438, 247)
            expect(page.locator("#housetitle")).to_contain_text("Дом 1")
            page.locator("#houseinfo button").tap()
            # Returning to school tests movement only, never a fabricated exit.
            assert show("school") == camera
            visible_resident(4)
            pinch(page)
            full = page.locator("#full")
            full.tap()
            expect(full).to_have_text("Выйти")
            page.wait_for_function("""() => {
                const r = canvas.getBoundingClientRect(), w = $('mapwrap').getBoundingClientRect();
                return screen61 && w.height > innerHeight * .82 && r.height >= w.height-.5 && r.width > w.width;
            }""")
            pinch(page)
            full.tap()
            expect(full).to_have_text("Экран")
            page.wait_for_function("width=>!screen61 && !fitQueued && canvas.getBoundingClientRect().width===width",
                                   arg=camera["width"])
            assert page.locator("#map").bounding_box() == camera
            assert not errors, errors
            page.close()
            print("PASS", w, h, camera, "visible taps, priority, play, reload, school, pinch, fullscreen, offline")
        browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("screens", type=Path)
    parser.add_argument("--engine-only", action="store_true")
    parser.add_argument("--costumes", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        home = os.environ.get("HOME")
        os.environ["HOME"] = folder
        source = Path(folder) / "game.py"
        source.write_bytes(args.source.read_bytes())
        print("SHA256", hashlib.sha256(source.read_bytes()).hexdigest(), flush=True)
        g, worlds = scenes(source)
        if home is not None:
            os.environ["HOME"] = home
        if not args.engine_only:
            args.screens.mkdir(parents=True, exist_ok=True)
            with g.NovaHTTPServer(("127.0.0.1", 0), g.H) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    mobile(g, worlds, f"http://127.0.0.1:{server.server_port}", args.screens, args.costumes)
                finally:
                    server.shutdown()
                    thread.join()


if __name__ == "__main__":
    main()
