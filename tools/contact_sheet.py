"""Build labelled thumbnail contact sheets of candidate screenshots (read-only on sources)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "_work"
OUT.mkdir(exist_ok=True)


def sheet(name, files, cols=3, tw=520):
    thumbs = []
    for f in files:
        im = Image.open(f).convert("RGB")
        w, h = im.size
        im = im.resize((tw, int(h * tw / w)))
        thumbs.append((Path(f).parent.name + "/" + Path(f).name + f" {w}x{h}", im))
    rows = [thumbs[i:i + cols] for i in range(0, len(thumbs), cols)]
    H = sum(max(t[1].height for t in r) + 24 for r in rows)
    canvas = Image.new("RGB", (cols * (tw + 10), H), "white")
    d = ImageDraw.Draw(canvas)
    y = 0
    for r in rows:
        for i, (label, im) in enumerate(r):
            x = i * (tw + 10)
            d.text((x + 4, y + 4), label, fill="red")
            canvas.paste(im, (x, y + 22))
        y += max(t[1].height for t in r) + 24
    canvas.save(OUT / f"{name}.jpg", quality=80)
    print(name, canvas.size)


if __name__ == "__main__":
    name = sys.argv[1]
    sheet(name, sys.argv[2:])
