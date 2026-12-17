"""Switch the site to its real domain in one command:

    python tools/set_domain.py https://www.your-domain.com

The current domain is DOMAIN in tools/sync_chrome.py (the single source of truth). This script swaps it
for the new one everywhere an absolute URL appears (canonical/hreflang/Open Graph tags, JSON-LD,
sitemap.xml, robots.txt), updates the constant, then re-runs sync_chrome so generated blocks match.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_chrome  # noqa: E402

SITE = sync_chrome.SITE
FILES = ["*.html", "*.xml", "*.txt", "_headers", "netlify.toml"]


def main(argv):
    if len(argv) != 2 or not re.fullmatch(r"https?://[A-Za-z0-9.-]+(:\d+)?", argv[1].rstrip("/")):
        sys.exit("usage: python tools/set_domain.py https://your-domain.com")
    new, old = argv[1].rstrip("/"), sync_chrome.DOMAIN
    if new == old:
        print("domain already", old)
        return 0
    changed = 0
    for pattern in FILES:
        for path in SITE.rglob(pattern):
            if sync_chrome.SKIP_DIRS & set(path.relative_to(SITE).parts):
                continue
            text = path.read_text(encoding="utf-8")
            if old in text:
                path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
                changed += 1
    src = Path(sync_chrome.__file__)
    code = src.read_text(encoding="utf-8")
    src.write_text(code.replace(f'DOMAIN = "{old}"', f'DOMAIN = "{new}"', 1), encoding="utf-8", newline="\n")
    sync_chrome.DOMAIN = new
    sync_chrome.main()
    print(f"{old} -> {new} in {changed} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
