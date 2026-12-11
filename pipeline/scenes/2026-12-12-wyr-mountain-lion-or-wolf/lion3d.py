"""WYR Short: meet a mountain lion or a wolf on a trail? FULLY ANIMATED 3D (moving cameras + walking/stalking/leaping animals, motion blur, DOF).
python3 lion3d.py [line ...]          -> /home/claude/b3d/lion/s<line>/f_####.png  (all lines if none given)
PREVIEW="line:frame,line:frame" python3 lion3d.py   -> stills in /home/claude/b3d/lion/preview/
SHOTS="3a,3b" limits to named shots.  RX/RY/SAMPLES/STEP env vars.
Frames follow compose.py's numbering: frame f <-> scene time t = (f-1)/24 - 0.35 (XF);  NF = ceil((dur + 0.75) * 24).
One set: a snowy Colorado foothills trail at winter golden hour (low sun from the west: pink-orange sky, warm rim light, cool blue
snow shadows), ponderosa pines with snow on their boughs, granite boulders and a rock ledge over the trail (CPW: lions pounce from a rock
over a game trail), distant snowy peaks. Cast: Nora (beanie, backpack, poles) hiking; a male mountain lion (kit.predator 'cougar',
~2.4 m nose to tail, a third of it tail); gray wolves (kit.predator 'wolf'), one hero + a pack of 4."""
import sys, math, os, json, random, time
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector, Euler, Matrix
ROOT = '/home/claude/b3d/lion'
CFG = json.load(open('/home/claude/hypotheticool-videos/pipeline/topics/2026-12-12-wyr-mountain-lion-or-wolf.json')); DURS = CFG['durs']
FPS = 24; XF = .35
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 8))
ONLY = [int(a) for a in sys.argv[1:] if a.isdigit()]
SHOTSEL = os.environ.get('SHOTS'); PREVIEW = os.environ.get('PREVIEW')
FURM = float(os.environ.get('FURM', 1.0))
sc = kit.reset(res=(RX, RY), samples=SAMPLES)
sc.cycles.adaptive_threshold = .05; sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.cycles.transparent_max_bounces = 4; sc.cycles.transmission_bounces = 1
sc.render.use_motion_blur = os.environ.get('MB', '1') == '1'; sc.render.motion_blur_shutter = .5
sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.hair_type = 'STRIP'; sc.render.hair_subdiv = 0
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

# ------------------------------------------------------------------ light: winter golden hour from the west (sun low behind-left of the trail)
SUN_EL, SUN_AZ = 9.0, 238.0
SUN = kit.sky(SUN_EL, SUN_AZ, strength=.22, air=1.4, dust=2.0, sun_lamp_energy=5.5)
SUN.data.angle = math.radians(1.5); SUN.data.color = (1, .66, .42)
def sun_vec():
    el, az = math.radians(SUN_EL), math.radians(SUN_AZ); return Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
def area(nm, loc, aim, energy, color=(1, 1, 1), size=4.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
SKYFILL = area('skyfill', (0, -20, 40), (0, 10, 0), 9000, (.55, .65, 1.0), 60)   # cool blue sky light into the shadows
KEY2 = area('key2', (6, 4, 3), (0, 10, 1), 0, (1, .75, .5), 2.0)                # per-shot warm face/rim light (energy set per shot)

# ------------------------------------------------------------------ the trail + ground
def TRX(y): return 1.3 * math.sin(y * .07) - .4 * math.sin(y * .19)
def ground():
    import bmesh
    me = bpy.data.meshes.new('ground'); bm = bmesh.new(); N_ = 150; S = 160.0
    vs = []
    for j in range(N_ + 1):
        row = []
        for i in range(N_ + 1):
            x = -S / 2 + S * i / N_; y = -S / 2 + 20 + S * j / N_
            d = abs(x - TRX(y)); z = .06 * math.sin(x * 1.7) * math.cos(y * 1.3) + .2 * math.sin(x * .21 + 1) * math.sin(y * .17)
            z += max(0, d - 2.5) * .06 + max(0, d - 12) * .12 + (-.08 if d < 1.0 else 0)      # trail is a shallow trough; slopes rise away from it
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(N_):
        for i in range(N_): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new('ground', me))
    for p in ob.data.polygons: p.use_smooth = True
    # snow with a packed, dirt-flecked trail down the middle (distance from the trail centre line via an attribute)
    at = ob.data.attributes.new('trail', 'FLOAT', 'POINT')
    for k, v in enumerate(ob.data.vertices): at.data[k].value = abs(v.co.x - TRX(v.co.y))
    m = bpy.data.materials.new('snowground'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .55; bs.inputs['Subsurface Weight'].default_value = .15; bs.inputs['Subsurface Radius'].default_value = (.6, .8, 1)
    tc = N.new('ShaderNodeTexCoord'); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'trail'
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], nz.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = .9; L.new(a.outputs['Fac'], ad.inputs[2])
    cr = N.new('ShaderNodeValToRGB'); L.new(ad.outputs[0], cr.inputs[0])
    cr.color_ramp.elements[0].position = .75; cr.color_ramp.elements[0].color = (.32, .27, .23, 1)      # packed trail, dirt showing
    cr.color_ramp.elements[1].position = 1.25; cr.color_ramp.elements[1].color = (.88, .9, .95, 1)
    e = cr.color_ramp.elements.new(1.0); e.color = (.62, .62, .66, 1)
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 2; L.new(ad.outputs[0], mr.inputs[0])
    L.new(cr.outputs[0], bs.inputs['Base Color'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 40; n2.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); ob.data.materials.append(m); return ob
GROUND = ground()
def gz(x, y):
    d = abs(x - TRX(y)); return (.06 * math.sin(x * 1.7) * math.cos(y * 1.3) + .2 * math.sin(x * .21 + 1) * math.sin(y * .17)
                              + max(0, d - 2.5) * .06 + max(0, d - 12) * .12 + (-.08 if d < 1.0 else 0))

# distant snowy peaks all around (sunlit pink on the west-facing slopes)
PEAKS = []
for k, (cx, cy, sz, h) in enumerate(((60, 420, 420, 110), (-480, 120, 380, 60), (460, 60, 380, 90), (0, -440, 420, 70), (-360, 420, 300, 80), (330, 400, 300, 100))):
    t = kit.terrain(size=sz, height=h, scale=3.0, kind='snow', seed=k, res=6); t.location = (cx, cy, -h * .35); PEAKS.append(t)

# ------------------------------------------------------------------ ponderosa pines with snow on the boughs (3 variants, instanced)
BARK = kit.mat_pbr('bark', 'pbark'); BARK.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.24, .13, .07, 1)
NEEDLE = M('needles', (.02, .055, .03), .8)
SNOWM = kit.mat_pbr('snow', 'boughsnow')
def pine_variant(k):
    rnd = random.Random(100 + k); col = bpy.data.collections.new(f'pine{k}'); objs = []
    H = rnd.uniform(11, 15)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=.32, radius2=.08, depth=H, location=(0, 0, H / 2)); tr = bpy.context.object; tr.data.materials.append(BARK); objs.append(tr)
    nb = 13
    for b in range(nb):
        z = H * (.28 + .7 * b / nb); r = (1.0 - b / nb) ** .9 * rnd.uniform(2.3, 2.9) + .35
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r, radius2=r * .08, depth=r * 1.25, location=(0, 0, z))
        c = bpy.context.object; c.rotation_euler = (rnd.uniform(-.1, .1), rnd.uniform(-.1, .1), rnd.uniform(0, 6))
        bm_ = c.data; [setattr(v.co, 'z', v.co.z - .35 * r * (1 if (v.co.xy.length > r * .6) else 0) * (.6 + .4 * math.sin(math.atan2(v.co.y, v.co.x) * 7))) for v in bm_.vertices]   # drooping, ragged bough tips
        dm = c.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(f'pn{k}{b}', 'CLOUDS'); tx.noise_scale = .35; dm.texture = tx; dm.strength = .55
        c.data.materials.append(NEEDLE); objs.append(c)
        if b % 2 == 0 and b < nb - 1:
            bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r * .7, radius2=r * .08, depth=r * .7, location=(0, 0, z + r * .32))
            s_ = bpy.context.object; s_.rotation_euler = c.rotation_euler; dm = s_.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = .45
            s_.data.materials.append(SNOWM); objs.append(s_)
    for o in objs:
        for c_ in list(o.users_collection): c_.objects.unlink(o)
        col.objects.link(o)
    return col
PINES = [pine_variant(k) for k in range(3)]
TREES = []
def pine(x, y, s, k):
    e = bpy.data.objects.new('pinei', None); e.instance_type = 'COLLECTION'; e.instance_collection = PINES[k % 3]
    e.location = (x, y, gz(x, y) - .2); e.scale = (s, s, s); e.rotation_euler = (0, 0, random.uniform(0, 6)); kit.link(e); TREES.append(e); return e
for k in range(230):
    y = random.uniform(-45, 110); side = random.choice((-1, 1)); d = random.uniform(5.5, 60) ** 1.0
    x = TRX(y) + side * d
    if (abs(x - 3.2) < 3.5 and abs(y - 12) < 4) or abs(x - TRX(y)) < 7.5: continue
    pine(x, y, random.uniform(.7, 1.25), k)
for (x, y, s) in ((-6.8, 3, 1.1), (7.5, 21, 1.0), (-6.0, 18, 1.2), (6.5, 3, .9), (-6.5, 30, 1.0), (4.8, -6, 1.05), (-4.2, -8, .95)): pine(x, y, s, int(x * 7))

# ------------------------------------------------------------------ granite boulders + the ledge over the trail
ROCKM = bpy.data.materials.new('granite'); nt, N, L = kit.nodes(ROCKM); _o = N.new('ShaderNodeOutputMaterial'); _b = N.new('ShaderNodeBsdfPrincipled')
_tc = N.new('ShaderNodeTexCoord'); _n = N.new('ShaderNodeTexNoise'); _n.inputs['Scale'].default_value = 6; _n.inputs['Detail'].default_value = 10; L.new(_tc.outputs['Object'], _n.inputs[0])
_cr = N.new('ShaderNodeValToRGB'); _cr.color_ramp.elements[0].color = (.16, .13, .12, 1); _cr.color_ramp.elements[1].color = (.5, .44, .4, 1); L.new(_n.outputs['Fac'], _cr.inputs[0])
_g = N.new('ShaderNodeNewGeometry'); _sz = N.new('ShaderNodeSeparateXYZ'); L.new(_g.outputs['Normal'], _sz.inputs[0])
_mr = N.new('ShaderNodeMapRange'); _mr.inputs['From Min'].default_value = .55; _mr.inputs['From Max'].default_value = .75; L.new(_sz.outputs['Z'], _mr.inputs[0])
_mx = N.new('ShaderNodeMix'); _mx.data_type = 'RGBA'; L.new(_mr.outputs[0], _mx.inputs[0]); L.new(_cr.outputs[0], _mx.inputs[6]); _mx.inputs[7].default_value = (.9, .92, .97, 1)   # snow on top faces
L.new(_mx.outputs[2], _b.inputs['Base Color']); _b.inputs['Roughness'].default_value = .8
_bp = N.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = .5; _n2 = N.new('ShaderNodeTexNoise'); _n2.inputs['Scale'].default_value = 30; L.new(_tc.outputs['Object'], _n2.inputs[0])
L.new(_n2.outputs['Fac'], _bp.inputs['Height']); L.new(_bp.outputs['Normal'], _b.inputs['Normal']); L.new(_b.outputs[0], _o.inputs[0])
def boulder(loc, size, seed, rot=0.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=loc); b = bpy.context.object; b.scale = size; b.rotation_euler = (0, 0, rot)
    dm = b.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(f'rk{seed}', 'VORONOI'); tx.noise_scale = .9; dm.texture = tx; dm.strength = .35
    dm2 = b.modifiers.new('d2', 'DISPLACE'); tx2 = bpy.data.textures.new(f'rk2{seed}', 'CLOUDS'); tx2.noise_scale = .3; dm2.texture = tx2; dm2.strength = .12
    b.data.materials.append(ROCKM); kit.smooth(b, 0); return b
LEDGE_TOP = Vector((3.3, 12.0, 2.35))   # where the lion crouches, 2.3 m above the trail
boulder((3.9, 12.3, .9), (2.2, 1.9, 1.5), 1, .3); boulder((3.0, 11.6, 1.6), (1.5, 1.2, .9), 2, -.2); boulder((4.8, 13.8, 1.2), (1.6, 1.4, 1.4), 3, .8)
for k in range(26):
    y = random.uniform(-30, 80); side = random.choice((-1, 1)); x = TRX(y) + side * random.uniform(4.5, 14)
    if abs(x - 3.3) < 3 and abs(y - 12) < 3: continue
    s = random.uniform(.3, 1.1); boulder((x, y, gz(x, y) + s * .3), (s * random.uniform(1, 1.6), s, s * .8), 10 + k, random.uniform(0, 6))
# fallen log beside the trail + a wooden trail sign (line 5 insert)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.22, depth=5, location=(-2.4, 6.5, .15), rotation=(0, math.radians(90), math.radians(30))); LOG = bpy.context.object; LOG.data.materials.append(BARK)
SIGNP = Vector((TRX(1.5) + 1.55, 1.5, 0))
WOOD = kit.mat_pbr('wood', 'signwood'); WOOD.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.28, .16, .08, 1)
bpy.ops.mesh.primitive_cube_add(size=1, location=SIGNP + Vector((0, 0, .7))); _p = bpy.context.object; _p.scale = (.12, .12, 1.4); _p.data.materials.append(WOOD)
bpy.ops.mesh.primitive_cube_add(size=1, location=SIGNP + Vector((-.08, 0, 1.25))); SIGNB = bpy.context.object; SIGNB.scale = (.05, 1.15, .5); SIGNB.data.materials.append(WOOD)
bpy.ops.mesh.primitive_cube_add(size=1, location=SIGNP + Vector((-.06, 0, 1.52))); _sc = bpy.context.object; _sc.scale = (.09, 1.25, .06); _sc.data.materials.append(SNOWM)
def sign_text(txt, z, size, nm):
    cu = bpy.data.curves.new(nm, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = .004
    o = kit.link(bpy.data.objects.new(nm, cu)); o.location = SIGNP + Vector((-.112, 0, z)); o.rotation_euler = (math.radians(90), 0, math.radians(-90))
    o.data.materials.append(M(nm + 'm', (.92, .86, .7), .6)); return o
sign_text('CROSIER MOUNTAIN', 1.36, .12, 'sg1'); sign_text('TRAIL', 1.2, .12, 'sg2'); sign_text('LARIMER COUNTY', 1.08, .07, 'sg3')
# mountain lion tracks in the snow beside the trail (4 toes, no claw marks, 3-lobed heel pad), line 5
TRACKM = M('trackm', (.42, .48, .6), .7)
def lion_track(x, y, yaw):
    g = kit.link(bpy.data.objects.new('track', None)); g.location = (x, y, gz(x, y) + .005); g.rotation_euler = (0, 0, yaw)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1); h = bpy.context.object; h.parent = g; h.location = (-.015, 0, 0); h.scale = (.04, .045, .012); h.data.materials.append(TRACKM)
    for k, (dx, dy) in enumerate(((.035, -.034), (.055, -.012), (.055, .014), (.035, .036))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=1); t = bpy.context.object; t.parent = g; t.location = (dx, dy, 0); t.scale = (.017, .014, .01); t.data.materials.append(TRACKM)
for k in range(16):
    y = -1.0 + k * .55; x = TRX(y) + 1.15 + (.1 if k % 2 else -.1); lion_track(x, y, math.radians(90))

# ------------------------------------------------------------------ cast + animals
NORA, NP = kit.character('nora', (0, 0, 0), 1.0); NS = 1.65; NORA.scale = (NS, NS, NS)
PACKM = M('pack', (.55, .12, .06), .6); bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .17, .45)); _pk = bpy.context.object; _pk.scale = (.2, .14, .26); _pk.parent = NORA
_bv = _pk.modifiers.new('b', 'BEVEL'); _bv.width = .04; _bv.segments = 3; _pk.data.materials.append(PACKM)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .25, .4)); _pp = bpy.context.object; _pp.scale = (.14, .05, .12); _pp.parent = NORA; _pp.data.materials.append(M('pack2', (.2, .22, .25), .6))
POLEM = M('polem', (.6, .62, .66), .3, .8)
for nm in ('arm_l', 'arm_r'):   # trekking poles in her hands
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.008, depth=.62, location=(0, -.03, -.4)); pl = bpy.context.object; pl.parent = NP[nm]; pl.rotation_euler = (math.radians(-12), 0, 0); pl.data.materials.append(POLEM)
COUG, CI = kit.predator('cougar', 'lion', fur=True, fur_mul=FURM)
WOLF, WI = kit.predator('wolf', 'wolf0', fur=True, fur_mul=FURM)
PACK = [kit.predator('wolf', f'wolf{k}', fur=True, fur_mul=.45 * FURM) for k in (1, 2, 3)]
for k, (r, i) in enumerate(PACK):   # pack variety: one darker, one paler (gray wolves vary from near-black to cream)
    pm = i['mats']['pelt']; cr_ = [n for n in pm.node_tree.nodes if n.type == 'VALTORGB'][0]
    if k == 0: cr_.color_ramp.elements[0].color = (.25, .23, .21, 1); cr_.color_ramp.elements[1].color = (.015, .015, .015, 1)
    if k == 2: cr_.color_ramp.elements[0].color = (.6, .56, .5, 1); cr_.color_ramp.elements[1].color = (.12, .11, .1, 1)

# falling snow flakes (a sparse cloud that follows the camera) + kicked-up snow puffs
def speck_cloud(n=900, span=(12, 12, 9), r=.012, name='flakes', col=(1, 1, 1), stren=.9):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for k in range(n):
        c = Vector((random.uniform(-1, 1) * span[0] / 2, random.uniform(-1, 1) * span[1] / 2, random.uniform(-1, 1) * span[2] / 2))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r * random.uniform(.5, 1.5), matrix=Matrix.Translation(c))
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new(name, me)); ob.data.materials.append(kit.mat_emit(name + 'm', col, stren))
    ob.visible_shadow = False; return ob
FLAKES = speck_cloud()
PUFFM = bpy.data.materials.new('puff'); nt, N, L = kit.nodes(PUFFM); _o = N.new('ShaderNodeOutputMaterial'); _v = N.new('ShaderNodeVolumePrincipled')
_v.inputs['Color'].default_value = (1, 1, 1, 1); _v.inputs['Density'].default_value = 1.6; L.new(_v.outputs[0], _o.inputs['Volume'])
def make_puff(nm):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); p = bpy.context.object; p.name = nm
    dm = p.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(nm, 'CLOUDS'); tx.noise_scale = .4; dm.texture = tx; dm.strength = .5
    p.data.materials.append(PUFFM); return p
PUFFS = [make_puff(f'puff{k}') for k in range(3)]
# snow clumps that fly off a landing / a lunge (small chunks, physics-like arcs keyed per shot)
CLUMPS = []
for k in range(14):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(.03, .07)); c = bpy.context.object; c.data.materials.append(SNOWM); CLUMPS.append(c)

ACTORS = [NORA, COUG, WOLF] + [r for r, _ in PACK] + PUFFS + CLUMPS + [FLAKES]

# ------------------------------------------------------------------ freeze static scenery (fewer objects to sync every frame)
def bake_static():
    keep = set()
    for r in ACTORS + [GROUND, SIGNB, LOG] + PEAKS: keep.add(r); keep.update(r.children_recursive)
    obs = [o for o in sc.objects if o.type == 'MESH' and o not in keep and o.users_collection and o.users_collection[0] == sc.collection]
    for o in obs:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            try: bpy.ops.object.modifier_apply(modifier=m.name)
            except Exception: pass
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    if obs: bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join()
bake_static()
# atmospheric perspective: distance haze in every opaque material (warm-pink toward the sun side, cheap, no volume)
def add_haze(k=.006, skip=('flakes', 'puff', 'sky', 'track', 'lion', 'wolf', 'nora')):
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
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (.95, .62, .55, 1); em.inputs['Strength'].default_value = .55
        mx = N.new('ShaderNodeMixShader'); L.new(cl_.outputs[0], mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs['Surface'])
add_haze()

# ------------------------------------------------------------------ animation helpers
FAR = Vector((0, 0, -900))
CAM, CT = kit.camera((0, -10, 1.6), (0, 0, 1.2), lens=30); CAM.data.clip_start = .03; CAM.data.clip_end = 900
CAM.data.sensor_width = 24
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
    for f in range(f0, f1 + 1):
        a = amp * (1 - (f - f0) / max(1, f1 - f0)); fc_loc = CAM.location.copy()
def dof(fstop, target=None, dist=None):
    CAM.data.dof.use_dof = fstop is not None
    if fstop:
        CAM.data.dof.aperture_fstop = fstop
        if target is not None: CAM.data.dof.focus_object = target; CAM.data.dof.focus_distance = 0
        else: CAM.data.dof.focus_object = None; CAM.data.dof.focus_distance = dist or 5
def flakes_follow(f0, f1, drift=(.25, .1, -.9)):
    sc.frame_set(f0); bpy.context.view_layer.update(); c0 = CAM.matrix_world.translation.copy()
    sc.frame_set(f1); bpy.context.view_layer.update(); c1 = CAM.matrix_world.translation.copy()
    key(FLAKES, 'location', f0, c0, 'LINEAR'); key(FLAKES, 'location', f1, c1 + Vector(drift) * ((f1 - f0) / 24), 'LINEAR')
def expr(f, e): kit.set_expr(NP, f, e)
def place(o, loc, yaw=0.0, z=None, f=None):
    o.rotation_mode = 'XYZ'; x, y = loc[0], loc[1]; zz = gz(x, y) if z is None else z
    o.location = (x, y, zz); o.rotation_euler = (0, 0, math.radians(yaw))
    if f is not None: o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
def move(o, f0, f1, p0, p1, yaw=None, z0=None, z1=None, interp='LINEAR', arc=0.0):
    """move an animal/person over the ground from p0 to p1 (xy), facing the direction of travel (animals face +X: yaw = heading)"""
    d = Vector((p1[0] - p0[0], p1[1] - p0[1])); hd = math.degrees(math.atan2(d.y, d.x)) if yaw is None else yaw
    n = max(2, (f1 - f0) // 4)
    for k in range(n + 1):
        u = k / n; f = int(f0 + (f1 - f0) * u); x = p0[0] + d.x * u; y = p0[1] + d.y * u
        zz = (gz(x, y) if (z0 is None) else (z0 + (z1 - z0) * u)) + arc * 4 * u * (1 - u)
        key(o, 'location', f, Vector((x, y, zz)), interp); key(o, 'rotation_euler', f, (0, 0, math.radians(hd)), interp)
NFOOT = .035 * NS
def nwalk(f0, f1, p0, p1, speed=1.0, stride=30, back=False):
    """Nora walks p0 -> p1 (her face looks along -Y at yaw 0); back=True: she backs up while facing the other way"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; yaw = math.atan2(dx, -dy) + (math.pi if back else 0)
    for f in range(f0, f1 + 1, 2):
        u = (f - f0) / max(1, f1 - f0); ph = (f - f0) * .42 * speed; s = math.sin(ph)
        x, y = p0[0] + dx * u, p0[1] + dy * u
        key(NORA, 'location', f, Vector((x, y, gz(x, y) + NFOOT + abs(math.cos(ph)) * .03)), 'LINEAR'); key(NORA, 'rotation_euler', f, (0, 0, yaw), 'LINEAR')
        key(NP['leg_l'], 'rotation_euler', f, (math.radians(stride * s), 0, 0)); key(NP['leg_r'], 'rotation_euler', f, (math.radians(-stride * s), 0, 0))
        key(NP['arm_l'], 'rotation_euler', f, (math.radians(-28 * s), math.radians(-14), 0)); key(NP['arm_r'], 'rotation_euler', f, (math.radians(28 * s), math.radians(14), 0))
def nstand(f, loc, yaw_deg):
    x, y = loc; key(NORA, 'location', f, Vector((x, y, gz(x, y) + NFOOT))); key(NORA, 'rotation_euler', f, (0, 0, math.radians(yaw_deg)))
    for p in ('leg_l', 'leg_r'): key(NP[p], 'rotation_euler', f, (0, 0, 0))
def arms(f, l, r):   # (x, y) degrees per arm: y swings the arm out sideways/up (+-180 = straight up)
    key(NP['arm_l'], 'rotation_euler', f, (math.radians(l[0]), math.radians(-l[1]), 0)); key(NP['arm_r'], 'rotation_euler', f, (math.radians(r[0]), math.radians(r[1]), 0))
def look(f, yaw=0.0, pitch=0.0): key(NP['head'], 'rotation_euler', f, (math.radians(pitch), 0, math.radians(-90 + yaw)))
def puff(p, f0, at, size=.5, dur=30, rise=.6):
    key(p, 'location', f0 - 1, FAR, 'CONSTANT'); key(p, 'location', f0, Vector(at), 'LINEAR'); key(p, 'location', f0 + dur, Vector(at) + Vector((0, 0, rise)), 'LINEAR')
    key(p, 'scale', f0, (size * .3, size * .3, size * .2)); key(p, 'scale', f0 + dur, (size, size, size * .7))
    key(p, 'location', f0 + dur + 1, FAR, 'CONSTANT')
def clumps(f0, at, vel=(0, 0, 2.5), spread=1.6, n=10):
    g = -9.8
    for k, c in enumerate(CLUMPS[:n]):
        v = Vector(vel) + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0, 1))) * spread
        key(c, 'location', f0 - 1, FAR, 'CONSTANT')
        for j in range(0, 22, 2):
            t = j / 24; p = Vector(at) + v * t + Vector((0, 0, .5 * g * t * t))
            if p.z < gz(p.x, p.y): break
            key(c, 'location', f0 + j, p, 'LINEAR')
def eye_glint(): pass

def reset_state():
    objs = ACTORS + [CAM, CT, CAM.data, KEY2.data, NP['arm_l'], NP['arm_r'], NP['leg_l'], NP['leg_r'], NP['head']]
    for i in [CI, WI] + [i for _, i in PACK]:
        objs += [i['body'], i['head'], i['neck'], i['jaw']] + i['tail'] + [o for leg in i['legs'].values() for o in leg]
    for o in objs: clear_anim(o)
    for o in ACTORS: o.location = FAR; o.rotation_euler = (0, 0, 0)
    NORA.scale = (NS, NS, NS); FLAKES.scale = (1, 1, 1)
    for p in ('arm_l', 'arm_r', 'leg_l', 'leg_r'): NP[p].rotation_euler = (0, math.radians(12 if p == 'arm_r' else (-12 if p == 'arm_l' else 0)), 0)
    NP['head'].rotation_euler = (0, 0, math.radians(-90))
    for i in [CI, WI] + [i for _, i in PACK]:
        for k, (piv, j1, j2) in i['legs'].items(): piv.rotation_euler, j1.rotation_euler, j2.rotation_euler = [(0, a, 0) for a in i['rest'][k]]
        i['body'].location = (0, 0, i['hipz']); i['body'].rotation_euler = (0, 0, 0); i['jaw'].rotation_euler = (0, 0, 0)
        for e, r in zip(i['tail'], i['tail_rest']): e.rotation_euler = r
    CAM.data.lens = 30; CAM.data.dof.use_dof = False; KEY2.data.energy = 0
    expr(1, 'neutral')

SHOTS = []
def shot(name, line, t0, t1):
    def deco(fn): SHOTS.append((name, line, t0, t1, fn)); return fn
    return deco
def T(line): return DURS[line] + .4
def cpos(rel):   # a point near the lion on the ledge
    return LEDGE_TOP + Vector(rel)
def pounce(i, f, phase):
    """cougar leap poses: 'crouch' (coiled, belly low, tail flat), 'launch' (hind legs extending), 'air' (forelegs reaching, back arched,
    jaws open), 'land' (forelegs absorbing)"""
    P = {'crouch': dict(legs={'fl': (30, -60, 30), 'fr': (30, -60, 30), 'bl': (-35, 70, -40), 'br': (-35, 70, -40)}, spine=(0, 4), spine_z=i['hipz'] - .2, neck=(10, 0), head=(-5, 0), jaw=4, tail=[0, -10, 0, 0, 0, -10, -10]),
         'launch': dict(legs={'fl': (-40, 10, 20), 'fr': (-30, 20, 20), 'bl': (30, -10, 15), 'br': (35, -15, 15)}, spine=(0, -14), spine_z=i['hipz'], neck=(-5, 0), head=(5, 0), jaw=12, tail=[-15, 0, 0]),
         'air': dict(legs={'fl': (-85, 25, 40), 'fr': (-75, 35, 45), 'bl': (55, -25, 30), 'br': (62, -30, 30)}, spine=(0, -4), spine_z=i['hipz'], neck=(6, 0), head=(14, 0), jaw=30, tail=[-25, 10, 10, 10]),
         'land': dict(legs={'fl': (-20, -30, 40), 'fr': (-10, -35, 40), 'bl': (-30, 60, -30), 'br': (-25, 55, -30)}, spine=(0, 10), spine_z=i['hipz'] - .12, neck=(5, 0), head=(-5, 0), jaw=10, tail=[10, 0])}[phase]
    kit.pose_key(i, f, **P)
def snarl(i, f, deg=26): key(i['jaw'], 'rotation_euler', f, (0, math.radians(deg), 0))

# =================================================================== SHOTS (A = mountain lion, B = wolf)
@shot('0a', 0, -XF, T(0))
def s0a(f0, f1):   # HOOK: the lion launches off the ledge straight at the lens: jaws open, forelegs reaching, sunset behind; low, push-in, snow bursts
    p0 = cpos((-.5, -.6, -.1)); p1 = cpos((-2.9, -3.3, -.6)); d = (p1 - p0); d.z = 0; d.normalize()
    move(COUG, f0, f1, p0, p1, z0=p0.z, z1=p1.z, interp='LINEAR')
    pounce(CI, f0, 'air'); pounce(CI, f1, 'air'); snarl(CI, f0, 30); snarl(CI, f1, 36)
    puff(PUFFS[0], f0 - 6, cpos((.8, .5, .05)), 1.1, 40, .5); clumps(f0 - 4, cpos((.5, .2, .1)), (-1.6, -1.4, 2.0), 1.4, 12)
    h0 = p0 + d * .78 + Vector((0, 0, .82)); h1 = p1 + d * .78 + Vector((0, 0, .82))
    sd_ = Vector((-d.y, d.x, 0)); c0 = h0 + d * 1.25 + sd_ * 1.05 + Vector((0, 0, -.7)); c1 = h1 + d * 1.0 + sd_ * .95 + Vector((0, 0, -.65))
    t0 = p0 + d * .55 + Vector((0, 0, .75)); t1 = p1 + d * .55 + Vector((0, 0, .75))
    camk(f0, t0 + d * 1.75 + sd_ * 1.05 + Vector((0, 0, -.6)), t0 + Vector((0, 0, .05)), 24, 'LINEAR'); camk(f1, t1 + d * 1.5 + sd_ * .95 + Vector((0, 0, -.55)), t1 + Vector((0, 0, .05)), 24, 'LINEAR')
    handheld(f0, f1, .025, .9); dof(2.8, CI['head']); KEY2.location = h0 + Vector((1.5, -2.5, .5)); KEY2.data.energy = 140
    flakes_follow(f0, f1); return CAM

@shot('1a', 1, -XF, 1.75)
def s1a(f0, f1):   # wide: Nora hikes up the snowy trail between ponderosas, low sun flaring behind her; crane down
    nwalk(f0, f1, (TRX(-2) , -2), (TRX(1.5), 1.5)); expr(f0, 'happy')
    camk(f0, (TRX(9) - 1.0, 9.0, 3.2), (TRX(0), 0, 1.0), 30); camk(f1, (TRX(8) - .8, 8.0, 2.2), (TRX(1), 1, 1.1), 30)
    handheld(f0, f1, .02); flakes_follow(f0, f1); return CAM
@shot('1b', 1, 1.75, T(1))
def s1b(f0, f1):   # over Nora's shoulder: the lion watching from the ledge (left), a wolf stepping onto the trail ahead (right)
    nstand(f0, (TRX(2), 2), 180); look(f0, 0); look(f0 + 20, 12); expr(f0, 'surprised')
    place(COUG, cpos((0, 0, -.02)), 240, z=LEDGE_TOP.z - .05); kit.gait(CI, f0, f1, 'stalk', 2, crouch=.6, speed=.0001, head_yaw=-10, tail_amp=14)
    move(WOLF, f0, f1, (TRX(17) + 3, 17), (TRX(16) + .5, 16)); kit.gait(WI, f0, f1, 'walk', 2, head_yaw=10)
    camk(f0, (TRX(6) - 1.4, 6.0, 2.7), (2.0, 13.5, 1.5), 30); camk(f1, (TRX(6.6) - 1.3, 6.6, 2.6), (2.0, 13.8, 1.5), 31)
    handheld(f0, f1, .02); dof(5.6, None, 11); flakes_follow(f0, f1); return CAM

@shot('2a', 2, -XF, 1.7)
def s2a(f0, f1):   # Nora's face close: eyes darting from the ledge to the wolf, breath steaming
    nstand(f0, (TRX(2), 2), 180); look(f0, 15); look(f0 + 14, -20); look(f0 + 30, 15); expr(f0, 'worried')
    arms(f0, (0, 12), (0, 12)); arms(f1, (-10, 20), (-10, 20))
    puff(PUFFS[1], f0 + 6, (TRX(2), 1.55, 1.42), .12, 20, .15)
    camk(f0, (TRX(4.9) + .6, 4.9, 1.55), (TRX(2), 2, 1.02), 30); camk(f1, (TRX(4.6) + .55, 4.6, 1.52), (TRX(2), 2, 1.04), 32)
    handheld(f0, f1, .006); dof(2.8, NP['head']); KEY2.location = (TRX(3) + 1.5, 3.5, 2.0); KEY2.data.energy = 60; flakes_follow(f0, f1); return CAM
@shot('2b', 2, 1.7, T(2))
def s2b(f0, f1):   # orbit between them: the lion's eyes on the ledge, the wolf's eyes on the trail (both still, both watching)
    place(COUG, cpos((0, 0, -.02)), 240, z=LEDGE_TOP.z - .05); kit.gait(CI, f0, f1, 'stalk', 2, crouch=.55, speed=.0001, head_yaw=-25, tail_amp=18)
    place(WOLF, (TRX(15) + .6, 15), 250); kit.gait(WI, f0, f1, 'walk', 2, speed=.0001, head_yaw=-5, head_pitch=-5)
    nstand(f0, (TRX(2), 2), 180)
    camk(f0, (TRX(9.5) - .3, 9.5, 1.3), cpos((-.1, -.2, .55)), 34); camk(f0 + 30, (TRX(9.5) - .2, 9.6, 1.3), cpos((-.1, -.2, .55)), 34); camk(f1, (TRX(10) - .4, 10.2, 1.2), (TRX(15) + .6, 15, .8), 40)
    handheld(f0, f1, .015); dof(4.0, None, 6); flakes_follow(f0, f1); return CAM

@shot('3a', 3, -XF, 1.8)
def s3a(f0, f1):   # A: the lion pads along the top of the boulders, full body side-on, tracking dolly (8 ft nose to tail)
    move(COUG, f0, f1, cpos((-.5, -.6, 0)), cpos((1.0, .8, 0)), z0=LEDGE_TOP.z - .05, z1=LEDGE_TOP.z - .05); kit.gait(CI, f0, f1, 'walk', 2, tail_amp=10)
    camk(f0, cpos((1.6, -3.0, .1)), cpos((-.2, -.3, .5)), 30); camk(f1, cpos((2.8, -1.8, .1)), cpos((.9, .7, .5)), 30)
    handheld(f0, f1, .015); dof(4.0, CI['body']); KEY2.location = cpos((1, -3, 2.5)); KEY2.data.energy = 300; flakes_follow(f0, f1); return CAM
@shot('3b', 3, 1.8, T(3))
def s3b(f0, f1):   # the long tail sweeping, black tip flicking against the sunset (a third of its length is tail)
    place(COUG, cpos((.5, .4, 0)), 45, z=LEDGE_TOP.z - .06); kit.gait(CI, f0, f1, 'walk', 2, speed=.0001, tail_amp=30, head_yaw=28)
    hd = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0)); sd2 = Vector((-hd.y, hd.x, 0)); hp = cpos((.5, .4, -.06)) + hd * .85 + Vector((0, 0, .78))
    sc.frame_set(f0); bpy.context.view_layer.update(); hp = CI['head'].matrix_world @ Vector((.1, 0, .0))
    camk(f0, hp + hd * 1.25 + sd2 * .75 + Vector((0, 0, .02)), hp + Vector((0, 0, -.03)), 40); camk(f1, hp + hd * 1.05 + sd2 * .6 + Vector((0, 0, .03)), hp + Vector((0, 0, -.02)), 42)
    snarl(CI, f0, 4); snarl(CI, f0 + 20, 4); snarl(CI, f1, 28)
    handheld(f0, f1, .006); dof(2.8, CI['head']); KEY2.location = hp + hd * 1.5 - sd2 * 1.2 + Vector((0, 0, .8)); KEY2.data.energy = 120; flakes_follow(f0, f1); return CAM

@shot('4a', 4, -XF, 1.7)
def s4a(f0, f1):   # stalking from cover: belly low, shoulders rolling, between snowy boulders; camera low at snow level
    move(COUG, f0, f1, (TRX(22) + 4.5, 22.5), (TRX(20) + 3.6, 20.2)); kit.gait(CI, f0, f1, 'stalk', 2, crouch=.8, tail_amp=6, head_pitch=-6)
    camk(f0, (TRX(18) + 2.4, 18.2, .25), (TRX(21) + 4, 21.4, .45), 45); camk(f1, (TRX(18) + 2.7, 18.6, .22), (TRX(20) + 3.6, 20.2, .4), 45)
    handheld(f0, f1, .006); dof(2.8, CI['head']); KEY2.location = (TRX(19) + 1, 19, 1.2); KEY2.data.energy = 260; flakes_follow(f0, f1); return CAM
@shot('4b', 4, 1.7, T(4))
def s4b(f0, f1):   # the leap: it springs off a boulder clean over the camera, silhouetted against the pink sky (whip up)
    p0 = (TRX(24) + 3.4, 24.2); p1 = (TRX(19) + 1.0, 19.0)
    move(COUG, f0, f0 + 4, p0, p0, yaw=235, z0=gz(*p0) + .6, z1=gz(*p0) + .6); pounce(CI, f0, 'crouch'); pounce(CI, f0 + 4, 'launch')
    move(COUG, f0 + 5, f0 + 30, p0, p1, yaw=235, z0=gz(*p0) + .6, z1=gz(*p1), arc=1.6); key(COUG, 'location', f1, Vector((p1[0] - .5, p1[1] - .4, gz(*p1)))); pounce(CI, f0 + 10, 'air'); pounce(CI, f0 + 26, 'air'); pounce(CI, f0 + 31, 'land'); pounce(CI, f1, 'crouch'); snarl(CI, f0 + 8, 28)
    puff(PUFFS[0], f0 + 4, (p0[0], p0[1], gz(*p0) + .5), .7, 30, .4)
    camk(f0, (TRX(20) - 1.6, 20.0, .45), (TRX(24) + 3.4, 24.2, 1.3), 22); camk(f0 + 17, (TRX(20) - 1.6, 20.0, .45), (TRX(21.8) + 2.2, 21.8, 2.3), 22)
    camk(f0 + 32, (TRX(20) - 1.6, 20.0, .45), (TRX(19) + 1.0, 19, .8), 24); camk(f1, (TRX(20) - 1.5, 20.1, .45), (TRX(19) + .6, 18.6, .7), 26)
    handheld(f0, f1, .02, .8); flakes_follow(f0, f1); return CAM

@shot('5a', 5, -XF, 1.9)
def s5a(f0, f1):   # the real place: the Crosier Mountain trail sign in the snow, slow push-in, flakes drifting (no victim on screen)
    camk(f0, SIGNP + Vector((-4.2, -1.0, 1.35)), SIGNP + Vector((0, 0, 1.2)), 40); camk(f1, SIGNP + Vector((-3.4, -.7, 1.35)), SIGNP + Vector((0, 0, 1.22)), 40)
    handheld(f0, f1, .004); dof(4.0, SIGNB); flakes_follow(f0, f1, (.2, .1, -.7)); return CAM
@shot('5b', 5, 1.9, T(5))
def s5b(f0, f1):   # lion tracks in the fresh snow beside the trail, the camera tracking along them toward the dark trees
    camk(f0, (TRX(0) + .7, -1.6, .55), (TRX(2) + 1.15, 2.0, .0), 32); camk(f1, (TRX(2) + .7, .4, .5), (TRX(5) + 1.15, 5.5, .1), 32)
    handheld(f0, f1, .006); dof(3.2, None, 2.2); flakes_follow(f0, f1, (.2, .1, -.7)); return CAM

@shot('6a', 6, -XF, 1.6)
def s6a(f0, f1):   # "Never run": the lion crouched on the trail, Nora freezes facing it (low, behind the lion's shoulder)
    place(COUG, (TRX(7.5) + .2, 7.5), 260); kit.gait(CI, f0, f1, 'stalk', 2, crouch=.7, speed=.0001, tail_amp=25, head_pitch=-4); snarl(CI, f0, 6); snarl(CI, f1, 24)
    nstand(f0, (TRX(3.2), 3.2), 180); look(f0, 0, -4); expr(f0, 'scared'); arms(f0, (0, 14), (0, 14)); arms(f1, (-10, 30), (-10, 30))
    camk(f0, (TRX(9.8) + 1.1, 9.9, 1.45), (TRX(5), 5.4, .9), 32); camk(f1, (TRX(9.5) + .9, 9.6, 1.4), (TRX(4.6), 4.9, 1.0), 34)
    handheld(f0, f1, .01); dof(4.0, NP['head']); KEY2.location = (TRX(4) - 1.5, 6, 2.0); KEY2.data.energy = 80; flakes_follow(f0, f1); return CAM
@shot('6b', 6, 1.6, T(6))
def s6b(f0, f1):   # Nora stands tall: arms and poles up high, yelling; the lion flinches back, ears flat (low angle on Nora)
    nstand(f0, (TRX(3.2), 3.2), 180); expr(f0, 'angry'); arms(f0, (-10, 30), (-10, 30)); arms(f0 + 8, (0, 112), (0, 112)); arms(f1, (8, 120), (8, 120))
    key(NP['head'], 'rotation_euler', f0, (0, 0, math.radians(-90))); kit.talk(NP, f0 + 4, f1, 7)
    place(COUG, (TRX(7.5) + .2, 7.5), 260, f=f0); move(COUG, f0 + 10, f1, (TRX(7.5) + .2, 7.5), (TRX(8.4) + .4, 8.4), yaw=260)
    kit.gait(CI, f0, f1, 'stalk', 2, crouch=.5, speed=.3, tail_amp=20, head_pitch=6); snarl(CI, f0, 26); snarl(CI, f1, 8)
    camk(f0, (TRX(5.4) + .5, 5.4, .55), (TRX(3.2), 3.2, 1.65), 20); camk(f1, (TRX(5.6) + .7, 5.6, .5), (TRX(3.2), 3.2, 1.75), 20)
    handheld(f0, f1, .015, .7); dof(3.5, NP['head']); KEY2.location = (TRX(5) - 1.5, 5.5, 2.0); KEY2.data.energy = 70; flakes_follow(f0, f1); return CAM

@shot('7a', 7, -XF, 2.1)
def s7a(f0, f1):   # B: a gray wolf trots down the trail toward camera through the golden light; tracking back
    move(WOLF, f0, f1, (TRX(30), 30), (TRX(25), 25)); kit.gait(WI, f0, f1, 'trot', 2, head_pitch=-4, tail_amp=6)
    camk(f0, (TRX(24.5) - .5, 23.2, .7), (TRX(29), 29, .75), 40); camk(f1, (TRX(21.5) - .5, 20.4, .7), (TRX(24.5), 24.6, .7), 40)
    handheld(f0, f1, .01); dof(3.5, WI['head']); KEY2.location = (TRX(27) + 2, 25, 1.5); KEY2.data.energy = 90; flakes_follow(f0, f1); return CAM
@shot('7b', 7, 2.1, T(7))
def s7b(f0, f1):   # the pack: four wolves lope across the open snow below the ridge, wide high crane (often in a pack)
    base = Vector((TRX(40) + 10, 40, 0)); hd = Vector((-1, -.35, 0)).normalized()
    for k, (r, i) in enumerate([(WOLF, WI)] + PACK):
        off = Vector(((k % 2) * 1.6 - .8, k * 1.9, 0)); p0 = base + off; p1 = p0 + hd * 9
        move(r, f0, f1, (p0.x, p0.y), (p1.x, p1.y)); kit.gait(i, f0, f1, 'trot', 2, phase0=k * .37, tail_amp=6)
    camk(f0, base + hd * 1.0 + Vector((-4.5, -9.5, 6.5)), base + hd * 1.5 + Vector((0, 2.8, .3)), 34); camk(f1, base + hd * 6.5 + Vector((-4.5, -9.5, 5.8)), base + hd * 7.5 + Vector((0, 2.8, .3)), 34)
    handheld(f0, f1, .02); flakes_follow(f0, f1); return CAM

@shot('8a', 8, -XF, 2.9)
def s8a(f0, f1):   # the wolf stops on the trail, sees Nora far off... and turns away into the pines (shy)
    p = (TRX(16) + .2, 16); place(WOLF, p, 260, f=f0); kit.gait(WI, f0, f0 + 24, 'walk', 2, speed=.0001, head_pitch=6)
    move(WOLF, f0 + 26, f1, p, (TRX(16) + 6, 19)); kit.gait(WI, f0 + 26, f1, 'trot', 2, tail_amp=4)
    nstand(f0, (TRX(3.5), 3.5), 180); look(f0, 0); expr(f0, 'surprised')
    camk(f0, (TRX(13) - 1.6, 12.6, 1.1), (TRX(16), 16, .7), 45); camk(f1, (TRX(13) - 1.0, 13.3, 1.2), (TRX(17) + 3, 17.5, .8), 45)
    handheld(f0, f1, .01); dof(4.0, WI['head']); flakes_follow(f0, f1); return CAM
@shot('8b', 8, 2.9, T(8))
def s8b(f0, f1):   # low tracking side shot: the whole pack lopes down the open trail, snowy peaks glowing behind (only two deaths in all of N. America)
    for k, (r, i) in enumerate([(WOLF, WI)] + PACK):
        y0 = 50 + k * 1.7; dx = (-.7, .6, -.2, .8)[k]; y1 = y0 - 8.5
        move(r, f0, f1, (TRX(y0) + dx, y0), (TRX(y1) + dx, y1)); kit.gait(i, f0, f1, 'trot', 2, phase0=k * .31, tail_amp=6)
    camk(f0, (TRX(50) + 6.5, 50.5, .9), (TRX(51) , 51.5, .9), 28); camk(f1, (TRX(42) + 6.5, 42.0, .9), (TRX(43), 43.0, .9), 28)
    handheld(f0, f1, .015); dof(5.6, WI['head']); flakes_follow(f0, f1); return CAM

@shot('9a', 9, -XF, 1.7)
def s9a(f0, f1):   # "Still, don't run": Nora backs away, facing a wolf on the trail, poles raised (OTS from behind the wolf)
    place(WOLF, (TRX(9) + .1, 9), 262); kit.gait(WI, f0, f1, 'walk', 2, speed=.0001, head_pitch=2, tail_amp=3)
    nwalk(f0, f1, (TRX(4.5), 4.5), (TRX(3.0), 3.0), .7, 18, back=True); expr(f0, 'worried')
    camk(f0, (TRX(10.6) + .7, 10.7, .95), (TRX(4.5), 4.5, 1.3), 38); camk(f1, (TRX(10.3) + .5, 10.4, .95), (TRX(3.2), 3.2, 1.35), 38)
    handheld(f0, f1, .01); dof(4.0, NP['head']); flakes_follow(f0, f1); return CAM
@shot('9b', 9, 1.7, T(9))
def s9b(f0, f1):   # front on Nora: arms wide to look big, stepping back slowly, eyes on the wolf
    nwalk(f0, f1, (TRX(3.0), 3.0), (TRX(2.0), 2.0), .6, 16, back=True); expr(f0, 'angry')
    for f in range(f0, f1 + 1, 6): arms(f, (0, 95 + 6 * math.sin(f * .3)), (0, 95 + 6 * math.sin(f * .3 + 1)))
    camk(f0, (TRX(5.2) + .4, 5.2, 1.0), (TRX(3), 3.0, 1.35), 30); camk(f1, (TRX(4.4) + .4, 4.4, 1.0), (TRX(2), 2.0, 1.35), 30)
    handheld(f0, f1, .01); dof(3.5, NP['head']); KEY2.location = (TRX(5) + 1.5, 5, 2); KEY2.data.energy = 60; flakes_follow(f0, f1); return CAM

@shot('10a', 10, -XF, 2.0)
def s10a(f0, f1):   # "B wins": the wolf lopes off into the trees; Nora exhales, relieved smile
    move(WOLF, f0, f1, (TRX(9) + 1, 9.5), (TRX(13) + 7, 14)); kit.gait(WI, f0, f1, 'trot', 2, tail_amp=4)
    nstand(f0, (TRX(2.0), 2.0), 180); expr(f0, 'worried'); expr(f0 + 20, 'happy'); arms(f0, (0, 60), (0, 60)); arms(f1, (0, 14), (0, 14))
    puff(PUFFS[1], f0 + 22, (TRX(2), 2.45, 1.42), .14, 22, .2)
    camk(f0, (-3.5, -1.0, 1.5), (.36, 3.6, 1.1), 30); camk(f1, (-3.3, -.8, 1.5), (.6, 3.8, 1.1), 30)
    handheld(f0, f1, .01); dof(4.0, NP['head']); flakes_follow(f0, f1); return CAM
@shot('10b', 10, 2.0, T(10))
def s10b(f0, f1):   # but the cat: back on its ledge in silhouette against the burning sky, tail curling, watching her go
    place(COUG, cpos((0, 0, -.02)), 215, z=LEDGE_TOP.z - .05); kit.gait(CI, f0, f1, 'walk', 2, speed=.0001, tail_amp=24, head_yaw=-12)
    nwalk(f0, f1, (TRX(4), 4), (TRX(6.5), 6.5), .9)
    camk(f0, cpos((-1.4, 3.4, -.7)), cpos((0, 0, .55)), 34); camk(f1, cpos((-1.8, 3.6, -.75)), cpos((0, 0, .6)), 34)
    handheld(f0, f1, .01); KEY2.location = cpos((2, -2, 1)); KEY2.data.energy = 60; flakes_follow(f0, f1); return CAM

@shot('11a', 11, -XF, 1.9)
def s11a(f0, f1):   # "never turn your back": Nora walks on up the trail; above and behind her, the lion rises from its crouch
    nwalk(f0, f1, (TRX(9), 9), (TRX(11.5), 11.5)); expr(f0, 'happy')
    place(COUG, cpos((.2, .1, 0)), 205, z=LEDGE_TOP.z - .05); kit.gait(CI, f0, f1, 'stalk', 2, crouch=.9, speed=.0001, tail_amp=8, head_pitch=-8)
    camk(f0, (TRX(5) - .9, 5.0, 1.6), (2.3, 11.6, 2.1), 36); camk(f1, (TRX(6) - .8, 6.2, 1.55), (2.6, 12, 2.3), 38)
    handheld(f0, f1, .01); dof(5.6, None, 7); flakes_follow(f0, f1); return CAM
@shot('11b', 11, 1.9, T(11))
def s11b(f0, f1):   # LOOP: coiled on the ledge, then launching: builds into the exact framing of frame 1
    p0 = cpos((.3, .0, -.15)); p1 = cpos((-2.4, -2.7, -.55)); d = (p1 - p0); d.z = 0; d.normalize(); h0 = p0 + d * .78 + Vector((0, 0, .82))
    place(COUG, cpos((.6, .3, -.05)), 225, z=LEDGE_TOP.z - .05, f=f0); key(COUG, 'location', f1 - 8, Vector((cpos((.6, .3, 0)).x, cpos((.6, .3, 0)).y, LEDGE_TOP.z - .05)))
    move(COUG, f1 - 7, f1, cpos((.6, .3, 0)), p0, yaw=225, z0=LEDGE_TOP.z - .05, z1=p0.z)
    pounce(CI, f0, 'crouch'); pounce(CI, f1 - 8, 'crouch'); pounce(CI, f1 - 3, 'launch'); pounce(CI, f1, 'air'); snarl(CI, f0, 10); snarl(CI, f1, 30)
    sd_ = Vector((-d.y, d.x, 0)); c0 = h0 + d * 1.25 + sd_ * 1.05 + Vector((0, 0, -.7))
    t0 = p0 + d * .55 + Vector((0, 0, .75))
    camk(f0, t0 + d * 3.0 + sd_ * 1.4 + Vector((0, 0, -.3)), t0 + Vector((0, 0, -.25)), 28); camk(f1, t0 + d * 1.75 + sd_ * 1.05 + Vector((0, 0, -.6)), t0 + Vector((0, 0, .05)), 24)
    handheld(f0, f1, .02, .8); dof(2.8, CI['head']); KEY2.location = h0 + Vector((1.5, -2.5, .5)); KEY2.data.energy = 140; flakes_follow(f0, f1); return CAM

# =================================================================== render
if PREVIEW == 'all':   # middle frame of every shot (previs contact sheet)
    PV = []
    for (name, line, t0, t1, fn) in SHOTS:
        f0 = max(1, fr(t0)); f1 = min(NF(line), fr(t1) - 1 if t1 < DURS[line] + .35 else NF(line)); PV.append((line, (f0 + f1) // 2 if os.environ.get('PVF') != 'first' else f0))
else: PV = [tuple(int(v) for v in p.split(':')) for p in PREVIEW.split(',')] if PREVIEW else []
for (name, line, t0, t1, fn) in SHOTS:
    if (ONLY and line not in ONLY) or (SHOTSEL and name not in SHOTSEL.split(',')): continue
    f0 = max(1, fr(t0)); f1 = min(NF(line), fr(t1) - 1 if t1 < DURS[line] + .35 else NF(line))
    if PREVIEW:
        fps_ = [fp for (l_, fp) in PV if l_ == line and f0 <= fp <= f1]
        if not fps_: continue
    if f1 < f0: continue
    T_ = time.time(); reset_state(); c = fn(f0, f1); sc.camera = c
    used = {o for o in ACTORS if o.animation_data and o.animation_data.action} | {o for o in ACTORS if (o.location - FAR).length > 1}
    for o in ACTORS:
        h = o not in used
        for ch in [o] + list(o.children_recursive): ch.hide_render = h
    if PREVIEW:
        os.makedirs(f'{ROOT}/preview', exist_ok=True)
        for fp in fps_:
            t_ = time.time(); sc.frame_set(fp); sc.render.filepath = f'{ROOT}/preview/s{line}_{name}_{fp:04d}.png'
            bpy.ops.render.render(write_still=True); print('preview', name, fp, round(time.time() - t_, 1), flush=True)
        continue
    os.makedirs(f'{ROOT}/s{line}', exist_ok=True)
    sc.frame_start, sc.frame_end = f0, f1; sc.frame_step = int(os.environ.get('STEP', 2)); sc.render.filepath = f'{ROOT}/s{line}/f_'
    sc.render.use_overwrite = os.environ.get('OVERWRITE', '0') == '1'
    bpy.ops.render.render(animation=True)
    import shutil
    last = None
    for f in range(f0, f1 + 1):   # hold each rendered frame (on twos/threes)
        p = f'{ROOT}/s{line}/f_{f:04d}.png'
        if (f - f0) % sc.frame_step == 0 and os.path.exists(p): last = p
        elif last: shutil.copy(last, p)
    print('rendered', name, f0, f1, round(time.time() - T_, 1), flush=True)
