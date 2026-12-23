#!/usr/bin/env python3
"""NOVA GENESIS staging smoke; test a disposable world, never a player's save."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, build_opener, ProxyHandler

BASE = "http://127.0.0.1:8160"
NET = build_opener(ProxyHandler({}))
BOOT = """
import importlib.util, sys, threading
spec = importlib.util.spec_from_file_location("genesis_smoke_world", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.s["gemma_enabled"] = False
m.assign_homes()
with m.NovaHTTPServer(("127.0.0.1", 8160), m.H) as server:
    threading.Thread(target=m.loop, daemon=True).start()
    try:
        server.serve_forever()
    finally:
        m.shutdown_requested.set()
"""


def req(path, post=False):
    r = Request(BASE + path, data=b"{}" if post else None,
                headers={"Content-Type": "application/json", "Origin": BASE}
                if post else {})
    with NET.open(r, timeout=4) as response:
        return response.read().decode()


def state():
    return json.loads(req("/state"))


def get_ready(fn, timeout=12):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if (value := fn()):
            return value
        time.sleep(.1)
    raise AssertionError("State did not reach the expected condition within timeout")


@contextlib.contextmanager
def launched(game):
    with tempfile.TemporaryDirectory(prefix="genesis-smoke-") as scratch:
        p = subprocess.Popen(
            [sys.executable, "-B", "-c", BOOT, str(game)], cwd=scratch,
            env={**os.environ, "HOME": scratch}, stdout=subprocess.DEVNULL)
        try:
            def ready():
                if p.poll() is not None:
                    raise RuntimeError(f"Staging server failed to start: {p.returncode}")
                try:
                    return json.loads(req("/health"))["pid"] == p.pid
                except OSError:
                    return False
            get_ready(ready)
            yield
        finally:
            p.terminate()
            try:
                p.wait(timeout=4)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()


def check_http():
    html = req("/")
    for action, label in (("start", "Запустить"), ("stop", "Пауза"), ("step", "+1 ч")):
        assert f'<button id="{action}">{label}</button>' in html
    for selector in ('data-tab="people"', 'id="familygroup"', 'id="familytree"',
                     'id="population_summary"', 'id="status"', 'id="version"'):
        assert selector in html, selector
    start = state()
    assert start["people"] and not start["running"] and not start["gemma"]["enabled"]
    assert all(p.get("plan") or p.get("action") for p in start["people"])
    req("/step", post=True)
    stepped = state()
    assert stepped["clock_hours"] == start["clock_hours"] + 1 and not stepped["running"]
    req("/start", post=True)
    get_ready(lambda: state()["clock_hours"] > stepped["clock_hours"])
    req("/stop", post=True)
    paused = state()
    assert not paused["running"] and not paused["error"]
    time.sleep(.40)  # Cross both the clock loop and /state cache.
    assert state()["clock_hours"] == paused["clock_hours"]
    print("PASS: real HTML controls and HTTP step/start/stop + residents; no rendered browser.")


def check_browser(observer=False):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 360, "height": 720},
                                          is_mobile=True, has_touch=True,
                                          service_workers="block")
            blocked, errors = [], []

            def route(r):
                if r.request.url.startswith(BASE + "/"):
                    r.continue_()
                else:
                    blocked.append(r.request.url)
                    r.abort()

            context.route("**/*", route)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(BASE + "/", wait_until="load")
            version = page.locator("#version")
            status = page.locator("#status")
            expect(status).to_contain_text("Пауза")
            expect(page.locator("#playbar")).to_be_visible()
            assert page.evaluate("innerWidth") == 360

            if observer:
                page.locator("#observer60-open").click()
                dialog = page.get_by_role("dialog", name="Поселение")
                expect(dialog).to_be_visible()
                expect(dialog.locator("#observer60-stocks")).to_contain_text("Брёвна")
                expect(dialog.locator("#observer60-transit")).to_contain_text("В пути")
                expect(dialog.locator("#observer60-housing")).to_contain_text("вместимость")
                assert dialog.locator(".ob60-row").count() == len(state()["people"])
                overflow = dialog.evaluate("(node) => node.scrollWidth > node.clientWidth")
                assert not overflow, "Horizontal overflow in settlement observer"
                dialog.get_by_role("button", name="Закрыть обзор").click()
                expect(dialog).not_to_be_visible()


            def press(id):
                with page.expect_response(
                    lambda r: r.url == BASE + "/" + id and r.request.method == "POST"
                ) as event:
                    page.locator("#" + id).click()
                assert event.value.status == 204, (id, event.value.status)

            old = state()
            press("step")
            new = state()
            assert new["clock_hours"] == old["clock_hours"] + 1
            expect(version).to_contain_text(f"{int(new['hour']):02d}:00")

            press("start")
            expect(status).to_contain_text("Мир живёт")
            expect(version).not_to_contain_text(f"{int(new['hour']):02d}:00")
            press("stop")
            expect(status).to_contain_text("Пауза")
            expect(page.locator("#stop")).to_be_disabled()
            expect(page.locator("#step")).to_be_enabled()

            page.locator('[data-tab="people"]').click()
            expect(page.locator("#population_summary")).to_contain_text(re.compile(r"Всего [1-9]"))
            expect(page.locator("#pane-people .person .plan").first).to_be_visible()
            filters = page.locator("#residentfilters61")
            if filters.count() and not filters.evaluate("(node) => node.open"):
                filters.locator(":scope > summary").click()
                expect(filters).to_have_attribute("open", "")
            page.locator("#familygroup summary").click()
            expect(page.locator("#familytree")).to_contain_text(
                re.compile(r"Дети:|Детей нет|Родители:|Семейных связей пока нет"))
            expect(page.locator("#err")).to_be_empty()
            assert not blocked and not errors, (blocked, errors)
        finally:
            browser.close()
    print("PASS: real GENESIS UI, Chromium 360×720 emulation; not Redmi.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("--http-only", action="store_true")
    parser.add_argument("--observer", action="store_true", help="Also exercise the optional settlement overview")
    args = parser.parse_args()
    with launched(args.game.resolve(strict=True)):
        if args.http_only:
            check_http()
        else:
            check_browser(observer=args.observer)
