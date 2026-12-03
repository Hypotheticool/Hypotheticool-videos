"""Pick-a-scenario: you're freezing. Whiskey, eat snow, keep running, or huddle up? One Cycles still per plate (cold_anim.py animates in 2D).
python3 cold_plate.py <plate> [res_scale]  -> cold/plates/<plate>.png
Set: a snowy pine clearing at blue hour (last pink light in the sky, deep snow, a big sheltering pine), Leo + Kai in winter scarves.
Plates: hook (extreme close-up of Leo's frosted, scared face), wide (both in the clearing, Leo hugging himself), whiskey (Leo drinking from a steel
  hip flask, happy), snow (Leo eating a handful of snow), run (Leo running through deep snow), run_cu (Leo close-up, worried, sweat drops),
  huddle (Leo + Kai sitting close on their packs under the big pine, out of the wind), huddle_cu, dog (a cartoon St. Bernard with a brandy keg
  on its collar, in the snow), kai_cu (Kai close-up, smirk)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.75
OUT = '/home/claude/b3d/cold/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 40)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 3; sc.cycles.transmission_bounces = 3

def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; o.visible_transmission = False; return o
def point(nm, loc, energy, color, radius=.05):
    li = bpy.data.lights.new(nm, 'POINT'); li.energy = energy; li.color = color; li.shadow_soft_size = radius
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc; return o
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
def ball(nm, loc, r, mat, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16); o = bpy.context.object; o.name = nm; o.scale = scale
    o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o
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

def pine(loc, h, seed=0):
    r = random.Random(seed)
    trunk = bpy.data.materials.get('trunk') or M('trunk', (.08, .05, .03), .9); cyl(f'tr{seed}', (loc[0], loc[1], loc[2] + h * .1), h * .03, h * .2, trunk, verts=10)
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

SCARF = {'kai': (.08, .25, .45), 'leo': (.1, .45, .35)}
def cast(spec):
    out = {}
    for who, d in spec.items():
        root, parts = kit.character(who, loc=d['loc'], height=d.get('h', 1.0))
        rx, ry, rz = d.get('rot', (0, 0, 0)); root.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(d.get('expr', 'neutral'))
        for arm, r in d.get('arms', {}).items(): parts[arm].rotation_euler = tuple(math.radians(a) for a in r)
        col = SCARF[who]
        bpy.ops.mesh.primitive_torus_add(major_radius=.075, minor_radius=.035, location=(0, 0, .6)); sf = bpy.context.object; sf.parent = root
        sf.data.materials.append(kit._cloth(f'{who}_scarf', col, tuple(c * .6 for c in col), 40)); bpy.ops.object.shade_smooth()
        # frost: white rime on the hair tips + rosy cold cheeks
        if d.get('frost'):
            fm = M('rime', (.9, .95, 1), .5)
            r = random.Random(3)
            for k in range(40):
                a = r.uniform(0, 2 * math.pi); z = r.uniform(.9, 1.0)
                ball(f'rime{k}', (.18 * math.cos(a), .15 * math.sin(a) + .02, z), r.uniform(.006, .014), fm, parent=root)
        if d.get('cheeks'):
            cm = M('cheek', (.9, .25, .25), .6)
            for s_ in (-1, 1): ball(f'cheek{s_}', (s_ * .11, -.175, .76), .035, cm, (1, .35, .7), parent=root)
        if d.get('sweat'):
            wm = bpy.data.materials.new('sweat'); nt, N, L = kit.nodes(wm); o = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeBsdfGlass')
            g.inputs['IOR'].default_value = 1.33; g.inputs['Roughness'].default_value = .02; L.new(g.outputs[0], o.inputs[0])
            for k, (x, z) in enumerate(((-.12, .9), (.1, .92), (.16, .8), (-.17, .78), (.02, .95))):
                ball(f'sweat{k}', (x, -.2 + abs(x) * .3, z), .02, wm, (1, .8, 1.5), parent=root)
        out[who] = (root, parts)
    return out

def flask(piv):
    """a brushed-steel hip flask in the hand"""
    st = M('flask', (.9, .9, .92), .35, 1.0)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, -.33)); f = bpy.context.object; f.scale = (.06, .022, .09); f.parent = piv; f.data.materials.append(st)
    b = f.modifiers.new('b', 'BEVEL'); b.width = .012; b.segments = 5; f.modifiers.new('s', 'SUBSURF').levels = 1; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(radius=.012, depth=.025, location=(0, 0, -.43)); cp = bpy.context.object; cp.parent = piv; cp.data.materials.append(M('cap', (.35, .36, .38), .3, 1))

def snowball(piv):
    ball('handsnow', (0, -.01, -.29), .06, snow_mat('handsnow'), (1, .9, .8), parent=piv)
    for k in range(6):
        r = random.Random(k); ball(f'crumb{k}', (r.uniform(-.06, .06), r.uniform(-.05, .02), -.3 + r.uniform(-.05, .05)), .012, bpy.data.materials['handsnow'], parent=piv)

def backpack(loc, col, rot=0):
    m = M(f'pack{col}', col, .75)
    o = box(f'pack{loc}', loc, (.36, .26, .34), m, .06, rot=(0, 0, rot)); o.modifiers.new('s', 'SUBSURF').levels = 2
    return o

def stbernard(loc=(0, 0, 0), rot=0.0):
    """a cartoon St. Bernard (white with red-brown patches, dark mask) with a small wooden keg on its collar"""
    root = kit.link(bpy.data.objects.new('dog', None)); root.location = loc; root.rotation_euler.z = rot
    fur = bpy.data.materials.new('dogfur'); nt, N, L = kit.nodes(fur); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .8; bs.inputs['Sheen Weight'].default_value = .8
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 3
    L.new(tc.outputs['Object'], nz.inputs[0]); cr = N.new('ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], cr.inputs[0])
    cr.color_ramp.elements[0].position = .5; cr.color_ramp.elements[0].color = (.36, .11, .03, 1); cr.color_ramp.elements[1].position = .53; cr.color_ramp.elements[1].color = (.88, .86, .82, 1)
    cr.color_ramp.interpolation = 'EASE'; L.new(cr.outputs[0], bs.inputs['Base Color'])
    fz = N.new('ShaderNodeTexNoise'); fz.inputs['Scale'].default_value = 300; L.new(tc.outputs['Object'], fz.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(fz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal']); L.new(bs.outputs[0], o.inputs[0])
    white = M('dogwhite', (.88, .86, .82), .8); red = M('dogred', (.36, .11, .03), .8); dark = M('dogmask', (.05, .025, .015), .7); ink = M('dogink', (.01, .01, .01), .3)
    ball('dbody', (0, 0, .55), .38, fur, (1.35, .75, .72), root)
    ball('dchest', (-.38, 0, .58), .26, white, (1, .95, 1.05), root)
    for k, (x, y) in enumerate(((-.36, -.17), (-.36, .17), (.34, -.17), (.34, .17))):
        cyl(f'dleg{k}', (x, y, .2), .085, .42, white if x < 0 else fur); bpy.context.object.parent = root
        ball(f'dpaw{k}', (x - .03, y, .03), .1, white, (1.3, 1, .6), root)
    ball('dhead', (-.62, 0, .9), .25, red, (1.05, 1, .95), root)
    ball('dblaze', (-.78, 0, .95), .12, white, (.9, .6, 1.2), root)
    ball('dmuzzle', (-.82, 0, .8), .15, white, (1.15, 1, .8), root)
    ball('dnose', (-.97, 0, .84), .045, ink, (1, 1.2, .8), root)
    for s_ in (-1, 1):
        ball(f'deye{s_}', (-.83, s_ * .1, .97), .03, ink, (1, 1, 1), root)
        ball(f'dmask{s_}', (-.79, s_ * .1, .97), .06, dark, (.6, 1, 1), root)
        e = ball(f'dear{s_}', (-.55, s_ * .24, .9), .13, red, (.55, .25, 1.0), root); e.rotation_euler = (s_ * .3, 0, 0)
    t = ball('dtail', (.62, 0, .55), .07, fur, (2.5, 1, 1), root); t.rotation_euler = (0, .9, 0)
    # collar + keg
    tor = bpy.ops.mesh.primitive_torus_add(major_radius=.17, minor_radius=.03, location=(-.62, 0, .7)); c = bpy.context.object; c.rotation_euler = (0, math.radians(70), 0)
    c.parent = root; c.data.materials.append(M('collar', (.6, .04, .03), .5))
    wood = M('keg', (.4, .2, .07), .6); band = M('kegband', (.55, .45, .25), .3, 1.0)
    cyl('keg', (-.72, 0, .5), .085, .2, wood, rot=(math.pi / 2, 0, 0)); bpy.context.object.parent = root
    bk = bpy.context.object; bk.scale = (1, 1, 1)
    for yy in (-.07, .07):
        cyl(f'kband{yy}', (-.72, yy, .5), .09, .02, band, rot=(math.pi / 2, 0, 0)); bpy.context.object.parent = root
    return root

# ------------------------------------------------------------------ the set (1 unit = 1 m; cast ~1 m tall, cartoon scale)
BIG = (3.2, 6.5)
def clearing(sun_el=.5, sun_rot=210, pines=60, bigpine=True):
    sun = kit.sky(sun_el, sun_rot, strength=.035, sun_lamp_energy=1.0, dust=2.5)
    sn = snow_mat()
    g = kit.terrain(size=90, height=.35, scale=3, kind='snow', seed=4); g.data.materials.clear(); g.data.materials.append(sn)
    r = random.Random(7)
    for k in range(30):
        x = r.uniform(-25, 25); y = r.uniform(2, 40)
        if abs(x) < 3 and y < 6: continue
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, y, -.4)); mnd = bpy.context.object
        mnd.scale = (r.uniform(1.5, 3.5), r.uniform(1.5, 3.5), r.uniform(.5, .9)); mnd.data.materials.append(sn); bpy.ops.object.shade_smooth()
    if bigpine: pine((BIG[0], BIG[1], 0), 9, 999)
    for k in range(pines):
        x = r.uniform(-24, 24); y = r.uniform(4, 45)
        if abs(x) < 2.5 and y < 9: continue
        if math.hypot(x - BIG[0], y - BIG[1]) < 4: continue
        pine((x, y, 0), r.uniform(4, 10), k)
    haze(.012, (0, 10, 4), (40, 40, 5), (.7, .75, 1))
    return sun

LEO_ARMS_HUG = {'arm_l': (-75, 0, 55), 'arm_r': (-75, 0, -55)}
def plate():
    if name == 'hook':
        clearing(pines=40)
        cast({'leo': dict(loc=(0, 0, 0), expr='scared', rot=(0, 0, -8), arms=LEO_ARMS_HUG, frost=True, cheeks=True)})
        area('key', (-.9, -.9, 1.1), (0, 0, .8), 70, (1, .62, .32), .8)       # warm side light (low sun / lantern)
        area('rim', (.7, .9, 1.3), (0, 0, .85), 90, (.4, .6, 1), .8)
        area('fill', (.3, -1.2, .6), (0, 0, .8), 8, (.5, .6, 1), 1.5)
        cam((.08, -.98, .8), (0, 0, .76), 45, 2.8)
    elif name == 'wide':
        clearing()
        cast({'leo': dict(loc=(-.35, 0, 0), expr='scared', rot=(0, 0, 12), arms=LEO_ARMS_HUG, cheeks=True),
              'kai': dict(loc=(.4, .25, 0), expr='worried', rot=(0, 0, -15), arms={'arm_l': (-20, 0, 0), 'arm_r': (-80, 0, -50)})})
        area('key', (-2, -2.5, 2.2), (0, 0, .6), 120, (1, .66, .4), 2.5); area('rim', (1.5, 3, 2), (0, 0, .7), 140, (.4, .6, 1), 2.5)
        cam((.25, -3.0, 1.0), (0, .6, .72), 32, 5.6, 3.1)
    elif name in ('whiskey', 'whiskey_cu'):
        clearing(pines=45)
        _, p = cast({'leo': dict(loc=(0, 0, 0), expr='happy', rot=(0, 0, -15), arms={'arm_r': (-112, 0, 0), 'arm_l': (-70, 0, 50)}, cheeks=True)})['leo']
        flask(p['arm_r'])
        area('key', (-1.2, -1.4, 1.4), (0, 0, .7), 90, (1, .62, .32), 1.2); area('rim', (1, 1.2, 1.4), (0, 0, .8), 110, (.4, .6, 1), 1.2)
        if name == 'whiskey': cam((.15, -1.9, .85), (0, 0, .62), 38, 4.0)
        else: cam((.75, -.8, .84), (0, -.05, .74), 50, 2.8)
    elif name == 'snow':
        clearing(pines=45)
        _, p = cast({'leo': dict(loc=(0, 0, 0), expr='happy', rot=(0, 0, 15), arms={'arm_l': (-115, 0, 0), 'arm_r': (-20, 0, 0)}, cheeks=True)})['leo']
        snowball(p['arm_l'])
        area('key', (-1.2, -1.4, 1.4), (0, 0, .7), 90, (1, .62, .32), 1.2); area('rim', (1, 1.2, 1.4), (0, 0, .8), 110, (.4, .6, 1), 1.2)
        cam((-.1, -1.35, .82), (0, 0, .7), 42, 3.2)
    elif name == 'run':
        clearing()
        cast({'leo': dict(loc=(0, 0, .05), expr='worried', rot=(-12, 0, 70), arms={'arm_l': (-60, 0, 0), 'arm_r': (55, 0, 0)}, cheeks=True)})
        lp = bpy.data.objects['leo_leg_l']; lp.rotation_euler = (math.radians(-45), 0, 0); bpy.data.objects['leo_leg_r'].rotation_euler = (math.radians(40), 0, 0)
        sn = bpy.data.materials['snowfield']
        for k in range(7): ball(f'trail{k}', (.6 + k * .45, (k % 2) * .12 - .06, -.02), .1, sn, (1.4, 1, .4))
        area('key', (-1.5, -2, 1.8), (0, 0, .6), 120, (1, .62, .32), 2); area('rim', (1.5, 2, 1.6), (0, 0, .7), 140, (.4, .6, 1), 2)
        cam((-.35, -1.9, .6), (.1, 0, .55), 36, 4.0)
    elif name == 'run_cu':
        clearing(pines=45)
        cast({'leo': dict(loc=(0, 0, 0), expr='worried', rot=(0, 0, 10), arms={'arm_l': (-40, 0, 0), 'arm_r': (30, 0, 0)}, sweat=True, cheeks=True)})
        area('key', (-1, -1, 1.2), (0, 0, .8), 80, (1, .62, .32), 1); area('rim', (.8, 1, 1.3), (0, 0, .85), 110, (.4, .6, 1), 1)
        cam((.05, -1.0, .86), (0, 0, .8), 50, 2.8)
    elif name in ('huddle', 'huddle_cu'):
        clearing(sun_el=.8, bigpine=False)
        bx, by = 0.0, 2.0   # in the lee of a snow bank (windbreak) with pines behind
        ball('windbreak', (bx, by + .75, .05), 1, bpy.data.materials['snowfield'], (1.9, .45, .75))
        pine((bx - 1.4, by + 2.4, 0), 5.5, 501); pine((bx + 1.7, by + 2.9, 0), 6.5, 502)
        backpack((bx - .2, by, .17), (.55, .2, .08)); backpack((bx + .25, by + .05, .17), (.12, .25, .45))
        SITL = {'leg_l': (-80, 0, 0), 'leg_r': (-80, 0, 0)}
        c = cast({'leo': dict(loc=(bx - .17, by, .12), expr='happy', rot=(0, 0, -12), arms={'arm_l': (-60, 0, 40), 'arm_r': (-20, -60, 0)}, cheeks=True),
                  'kai': dict(loc=(bx + .2, by + .05, .12), expr='smirk', rot=(0, 0, 12), arms={'arm_l': (-20, 60, 0), 'arm_r': (-60, 0, -40)})})
        for who in c:
            for lg, rr in SITL.items(): c[who][1][lg].rotation_euler = tuple(math.radians(a) for a in rr)
        # a blanket over their shoulders
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(bx + .02, by + .1, .52)); bl = bpy.context.object; bl.scale = (.44, .22, .12)
        bl.data.materials.append(kit._cloth('blanket', (.55, .1, .08), (.75, .55, .2), 14)); bpy.ops.object.shade_smooth()
        point('lantern', (bx + .55, by - .35, .15), 22, (1, .55, .22), .04)
        cyl('lanternbody', (bx + .55, by - .35, .1), .05, .16, M('lanternm', (.05, .05, .05), .4, .8)); cyl('lanternglow', (bx + .55, by - .35, .12), .035, .1, kit.mat_emit('lg', (1, .6, .25), 12))
        area('key', (bx - 1.2, by - 1.6, 1.4), (bx, by, .6), 80, (1, .62, .32), 1.5); area('rim', (bx + 1, by + 1.5, 1.6), (bx, by, .7), 90, (.4, .6, 1), 1.5)
        if name == 'huddle': cam((bx + .3, by - 3.0, 1.0), (bx, by, .65), 32, 4.0)
        else: cam((bx + .05, by - 1.45, .8), (bx, by, .72), 50, 2.8)
    elif name == 'dog':
        clearing(sun_el=4, sun_rot=200)
        stbernard((0, 0, 0), math.radians(68))
        area('key', (-2, -2, 2), (0, 0, .7), 160, (1, .68, .42), 2); area('rim', (1.5, 2, 2), (0, 0, .8), 160, (.4, .6, 1), 2)
        cam((-1.0, -2.4, .9), (-.2, 0, .65), 35, 4.0)
    elif name == 'kai_cu':
        clearing(pines=45)
        cast({'kai': dict(loc=(0, 0, 0), expr='smirk', rot=(0, 0, 10), arms={'arm_l': (-20, 0, 0), 'arm_r': (-20, 0, 0)})})
        area('key', (-1, -1, 1.2), (0, 0, .8), 80, (1, .62, .32), 1); area('rim', (.8, 1, 1.3), (0, 0, .85), 110, (.4, .6, 1), 1)
        cam((.05, -1.05, .84), (0, 0, .78), 50, 2.8)

plate()
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
