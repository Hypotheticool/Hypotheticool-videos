"""Mystery Short: "Door one opened a day early" (original fiction). One Cycles still per plate, animated in 2D by adv_anim.py.
python3 adv_plate.py <plate> [res_scale]  -> adv/plates/<plate>.png
Sets: Holly Court lobby (checker floor, green wainscot, caretaker's desk + banker's lamp, a big wooden advent calendar with 24 paper doors
on the back wall), the corridor (doors 1-10, strip lights), Kai's flat 7 (window with snow, candle on the sill, an old radiator, front door
with peephole), the caretaker's cupboard of old calendars, and Holly Court outside in falling snow."""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/adv/plates'; os.makedirs(OUT, exist_ok=True)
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
def puddle(xy, rad):
    bpy.ops.mesh.primitive_circle_add(radius=rad, vertices=48, fill_type='NGON', location=(xy[0], xy[1], .003)); p = bpy.context.object; p.scale = (1, .6, 1)
    m = bpy.data.materials.new('puddle'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.01, .01, .012, 1); b.inputs['Roughness'].default_value = .02; b.inputs['Coat Weight'].default_value = 1
    p.data.materials.append(m)
def clock(loc, scale=.32):
    cyl('clk', loc, scale, .05, wood('clkw', (.1, .05, .02)), rot=(math.pi / 2, 0, 0), verts=48)
    cyl('face', (loc[0], loc[1] - .027, loc[2]), scale * .86, .01, M('face', (.85, .8, .66), .5), rot=(math.pi / 2, 0, 0), verts=48)
    ink = M('ink', (.02, .02, .02), .4)
    for k in range(12):
        a = k / 12 * 2 * math.pi; box('tick', (loc[0] + math.sin(a) * scale * .72, loc[1] - .034, loc[2] + math.cos(a) * scale * .72), (.012, .004, .05 if k % 3 == 0 else .03), ink).rotation_euler.y = a
    # 10:00 -> hour hand at 300 deg, minute hand at 12
    for ang, ln, wd in ((math.radians(300), .42, .022), (0.0, .64, .014)):
        h = box('hand', (loc[0] + math.sin(ang) * scale * ln / 2, loc[1] - .04, loc[2] + math.cos(ang) * scale * ln / 2), (wd, .004, scale * ln), ink); h.rotation_euler.y = ang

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

# ------------------------------------------------------------------ the advent calendar (24 paper doors, door 1 can open)
DESK = (-1.1, 1.1); CAL = (.45, 2.93, 1.72)      # calendar centre on the lobby back wall (front face of wall at y = 2.95)
# door positions: real advent calendars scramble the numbers. (col,row) for each day, row 0 = top
ORDER = [14, 3, 22, 9, 17, 6, 11, 1, 19, 24, 5, 15, 8, 20, 2, 12, 23, 10, 4, 18, 7, 13, 21, 16]   # grid slot k (row-major 6x4) shows day ORDER[k]
def door_slot(day):
    k = ORDER.index(day); return k % 6, k // 6
def calendar(c=CAL, scale=1.0, open1=0.0, open_all=0.0, faded=0.0, cream=(.85, .78, .6), seed=0, pencil='7', glow=1.0, frame_col=None):
    """wooden board, gold frame, holly-green paint, 'HOLLY COURT' header, 24 paper doors with gold numbers.
    open1 = door 1 opening angle 0..1; open_all = every door open (the dawn reveal); faded = old calendars (paler, browner)"""
    s = scale; cx, cy, cz = c
    def fade(col): return tuple(x * (1 - faded) + .25 * faded for x in col)
    board = M('board', fade((.03, .13, .07)), .55, coat=.2); gold = M('gold', fade((.8, .58, .22)), .3, 1.0 - .6 * faded)
    box('board', (cx, cy, cz), (1.36 * s, .04 * s, 1.04 * s), board, .006 * s)
    for dz in (-1, 1): box('frm', (cx, cy - .022 * s, cz + dz * .5 * s), (1.4 * s, .03 * s, .05 * s), frame_col or gold, .006 * s)
    for dx in (-1, 1): box('frm', (cx + dx * .68 * s, cy - .022 * s, cz), (.05 * s, .03 * s, 1.04 * s), frame_col or gold, .006 * s)
    text3d('HOLLY COURT', (cx, cy - .03 * s, cz + .4 * s), .075 * s, gold)
    paper_cols = [(.55, .06, .05), (.75, .68, .5), (.06, .2, .12), (.6, .45, .15)]
    num_mat = M('num', fade((.85, .65, .25)), .3, .8 - .5 * faded)
    card = bpy.data.materials.new('card'); card.use_nodes = True; cb = card.node_tree.nodes['Principled BSDF']
    cb.inputs['Base Color'].default_value = (*fade(cream), 1); cb.inputs['Roughness'].default_value = .8
    cb.inputs['Emission Color'].default_value = (1, .75, .45, 1); cb.inputs['Emission Strength'].default_value = .12 * glow
    pencil_m = M('pencil', (.06, .06, .07), .6)
    r = random.Random(seed)
    for day in range(1, 25):
        col, row = door_slot(day); dx = (-.475 + col * .19) * s; dz = (.24 - row * .19) * s
        x, z = cx + dx, cz + dz - .03 * s
        # the little recess card behind the door (with the pencil number on door 1, or on every door at dawn)
        box('recess', (x, cy - .021 * s, z), (.15 * s, .002 * s, .15 * s), card)
        if (day == 1 and (open1 > 0 or open_all > 0)) or open_all > 0:
            t = text3d(pencil, (x, cy - .024 * s, z - .005 * s), .1 * s, pencil_m, extrude=.0005 * s); t.data.body = pencil
            t.data.font = PENCIL_FONT if PENCIL_FONT else t.data.font
        ang = open1 if day == 1 else 0.0
        if open_all > 0: ang = open_all * r.uniform(.85, 1.0)
        hinge = kit.link(bpy.data.objects.new('hinge', None)); hinge.location = (x - .075 * s, cy - .027 * s, z)
        pc = paper_cols[(day * 7) % 4]
        d = box(f'door{day}', (0, 0, 0), (.15 * s, .006 * s, .15 * s), M('paper', fade(pc), .7), .002 * s)
        d.parent = hinge; d.location = (.075 * s, 0, 0)
        n = text3d(str(day), (.075 * s, -.0035 * s, 0), .085 * s, num_mat, extrude=.0008 * s); n.parent = hinge
        hinge.rotation_euler.z = -math.radians(115) * ang       # swings out toward the camera (-Y) on its left hinge
    if open1 > 0 and glow > 0:
        col, row = door_slot(1); x = cx + (-.475 + col * .19) * s; z = cz + (.24 - row * .19) * s - .03 * s
        point('doorglow', (x, cy - .07 * s, z), .7 * glow * s, (1, .7, .4), .02)
PENCIL_FONT = None
for fp in ('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
    if os.path.exists(fp): PENCIL_FONT = bpy.data.fonts.load(fp); break

def candle(loc, h=.16, r=.03, light=30):
    """a white pillar candle with a flame (emissive teardrop) and a warm point light"""
    cyl('wax', (loc[0], loc[1], loc[2] + h / 2), r, h, kit.mat_pbr('skin') if False else M('wax', (.9, .86, .78), .4), verts=32)
    rod('wick', (loc[0], loc[1], loc[2] + h), (loc[0], loc[1], loc[2] + h + .012), .002, M('wick', (.02, .02, .02), .9), 6)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.011, location=(loc[0], loc[1], loc[2] + h + .026), segments=24, ring_count=12)
    fl = bpy.context.object; fl.scale = (1, 1, 2.3); fl.data.materials.append(kit.mat_emit('flame', (1, .62, .22), 25)); bpy.ops.object.shade_smooth()
    cyl('dish', (loc[0], loc[1], loc[2] + .005), r * 1.8, .01, M('brassd', (.78, .55, .22), .3, 1.0), verts=32)
    point('candle', (loc[0], loc[1] - .02, loc[2] + h + .05), light, (1, .6, .28), .015)

def lobby(dawn=False, porter_at=None, open1=0.0, open_all=0.0, night=True):
    flat_world((.004, .008, .015), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 2, 0)); bpy.context.object.data.materials.append(checker_floor())
    green = plaster('greenwall', (.06, .16, .12)); cream = plaster('cream', (.55, .5, .38))
    box('backwall_lo', (0, 3.0, .55), (8, .1, 1.1), green); box('backwall_hi', (0, 3.0, 2.3), (8, .1, 2.4), cream)
    box('rail', (0, 2.94, 1.11), (8, .05, .05), wood('rail'))
    box('sidewall_lo', (-2.6, 1, .55), (.1, 6, 1.1), green); box('sidewall_hi', (-2.6, 1, 2.3), (.1, 6, 2.4), cream)
    box('rwall_lo', (2.6, 1, .55), (.1, 6, 1.1), green); box('rwall_hi', (2.6, 1, 2.3), (.1, 6, 2.4), cream)
    dw = wood('door', (.12, .05, .02))
    for zz in (.05, 1.0, 2.15): box('drail', (2.53, 1.7, zz), (.08, 1.1, .1), dw)
    for yy in (1.15, 1.7, 2.25): box('dstile', (2.53, yy, 1.1), (.08, .08, 2.2), dw)
    glass = bpy.data.materials.new('pane'); glass.use_nodes = True; gb = glass.node_tree.nodes['Principled BSDF']
    gb.inputs['Base Color'].default_value = (.5, .65, .9, 1); gb.inputs['Roughness'].default_value = .25; gb.inputs['Emission Color'].default_value = (.25, .4, .8, 1)
    gb.inputs['Emission Strength'].default_value = (2.0 if not dawn else 5)
    for yy in (1.42, 1.98): box('pane', (2.55, yy, 1.58), (.02, .46, 1.05), glass)
    box('lowpanel', (2.55, 1.7, .5), (.03, 1.0, .85), dw)
    area('doorlight', (3.6, 1.7, 1.6), (0, 1.2, .5), 110 if not dawn else 300, (.4, .55, 1) if not dawn else (.7, .8, 1), 1.2)
    box('mat', (2.0, 1.7, .006), (.9, 1.3, .012), M('mat', (.18, .04, .03), .9))
    D = DESK; box('desk', (D[0], D[1], .45), (1.3, .65, .9), wood('desk', (.14, .06, .025)), .02)
    box('desktop', (D[0], D[1], .91), (1.38, .72, .04), wood('top', (.2, .09, .035)), .01)
    brass = M('brass', (.78, .55, .22), .3, 1.0)
    cyl('lbase', (D[0] - .45, D[1] + .1, .945), .07, .03, brass); rod('lstem', (D[0] - .45, D[1] + .1, .95), (D[0] - .45, D[1] + .1, 1.22), .008, brass)
    sh = M('shade', (.02, .25, .1), .15, coat=1); bpy.ops.mesh.primitive_cylinder_add(radius=.1, depth=.12, location=(D[0] - .45, D[1] + .02, 1.24), rotation=(math.radians(70), 0, 0), vertices=32)
    shd = bpy.context.object; shd.scale = (1.6, 1, 1); shd.data.materials.append(sh)
    point('lamp', (D[0] - .45, D[1] - .02, 1.17), 45 if not dawn else 8, (1, .65, .3), .04)
    # keys on hooks behind the desk: 24 brass keys (one per flat)
    box('keyboard', (-1.1, 2.93, 1.62), (1.0, .04, .5), wood('kb', (.1, .045, .02)))
    for k in range(24):
        x = -1.52 + (k % 8) * .12; z = 1.78 - (k // 8) * .15
        rod('hook', (x, 2.91, z), (x, 2.88, z), .004, brass, 6)
        if k != 6: rod('key', (x, 2.885, z - .01), (x, 2.885, z - .08), .006, brass, 6); cyl('bow', (x, 2.885, z - .005), .013, .004, brass, rot=(math.pi / 2, 0, 0), verts=16)
    # stairs back-right, a garland of holly over the calendar
    for k in range(8): box('stair', (1.75, 2.0 + k * .12, .09 + k * .18), (.6, .3, .18), wood('st2', (.12, .05, .02)))
    calendar(open1=open1, open_all=open_all)
    leaf = M('holly', (.01, .08, .03), .35, coat=.5); berry = M('berry', (.5, .01, .01), .2, coat=.8)
    r = random.Random(2)
    for k in range(40):
        x = CAL[0] - .75 + k * 1.5 / 39; z = CAL[2] + .62 - .06 * math.sin(k / 39 * math.pi)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(x, 2.9, z + r.uniform(-.02, .02)), segments=12, ring_count=6)
        o = bpy.context.object; o.scale = (1.6, .5, .7); o.rotation_euler.y = r.uniform(-.8, .8); o.data.materials.append(leaf)
        if k % 3 == 0: bpy.ops.mesh.primitive_uv_sphere_add(radius=.013, location=(x + .02, 2.88, z - .02)); bpy.context.object.data.materials.append(berry)
    if porter_at: porter(porter_at)
    haze(.03, (0, 1.4, 1.5), (3, 2, 1.5), (.9, .85, .75))
    area('fill', (0, -3, 2.2), (0, 1, .8), 12 if not dawn else 90, (.45, .55, .8) if not dawn else (.7, .75, .9), 4)
    spot('calspot', (CAL[0] + .2, 1.2, 2.6), CAL, 40 if not dawn else 10, (1, .72, .45), 30, .6)

# ------------------------------------------------------------------ the corridor (long along +Y): flat 7 is the first door on the left
def corridor(flicker_dark=(), dark=False, porter_far=False, porter_at7=False, leo=None, box_at7=False):
    flat_world((.002, .004, .004), 1.0)
    fl = bpy.data.materials.new('runner'); fl.use_nodes = True; b = fl.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.12, .03, .025, 1); b.inputs['Roughness'].default_value = .9
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 8, 0)); f = bpy.context.object; f.scale = (2.2, 20, 1); f.data.materials.append(checker_floor('cfloor', (.4, .42, .36), (.05, .06, .05), 3, .2))
    box('runner', (0, 8, .004), (.9, 20, .008), fl)
    gw = plaster('cgreen', (.1, .24, .17), 4); ceil = plaster('ceil', (.4, .42, .38))
    box('lw', (-1.1, 8, 1.3), (.1, 20, 2.6), gw); box('rw', (1.1, 8, 1.3), (.1, 20, 2.6), gw); box('ceil', (0, 8, 2.6), (2.3, 20, .1), ceil)
    box('endw', (0, 17.5, 1.3), (2.3, .1, 2.6), gw)
    dw = wood('cdoor', (.1, .045, .02)); brass = M('brass', (.78, .55, .22), .3, 1.0)
    nums = [(7, 8), (5, 6), (9, 10), (3, 4), (1, 2)]
    for k, (nl, nr) in enumerate(nums):
        y = 1.5 + k * 3.0
        for sx, n in ((-1, nl), (1, nr)):
            box(f'door{n}', (sx * 1.04, y, 1.0), (.06, .9, 2.0), dw, .01)
            box('frame', (sx * 1.05, y, 1.0), (.04, 1.02, 2.1), wood('fr', (.06, .03, .015)))
            text3d(str(n), (sx * 1.0, y, 1.55), .24, brass, rot=(math.pi / 2, 0, -sx * math.pi / 2))
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(sx * 1.0, y + .33, .95)); bpy.context.object.data.materials.append(brass)
            cyl('peep', (sx * 1.005, y, 1.35), .015, .02, brass, rot=(0, math.pi / 2, 0))
            # a thin warm line of light under every door
            box('gap', (sx * 1.0, y, .01), (.02, .8, .012), kit.mat_emit('gap', (1, .6, .3), 4 if not dark else 2))
    for k in range(6):
        y = 0.5 + k * 3.0; on = k not in flicker_dark and not dark
        box('tube', (0, y, 2.53), (.12, 1.2, .05), kit.mat_emit('tube', (.75, 1, .85), 9 if on else .05))
        if on: area(f'tl{k}', (0, y, 2.45), (0, y, 0), 60, (.7, 1, .82), .9)
    if dark: area('ghost', (0, 3, 2.4), (0, 3, 0), 3, (.5, .7, 1), 2)
    if porter_far:
        p = porter('none'); p.location = (0.05, 15.2, 0)
    if porter_at7:
        p = porter('none'); p.location = (-.25, .45, 0); p.rotation_euler.z = math.radians(-25)
    if leo:
        cast({'leo': dict(loc=leo.get('loc', (-.45, 2.0, 0)), expr=leo.get('expr', 'happy'), rot=(0, 0, leo.get('rot', 200)), arms=leo.get('arms', {}))})
    if box_at7:
        b2 = box('carton', (-.5, 1.7, .22), (.45, .35, .44), M('cardboard', (.45, .3, .15), .85), .01)
        box('tape', (-.5, 1.7, .445), (.47, .06, .005), M('tape', (.6, .5, .3), .3))
    haze(.04, (0, 8, 1.3), (1.1, 10, 1.3), (.75, 1, .85))

# ------------------------------------------------------------------ flat 7: window with falling snow, a candle on the sill, radiator, front door
def flat_room(candle_on=True):
    flat_world((.003, .004, .01), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 1, 0)); bpy.context.object.data.materials.append(wood('boards', (.18, .09, .04)))
    wp = plaster('wallpaper', (.32, .2, .12), 14)
    box('bw', (0, 2.2, 1.3), (6, .1, 2.6), wp)
    # left wall with a sash window (night sky, snow seen through it)
    box('lw_lo', (-1.8, 1, .45), (.1, 6, .9), wp); box('lw_hi', (-1.8, 1, 2.3), (.1, 6, .6), wp)
    box('lw_a', (-1.8, -1.05, 1.3), (.1, 1.9, 1.1), wp); box('lw_b', (-1.8, 2.75, 1.3), (.1, 2.3, 1.1), wp)
    sky = kit.mat_emit('night', (.03, .05, .11), .5); box('outside', (-2.3, .95, 1.3), (.05, 2, 1.6), sky)
    sash = M('sash', (.75, .72, .65), .5)
    for zz in (.9, 1.3, 1.85): box('sr', (-1.78, .95, zz), (.08, 1.0, .05), sash)
    for yy in (.47, .95, 1.43): box('ss', (-1.78, yy, 1.37), (.08, .05, .95), sash)
    box('sill', (-1.7, .95, .89), (.25, 1.15, .05), sash)
    if candle_on: candle((-1.68, .95, .915), .17, .032, 6 if name == 'candle_cu' else 18)
    else: cyl('wax', (-1.68, .95, .915 + .085), .032, .17, M('wax', (.9, .86, .78), .4))
    # cast-iron radiator under the window: 10 columns
    iron = M('rad', (.42, .4, .36), .5, .2)
    for k in range(10): cyl('col', (-1.68, .62 + k * .07, .42), .028, .55, iron, verts=16)
    rod('radtop', (-1.68, .6, .7), (-1.68, 1.3, .7), .02, iron); rod('radbot', (-1.68, .6, .16), (-1.68, 1.3, .16), .02, iron)
    rod('pipe', (-1.68, 1.33, .16), (-1.68, 1.33, 0), .015, iron)
    dw = wood('fdoor', (.14, .06, .025)); box('door', (.4, 2.12, 1.0), (.9, .06, 2.0), dw, .01); box('frame', (.4, 2.15, 1.05), (1.02, .04, 2.1), wood('fr', (.07, .03, .015)))
    brass = M('brass', (.78, .55, .22), .3, 1.0)
    cyl('peep', (.4, 2.08, 1.35), .02, .02, brass, rot=(math.pi / 2, 0, 0)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(.75, 2.07, .95)); bpy.context.object.data.materials.append(brass)
    box('chain', (.72, 2.08, 1.25), (.12, .01, .01), brass)
    text3d('7', (.4, 2.085, 1.62), .14, brass, rot=(math.pi / 2, 0, math.pi))
    box('gap', (.4, 2.16, .008), (.86, .02, .016), kit.mat_emit('gap', (.6, 1, .75), 25))
    spot('under', (.4, 2.4, .02), (.4, 1.0, 0), 25, (.6, 1, .75), 70, .6)
    box('table', (1.3, 1.6, .35), (.5, .5, .7), wood('tb', (.12, .05, .02)))
    cyl('lampbase', (1.3, 1.6, .75), .06, .1, brass); bpy.ops.mesh.primitive_cone_add(radius1=.22, radius2=.12, depth=.25, location=(1.3, 1.6, 1.0), vertices=32)
    sh = bpy.context.object; m = M('lshade', (.9, .6, .3), .6); m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, .6, .25, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.0; sh.data.materials.append(m)
    point('lamp', (1.3, 1.6, .95), 70, (1, .72, .5), .1)
    area('moon', (-2.6, .95, 2.0), (0, .9, .5), 40, (.45, .6, 1), 1.0)
    area('fill', (1.5, -2, 1.8), (0, 1.5, .8), 10, (.35, .45, .8), 3)

# ------------------------------------------------------------------ the caretaker's cupboard: shelves of old calendars, one bare bulb, dawn
def cupboard():
    flat_world((.01, .012, .02), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1, 0)); bpy.context.object.data.materials.append(wood('cfl', (.1, .05, .025)))
    box('back', (0, 1.4, 1.2), (2.2, .05, 2.4), wood('cb', (.12, .06, .03)))
    for sx in (-1, 1): box('side', (sx * 1.08, 1.0, 1.2), (.05, .85, 2.4), wood('cs', (.1, .05, .025)))
    for k, z in enumerate((.35, 1.0, 1.65)):
        box('shelf', (0, 1.0, z), (2.1, .8, .04), wood('sh', (.14, .07, .03)))
        for j in range(7):    # old calendars standing on edge, spines out, years on the spines
            x = -.9 + j * .3; yr = 1976 + (k * 7 + j) * 2
            box('cal', (x, 1.0, z + .3), (.06, .55, .55), M('oldcal', (.25 + .15 * ((j + k) % 3) / 2, .12, .06), .7))
            text3d(str(yr), (x, .72, z + .3), .055, M('ink2', (.75, .62, .35), .4, .4), rot=(math.pi / 2, math.pi / 2, 0))
    # the one calendar on the stand at the front: faded, door 1 open with "7"
    calendar((0, .5, 1.25), scale=.55, open1=1.0, faded=.45, glow=.4, seed=5)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(0, .5, 2.3)); bpy.context.object.data.materials.append(kit.mat_emit('bulb', (1, .8, .5), 30))
    rod('flex', (0, .5, 2.35), (0, .5, 2.6), .004, M('flexm', (.02, .02, .02), .6), 6)
    point('bulb', (0, .45, 2.25), 60, (1, .75, .45), .05)
    area('dawn', (1.5, -2.5, 1.8), (0, 1, 1.2), 70, (.6, .72, 1), 2.5)
    haze(.05, (0, .6, 1.3), (1.1, 1.2, 1.3), (.9, .85, .8))

# ------------------------------------------------------------------ Holly Court from the street in falling snow
def ext(all_candles=False):
    flat_world((.01, .02, .04), 1.0)
    brick = bpy.data.materials.new('brick'); nt, N, L = kit.nodes(brick); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); bk = N.new('ShaderNodeTexBrick'); bk.inputs['Scale'].default_value = 3
    bk.inputs['Color1'].default_value = (.17, .06, .04, 1); bk.inputs['Color2'].default_value = (.12, .045, .03, 1); bk.inputs['Mortar'].default_value = (.08, .08, .075, 1)
    L.new(tc.outputs['Object'], bk.inputs[0]); L.new(bk.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .6
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; L.new(bk.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0])
    box('facade', (0, 3, 6.5), (12, .4, 13), brick)
    dark = M('darkwin', (.01, .012, .02), .05); frame = M('sash', (.75, .72, .65), .5); snow = M('snow', (.85, .88, .95), .6)
    glowm = kit.mat_emit('candlewin', (1, .55, .22), 5)
    for fl in range(4):
        for col in range(5):
            x = -4 + col * 2; z = 1.6 + fl * 2.8 + (1.4 if fl > 0 else 0)
            if fl == 0 and col == 2: continue
            is7 = (fl == 1 and col == 1)
            box('win', (x, 2.78, z), (1.0, .05, 1.6), glowm if (all_candles or is7) else dark)
            if all_candles or is7:
                candle((x, 2.62, z - .78), .3, .06, 25 if not all_candles else 12)
            box('sill', (x, 2.7, z - .85), (1.2, .15, .08), frame); box('sillsnow', (x, 2.68, z - .79), (1.2, .17, .05), snow, .02)
            box('mull', (x, 2.74, z), (.05, .03, 1.6), frame); box('trans', (x, 2.74, z + .1), (1.0, .03, .05), frame)
    box('door', (0, 2.78, 1.2), (1.2, .06, 2.4), M('fdoor', (.02, .05, .04), .3, coat=.6)); box('fan', (0, 2.77, 2.6), (1.2, .05, .4), kit.mat_emit('fan', (1, .7, .35), 6))
    # a holly wreath on the door
    bpy.ops.mesh.primitive_torus_add(major_radius=.28, minor_radius=.08, location=(0, 2.72, 1.6), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(M('wreath', (.02, .1, .04), .5))
    for k in range(3): box('step', (0, 2.2 - k * .3, .3 - k * .1), (2.4, .35, .2), M('stone', (.3, .3, .3), .4))
    text3d('HOLLY COURT', (0, 2.76, 3.0), .32, M('gold', (.85, .65, .3), .3, 1.0))
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, -5, 0)); bpy.context.object.data.materials.append(snow)
    box('pave', (0, 1.2, .06), (14, 2.6, .12), snow, .03)
    rod('lamppost', (-3.2, .2, 0), (-3.2, .2, 4.2), .06, M('iron', (.02, .02, .02), .4, .6))
    bpy.ops.mesh.primitive_cone_add(radius1=.25, radius2=.1, depth=.4, location=(-3.2, .2, 4.3)); bpy.context.object.data.materials.append(kit.mat_emit('lampglass', (1, .75, .4), 15))
    point('street', (-3.2, .2, 4.1), 700, (1, .7, .38), .2)
    area('sky', (2, -6, 12), (0, 2, 4), 350, (.35, .45, .8), 8)
    haze(.012, (0, -1, 5), (14, 10, 6), (.6, .7, 1))

# ------------------------------------------------------------------ plates
def plate():
    if name == 'hook':          # door 1 open, warm glow, pencil 7, low dramatic close-up
        lobby(open1=1.0)
        area('key', (CAL[0] - .9, CAL[1] - 1.1, 2.1), CAL, 14, (1, .62, .32), .8)
        c1, r1 = door_slot(1); x = CAL[0] + (-.475 + c1 * .19); z = CAL[2] + (.24 - r1 * .19) - .03
        cam((x + .32, CAL[1] - .75, z - .12), (x - .02, CAL[1], z), 40, 2.0)
    elif name == 'cal_closed':  # the whole calendar, every door shut
        lobby()
        cam((CAL[0] - .1, CAL[1] - 2.0, 1.5), (CAL[0], CAL[1], CAL[2] - .02), 27, 5.6)
    elif name == 'cal_open':    # same framing, door 1 open
        lobby(open1=1.0)
        cam((CAL[0] - .1, CAL[1] - 2.0, 1.5), (CAL[0], CAL[1], CAL[2] - .02), 27, 5.6)
    elif name == 'door1_cu':    # straight-on macro into door 1: "7" in pencil
        lobby(open1=1.0)
        c1, r1 = door_slot(1); x = CAL[0] + (-.475 + c1 * .19); z = CAL[2] + (.24 - r1 * .19) - .03
        cam((x + .05, CAL[1] - .42, z + .02), (x, CAL[1], z), 50, 2.8)
    elif name == 'lobby_wide':  # morning: the caretaker in front of the calendar, back to us
        lobby(porter_at='none')
        p = [o for o in bpy.data.objects if o.name == 'porter'][0]; p.location = (CAL[0] - .1, 2.25, 0)
        area('wkey', (-1.0, -1.5, 2.4), (.4, 2.4, 1.2), 60, (1, .7, .45), 2.5)
        cam((-1.5, -2.3, 1.55), (.5, 2.2, 1.15), 24, 8)
    elif name == 'lobby_kai':   # midnight: Kai on the stairs, staring at the open door
        lobby(open1=1.0)
        for o in bpy.data.objects:
            if o.name == 'lamp': o.data.energy = 15
        cast({'kai': dict(loc=(1.55, 2.0, .54), expr='surprised', rot=(0, 0, -35), arms={'arm_l': (0, -25, 0), 'arm_r': (0, 25, 0)})})
        area('kkey', (.6, .6, 1.6), (1.55, 2.0, 1.0), 18, (.7, .8, 1), .8)
        area('wkey', (-1.0, -1.5, 2.4), (.4, 2.4, 1.2), 25, (1, .7, .45), 2.5)
        cam((2.3, -1.0, 1.25), (1.2, 2.2, 1.15), 28, 5.6)
    elif name == 'hall_porter': # the caretaker at the far end of the hall, back turned
        corridor(flicker_dark=(3,), porter_far=True)
        cam((0, .2, 1.3), (0, 15, 1.0), 34, 8)
    elif name == 'hall_porter_cu':
        corridor(flicker_dark=(3,), porter_far=True)
        cam((0, 9.5, 1.25), (0.05, 15.2, 1.25), 50, 4)
    elif name == 'kai_window':  # Kai finds a candle burning in the window
        flat_room(candle_on=True)
        cast({'kai': dict(loc=(-.6, .35, 0), expr='scared', rot=(0, 0, -55), arms={'arm_l': (-20, 0, -10), 'arm_r': (-20, 0, 10)})})
        cam((.9, -1.4, 1.05), (-1.3, .8, .8), 28, 4)
    elif name == 'candle_cu':
        flat_room(candle_on=True)
        cam((-1.2, .55, 1.15), (-1.68, .95, 1.05), 45, 2.0)
    elif name == 'radiator':
        flat_room(candle_on=True)
        area('radkey', (-.9, -.2, 1.0), (-1.68, .95, .42), 25, (1, .7, .45), 1.0)
        cam((-1.05, .25, .5), (-1.68, .95, .42), 32, 2.8)
    elif name == 'kai_door':
        flat_room()
        cast({'kai': dict(loc=(.35, 1.25, 0), expr='scared', rot=(0, 0, 160), arms={'arm_l': (-20, 0, -10), 'arm_r': (-60, 0, 10)})})
        cam((-.6, -.6, 1.0), (.35, 1.5, .8), 30, 4, 2.1)
    elif name == 'kai_scared':
        flat_room()
        cast({'kai': dict(loc=(.35, 1.2, 0), expr='scared', rot=(0, 0, 0), arms={'arm_l': (-30, 0, -20), 'arm_r': (-30, 0, 20)})})
        area('key', (-.6, .2, 1.4), (.35, 1.2, .8), 25, (1, .65, .35), 1.0)
        cam((.2, -.25, .85), (.35, 1.2, .76), 38, 2.2)
    elif name in ('peep_on', 'peep_half', 'peep_dark'):   # from flat 7's peephole down the hall
        corridor(flicker_dark={'peep_on': (), 'peep_half': (0, 1, 2), 'peep_dark': (0, 1, 2, 3, 4, 5)}[name], dark=(name == 'peep_dark'))
        cam((-.95, 1.5, 1.35), (.4, 7.0, .9), 14)
    elif name == 'cupboard':
        cupboard()
        cam((.35, -1.4, 1.35), (0, .6, 1.25), 30, 4)
    elif name == 'oldcal_cu':
        cupboard()
        cam((-.08, .02, 1.3), (-.157, .5, 1.26), 45, 2.8)
    elif name == 'leo_photo':   # the tenant before: Leo carrying a box out of flat 7 (becomes an old photo in 2D)
        corridor(box_at7=False, leo=dict(loc=(-.4, 1.9, 0), expr='happy', rot=15, arms={'arm_l': (-70, 0, 0), 'arm_r': (-70, 0, 0)}))
        b2 = box('carton', (-.33, 1.65, .62), (.42, .3, .32), M('cardboard', (.45, .3, .15), .85), .01)
        cam((.5, -.8, 1.0), (-.5, 1.8, .7), 30, 5.6)
    elif name == 'leo_key':     # the new man at flat 7, the caretaker (back to us) handing him a brass key
        corridor(porter_at7=True, leo=dict(loc=(-.2, 1.9, 0), expr='happy', rot=5, arms={'arm_r': (-60, 0, 0)}))
        cam((.55, -1.2, 1.35), (-.35, 1.5, 1.0), 30, 4)
    elif name == 'ext':
        ext()
        cam((1.5, -9, 1.4), (0, 3, 5.5), 24, 8)
    elif name == 'ext_glow':
        ext(all_candles=True)
        cam((1.5, -9, 1.4), (0, 3, 5.5), 24, 8)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
