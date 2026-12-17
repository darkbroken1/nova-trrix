"""Rename the brand everywhere in one command:

    python tools/set_brand.py NewName

The current name is BRAND / BRAND_UPPER in tools/sync_chrome.py (the single source of truth). This script swaps
both forms (case-sensitive, "Name" and "NAME") in every public file — pages, sitemap.xml, robots.txt, _headers,
netlify.toml, main.js, style.css, JSON-LD, titles, meta and Open Graph tags — updates the constants, redraws the
logo/favicons (tools/make_brand_assets.py), then re-runs sync_chrome so the generated blocks match.

The domain is NOT touched (it is a separate setting: tools/set_domain.py), and neither are tools/, _work/,
qa_screens/ or the build reports. Check the result with:  python tools/check_links.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_brand_assets  # noqa: E402
import sync_chrome  # noqa: E402

SITE = sync_chrome.SITE
FILES = ["*.html", "*.xml", "*.txt", "*.js", "*.css", "_headers", "netlify.toml"]


def public_files():
    for pattern in FILES:
        for path in SITE.rglob(pattern):
            if not sync_chrome.SKIP_DIRS & set(path.relative_to(SITE).parts):
                yield path


def main(argv):
    if len(argv) != 2 or not re.fullmatch(r"[A-Za-z][A-Za-z0-9 .&-]{1,30}", argv[1].strip()):
        sys.exit("usage: python tools/set_brand.py NewName   (Latin letters, digits, space . & -)")
    new = argv[1].strip()
    new_up = new.upper()
    old, old_up = sync_chrome.BRAND, sync_chrome.BRAND_UPPER
    if new == old:
        print("brand already", old)
        return 0
    changed = 0
    for path in public_files():
        text = path.read_text(encoding="utf-8")
        out = text.replace(old_up, new_up).replace(old, new)
        if out != text:
            path.write_text(out, encoding="utf-8", newline="\n")
            changed += 1
    src = Path(sync_chrome.__file__)
    code = src.read_text(encoding="utf-8")
    code = code.replace(f'BRAND = "{old}"', f'BRAND = "{new}"', 1)
    code = code.replace(f'BRAND_UPPER = "{old_up}"', f'BRAND_UPPER = "{new_up}"', 1)
    src.write_text(code, encoding="utf-8", newline="\n")
    sync_chrome.BRAND, sync_chrome.BRAND_UPPER = new, new_up
    make_brand_assets.main()
    sync_chrome.main()
    print(f"{old} / {old_up} -> {new} / {new_up} in {changed} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
