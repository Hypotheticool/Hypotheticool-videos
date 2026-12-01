"""Animate every scene of "Leo mixed two cleaners" over its Cycles plates (2D camera moves, cuts, gas, diagrams).
python3 micro_anim.py <scene> [still_times...]  ->  micro/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/bleach'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, GREEN, PURP = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 110, 90), (90, 255, 150), (235, 120, 255)


def wt(word, line=None, end=False):
    ln = E.shown(CFG['lines'][idx if line is None else line]); words = ln.split()
    clip = D - E.lead(idx) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return XF + E.lead(idx) + tt[k][1 if end else 0]
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
PL = {}
def plate(name):
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32); lum = im.mean(2, keepdims=True) / 255
        im = im * .88 + (1 - lum) * np.float32([28, 12, 0]) * .9 - 4     # BGR: teal into the shadows, warm highlights stay
        im = im * (.92 + .08 * lum) * VIGM
        PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def kbpt(p, u, z0, z1, c0=(.5, .5), c1=(.5, .5)):
    """where plate point p (fractions) lands after kb() with the same args"""
    t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t); cy = (c0[1] + (c1[1] - c0[1]) * t)
    return (.5 + (p[0] - cx) * z, .5 + (p[1] - cy) * z)

def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=3.0):
    a = amp * math.exp(-t * decay)
    if a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def jitter(img, T, amp=3): return shift(img, amp * math.sin(T * 90), amp * .6 * math.cos(T * 77))
def talk(t, amp=.006): return 1 + amp * (math.sin(t * 17) * .6 + math.sin(t * 11) * .4)
def ptalk(name, t, u, z0, z1, c0=(.5, .5), c1=(.5, .5), amp=.007):
    img = kb(name, u, z0, z1, c0, c1)
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, talk(t, amp)), (W, H), borderMode=cv2.BORDER_REFLECT)

def whip(img, t, dur=.12, vertical=False):
    if t >= dur: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)
def flash(img, t, k=220, decay=7, col=(1, 1, 1)): return img + k * math.exp(-max(t, 0) * decay) * np.float32(col)[None, None, :]
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img

def sk(img, fn):
    a = np.clip(img, 0, 255).astype(np.uint8); bgra = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    s = skia.Surface(W, H); c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0)
    fn(c); return s.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def font(sz): return skia.Font(E.TF, sz)
def text(c, s, x, y, sz, col=(255, 255, 255), a=1.0, center=True):
    f = font(sz); w = f.measureText(s) if center else 0
    c.drawString(s, x - w / 2, y, f, E.P(E.C(0, 0, 0, 200 * a), 'stroke', max(6, sz // 8)))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*col, 255 * a)))
def dark(): return np.zeros((H, W, 3), np.float32)
def bg_card(name, u, z=1.15, dk=.32, s=12): return blur(kb(name, u, z, z + .06), s) * dk

# ---------------------------------------------------------------- effects
DUST = np.random.default_rng(4).random((90, 4))
def motes(img, T, k=1.0):
    """warm dust specks drifting in the microwave light"""
    def f(c):
        for x, y, s, ph in DUST:
            px = (x * W + 25 * math.sin(T * .5 + ph * 7)) % W; py = (y * H - T * 18 * (.3 + s)) % H
            c.drawCircle(px, py, 1.5 + 3 * s, E.P(E.C(255, 210, 150, 90 * k * (.4 + .6 * s)), blur=1.5))
    return sk(img, f)


# ---------------------------------------------------------------- gas: drifting yellow-green chlorine haze (2D, multi-octave noise)
def _fbm(seed, w=270, h=480):
    r = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32); amp = 1.0
    for s in (4, 8, 16, 32, 64):
        n = r.random((max(2, h * s // 480), max(2, w * s // 270))).astype(np.float32)
        acc += amp * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC); amp *= .55
    acc -= acc.min(); acc /= acc.max()
    acc = np.vstack([np.hstack([acc, acc[:, ::-1]]), np.hstack([acc[::-1], acc[::-1, ::-1]])])     # mirror-tile: seamless wrap
    acc = cv2.GaussianBlur(acc, (0, 0), 1.5)
    return cv2.resize(acc, (W, H), interpolation=cv2.INTER_CUBIC)
NZ = [_fbm(11), _fbm(23)]
GAS_BGR = np.float32([70, 215, 175])      # yellow-green (RGB ~175,215,70)

def gas(img, T, k=1.0, rise=60.0, top=0.0, bottom=1.0, src=None, dense=.65, hole=None):
    """yellow-green haze: two noise layers scrolling up/sideways, masked to a band (top..bottom of the frame) or a plume from src"""
    if k <= 0: return img
    a = np.zeros((H, W), np.float32)
    for j, nz in enumerate(NZ):
        dy = (T * rise * (1 + .5 * j)) % H; dx = 40 * math.sin(T * .4 + j * 2)
        m = cv2.warpAffine(nz, np.float32([[1, 0, dx], [0, 1, -dy]]), (W, H), borderMode=cv2.BORDER_WRAP)
        a += m * (.6 if j == 0 else .4)
    a = np.clip((a - .38) * 2.2, 0, 1)
    if src is not None:
        sx, sy = src[0] * W, src[1] * H
        d = np.sqrt(((XX - sx) / (W * .55)) ** 2 + ((YY - sy) / (H * .5)) ** 2) + np.clip((YY - sy) / (H * .08), 0, None)
        a *= np.clip(1.2 - d, 0, 1)
    else:
        a *= np.clip((YY / H - top) / .15, 0, 1) * np.clip((bottom - YY / H) / .15, 0, 1)
    if hole is not None:
        d = np.sqrt(((XX - hole[0] * W) / (W * .4)) ** 2 + ((YY - hole[1] * H) / (H * .22)) ** 2)
        a *= np.clip(d - .35, .15, 1)
    a = (a * dense * k)[..., None]
    lum = img.mean(2, keepdims=True)
    return img * (1 - a * .6) + GAS_BGR * a * .8 + lum * a * .1

def tears(img, T, pts, k=1.0):
    """watery-eye glints + a few drops (Leo's eyes burning)"""
    def f(c):
        for (x, y) in pts:
            c.drawCircle(W * x, H * y, 16, E.P(E.C(200, 235, 255, 200 * k), blur=4, add=True))
            for j in range(2):
                p = (T * .7 + j * .5) % 1
                c.drawOval(skia.Rect.MakeXYWH(W * x - 7 + j * 10, H * y + 20 + p * 120, 14, 22), E.P(E.C(190, 230, 255, 220 * k * (1 - p))))
    return sk(img, f)

def bubbles(img, T, cx, cy, rx, ry, k=1.0, n=60):
    """fizzing bubbles popping on the bowl's water"""
    rng = np.random.default_rng(3); B = rng.random((n, 3))
    def f(c):
        for x, y, ph in B:
            p = (T * (1.5 + ph) + ph * 5) % 1
            X = W * (cx + rx * (x * 2 - 1)); Y = H * (cy + ry * (y * 2 - 1)) - p * 30
            r = (6 + 18 * ph) * (.4 + .6 * p)
            c.drawCircle(X, Y, r, E.P(E.C(235, 250, 220, 200 * k * (1 - p)), 'stroke', 3))
            c.drawCircle(X - r * .3, Y - r * .3, r * .25, E.P(E.C(255, 255, 255, 220 * k * (1 - p))))
    return sk(img, f)

def cough(img, t, amp=14):
    """a cough: two quick jolts"""
    ph = t % 1.1
    a = amp * (math.exp(-ph * 14) + .7 * math.exp(-max(0, ph - .25) * 14) * (ph > .25))
    return shift(img, 0, a)

def air_streaks(img, T, k=1.0):
    """cold fresh air pouring in from the window (left) as pale blue streaks"""
    rng = np.random.default_rng(8); S = rng.random((26, 3))
    def f(c):
        for y, s, ph in S:
            p = (T * (1.0 + s) + ph) % 1; x0 = W * (.0 + p * 1.1); Y = H * (.25 + .5 * y)
            c.drawLine(x0 - 160, Y, x0, Y + 20 * math.sin(T * 3 + ph * 6), E.P(E.C(190, 220, 255, 160 * k * (1 - p)), 'stroke', 5, blur=3))
    return sk(img, f)

def atom(c, x, y, r, col, lab, a=1.0, lc=(255, 255, 255)):
    c.drawCircle(x, y, r, E.P(shader=E.radial(x - r * .35, y - r * .35, r * 1.4, [E.C(min(255, col[0] + 80), min(255, col[1] + 80), min(255, col[2] + 80), 255 * a), E.C(*col, 255 * a)])))
    if lab: text(c, lab, x, y + r * .35, int(r * 1.0), lc, a)

def bottle_icon(c, x, y, kind, a=1.0, s=1.0):
    """flat bottle icon: 'bleach' jug (white, blue cap) / 'acid' angled-neck blue bottle / 'glass' spray bottle"""
    if kind == 'bleach':
        c.drawRoundRect(skia.Rect.MakeXYWH(x - 85 * s, y - 110 * s, 170 * s, 220 * s), 40 * s, 40 * s, E.P(E.C(235, 236, 240, 255 * a)))
        c.drawRect(skia.Rect.MakeXYWH(x + 10 * s, y - 150 * s, 40 * s, 45 * s), E.P(E.C(25, 70, 170, 255 * a)))
        c.drawRect(skia.Rect.MakeXYWH(x - 70 * s, y - 40 * s, 140 * s, 90 * s), E.P(E.C(210, 30, 30, 255 * a)))
        text(c, 'BLEACH', x, y + 18 * s, int(34 * s), (255, 255, 255), a)
    elif kind == 'acid':
        c.drawRoundRect(skia.Rect.MakeXYWH(x - 70 * s, y - 100 * s, 140 * s, 210 * s), 50 * s, 50 * s, E.P(E.C(40, 110, 230, 255 * a)))
        p = skia.Path(); p.moveTo(x - 20 * s, y - 95 * s); p.lineTo(x + 50 * s, y - 175 * s); p.lineTo(x + 70 * s, y - 160 * s); p.lineTo(x + 25 * s, y - 92 * s); p.close()
        c.drawPath(p, E.P(E.C(40, 110, 230, 255 * a)))
        c.drawRect(skia.Rect.MakeXYWH(x - 55 * s, y - 30 * s, 110 * s, 80 * s), E.P(E.C(245, 245, 245, 255 * a)))
        text(c, 'TOILET', x, y + 2 * s, int(24 * s), (20, 60, 160), a); text(c, 'CLEANER', x, y + 32 * s, int(22 * s), (20, 60, 160), a)
    else:
        c.drawRoundRect(skia.Rect.MakeXYWH(x - 60 * s, y - 90 * s, 120 * s, 200 * s), 30 * s, 30 * s, E.P(E.C(80, 170, 245, 235 * a)))
        c.drawRect(skia.Rect.MakeXYWH(x - 25 * s, y - 120 * s, 50 * s, 32 * s), E.P(E.C(240, 240, 240, 255 * a)))
        c.drawRect(skia.Rect.MakeXYWH(x - 30 * s, y - 150 * s, 100 * s, 32 * s), E.P(E.C(240, 240, 240, 255 * a)))
        c.drawRect(skia.Rect.MakeXYWH(x - 50 * s, y - 25 * s, 100 * s, 75 * s), E.P(E.C(245, 245, 245, 255 * a)))
        text(c, 'GLASS', x, y + 5 * s, int(24 * s), (20, 90, 170), a); text(c, 'CLEANER', x, y + 34 * s, int(20 * s), (20, 90, 170), a)

def chem_card(T, u, kind='chlorine'):
    """BLEACH + ACID -> chlorine gas (Cl2: two green atoms) / BLEACH + AMMONIA -> chloramine (N + 2 H + Cl), rising out of a mix"""
    img = bg_card('bottles' if kind == 'chloramine' else 'bowl', u, 1.15, .28)
    def f(c):
        a1 = clamp(u * 4); a2 = clamp(u * 4 - .6); a3 = clamp(u * 3 - 1.1)
        bottle_icon(c, W * .24, H * .25, 'bleach', a1, 1.4)
        text(c, '+', W * .5, H * .27, 140, WHITE, a2)
        bottle_icon(c, W * .76, H * .25, 'acid' if kind == 'chlorine' else 'glass', a2, 1.4)
        lab2 = 'ACID' if kind == 'chlorine' else 'AMMONIA'
        text(c, 'BLEACH', W * .24, H * .37, 60, WHITE, a1); text(c, lab2, W * .76, H * .37, 60, YEL if kind == 'chlorine' else BLUE, a2)
        E.arrow(c, W * .5, H * .38, W * .5, H * .42, 12, WHITE, a3)
        cy = H * .48 - 20 * math.sin(T * 1.5)
        if kind == 'chlorine':
            for k, dx in enumerate((-.06, .06)): atom(c, W * (.5 + dx), cy, 95, (110, 200, 50), 'Cl', a3, (20, 40, 10))
            text(c, 'CHLORINE GAS', W / 2, H * .77, 86, (175, 230, 80), a3)
        else:
            atom(c, W * .5, cy, 90, (60, 110, 230), 'N', a3)
            atom(c, W * .5 - 120, cy + 70, 55, (230, 230, 235), 'H', a3, (40, 40, 40)); atom(c, W * .5 + 10, cy + 135, 55, (230, 230, 235), 'H', a3, (40, 40, 40))
            atom(c, W * .5 + 150, cy - 40, 95, (110, 200, 50), 'Cl', a3, (20, 40, 10))
            text(c, 'CHLORAMINE GAS', W / 2, H * .79, 82, (175, 230, 80), a3)
        text(c, 'ILLUSTRATION', W / 2, H * .955, 30, (150, 160, 170), .8)
    return gas(sk(img, f), T, .5 * clamp(u * 3 - 1), rise=40, top=.45, bottom=1.0)

def lungs_card(T, u):
    """real lungs (BodyParts3D): yellow-green gas flows down the windpipe, then fluid rises inside the lungs from the bottom (illustration)"""
    z = (1.02, 1.12, (.5, .5), (.5, .48))
    img = kb('lungs', u, *z)
    g = clamp(u * 2.5); fl = clamp(u * 2.2 - .9)
    mask = np.clip((img.mean(2) - 25) / 40, 0, 1)            # the lungs are bright against the black background
    if fl > 0:
        lvl = H * (.84 - .26 * fl) + 8 * np.sin(XX / 60 + T * 4)
        m = (mask * np.clip((YY - lvl) / 12, 0, 1) * fl)[..., None]
        img = img * (1 - m * .55) + np.float32([255, 150, 60]) * m * .55
    img = gas(img, T, .8 * g * (1 - .5 * fl), rise=-160, src=(.5, .25), dense=.75)
    def f(c):
        text(c, 'AIRWAYS', W * .5, H * .14, 60, YEL, g)
        text(c, 'FLUID IN THE LUNGS', W / 2, H * .89, 64, BLUE, fl)
        text(c, 'ILLUSTRATION · BODYPARTS3D', W / 2, H * .955, 30, (150, 160, 170), .8)
    return sk(img, f)

def count_card(T, u):
    """poison-center calls: a grid of phone icons lighting up one after another + THOUSANDS A YEAR"""
    img = bg_card('wide', u, 1.15, .22)
    def f(c):
        n = int(clamp(u * 1.3) * 120)
        for k in range(120):
            r, q = divmod(k, 10); x = W * (.1 + q * .089); y = H * (.22 + r * .028)
            on = k < n
            col = (255, 120, 90) if on else (60, 70, 85)
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 15, y - 22, 30, 44), 7, 7, E.P(E.C(*col, 255 if on else 160)))
            if on and k > n - 8: E.glow(c, x, y, 50, (255, 120, 90), .6)
        text(c, 'POISON CENTER CASES', W / 2, H * .16, 62, WHITE, clamp(u * 4))
        text(c, 'EACH ICON = ONE CASE · ILLUSTRATION', W / 2, H * .955, 30, (150, 160, 170), .8)
    return sk(img, f)

def phone_card(T, u):
    """what to do: FRESH AIR -> POISON CONTROL 1-800-222-1222 -> 911 if breathing is hard"""
    img = bg_card('window', u, 1.1, .3)
    def f(c):
        rows = [('1', 'FRESH AIR FIRST', GREEN, 0), ('2', 'POISON CONTROL', YEL, .5), ('', '1-800-222-1222', WHITE, .6), ('3', '911 IF HARD TO BREATHE', RED, 1.3)]
        for k, (num, s, col, d) in enumerate(rows):
            a = clamp(u * 4 - d * 1.6); y = H * (.2 + k * .09)
            if num:
                c.drawCircle(W * .12, y - 22, 46, E.P(E.C(*col, 255 * a))); text(c, num, W * .12, y - 2, 56, (10, 15, 25), a)
            text(c, s, W * .56 if num else W * .56, y, 66 if k != 2 else 84, col, a)
        # phone icon ringing
        a = clamp(u * 4 - .8); px, py = W * .5, H * .8; wob = 6 * math.sin(T * 40) * a
        c.save(); c.rotate(wob, px, py)
        c.drawRoundRect(skia.Rect.MakeXYWH(px - 90, py - 160, 180, 320), 30, 30, E.P(E.C(30, 40, 55, 255 * a)))
        c.drawRoundRect(skia.Rect.MakeXYWH(px - 75, py - 135, 150, 250), 14, 14, E.P(E.C(90, 200, 140, 255 * a)))
        c.restore()
        for j in range(3):
            rr = 120 + j * 50 + 25 * ((T * 2) % 1)
            c.drawArc(skia.Rect.MakeXYWH(px - rr, py - rr, rr * 2, rr * 2), -60, 40, False, E.P(E.C(*GREEN, 200 * a * (1 - j * .3)), 'stroke', 7))
            c.drawArc(skia.Rect.MakeXYWH(px - rr, py - rr, rr * 2, rr * 2), -160, 40, False, E.P(E.C(*GREEN, 200 * a * (1 - j * .3)), 'stroke', 7))
    return sk(img, f)

def trench_gas(T, u, k=1.0):
    img = kb('trench', u, 1.0, 1.1, (.5, .5), (.5, .54))
    return gas(img, T, k, rise=25, top=.15, bottom=.75, dense=.9)

# ---------------------------------------------------------------- scenes
LEO_EYES = [(.21, .55), (.67, .55)]          # Leo's eyes in cu_leo_scared (measured from the still)
BOWL_WATER = (.5, .49)                        # water in the bowl plate

def hook_frame(t, T, z0=1.3, z1=1.18):
    img = kb('cu_leo_scared', t / 1.4, z0, z1, (.44, .56), (.44, .55))
    img = gas(img, T + 3, 1.0, rise=120, top=0.0, bottom=1.15, dense=.85, hole=(.47, .5))
    img = tears(img, T, [kbpt(p, t / 1.4, z0, z1, (.44, .56), (.44, .55)) for p in LEO_EYES], 1.0)
    return cough(img, t + .05, 16)

def S0(t, T):
    c = 1.45
    if t < c: return shake(hook_frame(t, T), t, 16, 2.0)
    u = t - c
    z = (1.15, 1.3, (.5, .45), (.5, .42)); img = kb('bowl', u / 1.6, *z); p = kbpt(BOWL_WATER, u / 1.6, *z)
    img = bubbles(img, T, p[0], p[1], .2, .05, 1.0)
    return whip(gas(img, T, 1.0, rise=180, src=(p[0], p[1] + .08), dense=.9), u)

def S1(t, T):
    c = wt('bleach') - .15
    if t < c: return motes(kb('wide', t / c, 1.0, 1.1, (.5, .5), (.47, .5)), T, .6)
    u = t - c
    return whip(kb('bowl', u / 2.2, 1.0, 1.15, (.5, .5), (.5, .56)), u)

def S2(t, T):
    c = 1.55
    if t < c: return ptalk('cu_leo', t, t / c, 1.04, 1.12, (.45, .55), (.45, .53), .01)
    u = t - c
    return whip(motes(kb('bottles', u / 1.8, 1.0, 1.12, (.4, .5), (.45, .5)), T, .5), u)

def S3(t, T):
    c1 = wt('eyes') - .2; c2 = wt('coughed') - .45
    if t < c1:
        img = kb('bowl', t / c1, 1.2, 1.3, (.5, .58), (.5, .6)); p = kbpt(BOWL_WATER, t / c1, 1.2, 1.3, (.5, .58), (.5, .6)); img = bubbles(img, T, p[0], p[1], .2, .05, 1.0, 90)
        return gas(img, T, clamp(t / c1) * .8, rise=150, src=(p[0], p[1] + .08), dense=.8)
    if t < c2:
        u = t - c1; z = (1.35, 1.45)
        img = kb('cu_leo_scared', u / 1.5, *z, (.44, .55), (.44, .54)); img = gas(img, T, .6, rise=90, top=0, bottom=1.2)
        return whip(tears(img, T, [kbpt(p, u / 1.5, *z, (.44, .55), (.44, .54)) for p in LEO_EYES], 1.0), u)
    u = t - c2
    img = gas(kb('wide', u / 1.8, 1.15, 1.25, (.45, .5), (.43, .5)), T, .9, rise=80, top=.0, bottom=1.1, dense=.8)
    return whip(cough(img, u, 22), u)

def S4(t, T): return chem_card(T, clamp(t / 2.4), 'chlorine')

def S5(t, T):
    img = ptalk('cu_mia', t, t / (D + PAD), 1.05, 1.16, (.43, .5), (.43, .48), .012)
    return shake(gas(img, T, .5, rise=70, top=.3, bottom=1.2), t, 9, 2.5)

def S6(t, T):
    c = .8
    if t < c: return gas(kb('cu_leo_scared', t / c, 1.2, 1.3, (.45, .52), (.45, .56)), T, .8, rise=100, top=0, bottom=1.2)
    return whip(lungs_card(T, clamp((t - c) / 2.8)), t - c)

def S7(t, T):
    c = wt('makes') - .2
    if t < c:
        u = t / c; return motes(kb('bottles', u, 1.05, 1.5, (.55, .5), (.72, .55)), T, .5)
    return whip(chem_card(T, clamp((t - c) / 1.9), 'chloramine'), t - c)

def S8(t, T): return count_card(T, clamp(t / (D * .9)))

def S9(t, T):
    c = wt('Open') - .2
    if t < c: return shake(gas(ptalk('cu_kai', t, t / c, 1.05, 1.14, (.5, .5), (.5, .48), .012), T, .5, rise=60, top=.4, bottom=1.2), t, 8, 3)
    u = t - c
    img = kb('window', u / 1.8, 1.05, 1.15, (.4, .45), (.38, .45))
    img = gas(img, T, max(0, .8 - u * .5), rise=-40, top=0, bottom=1.1)
    return whip(air_streaks(img, T, clamp(u * 3)), u)

def S10(t, T): return phone_card(T, clamp(t / (D * .8)))

def S11(t, T):
    c = wt('But') - .25
    if t < c: return air_streaks(kb('window', t / c, 1.12, 1.18, (.45, .45), (.45, .44)), T, .6)
    u = t - c
    img = kb('trench', u / 2.5, 1.2, 1.12, (.5, .5), (.5, .5)) * (.35 + .65 * clamp(u * 1.2))
    return whip(gas(img, T, .4 * clamp(u), rise=20, top=.2, bottom=.75), u)

def S12(t, T):
    c = wt('used') - .1
    if t < c: return trench_gas(T, t / (D + PAD), .5 + .5 * clamp(t / c))
    u = t - c
    img = kb('trench', u / 2.5, 1.25, 1.4, (.5, .48), (.5, .45))
    return whip(gas(img, T + 2, 1.0, rise=35, top=.05, bottom=.9, dense=1.0), u, .1)

def S13(t, T):
    end = (D + PAD) - 1.3
    if t < end: return motes(kb('sink', t / end, 1.0, 1.35, (.5, .5), (.5, .58)), T, .7)
    return whip(hook_frame(0, T), t - end)       # loop: the first frame again

def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': '2 CLEANERS =|POISON GAS', 'y': .11}]
    if idx == 1: o += [{'type': 'datestamp', 'text': "LEO'S BATHROOM · GUESTS AT 7", 'y': .08, 'from': .1}]
    if idx == 3: o += [{'type': 'label', 'text': 'IT BUBBLED', 'pos': [.5, .12], 'color': (175, 230, 80), 'from': .1}]
    if idx == 4: o += [{'type': 'label', 'text': 'MANY TOILET CLEANERS = ACID', 'pos': [.5, .12], 'color': YEL, 'from': .3}]
    if idx == 6: o += [{'type': 'label', 'text': 'IN HIGH AMOUNTS', 'pos': [.5, .12], 'color': RED, 'from': .2}]
    if idx == 7: o += [{'type': 'label', 'text': 'SOME GLASS CLEANERS = AMMONIA', 'pos': [.5, .12], 'color': BLUE, 'from': .4}]
    if idx == 8: o += [{'type': 'badge', 'value': '1,000s', 'unit': 'CASES A YEAR (U.S.)', 'pos': [.5, .08], 'from': .3, 'size': 66}]
    if idx == 9: o += [{'type': 'label', 'text': 'GET OUT · AIR IT OUT', 'pos': [.5, .12], 'color': GREEN, 'from': wt('Open') - .1}]
    if idx == 11: o += [{'type': 'label', 'text': 'LEO WAS OKAY', 'pos': [.5, .12], 'color': GREEN, 'from': .2, 'to': wt('But') - .35}]
    if idx == 12: o += [{'type': 'datestamp', 'text': 'YPRES, BELGIUM · APRIL 22, 1915', 'y': .08, 'from': .1},
                        {'type': 'label', 'text': 'CHLORINE GAS', 'pos': [.5, .16], 'color': (175, 230, 80), 'from': wt('chlorine') - .1}]
    if idx == 13: o += [{'type': 'label', 'text': 'NEVER MIX CLEANERS', 'pos': [.5, .22], 'color': RED, 'from': .2, 'to': (D + PAD) - 1.4},
                        {'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'from': .6}]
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
