"""Animate every scene of the Pick-a-scenario "Your plane is going down: pick a seat" over its Cycles plates (seat_plate.py):
2D camera moves, turbulence shake, red alarm-light flicker, a smoke trail on the diving jet, the 4-option grid, and the data cards:
a top-down seat map with each section's survival rate (Popular Mechanics, 20 US crashes since 1971), TIME's 2015 fatality rates by
third (FAA data, 17 crashes 1985-2000), the five-row exit radius (Greenwich / Galea), and the AI171 card (242 on board, 1 survivor, 11A).
python3 seat_anim.py <scene> [frames...]  ->  seat/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/seat'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda t: min(max(t, 0), 1)
GOLD = (255, 205, 70); WHITE = (255, 255, 255); RED = (240, 70, 60); GREEN = (110, 235, 140); BLUE = (120, 180, 255); GREY = (120, 130, 145)

# ---------------- plates (BGR float), graded: deep navy shadows, warm highlights, vignette (one palette for the whole video)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .22, 0, 1) * 1.7)[..., None]
PL = {}
def raw(name):
    im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR).astype(np.float32)
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
def pts(name):
    out = {}
    try:
        for ln in open(f'{ROOT}/plates/{name}.txt'):
            k, x, y = ln.split(); out[k] = (float(x), float(y))
    except FileNotFoundError: pass
    return out
def ink(im):
    """2D ink pass: dark cartoon outlines from luminance edges (2-3 px)"""
    g = cv2.GaussianBlur(im.mean(2).astype(np.float32), (0, 0), 1.2)
    ed = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3)); ed = np.clip((ed - 6) / 18, 0, 1)
    ed = cv2.GaussianBlur(cv2.dilate(ed, np.ones((2, 2), np.uint8)), (0, 0), .8)[..., None]
    return im * (1 - .7 * ed) + np.float32([30, 18, 12]) * .7 * ed
def plate(name, outline=True):
    if name not in PL:
        im = raw(name); lum = im.mean(2, keepdims=True) / 255
        im = im * (.7 + .32 * lum) + (1 - lum) * np.float32([40, 16, 6]) - 8      # cool, deep navy shadows (BGR)
        im = im + lum ** 3 * np.float32([-12, 4, 20])                              # warm top end
        if outline: im = ink(im)
        PL[name] = np.clip(im * VIGM, 0, 255)
    return PL[name]

def jitter(T, amp):
    if amp <= 0: return 0.0, 0.0, 0.0
    dx = amp * (math.sin(T * 37) + .6 * math.sin(T * 61 + 1)); dy = amp * (math.sin(T * 43 + 2) + .5 * math.sin(T * 71)) * .7
    return dx, dy, amp * .0009 * math.sin(T * 29 + 1)
def kb(img, u, z0, z1, c0=(.5, .5), c1=(.5, .5), T=0.0, shake=0.0, rot=0.0):
    t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    dx, dy, r = jitter(T, shake); r += rot
    c, s = math.cos(r) * z, math.sin(r) * z
    M = np.float32([[c, -s, W / 2 - c * cx + s * cy + dx], [s, c, H / 2 - s * cx - c * cy + dy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), M
def tp(M, p):   # plate-normalized point -> screen px after the kb transform
    x, y = p[0] * W, p[1] * H; return M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2]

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

def wt(word, line=None, end=False):
    """line-relative time (s) when `word` is spoken"""
    i = idx if line is None else line; ln = E.shown(CFG['lines'][i]); words = ln.split()
    clip = CFG['durs'][i] - E.lead(i) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return E.lead(i) + tt[k][1 if end else 0]
    raise KeyError(word)

# ---------------- effects
def alarm(img, T, k=1.0, rate=2.6):
    """pulsing red emergency light washing over the frame"""
    p = (.5 + .5 * math.sin(T * rate * 2 * math.pi)) ** 2 * k
    return img * (1 - .18 * p) + np.float32([10, 20, 150]) * .55 * p
def smoke(img, T, M, p0, p1, k=1.0, n=40, seed=3):
    """grey-black smoke trail streaming from p0 back along p0->p1 (plate-normalized points)"""
    x0, y0 = tp(M, p0); x1, y1 = tp(M, p1); dx, dy = x1 - x0, y1 - y0
    lay = np.zeros_like(img); al = np.zeros(img.shape[:2], np.float32)
    r = np.random.default_rng(seed).random((n, 3))
    for a, b, s in r:
        age = (T * .6 + a) % 1.0; px = x0 + dx * age * 2.2 + 50 * (b - .5) * age; py = y0 + dy * age * 2.2 + 60 * (s - .5) * age - 40 * age
        rad = int(10 + 80 * age); cv2.circle(al, (int(px), int(py)), rad, float((1 - age) * .55 * k), -1, cv2.LINE_AA)
    al = cv2.GaussianBlur(al, (0, 0), 12)[..., None]
    out = img * (1 - al) + np.float32([40, 42, 46]) * al
    fx, fy = x0, y0   # fire glow at the engine
    g = np.exp(-(((XX - fx) ** 2 + (YY - fy) ** 2) / (45 ** 2)))[..., None] * k * (.8 + .2 * math.sin(T * 30))
    return out + g * np.float32([60, 150, 255])
def streaks(img, T, k=1.0, n=60, seed=5):
    """cloud wisps rushing up past the window/camera (speed + falling)"""
    lay = np.zeros(img.shape[:2], np.float32); r = np.random.default_rng(seed).random((n, 3))
    for a, b, s in r:
        y = (b * H * 1.3 - T * (900 + 1400 * s)) % (H * 1.3) - H * .15; x = a * W
        cv2.line(lay, (int(x), int(y)), (int(x + 6), int(y + 120 + 260 * s)), float(.25 + .5 * s), int(2 + 6 * s), cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 3)[..., None] * k
    return img * (1 - .5 * lay) + 255 * .5 * lay
def whip(img, t, dur=.14):
    if t >= dur or t < 0: return img
    k = int(80 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((1, k), np.float32); ker[...] = 1 / k; return cv2.filter2D(img, -1, ker)
def shot(name, T, u, z0=1.0, z1=1.08, c0=(.5, .5), c1=(.5, .5), sh=0.0, al=0.0, rot=0.0):
    img, M = kb(plate(name), u, z0, z1, c0, c1, T, sh, rot)
    return alarm(img, T, al) if al > 0 else img
def glowat(img, x, y, r, col=(60, 140, 255), k=1.0):
    g = np.exp(-(((XX - x) ** 2 + (YY - y) ** 2) / (r * r)))[..., None] * k
    return img + g * np.float32(col)

def hook(T, u, z0=1.05, z1=1.3, sh=7.0):   # frame 1: Leo screaming, hands up, masks swinging, red alarm light, violent shake
    img, M = kb(plate('hook'), u, z0, z1, (.5, .44), (.5, .42), T, sh, .02 * math.sin(T * 3))
    return alarm(img, T, 1.0, 3.0)
def dive(T, u, z0=1.0, z1=1.15, k=1.0, dark=0.0):
    pp = pts('dive'); img, M = kb(plate('dive'), u, z0, z1, (.5, .47), (.47, .5), T, 2.5, -.05 * ease(u))
    img = smoke(img, T, M, pp['eng'], pp['tail'], k)
    return img * (1 - dark)

# ---------------- the 4-option grid
TILES = [('first', (.5, .45), 1.15), ('wing', (.5, .4), 1.15), ('back', (.5, .45), 1.15), ('exit', (.45, .45), 1.15)]
def grid(T, u, hi=None, dim=0.0, marks=None):
    out = np.zeros((H, W, 3), np.float32); tw, th = W // 2, H // 2
    for k, (nm, cc, z) in enumerate(TILES):
        im, _ = kb(plate(nm), u, z, z * 1.06, cc, cc, T + k, 0)
        tile = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        if hi is not None and k != hi: tile = tile * .35
        elif dim: tile = tile * (1 - dim)
        out[(k // 2) * th:(k // 2) * th + th, (k % 2) * tw:(k % 2) * tw + tw] = tile
    surf, c = sk_begin(out)
    for k in range(4):
        x, y = (k % 2) * tw, (k // 2) * th
        c.drawRect(skia.Rect.MakeXYWH(x + 3, y + 3, tw - 6, th - 6), P(GOLD if k == hi else (20, 25, 35), 255, 'stroke', 10 if k == hi else 6))
        c.drawCircle(x + 70, y + th - 80, 46, P((14, 20, 30), 230)); text(c, str(k + 1), x + 70, y + th - 58, 64, GOLD if k == hi else WHITE)
        m = (marks or {}).get(k)
        if m:
            cx, cy = x + tw / 2, y + th / 2 + 120
            if m == 'check':
                pth = skia.Path(); pth.moveTo(cx - 140, cy); pth.lineTo(cx - 40, cy + 110); pth.lineTo(cx + 150, cy - 130)
                p_ = P(GREEN, 250, 'stroke', 38); p_.setStrokeJoin(skia.Paint.kRound_Join); c.drawPath(pth, p_)
            else:
                text(c, m, cx, cy + 40, 110, RED if m.startswith('4') else GOLD)
    return sk_end(surf)

# ---------------- seat map (top-down, nose LEFT, generic narrow-body, not to scale)
NOSE, TAIL, FY0, FY1 = 110, 990, 830, 990       # fuselage box
ROWS = 30; RX0, RX1 = 190, 930
SEC = {'front': range(0, 5), 'wing': range(12, 19), 'back': range(22, 30)}
EXITS = [0, 12, 13, 29]                            # front door, two over-wing exits, rear door (row index)
def rx(r): return RX0 + (RX1 - RX0) * r / (ROWS - 1)
def seat_ys(): return [FY0 + 26 + k * 20 for k in range(3)] + [FY1 - 26 - k * 20 for k in range(3)][::-1]
def map_bg(T, u, base):
    img, _ = kb(plate(base), u, 1.25, 1.3); return cv2.GaussianBlur(img, (0, 0), 18) * .32
def draw_plane(c, a=255):
    body = P((205, 212, 222), a); edge = P((40, 50, 65), a, 'stroke', 5)
    for s_ in (-1, 1):   # swept wings + tailplanes
        w = skia.Path(); yb = FY0 if s_ < 0 else FY1
        w.moveTo(450, yb); w.lineTo(600, yb); w.lineTo(720, yb + s_ * 330); w.lineTo(665, yb + s_ * 330); w.close()
        c.drawPath(w, P((170, 178, 190), a)); c.drawPath(w, edge)
        t = skia.Path(); t.moveTo(880, yb); t.lineTo(950, yb); t.lineTo(1005, yb + s_ * 120); t.lineTo(975, yb + s_ * 120); t.close()
        c.drawPath(t, P((170, 178, 190), a)); c.drawPath(t, edge)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(520, yb + s_ * 150 - 28, 120, 56), 26, 26), P((150, 158, 170), a))
    fus = skia.Path(); fus.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(NOSE, FY0, TAIL, FY1), 80, 80))
    c.drawPath(fus, body); c.drawPath(fus, edge)
def seats(c, col_fn, a=255):
    for r in range(ROWS):
        for y in seat_ys():
            col, aa = col_fn(r)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(rx(r) - 9, y - 8, 18, 16), 4, 4), P(col, a * aa))
def exits(c, a=255, pulse=0.0):
    for r in EXITS:
        x = rx(r) + (-14 if r == 0 else 14 if r == 29 else 0)
        for y in (FY0 - 4, FY1 + 4):
            c.drawRect(skia.Rect.MakeXYWH(x - 14, y - 9, 28, 18), P(RED, a))
            if pulse: c.drawCircle(x, y, 26 + 10 * pulse, P(RED, a * .5 * pulse, 'stroke', 5))
def seatmap(T, u, base='aisle', sect=None, pct=None, k=1.0, col=GOLD, extra=None):
    surf, c = sk_begin(map_bg(T, u, base))
    draw_plane(c)
    def cf(r):
        if sect and r in SEC[sect]: return col, .35 + .65 * k
        return GREY, (.55 if sect else .9)
    seats(c, cf); exits(c)
    if sect:
        rr = SEC[sect]; x0, x1 = rx(rr[0]) - 16, rx(rr[-1]) + 16
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x0, FY0 + 8, x1, FY1 - 8), 14, 14), P(col, 255 * k, 'stroke', 6))
        if pct: text(c, pct, (x0 + x1) / 2, FY0 - 50 if sect != 'wing' else FY1 + 120, int(120 * (.8 + .2 * eout(k))), col, 255 * k)
    if extra: extra(c)
    text(c, 'FRONT', NOSE + 30, FY1 + 330, 40, (190, 200, 215), 200, 'l'); text(c, 'BACK', TAIL - 10, FY1 + 330, 40, (190, 200, 215), 200, 'r')
    return sk_end(surf)
def pm_map(T, u, upto, k):
    """Popular Mechanics survival rates by section, revealed one by one"""
    data = [('front', '49%', RED), ('wing', '56%', GOLD), ('back', '69%', GREEN)][:upto]
    surf, c = sk_begin(map_bg(T, u, 'aisle')); draw_plane(c)
    def cf(r):
        for s_, _, col in data:
            if r in SEC[s_]: return col, .9
        return GREY, .55
    seats(c, cf); exits(c)
    for j, (s_, p_, col) in enumerate(data):
        rr = SEC[s_]; x0, x1 = rx(rr[0]) - 16, rx(rr[-1]) + 16; kk = k if j == upto - 1 else 1
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x0, FY0 + 8, x1, FY1 - 8), 14, 14), P(col, 255 * kk, 'stroke', 6))
        text(c, p_, (x0 + x1) / 2, FY0 - 50, int(112 * (.8 + .2 * eout(kk))), col, 255 * kk)
    text(c, 'POPULAR MECHANICS · 20 U.S. CRASHES', 540, 1640, 36, (190, 200, 215), 220)
    return sk_end(surf)
def time_map(T, u, k):
    """TIME 2015 (FAA data, 17 crashes 1985-2000): fatality rate by third of the cabin"""
    surf, c = sk_begin(map_bg(T, u, 'back')); draw_plane(c)
    thirds = [(0, 10, '38%', RED), (10, 20, '39%', RED), (20, 30, '32%', GREEN)]
    def cf(r):
        for j, (a_, b_, _, col) in enumerate(thirds):
            if a_ <= r < b_: return col, .9 * clamp(k * 3 - j * .6)
        return GREY, .5
    seats(c, cf); exits(c)
    for j, (a_, b_, p_, col) in enumerate(thirds):
        kk = clamp(k * 3 - j * .6); x0, x1 = rx(a_) - 14, rx(b_ - 1) + 14
        text(c, p_, (x0 + x1) / 2, FY0 - 50, int(96 * (.8 + .2 * eout(kk))), col, 255 * kk)
        if j: c.drawLine(x0 - 2, FY0 + 6, x0 - 2, FY1 - 6, P(WHITE, 180 * kk, 'stroke', 4))
    text(c, 'DIED (FATALITY RATE)', 540, FY1 + 330, 44, WHITE, 230)
    text(c, 'TIME · FAA DATA · 17 CRASHES', 540, 1640, 36, (190, 200, 215), 220)
    return sk_end(surf)
def five_map(T, u, k, walk=0.0, base='exit'):
    """five-row radius around every exit; a survivor dot walking up to five rows to the over-wing exit"""
    def near(r): return min(abs(r - e) for e in EXITS) <= 5
    surf, c = sk_begin(map_bg(T, u, base)); draw_plane(c)
    def cf(r): return (GREEN, .35 + .65 * k) if near(r) else (RED, .3 + .5 * k)
    seats(c, cf); exits(c, 255, (math.sin(T * 6) * .5 + .5) * k)
    if walk:
        r0 = 18; y0 = seat_ys()[2]; rr = r0 - 5 * eout(walk); x = rx(rr); yy = (FY0 + FY1) / 2 if walk > .05 else y0
        c.drawCircle(x, yy, 16, P(GOLD)); c.drawCircle(x, yy, 26, P(GOLD, 120, 'stroke', 5))
        xa, xb = rx(r0), rx(r0) - (rx(r0) - rx(r0 - 5)) * eout(walk)
        c.drawLine(xa, FY1 + 50, xb, FY1 + 50, P(GOLD, 255, 'stroke', 8)); E.arrow(c, xa, FY1 + 50, xb - 4, FY1 + 50, 8, GOLD, 1.0)
        text(c, '5 ROWS', (rx(r0) + rx(r0 - 5)) / 2, FY1 + 120, 52, GOLD, 255 * clamp(walk * 2))
    return sk_end(surf)
def ai171(T, u, k, lit=0.0):
    """242 dots = everyone on board AI171; one stays lit (illustrative grid, not the real seat map)"""
    img, _ = kb(plate('wing'), u, 1.3, 1.36); img = cv2.GaussianBlur(img, (0, 0), 16) * .22
    surf, c = sk_begin(img)
    cols, rows_ = 14, 18; x0, y0, sp = 540 - 13 * 33 / 2 * 2, 700, 33 * 2 * .5 * 2 * .5 * 2
    n = 0; sx = 62; sy = 34
    for r in range(rows_):
        for cc in range(cols):
            if n >= 242: break
            x = 540 - (cols - 1) * sx / 2 + cc * sx; y = 660 + r * sy
            one = (n == 37)
            if one: col, a = GOLD, 255
            else: col, a = (205, 210, 220), 255 * (1 - .8 * k)
            c.drawCircle(x, y, 11 if not one else 13 + 4 * lit, P(col, a))
            if one and lit: c.drawCircle(x, y, 30 + 6 * math.sin(T * 6), P(GOLD, 200 * lit, 'stroke', 5)); text(c, '11A', x + 70, y + 14, 46, GOLD, 255 * lit, 'l')
            n += 1
    text(c, '242 ON BOARD', 540, 610, 64, WHITE)
    text(c, '1 SURVIVOR', 540, 1370 + 20, 72, GOLD, 255 * clamp(k * 2 - .5))
    return sk_end(surf)
def seat11a(T, u, k):
    pp = pts('exit_empty'); img, M = kb(plate('exit_empty'), u, 1.05, 1.32, (.47, .5), (.44, .52), T, 0)
    surf, c = sk_begin(img)
    sx, sy = tp(M, pp['seat']); ex, ey = tp(M, pp['exit'])
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx - 120, sy - 330, 240, 110), 24, 24), P((20, 25, 35), 230 * k))
    text(c, '11A', sx, sy - 245, 84, GOLD, 255 * k)
    out = sk_end(surf)
    return glowat(out, ex, ey, 220, (40, 110, 255), .6 * k * (.7 + .3 * math.sin(T * 5)))

def shots():
    I = lambda n: wt(n) - .12
    return {
     0: lambda: [(0, lambda T, u: hook(T, u)), (I('Pick'), lambda T, u: dive(T, u, 1.05, 1.2))],
     1: lambda: [(0, lambda T, u: shot('aisle', T, u, 1.05, 1.15, (.5, .5), (.52, .48), 4.0, .8)), (I('first'), lambda T, u: grid(T, u, hi=0)),
         (I('wing,'), lambda T, u: grid(T, u, hi=1)), (I('back,'), lambda T, u: grid(T, u, hi=2)), (I('exit'), lambda T, u: grid(T, u, hi=3))],
     2: lambda: [(0, lambda T, u: grid(T, u, dim=.45))],
     3: lambda: [(0, lambda T, u: grid(T, u, hi=0)), (I('first'), lambda T, u: shot('first', T, u, 1.0, 1.12, (.5, .48), (.55, .46), 3.0, .7)),
         (I('front'), lambda T, u: seatmap(T, u, 'first', 'front', None, eout(T / .5), RED,
                                           extra=lambda c: E.glow(c, NOSE + 10, (FY0 + FY1) / 2, 160 + 40 * math.sin(T * 8), (255, 140, 40), .8)))],
     4: lambda: [(0, lambda T, u: pm_map(T, u, 1, eout(T / .5))), (I('only'), lambda T, u: alarm(shot('first', T, u, 1.15, 1.3, (.58, .45), (.6, .44), 3.0), T, .6))],
     5: lambda: [(0, lambda T, u: grid(T, u, hi=1)), (I('over'), lambda T, u: shot('wing', T, u, 1.0, 1.12, (.5, .45), (.48, .45), 1.5)),
         (I('56'), lambda T, u: pm_map(T, u, 2, eout(T / .5)))],
     6: lambda: [(0, lambda T, u: grid(T, u, hi=2)), (I('back:'), lambda T, u: shot('back', T, u, 1.0, 1.12, (.5, .45), (.52, .44), 3.0, .6)),
         (I('69'), lambda T, u: pm_map(T, u, 3, eout(T / .5))), (I('Time'), lambda T, u: time_map(T, u, clamp(T / 1.4)))],
     7: lambda: [(0, lambda T, u: grid(T, u, hi=3)), (I('exit'), lambda T, u: shot('exit', T, u, 1.0, 1.12, (.45, .47), (.43, .46), 2.5, .7)),
         (I('Survivors'), lambda T, u: five_map(T, u, 1.0, clamp((T - .3) / 1.8), 'exit'))],
     8: lambda: [(0, lambda T, u: grid(T, u, marks={k: m for k, m in enumerate(['49%', '56%', '69%', 'check']) if T > wt('wins.') - .3 + .12 * k})),
         (I('Sit'), lambda T, u: five_map(T, u, eout(T / .6), 0, 'exit_empty'))],
     9: lambda: [(0, lambda T, u: ai171(T, u, 0, 0)), (I('walked'), lambda T, u: ai171(T, u, 0, eout(T / .5))),
         (I('everyone'), lambda T, u: ai171(T, u, clamp(T / 1.0), 1.0))],
     10: lambda: [(0, lambda T, u: ai171(T, u, 1.0, 1.0)), (I('11A'), lambda T, u: seat11a(T, u, eout(T / .4)))],
     11: lambda: [(0, lambda T, u: shot('aisle', T, u, 1.0, 1.1, (.5, .5), (.52, .48), 3.0, .6)), (I('where'), lambda T, u: hook(T, u, 1.3, 1.05))],
    }[idx]()

OPTS = ['First class', 'Over the wing', 'The back', 'An exit row']
def opts(pick=None, instant=True, **kw):
    d = {'type': 'options', 'items': OPTS, 'instant': instant}
    if pick is not None: d['pick'] = pick
    d.update(kw); return d
Y = [255, 222, 40]; R_ = [255, 100, 80]; G_ = [120, 235, 140]; B_ = [140, 200, 255]
def OVL():
    return {
     0: lambda: [{'type': 'hook', 'text': 'WHICH SEAT|SURVIVES?', 'y': .11}],
     1: lambda: [opts(instant=False, **{'from': wt('first') - .1})],
     2: lambda: [opts(), {'type': 'countdown', 'secs': 3, 'pos': [.5, .55]}],
     3: lambda: [opts(0), {'type': 'label', 'text': 'THE FRONT HITS FIRST', 'color': R_, 'pos': [.5, .37], 'from': wt('front') - .1}],
     4: lambda: [opts(0), {'type': 'badge', 'value': '49%', 'unit': 'SURVIVED', 'pos': [.5, .76], 'from': wt('49') - .1}],
     5: lambda: [opts(1), {'type': 'badge', 'value': '56%', 'unit': 'SURVIVED', 'pos': [.5, .76], 'from': wt('56') - .1}],
     6: lambda: [opts(2), {'type': 'badge', 'value': '69%', 'unit': 'SURVIVED', 'pos': [.5, .76], 'from': wt('69') - .1, 'to': wt('Time') - .2},
          {'type': 'label', 'text': 'BACK THIRD: LOWEST', 'color': G_, 'pos': [.5, .76], 'from': wt('agreed') - .1, 'size': .85}],
     7: lambda: [opts(3), {'type': 'label', 'text': '~5 ROWS TO THE EXIT', 'color': Y, 'pos': [.5, .37], 'from': wt('five') - .1}],
     8: lambda: [{'type': 'label', 'text': '4 WINS', 'color': G_, 'pos': [.5, .2], 'from': wt('Four') - .1, 'size': 1.1},
          {'type': 'label', 'text': 'WITHIN 5 ROWS OF AN EXIT', 'color': G_, 'pos': [.5, .37], 'from': wt('Sit') - .1, 'size': .8}],
     9: lambda: [{'type': 'datestamp', 'text': 'AHMEDABAD, INDIA · 12 JUNE 2025', 'y': .1, 'from': .1}],
     10: lambda: [{'type': 'label', 'text': 'RIGHT BY AN EXIT', 'color': Y, 'pos': [.5, .2], 'from': wt('exit') - .2}],
     11: lambda: [{'type': 'cta', 'text': 'FOLLOW FOR MORE SCENARIOS'}],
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
