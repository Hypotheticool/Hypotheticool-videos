"""Animate every scene of the mystery Short "The elevator stopped at thirteen." over its Cycles plates
(2D camera moves, whip cuts, falling snow, the floor-indicator card, the log-book card, the 2:00 clock, phone LED + voice wave).
python3 l13_anim.py <scene> [still_times...]  ->  lift13/s<scene>/f_####.png + meta.json (overlays read by compose.py)
Mystery captions sit at the TOP, so overlays here stay in the middle/lower half."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/lift13'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
T0 = sum(CFG['durs'][:idx])
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, RED = (255, 222, 40), (255, 255, 255), (255, 60, 40)

def wt(word, line=None, end=False, nth=0):
    """local scene time (s) when `word` is spoken in this scene's line (pauses respected)"""
    li = idx if line is None else line; raw_ = CFG['lines'][li]; words = E.shown(raw_).split()
    clip = CFG['durs'][li] - E.lead(li) - E.GAP; tt = E.line_word_times(raw_, clip); n = 0
    for k, w in enumerate(words):
        if word.lower() in w.lower():
            if n == nth: return XF + E.lead(li) + tt[k][1 if end else 0]
            n += 1
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .6 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .22, 0, 1) * 1.6)[..., None]
PL = {}
def plate(name):
    """plates: upscale + grade (navy shadows, warm highlights) + vignette"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR).astype(np.float32)
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC); lum = im.mean(2, keepdims=True) / 255
        im = im * .95 + (1 - lum) * np.float32([22, 8, 0]) * .9 - 2
        im = ink(im)
        PL[name] = np.clip(im * (.92 + .14 * lum) * VIGM, 0, 255)
    return PL[name]
def ink(im):
    """2D ink pass: dark cartoon edges from a luminance edge map (2-3 px)"""
    g = cv2.GaussianBlur(im.mean(2), (0, 0), 1.2)
    e = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
    m = np.clip((e - 28) / 60, 0, 1); m = cv2.dilate(m, np.ones((2, 2), np.uint8))
    return im * (1 - .55 * m[..., None])
def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    if z >= 1: cx = min(max(cx, W / (2 * z)), W - W / (2 * z)); cy = min(max(cy, H / (2 * z)), H - H / (2 * z))   # never zoom past the plate edge
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=4.0):
    a = amp * math.exp(-max(t, 0) * decay)
    if t < 0 or a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def whip(img, t, dur=.12, vertical=False):
    if t >= dur or t < 0: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)
def flash(img, t, k=200, decay=8): return img + (k * math.exp(-t * decay) if t >= 0 else 0)
def tint(img, col, k): return img * (1 - k) + img * np.float32(col)[None, None, :] / 255 * k * 1.6

def sk(img, fn):
    a = np.clip(img, 0, 255).astype(np.uint8); bgra = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    s = skia.Surface(W, H); c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0)
    fn(c); return s.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def blank(col=(0, 0, 0)): return np.zeros((H, W, 3), np.float32) + np.float32(col)
def font(sz, tf=None): return skia.Font(tf or E.TF, sz)
HAND = skia.Typeface.MakeFromName('DejaVu Sans', skia.FontStyle.Italic()) or E.TF
def text(c, s, x, y, sz, col=(255, 255, 255), a=1.0, center=True, stroke=True, tf=None):
    f = font(sz, tf); w = f.measureText(s) if center else 0
    if stroke: c.drawString(s, x - w / 2, y, f, E.P(E.C(0, 0, 0, 200 * a), 'stroke', max(6, sz // 8)))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*col, 255 * a)))

SNOW = np.random.default_rng(5).random((260, 4))
def snow(img, T, k=1.0, speed=170, near=1.0):
    def f(c):
        for x, y, z, b in SNOW:
            v = speed * (.4 + z); r = (2 + 7 * z * z) * near
            py = (y * (H + 100) + T * v) % (H + 100) - 50; px = (x * W + math.sin(T * (.6 + z) + y * 20) * 40 * z) % W
            c.drawCircle(px, py, r, E.P(E.C(235, 240, 255, (90 + 140 * z * b) * k), blur=1.2 + 2 * (1 - z)))
    return sk(img, f)

# ---------------------------------------------------------------- 2D cards
def indicator_card(num, T, u=0.0, flick=0.0, arrow=True):
    """extreme close-up of the brass floor indicator: big red lit digits in a dark window, glow, an up arrow"""
    def f(c):
        c.drawPaint(E.P(shader=E.radial(W * .35, H * .3, H * .9, [E.C(140, 96, 40), E.C(60, 38, 14), E.C(14, 9, 4)])))
        for k in range(14):   # brushed brass streaks
            y = H * (k / 14); c.drawLine(0, y, W, y + 40, E.P(E.C(255, 220, 150, 10), 'stroke', 30, blur=12))
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .08, H * .28, W * .84, H * .38), 40, 40, E.P(E.C(40, 26, 10), 'stroke', 26))
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .1, H * .29, W * .8, H * .36), 30, 30, E.P(E.C(10, 3, 3)))
        for sx in (-1, 1):   # screws
            for sy in (-1, 1): c.drawCircle(W / 2 + sx * W * .43, H * .47 + sy * H * .2, 18, E.P(E.C(200, 160, 90)))
        on = 1.0 - flick * (.5 + .5 * math.sin(T * 47) > .6)
        f_ = font(560); s = str(num); w = f_.measureText(s)
        c.drawString(s, W / 2 - w / 2, H * .55, f_, E.P(E.C(255, 30, 10, 200 * on), blur=60, add=True))
        c.drawString(s, W / 2 - w / 2, H * .55, f_, E.P(E.C(255, 25 + 20 * on, 10, 255 * (.25 + .75 * on))))
        c.drawString(s, W / 2 - w / 2, H * .55, f_, E.P(E.C(255, 200, 150, 160 * on), 'stroke', 6, blur=4))
        if arrow:
            p = skia.Path(); ax, ay = W / 2, H * .235
            p.moveTo(ax - 55, ay + 40); p.lineTo(ax, ay - 30); p.lineTo(ax + 55, ay + 40); p.close(); c.drawPath(p, E.P(E.C(255, 60, 30, 230 * on)))
        c.drawCircle(W / 2, H * .47, H * .4, E.P(E.C(255, 40, 20, 40 * on), blur=160, add=True))
    img = sk(blank(), f)
    return kb(None, u, 1.0, 1.0, im=img) if u == 0 else img
def clock_card(T, hour, minute, u=0.0):
    def f(c):
        c.clear(E.C(16, 12, 8)); cx, cy, R = W / 2, H * .5, 450 * (1 + .06 * ease(u))
        c.drawCircle(cx, cy, R * 1.12, E.P(E.C(150, 105, 45))); c.drawCircle(cx, cy, R, E.P(shader=E.radial(cx - R * .3, cy - R * .3, R * 1.6, [E.C(240, 232, 210), E.C(170, 160, 135)])))
        for k in range(60):
            a = k / 60 * 2 * math.pi; r0 = R * (.86 if k % 5 == 0 else .92)
            c.drawLine(cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * R * .97, cy - math.cos(a) * R * .97, E.P(E.C(20, 20, 20), 'stroke', 12 if k % 5 == 0 else 4))
        for k in range(1, 13):
            a = k / 12 * 2 * math.pi; text(c, str(k), cx + math.sin(a) * R * .72, cy - math.cos(a) * R * .72 + 30, 84, (25, 25, 25), stroke=False)
        ha = (hour % 12 + minute / 60) / 12 * 2 * math.pi; ma = minute / 60 * 2 * math.pi; sa = (int(T) % 60) / 60 * 2 * math.pi
        c.drawLine(cx, cy, cx + math.sin(ha) * R * .5, cy - math.cos(ha) * R * .5, E.P(E.C(15, 15, 15), 'stroke', 30))
        c.drawLine(cx, cy, cx + math.sin(ma) * R * .78, cy - math.cos(ma) * R * .78, E.P(E.C(15, 15, 15), 'stroke', 18))
        c.drawLine(cx, cy, cx + math.sin(sa) * R * .84, cy - math.cos(sa) * R * .84, E.P(E.C(170, 30, 25), 'stroke', 6))
        c.drawCircle(cx, cy, 26, E.P(E.C(15, 15, 15)))
        c.drawCircle(cx, cy, R * 1.5, E.P(E.C(255, 180, 90, 40), blur=140, add=True))
    return sk(blank(), f)
LOG = [('NOV 28', '2:00', '0'), ('NOV 29', '2:00', '0'), ('NOV 30', '2:00', '0'), ('DEC 1', '2:00', '0'), ('DEC 2', '2:00', '0'), ('DEC 3', '2:00', '1 passenger')]
def log_card(T, rows=5, hi=None, k_hi=0.0):
    """the doorman's log book, open: ruled page, a column of zeros in his handwriting"""
    def f(c):
        c.clear(E.C(20, 14, 9))
        c.save(); c.rotate(-3, W / 2, H / 2)
        c.drawRect(skia.Rect.MakeXYWH(W * .04, H * .17, W * .92, H * .7), E.P(E.C(25, 40, 90)))
        c.drawRect(skia.Rect.MakeXYWH(W * .07, H * .18, W * .86, H * .68), E.P(shader=E.radial(W * .4, H * .4, H * .7, [E.C(196, 186, 160), E.C(150, 138, 110)])))
        c.drawLine(W * .28, H * .19, W * .28, H * .85, E.P(E.C(200, 60, 50, 200), 'stroke', 3))
        text(c, 'ELEVATOR LOG - NIGHT', W / 2, H * .235, 50, (40, 50, 90), stroke=False)
        text(c, 'DATE', W * .17, H * .29, 36, (60, 70, 110), stroke=False); text(c, 'TIME', W * .4, H * .29, 36, (60, 70, 110), stroke=False); text(c, 'PASSENGERS', W * .72, H * .29, 36, (60, 70, 110), stroke=False)
        for k in range(12): c.drawLine(W * .07, H * (.31 + k * .045), W * .93, H * (.31 + k * .045), E.P(E.C(120, 150, 200, 160), 'stroke', 2))
        for k, (d, t, p) in enumerate(LOG[:rows]):
            y = H * (.345 + k * .09); a = 1.0
            col = (200, 30, 20) if k == hi else (30, 35, 70)
            text(c, d, W * .17, y, 46, (30, 35, 70), stroke=False, tf=HAND); text(c, t, W * .4, y, 50, (30, 35, 70), stroke=False, tf=HAND)
            text(c, p, W * .72, y, 62 if k == hi else 56, col, stroke=False, tf=HAND)
            if k == hi and k_hi > 0: c.drawRoundRect(skia.Rect.MakeXYWH(W * .47, y - 70, W * .48 * min(1, k_hi * 2), 95), 30, 30, E.P(E.C(220, 30, 20, 220), 'stroke', 8))
        c.restore()
        c.drawCircle(W * .3, H * .35, H * .7, E.P(E.C(255, 170, 80, 12), blur=200, add=True))
    return sk(blank(), f)
def log_hi_center(k): return (.64, (.345 + k * .09 - .03))

def led_pulse(img, T, x, y, k=1.0):
    def f(c):
        a = (.5 + .5 * math.sin(T * 14)) * k
        c.drawCircle(W * x, H * y, 120, E.P(E.C(255, 40, 20, 140 * a), blur=50, add=True))
        for j in range(3):
            ph = (T * 1.2 + j / 3) % 1.0; c.drawCircle(W * x, H * y, 60 + 480 * ph, E.P(E.C(255, 120, 90, 110 * (1 - ph) * k), 'stroke', 6))
    return sk(img, f)
def wave(img, T, k=1.0, y=.8):
    def f(c):
        pts = []
        for i in range(120):
            x = W * (.1 + .8 * i / 119); a = (math.sin(i * .9 + T * 31) * math.sin(i * .23 + T * 7)) * 80 * k * (.3 + .7 * abs(math.sin(T * 5 + i * .05)))
            pts.append((x, H * y + a))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]): c.drawLine(x0, y0, x1, y1, E.P(E.C(255, 90, 70, 230), 'stroke', 6))
    return sk(img, f)
def glow_at(img, x, y, r, col, k):
    def f(c): c.drawCircle(W * x, H * y, r, E.P(E.C(*col, 200 * k), blur=r * .5, add=True))
    return sk(img, f)

# ---------------------------------------------------------------- scenes
def S0(t, T):   # HOOK: the indicator lit 13, pushing in, shaking; then the doorman's face in red light
    c = 1.25
    if t < c: return shake(kb(None, t / 2.0, 1.12, 1.35, (.5, .47), (.5, .47), im=indicator_card(13, T, flick=.4)), t + .02, 16, 1.6)
    u = t - c; img = tint(kb('kai_s', u / 1.8, 1.15, 1.35, (.5, .44), (.5, .42)), (255, 70, 50), .35 + .1 * math.sin(T * 40))
    return whip(shake(img, u, 10, 4), u)
def S1(t, T):
    c = wt('twelve') - .1
    if t < c: return snow(kb('ext', t / c, 1.0, 1.12, (.5, .62), (.5, .5)), T)
    u = t - c; return whip(snow(kb('ext', u / 2, 1.2, 1.35, (.5, .45), (.5, .4)), T), u, vertical=True)
def S2(t, T):
    c1 = wt('At') - .1; c2 = wt('comes') - .1; c3 = wt('log') - .1
    if t < c1: return kb('lobby_wide', t / c1, 1.0, 1.18, (.5, .5), (.58, .48))
    if t < c2: u = t - c1; return whip(clock_card(T, 2, 0, u / (c2 - c1)), u)
    if t < c3: u = t - c2; return whip(kb('elev_closed', u / (c3 - c2), 1.0, 1.15, (.5, .45), (.5, .35)), u)
    u = t - c3; return whip(kb(None, u / 2.2, 1.05, 1.3, (.5, .5), log_hi_center(4), im=log_card(T, 5)), u)
def S3(t, T):
    c = wt('opened') - .1; c2 = wt('snow') - .1
    if t < c: return kb('elev_closed', t / c, 1.15, 1.25, (.5, .4), (.5, .45))
    if t < c2: u = t - c; return whip(flash(kb('elev_open', u / 1.5, 1.0, 1.15, (.5, .5), (.45, .55)), u, 70, 6), u)
    u = t - c2; return whip(snow(kb('snow_in', u / 2, 1.0, 1.15, (.5, .55), (.5, .6)), T * .3, .5), u)
def S4(t, T):
    c = wt('straight') - .1
    if t < c: return kb('prints', t / c, 1.0, 1.2, (.5, .55), (.42, .6))
    u = t - c; return whip(kb('lobby_wide', u / 1.8, 1.25, 1.55, (.6, .5), (.62, .48)), u)
def S5(t, T):
    c = wt('Nobody') - .1; cb = wt('locked') - .1
    if t < cb: return snow(kb('frontdoor', t / cb, 1.0, 1.1, (.5, .5), (.47, .48)), T, .8, near=.7)
    if t < c: u = t - cb; return snow(kb('frontdoor', u / 1.2, 1.6, 1.9, (.47, .42), (.47, .42)), T, .6, near=.7)
    u = t - c; return whip(kb('kai_w', u / 2, 1.0, 1.12, (.5, .45), (.5, .42)), u)
def S6(t, T):
    c1 = wt('handwriting') - .1; c2 = wt('One') - .1
    if t < c1: return kb(None, t / c1, 1.0, 1.15, (.5, .5), (.5, .55), im=log_card(T, 6))
    if t < c2: u = t - c1; return kb(None, u / (c2 - c1), 1.3, 1.6, log_hi_center(5), log_hi_center(5), im=log_card(T, 6))
    u = t - c2
    if u < 1.3: return shake(kb(None, u / 1.3, 1.6, 1.8, log_hi_center(5), log_hi_center(5), im=log_card(T, 6, hi=5, k_hi=u)), u, 10, 5)
    u2 = u - 1.3; return whip(kb('kai_sur', u2 / 2, 1.05, 1.2, (.5, .45), (.5, .42)), u2)
def S7(t, T):
    c = wt('Above') - .1; LED = (.67, .57)
    if t < c: return wave(led_pulse(kb('phone', t / c, 1.0, 1.15, (.55, .52), (.6, .55)), T, LED[0], LED[1]), T, 1.0, .82)
    u = t - c; return whip(shake(kb('kai_s', u / 1.5, 1.15, 1.3, (.5, .43), (.5, .4)), u, 8, 4), u)
def S8(t, T):
    c = wt('Twelve') - .1; c2 = wt('top') - .1
    if t < c: return snow(kb('ext', t / c, 1.3, 1.6, (.5, .4), (.55, .3)), T)
    u = t - c; return whip(glow_at(snow(kb('ext_top', u / 2.2, 1.15, 1.45, (.55, .7), (.62, .66)), T, .8), .62, .66, 120, (255, 190, 110), .25 + .2 * math.sin(T * 6)), u, vertical=True)
def S9(t, T):
    c = wt('Above') - .1; c2 = wt('button') - .1
    if t < c:
        n = 9 + min(3, int(t / (c / 4))); return kb(None, 0, 1.0, 1.0, im=indicator_card(n, T))
    if t < c2: u = t - c; return whip(kb('panel', u / (c2 - c), 1.0, 1.2, (.5, .5), (.5, .33)), u)
    u = t - c2; img = kb('panel', u / 2, 1.2, 1.6, (.5, .33), (.5, .26))
    return img
def S10(t, T):
    c = wt('desk') - .1
    if t < c: return flash(kb('out13', t / c, 1.0, 1.15, (.55, .5), (.6, .5)), t - .05, 50, 6)
    u = t - c; return whip(kb('out13', u / 2, 1.5, 1.9, (.66, .47), (.68, .45)), u)
def S11(t, T):
    c = wt('writing') - .1
    if t < c: return kb('double_back', t / c, 1.0, 1.1, (.5, .45), (.5, .42))
    u = t - c; return kb('double_back', u / 2.5, 1.35, 1.6, (.45, .55), (.42, .58))
def S12(t, T):
    c = wt('pointed') - .1
    if t < c: return kb('double_back', t / c, 1.1, 1.18, (.5, .42), (.5, .4))
    u = t - c; return whip(shake(kb('double_point', u / 2, 1.0, 1.2, (.5, .5), (.55, .6)), u, 9, 4), u)
def S13(t, T):
    return shake(kb('boots', t / (D + PAD), 1.0, 1.25, (.5, .55), (.5, .62)), t - .05, 8, 3)
def S14(t, T):
    c = wt('light') - .1; end = D + PAD - .6
    if t < c:
        img = kb('doors_closing', t / c, 1.0, 1.2, (.5, .5), (.5, .5))
        g = clamp(t / c); return img * (1 - .4 * g)
    if t < end:
        u = t - c; n = 12 if u < (end - c) * .55 else 13
        return whip(shake(kb(None, u / (end - c), 1.0, 1.12, (.5, .47), (.5, .47), im=indicator_card(n, T, flick=.3 if n == 13 else 0)), u - (end - c) * .55, 10, 4), u)
    u = t - end   # loop: lands on the hook frame (13, pushed in)
    return shake(kb(None, 0, 1.12, 1.12, (.5, .47), (.5, .47), im=indicator_card(13, T, flick=.4)), u + .02, 16, 1.6)

def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'THERE IS NO|FLOOR 13', 'y': .72}]
    if idx == 1: o += [{'type': 'label', 'text': '12 FLOORS', 'pos': [.5, .82], 'color': YEL, 'from': wt('twelve') - .05}]
    if idx == 2: o += [{'type': 'label', 'text': '2:00 AM', 'pos': [.5, .84], 'color': YEL, 'from': wt('At') - .05, 'to': wt('comes') - .15}]
    if idx == 8: o += [{'type': 'label', 'text': '12 = TOP FLOOR', 'pos': [.5, .82], 'color': YEL, 'from': wt('Twelve') - .05}]
    if idx == 14: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'y': .8, 'from': .3, 'to': D + PAD - .7}]
    return o

FN = globals()[f'S{idx}']
os.makedirs(f'{ROOT}/s{idx}', exist_ok=True)
if len(sys.argv) > 2:
    for ts in sys.argv[2:]:
        t = float(ts); img = FN(t, t + T0); cv2.imwrite(f'{ROOT}/still_{idx}_{ts}.jpg', np.clip(img, 0, 255).astype(np.uint8)[::2, ::2], [cv2.IMWRITE_JPEG_QUALITY, 85])
    sys.exit()
for f in range(1, NF + 1):
    t = (f - 1) / FPS; img = FN(t, t + T0)
    cv2.imwrite(f'{ROOT}/s{idx}/f_{f:04d}.png', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
json.dump({'frames': NF, 'overlays': overlays()}, open(f'{ROOT}/s{idx}/meta.json', 'w'))
print('scene', idx, 'frames', NF)
