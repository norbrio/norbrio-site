from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    for width in (1440, 375):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith("http://127.0.0.1:8765/") else route.abort())
        for name in ("index", "cadcleaner", "contact"):
            assert page.goto(f"http://127.0.0.1:8765/{name}.html").ok
            page.evaluate("document.querySelectorAll('img').forEach(i => i.loading='eager')")
            page.wait_for_load_state("networkidle")
            page.screenshot(path=f"review/{name}-{width}.png", full_page=True, animations="disabled")
            assert page.evaluate("Array.from(document.images).every(i => i.naturalWidth > 0)")
            if name == "index":
                assert page.locator(".pgrid .pcard").count() == 3
                assert "15 January 2027" in page.locator("#products").inner_text()
                page.locator(".tab").first.press("End")
                assert "BOQ" in page.locator(".slide.on").inner_text()
                page.locator("#help-topic").fill("Installation help")
                page.locator(".help-card button").click()
                page.wait_for_url("**/contact.html")
                assert page.locator("#ct-msg").input_value() == "Installation help"
            if name == "cadcleaner":
                assert page.locator("button.buy[data-price]").count() == 2
                assert page.locator("a[download]").get_attribute("href") == "downloads/CadCleaner-1.8.1.msi"
        page.close()
    browser.close()
