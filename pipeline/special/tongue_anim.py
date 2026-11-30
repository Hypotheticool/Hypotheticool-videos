"""Animate every scene of "Leo's tongue froze to the pole" over its Cycles plates (2D camera moves, cuts, snow, breath, bubbles, diagrams).
python3 tongue_anim.py <scene> [still_times...]  ->  tongue/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/tongue'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 110, 90)

def wt(word, line=None, end=False):
    """local scene time (s) when `word` is spoken in this scene's line"""
    ln = E.shown(CFG['lines'][idx if line is None else line]); words = ln.split()
    clip = D - E.lead(idx) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return XF + E.lead(idx) + tt[k][1 if end else 0]
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
PL = {}
def plate(name):
    """load a plate, upscale, and grade it into the video's palette: deep teal shadows, warm highlights, a touch darker"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32); lum = im.mean(2, keepdims=True) / 255
        im = im * .86 + (1 - lum) * np.float32([26, 14, 0]) * .9 - 4     # BGR: teal into the shadows
        im = im * (.92 + .08 * lum) * VIGM
        PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=3.0):
    a = amp * math.exp(-t * decay)
    if a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def shiver(img, T, amp=3): return shift(img, amp * math.sin(T * 90), amp * .6 * math.cos(T * 77))
def talk(t, amp=.006): return 1 + amp * (math.sin(t * 17) * .6 + math.sin(t * 11) * .4)

def ptalk(name, t, u, z0, z1, c0=(.5, .5), c1=(.5, .5), amp=.007, snowk=.8):
    img = kb(name, u, z0, z1, c0, c1)
    img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, talk(t, amp)), (W, H), borderMode=cv2.BORDER_REFLECT)
    return snow(img, t, snowk)

rng = np.random.default_rng(5); FL = rng.random((220, 4))
def snow(img, T, k=1.0, vy=60):
    """falling snowflakes, two depths (big blurred near ones, small far ones)"""
    if k <= 0: return img
    lay = np.zeros_like(img)
    for x, y, s, b in FL:
        px = int((x * W + math.sin(T * .8 + y * 11) * 30 + T * 12) % W)
        py = int((y * H + T * vy * (.4 + s)) % H)
        r = 1 + int(s * s * 6); v = (.35 + .65 * b) * k
        cv2.circle(lay, (px, py), r, (235 * v, 240 * v, 245 * v), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.6)

def whip(img, t, dur=.12, vertical=False):
    if t >= dur: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)

def flash(img, t, k=220, decay=7): return img + k * math.exp(-max(t, 0) * decay)
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img
def grade(img, mul=(1, 1, 1), add=0.0): return img * np.float32(mul)[None, None, :] + add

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

# ---------------------------------------------------------------- effects
def breath(img, T, x, y, k=1.0, fast=False):
    """frosty breath puffs from a mouth at (x, y) (fractions): soft white clouds that drift up and fade; fast = gasping"""
    per = .45 if fast else 1.3
    def f(c):
        for j in range(3):
            age = ((T / per + j / 3) % 1.0)
            r = 30 + 160 * age; a = (1 - age) ** 1.5 * .55 * k
            c.drawCircle(W * x + 60 * age + 20 * math.sin(T * 3 + j), H * y - 120 * age, r, E.P(E.C(230, 238, 245, 255 * a), blur=r * .45))
    return sk(img, f)

BUB = np.random.default_rng(3).random((70, 4))
def bubbles(img, T, cx=.5, spread=.35, k=1.0, top=.0):
    def f(c):
        for x, y, s, ph in BUB:
            px = W * (cx + (x - .5) * spread * 2) + 18 * math.sin(T * 3 + ph * 9)
            py = H - ((y * H + T * (260 + 300 * s)) % (H * (1 - top)))
            r = 4 + 14 * s * s
            c.drawCircle(px, py, r, E.P(E.C(210, 240, 250, 170 * k), 'stroke', 2.5))
            c.drawCircle(px - r * .35, py - r * .35, r * .25, E.P(E.C(255, 255, 255, 200 * k)))
    return sk(img, f)

def rays(img, T, x, y, k=1.0, spread=.25):
    """god rays falling from a bright point (the hole) into murky water"""
    def f(c):
        for j in range(7):
            a = (j - 3) * spread / 3 + .05 * math.sin(T * .7 + j)
            pth = skia.Path(); pth.moveTo(W * x - 30, H * y); pth.lineTo(W * x + 30, H * y)
            pth.lineTo(W * x + math.sin(a) * H + 160, H * y + H); pth.lineTo(W * x + math.sin(a) * H - 160, H * y + H); pth.close()
            c.drawPath(pth, E.P(E.C(255, 220, 160, 26 * k * (.6 + .4 * math.sin(T * 1.3 + j * 2))), blur=40, add=True))
    return sk(img, f)

CR = np.random.default_rng(11)
CRACKS = []
for j in range(9):
    a = j / 9 * 2 * math.pi + CR.uniform(-.25, .25); pts = [(0.0, 0.0)]; r = 0.0
    for s in range(7):
        r += CR.uniform(40, 90); a += CR.uniform(-.35, .35); pts.append((math.cos(a) * r, math.sin(a) * r * .45))
    CRACKS.append(pts)
def cracks(img, u, x, y, k=1.0, scale=1.0):
    """white fracture lines spreading out from (x, y) across the ice (perspective-squashed), u = growth 0..1"""
    def f(c):
        for pts in CRACKS:
            n = 1 + int(u * (len(pts) - 1)); pth = skia.Path(); pth.moveTo(W * x, H * y)
            for px, py in pts[1:n + 1]: pth.lineTo(W * x + px * scale, H * y + py * scale)
            c.drawPath(pth, E.P(E.C(140, 210, 255, 140 * k), 'stroke', 9, blur=6, add=True))
            c.drawPath(pth, E.P(E.C(235, 248, 255, 255 * k), 'stroke', 3))
    return sk(img, f)

SPL = np.random.default_rng(13).random((60, 4))
def splash(img, t, x, y, k=1.0):
    """water and ice chips thrown up and falling back"""
    def f(c):
        for a_, v, s, ph in SPL:
            age = clamp(t * (.9 + .5 * ph) + .08 * ph)
            ang = -math.pi / 2 + (a_ - .5) * 2.0; sp = 1000 + 1500 * v
            px = W * x + math.cos(ang) * sp * age * .5; py = H * y + math.sin(ang) * sp * age * .6 + 1500 * age * age
            al = (1 - age) * k
            if s > .6: c.drawRect(skia.Rect.MakeXYWH(px, py, 26 + 34 * s, 18 + 20 * s), E.P(E.C(225, 242, 252, 240 * al)))
            else: c.drawOval(skia.Rect.MakeXYWH(px, py, 14 + 20 * s, 22 + 34 * s), E.P(E.C(205, 232, 248, 230 * al), blur=2))
        E.glow(c, W * x, H * y, 200, (200, 235, 255), .5 * k * (1 - clamp(t * 2)))
    return sk(img, f)


# ---------------------------------------------------------------- 2D cards / diagrams
def bg_card(name, T, u, z=1.15, dark=.35, s=10):
    return blur(kb(name, u, z, z + .06), s) * dark

PINK, STEEL, ICEC, HEAT = (235, 120, 135), (150, 160, 172), (210, 240, 255), (255, 140, 50)

def droplet(T, u):
    """a big drop of spit: over 99% water (fills up), the rest = a sliver of salts, proteins, enzymes"""
    img = bg_card('stuck_cu', T, u, 1.2, .3)
    def f(c):
        cx, cy, R = W / 2, H * .43, 230
        pth = skia.Path(); pth.moveTo(cx, cy - R * 1.9)
        pth.cubicTo(cx + R * .9, cy - R * .8, cx + R, cy - R * .2, cx + R, cy + R * .1)
        pth.cubicTo(cx + R, cy + R * .7, cx + R * .55, cy + R, cx, cy + R)
        pth.cubicTo(cx - R * .55, cy + R, cx - R, cy + R * .7, cx - R, cy + R * .1)
        pth.cubicTo(cx - R, cy - R * .2, cx - R * .9, cy - R * .8, cx, cy - R * 1.9); pth.close()
        c.drawPath(pth, E.P(E.C(20, 40, 60, 230)))
        fill = eout(clamp(u * 1.6)) * .99
        top = cy + R - fill * (R * 2.9)
        c.save(); c.clipPath(pth, doAntiAlias=True)
        c.drawRect(skia.Rect.MakeLTRB(cx - R * 1.2, top + 8 * math.sin(T * 4), cx + R * 1.2, cy + R), E.P(shader=E.linear((0, top), (0, cy + R), [E.C(120, 200, 255), E.C(40, 110, 200)])))
        c.drawRect(skia.Rect.MakeLTRB(cx - R * 1.2, cy - R * 1.95, cx + R * 1.2, cy - R * 1.88), E.P(E.C(255, 210, 120, 255 * clamp(u * 3 - 1.5))))
        c.restore()
        c.drawPath(pth, E.P(E.C(220, 245, 255), 'stroke', 8))
        c.drawCircle(cx - R * .45, cy - R * .2, 40, E.P(E.C(255, 255, 255, 120), blur=10))
        text(c, f'{min(99, int(fill * 100))}%+', cx, cy + 40, 150, WHITE, clamp(u * 3))
        text(c, 'WATER', cx, cy + 130, 64, BLUE, clamp(u * 3))
        text(c, 'SALTS + PROTEINS: <1%', cx, cy - R * 2.05, 40, (255, 210, 120), clamp(u * 3 - 1.5))
    return snow(sk(img, f), T, .3)

def heatflow(T, u, freeze=0.0):
    """side cross-section (not to scale): tongue | layer of spit | steel. Heat streams out of the tongue into the metal fast;
    blood brings heat back slower; the spit layer turns to ice"""
    def f(c):
        c.clear(E.C(8, 14, 22))
        x0, x1, y0, y1 = W * .06, W * .94, H * .27, H * .52
        c.drawRoundRect(skia.Rect.MakeLTRB(x0, y0, W * .44, y1), 60, 60, E.P(shader=E.linear((x0, 0), (W * .44, 0), [E.C(180, 70, 85), E.C(240, 125, 140)])))
        for k in range(18):   # taste-bud bumps on the tongue surface
            c.drawCircle(W * .44 - 6, y0 + 40 + k * (y1 - y0 - 80) / 17, 9, E.P(E.C(250, 160, 170)))
        lay = skia.Rect.MakeLTRB(W * .44, y0, W * .52, y1)
        col = [int(a + (b - a) * freeze) for a, b in zip((90, 170, 240), (230, 245, 255))]
        c.drawRect(lay, E.P(E.C(*col, 230)))
        if freeze > 0:
            for k in range(26):
                yy = y0 + 20 + k * (y1 - y0 - 40) / 25; xx = W * .48 + 18 * math.sin(k * 2.3)
                s = 10 * freeze
                for a in range(3):
                    ang = a * math.pi / 3
                    c.drawLine(xx - s * math.cos(ang), yy - s * math.sin(ang), xx + s * math.cos(ang), yy + s * math.sin(ang), E.P(E.C(255, 255, 255, 220 * freeze), 'stroke', 2.5))
        c.drawRect(skia.Rect.MakeLTRB(W * .52, y0 - 40, x1, y1 + 40), E.P(shader=E.linear((W * .52, 0), (x1, 0), [E.C(170, 180, 192), E.C(95, 104, 116)])))
        # heat dots: out of the tongue into the metal (fast, many)
        for k in range(36):
            p = (T * 1.4 + k / 36) % 1; yy = y0 + 30 + (k * 37 % 100) / 100 * (y1 - y0 - 60)
            xx = W * .36 + p * W * .55; a = 1 - p
            c.drawCircle(xx, yy, 26, E.P(E.C(*HEAT, 120 * a * clamp(u * 3)), blur=14, add=True)); c.drawCircle(xx, yy, 13, E.P(E.C(255, 200, 120, 255 * a * clamp(u * 3))))
        # blood bringing heat back (slow, few)
        for k in range(6):
            p = (T * .35 + k / 6) % 1; yy = y0 + 50 + k * (y1 - y0 - 100) / 5
            c.drawCircle(W * .06 + p * W * .3, yy, 18, E.P(E.C(255, 60, 60, 240 * clamp(u * 3 - 1))))
        text(c, 'TONGUE', W * .25, y0 - 40, 62, PINK, clamp(u * 4))
        text(c, 'SPIT', W * .48, y1 + 70, 44, BLUE, clamp(u * 4))
        text(c, 'STEEL', W * .74, y0 - 60, 62, STEEL, clamp(u * 4))
        text(c, 'HEAT RUSHES INTO THE METAL', W / 2, H * .13, 60, YEL, clamp(u * 3 - .3))
        E.arrow(c, W * .25, H * .16, W * .8, H * .16, 14, YEL, clamp(u * 3 - .3))
        text(c, 'BLOOD CAN\'T REFILL IT FAST ENOUGH', W / 2, H * .76, 50, RED, clamp(u * 3 - 1.2))
        text(c, 'NOT TO SCALE', W / 2, H * .96, 30, (150, 160, 170), .8)
    return sk(np.zeros((H, W, 3), np.float32), f)

def grip(T, u):
    """zoomed into the metal surface: tiny bumps and pits; the spit fills them and freezes into ice that locks in (not to scale)"""
    def f(c):
        c.clear(E.C(8, 14, 22))
        base = H * .55; r = np.random.default_rng(2); xs = np.linspace(-20, W + 20, 26); ys = base + r.uniform(-120, 120, 26)
        surf = skia.Path(); surf.moveTo(-20, H)
        for x, y in zip(xs, ys): surf.lineTo(x, y)
        surf.lineTo(W + 20, H); surf.close()
        c.drawPath(surf, E.P(shader=E.linear((0, base - 60), (0, H), [E.C(175, 185, 196), E.C(70, 78, 90)])))
        fill = eout(clamp(u * 1.5))
        top = base - 170
        wat = skia.Path(); wat.moveTo(-20, top - 30 * (1 - fill))
        wat.lineTo(W + 20, top - 30 * (1 - fill)); 
        for x, y in reversed(list(zip(xs, ys))): wat.lineTo(x, y)
        wat.close()
        fr = clamp(u * 2 - .7)
        col = [int(a + (b - a) * fr) for a, b in zip((90, 170, 240), (225, 242, 255))]
        c.drawPath(wat, E.P(E.C(*col, 200)))
        c.drawRect(skia.Rect.MakeLTRB(-20, top - 260, W + 20, top - 30 * (1 - fill)), E.P(shader=E.linear((0, top - 260), (0, top), [E.C(190, 70, 85), E.C(240, 125, 140)])))
        if fr > 0:
            for k in range(40):
                xx = (k * 53) % W; yy = top + 10 + (k * 29) % 70
                s = 12 * fr
                for a in range(3):
                    ang = a * math.pi / 3 + k
                    c.drawLine(xx - s * math.cos(ang), yy - s * math.sin(ang), xx + s * math.cos(ang), yy + s * math.sin(ang), E.P(E.C(255, 255, 255, 230 * fr), 'stroke', 3))
        text(c, 'TONGUE', W / 2, top - 300, 54, PINK, clamp(u * 4))
        text(c, 'METAL (ZOOMED IN)', W / 2, H * .8, 50, STEEL, clamp(u * 4))
        text(c, 'SPIT' if fr < .3 else 'ICE', W * .5, top + 75, 72, ICEC if fr >= .3 else BLUE, clamp(u * 3 - .5))
        text(c, 'LOCKED INTO EVERY BUMP', W / 2, H * .18, 58, YEL, fr)
        text(c, 'NOT TO SCALE', W / 2, H * .96, 30, (150, 160, 170), .8)
    return sk(np.zeros((H, W, 3), np.float32), f)

def tongues(T, u, torn=0.0):
    """84 pig-tongue samples (7 x 12 grid) appear; then 45 of 84 (54%) turn red = torn"""
    img = bg_card('lab', T, u, 1.15, .3, 8)
    n_show = int(84 * eout(clamp(u * 1.6))); n_red = int(round(45 * clamp(torn)))
    def f(c):
        cols, rows = 7, 12; cw, ch = W * .11, H * .042; x0 = W / 2 - cols * cw / 2 + cw / 2; y0 = H * .27
        for k in range(84):
            if k >= n_show: break
            cx = x0 + (k % cols) * cw; cy = y0 + (k // cols) * ch
            red = k < n_red
            col = (255, 70, 60) if red else PINK
            c.drawRoundRect(skia.Rect.MakeXYWH(cx - 42, cy - 16, 84, 32), 16, 16, E.P(E.C(*col)))
            c.drawLine(cx - 20, cy, cx + 20, cy, E.P(E.C(150, 50, 60), 'stroke', 3))
            if red:
                c.drawLine(cx + 8, cy - 18, cx - 2, cy + 18, E.P(E.C(40, 10, 10), 'stroke', 5))
        text(c, f'{n_show}', W / 2, H * .23, 110, WHITE, clamp(u * 4))
        if torn > 0: text(c, f'TORN: {n_red} OF 84', W / 2, H * .84, 70, RED, clamp(torn * 3))
    return sk(img, f)

def thermometer(T, u):
    """Fahrenheit scale 0-40 F: the tearing danger zone 5-23 F (-15 to -5 C, NTNU study), spit freezes at 32 F, Leo's bus stop = 18 F"""
    def f(c):
        c.clear(E.C(8, 14, 22))
        x = W * .3; top = H * .14; bot = H * .5
        def yv(tf): return bot - tf / 40 * (bot - top)
        c.drawRoundRect(skia.Rect.MakeLTRB(x - 46, top - 30, x + 46, bot + 40), 46, 46, E.P(E.C(210, 225, 235, 60)))
        c.drawCircle(x, bot + 70, 90, E.P(E.C(90, 180, 255)))
        lv = 18 + 14 * (1 - eout(clamp(u * 1.5)))
        c.drawRect(skia.Rect.MakeLTRB(x - 26, yv(lv), x + 26, bot + 40), E.P(E.C(90, 180, 255)))
        a = clamp(u * 3 - .3)
        c.drawRect(skia.Rect.MakeLTRB(x + 110, yv(23), W * .93, yv(5)), E.P(E.C(255, 70, 60, 90 * a)))
        c.drawRect(skia.Rect.MakeLTRB(x + 110, yv(23), W * .93, yv(5)), E.P(E.C(255, 90, 70, 255 * a), 'stroke', 5))
        text(c, 'WORST FOR TEARING', W * .66, yv(23) - 24, 50, RED, a)
        text(c, '5–23°F  (−15 to −5°C)', W * .66, yv(5) + 56, 42, WHITE, a)
        for tf in range(0, 41, 5):
            c.drawLine(x + 55, yv(tf), x + 95, yv(tf), E.P(E.C(200, 210, 220), 'stroke', 4)); text(c, f'{tf}', x - 110, yv(tf) + 14, 40, (200, 210, 220))
        c.drawLine(x + 55, yv(32), W * .93, yv(32), E.P(E.C(*BLUE, 200), 'stroke', 4)); text(c, 'WATER FREEZES 32°F', W * .66, yv(32) - 50, 40, BLUE)
        b = clamp(u * 3 - 1.6)
        if b > 0:
            c.drawLine(x + 30, yv(18), W * .93, yv(18), E.P(E.C(*YEL, 255 * b), 'stroke', 7))
            c.drawRoundRect(skia.Rect.MakeXYWH(W * .53, yv(18) - 44, 330, 88), 30, 30, E.P(E.C(*YEL, 255 * b)))
            text(c, "LEO: 18°F", W * .53 + 165, yv(18) + 18, 50, (20, 20, 20), b)
        text(c, '°F', x - 110, top - 50, 44, (200, 210, 220))
        text(c, 'SOURCE: NTNU, NORWAY (2026)', W / 2, H * .955, 30, (160, 175, 190), .9)
    return sk(np.zeros((H, W, 3), np.float32), f)

def steam(img, T, x, y, k=1.0):
    def f(c):
        for j in range(5):
            age = (T * .8 + j / 5) % 1
            c.drawCircle(W * x + 50 * math.sin(T * 2 + j * 1.7) + 30 * age, H * y - 260 * age, 25 + 70 * age,
                         E.P(E.C(240, 240, 245, 120 * (1 - age) * k), blur=18 + 20 * age))
    return sk(img, f)

def stream(img, T, x0, y0, x1, y1, k=1.0):
    """warm water pouring in a thin arc"""
    def f(c):
        pth = skia.Path(); pth.moveTo(W * x0, H * y0); pth.quadTo(W * (x0 + x1) / 2 + 20, H * y0, W * x1, H * y1)
        c.drawPath(pth, E.P(E.C(200, 230, 255, 200 * k), 'stroke', 14))
        c.drawPath(pth, E.P(E.C(255, 255, 255, 220 * k), 'stroke', 4))
        for j in range(8):
            a = (T * 2.5 + j / 8) % 1
            c.drawCircle(W * x1 + 50 * math.sin(j * 2.1) * a, H * y1 + 200 * a, 6 * (1 - a) + 3, E.P(E.C(210, 235, 255, 220 * (1 - a) * k)))
    return sk(img, f)

def phone911(T, u):
    img = bg_card('free_group', T, u, 1.1, .3)
    def f(c):
        pw, ph = 460, 860; x, y = W / 2 - pw / 2, H * .2
        c.drawRoundRect(skia.Rect.MakeXYWH(x, y, pw, ph), 60, 60, E.P(E.C(20, 22, 26)))
        c.drawRoundRect(skia.Rect.MakeXYWH(x + 20, y + 40, pw - 40, ph - 80), 40, 40, E.P(E.C(240, 244, 248)))
        digits = '911'[:1 + int(clamp(u * 2.2) * 2.99)]
        text(c, digits, W / 2, y + 230, 150, (20, 20, 25))
        for k in range(9):
            cx = W / 2 + (k % 3 - 1) * 120; cy = y + 380 + (k // 3) * 120
            hot = str(k + 1) in '91' and u > .1
            c.drawCircle(cx, cy, 48, E.P(E.C(255, 90, 70) if hot else E.C(200, 205, 212)))
            text(c, str(k + 1), cx, cy + 18, 50, WHITE if hot else (40, 40, 45))
        c.drawCircle(W / 2, y + ph - 120, 50, E.P(E.C(60, 200, 90)))
        text(c, 'STILL STUCK?', W / 2, y - 40, 66, YEL)
    return sk(img, f)

def suction(T, u):
    """film-set plate with labels: plastic sleeve over the pole, a pinkie-nail-size hole, a hidden tube to a small vacuum-like motor"""
    img = kb('film_set', u, 1.0, 1.12, (.5, .5), (.48, .52))
    def f(c):
        a1, a2, a3 = clamp(u * 4), clamp(u * 4 - 1), clamp(u * 4 - 2)
        text(c, 'PLASTIC SLEEVE ON THE POLE', W * .5, H * .2, 50, WHITE, a1)
        E.arrow(c, W * .45, H * .22, W * .37, H * .3, 10, WHITE, a1)
        text(c, 'TINY HOLE', W * .68, H * .37, 50, YEL, a1)
        E.arrow(c, W * .58, H * .38, W * .39, H * .4, 10, YEL, a1)
        text(c, 'HIDDEN TUBE', W * .62, H * .76, 54, YEL, a2)
        for k in range(8):   # suction dots running down the tube toward the motor
            p = (T * 1.0 + k / 8) % 1
            x = .37 + .07 * clamp(p * 3) + .37 * clamp(p * 1.5 - .5); y = .42 + .24 * clamp(p * 1.6) - .04 * clamp(p * 2 - 1)
            c.drawCircle(W * x, H * y, 10, E.P(E.C(*YEL, 230 * a2)))
        text(c, 'SUCTION MOTOR', W * .8, H * .55, 46, RED, a3)
        text(c, 'ILLUSTRATION', W / 2, H * .955, 28, (160, 170, 180), .8)
    return sk(img, f)

# ---------------------------------------------------------------- scenes (23 lines)
def S0(t, T):   # HOOK: frozen to the pole, already in trouble
    c = 1.1
    if t < c:
        img = kb('stuck_cu', t / c, 1.35, 1.25, (.42, .5), (.42, .5)); img = (img - 110) * 1.15 + 110
        return snow(shake(flash(img, t + .25, 70, 6), t, 16, 2.2), T, .8)
    u = t - c
    img = kb('pole_macro', u / 1.6, 1.05, 1.18, (.5, .5), (.5, .48))
    return whip(snow(shiver(img, T, 2), T, .6), u)

def S1(t, T):
    c = wt('Eighteen') - .1
    if t < c: return snow(kb('stop_wide', t / c, 1.04, 1.14, (.42, .5), (.38, .48)), T, 1.0)
    return whip(snow(kb('sign_cu', (t - c) / 2.4, 1.0, 1.12, (.5, .5), (.5, .48)), T, .9), t - c)

def S2(t, T): return snow(breath(ptalk('cu_leo', t, t / (D + PAD), 1.02, 1.12, (.5, .45), (.5, .43), .01, 0), T, .5, .45, .6), T, .8)

def S3(t, T): return shake(ptalk('cu_kai', t, t / (D + PAD), 1.05, 1.16, (.5, .45), (.5, .42), .01), t, 4, 3)

def S4(t, T):
    c = wt('Stuck') - .1
    if t < c: return snow(kb('lick', t / c, 1.0, 1.15, (.45, .5), (.42, .48)), T, .9)
    u = t - c
    img = kb('stuck_cu', u / 1.4, 1.25, 1.32, (.42, .5), (.42, .5))
    return whip(snow(shake(flash(img, u, 120, 7), u, 14, 3), T, .8), u)

def S5(t, T):
    c = wt('spit') - .2
    if t < c: return snow(kb('pole_macro', t / c, 1.15, 1.25, (.5, .5), (.47, .5)), T, .5)
    return whip(droplet(T, clamp((t - c) / 2.2)), t - c)

def S6(t, T): return heatflow(T, clamp(t / 1.2), 0.0)

def S7(t, T):
    c = wt('gripping') - .15
    if t < c: return heatflow(T, 1, eout(clamp(t / c)))
    return whip(grip(T, clamp((t - c) / 2.0) * .6 + .4), t - c)

def S8(t, T):
    img = kb('spoons', t / (D + PAD), 1.0, 1.15, (.5, .5), (.5, .48))
    def f(c):
        a = clamp(t * 2.5); b = clamp(t * 2.5 - 1.5)
        text(c, 'SAME TEMPERATURE', W / 2, H * .2, 60, WHITE, a)
        text(c, 'METAL', W * .3, H * .74, 60, BLUE, b); text(c, 'FEELS COLDER', W * .3, H * .79, 40, BLUE, b)
        text(c, 'WOOD', W * .7, H * .74, 60, (255, 190, 120), b); text(c, 'SLOWER TO PULL HEAT', W * .7, H * .79, 34, (255, 190, 120), b)
    return snow(sk(img, f), T, .3)

def S9(t, T):
    c = 1.4
    if t < c: return shake(ptalk('cu_mia', t, t / c, 1.04, 1.14, (.5, .45), (.5, .42), .012), t, 6, 2)
    u = t - c
    return whip(snow(shiver(kb('stuck_cu', u / 2, 1.15, 1.25, (.42, .5), (.4, .5)), T, 4), T, .7), u)

def S10(t, T):
    c = wt('eighty-four') - .2
    if t < c:
        img = kb('lab', t / c, 1.0, 1.14, (.5, .52), (.5, .5))
        return img
    return whip(tongues(T, clamp((t - c) / 2.2)), t - c)

def S11(t, T):
    return tongues(T, 1.0, clamp((t - wt('tore') + .2) / 1.4))

def S12(t, T):
    c = wt("Leo's") - .15
    if t < c: return thermometer(T, clamp(t / (c * .8)))
    u = t - c
    return whip(snow(kb('sign_cu', u / 2, 1.1, 1.2, (.5, .5), (.5, .48)), T, .9), u)

def S13(t, T): return shake(ptalk('cu_mia', t, t / (D + PAD), 1.12, 1.22, (.5, .44), (.5, .42), .012), t, 5, 2)

def S14(t, T):
    c = wt('breathe') - .15
    if t < c:
        img = kb('stuck_cu', t / c, 1.0, 1.06, (.5, .5), (.52, .48))
        def cup(cn):   # Kai's thermos cup tipping in from the top right
            cn.save(); cn.translate(W * .9, H * .2); cn.rotate(-120)
            cn.drawRoundRect(skia.Rect.MakeXYWH(-70, -90, 140, 180), 22, 22, E.P(E.C(190, 30, 35)))
            cn.drawRoundRect(skia.Rect.MakeXYWH(-70, -90, 140, 26), 12, 12, E.P(E.C(230, 70, 70))); cn.restore()
        img = sk(img, cup)
        img = stream(img, T, .84, .26, .64, .46); img = steam(img, T, .64, .47, .9)
        return snow(img, T, .6)
    u = t - c
    img = kb('stuck_cu', u / 2, 1.2, 1.3, (.42, .5), (.42, .5))
    return whip(snow(breath(img, T, .34, .53, 1.0), T, .5), u)

def S15(t, T):
    c = wt('Still') - .15
    if t < c:
        u = t / c
        img = kb('stuck_cu', u, 1.3, 1.36, (.42, .5), (.44, .5))
        img = steam(img, T, .55, .5, .7)
        def f(cn):   # the ice bead at the contact point melting away
            a = 1 - clamp(u * 1.5)
            cn.drawCircle(W * .72, H * .56, 60, E.P(E.C(220, 245, 255, 160 * a), blur=14))
        return snow(sk(img, f), T, .5)
    return whip(phone911(T, clamp((t - c) / 1.6)), t - c)

def S16(t, T):
    img = kb('free_group', t / (D + PAD), 1.0, 1.1, (.5, .5), (.5, .47))
    return snow(breath(img, T, .5, .5, .6), T, 1.0)

def S17(t, T): return ptalk('cu_leo_surprised', t, t / (D + PAD), 1.02, 1.12, (.5, .45), (.5, .43), .012)

def S18(t, T): return ptalk('cu_mia_smirk', t, t / (D + PAD), 1.04, 1.12, (.5, .45), (.5, .43), .01)

def S19(t, T):
    c = wt('hidden') - .15
    if t < c: return kb('film_set', t / c, 1.15, 1.0, (.42, .45), (.5, .5))
    return whip(suction(T, clamp((t - c) / 2.4)), t - c)

def S20(t, T):
    c1 = wt('In') - .1; c2 = wt('after') - .15
    if t < c1: return snow(kb('stop_empty', t / c1, 1.0, 1.1, (.5, .5), (.48, .48)), T, .7)
    if t < c2: return whip(snow(grade(kb('stop_empty', (t - c1) / 3, 1.15, 1.3, (.55, .45), (.56, .42)), (1, 1, 1.05), 4), T, .7), t - c1)
    u = t - c2
    return whip(snow(kb('pole_macro', u / 2, 1.0, 1.1, (.5, .5), (.5, .48)), T, .5), u)

def S21(t, T): return ptalk('cu_kai_smirk', t, t / (D + PAD), 1.02, 1.12, (.5, .45), (.5, .43), .01)

def S22(t, T):
    c = (D + PAD) - 1.0
    if t < c * .45: return snow(kb('stop_wide', t / c, 1.08, 1.18, (.4, .5), (.36, .48)), T, 1.0)
    if t < c: return whip(snow(kb('lick', (t - c * .45) / (c * .55), 1.0, 1.18, (.45, .5), (.42, .48)), T, .9), t - c * .45)
    img = (kb('stuck_cu', 0, 1.35, 1.35, (.42, .5), (.42, .5)) - 110) * 1.15 + 110   # loop: the first frame again
    return whip(snow(img, T, .8), t - c)

# ---------------------------------------------------------------- overlays
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'HIS TONGUE FROZE|TO THE POLE', 'y': .11}]
    if idx == 1: o += [{'type': 'datestamp', 'text': 'DECEMBER · 7:00 AM · 18°F (−8°C)', 'y': .08, 'from': .1}]
    if idx == 4: o += [{'type': 'label', 'text': 'STUCK', 'pos': [.5, .14], 'color': RED, 'from': wt('Stuck') - .05}]
    if idx == 9: o += [{'type': 'label', 'text': "DON'T PULL", 'pos': [.5, .13], 'color': RED, 'from': .3}]
    if idx == 10: o += [{'type': 'label', 'text': 'NTNU, NORWAY · 2026 STUDY', 'pos': [.5, .1], 'color': YEL, 'from': .2}]
    if idx == 11: o += [{'type': 'badge', 'value': '54%', 'unit': 'OF TESTS: TORE', 'pos': [.5, .1], 'from': wt('half') - .1, 'size': 70}]
    if idx == 12: o += [{'type': 'label', 'text': 'RIGHT IN THE DANGER ZONE', 'pos': [.5, .12], 'color': RED, 'from': wt("Leo's") - .1}]
    if idx == 14: o += [{'type': 'label', 'text': 'WARM WATER ON THE SPOT', 'pos': [.5, .12], 'color': YEL, 'from': .2},
                        {'type': 'label', 'text': 'OR WARM BREATH', 'pos': [.5, .17], 'color': WHITE, 'from': wt('breathe') - .1}]
    if idx == 15: o += [{'type': 'label', 'text': 'THE ICE MELTS', 'pos': [.5, .12], 'color': BLUE, 'from': .2}]
    if idx == 19: o += [{'type': 'datestamp', 'text': "'A CHRISTMAS STORY' · 1983", 'y': .08, 'from': .1}]
    if idx == 20: o += [{'type': 'datestamp', 'text': 'SANDWICH, ILLINOIS · 2018', 'y': .08, 'from': wt('In') - .1},
                        {'type': 'label', 'text': 'AGE 11 · INSPIRED BY THE MOVIE', 'pos': [.5, .16], 'color': YEL, 'from': wt('eleven-year-old') - .1},
                        {'type': 'label', 'text': 'HE GOT FREE · TREATED + RELEASED', 'pos': [.5, .21], 'color': WHITE, 'from': wt('after') - .1}]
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
