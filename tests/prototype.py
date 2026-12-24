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
assert not (dist / "boq.html").exists()
assert "boq" not in (dist / "sitemap.xml").read_text().lower()
products = json.loads(Path("src/products.json").read_text(encoding="utf-8"))
load = next(p for p in products if p["id"] == "loadbrio")
boq = next(p for p in products if p["id"] == "boq")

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


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    for width in (1440, 375, 1920, 1280, 1024, 768):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith("http://127.0.0.1:8765/") else route.abort())
        for name in ("index", "cadcleaner", "contact"):
            if name == "contact" and width not in (1440, 375):
                continue
            assert page.goto(f"http://127.0.0.1:8765/{name}.html").ok
            page.evaluate("document.querySelectorAll('img').forEach(i => i.loading='eager')")
            page.wait_for_load_state("networkidle")
            if width in (1440, 375):
                page.screenshot(path=f"review/{name}-{width}.png", full_page=True, animations="disabled")
            assert page.evaluate("Array.from(document.images).every(i => i.naturalWidth > 0)")
            if name == "index":
                assert page.locator(".pgrid .pcard").count() == 3
                check_cards(page, width)
                assert "15 January 2027" in page.locator("#products").inner_text()
                card = page.locator(".pcard", has_text=boq["name"])
                assert card.count() == 1 and boq["tagline"] in card.inner_text()
                assert card.get_attribute("href") == "mailto:support@norbrio.eu?subject=BOQ"
                assert "Review before cleanup." in page.locator("#why").inner_text()
                assert "automatic licence renewal" in page.locator("#why").inner_text()
                page.locator(".tab").first.press("End")
                hero = page.locator(".slide.on")
                assert load["summary"] in hero.inner_text()
                for value in [load["tagline"], *load["points"]]:
                    assert value in hero.inner_text() and value in page.locator("#products").inner_text()
                if width in (1440, 375):
                    page.screenshot(path=f"review/loadbrio-hero-{width}.png", full_page=True, animations="disabled")
                page.locator(".help-card a.btn").click()
                page.wait_for_url("**/contact.html")
                assert page.locator("#ct-msg").input_value() == ""
            if name == "contact":
                for option in ("Team or office licences", "Custom tool request"):
                    page.locator("#ct-topic").select_option(label=option)
                assert page.evaluate("sessionStorage.length === 0 && localStorage.length === 0")
                assert page.locator("form").get_attribute("action") == "mailto:support@norbrio.eu"
            if name == "cadcleaner":
                check_plans(page, width)
                assert page.locator("button.buy[data-price]").count() == 2
                assert page.locator("a[download]").get_attribute("href") == "downloads/CadCleaner-1.8.1.msi"
        page.close()
    browser.close()
