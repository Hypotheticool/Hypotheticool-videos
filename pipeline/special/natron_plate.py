"""What if you jumped into Lake Natron? One Cycles still per plate (animated in 2D by natron_anim.py).
python3 natron_plate.py <plate> [res_scale] -> /home/claude/b3d/natron/plates/<plate>.png (+ fx_<plate>.json)
Reference look (NASA Earth Observatory + photo references, see research log): shallow red/orange soda lake with pink-white
polygonal salt (trona/natron) crust, flat mudflats, the rift escarpment, and the steep grey cone of Ol Doinyo Lengai with
white-streaked carbonatite flows near the summit; pink lesser flamingos with dark crimson bills.
plates: lake_wide, lake_low, orbit, macro, springs, wade, wade_cu, stone_bird, shore, crystals, mummy, lengai, lengai_cu,
  flamingos, nests, legs"""
import sys, math, os, json, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else .6
OUT = '/home/claude/b3d/natron/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 24)))
sc.cycles.adaptive_threshold = 0.05; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2
R = math.radians; FX = {}; rnd = random.Random(5)

def M(nm, col, rough=.5, metal=0.0, coat=0.0): return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)
def cyl(nm, loc, r, depth, mat, rot=(0, 0, 0), verts=24, r2=None, parent=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = nm; o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o
def ball(nm, loc, r, mat, scale=(1, 1, 1), parent=None, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2); o = bpy.context.object; o.name = nm
    o.scale = scale; o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o
def cam(loc, look, lens, fstop=None, fd=None):
    c, t = kit.camera(loc, look, lens=lens); sc.camera = c; c.data.clip_start = .01; c.data.clip_end = 60000
    if fstop: c.data.dof.use_dof = True; c.data.dof.focus_distance = fd or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c
def proj(key, p):
    bpy.context.view_layer.update(); v = world_to_camera_view(sc, sc.camera, Vector(p)); FX[key] = [round(v.x, 4), round(1 - v.y, 4)]
def area(loc, at, energy, color=(1, 1, 1), size=3):
    li = bpy.data.lights.new('ar', 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new('ar', li)); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def tube(nm, pts, r, mat, taper=None, parent=None):
    """bezier tube through pts (neck, legs, branches)"""
    cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts): bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    if taper:
        for bp, t in zip(sp.bezier_points, taper): bp.radius = t
    o = kit.link(bpy.data.objects.new(nm, cu)); o.data.materials.append(mat)
    if parent: o.parent = parent
    return o

# ------------------------------------------------------------------ materials
def nmix(nm, c0, c1, scale, rough0, rough1, bump=.3, bscale=40, thresh=(.45, .55), voronoi=False, coord='Object'):
    """two-material mix by a noise mask: c0/rough0 where the mask is low, c1/rough1 where high"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord')
    if voronoi:
        nz = N.new('ShaderNodeTexVoronoi'); nz.feature = 'DISTANCE_TO_EDGE'; nz.inputs['Scale'].default_value = scale; out = nz.outputs['Distance']
    else:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = .6; out = nz.outputs['Fac']
    L.new(tc.outputs[coord], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = thresh[0]; mr.inputs['From Max'].default_value = thresh[1]; L.new(out, mr.inputs['Value'])
    mc = N.new('ShaderNodeMixRGB'); mc.inputs[1].default_value = (*c0, 1); mc.inputs[2].default_value = (*c1, 1); L.new(mr.outputs[0], mc.inputs[0])
    n3 = N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = scale * 6; L.new(tc.outputs[coord], n3.inputs['Vector'])
    mv = N.new('ShaderNodeMixRGB'); mv.blend_type = 'MULTIPLY'; mv.inputs[0].default_value = .35; L.new(mc.outputs[0], mv.inputs[1]); L.new(n3.outputs['Color'], mv.inputs[2])
    L.new(mv.outputs[0], bs.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough0; rr.inputs['To Max'].default_value = rough1; L.new(mr.outputs[0], rr.inputs['Value']); L.new(rr.outputs[0], bs.inputs['Roughness'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = bscale; L.new(tc.outputs[coord], n2.inputs['Vector'])
    bm = N.new('ShaderNodeMath'); bm.operation = 'MULTIPLY'; L.new(n2.outputs['Fac'], bm.inputs[0]); L.new(mr.outputs[0], bm.inputs[1])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; L.new(bm.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    bs.inputs['IOR'].default_value = 1.34; L.new(bs.outputs[0], o.inputs[0]); return m
RED = (.42, .045, .02); ORANGE = (.6, .16, .03); CRUST = (.86, .74, .68)
def lake_mat(scale=.02, crust=(.5, .6)):
    """red brine (haloarchaea/cyanobacteria pigments, glossy) broken by pink-white salt crust"""
    return bpy.data.materials.get('lake') or nmix('lake', RED, CRUST, scale, .04, .85, .4, 3, crust)
def crust_mat(): return bpy.data.materials.get('crustm') or nmix('crustm', (.72, .56, .5), (.93, .86, .82), 6, .9, .7, .6, 60, (.3, .7), voronoi=False)
def mud_mat(): return bpy.data.materials.get('mudm') or nmix('mudm', (.22, .15, .11), (.45, .36, .3), .3, .8, .95, .3, 30)
def chalk_mat(): return bpy.data.materials.get('chalk') or nmix('chalk', (.6, .58, .55), (.9, .88, .84), 260, .95, .85, 1.0, 1400, (.35, .65))
def pink(): return bpy.data.materials.get('pinkm') or M('pinkm', (.95, .42, .5), .55)
def pink_hi(): return bpy.data.materials.get('pinkh') or M('pinkh', (.9, .2, .32), .5)
def ground(size=4000, mat=None, z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); g = bpy.context.object; g.data.materials.append(mat or lake_mat()); return g

def escarpment(y=2600, x0=-3000, x1=3000):
    t = kit.terrain(size=6000, height=320, scale=1.6, kind='desert', seed=7); t.location = (0, y + 2600, -40)
    t.data.materials[0] = nmix('escm', (.24, .17, .12), (.42, .32, .24), .002, .9, .95, .3, .05)
def lengai(loc=(900, 4200, 0), h=1900, r=1700, streaks=True, far=True):
    """Ol Doinyo Lengai (~16-20 km south of the lake, ~2,960 m): steep cone (~45 deg upper slopes) on a broad apron,
    grey-brown flanks, pale grey-white weathered carbonatite on the upper slopes and summit"""
    if far: loc = (loc[0] * 3.2, max(loc[1] * 3.2, 13000), loc[2]); h, r = 2300, 2700
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r * .06, depth=h, location=(loc[0], loc[1], loc[2] + h / 2), vertices=96)
    o = bpy.context.object; o.name = 'lengai'
    sub = o.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 4; sub.render_levels = 4
    d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('lg', 'CLOUDS'); tx.noise_scale = .35 * r / 1700; tx.noise_depth = 3; d.texture = tx; d.strength = h * .04
    bpy.ops.mesh.primitive_cone_add(radius1=r * 2.2, radius2=r * .7, depth=h * .22, location=(loc[0], loc[1], loc[2] + h * .11 - 20), vertices=96)
    ap = bpy.context.object; ap.name = 'apron'
    m = bpy.data.materials.new('lengm'); nt, N, L = kit.nodes(m); out = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5; nz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Generated'], nz.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = .35; L.new(sep.outputs['Z'], ad.inputs[2])
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = .25; e[0].color = (.16, .13, .1, 1); e[1].position = .62; e[1].color = (.42, .4, .37, 1)
    el = e.new(.85); el.color = (.8, .79, .76, 1)
    L.new(ad.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .92
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 40; L.new(tc.outputs['Generated'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], out.inputs[0]); o.data.materials.append(m); bpy.ops.object.shade_smooth()
    ap.data.materials.append(bpy.data.materials.get('apronm') or nmix('apronm', (.2, .16, .12), (.34, .28, .22), .002, .9, .95, .2, .05)); bpy.ops.object.shade_smooth()
    return o
def lengai_near(h=1900, R=2600):
    """detailed Lengai for its own plates: grid heightfield, concave steep flanks (~45 deg near the top), small summit crater,
    noisy gullies; dark grey-brown lower flanks -> pale grey-white carbonatite-coated upper cone"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=260, size=R * 2.4); o = bpy.context.object; o.name = 'lengai'
    r = random.Random(3); import mathutils.noise as mn
    for v in o.data.vertices:
        x, y = v.co.x, v.co.y; d = math.hypot(x, y); a = math.atan2(y, x)
        rr = R * (1 + .06 * math.sin(3 * a + 1) + .04 * math.sin(7 * a))
        z = h * max(0.0, 1 - d / rr) ** 1.45
        z += 60 * max(0.0, 1 - d / (R * 1.2))   # apron
        gul = mn.noise(Vector((a * 9, d / 300, 0)))   # radial gullies
        z += (h * .018 + z * .02) * gul + 25 * mn.noise(Vector((x / 400, y / 400, 1)))
        if d < R * .05: z -= 60 * (1 - d / (R * .05))   # summit crater
        v.co.z = z
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new('lengm2'); nt, N, L = kit.nodes(m); out = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    dv = N.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; L.new(sep.outputs['Z'], dv.inputs[0]); dv.inputs[1].default_value = h
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .004; nz.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], nz.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = .3; L.new(dv.outputs[0], ad.inputs[2])
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = .25; e[0].color = (.09, .075, .06, 1); e[1].position = .6; e[1].color = (.22, .2, .18, 1)
    el = e.new(.88); el.color = (.52, .5, .47, 1); el = e.new(1.05); el.color = (.7, .69, .66, 1)
    L.new(ad.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .93
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .05; n2.inputs['Detail'].default_value = 10; L.new(tc.outputs['Object'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], out.inputs[0]); o.data.materials.append(m)
    prof = lambda d: h * max(0.0, 1 - d / R) ** 1.45 + 60 * max(0.0, 1 - d / (R * 1.2))
    return o, prof
def crust_islands(n, x0, x1, y0, y1, smin, smax, seed=3, z=.02):
    r = random.Random(seed)
    for k in range(n):
        bpy.ops.mesh.primitive_circle_add(radius=1, vertices=14, fill_type='NGON', location=(r.uniform(x0, x1), r.uniform(y0, y1), z + r.uniform(0, .01)))
        o = bpy.context.object; s = r.uniform(smin, smax); o.scale = (s * r.uniform(.6, 1.6), s * r.uniform(.6, 1.4), 1); o.rotation_euler = (0, 0, r.random() * 6)
        for v in o.data.vertices: v.co.x *= r.uniform(.7, 1.25); v.co.y *= r.uniform(.7, 1.25)
        o.data.materials.append(crust_mat())

# ------------------------------------------------------------------ animals
def flamingo(loc, yaw=0.0, s=1.0, pose='stand', parent=None, lift=0.0):
    """lesser flamingo (~0.9 m tall): pink body, long S-neck, deep-pink head, dark crimson bent bill, long pink legs with backward 'knee'
    pose: stand | feed (head down in the water) | sit (on a nest mound)"""
    g = kit.link(bpy.data.objects.new('flamingo', None)); g.location = loc; g.rotation_euler = (0, 0, yaw); g.scale = (s, s, s)
    if parent: g.parent = parent
    pm, ph = pink(), pink_hi(); bill = bpy.data.materials.get('billm') or M('billm', (.18, .02, .03), .4)
    lz = 0 if pose == 'sit' else .5
    b = ball('fbody', (0, 0, lz + .1), .14, pm, (1.45, .8, .78), g)
    ball('ftail', (-.2, 0, lz + .1), .07, ph, (1.2, .7, .5), g)
    ball('fwing', (.0, .0, lz + .14), .12, ph, (1.35, .86, .55), g)
    if pose == 'feed':
        neck = [(.16, 0, lz + .14), (.3, 0, lz + .28), (.36, 0, lz + .12), (.38, 0, lz - .2), (.37, 0, lz - .44)]
        hp = (.37, 0, lz - .48)
    else:
        neck = [(.16, 0, lz + .14), (.24, 0, lz + .3), (.12, 0, lz + .46), (.16, 0, lz + .62), (.24, 0, lz + .68)]
        hp = (.27, 0, lz + .69)
    tube('fneck', neck, .028, pm, [1.4, 1.1, 1, .95, .9], g)
    hd = ball('fhead', hp, .042, ph, (1.2, .9, .95), g)
    if pose == 'feed':
        tube('fbill', [(hp[0], 0, hp[2] - .02), (hp[0] - .01, 0, hp[2] - .07), (hp[0] - .05, 0, hp[2] - .1)], .02, bill, [1.1, .8, .4], g)
    else:
        tube('fbill', [(hp[0] + .03, 0, hp[2]), (hp[0] + .08, 0, hp[2] - .01), (hp[0] + .1, 0, hp[2] - .05)], .02, bill, [1.1, .8, .4], g)
    ball('feye', (hp[0] + .015, -.035, hp[2] + .012), .008, M('feyem', (.9, .6, .1), .2), parent=g)
    if pose != 'sit':
        leg = bpy.data.materials.get('legm') or nmix('legm', (.7, .18, .25), (.85, .35, .4), 600, .5, .6, .6, 900)
        for sy, ph_ in ((-.04, 0), (.04, .1)):
            tube('fleg', [(0, sy, lz + .02), (-.02 + ph_ * .2, sy, lz - .22), (-.05, sy, lz - .25), (.0 + ph_ * .1, sy, lift + .02)], .009, leg, [1, .9, 1.3, .9], g)
    return g
def chalk_bird(loc, yaw=0.0, s=1.0, mat=None, wing=0.0, parent=None):
    """small bird (~20 cm, dove/finch-like) dried and crusted white by the natron: chalky, salt-flecked, perched upright"""
    mt = mat or chalk_mat(); g = kit.link(bpy.data.objects.new('cbird', None)); g.location = loc; g.rotation_euler = (0, 0, yaw); g.scale = (s, s, s)
    if parent: g.parent = parent
    ball('cb_body', (0, 0, .08), .06, mt, (1.35, .85, .95), g, 32)
    ball('cb_head', (.07, 0, .15), .035, mt, (1.05, .95, 1), g, 32)
    cyl('cb_beak', (.108, 0, .148), .012, .035, mt, rot=(0, R(95), 0), r2=.0, verts=12, parent=g)
    for sy in (-1, 1):
        w = ball('cb_wing', (-.01, sy * .045, .09), .05, mt, (1.6, .25, .75), g, 24); w.rotation_euler = (sy * R(10 + wing), R(-12), 0)
    t = ball('cb_tail', (-.1, 0, .05), .03, mt, (1.9, .7, .22), g); t.rotation_euler = (0, R(-25), 0)
    for sy in (-.018, .018):
        cyl('cb_leg', (.0, sy, .015), .005, .04, mt, verts=8, parent=g)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.007, location=(.088, -.026, .158)); e = bpy.context.object; e.parent = g; e.data.materials.append(M('cbeye', (.12, .11, .1), .3))
    return g
def dead_branch(base, pts, r, mat=None):
    m = mat or bpy.data.materials.get('branchm') or nmix('branchm', (.18, .14, .11), (.55, .5, .45), 8, .9, .85, .8, 80, (.4, .7))
    return tube('branch', [tuple(Vector(base) + Vector(p)) for p in pts], r, m, [1.0] + [max(.35, 1 - .2 * k) for k in range(1, len(pts))])

def golden(sun_el=7, rot=250, strength=.25, lamp=3.0): return kit.sky(sun_elevation=sun_el, sun_rotation=rot, strength=strength, sun_lamp_energy=lamp)

# ------------------------------------------------------------------ plates
def p_lake_wide():
    golden(8, 240, .3, 3.5)
    ground(40000, lake_mat(.0015, (.48, .58))); crust_islands(70, -600, 600, 60, 1400, 4, 30, 2)
    escarpment(); lengai((700, 4600, 0), 2000, 1800)
    cam((0, -40, 70), (60, 1400, 60), 30)
    proj('volcano', (700, 4600, 1500)); proj('water', (0, 300, 0))
def p_lake_low():
    golden(5, 245, .3, 3.5)
    ground(40000, lake_mat(.004, (.5, .6))); crust_islands(80, -120, 120, 10, 500, .5, 6, 4)
    escarpment(); lengai((-900, 5200, 0), 2000, 1800)
    r = random.Random(4)
    for k in range(40): flamingo((r.uniform(-70, 70), r.uniform(140, 320), 0), r.uniform(0, 6.2), 1.0, 'feed' if k % 3 else 'stand')
    cam((0, -2, 1.3), (0, 200, 10), 40)
    proj('water', (0, 20, 0)); proj('flock', (0, 220, 1))
def p_orbit():
    """the lake from ~400 km up (NASA ISS/Landsat views): red-orange lake in a brown rift, salt crust at the edges"""
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0)); land = bpy.context.object
    land.data.materials.append(nmix('rift', (.08, .06, .04), (.13, .1, .065), .03, .9, .95, .3, .4))
    bpy.ops.mesh.primitive_circle_add(radius=1, vertices=96, fill_type='NGON', location=(0, 0, .05)); lk = bpy.context.object
    lk.scale = (11, 28, 1); r = random.Random(8)
    for v in lk.data.vertices: f = 1 + .12 * math.sin(math.atan2(v.co.y, v.co.x) * 5 + 1) + r.uniform(-.04, .04); v.co.x *= f; v.co.y *= f
    lk.data.materials.append(nmix('lakeorb', (.33, .03, .015), (.62, .3, .25), .12, .2, .8, .1, 2, (.6, .8)))
    lengai((9, -36, 0), 1.2, 2.2, streaks=False, far=False)
    kit.sky(sun_elevation=50, sun_rotation=200, strength=.1, sun_lamp_energy=0); kit.sun_lamp(Vector((.4, -.3, .8)).normalized(), 1.1, (1, .97, .92))
    cam((0, -4, 150), (0, 0, 0), 24); sc.view_settings.exposure = -1.6
    proj('lake', (0, 0, 0)); proj('volcano', (6, -34, 0))
def p_macro():
    """the surface up close: red brine + pink crust plates, low sun"""
    golden(6, 230, .25, 3)
    ground(200, lake_mat(.5, (.52, .62)))
    crust_islands(60, -3, 3, 0, 14, .1, .7, 9, .004)
    cam((0, -1, .45), (0, 5, 0), 35, 2.2, 3.0)
    proj('c', (0, 3, 0))
def p_springs():
    """hot spring at the lake edge: bubbling vent pool rimmed with white trona, steam (steam added in 2D)"""
    golden(10, 235, .3, 3)
    ground(900, lake_mat(.03, (.5, .6)))
    bpy.ops.mesh.primitive_circle_add(radius=8, vertices=64, fill_type='NGON', location=(0, 14, .03)); rim = bpy.context.object; rim.scale = (1.3, 1, 1); rim.data.materials.append(crust_mat())
    bpy.ops.mesh.primitive_circle_add(radius=4.5, vertices=64, fill_type='NGON', location=(0, 14, .05)); pool = bpy.context.object; pool.scale = (1.3, 1, 1)
    pool.data.materials.append(M('pool', (.35, .2, .08), .03))
    crust_islands(40, -30, 30, 0, 60, .5, 3, 5); escarpment(800); lengai((-200, 2600, 0), 1300, 1200)
    cam((-2, -3, 2.2), (0, 14, .4), 30)
    proj('vent', (0, 14, .1))
def p_wade(cu=False):
    golden(9, 220, .3, 3.2)
    ground(40000, lake_mat(.05, (.53, .62)))
    crust_islands(50, -40, 40, 3, 120, .4, 4, 6); escarpment(1500); lengai((500, 3600, 0), 1800, 1600)
    root, parts = kit.character('kai', loc=(0, 0, -.13), height=1.0); root.rotation_euler = (0, 0, R(-15))
    kit.set_expr(parts, 1, 'scared'); sc.frame_set(1)
    parts['arm_l'].rotation_euler = (R(-20), R(-75), 0); parts['arm_r'].rotation_euler = (R(-20), R(75), 0)
    # ripple ring where the legs enter the water
    for k, rr in enumerate((.12, .22, .34)):
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=.006, location=(0, 0, .002)); t = bpy.context.object; t.scale = (1, .8, .3); t.data.materials.append(M('rip', (.6, .12, .08), .05))
    r = random.Random(2)
    for k in range(18): flamingo((r.uniform(-30, 30), r.uniform(25, 70), 0), r.uniform(0, 6), 1.0, 'feed' if k % 2 else 'stand')
    area((-2, -3, 2), (0, 0, .6), 120, (1, .85, .7), 2)
    if cu: cam((.15, -1.15, .72), (0, 0, .67), 50, 2.0)
    else: cam((.4, -2.6, .55), (0, 0, .4), 32)
    proj('face', (0, -.15, .67)); proj('knee', (0, 0, -.13 + .12)); proj('eyes', (0, -.2, .72))
def p_wade_cu(): p_wade(True)
def p_stone_bird():
    """the hook/myth shot: a salt-crusted dead bird posed on a bare branch above the red lake, low gold sun behind"""
    golden(4, 205, .3, 3.0)
    ground(40000, lake_mat(.02, (.52, .62))); crust_islands(60, -20, 20, 2, 90, .3, 3, 7)
    escarpment(1200); lengai((-150, 3000, 0), 1700, 1500)
    dead_branch((0, 0, 0), [(0, 0, -.4), (.02, 0, .25), (.12, .02, .52), (.3, 0, .6)], .03)
    dead_branch((0, 0, 0), [(.02, 0, .25), (-.15, .02, .45), (-.3, .02, .5)], .016)
    chalk_bird((.16, .0, .565), R(-20), 1.0)
    area((-.6, -1.2, .9), (.15, 0, .6), 60, (1, .85, .7), 1.2); area((.8, .6, 1.0), (.15, 0, .6), 40, (1, .55, .3), 1.0)
    cam((-.15, -1.35, .62), (.1, 0, .58), 50, 2.0)
    proj('bird', (.16, 0, .62))
def p_shore():
    """dead birds washed up on the crusted shoreline, dried white"""
    golden(3, 300, .3, 3.0)
    ground(40000, lake_mat(.03, (.5, .6)))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -2, .01)); sh = bpy.context.object; sh.scale = (60, 6, 1); sh.data.materials.append(nmix('shorem', (.42, .33, .29), (.62, .54, .5), 2, .9, .95, .5, 60))
    escarpment(1200); lengai((300, 3200, 0), 1700, 1500); r = random.Random(3)
    for k, (x, y) in enumerate(((0, -.5), (.5, -.9), (-.7, -1.2), (1.3, -.3), (-1.6, -.7))):
        b = chalk_bird((x, y, .0), r.uniform(0, 6), 1.1); b.rotation_euler = (R(80), 0, r.uniform(0, 6))
    cam((.2, -1.45, .3), (0, -.6, .03), 50, 5.6); sc.view_settings.exposure = -.2
    proj('birds', (0, -.6, 0))
def p_crystals():
    """natron (sodium carbonate decahydrate) crystals: colorless-to-white, crusting at the water's edge"""
    golden(8, 230, .25, 3)
    ground(200, lake_mat(.4, (.55, .65))); r = random.Random(11)
    gl = M('xtal', (.92, .9, .88), .25); gl.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .6
    gl.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .2
    for k in range(160):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(r.uniform(-.5, .5), r.uniform(0, 1.2), r.uniform(0, .03)))
        o = bpy.context.object; s = r.uniform(.01, .05); o.scale = (s * r.uniform(.6, 1.4), s * r.uniform(.3, .8), s * r.uniform(.8, 2.2))
        o.rotation_euler = (r.uniform(-.5, .5), r.uniform(-.5, .5), r.random() * 6); o.data.materials.append(gl)
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = s * .08
    cam((0, -.35, .22), (0, .4, 0), 50, 2.0)
    proj('c', (0, .4, 0))
def p_mummy():
    """ancient Egyptian embalming: a linen-wrapped mummy on a bed of natron, lamp-lit tomb"""
    w = bpy.data.worlds.new('dark'); sc.world = w; nt, N, L = kit.nodes(w); o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (.01, .015, .02, 1); bg.inputs['Strength'].default_value = 1; L.new(bg.outputs[0], o.inputs[0])
    ground(60, nmix('floor', (.25, .18, .11), (.4, .3, .2), 3, .9, .95, .4, 40))
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, .25)); bed = bpy.context.object; bed.scale = (1.2, .45, .25); bed.data.materials.append(nmix('stone', (.35, .28, .2), (.5, .42, .32), 4, .8, .9, .4, 30))
    for k in range(300):
        r = rnd; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r.uniform(.01, .03), location=(r.uniform(-1.1, 1.1), r.uniform(-.4, .4), .5 + r.uniform(0, .04)))
        bpy.context.object.data.materials.append(bpy.data.materials.get('natr') or M('natr', (.92, .9, .86), .6))
    m = bpy.data.materials.new('linen'); nt, N, L = kit.nodes(m); oo = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 18; wv.inputs['Distortion'].default_value = 3; wv.bands_direction = 'X'
    L.new(tc.outputs['Object'], wv.inputs[0]); cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.38, .3, .2, 1); cr.color_ramp.elements[1].color = (.7, .6, .45, 1)
    L.new(wv.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .9
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal']); L.new(bs.outputs[0], oo.inputs[0])
    body = ball('mbody', (0, 0, .6), .2, m, (3.6, 1.2, .55)); ball('mhead', (.82, 0, .63), .12, m, (1.1, 1, .9))
    ball('mfeet', (-.75, 0, .6), .12, m, (1.2, .9, .8))
    for x, y in ((1.4, .8), (-1.4, -.9)):
        li = bpy.data.lights.new('torch', 'POINT'); li.energy = 160; li.color = (1, .55, .22); li.shadow_soft_size = .2
        ob = kit.link(bpy.data.objects.new('torch', li)); ob.location = (x, y, 1.3)
    cam((1.9, -1.5, 1.25), (0, 0, .55), 32, 2.8)
    proj('m', (0, 0, .6))
def p_lengai(cu=False):
    golden(9, 330, .3, 3.5)
    ground(60000, nmix('plain', (.32, .25, .19), (.5, .42, .34), .002, .9, .95, .3, .08))
    v, prof = lengai_near()
    # recent natrocarbonatite flows: black lava streaks down the upper slope (they weather white within ~1-2 days)
    for k, a in enumerate((-32, -10, 14, 36)):
        ang = R(a - 90); pts = []
        for t in (0, .2, .4, .6, .8, 1):
            d = 160 + t * 900; pts.append((math.cos(ang + .05 * math.sin(t * 6 + k)) * d, math.sin(ang + .05 * math.sin(t * 6 + k)) * d, prof(d) + 6))
        tube('flow', pts, 22, M('ncflow', (.03, .028, .025), .3), [.5, .9, 1, 1.1, 1, .7])
    if cu: cam((300, -3000, 1500), (0, -300, 1350), 55)
    else: cam((900, -9000, 250), (0, 0, 800), 36)
    proj('summit', (0, 0, 1880)); proj('flows', (0, -400, 1300))
def p_lengai_cu(): p_lengai(True)
def p_flamingos():
    golden(7, 235, .3, 3.2)
    ground(40000, lake_mat(.04, (.55, .64))); crust_islands(60, -60, 60, 2, 200, .4, 4, 8)
    escarpment(1500); lengai((-600, 3800, 0), 1900, 1700); r = random.Random(7)
    for k in range(70):
        x, y = r.uniform(-14, 14), r.uniform(3, 45)
        flamingo((x, y, 0), r.uniform(0, 6.28), r.uniform(.95, 1.05), 'feed' if r.random() < .55 else 'stand')
    cam((0, -1.0, .8), (0, 12, .7), 36, 4.0, 8)
    proj('flock', (0, 10, .6)); proj('near', (0, 4, .7))
def p_nests():
    """lesser flamingo nests: low truncated mud cones on the mudflat, ringed by caustic shallows that keep predators out"""
    golden(8, 240, .3, 3.2)
    ground(40000, lake_mat(.05, (.55, .65)))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 6, .02)); fl = bpy.context.object; fl.scale = (18, 6, 1); fl.data.materials.append(mud_mat())
    r = random.Random(5)
    for k in range(26):
        x, y = r.uniform(-8, 8), r.uniform(3.5, 8.5); cyl('nest', (x, y, .1), .3, .2, mud_mat(), r2=.22, verts=20)
        if k % 2: flamingo((x, y, .2), r.uniform(0, 6), 1, 'sit')
        else: ball('egg', (x + .03, y, .225), .045, M('egg', (.92, .9, .85), .5), (1, .8, .8))
    escarpment(1500); lengai((-400, 3500, 0), 1800, 1600)
    cam((0, -2.5, 1.3), (0, 6, .1), 38, 4, 7)
    proj('nest', (0, 6, .2))
def p_legs():
    """close-up: scaly flamingo legs standing in the caustic red shallows, one bird feeding head-down"""
    golden(8, 230, .3, 3)
    ground(40000, lake_mat(.6, (.6, .7))); crust_islands(30, -3, 3, .5, 10, .05, .4, 3)
    flamingo((0, 1.0, 0), R(80), 1.0, 'stand'); flamingo((.45, 1.6, 0), R(200), 1.0, 'feed'); flamingo((-.6, 2.4, 0), R(30), 1.0, 'feed')
    r = random.Random(4)
    for k in range(20): flamingo((r.uniform(-8, 8), r.uniform(5, 20), 0), r.uniform(0, 6), 1, 'feed' if k % 2 else 'stand')
    cam((.05, -.4, .08), (0, 1.0, .14), 85, 2.8, 1.4)
    proj('legs', (0, 1, .2))

P = {k[2:]: v for k, v in globals().items() if k.startswith('p_')}
P[name]()
if FX: json.dump(FX, open(f'{OUT}/fx_{name}.json', 'w'))
sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('plate', name, 'done')
