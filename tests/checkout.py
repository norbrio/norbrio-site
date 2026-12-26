"""Opt-in live overlay smoke test. Never fill a field or advance checkout."""
import re
from playwright.sync_api import sync_playwright, TimeoutError as BrowserTimeout

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for plan, amount in (("monthly", "8"), ("annual", "80")):
        page = browser.new_page()
        page.set_default_timeout(12000)
        state = "unverified"
        diagnostics = []
        page.on("pageerror", lambda exc: diagnostics.append(type(exc).__name__))
        page.on("response", lambda r: diagnostics.append(str(r.status))
                if "paddle.com/" in r.url and r.status >= 400 else None)
        try:
            page.goto("http://127.0.0.1:8765/cadcleaner.html", wait_until="domcontentloaded")
            page.get_by_role("button", name="Buy " + plan, exact=True).press("Enter")
            frame = page.locator('iframe[src*="checkout.paddle.com"], iframe[name^="paddle"], iframe.paddle-frame, iframe.paddle-checkout-frame').first
            frame.wait_for(state="visible")
            state = "iframe visible, amount unverified"
            checkout = frame.content_frame
            price = re.compile(r"(?:€|EUR)\s*" + amount + r"(?:[.,]00)?(?!\d)|(?<![\d.,])" + amount + r"(?:[.,]00)?\s*(?:€|EUR)")
            checkout.get_by_text(price).first.wait_for(state="visible")
            state = "price visible, close unverified"
            page.evaluate("Paddle.Checkout.close()")
            frame.wait_for(state="hidden")
            state = "PASS opened, EUR " + amount + " visible, closed"
        except BrowserTimeout:
            state += " (preview timeout)"
        except Exception as error:
            state += " (" + type(error).__name__ + ")"
        finally:
            print(plan, state, "SDK loaded:", page.evaluate("!!window.Paddle"),
                  "frame count:", len(page.frames)-1, "errors:", diagnostics[:6])
            page.close()
    browser.close()
