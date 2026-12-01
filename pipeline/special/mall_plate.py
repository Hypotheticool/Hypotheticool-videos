"""Mystery Short: "Sixteen cameras. Seventeen screens." (original fiction). One Cycles still per plate, animated in 2D by mall_anim.py.
python3 mall_plate.py <plate> [res_scale]  -> mall/plates/<plate>.png (+ <plate>.json with the projected monitor quads for office plates)
Sets: a dead shopping mall at night (shop shutters, an atrium with a stopped escalator, a dry fountain, a food court, dead planters,
moonlight through skylights), the night guard's security office (a 4x4 wall of CCTV monitors + one extra monitor on the desk, radio,
mug, log book), a spotless hallway that ends in a desk with a guard (screen 17), the service corridor outside the office door with a
CCTV camera above it, the faceless cleaner with a floor polisher, and the mall outside in the rain. CCTV plates use wide high-corner
lenses; mall_anim.py adds the CCTV look (mono tint, noise, scanlines, timestamps)."""
import sys, math, os, json, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/mall/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 32)))
sc.cycles.adaptive_threshold = 0.05; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2; sc.cycles.volume_step_rate = 4.0
GH = 1.3   # cast height (cartoon proportions); furniture is scaled to it

def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0, shape='SQUARE', sy=None):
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
    vs.inputs['Density'].default_value = density; vs.inputs['Anisotropy'].default_value = .5; vs.inputs['Color'].default_value = (*col, 1)
    L.new(vs.outputs[0], o.inputs['Volume']); v.data.materials.append(m); return v
FONT = None
for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',):
    if os.path.exists(fp): FONT = bpy.data.fonts.load(fp)
def text3d(s, loc, size, mat, rot=(math.pi / 2, 0, 0), extrude=.004):
    bpy.ops.object.text_add(location=loc, rotation=rot); t = bpy.context.object; t.data.body = s; t.data.size = size
    t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.extrude = extrude; t.data.materials.append(mat)
    if FONT: t.data.font = FONT
    return t

# ------------------------------------------------------------------ materials
def terrazzo(nm='terrazzo', base=(.42, .4, .37), rough=.12):
    """polished mall floor: speckled terrazzo, glossy, faint large tiles, dusty patches"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 55; L.new(tc.outputs['Object'], vo.inputs[0])
    gt = N.new('ShaderNodeMath'); gt.operation = 'LESS_THAN'; gt.inputs[1].default_value = .14; L.new(vo.outputs['Distance'], gt.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(gt.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (*base, 1); mx.inputs[2].default_value = (.12, .12, .13, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .6; nz.inputs['Detail'].default_value = 3; L.new(tc.outputs['Object'], nz.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough; mr.inputs['To Max'].default_value = rough + .35; L.new(nz.outputs['Fac'], mr.inputs[0]); L.new(mr.outputs[0], bs.inputs['Roughness'])
    br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = .55; br.inputs['Mortar Size'].default_value = .004; L.new(tc.outputs['Object'], br.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .2; L.new(br.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m
def shutter_mat():
    """a rolled-down steel shop shutter: horizontal corrugations, scuffed"""
    m = bpy.data.materials.new('shutter'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.32, .33, .34, 1); bs.inputs['Metallic'].default_value = .8; bs.inputs['Roughness'].default_value = .42
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 9; L.new(tc.outputs['Object'], wv.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m
def glass(nm='glass', tint=(.75, .85, .95), rough=.03):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Roughness'].default_value = rough; b.inputs['IOR'].default_value = 1.5
    b.inputs['Transmission Weight'].default_value = 1.0; return m
WALL = None
def mats():
    global WALL
    WALL = M('wall', (.55, .53, .5), .7)

# ------------------------------------------------------------------ cast
def guard(loc, rotz=0.0, expr='neutral', seated=False, arms=None, h=GH):
    """the night guard (Kai): navy security shirt with a gold badge"""
    root, parts = kit.character('kai', loc=loc, height=h); root.rotation_euler.z = math.radians(rotz)
    parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(expr)
    sh = parts['body'].data.materials[0]; nd = sh.node_tree.nodes
    for n_ in nd:
        if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Base Color'].default_value = (.03, .05, .12, 1)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); b = bpy.context.object; b.scale = (.045, .012, .055); b.parent = root
    b.location = (-.06, -.118, .5); b.data.materials.append(M('badge', (.85, .62, .2), .3, 1.0))
    if seated:
        for lg in ('leg_l', 'leg_r'): parts[lg].rotation_euler = (math.radians(-90), 0, 0)
    for limb, r in (arms or {}).items(): parts[limb].rotation_euler = tuple(math.radians(a) for a in r)
    return root, parts
def cleaner(loc, rotz=0.0, h=1.45):
    """the cleaner: grey coveralls, a cap pulled low, and under it only darkness (no face at all); a floor polisher"""
    cov = M('cov', (.16, .17, .18), .8); root = kit.link(bpy.data.objects.new('cleaner', None)); root.location = loc; root.rotation_euler.z = rotz; root.scale = (h, h, h)
    def P(o): o.parent = root; return o
    bpy.ops.mesh.primitive_cone_add(radius1=.2, radius2=.16, depth=.62, location=(0, 0, .52), vertices=32); P(bpy.context.object).data.materials.append(cov); bpy.ops.object.shade_smooth()
    for sx in (-1, 1): P(rod('leg', (sx * .07, 0, .22), (sx * .08, 0, 0), .05, cov)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(sx * .08, -.03, .02)); s = P(bpy.context.object); s.scale = (1, 1.6, .6); s.data.materials.append(M('boot', (.02, .02, .02), .6))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.17, location=(0, 0, .86)); s = P(bpy.context.object); s.scale = (1.15, .85, .45); s.data.materials.append(cov)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.13, location=(0, 0, 1.0)); P(bpy.context.object).data.materials.append(kit.mat_emit('void', (0, 0, 0), 0))
    P(cyl('cap', (0, 0, 1.1), .145, .08, M('capm', (.05, .06, .08), .6)))
    bpy.ops.mesh.primitive_cylinder_add(radius=.15, depth=.012, location=(0, -.1, 1.07)); v = P(bpy.context.object); v.scale = (1, .75, 1); v.rotation_euler.x = math.radians(-14); v.data.materials.append(M('visor', (.01, .01, .01), .3))
    # arms down to the polisher handle in front
    for sx in (-1, 1): P(rod('arm', (sx * .2, 0, .8), (sx * .08, -.3, .6), .045, cov))
    steel = M('steel', (.55, .56, .58), .35, 1.0)
    P(rod('handle', (0, -.32, .62), (0, -.62, .06), .018, steel)); P(rod('grip', (-.12, -.32, .64), (.12, -.32, .64), .025, M('grip', (.02, .02, .02), .5)))
    P(cyl('pol', (0, -.66, .06), .2, .1, M('polm', (.55, .08, .05), .5)))
    P(cyl('pad', (0, -.66, .01), .21, .02, M('padm', (.05, .05, .05), .8)))
    return root

# ------------------------------------------------------------------ the dead mall (corridor along +Y; shops on both sides; atrium + escalator; fountain; food court)
MW = 6.0      # half width
MH = 6.5      # ceiling height
ML = 46.0     # length
def mall(esc_phase=0.0, fountain_on=False, cleaner_at=None, cleaner_turn=False, haze_k=1.0):
    mats(); flat_world((.004, .006, .012), 1.0)
    fl = terrazzo(); bpy.ops.mesh.primitive_plane_add(size=1, location=(0, ML / 2, 0)); f = bpy.context.object; f.scale = (MW * 2, ML + 4, 1); f.data.materials.append(fl)
    shut = shutter_mat(); signbox = M('signbox', (.06, .06, .07), .5); frame = M('frame', (.12, .12, .13), .4, .6)
    ceil = M('ceil', (.5, .5, .5), .8)
    # side walls with shopfronts: rolled-down shutters, dark sign boxes (the letters were taken down: pale ghost rectangles)
    ghost = M('ghost', (.2, .2, .21), .7)
    r_ = random.Random(3)
    for sx in (-1, 1):
        box('wall', (sx * (MW + .1), ML / 2, MH / 2), (.2, ML + 4, MH), WALL)
        for k in range(8):
            y = 3 + k * 5.5
            if 13 < y < 26: continue   # atrium
            box('shut', (sx * (MW - .02), y, 1.7), (.06, 4.2, 3.4), shut)
            box('fr', (sx * (MW - .05), y, 3.45), (.1, 4.5, .15), frame); box('frl', (sx * (MW - .05), y - 2.18, 1.7), (.1, .14, 3.4), frame); box('frr', (sx * (MW - .05), y + 2.18, 1.7), (.1, .14, 3.4), frame)
            box('sign', (sx * (MW - .1), y, 4.1), (.16, 3.6, .8), signbox)
            for j in range(r_.randint(4, 8)): box('ghost', (sx * (MW - .19), y - 1.4 + j * .42, 4.1), (.01, .3, .45), ghost)
            if r_.random() < .5: box('notice', (sx * (MW - .06), y + .6, 1.5), (.01, .5, .7), M('paper', (.75, .74, .68), .8))
    # ceiling with long skylight bands (moonlight)
    for k, (y0, y1) in enumerate(((0, 6), (8, 13), (26, 31), (33, 38), (40, 46))):
        box('ceil', (0, (y0 + y1) / 2, MH + .1), (MW * 2 + .4, y1 - y0, .2), ceil)
    box('skyl', (0, 19.5, MH + .5), (MW * 2, 13, .05), glass('sky', (.6, .7, .9)))
    for y in (7, 13, 25.5, 32, 39): box('beam', (0, y, MH), (MW * 2, .3, .4), frame)
    sun = bpy.data.lights.new('moon', 'SUN'); sun.energy = 1.4 * haze_k; sun.color = (.55, .68, 1.0); sun.angle = math.radians(2)
    so = kit.link(bpy.data.objects.new('moon', sun)); so.rotation_euler = (math.radians(28), math.radians(18), math.radians(10))
    for y in (7, 13, 32, 39):   # a few emergency strip lights left on, cold
        box('tube', (0, y, MH - .25), (2.2, .12, .06), kit.mat_emit('tube', (.75, .9, 1.0), 6))
        area('tubel', (0, y, MH - .35), (0, y, 0), 90, (.7, .88, 1), 2.2)
    for y in (3, 20, 36):
        box('exitsign', (MW - .2, y, 3.0), (.08, .5, .2), kit.mat_emit('exit', (.1, 1, .25), 4))
    # atrium: escalator up to a mezzanine balcony
    mez = M('mez', (.5, .49, .46), .6)
    box('mez', (0, 30, 4.5), (MW * 2, 8, .4), mez); box('mezface', (0, 26.02, 4.5), (MW * 2, .05, .6), M('mezf', (.62, .6, .56), .4))
    gl = glass('bal', (.7, .8, .85))
    box('balg', (2.5, 26.1, 5.2), (7, .03, 1.0), gl); rod('balr', (-1, 26.1, 5.72), (6, 26.1, 5.72), .04, frame)
    escalator(esc_phase)
    # fountain at the end of the atrium (under the mezzanine edge), round basin with two tiers
    fountain((0, 35.5, 0), fountain_on)
    # food court near the far end: round tables + chairs (some knocked over), a dead palm in a planter
    tab = M('tab', (.75, .74, .7), .35); chairm = M('chair', (.55, .12, .08), .5)
    for k, (x, y) in enumerate(((-3.5, 40), (-1.0, 41.5), (2.0, 40.3), (4.0, 42.5), (-3.8, 43.6), (1.2, 44))):
        cyl('top', (x, y, .75), .55, .04, tab); cyl('leg', (x, y, .37), .05, .74, frame)
        for j in range(3):
            a = j * 2.1 + k; cx, cy = x + .85 * math.cos(a), y + .85 * math.sin(a)
            tip = (k + j) % 5 == 0
            c_ = box('seat', (cx, cy, .25 if tip else .45), (.42, .42, .05), chairm, rot=(math.radians(80) if tip else 0, 0, a))
            box('back', (cx + .2 * math.cos(a), cy + .2 * math.sin(a), .7 if not tip else .3), (.05, .42, .5), chairm, rot=(0, 0, a))
    for x, y in ((-4.5, 9), (4.5, 9), (-4.5, 29), (4.5, 29)):
        cyl('planter', (x, y, .35), .55, .7, M('plant', (.35, .33, .3), .6))
        for j in range(6):
            a = j * 1.05; rod('dead', (x, y, .7), (x + .7 * math.cos(a), y + .7 * math.sin(a), 1.3 + .2 * (j % 2)), .015, M('twig', (.12, .08, .05), .8))
    for y in (6, 30):
        for sx in (-1, 1): box('bench', (sx * 3.2, y, .4), (.5, 2.0, .08), M('benchm', (.3, .2, .12), .5)); box('bl', (sx * 3.2, y, .2), (.4, 1.8, .4), frame)
    # litter / a fallen sign
    box('aframe', (-1.6, 8, .45), (.9, .05, .8), M('afr', (.85, .8, .2), .5), rot=(math.radians(70), 0, .3))
    if cleaner_at is not None: cleaner(cleaner_at, 0.0 if cleaner_turn else math.pi)
    if haze_k > 0: haze(.012 * haze_k, (0, ML / 2, MH / 2), (MW, ML / 2 + 2, MH / 2), (.75, .82, 1))

ESC0 = Vector((0, 13.6, 0)); ESC_ANG = math.radians(30); ESC_RUN = 4.5 / math.tan(ESC_ANG)
def escalator(phase=0.0):
    """a mall escalator rising +Y to the mezzanine: grooved steps on a 30 degree incline, glass balustrades, black handrails"""
    steelm = M('escs', (.45, .46, .48), .35, 1.0); trim = M('esct', (.55, .56, .58), .25, 1.0); rail = M('rail', (.02, .02, .02), .35)
    gl = glass('escg', (.75, .85, .88))
    wid = 1.1; step = .4; n = int(ESC_RUN / step) + 6
    for k in range(-3, n):
        d = (k + phase) * step
        if d < -1.2: continue
        if d < 0: y, z = ESC0.y + d, 0.0   # flat landing at the bottom
        elif d > ESC_RUN: y, z = ESC0.y + ESC_RUN + (d - ESC_RUN), 4.5
        else: y, z = ESC0.y + d, d * math.tan(ESC_ANG)
        if y > ESC0.y + ESC_RUN + 1.2: continue
        box('step', (0, y, z + .02), (wid, step * .92, .05), steelm)
        box('riser', (0, y - step / 2, z - .1), (wid, .03, .22), trim)
        box('yel', (0, y + step * .42, z + .05), (wid, .03, .01), M('yel', (.9, .7, .05), .5))
    # the truss side panels + glass + handrails (static)
    L_ = ESC_RUN + 2.4; mid = ESC0 + Vector((0, ESC_RUN / 2, 2.25))
    for sx in (-1, 1):
        box('truss', (sx * (wid / 2 + .08), mid.y, mid.z - .35), (.14, L_ / math.cos(ESC_ANG), .7), M('trussm', (.55, .55, .57), .3, .8), rot=(ESC_ANG, 0, 0))
        box('glass', (sx * (wid / 2 + .08), mid.y, mid.z + .45), (.02, L_ / math.cos(ESC_ANG) - .6, .85), gl, rot=(ESC_ANG, 0, 0))
        p0 = (sx * (wid / 2 + .08), ESC0.y - 1.1, .95); p1 = (sx * (wid / 2 + .08), ESC0.y, .95)
        p2 = (sx * (wid / 2 + .08), ESC0.y + ESC_RUN, 4.5 + .95); p3 = (sx * (wid / 2 + .08), ESC0.y + ESC_RUN + 1.1, 4.5 + .95)
        rod('hr', p0, p1, .045, rail); rod('hr', p1, p2, .045, rail); rod('hr', p2, p3, .045, rail)
    box('under', (0, mid.y + .4, mid.z - 1.0), (wid + .3, L_ / math.cos(ESC_ANG), .9), M('underm', (.5, .5, .52), .4, .5), rot=(ESC_ANG, 0, 0))
    box('comb', (0, ESC0.y - 1.25, .02), (wid + .3, .6, .04), trim)

def fountain(c, on=False):
    stone = M('stone', (.58, .55, .5), .45); tile = M('tile', (.08, .3, .38), .2)
    x, y, z = c
    # basin ring wall + floor
    bpy.ops.mesh.primitive_cylinder_add(radius=2.4, depth=.6, location=(x, y, .3), vertices=64); o = bpy.context.object; o.data.materials.append(stone)
    bpy.ops.mesh.primitive_cylinder_add(radius=2.2, depth=.6, location=(x, y, .4), vertices=64); hole = bpy.context.object
    bo = o.modifiers.new('b', 'BOOLEAN'); bo.object = hole; bo.operation = 'DIFFERENCE'; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b')
    bpy.data.objects.remove(hole); bpy.ops.object.shade_smooth()
    cyl('rim', (x, y, .62), 2.42, .06, M('rimm', (.65, .62, .57), .3), verts=64)
    cyl('bfloor', (x, y, .05), 2.2, .04, tile, verts=64)
    cyl('ped', (x, y, .8), .25, 1.6, stone); cyl('tier1', (x, y, 1.0), 1.0, .12, stone, verts=48); cyl('tier2', (x, y, 1.65), .55, .1, stone, verts=48)
    cyl('spout', (x, y, 1.9), .08, .35, M('brass', (.7, .5, .2), .3, 1.0))
    if on:
        wat = kit.mat_water('fw') if hasattr(kit, 'mat_water') else glass('fw', (.6, .8, .9))
        cyl('water', (x, y, .45), 2.2, .02, wat, verts=64)
        jet = M('jet', (.85, .95, 1.0), .05); jet.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .6
        jet.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.6, .85, 1, 1); jet.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.5
        rod('jetc', (x, y, 2.0), (x, y, 2.9), .05, jet)
        for k in range(10):   # sheets of water falling off the tiers as thin arcs
            a = k / 10 * 2 * math.pi
            for (r0, z0, r1, z1) in ((.55, 1.66, .8, 1.1), (1.0, 1.02, 1.5, .47)):
                rod('fall', (x + r0 * math.cos(a), y + r0 * math.sin(a), z0), (x + r1 * math.cos(a), y + r1 * math.sin(a), z1), .035, jet)
        point('fglow', (x, y, .8), 60, (.4, .8, 1), .5)
    else:   # dry: dead leaves and a few coins on the tile
        for k in range(30):
            r = random.Random(k); a = r.random() * 6.28; rr = r.random() * 2.0
            box('leaf', (x + rr * math.cos(a), y + rr * math.sin(a), .08), (.12, .07, .01), M('leafm', (.25, .13, .04), .8), rot=(0, 0, r.random() * 3))

# ------------------------------------------------------------------ the security office (Kai faces +Y toward the monitor wall at y = MON_Y)
MON_Y = 1.25
MONS = []   # (name, corners world) for projection
def monitor(nm, c, w, h, rotx=0.0, rotz=0.0, glow=1.0):
    """a CCTV monitor: black bezel box + a screen plane (emissive, the picture is pasted in 2D)"""
    root = kit.link(bpy.data.objects.new(nm, None)); root.location = c; root.rotation_euler = (rotx, 0, rotz)
    b = box(nm + 'b', (0, .05, 0), (w + .05, .12, h + .05), M('bezel', (.015, .015, .018), .35)); b.parent = root
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -.012, 0), rotation=(math.pi / 2, 0, 0)); s = bpy.context.object; s.scale = (w, h, 1); s.parent = root
    s.data.materials.append(kit.mat_emit('scr', (.35, .45, .55), 1.2 * glow))
    bpy.context.view_layer.update()
    corners = [root.matrix_world @ Vector((sx * w / 2, -.013, sz * h / 2)) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    MONS.append((nm, corners)); return root
def office(kai=None, chair_turned=False, mon17=True, lamp=True):
    mats(); flat_world((.003, .004, .008), 1.0)
    wallm = M('offwall', (.33, .36, .38), .75)
    fl = M('offfl', (.11, .115, .12), .55); box('floor', (0, 0, -.02), (6, 6, .04), fl)
    box('wallF', (0, MON_Y + .25, 1.5), (6, .1, 3), wallm); box('wallB', (0, -2.2, 1.5), (6, .1, 3), wallm)
    box('wallL', (-2.2, 0, 1.5), (.1, 6, 3), wallm); box('wallR', (2.2, 0, 1.5), (.1, 6, 3), wallm)
    box('ceil', (0, 0, 2.6), (6, 6, .05), M('offc', (.4, .4, .4), .8))
    # 4 x 4 monitor wall (screens numbered 1..16 left-to-right, top-to-bottom)
    mw, mh = .44, .31; xs = [-.72, -.24, .24, .72]; zs = [2.05, 1.7, 1.35, 1.0]
    for r, z in enumerate(zs):
        for cc, x in enumerate(xs): monitor(f'm{r * 4 + cc + 1}', (x, MON_Y, z), mw, mh)
    box('rack', (0, MON_Y + .15, 1.52), (2.05, .08, 1.5), M('rackm', (.06, .06, .07), .5, .5))
    # the desk, keyboard, mug, radio on its charger, log book, desk lamp
    desk = M('desk', (.22, .2, .18), .5); box('desk', (0, .78, .6), (2.3, .7, .05), desk); box('dleg', (-1.05, .78, .3), (.05, .6, .6), desk); box('dleg2', (1.05, .78, .3), (.05, .6, .6), desk)
    box('kb', (-.05, .62, .64), (.5, .16, .025), M('kbm', (.03, .03, .035), .5))
    cyl('mug', (-.55, .66, .69), .045, .11, M('mugm', (.75, .72, .65), .3)); cyl('coffee', (-.55, .66, .74), .04, .005, M('cof', (.06, .03, .01), .1))
    radio((.42, .62, .63))
    box('log', (-.85, .72, .635), (.32, .42, .02), M('logm', (.12, .2, .45), .6), rot=(0, 0, .15)); box('logp', (-.85, .72, .647), (.3, .4, .004), M('logp', (.85, .84, .78), .8), rot=(0, 0, .15))
    if lamp:
        rod('lampa', (-1.0, .95, .62), (-.85, .85, 1.0), .015, M('lampm', (.1, .1, .1), .4, .6)); cyl('shade', (-.8, .82, .98), .09, .12, M('shadem', (.1, .2, .12), .4), rot=(.6, 0, 0))
        point('lamp', (-.78, .78, .92), 18, (1, .62, .3), .05)
    if mon17: monitor('m17', (.62, .88, .8), .3, .22, rotx=math.radians(-6), rotz=math.radians(-12))
    # office chair
    ch = M('chairm', (.04, .04, .045), .6); cr = math.pi if chair_turned else 0
    croot = kit.link(bpy.data.objects.new('chair', None)); croot.location = (0, .05, 0); croot.rotation_euler.z = cr + (.5 if chair_turned else 0)
    for o_ in (box('seat', (0, 0, .4), (.5, .48, .08), ch, .02), box('back', (0, -.27, .72), (.46, .06, .55), ch, .02), cyl('post', (0, 0, .22), .03, .36, M('chrome', (.6, .6, .62), .2, 1.0))): o_.parent = croot
    for k in range(5):
        a = k / 5 * 6.283; o_ = rod('spoke', (0, 0, .06), (.28 * math.cos(a), .28 * math.sin(a), .06), .02, ch); o_.parent = croot
    # back wall: the door with a wired-glass window (the corridor light beyond), a wall clock at 3:00
    box('door', (.9, -2.13, 1.0), (.85, .06, 2.0), M('doorm', (.25, .27, .3), .5)); box('dwin', (.9, -2.16, 1.45), (.3, .02, .4), glass('dw', (.8, .85, .9), .15))
    area('corr', (.9, -2.6, 1.5), (.9, -2.0, 1.4), 25, (.75, .9, 1), .4)
    cyl('clock', (-1.0, -2.14, 2.0), .17, .03, M('clockm', (.85, .84, .8), .4), rot=(math.pi / 2, 0, 0))
    rod('hh', (-1.0, -2.17, 2.0), (-.9, -2.17, 2.0), .008, M('hand', (.02, .02, .02), .4)); rod('mh', (-1.0, -2.17, 2.0), (-1.0, -2.17, 2.13), .006, M('hand2', (.02, .02, .02), .4))
    # the monitor glow onto the guard + room
    area('monglow', (0, MON_Y - .25, 1.5), (0, -1, 1.2), 70, (.55, .72, 1.0), 2.0, sy=1.4)
    if kai: guard(**kai)
def radio(c):
    """a walkie-talkie standing in its charger, red LED"""
    blk = M('radb', (.03, .03, .035), .45)
    box('charger', (c[0], c[1], c[2] + .02), (.12, .1, .05), blk)
    box('radio', (c[0], c[1], c[2] + .14), (.07, .045, .2), blk, .01)
    rod('ant', (c[0] + .02, c[1], c[2] + .24), (c[0] + .02, c[1], c[2] + .36), .008, blk)
    box('led', (c[0] - .022, c[1] - .024, c[2] + .245), (.012, .006, .012), kit.mat_emit('led', (1, .05, .02), 15))
    box('grill', (c[0], c[1] - .024, c[2] + .12), (.05, .004, .08), M('grillm', (.08, .08, .09), .7))

# ------------------------------------------------------------------ the spotless hallway that ends at a desk (screen 17)
def hall17(kai=True, arm_up=False):
    mats(); flat_world((.01, .01, .012), 1.0)
    white = M('hwall', (.78, .78, .76), .6); L_ = 14
    fl = terrazzo('hfl', (.7, .69, .66), .06)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, L_ / 2, 0)); f = bpy.context.object; f.scale = (3, L_ + 2, 1); f.data.materials.append(fl)
    for sx in (-1, 1): box('hw', (sx * 1.5, L_ / 2, 1.5), (.1, L_ + 2, 3), white)
    box('hc', (0, L_ / 2, 3.0), (3, L_ + 2, .05), white)
    for k in range(7):   # every ceiling light on, perfectly even
        y = 1 + k * 2.0; box('lt', (0, y, 2.97), (1.2, .25, .02), kit.mat_emit('ltm', (.95, .98, 1), 8)); area('ltl', (0, y, 2.9), (0, y, 0), 55, (.92, .96, 1), 1.0)
    # the far end: the same office wall, desk and monitors as the guard's own office, scaled into the hall
    end = L_ - .4
    box('endwall', (0, end + .3, 1.5), (3, .1, 3), M('offwall2', (.33, .36, .38), .75))
    xs = [-.72, -.24, .24, .72]; zs = [2.05, 1.7, 1.35, 1.0]
    for r, z in enumerate(zs):
        for cc, x in enumerate(xs): monitor(f'h{r * 4 + cc}', (x, end, z), .44, .31)
    monitor('h17', (.98, end - .33, .82), .3, .22, rotx=math.radians(-8), rotz=math.radians(-25))
    box('desk', (0, end - .47, .6), (2.3, .7, .05), M('desk', (.22, .2, .18), .5))
    ch = M('chairm', (.04, .04, .045), .6)
    if kai:
        box('seat', (0, end - 1.2, .4), (.5, .48, .08), ch); box('back', (0, end - 1.47, .72), (.46, .06, .55), ch)
        guard((0, end - 1.15, .16), rotz=180, seated=True, arms={'arm_r': (-20, -140, 0)} if arm_up else {'arm_l': (-60, 0, -10), 'arm_r': (-60, 0, 10)})
    else:
        box('seat', (.3, end - 1.5, .4), (.5, .48, .08), ch, rot=(0, 0, .7)); box('back', (.5, end - 1.68, .72), (.46, .06, .55), ch, rot=(0, 0, .7))
    area('mong', (0, end - .3, 1.5), (0, 0, 1.2), 40, (.55, .72, 1.0), 2.0)

# ------------------------------------------------------------------ the service corridor outside the office (CCTV camera above the door)
def service(guard_y=None):
    mats(); flat_world((.004, .005, .008), 1.0)
    wallm = M('swall', (.32, .4, .36), .7); L_ = 16
    box('sfl', (0, L_ / 2, -.02), (2.6, L_ + 2, .04), M('sflm', (.14, .15, .14), .5))
    for sx in (-1, 1): box('sw', (sx * 1.3, L_ / 2, 1.5), (.1, L_ + 2, 3), wallm)
    box('sc', (0, L_ / 2, 2.8), (2.6, L_ + 2, .05), M('scm', (.3, .3, .3), .8))
    box('endw', (0, -.1, 1.5), (2.6, .1, 3), wallm)
    # the office door at y = 0 (left wall end), lit window
    box('door', (0, .0, 1.0), (.9, .08, 2.0), M('doorm', (.25, .27, .3), .5)); box('dwin', (0, .045, 1.45), (.3, .01, .4), kit.mat_emit('dlit', (.55, .7, 1), 3))
    box('plate', (0, .05, 2.15), (.5, .01, .12), M('pl', (.8, .8, .78), .4)); text3d('SECURITY', (0, .057, 2.15), .07, M('ink', (.05, .05, .06), .5), rot=(math.pi / 2, 0, math.pi))
    # the CCTV camera above the door: box housing on a bracket, red LED
    cam_body((.0, .25, 2.55))
    for k in range(4):   # strip lights, the far ones dead
        y = 2 + k * 3.5; on = k < 2
        box('tube', (0, y, 2.76), (1.1, .1, .04), kit.mat_emit('tb', (.7, .95, .8), 6 if on else .05))
        if on: area('tl', (0, y, 2.7), (0, y, 0), 45, (.7, .95, .85), 1.0)
    for k in range(3): box('pipe', (-1.1, L_ / 2, 2.5 - k * .12), (.06, L_, .06), M('pipem', (.3, .3, .32), .4, .6))
    box('cart', (.8, 8, .4), (.5, .9, .8), M('cartm', (.15, .25, .45), .5))
    if guard_y is not None: guard((0.15, guard_y, 0), rotz=0, arms={'arm_l': (20, 0, -10), 'arm_r': (-20, 0, 10)})
def cam_body(c):
    blk = M('camb', (.85, .85, .83), .4)
    rod('brk', (c[0], c[1] - .25, c[2] + .05), (c[0], c[1], c[2] + .05), .02, M('brkm', (.2, .2, .2), .4, .6))
    box('housing', (c[0], c[1] + .1, c[2]), (.14, .3, .12), blk, .02, rot=(math.radians(-20), 0, 0))
    cyl('lens', (c[0], c[1] + .26, c[2] - .06), .045, .04, M('lensm', (.01, .01, .02), .05), rot=(math.radians(70), 0, 0))
    box('led', (c[0] + .05, c[1] + .25, c[2] - .02), (.015, .01, .015), kit.mat_emit('led', (1, .05, .02), 20))

# ------------------------------------------------------------------ exterior: the dead mall in the rain
def exterior():
    mats(); flat_world((.008, .012, .025), 1.0)
    asph = bpy.data.materials.new('asph'); nt, N, L = kit.nodes(asph); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.03, .03, .035, 1)
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .4; L.new(tc.outputs['Object'], nz.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .45; mr.inputs['From Max'].default_value = .55; mr.inputs['To Min'].default_value = .03; mr.inputs['To Max'].default_value = .5
    L.new(nz.outputs['Fac'], mr.inputs[0]); L.new(mr.outputs[0], bs.inputs['Roughness']); L.new(bs.outputs[0], o.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, 0)); bpy.context.object.data.materials.append(asph)
    for k in range(8): box('line', (-14 + k * 4, -6, .005), (.12, 5, .01), M('paint', (.55, .55, .5), .6))
    facade = M('fac', (.35, .33, .3), .8); dark = M('dark', (.02, .02, .025), .3)
    box('mall', (0, 10, 4), (44, 16, 8), facade)
    box('ent', (0, 1.9, 2.0), (8, .1, 4), glass('entg', (.4, .45, .5), .05)); box('entin', (0, 2.6, 2.0), (8, .1, 4), dark)
    box('canopy', (0, .6, 4.3), (10, 3, .3), M('can', (.15, .15, .16), .5))
    box('signbg', (0, 1.9, 6.4), (16, .3, 1.6), M('sbg', (.1, .1, .11), .5))
    for j in range(9): box('gl', (-6 + j * 1.5, 1.72, 6.4), (1.0, .02, 1.1), M('gst', (.2, .2, .21), .7))     # the sign's letters are gone
    for k in range(10): box('w', (-19 + k * 4.2, 1.95, 2.2), (2.0, .05, 2.2), dark)
    box('litwin', (16, 1.95, 2.2), (1.6, .05, 1.2), kit.mat_emit('lit', (.55, .72, 1), 4)); area('litl', (16, 1.0, 2.2), (16, -3, 0), 40, (.55, .72, 1), 1.5)
    iron = M('iron', (.05, .05, .06), .4, .6)
    for k, (x, y, on) in enumerate(((-12, -10, False), (0, -12, True), (12, -10, False), (-6, -22, False), (8, -24, False))):
        rod('pole', (x, y, 0), (x, y, 7), .1, iron); box('head', (x, y + .4, 7), (.5, 1.0, .2), iron)
        if on: box('bulb', (x, y + .4, 6.88), (.4, .8, .02), kit.mat_emit('sod', (1, .55, .2), 25)); spot('sodium', (x, y + .4, 6.8), (x, y + 1, 0), 2500, (1, .55, .22), 80, .6, .3)
    cyl('cart', (5, -6, .4), .3, .8, M('cartm', (.5, .5, .52), .3, 1.0))
    area('sky', (0, 40, 30), (0, 0, 0), 600, (.35, .45, .8), 30)
    area('facfill', (0, -15, 9), (0, 2, 4), 900, (.4, .5, .85), 12)
    spot('sodium2', (-12, -9.6, 6.8), (-12, -8, 0), 1800, (1, .55, .22), 80, .6, .3); box('bulb2', (-12, -9.6, 6.88), (.4, .8, .02), kit.mat_emit('sod2', (1, .55, .2), 25))
    haze(.015, (0, -5, 4), (40, 30, 4.5), (.75, .8, 1))

# ------------------------------------------------------------------ plates
def save_quads():
    c = sc.camera; out = {}
    bpy.context.view_layer.update()
    for nm, corners in MONS:
        out[nm] = [[round(v.x, 4), round(1 - v.y, 4)] for v in (world_to_camera_view(sc, c, p) for p in corners)]
    json.dump(out, open(f'{OUT}/{name}.json', 'w'))
CCTV_LENS = 13
def plate():
    seated = dict(loc=(0, .05, .16), rotz=180, seated=True, arms={'arm_l': (-60, 0, -10), 'arm_r': (-60, 0, 10)})
    if name == 'office_back':      # over the guard's shoulder at the monitor wall (+ the 17th on the desk)
        office(kai=dict(seated))
        cam((.6, -1.05, 1.62), (.05, MON_Y, 1.32), 21, 4.0)
    elif name == 'office_wide':    # wider: the whole wall, the guard small at the desk
        office(kai=dict(seated))
        cam((.4, -1.95, 1.9), (0, MON_Y, 1.35), 20, 8)
    elif name == 'office_empty':   # the chair turned away, nobody there (= what screen 17 might show)
        office(kai=None, chair_turned=True)
        cam((-.55, -1.05, 1.55), (.05, MON_Y, 1.45), 26, 4.0)
    elif name.startswith('kai_'):  # the guard's face lit by the monitors (camera in front of the wall)
        ex = {'kai_n': 'neutral', 'kai_w': 'worried', 'kai_s': 'scared', 'kai_sur': 'surprised', 'kai_hand': 'worried'}[name]
        arms = {'arm_l': (-60, 0, -10), 'arm_r': (-20, -140, 0) if name == 'kai_hand' else (-60, 0, 10)}
        office(kai=dict(loc=(0, .05, .16), rotz=180, seated=True, expr=ex, arms=arms))
        cam((.18, .98, 1.3), (0, .0, 1.16), 30, 2.4) if name != 'kai_hand' else cam((.25, 1.05, 1.45), (-.05, .0, 1.25), 20, 4)
    elif name == 'radio':          # macro on the radio in its charger, monitors soft behind
        office(kai=dict(seated))
        cam((.24, .12, .92), (.42, .62, .76), 42, 2.0)
    elif name == 'door_cam':       # low angle: the office door from the corridor and the CCTV camera above it
        service()
        cam((.35, 2.6, 1.2), (0, .2, 2.2), 30, 4)
    elif name == 'ext':
        exterior(); cam((-8, -19, 1.7), (1, 3, 4.0), 22, 8)
    # ---- CCTV feeds (high corner, very wide)
    elif name == 'cine_mall':      # cinematic: low in the dead corridor, moonlight through the skylights
        mall(haze_k=1.6); cam((1.4, 1.5, 1.2), (-.3, 30, 2.6), 22, 8)
    elif name == 'cine_esc':       # cinematic: low on the stopped escalator
        mall(haze_k=1.4); cam((1.6, 10.8, .55), (0, 18, 3.0), 24, 5.6)
    elif name == 'f_atrium':
        mall(); cam((-5.4, 6, 5.6), (1, 20, 1.5), CCTV_LENS)
    elif name.startswith('f_esc'):
        mall(esc_phase=int(name[-1]) / 3); cam((4.8, 9.5, 5.2), (0, 16.5, 1.5), 16)
    elif name in ('f_fdry', 'f_fon'):
        mall(fountain_on=(name == 'f_fon')); cam((-4.5, 30.5, 4.0), (0, 36, .5), 16)
    elif name == 'f_corr':
        mall(); cam((5.2, 1.0, 5.6), (-1, 16, 1.0), CCTV_LENS)
    elif name == 'f_corr2':
        mall(); cam((-5.2, 44, 5.6), (1, 26, 1.0), CCTV_LENS)
    elif name == 'f_food':
        mall(); cam((5.0, 37, 4.8), (-1, 43, .5), 14)
    elif name in ('f_clean_back', 'f_clean_turn'):
        mall(cleaner_at=(1.5, 11.5, 0), cleaner_turn=(name == 'f_clean_turn')); cam((-5.0, .5, 4.8), (1.5, 11.5, .9), 38)
    elif name in ('f_hall17', 'f_hall17_hand', 'f_hall17_empty'):
        hall17(kai=(name != 'f_hall17_empty'), arm_up=(name == 'f_hall17_hand')); cam((1.25, .3, 2.75), (0, 13.0, 1.1), 34)
    elif name in ('f_svc', 'f_svc3', 'f_svc2'):
        service(guard_y={'f_svc': None, 'f_svc3': 7.0, 'f_svc2': 3.2}[name]); cam((.95, 15.5, 2.65), (0, 2, .8), 15)
    elif name == 'f_park':
        exterior(); cam((14, -2, 6.5), (-2, -16, 0), 14)
    else: raise SystemExit('unknown plate ' + name)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
if MONS: save_quads()
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath, round(time.time() - _t0, 1), 's')
