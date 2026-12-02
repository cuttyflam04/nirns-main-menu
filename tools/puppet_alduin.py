"""Alduin ouroboros: cut-out puppet animation, rendered frame by frame.

Layers (back to front): beam, smoke, wings (bending), ring body (texture slithers
along the circle into the mouth), head (breathes, bites), eye glow, embers, the
intro eye close-up.

Every idle motion is periodic with period LOOP seconds, and every intro envelope
reaches exactly 1 at INTRO seconds, so frames [INTRO, INTRO+LOOP) form a seamless loop.

Usage: python puppet_alduin.py <assets dir> <out dir> [--preview t1,t2,...] [--scale 0.5]
Outputs intro.mp4 and loop.mp4 (or preview PNG frames).
"""
import argparse, os, subprocess
import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument("assets"); p.add_argument("out")
p.add_argument("--preview", default="")
p.add_argument("--scale", type=float, default=1.0, help="render scale for quick previews")
p.add_argument("--wing-root", default="40,990", help="wing root x,y in wing.png")
p.add_argument("--fps", type=int, default=30)
p.add_argument("--crf-loop", type=int, default=21)
p.add_argument("--test", default="", help="noscroll,nosmoke,nobeam: cost tests")
p.add_argument("--seconds", type=float, default=0, help="limit loop length (tests)")
a = p.parse_args()

SC = a.scale
W, H = int(1920 * SC), int(1080 * SC)
FPS = a.fps
INTRO, LOOP = 22.0, 30.0
TAU = 2 * np.pi

def load(name):
    return np.asarray(Image.open(os.path.join(a.assets, name)).convert("RGBA"), np.float32) / 255.0

def smooth(e0, e1, t):
    u = np.clip((t - e0) / (e1 - e0), 0, 1); return u * u * (3 - 2 * u)

def per(t, k=1, ph=0.0):           # periodic helper: k cycles per loop
    return np.sin(TAU * k * (t - INTRO) / LOOP + ph)

# ---------------------------------------------------------------- geometry
CX, CY = 960 * SC, 548 * SC
T = 160 * SC                                   # ring thickness on screen
body = load("body_tile.png")                   # (369, 1232, 4)
BH, BL = body.shape[0], body.shape[1]
NT = 5                                         # tiles around the ring (integer -> seamless)
R = NT * BL * (T / BH) / TAU                   # mid radius so the texture closes exactly
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
dx, dy = xx - CX, yy - CY
rr = np.hypot(dx, dy)
th = np.arctan2(dx, -dy)                       # 0 at top, clockwise positive
ring_mask = (rr > R - T / 2 - 2) & (rr < R + T / 2 + 2)
iy, ix = np.where(ring_mask)
v_src = np.clip((R + T / 2 - rr[iy, ix]) / T * (BH - 1), 0, BH - 1)   # spikes outward
s_src = (th[iy, ix] % TAU) / TAU * NT * BL                             # arc position in tile px
TH_NECK = np.radians(28)                       # where the neck joins the ring
th_cw = (th[iy, ix] - TH_NECK) % TAU           # clockwise angle from the neck

def sample_body(u, v):
    u0 = np.floor(u).astype(int) % BL; u1 = (u0 + 1) % BL; fu = (u - np.floor(u))[:, None]
    v0 = np.floor(v).astype(int); v1 = np.minimum(v0 + 1, BH - 1); fv = (v - v0)[:, None]
    return (body[v0, u0] * (1 - fu) * (1 - fv) + body[v0, u1] * fu * (1 - fv) +
            body[v1, u0] * (1 - fu) * fv + body[v1, u1] * fu * fv)

def scroll(t):                                 # tile px; one tile per loop + intro rush
    idle = 0.0 if "noscroll" in a.test else BL * (t - INTRO) / LOOP
    rush = 2.2 * BL * (1 - smooth(4.5, INTRO, t))
    return idle - rush

# ---------------------------------------------------------------- sprites
head = load("head.png"); HS = (T / 415.0)      # neck in head.png is 415 px thick
NECK_A = (1535.0, (318 + 733) / 2)             # neck end in head.png
EYE_H = (475.0, 358.0)                         # eye in head.png
wing = load("wing.png"); WR = tuple(float(v) for v in a.wing_root.split(","))
WS = 0.36 * SC
eye_close = load("eye.png")

def place(sprite, s, rot_deg, anchor, pos):
    """Affine-place an RGBA sprite: anchor (sprite px) lands on pos (screen px)."""
    im = Image.fromarray((np.clip(sprite, 0, 1) * 255).astype(np.uint8), "RGBA")
    ph = np.radians(rot_deg); c, si = np.cos(ph) / s, np.sin(ph) / s
    A_ = (c, si, anchor[0] - (c * pos[0] + si * pos[1]), -si, c, anchor[1] - (-si * pos[0] + c * pos[1]))
    out = im.transform((W, H), Image.AFFINE, A_, resample=Image.BILINEAR)
    return np.asarray(out, np.float32) / 255.0

def over(dst, layer, k=1.0):
    al = layer[..., 3:4] * k
    return dst * (1 - al) + layer[..., :3] * al

def screen(dst, light):
    return 1 - (1 - dst) * (1 - np.clip(light, 0, 1))

# wing bend: pre-scale the wing, then bend it around its root (tips lag behind)
wsm = np.asarray(Image.fromarray((wing * 255).astype(np.uint8), "RGBA").resize(
    (int(wing.shape[1] * WS), int(wing.shape[0] * WS)), Image.LANCZOS), np.float32) / 255.0
wroot = (WR[0] * WS, WR[1] * WS)
wy, wx = np.mgrid[0:wsm.shape[0], 0:wsm.shape[1]].astype(np.float32)
wd = np.hypot(wx - wroot[0], wy - wroot[1]); wphi = np.arctan2(wy - wroot[1], wx - wroot[0])
wdn = wd / wd.max()

def bent_wing(bend):
    phi = wphi - bend * wdn ** 1.6
    sx = wroot[0] + wd * np.cos(phi); sy = wroot[1] + wd * np.sin(phi)
    sx = np.clip(sx, 0, wsm.shape[1] - 1).astype(int); sy = np.clip(sy, 0, wsm.shape[0] - 1).astype(int)
    return wsm[sy, sx]

# ---------------------------------------------------------------- engraved smoke (periodic noise)
rng = np.random.default_rng(11)
def periodic_noise(h, w, beta=3.2, f0=0.006):
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    f = np.hypot(fx, fy * 1.6); f[0, 0] = 1
    spec = (rng.normal(size=(h, w)) + 1j * rng.normal(size=(h, w))) / f ** (beta / 2) * np.exp(-(f / (f0 / SC)) ** 2)
    n = np.real(np.fft.ifft2(spec)); return (n - n.mean()) / n.std()
SMH = int(540 * SC)                            # noise tile height = scroll per loop
smoke_n = periodic_noise(SMH, W, 4.2).astype(np.float32)
smoke_n2 = periodic_noise(SMH, W, 3.6).astype(np.float32)
hatch = (0.5 + 0.5 * np.sin(yy * TAU / (5.0 * SC) + xx * 0.012)).astype(np.float32)
smoke_zone = (np.clip((yy - 0.48 * H) / (0.45 * H), 0, 1) ** 1.3 *
              (1 - 0.75 * np.exp(-((xx - CX) / (0.16 * W)) ** 2) * (yy < 0.8 * H))).astype(np.float32)

def smoke(t):
    off = int(round(((t - INTRO) / LOOP) * SMH)) % SMH          # rises one tile per loop
    off2 = int(round(((t - INTRO) / LOOP) * 2 * SMH)) % SMH
    rows = (np.arange(H) + off) % SMH; rows2 = (np.arange(H) + off2) % SMH
    d = smoke_n[rows] * 0.75 + smoke_n2[rows2] * 0.45
    dens = np.clip((d + 0.2) * 0.6, 0, 1) * smoke_zone
    # engraved smoke: contour lines of the density field, thicker where denser
    c = (d * 2.8) % 1.0
    lines = np.exp(-((c - 0.5) / (0.07 + 0.08 * dens)) ** 2)
    return lines * np.clip(dens * 1.6, 0, 1) * 0.5

# light beam drawn as fine vertical lines, from the top onto the menu
beam_core = np.exp(-((xx - CX) / (0.075 * W)) ** 2) * np.clip(1.05 - yy / (0.75 * H), 0, 1)
beam_lines = 0.55 + 0.45 * np.sin(xx * TAU / (4.0 * SC))
BEAM = (beam_core * beam_lines).astype(np.float32)

# embers: periodic lifetimes
NE = 46
e_x0 = rng.uniform(0.08, 0.92, NE) * W; e_life = rng.choice([LOOP / 3, LOOP / 2, LOOP], NE)
e_ph = rng.uniform(0, 1, NE); e_rise = rng.uniform(0.35, 0.8, NE) * H
e_sway = rng.uniform(6, 22, NE) * SC; e_size = rng.uniform(1.0, 2.4, NE) * SC
def embers(t, master):
    g = np.zeros((H, W, 3), np.float32)
    for i in range(NE):
        u = ((t - INTRO) / e_life[i] + e_ph[i]) % 1.0
        al = np.sin(np.pi * u) ** 1.5 * master * 0.9
        if al < 0.02: continue
        x = e_x0[i] + e_sway[i] * np.sin(TAU * (t - INTRO) / LOOP * 2 + i)
        y = H * 1.02 - e_rise[i] * u
        r = int(e_size[i] * 3) + 1; xi, yi = int(x), int(y)
        x1, x2, y1, y2 = max(xi - r, 0), min(xi + r + 1, W), max(yi - r, 0), min(yi + r + 1, H)
        if x1 >= x2 or y1 >= y2: continue
        gy, gx = np.mgrid[y1:y2, x1:x2]
        k = np.exp(-((gx - x) ** 2 + (gy - y) ** 2) / (2 * e_size[i] ** 2)) * al
        g[y1:y2, x1:x2] += k[..., None] * np.array([1.0, 0.32, 0.08], np.float32)
    return g

# ---------------------------------------------------------------- frame
def frame(t):
    img = np.zeros((H, W, 3), np.float32)
    # beam (behind everything), flickers gently
    b_env = smooth(12.5, 17.0, t)
    img = screen(img, BEAM[..., None] * 0.16 * b_env * (1 + (0 if "nobeam" in a.test else 1) * (0.15 * per(t, 3) + 0.08 * per(t, 7, 1.3))))
    # smoke
    s_env = smooth(9.0, 16.0, t)
    if "nosmoke" not in a.test: img = screen(img, (smoke(t) * s_env)[..., None])
    # wings: unfurl in the intro, then breathe (2 slow beats per loop)
    w_env = smooth(8.5, 14.5, t)
    over_shoot = 6 * np.sin(np.pi * smooth(12.0, 16.0, t))
    for side in (1, -1):
        unfurl = -75 * (1 - w_env) + over_shoot * w_env
        breath = 3.5 * per(t, 2, 0.0 if side > 0 else 0.4)
        bend = np.radians(-0.6 * breath) + np.radians(-25) * (1 - w_env)
        wimg = bent_wing(bend)
        root_pos = (CX + side * (R + 0.18 * T) * np.sin(np.radians(62)), CY - (R + 0.1 * T) * np.cos(np.radians(62)))
        if side < 0: wimg = wimg[:, ::-1]; anc = (wsm.shape[1] - 1 - wroot[0], wroot[1])
        else: anc = wroot
        rot = side * (unfurl + breath - 8)
        layer = place(wimg, 1.0, rot, anc, root_pos)
        sc_env = 0.35 + 0.65 * w_env
        img = over(img, layer, w_env ** 0.7)
    # ring body: texture slithers clockwise into the mouth; drawn on from the neck in the intro
    reveal = smooth(5.2, 12.5, t)
    col = sample_body(s_src - scroll(t), v_src)
    front = TAU * reveal * 1.04
    vis = np.clip((front - th_cw) / 0.12, 0, 1)
    shade = 0.82 + 0.18 * np.cos(th[iy, ix] - np.radians(-30))      # light from the top-left
    al = col[:, 3] * vis
    img[iy, ix] = img[iy, ix] * (1 - al[:, None]) + col[:, :3] * shade[:, None] * al[:, None]
    # wet-ink front glow while drawing
    if 0 < reveal < 1:
        fg = np.exp(-((th_cw - front + 0.05) / 0.05) ** 2) * col[:, 3] * 0.5
        img[iy, ix] = np.clip(img[iy, ix] + fg[:, None], 0, 1)
    # head: inks in, bites at 5.5 s (music hit), then breathes
    h_env = smooth(5.0, 7.0, t)
    bite = -6 * np.exp(-((t - 5.8) / 0.35) ** 2)
    neck_pos = (CX + R * np.sin(TH_NECK), CY - R * np.cos(TH_NECK))
    hrot = -np.degrees(TH_NECK) + 12 + bite + 1.2 * per(t, 3) + 0.5 * per(t, 1, 0.7)
    hl = place(head, HS, hrot, NECK_A, neck_pos)
    # fade the neck end into the ring
    phn = np.radians(hrot); dirx, diry = np.cos(phn), np.sin(phn)
    along = (xx - neck_pos[0]) * dirx + (yy - neck_pos[1]) * diry
    hl[..., 3] *= np.clip(-along / (70 * SC), 0, 1)
    img = over(img, hl, h_env)
    # eye glow (pulses, blinks once per loop)
    ex = neck_pos[0] + HS * ((EYE_H[0] - NECK_A[0]) * np.cos(phn) - (EYE_H[1] - NECK_A[1]) * np.sin(phn))
    ey = neck_pos[1] + HS * ((EYE_H[0] - NECK_A[0]) * np.sin(phn) + (EYE_H[1] - NECK_A[1]) * np.cos(phn))
    lt = (t - INTRO) % LOOP
    blink = 1 - 0.9 * np.exp(-((lt - 17.0) / 0.12) ** 2)
    glow_k = (0.55 + 0.25 * per(t, 3, 0.5)) * h_env * blink
    gr = 26 * SC
    x1, x2, y1, y2 = int(max(ex - 4 * gr, 0)), int(min(ex + 4 * gr, W)), int(max(ey - 4 * gr, 0)), int(min(ey + 4 * gr, H))
    if x2 > x1 and y2 > y1:
        g = np.exp(-((xx[y1:y2, x1:x2] - ex) ** 2 + (yy[y1:y2, x1:x2] - ey) ** 2) / (2 * gr ** 2)) * glow_k
        img[y1:y2, x1:x2] = screen(img[y1:y2, x1:x2], g[..., None] * np.array([1.0, 0.12, 0.06], np.float32))
    # embers
    img = screen(img, embers(t, smooth(10.0, 16.0, t)))
    # intro: eye close-up, then it shrinks onto the head's eye (match cut)
    if t < 7.2:
        e_in = smooth(1.2, 3.8, t); k = smooth(4.6, 7.0, t); kp = smooth(4.6, 5.9, t)
        s0 = (H / eye_close.shape[0]) * (1 + 0.05 * smooth(1.2, 4.8, t))
        s1 = HS * 0.55
        s = s0 * (s1 / s0) ** k
        pos = ((1 - kp) * W / 2 + kp * ex, (1 - kp) * H / 2 + kp * ey)
        el = place(eye_close, s, 0, (eye_close.shape[1] / 2, eye_close.shape[0] / 2), pos)
        img = screen(img, el[..., :3] * (el[..., 3:4] * e_in * (1 - smooth(6.2, 7.2, t))))
    # vignette keeps the menu readable at the centre top
    return np.clip(img, 0, 1)

def encoder(path, crf, gop):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
        "-crf", str(crf), "-g", str(gop), "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
        path], stdin=subprocess.PIPE)

os.makedirs(a.out, exist_ok=True)
if a.preview:
    for ts in a.preview.split(","):
        f = frame(float(ts)); Image.fromarray((f * 255 + 0.5).astype(np.uint8)).save(os.path.join(a.out, f"prev_{float(ts):05.1f}.png"))
    print("preview ok")
else:
    for name, t0, t1, crf, gop in (([] if a.seconds else [("intro.mp4", 0, INTRO, 18, 60)]) + [("loop.mp4", INTRO, INTRO + (a.seconds or LOOP), a.crf_loop, 150)]):
        enc = encoder(os.path.join(a.out, name), crf, gop)
        for f in range(int(round((t1 - t0) * FPS))):
            enc.stdin.write((frame(t0 + f / FPS) * 255 + 0.5).astype(np.uint8).tobytes())
        enc.stdin.close(); enc.wait(); print("ok", name)
