"""Animate every scene of "What if the dinosaur asteroid hit Earth today?" over its Cycles plates (2D camera moves, cuts,
plasma glow, impact flash, tsunami rings, ejecta streaks, embers, dust haze, to-scale cards). Plates come from dino_plate.py.
python3 dino_anim.py <scene> [still_times...]  ->  dino/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/dino'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, TEAL, GREY, ORANGE, GREEN = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 95, 80), (90, 220, 210), (200, 210, 220), (255, 170, 60), (110, 230, 120)

def wt(word, line=None, end=False):
    """local scene time (s) when `word` is spoken in this scene's line"""
    ln = E.shown(CFG['lines'][idx if line is None else line]); words = ln.split()
    clip = D - E.lead(idx) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return XF + E.lead(idx) + tt[k][1 if end else 0]
    raise KeyError(word)

def pts(name):
    d = {}
    for ln in open(f'{ROOT}/plates/{name}.txt'):
        k, x, y = ln.split(); d[k] = (float(x), float(y))
    return d
EP = pts('earth')     # yuc, center, top, right (0..1 of the frame)
ECX, ECY = EP['center'][0] * W, EP['center'][1] * H; ER = (EP['right'][0] - EP['center'][0]) * W
YX, YY_ = EP['yuc'][0] * W, EP['yuc'][1] * H

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
PL = {}
GRADE = {'entry': (1.1, 1.05), 'earth': (1.05, 1.05), 'rock': (1.0, 1.15), 'crater': (1.0, 1.1), 'sea': (1.1, 1.0),
         'fire': (1.0, 1.0), 'winter': (1.1, .95), 'dart': (1.0, 1.15)}
def plate(name):
    """load, upscale, grade into one palette: deep teal/navy shadows, warm highlights, vignette"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32) / 255; g, k = GRADE.get(name, (1.1, 1.0))
        im = np.clip(im ** g * k, 0, 1)
        if name == 'crater': im = (1 - np.exp(-im * 2.2)) * np.float32([.35, .62, 1.0])
        lum = im.mean(2, keepdims=True)
        im = im * 255 * .95 + (1 - lum) * np.float32([20, 10, 0]) * .9 + lum * lum * np.float32([0, 6, 14])
        im = im * VIGM; PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=None, rot=0.0, im=None):
    c1 = c1 or c0; im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def kbpt(u, z0, z1, c0, c1, p):
    """where plate point p (0..1) lands on screen for the same kb() move"""
    t = ease(u); z = z0 + (z1 - z0) * t; cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    return W / 2 + (p[0] * W - cx) * z, H / 2 + (p[1] * H - cy) * z, z

def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=3.0):
    a = amp * math.exp(-max(t, 0) * decay)
    return img if a < .5 else shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def whip(img, t, dur=.12, vertical=False):
    if t >= dur or t < 0: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)
def flash(img, t, k=220, decay=7, col=(1, 1, 1)): return img + np.float32(col) * k * math.exp(-max(t, 0) * decay)
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img
def dim(img, k): return img * np.float32(k)
def tint(img, bgr, k): return img * (1 - k) + np.float32(bgr) * img.mean(2, keepdims=True) / 128 * k

def sk(img, fn):
    a = np.clip(img, 0, 255).astype(np.uint8); bgra = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    s = skia.Surface(W, H); c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0)
    fn(c); return s.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def font(sz): return skia.Font(E.TF, sz)
def text(c, s, x, y, sz, col=WHITE, a=1.0, center=True):
    f = font(sz); w = f.measureText(s) if center else 0
    c.drawString(s, x - w / 2, y, f, E.P(E.C(0, 0, 0, 200 * a), 'stroke', max(6, sz // 8)))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*col, 255 * a)))
def glowdot(img, x, y, r, bgr, k=1.0):
    q = 4 if r > 12 else 1; lay = np.zeros((H // q, W // q, 3), np.float32)
    cv2.circle(lay, (int(x / q), int(y / q)), max(1, int(r / q)), bgr, -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), (r * .8 + 1) / q)
    if q > 1: lay = cv2.resize(lay, (W, H), interpolation=cv2.INTER_LINEAR)
    return img + lay * k

# ---------------------------------------------------------------- particles
SP = np.random.default_rng(3).random((220, 4))
def embers(img, T, k=1.0, rise=1.0):
    lay = np.zeros_like(img)
    for x, y, s, b in SP:
        px = int((x * W + math.sin(T * 1.3 + y * 9) * 30) % W); py = int((y * H - T * (60 + 160 * s) * rise) % H)
        v = (90 + 160 * b) * k; cv2.circle(lay, (px, py), 1 + int(s * 3), (v * .25, v * .6, v), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.3) * 1.4
def ashfall(img, T, k=1.0):
    lay = np.zeros_like(img)
    for x, y, s, b in SP:
        px = int((x * W + math.sin(T * .6 + y * 7) * 25) % W); py = int((y * H + T * (25 + 60 * s)) % H)
        v = (50 + 90 * b) * k; cv2.circle(lay, (px, py), 1 + int(s * 2.5), (v * .8, v * .85, v * .9), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.0)
def stars_drift(img, T, k=.6):
    lay = np.zeros_like(img)
    for x, y, s, b in SP[:120]:
        px = int((x * W - T * 8 * s) % W); py = int(y * H); v = (40 + 120 * b) * k * (.7 + .3 * math.sin(T * 3 + x * 20))
        cv2.circle(lay, (px, py), 1, (v, v, v), -1, cv2.LINE_AA)
    return img + lay
def streaks(img, T, k=1.0, ang=-.55, speed=1.0, col=(80, 170, 255), n=40):
    """falling glowing debris / speed lines (BGR col), direction ang (radians from vertical)"""
    lay = np.zeros_like(img); dx, dy = math.sin(ang), math.cos(ang)
    for x, y, s, b in SP[:n]:
        L = 60 + 220 * s; ph = (y + T * (.5 + s) * speed) % 1.3 - .15
        px, py = x * W * 1.4 - .2 * W + dx * ph * H, ph * H
        cv2.line(lay, (int(px), int(py)), (int(px - dx * L), int(py - dy * L)), tuple(v * (.5 + .5 * b) * k for v in col), 2 + int(3 * s), cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 2.0) * 1.8 + lay * .6

# ---------------------------------------------------------------- shots
def entry(T, u, z0=1.1, z1=1.3, c0=(.42, .45), c1=(.4, .42), sh=0.0):
    img = kb('entry', u, z0, z1, c0, c1, rot=.8 * math.sin(T * 1.7))
    rp = kbpt(u, z0, z1, c0, c1, pts('entry')['rock'])
    img = glowdot(img, rp[0], rp[1], 40 * rp[2], (40, 120, 255), .45 + .15 * math.sin(T * 23))     # flickering plasma
    img = streaks(img, T, .7, ang=.75, speed=1.6, col=(60, 150, 255), n=26)
    return stars_drift(img, T, .5)
def hook_frame(T, u=None): return shake(entry(T, (T / 2.6) if u is None else u, 1.15, 1.42), T + .5, 7, 1.0)
def earth(T, u, z0=1.0, z1=1.1, c0=(.5, .5), c1=None, im=None):
    c1 = c1 or c0; img = kb('earth', u, z0, z1, c0, c1, im=im); return stars_drift(img, T, .4)
def on_earth(u, z0, z1, c0, c1=None):
    c1 = c1 or c0; return kbpt(u, z0, z1, c0, c1, EP['yuc'])
def rock(T, u, z0=1.05, z1=1.2, c0=(.5, .5), c1=None): return stars_drift(kb('rock', u, z0, z1, c0, c1 or c0, rot=6 * u), T, .5)
def crater(T, u, z0=1.05, z1=1.2, c0=(.5, .5), c1=None):
    img = kb('crater', u, z0, z1, c0, c1 or c0); return embers(img, T, .8, .6)
def fire(T, u, z0=1.05, z1=1.15, c0=(.5, .5), c1=None):
    img = kb('fire', u, z0, z1, c0, c1 or c0); img = img * np.float32(1 + .08 * math.sin(T * 9) + .05 * math.sin(T * 23))
    hz = kbpt(u, z0, z1, c0, c1 or c0, pts('fire')['horizon'])
    lay = np.zeros_like(img); rr = np.random.default_rng(11)
    for k in range(70):       # flames along the tree line
        x = rr.uniform(.36, 1.05) * W; y = hz[1] + rr.uniform(-50, 30); f = .6 + .4 * math.sin(T * (7 + k % 5) + k)
        hgt = rr.uniform(60, 190) * f; w_ = rr.uniform(10, 26)
        cv2.ellipse(lay, (int(x), int(y - hgt / 2)), (int(w_), int(hgt / 2)), 0, 0, 360, (15, 70 + 50 * f, 230), -1, cv2.LINE_AA)
    img = img + cv2.GaussianBlur(lay, (0, 0), 14) * .9 + cv2.GaussianBlur(lay, (0, 0), 50) * .9
    return embers(img, T, 1.2, 1.3)
def winter(T, u, z0=1.05, z1=1.15, c0=(.5, .5), c1=None):
    z0, z1 = z0 * 1.35, z1 * 1.35; c0 = (c0[0] + .16, c0[1] - .1); c1 = c0 if c1 is None else (c1[0] + .16, c1[1] - .1)
    return ashfall(kb('winter', u, z0, z1, c0, c1), T, .9)
def dart(T, u, z0=1.05, z1=1.25, c0=(.5, .5), c1=None): return stars_drift(kb('dart', u, z0, z1, c0, c1 or c0), T, .5)
def sea(T, u, z0=1.05, z1=1.1, c0=(.5, .5), c1=None): return kb('sea', u, z0, z1, c0, c1 or c0)

def impact_flash(img, x, y, t, z=1.0, big=1.0):
    """white-hot flash + expanding orange shock ring at the impact point"""
    r = (30 + 520 * eout(t / 1.6)) * z * big; a = math.exp(-t * 1.6)
    img = glowdot(img, x, y, (60 + 140 * eout(t / .4)) * z * big, (210, 240, 255), 2.2 * a)
    img = glowdot(img, x, y, 70 * z * big, (40, 120, 255), .9 * (1 - a) + .2)
    lay = np.zeros_like(img); cv2.circle(lay, (int(x), int(y)), int(r), (60, 160, 255), max(2, int(14 * z * a)), cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 6) * 2.0 * a + lay * a

def disk_mask(cx, cy, r):
    m = np.zeros((H, W), np.float32); cv2.circle(m, (int(cx), int(cy)), int(r), 1.0, -1, cv2.LINE_AA); return m[..., None]

def rings(img, x, y, t, cx, cy, r, z=1.0):
    """tsunami: expanding rings from the impact, clipped to the globe's disk"""
    lay = np.zeros_like(img)
    for k in range(5):
        rr = ((t * .55 + k * .2) % 1.0) * 1.9 * r; a = 1 - (rr / (1.9 * r))
        cv2.ellipse(lay, (int(x), int(y)), (int(rr), int(rr * .82)), 0, 0, 360, (255 * a, 220 * a, 120 * a), max(2, int(7 * z)), cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 3) * 1.6 * disk_mask(cx, cy, r) + lay * .5 * disk_mask(cx, cy, r)

def haze(img, cx, cy, r, k, col=(60, 95, 140)):
    """dust/soot shell over the globe (BGR brownish)"""
    m = disk_mask(cx, cy, r * 1.06); sh = cv2.GaussianBlur(m, (0, 0), r * .05)[..., None] if m.ndim == 2 else cv2.GaussianBlur(m[..., 0], (0, 0), r * .05)[..., None]
    return img * (1 - sh * k * .75) + np.float32(col) * sh * k * .75

def sauropod(c, x, y, s, a=1.0, col=(210, 215, 225)):
    """generic long-necked dinosaur silhouette (not any specific character)"""
    p = E.P(E.C(*col, 255 * a)); pth = skia.Path()
    pth.moveTo(x - 60 * s, y); pth.cubicTo(x - 50 * s, y - 42 * s, x + 30 * s, y - 46 * s, x + 44 * s, y - 14 * s)   # back
    pth.cubicTo(x + 62 * s, y - 40 * s, x + 70 * s, y - 86 * s, x + 86 * s, y - 92 * s)                           # neck up
    pth.lineTo(x + 100 * s, y - 88 * s); pth.lineTo(x + 90 * s, y - 80 * s)
    pth.cubicTo(x + 80 * s, y - 70 * s, x + 66 * s, y - 20 * s, x + 50 * s, y + 4 * s)
    pth.lineTo(x - 60 * s, y + 6 * s); pth.cubicTo(x - 90 * s, y + 4 * s, x - 112 * s, y - 2 * s, x - 128 * s, y + 10 * s)  # tail
    pth.cubicTo(x - 104 * s, y - 10 * s, x - 84 * s, y - 14 * s, x - 60 * s, y); pth.close(); c.drawPath(pth, p)
    for dx in (-44, -24, 22, 38): c.drawRoundRect(skia.Rect.MakeXYWH(x + dx * s - 8 * s, y - 4 * s, 16 * s, 40 * s), 5 * s, 5 * s, p)

# ---------------------------------------------------------------- cards
def everest_card(T, u):
    """to scale: Everest 8.85 km tall vs a ~10 km rock (6 miles)"""
    img = dim(blur(rock(T, u, 1.2, 1.25), 18), .18); km = 62.0; base = H * .66
    a1, a2 = eout(clamp(u * 3)), eout(clamp(u * 3 - .5))
    rk = plate('rock'); m0 = (cv2.GaussianBlur(rk.mean(2), (0, 0), 3) > 18).astype(np.uint8)
    n_, lab, st, _ = cv2.connectedComponentsWithStats(m0); k_ = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    bx_, by_, bw_, bh_ = st[k_, :4]; crop = rk[by_:by_ + bh_, bx_:bx_ + bw_]; msk = (lab[by_:by_ + bh_, bx_:bx_ + bw_] == k_).astype(np.float32)
    sc_ = 10 * km / bw_; crop = cv2.resize(crop, None, fx=sc_, fy=sc_); msk = cv2.GaussianBlur(cv2.resize(msk, (crop.shape[1], crop.shape[0])), (0, 0), 1.5)
    sh_, sw_ = msk.shape; x0, y0 = int(W * .69 - sw_ / 2), int(base - sh_ + 20 * (1 - a2) - 6)
    if x0 + sw_ > W: x0 = W - sw_
    sz = None
    reg = img[y0:y0 + sh_, x0:x0 + sw_]; img[y0:y0 + sh_, x0:x0 + sw_] = reg * (1 - msk[..., None] * a2) + crop * 1.3 * msk[..., None] * a2
    def f(c):
        pth = skia.Path(); bx = W * .3; pk = base - 8.85 * km * a1
        pth.moveTo(bx - 260, base); pth.lineTo(bx - 120, base - 4.5 * km * a1); pth.lineTo(bx - 60, base - 6.2 * km * a1); pth.lineTo(bx, pk)
        pth.lineTo(bx + 70, base - 6.8 * km * a1); pth.lineTo(bx + 150, base - 5 * km * a1); pth.lineTo(bx + 260, base); pth.close()
        c.drawPath(pth, E.P(E.C(120, 130, 145, 255 * a1)))
        cap = skia.Path(); cap.moveTo(bx - 60, base - 6.2 * km * a1); cap.lineTo(bx, pk); cap.lineTo(bx + 70, base - 6.8 * km * a1); cap.lineTo(bx + 20, base - 7.2 * km * a1); cap.close()
        c.drawPath(cap, E.P(E.C(235, 240, 248, 255 * a1)))
        c.drawLine(40, base, W - 40, base, E.P(E.C(*GREY, 200), 'stroke', 4))
        text(c, 'EVEREST 8.8 KM', bx, base + 70, 44, WHITE, a1); text(c, 'THE ROCK ~10 KM', W * .69, base + 70, 44, YEL, a2)
        text(c, 'SAME SCALE · ILLUSTRATION', W / 2, base + 130, 34, GREY, a2)
    return sk(img, f)

def speed_card(T, u):
    img = dim(blur(entry(T, u, 1.3, 1.35), 12), .4); g = eout(clamp(u * 2.2 - .2)); x0 = W * .08; full = W * .84
    def f(c):
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, H * .38, max(14, full / 80 * eout(clamp(u * 3))), 60), 20, 20, E.P(E.C(*TEAL, 245)))
        text(c, 'JET AIRLINER  ~560 MPH', x0, H * .37, 46, TEAL, 1, center=False)
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, H * .47, full * g, 60), 30, 30, E.P(E.C(*ORANGE, 245)))
        text(c, 'THE ROCK  ~45,000 MPH', x0, H * .46, 46, ORANGE, 1, center=False)
        text(c, '≈ 80×', W / 2, H * .58, 110, YEL, clamp(u * 3 - 1.2))
    return sk(img, f)

def angle_shot(T, u):
    z0, z1, c0 = 1.5, 1.9, (EP['yuc'][0], EP['yuc'][1])
    img = earth(T, u, z0, z1, c0); x, y, z = on_earth(u, z0, z1, c0)
    k = eout(clamp(u * 1.6)); sx, sy = x - 620 * math.cos(math.radians(60)) * (1 - k * .98), y - 620 * math.sin(math.radians(60)) * (1 - k * .98)
    img = streaks(img, T, .3, ang=.52, speed=1.0, col=(60, 140, 255), n=12)
    def f(c):
        c.drawLine(x - 620 * math.cos(math.radians(60)), y - 620 * math.sin(math.radians(60)), sx, sy, E.P(E.C(255, 150, 60, 230), 'stroke', 14, blur=6))
        c.drawCircle(sx, sy, 16, E.P(E.C(255, 220, 160, 255), blur=4))
        c.drawLine(x - 280, y, x + 120, y, E.P(E.C(*WHITE, 160), 'stroke', 4))
        arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(x - 160, y - 160, 320, 320), 180, 60 * clamp(u * 2 - .3)); c.drawPath(arc, E.P(E.C(*YEL, 240), 'stroke', 7))
        text(c, '~60°', x - 210, y - 60, 60, YEL, clamp(u * 2 - .5))
    return sk(img, f)

def blast_shot(T, t, u):
    z0, z1, c0 = 1.5, 1.3, (EP['yuc'][0], EP['yuc'][1])
    img = earth(T, u, z0, z1, c0); x, y, z = on_earth(u, z0, z1, c0)
    return shake(impact_flash(img, x, y, t, z, 1.2), t, 26, 2.5)

def crater_measure(T, u):
    img = crater(T, u, 1.0, 1.08); p = pts('crater'); l, r, ce = p['rimL'], p['rimR'], p['center']; a = eout(clamp(u * 3))
    def f(c):
        y = l[1] * H - 40; c.drawLine(l[0] * W, y, l[0] * W + (r[0] - l[0]) * W * a, y, E.P(E.C(*YEL, 240), 'stroke', 7))
        for xx in (l[0] * W, r[0] * W): c.drawLine(xx, y - 22, xx, y + 22, E.P(E.C(*YEL, 240 * a), 'stroke', 7))
        c.drawLine(ce[0] * W, l[1] * H, ce[0] * W, l[1] * H + (ce[1] - l[1]) * H * a, E.P(E.C(*ORANGE, 240), 'stroke', 7))
    return sk(img, f)

def tsunami_card(T, u):
    """to-scale cross-section: ~1.5 km wave vs Burj Khalifa (828 m) and Empire State (443 m)"""
    img = dim(sea(T, u, 1.15, 1.2, (.5, .55)), .7); base = H * .7; m = 640 / 1500   # px per meter: 1.5 km = 640 px
    g = eout(clamp(u * 1.8))
    def f(c):
        wv = skia.Path(); x0 = W * .42; h = 1500 * m * g
        wv.moveTo(-10, base); wv.lineTo(-10, base - h * .55); wv.cubicTo(x0 * .5, base - h * .9, x0 * .8, base - h * 1.02, x0 + 40, base - h)
        wv.cubicTo(x0 + 140, base - h * .98, x0 + 190, base - h * .8, x0 + 150, base - h * .62)
        wv.cubicTo(x0 + 120, base - h * .7, x0 + 90, base - h * .66, x0 + 100, base - h * .5)
        wv.cubicTo(x0 + 120, base - h * .3, x0 + 200, base - h * .1, x0 + 300, base); wv.close()
        c.drawPath(wv, E.P(shader=skia.GradientShader.MakeLinear([(0, base - h), (0, base)], [E.C(70, 190, 200, 245), E.C(5, 40, 60, 250)])))
        c.drawPath(wv, E.P(E.C(235, 250, 255, 220), 'stroke', 6))
        for k_ in range(26):     # spray off the crest
            sx = x0 - 60 + (k_ * 37) % 260 + 20 * math.sin(T * 3 + k_); sy = base - h - 10 - ((k_ * 53 + T * 140) % 90)
            c.drawCircle(sx, sy, 3 + k_ % 4, E.P(E.C(240, 250, 255, 170 * g)))
        bx = W * .78; bh = 828 * m   # Burj Khalifa silhouette
        bj = skia.Path(); bj.moveTo(bx - 34, base); bj.lineTo(bx - 22, base - bh * .55); bj.lineTo(bx - 12, base - bh * .8); bj.lineTo(bx - 3, base - bh * .93)
        bj.lineTo(bx, base - bh); bj.lineTo(bx + 3, base - bh * .93); bj.lineTo(bx + 12, base - bh * .8); bj.lineTo(bx + 22, base - bh * .55); bj.lineTo(bx + 34, base); bj.close()
        c.drawPath(bj, E.P(E.C(210, 220, 235, 255)))
        ex = W * .92; eh = 443 * m
        c.drawRect(skia.Rect.MakeXYWH(ex - 22, base - eh * .85, 44, eh * .85), E.P(E.C(190, 195, 210, 255)))
        c.drawRect(skia.Rect.MakeXYWH(ex - 4, base - eh, 8, eh * .15), E.P(E.C(190, 195, 210, 255)))
        c.drawLine(0, base, W, base, E.P(E.C(*GREY, 200), 'stroke', 4))
        text(c, 'BURJ KHALIFA', bx - 40, base + 56, 38, WHITE); text(c, '828 M', bx - 40, base + 98, 38, GREY)
        text(c, 'EMPIRE STATE', ex - 60, base + 150, 34, WHITE); text(c, '443 M', ex - 20, base + 190, 34, GREY)
        text(c, '~1.5 KM (0.9 MI)', x0 + 30, base - h - 120, 58, YEL, g)
        text(c, 'TO SCALE · SIMULATION', W / 2, base + 250, 34, GREY)
    return sk(img, f)

def gauge(c, x, y, r, frac, col, a=1.0, label=''):
    c.drawCircle(x, y, r, E.P(E.C(255, 255, 255, 60 * a), 'stroke', 26))
    arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), -90, 360 * frac); c.drawPath(arc, E.P(E.C(*col, 250 * a), 'stroke', 26))
    text(c, label, x, y + 30, 96, col, a)

def thermo_card(T, u):
    img = dim(blur(winter(T, u, 1.15, 1.2), 10), .45); g = eout(clamp(u * 2)); x0 = W * .1; s = W * .8 / 20
    def f(c):
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, H * .38, 11 * s * g, 64), 32, 32, E.P(E.C(*BLUE, 245)))
        text(c, 'LAST ICE AGE  ~11°F COLDER', x0, H * .37, 44, BLUE, 1, center=False)
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, H * .47, 14 * s * g, 64), 32, 32, E.P(E.C(*ORANGE, 245)))
        c.drawRoundRect(skia.Rect.MakeXYWH(x0 + 14 * s * g, H * .47, 6 * s * g, 64), 32, 32, E.P(E.C(*ORANGE, 110)))
        text(c, 'AFTER THE IMPACT  ~14–20°F', x0, H * .46, 44, ORANGE, 1, center=False)
        text(c, 'CLIMATE MODEL (TOHOKU UNIV. 2017)', W / 2, H * .56, 32, GREY, clamp(u * 3 - 1))
    return sk(img, f)

def species_card(T, u):
    img = dim(blur(winter(T, u, 1.2, 1.25), 12), .35)
    def f(c):
        for k in range(20):
            col_, row = k % 4, k // 4; a = eout(clamp(u * 3 - k * .04)); x = W * (.2 + .2 * col_); y = H * (.3 + .075 * row)
            gone = k not in (2, 7, 13, 18, 16)
            sauropod(c, x, y, .8, a * (.35 if gone and u > .45 else 1), (200, 205, 215) if not gone else (230, 120, 110))
            if gone and u > .45:
                ka = eout(clamp((u - .45) * 4 - k * .02))
                c.drawLine(x - 40, y - 50, x - 40 + 80 * ka, y + 20 * ka - 50 + 70 * ka, E.P(E.C(*RED, 240), 'stroke', 8))
        text(c, '~3 IN 4 SPECIES GONE', W / 2, H * .72, 62, YEL, clamp(u * 3 - 1.2))
    return sk(img, f)

def neo_shot(T, u):
    z0, z1 = 1.0, 1.04; img = earth(T, u, z0, z1, (.5, .5)); cx, cy, z = kbpt(u, z0, z1, (.5, .5), (.5, .5), EP['center'])
    def f(c):
        rng = np.random.default_rng(5)
        for k in range(9):
            rx, ry, rot, ph = ER * z * 1.12 + 26 * k, ER * z * .42 + 14 * k, rng.uniform(-30, 30), rng.uniform(0, 6.28)
            c.save(); c.translate(cx, cy); c.rotate(rot)
            c.drawOval(skia.Rect.MakeXYWH(-rx, -ry, 2 * rx, 2 * ry), E.P(E.C(130, 200, 255, 70), 'stroke', 3))
            a_ = ph + T * (.6 - k * .04); c.drawCircle(rx * math.cos(a_), ry * math.sin(a_), 9, E.P(E.C(*(GREEN if k != 8 else ORANGE), 255), blur=2))
            c.restore()
        gauge(c, W / 2, H * .87, 105, .9 * eout(clamp(u * 2)), GREEN, clamp(u * 3), '90%+')
    return sk(img, f)

def soot_globe(T, u, frac_a):
    z0, z1 = 1.0, 1.12; img = earth(T, u, z0, z1, (.5, .5)); cx, cy, z = kbpt(u, z0, z1, (.5, .5), (.5, .5), EP['center'])
    img = dim(img, .55); a = eout(clamp(u * 2.5))
    def f(c):
        c.drawCircle(W / 2, H * .3, 150, E.P(E.C(255, 255, 255, 50 * a), 'stroke', 30))
        arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(W / 2 - 150, H * .3 - 150, 300, 300), -90, 360 * .13 * a); c.drawPath(arc, E.P(E.C(*ORANGE, 250), 'stroke', 30))
        text(c, '13%', W / 2, H * .3 + 34, 100, ORANGE, a)
        text(c, 'OF THE SURFACE: ROCK RICH IN', W / 2, H * .43, 38, WHITE, clamp(u * 3 - .6))
        text(c, 'OIL-LIKE ORGANIC MATTER', W / 2, H * .46, 38, WHITE, clamp(u * 3 - .6))
    return sk(img, f)

# ---------------------------------------------------------------- scenes (local time t, global time T)
def cut(t, marks, shots):
    k = sum(1 for m in marks if t >= m); t0 = ([0.0] + list(marks))[k]; t1 = (list(marks) + [D + PAD])[k] if k < len(marks) else D + PAD
    img = shots[k](t - t0, max(t1 - t0, .5))
    return whip(img, t - t0) if k > 0 else img
YC = (EP['yuc'][0], EP['yuc'][1])

def S0(t, T):
    c = wt('dinosaurs') - .1
    if t < c: return hook_frame(T, t / 2.6)
    return whip(shake(entry(T, (t - c) / 1.5, 2.0, 2.2, (pts('entry')['rock'][0], pts('entry')['rock'][1])), t - c, 10, 3), t - c)
def S1(t, T): return cut(t, [wt('today') - .15], [lambda u, d: earth(T, u / d, 1.0, 1.15),
                                                  lambda u, d: earth(T, u / d, 1.6, 1.8, YC)])
def S2(t, T): return cut(t, [wt('Everest') - .35], [lambda u, d: rock(T, u / d, 1.0, 1.15), lambda u, d: everest_card(T, u / d)])
def S3(t, T): return cut(t, [wt('eighty') - .3], [lambda u, d: entry(T, u / d, 1.25, 1.45, (.45, .45), (.4, .4)), lambda u, d: speed_card(T, u / d)])
def S4(t, T): return cut(t, [wt('worst') - .3], [lambda u, d: entry(T, u / d, 1.6, 1.9, pts('entry')['rock'], pts('entry')['rock']),
                                                  lambda u, d: angle_shot(T, u / d)])
def S5(t, T):
    c = .15
    return blast_shot(T, max(t - c, 0), t / (D + PAD)) if t >= c else angle_shot(T, 1.0)
def S6(t, T): return cut(t, [wt('sixty') - .2], [lambda u, d: shake(crater(T, u / d, 1.35, 1.2, (.5, .55)), u, 14, 2),
                                                  lambda u, d: crater_measure(T, u / d)])
def S7(t, T): return cut(t, [wt('tsunami') - .2], [lambda u, d: rings(earth(T, u / d, 1.7, 1.9, YC), *on_earth(u / d, 1.7, 1.9, YC)[:2], u * .6,
                                                                       *kbpt(u / d, 1.7, 1.9, YC, YC, EP['center'])[:2], ER * 1.8),
                                                    lambda u, d: tsunami_card(T, u / d)])
def S8(t, T):
    z0, z1 = 1.0, 1.08; u = t / (D + PAD); img = earth(T, u, z0, z1); x, y, z = on_earth(u, z0, z1, (.5, .5))
    cx, cy, _ = kbpt(u, z0, z1, (.5, .5), (.5, .5), EP['center']); return rings(img, x, y, t * .7, cx, cy, ER * z)
def S9(t, T): return cut(t, [wt('rains') - .2], [
    lambda u, d: streaks(earth(T, u / d, 1.2, 1.35, YC), T, 1.0, ang=math.pi, speed=.8, col=(60, 150, 255), n=50),
    lambda u, d: streaks(fire(T, u / d, 1.2, 1.1), T, 1.2, ang=.35, speed=1.4, col=(70, 170, 255), n=60)])
def S10(t, T): return cut(t, [wt('forests') - .2], [lambda u, d: streaks(tint(sea(T, u / d, 1.1, 1.2), (40, 90, 255), .5), T, 1.0, .3, 1.3, (70, 160, 255), 50),
                                                     lambda u, d: fire(T, u / d, 1.05, 1.2, (.5, .55), (.5, .5))])
def S11(t, T):
    u = t / (D + PAD); img = earth(T, u, .95, 1.05); cx, cy, z = kbpt(u, .95, 1.05, (.5, .5), (.5, .5), EP['center'])
    img = haze(img, cx, cy, ER * z, eout(clamp(u * 1.5)) * .55, (40, 80, 150))
    img = img * np.float32([.85, .95, 1.15])
    def f(c):
        for k in range(7):    # heat arrows bouncing back down from the dust layer
            ang = math.radians(-150 + k * 20); r0, r1 = ER * z * 1.2, ER * z * 1.04
            ph = (T * .8 + k * .13) % 1
            c.drawCircle(cx + math.cos(ang) * (r0 + (r1 - r0) * ph), cy + math.sin(ang) * (r0 + (r1 - r0) * ph), 9, E.P(E.C(*ORANGE, 230 * (1 - ph)), blur=3))
        c.drawArc(skia.Rect.MakeXYWH(cx - ER * z * 1.22, cy - ER * z * 1.22, ER * z * 2.44, ER * z * 2.44), 200, 140, False, E.P(E.C(170, 130, 90, 200), 'stroke', 18, blur=4))
    return sk(img, f)
def S12(t, T): return cut(t, [wt('years') - .4], [lambda u, d: (lambda im: haze(dim(im, 1 - .6 * u / d), ECX, ECY, ER * 1.05, .9, (40, 70, 110)))(earth(T, u / d, 1.05, 1.0)),
                                                  lambda u, d: winter(T, u / d, 1.15, 1.05)])
def S13(t, T): return cut(t, [wt('More') - .3], [lambda u, d: winter(T, u / d, 1.05, 1.2, (.5, .55)), lambda u, d: thermo_card(T, u / d)])
def S14(t, T): return species_card(T, t / (D + PAD))
def S15(t, T): return cut(t, [wt('ninety') - .3], [lambda u, d: earth(T, u / d, 1.2, .95), lambda u, d: neo_shot(T, u / d)])
def S16(t, T): return earth(T, t / (D + PAD), 1.0, 1.08)
def S17(t, T):
    c = wt('orbit') - .25
    if t < c: return dart(T, t / c, 1.0, 1.35, (.5, .5), (.5, .42))
    rp = pts('dart')['rock']; u = (t - c) / (D + PAD - c); img = kb('dart', 1.0, 2.6, 2.7, rp, rp)
    img = impact_flash(stars_drift(img, T, .5), W / 2, H / 2, t - c, 1.0, .7); return shake(img, t - c, 14, 3)
def S18(t, T): return cut(t, [wt('dinosaurs') - .2], [lambda u, d: dim(tint(entry(T, u / d, 1.5, 1.6), (90, 90, 230), .25), .9),
                                                      lambda u, d: dim(earth(T, u / d, 1.8, 2.0, YC), .9)])
def S19(t, T): return cut(t, [wt('thirteen') - .3], [lambda u, d: earth(T, u / d, 1.3, 1.15, YC), lambda u, d: soot_globe(T, u / d, 0)])
def S20(t, T):
    c = (D + PAD) - .9
    if t < c: return earth(T, t / c, 1.0, 1.45, (.5, .5), YC)
    return whip(hook_frame(T, (t - c) / 2.6), t - c, vertical=True)   # loop back to the first frame

# ---------------------------------------------------------------- overlays
def overlays():
    o = []; L = lambda text, pos, col=WHITE, frm=.1, **kw: {'type': 'label', 'text': text, 'pos': pos, 'color': col, 'from': frm, **kw}
    B = lambda v, u, pos, frm: {'type': 'badge', 'value': v, 'unit': u, 'pos': pos, 'from': frm}
    DS = lambda s, frm=.1: {'type': 'datestamp', 'text': s, 'y': .2, 'from': frm}
    if idx == 0: o += [{'type': 'hook', 'text': 'IT WIPED OUT|THE DINOSAURS', 'y': .11}, L('ILLUSTRATION', [.5, .72], GREY, .1)]
    if idx == 1: o += [L('TODAY?', [.5, .3], YEL, wt('today') - .1)]
    if idx == 2: o += [B('~6', 'MILES WIDE', [.5, .26], wt('six') - .1)]
    if idx == 3: o += [B('45,000', 'MPH', [.5, .26], wt('forty-five') - .1)]
    if idx == 4: o += [DS('CHICXULUB · YUCATÁN, MEXICO', .2), L('WORST POSSIBLE ANGLE', [.5, .3], RED, wt('worst') - .1)]
    if idx == 5: o += [L('BILLIONS OF', [.5, .26], YEL, wt('billions') - .1), L('ATOMIC BOMBS', [.5, .31], WHITE, wt('atomic') - .1)]
    if idx == 6: o += [B('19', 'MILES DEEP', [.5, .25], wt('nineteen') - .1), B('60', 'MILES WIDE', [.5, .33], wt('sixty') - .1),
                       L('3+ EVERESTS DEEP', [.5, .7], GREY, wt('deep', end=True))]
    if idx == 7: o += [B('10', 'MINUTES', [.5, .25], .2, ) | {'to': wt('tsunami') - .3}, L('UP TO 30,000× THE 2004 TSUNAMI\'S ENERGY', [.5, .82], WHITE, wt('rolls'), size=.6)]
    if idx == 8: o += [B('48', 'HOURS', [.5, .25], wt('two') - .1), L('WAVES REACH MOST COASTS', [.5, .73], WHITE, wt('coasts') - .3)]
    if idx == 9: o += [L('MOLTEN ROCK', [.5, .27], ORANGE, wt('molten') - .1), L('FALLS BACK WORLDWIDE', [.5, .32], WHITE, wt('rains') - .1)]
    if idx == 10: o += [L('THE SKY HEATS UP', [.5, .27], ORANGE, wt('heats') - .1), L('FORESTS IGNITE FAR AWAY', [.5, .32], WHITE, wt('forests') - .1)]
    if idx == 11: o += [DS('2026 STUDY · PURDUE UNIVERSITY', .1), L('DUST TRAPS THE HEAT', [.5, .27], ORANGE, wt('trapped') - .2),
                        L('LIKE A LID ON A POT', [.5, .75], WHITE, wt('lid') - .2)]
    if idx == 12: o += [L('SUNLIGHT DIMMED', [.5, .27], GREY, wt('dim') - .1), L('FOR YEARS?', [.5, .32], WHITE, wt('years') - .2)]
    if idx == 13: o += [B('~15', '°F COLDER', [.5, .25], wt('fifteen') - .1) | {'to': wt('More') - .35}]
    if idx == 15: o += [L('NEAR-EARTH ASTEROIDS 1 KM+', [.5, .22], WHITE, wt('near-Earth') - .3)]
    if idx == 16: o += [L('NO KNOWN BIG ASTEROID', [.5, .27], GREEN, .2), L('ON COURSE FOR 100+ YEARS', [.5, .32], WHITE, wt('century') - .5)]
    if idx == 17: o += [DS('DART · SEPT 26, 2022'), B('32', 'MIN SHORTER ORBIT', [.5, .3], wt('orbit') - .1)]
    if idx == 18: o += [L('UNLUCKY', [.5, .3], RED, wt('unlucky') - .1)]
    if idx == 19: o += [DS('2017 STUDY · TOHOKU UNIVERSITY', .1)]
    if idx == 20: o += [L('THEY MIGHT HAVE SURVIVED', [.5, .3], GREEN, wt('survived') - .4), {'type': 'cta', 'from': .1}]
    return o

FN = globals()[f'S{idx}']
os.makedirs(f'{ROOT}/s{idx}', exist_ok=True)
if len(sys.argv) > 2:
    for ts in sys.argv[2:]:
        t = float(ts); img = FN(t, t + sum(CFG['durs'][:idx])); cv2.imwrite(f'{ROOT}/still_{idx}_{ts}.jpg', np.clip(img, 0, 255).astype(np.uint8)[::2, ::2], [cv2.IMWRITE_JPEG_QUALITY, 85])
    sys.exit()
for f in range(1, NF + 1):
    t = (f - 1) / FPS; img = FN(t, t + sum(CFG['durs'][:idx]))
    cv2.imwrite(f'{ROOT}/s{idx}/f_{f:04d}.png', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
json.dump({'frames': NF, 'overlays': overlays()}, open(f'{ROOT}/s{idx}/meta.json', 'w'))
print('scene', idx, 'frames', NF)
