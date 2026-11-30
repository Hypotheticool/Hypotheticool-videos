"""Animate every scene of the mystery Short "The empty bus counted one" over its Cycles plates
(2D camera moves, cuts, falling snow, candle flicker, strip-light flicker, knocks, peephole fisheye, clock / date / polaroid cards).
python3 bus_anim.py <scene> [still_times...]  ->  bus/s<scene>/f_####.png + meta.json (overlays read by compose.py)
Mystery captions sit at the TOP, so overlays here stay in the middle/lower half."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/bus'; CFG = json.load(open(f'{ROOT}/topic.json'))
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

# ---------------------------------------------------------------- bus-specific effects
def ride(img, T, k=1.0):
    """the bus moving: a gentle road rumble + warm street-lamp light sweeping through the windows every ~1.7 s"""
    img = shift(img, 1.6 * k * math.sin(T * 23), 2.2 * k * math.sin(T * 17.3) + 1.2 * k * math.sin(T * 5.1))
    ph = (T / 1.7) % 1.0; x = (-.4 + 1.8 * ph) * W
    band = np.exp(-((XX - x - (YY - H / 2) * .25) / (W * .18)) ** 2)[..., None] * np.float32([40, 90, 160]) * .35 * k   # BGR warm
    return img + band
def red_pulse(img, T, x, y, k=1.0, r=260):
    def f(c): c.drawCircle(W * x, H * y, r * (1 + .05 * math.sin(T * 6)), E.P(E.C(255, 40, 20, 90 * k), blur=r * .45, add=True))
    return sk(img, f)
def beep(img, t, x, y, col=(255, 70, 40)):
    """a counter beep: a red ring pulse"""
    return rings(img, t, [0.0], x, y, col)
def handprint(img, a, x=.5, y=.5, s=1.0):
    """a hand pressed on fogged glass from the inside: the fog wiped away in a palm + five finger shape, wet and dark, with drips"""
    if a <= 0: return img
    m = skia.Surface(W, H); c = m.getCanvas(); c.clear(skia.ColorBLACK); p = E.P(E.C(255, 255, 255), blur=5)
    cx, cy = W * x, H * y
    c.save(); c.translate(cx, cy); c.scale(s, s); c.rotate(-6)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-115, -40, 230, 250), 90, 90), p)                  # palm
    for fx, ln, ang in ((-82, 165, -9), (-28, 205, -3), (28, 215, 2), (82, 180, 8)):                         # four fingers from the palm's top edge
        c.save(); c.translate(fx, -10); c.rotate(ang); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-25, -ln, 50, ln + 20), 25, 25), p); c.restore()
    c.save(); c.translate(-105, 120); c.rotate(-52); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-26, -150, 52, 160), 26, 26), p); c.restore()   # thumb
    for k_, dx in enumerate((-70, -5, 60)): c.drawRect(skia.Rect.MakeXYWH(dx, 190, 8, 90 + 60 * k_), E.P(E.C(255, 255, 255), blur=2))  # drips
    c.restore()
    mask = m.makeImageSnapshot().toarray()[..., :1].astype(np.float32) / 255 * a
    clear = blur(img, 0) * .45 + np.float32([30, 18, 8])        # the wiped glass: darker, you see the night through it
    return img * (1 - mask) + clear * mask
def route_card(T, u=0.0):
    """Route 9's line map: 12 stops down the frame, the bus dot moving stop to stop, DEPOT at the bottom"""
    def f(c):
        c.clear(E.C(12, 16, 26)); x0 = W * .34; y0, y1 = H * .2, H * .88
        c.drawLine(x0, y0, x0, y1, E.P(E.C(255, 150, 30), 'stroke', 16))
        for k in range(12):
            y = y0 + (y1 - y0) * k / 11; last = k == 11
            c.drawCircle(x0, y, 26 if last else 18, E.P(E.C(255, 255, 255)))
            c.drawCircle(x0, y, 26 if last else 18, E.P(E.C(255, 150, 30), 'stroke', 7))
            text(c, 'DEPOT' if last else f'STOP {k + 1}', x0 + 60, y + 16, 48 if last else 40, (255, 222, 40) if last else (200, 210, 230), center=False, stroke=False)
        by = y0 + (y1 - y0) * ease(u)
        c.drawCircle(x0, by, 60, E.P(E.C(255, 60, 40, 120), blur=25, add=True))
        c.drawRoundRect(skia.Rect.MakeXYWH(x0 - 40, by - 26, 80, 52), 12, 12, E.P(E.C(220, 40, 35)))
        text(c, '9', x0, by + 18, 44, (255, 255, 255), stroke=False)
        text(c, 'ROUTE 9 · NIGHT', W / 2, H * .94, 64, (255, 255, 255), stroke=False)
    return sk(blank(), f) * (.85 * VIGM + .1)
def clipboard_card(T, u=0.0, mark=0.0):
    """the inspector's clipboard, extreme close-up: the night's routes, and one fresh pencil mark by Route 9"""
    def f(c):
        c.clear(E.C(8, 8, 12)); z = 1 + .05 * ease(u)
        c.save(); c.translate(W / 2, H * .5); c.scale(z, z); c.rotate(2)
        c.drawRoundRect(skia.Rect.MakeXYWH(-400, -620, 800, 1180), 30, 30, E.P(E.C(92, 56, 28)))
        c.drawRect(skia.Rect.MakeXYWH(-350, -540, 700, 1060), E.P(E.C(228, 224, 210)))
        c.drawRoundRect(skia.Rect.MakeXYWH(-120, -650, 240, 90), 16, 16, E.P(E.C(170, 172, 178)))
        text(c, 'NIGHT RETURNS', 0, -440, 60, (30, 30, 40), stroke=False)
        for k, (rt, val) in enumerate((('ROUTE 7', '0'), ('ROUTE 8', '0'), ('ROUTE 9', ''))):
            y = -300 + k * 170
            c.drawLine(-310, y + 30, 310, y + 30, E.P(E.C(150, 160, 190), 'stroke', 3))
            text(c, rt, -300, y, 58, (40, 40, 60), center=False, stroke=False)
            if val: text(c, val, 220, y, 66, (60, 60, 70), stroke=False)
        if mark > 0:   # the stroke of a "1" being written
            k_ = ease(clamp(mark * 1.4)); x, y = 220, 40
            c.drawLine(x - 22, y - 120 + 28, x - 22 + 22 * min(1, k_ * 3), y - 120 + 28 - 28 * min(1, k_ * 3), E.P(E.C(30, 30, 35), 'stroke', 12))
            if k_ > .33: c.drawLine(x, y - 120, x, y - 120 + 150 * (k_ - .33) / .67, E.P(E.C(30, 30, 35), 'stroke', 12))
            text(c, 'ON BOARD', 0, 230, 52, (150, 30, 30), stroke=False) if mark > .7 else None
        c.restore()
        c.drawCircle(W * .8, H * .15, 700, E.P(E.C(255, 140, 50, 40), blur=200, add=True))
    return sk(blank(), f) * (.8 * VIGM + .05)
def paper_card(T, u=0.0):
    """a newspaper clipping from nine years ago (fiction): the night bus lost in a blizzard"""
    src = plate('ext'); ph = cv2.resize(src[int(H * .28):int(H * .72), :], (700, 570))
    lum = ph.mean(2, keepdims=True); ph = lum * np.float32([.72, .86, 1.0]) * .9 + 10
    bg = cv2.GaussianBlur(plate('seat_empty'), (0, 0), 16) * .35
    card = np.full((1360, 860, 3), np.float32([196, 216, 226]))
    card[470:1040, 80:780] = ph
    z = 1.0 + .07 * ease(u); a = 3 - 2 * ease(u)
    Mx = cv2.getRotationMatrix2D((430, 680), a, z); Mx[0, 2] += W / 2 - 430; Mx[1, 2] += H * .5 - 680
    mask = cv2.warpAffine(np.ones((1360, 860), np.float32), Mx, (W, H))[..., None]
    out = bg * (1 - mask) + cv2.warpAffine(card, Mx, (W, H)) * mask
    def f(c):
        c.save(); c.translate(W / 2, H * .5); c.rotate(-a); c.scale(z, z); c.translate(-430, -680)
        text(c, 'THE NIGHT LEDGER', 430, 110, 70, (40, 36, 34), stroke=False)
        c.drawLine(60, 140, 800, 140, E.P(E.C(40, 36, 34), 'stroke', 4))
        text(c, 'DECEMBER 1, 2017', 430, 190, 36, (70, 64, 60), stroke=False)
        text(c, 'NIGHT BUS LOST', 430, 300, 92, (20, 18, 18), stroke=False)
        text(c, 'IN BLIZZARD', 430, 400, 92, (20, 18, 18), stroke=False)
        text(c, "Route 9's last run never reached the depot", 430, 1100, 34, (60, 55, 52), stroke=False)
        for k in range(5): c.drawLine(80, 1150 + k * 38, 780 - (k == 4) * 260, 1150 + k * 38, E.P(E.C(120, 112, 105), 'stroke', 10))
        c.restore()
    return sk(out, f)
def convex(img):
    """the driver's round convex mirror: flipped left-right, bulged, a thick black rim"""
    img = img[:, ::-1].copy()
    if 'cv' not in PL:
        r = W * .46; cx, cy = W / 2, H * .46
        dx, dy = (XX - cx) / r, (YY - cy) / r; rr = np.sqrt(dx * dx + dy * dy)
        f = 1 + .7 * rr * rr; PL['cv'] = ((cx + dx / f * r * 1.4).astype(np.float32), (cy + dy / f * r * 1.4).astype(np.float32), rr)
    mx, my, rr = PL['cv']; out = cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    inside = np.clip((1 - rr) * 40, 0, 1)[..., None]
    rim = np.clip(1 - np.abs(rr - 1.03) * 14, 0, 1)[..., None]
    shine = np.exp(-(((XX - W * .36) / (W * .12)) ** 2 + ((YY - H * .34) / (H * .06)) ** 2))[..., None] * 60
    bg = cv2.GaussianBlur(plate('aisle_dim'), (0, 0), 20) * .3
    return (out * .92 + shine) * inside + bg * (1 - inside) * (1 - rim) + rim * np.float32([18, 18, 20])

CTR = (.49, .47)   # where the counter's digit sits in the counter plates (checked on stills)

# ---------------------------------------------------------------- scenes
def S0(t, T):   # HOOK: the counter reads 1, red glow, push in; whip to the empty aisle
    c = wt('bus') - .1
    if t < c:
        img = kb('hook', t / 2.0, 1.22, 1.08, CTR, CTR)
        img = red_pulse(img, T, CTR[0], CTR[1], .8)
        return shake(beep(img, t - .05, CTR[0], CTR[1]), t, 10, 4)
    u = t - c
    return whip(ride(kb('aisle_empty', u / 2.0, 1.0, 1.15, (.5, .5), (.5, .47)) * flicker(T, 1, .25), T), u)
def S1(t, T):
    c = wt('Route') - .1
    if t < c: return snow(kb('ext', t / c, 1.0, 1.12, (.5, .5), (.5, .47)), T, 1.0)
    u = t - c
    return whip(ride(kb('kai_n', u / 2.5, 1.0, 1.12, (.5, .45), (.48, .4)), T, .8), u)
def S2(t, T):
    c = wt('Twelve') - .1; c2 = wt('Every') - .1
    if t < c: return clock_card(T, 2, 10, t / c)
    if t < c2: u = t - c; return whip(route_card(T, u / (c2 - c)), u, vertical=True)
    u = t - c2
    return whip(snow(kb('ext', u / 2, 1.25, 1.35, (.5, .5), (.5, .48)), T, 1.0, near=1.3), u)
def S3(t, T):
    c = wt('beeps') - .1
    if t < c: return ride(kb('door_exit', t / c, 1.15, 1.05, (.6, .5), (.55, .5)), T, .6)
    u = t - c
    img = red_pulse(kb('ctr4', u / 2.5, 1.05, 1.2, CTR, CTR), T, CTR[0], CTR[1], .6)
    return whip(beep(img, u - .1, CTR[0], CTR[1]), u)
def S4(t, T):
    c = wt('counts') - .1; c2 = wt('down') - .05
    if t < c: return snow(kb('door_exit', t / c, 1.05, 1.2, (.6, .5), (.66, .48)), T, .5)
    u = t - c
    img = kb('ctr4' if t < c2 else 'ctr0', u / 2, 1.2, 1.3, CTR, CTR)
    img = red_pulse(img, T, CTR[0], CTR[1], .6)
    return whip(beep(img, t - c2, CTR[0], CTR[1]), u)
def S5(t, T):
    c = wt('zero') - .15
    if t < c: return snow(kb('ext_far', t / c, 1.0, 1.1), T, 1.0)
    u = t - c
    return whip(shake(kb('ctr0', u / 2.5, 1.25, 1.5, CTR, CTR), u - (wt('Always', end=True) - c), 6, 6), u)
REG = {'all': (.5, .5), 'nurse': (.2, .55)}
def S6(t, T):
    c1, c2, c3 = wt('nurse') - .15, wt('baker') - .15, wt('guitar') - .25
    if t < c1: return ride(kb('regulars', t / c1, 1.0, 1.08), T, .7)
    if t < c2: u = t - c1; return whip(ride(kb('regulars', u / 2, 1.6, 1.7, REG['nurse'], REG['nurse']), T, .7), u)
    if t < c3: u = t - c2; return whip(ride(kb('reg_nora', u / 2, 1.0, 1.1, (.5, .5), (.5, .47)), T, .7), u)
    u = t - c3; return whip(ride(kb('reg_leo', u / 2, 1.0, 1.1, (.5, .5), (.48, .47)), T, .7), u)
def S7(t, T):
    return ride(kb('kai_happy', t / (D + PAD), 1.0, 1.15, (.5, .45), (.45, .38)), T, .7)
def S8(t, T):
    c = wt('back') - .2
    if t < c: return ride(grade(kb('regulars', t / c, 1.15, 1.25, (.4, .5), (.45, .5)), (1.1, .95, .85)), T, .6)
    u = t - c
    return whip(snow(kb('door_exit', u / 2, 1.15, 1.3, (.66, .48), (.7, .46)), T, .4), u)
def S9(t, T):
    img = kb('kai_w', t / (D + PAD), 1.05, 1.35, (.5, .42), (.45, .35))
    return ride(img, T, .5) * (1 - .1 * ease(t / (D + PAD)))
def S10(t, T):
    c = wt('Four') - .1
    if t < c: return snow(kb('ext', t / c, 1.15, 1.0), T, 1.4, speed=200, near=1.5)
    u = t - c
    img = red_pulse(kb('ctr4', u / 2, 1.1, 1.25, CTR, CTR), T, CTR[0], CTR[1], .6)
    return whip(rings(img, u, [.2, .55, .9, 1.25], CTR[0], CTR[1], (255, 70, 40)), u)
def S11(t, T):
    c = wt('counter') - .15
    if t < c: return snow(kb('door_exit', t / c, 1.2, 1.05, (.65, .5), (.6, .5)), T, .6)
    u = t - c
    img = red_pulse(kb('hook', u / 2.2, 1.1, 1.35, CTR, CTR), T, CTR[0], CTR[1], 1.0)
    return whip(shake(img, u - .4, 12, 5), u)
def S12(t, T):
    c = wt('Every') - .1
    if t < c: return ride(kb('aisle_empty', t / c, 1.0, 1.35, (.5, .5), (.5, .48)) * flicker(T, 3, .2), T, .5)
    u = t - c
    return whip(ride(kb('aisle_dim', u / 2, 1.4, 1.55, (.4, .5), (.6, .5)) * flicker(T, 4, .4), T, .5), u)
def S13(t, T):
    c = wt('handprint') - .1; c2 = wt('inside') - .1
    img = kb('backwin', t / (D + PAD), 1.0, 1.25, (.5, .5), (.5, .48))
    img = handprint(img, clamp((t - c) / .6), .5, .52, 1.0 + .25 * ease(t / (D + PAD)))
    return shake(img, t - c2, 10, 5) if t >= c2 else img
def S14(t, T):
    c = wt('pressed') - .1; c2 = wt('bell') - .05
    if t < c: return ride(kb('bell_off', t / c, 1.0, 1.1), T, .5)
    u = t - c
    if t < c2: return whip(kb('button_cu', u / 1.5, 1.0, 1.15), u)
    img = kb('bell_on', (t - c2) / 2, 1.1, 1.25)
    return flash(rings(img, t - c2, [0, .3], .5, .5, (255, 120, 40)), t - c2, 80, 6)
def S15(t, T):
    c = wt('after') - .1
    if t < c: return red_pulse(kb('button_cu', t / c, 1.15, 1.3), T, .5, .5, .8)
    u = t - c
    return whip(shake(kb('kai_s', u / 2, 1.0, 1.15, (.5, .45), (.5, .4)), u, 8, 4), u)
def S16(t, T):
    c = wt('inspector') - .1; c2 = wt('Like') - .1
    if t < c: return snow(kb('ext_far', t / c, 1.15, 1.25), T, 1.2)
    if t < c2: u = t - c; return whip(snow(kb('gate', u / 2.5, 1.0, 1.12, (.5, .5), (.55, .48)), T, 1.2), u)
    u = t - c2; return whip(snow(kb('gate', u / 2, 1.5, 1.65, (.56, .44), (.57, .42)), T, 1.2, near=1.3), u)
def S17(t, T):
    c = wt('face') - .15
    img = kb('gate_cu', t / (D + PAD), 1.0, 1.8, (.5, .4), (.5, .3))
    return snow(shake(img, t - c, 5, 3) if t >= c else img, T, 1.0)
def S18(t, T):
    c = wt('made') - .1
    if t < c: return snow(kb('gate_cu', t / c, 1.1, 1.25, (.55, .55), (.6, .6)), T, .9)
    u = t - c
    return whip(clipboard_card(T, u / 2.5, (u - .3) / 1.2), u)
def S19(t, T):
    c = wt('Still') - .1
    img = kb('gate_cu', t / (D + PAD), 1.8, 2.1, (.5, .3), (.5, .28)) * (.9 + .1 * math.sin(T * 9))
    return snow(shake(img, t - c, 6, 4) if t >= c else img, T, 1.0)
def S20(t, T):
    c = wt('empty') - .15
    if t < c: return ride(kb('kai_w', t / c, 1.2, 1.3, (.48, .38), (.48, .33)), T, .5)
    u = t - c
    return whip(ride(convex(kb('mirror', u / 2.5, 1.0, 1.08)), T, .4), u)
def S21(t, T):
    c = wt('empty') - .1
    img = kb('seat_empty', t / (D + PAD), 1.0, 1.25, (.5, .45), (.45, .4))
    img = ride(img, T, .5)
    return flash(shake(img, t - c, 14, 4), t - c, 40, 5) if t >= c else img
def S22(t, T):
    c = wt('never') - .1
    if t < c: return paper_card(T, t / c)
    u = t - c
    return whip(snow(grade(kb('ext_far', u / 2.5, 1.0, 1.15), (1.15, 1.0, .85)), T, 1.4, speed=200, near=1.4), u)
def S23(t, T):
    c = wt('And') - .1; end = D + PAD - .6
    if t < c: return snow(kb('ext_far', t / c, 1.15, 1.3), T, 1.2)
    if t < end: u = t - c; return whip(ride(kb('kai_n', u / 2, 1.1, 1.2, (.48, .42), (.48, .38)), T, .6), u)
    u = t - end   # loop back into frame 1: the counter reading 1
    return whip(red_pulse(kb('hook', 0, 1.22, 1.22, CTR, CTR), T, CTR[0], CTR[1], .8), u)

# ---------------------------------------------------------------- overlays (mystery: captions at the top; overlays in the lower half)
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'THE EMPTY BUS|COUNTED ONE', 'y': .7}]
    if idx == 1: o += [{'type': 'label', 'text': 'ROUTE 9', 'pos': [.5, .8], 'color': YEL, 'from': wt('Route') - .05}]
    if idx == 2: o += [{'type': 'label', 'text': '2:10 AM', 'pos': [.5, .82], 'color': YEL, 'from': .2, 'to': wt('Twelve') - .2}]
    if idx == 3: o += [{'type': 'label', 'text': '+1 ON', 'pos': [.5, .78], 'color': GREEN, 'from': wt('beeps')}]
    if idx == 4: o += [{'type': 'label', 'text': '-1 OFF', 'pos': [.5, .78], 'color': RED, 'from': wt('down') - .05}]
    if idx == 10: o += [{'type': 'label', 'text': '4 ON', 'pos': [.5, .78], 'color': GREEN, 'from': wt('Four')}]
    if idx == 11: o += [{'type': 'label', 'text': '4 OFF', 'pos': [.5, .78], 'color': RED, 'from': .2, 'to': wt('counter') - .2}]
    if idx == 17: o += [{'type': 'label', 'text': '9 YEARS', 'pos': [.5, .8], 'color': YEL, 'from': .3}]
    if idx == 22: o += [{'type': 'label', 'text': '9 YEARS AGO TONIGHT', 'pos': [.5, .86], 'color': YEL, 'from': .3, 'to': wt('never') - .2}]
    if idx == 23: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'y': .74, 'from': .3, 'to': wt('And') - .1}]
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
