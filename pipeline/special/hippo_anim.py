"""Animate every scene of the WYR "swim with a great white shark or a hippo?" over its Cycles plates (2D camera moves, cuts,
bubbles, light shafts, splashes, stat cards). Plates come from hippo_plate.py.
python3 hippo_anim.py <scene> [still_times...]  ->  hippo/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/hippo'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, TEAL, GREY = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 95, 80), (90, 220, 210), (200, 210, 220)
A_TXT, B_TXT = 'A great white shark', 'A hippo'

def wt(word, line=None, end=False):
    """local scene time (s) when `word` is spoken in this scene's line"""
    ln = E.shown(CFG['lines'][idx if line is None else line]); words = ln.split()
    clip = D - E.lead(idx) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return XF + E.lead(idx) + tt[k][1 if end else 0]
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
RIVER = {'lunge', 'walk'}; OCEAN = {'shark_side', 'shark_front', 'shark_below'}
PL = {}
def plate(name):
    """load a plate, upscale, grade into the palette: deep teal/olive shadows, warm highlights, contrast, vignette"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32) / 255
        if name == 'lunge': im = im ** 1.45 * .95                                 # murky river: crush the green haze
        if name == 'walk': im = im ** 1.1 * 1.1
        if name == 'shark_below': im = im ** 1.3
        lum = im.mean(2, keepdims=True)
        im = im * 255 * .92 + (1 - lum) * np.float32([22, 12, 0]) * .9            # BGR: teal into the shadows
        im = im * (.9 + .12 * lum) * VIGM
        PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=3.0):
    a = amp * math.exp(-max(t, 0) * decay)
    if a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def whip(img, t, dur=.12, vertical=False):
    if t >= dur or t < 0: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)
def flash(img, t, k=220, decay=7): return img + k * math.exp(-max(t, 0) * decay)
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img
def dim(img, k): return img * np.float32(k)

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

# ---------------------------------------------------------------- effects
BUB = np.random.default_rng(3).random((140, 4))
def bubbles(img, T, k=1.0, speed=1.0, x0=0.0, x1=1.0):
    def f(c):
        for x, y, s, ph in BUB:
            px = W * (x0 + (x1 - x0) * x) + 14 * math.sin(T * 5 + ph * 20); py = (H * y - T * (160 + 420 * s) * speed) % (H + 80) - 40
            r = 3 + 16 * s * s
            c.drawCircle(px, py, r, E.P(E.C(210, 240, 255, 140 * k), 'stroke', 2 + 2 * s))
            c.drawCircle(px - r * .3, py - r * .3, r * .25, E.P(E.C(255, 255, 255, 200 * k)))
    return sk(img, f)

SN = np.random.default_rng(7).random((220, 4))
def motes(img, T, k=1.0, col=(.9, 1.0, .8)):
    """suspended silt / plankton drifting in the light"""
    lay = np.zeros_like(img)
    for x, y, s, b in SN:
        px = int((x * W + math.sin(T * .7 + y * 9) * 18) % W); py = int((y * H + T * 22 * (.3 + s)) % H)
        v = (30 + 90 * b * b) * k; cv2.circle(lay, (px, py), 1 + int(s * 2.4), (v * col[0], v * col[1], v * col[2]), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.1)

def rays(img, T, k=1.0, src=(.45, -.1), col=(180, 245, 235)):
    def f(c):
        for j in range(7):
            ang = math.radians(-14 + j * 5 + 2.5 * math.sin(T * .6 + j)); x0 = W * src[0] + (j - 3) * 90
            pth = skia.Path(); L = H * 1.3; wd = 40 + 30 * math.sin(j * 1.7 + T * .8)
            pth.moveTo(x0 - wd * .3, H * src[1]); pth.lineTo(x0 + wd * .3, H * src[1])
            pth.lineTo(x0 + wd * 2.4 + L * math.sin(ang), H * src[1] + L * math.cos(ang)); pth.lineTo(x0 - wd * 2.4 + L * math.sin(ang), H * src[1] + L * math.cos(ang)); pth.close()
            c.drawPath(pth, E.P(E.C(*col, (22 + 12 * math.sin(T * 1.3 + j * 2)) * k), blur=30, add=True))
    return sk(img, f)

def river_fx(img, T, k=1.0, bub=.4):
    img = rays(img, T, .8 * k, (.4, -.1), (200, 230, 160)); img = motes(img, T, 1.0 * k, (.6, .9, .8))
    return bubbles(img, T, bub) if bub > 0 else img
def ocean_fx(img, T, k=1.0, bub=.25):
    img = rays(img, T, k); img = motes(img, T, .8 * k)
    return bubbles(img, T, bub) if bub > 0 else img

def ripples(img, T, k=1.0, y0=.5):
    """slow glints drifting on the river surface (below the horizon line y0)"""
    def f(c):
        for j in range(40):
            yy = y0 + (1 - y0) * ((j * .137) % 1) ** 1.6; x = (j * 197 + T * 30 * (1 + yy)) % (W + 200) - 100
            ln = 30 + 140 * (yy - y0)
            c.drawLine(x, H * yy, x + ln, H * yy, E.P(E.C(255, 215, 150, 90 * k * (1 - (yy - y0))), 'stroke', 3 + 5 * (yy - y0), blur=2))
    return sk(img, f)

SPL = np.random.default_rng(11).random((120, 5))
def splash(img, T, t, cx, cy, k=1.0, spread=1.0):
    def f(c):
        for vx, vy, s, ph, r_ in SPL:
            ang = math.radians(-90 + (vx - .5) * 140 * spread); sp = 700 + 1500 * vy
            x = W * cx + math.cos(ang) * sp * t * .6; y = H * cy + math.sin(ang) * sp * t + 1600 * t * t
            r = 4 + 18 * s * s; a = clamp(1.4 - t * .9) * k
            if a > 0: c.drawCircle(x, y, r, E.P(E.C(240, 248, 255, 230 * a), blur=1.5))
        for j in range(14):
            ph = j / 14; x = W * (cx + (ph - .5) * .55 * spread * (.5 + t)); y = H * cy - 140 * math.sin(math.pi * ph) * clamp(1 - t * .5) * (1 + t)
            c.drawCircle(x, y, 60 + 40 * math.sin(j * 3.1), E.P(E.C(235, 245, 250, 170 * clamp(1.6 - t) * k), blur=22))
    return sk(img, f)

# ---------------------------------------------------------------- 2D cards
def bg_card(name, u, z=1.15, darkk=.3, s=12): return blur(kb(name, u, z, z + .05), s) * darkk

def hook_frame(T, u=None):
    """the payoff shot: a hippo underwater, jaws thrown wide, coming at you"""
    u = (T / 2.6) if u is None else u
    img = kb('lunge', u, 1.32, 1.5, (.56, .55), (.56, .53), rot=1.2 * math.sin(T * 1.3))
    return river_fx(img, T, 1.1, .6)

def car_card(T, u):
    """lengths to scale: great white up to ~20 ft (NOAA/NatGeo: up to 21 ft) vs a typical car (~15 ft)"""
    img = dim(ocean_fx(kb('shark_side', u, 1.35, 1.45, (.5, .5), (.48, .5)), T, .7, 0), .55)
    g = eout(clamp(u * 1.8)); gb = eout(clamp(u * 1.8 - .5))
    def f(c):
        x0 = W * .07; s = W * .86 / 21.0; y1, y2 = H * .36, H * .5
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, y1, 20 * s * g, 80), 40, 40, E.P(E.C(*GREY, 245)))
        text(c, 'GREAT WHITE  UP TO ~20 FT', x0 + 10, y1 - 26, 52, GREY, g, center=False)
        cl = 15 * s * gb
        if cl > 10:
            car = E.P(E.C(220, 60, 50, 250))
            c.drawRoundRect(skia.Rect.MakeXYWH(x0, y2 + 30, cl, 70), 26, 26, car); c.drawRoundRect(skia.Rect.MakeXYWH(x0 + cl * .22, y2 - 20, cl * .5, 60), 22, 22, car)
            for d in (.2, .8): c.drawCircle(x0 + cl * d, y2 + 100, 30, E.P(E.C(20, 20, 24, 255)))
        text(c, 'A CAR  ~15 FT', x0 + 10, y2 - 46, 52, RED, gb, center=False)
        text(c, 'LENGTHS TO SCALE', W / 2, y2 + 200, 38, (190, 205, 215), gb)
    return sk(img, f)

DOTS = np.random.default_rng(21).random((65, 2))
def bites_card(T, u, deaths=0.0):
    """65 unprovoked bites in 2025 (ISAF) as 65 dots over a dim ocean; `deaths` (0-1) turns 9 of them red"""
    img = bg_card('shark_side', u, 1.4, .3)
    n = int(65 * eout(clamp(u * 1.6)))
    def f(c):
        for k in range(65):
            if k >= n: break
            x = W * (.12 + .76 * (k % 9) / 8); y = H * (.37 + .2 * (k // 9) / 7)
            red = k in (3, 11, 19, 24, 33, 40, 47, 52, 60) and deaths > 0
            col = RED if red else (220, 235, 245); r = 22 if not red else 22 + 10 * eout(clamp(deaths * 2))
            if red: c.drawCircle(x, y, r * 2, E.P(E.C(*RED, 110 * deaths), blur=14))
            c.drawCircle(x, y, r, E.P(E.C(*col, 255)))
        text(c, 'UNPROVOKED SHARK BITES, 2025', W / 2, H * .34, 48, WHITE, clamp(u * 3))
        if deaths > 0: text(c, '9 DEADLY  ·  WHOLE PLANET', W / 2, H * .7, 62, RED, clamp(deaths * 2))
    return sk(img, f)

def seal_card(T, u):
    """a shark's-eye view from below: a swimmer and a seal as blurry dark silhouettes against the bright surface (Bristol/Macquarie 2021)"""
    img = np.zeros((H, W, 3), np.float32); ys = np.linspace(0, 1, H)[:, None]
    img[:] = np.concatenate([(200 - 150 * ys), (190 - 140 * ys), (140 - 110 * ys)], 1)[:, None, :]
    img = rays(img, T, 1.0, (.5, -.1))
    g = eout(clamp(u * 2)); bl = 1 + 9 * eout(clamp(u * 2 - .8))
    def f(c):
        sil = E.P(E.C(18, 26, 30, 255 * g), blur=bl)
        # swimmer (left): head, torso, spread arms, legs (from below)
        x, y = W * .3, H * .4
        c.drawCircle(x, y - 150, 48, sil); c.drawRoundRect(skia.Rect.MakeXYWH(x - 55, y - 105, 110, 230), 50, 50, sil)
        for d in (-1, 1):
            c.drawLine(x + d * 50, y - 80, x + d * 175, y - 170, E.P(E.C(18, 26, 30, 255 * g), 'stroke', 34, blur=bl))
            c.drawLine(x + d * 30, y + 120, x + d * 70, y + 330, E.P(E.C(18, 26, 30, 255 * g), 'stroke', 38, blur=bl))
        # seal (right): torpedo body, front flippers, tail flippers
        sx, sy = W * .72, H * .4
        c.drawOval(skia.Rect.MakeXYWH(sx - 70, sy - 230, 140, 430), sil); c.drawCircle(sx, sy - 230, 58, sil)
        for d in (-1, 1):
            c.drawLine(sx + d * 55, sy - 90, sx + d * 150, sy + 10, E.P(E.C(18, 26, 30, 255 * g), 'stroke', 30, blur=bl))
            c.drawLine(sx + d * 15, sy + 190, sx + d * 75, sy + 300, E.P(E.C(18, 26, 30, 255 * g), 'stroke', 30, blur=bl))
        text(c, 'SWIMMER', W * .3, H * .57, 54, WHITE, g); text(c, 'SEAL', W * .72, H * .57, 54, WHITE, g)
        text(c, "A SHARK'S-EYE VIEW", W / 2, H * .69, 40, (40, 60, 70), clamp(u * 3 - 1.2))
    return sk(img, f)

def car_icon(c, cx, cy, s, a=1.0, col=(90, 170, 230)):
    p = E.P(E.C(*col, 255 * a))
    c.drawRoundRect(skia.Rect.MakeXYWH(cx - 150 * s, cy, 300 * s, 80 * s), 26 * s, 26 * s, p); c.drawRoundRect(skia.Rect.MakeXYWH(cx - 85 * s, cy - 62 * s, 170 * s, 72 * s), 24 * s, 24 * s, p)
    for d in (-1, 1): c.drawCircle(cx + d * 90 * s, cy + 82 * s, 30 * s, E.P(E.C(20, 20, 24, 255 * a)))

def tons_card(T, u):
    """a big male hippo up to ~4.5 t (9,920 lb) = about three small cars (~3,000 lb each)"""
    img = bg_card('surface', u, 1.25, .32)
    def f(c):
        for k in range(3):
            a = eout(clamp(u * 2.2 - .35 * k)); car_icon(c, W * .5, H * (.34 + .11 * k) - 30 * (1 - a), 1.25, a)
        text(c, 'ABOUT 3 SMALL CARS', W / 2, H * .7, 64, YEL, clamp(u * 3 - 1.0))
        text(c, '~3,000 LB EACH', W / 2, H * .745, 40, GREY, clamp(u * 3 - 1.2))
    return sk(img, f)

def tusk_card(T, u):
    """lower canine up to 20 in (51 cm) vs a bowling pin (15 in), side by side to scale"""
    img = bg_card('lunge', u, 1.5, .3)
    g = eout(clamp(u * 1.8)); gb = eout(clamp(u * 1.8 - .5)); px = 28.0; base = H * .585
    def f(c):
        # tusk: a curved ivory horn (20 in)
        th = 20 * px * g; x = W * .32
        pth = skia.Path(); pth.moveTo(x - 60, base); pth.quadTo(x - 70, base - th * .6, x + 40, base - th); pth.quadTo(x + 5, base - th * .55, x + 60, base); pth.close()
        c.drawPath(pth, E.P(E.C(238, 225, 190, 255))); c.drawPath(pth, E.P(E.C(120, 100, 70, 255), 'stroke', 5))
        text(c, 'TUSK  20 IN', x, base - th - 30, 54, YEL, g)
        # bowling pin (15 in)
        ph = 15 * px * gb; bx = W * .7
        if ph > 20:
            q = skia.Path(); q.moveTo(bx - 40, base); q.cubicTo(bx - 110, base - ph * .35, bx - 30, base - ph * .55, bx - 28, base - ph * .7)
            q.cubicTo(bx - 60, base - ph * .9, bx - 30, base - ph, bx, base - ph); q.cubicTo(bx + 30, base - ph, bx + 60, base - ph * .9, bx + 28, base - ph * .7)
            q.cubicTo(bx + 30, base - ph * .55, bx + 110, base - ph * .35, bx + 40, base); q.close()
            c.drawPath(q, E.P(E.C(245, 245, 245, 255))); c.drawRect(skia.Rect.MakeXYWH(bx - 32, base - ph * .74, 64, 14), E.P(E.C(*RED, 255)))
            c.drawRect(skia.Rect.MakeXYWH(bx - 34, base - ph * .68, 68, 14), E.P(E.C(*RED, 255)))
        text(c, 'BOWLING PIN  15 IN', bx, base - 15 * px - 30, 48, WHITE, gb)
        c.drawLine(W * .08, base, W * .92, base, E.P(E.C(220, 230, 235, 200), 'stroke', 4))
    return sk(img, f)

def nofloat_card(T, u):
    """hippo body is denser than water: sinks (arrow down), feet on the riverbed"""
    img = river_fx(kb('walk', u, 1.25, 1.35, (.5, .52), (.46, .52)), T, .8, .35)
    def f(c):
        a = clamp(u * 3); E.arrow(c, W * .82, H * .33, W * .82, H * .45, 16, YEL, a); text(c, 'SINKS', W * .82, H * .31, 50, YEL, a)
    return sk(img, f)

def breath_frame(T, u, t):
    """walking the riverbed with a 5:00 breath timer counting down"""
    img = river_fx(kb('walk', u, 1.05, 1.22, (.5, .5), (.55, .5)), T, 1.0, .5)
    rem = 300 - 70 * clamp(t / 4.0)
    def f(c):
        cx, cy, r = W * .5, H * .29, 105
        c.drawCircle(cx, cy, r, E.P(E.C(10, 20, 15, 200))); c.drawCircle(cx, cy, r, E.P(E.C(*TEAL, 255), 'stroke', 10))
        sw = 360 * rem / 300; c.drawArc(skia.Rect.MakeXYWH(cx - r, cy - r, 2 * r, 2 * r), -90, sw, False, E.P(E.C(*YEL, 255), 'stroke', 14))
        text(c, f'{int(rem // 60)}:{int(rem % 60):02d}', cx, cy + 26, 74, WHITE)
        text(c, 'BREATH HELD', cx, cy + r + 60, 42, TEAL)
    return sk(img, f)

def deaths_card(T, u):
    """estimated hippo deaths (~500/yr, no official count) vs sharks' 9 in 2025, bars to scale"""
    img = bg_card('surface', u, 1.3, .3)
    def f(c):
        base = H * .5; s = H * .2 / 500
        for k, (lab, v, col, x, sub) in enumerate((('HIPPOS', 500, (185, 120, 125), W * .32, '~500 / YEAR (ESTIMATE)'), ('SHARKS', 9, (150, 190, 215), W * .7, '9 IN 2025'))):
            g = eout(clamp(u * 1.6 - .3 * k)); hh = max(6, v * s * g)
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 110, base - hh, 220, hh), 16, 16, E.P(E.C(*col, 245)))
            text(c, lab, x, base + 70, 58, col, g); text(c, sub, x, base + 125, 36, WHITE, g)
        text(c, 'NO OFFICIAL COUNT', W / 2, H * .25, 52, YEL, clamp(u * 3 - .3))
    return sk(img, f)

def mouth_dark(T, u):
    """inside the grip: the lunge plate pushed in on the open jaws, darkened, with a red pulse"""
    img = kb('lunge', u, 2.0, 2.3, (.56, .5), (.56, .48), rot=2 * math.sin(T * 3))
    img = dim(img, .55 + .1 * math.sin(T * 6)); img = img + np.float32([0, 0, 25]) * (.5 + .5 * math.sin(T * 6))
    return bubbles(img, T, .8, 1.4)

def split(a, b, T, line=True):
    xx = W * .5 + (YY - H / 2) * -.12 + 8 * math.sin(T * 2)
    out = np.where((XX > xx)[..., None], b, a)
    return np.where((np.abs(XX - xx) < 5)[..., None], np.float32(255), out) if line else out

# ---------------------------------------------------------------- scenes
def S0(t, T): return hook_frame(T)

def S1(t, T):
    c = wt('hippo') - .1
    if t < c: return ocean_fx(kb('shark_front', t / c, 1.4, 1.6, (.5, .55), (.5, .55)), T, 1.0, .2)
    return whip(river_fx(kb('lunge', (t - c) / 2.0, 1.2, 1.3, (.56, .55), (.56, .55)), T, 1.0, .4), t - c)

def S2(t, T):
    a = ocean_fx(kb('shark_front', .5, 1.6, 1.6, (.45, .55)), T, .8, 0); b = river_fx(kb('lunge', .5, 1.45, 1.45, (.62, .55)), T, .8, 0)
    return split(a, b, T)

def S3(t, T):
    c = wt('Up') - .1
    if t < c: return ocean_fx(kb('shark_side', t / c, 1.7, 1.85, (.5, .5), (.47, .5)), T, .9, .2)
    return whip(car_card(T, (t - c) / 2.6), t - c)

def S4(t, T):
    c = wt('below') - .3
    if t < c: return whip(ocean_fx(kb('shark_below', t / c, 1.2, 1.4, (.45, .5), (.45, .45)), T, 1.0, .2), t)
    u = t - c; return whip(shake(ocean_fx(kb('shark_below', u / 1.4, 1.5, 1.7, (.3, .66), (.32, .62)), T, 1.0, .5), u, 10, 3), u, vertical=True)

def S5(t, T):
    c = wt('sixty-five') - .2
    if t < c: return whip(ocean_fx(kb('shark_side', t / c, 1.5, 1.6, (.45, .5), (.5, .5)), T, .9, .2), t)
    return whip(bites_card(T, (t - c) / 2.4), t - c)

def S6(t, T): return bites_card(T, 1.0, clamp(t / 1.2))

def S7(t, T):
    c = wt('From') - .2
    if t < c: return ocean_fx(kb('shark_front', t / c, 1.6, 1.8, (.47, .52), (.47, .52)), T, .9, .2)
    return whip(seal_card(T, (t - c) / 3.0), t - c, vertical=True)

def S8(t, T):
    c = wt('Up') - .2
    if t < c: return whip(ripples(kb('surface', t / c, 1.15, 1.3, (.5, .52), (.5, .5)), T, .8, .55), t)
    return whip(tons_card(T, (t - c) / 2.6), t - c)

def S9(t, T):
    c = wt('Longer') - .3
    if t < c: return whip(river_fx(kb('lunge', t / c, 1.9, 2.2, (.6, .55), (.62, .58)), T, 1.0, .3), t)
    return whip(tusk_card(T, (t - c) / 1.8), t - c)

def S10(t, T):
    c = wt('swim') - .3
    if t < c: return ripples(kb('surface', t / c, 1.35, 1.5, (.5, .5), (.5, .5)), T, .8, .55)
    return whip(nofloat_card(T, (t - c) / 2.0), t - c, vertical=True)

def S11(t, T): return breath_frame(T, t / (D + PAD), t)

def S12(t, T):
    c = wt('charge') - .2
    if t < c: return ripples(kb('surface', t / c, 1.0, 1.15, (.5, .52), (.48, .52)), T, .9, .55)
    u = t - c; return whip(shake(ripples(kb('canoe', u / 2.2, 1.25, 1.45, (.55, .55), (.62, .55)), T, .8, .58), u, 8, 3), u)

def S13(t, T):
    c = wt('estimates') - .2
    if t < c: return dim(ripples(kb('surface', t / c, 1.5, 1.6, (.5, .5), (.5, .48)), T, .6, .55), .85)
    return whip(deaths_card(T, (t - c) / 2.2), t - c)

def S14(t, T):
    c = wt('Guide') - .2
    if t < c: return ripples(kb('canoe', t / c, 1.15, 1.25, (.4, .52), (.38, .52)), T, 1.0, .58)
    return whip(ripples(kb('canoe', (t - c) / 2.5, 1.7, 1.85, (.22, .52), (.24, .52)), T, 1.0, .58), t - c)

def S15(t, T):
    c = wt('surges') - .15
    if t < c: return ripples(kb('canoe', t / c, 1.85, 1.95, (.24, .52), (.26, .52)), T, 1.0, .58)
    u = t - c; img = kb('burst', u / 2.6, 1.45, 1.65, (.42, .57), (.4, .55))
    img = splash(img, T, u, .32, .6, 1.0, 1.1)
    return shake(flash(img, u, 150, 6), u, 26, 3)

def S16(t, T): return mouth_dark(T, t / (D + PAD))

def S17(t, T):
    c = wt('lived') - .2
    if t < c:
        u = t; img = kb('burst', u / c, 1.8, 2.0, (.32, .55), (.3, .53)); return shake(splash(img, T, (u % 1.1), .32, .6, .7, .8), u % 1.1, 14, 4)
    u = t - c; return whip(dim(ripples(kb('canoe', u / 2.5, 1.1, 1.2, (.5, .52), (.5, .52)), T, .7, .58), .8), u)

def S18(t, T):
    c = wt('rare') - .3
    if t < c:
        a = ocean_fx(kb('shark_side', t / c, 1.6, 1.66, (.5, .5)), T, .8, 0); b = dim(river_fx(kb('lunge', t / c, 1.45, 1.5, (.62, .55)), T, .6, 0), .45)
        return split(a, b, T)
    return whip(ocean_fx(kb('shark_side', (t - c) / 2.5, 1.3, 1.45, (.5, .5), (.47, .5)), T, 1.0, .2), t - c)

def S19(t, T):
    c = (D + PAD) - 1.1
    if t < c: return river_fx(kb('walk', t / c, 1.3, 1.45, (.55, .52), (.6, .52)), T, 1.0, .4)
    return whip(hook_frame(T, (t - c) / 2.6), t - c, vertical=True)   # loop: the first frame again

# ---------------------------------------------------------------- overlays
def choice(win=None, from_=0.0, instant=True):
    o = {'type': 'choice', 'a': A_TXT, 'b': B_TXT, 'from': from_}
    if instant: o['instant'] = True
    if win: o['win'] = win
    return o

def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'LIKELY DEADLIER|THAN SHARKS', 'y': .11}]
    if idx == 1: o += [choice(from_=.3, instant=False)]
    if 2 <= idx <= 17: o += [choice()]
    if idx == 2: o += [{'type': 'prompt', 'text': 'Comment A or B', 'pos': [.5, .3], 'from': .1}, {'type': 'countdown', 'secs': 3, 'pos': [.5, .5]}]
    if idx == 3: o += [{'type': 'datestamp', 'text': 'A · GREAT WHITE SHARK', 'y': .2, 'from': .1}]
    if idx == 5: o += [{'type': 'badge', 'value': '65', 'unit': 'BITES', 'pos': [.5, .25], 'from': wt('sixty-five') - .1}]
    if idx == 6: o += [{'type': 'badge', 'value': '9', 'unit': 'DEATHS', 'pos': [.5, .25], 'from': .1}]
    if idx == 7: o += [{'type': 'label', 'text': 'MISTAKEN IDENTITY?', 'pos': [.5, .26], 'color': YEL, 'from': wt('mistake') - .2}]
    if idx == 8: o += [{'type': 'datestamp', 'text': 'B · HIPPOPOTAMUS', 'y': .2, 'from': .1},
                       {'type': 'badge', 'value': '4.5', 'unit': 'TONS', 'pos': [.5, .25], 'from': wt('four') - .1}]
    if idx == 9: o += [{'type': 'label', 'text': 'TO SCALE', 'pos': [.5, .7], 'color': (190, 205, 215), 'from': wt('Longer')}]
    if idx == 10: o += [{'type': 'label', 'text': "CAN'T SWIM", 'pos': [.5, .26], 'color': YEL, 'from': wt('swim') - .2},
                        {'type': 'label', 'text': "CAN'T FLOAT", 'pos': [.5, .32], 'color': WHITE, 'from': wt('float') - .2}]
    if idx == 11: o += [{'type': 'label', 'text': 'WALKS THE RIVERBED', 'pos': [.5, .44], 'color': WHITE, 'from': wt('walk') - .1}]
    if idx == 12: o += [{'type': 'label', 'text': 'TERRITORIAL', 'pos': [.5, .26], 'color': RED, 'from': wt('guard') - .1}]
    if idx == 14: o += [{'type': 'datestamp', 'text': 'ZAMBEZI RIVER, ZIMBABWE · MARCH 1996', 'y': .2, 'from': .1},
                        {'type': 'label', 'text': 'ILLUSTRATION', 'pos': [.76, .56], 'color': (190, 200, 205), 'from': .1}]
    if idx == 16: o += [{'type': 'bubble', 'text': "I realized I was up to my waist down a hippo's throat.", 'pos': [.5, .3], 'from': wt('realized') - .1, 'size': 46},
                        {'type': 'label', 'text': '- PAUL TEMPLER', 'pos': [.5, .4], 'color': GREY, 'from': wt('realized') + .3}]
    if idx == 17: o += [{'type': 'label', 'text': 'HE SURVIVED', 'pos': [.5, .26], 'color': WHITE, 'from': wt('lived') - .2},
                        {'type': 'label', 'text': 'LOST HIS LEFT ARM', 'pos': [.5, .32], 'color': RED, 'from': wt('lost') - .2}]
    if idx == 18: o += [choice(win='a', from_=wt('wins') - .3, instant=False)]
    if idx == 19: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE WOULD YOU RATHERS', 'from': .1}]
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
