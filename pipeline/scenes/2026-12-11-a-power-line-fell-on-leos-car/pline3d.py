"""Story Short: a live power line falls on Leo's car in an ice storm. FULLY ANIMATED 3D (moving cameras + moving cast/props, motion blur, DOF).
python3 pline3d.py [line ...]                     -> /home/claude/b3d/pline/s<line>/f_####.png  (all lines if none given)
PREVIEW="line:frame,..." or PREVIEW=mid python3 pline3d.py   -> stills in /home/claude/b3d/pline/preview/
SHOTS="0a,1b" limits to named sub-shots.  Frames follow compose.py: frame f <-> scene time t = (f-1)/24 - 0.35;  NF = ceil((dur + .75) * 24).
Set (cast scale: the cast is ~1 m tall, the sedan 3.5 m): a suburban street at night in freezing rain. Wet black asphalt, curbs, sidewalks,
lawns with sleet patches, 8 houses with lit windows + porch lamps, ice-glazed bare trees with icicles, sodium street lamps, a wooden pole
line on the right, the red sedan (Leo driving, Mia shotgun), neighbors in winter colors. The span breaks under an iced limb and the
live line swings onto the hood (one contact flash), then lies silent; rings of ground voltage (illustration), smoke from the hood,
Leo's jump + shuffle, the current path through the car + tires into the ground (illustration), a utility truck arriving."""
import sys, math, os, json, random, time
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector, noise
HERE = '/home/claude/b3d/special'
ROOT = '/home/claude/b3d/pline'
CFG = json.load(open('/home/claude/hypotheticool-videos/pipeline/topics/2026-12-11-a-power-line-fell-on-leos-car.json')); DURS = CFG['durs']
FPS = 24; XF = .35
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 6))
ONLY = [int(a) for a in sys.argv[1:] if a.isdigit()]
SHOTSEL = os.environ.get('SHOTS'); PREVIEW = os.environ.get('PREVIEW')
sc = kit.reset(res=(RX, RY), samples=SAMPLES)
sc.cycles.adaptive_threshold = float(os.environ.get('THR', .12)); sc.cycles.max_bounces = 3; sc.cycles.transparent_max_bounces = 6; sc.cycles.transmission_bounces = 1
sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 1; sc.cycles.volume_bounces = 0
sc.cycles.volume_step_rate = 6.0; sc.cycles.volume_max_steps = 48
sc.render.use_motion_blur = os.environ.get('MB', '1') == '1'; sc.render.motion_blur_shutter = .5
sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 1.25 * RX / 540
_ls = sc.view_layers[0].freestyle_settings.linesets
if not _ls: _ls.new('ink')
_ls[0].linestyle = _ls[0].linestyle or bpy.data.linestyles.new('ink')
_ls[0].linestyle.color = (.04, .03, .03); _ls[0].select_by_visibility = True; _ls[0].select_by_collection = True
INK = bpy.data.collections.new('ink'); sc.collection.children.link(INK); _ls[0].collection = INK
sc.view_layers[0].freestyle_settings.crease_angle = math.radians(120)
random.seed(21)

_s = open(f'{HERE}/sink_plate.py').read(); exec(_s[_s.index('def area('):_s.index('# ------------------------------------------------------------------ the lake set')])
_b = open(f'{HERE}/brk_plate.py').read(); exec(_b[_b.index('def night_sky('):_b.index('ROAD_W = 5.6')])
DRIVE = dict(arms={'arm_l': (-75, 0, -12), 'arm_r': (-75, 0, 12)})
_k = open(f'{HERE}/blkice_plate.py').read(); exec(_k[_k.index('def lamp_post('):_k.index('def road(')])

def fr(t): return int(round((t + XF) * FPS)) + 1
def NF(i): return int(math.ceil((DURS[i] + .75) * FPS))
def all_fc(act):
    if act is None: return []
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    out = []
    for Ly in act.layers:
        for st in Ly.strips:
            for cb in st.channelbags: out += list(cb.fcurves)
    return out
def key(obj, path, f, val, interp='BEZIER'):
    setattr(obj, path, val); obj.keyframe_insert(path, frame=f)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in all_fc(ad.action):
            for kp in fc.keyframe_points:
                if kp.co[0] == f: kp.interpolation = interp
def clear_anim(o):
    if o is not None and o.animation_data and o.animation_data.action: o.animation_data.action = None
def ink(o):
    for ob in [o] + list(o.children_recursive):
        if ob.type in ('MESH', 'CURVE') and ob.name not in INK.objects: INK.objects.link(ob)
def smoothstep(a, b, x):
    u = max(0.0, min(1.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)
def ME(nm, col, strength):
    m = kit.mat_emit(nm, col, strength); return m

# ------------------------------------------------------------------ world + light: cold navy night, amber sodium lamps
night_sky()
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.data.type == 'SUN': o.data.energy = .55; o.data.color = (.5, .65, 1.0); MOON = o
CAM, CT = kit.camera((0, -12, 2), (1.4, 0, 1), lens=30)
CAM.data.clip_start = .02; CAM.data.clip_end = 600
_fl = bpy.data.lights.new('camfill', 'AREA'); _fl.energy = 40; _fl.size = 3; _fl.color = (1, .8, .62)
FILL = kit.link(bpy.data.objects.new('camfill', _fl)); FILL.parent = CAM; FILL.location = (.8, .6, 0); FILL.visible_glossy = False

# ------------------------------------------------------------------ ground: wet road along Y, curbs, sidewalks, lawns with sleet
ROADW = 5.6
road_m = asphalt_mat()
box('road', (0, 0, -.02), (ROADW, 260, .04), road_m, 0)
yl = ME('yline', (1, .72, .2), .35)
for k in range(-30, 31): box(f'cl{k}', (0, k * 4.0, .002), (.1, 2.0, .01), yl, 0)
curb = M('curb', (.32, .32, .33), .8); walk = M('walk', (.15, .15, .165), .55, 0, .6)
lawn = bpy.data.materials.new('lawn'); nt, N, L = kit.nodes(lawn); _o = N.new('ShaderNodeOutputMaterial'); _b2 = N.new('ShaderNodeBsdfPrincipled')
_tc = N.new('ShaderNodeTexCoord'); _nz = N.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = .9; _nz.inputs['Detail'].default_value = 6; L.new(_tc.outputs['Object'], _nz.inputs[0])
_cr = N.new('ShaderNodeValToRGB'); _cr.color_ramp.elements[0].position = .52; _cr.color_ramp.elements[0].color = (.02, .045, .02, 1)
_cr.color_ramp.elements[1].position = .62; _cr.color_ramp.elements[1].color = (.55, .6, .66, 1); L.new(_nz.outputs['Fac'], _cr.inputs[0]); L.new(_cr.outputs[0], _b2.inputs['Base Color'])
_b2.inputs['Roughness'].default_value = .5; _b2.inputs['Coat Weight'].default_value = .8; _b2.inputs['Coat Roughness'].default_value = .05; L.new(_b2.outputs[0], _o.inputs[0])
for sx in (-1, 1):
    box(f'curb{sx}', (sx * (ROADW / 2 + .08), 0, .06), (.16, 260, .14), curb, .02)
    box(f'walk{sx}', (sx * (ROADW / 2 + .95), 0, .1), (1.6, 260, .06), walk, 0)
    box(f'lawn{sx}', (sx * (ROADW / 2 + 1.75 + 15), 0, .06), (30, 260, .1), lawn, 0)
    for k in range(-20, 21): box(f'joint{sx}{k}', (sx * (ROADW / 2 + .95), k * 1.6, .132), (1.6, .03, .01), M('jnt', (.12, .12, .13), .8), 0)

# houses: two rows, gable roofs, warm lit windows (emission, not sampled), porches with lamps
BULBS = [ME(f'bulb{i}', c, 9) for i, c in enumerate(((1, .2, .1), (.2, 1, .3), (.2, .45, 1), (1, .75, .2), (1, .4, .8)))]
HEDGE = M('hedge', (.02, .06, .03), .6, 0, .8)
PASTEL = [(.55, .6, .7), (.75, .62, .5), (.5, .62, .55), (.8, .78, .72), (.62, .5, .58), (.7, .7, .55), (.45, .52, .65), (.78, .66, .6)]
roofm = M('roofsh', (.12, .1, .11), .35, 0, .9)   # iced shingles: glossy coat
winlit = ME('winlit', (1, .66, .36), 3.0); windark = M('windark', (.02, .025, .035), .05, 0, 1)
doorm = M('doorm', (.35, .08, .06), .5)
def house(x, y, side, k):
    w, d, h = random.uniform(6.5, 8), 6, random.uniform(3.2, 3.8)
    g = kit.link(bpy.data.objects.new(f'house{k}', None)); g.location = (x, y, .1); g.rotation_euler = (0, 0, 0 if side > 0 else math.pi)
    # local frame: front faces -X for side +1 (toward the road) -> build with front at local -X
    wall = M(f'wall{k}', PASTEL[k % len(PASTEL)], .75)
    box('hw', (0, 0, h / 2), (d, w, h), wall, .02, parent=g)
    vs = [(-d / 2 - .35, -w / 2 - .25, h), (d / 2 + .35, -w / 2 - .25, h), (d / 2 + .35, w / 2 + .25, h), (-d / 2 - .35, w / 2 + .25, h), (0, -w / 2 - .25, h + 2.0), (0, w / 2 + .25, h + 2.0)]
    fs = [(0, 3, 5, 4), (1, 4, 5, 2), (0, 4, 1), (3, 2, 5), (0, 1, 2, 3)]
    me = bpy.data.meshes.new('roof'); me.from_pydata(vs, [], fs); rf = kit.link(bpy.data.objects.new('roof', me)); rf.data.materials.append(roofm); rf.parent = g
    for j, wy in enumerate((-w * .3, w * .3)):
        lit = (k + j) % 3 != 0
        box('win', (-d / 2 - .02, wy, h * .55), (.04, 1.0, 1.1), winlit if lit else windark, 0, parent=g)
        box('wtrim', (-d / 2 - .05, wy, h * .55), (.03, 1.15, 1.25), M('trim', (.9, .9, .88), .5), 0, parent=g)
        if lit: box('wcur', (-d / 2 - .01, wy - .38, h * .55), (.03, .25, 1.05), M('curt', (.6, .2, .15), .8), 0, parent=g)
    box('door', (-d / 2 - .03, 0, .95), (.05, .9, 1.9), doorm, .01, parent=g)
    box('porch', (-d / 2 - .8, 0, .15), (1.6, 2.6, .3), M('porchwood', (.3, .22, .15), .5, 0, .6), .02, parent=g)
    for py in (-1.15, 1.15): cyl('pcol', (-d / 2 - 1.45, py, 1.25), .07, 2.2, M('pcolm', (.9, .9, .88), .5), parent=g)
    box('proof', (-d / 2 - .85, 0, 2.4), (1.9, 2.9, .12), roofm, .02, parent=g)
    box('plamp', (-d / 2 - .05, .7, 1.75), (.1, .14, .22), ME('plampm', (1, .7, .35), 12), .02, parent=g)
    box('drive', (-d / 2 - 2.9, -w / 2 - 1.8, .115), (5.6, 2.6, .03), walk, 0, parent=g)
    # holiday string lights along the gutter + porch (warm multicolor bulbs, emission only)
    if k % 4 != 3:
        for j in range(int(w / .32)):
            yy = -w / 2 + .16 + j * .32; col = BULBS[(j + k) % len(BULBS)]
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.045, segments=8, ring_count=6, location=(-d / 2 - .38, yy, h - .06 - .05 * math.sin(j * 1.9) ** 2)); b = bpy.context.object
            b.data.materials.append(col); b.parent = g; b.visible_shadow = False
    box('mailbox', (-d / 2 - 5.6, -w / 2 - .4, .75), (.3, .45, .28), M('mbox', (.1, .12, .15), .4, .6), .03, parent=g)
    cyl('mpost', (-d / 2 - 5.6, -w / 2 - .4, .4), .04, .7, M('mpostm', (.3, .22, .15), .8), parent=g)
    for j in range(5):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.45, location=(-d / 2 - .45, -w / 2 + .6 + j * .5 if j < 2 else w / 2 - .6 - (j - 2) * .5, .45)); hb = bpy.context.object
        hb.scale = (1, 1, .8); hb.data.materials.append(HEDGE); hb.parent = g
    ink(g); return g
HOUSES = []
for k, y in enumerate((-30, -18, -6, 6, 18, 30)):
    HOUSES.append(house(12.5, y + random.uniform(-1, 1), 1, k))
    HOUSES.append(house(-12.5, y + 6 + random.uniform(-1, 1), -1, k + 6))
for k, (x, y) in enumerate(((7.9, -4.3), (-7.9, 8.6), (7.9, 18.7))):   # porch lamps that actually light (a few, for noise)
    point(f'porchL{k}', (x, y, 1.7), 30, (1, .66, .32), .15)

# ice-glazed bare trees + icicles
bark = bpy.data.materials.new('icebark'); nt, N, L = kit.nodes(bark); _o = N.new('ShaderNodeOutputMaterial'); _p = N.new('ShaderNodeBsdfPrincipled')
_p.inputs['Base Color'].default_value = (.05, .04, .035, 1); _p.inputs['Roughness'].default_value = .8; _p.inputs['Coat Weight'].default_value = 1.0
_p.inputs['Coat Roughness'].default_value = .02; _p.inputs['Coat IOR'].default_value = 1.31; L.new(_p.outputs[0], _o.inputs[0])
icem = bpy.data.materials.new('icicle'); nt, N, L = kit.nodes(icem); _o = N.new('ShaderNodeOutputMaterial'); _p = N.new('ShaderNodeBsdfPrincipled')
_p.inputs['Base Color'].default_value = (.8, .9, 1, 1); _p.inputs['Roughness'].default_value = .05; _p.inputs['Transmission Weight'].default_value = .9; _p.inputs['IOR'].default_value = 1.31
_p.inputs['Emission Color'].default_value = (.6, .8, 1, 1); _p.inputs['Emission Strength'].default_value = .15; L.new(_p.outputs[0], _o.inputs[0])
def limb(p, d, length, r, depth, parent, rnd):
    q = p + d * length
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=r, radius2=r * .62, depth=length, location=(p + q) / 2); o = bpy.context.object
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(bark); o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    if depth <= 1 and rnd.random() < .7:   # icicles under the thin limbs
        for k in range(2):
            u = rnd.uniform(.3, .9); c = p + d * length * u
            bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=.025, radius2=0, depth=rnd.uniform(.12, .3), location=(c.x, c.y, c.z - .1)); ic = bpy.context.object
            ic.rotation_euler = (math.pi, 0, 0); ic.data.materials.append(icem); ic.parent = parent; ic.matrix_parent_inverse = parent.matrix_world.inverted()
    if depth == 0: return
    for k in range(3 if depth > 1 else 2):
        nd = (d + Vector((rnd.uniform(-.9, .9), rnd.uniform(-.9, .9), rnd.uniform(-.15, .55)))).normalized()
        if nd.z < -.1: nd.z = -.1; nd.normalize()
        limb(q, nd, length * rnd.uniform(.55, .72), r * .6, depth - 1, parent, rnd)
def tree(x, y, h, seed):
    rnd = random.Random(seed); g = kit.link(bpy.data.objects.new(f'tree{seed}', None)); g.location = (x, y, 0); bpy.context.view_layer.update()
    limb(Vector((x, y, 0)), Vector((rnd.uniform(-.08, .08), rnd.uniform(-.08, .08), 1)).normalized(), h * .42, h * .035, 3, g, rnd); return g
TREES = []
for k, (x, y) in enumerate(((-4.6, -9), (-4.6, 3), (-4.6, 14), (4.9, -11), (4.9, 12), (-8, -20), (8, 24), (-8, 26), (8.5, -26))):
    TREES.append(tree(x, y, random.uniform(6, 8), 40 + k))

# street lamps (sodium) and the pole line (right side)
for (x, y, s) in ((-3.5, -7, -1), (-3.5, 17, -1), (3.6, 30, 1)): lamp_post(x, y, s)
POLEX = 3.95
point('limblamp', (2.6, -4.5, 3.6), 90, (1, .66, .35), .3)
wood = kit.mat_pbr('wood', 'polewood'); wire_m = M('wirem', (.012, .012, .014), .45, 0, .4)
insul = M('insul', (.55, .65, .7), .1, 0, 1)
POLES = (27.0, 5.0, -17.0, -39.0)
for py in POLES:
    cyl(f'pole{py}', (POLEX, py, 3.4), .12, 6.8, wood, verts=12)
    box(f'xarm{py}', (POLEX - .1, py, 6.35), (1.3, .12, .12), wood, .01)
    for dx in (-.55, .35): cyl(f'ins{py}{dx}', (POLEX + dx, py, 6.5), .045, .18, insul, verts=10)
    box(f'xfmr{py}', (POLEX + .25, py, 5.3), (.4, .4, .6), M('xfmrm', (.35, .38, .4), .4, .6), .05) if py in (27.0, -39.0) else None
WX = (POLEX - .55, POLEX + .35)
def wire(nm, pts, r=.022, mat=None):
    cd = bpy.data.curves.new(nm, 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = r; cd.bevel_resolution = 2; sp = cd.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    ob = kit.link(bpy.data.objects.new(nm, cd)); ob.data.materials.append(mat or wire_m); return ob
def span(x, ya, yb, z=6.58, sag=.45, n=16): return [(x, ya + (yb - ya) * t, z - sag * 4 * t * (1 - t)) for t in [i / n for i in range(n + 1)]]
SPANS = []
for a, b in zip(POLES[:-1], POLES[1:]):
    for x in WX:
        if x == WX[0] and a == 5.0: continue   # the span that breaks: separate objects below
        SPANS.append(wire('span', span(x, a, b)))
# downed line: 14 points, shape keys basis = intact span (P1 -> toward P2), 'down' = draped over the hood onto the road
SP0 = span(WX[0], 5.0, -17.0, n=13)
INTACT = wire('intact', span(WX[0], 5.0, -17.0))
DRAPE = [(WX[0], 5.0, 6.58), (3.25, 4.4, 5.3), (2.95, 3.7, 3.9), (2.6, 3.0, 2.5), (2.25, 2.25, 1.3), (1.95, 1.65, .91), (1.45, 1.3, .9), (1.05, 1.55, .89),
         (.92, 2.0, .62), (1.0, 2.45, .12), (1.45, 3.0, .03), (2.1, 3.45, .03), (2.55, 3.2, .03), (2.35, 4.1, .03)]
DOWN = wire('downed', SP0, r=.028)
DOWN.shape_key_add(name='Basis'); _sk = DOWN.shape_key_add(name='down', from_mix=False)
for i, p in enumerate(DRAPE): _sk.data[i].co = Vector(p)
_mid = DOWN.shape_key_add(name='whip', from_mix=False)   # mid-fall: hanging in an arc, swinging toward the car
for i, p in enumerate(DRAPE):
    t = i / 13; a = Vector(SP0[i]); b = Vector(p); m = a.lerp(b, .55); m.z += 1.6 * math.sin(math.pi * t) * (1 - t); _mid.data[i].co = m
KEYS = DOWN.data.shape_keys.key_blocks
ENDGLOW = ME('endglow', (.55, .8, 1), 0)
TIP = box('tip', DRAPE[-1], (.09, .09, .06), M('tipm', (.6, .5, .35), .3, 1), .01)   # the frayed copper end

# the iced limb that snaps the span
LIMBP = kit.link(bpy.data.objects.new('limbpivot', None)); LIMBP.location = (5.6, -2.6, 4.6); bpy.context.view_layer.update()
_r = random.Random(77)
limb(Vector((5.6, -2.6, 4.6)), Vector((-.85, .05, .5)).normalized(), 3.1, .12, 2, LIMBP, _r)
TREES.append(tree(5.9, -2.6, 7.0, 99))
CRACK = None

# the car (Leo driving, Mia shotgun), parked in the right lane, facing +Y
CX, CY = 1.4, 0.0
CAR, PPL = car((CX, CY, 0), (0, 0, 0), lights=True, occupants={'leo': dict(loc=(-.38, .02, .3), seated=True, expr='neutral', **DRIVE),
                                                                    'mia': dict(loc=(.38, .02, .3), seated=True, expr='neutral')})
LEO, LP = PPL['leo']; MIA, MP = PPL['mia']
ink(CAR)
point('cabfill', (0, .45, 1.25), 9, (1, .8, .6), .2).parent = CAR
SW = [o for o in CAR.children if o.name.startswith('Torus')][0]
PAINT = bpy.data.materials['paint']
# x-ray toggle for the current-path diagram: mix the paint with transparency
_nt = PAINT.node_tree; _pb = [n for n in _nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; _po = [n for n in _nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
_tr = _nt.nodes.new('ShaderNodeBsdfTransparent'); XRAY = _nt.nodes.new('ShaderNodeMixShader'); XRAY.inputs[0].default_value = 0
_nt.links.new(_pb.outputs[0], XRAY.inputs[1]); _nt.links.new(_tr.outputs[0], XRAY.inputs[2]); _nt.links.new(XRAY.outputs[0], _po.inputs[0])
# driver's door panel (hinged at its front edge) for the exit
DOORP = kit.link(bpy.data.objects.new('doorpivot', None), CAR); DOORP.location = (-.83, .62, 0)
box('doorpanel', (0, -.5, .58), (.06, 1.0, .5), PAINT, .02, parent=DOORP)
box('doorwin', (0, -.48, 1.1), (.03, .78, .5), glass_mat('doorglass'), 0, parent=DOORP)
ink(DOORP)
# a phone for Mia (in her right hand), a hand-held 911 screen
PHONE = box('phone', (0, -.02, -.28), (.05, .015, .1), M('phonecase', (.05, .05, .06), .4), .005, parent=MP['arm_r'])
PSCR = box('pscreen', (0, -.03, -.28), (.04, .005, .085), ME('pscreenm', (.6, .85, 1), 4), 0, parent=MP['arm_r'])
PHONE.hide_render = PSCR.hide_render = True

# neighbors (extras) + a utility truck
EXC = [('beanie', (.75, .1, .1), (.2, .3, .6), None), ('curly', (.1, .07, .05), (.85, .5, .15), None), ('bob', (.85, .6, .3), (.3, .5, .35), (.95, .95, .95)),
       ('spiky', (.05, .05, .05), (.55, .55, .6), None), ('beanie', (.2, .4, .3), (.7, .2, .3), (.9, .9, .9)), ('curly', (.4, .2, .1), (.25, .25, .3), None)]
XS = []
for k, (hs, hc, sh, st) in enumerate(EXC):
    kit.CAST[f'n{k}'] = dict(hair=hs, hair_c=hc, shirt=sh, stripe=st, pants=random.choice(((.1, .12, .25), (.3, .25, .2), (.08, .08, .09))), voice='am_puck')
    r, P = kit.character(f'n{k}', (0, 0, -900), random.uniform(.92, 1.05)); ink(r); XS.append((r, P))
NSPOT = [(4.4, 6.6, 0), (5.5, 7.6, 0), (-4.0, 5.2, 0), (-4.8, 6.9, 0), (6.0, 3.6, 0), (-5.3, 2.6, 0)]   # x, y, yaw (face the car)
TRUCK = kit.link(bpy.data.objects.new('truck', None))
tw = M('truckw', (.92, .92, .9), .35, 0, .6); ty = M('trucky', (.95, .65, .05), .4)
box('tcab', (0, 2.2, .95), (1.9, 1.6, 1.4), tw, .08, parent=TRUCK); box('tbody', (0, -.6, .85), (2.0, 3.8, 1.2), tw, .05, parent=TRUCK)
box('tstripe', (0, -.6, .7), (2.02, 3.8, .14), ty, 0, parent=TRUCK); box('tglass', (0, 3.0, 1.25), (1.7, .04, .5), glass_mat('tglassm', (.4, .5, .6)), 0, parent=TRUCK)
box('boom', (0, -.5, 1.75), (.25, 3.4, .25), ty, .03, parent=TRUCK); box('bucket', (0, -2.4, 2.05), (.7, .7, .7), ty, .05, parent=TRUCK)
for x in (-.8, .8):
    for y in (1.9, -1.5): cyl('twheel', (x, y, .35), .35, .25, M('ttire', (.02, .02, .02), .8), rot=(0, math.pi / 2, 0), parent=TRUCK)
BEAC = ME('beacon', (1, .55, .05), 0)
for x in (-.6, .6): box('beac', (x, 2.0, 1.72), (.22, .22, .14), BEAC, .02, parent=TRUCK)
for x in (-.6, .6): box('thl', (x, 3.02, .75), (.3, .04, .16), ME('thlm', (1, .93, .8), 20), .01, parent=TRUCK)
_tl = bpy.data.lights.new('beaconL', 'POINT'); _tl.energy = 0; _tl.color = (1, .55, .1); _tl.shadow_soft_size = .3
BEACL = kit.link(bpy.data.objects.new('beaconL', _tl), TRUCK); BEACL.location = (0, 2.0, 2.2)
ink(TRUCK); TRUCK.location = (0, 0, -900)

PARKED = []
_pc = [(.1, .25, .55), (.85, .85, .82), (.15, .15, .17), (.2, .45, .3)]
for k, (x, y, yaw) in enumerate(((-1.6, 9.5, 180), (1.6, -9.0, 0), (-1.6, -14.0, 180), (1.6, 15.5, 0))):
    g = kit.link(bpy.data.objects.new(f'pcar{k}', None)); g.location = (x, y, 0); g.rotation_euler = (0, 0, math.radians(yaw))
    pm = M(f'ppaint{k}', _pc[k], .25, .2, 1)
    box('pb', (0, 0, .55), (1.6, 3.5, .55), pm, .12, parent=g); box('pc', (0, -.3, 1.05), (1.4, 1.8, .5), glass_mat(f'pglass{k}', (.35, .4, .5)), .1, parent=g)
    box('pr', (0, -.3, 1.31), (1.38, 1.6, .05), pm, .02, parent=g)
    for wx in (-.75, .75):
        for wy in (1.1, -1.1): cyl('pw', (wx, wy, .3), .3, .2, M('ptire', (.02, .02, .02), .8), rot=(0, math.pi / 2, 0), parent=g)
    box('pice', (0, -.3, 1.35), (1.3, 1.5, .03), icem, 0, parent=g)
    ink(g); PARKED.append(g)

# freezing rain: one tall slab of thin streaks that slides down each shot (motion blur stretches it)
rm = bpy.data.materials.new('rain'); nt, N, L = kit.nodes(rm); _o = N.new('ShaderNodeOutputMaterial'); _t = N.new('ShaderNodeBsdfTransparent'); _e = N.new('ShaderNodeEmission')
_e.inputs['Color'].default_value = (.75, .85, 1, 1); _e.inputs['Strength'].default_value = .7; L.new(_e.outputs[0], _o.inputs[0])
bm = bmesh.new(); rr = random.Random(5)
for k in range(5200):
    x, y, z = rr.uniform(-16, 16), rr.uniform(-18, 20), rr.uniform(0, 44); l = rr.uniform(.12, .22); w = .006
    vs = [bm.verts.new((x - w, y, z)), bm.verts.new((x + w, y, z)), bm.verts.new((x + w, y + .002, z + l)), bm.verts.new((x - w, y + .002, z + l))]
    bm.faces.new(vs)
    vs = [bm.verts.new((x, y - w, z)), bm.verts.new((x, y + w, z)), bm.verts.new((x, y + w, z + l)), bm.verts.new((x, y - w, z + l))]
    bm.faces.new(vs)
_rme = bpy.data.meshes.new('rain'); bm.to_mesh(_rme); bm.free(); RAIN = kit.link(bpy.data.objects.new('rain', _rme)); RAIN.data.materials.append(rm)
RAIN.visible_shadow = False; RAIN.visible_diffuse = False; RAIN.visible_glossy = False

# contact flash + sparks (impact only), smoke + under-hood fire glow
_fx = bpy.data.lights.new('arcflash', 'POINT'); _fx.energy = 0; _fx.color = (.6, .8, 1); _fx.shadow_soft_size = .1
FLASH = kit.link(bpy.data.objects.new('arcflash', _fx)); FLASH.location = DRAPE[5]
spm = ME('spark', (.75, .9, 1), 60)
ARCM = ME('arcglow', (.55, .8, 1), 0)
bpy.ops.mesh.primitive_ico_sphere_add(radius=.09, subdivisions=3, location=DRAPE[5]); ARC = bpy.context.object; ARC.data.materials.append(ARCM); ARC.visible_shadow = False
SPARKS = []
for k in range(26):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=.011, subdivisions=1, location=(0, 0, -900)); s = bpy.context.object; s.data.materials.append(spm); s.visible_shadow = False; SPARKS.append(s)
smk = bpy.data.materials.new('smoke'); nt, N, L = kit.nodes(smk); _o = N.new('ShaderNodeOutputMaterial'); _vs = N.new('ShaderNodeVolumePrincipled')
_vs.inputs['Color'].default_value = (.3, .3, .32, 1); _vs.inputs['Emission Strength'].default_value = .06; _vs.inputs['Emission Color'].default_value = (1, .45, .18, 1); _vs.inputs['Density'].default_value = 1.0; _nz = N.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = 7.0; _nz.inputs['Detail'].default_value = 8; _nz.inputs['Roughness'].default_value = .65
_mr = N.new('ShaderNodeMapRange'); _mr.inputs['From Min'].default_value = .5; _mr.inputs['From Max'].default_value = .75; _mr.inputs['To Max'].default_value = 2.5
L.new(_nz.outputs['Fac'], _mr.inputs[0]); L.new(_mr.outputs[0], _vs.inputs['Density']); L.new(_vs.outputs[0], _o.inputs['Volume'])
PUFFS = []
for k in range(7):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=.35, subdivisions=3, location=(0, 0, -900)); p = bpy.context.object; p.data.materials.append(smk); PUFFS.append(p)
_fg = bpy.data.lights.new('fireglow', 'POINT'); _fg.energy = 0; _fg.color = (1, .45, .12); _fg.shadow_soft_size = .3
FIRE = kit.link(bpy.data.objects.new('fireglow', _fg), CAR); FIRE.location = (0, 1.25, .7)

# ground-voltage rings (illustration) + current path tubes (illustration)
RINGS = []
for k in range(5):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=.035, major_segments=96, minor_segments=6, location=(0, 0, -900)); r = bpy.context.object
    m = ME(f'ringm{k}', (.35, .75, 1), 0); r.data.materials.append(m); r.scale = (1, 1, .3); r.visible_shadow = False; RINGS.append((r, m))
GC = Vector((DRAPE[11][0], DRAPE[11][1], .05))   # where the line lies on the road
PATHM = ME('pathm', (.35, .8, 1), 0); PATHR = ME('pathr', (1, .2, .1), 0)
def tube(nm, pts, r, mat, parent=None):
    o = wire(nm, pts, r, mat); o.visible_shadow = False
    if parent: o.parent = parent
    o.location = (0, 0, -900) if parent is None else o.location; return o
# current: line -> hood -> body -> 4 tires -> ground (car-local coordinates, parented to the car)
CURR = [tube('cur0', [(.55, 1.3, .9), (.6, 1.0, .75), (.65, .4, .55), (.74, -1.1, .4), (.74, -1.1, .02)], .045, PATHM, CAR),
        tube('cur1', [(.6, 1.0, .75), (.7, 1.1, .5), (.74, 1.1, .02)], .045, PATHM, CAR),
        tube('cur2', [(.65, .4, .55), (-.6, .5, .55), (-.74, 1.1, .3), (-.74, 1.1, .02)], .045, PATHM, CAR),
        tube('cur3', [(-.6, .5, .55), (-.7, -.6, .5), (-.74, -1.1, .3), (-.74, -1.1, .02)], .045, PATHM, CAR)]
for c in CURR: c.hide_render = True
GLOWD = []
for k, (x, y) in enumerate(((.74, 1.1), (-.74, 1.1), (.74, -1.1), (-.74, -1.1))):
    bpy.ops.mesh.primitive_circle_add(vertices=40, radius=.45, fill_type='TRIFAN', location=(CX + x, CY + y, .012)); d = bpy.context.object
    gm = bpy.data.materials.new(f'gd{k}'); nt, N, L = kit.nodes(gm); _o = N.new('ShaderNodeOutputMaterial'); _e = N.new('ShaderNodeEmission'); _e.inputs['Color'].default_value = (.35, .75, 1, 1)
    _g = N.new('ShaderNodeTexGradient'); _g.gradient_type = 'SPHERICAL'; _tc = N.new('ShaderNodeTexCoord'); L.new(_tc.outputs['Object'], _g.inputs[0])
    _mp = N.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value = (2.2, 2.2, 2.2); L.new(_tc.outputs['Object'], _mp.inputs[0]); L.new(_mp.outputs[0], _g.inputs[0])
    _m = N.new('ShaderNodeMath'); _m.operation = 'MULTIPLY'; _m.inputs[1].default_value = 0; L.new(_g.outputs['Fac'], _m.inputs[0]); L.new(_m.outputs[0], _e.inputs['Strength'])
    _t = N.new('ShaderNodeBsdfTransparent'); _a = N.new('ShaderNodeAddShader'); L.new(_e.outputs[0], _a.inputs[0]); L.new(_t.outputs[0], _a.inputs[1]); L.new(_a.outputs[0], _o.inputs[0])
    d.data.materials.append(gm); d.visible_shadow = False; GLOWD.append((d, _m))
# the "what if" path through Leo (red), built in world space for the ghost shot
GHOSTP = tube('ghostpath', [(CX - .8, .1, .75), (CX - 1.0, .05, .62), (CX - 1.15, .05, .55), (CX - 1.2, .02, .35), (CX - 1.22, -.05, .15), (CX - 1.25, -.08, .02)], .05, PATHR)
GHOSTP.location = (0, 0, -900)

def merge_static():
    keep = set()
    for r in [CAR, TRUCK, LIMBP, RAIN, ARC, TIP, GHOSTP] + PUFFS + SPARKS + [r for r, _ in RINGS] + [d for d, _ in GLOWD] + [r for r, _ in XS]:
        keep.add(r); keep.update(r.children_recursive)
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o not in keep and o.name in sc.objects]
    bpy.context.view_layer.update()
    for o in obs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    for o in obs:   # apply modifiers (bevels) so the join keeps them
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            try: bpy.ops.object.modifier_apply(modifier=m.name)
            except Exception: pass
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); print('merged', len(obs), flush=True)
merge_static()

def bake_modifiers():
    """apply every modifier once (subdivision on the cast, bevels on the car) so nothing is re-evaluated per frame"""
    n = 0
    for o in list(sc.objects):
        if o.type != 'MESH' or not o.modifiers or o.data.shape_keys: continue
        if o.data.users > 1: o.data = o.data.copy()
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            if m.type == 'SUBSURF': m.levels = min(m.levels, 1); m.render_levels = min(m.render_levels, 1)
            try: bpy.ops.object.modifier_apply(modifier=m.name); n += 1
            except Exception as e: print('mod fail', o.name, m.name, e)
    print('baked modifiers', n, flush=True)
bake_modifiers()
def dedupe_materials():
    """merge simple single-Principled materials with identical settings (fewer shaders to compile every frame)"""
    canon = {}; remap = {}
    for m in list(bpy.data.materials):
        if not m.node_tree: continue
        ns = [n for n in m.node_tree.nodes]
        if len(ns) != 2 or not any(n.type == 'BSDF_PRINCIPLED' for n in ns): continue
        b = [n for n in ns if n.type == 'BSDF_PRINCIPLED'][0]
        if any(i.is_linked for i in b.inputs): continue
        sig = tuple(round(v, 3) for nm in ('Base Color', 'Roughness', 'Metallic', 'Coat Weight', 'Emission Color', 'Emission Strength', 'Transmission Weight', 'Alpha')
                    for v in (list(b.inputs[nm].default_value) if hasattr(b.inputs[nm].default_value, '__len__') else [b.inputs[nm].default_value]))
        if sig in canon: remap[m] = canon[sig]
        else: canon[sig] = m
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE'):
            for sl in o.material_slots:
                if sl.material in remap: sl.material = remap[sl.material]
    print('materials merged', len(remap), 'kept', len(bpy.data.materials) - len(remap), flush=True)
dedupe_materials()

# ------------------------------------------------------------------ cheap night air (distance fog in every material)
def add_haze(k=.012, skip=('rain', 'smoke', 'ring', 'path', 'gd', 'spark', 'winlit', 'plamp', 'beacon', 'sodium', 'hlm', 'tlm', 'thlm', 'pscreen', 'endglow', 'arcglow', 'yline', 'gauge', 'cscreen')):
    for m in bpy.data.materials:
        if not m.use_nodes or any(m.name.startswith(sk) for sk in skip): continue
        N, L = m.node_tree.nodes, m.node_tree.links
        outs = [n for n in N if n.type == 'OUTPUT_MATERIAL']
        if not outs or not outs[0].inputs['Surface'].links: continue
        out = outs[0]; src = out.inputs['Surface'].links[0].from_socket
        cd = N.new('ShaderNodeCameraData'); ex = N.new('ShaderNodeMath'); ex.operation = 'MULTIPLY'; ex.inputs[1].default_value = -k
        L.new(cd.outputs['View Distance'], ex.inputs[0]); e2 = N.new('ShaderNodeMath'); e2.operation = 'EXPONENT'; L.new(ex.outputs[0], e2.inputs[0])
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(e2.outputs[0], inv.inputs[1])
        cl_ = N.new('ShaderNodeMath'); cl_.operation = 'MINIMUM'; cl_.inputs[1].default_value = .8; L.new(inv.outputs[0], cl_.inputs[0])
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (.09, .13, .22, 1); em.inputs['Strength'].default_value = 1.0
        mx = N.new('ShaderNodeMixShader'); L.new(cl_.outputs[0], mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs['Surface'])
add_haze()
for _m in bpy.data.materials:
    try: _m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    if _m.node_tree:
        for _n in _m.node_tree.nodes:
            if _n.type == 'BSDF_PRINCIPLED': _n.inputs['Subsurface Weight'].default_value = 0.0

# ------------------------------------------------------------------ animation helpers
FAR = Vector((0, 0, -900))
def camk(f, loc, look, lens=None, interp='BEZIER'):
    key(CAM, 'location', f, Vector(loc), interp); key(CT, 'location', f, Vector(look), interp)
    if lens: key(CAM.data, 'lens', f, lens)
def handheld(f0, f1, amp=.02, rate=.35):
    if not (CT.animation_data and CT.animation_data.action): return
    for fc in all_fc(CT.animation_data.action):
        ax = fc.array_index
        for f in range(f0, f1 + 1, 3):
            v = fc.evaluate(f); fc.keyframe_points.insert(f, v + amp * math.sin(f * rate + ax * 2.1) + amp * .5 * math.sin(f * rate * 2.3 + ax))
def shake(f0, f1, amp=.05):
    for fc in all_fc(CAM.animation_data.action if CAM.animation_data else None):
        ax = fc.array_index
        if fc.data_path != 'location': continue
        for k, f in enumerate(range(f0, f1 + 1, 1)):
            v = fc.evaluate(f); fc.keyframe_points.insert(f, v + amp * (1 - k / max(1, f1 - f0)) * math.sin(k * 2.7 + ax * 1.9))
def dof(fstop, target=None, dist=None):
    CAM.data.dof.use_dof = fstop is not None
    if fstop:
        CAM.data.dof.aperture_fstop = fstop
        if target is not None: CAM.data.dof.focus_object = target; CAM.data.dof.focus_distance = 0
        else: CAM.data.dof.focus_object = None; CAM.data.dof.focus_distance = dist or 5
def expr(P, f, e):
    kit.set_expr(P, f, e); ad = P['face_mat'].node_tree.animation_data
    for fc in all_fc(ad.action if ad else None):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
def rain(f0, f1, speed=.34):
    key(RAIN, 'location', f0, Vector((CAM.location.x * 0, 0, -2)), 'LINEAR'); key(RAIN, 'location', f1 + 2, Vector((0, 0, -2 - speed * (f1 + 2 - f0))), 'LINEAR')
def wire_state(f, whip, down, interp='BEZIER'):
    KEYS['whip'].value = whip; KEYS['whip'].keyframe_insert('value', frame=f); KEYS['down'].value = down; KEYS['down'].keyframe_insert('value', frame=f)
    ad = DOWN.data.shape_keys.animation_data
    for fc in all_fc(ad.action if ad else None):
        for kp in fc.keyframe_points:
            if kp.co[0] == f: kp.interpolation = interp
def fall(f_hit):
    """the broken line swings down and slaps onto the hood at f_hit (small bounce), then lies still"""
    wire_state(f_hit - 9, 0.0, 0.0); wire_state(f_hit - 5, 1.0, 0.0); wire_state(f_hit, 0.0, 1.0, 'LINEAR')
    wire_state(f_hit + 3, 0.0, .9); wire_state(f_hit + 6, 0.0, 1.0)
    key(TIP, 'location', f_hit - 9, Vector(SP0[-1])); key(TIP, 'location', f_hit - 5, Vector(SP0[-1]).lerp(Vector(DRAPE[-1]), .55) + Vector((0, 0, .3)))
    key(TIP, 'location', f_hit, Vector(DRAPE[-1]))
    fl = FLASH.data
    key(fl, 'energy', f_hit - 1, 0.0, 'CONSTANT'); key(fl, 'energy', f_hit, 3200.0, 'LINEAR'); key(fl, 'energy', f_hit + 2, 1400.0, 'LINEAR'); key(fl, 'energy', f_hit + 6, 0.0)
    e = ARCM.node_tree.nodes['Emission'].inputs['Strength']
    for f, v in ((f_hit - 1, 0), (f_hit, 300), (f_hit + 2, 120), (f_hit + 4, 30), (f_hit + 7, 0)): e.default_value = v; e.keyframe_insert('default_value', frame=f)
    key(ARC, 'scale', f_hit, (1.6, 1.6, 1.6), 'LINEAR'); key(ARC, 'scale', f_hit + 6, (.4, .4, .4))
    r = random.Random(3); p = Vector(DRAPE[5])
    for s in SPARKS:
        key(s, 'location', f_hit - 1, FAR, 'CONSTANT'); v = Vector((r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(1, 4.5)))
        for k in range(0, 16, 2):
            t = k / FPS; key(s, 'location', f_hit + k, p + v * t + Vector((0, 0, -4.9 * t * t)), 'LINEAR')
        key(s, 'location', f_hit + 16, FAR, 'CONSTANT')
def wire_down(f): wire_state(f, 0.0, 1.0); key(TIP, 'location', f, Vector(DRAPE[-1]))
def wire_up(f): wire_state(f, 0.0, 0.0); key(TIP, 'location', f, Vector(SP0[-1]))
def limb_rest(f, broken):
    key(LIMBP, 'rotation_euler', f, (0, math.radians(58) if broken else 0, 0)); key(LIMBP, 'location', f, Vector((5.6, -2.6, .9 if broken else 4.6)))
def limb_snap(f0, f1):
    key(LIMBP, 'rotation_euler', f0, (0, 0, 0)); key(LIMBP, 'location', f0, Vector((5.6, -2.6, 4.6)))
    key(LIMBP, 'rotation_euler', f0 + 3, (0, math.radians(8), 0)); key(LIMBP, 'rotation_euler', f1, (0, math.radians(58), 0), 'LINEAR')
    key(LIMBP, 'location', f1, Vector((5.6, -2.6, .9)), 'LINEAR')
def walk(r, P, f0, f1, p0, p1, speed=1.0, ph=0.0, stride=35):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; yaw = math.atan2(dx, -dy)
    for f in range(f0, f1 + 1, 2):
        u = (f - f0) / max(1, f1 - f0); s = math.sin((f - f0) * .45 * speed + ph)
        key(r, 'location', f, Vector((p0[0] + dx * u, p0[1] + dy * u, .13 + abs(math.cos((f - f0) * .45 * speed + ph)) * .03)), 'LINEAR')
        key(r, 'rotation_euler', f, (0, 0, yaw), 'LINEAR')
        key(P['leg_l'], 'rotation_euler', f, (math.radians(stride * s), 0, 0)); key(P['leg_r'], 'rotation_euler', f, (math.radians(-stride * s), 0, 0))
        key(P['arm_l'], 'rotation_euler', f, (math.radians(-30 * s), math.radians(-12), 0)); key(P['arm_r'], 'rotation_euler', f, (math.radians(30 * s), math.radians(12), 0))
def idle(r, P, f0, f1, ph=0.0):
    for f in range(f0, f1 + 1, 6):
        s = math.sin((f - f0) * .12 + ph)
        key(P['arm_l'], 'rotation_euler', f, (math.radians(4 * s), math.radians(-12), 0)); key(P['arm_r'], 'rotation_euler', f, (math.radians(-4 * s), math.radians(12), 0))
        key(P['head'], 'rotation_euler', f, (0, math.radians(3 * s), math.radians(-90 + 6 * s)))
def neighbors(f0, f1, n=6, back=False, phone=(1,)):
    for k, (r, P) in enumerate(XS[:n]):
        x, y, yaw = NSPOT[k]; yaw = math.degrees(math.atan2(CX - x, -(1.0 - y))); r.location = (x, y, .13); r.rotation_euler = (0, 0, math.radians(yaw)); r.keyframe_insert('location', frame=f0); r.keyframe_insert('rotation_euler', frame=f0)
        expr(P, f0, random.choice(('worried', 'surprised', 'scared')))
        if back:
            d = Vector((x - CX, y - 2, 0)).normalized() * 1.4
            walk(r, P, f0 + 3 + k * 2, f1, (x, y), (x + d.x, y + d.y), .9, k, 25)
            key(r, 'rotation_euler', f1, (0, 0, math.radians(yaw)))
        else: idle(r, P, f0, f1, k)
        if k in phone: key(P['arm_r'], 'rotation_euler', f0, (math.radians(-95), 0, math.radians(-20)))
def cross_arms(P, f):
    key(P['arm_l'], 'rotation_euler', f, (math.radians(-80), 0, math.radians(55))); key(P['arm_r'], 'rotation_euler', f, (math.radians(-72), 0, math.radians(-55)))
def stand_leo(f, loc, yaw):
    key(LEO, 'location', f, Vector(loc)); key(LEO, 'rotation_euler', f, (0, 0, math.radians(yaw)))
    key(LP['leg_l'], 'rotation_euler', f, (0, 0, 0)); key(LP['leg_r'], 'rotation_euler', f, (0, 0, 0))
def shuffle(r, P, f0, f1, p0, p1, yaw, z=0.0):
    """tiny steps, feet always together: the whole body slides in short pulses with a little sway"""
    n = f1 - f0
    for k, f in enumerate(range(f0, f1 + 1, 2)):
        u = (f - f0) / max(1, n); pulse = (k % 3) / 3.0
        x = p0[0] + (p1[0] - p0[0]) * (u - .02 * pulse); y = p0[1] + (p1[1] - p0[1]) * (u - .02 * pulse)
        key(r, 'location', f, Vector((x, y, z + .01 * (k % 2))), 'LINEAR'); key(r, 'rotation_euler', f, (0, math.radians(3 * math.sin(k * 1.3)), math.radians(yaw)), 'LINEAR')
        key(P['leg_l'], 'rotation_euler', f, (math.radians(6 * (k % 2)), 0, 0)); key(P['leg_r'], 'rotation_euler', f, (math.radians(6 * ((k + 1) % 2)), 0, 0))
def door(f, ang): key(DOORP, 'rotation_euler', f, (0, 0, math.radians(-ang)))
def rings(f0, f1, strength=14):
    for k, (r, m) in enumerate(RINGS):
        e = m.node_tree.nodes['Emission'].inputs['Strength'] if 'Emission' in m.node_tree.nodes else None
        r.location = GC; r.keyframe_insert('location', frame=f0)
        per = 26; off = k * per / len(RINGS)
        for f in range(f0, f1 + 1, 2):
            ph = ((f - f0 + off) % per) / per; s = .3 + 5.0 * ph
            key(r, 'scale', f, (s, s, .3), 'LINEAR')
            if e is not None: e.default_value = strength * (1 - ph) ** 1.5; e.keyframe_insert('default_value', frame=f)
def smoke(f0, f1, start=0.0):
    """looping puffs that keep curling up off the hood for the whole shot"""
    r = random.Random(8); base = Vector((CX, 1.2, .95)); life = 44
    for k, p in enumerate(PUFFS):
        a = base + Vector((r.uniform(-.5, .5), r.uniform(-.35, .35), 0)); b = a + Vector((r.uniform(-.2, .5), r.uniform(-.5, .1), 1.5 + r.uniform(0, .5)))
        prev = None
        for f in range(f0, f1 + 3, 2):
            age = (((f - f0) + k * 7 + int(start * 24)) % life) / life
            interp = 'CONSTANT' if prev is not None and age < prev else 'LINEAR'
            key(p, 'location', f, a.lerp(b, age), interp); sc_ = .25 + 1.1 * age; key(p, 'scale', f, (sc_, sc_, sc_ * 1.2), interp); prev = age
    fl = FIRE.data
    for k, f in enumerate(range(f0, f1 + 1, 2)): key(fl, 'energy', f, 60 + 40 * abs(math.sin(k * 1.7)) + 20 * math.sin(k * 3.1), 'LINEAR')
def beacons(f0, f1):
    e = BEAC.node_tree.nodes['Emission'].inputs['Strength']
    for f in range(f0, f1 + 1, 6):
        on = (f // 6) % 2 == 0; e.default_value = 40 if on else 2; e.keyframe_insert('default_value', frame=f); key(BEACL.data, 'energy', f, 220 if on else 10, 'CONSTANT')
    for fc in all_fc(BEAC.node_tree.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
def current(f0, f1, on=True):
    for c in CURR: c.hide_render = not on
    e = PATHM.node_tree.nodes['Emission'].inputs['Strength']
    for k, f in enumerate(range(f0, f1 + 1, 2)): e.default_value = 40 + 15 * math.sin(k * 1.4); e.keyframe_insert('default_value', frame=f)
    for d, m in GLOWD:
        for k, f in enumerate(range(f0, f1 + 1, 2)): m.inputs[1].default_value = 7 + 4 * math.sin(k * 1.1 + d.location.x); m.inputs[1].keyframe_insert('default_value', frame=f)

ACTORS = [TRUCK, GHOSTP, TIP] + SPARKS + PUFFS + [r for r, _ in RINGS] + [r for r, _ in XS]
def reset_state():
    for o in ACTORS + [CAM, CT, CAM.data, RAIN, LIMBP, LEO, MIA, DOORP, SW, FLASH.data, FIRE.data, BEACL.data, DOWN.data.shape_keys]: clear_anim(o)
    ARCM.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0; clear_anim(ARC)
    for nt_ in [m.node_tree for m in (PATHM, PATHR, BEAC, ENDGLOW, ARCM) + tuple(m for _, m in RINGS)] + [PAINT.node_tree] + [d.data.materials[0].node_tree for d, _ in GLOWD]:
        if nt_.animation_data: nt_.animation_data_clear()
    for P in (LP, MP) + tuple(P for _, P in XS):
        for p in ('arm_l', 'arm_r', 'leg_l', 'leg_r', 'head'): clear_anim(P[p])
        if P['face_mat'].node_tree.animation_data: P['face_mat'].node_tree.animation_data_clear()
    for r, P in XS:
        r.location = FAR
        for p in ('leg_l', 'leg_r'): P[p].rotation_euler = (0, 0, 0)
        P['arm_l'].rotation_euler = (0, math.radians(-12), 0); P['arm_r'].rotation_euler = (0, math.radians(12), 0); P['head'].rotation_euler = (0, 0, math.radians(-90))
    for o in ACTORS: o.location = FAR
    TIP.location = DRAPE[-1]
    LEO.location = (-.38, .02, .3); LEO.rotation_euler = (0, 0, math.pi); MIA.location = (.38, .02, .3); MIA.rotation_euler = (0, 0, math.pi)
    for P in (LP, MP):
        P['leg_l'].rotation_euler = P['leg_r'].rotation_euler = (math.radians(-90), 0, 0); P['head'].rotation_euler = (0, 0, math.radians(-90))
    LP['arm_l'].rotation_euler = (math.radians(-75), 0, math.radians(-12)); LP['arm_r'].rotation_euler = (math.radians(-75), 0, math.radians(12))
    MP['arm_l'].rotation_euler = (0, math.radians(-12), 0); MP['arm_r'].rotation_euler = (0, math.radians(12), 0)
    expr(LP, 1, 'scared'); expr(MP, 1, 'worried')
    KEYS['down'].value = 1.0; KEYS['whip'].value = 0.0; INTACT.hide_render = True; DOWN.hide_render = False
    LIMBP.location = (5.6, -2.6, .9); LIMBP.rotation_euler = (0, math.radians(58), 0)
    DOORP.rotation_euler = (0, 0, 0); FLASH.data.energy = 0; FIRE.data.energy = 0; BEACL.data.energy = 0
    BEAC.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0
    for c in CURR: c.hide_render = True
    for d, m in GLOWD: m.inputs[1].default_value = 0
    XRAY.inputs[0].default_value = 0; PHONE.hide_render = PSCR.hide_render = True
    CAM.data.lens = 30; CAM.data.dof.use_dof = False; _fl.energy = 40; RAIN.location = (0, 0, -2)
    for (_, m) in RINGS: m.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0

SHOTS = []
def shot(name, line, t0, t1):
    def deco(fn): SHOTS.append((name, line, t0, t1, fn)); return fn
    return deco
def T(line): return DURS[line] + .4
def out_of_car():
    for o in (LEO, MIA): mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
def L2W(p): return Vector((CX + p[0], CY + p[1], p[2]))   # car-local -> world (car is not rotated)

# =================================================================== SHOTS
@shot('0a', 0, -XF, 1.3)
def s0a(f0, f1):   # HOOK: low at the front bumper, the line whips down and slaps the hood in a blue-white flash, Leo's face behind the glass
    fall(f0); expr(LP, f0, 'scared'); expr(MP, f0, 'surprised'); expr(MP, f0 + 10, 'scared')
    key(LP['head'], 'rotation_euler', f0, (0, 0, math.radians(-90))); key(LP['head'], 'rotation_euler', f0 + 8, (math.radians(-12), 0, math.radians(-90)))
    camk(f0, L2W((-.1, 2.2, 1.12)), L2W((-.3, .0, 1.02)), 25); camk(f1, L2W((-.18, 1.85, 1.1)), L2W((-.32, .0, 1.0)), 25)
    shake(f0, f0 + 14, .045); dof(4.0, LP['head']); rain(f0, f1); return CAM
@shot('0b', 0, 1.3, T(0))
def s0b(f0, f1):   # inside: Leo + Mia recoil from the windshield, blue light fading, the wire lying across the hood beyond the glass
    wire_down(f0); expr(LP, f0, 'scared'); expr(MP, f0, 'scared')
    key(LEO, 'location', f0, Vector((-.38, .02, .3))); key(LEO, 'location', f0 + 8, Vector((-.38, -.08, .3)))
    key(MIA, 'location', f0, Vector((.38, .02, .3))); key(MIA, 'location', f0 + 8, Vector((.42, -.07, .3)))
    key(FLASH.data, 'energy', f0, 500.0); key(FLASH.data, 'energy', f0 + 10, 0.0)
    camk(f0, L2W((-1.55, .75, 1.2)), L2W((.15, -.05, 1.0)), 24); camk(f1, L2W((-1.35, .6, 1.17)), L2W((.15, -.05, 1.0)), 24)
    dof(3.0, LP['head']); handheld(f0, f1, .01, .9); rain(f0, f1); return CAM

@shot('1a', 1, -XF, 2.0)
def s1a(f0, f1):   # wide crane down the frozen street: freezing rain, glazed trees, the broken limb, the line draped over the red car
    wire_down(f0); neighbors(f0, f1, 4)
    camk(f0, (-2.0, -9.5, 5.2), (1.9, 1.8, 1.0), 24); camk(f1, (-1.2, -7.4, 3.1), (1.8, 1.8, .9), 24); rain(f0, f1); return CAM
@shot('1b', 1, 2.0, T(1))
def s1b(f0, f1):   # macro: the iced wire at the pole, icicles hanging off it, rain streaking past; slow push along the wire
    wire_down(f0)
    camk(f0, (WX[0] - 1.6, 3.6, 4.9), (WX[0] - .2, 4.6, 5.7), 40); camk(f1, (WX[0] - 1.25, 4.0, 5.05), (WX[0] - .1, 4.9, 5.9), 40)
    dof(2.8, None, 1.6); rain(f0, f1); return CAM

@shot('2a', 2, -XF, T(2))
def s2(f0, f1):   # Leo turns to the door, hand reaching for the handle, talking
    wire_down(f0); expr(LP, f0, 'worried'); expr(LP, f0 + 12, 'angry'); kit.talk(LP, f0 + 4, f1 - 6, 8); expr(MP, f0, 'scared')
    key(LP['arm_l'], 'rotation_euler', f0, (math.radians(-75), 0, math.radians(-12))); key(LP['arm_l'], 'rotation_euler', f0 + 16, (math.radians(-60), 0, math.radians(-70)))
    key(LEO, 'rotation_euler', f0, (0, 0, math.pi)); key(LEO, 'rotation_euler', f0 + 14, (0, 0, math.pi + math.radians(35)))
    camk(f0, L2W((.35, .85, 1.15)), L2W((-.4, .0, 1.0)), 32); camk(f1, L2W((.3, .7, 1.12)), L2W((-.45, -.05, .95)), 32)
    dof(2.2, LP['head']); handheld(f0, f1, .006); rain(f0, f1); return CAM

@shot('3a', 3, -XF, 1.9)
def s3a(f0, f1):   # the silent line on the wet road: no sparks, just rain ticking on it; low dolly along it
    wire_down(f0)
    camk(f0, L2W((-.6, 2.4, .55)), L2W((.6, 3.9, .0)), 24); camk(f1, L2W((-.45, 2.6, .45)), L2W((.7, 3.9, .0)), 24); dof(3.0, TIP); rain(f0, f1); return CAM
@shot('3b', 3, 1.9, T(3))
def s3b(f0, f1):   # Leo's hand freezes an inch from the handle (outside view through the side glass)
    wire_down(f0); expr(LP, f0, 'scared')
    key(LEO, 'rotation_euler', f0, (0, 0, math.pi + math.radians(35))); key(LP['arm_l'], 'rotation_euler', f0, (math.radians(-60), 0, math.radians(-70)))
    key(LP['arm_l'], 'rotation_euler', f0 + 14, (math.radians(-55), 0, math.radians(-40)))
    camk(f0, L2W((-1.9, .9, 1.25)), L2W((-.5, -.05, 1.0)), 30); camk(f1, L2W((-1.7, .6, 1.2)), L2W((-.5, -.05, 1.0)), 30)
    dof(2.6, LP['head']); rain(f0, f1); return CAM

@shot('4a', 4, -XF, T(4))
def s4(f0, f1):   # Mia grabs Leo's arm: "stay in the car!" (two-shot from the back seat)
    wire_down(f0); expr(MP, f0, 'angry'); kit.talk(MP, f0 + 3, f1 - 4, 10); expr(LP, f0, 'scared')
    key(MP['arm_l'], 'rotation_euler', f0, (0, math.radians(-12), 0)); key(MP['arm_l'], 'rotation_euler', f0 + 8, (math.radians(-80), 0, math.radians(-60)))
    key(MIA, 'rotation_euler', f0, (0, 0, math.pi)); key(MIA, 'rotation_euler', f0 + 8, (0, 0, math.pi - math.radians(6)))
    key(LEO, 'rotation_euler', f0, (0, 0, math.pi + math.radians(35))); key(LEO, 'rotation_euler', f0 + 12, (0, 0, math.pi - math.radians(15)))
    camk(f0, L2W((.02, .7, 1.33)), L2W((0, -.15, 1.0)), 15); camk(f1, L2W((.0, .66, 1.31)), L2W((0, -.15, 1.0)), 15)
    dof(2.2, MP['head']); handheld(f0, f1, .006); rain(f0, f1); return CAM

@shot('5a', 5, -XF, T(5))
def s5(f0, f1):   # illustration: rings of voltage ripple out over the wet road from where the line touches it; crane down from above
    wire_down(f0); rings(f0, f1)
    camk(f0, (GC.x - 1.0, GC.y - 6.5, 9.5), (GC.x - .6, GC.y - .6, 0), 24); camk(f1, (GC.x - 1.8, GC.y - 5.2, 6.0), (GC.x - .8, GC.y - .9, 0), 24)
    rain(f0, f1); return CAM

@shot('6a', 6, -XF, T(6))
def s6(f0, f1):   # what-if ghost: Leo with a hand on the car and a foot on the road; a red path lights up through his body
    wire_down(f0); GHOSTP.location = (0, 0, 0)
    LEO.parent = None; LEO.location = (CX - 1.25, .05, .02); LEO.rotation_euler = (0, 0, math.radians(-90)); LEO.keyframe_insert('location', frame=f0)
    LP['leg_l'].rotation_euler = (math.radians(-25), 0, 0); LP['leg_r'].rotation_euler = (0, 0, 0); LP['leg_l'].keyframe_insert('rotation_euler', frame=f0); LP['leg_r'].keyframe_insert('rotation_euler', frame=f0)
    key(LP['arm_r'], 'rotation_euler', f0, (0, math.radians(70), 0)); expr(LP, f0, 'neutral'); expr(LP, f0 + 18, 'scared')
    e = PATHR.node_tree.nodes['Emission'].inputs['Strength']
    for k, f in enumerate(range(f0, f1 + 1, 2)): e.default_value = 0 if f < f0 + 14 else 45 + 15 * math.sin(k * 1.6); e.keyframe_insert('default_value', frame=f)
    camk(f0, (CX - 3.6, -1.6, 1.0), (CX - 1.1, .1, .5), 28); camk(f1, (CX - 3.1, -1.2, .9), (CX - 1.1, .1, .5), 28)
    shake(f0 + 14, f0 + 24, .025); rain(f0, f1); return CAM

@shot('7a', 7, -XF, 2.1)
def s7a(f0, f1):   # Mia on the phone, its screen lighting her face; Leo leaning on the horn
    wire_down(f0); PHONE.hide_render = PSCR.hide_render = False; expr(MP, f0, 'worried'); kit.talk(MP, f0 + 2, f1, 6)
    key(MP['arm_r'], 'rotation_euler', f0, (math.radians(-150), 0, math.radians(-30)))
    key(LP['arm_r'], 'rotation_euler', f0, (math.radians(-80), 0, math.radians(-25))); expr(LP, f0, 'scared')
    camk(f0, L2W((.12, .66, 1.28)), L2W((.4, .0, 1.05)), 20); camk(f1, L2W((.15, .62, 1.26)), L2W((.4, .0, 1.05)), 20)
    dof(2.0, MP['head']); handheld(f0, f1, .006); rain(f0, f1); return CAM
@shot('7b', 7, 2.1, T(7))
def s7b(f0, f1):   # neighbors on the sidewalk step back from the car, the headlights flashing with the horn
    wire_down(f0); neighbors(f0, f1, 6, back=True)
    hl = [bpy.data.lights[n] for n in bpy.data.lights.keys() if n.startswith('beam')]
    for f in range(f0, f1 + 1, 8):
        for l in hl: key(l, 'energy', f, 1600.0 if (f // 8) % 2 == 0 else 500.0, 'CONSTANT')
    camk(f0, (CX + 4.6, 11.5, 1.7), (CX - .6, 3.0, .7), 24); camk(f1, (CX + 4.0, 10.6, 1.6), (CX - .6, 3.2, .7), 24); rain(f0, f1); return CAM

@shot('8a', 8, -XF, T(8))
def s8(f0, f1):   # smoke curls out from under the hood, an orange glow beneath; push in low over the hood toward the windshield
    wire_down(f0); smoke(f0, f1, .3); expr(LP, f0, 'scared'); expr(MP, f0, 'scared')
    camk(f0, L2W((1.5, 4.6, 1.5)), L2W((0, .7, 1.1)), 26); camk(f1, L2W((1.1, 3.9, 1.4)), L2W((0, .6, 1.1)), 26); rain(f0, f1); return CAM

@shot('9a', 9, -XF, 2.3)
def s9a(f0, f1):   # the driver's door swings open (away from the line); Leo stands up on the sill, crosses his arms
    wire_down(f0); smoke(f0, f1, 1.3); door(f0, 0); door(f0 + 10, 62); expr(LP, f0, 'worried')
    LEO.location = (-.6, .05, .3); LEO.rotation_euler = (0, 0, math.radians(-90)); LEO.keyframe_insert('location', frame=f0); LEO.keyframe_insert('rotation_euler', frame=f0)
    stand_leo(f0 + 10, (-1.02, .05, .32), -90); cross_arms(LP, f0 + 22)
    camk(f0, L2W((-2.6, -1.9, 1.05)), L2W((-1.0, .15, .8)), 26); camk(f1, L2W((-2.3, -1.6, 1.0)), L2W((-1.0, .15, .8)), 26); rain(f0, f1); return CAM
@shot('9b', 9, 2.3, T(9))
def s9b(f0, f1):   # the jump: arms crossed, clear of the car, lands with both feet together (side view, slight slow-mo feel)
    wire_down(f0); door(f0, 62); smoke(f0, f1, 2.5); expr(LP, f0, 'scared')
    LEO.rotation_euler = (0, 0, math.radians(-90)); LEO.keyframe_insert('rotation_euler', frame=f0); cross_arms(LP, f0)
    key(LP['leg_l'], 'rotation_euler', f0, (0, 0, 0)); key(LP['leg_r'], 'rotation_euler', f0, (0, 0, 0))
    j0 = f0 + 6; j1 = j0 + 14
    key(LEO, 'location', f0, Vector((-1.02, .05, .32))); key(LEO, 'location', j0, Vector((-1.02, .05, .26)))
    for k in range(0, 15, 2):
        u = k / 14; key(LEO, 'location', j0 + k, Vector((-1.02 - .75 * u, .05, .26 + .45 * math.sin(math.pi * u) - .26 * u)), 'LINEAR')
    key(LEO, 'location', j1 + 2, Vector((-1.77, .05, -.04))); key(LEO, 'location', j1 + 6, Vector((-1.77, .05, 0)))
    key(LP['leg_l'], 'rotation_euler', j0 + 6, (math.radians(-20), 0, 0)); key(LP['leg_r'], 'rotation_euler', j0 + 6, (math.radians(-20), 0, 0))
    key(LP['leg_l'], 'rotation_euler', j1, (0, 0, 0)); key(LP['leg_r'], 'rotation_euler', j1, (0, 0, 0))
    camk(f0, L2W((-1.4, -3.4, .55)), L2W((-1.4, .05, .55)), 30); camk(f1, L2W((-1.6, -3.0, .5)), L2W((-1.6, .05, .45)), 30); rain(f0, f1); return CAM

@shot('10a', 10, -XF, 1.8)
def s10a(f0, f1):
    out_of_car()   # ground level: two sneakers glued together, shuffling across the glazed road in tiny steps
    wire_down(f0); LEO.location = (CX - 1.77, .05, 0); cross_arms(LP, f0); expr(LP, f0, 'worried')
    shuffle(LEO, LP, f0, f1, (CX - 1.77, .05), (CX - 2.45, -.25), -110)
    camk(f0, (CX - 2.8, .8, .16), (CX - 1.8, -.05, .2), 40); camk(f1, (CX - 3.3, .45, .16), (CX - 2.45, -.3, .2), 40)
    dof(2.0, None, 1.2); rain(f0, f1); return CAM
@shot('10b', 10, 1.8, T(10))
def s10b(f0, f1):
    out_of_car()   # wide from behind the car: Leo + Mia shuffling away on both sides, smoke rising behind them
    wire_down(f0); cross_arms(LP, f0); cross_arms(MP, f0); door(f0, 62)
    MIA.location = (CX + .4, 3.2, 0); MIA.rotation_euler = (0, 0, 0)
    for P in (MP,):
        P['leg_l'].rotation_euler = P['leg_r'].rotation_euler = (0, 0, 0); P['leg_l'].keyframe_insert('rotation_euler', frame=f0); P['leg_r'].keyframe_insert('rotation_euler', frame=f0)
    shuffle(LEO, LP, f0, f1, (CX - 2.45, -.25), (CX - 3.9, -2.4), -145); shuffle(MIA, MP, f0, f1, (CX - .5, -2.6), (CX - .9, -4.6), -170)
    expr(LP, f0, 'worried'); expr(MP, f0, 'worried')
    camk(f0, (CX - 1.8, -7.4, 1.7), (CX - 2.0, -1.6, .65), 26); camk(f1, (CX - 2.1, -6.8, 1.6), (CX - 2.4, -2.4, .6), 26); rain(f0, f1); return CAM

@shot('11a', 11, -XF, 1.6)
def s11a(f0, f1):
    out_of_car()   # safe on the far sidewalk: Leo exhales, then grins
    wire_down(f0); 
    LEO.location = (-4.0, -4.0, .13); LEO.rotation_euler = (0, 0, math.radians(25)); MIA.location = (-4.7, -4.5, .13); MIA.rotation_euler = (0, 0, math.radians(40))
    for P in (LP, MP):
        P['leg_l'].rotation_euler = P['leg_r'].rotation_euler = (0, 0, 0)
        for p in ('leg_l', 'leg_r'): P[p].keyframe_insert('rotation_euler', frame=f0)
    for o in (LEO, MIA): o.keyframe_insert('location', frame=f0); o.keyframe_insert('rotation_euler', frame=f0)
    expr(LP, f0, 'worried'); expr(LP, f0 + 14, 'happy'); expr(MP, f0, 'worried'); expr(MP, f0 + 18, 'happy')
    key(LP['head'], 'rotation_euler', f0, (0, 0, math.radians(-90))); key(LP['head'], 'rotation_euler', f0 + 12, (math.radians(12), 0, math.radians(-90)))
    idle(MIA, MP, f0, f1)
    camk(f0, (-2.7, -6.3, 1.15), (-4.3, -4.2, .9), 30); camk(f1, (-2.85, -6.0, 1.12), (-4.3, -4.2, .9), 30); dof(2.6, LP['head']); rain(f0, f1); return CAM
@shot('11b', 11, 1.6, T(11))
def s11b(f0, f1):   # Leo blows a kiss toward the car's tires (low on the front tire, the car smoking behind)
    wire_down(f0)
    out_of_car(); LEO.location = (-4.0, -4.0, .13); MIA.location = (-4.7, -4.5, .13); 
    camk(f0, L2W((-1.6, 2.6, .25)), L2W((-.74, 1.1, .3)), 28); camk(f1, L2W((-1.35, 2.2, .26)), L2W((-.74, 1.1, .32)), 28)
    dof(2.4, None, 1.7); rain(f0, f1); return CAM

@shot('12a', 12, -XF, 2.3)
def s12a(f0, f1):   # illustration: x-ray car, the current runs from the line through the body + tires into the road (orbit)
    wire_down(f0); XRAY.inputs[0].default_value = .82; current(f0, f1)
    for P in (LP, MP): expr(P, f0, 'neutral')
    for k, f in enumerate(range(f0, f1 + 1, 2)):
        a = math.radians(205 + 40 * k / max(1, (f1 - f0) / 2)); camk(f, (CX + 5.2 * math.cos(a), 1.0 + 5.2 * math.sin(a), 2.6), (CX, .1, .5), 26, 'LINEAR')
    rain(f0, f1); return CAM
@shot('12b', 12, 2.3, T(12))
def s12b(f0, f1):
    out_of_car()   # the utility truck rolls up, amber beacons flashing; Leo + Mia safe on the sidewalk
    wire_down(f0); beacons(f0, f1)
    key(TRUCK, 'location', f0, Vector((-1.4, -24, 0))); key(TRUCK, 'location', f1, Vector((-1.4, -15, 0)))
    LEO.location = (-4.0, -4.0, .13); LEO.rotation_euler = (0, 0, math.radians(20)); MIA.location = (-4.7, -4.5, .13); MIA.rotation_euler = (0, 0, math.radians(35))
    for P in (LP, MP):
        P['leg_l'].rotation_euler = P['leg_r'].rotation_euler = (0, 0, 0)
        for p in ('leg_l', 'leg_r'): P[p].keyframe_insert('rotation_euler', frame=f0)
        expr(P, f0, 'happy')
    for o in (LEO, MIA): o.keyframe_insert('location', frame=f0); o.keyframe_insert('rotation_euler', frame=f0)
    idle(LEO, LP, f0, f1); idle(MIA, MP, f0, f1, 1)
    camk(f0, (-3.1, .1, 1.35), (-4.0, -8, 1.0), 26); camk(f1, (-3.0, -.5, 1.3), (-3.9, -9, 1.0), 26); rain(f0, f1); return CAM

@shot('13a', 13, -XF, 1.7)
def s13a(f0, f1):   # LOOP 1: rewind to before: the iced limb cracks over the span (looking up past the pole)
    wire_up(f0); INTACT.hide_render = False; DOWN.hide_render = True; limb_snap(f0 + 14, f1 + 12)
    for P in (LP, MP): expr(P, f0, 'neutral')
    camk(f0, (-1.2, -10.5, 2.6), (3.6, -1.5, 3.6), 24); camk(f1, (-.8, -9.6, 2.5), (3.4, -1.2, 3.2), 24); shake(f0 + 14, f1, .02); rain(f0, f1); return CAM
@shot('13b', 13, 1.7, T(13))
def s13b(f0, f1):   # LOOP 2: frame-1 angle again, the broken line already swinging down toward the hood
    wire_state(f0, 0.0, 0.0); wire_state(f1 + 9, 1.0, 0.0); expr(LP, f0, 'neutral'); expr(LP, f1 - 6, 'surprised')
    key(TIP, 'location', f0, Vector(SP0[-1])); key(TIP, 'location', f1 + 9, Vector(SP0[-1]).lerp(Vector(DRAPE[-1]), .55) + Vector((0, 0, .3)))
    camk(f0, L2W((.2, 2.9, 1.3)), L2W((-.38, .0, 1.05)), 22); camk(f1, L2W((-.05, 2.35, 1.15)), L2W((-.38, .0, 1.02)), 22)
    dof(4.0, LP['head']); rain(f0, f1); return CAM

TWOS = {'0a', '0b', '2a', '9b'}   # dialogue, the jump and the loop on twos; the rest on threes (render budget)
INKSHOTS = {'0b', '2a', '3b', '4a', '7a', '9a', '11a'}
# =================================================================== render
def frames_of(line, t0, t1):
    f0 = max(1, fr(t0)); f1 = min(NF(line), fr(t1) - 1 if t1 < DURS[line] + .35 else NF(line)); return f0, f1
if PREVIEW == 'mid':
    PV = []
    for (name, line, t0, t1, fn) in SHOTS:
        f0, f1 = frames_of(line, t0, t1); PV.append((line, (f0 + f1) // 2))
else: PV = [tuple(int(v) for v in p.split(':')) for p in PREVIEW.split(',')] if PREVIEW else []
for (name, line, t0, t1, fn) in SHOTS:
    if (ONLY and line not in ONLY) or (SHOTSEL and name not in SHOTSEL.split(',')): continue
    f0, f1 = frames_of(line, t0, t1)
    if PREVIEW:
        fps_ = [fp for (l_, fp) in PV if l_ == line and f0 <= fp <= f1]
        if not fps_: continue
    if f1 < f0: continue
    T_ = time.time()
    for _o in (LEO, MIA):
        if _o.parent is None: _o.parent = CAR; _o.matrix_parent_inverse.identity()
    reset_state(); c = fn(f0, f1); sc.camera = c
    for r_, P_ in XS:
        h_ = (r_.location - FAR).length < 1 and not (r_.animation_data and r_.animation_data.action)
        for ch in [r_] + list(r_.children_recursive): ch.hide_render = h_
    sc.render.use_freestyle = name in INKSHOTS and os.environ.get('FREESTYLE', '0') == '1'
    if PREVIEW:
        os.makedirs(f'{ROOT}/preview', exist_ok=True)
        for fp in fps_:
            t_ = time.time(); sc.frame_set(fp); sc.render.filepath = f'{ROOT}/preview/s{line}_{name}_{fp:04d}.png'
            bpy.ops.render.render(write_still=True); print('preview', name, fp, round(time.time() - t_, 1), flush=True)
        continue
    os.makedirs(f'{ROOT}/s{line}', exist_ok=True)
    sc.frame_start, sc.frame_end = f0, f1; sc.frame_step = int(os.environ.get('STEP', 0)) or (2 if name in TWOS else 3); sc.render.filepath = f'{ROOT}/s{line}/f_'
    sc.render.use_overwrite = os.environ.get('OVERWRITE', '0') == '1'
    bpy.ops.render.render(animation=True)
    import shutil
    last = None
    for f in range(f0, f1 + 1):   # hold each rendered frame for 2 frames (on twos)
        p = f'{ROOT}/s{line}/f_{f:04d}.png'
        if os.path.exists(p) and (f - f0) % sc.frame_step == 0 or (os.path.exists(p) and last is None): last = p
        elif last and (not os.path.exists(p) or os.environ.get('OVERWRITE', '0') == '1'): shutil.copy(last, p)
    print('rendered', name, f0, f1, round(time.time() - T_, 1), flush=True)

if os.environ.get('PROFILE'):
    name, line, t0, t1, fn = [s_ for s_ in SHOTS if s_[0] == '1a'][0]
    f0, f1 = frames_of(line, t0, t1); reset_state(); sc.camera = fn(f0, f1); fp = (f0 + f1) // 2
    sc.cycles.samples = 1
    def run(tag, f=None):
        t_ = time.time(); sc.frame_set(f or fp); sc.render.filepath = f'/tmp/prof_{tag}.png'; bpy.ops.render.render(write_still=True); print('PROF', tag, round(time.time() - t_, 1), flush=True)
    run('base'); run('same'); run('next', fp + 2)
    ov = bpy.data.materials.new('ovr'); sc.view_layers[0].material_override = ov; run('matoverride'); sc.view_layers[0].material_override = None
    mg = [o for o in sc.objects if o.type == 'MESH' and len(o.data.polygons) > 100000]; print('big', [(o.name, len(o.data.polygons)) for o in mg])
    for o in mg: o.hide_render = True
    run('nomerged')
    for o in mg: o.hide_render = False
    for r_, P_ in XS + [(LEO, LP), (MIA, MP)]:
        for ch in [r_] + list(r_.children_recursive): ch.hide_render = True
    run('nochars')
    print('nobj', len(sc.objects), 'nmat', len(bpy.data.materials), 'npoly', sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH'))
