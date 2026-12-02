"""Cut ChatGPT engravings into animation layers.

body  -> seamless horizontal tile (band cropped, ends cross-faded)
piece -> RGBA cut-out: solid silhouette mask (threshold, close, fill holes from the border)

Usage:
  python prep_layers.py body  in.png out.png [--overlap 240]
  python prep_layers.py piece in.png out.png [--thresh 22] [--close 9]
"""
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

p = argparse.ArgumentParser()
p.add_argument("kind", choices=["body", "piece"]); p.add_argument("src"); p.add_argument("out")
p.add_argument("--overlap", type=int, default=240)
p.add_argument("--thresh", type=int, default=22)
p.add_argument("--close", type=int, default=9)
a = p.parse_args()

img = Image.open(a.src).convert("RGB")
rgb = np.asarray(img, np.float32)
lum = rgb.max(2)

def silhouette(lum, thresh, close):
    m = Image.fromarray(((lum > thresh) * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MaxFilter(close)).filter(ImageFilter.MinFilter(close))   # close gaps
    # everything reachable from the border through black is background
    pad = Image.new("L", (m.width + 2, m.height + 2), 0); pad.paste(m, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    bg = np.asarray(pad, np.uint8)[1:-1, 1:-1] == 128
    mask = Image.fromarray(((~bg) * 255).astype(np.uint8))
    return np.asarray(mask.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255

if a.kind == "body":
    rows = lum.mean(1); ys = np.where(rows > 12)[0]
    band = rgb[max(ys.min() - 6, 0):ys.max() + 6]
    alpha = silhouette(lum[max(ys.min() - 6, 0):ys.max() + 6], a.thresh, a.close)
    # 1) repeat length L where the strip best matches its own start
    o = a.overlap; Wd = band.shape[1]; g = band.max(2)
    best = min(range(Wd // 2, Wd - o), key=lambda L: np.mean((g[:, L:L + o] - g[:, :o]) ** 2))
    L = best
    # 2) min-cost vertical seam through the overlap: left of it comes from the strip end
    #    (columns L..L+o), right of it from the strip start (0..o) -> tile = band[:, 0:L] wrapped
    A = band[:, L:L + o]; B = band[:, :o]; Aa = alpha[:, L:L + o]; Ba = alpha[:, :o]
    cost = np.abs(A - B).sum(2)
    H_ = cost.shape[0]; acc = cost.copy(); back = np.zeros_like(cost, dtype=int)
    for y in range(1, H_):
        prev = np.stack([np.r_[np.inf, acc[y - 1, :-1]], acc[y - 1], np.r_[acc[y - 1, 1:], np.inf]])
        k = prev.argmin(0); back[y] = k - 1; acc[y] += prev.min(0)
    seam = np.zeros(H_, int); seam[-1] = acc[-1].argmin()
    for y in range(H_ - 1, 0, -1): seam[y - 1] = np.clip(seam[y] + back[y, seam[y]], 0, o - 1)
    left = (np.arange(o)[None, :] < seam[:, None])
    soft = np.asarray(Image.fromarray((left * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32)[..., None] / 255
    tile = band[:, :L].copy(); at = alpha[:, :L].copy()
    tile[:, :o] = A * soft + B * (1 - soft)
    at[:, :o] = Aa * soft[..., 0] + Ba * (1 - soft[..., 0])
    print("repeat length", L, "seam cost", round(float(np.mean(cost)), 1))
    out = np.dstack([tile, at * 255]).astype(np.uint8)
    print("tile", out.shape[1], "x", out.shape[0])
else:
    alpha = silhouette(lum, a.thresh, a.close)
    out = np.dstack([rgb, alpha * 255]).astype(np.uint8)
    ys, xs = np.where(alpha > 0.5)
    print("piece box x", xs.min(), xs.max(), "y", ys.min(), ys.max())
    edge = np.where(alpha[:, -3] > 0.5)[0]
    if len(edge): print("touches right edge at y", edge.min(), edge.max())
    red = (rgb[..., 0] - rgb[..., 1]) > 60
    if red.any(): ry, rx = np.where(red); print("red centre", int(rx.mean()), int(ry.mean()))
Image.fromarray(out, "RGBA").save(a.out)
