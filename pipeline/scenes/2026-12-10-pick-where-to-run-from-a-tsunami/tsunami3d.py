"""Pick-a-scenario Short: the sea just drained away - your car, a palm tree, a concrete hotel, or a hill? FULLY ANIMATED 3D.
python3 tsunami3d.py [line ...]          -> /home/claude/b3d/tsunami/s<line>/f_####.png  (all lines if none given)
PREVIEW="line:frame,line:frame" python3 tsunami3d.py   -> stills in /home/claude/b3d/tsunami/preview/
Frames follow compose.py's numbering: frame f <-> scene time t = (f-1)/24 - 0.35 (XF);  NF = ceil((dur + 0.75) * 24).
Sets: a sunset beach town (beach, drainable sea + exposed seabed with stranded boats/fish, a plunging tsunami wave with spray,
the beach road with a traffic jam, palms, a 7-floor concrete hotel, pastel houses, a green hill with a path), an open-ocean
set (a low, fast swell under an airliner: in deep water a tsunami is barely noticeable), and a small classroom."""
import sys, math, os, json, random, time, faulthandler
faulthandler.dump_traceback_later(int(os.environ.get("FH", 100000)), repeat=True)
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector, Matrix, noise
ROOT = '/home/claude/b3d/tsunami'
CFG = json.load(open('/home/claude/hypotheticool-videos/pipeline/topics/2026-12-10-pick-where-to-run-from-a-tsunami.json')); DURS = CFG['durs']
FPS = 24; XF = .35
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 8))
ONLY = [int(a) for a in sys.argv[1:] if a.isdigit()]
SHOTSEL = os.environ.get('SHOTS')
PREVIEW = os.environ.get('PREVIEW')
sc = kit.reset(res=(RX, RY), samples=SAMPLES)
sc.cycles.adaptive_threshold = float(os.environ.get('THR', .1)); sc.cycles.max_bounces = 2; sc.cycles.transparent_max_bounces = 4; sc.cycles.transmission_bounces = 1
sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 1
sc.render.use_motion_blur = os.environ.get('MB', '1') == '1'; sc.render.motion_blur_shutter = .5
sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
sc.view_settings.look = 'AgX - Medium High Contrast'
if True:   # cartoon ink lines (cast + props); switched on per shot for cast close-ups (render budget)
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 1.25 * RX / 540
    ls = sc.view_layers[0].freestyle_settings.linesets
    if not ls: ls.new('ink')
    ls[0].linestyle = ls[0].linestyle or bpy.data.linestyles.new('ink')
    ls[0].linestyle.color = (.05, .035, .03); ls[0].select_by_visibility = True; ls[0].select_by_collection = True
    INK = bpy.data.collections.new('ink'); sc.collection.children.link(INK); ls[0].collection = INK
    sc.view_layers[0].freestyle_settings.crease_angle = math.radians(120)
else: INK = None
random.seed(11)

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
    if o and o.animation_data and o.animation_data.action: o.animation_data.action = None
def M(nm, col, rough=.5, metal=0.0, coat=0.0, emit=None, es=0.0): return kit.mat_principled(nm, col, rough, metal, coat, emit, es)
def ink(o):
    if INK is None: return
    for ob in [o] + list(o.children_recursive):
        if ob.type in ('MESH', 'CURVE') and ob.name not in INK.objects: INK.objects.link(ob)
def box(nm, loc, size, mat, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = nm; o.scale = size
    if bevel: b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2; b.affect = 'EDGES'
    o.data.materials.append(mat)
    if parent: o.parent = parent
    return o
def smoothstep(a, b, x):
    u = max(0.0, min(1.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)

# ------------------------------------------------------------------ light: low sunset sun over the sea (+Y), purple-pink sky
def sunset_world():
    w = bpy.data.worlds.new('sunset'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0])
    mz = N.new('ShaderNodeMapRange'); mz.inputs['From Min'].default_value = -1; mz.inputs['From Max'].default_value = 1; L.new(sep.outputs['Z'], mz.inputs[0])
    cr = N.new('ShaderNodeValToRGB'); L.new(mz.outputs[0], cr.inputs[0])
    els = cr.color_ramp.elements; els[0].position = .47; els[0].color = (.22, .1, .08, 1); els[1].position = 1.0; els[1].color = (.05, .05, .16, 1)
    for pos, col in ((.5, (1.0, .42, .14, 1)), (.53, (.95, .33, .25, 1)), (.58, (.55, .2, .32, 1)), (.7, (.18, .1, .3, 1))):
        e = els.new(pos); e.color = col
    # sun glow toward the sun direction (+Y, a bit +X)
    dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; dp.inputs[1].default_value = SUNV; L.new(tc.outputs['Generated'], dp.inputs[0]) if False else None
    vv = N.new('ShaderNodeVectorMath'); vv.operation = 'NORMALIZE'
    tcw = N.new('ShaderNodeTexCoord'); L.new(tcw.outputs['Generated'], vv.inputs[0])
    L.new(vv.outputs[0], dp.inputs[0])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 60; L.new(dp.outputs['Value'], pw.inputs[0])
    pw2 = N.new('ShaderNodeMath'); pw2.operation = 'POWER'; pw2.inputs[1].default_value = 6; L.new(dp.outputs['Value'], pw2.inputs[0])
    gsum = N.new('ShaderNodeMath'); gsum.operation = 'MULTIPLY_ADD'; L.new(pw.outputs[0], gsum.inputs[0]); gsum.inputs[1].default_value = 25; L.new(pw2.outputs[0], gsum.inputs[2])
    sm = N.new('ShaderNodeMath'); sm.operation = 'MAXIMUM'; sm.inputs[1].default_value = 0; L.new(gsum.outputs[0], sm.inputs[0])
    gl = N.new('ShaderNodeMixRGB'); gl.blend_type = 'ADD'; L.new(sm.outputs[0], gl.inputs['Fac']); L.new(cr.outputs[0], gl.inputs[1]); gl.inputs[2].default_value = (1, .55, .2, 1)
    L.new(gl.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.1; L.new(bg.outputs[0], o.inputs['Surface'])
SUNV = Vector((.35, .92, .1)).normalized()
sunset_world()
SUN = kit.sun_lamp(tuple(Vector((.35, .92, .2)).normalized()), 3.6, (1, .58, .32)); SUN.data.angle = math.radians(2.5)
CAM, CT = kit.camera((0, -30, 3), (0, 0, 2), lens=30)
CAM.data.clip_start = .05; CAM.data.clip_end = 3000
fl = bpy.data.lights.new('camfill', 'AREA'); fl.energy = 900; fl.size = 6; fl.color = (1, .82, .66)
FILL = kit.link(bpy.data.objects.new('camfill', fl)); FILL.parent = CAM; FILL.location = (1.5, 2.0, 0)   # soft warm key from the camera side (faces readable)

# ------------------------------------------------------------------ ground: town (flat) -> beach -> seabed (drains), hill behind
def H(x, y):
    n = noise.noise(Vector((x * .03, y * .03, .5))) * .25
    if y > 0: return -.045 * y + n * 1.6 - .05
    if y > -30: return -y * .02 + n * .3
    if y > -110: return .6
    return .6 + 30 * smoothstep(-110, -205, y) + n * 3 * smoothstep(-110, -150, y)
def ground():
    me = bpy.data.meshes.new('ground'); bm = bmesh.new()
    xs = [x for x in range(-170, 171, 2)]; ys = [y for y in range(-230, 281, 2)]
    vs = {}
    for j, y in enumerate(ys):
        for i, x in enumerate(xs): vs[i, j] = bm.verts.new((x, y, H(x, y)))
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1): bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
    bm.to_mesh(me); bm.free()
    ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); ra = me.attributes.new('rgh', 'FLOAT', 'POINT')
    for v in me.vertices:
        x, y, z = v.co; nn = noise.noise(Vector((x * .08, y * .08, 2))); n2 = noise.noise(Vector((x * .02, y * .02, 7)))
        if y > 1:   # seabed: dark wet sand, seaweed patches, glossy
            c = (.24 + .04 * nn, .2 + .03 * nn, .15); r = .12
            if n2 > .25: c = (.08, .13, .05); r = .3
        elif y > -6: c = (.42 + .05 * nn, .33, .22); r = .25                      # wet sand at the waterline
        elif y > -29: c = (.80 + .05 * nn, .64 + .04 * nn, .44); r = .9         # dry sand
        elif y > -31: c = (.55, .53, .5); r = .7                                   # promenade curb
        elif -42 < y < -33: c = (.05, .05, .055); r = .55                          # beach road asphalt
        elif y > -110: c = (.42 + .03 * nn, .4, .37); r = .8                       # town pavement
        else:
            c = (.12 + .05 * nn, .26 + .06 * n2, .07); r = .85                     # hill grass
            px = -20 + (y + 110) * .35
            if abs(x - px) < 2.2: c = (.5, .4, .28); r = .9                        # dirt path up the hill
        ca.data[v.index].color = (*c, 1); ra.data[v.index].value = r
    ob = kit.link(bpy.data.objects.new('ground', me))
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('groundm'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    a = N.new('ShaderNodeAttribute'); a.attribute_name = 'col'; L.new(a.outputs['Color'], b.inputs['Base Color'])
    a2 = N.new('ShaderNodeAttribute'); a2.attribute_name = 'rgh'; L.new(a2.outputs['Fac'], b.inputs['Roughness'])
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8
    L.new(tc.outputs['Object'], nz.inputs['Vector']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    L.new(b.outputs[0], o.inputs[0]); me.materials.append(m); return ob
GROUND = ground()

# road markings + lamp posts + promenade rail
yel = M('roadline', (.9, .75, .15), .6)
for x in range(-160, 161, 8): box('dash', (x, -37.5, .62 if False else H(x, -37.5) + .01), (3, .18, .02), yel)
lampm = M('lamppost', (.12, .13, .14), .4, .8); bulb = M('bulb', (1, .8, .5), .4, 0, 0, (1, .75, .45), 6)
for x in range(-150, 151, 18):
    bpy.ops.mesh.primitive_cylinder_add(radius=.08, depth=6, location=(x, -31.5, H(x, -31.5) + 3)); p = bpy.context.object; p.data.materials.append(lampm)
    box('lamp', (x, -32.2, H(x, -31.5) + 6), (.5, 1.4, .18), lampm); box('bulb', (x, -32.6, H(x, -31.5) + 5.88), (.3, .4, .06), bulb)

# ------------------------------------------------------------------ sea surface (keyed level: drains away, floods back)
def sea_mat(nm='seam', col=(.012, .075, .095)):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = .05; b.inputs['IOR'].default_value = 1.333
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    d = mp.inputs['Location'].driver_add('default_value', 1).driver; d.expression = 'frame*0.012'
    mp.inputs['Scale'].default_value = (1, 1.6, 1)
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .35; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = .62
    L.new(mp.outputs[0], nz.inputs['Vector']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .5
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    # foam streaks (white where the noise peaks)
    vz = N.new('ShaderNodeTexNoise'); vz.inputs['Scale'].default_value = 1.4; vz.inputs['Detail'].default_value = 4; L.new(mp.outputs[0], vz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .62; cr.color_ramp.elements[1].position = .72
    cr.color_ramp.elements[0].color = (0, 0, 0, 1); cr.color_ramp.elements[1].color = (1, 1, 1, 1); L.new(vz.outputs['Fac'], cr.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(cr.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (*col, 1); mx.inputs[2].default_value = (.8, .82, .8, 1)
    L.new(mx.outputs[0], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .05; rr.inputs['To Max'].default_value = .8; L.new(cr.outputs[0], rr.inputs[0]); L.new(rr.outputs[0], b.inputs['Roughness'])
    L.new(b.outputs[0], o.inputs[0]); return m
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 300, 0)); SEA = bpy.context.object; SEA.name = 'sea'; SEA.scale = (900, 620, 1)
SEA.data.materials.append(sea_mat())
# flood water (inland surge: brown-teal churned water, keyed level + flow)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -60, -5)); FLOOD = bpy.context.object; FLOOD.name = 'flood'; FLOOD.scale = (600, 300, 1)
FLOOD.data.materials.append(sea_mat('floodm', (.07, .08, .06)))
fm = FLOOD.data.materials[0].node_tree.nodes; FLOOD.data.materials[0].node_tree.nodes['Mapping'].inputs['Scale'].default_value = (2.5, 1, 1)
for n_ in fm:
    if n_.type == 'MAPPING':
        d = n_.inputs['Location'].driver_add('default_value', 1).driver; d.expression = 'frame*-0.06'

# ------------------------------------------------------------------ the tsunami: a long plunging wave (local crest at y=0, travels -Y), spray + whitewater
TOP = [(80, 0), (50, .5), (32, 1.7), (21, 3.3), (13.5, 5.2), (8.5, 7.0), (4.8, 8.6), (2.2, 9.6), (0, 10.2), (-2.1, 10.3), (-3.9, 9.9),
       (-5.3, 9.0), (-6.1, 7.8), (-6.2, 6.6), (-5.6, 5.7), (-4.7, 5.25)]
FRONT = [(-15, -.3), (-11, .3), (-7.5, 1.3), (-5.3, 2.7), (-3.9, 4.3), (-3.2, 5.6), (-3.1, 6.8), (-3.5, 7.8)]
_bm = bmesh.new(); bmesh.ops.create_icosphere(_bm, subdivisions=1, radius=1.0)
ICO_V = [v.co.copy() for v in _bm.verts]; ICO_F = [tuple(v.index for v in f.verts) for f in _bm.faces]; _bm.free()
def wave_obj(nm='tsunami', length=520, h=1.0):
    root = kit.link(bpy.data.objects.new(nm, None))
    m = bpy.data.materials.new(nm + 'm'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = .07; b.inputs['IOR'].default_value = 1.333
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'glow'; af = N.new('ShaderNodeAttribute'); af.attribute_name = 'foam'
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.008, .05, .07, 1); cr.color_ramp.elements[1].color = (.06, .42, .4, 1)
    L.new(at.outputs['Fac'], cr.inputs[0])
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.25, 1.2, 1.2); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    d = mp.inputs['Location'].driver_add('default_value', 2).driver; d.expression = 'frame*-0.05'
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.1; nz.inputs['Detail'].default_value = 7; nz.inputs['Roughness'].default_value = .65; L.new(mp.outputs[0], nz.inputs['Vector'])
    fsum = N.new('ShaderNodeMath'); fsum.operation = 'MULTIPLY_ADD'; L.new(af.outputs['Fac'], fsum.inputs[0]); fsum.inputs[1].default_value = 1.3; L.new(nz.outputs['Fac'], fsum.inputs[2])
    fr_ = N.new('ShaderNodeValToRGB'); fr_.color_ramp.elements[0].position = .95; fr_.color_ramp.elements[1].position = 1.15 if False else 1.0
    fr_.color_ramp.elements[0].position = .86; fr_.color_ramp.elements[1].position = 1.0; L.new(fsum.outputs[0], fr_.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(fr_.outputs[0], mx.inputs['Fac']); L.new(cr.outputs[0], mx.inputs[1]); mx.inputs[2].default_value = (.86, .9, .9, 1)
    L.new(mx.outputs[0], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .06; rr.inputs['To Max'].default_value = .75; L.new(fr_.outputs[0], rr.inputs[0]); L.new(rr.outputs[0], b.inputs['Roughness'])
    # sunlight through the thin crest (fake subsurface): emission teal scaled by glow
    em = N.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; em.inputs[1].default_value = 1.6; L.new(at.outputs['Fac'], em.inputs[0])
    b.inputs['Emission Color'].default_value = (.12, .75, .62, 1); L.new(em.outputs[0], b.inputs['Emission Strength'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    L.new(b.outputs[0], o.inputs[0])
    for part, prof in (('top', TOP), ('front', FRONT)):
        me = bpy.data.meshes.new(nm + part); bm = bmesh.new(); nx = 260; rows = []
        for i in range(nx + 1):
            x = -length / 2 + length * i / nx; taper = smoothstep(length / 2, length / 2 - 90, abs(x))
            amp = (1 + .16 * noise.noise(Vector((x * .012, 3, 1))) + .06 * noise.noise(Vector((x * .07, 9, 1)))) * taper
            sh = 3.0 * noise.noise(Vector((x * .009, 5, 2)))
            rows.append([bm.verts.new((x, py + sh * (pz / 10.2), pz * amp * h)) for py, pz in prof])
        for i in range(nx):
            for k in range(len(prof) - 1): bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))
        bm.to_mesh(me); bm.free()
        g = me.attributes.new('glow', 'FLOAT', 'POINT'); f = me.attributes.new('foam', 'FLOAT', 'POINT')
        for v in me.vertices:
            k = v.index % len(prof); py, pz = prof[k]
            g.data[v.index].value = max(0, min(1, (pz - 3) / 7)) * (1 if part == 'top' and py > -3 else .5)
            fo = 0.0
            if part == 'top': fo = (k >= len(prof) - 4) * .36 + (k in (8, 9)) * .22
            else: fo = (k <= 2) * .45
            f.data[v.index].value = fo
        ob = kit.link(bpy.data.objects.new(nm + part, me), root); me.materials.append(m)
        for p in me.polygons: p.use_smooth = True
    # spray along the lip + whitewater at the base (points of white foam, drifting)
    sm = M(nm + 'spray', (.9, .93, .93), .6, 0, 0, (.9, .95, .95), .35)
    for part, n, yr, zr, rr_ in (('spray', 4000, (-7, 1.5), (9.5, 13.0), (.025, .08)), ('white', 5000, (-17, -7), (-.4, 1.2), (.03, .12))):
        me = bpy.data.meshes.new(nm + part); VS, FS = [], []
        for k in range(n):
            x = random.uniform(-length / 2 + 80, length / 2 - 80)
            c = Vector((x, random.uniform(*yr), random.uniform(*zr) * h)); r_ = random.uniform(*rr_) * h; o_ = len(VS)
            VS += [c + v * r_ for v in ICO_V]; FS += [tuple(i + o_ for i in f_) for f_ in ICO_F]
        me.from_pydata(VS, [], FS); ob = kit.link(bpy.data.objects.new(nm + part, me), root); me.materials.append(sm)
        for p_ in me.polygons: p_.use_smooth = True
        d1 = ob.driver_add('location', 2).driver; d1.expression = f'{.35 * h}*sin(frame*0.21)'
        d2 = ob.driver_add('location', 1).driver; d2.expression = f'{-.6 * h}*sin(frame*0.13)'
        ob.visible_shadow = False
    return root
WAVE = wave_obj('tsunami', 520, 1.5)
WAVE2 = wave_obj('tsunami2', 640, 2.0)      # the second, bigger wave behind the first ("the first wave may not be the biggest")

# ------------------------------------------------------------------ props
def palm(x, y, h=9.0, lean=8.0, seed=0):
    rnd = random.Random(seed); z0 = H(x, y)
    root = kit.link(bpy.data.objects.new('palm', None)); root.location = (x, y, z0); root.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
    cu = bpy.data.curves.new('trunk', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('BEZIER'); sp.bezier_points.add(3)
    pts = [(0, 0, 0), (h * .06, 0, h * .35), (h * .16, 0, h * .7), (h * math.sin(math.radians(lean)) * 1.6, 0, h)]
    for bp_, p in zip(sp.bezier_points, pts): bp_.co = p; bp_.handle_left_type = bp_.handle_right_type = 'AUTO'
    for k, bp_ in enumerate(sp.bezier_points): bp_.radius = 1.0 - k * .17
    cu.bevel_depth = .2; cu.bevel_resolution = 3; cu.resolution_u = 8
    tr = kit.link(bpy.data.objects.new('trunk', cu), root); tr.data.materials.append(TRUNK)
    crown = kit.link(bpy.data.objects.new('crown', None), root); crown.location = pts[-1]
    for k in range(10):
        a = k / 10 * 2 * math.pi + rnd.uniform(-.2, .2)
        fr_ = kit.link(bpy.data.objects.new('frond', FROND), crown); fr_.rotation_euler = (math.radians(rnd.uniform(-8, 14)), 0, a); fr_.scale = (rnd.uniform(.85, 1.15),) * 3
    for k in range(4):
        co = kit.link(bpy.data.objects.new('coco', COCO), crown); co.location = (.25 * math.cos(k * 1.6), .25 * math.sin(k * 1.6), -.3)
    d = crown.driver_add('rotation_euler', 0).driver; d.expression = f'{math.radians(5)}*sin(frame*{rnd.uniform(.06, .1):.3f}+{rnd.uniform(0, 6):.2f})'
    d = crown.driver_add('rotation_euler', 1).driver; d.expression = f'{math.radians(4)}*sin(frame*{rnd.uniform(.05, .09):.3f}+{rnd.uniform(0, 6):.2f})'
    return root
TRUNK = bpy.data.materials.new('trunkm'); nt, N, L = kit.nodes(TRUNK); o_ = N.new('ShaderNodeOutputMaterial'); b_ = N.new('ShaderNodeBsdfPrincipled')
tc_ = N.new('ShaderNodeTexCoord'); wv_ = N.new('ShaderNodeTexWave'); wv_.bands_direction = 'Z'; wv_.inputs['Scale'].default_value = 7; L.new(tc_.outputs['Object'], wv_.inputs['Vector'])
cr_ = N.new('ShaderNodeValToRGB'); cr_.color_ramp.elements[0].color = (.17, .11, .06, 1); cr_.color_ramp.elements[1].color = (.42, .3, .18, 1); L.new(wv_.outputs['Fac'], cr_.inputs[0])
L.new(cr_.outputs[0], b_.inputs['Base Color']); b_.inputs['Roughness'].default_value = .9; L.new(b_.outputs[0], o_.inputs[0])
def frond_mesh():
    me = bpy.data.meshes.new('frond'); bm = bmesh.new(); n = 14; Lf = 4.2; prev = None
    for i in range(n + 1):
        t = i / n; x = Lf * t; z = -1.7 * t * t + .5 * t; w = .9 * math.sin(math.pi * min(1, t * 1.1)) + .05
        row = [bm.verts.new((x, -w, z - .15 * w)), bm.verts.new((x, 0, z + .05)), bm.verts.new((x, w, z - .15 * w))]
        if prev:
            bm.faces.new((prev[0], row[0], row[1], prev[1])); bm.faces.new((prev[1], row[1], row[2], prev[2]))
        prev = row
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('frondm'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 22; L.new(tc.outputs['Object'], wv.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.04, .16, .03, 1); cr.color_ramp.elements[1].color = (.16, .38, .07, 1); L.new(wv.outputs['Fac'], cr.inputs[0])
    L.new(cr.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; L.new(b.outputs[0], o.inputs[0])
    me.materials.append(m); return me
FROND = frond_mesh()
bpy.ops.mesh.primitive_uv_sphere_add(radius=.18, segments=12, ring_count=8); _c = bpy.context.object; COCO = _c.data; COCO.materials.append(M('coco', (.25, .17, .06), .6)); bpy.data.objects.remove(_c)
PALMS = []
for x in range(-140, 141, 14):
    PALMS.append(palm(x + random.uniform(-3, 3), -27.5 + random.uniform(-1.5, 1.5), random.uniform(8, 11), random.uniform(4, 14), x))
for k in range(8): PALMS.append(palm(random.uniform(-60, 60), random.uniform(-24, -14), random.uniform(7, 10), random.uniform(5, 16), 900 + k))
HERO_PALM = palm(6.0, -22.0, 9.5, 9, 77); PALMS.append(HERO_PALM)

# beach umbrellas + loungers + towels
stripes = [((.85, .2, .15), (.95, .9, .85)), ((.15, .45, .8), (.95, .9, .85)), ((.95, .65, .1), (.95, .9, .85)), ((.15, .6, .45), (.95, .95, .9))]
def umb(x, y, k):
    c1, c2 = stripes[k % 4]; m = bpy.data.materials.new('umb'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'RADIAL'; L.new(tc.outputs['Object'], gr.inputs['Vector'])
    mt = N.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = 8; L.new(gr.outputs['Fac'], mt.inputs[0])
    fr2 = N.new('ShaderNodeMath'); fr2.operation = 'FRACT'; L.new(mt.outputs[0], fr2.inputs[0]); gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .5; L.new(fr2.outputs[0], gt.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(gt.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (*c1, 1); mx.inputs[2].default_value = (*c2, 1); L.new(mx.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .7; L.new(b.outputs[0], o.inputs[0])
    z = H(x, y); bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1.4, depth=.45, location=(x, y, z + 2.3)); u = bpy.context.object; u.data.materials.append(m)
    bpy.ops.mesh.primitive_cylinder_add(radius=.03, depth=2.4, location=(x, y, z + 1.2)); bpy.context.object.data.materials.append(lampm)
    box('lounger', (x + 1.4, y + .3, z + .25), (.7, 1.9, .12), M('lounge', (.95, .95, .92), .5), .03)
    box('towel', (x - 1.2, y - .2, z + .02), (.9, 1.8, .02), M('towel', c1, .9))
for k, x in enumerate(range(-90, 91, 9)): umb(x + random.uniform(-2, 2), random.uniform(-19, -9), k)

# town: pastel houses + shops, the concrete hotel
def facade_mat(nm, wall, win=(.05, .09, .14), lit=0.0, cols=4.0, rows=1.0):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1
    br.inputs['Color1'].default_value = (*win, 1); br.inputs['Color2'].default_value = (win[0] * 1.6, win[1] * 1.6, win[2] * 1.6, 1); br.inputs['Mortar'].default_value = (*wall, 1)
    br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = .55; br.inputs['Brick Width'].default_value = 2.2; br.inputs['Row Height'].default_value = 3.2
    L.new(tc.outputs['Object' if False else 'Generated'], br.inputs['Vector']) if False else None
    gm = N.new('ShaderNodeNewGeometry'); sp_ = N.new('ShaderNodeSeparateXYZ'); L.new(gm.outputs['Position'], sp_.inputs[0])
    ad_ = N.new('ShaderNodeMath'); ad_.operation = 'ADD'; L.new(sp_.outputs['X'], ad_.inputs[0]); L.new(sp_.outputs['Y'], ad_.inputs[1])
    cb_ = N.new('ShaderNodeCombineXYZ'); L.new(ad_.outputs[0], cb_.inputs['X']); L.new(sp_.outputs['Z'], cb_.inputs['Y']); L.new(cb_.outputs[0], br.inputs['Vector'])
    L.new(br.outputs['Color'], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .08; rr.inputs['To Max'].default_value = .8; L.new(br.outputs['Fac'], rr.inputs[0]); L.new(rr.outputs[0], b.inputs['Roughness'])
    if lit:
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(br.outputs['Fac'], inv.inputs[1])
        nz = N.new('ShaderNodeTexWhiteNoise'); L.new(gm.outputs['Position'], nz.inputs['Vector']) if False else None
        vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = .35; L.new(gm.outputs['Position'], vor.inputs['Vector'])
        gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .55; L.new(vor.outputs['Color'], gt.inputs[0])
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(inv.outputs[0], mul.inputs[0]); L.new(gt.outputs[0], mul.inputs[1])
        m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = lit; L.new(mul.outputs[0], m2.inputs[0])
        b.inputs['Emission Color'].default_value = (1, .72, .4, 1); L.new(m2.outputs[0], b.inputs['Emission Strength'])
    L.new(b.outputs[0], o.inputs[0]); return m
PASTEL = [(.9, .62, .5), (.95, .85, .6), (.6, .8, .85), (.95, .95, .9), (.75, .85, .6), (.95, .7, .72), (.85, .75, .95)]
roofm = M('roof', (.55, .2, .12), .7); flatm = M('flatroof', (.35, .33, .3), .9); awn = [M(f'awn{k}', c, .8) for k, c in enumerate(((.8, .15, .12), (.1, .35, .7), (.1, .5, .3)))]
BUILD = []
def house(x, y, w, d, h, k, gable=True):
    z = H(x, y); fm_ = facade_mat(f'fac{k}', PASTEL[k % len(PASTEL)], lit=1.5 if k % 3 == 0 else 0)
    b = box('house', (x, y, z + h / 2), (w, d, h), fm_, .05); BUILD.append(b)
    if gable:
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=max(w, d) * .75, depth=2.4, location=(x, y, z + h + 1.2)); r = bpy.context.object
        r.rotation_euler = (0, 0, math.radians(45)); r.scale = (w / max(w, d) * 1.0, d / max(w, d) * 1.0, 1); r.data.materials.append(roofm); BUILD.append(r)
    else: box('roof', (x, y, z + h + .15), (w + .3, d + .3, .3), flatm);
    box('awning', (x, y + d / 2 + .6, z + 3.0), (w * .8, 1.2, .1), awn[k % 3])
for k, x in enumerate(range(-150, 151, 13)):
    if -6 < x < 40: continue
    house(x + random.uniform(-1, 1), -50 + random.uniform(-1, 1), random.uniform(8, 11), 8, random.uniform(5, 9), k, k % 2 == 0)
for k, x in enumerate(range(-145, 146, 15)):
    house(x + random.uniform(-2, 2), -68 + random.uniform(-2, 2), random.uniform(8, 12), 8, random.uniform(6, 13), k + 5, k % 3 != 0)
    house(x + random.uniform(-2, 2), -88 + random.uniform(-2, 2), random.uniform(8, 12), 8, random.uniform(5, 10), k + 11, k % 2 == 1)
# the hotel: 7 floors of reinforced concrete, balconies, roof sign
HX, HY = 18.0, -52.0; FLR = 3.2; NFL = 7
hotm = facade_mat('hotelfac', (.86, .84, .8), (.08, .14, .2), 1.2)
HOTEL = box('hotel', (HX, HY, .6 + FLR * NFL / 2), (30, 14, FLR * NFL), hotm, .05)
slab = M('slab', (.8, .78, .74), .85); glassr = M('rail', (.5, .7, .75), .1, 0, .5)
for f in range(1, NFL):
    box('balc', (HX, HY + 7.9, .6 + f * FLR), (30, 1.8, .22), slab); box('railg', (HX, HY + 8.75, .6 + f * FLR + .55), (30, .06, 1.0), glassr)
box('hroof', (HX, HY, .6 + FLR * NFL + .3), (30.6, 14.6, .6), slab)
for x in (-14.5, -5, 5, 14.5): box('col', (HX + x, HY + 7.0, .6 + FLR * NFL / 2), (.6, .6, FLR * NFL), slab)
bpy.ops.object.text_add(location=(HX, HY + 7.3, .6 + FLR * NFL + 1.4)); tx = bpy.context.object; tx.data.body = 'HOTEL'; tx.data.align_x = 'CENTER'
tx.data.size = 3.2; tx.data.extrude = .15; tx.rotation_euler = (math.radians(90), 0, math.radians(180)); tx.data.materials.append(M('sign', (1, .3, .2), .4, 0, 0, (1, .35, .2), 4))
# hill: round bushes/trees scattered on the slope
bushm = M('bush', (.06, .17, .04), .8); trunkm2 = M('tr2', (.2, .13, .08), .9)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); _b = bpy.context.object; BUSH = _b.data; BUSH.materials.append(bushm)
dsp = bpy.data.textures.new('bushd', 'CLOUDS'); dsp.noise_scale = .4
bm_ = bmesh.new(); bm_.from_mesh(BUSH)
for v in bm_.verts: v.co *= 1 + .18 * noise.noise(v.co * 2.5)
bm_.to_mesh(BUSH); bm_.free(); bpy.data.objects.remove(_b)
for k in range(260):
    x, y = random.uniform(-170, 170), random.uniform(-205, -112)
    if abs(x - (-20 + (y + 110) * .35)) < 5: continue
    o = kit.link(bpy.data.objects.new('bush', BUSH)); s = random.uniform(1.5, 3.5); o.location = (x, y, H(x, y) + s * .6); o.scale = (s, s, s * 1.1)
for k in range(40):   # town street trees
    x, y = random.uniform(-150, 150), random.choice((-59, -78, -97))
    o = kit.link(bpy.data.objects.new('bush', BUSH)); o.location = (x, y, 4.2); o.scale = (1.8, 1.8, 2.0)

# cars: the beach road (y -35.5 eastbound lane, -39.5 westbound)
CARCOL = [(.75, .08, .08), (.1, .25, .6), (.9, .9, .88), (.15, .15, .17), (.95, .7, .1), (.2, .5, .35), (.6, .6, .62), (.85, .4, .1)]
glassm = M('carglass', (.02, .03, .05), .05, 0, 1);  tyre = M('tyre', (.02, .02, .02), .8); headl = M('headl', (1, .95, .8), .2, 0, 0, (1, .9, .7), 8)
taill = M('taill', (.8, .05, .03), .3, 0, 0, (1, .05, .02), 5)
def car(k):
    root = kit.link(bpy.data.objects.new(f'car{k}', None)); pm = M(f'paint{k}', CARCOL[k % len(CARCOL)], .25, .3, 1)
    b = box('body', (0, 0, .55), (4.3, 1.85, .7), pm, .18, root); c = box('cabin', (-.2, 0, 1.15), (2.3, 1.65, .62), glassm, .2, root)
    box('roof', (-.2, 0, 1.47), (2.0, 1.6, .06), pm, .02, root)
    for sx in (-1.4, 1.4):
        for sy in (-.9, .9):
            bpy.ops.mesh.primitive_cylinder_add(radius=.36, depth=.28, location=(sx, sy, .36), rotation=(math.radians(90), 0, 0)); w = bpy.context.object; w.parent = root; w.data.materials.append(tyre)
    box('hl', (2.16, -.6, .65), (.05, .35, .14), headl, 0, root); box('hl', (2.16, .6, .65), (.05, .35, .14), headl, 0, root)
    box('tl', (-2.16, -.65, .7), (.05, .3, .14), taill, 0, root); box('tl', (-2.16, .65, .7), (.05, .3, .14), taill, 0, root)
    return root
CARS = [car(k) for k in range(18)]
def park_cars(t_jam=True):
    """traffic jam on the beach road, both lanes, bumper to bumper"""
    for k, c in enumerate(CARS):
        lane = k % 2; i = k // 2; x = -30 + i * 6.2 + (3 if lane else 0)
        y = -35.5 if lane == 0 else -39.5
        c.location = (x, y, H(x, y)); c.rotation_euler = (0, 0, 0 if lane == 0 else math.pi)

# boats + rocks + stranded fish on the seabed (visible when the sea drains)
def boat(k, x, y, tilt):
    root = kit.link(bpy.data.objects.new(f'boat{k}', None)); root.location = (x, y, H(x, y) + .3); root.rotation_euler = (math.radians(tilt), math.radians(tilt * .4), random.uniform(0, 6.28))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=12, location=(0, 0, .3)); h_ = bpy.context.object; h_.scale = (3.4, 1.25, .8); h_.parent = root
    bm2 = bmesh.new(); bm2.from_mesh(h_.data); bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if v.co.z > .25], context='VERTS'); bm2.to_mesh(h_.data); bm2.free()
    h_.data.materials.append(M(f'hull{k}', ((.9, .9, .88), (.75, .15, .1), (.1, .3, .6))[k % 3], .4)); kit.smooth(h_, 1)
    box('deck', (0, 0, .5), (5.6, 1.9, .1), M('deck', (.55, .4, .25), .7), 0, root); box('cab', (-.6, 0, 1.1), (1.8, 1.4, 1.1), M('cabw', (.95, .95, .95), .4), .05, root)
    return root
BOATS = [boat(k, x, y, t) for k, (x, y, t) in enumerate(((-18, 34, 14), (22, 48, -18), (-46, 58, 10), (55, 38, 20), (8, 70, -8)))]
rockm = kit.mat_pbr('rock'); rockm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .4
for k in range(70):
    x, y = random.uniform(-110, 110), random.uniform(6, 85)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(.4, 1.8), subdivisions=2, location=(x, y, H(x, y))); r = bpy.context.object
    r.scale = (1, random.uniform(.6, 1.4), random.uniform(.35, .7)); r.data.materials.append(rockm)
fishm = M('fish', (.7, .75, .8), .2, .7, .5)
def fish(k):
    root = kit.link(bpy.data.objects.new(f'fish{k}', None))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=16, ring_count=8); b = bpy.context.object; b.scale = (.22, .05, .08); b.parent = root; b.data.materials.append(fishm)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=.08, depth=.12, location=(-.26, 0, 0), rotation=(0, math.radians(90), 0)); t = bpy.context.object; t.scale = (1, .3, 1); t.parent = root; t.data.materials.append(fishm)
    return root
FISH = [fish(k) for k in range(6)]

# ------------------------------------------------------------------ the open-ocean set (x = -4000): deep water, a low fast swell, an airliner
OX = -4000.0
bpy.ops.mesh.primitive_plane_add(size=1, location=(OX, 0, 0)); OCEAN = bpy.context.object; OCEAN.name = 'ocean'; OCEAN.scale = (6000, 6000, 1); OCEAN.data.materials.append(sea_mat('oceanm', (.008, .05, .08)))
def swell():
    me = bpy.data.meshes.new('swell'); bm = bmesh.new(); rows = []
    for i in range(121):
        x = -600 + 10 * i; t = smoothstep(600, 420, abs(x)); rows.append([bm.verts.new((x, y, .02 + 2.2 * t * math.exp(-(y / 60) ** 2))) for y in range(-300, 301, 10)])
    for i in range(120):
        for k in range(60): bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new('swell', me)); ob.data.materials.append(OCEAN.data.materials[0])
    for p in me.polygons: p.use_smooth = True
    return ob
SWELL = swell()
def jet():
    root = kit.link(bpy.data.objects.new('jet', None)); wm = M('jetwhite', (.9, .9, .92), .25, .1, 1); bl = M('jetblue', (.1, .2, .5), .3, .1, 1)
    bpy.ops.mesh.primitive_cylinder_add(radius=2.0, depth=36, rotation=(0, math.radians(90), 0)); f = bpy.context.object; f.parent = root; f.data.materials.append(wm); kit.smooth(f, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.0, location=(18, 0, 0)); n = bpy.context.object; n.scale = (2.2, 1, 1); n.parent = root; n.data.materials.append(wm)
    bpy.ops.mesh.primitive_cone_add(radius1=2.0, radius2=.4, depth=8, location=(-22, 0, .6), rotation=(0, math.radians(-90), 0)); t = bpy.context.object; t.parent = root; t.data.materials.append(wm)
    for s in (-1, 1):
        w = box('wing', (-1, s * 9.5, -.8), (6, 17, .35), wm, .1, root); w.rotation_euler = (0, 0, s * math.radians(-28))
        e = box('eng', (2.5, s * 6.5, -2.0), (4, 1.6, 1.6), bl, .6, root)
        hs = box('hstab', (-23, s * 4.5, .8), (3, 7, .25), wm, .05, root); hs.rotation_euler = (0, 0, s * math.radians(-30))
    vt = box('vtail', (-22, 0, 5.0), (5, .35, 8), bl, .1, root); vt.rotation_euler = (0, math.radians(-30), 0)
    box('stripe', (0, 0, -.3), (34, 4.05, .5), bl, 0, root)
    return root
JET = jet()

# ------------------------------------------------------------------ the classroom (x = 3000)
CX = 3000.0
clm = M('classwall', (.85, .8, .68), .85); flm = M('classfloor', (.45, .3, .18), .6)
box('cfloor', (CX, 0, -.05), (14, 12, .1), flm); box('cceil', (CX, 0, 4.1), (14, 12.4, .1), M('ceil', (.92, .9, .85), .9)); box('cwallF', (CX, -6.2, 2), (14, .2, 4.2), clm)
for _x in (-3, 3): box('ceillamp', (CX + _x, 0, 4.02), (.5, 3.0, .06), M('clamp', (1, .95, .85), .3, 0, 0, (1, .93, .8), 5))
box('cwallB', (CX, 6, 2), (14, .2, 4.2), clm); box('cwallL', (CX - 7, 0, 2), (.2, 12, 4.2), clm); box('cwallR', (CX + 7, 0, 2), (.2, 12, 4.2), clm)
bm_board = bpy.data.materials.new('boardm'); nt, N, L = kit.nodes(bm_board); o_ = N.new('ShaderNodeOutputMaterial'); b_ = N.new('ShaderNodeBsdfPrincipled'); ti = N.new('ShaderNodeTexImage')
ti.image = bpy.data.images.load(f'{ROOT}/board.png'); L.new(ti.outputs['Color'], b_.inputs['Base Color']); b_.inputs['Roughness'].default_value = .3
L.new(ti.outputs['Color'], b_.inputs['Emission Color']); b_.inputs['Emission Strength'].default_value = .25; L.new(b_.outputs[0], o_.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=1, location=(CX, 5.85, 2.1), rotation=(math.radians(90), 0, 0)); BOARD = bpy.context.object; BOARD.scale = (5.6, 3.15, 1); BOARD.data.materials.append(bm_board)
box('bframe', (CX, 5.9, 2.1), (5.8, .05, 3.35), M('bframe', (.6, .6, .62), .3, .8))
for k, (x, y) in enumerate(((-3, 1), (0, 1), (3, 1), (-3, -2.5), (0, -2.5), (3, -2.5))):
    box('desk', (CX + x, y, .75), (1.6, .9, .06), M('desk', (.6, .45, .3), .6), .02); box('dleg', (CX + x, y, .37), (1.5, .8, .72), M('dlegs', (.3, .3, .32), .5, .7))
win = M('cwindow', (1, .85, .6), .2, 0, 0, (1, .85, .62), 6)
box('window', (CX - 6.88, 0, 2.3), (.05, 4, 2), win)
cl = bpy.data.lights.new('classsun', 'AREA'); cl.energy = 3500; cl.size = 4; cl.color = (1, .82, .6)
CL = kit.link(bpy.data.objects.new('classsun', cl)); CL.location = (CX - 6.5, 0, 2.6); CL.rotation_euler = (0, math.radians(-90), 0)
cl2 = bpy.data.lights.new('classfill', 'AREA'); cl2.energy = 1200; cl2.size = 8
CL2 = kit.link(bpy.data.objects.new('classfill', cl2)); CL2.location = (CX, -3, 4.1)

# ------------------------------------------------------------------ cast + extras
kit.CAST['girl'] = dict(hair='bob', hair_c=(.22, .12, .05), shirt=(.98, .82, .25), stripe=None, pants=(.2, .45, .75), voice='af_heart')
kit.CAST['mom'] = dict(hair='bob', hair_c=(.75, .55, .3), shirt=(.95, .95, .95), stripe=(.3, .55, .85), pants=(.3, .3, .35), voice='af_heart')
EXC = [('curly', (.1, .07, .05), (.2, .55, .85), None), ('spiky', (.9, .8, .5), (.9, .3, .3), None), ('bob', (.05, .04, .04), (.4, .75, .4), (.95, .95, .95)),
       ('beanie', (.2, .25, .6), (.95, .6, .2), None), ('curly', (.4, .2, .1), (.85, .85, .85), (.85, .2, .2)), ('bob', (.85, .6, .3), (.6, .3, .7), None),
       ('spiky', (.05, .05, .05), (.1, .4, .45), None), ('curly', (.95, .85, .6), (.95, .45, .6), None), ('bob', (.3, .15, .08), (.2, .2, .25), (.9, .8, .2)),
       ('spiky', (.5, .3, .15), (.85, .75, .3), None), ('beanie', (.75, .1, .1), (.3, .3, .8), (.95, .95, .95)), ('curly', (.15, .1, .08), (.95, .95, .95), None)]
for k, (hs, hc, sh, st) in enumerate(EXC):
    kit.CAST[f'x{k}'] = dict(hair=hs, hair_c=hc, shirt=sh, stripe=st, pants=random.choice(((.1, .12, .25), (.3, .25, .2), (.08, .08, .09), (.5, .45, .4))), voice='am_puck')
PEOPLE = {}
for who, h in (('leo', 1.75), ('kai', 1.8), ('mia', 1.68), ('girl', 1.38), ('mom', 1.7)): PEOPLE[who] = kit.character(who, (0, 0, -900), h)
for k in range(len(EXC)): PEOPLE[f'x{k}'] = kit.character(f'x{k}', (0, 0, -900), random.uniform(1.55, 1.85))
for r, _ in PEOPLE.values(): ink(r)
for c in CARS: ink(c)
for b_ in BOATS: ink(b_)
ink(HOTEL); ink(JET)
for p in PALMS: ink(p)
LEO, LP = PEOPLE['leo']; KAI, KP = PEOPLE['kai']; MIA, MP = PEOPLE['mia']; GIRL, GP = PEOPLE['girl']; MOM, MOMP = PEOPLE['mom']
XS = [PEOPLE[f'x{k}'] for k in range(len(EXC))]
HEIGHT = {r.name: r.scale[0] for r, _ in PEOPLE.values()}

# ------------------------------------------------------------------ haze (cheap aerial perspective: warm sunset air)
def add_haze(k=.0022, skip=('sea', 'ocean', 'flood', 'tsunami', 'board', 'cwindow', 'bulb', 'headl', 'taill', 'sign')):
    for m in bpy.data.materials:
        if not m.use_nodes or any(m.name.startswith(sk) for sk in skip): continue
        N, L = m.node_tree.nodes, m.node_tree.links
        outs = [n for n in N if n.type == 'OUTPUT_MATERIAL']
        if not outs or not outs[0].inputs['Surface'].links: continue
        out = outs[0]; src = out.inputs['Surface'].links[0].from_socket
        cd = N.new('ShaderNodeCameraData'); ex = N.new('ShaderNodeMath'); ex.operation = 'MULTIPLY'; ex.inputs[1].default_value = -k
        L.new(cd.outputs['View Distance'], ex.inputs[0]); e2 = N.new('ShaderNodeMath'); e2.operation = 'EXPONENT'; L.new(ex.outputs[0], e2.inputs[0])
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(e2.outputs[0], inv.inputs[1])
        cl_ = N.new('ShaderNodeMath'); cl_.operation = 'MINIMUM'; cl_.inputs[1].default_value = .75; L.new(inv.outputs[0], cl_.inputs[0])
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (.95, .55, .42, 1); em.inputs['Strength'].default_value = .55
        mx = N.new('ShaderNodeMixShader'); L.new(cl_.outputs[0], mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs['Surface'])
add_haze()
for _m in bpy.data.materials:   # emissive surfaces glow but are not sampled as lights (render time); no subsurface
    try: _m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    if _m.node_tree:
        for _n in _m.node_tree.nodes:
            if _n.type == 'BSDF_PRINCIPLED': _n.inputs['Subsurface Weight'].default_value = 0.0

# ------------------------------------------------------------------ animation helpers
FAR = Vector((0, 0, -900))
ACTORS = [WAVE, WAVE2, SEA, FLOOD, JET, SWELL] + CARS + FISH + [r for r, _ in PEOPLE.values()]
def place(o, loc, yaw=0.0, f=None):
    o.rotation_mode = 'XYZ'; o.location = loc; o.rotation_euler = (0, 0, math.radians(yaw))
    if f: o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
def stand(r, x, y, yaw=0.0): place(r, (x, y, H(x, y)), yaw)
def camk(f, loc, look, lens=None):
    key(CAM, 'location', f, Vector(loc)); key(CT, 'location', f, Vector(look))
    if lens: key(CAM.data, 'lens', f, lens)
def handheld(f0, f1, amp=.04, rate=.35):
    if not (CT.animation_data and CT.animation_data.action): return
    for fc in all_fc(CT.animation_data.action):
        ax = fc.array_index
        for f in range(f0, f1 + 1, 3):
            v = fc.evaluate(f); fc.keyframe_points.insert(f, v + amp * math.sin(f * rate + ax * 2.1) + amp * .5 * math.sin(f * rate * 2.3 + ax))
def dof(fstop, target=None, dist=None):
    CAM.data.dof.use_dof = fstop is not None
    if fstop and (dist or 99) < 5: fl.energy = 60   # close-ups: gentle fill
    if fstop:
        CAM.data.dof.aperture_fstop = fstop
        if target is not None: CAM.data.dof.focus_object = target
        else: CAM.data.dof.focus_object = None; CAM.data.dof.focus_distance = dist or 5
def expr(P, f, e): kit.set_expr(P, f, e)
def run(r, P, f0, f1, p0, p1, speed=1.0, ph=0.0, ground=True):
    """run from p0 to p1 (x, y): facing the direction of travel, legs/arms swing, body bobs and leans forward"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; yaw = math.atan2(dx, -dy)   # characters face -Y at yaw 0
    h = r.scale[0]
    for f in range(f0, f1 + 1, 2):
        u = (f - f0) / max(1, f1 - f0); x, y = p0[0] + dx * u, p0[1] + dy * u; s = math.sin((f - f0) * .55 * speed + ph)
        z = (H(x, y) if ground else 0) + abs(math.cos((f - f0) * .55 * speed + ph)) * .06 * h
        key(r, 'location', f, Vector((x, y, z)), 'LINEAR'); key(r, 'rotation_euler', f, (math.radians(12), 0, yaw), 'LINEAR')
        key(P['leg_l'], 'rotation_euler', f, (math.radians(45 * s), 0, 0)); key(P['leg_r'], 'rotation_euler', f, (math.radians(-45 * s), 0, 0))
        key(P['arm_l'], 'rotation_euler', f, (math.radians(-50 * s), math.radians(-15), 0)); key(P['arm_r'], 'rotation_euler', f, (math.radians(50 * s), math.radians(15), 0))
def idle(r, P, f0, f1, ph=0.0):
    for f in range(f0, f1 + 1, 6):
        s = math.sin((f - f0) * .12 + ph)
        key(P['arm_l'], 'rotation_euler', f, (math.radians(4 * s), math.radians(-12), 0)); key(P['arm_r'], 'rotation_euler', f, (math.radians(-4 * s), math.radians(12), 0))
        key(P['head'], 'rotation_euler', f, (0, math.radians(3 * s), math.radians(-90 + 6 * s)))
def point(P, f, side='arm_r', up=70):
    key(P[side], 'rotation_euler', f, (math.radians(up), math.radians(20 if side == 'arm_r' else -20), 0))
def cheer(P, f0, f1):
    for f in range(f0, f1 + 1, 4):
        s = (f - f0) // 4 % 2
        key(P['arm_l'], 'rotation_euler', f, (0, math.radians(-150 - 15 * s), 0)); key(P['arm_r'], 'rotation_euler', f, (0, math.radians(150 + 15 * s), 0))
def wave_at(o, f0, f1, y0, y1, x=0.0, z=0.0):
    key(o, 'location', f0, Vector((x, y0, z)), 'LINEAR'); key(o, 'location', f1, Vector((x, y1, z)), 'LINEAR')
def sea_level(f, z, interp='BEZIER'): key(SEA, 'location', f, Vector((0, 300, z)), interp)
def flood(f0, f1, z0, z1, y0=-60, y1=-60):
    key(FLOOD, 'location', f0, Vector((0, y0, z0))); key(FLOOD, 'location', f1, Vector((0, y1, z1)))
def flop(fh, f0, f1, x, y, ph=0.0):
    for k, f in enumerate(range(f0, f1 + 1, 3)):
        z = H(x, y) + .06 + (.25 if (k + int(ph)) % 3 == 0 else .02)
        key(fh, 'location', f, Vector((x + .05 * math.sin(k), y, z))); key(fh, 'rotation_euler', f, (math.radians(70 * math.sin(k * 1.9 + ph)), math.radians(15 * math.cos(k)), ph))
def drift_car(c, f0, f1, p0, p1, z0, z1, spin=40):
    key(c, 'location', f0, Vector((p0[0], p0[1], z0))); key(c, 'location', f1, Vector((p1[0], p1[1], z1)))
    key(c, 'rotation_euler', f0, tuple(c.rotation_euler)); r = c.rotation_euler
    key(c, 'rotation_euler', f1, (r[0] + math.radians(random.uniform(-12, 12)), r[1] + math.radians(random.uniform(-10, 10)), r[2] + math.radians(spin)))

def reset_state():
    for o in ACTORS + [CAM, CT, CAM.data]: clear_anim(o)
    for r, P in PEOPLE.values():
        for p in ('arm_l', 'arm_r', 'leg_l', 'leg_r', 'head'): clear_anim(P[p])
        for p in ('arm_l', 'arm_r', 'leg_l', 'leg_r'): P[p].rotation_euler = (0, 0, 0)
        P['arm_l'].rotation_euler = (0, math.radians(-12), 0); P['arm_r'].rotation_euler = (0, math.radians(12), 0); P['head'].rotation_euler = (0, 0, math.radians(-90))
        expr(P, 1, 'neutral')
    for o in ACTORS: o.location = FAR; o.rotation_euler = (0, 0, 0)
    SEA.location = (0, 300, 0); FLOOD.location = (0, -60, -5)
    park_cars(); CAM.data.lens = 30; CAM.data.dof.use_dof = False; fl.energy = 900
    for f in FISH: f.location = FAR
    WAVE.location = FAR; WAVE2.location = FAR

SHOTS = []
def shot(name, line, t0, t1):
    def deco(fn): SHOTS.append((name, line, t0, t1, fn)); return fn
    return deco
def T(line): return DURS[line] + .4
def crowd(f0, f1, n, xr, yr, dest_dy=-40, speed=1.0, skip=()):
    """extras running inland from the beach"""
    used = []
    for k, (r, P) in enumerate(XS[:n]):
        if k in skip: continue
        x0, y0 = random.uniform(*xr), random.uniform(*yr)
        run(r, P, f0, f1, (x0, y0), (x0 + random.uniform(-3, 3), y0 + dest_dy * random.uniform(.8, 1.1)), random.uniform(.9, 1.15) * speed, random.uniform(0, 6))
        expr(P, f0, random.choice(('scared', 'worried', 'surprised'))); used.append(r)
    return used

# =================================================================== SHOTS
@shot('0a', 0, -XF, 1.25)
def s0a(f0, f1):   # HOOK: low under the curling lip of the tsunami, backlit teal glow, spray flying, fast push-in; Leo sprinting toward camera
    wave_at(WAVE, f0, f1, 13, 7, 0, -.6); sea_level(f0, -1.2)
    run(LEO, LP, f0, f1, (-6.5, -4.0), (-7.5, -8.0), 1.3); expr(LP, f0, 'scared')
    camk(f0, (-10.2, -10.8, 1.0), (4, 6, 8.0), 18); camk(f1, (-9.6, -10.6, 1.1), (4, 3, 8.5), 18)
    handheld(f0, f1, .12, 1.1); return CAM
@shot('0b', 0, 1.25, T(0))
def s0b(f0, f1):   # the drained seabed: fish flopping on wet sand, stranded boats, the sea a thin line far out; Leo turns and runs
    sea_level(f0, -3.4); wave_at(WAVE, f0, f1, 330, 300, 0, -.5)
    flop(FISH[0], f0, f1, 1.2, 8.0, 0); flop(FISH[1], f0, f1, -.6, 9.5, 1.3); flop(FISH[2], f0, f1, 2.2, 10.5, 2.1)
    stand(LEO, .4, 4.0, 180); expr(LP, f0, 'surprised'); expr(LP, f0 + 14, 'scared')
    key(LEO, 'rotation_euler', f0, (0, 0, math.radians(180))); key(LEO, 'rotation_euler', f0 + 12, (0, 0, math.radians(20)))
    run(LEO, LP, f0 + 14, f1, (.4, 4.0), (-.4, -1.0), 1.2)
    camk(f0, (1.7, -.4, 1.2), (-.2, 14, .2), 24); camk(f1, (1.5, -1.2, 1.3), (-.2, 10, .6), 24)
    handheld(f0, f1, .05); return CAM
@shot('1a', 1, -XF, .95)
def s1a(f0, f1):   # 1: the beach road, your car (jam)
    camk(f0, (-12, -30.5, 1.4), (-2, -37.5, 1.6), 24); camk(f1, (-9, -31, 1.5), (2, -37.5, 1.7), 24); handheld(f0, f1, .03); return CAM
@shot('1b', 1, .95, 1.95)
def s1b(f0, f1):   # 2: palm trees swaying
    camk(f0, (1, -12, 1.5), (6.5, -22, 7.5), 24); camk(f1, (3, -12.5, 1.6), (6.5, -22, 8.5), 24); handheld(f0, f1, .03); return CAM
@shot('1c', 1, 1.95, 3.0)
def s1c(f0, f1):   # 3: the concrete hotel (crane up)
    camk(f0, (8, -14, 2), (HX, HY, 8), 22); camk(f1, (6, -14, 8), (HX, HY, 15), 22); handheld(f0, f1, .03); return CAM
@shot('1d', 1, 3.0, T(1))
def s1d(f0, f1):   # 4: the green hill behind town
    camk(f0, (-4, -104, 3), (-30, -170, 18), 24); camk(f1, (-6, -105, 5), (-30, -170, 20), 24); handheld(f0, f1, .03); return CAM
@shot('2a', 2, -XF, 1.6)
def s2a(f0, f1):   # Leo's face: worried, looking at the empty sea
    stand(LEO, 0, -6, 180); expr(LP, f0, 'worried'); idle(LEO, LP, f0, f1)
    key(LP['head'], 'rotation_euler', f0, (0, 0, math.radians(-90))); key(LP['head'], 'rotation_euler', f1, (0, math.radians(8), math.radians(-80)))
    sea_level(f0, -3.4)
    camk(f0, (.5, -2.2, 1.55), (0, -6, 1.45), 45); camk(f1, (.35, -2.8, 1.5), (0, -6, 1.45), 48); dof(2.0, None, 3.6); handheld(f0, f1, .01); return CAM
@shot('2b', 2, 1.6, T(2))
def s2b(f0, f1):   # wide from over the drained sea: the whole town + hill; a white line on the horizon
    sea_level(f0, -3.4); wave_at(WAVE, f0, f1, 520, 470, 0, -1.0)
    crowd(f0, f1, 8, (-30, 30), (-18, -8), -10, .6)
    camk(f0, (10, 70, 14), (0, -40, 4), 20); camk(f1, (8, 62, 12.5), (0, -40, 5), 20); handheld(f0, f1, .04); return CAM
@shot('3a', 3, -XF, 1.7)
def s3a(f0, f1):   # open ocean: the airliner and the barely-visible swell racing below it (camera tracks at their speed)
    v = 26.0
    key(SWELL, 'location', f0, Vector((OX, 0, 0)), 'LINEAR'); key(SWELL, 'location', f1, Vector((OX, -v * (f1 - f0) / 24 * 3, 0)), 'LINEAR')
    SWELL.rotation_euler = (0, 0, 0)
    key(JET, 'location', f0, Vector((OX - 10, 40, 60)), 'LINEAR'); key(JET, 'location', f1, Vector((OX - 10, 40 - v * (f1 - f0) / 24 * 3, 60)), 'LINEAR'); JET.rotation_euler = (0, 0, math.radians(-90))
    camk(f0, (OX + 70, 70, 14), (OX, 20, 25), 22); camk(f1, (OX + 70, 70 - v * (f1 - f0) / 24 * 3, 16), (OX, 20 - v * (f1 - f0) / 24 * 3, 28), 22)
    handheld(f0, f1, .08); return CAM
@shot('3b', 3, 1.7, T(3))
def s3b(f0, f1):   # low over the water: the jet roars overhead, the swell passes under camera
    key(SWELL, 'location', f0, Vector((OX, 120, 0)), 'LINEAR'); key(SWELL, 'location', f1, Vector((OX, -60, 0)), 'LINEAR')
    key(JET, 'location', f0, Vector((OX, 140, 32)), 'LINEAR'); key(JET, 'location', f1, Vector((OX, -60, 30)), 'LINEAR'); JET.rotation_euler = (0, 0, math.radians(-90))
    camk(f0, (OX + 14, -20, 3.5), (OX, 60, 14), 20); camk(f1, (OX + 14, -22, 3.5), (OX, -10, 22), 20)
    handheld(f0, f1, .05); return CAM
@shot('4a', 4, -XF, 2.1)
def s4a(f0, f1):   # the jam: Kai at the wheel, worried, horns, nothing moves; people run past between cars
    crowd(f0, f1, 6, (-20, 10), (-31, -30), -26, 1.0)
    c = CARS[4]; kx, ky = c.location.x, c.location.y; stand(KAI, kx - .3, -33.4, 160); point(KP, f0 + 10, 'arm_r', 100); expr(KP, f0, 'worried'); expr(KP, f0 + 26, 'scared')
    camk(f0, (kx + 3.6, -30.4, 1.7), (kx - .6, -34.6, 1.45), 30); camk(f1, (kx + 2.8, -30.9, 1.65), (kx - .6, -34.6, 1.45), 32)
    dof(3.2, None, 4.6); handheld(f0, f1, .02); return CAM
@shot('4b', 4, 2.1, 4.2)
def s4b(f0, f1):   # the surge pours into the road: cars float and spin away
    flood(f0, f1, .2, 2.0, -40, -50)
    for k, c in enumerate(CARS[:10]):
        x, y = c.location.x, c.location.y; drift_car(c, f0, f1, (x, y), (x - 2 + random.uniform(-2, 2), y - 10 - random.uniform(0, 6)), H(x, y) + .2, 1.6 + random.uniform(-.3, .3), random.uniform(-60, 60))
    camk(f0, (22, -20, 7), (0, -40, 1), 24); camk(f1, (20, -21, 8.5), (-3, -46, 1.5), 24); handheld(f0, f1, .07, .9); return CAM
@shot('4c', 4, 4.2, T(4))
def s4c(f0, f1):   # close: one car tips and rolls in the brown water
    flood(f0, f1, 1.4, 2.1, -40, -45); c = CARS[2]
    key(c, 'location', f0, Vector((-14, -37, 1.5))); key(c, 'location', f1, Vector((-18, -41, 1.65)))
    key(c, 'rotation_euler', f0, (math.radians(8), 0, math.radians(30))); key(c, 'rotation_euler', f1, (math.radians(38), math.radians(-12), math.radians(75)))
    camk(f0, (-8, -30.5, 3.0), (-15, -38, 1.8), 30); camk(f1, (-9, -31.5, 2.6), (-17, -41, 1.8), 32); dof(4.0, None, 9); handheld(f0, f1, .05, 1.0); return CAM
@shot('5a', 5, -XF, 1.7)
def s5a(f0, f1):   # Leo hugging the hero palm, scrambling up
    p = HERO_PALM.location; LEO.rotation_mode = 'XYZ'
    yw = HERO_PALM.rotation_euler.z
    def tp(zl):   # point on the (leaning) trunk at local height zl, in world space
        xl = .57 / 3.3 * zl if zl < 3.3 else .57 + (zl - 3.3) * .95 / 3.35
        return Vector((p.x + xl * math.cos(yw), p.y + xl * math.sin(yw), p.z + zl))
    a0, a1 = tp(2.5), tp(4.0)
    key(LEO, 'location', f0, Vector((a0.x - .32, a0.y, p.z + 1.4))); key(LEO, 'location', f1, Vector((a1.x - .32, a1.y, p.z + 2.9)))
    key(LEO, 'rotation_euler', f0, (0, 0, math.radians(90))); expr(LP, f0, 'scared')
    for f in range(f0, f1 + 1, 4):
        s = (f - f0) // 4 % 2
        key(LP['arm_l'], 'rotation_euler', f, (math.radians(-120 - 30 * s), math.radians(-30), 0)); key(LP['arm_r'], 'rotation_euler', f, (math.radians(-150 + 30 * s), math.radians(30), 0))
        key(LP['leg_l'], 'rotation_euler', f, (math.radians(-40 * s - 10), 0, 0)); key(LP['leg_r'], 'rotation_euler', f, (math.radians(-40 * (1 - s) - 10), 0, 0))
    camk(f0, (a0.x - 2.9, a0.y - 3.6, p.z + 1.6), (a0.x - .3, a0.y, p.z + 2.4), 30); camk(f1, (a1.x - 2.6, a1.y - 3.2, p.z + 3.0), (a1.x - .3, a1.y, p.z + 3.9), 30)
    handheld(f0, f1, .03); return CAM
@shot('5b', 5, 1.7, T(5))
def s5b(f0, f1):   # wide: palms standing in the churning flood, debris (a car) sweeping between them
    flood(f0, f1, 1.2, 2.4, -20, -22); c = CARS[6]
    key(c, 'location', f0, Vector((-6, -12, 1.7))); key(c, 'location', f1, Vector((-10, -26, 2.2))); key(c, 'rotation_euler', f0, (0, .1, .4)); key(c, 'rotation_euler', f1, (.3, -.2, 1.6))
    camk(f0, (14, 2, 9), (0, -24, 4), 22); camk(f1, (12, 0, 10), (-2, -26, 4), 22); handheld(f0, f1, .05); return CAM
@shot('6a', 6, -XF, 1.75)
def s6a(f0, f1):   # people rushing along the hotel balconies to the stairs, upper floors
    for k, (r, P) in enumerate(XS[:5]):
        fl_ = 5; z = .6 + fl_ * FLR + .12; x0 = HX - 13 + k * 2.3
        run(r, P, f0, f1, (x0 + 7, HY + 8.0), (x0, HY + 8.0), 1.0, k, ground=False)
        for f in range(f0, f1 + 1, 2): r.location.z = z + abs(math.cos((f - f0) * .55 + k)) * .1; r.keyframe_insert('location', index=2, frame=f)
        expr(P, f0, 'worried')
    camk(f0, (HX - 17, HY + 9.4, .6 + 5 * FLR + 1.6), (HX + 4, HY + 7.6, .6 + 5 * FLR + .6), 24); camk(f1, (HX - 16, HY + 9.6, .6 + 5 * FLR + 1.7), (HX + 2, HY + 7.6, .6 + 5 * FLR + .6), 24); handheld(f0, f1, .03); return CAM
@shot('6b', 6, 1.75, T(6))
def s6b(f0, f1):   # water surging around the ground floor; Mia + extras up on the roof, safe-ish
    flood(f0, f1, 1.0, 4.2, -50, -55)
    zr = .6 + FLR * NFL + .6
    for k, (r, P) in enumerate([PEOPLE['mia']] + XS[5:9]):
        place(r, (HX + (-13.5, -11.5, -9.5, 10, 12.5)[k], HY + 5.8 - .6 * (k % 2), zr), 0); idle(r, P, f0, f1, k); expr(P, f0, 'worried' if k else 'surprised')
    point(MP, f0 + 6)
    for k, c in enumerate(CARS[10:14]):
        drift_car(c, f0, f1, (HX - 20 + k * 9, HY + 12), (HX - 24 + k * 9, HY + 2), 3.2, 4.0, random.uniform(-40, 40))
    camk(f0, (HX - 4, HY + 17, 27.5), (HX - 9, HY + 5, 23.5), 26); camk(f1, (HX - 6, HY + 16, 28), (HX - 10, HY + 5, 23.6), 26); handheld(f0, f1, .05); return CAM
@shot('7a', 7, -XF, 1.8)
def s7a(f0, f1):   # the crowd charges up the dirt path on the hill, camera tracking backward up the slope
    y0, y1 = -118, -132; px = lambda y: -20 + (y + 110) * .35
    for k, (r, P) in enumerate(XS[:9]):
        yy = y0 - k * 1.6 + random.uniform(-.6, .6)
        run(r, P, f0, f1, (px(yy) + random.uniform(-1.4, 1.4), yy), (px(yy - 12) + random.uniform(-1.4, 1.4), yy - 12), 1.05, k)
        expr(P, f0, 'scared' if k % 2 else 'worried')
    run(LEO, LP, f0, f1, (px(y0 + 2), y0 + 2), (px(y0 - 10), y0 - 10), 1.1); expr(LP, f0, 'scared')
    camk(f0, (px(-128) + 4, -128, H(px(-128), -128) + 3.0), (px(-117), -117, H(px(-117), -117) + 1.0), 26)
    camk(f1, (px(-140) + 4, -140, H(px(-140), -140) + 3.2), (px(-129), -129, H(px(-129), -129) + 1.0), 26)
    handheld(f0, f1, .06, .8); return CAM
@shot('7b', 7, 1.8, T(7))
def s7b(f0, f1):   # from the hilltop: the town below, the wave line racing in across the bay
    sea_level(f0, -3.4); wave_at(WAVE, f0, f1, 260, 200, 0, -.5)
    camk(f0, (-48, -185, H(-48, -185) + 4), (0, 40, 0), 22); camk(f1, (-46, -183, H(-46, -183) + 4.5), (4, 40, 0), 22); handheld(f0, f1, .03); return CAM
@shot('8a', 8, -XF, 2.0)
def s8a(f0, f1):   # FOUR WINS: Leo, Kai and Mia on the hilltop cheer; the camera orbits
    hx, hy = -50, -180
    for k, ((r, P), e) in enumerate(((PEOPLE['leo'], 'happy'), (PEOPLE['kai'], 'smirk'), (PEOPLE['mia'], 'happy'))):
        stand(r, hx + (k - 1) * 1.3, hy + .3 * k, 180 + (k - 1) * 12); expr(P, f0, e)
    cheer(LP, f0, f1); cheer(MP, f0 + 2, f1); idle(KAI, KP, f0, f1); point(KP, f0 + 4, 'arm_r', 120)
    camk(f0, (hx + 1.2, hy + 4.9, H(hx, hy) + 1.5), (hx, hy, H(hx, hy) + 1.3), 26); camk(f1, (hx - 1.2, hy + 4.7, H(hx, hy) + 1.8), (hx, hy, H(hx, hy) + 1.3), 26)
    dof(3.5, None, 4.6); handheld(f0, f1, .02); return CAM
@shot('8b', 8, 2.0, T(8))
def s8b(f0, f1):   # ...but the first wave floods the town, and a bigger second wave rises behind it
    flood(f0, f1, 1.5, 3.5, -40, -45); sea_level(f0, 1.0)
    wave_at(WAVE2, f0, f1, 230, 190, 0, -.5)
    stand(KAI, -50, -180, 180); expr(KP, f0, 'worried'); idle(KAI, KP, f0, f1)
    camk(f0, (-51.5, -184, H(-50, -180) + 2.0), (-10, 60, 2), 24); camk(f1, (-51.0, -183.5, H(-50, -180) + 2.2), (-4, 60, 4), 26)
    handheld(f0, f1, .02); return CAM
@shot('9a', 9, -XF, 2.3)
def s9a(f0, f1):   # PHUKET, 2004: a busy beach; the sea rushes out; tourists wander toward it, the girl stops
    key(SEA, 'location', f0, Vector((0, 300, .2))); key(SEA, 'location', f1, Vector((0, 300, -2.0)))
    for k, (r, P) in enumerate(XS[:6]):
        x0 = -12 + k * 4.5; y0 = -6 + random.uniform(-2, 2)
        run(r, P, f0, f1, (x0, y0), (x0 + random.uniform(-1, 1), y0 + 3.5), .45, k); expr(P, f0, random.choice(('surprised', 'happy', 'neutral')))
    stand(GIRL, 1.0, -12, 180); expr(GP, f0, 'surprised'); idle(GIRL, GP, f0, f1)
    stand(MOM, 2.6, -13.5, 200); expr(MOMP, f0, 'neutral')
    camk(f0, (-3.0, -17.0, 1.5), (1, 4, .9), 28); camk(f1, (-2.6, -16.2, 1.4), (1, 5, .8), 30); handheld(f0, f1, .03); return CAM
@shot('9b', 9, 2.3, T(9))
def s9b(f0, f1):   # close on the girl: she knows that sign
    stand(GIRL, 1.0, -12, 180); idle(GIRL, GP, f0, f1); expr(GP, f0, 'surprised'); expr(GP, f0 + 20, 'worried')
    key(SEA, 'location', f0, Vector((0, 300, -1.5))); key(SEA, 'location', f1, Vector((0, 300, -2.6)))
    camk(f0, (1.0, -12 + 2.0, 1.05), (1.0, -12, 1.12), 40); camk(f1, (.8, -12 + 1.7, 1.05), (1.0, -12, 1.12), 44); dof(2.0, None, 1.85); handheld(f0, f1, .01); return CAM
@shot('10a', 10, -XF, T(10))
def s10a(f0, f1):   # two weeks before: the classroom, the whiteboard diagram, the girl at her desk
    place(GIRL, (CX - 1.5, -1.3, 0), 145); expr(GP, f0, 'neutral'); expr(GP, f0 + 30, 'surprised')
    for k, (r, P) in enumerate(XS[:3]): place(r, (CX + (-3, 3, 0)[k], (1.6, 1.6, 1.6)[k], -.05), 180); idle(r, P, f0, f1, k)
    idle(GIRL, GP, f0, f1)
    camk(f0, (CX + .6, -4.6, 1.35), (CX - .9, 5.8, 1.75), 26); camk(f1, (CX + .2, -3.6, 1.4), (CX - .7, 5.8, 1.85), 28); handheld(f0, f1, .015); return CAM
@shot('11a', 11, -XF, 1.9)
def s11a(f0, f1):   # the girl leads the whole beach inland, the crowd streaming behind her toward camera
    run(GIRL, GP, f0, f1, (0, -11), (0, -20), 1.2); expr(GP, f0, 'worried')
    run(MOM, MOMP, f0, f1, (2, -8.5), (1.8, -19), 1.1); expr(MOMP, f0, 'scared')
    for k, (r, P) in enumerate(XS):
        x0 = random.uniform(-7, 7); y0 = random.uniform(-9, -3)
        run(r, P, f0, f1, (x0, y0), (x0 * .7, y0 - 9), random.uniform(1.0, 1.2), k); expr(P, f0, random.choice(('scared', 'worried')))
    camk(f0, (-1.5, -24, 1.7), (0, -10, 1.3), 28); camk(f1, (-1.8, -28, 1.8), (0, -16, 1.3), 28); handheld(f0, f1, .05, .8); return CAM
@shot('11b', 11, 1.9, T(11))
def s11b(f0, f1):   # the empty beach, umbrellas alone; the wave arrives with nobody left on the sand
    sea_level(f0, -3.0); wave_at(WAVE, f0, f1, 70, 40, 0, -.5)
    camk(f0, (-12, -30, 6), (0, 20, 4), 22); camk(f1, (-11, -29, 6.5), (0, 20, 5), 22); handheld(f0, f1, .03); return CAM
@shot('12a', 12, -XF, 1.3)
def s12a(f0, f1):   # LOOP 1: the sea draining past the camera across the wet sand
    key(SEA, 'location', f0, Vector((0, 300, -.2))); key(SEA, 'location', f1, Vector((0, 300, -1.6)))
    flop(FISH[0], f0, f1, 1.5, 5.0, 0); flop(FISH[1], f0, f1, 2.4, 6.2, 1.7)
    camk(f0, (.8, 3.2, .4), (2.0, 12, .0), 28); camk(f1, (.9, 3.6, .38), (2.2, 14, .0), 28); dof(3.0, None, 2.0); handheld(f0, f1, .02); return CAM
@shot('12b', 12, 1.3, T(12))
def s12b(f0, f1):   # LOOP 2: the lip of the wave fills the sky again, matching frame 1
    wave_at(WAVE, f0, f1, 24, 13, 0, -.6); sea_level(f0, -1.2)
    run(LEO, LP, f0, f1, (-5.5, 0.0), (-6.5, -4.0), 1.3); expr(LP, f0, 'scared')
    camk(f0, (-16, -13, 1.0), (4, 10, 7.5), 18); camk(f1, (-10.2, -10.8, 1.0), (4, 6, 8.0), 18)
    handheld(f0, f1, .1, 1.1); return CAM

INKSHOTS = {'2a', '4a', '8a', '9b'}
# =================================================================== render
if PREVIEW == 'mid':
    PV = []
    for (name, line, t0, t1, fn) in SHOTS:
        f0 = max(1, fr(t0)); f1 = min(NF(line), fr(t1) - 1 if t1 < DURS[line] + .35 else NF(line)); PV.append((line, (f0 + f1) // 2))
else: PV = [tuple(int(v) for v in p.split(':')) for p in PREVIEW.split(',')] if PREVIEW else []
for (name, line, t0, t1, fn) in SHOTS:
    if (ONLY and line not in ONLY) or (SHOTSEL and name not in SHOTSEL.split(',')): continue
    f0 = max(1, fr(t0)); f1 = min(NF(line), fr(t1) - 1 if t1 < DURS[line] + .35 else NF(line))
    if PREVIEW:
        fps_ = [fp for (l_, fp) in PV if l_ == line and f0 <= fp <= f1]
        if not fps_: continue
    if f1 < f0: continue
    T_ = time.time(); reset_state(); c = fn(f0, f1); sc.camera = c
    sc.render.use_freestyle = name in INKSHOTS and os.environ.get('FREESTYLE', '1') == '1'
    used = {o for o in ACTORS if o.animation_data and o.animation_data.action} | {o for o in ACTORS if (o.location - FAR).length > 1}
    for o in ACTORS:
        h = o not in used
        for ch in [o] + list(o.children_recursive): ch.hide_render = h
    for o in (SEA, FLOOD): o.hide_render = (o.location.z < -4.5 and not (o.animation_data and o.animation_data.action))
    if PREVIEW:
        os.makedirs(f'{ROOT}/preview', exist_ok=True)
        for fp in fps_:
            variants = [('base', {})]
            if os.environ.get('BENCH'):
                variants = [('s12', dict(samples=12)), ('s8t1', dict(samples=8, thr=.1)), ('s8t1nomb', dict(samples=8, thr=.1, mb=False)), ('s8t1b2', dict(samples=8, thr=.1, bounces=2)), ('s6t1', dict(samples=6, thr=.12))]
            for vn, v in variants:
                if 'samples' in v: sc.cycles.samples = v['samples']
                if 'thr' in v: sc.cycles.adaptive_threshold = v['thr']
                if 'mb' in v: sc.render.use_motion_blur = v['mb']
                if 'bounces' in v: sc.cycles.max_bounces = v['bounces']; sc.cycles.glossy_bounces = 1; sc.cycles.diffuse_bounces = 1
                t_ = time.time(); sc.frame_set(fp); sc.render.filepath = f'{ROOT}/preview/s{line}_{name}_{fp:04d}_{vn}.png'
                bpy.ops.render.render(write_still=True); print('preview', name, fp, vn, round(time.time() - t_, 1), flush=True)
        continue
    os.makedirs(f'{ROOT}/s{line}', exist_ok=True)
    sc.frame_start, sc.frame_end = f0, f1; sc.frame_step = int(os.environ.get('STEP', 2)); sc.render.filepath = f'{ROOT}/s{line}/f_'
    sc.render.use_overwrite = os.environ.get('OVERWRITE', '0') == '1'
    bpy.ops.render.render(animation=True)
    import shutil
    last = None
    for f in range(f0, f1 + 1):   # hold each rendered frame for 2 frames (on twos)
        p = f'{ROOT}/s{line}/f_{f:04d}.png'
        if (f - f0) % sc.frame_step == 0 and os.path.exists(p): last = p
        elif last: shutil.copy(last, p)
    print('rendered', name, f0, f1, round(time.time() - T_, 1), flush=True)
