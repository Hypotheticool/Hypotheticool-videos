"""Story: Leo's car died on the train tracks. One Cycles still per plate (animated in 2D by rail_anim.py).
python3 rail_plate.py <plate> [res_scale]  -> rail/plates/<plate>.png (+ <plate>.json: screen points of lamps/headlights for 2D flashes)
A rural highway-rail grade crossing on a cold December night: a two-lane road (+Y) crosses a single track (X axis) on concrete crossing
panels, ballast + ties + rails, two flashing-light signals with crossbucks, gate arms and a blue-and-white ENS sign, snowy fields, pines,
one sodium lamp. The cartoon sedan from sink_plate.py is stalled across the rails, Leo driving, Mia beside him, Kai in the back.
A procedural freight locomotive (cast scale: the world is ~0.73x real, so ~16 m long, ~3.3 m tall) comes from -X, boxcars behind it.
  hook (train's-eye view: headlights blasting the stalled car, Leo terrified at the driver window), wide (establishing), signal (red lamps + bell),
  int_front (from the back seat: the far signal flashing through the windshield), cu_leo, cu_kai (calm), cu_mia (yelling),
  train_far (telephoto down the track: the train's lights), train_near (the locomotive nose, huge), out (cast out of the car on the crossing),
  run_wrong (Leo running down the tracks, train behind him), escape (cast running off the tracks at an angle toward the train),
  ens (the blue ENS sign), pass (the train crossing the road), safe (the cast safe in the snow, Mia on the phone, the train going by)"""
import sys, math, os, random, json
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/rail/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 36)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 6; sc.cycles.transparent_max_bounces = 12
random.seed(4)
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'sink_plate.py')).read()
exec(_src[_src.index('def area('):_src.index('# ------------------------------------------------------------------ the lake set')])
_b = open(os.path.join(HERE, 'brk_plate.py')).read()
exec(_b[_b.index('def night_sky('):_b.index('ROAD_W = 5.6')])                       # night_sky, asphalt_mat
exec(_b[_b.index('DRIVE = dict('):_b.index('def occupants(')])                     # DRIVE pose
exec(_b[_b.index('def hazards('):_b.index('# ------------------------------------------------------------------ plates')])   # hazards, ext_lights, footwell, txt, console

ROAD_W = 5.6; GAUGE = 1.05; CAR_X = 1.4
PTS = {}; CAM = [None]

def cast2(spec, parent=None):
    """like sink_plate.cast, plus leg poses (running) and per-character rotation"""
    out = cast({k: {kk: vv for kk, vv in d.items() if kk != 'legs'} for k, d in spec.items()}, parent)
    for who, d in spec.items():
        for lg, r in d.get('legs', {}).items(): out[who][1][lg].rotation_euler = tuple(math.radians(a) for a in r)
    return out

def proj(key, loc):
    if CAM[0] is None: return
    v = world_to_camera_view(sc, CAM[0], Vector(loc)); PTS.setdefault(key, []).append([round(v.x, 4), round(1 - v.y, 4), round(v.z, 2)])

def mat_stripes(nm, a, b, scale=4.0, axis='X'):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = axis; wv.inputs['Scale'].default_value = scale
    L.new(tc.outputs['Object'], wv.inputs['Vector']); st = N.new('ShaderNodeMath'); st.operation = 'GREATER_THAN'; st.inputs[1].default_value = .5; L.new(wv.outputs['Fac'], st.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(st.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (*a, 1); mx.inputs[2].default_value = (*b, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .4
    e = N.new('ShaderNodeEmission'); L.new(mx.outputs[0], e.inputs['Color']); e.inputs['Strength'].default_value = .12
    ad = N.new('ShaderNodeAddShader'); L.new(bs.outputs[0], ad.inputs[0]); L.new(e.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], o.inputs[0]); return m

def gravel_mat():
    m = bpy.data.materials.new('ballast'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 14; L.new(tc.outputs['Object'], vo.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); L.new(vo.outputs['Color'], cr.inputs['Fac']); cr.color_ramp.elements[0].color = (.07, .065, .06, 1); cr.color_ramp.elements[1].color = (.28, .27, .26, 1)
    L.new(cr.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .9
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; L.new(vo.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

# ------------------------------------------------------------------ the crossing set
def track(x0=-260, x1=260):
    """single track along X: ballast shoulder, wooden ties every 0.45 m (array), two steel rails (gauge ~1.05 m at cast scale)"""
    bal = box('ballast', ((x0 + x1) / 2, 0, -.05), (x1 - x0, 3.4, .24), gravel_mat(), .2)
    tie = box('tie', (x0, 0, .1), (.17, 1.9, .1), M('tie', (.09, .065, .045), .85), .01)
    ar = tie.modifiers.new('a', 'ARRAY'); ar.count = int((x1 - x0) / .45); ar.relative_offset_displace = (0, 0, 0); ar.use_relative_offset = False
    ar.use_constant_offset = True; ar.constant_offset_displace = (.45, 0, 0)
    steel = M('rail', (.32, .3, .29), .35, 1.0)
    for sy in (-GAUGE / 2, GAUGE / 2):
        box(f'rail{sy}', ((x0 + x1) / 2, sy, .19), (x1 - x0, .06, .09), steel, .005)
        box(f'railtop{sy}', ((x0 + x1) / 2, sy, .238), (x1 - x0, .07, .012), M('railtop', (.7, .7, .72), .15, 1.0), 0)
    # concrete crossing panels where the road crosses
    box('xpanel', (0, 0, .13), (ROAD_W + 1.2, 3.0, .2), M('xconc', (.3, .3, .31), .8), .02)

def road_and_fields(y0=-70, y1=90):
    asph = asphalt_mat(); paint_y = kit.mat_emit('yline', (1, .75, .2), .5); paint_w = kit.mat_emit('wline', (.9, .9, .9), .45)
    for (a, b) in ((y0, -1.5), (1.5, y1)):
        box(f'road{a}', (0, (a + b) / 2, .12), (ROAD_W + 1.2, b - a, .2), asph, 0)
        for sx in (-ROAD_W / 2, ROAD_W / 2): box(f'edge{a}{sx}', (sx, (a + b) / 2, .225), (.1, b - a, .01), paint_w, 0)
        n = int((b - a) / 6)
        for k in range(n): box(f'cl{a}{k}', (0, a + 3 + k * 6, .225), (.12, 3, .01), paint_y, 0)
    # RXR pavement marking + stop bars on the approach lane
    box('stopbar', (CAR_X, -6.2, .226), (ROAD_W / 2 - .3, .35, .01), paint_w, 0)
    for k, (dx, dy, rz) in enumerate(((0, -16, 35), (0, -16, -35))):
        box(f'xmark{k}', (CAR_X + dx, dy, .226), (.25, 4.0, .01), paint_w, 0, rot=(0, 0, math.radians(rz)))
    snow = snow_mat('snowfield')
    for sx in (-1, 1):
        box(f'field{sx}', (sx * (ROAD_W / 2 + 60.6), 10, .02), (120, 400, .1), snow, 0)
        bpy.ops.mesh.primitive_cube_add(location=(sx * (ROAD_W / 2 + 1.4), (y0 + y1) / 2, .08)); o = bpy.context.object
        o.scale = (.9, (y1 - y0) / 2, .2); bpy.ops.object.transform_apply(scale=True); o.modifiers.new('s', 'SUBSURF').levels = 3
        d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(f'berm{sx}', 'CLOUDS'); tx.noise_scale = 1.2; d.texture = tx; d.strength = .2; d.texture_coords = 'GLOBAL'
        o.data.materials.append(snow); bpy.ops.object.shade_smooth()
    # pines in clumps (kept off the track + road corridors), a fence line, two farm buildings with lit windows, distant ridges
    r = random.Random(7)
    for k in range(70):
        while True:
            x = r.uniform(-90, 90); y = r.uniform(-60, 120)
            if abs(y) > 9 and abs(x) > ROAD_W / 2 + 5: break
        pine((x, y, .05), r.uniform(5, 10), k + 50)
    post = M('fencepost', (.12, .09, .06), .9)
    for k in range(30):
        x = -10 - k * 3.0; cyl(f'fp{k}', (x, -9, .55), .05, 1.1, post, verts=8)
    box('fwire1', (-53.5, -9, .9), (87, .02, .02), post, 0); box('fwire2', (-53.5, -9, .55), (87, .02, .02), post, 0)
    for k, (x, y, rz) in enumerate(((-34, 26, 10), (40, -30, -20))):
        barn = M(f'barn{k}', (.25, .05, .04), .8); roof = M(f'roof{k}', (.12, .12, .14), .6)
        box(f'barn{k}', (x, y, 2.2), (9, 6, 4.4), barn, .05, rot=(0, 0, math.radians(rz)))
        box(f'roofa{k}', (x, y, 4.9), (9.4, 4.4, .2), roof, .02, rot=(math.radians(32), 0, math.radians(rz)))
        box(f'roofb{k}', (x, y, 4.9), (9.4, 4.4, .2), roof, .02, rot=(math.radians(-32), 0, math.radians(rz)))
        for j in range(2): box(f'win{k}{j}', (x - 2 + 4 * j, y - 3.02, 2.4), (1.0, .05, .8), kit.mat_emit(f'wl{k}{j}', (1, .7, .35), 6), 0, rot=(0, 0, math.radians(rz)))
        point(f'barnglow{k}', (x, y - 4, 2.4), 300, (1, .65, .35), .5)
    for k in range(3):
        ter = kit.terrain(size=400, height=40 + 15 * k, scale=1.0, kind='rock', seed=k + 2, res=6); ter.location = (-140 + 140 * k, 260 + 60 * k, -20)
        for mm in ter.data.materials:
            bs = [n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
            if bs: bs[0].inputs['Base Color'].default_value = (.02, .025, .035, 1)
    haze(.004, (0, 10, 6), (200, 200, 10), (.75, .82, 1))

def lamp_post(x, y, side):
    pole = M('pole', (.35, .36, .38), .4, .9)
    cyl(f'lp{x}{y}', (x, y, 2.6), .05, 5.2, pole, verts=12)
    box(f'la{x}{y}', (x - side * .6, y, 5.18), (1.2, .08, .06), pole, .01)
    box(f'lg{x}{y}', (x - side * 1.15, y, 5.08), (.34, .18, .05), kit.mat_emit('sodium', (1, .55, .18), 30), 0)
    li = bpy.data.lights.new(f'sl{x}{y}', 'SPOT'); li.energy = 700; li.spot_size = math.radians(120); li.spot_blend = .7; li.color = (1, .62, .3); li.shadow_soft_size = .2
    o = kit.link(bpy.data.objects.new(f'sl{x}{y}', li)); o.location = (x - side * 1.15, y, 5.0)

def ens_sign(loc, rz=0):
    """the blue-and-white Emergency Notification System sign: phone number + the crossing's US DOT number (6 digits + a letter).
    The number shown is a fictional 555 number."""
    x, y, z = loc; root = kit.link(bpy.data.objects.new('ens', None)); root.location = loc; root.rotation_euler = (0, 0, math.radians(rz))
    blue = M('ensblue', (.02, .12, .5), .35); white = kit.mat_emit('enswhite', (1, 1, 1), .6)
    b = box('ensbg', (0, 0, 0), (.92, .025, .5), blue, .01, parent=root)
    box('ensborder', (0, .004, 0), (.96, .02, .54), M('ensframe', (.9, .9, .92), .4), .01, parent=root)
    for k, (s, sz) in enumerate((('REPORT EMERGENCY', .07), ('OR PROBLEM TO', .07), ('1-800-555-0123', .1), ('CROSSING 712 345K', .075))):
        t = txt(s, (0, -.02, .17 - k * .115), sz, white); t.parent = root; t.location = (0, -.02, .17 - k * .115)
    return root

def signal(loc, face_deg, gate=True, gate_len=3.0, lit=1.0, tag='sig'):
    """flashing-light signal: mast, crossbuck, two red lamps with black backplates + hoods, a bell, a striped gate arm lowered across the lane.
    Faces -Y in local frame (toward approaching traffic)."""
    root = kit.link(bpy.data.objects.new(tag, None)); root.location = loc; root.rotation_euler = (0, 0, math.radians(face_deg))
    mast = M('mast', (.6, .6, .62), .35, 1.0); black = M('black', (.01, .01, .012), .6); white = M('xbuck', (.92, .92, .9), .35)
    cyl(f'{tag}mast', (0, 0, 1.9), .07, 3.8, mast, verts=16, parent=root)
    box(f'{tag}base', (0, 0, .15), (.5, .5, .3), M('sigbase', (.3, .3, .3), .8), .02, parent=root)
    for k, a in enumerate((45, -45)):   # crossbuck
        box(f'{tag}xb{k}', (0, -.1, 3.45), (1.5, .02, .26), black, .01, rot=(0, math.radians(a), 0), parent=root)
        box(f'{tag}xw{k}', (0, -.115, 3.45), (1.44, .02, .21), white, .01, rot=(0, math.radians(a), 0), parent=root)
    box(f'{tag}bar', (0, -.06, 2.55), (1.3, .08, .08), mast, .01, parent=root)
    red = kit.mat_emit(f'{tag}red', (1, .04, .02), 40 * lit)
    for k, sx in enumerate((-.5, .5)):
        cyl(f'{tag}bp{k}', (sx, -.12, 2.55), .3, .03, black, rot=(math.radians(90), 0, 0), verts=32, parent=root)
        cyl(f'{tag}lens{k}', (sx, -.15, 2.55), .14, .04, red, rot=(math.radians(90), 0, 0), verts=32, parent=root)
        bpy.ops.mesh.primitive_cylinder_add(radius=.16, depth=.22, location=(sx, -.27, 2.6), rotation=(math.radians(90), 0, 0), vertices=24)
        hood = bpy.context.object; hood.parent = root; hood.data.materials.append(black)
        bmd = hood.modifiers.new('s', 'SOLIDIFY'); bmd.thickness = .015
        if lit > .05:
            li = bpy.data.lights.new(f'{tag}rl{k}', 'POINT'); li.energy = 60 * lit; li.color = (1, .06, .03); li.shadow_soft_size = .1
            o = kit.link(bpy.data.objects.new(f'{tag}rl{k}', li), root); o.location = (sx, -.45, 2.55)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.16, location=(0, -.04, 3.98)); bell = bpy.context.object; bell.scale = (1, 1, .7); bell.parent = root; bell.data.materials.append(black)
    if gate:
        arm = box(f'{tag}gate', (-gate_len / 2 - .2, -.35, 1.05), (gate_len, .09, .09), mat_stripes(f'{tag}stripe', (.9, .9, .9), (.85, .05, .04), 2.5), .02, parent=root)
        for k in range(3):
            box(f'{tag}gl{k}', (-.6 - k * (gate_len / 3), -.41, 1.15), (.1, .03, .1), kit.mat_emit(f'{tag}glm{k}', (1, .05, .02), 25 * lit), .01, parent=root)
        box(f'{tag}cw', (.5, -.35, 1.05), (.5, .3, .3), mast, .02, parent=root)
    return root

def world_pt(root, local):
    return root.matrix_world @ Vector(local)

def loco(x_front, y=0.0, lights=True, cars=4, glow=1.0):
    """freight locomotive heading +X (front at x_front), cast scale. Navy body, yellow/black nose chevrons, cab with windows,
    long hood with radiator grilles, walkway + handrails, two 3-axle trucks, fuel tank, snowplow pilot, headlight pair + ditch lights.
    Boxcars follow behind (-X)."""
    root = kit.link(bpy.data.objects.new('loco', None)); root.location = (x_front, y, .22)
    navy = M('loconavy', (.035, .06, .11), .45, 0, coat=.6); yel = M('locoyel', (1, .72, .05), .4); blk = M('locoblk', (.012, .012, .014), .6)
    steel = M('locosteel', (.22, .22, .23), .5, 1.0); glass = M('locoglass', (.02, .03, .04), .05)
    zdeck = 1.25
    box('frame', (-8, 0, zdeck - .15), (16, 2.3, .3), blk, .02, parent=root)
    box('deck', (-8, 0, zdeck + .02), (16, 2.36, .05), steel, .01, parent=root)
    box('longhood', (-10.0, 0, zdeck + 1.0), (11.0, 1.55, 2.0), navy, .06, parent=root)
    box('cab', (-3.1, 0, zdeck + 1.15), (2.6, 2.3, 2.3), navy, .06, parent=root)
    box('cabroof', (-3.1, 0, zdeck + 2.34), (2.7, 2.36, .1), blk, .03, parent=root)
    box('nose', (-1.05, 0, zdeck + .55), (1.5, 2.0, 1.1), navy, .08, parent=root)
    for k in range(5):   # chevrons on the nose front
        box(f'chev{k}', (-.29, -.55 + k * .28, zdeck + .55), (.03, .14, 1.0), yel if k % 2 == 0 else blk, 0, parent=root)
    box('stripe', (-8, -1.185, zdeck - .1), (16, .02, .14), yel, 0, parent=root); box('stripe2', (-8, 1.185, zdeck - .1), (16, .02, .14), yel, 0, parent=root)
    for sx in (-1, 1):
        box(f'cabwin{sx}', (-1.83, sx * .5, zdeck + 1.65), (.04, .8, .7), glass, .01, parent=root)
        box(f'sidewin{sx}', (-3.0, sx * 1.16, zdeck + 1.6), (1.2, .03, .7), glass, .01, parent=root)
    box('cabglow', (-3.3, 0, zdeck + 1.4), (.5, .5, .2), kit.mat_emit('cabg', (1, .6, .3), 2), 0, parent=root)
    for k in range(6):   # radiator grilles + doors on the long hood
        box(f'grille{k}', (-6.2 - k * 1.5, -.79, zdeck + 1.0), (1.1, .02, 1.3), M('grill', (.02, .03, .05), .5), 0, parent=root)
        box(f'grillr{k}', (-6.2 - k * 1.5, .79, zdeck + 1.0), (1.1, .02, 1.3), M('grill', (.02, .03, .05), .5), 0, parent=root)
    box('stack', (-7.5, 0, zdeck + 2.1), (.5, .3, .2), blk, .02, parent=root)
    rail = M('handrail', (.95, .75, .1), .4)
    for sx in (-1, 1):
        box(f'hr{sx}', (-9.5, sx * 1.12, zdeck + .9), (12, .03, .03), rail, 0, parent=root)
        for k in range(9): box(f'hp{sx}{k}', (-4 - k * 1.4, sx * 1.12, zdeck + .45), (.03, .03, .9), rail, 0, parent=root)
    # pilot / snowplow
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, .65)); pl = bpy.context.object; pl.scale = (.3, 1.15, .4); pl.parent = root
    bm = bmesh.new(); bm.from_mesh(pl.data)
    for v in bm.verts:
        if v.co.x > 0 and v.co.z < 0: v.co.x += .9
    bm.to_mesh(pl.data); bm.free(); pl.data.materials.append(yel)
    box('coupler', (.3, 0, .9), (.4, .25, .2), blk, .02, parent=root)
    # trucks + wheels + fuel tank
    for tx in (-3.6, -12.4):
        box(f'truck{tx}', (tx, 0, .62), (3.4, 2.0, .5), blk, .04, parent=root)
        for k in (-1, 0, 1):
            for sx in (-1, 1): cyl(f'wh{tx}{k}{sx}', (tx + k * 1.1, sx * GAUGE / 2, .4), .38, .12, steel, rot=(math.radians(90), 0, 0), verts=28, parent=root)
    cyl('fuel', (-8, 0, .72), .55, 4.2, blk, rot=(0, math.radians(90), 0), verts=32, parent=root)
    lights_at = []
    if lights:
        hm = kit.mat_emit('locohl', (1, .95, .82), 60 * glow)
        for sx in (-.18, .18):   # main headlight pair above the cab windows... on the nose top
            cyl(f'hl{sx}', (-.28, sx, zdeck + 1.15), .1, .05, hm, rot=(0, math.radians(90), 0), verts=24, parent=root); lights_at.append((-.25, sx, zdeck + 1.15))
        for sx in (-.95, .95):   # ditch lights on the pilot
            cyl(f'dl{sx}', (.35, sx, 1.0), .09, .05, hm, rot=(0, math.radians(90), 0), verts=24, parent=root); lights_at.append((.36, sx, 1.0))
        for k, (px, py, pz) in enumerate(lights_at):
            li = bpy.data.lights.new(f'lbeam{k}', 'SPOT'); li.energy = 9000 * glow; li.spot_size = math.radians(34); li.spot_blend = .5; li.color = (1, .94, .82); li.shadow_soft_size = .05
            o = kit.link(bpy.data.objects.new(f'lbeam{k}', li), root); o.location = (px + .2, py, pz); o.rotation_euler = (0, math.radians(-90), 0)
    # boxcars behind
    rust = [M('bc0', (.25, .07, .04), .7), M('bc1', (.12, .15, .2), .7), M('bc2', (.3, .18, .06), .7)]
    for c in range(cars):
        x0 = -16.6 - c * 11.6; m = rust[c % 3]
        box(f'bc{c}', (x0 - 5.6, 0, 2.15), (11.0, 2.2, 2.7), m, .04, parent=root)
        for k in range(10): box(f'rib{c}{k}', (x0 - 1 - k * 1.05, -1.11, 2.15), (.06, .03, 2.6), m, 0, parent=root)
        box(f'door{c}', (x0 - 5.6, -1.12, 1.95), (2.2, .03, 2.2), M('bcdoor', (.08, .08, .09), .7), 0, parent=root)
        for tx in (-1.5, -9.7):
            box(f'bt{c}{tx}', (x0 + tx, 0, .55), (2.0, 1.8, .4), blk, .03, parent=root)
            for k in (-.5, .5):
                for sx in (-1, 1): cyl(f'bw{c}{tx}{k}{sx}', (x0 + tx + k * 1.4, sx * GAUGE / 2, .35), .3, .1, steel, rot=(math.radians(90), 0, 0), verts=20, parent=root)
    bpy.context.view_layer.update()
    return root, [tuple(root.matrix_world @ Vector(p)) for p in lights_at]

def occ(leo='scared', mia='worried', kai='scared'):
    return {'leo': dict(loc=(-.38, .02, .3), seated=True, expr=leo, **DRIVE), 'mia': dict(loc=(.38, .02, .3), seated=True, expr=mia),
            'kai': dict(loc=(0, -.86, .3), seated=True, expr=kai)}

def crossing_set(car_on=True, train_x=None, cars=4, occ_expr=None, lit=0.5, glow=1.0):
    night_sky(); track(); road_and_fields()
    s1 = signal((ROAD_W / 2 + 1.0, -2.6, .2), 0, tag='sigA', lit=lit)           # for our lane (heading +Y), gate across our lane
    s2 = signal((-(ROAD_W / 2 + 1.0), 2.6, .2), 180, tag='sigB', lit=lit)       # far side, for the other lane
    ens = ens_sign((ROAD_W / 2 + 1.0 + .0, -2.6 - .1, 1.75), 0)
    lamp_post(-(ROAD_W / 2 + 1.6), -9, -1)
    out = {'s1': s1, 's2': s2}
    if car_on:
        root, ppl = car((CAR_X, 0, .24), (0, 0, 0), occupants=occ(*(occ_expr or ('scared', 'worried', 'smirk')))); out['car'] = root
    if train_x is not None:
        lr, lp = loco(train_x, cars=cars, glow=glow); out['loco'] = lr; out['hl'] = lp
    return out

def sig_pts(st):
    bpy.context.view_layer.update()
    for tag in ('sigA', 'sigB'):
        r = bpy.data.objects[tag]
        for k, sx in enumerate((-.5, .5)): proj(f'{tag}_{k}', world_pt(r, (sx, -.18, 2.55)))

def cab_lights(red=1.0):
    point('dome', (0, .35, 1.36), 4, (1, .72, .45), .03); point('dashglow', (0, .55, .95), 10, (1, .6, .3), .1)
    area('redwash', (0, 4, 2.2), (0, 0, 1), 220 * red, (1, .08, .05), 2)
    area('moon', (-3, -2, 3), (0, 0, 1), 120, (.45, .6, 1), 3)

def setcam(*a, **k):
    c = cam(*a, **k); CAM[0] = c; return c

# ------------------------------------------------------------------ plates
if name == 'hook':      # the locomotive bearing down, headlights blazing, on the stalled car; Leo, Mia, Kai terrified through the windshield
    st = crossing_set(train_x=-3.0, cars=2, occ_expr=('scared', 'scared', 'scared'), glow=1.6)
    area('facekey', (5.0, 2.2, 1.6), (CAR_X, .2, 1.2), 260, (1, .85, .7), 1.5)
    area('rimred', (5, -2, 2.5), (CAR_X, 0, 1.0), 300, (1, .08, .04), 2)
    setcam((5.6, 2.6, 1.05), (-2.6, -.5, 1.55), 22, 4.0, 4.6); [proj('trainhl', p) for p in st['hl']]; sig_pts(st)
elif name == 'wide':
    st = crossing_set(train_x=-175, cars=3, occ_expr=('scared', 'worried', 'smirk'))
    area('carkey', (6, -6, 5), (CAR_X, 0, .8), 500, (1, .6, .35), 3)
    setcam((12, -6.5, 3.8), (-12, 2.5, .4), 24); sig_pts(st); [proj('trainhl', p) for p in st['hl']]
elif name == 'signal':
    st = crossing_set(occ_expr=('scared', 'worried', 'smirk'))
    area('mastkey', (5.5, -6, 1.2), (ROAD_W / 2 + 1, -2.6, 2.6), 200, (1, .6, .35), 2)
    setcam((ROAD_W / 2 + 2.2, -5.4, .9), (ROAD_W / 2 + .6, -2.2, 2.75), 30, 2.4); sig_pts(st)
elif name == 'int_front':
    st = crossing_set(occ_expr=('scared', 'worried', 'smirk'))
    for o in list(bpy.data.objects):
        if o.name.startswith('kai'): pass
    for ch in bpy.data.objects['kai'].children_recursive: ch.hide_render = True
    cab_lights(1.0)
    setcam((CAR_X, -.95, 1.5), (CAR_X - .2, 8, 1.35), 22); sig_pts(st)
elif name in ('cu_leo', 'cu_kai', 'cu_mia'):
    ex = {'cu_leo': ('scared', 'worried', 'smirk'), 'cu_kai': ('scared', 'worried', 'smirk'), 'cu_mia': ('scared', 'angry', 'neutral')}[name]
    st = crossing_set(occ_expr=ex); cab_lights(1.0)
    if name == 'cu_leo': setcam((CAR_X + .05, .62, 1.37), (CAR_X - .38, 0, 1.29), 26, 2.8)
    elif name == 'cu_mia': setcam((CAR_X - .05, .62, 1.37), (CAR_X + .38, 0, 1.29), 26, 2.8)
    else: setcam((CAR_X, .28, 1.44), (CAR_X, -.86, 1.24), 28, 2.6)
elif name == 'train_far':   # standing on the crossing, telephoto down the track toward the train's lights
    st = crossing_set(car_on=False, train_x=-95, cars=5)
    setcam((-3.0, .2, 1.3), (-95, 0, 1.6), 85, 5.6, 60); [proj('trainhl', p) for p in st['hl']]
elif name == 'train_near':
    st = crossing_set(car_on=False, train_x=-14, cars=3)
    area('lokey', (-6, -6, 4), (-16, 0, 2), 900, (1, .6, .35), 4); area('lorim', (-20, 6, 5), (-16, 0, 2), 700, (.45, .6, 1), 4)
    setcam((-9.6, -2.3, .6), (-14.6, .2, 2.1), 20); [proj('trainhl', p) for p in st['hl']]
elif name == 'out':     # the cast out of the car, on the crossing beside it, Mia pointing
    st = crossing_set(car_on=True, occ_expr=None)
    for o in list(bpy.data.objects):
        if o.parent and o.parent.name == 'car' and o.name in ('leo', 'mia', 'kai'): pass
    # rebuild with empty car: cheap trick, hide seated cast
    for who in ('leo', 'mia', 'kai'):
        r = bpy.data.objects.get(who)
        if r:
            for ch in r.children_recursive: ch.hide_render = True
            r.hide_render = True
    cast2({'mia': dict(loc=(CAR_X + 1.4, -1.3, .25), rot=(0, 0, 200), expr='angry', arms={'arm_l': (0, 0, -20), 'arm_r': (-80, 0, 50)}),
           'leo': dict(loc=(CAR_X - .2, -2.1, .25), rot=(0, 0, 170), expr='scared', arms={'arm_l': (-40, 0, -30), 'arm_r': (-40, 0, 30)}),
           'kai': dict(loc=(CAR_X + .7, -2.4, .25), rot=(0, 0, 150), expr='worried')})
    area('outkey', (4, -6, 3), (CAR_X, -1.5, .7), 260, (1, .6, .35), 3); area('outred', (5, -2, 2.5), (CAR_X, -1.5, .7), 200, (1, .07, .04), 2)
    setcam((CAR_X + 1.0, -6.8, .8), (CAR_X - .2, -.6, .9), 28, 4.0); sig_pts(st)
elif name == 'run_wrong':   # Leo running down the tracks toward the camera, away from the train coming behind him
    st = crossing_set(train_x=-70, cars=3)
    for who in ('leo', 'mia', 'kai'):
        r = bpy.data.objects.get(who)
        if r:
            for ch in r.children_recursive: ch.hide_render = True
    cast2({'leo': dict(loc=(9.0, .0, .25), rot=(-12, 0, 90), expr='scared', arms={'arm_l': (60, 0, -20), 'arm_r': (-70, 0, 20)}, legs={'leg_l': (50, 0, 0), 'leg_r': (-45, 0, 0)})})
    area('runkey', (12, -3, 2.5), (9, 0, .7), 160, (1, .6, .35), 2); area('runrim', (6, 2, 1.5), (9, 0, .7), 120, (1, .1, .05), 1.5)
    setcam((13.5, .45, .85), (0, 0, 1.0), 30, 4.0, 4.5); [proj('trainhl', p) for p in st['hl']]
elif name == 'escape':  # all three running off the tracks at an angle, toward the side the train is coming from
    st = crossing_set(train_x=-55, cars=3)
    for who in ('leo', 'mia', 'kai'):
        r = bpy.data.objects.get(who)
        if r:
            for ch in r.children_recursive: ch.hide_render = True
    run = dict(arms={'arm_l': (60, 0, -20), 'arm_r': (-70, 0, 20)}, legs={'leg_l': (50, 0, 0), 'leg_r': (-45, 0, 0)})
    cast2({'mia': dict(loc=(-1.6, -4.8, .1), rot=(-12, 0, 135), expr='worried', **run),
           'kai': dict(loc=(-.6, -3.6, .1), rot=(-12, 0, 135), expr='scared', **run),
           'leo': dict(loc=(.4, -2.6, .15), rot=(-12, 0, 135), expr='scared', **run)})
    area('esckey', (3, -9, 4), (-.8, -3.8, .6), 420, (1, .6, .35), 3)
    setcam((2.8, -9.2, 2.0), (-1.4, -3.0, .6), 26); [proj('trainhl', p) for p in st['hl']]; sig_pts(st)
elif name == 'ens':
    st = crossing_set(occ_expr=('scared', 'worried', 'smirk'))
    area('enskey', (ROAD_W / 2 + 1, -5.0, 2.0), (ROAD_W / 2 + 1, -2.7, 1.75), 90, (1, .85, .7), 1.5)
    setcam((ROAD_W / 2 + .75, -4.25, 1.85), (ROAD_W / 2 + 1.0, -2.7, 1.75), 34, 2.8); sig_pts(st)
elif name in ('pass', 'safe'):
    st = crossing_set(car_on=False, train_x=7 if name == 'pass' else 30, cars=5)
    if name == 'pass':
        area('passkey', (-6, -12, 4), (0, 0, 2), 900, (1, .6, .35), 5)
        setcam((-1.5, -8.5, 1.0), (3.0, 0, 2.2), 22); sig_pts(st)
    else:
        cast2({'mia': dict(loc=(-11.0, -9.0, .1), rot=(0, 0, 160), expr='worried', arms={'arm_l': (0, 0, -15), 'arm_r': (-150, 0, 40)}),
               'leo': dict(loc=(-12.3, -9.6, .1), rot=(0, 0, 190), expr='scared', arms={'arm_l': (-60, 0, -30), 'arm_r': (-60, 0, 30)}),
               'kai': dict(loc=(-10.0, -9.9, .1), rot=(0, 0, 175), expr='surprised')})
        box('phone', (-11.12, -9.0, .93), (.03, .06, .11), kit.mat_emit('phonescr', (.6, .85, 1), 3), .005)
        area('safekey', (-8, -14, 2.5), (-11.2, -9.3, .7), 260, (1, .6, .35), 2.5); area('safered', (-6, -5, 2), (-11.2, -9.3, .7), 120, (1, .07, .04), 2)
        area('trainwash', (-4, -6, 3), (0, 0, 2), 700, (1, .6, .35), 6)
        setcam((-10.7, -13.6, .95), (-10.9, -6.0, 1.05), 26, 4.0, 4.3); sig_pts(st)

sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
json.dump(PTS, open(f'{OUT}/{name}.json', 'w'))
print('WROTE', sc.render.filepath)
