"""Mystery Short: "Four drivers on the mountain. Five answered." (original fiction). One Cycles still per plate, animated in 2D by roll_anim.py.
python3 roll_plate.py <plate> [res_scale]  -> roll/plates/<plate>.png
Sets: a ski lodge at night in a blizzard (A-frame lodge with lit windows, the ski slope, chairlift towers + chairs up the lift
line, snow-loaded pines, mountains), red snowcats with light bars and amber beacons, the radio room inside the lodge (base radio
with a caller-ID display, desk mic, roll-call clipboard, lamp, wood walls, trail-map board, skis, frosted window), the lodge door
with a frosted pane. Cast: Kai as the night radio operator, Leo as snowcat driver two."""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/roll/plates'; os.makedirs(OUT, exist_ok=True)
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
_SN = {}
def snowm():
    if 'm' not in _SN: _SN['m'] = M('snow', (.9, .93, 1.0), .6)
    return _SN['m']
def wetm():
    if 'w' not in _SN: _SN['w'] = M('wet', (.12, .13, .15), .02, 0, 1.0)
    return _SN['w']

# ------------------------------------------------------------------ layout (metres). store front wall at y=2 (windows), store x -7..1, y 2..8.
# canopy centre (0,-4); pumps 1,2,3 at x=-3.5,0,3.5, y=-4 (pump 3 = right). highway along x at y=-11; pass road climbs east from the gate at x=14.
P3 = (3.5, -4.0)
def pine(x, y, h, r=None):
    rng = random.Random(int(x * 13 + y * 7)); r = r or h * .32

# ------------------------------------------------------------------ layout (metres). lodge front faces -y at y=0, x -9..3. slope rises in +y from y=8.
TAN = math.tan(math.radians(22))
def slope_z(y): return max(0.0, (y - 8) * TAN)
LX = 9.0   # lift line x
def pine(x, y, h, r=None):
    z0 = slope_z(y); rng = random.Random(int(x * 13 + y * 7)); r = r or h * .32
    rod('ptrunk', (x, y, z0), (x, y, z0 + h * .25), h * .03, M('bark', (.08, .05, .03), .8), 8)
    for k in range(4):
        z = z0 + h * (.18 + k * .2); rr = r * (1 - k * .22)
        bpy.ops.mesh.primitive_cone_add(radius1=rr, radius2=0, depth=h * .38, location=(x, y, z + h * .17), vertices=10)
        o = bpy.context.object; o.data.materials.append(M('needles', (.02, .07, .04), .8)); o.rotation_euler.z = rng.random() * 3
        bpy.ops.mesh.primitive_cone_add(radius1=rr * .93, radius2=0, depth=h * .3, location=(x, y, z + h * .23), vertices=10)
        s = bpy.context.object; s.data.materials.append(snowm()); s.rotation_euler.z = rng.random() * 3; s.scale = (1, 1, .9)
def mountains():
    for k, (x, y, r, h) in enumerate(((40, 150, 55, 95), (-40, 170, 60, 100), (100, 140, 55, 80), (-110, 130, 50, 70))):
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0, depth=h, location=(x, y, h / 2 - 2), vertices=7)
        o = bpy.context.object; o.data.materials.append(M('mtn', (.55, .6, .7), .8)); o.rotation_euler.z = k
def terrain_snow():
    box('flat', (0, -20, -.05), (300, 56, .1), snowm())
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.scale = (300, 140 / math.cos(math.radians(22)), 1)
    o.rotation_euler.x = math.radians(22); o.location = (0, 8 + 70, 70 * TAN); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(snowm())
    r = random.Random(4)
    for k in range(30):   # groomed corduroy stripes + drifts on the slope
        y = 10 + k * 3.2; box('cord', (LX - 7, y, slope_z(y) + .02), (9, .25, .02), M('cordm', (.78, .82, .92), .7), rot=(math.radians(22), 0, 0))
    for k in range(25):
        x = r.uniform(-30, 30); y = r.uniform(-14, -4); sph('drift', (x, y, 0), r.uniform(.5, 1.2), snowm(), (2.2, 1.2, .5))
def lodge(lit=True):
    """an A-frame ski lodge: steep snowy roof, big triangular glass front glowing warm, a deck, a door with a lamp"""
    wood = M('logw', (.28, .15, .07), .7); dk = M('lodk', (.08, .05, .03), .6); gl = kit.mat_emit('lwin', (1, .72, .38), 4.5 if lit else .2)
    import bmesh
    me = bpy.data.meshes.new('aframe'); o = kit.link(bpy.data.objects.new('aframe', me)); bm = bmesh.new()
    for (x0, x1) in ((-9, 3),):
        a = bm.verts.new((x0, 0, 0)); b = bm.verts.new((x1, 0, 0)); c = bm.verts.new(((x0 + x1) / 2, 0, 9))
        a2 = bm.verts.new((x0, 10, 0)); b2 = bm.verts.new((x1, 10, 0)); c2 = bm.verts.new(((x0 + x1) / 2, 10, 9))
        bm.faces.new((a, b, c)); bm.faces.new((a2, c2, b2)); bm.faces.new((a, c, c2, a2)); bm.faces.new((b, b2, c2, c))
    bm.to_mesh(me); bm.free(); o.data.materials.append(wood)
    for sx, ang in ((-1, 1), (1, -1)):   # snow on the roof planes
        box('roofsnow', (-3 + sx * 3.2, 5, 4.6), (.35, 10.6, 10.4), snowm(), .1, rot=(0, math.radians(-sx * 33.7), 0))
    for k, (x, z, w, h) in enumerate(((-3, 1.6, 4.6, 3.0), (-3, 4.9, 3.2, 2.6), (-3, 7.2, 1.4, 1.2))):
        box('lwin', (x, -.03, z), (w, .05, h), gl)
        for j in range(1, 4): box('lmul', (x - w / 2 + j * w / 4, -.06, z), (.08, .06, h), dk)
        box('lmulh', (x, -.06, z), (w, .06, .08), dk)
    box('deck', (-3, -1.6, .35), (13, 3.2, .2), wood); box('decksnow', (-3, -1.6, .5), (12.6, 3, .12), snowm(), .04)
    for x in (-9.2, 3.2): box('rail', (x, -1.6, .9), (.1, 3.2, .1), dk)
    box('rail2', (-3, -3.15, .9), (12.6, .1, .1), dk)
    box('door', (1.6, -.04, 1.3), (1.1, .1, 2.1), M('doorm', (.35, .12, .06), .5)); box('dpane', (1.6, -.1, 1.75), (.5, .04, .5), gl)
    sph('dlamp', (2.4, -.15, 2.6), .14, kit.mat_emit('dl', (1, .8, .5), 30)); point('dlampl', (2.4, -.6, 2.6), 120, (1, .75, .45), .1)
    area('spill', (-3, -1.5, 3), (-3, -10, 0), 1500 if lit else 0, (1, .75, .45), 8, 3)
    box('chimney', (-1, 7, 8), (.8, .8, 3), M('stone', (.35, .33, .32), .8)); sph('smoke', (-1, 7, 10.2), .8, M('smk', (.5, .5, .55), .9), (1, 1, 1.4))
    # skis + rack, a lamp post with a sign
    for k in range(6): box('ski', (-8.5 + k * .3, -3.6, .9), (.08, .05, 1.8), M(f'ski{k%3}', [(.8, .1, .1), (.1, .3, .8), (.9, .8, .1)][k % 3], .3), rot=(math.radians(8), 0, 0))
    box('rackb', (-7.75, -3.55, .5), (2.2, .15, .1), dk)
def tower(y, h=7.5, chairs=True):
    z0 = slope_z(y); steel = M('steel', (.4, .42, .45), .35, .8)
    rod('tpole', (LX, y, z0), (LX, y, z0 + h), .22, steel, 12); box('tarm', (LX, y, z0 + h), (4.6, .3, .3), steel)
    for sx in (-1, 1):
        box('sheave', (LX + sx * 2.1, y, z0 + h - .25), (.3, 1.2, .3), M('shv', (.1, .1, .1), .4))
    return z0 + h - .35
def lift_line(n=7, chairs=True):
    steel = M('cable', (.05, .05, .05), .4); tops = []
    for k in range(n):
        y = 4 + k * 13; tops.append((y, tower(y)))
    for sx in (-1, 1):
        for (y0, z0), (y1, z1) in zip(tops, tops[1:]): rod('cable', (LX + sx * 2.1, y0, z0), (LX + sx * 2.1, y1, z1), .025, steel, 6)
    if chairs:
        for (y0, z0), (y1, z1) in zip(tops, tops[1:]):
            for f in (.33, .66):
                for sx in (-1, 1):
                    y = y0 + (y1 - y0) * f; z = z0 + (z1 - z0) * f; x = LX + sx * 2.1
                    rod('hanger', (x, y, z), (x, y, z - 1.6), .03, M('steel', (.4, .42, .45), .35, .8), 6)
                    box('seat', (x, y, z - 1.7), (1.6, .5, .08), M('seatm', (.15, .2, .35), .5)); box('back', (x, y + .25, z - 1.35), (1.6, .06, .6), M('seatm', (.15, .2, .35), .5))
                    box('seatsnow', (x, y, z - 1.62), (1.5, .45, .08), snowm(), .03)
SC_RED = (.6, .04, .03)
def snowcat(loc, rotz=0.0, num=1, lights=True, cab_light=False, driver=None, beacon=True):
    """a snow-grooming snowcat: wide rubber tracks, red body, glass cab, front blade, roof light bar, amber beacon, rear tiller"""
    root = kit.link(bpy.data.objects.new('cat', None)); root.location = loc; root.rotation_euler.z = rotz
    def P(o): o.parent = root; return o
    red = M('catred', SC_RED, .35, 0, .7); dk = M('catdk', (.025, .025, .028), .6); steel = M('catst', (.5, .5, .52), .3, .9)
    for sx in (-1, 1):   # tracks: long rounded slabs with tread bars
        P(box('track', (sx * 1.85, 0, .55), (1.3, 5.0, 1.1), dk, .35))
        for k in range(14): P(box('tread', (sx * 1.85, -2.2 + k * .34, 1.12), (1.32, .1, .05), M('tr', (.08, .08, .09), .5)))
        for k in range(4): P(cyl('bogie', (sx * 2.52, -1.6 + k * 1.05, .5), .32, .06, steel, rot=(0, math.pi / 2, 0)))
    P(box('chassis', (0, 0, 1.35), (2.6, 4.6, .7), red, .08)); P(box('hoodc', (0, -1.5, 1.85), (2.4, 1.6, .5), red, .1))
    P(box('cab', (0, .3, 2.55), (2.3, 2.0, 1.7), red, .1))
    win = glass('cabgl', (.9, .9, .85), .02) if cab_light else M('cabg', (.03, .05, .07), .05, 0, 1.0)
    P(box('wsh', (0, -.71, 2.7), (2.05, .05, 1.1), win)); P(box('cwl', (-1.16, .3, 2.7), (.05, 1.7, 1.1), win)); P(box('cwr', (1.16, .3, 2.7), (.05, 1.7, 1.1), win))
    if cab_light: pl = point('cabp', (0, .6, 3.1), 60, (1, .75, .45), .15); pl.parent = root
    P(box('roofc', (0, .3, 3.44), (2.4, 2.1, .12), M('roofk', (.9, .9, .9), .4))); P(box('roofsn', (0, .3, 3.55), (2.2, 1.9, .15), snowm(), .06))
    P(box('blade', (0, -3.3, .9), (4.6, .35, 1.4), M('bladem', (.85, .85, .82), .35, .5), .05)); P(box('bladesnow', (0, -3.6, .45), (4.4, .6, .7), snowm(), .2))
    for sx in (-.9, .9): P(rod('arm', (sx, -2.4, 1.2), (sx, -3.1, 1.0), .1, steel))
    P(box('tiller', (0, 3.2, .6), (4.2, 1.0, .5), dk, .1)); P(box('finisher', (0, 3.9, .25), (4.4, .6, .1), M('fin', (.3, .3, .3), .5)))
    for sx in (-1, 1):
        t = text3d(str(num), (sx * 1.18, .3, 2.2), .55, M('numw', (.95, .95, .95), .4), rot=(math.pi / 2, 0, sx * math.pi / 2)); t.parent = root
    hm = kit.mat_emit('cathead', (1, .95, .85), 40) if lights else M('catheadoff', (.7, .7, .7), .2)
    P(box('lbar', (0, -.7, 3.42), (2.2, .15, .14), dk))
    for k in range(4): P(box('lamp', (-.8 + k * .53, -.8, 3.42), (.3, .05, .12), hm))
    for sx in (-1, 1): P(box('lampl', (sx * .9, -2.3, 2.05), (.35, .05, .2), hm))
    if beacon: P(sph('beacon', (.9, .9, 3.66), .14, kit.mat_emit('amb', (1, .45, .02), 80)))
    if lights:
        gx, gy = math.sin(rotz), -math.cos(rotz)
        s = spot('cbeam', (loc[0] + gx * 2.6, loc[1] + gy * 2.6, loc[2] + 2.8), (loc[0] + gx * 16, loc[1] + gy * 16, loc[2] - 2), 6000, (1, .93, .82), 50, .4, .2)
    if driver:
        root2, parts = kit.character(driver, loc=(0, 0, 0), height=1.5); root2.parent = root; root2.location = (-.45, .5, 1.5)
    return root
def night_world(): flat_world((.006, .008, .02), 1.0)
def moon_light():
    area('moon', (-30, -60, 70), (0, 20, 0), 3500, (.42, .52, .9), 40); area('skyglow', (0, 120, 40), (0, 20, 0), 4000, (.25, .3, .55), 80)
def exterior(cats=(), lit=True, haze_d=.002):
    night_world(); terrain_snow(); lodge(lit); mountains(); lift_line()
    for (x, y, h) in ((-14, 3, 8), (-16, 9, 10), (-12, 12, 7), (-20, -2, 9), (16, 2, 8), (19, 10, 9), (15, 18, 8), (22, 26, 10), (-15, 22, 9), (-18, 34, 10), (17, 40, 9), (-12, 46, 8), (20, 55, 10), (-16, 60, 9), (14, 70, 9)): pine(x, y, h)
    rod('pole', (-11, -6, 0), (-11, -6, 5.5), .08, M('iron', (.03, .03, .03), .4)); box('na', (-11, -6.4, 5.5), (.4, .7, .1), kit.mat_emit('na', (1, .62, .25), 25))
    spot('nas', (-11, -6.6, 5.3), (-10, -9, 0), 1800, (1, .6, .28), 80, .7, .3)
    moon_light(); haze(haze_d, (0, 20, 10), (80, 80, 12), (.75, .8, 1))
    for c in cats: snowcat(**c)

# ------------------------------------------------------------------ the radio room: desk along x at y=DY, Kai behind it facing -y; window behind Kai (y=DY+1.4)
DY = 2.0
def operator(loc, rotz=0.0, expr='neutral', arms=None, h=1.7):
    root, parts = kit.character('kai', loc=loc, height=h); root.rotation_euler.z = math.radians(rotz)
    parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(expr)
    jk = (.06, .14, .22)
    for n_ in parts['body'].data.materials[0].node_tree.nodes:
        if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Base Color'].default_value = (*jk, 1); n_.inputs['Roughness'].default_value = .7
        if n_.type == 'MIX_RGB': n_.inputs[1].default_value = (*jk, 1); n_.inputs[2].default_value = (*jk, 1)
    def P(o): o.parent = root; return o
    P(box('collar', (0, 0, .58), (.27, .27, .05), M('fleece', (.55, .42, .25), .9), .02))
    P(sph('beanie', (0, .0, .93), .205, M('beaniem', (.7, .35, .05), .9), (1, 1, .75))); P(cyl('cuff', (0, 0, .9), .21, .07, M('beaniec', (.6, .3, .05), .9)))
    for limb, r in (arms or {}).items(): parts[limb].rotation_euler = tuple(math.radians(a) for a in r)
    return root, parts
def radio_set(x, y, z, disp='CH 1', tx=True):
    """base-station radio: black box, amber caller-ID display, red TX LED, knobs, speaker grille; desk mic beside it"""
    body = M('rbody', (.06, .06, .065), .4); box('rbox', (x, y, z + .11), (.62, .36, .22), body, .015)
    box('rface', (x, y - .182, z + .11), (.6, .01, .2), M('rface', (.12, .12, .13), .35))
    box('disp', (x - .1, y - .19, z + .14), (.26, .01, .08), kit.mat_emit('amberlcd', (1, .42, .04), .9))
    t = text3d(disp, (x - .1, y - .197, z + .14), .058, M('lcdtxt', (.03, .015, 0), .5), rot=(math.pi / 2, 0, 0), extrude=.001)
    box('led', (x + .06, y - .19, z + .17), (.018, .01, .018), kit.mat_emit('txled', (1, .08, .03), 60 if tx else .5))
    for j in range(2): cyl('rknob', (x + .14 + j * .09, y - .19, z + .09), .028, .025, M('knm', (.6, .6, .6), .3, 1.0), rot=(math.pi / 2, 0, 0))
    for k in range(5): box('grill', (x - .1, y - .19, z + .05 + k * .0), (.26, .01, .004), M('gr', (.02, .02, .02), .5)) if False else None
    for r in range(3):
        for k in range(10): cyl('ghole', (x - .21 + k * .025, y - .188, z + .045 + r * .022), .006, .004, M('gh', (0, 0, 0), .5), rot=(math.pi / 2, 0, 0), verts=8)
    # desk mic
    cyl('mbase', (x + .5, y - .05, z + .015), .07, .03, body); rod('mstem', (x + .5, y - .05, z + .03), (x + .5, y - .1, z + .26), .012, M('chr', (.7, .7, .7), .2, 1.0))
    sph('mhead', (x + .5, y - .12, z + .3), .045, M('mgrill', (.15, .15, .15), .3, .8), (1, 1.5, 1))
    rod('ant', (x + .25, y + .1, z + .22), (x + .25, y + .1, z + .7), .006, M('ant', (.6, .6, .6), .3, 1.0))
def clipboard(x, y, z):
    box('cb', (x, y, z + .005), (.26, .36, .01), M('cbm', (.45, .3, .15), .6)); box('cbp', (x, y - .01, z + .012), (.23, .31, .003), M('cbpap', (.9, .9, .86), .7))
    box('clip', (x, y + .16, z + .02), (.1, .04, .02), M('clipm', (.7, .7, .7), .3, 1.0))
    for k in range(5): box('cbl', (x, y + .08 - k * .05, z + .0145), (.18, .006, .001), M('ink', (.2, .25, .5), .6))
def radio_room(kai=None, window=True, lamp=True):
    night_world()
    wood = M('pine', (.42, .25, .12), .55); dk = M('pinedk', (.18, .1, .05), .6)
    box('floor', (0, 2, 0), (8, 8, .02), M('planks', (.3, .18, .09), .5))
    box('wback', (0, DY + 1.5, 1.6), (8, .2, 3.2), wood)
    for k in range(9): box('logline', (0, DY + 1.39, .2 + k * .36), (8, .04, .05), dk)
    box('wl', (-3, 2, 1.6), (.2, 8, 3.2), wood); box('wr', (3, 2, 1.6), (.2, 8, 3.2), wood)
    if window:   # a window behind Kai onto the snow + night
        box('wframe', (.9, DY + 1.38, 1.7), (1.6, .08, 1.3), dk); box('wglass', (.9, DY + 1.36, 1.7), (1.45, .02, 1.15), kit.mat_emit('night', (.12, .18, .35), 1.2))
        box('wmul', (.9, DY + 1.34, 1.7), (.05, .03, 1.15), dk); box('wmulh', (.9, DY + 1.34, 1.7), (1.45, .03, .05), dk)
        box('frostb', (.9, DY + 1.35, 1.17), (1.45, .02, .1), M('frost', (.85, .9, 1), .6))
    # desk + things
    box('desk', (0, DY, .74), (2.6, .9, .06), M('deskm', (.35, .2, .1), .35, 0, .4)); box('deskfront', (0, DY - .42, .37), (2.6, .05, .74), dk)
    radio_set(-.35, DY - .05, .77, os.environ.get('DISP', 'CH 1'), tx=True)
    clipboard(.55, DY - .15, .77); rod('pen', (.5, DY - .3, .79), (.68, DY - .22, .79), .006, M('penm', (.02, .02, .02), .3))
    cyl('mug', (.95, DY + .05, .82), .05, .12, M('mugm', (.75, .12, .08), .4)); box('flash', (-1.0, DY + .1, .8), (.25, .06, .06), M('fl', (.8, .6, .05), .4))
    if lamp:
        rod('lstem', (-1.0, DY + .25, .77), (-.95, DY + .1, 1.25), .01, M('lam', (.05, .05, .05), .4))
        bpy.ops.mesh.primitive_cone_add(radius1=.13, radius2=.05, depth=.15, location=(-.9, DY + .02, 1.25)); s = bpy.context.object; s.data.materials.append(M('shade', (.1, .3, .15), .4)); s.rotation_euler.x = math.radians(-30)
        point('desklamp', (-.85, DY - .05, 1.15), 45, (1, .68, .32), .08)
    # trail map board + skis + a coat hook on the walls
    box('map', (-1.7, DY + 1.38, 1.9), (1.3, .03, .9), M('mapm', (.85, .88, .92), .7))
    for k, (cx, cz, col) in enumerate(((-2.0, 2.1, (.1, .6, .2)), (-1.6, 1.8, (.1, .3, .8)), (-1.4, 2.05, (.05, .05, .05)), (-1.9, 1.7, (.1, .3, .8)))):
        rod('run', (cx, DY + 1.36, cz - .25), (cx + .15, DY + 1.36, cz + .2), .012, M(f'run{k}', col, .5), 6)
    for k in range(3): box('wski', (2.2 + k * .2, DY + 1.35, 1.3), (.09, .04, 1.7), M(f'wski{k}', [(.8, .1, .1), (.95, .95, .95), (.1, .3, .8)][k], .3))
    box('heater', (2.4, DY + 1.3, .35), (.8, .1, .5), M('heat', (.6, .6, .6), .4))
    area('fill', (0, -2.5, 2.2), (0, DY, 1.2), 70, (.55, .65, 1.0), 2.5)   # cool fill from the room
    area('rim', (2.0, DY + 1.2, 2.3), (0, DY + .6, 1.2), 50, (.6, .7, 1.0), 1)
    if kai: operator(**kai)
    haze(.008, (0, 2, 1.5), (3, 3, 1.5), (1, .95, .9))
def KAI(expr='neutral', arms=None): return dict(loc=(0.05, DY + .65, .25), rotz=0, expr=expr, arms=arms or {'arm_l': (-60, 0, -20), 'arm_r': (-55, 0, 25)})
# ------------------------------------------------------------------ the lodge door from inside: frosted pane glowing cold
def door_room():
    night_world(); wood = M('pine', (.42, .25, .12), .55); dk = M('pinedk', (.18, .1, .05), .6)
    box('floor', (0, 0, 0), (6, 6, .02), M('planks', (.3, .18, .09), .5))
    box('wall', (0, 1.0, 1.6), (6, .2, 3.2), wood)
    for k in range(9): box('logline', (0, .89, .2 + k * .36), (6, .04, .05), dk)
    box('door', (0, .86, 1.1), (1.0, .08, 2.2), M('doorm', (.35, .14, .06), .45)); box('dframe', (0, .9, 1.1), (1.25, .06, 2.4), dk)
    for z in (.55, 1.0): box('dpanel', (0, .81, z), (.7, .02, .3), M('dpm', (.3, .12, .05), .5))
    box('pane', (0, .81, 1.7), (.55, .03, .55), kit.mat_emit('frostp', (.55, .68, 1.0), 14.0)); box('pfr', (0, .83, 1.7), (.62, .02, .62), dk)
    sph('knob', (.38, .78, 1.05), .045, M('brass', (.8, .6, .2), .25, 1.0)); box('bolt', (.38, .79, 1.4), (.12, .03, .05), M('brass', (.8, .6, .2), .25, 1.0))
    box('mat', (0, .2, .015), (1.2, .7, .01), M('matm', (.25, .08, .06), .9))
    for k in range(3): box('coat', (-1.3 + k * .3, .82, 1.6), (.25, .12, .8), M(f'coat{k}', [(.1, .2, .5), (.6, .1, .05), (.15, .3, .15)][k], .8), .05)
    for k in range(2): box('boot', (1.2 + k * .3, .6, .15), (.2, .35, .3), M('bootm', (.1, .07, .05), .7), .05)
    point('hall', (-.6, -1.5, 2.4), 60, (1, .7, .35), .2); area('dfill', (0, -3, 1.8), (0, .9, 1.4), 40, (.5, .6, 1), 2)
    haze(.01, (0, 0, 1.5), (2.5, 2, 1.5), (1, .95, .9))

def plate():
    if name == 'hook':          # extreme close-up of the radio's caller-ID display: UNIT 5, TX LED blazing
        os.environ['DISP'] = 'UNIT 5'; radio_room(kai=None); cam((-.36, DY - .8, .97), (-.42, DY - .19, .91), 50, 1.6, .6)
    elif name == 'radio':       # the radio + mic + clipboard on the desk, lamp light
        os.environ.setdefault('DISP', 'CH 1'); radio_room(kai=KAI()); cam((-.3, DY - 1.3, 1.06), (-.38, DY - .1, .92), 35, 2.8, 1.2)
    elif name == 'desk_wide':   # Kai at the radio desk, window onto the snow behind him
        radio_room(kai=KAI()); cam((-1.4, DY - 3.0, 1.6), (0, DY + .3, 1.1), 24, 5, 3.1)
    elif name in ('kai_n', 'kai_w', 'kai_s', 'kai_sur'):
        ex = {'kai_n': 'neutral', 'kai_w': 'worried', 'kai_s': 'scared', 'kai_sur': 'surprised'}[name]
        radio_room(kai=KAI(ex)); cam((.15, DY - .9, 1.55), (.05, DY + .65, 1.5), 35, 2.2, 1.55)
    elif name == 'ext_wide':    # the lodge in the blizzard, the lift line climbing, snowcat lights high on the slope
        cats = [dict(loc=(LX - 8, 30, slope_z(30)), rotz=math.radians(-20), num=1), dict(loc=(LX + 6, 52, slope_z(52)), rotz=math.radians(15), num=3)]
        exterior(cats=cats); cam((-16, -17, 3.2), (0, 14, 8), 24, 18)
    elif name == 'slope_cats':  # looking up the dark slope: four snowcats, light bars blazing, amber beacons
        cats = [dict(loc=(x, y, slope_z(y)), rotz=math.radians(r), num=n) for (x, y, r, n) in ((2, 24, -8, 1), (7, 38, 10, 2), (0, 54, -12, 3), (6, 72, 6, 4))]
        exterior(cats=cats); cam((5, -4, 2.0), (4, 40, 13), 38, 30)
    elif name == 'cat_ridge':   # snowcat 2 on the ridge in the storm, Leo in the lit cab
        y = 60; cats = [dict(loc=(0, y, slope_z(y)), rotz=math.radians(-28), num=2, cab_light=True, driver='leo')]
        exterior(cats=cats, haze_d=.006); z = slope_z(y); cam((-7.5, y - 9, z + 2.6), (0, y, z + 2.2), 30, 11.5)
    elif name == 'door':        # the lodge door from inside, its frosted pane glowing cold
        door_room(); cam((.25, -2.6, 1.5), (0, .85, 1.45), 30, 3.5)
    elif name == 'lift_fig':    # out the window, up the lift line: a dark figure walking uphill between the towers, no light
        exterior(cats=[], haze_d=.004); y = 30; z = slope_z(y)
        fig = M('figm', (.004, .004, .005), .9)
        rod('figb', (LX - .5, y, z + .3), (LX - .5, y, z + 1.9), .2, fig); sph('figh', (LX - .5, y, z + 2.15), .2, fig, (1, 1, 1.15))
        for sx in (-1, 1): rod('figl', (LX - .5 + sx * .12, y, z), (LX - .5 + sx * .12, y + sx * .25, z + .9), .07, fig); rod('figa', (LX - .5 + sx * .22, y, z + 1.8), (LX - .5 + sx * .3, y, z + .6), .05, fig)
        area('figmoon', (LX - 20, y - 30, z + 30), (LX, y, z), 9000, (.45, .55, 1), 30); cam((LX + 3.5, -3, 2.4), (LX - .5, y, z + 1.4), 40, 34)
    elif name == 'dawn_cats':   # dawn: all four snowcats parked at the base by the lodge, lights off
        cats = [dict(loc=(6 + k * 5.2, -8, 0), rotz=math.radians(180), num=k + 1, lights=False, beacon=False) for k in range(4)]
        exterior(cats=cats, lit=False); w = bpy.data.worlds['w']; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.2, .27, .5, 1)
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = .55
        sun = bpy.data.lights.new('dawn', 'SUN'); sun.energy = 1.6; sun.color = (1, .7, .55); o = kit.link(bpy.data.objects.new('dawn', sun)); o.rotation_euler = (math.radians(80), 0, math.radians(-60))
        cam((2, -24, 2.4), (13, -6, 1.6), 26, 18)
    elif name == 'leo_s':       # Leo at dawn by his snowcat, pale and scared
        cats = [dict(loc=(1.8, -6.5, 0), rotz=math.radians(180), num=2, lights=False, beacon=False)]
        exterior(cats=cats, lit=False); w = bpy.data.worlds['w']; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.25, .35, .6, 1)
        sun = bpy.data.lights.new('dawn', 'SUN'); sun.energy = 1.6; sun.color = (1, .7, .55); o = kit.link(bpy.data.objects.new('dawn', sun)); o.rotation_euler = (math.radians(80), 0, math.radians(-60))
        r, parts = kit.character('leo', loc=(-.6, -9.5, 0), height=1.7); parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index('scared')
        area('lfill', (-1.5, -12, 2.5), (-.6, -9.5, 1.4), 120, (.8, .85, 1), 2)
        cam((-.45, -11.1, 1.55), (-.6, -9.5, 1.45), 35, 2.2, 1.6)
    else: raise SystemExit('unknown plate ' + name)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath, round(time.time() - _t0, 1), 's')
