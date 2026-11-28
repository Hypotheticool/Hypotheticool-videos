"""Story Short: Leo's phone caught fire under his pillow. One Cycles still per plate (animated in 2D by phone_anim.py: camera
moves, cuts, smoke, glow, sparks and graphics). Shared kids' bedroom at night (two beds, nightstand, window, wall socket),
helpers from quake_plate.py (exec'd up to its plates section).
python3 phone_plate.py <plate> [res_scale] -> phone/plates/<plate>.png (+ .txt with projected 2D points)
room (wide, both asleep, phone glowing under Leo's pillow), hook (Leo sitting up, scared, pillow glowing orange),
pillow (close on the pillow + charger cable, Leo asleep), phone (macro: pillow corner up, the hot phone on the sheet),
kai_cu (Kai sitting up in his bed, shouting), leo_cu (Leo reaching for the pillow), hall (hallway: shut door, Kai calling,
Leo), stand (the phone charging on a hard nightstand top, lamp on)"""
import sys, os, math, random
QP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quake_plate.py')
src = open(QP).read().split('# ------------------------------------------------------------------ plates')[0]
exec(compile(src, QP, 'exec'))
OUT = '/home/claude/b3d/phone/plates'; os.makedirs(OUT, exist_ok=True)
PLATE = name; R = math.radians

def person(who, loc, yaw=0.0, h=1.1, expr='neutral', arms=None, rot=None):
    root, parts = kit.character(who, (0, 0, 0), h)
    parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(expr)
    for a, r in (arms or {}).items(): parts[a].rotation_euler = tuple(R(v) for v in r)
    root.rotation_euler = rot if rot else (0, 0, R(yaw)); root.location = loc
    return root, parts
def sit_in_bed(who, x, expr, arms=None, h=1.1, yaw=0.0, y=.72):
    """sitting up against the headboard (+Y), legs forward (-Y) under the blanket"""
    root, parts = person(who, (x, y, .34), yaw, h, expr, arms)
    for lg in ('leg_l', 'leg_r'): parts[lg].rotation_euler = (R(90), 0, 0)
    PTS[who] = (x, y, .34 + .8 * h); return root, parts
def lie_in_bed(who, x, expr='bored', h=1.1):
    """on his back, head on the pillow (+Y), arms down"""
    root, parts = person(who, (x, .2, .58), 0, h, expr, {'arm_l': (0, -8, 0), 'arm_r': (0, 8, 0)}, rot=(R(-90), 0, 0))
    root.location = (x - .12, .1, .7); PTS[who] = (x - .12, .1 + .8 * h, .7); return root, parts

def phone_obj(loc, rot=(0, 0, 0), screen=(.25, .45, .9), k=.8, hot=False):
    ph = box('phone', loc, (.075, .155, .009), M('phb', (.02, .02, .025), .25, .6), .005, rot=rot)
    sx = box('scr', (loc[0], loc[1], loc[2] + .0052), (.068, .146, .001), kit.mat_emit('phscr', screen, k), 0, rot=rot)
    if hot:   # a scorched, swollen back + glowing seam where the cell is venting
        box('seam', (loc[0], loc[1], loc[2] - .002), (.08, .16, .003), kit.mat_emit('seam', (1, .35, .06), 6), .002, rot=rot)
    return ph
def bed(x, blanket_col, pillow_lift=0.0, blanket_y=-.05, blanket_len=1.3):
    wd = wood_mat('bedw', (.3, .17, .08))
    box('head', (x, 1.33, .6), (1.1, .07, 1.2), wd, .02)
    box('foot', (x, -.73, .4), (1.1, .07, .8), wd, .02)
    box('frame', (x, .3, .22), (1.05, 2.05, .25), wd, .02)
    box('mattress', (x, .3, .44), (1.0, 2.0, .2), fabric('mat', (.85, .85, .82)), .05)
    box('sheet', (x, .3, .545), (1.02, 2.0, .015), fabric('sheet', (.78, .8, .84)), .006)
    bl = box('blanket', (x, blanket_y, .6), (1.08, blanket_len, .12), fabric('blank' + str(x), blanket_col), .04)
    sd = bl.modifiers.new('sd', 'SUBSURF'); sd.levels = 2
    pil = box('pillow', (x, 1.05 + .22 * pillow_lift, .63 + pillow_lift * .12), (.68, .4, .14), fabric('pw', (.9, .9, .88)), .06)
    sd = pil.modifiers.new('sd', 'SUBSURF'); sd.levels = 2
    from mathutils import Matrix
    cc = Vector((x, 1.05 + .22 * pillow_lift, .63 + pillow_lift * .12)) - pil.location
    pil.data.transform(Matrix.Translation(cc) @ Matrix.Rotation(R(-8 - 25 * pillow_lift), 4, 'X') @ Matrix.Translation(-cc))
    return pil

def bedroom2(glow=0.0, phone_glow=.6, lamp=False, leo_pose='lie', kai_pose='lie', pillow_lift=0.0):
    """Leo's bed at x=0 (the phone under his pillow, cable to the socket), Kai's bed at x=2.1, nightstand between."""
    flat_world((.01, .015, .025), 1.0)
    box('floor', (1, 0, -.01), (6, 6, .02), plank_mat(), 0)
    wm = wall_mat('bw', (.09, .16, .22)); box('bwall', (1, 1.42, 1.4), (6, .1, 2.8), wm, 0); box('lwall', (-1.1, 0, 1.4), (.1, 6, 2.8), wm, 0)
    box('skirt', (1, 1.36, .05), (6, .03, .1), M('sk', (.75, .75, .72), .5), .005)
    bed(0, (.75, .42, .1), pillow_lift)          # Leo: orange blanket
    bed(2.1, (.12, .3, .2))                      # Kai: green blanket
    # nightstand, clock, lamp, window with moonlight, a poster
    wd = wood_mat('nsw', (.33, .19, .09)); box('nst', (1.05, 1.12, .3), (.5, .42, .6), wd, .01)
    box('drawer', (1.05, .905, .38), (.42, .01, .16), M('dr', (.25, .14, .07), .5), .005)
    box('clock', (.9, 1.12, .66), (.18, .08, .1), M('clk', (.03, .03, .035), .4), .01)
    box('clkface', (.9, 1.079, .66), (.15, .002, .06), kit.mat_emit('clkface', (.3, .02, .01), .18), 0)
    PTS['clock'] = (.9, 1.08, .66)
    cyl('nlamp', (1.18, 1.15, .72), .11, .22, M('nl', (.95, .82, .6), .6), r2=.075); cyl('nlb', (1.18, 1.15, .62), .05, .04, M('nlb', (.2, .2, .2), .4))
    if lamp: point('nl', (1.18, 1.15, .75), 35, (1, .62, .3), .06)
    box('winframe', (1.05, 1.37, 1.55), (.9, .06, 1.0), M('wf', (.8, .8, .78), .5), .01)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(1.05, 1.39, 1.55), rotation=(R(90), 0, 0)); wv = bpy.context.object
    wv.scale = (.82, .92, 1); wv.data.materials.append(night_sky_mat())
    box('mull', (1.05, 1.35, 1.55), (.03, .03, .92), M('wf2', (.8, .8, .78), .5), .003)
    area('moon', (1.05, 2.6, 2.3), (.4, .2, .4), 220, (.45, .6, 1), 1.2)
    box('poster', (-.1, 1.365, 1.65), (.55, .01, .75), M('pst', (.15, .3, .55), .7), .003)
    box('poster2', (-.1, 1.36, 1.78), (.36, .005, .3), M('pst2', (.95, .7, .15), .7), .003)
    # wall socket + charger cable running under Leo's pillow
    box('socket', (.6, 1.365, .3), (.08, .01, .12), M('sock', (.9, .9, .88), .4), .005)
    pts_ = [(.6, 1.35, .28), (.62, 1.3, .2), (.58, 1.2, .35), (.52, 1.15, .56), (.36, 1.1, .6), (.15, 1.02, .58)]
    for a, b in zip(pts_[:-1], pts_[1:]):
        mid = tuple((p + q) / 2 for p, q in zip(a, b)); d = Vector(b) - Vector(a)
        o = cyl('cable', mid, .006, d.length, M('cab', (.92, .92, .92), .4), verts=12); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    PTS['cable'] = (.36, 1.1, .6)
    # phone under the pillow (glowing edge) -> orange heat glow when it starts failing
    phone_obj((.2, 1.0, .565), (0, 0, R(20)), (.25, .45, .9), phone_glow, hot=glow > 0)
    PTS['pillow'] = (.1, 1.05, .7); PTS['phone'] = (.2, 1.0, .57); PTS['pedge'] = (.2, .84, .6)
    if glow > 0:
        point('heat', (.2, .86, .6), 7 * glow, (1, .38, .08), .08); point('heat2', (.28, 1.0, .6), 3 * glow, (1, .5, .15), .03)
    else: point('scr', (.2, .86, .6), 2.5 * phone_glow, (.35, .55, 1), .05)
    area('fill', (1.0, -2.6, 2.2), (.8, .6, .6), 45, (.55, .65, 1), 3)
    haze(.01, (1, .3, 1.4), (3, 2.5, 1.4))
    if leo_pose == 'lie': lie_in_bed('leo', 0)
    if kai_pose == 'lie': lie_in_bed('kai', 2.1)

c = None
if PLATE == 'room':
    bedroom2(phone_glow=.9); c = cam((2.9, -2.4, 2.05), (.75, .75, .55), 23)
elif PLATE == 'hook':
    bedroom2(glow=1.0, leo_pose='sit', pillow_lift=.0)
    sit_in_bed('leo', -.22, 'scared', {'arm_l': (0, -150, 0), 'arm_r': (0, 150, 0)}, yaw=-30, y=.55)
    c = cam((1.15, -1.35, 1.3), (-.05, .78, .82), 30)
elif PLATE == 'pillow':
    bedroom2(phone_glow=1.0); c = cam((.8, .62, .74), (.24, 1.0, .6), 42, 2.0)
elif PLATE == 'phone':
    bedroom2(glow=.3, phone_glow=.04, leo_pose='none', pillow_lift=1.0)
    c = cam((.34, .76, .7), (.2, 1.0, .57), 50, 1.6)
elif PLATE == 'kai_cu':
    bedroom2(glow=.8, leo_pose='none', kai_pose='sit')
    sit_in_bed('kai', 2.1, 'angry', {'arm_l': (0, -85, 0), 'arm_r': (0, 20, 0)}, yaw=25, y=.6)
    c = cam((1.4, -.75, 1.2), (2.1, .6, .98), 34, 3.0)
elif PLATE == 'leo_cu':
    bedroom2(glow=1.0, leo_pose='sit')
    sit_in_bed('leo', -.22, 'scared', {'arm_r': (-70, 0, 0), 'arm_l': (0, -30, 0)}, yaw=-45, y=.55)
    c = cam((.75, -.8, 1.2), (-.2, .58, .95), 34, 3.0)
elif PLATE == 'stand':
    bedroom2(phone_glow=.0, lamp=True, leo_pose='none', kai_pose='none')
    phone_obj((.92, 1.0, .606), (0, 0, R(-15)), (.15, .25, .45), .35)
    PTS['sphone'] = (.92, 1.04, .61)
    c = cam((.65, .55, .95), (.95, 1.08, .62), 45, 2.2)
elif PLATE == 'hall':
    flat_world((.01, .015, .025), 1.0)
    box('floor', (0, 0, -.01), (6, 6, .02), plank_mat(), 0)
    wm = wall_mat('hw', (.12, .17, .2)); box('hwall', (0, 1.0, 1.4), (6, .1, 2.8), wm, 0)
    dm = wood_mat('door', (.42, .27, .14)); box('door', (-.2, .94, 1.0), (.85, .05, 2.0), dm, .01)
    for dz in (.5, 1.25):
        box('panel', (-.2, .91, dz + .2), (.6, .01, .55), M('dp', (.36, .22, .11), .5), .01)
    box('trim', (-.2, .93, 1.02), (.97, .03, 2.08), M('tr', (.8, .8, .78), .5), .005)
    cyl('knob', (.12, .9, .95), .03, .04, M('kn', (.8, .65, .3), .3, 1.0), rot=(R(90), 0, 0))
    point('crack', (-.2, .85, .02), 30, (1, .45, .12), .05)       # orange light under the door
    PTS['gap'] = (-.2, .9, .01); PTS['door'] = (-.2, .9, 1.0)
    person('kai', (.75, .35, 0), -20, 1.35, 'worried', {'arm_r': (-150, 0, 20)})
    phone_obj((.78, .27, 1.12), (R(90), 0, R(-20)), (.3, .9, .4), .6)
    person('leo', (-.85, .15, 0), 25, 1.3, 'scared', {'arm_l': (0, -40, 0), 'arm_r': (0, 40, 0)})
    PTS['kai'] = (.75, .35, 1.1); PTS['leo'] = (-.85, .15, 1.05)
    area('hl', (0, -2, 2.5), (0, .8, .8), 60, (.6, .7, 1), 3); point('ceil', (.3, -.2, 2.5), 25, (1, .8, .6), .2)
    c = cam((.05, -2.6, 1.35), (0, .8, .9), 26)

if PTS:
    bpy.context.view_layer.update()
    with open(f'{OUT}/{PLATE}.txt', 'w') as f:
        for k, p in PTS.items(): f.write(f'{k} {proj(c, p)[0]} {proj(c, p)[1]}\n')
sc.render.filepath = f'{OUT}/{PLATE}.png'; bpy.ops.render.render(write_still=True); print('ok', PLATE)
