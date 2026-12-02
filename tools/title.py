"""Render the Nirn's Guts title: tracked Cinzel caps, mist glow, frost drips under the top line only.

Usage: python title.py out.png [--preview bg.png preview.png]
"""
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

p = argparse.ArgumentParser(); p.add_argument("out")
p.add_argument("--preview", nargs=2, metavar=("BG", "OUT"))
p.add_argument("--y", type=float, default=0.24, help="title centre, 0..1 of screen height (preview)")
a = p.parse_args()

FONT = "E:/FDM/AI Projects/Claude/Projects/Nirn's Main Menu/sources/fonts/cinzel/Cinzel[wght].ttf"
COL = (229, 240, 245)            # #E5F0F5
S = 2                            # supersample
W, H = 1500 * S, 400 * S
rng = np.random.default_rng(11)

def font(size, wght):
    f = ImageFont.truetype(FONT, size * S)
    f.set_variation_by_axes([wght])
    return f

def tracked(draw, text, f, cx, y, track):
    """Draw text centred on cx with extra letter spacing; return glyph boxes."""
    widths = [draw.textlength(c, font=f) for c in text]
    total = sum(widths) + track * S * (len(text) - 1)
    x = cx - total / 2
    for c, w in zip(text, widths):
        draw.text((x, y), c, font=f, fill=255)
        x += w + track * S
    return cx - total / 2, cx + total / 2

# --- top line ---
top = Image.new("L", (W, H), 0); d = ImageDraw.Draw(top)
f1 = font(84, 520)
asc, desc = f1.getmetrics()
y1 = 40 * S
x0, x1 = tracked(d, "NIRN'S GUTS", f1, W / 2, y1, 26)
m = np.asarray(top) > 128
base = y1 + asc                                   # baseline in px

# second-line geometry (needed to keep drips off it)
f2 = font(25, 450); y2 = base + 58 * S
# --- drips: from glyph bottoms that sit on the baseline ---
drip = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(drip)
cols = []
ys, xs = np.nonzero(m)
bottom = np.full(W, -1)
np.maximum.at(bottom, xs, ys)
cand = [x for x in range(W) if bottom[x] >= base - 10 * S]
last = -1e9
for x in cand:
    if x - last < 22 * S: continue
    if rng.random() < 0.38:
        cols.append(x); last = x
for x in cols:
    yb = bottom[x]
    L = rng.choice([14, 24, 36, 70, 120], p=[0.3, 0.25, 0.2, 0.15, 0.1]) * S * rng.uniform(0.8, 1.2)
    L = min(L, y2 - 6 * S - yb)   # never reach the second line
    w0 = rng.uniform(2.2, 3.6) * S
    # tapering needle: wide at the letter, a thread lower down, small bead at the tip
    n = 24
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        w = w0 * (1 - t) ** 1.6 + 0.45 * S
        yy = yb - 2 * S + L * t
        left.append((x - w / 2, yy)); right.append((x + w / 2, yy))
    dd.polygon(left + right[::-1], fill=int(255 * rng.uniform(0.75, 1)))
    r = rng.uniform(1.0, 1.7) * S
    dd.ellipse((x - r, yb + L - r, x + r, yb + L + r * 1.6), fill=230)
# a short frost lip along each drip root so it reads as melting, not glued on
lip = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))

# --- second line ---
low = Image.new("L", (W, H), 0); dl = ImageDraw.Draw(low)
f2 = font(25, 450)
y2 = base + 58 * S
lx0, lx1 = tracked(dl, "RENAISSANCE", f2, W / 2, y2, 17)
ry = y2 + f2.getmetrics()[0] * 0.62
gap, rl = 20 * S, 110 * S
for sx, ex in ((lx0 - gap - rl, lx0 - gap), (lx1 + gap, lx1 + gap + rl)):
    for i in range(int(ex - sx)):            # rule fades toward its outer end
        t = i / (ex - sx)
        fade = t if sx < lx0 else 1 - t
        dl.line((sx + i, ry, sx + i + 1, ry), fill=int(200 * fade ** 0.7), width=max(1, int(1.2 * S)))

# --- compose: ink + mist glow ---
ink = np.maximum.reduce([np.asarray(lip, np.float32), np.asarray(drip, np.float32), np.asarray(low, np.float32) * 0.92]) / 255
glow_src = Image.fromarray((ink * 255).astype(np.uint8))
g1 = np.asarray(glow_src.filter(ImageFilter.GaussianBlur(6 * S)), np.float32) / 255
g2 = np.asarray(glow_src.filter(ImageFilter.GaussianBlur(22 * S)), np.float32) / 255
alpha = np.clip(ink + 0.55 * g1 + 0.35 * g2, 0, 1)
rgb = np.empty((H, W, 3), np.float32)
glowcol = np.array([170, 205, 225], np.float32)          # bluer halo
mix = np.clip(ink / np.maximum(alpha, 1e-4), 0, 1)[..., None]
rgb[:] = glowcol * (1 - mix) + np.array(COL, np.float32) * mix
img = Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA")
bb = img.getbbox(); pad = 30 * S
img = img.crop((max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, W), min(bb[3] + pad, H)))
img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
img.save(a.out); print("titre", img.size, a.out)

if a.preview:
    bg = Image.open(a.preview[0]).convert("RGBA").resize((1920, 1080))
    x = (1920 - img.width) // 2; y = int(a.y * 1080 - img.height / 2)
    bg.alpha_composite(img, (x, max(y, 0)))
    bg.convert("RGB").save(a.preview[1]); print("apercu", a.preview[1])
