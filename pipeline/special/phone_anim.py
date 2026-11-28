"""Animate every scene of "Leo's phone caught fire under his pillow" over its Cycles plates (phone_plate.py):
2D camera moves and cuts, smoke, heat glow and shimmer, flames, sparks, and the graphics (battery cutaway, thermal runaway,
thermometer vs oven, warning signs, the Note7 recall/flight ban, Nebraska, the two battery flaws, the safe-charging checklist).
python3 phone_anim.py <scene> [still_times...]  ->  phone/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os, random
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/phone'; CFG = json.load(open(f'{ROOT}/topic.json'))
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
        if name == 'phone': im = 255 * (im / 255) ** 1.35 * np.float32([.8, .9, 1.05])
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

# ---------------------------------------------------------------- graphics cards (kept above the caption line, y < ~1120)
def bg(name, s=9, k=.33, z=1.12): return blur(kb(name, .5, z, z + .03), s) * k
def clock_card(T, u):
    img = bg('room', 8, .4)
    def f(c):
        g = eout(clamp(u * 3)); rrect(c, 190, 470, 700, 330, 50, (10, 10, 12), g); rrect(c, 190, 470, 700, 330, 50, (60, 60, 66), g, 6)
        mm = int(u * 2.9) % 60
        text(c, f'2:0{min(mm, 9)}', 540, 720, 230, (255, 50, 40), g)
        text(c, 'AM', 820, 560, 50, (255, 80, 60), g)
    return skc(img, f)
def trap_card(T, u):
    """cross-section: phone under the pillow, heat arrows bouncing back down"""
    img = bg('pillow', 8, .35)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 400, 900, 700, g)
        text(c, 'UNDER THE PILLOW', 540, 480, 54, WHITE, g)
        rrect(c, 160, 900, 760, 60, 20, (200, 205, 215), g)                      # mattress
        p = skia.Path(); p.moveTo(170, 880); p.cubicTo(250, 620, 830, 620, 910, 880); p.close(); c.drawPath(p, E.P(E.C(225, 228, 235, 255 * g)))   # pillow
        rrect(c, 430, 862, 220, 26, 8, (20, 22, 28), g); rrect(c, 438, 866, 204, 10, 4, (255, 120, 40), g * (.6 + .4 * math.sin(T * 8)))
        for k in range(5):
            a = (T * .9 + k / 5) % 1; x = 470 + k * 35; y = 850 - 140 * (a if a < .5 else 1 - a) * 2
            c.drawCircle(x, y, 13, E.P(E.C(255, 110 + 60 * (1 - a), 40, 230 * g)))
        g2 = eout(clamp(u * 3 - 1.2)); text(c, 'HEAT TRAPPED', 540, 1060, 70, ORANGE, g2)
    return skc(img, f)
def guide_card(T, u):
    img = bg('pillow', 9, .33)
    def f(c):
        g = eout(clamp(u * 3)); rrect(c, 170, 360, 740, 740, 30, (196, 200, 208), g)
        text(c, "iPHONE SAFETY GUIDE", 540, 450, 50, (30, 34, 44), g)
        for k in range(4): rrect(c, 230, 500 + k * 50, 620 - (k % 2) * 140, 16, 8, (175, 180, 190), g)
        g2 = eout(clamp(u * 3 - .7)); rrect(c, 210, 730, 660, 330, 24, (215, 190, 110), g2)
        for k, ln in enumerate(["Don't sleep on a device", "or place it under a", "blanket, PILLOW or your", "body when connected", "to power."]):
            text(c, ln, 540, 790 + k * 56, 44, (30, 34, 44), g2)
    return skc(img, f)
def cell(c, x, y, w, h, g, T, broken=0.0, heat=0.0):
    """lithium-ion cell cutaway: anode (graphite, dark) / separator (white) / cathode (blue-grey) layers in electrolyte"""
    rrect(c, x, y, w, h, 26, (60, 66, 78), g); rrect(c, x + 12, y + 12, w - 24, h - 24, 18, (40, 120, 90), g * .35)
    n = 5; lh = (h - 60) / (n * 3)
    for k in range(n):
        y0 = y + 30 + k * 3 * lh
        c.drawRect(skia.Rect.MakeXYWH(x + 30, y0, w - 60, lh * .9), E.P(E.C(40, 40, 44, 255 * g)))
        c.drawRect(skia.Rect.MakeXYWH(x + 30, y0 + lh, w - 60, lh * .5), E.P(E.C(235, 235, 240, 255 * g)))
        c.drawRect(skia.Rect.MakeXYWH(x + 30, y0 + lh * 1.7, w - 60, lh * .9), E.P(E.C(110, 140, 185, 255 * g)))
    if broken > 0:
        bx, by = x + w * .55, y + 30 + 2 * 3 * lh + lh * 1.2
        E.glow(c, bx, by, 160 * broken, (255, 230, 140), 1.0 * broken)
        for k in range(8):
            a = k * .8 + T * 6; c.drawLine(bx, by, bx + math.cos(a) * 60 * broken, by + math.sin(a) * 60 * broken, E.P(E.C(255, 250, 200, 255 * broken), 'stroke', 5))
    if heat > 0:
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 26, 26), E.P(E.C(255, 60, 20, 150 * heat * g)))
def battery_card(T, u, t, stage=0):
    img = bg('phone', 9, .3)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 360, 900, 760, g)
        if stage == 0:
            text(c, 'LITHIUM-ION BATTERY', 540, 440, 56, WHITE, g)
            cell(c, 230, 480, 620, 420, g, T)
            g2 = eout(clamp((t - wx('thin')) * 3)); g3 = eout(clamp((t - wx('flammable')) * 3))
            text(c, 'THIN LAYERS', 540, 980, 58, YEL, g2); text(c, '+ FLAMMABLE LIQUID', 540, 1060, 58, ORANGE, g3)
        else:
            text(c, 'INTERNAL SHORT', 540, 440, 56, WHITE, g)
            b = eout(clamp((t - wx('touch')) * 3)); h_ = clamp((t - wx('heating')) * 1.2)
            cell(c, 230, 480, 620, 420, g, T, b * (.7 + .3 * math.sin(T * 30)), h_)
            text(c, 'SEPARATOR FAILS → SHORT', 540, 1000, 50, YEL, b)
    return skc(img, f)
def runaway_card(T, u, t):
    img = bg('phone', 9, .3)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 360, 900, 760, g, ORANGE)
        text(c, 'THERMAL RUNAWAY', 540, 450, 64, ORANGE, g)
        cx, cy, r = 540, 760, 200
        for k in range(3):
            a0 = math.radians(k * 120 + T * 90); a1 = a0 + math.radians(100)
            p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(cx - r, cy - r, cx + r, cy + r), math.degrees(a0), 100); c.drawPath(p, E.P(E.C(255, 110, 40, 255 * g), 'stroke', 18))
            arrow(c, cx + math.cos(a1 - .05) * r, cy + math.sin(a1 - .05) * r, cx + math.cos(a1) * r, cy + math.sin(a1) * r, (255, 110, 40), g, 2)
        text(c, 'HEAT', cx, cy - 10, 70, WHITE, g); text(c, '→ MORE HEAT', cx, cy + 60, 46, YEL, g)
        text(c, 'self-heating chain reaction', 540, 1060, 44, GREY, eout(clamp(u * 3 - 1)))
    return skc(img, f)
def thermo(c, x, y, h, frac, col, label, val, a, sub=None):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 34, y, 68, h), 34, 34), E.P(E.C(30, 38, 52, 255 * a)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 34, y, 68, h), 34, 34), E.P(E.C(*WHITE, 200 * a), 'stroke', 5))
    fh = (h - 40) * frac; c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 20, y + h - 20 - fh, 40, fh), 20, 20), E.P(E.C(*col, 255 * a)))
    c.drawCircle(x, y + h + 30, 62, E.P(E.C(*col, 255 * a))); c.drawCircle(x, y + h + 30, 62, E.P(E.C(*WHITE, 200 * a), 'stroke', 5))
    text(c, val, x, y - 30, 72, col, a); text(c, label, x, y + h + 140, 44, WHITE, a)
    if sub: text(c, sub, x, y + h + 190, 34, GREY, a)
def temp_card(T, u, t):
    img = bg('phone', 9, .3)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 360, 900, 800, g)
        g1 = eout(clamp(u * 2.5)); thermo(c, 330, 520, 380, .02 + .93 * g1, (255, 90, 30), 'BATTERY', '570°F+', g, '(300°C+)')
        g2 = eout(clamp((t - wx('hotter')) * 2.5)); thermo(c, 750, 520, 380, .02 + .8 * g2, (255, 200, 60), 'MOST OVENS', '~500–550°F', g2, 'max setting')
    return skc(img, f)
def warn_card(T, u, t, base):
    img = base
    def f(c):
        items = [('hiss', 'HISS / POP', '🔊'), ('smell', 'STRANGE SMELL', ''), ('smoke', 'SMOKE', '')]
        for k, (w, lab, _) in enumerate(items):
            g = eout(clamp((t - wx(w) + .1) * 4)); y = 400 + k * 150
            if g <= 0: continue
            rrect(c, 170, y, 740, 120, 30, (14, 20, 30), g * .9); rrect(c, 170, y, 740, 120, 30, ORANGE, g, 5)
            c.drawCircle(250, y + 60, 34, E.P(E.C(*ORANGE, 255 * g))); text(c, str(k + 1), 250, y + 80, 52, (20, 20, 24), g)
            text(c, lab, 320, y + 82, 62, WHITE, g, False)
    return skc(img, f)
def steps_card(T, u, t, base):
    def f(c):
        items = [('get', 'GET OUT'), ('shut', 'SHUT THE DOOR'), ('call', 'CALL 911')]
        for k, (w, lab) in enumerate(items):
            g = eout(clamp((t - wx(w) + .1) * 4)); y = 360 + k * 150
            if g <= 0: continue
            rrect(c, 170, y, 740, 120, 30, (14, 20, 30), g * .92); rrect(c, 170, y, 740, 120, 30, GREEN, g, 5)
            check(c, 255, y + 58, 1.0, GREEN, g); text(c, lab, 330, y + 82, 64, WHITE, g, False)
    return sk(base, f)
def phone_icon(c, x, y, s, a, scr=(40, 50, 70), hot=0.0, T=0.0):
    rrect(c, x - 70 * s, y - 140 * s, 140 * s, 280 * s, 22 * s, (20, 22, 26), a); rrect(c, x - 62 * s, y - 128 * s, 124 * s, 256 * s, 14 * s, scr, a)
    if hot > 0: E.glow(c, x, y, 220 * s, (255, 100, 30), .8 * hot * (.8 + .2 * math.sin(T * 12)))
def plane_icon(c, x, y, s, a, col=(230, 235, 245)):
    p = skia.Path()
    pts_ = [(0, -200), (22, -150), (22, -40), (190, 40), (190, 75), (22, 30), (18, 140), (70, 180), (70, 205), (0, 185), (-70, 205), (-70, 180), (-18, 140), (-22, 30), (-190, 75), (-190, 40), (-22, -40), (-22, -150)]
    p.moveTo(x + pts_[0][0] * s, y + pts_[0][1] * s)
    for px, py in pts_[1:]: p.lineTo(x + px * s, y + py * s)
    p.close(); c.drawPath(p, E.P(E.C(*col, 255 * a)))
def ban_card(T, u, t):
    img = bg('hook', 9, .3)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 110, 360, 860, 760, g, RED)
        plane_icon(c, 540, 720, 1.25, g)
        g2 = eout(clamp((t - wx('banned')) * 3))
        c.drawCircle(540, 720, 270, E.P(E.C(*RED, 255 * g2), 'stroke', 30))
        c.drawLine(540 - 190, 720 - 190, 540 + 190, 720 + 190, E.P(E.C(*RED, 255 * g2), 'stroke', 30))
        text(c, 'BANNED ON US FLIGHTS', 540, 1070, 58, RED, g2)
    return skc(img, f)
def recall_card(T, u, t, n0=0.0, n1=1.0, sub='', label='RECALLED IN THE US'):
    img = bg('hook', 9, .3)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 110, 360, 860, 770, g)
        for k in range(5):
            phone_icon(c, 260 + k * 140, 640, .6 + .12 * (k == 2), g, (40, 55, 80), hot=.5 if k % 2 == 0 else 0, T=T + k)
        rrect(c, 230, 840, 620, 140, 20, RED, g * eout(clamp(u * 3 - .5)), 10)
        v = n0 + (n1 - n0) * eout(clamp(u * 1.6 - .2))
        text(c, f'{v:.1f} MILLION', 540, 940, 82, RED, g * eout(clamp(u * 3 - .5)))
        text(c, label, 540, 1040, 50, WHITE, g)
        if sub: text(c, sub, 540, 1095, 38, GREY, g)
    return skc(img, f)
NE = [(-104.05, 43.0), (-98.5, 43.0), (-97.9, 42.85), (-97.2, 42.85), (-96.6, 42.55), (-96.4, 42.3), (-96.15, 41.9), (-96.0, 41.5), (-95.88, 41.2),
      (-95.85, 40.85), (-95.7, 40.55), (-95.31, 40.0), (-102.05, 40.0), (-102.05, 41.0), (-104.05, 41.0)]
def nebraska_card(T, u, t):
    img = bg('hook', 9, .3)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 90, 380, 900, 720, g)
        x0, x1, y0, y1 = -104.2, -95.2, 39.8, 43.2; sx = 820 / (x1 - x0); sy = sx * 1.3
        P_ = lambda lo, la: (130 + (lo - x0) * sx, 900 - (la - y0) * sy)
        p = skia.Path(); p.moveTo(*P_(*NE[0]))
        for lo, la in NE[1:]: p.lineTo(*P_(lo, la))
        p.close(); c.drawPath(p, E.P(E.C(40, 70, 110, 255 * g))); c.drawPath(p, E.P(E.C(*WHITE, 230 * g), 'stroke', 6))
        c.save(); c.clipPath(p)
        r_ = random.Random(3); fill = eout(clamp(u * 1.4))
        for k in range(int(420 * fill)):
            x, y = r_.uniform(130, 950), r_.uniform(480, 900)
            c.drawCircle(x, y, 7, E.P(E.C(*YEL, 230 * g)))
        c.restore()
        text(c, 'NEBRASKA', 540, 470, 60, WHITE, g)
        text(c, '~2 MILLION PEOPLE', 540, 1010, 56, YEL, eout(clamp(u * 3 - 1)))
    return skc(img, f)
def flaws_card(T, u, t):
    img = bg('phone', 9, .3)
    def f(c):
        g = eout(clamp(u * 3)); panel(c, 70, 360, 940, 790, g)
        for k, (lab, l1, l2) in enumerate([('BATTERY A', 'corner too tight:', 'layers bent'), ('BATTERY B', 'welding bumps', 'pierced the separator')]):
            gk = eout(clamp(u * 3 - .4 - k * .9)); x = 100 + k * 450
            text(c, lab, x + 210, 440, 52, YEL, gk)
            rrect(c, x + 40, 480, 340, 380, 22, (60, 66, 78), gk)
            for j in range(6):
                yy = 510 + j * 58
                if k == 0:   # layers squeezed/bent in the upper-right corner
                    pth = skia.Path(); pth.moveTo(x + 70, yy); pth.lineTo(x + 280, yy); pth.cubicTo(x + 320, yy, x + 330, yy + 30 - j * 4, x + 350, yy + 40 - j * 6)
                    c.drawPath(pth, E.P(E.C(*((235, 235, 240) if j % 2 else (110, 140, 185)), 255 * gk), 'stroke', 14))
                else:
                    c.drawLine(x + 70, yy, x + 350, yy, E.P(E.C(*((235, 235, 240) if j % 2 else (110, 140, 185)), 255 * gk), 'stroke', 14))
            if k == 0: c.drawCircle(x + 335, 520, 50, E.P(E.C(*RED, 255 * gk), 'stroke', 8))
            else:
                bx, by = x + 210, 600
                p = skia.Path(); p.moveTo(bx - 18, by + 40); p.lineTo(bx, by - 40); p.lineTo(bx + 18, by + 40); p.close(); c.drawPath(p, E.P(E.C(200, 200, 210, 255 * gk)))
                c.drawCircle(bx, by, 60, E.P(E.C(*RED, 255 * gk), 'stroke', 8))
            text(c, l1, x + 210, 930, 40, WHITE, gk); text(c, l2, x + 210, 980, 40, WHITE, gk)
        text(c, 'two makers, two different flaws', 540, 1080, 42, GREY, eout(clamp(u * 3 - 2)))
    return skc(img, f)
def safe_card(T, u, t, base):
    def f(c):
        items = [('hard', 'HARD SURFACE', True), ('trusted', 'TRUSTED CHARGER', True), ('never', 'NOT IN BED', True)]
        for k, (w, lab, ok) in enumerate(items):
            g = eout(clamp((t - wx(w) + .1) * 4)); y = 360 + k * 150
            if g <= 0: continue
            rrect(c, 170, y, 740, 120, 30, (14, 20, 30), g * .92); rrect(c, 170, y, 740, 120, 30, GREEN, g, 5)
            check(c, 255, y + 58, 1.0, GREEN, g); text(c, lab, 330, y + 82, 60, WHITE, g, False)
    return sk(base, f)

# ---------------------------------------------------------------- scenes
def hook_shot(t, T, z0=1.3, z1=1.45, k=1.0):
    img = kb('hook', clamp(t / 3.2), z0, z1, (.45, .45), (.47, .44))
    px, py, z = sp('hook', 'pedge')
    img = heat_glow(img, px, py, 260 * z, 1.0, T)
    img = smoke(img, T, px, py - 10, 1.0 * k, 280, 1300, (95, 95, 100))
    img = flames(img, T, px, py + 8, 1.2 * z / 1.3, .9 * k)
    img = sparks(img, T, px, py - 40, .7 * k)
    return shift(img, 3 * math.sin(T * 31), 2 * math.cos(T * 23))
def S0(t, T): return flash(hook_shot(t, T), t + .15, 60, 6)

def S1(t, T):
    c = wx('leo') - .1
    if t < c: return clock_card(T, clamp(t / .6))
    u = t - c; img = kb('room', u / (D + PAD - c), 1.05, 1.3, (.42, .48), (.32, .5))
    px, py, z = sp('room', 'phone'); img = heat_glow(img, px, py, 90 * z, .35, T, (90, 140, 255))
    return whip(img, u)

def S2(t, T):
    c = wx('heat') - .15
    if t < c:
        img = kb('pillow', t / c, 1.0, 1.15, (.5, .5), (.55, .55)); px, py, z = sp('pillow', 'pedge')
        return heat_glow(img, px, py, 160 * z, .3, T, (120, 160, 255))
    return whip(trap_card(T, clamp((t - c) / 1.6)), t - c)

def S3(t, T):
    c = wx('says') - .1
    if t < c:
        img = kb('pillow', t / c, 1.15, 1.3, (.55, .55), (.62, .58)); px, py, z = sp('pillow', 'pedge')
        return shimmer(heat_glow(img, px, py, 180 * z, .45, T, (255, 140, 60)), T, .6)
    return whip(guide_card(T, clamp((t - c) / 1.4)), t - c)

def S4(t, T):
    c = wx('lithiumion') - .15
    if t < c:
        img = kb('phone', t / c, 1.0, 1.12, (.5, .5), (.5, .52)); px, py, z = sp('phone', 'phone')
        return shimmer(heat_glow(img, px, py, 260, .35, T), T, .4)
    return whip(battery_card(T, clamp((t - c) / 1.2), t, 0), t - c)

def S5(t, T): return battery_card(T, 1.0, t, 1) if t > .3 else whip(battery_card(T, 1.0, t, 1), t)

def S6(t, T):
    c = wx('its') - .1
    if t < c:
        img = kb('phone', t / c, 1.15, 1.3, (.5, .52), (.5, .55)); px, py, z = sp('phone', 'phone')
        img = heat_glow(img, px, py, 320, .7 + .3 * (t / c), T); return shimmer(img, T, .7)
    return whip(runaway_card(T, clamp((t - c) / 1.0), t), t - c)

def S7(t, T): return whip(temp_card(T, clamp(t / 1.2), t), t)

def S8(t, T):
    img = kb('phone', t / (D + PAD), 1.2, 1.45, (.5, .5), (.5, .56)); px, py, z = sp('phone', 'phone')
    img = heat_glow(img, px, py, 340, .9, T); img = shimmer(img, T, .7)
    s = wx('smoke') - .1; p = wx('pop')
    img = smoke(img, T, px, py, clamp((t - wx('smell')) / 1.0) * .7 + clamp((t - s) / .6) * .5, 240, 1400, (135, 132, 130))
    if t > p - .05: img = shake(img, t - p + .05, 14, 6)
    img = whip(img, t)
    return warn_card(T, 1, t, img)

def smoky_bg(name, t, u, z0, z1, c0, c1, T, k=.5):
    img = kb(name, u, z0, z1, c0, c1); img = haze_room(img, .35 * k)
    if 'pedge' in pts(name):
        px, py, z = sp(name, 'pedge'); img = heat_glow(img, px, py, 240 * z, .7, T); img = smoke(img, T, px, py, k, 220, 1100)
    return img
def S9(t, T):
    img = ptalk('kai_cu', T, t / (D + PAD), 1.0, 1.12, (.5, .42), (.5, .4), .014)
    img = heat_glow(img, 0, 900, 500, .4, T); return whip(haze_room(img, .2), t)
def S10(t, T):
    img = ptalk('leo_cu', T, t / (D + PAD), 1.0, 1.12, (.48, .42), (.45, .4), .014)
    img = heat_glow(img, 900, 1050, 380, .7, T); img = smoke(img, T, 900, 1100, .5, 200, 1100)
    return whip(haze_room(img, .2), t)
def S11(t, T):
    img = ptalk('kai_cu', T, t / (D + PAD), 1.2, 1.3, (.5, .38), (.5, .37), .016)
    img = heat_glow(img, 0, 900, 500, .5, T); return shake(whip(haze_room(img, .25), t), t, 10, 5)

def S12(t, T):
    c = wx('burst') - .1
    if t < c:
        img = smoky_bg('hook', t, t / c, 1.05, 1.15, (.5, .48), (.48, .47), T, .9)
        return haze_room(img, .25 + .2 * t / c)
    u = t - c; img = hook_shot(u + 1.0, T, 1.35, 1.5, 1.0)
    return flash(whip(img, u), u, 110, 6, (.6, .8, 1))

def S13(t, T):
    img = kb('hall', t / (D + PAD), 1.05, 1.15, (.5, .5), (.5, .52))
    gx, gy, z = sp('hall', 'gap'); img = heat_glow(img, gx, gy, 220 * z, .6, T)
    img = smoke(img, T, gx, gy, .25, 160, 300)
    return steps_card(T, 1, t, whip(img, t))

def S14(t, T):
    c = wx('it', nth=1) - .1
    if t < c:
        img = kb('hook', t / c, 1.5, 1.6, (.46, .47), (.46, .47)); px, py, z = sp('hook', 'pedge')
        img = smoke(img, T, px, py, .7, 220, 1100); img = heat_glow(img, px, py, 240 * z, .8, T)
        return flames(img, T, px, py, .8, .6 + .3 * math.sin(T * 2))
    u = t - c; img = kb('hall', u / (D + PAD - c), 1.3, 1.55, (.48, .62), (.46, .7))
    gx, gy, z = sp('hall', 'gap'); k = .4 + .6 * clamp(math.sin(u * 2.2) ** 2)
    img = heat_glow(img, gx, gy, 260 * z, k, T); img = smoke(img, T, gx, gy, .3 * k, 160, 280)
    return whip(img, u)

def S15(t, T):
    c = wx('banned') - .6
    if t < c:
        img = kb('hook', t / c, 1.0, 1.1, (.5, .5), (.5, .48)); img = img * .55 + np.repeat(img.mean(2, keepdims=True), 3, 2) * .45
        return flash(img, t, 90, 6) * .8
    return whip(ban_card(T, clamp((t - c) / 1.2), t), t - c)

def S16(t, T): return whip(recall_card(T, clamp(t / 1.4), t, 0, 1.0, 'SEPTEMBER 2016 · GALAXY NOTE7', 'RECALLED IN THE US'), t)
def S17(t, T): return whip(recall_card(T, clamp(t / 2.2), t, 1.0, 1.9, 'REPLACEMENT PHONES OVERHEATED TOO', 'TOTAL US RECALL'), t)
def S18(t, T): return whip(nebraska_card(T, clamp(t / 1.8), t), t)
def S19(t, T): return whip(flaws_card(T, clamp(t / 2.6), t), t)
def S20(t, T):
    img = kb('stand', t / (D + PAD), 1.0, 1.15, (.5, .52), (.52, .5))
    px, py, z = sp('stand', 'sphone')
    img = sk(img, lambda cv: (E.glow(cv, px, py, 120 * z, (120, 255, 150), .3)))
    return safe_card(T, 1, t, whip(img, t))
def S21(t, T):
    c = (D + PAD) - .8
    if t < c:
        img = kb('room', t / c, 1.1, 1.35, (.4, .48), (.33, .5)); px, py, z = sp('room', 'phone')
        img = heat_glow(img, px, py, 120 * z, .5 + .4 * t / c, T, (255, 120, 40))
        return img
    u = t - c; return whip(hook_shot(0, T), u, vertical=True)

# ---------------------------------------------------------------- overlays
def overlays():
    wo = lambda *a, **k: wx(*a, **k) - XF
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'HIS PHONE CAUGHT FIRE|UNDER HIS PILLOW', 'y': .11}]
    if idx == 1: o += [{'type': 'label', 'text': 'STILL CHARGING', 'pos': [.5, .12], 'color': BLUE, 'from': wo('still') - .1}]
    if idx == 3: o += [{'type': 'label', 'text': "APPLE'S OWN WARNING", 'pos': [.5, .12], 'color': YEL, 'from': wo('says') - .1}]
    if idx == 6: o += [{'type': 'label', 'text': 'HEAT → MORE HEAT', 'pos': [.5, .12], 'color': ORANGE, 'from': .1, 'to': wo('its') - .2}]
    if idx == 7: o += [{'type': 'badge', 'value': '570°F+', 'unit': 'IN THERMAL RUNAWAY (UL)', 'pos': [.5, .13], 'from': wo('five') - .1, 'size': 80}]
    if idx == 8: o += [{'type': 'label', 'text': 'WARNING SIGNS', 'pos': [.5, .12], 'color': ORANGE, 'from': .1}]
    if idx == 9: o += [{'type': 'label', 'text': 'KAI', 'pos': [.5, .12], 'color': GREEN, 'from': .1}]
    if idx == 10: o += [{'type': 'label', 'text': 'LEO', 'pos': [.5, .12], 'color': YEL, 'from': .1}]
    if idx == 12: o += [{'type': 'label', 'text': 'TOXIC FUMES', 'pos': [.5, .12], 'color': RED, 'from': wo('toxic') - .1}]
    if idx == 13: o += [{'type': 'label', 'text': 'FIRE DEPARTMENT ADVICE', 'pos': [.5, .12], 'color': WHITE, 'from': .1}]
    if idx == 14: o += [{'type': 'label', 'text': 'WATER MAY NOT STOP IT', 'pos': [.5, .12], 'color': BLUE, 'from': .1, 'to': wo('it', nth=1) - .2},
                        {'type': 'label', 'text': 'CAN REIGNITE HOURS LATER', 'pos': [.5, .12], 'color': ORANGE, 'from': wo('it', nth=1) - .1}]
    if idx == 15: o += [{'type': 'label', 'text': 'THE TWIST', 'pos': [.5, .12], 'color': YEL, 'from': .1}]
    if idx == 16: o += [{'type': 'datestamp', 'text': 'USA · SEPTEMBER 15, 2016'}]
    if idx == 17: o += [{'type': 'datestamp', 'text': 'USA · OCTOBER 13, 2016'}]
    if idx == 18: o += [{'type': 'label', 'text': '1.9 MILLION PHONES', 'pos': [.5, .12], 'color': RED, 'from': .1}]
    if idx == 19: o += [{'type': 'label', 'text': "SAMSUNG'S INVESTIGATION (2017)", 'pos': [.5, .12], 'color': WHITE, 'from': .1}]
    if idx == 21: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'from': .1}]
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
