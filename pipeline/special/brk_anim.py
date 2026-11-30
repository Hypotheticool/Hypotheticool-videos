"""Animate every scene of the WYR (brakes fail or gas pedal stuck) over its Cycles plates (brk_plate.py), with 2D science graphics.
python3 brk_anim.py <scene> [frames...]  ->  wyrbrake/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/wyrbrake'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda t: min(max(t, 0), 1)
GOLD = (255, 205, 70); WHITE = (255, 255, 255); RED = (240, 70, 55); GREEN = (110, 230, 140); AMBER = (255, 160, 40); BLUE = (90, 170, 255); GREY = (150, 160, 175)

GRADE = {'front': 1.05, 'rear': 1.1, 'scrape': 1.05, 'shoulder': 1.1, 'int_back': 1.7, 'cu_leo': 1.15, 'cu_kai': 1.15, 'pedals': 1.5, 'pedals_mat': 1.5,
         'shifter': 1.1, 'button': 1.0, 'handbrake': 1.35, 'key': 1.1}
PL = {}
def plate(name):
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png')[..., :3]
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) * np.float32(GRADE[name])
        im = im * np.float32((1.04, 1.0, .97))   # one palette: navy night, warm accents
        PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), shake=0.0, T=0.0, rot=0.0):
    im = plate(name); t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W + shake * (9 * math.sin(T * 37) + 6 * math.sin(T * 53)); cy = (c0[1] + (c1[1] - c0[1]) * t) * H + shake * (8 * math.sin(T * 41 + 1))
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

rng = np.random.default_rng(3); ST = rng.random((160, 4))
def streaks(img, T, vp=(.5, .45), k=1.0, speed=1.0):
    """speed lines rushing out from the vanishing point (we're moving fast)"""
    lay = np.zeros_like(img); vx, vy = vp[0] * W, vp[1] * H
    for a, r0, s, b in ST:
        ang = a * 2 * math.pi; ph = (r0 + T * (.9 + s) * speed) % 1; r = 120 + ph ** 2 * 1400; L = 40 + 260 * ph * (.5 + s)
        x0, y0 = vx + math.cos(ang) * r, vy + math.sin(ang) * r * 1.2; x1, y1 = vx + math.cos(ang) * (r + L), vy + math.sin(ang) * (r + L) * 1.2
        v = (30 + 110 * b) * ph * k; cv2.line(lay, (int(x0), int(y0)), (int(x1), int(y1)), (v, v, v), 1 + int(s * 3), cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.3)

def flare(img, pts, T, k=1.0, col=(200, 230, 255)):
    """bloom + anamorphic streak on lights (headlights / tail lights)"""
    lay = np.zeros_like(img); fl = .85 + .15 * math.sin(T * 23)
    for x, y in pts:
        cv2.circle(lay, (int(x), int(y)), 70, [c * .6 * fl * k for c in col], -1, cv2.LINE_AA)
        cv2.line(lay, (int(x - 420), int(y)), (int(x + 420), int(y)), [c * .5 * fl * k for c in col], 6, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 28) * 1.2 + cv2.GaussianBlur(lay, (0, 0), 5) * .5

def alarm(img, T, k=1.0):
    """red pulsing edges: danger"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.maximum(np.abs(xx / W - .5) * 2, np.abs(yy / H - .5) * 2)
    m = np.clip((d - .55) / .45, 0, 1)[..., None] ** 2 * (.5 + .5 * math.sin(T * 9)) * k
    return img * (1 - .35 * m) + np.float32((30, 30, 230)) * m * .55

def sparks(img, T, x, y, k=1.0):
    lay = np.zeros_like(img)
    for a, r0, s, b in ST[:130]:
        ph = (r0 + T * (1.4 + s)) % 1; ang = math.pi * (1.0 + .45 * a) ; sp = 500 + 900 * s
        px = x + math.cos(ang) * sp * ph; py = y + math.sin(ang) * sp * ph * .6 + 700 * ph * ph
        v = 255 * (1 - ph) * k; cv2.line(lay, (int(px), int(py)), (int(px + 18 * math.cos(ang)), int(py + 18 * math.sin(ang))), (v * .35, v * .75, v), 2 + int(2 * b), cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 3) * 1.5 + lay * .8

def blink(img, T, pts, col=(40, 150, 255), hz=1.6):
    on = (T * hz) % 1 < .55; lay = np.zeros_like(img)
    if on:
        for x, y in pts: cv2.circle(lay, (int(x), int(y)), 60, col, -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 30) * 1.4

def dim(img, k=.4): return img * k

def split(a_img, b_img, tilt=-.12, dimside=None):
    if dimside == 'a': a_img = a_img * .3
    if dimside == 'b': b_img = b_img * .3
    yy = np.arange(H)[:, None]; xx = np.arange(W)[None, :]; edge = W * .5 + (yy - H / 2) * tilt
    out = np.where((xx > edge)[..., None], b_img, a_img)
    return np.where((np.abs(xx - edge) < 5)[..., None], np.float32(255), out)

# ---------------- skia helpers
def sk_begin(img):
    bgra = np.dstack([np.clip(img, 0, 255).astype(np.uint8), np.full((H, W), 255, np.uint8)])
    surf = skia.Surface(W, H); c = surf.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0); return surf, c
def sk_end(surf): return surf.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def P(col, a=255, style='fill', w=0, blur=0):   # col is RGB
    p = skia.Paint(AntiAlias=True, Color=skia.Color(int(col[0]), int(col[1]), int(col[2]), int(max(0, min(255, a)))))
    if style == 'stroke': p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def text(c, s, x, y, size, col=WHITE, a=255, align='c'):
    f = skia.Font(E.TF, size); w = f.measureText(s); x0 = x - w / 2 if align == 'c' else (x - w if align == 'r' else x)
    c.drawString(s, x0, y, f, P((0, 0, 0), a * .85, 'stroke', size * .14)); c.drawString(s, x0, y, f, P(col, a))
def panel(c, x, y, w, h, a=205):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 34, 34), P((14, 20, 30), a))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 34, 34), P((120, 150, 180), 120, 'stroke', 3))
def ring(img, x, y, r, T, col=GOLD, a=1.0, label=None, ly=None):
    surf, c = sk_begin(img); pr = 1 + .06 * math.sin(T * 8)
    c.drawCircle(x, y, r * pr, P(col, 255 * a, 'stroke', 9)); c.drawCircle(x, y, r * pr, P(col, 90 * a, 'stroke', 26, blur=12))
    if label: text(c, label, x, ly if ly else y - r - 30, 58, col, 255 * a)
    return sk_end(surf)
def xmark(img, x, y, s, a=1.0, label=None):
    surf, c = sk_begin(img)
    c.drawCircle(x, y, s, P(RED, 230 * a, 'stroke', 14)); c.drawLine(x - s * .7, y - s * .7, x + s * .7, y + s * .7, P(RED, 230 * a, 'stroke', 14))
    if label: text(c, label, x, y + s + 70, 56, RED, 255 * a)
    return sk_end(surf)

def brake_lamp(img, x, y, T, a=1.0):
    """the real red brake-system warning lamp: (!) in a circle with side arcs"""
    surf, c = sk_begin(img); on = .55 + .45 * (math.sin(T * 10) > 0); r = 70
    c.drawCircle(x, y, r * 1.7, P(RED, 70 * a * on, blur=40))
    c.drawCircle(x, y, r, P(RED, 255 * a * on, 'stroke', 12))
    for s in (-1, 1):
        arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(x - r * 1.45, y - r * 1.45, r * 2.9, r * 2.9), (180 if s < 0 else 0) - 40, 80); c.drawPath(arc, P(RED, 255 * a * on, 'stroke', 11))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 9, y - 42, 18, 54), 8, 8), P(RED, 255 * a * on)); c.drawCircle(x, y + 32, 10, P(RED, 255 * a * on))
    return sk_end(surf)

# ---------------- science graphics
def circuits(T, u, bg):
    """top view of a car: master cylinder feeding TWO independent hydraulic circuits (front pair / rear pair, as Allstate describes).
    one circuit leaks (red fades), the other still squeezes its brakes"""
    img = dim(bg, .35); surf, c = sk_begin(img); cx = W / 2
    body = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - 190, 520, 380, 800), 120, 120)
    c.drawRRect(body, P((40, 50, 65), 230)); c.drawRRect(body, P(GREY, 200, 'stroke', 5))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - 150, 840, 300, 300), 40, 40), P((25, 32, 45), 255))   # cabin
    wheels = [(cx - 215, 760), (cx + 215, 760), (cx - 215, 1180), (cx + 215, 1180)]
    for x, y in wheels: c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 38, y - 80, 76, 160), 18, 18), P((15, 15, 18), 255))
    mc = (cx - 60, 610); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(mc[0] - 50, mc[1] - 30, 100, 60), 14, 14), P(GOLD, 255))
    text(c, 'master cylinder', W / 2, 1385, 34, GOLD, 230)
    leak = clamp((u - .3) * 2.5)
    for k, (col, ws) in enumerate(((BLUE, wheels[:2]), (AMBER, wheels[2:]))):
        a = 255 * (1 - .8 * leak) if k == 1 else 255
        grow = eout(u * 2.2 - k * .2)
        for x, y in ws:
            pth = skia.Path(); pth.moveTo(*mc); mx = (mc[0] + x) / 2
            pth.cubicTo(mx, mc[1] + (y - mc[1]) * .2, x, mc[1] + (y - mc[1]) * .5, x, y)
            p = P(col, a, 'stroke', 12)
            if k == 1 and leak > 0: p.setPathEffect(skia.DashPathEffect.Make([30, 18], (-T * 120) % 48))
            c.save(); c.clipRect(skia.Rect.MakeXYWH(0, 0, W, mc[1] + (1200 - mc[1]) * grow + 40)); c.drawPath(pth, p); c.restore()
            if k == 0 or leak < .5: c.drawCircle(x, y, 26 + 6 * math.sin(T * 10), P(col, a, 'stroke', 7))
    if leak > 0:
        for j in range(6):   # leaking drips
            ph = (T * 1.3 + j / 6) % 1; c.drawCircle(cx + 120 + 10 * j, 1250 + 160 * ph, 9, P(AMBER, 220 * (1 - ph) * leak))
        text(c, 'circuit 2 fails', W / 2, 1450, 52, AMBER, 255 * leak)
    text(c, 'circuit 1 still brakes', W / 2, 470, 52, BLUE, 255 * clamp(u * 3))
    return sk_end(surf)

def gauge(T, u, bg, kind='pump'):
    """kind='pump': brake pressure climbs in steps with each pump (brakes failed). kind='vacuum': power-brake vacuum reserve drains with each pump"""
    img = dim(bg, .4); surf, c = sk_begin(img)
    cx, cy, R = W / 2, 820, 250; pumps = int(clamp(u * 1.05) * 5)
    ph = (u * 1.05 * 5) % 1
    if kind == 'pump': v = min(1, .12 + .16 * pumps + .16 * eout(ph * 2.5)) * .8
    else: v = max(.05, 1 - .2 * pumps - .2 * eout(ph * 2.5))
    c.drawCircle(cx, cy, R + 24, P((14, 20, 30), 225)); c.drawCircle(cx, cy, R + 24, P(GREY, 160, 'stroke', 4))
    arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), 150, 240); c.drawPath(arc, P((60, 70, 90), 255, 'stroke', 30))
    col = GREEN if (kind == 'pump') else (GREEN if v > .5 else (GOLD if v > .25 else RED))
    arc2 = skia.Path(); arc2.addArc(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), 150, 240 * v); c.drawPath(arc2, P(col, 255, 'stroke', 30))
    a = math.radians(150 + 240 * v); c.drawLine(cx, cy, cx + math.cos(a) * (R - 40), cy + math.sin(a) * (R - 40), P(WHITE, 255, 'stroke', 10)); c.drawCircle(cx, cy, 20, P(WHITE))
    text(c, 'BRAKE PRESSURE' if kind == 'pump' else 'VACUUM BOOST', cx, cy + 140, 54, WHITE)
    text(c, f'pumps: {pumps}', cx, cy + 210, 46, GOLD if kind == 'pump' else RED)
    return sk_end(surf)

def gears(T, u, bg):
    """automatic shifted down manually: D -> 3 -> 2, speedometer needle easing back (engine braking)"""
    img = dim(bg, .45); surf, c = sk_begin(img)
    labs = ['D', '3', '2']; cur = min(2, int(clamp(u * 1.2) * 3))
    for k, l in enumerate(labs):
        x = W / 2 + (k - 1) * 230; on = k == cur
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 85, 560, 170, 170), 30, 30), P(GOLD if on else (40, 50, 65), 255 if on else 220))
        text(c, l, x, 690, 120, (20, 20, 20) if on else WHITE)
        if k < 2: text(c, '>', x + 115, 680, 70, GREY)
    cx, cy, R = W / 2, 1040, 210; v = 1 - .45 * eout(u * 1.1)
    arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), 180, 180); c.drawPath(arc, P((60, 70, 90), 255, 'stroke', 22))
    a = math.radians(180 + 180 * v); c.drawLine(cx, cy, cx + math.cos(a) * (R - 25), cy + math.sin(a) * (R - 25), P(RED, 255, 'stroke', 10)); c.drawCircle(cx, cy, 18, P(RED))
    text(c, 'engine braking', cx, cy + 90, 52, GREEN, 255 * clamp(u * 2.5))
    return sk_end(surf)

def topspin(T, u, bg):
    """top-down: parking brake yanked = rear wheels lock, the car spins; eased on = straight stop"""
    img = dim(bg, .35); surf, c = sk_begin(img)
    for k, (lab, col) in enumerate((('YANKED', RED), ('EASED ON', GREEN))):
        x0 = 150 + k * 470; w = 310
        c.drawRect(skia.Rect.MakeXYWH(x0, 470, w, 1000), P((30, 33, 40), 235))
        for j in range(8): c.drawRect(skia.Rect.MakeXYWH(x0 + w / 2 - 5, 480 + j * 125 + (T * 300) % 125 * 0, 10, 60), P(GOLD, 160))
        t = clamp(u * 1.2); y = 1330 - 700 * eout(t) * (1 if k else .85)
        ang = (0 if k else 200 * eout(clamp((t - .25) * 1.6)))
        c.save(); c.translate(x0 + w / 2 + (0 if k else 60 * math.sin(ang / 57)), y); c.rotate(ang)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-50, -95, 100, 190), 30, 30), P((210, 40, 35), 255))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-38, -40, 76, 80), 14, 14), P((30, 40, 55), 255)); c.restore()
        text(c, lab, x0 + w / 2, 440, 54, col)
    return sk_end(surf)

def tach(T, u, bg):
    img = bg; surf, c = sk_begin(img); cx, cy, R = W / 2, 860, 250; v = .15 + .8 * eout(u * 1.6) + .02 * math.sin(T * 40)
    c.drawCircle(cx, cy, R + 24, P((14, 20, 30), 215))
    arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), 150, 240); c.drawPath(arc, P((60, 70, 90), 255, 'stroke', 26))
    red = skia.Path(); red.addArc(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), 150 + 240 * .8, 240 * .2); c.drawPath(red, P(RED, 255, 'stroke', 26))
    for k in range(9):
        a = math.radians(150 + 240 * k / 8); text(c, str(k), cx + math.cos(a) * (R - 70), cy + math.sin(a) * (R - 70) + 16, 42, WHITE, 220)
    a = math.radians(150 + 240 * v); c.drawLine(cx, cy, cx + math.cos(a) * (R - 35), cy + math.sin(a) * (R - 35), P(AMBER, 255, 'stroke', 10)); c.drawCircle(cx, cy, 20, P(AMBER))
    text(c, 'RPM x1000', cx, cy + 150, 44, WHITE, 220)
    return sk_end(surf)

def drivetrain(T, u, bg):
    """engine -> transmission -> wheels. In N the link opens: the engine races, the wheels are free"""
    img = dim(bg, .38); surf, c = sk_begin(img); y = 880; op = eout(clamp((u - .2) * 2.5))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(110, y - 130, 260, 260), 30, 30), P((80, 60, 50), 255)); text(c, 'ENGINE', 240, y - 160, 50, AMBER)
    sp = T * (12 + 20 * op)
    for k in range(6):   # spinning crank marker
        a = sp + k * math.pi / 3; c.drawLine(240, y, 240 + math.cos(a) * 90, y + math.sin(a) * 90, P(AMBER, 230, 'stroke', 10))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(450, y - 90, 180, 180), 26, 26), P((50, 60, 80), 255)); text(c, 'N' if op > .5 else 'D', 540, y + 30, 90, GOLD if op > .5 else WHITE)
    c.drawLine(370, y, 450, y, P(GREY, 255, 'stroke', 22))
    gap = 70 * op; c.drawLine(630, y, 700, y, P(GREY, 255, 'stroke', 22)); c.drawLine(700 + gap, y, 820, y, P(GREY, 255, 'stroke', 22))
    if op > .5: text(c, 'disconnected', 700 + gap / 2, y - 60, 40, RED, 255 * clamp((op - .5) * 3))
    wa = T * (10 * (1 - op) + 1.5 * op)
    c.drawCircle(900, y, 110, P((20, 20, 24), 255)); c.drawCircle(900, y, 110, P(GREY, 255, 'stroke', 8))
    for k in range(5): a = wa + k * 2 * math.pi / 5; c.drawLine(900, y, 900 + math.cos(a) * 80, y + math.sin(a) * 80, P(GREY, 255, 'stroke', 9))
    text(c, 'WHEELS', 900, y - 140, 50, WHITE)
    text(c, 'engine no longer pushes', W / 2, y + 260, 54, GREEN, 255 * clamp((op - .6) * 3))
    return sk_end(surf)

def holdring(T, u, bg, secs=3.0, t0=.5):
    """press-and-hold progress ring around the start button: 3 seconds"""
    img = bg; surf, c = sk_begin(img); t = clamp((T - t0) / secs); cx, cy, R = W / 2, H * .5, 500
    arc = skia.Path(); arc.addArc(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), -90, 360 * t); c.drawPath(arc, P(GOLD, 255, 'stroke', 22))
    c.drawPath(arc, P(GOLD, 110, 'stroke', 50, blur=16))
    text(c, f'{min(3.0, t * secs):.1f} s', cx, cy + R + 120, 90, GOLD)
    return sk_end(surf)

def tug(T, u, bg):
    """the surprise: brake force vs engine push on the same car (Edmunds/Car and Driver: the brakes won)"""
    img = dim(bg, .38); surf, c = sk_begin(img); y = 900; t = eout(u * 1.3); shift = -140 * t + 8 * math.sin(T * 25) * (1 - t)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(W / 2 - 120 + shift, y - 70, 240, 140), 40, 40), P((210, 40, 35), 255))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(W / 2 - 60 + shift, y - 55, 120, 110), 20, 20), P((30, 40, 55), 255))
    for s, lab, col, L in ((1, 'ENGINE', AMBER, 220 - 60 * t), (-1, 'BRAKES', GREEN, 220 + 120 * t)):
        x0 = W / 2 + shift + s * 130
        pth = skia.Path(); pth.moveTo(x0, y - 28); pth.lineTo(x0 + s * L, y - 28); pth.lineTo(x0 + s * L, y - 60); pth.lineTo(x0 + s * (L + 70), y); pth.lineTo(x0 + s * L, y + 60); pth.lineTo(x0 + s * L, y + 28); pth.lineTo(x0, y + 28); pth.close()
        c.drawPath(pth, P(col, 240))
        text(c, lab, W / 2 + s * 330, y - 110, 56, col)
    text(c, 'BRAKES WIN', W / 2, y + 230, 90, GOLD, 255 * clamp((u - .45) * 3))
    return sk_end(surf)

def distbars(T, u, bg, rows, scale_ft, title, sub=None):
    """true-scale stopping distances (feet): bars grow left->right, same scale within a chart"""
    img = dim(bg, .35); surf, c = sk_begin(img); x0, x1 = 90, 990; pxft = (x1 - x0) / scale_ft
    text(c, title, W / 2, 470, 54, WHITE)
    if sub: text(c, sub, W / 2, 530, 38, GREY)
    for k, (lab, ft, col) in enumerate(rows):
        y = 620 + k * 200; g = eout(u * 1.6 - k * .25)
        text(c, lab, x0, y - 22, 46, WHITE, 255 * clamp(u * 4 - k), 'l')
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, y, x1 - x0, 76), 38, 38), P((30, 40, 55), 200))
        bw = max(76, ft * pxft * g); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, y, bw, 76), 38, 38), P(col, 240))
        val = f'{ft * g:.1f} ft' if ft % 1 else f'{ft * g:.0f} ft'
        text(c, val, x0 + bw - 24, y + 56, 46, (20, 20, 20), 255 * clamp(g * 3 - 1), 'r')
    return sk_end(surf)

def field(T, u, bg):
    """a 100-yard (300 ft) football field to scale, the 149-ft stop drawn on it: half the field"""
    img = dim(bg, .35); surf, c = sk_begin(img); x0, x1, y0, y1 = 120, 960, 560, 1180   # field drawn sideways-free: length along x
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), P((30, 110, 55), 240))
    for k in range(11):
        x = x0 + (x1 - x0) * k / 10; c.drawLine(x, y0, x, y1, P(WHITE, 200, 'stroke', 5 if k in (0, 5, 10) else 3))
    text(c, '100 YARDS = 300 FT', W / 2, y0 - 40, 50, WHITE)
    g = eout(u * 1.4); xs = x0 + (x1 - x0) * 148.8 / 300 * g
    c.drawLine(x0, (y0 + y1) / 2, xs, (y0 + y1) / 2, P(GOLD, 255, 'stroke', 18)); c.drawCircle(xs, (y0 + y1) / 2, 26, P(GOLD))
    text(c, f'{148.8 * g:.0f} ft', xs, (y0 + y1) / 2 - 50, 60, GOLD)
    text(c, 'about HALF', W / 2, y1 + 110, 70, GOLD, 255 * clamp((u - .55) * 4))
    return sk_end(surf)

# ---------------- scene table
FR_LIGHTS = [(.36, .61), (.58, .61)]
def shots():
    def front(T, u, z0, z1, c0=(.47, .58), c1=(.47, .6), sh=1.0):
        img = kb('front', u, z0, z1, c0, c1, sh, T); t = ease(u); z = z0 + (z1 - z0) * t; cx = c0[0] + (c1[0] - c0[0]) * t; cy = c0[1] + (c1[1] - c0[1]) * t
        pts = [(W / 2 + (px - cx) * W * z, H / 2 + (py - cy) * H * z) for px, py in FR_LIGHTS]
        return streaks(flare(img, pts, T), T, (.45, .55), .8, 1.4)
    def rear(T, u, z0, z1, c0=(.5, .55), c1=(.5, .55), sh=.6, k=1.0): return streaks(kb('rear', u, z0, z1, c0, c1, sh, T), T, (.5, .42), .7 * k)
    def ib(T, u, z0=1.0, z1=1.08, sh=.5, rot=0.0): return streaks(kb('int_back', u, z0, z1, (.5, .5), (.5, .48), sh, T, rot), T, (.5, .4), .5, 1.2)
    def cu(name, T, u, z0=1.0, z1=1.1, sh=.6, c=(.5, .45)): return kb(name, u, z0, z1, c, c, sh, T)
    def ped(name, T, u, z0, z1, c0=(.5, .5), c1=(.5, .5), sh=0.0): return kb(name, u, z0, z1, c0, c1, sh, T)
    def ab(T, u, dimside=None):
        a = alarm(rear(T, u, 1.1, 1.18), T, .6); b = front(T, u, 1.05, 1.12)
        return split(a, b, dimside=dimside)
    return {
     0: [(0, lambda T, u: alarm(front(T, u, 1.25, 1.55, (.47, .6), (.47, .62), 1.4), T, .5)),
         (.95, lambda T, u: alarm(cu('cu_leo', T, u, 1.15, 1.3, 1.2), T, .6))],
     1: [(0, lambda T, u: rear(T, u, 1.0, 1.15)), (1.7, lambda T, u: ab(T, u))],
     2: [(0, lambda T, u: ab(T, u)), (1.9, lambda T, u: ib(T, u, 1.0, 1.1, .8))],
     3: [(0, lambda T, u: cu('cu_leo', T, u, 1.05, 1.2, .9)),
         (1.7, lambda T, u: brake_lamp(ped('pedals', T, u, 1.25, 1.5, (.42, .55), (.42, .6), .3), W * .72, 400, T))],
     4: [(0, lambda T, u: circuits(T, u, rear(T, u, 1.0, 1.05))), (3.4, lambda T, u: rear(T, u, 1.15, 1.3, (.5, .58), (.5, .6), .5))],
     5: [(0, lambda T, u: ped('pedals', T, u, 1.3 + .08 * abs(math.sin(T * 7)), 1.35 + .08 * abs(math.sin(T * 7)), (.42, .58), (.42, .58), .2)),
         (1.3, lambda T, u: gauge(T, u, rear(T, u, 1.0, 1.05), 'pump'))],
     6: [(0, lambda T, u: kb('shifter', u, 1.0, 1.25, (.5, .5), (.52, .55))), (1.5, lambda T, u: gears(T, u, rear(T, u, 1.05, 1.1)))],
     7: [(0, lambda T, u: kb('handbrake', u, 1.0, 1.2, (.5, .5), (.55, .5))), (1.8, lambda T, u: topspin(T, u, rear(T, u, 1.0, 1.05)))],
     8: [(0, lambda T, u: ib(T, u, 1.0, 1.08, .3, 2.5 * math.sin(T * 1.6))), (1.6, lambda T, u: blink(cu('cu_kai', T, u, 1.05, 1.15, .3), T, [(W * .2, H * .3), (W * .85, H * .25)]))],
     9: [(0, lambda T, u: rear(T, u, 1.1, 1.3, (.5, .55), (.56, .55))),
         (1.7, lambda T, u: sparks(kb('scrape', u, 1.05, 1.2, (.5, .5), (.48, .5), .8, T), T, W * .48, H * .55))],
     10: [(0, lambda T, u: ring(ped('pedals_mat', T, u, 1.2, 1.4, (.66, .55), (.68, .55)), W * .5, H * .52, 250, T, GOLD, clamp(T * 2), 'FLOOR MAT', H * .34)),
          (2.0, lambda T, u: tach(T, u, front(T, u, 1.1, 1.2, sh=1.6)))],
     11: [(0, lambda T, u: ped('pedals', T, u, 1.4, 1.55, (.4, .6), (.4, .63), .4)), (2.0, lambda T, u: cu('cu_leo', T, u, 1.2, 1.35, 1.0))],
     12: [(0, lambda T, u: gauge(T, u, ped('pedals', T, u, 1.1, 1.15), 'vacuum')),
          (2.2, lambda T, u: xmark(ped('pedals', T, u, 1.35 + .07 * abs(math.sin(T * 7)), 1.4, (.42, .58), (.42, .58)), W / 2, H * .38, 140, 1.0, 'NO PUMPING'))],
     13: [(0, lambda T, u: ring(kb('shifter', u, 1.25, 1.5, (.55, .55), (.6, .58)), W * .62, H * .52, 120, T, AMBER, clamp(T * 2))),
          (1.9, lambda T, u: drivetrain(T, u, front(T, u, 1.0, 1.05, sh=.8)))],
     14: [(0, lambda T, u: holdring(T, u, kb('button', u, 1.0, 1.12), 3.0, .6)), (3.7, lambda T, u: dim(ib(T, u, 1.05, 1.0, .2), .75))],
     15: [(0, lambda T, u: xmark(kb('key', u, 1.0, 1.15, (.5, .5), (.55, .55)), W * .56, H * .44, 170, clamp(T * 3), 'DON\'T PULL IT OUT')),
          (1.9, lambda T, u: cu('cu_kai', T, u, 1.1, 1.25, .4))],
     16: [(0, lambda T, u: front(T, u, 1.0, 1.25, sh=.8)), (1.5, lambda T, u: tug(T, u, rear(T, u, 1.0, 1.05)))],
     17: [(0, lambda T, u: tach(T, u, front(T, u, 1.05, 1.15, sh=.7))), (2.6, lambda T, u: flare(rear(T, u, 1.0, 1.2, (.5, .58), (.5, .6), .5, k=1 - .7 * u), [(W * .37, H * .63), (W * .58, H * .63)], T, .8, (60, 60, 255)))],
     18: [(0, lambda T, u: distbars(T, u, rear(T, u, 1.0, 1.04, k=.3), [('Gas floored, still in Drive', 148.8, RED)], 160, 'EDMUNDS: 60 mph to 0')),
          (2.3, lambda T, u: field(T, u, rear(T, u, 1.04, 1.08, k=.2)))],
     19: [(0, lambda T, u: distbars(T, u, rear(T, u, 1.0, 1.04, k=.2), [('Normal braking', 119.9, GREEN), ('Gas floored, in Drive', 148.8, RED), ('Gas floored, in Neutral', 120.5, AMBER)], 160, 'EDMUNDS: 60 mph to 0', '2010 Toyota Camry V6')),
          (3.1, lambda T, u: distbars(T, u, rear(T, u, 1.04, 1.08, k=.2), [('Normal braking', 174, GREEN), ('Gas floored', 190, RED)], 200, 'CAR AND DRIVER: 70 mph to 0', 'Camry V6 (+16 ft)'))],
     20: [(0, lambda T, u: ab(T, u, dimside=None if T < 1.0 else 'a')), (2.3, lambda T, u: blink(kb('shoulder', u, 1.0, 1.12, (.55, .5), (.6, .5)), T, [(W * .62, H * .53), (W * .9, H * .55)]))],
     21: [(0, lambda T, u: blink(kb('shoulder', u, 1.12, 1.25, (.6, .5), (.62, .52)), T, [(W * .62, H * .53), (W * .9, H * .55)])),
          (1.8, lambda T, u: ib(T, u, 1.0, 1.1, .6)), (3.0, lambda T, u: alarm(front(T, u * .3, 1.25, 1.55, (.47, .6), (.47, .62), 1.4), T, .5 * u))],   # ends on the hook frame: loop
    }[idx]

CH = {'a': 'Brakes fail', 'b': 'Gas pedal stuck'}
def choice(**kw): return dict({'type': 'choice', 'a': CH['a'], 'b': CH['b'], 'instant': True}, **kw)
OV = {
 0: [{'type': 'hook', 'text': 'NO BRAKES|OR STUCK GAS?', 'y': .11}],
 1: [choice(instant=False, **{'from': .3})],
 2: [choice(), {'type': 'prompt', 'text': 'Comment A or B', 'pos': [.5, .3], 'from': .1}, {'type': 'countdown', 'secs': 3, 'pos': [.5, .5]}],
 3: [choice(), {'type': 'label', 'text': 'A: PEDAL TO THE FLOOR', 'color': [255, 120, 100], 'pos': [.5, .82], 'from': .3}],
 4: [choice(), {'type': 'badge', 'value': '2', 'unit': 'separate brake circuits', 'pos': [.5, .82], 'from': 1.0}],
 5: [choice(), {'type': 'label', 'text': 'PUMP IT HARD', 'color': [255, 222, 40], 'pos': [.5, .25], 'from': .3}],
 6: [choice(), {'type': 'label', 'text': 'SHIFT DOWN', 'color': [255, 222, 40], 'pos': [.5, .25], 'from': .3}],
 7: [choice(), {'type': 'label', 'text': 'PARKING BRAKE: EASE IT ON', 'color': [255, 222, 40], 'pos': [.5, .82], 'from': .3}],
 8: [choice(), {'type': 'label', 'text': 'ENGINE ON · HAZARDS ON', 'color': [255, 200, 120], 'pos': [.5, .25], 'from': .3}],
 9: [choice(), {'type': 'label', 'text': 'LAST RESORT: SHALLOW ANGLE', 'color': [255, 160, 60], 'pos': [.5, .25], 'from': 1.7}],
 10: [choice(), {'type': 'label', 'text': 'B: GAS PEDAL STUCK', 'color': [120, 200, 255], 'pos': [.5, .82], 'from': 2.0}],
 11: [choice(), {'type': 'label', 'text': 'FIRM + STEADY', 'color': [120, 255, 160], 'pos': [.5, .25], 'from': .3}],
 12: [choice()],
 13: [choice(), {'type': 'label', 'text': 'SHIFT TO NEUTRAL', 'color': [255, 222, 40], 'pos': [.5, .25], 'from': .3}],
 14: [choice(), {'type': 'label', 'text': 'HOLD, DON\'T TAP', 'color': [255, 222, 40], 'pos': [.5, .25], 'from': .4}],
 15: [choice(), {'type': 'label', 'text': 'STEERING CAN LOCK', 'color': [255, 120, 100], 'pos': [.5, .82], 'from': 1.9}],
 16: [choice()],
 17: [choice(), {'type': 'datestamp', 'text': 'Edmunds test · March 2010', 'y': .2, 'from': .2}, {'type': 'badge', 'value': '60 mph', 'unit': 'gas floored', 'pos': [.5, .82], 'from': .6}],
 18: [choice()],
 19: [choice()],
 20: [choice(win='b', **{'from': 1.0}), {'type': 'prompt', 'text': 'Stuck gas wins: B', 'pos': [.5, .3], 'from': 1.6}],
 21: [{'type': 'cta', 'text': 'FOLLOW FOR MORE WOULD YOU RATHERS'}],
}[idx]

if __name__ == '__main__':
    out = f'{ROOT}/s{idx}'; os.makedirs(out, exist_ok=True)
    SH = shots(); bounds = [s for s, _ in SH] + [D + PAD]
    only = [int(a) for a in sys.argv[2:]]
    for f in (only or range(1, NF + 1)):
        T = (f - 1) / FPS - .35          # compose samples scene time T + XF; frame 1 = .35 s before the line starts
        Tc = max(T, 0); k = max(j for j in range(len(SH)) if SH[j][0] <= Tc or j == 0)
        t0, t1 = bounds[k], bounds[k + 1]; u = (Tc - t0) / max(t1 - t0, .1)
        img = SH[k][1](T - t0 + (.35 if k == 0 else 0), u)
        cv2.imwrite(f'{out}/f_{f:04d}.png', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    json.dump({'frames': NF, 'overlays': OV}, open(f'{out}/meta.json', 'w'))
    print('scene', idx, NF)
