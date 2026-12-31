#!/usr/bin/env python3
"""Build the norbrio.eu static site from src/ into dist/.

Add or update a product: edit src/products.json (new entry, new version,
new changelog line, price), run `python3 build.py`, commit, push.
Every page is generated, so header, footer, prices and legal links stay
consistent across all products.
"""
import hashlib, os
import json, html, pathlib, shutil, re, datetime

ROOT = pathlib.Path(__file__).parent
SRC, DIST = ROOT / "src", ROOT / "dist"
SITE = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
PRODUCTS = json.loads((SRC / "products.json").read_text(encoding="utf-8"))
# LOADBRIO_PREVIEW=1 or BOQ_PREVIEW=1 builds that sales page closed ("Review only", noindex, no checkout).
PRODUCTS = [dict(p, status="coming_soon", sales_open=False, preview=True, card_only=False)
            if os.environ.get(p["id"].upper() + "_PREVIEW") == "1" and p["id"] in ("loadbrio", "boq") else p
            for p in PRODUCTS]
LOAD, BOQ = (next(p for p in PRODUCTS if p["id"] == key) for key in ("loadbrio", "boq"))
RELEASE, BOQ_OPEN = LOAD.get("sales_open"), BOQ.get("sales_open")
LIVE = [p for p in PRODUCTS if p.get("status") in ("available", "beta")]
SOON = [p for p in PRODUCTS if p.get("status") == "coming_soon"]
SOON_PAGES = [p for p in SOON if not p.get("card_only")]  # card_only: homepage card, no product page
ACCOUNT_URL = "https://license.norbrio.eu/account"

ICONS = {
    "broom": '<path d="M7 25l9-9m-2-2l9-9M12 18l-6 7h9l4-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
    "thermo": '<path d="M14 6a3 3 0 0 1 6 0v12a6 6 0 1 1-6 0z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M17 12v9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M24 9h3M24 13h3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "list": '<path d="M7 9h2M7 16h2M7 23h2M13 9h12M13 16h12M13 23h12" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>',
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
    """Homepage card for an announced product without its own page. Opens the launch notice form.
    Once the sale is open it links to the product page."""
    if p.get("sales_open"):
        return f'''<a class="pcard" href="{E(p['id'])}.html">
      <div class="pcard-top">{icon(p)}<div><h3>{E(p['name'])}</h3><span class="chip">{E(p['platform'])} &#183; {E(p['category'])}</span></div>{status_pill(p)}</div>
      <p>{E(p['lead'])}</p>
      <p class="ai"><b>AI</b>{E(p['ai_short'])}</p>
      <p style="font-size:15px">{E(p['notice'])}</p>
      <div class="pcard-foot"><span class="card-price">from <b>{euro(p['price_month'])}</b>/month</span><span class="card-cta">View plans &rarr;</span></div></a>'''
    return f'''<a class="pcard" href="notify.html?product={E(p['id'])}">
      <div class="pcard-top">{icon(p)}<div><h3>{E(p['name'])}</h3><span class="chip">{E(p['category'])}</span></div>{status_pill(p, eta=False)}</div>
      <p>{E(p['tagline'])}</p>
      <p class="ai"><b>AI</b>{E(p['ai'])}</p>
      <div class="pcard-foot"><span class="card-cta">{E(p['cta'])} &rarr;</span></div></a>'''

E = html.escape

def euro(n):
    return f"€{n:g}"

def seller():
    s = SITE
    return f"{s['owner']}, self-employed (autónomo), tax ID (NIE) {s['nie']}, {s['address']}"

availability = '' if RELEASE else ', coming soon'
boq_link, boq_note = ("boq.html", "For Revit") if BOQ_OPEN else ("index.html#products", "Coming soon")
PRODUCTS_MENU = f'''<div class="dd"><button type="button" aria-expanded="false" aria-controls="products-menu">Products<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg></button><div class="dd-menu" id="products-menu"><a href="cadcleaner.html"><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 25l9-9m-2-2l9-9M12 18l-6 7h9l4-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></span><span><b>CadCleaner</b><small>For Revit</small></span></a><a href="loadbrio.html"><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M14 6a3 3 0 0 1 6 0v12a6 6 0 1 1-6 0z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M17 12v9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b>Loadbrio</b><small>For AutoCAD{availability}</small></span></a><a href="{boq_link}"><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 9h2M7 16h2M7 23h2M13 9h12M13 16h12M13 23h12" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b>Norbrio BOQ</b><small>{boq_note}</small></span></a></div></div>'''


LOCKUP = '<svg class="lockup" viewBox="0 0 1250 296" aria-hidden="true"><g transform="translate(-585 -306)"><path fill="currentColor" d="M593 406L651 375L706 412V346L766 316V594H706V474L653 440V594H593Z"/><path fill="none" stroke="#BBA27B" stroke-width="13" d="M764 317L955 430M904.5 346V594"/></g><g transform="translate(118 -742) scale(.95 1.35)"><path fill="none" stroke="currentColor" stroke-width="12" stroke-linejoin="miter" d="M495.5 682a40 25.5 0 1 0 80 0a40 25.5 0 1 0-80 0M636 656.5H696C716 656.5 716 682.5 696 682.5H641M666 683L708 711M779.5 656.5H835C852 656.5 852 680.5 835 680.5H779.5M835 680.5C855 680.5 855 706.5 835 706.5H779.5V652M907 656.5H967C987 656.5 987 682.5 967 682.5H912M937 683L979 711M1043 652V711M1100.5 682a40 25.5 0 1 0 80 0a40 25.5 0 1 0-80 0"/><path fill="currentColor" d="M355 711V652H366L431 703V652H440V711H429L364 660V711Z"/></g></svg>'

def nav():
    return f'''<header class="top"><div class="wrap">
  <a class="logo" href="index.html" aria-label="Norbrio home">
    {LOCKUP}
  </a>
  <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-menu">Menu</button>
  <nav id="site-menu" class="main" aria-label="Main">{PRODUCTS_MENU}<a href="index.html#custom">Custom tools</a><a href="contact.html">Support</a><a class="nav-account" href="{ACCOUNT_URL}">My account</a></nav>
</div></header>'''

def footer():
    s = SITE
    return f'''<footer><div class="wrap">
  <div><span class="foot-logo">{LOCKUP}</span>MEP software for Revit and AutoCAD.<br><a href="{ACCOUNT_URL}">My account</a><a href="mailto:{E(s['support'])}">{E(s['support'])}</a></div>
  <div><a href="terms.html">Terms of Sale</a><a href="refund.html">Refund Policy</a><a href="eula.html">End User Licence Agreement</a><a href="professional-use.html">Professional Use Notice</a></div>
  <div><a href="privacy.html">Privacy Policy</a><a href="security.html">Security &amp; Support Policy</a><a href="legal-notice.html">Legal Notice (Aviso legal)</a><span>© {datetime.date.today().year} Norbrio. Autodesk, Revit and AutoCAD are registered trademarks of Autodesk, Inc. Norbrio is not affiliated with or endorsed by Autodesk.</span></div>
</div></footer>'''

def page(title, body, desc="", script="", *, path, review=False, styles=""):
    root = "https://" + SITE["cname"] + "/"
    url = E(root + path)
    description = E(desc or SITE["description"])
    hidden = review or SITE.get("noindex") or path == "thank-you.html"
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{description}">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32">
<link rel="preload" href="/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{E(root)}og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Norbrio | MEP software for Revit, BIM and AutoCAD">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{E(root)}og.jpg">
{'<meta name="robots" content="noindex, nofollow">' if hidden else ''}
<link rel="stylesheet" href="style.css">{styles}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{nav()}
{body}
{footer()}
{script}
<script defer src="site.js"></script>
</body>
</html>
'''

def buy_button(p, plan):
    if p.get("preview"):
        return f'<button type="button" class="btn primary" disabled>Buy {plan}</button>'
    pid = p.get("paddle", {}).get(plan)
    if SITE.get("paddle_token") and pid and p.get("sales_open"):
        discount = p["paddle"].get("discount") if plan == "annual" else None
        extra = f' data-discount="{discount}"' if discount else ""
        return f'<button class="btn primary buy" type="button" data-price="{pid}"{extra}>Buy {plan}</button>'
    return '<span class="btn soon" aria-disabled="true">Coming soon</span>'

def legal_link(p, key, label):
    path = p[key]
    if p.get("preview") and not (SRC / "legal" / path).is_file():
        return f'<span aria-disabled="true" data-target="{E(path)}">{label} (pending)</span>'
    return f'<a href="{E(path)}">{label}</a>'


def annual_plan(p):
    """Annual plan with an introductory first year. Both prices have the same size and colour."""
    first, later = euro(p["price_year_first"]), euro(p["price_year"])
    return f'''<div class="plan best"><span class="tag">Introductory price</span><h3>Annual</h3>
      <div class="two-prices"><div class="price">{first} <small>first year</small></div><div class="price">{later} <small>per year after</small></div></div>
      <p class="terms"><strong>{first} for the first year, then {later} per year.</strong> The introductory price is for your first purchase.</p>
      <ul><li>{E(p['licence'])}</li><li>All updates while subscribed</li><li>Renews every year at {later}. Manage or cancel in <a href="{ACCOUNT_URL}">My account</a>.</li></ul>
      {buy_button(p, "annual")}</div>'''


def plans(p):
    refund_link_intro = " See the" if p["refund"].endswith(".") else " — see the"
    transfer = f'<li>{E(p["transfer"])}</li>' if p.get("transfer") else ""
    extra = ""
    if p.get("notice"):
        extra = (f'<div><h2 style="font-size:1.1rem">{E(p["notice_title"])}</h2><p>{E(p["notice"])}</p></div>'
                 f'<p class="small">{p["trial_days"]}-day free trial {E(p["trial_detail"])}</p>')
    savings = p["price_month"] * 12 - p["price_year"]
    amount = f'<p>Save {euro(savings)} a year</p>' if p.get("notice") else ""
    save = round(100 - p["price_year"] / (p["price_month"] * 12) * 100)
    annual = annual_plan(p) if p.get("price_year_first") else f'''<div class="plan best"><span class="tag">Save {save}%</span><h3>Annual</h3><div class="price">{euro(p['price_year'])} <small>/ year</small></div>{amount}
      <ul><li>{E(p['licence'])}</li><li>All updates while subscribed</li>{transfer}<li>Renews every year. Manage or cancel in <a href="{ACCOUNT_URL}">My account</a>.</li></ul>
      {buy_button(p, "annual")}</div>'''
    return f'''{extra}<div class="plans">
    <div class="plan"><h3>Monthly</h3><div class="price">{euro(p['price_month'])} <small>/ month</small></div>
      <ul><li>{E(p['licence'])}</li><li>All updates while subscribed</li><li>Renews every month. Manage or cancel in <a href="{ACCOUNT_URL}">My account</a>.</li></ul>
      {buy_button(p, "monthly")}</div>
    {annual}
  </div>
  <p class="renew-note small"><strong>How renewal works:</strong> Your subscription renews automatically until you cancel. To cancel, open <a href="{ACCOUNT_URL}">My account</a> and choose <strong>Manage subscription</strong>, or use the link in your Paddle receipt. You keep access until the end of the period already paid. The new key is picked up by the add-in on its own. To ask for a refund within 15 days of your first purchase, open <a href="{ACCOUNT_URL}">My account</a> and choose <strong>Request a refund</strong>.</p>
  <p class="muted small">{p['trial_days']}-day free trial. Prices in euros, including VAT for customers in the EU; for other countries the checkout shows any sales tax that applies. Payments are processed by Paddle.com, our online reseller and Merchant of Record. By buying you accept the {legal_link(p, 'terms', 'Terms of Sale')} and the {legal_link(p, 'eula', 'End User Licence Agreement')}. {E(p['refund'])}{refund_link_intro} <a href="refund.html">Refund Policy</a>.</p>'''

def download_block(p):
    if p.get("preview"):
        return '<button class="btn" type="button" disabled>Download free trial</button>'
    d = p.get("download")
    if not d or not p.get("sales_open"):
        return ""
    link = f'''<p class="dl"><a class="btn" href="{d['file']}" download>Download free trial (MSI, {d['size_kb']} KB)</a></p>
  <p class="muted small">Version {E(p['version'])} for Windows. Includes a {p['trial_days']}-day free trial; by installing you accept the {legal_link(p, 'eula', 'End User Licence Agreement')}.</p>'''
    if d.get("sha256"):
        return link + f'<p class="small" style="overflow-wrap:anywhere">SHA-256: {E(d["sha256"])}</p>'
    return link + f'''
  <div class="install-tip small">&#10003; {E(p['install_tip'])}
    <details><summary>First install: two quick clicks</summary>
    Windows may say <em>"Windows protected your PC"</em>: click <strong>More info</strong> &rarr; <strong>Run anyway</strong>. {E(p['install_action'])} <strong>{E(p['install_choice'])}</strong> once.</details></div>'''

def checkout_script(p):
    """Paddle.js overlay checkout. Loaded only on product pages and only when a live token is set."""
    tok = SITE.get("paddle_token")
    if not tok or not p.get("sales_open"):
        return ""
    # With an introductory price the annual button passes the discount; visitors cannot remove it or add another code.
    intro = p.get("price_year_first")
    discount = "\n      discountId: b.dataset.discount || null," if intro else ""
    fixed = ", showAddDiscounts: false, allowDiscountRemoval: false" if intro else ""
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
      items: [{{ priceId: b.dataset.price, quantity: 1 }}],{discount}
      settings: {{ displayMode: "overlay", theme: "light", locale: "en", allowLogout: true{fixed} }}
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
          <video controls playsinline preload="metadata" poster="img/demo-poster.jpg" aria-label="CAD cleanup in Revit">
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
    def pending(f):
        return p.get("preview") and not (SRC / f).is_file()
    shots = "".join(f'<figure class="pending"><div>Screenshot to follow</div><figcaption>{E(c)}</figcaption></figure>' if pending(f) else
                    f'<figure><a href="{E(f)}" target="_blank" rel="noopener"><img src="{E(f)}" alt="{E(c)}" loading="lazy"></a><figcaption>{E(c)}</figcaption></figure>'
                    for f, c in (p.get("screenshots") or []))
    gallery = f'<h2 id="screenshots">Screenshots</h2><div class="shots">{shots}</div>' if shots else ""
    return f'{gallery}<h2 id="guide">Getting started</h2><ol class="guide">{steps}</ol>'

# Only the sales page needs these rules. Keep the shared stylesheet byte-stable.
SALES_STYLE = """<style>
.pp-top{grid-template-rows:auto 1fr}
.buy-card button:disabled{opacity:.68;cursor:not-allowed}
.workflow{display:grid;gap:24px;min-width:0}
.workflow section{background:var(--paper);border:1px solid var(--line);border-radius:22px;padding:clamp(20px,3vw,36px)}
.workflow li{margin:12px 0;line-height:1.55}
.workflow ol,.workflow ul{padding-left:1.4em}
.workflow p{margin:16px 0}
@media(min-width:1001px){.buy-card{grid-column:2;grid-row:1/3}}
</style>"""


INTRO_STYLE = """<style>
.buy-card button:disabled{opacity:.68;cursor:not-allowed}
.two-prices{display:flex;flex-wrap:wrap;gap:4px 22px}
.two-prices .price small{display:block;font-size:15px;color:var(--ink);line-height:1.4}
.buy-card .terms{font-size:15px;line-height:1.5;margin:10px 0 0}
.features{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:22px 36px}
.workflow .features p{margin:0}
.workflow .modules{list-style:none;padding:0;margin:0 0 28px}
.workflow .modules+h3~h3{margin-top:24px}
.workflow section>p{margin:0}
.workflow .pp-h2{margin-bottom:18px}
#guide{margin-top:56px}
.safe{margin-top:0}
.modules{display:flex;flex-wrap:wrap;gap:10px}
.workflow .modules li{margin:0;border:1px solid var(--line-2);border-radius:999px;padding:6px 14px;font-size:15px}
.pending>div{display:grid;place-items:center;aspect-ratio:16/8;border:2px dashed var(--line-2);border-radius:10px;color:var(--muted)}
</style>"""


def feature_panel(p):
    """Features and modules beside the price card (products with a module list)."""
    if not p.get("modules"):
        return ""
    features = "".join(f"<article><h3>{E(title)}</h3><p>{E(text)}</p></article>" for title, text in p["features"])
    modules = "".join(f"<li>{E(m)}</li>" for m in p["modules"])
    notes = "".join(f"<h3>{E(title)}</h3><p>{E(text)}</p>" for title, text in p["notes"])
    return f'''<div class="workflow"><section id="features"><h2 class="pp-h2">What it does</h2><div class="features">{features}</div></section>
<section><h2 class="pp-h2">{len(p["modules"])} takeoff modules</h2><ul class="modules">{modules}</ul>{notes}</section></div>'''


def product_details(p):
    if p.get("install"):
        points = "".join(f"<li>{E(v)}</li>" for v in p["points"])
        steps = "".join(f"<li>{E(v)}</li>" for v in p["install"])
        confirm = " (to be confirmed)" if p.get("preview") else ""
        return f'''<div class="workflow"><section id="features">
<h2 class="pp-h2">What it does{confirm}</h2><ul>{points}</ul><p>{E(p["ai"])}</p>
<a href="professional-use.html">Professional Use Notice</a></section>
<section><h2 class="pp-h2">Installation</h2><ol>{steps}</ol>
<p>{legal_link(p, "eula", p["name"] + " EULA")} · {legal_link(p, "terms", p["name"] + " Terms")} · <a href="privacy.html">Privacy</a> · <a href="contact.html">Contact support</a></p></section></div>'''
    features = "".join(
        f"<article><h3>{E(title)}</h3><p>{E(detail)}</p></article>"
        for title, detail in p["features"]
    )
    if not p.get("modules"):
        features += f'<p>{E(p["limits"])}</p>'
    log = "".join(
        f"<h3>{E(v)} · {E(date)}</h3><p>{E(note)}</p>"
        for v, date, note in p["changelog"]
    )
    if p.get("preview") and not log:
        log = "<p>Release notes (pending)</p>"
    links = (f' · {legal_link(p, "eula", p["name"] + " EULA")} · <a href="{E(p["terms"])}">Terms of Sale</a> · <a href="refund.html">Refund Policy</a>'
             ' · <a href="privacy.html">Privacy Policy</a> · <a href="professional-use.html">Professional Use Notice</a>') if p.get("modules") else ""
    opening = ('<section class="pp-sec alt"><div class="wrap">' if p.get("modules") else
               f'<section class="pp-sec alt" id="features"><div class="wrap"><h2 class="pp-h2">What it does</h2>{features}')
    return f'''{opening}
<div class="safe"{' id="ai"' if p.get("ai_short") else ""}><div><h3>{E(p["safety_title"])}</h3><p>{E(p["safety"])}</p></div><div><h3>Model data and licensing</h3><p>{E(p["privacy"])} See our <a href="privacy.html">Privacy Policy</a>.</p></div></div></div></section><section class="pp-sec"><div class="wrap">{guide_block(p)}</div></section><section class="pp-sec alt" id="changes"><div class="wrap"><h2 class="pp-h2">Release notes</h2>{log}<a href="contact.html">Contact support</a>{links}</div></section>'''


def product_page(p):
    review = p.get("preview", False)
    lead = p.get("lead") or p["summary"]
    details = product_details(p)
    compact = bool(p.get("install"))
    version = "Review only" if review else "v" + p["version"]
    if p.get("notice"):
        versions = ", ".join(map(str, p["tested_versions"])) or "TBD, only as tested"
        requirements = p.get("requirements") or f'Windows and {p["host"]}. Versions: {versions}'
        facts = f'<li><b>{E(p["licence"])}</b></li><li>{E(p["refund"])}</li>'
    else:
        requirements = p["requirements"]
        facts = "\n            ".join(
            f'<li><b>{E(label)}</b>' + (f'<span>{E(detail.format(**p["download"]))}</span>' if detail else "") + "</li>"
            for label, detail in p["facts"])
    badges = f'''<li><span class="pill live">{E(version)}</span></li>
            <li>{E(requirements)}</li>'''
    if p.get("badge"):
        badges += f'\n            <li>{E(p["badge"])}</li>'
    body = f'''<main id="main" class="pp" data-product>


<section class="pp-head">
  <span class="blob b1"></span><span class="blob b2" style="background:#eae6de"></span>
  <div class="wrap">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html#products">Products</a><span aria-hidden="true">/</span><span aria-current="page">{E(p["name"])}</span></nav>
    <div class="pp-top">
      <div class="pp-id">
        <span class="pp-icon" aria-hidden="true"><svg viewBox="0 0 32 32">{ICONS[p["icon"]]}</svg></span>
        <div class="pp-title">
          <h1>{E(p["name"])}</h1>
          <p class="pp-by">by <a href="index.html#why">Norbrio</a> &#183; add-in for {E(p["host"])} </p>
          <ul class="pp-badges" aria-label="At a glance">
            {badges}
          </ul>
          <p class="pp-lead">{E(lead)}</p>
          <ul class="pp-facts">
            {facts}
          </ul>
        </div>
      </div>

      <aside class="buy-card" id="pricing" aria-label="Buy {E(p["name"])}">
        {plans(p)}{download_block(p)}</aside>{details if compact else feature_panel(p)}
    </div>
  </div>
</section>


{"" if compact else details}</main>'''
    return page(p["page_title"], body, lead, checkout_script(p), path=p["id"] + ".html",
                review=review, styles=SALES_STYLE if compact else SALES_STYLE + INTRO_STYLE if p.get("price_year_first") else "")


def soon_page(p):
    pts = "".join(f"<li>{E(x)}</li>" for x in p.get("points", []))
    body = f'''<main id="main" class="band"><div class="wrap hero-grid">
  <div>
    <p class="eyebrow">{icon(p)}<span>{E(p['name'])} for {E(p['platform'])}</span> {status_pill(p)}</p>
    <h1>{E(p['tagline'])}</h1>
    <p class="lead">{E(p['summary'])}</p>
    <div class="cta"><a class="btn primary" href="notify.html?product={E(p['id'])}">Notify me at launch</a><a class="btn" href="index.html#products">See available tools</a></div>
    <p class="note line">You get one e-mail when {E(p["name"])} goes on sale. Then we delete your address from the list. See our <a href="privacy.html">Privacy Policy</a>.</p>
  </div>
  <div class="soon-panel"><h2>Planned features</h2><ul class="ticks">{pts}</ul><p>{E(p["ai"])}</p><a href="professional-use.html">Professional Use Notice</a></div>
</div></main>'''
    return page(f"{p['name']} for {p['platform']} (coming soon) — Norbrio", body, p["summary"], path=p["id"] + ".html")

def index_page():
    catalogue = {item["id"]: item for item in PRODUCTS}
    p, load, boq = (catalogue[key] for key in ("cadcleaner", "loadbrio", "boq"))
    cad_points = "".join(f"<li>{E(v)}</li>" for v in (p["features"][0][0], p["undo"], p["features"][2][0]))
    badge = '<span class="pill live">Available</span>' if RELEASE else f'<span class="pill soon">{E(load["eta"])}</span>'
    load_url, load_label = (("loadbrio.html", "View plans") if RELEASE else
                            ("notify.html?product=loadbrio", "Get notified at launch"))
    card_badge = badge if RELEASE else '<span class="pill soon">Coming soon</span>'
    card_price = f'From {euro(load["price_month"])} / month' if RELEASE else "Expected " + E(load["eta"])
    def names(items, end):
        text = ", ".join(items[:-1]) + (" and " if items[1:] else "") + items[-1]
        return f"{text} {'are' if items[1:] else 'is'} {end}."
    order = [p, load, boq]
    ready = [i["name"] for i in order if i.get("sales_open")]
    planned = [i["name"] for i in order if not i.get("sales_open")]
    intro = names(ready, "available now") + (" " + names(planned, "in development") if planned else "")
    if BOQ_OPEN:
        boq_range, boq_lead, boq_url, boq_cta = "Bill of quantities in Revit", E(boq["summary"]), "boq.html", "View plans"
        boq_points = boq["points"]
    else:
        boq_range, boq_url, boq_cta = "Bill of Quantities, AI link planned", "notify.html?product=boq", "Get notified at launch"
        boq_lead = "Norbrio BOQ is in development. It is planned to measure the MEP elements in your model and prepare the quantity lists for your project."
        boq_points = ["Quantities for ducts, pipes, fittings, valves and equipment", "Revit schedules and Excel export", "Ask your own AI assistant about your quantities"]
    boq_points = "".join(f"<li>{E(v)}</li>" for v in boq_points)
    load_points = "".join(f"<li>{E(v)}</li>" for v in load["points"])
    body = f'''<main id="main">

<section class="hero band" aria-label="Featured tools">
  <span class="blob b1"></span><span class="blob b2"></span><span class="blob b3"></span><span class="blob b4"></span>
  <div class="wrap">
    <h1 class="hero-title"><span class="dot" aria-hidden="true"></span>MEP software for Revit, BIM and AutoCAD</h1>
    <div class="slider" data-interval="7000" aria-roledescription="carousel">
      <div class="slides">

        <div class="slide hero-grid on" role="tabpanel" aria-roledescription="slide" aria-label="1 of 4: Norbrio">
          <div>
            <h2 class="display">Specialised software for MEP engineers.</h2>
            <p class="lead">Norbrio develops Revit and AutoCAD plugins for mechanical, electrical and plumbing teams working in BIM. Use a ready-made plugin, or ask us to build one with code and AI for your own workflow.</p>
            <div class="cta"><a class="btn red" href="#products">See the plugins</a><a class="btn" href="#custom">Request a custom tool</a></div>
          </div>
          <div class="stage"><div class="window"><ul class="range">
            <li><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 25l9-9m-2-2l9-9M12 18l-6 7h9l4-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></span><span><b>CadCleaner</b><small>CAD files in Revit models</small></span><span class="pill live">Available</span></li>
            <li><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M14 6a3 3 0 0 1 6 0v12a6 6 0 1 1-6 0z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M17 12v9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b>Loadbrio</b><small>HVAC loads in AutoCAD{"" if RELEASE else ", AI planned"}</small></span>{badge}</li>
            <li><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 9h2M7 16h2M7 23h2M13 9h12M13 16h12M13 23h12" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b>Norbrio BOQ</b><small>{boq_range}</small></span>{status_pill(boq)}</li>
            <li><span class="mi"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 7v18M7 16h18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b>Your tool</b><small>Made for your team</small></span><span class="pill soon">On request</span></li>
          </ul></div></div>
        </div>

        <div class="slide hero-grid" role="tabpanel" aria-roledescription="slide" aria-label="2 of 4: CadCleaner">
          <div>
            <p class="eyebrow"><span class="picon" style="--accent:var(--red)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 25l9-9m-2-2l9-9M12 18l-6 7h9l4-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></span><span><b style="color:var(--ink)">CadCleaner</b> for Revit</span><span class="pill live">Available</span></p>
            <h2 class="display">{E(p["tagline"])}</h2>
            <p class="lead">{E(p["summary"])}</p>
            <div class="cta"><a class="btn red" href="cadcleaner.html#pricing"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0l-4.5-4.5M12 15l4.5-4.5M5 19h14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>Try it free</a><a class="btn" href="cadcleaner.html">Learn more</a></div>
            <p class="note"><span>{p["trial_days"]}-day free trial</span><span>from {euro(p["price_month"])}/month</span><span>No admin rights</span></p>
          </div>
          <div class="stage">
            <div class="window"><div class="window-bar"><i></i><i></i><i></i><span>CadCleaner &#8212; CAD Files</span></div><img src="img/cadcleaner-files.jpg" alt="CadCleaner lists every imported and linked CAD file in a Revit model with its status, placement, layers and size." width="1600" height="915"></div>
            <div class="float f1"><span class="ic" style="background:var(--red)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 14L4 9l5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></span><div><b>{E(p["undo"])}</b></div></div>
            <div class="float f2"><span class="ic" style="background:var(--green)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h10M4 18h7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></span><div><b>Export CSV</b><small>for audits and BIM meetings</small></div></div>
          </div>
        </div>

        <div class="slide hero-grid" role="tabpanel" aria-roledescription="slide" aria-label="3 of 4: Loadbrio">
          <div>
            <p class="eyebrow"><span class="picon" style="--accent:var(--blue)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M14 6a3 3 0 0 1 6 0v12a6 6 0 1 1-6 0z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M17 12v9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b style="color:var(--ink)">Loadbrio</b> for AutoCAD</span>{badge}</p>
            <h2 class="display">{E(load["tagline"])}</h2>
            <p class="lead">{E(load["lead"] if RELEASE else load["summary"])}</p>
            <div class="cta"><a class="btn blue" href="{load_url}">{load_label}</a></div>
          </div>
          <div class="stage">
            <div class="window" style="padding:clamp(20px,4vw,48px)">
              <h3>{"Features" if RELEASE else "Planned features"}</h3>
              <ul style="padding:1em;line-height:1.75">{load_points}</ul>
              <a href="professional-use.html">Professional Use Notice</a>
            </div>
          </div>
        </div>

        <div class="slide hero-grid" role="tabpanel" aria-roledescription="slide" aria-label="4 of 4: Norbrio BOQ">
          <div>
            <p class="eyebrow"><span class="picon" style="--accent:var(--ink)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 9h2M7 16h2M7 23h2M13 9h12M13 16h12M13 23h12" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><b style="color:var(--ink)">Norbrio BOQ</b> for Revit</span>{status_pill(boq)}</p>
            <h2 class="display">Bill of quantities from your Revit model.</h2>
            <p class="lead">{boq_lead}</p>
            <div class="cta"><a class="btn primary" href="{boq_url}">{boq_cta}</a></div>
          </div>
          <div class="stage">
            <div class="window" style="padding:clamp(20px,4vw,48px)">
              <h3>{"Features" if BOQ_OPEN else "Planned features"}</h3>
              <ul style="padding:1em;line-height:1.75">{boq_points}</ul>
            </div>
          </div>
        </div>
      </div>
      <div class="slider-ui">
        <div class="tabs" role="tablist" aria-label="Choose a slide">
          <button class="tab" role="tab" type="button"><span class="ti" style="background:var(--lav);color:var(--ink)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 7v18M7 16h18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span>Norbrio<small>Overview</small></span><i class="bar"></i></button>
          <button class="tab" role="tab" type="button" style="--tc:var(--red)"><span class="ti" style="background:var(--red)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 25l9-9m-2-2l9-9M12 18l-6 7h9l4-5" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg></span><span>CadCleaner<small>Revit</small></span><i class="bar"></i></button>
          <button class="tab" role="tab" type="button" style="--tc:var(--blue)"><span class="ti" style="background:var(--blue)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M14 6a3 3 0 0 1 6 0v12a6 6 0 1 1-6 0z" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round"/></svg></span><span>Loadbrio<small>AutoCAD</small></span><i class="bar"></i></button>
          <button class="tab" role="tab" type="button" style="--tc:var(--ink)"><span class="ti" style="background:var(--paper-2);color:var(--ink)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 9h2M7 16h2M7 23h2M13 9h12M13 16h12M13 23h12" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><span><span class="long">Norbrio </span>BOQ<small>Revit</small></span><i class="bar"></i></button>

        </div>
        <div class="arrows">
          <button class="icon-btn" type="button" data-pause aria-label="Pause slides"><svg class="paus" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6v12M15 6v12" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg><svg class="play" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z" fill="currentColor"/></svg></button>
          <button class="icon-btn" type="button" data-prev aria-label="Previous tool"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
          <button class="icon-btn" type="button" data-next aria-label="Next tool"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="strip" aria-label="What we work with"><div class="wrap">
  <div class="stat"><b>MEP</b><span>Mechanical, electrical, plumbing</span></div>
  <div class="stat"><b>BIM</b><span>Tools for model-based projects</span></div>
  <div class="stat"><b>Revit</b><span>Plugins for your models</span></div>
  <div class="stat"><b>AutoCAD</b><span>Plugins for your drawings</span></div>
  <div class="stat"><b>Code + AI</b><span>To automate repeated work</span></div>
</div></section>

<section class="band" id="products"><div class="wrap">
  <div class="section-row">
    <div class="section-head reveal"><span class="kicker" style="--k:var(--red)">Products</span><h2>Plugins for MEP work</h2><p>{intro}</p></div>
  </div>
  <div class="pgrid" tabindex="0" role="group" aria-label="Plugins">
    <a class="pcard reveal" href="cadcleaner.html">
      <div class="pcard-top"><span class="picon" style="--accent:var(--red)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M7 25l9-9m-2-2l9-9M12 18l-6 7h9l4-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></span><div><h3>CadCleaner</h3><span class="chip">Revit &#183; Model health</span></div><span class="pill live">Available</span></div>
      <p>{E(p["tagline"])}</p>
      <ul>{cad_points}</ul>
      <div class="pcard-foot"><span class="card-price">from <b>{euro(p["price_month"])}</b>/month</span><span class="card-cta">Explore &rarr;</span></div>
    </a>
    <a class="pcard blue reveal" data-d="100" href="loadbrio.html">
      <div class="pcard-top"><span class="picon" style="--accent:var(--blue)"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M14 6a3 3 0 0 1 6 0v12a6 6 0 1 1-6 0z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M17 12v9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></span><div><h3>Loadbrio</h3><span class="chip">AutoCAD &#183; HVAC loads</span></div>{card_badge}</div>
      <p>{E(load["tagline"])}</p>
      <p class="ai"><b>AI</b>{E(load["ai"])}</p>
      <p style="font-size:15px">{E(load["notice"])}</p>
      <div class="pcard-foot"><span class="card-price">{card_price}</span><span class="card-cta">{"View plans" if RELEASE else "Get notified"} &rarr;</span></div>
    </a>
    {teaser_card(boq)}
  </div>
</div></section>

<section class="band feature" id="custom"><div class="wrap">
  <div><h2>Need a tool nobody sells?</h2><p>We build Revit and AutoCAD plugins, BIM automation and AI-assisted tools on request. Tell us which MEP task your team repeats, and we will tell you whether we can build it.</p><a class="btn primary" href="contact.html">Describe your task</a></div>
  <ol><li><span><b>You describe the task</b>By e-mail, in your own words.</span></li><li><span><b>We review it</b>We come back with questions and a clear yes or no.</span></li><li><span><b>We agree the scope</b>Work starts only after you approve it.</span></li></ol>
</div></section>

<section class="band" id="why"><div class="wrap">
  <div class="mission"><h2>Why Norbrio</h2><div>
    <p class="big">We build software that helps MEP designers and engineers do better work in less time.</p>
    <p>MEP is our own field. We make Revit and AutoCAD plugins, BIM automation and AI-assisted tools for the tasks we know from our own projects, and we keep developing them as the technology moves on.</p>
  </div></div>
  <div class="why" tabindex="0" role="group" aria-label="Why Norbrio">
    <div class="w1"><span class="wi"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17v3h3l5.3-5.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span><h3>Made by MEP engineers</h3><p>Our tools start from problems we meet in our own building services and BIM projects.</p></div>
    <div class="w2"><span class="wi"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M12 9a3 3 0 1 0 0 6a3 3 0 0 0 0-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span><h3>One tool, one job</h3><p>Each plugin solves one task well. You choose and pay for only the ones you need.</p></div>
    <div class="w3"><span class="wi"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h2M10 17h10M16 5v4M8 15v4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span><h3>Shaped around your work</h3><p>When no plugin fits, we look at your workflow and agree a custom one with you.</p></div>
    <div class="w4"><span class="wi"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16v12H4zM4 7l8 6 8-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span><h3>Support you can reach</h3><p>Write to {E(SITE["support"])}. You get an answer within two working days.</p></div>
  </div>
  <div class="help-line" id="support"><div><h2>Need help?</h2><p>Licence, install or a bug: tell us and we will get back to you.</p></div><a class="btn" href="contact.html">Contact support</a></div>
</div></section>
</main>'''
    return page("Norbrio | MEP software for Revit, BIM and AutoCAD", body,
                "Specialised MEP software: Revit and AutoCAD plugins for BIM teams, and custom tools built with code and AI on request.", path="")


def contact_page():
    body = f'''<main id="main">
<section class="page-hero band" style="padding-bottom:24px">
  <span class="blob b2"></span><span class="blob b1"></span>
  <div class="wrap" style="position:relative">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a><span aria-hidden="true">/</span><span>Contact us</span></nav>
    <h1>Let's <span class="grad">talk</span>.</h1>
    <p class="lead">Licence help, a bug to report, team or office licences, or a custom tool request. We answer within two working days (Monday&#8211;Friday, Central European Time).</p>
  </div>
</section>
<section class="band" style="padding-top:24px"><div class="wrap split">
  <div class="info-list reveal">
    <a href="mailto:{E(SITE["support"])}" style="--c:var(--violet);--c-l:var(--violet-l)"><span class="ii"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3 7l9 6 9-6" fill="none" stroke="currentColor" stroke-width="2"/></svg></span><div><b>{E(SITE["support"])}</b><span>For everything. A reply within two working days.</span></div></a>
    <a href="https://license.norbrio.eu/account" style="--c:var(--red);--c-l:var(--red-l)"><span class="ii"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="8" cy="15" r="4" fill="none" stroke="currentColor" stroke-width="2"/><path d="M11 12l8-8m-3 3l2 2" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></span><div><b>My account</b><span>Keys, renewals, invoices and cancelling.</span></div></a>
    <a href="security.html" style="--c:var(--green);--c-l:var(--green-l)"><span class="ii"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l7 3v5c0 4.5-3 8.5-7 10-4-1.5-7-5.5-7-10V6z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg></span><div><b>Security and support policy</b><span>Supported versions and how to report a security issue.</span></div></a>
    <a href="legal-notice.html" style="--c:var(--amber);--c-l:var(--amber-l)"><span class="ii"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h7l5 5v13H7z M14 3v5h5" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg></span><div><b>Legal notice</b><span>Company details (Aviso legal).</span></div></a>
  </div>
  <form action="mailto:{E(SITE["support"])}" method="post" enctype="text/plain" autocomplete="off" class="form-card reveal" data-d="120" data-api="https://license.norbrio.eu/v1/contact">
    <div class="trap" aria-hidden="true"><label for="ct-web">Leave this empty</label><input id="ct-web" name="website" tabindex="-1" autocomplete="off"></div>
    <div class="fgrid">
      <div><label for="ct-name">Your name</label><input id="ct-name" name="name" maxlength="100" data-label="Name" autocomplete="name" required><p class="field-err">Enter your name</p></div>
      <div><label for="ct-email">E-mail</label><input id="ct-email" name="email" type="email" data-label="E-mail" autocomplete="email" placeholder="name@company.com" required><p class="field-err">Enter a valid e-mail</p></div>
      <div class="full"><label for="ct-topic">Topic</label><select id="ct-topic" name="topic" data-label="Topic"><option>Licence or payment</option><option>Bug report</option><option>Team or office licences</option><option>Custom tool request</option><option>Something else</option></select></div>
      <div class="full"><label for="ct-msg">Message</label><textarea id="ct-msg" name="message" maxlength="5000" data-label="Message" placeholder="For a bug, include the tool version and your Revit or AutoCAD version." required></textarea><p class="field-err">Write a short message</p></div>
    </div>
    <div class="form-foot">
      <p>Your message goes straight to {E(SITE["support"])}. We reply to the e-mail address you enter. Norbrio handles team and custom requests by e-mail and invoices them directly. See our <a href="privacy.html">Privacy Policy</a>.</p>
      <button class="btn primary" type="submit">Send message</button>
    </div>
    <div class="form-ok" role="status"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M5 12l4 4 10-10" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>Message sent. We reply within two working days.</div>
    <p class="form-bad" role="alert" hidden>Your message was not sent. Please try again, or write to <a href="mailto:{E(SITE["support"])}">{E(SITE["support"])}</a>.</p>
  </form>
</div></section>
</main>'''
    return page("Contact Norbrio", body, "Get help with licences, installation and product questions.", path="contact.html")


def notify_page():
    """Launch notice form. Lists every "coming_soon" product; the ids must also be in launches.json on the licence server."""
    soon = [p for p in PRODUCTS if p.get("status") == "coming_soon"]
    picks = "".join(f'<label class="pick"><input type="checkbox" name="products" value="{E(p["id"])}"><span><b>{E(p["name"])}</b>'
                    f'<small>{E(p["category"])}{" · expected " + E(p["eta"]) if p.get("eta") else ""}</small></span></label>' for p in soon)
    support = E(SITE["support"])
    form = f'''<form action="mailto:{support}" method="post" enctype="text/plain" class="form-card notify" data-api="https://license.norbrio.eu/v1/notify">
    <div class="trap" aria-hidden="true"><label for="nt-web">Leave this empty</label><input id="nt-web" name="website" tabindex="-1" autocomplete="off"></div>
    <fieldset><legend>Which tools?</legend>{picks}<p class="field-err" role="alert">Choose at least one tool</p></fieldset>
    <label for="nt-email">E-mail</label><input id="nt-email" name="email" type="email" maxlength="254" autocomplete="email" placeholder="name@company.com" required>
    <div class="form-foot">
      <p>You get one e-mail per tool when it goes on sale. Then we delete your address from the list. See our <a href="privacy.html">Privacy Policy</a>.</p>
      <button class="btn primary" type="submit">Notify me</button>
    </div>
    <div class="form-ok" role="status"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M5 12l4 4 10-10" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg><span>Check your inbox and open the link to confirm. Without it we cannot e-mail you.</span></div>
    <p class="form-bad" role="alert" hidden>That did not work. Please try again later, or write to <a href="mailto:{support}">{support}</a>.</p>
  </form>''' if soon else '<p class="lead">All our tools are available now. <a href="index.html#products">See the tools</a></p>'
    body = f'''<main id="main"><section class="page-hero band"><div class="wrap split">
  <div>
    <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a><span aria-hidden="true">/</span><span>Launch notice</span></nav>
    <h1>Hear when it is ready.</h1>
    <p class="lead">Leave your e-mail and we will write to you when the tool goes on sale.</p>
  </div>
  {form}
</div></section></main>'''
    return page("Launch notice | Norbrio", body, "Get one e-mail when a new Norbrio tool goes on sale.", path="notify.html")


def thank_you_page():
    body = f'''<main id="main" class="legal"><h1>Thank you for your order</h1>
<p class="lead">Your payment was received by Paddle.com, our reseller. You will get a receipt from Paddle by e-mail.</p>
<h2>What happens next</h2>
<ol><li>Install the add-in, start Revit and open the product's <strong>License</strong> window. Copy your <strong>machine code</strong>.</li>
<li>Open <a href="https://license.norbrio.eu/activate">license.norbrio.eu/activate</a>, enter your order number (in your Paddle receipt), the e-mail you used at checkout and the machine code. Your <strong>licence key</strong> is shown at once and e-mailed to you from license@norbrio.eu.</li>
<li>Paste the key into the License window and click Activate.</li>
<li>Your subscription renews automatically. You can cancel or change it any time from the link in your Paddle receipt.</li></ol>
<p>Questions? Write to <a href="mailto:{SITE['support']}">{SITE['support']}</a> with your order number.</p></main>'''
    return page("Thank you — Norbrio", body, path="thank-you.html")

def legal(name, title, body):
    updated = re.search(r"<!--\s*updated:\s*(.*?)\s*-->", body)
    upd = E(updated.group(1) if updated else SITE["legal_updated"])
    b = body.replace("{SELLER}", seller()).replace("{SUPPORT}", SITE["support"]).replace("{NIE}", SITE["nie"]).replace("{ADDRESS}", SITE["address"]).replace("{OWNER}", SITE["owner"])
    b = b.replace("{PRODUCTS}", ", ".join(f'<a href="{p["id"]}.html">{E(p["name"])}</a>' for p in LIVE))
    (DIST / name).write_text(page(f"{title} — Norbrio", f'<main id="main" class="legal"><h1>{E(title)}</h1><p class="meta">Last updated: {upd}</p>{b}</main>', path=name), encoding="utf-8")

def check_release_dates(paths):
    for path in paths:
        data = path.read_bytes()
        for marker in (b"{EFFECTIVE}", b"{RELEASE_DATE}"):
            if marker in data:
                raise SystemExit(f"Release blocked: replace {marker.decode()} in {path.relative_to(ROOT)}")


SELLER_PAGES = {"terms.html", "refund.html", "eula.html", "boq-eula.html", "privacy.html", "security.html", "legal-notice.html"}
FIELD = re.compile(r"@[A-Z][A-Z0-9_]*@|\{[A-Z][A-Z0-9_]*\}")


def check_output(root):
    owner = " ".join(SITE["owner"].casefold().split())
    for path in root.rglob("*"):
        if not path.is_file() or (path.suffix not in {".html", ".js", ".css", ".svg", ".txt", ".xml"} and path.name != "CNAME"):
            continue
        data = html.unescape(path.read_text(encoding="utf-8"))
        if path.suffix == ".html" and FIELD.search(data):
            raise SystemExit(f"Unresolved placeholder in {path.name}")
        if path.relative_to(root).as_posix() not in SELLER_PAGES:
            visible = re.sub(r"<[^>]*>", " ", data)
            if owner in " ".join(data.casefold().split()) or owner in " ".join(visible.casefold().split()):
                raise SystemExit(f"Unexpected seller identity in {path.name}")


GATES = {
    "loadbrio": dict(name="Loadbrio", host="AutoCAD", file="Loadbrio", versions=None,
                     legal={"eula": "loadbrio-eula.html", "terms": "loadbrio-terms.html"}),
    "boq": dict(name="Norbrio BOQ", host="Revit", file="(?:Norbrio-?)?BOQ", versions=["2023", "2027"],
                legal={"eula": "boq-eula.html", "terms": "terms.html"}),
}
UNFINISHED = re.compile(r"\b(?:TBD|Planned|pending|Review\s+only|to be confirmed|to follow)\b", re.I)
# Claims that Norbrio BOQ must not make: other versions as a range, standards, certification.
BOQ_CLAIMS = re.compile(r"2023\s*(?:-|–|—|to)\s*2027|SMACNA|\bcertified\b|\baccura(?:te|cy)\b", re.I)


def check_release(p, src):
    """One release gate per product. The build stops while an open product is incomplete."""
    gate = GATES[p["id"]]

    def require(ok, item):
        if not ok:
            raise SystemExit(f"{gate['name']} release blocked: {item}")

    require(bool(p.get("sales_open")) == (p["status"] == "available"), "status and sales_open disagree")
    if not p.get("sales_open"):
        return
    versions = p.get("tested_versions")
    require(isinstance(versions, list) and versions and all(
        re.fullmatch(r"20\d\d", str(v)) for v in versions)
        and gate["versions"] in (None, [str(v) for v in versions]), f"tested {gate['host']} versions")
    d = p.get("download") or {}
    name = d.get("file") or ""
    require(re.fullmatch(rf"downloads/{gate['file']}-[\w.-]+\.msi", name, re.I)
            and (src / name).is_file(), "MSI file")
    installer = src / name
    require(installer.stat().st_size and d.get("size_kb") == (installer.stat().st_size + 1023) // 1024, "MSI size")
    require(d.get("sha256") == hashlib.sha256(installer.read_bytes()).hexdigest(), "MSI SHA-256")
    prices = p.get("paddle") or {}
    for plan in ("monthly", "annual"):
        require(re.fullmatch(r"pri_[a-z0-9]{26}", prices.get(plan) or ""), plan + " price")
    require(prices["monthly"] != prices["annual"], "distinct prices")
    for key, file in gate["legal"].items():
        require(p.get(key) == file and (src / "legal" / file).is_file()
                and (src / "legal" / file).stat().st_size, file)
    require(p.get("version"), "version")
    if p["id"] == "boq":
        require(re.fullmatch(r"dsc_[a-z0-9]{26}", prices.get("discount") or ""), "discount")
        require(p.get("requirements") == "Autodesk Revit 2023 and 2027 on Windows", "Revit versions text")
        require(p.get("changelog") and p["changelog"][0][0] == p["version"], "release notes")
        for file, _ in p["screenshots"]:
            require((src / file).is_file(), file)
        rendered = product_page(p).replace(SALES_STYLE + INTRO_STYLE, "")
        require("€190 for the first year, then €260 per year." in rendered and "€26 <small>/ month" in rendered, "price text")
        require(rendered.count(f'data-discount="{prices["discount"]}"') == 1, "discount on the annual button")
        require(not BOQ_CLAIMS.search(rendered), "claim that is not allowed")
        require(not UNFINISHED.search(teaser_card(p) + p["summary"] + " ".join(p["points"])), "unfinished card")
    else:
        require(p.get("install") and len(p["install"]) == 4, "installation steps")
        require(p.get("points") and all(v.strip() for v in p["points"]), "features")
        require(p.get("ai") == "Planned: AI assistance", "AI line")
        require("coming soon" not in p["page_title"].lower(), "page title")
        rendered = product_page(p).replace("<p>Planned: AI assistance</p>", "", 1)
    require(not UNFINISHED.search(rendered), "unfinished page")


def main():
    for p in (LOAD, BOQ):
        check_release(p, SRC)
    check_release_dates(p for p in SRC.rglob("*") if p.suffix.lower() in {".html", ".json", ".css", ".js"} and p.is_file())
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copy(SRC / "style.css", DIST / "style.css")
    shutil.copy(SRC / "site.js", DIST / "site.js")
    shutil.copytree(SRC / "fonts", DIST / "fonts")
    (DIST / "contact.html").write_text(contact_page(), encoding="utf-8")
    (DIST / "notify.html").write_text(notify_page(), encoding="utf-8")
    if (SRC / "img").exists():
        shutil.copytree(SRC / "img", DIST / "img")
    if (SRC / "downloads").exists():
        shutil.copytree(SRC / "downloads", DIST / "downloads")
    # Files of a product that is not on sale stay out of the site; its preview shows the screenshots only.
    for p in PRODUCTS:
        if not p.get("sales_open"):
            closed = [(p.get("download") or {}).get("file")]
            if not p.get("preview"):
                closed += [file for file, _ in p.get("screenshots", [])]
            for file in filter(None, closed):
                (DIST / file).unlink(missing_ok=True)
    (DIST / "index.html").write_text(index_page(), encoding="utf-8")
    for p in LIVE:
        (DIST / f"{p['id']}.html").write_text(product_page(p), encoding="utf-8")
    for p in SOON_PAGES:
        (DIST / f"{p['id']}.html").write_text(product_page(p) if p.get("preview") else soon_page(p), encoding="utf-8")
    (DIST / "thank-you.html").write_text(thank_you_page(), encoding="utf-8")
    for f in sorted((SRC / "legal").glob("*.html")):
        title = re.search(r"<!--\s*title:\s*(.*?)\s*-->", f.read_text(encoding="utf-8")).group(1)
        legal(f.name, title, f.read_text(encoding="utf-8"))
    if SITE.get("cname"):
        (DIST / "CNAME").write_text(SITE["cname"] + "\n")
    for asset in ("favicon.ico", "favicon.svg", "og.jpg"):
        shutil.copy(SRC / asset, DIST / asset)
    if not SITE.get("private") and not SITE.get("noindex"):
        root = "https://" + SITE["cname"] + "/"
        urls = ["", "contact.html", "notify.html"] + [p["id"] + ".html" for p in LIVE]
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
    check_output(DIST)
    print("built", len(list(DIST.iterdir())), "files")

if __name__ == "__main__":
    main()
