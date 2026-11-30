"""Animate every scene of "Leo put grapes in the microwave" over its Cycles plates (2D camera moves, cuts, sparks, plasma, diagrams).
python3 micro_anim.py <scene> [still_times...]  ->  micro/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/micro'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, GREEN, PURP = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 110, 90), (90, 255, 150), (235, 120, 255)

# where things sit in the plates (fractions of the frame), measured from the rendered stills
GRAPE_HOT = (.5, .48)          # contact point of the two grapes in grapes_macro
FORK_TIPS = [(.71, .5), (.73, .505), (.75, .51), (.77, .515)]   # the 4 tine tips in fork_macro
FRONT_WIN = (.34, .53)        # middle of the door window in front
FRONT_LCD = (.86, .4)         # the display on the front plate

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

def bolt_path(x0, y0, x1, y1, rng, n=9, amp=40):
    pth = skia.Path(); pth.moveTo(x0, y0)
    for k in range(1, n):
        f = k / n; px = x0 + (x1 - x0) * f; py = y0 + (y1 - y0) * f
        nx, ny = -(y1 - y0), (x1 - x0); L = math.hypot(nx, ny) or 1
        o = rng.uniform(-amp, amp); pth.lineTo(px + nx / L * o, py + ny / L * o)
    pth.lineTo(x1, y1); return pth

def sparks(img, T, pts, k=1.0, reach=170, big=False):
    """electric arcs crackling off sharp metal tips: jagged blue-white bolts, a hot core glow, re-drawn every 2 frames"""
    rng = np.random.default_rng(int(T * 12))
    def f(c):
        for (x, y) in pts:
            if rng.random() < .15 and not big: continue
            X, Y = W * x, H * y
            E.glow(c, X, Y, 90 if big else 60, (170, 200, 255), .9 * k)
            for j in range(4 if big else 3):
                a = rng.uniform(-2.6, -.6); r = reach * rng.uniform(.5, 1.2) * (1.6 if big else 1)
                pth = bolt_path(X, Y, X + math.cos(a) * r, Y + math.sin(a) * r, rng, 7, 16)
                c.drawPath(pth, E.P(E.C(140, 170, 255, 200 * k), 'stroke', 14, blur=10, add=True))
                c.drawPath(pth, E.P(E.C(240, 245, 255, 255 * k), 'stroke', 3.5))
            c.drawCircle(X, Y, 10, E.P(E.C(255, 255, 255, 255 * k)))
    return sk(img, f)

def plasma(img, T, x, y, k=1.0, s=1.0):
    """the grape plasma: a flickering pink-violet-white plume rising from the contact point (like the PNAS / video photos)"""
    rng = np.random.default_rng(int(T * 24))
    def f(c):
        X, Y = W * x, H * y; fl = .85 + .15 * math.sin(T * 47) + .1 * rng.random()
        E.glow(c, X, Y - 120 * s, 560 * s, (170, 60, 255), .5 * k * fl)
        for j in range(7):   # rising, wobbling lobes
            age = (T * 2.2 + j / 7) % 1
            px = X + 50 * s * math.sin(T * 9 + j * 2.1) * age; py = Y - 380 * s * age
            r = (70 + 120 * age) * s
            c.drawCircle(px, py, r, E.P(E.C(220, 70 + 60 * (1 - age), 255, 150 * k * (1 - age) * fl), blur=r * .5, add=True))
        c.drawOval(skia.Rect.MakeXYWH(X - 55 * s, Y - 230 * s, 110 * s, 240 * s), E.P(E.C(240, 150, 255, 160 * k * fl), blur=26 * s, add=True))
        c.drawCircle(X, Y, 20 * s, E.P(E.C(255, 240, 255, 255 * k), blur=6))
        for j in range(4):   # filaments
            a = -math.pi / 2 + rng.uniform(-.8, .8)
            pth = bolt_path(X, Y, X + math.cos(a) * 260 * s, Y + math.sin(a) * 260 * s, rng, 8, 22 * s)
            c.drawPath(pth, E.P(E.C(255, 160, 255, 200 * k), 'stroke', 10 * s, blur=8, add=True))
            c.drawPath(pth, E.P(E.C(255, 245, 255, 240 * k), 'stroke', 2.5))
    return sk(img, f)

def window_glow(img, T, col=(255, 170, 80), k=1.0, x=FRONT_WIN[0], y=FRONT_WIN[1], r=420):
    def f(c): E.glow(c, W * x, H * y, r, col, k * (.9 + .1 * math.sin(T * 40)))
    return sk(img, f)

def lcd(c, s, x, y, sz=170, a=1.0, blink=False, T=0.0):
    """a microwave display reading s (green 7-seg style text in a black glass box)"""
    if blink and int(T * 2) % 2: a *= .25
    f = font(sz); w = f.measureText(s)
    c.drawRoundRect(skia.Rect.MakeXYWH(x - w / 2 - 50, y - sz * .95, w + 100, sz * 1.25), 30, 30, E.P(E.C(4, 12, 9, 235)))
    c.drawRoundRect(skia.Rect.MakeXYWH(x - w / 2 - 50, y - sz * .95, w + 100, sz * 1.25), 30, 30, E.P(E.C(60, 80, 70, 255), 'stroke', 5))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*GREEN, 120 * a), blur=18, add=True))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*GREEN, 255 * a)))

def timer_card(T, u, secs_from, secs_to, base='front', label=None):
    """the countdown: the front plate blurred behind a big display ticking down"""
    img = kb(base, u, 1.18, 1.28, (.55, .45), (.56, .44))
    img = window_glow(img, T, k=.5)
    s = secs_from - (secs_from - secs_to) * clamp(u * 1.3)
    def f(c):
        v = int(math.ceil(s)); lcd(c, f'{v // 60}:{v % 60:02d}', W / 2, H * .44, 230)
        if label: text(c, label, W / 2, H * .3, 60, YEL)
    return sk(img, f)

def wave_card(T, u):
    """microwaves: a wave flipping back and forth ~2.45 billion times per second (shown in slow motion)"""
    img = bg_card('front', u, 1.15, .28)
    def f(c):
        y0 = H * .4; amp = 170; lam = W * .42
        for j, al in ((0, 1.0), (1, .25)):
            pth = skia.Path()
            for k in range(0, W + 10, 8):
                yy = y0 + amp * math.sin(2 * math.pi * (k / lam - T * .9) + j * .6) * clamp(u * 3)
                (pth.moveTo if k == 0 else pth.lineTo)(k, yy)
            c.drawPath(pth, E.P(E.C(255, 170, 80, 120 * al), 'stroke', 26, blur=14, add=True))
            c.drawPath(pth, E.P(E.C(255, 220, 150, 255 * al), 'stroke', 7))
        a2 = clamp(u * 3 - .6)
        text(c, '2,450,000,000', W / 2, H * .22, 112, YEL, a2)
        text(c, 'FLIPS EVERY SECOND', W / 2, H * .27, 56, WHITE, a2)
        a3 = clamp(u * 3 - 1.6)
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .08, H * .69, W * .84, 150), 40, 40, E.P(E.C(20, 30, 45, 220 * a3)))
        text(c, '≈ A WHOLE LIFETIME OF HEARTBEATS', W / 2, H * .69 + 64, 46, BLUE, a3)
        text(c, '...EVERY SINGLE SECOND', W / 2, H * .69 + 122, 46, WHITE, a3)
        text(c, 'SLOWED DOWN · NOT TO SCALE', W / 2, H * .955, 30, (150, 160, 170), .8)
    return sk(img, f)

def molecules(T, u):
    """water molecules (red oxygen, two white hydrogens at ~104.5 deg) twisting back and forth with the field; the food warms up"""
    heat = clamp(u * 1.4)
    img = bg_card('fork_macro', u, 1.1, .3)
    rng = np.random.default_rng(7); M_ = rng.random((14, 3))
    def f(c):
        c.drawRect(skia.Rect.MakeXYWH(0, H * .18, W, H * .5), E.P(E.C(255, 120, 30, 70 * heat), blur=60, add=True))
        for k, (x, y, ph) in enumerate(M_):
            X = W * (.12 + .76 * x); Y = H * (.22 + .42 * y)
            a = math.sin(T * (10 + 25 * heat) + ph * 6) * (.4 + 1.0 * heat) + ph * 6
            X += 10 * heat * math.sin(T * 31 + k); Y += 10 * heat * math.cos(T * 27 + k)
            for side in (-1, 1):
                b = a + side * math.radians(52)
                hx, hy = X + math.cos(b) * 58, Y + math.sin(b) * 58
                c.drawLine(X, Y, hx, hy, E.P(E.C(230, 230, 235), 'stroke', 10))
                c.drawCircle(hx, hy, 22, E.P(E.C(240, 240, 245)))
            c.drawCircle(X, Y, 36, E.P(E.C(225, 55, 55)))
            c.drawCircle(X - 10, Y - 10, 10, E.P(E.C(255, 160, 160)))
        text(c, 'WATER MOLECULES', W / 2, H * .15, 66, BLUE, clamp(u * 4))
        a = clamp(u * 3 - 1.2)
        text(c, 'SHAKING = HEAT', W / 2, H * .75, 82, (255, 160, 60), a)
        text(c, 'ILLUSTRATION', W / 2, H * .955, 30, (150, 160, 170), .8)
    return sk(img, f)

def charge_card(T, u):
    """a fork in profile; + charges flow into the 4 sharp tips and bunch up there; field lines crowd the tips; then sparks rip
    electrons (e-) off air molecules (not to scale)"""
    def f(c):
        c.clear(E.C(8, 12, 22))
        hx0, hy = W * .05, H * .45
        steel = E.P(shader=E.linear((0, hy - 40), (0, hy + 40), [E.C(210, 215, 225), E.C(120, 128, 140)]))
        c.drawRoundRect(skia.Rect.MakeLTRB(hx0 - 200, hy - 34, W * .39, hy + 34), 34, 34, steel)
        c.drawRoundRect(skia.Rect.MakeLTRB(W * .37, hy - 95, W * .45, hy + 95), 20, 20, steel)
        tips = []
        for k in range(4):
            ty = hy - 80 + k * 53
            pth = skia.Path(); pth.moveTo(W * .44, ty - 14); pth.lineTo(W * .66, ty - 7); pth.lineTo(W * .72, ty); pth.lineTo(W * .66, ty + 7); pth.lineTo(W * .44, ty + 14); pth.close()
            c.drawPath(pth, steel); tips.append((W * .72, ty))
        a1 = clamp(u * 3)
        # charges streaming along the fork and bunching at the tips
        for k in range(40):
            p = (T * .5 + k / 40) % 1; q = eout(clamp(u * 1.5))
            tx, ty = tips[k % 4]
            x = W * .02 + (tx - 20 - W * .02) * (p * (1 - q) + q * (.9 + .1 * p)); y = hy + (ty - hy) * clamp((x - W * .37) / (W * .3))
            c.drawCircle(x, y, 13, E.P(E.C(255, 90, 80, 230 * a1)))
            c.drawLine(x - 7, y, x + 7, y, E.P(E.C(255, 255, 255, 255 * a1), 'stroke', 3)); c.drawLine(x, y - 7, x, y + 7, E.P(E.C(255, 255, 255, 255 * a1), 'stroke', 3))
        # crowded field lines at the tips
        a2 = clamp(u * 3 - 1)
        for (tx, ty) in tips:
            for j in range(5):
                ang = (j - 2) * .28
                c.drawLine(tx + 6, ty, tx + math.cos(ang) * 150, ty + math.sin(ang) * 150, E.P(E.C(*YEL, 150 * a2), 'stroke', 3))
        # sparks + electrons torn off the air
        a3 = clamp(u * 3 - 1.8)
        if a3 > 0:
            rng = np.random.default_rng(int(T * 12))
            for (tx, ty) in tips:
                pth = bolt_path(tx, ty, tx + 120, ty + rng.uniform(-40, 40), rng, 6, 14)
                c.drawPath(pth, E.P(E.C(150, 180, 255, 200 * a3), 'stroke', 14, blur=10, add=True)); c.drawPath(pth, E.P(E.C(240, 245, 255, 255 * a3), 'stroke', 3))
            for k in range(10):
                p = (T * 1.2 + k / 10) % 1; x = W * .8 + 120 * p; y = hy - 140 + k * 30 + 30 * math.sin(T * 5 + k)
                c.drawCircle(x, y, 14, E.P(E.C(*BLUE, 255 * a3)))
                text(c, 'e', x, y + 9, 26, (10, 20, 40), a3)
        text(c, 'CHARGE PILES UP AT THE TIPS', W / 2, H * .22, 58, RED, a1)
        text(c, 'ELECTRONS TORN OFF THE AIR', W / 2, H * .72, 58, BLUE, a3)
        text(c, 'NOT TO SCALE', W / 2, H * .955, 30, (150, 160, 170), .8)
    return sk(dark(), f)

def rod_card(T, u):
    """a house with a lightning rod: the sharp point concentrates the field, the bolt hits the rod"""
    def f(c):
        c.clear(E.C(6, 10, 20))
        c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), E.P(shader=E.linear((0, 0), (0, H * .7), [E.C(20, 22, 45), E.C(6, 10, 20)])))
        gx = H * .74
        c.drawRect(skia.Rect.MakeLTRB(0, gx, W, H), E.P(E.C(10, 18, 14)))
        hx, hw = W * .5, W * .44
        c.drawRect(skia.Rect.MakeLTRB(hx - hw / 2, H * .55, hx + hw / 2, gx), E.P(E.C(40, 45, 60)))
        roof = skia.Path(); roof.moveTo(hx - hw / 2 - 40, H * .55); roof.lineTo(hx, H * .43); roof.lineTo(hx + hw / 2 + 40, H * .55); roof.close()
        c.drawPath(roof, E.P(E.C(55, 35, 35)))
        for k in range(2): c.drawRect(skia.Rect.MakeXYWH(hx - 130 + k * 170, H * .6, 90, 90), E.P(E.C(255, 190, 90)))
        c.drawLine(hx, H * .43, hx, H * .33, E.P(E.C(200, 205, 215), 'stroke', 9))
        tip = skia.Path(); tip.moveTo(hx - 9, H * .33); tip.lineTo(hx, H * .31); tip.lineTo(hx + 9, H * .33); tip.close(); c.drawPath(tip, E.P(E.C(220, 225, 235)))
        a = clamp(u * 2.5 - .3); rng = np.random.default_rng(int(T * 10))
        if a > 0:
            pth = bolt_path(W * .62, 0, hx, H * .31, rng, 12, 60)
            c.drawPath(pth, E.P(E.C(160, 180, 255, 220 * a), 'stroke', 30, blur=22, add=True)); c.drawPath(pth, E.P(E.C(245, 248, 255, 255 * a), 'stroke', 7))
            E.glow(c, hx, H * .31, 160, (190, 210, 255), a)
        text(c, 'SHARP POINT', W * .76, H * .3, 52, YEL, clamp(u * 3))
        E.arrow(c, W * .7, H * .31, hx + 30, H * .315, 8, YEL, clamp(u * 3))
        text(c, 'LIGHTNING ROD', W / 2, H * .17, 80, WHITE, clamp(u * 3 - .2))
    return sk(dark(), f)

def resonator_card(T, u):
    """two grapes: microwaves bounce around inside each one and build up (like sound in a flute)"""
    img = bg_card('grapes_macro', u, 1.1, .3)
    def f(c):
        cy = H * .45; r = 230
        for k, cx in enumerate((W * .5 - r + 6, W * .5 + r - 6)):
            c.drawCircle(cx, cy, r, E.P(E.C(90, 150, 30, 230)))
            c.drawCircle(cx, cy, r, E.P(E.C(170, 230, 90), 'stroke', 6))
            for j in range(4):   # standing-wave rings pulsing inside
                rr = r * (.25 + .2 * j) * (1 + .06 * math.sin(T * 8 + j * 1.5))
                c.drawCircle(cx, cy, rr, E.P(E.C(255, 200, 90, 200 * clamp(u * 3) * (1 - j * .18)), 'stroke', 7, blur=2))
            for j in range(6):   # microwave rays bouncing inside
                ang = T * 1.5 + j * 1.05 + k
                p0 = (cx + r * .92 * math.cos(ang), cy + r * .92 * math.sin(ang)); p1 = (cx + r * .92 * math.cos(ang + 2.3), cy + r * .92 * math.sin(ang + 2.3))
                c.drawLine(*p0, *p1, E.P(E.C(255, 170, 80, 120 * clamp(u * 3)), 'stroke', 4, add=True))
        text(c, 'EACH GRAPE TRAPS THE WAVES', W / 2, H * .2, 58, YEL, clamp(u * 3))
        # flute icon + sound waves
        a = clamp(u * 3 - 1.2)
        fy = H * .73
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .18, fy - 22, W * .5, 44), 22, 22, E.P(E.C(200, 200, 210, 255 * a)))
        for k in range(5): c.drawCircle(W * .3 + k * 70, fy, 9, E.P(E.C(40, 40, 50, 255 * a)))
        for k in range(3):
            rr = 50 + k * 45 + 20 * ((T * 1.5) % 1)
            c.drawArc(skia.Rect.MakeXYWH(W * .68 - rr, fy - rr, rr * 2, rr * 2), -50, 100, False, E.P(E.C(*BLUE, 255 * a * (1 - k * .25)), 'stroke', 6))
        text(c, 'LIKE A FLUTE TRAPS SOUND', W / 2, H * .82, 52, BLUE, a)
        text(c, 'ILLUSTRATION', W / 2, H * .955, 30, (150, 160, 170), .8)
    return sk(img, f)

def hotspot_card(T, u):
    """zoom on the contact point: field lines from both grapes funnel into a tiny glowing spot ~2 mm wide"""
    def f(c):
        c.clear(E.C(6, 10, 16))
        z = 1 + 1.2 * eout(clamp(u * 1.2)); r = 330 * z; cy = H * .45
        for cx in (W * .5 - r + 4 * z, W * .5 + r - 4 * z):
            c.drawCircle(cx, cy, r, E.P(shader=E.radial(cx - r * .3, cy - r * .3, r * 1.3, [E.C(140, 200, 70), E.C(50, 100, 15)])))
        a = clamp(u * 3)
        for j in range(12):   # field lines converging on the contact point
            ang = (j / 12) * 2 * math.pi; R0 = 520
            sx, sy = W / 2 + math.cos(ang) * R0, cy + math.sin(ang) * R0 * .8
            p = (T * 1.4 + j / 12) % 1
            c.drawLine(sx, sy, W / 2, cy, E.P(E.C(*YEL, 90 * a), 'stroke', 4))
            c.drawCircle(sx + (W / 2 - sx) * p, sy + (cy - sy) * p, 12, E.P(E.C(255, 230, 120, 255 * a)))
        k = clamp(u * 2.5 - .6)
        E.glow(c, W / 2, cy, 160, (255, 160, 255), k * (.8 + .2 * math.sin(T * 30)))
        c.drawCircle(W / 2, cy, 26, E.P(E.C(255, 255, 255, 255 * k)))
        b = clamp(u * 3 - 1.4)
        E.arrow(c, W * .3, H * .66, W * .47, cy + 40, 10, WHITE, b)
        text(c, 'HOT SPOT ~2 MM', W * .32, H * .7, 60, WHITE, b)
        text(c, '≈ THE THICKNESS OF A NICKEL', W / 2, H * .77, 52, YEL, clamp(u * 3 - 2))
        text(c, 'ILLUSTRATION · NOT TO SCALE', W / 2, H * .955, 30, (150, 160, 170), .8)
    return sk(dark(), f)

def beads_card(T, u):
    """2019 study: whole grapes and beads of salty water gel both made plasma, as long as two were touching"""
    img = bg_card('grapes_macro', u, 1.15, .25)
    def f(c):
        cy = H * .3
        for k, (cx, col, lab) in enumerate(((W * .28, (110, 170, 40), 'GRAPES'), (W * .72, (90, 170, 255), 'WATER BEADS'))):
            a = clamp(u * 3 - k * .7)
            for s in (-1, 1):
                c.drawCircle(cx + s * 78, cy, 80, E.P(E.C(*col, 235 * a)))
                c.drawCircle(cx + s * 78 - 25, cy - 25, 18, E.P(E.C(255, 255, 255, 120 * a)))
            pk = a * (.8 + .2 * math.sin(T * 35 + k))
            E.glow(c, cx, cy - 40, 170, (220, 110, 255), pk)
            c.drawOval(skia.Rect.MakeXYWH(cx - 30, cy - 160, 60, 160), E.P(E.C(255, 220, 255, 220 * pk), blur=14, add=True))
            text(c, lab, cx, cy + 160, 58, col, a)
        b = clamp(u * 3 - 1.6)
        text(c, 'BOTH MAKE PLASMA', W / 2, H * .47, 72, PURP, b)
        text(c, '...WHEN TWO ARE TOUCHING', W / 2, H * .515, 50, WHITE, b)
        text(c, 'KHATTAK, BIANUCCI & SLEPKOV · PNAS 2019', W / 2, H * .955, 30, (160, 170, 185), .9)
    return sk(img, f)

def interlock_card(img, u):
    """two door switches clicking OFF + 'microwaves stop' (drawn over the door-open plate)"""
    def f(c):
        for k in range(2):
            a = clamp(u * 3 - k * .5); x = W * (.33 + k * .34); y = H * .25
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 120, y - 70, 240, 140), 30, 30, E.P(E.C(15, 20, 30, 230 * a)))
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 120, y - 70, 240, 140), 30, 30, E.P(E.C(*GREEN, 255 * a), 'stroke', 5))
            on = clamp(u * 3 - k * .5 - .4) < .5
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 70, y - 30, 140, 60), 30, 30, E.P(E.C(60, 70, 80, 255 * a)))
            c.drawCircle(x + (35 if on else -35), y, 26, E.P(E.C(*(GREEN if on else RED), 255 * a)))
            text(c, f'SWITCH {k + 1}: ' + ('ON' if on else 'OFF'), x, y + 115, 40, WHITE, a)
    return sk(img, f)

def scale_labels(img, u):
    def f(c):
        a = clamp(u * 3)
        c.drawLine(W * .1, H * .355, W * .1, H * .655, E.P(E.C(*YEL, 255 * a), 'stroke', 6))
        for yy in (H * .355, H * .655): c.drawLine(W * .07, yy, W * .13, yy, E.P(E.C(*YEL, 255 * a), 'stroke', 6))
        text(c, '1947 STYLE', W * .25, H * .33, 46, WHITE, a)
        text(c, 'MODERN', W * .86, H * .53, 40, WHITE, clamp(u * 3 - 1))
        text(c, '1.8 M PERSON', W * .5, H * .69, 40, BLUE, clamp(u * 3 - 1.5))
        text(c, 'ILLUSTRATION', W / 2, H * .955, 30, (150, 160, 170), .8)
    return sk(img, f)

# ---------------------------------------------------------------- scenes (23 lines)
def hook_frame(t, T, z0=1.35, z1=1.25):
    """grapes_macro with full plasma (also the loop target)"""
    img = kb('grapes_macro', t / 1.2, z0, z1, (.5, .5), (.5, .5), im=plate('grapes_macro') * .55); p = kbpt(GRAPE_HOT, t / 1.2, z0, z1)
    return plasma(img, T, p[0], p[1], 1.0, 1.15)

def S0(t, T):
    c = 1.15
    if t < c: return shake(flash(hook_frame(t, T), t + .2, 90, 6, (1, .8, 1)), t, 18, 2.0)
    u = t - c
    img = kb('front', u / 1.6, 1.25, 1.35, (.45, .52), (.43, .52))
    return whip(jitter(window_glow(img, T, (230, 110, 255), 1.0), T, 3), u)

def S1(t, T):
    c = wt('plate') - .15
    if t < c: return motes(window_glow(kb('wide', t / c, 1.0, 1.12, (.5, .5), (.47, .48)), T, (255, 170, 80), .35, .76, .47, 200), T, .8)
    u = t - c
    return whip(motes(kb('fork_macro', u / 2, 1.05, 1.15, (.5, .5), (.53, .5)), T, .5), u)

def S2(t, T):
    c = wt('What') - .15
    if t < c: return ptalk('cu_leo', t, t / (D + PAD), 1.02, 1.1, (.5, .42), (.5, .4), .01)
    u = t - c
    return whip(timer_card(T, u / 3, 60, 59), u)

def S3(t, T):
    c = 1.3
    if t < c: return whip(window_glow(kb('front', t / c, 1.0, 1.1, (.5, .5), (.45, .52)), T, k=.6), t)
    return whip(wave_card(T, clamp((t - c) / 2.8)), t - c)

def S4(t, T):
    c = wt('shaking') - .2
    if t < c: return molecules(T, clamp(t / (c + 1)) * .5)
    return molecules(T, .5 + clamp((t - c) / 1.5) * .5)

def S5(t, T):
    c = wt('fork') - .15
    if t < c: return timer_card(T, t / c * .5, 41, 40, label='40 SECONDS LEFT')
    u = t - c; z = (1.0, 1.12)
    img = kb('fork_macro', u / 2.2, *z, (.6, .5), (.66, .5)); tips = [kbpt(p, u / 2.2, *z, (.6, .5), (.66, .5)) for p in FORK_TIPS]
    return whip(shake(flash(sparks(img, T, tips, 1.0), u, 140, 8, (.8, .9, 1)), u, 12, 3), u)

def S6(t, T): return shake(ptalk('cu_mia', t, t / (D + PAD), 1.04, 1.14, (.5, .43), (.5, .41), .012), t, 7, 2)

def S7(t, T):
    c = .9
    if t < c:
        img = kb('fork_macro', t / c, 1.25, 1.35, (.7, .5), (.72, .5)); tips = [kbpt(p, t / c, 1.25, 1.35, (.7, .5), (.72, .5)) for p in FORK_TIPS]
        return sparks(img, T, tips, .9)
    return whip(charge_card(T, clamp((t - c) / 3.0)), t - c)

def S8(t, T):
    c = wt('Sharp') - .15
    if t < c:
        img = kb('fork_macro', t / c, 1.1, 1.2, (.66, .5), (.7, .5)); tips = [kbpt(p, t / c, 1.1, 1.2, (.66, .5), (.7, .5)) for p in FORK_TIPS]
        return shake(flash(sparks(img, T, tips, 1.0, big=True), t, 100, 6), t, 10, 2)
    return whip(rod_card(T, clamp((t - c) / 1.8)), t - c)

def S9(t, T): return shake(ptalk('cu_kai', t, t / (D + PAD), 1.05, 1.16, (.5, .43), (.5, .4), .012), t, 8, 3)

def S10(t, T):
    c = wt('Microwaves') - .15
    if t < c: return interlock_card(kb('door_open', t / (D + PAD), 1.0, 1.1, (.5, .5), (.47, .47)), clamp(t / 1.6))
    u = t - c
    return whip(kb('front', u / 2.5, 1.1, 1.2, (.45, .5), (.45, .5), im=plate('front') * .55), u)

def S11(t, T):
    c = wt('wilder') - .25
    if t < c: return ptalk('cu_leo', t, t / c, 1.12, 1.18, (.5, .42), (.5, .4), .01)
    u = t - c
    return whip(kb('grapes_macro', u / 2, 1.0, 1.08, (.5, .5), (.5, .49)), u)

def S12(t, T):
    return timer_card(T, t / (D + PAD), 10, 9, label='TWO GRAPES')

def S13(t, T): return shake(ptalk('cu_mia', t, t / (D + PAD), 1.15, 1.25, (.5, .42), (.5, .41), .014), t, 12, 2.5)

def S14(t, T):
    c = .9
    if t < c:
        img = kb('grapes_macro', t / c, 1.12, 1.25, (.5, .5), (.5, .5), im=plate('grapes_macro') * .7); p = kbpt(GRAPE_HOT, t / c, 1.12, 1.25)
        return plasma(img, T, p[0], p[1], clamp(t / c) * .35, .6)
    return whip(resonator_card(T, clamp((t - c) / 3.0)), t - c)

def S15(t, T): return hotspot_card(T, clamp(t / (D * .85)))

def S16(t, T):
    c = wt('plasma') - .2
    if t < c:
        img = kb('grapes_macro', t / c, 1.2, 1.35, (.5, .5), (.5, .5)); p = kbpt(GRAPE_HOT, t / c, 1.2, 1.35)
        return plasma(img, T, p[0], p[1], .25 + .3 * clamp(t / c), .8)
    u = t - c
    if u < 1.6: return whip(shake(flash(hook_frame(u * .5, T, 1.25, 1.15), u, 80, 6, (1, .8, 1)), u, 16, 2.5), u)
    return whip(jitter(window_glow(kb('front', (u - 1.6) / 2, 1.0, 1.08, (.45, .52), (.44, .52)), T, (230, 110, 255), 1.0), T, 2), u - 1.6)

def S17(t, T): return beads_card(T, clamp(t / (D * .7)))

def S18(t, T):
    img = kb('front', t / (D + PAD), 1.05, 1.22, (.45, .48), (.43, .4))
    img = window_glow(img, T, (230, 110, 255), .8, FRONT_WIN[0], FRONT_WIN[1] - .05, 300)
    def f(c):
        a = clamp(t * 2 - .6)
        E.glow(c, W * .4, H * .36, 200, (255, 90, 40), a * (.7 + .3 * math.sin(T * 20)))
    return jitter(sk(img, f), T, 2)

def S19(t, T): return ptalk('cu_kai_smirk', t, t / (D + PAD), 1.02, 1.1, (.5, .43), (.5, .41), .01)

def S20(t, T):
    c = wt('candy') - .2
    if t < c: return motes(kb('lab', t / c, 1.0, 1.08, (.52, .5), (.58, .47)), T, .8)
    u = t - c
    return whip(motes(kb('lab', u / 3, 1.4, 1.55, (.36, .55), (.34, .56)), T, .8), u)

def S21(t, T):
    c = wt('weighed') - .2
    img = kb('radarange', t / (D + PAD), 1.0, 1.08, (.5, .5), (.42, .5))
    return scale_labels(img, clamp(t / 1.8))

def S22(t, T):
    end = (D + PAD) - 1.5
    if t < end * .5: return motes(window_glow(kb('wide', t / end, 1.08, 1.2, (.5, .5), (.46, .47)), T, (255, 170, 80), .35, .76, .47, 200), T, .8)
    if t < end:
        u = (t - end * .5) / (end * .5)
        img = kb('grapes_macro', u, 1.0, 1.3, (.5, .5), (.5, .5), im=plate('grapes_macro') * (1 - .45 * u)); p = kbpt(GRAPE_HOT, u, 1.0, 1.3)
        return whip(plasma(img, T, p[0], p[1], .3 + .7 * u, .8 + .3 * u), t - end * .5)
    return whip(hook_frame(0, T), t - end)    # loop: the first frame again

# ---------------------------------------------------------------- overlays
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'HIS GRAPES MADE|A FIREBALL', 'y': .11}]
    if idx == 1: o += [{'type': 'datestamp', 'text': "LEO'S KITCHEN · 12:00 AM", 'y': .08, 'from': .1}]
    if idx == 3: o += [{'type': 'badge', 'value': '2.45', 'unit': 'BILLION / SECOND', 'pos': [.5, .1], 'from': 1.4, 'size': 66}]
    if idx == 5: o += [{'type': 'label', 'text': 'SPARKS!', 'pos': [.5, .12], 'color': BLUE, 'from': wt('spark') - .05}]
    if idx == 6: o += [{'type': 'label', 'text': 'METAL REFLECTS MICROWAVES', 'pos': [.5, .12], 'color': YEL, 'from': .4}]
    if idx == 10: o += [{'type': 'label', 'text': 'DOOR OPEN = MICROWAVES OFF', 'pos': [.5, .12], 'color': GREEN, 'from': wt('Microwaves') - .1}]
    if idx == 12: o += [{'type': 'label', 'text': 'TOUCHING', 'pos': [.5, .12], 'color': YEL, 'from': .3}]
    if idx == 13: o += [{'type': 'label', 'text': "DON'T TRY THIS", 'pos': [.5, .12], 'color': RED, 'from': .1}]
    if idx == 16: o += [{'type': 'label', 'text': 'PLASMA', 'pos': [.5, .13], 'color': PURP, 'from': wt('plasma') - .1, 'size': 1.4}]
    if idx == 17: o += [{'type': 'datestamp', 'text': 'PNAS · 2019', 'y': .08, 'from': .1}]
    if idx == 18: o += [{'type': 'label', 'text': 'IT CAN MELT A HOLE', 'pos': [.5, .12], 'color': RED, 'from': .3},
                        {'type': 'label', 'text': 'IN THE MICROWAVE', 'pos': [.5, .17], 'color': WHITE, 'from': .6}]
    if idx == 20: o += [{'type': 'datestamp', 'text': 'RAYTHEON · USA · 1940s', 'y': .08, 'from': .1},
                        {'type': 'label', 'text': 'PERCY SPENCER', 'pos': [.5, .17], 'color': YEL, 'from': .3},
                        {'type': 'label', 'text': 'A MELTED CANDY BAR', 'pos': [.5, .22], 'color': WHITE, 'from': wt('candy') - .1}]
    if idx == 21: o += [{'type': 'badge', 'value': '~6', 'unit': 'FEET TALL', 'pos': [.5, .1], 'from': .4, 'size': 66},
                        {'type': 'badge', 'value': '750', 'unit': 'POUNDS', 'pos': [.5, .16], 'from': wt('weighed') - .1, 'size': 66}]
    if idx == 22: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'from': .2}]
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
