"""Downscale + split QA screenshots into viewable chunks in _work/ (review helper)."""
import sys
from pathlib import Path
from PIL import Image

SITE = Path(__file__).resolve().parent.parent
for n in sys.argv[1:]:
    im = Image.open(SITE / "qa_screens/part1" / f"{n}.png")
    w = 720 if "desktop" in n else 390
    im = im.resize((w, int(im.height * w / im.width)))
    chunks = range(0, im.height, 1900)
    for i in chunks:
        im.crop((0, i, w, min(im.height, i + 1900))).convert("RGB").save(SITE / "_work" / f"{n}_{i // 1900}.jpg", quality=75)
    print(n, im.size, len(chunks), "chunks")
