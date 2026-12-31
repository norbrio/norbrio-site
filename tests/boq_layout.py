"""Norbrio BOQ page in a browser: the closed preview, then a rehearsal of the open sale with dummy IDs. Writes review/screens."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading

from playwright.sync_api import sync_playwright

import boq_gate

OUT = Path("review/screens")
PADDLE = "window.orders=[];window.Paddle={Initialize(){},Checkout:{open(o){orders.push(o)}}};"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(folder):
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/"


def offline(route):
    if route.request.url.startswith("http://127.0.0.1:"):
        route.continue_()
    elif route.request.url.endswith("/paddle.js"):
        route.fulfill(content_type="text/javascript", body=PADDLE)
    else:
        route.abort()


def check(page, width, name):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (name, width)
    first, later = page.locator(".two-prices .price").all()
    style = "e => [getComputedStyle(e).fontSize, getComputedStyle(e).color, getComputedStyle(e).fontWeight]"
    assert first.evaluate(style) == later.evaluate(style), "the renewal price must look like the first price"
    assert first.locator("small").evaluate(style) == later.locator("small").evaluate(style)
    card = page.locator(".buy-card").bounding_box()
    for item in page.locator(".buy-card .price, .buy-card button").all():
        box = item.bounding_box()
        assert box["x"] >= card["x"] and box["x"] + box["width"] <= card["x"] + card["width"] + 1, (name, width, box)
    if width in (1440, 375):
        page.screenshot(path=OUT / f"boq-{name}-{width}.png", full_page=True, animations="disabled")


OUT.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    root = boq_gate.copy(temp)
    browser = pw.chromium.launch(channel="chrome")
    is_open = next(p for p in json.loads((root / "src/products.json").read_text()) if p["id"] == "boq")["sales_open"]
    for name in ("open",) if is_open else ("preview", "open"):
        if name == "preview":
            for path in (root / "src/legal").glob("*.html"):
                path.write_text(path.read_text().replace("{EFFECTIVE}", "1 January 2099").replace("{RELEASE_DATE}", "1 January 2099"))
            boq_gate.build(root, BOQ_PREVIEW="1")
        else:
            products, boq = boq_gate.fixture(root)
            (root / "src/products.json").write_text(json.dumps(products))
            boq_gate.build(root)
        url = serve(root / "dist")
        for width in (1440, 375, 1920, 1280, 1024, 768):
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.route("**/*", offline)
            page.goto(url + "boq.html", wait_until="networkidle")
            for image in page.locator(".shots img").all():
                image.scroll_into_view_if_needed()
                page.wait_for_function("e => e.complete && e.naturalWidth > 0", arg=image.element_handle())
            page.evaluate("scrollTo(0, 0)")
            check(page, width, name)
            buttons = page.locator("#pricing button")
            if name == "preview":
                assert buttons.count() == 3 and page.locator("#pricing button:disabled").count() == 3
                assert page.locator(".pending").count() + page.locator(".shots img").count() == 6
            else:
                for button in buttons.all():
                    button.click()
                monthly, annual = page.evaluate("window.orders")
                ids = boq["paddle"]
                assert monthly["items"][0]["priceId"] == ids["monthly"] and monthly["discountId"] is None
                assert annual["items"][0]["priceId"] == ids["annual"] and annual["discountId"] == ids["discount"]
                assert annual["settings"]["showAddDiscounts"] is False and annual["settings"]["allowDiscountRemoval"] is False
                page.goto(url + "index.html", wait_until="networkidle")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if width in (1440, 375):
                    page.locator(".tab").last.click()
                    page.screenshot(path=OUT / f"boq-home-open-{width}.png", full_page=True, animations="disabled")
            page.close()
            print(name, width, "layout, prices and buttons correct")
    browser.close()
