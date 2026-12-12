"""What-if Short: what if the Moon were twice as close? FULLY ANIMATED 3D (moving cameras + subjects, motion blur, DOF).
python3 moon2_3d.py [line ...]  -> /home/claude/b3d/moon2/s<line>/f_####.png ;  PREVIEW="line:frame,..." for stills.
Palette: blue-hour teal/indigo sky + warm amber windows/lamps + a huge pale-gold Moon. Built on the rings video (Dec 9) town/beach sets."""
import sys, math, os, json, random, time
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit, bmesh
from mathutils import Vector, Euler, Matrix
ROOT = '/home/claude/b3d/moon2'
CFG = json.load(open('/home/claude/hypotheticool-videos/pipeline/topics/2026-12-13-what-if-the-moon-were-twice-as-close.json')); DURS = CFG['durs']
FPS = 24; XF = .35
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 8))
ONLY = [int(a) for a in sys.argv[1:] if a.isdigit()]
SHOTSEL = os.environ.get('SHOTS')
PREVIEW = os.environ.get('PREVIEW')
sc = kit.reset(res=(RX, RY), samples=SAMPLES)
sc.cycles.adaptive_threshold = .06; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.transmission_bounces = 2
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.render.use_motion_blur = os.environ.get('MB', '1') == '1'; sc.render.motion_blur_shutter = .5
sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
sc.view_settings.look = 'AgX - Medium High Contrast'
random.seed(11)
RE = 6371000.0   # Earth radius in meters (ground sets are in meters)

def fr(t): return int(round((t + XF) * FPS)) + 1
def NF(i): return int(math.ceil((DURS[i] + .75) * FPS))
def T(line): return DURS[line] + .4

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
def keyv(sock, f, val):   # key a node socket default_value
    sock.default_value = val; sock.keyframe_insert('default_value', frame=f)
def clear_anim(o):
    if o is not None and o.animation_data: o.animation_data_clear()
def M(nm, col, rough=.5, metal=0.0, coat=0.0, emit=None, es=0.0): return kit.mat_principled(nm, col, rough, metal, coat, emit, es)
def bsdf(m): return m.node_tree.nodes['Principled BSDF'] if 'Principled BSDF' in m.node_tree.nodes else [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
def to_coll(objs, c):
    for o in objs:
        for ch in [o] + list(o.children_recursive):
            for uc in list(ch.users_collection): uc.objects.unlink(ch)
            c.objects.link(ch)
def new_objs(before): return [o for o in bpy.data.objects if o.name not in before]

# ------------------------------------------------------------------ camera rig
cd = bpy.data.cameras.new('cam'); CAM = kit.link(bpy.data.objects.new('cam', cd)); sc.camera = CAM
cd.clip_start = .05; cd.clip_end = 3e8; cd.sensor_width = 36
TGT = kit.link(bpy.data.objects.new('tgt', None))
tc_ = CAM.constraints.new('TRACK_TO'); tc_.target = TGT; tc_.track_axis = 'TRACK_NEGATIVE_Z'; tc_.up_axis = 'UP_Y'
def camk(f, loc, look, lens=None, interp='BEZIER'):
    key(CAM, 'location', f, Vector(loc), interp); key(TGT, 'location', f, Vector(look), interp)
    if lens: cd.lens = lens; cd.keyframe_insert('lens', frame=f)
def handheld(f0, f1, amp=.01, freq=1.0, seed=None):
    """organic camera drift: jitter the look-at point by amp x camera distance"""
    rnd = random.Random(seed if seed is not None else f0 * 7 + 3)
    step = max(3, int(6 / freq))
    for f in range(f0, f1 + 1, step):
        sc.frame_set(f); d = (TGT.location - CAM.location).length
        key(TGT, 'delta_location', f, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * amp * d)
def dof(fstop, obj=None, dist=None):
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    if obj is not None: cd.dof.focus_object = obj
    else: cd.dof.focus_object = None; cd.dof.focus_distance = dist
def shake(f, amp, n=8):
    rnd = random.Random(f)
    sc.frame_set(f); d = (TGT.location - CAM.location).length
    for k in range(n):
        key(TGT, 'delta_location', f + k, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * amp * d * (1 - k / n))
    key(TGT, 'delta_location', f + n, Vector((0, 0, 0)))

# ------------------------------------------------------------------ sun + worlds
SUN = kit.sun_lamp((0, -1, .2), 4.0, (1, .9, .75)); SUN.data.angle = math.radians(.6)
def set_sun(direction, energy, color=(1, .92, .8)):
    d = Vector(direction).normalized(); SUN.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    SUN.data.energy = energy; SUN.data.color = color
def sun_dir(elev, az):   # ground sets: north = +X, south = -X, west = +Y, east = -Y; az measured from south toward west
    el, a = math.radians(elev), math.radians(az); return (-math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))
def sky_world(name, elev, az, strength=.12, air=1.0, aer=1.0, ozone=1.0, night_stars=0.0, tint=None):
    w = bpy.data.worlds.new(name); nt, N, L = kit.nodes(w)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); st = N.new('ShaderNodeTexSky')
    st.sky_type = 'MULTIPLE_SCATTERING'; st.sun_elevation = math.radians(elev); st.sun_rotation = math.radians(az - 90)
    st.air_density = air; st.aerosol_density = aer; st.ozone_density = ozone; st.sun_disc = True
    col = st.outputs[0]
    if tint is not None:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        L.new(col, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); col = mx.outputs[2]
    if night_stars > 0:   # twilight / night: a dark indigo gradient + the real star map on top
        tc = N.new('ShaderNodeTexCoord'); env = N.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(kit.tex_path('stars_milky_way.jpg'), check_existing=True); L.new(tc.outputs['Generated'], env.inputs['Vector'])
        gm = N.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = 1.8; L.new(env.outputs['Color'], gm.inputs['Color'])
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 1; L.new(sep.outputs['Z'], mr.inputs[0])
        cr = N.new('ShaderNodeValToRGB'); L.new(mr.outputs[0], cr.inputs[0])
        cr.color_ramp.elements[0].color = (.05, .03, .09, 1); cr.color_ramp.elements[1].color = (.004, .006, .02, 1)
        add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = night_stars
        L.new(cr.outputs[0], add.inputs[6]); L.new(gm.outputs[0], add.inputs[7])
        add2 = N.new('ShaderNodeMix'); add2.data_type = 'RGBA'; add2.blend_type = 'ADD'; add2.inputs['Factor'].default_value = 1
        L.new(col, add2.inputs[6]); L.new(add.outputs[2], add2.inputs[7]); col = add2.outputs[2]
    L.new(col, bg.inputs['Color']); bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], out.inputs['Surface'])
    return w

# ------------------------------------------------------------------ TOWN set (from the rings video)
# ------------------------------------------------------------------ TOWN set (meters)
C_TOWN = coll('town'); before = set(o.name for o in bpy.data.objects)
GRASS = kit.mat_principled('grass', (.09, .16, .05), .85); ASPH = kit.mat_principled('asphalt', (.05, .05, .055), .7)
SIDEW = kit.mat_principled('sidewalk', (.32, .31, .3), .85); WINM = kit.mat_principled('window', (.15, .12, .08), .2, emit=(1, .62, .3), emit_str=0.0)
WOOD = kit.mat_pbr('wood'); TRIM = M('trim', (.85, .83, .8), .6); DOOR = M('door', (.25, .08, .05), .5)
LEAF = kit.mat_pbr('leaf'); BARK = kit.mat_pbr('bark'); PINE = M('pine', (.03, .09, .04), .8)
SNOWM = kit.mat_pbr('snow')
def nz_mat(m, scale=40, amt=.25):   # break up flat colors with noise
    nt = m.node_tree; N, L = nt.nodes, nt.links; b = bsdf(m); base = tuple(b.inputs['Base Color'].default_value)
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz.inputs['Vector']); cr = N.new('ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], cr.inputs[0])
    cr.color_ramp.elements[0].color = tuple([c * (1 - amt) for c in base[:3]] + [1]); cr.color_ramp.elements[1].color = tuple([min(1, c * (1 + amt)) for c in base[:3]] + [1])
    L.new(cr.outputs[0], b.inputs['Base Color']); return cr
GRASS_CR = nz_mat(GRASS, 2, .35); nz_mat(ASPH, 8, .3); nz_mat(SIDEW, 3, .15)
bpy.ops.mesh.primitive_plane_add(size=1); g = bpy.context.object; g.scale = (1400, 1400, 1); g.data.materials.append(GRASS); GROUND = g
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, .02)); r = bpy.context.object; r.scale = (1400, 9, 1); r.data.materials.append(ASPH)
for s in (-1, 1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, s * 6.0, .08)); sw = bpy.context.object; sw.scale = (1400, 3.0, .16); sw.data.materials.append(SIDEW)
# lane dashes
DASH = M('dash', (.8, .7, .3), .5)
for k in range(-40, 41):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(k * 6, 0, .03)); d = bpy.context.object; d.scale = (2.5, .15, 1); d.data.materials.append(DASH)
HOUSE_COLS = [(.55, .32, .25), (.35, .42, .5), (.72, .66, .52), (.3, .38, .3), (.62, .55, .45), (.45, .3, .35), (.7, .72, .74), (.5, .45, .3)]
ROOF_COLS = [(.12, .1, .1), (.2, .12, .1), (.1, .12, .15), (.16, .15, .14)]
ROOFS = []
def house(x, y, face, w, d, h, ci, ri, chimney=False):
    """face = +1: front faces +Y (north side of a south row), -1: faces -Y"""
    wall = M(f'wall{ci}_{x:.0f}', HOUSE_COLS[ci % len(HOUSE_COLS)], .8); nz_mat(wall, 6, .12)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h / 2)); b = bpy.context.object; b.scale = (w, d, h); b.data.materials.append(wall)
    # gable roof: triangular prism along x
    rm = M(f'roof{ri}_{x:.0f}', ROOF_COLS[ri % len(ROOF_COLS)], .75); ROOFS.append(rm)
    me = bpy.data.meshes.new('roof'); bm = bmesh.new(); hw, hd, rh = w / 2 + .4, d / 2 + .5, h * .55
    vs = [bm.verts.new(v) for v in ((-hw, -hd, 0), (-hw, hd, 0), (-hw, 0, rh), (hw, -hd, 0), (hw, hd, 0), (hw, 0, rh))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)): bm.faces.new([vs[i] for i in f])
    bm.to_mesh(me); bm.free(); ro = kit.link(bpy.data.objects.new('roof', me)); ro.location = (x, y, h); ro.data.materials.append(rm)
    fy = y + face * (d / 2 + .02)
    for wx in (-w * .3, w * .3):   # windows with frames
        for wz in ((h * .3, h * .72) if h > 5 else (h * .45,)):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x + wx, fy, wz)); wi = bpy.context.object; wi.scale = (1.1, .06, 1.2); wi.data.materials.append(WINM)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x + wx, fy + face * .01, wz)); fr_ = bpy.context.object; fr_.scale = (1.3, .04, 1.4); fr_.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, fy, 1.05)); dr = bpy.context.object; dr.scale = (1.0, .08, 2.1); dr.data.materials.append(DOOR)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + face * (d / 2 + 1.0), .15)); po = bpy.context.object; po.scale = (w * .6, 2.0, .3); po.data.materials.append(WOOD)
    for px in (-w * .28, w * .28):
        bpy.ops.mesh.primitive_cylinder_add(radius=.08, depth=2.6, location=(x + px, y + face * (d / 2 + 1.8), 1.45)); pp = bpy.context.object; pp.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + face * (d / 2 + 1.0), 2.75)); pr = bpy.context.object; pr.scale = (w * .64, 2.2, .12); pr.data.materials.append(rm)
    if chimney:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + w * .3, y, h + rh * .8)); ch = bpy.context.object; ch.scale = (.8, .8, 2.0); ch.data.materials.append(M('brick', (.4, .15, .1), .9))
    # fence + mailbox
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x - w * .2, y + face * (d / 2 + 4.3), .5)); fe = bpy.context.object; fe.scale = (w * .55, .06, .9); fe.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=1.1, location=(x + w * .42, y + face * (d / 2 + 4.6), .55)); mb = bpy.context.object; mb.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + w * .42, y + face * (d / 2 + 4.6), 1.15)); mbb = bpy.context.object; mbb.scale = (.25, .45, .25); mbb.data.materials.append(M('mbox', (.1, .15, .35), .4, .6))
for k, x in enumerate(range(-90, 95, 15)):
    house(x + random.uniform(-1.5, 1.5), -20 - random.uniform(0, 3), +1, random.uniform(9, 12), random.uniform(8, 10), random.choice((5.5, 7.5)), k, k + 1, k % 3 == 0)
    house(x + 7 + random.uniform(-1.5, 1.5), 20 + random.uniform(0, 3), -1, random.uniform(9, 12), random.uniform(8, 10), random.choice((5.5, 7.5)), k + 3, k, k % 4 == 1)
TREES = []
def tree(x, y, s=1.0, pine=False):
    bpy.ops.mesh.primitive_cylinder_add(radius=.18 * s, depth=3 * s, location=(x, y, 1.5 * s)); tr_ = bpy.context.object; tr_.data.materials.append(BARK)
    if pine:
        for k in range(3):
            bpy.ops.mesh.primitive_cone_add(radius1=(2.2 - k * .5) * s, depth=3.2 * s, location=(x, y, (3.2 + k * 1.6) * s)); c = bpy.context.object; c.data.materials.append(PINE); TREES.append(c)
    else:
        for k in range(3):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=random.uniform(1.6, 2.4) * s, location=(x + random.uniform(-.8, .8) * s, y + random.uniform(-.8, .8) * s, (4.0 + random.uniform(0, 1.4)) * s))
            c = bpy.context.object; c.data.materials.append(LEAF); dm = c.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('lf', 'CLOUDS'); tx.noise_scale = .7; dm.texture = tx; dm.strength = .6
            TREES.append(c)
for k in range(-6, 7):
    tree(k * 14 + 5 + random.uniform(-2, 2), -11.5 + random.uniform(-.5, .5), random.uniform(.9, 1.3), pine=(k % 4 == 0))
    tree(k * 14 - 2 + random.uniform(-2, 2), 11.5 + random.uniform(-.5, .5), random.uniform(.9, 1.3), pine=(k % 3 == 1))
for k in range(40):   # backyard / distant trees for depth
    tree(random.uniform(-260, 260), random.choice((-1, 1)) * random.uniform(34, 120), random.uniform(1.2, 2.2), pine=random.random() < .4)
LAMPS = []; BULB = M('bulb', (1, .9, .7), .3, emit=(1, .72, .4), es=0.0)
for k in range(-5, 6):
    for s in (-1, 1):
        x = k * 22 + (11 if s > 0 else 0); y = s * 7.3
        bpy.ops.mesh.primitive_cylinder_add(radius=.08, depth=5.5, location=(x, y, 2.75)); p_ = bpy.context.object; p_.data.materials.append(M('pole', (.05, .05, .06), .4, .8))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.28, location=(x, y - s * .2, 5.5)); bl = bpy.context.object; bl.data.materials.append(BULB)
        li = bpy.data.lights.new('lamp', 'POINT'); li.energy = 0; li.color = (1, .7, .4); li.shadow_soft_size = .3
        lo = kit.link(bpy.data.objects.new('lamp', li)); lo.location = (x, y - s * .2, 5.2); LAMPS.append(lo)
CAR_COLS = [(.6, .05, .04), (.05, .15, .45), (.75, .75, .78), (.08, .08, .09), (.9, .6, .1)]
HEAD = M('headlight', (1, 1, .9), .2, emit=(1, .95, .8), es=0.0); TAIL = M('taillight', (.5, 0, 0), .3, emit=(1, .05, .02), es=0.0)
def car(x, y, yaw, ci):
    root = kit.link(bpy.data.objects.new('car', None)); root.location = (x, y, 0); root.rotation_euler = (0, 0, yaw)
    paint = M(f'paint{ci}', CAR_COLS[ci % len(CAR_COLS)], .25, .4, 1.0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .75)); b = bpy.context.object; b.scale = (4.3, 1.8, .7); b.parent = root
    bv = b.modifiers.new('b', 'BEVEL'); bv.width = .25; bv.segments = 4; b.data.materials.append(paint)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-.2, 0, 1.35)); cb = bpy.context.object; cb.scale = (2.3, 1.6, .6); cb.parent = root
    bv = cb.modifiers.new('b', 'BEVEL'); bv.width = .2; bv.segments = 4; cb.data.materials.append(M('glass_dark', (.02, .03, .04), .05, .2))
    for wx in (-1.35, 1.35):
        for wy in (-.9, .9):
            bpy.ops.mesh.primitive_cylinder_add(radius=.36, depth=.28, location=(wx, wy, .36), rotation=(math.pi / 2, 0, 0)); wh = bpy.context.object; wh.parent = root; wh.data.materials.append(kit.mat_pbr('rubber'))
    for hy in (-.6, .6):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.14, location=(2.15, hy, .8)); h_ = bpy.context.object; h_.scale = (.4, 1, .8); h_.parent = root; h_.data.materials.append(HEAD)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-2.16, hy, .85)); t_ = bpy.context.object; t_.scale = (.05, .35, .14); t_.parent = root; t_.data.materials.append(TAIL)
    return root
for k, x in enumerate((-48, -20, 14, 37, 66)): car(x, -3.0 if k % 2 else 3.0, 0 if k % 2 else math.pi, k)
DRIVER = car(-80, -2.2, 0, 4)   # the moving car (keyed per shot)
CARLIGHTS = []
for hy in (-.6, .6):
    li = bpy.data.lights.new('beam', 'SPOT'); li.energy = 0; li.spot_size = math.radians(50); li.color = (1, .92, .8)
    lo = kit.link(bpy.data.objects.new('beam', li)); lo.parent = DRIVER; lo.location = (2.3, hy, .8); lo.rotation_euler = (0, math.radians(-95), 0); CARLIGHTS.append(lo)
TOWN_OBJS = new_objs(before)
# the cast: Nora (brave one, red beanie) is our 'you'; neighbors on porches/sidewalk look up too
NORA, NP = kit.character('nora', (0, 0, 0), 1.65); MIA, MP = kit.character('mia', (3, 4.6, .16), 1.6)
KAI, KP = kit.character('kai', (-4, -6.2, .16), 1.7); LEO, LP = kit.character('leo', (6, -5.5, .16), 1.68)
CAST = [(NORA, NP), (MIA, MP), (KAI, KP), (LEO, LP)]
# birds: little dark V shapes that flap across the sky
BIRDS = []; BIRDM = M('bird', (.02, .02, .03), .8)
for k in range(9):
    me = bpy.data.meshes.new('bird'); bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((0, 0, 0), (-.3, .9, .15), (-.3, -.9, .15), (.35, 0, 0))]
    bm.faces.new((v[0], v[1], v[3])); bm.faces.new((v[0], v[3], v[2])); bm.to_mesh(me); bm.free()
    b = kit.link(bpy.data.objects.new('bird', me)); b.data.materials.append(BIRDM); b.scale = (.5, .5, .5)
    dr = b.driver_add('scale', 1).driver; dr.expression = f'0.5*(0.55+0.45*sin(frame*0.9+{k}))'
    BIRDS.append(b)
# snowflakes (winter) / dust motes: one mesh of tiny quads
def speck_cloud(n, span, r, name, col, stren):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for _ in range(n):
        c = Vector((random.uniform(-span[0], span[0]), random.uniform(-span[1], span[1]), random.uniform(-span[2], span[2])))
        rr = r * random.uniform(.5, 1.4)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rr, matrix=Matrix.Translation(c))
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new(name, me))
    ob.data.materials.append(M(name + 'm', col, .5, emit=col, es=stren)); return ob
SNOWF = speck_cloud(2500, (40, 40, 25), .035, 'snowflakes', (.9, .95, 1), .3)
to_coll(TOWN_OBJS + [o for o, _ in CAST] + BIRDS, C_TOWN)
C_SNOW = coll('snow'); to_coll([SNOWF], C_SNOW)

# ------------------------------------------------------------------ BEACH set (equator, meters)
C_BEACH = coll('beach'); before = set(o.name for o in bpy.data.objects)
SAND = kit.mat_pbr('sand'); bsdf(SAND).inputs['Base Color'].default_value = (.36, .26, .16, 1); nz_mat(SAND, 3, .15)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); sd = bpy.context.object; sd.scale = (3000, 3000, 1); sd.data.materials.append(SAND)
sub = sd.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 6; sub.render_levels = 6
tx = bpy.data.textures.new('dune', 'CLOUDS'); tx.noise_scale = 30; dp = sd.modifiers.new('d', 'DISPLACE'); dp.texture = tx; dp.strength = 1.2
SEA = bpy.data.materials.new('seawater'); nt, N, L = kit.nodes(SEA); o_ = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
bs.inputs['Base Color'].default_value = (.0, .05, .07, 1); bs.inputs['Roughness'].default_value = .06; bs.inputs['IOR'].default_value = 1.333
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs['Vector'])
drv = mp.inputs['Location'].driver_add('default_value', 0).driver; drv.expression = 'frame*0.04'
wvn = N.new('ShaderNodeTexWave'); wvn.inputs['Scale'].default_value = .08; wvn.inputs['Distortion'].default_value = 6; wvn.inputs['Detail'].default_value = 6
L.new(mp.outputs[0], wvn.inputs['Vector']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(wvn.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
L.new(bs.outputs[0], o_.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -60, .9)); sea = bpy.context.object; sea.scale = (4000, 2000, 1); sea.location = (0, -1045, .9); sea.data.materials.append(SEA)
# foam line
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -46, .95)); fo = bpy.context.object; fo.scale = (4000, 2.0, 1); fo.data.materials.append(M('foam', (.9, .93, .95), .6))
fd = fo.driver_add('location', 1).driver; fd.expression = '-46 + 1.2*sin(frame*0.08)'
PALMS = []; FROND = M('frond', (.08, .22, .05), .6); FROND.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .2
TRUNK = M('palmtrunk', (.35, .26, .16), .9)
def palm(x, y, h, lean, yaw):
    root = kit.link(bpy.data.objects.new('palm', None)); root.location = (x, y, 0); root.rotation_euler = (0, 0, yaw)
    sway = kit.link(bpy.data.objects.new('palm_sway', None), root)
    dr = sway.driver_add('rotation_euler', 0).driver; dr.expression = f'0.03*sin(frame*0.05+{x:.1f})'
    pts = [(lean * (k / 8) ** 1.6 * h * .35, 0, h * k / 8) for k in range(9)]
    cu = bpy.data.curves.new('trunk', 'CURVE'); cu.dimensions = '3D'; sp_ = cu.splines.new('POLY'); sp_.points.add(len(pts) - 1)
    for p_, c_ in zip(sp_.points, pts): p_.co = (*c_, 1)
    cu.bevel_depth = .22; cu.bevel_resolution = 3; tr_ = kit.link(bpy.data.objects.new('trunk', cu)); tr_.parent = sway; tr_.data.materials.append(TRUNK)
    top = Vector(pts[-1])
    for k in range(9):
        a = 2 * math.pi * k / 9
        me = bpy.data.meshes.new('frond'); bm = bmesh.new(); L_ = random.uniform(3.2, 4.4)
        prev = None
        for j in range(9):
            t = j / 8; px = L_ * t; pz = .8 * t - 2.2 * t * t; wdt = .55 * math.sin(math.pi * min(1, t * 1.1))
            a_ = bm.verts.new((px, -wdt, pz)); b_ = bm.verts.new((px, wdt, pz - .05))
            if prev: bm.faces.new((prev[0], prev[1], b_, a_))
            prev = (a_, b_)
        bm.to_mesh(me); bm.free(); fr_ = kit.link(bpy.data.objects.new('frond', me)); fr_.parent = sway; fr_.location = top; fr_.rotation_euler = (0, 0, a)
        fr_.data.materials.append(FROND); s_ = fr_.modifiers.new('s', 'SOLIDIFY'); s_.thickness = .03
        dd = fr_.driver_add('rotation_euler', 1).driver; dd.expression = f'0.06*sin(frame*0.11+{k + x:.1f})'
    PALMS.append(root)
for k in range(9):
    palm(random.uniform(-40, 40), random.uniform(-14, 18), random.uniform(7, 11), random.uniform(.4, 1.2), random.uniform(0, 6.3))
# stilt hut + boats
bpy.ops.mesh.primitive_cube_add(size=1, location=(16, 8, 2.6)); hut = bpy.context.object; hut.scale = (5, 4, 2.4); hut.data.materials.append(WOOD)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4.4, depth=2.4, location=(16, 8, 5.0), rotation=(0, 0, math.pi / 4)); ht = bpy.context.object; ht.scale = (1.2, 1, 1); ht.data.materials.append(M('thatch', (.45, .35, .18), .95))
for px, py in ((13.8, 6.3), (18.2, 6.3), (13.8, 9.7), (18.2, 9.7)):
    bpy.ops.mesh.primitive_cylinder_add(radius=.12, depth=1.4, location=(px, py, .7)); bpy.context.object.data.materials.append(WOOD)
BOATS = []
for k, (bx, by) in enumerate(((-18, -70), (26, -110), (-60, -160))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(bx, by, 1.0)); bt = bpy.context.object; bt.scale = (3.5, 1.0, .5); bt.data.materials.append(M(f'boat{k}', CAR_COLS[k], .5))
    bd = bt.driver_add('location', 2).driver; bd.expression = f'1.0+0.12*sin(frame*0.1+{k})'; BOATS.append(bt)
for k in range(6):
    palm(random.choice((-1, 1)) * random.uniform(4, 12), random.uniform(2, 9), random.uniform(6, 9), random.uniform(.6, 1.3), random.uniform(0, 6.3))
for k, (ux, uy) in enumerate(((-6, -12), (7, -16), (-14, -22))):
    bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=2.4, location=(ux, uy, 1.2)); bpy.context.object.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1.6, depth=.6, location=(ux, uy, 2.5)); bpy.context.object.data.materials.append(M(f'umb{k}', CAR_COLS[k + 1], .6))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(ux + 1, uy, .3)); tw = bpy.context.object; tw.scale = (1.8, .8, .05); tw.data.materials.append(M(f'towel{k}', CAR_COLS[(k + 3) % 5], .8))
for k in range(25):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(.3, 1.4), location=(random.uniform(-60, 60), random.uniform(-44, -30), .4)); rk = bpy.context.object
    rk.scale = (1, random.uniform(.6, 1.3), random.uniform(.4, .8)); rk.data.materials.append(kit.mat_pbr('rock'))
WRACK = M('wrack', (.04, .07, .03), .7); rw = random.Random(31)
for k in range(260):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(rw.uniform(-40, 40), -31 + rw.gauss(0, .35), .06)); wk = bpy.context.object
    wk.scale = (rw.uniform(.3, 1.2), rw.uniform(.08, .3), .05); wk.rotation_euler = (0, 0, rw.uniform(0, 3.14)); wk.data.materials.append(WRACK)
BEACH_OBJS = new_objs(before)
NORA_B, NBP = kit.character('nora', (0, 0, .3), 1.65)
to_coll(BEACH_OBJS + [NORA_B], C_BEACH)

# ------------------------------------------------------------------ helpers (from the rings video)
def lights(win, lamp, car_):
    bsdf(WINM).inputs['Emission Strength'].default_value = win
    bsdf(BULB).inputs['Emission Strength'].default_value = lamp * 6
    for l_ in LAMPS: l_.data.energy = lamp * 300
    bsdf(HEAD).inputs['Emission Strength'].default_value = car_ * 20; bsdf(TAIL).inputs['Emission Strength'].default_value = car_ * 8
    for l_ in CARLIGHTS: l_.data.energy = car_ * 2500
def place(o, loc, yaw=0.0): o.location = loc; o.rotation_euler = (0, 0, math.radians(yaw))
def look_up(P, f0, f1, pitch=-40, yaw=0.0, f_turn=None):
    """head tilts up to the sky (with anticipation and a small settle)"""
    h = P['head']; ft = f_turn or f0
    key(h, 'rotation_euler', ft, (0, math.radians(-5), math.radians(-90)))
    key(h, 'rotation_euler', ft + 9, (math.radians(yaw), math.radians(pitch - 5), math.radians(-90)))
    key(h, 'rotation_euler', ft + 14, (math.radians(yaw), math.radians(pitch), math.radians(-90)))
    key(h, 'rotation_euler', f1, (math.radians(yaw * .8), math.radians(pitch + 3), math.radians(-90)))
def point_up(P, f, side='arm_r'):
    a = P[side]; sgn = 1 if side == 'arm_r' else -1
    key(a, 'rotation_euler', f, (0, sgn * math.radians(12), 0)); key(a, 'rotation_euler', f + 6, (math.radians(-165), sgn * math.radians(5), 0))
    key(a, 'rotation_euler', f + 10, (math.radians(-150), sgn * math.radians(8), 0))
def point_back(P, f, side='arm_r'):
    a = P[side]; sgn = 1 if side == 'arm_r' else -1
    key(a, 'rotation_euler', f, (0, sgn * math.radians(12), 0)); key(a, 'rotation_euler', f + 6, (math.radians(160), sgn * math.radians(-10), 0))
    key(a, 'rotation_euler', f + 10, (math.radians(145), sgn * math.radians(-6), 0))
def walk(o, P, f0, f1, p0, p1, yaw):
    key(o, 'location', f0, Vector(p0), 'LINEAR'); key(o, 'location', f1, Vector(p1), 'LINEAR'); o.rotation_euler = (0, 0, math.radians(yaw))
    for f in range(f0, f1 + 1, 6):
        s = 1 if ((f - f0) // 6) % 2 else -1
        key(P['leg_l'], 'rotation_euler', f, (math.radians(25 * s), 0, 0)); key(P['leg_r'], 'rotation_euler', f, (math.radians(-25 * s), 0, 0))
        key(P['arm_l'], 'rotation_euler', f, (math.radians(-20 * s), -math.radians(12), 0)); key(P['arm_r'], 'rotation_euler', f, (math.radians(20 * s), math.radians(12), 0))
def birds(f0, f1, start, vel, spread=6.0):
    for k, b in enumerate(BIRDS):
        off = Vector((random.uniform(-spread, spread), random.uniform(-spread, spread) * .4, random.uniform(-spread, spread) * .5))
        key(b, 'location', f0, Vector(start) + off, 'LINEAR'); key(b, 'location', f1, Vector(start) + off + Vector(vel) * (f1 - f0) / 24, 'LINEAR')
        b.rotation_euler = (0, 0, math.atan2(vel[1], vel[0]))
def drive(f0, f1, x0, x1, y=-2.2):
    key(DRIVER, 'location', f0, Vector((x0, y, 0)), 'LINEAR'); key(DRIVER, 'location', f1, Vector((x1, y, 0)), 'LINEAR'); DRIVER.rotation_euler = (0, 0, 0 if x1 > x0 else math.pi)
def snow_follow(f0, f1, center, fall=3.0):
    key(SNOWF, 'location', f0, Vector(center) + Vector((0, 0, 4)), 'LINEAR'); key(SNOWF, 'location', f1, Vector(center) + Vector((1.2, 0, 4 - fall * (f1 - f0) / 24)), 'LINEAR')

# =================================================================== NEW for the Moon video
# ---- worlds (one palette: blue hour)
W = {
    'blue': sky_world('blue', -1.8, 175, .9, air=1.3, aer=1.8, night_stars=.4),          # sun just below the north horizon, Moon rising south
    'tropic': sky_world('tropic', 38, 120, .09, air=1.0, aer=.6),
    'cut': sky_world('cut', -2.0, 180, .7, air=1.2, aer=1.5, night_stars=.4),
}
kit.world(strength=.5); W['space'] = sc.world
SKYW_ANC = sky_world('ancient', 8, 60, .12, air=1.4, aer=2.2, ozone=.2)                       # no ozone layer to speak of 1.4 Gya: redder light
W['ancient'] = SKYW_ANC; ANC_SKYNODE = [n for n in SKYW_ANC.node_tree.nodes if n.type == 'TEX_SKY'][0]

# ---- trim the town so a harbor + sea sit at its south end (x < -80)
for o in list(TOWN_OBJS):
    if o.type == 'MESH' and o.dimensions.x > 500:          # ground, road, sidewalks: span x = -80 .. 700
        o.scale.x = 780; o.location.x = 310
for o in list(TOWN_OBJS):
    if o.name in bpy.data.objects and o.parent is None and o.location.x < -78 and o.dimensions.x < 500 and o not in (DRIVER,):
        for ch in list(o.children_recursive): bpy.data.objects.remove(ch)
        bpy.data.objects.remove(o)
def alive(o):
    try: o.name; return True
    except ReferenceError: return False
LAMPS = [l for l in LAMPS if alive(l)]
TOWN_OBJS = [o for o in bpy.data.objects if o.name in C_TOWN.objects]
PARKED = [o for o in C_TOWN.objects if o.type == 'EMPTY' and o.name.startswith('car') and o != DRIVER]
C_HARB = coll('harbor'); before = set(o.name for o in bpy.data.objects)
SEAWALLM = M('seawall', (.42, .41, .4), .85); nz_mat(SEAWALLM, 2, .2)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-81, 0, -.6)); swl = bpy.context.object; swl.scale = (3, 1400, 3.2); swl.data.materials.append(SEAWALLM)
for k in range(-60, 61):
    bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=1.1, location=(-80, k * 2.5, 1.5)); bpy.context.object.data.materials.append(M('rail', (.05, .06, .07), .4, .8))
bpy.ops.mesh.primitive_cube_add(size=1, location=(-80, 0, 2.0)); rl = bpy.context.object; rl.scale = (.08, 300, .08); rl.data.materials.append(M('rail2', (.05, .06, .07), .4, .8))
TSEA = bpy.data.objects.new('town_sea', bpy.data.meshes.new('tsea')); kit.link(TSEA)
bm = bmesh.new(); [bm.verts.new(v) for v in ((-82, -30000, 0), (-30000, -30000, 0), (-30000, 30000, 0), (-82, 30000, 0))]; bm.faces.new(bm.verts); bm.to_mesh(TSEA.data); bm.free()
TSEA.location.z = -1.0; TSEA.data.materials.append(SEA)
# jetty + lighthouse (silhouette against the Moon)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-150, -16, .2)); jt = bpy.context.object; jt.scale = (140, 5, 2.4); jt.data.materials.append(SEAWALLM)
LH_W = M('lh_white', (.85, .84, .8), .6); LH_R = M('lh_red', (.55, .06, .05), .6)
for k in range(6):
    bpy.ops.mesh.primitive_cone_add(radius1=2.4 - k * .22, radius2=2.4 - (k + 1) * .22, depth=2.6, location=(-215, -16, 1.4 + 1.3 + k * 2.6)); bpy.context.object.data.materials.append(LH_R if k % 2 else LH_W)
bpy.ops.mesh.primitive_cylinder_add(radius=1.25, depth=2.2, location=(-215, -16, 18.3)); bpy.context.object.data.materials.append(M('lh_glass', (1, .9, .6), .2, emit=(1, .85, .5), es=14))
bpy.ops.mesh.primitive_cone_add(radius1=1.6, depth=1.6, location=(-215, -16, 20.2)); bpy.context.object.data.materials.append(LH_R)
# moored boats bobbing in the harbor
HBOATS = []
for k, (bx, by) in enumerate(((-110, 18), (-125, 30), (-100, 42), (-140, 8), (-118, -40))):
    bt = kit.link(bpy.data.objects.new('hboat', None)); bt.location = (bx, by, -1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1); h_ = bpy.context.object; h_.scale = (4.2, 1.4, .7); h_.parent = bt; h_.data.materials.append(M(f'hb{k}', CAR_COLS[k % 5], .45))
    bpy.ops.mesh.primitive_cylinder_add(radius=.06, depth=7, location=(0, 0, 3.5)); bpy.context.object.parent = bt; bpy.context.object.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-.6, 0, .9)); cb_ = bpy.context.object; cb_.scale = (1.6, 1.1, .8); cb_.parent = bt; cb_.data.materials.append(TRIM)
    dz = bt.driver_add('location', 2).driver; dz.expression = f'BASEZ+0.25*sin(frame*0.09+{k})'
    v = dz.variables.new(); v.name = 'BASEZ'; v.targets[0].id_type = 'OBJECT'; v.targets[0].id = TSEA; v.targets[0].data_path = 'location.z'
    dr = bt.driver_add('rotation_euler', 0).driver; dr.expression = f'0.06*sin(frame*0.07+{k * 2})'
    HBOATS.append(bt)
# the flood: a water sheet whose +X edge advances up the street, with a foam front
FLOOD = bpy.data.objects.new('flood', bpy.data.meshes.new('flood')); kit.link(FLOOD)
bm = bmesh.new(); [bm.verts.new(v) for v in ((0, -60, 0), (-400, -60, 0), (-400, 60, 0), (0, 60, 0))]; bm.faces.new(bm.verts); bm.to_mesh(FLOOD.data); bm.free()
FLOOD.data.materials.append(SEA)
FOAMM = M('foamt', (.85, .9, .92), .5, emit=(.6, .7, .8), es=.15)
FOAM_F = kit.link(bpy.data.objects.new('foamfront', bpy.data.meshes.new('ff'))); bm = bmesh.new()
rnd_ = random.Random(4)
for k in range(7000):
    c = Vector((rnd_.uniform(-3.5, 0), rnd_.uniform(-60, 60), rnd_.uniform(0, .2) * (1 + rnd_.random())))
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rnd_.uniform(.02, .07), matrix=Matrix.Translation(c))
bm.to_mesh(FOAM_F.data); bm.free(); FOAM_F.data.materials.append(FOAMM); FOAM_F.parent = FLOOD; FOAM_F.scale = (1, 1, .35)
SPRAY = []   # spray bursts over the seawall
for k in range(4):
    sp_ = speck_cloud(1400, (5, 22, 4), .2, f'spray{k}', (.85, .92, 1.0), .35); sp_.location = (-80, -30 + k * 20, -10); SPRAY.append(sp_)
SWELL = kit.link(bpy.data.objects.new('swell', None))
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=7, depth=420, rotation=(math.pi / 2, 0, 0)); sw_ = bpy.context.object; sw_.scale = (1.0, 1, .8); sw_.parent = SWELL; sw_.data.materials.append(SEA)
swd = sw_.modifiers.new('d', 'DISPLACE'); txs = bpy.data.textures.new('swell', 'CLOUDS'); txs.noise_scale = 3; swd.texture = txs; swd.strength = .8
CREST = speck_cloud(1600, (2.5, 210, 1.2), .3, 'crest', (.9, .95, 1.0), .3); CREST.parent = SWELL; CREST.location = (1.5, 0, 5.6)
SWELL.location = (-110, 0, -12)
to_coll(new_objs(before), C_HARB)

# ---- the volcano across the bay (south-west, far), for 'eruptions'
C_VOLC = coll('volcano'); before = set(o.name for o in bpy.data.objects)
VX, VY = -5200, 2600
bpy.ops.mesh.primitive_cone_add(vertices=128, radius1=2600, radius2=180, depth=1300, location=(VX, VY, 600)); vc = bpy.context.object
vc.data.materials.append(kit.mat_pbr('rock')); sb = vc.modifiers.new('s', 'SUBSURF'); sb.levels = 3; sb.render_levels = 3
vd = vc.modifiers.new('d', 'DISPLACE'); txv = bpy.data.textures.new('volc', 'CLOUDS'); txv.noise_scale = 300; vd.texture = txv; vd.strength = 90
LAVA = kit.mat_emit('lava', (1, .32, .05), 0.0); LAVA_N = [n for n in LAVA.node_tree.nodes if n.type == 'EMISSION'][0]
for k in range(5):   # lava rivers down the flank
    a = math.radians(-160 + k * 22); pts = []
    for j in range(12):
        t = j / 11; r = 180 + t * 1700; pts.append((VX + r * math.cos(a + .15 * math.sin(t * 6 + k)), VY + r * math.sin(a + .15 * math.sin(t * 6 + k)), 1250 - t * 1300 * (r / 2600) * 1.0 + 15))
    cu = bpy.data.curves.new('lava', 'CURVE'); cu.dimensions = '3D'; s_ = cu.splines.new('POLY'); s_.points.add(len(pts) - 1)
    for p_, c_ in zip(s_.points, pts): p_.co = (*c_, 1)
    cu.bevel_depth = 26 - k * 3; lv = kit.link(bpy.data.objects.new('lava', cu)); lv.data.materials.append(LAVA)
bpy.ops.mesh.primitive_uv_sphere_add(radius=170, location=(VX, VY, 1250)); cr_ = bpy.context.object; cr_.scale = (1, 1, .35); cr_.data.materials.append(LAVA)
ASH = kit.volume_cloud((VX, VY, 2600), (1400, 1400, 1600), .22, kind='smoke', seed=3)
VLIGHT = kit.link(bpy.data.objects.new('vlight', bpy.data.lights.new('vl', 'POINT'))); VLIGHT.location = (VX, VY, 1500); VLIGHT.data.color = (1, .4, .1); VLIGHT.data.energy = 0; VLIGHT.data.shadow_soft_size = 200
EJECTA = speck_cloud(500, (300, 300, 500), 9, 'ejecta', (1, .45, .1), 30); EJECTA.location = (VX, VY, 1900)
to_coll(new_objs(before), C_VOLC)

# ---- the Moon in the sky (real LRO map; emissive so its brightness can be keyed: 2x closer = 4x brighter)
C_MOONSKY = coll('moonsky'); before = set(o.name for o in bpy.data.objects)
MS_ROOT, MS_SPIN, MS_MESH = kit.planet('moon', 1.0, 0.0)
mm = bpy.data.materials.new('moon_sky'); nt, N, Ln = kit.nodes(mm); o_ = N.new('ShaderNodeOutputMaterial'); uv = N.new('ShaderNodeTexCoord')
tx_ = kit._img(N, 'moon.jpg', vec=uv.outputs['UV'], L=Ln); tn = N.new('ShaderNodeMix'); tn.data_type = 'RGBA'; tn.blend_type = 'MULTIPLY'; tn.inputs['Factor'].default_value = 1
Ln.new(tx_.outputs['Color'], tn.inputs[6]); tn.inputs[7].default_value = (1, .88, .68, 1)
em = N.new('ShaderNodeEmission'); Ln.new(tn.outputs[2], em.inputs['Color']); MSTR = em.inputs['Strength']; MSTR.default_value = 3.0
Ln.new(em.outputs[0], o_.inputs[0]); MS_MESH.data.materials.clear(); MS_MESH.data.materials.append(mm)
MS_MESH.visible_shadow = False; MS_MESH.visible_diffuse = False; MS_MESH.visible_glossy = True
GHOST = None
bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.08, major_segments=160, minor_segments=8); GHOST = bpy.context.object; GHOST.name = 'ghost_today'
GHOST.data.materials.append(kit.mat_emit('ghost', (.75, .9, 1), 6)); GHOST.visible_shadow = False
MOONLAMP = SUN.copy(); MOONLAMP.data = SUN.data.copy(); kit.link(MOONLAMP); MOONLAMP.name = 'moonlight'
to_coll(new_objs(before), C_MOONSKY)
MOON_ANG = .2591   # today's angular radius, degrees (mean distance)
def sky_moon(factor, elev, az, D=30000.0, f=None, bright=None):
    """put the Moon at true angular size x factor in the ground sets' sky"""
    d = Vector(sun_dir(elev, az)).normalized(); R = D * math.tan(math.radians(MOON_ANG * factor))
    MS_ROOT.location = d * D; MS_ROOT.scale = (R, R, R)
    MS_ROOT.rotation_euler = (-d).to_track_quat('-Y', 'Z').to_euler()
    GHOST.location = d * (D * .999); r0 = D * math.tan(math.radians(MOON_ANG)); GHOST.scale = (r0, r0, r0)
    GHOST.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    MOONLAMP.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    if f is not None:
        MS_ROOT.keyframe_insert('location', frame=f); MS_ROOT.keyframe_insert('scale', frame=f)
    if bright is not None:
        MSTR.default_value = bright
        if f is not None: MSTR.keyframe_insert('default_value', frame=f)
    MOONLAMP.data.energy = .06 * factor * factor; MOONLAMP.data.color = (.75, .85, 1.0)

# ---- island (line 5)
C_ISL = coll('island'); before = set(o.name for o in bpy.data.objects)
IX = 8000
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=96, ring_count=48, location=(IX, 0, -1.2)); isl = bpy.context.object; isl.scale = (34, 26, 4.6); isl.data.materials.append(SAND)
dd_ = isl.modifiers.new('d', 'DISPLACE'); tx5 = bpy.data.textures.new('isl', 'CLOUDS'); tx5.noise_scale = .5; dd_.texture = tx5; dd_.strength = .25
pb4 = set(o.name for o in bpy.data.objects)
for k in range(7): palm(IX + random.uniform(-14, 14), random.uniform(-9, 9), random.uniform(7, 10), random.uniform(.3, 1.0), random.uniform(0, 6.3))
for o in new_objs(pb4):
    if o.parent is None: o.location.z = 2.6
bpy.ops.mesh.primitive_cube_add(size=1, location=(IX + 8, -4, 4.4)); hut2 = bpy.context.object; hut2.scale = (5, 4, 2.4); hut2.data.materials.append(WOOD)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4.4, depth=2.4, location=(IX + 8, -4, 6.8), rotation=(0, 0, math.pi / 4)); bpy.context.object.data.materials.append(M('thatch2', (.45, .35, .18), .95))
for px, py in ((-2, -1.6), (2, -1.6), (-2, 1.6), (2, 1.6)):
    bpy.ops.mesh.primitive_cylinder_add(radius=.12, depth=2.6, location=(IX + 8 + px, -4 + py, 2.2)); bpy.context.object.data.materials.append(WOOD)
ISEA = bpy.data.objects.new('isl_sea', bpy.data.meshes.new('isea')); kit.link(ISEA)
bm = bmesh.new(); [bm.verts.new(v) for v in ((-6000, -6000, 0), (6000, -6000, 0), (6000, 6000, 0), (-6000, 6000, 0))]; bm.faces.new(bm.verts); bm.to_mesh(ISEA.data); bm.free()
ISEA.location = (IX, 0, 1.2); SHALLOW = bpy.data.materials.new('shallow'); SHALLOW.node_tree.nodes.clear() if False else None
ISEA.data.materials.append(SEA)
bpy.ops.mesh.primitive_plane_add(size=1, location=(IX, 0, -3)); rf = bpy.context.object; rf.scale = (260, 260, 1); rf.data.materials.append(M('reef', (.05, .35, .33), .6))
to_coll(new_objs(before), C_ISL)

# ---- cutaway: the ground under your feet flexing (line 6), a DIAGRAM block
C_CUT = coll('cutaway'); before = set(o.name for o in bpy.data.objects)
CX0 = -5000
STRATA = [(M('soil', (.2, .13, .07), .9), 1.2), (M('clay', (.45, .28, .15), .9), 2.5), (M('sandst', (.62, .48, .3), .9), 3.0), (M('bedrock', (.25, .24, .26), .8), 5.3)]
GRASS2 = M('grass2', (.08, .2, .05), .85)
NSL = 36; SLW = .8; CUT_ROOTS = []
for k in range(NSL):
    x = CX0 + (k - NSL / 2) * SLW; root = kit.link(bpy.data.objects.new(f'slice{k}', None)); root.location = (x, 0, -12)
    z = 0
    for m_, h in reversed(STRATA):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z + h / 2)); c_ = bpy.context.object; c_.scale = (SLW * 1.002, 14, h); c_.parent = root; c_.data.materials.append(m_); z += h
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z + .05)); g_ = bpy.context.object; g_.scale = (SLW * 1.002, 14, .1); g_.parent = root; g_.data.materials.append(GRASS2)
    dr = root.driver_add('scale', 2).driver; dr.expression = f'1+0.05*sin(frame*0.22-{k * .32:.2f})'
    CUT_ROOTS.append(root)
def ride(o, k, base_z=0.0):   # an object riding the heaving top of slice k
    dr = o.driver_add('location', 2).driver; dr.expression = f'{base_z}+12*0.05*sin(frame*0.22-{k * .32:.2f})'
CHOUSE = kit.link(bpy.data.objects.new('chouse', None)); CHOUSE.location = (CX0 + 4.5, 2, 0); ride(CHOUSE, 23)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2.4)); hb_ = bpy.context.object; hb_.scale = (5, 5, 4.8); hb_.parent = CHOUSE; hb_.data.materials.append(M('chw', (.72, .66, .52), .8))
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4.3, depth=2.6, location=(0, 0, 6.1), rotation=(0, 0, math.pi / 4)); bpy.context.object.parent = CHOUSE; bpy.context.object.data.materials.append(M('chr', (.2, .12, .1), .75))
for wx in (-1.3, 1.3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(wx, -2.52, 2.8)); w_ = bpy.context.object; w_.scale = (1, .05, 1.1); w_.parent = CHOUSE; w_.data.materials.append(WINM)
NORA_C, NCP = kit.character('nora', (CX0 - 2.0, -3.0, 0), 1.65); ride(NORA_C, 15)
TREE_C = kit.link(bpy.data.objects.new('ctree', None)); TREE_C.location = (CX0 - 9, 3, 0); ride(TREE_C, 7)
bpy.ops.mesh.primitive_cylinder_add(radius=.25, depth=3.5, location=(0, 0, 1.75)); bpy.context.object.parent = TREE_C; bpy.context.object.data.materials.append(BARK)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=2.2, location=(0, 0, 4.6)); bpy.context.object.parent = TREE_C; bpy.context.object.data.materials.append(LEAF)
CUTMOON_EMPTY = None
to_coll(new_objs(before) + [NORA_C], C_CUT)

# ---- space: Earth + Moon + exaggerated tidal bulge
C_SPACE = coll('space'); before = set(o.name for o in bpy.data.objects)
SUN_SPACE = Vector((-.35, -.75, .35)).normalized(); ER = 2.0
E_ROOT, E_SPIN = kit.earth(R=ER, sun_dir=tuple(SUN_SPACE), tilt_deg=23.4, face_lon=-155)
SM_ROOT, SM_SPIN, SM_MESH = kit.planet('moon', ER * .2727, 6.7)
bpy.ops.mesh.primitive_uv_sphere_add(radius=ER * 1.012, segments=128, ring_count=64); BULGE = bpy.context.object; BULGE.name = 'bulge'
bm_ = bpy.data.materials.new('bulge'); nt, N, Ln = kit.nodes(bm_); o_ = N.new('ShaderNodeOutputMaterial')
gl = N.new('ShaderNodeBsdfPrincipled'); gl.inputs['Base Color'].default_value = (.05, .35, .6, 1); gl.inputs['Roughness'].default_value = .15
gl.inputs['Emission Color'].default_value = (.15, .6, 1, 1); gl.inputs['Emission Strength'].default_value = .35
lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .2; tr_ = N.new('ShaderNodeBsdfTransparent'); mx_ = N.new('ShaderNodeMixShader')
mr_ = N.new('ShaderNodeMapRange'); mr_.inputs['To Min'].default_value = .04; mr_.inputs['To Max'].default_value = .7; Ln.new(lw.outputs['Facing'], mr_.inputs[0])
Ln.new(mr_.outputs[0], mx_.inputs['Fac']); Ln.new(tr_.outputs[0], mx_.inputs[1]); Ln.new(gl.outputs[0], mx_.inputs[2]); Ln.new(mx_.outputs[0], o_.inputs[0])
BULGE.data.materials.append(bm_); BULGE.visible_shadow = False; kit.smooth(BULGE, 0)
ORBIT = kit.link(bpy.data.objects.new('orbit', bpy.data.meshes.new('orbit'))); bm = bmesh.new()
for k in range(0, 192, 2):
    a0, a1 = 2 * math.pi * k / 192, 2 * math.pi * (k + 1) / 192
    v = [bm.verts.new((r * math.cos(a), r * math.sin(a), 0)) for a in (a0, a1) for r in (1, 1.004)]; bm.faces.new((v[0], v[1], v[3], v[2]))
bm.to_mesh(ORBIT.data); bm.free(); ORBIT.data.materials.append(kit.mat_emit('orbitm', (.6, .8, 1), 2.5)); ORBIT.visible_shadow = False
ORBIT2 = ORBIT.copy(); kit.link(ORBIT2); ORBIT2.data = ORBIT.data.copy(); ORBIT2.data.materials.clear(); ORBIT2.data.materials.append(kit.mat_emit('orbitm2', (1, .7, .3), 3.0))
to_coll(new_objs(before), C_SPACE)
ORBIT.rotation_euler = (math.pi / 2, 0, 0); ORBIT2.rotation_euler = (math.pi / 2, 0, 0)
def moon_at(dist, ang, f=None, z=0.0):
    SM_ROOT.location = (dist * math.cos(ang), 0, dist * math.sin(ang))
    if f is not None: SM_ROOT.keyframe_insert('location', frame=f)
def bulge_to(ang, b, f=None):
    BULGE.rotation_euler = (0, -ang, 0); BULGE.scale = (1 + b, 1 - b * .45, 1 - b * .45)
    if f is not None: BULGE.keyframe_insert('scale', frame=f); BULGE.keyframe_insert('rotation_euler', frame=f)

# ---- Io + Jupiter
C_IO = coll('io'); before = set(o.name for o in bpy.data.objects)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=192, ring_count=96); IO = bpy.context.object; IO.name = 'io'
iom = bpy.data.materials.new('io'); nt, N, Ln = kit.nodes(iom); o_ = N.new('ShaderNodeOutputMaterial'); bs_ = N.new('ShaderNodeBsdfPrincipled'); tc_ = N.new('ShaderNodeTexCoord')
nz1 = N.new('ShaderNodeTexNoise'); nz1.inputs['Scale'].default_value = 4.5; nz1.inputs['Detail'].default_value = 10; nz1.inputs['Roughness'].default_value = .62; Ln.new(tc_.outputs['Object'], nz1.inputs['Vector'])
cr1 = N.new('ShaderNodeValToRGB'); Ln.new(nz1.outputs['Fac'], cr1.inputs[0]); e_ = cr1.color_ramp.elements
e_[0].position = .36; e_[0].color = (.42, .16, .04, 1); e_[1].position = .66; e_[1].color = (.95, .93, .78, 1); e3 = e_.new(.47); e3.color = (.85, .55, .1, 1); e4 = e_.new(.56); e4.color = (.95, .82, .25, 1)
vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 7; Ln.new(tc_.outputs['Object'], vor.inputs['Vector'])
spot = N.new('ShaderNodeMapRange'); spot.inputs['From Min'].default_value = .06; spot.inputs['From Max'].default_value = .1; Ln.new(vor.outputs['Distance'], spot.inputs[0])
mk = N.new('ShaderNodeMix'); mk.data_type = 'RGBA'; Ln.new(spot.outputs[0], mk.inputs['Factor']); mk.inputs[6].default_value = (.04, .03, .03, 1); Ln.new(cr1.outputs[0], mk.inputs[7])
Ln.new(mk.outputs[2], bs_.inputs['Base Color']); bs_.inputs['Roughness'].default_value = .9
bp_ = N.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = .25; Ln.new(nz1.outputs['Fac'], bp_.inputs['Height']); Ln.new(bp_.outputs[0], bs_.inputs['Normal'])
Ln.new(bs_.outputs[0], o_.inputs[0]); IO.data.materials.append(iom); kit.smooth(IO, 0)
IO_SPIN = kit.link(bpy.data.objects.new('io_spin', None)); IO.parent = IO_SPIN
PLUME = kit.link(bpy.data.objects.new('plume', bpy.data.meshes.new('plume'))); bm = bmesh.new(); rp = random.Random(8)
for k in range(2600):   # umbrella-shaped plume: particles on ballistic arcs (Pele/Tvashtar-like, ~300-400 km high on a 1,820 km-radius moon)
    a = rp.uniform(0, 2 * math.pi); s = rp.random() ** .7; t = rp.random()
    r = .22 * s * t; h = .2 * (1 - (2 * t - 1) ** 2) * (1 - .3 * s) + .004
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rp.uniform(.0015, .004), matrix=Matrix.Translation((r * math.cos(a), r * math.sin(a), h)))
bm.to_mesh(PLUME.data); bm.free(); PLUME.data.materials.append(kit.mat_emit('plumem', (.55, .7, 1), 3.5)); PLUME.visible_shadow = False
PLUME.parent = IO; PLUME.location = (0, 0, 1.0)
PL2 = PLUME.copy(); kit.link(PL2); PL2.parent = IO; PL2.location = Vector((.62, -.5, .6)).normalized(); PL2.rotation_euler = PL2.location.to_track_quat('Z', 'Y').to_euler(); PL2.scale = (.7, .7, .7)
PLUME.location = Vector((-.2, -.75, .63)).normalized(); PLUME.rotation_euler = PLUME.location.to_track_quat('Z', 'Y').to_euler()
for pl_ in (PLUME, PL2):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.03); hs = bpy.context.object; hs.parent = IO; hs.location = pl_.location * 1.0; hs.data.materials.append(kit.mat_emit('hot', (1, .35, .05), 25))
J_ROOT, J_SPIN, J_MESH = kit.planet('jupiter', 11.0, 3.1); J_ROOT.location = (18, 42, 6)
to_coll(new_objs(before), C_IO)

# ---- ancient shore, 1.4 billion years ago: bare rock, shallow sea, stromatolite mounds (microbial mats), a racing sun
C_ANC = coll('ancient'); before = set(o.name for o in bpy.data.objects)
AX = -9000
ter2 = kit.terrain(size=900, height=14, scale=3, kind='rock', seed=5, res=7); ter2.location = (AX - 490, 0, -4)
ASEA = bpy.data.objects.new('anc_sea', bpy.data.meshes.new('asea')); kit.link(ASEA)
bm = bmesh.new(); [bm.verts.new(v) for v in ((-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0))]; bm.faces.new(bm.verts); bm.to_mesh(ASEA.data); bm.free()
ASEA.location = (AX + 2900, 0, .3); ASEA.data.materials.append(SEA)
STROM = M('strom', (.33, .3, .24), .8)
nt = STROM.node_tree; wvs = nt.nodes.new('ShaderNodeTexWave'); wvs.wave_type = 'BANDS'; wvs.bands_direction = 'Z'; wvs.inputs['Scale'].default_value = 6
tcs = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tcs.outputs['Object'], wvs.inputs['Vector'])
crs = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(wvs.outputs['Fac'], crs.inputs[0]); crs.color_ramp.elements[0].color = (.2, .18, .14, 1); crs.color_ramp.elements[1].color = (.45, .4, .3, 1)
nt.links.new(crs.outputs[0], bsdf(STROM).inputs['Base Color'])
MAT_G = M('mat_green', (.12, .2, .08), .6)
rs_ = random.Random(14)
for k in range(46):
    x = AX + rs_.uniform(-5, 70); y = rs_.uniform(-40, 40); s = rs_.uniform(.5, 1.6)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16, location=(x, y, .05)); st_ = bpy.context.object; st_.scale = (s, s * rs_.uniform(.8, 1.2), s * .65)
    st_.data.materials.append(STROM if k % 3 else MAT_G); kit.smooth(st_, 0)
to_coll(new_objs(before), C_ANC)
ANC_FOAM = None

SETS = {'town': [C_TOWN, C_HARB, C_MOONSKY], 'townv': [C_TOWN, C_HARB, C_MOONSKY, C_VOLC], 'beach': [C_BEACH, C_MOONSKY], 'island': [C_ISL],
        'cut': [C_CUT, C_MOONSKY], 'space': [C_SPACE], 'io': [C_IO], 'ancient': [C_ANC, C_MOONSKY]}
ALLC = [C_TOWN, C_HARB, C_MOONSKY, C_VOLC, C_BEACH, C_ISL, C_CUT, C_SPACE, C_IO, C_ANC, C_SNOW]
def use_set(name, extra=()):
    on = set(SETS[name]) | set(extra)
    for c in ALLC: c.hide_render = c not in on

fo.driver_remove('location', 1)
ANIMATED = [SWELL, CAM, TGT, cd, DRIVER, E_SPIN, SM_ROOT, BULGE, MS_ROOT, GHOST, FLOOD, TSEA, sea, fo, ISEA, IO_SPIN, PLUME, PL2, NORA, NORA_B, ASH, EJECTA, VLIGHT, SUN, MOONLAMP] + SPRAY + BIRDS + [o for o, _ in CAST] + PARKED
def reset_state():
    for o in ANIMATED: clear_anim(o)
    for _, P in CAST + [(NORA_B, NBP), (NORA_C, NCP)]:
        for k_ in ('head', 'arm_l', 'arm_r', 'leg_l', 'leg_r'): clear_anim(P[k_])
        P['head'].rotation_euler = (0, 0, math.radians(-90))
        P['arm_l'].rotation_euler = (0, -math.radians(12), 0); P['arm_r'].rotation_euler = (0, math.radians(12), 0)
        P['leg_l'].rotation_euler = (0, 0, 0); P['leg_r'].rotation_euler = (0, 0, 0)
    for m in (mm, LAVA, WINM, BULB, HEAD, TAIL):
        if m.node_tree.animation_data: m.node_tree.animation_data_clear()
    if SKYW_ANC.node_tree.animation_data: SKYW_ANC.node_tree.animation_data_clear()
    if SUN.data.animation_data: SUN.data.animation_data_clear()
    MSTR.default_value = 3.0; LAVA_N.inputs['Strength'].default_value = 0.0
    cd.dof.use_dof = False; cd.lens = 30; CAM.parent = None; TGT.parent = None
    CAM.delta_location = (0, 0, 0); TGT.delta_location = (0, 0, 0)
    GHOST.hide_render = True; ORBIT.hide_render = True; ORBIT2.hide_render = True; BULGE.hide_render = False
    FLOOD.location = (-500, 0, .32); TSEA.location.z = -1.0; SWELL.location = (-110, 0, -12)
    for s_ in SPRAY: s_.location.z = -30; s_.scale = (1, 1, 1)
    for b in BIRDS: b.location = (0, 0, -100)
    for o in PARKED: o.location.z = 0
    lights(0, 0, 0); DRIVER.location = (-300, -2.2, 0); SNOWF.location = (0, 0, -500)
    sea.location = (0, -1045, .15); fo.location = (0, -46, .2)
    VLIGHT.data.energy = 0; EJECTA.location = (VX, VY, -9000); ASH.location = (VX, VY, 2300); ASH.scale = (900, 900, 1300)
    PLUME.scale = (1, 1, 1); PL2.scale = (.7, .7, .7)
    sc.cycles.samples = SAMPLES
def blue_hour(win=4.0, lamp=1.0, car_=1.0):
    sc.world = W['blue']; set_sun(sun_dir(4, 180), .35, (1, .55, .55)); lights(win, lamp, car_)
def surge(f0, f1, x0, x1, burst_frames=()):
    key(FLOOD, 'location', f0, Vector((x0, 0, .32)), 'LINEAR'); key(FLOOD, 'location', f1, Vector((x1, 0, .32)), 'LINEAR')
    for j, fb in enumerate(burst_frames):
        s_ = SPRAY[j % len(SPRAY)]
        key(s_, 'location', fb - 1, Vector((-80, s_.location.y, -30)), 'CONSTANT'); key(s_, 'scale', fb, Vector((.3, .3, .3)))
        key(s_, 'location', fb, Vector((-80, s_.location.y, 1.5))); key(s_, 'location', fb + 10, Vector((-72, s_.location.y, 14))); key(s_, 'scale', fb + 10, Vector((1.4, 1, 1.6)))
        key(s_, 'location', fb + 24, Vector((-70, s_.location.y, 1)))
def spin_earth(f0, f1, deg=6.0):
    key(E_SPIN, 'rotation_euler', f0, (0, 0, 0), 'LINEAR'); key(E_SPIN, 'rotation_euler', f1, (0, 0, math.radians(deg) * (f1 - f0) / 48), 'LINEAR')
def recoil(P, f):
    key(P['arm_l'], 'rotation_euler', f, (0, -math.radians(12), 0)); key(P['arm_r'], 'rotation_euler', f, (0, math.radians(12), 0))
    key(P['arm_l'], 'rotation_euler', f + 5, (math.radians(-110), -math.radians(40), 0)); key(P['arm_r'], 'rotation_euler', f + 5, (math.radians(-110), math.radians(40), 0))
    key(P['arm_l'], 'rotation_euler', f + 9, (math.radians(-95), -math.radians(32), 0)); key(P['arm_r'], 'rotation_euler', f + 9, (math.radians(-95), math.radians(32), 0))

SHOTS = []
def shot(name, line, t0, t1, setname, extra=()):
    def deco(fn): SHOTS.append((name, line, t0, t1, setname, extra, fn)); return fn
    return deco
MEL, MAZ = 2.2, 0.15     # Moon low over the sea, a little east of due south
def maim(cam, elev_off=-2.0, az_off=0.0, el=None, az=None):
    """look-at point so the sky Moon sits elev_off/az_off degrees from frame center"""
    d = Vector(sun_dir((el if el is not None else MEL) + elev_off, (az if az is not None else MAZ) + az_off)).normalized()
    return tuple(Vector(cam) + d * 3000)
def swell(f0, f1, x0=-120, x1=-84, z0=-6, z1=-1.5):
    key(SWELL, 'location', f0, Vector((x0, 0, z0))); key(SWELL, 'location', f1, Vector((x1, 0, z1)))
HOOK_CAM = ((260, 3.0, 1.7), maim((260, 3.0, 1.7), -2.2))

# =================================================================== SHOTS
@shot('0a', 0, -XF, T(0), 'town')
def s0a(f0, f1):   # HOOK: telephoto down the street: a giant Moon on the sea horizon, the surge already over the seawall, spray exploding, fast push
    blue_hour(); sky_moon(2.0, MEL, MAZ, bright=4.0)
    surge(f0, f1, 216, 263); TSEA.location.z = .4
    place(LEO, (40, 2.5, 0), 180); kit.set_expr(LP, f0, 'scared'); walk(LEO, LP, f0, f1, (36, 2.5, 0), (52, 3.5, 0), 0)
    place(MIA, (60, -5.6, .16), 180); kit.set_expr(MP, f0, 'surprised'); recoil(MP, f0 - 6)
    swell(f0, f1, -112, -86, -4.5, -.8)
    camk(f0, HOOK_CAM[0], HOOK_CAM[1], 300); camk(f1, (240, 2.8, 1.8), maim((240, 2.8, 1.8), -2.0), 330)
    shake(f0 + 2, .003, 10); shake(f0 + 20, .002, 8); handheld(f0, f1, .0008, 1.5); dof(5.6, None, 200)
@shot('1a', 1, -XF, 1.2, 'town')
def s1a(f0, f1):   # behind Nora on the promenade: she points at the Moon; boats bob
    blue_hour(); sky_moon(2.0, MEL, MAZ, bright=4.0)
    place(NORA, (-62, 1.2, 0), 180); look_up(NP, f0, f1, -8, f_turn=f0 - 4); point_up(NP, f0 + 2); kit.set_expr(NP, f0, 'surprised')
    camk(f0, (-57.5, 1.9, 1.9), maim((-57.5, 1.9, 1.9), -4.0, 0), 40); camk(f1, (-58.6, 1.75, 1.85), maim((-58.6, 1.75, 1.85), -3.6, 0), 45); handheld(f0, f1, .002); dof(2.8, NORA)
@shot('1b', 1, 1.2, T(1), 'space')
def s1b(f0, f1):   # the Moon's orbit shrinks to half (not to scale): it glides in toward Earth
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 6); ORBIT.hide_render = False; ORBIT2.hide_render = False
    ORBIT.scale = (12, 12, 12); ORBIT2.scale = (6, 6, 6); moon_at(12, 1.25, f0); moon_at(6, 1.15, f1); bulge_to(1.2, .02)
    camk(f0, (3, -26, 4), (1.2, 0, 5.2), 30); camk(f1, (2.4, -22, 3.5), (1.0, 0, 4.0), 30); handheld(f0, f1, .002)
@shot('2a', 2, -XF, 2.0, 'town')
def s2a(f0, f1):   # telephoto: today's Moon (ghost ring) swells to twice as wide
    blue_hour(); sky_moon(1.0, MEL, MAZ, f=f0, bright=1.0); sky_moon(1.0, MEL, MAZ, f=f0 + 6, bright=1.0); sky_moon(2.0, MEL, MAZ, f=f1 - 8, bright=4.0); GHOST.hide_render = False
    camk(f0, (300, 1, 1.8), maim((300, 1, 1.8), -.3), 420); camk(f1, (300, 1, 1.8), maim((300, 1, 1.8), -.1), 440); handheld(f0, f1, .0005)
@shot('2b', 2, 2.0, T(2), 'town')
def s2b(f0, f1):   # ...and four times as bright: the street turns silver; Kai shields his eyes
    blue_hour(3.0, .8, 0); sky_moon(2.0, MEL, MAZ, bright=4.0); MOONLAMP.data.energy = .04; MOONLAMP.data.keyframe_insert('energy', frame=f0); MOONLAMP.data.energy = .4; MOONLAMP.data.keyframe_insert('energy', frame=f0 + 14)
    place(KAI, (10, 1.5, 0), 180); look_up(KP, f0, f1, -10, f_turn=f0 - 2); kit.set_expr(KP, f0 + 6, 'surprised')
    key(KP['arm_r'], 'rotation_euler', f0 + 4, (0, math.radians(12), 0)); key(KP['arm_r'], 'rotation_euler', f0 + 12, (math.radians(-150), math.radians(-25), 0))
    camk(f0, (4.8, 4.2, 1.2), (12, -.5, 1.6), 32); camk(f1, (5.6, 3.4, 1.25), (12, -.5, 1.55), 34); handheld(f0, f1, .003); dof(2.8, KAI)
@shot('3a', 3, -XF, 2.2, 'space')
def s3a(f0, f1):   # the ocean bulge grows as the Moon halves its distance (exaggerated, not to scale)
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 8); ORBIT2.hide_render = False; ORBIT2.scale = (6, 6, 6)
    moon_at(12, 1.2, f0); moon_at(6, 1.1, f1 - 4); bulge_to(1.2, .015, f0); bulge_to(1.1, .12, f1 - 4)
    camk(f0, (-2, -22, 2.5), (1.0, 0, 4.4), 30); camk(f1, (-1.5, -18, 2.0), (.8, 0, 3.4), 30); handheld(f0, f1, .002)
@shot('3b', 3, 2.2, T(3), 'space')
def s3b(f0, f1):   # close on Earth: the water pulled into a bulge toward the Moon, orbiting camera
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 8); moon_at(6, 1.1); bulge_to(1.1, .12)
    camk(f0, (1.0, -7.4, -.6), (.4, 0, 1.2), 30); camk(f1, (2.6, -6.8, -.4), (.4, 0, 1.2), 30); handheld(f0, f1, .002)
@shot('4a', 4, -XF, 2.3, 'beach')
def s4a(f0, f1):   # the beach: the sea runs far up past today's high-tide line (a line of seaweed), Nora backs away
    sc.world = W['blue']; set_sun(sun_dir(4, 180), .35, (1, .55, .55)); sky_moon(2.0, 5, -96, bright=4.0); MOONLAMP.data.energy = 2.5
    key(sea, 'location', f0, Vector((0, -1040, .15))); key(sea, 'location', f1, Vector((0, -1016, .3))); key(fo, 'location', f0, Vector((0, -41, .2))); key(fo, 'location', f1, Vector((0, -17, .34)))
    place(NORA_B, (-2, -27, .3), 0); walk(NORA_B, NBP, f0, f1, (-2, -27, .3), (-1.5, -18.5, .3), 90); kit.set_expr(NBP, f0, 'scared'); recoil(NBP, f0)
    camk(f0, (1.6, -13.5, .9), (-3, -40, 1.3), 34); camk(f1, (1.4, -12.5, .95), (-3, -40, 1.4), 36); dof(4.0, NORA_B); handheld(f0, f1, .003)
@shot('4b', 4, 2.3, T(4), 'town')
def s4b(f0, f1):   # the water pours up the street between parked cars, lamps reflected
    blue_hour(); sky_moon(2.0, MEL, MAZ, bright=4.0)
    surge(f0, f1, 4, 44); TSEA.location.z = .4
    for o in PARKED[:3]: key(o, 'location', f0, o.location.copy()); key(o, 'location', f1, o.location + Vector((2.0, 0, .15)))
    camk(f0, (30, -3.0, .55), (-40, 2, 1.2), 24); camk(f1, (34, -2.2, .6), (-40, 1, 1.5), 24); handheld(f0, f1, .003); dof(4, None, 14)
@shot('5a', 5, -XF, 1.9, 'island')
def s5a(f0, f1):   # drone orbit: a palm island as the sea climbs over it
    sc.world = W['tropic']; set_sun(sun_dir(38, 120), 3.6, (1, .9, .8))
    key(ISEA, 'location', f0, Vector((IX, 0, 1.2))); key(ISEA, 'location', f1, Vector((IX, 0, 3.6)))
    camk(f0, (IX + 52, -60, 28), (IX, 0, 2), 26); camk(f1, (IX + 70, -38, 24), (IX, 0, 2), 26); handheld(f0, f1, .002)
@shot('5b', 5, 1.9, T(5), 'island')
def s5b(f0, f1):   # low over the water: only palm tops and the hut roof left
    sc.world = W['tropic']; set_sun(sun_dir(38, 120), 3.6, (1, .9, .8))
    key(ISEA, 'location', f0, Vector((IX, 0, 3.7))); key(ISEA, 'location', f1, Vector((IX, 0, 4.4)))
    camk(f0, (IX + 34, -26, 5.2), (IX + 4, -2, 5), 24); camk(f1, (IX + 30, -22, 5.6), (IX + 4, -2, 5.2), 24); handheld(f0, f1, .003)
@shot('6a', 6, -XF, T(6), 'cut')
def s6a(f0, f1):   # cutaway diagram: the ground under Nora heaves in a slow wave (exaggerated)
    sc.world = W['cut']; set_sun(sun_dir(4, 180), .6, (1, .6, .55)); sky_moon(2.0, 9, 25, bright=4.0); MOONLAMP.data.energy = 2.0
    kit.set_expr(NCP, f0 + 8, 'worried'); NORA_C.rotation_euler = (0, 0, math.radians(-100))
    for k_, f in enumerate(range(f0, f1, 5)): key(NORA_C, 'rotation_euler', f, (math.radians(3 * (-1) ** k_), 0, math.radians(-100)))
    camk(f0, (CX0 + 5, -24, -1), (CX0, 0, -3.5), 24); camk(f1, (CX0 - 4, -23, .5), (CX0, 0, -3), 24); handheld(f0, f1, .002)
@shot('7a', 7, -XF, 1.5, 'town')
def s7a(f0, f1):   # quake: Leo stumbles, cars bounce, camera shakes hard
    blue_hour(); sky_moon(2.0, MEL, MAZ, bright=4.0)
    place(LEO, (20, 1.0, 0), 160); kit.set_expr(LP, f0, 'scared'); recoil(LP, f0)
    for k_, f in enumerate(range(f0, f1, 2)):
        key(LEO, 'rotation_euler', f, (math.radians(7 * (-1) ** k_), 0, math.radians(160)))
        for j, o in enumerate(PARKED[:4]): key(o, 'location', f, Vector((o.location.x, o.location.y, .08 * ((k_ + j) % 2))))
    camk(f0, (25.5, -2.2, 1.3), (19, 1.0, 1.0), 26); camk(f1, (24.5, -2.0, 1.2), (19, 1.0, 1.0), 28)
    for f in range(f0, f1, 6): shake(f, .02, 6)
    dof(2.8, LEO)
@shot('7b', 7, 1.5, T(7), 'townv')
def s7b(f0, f1):   # across the bay: the volcano erupts under the giant Moon
    blue_hour(); sky_moon(2.0, 9, -26, bright=4.0)
    keyv(LAVA_N.inputs['Strength'], f0, 3.0); keyv(LAVA_N.inputs['Strength'], f0 + 10, 30.0); VLIGHT.data.energy = 4e9
    key(EJECTA, 'location', f0, Vector((VX, VY, 1500))); key(EJECTA, 'location', f1, Vector((VX, VY, 2300))); key(EJECTA, 'scale', f0, Vector((.3, .3, .3))); key(EJECTA, 'scale', f1, Vector((1.3, 1.3, 1.3)))
    key(ASH, 'scale', f0, Vector((1100, 1100, 1200))); key(ASH, 'location', f0, Vector((VX, VY, 2300))); key(ASH, 'scale', f1, Vector((1500, 1500, 1800))); key(ASH, 'location', f1, Vector((VX, VY, 2800)))
    camk(f0, (-76, 0, 2.6), (VX, VY + 300, 700), 34); camk(f1, (-76, 0, 2.6), (VX, VY + 250, 780), 38); shake(f0 + 2, .004, 8); handheld(f0, f1, .001)
@shot('8a', 8, -XF, 2.7, 'io')
def s8a(f0, f1):   # Io, plumes rising, Jupiter looming behind
    sc.world = W['space']; set_sun((-1, -.4, .3), 5.0, (1, .97, .92))
    key(IO_SPIN, 'rotation_euler', f0, (0, 0, 0), 'LINEAR'); key(IO_SPIN, 'rotation_euler', f1, (0, 0, math.radians(14)), 'LINEAR')
    key(PLUME, 'scale', f0, Vector((.3, .3, .1))); key(PLUME, 'scale', f1, Vector((1, 1, 1.05)))
    camk(f0, (-1.4, -3.4, 1.0), (0, 0, .2), 34); camk(f1, (-.6, -3.6, 1.2), (0, 0, .3), 36); handheld(f0, f1, .002)
@shot('8b', 8, 2.7, T(8), 'io')
def s8b(f0, f1):   # skim over the limb: the plume umbrella glowing against space
    sc.world = W['space']; set_sun((-1, -.4, .3), 5.0, (1, .97, .92))
    key(IO_SPIN, 'rotation_euler', f0, (0, 0, math.radians(14)), 'LINEAR'); key(IO_SPIN, 'rotation_euler', f1, (0, 0, math.radians(22)), 'LINEAR')
    p = PLUME.location; camk(f0, p * 1.9 + Vector((-.5, -.4, .1)), p * 1.05, 32); camk(f1, p * 1.7 + Vector((-.3, -.6, .15)), p * 1.08, 34)
    handheld(f0, f1, .003); dof(4.0, None, .9)
@shot('9a', 9, -XF, 1.6, 'space')
def s9a(f0, f1):   # THE TWIST: whip around Earth (rewind)
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, -90); moon_at(9, 1.3); bulge_to(1.3, .04)
    camk(f0, (-6, -8, 2.5), (0, 0, 0), 26); camk(f1, (5, -8, 1.8), (0, 0, 0), 30); shake(f0 + 2, .01, 6)
@shot('9b', 9, 1.6, T(9), 'space')
def s9b(f0, f1):   # the Moon slides back in, closer
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, -12); ORBIT.hide_render = False; ORBIT.scale = (12, 12, 12)
    moon_at(12, 1.2, f0); moon_at(7.5, 1.12, f1); bulge_to(1.2, .015, f0); bulge_to(1.12, .05, f1)
    camk(f0, (5, -25, 6), (1.2, 0, 5), 30); camk(f1, (4, -21, 5), (1.0, 0, 4.2), 30); handheld(f0, f1, .002)
@shot('10a', 10, -XF, 2.6, 'ancient')
def s10a(f0, f1):   # 1.4 billion years ago: a bare rocky shore, stromatolite mounds, the sun racing down (shorter days)
    sc.world = W['ancient']; sky_moon(1.12, 14, 110, bright=2.2)
    ANC_SKYNODE.sun_elevation = math.radians(22); ANC_SKYNODE.keyframe_insert('sun_elevation', frame=f0); ANC_SKYNODE.sun_elevation = math.radians(2); ANC_SKYNODE.keyframe_insert('sun_elevation', frame=f1)
    for f, el in ((f0, 22), (f1, 2)):
        d = Vector(sun_dir(el, -30)).normalized(); SUN.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); SUN.keyframe_insert('rotation_euler', frame=f)
    SUN.data.energy = 3.2; SUN.data.color = (1, .7, .45)
    camk(f0, (AX - 6, -2, 1.3), (AX + 60, 10, 1), 22); camk(f1, (AX - 1, 0, 1.1), (AX + 60, 8, 1.3), 24); handheld(f0, f1, .003); dof(4.0, None, 8)
@shot('10b', 10, 2.6, T(10), 'ancient')
def s10b(f0, f1):   # low over the mounds at dusk, the Moon a little bigger in the sky
    sc.world = W['ancient']; sky_moon(1.12, 5, -30, bright=2.6); ANC_SKYNODE.sun_elevation = math.radians(1.0); set_sun(sun_dir(1, -30), 2.4, (1, .55, .3))
    camk(f0, (AX + 4, 2, .9), (AX + 400, -260, 60), 26); camk(f1, (AX + 8, 1, .9), (AX + 400, -260, 64), 28); handheld(f0, f1, .003)
@shot('11a', 11, -XF, 2.4, 'space')
def s11a(f0, f1):   # today: the Moon edging away along a widening orbit
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 8); ORBIT.hide_render = False; ORBIT2.hide_render = False
    ORBIT2.scale = (8, 8, 8); ORBIT.scale = (10, 10, 10); moon_at(8, 1.15, f0); moon_at(10, 1.2, f1); bulge_to(1.15, .03, f0); bulge_to(1.2, .02, f1)
    camk(f0, (-3, -20, 1.5), (1.0, 0, 4.5), 30); camk(f1, (-3.6, -23, 1.8), (1.2, 0, 5.2), 30); handheld(f0, f1, .002)
@shot('11b', 11, 2.4, T(11), 'town')
def s11b(f0, f1):   # back on the promenade, the Moon (today's size) over the harbor; Mia watches
    blue_hour(); sky_moon(1.0, MEL, MAZ, bright=1.2)
    place(MIA, (-62, -1.8, 0), 200); look_up(MP, f0, f1, -6, f_turn=f0); kit.set_expr(MP, f0, 'smirk')
    camk(f0, (-57.5, -1.4, 1.8), maim((-57.5, -1.4, 1.8), -3.0, 0), 40); camk(f1, (-58.5, -1.45, 1.75), maim((-58.5, -1.45, 1.75), -2.6, 0), 45); handheld(f0, f1, .002); dof(2.8, MIA)
@shot('12a', 12, -XF, T(12), 'town')
def s12a(f0, f1):   # LOOP: the Moon grows back to twice the size and the surge starts: ends on the frame-1 composition
    blue_hour(); sky_moon(1.0, MEL, MAZ, f=f0, bright=1.2); sky_moon(2.0, MEL, MAZ, f=f1 - 6, bright=4.0)
    surge(f0, f1, 120, 214); key(TSEA, 'location', f0, Vector((0, 0, -.6))); key(TSEA, 'location', f1, Vector((0, 0, .1)))
    swell(f0, f1, -140, -112, -9, -4.5)
    camk(f0, (300, 3.0, 1.7), maim((300, 3.0, 1.7), -2.4), 250); camk(f1, HOOK_CAM[0], HOOK_CAM[1], 300); handheld(f0, f1, .0008)

# =================================================================== render
META = {0: [{"type": "hook", "text": "EVERY TIDE|8X STRONGER", "y": 0.075}],
        1: [{"type": "label", "text": "not to scale", "color": [220, 220, 220], "pos": [.5, .9], "size": .55, "from": 1.3}],
        2: [{"type": "label", "text": "TODAY", "color": [190, 225, 255], "pos": [.5, .3], "from": .1, "to": 1.0},
            {"type": "badge", "value": "2×", "unit": "wider", "pos": [.5, .28], "from": 1.0, "to": 2.0},
            {"type": "badge", "value": "4×", "unit": "brighter", "pos": [.5, .28], "from": 2.1}],
        3: [{"type": "badge", "value": "8×", "unit": "tidal pull", "pos": [.5, .28], "from": 1.6},
            {"type": "label", "text": "exaggerated · not to scale", "color": [220, 220, 220], "pos": [.5, .9], "size": .55, "from": .1}],
        4: [{"type": "label", "text": "TODAY'S HIGH-TIDE LINE", "color": [255, 215, 120], "pos": [.5, .3], "from": .3, "to": 2.3}],
        6: [{"type": "label", "text": "exaggerated", "color": [220, 220, 220], "pos": [.5, .9], "size": .55, "from": .1}],
        8: [{"type": "label", "text": "IO", "color": [255, 215, 120], "pos": [.5, .3], "from": .2, "to": 2.6}],
        10: [{"type": "datestamp", "text": "1.4 BILLION YEARS AGO"},
             {"type": "badge", "value": "18", "unit": "hour days", "pos": [.5, .28], "from": 1.6}],
        11: [{"type": "badge", "value": "3.8 cm", "unit": "farther every year", "pos": [.5, .28], "from": .4}],
        12: [{"type": "cta"}]}
for i in range(len(DURS)):
    os.makedirs(f'{ROOT}/s{i}', exist_ok=True)
    json.dump({"frames": NF(i), "overlays": META.get(i, [])}, open(f'{ROOT}/s{i}/meta.json', 'w'))
PV = [tuple(int(v) for v in p.split(':')) for p in PREVIEW.split(',')] if PREVIEW else []
for (name, line, t0, t1, setname, extra, fn) in SHOTS:
    if (ONLY and line not in ONLY) or (SHOTSEL and name not in SHOTSEL.split(',')): continue
    f0 = max(1, fr(t0)); f1 = min(NF(line), fr(t1) - 1 if t1 < DURS[line] + .35 else NF(line))
    if PREVIEW:
        fps_ = [fp for (l_, fp) in PV if l_ == line and f0 <= fp <= f1]
        if not fps_: continue
    if f1 < f0: continue
    T_ = time.time(); reset_state()
    use_set(setname, extra); fn(f0, f1); sc.camera = CAM
    if PREVIEW:
        os.makedirs(f'{ROOT}/preview', exist_ok=True)
        for fp in fps_:
            t_ = time.time(); sc.frame_set(fp); sc.render.filepath = f'{ROOT}/preview/s{line}_{fp:04d}.png'
            bpy.ops.render.render(write_still=True); print('preview', name, line, fp, round(time.time() - t_, 1), flush=True)
        continue
    st = int(os.environ.get('STEP', 3 if line not in (0, 12) else 2))
    sc.frame_start, sc.frame_end = f0, f1; sc.frame_step = st; sc.render.filepath = f'{ROOT}/s{line}/f_'
    sc.render.use_overwrite = os.environ.get('OVERWRITE', '0') == '1'
    bpy.ops.render.render(animation=True)
    import shutil
    last = None
    for f in range(f0, f1 + 1):
        p = f'{ROOT}/s{line}/f_{f:04d}.png'
        if (f - f0) % st == 0 and os.path.exists(p): last = p
        elif last: shutil.copy(last, p)
    print('rendered', name, f0, f1, round(time.time() - T_, 1), flush=True)
