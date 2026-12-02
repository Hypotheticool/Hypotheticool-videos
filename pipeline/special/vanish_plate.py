"""What if every human vanished? One Cycles still per plate (animated in 2D by vanish_anim.py).
python3 vanish_plate.py <plate> [res_scale]  -> /home/claude/b3d/vanish/plates/<plate>.png
Plates: street_cu / street_lit / street_dark (empty night avenue: an abandoned car with its door open and headlights on, a phone
glowing on the asphalt, lit or blacked-out towers), skyline_lit / skyline_dark (Manhattan-style skyline across a river),
subway_dry / subway_flood (tiled subway tunnel with a sump pump; flooded to the platform), nuke / nuke_red (two cooling towers +
containment dome at dusk; emergency red), pripyat (overgrown Soviet apartment blocks + a yellow Ferris wheel), parking (cracked lot
with saplings and a rusting car, golden hour), bridge (rusted suspension bridge with a fallen middle span), granite (weathered
granite cliff, close), earth_night (real Earth night side, city lights over North America)."""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/vanish/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 32)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2
R = math.radians

def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; return o

def point(nm, loc, energy, color, radius=.05):
    li = bpy.data.lights.new(nm, 'POINT'); li.energy = energy; li.color = color; li.shadow_soft_size = radius
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc; return o

def spot(nm, loc, aim, energy, color, angle=40, blend=.4, radius=.05):
    li = bpy.data.lights.new(nm, 'SPOT'); li.energy = energy; li.color = color; li.spot_size = R(angle); li.spot_blend = blend; li.shadow_soft_size = radius
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def flat_world(col, strength=1.0):
    w = bpy.data.worlds.new('w'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (*col, 1)
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])

def grad_world(top, bottom, strength=1.0):
    """night/dusk gradient sky (horizon glow)"""
    w = bpy.data.worlds.new('w'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Window'] if False else tc.outputs['Generated'], sep.inputs[0])
    nrm = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(nrm.outputs['Incoming'], sp.inputs[0])
    neg = N.new('ShaderNodeMath'); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1; L.new(sp.outputs['Z'], neg.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.05; mr.inputs['From Max'].default_value = .5; L.new(neg.outputs[0], mr.inputs['Value'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*bottom, 1); cr.color_ramp.elements[1].color = (*top, 1)
    L.new(mr.outputs[0], cr.inputs['Fac']); L.new(cr.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    L.new(bg.outputs[0], o.inputs['Surface'])

def M(nm, col, rough=.5, metal=0.0, coat=0.0):
    return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)

def box(nm, loc, size, mat, bevel=.01, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = nm; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.rotation_euler = rot; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(mat)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2
    if parent: o.parent = parent
    return o

def cyl(nm, loc, r, depth, mat, rot=(0, 0, 0), verts=32, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts); o = bpy.context.object; o.name = nm
    o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o

def rod(nm, a, b, r, mat, verts=8):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, vertices=verts); o = bpy.context.object; o.name = nm
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(mat); return o

def cam(loc, look, lens, fstop=None, focus=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop:
        c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c

def noise_mat(nm, c1, c2, scale=4.0, rough=.8, bump=.4, detail=8, metal=0.0):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    L.new(nz.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def facade(nm, wall, lit=1.0, scale=(1, 1), win_cols=((1, .72, .38), (.75, .85, 1)), frac=.55, seed=0, dark_win=(.012, .014, .02)):
    """building skin: a grid of windows (brick texture), a random share of them lit warm/cool (lit=0 -> all dark)"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale[0], scale[0], scale[1])
    L.new(tc.outputs['Object'], mp.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(mp.outputs[0], sep.inputs[0])
    cmb = N.new('ShaderNodeCombineXYZ'); add = N.new('ShaderNodeMath'); add.operation = 'ADD'
    L.new(sep.outputs['X'], add.inputs[0]); L.new(sep.outputs['Y'], add.inputs[1]); L.new(add.outputs[0], cmb.inputs['X']); L.new(sep.outputs['Z'], cmb.inputs['Y'])
    br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1; br.inputs['Scale'].default_value = 1
    br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0; br.inputs['Mortar Size'].default_value = .36
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0, 0, 0, 1); br.inputs['Bias'].default_value = frac * 2 - 1
    L.new(cmb.outputs[0], br.inputs['Vector'])
    winmask = N.new('ShaderNodeMath'); winmask.operation = 'SUBTRACT'; winmask.inputs[0].default_value = 1; L.new(br.outputs['Fac'], winmask.inputs[1])
    # base color: wall where mortar, glass where window
    mix = N.new('ShaderNodeMixRGB'); L.new(winmask.outputs[0], mix.inputs['Fac']); mix.inputs[1].default_value = (*wall, 1); mix.inputs[2].default_value = (*dark_win, 1)
    L.new(mix.outputs[0], bs.inputs['Base Color'])
    rough = N.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = .85; rough.inputs['To Max'].default_value = .08; L.new(winmask.outputs[0], rough.inputs['Value'])
    L.new(rough.outputs[0], bs.inputs['Roughness'])
    # emission: window AND lit (brick color random), tinted warm/cool
    on = N.new('ShaderNodeMath'); on.operation = 'MULTIPLY'; L.new(winmask.outputs[0], on.inputs[0]); L.new(br.outputs['Color'], on.inputs[1])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3 + seed; L.new(cmb.outputs[0], nz.inputs['Vector'])
    tint = N.new('ShaderNodeMixRGB'); L.new(nz.outputs['Fac'], tint.inputs['Fac']); tint.inputs[1].default_value = (*win_cols[0], 1); tint.inputs[2].default_value = (*win_cols[1], 1)
    L.new(tint.outputs[0], bs.inputs['Emission Color'])
    st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = 2.2 * lit; L.new(on.outputs[0], st.inputs[0]); L.new(st.outputs[0], bs.inputs['Emission Strength'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def tower(nm, x, y, w, d, h, mat, crown=None):
    box(nm, (x, y, h / 2), (w, d, h), mat, 0)
    box(nm + 'r', (x, y, h + .3), (w * .9, d * .9, .6), M('roofm', (.05, .05, .06), .7), 0)
    if crown: box(nm + 'c', (x, y, h + 1.5), (w * .4, d * .4, 2.4), crown, 0)

# ================================================================== street (night avenue)
def car_body(loc=(0, 0, 0), yaw=0.0, col=(.55, .07, .06), lights=True, door_open=True, rust=False):
    root = kit.link(bpy.data.objects.new('car', None)); root.location = loc; root.rotation_euler = (0, 0, yaw)
    paint = M('paint', col, .25, .3, 1.0) if not rust else noise_mat('rustcar', (.25, .08, .03), (.45, .2, .08), 6, .85, .6)
    glass = M('cglass', (.02, .03, .04), .05, .5); blk = M('trimb', (.02, .02, .02), .5)
    box('body', (0, 0, .62), (4.5, 1.8, .7), paint, .12, parent=root); box('cab', (-.25, 0, 1.15), (2.3, 1.6, .62), paint, .14, parent=root)
    for s_ in (-1, 1): box('side_glass', (-.25, s_ * .805, 1.17), (2.0, .02, .44), glass, .02, parent=root)
    box('wind', (.93, 0, 1.15), (.06, 1.45, .48), glass, .02, rot=(0, R(-35), 0), parent=root)
    box('rear', (-1.42, 0, 1.15), (.06, 1.45, .45), glass, .02, rot=(0, R(30), 0), parent=root)
    for sx in (-1.45, 1.45):
        for sy in (-.9, .9):
            cyl('tire', (sx, sy, .36), .36, .26, M('tire', (.02, .02, .02), .8), rot=(R(90), 0, 0), parent=root)
            cyl('hub', (sx, sy * 1.005, .36), .2, .27, M('hub', (.6, .6, .62), .3, 1.0), rot=(R(90), 0, 0), parent=root)
    box('bumper', (2.27, 0, .45), (.1, 1.8, .2), blk, .03, parent=root)
    if door_open:   # driver door swung open (hinged at the front edge)
        d = box('door', (.0, 0, 0), (1.15, .07, .62), paint, .03, parent=root)
        d.location = (.25 + .02, -1.45, .78); d.rotation_euler = (0, 0, R(-55))
        box('doorwin', (0, 0, 0), (1.0, .02, .4), glass, .01, parent=root).location = (.25, -1.47, 1.2)
        bpy.data.objects['doorwin'].rotation_euler = (0, 0, R(-55))
        box('seat', (-.1, -.3, .85), (.6, .55, .5), M('seat', (.08, .07, .07), .8), .05, parent=root)
        point('dome', (-.2, 0, 1.35), 15, (1, .8, .55), .1).parent = root
    hl = kit.mat_emit('headl', (1, .95, .85), 30 if lights else 0)
    tl = kit.mat_emit('taill', (1, .05, .03), 12 if lights else 0)
    for sy in (-.6, .6):
        box('hl', (2.26, sy, .68), (.05, .38, .16), hl, .02, parent=root); box('tl', (-2.26, sy, .7), (.05, .3, .14), tl, .02, parent=root)
        if lights:
            s = spot('beam', (2.4, sy, .68), (12, sy * 2, 0), 900, (1, .93, .8), 50, .6); s.parent = root
    return root

def street_set(lit):
    grad_world((.006, .01, .03), (.05, .06, .1) if lit else (.04, .05, .1), 1.0 if lit else 2.0)
    asphalt = noise_mat('asphalt', (.025, .025, .028), (.06, .06, .065), 40, .55 if lit else .6, .25)
    box('road', (0, 0, -.05), (12, 200, .1), asphalt, 0)
    paint = kit.mat_emit('lane', (.9, .8, .4), .2 if lit else .05)
    for k in range(-15, 25): box('dash', (0, k * 6, .005), (.15, 3, .01), paint, 0)
    walk = noise_mat('walk', (.12, .12, .12), (.2, .2, .2), 8, .7, .2)
    for sx in (-1, 1):
        box('curb', (sx * 7.5, 0, .08), (3, 200, .16), walk, .02)
        r = random.Random(4 if sx > 0 else 9); y = -70
        while y < 120:
            w = r.uniform(7, 14); h = r.uniform(25, 80); d = 14
            wall = r.choice([(.12, .11, .1), (.16, .14, .12), (.09, .1, .12), (.2, .17, .13)])
            mat = facade(f'f{sx}{int(y)}', wall, 1.0 if lit else 0.0, (1 / 2.2, 1 / 3.4), frac=r.uniform(.25, .5), seed=r.randint(0, 5))
            box('bld', (sx * (9 + d / 2), y + w / 2, h / 2), (d, w - .3, h), mat, 0)
            # storefront band
            sf = kit.mat_emit('shop', r.choice([(1, .6, .3), (.5, .8, 1), (1, .3, .5), (1, .85, .5)]), 3.5 if lit else 0)
            box('shop', (sx * 9.02, y + w / 2, 1.6), (.05, w - 1.5, 2.6), sf, 0)
            box('awning', (sx * 8.6, y + w / 2, 3.2), (.9, w - 1.2, .12), M('awn', r.choice([(.4, .05, .05), (.05, .2, .1), (.1, .1, .3)]), .7), .02)
            y += w
        for k in range(-6, 10):   # street lamps
            yy = k * 12; x = sx * 6.3
            cyl('pole', (x, yy, 3.5), .08, 7, M('polem', (.04, .04, .045), .4, .8), verts=10)
            box('arm', (x - sx * .7, yy, 6.95), (1.5, .12, .1), M('polem', (.04, .04, .045), .4, .8), .01)
            box('head', (x - sx * 1.35, yy, 6.85), (.5, .25, .12), kit.mat_emit('lamp', (1, .75, .45), 25 if lit else 0), .02)
            if lit: point('lamp', (x - sx * 1.35, yy, 6.6), 900, (1, .72, .42), .2)
        # signs / hydrants / bins
        for k in range(5):
            cyl('hyd', (sx * 6.5, 3 + k * 23, .4), .14, .8, M('hydm', (.55, .06, .04), .5), verts=12)
            box('bin', (sx * 6.7, 9 + k * 23, .5), (.6, .6, 1.0), M('binm', (.05, .12, .08), .6), .03)
    # traffic light over the road
    cyl('tlpole', (5.8, 26, 3), .1, 6, M('polem', (.04, .04, .045), .4, .8)); box('tlarm', (2.8, 26, 5.9), (6, .12, .12), M('polem', (.04, .04, .045), .4, .8), .01)
    box('tlbox', (1.2, 26, 5.4), (.4, .35, 1.1), M('tlb', (.02, .02, .02), .5), .03)
    for k, c in enumerate(((1, .1, .05), (1, .7, .1), (.1, 1, .4))):
        box('tll', (1.2, 25.81, 5.75 - k * .34), (.24, .02, .24), kit.mat_emit('tl', c, 12 if (lit and k == 0) else .05), .1)
    # abandoned cars: one with its door open, lights on, others parked
    car_body((1.6, 4.5, 0), R(88), (.55, .07, .06), lights=lit, door_open=True)
    car_body((-2.2, 17, 0), R(92), (.1, .2, .4), lights=False, door_open=False)
    car_body((2.4, 30, 0), R(90), (.75, .72, .65), lights=lit, door_open=False)
    car_body((-6.0, 40, 0), R(90), (.2, .2, .2), lights=False, door_open=False)
    # phone on the asphalt by the open door (screen glowing)
    ph = box('phone', (3.75, 7.5, .02), (.075, .155, .009), M('phoneb', (.02, .02, .025), .3), .004, rot=(0, 0, R(25)))
    box('screen', (3.75, 7.5, .0255), (.068, .145, .002), kit.mat_emit('scr', (.55, .75, 1), 9 if lit else 2.5), 0, rot=(0, 0, R(25)))
    if lit: point('scrlight', (3.75, 7.5, .12), .6, (.55, .75, 1), .03)
    # keys + coffee cup left behind
    cyl('cup', (4.3, 6.4, .07), .045, .14, M('cupm', (.9, .9, .88), .4), verts=16)
    cyl('lid', (4.3, 6.4, .145), .047, .012, M('lidm', (.05, .05, .05), .4), verts=16)
    if not lit:
        s = bpy.data.lights.new('moon', 'SUN'); s.energy = 1.2; s.color = (.55, .65, 1); s.angle = R(2)
        kit.link(bpy.data.objects.new('moon', s)).rotation_euler = (R(55), 0, R(-30))
    else:
        s = bpy.data.lights.new('moon', 'SUN'); s.energy = .08; s.color = (.55, .65, 1)
        kit.link(bpy.data.objects.new('moon', s)).rotation_euler = (R(55), 0, R(-30))

def plate_street():
    lit = name != 'street_dark'
    street_set(lit)
    if name == 'street_cu':      # hook: low, close on the phone by the open door, car + avenue behind, headlights flaring
        cam((4.25, 8.7, .32), (2.4, 4.4, .8), 24, 3.2, 1.3)
    else:
        cam((-1.2, -9, 2.2), (.4, 12, 3.8), 24)

# ================================================================== skyline across the river
def plate_skyline():
    lit = name == 'skyline_lit'
    grad_world((.004, .008, .025), (.06, .07, .13) if lit else (.025, .03, .07), 1.0)
    water = M('river', (.004, .008, .015), .06); box('river', (0, 60, -.5), (600, 160, .1), water, 0)
    box('bank', (0, 160, -.2), (600, 60, .6), M('bank', (.03, .03, .035), .8), 0)
    r = random.Random(7)
    for k in range(150):
        x = r.uniform(-170, 170); y = r.uniform(150, 200); h = r.gauss(60, 30) * (1.6 if abs(x) < 50 else 1.0)
        h = max(12, min(h, 230)); w = r.uniform(8, 18)
        wall = r.choice([(.08, .085, .1), (.12, .11, .1), (.06, .07, .09)])
        mat = facade(f's{k}', wall, .8 if lit else 0.0, (1 / 3.0, 1 / 4.0), frac=r.uniform(.2, .5), seed=k % 6)
        tower(f't{k}', x, y + (200 - y) * 0, w, w, h, mat, crown=kit.mat_emit('crown', (1, .8, .5), 4 if lit else 0) if h > 150 else None)
        if h > 170 and lit: box('spire', (x, y, h + 12), (.6, .6, 20), kit.mat_emit('spire', (1, .2, .15), 20), 0)
    s = bpy.data.lights.new('moon', 'SUN'); s.energy = .3 if not lit else .1; s.color = (.55, .65, 1)
    kit.link(bpy.data.objects.new('moon', s)).rotation_euler = (R(70), 0, R(20))
    cam((0, -90, 5), (0, 170, 75), 30)

# ================================================================== subway tunnel
def subway_set(flood):
    flat_world((.003, .004, .006), 1.0)
    tile = noise_mat('tile', (.55, .58, .52), (.62, .64, .58), 30, .25, .05)
    grime = noise_mat('grime', (.08, .07, .05), (.18, .16, .12), 5, .9, .5)
    box('bed', (0, 30, -.1), (5, 90, .2), grime, 0)
    for k in range(220): box('tie', (0, -2 + k * .5, .05), (2.6, .22, .1), M('tiem', (.12, .09, .07), .9), .01)
    steel = M('rail', (.5, .5, .52), .3, 1.0)
    for sx in (-.72, .72): box('rail', (sx, 30, .16), (.08, 90, .14), steel, .01)
    box('third', (1.6, 30, .3), (.12, 90, .12), M('third', (.4, .38, .3), .5, .7), .01)
    box('cover', (1.6, 30, .4), (.35, 90, .04), M('coverm', (.5, .4, .1), .6), .0)
    # platform on the left with tiled wall and columns
    box('plat', (-4.2, 30, .6), (3.6, 90, 1.2), M('platm', (.3, .29, .27), .8), .02)
    box('edge', (-2.5, 30, 1.21), (.4, 90, .02), M('edgem', (.85, .7, .1), .5), 0)
    box('wallL', (-6.1, 30, 2.5), (.2, 90, 5), tile, 0)
    box('band', (-5.99, 30, 3.2), (.02, 90, .35), M('bandm', (.08, .35, .2), .3), 0)
    box('wallR', (2.8, 30, 2.5), (.2, 90, 5), grime, 0)
    box('ceil', (-1.6, 30, 5.0), (9, 90, .2), grime, 0)
    blue = M('colm', (.05, .14, .3), .5, .3)
    for k in range(24):
        y = k * 3.5
        box('colA', (-2.2, y, 3.0), (.25, .25, 4), blue, .01); box('colB', (2.2, y, 2.5), (.25, .25, 5), blue, .01)
        if k % 2 == 0: box('lamp', (-1.0, y, 4.88), (.15, 1.6, .06), kit.mat_emit('flu', (.8, 1, .85), 6), .0)
        if k % 2 == 0 and k < 14: point('flu', (-1.0, y, 4.6), 160, (.75, 1, .85), .3)
    # station sign on the tiled wall
    box('sign', (-5.98, 6, 3.8), (.03, 2.8, .7), M('signm', (.02, .02, .02), .4), .0)
    # sump pump: motor, pipe up the wall, discharge
    pm = M('pumpm', (.15, .32, .22), .4, .5)
    cyl('motor', (2.3, 4.5, .55), .32, .9, pm); cyl('motorcap', (2.3, 4.5, 1.05), .34, .1, M('cap', (.1, .1, .1), .4, .8))
    rod('pipe1', (2.3, 4.5, 1.1), (2.3, 4.5, 4.6), .1, M('pipe', (.32, .3, .28), .45, .8), 16)
    rod('pipe2', (2.3, 4.5, 4.6), (2.3, 20, 4.6), .1, M('pipe', (.32, .3, .28), .45, .8), 16)
    box('grate', (2.1, 4.5, .02), (.9, .9, .04), M('grate', (.06, .06, .06), .4, .9), .0)
    box('warn', (2.69, 4.5, 2.0), (.02, .7, .45), kit.mat_emit('warnl', (1, .7, .1), .8), 0)
    point('pumpled', (2.3, 4.1, 1.2), 3, (.3, 1, .4), .02)
    if flood:   # water up to about the platform edge, with a floating cup and debris
        bpy.ops.mesh.primitive_plane_add(size=1, location=(-.0, 30, 1.0)); wt = bpy.context.object; wt.scale = (6, 90, 1)
        nz = bpy.data.textures.new('rip', 'CLOUDS'); nz.noise_scale = .4
        sub = wt.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = sub.render_levels = 6
        d = wt.modifiers.new('d', 'DISPLACE'); d.texture = nz; d.strength = .04
        wm = M('floodw', (.02, .05, .04), .03); wm.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.333
        wt.data.materials.append(wm)
        for k in range(6): box('debris', (random.uniform(-1.5, 1.8), 2 + k * 3, 1.02), (.3, .2, .03), M('deb', (.5, .45, .35), .8), .01, rot=(0, 0, random.uniform(0, 3)))

def plate_subway():
    subway_set(name == 'subway_flood')
    if name == 'subway_pump': cam((.6, 1.6, 1.3), (2.3, 4.5, 1.2), 30, 2.8, 3.3)
    elif name == 'subway_flood': cam((-.6, -2.5, 2.2), (.2, 20, 1.5), 22)
    else: cam((-.6, -2.5, 1.7), (.2, 20, 1.4), 22)

# ================================================================== nuclear plant at dusk
def hyperboloid(nm, loc, h, r_base, r_waist, r_top, mat, waist=.72):
    bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=64, end_fill_type='NOTHING', location=(0, 0, 0)); o = bpy.context.object; o.name = nm
    sub = o.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 0
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.subdivide(number_cuts=30); bpy.ops.object.mode_set(mode='OBJECT')
    for v in o.data.vertices:
        z = v.co.z + .5   # 0..1
        if z < waist: r = r_base + (r_waist - r_base) * math.sin(z / waist * math.pi / 2)
        else: r = r_waist + (r_top - r_waist) * ((z - waist) / (1 - waist)) ** 2
        a = math.atan2(v.co.y, v.co.x); v.co.x, v.co.y, v.co.z = r * math.cos(a), r * math.sin(a), z * h
    o.location = loc; o.data.materials.append(mat); sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = .6
    bpy.ops.object.shade_smooth(); return o

def plate_nuke():
    red = name == 'nuke_red'
    kit.sky(sun_elevation=1.5 if not red else -2, sun_rotation=250, strength=.25 if not red else .08, sun_lamp_energy=3 if not red else .2)
    grass = kit.terrain(400, 3, 5, kind='grass', seed=1); grass.location.z = -1
    conc = noise_mat('conc', (.45, .44, .42), (.62, .6, .56), 2, .9, .3)
    hyperboloid('ct1', (-40, 60, 0), 60, 30, 19, 21, conc); hyperboloid('ct2', (25, 85, 0), 60, 30, 19, 21, conc)
    cyl('dome', (25, 25, 12), 13, 24, conc, verts=64)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=13, location=(25, 25, 24), segments=64, ring_count=32); d = bpy.context.object; d.scale.z = .55; d.data.materials.append(conc); bpy.ops.object.shade_smooth()
    box('turb', (50, 30, 9), (34, 22, 18), M('turbm', (.55, .52, .48), .7), .1)
    box('stripe', (50, 18.9, 15), (34, .2, 1.5), M('stripem', (.6, .1, .08), .6), 0)
    box('admin', (-5, 15, 5), (22, 14, 10), facade('adm', (.5, .5, .48), 0 if red else .4, (1 / 2, 1 / 3), frac=.5), 0)
    for k in range(9):   # pylons + lines
        x = -90 + k * 25; cyl('pyl', (x, 5, 14), .5, 28, M('pylm', (.4, .4, .42), .5, .8), verts=8); box('pyla', (x, 5, 27), (.5, 12, .4), M('pylm', (.4, .4, .42), .5, .8), 0)
    fence = M('fence', (.35, .35, .36), .5, .8)
    for k in range(40): cyl('fp', (-80 + k * 4, -8, 1.2), .06, 2.4, fence, verts=6)
    box('fwire', (0, -8, 2.2), (160, .03, .03), fence, 0)
    stc = (1, .92, .88) if not red else (1, .7, .65)
    if red:
        for p in ((25, 10, 3), (-5, 7, 9), (50, 17, 16), (0, -6, 4)): point('alarm', p, 9000, (1, .08, .04), 1)
        area('glow', (25, 0, 40), (25, 25, 20), 50000, (1, .25, .1), 30)
    cam((-30, -95, 9), (10, 50, 38), 32)

# ================================================================== Pripyat-style abandoned town
def soviet_block(x, y, w, h, yaw=0.0, seed=0):
    mat = facade(f'blk{seed}', (.55, .55, .52), 0.0, (1 / 3.2, 1 / 2.9), frac=.5, seed=seed, dark_win=(.03, .035, .04))
    o = box('blk', (x, y, h / 2), (w, 12, h), mat, 0, rot=(0, 0, yaw))
    for k in range(int(h / 2.9)):   # balcony slabs
        box('balc', (x, y, 1.5 + k * 2.9), (w, 12.8, .15), M('slab', (.5, .5, .47), .9), 0, rot=(0, 0, yaw))
    box('roofx', (x, y, h + .4), (w * .3, 4, .8), M('hut', (.4, .4, .38), .9), 0, rot=(0, 0, yaw))
    return o

def tree(x, y, h=7.0, seed=0, mat=None, autumn=False):
    r = random.Random(seed)
    cyl('trunk', (x, y, h * .25), h * .04, h * .5, M('bark', (.12, .09, .06), .9), verts=8)
    lm = mat or noise_mat('leafm' + ('a' if autumn else ''), (.05, .13, .02) if not autumn else (.35, .14, .02), (.2, .32, .06) if not autumn else (.6, .4, .06), 1.5, .7, .8, 4)
    for k in range(5):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=h * r.uniform(.18, .26),
                                              location=(x + r.uniform(-.2, .2) * h, y + r.uniform(-.2, .2) * h, h * r.uniform(.55, .85)))
        o = bpy.context.object; o.data.materials.append(lm)
        d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('fol', 'CLOUDS'); tx.noise_scale = .5; d.texture = tx; d.strength = h * .07
        bpy.ops.object.shade_smooth()

def ferris(x, y, r=13, yaw=0.0):
    root = kit.link(bpy.data.objects.new('fw', None)); root.location = (x, y, 0); root.rotation_euler = (0, 0, yaw)
    yel = M('fwy', (.75, .55, .05), .5, .3); stl = M('fws', (.35, .3, .25), .6, .7)
    cz = r + 2
    for s in (-1.2, 1.2):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.18, location=(0, s, cz), rotation=(R(90), 0, 0), major_segments=96)
        o = bpy.context.object; o.data.materials.append(yel); o.parent = root
        for k in range(16):
            a = k / 16 * math.tau; rr = rod('spk', (0, s, cz), (r * math.cos(a), s, cz + r * math.sin(a)), .06, stl); rr.parent = root
        for a in (-1, 1): rod('leg', (0, s * 1.6, cz), (a * r * .55, s * 2.4, 0), .3, stl).parent = root
    for k in range(16):
        a = k / 16 * math.tau
        g = box('gond', (r * math.cos(a), 0, cz + r * math.sin(a) - 1.2), (1.6, 1.6, 1.8), yel, .2); g.parent = root
        box('groof', (r * math.cos(a), 0, cz + r * math.sin(a) - .2), (1.9, 1.9, .2), M('groofm', (.55, .2, .05), .6), .05).parent = root
    return root

def plate_pripyat():
    kit.sky(sun_elevation=9, sun_rotation=230, strength=.22, sun_lamp_energy=3.5)
    g = kit.terrain(300, 1.5, 6, kind='grass', seed=3); g.location.z = -.4
    soviet_block(-28, 70, 60, 46, 0, 1); soviet_block(40, 95, 50, 46, R(8), 2); soviet_block(-70, 120, 50, 46, R(-5), 3)
    ferris(8, 40, 12, R(18))
    box('plaza', (0, 25, .02), (80, 50, .04), noise_mat('cracked', (.2, .2, .19), (.35, .35, .33), 12, .9, .6), 0)
    r = random.Random(5)
    for k in range(70):
        x, y = r.uniform(-70, 70), r.uniform(12, 110)
        if abs(x - 8) < 9 and abs(y - 40) < 7: continue
        tree(x, y, r.uniform(5, 13), k, autumn=(k % 7 == 0))
    for k in range(40):   # weeds through the plaza
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r.uniform(.4, 1.2), location=(r.uniform(-30, 30), r.uniform(5, 45), .2))
        o = bpy.context.object; o.scale.z = .5; o.data.materials.append(noise_mat('weed', (.06, .14, .03), (.22, .3, .08), 3, .8, .6))
    kit.volume_cloud((0, 80, 6), (90, 40, 8), density=.06, color=(.9, .85, .75), kind='fog', seed=6)
    cam((-6, 2, 3.0), (8, 40, 11), 24)

# ================================================================== overgrown parking lot
def plate_parking():
    kit.sky(sun_elevation=6, sun_rotation=240, strength=.25, sun_lamp_energy=4)
    m = bpy.data.materials.new('lot'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); vr = N.new('ShaderNodeTexVoronoi'); vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs['Scale'].default_value = .35
    L.new(tc.outputs['Object'], vr.inputs['Vector'])
    crk = N.new('ShaderNodeMapRange'); crk.inputs['From Min'].default_value = 0; crk.inputs['From Max'].default_value = .035; L.new(vr.outputs['Distance'], crk.inputs['Value'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 25; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.06, .06, .065, 1); cr.color_ramp.elements[1].color = (.16, .16, .16, 1); L.new(nz.outputs['Fac'], cr.inputs['Fac'])
    mix = N.new('ShaderNodeMixRGB'); L.new(crk.outputs[0], mix.inputs['Fac']); mix.inputs[1].default_value = (.08, .16, .03, 1); L.new(cr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .85
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; L.new(crk.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0])
    box('lot', (0, 30, -.05), (120, 120, .1), m, 0)
    paint = M('stripe', (.75, .72, .6), .7)
    for k in range(-6, 7):
        box('pstr', (k * 3, 10, .003), (.12, 5.5, .006), paint, 0); box('pstr2', (k * 3, 22, .003), (.12, 5.5, .006), paint, 0)
    r = random.Random(11)
    for k in range(60):   # saplings + bushes in the cracks
        x, y = r.uniform(-20, 20), r.uniform(2, 50)
        if r.random() < .35: tree(x, y, r.uniform(1.5, 5), 100 + k, autumn=(k % 5 == 0))
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r.uniform(.3, .9), location=(x, y, .15))
            o = bpy.context.object; o.scale.z = .6; o.data.materials.append(noise_mat('weed', (.06, .14, .03), (.25, .32, .08), 3, .8, .6))
    car_body((-3, 10, 0), R(90), (.4, .35, .3), lights=False, door_open=False, rust=True)
    box('mall', (0, 62, 7), (70, 14, 14), noise_mat('mallw', (.45, .4, .35), (.6, .55, .48), 3, .9, .3), 0)
    box('mallband', (0, 54.9, 11), (70, .2, 2.2), M('band', (.15, .25, .35), .5), 0)
    for k in range(12): box('mwin', (-30 + k * 5.4, 54.9, 3.5), (4, .2, 5), M('mwin', (.02, .03, .04), .1), 0)
    for k in range(20): tree(r.uniform(-45, 45), r.uniform(56, 75), r.uniform(8, 15), 300 + k)
    cyl('lpole', (5, 16, 5), .12, 10, M('lpm', (.3, .2, .12), .8, .6), verts=10)
    cam((1.5, -3, 1.4), (-1, 20, 2.2), 24, 5.6, 9)

# ================================================================== rusted suspension bridge, middle span fallen
def plate_bridge():
    kit.sky(sun_elevation=3, sun_rotation=260, strength=.25, sun_lamp_energy=3.5)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); wt = bpy.context.object; wt.scale = (900, 900, 1)
    wt.data.materials.append(kit.mat_water('river', deep=(.0, .05, .06), clarity=3))
    rust = noise_mat('rust', (.22, .07, .03), (.48, .22, .09), 3, .85, .7, 10)
    stone = noise_mat('stone', (.32, .3, .27), (.5, .47, .42), 2, .9, .5)
    for x in (-60, 60):   # towers (masonry piers + rusting steel)
        box('pier', (x, 0, -2), (14, 22, 10), stone, .2)
        for s in (-8, 8): box('leg', (x, s, 28), (5, 4, 56), rust, .1)
        for z in (26, 54): box('xbeam', (x, 0, z), (5, 20, 3.5), rust, .1)
    for s in (-9, 9):   # decks from the banks, broken in the middle
        box('deckL', (-140, s * .55, 12), (140, 11, 2), rust, .1); box('deckR', (140, s * .55, 12), (140, 11, 2), rust, .1)
    box('spanL', (-46, 0, 12), (28, 11, 2), rust, .1); box('spanR', (46, 0, 12), (28, 11, 2), rust, .1)
    box('broken', (-22, 0, 4), (24, 11, 2), rust, .1, rot=(0, R(28), R(4)))   # hanging into the water
    box('broken2', (20, 2, 2), (18, 11, 2), rust, .1, rot=(R(6), R(-22), 0))
    cab = M('cable', (.12, .06, .03), .7, .6)
    for s in (-8, 8):   # main cables: sag between towers, snapped mid-span
        pts = [(-200, 12)] + [(-60 + k * 6, 56 - 40 * (1 - ((k * 6 - 60) / 60) ** 2)) for k in range(0, 8)]
        prev = (-200, 12)
        for (x, z) in [(-60, 56)] + pts[1:]:
            rod('mc', (prev[0], s, prev[1]), (x, s, z), .5, cab, 8); prev = (x, z)
        rod('mcdrop', (prev[0], s, prev[1]), (prev[0] + 8, s + 1, 2), .5, cab, 8)
        prev = (200, 12)
        for k in range(0, 5):
            x = 60 - k * 6; z = 56 - 40 * (1 - ((x - 60) / 60) ** 2) if k else 56
            rod('mc', (prev[0], s, prev[1]), (x, s, z), .5, cab, 8); prev = (x, z)
        for k in range(14):   # hangers
            x = -58 + k * 4
            if -36 < x < 36: continue
            z = 56 - 40 * (1 - ((abs(x) - 60) / 60) ** 2)
            rod('hg', (x, s, z), (x, s * .7, 13), .12, cab, 6)
    kit.volume_cloud((0, 60, 10), (200, 50, 10), density=.05, color=(1, .8, .65), kind='fog', seed=8)
    cam((-170, -95, 16), (10, 10, 24), 26)

# ================================================================== granite cliff (Mount Rushmore's granite, close)
def plate_granite():
    kit.sky(sun_elevation=12, sun_rotation=100, strength=.22, sun_lamp_energy=3.5)
    t = kit.terrain(200, 60, 8, kind='rock', seed=5, res=8); t.location = (0, 130, -12)
    nt = t.data.materials[0].node_tree
    for n in nt.nodes:
        if n.type == 'BUMP': n.inputs['Strength'].default_value = 1.0
    r = random.Random(2)
    for k in range(22): tree(r.uniform(-30, 30), r.uniform(15, 40), r.uniform(4, 8), 400 + k, mat=noise_mat('pine', (.02, .07, .03), (.06, .14, .05), 2, .8, .6))
    cam((0, -20, 4), (0, 120, 22), 30)

# ================================================================== Earth at night from orbit
def plate_earth():
    flat_world((0, 0, 0), 0)
    try: kit.world()
    except Exception: pass
    kit.earth(R=2.0, sun_dir=(1, .4, .1), face_lon=-85)
    kit.sun_lamp((1, .4, .1), 3.0, (1, .96, .9))
    cam((0, -6.2, 1.1), (-.3, 0, .55), 50)

if name.startswith('street'): plate_street()
elif name.startswith('skyline'): plate_skyline()
elif name.startswith('subway'): plate_subway()
elif name.startswith('nuke'): plate_nuke()
elif name == 'pripyat': plate_pripyat()
elif name == 'parking': plate_parking()
elif name == 'bridge': plate_bridge()
elif name == 'granite': plate_granite()
elif name == 'earth_night': plate_earth()
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
