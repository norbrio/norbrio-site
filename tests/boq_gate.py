"""Norbrio BOQ: closed by default, blocked while incomplete, opened by products.json alone. No real files or IDs."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def build(root, expected=None, **env):
    clean = {k: v for k, v in os.environ.items() if not k.endswith("_PREVIEW")}
    result = subprocess.run([sys.executable, "-X", "utf8", "build.py"], cwd=root, env=clean | env,
                            capture_output=True, encoding="utf-8")
    if expected:
        assert result.returncode and "Norbrio BOQ release blocked: " + expected in result.stderr, (expected, result.stderr)
        print("Blocked:", expected)
    else:
        assert not result.returncode, result.stderr


def fixture(root):
    """A complete release of BOQ made of dummy files. Returns the product list and the BOQ entry."""
    src = root / "src"
    products = json.loads((src / "products.json").read_text(encoding="utf-8"))
    p = next(i for i in products if i["id"] == "boq")
    content = b"fixture only"
    p.update(status="available", sales_open=True, version="9.9.9", changelog=[["9.9.9", "2099-01-01", "First public release."]],
             download=dict(file="downloads/Norbrio-BOQ-9.9.9.msi", size_kb=1, sha256=hashlib.sha256(content).hexdigest()),
             paddle=dict(monthly="pri_" + "a"*26, annual="pri_" + "b"*26, discount="dsc_" + "c"*26))
    (src / p["download"]["file"]).write_bytes(content)
    for file, _ in p["screenshots"]:
        shutil.copy(src / "img/cad-tools.jpg", src / file)
    eula = src / "legal/boq-eula.html"
    if not eula.exists():
        eula.write_text("<!-- title: Fixture EULA -->Fixture")
    for path in (src / "legal").glob("*.html"):      # dates of the legal PR, when it is merged here
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("{EFFECTIVE}", "1 January 2099").replace("{RELEASE_DATE}", "1 January 2099"), encoding="utf-8")
    return products, p


def copy(temp):
    root = Path(temp) / "site"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns(".git", "dist", "review", "__pycache__"))
    return root


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = copy(temp)
        src, dist, data = root / "src", root / "dist", root / "src/products.json"

        def save():
            data.write_text(json.dumps(products), encoding="utf-8")

        committed = json.loads(data.read_text(encoding="utf-8"))
        if not next(i for i in committed if i["id"] == "boq")["sales_open"]:
            build(root)
            assert not (dist / "boq.html").exists() and not [p for p in dist.rglob("*") if re.search(r"boq-(?!eula)", p.name, re.I)]
            assert "/boq.html<" not in (dist / "sitemap.xml").read_text() and 'href="boq.html"' not in (dist / "index.html").read_text()
            normal = {p.relative_to(dist): p.read_bytes() for p in dist.rglob("*") if p.is_file()}
            build(root, BOQ_PREVIEW="1")
            preview = {p.relative_to(dist): p.read_bytes() for p in dist.rglob("*") if p.is_file()}
            page = preview.pop(Path("boq.html")).decode()
            shots = {Path(file) for file, _ in next(i for i in committed if i["id"] == "boq")["screenshots"]}
            assert {k: v for k, v in preview.items() if k not in shots} == normal, "the preview changes another file"
            assert "noindex" in page and "Review only" in page and page.count("disabled>") == 3
            assert not any(x in page for x in ("data-price", "paddle.js", ".msi", "download>"))
            print("Closed: no page by default; the preview adds boq.html and its screenshots only")

        products, p = fixture(root)
        save()
        build(root)
        page, home = ((dist / f).read_text(encoding="utf-8") for f in ("boq.html", "index.html"))
        assert "noindex" not in page and "v9.9.9" in page and "/boq.html<" in (dist / "sitemap.xml").read_text()
        assert page.count("data-price=") == 2 and page.count("data-discount=") == 1 and "%" not in re.sub(r"<style>.*?</style>", "", page, flags=re.S)
        assert "showAddDiscounts: false, allowDiscountRemoval: false" in page and "discountId: b.dataset.discount || null" in page
        assert 'href="boq-eula.html"' in page and "SHA-256: " + p["download"]["sha256"] in page
        assert home.count('href="boq.html"') == 3 and "notify.html?product=boq" not in home
        assert "CadCleaner and Norbrio BOQ are available now. Loadbrio is in development." in home
        assert 'value="boq"' not in (dist / "notify.html").read_text() and 'value="loadbrio"' in (dist / "notify.html").read_text()
        assert "discount" not in (dist / "cadcleaner.html").read_text().lower()
        print("Open: products.json changes the page, menu, card, slide, intro, sitemap and notice form")

        for target, key, value, reason in (
            (p, "tested_versions", [2023, 2024, 2027], "tested Revit versions"), (p, "tested_versions", [], "tested Revit versions"),
            (p, "status", "coming_soon", "status and sales_open disagree"),
            (p, "requirements", "Autodesk Revit 2023–2027 on Windows", "Revit versions text"),
            (p, "version", None, "version"), (p, "changelog", [], "release notes"),
            (p, "eula", "eula.html", "boq-eula.html"), (p, "price_year", 250, "price text"), (p, "price_month", 27, "price text"),
            (p["download"], "file", None, "MSI file"), (p["download"], "size_kb", 2, "MSI size"), (p["download"], "sha256", None, "MSI SHA-256"),
            (p["paddle"], "monthly", None, "monthly price"), (p["paddle"], "annual", None, "annual price"),
            (p["paddle"], "annual", p["paddle"]["monthly"], "distinct prices"), (p["paddle"], "discount", None, "discount"),
            (p, "lead", "TBD", "unfinished"), (p, "lead", "Planned", "unfinished"), (p, "lead", "pending", "unfinished"),
            (p, "lead", "Review only", "unfinished"), (p, "lead", "Revit 2023–2027", "claim"), (p, "lead", "Based on SMACNA", "claim"),
        ):
            before, target[key] = target[key], value
            save()
            build(root, reason)
            target[key] = before
        save()
        for file, reason in ((src / "legal/boq-eula.html", "boq-eula.html"), (src / p["screenshots"][0][0], p["screenshots"][0][0]),
                             (src / p["download"]["file"], "MSI file")):
            body = file.read_bytes()
            file.unlink()
            build(root, reason)
            file.write_bytes(body)
        (src / p["download"]["file"]).write_bytes(b"tampered")
        build(root, "MSI SHA-256")


if __name__ == "__main__":
    main()
