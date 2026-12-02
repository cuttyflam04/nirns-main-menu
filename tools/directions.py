"""Three style directions for the main menu (one still each, 1920x1080).

A  runestone : carved granite slab, Urnes serpent band painted in red ochre, runes, firelight
B  shadow    : skald's shadow play, translucent cut leather puppets on a lamp-lit screen
C  ink       : flat field + ivory carrier + trembling dip-pen ink (anthropic-art grammar, Nordic palette)

Usage: python directions.py <out dir>
"""
import io, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080
rng = np.random.default_rng(5)

def fbm(h, w, beta, seed, f0=None):
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    f = np.hypot(fx, fy); f[0, 0] = 1
    spec = (r.normal(size=(h, w)) + 1j * r.normal(size=(h, w))) / f ** (beta / 2)
    if f0: spec *= np.exp(-(f / f0) ** 2)
    n = np.real(np.fft.ifft2(spec)); return ((n - n.mean()) / n.std()).astype(np.float32)

def blur(a, r):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255

def mask_from(draw_fn, size=(W, H)):
    im = Image.new("L", size, 0); draw_fn(ImageDraw.Draw(im)); return np.asarray(im, np.float32) / 255

def font(name, size):
    for n in name:
        try: return ImageFont.truetype(n, size)
        except OSError: pass
    return ImageFont.load_default()

def menu_mock(img, color=(235, 232, 225), shadow=True):
    """Untarnished-like centred title + buttons, to judge readability."""
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    f1, f2, f3 = font(["georgiai.ttf", "georgia.ttf"], 22), font(["georgia.ttf"], 64), font(["georgia.ttf"], 22)
    items = [("The Elder Scrolls V", f1, 405), ("S K Y R I M", f2, 440), ("CONTINUE", f3, 520), ("NEW", f3, 567), ("LOAD", f3, 614), ("QUIT", f3, 661)]
    for txt, f, y in items:
        w = d.textlength(txt, font=f)
        if shadow: d.text((960 - w / 2 + 2, y + 2), txt, font=f, fill=(0, 0, 0, 170))
        d.text((960 - w / 2, y), txt, font=f, fill=color + (255,))
    return np.asarray(Image.alpha_composite(im, lay).convert("RGB"), np.float32) / 255

def save(img, name):
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name))

# Elder Futhark runes as strokes in a box x[-.5,.5] y[-1,1] (y down)
RUNES = {
    "f": [((-.3, -1), (-.3, 1)), ((-.3, -.5), (.4, -1)), ((-.3, 0), (.4, -.5))],
    "u": [((-.35, -1), (-.35, 1)), ((-.35, -1), (.35, -.3)), ((.35, -.3), (.35, 1))],
    "th": [((-.3, -1), (-.3, 1)), ((-.3, -.45), (.35, 0)), ((.35, 0), (-.3, .45))],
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
WORD = "dovahkiin alduin kel"  # rough transliteration, letters missing from RUNES fall back to i

# =============================================================== A runestone
def direction_a():
    h = fbm(H, W, 3.0, 1) * 0.35 + fbm(H, W, 1.6, 2) * 0.05
    # slab: arched top monolith, irregular edge
    def slab(d):
        d.rounded_rectangle((580, 60, 1340, 1300), radius=380, fill=255)
    sm = mask_from(slab)
    edge_noise = fbm(H, W, 3.2, 3) * 0.12
    sm = np.clip((blur(sm, 14) - 0.5 + edge_noise) * 6 + 0.5, 0, 1)
    h += blur(sm, 6) * 1.4
    # serpent band centreline
    pts = []
    pts += [(760 + 0 * k, 1050 - 0 * k) for k in range(1)]
    for k in range(20): u = k / 19; pts.append((760 - 100 * math.sin(u * math.pi / 2), 1050 - 90 * u))
    for k in range(40): pts.append((660, 960 - 480 * k / 39))
    for k in range(60):
        a = math.pi + math.pi * k / 59; pts.append((960 + 300 * math.cos(a), 480 + 300 * math.sin(a)))
    for k in range(40): pts.append((1260, 480 + 420 * k / 39))
    for k in range(20): u = k / 19; pts.append((1260 - 90 * math.sin(u * math.pi / 2), 900 + 100 * math.sin(u * math.pi / 2) ** 0.8))
    neck = pts[-1]
    BW = 66
    ribbon = mask_from(lambda d: d.line(pts, fill=255, width=BW, joint="curve"))
    rb = blur(ribbon, 2.0)
    edge = np.exp(-((rb - 0.5) / 0.16) ** 2) * (blur(ribbon, 10) > 0.02)
    h += rb * 0.10 - blur(edge, 1.2) * 0.30
    # head (Urnes style: almond eye, curled lappet), facing left at the bottom
    hx, hy = neck[0] - 60, neck[1] + 8
    head_poly = [(hx + 70, hy - 34), (hx, hy - 44), (hx - 70, hy - 30), (hx - 118, hy - 6), (hx - 96, hy + 10),
                 (hx - 40, hy + 8), (hx - 92, hy + 26), (hx - 60, hy + 40), (hx + 10, hy + 32), (hx + 70, hy + 34)]
    headm = mask_from(lambda d: d.polygon(head_poly, fill=255))
    lappet = mask_from(lambda d: d.arc((hx - 10, hy - 110, hx + 90, hy - 20), 120, 400, fill=255, width=16))
    headm = np.maximum(headm, lappet)
    hb = blur(headm, 2)
    h += hb * 0.10 - blur(np.exp(-((hb - 0.5) / 0.16) ** 2) * (blur(headm, 10) > 0.02), 1.2) * 0.30
    eye = mask_from(lambda d: d.ellipse((hx - 52, hy - 22, hx - 22, hy - 8), fill=255))
    h -= blur(eye, 1.5) * 0.25
    # runes along the band (skip the curved ends)
    groove = Image.new("L", (W, H), 0); g = ImageDraw.Draw(groove)
    letters = [c for c in WORD.replace(" ", "")] * 6
    li = 0; acc = 0.0
    for i in range(25, len(pts) - 25):
        x0, y0 = pts[i - 1]; x1, y1 = pts[i]
        acc += math.hypot(x1 - x0, y1 - y0)
        if acc < 46: continue
        acc = 0.0
        tx, ty = (x1 - x0), (y1 - y0); L = math.hypot(tx, ty) or 1; tx, ty = tx / L, ty / L
        nx, ny = -ty, tx
        key = letters[li % len(letters)]; li += 1
        for (a1, b1), (a2, b2) in RUNES.get(key, RUNES["i"]):
            # rune upright across the ribbon: rune y -> along normal, rune x -> along tangent
            p1 = (x1 + a1 * 22 * tx + b1 * 22 * nx, y1 + a1 * 22 * ty + b1 * 22 * ny)
            p2 = (x1 + a2 * 22 * tx + b2 * 22 * nx, y1 + a2 * 22 * ty + b2 * 22 * ny)
            g.line([p1, p2], fill=255, width=5)
    gm = np.asarray(groove, np.float32) / 255 * ribbon
    h -= blur(gm, 1.0) * 0.22
    # shading
    gy, gx = np.gradient(h)
    nxv, nyv, nzv = -gx * 46, -gy * 46, np.ones_like(h)
    nl = np.sqrt(nxv ** 2 + nyv ** 2 + nzv ** 2)
    L = np.array([-0.42, 0.40, 0.81]); L /= np.linalg.norm(L)       # firelight from lower left
    diff = np.clip((nxv * L[0] + nyv * L[1] + nzv * L[2]) / nl, 0, 1)
    # albedo: granite speckle; wall darker
    speck = rng.random((H, W)).astype(np.float32)
    gran = 0.5 + 0.12 * fbm(H, W, 2.2, 8) + 0.10 * (speck > 0.985) - 0.10 * (speck < 0.02)
    base_wall = np.array([0.20, 0.19, 0.18]); base_slab = np.array([0.56, 0.53, 0.48])
    alb = (base_wall * (1 - sm[..., None]) + base_slab * sm[..., None]) * gran[..., None] * 1.6
    # red ochre paint eaten by the stone
    holes = (fbm(H, W, 2.0, 9) > 0.9) | (rng.random((H, W)) < 0.06)
    paint = np.clip(np.maximum(ribbon, headm) - edge * 0.9, 0, 1) * (~holes) * (0.75 + 0.25 * gran)
    ochre = np.array([0.58, 0.17, 0.10])
    alb = alb * (1 - paint[..., None] * 0.85) + ochre * paint[..., None] * 0.85
    alb = alb * (1 - gm[..., None] * 0.7)                           # soot in rune grooves
    alb = alb * (1 - blur(eye, 1)[..., None] * 0.8)
    shade = 0.28 + 0.95 * diff
    img = alb * shade[..., None]
    # firelight from below: warm, flickering pools
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    fire = np.exp(-((xx - 900) / 900) ** 2 - ((yy - 1250) / 700) ** 2)
    img = img * (1 + fire[..., None] * np.array([0.9, 0.45, 0.15]))
    vign = np.clip(1.25 - np.hypot((xx - 960) / 1100, (yy - 600) / 760), 0.15, 1)
    img *= vign[..., None]
    # embers
    for _ in range(40):
        x, y, s = rng.uniform(0, W), rng.uniform(500, H), rng.uniform(1.2, 3.0)
        r = int(s * 4); x1, y1 = int(x) - r, int(y) - r
        if x1 < 0 or y1 < 0 or x1 + 2 * r >= W or y1 + 2 * r >= H: continue
        gy_, gx_ = np.mgrid[y1:y1 + 2 * r, x1:x1 + 2 * r]
        k = np.exp(-((gx_ - x) ** 2 + (gy_ - y) ** 2) / (2 * s * s))
        img[y1:y1 + 2 * r, x1:x1 + 2 * r] += k[..., None] * np.array([1.0, 0.45, 0.12])
    return np.clip(img, 0, 1)

# =============================================================== B shadow play
def tube(center, widths):
    """Polygon around a centreline with per-point half widths."""
    left, right = [], []
    for i, (x, y) in enumerate(center):
        x0, y0 = center[max(i - 1, 0)]; x1, y1 = center[min(i + 1, len(center) - 1)]
        tx, ty = x1 - x0, y1 - y0; L = math.hypot(tx, ty) or 1
        nx, ny = -ty / L, tx / L; w = widths[i]
        left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
    return left + right[::-1]

def bez(p0, p1, p2, p3, n=40):
    out = []
    for k in range(n):
        t = k / (n - 1); u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out

def leather(size, shapes, color, carve):
    """RGBA leather piece: filled shapes, carved holes (alpha 0) but keeping a rim."""
    fill = Image.new("L", size, 0); d = ImageDraw.Draw(fill)
    for s in shapes: d.polygon(s, fill=255)
    fm = np.asarray(fill, np.float32) / 255
    cut = Image.new("L", size, 0); c = ImageDraw.Draw(cut); carve(c)
    cm = np.asarray(cut, np.float32) / 255
    rim = np.asarray(fill.filter(ImageFilter.MinFilter(9)), np.float32) / 255     # keep 4px rim
    a = fm * (1 - cm * rim)
    rgba = np.zeros(size[::-1] + (4,), np.float32); rgba[..., :3] = color; rgba[..., 3] = a
    edge = fm - np.asarray(fill.filter(ImageFilter.MinFilter(5)), np.float32) / 255
    rgba[..., :3] = rgba[..., :3] * (1 - edge[..., None]) + np.array([0.23, 0.09, 0.04]) * edge[..., None]
    return rgba

def direction_b():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - 700) / 1.0, (yy - 380) / 0.85)
    stops = [(0, (1.0, 0.95, 0.82)), (330, (0.95, 0.80, 0.56)), (760, (0.74, 0.50, 0.27)), (1300, (0.30, 0.15, 0.06))]
    scr = np.zeros((H, W, 3), np.float32)
    for (r0, c0), (r1, c1) in zip(stops, stops[1:]):
        k = np.clip((r - r0) / (r1 - r0), 0, 1)[..., None]; m = ((r >= r0) & (r < r1))[..., None]
        scr = np.where(m, np.array(c0) * (1 - k) + np.array(c1) * k, scr)
    scr = np.where((r >= stops[-1][0])[..., None], np.array(stops[-1][1]), scr)
    weave = 1 - 0.035 * ((xx.astype(int) % 3 == 0) | (yy.astype(int) % 3 == 0))
    scr *= weave[..., None]
    size = (W, H)
    # --- Alduin puppet arching over the top
    spine = bez((300, 300), (560, 120), (900, 330), (1180, 210), 60) + bez((1180, 210), (1350, 150), (1480, 190), (1560, 170), 30)[1:]
    wid = [8 + 34 * math.sin(math.pi * min(1, (i / len(spine)) * 1.25)) ** 0.7 for i in range(len(spine))]
    body = tube(spine, wid)
    hx, hy = 1560, 170
    head = [(hx - 30, hy - 40), (hx + 40, hy - 50), (hx + 120, hy - 30), (hx + 170, hy - 8), (hx + 110, hy + 2),
            (hx + 165, hy + 26), (hx + 90, hy + 34), (hx + 20, hy + 44), (hx - 30, hy + 36)]
    horn1 = [(hx + 10, hy - 42), (hx - 40, hy - 120), (hx - 70, hy - 150), (hx - 20, hy - 100), (hx + 40, hy - 48)]
    horn2 = [(hx + 50, hy - 46), (hx + 40, hy - 115), (hx + 20, hy - 140), (hx + 70, hy - 100), (hx + 80, hy - 44)]
    def wing(rx, ry, sgn):
        tips = [(rx + sgn * 120, ry - 190), (rx + sgn * 300, ry - 150), (rx + sgn * 430, ry - 60), (rx + sgn * 480, ry + 40)]
        poly = [(rx, ry)] + [tips[0]]
        for a_, b_ in zip(tips, tips[1:]):
            mx, my = (a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2 + 55
            poly += [(mx, my), b_]
        poly += [(rx + sgn * 200, ry + 40)]
        return poly, tips
    w1, t1 = wing(1120, 215, 1); w2, t2 = wing(1020, 250, -1)
    def carve_dragon(c):
        for i in range(8, len(spine) - 6, 3):                      # roe dots along the body
            x, y = spine[i]; rr = 3 + wid[i] * 0.10
            c.ellipse((x - rr, y - rr, x + rr, y + rr), fill=255)
        for (rx, ry), tips, sgn in (((1120, 215), t1, 1), ((1020, 250), t2, -1)):
            for tx, ty in tips:                                      # membrane lattice between fingers
                for k in range(2, 7):
                    u = k / 8; x, y = rx + (tx - rx) * u, ry + (ty - ry) * u
                    for j in (-1, 1):
                        c.ellipse((x + j * 18 - 6, y + 10 - 6, x + j * 18 + 6, y + 10 + 6), fill=255)
        for k in range(6):                                           # cloud spirals on the head
            a0 = k * 0.9
            c.arc((hx + 50 - 10 - k * 2, hy - 10 - 10 - k * 2, hx + 50 + 10 + k * 2, hy - 10 + 10 + k * 2), a0 * 57, a0 * 57 + 200, fill=255, width=3)
        c.ellipse((hx + 92, hy - 22, hx + 108, hy - 10), fill=255)   # eye hole
    dragon = leather(size, [body, head, horn1, horn2, w1, w2], (0.62, 0.17, 0.11), carve_dragon)
    # wing finger bones as dark lines
    bones = Image.new("L", size, 0); bd = ImageDraw.Draw(bones)
    for (rx, ry), tips in (((1120, 215), t1), ((1020, 250), t2)):
        for tx, ty in tips: bd.line([(rx, ry), (tx, ty)], fill=255, width=6)
    bm = np.asarray(bones, np.float32) / 255 * dragon[..., 3]
    dragon[..., :3] = dragon[..., :3] * (1 - bm[..., None] * 0.7)
    # --- Dragonborn puppet, bottom left
    bx, by = 300, 760
    fig = [(bx - 40, by - 120), (bx + 40, by - 120), (bx + 70, by - 40), (bx + 90, by + 160), (bx + 30, by + 260),
           (bx - 50, by + 260), (bx - 90, by + 160), (bx - 70, by - 40)]
    helm = [(bx - 46, by - 120), (bx - 40, by - 190), (bx, by - 215), (bx + 40, by - 190), (bx + 46, by - 120)]
    hornl = [(bx - 40, by - 180), (bx - 110, by - 230), (bx - 120, by - 280), (bx - 80, by - 230), (bx - 30, by - 200)]
    hornr = [(bx + 40, by - 180), (bx + 110, by - 230), (bx + 120, by - 280), (bx + 80, by - 230), (bx + 30, by - 200)]
    sword = [(bx + 60, by - 30), (bx + 260, by - 330), (bx + 276, by - 318), (bx + 78, by - 18)]
    guard = [(bx + 40, by - 60), (bx + 110, by - 10), (bx + 100, by + 2), (bx + 30, by - 48)]
    def carve_fig(c):
        for k in range(5):
            c.rectangle((bx - 50, by - 20 + k * 40, bx + 50, by - 6 + k * 40), fill=255)
        c.ellipse((bx - 26, by - 170, bx - 6, by - 156), fill=255); c.ellipse((bx + 6, by - 170, bx + 26, by - 156), fill=255)
    figure = leather(size, [fig, helm, hornl, hornr], (0.18, 0.42, 0.28), carve_fig)
    blade = leather(size, [sword, guard], (0.85, 0.62, 0.20), lambda c: None)
    shield_l = leather(size, [[(bx - 150 + 80 * math.cos(a), by + 60 + 80 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]],
                       (0.17, 0.33, 0.52), lambda c: [c.arc((bx - 150 - k * 12, by + 60 - k * 12, bx - 150 + k * 12, by + 60 + k * 12), k * 40, k * 40 + 240, fill=255, width=4) for k in range(1, 6)])
    def stamp(img, layer):
        a = layer[..., 3:4]
        sh = np.roll(np.roll(blur(layer[..., 3], 6), 5, 0), 7, 1)[..., None]
        img = img * (1 - 0.28 * sh)
        return img * (1 - a) + img * layer[..., :3] * 1.15 * a
    img = scr.copy()
    for L_ in (dragon, shield_l, figure, blade): img = stamp(img, L_)
    # rivets
    for (x, y) in [spine[20], spine[45], (1120, 215), (1020, 250), (hx, hy), (bx, by - 110), (bx + 60, by - 30), (bx - 150, by + 60)]:
        d0 = np.hypot(xx - x, yy - y); img = img * (1 - 0.6 * (d0 < 7)[..., None]) + 0.9 * (d0 < 3)[..., None] * np.array([0.9, 0.75, 0.4])
    # rods: from puppets down and outward, never across the menu
    rods = Image.new("L", size, 0); rd = ImageDraw.Draw(rods)
    rd.line([spine[6], (180, 1080)], fill=255, width=5); rd.line([(hx + 40, hy + 30), (1800, 1080)], fill=255, width=5)
    rd.line([(bx, by - 110), (bx - 60, 1080)], fill=255, width=5); rd.line([(bx + 260, by - 330), (640, 1080)], fill=255, width=4)
    rm = blur(np.asarray(rods, np.float32) / 255, 1.2)
    img = img * (1 - rm[..., None] * 0.75)
    # wooden frame
    fr = np.zeros((H, W), np.float32); fr[:40] = 1; fr[-40:] = 1; fr[:, :40] = 1; fr[:, -40:] = 1
    grain = 0.75 + 0.25 * np.sin(yy * 0.35 + fbm(H, W, 2.5, 21) * 3)[..., None]
    img = img * (1 - fr[..., None]) + fr[..., None] * np.array([0.22, 0.12, 0.06]) * grain
    return np.clip(img, 0, 1)

# =============================================================== C trembling ink (SVG)
def direction_c():
    import resvg_py
    field, bone, ink = "#5A1712", "#EDE6D6", "#141413"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
<defs>
 <filter id="wobble" x="-10%" y="-10%" width="120%" height="120%">
  <feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves="2" seed="7" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="9" xChannelSelector="R" yChannelSelector="G"/>
 </filter>
 <filter id="paper"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3"/>
  <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.07 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
</defs>
<rect width="100%" height="100%" fill="{field}"/>
<!-- carrier: a bone-white patch low left, the wolf lives on it -->
<path d="M 130 520 Q 330 400 600 470 Q 860 520 900 760 Q 930 980 700 1040 Q 380 1100 190 980 Q 60 860 90 700 Q 100 590 130 520 Z" fill="{bone}"/>
<path d="M 130 520 Q 330 400 600 470 Q 860 520 900 760 Q 930 980 700 1040 Q 380 1100 190 980 Q 60 860 90 700 Q 100 590 130 520 Z" fill="{bone}" filter="url(#paper)"/>
<!-- second carrier: Masser, top right -->
<path d="M 1560 150 Q 1680 120 1740 220 Q 1790 330 1700 400 Q 1590 460 1500 380 Q 1430 300 1470 220 Q 1500 165 1560 150 Z" fill="{bone}"/>
<g stroke="{ink}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round" fill="none" filter="url(#wobble)">
 <!-- wolf: muzzle raised toward the moon, open jaw -->
 <path d="M 300 980 Q 330 820 420 720 Q 480 650 560 600 Q 640 560 720 500"/>
 <path d="M 720 500 Q 700 540 640 590 Q 700 600 750 640"/>
 <path d="M 750 640 Q 690 650 620 700 Q 560 760 560 840"/>
 <path d="M 470 690 Q 440 600 470 520 Q 500 600 540 620"/>
 <path d="M 520 650 Q 520 560 560 500 Q 570 580 600 600"/>
 <path d="M 560 840 Q 600 900 560 960 Q 600 930 640 990"/>
 <path d="M 380 860 Q 420 900 400 960"/>
 <path d="M 450 830 Q 490 870 470 930"/>
 <!-- the howl: three breath lines toward Masser -->
 <path d="M 760 470 Q 780 300 1000 230" stroke-width="10"/>
 <path d="M 790 500 Q 840 330 1120 300" stroke-width="8"/>
 <path d="M 740 440 Q 740 260 900 170" stroke-width="7"/>
 <!-- Masser craters -->
 <path d="M 1540 260 Q 1580 230 1620 260 Q 1640 300 1600 320 Q 1550 320 1540 260 Z"/>
 <path d="M 1660 330 Q 1690 320 1700 350" />
</g>
<circle cx="612" cy="575" r="11" fill="{ink}"/>
<g fill="{ink}"><circle cx="1290" cy="240" r="9"/><circle cx="1370" cy="170" r="7"/><circle cx="1240" cy="140" r="6"/></g>
<g stroke="{ink}" stroke-width="5" stroke-linecap="round" fill="none" opacity="0.8"><path d="M 1290 240 L 1370 170 L 1240 140"/></g>
</svg>"""
    open(os.path.join(OUT, "C_encre.svg"), "w", encoding="utf-8").write(svg)
    png = bytes(resvg_py.svg_to_bytes(svg_string=svg))
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), np.float32) / 255

import sys as _s
ONLY = _s.argv[2] if len(_s.argv) > 2 else "ABC"
for name, fn in [x for x in (("A_pierre_runique", direction_a), ("B_theatre_ombres", direction_b), ("C_encre_tremblee", direction_c)) if x[0][0] in ONLY]:
    img = fn(); save(img, name + ".png"); save(menu_mock(img), name + "_menu.png"); print("ok", name)

thumbs = [Image.open(os.path.join(OUT, n + "_menu.png")).resize((960, 540), Image.LANCZOS) for n in ("A_pierre_runique", "B_theatre_ombres", "C_encre_tremblee")]
sheet = Image.new("RGB", (960, 1620)); [sheet.paste(t, (0, 540 * i)) for i, t in enumerate(thumbs)]
sheet.save(os.path.join(OUT, "trois_directions.png")); print("sheet ok")
