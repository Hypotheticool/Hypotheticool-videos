"""What if we threw all our trash into a volcano? Every scene animated in 2D over the Cycles plates (trash_plate.py): breathing
lava, a falling trash-bag sprite, lava-lake explosions (ballistic spatter + gas), sulfur gas, black plastic smoke, flames, rockfall,
comparison bars (oven / lava / iron / incinerator), Empire State Building icons, and the real-data globe (helpers from ys_anim.py)
with real lava-lake locations.
python3 trash_anim.py <scene> [frames...] -> trash/s<scene>/f_####.png + meta.json"""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/trash'; CFG = json.load(open(f'{ROOT}/topic.json')); TEXD = '/home/claude/b3d/assets/textures'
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
        im = im.astype(np.float32)
        if name in ('lake', 'lakelow', 'items', 'drums', 'rim'):   # lava grade: white-hot cracks -> orange/yellow, red glow bleeding into the crust
            lum = im.mean(2, keepdims=True) / 255; hot = np.clip((lum - .35) / .5, 0, 1)
            lava = np.array([20, 120, 255], np.float32) * (.55 + .45 * lum) + np.array([60, 90, 0], np.float32) * hot ** 3
            im = im * (1 - hot * .85) + lava * hot * .85 + np.array([235, 245, 255], np.float32) * hot ** 6 * .15
            bl = cv2.GaussianBlur(hot[..., 0], (0, 0), 14)[..., None]
            im = im + bl * np.array([8, 30, 120], np.float32) * .9
        PL[name] = im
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
def ash_column(img, T, vx, vy, scale=1.0, top=None, n=110, umbrella=1.0, dark=1.0, grow=1.0, wide=1.0):
    """Plinian eruption column from vent (vx, vy) up to `top` (y px), umbrella cloud spreading sideways at the top.
    grow < 1 = the column still rising (fraction of its height reached)."""
    top = H * .06 if top is None else top; Hc = (vy - top) * grow
    items = []
    for i in range(n):
        ph, jx, sz, kk, sd, side = PR[i]
        t = (ph + T * (.11 + .05 * sd)) % 1.0
        if t > grow + .02: continue
        hgt = min(t / max(grow, 1e-3), 1) * Hc
        r = (40 + 150 * t ** .8) * scale * (.7 + .6 * sz) * wide
        x = vx + (jx - .5) * r * 1.1 + 14 * math.sin(T * .9 + i)
        y = vy - hgt
        ut = clamp((t - .72) / .28) * umbrella
        if ut > 0:
            x += (1 if side > .5 else -1) * (ut ** .8) * W * .75 * (.5 + sd) * scale; y += ut * 40 * scale; r *= 1 + 1.3 * ut
        g = clamp(1 - t / .35) ** 2
        items.append((t, x, y, r, int(kk * 8), g))
    for t, x, y, r, kk, g in sorted(items, key=lambda q: -q[0]):
        shade = 1 - .35 * dark * clamp(t)
        puff(img, x, y, r, (np.array([118, 122, 130]) * shade), (np.array([24, 26, 30]) * shade), 1.0, kk, glow=g * 1.6, gcol=(30, 110, 255))
    return img
def vent_glow(img, vx, vy, T, k=1.0, w=1.0):
    img = glow(img, vx, vy, 120 * w, 1.6 * k * (1 + .15 * math.sin(T * 13)), (40, 140, 255))
    return glow(img, vx, vy + 10, 360 * w, .5 * k, (20, 80, 230))
def embers(img, T, vx, vy, n=60, a=1.0, spread=1.0):
    lay = np.zeros_like(img); P = np.random.default_rng(4).random((n, 4))
    for u_, v_, s_, p_ in P:
        t = (p_ + T * (.5 + .5 * s_)) % 1.0; ang = (u_ - .5) * 1.6 * spread; sp = 500 + 700 * v_
        x = vx + math.sin(ang) * sp * t; y = vy - math.cos(ang) * sp * t + 600 * t * t
        cv2.circle(lay, (int(x), int(y)), 2 + int(3 * s_), (60, 170, 255), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 2.0) * 2.2 * a
def lightning(img, T, x, y0, y1, t0, seed=1):
    dt = T - t0
    if dt < 0 or dt > .22: return img
    r = random.Random(seed); pts = [(x, y0)]; yy = y0
    while yy < y1: yy += r.uniform(30, 70); pts.append((pts[-1][0] + r.uniform(-45, 45), yy))
    surf, c = sk_begin(img); a = 255 * (1 - dt / .22)
    for k in range(len(pts) - 1):
        c.drawLine(*pts[k], *pts[k + 1], Pn((255, 230, 210), a * .6, 'stroke', 16, blur=10)); c.drawLine(*pts[k], *pts[k + 1], Pn((255, 255, 255), a, 'stroke', 4))
    img = sk_end(surf); return img * (1 + .25 * (1 - dt / .22))
import random
def ashfall(img, T, k=1.0, n=220, fall=110, drift=25, seed=5, size=1.0):
    lay = np.zeros_like(img); P = np.random.default_rng(seed).random((n, 4))
    for u_, v_, s_, p_ in P:
        x = (u_ * W + T * drift * (.5 + s_) + 20 * math.sin(T * 1.3 + p_ * 9)) % W; y = (v_ * H + T * fall * (.4 + s_)) % H
        v = 55 + 120 * p_; cv2.circle(lay, (int(x), int(y)), max(1, int((1 + 3 * s_ * s_) * size)), (v * .95, v, v * 1.02), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 1.2) * .9 * k
def flow_front(img, T, u, x0, x1, yfar, ynear, speed=1.0, n=60, scale=1.0):
    """ground-hugging pyroclastic flow: puffs born far away racing toward the camera, growing, glowing at the base"""
    items = []
    for i in range(n):
        ph, jx, sz, kk, sd, side = PR[i + 120]
        t = (ph + T * .22 * speed) % 1.0; d = t ** 1.6
        x = x0 + (x1 - x0) * jx; x = W / 2 + (x - W / 2) * (1 + 1.6 * d)
        y = yfar + (ynear - yfar) * d - (40 + 260 * sz) * (1 + 2.5 * d) * .4
        r = (60 + 90 * sz) * (1 + 3.5 * d) * scale
        items.append((d, x, y, r, int(kk * 8)))
    for d, x, y, r, kk in sorted(items, key=lambda q: q[0]):
        puff(img, x, y, r, (110, 115, 122), (18, 20, 24), 1.0, kk, glow=.9 + .6 * (1 - d), gcol=(25, 100, 255))
    return img
def steam_blast(img, T, vx, vy, t0=0.0, scale=1.0, n=70):
    dt = T - t0
    if dt < 0: return img
    items = []
    for i in range(n):
        ph, jx, sz, kk, sd, side = PR[i + 200]
        t = clamp(dt * (.8 + .5 * sd) - ph * .25)
        if t <= 0: continue
        ang = (jx - .5) * 1.5; sp = (300 + 650 * sz) * scale
        x = vx + math.sin(ang) * sp * eout(t); y = vy - math.cos(ang) * sp * eout(t) * 1.4 + 120 * t * t
        r = (40 + 110 * t) * scale * (.6 + .8 * sz)
        items.append((t, x, y, r, int(kk * 8)))
    for t, x, y, r, kk in sorted(items, key=lambda q: -q[0]):
        puff(img, x, y, r, (250, 250, 248), (150, 150, 155), clamp(1.4 - t * .7), kk)
    lay = np.zeros_like(img)   # rock fragments thrown out ballistically
    for i in range(30):
        ph, jx, sz, kk, sd, side = PR[i + 300]; t = clamp(dt * 1.1 - ph * .2)
        if t <= 0: continue
        ang = (jx - .5) * 1.8; sp = (250 + 600 * sz) * scale
        x = vx + math.sin(ang) * sp * t * 1.3; y = vy - math.cos(ang) * sp * t * 2.0 + 900 * t * t * scale
        cv2.circle(lay, (int(x), int(y)), 3 + int(5 * sd), (30, 32, 36), -1, cv2.LINE_AA)
    al = (lay.sum(2, keepdims=True) > 0).astype(np.float32); return img * (1 - al) + lay
LAVA_TX = {}
def lava_tongue(img, T, u, x0, y0, x1, y1, adv):
    """slow lava flow: dark crust broken by glowing cracks, a lobed glowing front creeping toward the camera"""
    if 'c' not in LAVA_TX:
        f = fbm(512, 77, 6, 8); rid = 1 - np.abs(f - .5) * 2; LAVA_TX['c'] = cv2.resize(rid, (W, H)); LAVA_TX['n'] = cv2.resize(fbm(256, 78), (W, H))
    rid, nz = LAVA_TX['c'], LAVA_TX['n']
    yfront = y0 + (y1 - y0) * adv + 40 * np.sin(XX / 65 + 1.3) + 25 * np.sin(XX / 23)
    t = np.clip((YY - y0) / max(y1 - y0, 1), 0, 1); halfw = (x1 - x0) / 2 * (.55 + .7 * t)
    cx_ = (x0 + x1) / 2 + 40 * np.sin(YY / 120)
    m = ((np.abs(XX - cx_) < halfw * (.9 + .25 * nz)) & (YY < yfront) & (YY > y0 - 40)).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 5)[..., None]
    crack = np.clip((rid - .8) * 6, 0, 1) * (.6 + .4 * math.sin(T * 2.5))
    edge = np.clip(1 - (yfront - YY) / 45, 0, 1) * (YY < yfront)
    hot = np.clip(crack + edge, 0, 1)[..., None]
    crust = np.array([30, 33, 40], np.float32) * (.6 + .9 * nz[..., None])
    col = crust * (1 - hot) + hot * np.array([30, 140, 255], np.float32) * 1.5
    out = img * (1 - m) + col * m
    return glow(out, (x0 + x1) / 2, float(np.mean(yfront)), 300, .35, (30, 110, 255))
# ================================================================== trash + volcano effects
LF = {}
def lava_fields():
    if not LF:
        LF['a'] = cv2.resize(fbm(256, 301, 5, 4), (W + 400, H + 400)); LF['b'] = cv2.resize(fbm(256, 302, 5, 6), (W + 400, H + 400))
    return LF['a'], LF['b']
def lava_live(img, T, k=1.0):
    """the lava breathes: hot (orange) pixels brighten and dim in slowly drifting patches, cracks shimmer"""
    a, b = lava_fields(); ox = int(200 + 120 * math.sin(T * .23)); oy = int(200 + T * 26) % 400
    n = a[oy:oy + H, ox:ox + W] * .6 + b[(400 - oy) % 400:(400 - oy) % 400 + H, 200:200 + W] * .4
    if n.shape != (H, W): n = cv2.resize(n, (W, H))
    hot = np.clip((img[..., 2] - img[..., 0] - 60) / 120, 0, 1)
    m = (1 + k * (.55 * (n - .5) * 2 + .12 * math.sin(T * 9.0)))
    return img * (1 + hot[..., None] * (m[..., None] - 1))
def bag_fall(img, T, x, y0, y1, t_hit, w0=380, w1=120, t_start=-1.0, spin=40, a=1.0):
    """the tied trash bag dropping toward the lava (accelerating, shrinking with distance, tumbling); gone at t_hit"""
    if T >= t_hit: return img
    u = clamp((T - t_start) / (t_hit - t_start)); y = y0 + (y1 - y0) * u * u; w = w0 + (w1 - w0) * u ** 1.3
    img = glow(img, x, y + w * .35, w * .9, .25 * u, (30, 110, 255))
    return paste(img, sprite('bag'), x, y, w, ang=spin * u + 8 * math.sin(T * 3), a=a, dark=-.35 * u)
SPL = np.random.default_rng(31).random((160, 6))
def lava_splash(img, T, x, y, t0, scale=1.0, n=110, gas=True, fountain=False, hmax=None):
    """explosion out of a lava lake: incandescent spatter on ballistic arcs + a flash + dark gas billowing up"""
    dt = T - t0
    if dt < 0: return img
    img = glow(img, x, y, 260 * scale, 2.2 * math.exp(-dt * 3) + .35, (40, 150, 255))
    if gas:
        items = []
        for i in range(36):
            ph, jx, sz, kk, sd, side = PR[i + 40]; t = clamp(dt * (.45 + .3 * sd) - ph * .15)
            if t <= 0: continue
            items.append((t, x + (jx - .5) * 420 * scale * (.3 + t), y - (80 + 700 * sz) * eout(t) * scale, (60 + 160 * t) * scale * (.6 + .8 * sz), int(kk * 8)))
        for t, px, py, r, kk in sorted(items, key=lambda q: -q[0]):
            puff(img, px, py, r, (95, 100, 108), (20, 22, 26), clamp(1.3 - t), kk, glow=1.4 * (1 - t), gcol=(30, 120, 255))
    lay = np.zeros_like(img); g = 1500 * scale
    for i in range(n):
        u_, v_, s_, p_, q_, w_ = SPL[i % len(SPL)]; tt = dt - p_ * .25
        if tt <= 0: continue
        ang = (u_ - .5) * (1.0 if fountain else 2.4); sp = (500 + 1100 * v_) * scale * (1.35 if fountain else 1.0)
        px = x + math.sin(ang) * sp * tt; py = y - math.cos(ang) * sp * tt + .5 * g * tt * tt
        if py > y + 60 * scale and tt > .3: continue
        rr = max(3, int((6 + 12 * s_) * scale)); cool = clamp(tt / 2.2)
        col = (40 * (1 - cool) + 20 * cool, 170 * (1 - cool) + 40 * cool, 255 * (1 - cool) + 70 * cool)
        cv2.circle(lay, (int(px), int(py)), rr, col, -1, cv2.LINE_AA)
        px2 = x + math.sin(ang) * sp * (tt - .03); py2 = y - math.cos(ang) * sp * (tt - .03) + .5 * g * (tt - .03) ** 2
        cv2.line(lay, (int(px2), int(py2)), (int(px), int(py)), col, max(1, rr - 1), cv2.LINE_AA)
    return img + lay * 1.2 + cv2.GaussianBlur(lay, (0, 0), 9) * 1.6
def gas_drift(img, T, a=1.0, y0=.25, y1=.9, n=26, col=(170, 195, 205), dark=(70, 85, 95), speed=1.0, seed=60):
    """sulfurous gas drifting across the crater (pale yellow-grey puffs)"""
    for i in range(n):
        ph, jx, sz, kk, sd, side = PR[(i + seed) % 400]
        t = (ph + T * .05 * speed * (.6 + sd)) % 1.0
        px = -300 + t * (W + 600); py = (y0 + (y1 - y0) * jx) * H - 80 * t; r = (160 + 260 * sz)
        puff(img, px, py, r, col, dark, a * .55 * math.sin(math.pi * t), int(kk * 8))
    return img
def black_smoke(img, T, x, y, a=1.0, n=30, scale=1.0, seed=0):
    items = []
    for i in range(n):
        ph, jx, sz, kk, sd, side = PR[(i + 120 + seed) % 400]; t = (ph + T * (.16 + .08 * sd)) % 1.0
        items.append((t, x + (jx - .5) * 120 * scale + 160 * t * t * scale * (side - .3), y - t * 1100 * scale, (40 + 220 * t) * scale * (.6 + .7 * sz), int(kk * 8)))
    for t, px, py, r, kk in sorted(items, key=lambda q: -q[0]):
        puff(img, px, py, r, (55, 55, 60), (8, 8, 10), a * clamp(1.2 - t) * clamp(t * 8), kk, glow=1.2 * clamp(1 - t * 3), gcol=(30, 120, 255))
    return img
def flames(img, T, x, y, w=160, a=1.0, n=26, seed=0):
    lay = np.zeros_like(img)
    for i in range(n):
        ph, jx, sz, kk, sd, side = PR[(i + 220 + seed) % 400]; t = (ph + T * (1.4 + sd)) % 1.0
        px = x + (jx - .5) * w * (1 - t * .6) + 10 * math.sin(T * 9 + i); py = y - t * w * 1.6; r = int((w * .22) * (1 - t) * (.6 + .6 * sz)) + 2
        cv2.circle(lay, (int(px), int(py)), r, (30 + 60 * t, 150 + 60 * (1 - t), 255), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 7) * 1.4 * a
def lava_fountain(img, T, x, y, hpx, a=1.0, n=320, w=130):
    """continuous lava fountain reaching about hpx pixels above (x, y)"""
    lay = np.zeros_like(img); g = 1800.0
    for i in range(n):
        u_, v_, s_, p_, q_, w_ = SPL[i % len(SPL)]
        v0 = math.sqrt(2 * g * hpx * (.55 + .45 * v_ ** .5)); per = 2 * v0 / g; tt = (T + p_ * per) % per
        vx = (u_ - .5) * w * 2.2; px = x + (q_ - .5) * w * .5 + vx * tt; py = y - v0 * tt + .5 * g * tt * tt
        rr = 4 + int(10 * s_); cool = clamp(tt / per)
        col = (40 * (1 - cool) + 25 * cool, 175 * (1 - cool) + 70 * cool, 255)
        cv2.circle(lay, (int(px), int(py)), rr, col, -1, cv2.LINE_AA)
    img = glow(img, x, y, 220, 1.4 * a, (40, 150, 255))
    return img + (lay * 1.1 + cv2.GaussianBlur(lay, (0, 0), 10) * 1.5) * a
def rockfall(img, T, x, y0, y1, t0, n=7, scale=1.0):
    """chunks of crater wall breaking off and dropping toward the lake"""
    dt = T - t0
    if dt < 0: return img
    surf, c = sk_begin(img)
    for i in range(n):
        u_, v_, s_, p_, q_, w_ = SPL[i + 20]; tt = dt - p_ * .35
        if tt <= 0: continue
        py = y0 + .5 * 1300 * tt * tt * scale
        if py > y1: continue
        px = x + (u_ - .5) * 260 * scale + 40 * tt; r = (18 + 30 * s_) * scale
        pth = skia.Path(); ang0 = tt * 6 * (1 if i % 2 else -1)
        for k in range(7):
            aa = ang0 + k / 7 * 2 * math.pi; rr = r * (.7 + .4 * SPL[(i * 7 + k) % 160][4])
            (pth.moveTo if k == 0 else pth.lineTo)(px + math.cos(aa) * rr, py + math.sin(aa) * rr)
        pth.close(); c.drawPath(pth, Pn((28, 26, 26))); c.drawPath(pth, Pn((80, 120, 200), 120, 'stroke', 3))
    return sk_end(surf)
def esb_icon(c, x, y, h, col, a):
    """Empire State Building silhouette (setback tower + mast), base at (x, y), height h px"""
    s = h / 100.0
    for (w, y0, y1) in ((26, 0, 22), (20, 22, 62), (14, 62, 78), (9, 78, 86), (5, 86, 92), (1.4, 92, 100)):
        c.drawRect(skia.Rect.MakeLTRB(x - w * s / 2, y - y1 * s, x + w * s / 2, y - y0 * s), Pn(col, a))
def esb_grid(img, u, T, big=False):
    surf, c = sk_begin(blurdim(img, .8)); a = 255 * eout(u * 4)
    if big:
        h = 900 * eout(u * 2); esb_icon(c, W / 2, H * .82, h, (215, 225, 235), a)
        for k in range(0, 102, 6):   # floor lines glinting
            pass
        text(c, '1 EMPIRE STATE BUILDING', W / 2, H * .9, 50, WHITE, a)
        text(c, '≈ 365,000 TONS', W / 2, H * .955, 44, GREY, a)
    else:
        cols, rows = 15, 10; n = int(cols * rows * clamp(u * 1.6 + .05))
        for k in range(n):
            i, j = k % cols, k // cols; x = 90 + i * (W - 180) / (cols - 1); y = H * .3 + j * 96
            esb_icon(c, x, y + 80, 80, (215, 225, 235) if k % 11 else GOLD, a)
        text(c, '× 6,000+', W / 2, H * .3 - 40, 110, GOLD, a)
        text(c, 'EACH ICON = 40 BUILDINGS', W / 2, H * .3 + 10 * 96 + 70, 40, GREY, a)
    return sk_end(surf)
def thermo(img, u, rows, title='HOW HOT?'):
    return bars(blurdim(img, .7), u, rows, title=title, maxv=3000, y0=H * .2)
OVEN = ('Your oven (max)', 500, (120, 200, 255), '~500°F')
LAVA = ('Lava', 2100, (40, 140, 255), '2,000°F+')
IRON = ('Iron melts', 2800, (200, 200, 210), '~2,800°F')
INC = ('Incinerator', 2000, (60, 200, 255), '1,800–2,200°F')
LAKES = [('ERTA ALE', 13.60, 40.67), ('NYIRAGONGO', -1.52, 29.25), ('KILAUEA', 19.41, -155.29), ('MASAYA', 11.98, -86.16),
         ('VILLARRICA', -39.42, -71.93), ('EREBUS', -77.53, 167.15)]
def lake_globe(T, u, lon0, lat0, names, R=440, spin=0.0):
    g = G(R=R, lon0=lon0 - spin * u, lat0=lat0); img, gg = earth(T, g, spin=False, night=.6)
    for k, (nm, la, lo) in enumerate(LAKES):
        if nm not in names: continue
        x, y, vis = gpt(la, lo, gg)
        if vis: img = marker(img, x, y, T + k * .3, clamp(u * 3 - k * .25), (60, 140, 255), nm)
    return img
def trefoil(img, x, y, r, a, T):
    surf, c = sk_begin(img); A = 255 * a
    c.drawCircle(x, y, r * 1.25, Pn((250, 205, 20), A * .95)); c.drawCircle(x, y, r * 1.25, Pn((0, 0, 0), A, 'stroke', r * .08))
    for k in range(3):
        a0 = -90 + k * 120 - 30
        pth = skia.Path(); pth.addArc(skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), a0, 60); pth.lineTo(x, y); pth.close()
        c.drawPath(pth, Pn((0, 0, 0), A))
    c.drawCircle(x, y, r * .26, Pn((250, 205, 20), A)); c.drawCircle(x, y, r * .18, Pn((0, 0, 0), A))
    return sk_end(surf)
def radiation(img, T, x, y, a=1.0, n=40):
    lay = np.zeros_like(img)
    for i in range(n):
        ph, jx, sz, kk, sd, side = PR[(i + 300) % 400]; t = (ph + T * .6) % 1.0; ang = jx * 6.283
        px = x + math.cos(ang) * (60 + 520 * t); py = y + math.sin(ang) * (60 + 520 * t) * .8
        cv2.circle(lay, (int(px), int(py)), 3 + int(4 * sz), (120, 255, 160), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 3) * 1.6 * a * (1 - 0 * T)
def building(img, x, ybase, h, a=1.0, stories=25):
    surf, c = sk_begin(img); w = h * .32; A = 255 * a
    c.drawRect(skia.Rect.MakeLTRB(x - w / 2, ybase - h, x + w / 2, ybase), Pn((40, 44, 52), A))
    for s in range(stories):
        yy = ybase - h + (s + .3) * h / stories
        for k in range(4):
            xx = x - w / 2 + (k + .25) * w / 4; c.drawRect(skia.Rect.MakeXYWH(xx, yy, w / 4 * .5, h / stories * .45), Pn((140, 210, 255) if (s * 3 + k) % 5 else (60, 90, 120), A))
    c.drawRect(skia.Rect.MakeLTRB(x - w / 2, ybase - h, x + w / 2, ybase), Pn((200, 220, 240), A, 'stroke', 4))
    return sk_end(surf)
def measure(img, x, y0, y1, lab, a=1.0, col=GOLD):
    surf, c = sk_begin(img); A = 255 * a
    c.drawLine(x, y0, x, y1, Pn(col, A, 'stroke', 6))
    for yy in (y0, y1): c.drawLine(x - 26, yy, x + 26, yy, Pn(col, A, 'stroke', 6))
    text(c, lab, x, (y0 + y1) / 2, 64, col, A)
    return sk_end(surf)
def ash_band(img, gg, f, T):
    """a grey haze band spreading east around the globe at the eruption's latitude (illustration)"""
    lay = np.zeros((H, W), np.float32)
    for d in np.linspace(0, 360 * f, 90):
        for dl in (-6, 0, 6):
            x, y, vis = gpt(13.6 + dl + 6 * math.sin(math.radians(d * 2)), 40.67 + d, gg)
            if vis: cv2.circle(lay, (int(x), int(y)), 34, 1.0, -1, cv2.LINE_AA)
    disk = np.zeros((H, W), np.float32); cv2.circle(disk, (int(gg['cx']), int(gg['cy'])), int(gg['R']), 1.0, -1, cv2.LINE_AA)
    lay = (cv2.GaussianBlur(lay, (0, 0), 18) * disk)[..., None] * .7
    return img * (1 - lay) + lay * np.array([150, 150, 155], np.float32)

# ================================================================== shots per scene (start time s, fn(T, u))
def shots():
    LK = fx('lake', 'c', (.5, .62)); LL = fx('lakelow', 'imp', (.5, .7)); PIT = fx('rim', 'pit', (.5, .5)); PER = fx('rim', 'person', (.4, .6))
    def lake(T, u, z0, z1, c0=(.5, .55), c1=(.5, .55), shake=0.0):
        return lava_live(kb('lake', u, z0, z1, c0, c1, shake=shake, T=T), T)
    def low(T, u, z0, z1, c0=(.5, .6), c1=(.5, .6), shake=0.0):
        return lava_live(kb('lakelow', u, z0, z1, c0, c1, shake=shake, T=T), T)
    def rim(T, u, z0, z1, c0=(.5, .5), c1=(.5, .5), g=1.0):
        return gas_drift(lava_live(kb('rim', u, z0, z1, c0, c1), T, .6), T, .3 * g, col=(120, 140, 150), dark=(30, 38, 45))
    def dump(T, u, z0, z1, c0=(.5, .5), c1=(.5, .5)):
        return dust(grade_gold(kb('dump', u, z0, z1, c0, c1), .5), T, (150, 200, 255), .6)
    def items(T, u, z0, z1, c0=(.5, .5), c1=(.5, .5)):
        return lava_live(kb('items', u, z0, z1, c0, c1), T)
    def incin(T, u, z0, z1, c0=(.5, .5), c1=(.5, .5)):
        im = lava_live(kb('incin', u, z0, z1, c0, c1), T, 1.4); return embers(im, T, W * .5, H * .7, 40, .6, 1.4)
    def drums(T, u, z0, z1, c0=(.5, .5), c1=(.5, .5)):
        return lava_live(kb('drums', u, z0, z1, c0, c1), T, .7)
    lx, ly = LK[0] * W, LK[1] * H
    S = {
     0: [(0, lambda T, u: lava_splash(bag_fall(lake(T, u, 1.15, 1.3, (.5, .58), (.5, .6), shake=.8 * clamp((T - .55) * 3)), T, lx, H * .12, ly, .55, 460, 200, -.6),
                                      T, lx, ly, .55, 1.3)),
         (1.45, lambda T, u: lava_splash(low(T, u, 1.1, 1.25, shake=.7), T, LL[0] * W, LL[1] * H, -.9, 1.6))],
     1: [(0, lambda T, u: dump(T, u, 1.05, 1.2, (.5, .55), (.5, .45))),
         (1.6, lambda T, u: bag_fall(bag_fall(rim(T, u, 1.0, 1.15, (.5, .5), (PIT[0], PIT[1])), T, PIT[0] * W - 80, H * .05, PIT[1] * H, 1.6, 120, 40, 0),
                                     T, PIT[0] * W + 90, H * .0, PIT[1] * H, 2.0, 140, 40, .3))],
     2: [(0, lambda T, u: dump(T, u, 1.0, 1.1, (.5, .6), (.5, .5))), (1.8, lambda T, u: dump(T, u, 1.35, 1.5, (.45, .45), (.55, .42)))],
     3: [(0, lambda T, u: esb_grid(dump(T, 1, 1.5, 1.5, (.55, .42), (.55, .42)), u, T, big=True)),
         (1.7, lambda T, u: esb_grid(dump(T, 1, 1.5, 1.5, (.55, .42), (.55, .42)), u, T))],
     4: [(0, lambda T, u: lake(T, u, 1.0, 1.12)), (2.2, lambda T, u: low(T, u, 1.15, 1.3, (.5, .62), (.5, .66)))],
     5: [(0, lambda T, u: thermo(lake(T, 1, 1.2, 1.2), u, [OVEN, LAVA])), (1.8, lambda T, u: thermo(low(T, 1, 1.3, 1.3), 1, [OVEN, LAVA]))],
     6: [(0, lambda T, u: flames(bag_fall(low(T, u, 1.1, 1.2), T, LL[0] * W, LL[1] * H - 260, LL[1] * H - 40, .7, 260, 220, -.6), T, LL[0] * W, LL[1] * H, 220 * clamp((T - .6) * 3), clamp((T - .6) * 3))),
         (1.4, lambda T, u: black_smoke(flames(low(T, u, 1.3, 1.45, (.5, .66), (.5, .64)), T, W * .5, H * .7, 260), T, W * .5, H * .66, .9))],
     7: [(0, lambda T, u: items(T, u, 1.0, 1.15, (.5, .5), (.42, .5))), (1.3, lambda T, u: items(T, u, 1.6, 1.8, (.55, .62), (.6, .6)))],
     8: [(0, lambda T, u: thermo(items(T, 1, 1.2, 1.2), u, [OVEN, LAVA, IRON])), (1.8, lambda T, u: items(T, u, 1.7, 1.9, (.4, .66), (.45, .66)))],
     9: [(0, lambda T, u: black_smoke(items(T, u, 1.05, 1.15), T, W * .6, H * .62, 1.0, scale=1.1)),
         (1.7, lambda T, u: black_smoke(black_smoke(items(T, u, 1.3, 1.4, (.5, .4), (.5, .35)), T, W * .45, H * .7, 1.0, scale=1.3), T, W * .7, H * .75, .9, scale=1.2, seed=9))],
     10: [(0, lambda T, u: lake_globe(T, u, 30, 12, (), 420, 20))],
     11: [(0, lambda T, u: lake_globe(T, u, 30, 8, ('ERTA ALE', 'NYIRAGONGO'), 450, 6)),
          (2.6, lambda T, u: lake_globe(T, u, -115, 5, ('KILAUEA', 'MASAYA', 'VILLARRICA'), 450, 8))],
     12: [(0, lambda T, u: rim(T, u, 1.0, 1.1, (.5, .5), (.48, .5), 1.4)), (2.1, lambda T, u: rim(T, u, 1.7, 1.9, PER, (PER[0] + .03, PER[1]), 1.8))],
     13: [(0, lambda T, u: rockfall(lake(T, u, 1.25, 1.45, (.5, .5), (.5, .55), shake=.35), T, lx - 150, H * .2, ly, .2, 5))],
     14: [(0, lambda T, u: rim(T, u, 1.05, 1.2, (.45, .5), (.52, .48))),
          (2.4, lambda T, u: paste(blurdim(lake(T, u, 1.3, 1.3), .75), sprite('bag'), W / 2, H * .45, 560 + 60 * u, ang=6 * math.sin(T * 1.5), dark=-.2)),
          (4.9, lambda T, u: bag_fall(lake(T, u, 1.15, 1.25, (.5, .55), (.5, .6)), T, lx, H * .1, ly, 2.4, 420, 150, 0))],
     15: [(0, lambda T, u: lava_splash(lake(T, u, 1.25, 1.35, (.5, .6), (.5, .6), shake=1.0), T, lx, ly, 0, 1.4)),
          (1.5, lambda T, u: lava_splash(low(T, u, 1.15, 1.3, shake=.8), T, LL[0] * W, LL[1] * H, -.5, 1.7))],
     16: [(0, lambda T, u: rockfall(low(T, u, 1.05, 1.15, (.5, .5), (.5, .55)), T, W * .5, H * .12, LL[1] * H, .1, 8, 1.2)),
          (2.7, lambda T, u: lava_fountain(lava_splash(low(T, u, 1.0, 1.05), T, W * .5, LL[1] * H, 0, 1.2, 60, True), T, W * .5, LL[1] * H, (LL[1] - .16) * H * clamp(T * 1.5), clamp(T * 3)))],
     17: [(0, lambda T, u: measure(building(lava_fountain(low(T, 1, 1.0, 1.0), T + 2, W * .4, LL[1] * H, (LL[1] - .16) * H), W * .78, LL[1] * H, (LL[1] * H - H * .16) * eout(u * 2.5), eout(u * 3)),
                                   W * .54, H * .16, LL[1] * H, '280 FT', eout(u * 3 - .3)))],
     18: [(0, lambda T, u: trefoil(radiation(drums(T, u, 1.0, 1.12, (.5, .55), (.5, .6)), T, W * .5, H * .55, .8), W * .5, H * .22, 110, eout(u * 3), T)),
          (2.1, lambda T, u: radiation(drums(T, u, 1.5, 1.65, (.5, .62), (.5, .64)), T, W * .5, H * .6, 1.0))],
     19: [(0, lambda T, u: ash_column(rim(T, u, 1.0, 1.05, (.5, .55), (.5, .5), .5), T, PIT[0] * W, PIT[1] * H, .9, H * .02, 90, 1.0, 1.0, clamp(.3 + u * 1.2), 1.6)),
          (1.8, lambda T, u: (lambda g: ash_band(earth(T, g, spin=False, night=.5)[0], g, eout(u), T))(G(R=440, lon0=60 + 20 * u, lat0=15)))],
     20: [(0, lambda T, u: incin(T, u, 1.0, 1.12)), (2.1, lambda T, u: incin(T, u, 1.3, 1.45, (.5, .6), (.5, .58)))],
     21: [(0, lambda T, u: thermo(incin(T, 1, 1.2, 1.2), u, [INC, LAVA], 'ABOUT AS HOT')), (2.4, lambda T, u: incin(T, u, 1.15, 1.3, (.45, .55), (.55, .55)))],
     22: [(0, lambda T, u: rim(T, u, 1.15, 1.0, (PIT[0], PIT[1]), (.5, .5))),
          (2.4, lambda T, u: bag_fall(lake(T, u, 1.1, 1.15, (.5, .56), (.5, .58)), T, lx, H * .02, ly, 4.0, 520, 460, -1.0))],
    }
    return S[idx]

YEL, WH, GR = [255, 222, 40], [255, 255, 255], [200, 200, 200]
ILL = {'type': 'label', 'text': 'ILLUSTRATION', 'color': GR, 'pos': [.8, .955], 'from': .1}
OV = {
 0: [{'type': 'hook', 'text': 'THIS TRASH BAG|MADE A VOLCANO|EXPLODE'}, dict(ILL, instant=True)],
 1: [{'type': 'label', 'text': 'ALL OF IT?', 'color': YEL, 'pos': [.5, .14], 'from': 1.8}],
 2: [{'type': 'badge', 'value': '~2 BILLION', 'unit': 'tons of trash a year', 'pos': [.5, .16], 'from': .6},
     {'type': 'label', 'text': 'WORLD BANK · UNEP', 'color': GR, 'pos': [.5, .955], 'from': .6}],
 3: [],
 4: [{'type': 'badge', 'value': '2,000°F+', 'unit': 'lava', 'pos': [.5, .15], 'from': 1.0}, ILL],
 5: [],
 6: [{'type': 'label', 'text': 'FOOD · PAPER · PLASTIC', 'color': YEL, 'pos': [.5, .14], 'from': .3}, {'type': 'label', 'text': 'BURN', 'color': WH, 'pos': [.5, .2], 'from': .8}, ILL],
 7: [{'type': 'label', 'text': 'STEEL + IRON', 'color': YEL, 'pos': [.5, .12], 'from': .2}, {'type': 'label', 'text': "DON'T MELT", 'color': WH, 'pos': [.5, .18], 'from': .6}, ILL],
 8: [],
 9: [{'type': 'label', 'text': 'TOXIC GASES', 'color': YEL, 'pos': [.5, .14], 'from': .5}, ILL],
 10: [{'type': 'label', 'text': 'OPEN LAVA IS RARE', 'color': YEL, 'pos': [.5, .14], 'from': .2}],
 11: [{'type': 'badge', 'value': '~8', 'unit': 'lava lakes on Earth', 'pos': [.5, .13], 'from': .6},
      {'type': 'label', 'text': 'SOME OF THEM SHOWN', 'color': GR, 'pos': [.5, .955], 'from': .6}],
 12: [{'type': 'label', 'text': 'CHOKING SULFUR GAS', 'color': YEL, 'pos': [.5, .12], 'from': .6}, ILL],
 13: [ILL],
 14: [{'type': 'datestamp', 'text': 'ERTA ALE · ETHIOPIA · 2002', 'from': .2},
      {'type': 'badge', 'value': '66 lb', 'unit': 'bag of food waste', 'pos': [.5, .2], 'from': 2.7}, ILL],
 15: [{'type': 'label', 'text': 'THE LAKE EXPLODED', 'color': YEL, 'pos': [.5, .12], 'from': .2}, ILL],
 16: [{'type': 'datestamp', 'text': 'KILAUEA · HAWAII', 'from': .2}, ILL],
 17: [{'type': 'label', 'text': '≈ A 25-STORY BUILDING', 'color': YEL, 'pos': [.5, .1], 'from': .4}, {'type': 'label', 'text': 'NOT TO SCALE WITH CRATER', 'color': GR, 'pos': [.5, .955], 'from': .1}],
 18: [{'type': 'label', 'text': 'HEAT CAN\'T DESTROY', 'color': WH, 'pos': [.5, .34], 'from': 1.2}, {'type': 'label', 'text': 'RADIOACTIVITY', 'color': YEL, 'pos': [.5, .4], 'from': 1.6}, ILL],
 19: [{'type': 'label', 'text': 'MILES UP · AROUND THE WORLD', 'color': YEL, 'pos': [.5, .12], 'from': .4}, ILL],
 20: [{'type': 'label', 'text': 'FAKE VOLCANOES:', 'color': WH, 'pos': [.5, .12], 'from': .9}, {'type': 'label', 'text': 'INCINERATORS', 'color': YEL, 'pos': [.5, .18], 'from': 1.5}, ILL],
 21: [{'type': 'label', 'text': 'CLOSED FURNACE', 'color': YEL, 'pos': [.5, .14], 'from': 2.6}],
 22: [{'type': 'cta'}, ILL],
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
