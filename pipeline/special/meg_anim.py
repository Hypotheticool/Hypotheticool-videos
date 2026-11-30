"""Animate every scene of "What if megalodon were still alive?" over its Cycles plates (2D camera moves, cuts, bubbles,
light shafts, marine snow, stat cards). Plates come from meg_plate.py.
python3 meg_anim.py <scene> [still_times...]  ->  meg/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/meg'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, TEAL, GREY, ORANGE = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 95, 80), (90, 220, 210), (200, 210, 220), (255, 170, 60)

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
GRADE = {'hook': (1.25, 1.0), 'side': (1.3, 1.0), 'hunt': (1.3, 1.0), 'coast': (1.15, 1.0), 'abyss': (1.0, 1.1), 'teeth': (1.35, .95),
         'gw': (1.3, 1.0), 'scale': (1.0, 1.05), 'vsgw': (1.0, 1.05), 'tooth': (1.0, 1.1), 'bone': (1.0, 1.15), 'shelf': (1.05, 1.0), 'vert': (1.0, 1.1)}
def plate(name):
    """load, upscale, grade into one palette: deep teal/navy shadows, warm highlights, contrast, vignette"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32) / 255; g, k = GRADE.get(name, (1.1, 1.0))
        im = np.clip(im ** g * k, 0, 1); lum = im.mean(2, keepdims=True)
        im = im * 255 * .94 + (1 - lum) * np.float32([24, 12, 0]) * .9 + lum * lum * np.float32([0, 6, 14])   # BGR: teal shadows, warm highs
        im = im * VIGM; PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=None, rot=0.0, im=None):
    c1 = c1 or c0; im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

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
def flash(img, t, k=220, decay=7): return img + k * math.exp(-max(t, 0) * decay)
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

# ---------------------------------------------------------------- water effects
BUB = np.random.default_rng(3).random((140, 4))
def bubbles(img, T, k=1.0, speed=1.0):
    def f(c):
        for x, y, s, ph in BUB:
            px = W * x + 14 * math.sin(T * 5 + ph * 20); py = (H * y - T * (160 + 420 * s) * speed) % (H + 80) - 40; r = 3 + 14 * s * s
            c.drawCircle(px, py, r, E.P(E.C(210, 240, 255, 130 * k), 'stroke', 2 + 2 * s))
            c.drawCircle(px - r * .3, py - r * .3, r * .25, E.P(E.C(255, 255, 255, 190 * k)))
    return sk(img, f)
SN = np.random.default_rng(7).random((260, 4))
def motes(img, T, k=1.0, col=(.85, 1.0, .95), fall=1.0):
    """suspended particles / marine snow drifting through the light"""
    lay = np.zeros_like(img)
    for x, y, s, b in SN:
        px = int((x * W + math.sin(T * .7 + y * 9) * 18) % W); py = int((y * H + T * 26 * fall * (.3 + s)) % H)
        v = (30 + 100 * b * b) * k; cv2.circle(lay, (px, py), 1 + int(s * 2.6), (v * col[0], v * col[1], v * col[2]), -1, cv2.LINE_AA)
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
def caustics(img, T, k=1.0, y0=.45):
    """sunlit caustic shimmer on a sandy floor (below y0)"""
    a = (np.sin(XX / 37 + T * 1.7 + np.sin(YY / 53 + T)) * np.sin(YY / 29 - T * 1.3 + np.sin(XX / 61))) ** 8
    m = np.clip((YY / H - y0) * 3, 0, 1); return img + (a * m * 70 * k)[..., None] * np.float32([.8, 1, .95])
def ocean(img, T, k=1.0, bub=.25, ray=1.0):
    if ray: img = rays(img, T, k * ray)
    img = motes(img, T, .8 * k)
    return bubbles(img, T, bub) if bub > 0 else img
def dust(img, T, k=.6): return motes(img, T, k, (1.0, .9, .7), .3)

# ---------------------------------------------------------------- shots
def hook_frame(T, u=None):
    """the payoff: megalodon rising at you, jaws open, diver above, light shafts"""
    u = (T / 2.6) if u is None else u
    img = kb('hook', u, 1.18, 1.38, (.42, .5), (.38, .46), rot=1.0 * math.sin(T * 1.3))
    return ocean(img, T, 1.1, .5)
def side(T, u, z0=1.05, z1=1.2, c0=(.5, .5), c1=(.46, .5)): return ocean(kb('side', u, z0, z1, c0, c1), T, 1.0, .2)
def scale_shot(T, u, z0=1.05, z1=1.12, c0=(.5, .52), c1=(.5, .52)): return dust(kb('scale', u, z0, z1, c0, c1), T, .5)

def elephant(c, cx, cy, s, a=1.0, col=(200, 205, 215)):
    p = E.P(E.C(*col, 255 * a))
    c.drawOval(skia.Rect.MakeXYWH(cx - 60 * s, cy - 40 * s, 120 * s, 80 * s), p)            # body
    c.drawCircle(cx + 62 * s, cy - 28 * s, 30 * s, p)                                         # head
    c.drawOval(skia.Rect.MakeXYWH(cx + 34 * s, cy - 50 * s, 30 * s, 46 * s), E.P(E.C(*[int(v * .8) for v in col], 255 * a)))  # ear
    tr = skia.Path(); tr.moveTo(cx + 84 * s, cy - 30 * s); tr.quadTo(cx + 104 * s, cy + 10 * s, cx + 92 * s, cy + 44 * s)
    c.drawPath(tr, E.P(E.C(*col, 255 * a), 'stroke', 13 * s))                                 # trunk
    for dx in (-44, -20, 18, 40): c.drawRoundRect(skia.Rect.MakeXYWH(cx + dx * s - 10 * s, cy + 20 * s, 20 * s, 48 * s), 6 * s, 6 * s, p)
    c.drawLine(cx - 60 * s, cy - 10 * s, cx - 74 * s, cy + 18 * s, E.P(E.C(*col, 255 * a), 'stroke', 4 * s))
def elephants_card(T, u):
    img = dim(blur(scale_shot(T, u, 1.15, 1.2), 10), .35)
    def f(c):
        for k in range(12):
            a = eout(clamp(u * 3.2 - k * .12)); col, row = k % 3, k // 3
            elephant(c, W * (.24 + .26 * col), H * (.3 + .085 * row) - 20 * (1 - a), .95, a)
        text(c, 'A DOZEN ELEPHANTS', W / 2, H * .7, 66, YEL, clamp(u * 3 - 1.4))
        text(c, 'A BIG AFRICAN BULL ≈ 6 TONS', W / 2, H * .745, 40, GREY, clamp(u * 3 - 1.6))
    return sk(img, f)

def movie_card(T, u):
    """the 'movie monster' (bulky great-white look) crossed out"""
    img = dim(tint(kb('hook', u, 1.4, 1.5, (.38, .45)), (40, 30, 160), .25), .7)
    a = eout(clamp(u * 4 - .6))
    def f(c):
        c.drawLine(W * .15, H * .3, W * .85, H * .62, E.P(E.C(*RED, 235 * a), 'stroke', 26))
        c.drawLine(W * .85, H * .3, W * .15, H * .62, E.P(E.C(*RED, 235 * a), 'stroke', 26))
    return sk(img, f)

def walk_card(T, u):
    """cruising speed vs a person's walking pace (bars to scale)"""
    img = dim(blur(side(T, u, 1.3, 1.35), 9), .4)
    g = eout(clamp(u * 2)); gb = eout(clamp(u * 2 - .6)); x0 = W * .1; s = W * .78 / 3.2
    def f(c):
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, H * .36, 3.0 * s * gb, 70), 35, 35, E.P(E.C(*TEAL, 245)))
        text(c, 'YOU WALKING  ~3 MPH', x0, H * .345, 50, TEAL, gb, center=False)
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, H * .47, 2.0 * s * g, 70), 35, 35, E.P(E.C(*YEL, 245)))
        text(c, 'MEGALODON CRUISING  ~2 MPH', x0, H * .455, 50, YEL, g, center=False)
    return sk(img, f)

def abyss(T, u, z0=1.05, z1=1.18, c0=(.5, .5), c1=(.5, .55)): return motes(kb('abyss', u, z0, z1, c0, c1), T, 1.3, (.8, .9, 1.0), 1.4)
def teeth(T, u, z0=1.05, z1=1.2, c0=(.5, .55), c1=(.5, .52)): return motes(caustics(kb('teeth', u, z0, z1, c0, c1), T, .6, .2), T, .6)
def coast(T, u, z0=1.05, z1=1.15, c0=(.5, .5), c1=(.5, .5)): return motes(caustics(rays(kb('coast', u, z0, z1, c0, c1), T, .9, (.5, -.1), (200, 250, 240)), T, 1.0, .45), T, .6)
def hunt(T, u, z0=1.05, z1=1.2, c0=(.5, .5), c1=(.52, .48)): return ocean(kb('hunt', u, z0, z1, c0, c1), T, 1.0, .15)

# ---------------------------------------------------------------- scenes (local time t, global time T)
def cut(t, marks, shots):
    """pick the shot for local time t: marks = start times of shots[1:]; each shot gets (local u-time, time since its cut)"""
    k = sum(1 for m in marks if t >= m); t0 = ([0.0] + list(marks))[k]; t1 = (list(marks) + [D + PAD])[k] if k < len(marks) else D + PAD
    img = shots[k](t - t0, max(t1 - t0, .5))
    return whip(img, t - t0) if k > 0 else img

def S0(t, T):
    c = 1.45
    if t < c: return shake(hook_frame(T, t / 2.6), t + .4, 8, 2.5)
    return whip(scale_shot(T, (t - c) / 2.0, 1.25, 1.12, (.5, .45), (.5, .45)), t - c)
def S1(t, T): return cut(t, [wt('alive') - .15], [lambda u, d: side(T, u / d, 1.0, 1.15),
                                                   lambda u, d: hunt(T, u / d, 1.1, 1.25)])
def S2(t, T): return cut(t, [wt('shark') - .1], [lambda u, d: dust(kb('vsgw', u / d, 1.3, 1.4, (.48, .45)), T, .5),
                                                  lambda u, d: dust(kb('vsgw', u / d, 1.05, 1.1, (.5, .47)), T, .5)])
def S3(t, T): return cut(t, [wt('eighty') - .2, wt('ninety-four') - .2], [
    lambda u, d: side(T, u / d, 1.25, 1.4, (.45, .5), (.55, .5)),
    lambda u, d: scale_shot(T, u / d, 1.3, 1.15, (.5, .45), (.5, .45)),
    lambda u, d: scale_shot(T, u / d, 1.6, 1.7, (.36, .44), (.6, .44))])
def S4(t, T): return elephants_card(T, t / (D + PAD))
def S5(t, T): return cut(t, [wt('slimmer') - .2, wt('lemon') - .2], [
    lambda u, d: movie_card(T, u / d),
    lambda u, d: side(T, u / d, 1.5, 1.6, (.38, .5), (.6, .5)),
    lambda u, d: side(T, u / d, 1.05, 1.12)])
def S6(t, T): return cut(t, [wt('hand') - .5], [lambda u, d: dust(kb('tooth', u / d, 1.25, 1.1, (.45, .5)), T, .4),
                                                  lambda u, d: dust(kb('tooth', u / d, 1.05, 1.0, (.5, .48)), T, .4)])
def S7(t, T):
    c = wt('ten') - .15
    if t < c: return ocean(kb('hook', t / c, 1.7, 1.85, (.27, .41), (.26, .41)), T, 1.0, .3)
    u = t - c; return shake(flash(ocean(kb('hook', u / 2.5, 2.3, 2.45, (.24, .42), (.25, .42)), T, 1.0, .5), u, 90, 7), u, 22, 3)
def S8(t, T): return cut(t, [wt('Fossil') - .2, wt('bite', end=True) - .2], [
    lambda u, d: hunt(T, u / d, 1.1, 1.3, (.48, .5), (.55, .45)),
    lambda u, d: dust(kb('bone', u / d, 1.05, 1.18, (.5, .45), (.48, .42)), T, .4),
    lambda u, d: dust(kb('bone', u / d, 1.6, 1.7, (.48, .4), (.5, .4)), T, .4)])
def S9(t, T): return cut(t, [wt('warm') - .2], [lambda u, d: side(T, u / d, 1.12, 1.0, (.5, .5), (.5, .5)),
                                                  lambda u, d: coast(T, u / d, 1.25, 1.1, (.5, .45))])
def S10(t, T): return cut(t, [wt('babies') - .2], [lambda u, d: coast(T, u / d, 1.05, 1.1, (.5, .5)),
                                                      lambda u, d: coast(T, u / d, 1.6, 1.75, (.52, .41), (.5, .41))])
def S11(t, T): return coast(T, t / (D + PAD), 1.3, 1.4, (.42, .43), (.4, .43))
def S12(t, T): return cut(t, [wt('cruised') - .2], [lambda u, d: ocean(kb('hook', u / d, 1.35, 1.25, (.45, .6), (.42, .58)), T, 1.0, .3),
                                                       lambda u, d: side(T, u / d, 1.2, 1.25, (.42, .5), (.5, .5))])
def S13(t, T): return walk_card(T, t / (D + PAD))
def S14(t, T): return cut(t, [wt('No') - .1], [lambda u, d: abyss(T, u / d, 1.0, 1.15),
                                                lambda u, d: shake(abyss(T, u / d, 1.3, 1.35, (.5, .6)), u, 12, 4)])
def S15(t, T): return cut(t, [wt('food') - .3], [lambda u, d: dim(abyss(T, u / d, 1.35, 1.5, (.5, .62), (.5, .7)), .9),
                                                  lambda u, d: abyss(T, u / d, 1.1, 1.0, (.5, .5))])
def S16(t, T): return cut(t, [wt('teeth') - .2], [lambda u, d: ocean(kb('hook', u / d, 2.1, 2.2, (.25, .41)), T, .8, .3),
                                                   lambda u, d: teeth(T, u / d, 1.0, 1.15)])
def S17(t, T): return cut(t, [wt('younger') - .2, wt('million') - .3], [
    lambda u, d: teeth(T, u / d, 1.5, 1.6, (.45, .6), (.5, .6)),
    lambda u, d: teeth(T, u / d, 1.25, 1.35, (.55, .5), (.5, .5)),
    lambda u, d: dim(blur(teeth(T, u / d, 1.4, 1.45), 6), .55)])
def S18(t, T): return cut(t, [wt('great') - .2], [
    lambda u, d: dim(tint(side(T, u / d, 1.1, 1.2, (.5, .5), (.42, .5)), (200, 140, 90), .35), .85),
    lambda u, d: ocean(kb('gw', u / d, 1.25, 1.4, (.5, .5), (.47, .5)), T, 1.0, .2)])
def S19(t, T): return cut(t, [wt('museum') - .2, wt('Denmark') - .2], [
    lambda u, d: dust(kb('shelf', u / d, 1.0, 1.1, (.5, .5), (.52, .5)), T, .7),
    lambda u, d: dust(kb('shelf', u / d, 1.35, 1.5, (.48, .62), (.5, .64)), T, .7),
    lambda u, d: dust(kb('shelf', u / d, 1.9, 2.05, (.5, .67), (.52, .67)), T, .7)])
def S20(t, T): return cut(t, [wt('measured') - .2, wt('nine') - .2], [
    lambda u, d: dust(kb('shelf', u / d, 1.55, 1.7, (.38, .65), (.45, .65)), T, .7),
    lambda u, d: dust(kb('vert', u / d, 1.25, 1.1, (.5, .45)), T, .5),
    lambda u, d: dust(kb('vert', u / d, 1.05, 1.0, (.5, .48)), T, .5)])
def S21(t, T): return cut(t, [wt('sixty-four') - .3], [lambda u, d: dust(kb('vert', u / d, 1.6, 1.9, (.55, .42), (.6, .4)), T, .5),
                                                          lambda u, d: dust(kb('vert', u / d, 1.2, 1.15, (.5, .44)), T, .5)])
def S22(t, T):
    c = (D + PAD) - 1.0
    if t < c: return dust(kb('shelf', t / c, 1.2, 1.35, (.48, .6), (.5, .62)), T, .7)
    return whip(hook_frame(T, (t - c) / 2.6), t - c, vertical=True)   # loop: the first frame again

# ---------------------------------------------------------------- overlays
def overlays():
    o = []; L = lambda text, pos, col=WHITE, frm=.1: {'type': 'label', 'text': text, 'pos': pos, 'color': col, 'from': frm}
    B = lambda v, u, pos, frm: {'type': 'badge', 'value': v, 'unit': u, 'pos': pos, 'from': frm}
    if idx == 0: o += [{'type': 'hook', 'text': 'UP TO 80 FEET|OF SHARK', 'y': .11}, L('2 SCHOOL BUSES · TO SCALE', [.5, .7], GREY, 1.5)]
    if idx == 1: o += [L('RECONSTRUCTION', [.5, .27], GREY, .1)]
    if idx == 2: o += [L('MEGALODON', [.5, .35], YEL, .1), L('GREAT WHITE', [.66, .55], WHITE, wt('shark')), L('MAX SIZES · TO SCALE', [.5, .7], GREY, wt('shark'))]
    if idx == 3: o += [{'type': 'datestamp', 'text': '2025 STUDY · LATEST ESTIMATE', 'y': .2, 'from': .1},
                       B('80', 'FEET', [.5, .3], wt('eighty') - .1), B('94', 'TONS', [.5, .38], wt('ninety-four') - .1)]
    if idx == 4: o += [B('94', 'TONS', [.5, .22], .1)]
    if idx == 5: o += [L('NOT THIS', [.5, .27], RED, .2), L('SLIMMER BUILD', [.5, .27], YEL, wt('slimmer') - .1), L('LIKE A GIANT LEMON SHARK', [.5, .33], WHITE, wt('lemon') - .1)]
    if idx == 6: o += [B('7', 'INCHES', [.5, .24], wt('seven') - .1), L('MEGALODON', [.3, .7], YEL, .3), L('GREAT WHITE', [.8, .44], WHITE, .5),
                       L('≈ AS LONG AS YOUR HAND', [.5, .31], WHITE, wt('hand') - .2)]
    if idx == 7: o += [{'type': 'versus', 'left': ['GREAT WHITE', '1X'], 'right': ['MEGALODON', 'UP TO 10X'], 'from': wt('ten') - .2}]
    if idx == 8: o += [L('BITE MARKS', [.5, .27], RED, wt('bite', end=True) - .2), L('FOSSIL WHALE BONE', [.5, .7], GREY, wt('Fossil'))]
    if idx == 9: o += [L('WARM COASTAL WATER', [.5, .27], ORANGE, wt('warm'))]
    if idx == 10: o += [L('NEWBORN', [.5, .27], WHITE, wt('babies') - .1), B('12', 'FEET', [.5, .33], wt('twelve') - .1)]
    if idx == 11: o += [L('TO SCALE', [.5, .27], GREY, .1)]
    if idx == 12: o += [L('CRUISING SPEED', [.5, .27], WHITE, wt('cruised')), B('~2', 'MPH', [.5, .33], wt('two') - .1)]
    if idx == 14: o += [L('NO.', [.5, .3], RED, wt('No') - .1)]
    if idx == 15: o += [L('COLD', [.5, .27], BLUE, wt('cold') - .1), L('BARELY ANY FOOD', [.5, .33], WHITE, wt('food') - .2)]
    if idx == 16: o += [L('SHARKS SHED TEETH FOR LIFE', [.5, .27], WHITE, wt('shed') - .1)]
    if idx == 17: o += [L('YOUNGEST MEGALODON TEETH', [.5, .27], WHITE, wt('younger') - .2), B('3.6', 'MILLION YEARS', [.5, .34], wt('million') - .3)]
    if idx == 18: o += [L('COOLING SEAS', [.5, .27], BLUE, wt('Cooling')), L('GREAT WHITES?', [.5, .33], WHITE, wt('great') - .1)]
    if idx == 19: o += [{'type': 'datestamp', 'text': 'GRAM FORMATION, DENMARK', 'y': .2, 'from': wt('Denmark') - .3}, L('LOST FOR YEARS', [.5, .27], YEL, wt('lost'))]
    if idx == 20: o += [{'type': 'datestamp', 'text': '2026 STUDY · SHIMADA ET AL.', 'y': .2, 'from': .1}, B('9', 'INCHES WIDE', [.5, .3], wt('nine') - .1)]
    if idx == 21: o += [L('GROWTH RINGS', [.5, .27], WHITE, wt('rings') - .2), B('64+', 'YEARS', [.5, .33], wt('sixty-four') - .2)]
    if idx == 22: o += [{'type': 'cta', 'from': .1}]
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
