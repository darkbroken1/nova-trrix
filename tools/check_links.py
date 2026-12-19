"""Check that every internal href/src in every page (Arabic + English) resolves to a real file
(and #anchors exist). Also flags leftover placeholder WhatsApp numbers, anything that looks like a
price, invalid JSON-LD, missing <title>/description, form fields without a label, and any retired brand name
(the previous brand name) in a public file.
Exit code 1 if anything is broken."""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

SITE = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"_work", "qa_screens", "tools"}
# Money amounts are only allowed in the home pages' sample dashboard, which is labelled as an example.
PRICE_OK = {"index.html", "en/index.html"}
PRICE_RE = re.compile(r"\d[\d,.]*\s*(?:ج\.م|جنيه|EGP|LE\b|L\.E)|(?:EGP|LE)\s*\d")
# The CafePOS price table is generated from tools/prices.json between PRICES markers. While every price there is
# null it holds no amounts, so this rule passes. To publish real prices later: fill them in tools/prices.json, set
# "prices_approved": true there, and run tools/sync_chrome.py — only then is the generated table exempt from this rule.
# Price text anywhere else on the site is always reported.
PRICES_BLOCK = re.compile(r"<!-- (RETAIL_)?PRICES:START -->.*?<!-- (RETAIL_)?PRICES:END -->", re.S)
PRICES_JSON = SITE / "tools" / "prices.json"
# Retired brand names: none of them may appear anywhere in a public page (case-insensitive).
OLD_BRANDS = ["ox" "ivia"]  # written split so a plain grep for the old name over the repo stays empty
PUBLIC_TEXT = ["*.html", "*.xml", "*.txt", "*.js", "*.css", "*.svg", "_headers", "netlify.toml"]


def prices_approved():
    try:
        return bool(json.loads(PRICES_JSON.read_text(encoding="utf-8")).get("prices_approved"))
    except (OSError, ValueError):
        return False


def old_brand_hits():
    hits = []
    for pattern in PUBLIC_TEXT:
        for path in SITE.rglob(pattern):
            rel = path.relative_to(SITE)
            if SKIP_DIRS & set(rel.parts):
                continue
            low = path.read_text(encoding="utf-8", errors="replace").lower()
            hits += [f"{rel.as_posix()}: old brand name '{b}' left in a public file" for b in OLD_BRANDS if b in low]
    return hits


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids, self.labels_for, self.fields = [], set(), set(), []
        self.in_label = 0
        self.in_ld, self.ld = False, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        for key in ("href", "src", "data-lightbox"):
            if a.get(key):
                self.refs.append((tag, key, a[key]))
        if tag == "label":
            self.in_label += 1
            if a.get("for"):
                self.labels_for.add(a["for"])
        if tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit"):
            self.fields.append((a.get("id"), a.get("name"), self.in_label > 0))
        if tag == "script" and a.get("type") == "application/ld+json":
            self.in_ld = True
            self.ld.append("")

    def handle_endtag(self, tag):
        if tag == "label" and self.in_label:
            self.in_label -= 1
        if tag == "script":
            self.in_ld = False

    def handle_data(self, data):
        if self.in_ld:
            self.ld[-1] += data


def parse(path):
    c = Collector()
    c.feed(path.read_text(encoding="utf-8"))
    return c


def resolve(page, path):
    if path.startswith("/"):  # root-absolute (only used by 404.html, which Netlify serves at any depth)
        target = SITE / unquote(path).lstrip("/")
        return target / "index.html" if target.is_dir() else target
    return (page.parent / unquote(path)).resolve()


def main():
    pages = sorted(p for p in SITE.rglob("*.html") if not SKIP_DIRS & set(p.relative_to(SITE).parts))
    cache = {p.resolve(): parse(p) for p in pages}
    errors, checked, external = [], 0, set()
    errors += old_brand_hits()
    approved = prices_approved()
    for page in pages:
        c = cache[page.resolve()]
        text = page.read_text(encoding="utf-8")
        rel = page.relative_to(SITE).as_posix()
        if "XXXXXXXX" in text:
            errors.append(f"{rel}: placeholder WhatsApp number left in page")
        if rel not in PRICE_OK:
            scan = PRICES_BLOCK.sub(" ", text) if approved else text
            visible = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", " ", scan, flags=re.S))
            for m in PRICE_RE.finditer(visible):
                errors.append(f"{rel}: possible price text '{m.group(0)}'")
        if not re.search(r"<title>[^<]{5,}</title>", text) or 'name="description"' not in text:
            errors.append(f"{rel}: missing <title> or meta description")
        for i, block in enumerate(c.ld):
            try:
                json.loads(block)
            except ValueError as e:
                errors.append(f"{rel}: JSON-LD block {i + 1} is invalid ({e})")
        for fid, name, wrapped in c.fields:
            if not wrapped and fid not in c.labels_for:
                errors.append(f"{rel}: form field '{name}' has no label")
        for tag, key, ref in c.refs:
            if ref.startswith(("http://", "https://", "mailto:", "tel:")):
                external.add(urlsplit(ref).netloc)
                continue
            checked += 1
            parts = urlsplit(ref)
            target = page if not parts.path else resolve(page, parts.path)
            if not target.exists():
                errors.append(f"{rel}: <{tag} {key}='{ref}'> -> missing {target}")
                continue
            if target.is_dir():
                errors.append(f"{rel}: '{ref}' points to a directory")
                continue
            if parts.fragment and target.suffix == ".html":
                tc = cache.get(target.resolve()) or parse(target)
                if parts.fragment not in tc.ids:
                    errors.append(f"{rel}: '{ref}' -> anchor #{parts.fragment} not found")
    print(f"pages: {len(pages)}  internal refs checked: {checked}  external hosts: {sorted(external)}")
    print(f"old brand names {OLD_BRANDS}: {'none left' if not old_brand_hits() else 'FOUND'};  "
          f"prices_approved in tools/prices.json: {approved}")
    for e in errors:
        print("ERROR", e)
    print("OK — no broken internal links" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
