"""Animate every scene of the mystery Short "One more car came down than went up." over its Cycles plates (pass_plate.py):
2D camera moves, whip cuts, falling snow, headlight glare, and 2D cards (the pass log, the 1979 page, the receipt, the pump display, the clock).
python3 pass_anim.py <scene> [still_times...]  ->  pass/s<scene>/f_####.png + meta.json. Mystery captions sit at the TOP."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/pass'; CFG = json.load(open(f'{ROOT}/topic.json'))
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

# ---------------------------------------------------------------- headlight glare: find the brightest blobs of a plate, add bloom + horizontal streaks
GL = {}
def blobs(name, thr=245, n=4):
    if name not in GL:
        im = cv2.resize(cv2.imread(f'{ROOT}/plates/{name}.png'), (W, H)).max(2)
        m = (im >= thr).astype(np.uint8); k, lab, st, cen = cv2.connectedComponentsWithStats(m)
        order = sorted(range(1, k), key=lambda i: -st[i, cv2.CC_STAT_AREA])[:n]
        GL[name] = [(cen[i][0] / W, cen[i][1] / H, math.sqrt(st[i, cv2.CC_STAT_AREA])) for i in order if st[i, cv2.CC_STAT_AREA] > 30]
    return GL[name]
def glare(img, name, T, k=1.0, z=1.0, c=(.5, .5), zc=None):
    """bloom + streaks on the plate's headlights; z/c = the same zoom/centre as kb so the glare follows the push-in"""
    def f(cv):
        fl = 1 + .08 * math.sin(T * 23) + .05 * math.sin(T * 37)
        for (x, y, s) in blobs(name):
            px = (x - c[0]) * z * W + W / 2; py = (y - c[1]) * z * H + H / 2; r = s * z
            r = min(r, 160) * .5
            cv.drawCircle(px, py, r * 2.2 * fl, E.P(E.C(255, 200, 130, 70 * k), blur=r * 1.2, add=True))
            cv.drawCircle(px, py, r * .8, E.P(E.C(255, 245, 225, 120 * k), blur=r * .4, add=True))
            cv.drawOval(skia.Rect.MakeXYWH(px - r * 9 * fl, py - 5, r * 18 * fl, 10), E.P(E.C(255, 215, 160, 110 * k), blur=4, add=True))
    return sk(img, f)
def kbg(name, u, z0, z1, c0, c1, T, k=1.0):
    """push-in on a plate with glare locked to it"""
    t = ease(u); z = z0 + (z1 - z0) * t; cx = c0[0] + (c1[0] - c0[0]) * t; cy = c0[1] + (c1[1] - c0[1]) * t
    if z >= 1: cx = min(max(cx, 1 / (2 * z)), 1 - 1 / (2 * z)); cy = min(max(cy, 1 / (2 * z)), 1 - 1 / (2 * z))
    return glare(kb(name, u, z0, z1, c0, c1), name, T, k, z, (cx, cy))

# ---------------------------------------------------------------- 2D cards
INKB = (30, 35, 80); OLDINK = (70, 45, 25)
def page(c, col0, col1, rot=-3):
    c.save(); c.rotate(rot, W / 2, H / 2)
    c.drawRect(skia.Rect.MakeXYWH(W * .04, H * .15, W * .92, H * .72), E.P(E.C(80, 20, 15)))
    c.drawRect(skia.Rect.MakeXYWH(W * .07, H * .16, W * .86, H * .7), E.P(shader=E.radial(W * .4, H * .4, H * .7, [E.C(*col0), E.C(*col1)])))
    c.drawLine(W * .25, H * .17, W * .25, H * .85, E.P(E.C(200, 60, 50, 180), 'stroke', 3))
    for k in range(13): c.drawLine(W * .07, H * (.3 + k * .043), W * .93, H * (.3 + k * .043), E.P(E.C(120, 150, 200, 120), 'stroke', 2))
def log_card(T, up='0', down='0', row3=None, hi=0.0, write=1.0):
    """tonight's pass log: two big columns, UP and DOWN, in the clerk's handwriting"""
    def f(c):
        c.clear(E.C(18, 12, 8)); page(c, (205, 195, 170), (150, 138, 112))
        text(c, 'PASS LOG', W / 2, H * .225, 64, INKB, stroke=False)
        text(c, 'GATE SHUT 8:00 PM', W / 2, H * .275, 40, (150, 40, 30), stroke=False, tf=HAND)
        text(c, 'UP', W * .4, H * .37, 70, INKB, stroke=False); text(c, 'DOWN', W * .75, H * .37, 70, INKB, stroke=False)
        c.drawLine(W * .58, H * .32, W * .58, H * .72, E.P(E.C(*INKB, 200), 'stroke', 4))
        text(c, up, W * .4, H * .55, 260, INKB, stroke=False, tf=HAND)
        a = clamp(write); text(c, down, W * .75, H * .55, 260, (190, 25, 20) if hi > 0 else INKB, a, stroke=False, tf=HAND)
        if hi > 0:
            r = 170; p = skia.Path(); p.addArc(skia.Rect.MakeXYWH(W * .75 - r, H * .49 - r, 2 * r, 2 * r), -90, 360 * min(1, hi * 1.6))
            c.drawPath(p, E.P(E.C(220, 30, 20, 230), 'stroke', 10))
        if row3: text(c, row3, W / 2, H * .68, 52, (190, 25, 20), clamp(write), stroke=False, tf=HAND)
        c.restore(); c.drawCircle(W * .3, H * .35, H * .7, E.P(E.C(255, 170, 80, 14), blur=200, add=True))
    return sk(blank(), f)
OLD = [('DEC 7', 'blue pickup', 'X', 'X'), ('DEC 7', 'plow truck', 'X', 'X'), ('DEC 7', 'green sedan', 'X', '')]
def old_log_card(T, rows=3, hi=0.0, page1=True):
    """page one of the log, 1979: yellowed paper, my grandfather's handwriting, one DOWN box never ticked"""
    def f(c):
        c.clear(E.C(14, 10, 6)); page(c, (200, 172, 110), (140, 110, 60), rot=2)
        text(c, 'PASS LOG  -  DEC 1979', W / 2, H * .225, 58, OLDINK, stroke=False, tf=HAND)
        text(c, 'PAGE 1', W * .82, H * .27, 34, OLDINK, stroke=False, tf=HAND)
        for j, (lab, x) in enumerate((('CAR', W * .42), ('UP', W * .7), ('DOWN', W * .85))): text(c, lab, x, H * .33, 44, OLDINK, stroke=False)
        for k, (d, car, u, dn) in enumerate(OLD[:rows]):
            y = H * (.41 + k * .1); last = k == len(OLD) - 1
            text(c, d, W * .16, y, 40, OLDINK, stroke=False, tf=HAND); text(c, car, W * .42, y, 50, (120, 20, 15) if last and hi else OLDINK, stroke=False, tf=HAND)
            text(c, u, W * .7, y, 58, OLDINK, stroke=False, tf=HAND); text(c, dn if dn else '', W * .85, y, 58, OLDINK, stroke=False, tf=HAND)
            if last and hi > 0:
                r = 75; p = skia.Path(); p.addArc(skia.Rect.MakeXYWH(W * .85 - r, y - 20 - r, 2 * r, 2 * r), -90, 360 * min(1, hi * 1.6))
                c.drawPath(p, E.P(E.C(210, 30, 20, 230), 'stroke', 9))
        for k in range(40):   # age stains
            rr = np.random.default_rng(k).random(3); c.drawCircle(W * (.1 + .8 * rr[0]), H * (.2 + .6 * rr[1]), 20 + 70 * rr[2], E.P(E.C(120, 80, 30, 18), blur=30))
        c.restore(); c.drawCircle(W * .5, H * .4, H * .7, E.P(E.C(255, 160, 70, 14), blur=200, add=True))
    return sk(blank(), f)
def old_hi_center(): return (.8, .61)
def receipt_card(T, u):
    """the receipt printer feeding out: pump 3, $0.00, 1979"""
    lines = [('LAST GAS', 64), ('', 30), ('PUMP 3', 76), ('GALLONS   0.000', 52), ('TOTAL   $0.00', 78), ('', 30), ('12/07/1979', 70), ('12:04 AM', 52), ('THANK YOU', 44)]
    def f(c):
        c.clear(E.C(14, 14, 18)); c.drawCircle(W / 2, H * .2, H * .6, E.P(E.C(120, 200, 150, 30), blur=200, add=True))
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .1, H * .02, W * .8, H * .13), 30, 30, E.P(E.C(220, 220, 215))); c.drawRect(skia.Rect.MakeXYWH(W * .22, H * .13, W * .56, H * .015), E.P(E.C(20, 20, 20)))
        feed = H * (.12 + .7 * ease(min(1, u)))
        c.save(); c.clipRect(skia.Rect.MakeXYWH(0, H * .14, W, H)); top = H * .14 + feed - H * .82
        c.drawRect(skia.Rect.MakeXYWH(W * .24, H * .14, W * .52, feed), E.P(E.C(240, 238, 228)))
        y = top + 60
        for s, sz in lines:
            y += sz * 1.3
            if s: text(c, s, W / 2, y, sz, (190, 20, 20) if '1979' in s else (35, 35, 40), stroke=False)
        c.restore()
    return sk(blank(), f)
def receipt_hi(): return (.5, .63)
def pump_card(T, run=0.0):
    """pump 3's green display, counting on its own"""
    def f(c):
        c.drawPaint(E.P(shader=E.radial(W * .4, H * .35, H, [E.C(235, 235, 232), E.C(150, 150, 150)])))
        c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H * .12), E.P(E.C(150, 15, 12))); text(c, '3', W / 2, H * .095, 150, (255, 255, 255))
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .07, H * .25, W * .86, H * .42), 30, 30, E.P(E.C(20, 20, 24)))
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .11, H * .28, W * .78, H * .36), 18, 18, E.P(E.C(40, 120, 70)))
        g = run * 0.37; d = g * 0.0
        text(c, 'GALLONS', W * .5, H * .335, 44, (10, 40, 20), stroke=False)
        text(c, f'{g:6.3f}', W * .5, H * .45, 170, (10, 30, 15), stroke=False)
        text(c, 'SALE $', W * .5, H * .52, 44, (10, 40, 20), stroke=False)
        text(c, '0.00', W * .5, H * .62, 150, (10, 30, 15), stroke=False)
        c.drawCircle(W * .5, H * .46, H * .3, E.P(E.C(120, 255, 160, 40), blur=120, add=True))
        for k in range(3): c.drawRoundRect(skia.Rect.MakeXYWH(W * (.15 + k * .25), H * .74, W * .2, H * .06), 14, 14, E.P(E.C(200, 200, 200)))
    return sk(blank(), f)

# ---------------------------------------------------------------- scenes (line by line)
def HOOK(t, T):   # extreme close-up: the old sedan's headlights blazing through the snow, pushing in with shake
    img = shake(kbg('hook', t / 2.6, 1.12, 1.42, (.5, .5), (.52, .48), T, 1.0), t + .02, 14, 1.5)
    img = img * np.float32([.78, .92, 1.12]) * (.75 + .25 * VIGM)   # warm the lamps, crush the edges: bright warm subject on dark
    return snow(img, T, 1.0, 260, 1.4)
def S0(t, T):
    c = wt('went') - .1
    if t < c: return HOOK(t, T)
    u = t - c; return whip(shake(kb(None, u / 1.5, 1.05, 1.2, (.5, .5), (.75, .5), im=log_card(T, '0', '1', hi=0.0)), u, 10, 4), u)
def S1(t, T):
    c1 = wt('log') - .1
    if t < c1: return snow(kb('ext_wide', t / c1, 1.0, 1.25, (.5, .55), (.48, .5)), T, .9)
    u = t - c1; c2 = wt('car') - .1 - c1
    if u < c2: return whip(kb('store_wide', u / c2, 1.0, 1.15, (.6, .55), (.65, .5)), u)
    u2 = u - c2; return whip(kb('log_desk', u2 / 1.6, 1.0, 1.15, (.5, .55), (.45, .6)), u2)
def S2(t, T):
    c1 = wt('gate') - .1; c2 = wt('Up') - .1
    if t < c1: return snow(kb('gate', t / c1, 1.15, 1.3, (.5, .5), (.55, .48)), T, 1.2, 320, 1.3)
    if t < c2: u = t - c1; return whip(snow(kb('gate', u / (c2 - c1), 1.4, 1.75, (.7, .52), (.72, .55)), T, 1.0, 300), u)
    u = t - c2; return whip(kb(None, u / 2, 1.0, 1.1, (.5, .5), (.55, .48), im=log_card(T, '0', '0')), u)
def S3(t, T):
    c = wt('headlights') - .1
    if t < c: return whip(clock_card(T, 12, 0, t / c), t)
    u = t - c; return whip(snow(kbg('road_lights', u / 2.2, 1.5, 2.3, (.42, .5), (.41, .49), T, 1.0), T, 1.0, 240), u)
def S4(t, T):
    c = wt('pump') - .1
    if t < c: return snow(kb('sedan_pump', t / c, 1.0, 1.2, (.5, .55), (.6, .55)), T)
    u = t - c; return whip(snow(kb('pump3', u / 1.6, 1.0, 1.15, (.45, .4), (.42, .38)), T, .8), u)
def S5(t, T):
    c = wt('pump') - .1
    if t < c: return snow(kb('window_car', t / c, 1.3, 1.7, (.45, .55), (.4, .56)), T * .4, .4, near=.6)
    u = t - c; return whip(shake(kb(None, u / 2, 1.0, 1.1, (.5, .45), (.5, .45), im=pump_card(T, max(0, u - .3))), u, 6, 5), u)
def S6(t, T):
    c = wt('Zero') - .1; c2 = wt('Nineteen') - .1
    if t < c: return whip(receipt_card(T, t / c * .5), t)
    if t < c2: u = t - c; return kb(None, u / (c2 - c), 1.0, 1.15, (.5, .5), (.5, .45), im=receipt_card(T, .5 + .5 * u / (c2 - c)))
    u = t - c2; return shake(kb(None, u / 1.2, 1.15, 1.6, (.5, .45), receipt_hi(), im=receipt_card(T, 1.0)), u, 10, 5)
def S7(t, T):
    c = wt('Nothing') - .1; LED = (.58, .5)
    if t < c: return wave(led_pulse(kb('radio', t / c, 1.0, 1.15, (.5, .5), (.55, .5)), T, LED[0], LED[1]), T, 1.0, .82)
    u = t - c; return whip(snow(kb('plow', u / 2, 1.0, 1.2, (.5, .5), (.5, .45)), T, 1.0, 240), u)
def S8(t, T):
    c = wt('tracks') - .1
    if t < c: return snow(kb('window_empty', t / c, 1.0, 1.15, (.6, .45), (.65, .42)), T * .4, .4, near=.6)
    u = t - c; return whip(snow(kb('tracks_end', u / 2, 1.0, 1.3, (.5, .6), (.55, .5)), T, .9), u)
def S9(t, T):
    c = wt('grandfather') - .1
    if t < c: return kb('log_desk', t / c, 1.1, 1.3, (.5, .6), (.5, .62))
    u = t - c; return whip(flash(kb(None, u / 2, 1.0, 1.12, (.5, .5), (.5, .45), im=old_log_card(T, 3)), u, 40, 6), u)
def S10(t, T):
    c = wt('sedan') - .1; c2 = wt('Never') - .1
    if t < c: return kb(None, t / c, 1.1, 1.3, (.5, .45), (.45, .58), im=old_log_card(T, 3))
    if t < c2: u = t - c; return kb(None, u / (c2 - c), 1.3, 1.5, (.45, .6), (.65, .61), im=old_log_card(T, 3, hi=0.01))
    u = t - c2; return shake(kb(None, u / 2, 1.5, 1.8, (.65, .61), old_hi_center(), im=old_log_card(T, 3, hi=u)), u, 8, 4)
def S11(t, T):
    c = wt('never') - .1
    if t < c: return snow(kb('sedan_pump', t / c, 1.15, 1.35, (.55, .55), (.62, .55)), T, .7)
    u = t - c; return whip(kb('kai_w', u / 2.5, 1.2, 1.35, (.5, .6), (.5, .62)), u)
def S12(t, T):
    c = wt('finally') - .1
    if t < c: return kb('kai_s', t / c, 1.2, 1.4, (.5, .6), (.5, .63))
    u = t - c; return whip(snow(kb('ext_wide', u / 2, 1.1, 1.3, (.45, .5), (.4, .5)), T, 1.0), u)
def S13(t, T):
    c = wt('Up') - .1; c2 = wt('one') - .1; end = D + PAD - .55
    if t < c: return kb('kai_n', t / c, 1.2, 1.3, (.5, .6), (.5, .6))
    if t < c2: u = t - c; return whip(kb(None, u / (c2 - c), 1.0, 1.1, (.5, .5), (.6, .5), im=log_card(T, '0', '1', write=0)), u)
    if t < end: u = t - c2; return kb(None, u / (end - c2), 1.1, 1.3, (.6, .5), (.75, .5), im=log_card(T, '0', '1', hi=u, write=u * 3))
    u = t - end; return whip(HOOK(u, T), u)   # loop: lands on the hook frame (headlights)

def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': '1 MORE CAR|CAME DOWN', 'y': .72}]
    if idx == 2: o += [{'type': 'label', 'text': 'PASS CLOSED', 'pos': [.5, .84], 'color': YEL, 'from': wt('gate') - .05, 'to': wt('Up') - .15}]
    if idx == 3: o += [{'type': 'label', 'text': '12:00 AM', 'pos': [.5, .84], 'color': YEL, 'from': .1, 'to': wt('headlights') - .15}]
    if idx == 11: o += [{'type': 'label', 'text': '47 YEARS', 'pos': [.5, .82], 'color': YEL, 'from': wt('Forty') - .05}]
    if idx == 13: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'y': .82, 'from': .3, 'to': D + PAD - .7}]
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
