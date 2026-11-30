"""Story Short: Leo's tongue froze to the pole. One Cycles still per plate (animated in 2D by tongue_anim.py).
python3 tongue_plate.py <plate> [res_scale]  -> tongue/plates/<plate>.png
Bus-stop plates (December dawn, 18 F, steel bus-stop pole, shelter, LED temperature sign, houses):
  stop_wide, stop_empty, sign_cu, stuck_cu, lick, pole_macro, cu_leo, cu_leo_surprised, cu_kai, cu_kai_smirk, cu_mia, cu_mia_smirk,
  pour (Kai pours warm water where the tongue meets the pole), free_group (Leo free, hand on his mouth)
Other: spoons (metal vs wooden spoon on a frosty bench), lab (cold metal plate + force gauge + pig-tongue sample),
  film_set (1983 film set: pole in a clear plastic sleeve with a suction tube to a small vacuum motor, camera on a tripod)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/tongue/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 40)))
sc.cycles.adaptive_threshold = 0.03; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.transmission_bounces = 6

def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; o.visible_transmission = False; return o

def point(nm, loc, energy, color, radius=.05):
    li = bpy.data.lights.new(nm, 'POINT'); li.energy = energy; li.color = color; li.shadow_soft_size = radius
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc; return o

def flat_world(col, strength=1.0):
    w = bpy.data.worlds.new('w'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (*col, 1)
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])

def M(nm, col, rough=.5, metal=0.0, coat=0.0):
    return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)

def box(nm, loc, size, mat, bevel=.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = nm; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.rotation_euler = rot; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(mat)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return o

def cyl(nm, loc, r, depth, mat, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts); o = bpy.context.object; o.name = nm
    o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

def rod(nm, p0, p1, r, mat, verts=16):
    v = Vector(p1) - Vector(p0); mid = (Vector(p0) + Vector(p1)) / 2
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=v.length, location=mid, vertices=verts); o = bpy.context.object; o.name = nm
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

def tube(nm, pts, r, mat):
    cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for p, q in zip(sp.bezier_points, pts): p.co = q; p.handle_left_type = p.handle_right_type = 'AUTO'
    o = kit.link(bpy.data.objects.new(nm, cu)); cu.materials.append(mat); return o

def label3d(nm, txt, loc, size, mat, rot=(math.pi / 2, 0, 0), align='CENTER'):
    cu = bpy.data.curves.new(nm, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = .002
    o = kit.link(bpy.data.objects.new(nm, cu)); o.location = loc; o.rotation_euler = rot; cu.materials.append(mat); return o

def cam(loc, look, lens, fstop=None, focus=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop:
        c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c

def haze(density, loc, scale, col=(.8, .85, 1)):
    bpy.ops.mesh.primitive_cube_add(location=loc); v = bpy.context.object; v.scale = scale; v.name = 'haze'
    m = bpy.data.materials.new('haze'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); vs = N.new('ShaderNodeVolumeScatter')
    vs.inputs['Density'].default_value = density; vs.inputs['Anisotropy'].default_value = .55; vs.inputs['Color'].default_value = (*col, 1)
    L.new(vs.outputs[0], o.inputs['Volume']); v.data.materials.append(m); return v

def cast(spec):
    out = {}
    for who, d in spec.items():
        root, parts = kit.character(who, loc=d['loc'], height=d.get('h', 1.0))
        rx, ry, rz = d.get('rot', (0, 0, 0)); root.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(d.get('expr', 'neutral'))
        for arm, r in d.get('arms', {}).items(): parts[arm].rotation_euler = tuple(math.radians(a) for a in r)
        # winter scarf (knit torus around the neck)
        col = {'kai': (.08, .25, .45), 'leo': (.1, .45, .35), 'mia': (.85, .8, .7), 'nora': (.9, .9, .9)}[who]
        bpy.ops.mesh.primitive_torus_add(major_radius=.075, minor_radius=.035, location=(0, 0, .6)); sf = bpy.context.object; sf.parent = root
        sf.data.materials.append(kit._cloth(f'{who}_scarf', col, tuple(c * .6 for c in col), 40)); bpy.ops.object.shade_smooth()
        out[who] = (root, parts)
    return out

# ------------------------------------------------------------------ materials
def snow_mat(nm='snowfield'):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.86, .9, .97, 1); bs.inputs['Roughness'].default_value = .6
    bs.inputs['Subsurface Weight'].default_value = .35; bs.inputs['Subsurface Radius'].default_value = (.8, .9, 1)
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 10
    L.new(tc.outputs['Object'], nz.inputs[0]); nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 90; L.new(tc.outputs['Object'], nz2.inputs[0])
    mx = N.new('ShaderNodeMath'); mx.operation = 'ADD'; L.new(nz.outputs['Fac'], mx.inputs[0]); L.new(nz2.outputs['Fac'], mx.inputs[1])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(mx.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 900; L.new(tc.outputs['Object'], vo.inputs[0])
    gl = N.new('ShaderNodeMapRange'); gl.inputs['From Min'].default_value = .04; gl.inputs['From Max'].default_value = 0.0; L.new(vo.outputs['Distance'], gl.inputs[0])
    L.new(gl.outputs[0], bs.inputs['Specular IOR Level'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def frosty_steel(nm='polesteel', frost=.5, scale=1.0):
    """galvanized steel (metallic, spangle noise in the roughness) with patches of white hoarfrost"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.62, .64, .66, 1); bs.inputs['Metallic'].default_value = 1.0
    tc = N.new('ShaderNodeTexCoord')
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 60 * scale; L.new(tc.outputs['Object'], vo.inputs[0])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .22; rr.inputs['To Max'].default_value = .42; L.new(vo.outputs['Color'], rr.inputs[0]); L.new(rr.outputs[0], bs.inputs['Roughness'])
    fz = N.new('ShaderNodeTexNoise'); fz.inputs['Scale'].default_value = 14 * scale; fz.inputs['Detail'].default_value = 12; L.new(tc.outputs['Object'], fz.inputs[0])
    fm = N.new('ShaderNodeMapRange'); fm.inputs['From Min'].default_value = .62 - frost * .3; fm.inputs['From Max'].default_value = .7 - frost * .3; L.new(fz.outputs['Fac'], fm.inputs[0])
    fr = N.new('ShaderNodeBsdfPrincipled'); fr.inputs['Base Color'].default_value = (.9, .94, 1, 1); fr.inputs['Roughness'].default_value = .55
    fr.inputs['Subsurface Weight'].default_value = .2
    vo2 = N.new('ShaderNodeTexVoronoi'); vo2.inputs['Scale'].default_value = 400 * scale; L.new(tc.outputs['Object'], vo2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; L.new(vo2.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs[0], fr.inputs['Normal'])
    mix = N.new('ShaderNodeMixShader'); L.new(fm.outputs[0], mix.inputs[0]); L.new(bs.outputs[0], mix.inputs[1]); L.new(fr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], o.inputs[0]); return m

def tongue_mat():
    m = kit.mat_pbr('skin', 'tongue'); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.85, .32, .36, 1); b.inputs['Roughness'].default_value = .35; b.inputs['Subsurface Weight'].default_value = .5
    b.inputs['Coat Weight'].default_value = .5; return m

def pine(loc, h, seed=0):
    r = random.Random(seed)
    trunk = M('trunk', (.08, .05, .03), .9); cyl(f'tr{seed}', (loc[0], loc[1], loc[2] + h * .1), h * .03, h * .2, trunk, verts=10)
    m = bpy.data.materials.get('pinesnow')
    if m is None:
        m = bpy.data.materials.new('pinesnow'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial')
        g = N.new('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = (.015, .045, .035, 1); g.inputs['Roughness'].default_value = .85
        s = N.new('ShaderNodeBsdfPrincipled'); s.inputs['Base Color'].default_value = (.85, .9, .96, 1); s.inputs['Roughness'].default_value = .6
        ge = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Normal'], sep.inputs[0])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 12; tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], nz.inputs[0])
        ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; L.new(sep.outputs['Z'], ad.inputs[0]); L.new(nz.outputs['Fac'], ad.inputs[1])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .95; mr.inputs['From Max'].default_value = 1.15; L.new(ad.outputs[0], mr.inputs[0])
        mx = N.new('ShaderNodeMixShader'); L.new(mr.outputs[0], mx.inputs[0]); L.new(g.outputs[0], mx.inputs[1]); L.new(s.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    for k in range(5):
        z = loc[2] + h * (.18 + k * .16); rad = h * (.32 - k * .055)
        bpy.ops.mesh.primitive_cone_add(radius1=rad, radius2=0, depth=h * .3, location=(loc[0], loc[1], z + h * .1), vertices=14)
        c = bpy.context.object; c.rotation_euler = (r.uniform(-.04, .04), r.uniform(-.04, .04), r.uniform(0, 6)); c.data.materials.append(m)

# ------------------------------------------------------------------ the bus stop set (1 unit = 1 m; characters ~1 m tall, cartoon scale)
# The pole stands at the origin. Street runs along X behind it (+Y). Camera side is -Y.
POLE_R = .05
def stop_set(day=False, sign=True):
    kit.sky(6 if day else 1.2, 120, strength=.12 if day else .07, sun_lamp_energy=2.5 if day else 2.0, dust=2.0)
    sn = snow_mat()
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, -10, 0)); g = bpy.context.object; g.data.materials.append(sn)
    # sidewalk (cleared concrete with a dusting of snow) and the road (dark, wet asphalt with slush)
    conc = M('sidewalk', (.32, .33, .35), .85); box('sidewalk', (0, .2, .02), (40, 2.2, .05), conc, .005)
    box('curb', (0, 1.35, .06), (40, .15, .12), M('curb', (.45, .46, .48), .8), .01)
    asph = M('asphalt', (.025, .028, .032), .25); box('road', (0, 5.0, -.01), (60, 7.2, .02), asph, 0)
    for k in range(-8, 9): box(f'lane{k}', (k * 3.0, 5.0, .006), (1.5, .1, .004), M('lane', (.8, .7, .25), .5), 0)
    r = random.Random(3)
    for k in range(30):   # snow piles along the curb
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(-20 + k * 1.4 + r.uniform(-.3, .3), 1.15 + r.uniform(-.1, .1), -.05)); p = bpy.context.object
        p.scale = (r.uniform(.6, 1.0), r.uniform(.25, .4), r.uniform(.18, .32)); p.data.materials.append(sn); bpy.ops.object.shade_smooth()
    # THE POLE: steel bus-stop pole with frost, a sign plate on top (bus icon), street light head
    steel = frosty_steel('polesteel', .1, 3.5)
    cyl('pole', (0, 0, 1.6), POLE_R, 3.2, steel, verts=48)
    box('signplate', (0, 0, 2.75), (.5, .02, .36), M('signblue', (.03, .18, .55), .35, coat=.5), .01)
    box('busicon', (0, -.012, 2.78), (.26, .005, .14), M('signwhite', (.9, .92, .95), .4), .01)
    for x in (-.09, .09): cyl(f'wheel{x}', (x, -.016, 2.7), .025, .006, M('signblue2', (.03, .18, .55), .35), rot=(math.pi / 2, 0, 0))
    # street light on a taller post a few meters away (warm sodium)
    cyl('lpost', (-3.2, .9, 2.6), .07, 5.2, M('lpost', (.12, .13, .14), .5, .8))
    rod('larm', (-3.2, .9, 5.1), (-2.2, .9, 5.3), .04, M('lpost', (.12, .13, .14), .5, .8))
    box('lhead', (-2.0, .9, 5.25), (.55, .25, .1), M('lhead', (.1, .1, .1), .5, .5), .02)
    box('lglow', (-2.0, .9, 5.19), (.48, .2, .01), kit.mat_emit('sodium', (1, .62, .28), 25), 0)
    sp = bpy.data.lights.new('streetlamp', 'SPOT'); sp.energy = 900; sp.spot_size = math.radians(90); sp.color = (1, .66, .35); sp.shadow_soft_size = .3
    so = kit.link(bpy.data.objects.new('streetlamp', sp)); so.location = (-2.0, .9, 5.1); so.rotation_euler = (0, 0, 0)
    # bus shelter: steel frame, glass panels, bench, lit ad panel
    fr = M('shelterframe', (.15, .17, .2), .4, .8); gl = kit.mat_pbr('glass', 'shelterglass')
    for x in (1.2, 3.6):
        for y in (-.3, .9): cyl(f'sp{x}{y}', (x, y, 1.15), .03, 2.3, fr, verts=12)
    box('roof', (2.4, .3, 2.32), (2.6, 1.5, .06), fr, .01); box('roofsnow', (2.4, .3, 2.38), (2.55, 1.45, .08), sn, .03)
    box('back', (2.4, .92, 1.15), (2.35, .02, 2.1), gl, 0); box('side', (3.6, .3, 1.15), (.02, 1.15, 2.1), gl, 0)
    box('bench', (2.4, .7, .45), (2.0, .35, .05), M('benchwood', (.3, .17, .08), .6), .01)
    box('adpanel', (3.58, .3, 1.2), (.03, .9, 1.4), kit.mat_emit('ad', (.95, .9, .8), 2.5), 0)
    # LED time/temperature sign (like a bank sign) on a post
    if sign:
        cyl('signpost', (-1.6, .55, .9), .04, 1.8, M('spost', (.1, .1, .12), .5, .7))
        box('ledbox', (-1.6, .55, 2.05), (1.1, .14, .62), M('ledbox', (.02, .02, .025), .4), .02)
        led = kit.mat_emit('led', (1, .45, .08), 9)
        label3d('led1', '7:00 AM', (-1.6, .475, 2.2), .2, led); label3d('led2', '18°F', (-1.6, .475, 1.93), .26, led)
    # houses across the street with warm windows, pines, distant haze
    house = [M('h1', (.25, .12, .1), .8), M('h2', (.18, .22, .28), .8), M('h3', (.55, .5, .42), .8)]
    win = kit.mat_emit('window', (1, .7, .38), 6)
    for k in range(7):
        x = -12 + k * 4.2; hh = 3.2 + (k % 3) * .6
        box(f'house{k}', (x, 13, hh / 2), (3.4, 3.0, hh), house[k % 3], .02)
        bpy.ops.mesh.primitive_cone_add(radius1=2.6, depth=1.4, location=(x, 13, hh + .7), vertices=4); rf = bpy.context.object; rf.rotation_euler = (0, 0, math.pi / 4)
        rf.scale = (1, .85, 1); rf.data.materials.append(sn)
        for j in range(2):
            if (k + j) % 3: box(f'win{k}{j}', (x - .7 + j * 1.4, 11.49, hh * .55), (.6, .02, .7), win, 0)
    for k in range(18): pine((-16 + k * 2.1 + random.Random(k).uniform(-.5, .5), 17 + (k % 3), 0), random.Random(k + 40).uniform(4, 7), k)
    haze(.02, (0, 8, 3), (30, 14, 4), (.85, .78, .8))

def stuck_leo(expr='scared', h=1.0):
    """Leo with his tongue frozen to the pole. Characters face -Y, so Leo stands on the -Y side turned 180 deg to face the pole.
    The face texture's mouth sits ~47 deg below the head's equator: z = .8 - .15 = .65, .15 in front of the head center."""
    d = .33 * h
    c = cast({'leo': dict(loc=(0, -d, -.02), expr=expr, rot=(0, 0, 180), h=h, arms={'arm_l': (-40, 0, -25), 'arm_r': (-40, 0, 25)})})
    my = -d + .15 * h; mz = .65 * h - .02
    L = (-POLE_R) - my
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, my + L / 2, mz), segments=32, ring_count=16); t = bpy.context.object
    t.scale = (.04 * h, L / 2 + .01, .016 * h); t.data.materials.append(tongue_mat()); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, -POLE_R - .004, mz), segments=24, ring_count=12); ic = bpy.context.object
    ic.scale = (.048 * h, .01, .026 * h); ic.data.materials.append(kit.mat_pbr('ice', 'tongue_ice'))
    return c

def stop_plate():
    if name in ('stop_wide', 'stop_empty'):
        stop_set(day=(name == 'stop_empty'))
        if name == 'stop_wide':
            cast({'leo': dict(loc=(.3, -.45, .05), expr='smirk', rot=(0, 0, -25)),
                  'kai': dict(loc=(1.1, -.55, .05), expr='bored', rot=(0, 0, 10)),
                  'mia': dict(loc=(1.85, -.2, .05), expr='neutral', rot=(0, 0, 20))})
            area('key', (-1.5, -3, 2.5), (.8, -.3, .7), 120, (1, .72, .5), 2.5); area('rim', (2, 2.5, 2.2), (.8, -.3, .8), 80, (.45, .6, 1), 2)
            cam((-.15, -3.3, .72), (.85, 0, .95), 30, 5.6, 3.3)
        else:
            area('key', (-1.5, -3, 2.5), (0, 0, .9), 80, (1, .9, .8), 2.5)
            cam((-.8, -4.0, 1.0), (.6, .3, 1.4), 28, 8)
    elif name == 'sign_cu':
        stop_set()
        cam((-1.25, -.65, 1.95), (-1.6, .5, 2.05), 32, 2.8)
    elif name in ('stuck_cu', 'pole_macro', 'pour'):
        stop_set()
        expr = {'stuck_cu': 'scared', 'pole_macro': 'scared', 'pour': 'worried'}[name]
        stuck_leo(expr)
        if name == 'stuck_cu':
            cast({'kai': dict(loc=(.9, -1.0, .05), expr='scared', rot=(0, 0, 230), arms={'arm_r': (-70, 0, 20)}),
                  'mia': dict(loc=(1.5, -.6, .05), expr='scared', rot=(0, 0, 250), arms={'arm_l': (-150, 0, -30), 'arm_r': (-150, 0, 30)})})
            area('key', (1.0, -1.2, 1.3), (0, -.2, .72), 45, (1, .72, .5), 1.0); area('rim', (-.8, .6, 1.2), (0, -.2, .75), 40, (.45, .65, 1), 1.0)
            cam((.92, -.08, .8), (0, -.13, .6), 32, 3.2, .9)
        elif name == 'pole_macro':
            area('key', (.4, -.5, 1.0), (0, -.05, .71), 25, (1, .75, .55), .6); area('rim', (-.4, .3, .9), (0, 0, .71), 25, (.45, .65, 1), .6)
            cam((.3, -.1, .7), (0, -.075, .63), 50, 4.0, .31)
        else:   # Kai pours warm water from a thermos cup onto the spot where the tongue meets the pole (profile view, like stuck_cu)
            cast({'kai': dict(loc=(-.47, -.22, .05), expr='worried', rot=(0, 0, 105), arms={'arm_r': (-100, 0, 20), 'arm_l': (-60, 0, -10)}),
                  'mia': dict(loc=(-.75, -.75, .05), expr='worried', rot=(0, 0, 135), arms={'arm_l': (-150, 0, -30), 'arm_r': (-150, 0, 30)})})
            cup = cyl('cup', (-.11, -.09, .74), .035, .07, M('cup', (.75, .1, .1), .35, .2), rot=(0, math.radians(60), 0), verts=24)
            area('key', (1.2, -1.0, 1.5), (0, -.2, .7), 60, (1, .72, .5), 1.2); area('rim', (-.8, .6, 1.2), (0, -.2, .75), 40, (.45, .65, 1), 1.0)
            cam((1.0, -.14, .8), (-.18, -.14, .64), 30, 3.2, 1.05)
    elif name == 'lick':
        stop_set()
        stuck_leo('surprised')
        cast({'kai': dict(loc=(-.75, -.75, .05), expr='surprised', rot=(0, 0, 126), arms={'arm_l': (-80, 0, -30)}),
              'mia': dict(loc=(-1.05, -.15, .05), expr='surprised', rot=(0, 0, 95), arms={'arm_l': (-150, 0, -30), 'arm_r': (-150, 0, 30)})})
        area('key', (1.5, -2.0, 2.0), (.3, -.3, .7), 80, (1, .72, .5), 2); area('rim', (-1.2, 1.2, 1.8), (0, -.2, .8), 60, (.45, .65, 1), 1.5)
        cam((1.65, -1.05, .82), (-.3, -.3, .68), 30, 4.0, 1.75)
    elif name.startswith('cu_'):
        stop_set()
        who = name.split('_')[1]; var = name.split('_')[2] if name.count('_') > 1 else ''
        ex = {('leo', ''): 'smirk', ('leo', 'surprised'): 'surprised', ('kai', ''): 'worried', ('kai', 'smirk'): 'smirk',
              ('mia', ''): 'scared', ('mia', 'smirk'): 'smirk'}[(who, var)]
        arms = {'mia': {'arm_r': (-100, 0, 25), 'arm_l': (-20, 0, -10)}, 'kai': {'arm_r': (-70, 0, 20)}, 'leo': {'arm_l': (-30, 0, -20)}}[who]
        if var == 'smirk': arms = {'arm_l': (-20, 0, -40), 'arm_r': (-20, 0, 40)}
        loc = {'leo': (.3, -.42, .05), 'kai': (1.0, -.5, .05), 'mia': (1.7, -.3, .05)}[who]
        cast({who: dict(loc=loc, expr=ex, rot=(0, 0, 12 if who != 'leo' else -12), arms=arms)})
        area('key', (loc[0] - 1.0, loc[1] - 1.4, 1.5), (loc[0], loc[1], .8), 60, (1, .72, .5), 1.2)
        area('rim', (loc[0] + .9, loc[1] + 1.3, 1.4), (loc[0], loc[1], .85), 55, (.45, .65, 1), 1.2)
        cam((loc[0] - .25, loc[1] - 1.3, .85), (loc[0], loc[1], .78), 50, 2.0)
    elif name == 'free_group':
        stop_set()
        cast({'leo': dict(loc=(.25, -.45, .05), expr='worried', rot=(0, 0, -8), arms={'arm_l': (-150, 0, -45), 'arm_r': (-20, 0, 20)}),
              'kai': dict(loc=(.95, -.55, .05), expr='happy', rot=(0, 0, -20), arms={'arm_r': (-40, 0, 20)}),
              'mia': dict(loc=(-.45, -.55, .05), expr='happy', rot=(0, 0, 20), arms={'arm_r': (-60, 0, 40)})})
        cyl('thermos', (1.12, -.62, .3), .045, .3, M('thermos', (.12, .25, .5), .3, .6), verts=24)
        area('key', (0, -3, 2.2), (.3, -.4, .75), 110, (1, .72, .5), 2.5); area('rim', (.5, 2.0, 2.0), (.3, -.4, .8), 70, (.45, .65, 1), 2)
        cam((.25, -3.4, .8), (.25, -.3, .72), 27, 4.0)

def spoons_plate():
    flat_world((.25, .3, .38), 1.0)
    sn = snow_mat()
    box('bench', (0, 0, -.02), (1.4, .8, .04), M('benchwood2', (.3, .17, .08), .7), .005)
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, .001)); dust = bpy.context.object; dust.data.materials.append(M('frostdust', (.8, .85, .92), .7))
    dust.scale = (.35, .3, 1)
    def spoon(nm, x, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, .09, .012), segments=48, ring_count=24); b = bpy.context.object
        b.scale = (.03, .045, .01); b.data.materials.append(mat); bpy.ops.object.shade_smooth()
        bh = box(f'{nm}h', (x, -.07, .012), (.016, .2, .007), mat, .003)
    spoon('metal', -.06, frosty_steel('spoonsteel', .05, 6)); spoon('wood', .06, kit.mat_pbr('wood', 'spoonwood'))
    area('key', (.3, -.4, .5), (0, 0, 0), 12, (1, .72, .5), .4); area('rim', (-.3, .4, .4), (0, 0, 0), 10, (.45, .65, 1), .4)
    cam((0, -.33, .26), (0, .01, 0), 45, 2.8)

def lab_plate():
    flat_world((.02, .03, .04), .3)
    box('bench', (0, 0, .45), (2.4, 1.0, .06), M('labtop', (.85, .87, .88), .35), .01)
    box('wall', (0, .7, 1.2), (4, .1, 2.4), M('labwall', (.04, .07, .08), .8), 0)
    al = frosty_steel('coldplate', .12, 3)
    box('coldplate', (-.1, 0, .52), (.5, .35, .06), al, .006)
    box('cooler', (-.1, 0, .485), (.56, .4, .02), M('cooler', (.15, .3, .55), .4), .004)
    # pig-tongue sample stuck to the plate, a clamp and a force gauge pulling on it
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(-.05, -.02, .575), segments=48, ring_count=24); t = bpy.context.object
    t.scale = (.14, .05, .025); t.data.materials.append(tongue_mat()); bpy.ops.object.shade_smooth()
    box('clamp', (.12, -.02, .585), (.06, .07, .05), M('clamp', (.5, .52, .55), .3, 1), .006)
    rod('cable', (.15, -.02, .59), (.45, -.02, .62), .006, M('wire', (.1, .1, .1), .5))
    box('gauge', (.55, -.02, .64), (.2, .1, .12), M('gauge', (.95, .75, .1), .4), .01)
    box('gscreen', (.55, -.075, .65), (.14, .005, .06), kit.mat_emit('gscr', (.4, 1, .7), 3), 0)
    box('thermo', (-.55, .1, .56), (.12, .2, .04), M('meter', (.1, .1, .12), .4), .01)
    area('key', (.6, -1.0, 1.4), (0, 0, .55), 30, (1, .82, .65), 1.0); area('rim', (-.8, .5, 1.2), (0, 0, .55), 40, (.45, .7, 1), 1.0)
    haze(.02, (0, 0, 1), (2, 2, 1), (.8, .9, 1))
    cam((.3, -1.3, 1.0), (.18, 0, .56), 36, 4.0)

def film_set_plate():
    """1983 film set: a real pole covered in a clear plastic sleeve; a pinkie-nail hole on the front; a hidden tube runs down into the snow to
    a small vacuum-like motor; a movie camera on a tripod and a studio light (simplified illustration)"""
    flat_world((.015, .02, .03), .8)
    sn = snow_mat()
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0)); g = bpy.context.object; g.data.materials.append(sn)
    cyl('pole', (0, 0, 1.5), POLE_R, 3.0, frosty_steel('polesteel', .2), verts=48)
    sl = bpy.data.materials.new('sleeve'); sl.use_nodes = True; b = sl.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.95, .97, 1, 1); b.inputs['Transmission Weight'].default_value = .95; b.inputs['IOR'].default_value = 1.49
    b.inputs['Roughness'].default_value = .2
    b.inputs['Base Color'].default_value = (.8, .9, 1, 1)
    cyl('sleeve', (0, 0, .95), POLE_R + .008, 1.5, sl, verts=48)
    cyl('hole', (0, -POLE_R - .01, .72), .009, .004, M('holedark', (.0, .0, .0), .5), rot=(math.pi / 2, 0, 0), verts=16)
    tubem = M('tube', (.12, .12, .13), .5)
    tube('suction', [(0, POLE_R + .01, .72), (.02, .1, .6), (.04, .12, .2), (.15, .25, .02), (.45, .35, .05)], .014, tubem)
    box('motor', (.6, .38, .1), (.24, .16, .18), M('motor', (.55, .1, .08), .45, .3), .015)
    cyl('motorfan', (.6, .295, .1), .05, .02, M('fan', (.2, .2, .22), .4, .8), rot=(math.pi / 2, 0, 0))
    # movie camera on a tripod, studio lamp
    for a in (0, 2.1, 4.2): rod(f'tri{a}', (-.65, -.55, 1.1), (-.65 + .35 * math.cos(a), -.55 + .35 * math.sin(a), 0), .015, M('tripod', (.05, .05, .05), .4))
    box('cambody', (-.65, -.55, 1.22), (.28, .4, .26), M('cambody', (.05, .05, .06), .35, .3), .02)
    cyl('lens', (-.6, -.3, 1.22), .07, .2, M('lens', (.02, .02, .02), .2, .5), rot=(math.radians(90), 0, math.radians(-15)))
    for k, y in enumerate((.0, .0)): cyl(f'reel{k}', (-.65, -.558 + k * .2, 1.48), .13, .04, M('reel', (.1, .1, .1), .3, .6), rot=(0, math.pi / 2, 0))
    rod('lstand', (1.3, -1.0, 0), (1.3, -1.0, 2.0), .02, M('stand', (.1, .1, .1), .4, .7))
    box('lamp', (1.3, -1.0, 2.05), (.4, .25, .35), M('lampbody', (.1, .1, .1), .4, .7), .02, rot=(0, 0, .6))
    sp = bpy.data.lights.new('studio', 'SPOT'); sp.energy = 600; sp.spot_size = math.radians(45); sp.color = (1, .85, .65); sp.shadow_soft_size = .3
    so = kit.link(bpy.data.objects.new('studio', sp)); so.location = (1.2, -.9, 2.0); so.rotation_euler = (Vector((0, 0, .8)) - so.location).to_track_quat('-Z', 'Y').to_euler()
    for k in range(10): pine((-4 + k * .9, 4 + (k % 2), 0), 2.5 + (k % 3) * .6, k)
    area('rim', (-1.5, 1.5, 1.8), (0, 0, .8), 80, (.45, .65, 1), 1.5); area('fill', (1.0, -1.2, 1.2), (.3, .2, .3), 70, (1, .8, .6), 1.5)
    haze(.02, (0, 1, 1.5), (5, 5, 1.6), (.8, .85, 1))
    cam((.35, -1.75, .95), (.15, .1, .5), 30, 5.6, 1.8)

if name in ('spoons',): spoons_plate()
elif name == 'lab': lab_plate()
elif name == 'film_set': film_set_plate()
else: stop_plate()
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
