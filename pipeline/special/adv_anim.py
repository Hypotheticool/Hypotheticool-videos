"""Animate every scene of the mystery Short "Door one opened a day early" over its Cycles plates
(2D camera moves, cuts, falling snow, candle flicker, strip-light flicker, knocks, peephole fisheye, clock / date / polaroid cards).
python3 adv_anim.py <scene> [still_times...]  ->  adv/s<scene>/f_####.png + meta.json (overlays read by compose.py)
Mystery captions sit at the TOP, so overlays here stay in the middle/lower half."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/adv'; CFG = json.load(open(f'{ROOT}/topic.json'))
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

SNOW = np.random.default_rng(5).random((260, 4))
def snow(img, T, k=1.0, speed=120, near=1.0):
    """falling snow: soft flakes with depth, drifting sideways"""
    def f(c):
        for x, y, z, b in SNOW:
            v = speed * (.4 + z) * near; py = (y * (H + 100) + T * v) % (H + 100) - 50
            px = (x * W + 30 * math.sin(T * (.6 + z) + y * 20) + T * 15 * z) % W
            c.drawCircle(px, py, (1.5 + 5 * z * z) * near, E.P(E.C(235, 240, 255, (90 + 140 * b) * k), blur=.6 + 2 * (1 - z)))
    return sk(img, f)
def candle_flick(T, seed=0):
    return 1 + .07 * math.sin(T * 17 + seed) * math.sin(T * 7.3 + seed * 3) + .04 * math.sin(T * 41)

def date_card(T, top, big, u=0.0, red=False):
    """a tear-off desk calendar page, extreme close-up"""
    def f(c):
        c.clear(E.C(10, 12, 20)); z = 1 + .06 * ease(u); cx, cy = W / 2, H * .47
        c.save(); c.translate(cx, cy); c.scale(z, z); c.rotate(-3)
        c.drawRoundRect(skia.Rect.MakeXYWH(-330, -430, 660, 860), 26, 26, E.P(E.C(236, 228, 208)))
        c.drawRoundRect(skia.Rect.MakeXYWH(-330, -430, 660, 210), 26, 26, E.P(E.C(160, 25, 25) if not red else E.C(40, 70, 50)))
        c.drawRect(skia.Rect.MakeXYWH(-330, -260, 660, 40), E.P(E.C(160, 25, 25) if not red else E.C(40, 70, 50)))
        for k in range(7): c.drawCircle(-270 + k * 90, -405, 12, E.P(E.C(40, 30, 30)))
        text(c, top, 0, -280, 96, (255, 255, 255), stroke=False)
        text(c, big, 0, 180, 360, (30, 28, 34), stroke=False)
        c.restore()
        c.drawCircle(W * .2, H * .2, 900, E.P(E.C(255, 150, 60, 35), blur=200, add=True))
    return sk(blank(), f) * (.8 * VIGM + .05)

def polaroid(T, u=0.0):
    """the old photo taped inside the calendar: Leo leaving flat 7 with a box, sepia, curled tape"""
    src = plate('leo_photo'); ph = cv2.resize(src[int(H * .12):int(H * .62), :], (560, 520))
    lum = ph.mean(2, keepdims=True); ph = lum * np.float32([.62, .8, 1.0]) * .95 + 12   # sepia in BGR
    bg = blank((12, 16, 22)); bg = cv2.GaussianBlur(kb('oldcal_cu', 1, 1.6, 1.6), (0, 0), 14) * .45
    card = np.full((720, 640, 3), np.float32([200, 222, 232]))
    card[40:560, 40:600] = ph
    z = 1.0 + .08 * ease(u); a = -4 + 2 * ease(u)
    Mx = cv2.getRotationMatrix2D((320, 360), a, z); Mx[0, 2] += W / 2 - 320; Mx[1, 2] += H * .47 - 360
    mask = cv2.warpAffine(np.ones((720, 640), np.float32), Mx, (W, H))[..., None]
    out = bg * (1 - mask) + cv2.warpAffine(card, Mx, (W, H)) * mask
    def f(c):
        c.save(); c.translate(W / 2, H * .47 - 380 * z); c.rotate(a + 6)
        c.drawRect(skia.Rect.MakeXYWH(-90, -28, 180, 56), E.P(E.C(230, 220, 170, 150))); c.restore()
        text(c, 'FLAT 7  ·  XMAS EVE', W / 2 + 10, H * .47 + 290 * z, 46, (60, 55, 70), stroke=False)
    return sk(out, f)

def glint(img, u, x, y, k=1.0):
    def f(c):
        a = clamp(1 - abs(u - .5) * 2) * k
        if a <= 0: return
        for ang in (0, 90, 45, 135):
            c.save(); c.translate(W * x, H * y); c.rotate(ang + 20 * u)
            L_ = (90 if ang % 90 == 0 else 45) * a
            c.drawLine(-L_, 0, L_, 0, E.P(E.C(255, 240, 200, 255 * a), 'stroke', 5 if ang % 90 == 0 else 3)); c.restore()
        c.drawCircle(W * x, H * y, 40 * a, E.P(E.C(255, 220, 150, 160 * a), blur=20, add=True))
    return sk(img, f)
def halo(img, T, x, y, r=170, k=1.0):
    """warm candle-flame halo (the plate's flame is a white-hot core; this adds the orange glow around it)"""
    def f(c):
        fl = candle_flick(T, 4)
        c.drawCircle(W * x, H * y, r * fl, E.P(E.C(255, 150, 50, 110 * k), blur=r * .5, add=True))
        c.drawCircle(W * x, H * y, r * .35 * fl, E.P(E.C(255, 190, 90, 140 * k), blur=r * .2, add=True))
    return sk(img, f)
def knocks(img, t, times, amp=16):
    for k_ in times: img = shake(img, t - k_, amp, 7)
    return img

# ---------------------------------------------------------------- scenes
def S0(t, T):   # HOOK: door 1 already open, warm glow, pencil 7; push in fast
    c = wt('open') - .05
    if t < c:
        img = kb('hook', t / 2.2, 1.18, 1.06, (.5, .5), (.5, .48)) * candle_flick(T)
        img = halo(img, T, .53, .5, 260, .55 + .25 * math.sin(T * 5))
        return motes(shake(img, t, 8, 4), T, .6)
    u = t - c
    return whip(kb('door1_cu', u / 1.6, 1.05, 1.18, (.5, .48), (.5, .46)) * candle_flick(T, 2), u)

def S1(t, T):
    c = wt('seven') - .1
    if t < c: return snow(kb('ext', t / c, 1.0, 1.07, (.5, .45), (.5, .43)) * 1.15, T)
    u = t - c   # push into flat 7's lit window
    return whip(snow(kb('ext', u / 2.5, 1.9, 2.2, (.34, .43), (.33, .43)) * 1.15, T, 1, near=1.4), u)

def S2(t, T):
    c = wt('calendar') - .1
    if t < c: return motes(kb('lobby_wide', t / c, 1.0, 1.1, (.5, .5), (.55, .42)), T, .5)
    u = t - c
    return whip(motes(kb('cal_closed', u / 2.2, 1.0, 1.08, (.5, .45), (.5, .43)), T, .5), u)

def S3(t, T):
    c = wt('One') - .1
    if t < c: return kb('cal_closed', t / c, 1.15, 1.35, (.4, .45), (.6, .47))
    u = t - c
    return whip(snow(kb('ext', u / 2.5, 1.1, 1.0, (.5, .42), (.5, .45)) * 1.1, T, .8), u)

def S4(t, T):
    c = wt('he') - .1; c2 = wt('reads') - .1
    if t < c: return clock_card(T, 7, 0, t / c)
    if t < c2: u = t - c; return whip(kb('lobby_wide', u / 2, 1.3, 1.45, (.55, .42), (.56, .38)), u)
    u = t - c2
    return whip(kb('cal_closed', u / 2.5, 1.6, 1.8, (.38, .5), (.4, .5)), u)

def S5(t, T):
    c = wt('candle') - .1
    if t < c: return snow(kb('ext', t / c, 1.5, 1.6, (.35, .45), (.34, .44)) * 1.1, T, .8, near=1.3)
    u = t - c
    return whip(halo(kb('candle_cu', u / 2.2, 1.0, 1.12, (.5, .5), (.5, .46)) * candle_flick(T), T, .5, .37), u)

def S6(t, T):
    c = wt('glows') - .1
    img = snow(kb('ext_glow', t / (D + PAD), 1.12, 1.0, (.5, .45), (.5, .45)) * 1.1 * candle_flick(T, 1) ** .5, T, .9)
    return flash(img, t - c, 50, 3)

def S7(t, T):
    c = wt('I') - .1
    if t < c: return date_card(T, 'NOVEMBER', '30', t / c)
    u = t - c
    return whip(kb('kai_door', u / 2, 1.0, 1.1, (.5, .5), (.52, .45)) * 1.2 + 3, u)

def S8(t, T):
    c = wt('went') - .1
    if t < c: return clock_card(T, 0, 0, t / c)
    u = t - c
    return whip(motes(kb('lobby_kai', u / 2.2, 1.0, 1.1, (.5, .5), (.55, .45)), T, .5), u)

def S9(t, T):
    c = wt('A') - .1
    if t < c: return kb('cal_open', t / c, 1.0, 1.2, (.5, .45), (.42, .43)) * candle_flick(T)
    u = t - c
    return whip(motes(kb('hook', u / 2, 1.0, 1.12, (.5, .5), (.5, .48)) * candle_flick(T), T, .5), u)

def S10(t, T):
    c = wt('Seven') - .1
    img = kb('door1_cu', t / (D + PAD), 1.0, 1.45, (.5, .5), (.5, .47)) * candle_flick(T)
    return shake(img, t - c, 10, 5)

def S11(t, T):
    c = wt('He') - .1
    img = kb('hall_porter', t / c, 1.0, 1.15) if t < c else kb('hall_porter_cu', (t - c) / 2.2, 1.0, 1.12, (.5, .45), (.5, .4))
    img = img * flicker(T, 1, .35)
    return whip(img, t - c) if t >= c else img

def S12(t, T):
    img = kb('hall_porter_cu', t / (D + PAD), 1.5, 1.9, (.5, .36), (.5, .33)) * flicker(T, 2, .45) * .95
    return shake(img, t, 4, 2)

def S13(t, T):
    c = wt('I', end=False) - .1
    if t < c: return kb('kai_window', t / c, 1.0, 1.1, (.5, .5), (.42, .45)) * candle_flick(T)
    u = t - c
    return whip(snow(halo(kb('candle_cu', u / 2, 1.1, 1.25, (.5, .48), (.5, .45)) * candle_flick(T, 3), T, .5, .36, 200), T, .5), u)

def S14(t, T):
    c = wt('radiator') - .1; c2 = wt('Seven') - .05; e = D + PAD - .2
    if t < c: return clock_card(T, 3, 0, t / c)
    ks = [c2 + k * (e - c2) / 7 for k in range(7)]
    if t < c2: u = t - c; return whip(kb('radiator', u / 2, 1.0, 1.1), u)
    u = t - c2
    img = kb('kai_scared', u / (e - c2), 1.0, 1.15, (.5, .45), (.5, .4)) * 1.15
    return whip(knocks(img, t, ks, 12), u)

def S15(t, T):
    c = wt('hallway') - .1; c2 = wt('One') - .1
    if t < c: return kb('kai_door', t / c, 1.1, 1.25, (.5, .45), (.52, .4)) * 1.2
    u = t - c; img = kb('peep_on', u / (D + PAD - c), 1.1, 1.3)
    # lights go out one by one: crossfade on -> half -> dark
    a1 = clamp((t - c2) / .5); a2 = clamp((t - c2 - .8) / .5)
    if a1 > 0: img = img * (1 - a1) + kb('peep_half', u / (D + PAD - c), 1.1, 1.3) * a1
    if a2 > 0: img = img * (1 - a2) + kb('peep_dark', u / (D + PAD - c), 1.1, 1.3) * a2 * 1.6
    return whip(fisheye(img), u)

def S16(t, T):
    c = wt('cupboard') - .1
    if t < c: return grade(kb('lobby_wide', t / c, 1.05, 1.12, (.55, .5), (.45, .5)), (1.25, 1.05, .85), 10)
    u = t - c
    return whip(motes(kb('cupboard', u / 2.5, 1.12, 1.0), T, .7), u)

def S17(t, T):
    c = wt('going') - .1
    if t < c: return motes(kb('cupboard', t / c, 1.3, 1.45, (.35, .3), (.65, .3)), T, .7)
    u = t - c
    return whip(motes(kb('cupboard', u / 2.5, 1.35, 1.5, (.6, .62), (.35, .62)), T, .7), u)

def S18(t, T):
    c = wt('Five') - .1
    if t < c: return motes(kb('oldcal_cu', t / c, 1.0, 1.15, (.5, .5), (.47, .48)), T, .5)
    u = t - c
    return whip(date_card(T, 'NOV 2021', '30', u / 2), u)

def S19(t, T):
    c = wt('And') - .1
    if t < c: return shake(kb('oldcal_cu', t / c, 1.4, 1.7, (.47, .48), (.47, .47)), t - wt('seven'), 8, 5)
    u = t - c
    return whip(polaroid(T, u / (D + PAD - c)), u)

def S20(t, T):
    c = wt('A') - .1
    if t < c: return date_card(T, 'DECEMBER', '25', t / c, red=True)
    u = t - c
    return whip(halo(kb('candle_cu', u / 2.5, 1.25, 1.05, (.5, .45), (.5, .5)) * candle_flick(T), T, .5, .37), u)

def S21(t, T):
    c = wt('look') - .1
    if t < c: return snow(kb('ext', t / c, 1.0, 1.06), T, .9) * 1.1
    u = t - c
    return whip(kb('leo_key', u / 2.2, 1.0, 1.1, (.5, .5), (.6, .45)), u)

def S22(t, T):
    c = wt('brass') - .1
    img = kb('leo_key', t / (D + PAD), 1.25, 1.55, (.58, .5), (.62, .52))
    return glint(img, (t - c) / .9, .55, .55) if t >= c else img

def S23(t, T):
    end = (D + PAD) - .9
    if t < end:
        img = kb('hall_porter_cu', t / end, 1.6, 1.85, (.5, .35), (.5, .33)) * flicker(T, 5, .4)
        return img
    u = t - end   # loop: back into frame 1 (door one, open, glowing)
    return whip(kb('hook', 0, 1.18, 1.18, (.5, .5), (.5, .5)) * candle_flick(T), u)

# ---------------------------------------------------------------- overlays (mystery: no badges; keep out of the top 20%)
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'DOOR 1 OPENED|A DAY EARLY', 'y': .7}]
    if idx == 1: o += [{'type': 'label', 'text': 'FLAT 7', 'pos': [.5, .74], 'color': YEL, 'from': wt('seven') - .1}]
    if idx == 3: o += [{'type': 'label', 'text': '24 DOORS = 24 FLATS', 'pos': [.5, .8], 'color': YEL, 'from': .3}]
    if idx == 4: o += [{'type': 'label', 'text': '7:00 AM', 'pos': [.5, .82], 'color': YEL, 'from': .2, 'to': wt('he') - .2}]
    if idx == 6: o += [{'type': 'label', 'text': 'DEC 24', 'pos': [.5, .8], 'color': YEL, 'from': wt('Christmas') - .1}]
    if idx == 8: o += [{'type': 'label', 'text': '12:00 AM', 'pos': [.5, .82], 'color': YEL, 'from': .2, 'to': wt('went') - .2}]
    if idx == 9: o += [{'type': 'label', 'text': 'NOV 30', 'pos': [.5, .8], 'color': RED, 'from': wt('A') - .1}]
    if idx == 10: o += [{'type': 'label', 'text': '7', 'size': 2.2, 'pos': [.5, .8], 'color': RED, 'from': wt('Seven')}]
    if idx == 14: o += [{'type': 'label', 'text': '3:00 AM', 'pos': [.5, .82], 'color': YEL, 'from': .2, 'to': wt('radiator') - .2}]
    if idx == 17: o += [{'type': 'label', 'text': '50 YEARS', 'pos': [.5, .8], 'color': YEL, 'from': wt('fifty') - .1}]
    if idx == 18: o += [{'type': 'label', 'text': 'ONLY ONCE BEFORE', 'pos': [.5, .82], 'color': RED, 'from': wt('once') - .1, 'to': wt('Five') - .15}]
    if idx == 23: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'y': .74, 'from': .3}]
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
