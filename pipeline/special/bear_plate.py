"""Pick-a-scenario: a bear charges you. Run, climb a tree, play dead, or bear spray? One Cycles still per plate (bear_anim.py animates in 2D).
python3 bear_plate.py <plate> [res_scale] -> bear/plates/<plate>.png (+ .txt with projected 2D points)
Set: late-autumn mixed forest at dusk (forest() from lost_plate.py), Leo as 'you', bears from kit.bear() at real size x BS
(cast members are ~1 unit tall = one person ~1.75 m, so bears are scaled by BS = 0.57 to stay true to human scale).
Plates: hook (grizzly charging the camera, jaws open), leo_cu (Leo scared), run (Leo running, grizzly charging behind), gallop (grizzly side view),
  tree (Leo up a trunk, black bear climbing below), climb_cu (black bear's claws on bark), gtree (grizzly reaching up a trunk),
  dead (Leo face down, hands behind neck, legs spread, pack on; grizzly sniffing), dead_cu, black_cu (black bear face), fight (Leo hitting
  a black bear with a stick), spray (Leo standing his ground with bear spray, grizzly charging), can_cu (the spray can), bluff (grizzly veering
  away), trail (Leo on the trail at sunset, spray on his belt)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.75
OUT = '/home/claude/b3d/bear/plates'; os.makedirs(OUT, exist_ok=True)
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

# ------------------------------------------------------------------ bear-specific props
from bpy_extras.object_utils import world_to_camera_view
BS = .57; PTS = {}
def proj(c, p):
    bpy.context.view_layer.update(); v = world_to_camera_view(sc, c, Vector(p)); return (round(v.x, 4), round(1 - v.y, 4))
def bear_at(kind, pose, loc, yaw_deg, **kw):
    r, info = kit.bear(kind, pose, scale=BS, **kw); r.location = loc
    r.rotation_euler = (r.rotation_euler.x, r.rotation_euler.y, math.radians(yaw_deg)); bpy.context.view_layer.update()
    info['nose'] = info['head'].matrix_world @ Vector((.43, 0, -.03)); return r, info
def backpack(root):
    m = M('pack', (.06, .16, .1), .7)
    bpy.ops.mesh.primitive_cube_add(location=(0, .16, .45)); b = bpy.context.object; b.scale = (.11, .06, .14); b.parent = root; b.data.materials.append(m)
    bv = b.modifiers.new('b', 'BEVEL'); bv.width = .04; bv.segments = 5; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cube_add(location=(0, .22, .4)); p = bpy.context.object; p.scale = (.08, .02, .06); p.parent = root; p.data.materials.append(M('pocket', (.04, .1, .07), .7))
    for sx in (-1, 1): rod('strap', (sx * .07, .1, .56), (sx * .08, -.11, .4), .012, M('strap', (.02, .02, .02), .6)).parent = root
def spray_can(piv, out=True):
    """bear spray: an orange can (~9 oz), black safety cap + trigger, held in the hand pointing along the arm"""
    can = M('can', (.95, .32, .03), .35, coat=.6); blk = M('canb', (.02, .02, .02), .4)
    bpy.ops.mesh.primitive_cylinder_add(radius=.028, depth=.15, location=(0, 0, -.26), vertices=32); c = bpy.context.object; c.parent = piv; c.data.materials.append(can); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(radius=.024, depth=.04, location=(0, 0, -.355), vertices=24); t = bpy.context.object; t.parent = piv; t.data.materials.append(blk)
    bpy.ops.mesh.primitive_cube_add(location=(0, -.03, -.36)); tr = bpy.context.object; tr.scale = (.008, .02, .01); tr.parent = piv; tr.data.materials.append(blk)
    bpy.ops.mesh.primitive_cylinder_add(radius=.0288, depth=.07, location=(0, 0, -.27), vertices=32); lb = bpy.context.object; lb.parent = piv; lb.data.materials.append(M('label', (.92, .9, .84), .5)); bpy.ops.object.shade_smooth()
    return c
def stick(piv):
    rod('stick', (0, 0, -.22), (0, 0, -.62), .018, BARK, r2=.012).parent = piv

def plate():
    global BARK
    if name == 'hook':   # grizzly charging straight at a low camera, jaws open, sunset behind
        forest('dusk', open_front=6)
        r, i = bear_at('grizzly', 'gallop', (0, 1.25, 0), -112, gape=1.0, fur_mul=1.4)
        haze(.03, (0, 10, 3), (20, 20, 4), (1, .72, .5))
        area('rim', (-1.2, 3.0, 1.4), (0, 1.25, .5), 140, (1, .62, .32), 1.2); area('rim2', (1.3, 3.0, 1.2), (0, 1.25, .5), 110, (1, .55, .3), 1.2)
        area('key', (.6, -.3, .9), (0, 1.0, .5), 45, (1, .8, .58), 1.0); area('fill', (-.9, -.2, .5), (0, 1.0, .5), 14, (.45, .6, 1), 1.2)
        point('mouth', (0, .6, .45), 3, (1, .7, .5), .2)
        hc = (i['nose'] + i['head'].matrix_world.translation) / 2; cl = Vector((hc.x + .22, hc.y - 1.05, hc.z + .02)); c = cam(tuple(cl), (hc.x, hc.y, hc.z - .14), 30, 3.2, (cl - hc).length); PTS['nose'] = proj(c, i['nose'])
    elif name == 'leo_cu':
        forest('dusk', open_front=3)
        cast({'leo': dict(loc=(0, 0, 0), expr='scared', rot=(0, 0, -12), arms={'arm_l': (-60, 0, -40), 'arm_r': (-60, 0, 40)})})
        haze(.02, (0, 8, 3), (16, 16, 3.5), (1, .72, .5))
        area('key', (1.0, -1.4, 1.3), (0, 0, .8), 30, (1, .7, .45), 1.5); area('rim', (-1.0, 1.5, 1.4), (0, 0, .8), 60, (1, .6, .35), 1.5)
        area('fill', (-1.2, -1.2, 1.0), (0, 0, .8), 8, (.4, .55, 1), 1.5)
        cam((.1, -1.2, .82), (0, 0, .78), 45, 2.0)
    elif name == 'run':   # Leo sprinting toward camera, grizzly charging behind him
        forest('dusk', open_front=3)
        cast({'leo': dict(loc=(-.35, .2, .05), expr='scared', rot=(-12, 0, -8), arms={'arm_l': (60, 0, -20), 'arm_r': (-70, 0, 20)}, legs={'leg_l': (50, 0, 0), 'leg_r': (-45, 0, 0)})})
        bear_at('grizzly', 'gallop', (.55, 1.6, 0), -115, gape=.7)
        haze(.025, (0, 10, 3), (20, 20, 4), (1, .72, .5))
        area('key', (1.8, -1.8, 1.8), (0, 1, .6), 60, (1, .66, .38), 2); area('bkey', (1.4, .4, 1.2), (.55, 1.6, .4), 40, (1, .7, .45), 1.2); area('rim', (-1.6, 4, 1.6), (0, 1.5, .6), 90, (1, .6, .32), 2)
        area('fill', (-1.6, -1.5, 1), (0, 1, .6), 8, (.4, .55, 1), 2)
        cam((.3, -2.2, .7), (0, 1.2, .6), 30, 4.0, 2.6)
    elif name == 'gallop':   # side view, for the speed beat
        forest('dusk', open_front=3, density=1.2)
        r, i = bear_at('grizzly', 'gallop', (0, 1.0, 0), 0, gape=.4, fur_mul=1.3)
        haze(.025, (0, 10, 3), (20, 20, 4), (1, .72, .5))
        area('key', (1.0, -1.2, 1.4), (0, 1, .5), 70, (1, .7, .45), 2); area('rim', (-.5, 3.0, 1.5), (0, 1, .5), 140, (1, .6, .32), 2)
        area('fill', (-1.5, -1.2, .8), (0, 1, .5), 6, (.4, .55, 1), 2)
        c = cam((.05, -1.6, .45), (.05, 1.0, .45), 30, 4.0); PTS['nose'] = proj(c, i['nose'])
    elif name in ('tree', 'climb_cu', 'gtree'):
        forest('dusk', open_front=3)
        TR = (0, 1.0); cyl('climbtree', (TR[0], TR[1], 1.8), .17, 4.0, BARK, verts=32, r2=.11)
        for k in range(5): rod(f'root{k}', (TR[0], TR[1], .1), (TR[0] + .5 * math.cos(k * 1.3 + .4), TR[1] + .4 * math.sin(k * 1.3 + .4), -.06), .05, BARK, r2=.015)
        for k, z in enumerate((1.9, 2.4, 2.9)): rod(f'limb{k}', (TR[0], TR[1], z), (TR[0] + (.8 if k % 2 else -.8), TR[1] + .2, z + .3), .035, BARK, r2=.01)
        if name in ('tree', 'climb_cu'):
            cast({'leo': dict(loc=(TR[0], TR[1] - .2, 1.35), expr='scared', rot=(0, 0, 0), arms={'arm_l': (-160, 0, 25), 'arm_r': (-160, 0, -25)}, legs={'leg_l': (-60, 0, 20), 'leg_r': (-60, 0, -20)})})
            r, i = bear_at('black', 'climb', (TR[0] - .05, TR[1] - .26, .46), 90, head_pitch=10)
        else:
            cast({'leo': dict(loc=(TR[0], TR[1] - .2, 1.45), expr='scared', arms={'arm_l': (-160, 0, 25), 'arm_r': (-160, 0, -25)}, legs={'leg_l': (-60, 0, 20), 'leg_r': (-60, 0, -20)})})
            r, i = bear_at('grizzly', 'climb', (TR[0] - .05, TR[1] - .3, .5), 90, head_pitch=15, gape=.6)
        haze(.025, (0, 8, 3), (16, 16, 4), (1, .72, .5))
        area('key', (1.2, -1.5, 1.6), (0, 1, 1), 60, (1, .68, .4), 2); area('bkey', (1.0, .2, .6), (0, .8, .5), 30, (1, .72, .5), 1); area('rim', (-1.4, 2.6, 2), (0, 1, 1), 80, (1, .6, .32), 2)
        area('fill', (-1.4, -1.2, 1), (0, 1, 1), 8, (.4, .55, 1), 2)
        if name == 'climb_cu': cam((.9, .1, .75), (0, .75, .7), 40, 2.4)
        else: cam((1.3, -1.7, .9), (0, 1, 1.0), 30, 4.0)
    elif name in ('dead', 'dead_cu'):
        forest('dusk', open_front=3)
        cs = cast({'leo': dict(loc=(0, .3, .1), expr='scared', rot=(90, 0, 0), arms={'arm_l': (155, 0, 25), 'arm_r': (155, 0, -25)}, legs={'leg_l': (0, -22, 0), 'leg_r': (0, 22, 0)})})
        backpack(cs['leo'][0])
        if name == 'dead':
            r, i = bear_at('grizzly', 'sniff', (.75, .55, 0), 165)
            cam((-1.3, -1.6, 1.3), (.3, .05, .15), 30, 5.6)
        else: cam((-.75, -.95, .42), (0, -.38, .12), 40, 2.4)
        haze(.02, (0, 8, 3), (16, 16, 3.5), (1, .72, .5))
        area('key', (1.4, -1.2, 2.0), (0, .4, 0), 40, (1, .68, .42), 2); area('rim', (-1.4, 2.2, 1.6), (0, .4, .2), 70, (1, .6, .32), 2)
        area('fill', (-1.2, -1.2, 1.2), (0, .4, .2), 8, (.4, .55, 1), 2)
    elif name == 'black_cu':
        forest('dusk', open_front=3)
        r, i = bear_at('black', 'stand', (0, .6, 0), -90, gape=.9, head_pitch=8, fur_mul=1.4)
        haze(.02, (0, 8, 3), (16, 16, 3.5), (1, .72, .5))
        area('key', (.8, -.8, 1.0), (0, .4, .5), 24, (1, .72, .48), 1.5); area('rim', (-1.0, 1.8, 1.2), (0, .5, .5), 90, (1, .6, .32), 1.5)
        area('rim2', (1.0, 1.8, 1.0), (0, .5, .5), 60, (1, .6, .32), 1.5)
        c = cam((.05, -.45, .5), (0, .55, .5), 40, 2.4); PTS['nose'] = proj(c, i['nose'])
    elif name == 'fight':
        forest('dusk', open_front=3)
        cs = cast({'leo': dict(loc=(-.2, 0, 0), expr='angry', rot=(0, 0, 60), arms={'arm_r': (-150, 0, 10), 'arm_l': (-40, 0, 0)}, legs={'leg_l': (20, 0, 0), 'leg_r': (-20, 0, 0)})})
        stick(cs['leo'][1]['arm_r'])
        r, i = bear_at('black', 'stand', (.75, .3, 0), 195, gape=.8, head_pitch=6)
        haze(.02, (0, 8, 3), (16, 16, 3.5), (1, .72, .5))
        area('key', (.2, -1.6, 1.6), (.2, .2, .6), 34, (1, .68, .42), 2); area('rim', (.2, 2.4, 1.6), (.2, .2, .6), 90, (1, .6, .32), 2)
        area('fill', (-1.6, -1, 1), (0, .2, .6), 8, (.4, .55, 1), 2)
        c = cam((.2, -2.6, .75), (.2, .2, .5), 30, 4.0); PTS['nose'] = proj(c, i['nose'])
    elif name in ('spray', 'bluff'):
        forest('dusk', open_front=3)
        cs = cast({'leo': dict(loc=(-.3, 0, 0), expr='angry' if name == 'spray' else 'surprised', rot=(0, 0, 70),
                               arms={'arm_r': (-90, 0, 0), 'arm_l': (-80, 0, 15)}, legs={'leg_l': (12, 0, 0), 'leg_r': (-12, 0, 0)})})
        can = spray_can(cs['leo'][1]['arm_r'])
        if name == 'spray': r, i = bear_at('grizzly', 'gallop', (1.05, .5, 0), 195, gape=.9)
        else: r, i = bear_at('grizzly', 'stand', (.75, .7, 0), 120, head_yaw=-30, stride=.8)
        haze(.025, (0, 10, 3), (20, 20, 4), (1, .72, .5))
        area('key', (.2, -1.8, 1.6), (.2, .3, .6), 36, (1, .68, .42), 2); area('rim', (.4, 2.8, 1.6), (.2, .3, .6), 100, (1, .6, .32), 2)
        area('fill', (-1.6, -1, 1), (0, .3, .6), 8, (.4, .55, 1), 2)
        c = cam((.42, -3.1, .72), (.42, .35, .48), 28, 4.0)
        bpy.context.view_layer.update(); PTS['can'] = proj(c, can.matrix_world @ Vector((0, 0, -.38))); PTS['nose'] = proj(c, i['nose'])
    elif name == 'can_cu':
        forest('dusk', open_front=3)
        cs = cast({'leo': dict(loc=(0, 0, 0), expr='angry', rot=(0, 0, 70), arms={'arm_r': (-90, 0, 0), 'arm_l': (-80, 0, 15)})})
        can = spray_can(cs['leo'][1]['arm_r'])
        area('key', (.3, -1.0, 1.0), (.2, 0, .55), 22, (1, .7, .45), 1.2); area('rim', (.8, 1.2, 1.0), (.2, 0, .55), 60, (1, .6, .32), 1.2)
        bpy.context.view_layer.update(); cp_ = can.matrix_world.translation.copy(); c = cam(tuple(cp_ + Vector((.04, -.6, .12))), tuple(cp_ + Vector((.04, 0, .0))), 38, 2.4); PTS['can'] = proj(c, can.matrix_world @ Vector((0, 0, -.38)))
        PTS['label'] = proj(c, can.matrix_world @ Vector((0, 0, -.3)))
    elif name == 'trail':
        forest('dusk', open_front=2)
        cs = cast({'leo': dict(loc=(-.2, 1.2, 0), expr='happy', rot=(0, 0, 160), arms={'arm_l': (20, 0, 0), 'arm_r': (-20, 0, 0)}, legs={'leg_l': (15, 0, 0), 'leg_r': (-15, 0, 0)})})
        backpack(cs['leo'][0])
        haze(.02, (0, 10, 3), (20, 20, 4), (1, .75, .55))
        area('key', (2, -2, 2), (0, 1.3, .7), 40, (1, .62, .35), 2); area('rim', (-1, 4, 1.6), (0, 1.3, .7), 60, (1, .6, .32), 2)
        cam((.4, -1.8, 1.0), (-.1, 3, 1.1), 24, 5.6, 3.2)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
if PTS: open(f'{OUT}/{name}.txt', 'w').write(''.join(f'{k} {x} {y}\n' for k, (x, y) in PTS.items()))
print('WROTE', sc.render.filepath)
