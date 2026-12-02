"""WYR: would you rather crash with no seatbelt or no airbag? One Cycles still per plate (animated in 2D by crash_anim.py).
python3 crash_plate.py <plate> [res_scale]  -> crash/plates/<plate>.png
Night mountain highway + the cartoon sedan (sink_plate.py / brk_plate.py, reused unchanged), Leo driving, Kai riding:
  front   (hook/loop: low head-on, the car about to hit us, headlights blazing)
  wall    (side view: a row of concrete Jersey barriers with orange-white chevrons blocking the road, the car about to hit them)
  cu_leo  (Leo at the wheel, unbelted, scared)      cu_kai (Kai in the passenger seat)
  side_up (Leo from the passenger side, upright, no belt)   side_lurch (Leo thrown forward into a bursting airbag, no belt)
  side_belt (Leo held upright by a lap + shoulder belt, no airbag)   buckle (close-up: belt tongue latched in the buckle at his hip)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector, Matrix
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/crash/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 36)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 6; sc.cycles.transparent_max_bounces = 12
random.seed(4)
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'sink_plate.py')).read()
exec(_src[_src.index('def area('):_src.index('# ------------------------------------------------------------------ the lake set')])
_src = open(os.path.join(HERE, 'brk_plate.py')).read()
exec(_src[_src.index('def night_sky('):_src.index('def footwell(')])   # night_sky, asphalt, highway, occupants, hazards, ext_lights

def strap(nm, p0, p1, mat, w=.05, t=.008, normal=(0, 1, 0)):
    """a flat webbing strap from p0 to p1 lying with its face toward `normal`"""
    p0, p1 = Vector(p0), Vector(p1); z = (p1 - p0); L = z.length; z.normalize()
    y = Vector(normal); y = (y - z * y.dot(z)).normalized(); x = y.cross(z)
    bpy.ops.mesh.primitive_cube_add(location=(p0 + p1) / 2); o = bpy.context.object; o.name = nm
    o.matrix_world = Matrix.Translation((p0 + p1) / 2) @ Matrix((x, y, z)).transposed().to_4x4()
    o.scale = (w / 2, t / 2, L / 2); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(mat)
    b = o.modifiers.new('b', 'BEVEL'); b.width = .003; b.segments = 2; return o

def webbing():
    m = bpy.data.materials.new('webbing'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.17, .19, .23, 1); bs.inputs['Roughness'].default_value = .55
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 180; L.new(tc.outputs['Object'], wv.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .3; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def seatbelt():
    """3-point belt on the driver (seated at x=-.38, body radius .12, facing +Y): shoulder belt from the door-side B-pillar over the
    outboard shoulder, diagonally across the chest to the inboard hip; lap belt low across the hips; tongue latched in the inboard buckle"""
    wb = webbing(); chrome = M('tongue', (.82, .82, .85), .18, 1.0); housing = M('buckleh', (.03, .03, .035), .45); red = M('relbtn', (.75, .05, .04), .35)
    strap('sb_pillar', (-.72, -.34, 1.18), (-.49, .1, .9), wb)
    strap('sb_shoulder', (-.49, .14, .88), (-.27, .155, .5), wb)
    strap('sb_lap', (-.54, .15, .56), (-.25, .17, .53), wb, w=.055, normal=(0, 1, .15))
    strap('sb_anchor', (-.57, .0, .4), (-.54, .15, .56), wb)
    box('tongue', (-.245, .17, .53), (.05, .012, .06), chrome, .004)
    box('buckle', (-.2, .12, .47), (.07, .07, .12), housing, .02, rot=(0, math.radians(-15), 0))
    box('release', (-.2, .158, .5), (.04, .01, .03), red, .004, rot=(0, math.radians(-15), 0))
    box('stalk', (-.18, .08, .38), (.03, .03, .14), housing, .01)

def fabric():
    m = bpy.data.materials.new('airbag'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.86, .86, .84, 1); bs.inputs['Roughness'].default_value = .7
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 3; nz.inputs['Distortion'].default_value = 2.5
    L.new(tc.outputs['Object'], nz.inputs[0]); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def airbag():
    """driver airbag bursting from the steering-wheel hub (wheel at (-.38,.5,.86) tilted 70 deg) toward the driver, plus a puff of powder"""
    bpy.ops.mesh.primitive_uv_sphere_add(location=(-.38, .6, 1.0), segments=48, ring_count=24); a = bpy.context.object; a.name = 'airbag'
    a.scale = (.3, .15, .27); a.rotation_euler = (math.radians(-20), 0, 0); a.data.materials.append(fabric()); bpy.ops.object.shade_smooth()
    d = a.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('wr', 'CLOUDS'); tx.noise_scale = .08; d.texture = tx; d.strength = .02
    point('bagflash', (-.3, .2, 1.1), 18, (1, .95, .85), .1)

def barriers(y=3.4):
    """a row of concrete Jersey barriers across both lanes, each with an orange-white chevron panel and an amber warning lamp"""
    conc = kit.mat_pbr('concrete') if hasattr(kit, 'mat_pbr') else M('conc', (.45, .45, .43), .9)
    orange = kit.mat_emit('chevo', (1, .35, .05), 2.2); white = kit.mat_emit('chevw', (1, 1, 1), 1.6); amber = kit.mat_emit('lamp', (1, .55, .1), 30)
    for k, x in enumerate((-2.4, -.8, .8, 2.4)):
        bm = bmesh.new()   # Jersey profile: wide foot, sloped face, narrow top (0.6 m wide base, 0.81 m tall), 1.55 m long
        prof = [(-.3, 0), (.3, 0), (.3, .08), (.13, .33), (.1, .81), (-.1, .81), (-.13, .33), (-.3, .08)]
        vs0 = [bm.verts.new((x - .77, py, pz)) for py, pz in prof]; vs1 = [bm.verts.new((x + .77, py, pz)) for py, pz in prof]
        bm.faces.new(vs0[::-1]); bm.faces.new(vs1)
        for i in range(len(prof)): j = (i + 1) % len(prof); bm.faces.new((vs0[i], vs0[j], vs1[j], vs1[i]))
        me = bpy.data.meshes.new('jersey'); bm.to_mesh(me); bm.free(); o = kit.link(bpy.data.objects.new(f'jersey{k}', me)); o.location = (0, y, 0)
        o.data.materials.append(conc); bv = o.modifiers.new('b', 'BEVEL'); bv.width = .02; bv.segments = 2
        for s in range(6):   # chevron stripes on the road-facing slope
            box(f'chev{k}{s}', (x - .6 + s * .24, y - .16, .5), (.12, .01, .34), orange if s % 2 == 0 else white, 0, rot=(math.radians(-8), math.radians(35), 0))
        cyl(f'lamp{k}', (x, y, .88), .07, .1, amber, rot=(0, 0, 0), verts=24)
        point(f'lampL{k}', (x, y - .2, .95), 30, (1, .55, .12), .1)

def leo_only(**kw):
    o = occupants(**kw); o.pop('kai'); return o

# ------------------------------------------------------------------ plates
night_sky()
if name == 'front':
    highway(260, -80, curve=0)
    occ = occupants(leo='scared', kai='scared'); occ['leo']['arms'] = {'arm_l': (-160, 0, -30), 'arm_r': (-160, 0, 30)}; occ['kai']['arms'] = {'arm_l': (-150, 0, -40), 'arm_r': (-150, 0, 40)}
    car((0, 0, 0), (0, 0, 0), occupants=occ)
    ext_lights((0, 0, .7), (-4, 8, 4), (4, -6, 3), .9)
    point('wallglow', (0, 3.0, .6), 60, (1, .5, .12), .5)
    cam((.25, 3.0, .95), (-.25, .6, 1.0), 26, 3.0)
elif name == 'wall':
    highway(260, -80, curve=0)
    barriers(3.3)
    car((-1.4, 0, 0), (0, 0, 0), occupants=occupants(leo='scared', kai='scared'))
    ext_lights((-1.4, 1.2, .7), (6, -3, 4), (-4, 8, 3), 1.0)
    cam((2.0, -3.4, .95), (-1.0, 1.9, .55), 27, 5.6)
else:
    highway(300, -40, curve=8)
    if name in ('cu_leo', 'cu_kai'):
        occ = occupants(leo='scared', kai='worried' if name == 'cu_leo' else 'smirk')
        if name == 'cu_kai': occ['leo']['rot'] = (0, 0, -10)
    elif name == 'side_up': occ = leo_only(leo='worried')
    elif name == 'side_lurch': occ = leo_only(leo='scared', **{}); occ['leo'].update(loc=(-.38, .06, .32), rot=(18, 0, 0), arms={'arm_l': (-130, 0, -40), 'arm_r': (-130, 0, 40)})
    else: occ = leo_only(leo='neutral' if name == 'side_belt' else 'happy')
    car((0, 0, 0), (0, 0, 0), occupants=occ)
    if name.startswith('side_'):   # no glass between us and Leo (it mirrored his face)
        for o in [o for o in bpy.data.objects if o.name.startswith('greenhouse')]: bpy.data.objects.remove(o)
    if name in ('side_belt', 'buckle'): seatbelt()
    if name == 'side_lurch': airbag()
    point('dome', (0, -.4, 1.38), 4, (1, .72, .45), .15); point('dashglow', (0, .55, .95), 10, (1, .6, .3), .1)
    area('moon', (-3, -2, 3), (0, 0, 1), 150, (.45, .6, 1), 3)
    if name == 'cu_leo': cam((.05, .62, 1.13), (-.38, 0, 1.05), 26, 2.8)
    elif name == 'cu_kai': cam((-.05, .62, 1.13), (.38, 0, 1.05), 26, 2.8)
    elif name == 'buckle':
        area('key', (.3, .7, 1.0), (-.25, .12, .5), 40, (1, .7, .45), .6)
        cam((.12, .52, .72), (-.27, .12, .52), 34, 2.0)
    elif name == 'side_belt':   # 3/4 front from the dash, so the belt across his chest reads
        area('key', (.3, .8, 1.3), (-.38, .1, .8), 60, (1, .68, .42), 1.0)
        cam((.12, .64, 1.02), (-.38, .0, .78), 22, 3.2)
    else:   # side views from inside, at the passenger seat
        area('key', (.5, .5, 1.3), (-.38, .2, .85), 60, (1, .68, .42), 1.0); area('rimb', (-.6, -.6, 1.3), (-.38, .1, .9), 30, (.4, .6, 1), .8)
        cam((.74, .16, 1.12), (-.38, .3, .98), 20, 4.0)

sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
