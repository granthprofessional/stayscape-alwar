#!/usr/bin/env python3
"""Generate PWA icons for Stayscape Alwar (navy + gold castle mark)."""
import pathlib
from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).parent / "frontend" / "icons"
OUT.mkdir(parents=True, exist_ok=True)

NAVY = (11, 31, 58)        # #0B1F3A
NAVY2 = (27, 62, 107)      # #1B3E6B
GOLD = (201, 162, 39)      # #C9A227
GOLD_L = (232, 199, 102)   # #E8C766


def castle(d: ImageDraw.Draw, s: float, ox: int, oy: int):
    """Draw a simple gold castle silhouette scaled by s, offset ox/oy."""
    g = GOLD

    def R(x, y, w, h):
        d.rectangle([ox + x * s, oy + y * s, ox + (x + w) * s, oy + (y + h) * s], fill=g)

    # base wall
    R(10, 60, 100, 60)
    # side towers
    R(10, 35, 26, 85)
    R(84, 35, 26, 85)
    # centre tower
    R(44, 15, 32, 105)
    # battlements (crenellations)
    for bx in (10, 24, 84, 98):
        R(bx, 27, 8, 9)
    for bx in (44, 56, 68):
        R(bx, 7, 8, 9)
    # arched gate (navy)
    d.rectangle([ox + 51 * s, oy + 88 * s, ox + 69 * s, oy + 120 * s], fill=NAVY)
    d.ellipse([ox + 51 * s, oy + 78 * s, ox + 69 * s, oy + 96 * s], fill=NAVY)
    # windows (navy)
    for wx, wy in ((17, 48), (91, 48), (53, 34), (63, 34)):
        d.rectangle([ox + wx * s, oy + wy * s, ox + (wx + 6) * s, oy + (wy + 9) * s], fill=NAVY)
    # flag pole + pennant
    R(58, -8, 3, 16)
    d.polygon([(ox + 61 * s, oy - 8 * s), (ox + 78 * s, oy - 2 * s), (ox + 61 * s, oy + 4 * s)], fill=GOLD_L)


def make(size: int, radius_ratio: float = 0.22) -> Image.Image:
    img = Image.new("RGB", (size, size), NAVY)
    d = ImageDraw.Draw(img)
    # soft vertical gradient (navy → slightly lighter)
    for y in range(size):
        t = y / size
        c = tuple(int(NAVY[i] + (NAVY2[i] - NAVY[i]) * t * 0.55) for i in range(3))
        d.line([(0, y), (size, y)], fill=c)
    # gold ring
    m = int(size * 0.055)
    d.ellipse([m, m, size - m, size - m], outline=GOLD, width=max(3, int(size * 0.02)))
    # castle
    s = size / 160.0
    ox, oy = int(size * 0.5 - 55 * s), int(size * 0.5 - 52 * s)
    castle(d, s, ox, oy)
    # rounded corners
    r = int(size * radius_ratio)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=255)
    out = Image.new("RGBA", (size, size))
    out.paste(img, (0, 0), mask)
    return out


for size, name in ((192, "icon-192.png"), (512, "icon-512.png"), (180, "icon-180.png"), (32, "favicon-32.png")):
    make(size, 0.0 if size == 180 else 0.20).save(OUT / name, "PNG")
    print("✓", name)
print("icons →", OUT)
