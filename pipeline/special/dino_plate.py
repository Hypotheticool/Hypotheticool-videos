"""What if the dinosaur asteroid hit Earth today? One Cycles still per plate (animated in 2D by dino_anim.py).
python3 dino_plate.py <plate> [res_scale] -> dino/plates/<plate>.png (+ <plate>.txt with projected 2D points, 0..1)
The impactor: ~10 km lumpy rock, very dark (a carbonaceous chondrite, UBC/Science Advances 2026), shape unknown -> illustration.
plates: entry (the rock, wrapped in re-entry plasma, plunging over the Gulf of Mexico, real Earth maps; the hook),
  earth (whole Earth, Yucatan facing the camera, real maps), rock (macro of the rock in sunlight, stars),
  everest (the 10 km rock beside a Himalaya-scale massif, same scale), impact (the fireball dome rising over the sea at dusk),
  crater (aerial: the fresh crater, molten floor, central peak, rim), wave (a ~1.5 km tsunami wall over a coast with towers),
  fire (forest at night under a burning sky), winter (dim, frozen land under a dusty brown sky),
  dart (DART-style probe approaching a small asteroid; illustration)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
PLATE = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/dino/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 32)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 4
R = math.radians; PTS = {}
YUC = (21.3, -89.5)   # Chicxulub crater center (Yucatan, Mexico)

def M(nm, col, rough=.5, metal=0.0, coat=0.0): return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)
def box(nm, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = nm; o.scale = [s / 2 for s in size]
    o.rotation_euler = rot; o.data.materials.append(mat); return o
def area(nm, loc, aim, energy, color=(1, 1, 1), size=4.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def cam(loc, look, lens, fstop=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop: c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    c.data.clip_end = 5000; return c
def proj(c, p):
    bpy.context.view_layer.update(); v = world_to_camera_view(sc, c, Vector(p)); return round(v.x, 4), round(1 - v.y, 4)
def flat_world(col, strength=1.0):
    w = bpy.data.worlds.new('flat'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (*col, 1)
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])
def grad_world(top, bottom, strength=1.0, lo=.45, hi=.75):
    w = bpy.data.worlds.new('grad'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    L.new(sep.outputs['Z'], mr.inputs[0]); mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac'])
    mx.inputs[1].default_value = (*bottom, 1); mx.inputs[2].default_value = (*top, 1); L.new(mx.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])

def mat_rock(nm='cchondrite', glow=0.0):
    """carbonaceous chondrite: very dark charcoal grey (low albedo), matte, with fine pits and lighter specks"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 12
    L.new(tc.outputs['Object'], nz.inputs[0]); cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (.018, .017, .016, 1); cr.color_ramp.elements[1].color = (.075, .068, .06, 1)
    L.new(nz.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .92
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 22; L.new(tc.outputs['Object'], vo.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 80; L.new(tc.outputs['Object'], n2.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; L.new(vo.outputs['Distance'], ad.inputs[0]); L.new(n2.outputs['Fac'], ad.inputs[1])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .7; L.new(ad.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if glow > 0:   # heated leading face
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .3
        b.inputs['Emission Color'].default_value = (1, .38, .08, 1); ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = glow
        L.new(lw.outputs['Facing'], ms.inputs[0]); L.new(ms.outputs[0], b.inputs['Emission Strength'])
    L.new(b.outputs[0], o.inputs[0]); return m

def asteroid(loc, size, seed=4, glow=0.0, name='impactor'):
    """lumpy elongated rock, longest side ~= size; craters + boulders via voronoi/cloud displacement"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=.5, location=(0, 0, 0)); o = bpy.context.object; o.name = name
    o.scale = (1.0, .78, .7); bpy.ops.object.transform_apply(scale=True)
    t1 = bpy.data.textures.new('ast1', 'CLOUDS'); t1.noise_scale = .45; t1.noise_depth = 2
    d = o.modifiers.new('d1', 'DISPLACE'); d.texture = t1; d.strength = .22; bpy.ops.object.modifier_apply(modifier='d1')
    t2 = bpy.data.textures.new('ast2', 'VORONOI'); t2.noise_scale = .16
    d = o.modifiers.new('d2', 'DISPLACE'); d.texture = t2; d.strength = .05; d.mid_level = .7; bpy.ops.object.modifier_apply(modifier='d2')
    t3 = bpy.data.textures.new('ast3', 'CLOUDS'); t3.noise_scale = .05
    d = o.modifiers.new('d3', 'DISPLACE'); d.texture = t3; d.strength = .02; bpy.ops.object.modifier_apply(modifier='d3')
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(mat_rock(glow=glow)); o.scale = (size, size, size); o.location = loc
    o.rotation_euler = (R(20), R(-30), R(seed * 17)); return o

def earth_at(R_, loc, face_lon, sun, clouds=True):
    er, spin = kit.earth(R_, sun, tilt_deg=0, clouds=clouds, atmo=True, face_lon=face_lon); er.location = loc
    bpy.context.view_layer.update(); return er, spin
def geo(lat, lon, R_, loc, face_lon, h=0.0): return Vector(loc) + kit.latlon(lat, lon, R_, face_lon, h)

def towers(x0, y0, n, seed=1, hmax=.45, scale=1.0):
    """a coastal skyline: boxes with lit window bands (for scale beside the wave)"""
    r = random.Random(seed); gl = bpy.data.materials.new('win'); nt, N, L = kit.nodes(gl); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 60
    L.new(tc.outputs['Generated'], wv.inputs['Vector']); b.inputs['Base Color'].default_value = (.04, .05, .06, 1); b.inputs['Roughness'].default_value = .2
    b.inputs['Emission Color'].default_value = (1, .75, .45, 1); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .7; mr.inputs['To Max'].default_value = 1.5
    L.new(wv.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs[0], b.inputs['Emission Strength']); L.new(b.outputs[0], o.inputs[0])
    for i in range(n):
        h = (r.uniform(.08, 1) ** 2) * hmax * scale; w = r.uniform(.03, .07) * scale
        box(f'tw{i}', (x0 + i * .075 * scale + r.uniform(-.02, .02), y0 + r.uniform(-.05, .05), h / 2), (w, w, h), gl)

# ============================================================== plates
if PLATE == 'entry':
    sun = Vector((.8, -.35, .45)).normalized(); kit.world(strength=.35); kit.sun_lamp(sun, 4.0)
    RE = 6.0; eloc = (0, 4.5, -6.6); er, spin = earth_at(RE, eloc, YUC[1] + 4, sun)
    p = geo(YUC[0] - 2, YUC[1], RE, eloc, YUC[1] + 4)
    RL = Vector((.05, -.45, .5)); rock = asteroid(tuple(RL), .3, glow=1.5)
    hold = kit.link(bpy.data.objects.new('trail', None)); hold.location = RL
    hold.rotation_euler = Vector((-.75, .35, .55)).normalized().to_track_quat('Z', 'Y').to_euler()   # trail streams up-left behind the rock
    kit.fireball(hold, length=2.6, radius=.21, strength=7)
    li = bpy.data.lights.new('plasma', 'POINT'); li.energy = 40; li.color = (1, .45, .12); kit.link(bpy.data.objects.new('pl', li)).location = tuple(RL + Vector((.1, -.25, -.05)))
    PTS['rock'] = tuple(rock.location); PTS['yuc'] = tuple(p)
    c = cam((-.6, -2.7, .9), (.25, 1.0, .05), 28)
elif PLATE == 'earth':
    sun = Vector((.55, -.75, .3)).normalized(); kit.world(strength=.4); kit.sun_lamp(sun, 4.0)
    RE = 2.0; er, spin = earth_at(RE, (0, 0, 0), YUC[1], sun)
    PTS['yuc'] = tuple(geo(*YUC, RE, (0, 0, 0), YUC[1])); PTS['center'] = (0, 0, 0); PTS['top'] = (0, 0, RE); PTS['right'] = (RE, 0, 0)
    c = cam((0, -11.5, 2.2), (0, 0, .3), 50)
elif PLATE == 'rock':
    sun = Vector((1, -.2, .25)).normalized(); kit.world(strength=.5); kit.sun_lamp(sun, 5.0)
    rock = asteroid((0, 0, 0), 2.2, seed=4); kit.sun_lamp(sun, 9.0)
    area('fill', (-3, -2, -1), (0, 0, 0), 60, (.4, .55, 1), 3)
    er, spin = earth_at(1.4, (-6, 40, -8), YUC[1], Vector((1, -.6, .3)).normalized())
    PTS['rock'] = (0, 0, 0)
    c = cam((-1.2, -3.6, .9), (0, 0, 0), 45, 5.6)
elif PLATE == 'everest':
    kit.sky(sun_elevation=12, sun_rotation=240, strength=.15, sun_lamp_energy=4.0)   # units: km
    ter = kit.terrain(size=60, height=14, scale=3.5, kind='snow', seed=7, res=8); ter.location = (0, 18, -4)
    ter2 = kit.terrain(size=140, height=5, scale=6, kind='rock', seed=3, res=7); ter2.location = (0, 60, -3)
    rock = asteroid((-7, 6, 9.5), 10.0, seed=6)   # ~10 km impactor, same scale as the mountains
    PTS['rock'] = (-7, 6, 9.5); PTS['peak'] = (4, 18, 8.8)
    c = cam((-2, -32, 6), (-1, 10, 6), 32)
elif PLATE == 'impact':
    kit.sky(sun_elevation=3, sun_rotation=250, strength=.08, sun_lamp_energy=2.0)
    oc = kit.ocean(size=200, wave_scale=1.5, wind=14, resolution=10); oc.scale = (1200, 1200, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=96, ring_count=48, location=(0, 700, -10)); d = bpy.context.object; d.scale = (120, 120, 100)
    m = bpy.data.materials.new('fireball'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nz.inputs['Detail'].default_value = 10; L.new(tc.outputs['Object'], nz.inputs[0])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (1, .2, .02, 1); cr.color_ramp.elements[1].color = (1, .85, .5, 1); L.new(nz.outputs['Fac'], cr.inputs['Fac'])
    L.new(cr.outputs[0], e.inputs['Color']); e.inputs['Strength'].default_value = 3.5; L.new(e.outputs[0], o.inputs[0]); d.data.materials.append(m)
    li = bpy.data.lights.new('glow', 'POINT'); li.energy = 5e8; li.color = (1, .55, .2); li.shadow_soft_size = 300; li.energy = 3e7; li.shadow_soft_size = 60; kit.link(bpy.data.objects.new('g', li)).location = (0, 670, 60)
    kit.volume_cloud((0, 700, 125), (210, 120, 40), density=.012, kind='smoke')
    PTS['dome'] = (0, 700, 60)
    c = cam((0, -10, 5), (0, 700, 60), 26)
elif PLATE == 'sea':
    kit.sky(sun_elevation=2.5, sun_rotation=180, strength=.1, sun_lamp_energy=2.0)
    oc = kit.ocean(size=120, wave_scale=1.6, wind=18, resolution=11); oc.scale = (600, 600, 1)
    c = cam((0, -10, 9), (0, 400, 25), 24)
elif PLATE == 'crater':
    grad_world((.12, .07, .05), (.02, .015, .012), 1.0)
    n = 256; me = bpy.data.meshes.new('crater'); bm = bmesh.new(); rr = random.Random(2)
    nzt = bpy.data.textures.new('cr', 'CLOUDS'); nzt.noise_scale = .12
    vs = []
    for j in range(n):
        for i in range(n):
            x = (i / (n - 1) - .5) * 4; y = (j / (n - 1) - .5) * 4; r = math.hypot(x, y)
            z = (-.55 * (1 - (r / .9) ** 2) if r < .9 else .14 * math.exp(-((r - .95) / .12) ** 2) + .02 * math.exp(-(r - .9)))
            z += .1 * math.exp(-(r / .12) ** 2)     # central peak
            vs.append(bm.verts.new((x, y, z)))
    for j in range(n - 1):
        for i in range(n - 1): bm.faces.new((vs[j * n + i], vs[j * n + i + 1], vs[(j + 1) * n + i + 1], vs[(j + 1) * n + i]))
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new('crater', me))
    d = ob.modifiers.new('d', 'DISPLACE'); d.texture = nzt; d.strength = .06
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('craterm'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    gp = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(gp.outputs['Position'], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.25; mr.inputs['From Max'].default_value = -.5; L.new(sep.outputs['Z'], mr.inputs['Value'])
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 14; L.new(tc.outputs['Object'], vo.inputs['Vector'])
    cr = N.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = .05; cr.inputs['From Max'].default_value = 0; L.new(vo.outputs['Distance'], cr.inputs['Value'])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(mr.outputs[0], mx.inputs[0]); L.new(cr.outputs[0], mx.inputs[1])
    mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L.new(mr.outputs[0], mm.inputs[0]); L.new(mx.outputs[0], mm.inputs[1])
    es = N.new('ShaderNodeMath'); es.operation = 'MULTIPLY'; es.inputs[1].default_value = 22; L.new(mm.outputs[0], es.inputs[0])
    b.inputs['Base Color'].default_value = (.06, .045, .035, 1); b.inputs['Roughness'].default_value = .9
    b.inputs['Emission Color'].default_value = (1, .33, .05, 1); L.new(es.outputs[0], b.inputs['Emission Strength'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 40; L.new(tc.outputs['Object'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    L.new(b.outputs[0], o.inputs[0]); me.materials.append(m)
    kit.sun_lamp(Vector((-.6, .5, .3)).normalized(), 1.2, (1, .7, .5))
    kit.volume_cloud((0, .6, .5), (1.6, 1.2, .35), density=1.2, kind='smoke')
    PTS['center'] = (0, 0, -.45); PTS['rimL'] = (-.95, 0, .14); PTS['rimR'] = (.95, 0, .14)
    c = cam((0, -3.0, 2.0), (0, .1, -.25), 30)
elif PLATE == 'wave':
    kit.sky(sun_elevation=4, sun_rotation=200, strength=.1, sun_lamp_energy=3.0)   # units: km
    oc = kit.ocean(size=60, wave_scale=.8, wind=16, resolution=10); oc.scale = (40, 40, .02)
    n = 220; me = bpy.data.meshes.new('wave'); bm = bmesh.new(); vs = []
    for j in range(n):
        for i in range(n):
            x = (i / (n - 1) - .5) * 40; u = j / (n - 1)          # u: back (0) -> crest -> front face (1)
            y = 4.5 - 6 * u + (1.1 * math.sin(math.pi * u) * u if u > .6 else 0)
            z = 1.5 * math.sin(math.pi * min(u / .75, 1) * .5) ** 1.5 if u < .75 else 1.5 * (1 - ((u - .75) / .25) ** 2.2) + .0
            z *= .8 + .12 * math.sin(x * .35) + .08 * math.sin(x * 1.3 + 1) + .04 * math.sin(x * 3.1)
            vs.append(bm.verts.new((x, y, max(z, 0))))
    for j in range(n - 1):
        for i in range(n - 1): bm.faces.new((vs[j * n + i], vs[j * n + i + 1], vs[(j + 1) * n + i + 1], vs[(j + 1) * n + i]))
    bm.to_mesh(me); bm.free(); wv = kit.link(bpy.data.objects.new('wave', me))
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('wavem'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    gp = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(gp.outputs['Position'], sep.inputs[0])
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 12; L.new(tc.outputs['Object'], nz.inputs[0])
    fz = N.new('ShaderNodeMapRange'); fz.inputs['From Min'].default_value = .9; fz.inputs['From Max'].default_value = 1.25; L.new(sep.outputs['Z'], fz.inputs['Value'])
    fm = N.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; L.new(fz.outputs[0], fm.inputs[0]); L.new(nz.outputs['Fac'], fm.inputs[1])
    fk = N.new('ShaderNodeMapRange'); fk.inputs['From Min'].default_value = .25; fk.inputs['From Max'].default_value = .5; L.new(fm.outputs[0], fk.inputs['Value'])
    hz = N.new('ShaderNodeMapRange'); hz.inputs['From Min'].default_value = .2; hz.inputs['From Max'].default_value = 1.3; L.new(sep.outputs['Z'], hz.inputs['Value'])
    body = N.new('ShaderNodeMixRGB'); L.new(hz.outputs[0], body.inputs['Fac']); body.inputs[1].default_value = (.008, .03, .04, 1); body.inputs[2].default_value = (.06, .28, .3, 1)
    mx = N.new('ShaderNodeMixRGB'); L.new(fk.outputs[0], mx.inputs['Fac']); L.new(body.outputs[0], mx.inputs[1]); mx.inputs[2].default_value = (.85, .9, .92, 1)
    L.new(mx.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .08
    b.inputs['Subsurface Weight'].default_value = .08; b.inputs['Subsurface Radius'].default_value = (.1, .6, .5)
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 25; L.new(tc.outputs['Object'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    L.new(b.outputs[0], o.inputs[0]); me.materials.append(m)
    land = kit.terrain(size=30, height=.04, scale=4, kind='sand', seed=4, res=6) if False else kit.terrain(size=30, height=.04, scale=4, kind='desert', seed=4, res=6); land.location = (0, -16.5, .0)
    towers(-3.2, -2.2, 34, seed=3, hmax=.42)   # tallest ~0.4 km, like real skyscrapers; the wave is ~1.5 km
    kit.volume_cloud((0, .0, 1.55), (20, .8, .25), density=.6, kind='steam')
    PTS['crest'] = (0, -.5, 1.5); PTS['tower'] = (-1.5, -2.2, .42); PTS['base'] = (0, -1.5, 0)
    c = cam((-.3, -3.7, .2), (0, 0, .9), 18)
elif PLATE == 'fire':
    grad_world((.25, .06, .02), (.6, .16, .03), 1.6, .48, .62)
    ter = kit.terrain(size=80, height=2.0, scale=5, kind='mud', seed=5, res=7)
    rr = random.Random(5); bark = kit.mat_pbr('bark'); needles = M('needles', (.01, .018, .01), .8)
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.55, depth=2.4); cone = bpy.context.object; cone.data.materials.append(needles); cone.location = (0, 0, -100)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.07, depth=1.0); trunk = bpy.context.object; trunk.data.materials.append(bark); trunk.location = (0, 0, -100)
    for k in range(700):
        x = rr.uniform(-25, 25); y = rr.uniform(-2, 45); s = rr.uniform(.7, 1.5)
        t = bpy.data.objects.new(f'c{k}', cone.data); kit.link(t); t.location = (x, y, 1.5 * s); t.scale = (s, s, s)
        t2 = bpy.data.objects.new(f't{k}', trunk.data); kit.link(t2); t2.location = (x, y, .3 * s)
    for k, (x, y) in enumerate([(-8, 30), (5, 22), (14, 35), (-15, 18), (0, 40)]):
        li = bpy.data.lights.new(f'fire{k}', 'POINT'); li.energy = 4e4; li.color = (1, .4, .08); li.shadow_soft_size = 3
        kit.link(bpy.data.objects.new(f'f{k}', li)).location = (x, y, 1.0)
    kit.volume_cloud((0, 35, 8), (40, 15, 5), density=.06, kind='smoke')
    PTS['horizon'] = (0, 45, 1.5)
    c = cam((0, -6, 1.8), (0, 30, 3.5), 26)
elif PLATE == 'winter':
    grad_world((.16, .12, .09), (.33, .27, .2), .9, .45, .7)
    kit.sun_lamp(Vector((.3, .8, .12)).normalized(), .35, (1, .6, .35))
    ter = kit.terrain(size=80, height=2.4, scale=5, kind='snow', seed=5, res=7)
    rr = random.Random(9); bark = M('deadbark', (.05, .04, .035), .9)
    for k in range(160):
        x = rr.uniform(-22, 22); y = rr.uniform(0, 45); h = rr.uniform(1.5, 3.5)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.06, depth=h, location=(x, y, h / 2)); t = bpy.context.object; t.data.materials.append(bark)
        t.rotation_euler = (R(rr.uniform(-8, 8)), R(rr.uniform(-8, 8)), 0)
        for b_ in range(3):
            bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=.025, depth=h * .35, location=(x, y, h * rr.uniform(.45, .85)))
            br = bpy.context.object; br.data.materials.append(bark); br.rotation_euler = (R(rr.uniform(30, 60)), 0, R(rr.uniform(0, 360)))
    kit.volume_cloud((0, 25, 3), (40, 30, 4), density=.04, kind='dust')
    c = cam((0, -6, 1.5), (0, 30, 2.2), 28)
elif PLATE == 'dart':
    sun = Vector((.9, -.3, .3)).normalized(); kit.world(strength=.45); kit.sun_lamp(sun, 5.0)
    rock = asteroid((0, 14, 0), 4.0, seed=11)
    alu = kit.mat_pbr('aluminium'); foil = M('mli', (.75, .62, .25), .3, .6); cell = M('cells', (.02, .03, .1), .15, .2, .6)
    sc_ = kit.link(bpy.data.objects.new('dart', None)); sc_.location = (.5, 1.2, -.55); sc_.rotation_euler = (R(72), 0, R(15))
    b_ = box('bus', (0, 0, 0), (.42, .42, .42), foil); b_.parent = sc_
    for s in (-1, 1):   # two roll-out solar arrays (ROSA), long and narrow
        a_ = box(f'rosa{s}', (s * 1.45, 0, 0), (2.4, .3, .012), cell); a_.parent = sc_
        bpy.ops.mesh.primitive_cylinder_add(radius=.03, depth=2.5, location=(s * 1.45, 0, .16), rotation=(0, R(90), 0)); bm_ = bpy.context.object; bm_.data.materials.append(alu); bm_.parent = sc_
    bpy.ops.mesh.primitive_cylinder_add(radius=.16, depth=.05, location=(0, .23, .05), rotation=(R(90), 0, 0)); ant = bpy.context.object; ant.data.materials.append(alu); ant.parent = sc_
    area('dfill', (2, -2, 3), (.5, 1.2, -.55), 80, (1, .95, .9), 3)
    PTS['rock'] = (0, 14, 0); PTS['dart'] = (.5, 1.2, -.55)
    c = cam((-.6, -3.6, .5), (.1, 8, -.2), 30)
else: sys.exit('unknown plate ' + PLATE)

if PTS:
    with open(f'{OUT}/{PLATE}.txt', 'w') as f:
        for k, p in PTS.items(): x, y = proj(c, p); f.write(f'{k} {x} {y}\n')
sc.render.filepath = f'{OUT}/{PLATE}.png'; bpy.ops.render.render(write_still=True); print('ok', PLATE)
