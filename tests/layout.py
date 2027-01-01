import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

dist = Path("dist")
for path in dist.rglob("*"):
    if path.suffix in {".html", ".css", ".js", ".xml", ".txt", ".svg"}:
        text = path.read_text(encoding="utf-8")
        bad = re.search(r"one[ -]step|GDPR-compliant|never leave|marketplace|\bkW\b|in preparation|undoes every change|undoable step|(?-i:@[A-Z_]+@)", text, re.I)
        assert not bad, (path, bad.group())
products = json.loads(Path("src/products.json").read_text(encoding="utf-8"))
load = next(p for p in products if p["id"] == "loadbrio")
boq = next(p for p in products if p["id"] == "boq")
boq_open = boq["sales_open"]
assert (dist / "boq.html").exists() == boq_open
assert ("/boq.html<" in (dist / "sitemap.xml").read_text()) == boq_open

def box(locator):
    rect = locator.bounding_box()
    assert rect and rect["width"] > 0 and rect["height"] > 0, locator
    return rect


def check_cards(page, width):
    tops = []
    for card in page.locator(".pgrid .pcard").all():
        title = box(card.locator("h3"))
        pill = box(card.locator(".pill"))
        assert any(a[axis] + a[size] <= b[axis]
                   for axis, size in (("x", "width"), ("y", "height"))
                   for a, b in ((title, pill), (pill, title))), (width, title, pill)
        tops.append(box(card.locator(".pcard-foot"))["y"])
    if width >= 1024:
        assert max(tops) - min(tops) <= 1, (width, tops)
    print(width, "title/pill clear, footer positions", tops)


def check_plans(page, width):
    panel = page.locator(".buy-card")
    bounds = box(panel)
    plans = panel.locator(".plan").all()
    assert len(plans) == 2
    first, second = map(box, plans)
    assert first["y"] + first["height"] <= second["y"], (width, first, second)
    heights = []
    for plan in plans:
        button = plan.locator("button.buy")
        height = box(button)["height"]
        heights.append(height)
        assert height < 60 and button.evaluate(
            "b => b.scrollWidth <= b.clientWidth && getComputedStyle(b).whiteSpace === 'nowrap'"
        ), (width, height)
        for selector in ("h3", ".price", "button.buy"):
            item = plan.locator(selector)
            rect = box(item)
            assert bounds["x"] <= rect["x"] and (
                rect["x"] + rect["width"] <= bounds["x"] + bounds["width"] + 1
            ), (width, selector, rect)
            assert item.evaluate("e => e.scrollWidth <= e.clientWidth + 1"), (width, selector)
        facts = plan.locator("ul")
        assert facts.is_visible()
        for fact in ("1 licence for 1 computer", "All updates while subscribed", "Renews every"):
            assert fact in facts.inner_text()
    assert "Move the licence" in plans[1].locator("ul").inner_text()
    tag = panel.locator(".tag")
    assert tag.is_visible() and "Save 17%" in tag.inner_text()
    assert panel.locator("a[download]").evaluate("a => getComputedStyle(a).textAlign === 'center'")
    assert "delete with undo of the last cleanup (Ctrl+Z)" in page.locator("#changes").inner_text()
    print(width, "buy button heights", heights, "prices inside, facts visible")


def focus(page, selector):
    element = page.locator(selector).first
    page.keyboard.press("Tab")
    element.focus()
    assert element.evaluate("""e => e === document.activeElement &&
        getComputedStyle(e).outlineStyle !== 'none'"""), selector
    return element


def menu(page, width):
    page.keyboard.press("Tab")
    assert page.locator(".skip").evaluate("e => e === document.activeElement")
    page.keyboard.press("Enter")
    page.wait_for_url("**/index.html#main")
    if width <= 980:
        focus(page, ".menu-toggle").press("Enter")
        button = page.locator(".dd button")
        button.wait_for(state="visible")
        assert button.evaluate("e => e === document.activeElement && getComputedStyle(e).outlineStyle !== 'none'")
    else:
        button = focus(page, ".dd button")
    button.press("Enter")
    page.locator("#products-menu").wait_for(state="visible")
    assert page.locator("#products-menu a[href='loadbrio.html'] small").inner_text() == "For AutoCAD, coming soon"
    page.keyboard.press("Tab")
    assert page.locator("#products-menu a").first.evaluate("e => e === document.activeElement")
    page.keyboard.press("Escape")
    assert button.get_attribute("aria-expanded") == "false"
    if width <= 980:
        page.keyboard.press("Escape")
        assert page.locator(".menu-toggle").get_attribute("aria-expanded") == "false"
    else:
        button.hover()
        assert button.get_attribute("aria-expanded") == "true"
        page.mouse.move(0, 0)


def home(page, width):
    check_cards(page, width)
    assert page.locator(".pgrid .pcard").count() == 3
    load_card = page.locator(".pcard[href='loadbrio.html']")
    assert load_card.locator(".pill").inner_text() == "Coming soon"
    assert load_card.locator(".card-price").inner_text() == ""
    assert load_card.locator(".card-cta").inner_text().startswith("Get notified")
    assert page.locator(".slide .range li", has_text=load["name"]).locator(".pill").text_content() == "Coming soon"
    assert page.locator(".slide[aria-label$=': Loadbrio'] .pill").text_content() == "Coming soon"
    card = page.locator(".pcard", has_text=boq["name"])
    assert card.count() == 1 and boq["lead" if boq_open else "tagline"] in card.inner_text()
    assert card.get_attribute("href") == ("boq.html" if boq_open else "notify.html?product=boq")
    assert page.locator(".strip b").all_text_contents() == ["MEP", "BIM", "Revit", "AutoCAD", "Code + AI"]
    assert page.locator(".pcard .ai").count() == 2
    menu(page, width)
    pause = focus(page, "[data-pause]")
    pause.press("Space")
    assert pause.get_attribute("aria-label") == "Play slides"
    tops = []
    for tab in page.locator(".tab").all():
        tab.click()
        page.wait_for_timeout(700)
        tops.append(page.evaluate("[document.querySelector('.strip').getBoundingClientRect().top + scrollY, document.querySelector('.slider-ui').getBoundingClientRect().top + scrollY]"))
    assert all(top == tops[0] for top in tops), ("page moves when the slide changes", tops)
    focus(page, ".tab").press("End")
    page.wait_for_timeout(700)
    hero = page.locator(".slide.on")
    assert "Bill of quantities" in hero.inner_text() and ("Available" if boq_open else "Coming soon") in hero.inner_text()
    page.locator(".tab").last.press("ArrowLeft")
    page.wait_for_timeout(700)
    assert page.evaluate("[...document.querySelectorAll('.tab')].every(t => t.scrollWidth <= t.clientWidth + 1)")
    assert load["summary"] in hero.inner_text()
    for value in [load["tagline"], *load["points"]]:
        assert value in hero.inner_text()
    page.locator(".tab").last.press("Home")
    page.wait_for_timeout(700)
    assert "Specialised software" in hero.inner_text()
    if width < 1024:
        for selector in (".pgrid", ".why"):
            strip = focus(page, selector)
            strip.press("ArrowRight")
            page.wait_for_function("s => document.querySelector(s).scrollLeft > 0", arg=selector)
            strip.press("ArrowLeft")
    focus(page, "#support a").press("Enter")
    page.wait_for_url("**/contact.html")


def cad(page, width):
    check_plans(page, width)
    assert page.locator("button.buy[data-price]").count() == 2
    assert page.locator("a[download]").get_attribute("href") == "downloads/CadCleaner-1.8.2.msi"
    assert "Review before cleanup." in page.locator("#features").inner_text()
    assert "automatic licence renewal" in page.locator("#features").inner_text()
    facts = [box(item) for item in page.locator(".pp-facts li").all()]
    assert len(facts) == 3 and len({f["x"] for f in facts}) == 1
    focus(page, "a.detail").press("Enter")
    assert page.locator("dialog").is_visible()
    page.keyboard.press("Escape")
    page.locator("dialog").wait_for(state="hidden")
    for selector in (".plan:not(.best) button", ".plan.best button"):
        focus(page, selector).press("Enter")
    assert page.evaluate("window.orders") == [
        products[0]["paddle"][key] for key in ("monthly", "annual")
    ]


def contact(page):
    for option in ("Team or office licences", "Custom tool request"):
        page.locator("#ct-topic").select_option(label=option)
    assert page.evaluate("sessionStorage.length === 0 && localStorage.length === 0")
    assert page.locator("form").get_attribute("action") == "mailto:support@norbrio.eu"
    focus(page, "#ct-name").press_sequentially("Example")
    page.keyboard.press("Tab")
    page.keyboard.type("example@example.invalid")
    page.keyboard.press("Tab")
    page.keyboard.press("ArrowUp")
    page.keyboard.press("Tab")
    page.keyboard.type("Sample request")
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    assert page.locator("form button").evaluate("e => e === document.activeElement")
    seen, status = [], [503]

    def api(route):
        seen.append(route.request.post_data_json)
        route.fulfill(status=status[0], json={"ok": status[0] == 200})
    page.route("https://license.norbrio.eu/v1/contact", api)
    page.keyboard.press("Enter")
    page.locator(".form-bad").wait_for(state="visible")
    assert page.locator("#ct-msg").input_value() == "Sample request"
    status[0] = 200
    page.locator("form button").click()
    page.locator(".form-ok").wait_for(state="visible")
    assert page.locator(".form-bad").is_hidden() and page.locator("#ct-msg").input_value() == ""
    assert seen[-1]["email"] == "example@example.invalid" and seen[-1]["message"] == "Sample request"
    assert seen[-1]["website"] == "" and len(seen) == 2


def notify(page):
    picks = page.locator("[name=products]")
    assert page.locator("label", has=page.locator("input[value='loadbrio']")).locator("small").inner_text() == load["category"]
    soon = [p["id"] for p in products if p["status"] == "coming_soon"]
    assert picks.evaluate_all("e => e.map(x => x.value)") == soon
    # a single remaining product is ticked for the visitor
    assert page.locator("[name=products]:checked").count() == (1 if len(soon) == 1 else 0)
    for pick in picks.all():
        pick.uncheck()
    page.locator("#nt-email").fill("example@example.invalid")
    page.locator("form button").click()
    assert page.locator("fieldset .field-err").is_visible()
    wanted = soon[-1]
    page.goto(page.url.split("?")[0] + "?product=" + wanted)
    assert page.locator("[name=products]:checked").evaluate_all("e => e.map(x => x.value)") == [wanted]
    seen, status = [], [503]

    def api(route):
        seen.append(route.request.post_data_json)
        route.fulfill(status=status[0], json={"ok": status[0] == 200})
    page.route("https://license.norbrio.eu/v1/notify", api)
    page.locator("#nt-email").fill("example@example.invalid")
    page.locator("form button").click()
    page.locator(".form-bad").wait_for(state="visible")
    picks.first.check()
    status[0] = 200
    page.locator("form button").click()
    page.locator(".form-ok").wait_for(state="visible")
    assert seen[-1] == {"website": "", "email": "example@example.invalid", "products": soon} and len(seen) == 2
    assert page.locator("form button").inner_text() == "Notify me"


def offline(route):
    if route.request.url.startswith("http://127.0.0.1:8765/"):
        route.continue_()
    elif route.request.url.endswith("/paddle.js"):
        route.fulfill(content_type="text/javascript", body="""
          window.orders = [];
          window.Paddle = {Initialize(){}, Checkout:{open(o){orders.push(o.items[0].priceId)}}};
        """)
    else:
        route.abort()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        failures = []
        for width in (1440, 375, 1920, 1280, 1024, 768):
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.set_default_timeout(6000)
            page.route("**/*", offline)
            page.route("**/*.mp4", lambda route: route.abort())
            for path in sorted(dist.glob("*.html")):
                if width not in (1440, 375) and path.stem not in ("index", "cadcleaner"):
                    continue
                print("Checking", path.stem, width, flush=True)
                page.mouse.move(0, 0)
                assert page.goto(f"http://127.0.0.1:8765/{path.name}").ok
                page.evaluate("document.querySelectorAll('img').forEach(i => i.loading='eager')")
                page.wait_for_load_state("networkidle")
                if width in (1440, 375):
                    page.screenshot(path=f"review/screens/{path.stem}-{width}.png",
                                    full_page=True, animations="disabled")
                try:
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (path, width)
                    assert page.evaluate("Array.from(document.images).every(i => i.naturalWidth > 0)")
                    if path.stem == "index":
                        home(page, width)
                    elif path.stem == "cadcleaner":
                        cad(page, width)
                    elif path.stem == "loadbrio":
                        assert page.locator("main .eyebrow .pill").inner_text() == "Coming soon"
                        assert page.locator("main a[href='notify.html?product=loadbrio']").count() == 1
                        assert page.locator("button.buy, a[download]").count() == 0
                    elif path.stem == "contact":
                        contact(page)
                    elif path.stem == "notify":
                        notify(page)
                except Exception as error:
                    import traceback
                    traceback.print_exc()
                    failures.append((path.name, width, type(error).__name__))
            page.close()
        browser.close()
        assert not failures, failures
