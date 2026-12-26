"""Serve the LOADBRIO_PREVIEW=1 build on localhost:8766 before running."""
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for width in (1440, 375, 1920, 1280, 1024, 768):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.goto("http://127.0.0.1:8766/loadbrio.html", wait_until="networkidle")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#pricing button:disabled").count() == 3
        assert not page.locator("[data-price], [download]").count()
        assert not any(x in page.content() for x in ("pri_", ".msi", "paddle.js"))
        assert "loadbrio.html" not in page.request.get("http://127.0.0.1:8766/sitemap.xml").text()
        assert "Review only" in page.locator("main").inner_text()
        assert "noindex" in page.locator('meta[name=robots]').get_attribute("content")
        if width == 1440:
            for selector in ("#pricing > div:first-child", ".price"):
                box = page.locator(selector).first.bounding_box()
                assert box["y"] + box["height"] < 900, box
        if width in (1440, 375):
            page.screenshot(path=f"docs/review/lr6-{width}.png", full_page=True, animations="disabled")
        for _ in range(35):
            page.keyboard.press("Tab")
            if page.locator("main a:focus-visible").count():
                assert page.evaluate("parseFloat(getComputedStyle(document.activeElement).outlineWidth)>0")
                break
        else:
            raise AssertionError("Keyboard focus did not reach main")
        print(width, "no overflow, visible keyboard focus")
        page.close()
    browser.close()
