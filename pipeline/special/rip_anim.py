"""Animate every scene of the Pick-a-scenario "a rip current is pulling you out: what do you do?" over its Cycles plates (rip_plate.py):
2D camera moves, water bob, current streaks, sun glints, animated current arrows on the aerial plate, and the stat cards.
python3 rip_anim.py <scene> [frames...]  ->  rip/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/rip'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda t: min(max(t, 0), 1)
GOLD = (255, 205, 70); WHITE = (255, 255, 255); RED = (240, 70, 60); GREEN = (110, 235, 140); TEAL = (110, 200, 210)
rng = np.random.default_rng(5); PR = rng.random((400, 4))

# ---------------- plates and sprites (BGR float)
PL = {}
def plate(name):
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR).astype(np.float32)
        PL[name] = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    return PL[name]
SP = {}
def sprite_img(name):
    if name not in SP:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_UNCHANGED).astype(np.float32)
        ys, xs = np.where(im[..., 3] > 6); im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        SP[name] = (im[..., :3], im[..., 3:] / 255)
    return SP[name]
PT = {}
def pts(name):
    if name not in PT:
        d = {}; p = f'{ROOT}/plates/{name}.txt'
        if os.path.exists(p):
            for ln in open(p): k, x, y = ln.split(); d[k] = (float(x), float(y))
        PT[name] = d
    return PT[name]

def jitter(T, amp):
    if amp <= 0: return 0.0, 0.0, 0.0
    dx = amp * (math.sin(T * 37) + .6 * math.sin(T * 61 + 1) + .3 * math.sin(T * 97 + 2))
    dy = amp * (math.sin(T * 43 + 2) + .5 * math.sin(T * 71) + .3 * math.sin(T * 89 + 4)) * .7
    return dx, dy, amp * .0009 * math.sin(T * 29 + 1)
def kb(img, u, z0, z1, c0=(.5, .5), c1=(.5, .5), T=0.0, shake=0.0):
    """Ken Burns push + earthquake shake (two sub-frames averaged = motion blur)"""
    t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    if shake > 0: z = max(z, 1.0) + shake / 400
    outs = []
    for dt in ((0.0, .02) if shake > 0 else (0.0,)):
        dx, dy, rot = jitter(T + dt, shake)
        c, s = math.cos(rot) * z, math.sin(rot) * z
        M = np.float32([[c, -s, W / 2 - c * cx + s * cy + dx], [s, c, H / 2 - s * cx - c * cy + dy]])
        outs.append(cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT))
        view = M
    return (sum(outs) / len(outs)), view
def to_screen(p, M): x, y = p[0] * W, p[1] * H; return (M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2])

def paste(img, name, cx, cy, h, ang=0.0, a=1.0, tint=None):
    """composite an RGBA sprite centered at (cx, cy), h px tall, rotated by ang degrees"""
    if a <= 0: return img
    rgb, al = sprite_img(name); s = h / rgb.shape[0]
    hh, ww = rgb.shape[:2]; diag = int(math.hypot(hh, ww) * s) + 4
    M = cv2.getRotationMatrix2D((ww / 2, hh / 2), ang, s); M[0, 2] += diag / 2 - ww / 2; M[1, 2] += diag / 2 - hh / 2
    r = cv2.warpAffine(rgb, M, (diag, diag)); m = cv2.warpAffine(al, M, (diag, diag))[..., None] * a
    if tint is not None: r = r * np.float32(tint)
    x0, y0 = int(cx - diag / 2), int(cy - diag / 2); x1, y1 = x0 + diag, y0 + diag
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if X1 <= X0 or Y1 <= Y0: return img
    sub = img[Y0:Y1, X0:X1]; rr = r[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; mm = m[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    img[Y0:Y1, X0:X1] = sub * (1 - mm) + rr * mm; return img

def dust(img, T, k=1.0, n=160):
    """plaster dust and specks falling from the ceiling while it shakes"""
    lay = np.zeros_like(img)
    for x, y, s, b in PR[:n]:
        py = (y * (H + 200) + T * (180 + 420 * s)) % (H + 200) - 100; px = x * W + 14 * math.sin(T * 3 + b * 9)
        v = (60 + 140 * b) * k; cv2.circle(lay, (int(px), int(py)), 1 + int(s * 3), (v * .85, v * .9, v), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.2)
def haze(img, k):
    return img * (1 - .18 * k) + np.float32((70, 80, 88)) * .18 * k
def falling(img, T, items, M=None):
    """items: (sprite, x, y (0-1 plate coords), h px, t0, vx px/s, spin deg/s, tint); gravity on screen"""
    for sp, x, y, h, t0, vx, spin, tint in items:
        t = T - t0
        if t < 0: continue
        sx, sy = to_screen((x, y), M) if M is not None else (x * W, y * H)
        img = paste(img, sp, sx + vx * t, sy + 2600 * t * t * .5, h, spin * t, 1.0, tint)
    return img

# ---------------- skia helpers
def sk_begin(img):
    bgra = np.dstack([np.clip(img, 0, 255).astype(np.uint8), np.full((H, W), 255, np.uint8)])
    surf = skia.Surface(W, H); c = surf.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0); return surf, c
def sk_end(surf): return surf.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def P(col, a=255, style='fill', w=0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(int(col[0]), int(col[1]), int(col[2]), int(max(0, min(255, a)))))
    if style == 'stroke': p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def text(c, s, x, y, size, col=WHITE, a=255, align='c'):
    f = skia.Font(E.TF, size); w = f.measureText(s); x0 = x - w / 2 if align == 'c' else (x - w if align == 'r' else x)
    c.drawString(s, x0, y, f, P((0, 0, 0), a * .85, 'stroke', size * .14)); c.drawString(s, x0, y, f, P(col, a))
def panel(c, x, y, w, h, a=215):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 34, 34), P((14, 20, 30), a))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 34, 34), P((120, 150, 180), 120, 'stroke', 3))

# ---------------- rip-specific helpers
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .5 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
_PL0 = plate
def plate(name):   # graded: teal shadows, warm highlights, vignette (one palette for the whole video)
    key = name + '#g'
    if key not in PL:
        im = _PL0(name).copy(); lum = im.mean(2, keepdims=True) / 255
        im = im * .9 + (1 - lum) * np.float32([24, 12, 0]) * .9 - 3
        PL[key] = np.clip(im * (.94 + .1 * lum) * VIGM, 0, 255)
    return PL[key]

def wt(word, line=None, end=False):
    """line-relative time (s) when `word` is spoken (shot times in shots() are line-relative too)"""
    i = idx if line is None else line; ln = E.shown(CFG['lines'][i]); words = ln.split()
    clip = CFG['durs'][i] - E.lead(i) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return E.lead(i) + tt[k][1 if end else 0]
    raise KeyError(word)

MOT = np.random.default_rng(7).random((140, 4))
def motes(img, T, k=.8):
    """warm dust specks drifting through the low sun (there is always motion on screen)"""
    lay = np.zeros_like(img)
    for x, y, s, b in MOT:
        px = int((x * W + math.sin(T * .5 + y * 9) * 40 + T * 12) % W); py = int((y * H - T * 16 * (.3 + s)) % H)
        v = (.25 + .5 * b) * k * 255; cv2.circle(lay, (px, py), 1 + int(s * s * 4), (v * .55, v * .78, v), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.4)
def kicked(img, T, x, y, k=1.0, n=50, seed=3):
    """dirt and leaves kicked up behind running paws, around screen point (x, y) in 0-1"""
    r = np.random.default_rng(seed).random((n, 4)); lay = np.zeros_like(img)
    for a, b, s, ph in r:
        age = (T * 1.6 + ph) % 1.0; px = x * W + (a - .5) * 380 + (a - .5) * 300 * age; py = y * H - 260 * age * (.5 + b) + 600 * age * age
        al = (1 - age) * k; rad = 3 + int(s * 9); col = (40, 70, 110) if s > .5 else (60, 95, 130)
        cv2.circle(lay, (int(px), int(py)), rad, tuple(c * al for c in col), -1, cv2.LINE_AA)
    return img * (1 - .0) + cv2.GaussianBlur(lay, (0, 0), 1.0)
def speed(img, T, k=1.0, horiz=True):
    """thin motion streaks for the speed beat"""
    surf, c = sk_begin(img); r = np.random.default_rng(11).random((14, 3))
    for a, b, s in r:
        y = a * H; x = ((b * W * 1.6 - T * 2600 * (.6 + s)) % (W * 1.6)) - W * .3
        c.drawLine(x, y, x + 240 + 300 * s, y, P((255, 225, 190), 45 * k * (.5 + s), 'stroke', 4 + 6 * s, blur=3))
    return sk_end(surf)
def footfall(T, amp=10, rate=2.6):
    """vertical jolt on every heavy footfall of the charge"""
    ph = (T * rate) % 1.0; return amp * math.exp(-ph * 9)
def shot(name, T, u, z0=1.0, z1=1.08, c0=(.5, .5), c1=(.5, .5), sh=0.0, mk=.8, mul=1.0):
    img, M = kb(plate(name), u, z0, z1, c0, c1, T, sh)
    return motes(img * mul, T, mk), M
def whip(img, t, dur=.14):
    if t >= dur or t < 0: return img
    k = int(80 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((1, k), np.float32); ker[...] = 1 / k; return cv2.filter2D(img, -1, ker)
def shiftv(img, dy): return cv2.warpAffine(img, np.float32([[1, 0, 0], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def ptxt(name, key, default):
    return pts(name).get(key, default)

# ======================================================================= rip-current specific
SKY = (200, 212, 228)
def glints(img, T, k=1.0, y0=.45, y1=1.0, n=90, seed=21):
    """sun glints twinkling on the water (always some motion)"""
    r = np.random.default_rng(seed).random((n, 4)); lay = np.zeros_like(img)
    for a, b, s, ph in r:
        x = a * W + 30 * math.sin(T * .7 + b * 6); y = (y0 + (y1 - y0) * b) * H
        tw = max(0.0, math.sin(T * (3 + 4 * s) + ph * 6.28)) ** 6 * k
        if tw < .02: continue
        v = 255 * tw; cv2.circle(lay, (int(x), int(y)), 1 + int(s * 3), (v * .8, v * .92, v), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.6) * 1.4
def streaks(img, T, k=1.0, dirx=0.0, diry=1.0, y0=.5, y1=1.0, n=26, seed=9, speed=420):
    """faint flow lines sliding over the water in the current's direction"""
    surf, c = sk_begin(img); r = np.random.default_rng(seed).random((n, 3))
    for a, b, s in r:
        L_ = 70 + 140 * s; ph = (T * speed * (.6 + .6 * s) / 900 + b) % 1.0
        x = a * W + dirx * (ph - .5) * 900; y = (y0 + (y1 - y0) * ((b + diry * ph * .5) % 1.0)) * H
        al = 60 * k * math.sin(math.pi * ph)
        c.drawLine(x, y, x + dirx * L_, y + diry * L_ * .35, P((225, 240, 245), al, 'stroke', 3 + 3 * s, blur=2))
    return sk_end(surf)
def bob(img, T, amp=7, rate=.9):
    """gentle rise and fall of the swell (a slight roll too)"""
    dy = amp * math.sin(T * 2 * math.pi * rate); rot = .006 * math.sin(T * 2 * math.pi * rate * .7 + 1)
    M = cv2.getRotationMatrix2D((W / 2, H / 2), math.degrees(rot), 1.0); M[1, 2] += dy
    return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
def wshot(name, T, u, z0=1.0, z1=1.08, c0=(.5, .5), c1=(.5, .5), b=7, g=1.0, st=0.0, stdir=(0, 1)):
    """water shot: push + bob + glints (+ flow streaks)"""
    img, M = kb(plate(name), u, z0, z1, c0, c1, T, 0)
    img = glints(bob(img, T, b), T, g)
    if st: img = streaks(img, T, st, stdir[0], stdir[1])
    return img

# ---- aerial: world (x, y) on the beach -> screen (affine fit from projected points)
def _aff():
    p = pts('aerial'); world = {'gap': (0, 18), 'shore': (0, 2), 'leo': (0, 21), 'p0': (-12, 18), 'p1': (12, 18), 'p2': (-8, 8), 'p3': (8, 8), 'p4': (0, 30), 'p5': (-4, 26), 'p6': (4, 26)}
    A = []; B = []
    for k, (wx, wy) in world.items():
        if k in p: A.append([wx, wy, 1]); B.append(p[k])
    if len(A) < 3: return np.float32([[.04, 0, .5], [0, -.025, .8]])
    sol, *_ = np.linalg.lstsq(np.float32(A), np.float32(B), rcond=None); return sol.T
AFF = None
def w2s(wx, wy, M=None):
    global AFF
    if AFF is None: AFF = _aff()
    u, v = AFF @ np.float32([wx, wy, 1]); return to_screen((u, v), M) if M is not None else (u * W, v * H)
def path_draw(c, pts_s, u, col, width=14, dash=(40, 24), T=0.0, head=True, a=240):
    if len(pts_s) < 2 or u <= 0: return
    pth = skia.Path(); pth.moveTo(*pts_s[0])
    for k in range(1, len(pts_s) - 1):
        mx, my = (pts_s[k][0] + pts_s[k + 1][0]) / 2, (pts_s[k][1] + pts_s[k + 1][1]) / 2; pth.quadTo(pts_s[k][0], pts_s[k][1], mx, my)
    pth.lineTo(*pts_s[-1])
    meas = skia.PathMeasure(pth, False); Ltot = meas.getLength(); L_ = Ltot * clamp(u); seg = skia.Path(); meas.getSegment(0, L_, seg, True)
    sh = P((0, 0, 0), a * .5, 'stroke', width + 8, blur=4); c.drawPath(seg, sh)
    p_ = P(col, a, 'stroke', width)
    if dash: p_.setPathEffect(skia.DashPathEffect.Make(list(dash), -T * 140))
    c.drawPath(seg, p_)
    if head and L_ > 30:
        try: pt_ = meas.getPosTan(max(1, L_ - 1)); pos, tan = pt_[-2], pt_[-1]
        except Exception: return
        ang = math.atan2(tan.y(), tan.x()); x, y = pos.x(), pos.y(); s = width * 2.6
        hd = skia.Path(); hd.moveTo(x + s * math.cos(ang), y + s * math.sin(ang))
        hd.lineTo(x + s * .85 * math.cos(ang + 2.5), y + s * .85 * math.sin(ang + 2.5)); hd.lineTo(x + s * .85 * math.cos(ang - 2.5), y + s * .85 * math.sin(ang - 2.5)); hd.close()
        c.drawPath(hd, P(col, a))
def pos_on(pts_s, u):
    pth = skia.Path(); pth.moveTo(*pts_s[0])
    for k in range(1, len(pts_s) - 1):
        mx, my = (pts_s[k][0] + pts_s[k + 1][0]) / 2, (pts_s[k][1] + pts_s[k + 1][1]) / 2; pth.quadTo(pts_s[k][0], pts_s[k][1], mx, my)
    pth.lineTo(*pts_s[-1]); meas = skia.PathMeasure(pth, False)
    try: pt_ = meas.getPosTan(max(1, meas.getLength() * clamp(u))); return pt_[-2].x(), pt_[-2].y()
    except Exception: return pts_s[0]
FEED_L = [(-11, 5.5), (-6, 7), (-2.5, 10), (0, 14)]; FEED_R = [(11, 5.5), (6, 7), (2.5, 10), (0, 14)]
OUTP = [(0, 11), (0, 17), (0, 23), (.3, 29)]
GYRE_R = [(.3, 12), (0, 19), (1.2, 25.5), (5, 27.5), (8.5, 23), (8.3, 16), (6, 11.5), (3, 10), (.6, 12.5)]
GYRE_L = [(-x, y) for x, y in GYRE_R]
ESCAPE = [(0, 21), (3, 21.3), (6.5, 21), (8.5, 17), (9.3, 11), (9.6, 4)]
FLOATP = [(0, 21), (1.2, 25.5), (5, 27.5), (8.5, 23), (8.3, 17)]
def aerial(T, u, z0=1.0, z1=1.06, c0=(.5, .5), c1=(.5, .5), flow=0.0, gyre=0.0, esc=0.0, flt=-1.0, ring=True, hi_gap=0.0):
    img, M = kb(plate('aerial'), u, z0, z1, c0, c1, T, 0)
    img = glints(img, T, .6, 0, .6)
    surf, c = sk_begin(img)
    S = lambda pts_: [w2s(x, y, M) for x, y in pts_]
    if hi_gap > 0:
        gx, gy = w2s(0, 18, M); E.glow(c, gx, gy, 260, (255, 210, 120), .5 * hi_gap)
    if flow > 0:
        for f_ in (FEED_L, FEED_R): path_draw(c, S(f_), flow * 1.4, (255, 120, 90), 12, (34, 20), T)
        path_draw(c, S(OUTP), flow * 1.2 - .25, (255, 90, 70), 20, (44, 22), T)
    if gyre > 0:
        for g_ in (GYRE_R, GYRE_L): path_draw(c, S(g_), gyre, (255, 205, 70), 13, (36, 22), T)
    if esc > 0: path_draw(c, S(ESCAPE), esc, (110, 235, 140), 16, None, T)
    lx, ly = w2s(0, 21, M)
    if flt >= 0: lx, ly = pos_on(S(FLOATP), flt); path_draw(c, S(FLOATP), flt, (110, 235, 140), 10, (20, 16), T, head=False)
    if esc > 0: lx, ly = pos_on(S(ESCAPE), esc)
    if ring:
        rr = 34 + 6 * math.sin(T * 6); c.drawCircle(lx, ly, rr, P((255, 222, 40), 230, 'stroke', 6)); c.drawCircle(lx, ly, 9, P((255, 222, 40), 255))
        text(c, 'YOU', lx, ly - 52, 44, (255, 222, 40))
    return sk_end(surf)

def card_bg(T, u, base='aerial', s=14, dark=.32):
    img, _ = kb(plate(base), u, 1.2, 1.26); return glints(cv2.GaussianBlur(img, (0, 0), s) * dark, T, .3)

def speedcard(T, u, oly=0.0):
    """max rip speed 8 ft/s vs typical 1-2 ft/s vs an Olympic swimmer"""
    surf, c = sk_begin(card_bg(T, u, 'hook'))
    text(c, 'HOW FAST IT FLOWS', 540, 560, 56, SKY)
    rows = (('RIP CURRENT (MAX)', 1.0, (255, 90, 70), '8 FT/S', eout(clamp(u * 2.5))),
            ('TYPICAL RIP', .19, (255, 175, 120), '1-2 FT/S', eout(clamp(u * 2.5 - .4))),
            ('OLYMPIC SWIMMER', .93, (140, 200, 255), 'SLOWER', eout(clamp(oly))))
    for k, (lab, v, col, val, a_) in enumerate(rows):
        if a_ <= 0: continue
        y = 680 + k * 230; text(c, lab, 140, y, 52, col, 255 * a_, 'l')
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(140, y + 30, 800, 96), 24, 24), P((40, 48, 62), 220 * a_))
        w = 800 * v * a_
        if w > 30: c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(140, y + 30, w, 96), 24, 24), P(col, 255 * a_))
        if w > 320: text(c, val, 140 + w - 24, y + 98, 54, (15, 20, 28), 255 * a_, 'r')
        else: text(c, val, 140 + w + 24, y + 98, 54, col, 255 * a_, 'l')
    return sk_end(surf)

def people(T, u, show=1.0):
    """about 100 people a year (US)"""
    surf, c = sk_begin(card_bg(T, u, 'beach', dark=.28))
    shown = int(100 * clamp(show))
    for k in range(shown):
        col_, row = k % 10, k // 10; x = 180 + col_ * 80; y = 520 + row * 82
        c.drawCircle(x, y, 15, P((255, 110, 95))); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 20, y + 18, 40, 34), 12, 12), P((255, 110, 95)))
    text(c, f'{shown} PEOPLE', 540, 1420, 70, WHITE)
    text(c, 'EVERY YEAR · U.S. ESTIMATE', 540, 1500, 46, SKY, 255 * clamp(show * 2 - 1))
    return sk_end(surf)

def ring_card(T, u, frac):
    """rips cause over 80% of lifeguard rescues on US surf beaches"""
    surf, c = sk_begin(card_bg(T, u, 'tower'))
    text(c, 'LIFEGUARD RESCUES · U.S. SURF BEACHES', 540, 600, 42, SKY)
    cx, cy, R = 540, 900, 210
    c.drawCircle(cx, cy, R, P((60, 70, 90), 255, 'stroke', 50))
    c.drawArc(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), -90, 360 * .82 * frac, False, P((255, 90, 70), 255, 'stroke', 50))
    text(c, f'{round(82 * frac)}%', cx, cy + 50, 150, WHITE)
    text(c, 'CAUSED BY RIP CURRENTS', 540, 1420, 54, (255, 120, 100), 255 * clamp(frac * 2 - 1))
    return sk_end(surf)

def under_card(T, u, k=1.0):
    """side view: rips pull you OUT along the surface, not under"""
    surf, c = sk_begin(card_bg(T, u, 'float', dark=.3))
    wy = 860
    c.drawRect(skia.Rect.MakeXYWH(0, wy, W, 700), P((10, 60, 80), 200))
    pth = skia.Path(); pth.moveTo(0, wy)
    for x in range(0, W + 20, 20): pth.lineTo(x, wy + 10 * math.sin(x / 60 + T * 3))
    c.drawPath(pth, P((180, 230, 240), 220, 'stroke', 6))
    text(c, 'BEACH', 120, wy - 40, 40, SKY, 255, 'l'); text(c, 'SEA', 960, wy - 40, 40, SKY, 255, 'r')
    sand = skia.Path(); sand.moveTo(0, wy - 60); sand.lineTo(240, wy + 40); sand.lineTo(0, wy + 40); sand.close(); c.drawPath(sand, P((200, 160, 110), 255))
    hx = 420 + 60 * eout(clamp(u * 1.5)); c.drawCircle(hx, wy - 26, 34, P((235, 235, 240))); text(c, 'YOU', hx, wy - 80, 40, (255, 222, 40))
    a1 = clamp(u * 3)
    if a1 > 0:   # the crossed-out "under" arrow
        c.drawLine(hx, wy + 30, hx, wy + 300 * a1, P((255, 90, 70), 230, 'stroke', 16))
        if a1 > .9:
            for s_ in (-1, 1): c.drawLine(hx - 70, wy + 150 - 70 * s_, hx + 70, wy + 150 + 70 * s_, P((255, 90, 70), 255, 'stroke', 18))
    a2 = clamp((T - wt('out.') + .1) * 2.5)
    if a2 > 0:
        seg = [(hx + 60, wy - 26), (hx + 60 + 420 * eout(a2), wy - 26)]
        path_draw(c, seg, 1.0, (110, 235, 140), 22, None, T)
        text(c, 'OUT', 800, wy - 110, 70, (110, 235, 140), 255 * a2)
    return sk_end(surf)

def coin(T, u, base_img):
    """a flipping coin: 50/50"""
    surf, c = sk_begin(cv2.GaussianBlur(base_img, (0, 0), 10) * .45)
    cx, cy = 540, 880 - 260 * math.sin(math.pi * clamp(T / 1.6))
    sq = abs(math.cos(T * 9)) if T < 1.6 else 1.0
    c.drawOval(skia.Rect.MakeXYWH(cx - 170, cy - 170 * max(sq, .06), 340, 340 * max(sq, .06)), P((255, 205, 70)))
    c.drawOval(skia.Rect.MakeXYWH(cx - 170, cy - 170 * max(sq, .06), 340, 340 * max(sq, .06)), P((180, 130, 30), 255, 'stroke', 10))
    if sq > .5: text(c, '50/50', cx, cy + 32 * sq, 96, (120, 80, 10), 255 * sq)
    text(c, 'COIN FLIP', 540, 1300, 70, WHITE, 255 * clamp((T - .3) * 3))
    return sk_end(surf)

def grid(T, u, hi=None, dim=0.0, marks=None):
    tiles = [('swim', (.5, .5), 1.2), ('side', (.5, .45), 1.2), ('float', (.5, .45), 1.25), ('wave', (.55, .45), 1.15)]
    out = np.zeros((H, W, 3), np.float32); tw, th = W // 2, H // 2
    for k, (nm, cc, z) in enumerate(tiles):
        im, _ = kb(plate(nm), u, z, z * 1.06, cc, cc, T + k, 0)
        tile = cv2.resize(bob(im, T + k, 5), (tw, th), interpolation=cv2.INTER_AREA)
        if hi is not None and k != hi: tile = tile * .35
        elif dim: tile = tile * (1 - dim)
        out[(k // 2) * th:(k // 2) * th + th, (k % 2) * tw:(k % 2) * tw + tw] = tile
    surf, c = sk_begin(glints(out, T, .5))
    for k in range(4):
        x, y = (k % 2) * tw, (k // 2) * th
        c.drawRect(skia.Rect.MakeXYWH(x + 3, y + 3, tw - 6, th - 6), P(GOLD if k == hi else (20, 25, 35), 255, 'stroke', 10 if k == hi else 6))
        c.drawCircle(x + 70, y + th - 80, 46, P((14, 20, 30), 230)); text(c, str(k + 1), x + 70, y + th - 58, 64, GOLD if k == hi else WHITE)
        m = (marks or {}).get(k)
        if m:
            cx, cy = x + tw / 2, y + th / 2 + 40
            if m == 'x':
                for s_ in (-1, 1): c.drawLine(cx - 130, cy - 130 * s_, cx + 130, cy + 130 * s_, P(RED, 240, 'stroke', 34))
            elif m == 'check':
                pth = skia.Path(); pth.moveTo(cx - 140, cy); pth.lineTo(cx - 40, cy + 110); pth.lineTo(cx + 150, cy - 130)
                p_ = P(GREEN, 250, 'stroke', 38); p_.setStrokeJoin(skia.Paint.kRound_Join); c.drawPath(pth, p_)
            else: text(c, '?', cx, cy + 80, 260, GOLD)
    return sk_end(surf)

def steps(img, items, times, T, y0=700):
    surf, c = sk_begin(img)
    for k, (s, t0) in enumerate(zip(items, times)):
        a = clamp((T - t0) * 5); y = y0 + k * 120
        if a <= 0: continue
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(110, y - 74, 860, 100), 26, 26), P((14, 20, 30), 215 * a))
        c.drawCircle(175, y - 24, 30, P(GREEN, 255 * a)); text(c, str(k + 1), 175, y - 6, 44, (15, 20, 28), 255 * a)
        text(c, s, 580, y, 52, GOLD, 255 * a)
    return sk_end(surf)

def hook(T, u, z0=1.35, z1=1.55):   # pulled away from shore: push-in on Leo's face, streaks flowing toward camera (seaward)
    img, M = kb(plate('hook'), u, z0, z1, (.6, .63), (.6, .61), T, 0)
    return streaks(glints(bob(img, T, 9, 1.1), T, 1.0, .55), T, 1.2, 0, 1, .62, 1.0, speed=520)

def shots():
    I = lambda n: wt(n) - .12
    return {
     0: lambda: [(0, lambda T, u: hook(T, u)), (1.25, lambda T, u: wshot('tired', T, u, 1.0, 1.1, (.5, .6), (.5, .58), 6))],
     1: lambda: [(0, lambda T, u: aerial(T, u, 1.15, 1.25, (.5, .45), (.5, .42), flow=clamp(T / 1.2))), (I('swim'), lambda T, u: grid(T, u, hi=0)),
         (I('sideways,'), lambda T, u: grid(T, u, hi=1)), (I('float,'), lambda T, u: grid(T, u, hi=2)), (I('wave'), lambda T, u: grid(T, u, hi=3))],
     2: lambda: [(0, lambda T, u: grid(T, u, dim=.45))],
     3: lambda: [(0, lambda T, u: aerial(T, u, 1.0, 1.1, (.5, .45), (.5, .4), flow=clamp(T / 1.4), ring=False, hi_gap=1)), (I('eight'), lambda T, u: speedcard(T, u))],
     4: lambda: [(0, lambda T, u: speedcard(T, .6 + u * .4, clamp((T - wt('Olympic') + .1) / .8))), (I('sprint.'), lambda T, u: hook(T, u, 1.15, 1.3))],
     5: lambda: [(0, lambda T, u: wshot('tired', T, u, 1.1, 1.2, (.5, .6), (.5, .58), 6)), (I('kill'), lambda T, u: people(T, u, clamp((T) / 1.8)))],
     6: lambda: [(0, lambda T, u: grid(T, u, hi=0)), (I('swim'), lambda T, u: wshot('swim', T, u, 1.0, 1.1, (.5, .5), (.48, .5), 8, st=.8, stdir=(0, 1))),
         (I('everyone'), lambda T, u: wshot('swim', T, u, 1.35, 1.45, (.46, .55), (.46, .53), 8, st=.8))],
     7: lambda: [(0, lambda T, u: aerial(T, u, 1.6, 1.7, (.5, .42), (.5, .4), flow=1.0, esc=0, ring=True)),
         (I('head'), lambda T, u: wshot('swim', T, u, 1.15, 1.25, (.5, .52), (.5, .5), 9, st=1.2)), (I('strong'), lambda T, u: wshot('tired', T, u, 1.0, 1.12, (.5, .6), (.5, .57), 7))],
     8: lambda: [(0, lambda T, u: grid(T, u, hi=1)), (I('swim'), lambda T, u: wshot('side', T, u, 1.0, 1.1, (.5, .5), (.45, .5), 7, st=.6, stdir=(1, 0)))],
     9: lambda: [(0, lambda T, u: aerial(T, u, 1.3, 1.4, (.52, .42), (.55, .45), flow=1.0, esc=clamp(T / 2.6))), (I('slip'), lambda T, u: wshot('side', T, u, 1.25, 1.35, (.47, .55), (.43, .55), 7, st=.6, stdir=(1, 0)))],
     10: lambda: [(0, lambda T, u: coin(T, u, plate('side'))), (I('swim'), lambda T, u: aerial(T, u, 1.3, 1.4, (.52, .42), (.55, .42), gyre=clamp(T / 1.2), esc=clamp(T / 1.6) * .45))],
     11: lambda: [(0, lambda T, u: grid(T, u, hi=2)), (I('float.'), lambda T, u: wshot('float', T, u, 1.0, 1.1, (.5, .48), (.5, .46), 5))],
     12: lambda: [(0, lambda T, u: under_card(T, u))],
     13: lambda: [(0, lambda T, u: wshot('float', T, u, 1.12, 1.2, (.5, .45), (.5, .45), 5)), (I('rips'), lambda T, u: aerial(T, u, 1.0, 1.15, (.5, .45), (.5, .42), gyre=clamp(T / 2.2), ring=False, flow=.0))],
     14: lambda: [(0, lambda T, u: aerial(T, u, 1.2, 1.3, (.52, .42), (.54, .42), gyre=1.0, flt=clamp(T / 3.0))), (I('within'), lambda T, u: wshot('float', T, u, 1.25, 1.35, (.5, .42), (.5, .4), 5))],
     15: lambda: [(0, lambda T, u: grid(T, u, hi=3)), (I('wave'), lambda T, u: wshot('wave', T, u, 1.0, 1.1, (.5, .5), (.5, .48), 7)),
          (I('Face'), lambda T, u: wshot('wave', T, u, 1.4, 1.55, (.62, .42), ptxt('wave', 'tower', (.62, .42)), 5)), (I('signal'), lambda T, u: wshot('tower', T, u, 1.0, 1.1, (.5, .5), (.5, .47), 2, .5))],
     16: lambda: [(0, lambda T, u: ring_card(T, u, eout(clamp((T - wt('eighty') + .2) / 1.4)))), (I('surf'), lambda T, u: wshot('tower', T, u, 1.15, 1.25, (.5, .45), (.5, .43), 2, .5))],
     17: lambda: [(0, lambda T, u: grid(T, u, marks={k: '?' for k in range(4)} if T > wt('wins?') - .2 else None))],
     18: lambda: [(0, lambda T, u: steps(wshot('float', T, u, 1.0, 1.08, (.5, .48), (.5, .46), 5), ['FLOAT', 'STAY CALM'], [wt('Float') - .1, wt('stay') - .1], T, 980)),
          (I('wave'), lambda T, u: steps(wshot('wave', T, u, 1.05, 1.12), ['FLOAT', 'STAY CALM', 'WAVE FOR HELP'], [-9, -9, 0], T, 980))],
     19: lambda: [(0, lambda T, u: aerial(T, u, 1.3, 1.4, (.52, .42), (.56, .45), flow=1.0, esc=clamp(T / 3.4))),
          (I('back'), lambda T, u: wshot('side', T, u, 1.1, 1.2, (.5, .5), (.44, .5), 7, st=.6, stdir=(1, 0)))],
     20: lambda: [(0, lambda T, u: grid(T, u, marks={k: m for k, m in enumerate(['x', 'check', 'check', 'check']) if T > [wt('wrong') - .1, wt('number') + .1, wt('number') + .25, wt('number') + .4][k]}))],
     21: lambda: [(0, lambda T, u: wshot('beach', T, u, 1.0, 1.08, (.5, .5), (.5, .48), 2, .6)), (I('lifeguard,'), lambda T, u: wshot('tower', T, u, 1.05, 1.15, (.5, .47), (.5, .45), 2, .5)),
          (I('out'), lambda T, u: hook(T, u, 1.55, 1.35))],
    }[idx]()

OPTS = ['Swim to shore', 'Swim sideways', 'Float', 'Wave for help']
def opts(pick=None, instant=True, **kw):
    d = {'type': 'options', 'items': OPTS, 'instant': instant}
    if pick is not None: d['pick'] = pick
    d.update(kw); return d
Y = [255, 222, 40]; R_ = [255, 100, 80]; G_ = [120, 235, 140]; B_ = [140, 200, 255]
def OVL():
    return {
     0: lambda: [{'type': 'hook', 'text': 'A RIP CURRENT IS|PULLING YOU OUT', 'y': .11}],
     1: lambda: [opts(instant=False, **{'from': wt('swim') - .1})],
     2: lambda: [opts(), {'type': 'countdown', 'secs': 3, 'pos': [.5, .55]}],
     3: lambda: [{'type': 'label', 'text': 'THE RIP: A GAP IN THE BREAKING WAVES', 'color': Y, 'pos': [.5, .2], 'from': .1, 'size': .75, 'to': wt('eight') - .2},
         {'type': 'badge', 'value': '8', 'unit': 'FT PER SECOND (MAX)', 'pos': [.5, .2], 'from': wt('eight') - .1}],
     4: lambda: [{'type': 'label', 'text': 'FASTER THAN AN OLYMPIC SWIMMER', 'color': Y, 'pos': [.5, .2], 'from': wt('faster') - .1, 'size': .8}],
     5: lambda: [{'type': 'badge', 'value': '~100', 'unit': 'DEATHS A YEAR (U.S.)', 'pos': [.5, .2], 'from': wt('hundred') - .1}],
     6: lambda: [opts(0)],
     7: lambda: [opts(0), {'type': 'label', 'text': 'FIGHTING THE CURRENT', 'color': R_, 'pos': [.5, .37], 'from': wt('fighting') - .1, 'to': wt('strong') - .2},
         {'type': 'label', 'text': 'EVEN STRONG SWIMMERS TIRE', 'color': R_, 'pos': [.5, .37], 'from': wt('strong') - .1}],
     8: lambda: [opts(1), {'type': 'label', 'text': 'PARALLEL TO THE BEACH', 'color': Y, 'pos': [.5, .37], 'from': wt('parallel') - .1}],
     9: lambda: [opts(1), {'type': 'label', 'text': 'NWS ADVICE: SWIM ALONG THE SHORE', 'color': G_, 'pos': [.5, .37], 'from': wt('weather') - .1, 'size': .8}],
     10: lambda: [opts(1), {'type': 'label', 'text': 'SOME RIPS SWIRL IN A LOOP', 'color': Y, 'pos': [.5, .37], 'from': wt('loop.') - .5}],
     11: lambda: [opts(2), {'type': 'label', 'text': "DON'T FIGHT IT", 'color': Y, 'pos': [.5, .37], 'from': wt("Don't") - .1}],
     12: lambda: [opts(2), {'type': 'label', 'text': 'NOT UNDER', 'color': R_, 'pos': [.5, .4], 'from': wt('under.') - .1, 'to': wt('out.') - .2},
          {'type': 'label', 'text': 'JUST OUT', 'color': G_, 'pos': [.5, .4], 'from': wt('out.') - .1}],
     13: lambda: [opts(2), {'type': 'label', 'text': '80-90% OF RIPS STUDIED CIRCULATE', 'color': Y, 'pos': [.5, .37], 'from': wt('circles.') - .4, 'size': .8}],
     14: lambda: [opts(2), {'type': 'label', 'text': 'OFTEN BACK IN 3-6 MINUTES', 'color': G_, 'pos': [.5, .37], 'from': wt('back') - .1},
          {'type': 'label', 'text': 'NOT EVERY TIME', 'color': [235, 235, 235], 'pos': [.5, .41], 'from': wt('within') - .1, 'size': .7}],
     15: lambda: [opts(3), {'type': 'label', 'text': 'FACE THE SHORE · WAVE · YELL', 'color': Y, 'pos': [.5, .37], 'from': wt('Face') - .1}],
     16: lambda: [{'type': 'badge', 'value': '80%+', 'unit': 'OF SURF RESCUES', 'pos': [.5, .2], 'from': wt('eighty') - .1}],
     17: lambda: [{'type': 'label', 'text': 'IT\'S NOT JUST ONE', 'color': Y, 'pos': [.5, .2], 'from': wt('not') - .1}],
     18: lambda: [{'type': 'label', 'text': 'THE WINNER: A COMBO', 'color': G_, 'pos': [.5, .2], 'from': .1}],
     19: lambda: [{'type': 'label', 'text': 'THEN SIDEWAYS, BACK AT AN ANGLE', 'color': G_, 'pos': [.5, .2], 'from': .1, 'size': .8}],
     20: lambda: [{'type': 'label', 'text': 'NEVER FIGHT THE CURRENT', 'color': R_, 'pos': [.5, .2], 'from': wt('wrong') - .1}],
     21: lambda: [{'type': 'cta', 'text': 'FOLLOW FOR MORE SCENARIOS'}],
    }[idx]()

if __name__ == '__main__':
    out = f'{ROOT}/s{idx}'; os.makedirs(out, exist_ok=True)
    SH = shots(); bounds = [s for s, _ in SH] + [D + PAD]
    only = [int(a) for a in sys.argv[2:]]
    for f in (only or range(1, NF + 1)):
        T = (f - 1) / FPS - .35
        Tc = max(T, 0); k = max(j for j in range(len(SH)) if SH[j][0] <= Tc or j == 0)
        t0, t1 = bounds[k], bounds[k + 1]; u = (Tc - t0) / max(t1 - t0, .1)
        img = SH[k][1](T - t0 + (.35 if k == 0 else 0), u)
        if k > 0: img = whip(img, T - t0)
        p_ = f'{out}/f_{f:04d}.png' if not only else f'{ROOT}/still_{idx}_{f}.jpg'
        cv2.imwrite(p_, np.clip(img, 0, 255).astype(np.uint8) if not only else np.clip(img, 0, 255).astype(np.uint8)[::2, ::2])
    json.dump({'frames': NF, 'overlays': OVL()}, open(f'{out}/meta.json', 'w'))
    print('scene', idx, NF)
