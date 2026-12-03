"""Mystery Short: "One more car came down than went up." (original fiction). One Cycles still per plate, animated in 2D by pass_anim.py.
python3 pass_plate.py <plate> [res_scale]  -> pass/plates/<plate>.png
Sets: the last gas station below a closed mountain pass in a blizzard (canopy, 3 pumps, store, snowbanks, pines, mountains, the
red-white pass gate), an old green 1970s sedan with round headlights, the store interior (counter, register, receipt printer, CB
radio, log book, shelves, coffee machine, window onto the pumps), and the snow plow on the pass. Cast: Kai as the night clerk."""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/pass/plates'; os.makedirs(OUT, exist_ok=True)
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
    rod('ptrunk', (x, y, 0), (x, y, h * .25), h * .03, M('bark', (.08, .05, .03), .8), 8)
    for k in range(4):
        z = h * (.18 + k * .2); rr = r * (1 - k * .22)
        bpy.ops.mesh.primitive_cone_add(radius1=rr, radius2=0, depth=h * .38, location=(x, y, z + h * .17), vertices=10)
        o = bpy.context.object; o.data.materials.append(M('needles', (.02, .07, .04), .8)); o.rotation_euler.z = rng.random() * 3
        bpy.ops.mesh.primitive_cone_add(radius1=rr * .93, radius2=0, depth=h * .3, location=(x, y, z + h * .23), vertices=10)
        s = bpy.context.object; s.data.materials.append(snowm()); s.rotation_euler.z = rng.random() * 3; s.scale = (1, 1, .9)
def mountains():
    for k, (x, y, r, h) in enumerate(((40, 80, 45, 55), (-30, 95, 55, 62), (90, 60, 50, 48), (5, 120, 70, 80), (-80, 70, 45, 40))):
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0, depth=h, location=(x, y, h / 2 - 2), vertices=7)
        o = bpy.context.object; o.data.materials.append(M('mtn', (.55, .6, .7), .8)); o.rotation_euler.z = k
def pump(x, y, num, lit=True):
    wh = M('pumpw', (.82, .82, .8), .35); rd = M('pumpr', (.55, .05, .04), .4); dk = M('pumpd', (.03, .03, .035), .3)
    box('island', (x, y, .1), (1.4, 2.6, .2), M('conc', (.45, .45, .44), .8), .02)
    box('pbody', (x, y, 1.05), (.7, .5, 1.7), wh, .03); box('pstripe', (x, y, .55), (.72, .52, .25), rd, .01)
    box('ptop', (x, y, 2.05), (.8, .55, .35), rd, .03)
    text3d(str(num), (x, y - .29, 2.05), .26, kit.mat_emit('pnum', (1, 1, 1), 2.5) if lit else wh, rot=(math.pi / 2, 0, 0))
    text3d(str(num), (x, y + .29, 2.05), .26, kit.mat_emit('pnum2', (1, 1, 1), 2.5) if lit else wh, rot=(math.pi / 2, 0, math.pi))
    for sy in (-1, 1):
        box('pdisp', (x, y + sy * .255, 1.45), (.5, .01, .28), dk); box('pdispg', (x, y + sy * .257, 1.45), (.42, .01, .18), kit.mat_emit('lcd', (.25, .9, .45), 1.2 if lit else .05))
        for j in range(3): box('pbtn', (x - .15 + j * .15, y + sy * .257, 1.15), (.08, .01, .06), M('pbt', (.7, .7, .7), .3))
        box('noz', (x + .3, y + sy * .2, 1.1), (.08, .1, .25), dk); rod('hose', (x + .3, y + sy * .2, 1.0), (x + .45, y + sy * .35, .25), .025, dk)
    rod('bollard1', (x - .3, y - 1.15, .2), (x - .3, y - 1.15, 1.1), .07, M('yel', (.9, .65, .05), .4))
    rod('bollard2', (x + .3, y + 1.15, .2), (x + .3, y + 1.15, 1.1), .07, M('yel', (.9, .65, .05), .4))
def canopy():
    cm = M('canw', (.85, .85, .85), .4); rd = M('canr', (.6, .05, .04), .4)
    box('canopy', (0, -4, 5.0), (11.5, 6.5, .6), cm, .03); box('canband', (0, -4, 5.05), (11.6, 6.6, .3), rd)
    box('canopysnow', (0, -4, 5.38), (11.3, 6.3, .16), snowm(), .05)
    for x in (-5.2, 5.2):
        for y in (-2, -6): box('cpost', (x * .63, y, 2.35), (.3, .3, 4.7), cm, .02)
    for x in (-3.5, 0, 3.5):
        for y in (-5.5, -2.5): box('canlamp', (x, y, 4.68), (1.1, .5, .04), kit.mat_emit('canl', (1, .96, .88), 9))
        area('canlight', (x, -4, 4.5), (x, -4, 0), 1100, (1, .93, .82), 2.0)
    text3d('GAS', (-4.2, -7.32, 5.05), .34, kit.mat_emit('gasl', (1, .95, .85), 6))
def store(interior=False):
    wall = M('storew', (.55, .5, .42), .8); trim = M('stt', (.15, .2, .25), .5)
    if not interior:
        box('sback', (-3, 8, 2), (8, .2, 4), wall); box('sl', (-7, 5, 2), (.2, 6, 4), wall); box('sr', (1, 5, 2), (.2, 6, 4), wall)
        box('sroof', (-3, 5, 4.05), (8.4, 6.4, .3), trim); box('sroofsnow', (-3, 5, 4.3), (8.2, 6.2, .25), snowm(), .05)
        box('sfront_lo', (-3, 2, .4), (8, .2, .8), wall); box('sfront_hi', (-3, 2, 3.5), (8, .2, 1), wall)
        for k in range(4): box('swin', (-6.0 + k * 1.95, 2.0, 1.95), (1.8, .1, 2.1), kit.mat_emit('swl', (1, .9, .7), 3.2))
        for k in range(5): box('smull', (-6.95 + k * 1.95, 1.95, 1.95), (.1, .12, 2.1), trim)
        area('storespill', (-3, 1.2, 2.2), (-3, -6, 0), 700, (1, .85, .6), 6, 2)
        box('sign', (-3, 1.85, 3.5), (3.2, .1, .6), kit.mat_emit('signm', (.9, .2, .1), 3)); text3d('LAST GAS', (-3, 1.78, 3.47), .36, kit.mat_emit('signt', (1, .95, .85), 6))
        box('icebox', (.2, 1.5, .6), (1.0, .7, 1.2), M('icem', (.9, .9, .92), .3)); text3d('ICE', (.2, 1.13, .8), .25, M('icet', (.1, .3, .7), .4))
def ground(snowy=True):
    box('ground', (0, 10, -.05), (200, 140, .1), snowm())
    box('apron', (0, -4, .0), (18, 12, .02), snowm())     # wet dark concrete under the canopy
    box('hwy', (0, -11, .0), (200, 5, .03), M('road', (.06, .06, .07), .45))
    for k in range(-20, 20): box('lane', (k * 5, -11, .02), (2.5, .15, .01), M('lanem', (.6, .55, .3), .6))
    r = random.Random(3)
    for k in range(40):   # snowbanks along the edges of the apron and highway
        x = r.uniform(-30, 30); y = r.choice((-8.2, -13.8)) + r.uniform(-.3, .3)
        if (abs(x - 14) < 3 or 1 < x < 10) and y > -10: continue
        sph('bank', (x, y, 0), r.uniform(.6, 1.3), snowm(), (2.2, 1, .55))
    for x in (-9.5, 10.5):
        for k in range(5): sph('bank2', (x + r.uniform(-.5, .5), -6 + k * 2.6, 0), r.uniform(.6, 1.0), snowm(), (1, 1.8, .6))
def pass_road():
    """the pass road climbs east from the gate at (14,-10): a ramped dark ribbon up the slope, with the gate + sign"""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.data.materials.append(M('proad', (.08, .08, .09), .5))
    me = o.data; import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=bm.verts[:]); vs = []
    pts = [(14 + k * 4, -9.5 + k * 3.0 + 3 * math.sin(k * .7), max(0, (k - 1) * 1.6)) for k in range(14)]
    for (x, y, z) in pts: vs.append((bm.verts.new((x, y - 2.6, z)), bm.verts.new((x, y + 2.6, z))))
    for (a0, b0), (a1, b1) in zip(vs, vs[1:]): bm.faces.new((a0, b0, b1, a1))
    bm.to_mesh(me); bm.free()
    for (x, y, z) in pts[2:]:   # snow walls
        sph('pbank', (x, y - 3.2, z), 1.3, snowm(), (1.5, 1, .7)); sph('pbank', (x, y + 3.2, z), 1.3, snowm(), (1.5, 1, .7))
    # the gate: posts + red/white boom across the road, a sign
    gx = 15.5; post = M('gpost', (.3, .3, .32), .5)
    box('gpost', (gx, -12.0, .6), (.35, .35, 1.2), post); box('gpost2', (gx, -6.6, .5), (.3, .3, 1.0), post)
    for k in range(6): box('boom', (gx, -11.6 + k * .85 + .4, 1.0), (.14, .85, .14), M('boomr' if k % 2 else 'boomw', (.75, .04, .03) if k % 2 else (.9, .9, .9), .4))
    box('gsign', (gx - .1, -12.9, 1.8), (.06, 2.4, 1.1), M('signy', (.95, .75, .05), .5)); rod('gsp', (gx, -12.9, 0), (gx, -12.9, 1.3), .05, post)
    t = text3d('PASS', (gx - .15, -12.9, 2.0), .38, M('sinkb', (.02, .02, .02), .5), rot=(math.pi / 2, 0, -math.pi / 2))
    t = text3d('CLOSED', (gx - .15, -12.9, 1.58), .36, M('sinkb2', (.02, .02, .02), .5), rot=(math.pi / 2, 0, -math.pi / 2))
    for dz in (0,): sph('glamp', (gx, -12.0, 1.3), .1, kit.mat_emit('gl', (1, .1, .05), 40)); point('glampl', (gx - .4, -12.0, 1.4), 30, (1, .1, .05), .1)
    return pts
def sedan(loc=(0, 0, 0), rotz=0.0, lights=True, snow=True):
    """an old green 1970s four-door sedan: long hood, boxy cabin, round twin headlights, chrome grille + bumpers, whitewall tires"""
    root = kit.link(bpy.data.objects.new('sedan', None)); root.location = loc; root.rotation_euler.z = rotz
    def P(o): o.parent = root; return o
    paint = M('green', (.02, .09, .035), .3, .1, 1.0); chrome = M('chrome', (.9, .9, .9), .08, 1.0); dk = M('tire', (.015, .015, .015), .7)
    gl = glass('cglass', (.15, .2, .22), .05); fog = M('fogw', (.25, .3, .32), .25, 0, .5)
    P(box('body', (0, 0, .62), (1.95, 5.3, .62), paint, .08))                    # long body: -y = front
    P(box('hood', (0, -1.75, .95), (1.9, 1.75, .06), paint, .03)); P(box('trunk', (0, 2.0, .95), (1.9, 1.2, .06), paint, .03))
    P(box('cabin', (0, .25, 1.28), (1.75, 2.35, .62), paint, .06))
    P(box('wshield', (0, -.95, 1.26), (1.62, .1, .5), fog, rot=(math.radians(-32), 0, 0)))
    P(box('rwin', (0, 1.42, 1.26), (1.62, .1, .48), fog, rot=(math.radians(30), 0, 0)))
    for sx in (-1, 1):
        P(box('swin', (sx * .88, .25, 1.3), (.04, 2.1, .44), fog)); P(box('pillar', (sx * .88, .25, 1.3), (.06, .08, .46), paint))
        P(box('trim', (sx * .985, 0, .72), (.02, 5.1, .05), chrome))
        for y in (-1.65, 1.6):
            w = P(cyl('wheel', (sx * .9, y, .36), .36, .26, dk, rot=(0, math.pi / 2, 0))); P(cyl('ww', (sx * 1.02, y, .36), .24, .02, M('wwall', (.9, .9, .88), .5), rot=(0, math.pi / 2, 0)))
            P(cyl('hub', (sx * 1.04, y, .36), .13, .02, chrome, rot=(0, math.pi / 2, 0)))
        P(box('handle', (sx * .99, -.2, .88), (.02, .2, .04), chrome)); P(box('handle2', (sx * .99, .8, .88), (.02, .2, .04), chrome))
    P(box('grille', (0, -2.66, .7), (1.2, .04, .32), chrome))
    for k in range(7): P(box('gbar', (-.45 + k * .15, -2.68, .7), (.03, .02, .3), M('gbk', (.05, .05, .05), .4)))
    P(box('fbump', (0, -2.72, .42), (2.0, .14, .14), chrome, .04)); P(box('rbump', (0, 2.72, .42), (2.0, .14, .14), chrome, .04))
    hm = kit.mat_emit('head', (1, .93, .75), 22) if lights else M('headoff', (.8, .8, .75), .1)
    for sx in (-1, 1):
        for dx in (.55, .78):
            P(cyl('hring', (sx * dx, -2.67, .72), .1, .05, chrome, rot=(math.pi / 2, 0, 0))); P(sph('hlamp', (sx * dx, -2.69, .72), .085, hm, (1, .4, 1)))
        P(box('tail', (sx * .75, 2.68, .7), (.3, .03, .18), kit.mat_emit('tailm', (1, .05, .02), 6 if lights else .3)))
    P(box('plate', (0, 2.7, .52), (.5, .02, .2), M('platem', (.85, .8, .55), .5)))
    if lights:
        for sx in (-1, 1):
            s = spot('beam', (sx * .66, -2.9, .72), (sx * .66 + sx * .3, -14, 0), 2600, (1, .92, .75), 38, .35, .05); s.parent = root
    if snow:
        P(box('roofsnow', (0, .25, 1.66), (1.7, 2.2, .2), snowm(), .09)); P(box('hoodsnow', (0, -1.75, 1.02), (1.8, 1.5, .1), snowm(), .04))
        P(box('trunksnow', (0, 2.0, 1.02), (1.8, 1.0, .1), snowm(), .04))
        r = random.Random(2)
        for k in range(30): P(sph('clump', (r.uniform(-.8, .8), r.uniform(-.8, 1.3), 1.76), r.uniform(.06, .16), snowm(), (1, 1, .6)))
    return root
def tracks(p_end, ang, length=14, stop=True):
    """two dark tire ruts pressed through the snow, running to p_end along direction ang, then nothing but clean snow"""
    d = Vector((math.cos(ang), math.sin(ang), 0)); n = Vector((-d.y, d.x, 0)); rut = M('rut', (.03, .03, .035), .12, 0, .8)
    for side in (-.78, .78):
        c = Vector((p_end[0], p_end[1], 0)) - d * (length / 2) + n * side
        o = box('rut', (c.x, c.y, .03), (length, .3, .02), rut, rot=(0, 0, ang))
        for e in (-.2, .2):
            q = c + n * e; r_ = box('ridge', (q.x, q.y, .04), (length, .09, .07), snowm(), .03, rot=(0, 0, ang))
def exterior(car=None, plow=False, headl=False):
    flat_world((.006, .008, .02), 1.0)
    ground(); canopy(); store(); mountains(); pts = pass_road()
    pump(-3.5, -4, 1); pump(0, -4, 2); pump(3.5, -4, 3)
    for (x, y, h) in ((-11, 4, 7), (-13, 8, 9), (-9, 10, 6), (5, 9, 8), (8, 6, 6.5), (10, 11, 9), (19, 8, 8), (28, -1, 8), (-16, -2, 8), (31, 6, 10)): pine(x, y, h)
    for k in range(6): pine(16 + k * 4.2, -2 + k * 3.0 + 6, 6 + (k % 3))
    rod('pole', (-8.5, -9, 0), (-8.5, -9, 6), .08, M('iron', (.03, .03, .03), .4)); box('arm', (-7.6, -9, 6), (1.8, .1, .1), M('iron', (.03, .03, .03), .4))
    box('sodium', (-6.8, -9, 5.92), (.5, .25, .08), kit.mat_emit('na', (1, .62, .25), 25)); spot('nas', (-6.8, -9, 5.8), (-6, -10, 0), 2200, (1, .6, .28), 80, .7, .3)
    area('moon', (-30, -40, 60), (0, 0, 0), 2500, (.4, .5, .9), 40)
    area('skyglow', (0, 60, 30), (0, 0, 0), 3000, (.25, .3, .55), 60)
    haze(.0025, (5, 0, 8), (60, 50, 8), (.75, .8, 1))
    if car == 'pump3': sedan((P3[0] + 2.1, P3[1], 0), 0.0, lights=True)
    if car == 'road':  # coming down the pass road, high up
        x, y, z = pts[6]; s = sedan((x, y, z), math.radians(-90 + 35), lights=True)
    if headl:
        for k, (x, y, z) in enumerate(pts[5:6]):
            for sx in (-.6, .6): sph('far', (x - 2, y + sx, z + .9), .18, kit.mat_emit('farl', (1, .92, .7), 300))
            spot('farbeam', (x - 2.6, y, z + 1.0), (x - 22, y - 12, z - 4), 2500, (1, .9, .7), 30, .4, .1)
    return pts

# ------------------------------------------------------------------ the store interior: front window wall at y=2 looking out to the pumps; counter at y=4.2 parallel to x
def clerk(loc, rotz=180.0, expr='neutral', arms=None, h=1.75):
    root, parts = kit.character('kai', loc=loc, height=h); root.rotation_euler.z = math.radians(rotz)
    parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(expr)
    jk = (.06, .14, .22)
    for n_ in parts['body'].data.materials[0].node_tree.nodes:
        if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Base Color'].default_value = (*jk, 1); n_.inputs['Roughness'].default_value = .7
        if n_.type == 'MIX_RGB': n_.inputs[1].default_value = (*jk, 1); n_.inputs[2].default_value = (*jk, 1)
    def P(o): o.parent = root; return o
    P(box('collar', (0, 0, .58), (.27, .27, .05), M('fleece', (.55, .42, .25), .9), .02))
    P(box('patch', (.06, -.122, .5), (.08, .01, .04), M('patchm', (.9, .9, .85), .6)))
    P(sph('beanie', (0, .0, .93), .205, M('beaniem', (.7, .35, .05), .9), (1, 1, .75))); P(cyl('cuff', (0, 0, .9), .21, .07, M('beaniec', (.6, .3, .05), .9)))
    for limb, r in (arms or {}).items(): parts[limb].rotation_euler = tuple(math.radians(a) for a in r)
    return root, parts
CY = 4.2   # counter line
def interior(view_out=True, car=False, kai=None, log_open=True):
    flat_world((.01, .012, .025), 1.0)
    fl = M('tile', (.55, .55, .5), .35)
    box('ifloor', (-3, 6, .0), (8.4, 9, .02), fl)
    for k in range(9): box('tl', (-6.9 + k * 1.0, 6, .012), (.02, 9, .002), M('grout', (.3, .3, .3), .6))
    wall = M('iwall', (.62, .6, .52), .8); trim = M('itr', (.15, .2, .25), .5)
    box('iback', (-3, 10.2, 2), (8.4, .2, 4), wall); box('il', (-7.1, 6, 2), (.2, 8.4, 4), wall); box('ir', (1.1, 6, 2), (.2, 8.4, 4), wall)
    box('iceil', (-3, 6, 3.6), (8.4, 8.4, .1), M('ceil', (.7, .7, .68), .8))
    box('ifront_lo', (-3, 2, .4), (8.4, .2, .8), wall); box('ifront_hi', (-3, 2, 3.3), (8.4, .2, .6), wall)
    for k in range(4): box('iwin', (-6.0 + k * 1.95, 2.0, 1.95), (1.85, .03, 2.1), glass('wg', (.85, .9, .95), .06))
    for k in range(5): box('imull', (-6.95 + k * 1.95, 2.0, 1.95), (.1, .14, 2.1), trim)
    for y in (4.0, 7.0):
        for x in (-5, -1.5): box('fluor', (x, y, 3.53), (1.6, .25, .04), kit.mat_emit('flu', (.9, 1, .95), 3)); area('flul', (x, y, 3.4), (x, y, 0), 80, (.9, 1, .95), 1.5, .4)
    # counter
    ctop = M('ctop', (.35, .28, .2), .3, 0, .5); cfr = M('cfr', (.5, .1, .08), .6)
    box('counter', (-1.0, CY, .5), (3.6, .8, 1.0), cfr, .02); box('ctopm', (-1.0, CY, 1.02), (3.8, .95, .05), ctop, .01)
    # register, receipt printer, CB radio, log, lamp, coffee cup, lottery case
    box('reg', (-2.2, CY + .1, 1.17), (.45, .4, .25), M('regm', (.15, .15, .17), .4), .02); box('regscr', (-2.2, CY - .05, 1.38), (.35, .05, .2), kit.mat_emit('rscr', (.3, .9, .5), 2))
    box('printer', (-1.55, CY + .05, 1.12), (.25, .3, .16), M('prm', (.85, .85, .82), .4), .02); box('paper', (-1.55, CY - .14, 1.24), (.12, .04, .14), M('paperm', (.95, .95, .9), .6))
    box('radio', (.25, CY + .15, 1.12), (.42, .28, .15), M('radm', (.1, .1, .11), .4), .01); box('radled', (.37, CY + .005, 1.14), (.03, .01, .02), kit.mat_emit('rled', (1, .1, .05), 30))
    for j in range(2): cyl('knob', (.08 + j * .12, CY + .005, 1.12), .025, .02, M('knm', (.6, .6, .6), .3, 1.0), rot=(math.pi / 2, 0, 0))
    box('mic', (.6, CY + .05, 1.1), (.08, .05, .13), M('micm', (.05, .05, .05), .4), .02); rod('micc', (.6, CY + .1, 1.13), (.4, CY + .25, 1.12), .008, M('micc', (.05, .05, .05), .4))
    rod('antenna', (.4, CY + .25, 1.19), (.4, CY + .25, 1.6), .006, M('ant', (.6, .6, .6), .3, 1.0))
    box('logc', (-.75, CY - .05, 1.06), (.5, .36, .03), M('logcov', (.4, .08, .05), .6)); box('logp', (-.75, CY - .05, 1.08), (.47, .33, .006), M('logpage', (.86, .83, .74), .8))
    for k in range(6): box('logline', (-.75, CY - .16 + k * .045, 1.084), (.4, .004, .001), M('ruled', (.3, .4, .6), .8))
    rod('pen', (-.6, CY - .15, 1.09), (-.45, CY - .05, 1.09), .006, M('penm', (.02, .02, .02), .3))
    cyl('cup', (-.2, CY + .1, 1.1), .045, .12, M('cupm', (.9, .9, .88), .4))
    if not view_out: box('case', (-2.75, CY - .1, 1.15), (.5, .35, .2), glass('case', (.9, .9, .95), .05))
    point('desklamp', (-.8, CY + .2, 1.7), 30, (1, .7, .35), .1)
    # shelves behind the counter (cigarettes/snacks) and aisles
    r = random.Random(11); cols = [(.8, .1, .05), (.9, .7, .05), (.1, .3, .7), (.1, .5, .2), (.9, .4, .05), (.6, .1, .5), (.9, .9, .9)]
    box('backshelf', (-1.0, CY + 1.3, 1.6), (3.6, .4, 2.6), M('shm', (.25, .22, .2), .6))
    for row in range(5):
        for k in range(18):
            c = r.choice(cols); box('prod', (-2.6 + k * .19, CY + 1.08, .55 + row * .48), (.15, .1, .3 + r.random() * .08), M(f'p{c}', c, .5))
    for ax in (-5.5, -4.2):
        box('aisle', (ax, 7, .8), (.5, 3.5, 1.6), M('shm2', (.3, .3, .3), .5))
        for row in range(3):
            for k in range(14):
                c = r.choice(cols)
                for sx in (-1, 1): box('prod2', (ax + sx * .28, 5.5 + k * .22, .35 + row * .5), (.06, .17, .3), M(f'q{c}', c, .5))
    box('coffee', (.6, 9.8, 1.2), (1.0, .5, .6), M('cofm', (.1, .1, .1), .3), .02); box('coffeec', (.6, 9.9, .45), (1.2, .6, .9), M('cofc', (.4, .25, .1), .6))
    box('cooler', (-3, 10.0, 1.2), (3.0, .4, 2.4), kit.mat_emit('cool', (.75, .9, 1), 1.2))
    for k in range(4): box('coold', (-4.1 + k * .74, 9.78, 1.2), (.05, .05, 2.4), M('cdm', (.6, .6, .62), .3, 1.0))
    box('clock', (-1.0, 10.08, 3.0), (.5, .05, .5), M('clockm', (.9, .9, .85), .4))
    box('mat', (-1.0, 3.2, .015), (2.0, 1.0, .01), M('matm', (.08, .08, .1), .9))
    if view_out:   # what's beyond the window: the canopy, pumps, snow
        ground(); canopy(); mountains(); pass_road()
        pump(-3.5, -4, 1); pump(0, -4, 2); pump(3.5, -4, 3)
        for (x, y, h) in ((-11, -16, 7), (6, -17, 9), (12, -16, 8), (-6, -18, 8)): pine(x, y, h)
        area('moon', (-30, -40, 60), (0, 0, 0), 2500, (.4, .5, .9), 40)
        if car: sedan((P3[0] + 2.1, P3[1], 0), 0.0, lights=True)
        else: tracks((P3[0] + 2.1, P3[1] - 1.5), math.radians(90), 9)
    if kai: clerk(**kai)
    haze(.006, (-3, 6, 1.8), (4.2, 4.2, 1.8), (1, .95, .9))

# ------------------------------------------------------------------ the plow on the pass
def plow_scene():
    flat_world((.006, .008, .02), 1.0); ground(); mountains(); pts = pass_road()
    x, y, z = pts[8]; ang = math.atan2(pts[9][1] - pts[7][1], pts[9][0] - pts[7][0])
    root = kit.link(bpy.data.objects.new('plow', None)); root.location = (x, y, z + .05); root.rotation_euler.z = ang - math.pi / 2
    def P(o): o.parent = root; return o
    org = M('plowo', (.9, .35, .02), .4, 0, .6); dk = M('pdk', (.03, .03, .03), .6)
    P(box('pbed', (0, 1.5, 1.4), (2.4, 4.0, 1.6), org, .05)); P(box('pcab', (0, -1.2, 1.7), (2.3, 1.8, 2.2), org, .05))
    P(box('pwin', (0, -2.12, 2.2), (2.0, .05, .9), M('pwinm', (.02, .03, .04), .05)))
    P(sph('driver', (-.45, -1.6, 2.15), .28, M('sil', (.005, .005, .006), .9), (1, 1, 1.2)))   # a silhouette, no face
    P(box('blade', (0, -3.0, .6), (3.2, .5, 1.1), M('blade', (.95, .75, .05), .4), .04))
    for sx in (-1, 1):
        for yy in (-1.0, 2.5): P(cyl('pw', (sx * 1.15, yy, .55), .55, .4, dk, rot=(0, math.pi / 2, 0)))
        P(sph('phead', (sx * .8, -2.14, 1.25), .12, kit.mat_emit('ph', (1, .95, .8), 40)))
        P(sph('beacon', (sx * .8, -1.2, 2.9), .14, kit.mat_emit('amber', (1, .5, .02), 60)))
    pl = point('ambl', (x, y, z + 3.4), 400, (1, .45, .05), .3)
    for sx in (-1, 1):
        s = spot('pbeam', (x, y, z + 1.3), (x + math.cos(ang) * -20, y + math.sin(ang) * -20, z), 9000, (1, .92, .8), 40, .4, .1)
    P(box('blsnow', (0, -3.4, .4), (3.4, .6, .5), snowm(), .1))
    for (px, py, pz) in pts[6:12]: pine(px + 6, py + 5, 7); pine(px - 6, py - 5, 6)
    area('moon', (-30, -40, 60), (0, 0, 0), 2500, (.4, .5, .9), 40)
    area('pfill', (x - 6, y - 8, z + 6), (x, y, z + 1), 1500, (.55, .65, 1), 6)
    haze(.012, (x, y, z + 4), (25, 25, 6), (.75, .8, 1))
    return (x, y, z), ang

# ------------------------------------------------------------------ plates
def KAI(expr='neutral', arms=None): return dict(loc=(-.9, CY + .75, 0), rotz=0, expr=expr, arms=arms or {'arm_l': (-45, 0, -15), 'arm_r': (-45, 0, 15)})
def plate():
    if name == 'hook':        # extreme close-up: round twin headlights blazing through the snow, right at us
        exterior(car='pump3'); sx, sy = P3[0] + 2.1, P3[1] - 2.7
        cam((sx + .78, sy - 1.15, .8), (sx + .62, sy, .72), 30, 1.6, 1.15)
    elif name == 'ext_wide':  # the station in the blizzard, the pass road behind
        exterior(); cam((-14, -24, 4.0), (2, -2, 2.5), 22, 11)
    elif name == 'gate':      # the closed gate, sign + red lamp, the road climbing into the dark
        exterior(); cam((11.8, -15.5, 1.6), (17, -7, 2.2), 26, 4)
    elif name == 'road_lights':  # looking up the pass: headlights coming down the closed road
        pts = exterior(headl=True); cam((13.5, -9.0, 1.6), (pts[5][0], pts[5][1], pts[5][2] + 1), 40, 20)
    elif name == 'sedan_pump':   # the old sedan at pump 3, snow on its roof, nobody inside
        exterior(car='pump3'); cam((P3[0] - 3.2, P3[1] - 7.5, 1.4), (P3[0] + 1.6, P3[1] - .5, 1.0), 26, 8)
    elif name == 'sedan_win':    # close on the fogged driver's window: dark, empty
        exterior(car='pump3'); cam((P3[0] + .2, P3[1] - .8, 1.35), (P3[0] + 1.2, P3[1] + .2, 1.3), 32, 1.5)
    elif name == 'pump3':        # pump 3: the green display lit
        exterior(car='pump3'); cam((P3[0] - 1.3, P3[1] - 1.8, 1.6), (P3[0], P3[1] - .25, 1.5), 32, 2.2)
    elif name in ('kai_n', 'kai_w', 'kai_s', 'kai_sur'):   # Kai's face behind the counter
        ex = {'kai_n': 'neutral', 'kai_w': 'worried', 'kai_s': 'scared', 'kai_sur': 'surprised'}[name]
        interior(view_out=False, kai=KAI(ex)); cam((-.75, CY - .75, 1.55), (-.9, CY + .75, 1.42), 32, 2.4)
    elif name == 'store_wide':   # inside: Kai at the counter, the window behind us, the log open
        interior(view_out=False, kai=KAI()); cam((-4.6, 2.6, 1.9), (-1.0, CY + .6, 1.2), 20, 4.5)
    elif name == 'window_car':   # from behind the counter, out the window: the sedan at pump 3
        interior(view_out=True, car=True); cam((-3.6, CY + .75, 1.6), (P3[0] + 2.1, P3[1] - .5, 1.0), 30, 9)
    elif name == 'window_empty': # same, pump 3 empty, tracks ending
        interior(view_out=True, car=False); cam((-3.6, CY + .75, 1.6), (P3[0] + 2.1, P3[1] - .5, 1.0), 30, 9)
    elif name == 'tracks_end':   # low in the snow: two ruts that just stop in clean snow at pump 3
        exterior(); tracks((P3[0] + 2.1, P3[1] - 1.5), math.radians(90), 9)
        cam(*((P3[0] + 2.1, P3[1] - 7.0, 14.0), (P3[0] + 2.1, P3[1] - 6.9, 0), 24) if os.environ.get('TOP') else ((P3[0] + 1.0, P3[1] - 7.0, 2.0), (P3[0] + 2.1, P3[1] - .5, 0), 24, 6))
    elif name == 'radio':        # the CB radio on the counter, red LED
        interior(view_out=False, kai=KAI()); cam((.1, CY - .55, 1.35), (.3, CY + .15, 1.13), 40, .65)
    elif name == 'log_desk':     # the log on the counter, lamp light
        interior(view_out=False, kai=KAI()); cam((-.75, CY - .7, 1.6), (-.75, CY - .02, 1.06), 32, .9)
    elif name == 'plow':         # the plow on the pass: amber beacons, a driver with no face
        (x, y, z), ang = plow_scene(); fx, fy = -math.cos(ang), -math.sin(ang)
        cam((x + fx * 11 + fy * 3, y + fy * 11 - fx * 3, z + 1.6), (x, y, z + 1.8), 30, 11)
    else: raise SystemExit('unknown plate ' + name)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath, round(time.time() - _t0, 1), 's')
