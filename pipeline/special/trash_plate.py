"""What if we threw all our trash into a volcano? One Cycles still per plate (animated in 2D by trash_anim.py). Helpers from ys_plate.py.
python3 trash_plate.py <plate> [res_scale] -> /home/claude/b3d/trash/plates/<plate>.png (+ fx_<plate>.json)
plates: lake (Erta Ale-style pit crater lava lake from the rim), lakelow (low over the lake), rim (wide crater + gas plume + person),
  dump (landfill of trash bags), items (steel pan/wrench/pipe/can on lava crust), incin (inside a waste incinerator), drums (waste drums
  at a lava-lake rim), sp_bag / sp_drum (transparent sprites)"""
import sys, math, os, json, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else .7
OUT = '/home/claude/b3d/trash/plates'; os.makedirs(OUT, exist_ok=True)
SPRITE = name.startswith('sp_')
W, H = (600, 600) if SPRITE else (int(1080 * S), int(1920 * S))
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 32)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2
R = math.radians; FX = {}; rnd = random.Random(5)

def M(nm, col, rough=.5, metal=0.0, coat=0.0): return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)
def box(nm, loc, size, mat, bevel=.01, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = nm; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.rotation_euler = rot; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(mat)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    if parent: o.parent = parent
    return o
def cyl(nm, loc, r, depth, mat, rot=(0, 0, 0), verts=32, r2=None, parent=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = nm; o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o
def cam(loc, look, lens, fstop=None):
    c, t = kit.camera(loc, look, lens=lens); sc.camera = c
    if fstop: c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c
def proj(key, p):
    bpy.context.view_layer.update(); v = world_to_camera_view(sc, sc.camera, Vector(p)); FX[key] = [round(v.x, 4), round(1 - v.y, 4)]
def area(loc, at, energy, color=(1, 1, 1), size=3):
    li = bpy.data.lights.new('ar', 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new('ar', li)); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def noise_mat(nm, c0, c1, scale=.35, rough=.95, bump=.5, bscale=60):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 12
    L.new(tc.outputs['Object'], nz.inputs[0]); cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    L.new(nz.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = bscale; L.new(tc.outputs['Object'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m
def grass(): return bpy.data.materials.get('grass') or noise_mat('grass', (.07, .1, .03), (.2, .22, .07))
def asphalt(): return bpy.data.materials.get('asph') or noise_mat('asph', (.025, .027, .03), (.075, .075, .08), 40, .55, .2, 200)

def ground(size=900, mat=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, -.02)); g = bpy.context.object; g.data.materials.append(mat or grass())

# ------------------------------------------------------------------ trash + volcano pieces
sc.cycles.volume_step_rate = 3.0; sc.cycles.volume_max_steps = 128
def lava_mat(nm='lavalake', crack_scale=1.6, crust=(.03, .028, .03), hot=5.0, warp=.6, cw=.012, k=1.0, rough=.35):
    """Erta Ale-style lava lake: thin black crust plates (slightly glassy), torn by bright orange-yellow cracks; hotter patches glow"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .5 * k; nz.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz.inputs[0])
    mix = N.new('ShaderNodeVectorMath'); mix.operation = 'MULTIPLY_ADD'; mix.inputs[1].default_value = (warp, warp, warp)
    L.new(nz.outputs['Color'], mix.inputs[0]); L.new(tc.outputs['Object'], mix.inputs[2])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = crack_scale; L.new(mix.outputs[0], vo.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = cw; mr.inputs['From Max'].default_value = 0.0; L.new(vo.outputs['Distance'], mr.inputs['Value'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .25 * k; n2.inputs['Detail'].default_value = 3; L.new(tc.outputs['Object'], n2.inputs[0])
    hp = N.new('ShaderNodeMapRange'); hp.inputs['From Min'].default_value = .7; hp.inputs['From Max'].default_value = .82; L.new(n2.outputs['Fac'], hp.inputs['Value'])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(mr.outputs[0], mx.inputs[0]); L.new(hp.outputs[0], mx.inputs[1])
    ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = hot; L.new(mx.outputs[0], ms.inputs[0]); L.new(ms.outputs[0], bs.inputs['Emission Strength'])
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = 0; e[0].color = (1, .16, .01, 1); e[1].position = 1; e[1].color = (1, .62, .12, 1)
    L.new(mx.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], bs.inputs['Emission Color'])
    bs.inputs['Base Color'].default_value = (*crust, 1); bs.inputs['Roughness'].default_value = rough
    n3 = N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 14 * k; L.new(tc.outputs['Object'], n3.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; L.new(n3.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m
def rock_mat(): return bpy.data.materials.get('crwall') or noise_mat('crwall', (.018, .016, .016), (.09, .075, .07), .08, .85, 1.0, 1.2)
def crater(R=60.0, depth=40.0, lake_z=0.0, seed=2, rim_size=700):
    """pit crater: steep displaced walls around a round lava lake, rim plateau of dark basalt"""
    bpy.ops.mesh.primitive_circle_add(radius=R, fill_type='NGON', vertices=256, location=(0, 0, lake_z)); lk = bpy.context.object
    lk.data.materials.append(lava_mat('lavalake', .13, hot=14.0, cw=.02, k=.1, rough=.75, warp=5.0)); sub = lk.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 3; sub.render_levels = 3
    import bmesh
    from mathutils import noise as mnoise
    def surf(nm, rows, cols, fn, mat):
        me = bpy.data.meshes.new(nm); bm = bmesh.new(); V = []
        for i in range(rows):
            V.append([bm.verts.new(fn(i / (rows - 1), j / cols)) for j in range(cols)])
        for i in range(rows - 1):
            for j in range(cols): bm.faces.new((V[i][j], V[i][(j + 1) % cols], V[i + 1][(j + 1) % cols], V[i + 1][j]))
        bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new(nm, me)); ob.data.materials.append(mat)
        for f in me.polygons: f.use_smooth = True
        return ob
    def wallpt(t, u):   # t: 0 bottom .. 1 top, u around
        a = u * 2 * math.pi; z = lake_z - 3 + t * (depth + 3)
        n = mnoise.fractal(Vector((math.cos(a) * 3, math.sin(a) * 3, z / 9)), .6, 2.0, 5)
        ledge = .8 * math.sin(z * .9 + n * 3)   # horizontal lava-flow layers in the pit wall
        r = R * 1.02 + 2.5 * n + ledge + 1.5 * max(0, t - .85) * 10
        return (math.cos(a) * r, math.sin(a) * r, z)
    surf('wall', 90, 360, wallpt, rock_mat())
    def rimpt(t, u):
        a = u * 2 * math.pi; r = R * 1.02 + 15 * (1 - math.cos(t * math.pi / 2)) + (rim_size - R) * t ** 2
        r0 = wallpt(1.0, u); rr = math.hypot(r0[0], r0[1]) + (r - R * 1.02)
        z = lake_z + depth + 1.5 * mnoise.fractal(Vector((math.cos(a) * rr / 30, math.sin(a) * rr / 30, 0)), .6, 2.0, 4) * min(1, t * 8)
        return (math.cos(a) * rr, math.sin(a) * rr, z)
    surf('rim', 40, 360, rimpt, rock_mat())
    # orange light from the lake up the walls
    for k in range(8):   # warm bounce low around the shore (lights the bottom of the walls, not the lake)
        a = k / 8 * 2 * math.pi; li = bpy.data.lights.new('lk', 'POINT'); li.energy = 0.0; li.color = (1, .33, .07); li.shadow_soft_size = 3.0
        ob = kit.link(bpy.data.objects.new('lk', li)); ob.location = (math.cos(a) * R * .8, math.sin(a) * R * .8, lake_z + 4)
    return lk
def night(strength=.06, col=(.05, .08, .16)):
    w = bpy.data.worlds.new('night'); sc.world = w; nt, N, L = kit.nodes(w); o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (*col, 1); bg.inputs['Strength'].default_value = strength * 10; L.new(bg.outputs[0], o.inputs[0])
def bag_obj(loc=(0, 0, 0), size=1.0, col=(.012, .012, .014), seed=0, rot=(0, 0, 0), tied=True):
    """a full plastic trash bag: wrinkled glossy film over a lumpy load, gathered and tied at the top"""
    r = random.Random(seed); g = kit.link(bpy.data.objects.new('bag', None)); g.location = loc; g.rotation_euler = rot; g.scale = (size,) * 3
    film = bpy.data.materials.get(f'film{col}') or kit.mat_principled(f'film{col}', col, rough=.22, coat=.6)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.5, location=(0, 0, .45)); b = bpy.context.object; b.parent = g
    b.scale = (1, .9, 1.05)
    for v in b.data.vertices:
        z = v.co.z; v.co.x *= 1 - .55 * max(0, z) ** 1.6; v.co.y *= 1 - .55 * max(0, z) ** 1.6   # tapers to the gathered neck
    d = b.modifiers.new('lumps', 'DISPLACE'); tx = bpy.data.textures.new(f'lump{seed}', 'CLOUDS'); tx.noise_scale = .35; d.texture = tx; d.strength = .12
    d2 = b.modifiers.new('wr', 'DISPLACE'); tx2 = bpy.data.textures.new(f'wr{seed}', 'DISTORTED_NOISE'); tx2.noise_scale = .08; d2.texture = tx2; d2.strength = .03
    s = b.modifiers.new('s', 'SUBSURF'); s.levels = 1; s.render_levels = 2
    b.data.materials.append(film); bpy.ops.object.shade_smooth()
    if tied:
        cyl('neck', (0, 0, 1.0), .07, .2, film, verts=16, r2=.05, parent=g)
        for sgn in (-1, 1):
            bpy.ops.mesh.primitive_cone_add(radius1=.1, radius2=.02, depth=.28, location=(sgn * .1, 0, 1.15), rotation=(0, sgn * R(40), 0), vertices=12)
            o = bpy.context.object; o.data.materials.append(film); o.parent = g; bpy.ops.object.shade_smooth()
    return g
def stars_world(strength=.5):
    kit.world(real=True, strength=strength)

def p_lake():
    night(.03); crater(60, 45, 0)
    kit.sun_lamp(Vector((.2, .5, .6)).normalized(), .25, (.5, .6, 1))
    cam((0, -63, 58), (0, 14, 0), 20)
    proj('c', (0, 0, 0)); proj('near', (0, -30, 0)); proj('far', (0, 35, 0)); proj('left', (-40, 0, 0)); proj('right', (40, 0, 0))

def p_lakelow():   # low over the lake surface, crater wall behind (impact close-up plate)
    night(.03); crater(60, 45, 0)
    cam((0, -40, 9), (0, 20, 4), 24)
    proj('c', (0, 0, 0)); proj('imp', (0, -5, 0)); proj('wall', (0, 60, 20))

def p_rim():   # wide: the pit crater from the rim at dusk, gas plume lit orange, a person for scale
    kit.sky(sun_elevation=-2, sun_rotation=200, strength=.25, sun_lamp_energy=.2)
    crater(60, 45, 0, rim_size=900)
    kit.scale_ref(1.8, (-12, -66, 45.6))
    kit.sun_lamp(Vector((-.4, -.6, .5)).normalized(), 2.5, (.55, .65, 1)); li = bpy.data.lights.new('fill', 'AREA'); li.energy = 1e5; li.size = 80; li.color = (1, .4, .12)
    o = kit.link(bpy.data.objects.new('fill', li)); o.location = (0, 0, 20); o.rotation_euler = (0, 0, 0)
    cam((-25, -140, 95), (0, 0, 30), 26)
    proj('pit', (0, 0, 40)); proj('person', (-12, -66, 46.5)); proj('plume', (10, 10, 120))

def p_dump():   # landfill at dusk: a hill of trash bags, a compactor, gulls
    kit.sky(sun_elevation=3, sun_rotation=250, strength=.25, sun_lamp_energy=2.5)
    ground(2000, noise_mat('dirt', (.12, .09, .06), (.25, .2, .14), .4, .95, .3, 40))
    rr = random.Random(9); cols = [(.012, .012, .014), (.012, .012, .014), (.05, .12, .05), (.6, .6, .58), (.02, .03, .1), (.3, .25, .05)]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 50, -3), segments=96, ring_count=48); core = bpy.context.object; core.scale = (40, 30, 11); bpy.ops.object.shade_smooth()
    core.data.materials.append(noise_mat('core', (.03, .03, .03), (.12, .1, .08), .5, .9, .4, 10))
    mound = lambda x, y: -3 + 11 * math.sqrt(max(0.0, 1 - (x / 40) ** 2 - ((y - 50) / 30) ** 2))
    protos = []
    for k in range(8):   # 8 baked bag meshes (modifiers applied, joined), then cheap linked copies
        g = bag_obj((0, 0, -200 - k * 5), 1.0, cols[k % len(cols)], seed=k, tied=k % 2 == 0)
        parts = [c for c in g.children]
        for o in parts:
            bpy.context.view_layer.objects.active = o; o.select_set(True)
            for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
            o.select_set(False)
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts: o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); j = bpy.context.object
        mw = j.matrix_world.copy(); j.parent = None; j.matrix_world = mw; protos.append(j)
    for k in range(1700):
        x = rr.uniform(-40, 40); y = rr.uniform(20, 80); zt = mound(x, y) + .6
        if zt < -1.5: continue
        o = protos[k % 8].copy(); bpy.context.collection.objects.link(o); sz = rr.uniform(2.0, 3.4)
        o.location = (x, y, zt + rr.uniform(-.4, .5)); o.scale = (sz, sz, sz); o.rotation_euler = (rr.uniform(-1.2, 1.2), rr.uniform(-1.2, 1.2), rr.uniform(0, 6))
    # close foreground bags (detail where the camera is)
    for k in range(40):
        o = protos[k % 8].copy(); bpy.context.collection.objects.link(o); sz = rr.uniform(1.0, 1.6)
        o.location = (rr.uniform(-12, 10), rr.uniform(4, 16), rr.uniform(-.2, .6)); o.scale = (sz,) * 3; o.rotation_euler = (rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(0, 6))
    for k in range(60):   # boxes and junk
        box('junk', ((jx := rr.uniform(-30, 30)), (jy := rr.uniform(25, 75)), mound(jx, jy) + .3), (rr.uniform(.8, 2.5), rr.uniform(.8, 2), rr.uniform(.5, 1.5)),
            M('cbox', (.45, .32, .18), .9), .05, rot=(rr.random(), rr.random(), rr.random() * 6))
    # compactor
    y = M('yel', (.85, .55, .03), .4, .1, .5)
    box('cbody', (16, 8, 3.5), (7, 4.5, 3.2), y, .2); box('ccab', (14.5, 8, 6.3), (3, 3.6, 2.6), y, .15)
    box('cglass', (14.5, 6.15, 6.4), (2.4, .05, 1.8), M('cg', (.05, .07, .08), .05, .5), 0)
    for sx in (13, 19): cyl('drum', (sx, 8, 1.6), 1.6, 5.2, M('steelw', (.3, .3, .32), .35, 1.0), rot=(R(90), 0, 0), verts=40)
    box('blade', (10.6, 8, 1.4), (.4, 6, 2.6), y, .1)
    cam((-6, 6, 3.0), (2, 45, 8), 24)
    proj('pile', (0, 50, 11)); proj('comp', (16, 8, 4))

def p_items():   # steel things lying on the lava crust, intact, glowing at the edges; plastic gone
    night(.03)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0)); pl = bpy.context.object; pl.data.materials.append(lava_mat('lv2', 1.2, hot=4, cw=.01))
    sub = pl.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 4; d = pl.modifiers.new('d', 'DISPLACE')
    tx = bpy.data.textures.new('lvd', 'CLOUDS'); tx.noise_scale = 2; d.texture = tx; d.strength = .25
    st = kit.mat_pbr('steel', 'stl'); hotm = kit.mat_principled('hotsteel', (.35, .33, .32), rough=.35, metal=1.0, emit=(1, .25, .05), emit_str=1.2)
    # frying pan
    cyl('pan', (-.6, .6, .12), .55, .1, st, verts=64); cyl('panin', (-.6, .6, .17), .48, .04, M('pdark', (.06, .06, .06), .5, 1), verts=64)
    box('handle', (.35, .9, .16), (1.0, .1, .06), st, .02, rot=(0, 0, R(20)))
    # wrench
    box('wr', (.9, -.3, .06), (1.6, .14, .05), hotm, .02, rot=(0, 0, R(-25)))
    cyl('wrh', (1.6, -.62, .06), .16, .06, hotm, verts=24); cyl('wrh2', (.18, .03, .06), .16, .06, hotm, verts=24)
    # steel pipe and a can
    cyl('pipe', (-.4, -.9, .18), .16, 1.8, st, rot=(0, R(90), R(10)), verts=32)
    cyl('can', (1.3, .8, .25), .2, .5, kit.mat_pbr('aluminium', 'alu'), verts=32)
    for k in range(4):
        li = bpy.data.lights.new('lv', 'POINT'); li.energy = 60; li.color = (1, .35, .08); o = kit.link(bpy.data.objects.new('lv', li)); o.location = (-1.5 + k, 0, .4)
    area((-3, -4, 3), (0, 0, 0), 120, (.5, .6, 1), 3)
    c = cam((0, -4.2, 2.3), (.2, .1, 0), 32, 2.4)
    proj('pan', (-.6, .6, .15)); proj('wrench', (.9, -.3, .06)); proj('can', (1.3, .8, .3)); proj('pipe', (-.4, -.9, .18))

def p_incin():   # inside a waste-to-energy furnace: a moving steel grate of burning trash, refractory walls, glowing
    night(.0)
    wall = noise_mat('refr', (.1, .05, .03), (.2, .1, .06), 3, .9, .5, 30)
    box('floor', (0, 0, -.5), (14, 30, 1), wall, 0); box('lw', (-7, 0, 6), (1, 30, 14), wall, 0); box('rw', (7, 0, 6), (1, 30, 14), wall, 0)
    box('roof', (0, 0, 13), (14, 30, 1), wall, 0); box('back', (0, 15, 6), (14, 1, 14), wall, 0)
    for k in range(18):   # stepped grate bars
        box('grate', (0, -8 + k * 1.2, .3 + k * .25), (12, 1.0, .3), M('grm', (.18, .17, .17), .4, 1), .03)
    rr = random.Random(4); emb = kit.mat_emit('ember', (1, .22, .03), .7); emb2 = kit.mat_emit('ember2', (1, .42, .08), 1.4)
    for k in range(700):
        x = rr.uniform(-5.5, 5.5); y = rr.uniform(-7, 12); z = .6 + (y + 8) * .21 + rr.uniform(0, .5)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rr.uniform(.1, .35), location=(x, y, z)); o = bpy.context.object; o.scale = (1, rr.uniform(.4, 1.4), rr.uniform(.3, .9))
        o.data.materials.append([emb, emb2, M('char', (.03, .02, .02), .9)][k % 3]); o.rotation_euler = (rr.random(), rr.random(), rr.random())
    for k in range(6):
        ob = kit.volume_cloud((rr.uniform(-3, 3), rr.uniform(-2, 10), 6 + rr.uniform(0, 4)), (4, 4, 3), .25, color=(.4, .3, .25), kind='smoke', seed=k)
        m = ob.data.materials[0]; pv = m.node_tree.nodes['Principled Volume']; pv.inputs['Emission Color'].default_value = (1, .3, .05, 1); pv.inputs['Emission Strength'].default_value = .02
    for k in range(5):
        li = bpy.data.lights.new('fl', 'POINT'); li.energy = 1200; li.color = (1, .45, .12); o = kit.link(bpy.data.objects.new('fl', li)); o.location = (rr.uniform(-4, 4), -4 + k * 3, 3)
    cam((0, -14, 4.5), (0, 6, 2.5), 22)
    proj('fire', (0, 2, 2))

def p_drums():   # yellow nuclear-waste drums on the rim of a lava lake
    night(.03); crater(60, 45, 0)
    yel = kit.mat_principled('drum', (.95, .55, .01), rough=.45, metal=.3, coat=.3); blk = M('dband', (.02, .02, .02), .5)
    for k, (x, y) in enumerate([(-2.6, -70), (0, -69), (2.6, -70.3), (-1.3, -72.4), (1.3, -72.6)]):
        cyl('drum', (x, y, 45.9), 1.0, 1.8, yel, verts=48)
        for zz in (45.4, 46.4): cyl('rib', (x, y, zz), 1.03, .06, blk, verts=48)
    area((-8, -80, 52), (0, -71, 46), 1500, (.7, .8, 1), 4); area((0, -55, 40), (0, -71, 46), 900, (1, .4, .1), 6)
    cam((0, -80, 60), (0, -8, 0), 22, 6.0)
    proj('drum', (0, -69, 46.5)); proj('lake', (0, 0, 0)); proj('d0', (-2.6, -70, 46.9)); proj('d1', (0, -69, 46.9)); proj('d2', (2.6, -70.3, 46.9))

def p_sp_bag():   # transparent sprite of one tied black trash bag (falls into the lava in 2D)
    sc.render.film_transparent = True; night(.0)
    bag_obj((0, 0, 0), 1.0, (.012, .012, .014), seed=3, rot=(R(10), 0, R(20)))
    area((-3, -3, 3), (0, 0, .5), 260, (1, .85, .7), 2); area((2, 2, -1), (0, 0, .5), 380, (1, .4, .1), 3); area((3, -2, 2), (0, 0, .5), 90, (.5, .6, 1), 2)
    cam((0, -4.2, .55), (0, 0, .55), 50)

def p_sp_drum():
    sc.render.film_transparent = True; night(.0)
    yel = kit.mat_principled('drum', (.95, .55, .01), rough=.45, metal=.3, coat=.3); blk = M('dband', (.02, .02, .02), .5)
    cyl('drum', (0, 0, 0), 1.0, 1.8, yel, verts=48)
    for zz in (-.5, .5): cyl('rib', (0, 0, zz), 1.03, .06, blk, verts=48)
    area((-3, -3, 3), (0, 0, 0), 300, (1, .9, .8), 2); area((2, 2, -1), (0, 0, 0), 300, (1, .4, .1), 3)
    cam((0, -5.5, 1.2), (0, 0, 0), 50)

P = {k[2:]: v for k, v in globals().items() if k.startswith('p_')}
P[name]()
if FX: json.dump(FX, open(f'{OUT}/fx_{name}.json', 'w'))
sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('plate', name, 'done')
