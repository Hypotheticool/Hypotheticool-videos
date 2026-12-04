"""Animate every scene of the mystery Short "Four drivers on the mountain. Five answered." over its Cycles plates (roll_plate.py):
2D camera moves, whip cuts, falling snow, light-bar glare, radio static, a silhouette in the door pane, frost, and 2D cards (roll call, clock).
python3 roll_anim.py <scene> [still_times...]  ->  roll/s<scene>/f_####.png + meta.json. Mystery captions sit at the TOP."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/roll'; CFG = json.load(open(f'{ROOT}/topic.json'))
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
INKB = (30, 35, 80)
def page(c, col0, col1, rot=-3):
    c.save(); c.rotate(rot, W / 2, H / 2)
    c.drawRoundRect(skia.Rect.MakeXYWH(W * .05, H * .14, W * .9, H * .74), 30, 30, E.P(E.C(95, 60, 30)))     # clipboard
    c.drawRect(skia.Rect.MakeXYWH(W * .09, H * .17, W * .82, H * .69), E.P(shader=E.radial(W * .4, H * .4, H * .7, [E.C(*col0), E.C(*col1)])))
    c.drawRoundRect(skia.Rect.MakeXYWH(W * .35, H * .125, W * .3, H * .06), 14, 14, E.P(E.C(175, 175, 180)))
    for k in range(11): c.drawLine(W * .09, H * (.33 + k * .047), W * .91, H * (.33 + k * .047), E.P(E.C(120, 150, 200, 110), 'stroke', 2))
ROWS = ['CAT 1', 'CAT 2  LEO', 'CAT 3', 'CAT 4']
def roll_card(T, ticks=4, five=0.0, circle=0.0):
    """the roll-call clipboard: 4 snowcats ticked, and a fifth row scrawled in red"""
    def f(c):
        c.clear(E.C(16, 11, 8)); page(c, (225, 220, 205), (160, 152, 135))
        text(c, 'ROLL CALL', W / 2, H * .245, 70, INKB, stroke=False); text(c, '10:00 PM', W / 2, H * .295, 44, (150, 40, 30), stroke=False, tf=HAND)
        for k, r in enumerate(ROWS):
            y = H * (.39 + k * .094); text(c, r, W * .14, y, 60, INKB, center=False, stroke=False, tf=HAND)
            if k < ticks:
                a = clamp(ticks - k); p = skia.Path(); x0 = W * .76; p.moveTo(x0, y - 22); p.lineTo(x0 + 28, y + 6); p.lineTo(x0 + 80, y - 58)
                c.drawPath(p, E.P(E.C(30, 120, 50, 255 * a), 'stroke', 12))
        if five > 0:
            y = H * (.39 + 4 * .094); text(c, 'CAT 5 ?', W * .14, y, 66, (200, 25, 20), clamp(five), center=False, stroke=False, tf=HAND)
            if circle > 0:
                r = 150; p = skia.Path(); p.addArc(skia.Rect.MakeXYWH(W * .33 - r, y - 25 - r * .55, 2 * r, r * 1.1), -90, 360 * min(1, circle * 1.6))
                c.drawPath(p, E.P(E.C(220, 30, 20, 230), 'stroke', 10))
        c.restore(); c.drawCircle(W * .3, H * .35, H * .7, E.P(E.C(255, 170, 80, 16), blur=200, add=True))
    return sk(blank(), f)
def static(img, T, k=1.0):
    """radio static: grain + horizontal noise bands"""
    rng = np.random.default_rng(int(T * 240) % 100000)
    n = rng.normal(0, 38 * k, (H // 4, W // 4)).astype(np.float32); n = cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST)
    out = img + n[..., None]
    for _ in range(int(4 * k)):
        y = int(rng.random() * H); h = int(4 + rng.random() * 30); out[y:y + h] = out[y:y + h] * .6 + 60 * k
    return out
def rect_of(name, thr=235):
    """bbox (x0,y0,x1,y1, fractions) of the largest bright region of a plate (the door pane)"""
    im = cv2.resize(cv2.imread(f'{ROOT}/plates/{name}.png'), (W, H)).max(2); m = (im >= thr).astype(np.uint8)
    k, lab, st, cen = cv2.connectedComponentsWithStats(m); i = max(range(1, k), key=lambda i: st[i, cv2.CC_STAT_AREA])
    x, y, w, h = st[i, 0], st[i, 1], st[i, 2], st[i, 3]; return (x / W, y / H, (x + w) / W, (y + h) / H)
def silhouette(img, name, z, c, k=1.0, sway=0.0, knock=0.0):
    """a dark head-and-shoulders shape pressed behind the frosted pane (blurred: we never see a face)"""
    x0, y0, x1, y1 = rect_of(name); cx0, cy0 = c
    def P_(x, y): return ((x - cx0) * z * W + W / 2, (y - cy0) * z * H + H / 2)
    def f(cv):
        cv.save(); a, b = P_(x0, y0); d, e = P_(x1, y1); cv.clipRect(skia.Rect.MakeLTRB(a, b, d, e))
        mx, _ = P_((x0 + x1) / 2 + sway * .01, 0); pw = d - a; ph = e - b
        hy = b + ph * .42; cv.drawOval(skia.Rect.MakeXYWH(mx - pw * .2, hy - ph * .24, pw * .4, ph * .5), E.P(E.C(8, 10, 18, 235 * k), blur=pw * .05))
        cv.drawOval(skia.Rect.MakeXYWH(mx - pw * .55, b + ph * .78, pw * 1.1, ph * .6), E.P(E.C(8, 10, 18, 235 * k), blur=pw * .06))
        if knock > 0: cv.drawCircle(mx + pw * .3, b + ph * .85, pw * .12, E.P(E.C(8, 10, 18, 220 * k * knock), blur=pw * .04))
        cv.restore()
    return sk(img, f)
def kbs(name, u, z0, z1, c0, c1, **kw):
    """push-in that also returns the zoom/centre so 2D additions stay locked to the plate"""
    t = ease(u); z = z0 + (z1 - z0) * t; cx = c0[0] + (c1[0] - c0[0]) * t; cy = c0[1] + (c1[1] - c0[1]) * t
    if z >= 1: cx = min(max(cx, 1 / (2 * z)), 1 - 1 / (2 * z)); cy = min(max(cy, 1 / (2 * z)), 1 - 1 / (2 * z))
    return kb(name, u, z0, z1, c0, c1), z, (cx, cy)
FR = None
def frost(img, k=1.0):
    """looking out through a frosted window: icy edges + a dark mullion cross"""
    global FR
    if FR is None:
        rng = np.random.default_rng(9); n = cv2.GaussianBlur(rng.random((H // 6, W // 6)).astype(np.float32), (0, 0), 2)
        n = cv2.resize(n, (W, H)); r = np.clip((((XX / W - .5) * 1.9) ** 2 + ((YY / H - .5) * 1.5) ** 2) ** .5, 0, 1.5)
        FR = np.clip((r - .55) * 2.2 + (n - .5) * 1.4, 0, 1)[..., None]
    out = img * (1 - .8 * FR * k) + np.float32([250, 238, 215]) * .8 * FR * k
    out[:, int(W * .49):int(W * .51)] *= .15; out[int(H * .40):int(H * .415)] *= .15
    return out
def knock_shake(img, t, times, amp=16):
    for t0 in times:
        if 0 <= t - t0 < .25: img = shift(img, amp * math.exp(-(t - t0) * 18) * math.sin((t - t0) * 90), 0)
    return img

# ---------------------------------------------------------------- scenes (line by line)
LED = (.86, .5)
def HOOK(t, T):   # extreme close-up: the caller-ID display reads UNIT 5, TX LED blazing, static, push-in with shake
    img = shake(kb('hook', t / 2.6, 1.15, 1.45, (.45, .5), (.42, .5)), t + .02, 14, 1.5)
    img = static(img, T, .12) * np.float32([.85, .97, 1.12])
    return glow_at(img, .5, .5, 420, (255, 150, 40), .25 + .1 * math.sin(T * 13)) * (.55 + .45 * VIGM)
def S0(t, T):
    c = wt('Five') - .1
    if t < c: return HOOK(t, T)
    u = t - c; return whip(shake(kb(None, u / 1.5, 1.05, 1.25, (.5, .5), (.4, .72), im=roll_card(T, 4, 1.0, u)), u, 10, 4), u)
def S1(t, T):
    c1 = wt('ski') - .1; c2 = wt('ten') - .1
    if t < c1: return snow(kb('ext_wide', t / c1, 1.05, 1.3, (.5, .55), (.48, .5)), T, 1.0)
    if t < c2: u = t - c1; return whip(kb('desk_wide', u / (c2 - c1), 1.0, 1.2, (.5, .55), (.52, .52)), u)
    u = t - c2; return whip(clock_card(T, 10, 0, u / 1.5), u)
def S2(t, T):
    cs = [wt(w) for w in ('One', 'Two', 'Three', 'Four')]; c = wt('Six') - .1
    if t < c:
        n = sum(1 for x in cs if t >= x)
        return kb(None, t / c, 1.0, 1.12, (.5, .5), (.5, .48), im=roll_card(T, n))
    u = t - c; return whip(snow(kbg('slope_cats', u / 2, 1.3, 1.55, (.5, .4), (.5, .38), T, 1.0), T, .8), u)
def S3(t, T):
    c = wt('Then') - .1
    if t < c: return wave(static(kb('radio', t / c, 1.0, 1.25, (.5, .55), (.45, .54)), T, .9), T, .6 + .4 * math.sin(T * 9), .82)
    u = t - c; return whip(kb('kai_w', u / 1.5, 1.15, 1.35, (.5, .5), (.5, .45)), u)
def S4(t, T):
    img = shake(kb('hook', t / D, 1.5, 1.9, (.43, .5), (.4, .5)), t, 22, 2.5)
    img = flash(static(img, T, .3), t, 90, 6)
    return wave(img, T, 1.0, .78)
def S5(t, T):
    c = wt('five') - .1
    if t < c: return snow(kbg('slope_cats', t / c, 1.4, 1.6, (.5, .4), (.5, .4), T, 1.0), T, .8)
    u = t - c; return whip(kb('kai_s', u / 1.2, 1.25, 1.45, (.5, .5), (.5, .45)), u)
def S6(t, T):
    c = wt('knocked'); ks = [c, c + .45, c + .9, c + 1.6]
    img = kb('door', t / (D + PAD), 1.0, 1.3, (.5, .5), (.5, .42)); img = knock_shake(img, t, ks)
    return whip(img, t)
def S7(t, T):
    c = wt('Let') - .1
    if t < c:
        img, z, cc = kbs('door', t / c, 1.4, 2.0, (.5, .42), (.5, .36)); img = silhouette(img, 'door', z, cc, 1.0, math.sin(T * 2))
        return knock_shake(img, t, [.3, .7, 1.1, c - .3], 12)
    u = t - c; return whip(kb('kai_s', u / 1.5, 1.3, 1.5, (.5, .5), (.5, .46)), u)
def S8(t, T):
    c = wt('Two') - .1
    if t < c: return kb('radio', t / c, 1.2, 1.45, (.5, .55), (.55, .53))
    u = t - c; return whip(kb('kai_w', u / 1.5, 1.2, 1.4, (.5, .5), (.5, .46)), u)
def S9(t, T):
    c = wt('Why') - .1
    if t < c: return wave(snow(kbg('cat_ridge', t / c, 1.0, 1.25, (.5, .55), (.52, .55), T, .8), T, 1.2, 300, 1.2), T, .5, .84)
    u = t - c; img, z, cc = kbs('door', u / 1.2, 1.9, 2.1, (.5, .36), (.5, .35)); return whip(silhouette(img, 'door', z, cc, 1.0, 0), u)
def S10(t, T):
    c1 = wt('frost') - .1; c2 = wt('No', nth=1) - .1
    if t < c1:
        img, z, cc = kbs('door', t / c1, 2.1, 2.2, (.5, .35), (.5, .35)); return silhouette(img, 'door', z, cc, clamp(1 - t / .7))
    if t < c2: u = t - c1; return whip(frost(snow(kb('lift_fig', u / (c2 - c1), 1.0, 1.35, (.5, .5), (.47, .52)), T * .5, .7)), u)
    u = t - c2; return whip(frost(snow(kb('lift_fig', u / 2, 1.8, 2.3, (.47, .53), (.46, .54)), T * .5, .7)), u)
def S11(t, T):
    c = wt('Leo') - .1
    if t < c: return kb('dawn_cats', t / c, 1.0, 1.2, (.5, .55), (.55, .55))
    u = t - c; return whip(kb('leo_s', u / 1.5, 1.2, 1.35, (.5, .55), (.5, .5)), u)
def S12(t, T):
    c1 = wt('Begging') - .1; c2 = wt('let') - .1
    if t < c1: return kb('leo_s', t / c1, 1.35, 1.55, (.5, .5), (.5, .48))
    if t < c2: u = t - c1; return whip(led_pulse(static(kb('radio', u / (c2 - c1), 1.2, 1.4, (.5, .55), (.5, .53)), T, .4), T, .63, .5, .7), u)
    u = t - c2; img, z, cc = kbs('door', u / 2.5, 1.7, 2.1, (.5, .4), (.5, .36)); return whip(silhouette(img, 'door', z, cc, 1.0, math.sin(T * 2)), u)
def S13(t, T):
    c = wt('radio') - .1
    if t < c: return kb('kai_s', t / c, 1.3, 1.55, (.5, .5), (.5, .45))
    u = t - c; return whip(kb('radio', u / 1.5, 1.0, 1.15, (.5, .55), (.5, .54)) * .85, u)
def S14(t, T):
    c = wt('call') - .1; end = D + PAD - .5
    if t < c: return whip(clock_card(T, 10, 0, t / c), t)
    if t < end: u = t - c; return whip(kb('desk_wide', u / (end - c), 1.1, 1.35, (.52, .52), (.47, .55)), u)
    u = t - end; return whip(HOOK(u, T), u)   # loop: lands on the hook frame (UNIT 5)

def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': '4 DRIVERS.|5 ANSWERED.', 'y': .72}]
    if idx == 1: o += [{'type': 'label', 'text': '10:00 PM', 'pos': [.5, .84], 'color': YEL, 'from': wt('ten') - .05}]
    if idx == 5: o += [{'type': 'label', 'text': 'ONLY 4 SNOWCATS', 'pos': [.5, .84], 'color': YEL, 'from': .1, 'to': wt('five') - .15}]
    if idx == 11: o += [{'type': 'label', 'text': '6:00 AM', 'pos': [.5, .84], 'color': YEL, 'from': .1, 'to': wt('Leo') - .15}]
    if idx == 14: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'y': .82, 'from': .3, 'to': D + PAD - .7}]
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
