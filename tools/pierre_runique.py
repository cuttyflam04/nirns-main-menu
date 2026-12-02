"""02 - La pierre runique: carved granite runestone, Urnes serpent in red ochre, runes that burn
to the drums of Bloodrush (Nyghttones). Rendered frame by frame from precomputed relief maps.

v2 (user brief): the serpent starts at once. Its head emerges at the tail tip and travels around the
edge of the stone; the carved, painted body appears behind it as a trail. On the drop (12.77 s) the jaws
close on the tail. Then the runes light one by one from the tail to the head; the eye opens on bar 7.
After that, every real kick of the track sends a fire pulse running along the serpent.

Usage: python pierre_runique.py <track.mp3> <out.mp4> [--preview t1,t2] [--seconds 121.27]
"""
import argparse, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw

p = argparse.ArgumentParser()
p.add_argument("track"); p.add_argument("out")
p.add_argument("--preview", default="")
p.add_argument("--seconds", type=float, default=121.27)
p.add_argument("--fps", type=int, default=30)
p.add_argument("--crf", type=int, default=22)
a = p.parse_args()

W, H, FPS = 1920, 1080, a.fps
S = 2                                   # relief maps at 2x for the close-ups
MW, MH = W * S, H * S
BEAT = 60 / 75.2; BAR = 4 * BEAT; DROP = 4 * BAR      # 12.77 s
EYE_ON = 6 * BAR                                       # 19.15 s
ARRIVE = DROP - 0.12                                   # head reaches the tail just before the hit
FINAL = (960, 560, 1.12)                               # resting camera
rng = np.random.default_rng(7)

def smooth(e0, e1, t):
    u = np.clip((t - e0) / (e1 - e0), 0, 1); return u * u * (3 - 2 * u)

def fbm(h, w, beta, seed, f0=None):
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    f = np.hypot(fx, fy); f[0, 0] = 1
    spec = (r.normal(size=(h, w)) + 1j * r.normal(size=(h, w))) / f ** (beta / 2)
    if f0: spec *= np.exp(-(f / f0) ** 2)
    n = np.real(np.fft.ifft2(spec)).astype(np.float32); return (n - n.mean()) / n.std()

def _box(a, r, axis):
    c = np.cumsum(np.pad(a, [(r + 1, r) if ax == axis else (0, 0) for ax in range(a.ndim)], mode="edge"), axis=axis, dtype=np.float64)
    hi = np.take(c, np.arange(2 * r + 1, c.shape[axis]), axis=axis); lo = np.take(c, np.arange(0, c.shape[axis] - 2 * r - 1), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)

def gblur(a, sigma):
    """~Gaussian blur: three box passes per axis."""
    if a.ndim == 3: return np.dstack([gblur(a[..., c], sigma) for c in range(a.shape[2])])
    r = max(1, int(round(math.sqrt(12 * sigma * sigma / 3 + 1) / 2)))
    out = a.astype(np.float32)
    for _ in range(3): out = _box(_box(out, r, 0), r, 1)
    return out

def chaikin(pts, n=3, closed=True):
    for _ in range(n):
        q = []
        for i in (range(len(pts)) if closed else range(len(pts) - 1)):
            p0, p1 = pts[i], pts[(i + 1) % len(pts)]
            q += [(0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]), (0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1])]
        pts = q
    return pts

def tube(center, widths):
    left, right = [], []
    for i, (x, y) in enumerate(center):
        x0, y0 = center[max(i - 1, 0)]; x1, y1 = center[min(i + 1, len(center) - 1)]
        tx, ty = x1 - x0, y1 - y0; L = math.hypot(tx, ty) or 1
        nx, ny = -ty / L, tx / L; w = widths[i]
        left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
    return left + right[::-1]

def sc(pts, o=(0, 0)): return [((x - o[0]) * S, (y - o[1]) * S) for x, y in pts]

def normals(h):
    gy, gx = np.gradient(h); k = 46.0
    Nx, Ny, Nz = -gx * k, -gy * k, np.ones_like(h)
    nl = np.sqrt(Nx ** 2 + Ny ** 2 + Nz ** 2)
    return np.dstack([Nx / nl, Ny / nl, Nz / nl]).astype(np.float32)

# ----------------------------------------------------------------------------- serpent path (1080p coords)
path = []
def arc(cx, cy, r, a0, a1, n):
    for k in range(n): t = a0 + (a1 - a0) * k / (n - 1); path.append((cx + r * math.cos(t), cy + r * math.sin(t)))
path.append((905, 968))                                         # tail tip, inside the jaws
for k in range(1, 12): path.append((905 - 95 * k / 11, 970))
arc(810, 820, 150, math.pi / 2, math.pi, 30)
for k in range(1, 40): path.append((660, 820 - 350 * k / 39))
arc(960, 470, 300, math.pi, 2 * math.pi, 90)
for k in range(1, 40): path.append((1260, 470 + 350 * k / 39))
arc(1110, 820, 150, 0, math.pi / 2, 30)
NECK = path[-1]                                                  # (1110, 970), heading left
cum = np.r_[0, np.cumsum([math.hypot(path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1]) for i in range(len(path) - 1)])]
PLEN = float(cum[-1])
BW = 32
widths = [BW * min(1, 0.18 + 0.82 * (cum[i] / 140) ** 0.8) for i in range(len(path))]
PX = np.array([q[0] for q in path]); PY = np.array([q[1] for q in path])

def along(sv):
    """Position and tangent angle on the path at arc length sv."""
    sv = float(np.clip(sv, 0, PLEN))
    x, y = np.interp(sv, cum, PX), np.interp(sv, cum, PY)
    s0, s1 = max(sv - 6, 0), min(sv + 6, PLEN)
    tx = np.interp(s1, cum, PX) - np.interp(s0, cum, PX); ty = np.interp(s1, cum, PY) - np.interp(s0, cum, PY)
    return x, y, math.atan2(ty, tx)

# ----------------------------------------------------------------------------- stone relief (2x)
print("relief...")
yy, xx = np.mgrid[0:MH, 0:MW].astype(np.float32)
X1, Y1 = xx / S, yy / S
del xx, yy

def mask(draw, size=(MW, MH)):
    im = Image.new("L", size, 0); draw(ImageDraw.Draw(im)); return np.asarray(im, np.float32) / 255

slab = mask(lambda d: d.rounded_rectangle((585 * S, 70 * S, 1335 * S, 1400 * S), radius=375 * S, fill=255))
slab = np.clip((gblur(slab, 14 * S) - 0.5 + fbm(MH, MW, 3.0, 3, 0.02) * 0.10) * 6 + 0.5, 0, 1)
h0 = fbm(MH, MW, 2.6, 1, 0.08) * 0.30 + fbm(MH, MW, 1.8, 2) * 0.035 + gblur(slab, 7 * S) * 1.3

# albedo of the bare stone
cr = rng.random((MH, MW)).astype(np.float32)
crystals = gblur((cr > 0.992).astype(np.float32), 0.8 * S) * 3 - gblur((cr < 0.006).astype(np.float32), 0.8 * S) * 3
holes_r = rng.random((MH, MW)) < 0.05
del cr
gran = 0.5 + 0.10 * fbm(MH, MW, 2.0, 8, 0.05) + 0.06 * fbm(MH, MW, 1.2, 12) + 0.10 * np.clip(crystals, -1, 1)
del crystals
wall = np.array([0.17, 0.16, 0.15], np.float32); stone = np.array([0.50, 0.47, 0.43], np.float32)
alb0 = (wall * (1 - slab[..., None]) + stone * slab[..., None]) * (gran[..., None] * 1.7)
soot = np.exp(-(((X1 - 960) / 250) ** 2 + ((Y1 - 545) / 175) ** 4))
alb0 *= (1 - 0.55 * soot * slab)[..., None]
holes = (fbm(MH, MW, 2.0, 9) > 0.95) | holes_r
ochre = np.array([0.56, 0.15, 0.09], np.float32)

# carved body (without the head) + runes
ribbon = mask(lambda d: d.polygon(sc(tube(path, widths)), fill=255))
bb = gblur(ribbon, 1.5 * S)
edge = np.exp(-((bb - 0.5) / 0.17) ** 2) * (gblur(ribbon, 8 * S) > 0.02)
h1 = h0 + bb * 0.10 - gblur(edge, 1.0 * S) * 0.34

s_img = Image.new("I", (MW, MH), -1); sd = ImageDraw.Draw(s_img)
for i in range(len(path) - 1):
    sd.line(sc([path[i], path[i + 1]]), fill=int(cum[i]), width=int(2 * BW * S + 8))
smap = np.asarray(s_img, np.float32); del s_img

RUNES = {
    "f": [((-.3, -1), (-.3, 1)), ((-.3, -.5), (.4, -1)), ((-.3, 0), (.4, -.5))],
    "u": [((-.35, -1), (-.35, 1)), ((-.35, -1), (.35, -.3)), ((.35, -.3), (.35, 1))],
    "a": [((-.3, -1), (-.3, 1)), ((-.3, -.8), (.35, -.4)), ((-.3, -.3), (.35, .1))],
    "r": [((-.3, -1), (-.3, 1)), ((-.3, -1), (.3, -.6)), ((.3, -.6), (-.3, -.1)), ((-.3, -.1), (.35, 1))],
    "k": [((.3, -1), (-.3, -.3)), ((-.3, -.3), (.3, .4))],
    "g": [((-.4, -1), (.4, 1)), ((.4, -1), (-.4, 1))],
    "h": [((-.35, -1), (-.35, 1)), ((.35, -1), (.35, 1)), ((-.35, -.3), (.35, .3))],
    "n": [((0, -1), (0, 1)), ((-.35, -.3), (.35, .2))],
    "i": [((0, -1), (0, 1))],
    "s": [((-.3, -1), (.3, -.3)), ((.3, -.3), (-.3, .3)), ((-.3, .3), (.3, 1))],
    "t": [((0, -1), (0, 1)), ((0, -1), (-.4, -.5)), ((0, -1), (.4, -.5))],
    "b": [((-.3, -1), (-.3, 1)), ((-.3, -1), (.3, -.5)), ((.3, -.5), (-.3, 0)), ((-.3, 0), (.3, .5)), ((.3, .5), (-.3, 1))],
    "m": [((-.4, -1), (-.4, 1)), ((.4, -1), (.4, 1)), ((-.4, -1), (.4, -.2)), ((.4, -1), (-.4, -.2))],
    "o": [((-.4, 1), (.3, .1)), ((.4, 1), (-.3, .1)), ((-.3, .1), (0, -1)), ((.3, .1), (0, -1))],
}
seq = list("futarkguhnisbtmnio")
r_img = Image.new("I", (MW, MH), 0); rd = ImageDraw.Draw(r_img)
rune_s = []; pos = 170.0; rid = 0
while pos < PLEN - 60:
    x1, y1, ang = along(pos); tx, ty = math.cos(ang), math.sin(ang); nx, ny = -ty, tx
    rid += 1; rune_s.append(pos)
    for (a1, b1), (a2, b2) in RUNES[seq[(rid - 1) % len(seq)]]:
        q1 = (x1 + a1 * 21 * tx + b1 * 21 * nx, y1 + a1 * 21 * ty + b1 * 21 * ny)
        q2 = (x1 + a2 * 21 * tx + b2 * 21 * nx, y1 + a2 * 21 * ty + b2 * 21 * ny)
        rd.line(sc([q1, q2]), fill=rid, width=5 * S)
    pos += 47.0
rune_id = np.asarray(r_img, np.int32); del r_img
rune_m = (rune_id > 0).astype(np.float32)
NR = rid; rune_s = np.array(rune_s, np.float32)
h1 -= gblur(rune_m, 0.8 * S) * 0.24

paint = np.clip(ribbon - edge * 0.9, 0, 1) * (~holes) * np.clip(0.7 + 0.6 * (gran - 0.5), 0, 1)
alb1 = alb0 * (1 - paint[..., None] * 0.88) + ochre * paint[..., None] * 0.88
alb1 = alb1 * (1 - 0.75 * rune_m[..., None])

MAPS = {"N0": normals(h0), "N1": normals(h1), "alb0": alb0.astype(np.float32), "alb1": alb1.astype(np.float32),
        "rune": rune_m, "s": smap, "rid": rune_id.astype(np.float32)}

# ----------------------------------------------------------------------------- the head: a moving relief sprite
# local frame: origin at the neck, travel direction = -x (as in its final pose at the bottom)
HX0, HY0, HX1, HY1 = -230, -110, 70, 80
HWs, HHs = (HX1 - HX0) * S, (HY1 - HY0) * S
up = [(0, -36), (-40, -44), (-90, -40), (-135, -28), (-178, -14), (-186, -4), (-150, -2), (-112, 2)]
lo = [(-112, 2), (-150, 12), (-176, 22), (-168, 32), (-120, 38), (-60, 40), (0, 36)]
head_pts = chaikin(up + lo, 3)
lap_c = chaikin([(-40 + x, y) for x, y in [(0, -38), (30, -58), (66, -66), (100, -58), (118, -40), (106, -24), (88, -30)]], 3, closed=False)
lap = tube(lap_c, [10 * (1 - 0.7 * i / len(lap_c)) + 3 for i in range(len(lap_c))])
neckseg = tube([(x, 0) for x in np.linspace(-20, 60, 12)], [BW] * 12)         # short neck that overlaps the trail
eye_pts = chaikin([(-88, -22), (-70, -32), (-50, -24), (-70, -14)], 3)
o = (HX0, HY0)
hm = mask(lambda d: (d.polygon(sc(head_pts, o), fill=255), d.polygon(sc(lap, o), fill=255)), (HWs, HHs))
em_ = mask(lambda d: d.polygon(sc(eye_pts, o), fill=255), (HWs, HHs))
mo_ = mask(lambda d: d.line(sc([(-112, 2), (-180, 6)], o), fill=255, width=5 * S), (HWs, HHs))
hb = gblur(hm, 1.5 * S)
hedge = np.exp(-((hb - 0.5) / 0.17) ** 2) * (gblur(hm, 8 * S) > 0.02)
tex_h = fbm(HHs, HWs, 2.6, 31, 0.08) * 0.12
hh = tex_h + 1.3 + hb * 0.10 - gblur(hedge, 1.0 * S) * 0.34 - gblur(em_, 1.0 * S) * 0.22 - gblur(mo_, 1.0) * 0.25
HEAD = {"N": normals(hh), "a": np.clip(gblur(hm, 1.2 * S) * 1.4, 0, 1)}
g_ = 0.5 + 0.10 * fbm(HHs, HWs, 2.0, 32, 0.05)
hpaint = np.clip(hm - hedge * 0.9, 0, 1) * (rng.random((HHs, HWs)) > 0.05) * np.clip(0.7 + 0.6 * (g_ - 0.5), 0, 1)
halb = (stone * g_[..., None] * 1.7) * (1 - 0.55)
halb = halb * (1 - hpaint[..., None] * 0.88) + ochre * hpaint[..., None] * 0.88
halb *= (1 - 0.85 * gblur(em_, 0.6 * S))[..., None]
HEAD["alb"] = halb.astype(np.float32); HEAD["eye"] = em_
del h0, h1, alb0, alb1, gran, holes, holes_r, edge, bb, ribbon, slab, soot, paint

# ----------------------------------------------------------------------------- audio: kick envelope per frame
SR = 22050
raw = subprocess.run(["ffmpeg", "-v", "error", "-t", str(a.seconds + 1), "-i", a.track, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.float32)
hop = SR // FPS; nfr = len(x) // hop
spec = np.abs(np.fft.rfft(x[:nfr * hop].reshape(nfr, hop) * np.hanning(hop), axis=1))
freqs = np.fft.rfftfreq(hop, 1 / SR)
low = np.log1p(spec[:, (freqs > 35) & (freqs < 170)].sum(1))
on = np.maximum(np.diff(low, prepend=low[0]), 0); on = on / (np.percentile(on, 99.5) + 1e-9)
kicks = [i / FPS for i in range(2, nfr - 2) if on[i] > 0.45 and on[i] == on[i - 2:i + 3].max()]
energy = np.convolve(low, np.ones(FPS) / FPS, "same"); energy = (energy - energy.min()) / (np.ptp(energy) + 1e-9)
print(f"{len(kicks)} coups detectes")

# ----------------------------------------------------------------------------- choreography
def head_s(t):
    """Arc length of the neck: starts at the tail tip, travels the whole edge, arrives on the drop."""
    u = np.clip(t / ARRIVE, 0, 1)
    return PLEN * (0.12 * u + 0.88 * (0.5 - 0.5 * math.cos(math.pi * u)))

def head_pose(t):
    sv = head_s(t); x, y, ang = along(sv)
    lunge = 14 * math.exp(-((t - DROP) / 0.10) ** 2)               # the bite, on the hit
    x += math.cos(ang) * lunge; y += math.sin(ang) * lunge
    return x, y, ang

def camera(t):
    """Follows the head around the stone, then pulls back on the drop."""
    def follow(tt):
        acc = np.zeros(2); n = 0
        for k in range(8):                                          # trailing average = smooth follow
            x, y, ang = head_pose(max(tt - 0.09 * k, 0)); acc += (x + 70 * math.cos(ang), y + 70 * math.sin(ang)); n += 1
        cx, cy = acc / n
        z = 2.0 - 0.35 * smooth(0, ARRIVE, tt)
        hw, hh_ = W / 2 / z, H / 2 / z
        return min(max(cx, hw), W - hw), min(max(cy, hh_), H - hh_), z
    if t <= DROP: return follow(t)
    x0, y0, z0 = follow(DROP); x1, y1, z1 = FINAL
    u = 1 - (1 - np.clip((t - DROP) / 3.2, 0, 1)) ** 3
    return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 * (z1 / z0) ** u

CACHE = {}
def view(name, cx, cy, z, nearest=False):
    static = abs(z - FINAL[2]) < 1e-6 and abs(cx - FINAL[0]) < 1e-6 and abs(cy - FINAL[1]) < 1e-6
    if static and name in CACHE: return CACHE[name]
    arr = MAPS[name]
    hw, hh_ = W / 2 / z * S, H / 2 / z * S
    box = (cx * S - hw, cy * S - hh_, cx * S + hw, cy * S + hh_)
    chans = arr[..., None] if arr.ndim == 2 else arr
    out = [np.asarray(Image.fromarray(np.ascontiguousarray(chans[..., c]), "F").transform((W, H), Image.EXTENT, box,
           Image.NEAREST if nearest else Image.BILINEAR), np.float32) for c in range(chans.shape[2])]
    res = out[0] if arr.ndim == 2 else np.dstack(out)
    if static: CACHE[name] = res
    return res

def noise1(t, seed):
    return np.sin(t * 1.7 + seed) * 0.5 + np.sin(t * 3.9 + seed * 2.1) * 0.3 + np.sin(t * 9.3 + seed * 0.7) * 0.2

NE = 70
e_x = rng.uniform(300, 1620, NE); e_ph = rng.uniform(0, 1, NE); e_life = rng.uniform(4, 9, NE)
e_rise = rng.uniform(500, 1000, NE); e_sz = rng.uniform(1.2, 2.8, NE)
GY, GX = np.mgrid[0:H, 0:W].astype(np.float32)
FIRE = np.array([1.0, 0.62, 0.32], np.float32); EMBER = np.array([1.0, 0.45, 0.12], np.float32)
GLOWC = np.array([1.0, 0.50, 0.16], np.float32)

def frame(t):
    cx, cy, z = camera(t)
    s = view("s", cx, cy, z, True)
    hs = head_s(t)
    trail = np.where(s < 0, 1.0, np.clip((hs + 20 - s) / 22, 0, 1)).astype(np.float32)
    if hs >= PLEN - 1 and t > DROP: trail = np.ones_like(trail)
    full = bool(trail.min() > 0.999)
    N = view("N1", cx, cy, z); alb = view("alb1", cx, cy, z)
    if not full:
        tr = trail[..., None]
        N = view("N0", cx, cy, z) * (1 - tr) + N * tr; alb = view("alb0", cx, cy, z) * (1 - tr) + alb * tr
    rune = view("rune", cx, cy, z) * trail
    rid = view("rid", cx, cy, z, True).astype(int)
    wx = cx + (GX - W / 2) / z; wy = cy + (GY - H / 2) / z
    # --- head sprite, oriented along the path
    hx, hy, ang = head_pose(t)
    th = ang - math.pi                                              # final pose heads left (angle pi)
    ct, st = math.cos(th), math.sin(th)
    R = 260 * z
    px, py = (hx - cx) * z + W / 2, (hy - cy) * z + H / 2
    x1_, x2_, y1_, y2_ = int(max(px - R, 0)), int(min(px + R, W)), int(max(py - R, 0)), int(min(py + R, H))
    eye_l = None
    if x2_ > x1_ and y2_ > y1_:
        dx, dy = wx[y1_:y2_, x1_:x2_] - hx, wy[y1_:y2_, x1_:x2_] - hy
        lx = ct * dx + st * dy; ly = -st * dx + ct * dy                 # world -> local (inverse rotation)
        ix = ((lx - HX0) * S).astype(int); iy = ((ly - HY0) * S).astype(int)
        ok = (ix >= 0) & (ix < HWs) & (iy >= 0) & (iy < HHs)
        ixc, iyc = np.clip(ix, 0, HWs - 1), np.clip(iy, 0, HHs - 1)
        al = HEAD["a"][iyc, ixc] * ok * smooth(0.0, 0.5, t)
        hn = HEAD["N"][iyc, ixc]
        rnx = ct * hn[..., 0] - st * hn[..., 1]; rny = st * hn[..., 0] + ct * hn[..., 1]   # rotate the normals too
        sub = N[y1_:y2_, x1_:x2_]
        A = al[..., None]
        N = N.copy(); alb = alb.copy()
        N[y1_:y2_, x1_:x2_] = sub * (1 - A) + np.dstack([rnx, rny, hn[..., 2]]) * A
        alb[y1_:y2_, x1_:x2_] = alb[y1_:y2_, x1_:x2_] * (1 - A) + HEAD["alb"][iyc, ixc] * A
        eye_l = (HEAD["eye"][iyc, ixc] * ok * al, (y1_, y2_, x1_, x2_))
    # --- firelight
    fi = int(min(max(t * FPS, 0), len(energy) - 1))
    kick_now = sum(math.exp(-((t - kt) / 0.09) ** 2) for kt in kicks if -0.3 < t - kt < 0.6) if t > DROP else 0
    lx_, ly_, lz_ = 960 + 140 * noise1(t, 1), 1230 + 50 * noise1(t, 2), 420 + 70 * noise1(t, 3)
    inten = (1.0 + 0.16 * noise1(t * 2.3, 4) + 0.10 * min(kick_now, 1.5)) * (0.45 + 0.55 * smooth(0, 4.0, t))
    Lx, Ly, Lz = lx_ - wx, ly_ - wy, lz_
    Ld = np.sqrt(Lx ** 2 + Ly ** 2 + Lz ** 2)
    diff = np.clip((N[..., 0] * Lx + N[..., 1] * Ly + N[..., 2] * Lz) / Ld, 0, 1)
    att = 1 / (1 + (Ld / 900) ** 2)
    img = alb * (0.07 + (diff * att * 2.8 * inten)[..., None] * FIRE)
    # --- the fresh-carving front: warm dust where the trail is being cut
    if t < ARRIVE + 0.3:
        front = np.exp(-((s - hs + 45) / 30) ** 2) * (s >= 0) * (1 - smooth(ARRIVE - 0.4, ARRIVE + 0.3, t))
        img += alb * (front * 0.45)[..., None] * FIRE
    # --- runes: one by one from the tail to the head after the bite; then drum pulses
    glow = np.zeros((H, W), np.float32)
    if t > DROP:
        lit = np.zeros(NR + 1, np.float32)
        span = EYE_ON - DROP - 0.5
        for i in range(NR):
            t_on = DROP + 0.25 + rune_s[i] / PLEN * span
            lit[i + 1] = smooth(t_on, t_on + 0.18, t) * (0.55 + 0.12 * noise1(t * 3 + i, i)) + 1.1 * math.exp(-((t - t_on - 0.12) / 0.14) ** 2)
        g = lit[np.clip(rid, 0, NR)]
        if t > EYE_ON:
            for kt in kicks:
                dt = t - kt
                if kt > EYE_ON - 0.5 and 0 < dt < 2.6:
                    g += np.exp(-((s - dt / 2.2 * (PLEN + 60)) / 120) ** 2) * 0.9 * math.exp(-dt * 0.8) * (rid > 0)
        glow += g * rune
    if eye_l is not None:
        e_k = smooth(EYE_ON - 0.1, EYE_ON + 0.3, t) * (0.7 + 0.3 * energy[fi]) * 1.5
        y1_, y2_, x1_, x2_ = eye_l[1]; glow[y1_:y2_, x1_:x2_] += eye_l[0] * e_k
    small = gblur(np.asarray(Image.fromarray(glow, "F").resize((W // 4, H // 4), Image.BILINEAR), np.float32), 5)
    bloom = np.asarray(Image.fromarray(small, "F").resize((W, H), Image.BILINEAR), np.float32)
    img = img + (glow[..., None] * 1.1 + bloom[..., None] * 1.3) * GLOWC
    # --- embers
    dens = 0.25 + 0.75 * smooth(DROP - 1, DROP + 2, t)
    for i in range(int(NE * dens)):
        u = (t / e_life[i] + e_ph[i]) % 1.0
        wxp = e_x[i] + 30 * math.sin(t * 0.9 + i); wyp = 1150 - e_rise[i] * u
        px, py = (wxp - cx) * z + W / 2, (wyp - cy) * z + H / 2
        rr = e_sz[i] * z; al = math.sin(math.pi * u) * (0.5 + 0.5 * abs(math.sin(7 * t + i)))
        x1_, x2_, y1_, y2_ = int(max(px - 4 * rr, 0)), int(min(px + 4 * rr, W)), int(max(py - 4 * rr, 0)), int(min(py + 4 * rr, H))
        if x2_ <= x1_ or y2_ <= y1_: continue
        k_ = np.exp(-((GX[y1_:y2_, x1_:x2_] - px) ** 2 + (GY[y1_:y2_, x1_:x2_] - py) ** 2) / (2 * rr ** 2)) * al
        img[y1_:y2_, x1_:x2_] += k_[..., None] * EMBER
    vig = np.clip(1.3 - np.hypot((GX - W / 2) / 1150, (GY - H * 0.55) / 780), 0.2, 1)
    img *= vig[..., None]
    img *= smooth(0, 0.6, t) * (1 - smooth(a.seconds - 3, a.seconds - 0.05, t))
    return np.clip(img, 0, 1)

if a.preview:
    os.makedirs(a.out, exist_ok=True)
    for ts in a.preview.split(","):
        f = frame(float(ts)); Image.fromarray((f * 255 + 0.5).astype(np.uint8)).save(os.path.join(a.out, f"p_{float(ts):06.2f}.png"))
    print("preview ok")
else:
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-g", str(FPS * 2), "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1", a.out], stdin=subprocess.PIPE)
    n = int(round(a.seconds * FPS))
    for f in range(n):
        enc.stdin.write((frame(f / FPS) * 255 + 0.5).astype(np.uint8).tobytes())
        if f % 300 == 0: print("frame", f, "/", n, flush=True)
    enc.stdin.close(); enc.wait(); print("ok")
