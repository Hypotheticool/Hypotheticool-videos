"""Animate every scene of "Leo's car died on the train tracks" over its Cycles plates (rail_plate.py): 2D camera moves, cuts,
flashing crossing lights, headlight flares, brake sparks, top-down escape diagrams and stat cards.
python3 rail_anim.py <scene> [still_times...]  ->  rail/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/rail'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, BLUE, RED, GREEN, ORANGE, GREY, ENSB = (255, 222, 40), (255, 255, 255), (130, 200, 255), (255, 80, 70), (90, 255, 150), (255, 150, 40), (150, 160, 175), (40, 110, 255)

def wt(word, line=None, end=False):
    ln = E.shown(CFG['lines'][idx if line is None else line]); words = ln.split()
    clip = D - E.lead(idx) - E.GAP; tt = E.word_times(ln, clip)
    for k, w in enumerate(words):
        if word.lower() in w.lower(): return XF + E.lead(idx) + tt[k][1 if end else 0]
    raise KeyError(word)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.6)[..., None]
GRADE = {'hook': .7, 'wide': 1.25, 'signal': 1.2, 'cu_leo': 1.25, 'cu_kai': 1.3, 'cu_mia': 1.25, 'train_far': .95, 'train_near': 1.05,
         'out': 1.2, 'run_wrong': 1.2, 'escape': 1.2, 'ens': 1.1, 'pass': 1.2, 'safe': 1.1}
PL = {}; PJ = {}
def plate(name):
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W:
            im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
            im = np.clip(im * 1.6 - cv2.GaussianBlur(im, (0, 0), 2.2) * .6, 0, 255)    # unsharp after upscaling
        im = im.astype(np.float32) * GRADE.get(name, 1.2); lum = np.clip(im.mean(2, keepdims=True) / 255, 0, 1)
        im = im * .9 + (1 - lum) * np.float32([30, 14, 2]) * .9 - 3      # BGR: navy shadows, warm highlights stay
        im = im * (.92 + .08 * lum) * VIGM
        PL[name] = np.clip(im, 0, 255)
        try: PJ[name] = json.load(open(f'{ROOT}/plates/{name}.json'))
        except Exception: PJ[name] = {}
    return PL[name]

def pts(name, key):
    plate(name); v = PJ[name].get(key, [])
    return [(p[0], p[1]) for p in v if p[2] > 0 and -.2 < p[0] < 1.2 and -.2 < p[1] < 1.2]

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot0=0.0, rot1=None, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    rot = rot0 if rot1 is None else rot0 + (rot1 - rot0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    M = cv2.getRotationMatrix2D((cx, cy), rot, z); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def shake(img, t, amp=10, decay=3.0):
    a = amp * math.exp(-t * decay)
    if a < .5: return img
    return shift(img, a * math.sin(t * 71), a * math.cos(t * 53))
def rumble(img, T, amp=4): return shift(img, amp * math.sin(T * 61), amp * .7 * math.cos(T * 47))
def talk(t, amp=.006): return 1 + amp * (math.sin(t * 17) * .6 + math.sin(t * 11) * .4)
def ptalk(name, t, u, z0, z1, c0=(.5, .5), c1=(.5, .5), amp=.008, im=None):
    img = kb(name, u, z0, z1, c0, c1, im=im)
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, talk(t, amp)), (W, H), borderMode=cv2.BORDER_REFLECT)
def whip(img, t, dur=.12, vertical=False):
    if t >= dur: return img
    k = int(70 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((k, 1) if vertical else (1, k), np.float32); ker[...] = 1 / k
    return cv2.filter2D(img, -1, ker)
def hblur(img, k):
    k = int(k) | 1
    if k < 3: return img
    ker = np.zeros((1, k), np.float32); ker[...] = 1 / k; return cv2.filter2D(img, -1, ker)
def flash(img, t, k=220, decay=7, col=(1, 1, 1)): return img + k * math.exp(-max(t, 0) * decay) * np.float32(col)[None, None, :]
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img

def sk(img, fn):
    a = np.clip(img, 0, 255).astype(np.uint8); bgra = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    s = skia.Surface(W, H); c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0)
    fn(c); return s.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def font(sz): return skia.Font(E.TF, sz)
def text(c, s, x, y, sz, col=WHITE, a=1.0, center=True):
    f = font(sz); w = f.measureText(s) if center else 0
    c.drawString(s, x - w / 2, y, f, E.P(E.C(0, 0, 0, 200 * a), 'stroke', max(6, sz // 8)))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*col, 255 * a)))
def bg_card(name, u, z=1.15, dk=.3, s=12): return blur(kb(name, u, z, z + .06), s) * dk

# ---------------------------------------------------------------- light effects (drawn on the plate before the camera move)
def glow(img, ptsl, r, col_bgr, k):
    lay = np.zeros_like(img)
    for x, y in ptsl: cv2.circle(lay, (int(x * W), int(y * H)), int(r), col_bgr, -1, cv2.LINE_AA)
    return img + (cv2.GaussianBlur(lay, (0, 0), r * .8) * 1.3 + cv2.GaussianBlur(lay, (0, 0), r * .25) * .7) * k
def xing(name, T, k=1.0, r=26):
    """crossing lights flash alternately (left/right) about once a second each, like real signals"""
    im = plate(name); on = int(T * 2.2) % 2
    for tag in ('sigA', 'sigB'):
        p = pts(name, f'{tag}_{on}')
        if p: im = glow(im, p, r, (20, 30, 255), 1.6 * k)
    return im
def headl(im, ptsl, T, k=1.0, r=40):
    if not ptsl: return im
    lay = np.zeros_like(im); fl = .92 + .08 * math.sin(T * 23)
    for x, y in ptsl:
        cv2.circle(lay, (int(x * W), int(y * H)), int(r), (230 * fl, 245 * fl, 255 * fl), -1, cv2.LINE_AA)
        cv2.line(lay, (int(x * W - r * 9), int(y * H)), (int(x * W + r * 9), int(y * H)), (200 * fl, 225 * fl, 255 * fl), max(2, int(r / 8)), cv2.LINE_AA)
    return im + (cv2.GaussianBlur(lay, (0, 0), r * .9) * 1.2 + cv2.GaussianBlur(lay, (0, 0), r * .15) * .6) * k
def redwash(img, T, k=1.0):
    on = .5 + .5 * math.sin(T * 2.2 * math.pi)
    return img + np.float32([0, 0, 60])[None, None, :] * on * k * VIGM
def glare(img, T, k=1.0, side=1.0):
    """blinding train headlight glare sweeping in from one side"""
    g = np.exp(-((XX - W * (.5 + .55 * side)) ** 2) / (2 * (W * .35) ** 2))[..., None] * (.85 + .15 * math.sin(T * 19))
    return img + g * np.float32([235, 245, 255]) * k
SPK = np.random.default_rng(3).random((60, 4))
def sparks(img, T, x, y, k=1.0, dirx=1.0):
    lay = np.zeros_like(img)
    for a, b, ph, s in SPK:
        u = (T * (1.5 + s) + ph) % 1; px = x * W + dirx * (40 + 380 * u) * (.4 + a); py = y * H - 140 * u * b + 220 * u * u
        L = 18 * (1 - u)
        cv2.line(lay, (int(px), int(py)), (int(px - dirx * L * 2), int(py + L * .3)), (90 * (1 - u), 200 * (1 - u), 255 * (1 - u)), 3, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.5) * 2.2 * k
def ring(img, x, y, r, T, col=YEL, a=1.0, label=None, ly=None, sz=58):
    def f(c):
        pr = 1 + .06 * math.sin(T * 8)
        c.drawCircle(x * W, y * H, r * pr, E.P(E.C(*col, 255 * a), 'stroke', 9)); c.drawCircle(x * W, y * H, r * pr, E.P(E.C(*col, 90 * a), 'stroke', 26, blur=12))
        if label: text(c, label, x * W, (ly if ly else y - (r + 30) / H) * H, sz, col, a)
    return sk(img, f)
def xmark(img, x, y, s, a=1.0):
    def f(c):
        c.drawLine(x * W - s, y * H - s, x * W + s, y * H + s, E.P(E.C(*RED, 235 * a), 'stroke', 22))
        c.drawLine(x * W + s, y * H - s, x * W - s, y * H + s, E.P(E.C(*RED, 235 * a), 'stroke', 22))
    return sk(img, f)

# ---------------------------------------------------------------- science cards
def mile_card(T, u):
    """a freight train at 55 mph needs more than a mile to stop: the stopping distance drawn as a line along the track (OLI, Union Pacific)"""
    img = bg_card('train_near', u, dk=.3)
    def f(c):
        text(c, 'FREIGHT TRAIN AT 55 MPH', W / 2, 560, 74, WHITE); text(c, 'EMERGENCY BRAKES ON', W / 2, 650, 60, RED, clamp(u * 4))
        x0, x1, y = 110, 970, 820
        c.drawRect(skia.Rect.MakeLTRB(x0, y - 6, x1, y + 6), E.P(E.C(90, 90, 100)))
        for k in range(44): c.drawRect(skia.Rect.MakeXYWH(x0 + k * 20, y - 16, 6, 32), E.P(E.C(70, 55, 40)))
        g = eout(u * 1.4); xe = x0 + (x1 - x0) * g
        c.drawRect(skia.Rect.MakeLTRB(x0, y - 10, xe, y + 10), E.P(E.C(*RED, 235)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(xe - 70, y - 60, 90, 60), 10, 10), E.P(E.C(*YEL)))   # the train
        c.drawCircle(xe + 14, y - 34, 9, E.P(E.C(255, 255, 255)))
        n = g * 1.0; text(c, f'{n:.2f} MILE' if g < .99 else '1 MILE+', W / 2, y + 170, 130, YEL, clamp(u * 3))
        text(c, 'and still sliding', W / 2, y + 260, 60, WHITE, clamp(u * 3 - 1.2) * (g > .95))
        text(c, 'Source: Operation Lifesaver, Union Pacific', W / 2, 1360, 38, GREY, clamp(u * 3 - .6))
    return sk(img, f)

def fields_card(T, u):
    """18 football fields (OLI: 'more than a mile - the length of 18 football fields'), filling in one by one"""
    img = bg_card('train_far', u, dk=.32)
    def f(c):
        n = int(min(18, 18 * eout(u * 1.6) + .5))
        for k in range(18):
            col, row = k % 3, k // 3; x = 150 + col * 270; y = 470 + row * 135
            on = k < n; fc = E.C(40, 150, 70, 245) if on else E.C(40, 50, 60, 140)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, 240, 110), 10, 10), E.P(fc))
            if on:
                for j in range(1, 6): c.drawLine(x + j * 40, y + 8, x + j * 40, y + 102, E.P(E.C(230, 255, 230, 160), 'stroke', 3))
                c.drawRect(skia.Rect.MakeXYWH(x + 2, y + 2, 236, 106), E.P(E.C(255, 255, 255, 220), 'stroke', 4))
        text(c, f'{n}', W / 2, 400, 150, YEL)
        text(c, 'FOOTBALL FIELDS', W / 2, 1330, 80, WHITE, clamp(u * 4)); text(c, 'Source: Operation Lifesaver', W / 2, 1400, 38, GREY, clamp(u * 4))
    return sk(img, f)

def topdown(T, u, mode):
    """top-down crossing diagram. The road runs up the screen, the track across it; the train comes from the LEFT.
    mode 'wrong': a runner goes along the track away from the train (red X). 'right': runners go off the track at ~45 deg TOWARD
    the train's side (green). 'debris': impact, metal + glass thrown ahead of the train (to the right), danger zone shaded."""
    img = bg_card('wide', u, dk=.25)
    def f(c):
        ty = 900; cx = 640
        c.drawRect(skia.Rect.MakeLTRB(cx - 150, 300, cx + 150, 1500), E.P(E.C(28, 30, 36, 245)))       # road
        for j in range(8): c.drawRect(skia.Rect.MakeXYWH(cx - 6, 320 + j * 150, 12, 70), E.P(E.C(*YEL, 200)))
        c.drawRect(skia.Rect.MakeLTRB(0, ty - 70, W, ty + 70), E.P(E.C(60, 55, 50, 245)))                # ballast
        for k in range(0, W, 34): c.drawRect(skia.Rect.MakeXYWH(k, ty - 52, 14, 104), E.P(E.C(95, 70, 50)))
        for dy in (-30, 30): c.drawRect(skia.Rect.MakeLTRB(0, ty + dy - 5, W, ty + dy + 5), E.P(E.C(190, 190, 200)))
        carx, cary = cx + 70, ty
        if mode != 'debris' or u < .35:
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(carx - 65, cary - 120, 130, 240), 34, 34), E.P(E.C(200, 40, 35)))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(carx - 38, cary - 40, 76, 80), 12, 12), E.P(E.C(30, 40, 55)))
        # the train, from the left
        if mode == 'debris': tx = -100 + (carx - 60 + 100) * eout(u * 2.6) + 200 * clamp(u - .4)
        else: tx = 40 + 90 * u
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(tx - 900, ty - 62, tx, ty + 62), 14, 14), E.P(E.C(20, 40, 90)))
        c.drawRect(skia.Rect.MakeLTRB(tx - 60, ty - 62, tx, ty + 62), E.P(E.C(*YEL)))
        for dy in (-40, 40): c.drawCircle(tx + 4, ty + dy, 10, E.P(E.C(255, 255, 255)))
        tri = skia.Path(); tri.moveTo(tx + 10, ty - 120); tri.lineTo(tx + 90, ty - 120); tri.lineTo(tx + 90, ty - 140); tri.lineTo(tx + 130, ty - 110)
        tri.lineTo(tx + 90, ty - 80); tri.lineTo(tx + 90, ty - 100); tri.lineTo(tx + 10, ty - 100); tri.close()
        if mode != 'debris': c.drawPath(tri, E.P(E.C(255, 255, 255, 200)))
        text(c, 'TRAIN', max(170, tx - 260), ty - 130, 70, WHITE)
        if mode == 'wrong':
            p = clamp(u * 1.6); x = carx + 40 + 330 * p
            c.drawLine(carx + 40, ty, x, ty, E.P(E.C(*RED, 255), 'stroke', 16)); c.drawCircle(x, ty, 34, E.P(E.C(*ORANGE)))
            if u > .5:
                s = 50; a = clamp((u - .5) * 4)
                c.drawLine(x - s + 60, ty - 200 - s, x + s + 60, ty - 200 + s, E.P(E.C(*RED, 255 * a), 'stroke', 18))
                c.drawLine(x + s + 60, ty - 200 - s, x - s + 60, ty - 200 + s, E.P(E.C(*RED, 255 * a), 'stroke', 18))
        if mode in ('right', 'run'):
            p = clamp(u * 1.4); ang = math.radians(45)
            for k, col in enumerate((ORANGE, (220, 60, 60), (120, 170, 90))):
                sx, sy = carx - 20 + k * 30, ty + 70 + k * 20; L = 420 * p
                ex, ey = sx - L * math.cos(ang), sy + L * math.sin(ang)
                c.drawLine(sx, sy, ex, ey, E.P(E.C(*GREEN, 230), 'stroke', 16)); c.drawCircle(ex, ey, 34, E.P(E.C(*col)))
            hd = skia.Path(); ex, ey = carx - 20 - 420 * p * math.cos(ang) - 30, ty + 70 + 420 * p * math.sin(ang) + 30
            if p > .2:
                hd.moveTo(ex - 10, ey + 10); hd.lineTo(ex + 40, ey - 4); hd.lineTo(ex + 4, ey - 40); hd.close(); c.drawPath(hd, E.P(E.C(*GREEN)))
            text(c, '45°', carx - 220, ty + 210, 80, GREEN, clamp(u * 3 - .6))
            text(c, 'TOWARD THE TRAIN', W / 2, 1450, 84, GREEN, clamp(u * 3 - .3))
            text(c, 'OFF THE TRACKS', W / 2, 1550, 84, GREEN, clamp(u * 3 - .6))
        if mode == 'debris':
            hit = clamp((u - .3) * 2.5)
            if hit > 0:
                zone = skia.Path(); zone.moveTo(carx - 40, ty); zone.lineTo(W + 50, ty - 420); zone.lineTo(W + 50, ty + 420); zone.close()
                c.drawPath(zone, E.P(E.C(*RED, 70 * hit)))
                r = np.random.default_rng(8)
                for k in range(46):
                    a = r.uniform(-.6, .6); d = (180 + 520 * r.random()) * eout(hit); s = r.uniform(5, 14)
                    px, py = carx + d * math.cos(a), ty + d * math.sin(a)
                    c.drawRect(skia.Rect.MakeXYWH(px, py, s, s * .6), E.P(E.C(*((200, 230, 255) if k % 2 else (200, 60, 50)), 240)))
                text(c, 'DEBRIS ZONE', 820, ty - 330, 80, RED, hit)
                p = clamp((u - .55) * 3)
                if p > 0:
                    c.drawCircle(300, ty + 330, 36, E.P(E.C(*GREEN, 255 * p))); text(c, 'SAFE', 300, ty + 440, 84, GREEN, p)
    return sk(img, f)

def can_card(T, u):
    """OLI / Union Pacific: the weight ratio of a car to a train is like a soda can to a car"""
    img = bg_card('pass', u, dk=.3)
    def f(c):
        a1 = clamp(u * 4); a2 = clamp(u * 4 - 1.0)
        def can(x, y, s, a, crushed=0.):
            h = 2.0 * s * (1 - .55 * crushed)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - s * .6, y - h, s * 1.2, h), 8, 8), E.P(E.C(220, 40, 40, 255 * a)))
            c.drawRect(skia.Rect.MakeXYWH(x - s * .6, y - h * .65, s * 1.2, h * .18), E.P(E.C(255, 255, 255, 220 * a)))
        def carsil(x, y, s, a):
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - s * 2.2, y - s * .9, s * 4.4, s * .7), 12, 12), E.P(E.C(200, 40, 35, 255 * a)))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - s * 1.3, y - s * 1.5, s * 2.4, s * .7), 18, 18), E.P(E.C(200, 40, 35, 255 * a)))
            for dx in (-1.4, 1.4): c.drawCircle(x + dx * s, y - s * .2, s * .32, E.P(E.C(20, 20, 20, 255 * a)))
        def trainsil(x, y, s, a):
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - s * 4.6, y - s * 2.1, s * 7.2, s * 1.9), 10, 10), E.P(E.C(25, 45, 100, 255 * a)))
            c.drawRect(skia.Rect.MakeXYWH(x + s * 2.0, y - s * 2.1, s * .7, s * 1.9), E.P(E.C(*YEL, 255 * a)))
            for dx in (-3.6, -2.6, 1.0, 2.0): c.drawCircle(x + dx * s, y - s * .1, s * .28, E.P(E.C(20, 20, 20, 255 * a)))
        y1, y2 = 720, 1260
        carsil(330, y1, 95, a1); can(830, y1, 48, a1, clamp((u - .2) * 4)); text(c, 'CAR', 330, y1 + 90, 66, WHITE, a1); text(c, 'SODA CAN', 830, y1 + 90, 66, WHITE, a1)
        trainsil(380, y2, 64, a2); carsil(860, y2, 44, a2); text(c, 'TRAIN', 330, y2 + 90, 66, WHITE, a2); text(c, 'CAR', 860, y2 + 90, 66, WHITE, a2)
        text(c, 'IS LIKE', W / 2, 1000, 80, YEL, a2)
        text(c, 'Source: Operation Lifesaver, Union Pacific', W / 2, 1420, 32, GREY, a2)
    return sk(img, f)

# ---------------------------------------------------------------- shots
def hook_frame(t, T):
    """frame 1: Leo's face in panic, blasted by the train's headlights from the side, red crossing light pulsing, camera shaking"""
    img = kb('cu_leo', clamp(t / 1.0), 1.06, 1.2, (.47, .34), (.47, .33), -3, 2)
    img = glare(img, T, .35 + .2 * clamp(t / 1.0), side=-1.0)
    img = redwash(img, T, 1.2)
    return rumble(img, T, 9)

def S0(t, T):
    c = .95
    if t < c: return hook_frame(t, T)
    u = (t - c) / (D + PAD - c)
    img = kb('hook', u, 1.05, 1.22, (.45, .55), (.42, .52))
    return whip(rumble(flash(img, t - c, 120, 9), T, 6), t - c)

def S1(t, T):
    c = 1.35
    if t < c: return kb('wide', t / c, 1.0, 1.12, (.5, .55), (.5, .53), im=headl(plate('wide'), pts('wide', 'trainhl'), T, .6, 16))
    u = (t - c) / (D + PAD - c); img = ptalk('cu_leo', t, u, 1.05, 1.15, (.46, .45), (.46, .43), .004)
    return whip(shake(img, t - wt('Click'), 14, 6) if t > wt('Click') else img, t - c)

def S2(t, T):
    c = 1.3
    if t < c: return shake(kb('signal', t / c, 1.0, 1.1, (.5, .45), (.5, .42), im=xing('signal', T, 1.2, 40)), t, 8, 4)
    return whip(kb('wide', (t - c) / (D + PAD - c), 1.15, 1.35, (.62, .52), (.66, .5), im=xing('wide', T, 1.0, 16)), t - c)

def S3(t, T):
    c = 1.55
    if t < c: return redwash(ptalk('cu_kai', t, t / c, 1.12, 1.2, (.5, .47), (.5, .45), .01), T, .6)
    u = (t - c) / (D + PAD - c)
    return whip(kb('train_far', u, 1.0, 1.06, (.5, .45), (.5, .45), im=headl(plate('train_far'), pts('train_far', 'trainhl'), T, .25, 14)), t - c)

def S4(t, T):
    c = 1.6
    if t < c:
        u = t / c; z = 1.0 + 1.3 * u ** 2.2; P = pts('train_far', 'trainhl'); cc = (float(np.mean([p[0] for p in P])), float(np.mean([p[1] for p in P]))) if P else (.5, .45)
        im = headl(plate('train_far'), P, T, .3 + .6 * u, 14)
        return rumble(kb('train_far', 1, z, z, cc, cc, im=im), T, 2 + 6 * u)
    u = (t - c) / (D + PAD - c)
    im = headl(plate('train_near'), pts('train_near', 'trainhl'), T, .8, 30)
    return whip(rumble(kb('train_near', u, 1.0, 1.15, (.4, .45), (.38, .44), im=im), T, 7), t - c)

def S5(t, T):
    c = 1.7
    if t < c:
        im = headl(plate('train_near'), pts('train_near', 'trainhl'), T, .8, 30)
        img = rumble(kb('train_near', t / c, 1.15, 1.3, (.38, .55), (.36, .58), im=im), T, 7)
        return sparks(img, T, .3, .8, 1.0, -1) if True else img
    return whip(mile_card(T, (t - c) / (D + PAD - c)), t - c)

def S6(t, T): return fields_card(T, t / (D + PAD))

def S7(t, T):
    c = 1.15
    if t < c: return redwash(shake(ptalk('cu_mia', t, t / c, 1.04, 1.14, (.42, .35), (.42, .33), .018), t, 10, 3), T, .7)
    u = (t - c) / (D + PAD - c)
    return whip(kb('out', u, 1.05, 1.15, (.5, .5), (.5, .48), im=xing('out', T, 1.0, 22)), t - c)

def S8(t, T):
    u = t / (D + PAD); im = headl(xing('run_wrong', T, 1.0, 18), pts('run_wrong', 'trainhl'), T, .9, 22)
    img = rumble(kb('run_wrong', u, 1.0, 1.18, (.5, .55), (.5, .6), im=im), T, 4)
    if t > 1.7: img = ring(img, .41, .52, 200, T, RED, clamp((t - 1.7) * 4), 'WRONG WAY!', .33, 90)
    return img

def S9(t, T):
    c = 1.05
    if t < c: return redwash(ptalk('cu_mia', t, t / c, 1.12, 1.2, (.42, .34), (.42, .33), .02), T, .7)
    u = (t - c) / (D + PAD - c)
    img = topdown(T, clamp(u * 1.8), 'wrong') if u < .42 else topdown(T, (u - .42) / .58, 'right')
    return whip(img, t - c)

def S10(t, T): return topdown(T, t / (D + PAD), 'debris')

def S11(t, T):
    c = 2.0
    if t < c:
        im = headl(xing('escape', T, 1.0, 16), pts('escape', 'trainhl'), T, .9, 20)
        return rumble(kb('escape', t / c, 1.0, 1.14, (.45, .55), (.4, .55), im=im), T, 3)
    return whip(topdown(T, (t - c) / (D + PAD - c), 'run'), t - c)

def S12(t, T):
    c = 1.75
    if t < c:
        img = kb('ens', t / c, 1.0, 1.12, (.5, .38), (.5, .4), im=xing('ens', T, .8, 24))
        return ring(img, .5, .6, 260, T, YEL, clamp((t - .4) * 3))
    return whip(ptalk('safe', t, (t - c) / (D + PAD - c), 1.15, 1.25, (.48, .55), (.47, .52), .004, im=xing('safe', T, .9, 14)), t - c)

def S13(t, T):
    c = 1.7
    if t < c:
        u = t / c; img = kb('pass', u, 1.0, 1.08, (.5, .45), (.52, .45), im=xing('pass', T, 1.0, 16))
        img = hblur(img, 30 * clamp(u * 3))
        if t > .25: img = flash(img, t - .25, 200, 6)
        return sparks(shake(img, t - .25, 22, 3), T, .5, .55, 1.4, 1)
    return whip(can_card(T, (t - c) / (D + PAD - c)), t - c)

def S14(t, T):
    a, e = 2.2, (D + PAD) - .75
    if t < a: return ptalk('safe', t, t / a, 1.0, 1.1, (.5, .55), (.48, .52), .003, im=xing('safe', T, .9, 14))
    if t < e: return whip(kb('cu_leo', (t - a) / (e - a), 1.08, 1.22, (.46, .42), (.45, .36)), t - a)
    return whip(hook_frame(0, T), t - e)    # loop: back to frame 1

# ---------------------------------------------------------------- overlays
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': 'STALLED ON|THE TRACKS', 'y': .11}]
    if idx == 1: o += [{'type': 'datestamp', 'text': 'COUNTY ROAD CROSSING · 11:52 PM', 'y': .08, 'from': .1},
                       {'type': 'label', 'text': 'CLICK.', 'pos': [.5, .2], 'color': WHITE, 'from': wt('Click') - .05, 'size': 1.3}]
    if idx == 2: o += [{'type': 'label', 'text': 'DING DING DING', 'pos': [.5, .14], 'color': RED, 'from': .2, 'size': 1.1}]
    if idx == 4: o += [{'type': 'label', 'text': 'CLOSER + FASTER', 'pos': [.5, .14], 'color': YEL, 'from': wt('closer') - .1, 'size': 1.15},
                       {'type': 'label', 'text': 'THAN IT LOOKS', 'pos': [.5, .2], 'color': WHITE, 'from': wt('look') - .1}]
    if idx == 5: o += [{'type': 'badge', 'value': '1+ MILE', 'unit': 'TO STOP AT 55 MPH', 'pos': [.5, .1], 'from': wt('mile') - .1, 'size': 66}]
    if idx == 7: o += [{'type': 'label', 'text': 'GET OUT NOW', 'pos': [.5, .14], 'color': RED, 'from': .2, 'size': 1.3}]
    if idx == 10: o += [{'type': 'label', 'text': 'DEBRIS FLIES AHEAD', 'pos': [.5, .14], 'color': RED, 'from': .2, 'size': 1.15}]
    if idx == 11: o += [{'type': 'label', 'text': 'RUN TOWARD THE TRAIN', 'pos': [.5, .14], 'color': GREEN, 'from': .2, 'size': 1.1},
                        {'type': 'label', 'text': 'AT AN ANGLE', 'pos': [.5, .2], 'color': WHITE, 'from': wt('angle') - .1}]
    if idx == 12: o += [{'type': 'label', 'text': 'CALL THE BLUE SIGN', 'pos': [.5, .14], 'color': BLUE, 'from': .2, 'size': 1.15}]
    if idx == 13: o += [{'type': 'label', 'text': 'CRUNCH.', 'pos': [.5, .14], 'color': WHITE, 'from': .25, 'size': 1.4}]
    if idx == 14: o += [{'type': 'label', 'text': 'NOBODY GOT HURT', 'pos': [.5, .14], 'color': GREEN, 'from': .3, 'size': 1.15},
                        {'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'from': 2.4}]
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
