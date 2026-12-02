"""Animate every scene of "What if every human vanished?" over its Cycles plates (2D camera moves, lights going out, rising water,
steam, cards). python3 vanish_anim.py <scene> [still_times...] -> vanish/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/vanish'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, GREEN, ORANGE = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 110, 90), (90, 255, 150), (255, 170, 60)

def wt(word, line=None, end=False):
    ln = E.shown(CFG['lines'][idx if line is None else line]); words = ln.split()
    clip = D - E.lead(idx) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return XF + E.lead(idx) + tt[k][1 if end else 0]
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .5 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
PL = {}
def plate(name, grade=True):
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32)
        if name == 'nuke_red': im = 255 * (im / 255) ** 1.6 * .8
        lum = im.mean(2, keepdims=True) / 255
        im = im * .9 + (1 - lum) * np.float32([26, 12, 0]) * .8 - 3      # BGR: teal shadows, warm highlights stay
        im = im * (.92 + .1 * lum) * VIGM
        PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def kbpt(p, u, z0, z1, c0=(.5, .5), c1=(.5, .5)):
    t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t); cy = (c0[1] + (c1[1] - c0[1]) * t)
    return (.5 + (p[0] - cx) * z, .5 + (p[1] - cy) * z)

def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=3.0):
    a = amp * math.exp(-t * decay)
    if a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def whip(img, t, dur=.12, vertical=False):
    if t >= dur: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img
def mixm(a, b, m): m = m[..., None] if m.ndim == 2 else m; return a * (1 - m) + b * m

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
def glow(img, x, y, r, col, k=1.0):
    """additive light bloom at (x, y) fractions; col RGB"""
    d2 = ((XX - x * W) ** 2 + (YY - y * H) ** 2) / (r * r)
    g = (np.exp(-d2 * 2.0) * .9 + np.exp(-d2 * .25) * .25) * k
    return img + g[..., None] * np.float32(col[::-1])[None, None, :]

# ---------------------------------------------------------------- effects
def lights_out(lit, dark, u, seed=1, cols=24, rows=40):
    """block-by-block blackout: every cell of a grid switches from the lit plate to the dark plate at its own random time"""
    r = np.random.default_rng(seed); th = r.random((rows, cols)).astype(np.float32) * .85 + .05
    th = th * .7 + .3 * np.linspace(0, 1, cols, dtype=np.float32)[None, :]       # it rolls across the city, left to right
    m = np.clip((u - th) / .04, 0, 1)
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST); m = cv2.GaussianBlur(m, (0, 0), 3)
    flick = (np.abs(u - th) < .05).astype(np.float32) * (np.sin(u * 400 + th * 50) > 0)
    flick = cv2.resize(flick, (W, H), interpolation=cv2.INTER_NEAREST) * .6
    return mixm(lit, dark, np.clip(m + flick, 0, 1))

def _fbm(seed, w=270, h=480):
    r = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32); amp = 1.0
    for s in (4, 8, 16, 32, 64):
        n = r.random((max(2, h * s // 480), max(2, w * s // 270))).astype(np.float32)
        acc += amp * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC); amp *= .55
    acc -= acc.min(); acc /= acc.max()
    acc = np.vstack([np.hstack([acc, acc[:, ::-1]]), np.hstack([acc[::-1], acc[::-1, ::-1]])])
    return cv2.resize(cv2.GaussianBlur(acc, (0, 0), 1.5), (W, H), interpolation=cv2.INTER_CUBIC)
NZ = None
def noise():
    global NZ
    if NZ is None: NZ = [_fbm(11), _fbm(23)]
    return NZ

def steam(img, T, src, width=.2, height=.45, k=1.0, col=(235, 235, 240), drift=40.0):
    """billowing cooling-tower steam rising from src (fractions)"""
    a = np.zeros((H, W), np.float32)
    for j, nz in enumerate(noise()):
        dy = (T * 50 * (1 + .4 * j)) % H; dx = drift * T * .3 + 20 * math.sin(T * .5 + j)
        a += cv2.warpAffine(nz, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_WRAP) * (.6 if j == 0 else .4)
    a = np.clip((a - .3) * 2.0, 0, 1)
    sx, sy = src[0] * W, src[1] * H; hy = (sy - YY) / (H * height)          # 0 at the lip, 1 at the top of the plume
    wid = W * width * (1 + 1.5 * np.clip(hy, 0, 1))
    m = np.clip(1 - np.abs(XX - sx - hy * W * .08) / wid, 0, 1) * np.clip(hy * 8, 0, 1) * np.clip(1.3 - hy, 0, 1)
    a = (a * .6 + .4) * m * k
    return img * (1 - a[..., None] * .85) + np.float32(col[::-1]) * a[..., None] * .85

def water_rise(dry, wet, u, T, top=.55):
    """flood water climbing the frame from the bottom to y=top (fraction), wavy edge + a bright waterline"""
    lvl = H * (1.02 - (1.02 - top) * ease(u)) + 10 * np.sin(XX / 70 + T * 5) + 6 * np.sin(XX / 23 - T * 7)
    m = np.clip((YY - lvl) / 10, 0, 1)
    out = mixm(dry, wet * .9 + np.float32([30, 25, 5]) * .3, m)
    line = np.exp(-((YY - lvl) / 5) ** 2) * .5
    return out + line[..., None] * np.float32([210, 230, 200])

def drips(img, T, x0, x1, k=1.0, n=30):
    """water seeping down a wall / out of the pump pipe (streaks)"""
    rng = np.random.default_rng(5); S = rng.random((n, 3))
    def f(c):
        for x, s, ph in S:
            p = (T * (1.2 + s) + ph) % 1; X = W * (x0 + (x1 - x0) * x); Y = H * (.1 + .9 * p)
            c.drawLine(X, Y - 60, X, Y, E.P(E.C(200, 235, 255, 150 * k * (1 - p)), 'stroke', 4, blur=1.5))
    return sk(img, f)

def alarm(img, T, k=1.0):
    p = .5 + .5 * math.sin(T * 9)
    return img * (1 - .25 * k * p) + np.float32([10, 20, 200]) * (.35 * k * p) * VIGM

# ---------------------------------------------------------------- cards
def pool_card(T, u):
    """13 million gallons a day = about 20 Olympic pools (660,000 gal each), filling one by one"""
    img = blur(kb('subway_pump', u, 1.15, 1.22), 14) * .35
    def f(c):
        n = int(clamp(u * 1.25) * 20 + .999) if u > 0 else 0
        for k in range(20):
            r, q = divmod(k, 4); x = W * (.17 + q * .22); y = H * (.3 + r * .075)
            on = k < n; fill = 1.0 if k < n - 1 else clamp((u * 1.25 * 20) - k)
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 95, y - 26, 190, 52), 10, 10, E.P(E.C(220, 230, 240, 255), 'stroke', 4))
            if on: c.drawRoundRect(skia.Rect.MakeXYWH(x - 92, y - 23 + 46 * (1 - fill), 184, 46 * fill), 8, 8, E.P(E.C(70, 170, 255, 235)))
            for ln in range(1, 4): c.drawLine(x - 92, y - 23 + ln * 11.5, x + 92, y - 23 + ln * 11.5, E.P(E.C(255, 255, 255, 70), 'stroke', 2))
        text(c, '~20 OLYMPIC POOLS', W / 2, H * .72 + 40, 76, BLUE, clamp(u * 3 - .3))
        text(c, 'EVERY DAY', W / 2, H * .72 + 125, 64, WHITE, clamp(u * 3 - .5))
        text(c, '1 POOL = ABOUT 660,000 GALLONS', W / 2, H * .955, 30, (160, 170, 180), .85)
    return sk(img, f)

def wolf_card(T, u):
    """2015 census study (Deryabina et al., Current Biology): wolf numbers ~7x nearby uncontaminated reserves"""
    img = blur(kb('pripyat', u, 1.1, 1.16), 12) * .35
    def paw(c, x, y, s, a, col):
        c.drawOval(skia.Rect.MakeXYWH(x - 22 * s, y - 14 * s, 44 * s, 36 * s), E.P(E.C(*col, 255 * a)))
        for dx, dy in ((-24, -26), (-8, -38), (8, -38), (24, -26)):
            c.drawOval(skia.Rect.MakeXYWH(x + dx * s - 9 * s, y + dy * s - 11 * s, 18 * s, 22 * s), E.P(E.C(*col, 255 * a)))
    def f(c):
        a1 = clamp(u * 4); a2 = clamp(u * 3 - .5)
        text(c, 'NEARBY RESERVES', W * .5, H * .25, 54, WHITE, a1)
        paw(c, W * .5, H * .31, 1.4, a1, (200, 205, 210))
        text(c, 'CHERNOBYL ZONE', W * .5, H * .43, 54, YEL, a2)
        for k in range(7):
            r, q = divmod(k, 4); x = W * (.2 + q * .2 + (.1 if r else 0)); y = H * (.5 + r * .075)
            paw(c, x, y, 1.4, clamp(u * 6 - 1.5 - k * .35), YEL)
        text(c, '2015 CENSUS STUDY · CURRENT BIOLOGY', W / 2, H * .955, 30, (160, 170, 180), .85)
    return sk(img, f)

GRAN = None
def granite_tex():
    """speckled grey-pink granite (illustration): fine noise tiled, black mica + white feldspar specks"""
    global GRAN
    if GRAN is None:
        r = np.random.default_rng(9)
        n = _fbm(31); n = cv2.resize(n, (W // 3, H // 3)); n = np.tile(n, (3, 3))[:H, :W]
        n2 = cv2.resize(_fbm(41), (W, H))
        base = (n * .5 + n2 * .5)[..., None] * np.float32([70, 66, 72]) + 95
        pink = cv2.resize(_fbm(37), (W, H))[..., None] * np.float32([15, 22, 40])
        spk = cv2.GaussianBlur((r.random((H, W)) > .975).astype(np.float32), (0, 0), 1.0)[..., None]
        blk = cv2.GaussianBlur((r.random((H, W)) > .985).astype(np.float32), (0, 0), 1.3)[..., None]
        GRAN = np.clip(base + pink + spk * 200 - blk * 260, 0, 255)
    return GRAN

def rushmore_card(T, u):
    """granite slab (illustration) + a ruler: 1 inch of rock worn away every 10,000 years (NPS)"""
    img = kb('x', u, 1.0, 1.08, im=granite_tex()) * .55
    def f(c):
        a = clamp(u * 3); x0 = W * .5 - 70; y0 = H * .27; ppi = 360   # 1 inch drawn big (not to scale)
        c.drawRect(skia.Rect.MakeXYWH(x0, y0, 140, ppi), E.P(E.C(250, 215, 60, 245 * a)))
        for k in range(17):
            y = y0 + k * ppi / 16
            c.drawLine(x0, y, x0 + (90 if k % 8 == 0 else 50 if k % 4 == 0 else 30), y, E.P(E.C(20, 20, 20, 255 * a), 'stroke', 5))
        text(c, '1 INCH', W * .5, y0 - 30, 80, YEL, a)
        p = clamp(u * 1.4 - .2)
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .12, y0 + ppi + 70, W * .76, 40), 20, 20, E.P(E.C(255, 255, 255, 80 * a)))
        c.drawRoundRect(skia.Rect.MakeXYWH(W * .12, y0 + ppi + 70, W * .76 * p, 40), 20, 20, E.P(E.C(255, 222, 40, 240 * a)))
        text(c, f'{int(p * 10000):,} YEARS', W * .5, y0 + ppi + 190, 90, WHITE, a)
        text(c, 'GRANITE ILLUSTRATION · NOT TO SCALE', W / 2, H * .955, 30, (230, 230, 230), .85)
    return sk(img, f)

STARS = np.random.default_rng(3).random((420, 3))
def radio_card(T, u):
    """Earth's radio bubble: broadcasts since the 1920s spread at light speed, now over 100 light-years out (not to scale)"""
    img = np.zeros((H, W, 3), np.float32)
    e = plate('earth_night'); ez = clamp(1 - u * 1.4, .05, 1)
    cx, cy = W * .5, H * .42
    def f(c):
        for x, y, s in STARS:
            c.drawCircle(W * x, H * y, .8 + 2.2 * s ** 3, E.P(E.C(220, 230, 255, 120 + 135 * s)))
        for k in range(6):
            ph = (T * .28 + k / 6) % 1; rr = 40 + ph * W * .62
            c.drawCircle(cx, cy, rr, E.P(E.C(120, 220, 255, 230 * (1 - ph) * clamp(u * 5)), 'stroke', 6 - 3 * ph))
        c.drawCircle(cx, cy, W * .44, E.P(E.C(255, 222, 40, 220 * clamp(u * 3 - .5)), 'stroke', 5))
        c.drawCircle(cx, cy, 26, E.P(shader=E.radial(cx - 8, cy - 8, 40, [E.C(140, 200, 255, 255), E.C(20, 60, 140, 255)])))
        text(c, 'EARTH', cx, cy + 80, 44, WHITE, clamp(u * 4))
        text(c, '100+ LIGHT-YEARS', cx, cy - W * .44 - 30, 64, YEL, clamp(u * 3 - .5))
        text(c, 'NOT TO SCALE', W / 2, H * .955, 30, (160, 170, 180), .85)
    return sk(img, f)

# ---------------------------------------------------------------- scenes
PHONE = (.46, .73); HEAD = (.93, .485)      # in street_cu (measured from the still)

def hook_frame(t, T, z0=1.35, z1=1.18):
    c0 = (.62, .58); u = t / 1.6
    img = kb('street_cu', u, z0, z1, c0, c0)
    p = kbpt(PHONE, u, z0, z1, c0, c0); h = kbpt(HEAD, u, z0, z1, c0, c0)
    fl = .75 + .25 * (math.sin(T * 23) > -.6)
    img = glow(img, p[0], p[1], 110, (120, 170, 255), .55 + .25 * math.sin(T * 6))
    img = glow(img, h[0], h[1], 170, (255, 240, 210), fl)
    return img

def S0(t, T):
    c = 1.5
    if t < c: return shake(hook_frame(t, T), t, 12, 2.5)
    u = t - c
    return whip(kb('street_lit', u / 1.6, 1.08, 1.18, (.5, .55), (.5, .52)), u)

def S1(t, T):
    c = 1.05
    if t < c: return kb('skyline_lit', t / c, 1.15, 1.25, (.5, .45), (.5, .42))
    u = t - c
    return whip(kb('street_lit', u / 1.6, 1.35, 1.45, (.62, .45), (.62, .42)), u, vertical=True)

def S2(t, T):
    c = wt('cities') - .2
    if t < c:
        u = t / c; z = (1.12, 1.2, (.5, .44), (.5, .42))
        return lights_out(kb('skyline_lit', u, *z), kb('skyline_dark', u, *z), clamp(u * 1.15), 2)
    u = t - c; z = (1.0, 1.1, (.5, .55), (.5, .52))
    k = clamp(u / .9); fl = 1.0 if k >= 1 else (k + (1 - k) * (math.sin(u * 47) > .2) * .0) if (math.sin(u * 31) > 0) else k * .3
    return whip(mixm(kb('street_lit', u / 1.8, *z), kb('street_dark', u / 1.8, *z), np.full((H, W), clamp(fl), np.float32)), u)

def S3(t, T):
    c = 1.4
    if t < c: return drips(kb('subway_dry', t / c, 1.25, 1.12, (.5, .5), (.5, .48)), T, .1, .9, .5)
    c2 = wt('gallons') - .1
    if t < c2:
        u = t - c
        return whip(drips(kb('subway_pump', u / (c2 - c), 1.0, 1.12, (.5, .5), (.55, .5)), T, .7, .95, .9), u)
    return whip(pool_card(T, clamp((t - c2) / 1.8)), t - c2)

def S4(t, T):
    c = 1.0
    if t < c:
        z = (1.08, 1.14, (.5, .5), (.5, .5)); return shake(kb('subway_pump', t / c, *z) * (.75 + .25 * (math.sin(t * 30) > 0)), t, 6, 1)
    u = t - c; z = (1.15, 1.05, (.5, .55), (.5, .5))
    return whip(water_rise(kb('subway_dry', u / 2.2, *z), kb('subway_flood', u / 2.2, *z), clamp(u / 1.6), T, .52), u)

TOWERS = [(.07, .33), (.54, .42)]
def nuke_img(name, u, z, T, k=1.0):
    img = kb(name, u, *z)
    for i, tp in enumerate(TOWERS):
        p = kbpt(tp, u, *z)
        img = steam(img, T + i * 3, p, .1, .3, k, (235, 230, 230) if name == 'nuke' else (190, 150, 170))
    return img

def S5(t, T):
    c = wt('Then') - .15
    if t < c: return nuke_img('nuke', t / c, (1.0, 1.12, (.5, .5), (.45, .48)), T)
    u = t - c; z = (1.15, 1.3, (.55, .55), (.6, .6))
    return whip(shake(alarm(nuke_img('nuke_red', u / 2.6, z, T, .8), T), u, 10, 1.5), u)

def S6(t, T):
    c = wt('wolves') - .2
    if t < c: return kb('pripyat', t / c, 1.0, 1.15, (.5, .5), (.55, .45))
    return whip(wolf_card(T, clamp((t - c) / 1.6)), t - c)

def S7(t, T):
    c = 1.6
    if t < c: return whip(kb('parking', t / c, 1.3, 1.15, (.4, .6), (.45, .58)), t)
    u = t - c
    return whip(kb('parking', u / 2.2, 1.0, 1.08, (.5, .5), (.5, .48)), u)

def S8(t, T):
    c = wt('bridges') - .2
    if t < c: return kb('bridge', t / c, 1.0, 1.08, (.5, .5), (.48, .5))
    u = t - c
    return whip(shake(kb('bridge', u / 2.0, 1.4, 1.6, (.45, .55), (.48, .6)), u, 6, 2), u)

def S9(t, T):
    c = wt('Mount') - .2
    if t < c: return kb('x', t / c, 1.3, 1.1, im=granite_tex()) * (.8 + .2 * VIGM)
    return whip(rushmore_card(T, clamp((t - c) / 2.6)), t - c)

def S10(t, T):
    return kb('earth_night', t / (D + PAD), 1.0, 1.25, (.6, .5), (.66, .45))

def S11(t, T):
    c = .8
    if t < c: return kb('earth_night', t / c, 1.25, 1.1, (.66, .45), (.6, .45))
    return whip(radio_card(T, clamp((t - c) / 2.2)), t - c)

def S12(t, T):
    end = (D + PAD) - 1.2
    if t < end:
        u = t / end
        return radio_card(T, 1.0) * (1 - .6 * u) + kb('skyline_dark', u, 1.2, 1.1) * .6 * u
    return whip(hook_frame(0, T), t - end)       # loop: the first frame again

def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': '8 BILLION|PEOPLE GONE', 'y': .11}]
    if idx == 2: o += [{'type': 'label', 'text': 'HOURS TO DAYS', 'pos': [.5, .2], 'color': YEL, 'from': .3}]
    if idx == 3: o += [{'type': 'datestamp', 'text': 'NEW YORK CITY SUBWAY', 'y': .2, 'from': .1, 'to': wt('gallons') - .4},
                       {'type': 'badge', 'value': '13 MILLION', 'unit': 'GALLONS A DAY', 'pos': [.5, .2], 'from': wt('gallons') - .1, 'size': 66}]
    if idx == 4: o += [{'type': 'label', 'text': 'PUMPS OFF', 'pos': [.5, .2], 'color': RED, 'from': .1, 'to': 1.0},
                       {'type': 'badge', 'value': '~2', 'unit': 'DAYS TO FLOOD', 'pos': [.5, .2], 'from': 1.1, 'size': 70}]
    if idx == 5: o += [{'type': 'badge', 'value': '~7', 'unit': 'DAYS OF BACKUP FUEL', 'pos': [.5, .2], 'from': .3, 'size': 70, 'to': wt('Then') - .2},
                       {'type': 'label', 'text': 'MELTDOWN RISK', 'pos': [.5, .2], 'color': RED, 'from': wt('Then')}]
    if idx == 6: o += [{'type': 'datestamp', 'text': 'CHERNOBYL, UKRAINE · EVACUATED 1986', 'y': .2, 'from': .1, 'to': wt('wolves') - .25},
                       {'type': 'badge', 'value': '7X', 'unit': 'MORE WOLVES', 'pos': [.5, .12], 'from': wt('wolves'), 'size': 70}]
    if idx == 7: o += [{'type': 'label', 'text': '~10 YEARS', 'pos': [.5, .2], 'color': GREEN, 'from': .2}]
    if idx == 8: o += [{'type': 'label', 'text': 'A FEW CENTURIES', 'pos': [.5, .2], 'color': ORANGE, 'from': .2}]
    if idx == 9: o += [{'type': 'label', 'text': "MOUNT RUSHMORE'S GRANITE", 'pos': [.5, .2], 'color': WHITE, 'from': wt('Mount') - .1}]
    if idx == 12: o += [{'type': 'cta', 'from': .4}]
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
