#!/usr/bin/env python3
"""Chromium mobile viewport smoke of the static GENESIS prototype (not Redmi QA)."""
import argparse
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", nargs="?", type=Path,
                        default=Path("GENESIS/prototypes/settlement.html"))
    src = parser.parse_args().html.resolve(strict=True).as_uri()
    seen = []
    blocked = []
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 360, "height": 720},
                                          is_mobile=True, has_touch=True,
                                          service_workers="block")
            def local_only(route):
                # The prototype is self-contained; even loopback HTTP is unexpected.
                if route.request.url == src:
                    route.continue_()
                else:
                    blocked.append(route.request.url)
                    route.abort()

            context.route("**/*", local_only)
            page = context.new_page()
            page.on("request", lambda request: seen.append(request.url))
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(src, wait_until="load")

            expect(page.get_by_text("МАКЕТ · НЕ ИГРА", exact=True)).to_be_visible()
            expect(page.get_by_role("heading", name="Поселение", exact=True)).to_be_visible()
            expect(page.get_by_role("heading", name="Дом № 2", exact=True)).to_be_visible()
            expect(page.get_by_role("progressbar")).to_have_attribute("value", "4")
            expect(page.get_by_role("progressbar")).to_have_attribute("max", "12")
            expect(page.get_by_text("Стройка ждёт доски", exact=True)).to_be_visible()
            expect(page.get_by_role("heading", name="Жители · 4", exact=True)).to_be_visible()
            expect(page.locator("li").filter(has_text="Мирен")).to_contain_text("В работе")
            expect(page.locator("li").filter(has_text="Савр")).to_contain_text("Ждёт")
            assert_no_horizontal_scroll(page)

            details = page.locator("details")
            reason = details.get_by_text("Четыре жителя занимают все четыре места.", exact=False)
            expect(reason).not_to_be_visible()
            details.get_by_text("Почему нужен ещё один дом?", exact=True).click()
            expect(reason).to_be_visible()
            assert_no_horizontal_scroll(page)

            assert not blocked, f"Blocked requests: {blocked}"
            assert not [url for url in seen if url != src], f"Unexpected requests: {seen}"
            assert urlsplit(page.url).scheme == "file" and page.url == src, page.url
            assert not errors, errors
        finally:
            browser.close()
    print("PASS: Chromium mobile viewport 360×720; local offline fixture only (not Redmi).")


def assert_no_horizontal_scroll(page):
    width = page.evaluate("""() => ({
        viewport: window.innerWidth,
        html: document.documentElement.scrollWidth,
        body: document.body.scrollWidth
    })""")
    assert width["viewport"] == 360, width
    assert max(width["html"], width["body"]) <= width["viewport"], width


if __name__ == "__main__":
    main()
