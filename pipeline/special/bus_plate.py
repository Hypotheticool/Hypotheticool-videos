"""Mystery Short: "The empty bus counted one" (original fiction). One Cycles still per plate, animated in 2D by bus_anim.py.
python3 bus_plate.py <plate> [res_scale]  -> bus/plates/<plate>.png
Sets: the Route 9 night bus interior (aisle along +Y, the bus drives toward -Y; driver's cab front-left, folding doors front-right,
a red LED passenger counter over the door, yellow grab poles, cold strip lights, snowy night through the windows, fogged back window,
STOP REQUESTED sign), the bus outside on a snowy road, and the depot gate with the faceless night inspector."""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/bus/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 32)))
sc.cycles.adaptive_threshold = 0.05; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2; sc.cycles.volume_step_rate = 4.0

def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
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
def M(nm, col, rough=.5, metal=0.0, coat=0.0):
    return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)
def box(nm, loc, size, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = nm; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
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
MONO = None
for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
    if os.path.exists(fp): MONO = bpy.data.fonts.load(fp); break
def text3d(s, loc, size, mat, rot=(math.pi / 2, 0, 0), extrude=.004, mono=False):
    bpy.ops.object.text_add(location=loc, rotation=rot); t = bpy.context.object; t.data.body = s; t.data.size = size
    t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.extrude = extrude; t.data.materials.append(mat)
    if mono and MONO: t.data.font = MONO
    return t
def cast(spec):
    out = {}
    for who, d in spec.items():
        root, parts = kit.character(who, loc=d['loc'], height=d.get('h', 1.0))
        rx, ry, rz = d.get('rot', (0, 0, 0)); root.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(d.get('expr', 'neutral'))
        if d.get('seated'):
            for lg in ('leg_l', 'leg_r'): parts[lg].rotation_euler = (math.radians(-90), 0, 0)
        for limb, r in {**d.get('arms', {}), **d.get('legs', {})}.items(): parts[limb].rotation_euler = tuple(math.radians(a) for a in r)
        out[who] = (root, parts)
    return out

# ------------------------------------------------------------------ materials
def vinyl_floor():
    m = bpy.data.materials.new('floor'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.06, .065, .07, 1)
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], nz.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .18; mr.inputs['To Max'].default_value = .6; L.new(nz.outputs['Fac'], mr.inputs[0]); L.new(mr.outputs[0], bs.inputs['Roughness'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 90; L.new(tc.outputs['Object'], vo.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; L.new(vo.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m
def fabric(nm='seatfab', a=(.05, .09, .16), b=(.35, .12, .05)):
    """bus-seat moquette: dark blue with small orange flecks"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .9; bs.inputs['Sheen Weight'].default_value = .5
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 60; L.new(tc.outputs['Object'], vo.inputs[0])
    gt = N.new('ShaderNodeMath'); gt.operation = 'LESS_THAN'; gt.inputs[1].default_value = .12; L.new(vo.outputs['Distance'], gt.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(gt.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (*a, 1); mx.inputs[2].default_value = (*b, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color']); L.new(bs.outputs[0], o.inputs[0]); return m
def glass(nm='glass', frost=0.0, tint=(.75, .85, .95)):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Roughness'].default_value = .03 + frost; b.inputs['IOR'].default_value = 1.5
    b.inputs['Transmission Weight'].default_value = 1.0; return m
def led(nm='led', col=(1, .08, .03), k=14): return kit.mat_emit(nm, col, k)

# ------------------------------------------------------------------ the bus interior
BL = 9.6            # interior length (y from 0 to BL); front wall/windshield at y = 0
HW = 1.15           # half width
HT = 2.0            # interior height
ROWS = [2.1 + k * .78 for k in range(9)]
COUNTER = (.62, .06, 1.78)       # LED counter box over the front door area, facing back down the bus (+Y)

def night_outside(snowy=True, lamps=True):
    """what you see through the windows: deep blue night, a snow bank, distant warm street lamps"""
    sky = bpy.data.materials.new('outsky'); nt, N, L = kit.nodes(sky); o = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); r = ramp.color_ramp; r.elements[0].position = .0; r.elements[0].color = (.01, .015, .03, 1)
    r.elements[1].position = 1; r.elements[1].color = (.04, .07, .14, 1)
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 3; L.new(sep.outputs['Z'], mr.inputs[0])
    L.new(mr.outputs[0], ramp.inputs[0]); L.new(ramp.outputs[0], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
    L.new(em.outputs[0], o.inputs[0])
    for sx in (-1, 1): box('outside', (sx * (HW + 3.5), BL / 2, 1.5), (.05, BL + 12, 6), sky)
    box('outfront', (0, -6, 1.5), (14, .05, 6), sky)
    box('outback', (0, BL + 4, 1.5), (14, .05, 6), sky)
    snow = M('snowbank', (.55, .6, .72), .7)
    for sx in (-1, 1): box('bank', (sx * (HW + 2.2), BL / 2, .2), (2.6, BL + 12, .4), snow, .2)
    box('roadsnow', (0, -3.5, -.25), (8, 5, .1), snow)
    if lamps:
        r_ = random.Random(4)
        for k in range(7):
            sx = -1 if k % 2 else 1; y = -2 + k * 2.2
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.12, location=(sx * (HW + 3.0), y, 2.6)); bpy.context.object.data.materials.append(kit.mat_emit('slamp', (1, .62, .28), 30))
            point('sl', (sx * (HW + 2.8), y, 2.4), 150, (1, .6, .3), .2)

def bus_interior(counter='0', lights=1.0, driver=None, passengers=None, bell=False, door_open=False, back_fog=True):
    flat_world((.003, .005, .01), 1.0)
    night_outside()
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, BL / 2, 0)); f = bpy.context.object; f.scale = (HW * 2, BL + .4, 1); f.data.materials.append(vinyl_floor())
    box('aislestrip', (0, BL / 2 + .8, .004), (.06, BL - 1.6, .006), M('strip', (.5, .4, .05), .4))
    panel = M('panel', (.42, .45, .47), .45); wall_lo = M('walllo', (.12, .2, .26), .55); ceil = M('ceilp', (.62, .64, .63), .5)
    box('ceil', (0, BL / 2, HT + .03), (HW * 2 + .1, BL + .4, .06), ceil)
    # side walls: lower panel, window band (glass), upper panel, pillars between windows
    gl = glass('win', .0, (.6, .7, .85))
    for sx in (-1, 1):
        box('lo', (sx * (HW + .03), BL / 2 + .5, .45), (.06, BL - 1, .9), wall_lo)
        box('hi', (sx * (HW + .03), BL / 2, HT - .12), (.06, BL + .4, .3), panel)
        box('glass', (sx * (HW + .05), BL / 2 + .5, 1.33), (.02, BL - 1, .9), gl)
        for k in range(8):
            box('pillar', (sx * (HW + .02), 1.4 + k * 1.15, 1.33), (.07, .1, .92), panel)
        box('sill', (sx * (HW - .02), BL / 2 + .5, .9), (.08, BL - 1, .04), M('sillm', (.1, .1, .11), .4))
        # cold strip light along the ceiling edge + its light
        box('tube', (sx * (HW - .25), BL / 2, HT - .02), (.12, BL - .6, .03), kit.mat_emit('tube', (.75, .95, 1), 3 * lights + .02))
        if lights > 0:
            for k in range(4): area('tl', (sx * (HW - .3), 1.3 + k * 2.3, HT - .08), (sx * (HW - .3), 1.3 + k * 2.3, 0), 18 * lights, (.75, .95, 1), .6)
        # yellow stop-request strip above the windows
        box('bellstrip', (sx * (HW - .02), BL / 2 + .5, 1.84), (.03, BL - 1.2, .035), M('bellstrip', (.8, .6, .05), .4))
    # back wall with the back window (fogged)
    box('backlo', (0, BL + .2, .45), (HW * 2 + .1, .06, .9), wall_lo); box('backhi', (0, BL + .2, HT - .12), (HW * 2 + .1, .06, .3), panel)
    box('backwin', (0, BL + .21, 1.33), (HW * 2 - .1, .02, .9), glass('fog', .35 if back_fog else 0, (.75, .8, .9)))
    for sx in (-1, 1): box('bpost', (sx * (HW - .02), BL + .2, 1.33), (.06, .07, .92), panel)
    # back bench
    sf = fabric()
    box('bench', (0, BL - .25, .38), (HW * 2 - .1, .5, .12), sf, .03); box('benchback', (0, BL + .08, .68), (HW * 2 - .1, .1, .62), sf, .04)
    # seat pairs both sides, facing forward (-Y)
    frame = M('seatframe', (.2, .21, .23), .35, .8); yellow = M('pole', (.95, .68, .05), .25, .0, coat=.6)
    for y in ROWS:
        for sx in (-1, 1):
            xc = sx * (.35 + .4)
            box('cush', (xc, y, .38), (.78, .42, .1), sf, .03)
            box('back', (xc, y + .2, .7), (.78, .07, .58), sf, .03)
            box('shell', (xc, y + .245, .7), (.8, .02, .6), M('shellm', (.12, .14, .16), .4), .01)
            box('grab', (sx * .37, y + .23, 1.03), (.04, .05, .06), yellow)
            rod('leg', (xc, y, .33), (xc, y, 0), .025, frame, 8)
    for k, y in enumerate(ROWS[::2]):
        for sx in (-1, 1): rod('pole', (sx * .36, y + .25, 0), (sx * .36, y + .25, HT), .025, yellow, 16)
    rod('hrail1', (-.36, 1.2, HT - .15), (-.36, BL - .5, HT - .15), .02, yellow, 12); rod('hrail2', (.36, 1.2, HT - .15), (.36, BL - .5, HT - .15), .02, yellow, 12)
    # front: windshield, dash, driver's cab (left), folding doors (right)
    box('wshield', (0, -.22, 1.2), (HW * 2, .03, 1.2), glass('ws', 0, (.7, .8, .9)))
    box('frontlo', (0, -.2, .3), (HW * 2, .06, .6), wall_lo); box('fronthi', (0, -.2, HT - .1), (HW * 2, .06, .32), panel)
    box('dash', (-.55, .05, .62), (1.15, .5, .22), M('dash', (.04, .045, .05), .5), .03)
    for k in range(4): box('gauge', (-.85 + k * .12, .15, .74), (.07, .02, .05), led(f'g{k}', (.3, .8, 1), 3))
    # driver's seat + steering wheel (big flat bus wheel)
    dseat = M('dseat', (.07, .07, .08), .7)
    box('dcush', (-.62, .95, .42), (.55, .5, .12), dseat, .04); box('dback', (-.62, 1.22, .82), (.55, .1, .7), dseat, .05)
    rod('dpost', (-.62, .95, .36), (-.62, .95, 0), .04, frame)
    bpy.ops.mesh.primitive_torus_add(major_radius=.24, minor_radius=.025, location=(-.62, .38, .9), rotation=(math.radians(55), 0, 0))
    bpy.context.object.data.materials.append(M('wheel', (.02, .02, .02), .4)); bpy.ops.object.shade_smooth()
    rod('column', (-.62, .38, .9), (-.62, .2, .62), .03, M('col', (.03, .03, .03), .5))
    # cab partition (low glass screen behind the driver) and ticket machine
    box('screen', (-.32, 1.15, 1.2), (.03, .55, .9), glass('scr', .05, (.8, .9, 1)))
    box('ticket', (.05, 1.0, .95), (.2, .25, .3), M('tick', (.18, .2, .22), .3, .5), .02)
    box('tickscr', (.05, 1.12, 1.0), (.14, .01, .08), led('tscr', (.4, .9, .6), 2))
    # front doors (right side): two glass leaves, open or shut
    dg = glass('door', 0, (.7, .8, .9)); dfr = M('dfr', (.15, .16, .17), .4, .6)
    if door_open:
        for k, y in enumerate((.32, 1.28)): box('leaf', (HW - .15, y, 1.0), (.25, .03, 1.8), dg)
    else:
        for k, y in enumerate((.55, 1.05)): box('leaf', (HW + .02, y, 1.0), (.03, .5, 1.8), dg); box('lfr', (HW + .02, y, .1), (.04, .5, .2), dfr)
    box('step', (HW - .2, .8, .08), (.35, 1.0, .16), M('stepm', (.12, .12, .12), .6))
    box('stepedge', (HW - .37, .8, .165), (.03, 1.0, .01), M('edge', (.9, .7, .05), .3))
    # the LED passenger counter over the door, facing back down the bus
    cx, cy, cz = COUNTER
    box('ctrbox', (cx, cy, cz), (.42, .12, .2), M('ctrbox', (.02, .02, .022), .3), .015)
    box('ctrface', (cx, cy + .061, cz - .01), (.34, .004, .13), M('ctrface', (.05, .0, .0), .55))
    t = text3d(counter, (cx, cy + .066, cz - .012), .12, led('digit', (1, .06, .02), 30), rot=(math.pi / 2, 0, math.pi), extrude=.001, mono=True)
    text3d('PASSENGERS', (cx, cy + .066, cz + .072), .028, M('lbl', (.7, .7, .7), .4), rot=(math.pi / 2, 0, math.pi), extrude=.0005)
    if counter != ' ': point('ctrglow', (cx, cy + .2, cz), .8, (1, .1, .03), .05).visible_glossy = False
    # the STOP REQUESTED sign (front, above the aisle)
    box('stopsign', (.05, .1, HT - .2), (.6, .1, .14), M('ssbox', (.02, .02, .02), .3), .01)
    text3d('STOP REQUESTED', (.05, .152, HT - .2), .055, led('stop', (1, .25, .05), 40) if bell else M('stopoff', (.08, .03, .02), .4),
           rot=(math.pi / 2, 0, math.pi), extrude=.0005)
    if bell: point('stopglow', (.05, .4, HT - .25), 3, (1, .3, .05), .05)
    # stop buttons on every pole (red), one lit when the bell is pressed
    for k, y in enumerate(ROWS[::2]):
        for sx in (-1, 1):
            cyl('btnbase', (sx * .36, y + .25 - .035, 1.15), .035, .04, M('btnb', (.9, .7, .05), .3), rot=(math.pi / 2, 0, 0))
            cyl('btn', (sx * .36, y + .25 - .055, 1.15), .022, .015, led('btn', (1, .1, .05), 8 if (bell and k == 3 and sx == 1) else .6), rot=(math.pi / 2, 0, 0))
    # route sign inside, above the windshield
    box('routebox', (-.55, -.12, HT - .15), (.8, .1, .16), M('rb', (.02, .02, .02), .3))
    text3d('9  DEPOT', (-.55, -.065, HT - .15), .08, led('route', (1, .55, .1), 18), rot=(math.pi / 2, 0, math.pi), extrude=.0005, mono=True)
    if driver: cast(driver)
    if passengers: cast(passengers)
    haze(.025, (0, BL / 2, 1.0), (HW, BL / 2 + .3, 1.0), (.75, .9, 1))

KAI_DRIVE = dict(loc=(-.62, .95, .24), seated=True, h=1.05, rot=(0, 0, 0), arms={'arm_l': (-75, 0, -8), 'arm_r': (-75, 0, 8)})
def kai(expr='neutral', **over): d = dict(KAI_DRIVE); d['expr'] = expr; d.update(over); return {'kai': d}

# ------------------------------------------------------------------ the bus from outside
def bus_body(loc=(0, 0, 0), rotz=0.0, lit=True, empty=True):
    root = kit.link(bpy.data.objects.new('bus', None)); root.location = loc; root.rotation_euler.z = rotz
    def P(o): o.parent = root; return o
    paint = M('paint', (.55, .05, .04), .3, coat=.8); dark = M('trim', (.02, .02, .025), .4)
    P(box('body', (0, BL / 2 - .2, 1.45), (HW * 2 + .2, BL + .8, 2.5), paint, .12))
    P(box('skirt', (0, BL / 2 - .2, .35), (HW * 2 + .22, BL + .8, .3), dark, .05))
    winm = kit.mat_emit('buswin', (.45, .8, .9), .9 if lit else .05)
    for sx in (-1, 1):
        for k in range(8): P(box('win', (sx * (HW + .11), 1.0 + k * 1.15, 1.75), (.02, 1.0, .85), winm))
    P(box('wshield', (0, -.62, 1.55), (HW * 2, .02, 1.3), kit.mat_emit('wsl', (.25, .45, .55), .35) if lit else M('ws', (.02, .03, .05), .05)))
    P(box('routebox', (0, -.63, 2.48), (1.6, .02, .3), dark)); t = text3d('9  DEPOT', (0, -.645, 2.48), .2, led('rsign', (1, .55, .1), 25), rot=(math.pi / 2, 0, 0), mono=True); P(t)
    for sx in (-1, 1):
        hl = P(box('head', (sx * (HW - .2), -.63, .7), (.3, .03, .16), kit.mat_emit('hl', (1, .95, .85), 40)))
        sp = spot('beam', (sx * (HW - .2), -.8, .72), (sx * .3, -14, 0), 2500, (1, .93, .8), 50, .5, .1); P(sp)
        P(box('tail', (sx * (HW - .1), BL + .22, .8), (.2, .03, .3), kit.mat_emit('tail', (1, .05, .02), 12)))
    for (x, y) in ((-HW, 1.0), (HW, 1.0), (-HW, BL - 1.6), (HW, BL - 1.6)):
        P(cyl('tyre', (x, y, .5), .5, .35, M('tyre', (.02, .02, .02), .8), rot=(0, math.pi / 2, 0)))
    P(box('roofsnow', (0, BL / 2 - .2, 2.73), (HW * 2, BL + .6, .08), M('rsnow', (.8, .85, .92), .7), .04))
    if lit: P(point('inner', (0, BL / 2, 1.9), 300, (.7, .95, 1), 1.0))
    return root

def snowy_ground():
    snow = M('snow', (.7, .75, .85), .6)
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, 0)); bpy.context.object.data.materials.append(snow)
    road = M('road', (.05, .055, .065), .25, coat=.3)
    box('road', (0, 0, .005), (6, 120, .01), road)
    for k in range(30): box('line', (0, -50 + k * 4, .012), (.1, 1.6, .005), M('lane', (.6, .55, .3), .5))

def inspector(loc, rotz=0.0, clipboard=True, arm_up=False):
    """the night inspector: tall, long dark coat, peaked cap pulled low; the face is always in shadow (no face geometry at all)"""
    coat = M('coat', (.02, .022, .025), .7); root = kit.link(bpy.data.objects.new('insp', None)); root.location = loc; root.rotation_euler.z = rotz
    def P(o): o.parent = root; return o
    bpy.ops.mesh.primitive_cone_add(radius1=.36, radius2=.22, depth=1.35, location=(0, 0, .72), vertices=32); P(bpy.context.object).data.materials.append(coat); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.25, location=(0, 0, 1.4)); s = P(bpy.context.object); s.scale = (1.15, .8, .45); s.data.materials.append(coat)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.16, location=(0, 0, 1.62)); P(bpy.context.object).data.materials.append(kit.mat_emit('void', (0, 0, 0), 0))
    cyl('cap', (0, -.03, 1.75), .19, .08, M('capm', (.03, .035, .05), .5)).parent = root
    bpy.ops.mesh.primitive_cylinder_add(radius=.2, depth=.015, location=(0, -.12, 1.71)); v = P(bpy.context.object); v.scale = (1, .7, 1); v.rotation_euler.x = math.radians(-12)
    v.data.materials.append(M('visor', (.005, .005, .005), .2, coat=1))
    box('badge', (0, -.2, 1.76), (.06, .01, .04), M('badgem', (.85, .65, .25), .3, 1.0)).parent = root
    for sx in (-1, 1):
        up = arm_up and sx == 1
        hand = (sx * .3, -.32, 1.1) if up else (sx * .36, -.08, .85)
        P(rod('arm', (sx * .3, 0, 1.33), hand, .065, coat)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=hand); P(bpy.context.object).data.materials.append(M('glove', (.01, .01, .01), .5))
    if clipboard:
        c = (.12, -.36, 1.12) if arm_up else (.36, -.14, .78)
        b = box('clip', c, (.26, .02, .34), M('board', (.25, .14, .06), .6)); b.parent = root; b.rotation_euler.x = math.radians(15 if arm_up else -10)
        p = box('paper', (c[0], c[1] - .012, c[2] - .02), (.22, .004, .27), M('paper', (.85, .84, .78), .7)); p.parent = root; p.rotation_euler.x = b.rotation_euler.x
        box('clipm', (c[0], c[1] - .015, c[2] + .15), (.08, .01, .03), M('steel', (.7, .7, .72), .3, 1.0)).parent = root
    return root

def depot(insp_arm_up=False):
    flat_world((.005, .008, .016), 1.0)
    snowy_ground()
    iron = M('iron', (.08, .09, .1), .5, .7)
    # chain-link fence along x at y=0 with an open gate gap in the middle, two gate posts, a sodium lamp
    fence = bpy.data.materials.new('mesh'); fence.use_nodes = True; fb = fence.node_tree.nodes['Principled BSDF']
    fb.inputs['Base Color'].default_value = (.3, .32, .34, 1); fb.inputs['Metallic'].default_value = .8; fb.inputs['Alpha'].default_value = .35; fb.inputs['Roughness'].default_value = .4
    for sx in (-1, 1):
        box('fence', (sx * 6.5, 0, 1.2), (8, .02, 2.4), fence)
        rod('post', (sx * 2.5, 0, 0), (sx * 2.5, 0, 2.6), .08, iron)
        for k in range(1, 5): rod('fpost', (sx * (2.5 + k * 2), 0, 0), (sx * (2.5 + k * 2), 0, 2.4), .04, iron)
    rod('lamppost', (2.9, .3, 0), (2.9, .3, 4.8), .07, iron); rod('arm', (2.9, .3, 4.8), (1.8, .3, 4.9), .04, iron)
    bpy.ops.mesh.primitive_cone_add(radius1=.3, radius2=.1, depth=.25, location=(1.8, .3, 4.82)); bpy.context.object.data.materials.append(kit.mat_emit('sodium', (1, .55, .2), 25))
    spot('sodium', (1.8, .3, 4.7), (1.2, -.4, 0), 1600, (1, .55, .22), 70, .6, .2)
    # sign on the gate post
    box('sign', (-2.5, -.1, 2.2), (1.3, .05, .4), M('signm', (.85, .85, .8), .5))
    text3d('ROUTE 9 DEPOT', (-2.5, -.13, 2.2), .13, M('signink', (.05, .05, .1), .5))
    # the depot shed behind, a few dark buses parked
    box('shed', (0, 14, 3), (24, 6, 6), M('shed', (.1, .11, .13), .7)); box('shedmouth', (0, 10.98, 2.2), (14, .05, 4.2), M('mouth', (.003, .003, .004), .9))
    insp = inspector((.6, -1.2, 0), math.radians(8), arm_up=insp_arm_up)
    area('rim', (1.6, 1.5, 2.6), (.6, -1.2, 1.4), 120, (1, .6, .3), 1.0)
    area('sky', (0, 20, 15), (0, 0, 0), 300, (.35, .45, .8), 10)
    haze(.02, (0, 0, 3), (14, 14, 3.5), (.8, .85, 1))
    return insp

# ------------------------------------------------------------------ plates
def plate():
    cx, cy, cz = COUNTER
    if name in ('hook', 'ctr0', 'ctr4', 'ctr1_dim'):   # macro on the counter, the empty bus soft behind it
        digit = {'hook': '1', 'ctr0': '0', 'ctr4': '4', 'ctr1_dim': '1'}[name]
        bus_interior(counter=digit, lights=.5 if name == 'ctr1_dim' else 1.0)
        area('key', (cx - .5, cy + .9, cz - .3), (cx, cy, cz), 3, (.6, .8, 1), .4)
        cam((cx - .28, cy + .75, cz - .2), (cx + .02, cy, cz - .01), 42, 2.0)
    elif name == 'aisle_empty':     # from the front looking down the empty aisle to the fogged back window
        bus_interior(counter='1')
        cam((.05, .9, 1.35), (0, BL, 1.0), 24, 8)
    elif name == 'aisle_dim':       # same, half the lights out
        bus_interior(counter='1', lights=.35)
        cam((.05, .9, 1.35), (0, BL, 1.0), 24, 8)
    elif name == 'regulars':        # the regulars on board, nobody looking at the driver
        bus_interior(counter='4', passengers={
            'mia': dict(loc=(-.55, ROWS[1], .24), seated=True, expr='bored', rot=(0, 0, 25)),            # the nurse, looking out the window
            'nora': dict(loc=(.95, ROWS[3], .24), seated=True, expr='neutral', rot=(0, 0, -60)),         # the baker
            'leo': dict(loc=(-.95, ROWS[5], .24), seated=True, expr='bored', rot=(0, 0, 40), arms={'arm_l': (-60, 0, -10), 'arm_r': (-50, 0, 20)})})
        guitar((-.95 + .08, ROWS[5] - .25, .55))
        cam((.15, .7, 1.45), (-.1, ROWS[4], .8), 26, 5.6)
    elif name in ('reg_leo', 'reg_nora'):   # close on one regular
        bus_interior(counter='4', lights=.7, passengers={
            'mia': dict(loc=(-.55, ROWS[1], .24), seated=True, expr='bored', rot=(0, 0, 25)),
            'nora': dict(loc=(.95, ROWS[3], .24), seated=True, expr='neutral', rot=(0, 0, -60)),
            'leo': dict(loc=(-.95, ROWS[5], .24), seated=True, expr='bored', rot=(0, 0, 40), arms={'arm_l': (-60, 0, -10), 'arm_r': (-50, 0, 20)})})
        guitar((-.95 + .08, ROWS[5] - .25, .55))
        if name == 'reg_leo': cam((.15, ROWS[5] - 1.0, 1.15), (-.9, ROWS[5], .8), 32, 2.8)
        else: cam((-.15, ROWS[3] - 1.0, 1.15), (.95, ROWS[3], .8), 32, 2.8)
    elif name == 'kai_n':           # Kai at the wheel, three-quarter front, windshield and snow
        bus_interior(counter='0', driver=kai('neutral'))
        area('dash', (-.3, -.1, .8), (-.62, .95, 1.1), 6, (.4, .8, 1), .3)
        cam((-.3, -.12, 1.2), (-.62, .95, 1.02), 30, 2.8)
    elif name == 'kai_w':
        bus_interior(counter='1', driver=kai('worried', arms={'arm_l': (-75, 0, -8), 'arm_r': (-75, 0, 8)}))
        area('dash', (-.3, -.1, .8), (-.62, .95, 1.1), 6, (.4, .8, 1), .3)
        cam((-.3, -.12, 1.2), (-.62, .95, 1.02), 30, 2.8)
    elif name == 'kai_s':           # close: scared
        bus_interior(counter='1', driver=kai('scared', rot=(0, 0, 20)), lights=.5)
        area('red', (cx, cy + .3, cz), (-.62, .95, 1.1), 4, (1, .15, .05), .3)
        cam((-.25, .1, 1.12), (-.64, .92, 1.08), 38, 2.0)
    elif name == 'kai_happy':       # "goodnight" to everyone
        bus_interior(counter='0', driver=kai('happy', rot=(0, 0, 45), arms={'arm_l': (-75, 0, -8), 'arm_r': (-150, 0, 30)}), door_open=True)
        cam((.55, -.1, 1.3), (-.62, .95, 1.02), 30, 4)
    elif name == 'door_exit':       # Nora stepping off into the snow, back to the driver
        bus_interior(counter='1', door_open=True, driver=None, passengers={'nora': dict(loc=(HW - .2, .8, .16), expr='neutral', rot=(0, 0, 90))})
        area('snowlight', (HW + 2, .8, 2.0), (HW, .8, 1), 60, (.6, .75, 1), 1.5)
        cam((-.55, 1.6, 1.3), (HW, .7, 1.0), 26, 5.6)
    elif name == 'backwin':         # the fogged back window over the back bench (the handprint is added in 2D)
        bus_interior(counter='1', lights=.6)
        point('streetglow', (.6, BL + 3, 2.0), 400, (1, .6, .3), .5)
        cam((0, BL - 1.1, 1.3), (0, BL + .2, 1.33), 34, 2.8)
    elif name in ('bell_on', 'bell_off'):   # the STOP REQUESTED sign at the front, from mid-bus
        bus_interior(counter='1', bell=(name == 'bell_on'), lights=.5)
        cam((.1, 1.3, 1.55), (.05, .1, HT - .22), 40, 2.8)
    elif name == 'button_cu':       # a lit red stop button on a pole, nobody near it
        bus_interior(counter='1', bell=True, lights=.5)
        y = ROWS[::2][3] + .25
        cam((.75, y - .7, 1.25), (.36, y - .055, 1.15), 45, 1.8)
    elif name == 'seat_empty':      # the driver's seat, empty; the wheel; snow on the windshield
        bus_interior(counter='1', lights=.6)
        area('dash', (-.3, -.1, .8), (-.62, .95, 1.1), 6, (.4, .8, 1), .3)
        cam((-.3, -.12, 1.2), (-.62, .95, 1.02), 30, 2.8)
    elif name == 'mirror':          # the view in the driver's mirror: the whole aisle, and the driver's seat, all empty
        bus_interior(counter='1', lights=.6)
        cam((-.45, -.1, 1.85), (-.05, BL, .6), 15)
    elif name == 'ext':             # the bus on a snowy road at night, coming toward us
        flat_world((.01, .015, .03), 1.0); snowy_ground()
        bus_body((0, 0, 0), 0)
        for k in range(6):
            sx = -1 if k % 2 else 1; y = -6 + k * 7
            rod('pole', (sx * 4.5, y, 0), (sx * 4.5, y, 5), .06, M('lp', (.03, .03, .03), .5))
            bpy.ops.mesh.primitive_cone_add(radius1=.25, radius2=.1, depth=.3, location=(sx * 4.2, y, 5)); bpy.context.object.data.materials.append(kit.mat_emit('lg', (1, .6, .28), 20))
            point('lamp', (sx * 4.1, y, 4.8), 500, (1, .6, .28), .2)
        area('sky', (0, 30, 20), (0, 0, 0), 80, (.35, .45, .8), 12)
        haze(.008, (0, 0, 3), (12, 40, 3.5), (.8, .85, 1))
        cam((3.2, -11, 1.0), (.2, 1.0, 1.7), 30, 8)
    elif name == 'ext_far':         # driving away into the snow (the loop shot)
        flat_world((.01, .015, .03), 1.0); snowy_ground()
        bus_body((0, 4, 0), 0)
        area('sky', (0, 30, 20), (0, 0, 0), 200, (.35, .45, .8), 12)
        haze(.012, (0, 10, 3), (12, 40, 3.5), (.8, .85, 1))
        cam((-1.2, 22, 2.4), (0, 4, 1.4), 28, 8)
    elif name == 'gate':            # the inspector at the depot gate in the bus's headlights
        depot()
        for sx in (-1, 1): spot('hlb', (sx * .9, -9, .8), (.6, -1, 1.0), 900, (1, .93, .8), 30, .5, .1)
        cam((.2, -8.5, 1.9), (.5, -1, 1.3), 34, 8)
    elif name == 'gate_cu':         # the inspector raising his clipboard: under the cap, only darkness
        depot(insp_arm_up=True)
        for sx in (-1, 1): spot('hlb', (sx * .9, -9, .8), (.6, -1, 1.2), 900, (1, .93, .8), 30, .5, .1)
        cam((.3, -4.0, 1.5), (.62, -1.3, 1.4), 50, 4)

def guitar(loc):
    """a small acoustic guitar leaning by Leo's knees"""
    wood_ = M('gwood', (.45, .2, .06), .35, coat=.6)
    root = kit.link(bpy.data.objects.new('guitar', None)); root.location = loc; root.rotation_euler = (math.radians(-15), math.radians(20), 0)
    for (z, r) in ((-.1, .14), (.08, .11)):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=.08, location=(0, 0, z), rotation=(math.pi / 2, 0, 0), vertices=32); o = bpy.context.object; o.parent = root; o.data.materials.append(wood_)
    bpy.ops.mesh.primitive_cylinder_add(radius=.04, depth=.09, location=(0, -.045, -.04), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.parent = root; o.data.materials.append(M('hole', (.01, .01, .01), .9))
    n = box('neck', (0, 0, .38), (.05, .03, .46), M('neck', (.12, .06, .02), .5)); n.parent = root

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
