#!/usr/bin/env python3
"""Build the norbrio.eu static site from src/ into dist/.

Add or update a product: edit src/products.json (new entry, new version,
new changelog line, price), run `python3 build.py`, commit, push.
Every page is generated, so header, footer, prices and legal links stay
consistent across all products.
"""
import json, html, pathlib, shutil, re, datetime

ROOT = pathlib.Path(__file__).parent
SRC, DIST = ROOT / "src", ROOT / "dist"
SITE = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
PRODUCTS = json.loads((SRC / "products.json").read_text(encoding="utf-8"))
LIVE = [p for p in PRODUCTS if p.get("status") in ("available", "beta")]
E = html.escape

def euro(n):
    return f"€{n:g}"

def seller():
    s = SITE
    return f"{s['owner']}, self-employed (autónomo), tax ID (NIE) {s['nie']}, {s['address']}"

def nav():
    items = "".join(f'<a href="{p["id"]}.html">{E(p["name"])}</a>' for p in LIVE)
    return f'''<header class="top"><div class="wrap">
  <a class="logo" href="index.html" aria-label="Norbrio home">
    <svg viewBox="0 0 32 32" aria-hidden="true"><rect x="2" y="2" width="28" height="28" rx="6" fill="currentColor"/><path d="M9 23V9l14 14V9" fill="none" stroke="var(--bg)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>
    Norbrio
  </a>
  <nav class="main" aria-label="Main">{items}<a href="index.html#products">All products</a><a href="index.html#support">Support</a></nav>
</div></header>'''

def footer():
    s = SITE
    return f'''<footer><div class="wrap">
  <div><strong style="color:var(--ink)">Norbrio</strong><br>Small, focused tools for Revit.<br>{E(s['support'])}</div>
  <div><a href="terms.html">Terms of Sale</a><a href="refund.html">Refund Policy</a><a href="eula.html">End User Licence Agreement</a><a href="professional-use.html">Professional Use Notice</a></div>
  <div><a href="privacy.html">Privacy Policy</a><a href="security.html">Security &amp; Support Policy</a><a href="legal-notice.html">Legal Notice (Aviso legal)</a><span>© {datetime.date.today().year} Norbrio. Autodesk and Revit are registered trademarks of Autodesk, Inc. Norbrio is not affiliated with or endorsed by Autodesk.</span></div>
</div></footer>'''

def page(title, body, desc="", script=""):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc or SITE['description'])}">
{'<meta name="robots" content="noindex, nofollow">' if SITE.get("noindex") else ''}
<link rel="stylesheet" href="style.css">
</head>
<body>
{nav()}
{body}
{footer()}
{script}
</body>
</html>
'''

def buy_button(p, plan):
    pid = p.get("paddle", {}).get(plan)
    if SITE.get("paddle_token") and pid and p.get("sales_open"):
        return f'<button class="btn primary buy" type="button" data-price="{pid}">Buy {plan}</button>'
    return '<span class="btn soon" aria-disabled="true">Coming soon</span>'

def plans(p):
    save = round(100 - p["price_year"] / (p["price_month"] * 12) * 100)
    return f'''<div class="plans">
    <div class="plan"><h3>Monthly</h3><div class="price">{euro(p['price_month'])} <small>/ month</small></div>
      <ul><li>1 licence for 1 computer</li><li>All updates while subscribed</li><li>Cancel any time</li></ul>
      {buy_button(p, "monthly")}</div>
    <div class="plan best"><span class="tag">Save {save}%</span><h3>Annual</h3><div class="price">{euro(p['price_year'])} <small>/ year</small></div>
      <ul><li>1 licence for 1 computer</li><li>All updates while subscribed</li><li>Move the licence to a new computer</li></ul>
      {buy_button(p, "annual")}</div>
  </div>
  <p class="muted small">{p['trial_days']}-day free trial. Prices in euros, including VAT for customers in the EU; for other countries the checkout shows any sales tax that applies. Payments are processed by Paddle.com, our online reseller and Merchant of Record. By buying you accept the <a href="terms.html">Terms of Sale</a> and the <a href="eula.html">End User Licence Agreement</a>. 30-day money-back guarantee — see the <a href="refund.html">Refund Policy</a>.</p>'''

def download_block(p):
    d = p.get("download")
    if not d or not p.get("sales_open"):
        return ""
    return f'''<p class="dl"><a class="btn" href="{d['file']}" download>Download free trial (MSI, {d['size_kb']} KB)</a></p>
  <p class="muted small">Version {E(p['version'])} for Windows. Includes a {p['trial_days']}-day free trial; by installing you accept the <a href="eula.html">End User Licence Agreement</a>.</p>
  <div class="install-tip small">
    <strong>Installing for the first time?</strong> Norbrio is a small, new publisher, so Windows and Revit ask you to confirm once:
    <ol>
      <li>If Windows shows <em>"Windows protected your PC"</em>, click <strong>More info</strong>, then <strong>Run anyway</strong>.</li>
      <li>When Revit starts and asks about the add-in, click <strong>Always Load</strong>. It will not ask again.</li>
    </ol>
    <details><summary>Check the download (optional)</summary>SHA-256: <code style="word-break:break-all">{d['sha256']}</code></details>
  </div>'''

def checkout_script(p):
    """Paddle.js overlay checkout. Loaded only on product pages and only when a live token is set."""
    tok = SITE.get("paddle_token")
    if not tok or not p.get("sales_open"):
        return ""
    return f'''<script src="https://cdn.paddle.com/paddle/v2/paddle.js"></script>
<script>
Paddle.Initialize({{ token: "{tok}", eventCallback: function (e) {{
  // after payment go straight to self-service activation with the order number filled in
  if (e.name === "checkout.completed" && e.data && e.data.transaction_id) {{
    setTimeout(function () {{ location.href = "https://license.norbrio.eu/activate?order=" + encodeURIComponent(e.data.transaction_id); }}, 2500);
  }}
}} }});
document.querySelectorAll("button.buy").forEach(function (b) {{
  b.addEventListener("click", function () {{
    Paddle.Checkout.open({{
      items: [{{ priceId: b.dataset.price, quantity: 1 }}],
      settings: {{ displayMode: "overlay", theme: "light", locale: "en", allowLogout: true }}
    }});
  }});
}});
</script>'''

def guide_block(p):
    """Getting-started steps and optional screenshots (products.json: guide, screenshots)."""
    g = p.get("guide") or []
    if not g:
        return ""
    steps = "".join(f"<li><strong>{E(a)}.</strong> {E(b)}</li>" for a, b in g)
    shots = "".join(f'<figure><img src="{E(f)}" alt="{E(c)}" loading="lazy" style="max-width:100%;border:1px solid #ddd;border-radius:6px"><figcaption class="muted small">{E(c)}</figcaption></figure>'
                    for f, c in (p.get("screenshots") or []))
    return f'<h2 id="guide">Getting started</h2><ol class="guide">{steps}</ol>{shots}'

def product_page(p):
    feats = "".join(f"<div><h3>{E(a)}</h3><p>{E(b)}</p></div>" for a, b in p["features"])
    log = "".join(f"<tr><td>{E(v)}</td><td>{E(d)}</td><td>{E(n)}</td></tr>" for v, d, n in p["changelog"])
    beta = '<p class="box"><strong>Beta.</strong> This product is in beta: features may change and results must be checked with extra care.</p>' if p["status"] == "beta" else ""
    prof = '<p class="box"><strong>Engineering tool.</strong> This software supports qualified professionals. Its results are not a certified design and must be checked by a competent engineer against the codes, standards and authority requirements that apply to your project. See the <a href="professional-use.html">Professional Use Notice</a>.</p>' if p.get("professional_notice") else ""
    body = f'''<section class="hero band"><div class="wrap">
  <div>
    <p class="muted small">{E(p['name'])} · version {E(p['version'])}</p>
    <h1>{E(p['tagline'])}</h1>
    <p class="lead">{E(p['summary'])}</p>
    <div class="cta"><a class="btn primary" href="#pricing">See pricing</a><a class="btn" href="#features">Features</a></div>
    <p class="note">{p['trial_days']}-day free trial · {E(p['revit'])}</p>
  </div>
  <div class="sheet" role="img" aria-label="A Revit plan with stray CAD layers being removed">{SHEET}</div>
</div></section>
<section class="band" id="features"><div class="wrap">
  <h2>What {E(p['name'])} does</h2>
  {beta}{prof}
  <div class="feat">{feats}</div>
  <p class="limits">Requirements: {E(p['revit'])}. {E(p.get('limits',''))}</p>
  {guide_block(p)}
</div></section>
<section class="band alt" id="pricing"><div class="wrap">
  <h2>Pricing</h2>
  {plans(p)}
  {download_block(p)}
</div></section>
<section class="band" id="changes"><div class="wrap">
  <h2>Release notes</h2>
  <p class="muted">We release improvements regularly. Every version is listed here; security fixes are marked. Support period: see the <a href="security.html">Security &amp; Support Policy</a>.</p>
  <div class="scroll"><table><thead><tr><th>Version</th><th>Date</th><th>Changes</th></tr></thead><tbody>{log}</tbody></table></div>
</div></section>'''
    return page(f"{p['name']} for Revit — Norbrio", body, p["summary"], checkout_script(p))

def index_page():
    cards = "".join(f'''<a class="card" href="{p['id']}.html"><h3>{E(p['name'])}</h3><p>{E(p['summary'])}</p>
      <p class="small"><strong>{euro(p['price_month'])}/month · {euro(p['price_year'])}/year</strong> · {p['trial_days']}-day trial{' · beta' if p['status']=='beta' else ''}</p></a>''' for p in LIVE)
    body = f'''<section class="hero band"><div class="wrap">
  <div>
    <h1>Small, focused tools for Revit.</h1>
    <p class="lead">Norbrio makes add-ins for Autodesk Revit that each solve one everyday problem well — built by MEP and BIM engineers, updated regularly, priced fairly.</p>
    <div class="cta"><a class="btn primary" href="#products">See the tools</a><a class="btn" href="#support">Support</a></div>
  </div>
  <div class="sheet" role="img" aria-label="A Revit plan being cleaned up">{SHEET}</div>
</div></section>
<section class="band" id="products"><div class="wrap">
  <h2>Products</h2>
  <div class="cards">{cards}</div>
  <p class="muted small" style="margin-top:18px">New tools are added regularly. Each one has its own free trial, monthly and annual plan.</p>
</div></section>
<section class="band alt" id="support"><div class="wrap">
  <h2>Support</h2>
  <p>Questions, licence help or a bug to report? Write to <a href="mailto:{SITE['support']}">{SITE['support']}</a>. We answer within two working days (Monday–Friday, Central European Time).</p>
  <p class="muted">For licence moves or a new machine code, include your order number and the machine code shown in the product's License window. Security issues: see the <a href="security.html">Security &amp; Support Policy</a>.</p>
</div></section>'''
    return page("Norbrio — small, focused tools for Revit", body)

SHEET = '''<svg viewBox="0 0 400 300" preserveAspectRatio="xMidYMid meet">
      <g fill="none" stroke="currentColor" stroke-width="3"><rect x="40" y="40" width="250" height="180"/><path d="M150 40v110M150 180v40M40 130h70M200 130h90"/></g>
      <g fill="none" stroke="var(--muted)" stroke-width="1.2" stroke-dasharray="5 4"><path d="M60 60l80 60M70 200l60-50M210 60l60 50M230 200l40-40M90 90h40M240 170h30"/><circle cx="250" cy="80" r="14"/><circle cx="95" cy="175" r="10"/></g>
      <g stroke="var(--red)" stroke-width="3" stroke-linecap="round"><path d="M300 210l34 34M334 210l-34 34"/></g>
      <text x="40" y="30" font-family="system-ui,sans-serif" font-size="12" fill="var(--muted)">LEVEL 1 — PLAN</text>
      <rect x="250" y="248" width="140" height="44" fill="var(--paper)" stroke="currentColor" stroke-width="2"/>
      <text x="258" y="266" font-family="system-ui,sans-serif" font-size="12" font-weight="700" fill="currentColor">Norbrio</text>
      <text x="258" y="283" font-family="system-ui,sans-serif" font-size="11" fill="var(--muted)">Tools for Revit</text>
    </svg>'''

def thank_you_page():
    body = f'''<main class="legal"><h1>Thank you for your order</h1>
<p class="lead">Your payment was received by Paddle.com, our reseller. You will get a receipt from Paddle by e-mail.</p>
<h2>What happens next</h2>
<ol><li>Install the add-in, start Revit and open the product's <strong>License</strong> window. Copy your <strong>machine code</strong>.</li>
<li>Open <a href="https://license.norbrio.eu/activate">license.norbrio.eu/activate</a>, enter your order number (in your Paddle receipt), the e-mail you used at checkout and the machine code. Your <strong>licence key</strong> is shown at once and e-mailed to you from <a href="mailto:license@norbrio.eu">license@norbrio.eu</a>.</li>
<li>Paste the key into the License window and click Activate.</li>
<li>Your subscription renews automatically. You can cancel or change it any time from the link in your Paddle receipt.</li></ol>
<p>Questions? Write to <a href="mailto:{SITE['support']}">{SITE['support']}</a> with your order number.</p></main>'''
    return page("Thank you — Norbrio", body)

def legal(name, title, body):
    upd = SITE["legal_updated"]
    b = body.replace("{SELLER}", seller()).replace("{SUPPORT}", SITE["support"]).replace("{NIE}", SITE["nie"]).replace("{ADDRESS}", SITE["address"]).replace("{OWNER}", SITE["owner"])
    b = b.replace("{PRODUCTS}", ", ".join(f'<a href="{p["id"]}.html">{E(p["name"])}</a>' for p in LIVE))
    (DIST / name).write_text(page(f"{title} — Norbrio", f'<main class="legal"><h1>{E(title)}</h1><p class="meta">Last updated: {upd}</p>{b}</main>'), encoding="utf-8")

def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copy(SRC / "style.css", DIST / "style.css")
    if (SRC / "img").exists():
        shutil.copytree(SRC / "img", DIST / "img")
    if (SRC / "downloads").exists():
        shutil.copytree(SRC / "downloads", DIST / "downloads")
    (DIST / "index.html").write_text(index_page(), encoding="utf-8")
    for p in LIVE:
        (DIST / f"{p['id']}.html").write_text(product_page(p), encoding="utf-8")
    (DIST / "thank-you.html").write_text(thank_you_page(), encoding="utf-8")
    for f in sorted((SRC / "legal").glob("*.html")):
        title = re.search(r"<!--\s*title:\s*(.*?)\s*-->", f.read_text(encoding="utf-8")).group(1)
        legal(f.name, title, f.read_text(encoding="utf-8"))
    if SITE.get("cname"):
        (DIST / "CNAME").write_text(SITE["cname"] + "\n")
    # Compliance gate: nothing Persian or Iran-related may ship (Sam's rule 7).
    bad = re.compile(r"[؀-ۿ]|\bIran\b|Tehran|\+98|\.ir\b|fa-IR", re.I)
    for f in DIST.rglob("*.html"):
        m = bad.search(f.read_text(encoding="utf-8"))
        if m:
            raise SystemExit(f"BLOCKED: {f.name} contains forbidden text: {m.group(0)!r}")
    if SITE.get("private"):
        # Private mode (Sam, 9 Dec 2026): publish nothing but a blank holding page until launch.
        # The full site is still built above so the checks run; it is just not published.
        shutil.rmtree(DIST)
        DIST.mkdir()
        hold = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
                '<meta name="robots" content="noindex, nofollow"><title>norbrio.eu</title></head>'
                '<title></title></head><body></body></html>').replace('<title>norbrio.eu</title></head>', '')
        (DIST / "index.html").write_text(hold, encoding="utf-8")
        (DIST / "404.html").write_text(hold, encoding="utf-8")
        (DIST / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
        if SITE.get("cname"):
            (DIST / "CNAME").write_text(SITE["cname"] + "\n")
        tc = SITE.get("test_checkout")
        if tc and SITE.get("paddle_token"):
            # Temporary unlisted page for the end-to-end licence test (Sam, 12 Dec 2026). Remove after the test.
            (DIST / f"{tc['path']}.html").write_text(f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex, nofollow"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Checkout</title><script src="https://cdn.paddle.com/paddle/v2/paddle.js"></script></head>
<body style="font:16px/1.5 system-ui,sans-serif;max-width:34rem;margin:3rem auto;padding:0 1rem">
<p id="s">Opening the secure checkout...</p><button onclick="go()">Open checkout</button>
<script>
Paddle.Initialize({{token:"{SITE['paddle_token']}",eventCallback:function(e){{
 if(e.name==="checkout.completed"&&e.data&&e.data.transaction_id){{
  document.getElementById("s").textContent="Paid. Order: "+e.data.transaction_id;}}}}}});
function go(){{Paddle.Checkout.open({{items:[{{priceId:"{tc['price']}",quantity:1}}],settings:{{displayMode:"overlay"}}}});}}
go();
</script></body></html>''', encoding="utf-8")
            print("PRIVATE MODE: + temporary test checkout page")
        print("PRIVATE MODE: published a holding page only")
    print("built", len(list(DIST.iterdir())), "files")

if __name__ == "__main__":
    main()
