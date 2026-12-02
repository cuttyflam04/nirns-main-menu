"""Menu bitmaps for the Nirn's Guts start menu: labels (normal / selected), vertical rule, separator.

Drawn at 1080p size; the menu scales them by 2/3 (the Skyrim start menu stage is 1280x720).
Usage: python menu_assets.py outdir
Writes <name>.png and sizes.txt ("name w h" per line).
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
FONT = "E:/FDM/AI Projects/Claude/Projects/Nirn's Main Menu/sources/fonts/cinzel/Cinzel[wght].ttf"
S = 3
LABELS = {"continue": "CONTINUE", "new": "NEW", "load": "LOAD", "quit": "QUIT"}
SIZE, TRACK = 26, 7          # px at 1080p
sizes = []

def font(px, wght):
    f = ImageFont.truetype(FONT, px * S); f.set_variation_by_axes([wght]); return f

def save(name, rgba):
    img = Image.fromarray(rgba, "RGBA")
    img = img.resize((max(1, img.width // S), max(1, img.height // S)), Image.LANCZOS)
    img.save(f"{OUT}/{name}.png"); sizes.append(f"{name} {img.width} {img.height}")

def colourise(alpha, col, glow=None):
    a = alpha.astype(np.float32) / 255
    if glow:
        gcol, g1, g2 = glow
        src = Image.fromarray(alpha)
        b1 = np.asarray(src.filter(ImageFilter.GaussianBlur(g1 * S)), np.float32) / 255
        b2 = np.asarray(src.filter(ImageFilter.GaussianBlur(g2 * S)), np.float32) / 255
        tot = np.clip(a + 0.7 * b1 + 0.45 * b2, 0, 1)
        mix = np.clip(a / np.maximum(tot, 1e-4), 0, 1)[..., None]
        rgb = np.array(gcol, np.float32) * (1 - mix) + np.array(col[:3], np.float32) * mix
        return np.dstack([rgb, tot * 255 * col[3]]).astype(np.uint8)
    rgb = np.broadcast_to(np.array(col[:3], np.float32), a.shape + (3,))
    return np.dstack([rgb, a * 255 * col[3]]).astype(np.uint8)

f = font(SIZE, 500)
pad = 14 * S
asc, desc = f.getmetrics()
for key, text in LABELS.items():
    widths = [f.getlength(c) for c in text]
    w = int(sum(widths) + TRACK * S * (len(text) - 1)) + 2 * pad
    h = asc + desc + 2 * pad
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m); x = pad
    for c, cw in zip(text, widths):
        d.text((x, pad), c, font=f, fill=255); x += cw + TRACK * S
    m = np.asarray(m)
    save(f"lbl_{key}_n", colourise(m, (200, 216, 226, 0.78)))                                 # subdued blue-white
    save(f"lbl_{key}_s", colourise(m, (244, 251, 255, 1.0), ((150, 195, 225), 5, 14)))      # icy, soft blue glow

# vertical rule: a thin bright core with a faint halo, fading at both ends
RW, RH = 24 * S, 92 * S
core = np.zeros((RH, RW), np.uint8)
y = np.arange(RH); fade = np.sin(np.pi * y / (RH - 1)) ** 0.6
cx = RW // 2
for dx in range(-int(0.8 * S), int(0.8 * S) + 1):
    core[:, cx + dx] = (255 * fade).astype(np.uint8)
save("rule", colourise(core, (225, 240, 248, 0.95), ((140, 190, 225), 3, 9)))

# separator: hairline, low opacity
SW, SH = 6 * S, 24 * S
sep = np.zeros((SH, SW), np.uint8); sep[:, SW // 2 - S // 3: SW // 2 + S // 3 + 1] = 255
save("sep", colourise(sep, (200, 216, 226, 0.45)))

open(f"{OUT}/sizes.txt", "w").write("\n".join(sizes) + "\n")
print("\n".join(sizes))
