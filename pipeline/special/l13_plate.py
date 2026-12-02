"""Mystery Short: "The elevator stopped at thirteen." (original fiction). One Cycles still per plate, animated in 2D by l13_anim.py.
python3 l13_plate.py <plate> [res_scale]  -> lift13/plates/<plate>.png
Sets: an old 12-storey apartment building at night in the snow (exterior), its lobby (checker marble floor, red runner, wood
wainscot, brass elevator with a floor indicator, brass mailboxes, radiator, bench, plant, the doorman's desk with a banker's lamp,
log book, desk phone, bell), the elevator car (brass button panel L-12 + a 13th button), and "floor 13": the same lobby, cold and
wrong, with a man in the doorman's coat at the desk, his back to us. Cast: Kai as the night doorman (burgundy coat, gold buttons, cap)."""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/lift13/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 24)))
sc.cycles.adaptive_threshold = 0.05; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2; sc.cycles.volume_step_rate = 4.0
GH = 1.75

def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0, sy=None):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    if sy: li.shape = 'RECTANGLE'; li.size_y = sy
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; return o
def point(nm, loc, energy, color, radius=.05):
    li = bpy.data.lights.new(nm, 'POINT'); li.energy = energy; li.color = color; li.shadow_soft_size = radius
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc; return o
def spot(nm, loc, aim, energy, color, size_deg=40, blend=.5, radius=.05):
    li = bpy.data.lights.new(nm, 'SPOT'); li.energy = energy; li.color = color; li.spot_size = math.radians(size_deg); li.spot_blend = blend; li.shadow_soft_size = radius
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def flat_world(col, strength=1.0):
    w = bpy.data.worlds.new('w'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (*col, 1)
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])
def M(nm, col, rough=.5, metal=0.0, coat=0.0): return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)
def box(nm, loc, size, mat, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.name = nm; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    o.data.materials.append(mat); return o
def cyl(nm, loc, r, depth, mat, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = nm; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
def sph(nm, loc, r, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12); o = bpy.context.object; o.name = nm; o.scale = scale
    o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
def rod(nm, p0, p1, r, mat, verts=12):
    v = Vector(p1) - Vector(p0); mid = (Vector(p0) + Vector(p1)) / 2
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=v.length, location=mid, vertices=verts); o = bpy.context.object; o.name = nm
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
def cam(loc, look, lens, fstop=None, focus=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop: c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c
def haze(density, loc, scale, col=(.8, .85, 1)):
    bpy.ops.mesh.primitive_cube_add(location=loc); v = bpy.context.object; v.scale = scale
    m = bpy.data.materials.new('haze'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); vs = N.new('ShaderNodeVolumeScatter')
    vs.inputs['Density'].default_value = density; vs.inputs['Anisotropy'].default_value = .4; vs.inputs['Color'].default_value = (*col, 1)
    L.new(vs.outputs[0], o.inputs['Volume']); v.data.materials.append(m); return v
FONT = None
for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',):
    if os.path.exists(fp): FONT = bpy.data.fonts.load(fp)
def text3d(s, loc, size, mat, rot=(math.pi / 2, 0, 0), extrude=.004):
    bpy.ops.object.text_add(location=loc, rotation=rot); t = bpy.context.object; t.data.body = s; t.data.size = size
    t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.extrude = extrude; t.data.materials.append(mat)
    if FONT: t.data.font = FONT
    return t
def glass(nm='glass', tint=(.75, .85, .95), rough=.03):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Roughness'].default_value = rough; b.inputs['IOR'].default_value = 1.5
    b.inputs['Transmission Weight'].default_value = 1.0; return m

# ------------------------------------------------------------------ materials
def checker(nm='marble'):
    """black + white marble checker floor, polished"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); ck = N.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = .8
    mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], ck.inputs[0])
    ck.inputs['Color1'].default_value = (.78, .76, .72, 1); ck.inputs['Color2'].default_value = (.035, .035, .04, 1)
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 8; nz.inputs['Distortion'].default_value = 2.5; L.new(tc.outputs['Object'], nz.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = .25; L.new(ck.outputs['Color'], mx.inputs[1]); L.new(nz.outputs['Color'], mx.inputs[2])
    L.new(mx.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .12
    L.new(bs.outputs[0], o.inputs[0]); return m
def brass(nm='brass', rough=.28): return M(nm, (.75, .52, .22), rough, 1.0)
def wood(nm='wood', col=(.22, .1, .05)):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 4; wv.inputs['Distortion'].default_value = 6; L.new(tc.outputs['Object'], wv.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(wv.outputs['Fac'], mx.inputs['Fac']); mx.inputs[1].default_value = (*col, 1); mx.inputs[2].default_value = (col[0] * 1.5, col[1] * 1.5, col[2] * 1.4, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .35; bs.inputs['Coat Weight'].default_value = .4
    L.new(bs.outputs[0], o.inputs[0]); return m
_SN = {}
def snowm():
    if 'm' not in _SN: _SN['m'] = M('snow', (.9, .93, 1.0), .6)
    return _SN['m']
def wetm():
    if 'w' not in _SN: _SN['w'] = M('wet', (.12, .13, .15), .02, 0, 1.0)
    return _SN['w']

# ------------------------------------------------------------------ the doorman (Kai)
def doorman(loc, rotz=0.0, expr='neutral', seated=False, arms=None, h=GH, wet_boots=False):
    root, parts = kit.character('kai', loc=loc, height=h); root.rotation_euler.z = math.radians(rotz)
    parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(expr)
    coat = M('coat', (.32, .03, .05), .65); gold = brass('gold', .25)
    for n_ in parts['body'].data.materials[0].node_tree.nodes:
        if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Base Color'].default_value = (.32, .03, .05, 1); n_.inputs['Roughness'].default_value = .65
        if n_.type == 'MIX_RGB': n_.inputs[1].default_value = (.32, .03, .05, 1); n_.inputs[2].default_value = (.32, .03, .05, 1)
    def P(o): o.parent = root; return o
    bpy.ops.mesh.primitive_cone_add(radius1=.15, radius2=.125, depth=.22, location=(0, 0, .2), vertices=32); P(bpy.context.object).data.materials.append(coat); bpy.ops.object.shade_smooth()
    for k in range(4): P(sph('btn', (.035 if k % 2 else -.035, -.122, .52 - (k // 2) * .1), .012, gold))
    for sx in (-1, 1): P(box('epaul', (sx * .11, 0, .575), (.07, .1, .015), gold))
    P(sph('backhair', (0, .07, .8), .2, M('bh', (.25, .13, .05), .75), (1.02, .9, .95)))
    P(cyl('cap', (0, .02, 1.005), .19, .1, coat, verts=40)); P(cyl('capband', (0, .02, .965), .193, .03, gold, verts=40))
    v = P(cyl('visor', (0, -.13, .955), .13, .012, M('visorm', (.02, .02, .02), .25))); v.scale = (1, .6, 1); v.rotation_euler.x = math.radians(-12)
    P(sph('capbadge', (0, -.175, .99), .02, gold, (1, .4, 1)))
    if wet_boots:
        for sx in (-1, 1):
            P(sph('boot', (sx * .065, -.035, .03), .055, kit.mat_principled('bootm', (.02, .02, .022), rough=.15, coat=1.0), (1, 1.8, .8)))
            for j in range(3): P(sph('snowclump', (sx * .065 + (j - 1) * .02, -.095 + j * .015, .07), .013, snowm()))
    if seated:
        for lg in ('leg_l', 'leg_r'): parts[lg].rotation_euler = (math.radians(-90), 0, 0)
    for limb, r in (arms or {}).items(): parts[limb].rotation_euler = tuple(math.radians(a) for a in r)
    return root, parts

# ------------------------------------------------------------------ the lobby: x -5..5, y -4..4; elevator on the back wall (y=+4), front door on y=-4, desk at x=2.6
EX, EY = -1.4, 4.0          # elevator door centre on the back wall
DX, DY = 2.6, .2            # desk centre (doorman behind it at y=DY+.85, facing -Y = the front door)
def lobby(floor='13', door_open=False, snow=False, prints=False, wrong=False, kai=None, double=None, lamp=True):
    flat_world((.003, .004, .008), 1.0)
    fl = checker(); bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); f = bpy.context.object; f.scale = (10.4, 8.4, 1); bpy.ops.object.transform_apply(scale=True); f.data.materials.append(fl)
    cream = M('cream', (.62, .55, .42) if not wrong else (.45, .5, .46), .7); wd = wood()
    box('wall_b_l', (-4.0, 4.1, 2.0), (4.0, .2, 4), cream); box('wall_b_r', (2.6, 4.1, 2.0), (5.2, .2, 4), cream); box('wall_b_t', (EX, 4.1, 3.2), (1.6, .2, 1.6), cream)
    box('wall_l', (-5.1, 0, 2.0), (.2, 8.4, 4), cream); box('wall_r', (5.1, 0, 2.0), (.2, 8.4, 4), cream)
    box('wsc_bl', (-4.0, 3.98, .55), (4.0, .05, 1.1), wd); box('wsc_br', (2.6, 3.98, .55), (5.2, .05, 1.1), wd)
    box('wsc_l', (-4.98, 0, .55), (.05, 8.4, 1.1), wd); box('wsc_r', (4.98, 0, .55), (.05, 8.4, 1.1), wd)
    box('rail_l', (-4.96, 0, 1.12), (.08, 8.4, .06), wd); box('rail_r', (4.96, 0, 1.12), (.08, 8.4, .06), wd)
    box('ceil', (0, 0, 3.6), (10.4, 8.4, .1), M('ceilm', (.5, .48, .44), .8))
    for x in (-3.6, 3.0): box('crown', (x, 3.95, 3.5), (3, .1, .15), wd)
    # front wall with the glass double door, snow outside
    box('fw_l', (-3.1, -4.1, 2.0), (4.2, .2, 4), cream); box('fw_r', (3.1, -4.1, 2.0), (4.2, .2, 4), cream); box('fw_t', (0, -4.1, 3.3), (2.0, .2, 1.4), cream)
    for sx in (-1, 1):
        x0 = sx * .5
        box('dst1', (x0 - .44, -4.05, 1.25), (.1, .08, 2.5), wd); box('dst2', (x0 + .44, -4.05, 1.25), (.1, .08, 2.5), wd)
        box('drt', (x0, -4.05, 2.45), (.98, .08, .1), wd); box('drb', (x0, -4.05, .25), (.98, .08, .5), wd)
        box('dglass', (x0, -4.05, 1.35), (.78, .02, 1.7), glass('dg', (.85, .9, 1.0), .02))
        box('dbar', (sx * .12, -3.95, 1.1), (.04, .04, .5), brass())
    box('bolt', (.05, -3.98, 1.35), (.14, .05, .08), brass('bolt', .2)); box('boltplate', (-.06, -3.98, 1.35), (.06, .03, .14), brass('bp', .2))
    text3d('1200', (0, -4.0, 2.78), .18, brass('num', .3), rot=(math.pi / 2, 0, math.pi))
    # outside: snowy street, a street lamp, parked cars under snow (falling snow is added in 2D)
    box('outside', (0, -9, -.05), (24, 10, .1), snowm())
    for k in range(5):
        box('car', (-6 + k * 3.2, -10.5, .6), (2.6, 1.6, 1.0), M(f'carm{k}', [(.2, .05, .05), (.1, .12, .2), (.15, .15, .15), (.25, .22, .1), (.05, .1, .08)][k], .3)); box('carsnow', (-6 + k * 3.2, -10.5, 1.15), (2.4, 1.5, .1), snowm())
    rod('lamppost', (2.5, -7, 0), (2.5, -7, 4.2), .07, M('iron', (.03, .03, .03), .4)); sph('lampglobe', (2.5, -7, 4.3), .22, kit.mat_emit('sodium', (1, .7, .35), 30))
    spot('streetl', (2.5, -7, 4.1), (1, -5, 0), 900, (1, .7, .4), 70, .7, .3)
    area('skyglow', (0, -14, 8), (0, -4, 0), 400, (.4, .5, .9), 12)
    # elevator: brass frame + sliding doors, the indicator above, call button
    br = brass(); dw = 1.2; dh = 2.3
    box('eframe_t', (EX, EY - .1, dh + .1), (dw + .4, .14, .2), br, .01); box('eframe_l', (EX - dw / 2 - .1, EY - .1, dh / 2), (.2, .14, dh + .2), br, .01); box('eframe_r', (EX + dw / 2 + .1, EY - .1, dh / 2), (.2, .14, dh + .2), br, .01)
    gap = dw * .95 if door_open else .0
    doorm = M('edoor', (.6, .45, .25), .22, 1.0)
    for sx in (-1, 1):
        box('edoor', (EX + sx * (dw / 4 + gap / 2), EY - .07, dh / 2), (dw / 2 - .01, .04, dh), doorm)
        for j in range(3): box('etrim', (EX + sx * (dw / 4 + gap / 2), EY - .095, .5 + j * .7), (dw / 2 - .12, .01, .02), br)
    # the car interior behind the doors
    box('car_back', (EX, EY + 1.45, dh / 2), (dw + .2, .05, dh), brass('carwall', .45)); box('car_floor', (EX, EY + .7, .01), (dw + .2, 1.5, .02), M('carfl', (.12, .1, .08), .5))
    box('car_l', (EX - .7, EY + .7, dh / 2), (.05, 1.5, dh), brass('carwall2', .45)); box('car_r', (EX + .7, EY + .7, dh / 2), (.05, 1.5, dh), brass('carwall3', .45))
    box('car_ceil', (EX, EY + .7, dh), (1.4, 1.5, .05), M('carc', (.4, .4, .38), .6))
    box('car_light', (EX, EY + .7, dh - .04), (.9, .9, .02), kit.mat_emit('carl', (.75, .9, 1.0), 6))
    area('carlight', (EX, EY + .7, dh - .1), (EX, EY + .7, 0), 160, (.7, .85, 1), .9)
    if door_open: area('spill', (EX, EY + .3, 1.6), (EX + .5, EY - 3, 0), 200, (.7, .85, 1), .8)
    if snow:   # snow drifted on the car floor, as if it came from somewhere outside
        r = random.Random(4)
        for k in range(140):
            x = EX + r.uniform(-.65, .65); y = EY + r.uniform(.0, 1.4); s = r.uniform(.03, .1)
            sph('snow', (x, y, .015), s, snowm(), (1, 1, .35))
        for k in range(30):
            x = EX + r.uniform(-.55, .55); y = EY - r.uniform(0, .5); sph('snowsp', (x, y, .005), r.uniform(.015, .04), snowm(), (1, 1, .3))
    # indicator above the doors: a brass plate with the floor number lit red
    box('indplate', (EX, EY - .12, dh + .5), (.9, .05, .42), br, .02)
    box('inddark', (EX, EY - .15, dh + .5), (.42, .01, .26), M('ind', (.01, .005, .005), .3))
    if floor: text3d(floor, (EX, EY - .16, dh + .5), .2, kit.mat_emit('ledred', (1, .06, .03), 25), rot=(math.pi / 2, 0, 0), extrude=.002)
    point('indglow', (EX, EY - .45, dh + .5), 3, (1, .1, .05), .1)
    box('callplate', (EX + dw / 2 + .45, EY - .1, 1.2), (.14, .03, .3), br, .01); cyl('call', (EX + dw / 2 + .45, EY - .13, 1.2), .03, .02, kit.mat_emit('callw', (1, .9, .7), 3), rot=(math.pi / 2, 0, 0))
    # left wall: brass mailboxes, radiator, painting; sconces
    mbm = brass('mbm', .35); slot = M('slot', (.02, .02, .02), .4)
    for r_ in range(6):
        for c_ in range(8):
            box('mb', (-4.95, -2.6 + c_ * .3, 1.3 + r_ * .22), (.04, .27, .19), mbm); box('mbs', (-4.92, -2.6 + c_ * .3, 1.36 + r_ * .22), (.01, .12, .015), slot)
    box('radiator', (-4.85, 1.5, .45), (.2, 1.2, .7), M('rad', (.8, .78, .72), .4, .3))
    box('paint', (-4.97, 1.5, 2.2), (.04, 1.3, .9), M('frame', (.4, .28, .1), .3, .7)); box('canvas', (-4.94, 1.5, 2.2), (.02, 1.15, .75), M('canv', (.12, .18, .12), .6))
    scw = kit.mat_emit('scw', (1, .7, .4) if not wrong else (.6, .9, .8), 8)
    for (x, y) in ((-4.9, -1.2), (-4.9, 2.8), (4.9, -1.2), (4.9, 1.6), (.6, 3.95), (-3.2, 3.95)):
        sph('sconce', (x, y, 2.3), .1, scw, (1, 1, 1.4))
        point('scl', (x - .3 * (x > 4) + .3 * (x < -4), y - .3 * (y > 3), 2.3), 22 if not wrong else 12, (1, .65, .35) if not wrong else (.6, .95, .85), .1)
    # runner rug from the door to the elevator, a bench, a plant
    box('rugb', (-.7, 0, .004), (1.45, 7.7, .008), M('rugbm', (.6, .45, .15), .9)); box('rug', (-.7, 0, .006), (1.3, 7.6, .01), M('rugm', (.35, .03, .04), .9))
    box('bench', (-4.4, -.6, .45), (.5, 1.5, .08), wd); box('benchb', (-4.65, -.6, .75), (.06, 1.5, .5), wd)
    for dy in (-.6, .6): box('benchl', (-4.4, -.6 + dy, .22), (.45, .06, .45), wd)
    cyl('pot', (4.3, 3.4, .3), .3, .6, M('potm', (.15, .2, .18), .4)); lf = M('leafm', (.05, .2, .06), .6)
    for k in range(10):
        a = k * .63; rod('leaf', (4.3, 3.4, .6), (4.3 + .55 * math.cos(a), 3.4 + .55 * math.sin(a), 1.4 + .25 * (k % 3)), .04, lf)
    # wall clock on the right wall above the desk
    cyl('clock', (4.98, .2, 2.6), .25, .04, M('clockf', (.85, .83, .76), .4), rot=(0, math.pi / 2, 0)); cyl('clockr', (4.99, .2, 2.6), .27, .03, brass('cr', .3), rot=(0, math.pi / 2, 0))
    rod('hh', (4.95, .2, 2.6), (4.95, .2, 2.48), .012, M('hand', (.02, .02, .02), .4)); rod('mh', (4.95, .2, 2.6), (4.95, .2, 2.8), .009, M('hand2', (.02, .02, .02), .4))
    # the desk: wood counter facing -Y, banker's lamp, log, phone, bell, mug
    T = .95
    box('desk', (DX, DY, T / 2), (2.2, .7, T - .03), wd, .02); box('desktop', (DX, DY + .05, T), (2.35, .85, .05), wood('dtop', (.15, .07, .03)), .01)
    box('deskpanel', (DX, DY - .36, T / 2), (1.9, .02, T - .25), wood('dp', (.28, .13, .06)), .01)
    box('log', (DX - .2, DY + .15, T + .035), (.45, .32, .025), M('logc', (.08, .12, .3), .6)); box('logp', (DX - .2, DY + .15, T + .05), (.43, .3, .006), M('logpage', (.86, .83, .74), .8))
    for k in range(6): box('logline', (DX - .2, DY + .05 + k * .04, T + .054), (.36, .004, .001), M('ruled', (.3, .4, .6), .8))
    rod('pen', (DX - .05, DY + .05, T + .06), (DX + .1, DY + .15, T + .06), .006, M('penm', (.02, .02, .02), .3))
    phone((DX + .55, DY + .12, T + .025))
    cyl('bell', (DX + .9, DY - .1, T + .05), .05, .03, brass('bellm', .2)); sph('bellt', (DX + .9, DY - .1, T + .07), .045, brass('bellm2', .2), (1, 1, .7))
    cyl('mug', (DX - .8, DY + .2, T + .08), .045, .11, M('mugm', (.8, .78, .7), .3))
    if lamp:
        cyl('lampb', (DX - .6, DY + .25, T + .04), .08, .03, brass('lb', .3)); rod('lamps', (DX - .6, DY + .25, T + .04), (DX - .6, DY + .25, T + .33), .012, brass('ls', .3))
        cyl('lampshade', (DX - .6, DY + .12, T + .36), .1, .3, M('green', (.02, .25, .1), .2, 0, .8), rot=(0, math.pi / 2, 0))
        point('lamp', (DX - .6, DY + .1, T + .26), 25 if not wrong else 4, (1, .7, .35), .05)
    box('chair', (DX + 1.5, DY + 1.3, .5), (.5, .5, .08), M('chairm', (.3, .05, .05), .6)); box('chairb', (DX + 1.5, DY + 1.55, .85), (.5, .06, .65), M('chairm2', (.3, .05, .05), .6))
    # wet footprints from the elevator to behind the desk
    if prints:
        p0 = Vector((EX + .1, EY - .4, 0)); p1 = Vector((DX - 1.4, DY + .95, 0)); p2 = Vector((DX - .25, DY + .9, 0))
        pts = [p0 + (p1 - p0) * (k / 9) for k in range(10)] + [p1 + (p2 - p1) * (k / 3) for k in range(1, 4)]
        for k, p in enumerate(pts):
            d = (p1 - p0 if k < 10 else p2 - p1).normalized(); side = Vector((-d.y, d.x, 0)) * (.1 if k % 2 else -.1)
            q = p + side; ang = math.atan2(d.y, d.x)
            pr = sph('print', (q.x + d.x * .04, q.y + d.y * .04, .004), .07, wetm(), (1.6, .72, .015)); pr.rotation_euler.z = ang
            hl = sph('heel', (q.x - d.x * .11, q.y - d.y * .11, .004), .045, wetm(), (1.1, .9, .015)); hl.rotation_euler.z = ang
            if k < 4: sph('ps', (q.x + d.x * .06, q.y + d.y * .06, .008), .012, snowm(), (1, 1, .4))
    if wrong:   # floor 13: cold, still, fluorescent
        for y in (-2, 1, 3):
            box('fluor', (0, y, 3.53), (1.6, .14, .04), kit.mat_emit('flm', (.7, 1, .9), 6)); area('fll', (0, y, 3.45), (0, y, 0), 90, (.65, 1, .85), 1.5)
        haze(.02, (0, 0, 1.8), (5, 4, 1.8), (.7, .95, .85))
    else:
        area('fill', (0, -2, 3.3), (0, 0, 0), 120, (1, .75, .45), 4)
        haze(.008, (0, 0, 1.8), (5, 4, 1.8), (1, .85, .7))
    if kai: doorman(**kai)
    if double: doorman(**double)
def phone(c):
    blk = M('phb', (.02, .02, .022), .3)
    box('phbase', (c[0], c[1], c[2] + .04), (.22, .2, .08), blk, .02); box('phtop', (c[0], c[1] + .01, c[2] + .085), (.18, .14, .02), blk, .01)
    rod('handset', (c[0] - .1, c[1] - .02, c[2] + .13), (c[0] + .1, c[1] - .02, c[2] + .13), .025, blk)
    for sx in (-1, 1): sph('ear', (c[0] + sx * .1, c[1] - .02, c[2] + .12), .04, blk, (1, 1, .7))
    km = M('keym', (.8, .78, .7), .4)
    for k in range(12): box('key', (c[0] - .05 + (k % 3) * .05, c[1] - .07 + (k // 3) * .02, c[2] + .1), (.03, .012, .008), km)
    box('led', (c[0] + .07, c[1] - .095, c[2] + .06), (.02, .01, .015), kit.mat_emit('led', (1, .05, .02), 30)); point('ledg', (c[0] + .07, c[1] - .14, c[2] + .07), .5, (1, .1, .05), .02)

# ------------------------------------------------------------------ the elevator car from inside (button panel on the right wall)
DOUBLE = dict(loc=(DX - .15, DY + .75, 0), rotz=0, seated=False, arms={'arm_l': (-45, 0, -15), 'arm_r': (-55, 0, 25)})
def car_inside(b13=False, doors=0.0, wrong=True, kai=None, double=True):
    """doors: 0 = open wide, 1 = closed. the car sits in the lobby's elevator shaft, so the floor outside is the lobby set (floor 13 = wrong)"""
    lobby(floor='13', door_open=True, wrong=wrong, double=DOUBLE if double else None, lamp=True)
    for o in [o for o in bpy.data.objects if o.name.startswith('edoor') or o.name.startswith('etrim')]: bpy.data.objects.remove(o)
    dw = 1.2; dh = 2.3; doorm = M('edoor2', (.6, .45, .25), .22, 1.0)
    g = dw * .95 * (1 - doors)
    for sx in (-1, 1): box('edoor', (EX + sx * (dw / 4 + g / 2), EY + .02, dh / 2), (dw / 2 - .01, .04, dh), doorm)
    px = EX + .66; br = brass('panel', .25)
    box('panel', (px, EY + .45, 1.3), (.02, .26, .8), br, .005)
    labels = ['L'] + [str(k) for k in range(1, 13)]; bm = M('btnm', (.85, .8, .7), .2, .6); ink = M('ink', (.05, .03, .01), .4)
    for k, lb in enumerate(labels):
        col, row = k % 2, k // 2; y = EY + .38 + col * .14; z = 1.0 + row * .085
        cyl('btn', (px - .015, y, z), .028, .02, bm, rot=(0, math.pi / 2, 0))
        text3d(lb, (px - .027, y, z), .03, ink, rot=(math.pi / 2, 0, -math.pi / 2), extrude=.001)
    y = EY + .45; z = 1.0 + 7 * .085
    cyl('b13', (px - .015, y, z), .03, .02, kit.mat_emit('b13m', (1, .25, .1), 2.2) if b13 else bm, rot=(0, math.pi / 2, 0))
    text3d('13', (px - .028, y, z), .028, M('ink13', (.03, .0, .0), .4), rot=(math.pi / 2, 0, -math.pi / 2), extrude=.001)
    if b13: point('b13g', (px - .1, y, z), .25, (1, .2, .08), .02)
    box('mirror', (EX - .67, EY + .7, 1.4), (.01, 1.2, 1.1), M('mir', (.9, .9, .9), .02, 1.0))
    rod('hrail', (EX - .65, EY + .1, .95), (EX - .65, EY + 1.35, .95), .02, brass('hr', .2))
    if kai: doorman(**kai)

# ------------------------------------------------------------------ exterior: 12 storeys, snow
def exterior():
    flat_world((.01, .014, .03), 1.0)
    box('ground', (0, -10, -.05), (80, 40, .1), snowm()); box('road', (0, -14, -.02), (80, 7, .05), M('road', (.06, .06, .07), .3))
    brick = M('brick', (.28, .11, .07), .85); trim = M('stone', (.55, .52, .46), .6)
    FH = 3.0; Wb = 18
    box('bld', (0, 4, FH * 12 / 2 + .5), (Wb, 8, FH * 12 + 1), brick)
    box('cornice', (0, -.1, FH * 12 + 1.1), (Wb + .6, .6, .5), trim)
    r = random.Random(8); lw = kit.mat_emit('wl', (1, .72, .38), 6); dk = M('wd', (.02, .025, .04), .1)
    for fl in range(12):
        z = 1.7 + fl * FH
        box('sill', (0, -.05, z - .95), (Wb, .2, .12), trim)
        for k in range(6):
            x = -7.5 + k * 3.0
            if fl == 0 and abs(x) < 2: continue
            lit = r.random() < (.3 if fl < 11 else .35); top = (fl == 11 and k == 4)
            box('win', (x, -.08, z), (1.3, .1, 1.7), lw if (lit or top) else dk)
            box('wfr', (x, -.03, z), (1.45, .04, 1.85), trim)
    box('canopy', (0, -1.6, 3.2), (3.6, 3.2, .18), M('canm', (.32, .03, .05), .6)); box('canopysnow', (0, -1.6, 3.33), (3.5, 3.1, .1), snowm())
    for sx in (-1, 1): rod('cpole', (sx * 1.7, -3.1, 0), (sx * 1.7, -3.1, 3.2), .05, brass('cp', .3))
    box('lobbydoor', (0, -.06, 1.2), (2.0, .1, 2.4), kit.mat_emit('lobw', (1, .7, .38), 4)); area('lobbyspill', (0, -1, 2.5), (0, -6, 0), 600, (1, .7, .4), 2)
    text3d('1200', (0, -3.22, 3.2), .35, brass('numx', .3), rot=(math.pi / 2, 0, 0))
    for k, x in enumerate((-12, -6, 6, 12)):
        rod('lp', (x, -11, 0), (x, -11, 5), .1, M('ironx', (.03, .03, .03), .4)); sph('lg', (x, -11, 5.1), .28, kit.mat_emit('na', (1, .65, .3), 30))
        spot('lps', (x, -11, 4.9), (x, -9, 0), 2500, (1, .65, .32), 80, .7, .3)
    for k in range(5): box('pcar', (-14 + k * 6.5, -12.5, .7), (4.2, 1.8, 1.2), M(f'pc{k}', [(.15, .04, .04), (.08, .1, .2), (.2, .2, .2), (.05, .1, .08), (.25, .2, .08)][k], .3)); box('pcs', (-14 + k * 6.5, -12.5, 1.36), (3.6, 1.7, .14), snowm())
    for x in (-10.5, 10.5):
        rod('trunk', (x, -6, 0), (x, -6, 4), .2, M('bark', (.08, .05, .03), .8))
        for j in range(5): sph('bush', (x + (j - 2) * .5, -6 + (j % 2) * .4, 4 + (j % 3) * .5), .9, snowm(), (1, 1, .6))
    area('moon', (-20, -30, 50), (0, 0, 15), 3000, (.45, .55, 1), 30)
    haze(.004, (0, -8, 8), (40, 20, 8), (.75, .8, 1))

# ------------------------------------------------------------------ plates
def KAI(expr='neutral', arms=None): return dict(loc=(DX, DY + .75, 0), rotz=0, seated=False, expr=expr, arms=arms or {'arm_l': (-45, 0, -15), 'arm_r': (-45, 0, 15)})
def plate():
    if name == 'ext':                                   # low street view up the 12-storey facade in the snow
        exterior(); cam((-4, -24, 1.6), (0, 0, 17), 16, 11)
    elif name == 'ext_top':                             # the top floor windows (Mrs. Hale's lit window)
        exterior(); cam((3, -20, 8), (4.5, 0, 34.7), 40, 11)
    elif name == 'lobby_wide':                          # from inside the front door: Kai at the desk, elevator behind
        lobby(floor='L', kai=KAI()); cam((-.9, -3.6, 1.65), (1.2, 2.3, 1.2), 18, 8)
    elif name in ('kai_n', 'kai_w', 'kai_s', 'kai_sur'):  # Kai's face, warm lamp
        ex = {'kai_n': 'neutral', 'kai_w': 'worried', 'kai_s': 'scared', 'kai_sur': 'surprised'}[name]
        lobby(floor='L', kai=KAI(ex)); cam((DX - .15, DY - .95, 1.5), (DX, DY + .75, 1.38), 32, 2.4)
    elif name == 'elev_closed':                         # Kai's POV: the brass doors + the indicator
        lobby(floor='12'); cam((DX - .3, DY + .5, 1.6), (EX, EY, 1.6), 24, 5)
    elif name == 'elev_13':                             # the closed doors, the indicator stuck on 13
        lobby(floor='13'); cam((DX - .3, DY + .5, 1.6), (EX, EY, 1.9), 24, 5)
    elif name == 'elev_open':                           # the doors open on snow
        lobby(floor='L', door_open=True, snow=True, prints=True); cam((DX - .3, DY + .5, 1.6), (EX, EY, 1.1), 24, 5)
    elif name == 'snow_in':                             # low macro: snow on the car floor
        lobby(floor='L', door_open=True, snow=True, prints=True); cam((EX + .5, EY - 1.4, .55), (EX, EY + .6, .05), 30, 2.8)
    elif name == 'prints':                              # floor level: wet prints come straight at us, to the desk
        lobby(floor='L', door_open=True, snow=True, prints=True); cam((DX - 1.6, DY + 1.3, .45), (EX + .2, EY - .6, 0), 22, 4, 2.0)
    elif name == 'frontdoor':                           # the locked front door, snow outside
        lobby(floor='L'); cam((.9, -2.1, 1.5), (0, -4.05, 1.3), 24, 4)
    elif name == 'phone':                               # the desk phone, its red line light
        lobby(floor='L', kai=KAI()); cam((DX + .25, DY - .45, 1.42), (DX + .55, DY + .12, 1.2), 40, 2.2)
    elif name == 'panel':                               # inside the car: the button panel, a 13 lit above 12
        car_inside(b13=True, doors=1.0); cam((EX + .1, EY + .55, 1.55), (EX + .66, EY + .45, 1.5), 34, 2.6)
    elif name == 'out13':                               # inside the car, doors open: floor 13 is the lobby, a man at the desk
        car_inside(b13=True, doors=0.0); cam((EX + .2, EY + .15, 1.65), (DX - .2, DY + .5, 1.1), 20, 6)
    elif name == 'double_back':                         # over his shoulder: writing in my log
        lobby(floor='13', door_open=True, wrong=True, double=dict(DOUBLE)); cam((DX + .5, DY + 2.4, 1.85), (DX - .15, DY + .5, 1.15), 28, 3.2)
    elif name == 'double_point':                        # three-quarter from behind: his arm pointing back, down at our feet
        d = dict(DOUBLE); d['arms'] = {'arm_l': (-45, 0, -15), 'arm_r': (55, 0, 12)}
        lobby(floor='13', door_open=True, wrong=True, double=d); cam((DX + 1.5, DY + 2.0, 1.7), (DX - .1, DY + .85, 1.0), 26, 3.2)
    elif name == 'boots':                               # our own boots in the car: wet, snow on the toes
        car_inside(b13=True, doors=0.0, kai=dict(loc=(EX, EY + .8, 0), rotz=0, expr='scared', wet_boots=True))
        for k in range(14): sph('puddle', (EX + random.Random(k).uniform(-.25, .25), EY + .62 + random.Random(k + 50).uniform(-.12, .12), .021), .1, wetm(), (1.6, 1, .03))
        cam((EX + .1, EY + .0, .24), (EX, EY + .74, .07), 40, 2.4)
    elif name == 'doors_closing':                       # from inside: the doors sliding shut on floor 13
        car_inside(b13=True, doors=.72); cam((EX, EY + 1.38, 1.45), (EX + .3, EY - 2, 1.15), 18, 6)
    else: raise SystemExit('unknown plate ' + name)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath, round(time.time() - _t0, 1), 's')
