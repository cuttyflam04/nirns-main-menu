"""Render a seamless 'living idle' loop from a still image.

Dust motes drift up through a light shaft and the shaft breathes slowly.
Every motion has a period that divides the loop length, so the last frame
leads straight back into the first one.

Usage: python idle_loop.py still.png out.mp4 [--fade-in] [--seconds 10] [--shaft-x 0.5]
--fade-in: motes go from invisible to full strength over the clip (use once,
right after the intro, so nothing pops in).
"""
import argparse, subprocess
import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument("still"); p.add_argument("out")
p.add_argument("--seconds", type=int, default=10)
p.add_argument("--fps", type=int, default=30)
p.add_argument("--fade-in", action="store_true")
p.add_argument("--shaft-x", type=float, default=0.5, help="shaft centre, 0..1 of width")
p.add_argument("--motes", type=int, default=110)
p.add_argument("--seed", type=int, default=7)
p.add_argument("--crf", type=int, default=18)
p.add_argument("--gop", type=int, default=0, help="keyframe interval in frames (0 = 2 s)")
a = p.parse_args()

base = np.asarray(Image.open(a.still).convert("RGB"), dtype=np.float32) / 255.0
H, W, _ = base.shape
T, N = a.seconds, a.seconds * a.fps
rng = np.random.default_rng(a.seed)

# Light shaft mask: a soft column, strongest at the top.
xs = np.arange(W)[None, :]; ys = np.arange(H)[:, None]
cx = a.shaft_x * W
shaft = np.exp(-((xs - cx) / (0.11 * W)) ** 2) * np.clip(1.15 - ys / H, 0, 1)
shaft = shaft[..., None].astype(np.float32)

# Motes: each lives for a period L that divides T, with a random phase.
M = a.motes
life = rng.choice([T / 2, T], M) if T % 2 == 0 else np.full(M, float(T))
phase = rng.uniform(0, 1, M)
x0 = cx + rng.normal(0, 0.09 * W, M)
y0 = rng.uniform(0.15 * H, 1.0 * H, M)
rise = rng.uniform(8, 26, M)                      # px per second
sway_a = rng.uniform(3, 14, M); sway_k = rng.integers(1, 3, M)
size = rng.choice([1.2, 1.8, 2.6, 3.5], M, p=[0.45, 0.3, 0.17, 0.08])
gain = rng.uniform(0.25, 0.75, M) * np.interp(np.abs(x0 - cx), [0, 0.25 * W], [1, 0.35])

sprites = {}
def sprite(s):
    if s not in sprites:
        r = int(np.ceil(s * 3)); g = np.arange(-r, r + 1)
        sprites[s] = np.exp(-(g[None, :] ** 2 + g[:, None] ** 2) / (2 * s * s)).astype(np.float32)
    return sprites[s]

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
    "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "medium",
    "-crf", str(a.crf), "-g", str(a.gop or a.fps * 2), "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
    "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)

for f in range(N):
    t = f / a.fps
    breath = 0.05 * np.sin(2 * np.pi * t / T) + 0.02 * np.sin(2 * np.pi * 3 * t / T)
    frame = base * (1 + breath * shaft)
    glow = np.zeros((H, W), np.float32)
    master = min(1.0, t / T) if a.fade_in else 1.0
    for i in range(M):
        u = ((t / life[i]) + phase[i]) % 1.0                  # 0..1 through its life
        alpha = np.sin(np.pi * u) ** 2 * gain[i] * master
        if alpha < 0.01: continue
        x = x0[i] + sway_a[i] * np.sin(2 * np.pi * sway_k[i] * t / T + phase[i] * 6.28)
        y = y0[i] - rise[i] * life[i] * u
        sp = sprite(size[i]); r = sp.shape[0] // 2
        xi, yi = int(x), int(y)
        x1, y1, x2, y2 = max(xi - r, 0), max(yi - r, 0), min(xi + r + 1, W), min(yi + r + 1, H)
        if x1 >= x2 or y1 >= y2: continue
        glow[y1:y2, x1:x2] += alpha * sp[y1 - yi + r:y2 - yi + r, x1 - xi + r:x2 - xi + r]
    frame = 1 - (1 - frame) * (1 - np.clip(glow, 0, 1)[..., None] * 0.9)   # screen blend
    enc.stdin.write((np.clip(frame, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())

enc.stdin.close(); enc.wait()
print("ok", a.out)
