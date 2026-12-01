"""Animate every scene of the mystery Short "Sixteen cameras. Seventeen screens." over its Cycles plates
(CCTV feed look, live feeds pasted onto the office monitor wall through the projected screen quads, a 4x4 + 1 monitor grid card,
2D camera moves, whip cuts, rain, fountain spray, radio static).
python3 mall_anim.py <scene> [still_times...]  ->  mall/s<scene>/f_####.png + meta.json (overlays read by compose.py)
Mystery captions sit at the TOP, so overlays here stay in the middle/lower half."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/mall'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; XF = .35
idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
T0 = sum(CFG['durs'][:idx])
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
YEL, WHITE, RED, GREEN = (255, 222, 40), (255, 255, 255), (255, 80, 70), (150, 230, 170)

def wt(word, line=None, end=False, nth=0):
    """local scene time (s) when `word` is spoken in this scene's line (pauses respected)"""
    li = idx if line is None else line; raw = CFG['lines'][li]; words = E.shown(raw).split()
    clip = CFG['durs'][li] - E.lead(li) - E.GAP; tt = E.line_word_times(raw, clip); n = 0
    for k, w in enumerate(words):
        if word.lower() in w.lower():
            if n == nth: return XF + E.lead(li) + tt[k][1 if end else 0]
            n += 1
    raise KeyError(word)
# story clock: 3:00:00 AM lands on the word "three" in line 3
_s3 = sum(CFG['durs'][:3]) + wt('three', line=3) - XF
def clock_str(T):
    s = int(3 * 3600 + (T - _s3)); return f'{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}'

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGM = (1 - .6 * np.clip(((XX / W - .5) ** 2 * 1.6 + (YY / H - .5) ** 2) ** .5 - .22, 0, 1) * 1.6)[..., None]
PL = {}
def raw(name):
    if ('raw', name) not in PL: PL[('raw', name)] = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR).astype(np.float32)
    return PL[('raw', name)]
def plate(name):
    """cinematic plates: upscale + grade into the palette (cold teal-navy shadows, warm lamp highlights)"""
    if name not in PL:
        im = cv2.resize(raw(name), (W, H), interpolation=cv2.INTER_CUBIC); lum = im.mean(2, keepdims=True) / 255
        im = im * .92 + (1 - lum) * np.float32([24, 10, 0]) * .9 - 2
        PL[name] = np.clip(im * (.92 + .12 * lum) * VIGM, 0, 255)
    return PL[name]
NOISE = [np.random.default_rng(k).normal(0, 1, (H // 2, W // 2)).astype(np.float32) for k in range(6)]
SCAN = (1 - .10 * (np.arange(H) % 4 < 2)).astype(np.float32)[:, None, None]
def cctv_base(name, gain=1.0):
    """CCTV look on a feed plate: mono with a cold green-cyan tint, lifted blacks, soft, barrel-ish vignette"""
    key = ('cc', name, gain)
    if key not in PL:
        im = cv2.resize(raw(name), (W, H), interpolation=cv2.INTER_LINEAR)
        g = im.mean(2) / 255.; lo, hi = np.percentile(g, 3), np.percentile(g, 99.3)
        g = np.clip((g - lo * .85) / max(.05, hi - lo * .85) * gain, 0, 1) ** .9   # auto-gain + black level like a night camera
        g = g * g * (3 - 2 * g) * .35 + g * .65
        g = cv2.GaussianBlur(g, (0, 0), 1.3)
        out = np.dstack([g * 205 + 18, g * 235 + 22, g * 200 + 14])          # BGR: green-cyan
        vig = (1 - .55 * np.clip(((XX / W - .5) ** 2 * 1.4 + (YY / H - .5) ** 2) ** .5 - .25, 0, 1) * 1.8)[..., None]
        PL[key] = (out * vig).astype(np.float32)
    return PL[key]
def cctv_fx(img, T, k=1.0):
    """per-frame: grain, scanlines, a rolling bar, low frame rate (8 fps feel handled by caller)"""
    n = cv2.resize(NOISE[int(T * 12) % 6], (W, H), interpolation=cv2.INTER_NEAREST)[..., None]
    img = img + n * 14 * k
    bar = np.exp(-((YY - ((T * .35) % 1.3 - .15) * H) / 60) ** 2)[..., None] * 18 * k
    return (img + bar) * SCAN
def cctv_osd(img, T, cam, rec=True, sz=1.0):
    def f(c):
        text(c, f'CAM {cam}', 70, H * .30, int(54 * sz), WHITE, center=False)
        text(c, clock_str(T), W - 70 - font(int(54 * sz)).measureText(clock_str(T)), H * .30, int(54 * sz), WHITE, center=False)
        if rec and int(T * 2) % 2 == 0:
            c.drawCircle(80, H * .87, 16 * sz, E.P(E.C(255, 40, 30))); text(c, 'REC', 108, H * .87 + 18, int(46 * sz), WHITE, center=False)
        # corner brackets
        for (x, y, dx, dy) in ((50, H * .22, 1, 1), (W - 50, H * .22, -1, 1), (50, H * .92, 1, -1), (W - 50, H * .92, -1, -1)):
            c.drawLine(x, y, x + 70 * dx, y, E.P(E.C(255, 255, 255, 200), 'stroke', 5)); c.drawLine(x, y, x, y + 70 * dy, E.P(E.C(255, 255, 255, 200), 'stroke', 5))
    return sk(img, f)
def feed(name, T, cam, u=0.0, z0=1.0, z1=1.0, c0=(.5, .5), c1=(.5, .5), gain=1.0, fps=8, osd=True):
    """a full-screen CCTV feed with digital zoom (pixelated when it zooms) + on-screen display"""
    Tq = math.floor(T * fps) / fps
    base = cctv_base(name, gain); img = kb(None, u, z0, z1, c0, c1, im=base)
    z = z0 + (z1 - z0) * ease(u)
    if z > 1.6:   # digital zoom: blocky
        q = max(1, int(z / 1.3)); img = cv2.resize(cv2.resize(img, (W // q, H // q), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_NEAREST)
    img = cctv_fx(img, Tq)
    return cctv_osd(img, T, cam) if osd else img

def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), rot=0.0, im=None):
    im = plate(name) if im is None else im; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H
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
def glitch(img, t, dur=.25, seed=0):
    """a video glitch: horizontal slices torn sideways + static"""
    if t < 0 or t > dur: return img
    a = 1 - t / dur; r = np.random.default_rng(int(t * 100) + seed); out = img.copy()
    for _ in range(10):
        y0 = int(r.integers(0, H - 80)); h_ = int(r.integers(10, 90)); dx = int(r.integers(-120, 120) * a)
        out[y0:y0 + h_] = np.roll(out[y0:y0 + h_], dx, axis=1)
    return out + r.normal(0, 40 * a, (H, W, 1)).astype(np.float32)
def flash(img, t, k=200, decay=8): return img + (k * math.exp(-t * decay) if t >= 0 else 0)
def blur(img, s): return cv2.GaussianBlur(img, (0, 0), s) if s > .3 else img
def grade(img, mul=(1, 1, 1), add=0.0): return img * np.float32(mul)[None, None, :] + add
def static(T, k=1.0):
    n = cv2.resize(NOISE[int(T * 24) % 6], (W, H), interpolation=cv2.INTER_NEAREST)
    return (np.dstack([n, n, n]) * 55 + 80) * k

def sk(img, fn):
    a = np.clip(img, 0, 255).astype(np.uint8); bgra = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    s = skia.Surface(W, H); c = s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0)
    fn(c); return s.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def blank(col=(0, 0, 0)): return np.zeros((H, W, 3), np.float32) + np.float32(col)
def font(sz): return skia.Font(E.TF, sz)
def text(c, s, x, y, sz, col=(255, 255, 255), a=1.0, center=True, stroke=True):
    f = font(sz); w = f.measureText(s) if center else 0
    if stroke: c.drawString(s, x - w / 2, y, f, E.P(E.C(0, 0, 0, 200 * a), 'stroke', max(6, sz // 8)))
    c.drawString(s, x - w / 2, y, f, E.P(E.C(*col, 255 * a)))

RAIN = np.random.default_rng(3).random((420, 4))
def rain(img, T, k=1.0, slant=.18, speed=2600, near=1.0):
    def f(c):
        for x, y, z, b in RAIN:
            L_ = (30 + 90 * z) * near; v = speed * (.5 + z)
            py = (y * (H + 300) + T * v) % (H + 300) - 150; px = (x * (W + 400) + py * slant) % (W + 400) - 200
            c.drawLine(px, py, px + L_ * slant, py + L_, E.P(E.C(190, 210, 255, (40 + 90 * z * b) * k), 'stroke', 1 + 2.2 * z))
    return sk(img, f)
MOT = np.random.default_rng(7).random((140, 4))
def motes(img, T, k=1.0):
    lay = np.zeros_like(img)
    for x, y, s, b in MOT:
        px = int((x * W + math.sin(T * .5 + y * 9) * 40 + T * 9) % W); py = int((y * H - T * 10 * (.3 + s)) % H)
        cv2.circle(lay, (px, py), 1 + int(s * s * 4), tuple(c_ * (.2 + .4 * b) * k for c_ in (220, 225, 235)), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.4)
SPR = np.random.default_rng(11).random((160, 3))
def spray(img, T, x, y, k=1.0, r=170):
    """fountain spray: droplets thrown up and falling back (CCTV-bright)"""
    def f(c):
        for a, ph, s in SPR:
            age = (T * (.8 + .4 * s) + ph) % 1.0; ang = a * 2 * math.pi
            px = W * x + math.cos(ang) * r * age * (1 + s); py = H * y - 260 * age + 330 * age * age
            c.drawCircle(px, py, 4 + 6 * s, E.P(E.C(230, 255, 235, 230 * k * (1 - age * .5)), blur=1.5))
    return sk(img, f)
def clock_card(T, hour, minute, u=0.0):
    """the office wall clock, extreme close-up"""
    def f(c):
        c.clear(E.C(12, 16, 22)); cx, cy, R = W / 2, H * .5, 450 * (1 + .06 * ease(u))
        c.drawCircle(cx, cy, R * 1.12, E.P(E.C(30, 32, 36))); c.drawCircle(cx, cy, R, E.P(shader=E.radial(cx - R * .3, cy - R * .3, R * 1.6, [E.C(236, 236, 228), E.C(150, 158, 165)])))
        for k in range(60):
            a = k / 60 * 2 * math.pi; r0 = R * (.86 if k % 5 == 0 else .92)
            c.drawLine(cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * R * .97, cy - math.cos(a) * R * .97, E.P(E.C(20, 20, 20), 'stroke', 12 if k % 5 == 0 else 4))
        for k in range(1, 13):
            a = k / 12 * 2 * math.pi; text(c, str(k), cx + math.sin(a) * R * .72, cy - math.cos(a) * R * .72 + 30, 84, (25, 25, 25), stroke=False)
        ha = (hour % 12 + minute / 60) / 12 * 2 * math.pi; ma = minute / 60 * 2 * math.pi; sa = (int(T * 1) % 60) / 60 * 2 * math.pi
        c.drawLine(cx, cy, cx + math.sin(ha) * R * .5, cy - math.cos(ha) * R * .5, E.P(E.C(15, 15, 15), 'stroke', 30))
        c.drawLine(cx, cy, cx + math.sin(ma) * R * .78, cy - math.cos(ma) * R * .78, E.P(E.C(15, 15, 15), 'stroke', 18))
        c.drawLine(cx, cy, cx + math.sin(sa) * R * .84, cy - math.cos(sa) * R * .84, E.P(E.C(170, 30, 25), 'stroke', 6))
        c.drawCircle(cx, cy, 26, E.P(E.C(15, 15, 15)))
        c.drawCircle(cx, cy, R * 1.5, E.P(E.C(120, 180, 255, 40), blur=140, add=True))
    return sk(blank(), f)

# ---------------------------------------------------------------- feeds on monitors
FEEDS = {1: ('f_svc', 0), 2: ('f_park', 0), 3: ('f_atrium', 0), 4: ('f_esc', 0), 5: ('f_corr', 0), 6: ('f_corr2', 0), 7: ('f_food', 0), 8: ('f_svc', 1),
         9: ('f_fdry', 0), 10: ('f_atrium', 1), 11: ('f_corr', 1), 12: ('f_clean_back', 0), 13: ('f_park', 1), 14: ('f_corr2', 1), 15: ('f_food', 1), 16: ('f_svc', 1)}
FW, FH = 400, 300
def small_feed(name, T, flip=0, num=1, tint=1.0):
    """a 4:3 crop of a feed plate, CCTV-processed at monitor resolution"""
    key = ('sf', name, flip)
    if key not in PL:
        im = raw(name); h, w = im.shape[:2]; ch = int(w * .75); y0 = int(h * .42 - ch / 2)
        cr = im[max(0, y0):max(0, y0) + ch]
        if flip: cr = cr[:, ::-1]
        g = cr.mean(2) / 255.; lo, hi = np.percentile(g, 3), np.percentile(g, 99.3); g = np.clip((g - lo * .85) / max(.05, hi - lo * .85), 0, 1) ** .9; g = cv2.resize(g, (FW, FH), interpolation=cv2.INTER_AREA)
        PL[key] = np.dstack([g * 205 + 18, g * 235 + 22, g * 200 + 14]).astype(np.float32)
    img = PL[key].copy()
    n = NOISE[(int(T * 8) + num) % 6][:FH, :FW, None]; img = img + n * 12
    img = img * (1 - .12 * ((np.arange(FH) % 3) == 0))[:, None, None]
    lab = np.zeros((FH, FW, 3), np.uint8); cv2.putText(lab, f'{num:02d}', (12, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2, cv2.LINE_AA)
    return np.maximum(img * tint, lab.astype(np.float32) * .9)
def feed_for(n, T, state):
    """what monitor n shows right now. state: dict of overrides {n: 'black' | 'static' | plate name}"""
    ov = state.get(n)
    if ov == 'black': return np.zeros((FH, FW, 3), np.float32) + 4
    if ov == 'static':
        s = cv2.resize(NOISE[int(T * 24) % 6], (FW, FH))[..., None]; return np.repeat(s * 60 + 90, 3, axis=2).astype(np.float32)
    if n == 17 and ov is None: return np.zeros((FH, FW, 3), np.float32) + 6
    name, flip = (ov, 0) if isinstance(ov, str) else FEEDS[n]
    if name == 'f_esc': name = f'f_esc{int(T * 4) % 3}'
    return small_feed(name, T, flip, n)
def screens(plate_name, T, state=None, glow=1.0):
    """the office plate with every monitor showing its live feed (perspective-warped into the projected quads)"""
    state = state or {}; base = plate(plate_name).copy()
    quads = json.load(open(f'{ROOT}/plates/{plate_name}.json'))
    src = np.float32([[0, 0], [FW, 0], [FW, FH], [0, FH]]); lay = np.zeros_like(base); msk = np.zeros((H, W, 1), np.float32)
    for nm, q in quads.items():
        n = int(nm[1:]); dst = np.float32([[x * W, y * H] for x, y in q])
        Mx = cv2.getPerspectiveTransform(src, dst)
        x0, y0 = np.floor(dst.min(0)).astype(int); x1, y1 = np.ceil(dst.max(0)).astype(int) + 1
        x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0: continue
        T_ = np.float32([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]]) @ Mx
        fimg = feed_for(n, T, state)
        lay[y0:y1, x0:x1] += cv2.warpPerspective(fimg, T_, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
        msk[y0:y1, x0:x1, 0] += cv2.warpPerspective(np.ones((FH, FW), np.float32), T_, (x1 - x0, y1 - y0))
    msk = np.clip(msk, 0, 1); out = base * (1 - msk) + lay * msk
    return out + cv2.GaussianBlur(lay, (0, 0), 25) * .35 * glow
def quad_center(plate_name, nm):
    q = json.load(open(f'{ROOT}/plates/{plate_name}.json'))[nm]; return (sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4)

def grid_card(T, u=0.0, hi=None, count=None, state=None, show17=True, z=1.0, c=(.5, .5)):
    """the whole monitor wall flat-on: 4x4 feeds + the 17th below; `hi` highlights a screen; `count` ticks screens 1..n"""
    state = state or {}; img = blank((22, 15, 10)); cw, ch = 246, 185; gx = (W - 4 * cw - 3 * 14) / 2; gy = H * .30
    rects = {}
    for r in range(4):
        for cc in range(4):
            n = r * 4 + cc + 1; x = int(gx + cc * (cw + 14)); y = int(gy + r * (ch + 14)); rects[n] = (x, y, cw, ch)
    rects[17] = (int(W / 2 - 170), int(gy + 4 * (ch + 14) + 40), 340, 255)
    for n, (x, y, w, h) in rects.items():
        if n == 17 and not show17: continue
        img[y:y + h, x:x + w] = cv2.resize(feed_for(n, T, state), (w, h), interpolation=cv2.INTER_AREA)
    def f(cv):
        for n, (x, y, w, h) in rects.items():
            if n == 17 and not show17: continue
            on = (count is not None and n <= count) or n == hi
            col = YEL if on else (40, 44, 50); cv.drawRect(skia.Rect.MakeXYWH(x - 4, y - 4, w + 8, h + 8), E.P(E.C(*col), 'stroke', 8 if on else 5))
            if n == hi: cv.drawRect(skia.Rect.MakeXYWH(x - 20, y - 20, w + 40, h + 40), E.P(E.C(255, 222, 40, 120), 'stroke', 20, blur=12))
        if count is not None: text(cv, str(count), W / 2, H * .9, 130, YEL)
    img = sk(img, f)
    if z != 1.0:
        k = clamp((z - 1) / .6); cx, cy = (.5 + (c[0] - .5) * k) * W, (.5 + (c[1] - .5) * k) * H
        Mx = cv2.getRotationMatrix2D((cx, cy), 0, z); Mx[0, 2] += W / 2 - cx; Mx[1, 2] += H / 2 - cy
        img = cv2.warpAffine(img, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(22, 15, 10))
    return img + cv2.GaussianBlur(img, (0, 0), 18) * .25
def grid_rect_center(n):
    cw, ch = 246, 185; gx = (W - 4 * cw - 3 * 14) / 2; gy = H * .30
    if n == 17: return (.5, (gy + 4 * (ch + 14) + 40 + 127) / H)
    r, cc = (n - 1) // 4, (n - 1) % 4; return ((gx + cc * (cw + 14) + cw / 2) / W, (gy + r * (ch + 14) + ch / 2) / H)

def radio_pulse(img, T, x, y, k=1.0):
    """the radio's red LED blinking + static rings"""
    def f(c):
        a = (.5 + .5 * math.sin(T * 18)) * k
        c.drawCircle(W * x, H * y, 140, E.P(E.C(255, 40, 20, 120 * a), blur=50, add=True))
        for j in range(3):
            ph = (T * 1.4 + j / 3) % 1.0; c.drawCircle(W * x, H * y, 60 + 520 * ph, E.P(E.C(255, 120, 90, 120 * (1 - ph) * k), 'stroke', 6))
    return sk(img, f)
def wave(img, T, k=1.0, y=.8):
    """a radio voice waveform strip"""
    def f(c):
        pts = []
        for i in range(120):
            x = W * (.1 + .8 * i / 119); a = (math.sin(i * .9 + T * 31) * math.sin(i * .23 + T * 7)) * 90 * k * (.3 + .7 * abs(math.sin(T * 5 + i * .05)))
            pts.append((x, H * y + a))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]): c.drawLine(x0, y0, x1, y1, E.P(E.C(255, 90, 70, 230), 'stroke', 6))
    return sk(img, f)

# ---------------------------------------------------------------- scenes
OB = 'office_back'
M17 = None
def m17c():
    global M17
    if M17 is None: M17 = quad_center(OB, 'm17')
    return M17
def S0(t, T):   # HOOK: the monitor wall alive, the 17th screen flickers on; whip to the flat grid with 17 highlighted
    c = wt('Seventeen') - .1
    if t < c:
        st = {17: 'static' if int(t * 10) % 3 else 'f_hall17'}
        img = kb(None, t / 2, 1.18, 1.32, (.5, .45), m17c(), im=screens(OB, T, st, 1.2))
        return glitch(img, t % .5, .12, 3)
    u = t - c
    return whip(grid_card(T, u, hi=17, state={17: 'f_hall17'}, z=1.0 + .12 * ease(u / 1.5), c=grid_rect_center(17)), u)
def S1(t, T):
    c = wt('closed') - .1
    if t < c: return rain(kb('ext', t / c, 1.0, 1.12, (.5, .5), (.55, .48)), T, 1.0)
    u = t - c
    return whip(motes(kb('cine_mall', u / 2.5, 1.0, 1.15, (.5, .5), (.5, .45)), T, 1.0), u)
def S2(t, T):
    c = wt('Sixteen') - .1; c2 = wt('Always') - .1
    if t < c: return kb('kai_n', t / c, 1.0, 1.1, (.5, .45), (.5, .42))
    if t < c2:
        u = t - c; n = min(16, 1 + int(u / ((c2 - c) * .8) * 16))
        return whip(grid_card(T, u, count=n, show17=False), u)
    u = t - c2; return whip(kb(None, u / 2.5, 1.0, 1.1, (.5, .5), (.5, .47), im=screens('office_wide', T)), u)
def S3(t, T):
    c = wt('seventeenth') - .1; c2 = wt('flickered') - .05
    if t < c: return clock_card(T, 3, 0, t / c)
    u = t - c
    st = {17: ('static' if (t - c2) < .5 or int(t * 9) % 4 == 0 else 'f_hall17')} if t >= c2 else {}
    img = kb(None, u / 2.5, 1.6, 2.1, m17c(), m17c(), im=screens(OB, T, st, 1.3))
    return whip(glitch(img, t - c2, .3, 5) if t >= c2 else img, u)
def S4(t, T):
    c = wt('hallway') - .1
    img = feed('f_hall17', T, '??', t / (D + PAD), 1.0, 1.25, (.5, .5), (.5, .45), gain=1.0)
    return glitch(img, t, .2, 7) if t < c else img
def S5(t, T):
    cs = [wt('desk') - .1, wt('guard') - .1, wt('back') - .1]
    tgt = (.5, .5)
    if t < cs[0]: return feed('f_hall17', T, '??', t / cs[0], 1.25, 1.5, (.5, .45), tgt, gain=1.0)
    if t < cs[1]: return feed('f_hall17', T, '??', 0, 1.9, 1.9, tgt, tgt, gain=1.0)
    if t < cs[2]: return feed('f_hall17', T, '??', 0, 2.5, 2.5, (.51, .52), (.51, .52), gain=1.0)
    return feed('f_hall17', T, '??', (t - cs[2]) / 1.5, 3.0, 3.3, (.51, .53), (.51, .53), gain=1.0)
def S6(t, T):
    c1 = wt('He') - .05; c2 = wt('second') - .1
    if t < c1: return kb('kai_hand', t / c1, 1.0, 1.1, (.5, .45), (.52, .42))
    if t < c2: u = t - c1; return whip(feed('f_hall17_hand', T, '??', u / 1.5, 2.6, 2.9, (.48, .52), (.48, .51), gain=1.0), u)
    u = t - c2; return whip(shake(kb('kai_s', u / 2, 1.05, 1.2, (.5, .45), (.5, .42)), u, 10, 4), u)
def S7(t, T):
    c = wt('dead') - .1
    if t < c: return grid_card(T, t, hi=4, z=1.0 + .4 * ease(t / c), c=grid_rect_center(4))
    u = t - c; fr = f'f_esc{int(T * 4) % 3}'
    return whip(feed(fr, T, '04', u / 3, 1.0, 1.2, (.5, .5), (.55, .5)), u)
def S8(t, T):
    c = wt('came') - .1; c2 = wt('dry') - .2
    if t < c: return whip(feed('f_fdry', T, '09', t / c, 1.0, 1.1), t)
    if t < c2:
        u = t - c; img = feed('f_fon', T, '09', u / 2.5, 1.1, 1.3, (.5, .5), (.5, .55), osd=False)
        img = spray(img, T, .5, .46, 1.0); return cctv_osd(glitch(img, u, .2, 2), T, '09')
    u = t - c2; img = feed('f_fon', T, '09', u / 2.5, 1.6, 1.9, (.5, .48), (.5, .47), osd=False)
    return whip(cctv_osd(spray(img, T, .5, .5, 1.0, 300), T, '09'), u)
def S9(t, T):
    c = wt('Always') - .1; c2 = wt('walking') - .1
    if t < c: return grid_card(T, t, hi=12, z=1.0 + .4 * ease(t / c), c=grid_rect_center(12))
    if t < c2: u = t - c; return whip(feed('f_clean_back', T, '12', u / (c2 - c), 1.0, 1.5, (.5, .5), (.52, .52)), u)
    u = t - c2; return feed('f_clean_back', T, '12', u / 2.5, 2.0, 2.3, (.52, .52), (.52, .51))
def S10(t, T):
    c = wt('face') - .15
    if t < c: return kb('kai_w', t / c, 1.0, 1.1, (.5, .45), (.5, .42))
    u = t - c; return whip(feed('f_clean_back', T, '12', u / 2, 3.0, 3.6, (.52, .5), (.52, .49)), u)
def S11(t, T):
    c = wt('stopped', end=True); c2 = wt('turned') - .1
    if t < c: return feed('f_clean_back', T, '12', t / c, 2.4, 2.8, (.52, .52), (.52, .51))
    if t < c2: return feed('f_clean_back', T, '12', 0, 2.8, 2.8, (.52, .51), (.52, .51), fps=1)   # he stops: the feed freezes
    u = t - c2; img = feed('f_clean_turn', T, '12', u / 2, 2.8, 3.8, (.52, .51), (.52, .49))
    return shake(glitch(img, u, .35, 9), u, 14, 4)
def S12(t, T):
    LED = (.5, .32)
    return radio_pulse(kb('radio', t / (D + PAD), 1.0, 1.15, (.5, .45), LED), T, LED[0], LED[1], clamp(t / .3))
def S13(t, T):
    c = wt('Count') - .1
    if t < c: return wave(radio_pulse(kb('radio', t / c, 1.15, 1.3, (.5, .4), (.5, .35)), T, .5, .3, .8), T, 1.0, .78)
    u = t - c; return whip(shake(kb('kai_s', u / 2, 1.15, 1.35, (.5, .42), (.5, .38)), u, 8, 4), u)
def S14(t, T):
    c = wt('stood') - .1; c2 = wt('walked') - .1
    if t < c: return whip(feed('f_hall17', T, '17', t / c, 2.2, 2.5, (.5, .52), (.5, .51), gain=1.0), t)
    if t < c2: return glitch(feed('f_hall17', T, '17', 0, 2.5, 2.5, (.51, .52), (.51, .52), gain=1.0), t - c, .3, 4)
    u = t - c2; return glitch(feed('f_hall17_empty', T, '17', u / 2, 2.5, 2.0, (.51, .52), (.51, .52), gain=1.0), u, .3, 6)
def S15(t, T):
    c = wt('two') - .1
    if t < c: return whip(feed('f_svc3', T, '03', t / c, 2.0, 2.4, (.52, .54), (.52, .54)), t)
    u = t - c; return whip(shake(feed('f_svc2', T, '02', u / 2, 2.4, 2.8, (.494, .51), (.494, .51)), u, 8, 4), u)
def S16(t, T):
    c = wt('camera') - .1
    if t < c: return feed('f_svc2', T, '02', t / c, 2.8, 3.1, (.494, .51), (.494, .51))
    u = t - c; img = kb('door_cam', u / 2, 1.1, 1.6, (.5, .36), (.5, .36))
    return whip(radio_pulse(img, T, .5, .5, .5), u)
def S17(t, T):
    c = wt('black') - .1
    st = {1: 'black'} if t >= c else {1: 'f_svc2'}
    img = kb(None, t / (D + PAD), 1.35, 1.6, quad_center(OB, 'm1'), quad_center(OB, 'm1'), im=screens(OB, T, st, 1.0))
    if t >= c: img = glitch(img, t - c, .25, 1) * (1 - .35 * clamp((t - c) / .5))
    return img
def S18(t, T):
    c = wt('desk') - .1; c2 = wt('His') - .1
    if t < c: return kb(None, t / c, 1.2, 1.9, (.5, .45), m17c(), im=screens(OB, T, {1: 'black', 17: 'f_hall17'}, 1.2))
    if t < c2: u = t - c; return whip(feed('f_hall17', T, '17', u / (c2 - c), 2.2, 2.8, (.5, .52), (.5, .51), gain=1.0), u)
    u = t - c2   # the same picture, from behind him: it's this office
    return whip(feed(OB, T, '17', u / 2, 1.0, 1.15, (.5, .5), (.4, .55), gain=.9), u)
def S19(t, T):
    img = feed(OB, T, '17', t / (D + PAD), 1.2, 1.55, (.4, .55), (.32, .62), gain=.9)
    return flash(img, t - .05, 60, 6)
def S20(t, T):
    c = wt('counting') - .1; end = D + PAD - .5
    if t < c: return feed('office_wide', T, '17', t / c, 1.3, 1.0, (.5, .5), (.5, .5), gain=.9)
    if t < end:
        u = t - c; return whip(grid_card(T, u, hi=17, state={17: 'office_wide'}, z=2.6 - 1.6 * ease(u / (end - c)), c=grid_rect_center(17)), u)
    u = t - end   # loop back into frame 1: the monitor wall, the 17th flickering
    return whip(kb(None, 0, 1.18, 1.18, (.5, .45), (.5, .45), im=screens(OB, T, {17: 'static'}, 1.2)), u)

# ---------------------------------------------------------------- overlays (mystery: captions at the top; overlays in the lower half)
def overlays():
    o = []
    if idx == 0: o += [{'type': 'hook', 'text': '16 CAMERAS.|17 SCREENS.', 'y': .7}]
    if idx == 1: o += [{'type': 'label', 'text': 'CLOSED 6 YEARS', 'pos': [.5, .8], 'color': YEL, 'from': wt('closed') - .05}]
    if idx == 3: o += [{'type': 'label', 'text': '3:00 AM', 'pos': [.5, .82], 'color': YEL, 'from': .2, 'to': wt('seventeenth') - .2}]
    if idx == 10: o += [{'type': 'label', 'text': '4 YEARS', 'pos': [.5, .8], 'color': YEL, 'from': .3, 'to': wt('face') - .2}]
    if idx == 20: o += [{'type': 'cta', 'text': 'FOLLOW FOR MORE STORIES', 'y': .74, 'from': .3, 'to': D + PAD - .6}]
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
