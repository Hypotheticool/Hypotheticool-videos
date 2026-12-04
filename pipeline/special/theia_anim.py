"""Animate every scene of "What if a planet the size of Mars hit Earth?" over its Cycles plates (2D camera moves, cuts,
impact flash, molten ejecta streaks, steam, to-scale cards, cutaway labels). Plates come from theia_plate.py.
python3 theia_anim.py <scene> [still_times...]  ->  theia/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/theia'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, TEAL, GREY, ORANGE, PINK = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 95, 80), (90, 220, 210), (200, 210, 220), (255, 170, 60), (255, 90, 160)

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

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
PL = {}
GRADE = {'contact': (1.05, 1.05), 'approach': (1.05, 1.1), 'size': (1.0, 1.15), 'ocean': (1.05, 1.05), 'molten': (1.0, 1.0),
         'magma': (1.0, 1.0), 'young': (1.0, 1.1), 'earthmoon': (1.05, 1.1), 'cut': (1.0, 1.1), 'night': (1.0, 1.25)}
def plate(name):
    """load, upscale, grade into one palette: deep navy shadows, warm highlights, vignette"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32) / 255; g, k = GRADE.get(name, (1.1, 1.0))
        im = np.clip(im ** g * k, 0, 1)
        lum = im.mean(2, keepdims=True)
        im = im * 255 * .96 + (1 - lum) * np.float32([22, 8, 0]) * .8 + lum * lum * np.float32([0, 5, 12])
        im = im * VIGM; PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=None, rot=0.0, im=None):
    c1 = c1 or c0; im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(6, 4, 3))
def kbpt(u, z0, z1, c0, c1, p):
    """where plate point p (0..1) lands on screen for the same kb() move"""
    c1 = c1 or c0; t = ease(u); z = z0 + (z1 - z0) * t; cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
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
SP = np.random.default_rng(3).random((260, 4))
def stars_drift(img, T, k=.6):
    lay = np.zeros_like(img)
    for x, y, s, b in SP[:120]:
        px = int((x * W - T * 8 * s) % W); py = int(y * H); v = (40 + 120 * b) * k * (.7 + .3 * math.sin(T * 3 + x * 20))
        cv2.circle(lay, (px, py), 1, (v, v, v), -1, cv2.LINE_AA)
    return img + lay
def ejecta(img, x, y, t, k=1.0, spread=(-2.6, -.4), n=90, speed=900, col=(40, 140, 255)):
    """glowing molten streaks flying out of (x, y) in a fan of angles (radians, screen; -pi/2 = up)"""
    lay = np.zeros_like(img)
    for i, (a, b, s, c) in enumerate(SP[:n]):
        ang = spread[0] + (spread[1] - spread[0]) * a; ph = (t * (.35 + .65 * s) + b) % 1.0
        r1 = ph * speed * (.5 + s); r0 = max(0, r1 - 40 - 140 * s)
        x0, y0 = x + math.cos(ang) * r0, y + math.sin(ang) * r0 + 260 * ph * ph
        x1, y1 = x + math.cos(ang) * r1, y + math.sin(ang) * r1 + 300 * ph * ph
        v = (1 - ph) * k; cv2.line(lay, (int(x0), int(y0)), (int(x1), int(y1)), tuple(cc * v * (.5 + .5 * c) for cc in col), 2 + int(5 * s), cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 3) * 1.6 + lay * .8
def embers(img, T, k=1.0, rise=1.0):
    lay = np.zeros_like(img)
    for x, y, s, b in SP[:180]:
        px = int((x * W + math.sin(T * 1.3 + y * 9) * 30) % W); py = int((y * H - T * (60 + 160 * s) * rise) % H)
        v = (90 + 160 * b) * k; cv2.circle(lay, (px, py), 1 + int(s * 3), (v * .25, v * .6, v), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.3) * 1.4
def steam(img, T, k):
    """rising white haze over the ocean (boiling)"""
    lay = np.zeros((H // 4, W // 4, 3), np.float32)
    for x, y, s, b in SP[:70]:
        px = (x * W + math.sin(T * .7 + b * 6) * 40) / 4; py = ((y * H - T * (90 + 120 * s)) % H) / 4
        cv2.circle(lay, (int(px), int(py)), int(10 + 26 * s), (210, 215, 220), -1, cv2.LINE_AA)
    lay = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 8), (W, H)); return img * (1 - .25 * k) + lay * .55 * k
def flash(img, t, k=220, decay=7, col=(1, 1, 1)): return img + np.float32(col) * k * math.exp(-max(t, 0) * decay)

# ---------------------------------------------------------------- shots
CP = pts('contact')['contact']
def contact(T, u, z0=1.2, z1=1.45, c0=None, c1=None, t_imp=None):
    c0 = c0 or (CP[0] + .02, CP[1] + .06); c1 = c1 or c0
    img = kb('contact', u, z0, z1, c0, c1, rot=.6 * math.sin(T * 1.9)); x, y, z = kbpt(u, z0, z1, c0, c1, CP)
    img = glowdot(img, x, y, 230 * z, (30, 110, 255), 1.1 + .25 * math.sin(T * 19))
    img = glowdot(img, x, y, 70 * z, (200, 235, 255), 1.6)
    img = ejecta(img, x, y, T * 1.3, 1.3, (-2.9, -.25), 130, 1100 * z, (30, 120, 255))
    return stars_drift(img, T, .4)
def hook_frame(T, u=None): return shake(contact(T, (T / 2.4) if u is None else u, 1.3, 1.62), T + .4, 9, 1.0)
AP = pts('approach')
def approach(T, u, z0=1.0, z1=1.15, c0=(.5, .5), c1=None):
    img = kb('approach', u, z0, z1, c0, c1 or c0); return stars_drift(img, T, .5)
def size(T, u, z0=1.0, z1=1.06, c0=(.5, .5), c1=None): return stars_drift(kb('size', u, z0, z1, c0, c1 or c0), T, .4)
def ocean(T, u, z0=1.0, z1=1.1, c0=(.5, .5), c1=None): return stars_drift(kb('ocean', u, z0, z1, c0, c1 or c0), T, .4)
def molten(T, u, z0=1.0, z1=1.1, c0=(.5, .5), c1=None):
    img = kb('molten', u, z0, z1, c0, c1 or c0, rot=2 * u); img = img * np.float32(1 + .05 * math.sin(T * 7)); return stars_drift(img, T, .4)
def magma(T, u, z0=1.05, z1=1.18, c0=(.5, .5), c1=None):
    img = kb('magma', u, z0, z1, c0, c1 or c0); img = img * np.float32(1 + .07 * math.sin(T * 9) + .04 * math.sin(T * 23)); return embers(img, T, 1.1, 1.0)
def young(T, u, z0=1.0, z1=1.15, c0=(.5, .5), c1=None): return stars_drift(kb('young', u, z0, z1, c0, c1 or c0), T, .5)
def earthmoon(T, u, z0=1.0, z1=1.1, c0=(.5, .5), c1=None): return stars_drift(kb('earthmoon', u, z0, z1, c0, c1 or c0), T, .5)
def cutaway(T, u, z0=1.0, z1=1.1, c0=(.5, .5), c1=None): return stars_drift(kb('cut', u, z0, z1, c0, c1 or c0), T, .3)
def night(T, u, z0=1.0, z1=1.15, c0=(.5, .5), c1=None): return stars_drift(kb('night', u, z0, z1, c0, c1 or c0), T, .25)

def rock_in(T, u):
    """a ~400-mile rock (bright dot + trail) streaking down onto the ocean"""
    img = ocean(T, u, 1.0, 1.12); p = pts('ocean'); cx, cy, z = kbpt(u, 1.0, 1.12, (.5, .5), None, p['center'])
    k = eout(clamp(u * 1.2)); x = W * .92 + (cx - W * .92) * k * .85; y = H * .12 + (cy - H * .12) * k * .85
    def f(c):
        c.drawLine(x + 260 * (1 - k * .5), y - 300 * (1 - k * .5), x, y, E.P(E.C(255, 160, 70, 200), 'stroke', 10, blur=8))
        c.drawCircle(x, y, 12, E.P(E.C(255, 230, 180, 255), blur=3))
    return sk(img, f)

def scale_card(T, u):
    """to scale: a ~400-mile rock vs a 4,212-mile Mars-size planet"""
    img = dim(blur(approach(T, u, 1.1, 1.15), 14), .35); a1, a2 = eout(clamp(u * 3 + .35)), eout(clamp(u * 3 - .25))
    R2 = 380; r1 = R2 * 400 / 4212; base = H * .5
    def f(c):
        c.drawCircle(W * .2, base + R2 - r1, r1 * a1, E.P(E.C(255, 200, 120, 255)))
        text(c, '~400 MI', W * .2, base + R2 + 70, 46, WHITE, a1)
        sh = skia.GradientShader.MakeRadial((W * .63 - 120, base - 120), R2 * 1.4, [E.C(190, 140, 100, 255), E.C(70, 45, 30, 255)])
        c.drawCircle(W * .63, base, R2 * a2, E.P(shader=sh))
        text(c, '~4,200 MI', W * .63, base + R2 + 70, 56, YEL, a2)
        text(c, 'TO SCALE', W / 2, base + R2 + 150, 34, GREY, a2)
    return sk(img, f)

def size_labels(T, u, zoom=False):
    z0, z1, c0, c1 = (1.0, 1.06, (.5, .5), None) if not zoom else (1.0, 1.6, (.5, .5), (.55, .7))
    img = size(T, u, z0, z1, c0, c1); P = pts('size'); a = eout(clamp(u * 3))
    def f(c):
        for key, lab, col in (('e', 'EARTH', WHITE), ('m', 'MARS', ORANGE), ('l', 'MOON', GREY)):
            L_ = kbpt(u, z0, z1, c0, c1, P[key + 'L']); R_ = kbpt(u, z0, z1, c0, c1, P[key + 'R'])
            tx, ty = (L_[0] - 30, (L_[1] + R_[1]) / 2 + 14) if key == 'm' else (R_[0] + 30, (L_[1] + R_[1]) / 2 + 14)
            f_ = font(46); w_ = f_.measureText(lab)
            if key != 'm': text(c, lab, tx + w_ / 2, ty, 46, col, a)
            else: text(c, lab, tx - w_ / 2, ty, 46, col, a)
    return sk(img, f)

def cut_labels(T, u, z0=1.0, z1=1.12, c0=(.5, .5), c1=None, show=1.0):
    img = cutaway(T, u, z0, z1, c0, c1); P = pts('cut'); a = eout(clamp(show))
    pul = .5 + .5 * math.sin(T * 5)
    for key in ('africa', 'pacific'):
        x, y, z = kbpt(u, z0, z1, c0, c1, P[key]); img = glowdot(img, x, y, 70 * z, (160, 60, 255), (.25 + .25 * pul) * a)
    def f(c):
        for key, lab, sg in (('africa', 'UNDER AFRICA', -1), ('pacific', 'UNDER THE PACIFIC', 1)):
            x, y, z = kbpt(u, z0, z1, c0, c1, P[key]); ty = y + 200 * sg
            c.drawLine(x, y + 70 * sg, x, ty - 50 * sg, E.P(E.C(*PINK, 220 * a), 'stroke', 5))
            w_ = font(52).measureText(lab); tx = min(max(x, w_ / 2 + 30), W - w_ / 2 - 30)
            text(c, lab, tx, ty + (18 if sg > 0 else 0), 52, PINK, a)
    return sk(img, f)

# ---------------------------------------------------------------- scenes (local time t, global time T)
def cut(t, marks, shots):
    k = sum(1 for m in marks if t >= m); t0 = ([0.0] + list(marks))[k]; t1 = (list(marks) + [D + PAD])[k] if k < len(marks) else D + PAD
    img = shots[k](t - t0, max(t1 - t0, .5))
    return whip(img, t - t0) if k > 0 else img
IMP = AP['imp']; EAR = AP['earth']
MP = pts('molten'); MOL = MP['moonlet']

def S0(t, T):
    c = wt('Earth') - .05
    if t < c: return flash(hook_frame(T, t / 2.4), t, 90, 5, (.6, .85, 1))
    return whip(shake(contact(T, (t - c) / 1.4, 1.9, 2.1), t - c, 14, 3), t - c)
def S1(t, T): return cut(t, [wt('Mars') - .2], [lambda u, d: approach(T, u / d, 1.0, 1.15, (.55, .45)),
                                                 lambda u, d: approach(T, u / d, 1.9, 2.2, IMP, (IMP[0] - .05, IMP[1] + .04))])
def S2(t, T): return cut(t, [wt('twice') - .25], [lambda u, d: size_labels(T, u / d), lambda u, d: size_labels(T, u / d, zoom=True)])
def S3(t, T): return cut(t, [wt('boil') - .25], [lambda u, d: rock_in(T, u / d),
                                                 lambda u, d: steam(ocean(T, u / d, 1.35, 1.55, (.5, .55)), T, eout(clamp(u / d * 1.5)))])
def S4(t, T): return scale_card(T, t / (D + PAD))
def S5(t, T): return cut(t, [wt('molten') - .25], [lambda u, d: shake(contact(T, u / d, 1.0, 1.2, (.5, .5)), u, 12, 2),
                                                   lambda u, d: contact(T, u / d, 2.0, 2.3)])
def S6(t, T): return cut(t, [wt('Nothing') - .2], [lambda u, d: molten(T, u / d, 1.9, 2.15, MP['center']),
                                                   lambda u, d: magma(T, u / d, 1.05, 1.2)])
def S7(t, T): return cut(t, [wt('already') - .3], [lambda u, d: earthmoon(T, u / d, 1.0, 1.12),
                                                   lambda u, d: whip(young(T, u / d, 1.0, 1.1), u, .15, True)])
def S8(t, T): return cut(t, [wt('Theia') - .2, wt('hit') - .1], [lambda u, d: young(T, u / d, 1.1, 1.25),
                                                                   lambda u, d: young(T, u / d, 1.6, 1.9, pts('young')['imp']),
                                                                   lambda u, d: flash(shake(tint(contact(T, u / d, 1.15, 1.35), (40, 90, 255), .35), u, 16, 2.5), u, 160, 5, (.6, .85, 1))])
def S9(t, T): return cut(t, [wt('hours') - .35], [lambda u, d: molten(T, u / d, 1.0, 1.1),
                                                  lambda u, d: molten(T, u / d, 2.2, 2.6, MOL)])
def S10(t, T): return cut(t, [wt('blobs') - .3, wt('each') - .2], [lambda u, d: cut_labels(T, u / d, 1.25, 1.0, (.5, .5), None, 0),
                                                                     lambda u, d: cut_labels(T, u / d, 1.0, 1.08, (.5, .5), None, u / d * 3),
                                                                     lambda u, d: cut_labels(T, u / d, 1.5, 1.65, pts('cut')['africa'], None, 1)])
def S11(t, T):
    c = (D + PAD) - .9; m = wt('wreckage') - .3
    if t < m: return night(T, t / m, 1.0, 1.12, (.5, .55), (.5, .5))
    if t < c: return night(T, (t - m) / (c - m), 2.2, 2.6, pts('night')['moon'])
    return whip(hook_frame(T, (t - c) / 2.4), t - c, vertical=True)   # loop back to the first frame

# ---------------------------------------------------------------- overlays
def overlays():
    o = []; L = lambda text, pos, col=WHITE, frm=.1, **kw: {'type': 'label', 'text': text, 'pos': pos, 'color': col, 'from': frm, **kw}
    B = lambda v, u, pos, frm: {'type': 'badge', 'value': v, 'unit': u, 'pos': pos, 'from': frm}
    DS = lambda s, frm=.1: {'type': 'datestamp', 'text': s, 'y': .2, 'from': frm}
    if idx == 0: o += [{'type': 'hook', 'text': 'A PLANET|HIT EARTH', 'y': .11}, L('ILLUSTRATION', [.5, .74], GREY, .1)]
    if idx == 1: o += [L('AS BIG AS MARS?', [.5, .3], YEL, wt('Mars') - .1)]
    if idx == 2: o += [B('2×', 'THE MOON\'S WIDTH', [.5, .25], wt('twice') - .1), L('TO SCALE', [.5, .8], GREY, .2)]
    if idx == 3: o += [B('~300–450', 'MILES WIDE', [.5, .25], wt('hundred') - .2), L('COULD BOIL EVERY OCEAN', [.5, .32], WHITE, wt('boil') - .1)]
    if idx == 4: o += [B('4,200+', 'MILES WIDE', [.5, .2], wt('four') - .1)]
    if idx == 5: o += [L('MOLTEN ROCK', [.5, .28], ORANGE, wt('molten') - .1), L('ILLUSTRATION', [.5, .74], GREY, .1)]
    if idx == 6: o += [L('NOTHING ALIVE SURVIVES', [.5, .28], RED, wt('Nothing') - .1)]
    if idx == 7: o += [L('IT ALREADY HAPPENED', [.5, .28], YEL, wt('already') - .1)]
    if idx == 8: o += [DS('~4.5 BILLION YEARS AGO', .1), L('THEIA · ILLUSTRATION', [.5, .3], ORANGE, wt('Theia') - .1)]
    if idx == 9: o += [L('THE MOON IS BORN', [.5, .28], YEL, wt('Moon') - .1), DS('NASA SIMULATION · 2022', wt('hours') - .4),
                       B('HOURS?', '', [.5, .33], wt('hours') - .2)]
    if idx == 10: o += [DS('CALTECH STUDY · NATURE, 2023', .1), L('2 BLOBS NEAR THE CORE', [.5, .26], PINK, wt('blobs') - .2),
                        L('EACH 2× THE MOON\'S SIZE', [.5, .31], WHITE, wt('twice') - .2), L('ILLUSTRATION', [.5, .8], GREY, .1)]
    if idx == 11: o += [L('LOOK UP TONIGHT', [.5, .28], YEL, .15), {'type': 'cta', 'from': .1}]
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
