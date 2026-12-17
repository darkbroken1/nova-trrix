"""Round-trip test for tools/set_brand.py on a THROWAWAY copy of the site (the real site is never touched):

    python tools/test_set_brand.py

1. copies the site (without _work/ and qa_screens/) into _work/brand_roundtrip/
2. in the copy: set_brand.py TestBrand -> 0 mentions of the current name left in public files, TestBrand present,
   check_links.py passes
3. in the copy: set_brand.py back to the current name -> every public text file is byte-identical to the original
Exit code 1 on any failure."""
import shutil
import subprocess
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SITE / "tools"))
import sync_chrome  # noqa: E402

COPY = SITE / "_work" / "brand_roundtrip"
TEXT = ["*.html", "*.xml", "*.txt", "*.js", "*.css", "*.svg", "_headers", "netlify.toml"]
SKIP = {"_work", "qa_screens", "tools"}


def public_text(root):
    out = {}
    for pattern in TEXT:
        for p in root.rglob(pattern):
            rel = p.relative_to(root)
            if not SKIP & set(rel.parts):
                out[rel.as_posix()] = p.read_bytes()
    return out


def run(*args):
    r = subprocess.run([sys.executable, *args], cwd=COPY, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        print(r.stdout, r.stderr)
        sys.exit(f"FAIL: {' '.join(args)} exited {r.returncode}")
    return r.stdout


def mentions(files, words):
    return {f: w for f, data in files.items() for w in words if w.encode() in data}


def main():
    name, upper = sync_chrome.BRAND, sync_chrome.BRAND_UPPER
    if COPY.exists():
        shutil.rmtree(COPY)
    shutil.copytree(SITE, COPY, ignore=shutil.ignore_patterns("_work", "qa_screens", "__pycache__"))
    original = public_text(COPY)
    print(f"copy: {len(original)} public text files, current brand '{name}'")

    run("tools/set_brand.py", "TestBrand")
    renamed = public_text(COPY)
    left = mentions(renamed, [name, upper])
    present = sum(1 for d in renamed.values() if b"TestBrand" in d)
    print(f"after -> TestBrand: '{name}'/'{upper}' left in {len(left)} file(s); TestBrand in {present} file(s)")
    if left:
        for f, w in sorted(left.items()):
            print("  leftover", w, "in", f)
    print("  check_links:", run("tools/check_links.py").strip().splitlines()[-1])

    run("tools/set_brand.py", name)
    back = public_text(COPY)
    diff = sorted(f for f in original if original[f] != back.get(f))
    print(f"after -> {name}: {len(diff)} file(s) differ from the original")
    for f in diff:
        print("  differs:", f)

    ok = not left and present > 0 and not diff
    shutil.rmtree(COPY)
    print("OK — set_brand round trip clean" if ok else "FAIL — set_brand round trip")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
