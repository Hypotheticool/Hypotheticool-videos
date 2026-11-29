"""Mystery Short: "Eighteen umbrellas. Seventeen names." (original fiction). One Cycles still per plate, animated in 2D by umb_anim.py.
python3 umb_plate.py <plate> [res_scale]  -> umb/plates/<plate>.png
Sets: Larch House lobby (checker floor, green wainscot, glass front door with rain light, porter's desk with a green banker's lamp,
ledger, brass bell, wall clock at 10:00, brass umbrella stand), the 4th-floor corridor (cold green, strip lights, numbered doors,
wet footprints to flat 12), Kai's warm flat, and the building outside in the rain.
Plates: hook (18 umbrellas, low close-up), stand_wide (17), ext (building in rain), lobby_wide (porter locking the door),
porter_desk (over the porter's shoulder: ledger, bell, lamp), bell_cu, lobby_kai (Kai on the stairs, staring at the stand),
porter_back (the porter seen from Kai, never his face), corridor (footprints, flicker), door12 (low: prints stop at 12),
peep (corridor seen from flat 12's door: a black umbrella standing by itself), kai_door (Kai inside, scared, at the door),
dawn_stand (the stand at dawn, the black umbrella)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/umb/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 36)))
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
def cyl(nm, loc, r, depth, mat, rot=(0, 0, 0), verts=32, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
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
def text3d(s, loc, size, mat, rot=(math.pi / 2, 0, 0), extrude=.004):
    bpy.ops.object.text_add(location=loc, rotation=rot); t = bpy.context.object; t.data.body = s; t.data.size = size
    t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.extrude = extrude; t.data.materials.append(mat); return t
def cast(spec):
    out = {}
    for who, d in spec.items():
        root, parts = kit.character(who, loc=d['loc'], height=d.get('h', 1.0))
        rx, ry, rz = d.get('rot', (0, 0, 0)); root.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(d.get('expr', 'neutral'))
        for limb, r in {**d.get('arms', {}), **d.get('legs', {})}.items(): parts[limb].rotation_euler = tuple(math.radians(a) for a in r)
        out[who] = (root, parts)
    return out

# ------------------------------------------------------------------ materials
def checker_floor(nm='floor', a=(.75, .72, .64), b=(.03, .035, .035), scale=4.0, rough=.12):
    """old black-and-cream tiles, wet and glossy near the door"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); ck = N.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = scale
    ck.inputs['Color1'].default_value = (*a, 1); ck.inputs['Color2'].default_value = (*b, 1); L.new(tc.outputs['Object'], ck.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nz.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough; mr.inputs['To Max'].default_value = .5; L.new(nz.outputs['Fac'], mr.inputs[0])
    L.new(ck.outputs['Color'], bs.inputs['Base Color']); L.new(mr.outputs[0], bs.inputs['Roughness'])
    L.new(bs.outputs[0], o.inputs[0]); return m
def plaster(nm, col, scale=6.0):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = .75
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8; L.new(tc.outputs['Object'], nz.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = .35; mx.inputs[1].default_value = (*col, 1); L.new(nz.outputs['Color'], mx.inputs[2])
    L.new(mx.outputs[0], bs.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .15; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m
def wood(nm='wood', col=(.16, .07, .03)):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .35; bs.inputs['Coat Weight'].default_value = .3
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 14); L.new(tc.outputs['Object'], mp.inputs[0])
    wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 3; wv.inputs['Distortion'].default_value = 6; L.new(mp.outputs[0], wv.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*[c * .55 for c in col], 1); ramp.color_ramp.elements[1].color = (*col, 1)
    L.new(wv.outputs['Fac'], ramp.inputs[0]); L.new(ramp.outputs[0], bs.inputs['Base Color'])
    L.new(bs.outputs[0], o.inputs[0]); return m
def wet_mat(nm, col):
    """a wet umbrella canopy: dark fabric with a glossy water film"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = .55; bs.inputs['Coat Weight'].default_value = 1.0; bs.inputs['Coat Roughness'].default_value = .05
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexVoronoi'); nz.inputs['Scale'].default_value = 60; L.new(tc.outputs['Object'], nz.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; L.new(nz.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Coat Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

BRASS = None; INK = None
def umbrella(loc, col, tilt=(0, 0), yaw=0.0, h=.95, seed=0):
    """a closed, furled umbrella standing tip-down: wet 8-panel canopy wrapped round the shaft, tie strap, wooden J-handle"""
    r = random.Random(seed); root = kit.link(bpy.data.objects.new('umb', None)); root.location = loc
    root.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), yaw)
    shaft = M('shaft', (.05, .05, .05), .3, .8)
    rod('tip', (0, 0, 0), (0, 0, .08), .006, shaft, 8).parent = root
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=.012, radius2=.055, depth=h * .62, location=(0, 0, .08 + h * .31)); cn = bpy.context.object; cn.parent = root
    cn.data.materials.append(wet_mat('canopy', col)); bpy.ops.object.shade_smooth()
    tw = cn.modifiers.new('tw', 'SIMPLE_DEFORM'); tw.deform_method = 'TWIST'; tw.angle = math.radians(r.uniform(60, 120)); tw.deform_axis = 'Z'
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=.057, radius2=.03, depth=.06, location=(0, 0, .08 + h * .62 + .03)); top = bpy.context.object; top.parent = root
    top.data.materials.append(wet_mat('canopy2', col))
    cyl('strap', (0, 0, .08 + h * .45), .05, .025, M('strap', [c * .6 for c in col], .5)).parent = root
    rod('shaftup', (0, 0, .08 + h * .62), (0, 0, h * .88), .007, shaft, 8).parent = root
    # J handle: a vertical grip + a torus arc
    hw = wood('handle', (.22, .1, .04)) if r.random() < .6 else M('handle', (.02, .02, .02), .3)
    rod('grip', (0, 0, h * .88), (0, 0, h * 1.0), .016, hw, 12).parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=.045, minor_radius=.016, location=(.045, 0, h * 1.0), rotation=(math.pi / 2, 0, 0), major_segments=32, minor_segments=10)
    tr = bpy.context.object; tr.parent = root; tr.data.materials.append(hw); bpy.ops.object.shade_smooth()
    bm = __import__('bmesh'); me = tr.data; b = bm.new(); b.from_mesh(me)
    bm.ops.delete(b, geom=[v for v in b.verts if v.co.z < -0.001], context='VERTS'); b.to_mesh(me); b.free()   # keep the upper half: an arc
    return root

UMB_COLS = [(.02, .02, .025), (.35, .03, .03), (.03, .07, .2), (.05, .12, .05), (.25, .2, .03), (.12, .12, .13), (.3, .1, .2), (.02, .1, .12), (.4, .25, .1)]
def stand(loc, n, black_front=False, seed=4):
    """brass umbrella stand (an open cylinder with a rolled rim and a drip tray) holding n umbrellas leaning outward, plus puddles"""
    st = cyl('stand', (loc[0], loc[1], .3), .17, .6, BRASS, verts=48)
    sol = st.modifiers.new('s', 'SOLIDIFY'); sol.thickness = .008
    bpy.ops.mesh.primitive_torus_add(major_radius=.17, minor_radius=.012, location=(loc[0], loc[1], .6)); bpy.context.object.data.materials.append(BRASS)
    bpy.ops.mesh.primitive_torus_add(major_radius=.17, minor_radius=.012, location=(loc[0], loc[1], .05)); bpy.context.object.data.materials.append(BRASS)
    cyl('tray', (loc[0], loc[1], .006), .26, .012, BRASS, verts=48)
    r = random.Random(seed)
    for k in range(n):
        ring = 0 if k < 6 else 1; a = (k * 2.39996) + r.uniform(-.2, .2); d = .05 + .07 * ring + r.uniform(0, .03)
        x, y = loc[0] + d * math.cos(a), loc[1] + d * math.sin(a)
        col = UMB_COLS[k % len(UMB_COLS)]
        if black_front and k == n - 1: x, y, col = loc[0] + .02, loc[1] - .1, (.008, .008, .01)
        umbrella((x, y, .02), col, tilt=(-math.degrees(math.sin(a)) * .16 * (1 + d * 4), math.degrees(math.cos(a)) * .16 * (1 + d * 4)), yaw=r.uniform(0, 6), h=r.uniform(.85, 1.0), seed=k + seed)
    puddle((loc[0] + .12, loc[1] - .28), .35); puddle((loc[0] - .3, loc[1] - .1), .18)
def puddle(xy, rad):
    bpy.ops.mesh.primitive_circle_add(radius=rad, vertices=48, fill_type='NGON', location=(xy[0], xy[1], .003)); p = bpy.context.object; p.scale = (1, .6, 1)
    m = bpy.data.materials.new('puddle'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.01, .01, .012, 1); b.inputs['Roughness'].default_value = .02; b.inputs['Coat Weight'].default_value = 1
    p.data.materials.append(m)

# ------------------------------------------------------------------ the lobby (1 unit = 1 m; cast ~1 m tall cartoon scale; camera side = -Y, door at +X)
STAND = (1.0, .6); DESK = (-1.1, 1.1)
def clock(loc, scale=.32):
    cyl('clk', loc, scale, .05, wood('clkw', (.1, .05, .02)), rot=(math.pi / 2, 0, 0), verts=48)
    cyl('face', (loc[0], loc[1] - .027, loc[2]), scale * .86, .01, M('face', (.85, .8, .66), .5), rot=(math.pi / 2, 0, 0), verts=48)
    ink = M('ink', (.02, .02, .02), .4)
    for k in range(12):
        a = k / 12 * 2 * math.pi; box('tick', (loc[0] + math.sin(a) * scale * .72, loc[1] - .034, loc[2] + math.cos(a) * scale * .72), (.012, .004, .05 if k % 3 == 0 else .03), ink).rotation_euler.y = a
    # 10:00 -> hour hand at 300 deg, minute hand at 12
    for ang, ln, wd in ((math.radians(300), .42, .022), (0.0, .64, .014)):
        h = box('hand', (loc[0] + math.sin(ang) * scale * ln / 2, loc[1] - .04, loc[2] + math.cos(ang) * scale * ln / 2), (wd, .004, scale * ln), ink); h.rotation_euler.y = ang

def lobby(rain_door=True, n_umb=17, black_front=False, dawn=False, porter_at='desk', kai=None):
    global BRASS, INK
    BRASS = M('brass', (.78, .55, .22), .3, 1.0); INK = M('ink', (.02, .02, .02), .4)
    flat_world((.004, .008, .015), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 2, 0)); bpy.context.object.data.materials.append(checker_floor())
    green = plaster('greenwall', (.06, .16, .12)); cream = plaster('cream', (.55, .5, .38))
    box('backwall_lo', (0, 3.0, .55), (8, .1, 1.1), green); box('backwall_hi', (0, 3.0, 2.3), (8, .1, 2.4), cream)
    box('rail', (0, 2.94, 1.11), (8, .05, .05), wood('rail'))
    box('sidewall_lo', (-2.6, 1, .55), (.1, 6, 1.1), green); box('sidewall_hi', (-2.6, 1, 2.3), (.1, 6, 2.4), cream)
    # front door on the right wall (+X): wood frame with 6 glass panes, rain-blue light behind
    box('rwall_lo', (2.6, 1, .55), (.1, 6, 1.1), green); box('rwall_hi', (2.6, 1, 2.3), (.1, 6, 2.4), cream)
    dw = wood('door', (.12, .05, .02)); dz = 1.1
    for zz in (.05, 1.0, 2.15):
        box('drail', (2.53, 1.7, zz), (.08, 1.1, .1), dw)
    for yy in (1.15, 1.7, 2.25): box('dstile', (2.53, yy, 1.1), (.08, .08, 2.2), dw)
    glass = bpy.data.materials.new('pane'); glass.use_nodes = True; gb = glass.node_tree.nodes['Principled BSDF']
    gb.inputs['Base Color'].default_value = (.5, .65, .9, 1); gb.inputs['Roughness'].default_value = .25; gb.inputs['Emission Color'].default_value = (.25, .4, .8, 1)
    gb.inputs['Emission Strength'].default_value = (2.5 if not dawn else 5)
    for yy in (1.42, 1.98):
        box('pane', (2.55, yy, 1.58), (.02, .46, 1.05), glass)
    box('lowpanel', (2.55, 1.7, .5), (.03, 1.0, .85), dw)
    area('doorlight', (3.6, 1.7, 1.6), (0, 1.2, .5), 140 if not dawn else 300, (.35, .55, 1) if not dawn else (.7, .8, 1), 1.2)
    # mat + puddles by the door, desk, lamp, ledger, bell, stairs at the back-left, clock
    box('mat', (2.0, 1.7, .006), (.9, 1.3, .012), M('mat', (.18, .04, .03), .9))
    D = DESK; box('desk', (D[0], D[1], .45), (1.3, .65, .9), wood('desk', (.14, .06, .025)), .02)
    box('desktop', (D[0], D[1], .91), (1.38, .72, .04), wood('top', (.2, .09, .035)), .01)
    # banker's lamp: brass stem + green glass shade, warm point light
    cyl('lbase', (D[0] - .45, D[1] + .1, .945), .07, .03, BRASS); rod('lstem', (D[0] - .45, D[1] + .1, .95), (D[0] - .45, D[1] + .1, 1.22), .008, BRASS)
    sh = M('shade', (.02, .25, .1), .15, coat=1); bpy.ops.mesh.primitive_cylinder_add(radius=.1, depth=.12, location=(D[0] - .45, D[1] + .02, 1.24), rotation=(math.radians(70), 0, 0), vertices=32)
    shd = bpy.context.object; shd.scale = (1.6, 1, 1); shd.data.materials.append(sh)
    point('lamp', (D[0] - .45, D[1] - .02, 1.17), 45 if not dawn else 8, (1, .65, .3), .04)
    # ledger: open book, cream pages with ruled lines
    pg = bpy.data.materials.new('pages'); nt, N, L = kit.nodes(pg); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.bands_direction = 'Y'; wv.inputs['Scale'].default_value = 40; L.new(tc.outputs['Object'], wv.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .9; mr.inputs['To Min'].default_value = 0; mr.inputs['To Max'].default_value = 1; L.new(wv.outputs['Fac'], mr.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (.85, .78, .6, 1); mx.inputs[2].default_value = (.3, .35, .55, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .8; L.new(bs.outputs[0], o.inputs[0])
    for sx in (-1, 1):
        b = box('page', (D[0] + .05 + sx * .14, D[1] - .08, .945), (.27, .36, .02), pg); b.rotation_euler.y = sx * math.radians(-4)
    box('cover', (D[0] + .05, D[1] - .08, .932), (.58, .39, .012), M('cover', (.25, .04, .03), .5))
    # brass desk bell
    cyl('bellbase', (D[0] + .45, D[1] - .15, .94), .06, .02, wood('bb', (.08, .03, .01)))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(D[0] + .45, D[1] - .15, .955), segments=48, ring_count=24); bl = bpy.context.object
    bl.scale = (1, 1, .8); bl.data.materials.append(BRASS); bpy.ops.object.shade_smooth()
    rod('plunger', (D[0] + .45, D[1] - .15, .99), (D[0] + .45, D[1] - .15, 1.02), .006, BRASS)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.012, location=(D[0] + .45, D[1] - .15, 1.025)); bpy.context.object.data.materials.append(BRASS)
    # keys on hooks + pigeonholes on the back wall behind the desk
    box('pigeon', (-1.1, 2.9, 1.6), (1.2, .12, .7), wood('pig', (.1, .045, .02)))
    for k in range(18):
        x = -1.62 + (k % 6) * .21; z = 1.38 + (k // 6) * .22
        box('slot', (x, 2.83, z), (.17, .02, .17), M('slotdark', (.015, .01, .008), .8))
        text3d(str(k + 1), (x, 2.82, z + .06), .05, BRASS)
    clock((.35, 2.93, 2.05))
    # stairs at the back-right, going up toward +Y
    for k in range(8): box('stair', (1.75, 2.0 + k * .12, .09 + k * .18), (.6, .3, .18 + k * .0), wood('st2', (.12, .05, .02)))
    stand(STAND, n_umb, black_front, seed=4)
    # a wet umbrella trail of drips from the door to the stand
    for k in range(6): puddle((2.0 - k * .17, 1.4 - k * .14), .05 + .02 * (k % 2))
    if porter_at: porter(porter_at)
    haze(.03, (0, 1.4, 1.5), (3, 2, 1.5), (.9, .85, .75))
    area('fill', (0, -3, 2.2), (0, 1, .8), 14 if not dawn else 90, (.45, .55, .8) if not dawn else (.7, .75, .9), 4)
    point('ceil', (0, 1.0, 2.9), 8 if not dawn else 0, (1, .7, .4), .2)

def porter(where):
    """the porter: tall, long charcoal coat, flat cap, gloves. Never his face: always from behind or in shadow."""
    coat = M('coat', (.025, .028, .03), .7); root = kit.link(bpy.data.objects.new('porter', None))
    bpy.ops.mesh.primitive_cone_add(radius1=.34, radius2=.21, depth=1.25, location=(0, 0, .68), vertices=32); c = bpy.context.object; c.parent = root
    c.data.materials.append(coat); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.24, location=(0, 0, 1.3)); sh = bpy.context.object; sh.scale = (1.15, .8, .45); sh.parent = root; sh.data.materials.append(coat)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.15, location=(0, 0, 1.52)); hd = bpy.context.object; hd.parent = root; hd.data.materials.append(M('hair', (.03, .03, .03), .8))
    bpy.ops.mesh.primitive_cylinder_add(radius=.17, depth=.07, location=(0, -.02, 1.63)); cp = bpy.context.object; cp.scale = (1, 1.12, 1); cp.parent = root
    cp.rotation_euler.x = math.radians(-8); cp.data.materials.append(M('cap', (.05, .05, .055), .8))
    for sx in (-1, 1):
        a = rod('arm', (sx * .3, 0, 1.3), (sx * .36, -.08, .85), .06, coat); a.parent = root
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(sx * .37, -.1, .8)); g = bpy.context.object; g.parent = root; g.data.materials.append(M('glove', (.01, .01, .01), .5))
    if where == 'desk': root.location = (DESK[0], DESK[1] + .62, 0); root.rotation_euler.z = math.pi        # behind the desk, facing the camera side... in shadow
    elif where == 'desk_back': root.location = (DESK[0] + .05, DESK[1] - .62, 0)                           # in front of the desk, back to the camera
    elif where == 'door': root.location = (2.15, 1.7, 0); root.rotation_euler.z = math.radians(90)           # at the door, back to the room
    return root

# ------------------------------------------------------------------ the 4th-floor corridor (long along +Y)
def corridor(prints=True, flicker_dark=(), umbrella_at=None, dark=False):
    flat_world((.002, .004, .004), 1.0)
    fl = bpy.data.materials.new('runner'); fl.use_nodes = True; b = fl.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.12, .03, .025, 1); b.inputs['Roughness'].default_value = .9
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 8, 0)); f = bpy.context.object; f.scale = (2.2, 20, 1); f.data.materials.append(checker_floor('cfloor', (.4, .42, .36), (.05, .06, .05), 3, .2))
    box('runner', (0, 8, .004), (.9, 20, .008), fl)
    gw = plaster('cgreen', (.1, .24, .17), 4); ceil = plaster('ceil', (.4, .42, .38))
    box('lw', (-1.1, 8, 1.3), (.1, 20, 2.6), gw); box('rw', (1.1, 8, 1.3), (.1, 20, 2.6), gw); box('ceil', (0, 8, 2.6), (2.3, 20, .1), ceil)
    box('endw', (0, 17.5, 1.3), (2.3, .1, 2.6), gw)
    dw = wood('cdoor', (.1, .045, .02)); brass = M('brass', (.78, .55, .22), .3, 1.0)
    nums = [(9, 10), (11, 12), (13, 14), (15, 16), (17, 18)]
    for k, (nl, nr) in enumerate(nums):
        y = 1.5 + k * 3.0
        for sx, n in ((-1, nl), (1, nr)):
            box(f'door{n}', (sx * 1.04, y, 1.0), (.06, .9, 2.0), dw, .01)
            box('frame', (sx * 1.05, y, 1.0), (.04, 1.02, 2.1), wood('fr', (.06, .03, .015)))
            text3d(str(n), (sx * 1.0, y, 1.55), .24, brass, rot=(math.pi / 2, 0, -sx * math.pi / 2))
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(sx * 1.0, y + .33, .95)); bpy.context.object.data.materials.append(brass)
            cyl('peep', (sx * 1.005, y, 1.35), .015, .02, brass, rot=(0, math.pi / 2, 0))
    # strip lights on the ceiling every 3 m (cold green-white); flicker_dark = indices that are off
    for k in range(6):
        y = 0.5 + k * 3.0; on = k not in flicker_dark and not dark
        box('tube', (0, y, 2.53), (.12, 1.2, .05), kit.mat_emit('tube', (.75, 1, .85), 9 if on else .05))
        if on: area(f'tl{k}', (0, y, 2.45), (0, y, 0), 60, (.7, 1, .82), .9)
    if prints:   # wet shoe prints from the stairs (far end) to door 12 (right, y = 4.5)
        pm = bpy.data.materials.new('print'); pm.use_nodes = True; pb = pm.node_tree.nodes['Principled BSDF']
        pb.inputs['Base Color'].default_value = (.02, .015, .012, 1); pb.inputs['Roughness'].default_value = .03; pb.inputs['Coat Weight'].default_value = 1
        y = 16.0; k = 0
        while y > 4.9:
            x = (.15 if k % 2 else -.15) + (.35 * max(0, 1 - (y - 4.9) / 3))
            bpy.ops.mesh.primitive_circle_add(radius=.08, vertices=24, fill_type='NGON', location=(x, y, .011)); p = bpy.context.object; p.scale = (.62, 1.5, 1); p.data.materials.append(pm)
            bpy.ops.mesh.primitive_circle_add(radius=.05, vertices=16, fill_type='NGON', location=(x, y + .2, .011)); bpy.context.object.data.materials.append(pm)
            y -= .5; k += 1
        for sx in (.62, .78): bpy.ops.mesh.primitive_circle_add(radius=.08, vertices=24, fill_type='NGON', location=(sx, 4.6 + (sx - .62), .011)); bpy.context.object.scale = (1.5, .62, 1); bpy.context.object.data.materials.append(pm)
        puddle((.72, 4.5), .18)
    if umbrella_at:
        global BRASS; BRASS = brass
        u = umbrella(umbrella_at, (.008, .008, .01), tilt=(0, 3), yaw=.4, h=1.0, seed=77)
        puddle((umbrella_at[0] + .05, umbrella_at[1] - .05), .22)
    haze(.04, (0, 8, 1.3), (1.1, 10, 1.3), (.75, 1, .85))

def flat_room():
    """Kai's flat: warm table lamp, wallpaper, the inside of the front door with its peephole"""
    flat_world((.003, .004, .01), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 1, 0)); bpy.context.object.data.materials.append(wood('boards', (.18, .09, .04)))
    wp = plaster('wallpaper', (.32, .2, .12), 14)
    box('bw', (0, 2.2, 1.3), (6, .1, 2.6), wp); box('lw', (-1.8, 1, 1.3), (.1, 6, 2.6), wp)
    dw = wood('fdoor', (.14, .06, .025)); box('door', (.4, 2.12, 1.0), (.9, .06, 2.0), dw, .01); box('frame', (.4, 2.15, 1.05), (1.02, .04, 2.1), wood('fr', (.07, .03, .015)))
    brass = M('brass', (.78, .55, .22), .3, 1.0)
    cyl('peep', (.4, 2.08, 1.35), .02, .02, brass, rot=(math.pi / 2, 0, 0)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(.75, 2.07, .95)); bpy.context.object.data.materials.append(brass)
    box('chain', (.72, 2.08, 1.25), (.12, .01, .01), brass)
    # gap under the door: cold green corridor light
    box('gap', (.4, 2.16, .008), (.86, .02, .016), kit.mat_emit('gap', (.6, 1, .75), 25))
    spot('under', (.4, 2.4, .02), (.4, 1.0, 0), 25, (.6, 1, .75), 70, .6)
    # side table + lamp, a coat hook with a coat, a bed edge
    box('table', (-1.2, 1.6, .35), (.5, .5, .7), wood('tb', (.12, .05, .02)))
    cyl('lampbase', (-1.2, 1.6, .75), .06, .1, brass); bpy.ops.mesh.primitive_cone_add(radius1=.22, radius2=.12, depth=.25, location=(-1.2, 1.6, 1.0), vertices=32)
    sh = bpy.context.object; m = M('lshade', (.9, .6, .3), .6); m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, .6, .25, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.0; sh.data.materials.append(m)
    point('lamp', (-1.2, 1.6, .95), 160, (1, .72, .5), .1)
    area('fill', (1.5, -2, 1.8), (0, 1.5, .8), 12, (.35, .45, .8), 3)

def ext():
    """Larch House from the street: four storeys of sash windows, warm lights, one dark window on floor 4 (flat 12); rain light, wet pavement"""
    flat_world((.01, .02, .04), 1.0)
    brick = bpy.data.materials.new('brick'); nt, N, L = kit.nodes(brick); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); bk = N.new('ShaderNodeTexBrick'); bk.inputs['Scale'].default_value = 3
    bk.inputs['Color1'].default_value = (.17, .06, .04, 1); bk.inputs['Color2'].default_value = (.12, .045, .03, 1); bk.inputs['Mortar'].default_value = (.08, .08, .075, 1)
    L.new(tc.outputs['Object'], bk.inputs[0]); L.new(bk.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .6
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; L.new(bk.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0])
    box('facade', (0, 3, 6.5), (12, .4, 13), brick)
    lit = kit.mat_emit('lit', (1, .62, .3), 6); dark = M('darkwin', (.01, .012, .02), .05)
    frame = M('sash', (.75, .72, .65), .5)
    for fl in range(4):
        for col in range(5):
            x = -4 + col * 2; z = 1.6 + fl * 2.8 + (1.4 if fl > 0 else 0)
            if fl == 0 and col == 2: continue
            isdark = (fl == 3 and col == 3)
            box('win', (x, 2.78, z), (1.0, .05, 1.6), dark if isdark or (fl, col) in ((1, 0), (2, 4)) else lit)
            box('sill', (x, 2.7, z - .85), (1.2, .15, .08), frame); box('mull', (x, 2.74, z), (.05, .03, 1.6), frame); box('trans', (x, 2.74, z + .1), (1.0, .03, .05), frame)
    # front door with a lit fanlight + steps; a sign
    box('door', (0, 2.78, 1.2), (1.2, .06, 2.4), M('fdoor', (.02, .05, .04), .3, coat=.6)); box('fan', (0, 2.77, 2.6), (1.2, .05, .4), kit.mat_emit('fan', (1, .7, .35), 8))
    for k in range(3): box('step', (0, 2.2 - k * .3, .1 + k * 0), (2.4 - k * .0, .35, .2 + k * 0), M('stone', (.3, .3, .3), .4)).location.z = .3 - k * .1
    text3d('LARCH HOUSE', (0, 2.76, 3.0), .32, M('gold', (.85, .65, .3), .3, 1.0))
    # wet street + kerb + a street lamp
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, -5, 0)); st = bpy.context.object
    wm = bpy.data.materials.new('wetstreet'); wm.use_nodes = True; wb = wm.node_tree.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value = (.02, .02, .022, 1); wb.inputs['Roughness'].default_value = .06; st.data.materials.append(wm)
    box('pave', (0, 1.2, .06), (14, 2.6, .12), M('pave', (.15, .15, .15), .2))
    rod('lamppost', (-3.2, .2, 0), (-3.2, .2, 4.2), .06, M('iron', (.02, .02, .02), .4, .6))
    bpy.ops.mesh.primitive_cone_add(radius1=.25, radius2=.1, depth=.4, location=(-3.2, .2, 4.3)); bpy.context.object.data.materials.append(kit.mat_emit('lampglass', (1, .75, .4), 15))
    point('street', (-3.2, .2, 4.1), 900, (1, .7, .38), .2)
    area('rainsky', (2, -6, 12), (0, 2, 4), 600, (.3, .45, .8), 8)
    haze(.012, (0, -1, 5), (14, 10, 6), (.6, .7, 1))

# ------------------------------------------------------------------ plates
def plate():
    if name == 'hook':        # low close-up of the stand: 18 wet umbrellas, the door's rain light behind, lamp glow
        lobby(n_umb=18, porter_at=None)
        area('key', (STAND[0] - 1.0, STAND[1] - 1.0, 1.4), (STAND[0], STAND[1], .75), 20, (1, .62, .32), .8)
        area('rimr', (STAND[0] + .9, STAND[1] + .7, 1.3), (STAND[0], STAND[1], .8), 70, (.35, .55, 1), .8)
        cam((STAND[0] - .3, STAND[1] - 1.35, .8), (STAND[0], STAND[1], .78), 36, 2.8, 1.4)
    elif name == 'stand_wide':
        lobby(n_umb=17, porter_at=None)
        area('key', (STAND[0] - 1.0, STAND[1] - 1.0, 1.4), (STAND[0], STAND[1], .75), 30, (1, .62, .32), .8)
        cam((STAND[0] - .9, STAND[1] - 2.1, 1.1), (STAND[0] - .1, STAND[1], .55), 30, 5.6)
    elif name == 'lobby_wide':
        lobby(n_umb=17, porter_at='door')
        cam((-1.6, -2.4, 1.55), (1.2, 1.5, .9), 22, 8)
    elif name == 'porter_desk':
        lobby(n_umb=17, porter_at='desk_back')
        cam((DESK[0] + .55, DESK[1] - 1.25, 2.05), (DESK[0] + .05, DESK[1] - .05, .93), 34, 4, 1.6)
    elif name == 'bell_cu':
        lobby(n_umb=17, porter_at='desk_back')
        cam((DESK[0] + .62, DESK[1] - .55, 1.08), (DESK[0] + .45, DESK[1] - .15, .97), 60, 2.0)
    elif name == 'lobby_kai':
        lobby(n_umb=18, porter_at='desk')
        cast({'kai': dict(loc=(1.55, 1.95, .54), expr='surprised', rot=(0, 0, 215), arms={'arm_l': (0, -25, 0), 'arm_r': (0, 25, 0)})})
        cam((2.3, -.9, 1.15), (1.45, 1.9, .95), 30, 5.6)
    elif name == 'porter_back':   # Kai's view from the stairs: the porter behind the desk, cap low, face in shadow
        lobby(n_umb=18, porter_at='desk')
        for o in bpy.data.objects:
            if o.name == 'lamp': o.data.energy = 25
        area('rimp', (DESK[0], DESK[1] + 1.6, 2.2), (DESK[0], DESK[1] + .6, 1.3), 60, (.4, .6, 1), 1)
        cam((DESK[0] + 1.3, DESK[1] - 1.3, 1.2), (DESK[0], DESK[1] + .6, 1.25), 40, 3.5)
    elif name == 'corridor':
        corridor(prints=True, flicker_dark=(2,))
        cam((0, 17.0, 1.35), (.2, 4.0, .45), 26, 8)
    elif name == 'door12':
        corridor(prints=True, flicker_dark=(2,))
        cam((-.2, 3.0, .3), (.85, 4.6, .95), 24, 3.5, 1.6)
    elif name == 'peep':
        corridor(prints=True, flicker_dark=(0, 2), umbrella_at=(.2, 4.5, .02))
        cam((.95, 4.5, 1.35), (-.6, 4.5, .75), 14)
    elif name == 'kai_door':
        flat_room()
        cast({'kai': dict(loc=(.35, 1.2, 0), expr='scared', rot=(0, 0, 160), arms={'arm_l': (-20, 0, -10), 'arm_r': (-60, 0, 10)})})
        area('key', (-.9, .4, 1.6), (.4, 1.6, .9), 30, (1, .65, .35), 1.2)
        cam((-.6, -.6, 1.0), (.35, 1.5, .8), 30, 4, 2.1)
    elif name == 'kai_scared':
        flat_room()
        cast({'kai': dict(loc=(.35, 1.2, 0), expr='scared', rot=(0, 0, 0), arms={'arm_l': (-30, 0, -20), 'arm_r': (-30, 0, 20)})})
        area('key', (-.6, .2, 1.4), (.35, 1.2, .8), 25, (1, .65, .35), 1.0)
        cam((.2, -.25, .85), (.35, 1.2, .76), 38, 2.2)
    elif name == 'dawn_stand':
        lobby(n_umb=18, black_front=True, dawn=True, porter_at=None)
        area('key', (STAND[0] - 1.0, STAND[1] - 1.2, 1.2), (STAND[0], STAND[1], .7), 30, (.75, .82, 1), .8)
        cam((STAND[0] - .3, STAND[1] - 1.7, 1.0), (STAND[0] + .02, STAND[1] - .1, .55), 40, 2.8)
    elif name == 'ext':
        ext()
        cam((1.5, -9, 1.4), (0, 3, 5.5), 24, 8)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
