"""Animate every scene of "A rock from space hit Leo" over its Cycles plates (meteor_plate.py): 2D camera moves and cuts,
the fireball and its plasma, breakup, dark flight, the impact (flash, shake, plaster dust and debris), frost on the cold
stone, and the graphics (meteor vs jet speed, burn-away, dark-flight altitude diagram, fusion-crust cutaway, grapefruit
size comparison, 1954 -> 2026 calendar). Helpers copied from phone_anim.py.
python3 meteor_anim.py <scene> [still_times...]  ->  meteor/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os, random
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/meteor'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
T0 = sum(CFG['durs'][:idx])
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, GREEN, GREY, ORANGE = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 95, 80), (120, 235, 150), (170, 178, 190), (255, 150, 50)
import re as _re
def wx(word, end=False, line=None, nth=0):
    """exact-word cue (punctuation stripped), local scene time"""
    i = idx if line is None else line
    ln = E.shown(CFG['lines'][i]); words = ln.split(); clip = CFG['durs'][i] - E.lead(i) - E.GAP; tt = E.word_times(ln, clip)
    k0 = 0
    for k, w in enumerate(words):
        if _re.sub(r'[^a-z0-9]', '', w.lower()) == word.lower():
            if k0 == nth: return XF + E.lead(i) + tt[k][1 if end else 0]
            k0 += 1
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
PL = {}
def plate(name):
    """load, upscale and grade into the palette: navy shadows + warm (lamp/fire) highlights"""
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        im = im.astype(np.float32); lum = im.mean(2, keepdims=True) / 255
        if name == 'y1954':   # warm, faded, slightly sepia "archive" grade for the 1954 scenes
            g = im.mean(2, keepdims=True); im = (im * .45 + g * .55) * np.float32([.78, .92, 1.08]) + np.float32([4, 10, 18])
        im = im * .94 + (1 - lum) * np.float32([22, 9, 0]) - 2
        im = im * (.9 + .12 * lum) * VIGM
        im = cv2.addWeighted(im, 1.25, cv2.GaussianBlur(im, (0, 0), 2.2), -.25, 0)
        PL[name] = np.clip(im, 0, 255)
    return PL[name]
PT = {}
def pts(name):
    if name not in PT:
        d = {}; p = f'{ROOT}/plates/{name}.txt'
        if os.path.exists(p):
            for ln in open(p): k, x, y = ln.split(); d[k] = (float(x) * W, float(y) * H)
        PT[name] = d
    return PT[name]
LASTM = [None]
def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy; LASTM[0] = (M, z)
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def sp(name, key):
    M, z = LASTM[0]; x, y = pts(name)[key]; return M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2], z
def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=24, decay=3.5):
    a = amp * math.exp(-max(t, 0) * decay)
    if a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def talk(t, amp=.006): return 1 + amp * (math.sin(t * 17) * .6 + math.sin(t * 11) * .4)
def ptalk(name, t, u, z0, z1, c0=(.5, .5), c1=(.5, .5), amp=.007):
    img = kb(name, u, z0, z1, c0, c1)
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, talk(t, amp)), (W, H), borderMode=cv2.BORDER_REFLECT)
def whip(img, t, dur=.12, vertical=False):
    if t >= dur or t < 0: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)
def flash(img, t, k=220, decay=7, col=(1, 1, 1)): return img + k * math.exp(-max(t, 0) * decay) * np.float32(col)
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img
def sk(img, fn):
    a = np.clip(img, 0, 255).astype(np.uint8); bgra = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    s = skia.Surface(W, H); c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0)
    fn(c); return s.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def skc(img, fn, dy=-55):
    """cards: drawn a little higher so they clear the captions"""
    def g(c): c.save(); c.translate(0, dy); fn(c); c.restore()
    return sk(img, g)
def font(sz): return skia.Font(E.TF, sz)
def text(c, s, x, y, sz, col=WHITE, a=1.0, center=True):
    f = font(sz); w = f.measureText(s) if center else 0
    c.drawString(s, x - w / 2, y, f, E.P(E.C(0, 0, 0, 200 * a), 'stroke', max(6, sz // 8)))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*col, 255 * a)))
def panel(c, x, y, w, h, a=1.0, col=(120, 150, 180)):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 34, 34), E.P(E.C(12, 18, 28, 228 * a)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 34, 34), E.P(E.C(*col, 150 * a), 'stroke', 4))
def rrect(c, x, y, w, h, r, col, a=1.0, stroke=0):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r), E.P(E.C(*col, 255 * a), 'stroke' if stroke else 'fill', stroke))
def arrow(c, x0, y0, x1, y1, col, a=1.0, w=14):
    c.drawLine(x0, y0, x1, y1, E.P(E.C(*col, 255 * a), 'stroke', w)); ang = math.atan2(y1 - y0, x1 - x0)
    p = skia.Path(); p.moveTo(x1 + math.cos(ang) * 30, y1 + math.sin(ang) * 30)
    p.lineTo(x1 + math.cos(ang + 2.4) * 40, y1 + math.sin(ang + 2.4) * 40); p.lineTo(x1 + math.cos(ang - 2.4) * 40, y1 + math.sin(ang - 2.4) * 40); p.close(); c.drawPath(p, E.P(E.C(*col, 255 * a)))
def check(c, x, y, s, col, a):
    p = skia.Path(); p.moveTo(x - 30 * s, y); p.lineTo(x - 8 * s, y + 24 * s); p.lineTo(x + 34 * s, y - 26 * s)
    c.drawPath(p, E.P(E.C(*col, 255 * a), 'stroke', 12 * s))
def cross(c, x, y, s, col, a):
    for d in (1, -1): c.drawLine(x - 28 * s, y - 28 * s * d, x + 28 * s, y + 28 * s * d, E.P(E.C(*col, 255 * a), 'stroke', 12 * s))

# ---------------------------------------------------------------- effects: smoke, heat glow, shimmer, flames, sparks
_rng = np.random.default_rng(4)
FOGT = cv2.resize(cv2.GaussianBlur(_rng.random((96, 54)).astype(np.float32), (0, 0), 3), (W * 2, H * 2), interpolation=cv2.INTER_CUBIC)
FOGT = (FOGT - FOGT.min()) / (FOGT.max() - FOGT.min())
def smoke(img, T, x, y, k, spread=260, height=1100, col=(150, 150, 155)):
    """a grey plume rising from (x, y): noise scrolling upward, masked by a widening cone"""
    if k <= 0: return img
    oy = int((T * 140) % H); ox = int((T * 25) % W)
    f = FOGT[oy:oy + H, ox:ox + W]
    dy = np.clip((y - YY) / height, 0, 1); wid = 40 + spread * dy ** .7 + 1
    cone = np.exp(-((XX - x - 60 * np.sin(dy * 4 + T)) / wid) ** 2) * (YY < y + 20) * (1 - dy) ** .6
    m = np.clip(cone * (f * 1.3 - .15) * 1.6, 0, 1)[..., None] * k
    return img * (1 - .75 * m) + np.float32(col[::-1]) * .75 * m
def haze_room(img, k):
    if k <= 0: return img
    m = np.clip(FOGT[:H, :W] * 1.2, 0, 1)[..., None] * k
    return img * (1 - .5 * m) + np.float32([110, 112, 118]) * .5 * m
def heat_glow(img, x, y, r, k, T=0.0, col=(255, 110, 30)):
    if k <= 0: return img
    fl = .85 + .15 * math.sin(T * 23) * math.sin(T * 7)
    def f(c): E.glow(c, x, y, r, col, .8 * k * fl)
    return sk(img, f)
def shimmer(img, T, k, y0=0, y1=H):
    """heat haze: wobble rows"""
    if k <= 0: return img
    mx = (XX + k * 6 * np.sin(YY / 23 + T * 9) * ((YY > y0) & (YY < y1))).astype(np.float32)
    return cv2.remap(img, mx, YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def flames(img, T, x, y, s, k):
    """flickering flame tongues (layered teardrops) at (x, y)"""
    if k <= 0: return img
    def f(c):
        E.glow(c, x, y - 60 * s, 260 * s, (255, 120, 30), .7 * k)
        for j, (dx, hh, col) in enumerate([(-50, 1.0, (255, 90, 20)), (40, .85, (255, 90, 20)), (-10, 1.25, (255, 140, 30)), (0, .8, (255, 210, 80)), (-5, .45, (255, 245, 200))]):
            h_ = 220 * s * hh * k * (.85 + .2 * math.sin(T * (13 + j * 3) + j)); w_ = 70 * s * (1.1 - j * .12)
            sw = 25 * s * math.sin(T * 9 + j * 2)
            p = skia.Path(); bx = x + dx * s
            p.moveTo(bx - w_, y); p.cubicTo(bx - w_, y - h_ * .5, bx + sw - w_ * .2, y - h_ * .7, bx + sw, y - h_)
            p.cubicTo(bx + sw + w_ * .2, y - h_ * .7, bx + w_, y - h_ * .5, bx + w_, y); p.close()
            c.drawPath(p, E.P(E.C(*col, 235 * k)))
    return sk(img, f)
SPK = [dict(a=random.Random(k).uniform(-2.6, -.5), v=random.Random(k + 9).uniform(200, 700), ph=random.Random(k + 3).random()) for k in range(26)]
def sparks(img, T, x, y, k):
    if k <= 0: return img
    def f(c):
        for d in SPK:
            u = (T * 1.6 + d['ph']) % 1; px = x + math.cos(d['a']) * d['v'] * u; py = y + math.sin(d['a']) * d['v'] * u + 500 * u * u
            c.drawLine(px, py, px - math.cos(d['a']) * 30, py - math.sin(d['a']) * 30 - 10, E.P(E.C(255, 200, 90, 255 * k * (1 - u)), 'stroke', 5))
    return sk(img, f)
def cold_dim(img, k): return img * (1 - .45 * k)


# ---------------------------------------------------------------- effects: fireball, plasma, dust, debris, frost
def fireball(c, x, y, ang, L, r, k, T, broken=0.0):
    """glowing head at (x, y) moving in direction ang (radians); tapered trail of length L behind it"""
    if k <= 0: return
    dx, dy = math.cos(ang), math.sin(ang); bx, by = x - dx * L, y - dy * L; nx, ny = -dy, dx
    p = skia.Path(); p.moveTo(x + nx * r * .9, y + ny * r * .9); p.lineTo(bx, by); p.lineTo(x - nx * r * .9, y - ny * r * .9); p.close()
    sh = skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(bx, by)], [E.C(255, 230, 170, 235 * k), E.C(255, 120, 40, 140 * k), E.C(255, 80, 20, 0)])
    c.drawPath(p, skia.Paint(Shader=sh, AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(2, r * .25))))
    E.glow(c, x, y, r * 7, (255, 140, 50), .55 * k); E.glow(c, x, y, r * 3, (255, 220, 150), .8 * k)
    c.drawCircle(x, y, r, E.P(E.C(255, 250, 235, 255 * k)))
    for j in range(int(10 + 20 * broken)):   # sparks / fragments shedding off
        u = ((T * 1.7 + j * .137) % 1); off = (j * 37 % 11 - 5) * r * .4 * (1 + 2 * broken)
        sx = x - dx * L * u * .7 + nx * off * u; sy = y - dy * L * u * .7 + ny * off * u
        c.drawCircle(sx, sy, max(1.5, r * .18 * (1 - u) * (1 + broken)), E.P(E.C(255, 200 - 80 * u, 90, 255 * k * (1 - u))))
def dark_rock(c, x, y, s, a=1.0, spin=0.0):
    p = skia.Path(); n = 9
    for j in range(n):
        ang = j / n * 6.283 + spin; rr = s * (1 + .22 * math.sin(j * 2.3 + 1))
        (p.moveTo if j == 0 else p.lineTo)(x + rr * math.cos(ang), y + rr * math.sin(ang))
    p.close(); c.drawPath(p, E.P(E.C(18, 15, 13, 255 * a))); c.drawPath(p, E.P(E.C(90, 80, 70, 160 * a), 'stroke', max(1.5, s * .12)))
DUST = [dict(x=random.Random(k).gauss(0, 1), v=random.Random(k + 50).uniform(.4, 1.2), ph=random.Random(k + 99).random(), s=random.Random(k + 7).uniform(2, 6)) for k in range(90)]
def dust_fall(img, T, x, y, spread, k, length=900, col=(235, 220, 200)):
    """plaster dust and specks drifting down from (x, y) through the light beam"""
    if k <= 0: return img
    def f(c):
        E.glow(c, x, y + length * .35, spread * 1.6, (255, 200, 150), .22 * k)
        for d in DUST:
            u = (T * .35 * d['v'] + d['ph']) % 1; px = x + d['x'] * spread * (.4 + u) + 20 * math.sin(T * 2 + d['ph'] * 9); py = y + u * length
            c.drawCircle(px, py, d['s'], E.P(E.C(*col, 200 * k * (1 - u))))
    return sk(img, f)
DEB = [dict(a=random.Random(k + 3).uniform(-.6, .6) + math.pi / 2, v=random.Random(k + 31).uniform(300, 900), w=random.Random(k + 5).uniform(10, 34),
            r=random.Random(k + 8).uniform(-6, 6)) for k in range(30)]
def debris_burst(img, t, x, y, k=1.0, g=1600, col=(190, 185, 175), down=True):
    """chunks of plaster/shingle thrown from (x, y) at time t=0 and falling under gravity"""
    if t < 0 or k <= 0: return img
    def f(c):
        for d in DEB:
            a = d['a'] if down else -d['a']; px = x + math.cos(a) * d['v'] * t * .6; py = y + math.sin(a) * d['v'] * t * .5 + .5 * g * t * t * (1 if down else .6)
            c.save(); c.translate(px, py); c.rotate(d['r'] * t * 60)
            c.drawRect(skia.Rect.MakeXYWH(-d['w'] / 2, -d['w'] / 3, d['w'], d['w'] * .6), E.P(E.C(*col, 255 * k)))
            c.restore()
        c.drawCircle(x, y, 10, E.P(E.C(0, 0, 0, 0)))
    return sk(img, f)
def puff(img, T, x, y, t, k=1.0):
    """expanding plaster dust cloud after an impact"""
    if t < 0: return img
    r = 120 + 520 * eout(t / 1.6); a = k * clamp(1 - t / 2.6)
    m = np.exp(-(((XX - x) ** 2 + (YY - y) ** 2) / (r * r))).astype(np.float32)
    oy = int((T * 40) % H); f_ = FOGT[oy:oy + H, :W]
    m = np.clip(m * (.6 + .8 * f_), 0, 1)[..., None] * a * .85
    return img * (1 - m) + np.float32([170, 180, 188]) * m
SNOW = [dict(x=random.Random(k).random(), y=random.Random(k + 200).random(), s=random.Random(k + 400).uniform(1.5, 4)) for k in range(160)]
def stars_twinkle(c, T, a):
    for d in SNOW[:60]:
        tw = .5 + .5 * math.sin(T * 3 + d['x'] * 40)
        c.drawCircle(d['x'] * W, d['y'] * H * .55, d['s'] * .6, E.P(E.C(220, 230, 255, 160 * a * tw)))
def frost(img, x, y, r, k, T):
    """cold-blue tint + sparkling frost points around the stone"""
    if k <= 0: return img
    img = img * (1 - .12 * k) + np.float32([40, 18, 0]) * k * .5
    def f(c):
        E.glow(c, x, y, r * 2.2, (140, 200, 255), .35 * k)
        for j, d in enumerate(SNOW[:70]):
            ang = d['x'] * 6.283; rr = r * (.4 + .9 * d['y']); tw = .5 + .5 * math.sin(T * 5 + j)
            px, py = x + rr * math.cos(ang), y + rr * math.sin(ang) * .6
            c.drawCircle(px, py, d['s'] * .8, E.P(E.C(220, 240, 255, 230 * k * tw)))
    return sk(img, f)
def impact_star(c, x, y, s, a, col=(255, 230, 120)):
    p = skia.Path()
    for j in range(16):
        ang = j / 16 * 6.283; rr = s * (1 if j % 2 == 0 else .45)
        (p.moveTo if j == 0 else p.lineTo)(x + rr * math.cos(ang), y + rr * math.sin(ang))
    p.close(); c.drawPath(p, E.P(E.C(*col, 230 * a))); c.drawPath(p, E.P(E.C(255, 120, 40, 255 * a), 'stroke', 6))
def tint(img, col, k): return img * (1 - k) + np.float32(col[::-1]) * k
def warm_flicker(img, T, k):
    fl = .75 + .25 * math.sin(T * 19) * math.sin(T * 7.3)
    return img * (1 + .25 * k * fl) + np.float32([10, 60, 140]) * k * fl * .35

# ---------------------------------------------------------------- graphics cards (kept above the caption line, y < ~1120)
def bg(name, s=9, k=.33, z=1.12): return blur(kb(name, .5, z, z + .03), s) * k
def speed_card(T, u, t):
    img = bg('space', 8, .45)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 70, 420, 940, 660, g)
        text(c, 'SPEED', 540, 500, 56, WHITE, g)
        # jet row
        text(c, 'JET AIRLINER', 110, 600, 46, BLUE, g, center=False)
        rrect(c, 120, 630, 22 * eout(clamp(u * 2)) + 2, 40, 12, BLUE, g)
        text(c, '~560 MPH', 300, 668, 44, BLUE, g)
        # meteor row
        g2 = eout(clamp(u * 2.2 - .6)); text(c, 'SPACE ROCK', 110, 800, 46, ORANGE, g2, center=False)
        bw = 840 * eout(clamp(u * 1.6 - .5)); rrect(c, 120, 830, max(2, bw), 40, 12, ORANGE, g2)
        fireball(c, 120 + bw, 850, 0, min(bw, 400), 16, g2, T)
        g3 = eout(clamp(u * 2 - 1.2)); text(c, '~35,000 MPH', 540, 960, 64, YEL, g3)
        text(c, '≈ 60× FASTER', 540, 1045, 74, ORANGE, g3)
    return skc(img, f)
def shock_card(T, u, t):
    """the air in front is squeezed (compressed) and heats until it glows"""
    img = bg('space', 9, .4)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 420, 900, 660, g)
        cx, cy = 640, 760; dark_rock(c, cx, cy, 60, g, .3)
        for j in range(7):   # air molecules piling up in front
            ph = (T * 1.4 + j / 7) % 1; x = 300 + (cx - 90 - 300) * ph
            for row in (-2, -1, 0, 1, 2):
                yy = cy + row * 50 * (1 - .6 * ph); c.drawCircle(x, yy, 9, E.P(E.C(150, 200, 255, 220 * g * (1 - ph * .3))))
        k2 = eout(clamp(u * 2 - .6))
        p = skia.Path(); p.moveTo(cx - 40, cy - 160); p.quadTo(cx - 170, cy, cx - 40, cy + 160)
        c.drawPath(p, E.P(E.C(255, 200, 120, 255 * k2), 'stroke', 18))
        E.glow(c, cx - 110, cy, 190, (255, 150, 60), .8 * k2)
        text(c, 'AIR SQUEEZED', 540, 500, 58, BLUE, g)
        text(c, 'GETS HOT → GLOWS', 540, 1040, 60, ORANGE, k2)
        arrow(c, 820, cy, 960, cy, GREY, g, 10)
    return skc(img, f)
def burn_card(T, u, t):
    img = bg('sky', 9, .4)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 420, 900, 660, g)
        text(c, 'MOST OF IT BURNS AWAY', 540, 500, 54, ORANGE, g)
        s = 210 * (1 - .82 * eout(clamp(u * 1.4 - .3)))
        c.drawCircle(540, 770, 210, E.P(E.C(255, 140, 50, 70 * g), 'stroke', 6))
        E.glow(c, 540, 770, s * 1.6, (255, 130, 40), .6 * g * (1 - eout(clamp(u * 1.4 - .3))) + .1)
        dark_rock(c, 540, 770, s * .55, g, .5)
        g2 = eout(clamp(u * 2.2 - 1.3)); text(c, 'ONLY A SMALL CHUNK', 540, 1040, 60, WHITE, g2)
    return skc(img, f)
def flight_card(T, u, t):
    """altitude diagram: glowing streak high up, then 'dark flight' straight down, a few miles, no glow"""
    img = bg('sky', 9, .38)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 380, 900, 720, g)
        c.drawLine(180, 430, 180, 1050, E.P(E.C(*GREY, 200 * g), 'stroke', 5)); c.drawLine(160, 1050, 940, 1050, E.P(E.C(120, 200, 120, 255 * g), 'stroke', 6))
        text(c, 'HIGH', 240, 470, 36, GREY, g); text(c, 'GROUND', 300, 1035, 36, GREY, g)
        hx, hy = 320 + 330 * eout(clamp(u * 2)), 470 + 230 * eout(clamp(u * 2))
        fireball(c, hx, hy, math.atan2(230, 330), 260, 14, g * (1 - eout(clamp(u * 2 - .9))), T)
        k2 = eout(clamp(u * 2 - .9))
        if k2 > 0:
            yy = 700 + 330 * k2
            p = skia.Path(); p.moveTo(650, 700); p.quadTo(690, 820, 700, yy)
            c.drawPath(p, skia.Paint(Color=E.C(*WHITE, 200 * g), Style=skia.Paint.kStroke_Style, StrokeWidth=6, PathEffect=skia.DashPathEffect.Make([24, 18], 0), AntiAlias=True))
            dark_rock(c, 700, yy, 16, g, T * 3)
            text(c, 'DARK FLIGHT', 540, 640, 64, WHITE, k2)
        text(c, 'GLOWING', 330, 560, 40, ORANGE, g * (1 - k2 * .6))
    return skc(img, f)
def crust_card(T, u, t):
    """cutaway: thin black melted crust around a cold, unchanged interior (WUSTL; NASA)"""
    img = bg('rock', 8, .4)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 400, 900, 690, g)
        cx, cy, r = 540, 760, 230
        c.drawCircle(cx, cy, r, E.P(E.C(22, 18, 15, 255 * g)))
        c.drawCircle(cx, cy, r - 16, E.P(E.C(120, 118, 112, 255 * g)))
        for j in range(60):   # chondrules + metal flecks
            a = j * 2.39996; rr = (r - 40) * math.sqrt((j + .5) / 60)
            c.drawCircle(cx + rr * math.cos(a), cy + rr * math.sin(a), 6 + (j % 4) * 3, E.P(E.C(160 if j % 5 else 210, 155 if j % 5 else 205, 148 if j % 5 else 195, 255 * g)))
        k1 = eout(clamp(u * 2.4 - .4)); arrow(c, 860, 520, cx + r * .72, cy - r * .7, ORANGE, k1, 9)
        text(c, 'MELTED CRUST', 790, 480, 46, ORANGE, k1)
        k2 = eout(clamp(u * 1.6 - 1.0)); text(c, 'INSIDE: NEVER GOT HOT', 540, 1060, 56, BLUE, k2)
        E.glow(c, cx, cy, r * .8, (140, 200, 255), .3 * k2)
    return skc(img, f)
def calendar_card(T, u, t, y0=2026, y1=1954, label='72 YEARS'):
    img = bg('y1954', 8, .45)
    def f(c):
        g = eout(clamp(u * 3)); x0, yy = 290, 430
        rrect(c, x0, yy, 500, 560, 40, (235, 232, 225), g); rrect(c, x0, yy, 500, 150, 40, (200, 50, 45), g); c.drawRect(skia.Rect.MakeXYWH(x0, yy + 110, 500, 40), E.P(E.C(200, 50, 45, 255 * g)))
        text(c, 'NOV', 540, yy + 120, 90, WHITE, g)
        text(c, '30', 540, yy + 390, 230, (30, 30, 34), g, center=True)
        k = eout(clamp((u - .25) * 1.6)); yr = int(round(y0 + (y1 - y0) * k))
        text(c, str(yr), 540, yy + 520, 96, (200, 50, 45), g)
        text(c, label, 540, 1080, 70, YEL, eout(clamp(u * 2 - 1.2)))
    return skc(img, f)
def grapefruit_card(T, u, t):
    img = bg('y1954', 8, .45)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 400, 900, 700, g)
        text(c, 'THE HODGES METEORITE', 540, 480, 52, WHITE, g)
        dark_rock(c, 340, 760, 120, g, .2)
        k2 = eout(clamp(u * 2.2 - .7))
        c.drawCircle(740, 760, 125, E.P(E.C(250, 170, 90, 255 * k2))); c.drawCircle(740, 760, 125, E.P(E.C(220, 120, 60, 255 * k2), 'stroke', 8))
        for j in range(30):
            a = j * 2.4; rr = 110 * math.sqrt(j / 30); c.drawCircle(740 + rr * math.cos(a), 760 + rr * math.sin(a), 3, E.P(E.C(230, 140, 70, 200 * k2)))
        text(c, '≈', 540, 785, 90, WHITE, k2)
        text(c, 'ABOUT GRAPEFRUIT-SIZED', 540, 1050, 54, YEL, eout(clamp(u * 2 - 1.3)))
    return skc(img, f)

# ---------------------------------------------------------------- scenes
def hook_shot(t, T, z0=1.0, z1=1.12):
    """frame 1: the stone has just smashed down through the ceiling: debris, dust, beam, Leo terrified"""
    img = kb('hook', clamp(t / 3.2), z0, z1, (.5, .45), (.48, .42))
    hx, hy, z = sp('hook', 'hole')
    img = sk(img, lambda c: E.glow(c, hx, hy + 30, 300 * z, (255, 190, 120), .6))
    img = dust_fall(img, T, hx, hy + 20, 90 * z, 1.0, 1200)
    img = debris_burst(img, t + .18, hx, hy + 10, 1.0)
    img = puff(img, T, hx, hy + 150, t + .5, .55)
    # the dark stone falling out of the hole, with a motion streak
    u = clamp((t + .12) / .5)
    if u < 1:
        def f(c):
            ry = hy + 40 + 900 * u * u
            c.drawLine(hx + 30, hy + 20, hx + 30 + 20 * u, ry - 40, E.P(E.C(200, 190, 180, 90 * (1 - u)), 'stroke', 26))
            dark_rock(c, hx + 30 + 20 * u, ry, 34 * z, 1.0, T * 8)
        img = sk(img, f)
    return shake(img, t + .15, 26, 3.0)
def S0(t, T): return flash(hook_shot(t, T), t + .1, 90, 7, (.8, .9, 1))

def S1(t, T):
    c = wx('napping') - .1
    if t < c:
        img = kb('nap', t / c, 1.0, 1.08, (.5, .5), (.52, .5))
    else:
        img = kb('nap', (t - c) / (D + PAD - c), 1.35, 1.5, (.66, .6), (.68, .6))
    img = tint(img, (40, 70, 140), .12)
    lx, ly, z = sp('nap', 'leo')
    def f(cv):
        for j in range(3):
            ph = (T * .6 + j / 3) % 1
            text(cv, 'Z', lx + 260 + 90 * ph, ly - 160 - 200 * ph, int(70 + 70 * ph), (200, 220, 255), 1 - ph)
    img = sk(img, f)
    return whip(flash(img, t, 140, 9), t) if t < c else whip(img, t - c)

def S2(t, T):
    c = wx('skys') - .15
    if t < c:
        img = kb('window', t / c, 1.0, 1.1, (.5, .45), (.48, .42))
        a_ = pts('window'); (x0, y0), (x1, y1) = a_['win_tl'], a_['win_br']
        M_, z = LASTM[0]
        tl = (M_[0, 0] * x0 + M_[0, 2], M_[1, 1] * y0 + M_[1, 2]); br = (M_[0, 0] * x1 + M_[0, 2], M_[1, 1] * y1 + M_[1, 2])
        u = clamp(t / max(c, .1)); fx = tl[0] + (br[0] - tl[0]) * (.05 + .9 * u); fy = tl[1] + (br[1] - tl[1]) * (.1 + .4 * u)
        def f(cv):
            cv.save(); cv.clipRect(skia.Rect.MakeLTRB(tl[0], tl[1], br[0], br[1]))
            fireball(cv, fx, fy, math.atan2(.4 * (br[1] - tl[1]), .9 * (br[0] - tl[0])), 260, 9, 1.0, T); cv.restore()
            E.glow(cv, fx, fy, 420, (255, 150, 60), .35)
        img = sk(img, f)
        return whip(img, t)
    img = ptalk('mia_cu', T, (t - c) / (D + PAD - c), 1.05, 1.15, (.5, .4), (.5, .38), .014)
    return whip(warm_flicker(img, T, .5), t - c)

def space_shot(t, T, u, z0, z1, k=1.0):
    img = kb('space', u, z0, z1, (.53, .4), (.58, .37))
    rx, ry, z = sp('space', 'rock')
    def f(c):
        E.glow(c, rx, ry, 260 * z * k, (255, 120, 40), .6 * k)
        fireball(c, rx + 8, ry + 8, math.atan2(1, -1.25), 700 * z, 26 * z, .85 * k, T)
    img = sk(img, f)
    return shift(img, 3 * math.sin(T * 37), 3 * math.cos(T * 29))
def S3(t, T):
    c = wx('thirty') - .2
    if t < c: return whip(space_shot(t, T, t / c, 1.12, 1.25, .5 + .3 * t / c), t)
    return whip(space_shot(t, T, (t - c) / (D + PAD - c), 1.6, 1.85, 1.0), t - c)
def S4(t, T): return whip(speed_card(T, clamp(t / 2.2), t), t)
SKYA, SKYB = (W * .02, H * .1), (W * .8, H * .45)
def sky_shot(t, T, u, z0, z1, fu, k=1.0, broken=0.0, L=420):
    img = kb('sky', u, z0, z1, (.45, .4), (.42, .36))
    (ax, ay), (bx, by) = SKYA, SKYB
    M_, z = LASTM[0]
    A = (M_[0, 0] * ax + M_[0, 1] * ay + M_[0, 2], M_[1, 0] * ax + M_[1, 1] * ay + M_[1, 2]); B = (M_[0, 0] * bx + M_[0, 1] * by + M_[0, 2], M_[1, 0] * bx + M_[1, 1] * by + M_[1, 2])
    fx, fy = A[0] + (B[0] - A[0]) * fu, A[1] + (B[1] - A[1]) * fu
    def f(c):
        stars_twinkle(c, T, .6)
        fireball(c, fx, fy, math.atan2(B[1] - A[1], B[0] - A[0]), L * z, 13 * z, k, T, broken)
        E.glow(c, W / 2, H * .45, 900, (255, 140, 60), .15 * k)
    img = sk(img, f)
    return img * (1 + .12 * k)
def S5(t, T):
    c = wx('glows') - .25
    if t < c: return whip(shock_card(T, clamp(t / 1.6), t), t)
    u = (t - c) / (D + PAD - c); return whip(sky_shot(t, T, u, 1.0, 1.08, .15 + .2 * u), t - c)
def S6(t, T):
    c = wx('usually') - .15
    if t < c:
        u = t / c; img = sky_shot(t, T, u, 1.08, 1.18, .35 + .2 * u, 1.0, .6 + .4 * u)
        return img
    return whip(burn_card(T, clamp((t - c) / 1.8), t), t - c)
def S7(t, T):
    c = wx('glow') - .1; u = t / (D + PAD)
    k = 1 - eout(clamp((t - c) / .9))
    img = sky_shot(t, T, u, 1.18, 1.3, .55 + .15 * u, k, .3)
    if k < .9:
        (ax, ay), (bx, by) = SKYA, SKYB; M_, z = LASTM[0]
        fx = M_[0, 0] * (ax + (bx - ax) * (.55 + .15 * u)) + M_[0, 2]; fy = M_[1, 1] * (ay + (by - ay) * (.55 + .15 * u)) + M_[1, 2]
        img = sk(img, lambda cv: dark_rock(cv, fx, fy + 30 * (1 - k), 9, 1 - k, T * 4))
    return whip(img, t)
def S8(t, T):
    c = wx('invisible') - .2
    if t < c: return whip(flight_card(T, clamp(t / 1.3 + .3), t), t)
    img = kb('roof', (t - c) / (D + PAD - c), 1.15, 1.3, (.5, .35), (.5, .33))
    rx, ry, z = sp('roof', 'roof'); u = (t - c) / (D + PAD - c)
    img = sk(img, lambda cv: (stars_twinkle(cv, T, .5), dark_rock(cv, rx + 200 - 200 * u, ry - 900 + 500 * u, 12, 1, T * 4)))
    return whip(img, t - c)
def S9(t, T):
    img = ptalk('mia_cu', T, t / (D + PAD), 1.15, 1.25, (.5, .4), (.52, .4), .014)
    return whip(tint(img, (30, 50, 110), .1), t)
def roof_shot(t, T, u, fu, z0=1.0, z1=1.25):
    img = kb('roof', u, z0, z1, (.5, .4), (.5, .36))
    rx, ry, z = sp('roof', 'roof')
    img = sk(img, lambda cv: (stars_twinkle(cv, T, .5), dark_rock(cv, rx + 90 * (1 - fu), ry - 700 * (1 - fu), 14 * z, 1, T * 5),
                              cv.drawLine(rx + 90 * (1 - fu), ry - 700 * (1 - fu) - 20, rx + 120 * (1 - fu), ry - 900 * (1 - fu), E.P(E.C(220, 220, 230, 60), 'stroke', 10))))
    return img
def S10(t, T):
    u = t / (D + PAD); return whip(roof_shot(t, T, u, .2 + .75 * u, 1.0, 1.3), t)
def S11(t, T):
    c = wx('ceiling') - .25
    if t < c:
        img = kb('roof', t / c, 1.3, 1.36, (.5, .36), (.5, .36)); rx, ry, z = sp('roof', 'roof')
        img = debris_burst(img, t - .05, rx, ry, 1.0, 1800, (60, 40, 35), down=False)
        img = puff(img, T, rx, ry, t - .05, .6)
        return shake(flash(img, t - .05, 160, 8, (1, .9, .8)), t - .05, 30, 4)
    return flash(hook_shot(t - c, T, 1.15, 1.25), t - c, 120, 8)
def S12(t, T):
    c = wx('slammed') - .15
    if t < c:
        u = t / c; img = kb('hook', u, 1.0, 1.05, (.5, .5), (.55, .5))
        tx_, ty_, z = sp('hook', 'tv') if 'tv' in pts('hook') else (W * .9, H * .6, 1)
        hx, hy, _ = sp('hook', 'hip')
        img = dust_fall(img, T, *sp('hook', 'hole')[:2], 80, .7, 1100)
        def f(cv):
            p = skia.Path(); x0_, y0_ = sp('hook', 'hole')[:2]; p.moveTo(x0_, y0_); p.lineTo(min(tx_, W - 60), min(ty_, H * .7)); p.lineTo(hx, hy)
            cv.drawPath(p, skia.Paint(Color=E.C(*YEL, 200), Style=skia.Paint.kStroke_Style, StrokeWidth=8, PathEffect=skia.DashPathEffect.Make([30, 20], -T * 200), AntiAlias=True))
            impact_star(cv, min(tx_, W - 60), min(ty_, H * .7), 50, clamp(1 - abs(t - c * .45) * 3))
        return whip(sk(img, f), t)
    img = kb('leo_cu', (t - c) / (D + PAD - c), 1.15, 1.25, (.5, .5), (.5, .52))
    hx, hy, z = sp('leo_cu', 'hip'); hx, hy = clamp(hx, 150, W - 150), clamp(hy, 300, H * .58)
    img = sk(img, lambda cv: impact_star(cv, hx, hy, 90, clamp(1 - (t - c) * 1.2)))
    return shake(flash(img, t - c, 120, 8), t - c, 34, 4)
def S13(t, T):
    img = ptalk('leo_cu', T, t / (D + PAD), 1.05, 1.15, (.5, .42), (.5, .4), .018)
    return shake(whip(img, t), t, 12, 3)
def rock_shot(t, T, u, z0, z1, c0=(.5, .5), c1=(.5, .5)):
    return kb('rock', u, z0, z1, c0, c1)
def S14(t, T):
    c = wx('expecting') - .15; u = t / (D + PAD)
    img = rock_shot(t, T, u, 1.0, 1.15)
    rx, ry, z = sp('rock', 'rock')
    k = clamp((t - c) / 1.0)
    img = sk(img, lambda cv: E.glow(cv, rx, ry, 380, (255, 120, 40), .35 * k))
    img = shimmer(img, T, .6 * k)
    return whip(img, t)
def S15(t, T):
    img = rock_shot(t, T, t / (D + PAD), 1.25, 1.4)
    rx, ry, z = sp('rock', 'rock')
    return whip(frost(img, rx, ry, 300, eout(clamp(t / .6)), T), t)
def S16(t, T):
    c = wx('inside') - .15
    if t < c: return whip(crust_card(T, clamp(t / 2.2), t), t)
    img = rock_shot(t, T, (t - c) / (D + PAD - c), 1.6, 1.8, (.47, .52), (.45, .52)); rx, ry, z = sp('rock', 'rock')
    return whip(frost(img, rx, ry, 300, .5, T), t - c)
def S17(t, T):
    c = wx('meteorite') - .2
    if t < c:
        img = ptalk('mia_cu', T, t / c, 1.0, 1.08, (.5, .42), (.5, .4), .016); return whip(img, t)
    img = kb('hook', (t - c) / (D + PAD - c), 1.05, 1.12, (.5, .45), (.5, .43)); hx, hy, z = sp('hook', 'hole')
    img = dust_fall(img, T, hx, hy + 20, 90 * z, .7, 1200)
    return whip(img, t - c)
def museum_shot(u, z0, z1, c1=(.5, .47)):
    img = kb('museum', u, z0, z1, (.5, .5), c1) * 1.5 + 6; rx, ry, z = sp('museum', 'rock')
    return sk(img, lambda cv: (E.glow(cv, rx, ry - 40 * z, 260 * z, (255, 205, 150), .28), E.glow(cv, rx, ry - 400 * z, 500 * z, (255, 190, 120), .1)))
def S18(t, T):
    c = wx('famous') - .2
    if t < c:
        img = museum_shot(t / c, 1.0, 1.06); return whip(img, t)
    return whip(calendar_card(T, clamp((t - c) / 2.2), t), t - c)
def S19(t, T):
    c = wx('sylacauga') - .2
    if t < c: return whip(kb('y1954', t / c, 1.0, 1.08, (.5, .5), (.48, .5)), t)
    return whip(kb('y1954', (t - c) / (D + PAD - c), 1.3, 1.4, (.65, .55), (.62, .55)), t - c)
def S20(t, T):
    img = kb('y1954', t / (D + PAD), 1.5, 1.65, (.35, .6), (.35, .6))
    return whip(img, t)
def S21(t, T):
    c = wx('crashed') - .2
    if t < c: return whip(grapefruit_card(T, clamp(t / 2.6), t), t)
    img = kb('y1954', (t - c) / (D + PAD - c), 1.25, 1.4, (.45, .32), (.45, .36)); hx, hy, z = sp('y1954', 'hole')
    img = debris_burst(img, t - c, hx, hy + 10, 1.0)
    img = dust_fall(img, T, hx, hy + 20, 100 * z, .8, 1200)
    return shake(flash(whip(img, t - c), t - c, 130, 8), t - c, 26, 4)
def S22(t, T):
    c = wx('left') - .2
    if t < c:
        img = kb('y1954', t / c, 1.6, 1.75, (.73, .55), (.73, .55)); rx, ry, z = sp('y1954', 'radio')
        img = sk(img, lambda cv: impact_star(cv, rx, ry, 70, clamp(1 - abs(t - .25) * 2.5)))
        return shake(whip(img, t), t - .2, 20, 5)
    img = kb('y1954', (t - c) / (D + PAD - c), 1.45, 1.6, (.32, .6), (.34, .6)); sx, sy, z = sp('y1954', 'sofa')
    img = sk(img, lambda cv: impact_star(cv, sx, sy, 80, clamp(1 - (t - c) * 1.5)))
    return whip(img, t - c)
def S23(t, T):
    c = wx('her') - .15
    if t < c: return whip(kb('y1954', t / c, 1.0, 1.05, (.5, .5), (.5, .48)) * (.9 + .1 * math.sin(T)), t)
    return whip(museum_shot((t - c) / (D + PAD - c), 1.0, 1.2), t - c)
def S24(t, T):
    c = wx('and') - .15
    if t < c: return whip(calendar_card(T, clamp(t / 2.4), t, 1954, 2026, '72 YEARS AGO TODAY'), t)
    cc = (D + PAD) - .55
    if t < cc:
        img = kb('nap', (t - c) / (cc - c), 1.0, 1.1, (.5, .5), (.52, .5)); return whip(tint(img, (40, 70, 140), .12), t - c)
    u = t - cc; return whip(hook_shot(-.12 + u * .2, T), u, vertical=True)

# ---------------------------------------------------------------- overlays
def overlays():
    wo = lambda *a, **k: wx(*a, **k) - XF
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'A ROCK FROM SPACE|JUST HIT LEO', 'y': .11}]
    if idx == 1: o += [{'type': 'label', 'text': '1 MINUTE EARLIER', 'pos': [.5, .12], 'color': BLUE, 'from': .05}]
    if idx == 2: o += [{'type': 'label', 'text': 'MIA', 'pos': [.5, .12], 'color': RED, 'from': .1}]
    if idx == 3: o += [{'type': 'badge', 'value': '~35,000', 'unit': 'MPH', 'pos': [.5, .13], 'from': wo('thirty') - .1, 'size': 84}]
    if idx == 5: o += [{'type': 'label', 'text': 'A METEOR', 'pos': [.5, .12], 'color': ORANGE, 'from': wo('glows') - .1}]
    if idx == 7: o += [{'type': 'label', 'text': 'THE GLOW GOES OUT', 'pos': [.5, .12], 'color': GREY, 'from': wo('glow') - .1}]
    if idx == 9: o += [{'type': 'label', 'text': 'MIA', 'pos': [.5, .12], 'color': RED, 'from': .1}]
    if idx == 10: o += [{'type': 'label', 'text': "LEO'S HOUSE", 'pos': [.5, .12], 'color': YEL, 'from': .1}]
    if idx == 13: o += [{'type': 'label', 'text': 'LEO', 'pos': [.5, .12], 'color': YEL, 'from': .1}]
    if idx == 14: o += [{'type': 'label', 'text': 'BURNING HOT?', 'pos': [.5, .12], 'color': ORANGE, 'from': wo('burn') - .2}]
    if idx == 15: o += [{'type': 'label', 'text': 'COLD!', 'pos': [.5, .12], 'color': BLUE, 'from': .05}]
    if idx == 17: o += [{'type': 'label', 'text': 'A METEORITE', 'pos': [.5, .12], 'color': YEL, 'from': wo('meteorite') - .1}]
    if idx == 19: o += [{'type': 'datestamp', 'text': 'SYLACAUGA, ALABAMA · NOV 30, 1954'}]
    if idx == 20: o += [{'type': 'label', 'text': 'ANN HODGES (TRUE STORY)', 'pos': [.5, .12], 'color': YEL, 'from': .05}]
    if idx == 21: o += [{'type': 'badge', 'value': '8.5', 'unit': 'POUNDS', 'pos': [.5, .13], 'from': wo('eight') - .1, 'size': 84}]
    if idx == 22: o += [{'type': 'label', 'text': 'A HUGE BRUISE', 'pos': [.5, .12], 'color': RED, 'from': wo('left') - .1}]
    if idx == 23: o += [{'type': 'label', 'text': 'ALABAMA MUSEUM OF NATURAL HISTORY', 'pos': [.5, .12], 'color': WHITE, 'from': wo('her') - .1}]
    if idx == 24: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'from': .1}]
    return o

TG = [0.0]
FN = globals()[f'S{idx}']
os.makedirs(f'{ROOT}/s{idx}', exist_ok=True)
if len(sys.argv) > 2:
    for ts in sys.argv[2:]:
        t = float(ts); TG[0] = t + T0; img = FN(t, t + T0); cv2.imwrite(f'{ROOT}/still_{idx}_{ts}.jpg', np.clip(img, 0, 255).astype(np.uint8)[::2, ::2], [cv2.IMWRITE_JPEG_QUALITY, 85])
    sys.exit()
for f in (range(1, NF + 1) if not os.environ.get('META_ONLY') else []):
    t = (f - 1) / FPS; TG[0] = t + T0; img = FN(t, t + T0)
    cv2.imwrite(f'{ROOT}/s{idx}/f_{f:04d}.png', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
json.dump({'frames': NF, 'overlays': overlays()}, open(f'{ROOT}/s{idx}/meta.json', 'w'))
print('scene', idx, 'frames', NF)
