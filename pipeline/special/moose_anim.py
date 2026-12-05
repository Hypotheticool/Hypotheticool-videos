"""Animate every scene of the WYR "charged by a moose or a grizzly?" over its Cycles plates (moose_plate.py; grizzly plates from
bear_plate.py, copied in as g_*.png), with 2D camera moves, footfall jolts, kicked-up dirt, speed lines, the spray cloud and the fact cards.
python3 moose_anim.py <scene> [frames...] -> moose/s<scene>/f_####.png + meta.json (overlays read by compose.py)
Facts on screen (research/2026-12-06-wyr-moose-or-grizzly.md): moose up to 1,600 lb, 3-4x a grizzly (NPS Alaska); ears back + neck hair raised =
likely to charge (ADF&G, NPS); kicks with front hooves (ADF&G); in Alaska moose injure more people than bears each year (ADF&G, NPS);
grizzly 35-40 mph (NPS Yellowstone); don't run from a bear: it can trigger an attack (NPS); grizzly attack: play dead (NPS); OK to run from a
moose, it won't chase far, you can run around a tree faster than a moose (ADF&G, NPS)."""
import sys, math, json, os
sys.path.insert(0, '/home/claude/pro')
import numpy as np, cv2, skia
import engine as E
ROOT = '/home/claude/b3d/moose'; CFG = json.load(open(f'{ROOT}/topic.json'))
FPS = 24; PAD = .75; idx = int(sys.argv[1]); D = CFG['durs'][idx]; NF = int(math.ceil((D + PAD) * FPS))
W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(HERE, 'bear_anim.py')).read()
exec(_s[_s.index('ease = lambda'):_s.index('# ---------------- shots')])   # plates (graded), kb, shot, motes, kicked, speed, footfall, whip, spray_cloud, text, panel...

def mcharge(T, u, z0=1.05, z1=1.3, c0=(.5, .52), c1=(.5, .5)):   # HOOK: the moose coming at us, footfall jolts, dirt flying
    img, M = shot('hook', T, u, z0, z1, c0, c1, 0, 1.0)
    img = shiftv(img, footfall(T, 14, 2.2)); return kicked(img, T, .5, .8, 1.2)
def gcharge(T, u, z0=1.05, z1=1.3):
    img, M = shot('g_hook', T, u, z0, z1, (.5, .52), (.5, .5), 0, 1.0)
    img = shiftv(img, footfall(T, 14)); return kicked(img, T, .5, .78, 1.2)
def ggallop(T, u, z0=1.0, z1=1.08, c0=(.5, .5), c1=(.5, .5)):
    img, M = shot('g_gallop', T, u, z0, z1, c0, c1, 3, .5)
    img = cv2.warpAffine(img, np.float32([[1, 0, -60 * math.sin(T * 2)], [0, 1, footfall(T, 8, 2.8)]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    return speed(kicked(img, T, .45, .66, .9), T, .9)
def mrun(T, u, z0=1.0, z1=1.12, c0=(.5, .5), c1=(.5, .5)):
    img, M = shot('m_run', T, u, z0, z1, c0, c1, 4); return kicked(shiftv(img, footfall(T, 6, 3.0)), T, .55, .74, .7)
def grun(T, u, z0=1.0, z1=1.12, c0=(.5, .5), c1=(.5, .5)):
    img, M = shot('g_run', T, u, z0, z1, c0, c1, 4); return kicked(shiftv(img, footfall(T, 6, 3.2)), T, .55, .72, .7)
def S(nm, T, u, z0=1.0, z1=1.1, c0=(.5, .5), c1=(.5, .5), sh=0.0, mk=.8): return shot(nm, T, u, z0, z1, c0, c1, sh, mk)[0]

def split(T, u, dim_b=0.0, dim_a=0.0):
    """moose (A, left) | grizzly (B, right), both charging, with a slanted gold divider"""
    a = mcharge(T, u, .95, 1.05); b = gcharge(T + .3, u, .95, 1.05)
    xs = np.arange(W, dtype=np.float32)[None, :]; ys = np.arange(H, dtype=np.float32)[:, None]
    edge = W / 2 + (ys - H / 2) * -.12; m = np.clip((xs - edge) / 3 + .5, 0, 1)[..., None]
    sa = np.roll(a, -int(W * .24), 1) * (1 - dim_a); sb = np.roll(b, int(W * .24), 1) * (1 - dim_b)
    img = sa * (1 - m) + sb * m; surf, c = sk_begin(img)
    c.drawLine(W / 2 + (0 - H / 2) * -.12, 0, W / 2 + (H - H / 2) * -.12, H, P(GOLD, 255, 'stroke', 10))
    text(c, 'A', 120, 1500, 150, GOLD); text(c, 'B', W - 120, 1500, 150, (140, 200, 255))
    return sk_end(surf)

def rings(img, T, pts_, k=1.0, M=None):
    """pulsing highlight rings on the warning signs (ears, raised neck hair)"""
    surf, c = sk_begin(img)
    for (x, y, r, t0) in pts_:
        a = clamp((T - t0) * 4) * k
        if a <= 0: continue
        sx, sy = to_screen((x, y), M) if M is not None else (x * W, y * H)
        rr = r * (1 + .08 * math.sin(T * 7)); c.drawCircle(sx, sy, rr, P(GOLD, 230 * a, 'stroke', 9))
    return sk_end(surf)

def injured(T, u):
    """Alaska: moose injure more people than bears every year (ADF&G, NPS). No counts on screen: the sources give none."""
    surf, c = sk_begin(card_bg(T, u, 'm_side', 8, .55)); g = eout(clamp(u * 2.2))
    text(c, 'ALASKA · PEOPLE INJURED EACH YEAR', 540, 470, 46, (200, 212, 228))
    panel(c, 110, 530, 860, 420, 200 * g)
    text(c, 'MOOSE', 300, 790, 110, GOLD, 255 * g); text(c, '>', 560, 795, 140, WHITE, 255 * clamp(u * 3 - .6))
    text(c, 'BEARS', 790, 790, 110, (140, 200, 255), 255 * clamp(u * 3 - 1))
    text(c, 'Source: Alaska Dept. of Fish & Game, NPS', 540, 1010, 34, (170, 180, 195), 255 * g)
    return sk_end(surf)

def treecircle(img, T, u):
    """dashed arrow looping around the trunk: you can run around a tree faster than a moose (ADF&G)"""
    surf, c = sk_begin(img); cx, cy, rx, ry = .52 * W, .64 * H, 230, 64
    pth = skia.Path(); pth.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry))
    p_ = P(GOLD, 220 * clamp(u * 4), 'stroke', 12); p_.setPathEffect(skia.DashPathEffect.Make([38, 24], -T * 160)); c.drawPath(pth, p_)
    return sk_end(surf)

# ---------------- shots: per scene [(start time in the line, fn(T_since_shot_start, u))]
def shots():
    I = lambda n, line=None: wt(n, line) - .12
    hp = lambda nm, d=(.5, .45): ptxt(nm, 'nose', d)
    return {
     0: lambda: [(0, lambda T, u: mcharge(T, u, 1.4, 1.65, (.5, .56), (.5, .55))), (1.05, lambda T, u: leocu(T, u, 1.05, 1.18, 12))],
     1: lambda: [(0, lambda T, u: mcharge(T, u, 1.0, 1.15)), (I('grizzly?'), lambda T, u: gcharge(T, u, 1.05, 1.25))],
     2: lambda: [(0, lambda T, u: split(T, u)), (I('Think'), lambda T, u: leocu(T, u, 1.12, 1.24, 10))],
     3: lambda: [(0, lambda T, u: S('m_side', T, u, 1.0, 1.1, (.5, .5), (.55, .5))), (I('sixteen'), lambda T, u: S('m_side', T, u, 1.35, 1.48, (.62, .45), (.62, .44)))],
     4: lambda: [(0, lambda T, u: S('weigh', T, u, 1.3, 1.36, (.32, .43), (.42, .43))), (I('three'), lambda T, u: S('weigh', T, u, 1.12, 1.18, (.55, .44), (.55, .43)))],
     5: lambda: [(0, lambda T, u: rings(*shot('ears_cu', T, u, 1.0, 1.1, (.5, .45), (.5, .42), 0, .8)[:1], T, EARS, M=shot('ears_cu', T, u, 1.0, 1.1, (.5, .45), (.5, .42), 0, .8)[1])), (I('charge.'), lambda T, u: mcharge(T, u, 1.1, 1.3))],
     6: lambda: [(0, lambda T, u: S('kick', T, u, 1.0, 1.08, (.5, .5), (.5, .48), 2)), (I('front'), lambda T, u: S('kick', T, u, 1.3, 1.42, hp('kick', (.55, .4)), ptxt('kick', 'hoof', (.55, .45)), 10))],
     7: lambda: [(0, lambda T, u: injured(T, u)), (I('every'), lambda T, u: S('kick', T, u, 1.15, 1.25, (.5, .5), (.48, .48), 6))],
     8: lambda: [(0, lambda T, u: ggallop(T, u, 1.0, 1.06)), (I('thirty-five'), lambda T, u: ggallop(T, u, 1.35, 1.45, hp('g_gallop'), hp('g_gallop'))),
         (I('hour.'), lambda T, u: ggallop(T, u, 1.1, 1.0))],
     9: lambda: [(0, lambda T, u: grun(T, u, 1.0, 1.12)), (I('bluff'), lambda T, u: S('g_bluff', T, u, 1.0, 1.1, sh=3)), (I('attack.'), lambda T, u: gcharge(T, u, 1.15, 1.4))],
     10: lambda: [(0, lambda T, u: S('g_spray', T, u, 1.0, 1.1, (.5, .5), (.48, .48), 3)), (I('spray'), lambda T, u: S('g_can_cu', T, u, 1.0, 1.1))],
     11: lambda: [(0, lambda T, u: S('g_spray', T, u, 1.2, 1.32, hp('g_spray'), hp('g_spray'), 8)), (I('play'), lambda T, u: S('g_dead', T, u, 1.0, 1.1, (.5, .5), (.46, .54)))],
     12: lambda: [(0, lambda T, u: S('m_side', T, u, 1.1, 1.2, (.45, .5), (.42, .5))), (I('allowed'), lambda T, u: mrun(T, u, 1.0, 1.14))],
     13: lambda: [(0, lambda T, u: S('m_walk', T, u, 1.0, 1.1, (.5, .5), (.55, .48))), (I('circle'), lambda T, u: treecircle(S('m_tree', T, u, 1.0, 1.1, (.5, .52), (.5, .5)), T, u))],
     14: lambda: [(0, lambda T, u: mrun(T, u, 1.1, 1.22)), (I('never'), lambda T, u: S('g_spray', T, u, 1.05, 1.15, sh=2)),
          (I('charging'), lambda T, u: mcharge(T, u, 1.1, 1.4, (.5, .54), (.5, .56)))],   # ends heading into the hook frame: loop
    }[idx]()

EARS = [(.33, .45, 80, wt('Ears', 5) if idx == 5 else 0), (.8, .45, 80, wt('Ears', 5) if idx == 5 else 0), (.6, .33, 110, wt('neck', 5) if idx == 5 else 0)]   # ear and raised-mane spots in ears_cu.png (checked on the still)

CH = {'a': 'Charging moose', 'b': 'Charging grizzly'}
def choice(**kw): return dict({'type': 'choice', 'a': CH['a'], 'b': CH['b'], 'instant': True}, **kw)
Y = [255, 222, 40]; R_ = [255, 100, 80]; G_ = [120, 235, 140]; B_ = [140, 200, 255]
def OVL():
    return {
     0: lambda: [{'type': 'hook', 'text': 'WHICH ONE|DO YOU RUN FROM?', 'y': .11}],
     1: lambda: [choice(instant=False, **{'from': wt('moose,') - .1})],
     2: lambda: [choice(), {'type': 'prompt', 'text': 'Comment A or B', 'pos': [.5, .3], 'from': .1}, {'type': 'countdown', 'secs': 3, 'pos': [.5, .5]}],
     3: lambda: [choice(), {'type': 'label', 'text': 'A: THE MOOSE', 'color': Y, 'pos': [.5, .27], 'from': .1},
         {'type': 'badge', 'value': '1,600', 'unit': 'LB (UP TO)', 'pos': [.5, .82], 'from': wt('sixteen') - .1}],
     4: lambda: [choice(), {'type': 'label', 'text': '= 3 TO 4 GRIZZLIES', 'color': Y, 'pos': [.5, .82], 'from': wt('three') - .1}],
     5: lambda: [choice(), {'type': 'label', 'text': 'EARS BACK', 'color': R_, 'pos': [.5, .27], 'from': wt('Ears') - .1},
         {'type': 'label', 'text': 'NECK HAIR UP', 'color': R_, 'pos': [.5, .32], 'from': wt('neck') - .1},
         {'type': 'label', 'text': 'ABOUT TO CHARGE', 'color': Y, 'pos': [.5, .82], 'from': wt('charge.') - .1}],
     6: lambda: [choice(), {'type': 'label', 'text': 'KICKS WITH FRONT HOOVES', 'color': R_, 'pos': [.5, .82], 'from': wt('kicks') - .1}],
     7: lambda: [choice()],
     8: lambda: [choice(), {'type': 'label', 'text': 'B: THE GRIZZLY', 'color': B_, 'pos': [.5, .27], 'from': .1},
         {'type': 'badge', 'value': '35', 'unit': 'MPH', 'pos': [.5, .82], 'from': wt('thirty-five') - .1}],
     9: lambda: [choice(), {'type': 'label', 'text': "DON'T RUN FROM A BEAR", 'color': R_, 'pos': [.5, .82], 'from': .1}],
     10: lambda: [choice(), {'type': 'label', 'text': 'STAND YOUR GROUND', 'color': Y, 'pos': [.5, .82], 'from': .1}],
     11: lambda: [choice(), {'type': 'label', 'text': 'GRIZZLY ATTACK: PLAY DEAD', 'color': Y, 'pos': [.5, .82], 'from': wt('play') - .1}],
     12: lambda: [choice(win='a'), {'type': 'label', 'text': 'FROM A MOOSE: RUN', 'color': G_, 'pos': [.5, .82], 'from': wt('allowed') - .1}],
     13: lambda: [choice(win='a'), {'type': 'label', 'text': "WON'T CHASE FAR", 'color': G_, 'pos': [.5, .82], 'from': .1, 'to': wt('circle') - .15},
          {'type': 'label', 'text': 'CIRCLE A TREE', 'color': G_, 'pos': [.5, .82], 'from': wt('circle') - .1}],
     14: lambda: [{'type': 'cta', 'text': 'FOLLOW FOR MORE WOULD YOU RATHERS'}],
    }[idx]()

if __name__ == '__main__':
    out = f'{ROOT}/s{idx}'; os.makedirs(out, exist_ok=True)
    SH = shots(); bounds = [s for s, _ in SH] + [D + PAD]
    only = [int(a) for a in sys.argv[2:]]
    for f in (only or range(1, NF + 1)):
        T = (f - 1) / FPS - .35          # compose samples scene time T + XF; frame 1 = .35 s before the line starts
        Tc = max(T, 0); k = max(j for j in range(len(SH)) if SH[j][0] <= Tc or j == 0)
        t0, t1 = bounds[k], bounds[k + 1]; u = (Tc - t0) / max(t1 - t0, .1)
        img = SH[k][1](T - t0 + (.35 if k == 0 else 0), u)
        if k > 0: img = whip(img, T - t0)
        p_ = f'{out}/f_{f:04d}.png' if not only else f'{ROOT}/still_{idx}_{f}.jpg'
        cv2.imwrite(p_, np.clip(img, 0, 255).astype(np.uint8) if not only else np.clip(img, 0, 255).astype(np.uint8)[::2, ::2])
    json.dump({'frames': NF, 'overlays': OVL()}, open(f'{out}/meta.json', 'w'))
    print('scene', idx, NF)
