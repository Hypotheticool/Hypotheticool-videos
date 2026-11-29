"""Animate every scene of the mystery Short "Eighteen umbrellas. Seventeen names." over its Cycles plates
(2D camera moves, cuts, rain, drips, flicker, knocks, peephole fisheye, the ledger card).
python3 umb_anim.py <scene> [still_times...]  ->  umb/s<scene>/f_####.png + meta.json (overlays read by compose.py)
Mystery captions sit at the TOP, so overlays here stay in the middle/lower half."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/umb'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, RED, GREEN = (255, 222, 40), (255, 255, 255), (255, 80, 70), (150, 230, 170)

def wt(word, line=None, end=False):
    """local scene time (s) when `word` is spoken in this scene's line"""
    li = idx if line is None else line; ln = E.shown(CFG['lines'][li]); words = ln.split()
    clip = CFG['durs'][li] - E.lead(li) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return XF + E.lead(li) + tt[k][1 if end else 0]
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .6 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .22, 0, 1) * 1.6)[..., None]
PL = {}
def plate(name):
    """load, upscale and grade into the video's palette: dark-blue night shadows, warm lamp highlights"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32); lum = im.mean(2, keepdims=True) / 255
        im = im * .9 + (1 - lum) * np.float32([22, 8, 0]) * .9 - 3      # BGR: blue into the shadows
        im = im * (.9 + .12 * lum) * VIGM
        PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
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
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img
def grade(img, mul=(1, 1, 1), add=0.0): return img * np.float32(mul)[None, None, :] + add
def flicker(T, seed=0, depth=.55):
    """an old strip light failing: mostly on, sudden dips"""
    v = math.sin(T * 37 + seed) * math.sin(T * 13.3 + seed * 2) * math.sin(T * 5.1 + seed)
    return 1 - depth * (1 if v > .35 else 0) - .08 * math.sin(T * 120)

def sk(img, fn):
    a = np.clip(img, 0, 255).astype(np.uint8); bgra = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    s = skia.Surface(W, H); c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0)
    fn(c); return s.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def blank(col=(0, 0, 0)): return np.zeros((H, W, 3), np.float32) + np.float32(col)
def font(sz): return skia.Font(E.TF, sz)
def text(c, s, x, y, sz, col=(255, 255, 255), a=1.0, center=True, stroke=True):
    f = font(sz); w = f.measureText(s) if center else 0
    if stroke: c.drawString(s, x - w / 2, y, f, E.P(E.C(0, 0, 0, 200 * a), 'stroke', max(6, sz // 8)))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*col, 255 * a)))

RAIN = np.random.default_rng(3).random((420, 4))
def rain(img, T, k=1.0, slant=.18, speed=2600, near=1.0):
    """rain streaks: thin bright lines falling fast, with depth (near = longer, brighter)"""
    def f(c):
        for x, y, z, b in RAIN:
            L_ = (30 + 90 * z) * near; v = speed * (.5 + z)
            py = (y * (H + 300) + T * v) % (H + 300) - 150; px = (x * (W + 400) + py * slant) % (W + 400) - 200
            c.drawLine(px, py, px + L_ * slant, py + L_, E.P(E.C(190, 210, 255, (40 + 90 * z * b) * k), 'stroke', 1 + 2.2 * z))
    return sk(img, f)
DRIP = np.random.default_rng(9).random((40, 3))
def drips(img, T, x0, x1, y0, y1, k=1.0):
    """water drops falling from umbrella tips into the tray, and ripples"""
    def f(c):
        for x, ph, s in DRIP:
            age = (T * (.7 + s) + ph) % 1.0; px = W * (x0 + (x1 - x0) * x); py = H * (y0 + (y1 - y0) * age ** 2)
            c.drawCircle(px, py, 4 + 3 * s, E.P(E.C(220, 235, 255, 200 * k * (1 - age * .3))))
            c.drawCircle(px - 1, py - 1, 1.5, E.P(E.C(255, 255, 255, 255 * k)))
            if age > .92: c.drawOval(skia.Rect.MakeXYWH(px - 30 * (age - .9) * 10, H * y1 - 6, 60 * (age - .9) * 10, 12), E.P(E.C(200, 220, 255, 120 * k), 'stroke', 2))
    return sk(img, f)
MOT = np.random.default_rng(7).random((120, 4))
def motes(img, T, k=1.0):
    if k <= 0: return img
    lay = np.zeros_like(img)
    for x, y, s, b in MOT:
        px = int((x * W + math.sin(T * .5 + y * 9) * 40 + T * 9) % W); py = int((y * H - T * 10 * (.3 + s)) % H)
        cv2.circle(lay, (px, py), 1 + int(s * s * 4), tuple(c_ * (.2 + .4 * b) * k for c_ in (200, 220, 255)), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.4)
def glass_rain(img, T, k=1.0):
    """drops running down a window pane, seen up close"""
    def f(c):
        for j in range(26):
            x = W * ((j * .137) % 1); ph = (T * (.15 + .1 * ((j * 7) % 5) / 5) + j * .31) % 1.0; y = H * (-.1 + 1.2 * ph)
            c.drawLine(x, y - 220, x + 4, y, E.P(E.C(200, 220, 255, 30 * k), 'stroke', 5))
            c.drawCircle(x + 4, y, 10, E.P(E.C(220, 235, 255, 110 * k))); c.drawCircle(x + 1, y - 3, 3, E.P(E.C(255, 255, 255, 200 * k)))
    return sk(img, f)

# ---------------------------------------------------------------- 2D cards
def clock_card(T, hour, minute, u=0.0, tick=True):
    """an old wall clock, extreme close-up (the reference's clock-face insert), warm lamp light"""
    def f(c):
        c.clear(E.C(14, 18, 26)); cx, cy, R = W / 2, H * .46, 470 * (1 + .05 * ease(u))
        c.drawCircle(cx, cy, R * 1.14, E.P(E.C(40, 20, 10))); c.drawCircle(cx, cy, R * 1.14, E.P(E.C(10, 6, 3), 'stroke', 18))
        c.drawCircle(cx, cy, R, E.P(shader=E.radial(cx - R * .3, cy - R * .3, R * 1.6, [E.C(238, 226, 196), E.C(170, 150, 112)])))
        for k in range(60):
            a = k / 60 * 2 * math.pi; r0 = R * (.86 if k % 5 == 0 else .92)
            c.drawLine(cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * R * .97, cy - math.cos(a) * R * .97, E.P(E.C(20, 20, 20), 'stroke', 12 if k % 5 == 0 else 4))
        for k in range(1, 13):
            a = k / 12 * 2 * math.pi; text(c, str(k), cx + math.sin(a) * R * .72, cy - math.cos(a) * R * .72 + 30, 84, (25, 25, 25), stroke=False)
        mm = minute + (T % 1.0 < .5) * 0; ha = (hour % 12 + mm / 60) / 12 * 2 * math.pi; ma = mm / 60 * 2 * math.pi
        sa = (int(T) % 60) / 60 * 2 * math.pi if tick else 0
        c.drawLine(cx, cy, cx + math.sin(ha) * R * .5, cy - math.cos(ha) * R * .5, E.P(E.C(15, 15, 15), 'stroke', 30))
        c.drawLine(cx, cy, cx + math.sin(ma) * R * .78, cy - math.cos(ma) * R * .78, E.P(E.C(15, 15, 15), 'stroke', 18))
        c.drawLine(cx, cy, cx + math.sin(sa) * R * .84, cy - math.cos(sa) * R * .84, E.P(E.C(170, 30, 25), 'stroke', 6))
        c.drawCircle(cx, cy, 26, E.P(E.C(15, 15, 15)))
        c.drawCircle(cx + R * .2, cy + R * .2, R * 1.4, E.P(E.C(255, 160, 70, 50), blur=120, add=True))
    return sk(blank(), f)

NAMES = ['A. Okafor', 'R. Lindqvist', 'M. Haddad', 'J. Pereira', 'S. Novak', 'L. Brennan', 'T. Mori', 'E. Walsh', 'D. Kowal',
         'P. Achebe', 'N. Strand', 'Kai Ellis', 'H. Ruiz', 'O. Grant', 'F. Baptiste', 'I. Varga', 'C. Dunn', 'G. Abara']
def ledger(T, ticks=0.0, strike=0.0, note=0.0, dawn=False, hi12=0.0, count=None):
    """the night register: FLAT / TENANT / IN columns, 18 flats. ticks = how many rows ticked (float), strike = row 12 crossed out"""
    def f(c):
        c.clear(E.C(10, 8, 6))
        pg = skia.Rect.MakeXYWH(60, 90, W - 120, H - 180)
        c.drawRect(pg, E.P(shader=E.radial(W * .45, H * .4, H * .8, [E.C(232, 214, 170), E.C(190, 165, 115), E.C(120, 95, 60)], [0, .6, 1])))
        for k in range(40):   # paper fibres / stains
            r_ = np.random.default_rng(k); c.drawCircle(W * r_.random(), H * r_.random(), 30 + 90 * r_.random(), E.P(E.C(120, 90, 40, 18), blur=30))
        ink, blue = (30, 26, 40), (30, 45, 110)
        text(c, 'LARCH HOUSE', W / 2, 220, 70, ink, stroke=False); text(c, 'NIGHT REGISTER  ·  10 PM', W / 2, 290, 40, (90, 60, 40), stroke=False)
        y0, rh = 400, 76
        c.drawLine(110, y0 - 50, W - 110, y0 - 50, E.P(E.C(*ink), 'stroke', 4))
        text(c, 'FLAT', 175, y0 - 70, 34, ink, stroke=False); text(c, 'TENANT', 470, y0 - 70, 34, ink, stroke=False); text(c, 'IN', 880, y0 - 70, 34, ink, stroke=False)
        c.drawLine(260, y0 - 110, 260, y0 + 18 * rh, E.P(E.C(160, 60, 50, 150), 'stroke', 3)); c.drawLine(800, y0 - 110, 800, y0 + 18 * rh, E.P(E.C(160, 60, 50, 150), 'stroke', 3))
        for k, nm in enumerate(NAMES):
            y = y0 + k * rh
            c.drawLine(110, y + 22, W - 110, y + 22, E.P(E.C(80, 100, 160, 110), 'stroke', 2))
            if k == 11 and hi12 > 0: c.drawRect(skia.Rect.MakeXYWH(110, y - 52, W - 220, rh), E.P(E.C(255, 230, 120, 90 * hi12)))
            text(c, str(k + 1), 175, y, 44, ink, stroke=False); text(c, nm, 480, y, 46, blue, stroke=False)
            tk = clamp(ticks - k)
            if k != 11 and tk > 0:   # a hand-drawn tick
                p = skia.Path(); p.moveTo(850, y - 20); p.lineTo(870, y); p.lineTo(870 + 40 * tk, y - 40 * tk); c.drawPath(p, E.P(E.C(*blue), 'stroke', 7))
            if k == 11 and strike > 0:
                c.drawLine(140, y - 14, 140 + (W - 280) * eout(strike), y - 20, E.P(E.C(180, 20, 20), 'stroke', 9))
            if k == 11 and note > 0: text(c, '14 OCT', 880, y - 2, 40, (180, 20, 20), clamp(note), stroke=False)
        if count is not None: text(c, f'{count}', W - 190, H - 170, 96, (180, 20, 20), stroke=False)
        if dawn: c.drawRect(skia.Rect.MakeWH(W, H), E.P(E.C(140, 170, 255, 40)))
        else: c.drawCircle(W * .1, H * .2, 900, E.P(E.C(255, 150, 60, 40), blur=200, add=True))
    return sk(blank(), f) * (.66 * VIGM + .06)   # keep the paper under the bloom threshold, lamp-lit falloff
LED = {}
def led(key, **kw):
    if key not in LED: LED[key] = ledger(0, **kw)
    return LED[key]
def row_y(k): return (400 + k * 76 - 15) / H

def rings(img, t, starts, x, y, col=(255, 210, 120)):
    """bell rings: expanding gold rings"""
    def f(c):
        for s0 in starts:
            age = t - s0
            if age < 0 or age > 1.1: continue
            for j in range(3):
                a_ = age - j * .1
                if 0 <= a_ <= 1: c.drawCircle(W * x, H * y, 40 + 520 * a_, E.P(E.C(*col, 200 * (1 - a_)), 'stroke', 9))
    return sk(img, f)

def fisheye(img, k=.55):
    """peephole: strong barrel distortion inside a circle, black outside, slight brass ring"""
    if 'fe' not in PL:
        r = min(W, H) * .48; cx, cy = W / 2, H * .45
        dx, dy = (XX - cx) / r, (YY - cy) / r; rr = np.sqrt(dx * dx + dy * dy)
        f = 1 + k * rr * rr; PL['fe'] = ((cx + dx / f * r * 1.25).astype(np.float32), (cy + dy / f * r * 1.25).astype(np.float32), rr)
    mx, my, rr = PL['fe']; out = cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    mask = np.clip((1 - rr) * 30, 0, 1)[..., None]; edge = np.clip(1 - np.abs(rr - .98) * 25, 0, 1)[..., None]
    out = out * mask * (1 - .45 * np.clip(rr, 0, 1) ** 3)[..., None] + edge * np.float32([40, 90, 140]) * .6
    return out

# ---------------------------------------------------------------- scenes
def S0(t, T):   # HOOK: 18 wet umbrellas dripping in the brass stand, lamp glow, rain light from the door
    c = wt('Seventeen') - .1
    if t < c:
        img = kb('hook', t / 2.6, 1.14, 1.04, (.5, .48), (.5, .5))
        return motes(drips(shake(img, t, 8, 4), T, .3, .7, .62, .82), T, .6)
    u = t - c   # cut: the register, 17 ticks
    img = kb('', u / 2.0, 1.15, 1.25, (.5, .45), (.5, .45), im=led('t17', ticks=18))
    return whip(img, u)

def S1(t, T):
    c = wt('six') - .1
    if t < c: return rain(kb('ext', t / c, 1.0, 1.08, (.5, .45), (.5, .42)) * 1.2, T, 1.0)
    u = t - c   # push into the dark 4th-floor window: flat 12
    return whip(rain(kb('ext', u / 2.0, 1.9, 2.15, (.66, .25), (.66, .24)) * 1.15, T, .9, near=1.3), u)

def S2(t, T):
    c = wt('porter') - .1
    if t < c: return clock_card(T, 10, 0, t / c)
    u = t - c; img = kb('lobby_wide', u / 2.5, 1.0, 1.12, (.5, .5), (.62, .45))
    k_ = wt('locks') - c
    return whip(shake(img, u - k_ - .25, 7, 6), u)

def S3(t, T):
    c = wt('One') - .1
    if t < c: return motes(kb('porter_back', t / c, 1.0, 1.08, (.5, .5), (.48, .45)), T, .6)
    u = t - c; ticks = clamp(u / (D + PAD - c)) * 6
    return whip(kb('', u / 3, 1.5, 1.6, (.5, .34), (.5, .34), im=ledger(T, ticks=ticks)), u)

def S4(t, T):
    c = wt('stand') - .1
    if t < c: return drips(motes(kb('stand_wide', t / c, 1.0, 1.08, (.5, .5), (.55, .55)), T, .6), T, .5, .72, .55, .7, .8)
    u = t - c
    return whip(drips(kb('hook', u / 2, 1.0, 1.1, (.5, .5), (.5, .55)), T, .3, .7, .62, .82), u)

def S5(t, T):
    c = wt('umbrellas.') - .1 if False else wt('Seventeen', end=True) + .3
    c2 = wt('Every') - .1
    if t < c2:
        img = kb('', t / c2, 1.0, 1.06, (.5, .5), (.5, .52), im=led('t17', ticks=18)) if t < c else kb('stand_wide', (t - c) / 2, 1.08, 1.15, (.52, .5), (.55, .52))
        return whip(img, t - c) if t >= c else img
    u = t - c2
    return whip(rain(kb('ext', u / 2.2, 1.0, 1.05), T, .8) * 1.15, u)

def S6(t, T):
    c = wt('Then') - .1; r1 = wt('rings'); r2 = wt('twice')
    if t < c:
        img = kb('bell_cu', t / c, 1.0, 1.1) * 1.1
        img = shake(img, t - r1, 6, 8); img = shake(img, t - r2, 6, 8)
        return rings(img, t, [r1, r2], .5, .5)
    u = t - c   # the building settles: windows warm, rain soft
    return whip(rain(kb('ext', u / 2.5, 1.12, 1.04, (.5, .4), (.5, .42)), T, .6) * 1.1, u)

def S7(t, T):
    c = wt('bell') - .1
    if t < c:
        img = kb('ext', t / c, 1.05, 1.15, (.5, .5), (.5, .45)) * 1.05
        img = flash(img, t - wt('rain'), 160, 6)
        return rain(img, T, 1.4, .25, 3200, 1.3)
    u = t - c; r1 = wt('once') - c
    img = shake(kb('bell_cu', u / 2.5, 1.12, 1.2) * 1.1, u - r1, 6, 8)
    return whip(rings(img, u, [r1], .5, .5, (255, 120, 90)), u)

def S8(t, T):
    c = wt('Eighteen') - .1
    if t < c: return motes(kb('lobby_kai', t / c, 1.0, 1.1, (.5, .5), (.55, .42)), T, .6)
    u = t - c
    img = kb('hook', u / 3, 1.04, 1.2, (.5, .5), (.5, .48)) * .95
    return whip(drips(img, T, .3, .7, .6, .82, 1.2), u)

def S9(t, T):
    c = wt('He') - .1
    def lamp(img): return img * (.9 + .1 * flicker(T, 3, .3))
    if t < c: return lamp(motes(kb('porter_back', t / c, 1.0, 1.1, (.5, .5), (.42, .38)), T, .5))
    u = t - c
    return whip(lamp(kb('porter_back', u / 2.5, 1.35, 1.55, (.42, .32), (.42, .3))), u)

def S10(t, T):   # "Seventeen." the porter's one word: extreme close on the cap's shadow, then the register's red 17
    c = .9
    if t < c: return shake(kb('porter_back', t / c, 1.8, 2.0, (.42, .3), (.42, .29)) * .9, t, 4, 2)
    u = t - c
    return whip(kb('', u / 2, 1.4, 1.5, (.62, .66), (.64, .66), im=led('c17', ticks=18, count=17)), u)

def S11(t, T):
    c = wt('lights') - .1
    if t < c: return whip(kb('lobby_kai', t / c, 1.2, 1.3, (.55, .4), (.55, .35)), t, vertical=True)
    u = t - c
    return whip(motes(kb('corridor', u / 2.5, 1.0, 1.08) * flicker(T, 1), T, .5), u)

def S12(t, T):
    c = wt('from') - .1
    if t < c: return motes(kb('corridor', t / c, 1.15, 1.35, (.5, .7), (.52, .62)) * flicker(T, 1, .35), T, .5)
    u = t - c
    return whip(kb('door12', u / 2.5, 1.0, 1.08, (.5, .6), (.5, .55)) * flicker(T, 2, .3), u)

def S13(t, T):
    c = wt('outside') - .1
    if t < c: return kb('door12', t / c, 1.08, 1.2, (.5, .55), (.6, .6)) * flicker(T, 2, .3)
    u = t - c
    return whip(kb('door12', u / 2, 1.5, 1.75, (.6, .34), (.6, .33)) * flicker(T, 2, .3), u)

def S14(t, T):
    c = wt('someone') - .1
    if t < c: return clock_card(T, 2, 0, t / c)
    u = t - c; ks = [wt('Three') - c, wt('slow') - c, wt('knocks.') - c]
    img = kb('kai_door', u / 3, 1.0, 1.1, (.5, .5), (.55, .45)) * 1.25 + 3
    for k_ in ks: img = shake(img, u - k_, 14, 7)
    return whip(img, u)

def S15(t, T):
    c = wt('saw') - .1
    if t < c: return kb('kai_scared', t / c, 1.0, 1.12, (.5, .45), (.5, .42)) * 1.2
    u = t - c
    img = kb('peep', u / (D + PAD - c), 1.2, 1.45, (.5, .6), (.52, .62)) * flicker(T, 4, .35)
    return whip(fisheye(img), u)

def S16(t, T):
    c = wt('sign') - .1
    if t < c: return grade(kb('lobby_wide', t / c, 1.05, 1.12, (.55, .5), (.45, .5)), (1.25, 1.05, .85), 10)   # cold dawn
    u = t - c
    return whip(kb('', u / 2.5, 1.12, 1.2, (.5, .45), (.5, .45), im=led('dawn', ticks=18, dawn=True)), u)

def S17(t, T):
    c = wt('My') - .1
    z = 1.0 + 1.0 * eout(t / max(c, .1)); cy = .5 + (row_y(11) - .5) * ease(t / max(c, .1))
    hi = clamp((t - c) * 3)
    return kb('', 1, z, z, (.5, cy), (.5, cy), im=ledger(T, ticks=18, dawn=True, hi12=hi))

def S18(t, T):
    s0 = wt('Crossed') + .05; n0 = wt('Dated') - .1
    img = ledger(T, ticks=18, dawn=True, hi12=1, strike=clamp((t - s0) / .5), note=clamp((t - n0) / .3))
    return shake(kb('', 1, 2.05, 2.05, (.55, row_y(11)), (.55, row_y(11)), im=img), t - s0, 5, 5)

def S19(t, T):
    c = wt('first') - .1
    if t < c: return kb('kai_scared', t / c, 1.12, 1.3, (.5, .42), (.5, .4)) * 1.2
    u = t - c
    img = flash(rain(kb('ext', u / 2, 1.9, 2.1, (.66, .25), (.66, .26)) * 1.1, T, 1.4, .25, 3200, 1.3), u - .15, 170, 5)
    return whip(img, u)

def S20(t, T):
    c = wt('black') - .1
    if t < c: return whip(kb('stand_wide', t / c, 1.0, 1.1) * .95, t)
    u = t - c
    img = kb('dawn_stand', u / (D + PAD - c), 1.0, 1.35, (.5, .5), (.5, .58))
    def tag(cn):   # a brass key tag on the black umbrella's strap: FLAT 12
        a = clamp((u - .5) * 3); x, y = W * .55, H * (.62 - .02 * ease(u / 3))
        cn.save(); cn.translate(x, y); cn.rotate(-12 + 4 * math.sin(T * 2))
        cn.drawRoundRect(skia.Rect.MakeXYWH(-90, -45, 180, 90), 16, 16, E.P(E.C(200, 150, 60, 255 * a)))
        cn.drawRoundRect(skia.Rect.MakeXYWH(-90, -45, 180, 90), 16, 16, E.P(E.C(90, 60, 20, 255 * a), 'stroke', 5))
        f = font(46); w = f.measureText('FLAT 12'); cn.drawString('FLAT 12', -w / 2, 16, f, E.P(E.C(40, 25, 10, 255 * a))); cn.restore()
    return whip(sk(img, tag), u)

def S21(t, T):
    c = wt('counts') - .1; end = (D + PAD) - .9
    if t < c: return kb('porter_back', t / c, 1.1, 1.2, (.45, .4), (.42, .36)) * .95
    if t < end: return whip(kb('', (t - c) / 2, 1.1, 1.2, (.5, .5), (.5, .5), im=led('t17', ticks=18)), t - c)
    u = t - end   # loop: straight back into frame 1
    img = kb('hook', 0, 1.14, 1.14, (.5, .48), (.5, .48))
    return whip(drips(img, T, .3, .7, .62, .82), u)

# ---------------------------------------------------------------- overlays (mystery: no badges; keep out of the top 20%)
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': '18 UMBRELLAS.|17 NAMES.', 'y': .7}]
    if idx == 1: o += [{'type': 'label', 'text': 'FLAT 12', 'pos': [.5, .72], 'color': YEL, 'from': wt('six') - .1}]
    if idx == 2: o += [{'type': 'label', 'text': '10:00 PM', 'pos': [.5, .82], 'color': YEL, 'from': .2, 'to': wt('porter') - .2}]
    if idx == 5: o += [{'type': 'label', 'text': '17 = 17', 'pos': [.5, .8], 'color': GREEN, 'from': wt('Seventeen', end=True) + .3, 'to': wt('Every') - .2}]
    if idx == 6: o += [{'type': 'label', 'text': '2 RINGS = SAFE', 'pos': [.5, .8], 'color': GREEN, 'from': wt('twice') - .1, 'to': wt('Then') - .2}]
    if idx == 7: o += [{'type': 'label', 'text': '1 RING', 'pos': [.5, .8], 'color': RED, 'from': wt('once') - .05}]
    if idx == 8: o += [{'type': 'label', 'text': '18', 'size': 2.2, 'pos': [.5, .78], 'color': RED, 'from': wt('Eighteen')}]
    if idx == 14: o += [{'type': 'label', 'text': '2:00 AM', 'pos': [.5, .82], 'color': YEL, 'from': .2, 'to': wt('someone') - .2}]
    if idx == 18: o += [{'type': 'label', 'text': 'ONE YEAR AGO TONIGHT', 'pos': [.5, .82], 'color': RED, 'from': wt('Dated') - .1}]
    if idx == 21: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'y': .74, 'from': wt('counts') - .1}]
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
