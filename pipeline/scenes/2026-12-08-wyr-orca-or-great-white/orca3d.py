"""WYR Short: swim next to a great white or an orca? FULLY ANIMATED 3D (moving cameras + swimming animals, motion blur, DOF).
python3 orca3d.py [line ...]          -> /home/claude/b3d/orca/s<line>/f_####.png  (all lines if none given)
PREVIEW="line:frame,line:frame" python3 orca3d.py   -> stills in /home/claude/b3d/orca/preview/
Frames follow compose.py's numbering: frame f <-> scene time t = (f-1)/24 - 0.35 (XF);  NF = ceil((dur + 0.75) * 24).
One open-ocean set (late-afternoon sun from above: warm shafts through teal water, navy depths, drifting marine snow, a sardine
school, a kelp reef slope), Leo free-diving, great whites (kit.great_white, 5 m) and orcas (procedural, 8 m male, real markings),
all swimming with lattice body waves (sharks side-to-side, orcas up-and-down: orcas' tail flukes are horizontal)."""
import sys, math, os, json, random, time
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector, Euler
ROOT = '/home/claude/b3d/orca'
CFG = json.load(open('/home/claude/hypotheticool-videos/pipeline/topics/2026-12-08-wyr-orca-or-great-white.json')); DURS = CFG['durs']
FPS = 24; XF = .35
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 12))
ONLY = [int(a) for a in sys.argv[1:] if a.isdigit()]
SHOTSEL = os.environ.get('SHOTS')   # e.g. "3a,3b"
PREVIEW = os.environ.get('PREVIEW')
sc = kit.reset(res=(RX, RY), samples=SAMPLES)
sc.cycles.adaptive_threshold = .06; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 8; sc.cycles.transmission_bounces = 2
sc.render.use_motion_blur = os.environ.get('MB', '1') == '1'; sc.render.motion_blur_shutter = .5
sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
sc.view_settings.look = 'AgX - Medium High Contrast'
random.seed(7)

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
def keyprop(obj, prop, f, val):
    obj[prop] = val; obj.keyframe_insert(f'["{prop}"]', frame=f)
def clear_anim(o):
    if o and o.animation_data and o.animation_data.action: o.animation_data.action = None
def M(nm, col, rough=.5, metal=0.0, coat=0.0): return kit.mat_principled(nm, col, rough, metal, coat)

# ------------------------------------------------------------------ environment
SUN_DIR = Vector((.25, .35, 1)).normalized()
def sea_world():
    w = bpy.data.worlds.new('sea'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.55; mr.inputs['From Max'].default_value = .45
    L.new(sep.outputs['Z'], mr.inputs[0]); cr = N.new('ShaderNodeValToRGB'); L.new(mr.outputs[0], cr.inputs[0])
    cr.color_ramp.elements[0].color = (.003, .02, .045, 1); cr.color_ramp.elements[1].color = (.09, .4, .5, 1)
    e = cr.color_ramp.elements.new(.55); e.color = (.03, .21, .29, 1)
    L.new(cr.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0; L.new(bg.outputs[0], o.inputs['Surface'])
sea_world()
sun = kit.sun_lamp(tuple(SUN_DIR), 4.2, (1, .9, .72)); sun.data.angle = math.radians(3)
def area(nm, loc, aim, energy, color=(1, 1, 1), size=4.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
under = area('underfill', (0, 0, -40), (0, 0, -5), 9000, (.25, .55, .7), 60)   # soft blue bounce from below (keeps bellies readable)

# water haze: per-material depth fog (added after all materials exist, see add_fog) - far cheaper than a volume

# the surface seen from below: bright rippling skin (animated noise), Snell's window glow toward the sun
bpy.ops.mesh.primitive_plane_add(size=2400, location=(0, 0, 0)); SURF = bpy.context.object; SURF.name = 'surface'
sm = bpy.data.materials.new('surfmat'); nt, N, L = kit.nodes(sm); o_ = N.new('ShaderNodeOutputMaterial')
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs['Vector'])
drv = mp.inputs['Location'].driver_add('default_value', 0).driver; drv.expression = 'frame*0.03'
nz = N.new('ShaderNodeTexVoronoi'); nz.feature = 'F1'; nz.inputs['Scale'].default_value = 2.2; L.new(mp.outputs[0], nz.inputs['Vector'])
ed = N.new('ShaderNodeTexVoronoi'); ed.feature = 'DISTANCE_TO_EDGE'; ed.inputs['Scale'].default_value = 2.2; L.new(mp.outputs[0], ed.inputs['Vector'])
cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .0; cr.color_ramp.elements[0].color = (.22, .52, .58, 1); cr.color_ramp.elements[1].position = .06; cr.color_ramp.elements[1].color = (.07, .3, .38, 1)
L.new(ed.outputs['Distance'], cr.inputs[0])
em = N.new('ShaderNodeEmission'); L.new(cr.outputs[0], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
L.new(em.outputs[0], o_.inputs['Surface']); SURF.data.materials.append(sm)
SURF.visible_shadow = False
bpy.ops.mesh.primitive_uv_sphere_add(radius=14, location=(0, 0, .5)); SNELL = bpy.context.object; SNELL.scale = (1, 1, .02); SNELL.name = 'snell'
snm = kit.mat_emit('snell', (1, .93, .75), 3.0); SNELL.data.materials.append(snm); SNELL.visible_shadow = False

# fake god rays: long soft additive blades hanging from the surface, swaying (cheap, reads like light shafts)
def ray_mat():
    m = bpy.data.materials.new('raymat'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], sep.inputs[0])
    gz = N.new('ShaderNodeMapRange'); gz.inputs['From Min'].default_value = 0; gz.inputs['From Max'].default_value = 1; gz.inputs['To Min'].default_value = 0; gz.inputs['To Max'].default_value = 1
    L.new(sep.outputs['Y'], gz.inputs[0])
    gx = N.new('ShaderNodeMath'); gx.operation = 'SUBTRACT'; gx.inputs[1].default_value = .5; L.new(sep.outputs['X'], gx.inputs[0])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(gx.outputs[0], ab.inputs[0])
    fx = N.new('ShaderNodeMapRange'); fx.inputs['From Min'].default_value = .5; fx.inputs['From Max'].default_value = 0; L.new(ab.outputs[0], fx.inputs[0])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(fx.outputs[0], mul.inputs[0]); L.new(gz.outputs[0], mul.inputs[1])
    tp = N.new('ShaderNodeMapRange'); tp.inputs['From Min'].default_value = 1.0; tp.inputs['From Max'].default_value = .8; L.new(sep.outputs['Y'], tp.inputs[0])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(mul.outputs[0], m2.inputs[0]); L.new(tp.outputs[0], m2.inputs[1])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0; L.new(m2.outputs[0], pw.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1, .9, .68, 1); em.inputs['Strength'].default_value = 1.0
    tr = N.new('ShaderNodeBsdfTransparent'); add = N.new('ShaderNodeAddShader'); sc_ = N.new('ShaderNodeMath'); sc_.operation = 'MULTIPLY'; sc_.inputs[1].default_value = .3
    L.new(pw.outputs[0], sc_.inputs[0]); L.new(sc_.outputs[0], em.inputs['Strength']); L.new(em.outputs[0], add.inputs[0]); L.new(tr.outputs[0], add.inputs[1])
    L.new(add.outputs[0], o.inputs['Surface']); return m
RM = ray_mat(); RAYS = []
for k in range(45):
    x, y = random.uniform(-35, 35), random.uniform(-35, 35); w = random.uniform(1.5, 5.0); ln = random.uniform(10, 30)
    bpy.ops.mesh.primitive_plane_add(size=1); r = bpy.context.object; r.name = f'ray{k}'
    r.data.transform(__import__('mathutils').Matrix.Translation((0, -.5, 0)))   # top edge at local y=0, hangs to y=-1
    r.scale = (w, ln, 1); r.rotation_euler = (math.radians(90 + random.uniform(10, 18)), 0, math.radians(random.uniform(0, 180))); r.location = (x, y, random.uniform(-.5, -3.5))
    r.data.materials.append(RM); r.visible_shadow = False; r.visible_diffuse = False; r.visible_glossy = False
    fc = r.driver_add('rotation_euler', 1).driver; fc.expression = f'{math.radians(3)}*sin(frame*{random.uniform(.03, .07):.3f}+{random.uniform(0, 6):.2f})'
    RAYS.append(r)

# kelp reef slope (east side): sand + rocks + swaying kelp
bpy.ops.mesh.primitive_plane_add(size=1); floor = bpy.context.object; floor.name = 'seafloor'
floor.scale = (2000, 2000, 1); floor.location = (0, 0, -26)
sub = floor.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 7; sub.render_levels = 7
tx = bpy.data.textures.new('dunes', 'CLOUDS'); tx.noise_scale = 6
dp = floor.modifiers.new('d', 'DISPLACE'); dp.texture = tx; dp.strength = 2.5
floor.data.materials.append(kit.mat_pbr('sand'))
rockm = kit.mat_pbr('rock')
for k in range(40):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(.8, 3.0), subdivisions=3, location=(random.uniform(8, 60), random.uniform(-40, 40), -25.5))
    rk = bpy.context.object; rk.scale = (1, random.uniform(.6, 1.3), random.uniform(.4, .8)); rk.data.materials.append(rockm)
    t2 = rk.modifiers.new('d', 'DISPLACE'); t2.texture = tx; t2.strength = .6
kelpm = kit.mat_principled('kelp', (.32, .3, .06), .55); kelpm.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .3
KELP = []
import bmesh as _bmk
for k in range(90):
    x, y = random.uniform(9, 60), random.uniform(-40, 40); h = random.uniform(9, 20)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.09, depth=h, location=(x, y, -26 + h / 2)); kp = bpy.context.object
    bm_ = _bmk.new(); bm_.from_mesh(kp.data); _bmk.ops.subdivide_edges(bm_, edges=[e for e in bm_.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .1], cuts=24); bm_.to_mesh(kp.data); bm_.free()
    kp.data.materials.append(kelpm); kp.scale = (1, 3.0, 1)
    wv_ = kp.modifiers.new('wave', 'WAVE'); wv_.use_normal = False; wv_.use_x = True; wv_.use_y = False; wv_.height = .5; wv_.width = 3.5; wv_.speed = .04; wv_.start_position_x = random.uniform(-5, 5)
    sw = kp.modifiers.new('sway', 'SIMPLE_DEFORM'); sw.deform_method = 'BEND'; sw.deform_axis = 'Y'
    sw.angle = 0; d_ = sw.driver_add('angle').driver; d_.expression = f'{math.radians(30)}*sin(frame*0.04+{random.uniform(0, 6):.2f})'
    KELP.append(kp)

# marine snow: a cloud of tiny specks drifting (one object, keyed per shot around the camera)
def speck_cloud(n=700, span=(14, 14, 14), r=.012, name='snow', col=(.9, 1, 1), stren=.6):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for k in range(n):
        c = Vector((random.uniform(-1, 1) * span[0] / 2, random.uniform(-1, 1) * span[1] / 2, random.uniform(-1, 1) * span[2] / 2))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r * random.uniform(.5, 1.6), matrix=__import__('mathutils').Matrix.Translation(c))
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new(name, me)); ob.data.materials.append(kit.mat_emit(name + 'm', col, stren))
    ob.visible_shadow = False; return ob
SNOW = speck_cloud()

# ------------------------------------------------------------------ swimming body waves (lattice + drivers)
def lattice_wave(root, length, span_w, span_h, axis, amp, freq, waves=.9, name='lat'):
    """root points along +X; adds a lattice over all child meshes; points sway on `axis` (1 = Y sideways, 2 = Z up-down)
    with a traveling wave tail->head amplitude profile. root['amp'] (0..1) scales it (keyable), root['ph'] shifts phase."""
    ld = bpy.data.lattices.new(name); ld.points_u = 8; ld.points_v = 2; ld.points_w = 2
    ld.interpolation_type_u = 'KEY_BSPLINE'
    lat = kit.link(bpy.data.objects.new(name, ld)); lat.parent = root; lat.scale = (length * 1.35, span_w, span_h); lat.location = (-length * .02, 0, 0)
    root['amp'] = 1.0; root['ph'] = 0.0
    span = span_w if axis == 1 else span_h
    for i, p in enumerate(ld.points):
        u = i % 8; xn = u / 7.0
        a = amp * (.12 + .88 * (1 - xn) ** 2) / span
        base = p.co_deform[axis]
        fc = ld.driver_add(f'points[{i}].co_deform', axis); d = fc.driver; d.type = 'SCRIPTED'
        v = d.variables.new(); v.name = 'A'; v.targets[0].id = root; v.targets[0].data_path = '["amp"]'
        v2 = d.variables.new(); v2.name = 'P'; v2.targets[0].id = root; v2.targets[0].data_path = '["ph"]'
        d.expression = f'{base:.4f}+A*{a:.5f}*sin(frame*{freq:.4f}+P+{2 * math.pi * waves * xn:.4f})'
    for o in [root] + list(root.children_recursive):
        if o.type == 'MESH':
            m = o.modifiers.new('swim', 'LATTICE'); m.object = lat
    return lat

# ------------------------------------------------------------------ orca (Orcinus orca), procedural, real markings
def orca(length=8.0, name='orca', gape_deg=0.0, dorsal_lean=0.0, male=True):
    """black body, white eye patch above/behind the eye, white chin + belly patch narrowing between the flippers, white flank lobe
    sweeping up behind the dorsal fin, grey saddle patch behind the dorsal, tall straight triangular dorsal (adult male up to ~1.8 m),
    big rounded paddle flippers, horizontal flukes (white undersides), blunt rounded head, conical teeth. Points +X; returns (root, info).
    dorsal_lean (deg) bends the dorsal over sideways (collapsed fins like South Africa's Port (left) and Starboard (right))."""
    Lm = length; root = kit.link(bpy.data.objects.new(name, None))
    blk = kit.mat_principled(f'{name}_blk', (.012, .012, .014), .32, coat=.35)
    wht = kit.mat_principled(f'{name}_wht', (.86, .87, .86), .35, coat=.3)
    gry = kit.mat_principled(f'{name}_gry', (.32, .33, .35), .4, coat=.3)
    gum = kit.mat_principled(f'{name}_gum', (.6, .25, .28), .4, coat=.3); cav = kit.mat_principled(f'{name}_cav', (.1, .02, .03), .7)
    tooth = kit.mat_principled(f'{name}_tooth', (.93, .9, .82), .3, coat=.5)
    K = [(0.0, .03, .008), (.06, .04, .014), (.16, .062, .04), (.3, .092, .074), (.44, .108, .092), (.56, .11, .095),
         (.68, .104, .09), (.78, .092, .082), (.87, .074, .07), (.93, .056, .055), (.97, .038, .04), (1.0, .012, .016)]
    def prof(t):
        for (t0, h0, w0), (t1, h1, w1) in zip(K, K[1:]):
            if t <= t1: u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); return h0 + (h1 - h0) * u, w0 + (w1 - w0) * u
        return K[-1][1], K[-1][2]
    xs_ = lambda t: (t - .5) * Lm
    zc_ = lambda t: -Lm * .01 * max(0, (t - .8) / .2) ** 1.5
    TH, A = .86, .5
    tsb = [i / 50 * TH for i in range(51)]
    body = kit._loft(f'{name}_body', tsb, [xs_(t) for t in tsb], [prof(t)[0] * Lm for t in tsb], [prof(t)[0] * Lm for t in tsb],
                     [prof(t)[1] * Lm for t in tsb], [zc_(t) for t in tsb], 0, 2 * math.pi, 48)
    body.data.materials.append(blk); body.parent = root
    tsu = [TH + i / 24 * (1 - TH) for i in range(25)]
    up = kit._loft(f'{name}_head', tsu, [xs_(t) for t in tsu], [prof(t)[0] * Lm for t in tsu], [prof(t)[0] * Lm for t in tsu],
                   [prof(t)[1] * Lm for t in tsu], [zc_(t) for t in tsu], -A, math.pi + A, 40)
    up.data.materials.append(blk); up.parent = root
    s1 = up.modifiers.new('sol', 'SOLIDIFY'); s1.thickness = Lm * .004; s1.material_offset = 1; up.data.materials.append(gum)
    hx, hz = xs_(TH), zc_(TH) - prof(TH)[0] * Lm * .45
    jaw = kit.link(bpy.data.objects.new(f'{name}_jaw', None), root); jaw.location = (hx, 0, hz)
    tsl = [TH + i / 24 * (.995 - TH) for i in range(25)]
    lo = kit._loft(f'{name}_lower', tsl, [xs_(t) - hx for t in tsl], [prof(t)[0] * Lm * .98 for t in tsl], [prof(t)[0] * Lm * .98 for t in tsl],
                   [prof(t)[1] * Lm * .97 for t in tsl], [zc_(t) - hz for t in tsl], math.pi + A - .06, 2 * math.pi - A + .06, 24)
    lo.data.materials.append(wht); lo.parent = jaw
    s2 = lo.modifiers.new('sol', 'SOLIDIFY'); s2.thickness = Lm * .004; s2.material_offset = 1; lo.data.materials.append(gum)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16); cv = bpy.context.object; cv.parent = root
    cv.location = (xs_(.9), 0, zc_(.9) - prof(.9)[0] * Lm * .2); cv.scale = (Lm * .05, prof(.9)[1] * Lm * .85, prof(.9)[0] * Lm * .55); cv.data.materials.append(cav)
    jaw.rotation_euler = (0, math.radians(gape_deg), 0)
    rim = lambda t, th, k=1.0: (xs_(t), prof(t)[1] * Lm * k * math.cos(th), zc_(t) + prof(t)[0] * Lm * k * math.sin(th))
    def cone(loc, size, down, par):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=size * .32, depth=size, location=loc); t_ = bpy.context.object
        t_.rotation_euler = (math.pi if down else 0, 0, 0); t_.parent = par; t_.data.materials.append(tooth); return t_
    for i in range(11):
        t = TH + .015 + (.985 - TH - .015) * i / 10
        for th in (-A, math.pi + A):
            x, y, z = rim(t, th, .95); cone((x, y, z - Lm * .006), Lm * .013, True, root)
            x, y, z = rim(t, th - (.06 if th < 0 else -.06), .93); cone((x - hx, y, z - hz + Lm * .006), Lm * .012, False, jaw)
    # markings (shrinkwrapped patches, applied before the swim lattice)
    def patch(nm, loc, scale, rot, mat, target):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=loc); p = bpy.context.object; p.name = f'{name}_{nm}'
        p.scale = scale; p.rotation_euler = rot; bpy.context.view_layer.update()
        p.data.transform(p.matrix_basis); p.matrix_basis.identity()
        sw = p.modifiers.new('sw', 'SHRINKWRAP'); sw.target = target; sw.wrap_method = 'NEAREST_SURFACEPOINT'; sw.offset = Lm * .0012
        bpy.context.view_layer.objects.active = p; bpy.ops.object.modifier_apply(modifier='sw')
        p.parent = root; p.data.materials.append(mat); kit.smooth(p, 1); return p
    for side in (-1, 1):
        t = .905; h_, w_ = prof(t)
        patch(f'eyepatch{side}', (xs_(.87), side * prof(.87)[1] * Lm * .9, zc_(.87) + prof(.87)[0] * Lm * .32), (Lm * .07, Lm * .03, Lm * .03), (0, math.radians(-12), 0), wht, body if t < TH else up)
        patch(f'flank{side}', (xs_(.3), side * prof(.3)[1] * Lm * .8, zc_(.3) - prof(.3)[0] * Lm * .25), (Lm * .14, Lm * .03, Lm * .05), (0, math.radians(20), 0), wht, body)
        # eye: small, dark, just below-front of the patch
        bpy.ops.mesh.primitive_uv_sphere_add(radius=Lm * .005); e = bpy.context.object; e.parent = root
        e.location = (xs_(.885), side * prof(.885)[1] * Lm * .97, zc_(.885) + prof(.885)[0] * Lm * .08); e.data.materials.append(kit.mat_principled(f'{name}_eye', (.02, .01, .01), .05, coat=1))
    patch('belly', (xs_(.7), 0, zc_(.7) - prof(.7)[0] * Lm * .85), (Lm * .17, prof(.7)[1] * Lm * .4, Lm * .03), (0, 0, 0), wht, body)
    patch('chin', (xs_(.93), 0, zc_(.93) - prof(.93)[0] * Lm * .8), (Lm * .055, prof(.93)[1] * Lm * .75, Lm * .02), (0, 0, 0), wht, lo)
    patch('saddle', (xs_(.42), 0, prof(.42)[0] * Lm * .95), (Lm * .07, prof(.42)[1] * Lm * .7, Lm * .02), (0, 0, 0), gry, body)
    # dorsal fin (tall, straight triangle on males)
    dh = Lm * (.2 if male else .11)
    d1 = kit._fin(f'{name}_dorsal', [(Lm * .07, 0), (-Lm * .012, dh * .7), (-Lm * .02, dh), (-Lm * .045, dh * .92), (-Lm * .05, dh * .4), (-Lm * .07, 0)], Lm * .014, None, blk, sub=2)
    dp_ = kit.link(bpy.data.objects.new(f'{name}_dpiv', None), root); dp_.location = (xs_(.52), 0, prof(.52)[0] * Lm * .92); d1.parent = dp_
    if dorsal_lean:
        bd = d1.modifiers.new('bend', 'SIMPLE_DEFORM'); bd.deform_method = 'BEND'; bd.deform_axis = 'X'; bd.angle = math.radians(dorsal_lean)
    # flippers: big rounded paddles
    for side in (-1, 1):
        piv = kit.link(bpy.data.objects.new(f'{name}_pec{side}', None), root)
        piv.location = (xs_(.72), side * prof(.72)[1] * Lm * .75, zc_(.72) - prof(.72)[0] * Lm * .55)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20); f = bpy.context.object; f.parent = piv
        f.scale = (Lm * .055, Lm * .085, Lm * .008); f.location = (-Lm * .02, side * Lm * .075, 0); f.data.materials.append(blk); kit.smooth(f, 1)
        piv.rotation_euler = (side * math.radians(-35), math.radians(10), side * math.radians(-30))
        # flukes: horizontal, swept lobes, white underside
        for mat_, dz in ((blk, Lm * .0025), (wht, -Lm * .0025)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20); fk = bpy.context.object; fk.parent = root
            fk.scale = (Lm * .05, Lm * .1, Lm * .006); fk.location = (xs_(0) - Lm * .03, side * Lm * .085, dz); fk.rotation_euler = (0, 0, side * math.radians(-30))
            fk.data.materials.append(mat_); kit.smooth(fk, 1)
    for o in (body, up, lo): kit.smooth(o, 1)
    bpy.context.view_layer.update()
    return root, {'jaw': jaw}

# ------------------------------------------------------------------ cast
GW = []
for k in range(3):
    r, inf = kit.great_white(5.0, gape_deg=0, name=f'gws{k}', seed=5 + k)
    lattice_wave(r, 5.0, 2.6, 2.6, 1, .32, .42 + .05 * k, .85, f'gwlat{k}'); GW.append((r, inf))
ORC = []
for k, (lean, male) in enumerate(((0, True), (-70, True), (65, True))):
    r, inf = orca(8.0 if k == 0 else 7.0, name=f'orca{k}', dorsal_lean=lean, male=male)
    lattice_wave(r, 8.0 if k == 0 else 7.0, 3.6, 4.4, 2, .3, .26 + .03 * k, .7, f'orlat{k}'); ORC.append((r, inf))
# Leo, free-diving (swim trunks + mask strap feel via his shirt): treads water
LEO, LP = kit.character('leo', loc=(0, 0, 0), height=1.75)
# sardine school: small silver fish, one object, wiggle + travel
def fish_school(n=90, name='school'):
    import bmesh
    from mathutils import Matrix
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for k in range(n):
        c = Vector((random.gauss(0, 1.6), random.gauss(0, 1.1), random.gauss(0, .8)))
        m = Matrix.Translation(c) @ Matrix.Rotation(random.uniform(-.2, .2), 4, 'Z') @ Matrix.Diagonal((.11, .025, .035, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1, matrix=m)
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new(name, me))
    ob.data.materials.append(kit.mat_principled('sardine', (.75, .8, .85), .2, metal=.6))
    wv = ob.modifiers.new('wig', 'WAVE'); wv.use_normal = False; wv.use_x = False; wv.use_y = True; wv.height = .03; wv.width = .2; wv.speed = .4; wv.narrowness = 1
    return ob
SCHOOL = fish_school()
# bubbles (Leo's breath / impact bursts)
def bubbles(n=40, name='bub'):
    import bmesh
    from mathutils import Matrix
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for k in range(n):
        c = Vector((random.gauss(0, .25), random.gauss(0, .25), random.uniform(0, 3)))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=random.uniform(.015, .07), matrix=Matrix.Translation(c))
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new(name, me))
    m = bpy.data.materials.new(name + 'm'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeBsdfGlass')
    g.inputs['IOR'].default_value = .75; g.inputs['Color'].default_value = (1, 1, 1, 1); L.new(g.outputs[0], o.inputs[0]); ob.data.materials.append(m); return ob
BUB = bubbles(); BUB2 = bubbles(160, 'bub2'); BUB2.scale = (5, 5, 1.2)
# a small boat hull at the surface (Leo's exit)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16); HULL = bpy.context.object; HULL.name = 'hull'; HULL.scale = (3.2, 1.2, .55)
HULL.data.materials.append(M('hullpaint', (.75, .18, .12), .5)); kit.smooth(HULL, 1)
bpy.ops.mesh.primitive_cylinder_add(radius=.03, depth=1.4); LAD = bpy.context.object; LAD.parent = HULL; LAD.location = (.0, -.95, -1.0); LAD.scale = (1 / 3.2, 1 / 1.2, 1 / .55)
LAD.data.materials.append(M('steel', (.7, .7, .72), .25, 1.0))


def add_fog(k=.075, skip=('ray', 'snow', 'bub', 'snell')):
    """every surface fades with camera distance into the water color (deeper = darker navy, near the surface = teal)"""
    for m in bpy.data.materials:
        if not m.use_nodes or any(m.name.startswith(sk) for sk in skip): continue
        N, L = m.node_tree.nodes, m.node_tree.links
        outs = [n for n in N if n.type == 'OUTPUT_MATERIAL']
        if not outs or not outs[0].inputs['Surface'].links: continue
        out = outs[0]; src = out.inputs['Surface'].links[0].from_socket
        cd = N.new('ShaderNodeCameraData'); ex = N.new('ShaderNodeMath'); ex.operation = 'MULTIPLY'; ex.inputs[1].default_value = -k
        L.new(cd.outputs['View Distance'], ex.inputs[0]); e2 = N.new('ShaderNodeMath'); e2.operation = 'EXPONENT'; L.new(ex.outputs[0], e2.inputs[0])
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(e2.outputs[0], inv.inputs[1])
        gm = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(gm.outputs['Position'], sp.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -26; mr.inputs['From Max'].default_value = -1; L.new(sp.outputs['Z'], mr.inputs[0])
        cr = N.new('ShaderNodeValToRGB'); L.new(mr.outputs[0], cr.inputs[0])
        cr.color_ramp.elements[0].color = (.004, .03, .06, 1); cr.color_ramp.elements[1].color = (.03, .22, .3, 1)
        em = N.new('ShaderNodeEmission'); L.new(cr.outputs[0], em.inputs['Color'])
        mx = N.new('ShaderNodeMixShader'); L.new(inv.outputs[0], mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs['Surface'])

add_fog()
for _m in bpy.data.materials:   # no subsurface (render time)
    if _m.node_tree:
        for _n in _m.node_tree.nodes:
            if _n.type == 'BSDF_PRINCIPLED': _n.inputs['Subsurface Weight'].default_value = 0.0
REEF = [o for o in bpy.data.objects if o.name.startswith('seafloor') or o.name.startswith('Ico') or o in KELP]
REEF_SHOTS = {'7a', '7b'}
ACTORS = [r for r, _ in GW] + [r for r, _ in ORC] + [LEO, SCHOOL, BUB, BUB2, HULL, SNOW]
FAR = Vector((0, 0, -900))

# ------------------------------------------------------------------ helpers for shots
def path(o, pts, yaw_from_motion=True, roll=0.0, pitch_bias=0.0, interp='BEZIER'):
    """pts: [(frame, (x,y,z))...]; keys location and (if yaw_from_motion) heading toward the direction of travel"""
    o.rotation_mode = 'XYZ'
    for k, (f, p) in enumerate(pts):
        key(o, 'location', f, Vector(p), interp)
        if yaw_from_motion and len(pts) > 1:
            a = Vector(pts[max(0, k - 1)][1]); b = Vector(pts[min(len(pts) - 1, k + 1)][1]); d = b - a
            if d.length < 1e-6: continue
            yaw = math.atan2(d.y, d.x); pitch = -math.atan2(d.z, math.hypot(d.x, d.y)) + math.radians(pitch_bias)
            key(o, 'rotation_euler', f, (math.radians(roll), pitch, yaw), interp)
def place(o, loc, yaw=0.0, pitch=0.0, roll=0.0, f=None):
    o.rotation_mode = 'XYZ'; o.location = loc; o.rotation_euler = (math.radians(roll), math.radians(pitch), math.radians(yaw))
    if f: o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
CAM, CT = kit.camera((0, -10, -3), (0, 0, -3), lens=30)
CAM.data.clip_start = .05; CAM.data.clip_end = 400
def camk(f, loc, look, lens=None, shake=0.0):
    key(CAM, 'location', f, Vector(loc)); key(CT, 'location', f, Vector(look))
    if lens: key(CAM.data, 'lens', f, lens)
def handheld(f0, f1, amp=.04, rate=.35):
    """small organic drift on the look target (keys every 3 frames on top of the base move)"""
    if not (CT.animation_data and CT.animation_data.action): return
    for fc in all_fc(CT.animation_data.action):
        ax = fc.array_index
        for f in range(f0, f1 + 1, 3):
            v = fc.evaluate(f); fc.keyframe_points.insert(f, v + amp * math.sin(f * rate + ax * 2.1) + amp * .5 * math.sin(f * rate * 2.3 + ax))
def dof(fstop, target=None, dist=None):
    CAM.data.dof.use_dof = fstop is not None
    if fstop:
        CAM.data.dof.aperture_fstop = fstop
        if target is not None: CAM.data.dof.focus_object = target
        else: CAM.data.dof.focus_object = None; CAM.data.dof.focus_distance = dist or 5
def snow_follow(f0, f1, drift=(0.3, 0.2, .15)):
    sc.frame_set(f0); bpy.context.view_layer.update(); c0 = CAM.matrix_world.translation.copy()
    sc.frame_set(f1); bpy.context.view_layer.update(); c1 = CAM.matrix_world.translation.copy()
    key(SNOW, 'location', f0, c0 + Vector((0, 0, 0)), 'LINEAR'); key(SNOW, 'location', f1, c1 + Vector(drift) * ((f1 - f0) / 24), 'LINEAR')
def expr(f, e): kit.set_expr(LP, f, e)
def tread(f0, f1, speed=1.0):
    """Leo treads water: arms scull, legs flutter, body bobs a little"""
    for f in range(f0, f1 + 1, 2):
        s = math.sin((f - f0) * .35 * speed); c_ = math.cos((f - f0) * .7 * speed)
        key(LP['arm_l'], 'rotation_euler', f, (math.radians(10 * s), math.radians(-60 - 25 * s), math.radians(20 * s)))
        key(LP['arm_r'], 'rotation_euler', f, (math.radians(-10 * s), math.radians(60 + 25 * s), math.radians(-20 * s)))
        key(LP['leg_l'], 'rotation_euler', f, (math.radians(25 * c_), 0, 0)); key(LP['leg_r'], 'rotation_euler', f, (math.radians(-25 * c_), 0, 0))
def bubble_puff(f0, at, up=2.5, obj=None, dur=40, scale=1.0):
    obj = obj or BUB
    key(obj, 'location', f0 - 1, FAR, 'CONSTANT'); key(obj, 'location', f0, Vector(at), 'LINEAR'); key(obj, 'location', f0 + dur, Vector(at) + Vector((0, 0, up)), 'LINEAR')
    key(obj, 'scale', f0, (scale * .4, scale * .4, scale * .3)); key(obj, 'scale', f0 + dur, (scale, scale, scale))
def gape(inf, f, deg): key(inf['jaw'], 'rotation_euler', f, (0, math.radians(deg), 0))

def reset_state():
    for o in ACTORS + [CAM, CT, CAM.data, LP['arm_l'], LP['arm_r'], LP['leg_l'], LP['leg_r'], LP['head']] + [i['jaw'] for _, i in GW + ORC]:
        clear_anim(o)
    for o in ACTORS: o.location = FAR; o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1) if o not in (BUB2,) else (5, 5, 1.2)
    LEO.scale = (1.75, 1.75, 1.75)
    for r, i in GW + ORC:
        r['amp'] = 1.0; r['ph'] = random.uniform(0, 6); i['jaw'].rotation_euler = (0, 0, 0)
    for p in ('arm_l', 'arm_r', 'leg_l', 'leg_r'): LP[p].rotation_euler = (0, 0, 0)
    CAM.data.lens = 30; CAM.data.dof.use_dof = False
    expr(1, 'neutral')

def lunge(o, f0, f1, head0, head1, Lm, mid=None):
    """move an animal so its snout goes head0 -> head1 (it faces the direction of travel)"""
    h0, h1 = Vector(head0), Vector(head1); d = (h1 - h0).normalized(); off = d * Lm * .5
    pts = [(f0, h0 - off), (f1, h1 - off)]
    if mid: pts.insert(1, (mid[0], Vector(mid[1]) - off))
    path(o, [(f, tuple(p)) for f, p in pts])

SHOTS = []
def shot(name, line, t0, t1):
    def deco(fn): SHOTS.append((name, line, t0, t1, fn)); return fn
    return deco
def T(line): return DURS[line] + .4    # end of a line's frames in scene time

# =================================================================== SHOTS
G0, G0i = GW[0]; G1, G1i = GW[1]; G2, G2i = GW[2]; O0, O0i = ORC[0]; O1, O1i = ORC[1]; O2, O2i = ORC[2]

@shot('0a', 0, -XF, T(0))
def s0a(f0, f1):   # HOOK: an orca lunges up, jaws wide, into a great white's flank; extreme close, push-in, bubbles
    path(G0, [(f0, (-.8, 0, -6.0)), (f1, (.4, .15, -5.8))], roll=-8); G0['amp'] = 1.8; gape(G0i, f0, 8); gape(G0i, f0 + 12, 28)
    lunge(O0, f0, f1, (-.35, .28, -7.95), (.35, .2, -6.6), 8.0); gape(O0i, f0, 26); gape(O0i, f1, 34); O0['amp'] = 1.4
    bubble_puff(f0, (.4, .2, -6.6), 2.4, BUB2, 44, .45); bubble_puff(f0, (-.2, .1, -6.2), 2.0, BUB, 30, 1.2)
    camk(f0, (.7, -4.0, -7.0), (.1, 0, -6.55), 22); camk(f1, (.6, -3.3, -6.85), (.2, 0, -6.45), 23)
    handheld(f0, f1, .06, .9); dof(5.0, None, 3.6); snow_follow(f0, f1)
    return CAM
@shot('1a', 1, -XF, 1.7)
def s1a(f0, f1):   # from below: Leo treading water at the bright surface, a great white cruising beneath him
    place(LEO, (0, 0, -1.6), yaw=0); tread(f0, f1); expr(f0, 'neutral')
    path(G1, [(f0, (-6, 1.2, -4.3)), (f1, (.5, .4, -3.9))]); bubble_puff(f0, (0, 0, -.8), 1.0, BUB, 40, .4)
    camk(f0, (1.4, -2.6, -6.8), (-.3, .3, -2.6), 20); camk(f1, (1.0, -2.2, -6.3), (-.2, .4, -2.6), 20)
    handheld(f0, f1, .05); snow_follow(f0, f1); return CAM
@shot('1b', 1, 1.7, T(1))
def s1b(f0, f1):   # same moment, other side: an orca's tall dorsal glides past beneath Leo
    place(LEO, (0, 0, -1.6), yaw=0); tread(f0, f1)
    path(O0, [(f0, (9, .8, -5.0)), (f1, (2.0, .5, -4.6))])
    camk(f0, (-1.4, -2.8, -7.4), (.4, .3, -2.8), 20); camk(f1, (-1.0, -2.3, -6.8), (.5, .3, -2.9), 20)
    handheld(f0, f1, .05); snow_follow(f0, f1); return CAM
@shot('2a', 2, -XF, 1.75)
def s2a(f0, f1):   # Leo's face close-up, he looks down, worried; bubbles escape
    place(LEO, (0, 0, -2.0), yaw=0); tread(f0, f1, .7); expr(f0, 'worried'); bubble_puff(f0 + 4, (0, -.25, -.55), 1.4, BUB, 30, .35)
    key(LP['head'], 'rotation_euler', f0, (0, math.radians(0), math.radians(-90))); key(LP['head'], 'rotation_euler', f0 + 20, (0, math.radians(14), math.radians(-90)))
    path(G1, [(f0, (-8, 6, -9)), (f1, (-3, 5, -8.5))]); path(O0, [(f0, (8, 7, -10)), (f1, (3, 7.5, -10.5))])
    camk(f0, (.25, -1.25, -.75), (0, 0, -.62), 40); camk(f1, (.18, -1.0, -.72), (0, 0, -.62), 42)
    handheld(f0, f1, .015, .5); dof(2.2, None, 1.15); snow_follow(f0, f1); return CAM
@shot('2b', 2, 1.75, T(2))
def s2b(f0, f1):   # wide from the deep: Leo tiny against the bright surface, the great white and the orca circling below
    place(LEO, (0, 0, -1.8), yaw=0); tread(f0, f1)
    pts = lambda r, z, a0, a1: [(f0 + int((f1 - f0) * k / 6), (r * math.cos(a0 + (a1 - a0) * k / 6), r * math.sin(a0 + (a1 - a0) * k / 6), z)) for k in range(7)]
    path(G1, pts(3.6, -4.6, -.6, .9)); path(O0, pts(5.0, -6.6, math.pi - .3, math.pi + .6))
    camk(f0, (1.0, -5.5, -7.8), (0, 0, -3.4), 18); camk(f1, (2.2, -5.0, -7.6), (0, 0, -3.6), 18)
    handheld(f0, f1, .05); snow_follow(f0, f1); return CAM
@shot('3a', 3, -XF, 2.0)
def s3a(f0, f1):   # A: the great white cruising straight toward camera (tracking back)
    path(G0, [(f0, (8, 0, -8)), (f1, (1.5, -.2, -7.6))]); SCHOOL.location = (5, 4, -6.5)
    path(SCHOOL, [(f0, (6, 5, -6.0)), (f1, (2, 7, -5.6))])
    camk(f0, (-2.2, -2.6, -7.6), (5.5, 0, -7.9), 28); camk(f1, (-3.6, -2.9, -7.5), (1.6, 0, -7.6), 28)
    handheld(f0, f1, .04); snow_follow(f0, f1); return CAM
@shot('3b', 3, 2.0, T(3))
def s3b(f0, f1):   # close on the head: jaws opening, rows of teeth, slow orbit
    path(G0, [(f0, (0, 0, -7.5)), (f1, (.9, .1, -7.45))]); gape(G0i, f0, 2); gape(G0i, f0 + 20, 30); gape(G0i, f1, 22)
    camk(f0, (3.6, -1.4, -7.9), (1.6, 0, -7.75), 32); camk(f1, (3.9, .3, -7.8), (2.3, .1, -7.7), 34)
    handheld(f0, f1, .02); dof(2.8, None, 2.2); snow_follow(f0, f1); return CAM
@shot('4a', 4, -XF, 2.3)
def s4a(f0, f1):   # low angle: the shark's silhouette sliding over camera against the sun-bright surface
    path(G0, [(f0, (-6, 1, -4.5)), (f1, (3.5, -.5, -4.2))]); path(SCHOOL, [(f0, (-2, 3, -3.0)), (f1, (1, 5, -2.6))])
    camk(f0, (-.5, -2.5, -11.5), (-.8, 0, -3), 18); camk(f1, (.6, -2.2, -11), (1.6, 0, -3), 18)
    handheld(f0, f1, .04); snow_follow(f0, f1); return CAM
@shot('4b', 4, 2.3, T(4))
def s4b(f0, f1):   # tracking alongside: the black eye and five gill slits
    path(G0, [(f0, (-2.0, 0, -7)), (f1, (1.2, 0, -7))])
    sc.frame_set(f0)
    camk(f0, (-6.0, -2.4, -5.0), (-.6, 0, -6.9), 26); camk(f1, (-2.6, -2.2, -5.1), (2.4, 0, -6.9), 26)
    handheld(f0, f1, .03); dof(4.0, None, 6.0); snow_follow(f0, f1); return CAM
@shot('5a', 5, -XF, 2.0)
def s5a(f0, f1):   # the shark circles Leo; he turns to keep facing it (eye contact)
    place(LEO, (0, 0, -3.0), yaw=0); tread(f0, f1, .6); expr(f0, 'scared')
    n = 6; a0, a1 = -2.2, -0.6
    path(G0, [(f0 + int((f1 - f0) * k / n), (4.2 * math.cos(a0 + (a1 - a0) * k / n), 4.2 * math.sin(a0 + (a1 - a0) * k / n), -3.6)) for k in range(n + 1)])
    # Leo yaws to face the shark (his face looks -Y at yaw 0)
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n; key(LEO, 'rotation_euler', f0 + int((f1 - f0) * k / n), (0, 0, a + math.pi / 2))
    camk(f0, (-3.2, -6.5, -2.2), (0, 0, -3.2), 22); camk(f1, (-5.5, -4.6, -2.0), (.3, 0, -3.3), 22)
    handheld(f0, f1, .04); snow_follow(f0, f1); return CAM
@shot('5b', 5, 2.0, T(5))
def s5b(f0, f1):   # Leo backs up slowly toward the boat's ladder, still facing the shark
    path(LEO, [(f0, (0, 0, -2.4)), (f1, (0, .9, -1.6))], yaw_from_motion=False); key(LEO, 'rotation_euler', f0, (math.radians(-10), 0, 0)); tread(f0, f1, .5); expr(f0, 'worried')
    place(HULL, (0, 2.0, -.15), yaw=0)
    path(G0, [(f0, (-3.5, -4.5, -4.2)), (f1, (-6.5, -2.0, -5.0))])
    camk(f0, (2.4, -4.4, -3.2), (0, .6, -2.0), 24); camk(f1, (2.0, -3.6, -2.8), (0, 1.0, -1.7), 24)
    handheld(f0, f1, .03); dof(4.0, LEO); snow_follow(f0, f1); return CAM
@shot('6a', 6, -XF, 1.8)
def s6a(f0, f1):   # B: the orca, 8 m, glides past Leo (true scale), camera pans with it
    place(LEO, (0, -1.5, -3.0), yaw=0); tread(f0, f1); expr(f0, 'surprised')
    path(O0, [(f0, (-9, 1.8, -4.2)), (f1, (2.0, 1.5, -3.9))])
    camk(f0, (-3.0, -11, -3.4), (-3, 1, -3.8), 20); camk(f1, (-1.0, -11, -3.3), (0, 1, -3.7), 20)
    handheld(f0, f1, .04); snow_follow(f0, f1); return CAM
@shot('6b', 6, 1.8, T(6))
def s6b(f0, f1):   # from below and behind: the tall dorsal fin against the sun shafts, flukes beating up and down
    path(O0, [(f0, (-2, 0, -3.5)), (f1, (3.5, .2, -3.2))])
    camk(f0, (-6, -2.5, -7.5), (-1, 0, -3), 22); camk(f1, (-4.5, -2.0, -7.2), (2.5, 0, -2.8), 22)
    handheld(f0, f1, .04); snow_follow(f0, f1); return CAM
@shot('7a', 7, -XF, 2.4)
def s7a(f0, f1):   # South Africa: two orcas with collapsed dorsal fins chase a great white over the kelp reef
    path(G2, [(f0, (14, -6, -13)), (f1, (25, 4, -12.5))]); path(O1, [(f0, (8, -11, -14)), (f1, (21, -1.5, -13.2))]); path(O2, [(f0, (6, -7, -11.5)), (f1, (19, 1.8, -11.6))])
    camk(f0, (10, -17, -9.5), (14, -4, -12.8), 24); camk(f1, (17, -14, -9.8), (21.5, 2, -12.6), 24)
    handheld(f0, f1, .05); snow_follow(f0, f1); return CAM
@shot('7b', 7, 2.4, T(7))
def s7b(f0, f1):   # the orca rams; the shark rolls belly-up and goes limp, bubbles burst (no gore)
    fi = f0 + 14
    path(G2, [(f0, (0, 0, -15)), (fi, (.8, .1, -15)), (f1, (1.3, .3, -15.4))], yaw_from_motion=False)
    key(G2, 'rotation_euler', f0, (0, 0, 0)); key(G2, 'rotation_euler', fi, (math.radians(25), 0, math.radians(6))); key(G2, 'rotation_euler', f1, (math.radians(175), math.radians(6), math.radians(14)))
    keyprop(G2, 'amp', f0, 1.6); keyprop(G2, 'amp', fi + 12, 0.05)
    lunge(O1, f0, f1, (-.6, -3.2, -16.6), (2.2, 2.8, -14.0), 7.0, mid=(fi, (.6, -.7, -15.3)))
    path(O2, [(f0, (-8, 5.5, -13.5)), (f1, (-4.5, 5.0, -14.0))])
    bubble_puff(fi, (.7, -.4, -15.0), 2.4, BUB2, 36, .6)
    camk(f0, (1.6, -7.5, -14.0), (.4, 0, -15.0), 24); camk(f1, (2.2, -6.6, -14.2), (1.0, .2, -15.1), 24)
    handheld(f0, fi, .03); handheld(fi, min(f1, fi + 10), .12, 1.6); dof(5.0, None, 7.4); snow_follow(f0, f1); return CAM
@shot('8a', 8, -XF, 2.1)
def s8a(f0, f1):   # California: great whites bolt past the camera, away from something behind them
    path(G0, [(f0, (-12, -1, -8)), (f1, (6, 2.0, -8.5))]); path(G1, [(f0, (-15, 3, -10)), (f1, (3, 6, -10.2))]); path(G2, [(f0, (-17, -4, -6.5)), (f1, (0, -2, -7.0))])
    for g, _ in GW[:3]: g['amp'] = 1.6
    camk(f0, (2, -7, -8.0), (-6, 0, -8.2), 24); camk(f1, (2, -7, -8.0), (4, 1, -8.4), 24)
    handheld(f0, f1, .05); snow_follow(f0, f1); return CAM
@shot('8b', 8, 2.1, 4.1)
def s8b(f0, f1):   # the reason: an orca pod emerges from the blue haze
    path(O0, [(f0, (-26, 2, -9)), (f1, (-15, 1, -8.4))]); path(O1, [(f0, (-30, -3, -11)), (f1, (-19, -3, -10.4))]); path(O2, [(f0, (-31, 6, -7)), (f1, (-20, 5.5, -7.2))])
    camk(f0, (-2, -5, -8.5), (-20, 1, -8.8), 30); camk(f1, (-3.5, -5, -8.5), (-17, 1, -8.6), 30)
    handheld(f0, f1, .04); snow_follow(f0, f1); return CAM
@shot('8c', 8, 4.1, T(8))
def s8c(f0, f1):   # orcas cruise through; the water around them is empty of sharks ("all season")
    path(O0, [(f0, (-6, 0, -8.5)), (f1, (1, -.4, -8.3))]); path(O1, [(f0, (-9, -3.5, -10.5)), (f1, (-2, -3.6, -10.2))]); path(O2, [(f0, (-10, 3.5, -7)), (f1, (-3, 3.2, -7.1))])
    path(SCHOOL, [(f0, (3, 6, -7)), (f1, (6, 9, -6.5))])
    camk(f0, (3, -12, -6.5), (-3, 0, -8.5), 20); camk(f1, (5, -11, -6.0), (0, 0, -8.5), 20)
    handheld(f0, f1, .04); snow_follow(f0, f1); return CAM
@shot('9a', 9, -XF, 2.2)
def s9a(f0, f1):   # an orca glides past Leo slowly; close on its eye and white eye patch
    place(LEO, (-.6, -3.4, -3.0), yaw=-20); tread(f0, f1, .6); expr(f0, 'surprised')
    path(O0, [(f0, (6.5, 0, -3.1)), (f1, (2.6, 0, -3.0))]); O0['amp'] = .5
    camk(f0, (1.6, -3.6, -2.7), (3.0, 0, -2.85), 30); camk(f1, (.8, -3.6, -2.7), (-.2, 0, -2.8), 30)
    handheld(f0, f1, .02); dof(3.5, None, 3.7); snow_follow(f0, f1); return CAM
@shot('9b', 9, 2.2, T(9))
def s9b(f0, f1):   # Leo and the orca side by side, the orca ignoring him and gliding on
    place(LEO, (0, -1.6, -3.0), yaw=-10); tread(f0, f1, .6); expr(f0, 'happy')
    path(O0, [(f0, (3, 1.2, -3.6)), (f1, (-4, 1.6, -3.4))]); O0['amp'] = .6
    camk(f0, (1.5, -9.0, -2.6), (0, 0, -3.2), 22); camk(f1, (-.5, -8.6, -2.6), (-1, 0, -3.2), 22)
    handheld(f0, f1, .04); snow_follow(f0, f1); return CAM
@shot('10a', 10, -XF, 2.0)
def s10a(f0, f1):   # B wins: Leo grins and waves, the orca's flukes sweep away overhead against the bright surface
    place(LEO, (0, 0, -4.2), yaw=0); tread(f0, f1); expr(f0, 'happy'); clear_anim(LP['arm_r'])
    key(LP['arm_r'], 'rotation_euler', f0 + 4, (0, math.radians(60), 0)); key(LP['arm_r'], 'rotation_euler', f0 + 12, (0, math.radians(150), 0))
    key(LP['arm_r'], 'rotation_euler', f0 + 20, (math.radians(20), math.radians(140), 0)); key(LP['arm_r'], 'rotation_euler', f0 + 28, (math.radians(-20), math.radians(150), 0))
    path(O0, [(f0, (7, 8, -1.6)), (f1, (-4, 9, -1.3))])
    camk(f0, (.5, -2.8, -4.9), (0, 0, -3.3), 24); camk(f1, (.8, -2.5, -5.0), (-.3, .6, -3.1), 24)
    handheld(f0, f1, .03); snow_follow(f0, f1); return CAM
@shot('10b', 10, 2.0, T(10))
def s10b(f0, f1):   # the great white turns and fades into the dark blue
    path(G0, [(f0, (0, 0, -8)), (f0 + 20, (2, 2.5, -8.5)), (f1, (1, 9, -10))])
    camk(f0, (-3.5, -6, -7), (0, 0, -8), 26); camk(f1, (-3.0, -5.5, -7.2), (1, 4, -9), 26)
    handheld(f0, f1, .03); snow_follow(f0, f1); return CAM
@shot('11a', 11, -XF, 1.7)
def s11a(f0, f1):   # an orca rockets up out of the deep toward a great white's belly
    path(G0, [(f0, (-4, 0, -6.2)), (f1, (0, .2, -6.0))])
    path(O0, [(f0, (2, -1, -22)), (f1, (.4, -.6, -10.0))])
    camk(f0, (4.5, -6, -14), (1, 0, -12), 22); camk(f1, (4.0, -5.5, -11), (.5, 0, -8.2), 22)
    handheld(f0, f1, .06, .8); snow_follow(f0, f1); return CAM
@shot('11b', 11, 1.7, T(11))
def s11b(f0, f1):   # LOOP: builds into the exact framing of frame 1
    path(G0, [(f0, (-1.6, 0, -6.05)), (f1, (-.8, 0, -6.0))], roll=-8); G0['amp'] = 1.2
    lunge(O0, f0, f1, (-1.7, .42, -10.6), (-.35, .28, -7.95), 8.0); gape(O0i, f0, 10); gape(O0i, f1, 26)
    camk(f0, (.9, -5.0, -7.3), (0, 0, -6.8), 22); camk(f1, (.7, -4.0, -7.0), (.1, 0, -6.55), 22)
    handheld(f0, f1, .05, .8); dof(5.0, None, 4.2); snow_follow(f0, f1); return CAM
# =================================================================== render
PV = [tuple(int(v) for v in p.split(':')) for p in PREVIEW.split(',')] if PREVIEW else []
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
    reef = name in REEF_SHOTS
    for o in REEF: o.hide_render = not reef
    if PREVIEW:
        os.makedirs(f'{ROOT}/preview', exist_ok=True)
        for fp in fps_:
            t_ = time.time(); sc.frame_set(fp); sc.render.filepath = f'{ROOT}/preview/s{line}_{fp:04d}.png'
            bpy.ops.render.render(write_still=True); print('preview', line, fp, round(time.time() - t_, 1), flush=True)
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
