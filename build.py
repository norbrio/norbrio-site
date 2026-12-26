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
SOON = [p for p in PRODUCTS if p.get("status") == "coming_soon"]
ACCOUNT_URL = "https://license.norbrio.eu/account"

ICONS = {
    "list": '<path d="M7 9h2M7 16h2M7 23h2M13 9h12M13 16h12M13 23h12" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>',
    "broom": '<path d="M7 25l9-9m-2-2l9-9M12 18l-6 7h9l4-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
    "thermo": '<path d="M14 6a3 3 0 0 1 6 0v12a6 6 0 1 1-6 0z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M17 12v9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M24 9h3M24 13h3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
}

def icon(p):
    return (f'<span class="picon" style="--accent:{E(p.get("accent","#16191d"))}"><svg viewBox="0 0 32 32" aria-hidden="true">'
            f'{ICONS.get(p.get("icon"), "")}</svg></span>')

def status_pill(p, eta=True):
    st = p.get("status")
    if st == "coming_soon":
        return f'<span class="pill soon">Coming soon{(" · " + E(p["eta"])) if eta and p.get("eta") else ""}</span>'
    if st == "beta":
        return '<span class="pill beta">Beta</span>'
    return '<span class="pill live">Available</span>'

def teaser_card(p):
    """Homepage card for an announced product without its own page. Opens an e-mail to support."""
    return f'''<a class="pcard" href="mailto:{E(SITE['support'])}?subject={E(p['mail_subject'])}">
      <div class="pcard-top">{icon(p)}<div><h3>{E(p['name'])}</h3><span class="chip">{E(p['category'])}</span></div>{status_pill(p, eta=False)}</div>
      <p>{E(p['tagline'])}</p>
      <div class="pcard-foot"><span class="card-cta">{E(p['cta'])} &rarr;</span></div></a>'''

def product_card(p):
    if p.get("status") == "coming_soon":
        foot = (f'<span class="card-price">Expected {E(p.get("eta","soon"))}</span>'
                f'<span class="card-cta">Get notified &rarr;</span>')
    else:
        foot = (f'<span class="card-price">from {euro(p["price_month"])}/month · {p["trial_days"]}-day free trial</span>'
                f'<span class="card-cta">View &rarr;</span>')
    return f'''<a class="pcard" href="{p['id']}.html">
      <div class="pcard-top">{icon(p)}<div><h3>{E(p['name'])}</h3><span class="chip">{E(p['platform'])} · {E(p.get('category',''))}</span></div>{status_pill(p, eta=False)}</div>
      <p>{E(p['tagline'])}</p>
      <div class="pcard-foot">{foot}</div></a>'''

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
    <svg class="lockup" viewBox="0 0 1250 296" aria-hidden="true"><g transform="translate(-585 -306)"><path fill="currentColor" d="M593 406L651 375L706 412V346L766 316V594H706V474L653 440V594H593Z"/><path fill="none" stroke="#BBA27B" stroke-width="13" d="M764 317L955 430M904.5 346V594"/></g><g transform="translate(118 -742) scale(.95 1.35)"><path fill="none" stroke="currentColor" stroke-width="12" stroke-linejoin="miter" d="M495.5 682a40 25.5 0 1 0 80 0a40 25.5 0 1 0-80 0M636 656.5H696C716 656.5 716 682.5 696 682.5H641M666 683L708 711M779.5 656.5H835C852 656.5 852 680.5 835 680.5H779.5M835 680.5C855 680.5 855 706.5 835 706.5H779.5V652M907 656.5H967C987 656.5 987 682.5 967 682.5H912M937 683L979 711M1043 652V711M1100.5 682a40 25.5 0 1 0 80 0a40 25.5 0 1 0-80 0"/><path fill="currentColor" d="M355 711V652H366L431 703V652H440V711H429L364 660V711Z"/></g></svg>
  </a>
  <nav class="main" aria-label="Main"><a href="index.html#products">Products</a>{items}<a href="index.html#support">Support</a><a class="nav-account" href="{ACCOUNT_URL}">My account</a></nav>
</div></header>'''

def footer():
    s = SITE
    return f'''<footer><div class="wrap">
  <div><span class="foot-logo"><svg class="lockup" viewBox="0 0 1250 296" aria-hidden="true"><g transform="translate(-585 -306)"><path fill="currentColor" d="M593 406L651 375L706 412V346L766 316V594H706V474L653 440V594H593Z"/><path fill="none" stroke="#BBA27B" stroke-width="13" d="M764 317L955 430M904.5 346V594"/></g><g transform="translate(118 -742) scale(.95 1.35)"><path fill="none" stroke="currentColor" stroke-width="12" stroke-linejoin="miter" d="M495.5 682a40 25.5 0 1 0 80 0a40 25.5 0 1 0-80 0M636 656.5H696C716 656.5 716 682.5 696 682.5H641M666 683L708 711M779.5 656.5H835C852 656.5 852 680.5 835 680.5H779.5M835 680.5C855 680.5 855 706.5 835 706.5H779.5V652M907 656.5H967C987 656.5 987 682.5 967 682.5H912M937 683L979 711M1043 652V711M1100.5 682a40 25.5 0 1 0 80 0a40 25.5 0 1 0-80 0"/><path fill="currentColor" d="M355 711V652H366L431 703V652H440V711H429L364 660V711Z"/></g></svg></span>MEP software for Revit and AutoCAD.<br><a href="{ACCOUNT_URL}">My account</a>{E(s['support'])}</div>
  <div><a href="terms.html">Terms of Sale</a><a href="refund.html">Refund Policy</a><a href="eula.html">End User Licence Agreement</a><a href="professional-use.html">Professional Use Notice</a></div>
  <div><a href="privacy.html">Privacy Policy</a><a href="security.html">Security &amp; Support Policy</a><a href="legal-notice.html">Legal Notice (Aviso legal)</a><span>© {datetime.date.today().year} Norbrio. Autodesk, Revit and AutoCAD are registered trademarks of Autodesk, Inc. Norbrio is not affiliated with or endorsed by Autodesk.</span></div>
</div></footer>'''

def page(title, body, desc="", script="", *, path):
    root = "https://" + SITE["cname"] + "/"
    url = E(root + path)
    description = E(desc or SITE["description"])
    hidden = SITE.get("noindex") or path == "thank-you.html"
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{description}">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{E(root)}og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Norbrio CadCleaner in Revit">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{E(root)}og.jpg">
{'<meta name="robots" content="noindex, nofollow">' if hidden else ''}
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
      <ul><li>1 licence for 1 computer</li><li>All updates while subscribed</li><li>Renews every month. Manage or cancel in <a href="{ACCOUNT_URL}">My account</a>.</li></ul>
      {buy_button(p, "monthly")}</div>
    <div class="plan best"><span class="tag">Save {save}%</span><h3>Annual</h3><div class="price">{euro(p['price_year'])} <small>/ year</small></div>
      <ul><li>1 licence for 1 computer</li><li>All updates while subscribed</li><li>Move the licence to a new computer</li><li>Renews every year. Manage or cancel in <a href="{ACCOUNT_URL}">My account</a>.</li></ul>
      {buy_button(p, "annual")}</div>
  </div>
  <p class="renew-note small"><strong>How renewal works:</strong> Your subscription renews automatically until you cancel. To cancel, open <a href="{ACCOUNT_URL}">My account</a> and choose <strong>Manage subscription</strong>, or use the link in your Paddle receipt. You keep access until the end of the period already paid. The new key is picked up by the add-in on its own.</p>
  <p class="muted small">{p['trial_days']}-day free trial. Prices in euros, including VAT for customers in the EU; for other countries the checkout shows any sales tax that applies. Payments are processed by Paddle.com, our online reseller and Merchant of Record. By buying you accept the <a href="terms.html">Terms of Sale</a> and the <a href="eula.html">End User Licence Agreement</a>. 30-day money-back guarantee — see the <a href="refund.html">Refund Policy</a>.</p>'''

def download_block(p):
    d = p.get("download")
    if not d or not p.get("sales_open"):
        return ""
    return f'''<p class="dl"><a class="btn" href="{d['file']}" download>Download free trial (MSI, {d['size_kb']} KB)</a></p>
  <p class="muted small">Version {E(p['version'])} for Windows. Includes a {p['trial_days']}-day free trial; by installing you accept the <a href="eula.html">End User Licence Agreement</a>.</p>
  <div class="install-tip small">&#10003; Installs in about a minute, no admin rights needed.
    <details><summary>First install: two quick clicks</summary>
    Windows may say <em>"Windows protected your PC"</em>: click <strong>More info</strong> &rarr; <strong>Run anyway</strong>. In Revit, choose <strong>Always Load</strong> once.</details></div>'''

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
    if p.get("demo"):
        cards = "".join(
            f'<figure><a class="detail" href="{E(f)}" aria-label="Enlarge {E(title)}"><img src="{E(f)}" alt="{E(title)} in Revit" loading="lazy"><span>＋ Enlarge</span></a>'
            f'<figcaption><h3>{E(title)}</h3>{E(description)}</figcaption></figure>'
            for f, title, description in p["screenshots"])
        return f"""<section class="walkthrough">
          <h2 id="demo">Watch a CAD cleanup in Revit</h2>
          <p>36 seconds · No sound. Watch eight entries become five, then see how to undo a full cleanup in a separate example.</p>
          <video controls playsinline preload="none" poster="img/demo-poster.jpg" aria-label="CAD cleanup in Revit">
            <source src="{E(p['demo'])}" type="video/mp4">
            <a href="{E(p['demo'])}">Download the demo</a>
          </video>
          <h2 id="screenshots">How it works</h2>
          <img class="toolstrip" src="img/cad-tools.jpg" alt="CAD Cleaner tools on the Revit ribbon">
          <div class="shots">{cards}</div>
          <dialog class="viewer" aria-labelledby="shot-title">
            <header><strong id="shot-title"></strong><button type="button" class="btn">Close ×</button></header>
            <div class="canvas"><img src="{E(p['screenshots'][0][0])}" alt="{E(p['screenshots'][0][1])} in Revit"></div>
          </dialog>
          <script>
          (() => {{
            const viewer = document.querySelector('.viewer');
            if (!viewer.showModal) return;
            const image = viewer.querySelector('img');
            for (const link of document.querySelectorAll('.detail')) {{
              link.addEventListener('click', event => {{
                if (event.ctrlKey || event.metaKey || event.shiftKey) return;
                event.preventDefault();
                image.src = link.href;
                image.alt = link.querySelector('img').alt;
                viewer.querySelector('strong').textContent = image.alt;
                viewer.showModal();
                viewer.querySelector('.canvas').scrollTo(0, 0);
              }});
            }}
            viewer.querySelector('button').onclick = () => viewer.close();
            viewer.onclick = event => {{ if (event.target === viewer) viewer.close(); }};
          }})();
          </script>
          <h2 id="guide">Getting started</h2><ol class="guide">{steps}</ol>
        </section>"""
    shots = "".join(f'<figure><a href="{E(f)}" target="_blank" rel="noopener"><img src="{E(f)}" alt="{E(c)}" loading="lazy"></a><figcaption>{E(c)}</figcaption></figure>'
                    for f, c in (p.get("screenshots") or []))
    gallery = f'<h2 id="screenshots">Screenshots</h2><div class="shots">{shots}</div>' if shots else ""
    return f'{gallery}<h2 id="guide">Getting started</h2><ol class="guide">{steps}</ol>'

def product_page(p):
    feats = "".join(f"<div><h3>{E(a)}</h3><p>{E(b)}</p></div>" for a, b in p["features"])
    log = "".join(f"<tr><td>{E(v)}</td><td>{E(d)}</td><td>{E(n)}</td></tr>" for v, d, n in p["changelog"])
    beta = '<p class="box"><strong>Beta.</strong> This product is in beta: features may change and results must be checked with extra care.</p>' if p["status"] == "beta" else ""
    prof = '<p class="box"><strong>Engineering tool.</strong> This software supports qualified professionals. Its results are not a certified design and must be checked by a competent engineer against the codes, standards and authority requirements that apply to your project. See the <a href="professional-use.html">Professional Use Notice</a>.</p>' if p.get("professional_notice") else ""
    body = f'''<section class="hero band"><div class="wrap">
  <div>
    <p class="eyebrow">{icon(p)}<span>{E(p['name'])} for {E(p['platform'])} · version {E(p['version'])}</span></p>
    <h1>{E(p['tagline'])}</h1>
    <p class="lead">{E(p['summary'])}</p>
    <div class="cta"><a class="btn primary" href="#pricing">See pricing</a>{'<a class="btn" href="#demo">Watch demo</a>' if p.get('demo') else '<a class="btn" href="#features">Features</a>'}</div>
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
    return page(f"{p['name']} for {p['platform']} — Norbrio", body, p["summary"], checkout_script(p), path=p["id"] + ".html")

def soon_page(p):
    pts = "".join(f"<li>{E(x)}</li>" for x in p.get("points", []))
    mail = f"mailto:{E(SITE['support'])}?subject={E(p['id'].capitalize())}"
    body = f'''<section class="hero band"><div class="wrap">
  <div>
    <p class="eyebrow">{icon(p)}<span>{E(p['name'])} for {E(p['platform'])}</span> {status_pill(p)}</p>
    <h1>{E(p['tagline'])}</h1>
    <p class="lead">{E(p['summary'])}</p>
    <div class="cta"><a class="btn primary" href="{mail}">Notify me at launch</a><a class="btn" href="index.html#products">See available tools</a></div>
    <p class="note">We use your address for one launch e-mail and delete it afterwards. See our <a href="privacy.html">Privacy Policy</a>.</p>
  </div>
  <div class="soon-panel"><h3>Planned features</h3><ul class="ticks">{pts}</ul></div>
</div></section>'''
    return page(f"{p['name']} for {p['platform']} (coming soon) — Norbrio", body, p["summary"], path=p["id"] + ".html")

def index_page():
    cards = "".join(product_card(p) for p in LIVE + SOON)
    body = f'''<section class="hero band"><div class="wrap">
  <div>
    <p class="eyebrow"><span>Tools for Autodesk Revit and AutoCAD</span></p>
    <h1>Small tools that fix the everyday problems in your models.</h1>
    <p class="lead">Norbrio add-ins each do one job well: cleaner Revit models, faster HVAC loads. Built by MEP and BIM engineers who use them on real projects.</p>
    <div class="cta"><a class="btn primary" href="#products">See the tools</a><a class="btn" href="{ACCOUNT_URL}">My account</a></div>
    <p class="note">Try CadCleaner free · monthly or annual · cancel any time</p>
  </div>
  <div class="sheet" role="img" aria-label="A Revit plan being cleaned up">{SHEET}</div>
</div></section>
<section class="band" id="products"><div class="wrap">
  <h2>Products</h2>
  <p class="muted">One licence per tool, per computer. New tools are added regularly.</p>
  <div class="pgrid">{cards}</div>
</div></section>
<section class="band alt" id="why"><div class="wrap">
  <h2>Why Norbrio</h2>
  <div class="why">
    <div><h3>Made by engineers</h3><p>Every tool starts from a problem we hit on our own MEP and BIM projects, and is tested on real models.</p></div>
    <div><h3>Review before cleanup</h3><p>See which CAD files, views and sheets are affected before anything is removed. Save a backup first, and check the result before you save the model.</p></div>
    <div><h3>Fair and simple</h3><p>Low monthly or annual prices, a free trial, a 30-day money-back guarantee and a self-service licence portal.</p></div>
    <div><h3>Your data stays yours</h3><p>CadCleaner processes your model locally. Activation and automatic licence renewal use an online service. See our <a href="privacy.html">Privacy Policy</a>.</p></div>
  </div>
</div></section>
<section class="band" id="support"><div class="wrap supgrid">
  <div><h2>Support</h2>
  <p>Questions, licence help or a bug to report? Write to <a href="mailto:{SITE['support']}">{SITE['support']}</a>. We answer within two working days (Monday–Friday, Central European Time).</p></div>
  <div class="box"><h3>Your licences</h3><p class="muted">See what you bought, when it renews, copy your keys and manage your subscription.</p><a class="btn" href="{ACCOUNT_URL}">Open my account</a></div>
</div></section>'''
    return page("Norbrio — small, focused tools for Revit and AutoCAD", body, path="")

SHEET = '''<svg viewBox="0 0 400 300" preserveAspectRatio="xMidYMid meet">
      <g fill="none" stroke="currentColor" stroke-width="3"><rect x="40" y="40" width="250" height="180"/><path d="M150 40v110M150 180v40M40 130h70M200 130h90"/></g>
      <g fill="none" stroke="var(--muted)" stroke-width="1.2" stroke-dasharray="5 4"><path d="M60 60l80 60M70 200l60-50M210 60l60 50M230 200l40-40M90 90h40M240 170h30"/><circle cx="250" cy="80" r="14"/><circle cx="95" cy="175" r="10"/></g>
      <g stroke="var(--red)" stroke-width="3" stroke-linecap="round"><path d="M300 210l34 34M334 210l-34 34"/></g>
      <text x="40" y="30" font-family="system-ui,sans-serif" font-size="12" fill="var(--muted)">LEVEL 1 — PLAN</text>
      <rect x="250" y="248" width="140" height="44" fill="var(--paper)" stroke="currentColor" stroke-width="2"/>
      <text x="258" y="266" font-family="system-ui,sans-serif" font-size="12" font-weight="700" fill="currentColor">Norbrio</text>
      <text x="258" y="283" font-family="system-ui,sans-serif" font-size="11" fill="var(--muted)">Revit · AutoCAD tools</text>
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
    return page("Thank you — Norbrio", body, path="thank-you.html")

def legal(name, title, body):
    updated = re.search(r"<!--\s*updated:\s*(.*?)\s*-->", body)
    upd = E(updated.group(1) if updated else SITE["legal_updated"])
    b = body.replace("{SELLER}", seller()).replace("{SUPPORT}", SITE["support"]).replace("{NIE}", SITE["nie"]).replace("{ADDRESS}", SITE["address"]).replace("{OWNER}", SITE["owner"])
    b = b.replace("{PRODUCTS}", ", ".join(f'<a href="{p["id"]}.html">{E(p["name"])}</a>' for p in LIVE))
    (DIST / name).write_text(page(f"{title} — Norbrio", f'<main class="legal"><h1>{E(title)}</h1><p class="meta">Last updated: {upd}</p>{b}</main>', path=name), encoding="utf-8")

def check_release_dates(paths):
    for path in paths:
        data = path.read_bytes()
        for marker in (b"{EFFECTIVE}", b"{RELEASE_DATE}"):
            if marker in data:
                raise SystemExit(f"Release blocked: replace {marker.decode()} in {path.relative_to(ROOT)}")


PRODUCTS_MENU = '''<div class="dd"><button type="button" aria-expanded="false" aria-controls="products-menu">Products<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg></button><div class="dd-menu" id="products-menu"><a href="cadcleaner.html"><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 25l9-9m-2-2l9-9M12 18l-6 7h9l4-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></span><span><b>CadCleaner</b><small>For Revit</small></span></a><a href="loadbrio.html"><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M14 6a3 3 0 0 1 6 0v12a6 6 0 1 1-6 0z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M17 12v9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b>Loadbrio</b><small>For AutoCAD, coming soon</small></span></a><a href="index.html#products"><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 9h2M7 16h2M7 23h2M13 9h12M13 16h12M13 23h12" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b>Norbrio BOQ</b><small>Coming soon</small></span></a></div></div>'''


def prototype(name):
    """Render the supplied layout with the current catalogue and checkout."""
    p = next(item for item in LIVE if item["id"] == "cadcleaner")
    load = next(item for item in SOON if item["id"] == "loadbrio")
    body = (SRC / "prototype" / (name + ".html")).read_text(encoding="utf-8")
    fields = {
        "BOQ_CARD": teaser_card(next(item for item in SOON if item.get("card_only") and item["id"] == "boq")).replace(
            '<div class="pcard-foot">', '<p class="ai"><b>AI</b>Planned: ask your own AI assistant about your quantities</p>\n      <div class="pcard-foot">'),
        "CAD_TITLE": E(p["tagline"]), "CAD_SUMMARY": E(p["summary"]),
        "UNDO": E(p["undo"]),
        "CAD_POINTS": "".join(f"<li>{E(v)}</li>" for v in (p["features"][0][0], p["undo"], p["features"][2][0])),
        "LOAD_TITLE": E(load["tagline"]), "LOAD_SUMMARY": E(load["summary"]),
        "LOAD_POINTS": "".join(f"<li>{E(v)}</li>" for v in load["points"]),
        "REVIEW": E(load["summary"].rsplit(". ", 1)[-1]),
        "MONTH": euro(p["price_month"]), "ETA": E(load["eta"]),
        "VERSION": E(p["version"]), "TRIAL": str(p["trial_days"]),
        "SIZE": str(p["download"]["size_kb"]), "REVIT": E(p["revit"]),
        "SUPPORT": E(SITE["support"]),
    }
    script = ""
    if name == "cadcleaner":
        fields["BILLING"] = plans(p) + download_block(p)
        fields["FEATURES"] = "".join(
            f"<article><h3>{E(title)}</h3><p>{E(detail)}</p></article>"
            for title, detail in p["features"]
        ) + f'<p>{E(p["limits"])}</p>'
        fields["GUIDE"] = guide_block(p)
        fields["LOG"] = "".join(
            f"<h3>{E(v)} · {E(date)}</h3><p>{E(note)}</p>"
            for v, date, note in p["changelog"]
        )
        script = checkout_script(p)
    for key, value in fields.items():
        body = body.replace("@" + key + "@", value)
    if re.search(r"@[A-Z_]+@", body):
        raise ValueError(f"Unresolved field in {name}")
    title, description = {
        "index": ("Norbrio | MEP software for Revit, BIM and AutoCAD", "Specialised MEP software: Revit and AutoCAD plugins for BIM teams, and custom tools built with code and AI on request."),
        "cadcleaner": ("CadCleaner for Revit | Norbrio", p["summary"]),
        "contact": ("Contact Norbrio", "Get help with licences, installation and product questions."),
    }[name]
    route = "" if name == "index" else name + ".html"
    script += '<script src="prototype.js" defer></script>'
    result = page(title, body, description, script, path=route)
    return result.replace('href="style.css"', 'href="prototype.css"').replace(
        '<nav class="main"', '<button class="menu-toggle" type="button" aria-expanded="false" '
        'aria-controls="site-menu">Menu</button><nav id="site-menu" class="main"'
    ).replace('<a href="index.html#products">Products</a><a href="cadcleaner.html">CadCleaner</a>', PRODUCTS_MENU + '<a href="index.html#custom">Custom tools</a>'
    ).replace('href="index.html#support"', 'href="contact.html"')


def main():
    check_release_dates(p for p in SRC.rglob("*") if p.suffix.lower() in {".html", ".json", ".css", ".js"} and p.is_file())
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copy(SRC / "style.css", DIST / "style.css")
    if (SRC / "img").exists():
        shutil.copytree(SRC / "img", DIST / "img")
    if (SRC / "downloads").exists():
        shutil.copytree(SRC / "downloads", DIST / "downloads")
    for asset in ("prototype.css", "prototype.js"):
        shutil.copy(SRC / "prototype" / asset, DIST / asset)
    for name in ("index", "contact"):
        (DIST / f"{name}.html").write_text(prototype(name), encoding="utf-8")
    for p in LIVE:
        (DIST / f"{p['id']}.html").write_text(
            prototype("cadcleaner") if p["id"] == "cadcleaner" else product_page(p),
            encoding="utf-8",
        )
    for p in SOON:
        if p.get("card_only"):
            continue
        (DIST / f"{p['id']}.html").write_text(soon_page(p), encoding="utf-8")
    (DIST / "thank-you.html").write_text(thank_you_page(), encoding="utf-8")
    for f in sorted((SRC / "legal").glob("*.html")):
        title = re.search(r"<!--\s*title:\s*(.*?)\s*-->", f.read_text(encoding="utf-8")).group(1)
        legal(f.name, title, f.read_text(encoding="utf-8"))
    if SITE.get("cname"):
        (DIST / "CNAME").write_text(SITE["cname"] + "\n")
    for asset in ("favicon.ico", "favicon.svg", "og.jpg"):
        shutil.copy(SRC / asset, DIST / asset)
    shutil.copy(SRC / "brand/favicon.svg", DIST / "favicon.svg")
    if not SITE.get("private") and not SITE.get("noindex"):
        root = "https://" + SITE["cname"] + "/"
        urls = [""] + [p["id"] + ".html" for p in LIVE]
        urls += sorted(f.name for f in (SRC / "legal").glob("*.html"))
        entries = "".join(f"  <url><loc>{E(root + path)}</loc></url>\n" for path in urls)
        (DIST / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + entries + '</urlset>\n', encoding="utf-8")
        (DIST / "robots.txt").write_text(
            f"User-agent: *\nAllow: /\nSitemap: {root}sitemap.xml\n", encoding="utf-8")
    check_release_dates(DIST.rglob("*.html"))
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
