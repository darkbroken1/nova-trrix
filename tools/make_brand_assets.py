"""Draw the brand images from BRAND in tools/sync_chrome.py (no design tool needed):

    python tools/make_brand_assets.py

- assets/img/logo-novatrix.svg  wordmark: purple "N" tile + the name, purple gradient on dark (readable at 32 px high)
- favicon.ico (16/32/48), assets/img/favicon-32.png, assets/img/apple-touch-icon.png (180 px): the "N" tile
- assets/img/og-logo.jpg        1200x630 social-share image

The "N" is a drawn shape, not a font glyph, so the icons look the same on every machine. The wordmark text uses
the system UI font with a fixed textLength, so its width never changes between Windows, macOS and Android.
tools/set_brand.py runs this after a rename. Replace these files with a designer's logo whenever one exists.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_chrome  # noqa: E402

SITE = sync_chrome.SITE
IMG = SITE / "assets" / "img"
BG = (7, 6, 11)
PURPLE_LIGHT = (167, 139, 250)
PURPLE_DEEP = (91, 33, 182)
# The "N" inside a 48x48 tile, as a polygon (x, y).
N_SHAPE = [(14, 35), (14, 13), (19.5, 13), (28.5, 25.5), (28.5, 13), (34, 13), (34, 35), (28.5, 35), (19.5, 22.5),
           (19.5, 35)]


def svg_wordmark(name):
    text_len = round(len(name) * 17.2)
    width = 48 + 12 + text_len + 4
    n_path = "M" + " L".join(f"{x:g} {y:g}" for x, y in N_SHAPE) + " Z"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 48" width="{width}" height="48" role="img" aria-label="{name}">
  <title>{name}</title>
  <defs>
    <linearGradient id="tile" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#a78bfa"/><stop offset="1" stop-color="#5b21b6"/>
    </linearGradient>
    <linearGradient id="word" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#ddd6fe"/><stop offset="1" stop-color="#a78bfa"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="46" height="46" rx="12" fill="url(#tile)"/>
  <rect x="1.5" y="1.5" width="45" height="45" rx="11.5" fill="none" stroke="#ffffff" stroke-opacity=".25"/>
  <path d="{n_path}" fill="#ffffff"/>
  <text x="60" y="34" textLength="{text_len}" lengthAdjust="spacingAndGlyphs" fill="url(#word)"
        font-family="'Segoe UI', 'Helvetica Neue', Roboto, Arial, sans-serif" font-size="30" font-weight="700"
        letter-spacing=".5">{name}</text>
</svg>
"""


def gradient(size, c0=PURPLE_LIGHT, c1=PURPLE_DEEP):
    w, h = size
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = (x / max(w - 1, 1) + y / max(h - 1, 1)) / 2
            px[x, y] = tuple(round(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
    return img


def tile(size, rounded=True):
    """The N tile at `size` px, drawn 4x larger then scaled down for smooth edges."""
    big = size * 4
    scale = big / 48
    img = gradient((big, big)).convert("RGBA")
    ImageDraw.Draw(img).polygon([(x * scale, y * scale) for x, y in N_SHAPE], fill=(255, 255, 255, 255))
    if rounded:
        mask = Image.new("L", (big, big), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, big - 1, big - 1), radius=round(12 * scale), fill=255)
        img.putalpha(mask)
    return img.resize((size, size), Image.LANCZOS)


def font(size):
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def og_image(name):
    w, h = 1200, 630
    img = Image.new("RGB", (w, h), BG)
    glow = Image.new("RGB", (w, h), BG)
    ImageDraw.Draw(glow).ellipse((300, 120, 900, 520), fill=(76, 40, 150))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(120)), 0.9)
    t = tile(160)
    f = font(112)
    draw = ImageDraw.Draw(img)
    tw = draw.textlength(name, font=f)
    x0 = round((w - (160 + 40 + tw)) / 2)
    img.paste(t, (x0, 200), t)
    draw.text((x0 + 200, 280), name, font=f, fill=(255, 255, 255), anchor="lm")
    sub = font(34)
    line = "CafePOS · Sales CRM · ACC30"
    draw.text((w / 2, 440), line, font=sub, fill=(196, 181, 253), anchor="mm")
    return img


def main():
    name = sync_chrome.BRAND
    (SITE / sync_chrome.LOGO).write_text(svg_wordmark(name), encoding="utf-8", newline="\n")
    tile(32).save(IMG / "favicon-32.png")
    icon = tile(180, rounded=False).convert("RGB")  # iOS rounds the corners itself
    icon.save(IMG / "apple-touch-icon.png")
    tile(48).save(SITE / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    og_image(name).save(IMG / "og-logo.jpg", quality=88)
    print(f"brand images drawn for '{name}': {sync_chrome.LOGO}, favicon.ico, favicon-32.png, apple-touch-icon.png, og-logo.jpg")


if __name__ == "__main__":
    main()
