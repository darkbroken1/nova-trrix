"""Generates the decorative background images in assets/img/bg/ (numpy + Pillow, no external assets).

    python tools/make_backgrounds.py

Outputs (deterministic; safe to re-run):
    assets/img/bg/bg-ambient.jpg     fixed page backdrop behind every page (.bg-scene in style.css)
    assets/img/bg/bg-cta.jpg         CTA band + client-portal panel backdrop
    assets/img/bg/login-visual.jpg   side artwork on the client login page
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "assets" / "img" / "bg"
OUT.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------- helpers
def smooth_noise(w, h, cx, cy, rng):
    """Smooth value noise in [0, 1] from a small random grid upscaled bicubically."""
    grid = (rng.random((max(1, int(cy)), max(1, int(cx)))) * 255).astype(np.uint8)
    img = Image.fromarray(grid, "L").resize((w, h), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


def fbm(w, h, rng, cx=4, cy=4, octaves=4, gain=0.5):
    """Fractal noise built from smooth_noise octaves, normalised to roughly [0, 1]."""
    total = np.zeros((h, w), np.float32)
    amp, norm = 1.0, 0.0
    for _ in range(octaves):
        total += amp * smooth_noise(w, h, cx, cy, rng)
        norm += amp
        amp *= gain
        cx *= 2
        cy *= 2
    return total / norm


def add_glow(rgb, x, y, radius, color, strength):
    """Additive gaussian light blob. x, y, radius in pixels; rgb is HxWx3 float32 in 0..255."""
    h, w = rgb.shape[:2]
    x0, x1 = max(0, int(x - radius * 3)), min(w, int(x + radius * 3) + 1)
    y0, y1 = max(0, int(y - radius * 3)), min(h, int(y + radius * 3) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    g = np.exp(-(((xx - x) ** 2 + (yy - y) ** 2) / (radius * radius * 1.6))).astype(np.float32) * strength
    rgb[y0:y1, x0:x1] += g[..., None] * np.array(color, np.float32)


def finish(rgb, vignette=0.30, grain=1.1, seed=0):
    """Vignette + film grain, clipped to uint8."""
    rng = np.random.default_rng(seed)
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx / w - 0.5) * 2) ** 2 + ((yy / h - 0.5) * 2) ** 2) / 1.414
    rgb = rgb * (1.0 - vignette * d ** 1.7)[..., None]
    rgb = rgb + rng.normal(0.0, grain, (h, w, 1)).astype(np.float32)
    return np.clip(rgb, 0, 255).astype(np.uint8)


def save(arr, name, quality=84):
    path = OUT / name
    Image.fromarray(arr, "RGB").save(path, "JPEG", quality=quality, optimize=True, progressive=True, subsampling=1)
    print(f"{name}: {arr.shape[1]}x{arr.shape[0]}  {path.stat().st_size / 1024:.0f} KB")
    save_webp(path)


def save_webp(jpg_path, quality=80):
    """Lighter WebP copy next to the JPEG. style.css serves it through image-set() and keeps the JPEG as fallback."""
    dest = jpg_path.with_suffix(".webp")
    with Image.open(jpg_path) as im:
        im.convert("RGB").save(dest, "WEBP", quality=quality, method=6)
    print(f"  {dest.name}: {dest.stat().st_size / 1024:.0f} KB")


def add_stars(rgb, rng, count, max_y, min_r=0.9, max_r=2.2, color=(235, 228, 255), strength=(0.25, 0.9)):
    h, w = rgb.shape[:2]
    for _ in range(count):
        x = rng.random() * w
        y = rng.random() * max_y
        fade = max(0.0, 1.0 - y / max_y)
        add_glow(rgb, x, y, rng.uniform(min_r, max_r), color, rng.uniform(*strength) * (0.35 + 0.65 * fade))


# --------------------------------------------------------------------------- images
def make_ambient(w=2400, h=1350, seed=11):
    """Silky violet light ribbons drifting in from the top corners over a near-black base."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / (w - 1), yy / (h - 1)

    warp = (fbm(w, h, rng, 3, 2, 4) - 0.5) * 9.0 + (fbm(w, h, rng, 4, 3, 4) - 0.5) * 5.0
    phase = (u * 1.9 + v * 1.15) * 2 * np.pi

    silk1 = np.exp(-((np.sin(phase + warp * 1.8)) / 0.24) ** 2)
    silk2 = np.exp(-((np.sin(phase * 2.15 + warp * 3.0 + 1.4)) / 0.15) ** 2)
    silk = silk1 * 0.78 + silk2 * 0.30

    # ribbons live near the top / outer edges; the centre and the bottom stay calm
    corner = np.clip(1.0 - np.sqrt(((u - 0.5) * 1.28) ** 2 + ((v + 0.02) * 1.08) ** 2) * 1.32, 0, 1)
    top = np.clip(1.28 - v * 1.5, 0, 1)
    g = silk * (corner ** 1.45) * (0.28 + 0.72 * top)

    rgb = np.zeros((h, w, 3), np.float32) + np.array([7, 6, 11], np.float32)
    rgb += g[..., None] * np.array([91, 33, 182], np.float32) * 1.15
    rgb += (g ** 2.2)[..., None] * np.array([139, 92, 246], np.float32) * 1.45
    rgb += (g ** 4.6)[..., None] * np.array([216, 202, 255], np.float32) * 1.25

    add_glow(rgb, w * 0.87, -h * 0.06, w * 0.30, (139, 92, 246), 0.36)
    add_glow(rgb, w * 0.09, h * 0.00, w * 0.28, (91, 33, 182), 0.44)
    add_glow(rgb, w * 0.96, h * 0.55, w * 0.20, (76, 29, 149), 0.26)
    add_glow(rgb, w * 0.03, h * 0.82, w * 0.22, (49, 46, 129), 0.24)

    # fine glowing dust in the upper half
    for _ in range(120):
        x = rng.normal(0.5, 0.34) * w
        y = abs(rng.normal(0.0, 0.40)) * h
        if 0 <= x < w and 0 <= y < h:
            add_glow(rgb, x, y, rng.uniform(1.3, 3.2), (205, 190, 255), rng.uniform(0.30, 0.85))

    return finish(rgb, vignette=0.28, grain=1.2, seed=seed)


def make_cta(w=2000, h=900, seed=23):
    """Purple aurora curtains over a dark violet night, brightest at the top centre."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / (w - 1), yy / (h - 1)

    streak = fbm(w, h, rng, 3, 18, 4)            # slow left->right, quick top->bottom
    warp = fbm(w, h, rng, 4, 3, 3)
    band = np.exp(-((v - (0.16 + 0.42 * (warp - 0.5))) / 0.22) ** 2)
    curtain = np.clip((streak - 0.42) * 2.6, 0, 1) * band
    curtain *= 0.35 + 0.65 * np.exp(-(((u - 0.5) / 0.44) ** 2))

    rgb = np.zeros((h, w, 3), np.float32) + np.array([13, 10, 23], np.float32)
    rgb += (curtain ** 1.1)[..., None] * np.array([168, 85, 247], np.float32) * 0.85
    rgb += (curtain ** 2.4)[..., None] * np.array([232, 121, 249], np.float32) * 0.42
    rgb += (curtain ** 4.0)[..., None] * np.array([245, 208, 254], np.float32) * 0.30

    beam = np.exp(-((v - 0.20) / 0.075) ** 2) * np.exp(-(((u - 0.5) / 0.40) ** 2))
    rgb += beam[..., None] * np.array([139, 92, 246], np.float32) * 0.33

    add_glow(rgb, w * 0.50, h * 0.18, w * 0.28, (91, 33, 182), 0.55)
    add_glow(rgb, w * 0.22, h * 0.05, w * 0.18, (139, 92, 246), 0.26)
    add_glow(rgb, w * 0.80, h * 0.06, w * 0.18, (192, 38, 211), 0.16)

    add_stars(rgb, rng, 150, h * 0.9, 1.1, 2.5, (236, 228, 255))

    return finish(rgb, vignette=0.22, grain=1.0, seed=seed)


def make_login_visual(w=1000, h=1300, seed=5):
    """Portrait poster: glowing eclipse ring over a violet horizon, skyline silhouette and a light grid floor."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    horizon = 0.585
    hy = horizon * h

    # sky gradient
    t = np.clip(yy / hy, 0, 1)[..., None]
    rgb = np.array([8, 7, 15], np.float32) + (t ** 2.3) * (np.array([54, 28, 104], np.float32) - np.array([8, 7, 15], np.float32))
    rgb = rgb.astype(np.float32)

    # aurora wisps
    warp = fbm(w, h, rng, 3, 3, 3)
    streak = fbm(w, h, rng, 5, 16, 4)
    band = np.exp(-((yy / h - (0.19 + 0.34 * (warp - 0.5))) / 0.15) ** 2)
    wisp = np.clip((streak - 0.45) * 2.4, 0, 1) * band * (yy < hy)
    rgb += (wisp ** 1.2)[..., None] * np.array([147, 87, 247], np.float32) * 0.50
    rgb += (wisp ** 2.8)[..., None] * np.array([232, 150, 255], np.float32) * 0.32

    add_stars(rgb, rng, 190, hy * 0.93, 0.9, 2.2)
    for _ in range(9):
        add_glow(rgb, rng.random() * w, rng.random() * hy * 0.7, rng.uniform(2.4, 3.6), (214, 200, 255), rng.uniform(0.6, 1.0))

    # glowing ring (eclipse) resting on the horizon
    cx, cy, R = w * 0.5, h * (horizon - 0.158), w * 0.205
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    inside = np.clip((R - d) / 2.0, 0, 1)
    rim = np.exp(-((d - R) / (R * 0.034)) ** 2)
    halo = np.exp(-((d - R) / (R * 0.44)) ** 2)
    rgb *= (1 - 0.90 * inside)[..., None]
    rgb += halo[..., None] * np.array([139, 92, 246], np.float32) * 0.40
    rgb += rim[..., None] * np.array([231, 214, 255], np.float32) * 1.05
    for k, s in ((0.78, 0.20), (0.55, 0.12)):
        rg = np.exp(-((d - R * k) / (R * 0.028)) ** 2) * inside
        rgb += rg[..., None] * np.array([167, 139, 250], np.float32) * s

    # horizon glow
    for sx, sy, col, s in ((0.62, 0.055, (168, 85, 247), 0.85), (0.30, 0.022, (244, 214, 255), 0.50),
                           (1.20, 0.16, (91, 33, 182), 0.42)):
        hg = np.exp(-(((xx - w * 0.5) / (w * sx)) ** 2 + ((yy - hy) / (h * sy)) ** 2))
        rgb += hg[..., None] * np.array(col, np.float32) * s

    # skyline silhouette (dark buildings sitting on the horizon)
    sky_layer = Image.new("L", (w, h), 0)
    dsl = ImageDraw.Draw(sky_layer)
    x = 0
    while x < w:
        bw = int(rng.uniform(28, 78))
        centre_boost = 0.62 + 0.72 * float(np.exp(-((x - w * 0.5) / (w * 0.40)) ** 2))
        bh = int(h * rng.uniform(0.035, 0.135) * centre_boost)
        top = int(hy - bh)
        dsl.rectangle([x, top, x + bw, int(hy + 3)], fill=255)
        if rng.random() < 0.38:                      # roof box / antenna
            aw = int(bw * rng.uniform(0.2, 0.5))
            ax = x + int((bw - aw) * rng.random())
            ah = int(rng.uniform(8, 24))
            dsl.rectangle([ax, top - ah, ax + aw, top], fill=255)
            if rng.random() < 0.65:
                mx = ax + aw // 2
                dsl.line([mx, top - ah - int(rng.uniform(12, 30)), mx, top - ah], fill=255, width=2)
        x += bw + int(rng.uniform(2, 10))
    sky_mask = (np.asarray(sky_layer, dtype=np.float32) / 255.0)[..., None]
    rgb = rgb * (1 - 0.94 * sky_mask) + np.array([9, 7, 17], np.float32) * (0.94 * sky_mask)

    # perspective grid floor
    grid_layer = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(grid_layer)
    floor_h = h - hy
    for i in range(1, 27):                           # horizontal lines, dense near the horizon
        tt = i / 26.0
        gy = hy + floor_h * (tt ** 2.1)
        gd.line([0, gy, w, gy], fill=int(45 + 210 * (tt ** 0.6)), width=1 if tt < 0.55 else 2)
    for k in range(-14, 15):                         # fan lines to the vanishing point
        gd.line([w * 0.5, hy, w * 0.5 + k * (w * 0.17), h], fill=190, width=1 if abs(k) < 8 else 2)
    grid_arr = np.asarray(grid_layer, dtype=np.float32) / 255.0
    floor_mask = (yy > hy).astype(np.float32)

    soft = np.asarray(Image.fromarray((grid_arr * floor_mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), dtype=np.float32) / 255.0
    edge = np.clip(1.0 - ((np.abs(xx - w * 0.5) / (w * 0.5)) ** 2.6) * 0.88, 0, 1)
    bottom_fade = np.clip(1.0 - ((yy - hy) / floor_h) * 0.55, 0, 1)
    grid = grid_arr * floor_mask * bottom_fade * (0.42 + 0.58 * edge)
    horizon_boost = 1.0 + 1.5 * np.exp(-((yy - hy) / (h * 0.045)) ** 2)
    grid = np.clip(grid * horizon_boost, 0, 1.3)

    rgb += (grid[..., None] * 0.86 + (soft * (0.42 + 0.58 * edge) * bottom_fade)[..., None] * 0.85) * np.array([167, 139, 250], np.float32)
    rgb += (soft * bottom_fade)[..., None] * np.array([214, 120, 250], np.float32) * 0.22

    floor_tint = floor_mask * np.exp(-(yy - hy) / (h * 0.17)) * (0.45 + 0.55 * edge)
    rgb += floor_tint[..., None] * np.array([91, 33, 182], np.float32) * 0.50

    return finish(rgb, vignette=0.34, grain=1.1, seed=seed)


if __name__ == "__main__":
    import sys
    if "--webp" in sys.argv:   # only (re)make the WebP copies of the JPEGs already there
        for name in ("bg-ambient.jpg", "bg-cta.jpg", "login-visual.jpg"):
            save_webp(OUT / name)
        sys.exit(0)
    save(make_ambient(), "bg-ambient.jpg", quality=82)
    save(make_cta(), "bg-cta.jpg", quality=82)
    save(make_login_visual(), "login-visual.jpg", quality=84)
