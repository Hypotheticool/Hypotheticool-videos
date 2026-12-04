"""Story: Leo hit black ice on the bridge. One Cycles still per plate (animated in 2D by blkice_anim.py).
python3 blkice_plate.py <plate> [res_scale]  -> blkice/plates/<plate>.png
Snowy night: a two-lane road over a concrete bridge (jersey barriers, sodium lamps, a frozen creek far below), a yellow
BRIDGE ICES BEFORE ROAD sign, the cartoon sedan from sink_plate.py with Leo driving, Mia in the passenger seat, Kai in the back.
The bridge deck carries a clear, glassy ice glaze (black ice) that mirrors the lamps; the approach road is dry, rougher asphalt.
  spin (hook: the car sideways on the bridge, headlights at the camera), approach (wide: heading for the bridge + sign), sign (the sign),
  rear (chase cam on the bridge), rear_slide (chase cam, back end swung out), side (side view of the bridge over the gorge),
  int_front (from the back seat), cu_leo, cu_mia, cu_kai, cu_leo_ok (Leo relieved), stopped (stopped past the bridge, hazards on),
  ice_macro (road-level macro: a clear ice layer over the dark asphalt and the yellow line), pedals (footwell)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/blkice/plates'; os.makedirs(OUT, exist_ok=True)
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

ROAD_W = 5.6
B0, B1 = 6.0, 70.0      # bridge span along +Y

def ice_mat():
    """black ice: a clear, glassy glaze over dark asphalt. Mirror-like where it's smooth, tiny frost speckles"""
    m = bpy.data.materials.new('blackice'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.022, .025, .03, 1)
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .5; nz.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], nz.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .35; mr.inputs['From Max'].default_value = .65
    mr.inputs['To Min'].default_value = .01; mr.inputs['To Max'].default_value = .09; L.new(nz.outputs['Fac'], mr.inputs[0]); L.new(mr.outputs[0], bs.inputs['Roughness'])
    for k, v in (('Coat Weight', 1.0), ('Coat Roughness', .01), ('Coat IOR', 1.31)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    gr = N.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 40; L.new(tc.outputs['Object'], gr.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .06; L.new(gr.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def dry_asphalt():
    m = asphalt_mat(); bs = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    mr = [n for n in m.node_tree.nodes if n.type == 'MAP_RANGE'][0]; mr.inputs['To Min'].default_value = .5; mr.inputs['To Max'].default_value = .75
    return m

def snow_bank(nm, loc, size):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = nm; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 2
    d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(nm + 't', 'CLOUDS'); tx.noise_scale = .6; d.texture = tx; d.strength = .15
    o.data.materials.append(bpy.data.materials.get('snowbank') or snow_mat('snowbank')); bpy.ops.object.shade_smooth(); return o

def lamp_post(x, y, side):
    pole = M('pole', (.35, .36, .38), .4, .9)
    cyl(f'lp{x}{y}', (x, y, 2.4), .05, 4.8, pole, verts=12)
    box(f'la{x}{y}', (x - side * .55, y, 4.78), (1.1, .08, .06), pole, .01)
    box(f'lh{x}{y}', (x - side * 1.05, y, 4.72), (.36, .2, .08), pole, .02)
    box(f'lg{x}{y}', (x - side * 1.05, y, 4.67), (.3, .16, .02), kit.mat_emit('sodium', (1, .55, .18), 30), 0)
    li = bpy.data.lights.new(f'sl{x}{y}', 'SPOT'); li.energy = 520; li.spot_size = math.radians(110); li.spot_blend = .7; li.color = (1, .62, .3); li.shadow_soft_size = .2
    o = kit.link(bpy.data.objects.new(f'sl{x}{y}', li)); o.location = (x - side * 1.05, y, 4.6); o.rotation_euler = (0, 0, 0)

def road(y0=-60, y1=160, lamps=True, pines=50):
    """two-lane road along +Y. y in [B0, B1] is a concrete bridge over a gorge with a frozen creek; elsewhere snowy verges + pines"""
    asph = dry_asphalt(); ice = ice_mat(); paint_y = kit.mat_emit('yline', (1, .75, .2), .5); paint_w = kit.mat_emit('wline', (.9, .9, .9), .45)
    conc = M('concrete', (.32, .32, .33), .85); conc_d = M('concrete_dark', (.16, .16, .17), .9)
    seg = 4.0
    for k in range(int((y1 - y0) / seg)):
        y = y0 + k * seg; ym = y + seg / 2; on_bridge = B0 <= ym <= B1
        box(f'r{y}', (0, ym, 0), (ROAD_W + 1.6, seg + .02, .04), ice if on_bridge else asph, 0)
        if k % 2 == 0: box(f'c{y}', (0, ym, .025), (.12, seg * .55, .01), paint_y, 0)
        for sx in (-ROAD_W / 2, ROAD_W / 2): box(f'e{y}{sx}', (sx, ym, .025), (.1, seg + .02, .01), paint_w, 0)
        if on_bridge:
            for sx in (-1, 1):   # jersey barriers + deck edge
                box(f'jb{y}{sx}', (sx * (ROAD_W / 2 + 1.0), ym, .4), (.4, seg + .02, .8), conc, .03)
                box(f'jt{y}{sx}', (sx * (ROAD_W / 2 + 1.0), ym, .84), (.26, seg + .02, .1), conc, .02)
                box(f'jsnow{y}{sx}', (sx * (ROAD_W / 2 + 1.0), ym, .92), (.24, seg + .02, .06), bpy.data.materials.get('snowbank') or snow_mat('snowbank'), .03)
            box(f'deck{y}', (0, ym, -.7), (ROAD_W + 2.8, seg + .02, 1.3), conc_d, .02)
        else:
            pass
    for (ya, yb) in ((y0, B0 - 1), (B1 + 1, y1)):   # long plowed snow berms + snowy fields beside the road
        if yb - ya < 2: continue
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(location=(sx * (ROAD_W / 2 + 1.5), (ya + yb) / 2, .05)); o = bpy.context.object
            o.scale = (1.1, (yb - ya) / 2, .3); bpy.ops.object.transform_apply(scale=True)
            o.modifiers.new('s', 'SUBSURF').levels = 3
            d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(f'berm{ya}{sx}', 'CLOUDS'); tx.noise_scale = 1.2; d.texture = tx; d.strength = .25; d.texture_coords = 'GLOBAL'
            o.data.materials.append(bpy.data.materials.get('snowbank') or snow_mat('snowbank')); bpy.ops.object.shade_smooth()
            box(f'field{ya}{sx}', (sx * (ROAD_W / 2 + 14), (ya + yb) / 2, .02), (22, yb - ya, .1), bpy.data.materials.get('snowbank') or snow_mat('snowbank'), 0)
    # piers + the gorge below the bridge, a frozen creek
    for py in (B0 + 16, B0 + 32, B0 + 48):
        box(f'pier{py}', (0, py, -9), (3.2, 1.6, 16), conc_d, .05)
    for sx in (-1, 1):
        box(f'abut{sx}', (0, B0 - .5 if sx < 0 else B1 + .5, -8), (ROAD_W + 6, 1.2, 16), conc_d, .05)
    creek = box('creek', (0, (B0 + B1) / 2, -16.5), (80, B1 - B0 + 10, .2), M('creekice', (.55, .62, .7), .15), 0)
    for sx in (-1, 1):
        ter = kit.terrain(size=120, height=12, scale=1.2, kind='snow', seed=3 + sx, res=6); ter.location = (0, B0 - 60 if sx < 0 else B1 + 60, -14)
    if lamps:
        for y in range(int(B0) + 6, int(B1), 16):
            lamp_post(ROAD_W / 2 + 1.0, y, 1); lamp_post(-(ROAD_W / 2 + 1.0), y + 8, -1)
    r = random.Random(7)
    for k in range(pines):
        y = r.choice([r.uniform(y0, B0 - 6), r.uniform(B1 + 6, y1)]); sx = r.choice((-1, 1))
        pine((sx * (ROAD_W / 2 + r.uniform(4, 18)), y, .1), r.uniform(5, 10), k + 50)
    for k in range(3):   # distant ridges
        ter = kit.terrain(size=400, height=45 + 15 * k, scale=1.0, kind='rock', seed=k + 2, res=6); ter.location = (-80 + 80 * k, y1 + 200 + 60 * k, -20)
        for mm in ter.data.materials:
            bs = [n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
            if bs: bs[0].inputs['Base Color'].default_value = (.02, .025, .035, 1)
    haze(.006, (0, (y0 + y1) / 2, 6), (60, (y1 - y0) / 2, 9), (.75, .82, 1))

def sign(loc):
    """the real US warning sign (MUTCD W8-13): yellow diamond, black border, BRIDGE / ICES / BEFORE / ROAD"""
    pole = M('signpole', (.45, .46, .48), .4, .9); ink = M('signink', (.01, .01, .01), .5)
    yel = bpy.data.materials.new('signyel'); nt, N, L = kit.nodes(yel); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (1, .78, .05, 1); bs.inputs['Roughness'].default_value = .35
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1, .78, .1, 1); e.inputs['Strength'].default_value = .25
    ad = N.new('ShaderNodeAddShader'); L.new(bs.outputs[0], ad.inputs[0]); L.new(e.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], o.inputs[0])
    x, y, z = loc
    cyl('sp', (x, y + .03, z / 2 + .2), .04, z + .4, pole, verts=12)
    box('sb', (x, y, z + .9), (1.25, .03, 1.25), ink, .01, rot=(0, math.radians(45), 0))
    box('sy', (x, y - .02, z + .9), (1.16, .03, 1.16), yel, .01, rot=(0, math.radians(45), 0))
    for k, w in enumerate(('BRIDGE', 'ICES', 'BEFORE', 'ROAD')):
        t = txt(w, (x, y - .04, z + 1.32 - k * .28), .2 if len(w) > 4 else .23, ink); t.data.extrude = .004
    snow_bank('signsnow', (x, y, .1), (1.4, 1.2, .5))

def occ(leo='scared', mia='worried', kai='scared'):
    return {'leo': dict(loc=(-.38, .02, .3), seated=True, expr=leo, **DRIVE), 'mia': dict(loc=(.38, .02, .3), seated=True, expr=mia),
            'kai': dict(loc=(0, -.86, .3), seated=True, expr=kai)}

def cab_lights():
    point('dome', (0, .35, 1.36), 5, (1, .72, .45), .03); point('dashglow', (0, .55, .95), 12, (1, .6, .3), .1)
    area('moon', (-3, -2, 3), (0, 0, 1), 150, (.45, .6, 1), 3)

# ------------------------------------------------------------------ plates
if name == 'ice_macro':
    night_sky(); road(-20, 60, lamps=True, pines=10)
    slab = box('iceslab', (0, 20, .05), (ROAD_W + 1.5, 40, .012), M('icelayer', (.9, .95, 1), .02), 0)
    gm = bpy.data.materials.new('clearice'); nt, N, L = kit.nodes(gm); o = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeBsdfPrincipled')
    g.inputs['Base Color'].default_value = (.95, .98, 1, 1); g.inputs['Roughness'].default_value = .01; g.inputs['IOR'].default_value = 1.31
    g.inputs['Transmission Weight' if 'Transmission Weight' in g.inputs else 'Transmission'].default_value = 1.0; L.new(g.outputs[0], o.inputs[0])
    slab.data.materials.clear(); slab.data.materials.append(gm)
    r = random.Random(3); bm = M('bubble', (1, 1, 1), .2)
    for k in range(160):   # trapped air specks + frost grains
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r.uniform(.002, .006), location=(r.uniform(-.6, .6), r.uniform(9.5, 12), .052), subdivisions=1)
        bpy.context.object.data.materials.append(bm)
    point('hlA', (-.6, 20, .7), 900, (1, .9, .72), .1)   # oncoming headlight glare
    point('lampA', (3, 26, 4.6), 600, (1, .6, .25), .2)
    cam((.15, 8.8, .16), (-.05, 12, 0), 40, 2.0, 1.4)
elif name == 'pedals':
    w = bpy.data.worlds.new('w'); sc.world = w; nt, N, L = kit.nodes(w); bg = N.new('ShaderNodeBackground'); o = N.new('ShaderNodeOutputWorld')
    bg.inputs['Color'].default_value = (.01, .012, .02, 1); L.new(bg.outputs[0], o.inputs[0])
    footwell('flat'); cam((-.62, -.42, .5), (.06, .45, .26), 28, 2.4)
else:
    night_sky()
    if name == 'spin':        # hook: sideways on the glazed bridge, headlights sweeping across the camera
        road(-40, 140)
        car((-.4, 30, 0), (0, 0, 30), occupants=occ())
        ext_lights((-.6, 30, .7), (-5, 38, 4), (4, 24, 3), .9)
        cam((1.1, 36.2, .55), (-.4, 30.4, .85), 24, 4.0)
    elif name == 'approach':  # wide, from above and behind: the car heading onto the bridge, the warning sign on the right
        road(-60, 160)
        car((-1.4, -6, 0), (0, 0, 0), occupants=occ('neutral', 'neutral', 'bored'))
        sign((ROAD_W / 2 + 1.4, 2.5, 1.2))
        ext_lights((-1.4, -6, .7), (-4, -12, 5), (4, 2, 3), .8)
        cam((2.4, -19, 4.6), (-.6, 14, -.5), 26)
    elif name == 'sign':      # the sign, low angle, the bridge glistening behind it
        road(-40, 140)
        sign((ROAD_W / 2 + 1.4, 2.5, 1.2))
        car((-1.4, -10, 0), (0, 0, 0), occupants=occ('neutral', 'neutral', 'bored'))
        area('signkey', (0, -4, 1.4), (ROAD_W / 2 + 1.4, 2.5, 2.1), 160, (1, .9, .72), 1.5)   # the car's headlights on the sign
        cam((ROAD_W / 2 + .4, -1.6, 1.5), (ROAD_W / 2 + 1.4, 2.5, 2.1), 34, 2.8)
    elif name in ('rear', 'rear_slide'):
        road(-40, 160)
        rz = 0 if name == 'rear' else 26
        car((-1.4 + (0 if name == 'rear' else .3), 20, 0), (0, 0, rz), occupants=occ('worried' if name == 'rear' else 'scared', 'worried', 'scared'))
        ext_lights((-1.4, 20, .7), (-4, 14, 4), (3, 26, 3), .8)
        cam((-.9, 12.2, 2.0), (-1.4, 30, .4), 30)
    elif name == 'side':      # side view: the bridge deck in the air over the gorge (for the cold-air diagram)
        road(-60, 160, lamps=True, pines=40)
        car((-1.4, 30, 0), (0, 0, 0), occupants=occ('neutral', 'neutral', 'neutral'))
        area('fillside', (40, 38, 8), (0, 38, -6), 4000, (.45, .6, 1), 20)
        for k, (py, px) in enumerate(((B0 - 4, 8), (B0 - 8, -6), (B1 + 4, 10), (B1 + 9, -4), (B0 - 3, 16), (B1 + 3, 18))):
            pine((px, py, -1 - 2 * (k % 2)), 7 + k % 3, 300 + k)
        point('underglow', (6, 30, -6), 3000, (.45, .6, 1), 3)
        cam((34, 30, -2.5), (0, 30, -3.2), 30)
    elif name == 'stopped':   # past the bridge, stopped straight on the shoulder, hazards on
        road(-40, 160)
        root, _ = car((ROAD_W / 2 - .3, B1 + 14, 0), (0, 0, 3), occupants=occ('happy', 'happy', 'surprised'))
        hazards(root)
        ext_lights((2.5, B1 + 14, .7), (-4, B1 + 8, 4), (5, B1 + 19, 3), .8)
        cam((-1.6, B1 + 7.0, 1.5), (2.3, B1 + 14.2, .7), 30, 5.6)
    else:                     # interior shots on the bridge
        road(-40, 160)
        expr = {'int_front': ('scared', 'worried', 'scared'), 'cu_leo': ('scared', 'worried', 'scared'), 'cu_mia': ('scared', 'angry', 'scared'),
                'cu_kai': ('happy', 'happy', 'surprised'), 'cu_leo_ok': ('happy', 'happy', 'surprised')}[name]
        o = occ(*expr)
        if name == 'cu_mia': o['leo']['rot'] = (0, 0, 10)
        if name == 'int_front': o.pop('kai')   # Kai's POV from the back seat
        car((0, 20, 0), (0, 0, 0), occupants=o); cab_lights()
        if name == 'int_front': cam((.0, 18.75, 1.34), (-.05, 26, .78), 22)
        elif name in ('cu_leo', 'cu_leo_ok'): cam((.05, 20.62, 1.13), (-.38, 20, 1.05), 26, 2.8)
        elif name == 'cu_mia': cam((-.05, 20.62, 1.13), (.38, 20, 1.05), 26, 2.8)
        elif name == 'cu_kai': cam((0, 20.28, 1.2), (0, 19.14, 1.0), 28, 2.6)

sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
