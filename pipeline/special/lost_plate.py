"""Story Short: Leo got lost in the woods after dark. One Cycles still per plate (animated in 2D by lost_anim.py).
python3 lost_plate.py <plate> [res_scale]  -> lost/plates/<plate>.png
Forest plates (late-November mixed woods: pines + bare oaks, leaf litter, rocks, a fallen log):
  hook (night, Kai's flashlight beam through the haze, both scared), dusk_wide (on the trail at sunset), lost_wide (blue hour, no trail, Leo points),
  cu_leo_point, cu_kai_stop, sit_tree (night, sitting against a big pine, flashlight on the ground), cu_leo_shiver, bag (Leo in a trash bag, face out),
  cu_kai_whistle, rescue (searchers' flashlights far off between the trees), lone_tree (an empty ravine with one big tree, no people), hug (Leo hugging a tree)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.75
OUT = '/home/claude/b3d/lost/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 40)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 2
sc.cycles.volume_step_rate = 4.0

def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; return o

def point(nm, loc, energy, color, radius=.05):
    li = bpy.data.lights.new(nm, 'POINT'); li.energy = energy; li.color = color; li.shadow_soft_size = radius
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc; return o

def spot(nm, loc, aim, energy, color, size_deg=24, blend=.35, radius=.03):
    li = bpy.data.lights.new(nm, 'SPOT'); li.energy = energy; li.color = color; li.spot_size = math.radians(size_deg); li.spot_blend = blend; li.shadow_soft_size = radius
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def flat_world(col, strength=1.0):
    w = bpy.data.worlds.new('w'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (*col, 1)
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])

def M(nm, col, rough=.5, metal=0.0, coat=0.0):
    return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)

def cyl(nm, loc, r, depth, mat, rot=(0, 0, 0), verts=24, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = nm; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

def rod(nm, p0, p1, r, mat, verts=10, r2=None):
    v = Vector(p1) - Vector(p0); mid = (Vector(p0) + Vector(p1)) / 2
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=v.length, location=mid, vertices=verts)
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=v.length, location=mid, vertices=verts)
    o = bpy.context.object; o.name = nm
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

def cam(loc, look, lens, fstop=None, focus=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop:
        c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c

def haze(density, loc, scale, col=(.8, .85, 1)):
    bpy.ops.mesh.primitive_cube_add(location=loc); v = bpy.context.object; v.scale = scale; v.name = 'haze'
    m = bpy.data.materials.new('haze'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); vs = N.new('ShaderNodeVolumeScatter')
    vs.inputs['Density'].default_value = density; vs.inputs['Anisotropy'].default_value = .6; vs.inputs['Color'].default_value = (*col, 1)
    L.new(vs.outputs[0], o.inputs['Volume']); v.data.materials.append(m); return v

def cast(spec):
    """spec: who -> dict(loc, expr, rot (deg xyz), arms {arm: (rx, ry, rz) deg}, legs {...}, h)"""
    out = {}
    for who, d in spec.items():
        root, parts = kit.character(who, loc=d['loc'], height=d.get('h', 1.0))
        rx, ry, rz = d.get('rot', (0, 0, 0)); root.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(d.get('expr', 'neutral'))
        for limb, r in {**d.get('arms', {}), **d.get('legs', {})}.items(): parts[limb].rotation_euler = tuple(math.radians(a) for a in r)
        out[who] = (root, parts)
    return out

# ------------------------------------------------------------------ materials
def litter_mat():
    """forest floor in late November: brown/rust fallen leaves over dark soil, with moss patches and fine bumps"""
    m = bpy.data.materials.new('litter'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .85
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 14; L.new(tc.outputs['Object'], vo.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .6; nz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nz.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = .0; cr.elements[0].color = (.06, .025, .01, 1); cr.elements[1].position = 1.0; cr.elements[1].color = (.32, .13, .04, 1)
    e = cr.elements.new(.5); e.color = (.18, .07, .02, 1)
    L.new(vo.outputs['Color'], ramp.inputs[0])
    moss = N.new('ShaderNodeMapRange'); moss.inputs['From Min'].default_value = .58; moss.inputs['From Max'].default_value = .66; L.new(nz.outputs['Fac'], moss.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(moss.outputs[0], mx.inputs['Fac']); L.new(ramp.outputs[0], mx.inputs[1]); mx.inputs[2].default_value = (.04, .07, .02, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; L.new(vo.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def bark_mat(nm='bark', col=(.07, .05, .035)):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = .9
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 14, 2); L.new(tc.outputs['Object'], mp.inputs[0])
    wv = N.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 4; wv.inputs['Detail'].default_value = 10; L.new(mp.outputs[0], wv.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def needles_mat():
    m = bpy.data.materials.get('needles')
    if m: return m
    m = bpy.data.materials.new('needles'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.012, .035, .022, 1); bs.inputs['Roughness'].default_value = .8; bs.inputs['Sheen Weight'].default_value = .5
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], nz.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

BARK = None
def pine(loc, h, seed=0):
    r = random.Random(seed)
    cyl(f'tr{seed}', (loc[0], loc[1], loc[2] + h * .3), h * .03, h * .6, BARK, verts=10, r2=h * .012)
    for k in range(6):
        z = loc[2] + h * (.25 + k * .13); rad = h * (.3 - k * .045)
        bpy.ops.mesh.primitive_cone_add(radius1=rad, radius2=0, depth=h * .26, location=(loc[0], loc[1], z + h * .1), vertices=12)
        c = bpy.context.object; c.rotation_euler = (r.uniform(-.06, .06), r.uniform(-.06, .06), r.uniform(0, 6)); c.data.materials.append(needles_mat())
        c.scale = (r.uniform(.9, 1.1), r.uniform(.9, 1.1), 1)

def oak(loc, h, seed=0):
    """bare late-autumn hardwood: tapered trunk + forked branches"""
    r = random.Random(seed); base = Vector(loc)
    top = base + Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), h * .55))
    rod(f'ok{seed}', base, top, h * .035, BARK, r2=h * .022)
    def branch(p, d, length, rad, depth):
        q = p + d * length; rod('br', p, q, rad, BARK, verts=6, r2=rad * .6)
        if depth == 0 or rad < .012: return
        for j in range(2):
            nd = (d + Vector((r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(.1, .6)))).normalized()
            branch(q, nd, length * .7, rad * .6, depth - 1)
    for j in range(3):
        d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(.6, 1.2))).normalized()
        branch(top, d, h * .26, h * .016, 1)

def rocks(n, seed, rmin, rmax, avoid=None):
    rm = kit.mat_pbr('rock', 'forest_rock'); r = random.Random(seed)
    for k in range(n):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(rmin, rmax); x, y = d * math.cos(a), d * math.sin(a)
        if avoid and avoid(x, y): continue
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(x, y, 0)); o = bpy.context.object
        s = r.uniform(.15, .6); o.scale = (s * r.uniform(1, 1.8), s, s * r.uniform(.5, .9)); o.data.materials.append(rm)
        dm = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('rk', 'CLOUDS'); tx.noise_scale = .5; dm.texture = tx; dm.strength = .25

# ------------------------------------------------------------------ the forest set (1 unit = 1 m; characters ~1 m tall, cartoon scale; camera side = -Y)
TREE = (0.0, 1.2)
def forest(light='night', trail=False, density=1.0, open_front=4.0):
    global BARK
    BARK = bark_mat()
    if light == 'dusk': kit.sky(1.2, 240, strength=.05, sun_lamp_energy=1.6, dust=3.0)
    elif light == 'blue': kit.sky(-3.5, 240, strength=.25, sun_lamp_energy=0.0, dust=2.0)
    else:
        flat_world((.006, .012, .03), 1.0)
        mo = bpy.data.lights.new('moon', 'SUN'); mo.energy = .25; mo.color = (.55, .7, 1); mo.angle = math.radians(2)
        kit.link(bpy.data.objects.new('moon', mo)).rotation_euler = (math.radians(50), 0, math.radians(150))
    g = kit.terrain(size=80, height=.5, scale=2.5, kind='mud', seed=3); g.data.materials.clear(); g.data.materials.append(litter_mat()); g.location.z = -.15
    if trail:
        path = bpy.data.materials.new('trail'); path = M('trail', (.13, .09, .06), .95)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4, .02)); p = bpy.context.object; p.scale = (1.1, 30, 1); p.rotation_euler.z = .12; p.data.materials.append(path)
    r = random.Random(11)
    for k in range(int(55 * density)):
        x = r.uniform(-22, 22); y = r.uniform(-6, 40)
        if y < open_front and abs(x) < 4.5: continue
        if y < open_front + 3 and abs(x) < 2.2: continue
        if trail and abs(x - (y - 4) * -.12) < 1.6: continue
        hh = r.uniform(6, 14)
        (pine if r.random() < .55 else oak)((x, y, -.1), hh, k)
    rocks(16, 5, 2.5, 14, avoid=lambda x, y: y < 2.5 and abs(x) < 3.5)
    rod('log', (-3.2, 2.6, .12), (-.8, 3.4, .16), .16, BARK, verts=16)

def flashlight(parts, arm, on=True, energy=55, size=22):
    """a small black flashlight in the hand, pointing along the arm, with a warm beam"""
    piv = parts[arm]
    bpy.ops.mesh.primitive_cylinder_add(radius=.018, depth=.1, location=(0, 0, -.28), vertices=16); fl = bpy.context.object; fl.parent = piv
    fl.data.materials.append(M('flash', (.02, .02, .022), .35, .6))
    bpy.ops.mesh.primitive_circle_add(radius=.016, fill_type='NGON', location=(0, 0, -.331)); lens = bpy.context.object; lens.parent = piv
    lens.data.materials.append(kit.mat_emit('lens', (1, .9, .7), 40 if on else 0))
    if on:
        li = bpy.data.lights.new('beam', 'SPOT'); li.energy = energy; li.color = (1, .85, .62); li.spot_size = math.radians(size); li.spot_blend = .3; li.shadow_soft_size = .01
        o = kit.link(bpy.data.objects.new('beam', li)); o.parent = piv; o.location = (0, 0, -.34)

def whistle(parts, root):
    bpy.ops.mesh.primitive_cylinder_add(radius=.022, depth=.08, location=(0, -.235, .655), rotation=(math.pi / 2, 0, 0), vertices=16); w = bpy.context.object
    w.parent = root; w.data.materials.append(M('whistle', (1, .35, .03), .3, coat=.6))

def trash_bag(root):
    """a big black contractor bag pulled over the body, face showing through a torn hole"""
    m = bpy.data.materials.new('bag'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.012, .012, .014, 1); bs.inputs['Roughness'].default_value = .28; bs.inputs['Coat Weight'].default_value = .4
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; nz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nz.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, .48), segments=48, ring_count=24); b = bpy.context.object; b.parent = root
    b.scale = (.3, .26, .52); b.data.materials.append(m); bpy.ops.object.shade_smooth()
    dm = b.modifiers.new('wr', 'DISPLACE'); tx = bpy.data.textures.new('wrinkle', 'CLOUDS'); tx.noise_scale = .12; dm.texture = tx; dm.strength = .05
    # cut the face hole: a boolean sphere in front of the face
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.21, location=(0, -.12, .8)); cut = bpy.context.object; cut.parent = root
    bo = b.modifiers.new('hole', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; cut.hide_render = True; cut.display_type = 'WIRE'

SIT = dict(legs={'leg_l': (-85, 0, 0), 'leg_r': (-85, 0, 0)})
def plate():
    if name == 'hook':
        forest('night', open_front=3)
        cs = cast({'kai': dict(loc=(.35, 0, 0), expr='scared', rot=(0, 0, 25), arms={'arm_r': (-20, 95, 0), 'arm_l': (0, -15, 0)}),
                   'leo': dict(loc=(-.4, .25, 0), expr='scared', rot=(0, 0, -15), h=.95, arms={'arm_l': (-40, 0, -30), 'arm_r': (-40, 0, 30)})})
        flashlight(cs['kai'][1], 'arm_r', energy=160, size=20)
        area('key', (1.2, -1.8, 1.4), (0, .1, .8), 18, (1, .7, .45), 1.2)
        haze(.035, (0, 8, 3), (14, 14, 3.5), (.8, .85, 1))
        area('rimL', (-1.5, 3, 1.8), (-.3, .2, .7), 25, (.35, .55, 1), 1.5); area('fill', (1.5, -2.5, 1.2), (0, .2, .7), 12, (.4, .55, 1), 2)
        point('bounce', (0, -.5, .9), 3, (1, .7, .45), .4)
        cam((.1, -2.2, .72), (0, 1.0, .72), 32, 4.0, 2.3)
    elif name == 'dusk_wide':
        forest('dusk', trail=True, open_front=2)
        cast({'kai': dict(loc=(.15, 1.0, 0), expr='neutral', rot=(0, 0, 5), arms={'arm_l': (20, 0, 0), 'arm_r': (-20, 0, 0)}),
              'leo': dict(loc=(-.45, 1.6, 0), expr='happy', rot=(0, 0, -10), h=.95, arms={'arm_l': (-25, 0, 0), 'arm_r': (25, 0, 0)})})
        haze(.02, (0, 10, 3), (20, 20, 4), (1, .75, .55))
        area('key', (2, -2, 2), (0, 1.3, .7), 40, (1, .62, .35), 2)
        cam((.4, -1.8, 1.0), (-.1, 3, 1.1), 24, 5.6, 3.2)
    elif name == 'lost_wide':
        forest('blue', open_front=3)
        cast({'kai': dict(loc=(.4, .2, 0), expr='worried', rot=(0, 0, 15)),
              'leo': dict(loc=(-.4, .4, 0), expr='happy', rot=(0, 0, -40), h=.95, arms={'arm_r': (0, 100, 0), 'arm_l': (0, -15, 0)})})
        haze(.03, (0, 8, 3), (16, 16, 3.5), (.6, .7, 1))
        area('key', (1.6, -2.2, 1.8), (0, .3, .7), 35, (1, .65, .4), 2); area('rim', (-1.5, 3, 1.6), (0, .3, .8), 50, (.4, .6, 1), 2)
        cam((0, -3.0, .9), (0, 1.5, .8), 28, 5.6, 3.2)
    elif name == 'cu_leo_point':
        forest('blue', open_front=3)
        cast({'leo': dict(loc=(0, 0, 0), expr='surprised', rot=(0, 0, -30), arms={'arm_r': (0, 100, 0), 'arm_l': (-30, 0, 0)})})
        area('key', (1.0, -1.4, 1.3), (0, 0, .8), 35, (1, .65, .4), 1.5); area('rim', (-1.0, 1.5, 1.4), (0, 0, .8), 50, (.4, .6, 1), 1.5)
        cam((-.15, -1.25, .85), (0, 0, .78), 45, 2.0)
    elif name == 'cu_kai_stop':
        forest('blue', open_front=3)
        cast({'kai': dict(loc=(0, 0, 0), expr='angry', rot=(0, 0, 10), arms={'arm_r': (-100, 0, -10), 'arm_l': (0, -12, 0)})})
        area('key', (-1.0, -1.4, 1.3), (0, 0, .8), 40, (1, .65, .4), 1.5); area('rim', (1.0, 1.5, 1.4), (0, 0, .8), 55, (.4, .6, 1), 1.5)
        cam((.2, -1.3, .85), (0, 0, .76), 42, 2.0)
    elif name in ('sit_tree', 'bag'):
        forest('night', open_front=3)
        cyl('bigpine', (TREE[0], TREE[1], 1.5), .32, 3.4, BARK, verts=24, r2=.24)
        for k in range(5): rod(f'root{k}', (TREE[0], TREE[1], .1), (TREE[0] + .7 * math.cos(k * 1.3 + .4), TREE[1] + .5 * math.sin(k * 1.3 + .4), -.06), .07, BARK, r2=.02)
        sp = {'kai': dict(loc=(.38, TREE[1] - .45, -.2), expr='worried', rot=(0, 0, 10), **SIT, arms={'arm_l': (-40, 0, 20), 'arm_r': (-40, 0, -20)}),
              'leo': dict(loc=(-.38, TREE[1] - .45, -.2), expr='scared', rot=(0, 0, -10), h=.95, **SIT, arms={'arm_l': (-50, 0, -40), 'arm_r': (-50, 0, 40)})}
        cs = cast(sp)
        if name == 'bag': trash_bag(cs['leo'][0])
        # flashlight lying on the ground, beam up into the branches
        cyl('flash_g', (0, TREE[1] - .9, .03), .02, .12, M('flash', (.02, .02, .022), .35, .6), rot=(math.radians(60), 0, 0))
        spot('beamup', (0, TREE[1] - .92, .07), (0, TREE[1] + 1.2, 4), 60, (1, .85, .62), 30)
        haze(.05, (0, 3, 2.5), (10, 10, 3), (.7, .8, 1))
        point('glow', (0, TREE[1] - .9, .25), 4, (1, .7, .45), .3)
        area('rim', (-1.4, TREE[1] + 1.4, 1.5), (0, TREE[1] - .4, .5), 40, (.35, .55, 1), 1.5)
        area('fill', (0, -1.5, 1.0), (0, TREE[1] - .4, .5), 6, (.4, .55, 1), 2)
        if name == 'sit_tree': cam((0, -1.6, .75), (0, TREE[1] - .3, .55), 30, 4.0, 2.3)
        else: cam((-.25, TREE[1] - 1.7, .62), (-.35, TREE[1] - .45, .52), 40, 2.4, 1.3)
    elif name == 'cu_leo_shiver':
        forest('night', open_front=3)
        cyl('bigpine', (TREE[0], TREE[1], 1.5), .32, 3.4, BARK, verts=24, r2=.24)
        cast({'leo': dict(loc=(-.38, TREE[1] - .45, -.2), expr='scared', rot=(0, 0, -10), h=.95, **SIT, arms={'arm_l': (-60, 0, -55), 'arm_r': (-60, 0, 55)})})
        haze(.04, (0, 3, 2.5), (10, 10, 3), (.7, .8, 1))
        point('glow', (-.1, TREE[1] - 1.1, .2), 5, (1, .7, .45), .3)
        area('rim', (-1.4, TREE[1] + 1.0, 1.4), (-.38, TREE[1] - .45, .5), 45, (.35, .55, 1), 1.2)
        cam((-.25, TREE[1] - 1.45, .6), (-.38, TREE[1] - .45, .58), 50, 2.0)
    elif name == 'cu_kai_whistle':
        forest('night', open_front=3)
        cyl('bigpine', (TREE[0], TREE[1], 1.5), .32, 3.4, BARK, verts=24, r2=.24)
        cs = cast({'kai': dict(loc=(.38, TREE[1] - .45, -.2), expr='worried', rot=(0, 0, 10), **SIT, arms={'arm_r': (-140, 0, -45), 'arm_l': (-40, 0, 20)})})
        whistle(cs['kai'][1], cs['kai'][0])
        haze(.04, (0, 3, 2.5), (10, 10, 3), (.7, .8, 1))
        point('glow', (.2, TREE[1] - 1.1, .2), 5, (1, .7, .45), .3)
        area('rim', (1.4, TREE[1] + 1.0, 1.4), (.38, TREE[1] - .45, .5), 45, (.35, .55, 1), 1.2)
        cam((.5, TREE[1] - 1.75, .62), (.38, TREE[1] - .45, .6), 42, 2.0)
    elif name == 'rescue':
        forest('night', open_front=2, density=1.2)
        haze(.06, (0, 10, 3), (20, 20, 3.5), (.7, .8, 1))
        for k, (x, y) in enumerate(((-3.5, 12), (1.5, 16), (5, 10))):
            spot(f'sar{k}', (x, y, 1.4), (x * .3, 0, .3), 220, (1, .86, .62), 18)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.06, location=(x, y - .1, 1.4)); bpy.context.object.data.materials.append(kit.mat_emit('sarl', (1, .9, .7), 60))
        cam((0, -2, .8), (0, 10, 1.4), 24, 8, 12)
    elif name == 'lone_tree':
        forest('night', open_front=6, density=.7)
        mo = bpy.data.objects['moon']; mo.data.energy = .6
        cyl('bigpine', (0, 4, 2.0), .38, 4.4, BARK, verts=24, r2=.26); oak((0, 4, -.1), 8, 999)
        for k in range(5): rod(f'root{k}', (0, 4, .1), (.8 * math.cos(k * 1.3 + .4), 4 + .6 * math.sin(k * 1.3 + .4), -.08), .08, BARK, r2=.02)
        haze(.05, (0, 8, 3), (14, 14, 3.5), (.6, .7, 1))
        area('rim', (-2, 6.5, 3), (0, 4, 1), 120, (.4, .6, 1), 3)
        cam((.8, -1.5, 1.1), (0, 4, 1.4), 28, 8, 5.6)
    elif name == 'hug':
        forest('blue', open_front=3)
        cyl('bigpine', (TREE[0], TREE[1], 1.5), .2, 3.4, BARK, verts=24, r2=.15)
        cast({'leo': dict(loc=(0, TREE[1] + .3, 0), expr='happy', rot=(0, 0, 0), h=.95, arms={'arm_l': (-80, 0, -30), 'arm_r': (-80, 0, 30)}),
              'kai': dict(loc=(.75, TREE[1] - .35, 0), expr='smirk', rot=(0, 0, 25))})
        haze(.03, (0, 8, 3), (16, 16, 3.5), (.6, .7, 1))
        area('key', (1.6, -1.5, 1.8), (0, 1.0, .7), 40, (1, .65, .4), 2); area('rim', (-1.5, 3, 1.6), (0, 1, .8), 50, (.4, .6, 1), 2)
        cam((-1.6, TREE[1] - .45, .85), (0, TREE[1] + .25, .62), 32, 4.0)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
