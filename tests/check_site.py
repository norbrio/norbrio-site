"""Run after build.py with dist served on 127.0.0.1:8765."""
import hashlib
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, str(Path.cwd()))
import build

dist = Path("dist")
base = "https://norbrio.eu/"
audit = Path("docs/redesign/audit.md").read_text()
paths = set(re.findall(r"`(/[^\s`#]*)", audit))
paths.update("/" + p.relative_to(dist).as_posix() for p in dist.rglob("*") if p.is_file())
for route in sorted(paths):
    with urlopen("http://127.0.0.1:8765" + route, timeout=5) as response:
        assert response.status == 200 and response.read(), route
        print(response.status, route)
for ver, expected in {
    "1.8.0": "dd47aa17e83f5cb0a64669d3939eff0a4316de5d44c41e6a17327b0cffb38513",
    "1.8.1": "e38a0b5db9f0453e8f9eeb58a1673a7e8e9d4641953cbb81646989f9d9073d79",
    "1.8.2": "392eabee20eaf1a713415d3baab1a71b135da43c2b579159205d07e1dc51ae6c",
}.items():
    assert hashlib.sha256((dist / f"downloads/CadCleaner-{ver}.msi").read_bytes()).hexdigest() == expected
for path in dist.glob("*.html"):
    text = path.read_text()
    url = base if path.name == "index.html" else base + path.name
    assert f'rel="canonical" href="{url}"' in text
    assert f'property="og:url" content="{url}"' in text
    assert f'property="og:image" content="{base}og.jpg"' in text
    title = re.search("<title>(.*?)</title>", text)[1]
    assert f'property="og:title" content="{title}"' in text
    assert 'id="main"' in text and 'class="skip"' in text
    for target in re.findall(r'(?:href|src|poster)="([^"]+)"', text):
        result = urlsplit(urljoin(url, target))
        if result.netloc != "norbrio.eu":
            continue
        dest = dist / (result.path.lstrip("/") or "index.html")
        assert dest.is_file(), (path, target)
        if result.fragment:
            assert f'id="{result.fragment}"' in dest.read_text(), (path, target)
urls = [e.text for e in ET.parse(dist / "sitemap.xml").iterfind(".//{*}loc")]
expected_urls = {base, base+"contact.html", base+"notify.html"} | {
    base + p["id"] + ".html" for p in build.LIVE} | {
    base + p.name for p in Path("src/legal").glob("*.html")}
assert set(urls) == expected_urls and len(urls) == len(expected_urls)
assert (dist / "robots.txt").read_text() == f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n"
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    for name, value in [("contact.html", "@FIELD@"), ("index.html", "{FIELD}"),
                        ("sitemap.xml", build.SITE["owner"]), ("thank-you.html", build.SITE["owner"])]:
        path = root / name
        path.write_text(value)
        try:
            build.check_output(root)
        except SystemExit:
            pass
        else:
            raise AssertionError(name)
        path.unlink()
print("Links, anchors, MSI hashes, metadata and negative build checks passed")
