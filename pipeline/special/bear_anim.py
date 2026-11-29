"""Animate every scene of the Pick-a-scenario "a bear charges: what do you do?" over its Cycles plates (bear_plate.py):
2D camera moves and footfall shake, kicked-up dust, speed lines, the bear-spray cloud, and the study graphics.
python3 bear_anim.py <scene> [frames...]  ->  bear/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/bear'; CFG = json.load(open(f'{ROOT}/topic.json'))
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

# ---------------- bear-specific helpers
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

def charge(T, u, z0=1.05, z1=1.3):   # HOOK: the grizzly coming at us, footfall jolts, dirt flying
    img, M = shot('hook', T, u, z0, z1, (.5, .52), (.5, .5), 0, 1.0)
    img = shiftv(img, footfall(T, 14)); return kicked(img, T, .5, .78, 1.2)
def leocu(T, u, z0=1.0, z1=1.1, sh=8):
    img, M = shot('leo_cu', T, u, z0, z1, (.5, .45), (.5, .43), sh); return img
def run(T, u, z0=1.0, z1=1.1, c0=(.5, .5), c1=(.5, .5)):
    img, M = shot('run', T, u, z0, z1, c0, c1, 4); return kicked(shiftv(img, footfall(T, 6, 3.2)), T, .55, .72, .7)
def gallop(T, u, z0=1.0, z1=1.08, c0=(.5, .5), c1=(.5, .5)):
    img, M = shot('gallop', T, u, z0, z1, c0, c1, 3, .5)
    img = cv2.warpAffine(img, np.float32([[1, 0, -60 * math.sin(T * 2)], [0, 1, footfall(T, 8, 2.8)]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    return speed(kicked(img, T, .45, .66, .9), T, .9)

GOLDB = (40, 205, 255)   # BGR gold for cv2 drawing
def grid(T, u, hi=None, dim=0.0, marks=None):
    """four option tiles; marks: {k: 'x' | 'check' | '?'}"""
    tiles = [('run', (.5, .5), 1.15), ('tree', (.5, .45), 1.2), ('dead', (.5, .5), 1.2), ('spray', (.5, .45), 1.2)]
    out = np.zeros((H, W, 3), np.float32); tw, th = W // 2, H // 2
    for k, (nm, cc, z) in enumerate(tiles):
        im, _ = kb(plate(nm), u, z, z * 1.06, cc, cc, T + k, 0)
        tile = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        if hi is not None and k != hi: tile = tile * .35
        elif dim: tile = tile * (1 - dim)
        out[(k // 2) * th:(k // 2) * th + th, (k % 2) * tw:(k % 2) * tw + tw] = tile
    surf, c = sk_begin(motes(out, T, .5))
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

def spray_cloud(img, T, t0, src, dst, k=1.0):
    """an expanding orange capsaicin cloud from the nozzle toward the bear"""
    t = T - t0
    if t <= 0: return img
    surf, c = sk_begin(img); r = np.random.default_rng(4).random((70, 4))
    for a, b, s, ph in r:
        age = min(1.0, (t * 1.3 + ph * .6)); 
        if t * 1.3 < ph * .6: continue
        f = eout(age); x = src[0] * W + (dst[0] - src[0]) * W * f * (.7 + .5 * a); y = src[1] * H + (dst[1] - src[1]) * H * f * (.7 + .5 * b) + (a - .5) * 260 * f
        rad = 30 + 170 * f * (.6 + s); al = (1 - .55 * age) * 120 * k
        c.drawCircle(x, y, rad, P((255, 120 + 60 * s, 40), al, blur=rad * .5))
    E.glow(c, src[0] * W, src[1] * H, 60, (255, 200, 140), .8 * k * clamp(1 - t))
    return sk_end(surf)

def bluff_arrow(img, T, u, p0, p1, p2):
    """a curved dashed path: the charge veering away"""
    surf, c = sk_begin(img); pth = skia.Path(); pth.moveTo(p0[0] * W, p0[1] * H); pth.quadTo(p1[0] * W, p1[1] * H, p2[0] * W, p2[1] * H)
    meas = skia.PathMeasure(pth, False); L_ = meas.getLength() * eout(u); seg = skia.Path(); meas.getSegment(0, L_, seg, True)
    p_ = P(GOLD, 240, 'stroke', 14); p_.setPathEffect(skia.DashPathEffect.Make([40, 26], -T * 120)); c.drawPath(seg, p_)
    try: pt_ = meas.getPosTan(max(1, L_)); ok = True; pos, tan = pt_[-2], pt_[-1]
    except Exception: ok = False
    if ok and u > .05:
        ang = math.atan2(tan.y(), tan.x()); x, y = pos.x(), pos.y(); hd = skia.Path(); hd.moveTo(x + 40 * math.cos(ang), y + 40 * math.sin(ang))
        hd.lineTo(x + 34 * math.cos(ang + 2.4), y + 34 * math.sin(ang + 2.4)); hd.lineTo(x + 34 * math.cos(ang - 2.4), y + 34 * math.sin(ang - 2.4)); hd.close(); c.drawPath(hd, P(GOLD))
    return sk_end(surf)

def card_bg(T, u, base='spray', s=12, dark=.32):
    img, _ = kb(plate(base), u, 1.2, 1.26); return motes(cv2.GaussianBlur(img, (0, 0), s) * dark, T, .4)

def study(T, u, frac):
    """Alaska study: a ring filling to 92%"""
    surf, c = sk_begin(card_bg(T, u))
    text(c, 'ALASKA · 20 YEARS OF CASES', 540, 590, 50, (200, 212, 228))
    cx, cy, R = 540, 850, 200
    c.drawCircle(cx, cy, R, P((60, 70, 90), 255, 'stroke', 46))
    ov = skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R); p_ = P(GREEN, 255, 'stroke', 46); c.drawArc(ov, -90, 360 * .92 * frac, False, p_)
    text(c, f'{round(92 * frac)}%', cx, cy + 50, 150, WHITE)
    text(c, 'AGGRESSIVE BEARS STOPPED', 540, 1420, 52, GREEN, 255 * clamp(frac * 2 - 1))
    return sk_end(surf)

def people(T, u, n_red=0.0, show=1.0):
    """175 people icons, 3 of them red (hurt)"""
    surf, c = sk_begin(card_bg(T, u, dark=.28))
    shown = int(175 * clamp(show)); red = {37, 101, 152}
    for k in range(175):
        if k >= shown: break
        col_, row = k % 15, k // 15; x = 130 + col_ * 59; y = 430 + row * 52
        isred = k in red and n_red > 0
        colr = RED if isred else (150, 165, 185); a = 255
        if isred: E.glow(c, x, y + 10, 50, (255, 80, 70), .6 * n_red)
        c.drawCircle(x, y, 11, P(colr, a)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 15, y + 13, 30, 24), 9, 9), P(colr, a))
    text(c, f'{shown} PEOPLE', 540, 1420, 64, WHITE)
    if n_red > 0: text(c, 'ONLY 3 HURT · ABOUT 1 IN 60', 540, 1500, 52, RED, 255 * clamp(n_red))
    return sk_end(surf)

def bars(T, u, g=0.0):
    """spray 92% vs guns ~67% (same researcher)"""
    surf, c = sk_begin(card_bg(T, u, 'fight'))
    for k, (lab, v, col, a) in enumerate((('BEAR SPRAY', .92, GREEN, 1.0), ('GUNS', .67, (255, 160, 90), clamp(g)))):
        y = 600 + k * 300; text(c, lab, 140, y, 64, col, 255 * a, 'l')
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(140, y + 40, 800, 110), 24, 24), P((40, 48, 62), 220 * a))
        w = 800 * v * (eout(clamp(u * 2.2)) if k == 0 else eout(clamp(g))); 
        if w > 2: c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(140, y + 40, w, 110), 24, 24), P(col, 255 * a))
        text(c, '92%' if k == 0 else '≈ 67%', 140 + 800 * v - 20, y + 125, 70, (15, 20, 28), 255 * a, 'r')
    text(c, 'STOPPED THE BEAR', 540, 1420, 50, (200, 212, 228))
    return sk_end(surf)

def checklist(img, items, times, T):
    surf, c = sk_begin(img)
    for k, (s, t0) in enumerate(zip(items, times)):
        a = clamp((T - t0) * 5); y = 700 + k * 110
        if a <= 0: continue
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(150, y - 70, 780, 92), 26, 26), P((14, 20, 30), 210 * a))
        c.drawCircle(220, y - 22, 14, P(GREEN, 255 * a)); text(c, s, 560, y, 56, GOLD, 255 * a)
    return sk_end(surf)

def nose_pt(name, d=(.5, .4)): return ptxt(name, 'nose', d)

# ---------------- shots: per scene [(start time in the line, fn(T_since_shot_start, u))]
def shots():
    I = lambda n: wt(n) - .12
    return {
     0: lambda: [(0, lambda T, u: charge(T, u)), (1.3, lambda T, u: leocu(T, u, 1.0, 1.1, 10))],
     1: lambda: [(0, lambda T, u: run(T, u, 1.05, 1.15)), (I('run,'), lambda T, u: grid(T, u, hi=0)), (I('climb'), lambda T, u: grid(T, u, hi=1)),
         (I('play'), lambda T, u: grid(T, u, hi=2)), (I('use'), lambda T, u: grid(T, u, hi=3))],
     2: lambda: [(0, lambda T, u: grid(T, u, dim=.45))],
     3: lambda: [(0, lambda T, u: run(T, u, 1.0, 1.12, (.5, .5), (.47, .48))), (I('instinct'), lambda T, u: leocu(T, u, 1.12, 1.22, 12))],
     4: lambda: [(0, lambda T, u: gallop(T, u, 1.0, 1.06)), (I('miles'), lambda T, u: gallop(T, u, 1.35, 1.45, nose_pt('gallop'), nose_pt('gallop'))),
         (I('racehorse'), lambda T, u: gallop(T, u, 1.1, 1.0))],
     5: lambda: [(0, lambda T, u: run(T, u, 1.3, 1.45, (.58, .45), (.6, .45))), (I('chase'), lambda T, u: charge(T, u, 1.2, 1.4))],
     6: lambda: [(0, lambda T, u: shot('tree', T, u, 1.0, 1.1, (.5, .5), (.5, .45))[0]), (I('bad'), lambda T, u: shot('tree', T, u, 1.5, 1.62, (.5, .38), (.5, .36))[0])],
     7: lambda: [(0, lambda T, u: shot('tree', T, u, 1.45, 1.55, (.42, .72), (.42, .68))[0]), (I('expert'), lambda T, u: shot('tree', T, u, 1.35, 1.45, (.48, .62), (.48, .58))[0]),
         (I('grizzlies'), lambda T, u: shot('gtree', T, u, 1.0, 1.1, (.5, .55), (.5, .5))[0])],
     8: lambda: [(0, lambda T, u: shot('dead', T, u, 1.0, 1.1, (.5, .5), (.45, .55))[0]), (I('tricky'), lambda T, u: shot('dead_cu', T, u, 1.0, 1.08)[0])],
     9: lambda: [(0, lambda T, u: shot('dead', T, u, 1.2, 1.32, (.62, .45), (.62, .47))[0]), (I('lie'), lambda T, u: shot('dead', T, u, 1.3, 1.4, (.45, .6), (.45, .6))[0])],
     10: lambda: [(0, lambda T, u: checklist(shot('dead_cu', T, u, 1.05, 1.15)[0], ['HANDS BEHIND NECK', 'LEGS SPREAD', 'BACKPACK ON'],
                                     [wt('Hands') - .1, wt('legs') - .1, wt('backpack') - .1], T))],
     11: lambda: [(0, lambda T, u: shot('black_cu', T, u, 1.0, 1.12, (.5, .5), (.5, .47))[0]), (I('Fight'), lambda T, u: shot('fight', T, u, 1.0, 1.1, (.5, .5), (.52, .48), 6)[0]),
          (I('hit'), lambda T, u: shot('fight', T, u, 1.4, 1.5, nose_pt('fight'), nose_pt('fight'), 14)[0])],
     12: lambda: [(0, lambda T, u: shot('spray', T, u, 1.0, 1.1, (.5, .5), (.5, .48))[0]), (I('winner'), lambda T, u: shot('can_cu', T, u, 1.0, 1.08)[0])],
     13: lambda: [(0, lambda T, u: shot('spray', T, u, 1.15, 1.25, (.42, .5), (.42, .5))[0]),
          (I('bluffs:'), lambda T, u: bluff_arrow(shot('bluff', T, u, 1.0, 1.08)[0], T, clamp(T / 1.6), (.86, .62), (.5, .55), (.8, .38)))],
     14: lambda: [(0, lambda T, u: spray_cloud(shot('spray', T, u, 1.0, 1.08, (.5, .5), (.55, .48), 3)[0], T, wt('spray.') - .05, ptxt('spray', 'can', (.42, .48)), nose_pt('spray'))),
          (I('made'), lambda T, u: spray_cloud(shot('can_cu', T, u, 1.05, 1.12)[0], T, -.6, ptxt('can_cu', 'can', (.6, .45)), (1.1, .35), .8))],
     15: lambda: [(0, lambda T, u: study(T, u, eout(clamp((T - wt('stopped') + .1) / 1.6))))],
     16: lambda: [(0, lambda T, u: people(T, u, clamp((T - wt('three') + .1) * 3), clamp(T / 1.6)))],
     17: lambda: [(0, lambda T, u: bars(T, u, clamp((T - wt('worked') + .1) / .9)))],
     18: lambda: [(0, lambda T, u: grid(T, u, marks={k: m for k, m in enumerate(['x', 'x', '?', 'check']) if T > [wt('run,'), wt('climb,'), wt('know'), wt('carry')][k] - .1}))],
     19: lambda: [(0, lambda T, u: shot('trail', T, u, 1.0, 1.1, (.5, .5), (.5, .48))[0]), (I('hear'), lambda T, u: charge(T, u * .3, 1.12, 1.05))],
    }[idx]()

OPTS = ['Run', 'Climb a tree', 'Play dead', 'Bear spray']
def opts(pick=None, instant=True, **kw):
    d = {'type': 'options', 'items': OPTS, 'instant': instant}
    if pick is not None: d['pick'] = pick
    d.update(kw); return d
Y = [255, 222, 40]; R_ = [255, 100, 80]; G_ = [120, 235, 140]; B_ = [140, 200, 255]
def OVL():
    return {
     0: lambda: [{'type': 'hook', 'text': 'A BEAR IS CHARGING.|WHAT DO YOU DO?', 'y': .11}],
     1: lambda: [opts(instant=False, **{'from': wt('run,') - .1})],
     2: lambda: [opts(), {'type': 'countdown', 'secs': 3, 'pos': [.5, .55]}],
     3: lambda: [opts(0)],
     4: lambda: [opts(0), {'type': 'badge', 'value': '35', 'unit': 'MPH', 'pos': [.5, .44], 'from': wt('thirty-five') - .1},
         {'type': 'label', 'text': 'AS FAST AS A RACEHORSE', 'color': Y, 'pos': [.5, .53], 'from': wt('racehorse') - .1}],
     5: lambda: [opts(0), {'type': 'label', 'text': 'RUNNING CAN TRIGGER A CHASE', 'color': R_, 'pos': [.5, .37], 'from': wt('chase') - .1}],
     6: lambda: [opts(1), {'type': 'label', 'text': 'BAD IDEA', 'color': R_, 'pos': [.5, .37], 'from': wt('bad') - .1}],
     7: lambda: [opts(1), {'type': 'label', 'text': 'BLACK BEARS: EXPERT CLIMBERS', 'color': Y, 'pos': [.5, .37], 'from': wt('Black') - .1, 'to': wt('grizzlies') - .15},
         {'type': 'label', 'text': 'GRIZZLIES CAN CLIMB TOO', 'color': Y, 'pos': [.5, .37], 'from': wt('grizzlies') - .1}],
     8: lambda: [opts(2), {'type': 'label', 'text': 'DEPENDS ON THE BEAR', 'color': Y, 'pos': [.5, .37], 'from': wt('tricky') - .1}],
     9: lambda: [opts(2), {'type': 'label', 'text': 'GRIZZLY / BROWN BEAR ATTACK', 'color': Y, 'pos': [.5, .37], 'from': .2}],
     10: lambda: [{'type': 'label', 'text': 'PLAY DEAD (GRIZZLY)', 'color': Y, 'pos': [.5, .2], 'from': .1}],
     11: lambda: [{'type': 'label', 'text': 'BLACK BEAR? DON\'T PLAY DEAD', 'color': R_, 'pos': [.5, .2], 'from': wt('black') - .1},
          {'type': 'label', 'text': 'FIGHT BACK · HIT THE FACE', 'color': Y, 'pos': [.5, .27], 'from': wt('Fight') - .1},
          {'type': 'label', 'text': 'STALKED, OR ATTACKED IN YOUR TENT?', 'color': [235, 235, 235], 'pos': [.5, .335], 'from': wt('hit') - .1, 'size': .7},
          {'type': 'label', 'text': 'FIGHT BACK, WHATEVER THE BEAR', 'color': [235, 235, 235], 'pos': [.5, .375], 'from': wt('hit') - .1, 'size': .7}],
     12: lambda: [opts(3), {'type': 'label', 'text': 'WINNER', 'color': G_, 'pos': [.5, .37], 'from': wt('winner') - .1}],
     13: lambda: [opts(3), {'type': 'label', 'text': 'STAND YOUR GROUND', 'color': Y, 'pos': [.5, .37], 'from': .1, 'to': wt('bluffs:') - .15},
          {'type': 'label', 'text': 'MANY CHARGES ARE BLUFFS', 'color': Y, 'pos': [.5, .37], 'from': wt('bluffs:') - .1}],
     14: lambda: [opts(3), {'type': 'label', 'text': 'MADE TO STOP A CHARGING BEAR', 'color': G_, 'pos': [.5, .37], 'from': wt('made') - .1}],
     15: lambda: [{'type': 'datestamp', 'text': 'ALASKA · BEAR SPRAY STUDY (2008)', 'y': .08, 'from': .1}, {'type': 'badge', 'value': '92%', 'unit': 'OF CASES', 'pos': [.5, .2], 'from': wt('ninety-two') - .1}],
     16: lambda: [{'type': 'badge', 'value': '3', 'unit': 'OF 175 HURT', 'pos': [.5, .2], 'from': wt('three') - .1}],
     17: lambda: [{'type': 'label', 'text': 'GUNS: ABOUT 2 IN 3', 'color': [255, 160, 90], 'pos': [.5, .2], 'from': wt('worked') - .1}],
     18: lambda: [{'type': 'label', 'text': 'KNOW YOUR BEAR', 'color': Y, 'pos': [.5, .2], 'from': wt('know') - .1}],
     19: lambda: [{'type': 'cta', 'text': 'FOLLOW FOR MORE SCENARIOS'}],
    }[idx]()

if __name__ == '__main__':
    out = f'{ROOT}/s{idx}'; os.makedirs(out, exist_ok=True)
    SH = shots(); bounds = [s for s, _ in SH] + [D + PAD]
    only = [int(a) for a in sys.argv[2:]]
    for f in (only or range(1, NF + 1)):
        T = (f - 1) / FPS - .35          # compose samples scene time T + XF; frame 1 = .35 s before the line starts
        Tc = max(T, 0); k = max(j for j in range(len(SH)) if SH[j][0] <= Tc or j == 0)
        t0, t1 = bounds[k], bounds[k + 1]; u = (Tc - t0) / max(t1 - t0, .1)
        img = SH[k][1](T - t0 + (.35 if k == 0 else 0), u)
        if k > 0: img = whip(img, T - t0)
        p_ = f'{out}/f_{f:04d}.png' if not only else f'{ROOT}/still_{idx}_{f}.jpg'
        cv2.imwrite(p_, np.clip(img, 0, 255).astype(np.uint8) if not only else np.clip(img, 0, 255).astype(np.uint8)[::2, ::2])
    json.dump({'frames': NF, 'overlays': OVL()}, open(f'{out}/meta.json', 'w'))
    print('scene', idx, NF)
