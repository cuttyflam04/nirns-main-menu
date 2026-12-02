"""Intro animation: eye close-up -> match cut onto the dragon's eye -> ink reveal.

Usage: python intro_reveal.py main.png eye.png out.mp4 last.png
  --eye-x/--eye-y : position of the eye in main.png (pixels)
  --offset-x      : horizontal shift of the main image in the 1920x1080 frame
The last frame equals the resting composition, written to last.png for the idle loop.
"""
import argparse, subprocess
import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument("main"); p.add_argument("eye"); p.add_argument("out"); p.add_argument("last")
p.add_argument("--eye-x", type=float, default=1250); p.add_argument("--eye-y", type=float, default=290)
p.add_argument("--offset-x", type=int, default=240)
p.add_argument("--beam-x", type=float, default=None, help="light beam x in main.png (pixels)")
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=21)
a = p.parse_args()
W, H, FPS = 1920, 1080, a.fps
N = int(a.seconds * FPS)

def load(path, h):
    im = Image.open(path).convert("RGB")
    s = h / im.height
    return np.asarray(im.resize((round(im.width * s), h), Image.LANCZOS), np.float32) / 255.0, s

# Main image at a bit more than frame height so the slow pull-back has margin.
SCALE_END, SCALE_START = 1.0, 1.08
main, ms = load(a.main, H)
mh, mw = main.shape[:2]
canvas = np.zeros((H, W, 3), np.float32)
x0 = a.offset_x + (W - mw) // 2 if mw < W else a.offset_x
canvas_x = max(0, (W - mw) // 2 + a.offset_x)
cw = min(mw, W - canvas_x)
canvas[:, canvas_x:canvas_x + cw] = main[:, :cw]
eye_px = (a.eye_x * ms + canvas_x, a.eye_y * ms)          # eye position in the resting frame

eye, _ = load(a.eye, H)
eh, ew = eye.shape[:2]
eye_full = np.zeros((H, W, 3), np.float32)
ex = (W - ew) // 2
eye_full[:, max(ex, 0):max(ex, 0) + min(ew, W)] = eye[:, max(-ex, 0):max(-ex, 0) + min(ew, W)]

# Reveal field: distance from the eye along the drawing, broken up by noise.
rng = np.random.default_rng(3)
def fbm(h, w, octaves=5):
    out = np.zeros((h, w), np.float32); amp = 1.0
    for o in range(octaves):
        g = 2 ** (o + 2)
        small = rng.random((g * h // w + 2, g + 2)).astype(np.float32)
        img = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += amp * (np.asarray(img, np.float32) / 255.0 - 0.5); amp *= 0.55
    return out
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
dist = np.hypot(xx - eye_px[0], yy - eye_px[1]) / np.hypot(W, H)
field = dist * 1.6 + fbm(H, W) * 0.35
lum = canvas.max(2)
field = field - lum * 0.12                                  # bright strokes ink in slightly first
field = (field - field.min()) / (field.max() - field.min())

# Light beam mask (soft column above the sphere), revealed top-down later.
beam_x = (a.beam_x * ms + canvas_x) if a.beam_x is not None else eye_px[0] - 0.105 * W
beam = np.exp(-((xx - beam_x) / (0.05 * W)) ** 2) * (yy < 0.62 * H)

def smooth(e0, e1, t):
    u = np.clip((t - e0) / (e1 - e0), 0, 1); return u * u * (3 - 2 * u)

def zoom(img, s, cx, cy):
    """Scale img by s around (cx, cy), keep frame size."""
    if abs(s - 1) < 1e-4: return img
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    nw, nh = round(W * s), round(H * s)
    big = np.asarray(im.resize((nw, nh), Image.BICUBIC), np.float32) / 255.0
    ox, oy = round(cx * s - cx), round(cy * s - cy)
    out = np.zeros_like(img)
    sx0, sy0 = max(ox, 0), max(oy, 0)
    dx0, dy0 = max(-ox, 0), max(-oy, 0)
    w_ = min(W - dx0, nw - sx0); h_ = min(H - dy0, nh - sy0)
    out[dy0:dy0 + h_, dx0:dx0 + w_] = big[sy0:sy0 + h_, sx0:sx0 + w_]
    return out

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
    "-crf", "18", "-g", str(FPS * 2), "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
    a.out], stdin=subprocess.PIPE)

red = np.array([1.0, 0.15, 0.1], np.float32)
for f in range(N):
    t = f / FPS
    frame = np.zeros((H, W, 3), np.float32)

    # 1) Eye close-up: fades in, slow push-in, iris brightens.
    if t < 7.5:
        e_in = smooth(1.5, 4.0, t)
        s_eye = 1.0 + 0.04 * smooth(1.5, 5.0, t)
        # match cut: shrink toward the dragon's eye position from 5 s to 7.5 s
        k = smooth(5.4, 7.5, t)
        s_cut = s_eye * (0.09 / s_eye) ** k                # geometric shrink: reads as a steady pull-back
        img = zoom(eye_full, s_cut, W / 2, H / 2)
        # travel first, then shrink onto the dragon's eye where it sits in the zoomed main image
        s_main = SCALE_START + (SCALE_END - SCALE_START) * smooth(6.0, 20.5, t)
        zcx, zcy = eye_px[0] - 100, H * 0.48
        tx, ty = zcx + (eye_px[0] - zcx) * s_main, zcy + (eye_px[1] - zcy) * s_main
        kp = smooth(5.0, 6.3, t)
        dx = round(kp * (tx - W / 2)); dy = round(kp * (ty - H / 2))
        sh = np.zeros_like(img)                              # shift without wrap-around
        sh[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = \
            img[max(-dy, 0):H - max(dy, 0), max(-dx, 0):W - max(dx, 0)]
        img = sh
        frame += img * e_in * (1 - smooth(6.5, 7.5, t))

    # 2) Main image: ink reveal from the eye, slow pull-back.
    if t >= 5.0:
        r = smooth(5.6, 17.0, t)                            # reveal progress 0..1
        edge = 0.05
        m = np.clip((r * (1 + edge) - field) / edge, 0, 1)
        front = np.clip(1 - np.abs(r * (1 + edge) - field - edge / 2) / (edge / 2), 0, 1) * (r < 0.999)
        img = canvas * m[..., None]
        img = img + (front * lum)[..., None] * 0.6         # bright 'wet ink' front
        # the red eye glows from the very start of the reveal
        glow = np.exp(-((xx - eye_px[0]) ** 2 + (yy - eye_px[1]) ** 2) / (2 * 14 ** 2))
        img = img + (glow * 0.5 * smooth(5.5, 7.0, t) * (1 - 0.6 * smooth(9, 14, t)))[..., None] * red
        # beam brightens top-down once the drawing is mostly there (adds light, hides nothing)
        b = smooth(13.5, 18.5, t)
        sweep = np.clip((b * 1.3 * H - yy) / (0.25 * H), 0, 1) * (1 - b)
        img = img + (beam * sweep * 0.25)[..., None]
        s = SCALE_START + (SCALE_END - SCALE_START) * smooth(6.0, 20.5, t)
        frame += zoom(img, s, eye_px[0] - 100, H * 0.48)

    frame = np.clip(frame, 0, 1)
    out8 = (frame * 255 + 0.5).astype(np.uint8)
    enc.stdin.write(out8.tobytes())

enc.stdin.close(); enc.wait()
Image.fromarray(out8).save(a.last)
print("ok", a.out, "eye at", [round(v) for v in eye_px], "beam x", round(beam_x))
