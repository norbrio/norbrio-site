"""Exercise the actual builder in isolation. No real downloads or checkout."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run(expected=None):
    (src / "products.json").write_text(json.dumps(products), encoding="utf-8")
    env = os.environ.copy()
    env.pop("LOADBRIO_PREVIEW", None)
    result = subprocess.run([sys.executable, "-X", "utf8", "build.py"], cwd=root,
                            env=env, capture_output=True, encoding="utf-8")
    if expected:
        assert result.returncode and "Loadbrio release blocked: " + expected in result.stderr, result.stderr
        print("Blocked:", expected)
    else:
        assert not result.returncode, result.stderr


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    src = root / "src"
    shutil.copy("build.py", root)
    for folder in ("fonts", "downloads", "legal"):
        (src / folder).mkdir(parents=True)
    for asset in ("style.css", "site.js", "favicon.ico", "favicon.svg", "og.jpg"):
        (src / asset).touch()
    site = dict(cname="example.invalid", description="Test", owner="Fixture Owner",
                legal_updated="test", address="", nie="", support="support@example.invalid", paddle_token="dummy")
    (src / "site.json").write_text(json.dumps(site))
    products = json.loads(Path("src/products.json").read_text(encoding="utf-8"))
    p = next(item for item in products if item["id"] == "loadbrio")
    # This fixture has no Norbrio BOQ files, and boq_gate.py tests that product. Keep it closed here.
    next(item for item in products if item["id"] == "boq").update(status="coming_soon", sales_open=False)
    dist = root / "dist"
    assert not p.get("eta"), "Loadbrio has no approved public sale date"
    p.update(status="coming_soon", sales_open=False)
    run()
    home = (dist / "index.html").read_text(encoding="utf-8")
    notify = 'href="notify.html?product=loadbrio">Get notified at launch</a>'
    plans = 'href="loadbrio.html">View plans</a>'
    assert notify in home and plans not in home
    page = (dist / "loadbrio.html").read_text(encoding="utf-8")
    notification_page = (dist / "notify.html").read_text(encoding="utf-8")
    for html in (home, page, notification_page):
        assert "January 2027" not in html and "Coming soon · " not in html
    assert 'class="pill soon">Coming soon</span>' in home and 'class="pill soon">Coming soon</span>' in page

    msi = "downloads/Loadbrio-test.msi"
    content = b"fixture only"
    (src / msi).write_bytes(content)
    download = dict(file=msi, size_kb=1, sha256=hashlib.sha256(content).hexdigest())
    prices = dict(monthly="pri_" + "a"*26, annual="pri_" + "b"*26)
    # Also prove a stale ETA is suppressed after a real release.
    p.update(status="available", sales_open=True, eta="Fixture release date", tested_versions=["2099"], version="test",
             download=download, paddle=prices, points=["Fixture feature"])
    for key in ("terms", "eula"):
        (src / "legal" / p[key]).write_text("<!-- title: Fixture -->Fixture")
    run()
    page = (dist / "loadbrio.html").read_text(encoding="utf-8")
    home = (dist / "index.html").read_text(encoding="utf-8")
    assert "loadbrio.html" in (dist / "sitemap.xml").read_text()
    assert "For AutoCAD, coming soon" not in home and p["eta"] not in home
    assert plans in home and notify not in home
    assert 'Statutory rights are unaffected. See the <a href="refund.html">Refund Policy</a>.' in page
    assert home.count("View plans") >= 2 and "Loadbrio are available now" in home
    assert "noindex" not in page and page.count('data-price="') == 2 and msi in page
    assert "Planned: AI assistance" in page
    for target, key, reason in (
        (p, "tested_versions", "tested AutoCAD versions"),
        (p, "download", "MSI file"), (download, "size_kb", "MSI size"),
        (download, "sha256", "MSI SHA-256"), (prices, "monthly", "monthly price"),
        (prices, "annual", "annual price"),
    ):
        value = target.pop(key)
        run(reason)
        target[key] = value
    for key in ("terms", "eula"):
        path = src / "legal" / p[key]
        body = path.read_bytes()
        path.unlink()
        run(p[key])
        path.write_bytes(body)
    (src / msi).write_bytes(b"tampered")
    run("MSI SHA-256")
    (src / msi).unlink()
    run("MSI file")
    (src / msi).write_bytes(content)
    for word in ("TBD", "Planned", "pending", "Review only"):
        p["points"] = [word]
        run("unfinished page")
        print("Rejected", word)
