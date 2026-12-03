"""Animate every scene of "Leo threw water on a grease fire" over its Cycles plates (2D camera moves, cuts, smoke, flames, fireball, cross-sections).
python3 grease_anim.py <scene> [still_times...]  ->  grease/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/grease'; CFG = json.load(open(f'{ROOT}/topic.json'))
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

# plate points (fractions), written by grease_plate.py next to each plate
PTS = {}
for fn in os.listdir(f'{ROOT}/plates'):
    if fn.endswith('.txt'):
        for ln in open(f'{ROOT}/plates/{fn}'):
            k, x, y = ln.split(); PTS[(fn[:-4], k)] = (float(x), float(y))
def pt(plate_name, key): return PTS[(plate_name, key)]
ORANGE = (255, 150, 40)

# ---------------------------------------------------------------- fire, smoke, steam
FP = np.random.default_rng(11).random((260, 5))
def flames(img, T, x, y, w=260, h=520, k=1.0, gust=0.0):
    """cartoon-real fire over a pan at plate point (x, y): rising, shrinking additive blobs, white-yellow core -> orange -> red,
    flickering; gust > 0 makes it a burst that climbs much higher and wider (the fireball)"""
    X, Y = W * x, H * y; hh = h * (1 + 2.2 * gust); ww = w * (1 + 1.6 * gust)
    def f(c):
        E.glow(c, X, Y - hh * .3, ww * 1.4, (255, 110, 25), .32 * k)
        n = int(110 + 110 * min(gust, 1))
        for j in range(n):
            sx, ph, sp, sz, wob = FP[j]
            age = (T * (1.4 + sp) + ph) % 1
            px = X + (sx - .5) * ww * (1 - .55 * age) + 30 * math.sin(T * 9 + j) * age * (1 + gust)
            py = Y - hh * age ** .9
            r = (ww * .13) * (1 - .75 * age) * (.6 + .8 * sz)
            if age < .25: col = (255, 200, 90)
            elif age < .55: col = (255, 120, 25)
            else: col = (200, 45, 12)
            a = (1 - age) ** 1.3 * 95 * k
            c.drawOval(skia.Rect.MakeXYWH(px - r * .7, py - r * 1.3, r * 1.4, r * 2.2), E.P(E.C(*col, a), blur=r * .35, add=True))
        c.drawOval(skia.Rect.MakeXYWH(X - ww * .34, Y - hh * .16, ww * .68, hh * .2), E.P(E.C(255, 220, 140, 110 * k), blur=26, add=True))
    return sk(img, f)

SP = np.random.default_rng(5).random((60, 4))
def smoke(img, T, x, y, k=1.0, spread=220, rise=700):
    """grey-white smoke wisps curling up from hot oil"""
    X, Y = W * x, H * y
    def f(c):
        for j in range(60):
            sx, ph, sp, sz = SP[j]; age = (T * (.35 + .3 * sp) + ph) % 1
            px = X + (sx - .5) * spread * (1 + age) + 60 * math.sin(T * 1.7 + j) * age
            py = Y - rise * age; r = 30 + 110 * age * (.5 + sz)
            c.drawCircle(px, py, r, E.P(E.C(150, 150, 158, 85 * k * math.sin(math.pi * age)), blur=r * .5))
    return sk(img, f)

def haze(img, T, x, y, k=1.0):
    """heat shimmer above the oil: a gentle wavy warp of the area above the pan"""
    if k <= 0: return img
    dx = (np.sin(YY / 23 + T * 9) * 4 * k).astype(np.float32)
    m = np.clip(1 - np.abs(YY / H - (y - .12)) / .14, 0, 1) * np.clip(1 - np.abs(XX / W - x) / .3, 0, 1)
    return cv2.remap(img, (XX + dx * m).astype(np.float32), YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def firelight(img, T, k=1.0, side=(1.0, .7)):
    """orange flicker washing over a close-up from the stove side"""
    fl = k * (.8 + .2 * math.sin(T * 23) + .1 * math.sin(T * 41))
    g = np.clip(1 - ((XX / W - side[0]) ** 2 + (YY / H - side[1]) ** 2) ** .5 / 1.1, 0, 1)[..., None]
    return img * (1 + .25 * fl * g) + fl * g * np.float32([10, 60, 140])

def pan_fire(name, t, T, u, z0, z1, c0, c1, k=1.0, gust=0.0, sm=0.0, w=260, h=520, dim=.72):
    img = kb(name, u, z0, z1, c0, c1, im=plate(name) * dim if dim != 1 else None); p = kbpt(pt(name, 'pantop'), u, z0, z1, c0, c1)
    zz = z0 + (z1 - z0) * ease(u)
    if sm: img = smoke(img, T, p[0], p[1] - .02, sm, 240 * zz, 800 * zz)
    if k > 0: img = flames(img, T, p[0], p[1] + .01, w * zz, h * zz, k, gust)
    return img

# ---------------------------------------------------------------- cards
def therm_card(T, u):
    """thermometer climbing to 750 °F, the oven's ~550 °F max marked lower"""
    img = bg_card('pan', u, 1.15, .3)
    def f(c):
        x, y0, y1 = W * .5, H * .7, H * .2
        c.drawRoundRect(skia.Rect.MakeXYWH(x - 46, y1 - 40, 92, y0 - y1 + 80), 46, 46, E.P(E.C(230, 235, 240, 235)))
        c.drawCircle(x, y0 + 40, 90, E.P(E.C(230, 235, 240, 235)))
        lv = eout(clamp(u * 1.4)); top = y0 - (y0 - y1) * lv
        c.drawCircle(x, y0 + 40, 70, E.P(E.C(230, 50, 30)))
        c.drawRect(skia.Rect.MakeLTRB(x - 26, top, x + 26, y0 + 30), E.P(E.C(230, 50, 30)))
        # scale: 0 -> 800 F
        def yv(v): return y0 - (y0 - y1) * v / 800
        for v in range(0, 801, 100): c.drawLine(x + 46, yv(v), x + 80, yv(v), E.P(E.C(20, 25, 35), 'stroke', 5))
        cur = int(round(750 * lv))
        text(c, f'{cur}°F', x + 270, top + 25, 96, YEL)
        a = clamp(u * 3 - .8)
        c.drawLine(x - 160, yv(550), x - 50, yv(550), E.P(E.C(*BLUE, 255 * a), 'stroke', 7))
        text(c, 'OVEN MAX', x - 300, yv(550) - 10, 46, BLUE, a); text(c, '~550°F', x - 300, yv(550) + 45, 46, BLUE, a)
        text(c, 'HOTTER THAN YOUR OVEN GOES', W / 2, H * .87, 54, ORANGE, clamp(u * 3 - 1.5))
    return sk(img, f)

def xsec(T, u, phase):
    """side cross-section of the pan: oil layer with flames on top; phase 0 = a water drop falls in and sinks to the bottom;
    phase 1 = the water flashes into steam, bubbles balloon and hurl burning oil up"""
    def f(c):
        c.clear(E.C(10, 12, 20))
        c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), E.P(shader=E.linear((0, 0), (0, H), [E.C(20, 14, 18), E.C(8, 10, 18)])))
        cx, by = W / 2, H * .8; bw, ph = W * .78, 170
        # burner flames under the pan
        for j in range(9): c.drawOval(skia.Rect.MakeXYWH(cx - bw * .3 + j * bw * .075 - 14, by + 22, 28, 50 + 8 * math.sin(T * 20 + j)), E.P(E.C(90, 140, 255, 220), blur=6, add=True))
        # pan walls
        pan = skia.Path(); pan.moveTo(cx - bw / 2, by - ph); pan.lineTo(cx - bw / 2 + 50, by); pan.lineTo(cx + bw / 2 - 50, by); pan.lineTo(cx + bw / 2, by - ph)
        c.drawPath(pan, E.P(E.C(40, 42, 48), 'stroke', 28))
        oil_top = by - ph * .55
        c.drawRect(skia.Rect.MakeLTRB(cx - bw / 2 + 40, oil_top, cx + bw / 2 - 40, by - 14), E.P(shader=E.linear((0, oil_top), (0, by), [E.C(240, 170, 40), E.C(170, 90, 10)])))
        text(c, 'OIL', cx - bw * .32, oil_top + 70, 48, (60, 30, 5))
        if phase == 0:
            dy = eout(clamp(u * 1.2)) ; wy = H * .2 + (by - 60 - H * .2) * dy
            r = 46
            fl = flames  # noqa
            pass
        else:
            g = eout(clamp(u * 1.3))
            rng = np.random.default_rng(3)
            for j in range(26):   # steam bubbles ballooning out of the bottom
                bx = cx + rng.uniform(-.33, .33) * bw; r = (20 + 90 * g * rng.random()) * (.6 + .4 * math.sin(T * 6 + j) ** 2)
                yy = by - 40 - g * rng.random() * (by - H * .18)
                c.drawCircle(bx, yy, r, E.P(E.C(230, 235, 245, 170), blur=6)); c.drawCircle(bx, yy, r, E.P(E.C(255, 255, 255, 220), 'stroke', 4))
            for j in range(18):   # burning oil droplets thrown up
                a = rng.uniform(-2.5, -.6); dist = g * rng.uniform(300, 900)
                px, py = cx + math.cos(a) * dist, oil_top + math.sin(a) * dist
                c.drawCircle(px, py, 18, E.P(E.C(255, 140, 30, 240), blur=4, add=True)); c.drawCircle(px, py, 9, E.P(E.C(255, 240, 180, 255)))
            text(c, 'STEAM', W / 2, H * .17, 80, WHITE, clamp(u * 4))
            text(c, '~1,700× BIGGER', W / 2, H * .23, 70, YEL, clamp(u * 3 - .6))
        text(c, 'ILLUSTRATION · NOT TO SCALE', W / 2, H * .955, 30, (150, 160, 170), .8)
    img = sk(dark(), f)
    if phase == 0:   # flames on the oil surface, then the water drop falling through them and sinking to the bottom
        img = flames(img, T, .5, (H * .8 - 170 * .55) / H, 600, 360, .8)
        def g(c):
            cx, by = W / 2, H * .8; oil_top = by - 170 * .55
            dy = eout(clamp(u * 1.2)); wy = H * .3 + (by - 60 - H * .3) * dy
            c.drawCircle(cx, wy, 50, E.P(E.C(70, 160, 255, 255))); c.drawCircle(cx - 15, wy - 15, 13, E.P(E.C(220, 240, 255, 240)))
            c.drawCircle(cx, wy, 50, E.P(E.C(255, 255, 255, 255), 'stroke', 5))
            if dy > .55: E.arrow(c, cx + 130, oil_top - 20, cx + 130, by - 50, 9, WHITE, clamp((dy - .55) * 4))
            text(c, 'WATER', cx - 210, wy + 15, 54, BLUE)
            text(c, 'HEAVIER THAN OIL', W / 2, H * .17, 66, BLUE, clamp(u * 3))
            text(c, 'IT SINKS', W / 2, H * .25, 74, WHITE, clamp(u * 3 - 1.5))
        img = sk(img, g)
    return img

def cup_card(T, u):
    """1 cup of water -> about 100 gallons of steam (237 mL x 1,700 ~ 400 L ~ 106 gal): a cup next to a cloud bigger than a bathtub"""
    img = bg_card('pan', u, 1.2, .25)
    def f(c):
        a = clamp(u * 4)
        cx, cy = W * .2, H * .4
        cup = skia.Path(); cup.moveTo(cx - 70, cy - 90); cup.lineTo(cx - 55, cy + 90); cup.lineTo(cx + 55, cy + 90); cup.lineTo(cx + 70, cy - 90)
        c.drawRect(skia.Rect.MakeLTRB(cx - 62, cy - 40, cx + 62, cy + 88), E.P(E.C(70, 160, 255, 220 * a)))
        c.drawPath(cup, E.P(E.C(230, 240, 255, 255 * a), 'stroke', 8))
        text(c, '1 CUP', cx, cy + 170, 60, BLUE, a)
        E.arrow(c, W * .33, cy, W * .45, cy, 12, WHITE, clamp(u * 4 - .6))
        g = eout(clamp(u * 2 - .5))
        for j in range(18):
            ang = j * 2.4; rr = 200 * g * math.sqrt((j + 1) / 18)
            px = W * .72 + math.cos(ang) * rr * .9; py = cy + math.sin(ang) * rr * .75
            c.drawCircle(px, py, 110 * g * (.8 + .2 * math.sin(T * 3 + j)), E.P(E.C(200, 205, 215, 120), blur=24))
        text(c, '~100 GALLONS', W * .72, cy + 30, 68, WHITE, clamp(u * 3 - 1.2))
        text(c, 'OF STEAM', W * .72, cy + 100, 56, WHITE, clamp(u * 3 - 1.2))
        text(c, 'MORE THAN A FULL BATHTUB', W / 2, H * .74, 54, YEL, clamp(u * 3 - 1.8))
    return sk(img, f)

def icon_pan(c, x, y, s, a, col=(60, 62, 70)):
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 120 * s, y - 30 * s, 240 * s, 60 * s), 30 * s, 30 * s, E.P(E.C(*col, 255 * a)))
    c.drawRoundRect(skia.Rect.MakeXYWH(x + 110 * s, y - 14 * s, 170 * s, 28 * s), 14 * s, 14 * s, E.P(E.C(25, 25, 28, 255 * a)))

def nocarry_card(T, u):
    img = bg_card('wide', u, 1.1, .3)
    def f(c):
        a = clamp(u * 4); x, y = W * .45, H * .4
        icon_pan(c, x, y, 1.4, a)
        for j in range(5): c.drawCircle(x - 100 + j * 50, y - 80 - 20 * math.sin(T * 12 + j), 40, E.P(E.C(255, 140, 30, 200 * a), blur=14, add=True))
        b = clamp(u * 4 - .7)
        c.drawCircle(W / 2, y, 300, E.P(E.C(*RED, 255 * b), 'stroke', 26))
        c.drawLine(W / 2 - 212, y - 212, W / 2 + 212, y + 212, E.P(E.C(*RED, 255 * b), 'stroke', 26))
        text(c, "DON'T CARRY THE PAN", W / 2, H * .63, 64, WHITE, b)
    return sk(img, f)

def call_card(T, u):
    img = bg_card('away', u, 1.1, .3)
    def f(c):
        rows = [('GET OUT', GREEN, 0), ('CALL 911', RED, .5)]
        for k, (s, col, d) in enumerate(rows):
            a = clamp(u * 4 - d * 2); text(c, s, W / 2, H * (.22 + k * .08), 92, col, a)
        a = clamp(u * 4 - .6); px, py = W * .5, H * .58; wob = 6 * math.sin(T * 40) * a
        c.save(); c.rotate(wob, px, py)
        c.drawRoundRect(skia.Rect.MakeXYWH(px - 110, py - 190, 220, 380), 34, 34, E.P(E.C(30, 40, 55, 255 * a)))
        c.drawRoundRect(skia.Rect.MakeXYWH(px - 92, py - 162, 184, 300), 16, 16, E.P(E.C(200, 60, 50, 255 * a)))
        text(c, '911', px, py + 10, 90, WHITE, a)
        c.restore()
        for j in range(3):
            rr = 150 + j * 55 + 25 * ((T * 2) % 1)
            for st in (-60, -160): c.drawArc(skia.Rect.MakeXYWH(px - rr, py - rr, rr * 2, rr * 2), st, 40, False, E.P(E.C(*RED, 200 * a * (1 - j * .3)), 'stroke', 7))
    return sk(img, f)

SNOW = np.random.default_rng(8).random((70, 3))
def xmas_card(T, u):
    """NFPA 2024: home cooking fires on Christmas Day ~2x the daily average (bars to scale: 1.0 vs 1.9)"""
    img = bg_card('wide', u, 1.1, .28)
    def f(c):
        for x, y, s in SNOW:
            c.drawCircle(x * W, (y * H + T * 60 * (.5 + s)) % H, 3 + 5 * s, E.P(E.C(255, 255, 255, 140), blur=1))
        base = H * .74; unit = H * .23; g = eout(clamp(u * 1.6))
        for k, (lab, v, col) in enumerate((('AVERAGE DAY', 1.0, (120, 140, 170)), ('CHRISTMAS DAY', 1.9, (225, 60, 50)))):
            x = W * (.3 + .4 * k); hgt = unit * v * (g if k else min(1, g * 2))
            c.drawRoundRect(skia.Rect.MakeLTRB(x - 120, base - hgt, x + 120, base), 18, 18, E.P(E.C(*col, 240)))
            text(c, lab, x, base + 70, 44, WHITE)
            if k: text(c, '~2×', x, base - hgt - 30, 96, YEL, clamp(u * 3 - 1))
        text(c, 'HOME COOKING FIRES', W / 2, H * .2, 66, ORANGE, clamp(u * 4))
        text(c, 'NFPA · 2024 DATA', W / 2, H * .955, 30, (160, 170, 185), .9)
    return sk(img, f)

# ---------------------------------------------------------------- scenes
def hook_frame(t, T):
    """frame 1: Leo's panicked face, firelit, flames bursting up in front of him"""
    img = kb('cu_leo_scared', t / 1.2, 1.18, 1.1, (.5, .45), (.5, .45), im=plate('cu_leo_scared') * .62)
    img = firelight(img, T, .8, (.95, .85))
    img = flames(img, T, .86, 1.0, 560, 1100, 1.5, .1)
    return shake(img, t + .3, 16, 1.5)

def S0(t, T):
    c = 1.15
    if t < c: return flash(hook_frame(t, T), t + .45, 70, 6, (.4, .7, 1))
    u = t - c
    return whip(shake(flash(pan_fire('wide', u, T, u / 1.8, 1.25, 1.35, (.62, .48), (.63, .46), 1.0, 1.0), u, 140, 5, (.4, .7, 1)), u, 18, 2), u)

def S1(t, T):
    c = wt('go') - .15
    if t < c: return haze(kb('pan', t / c, 1.0, 1.1, (.5, .55), (.5, .58)), T, .5, .6, .8)
    u = t - c
    return whip(kb('away', u / (D + PAD - c), 1.05, 1.18, (.45, .5), (.42, .5)), u)

def S2(t, T):
    c = wt('That') - .15
    if t < c: return pan_fire('pan', t, T, t / c, 1.05, 1.18, (.5, .55), (.5, .58), 0, sm=.8)
    u = t - c
    return whip(pan_fire('pan', u, T, u / 2, 1.35, 1.5, (.5, .6), (.5, .6), 0, sm=1.3), u)

def S3(t, T):
    c = wt('burst') - .2
    if t < c: return whip(therm_card(T, clamp(t / c)), t)
    u = t - c
    return whip(shake(flash(pan_fire('pan', u, T, u / 2.5, 1.2, 1.05, (.5, .58), (.5, .55), clamp(u * 3), sm=.6), u, 160, 6, (.4, .7, 1)), u, 12, 3), u)

def S4(t, T):
    c = wt('Water', end=True) + .1
    if t < c: return firelight(ptalk('cu_leo', t, t / c, 1.05, 1.12, (.5, .42), (.5, .4), .012), T, .8)
    u = t - c
    return whip(pan_fire('wide', u, T, u / 2, 1.1, 1.3, (.55, .48), (.58, .46), .9), u)

def S5(t, T): return shake(firelight(ptalk('cu_mia', t, t / (D + PAD), 1.06, 1.18, (.5, .43), (.5, .41), .014, ) * .78, T, .45), t, 9, 2)

def S6(t, T): return xsec(T, clamp(t / (D * .8)), 0)

def S7(t, T):
    c = wt('grew') - .15
    if t < c: return shake(xsec(T, clamp(t / c), 1), t, 8, 3)
    return whip(cup_card(T, clamp((t - c) / 2.4)), t - c)

def S8(t, T):
    c = 1.9
    if t < c: return shake(flash(pan_fire('wide', t, T, t / c, 1.15, 1.3, (.6, .48), (.62, .45), 1.0, 1.0 + .3 * math.sin(t * 3)), t, 200, 5, (.4, .7, 1)), t, 22, 1.6)
    u = t - c
    return whip(shake(firelight(kb('cu_kai', u / 2.5, 1.05, 1.15, (.5, .43), (.5, .41), im=plate('cu_kai') * .75), T, .55), u, 8, 2), u)

def S9(t, T):
    c = wt('shut') - .15
    if t < c:
        u = t / c; k = .8 * (1 - eout(u))
        img = kb('lid', u, 1.05, 1.15, (.5, .55), (.5, .57)); p = kbpt(pt('lid', 'pantop'), u, 1.05, 1.15, (.5, .55), (.5, .57))
        return whip(flames(img, T, p[0], p[1] + .03, 330, 180 * (1 - u), k), t)
    u = t - c
    img = kb('knob', u / 2, 1.0, 1.15, (.4, .5), (.38, .52))
    return whip(img, u)

def S10(t, T):
    c = wt('Leave') - .15
    if t < c: return smoke(kb('lid', t / c, 1.15, 1.25, (.5, .57), (.5, .58)), T, .5, .55, .5, 200, 500)
    u = t - c
    return whip(kb('lid', u / 2.5, 1.0, 1.06, (.5, .5), (.5, .52)), u)

def S11(t, T):
    c = wt('If') - .15
    if t < c: return whip(nocarry_card(T, clamp(t / c)), t)
    return whip(call_card(T, clamp((t - c) / 2.4)), t - c)

def S12(t, T): return xmas_card(T, clamp(t / (D * .85)))

def S13(t, T):
    end = (D + PAD) - .9
    if t < 1.5: return pan_fire('wide', t, T, t / 1.5, 1.1, 1.3, (.55, .48), (.55, .45), .35)
    if t < end: return whip(firelight(kb('cu_leo', (t - 1.5) / (end - 1.5), 1.05, 1.18, (.5, .45), (.5, .42)), T, .6), t - 1.5)
    return whip(hook_frame(0, T), t - end)    # loop: back to frame 1

# ---------------------------------------------------------------- overlays
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'WATER ON A|GREASE FIRE', 'y': .11}]
    if idx == 1: o += [{'type': 'datestamp', 'text': "LEO'S KITCHEN · 9:40 PM", 'y': .08, 'from': .1},
                       {'type': 'label', 'text': '#1 CAUSE OF COOKING FIRES:', 'pos': [.5, .15], 'color': WHITE, 'from': wt('top') - .1},
                       {'type': 'label', 'text': 'UNATTENDED COOKING', 'pos': [.5, .2], 'color': RED, 'from': wt('top') + .2}]
    if idx == 2: o += [{'type': 'label', 'text': 'SMOKE = WARNING', 'pos': [.5, .14], 'color': RED, 'from': wt('warning') - .2, 'size': 1.2}]
    if idx == 3: o += [{'type': 'label', 'text': 'IT LIGHTS ON ITS OWN', 'pos': [.5, .14], 'color': ORANGE, 'from': wt('burst') - .1}]
    if idx == 5: o += [{'type': 'label', 'text': 'NEVER WATER!', 'pos': [.5, .14], 'color': RED, 'from': .15, 'size': 1.3}]
    if idx == 7: o += [{'type': 'badge', 'value': '1,700×', 'unit': 'BIGGER AS STEAM', 'pos': [.5, .1], 'from': wt('grew') + .2, 'size': 66}]
    if idx == 8: o += [{'type': 'label', 'text': 'FIREBALL', 'pos': [.5, .14], 'color': ORANGE, 'from': .3, 'size': 1.4}]
    if idx == 9: o += [{'type': 'label', 'text': 'LID ON', 'pos': [.5, .14], 'color': GREEN, 'from': .3, 'size': 1.3},
                       {'type': 'label', 'text': 'BURNER OFF', 'pos': [.5, .2], 'color': GREEN, 'from': wt('shut') - .05, 'size': 1.1}]
    if idx == 10: o += [{'type': 'label', 'text': 'NO AIR = NO FIRE', 'pos': [.5, .14], 'color': YEL, 'from': .3, 'size': 1.2},
                        {'type': 'label', 'text': 'KEEP IT ON TILL IT COOLS', 'pos': [.5, .2], 'color': WHITE, 'from': wt('Leave')}]
    if idx == 13: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'from': .2}]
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
