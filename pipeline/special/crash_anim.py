"""Animate every scene of the WYR (no seatbelt or no airbag) over its Cycles plates (crash_plate.py), with 2D science graphics.
python3 crash_anim.py <scene> [frames...]  ->  crash/s<scene>/f_####.png + meta.json (overlays read by compose.py)
Facts on screen (see research/2026-12-04-wyr-no-seatbelt-or-no-airbag.md): IIHS frontal-crash death-risk cuts 50% belt alone / 34% airbag alone /
61% both; 30 mph = the speed of a ~30 ft (3-story) fall (v^2 = 2gh); airbags deploy at up to 200 mph in ~1/25 s; nearly half of crash deaths unbelted
(IIHS, 2024 data); Volvo 3-point belt 1959, design made free to all makers, credited with 1M+ lives (Volvo, History.com, MIT Lemelson)."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/crash'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'brk_anim.py')).read()
exec(_s[_s.index('ease = lambda'):_s.index('# ---------------- science graphics')])   # kb, streaks, flare, alarm, split, skia helpers, ring, xmark
GRADE = {'front': 1.05, 'wall': 1.05, 'cu_leo': 1.15, 'cu_kai': 1.15, 'side_up': .82, 'side_lurch': .85, 'side_belt': 1.15, 'buckle': 1.2}

def flash(img, k):
    return img * (1 - .6 * k) + np.float32(255) * .6 * k

def burst(img, T, x, y, k=1.0):
    """airbag burst: radial white rays + bloom from the wheel hub"""
    lay = np.zeros_like(img)
    for a, r0, s, b in ST[:70]:
        ang = a * 2 * math.pi; ph = (r0 + T * (2.2 + s)) % 1; r = 60 + ph * 700
        x0, y0 = x + math.cos(ang) * r, y + math.sin(ang) * r; x1, y1 = x + math.cos(ang) * (r + 90), y + math.sin(ang) * (r + 90)
        v = 255 * (1 - ph) * k; cv2.line(lay, (int(x0), int(y0)), (int(x1), int(y1)), (v, v, v), 3, cv2.LINE_AA)
    cv2.circle(lay, (int(x), int(y)), 160, (200 * k, 210 * k, 220 * k), -1, cv2.LINE_AA)
    return img + cv2.GaussianBlur(lay, (0, 0), 6) + cv2.GaussianBlur(lay, (0, 0), 40) * .8

def fall(T, u, bg):
    """30 mph = the impact speed of a ~30 ft drop (v^2 = 2gh: 13.4 m/s -> 9.2 m), a 3-story building drawn to scale beside it"""
    img = dim(bg, .3); surf, c = sk_begin(img); gx, gy, fh = 330, 1110, 150     # ground line, 150 px per ~10 ft story
    c.drawRect(skia.Rect.MakeLTRB(60, gy, 1020, gy + 14), P((120, 130, 150), 230))
    c.drawRect(skia.Rect.MakeLTRB(gx - 170, gy - 3 * fh, gx + 170, gy), P((40, 52, 72), 245))
    c.drawRect(skia.Rect.MakeLTRB(gx - 185, gy - 3 * fh - 24, gx + 185, gy - 3 * fh), P((60, 74, 96), 255))
    for f in range(3):
        c.drawLine(gx - 170, gy - f * fh, gx + 170, gy - f * fh, P((90, 110, 140), 200, 'stroke', 4))
        for wx in (-110, -35, 40, 115): c.drawRect(skia.Rect.MakeXYWH(gx + wx - 26, gy - (f + 1) * fh + 38, 52, 70), P((255, 196, 90), 220))
        text(c, f'{f + 1}', gx - 215, gy - f * fh - 60, 46, GREY, 255 * clamp(u * 5 - f))
    g = clamp((u - .12) / .55) ** 2; fy = gy - 3 * fh - 30 + g * (3 * fh + 10); fx = gx + 260
    c.drawLine(fx, gy - 3 * fh - 30, fx, gy, P(GOLD, 120, 'stroke', 4))
    c.drawCircle(fx, fy - 40, 28, P(WHITE)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(fx - 22, fy - 12, 44, 60), 14, 14), P(WHITE))
    if u > .67: c.drawCircle(fx, gy, 70 * clamp((u - .67) * 6), P(RED, 160, 'stroke', 10))
    text(c, '30 mph', 790, 760, 96, GOLD, 255 * clamp(u * 3)); text(c, '=', 790, 860, 70, WHITE, 255 * clamp(u * 3 - .5))
    text(c, '~30 ft fall', 790, 960, 70, WHITE, 255 * clamp(u * 3 - 1))
    return sk_end(surf)

def bars(T, u, bg, n):
    """IIHS: in frontal crashes, belt alone cuts death risk 50%, airbag alone 34%, both 61%. Bars to scale (0-100%)"""
    rows = [('Seatbelt alone', 50, GREEN), ('Airbag alone', 34, AMBER), ('Both together', 61, GOLD)][:n]
    img = dim(bg, .3); surf, c = sk_begin(img); x0, x1 = 90, 990
    text(c, 'HEAD-ON CRASH', W / 2, 450, 58, WHITE); text(c, 'risk of dying cut by…', W / 2, 520, 42, GREY)
    for k, (lab, pc, col) in enumerate(rows):
        y = 640 + k * 175; g = eout(u * 1.7 - (k - (n - 1 if n > 1 else 0)) * .0 - (.0 if k < n - 1 else 0)) if k == n - 1 else 1.0
        text(c, lab, x0, y - 22, 46, WHITE, 255, 'l')
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, y, x1 - x0, 76), 38, 38), P((30, 40, 55), 200))
        bw = max(76, (x1 - x0) * pc / 100 * g); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, y, bw, 76), 38, 38), P(col, 240))
        text(c, f'{pc * g:.0f}%', x0 + bw - 24, y + 56, 48, (20, 20, 20), 255 * clamp(g * 3 - 1), 'r')
    text(c, 'Source: IIHS', W / 2, 590, 34, GREY)
    return sk_end(surf)

def people(T, u, bg):
    """nearly half of people killed in crashes were not belted (IIHS, 2024): 10 figures, 5 turn red"""
    img = dim(bg, .3); surf, c = sk_begin(img)
    text(c, 'KILLED IN CRASHES', W / 2, 470, 58, WHITE)
    for k in range(10):
        x = 160 + (k % 5) * 190; y = 600 + (k // 5) * 240; red = k % 2 == 1 and u > .25 + .06 * k
        col = RED if red else (200, 210, 225); a = 255 * clamp(u * 6 - k * .3)
        c.drawCircle(x, y, 38, P(col, a)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 46, y + 48, 92, 120), 30, 30), P(col, a))
        if not red and a > 0: c.drawLine(x - 40, y + 60, x + 34, y + 150, P((60, 70, 90), a, 'stroke', 12))   # belt strap
    text(c, 'nearly HALF not buckled', W / 2, 1100, 60, RED, 255 * clamp((u - .7) * 4))
    return sk_end(surf)

def threepoint(T, u, bg):
    """the 3-point belt: one strap anchored at 3 points (pillar, outer hip, inner buckle) forming a V across chest + lap"""
    img = dim(bg, .28); surf, c = sk_begin(img); cx = W / 2
    seat = skia.Path(); seat.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - 190, 490, 380, 460), 60, 60)); c.drawPath(seat, P((50, 60, 78), 240))
    c.drawCircle(cx, 450, 90, P((70, 84, 106), 255))
    p1, p2, p3 = (cx - 175, 520), (cx - 170, 890), (cx + 165, 880)
    g1 = clamp(u * 2.2); g2 = clamp(u * 2.2 - .6)
    c.drawLine(p1[0], p1[1], p1[0] + (p3[0] - p1[0]) * g1, p1[1] + (p3[1] - p1[1]) * g1, P(GOLD, 255, 'stroke', 30))
    c.drawLine(p2[0], p2[1], p2[0] + (p3[0] - p2[0]) * g2, p2[1] + (p3[1] - p2[1]) * g2, P(GOLD, 255, 'stroke', 30))
    for k, (x, y) in enumerate((p1, p2, p3)):
        a = 255 * clamp(u * 4 - k * .5); c.drawCircle(x, y, 30, P(WHITE, a)); text(c, str(k + 1), x, y + 16, 44, (20, 20, 20), a)
    text(c, '3-POINT BELT', cx, 1030, 64, GOLD, 255 * clamp(u * 3 - 1))
    return sk_end(surf)

def counter(T, u, bg):
    img = dim(bg, .35); surf, c = sk_begin(img); v = int(1_000_000 * eout(u * 1.3))
    text(c, f'{v:,}+', W / 2, 820, 140, GOLD); text(c, 'lives saved (estimate)', W / 2, 920, 52, WHITE, 255 * clamp(u * 3))
    text(c, 'Volvo, History.com', W / 2, 990, 34, GREY, 255 * clamp(u * 3))
    return sk_end(surf)

# ---------------- scene table
LIGHTS = [(.27, .63), (.73, .63)]   # headlight positions in the 'front' plate (fractions); refined after the stills
def shots():
    def front(T, u, z0, z1, c0=(.5, .55), c1=(.5, .57), sh=1.0):
        img = kb('front', u, z0, z1, c0, c1, sh, T); t = ease(u); z = z0 + (z1 - z0) * t; cx = c0[0] + (c1[0] - c0[0]) * t; cy = c0[1] + (c1[1] - c0[1]) * t
        pts = [(W / 2 + (px - cx) * W * z, H / 2 + (py - cy) * H * z) for px, py in LIGHTS]
        return streaks(flare(img, pts, T, .8), T, (.5, .5), .8, 1.6)
    def wall(T, u, z0=1.0, z1=1.12, c0=(.5, .5), c1=(.5, .5), sh=.4): return kb('wall', u, z0, z1, c0, c1, sh, T)
    def cu(name, T, u, z0=1.0, z1=1.1, sh=.5, c=(.5, .45)): return kb(name, u, z0, z1, c, c, sh, T)
    def side(name, T, u, z0=1.0, z1=1.1, c0=(.5, .5), c1=(.5, .5), sh=0.3): return kb(name, u, z0, z1, c0, c1, sh, T)
    def ab(T, u, dimside=None): return split(alarm(side('side_up', T, u, 1.05, 1.12), T, .5), side('side_belt', T, u, 1.05, 1.12), dimside=dimside)
    def impact(T, u):   # the car hits the barrier: whip-zoom + white flash + hard shake
        k = math.exp(-T * 7); return flash(kb('wall', u, 1.15 + .25 * (1 - k), 1.25, (.45, .55), (.4, .55), 3.0 * k + .3, T), .8 * k)
    def lurch(T, u, z0=1.0, z1=1.18, sh=1.2):
        k = math.exp(-T * 5); img = kb('side_lurch', u, z0 + .15 * k, z1, (.55, .45), (.6, .45), sh * (1 + 2 * k), T)
        return burst(img, T, W * .72, H * .42, .9 * k + .15)
    return {
     0: [(0, lambda T, u: alarm(cu('cu_leo', T, u, 1.25, 1.5, 1.6, (.5, .42)), T, .6)),
         (1.0, lambda T, u: alarm(front(T, u, 1.05, 1.3, (.5, .55), (.5, .57), 1.5), T, .5))],
     1: [(0, lambda T, u: alarm(wall(T, u, 1.0, 1.15, (.5, .5), (.42, .52), .6), T, .4)), (1.6, lambda T, u: ab(T, u))],
     2: [(0, lambda T, u: ab(T, u)), (1.9, lambda T, u: cu('cu_kai', T, u, 1.05, 1.18, .3))],
     3: [(0, lambda T, u: side('side_up', T, u, 1.0, 1.1, sh=.6)), (1.5, lambda T, u: impact(T, u)), (2.3, lambda T, u: lurch(T, u))],
     4: [(0, lambda T, u: fall(T, u, wall(T, u, 1.0, 1.05, sh=0))), (2.6, lambda T, u: lurch(T + 1, u, 1.15, 1.3, .8))],
     5: [(0, lambda T, u: lurch(T * .5, u, 1.1, 1.35, 1.0)), (2.2, lambda T, u: alarm(cu('cu_leo', T, u, 1.1, 1.25, .8), T, .5))],
     6: [(0, lambda T, u: side('side_belt', T, u, 1.0, 1.12, (.5, .5), (.45, .5), .3)), (1.9, lambda T, u: side('buckle', T, u, 1.0, 1.15))],
     7: [(0, lambda T, u: impact(T, u)), (1.1, lambda T, u: bars(T, u, side('side_belt', T, u, 1.0, 1.05, sh=0), 1))],
     8: [(0, lambda T, u: bars(T, u, side('side_lurch', T, u, 1.0, 1.05, sh=0), 2)), (1.9, lambda T, u: bars(T, u, side('side_belt', T, u, 1.0, 1.05, sh=0), 3))],
     9: [(0, lambda T, u: side('buckle', T, u, 1.1, 1.25, (.5, .5), (.47, .52))), (1.3, lambda T, u: cu('cu_kai', T, u, 1.05, 1.15, .2))],
     10: [(0, lambda T, u: people(T, u, front(T, u, 1.0, 1.05, sh=0))), (2.4, lambda T, u: alarm(cu('cu_leo', T, u, 1.1, 1.22, .6), T, .4))],
     11: [(0, lambda T, u: threepoint(T, u, side('side_belt', T, u, 1.0, 1.04, sh=0))), (2.5, lambda T, u: side('side_belt', T, u, 1.05, 1.2, (.5, .5), (.45, .48)))],
     12: [(0, lambda T, u: counter(T, u, side('buckle', T, u, 1.0, 1.06, sh=0))), (1.8, lambda T, u: side('buckle', T, u, 1.15, 1.3, (.5, .5), (.47, .5)))],
     13: [(0, lambda T, u: side('side_belt', T, u, 1.05, 1.15)), (1.1, lambda T, u: alarm(front(T, u, 1.0, 1.15, sh=1.0), T, .4 * u)),
          (2.2, lambda T, u: alarm(cu('cu_leo', T, u * .25, 1.25, 1.5, 1.6, (.5, .42)), T, .6 * u))],   # ends on the hook frame: loop
    }[idx]

CH = {'a': 'No seatbelt', 'b': 'No airbag'}
def choice(**kw): return dict({'type': 'choice', 'a': CH['a'], 'b': CH['b'], 'instant': True}, **kw)
OV = {
 0: [{'type': 'hook', 'text': 'NO SEATBELT|OR NO AIRBAG?', 'y': .11}],
 1: [choice(instant=False, **{'from': .3})],
 2: [choice(), {'type': 'prompt', 'text': 'Comment A or B', 'pos': [.5, .3], 'from': .1}, {'type': 'countdown', 'secs': 3, 'pos': [.5, .5]}],
 3: [choice(), {'type': 'label', 'text': 'A: NO SEATBELT', 'color': [255, 120, 100], 'pos': [.5, .82], 'from': .2}],
 4: [choice(), {'type': 'badge', 'value': '30 mph', 'unit': 'like a 3-story fall', 'pos': [.5, .82], 'from': 1.2}],
 5: [choice(), {'type': 'badge', 'value': '200 mph', 'unit': 'airbag, in ~1/25 s', 'pos': [.5, .82], 'from': .5},
     {'type': 'label', 'text': 'BUILT TO WORK WITH A BELT', 'color': [255, 222, 40], 'pos': [.5, .25], 'from': 2.2}],
 6: [choice(), {'type': 'label', 'text': 'B: NO AIRBAG', 'color': [120, 200, 255], 'pos': [.5, .82], 'from': .2}],
 7: [choice()],
 8: [choice()],
 9: [choice(win='b'), {'type': 'prompt', 'text': 'Keep the belt: B', 'pos': [.5, .3], 'from': .5}],
 10: [],
 11: [{'type': 'datestamp', 'text': 'Volvo · Sweden · 1959', 'y': .2, 'from': .1}, {'type': 'label', 'text': 'DESIGN SHARED FREE', 'color': [255, 222, 40], 'pos': [.5, .82], 'from': 2.6}],
 12: [],
 13: [{'type': 'cta', 'text': 'FOLLOW FOR MORE WOULD YOU RATHERS'}],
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
