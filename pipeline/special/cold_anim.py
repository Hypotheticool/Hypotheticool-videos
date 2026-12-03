"""Animate every scene of the Pick-a-scenario "You're freezing: whiskey, eat snow, keep running, or huddle up?" over its Cycles plates
(cold_plate.py): 2D camera moves, wind-blown snowfall, breath/steam, warm glows, the explainer cards (skin vessels, core heat, melting snow),
the 4-option grid with verdict marks, and the "1820 painting" treatment of the rescue-dog plate.
python3 cold_anim.py <scene> [frames...]  ->  cold/s<scene>/f_####.png + meta.json (overlays read by compose.py)"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/cold'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda t: min(max(t, 0), 1)
GOLD = (255, 205, 70); WHITE = (255, 255, 255); RED = (240, 70, 60); GREEN = (110, 235, 140); ICE = (170, 215, 255); WARM = (255, 150, 60)

# ---------------- plates (BGR float), graded: deep-blue shadows, warm highlights, strong vignette (one palette for the whole video)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .22, 0, 1) * 1.7)[..., None]
PL = {}
def raw(name):
    im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR).astype(np.float32)
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
def plate(name):
    if name not in PL:
        im = raw(name); lum = im.mean(2, keepdims=True) / 255
        im = im * (.72 + .3 * lum) + (1 - lum) * np.float32([38, 14, 4]) - 6     # cool, deep shadows (BGR)
        im = im + lum ** 3 * np.float32([-10, 4, 18])                              # warm top end
        PL[name] = np.clip(im * VIGM, 0, 255)
    return PL[name]

def jitter(T, amp):
    if amp <= 0: return 0.0, 0.0, 0.0
    dx = amp * (math.sin(T * 37) + .6 * math.sin(T * 61 + 1)); dy = amp * (math.sin(T * 43 + 2) + .5 * math.sin(T * 71)) * .7
    return dx, dy, amp * .0007 * math.sin(T * 29 + 1)
def kb(img, u, z0, z1, c0=(.5, .5), c1=(.5, .5), T=0.0, shake=0.0):
    t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
    dx, dy, rot = jitter(T, shake)
    c, s = math.cos(rot) * z, math.sin(rot) * z
    M = np.float32([[c, -s, W / 2 - c * cx + s * cy + dx], [s, c, H / 2 - s * cx - c * cy + dy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), M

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

# ---------------- weather + motion
FL = np.random.default_rng(3).random((420, 4))
def snowfall(img, T, k=1.0, wind=1.0, n=300, big=1.0):
    """wind-blown snowflakes: near ones big and soft, far ones small and sharp (always motion on screen)"""
    lay = np.zeros_like(img)
    for x, y, s, b in FL[:n]:
        sp = 120 + 380 * s; px = (x * W * 1.4 + T * (90 + 520 * s) * wind + 30 * math.sin(T * 2 + b * 9)) % (W * 1.4) - W * .2
        py = (y * (H + 200) + T * sp) % (H + 200) - 100
        r = (1.5 + s * s * 9 * big); v = (150 + 105 * b) * k
        cv2.circle(lay, (int(px), int(py)), int(r), (v, v * .98, v * .95), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.6)
def frost_edges(img, k=1.0):
    """icy white-blue vignette creeping in from the frame edges"""
    m = np.clip((((XX / W - .5) ** 2 * 2.2 + (YY / H - .5) ** 2 * 1.2) ** .5 - .42) * 3.2, 0, 1)[..., None] * k
    return img * (1 - .55 * m) + np.float32([255, 235, 215]) * .55 * m
def warmglow(img, x, y, r, k=1.0):
    g = np.exp(-(((XX - x * W) ** 2 + (YY - y * H) ** 2) / (r * r)))[..., None] * k
    return img + g * np.float32([40, 120, 255]) * .7
def steam(img, T, x, y, k=1.0, n=26, seed=4, spread=200):
    """wisps of vapor rising off a warm, sweaty body / breath in the cold"""
    r = np.random.default_rng(seed).random((n, 3)); lay = np.zeros_like(img)
    for a, b, s in r:
        age = (T * .55 + b) % 1.0; px = x * W + (a - .5) * spread + 40 * math.sin(T * 1.5 + a * 7) * age; py = y * H - 420 * age
        al = math.sin(math.pi * age) * k * 70
        cv2.circle(lay, (int(px), int(py)), int(18 + 46 * age * (.5 + s)), (al, al, al), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 14)
def whip(img, t, dur=.14):
    if t >= dur or t < 0: return img
    k = int(80 * (1 - t / dur)) | 1
    if k < 3: return img
    ker = np.zeros((1, k), np.float32); ker[...] = 1 / k; return cv2.filter2D(img, -1, ker)
def shot(name, T, u, z0=1.0, z1=1.08, c0=(.5, .5), c1=(.5, .5), sh=0.0, snow=1.0, wind=1.0):
    img, M = kb(plate(name), u, z0, z1, c0, c1, T, sh)
    return snowfall(img, T, snow, wind) if snow > 0 else img

def card_bg(T, u, base='wide', s=16, dark=.3):
    img, _ = kb(plate(base), u, 1.2, 1.26); return snowfall(cv2.GaussianBlur(img, (0, 0), s) * dark, T, .5)

# ---------------- explainer cards (illustrative, not to scale)
def skin_card(T, u, k):
    """skin cross-section: alcohol opens the blood vessels near the skin, so warm blood floods the surface and heat radiates away"""
    surf, c = sk_begin(card_bg(T, u, 'whiskey'))
    Y0 = 1330
    c.drawRect(skia.Rect.MakeXYWH(60, Y0 + 60, 960, 330), P((150, 105, 120), 255))            # dermis
    c.drawRect(skia.Rect.MakeXYWH(60, Y0, 960, 70), P((215, 170, 165), 255))                  # epidermis
    text(c, 'COLD AIR', 540, 900, 58, ICE)
    text(c, 'SKIN', 120, Y0 + 50, 40, (90, 60, 70), 255, 'l')
    for j in range(3):
        y = Y0 + 140 + j * 85; w = 10 + 30 * eout(k) * (1 - .2 * j)
        pth = skia.Path(); pth.moveTo(60, y)
        for x in range(60, 1030, 20): pth.lineTo(x, y + 14 * math.sin(x / 70 + j))
        c.drawPath(pth, P((175, 25, 35), 255, 'stroke', w)); c.drawPath(pth, P((255, 95, 85), 130, 'stroke', w * .45))
    text(c, 'BLOOD VESSELS OPEN WIDE', 540, 1790, 50, (255, 140, 120), 255 * clamp(k * 3))
    for j in range(6):   # heat leaving through the skin
        x = 150 + j * 156; ph = (T * .8 + j * .37) % 1.0; a = 255 * clamp(k * 2 - .3) * math.sin(math.pi * ph)
        y0 = Y0 - 10 - ph * 260
        pth = skia.Path(); pth.moveTo(x, y0)
        for s_ in range(1, 9): pth.lineTo(x + 14 * math.sin(s_ * 1.3 + T * 4), y0 - s_ * 16)
        c.drawPath(pth, P((60, 150, 255), a, 'stroke', 10))
    E.glow(c, 540, Y0 + 20, 420, (255, 120, 50), .35 * clamp(k * 2))
    return sk_end(surf)

def core_card(T, u, k):
    """body silhouette: warm core shrinking as heat leaks out to the skin and away"""
    surf, c = sk_begin(card_bg(T, u, 'whiskey'))
    cx, cy = 540, 1000
    c.drawCircle(cx, cy - 330, 120, P((105, 115, 138), 255)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - 190, cy - 200, 380, 560), 120, 120), P((105, 115, 138), 255))
    rr = 230 * (1 - .55 * eout(k))
    E.glow(c, cx, cy + 60, rr * 1.8, (255, 130, 40), 1.0); c.drawCircle(cx, cy + 60, rr, P((255, 140, 60), 200))
    
    text(c, 'CORE HEAT', cx, cy + 80, 56, WHITE)
    for j in range(8):
        a_ = j / 8 * 2 * math.pi; ph = (T * .9 + j * .13) % 1.0; d0 = 230 + 220 * ph
        x0, y0 = cx + math.cos(a_) * d0, cy + 60 + math.sin(a_) * d0 * 1.2
        c.drawLine(x0, y0, x0 + math.cos(a_) * 60, y0 + math.sin(a_) * 72, P((60, 150, 255), 230 * clamp(k * 2) * math.sin(math.pi * ph), 'stroke', 12))
    text(c, 'LEAKS OUT', cx, 1560, 64, (255, 150, 90), 255 * clamp(k * 2 - .4))
    return sk_end(surf)

def melt_card(T, u, k):
    """a mouthful of snow: your body heat goes into melting it and warming the water"""
    surf, c = sk_begin(card_bg(T, u, 'snow'))
    cx, cy = 540, 960
    r = 210 * (1 - .6 * eout(k))
    c.drawCircle(cx, cy, r, P((235, 240, 250), 255))
    for j in range(14):
        a_ = j * 2.4; c.drawCircle(cx + math.cos(a_) * r * .6, cy + math.sin(a_) * r * .6, 10, P((255, 255, 255), 200))
    if k > .2:   # meltwater drop below
        d = 60 * eout((k - .2) / .8); c.drawCircle(cx, cy + r + 40 + d, 18 + 26 * k, P((140, 190, 255), 220))
    for j in range(6):
        a_ = j / 6 * 2 * math.pi + .5; ph = (T * 1.2 + j * .2) % 1.0; d0 = 470 - 200 * ph
        x0, y0 = cx + math.cos(a_) * d0, cy + math.sin(a_) * d0
        E.arrow(c, x0, y0, x0 - math.cos(a_) * 90, y0 - math.sin(a_) * 90, 14, (255, 140, 70), clamp(k * 3) * math.sin(math.pi * ph))
    text(c, 'YOUR BODY HEAT', 540, 1520, 60, WARM, 255 * clamp(k * 3))
    text(c, 'MELTS THE SNOW', 540, 1600, 60, ICE, 255 * clamp(k * 3 - .5))
    return sk_end(surf)

# ---------------- the 1820 painting look (our own dog plate, painted + framed; not a copy of any painting)
def painted():
    if 'painted' not in PL:
        im = np.clip(raw('dog'), 0, 255).astype(np.uint8)
        st = cv2.stylization(im, sigma_s=60, sigma_r=.45).astype(np.float32)
        lum = st.mean(2, keepdims=True)
        sep = lum * np.float32([.55, .78, 1.0]) * .95 + st * .25                       # old varnish: warm sepia
        rng = np.random.default_rng(2); cr = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 1.2)[..., None]
        PL['painted'] = np.clip(sep * (.88 + .2 * cr) * VIGM, 0, 255)
    return PL['painted']
def painting(T, u, frame=1.0):
    img, _ = kb(painted(), u, 1.0, 1.06, (.5, .5), (.5, .48), T, 0)
    surf, c = sk_begin(img)
    if frame > 0:
        w = 70 * frame
        for k_, col in enumerate(((120, 85, 30), (200, 160, 70), (150, 110, 40))):
            c.drawRect(skia.Rect.MakeXYWH(w * k_ / 3, w * k_ / 3, W - 2 * w * k_ / 3, H - 2 * w * k_ / 3), P(col, 255, 'stroke', w / 3 + 2))
    return sk_end(surf)

# ---------------- the 4-option grid
TILES = [('whiskey', (.5, .4), 1.25), ('snow', (.5, .38), 1.2), ('run', (.5, .45), 1.15), ('huddle', (.5, .45), 1.25)]
def grid(T, u, hi=None, dim=0.0, marks=None):
    out = np.zeros((H, W, 3), np.float32); tw, th = W // 2, H // 2
    for k, (nm, cc, z) in enumerate(TILES):
        im, _ = kb(plate(nm), u, z, z * 1.06, cc, cc, T + k, 0)
        tile = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        if hi is not None and k != hi: tile = tile * .35
        elif dim: tile = tile * (1 - dim)
        out[(k // 2) * th:(k // 2) * th + th, (k % 2) * tw:(k % 2) * tw + tw] = tile
    surf, c = sk_begin(snowfall(out, T, .7))
    for k in range(4):
        x, y = (k % 2) * tw, (k // 2) * th
        c.drawRect(skia.Rect.MakeXYWH(x + 3, y + 3, tw - 6, th - 6), P(GOLD if k == hi else (20, 25, 35), 255, 'stroke', 10 if k == hi else 6))
        c.drawCircle(x + 70, y + th - 80, 46, P((14, 20, 30), 230)); text(c, str(k + 1), x + 70, y + th - 58, 64, GOLD if k == hi else WHITE)
        m = (marks or {}).get(k)
        if m:
            cx, cy = x + tw / 2, y + th / 2 + 40
            if m == 'x':
                for s_ in (-1, 1): c.drawLine(cx - 130, cy - 130 * s_, cx + 130, cy + 130 * s_, P(RED, 240, 'stroke', 34))
            elif m in ('check', 'ok'):
                col = GREEN if m == 'check' else GOLD; sz = 1.0 if m == 'check' else .7
                pth = skia.Path(); pth.moveTo(cx - 140 * sz, cy); pth.lineTo(cx - 40 * sz, cy + 110 * sz); pth.lineTo(cx + 150 * sz, cy - 130 * sz)
                p_ = P(col, 250, 'stroke', 38 * sz); p_.setStrokeJoin(skia.Paint.kRound_Join); c.drawPath(pth, p_)
                if m == 'ok': text(c, 'NO SWEAT', cx, cy + 190, 50, GOLD)
            else: text(c, '?', cx, cy + 80, 260, GOLD)
    return sk_end(surf)

def hook(T, u, z0=1.12, z1=1.32, sh=4.0):   # extreme close-up: Leo frozen and scared, snow blasting past, frost creeping in
    img, M = kb(plate('hook'), u, z0, z1, (.5, .42), (.5, .4), T, sh)
    img = warmglow(img, .28, .42, 380, .35)
    return frost_edges(snowfall(img, T, 1.2, 2.2, big=1.6), .8)

def shots():
    I = lambda n: wt(n) - .12
    return {
     0: lambda: [(0, lambda T, u: hook(T, u)), (I('colder.') + .05, lambda T, u: shot('wide', T, u, 1.15, 1.25, (.5, .5), (.5, .48), 2.0, 1.2, 2.0))],
     1: lambda: [(0, lambda T, u: shot('wide', T, u, 1.0, 1.1, (.5, .52), (.5, .5), 1.5, 1.1, 2.0)), (I('whiskey,'), lambda T, u: grid(T, u, hi=0)),
         (I('eat'), lambda T, u: grid(T, u, hi=1)), (I('keep'), lambda T, u: grid(T, u, hi=2)), (I('huddle'), lambda T, u: grid(T, u, hi=3))],
     2: lambda: [(0, lambda T, u: grid(T, u, dim=.45))],
     3: lambda: [(0, lambda T, u: grid(T, u, hi=0)), (I('whiskey.'), lambda T, u: shot('whiskey', T, u, 1.0, 1.12, (.5, .45), (.5, .42))),
         (I('warm'), lambda T, u: warmglow(shot('whiskey', T, u, 1.5, 1.62, (.5, .36), (.5, .35)), .5, .55, 420, .8 * ease(u * 2)))],
     4: lambda: [(0, lambda T, u: frost_edges(shot('whiskey', T, u, 1.62, 1.75, (.5, .35), (.5, .34)), .5 * ease(u * 3))),
         (I('blood'), lambda T, u: skin_card(T, u, clamp(T / 1.6))), (I('core'), lambda T, u: core_card(T, u, clamp(T / 1.8)))],
     5: lambda: [(0, lambda T, u: grid(T, u, hi=1)), (I('eat'), lambda T, u: shot('snow', T, u, 1.0, 1.12, (.5, .45), (.5, .42))),
         (I('Melting'), lambda T, u: melt_card(T, u, clamp(T / 2.2)))],
     6: lambda: [(0, lambda T, u: grid(T, u, hi=2)), (I('keep'), lambda T, u: shot('run', T, u, 1.0, 1.12, (.5, .5), (.46, .5), 3.0, 1.0, 2.5)),
         (I('sweat.'), lambda T, u: steam(shot('run_cu', T, u, 1.05, 1.15, (.5, .45), (.5, .43)), T, .5, .42, 1.0))],
     7: lambda: [(0, lambda T, u: frost_edges(steam(shot('run_cu', T, u, 1.15, 1.28, (.5, .45), (.5, .43)), T, .5, .42, 1.2), ease(u * 1.5) * .9)),
         (I('fast.'), lambda T, u: shot('run', T, u, 1.15, 1.25, (.48, .5), (.44, .5), 3.0, 1.2, 3.0))],
     8: lambda: [(0, lambda T, u: grid(T, u, hi=3)), (I('huddle'), lambda T, u: shot('huddle', T, u, 1.0, 1.1, (.5, .5), (.5, .48), 0, .7, .5)),
         (I('sharing'), lambda T, u: warmglow(shot('huddle_cu', T, u, 1.0, 1.08, (.5, .45), (.5, .44), 0, .5, .4), .5, .55, 520, .5))],
     9: lambda: [(0, lambda T, u: grid(T, u, marks={k: m for k, m in enumerate(['x', 'x', 'ok', 'check'])
                                                  if T > [wt('wins.') + .2, wt('wins.') + .35, wt('Three') - .1, wt('Four') - .1][k]})),
         (I('slow'), lambda T, u: warmglow(shot('huddle_cu', T, u, 1.08, 1.16, (.5, .45), (.5, .44), 0, .5, .4), .5, .55, 520, .5))],
     10: lambda: [(0, lambda T, u: shot('dog', T, u, 1.0, 1.1, (.5, .5), (.5, .46), 0, .9, 1.0)), (I('myth,'), lambda T, u: painting(T, u, eout(clamp(T / .5))))],
     11: lambda: [(0, lambda T, u: shot('kai_cu', T, u, 1.0, 1.1, (.5, .45), (.5, .43), 0, 1.0, 1.5)), (I('remember'), lambda T, u: hook(T, u, 1.3, 1.12))],
    }[idx]()

OPTS = ['Whiskey', 'Eat snow', 'Keep running', 'Huddle up']
def opts(pick=None, instant=True, **kw):
    d = {'type': 'options', 'items': OPTS, 'instant': instant}
    if pick is not None: d['pick'] = pick
    d.update(kw); return d
Y = [255, 222, 40]; R_ = [255, 100, 80]; G_ = [120, 235, 140]; B_ = [140, 200, 255]
def OVL():
    return {
     0: lambda: [{'type': 'hook', 'text': '2 OF THESE MAKE|YOU COLDER', 'y': .11}],
     1: lambda: [opts(instant=False, **{'from': wt('whiskey,') - .1})],
     2: lambda: [opts(), {'type': 'countdown', 'secs': 3, 'pos': [.5, .55]}],
     3: lambda: [opts(0), {'type': 'label', 'text': 'FEELS WARM...', 'color': Y, 'pos': [.5, .37], 'from': wt('warm') - .1}],
     4: lambda: [opts(0), {'type': 'label', 'text': 'ALCOHOL WIDENS SKIN VESSELS', 'color': R_, 'pos': [.5, .37], 'from': wt('opens') - .1, 'to': wt('core') - .2, 'size': .8},
          {'type': 'label', 'text': 'YOUR CORE COOLS FASTER', 'color': B_, 'pos': [.5, .37], 'from': wt('core') - .1}],
     5: lambda: [opts(1), {'type': 'label', 'text': 'MELT IT FIRST', 'color': G_, 'pos': [.5, .37], 'from': wt('Melting') + .2}],
     6: lambda: [opts(2), {'type': 'label', 'text': 'MUSCLES MAKE HEAT', 'color': G_, 'pos': [.5, .37], 'from': wt('muscles') - .1, 'to': wt('sweat.') - .2},
          {'type': 'label', 'text': '...BUT YOU SWEAT', 'color': R_, 'pos': [.5, .37], 'from': wt('sweat.') - .1}],
     7: lambda: [opts(2), {'type': 'label', 'text': 'WET CLOTHES = HEAT LOSS', 'color': B_, 'pos': [.5, .37], 'from': wt('wet') - .1}],
     8: lambda: [opts(3), {'type': 'label', 'text': 'OUT OF THE WIND', 'color': Y, 'pos': [.5, .37], 'from': wt('Out') - .1, 'to': wt('off') - .15},
          {'type': 'label', 'text': 'OFF THE SNOW', 'color': Y, 'pos': [.5, .37], 'from': wt('off') - .1, 'to': wt('sharing') - .15},
          {'type': 'label', 'text': 'SHARE BODY HEAT', 'color': G_, 'pos': [.5, .37], 'from': wt('sharing') - .1}],
     9: lambda: [{'type': 'label', 'text': '4 WINS', 'color': G_, 'pos': [.5, .2], 'from': wt('Four') - .1, 'size': 1.1}],
     10: lambda: [{'type': 'label', 'text': 'BRANDY BARRELS?', 'color': Y, 'pos': [.5, .2], 'from': .1, 'to': wt('myth,') - .2},
          {'type': 'label', 'text': 'MOSTLY A MYTH', 'color': R_, 'pos': [.5, .2], 'from': wt('myth,') - .1},
          {'type': 'badge', 'value': '1820', 'unit': 'PAINTING', 'pos': [.5, .3], 'from': wt('painting.') - .4}],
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
