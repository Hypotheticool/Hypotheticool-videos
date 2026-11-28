"""What if you jumped into Lake Natron? Every scene animated in 2D over the Cycles plates (natron_plate.py): camera moves, glints,
splashes, steam, burn/sting glow, microscope view, pH scale, temperature bars, real-data Blue Marble globe (helpers from ys_anim.py).
python3 natron_anim.py <scene> [frames...] -> natron/s<scene>/f_####.png + meta.json"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/natron'; CFG = json.load(open(f'{ROOT}/topic.json')); TEXD = '/home/claude/b3d/assets/textures'
FPS = 24; PAD = .75; idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
ease = lambda t: .5 - .5 * math.cos(math.pi * min(max(t, 0), 1))
eout = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
clamp = lambda t: min(max(t, 0.0), 1.0)
XX = np.arange(W, dtype=np.float32)[None, :]; YY = np.arange(H, dtype=np.float32)[:, None]

# ------------------------------------------------------------------ textures (lazy)
TX = {}
def tex(n, gray=False):
    if n not in TX:
        im = cv2.imread(f'{TEXD}/{n}.jpg', cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR)
        TX[n] = im
    return TX[n]

def stars(T=0.0, k=.55, drift=4.0):
    """real Milky Way star map, a dark slice of it as the space backdrop, slowly drifting"""
    if 'bg' not in TX:
        s = tex('stars_milky_way'); sl = s[1100:1100 + 1600, 2600:2600 + 900]
        TX['bg'] = cv2.resize(sl, (W + 200, H + 200), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    b = TX['bg']; ox = int(100 + 60 * math.sin(T * .05 * drift)); oy = int(100 + 40 * math.cos(T * .04 * drift))
    return b[oy:oy + H, ox:ox + W] * k

def latlon_view(lat, lon, lon0, lat0):
    """unit vector in view space (x right, y up, z toward the viewer) of a point on the globe"""
    la, lo, a = math.radians(lat), math.radians(lon - lon0), math.radians(lat0)
    xg, yg, zg = math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)
    return xg, yg * math.cos(a) - zg * math.sin(a), yg * math.sin(a) + zg * math.cos(a)

def gpt(lat, lon, g):
    """screen point of (lat, lon) for globe params g = dict(cx, cy, R, lon0, lat0); returns (x, y, visible)"""
    x, y, z = latlon_view(lat, lon, g['lon0'], g['lat0']); return g['cx'] + x * g['R'], g['cy'] - y * g['R'], z > 0

def globe(img, cx, cy, R, lon0, lat0=10.0, sun=(-.55, .25, .8), clouds=True, cloud_lon=0.0, night=1.0, atmo=1.0, recolor=None,
          kind='earth', glint=True):
    """draw the real-data Earth (or Moon) into img (float BGR) - orthographic, lit by `sun` (view-space direction)"""
    s = np.array(sun, np.float32); s /= np.linalg.norm(s)
    ext = R * 1.12; x0, x1 = int(max(0, cx - ext)), int(min(W, cx + ext)); y0, y1 = int(max(0, cy - ext)), int(min(H, cy + ext))
    if x1 <= x0 or y1 <= y0: return img
    xs = (XX[:, x0:x1] - cx) / R; ys = -(YY[y0:y1] - cy) / R
    r2 = xs * xs + ys * ys; r = np.sqrt(r2); inside = r2 < 1
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    a = math.radians(lat0); ca, sa = math.cos(a), math.sin(a)
    yg = ys * ca + z * sa; zg = -ys * sa + z * ca
    lat = np.degrees(np.arcsin(np.clip(yg, -1, 1))); lon = lon0 + np.degrees(np.arctan2(xs, zg))
    lon = (lon + 180) % 360 - 180
    sub = img[y0:y1, x0:x1]
    dif = xs * s[0] + ys * s[1] + z * s[2]
    if kind == 'moon':
        t = tex('moon'); th, tw = t.shape[:2]
        mu = ((lon + 180) / 360 * tw).astype(np.float32); mv = ((90 - lat) / 180 * th).astype(np.float32)
        col = cv2.remap(t, mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
        out = col * (np.clip(dif, 0, 1) ** .9 * 1.15 + .025)[..., None]
    else:
        t = tex('earth_day'); th, tw = t.shape[:2]
        mu = ((lon + 180) / 360 * tw).astype(np.float32); mv = ((90 - lat) / 180 * th).astype(np.float32)
        col = cv2.remap(t, mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
        sp = tex('earth_specular', True); sh_, sw_ = sp.shape
        water = cv2.remap(sp, mu * sw_ / tw, mv * sh_ / th, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) / 255
        if recolor is not None: col, water = recolor(col, water, lat, lon)
        lit = np.clip(dif, 0, 1)
        term = np.clip(1 - np.abs(dif) * 5, 0, 1) * (dif > -.05)             # warm band along the terminator
        out = col * (lit ** .85 * 1.18 + .018)[..., None]
        out += (term * .25 * lit)[..., None] * np.array([40, 110, 255], np.float32) * .25
        if glint:
            hv = s + np.array([0, 0, 1], np.float32); hv /= np.linalg.norm(hv)
            nh = np.clip(xs * hv[0] + ys * hv[1] + z * hv[2], 0, 1)
            out += (water * nh ** 70 * 210 * (dif > 0))[..., None] * np.array([.95, .9, .8], np.float32)
        if night > 0:
            nl = tex('earth_night'); nn = cv2.remap(nl, mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
            dark = np.clip((.06 - dif) / .22, 0, 1)
            out += nn * np.array([.55, .8, 1.15], np.float32) * (dark * night * 1.4)[..., None]
        if clouds:
            cl = tex('earth_clouds', True); cu = (((lon - cloud_lon + 180) % 360) / 360 * tw).astype(np.float32)
            cc = cv2.remap(cl, cu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) / 255
            cc = cc ** 1.4 * .92
            out = out * (1 - cc[..., None]) + (cc * (lit ** .9 * 250 + 4))[..., None] * np.array([1, 1, .98], np.float32)
        haze = (1 - z) ** 2.2 * np.clip(dif + .25, 0, 1)                    # blue limb haze inside the disk
        out = out * (1 - .45 * haze[..., None]) + (haze * 150)[..., None] * np.array([1, .62, .3], np.float32) * atmo
    aa = np.clip((1 - r) * R, 0, 1)[..., None]
    res = sub * (1 - aa) + out * aa
    if kind != 'moon' and atmo > 0:   # thin glowing atmosphere just outside the limb, on the day side
        rim = np.exp(-np.clip(r - 1, 0, None) * R / (R * .022)) * (r >= .995)
        nx, ny = xs / np.maximum(r, 1e-3), ys / np.maximum(r, 1e-3)
        dl = np.clip(nx * s[0] + ny * s[1] + .35, 0, 1)
        res += (rim * dl * 190 * atmo)[..., None] * np.array([1, .6, .28], np.float32)
    img = img.copy(); img[y0:y1, x0:x1] = res
    return img

# ------------------------------------------------------------------ plates + camera moves
PL = {}
def plate(name):
    if name not in PL:
        im = cv2.imread(f'{ROOT}/plates/{name}.png', cv2.IMREAD_COLOR)
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        PL[name] = im.astype(np.float32)
    return PL[name]
FXD = {}
def fx(pl, k, d=(.5, .5)):
    if pl not in FXD:
        p = f'{ROOT}/plates/fx_{pl}.json'; FXD[pl] = json.load(open(p)) if os.path.exists(p) else {}
    return FXD[pl].get(k, d)
def cclamp(cx, cy, z):
    m = 14 / max(z, 1e-3); hx, hy = W / (2 * z) + m, H / (2 * z) + m
    if hx < W / 2: cx = min(max(cx, hx), W - hx)
    if hy < H / 2: cy = min(max(cy, hy), H - hy)
    return cx, cy
def kb(name, u, z0, z1, c0=(.5, .5), c1=(.5, .5), src=None, shake=0.0, T=0.0, rot=0.0):
    im = plate(name) if src is None else src; t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H; cx, cy = cclamp(cx, cy, z)
    sx = shake * (math.sin(T * 47) + .6 * math.sin(T * 83 + 1)) * 9; sy = shake * (math.sin(T * 53 + 2) + .6 * math.sin(T * 71)) * 9
    Mt = cv2.getRotationMatrix2D((cx, cy), rot, z); Mt[0, 2] += W / 2 - cx + sx; Mt[1, 2] += H / 2 - cy + sy
    return cv2.warpAffine(im, Mt, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def kb_pt(px, py, u, z0, z1, c0=(.5, .5), c1=(.5, .5)):
    t = ease(u); z = z0 + (z1 - z0) * t
    cx = (c0[0] + (c1[0] - c0[0]) * t) * W; cy = (c0[1] + (c1[1] - c0[1]) * t) * H; cx, cy = cclamp(cx, cy, z)
    return W / 2 + (px * W - cx) * z, H / 2 + (py * H - cy) * z, z

# ------------------------------------------------------------------ effects
def glow(img, x, y, r, a, col=(210, 245, 255)):
    if a <= 0: return img
    x0, x1 = int(max(0, x - 3 * r)), int(min(W, x + 3 * r)); y0, y1 = int(max(0, y - 3 * r)), int(min(H, y + 3 * r))
    if x1 <= x0 or y1 <= y0: return img
    d2 = ((XX[:, x0:x1] - x) ** 2 + (YY[y0:y1] - y) ** 2) / (r * r)
    g = (np.exp(-d2 * 2.2) + np.exp(-d2 * .35) * .35) * a
    img = img.copy(); img[y0:y1, x0:x1] += g[..., None] * np.array(col, np.float32); return img
RNG = np.random.default_rng(11); MOTES = RNG.random((160, 4))
def dust(img, T, col=(150, 190, 255), k=1.0, drift=(8, -14)):
    lay = np.zeros_like(img)
    for x, y, s, b in MOTES:
        px = int((x * W + T * drift[0] * (.5 + s) + 14 * math.sin(T * .6 + y * 7)) % W); py = int((y * H + T * drift[1] * (.5 + s)) % H)
        v = (20 + 60 * b * b) * k; cv2.circle(lay, (px, py), 1 + int(s * 2.4), (col[0] * v / 255, col[1] * v / 255, col[2] * v / 255), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.4)
def wind(img, T, a=1.0, n=45, seed=3, col=(120, 150, 175), speed=2.2, y0=0, y1=H):
    """horizontal wind/dust streaks racing east (screen right)"""
    if a <= 0: return img
    lay = np.zeros_like(img); P = np.random.default_rng(seed).random((n, 4))
    for u, v, s, ph in P:
        t = (u + T * speed * (.5 + s)) % 1.0; sx = -400 + t * (W + 800); sy = y0 + v * (y1 - y0) + 30 * math.sin(T * 3 + ph * 9)
        L = 120 + 360 * s; cv2.line(lay, (int(sx), int(sy)), (int(sx - L), int(sy + L * .04)), col, 1 + int(3 * s * s), cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 4.5) * .4 * a
def haze(img, a, col=(95, 130, 165)):
    if a <= 0: return img
    g = np.clip((YY / H - .25) * 1.6, 0, 1)[..., None] * 0 + 1
    return img * (1 - a) + (img.mean(2, keepdims=True) * .35 + np.array(col, np.float32) * .65) * a
def tint(img, col, a): return img * (1 - a) + (img.mean(2, keepdims=True) * np.array(col, np.float32) / 255) * a
def desat(img, a, dark=0.0): g = img.mean(2, keepdims=True); return (img * (1 - a) + g * a) * (1 - dark)
def vignette(img, a):
    m = np.clip(((XX / W - .5) ** 2 + (YY / H - .5) ** 2 * .45) * 3.2, 0, 1); return img * (1 - m[..., None] * a)
def blurdim(img, a):
    if a <= 0: return img
    b = cv2.GaussianBlur(img, (0, 0), 3 + 22 * a); return vignette(b * (1 - .55 * a), a)
def flash(img, a): return img + 255 * max(a, 0)
def grade_gold(img, a=1.0):   # golden-hour plates pushed into the channel palette: teal shadows, warm highlights
    lum = img.mean(2, keepdims=True) / 255
    return img * (1 - .25 * a) + a * .25 * (lum * np.array([60, 170, 255], np.float32) + (1 - lum) * np.array([70, 45, 15], np.float32))

# ------------------------------------------------------------------ debris sprites (RGBA renders) flying east
SP = {}
def sprite(n):
    if n not in SP:
        p = f'{ROOT}/plates/sp_{n}.png'; im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        if im is None: im = np.zeros((600, 600, 4), np.uint8)
        ys_, xs_ = np.nonzero(im[..., 3] > 8)
        if len(xs_): im = im[max(0, ys_.min() - 4):ys_.max() + 5, max(0, xs_.min() - 4):xs_.max() + 5]
        SP[n] = im.astype(np.float32)
    return SP[n]
def paste(img, spr, x, y, w, ang=0.0, blur=0, a=1.0, dark=0.0):
    h = int(spr.shape[0] * w / spr.shape[1]); w = int(w)
    if w < 4 or h < 4: return img
    s = cv2.resize(spr, (w, h), interpolation=cv2.INTER_AREA)
    D_ = int(math.hypot(w, h)) + 4; can = np.zeros((D_, D_, 4), np.float32); ox, oy = (D_ - w) // 2, (D_ - h) // 2; can[oy:oy + h, ox:ox + w] = s
    Mr = cv2.getRotationMatrix2D((D_ / 2, D_ / 2), ang, 1); can = cv2.warpAffine(can, Mr, (D_, D_))
    if blur > 1:   # horizontal motion blur
        k = np.zeros((1, int(blur)), np.float32); k[:] = 1 / int(blur); can = cv2.filter2D(can, -1, k)
    x0, y0 = int(x - D_ / 2), int(y - D_ / 2); X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(W, x0 + D_), min(H, y0 + D_)
    if X1 <= X0 or Y1 <= Y0: return img
    c = can[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; al = c[..., 3:4] / 255 * a
    img = img.copy(); img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - al) + c[..., :3] * (1 - dark) * al; return img
DEB = np.random.default_rng(21).random((26, 6))
KINDS = ['board', 'roof', 'bin', 'board', 'tree', 'roof', 'board', 'bin']
def debris(img, T, a=1.0, n=14, scale=1.0, y0=.4, y1=.64, speed=1.0, include=None):
    """boards, roof panels, bins and whole trees tumbling east (right) at speed, with motion blur"""
    for k in range(n):
        u, v, s, ph, sp_, rr = DEB[k % len(DEB)]; kd = include[k % len(include)] if include else KINDS[k % len(KINDS)]
        t = (ph + T * (.55 + .5 * sp_) * speed) % 1.25 - .15
        x = -250 + t * (W + 500); y = (y0 + (y1 - y0) * v) * H - 120 * t * (rr - .3)
        wpx = (40 + 90 * s) * scale * (2.2 if kd == 'tree' else 1)
        img = paste(img, sprite(kd), x, y, wpx, ang=(T * (200 + 300 * rr) * (1 if k % 2 else -1)) % 360, blur=22 + 40 * sp_, a=a, dark=.25)
    return img

# ------------------------------------------------------------------ skia helpers
def sk_begin(img):
    bgra = np.dstack([np.clip(img, 0, 255).astype(np.uint8), np.full((H, W), 255, np.uint8)])
    surf = skia.Surface(W, H); c = surf.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(bgra), colorType=skia.kBGRA_8888_ColorType), 0, 0); return surf, c
def sk_end(surf): return surf.makeImageSnapshot().toarray()[..., :3].astype(np.float32)
def Pn(col, a=255, style='fill', w=0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(int(col[0]), int(col[1]), int(col[2]), int(max(0, min(255, a)))))
    if style == 'stroke': p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def text(c, s, x, y, size, col=(255, 255, 255), a=255, align='c', outline=True):
    f = skia.Font(E.TF, size); w = f.measureText(s); x0 = x - w / 2 if align == 'c' else (x - w if align == 'r' else x)
    if outline: c.drawString(s, x0, y, f, Pn((0, 0, 0), a * .85, 'stroke', size * .14))
    c.drawString(s, x0, y, f, Pn(col, a))
GOLD = (255, 205, 70); CYAN = (110, 215, 255); WHITE = (255, 255, 255); RED = (255, 80, 60); GREY = (200, 200, 200); BLUE = (90, 170, 255)
def arrow(c, x0, y0, x1, y1, col, a, w=8, head=22):
    c.drawLine(x0, y0, x1, y1, Pn(col, a, 'stroke', w)); ang = math.atan2(y1 - y0, x1 - x0)
    pth = skia.Path(); pth.moveTo(x1 + math.cos(ang) * head * .4, y1 + math.sin(ang) * head * .4)
    pth.lineTo(x1 - math.cos(ang - .5) * head, y1 - math.sin(ang - .5) * head); pth.lineTo(x1 - math.cos(ang + .5) * head, y1 - math.sin(ang + .5) * head); pth.close()
    c.drawPath(pth, Pn(col, a))

# ------------------------------------------------------------------ globe shots
def G(cx=W / 2, cy=H * .47, R=430, lon0=10.0, lat0=12.0): return dict(cx=cx, cy=cy, R=R, lon0=lon0, lat0=lat0)
SPIN_DPS = 26.0   # degrees of longitude per second on screen (sped up for the eye; labeled)
def earth(T, g, sun=(-.55, .25, .8), spin=True, k_bg=.55, **kw):
    img = stars(T, k_bg); lon0 = g['lon0'] - (SPIN_DPS * T if spin is True else (spin if spin else 0))
    gg = dict(g, lon0=lon0)
    return globe(img, g['cx'], g['cy'], g['R'], lon0, g['lat0'], sun, cloud_lon=-2 * T if spin else 0, **kw), gg
def spin_arrows(img, g, a=1.0, T=0.0, lats=(0,), col=GOLD, lens=None):
    """curved arrows along latitude circles on the visible face, pointing east (direction of rotation)"""
    surf, c = sk_begin(img)
    for k, la in enumerate(lats):
        L = (lens[k] if lens else 50) * clamp(a * 1.4)
        ph = (T * 14) % 30
        for s0 in range(-60, 60, 40):
            lo0 = g['lon0'] + s0 + ph - 15; pts = [gpt(la, lo0 + d, g) for d in np.linspace(0, L, 14)]
            pts = [(x, y) for x, y, v in pts if v]
            if len(pts) < 3: continue
            pth = skia.Path(); pth.moveTo(*pts[0])
            for q in pts[1:]: pth.lineTo(*q)
            c.drawPath(pth, Pn(col, 255 * a, 'stroke', 9)); arrow(c, *pts[-2], *pts[-1], col, 255 * a, 9, 26)
    return sk_end(surf)
def latline(img, g, lat, col=GOLD, a=1.0, w=6, glow_=True):
    surf, c = sk_begin(img); pts = [gpt(lat, g['lon0'] + d, g) for d in np.linspace(-95, 95, 120)]
    pth = skia.Path(); first = True
    for x, y, v in pts:
        if not v: first = True; continue
        if first: pth.moveTo(x, y); first = False
        else: pth.lineTo(x, y)
    if glow_: c.drawPath(pth, Pn(col, 120 * a, 'stroke', w * 3, blur=10))
    c.drawPath(pth, Pn(col, 255 * a, 'stroke', w)); return sk_end(surf)
def marker(img, x, y, T, a=1.0, col=(80, 220, 255), lab=None):
    surf, c = sk_begin(img)
    for k in range(3):
        t = (T * .7 + k / 3) % 1.0; c.drawCircle(x, y, 16 + 80 * t, Pn(col, 255 * a * (1 - t), 'stroke', 5))
    c.drawCircle(x, y, 12, Pn(col, 255 * a)); c.drawCircle(x, y, 24, Pn(col, 160 * a, blur=10))
    if lab: text(c, lab, x, y - 40, 46, WHITE, 255 * a)
    return sk_end(surf)
def bars(img, u, rows, title=None, maxv=1100, y0=H * .2):
    """comparison bars: rows = [(label, value, color, text)]"""
    surf, c = sk_begin(img); a = 255 * eout(u * 3)
    c.drawRoundRect(skia.Rect.MakeXYWH(60, y0 - 90, W - 120, 120 + 150 * len(rows)), 30, 30, Pn((8, 12, 20), 200 * a / 255))
    if title: text(c, title, W / 2, y0 - 22, 44, GREY, a)
    for k, (lab, v, col, tx) in enumerate(rows):
        yy = y0 + 40 + 150 * k; p = eout(u * 1.8 - k * .25); L = (W - 240) * v / maxv * p
        text(c, lab, 120, yy, 44, WHITE, a, 'l')
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 18, max(L, 1), 50), 25, 25, Pn(col, a))
        text(c, tx, min(120 + L + 20, W - 330), yy + 60, 46, col, a * clamp(p * 2), 'l')
    return sk_end(surf)

# ================================================================== Yellowstone: procedural ash / steam (puff particles)
ORANGE = (255, 140, 40); ASHC = (170, 165, 160)
def fbm(n, seed, octaves=5, base=4):
    r = np.random.default_rng(seed); out = np.zeros((n, n), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        s = base * 2 ** o; a = r.random((s + 1, s + 1)).astype(np.float32)
        out += cv2.resize(a, (n, n), interpolation=cv2.INTER_CUBIC) * amp; tot += amp; amp *= .5
    return out / tot
PUFFS = []
def puffs():
    if not PUFFS:
        n = 256; yy, xx = (np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1).astype(np.float32)
        r = np.sqrt(xx ** 2 + yy ** 2)
        for k in range(8):
            f = fbm(n, 100 + k)
            al = np.clip((1 - r) * 2.4, 0, 1) * np.clip((f - .5) * 4 + (1 - r) * 1.6 - .15, 0, 1)
            sh = np.clip(.6 - yy * .5 - xx * .18 + (f - .5) * 1.1, 0, 1.15)
            bot = np.clip((yy + .1) * 1.3, 0, 1)
            PUFFS.append((al, sh, bot))
    return PUFFS
def puff(img, x, y, r, lit, dark, a=1.0, k=0, glow=0.0, gcol=(40, 120, 255)):
    """one billowing puff (BGR colors); glow = incandescent light from below"""
    s = int(2 * r)
    if s < 6 or a <= 0: return
    x0, y0 = int(x - r), int(y - r); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + s), min(H, y0 + s)
    if X1 <= X0 or Y1 <= Y0: return
    al, sh, bot = puffs()[k % 8]
    al = cv2.resize(al, (s, s))[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * a
    sh = cv2.resize(sh, (s, s))[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
    col = np.array(dark, np.float32) + (np.array(lit, np.float32) - np.array(dark, np.float32)) * sh
    if glow > 0:
        bt = cv2.resize(bot, (s, s))[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]; col = col + np.array(gcol, np.float32) * glow * bt
    sub = img[Y0:Y1, X0:X1]; sub *= (1 - al); sub += col * al
PR = np.random.default_rng(7).random((400, 6))
import random
def steam_plume(img, T, vx, vy, scale=1.0, n=40, a=1.0):
    items = []
    for i in range(n):
        ph, jx, sz, kk, sd, side = PR[i + 60]; t = (ph + T * .12) % 1.0
        x = vx + (jx - .5) * 80 * scale * (1 + 2 * t) + 60 * t * scale * math.sin(T * .5 + i); y = vy - t * 700 * scale
        items.append((t, x, y, (30 + 120 * t) * scale * (.6 + .8 * sz), int(kk * 8)))
    for t, x, y, r, kk in sorted(items, key=lambda q: -q[0]):
        puff(img, x, y, r, (245, 245, 243), (170, 172, 178), a * (1 - t) ** .7 * .8, kk)
    return img

NZ = {}
def noise_screen(seed=3):
    if seed not in NZ: NZ[seed] = cv2.resize(fbm(256, seed, 5, 3), (W, H), interpolation=cv2.INTER_CUBIC)
    return NZ[seed]

# ================================================================== Lake Natron
LN = (-2.42, 36.05)   # Lake Natron (NASA Earth Observatory)
def shimmer(img, T, k=1.0, y0=.55, n=120, seed=2):
    """sun glints dancing on the brine"""
    lay = np.zeros_like(img); P = np.random.default_rng(seed).random((n, 4))
    for u_, v_, s_, p_ in P:
        a = max(0, math.sin(T * (3 + 4 * s_) + p_ * 20)) ** 6
        if a < .05: continue
        x = int(u_ * W + 10 * math.sin(T + p_ * 7)); y = int((y0 + (1 - y0) * v_) * H)
        cv2.ellipse(lay, (x, y), (int(4 + 10 * s_), 1 + int(2 * s_)), 0, 0, 360, (150 * a, 210 * a, 255 * a), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.6) * k
def splash(img, T, x, y, a=1.0, n=50, scale=1.0, seed=6):
    lay = np.zeros_like(img); P = np.random.default_rng(seed).random((n, 4))
    for u_, v_, s_, p_ in P:
        t = (p_ + T * (.9 + .6 * s_)) % 1.0; ang = (u_ - .5) * 2.6; sp = (180 + 380 * v_) * scale
        px = x + math.sin(ang) * sp * t; py = y - math.cos(ang) * sp * t * 1.3 + 700 * t * t * scale
        cv2.circle(lay, (int(px), int(py)), 2 + int(5 * s_ * scale), (40, 70, 200), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.2) * 1.1 * a
def sting(img, T, x, y, a=1.0, col=(60, 90, 255), r=60):
    """pulsing burn glow + little sparks (stinging skin / eyes)"""
    p = .7 + .3 * math.sin(T * 14)
    img = glow(img, x, y, r, .9 * a * p, col)
    lay = np.zeros_like(img); P = np.random.default_rng(9).random((18, 3))
    for u_, v_, s_ in P:
        t = (s_ + T * 2.2) % 1.0; ang = u_ * 6.28; d = r * (.6 + 2.2 * t)
        cv2.line(lay, (int(x + math.cos(ang) * d), int(y + math.sin(ang) * d)), (int(x + math.cos(ang) * (d + 18)), int(y + math.sin(ang) * (d + 18))), (120, 170, 255), 3, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.5) * (1 - .5) * a
def redwash(img, a): return img * (1 - a) + (img * np.array([.55, .6, 1.35], np.float32)) * a
def window(img, u, T):
    """ISS-style window: rounded frame, slight reflections, cupola feel"""
    surf, c = sk_begin(img); a = 255
    pth = skia.Path(); pth.addRect(skia.Rect.MakeWH(W, H)); pth.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(70, 260, W - 140, H - 640), 160, 160)); pth.setFillType(skia.PathFillType.kEvenOdd)
    c.drawPath(pth, Pn((22, 24, 28), 255)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(70, 260, W - 140, H - 640), 160, 160), Pn((90, 95, 105), 255, 'stroke', 18))
    for k in range(12):
        ang = k / 12 * 6.28; c.drawCircle(W / 2 + math.cos(ang) * (W / 2 - 40), H / 2 - 60 + math.sin(ang) * (H / 2 - 230), 9, Pn((120, 125, 135), 255))
    c.drawLine(200, 400, 420, 260, Pn((255, 255, 255), 30, 'stroke', 40, blur=12))
    return sk_end(surf)
def microbes(img, u, T):
    """microscope view: round red haloarchaea + spiral blue-green Arthrospira (Spirulina) filaments; illustration, not to scale"""
    img = blurdim(img, .8); cx, cy, rr = W / 2, H * .45, 420
    m = (((XX - cx) ** 2 + (YY - cy) ** 2) < rr * rr * eout(u * 3) ** 2).astype(np.float32)[..., None]
    base = np.zeros_like(img) + np.array([45, 55, 120], np.float32) * (.7 + .3 * noise_screen(17)[..., None])
    surf, c = sk_begin(base); rg = np.random.default_rng(3)
    for k in range(120):
        x, y, s = rg.random() * W, rg.random() * H, rg.random()
        x += 40 * math.sin(T * .6 + k); y += 30 * math.cos(T * .5 + k * 1.7)
        c.drawCircle(x, y, 9 + 10 * s, Pn((230, 55, 45), 230)); c.drawCircle(x - 4, y - 4, 4 + 3 * s, Pn((255, 150, 140), 200))
    for k in range(8):
        x0, y0, ang = rg.random() * W, rg.random() * H, rg.random() * 6.28; pth = skia.Path()
        for j in range(60):
            t = j / 59; px = x0 + math.cos(ang) * t * 260 + math.sin(t * 25 + T * 2) * 14 * -math.sin(ang); py = y0 + math.sin(ang) * t * 260 + math.sin(t * 25 + T * 2) * 14 * math.cos(ang)
            (pth.moveTo if j == 0 else pth.lineTo)(px, py)
        c.drawPath(pth, Pn((60, 175, 120), 240, 'stroke', 9))
    base = sk_end(surf); out = img * (1 - m) + base * m
    surf, c = sk_begin(out); c.drawCircle(cx, cy, rr * eout(u * 3), Pn((20, 20, 24), 255, 'stroke', 26)); c.drawCircle(cx, cy, rr * eout(u * 3) + 13, Pn((140, 140, 150), 255, 'stroke', 4))
    return sk_end(surf)
def ph_scale(img, u, T):
    surf, c = sk_begin(blurdim(img, .75)); a = 255 * eout(u * 4); x0, x1, y = 90, W - 90, H * .44
    text(c, 'pH SCALE', W / 2, y - 150, 46, GREY, a)
    cols = [(40, 40, 230), (40, 120, 240), (40, 200, 240), (60, 220, 160), (90, 210, 80), (200, 160, 60), (230, 90, 120), (200, 50, 150)]
    sh = skia.GradientShader.MakeLinear([(x0, y), (x1, y)], [skia.Color(cc[2], cc[1], cc[0], int(a)) for cc in cols])
    p = skia.Paint(AntiAlias=True); p.setShader(sh); c.drawRoundRect(skia.Rect.MakeLTRB(x0, y - 40, x1, y + 40), 40, 40, p)
    X = lambda v: x0 + (x1 - x0) * v / 14
    for v in (0, 7, 14): text(c, str(v), X(v), y + 100, 40, WHITE, a)
    text(c, 'ACID', X(1.5), y - 60, 34, GREY, a); text(c, 'ALKALINE', X(12.4), y - 60, 34, GREY, a)
    f = clamp(u * 2.2 - .3)
    c.drawLine(X(7), y - 50, X(7), y + 50, Pn(WHITE, a, 'stroke', 6)); text(c, 'PURE WATER', X(7), y + 150, 36, WHITE, a)
    if f > 0:
        c.drawRoundRect(skia.Rect.MakeLTRB(X(9), y - 56, X(10.5), y + 56), 14, 14, Pn(GOLD, 255 * f, 'stroke', 8))
        text(c, 'LAKE NATRON', (X(9) + X(10.5)) / 2, y - 80, 44, GOLD, 255 * f); text(c, '9-10.5', (X(9) + X(10.5)) / 2, y + 150, 44, GOLD, 255 * f)
    g = clamp(u * 2.2 - 1.1)
    if g > 0:
        c.drawLine(X(10.5), y + 60, X(10.5), y + 200, Pn(CYAN, 255 * g, 'stroke', 5)); text(c, 'MILK OF MAGNESIA', X(10.5) - 60, y + 250, 40, CYAN, 255 * g); text(c, '~10.5', X(10.5) - 60, y + 300, 40, CYAN, 255 * g)
    return sk_end(surf)
def polaroid(img_bg, src, u, T, ang=-4, label=None):
    img = blurdim(img_bg, .85) * .6
    ph = cv2.cvtColor(np.clip(src, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)[..., None] * np.array([.92, .97, 1.0], np.float32)
    pw, phh = 760, 1000; small = cv2.resize(src if False else ph, (pw, phh)); small = cv2.resize(cv2.resize(ph[H // 6:H // 6 + int(H * .55), :], (pw, phh)), (pw, phh))
    can = np.full((phh + 220, pw + 80, 4), 255, np.float32); can[..., :3] = 238; can[40:40 + phh, 40:40 + pw, :3] = small
    t = eout(u * 2.2); y_off = (1 - t) * 900
    Mr = cv2.getRotationMatrix2D(((pw + 80) / 2, (phh + 220) / 2), ang * (1 - .5 * t), 1.0); Dw, Dh = pw + 80, phh + 220
    rot = cv2.warpAffine(can, Mr, (Dw, Dh), borderValue=(0, 0, 0, 0))
    x0, y0 = int(W / 2 - Dw / 2), int(H * .42 - Dh / 2 + y_off); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + Dw), min(H, y0 + Dh)
    if X1 > X0 and Y1 > Y0:
        cc = rot[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; al = cc[..., 3:4] / 255
        sh = img[Y0:Y1, X0:X1] * (1 - .5 * al); img = img.copy(); img[Y0:Y1, X0:X1] = sh * (1 - al) + cc[..., :3] * al
    if label:
        surf, c = sk_begin(img); text(c, label, W / 2, H * .42 + Dh / 2 + 40 + y_off, 34, GREY, 255 * t); img = sk_end(surf)
    return img
def globe_zoom(T, u):
    z = 1 + 5 * ease(u); g = G(cx=W / 2, cy=H * .45, R=430 * z, lon0=36.05 + 30 * (1 - ease(u)), lat0=-2.4 + 10 * (1 - ease(u)))
    img = stars(T, .5); img = globe(img, g['cx'], g['cy'], g['R'], g['lon0'], g['lat0'], sun=(-.4, .3, .85), cloud_lon=-2 * T)
    x, y, v = gpt(*LN, g); return marker(img, x, y, T, 1.0, (60, 90, 255), 'LAKE NATRON' if u > .3 else None) if v else img

def shots():
    BIRD = fx('stone_bird', 'bird', (.55, .45)); EYES = fx('wade_cu', 'eyes', (.45, .4)); KNEE = fx('wade', 'knee', (.5, .7)); FACE = fx('wade', 'face', (.5, .5))
    VENT = fx('springs', 'vent', (.5, .6)); LEGS = fx('legs', 'legs', (.5, .6)); NEST = fx('nests', 'nest', (.5, .6))
    def P(name, T, u, z0, z1, c0=(.5, .5), c1=(.5, .5), shake=0.0, glint=0.0, rot=0.0):
        img = kb(name, u, z0, z1, c0, c1, shake=shake, T=T, rot=rot)
        if glint: img = shimmer(img, T, glint)
        return vignette(img, .45)
    def bird(T, u, z0, z1, c0=None, c1=None):
        c0 = c0 or (BIRD[0], BIRD[1]); c1 = c1 or (BIRD[0], BIRD[1] + .01)
        return dust(P('stone_bird', T, u, z0, z1, c0, c1, glint=.8), T, (180, 220, 255), .5, (4, -8))
    def springs(T, u, z0, z1, c0=(.5, .55), c1=(.5, .55)):
        img = kb('springs', u, z0, z1, c0, c1); vx, vy, z = kb_pt(VENT[0], VENT[1], u, z0, z1, c0, c1)
        return vignette(steam_plume(img, T, vx * W, vy, z * .9, 50, .9), .4)
    def wade(T, u, z0, z1, c0=(.5, .5), c1=(.5, .5), sp=0.0):
        img = P('wade', T, u, z0, z1, c0, c1, glint=.7, shake=.15 * sp); kx, ky, z = kb_pt(KNEE[0], KNEE[1], u, z0, z1, c0, c1)
        return splash(img, T, kx, ky, sp, 50, z) if sp else img
    def face(T, u, z0, z1, c0=None, c1=None, burn=1.0, red=0.0):
        c0 = c0 or (EYES[0], EYES[1] + .05); c1 = c1 or (EYES[0], EYES[1] + .04)
        img = P('wade_cu', T, u, z0, z1, c0, c1, shake=.25); ex, ey, z = kb_pt(EYES[0], EYES[1], u, z0, z1, c0, c1)
        if burn: img = sting(img, T, ex, ey, burn, (50, 80, 255), 90 * z)
        return redwash(img, red * (.6 + .4 * math.sin(T * 6)) ** 2)
    def orbit(T, u):
        return window(dust(kb('orbit', u, 1.0, 1.35, (.5, .5), (.5, .48), rot=4 * u), T, (255, 255, 255), .3), u, T)
    def lava_bars(T, u):
        return bars(blurdim(P('lengai_cu', T, 1, 1.1, 1.1), .6), u, [('LENGAI (NATROCARBONATITE)', 520, (200, 200, 200), '~500 °C'), ('TYPICAL BASALT (KILAUEA)', 1160, (255, 120, 40), '~1,160 °C')],
                    'LAVA TEMPERATURE', 1300, H * .3)
    def temp_bars(T, u):
        return bars(blurdim(springs(T, 1, 1.15, 1.15), .6), u, [('HOT TUB (SAFETY MAX)', 40, (255, 205, 70), '40 °C'), ('NATRON SHALLOWS', 42, (255, 140, 40), 'OFTEN 40+ °C'),
                    ('HOT SPRINGS', 50, (255, 80, 60), 'UP TO ~50 °C')], 'WATER TEMPERATURE', 60, H * .26)
    S = {
     0: [(0, lambda T, u: bird(T, u, 1.0, 1.12)), (1.3, lambda T, u: bird(T + 1.3, u, 1.35, 1.45))],
     1: [(0, lambda T, u: globe_zoom(T, u)), (1.3, lambda T, u: P('lake_wide', T, u, 1.0, 1.1, (.5, .55), (.52, .52), glint=.6))],
     2: [(0, lambda T, u: P('lake_wide', T + 2, u, 1.1, 1.2, (.52, .52), (.55, .5), glint=.6)), (1.7, lambda T, u: P('lake_low', T, u, 1.0, 1.1, glint=1.0)),
         (3.4, lambda T, u: wade(T, u, 1.0, 1.1, (.5, .52), (.5, .55)))],
     3: [(0, lambda T, u: orbit(T, u)), (2.2, lambda T, u: microbes(P('macro', T, u, 1.0, 1.1), u, T))],
     4: [(0, lambda T, u: P('macro', T, u, 1.0, 1.15, glint=1.2)), (2.0, lambda T, u: ph_scale(P('macro', T, 1, 1.15, 1.15), u, T)),
         (4.6, lambda T, u: P('lake_low', T + 3, u, 1.25, 1.4, (.5, .55), (.5, .52), glint=1.0))],
     5: [(0, lambda T, u: springs(T, u, 1.0, 1.12)), (2.4, lambda T, u: temp_bars(T, u))],
     6: [(0, lambda T, u: wade(T, u, 1.15, 1.3, (.5, .55), (.5, .52), sp=1.0)), (1.6, lambda T, u: face(T, u, 1.0, 1.12)),
         (3.0, lambda T, u: face(T, u, 1.5, 1.65, burn=1.3, red=.3))],
     7: [(0, lambda T, u: wade(T, u, 1.45, 1.6, (FACE[0], FACE[1] + .05), (FACE[0], FACE[1] + .03), sp=.6)), (1.5, lambda T, u: face(T, u, 1.2, 1.35, burn=1.5, red=.5))],
     8: [(0, lambda T, u: wade(T, u, 1.3, 1.0, (FACE[0], .55), (.5, .5), sp=.3)), (2.2, lambda T, u: P('lake_wide', T, u, 1.15, 1.25, (.48, .55), (.46, .53), glint=.6))],
     9: [(0, lambda T, u: bird(T, u, 1.0, 1.08)), (1.0, lambda T, u: bird(T, u, 1.45, 1.55))],
     10: [(0, lambda T, u: polaroid(P('lake_low', T, u, 1.2, 1.2), plate('stone_bird'), u, T, -4, 'ILLUSTRATION')),
          (2.0, lambda T, u: polaroid(P('lake_low', T, 1, 1.2, 1.2), plate('shore'), u, T, 5, 'ILLUSTRATION'))],
     11: [(0, lambda T, u: P('shore', T, u, 1.0, 1.1, glint=.5)), (2.2, lambda T, u: P('shore', T, u, 1.3, 1.42, (.5, .58), (.52, .57))),
          (4.0, lambda T, u: bird(T, u, 1.15, 1.3))],
     12: [(0, lambda T, u: P('crystals', T, u, 1.0, 1.12, glint=.8)), (2.4, lambda T, u: dust(P('mummy', T, u, 1.0, 1.12), T, (120, 200, 255), .6))],
     13: [(0, lambda T, u: P('lengai', T, u, 1.0, 1.08, (.5, .5), (.5, .47))), (2.4, lambda T, u: P('lengai_cu', T, u, 1.0, 1.1)),
          (4.6, lambda T, u: lava_bars(T, u))],
     14: [(0, lambda T, u: P('flamingos', T, u, 1.0, 1.1, glint=.8)), (2.0, lambda T, u: P('nests', T, u, 1.0, 1.12, (.5, .55), (NEST[0], NEST[1]), glint=.6))],
     15: [(0, lambda T, u: P('flamingos', T, u, 1.15, 1.3, (.5, .52), (.45, .5), glint=.8)), (2.3, lambda T, u: P('flamingos', T, u, 1.0, 1.08, (.5, .55), (.5, .53), glint=.8)),
          (4.5, lambda T, u: P('flamingos', T, u, 1.6, 1.75, (.55, .5), (.58, .5), glint=.8))],
     16: [(0, lambda T, u: P('legs', T, u, 1.0, 1.1, (LEGS[0], LEGS[1]), (LEGS[0], LEGS[1] - .02), glint=1.0)), (2.5, lambda T, u: P('legs', T, u, 1.3, 1.45, (.6, .55), (.62, .55), glint=1.0))],
     17: [(0, lambda T, u: P('shore', T, u, 1.1, 1.25, (.5, .6), (.5, .58), glint=.5)), (1.8, lambda T, u: bird(T, u, 1.0, 1.08))],
    }
    return S[idx]

YEL, WH, GR = [255, 222, 40], [255, 255, 255], [200, 200, 200]
ILL = {'type': 'label', 'text': 'ILLUSTRATION', 'color': GR, 'pos': [.8, .955], 'from': .1}
OV = {
 0: [{'type': 'hook', 'text': 'THIS LAKE|MUMMIFIES ANIMALS'}, dict(ILL, instant=True)],
 1: [{'type': 'datestamp', 'text': 'LAKE NATRON · TANZANIA', 'from': .3}],
 2: [{'type': 'label', 'text': 'MOSTLY KNEE-DEEP OR LESS', 'color': YEL, 'pos': [.5, .12], 'from': 1.8}, ILL],
 3: [{'type': 'label', 'text': 'SEEN FROM SPACE (NASA)', 'color': WH, 'pos': [.5, .12], 'from': .2, 'to': 2.1},
     {'type': 'label', 'text': 'SALT-LOVING MICROBES', 'color': YEL, 'pos': [.5, .12], 'from': 2.4}, {'type': 'label', 'text': 'ILLUSTRATION, NOT TO SCALE', 'color': GR, 'pos': [.5, .955], 'from': .1}],
 4: [{'type': 'label', 'text': 'CAUSTIC WATER', 'color': YEL, 'pos': [.5, .12], 'from': .2}],
 5: [{'type': 'label', 'text': 'HOTTER THAN A HOT TUB', 'color': YEL, 'pos': [.5, .12], 'from': .3}, ILL],
 6: [{'type': 'label', 'text': 'EYES BURN FIRST', 'color': YEL, 'pos': [.5, .12], 'from': 1.6}, ILL],
 7: [{'type': 'label', 'text': 'THE LONGER YOU STAY...', 'color': WH, 'pos': [.5, .12], 'from': .2}, ILL],
 8: [{'type': 'label', 'text': 'PROBABLY NOT DEADLY', 'color': WH, 'pos': [.5, .1], 'from': .3},
     {'type': 'label', 'text': 'BUT SERIOUS BURNS', 'color': YEL, 'pos': [.5, .16], 'from': 2.0}],
 9: [{'type': 'label', 'text': 'YOU WOULDN\'T TURN TO STONE', 'color': YEL, 'pos': [.5, .12], 'from': .2}, ILL],
 10: [{'type': 'label', 'text': 'NICK BRANDT, 2013 BOOK', 'color': WH, 'pos': [.5, .1], 'from': .4}],
 11: [{'type': 'label', 'text': 'DRIED + CRUSTED IN SALT', 'color': YEL, 'pos': [.5, .12], 'from': .5},
      {'type': 'label', 'text': 'POSED BY THE PHOTOGRAPHER', 'color': WH, 'pos': [.5, .18], 'from': 4.0}, ILL],
 12: [{'type': 'label', 'text': 'NATRON = SODIUM CARBONATE', 'color': YEL, 'pos': [.5, .12], 'from': .3},
      {'type': 'label', 'text': 'USED TO MAKE MUMMIES', 'color': WH, 'pos': [.5, .18], 'from': 2.6}, ILL],
 13: [{'type': 'datestamp', 'text': 'OL DOINYO LENGAI · 2,960 M', 'from': .3},
      {'type': 'label', 'text': 'BLACK LAVA THAT TURNS WHITE', 'color': WH, 'pos': [.5, .2], 'from': 2.6, 'to': 4.5}, ILL],
 14: [{'type': 'label', 'text': 'PREDATORS CAN\'T REACH THE NESTS', 'color': YEL, 'pos': [.5, .12], 'from': 1.8}, ILL],
 15: [{'type': 'badge', 'value': '~2.5M', 'unit': 'lesser flamingos', 'pos': [.5, .14], 'from': 3.0},
      {'type': 'label', 'text': 'EAST AFRICA\'S ONLY REGULAR NESTING SITE', 'color': WH, 'pos': [.5, .22], 'from': 1.0}, ILL],
 16: [{'type': 'label', 'text': 'TOUGH, SCALY LEGS', 'color': YEL, 'pos': [.5, .12], 'from': .3},
      {'type': 'label', 'text': 'ALGAE PIGMENTS = PINK', 'color': WH, 'pos': [.5, .18], 'from': 2.6}, ILL],
 17: [{'type': 'cta'}, ILL],
}[idx]

if __name__ == '__main__':
    out = f'{ROOT}/s{idx}'; os.makedirs(out, exist_ok=True)
    SH = shots(); bounds = [s for s, _ in SH] + [D + PAD]
    only = [int(a) for a in sys.argv[2:]]
    for f in (only or range(1, NF + 1)):
        T = (f - 1) / FPS - .35
        Tc = max(T, 0); k = max(j for j in range(len(SH)) if SH[j][0] <= Tc or j == 0)
        t0, t1 = bounds[k], bounds[k + 1]; u = (Tc - t0) / max(t1 - t0, .1)
        img = SH[k][1](T - t0 + (.35 if k == 0 else 0), u)
        cv2.imwrite(f'{out}/f_{f:04d}.png', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    json.dump({'frames': NF, 'overlays': OV}, open(f'{out}/meta.json', 'w'))
    print('scene', idx, NF)
