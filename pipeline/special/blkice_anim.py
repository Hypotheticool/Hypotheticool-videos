"""Animate every scene of "Leo hit black ice on the bridge" over its Cycles plates (blkice_plate.py): 2D camera moves, cuts, slides,
ice glints, cold-air arrows, cross-sections and stat cards.
python3 blkice_anim.py <scene> [still_times...]  ->  blkice/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/blkice'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, GREEN, ICE, ORANGE, GREY = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 110, 90), (90, 255, 150), (190, 235, 255), (255, 150, 40), (150, 160, 175)

def wt(word, line=None, end=False):
    ln = E.shown(CFG['lines'][idx if line is None else line]); words = ln.split()
    clip = D - E.lead(idx) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return XF + E.lead(idx) + tt[k][1 if end else 0]
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
GRADE = {'spin': 1.25, 'approach': 1.35, 'sign': 1.2, 'rear': 1.3, 'rear_slide': 1.3, 'side': 1.4, 'stopped': 1.3, 'int_front': 1.9,
         'cu_leo': 1.2, 'cu_mia': 1.2, 'cu_kai': 1.55, 'cu_leo_ok': 1.2, 'ice_macro': 1.25, 'pedals': 1.5}
PL = {}
def plate(name):
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32) * GRADE.get(name, 1.2); lum = np.clip(im.mean(2, keepdims=True) / 255, 0, 1)
        im = im * .9 + (1 - lum) * np.float32([30, 14, 2]) * .9 - 3      # BGR: navy/teal shadows, warm sodium + headlight highlights stay
        im = im * (.92 + .08 * lum) * VIGM
        PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot0=0.0, rot1=None, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    rot = rot0 if rot1 is None else rot0 + (rot1 - rot0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=3.0):
    a = amp * math.exp(-t * decay)
    if a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def rumble(img, T, amp=4): return shift(img, amp * math.sin(T * 61), amp * .7 * math.cos(T * 47))
def talk(t, amp=.006): return 1 + amp * (math.sin(t * 17) * .6 + math.sin(t * 11) * .4)
def ptalk(name, t, u, z0, z1, c0=(.5, .5), c1=(.5, .5), amp=.008):
    img = kb(name, u, z0, z1, c0, c1)
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, talk(t, amp)), (W, H), borderMode=cv2.BORDER_REFLECT)
def whip(img, t, dur=.12, vertical=False):
    if t >= dur: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)
def spinblur(img, amt, c=(.5, .55)):
    """rotational motion blur (the car is spinning): average a few rotated copies"""
    if amt < .3: return img
    acc = np.zeros_like(img); n = 5
    for k in range(n):
        M = cv2.getRotationMatrix2D((c[0] * W, c[1] * H), (k / (n - 1) - .5) * amt, 1.0)
        acc += cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return acc / n
def flash(img, t, k=220, decay=7, col=(1, 1, 1)): return img + k * math.exp(-max(t, 0) * decay) * np.float32(col)[None, None, :]
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img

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
def bg_card(name, u, z=1.15, dk=.3, s=12): return blur(kb(name, u, z, z + .06), s) * dk

# ---------------------------------------------------------------- light effects
GL = np.random.default_rng(5).random((40, 4))
def glints(img, T, y0=.55, y1=1.0, k=1.0):
    """tiny star sparkles twinkling on the glazed road surface"""
    lay = np.zeros_like(img)
    for x, y, ph, s in GL:
        yy = (y0 + (y1 - y0) * y) * H; a = max(0, math.sin(T * (3 + 4 * s) + ph * 6.28)) ** 10 * k
        if a < .05: continue
        L = 5 + 16 * s * (yy / H)
        cv2.line(lay, (int(x * W - L), int(yy)), (int(x * W + L), int(yy)), (255 * a, 245 * a, 230 * a), 2, cv2.LINE_AA)
        cv2.line(lay, (int(x * W), int(yy - L * .6)), (int(x * W), int(yy + L * .6)), (255 * a, 245 * a, 230 * a), 2, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.2) * 1.3
def flare(img, pts, T, k=1.0, col=(200, 230, 255)):
    lay = np.zeros_like(img); fl = .9 + .1 * math.sin(T * 23)
    for x, y in pts:
        cv2.circle(lay, (int(x * W), int(y * H)), 70, [c * .6 * fl * k for c in col], -1, cv2.LINE_AA)
        cv2.line(lay, (int(x * W - 420), int(y * H)), (int(x * W + 420), int(y * H)), [c * .5 * fl * k for c in col], 6, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 28) * 1.2 + cv2.GaussianBlur(lay, (0, 0), 5) * .5
def snowfall(img, T, k=1.0, wind=.25):
    lay = np.zeros_like(img)
    for x, y, ph, s in np.random.default_rng(9).random((80, 4)):
        px = ((x + wind * T * (.3 + s)) % 1) * W; py = ((y + T * (.08 + .12 * s)) % 1) * H; r = 1.2 + 2.8 * s
        cv2.circle(lay, (int(px), int(py)), int(r), (220 * k, 225 * k, 235 * k), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.0) * .8
def hazards(img, T, pts):
    if (T * 1.6) % 1 > .55: return img
    lay = np.zeros_like(img)
    for x, y in pts: cv2.circle(lay, (int(x * W), int(y * H)), 55, (40, 150, 255), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 28) * 1.4
def ring(img, x, y, r, T, col=YEL, a=1.0, label=None, ly=None, sz=58):
    def f(c):
        pr = 1 + .06 * math.sin(T * 8)
        c.drawCircle(x * W, y * H, r * pr, E.P(E.C(*col, 255 * a), 'stroke', 9)); c.drawCircle(x * W, y * H, r * pr, E.P(E.C(*col, 90 * a), 'stroke', 26, blur=12))
        if label: text(c, label, x * W, (ly if ly else y - (r + 30) / H) * H, sz, col, a)
    return sk(img, f)
def xmark(img, x, y, s, a=1.0):
    def f(c):
        c.drawCircle(x * W, y * H, s, E.P(E.C(*RED, 230 * a), 'stroke', 14))
        c.drawLine(x * W - s * .7, y * H - s * .7, x * W + s * .7, y * H + s * .7, E.P(E.C(*RED, 230 * a), 'stroke', 14))
    return sk(img, f)

# ---------------------------------------------------------------- science cards
def xsec(T, u, see=False):
    """cross-section: dark asphalt, a thin clear ice layer on top (thickness exaggerated, labelled). see=True: a sight line from the
    eye passes straight through the clear ice and lands on the dark road (why it looks black/wet)"""
    img = bg_card('ice_macro', u, dk=.28)
    def f(c):
        x0, x1, ya = 90, 990, 760   # asphalt top
        c.drawRect(skia.Rect.MakeLTRB(x0, ya, x1, ya + 220), E.P(E.C(34, 36, 40)))
        r = np.random.default_rng(2)
        for _ in range(140):   # aggregate stones
            px, py, s = r.uniform(x0, x1), r.uniform(ya + 10, ya + 210), r.uniform(4, 13)
            c.drawCircle(px, py, s, E.P(E.C(*([int(50 + 35 * r.random())] * 3))))
        g = eout(u * 2.2); th = 70 * g
        c.drawRect(skia.Rect.MakeLTRB(x0, ya - th, x1, ya), E.P(E.C(170, 220, 255, 95)))
        c.drawLine(x0, ya - th, x1, ya - th, E.P(E.C(*ICE, 255), 'stroke', 5))
        for k in range(18):   # a few trapped air specks
            c.drawCircle(x0 + 40 + k * 50, ya - th * (.3 + .4 * ((k * 7) % 5) / 5), 3, E.P(E.C(255, 255, 255, 160 * g)))
        text(c, 'CLEAR ICE', W / 2, ya - th - 30, 60, ICE, clamp(u * 3 - .3))
        text(c, 'DARK ASPHALT', W / 2, ya + 150, 58, WHITE, clamp(u * 3 - .6))
        text(c, '(thickness exaggerated)', W / 2, ya - th - 100, 34, GREY, clamp(u * 3 - .9))
        if see:
            a = clamp((u - .15) * 3)
            ex, ey = 200, 420   # the eye
            c.drawOval(skia.Rect.MakeXYWH(ex - 60, ey - 32, 120, 64), E.P(E.C(255, 255, 255, 255 * a)))
            c.drawCircle(ex, ey, 22, E.P(E.C(40, 120, 200, 255 * a))); c.drawCircle(ex, ey, 10, E.P(E.C(0, 0, 0, 255 * a)))
            tx, ty = 700, ya + 60; p = clamp((u - .3) * 2.2)
            c.drawLine(ex + 40, ey + 20, ex + 40 + (tx - ex - 40) * p, ey + 20 + (ty - ey - 20) * p, E.P(E.C(*YEL, 255 * a), 'stroke', 10))
            if p > .95: text(c, 'you see the road', 640, 440, 54, YEL, clamp((u - .75) * 5))
    return sk(img, f)

def coldair(img, T, u):
    """cold air flowing over AND under the bridge deck (side view): blue arrows streaming under the span"""
    def f(c):
        a = clamp(u * 3)
        for row, (y, sp) in enumerate(((.62, 1.0), (.69, .8), (.76, 1.1), (.40, .9))):
            for k in range(5):
                ph = (T * .35 * sp + k / 5 + row * .13) % 1; x = -.1 + 1.2 * ph
                alpha = 255 * a * math.sin(math.pi * ph)
                pth = skia.Path(); X, Y = x * W, y * H
                pth.moveTo(X - 120, Y); pth.lineTo(X, Y); c.drawPath(pth, E.P(E.C(*BLUE, alpha), 'stroke', 12))
                tri = skia.Path(); tri.moveTo(X + 30, Y); tri.lineTo(X - 6, Y - 22); tri.lineTo(X - 6, Y + 22); tri.close(); c.drawPath(tri, E.P(E.C(*BLUE, alpha)))
        text(c, 'COLD AIR ABOVE', W / 2, .35 * H, 52, BLUE, a)
        text(c, '...AND UNDERNEATH', W / 2, .86 * H, 60, YEL, clamp(u * 3 - .8))
    return sk(img, f)

def dist_card(T, u):
    """stopping distance: dry road = 1 unit, ice = up to 10 units (UK Highway Code rule 230), true to scale"""
    img = bg_card('rear_slide', u, dk=.3)
    def f(c):
        x0, x1 = 110, 970; unit = (x1 - x0) / 10
        text(c, 'STOPPING DISTANCE', W / 2, 620, 64, WHITE)
        rows = (('DRY ROAD', 1, GREEN), ('ICE', 10, RED))
        for k, (lab, n, col) in enumerate(rows):
            y = 760 + k * 230; g = eout(u * 1.7 - k * .35)
            text(c, lab, x0, y - 24, 50, col, clamp(u * 4 - k), center=False)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, y, x1 - x0, 80), 40, 40), E.P(E.C(30, 40, 55, 210)))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, y, max(80, n * unit * g), 80), 40, 40), E.P(E.C(*col, 245)))
            for j in range(1, int(n * g) + (1 if n == 1 and g > .9 else 0)):
                if j < n: c.drawLine(x0 + j * unit, y + 8, x0 + j * unit, y + 72, E.P(E.C(20, 20, 25, 160), 'stroke', 4))
            if g > .3: text(c, ('1x' if n == 1 else f'{max(1, round(10 * g))}x'), (x0 + 80 + 70) if n == 1 else (x0 + n * unit * g / 2), y + 62, 58, WHITE)
        text(c, 'UK Highway Code, rule 230', W / 2, 1290, 34, GREY, clamp(u * 3 - 1))
    return sk(img, f)

def steer_card(T, u):
    """top-down: the car's back end swings out; easing off and steering gently where you want to go brings it back into the lane"""
    img = bg_card('rear', u, dk=.3)
    def f(c):
        rx0, rx1 = 300, 780; c.drawRect(skia.Rect.MakeLTRB(rx0, 440, rx1, 1180), E.P(E.C(25, 30, 38, 240)))
        for j in range(7): c.drawRect(skia.Rect.MakeXYWH((rx0 + rx1) / 2 - 5, 460 + j * 110 - (T * 160) % 110, 10, 55), E.P(E.C(*YEL, 200)))
        for x in (rx0 + 8, rx1 - 8): c.drawLine(x, 440, x, 1180, E.P(E.C(230, 230, 230, 200), 'stroke', 6))
        t = clamp(u * 1.25); ang = 28 * math.sin(math.pi * min(1, t * 1.2)) * (1 - eout((t - .45) * 2))
        cx = (rx0 + rx1) / 2 - 120 + 20 * math.sin(math.pi * t); cy = 900 - 220 * eout(t)
        tgt = ((rx0 + rx1) / 2 - 120, 520)
        c.drawLine(cx, cy - 120, tgt[0], tgt[1] + 30, E.P(E.C(*GREEN, 200 * clamp(u * 4)), 'stroke', 6))
        c.drawCircle(*tgt, 30, E.P(E.C(*GREEN, 255 * clamp(u * 4)), 'stroke', 8)); c.drawCircle(*tgt, 8, E.P(E.C(*GREEN, 255 * clamp(u * 4))))
        c.save(); c.translate(cx, cy); c.rotate(-ang)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-52, -100, 104, 200), 30, 30), E.P(E.C(200, 40, 35)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-40, -44, 80, 84), 14, 14), E.P(E.C(30, 40, 55)))
        c.restore()
        text(c, 'LOOK HERE', tgt[0] + 10, tgt[1] - 50, 44, GREEN, clamp(u * 4))
        text(c, 'gentle steering', W / 2, 1270, 50, WHITE, clamp(u * 3 - .6))
    return sk(img, f)

def stat_card(T, u):
    img = bg_card('approach', u, dk=.28)
    def f(c):
        n = int(round(1300 * eout(u * 1.6) / 10) * 10); text(c, f'{n:,}+', W / 2, 620, 190, RED)
        text(c, 'killed every year', W / 2, 715, 62, WHITE, clamp(u * 3 - .3))
        text(c, 'on snowy, slushy or icy U.S. roads', W / 2, 785, 44, WHITE, clamp(u * 3 - .5))
        for k in range(4):   # 1,300 / 365 = about 3.6 a day: three figures and a faded fourth
            x = W / 2 + (k - 1.5) * 150; y = 860; a = clamp(u * 3 - .9 - k * .15) * (.45 if k == 3 else 1)
            c.drawCircle(x, y, 30, E.P(E.C(*ICE, 240 * a))); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 34, y + 38, 68, 80), 22, 22), E.P(E.C(*ICE, 240 * a)))
        text(c, 'about 3 or 4 every day', W / 2, 1300, 54, YEL, clamp(u * 3 - 1.2))
        text(c, 'Source: U.S. Federal Highway Administration', W / 2, 1360, 30, GREY, clamp(u * 3 - 1.2))
    return sk(img, f)

# ---------------------------------------------------------------- shots
SPIN_LIGHTS = [(.68, .52), (.81, .52)]
def hook_frame(t, T):
    img = kb('spin', clamp(t / 2.0), 1.5, 1.68, (.52, .51), (.53, .52), 7, -5, im=flare(plate('spin'), SPIN_LIGHTS, T, .7))
    img = spinblur(img, 3.5 * (1 - clamp(t / 1.0)), (.5, .5))
    img = glints(img, T, .6, 1.0, 1.2)
    return snowfall(rumble(img, T, 7), T)

def S0(t, T):
    if t < 1.35: return hook_frame(t, T)
    return whip(shake(ptalk('cu_leo', t, (t - 1.35) / (D + PAD - 1.35), 1.0, 1.12, (.46, .47), (.46, .45)), t - 1.35, 12, 3), t - 1.35)

def S1(t, T):
    c = 1.7
    if t < c: return snowfall(glints(kb('approach', t / c, 1.0, 1.12, (.5, .5), (.5, .47)), T, .62, 1.0, .7), T, .8)
    return whip(snowfall(kb('int_front', (t - c) / (D + PAD - c), 1.3, 1.42, (.5, .52), (.5, .5)), T, .5), t - c)

def S2(t, T):
    c = 1.7
    if t < c: return ptalk('cu_mia', t, t / c, 1.08, 1.2, (.5, .44), (.5, .42), .012)
    return whip(glints(kb('ice_macro', (t - c) / (D + PAD - c), 1.0, 1.2, (.5, .55), (.5, .6)), T, .5, 1.0, 1.6), t - c)

def S3(t, T):
    c = 2.4
    if t < c: return xsec(T, t / c)
    return whip(glints(kb('rear', (t - c) / (D + PAD - c), 1.05, 1.18, (.5, .55), (.5, .52)), T, .6, 1.0, 1.2), t - c)

def S4(t, T):
    c = 1.7
    if t < c: return snowfall(kb('sign', t / c, 1.0, 1.1, (.5, .6), (.51, .6)), T)
    return whip(coldair(kb('side', (t - c) / (D + PAD - c), 1.0, 1.08), T, (t - c) / (D - c)), t - c)

def S5(t, T):
    c = 1.25
    if t < c:
        u = t / c; img = kb('rear_slide', u, 1.0, 1.18, (.5, .55), (.5, .55), 0, 7)
        return glints(shake(img, t, 10, 1.5), T, .6, 1.0)
    return whip(hook_frame(t - c + .6, T), t - c)

def S6(t, T):
    c = 1.25
    if t < c: return shake(ptalk('cu_leo', t, t / c, 1.02, 1.12, (.46, .47), (.46, .45), .016), t, 8, 2)
    u = (t - c) / (D + PAD - c); img = kb('pedals', u, 1.3 + .05 * abs(math.sin(t * 9)), 1.38, (.42, .58), (.42, .6))
    return whip(ring(img, .38, .52, 190, T, RED, clamp((t - c) * 4), 'BRAKE', .36), t - c)

def S7(t, T):
    c = 1.15
    if t < c: return ptalk('cu_mia', t, t / c, 1.15, 1.28, (.5, .44), (.5, .42), .016)
    u = (t - c) / (D + PAD - c); img = kb('pedals', u, 1.3, 1.42, (.6, .58), (.62, .6))
    img = ring(img, .63, .5, 170, T, GREEN, clamp((t - c) * 4), 'GAS: EASE OFF', .34, 52)
    return whip(xmark(img, .3, .53, 120, clamp((t - c - .3) * 4)), t - c)

def S8(t, T):
    c = 2.5
    if t < c: return dist_card(T, t / c)
    return whip(glints(kb('rear_slide', (t - c) / (D + PAD - c), 1.15, 1.3, (.5, .55), (.5, .55), 7, 9), T, .6, 1.0), t - c)

def S9(t, T):
    c = 1.6
    if t < c:
        img = kb('int_front', t / c, 1.3, 1.42, (.5, .52), (.48, .5), 6, 3)
        return ring(img, .48, .45, 90, T, GREEN, clamp(t * 3))
    return whip(steer_card(T, (t - c) / (D + PAD - c)), t - c)

def S10(t, T):
    c = 1.6
    if t < c: return glints(kb('rear', t / c, 1.15, 1.05, (.5, .55), (.5, .55), 6, 0), T, .6, 1.0)
    u = (t - c) / (D + PAD - c)
    return whip(hazards(kb('stopped', u, 1.0, 1.1, (.55, .5), (.58, .5)), T, [(.64, .55), (.86, .53)]), t - c)

def S11(t, T):
    c = 3.4
    if t < c: return stat_card(T, t / c)
    u = (t - c) / (D + PAD - c)
    return whip(snowfall(glints(kb('side', u, 1.08, 1.2, (.5, .5), (.47, .5)), T, .55, .8, .6), T, .7), t - c)

def S12(t, T):
    c = 1.35
    if t < c: return ptalk('cu_kai', t, t / c, 1.08, 1.2, (.5, .44), (.5, .42), .014)
    return whip(ptalk('cu_leo_ok', t, (t - c) / (D + PAD - c), 1.08, 1.16, (.5, .44), (.5, .42), .004), t - c)

def S13(t, T):
    a, b, e = 2.2, 4.7, (D + PAD) - .8
    if t < a: return glints(kb('ice_macro', t / a, 1.05, 1.35, (.5, .58), (.48, .62)), T, .5, 1.0, 1.8)
    if t < b: return whip(xsec(T, (t - a) / (b - a), see=True), t - a)
    if t < e: return whip(snowfall(kb('int_front', (t - b) / (e - b), 1.3, 1.45, (.5, .52), (.5, .5)), T, .5), t - b)
    return whip(hook_frame(0, T), t - e)    # loop: back to frame 1

# ---------------------------------------------------------------- overlays
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': "IT WASN'T|WATER", 'y': .11}]
    if idx == 1: o += [{'type': 'datestamp', 'text': 'THE CREEK BRIDGE · 2:04 AM', 'y': .08, 'from': .1}]
    if idx == 3: o += [{'type': 'label', 'text': 'BLACK ICE', 'pos': [.5, .14], 'color': ICE, 'from': wt('black') - .1, 'size': 1.4}]
    if idx == 4: o += [{'type': 'label', 'text': 'BRIDGES FREEZE FIRST', 'pos': [.5, .14], 'color': YEL, 'from': wt('bridges') - .1, 'size': 1.15}]
    if idx == 5: o += [{'type': 'label', 'text': 'SKID!', 'pos': [.5, .14], 'color': RED, 'from': .3, 'size': 1.4}]
    if idx == 7: o += [{'type': 'label', 'text': "DON'T SLAM THE BRAKES", 'pos': [.5, .14], 'color': RED, 'from': .2, 'size': 1.05}]
    if idx == 8: o += [{'type': 'badge', 'value': 'UP TO 10x', 'unit': 'LONGER TO STOP ON ICE', 'pos': [.5, .1], 'from': wt('ten') - .1, 'size': 66}]
    if idx == 9: o += [{'type': 'label', 'text': 'LOOK WHERE YOU WANT TO GO', 'pos': [.5, .14], 'color': GREEN, 'from': .2},
                       {'type': 'label', 'text': 'STEER THERE, GENTLY', 'pos': [.5, .2], 'color': WHITE, 'from': wt('Steer') - .05}]
    if idx == 10: o += [{'type': 'label', 'text': 'GRIP IS BACK', 'pos': [.5, .14], 'color': GREEN, 'from': wt('bit') - .1, 'size': 1.2}]
    if idx == 13: o += [{'type': 'label', 'text': 'BLACK ICE IS CLEAR', 'pos': [.5, .14], 'color': ICE, 'from': wt('clear') - .1, 'size': 1.15},
                        {'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'from': 4.8}]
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
