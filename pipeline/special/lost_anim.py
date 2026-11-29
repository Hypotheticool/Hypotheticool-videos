"""Animate every scene of "Leo got lost in the woods after dark" over its Cycles plates (2D camera moves, cuts, beams, breath, diagrams).
python3 lost_anim.py <scene> [still_times...]  ->  lost/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/lost'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 110, 90)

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
def plate(name):
    """load a plate, upscale, and grade it into the video's palette: deep teal shadows, warm highlights, a touch darker"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32); lum = im.mean(2, keepdims=True) / 255
        im = im * .86 + (1 - lum) * np.float32([26, 14, 0]) * .9 - 4     # BGR: teal into the shadows
        im = im * (.92 + .08 * lum) * VIGM
        PL[name] = np.clip(im, 0, 255)
    return PL[name]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=3.0):
    a = amp * math.exp(-t * decay)
    if a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def shiver(img, T, amp=3): return shift(img, amp * math.sin(T * 90), amp * .6 * math.cos(T * 77))
def talk(t, amp=.006): return 1 + amp * (math.sin(t * 17) * .6 + math.sin(t * 11) * .4)


MOT = np.random.default_rng(7).random((160, 4))
def motes(img, T, k=1.0, warm=False):
    """mist / dust specks drifting slowly through the light (always some motion on screen)"""
    if k <= 0: return img
    lay = np.zeros_like(img); col = (170, 210, 255) if warm else (255, 225, 200)   # BGR
    for x, y, s, b in MOT:
        px = int((x * W + math.sin(T * .5 + y * 9) * 40 + T * 9) % W); py = int((y * H - T * 14 * (.3 + s)) % H)
        r = 1 + int(s * s * 4); v = (.25 + .5 * b) * k
        cv2.circle(lay, (px, py), r, tuple(c_ * v for c_ in col), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.4)

def ptalk(name, t, u, z0, z1, c0=(.5, .5), c1=(.5, .5), amp=.007, mk=.8):
    img = kb(name, u, z0, z1, c0, c1)
    img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, talk(t, amp)), (W, H), borderMode=cv2.BORDER_REFLECT)
    return motes(img, t, mk)

def whip(img, t, dur=.12, vertical=False):
    if t >= dur: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)

def flash(img, t, k=220, decay=7): return img + k * math.exp(-max(t, 0) * decay)
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img
def grade(img, mul=(1, 1, 1), add=0.0): return img * np.float32(mul)[None, None, :] + add

def sk(img, fn):
    a = np.clip(img, 0, 255).astype(np.uint8); bgra = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    s = skia.Surface(W, H); c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0)
    fn(c); return s.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def blank(): return np.zeros((H, W, 3), np.float32)

def font(sz): return skia.Font(E.TF, sz)
def text(c, s, x, y, sz, col=(255, 255, 255), a=1.0, center=True):
    f = font(sz); w = f.measureText(s) if center else 0
    c.drawString(s, x - w / 2, y, f, E.P(E.C(0, 0, 0, 200 * a), 'stroke', max(6, sz // 8)))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*col, 255 * a)))

def breath(img, T, x, y, k=1.0, fast=False):
    per = .5 if fast else 1.4
    def f(c):
        for j in range(3):
            age = ((T / per + j / 3) % 1.0); r = 25 + 120 * age; a = (1 - age) ** 1.5 * .4 * k
            c.drawCircle(W * x + 40 * age + 15 * math.sin(T * 3 + j), H * y - 90 * age, r, E.P(E.C(220, 230, 245, 255 * a), blur=r * .45))
    return sk(img, f)

def beam(img, T, x, y, ang, k=1.0, length=1.3, spread=.16):
    """a warm flashlight cone from (x, y) toward angle ang (radians, 0 = right), flickering slightly as the hand moves"""
    def f(c):
        a = ang + .05 * math.sin(T * 2.3) + .02 * math.sin(T * 7.1); L_ = length * H
        for j, (sp, al) in enumerate(((spread, 34), (spread * .55, 46), (spread * .25, 60))):
            pth = skia.Path(); pth.moveTo(W * x, H * y)
            pth.lineTo(W * x + math.cos(a - sp) * L_, H * y + math.sin(a - sp) * L_); pth.lineTo(W * x + math.cos(a + sp) * L_, H * y + math.sin(a + sp) * L_); pth.close()
            c.drawPath(pth, E.P(E.C(255, 215, 160, al * k), blur=30 + 20 * j, add=True))
        E.glow(c, W * x, H * y, 60, (255, 230, 190), .9 * k)
    return sk(img, f)

def sar_beams(img, T, k=1.0):
    """searchers' flashlights sweeping between the trees"""
    def f(c):
        for j, (x0, y0, ph) in enumerate(((.2, .5, 0), (.55, .47, 2), (.85, .52, 4))):
            a = math.pi / 2 + .5 * math.sin(T * .9 + ph); L_ = H * .7
            pth = skia.Path(); pth.moveTo(W * x0, H * y0)
            pth.lineTo(W * x0 + math.cos(a - .12) * L_, H * y0 + math.sin(a - .12) * L_); pth.lineTo(W * x0 + math.cos(a + .12) * L_, H * y0 + math.sin(a + .12) * L_); pth.close()
            c.drawPath(pth, E.P(E.C(255, 220, 165, 40 * k), blur=34, add=True)); E.glow(c, W * x0, H * y0, 45, (255, 235, 200), .9 * k)
    return sk(img, f)

# ---------------------------------------------------------------- 2D cards / diagrams
def bg_card(name, u, z=1.15, dark=.35, s=10): return blur(kb(name, u, z, z + .06), s) * dark

def sunset_card(T, u):
    """the sun sinking behind a ridge of pines, sky going from orange to navy; a 'sunset' clock"""
    def f(c):
        top = E.linear((0, 0), (0, H * .62), [E.C(20, 28, 60), E.C(150, 80, 60), E.C(255, 150, 70)], [0, .6, 1])
        c.drawRect(skia.Rect.MakeWH(W, H), E.P(shader=top))
        sy = H * (.47 + .1 * ease(u)); E.glow(c, W * .5, sy, 260, (255, 170, 90), .8 * (1 - .5 * u))
        c.drawCircle(W * .5, sy, 90, E.P(E.C(255, 210, 140)))
        for k in range(16):   # pine silhouettes
            x = k * W / 15 - 30; hgt = 220 + 120 * ((k * 37) % 5) / 4
            p = skia.Path(); p.moveTo(x, H * .62 - hgt); p.lineTo(x - 70, H * .62); p.lineTo(x + 70, H * .62); p.close(); c.drawPath(p, E.P(E.C(6, 10, 14)))
        c.drawRect(skia.Rect.MakeLTRB(0, H * .62, W, H), E.P(E.C(6, 10, 14)))
        c.drawRect(skia.Rect.MakeWH(W, H), E.P(E.C(5, 10, 30, 160 * ease(u))))
        text(c, 'NEW YORK, NOV 29:', W / 2, H * .74, 52, (200, 210, 230)); text(c, 'SUNSET ≈ 4:30 PM', W / 2, H * .79, 72, YEL)
    return motes(sk(blank(), f), T, .4)

STOPW = [('S', 'STOP'), ('T', 'THINK'), ('O', 'OBSERVE'), ('P', 'PLAN')]
def stop_card(T, act, base='lost_wide', u=0.0):
    img = bg_card(base, u)
    def f(c):
        for k, (L_, word) in enumerate(STOPW):
            on = clamp(act - k); a = .25 + .75 * on; y = H * (.2 + k * .115)
            c.drawRoundRect(skia.Rect.MakeXYWH(W * .14, y, 170, 170), 26, 26, E.P(E.C(200, 30, 30, 255 * a)))
            c.drawRoundRect(skia.Rect.MakeXYWH(W * .14, y, 170, 170), 26, 26, E.P(E.C(255, 255, 255, 255 * a), 'stroke', 6))
            text(c, L_, W * .14 + 85, y + 125, 120, (255, 255, 255), a)
            text(c, word, W * .62, y + 115, 84, YEL if on >= 1 else (255, 255, 255), a)
    return motes(sk(img, f), T, .5)

def thermo_air(T, u, fridge=0.0):
    """air thermometer (°F) sliding down to 40 °F; then a fridge next to it, also ~40 °F"""
    v = 70 - 30 * eout(clamp(u))
    def f(c):
        c.clear(E.C(8, 14, 22))
        x = W * (.5 - .2 * ease(fridge)); top = H * .14; bot = H * .5
        def yv(tf): return bot - (tf - 0) / 80 * (bot - top)
        c.drawRoundRect(skia.Rect.MakeLTRB(x - 46, top - 30, x + 46, bot + 40), 46, 46, E.P(E.C(210, 225, 235, 60)))
        c.drawCircle(x, bot + 70, 90, E.P(E.C(90, 180, 255))); c.drawRect(skia.Rect.MakeLTRB(x - 26, yv(v), x + 26, bot + 40), E.P(E.C(90, 180, 255)))
        for tf in range(0, 81, 10):
            c.drawLine(x + 60, yv(tf), x + 100, yv(tf), E.P(E.C(200, 210, 220), 'stroke', 4)); text(c, f'{tf}', x + 150, yv(tf) + 14, 38, (200, 210, 220))
        c.drawLine(x - 90, yv(32), x + 60, yv(32), E.P(E.C(150, 200, 255, 160), 'stroke', 3)); text(c, 'FREEZING 32°F', max(x - 250, 175), yv(32) + 16, 44, (150, 200, 255))
        text(c, f'{v:.0f}°F', x, bot + 250, 110, (130, 200, 255))
        if fridge > 0:   # a simple fridge, door ajar, cold glow
            a = ease(fridge); fx = W * .74; fy = H * .17
            c.drawRoundRect(skia.Rect.MakeXYWH(fx - 130, fy, 260, 560), 24, 24, E.P(E.C(220, 228, 235, 255 * a)))
            c.drawLine(fx - 130, fy + 190, fx + 130, fy + 190, E.P(E.C(140, 150, 160, 255 * a), 'stroke', 6))
            c.drawRoundRect(skia.Rect.MakeXYWH(fx + 90, fy + 40, 14, 110), 7, 7, E.P(E.C(120, 130, 140, 255 * a)))
            c.drawRoundRect(skia.Rect.MakeXYWH(fx + 90, fy + 230, 14, 160), 7, 7, E.P(E.C(120, 130, 140, 255 * a)))
            E.glow(c, fx, fy + 300, 220, (170, 220, 255), .4 * a)
            text(c, '≈ 40°F', fx, fy + 650, 80, (130, 200, 255), a); text(c, 'YOUR FRIDGE', fx, fy + 720, 44, WHITE, a)
    return motes(sk(blank(), f), T, .3)

def silhouette(c, x, y, s, skin=None, core=None, a=1.0):
    """simple person outline: head + rounded body + limbs (for the body-temperature diagrams)"""
    col = skin or (60, 80, 100)
    c.drawCircle(x, y - 330 * s, 95 * s, E.P(E.C(*col, 255 * a)))
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 130 * s, y - 220 * s, 260 * s, 380 * s), 90 * s, 90 * s, E.P(E.C(*col, 255 * a)))
    for sx in (-1, 1):
        c.drawLine(x + sx * 120 * s, y - 170 * s, x + sx * 200 * s, y + 80 * s, E.P(E.C(*col, 255 * a), 'stroke', 60 * s))
        c.drawLine(x + sx * 60 * s, y + 140 * s, x + sx * 80 * s, y + 470 * s, E.P(E.C(*col, 255 * a), 'stroke', 70 * s))
    if core: c.drawOval(skia.Rect.MakeXYWH(x - 85 * s, y - 170 * s, 170 * s, 260 * s), E.P(E.C(*core, 255 * a), blur=18 * s))

def core_card(T, u):
    """core body temperature falling from 98.6 °F toward 95 °F, where it becomes an emergency"""
    v = 98.6 - 3.8 * eout(clamp(u))
    def f(c):
        c.clear(E.C(8, 14, 22))
        silhouette(c, W * .33, H * .45, 1.0, skin=(70, 90, 110), core=(255, 120, 70) if v > 95 else (90, 170, 255))
        x = W * .76; top = H * .18; bot = H * .58
        def yv(tf): return bot - (tf - 90) / 12 * (bot - top)
        c.drawRoundRect(skia.Rect.MakeLTRB(x - 40, top - 30, x + 40, bot + 30), 40, 40, E.P(E.C(210, 225, 235, 60)))
        colr = (255, 120, 70) if v > 95.05 else (255, 80, 70)
        c.drawRect(skia.Rect.MakeLTRB(x - 22, yv(v), x + 22, bot + 30), E.P(E.C(*colr)))
        c.drawLine(x - 120, yv(98.6), x + 60, yv(98.6), E.P(E.C(150, 230, 160), 'stroke', 4)); text(c, 'NORMAL 98.6°F', x - 60, yv(98.6) - 24, 50, (150, 230, 160))
        c.drawLine(x - 120, yv(95), x + 60, yv(95), E.P(E.C(255, 90, 80), 'stroke', 5)); text(c, '95°F', x + 120, yv(95) + 18, 60, RED)
        text(c, f'CORE {v:.1f}°F' if v > 95.05 else 'CORE BELOW 95°F', W / 2, H * .7, 84, WHITE)
        if v <= 95.05: text(c, 'EMERGENCY · GET HELP', W / 2, H * .76, 60, RED, clamp((u - .85) * 8))
    return sk(blank(), f)

def undress_card(T, u, jacket=0.0):
    """paradoxical undressing: the skin feels hot (red glow) while the core is dangerously cold (blue); a jacket thrown off"""
    def f(c):
        c.clear(E.C(8, 12, 20))
        hot = .5 + .5 * math.sin(T * 5)
        silhouette(c, W * .5, H * .44, 1.05, skin=(int(150 + 80 * hot * ease(u)), 70, 60), core=(80, 160, 255))
        E.glow(c, W * .5, H * .38, 420, (255, 90, 60), .35 * ease(u) * (.7 + .3 * hot))
        text(c, 'FEELS HOT', W * .5, H * .17, 80, RED, clamp(u * 3))
        text(c, 'CORE: DANGEROUSLY COLD', W * .5, H * .69, 56, (130, 200, 255), clamp(u * 3 - 1))
        if jacket > 0:   # a green jacket tossed off, tumbling down to the side
            j = eout(jacket); jx = W * (.55 + .25 * j); jy = H * (.3 + .32 * j)
            c.save(); c.translate(jx, jy); c.rotate(200 * j)
            p = skia.Path(); p.moveTo(-90, -110); p.lineTo(90, -110); p.lineTo(160, 40); p.lineTo(110, 60); p.lineTo(80, -20); p.lineTo(80, 120); p.lineTo(-80, 120)
            p.lineTo(-80, -20); p.lineTo(-110, 60); p.lineTo(-160, 40); p.close(); c.drawPath(p, E.P(E.C(60, 110, 60))); c.drawPath(p, E.P(E.C(20, 40, 20), 'stroke', 5))
            c.drawLine(0, -110, 0, 120, E.P(E.C(200, 200, 200), 'stroke', 4)); c.restore()
    return motes(sk(blank(), f), T, .3)

def rings(img, t, starts, x=.56, y=.4):
    """three whistle blasts: expanding sound rings"""
    def f(c):
        for k, s0 in enumerate(starts):
            age = t - s0
            if age < 0: continue
            for j in range(3):
                a_ = age - j * .12
                if a_ < 0 or a_ > 1.2: continue
                r = 60 + 600 * a_; c.drawCircle(W * x, H * y, r, E.P(E.C(255, 222, 40, 220 * (1 - a_ / 1.2)), 'stroke', 10))
            text(c, str(k + 1), W * (.2 + .3 * k), H * .62, 120, YEL, clamp(age * 4))
    return sk(img, f)

def palomar_card(T, u):
    """stylized night ridge of Palomar Mountain (illustration, not a map): layered pine-covered ridges, stars"""
    def f(c):
        c.clear(E.C(6, 10, 22))
        r = np.random.default_rng(2)
        for k in range(90):
            x, y = r.random() * W, r.random() * H * .45; c.drawCircle(x, y, 1.5 + 2 * r.random(), E.P(E.C(230, 235, 255, 140 + 100 * math.sin(T * 2 + k))))
        for j, (base, amp, col, par) in enumerate(((.42, 200, (48, 64, 98), .3), (.52, 160, (30, 42, 68), .6), (.64, 120, (14, 20, 34), 1.0))):
            rr = np.random.default_rng(j + 5); xs = np.linspace(-W * .3, W * 1.3, 12); ys = H * base - amp * rr.random(12)
            p = skia.Path(); p.moveTo(-W, H * 2); off = par * u * 70
            for x, y in zip(xs, ys): p.lineTo(x + off, y)
            p.lineTo(2 * W, H * 2); p.close(); c.drawPath(p, E.P(E.C(*col)))
            for k in range(18):   # pines along the ridge line
                x = (k * 97 + j * 40) % int(W * 1.2) - W * .1 + off; y = float(np.interp(x - off, xs, ys)) + 30
                s = .5 + .25 * (k % 3); q = skia.Path(); q.moveTo(x, y - 110 * s); q.lineTo(x - 36 * s, y + 10); q.lineTo(x + 36 * s, y + 10); q.close(); c.drawPath(q, E.P(E.C(*[max(0, v - 6) for v in col])))
        E.glow(c, W * .78, H * .12, 70, (220, 230, 255), .8); c.drawCircle(W * .78, H * .12, 34, E.P(E.C(235, 240, 250)))
    return motes(sk(blank(), f), T, .3)

def hug_card(T, u, base='hug'):
    img = bg_card(base, u, dark=.3)
    rules = [('STAY PUT', 'HUG A TREE'), ('KEEP WARM', 'AND DRY'), ('MAKE NOISE', 'A WHISTLE IS BEST')]
    def f(c):
        text(c, 'HUG-A-TREE AND SURVIVE', W / 2, H * .17, 66, YEL, clamp(u * 4))
        for k, (a1, a2) in enumerate(rules):
            a = clamp(u * 4 - 1 - k * .8); y = H * (.24 + k * .12)
            c.drawRoundRect(skia.Rect.MakeXYWH(W * .1, y, W * .8, 170), 26, 26, E.P(E.C(10, 25, 20, 220 * a)))
            c.drawRoundRect(skia.Rect.MakeXYWH(W * .1, y, W * .8, 170), 26, 26, E.P(E.C(120, 220, 150, 255 * a), 'stroke', 5))
            text(c, a1, W / 2, y + 80, 64, WHITE, a); text(c, a2, W / 2, y + 140, 40, (150, 230, 170), a)
    return motes(sk(img, f), T, .4)

# ---------------------------------------------------------------- scenes
def S0(t, T):   # HOOK: dark woods, Kai's flashlight beam swinging, both scared
    img = kb('hook', t / 2.4, 1.18, 1.06, (.5, .5), (.5, .52)) * 1.3 + 4
    img = beam(img, T, .675 - .015 * ease(t / 2.4), .57, math.pi + .1 + .2 * math.sin(T * 1.6), 1.0)
    return motes(shake(img, t, 10, 3), T, 1.0)

def S1(t, T):
    c = wt('sun') - .15
    if t < c: return motes(kb('dusk_wide', t / c, 1.0, 1.1, (.5, .55), (.5, .5)), T, .8)
    u = t - c
    return whip(sunset_card(T, clamp(u / 2.2)), u)

def S2(t, T):
    c = wt('before') - .1
    if t < c: return ptalk('cu_leo_point', t, t / c, 1.02, 1.1, (.5, .45), (.52, .44), .01)
    u = t - c
    return whip(grade(motes(kb('lost_wide', u / 2.2, 1.05, 1.15, (.5, .5), (.42, .5)), T, .8), (1, .95, .9)), u)

def S3(t, T):
    c = wt('If') - .1
    if t < c: return shake(ptalk('cu_kai_stop', t, t / c, 1.0, 1.1, (.5, .46), (.5, .44), .01), t, 6, 3)
    u = t - c
    img = kb('lost_wide', u / 2.5, 1.25, 1.1, (.5, .5), (.5, .52), rot=3 * math.sin(u * 1.5))
    return whip(motes(img, T, .8), u)

def S4(t, T):
    c = wt('STOP') - .1
    if t < c: return motes(kb('hook', t / c, 1.0, 1.08, (.5, .5), (.5, .5)) * .9, T, .8)
    return whip(stop_card(T, 1 * clamp((t - c) / .4), 'lost_wide', t / (D + PAD)), t - c)

def S5(t, T):
    a = [wt('Stop'), wt('think'), wt('observe'), wt('plan')]; s = wt('stay') - .15
    if t < s:
        act = 1 + sum(1 for x in a[1:] if t >= x - .05)
        return stop_card(T, act, 'lost_wide', t / (D + PAD))
    u = t - s
    return whip(motes(kb('sit_tree', u / 2, 1.1, 1.0, (.5, .48), (.5, .5)), T, .8), u)

def S6(t, T):
    c = wt('cold') - .1
    img = kb('sit_tree', t / (D + PAD), 1.0, 1.12, (.5, .5), (.5, .55))
    img = grade(img, (1.0 + .25 * clamp((t - c) * 2), 1.0, 1.0 - .15 * clamp((t - c) * 2)))   # BGR: colder
    return breath(motes(img, T, .9), T, .45, .58, .8 * clamp((t - c) * 2 + .2))

def S7(t, T):
    c = wt('about') - .1
    if t < c: return thermo_air(T, clamp(t / (c * .8)), 0.0)
    return thermo_air(T, 1.0, clamp((t - c) / .8))

def S8(t, T):
    c = wt("Leo's") - .1
    if t < c: return motes(kb('cu_leo_shiver', t / c, 1.0, 1.06, (.5, .45), (.5, .45)), T, .8)
    u = t - c
    img = kb('cu_leo_shiver', u / 2.5, 1.35, 1.45, (.5, .55), (.5, .56))
    def f(cn):   # sweat beads glinting on the shirt
        for k in range(9):
            x = W * (.35 + .3 * ((k * 37) % 10) / 10); y = H * (.5 + .1 * ((k * 53) % 10) / 10) + 30 * ((u * .4 + k * .13) % 1)
            cn.drawCircle(x, y, 9, E.P(E.C(220, 240, 255, 200))); cn.drawCircle(x - 3, y - 3, 3, E.P(E.C(255, 255, 255)))
    return whip(sk(img, f), u)

def S9(t, T): return breath(shiver(ptalk('cu_leo_shiver', t, t / (D + PAD), 1.06, 1.16, (.5, .45), (.5, .43), .012), T, 5), T, .47, .44, 1.0, True)

def S10(t, T):
    c = wt('warning') - .1
    if t < c: return shiver(motes(kb('sit_tree', t / c, 1.3, 1.4, (.28, .56), (.28, .55)), T, .8), T, 3)
    u = t - c
    return whip(breath(shiver(kb('cu_leo_shiver', u / 2, 1.0, 1.08), T, 4), T, .47, .44, .9, True), u)

def S11(t, T): return core_card(T, clamp((t - .3) / (D - .6)))

def S12(t, T):
    c = wt('Rip') - .1
    if t < c: return ptalk('sit_tree', t, t / c, 1.5, 1.58, (.72, .55), (.72, .54), .01)
    u = t - c
    return whip(motes(kb('bag', u / 2.5, 1.0, 1.1, (.5, .5), (.47, .48)), T, .8), u)

def S13(t, T):
    c = wt('people') - .1
    if t < c: return breath(motes(kb('bag', t / c, 1.1, 1.18, (.47, .48), (.46, .47)), T, .8), T, .47, .45, .8)
    return whip(undress_card(T, clamp((t - c) / 2.5)), t - c)

def S14(t, T):
    c = wt('called') - .1
    if t < c: return undress_card(T, 1.0, clamp(t / (c * .8)))
    u = t - c
    img = blur(kb('bag', u / 3, 1.25, 1.32, (.47, .47), (.46, .46)), 6) * .4
    def f(cn):
        text(cn, 'PARADOXICAL', W / 2, H * .3, 92, YEL, clamp(u * 4)); text(cn, 'UNDRESSING', W / 2, H * .37, 92, YEL, clamp(u * 4 - .4))
        text(cn, 'SEEN IN MANY DEATHS FROM COLD', W / 2, H * .45, 40, WHITE, clamp(u * 3 - 1))
    return whip(sk(img, f), u)

def S15(t, T):
    s1 = wt('Three') - .05
    img = ptalk('cu_kai_whistle', t, t / (D + PAD), 1.0, 1.1, (.55, .45), (.56, .44), .004)
    return rings(img, t, [wt('blew') + .1, s1, s1 + .45] if False else [s1, s1 + .4, s1 + .8], .58, .4)

def S16(t, T):
    c = wt('found') - .15
    if t < c: return sar_beams(motes(kb('rescue', t / c, 1.0, 1.08) * 1.8 + 6, T, .9), T)
    u = t - c
    img = kb('sit_tree', u / 2, 1.05, 1.12, (.5, .5), (.5, .48))
    img = grade(img, (.9, 1.0, 1.15), 6)
    return whip(beam(img, T, .9, .3, math.pi * .8, .8, 1.2), u)

def S17(t, T):
    c = wt('nine-year-old') - .2
    if t < c: return whip(motes(kb('lone_tree', t / c, 1.0, 1.06), T, .6), t, vertical=True)
    u = t - c
    return whip(motes(kb('lone_tree', u / 2.5, 1.3, 1.45, (.5, .6), (.5, .62)), T, .6), u)

def S18(t, T):
    c = wt('Palomar') - .15
    if t < c: return palomar_card(T, t / (D + PAD))
    u = t - c
    def f(cn):   # pin on the ridge
        a = clamp(u * 4); x, y = W * .55, H * .5 - 40 * (1 - eout(clamp(u * 3)))
        E.glow(cn, x, y, 70, (255, 200, 80), .6 * a); cn.drawCircle(x, y, 22, E.P(E.C(*YEL, 255 * a)))
    return sk(palomar_card(T, t / (D + PAD)), f)

def S19(t, T):
    c = wt('cold') - .15
    img = kb('lone_tree', t / (D + PAD), 1.12, 1.24, (.5, .55), (.5, .6))
    if t > c: img = grade(img, (1.15, 1.0, .85))
    return motes(img, T, .5)

def S20(t, T):
    c = wt('lost,') - .15
    if t < c: return hug_card(T, clamp(t / (c * .9)))
    u = t - c
    return whip(motes(kb('hug', u / 2.5, 1.0, 1.08, (.5, .5), (.52, .48)) * 1.45 + 4, T, .8), u)

def S21(t, T):
    c = (D + PAD) - 1.0
    if t < c: return motes(kb('hug', t / c, 1.08, 1.16, (.52, .48), (.5, .48)) * 1.45 + 4, T, .8)
    u = t - c   # loop: back to the first frame
    img = beam(kb('hook', 0, 1.18, 1.18) * 1.3 + 4, T, .675, .57, math.pi + .1, 1.0)
    return whip(motes(img, T, 1.0), u)

# ---------------------------------------------------------------- overlays
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'LOST IN THE WOODS|AFTER DARK', 'y': .11}]
    if idx == 1: o += [{'type': 'datestamp', 'text': 'LATE NOVEMBER · A FOREST TRAIL', 'y': .08, 'from': .1}]
    if idx == 4: o += [{'type': 'label', 'text': 'WHAT RESCUERS TEACH', 'pos': [.5, .12], 'color': YEL, 'from': wt('STOP') - .1}]
    if idx == 5: o += [{'type': 'label', 'text': 'NIGHT FALLING? STAY PUT', 'pos': [.5, .12], 'color': YEL, 'from': wt('stay') - .1}]
    if idx == 6: o += [{'type': 'label', 'text': 'THE REAL DANGER: COLD', 'pos': [.5, .12], 'color': BLUE, 'from': wt('cold') - .1}]
    if idx == 7: o += [{'type': 'label', 'text': 'HYPOTHERMIA', 'pos': [.5, .085], 'color': BLUE, 'from': .2}]
    if idx == 8: o += [{'type': 'label', 'text': 'WET = COLD FASTER', 'pos': [.5, .12], 'color': BLUE, 'from': wt('wet') - .1}]
    if idx == 10: o += [{'type': 'label', 'text': 'WARNING SIGN #1: SHIVERING', 'pos': [.5, .12], 'color': YEL, 'from': wt('Shivering') - .1}]
    if idx == 12: o += [{'type': 'label', 'text': 'TRASH BAG = WIND + RAIN SHELL', 'pos': [.5, .12], 'color': YEL, 'from': wt('Rip') - .1}]
    if idx == 15: o += [{'type': 'label', 'text': '3 BLASTS = HELP', 'pos': [.5, .12], 'color': YEL, 'from': wt('Three') - .1}]
    if idx == 16: o += [{'type': 'label', 'text': 'FOUND', 'pos': [.5, .12], 'color': (150, 230, 160), 'from': wt('found') - .1}]
    if idx == 17: o += [{'type': 'label', 'text': 'THE TRUE STORY', 'pos': [.5, .12], 'color': YEL, 'from': wt('twist') - .1}]
    if idx == 18: o += [{'type': 'datestamp', 'text': 'PALOMAR MOUNTAIN, CALIFORNIA · FEB 1981', 'y': .08, 'from': .2},
                        {'type': 'label', 'text': 'JIMMY BEVERIDGE, 9', 'pos': [.5, .175], 'color': YEL, 'from': wt('Jimmy') - .1}]
    if idx == 19: o += [{'type': 'badge', 'value': '4', 'unit': 'DAYS LATER', 'pos': [.5, .13], 'from': wt('four') - .1}]
    if idx == 20: o += [{'type': 'label', 'text': 'AB TAYLOR, U.S. BORDER PATROL TRACKER', 'pos': [.5, .085], 'color': WHITE, 'from': wt('Ab') - .1}]
    if idx == 21: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'from': .2}]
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
