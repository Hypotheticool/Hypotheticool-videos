"""Story Short: a rock from space hit Leo on the couch (+ the true twist: Ann Hodges, Sylacauga, Alabama, Nov 30 1954).
One Cycles still per plate, animated in 2D by meteor_anim.py (camera moves, cuts, fireball, plasma, dust, debris, graphics).
Living room = quake_plate.py's room()/room2() (exec'd up to its plates section), with a broken hole in the ceiling.
python3 meteor_plate.py <plate> [res_scale] -> meteor/plates/<plate>.png (+ .txt with projected 2D points)
nap (Leo asleep on the couch), window (Mia at the window, pointing at the sky), mia_cu (Mia close, surprised),
sky (dusk street, Leo's house, open sky above for the fireball), roof (close on the roof at dusk), space (meteoroid entering
over Earth's limb, real Earth maps), hook (after the hit: hole in the ceiling, dust beam, Leo on the couch holding his hip,
the rock on the floor), leo_cu (Leo close, scared), rock (macro: the meteorite on the floorboards, black fusion crust, a
chipped corner showing the pale grey inside), y1954 (a 1954-style living room: console radio, sofa with a quilt, ceiling
hole, no person shown), museum (the stone in a lit museum case)"""
import sys, os, math, random
QP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quake_plate.py')
src = open(QP).read().split('# ------------------------------------------------------------------ plates')[0]
src = src.replace("OUT = '/home/claude/b3d/quake/plates'", "OUT = '/home/claude/b3d/meteor/plates'")
exec(compile(src, QP, 'exec'))
import bmesh
OUT = '/home/claude/b3d/meteor/plates'; os.makedirs(OUT, exist_ok=True)
PLATE = name; R = math.radians

def person(who, loc, yaw=0.0, h=1.2, expr='neutral', arms=None, legs=None, rot=None):
    root, parts = kit.character(who, (0, 0, 0), h)
    parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(expr)
    for a, r in (arms or {}).items(): parts[a].rotation_euler = tuple(R(v) for v in r)
    for a, r in (legs or {}).items(): parts[a].rotation_euler = tuple(R(v) for v in r)
    root.rotation_euler = rot if rot else (0, 0, R(yaw)); root.location = loc
    return root, parts

# ------------------------------------------------------------------ the meteorite (ordinary chondrite look)
def mat_crust():
    """fusion crust: thin, dark brown-black, slightly glossy, fine bumpy texture with flow lines"""
    m = bpy.data.materials.new('crust'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 8
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.012, .01, .009, 1); cr.color_ramp.elements[1].color = (.06, .045, .035, 1)
    L.new(nz.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .38; b.inputs['Coat Weight'].default_value = .15
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    L.new(b.outputs[0], o.inputs[0]); return m
def mat_inside():
    """broken face: pale grey stone with small round chondrules and bright metal flecks"""
    m = bpy.data.materials.new('inside'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 70
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .0; cr.color_ramp.elements[0].color = (.13, .125, .115, 1)
    cr.color_ramp.elements[1].position = .35; cr.color_ramp.elements[1].color = (.055, .05, .047, 1)
    L.new(vo.outputs['Distance'], cr.inputs['Fac'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300
    mt = N.new('ShaderNodeMath'); mt.operation = 'GREATER_THAN'; mt.inputs[1].default_value = .68; L.new(nz.outputs['Fac'], mt.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(mt.outputs[0], mx.inputs['Fac']); L.new(cr.outputs[0], mx.inputs[1]); mx.inputs[2].default_value = (.5, .48, .44, 1)
    L.new(mx.outputs[0], b.inputs['Base Color']); L.new(mt.outputs[0], b.inputs['Metallic'])
    b.inputs['Roughness'].default_value = .8
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; L.new(vo.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    L.new(b.outputs[0], o.inputs[0]); return m
def meteorite(loc, size=.14, chip=True, seed=3, glow=0.0):
    """rounded, lumpy stone (~grapefruit sized at size=.14 m) with regmaglypt-like shallow dimples; one chipped corner"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=size / 2, location=(0, 0, 0)); o = bpy.context.object; o.name = 'meteorite'
    r = random.Random(seed)
    o.scale = (1.15, .9, .78); bpy.ops.object.transform_apply(scale=True)
    tx = bpy.data.textures.new('lump', 'VORONOI'); tx.noise_scale = .045
    d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = .012 * size / .14; d.mid_level = .6
    bpy.ops.object.modifier_apply(modifier='d')
    tx2 = bpy.data.textures.new('lump2', 'CLOUDS'); tx2.noise_scale = .06
    d = o.modifiers.new('d2', 'DISPLACE'); d.texture = tx2; d.strength = .02 * size / .14; bpy.ops.object.modifier_apply(modifier='d2')
    o.data.materials.append(mat_crust() if glow <= 0 else kit.mat_emit('hotrock', (1, .45, .12), glow))
    if chip:
        o.data.materials.append(mat_inside())
        bm = bmesh.new(); bm.from_mesh(o.data)
        nrm = Vector((.55, -.6, .58)).normalized(); co = nrm * size * .3
        res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=nrm, clear_outer=True)
        edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        f = bmesh.ops.holes_fill(bm, edges=edges, sides=0)
        for fc in f['faces']: fc.material_index = 1
        print('chip faces', len(f['faces']))
        bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    o.location = loc; o.rotation_euler = (0, 0, ROCKROT[0])
    return o

# ------------------------------------------------------------------ living room with a broken ceiling
ROCKROT = [0.0]
HOLE = (-1.15, 1.05, .32)   # x, y, half-size of the hole above the couch
def broken_ceiling(lit=True):
    for ob in [o for o in bpy.data.objects if o.name.startswith('ceil')]: bpy.data.objects.remove(ob)
    hx, hy, s = HOLE; cm = M('ceil', (.08, .1, .11), .9); z = 2.61
    box('ceilA', (0, (-4.5 + hy - s) / 2, z), (6, (hy - s) + 4.5, .02), cm, 0)      # front of the hole
    box('ceilB', (0, (hy + s + 3.5) / 2, z), (6, 3.5 - (hy + s), .02), cm, 0)                       # behind
    box('ceilC', ((-3 + hx - s) / 2, hy, z), ((hx - s) + 3, 2 * s, .02), cm, 0)
    box('ceilD', ((hx + s + 3) / 2, hy, z), (3 - (hx + s), 2 * s, .02), cm, 0)
    r = random.Random(11); plaster = M('plaster', (.55, .55, .52), .9)
    for k in range(26):   # jagged broken plaster + lath around the edge, a few torn pieces hanging
        a = k / 26 * 6.283; rr = s * r.uniform(.9, 1.15)
        box('shard', (hx + math.cos(a) * rr, hy + math.sin(a) * rr, z - .015 - r.uniform(0, .05)), (r.uniform(.08, .2), r.uniform(.08, .2), .025), plaster, .004,
            rot=(r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 3)))
    for k in range(5): box('lath', (hx + r.uniform(-s, s), hy + r.uniform(-s, s), z + .06), (.6, .04, .015), wood_mat('lath', (.4, .26, .12)), .002, rot=(0, 0, r.uniform(-.4, .4)))
    # attic + a hole in the roof: bright dusk sky light pouring down
    box('attic', (hx, hy, z + 1.2), (1.6, 1.6, .02), kit.mat_emit('roofsky', (1, .7, .45), 3.0 if lit else .8), 0)
    if lit:
        s_ = bpy.data.lights.new('beam', 'SPOT'); s_.energy = 900; s_.spot_size = R(30); s_.color = (1, .72, .48); s_.shadow_soft_size = .1
        ob = kit.link(bpy.data.objects.new('beam', s_)); ob.location = (hx, hy - .1, z + .8); ob.rotation_euler = (R(-8), 0, 0)
    PTS['hole'] = (hx, hy, z)

def debris_floor():
    r = random.Random(5); plaster = M('plaster2', (.6, .6, .57), .9)
    for k in range(40):
        box('crumb', (r.gauss(-.6, .5), r.gauss(1.05, .3), .012), (r.uniform(.02, .09),) * 2 + (.015,), plaster, .003, rot=(0, 0, r.uniform(0, 3)))

def living(lit_hole=False, broken=False):
    room(); room2()
    for ob in [o for o in bpy.data.objects if o.name.split('.')[0] in ('ttop', 'apron', 'apron2', 'tleg')]: bpy.data.objects.remove(ob)
    haze(.012 if not broken else .03, (0, -.2, 1.3), (3, 2.5, 1.3))
    if broken: broken_ceiling(lit_hole); debris_floor()

def house(x, y, w, d, h, wall, roof, lit=True, rot=0.0):
    g = kit.link(bpy.data.objects.new('house', None)); g.location = (x, y, 0); g.rotation_euler = (0, 0, rot)
    box('hwall', (0, 0, h / 2), (w, d, h), wall, .01, parent=g)
    hw, hd, rh = w / 2 + .15, d / 2 + .25, d * .45
    vs = [(-hw, -hd, h), (hw, -hd, h), (hw, hd, h), (-hw, hd, h), (-hw, 0, h + rh), (hw, 0, h + rh)]
    fs = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    me = bpy.data.meshes.new('roof'); me.from_pydata(vs, [], fs); rf = kit.link(bpy.data.objects.new('roof', me)); rf.data.materials.append(roof); rf.parent = g
    glow = kit.mat_emit('hwin', (1, .64, .34), 1.6) if lit else M('hglass', (.02, .03, .04), .05)
    for k in (-1, 1): box('hwin', (k * w * .28, -d / 2 - .01, h * .55), (w * .18, .02, h * .3), glow, 0, parent=g)
    box('hdoor', (0, -d / 2 - .01, h * .3), (w * .14, .02, h * .55), M('hdoor', (.25, .12, .06), .5), 0, parent=g)
    return g

def shingle_mat(col=(.16, .07, .05)):
    m = bpy.data.materials.new('shingle'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 14; br.offset = .5
    br.inputs['Color1'].default_value = (*col, 1); br.inputs['Color2'].default_value = tuple(v * .7 for v in col) + (1,); br.inputs['Mortar'].default_value = (.02, .015, .01, 1)
    br.inputs['Mortar Size'].default_value = .01; L.new(tc.outputs['Object'], br.inputs['Vector']); L.new(br.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .85; L.new(b.outputs[0], o.inputs[0]); return m

def dusk_street(cam_loc, look, lens):
    kit.sky(sun_elevation=-1.5, sun_rotation=250, strength=.5, sun_lamp_energy=.2)
    box('lawn', (0, 4, -.01), (60, 40, .02), M('grass', (.03, .06, .025), .9), 0)
    box('road', (0, -3.5, 0), (60, 5, .02), M('asph', (.03, .03, .035), .4), 0)
    walls = [M('hw1', (.55, .5, .42), .8), M('hw2', (.35, .42, .5), .8), M('hw3', (.6, .55, .5), .8)]
    sh = shingle_mat(); sh2 = shingle_mat((.1, .1, .12))
    house(0, 2.2, 6, 5, 3, walls[0], sh, True)                    # Leo's house
    house(-8, 3.0, 6, 5, 3, walls[1], sh2, True); house(8, 3.4, 6, 5, 3, walls[2], sh2, False)
    house(-15, 6, 6, 5, 3, walls[2], sh, True); house(15, 7, 6, 5, 3, walls[0], sh2, True)
    for k, x in enumerate((-11, -4, 4, 11)):   # bare winter trees (simple trunks)
        cyl('trunk', (x, 5.5 + k % 2, 1.5), .12, 3, M('bark', (.06, .045, .03), .9))
    point('porch', (0, -.5, 1.8), 40, (1, .65, .35), .1)
    area('fill', (0, -10, 6), (0, 3, 2), 400, (.4, .5, .8), 8)
    PTS['roof'] = (0, 2.2, 4.4); PTS['ridge'] = (0, 2.2, 4.45); PTS['skyA'] = (-14, 30, 22); PTS['skyB'] = (2, 6, 9)
    return cam(cam_loc, look, lens)

# ------------------------------------------------------------------ plates
c = None
if PLATE == 'nap':
    living()
    # Leo asleep on his back along the couch seat, head on the right cushion
    person('leo', (-1.95, 1.42, .62), 0, 1.25, 'bored', {'arm_l': (0, -10, 0), 'arm_r': (-30, 15, 0)}, rot=(0, R(90), R(0)))
    PTS['leo'] = (-1.0, 1.42, .75); PTS['window'] = (-1.4, 2.0, 1.5)
    c = cam((-.6, -.9, 1.1), (-1.35, 1.4, .72), 30)
elif PLATE == 'window':
    living()
    person('mia', (-1.25, 1.0, 0), 190, 1.3, 'surprised', {'arm_r': (-150, 0, -10), 'arm_l': (0, -15, 0)})
    PTS['win_tl'] = (-1.9, 2.0, 2.0); PTS['win_br'] = (-.9, 2.0, 1.0); PTS['mia'] = (-.85, 1.1, 1.15)
    c = cam((-.35, -.6, 1.3), (-1.35, 1.9, 1.5), 26)
elif PLATE == 'mia_cu':
    living()
    person('mia', (-.3, -.1, 0), -15, 1.3, 'surprised', {'arm_l': (0, -60, 0), 'arm_r': (0, 60, 0)})
    area('key', (.8, -1.6, 2.0), (-.3, -.1, 1.0), 60, (1, .75, .5), 1.0)
    PTS['mia'] = (-.3, -.1, 1.15)
    c = cam((.25, -1.55, 1.2), (-.3, -.1, 1.08), 36, 2.4)
elif PLATE == 'sky':
    c = dusk_street((1.5, -9, 1.2), (-1.5, 4, 5.0), 20)
elif PLATE == 'roof':
    c = dusk_street((3.5, -7.5, 1.6), (0, 2.2, 3.6), 30)
elif PLATE == 'space':
    sun = Vector((.75, -.45, .35)).normalized(); kit.world(strength=.3); kit.sun_lamp(sun, 4.0)
    er, spin = kit.earth(6.0, sun, tilt_deg=0, clouds=True, atmo=True, face_lon=-95); er.location = (0, 6, -6.2)
    meteorite((.25, -.6, .55), .3, chip=False, seed=8)
    PTS['rock'] = (.25, -.6, .55); PTS['limb'] = (0, 6, -.2)
    c = cam((-.4, -2.6, .7), (.3, 1.0, .2), 30)
elif PLATE in ('hook', 'leo_cu'):
    living(lit_hole=True, broken=True)
    meteorite((.85, 1.35, .065), .14, seed=3); PTS['rock'] = (.85, 1.35, .07)
    person('leo', (-1.35, 1.12, .27), 8, 1.25, 'scared', {'arm_l': (0, -150, 0), 'arm_r': (-20, 0, 35)}, {'leg_l': (85, 0, 0), 'leg_r': (85, 0, 0)})
    PTS['leo'] = (-1.35, 1.12, 1.1); PTS['hip'] = (-1.2, 1.12, .55); PTS['tv'] = (.95, 1.73, .7)
    if PLATE == 'hook': c = cam((-.55, -.55, .95), (-1.15, 1.2, 1.55), 18)
    else: c = cam((-.75, -.35, 1.05), (-1.35, 1.12, 1.0), 40, 2.5)
elif PLATE == 'rock':
    living(broken=True)
    ROCKROT[0] = R(-40); meteorite((1.7, -.3, .065), .14, seed=3); PTS['rock'] = (1.7, -.3, .07)
    area('rk', (2.3, -1.0, .9), (1.7, -.3, .05), 25, (1, .78, .55), .5); area('rk2', (1.0, -.6, .6), (1.7, -.3, .05), 10, (.55, .65, 1), .5)
    c = cam((1.95, -.68, .22), (1.7, -.3, .06), 60, 4.0)
elif PLATE == 'y1954':
    flat_world((.03, .03, .03), 1.0)
    box('floor', (0, 0, -.01), (6, 6, .02), plank_mat(), 0)
    wp = bpy.data.materials.new('wallpaper'); nt, N, L = kit.nodes(wp); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 9; wv.wave_type = 'BANDS'; tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], wv.inputs['Vector'])
    mx = N.new('ShaderNodeMixRGB'); L.new(wv.outputs['Fac'], mx.inputs['Fac']); mx.inputs[1].default_value = (.45, .38, .26, 1); mx.inputs[2].default_value = (.55, .48, .34, 1)
    L.new(mx.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; L.new(b.outputs[0], o.inputs[0])
    box('bwall', (0, 1.5, 1.3), (6, .1, 2.6), wp, 0); box('lwall', (-2.2, 0, 1.3), (.1, 6, 2.6), wp, 0)
    box('ceil', (0, 0, 2.61), (6, 6, .02), M('ceil54', (.7, .66, .58), .9), 0)
    # wooden console radio (1950s floor cabinet): cabinet, speaker cloth, dial window, knobs
    wd = wood_mat('radio', (.32, .17, .07)); rx, ry = .7, 1.2
    box('rcab', (rx, ry, .5), (.85, .4, 1.0), wd, .02)
    box('rcloth', (rx, ry - .205, .38), (.6, .01, .45), fabric('cloth', (.55, .45, .28)), .01)
    box('rdial', (rx, ry - .205, .78), (.5, .01, .12), kit.mat_emit('dial', (1, .75, .4), .6), .005)
    for dx in (-.18, .18): cyl('knob', (rx + dx, ry - .22, .66), .035, .04, M('rk', (.15, .08, .03), .4), rot=(R(90), 0, 0))
    box('scuff', (rx - .15, ry - .05, 1.005), (.25, .2, .003), M('scuff', (.6, .5, .38), .9), 0)   # the dent where it bounced
    PTS['radio'] = (rx, ry - .05, 1.0)
    # sofa with a rumpled quilt (empty: the story's person is not shown)
    cf = fabric('sofa54', (.35, .12, .1)); sx, sy = -1.0, 1.0
    box('sbase', (sx, sy, .25), (1.8, .8, .3), cf, .06); box('sback', (sx, sy + .32, .62), (1.8, .18, .55), cf, .08)
    for s_ in (-1, 1): box('sarm', (sx + s_ * .85, sy, .5), (.14, .8, .32), cf, .06)
    q = box('quilt', (sx - .1, sy - .05, .46), (1.3, .7, .08), fabric('quilt', (.75, .62, .35)), .03)
    sd = q.modifiers.new('sd', 'SUBSURF'); sd.levels = 2
    tx = bpy.data.textures.new('rumple', 'CLOUDS'); tx.noise_scale = .25; dm = q.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = .06
    PTS['sofa'] = (sx, sy, .5)
    # hole in the ceiling above, daylight pouring in
    box('holeedge', (-.1, .8, 2.6), (.5, .5, .03), kit.mat_emit('hole54', (1, .95, .85), 6), 0)
    s_ = bpy.data.lights.new('beam54', 'SPOT'); s_.energy = 700; s_.spot_size = R(35); s_.color = (1, .92, .8)
    ob = kit.link(bpy.data.objects.new('beam54', s_)); ob.location = (-.1, .8, 2.55)
    PTS['hole'] = (-.1, .8, 2.6)
    area('win54', (-3.5, -1, 2), (0, 1, 1), 300, (1, .9, .75), 2)
    haze(.03, (0, .5, 1.3), (2.5, 2, 1.3))
    c = cam((1.5, -2.6, 1.3), (-.3, 1.0, 1.0), 24)
elif PLATE == 'museum':
    flat_world((.005, .006, .008), 1.0)
    box('floor', (0, 0, -.01), (8, 8, .02), M('mfloor', (.05, .05, .055), .3), 0)
    box('mwall', (0, 2, 1.5), (8, .1, 3), M('mwall', (.06, .09, .12), .8), 0)
    box('ped', (0, 0, .5), (.6, .6, 1.0), M('ped', (.85, .85, .82), .5), .01)
    for (ex, ey, ez) in [(-.28, -.28, 1.3), (.28, -.28, 1.3), (-.28, .28, 1.3), (.28, .28, 1.3)]: box('caseedge', (ex, ey, ez), (.012, .012, .6), M('ce', (.7, .7, .7), .3, 1.0), .002)
    box('casetop', (0, 0, 1.6), (.57, .57, .012), M('ct', (.7, .7, .7), .3, 1.0), .002)
    box('stand', (0, 0, 1.03), (.2, .14, .06), M('stand', (.05, .05, .05), .4), .005)
    meteorite((0, 0, 1.13), .14, seed=3)
    box('plaque', (0, -.31, .88), (.36, .01, .14), M('plaque', (.75, .6, .3), .3, 1.0), .004)
    s_ = bpy.data.lights.new('spot', 'SPOT'); s_.energy = 500; s_.spot_size = R(22); s_.color = (1, .85, .65); s_.shadow_soft_size = .05
    ob = kit.link(bpy.data.objects.new('spot', s_)); ob.location = (0, -.3, 2.8); ob.rotation_euler = (R(8), 0, 0)
    area('mfill', (1.5, -2, 1.5), (0, 0, 1.1), 20, (.5, .65, 1), 2)
    PTS['rock'] = (0, 0, 1.13); PTS['plaque'] = (0, -.32, .88)
    c = cam((.35, -1.05, 1.3), (0, 0, 1.1), 45, 4.0)

if PTS:
    bpy.context.view_layer.update()
    with open(f'{OUT}/{PLATE}.txt', 'w') as f:
        for k, p in PTS.items(): f.write(f'{k} {proj(c, p)[0]} {proj(c, p)[1]}\n')
sc.render.filepath = f'{OUT}/{PLATE}.png'; bpy.ops.render.render(write_still=True); print('ok', PLATE)
