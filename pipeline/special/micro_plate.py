"""Story Short: Leo put grapes in the microwave. One Cycles still per plate (animated in 2D by micro_anim.py).
python3 micro_plate.py <plate> [res_scale]  -> micro/plates/<plate>.png
Kitchen at midnight (dark-blue room, warm microwave glow, a range-hood lamp):
  wide (Leo at the running microwave, Mia + Kai behind), front (microwave front: lit cavity, plate + fork through the door mesh),
  fork_macro (inside the cavity: leftovers + a steel fork on the turntable), grapes_macro (inside: two grapes touching on a saucer),
  display (control panel straight on, blank display: digits drawn in 2D), door_open (door open, Kai at the handle, Leo worried),
  cu_leo, cu_leo_scared, cu_mia, cu_kai, cu_kai_smirk
Other: lab (1940s radar lab bench: a magnetron with cooling fins, a melted candy bar), radarange (a ~1.75 m 1947-style cabinet oven
  next to the 1.8 m astronaut scale reference and a modern countertop microwave on a stand)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/micro/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 32)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 5

def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; return o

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

def sphere(nm, loc, r, mat, scale=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2); o = bpy.context.object; o.name = nm
    o.scale = scale; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

def label3d(nm, txt, loc, size, mat, rot=(math.pi / 2, 0, 0), align='CENTER'):
    cu = bpy.data.curves.new(nm, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = .001
    o = kit.link(bpy.data.objects.new(nm, cu)); o.location = loc; o.rotation_euler = rot; cu.materials.append(mat); return o

def cam(loc, look, lens, fstop=None, focus=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop:
        c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c

def cast(spec):
    out = {}
    for who, d in spec.items():
        root, parts = kit.character(who, loc=d['loc'], height=d.get('h', 1.0))
        rx, ry, rz = d.get('rot', (0, 0, 0)); root.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(d.get('expr', 'neutral'))
        for arm, r in d.get('arms', {}).items(): parts[arm].rotation_euler = tuple(math.radians(a) for a in r)
        out[who] = (root, parts)
    return out

# ------------------------------------------------------------------ materials
def mesh_glass():
    """microwave door: dark tinted glass over a perforated metal screen (a grid of small round holes)"""
    m = bpy.data.materials.new('doormesh'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial')
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (260, 260, 260); L.new(tc.outputs['Object'], mp.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(mp.outputs[0], sep.inputs[0])
    fx = N.new('ShaderNodeMath'); fx.operation = 'FRACT'; L.new(sep.outputs['X'], fx.inputs[0])
    fz = N.new('ShaderNodeMath'); fz.operation = 'FRACT'; L.new(sep.outputs['Z'], fz.inputs[0])
    cx = N.new('ShaderNodeMath'); cx.operation = 'SUBTRACT'; cx.inputs[1].default_value = .5; L.new(fx.outputs[0], cx.inputs[0])
    cz = N.new('ShaderNodeMath'); cz.operation = 'SUBTRACT'; cz.inputs[1].default_value = .5; L.new(fz.outputs[0], cz.inputs[0])
    cmb = N.new('ShaderNodeCombineXYZ'); L.new(cx.outputs[0], cmb.inputs[0]); L.new(cz.outputs[0], cmb.inputs[2])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(cmb.outputs[0], ln.inputs[0])
    hole = N.new('ShaderNodeMath'); hole.operation = 'LESS_THAN'; hole.inputs[1].default_value = .36; L.new(ln.outputs['Value'], hole.inputs[0])
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.75, .72, .6, 1)
    mt = N.new('ShaderNodeBsdfPrincipled'); mt.inputs['Base Color'].default_value = (.02, .02, .022, 1); mt.inputs['Metallic'].default_value = .6; mt.inputs['Roughness'].default_value = .35
    mx = N.new('ShaderNodeMixShader'); L.new(hole.outputs[0], mx.inputs[0]); L.new(mt.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .05; gl.inputs['Color'].default_value = (.5, .5, .5, 1)
    ad = N.new('ShaderNodeMixShader'); ad.inputs[0].default_value = .08; L.new(mx.outputs[0], ad.inputs[1]); L.new(gl.outputs[0], ad.inputs[2])
    L.new(ad.outputs[0], o.inputs[0]); return m

def tile_mat():
    m = bpy.data.materials.new('tiles'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 9
    br.inputs['Color1'].default_value = (.55, .62, .64, 1); br.inputs['Color2'].default_value = (.5, .58, .6, 1); br.inputs['Mortar'].default_value = (.15, .16, .17, 1)
    br.inputs['Mortar Size'].default_value = .015; br.offset = .5
    L.new(tc.outputs['Object'], br.inputs[0]); L.new(br.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .2
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .3; L.new(br.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def granite():
    m = bpy.data.materials.new('granite'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 160; nz.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], nz.inputs[0]); cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.03, .03, .035, 1); cr.color_ramp.elements[1].color = (.09, .085, .08, 1)
    cr.color_ramp.elements[0].position = .45; cr.color_ramp.elements[1].position = .6
    L.new(nz.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .18
    L.new(bs.outputs[0], o.inputs[0]); return m

# ------------------------------------------------------------------ the microwave (1 unit = 1 m at cartoon scale; characters ~1 m tall)
# body centered at MW, front face at y = MW.y - D/2. Cavity on the left 70 %, control panel on the right.
MW = Vector((0, 0, .72)); MW_W, MW_D, MW_H = .5, .38, .29
def microwave(inside='fork', display='1:00', door_open=False, lit=True):
    x0 = MW.x - MW_W / 2; yf = MW.y - MW_D / 2; z0 = MW.z - MW_H / 2
    body = M('mwbody', (.06, .065, .07), .35, .6, .3)
    th = .015
    cw = MW_W * .72; cx = x0 + cw / 2   # cavity width + center
    # outer shell: top, bottom, sides, back (separate panels so the cavity is hollow)
    box('mw_top', (MW.x, MW.y, z0 + MW_H - th / 2), (MW_W, MW_D, th), body, .006)
    box('mw_bot', (MW.x, MW.y, z0 + th / 2), (MW_W, MW_D, th), body, .006)
    box('mw_l', (x0 + th / 2, MW.y, MW.z), (th, MW_D, MW_H), body, .006)
    box('mw_r', (x0 + MW_W - th / 2, MW.y, MW.z), (th, MW_D, MW_H), body, .006)
    box('mw_back', (MW.x, MW.y + MW_D / 2 - th / 2, MW.z), (MW_W, th, MW_H), body, .006)
    # cavity liner (light enamel) + wall between cavity and electronics
    enamel = M('enamel', (.75, .72, .62), .45)
    ci = .02
    box('cav_floor', (cx, MW.y, z0 + th + .002), (cw - ci, MW_D - .03, .004), enamel, 0)
    box('cav_top', (cx, MW.y, z0 + MW_H - th - .002), (cw - ci, MW_D - .03, .004), enamel, 0)
    box('cav_back', (cx, MW.y + MW_D / 2 - th - .002, MW.z), (cw - ci, .004, MW_H - .04), enamel, 0)
    box('cav_l', (x0 + th + .002, MW.y, MW.z), (.004, MW_D - .03, MW_H - .04), enamel, 0)
    box('cav_r', (x0 + cw - .004, MW.y, MW.z), (.006, MW_D - .03, MW_H - .04), enamel, 0)
    box('waveguide', (x0 + cw - .007, MW.y + .03, MW.z + .05), (.002, .08, .06), M('mica', (.55, .45, .3), .6), 0)   # mica waveguide cover
    if lit:
        point('cav_bulb', (cx - .05, MW.y + .05, z0 + MW_H - .05), 6, (1, .78, .45), .03)
        box('cav_lamp', (cx - .05, MW.y + .05, z0 + MW_H - th - .006), (.06, .04, .002), kit.mat_emit('bulb', (1, .8, .5), 15), 0)
    # turntable: glass plate on a roller ring
    tt = bpy.data.materials.new('ttglass'); tt.use_nodes = True; b = tt.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.9, .95, .95, 1); b.inputs['Transmission Weight'].default_value = .9; b.inputs['Roughness'].default_value = .05; b.inputs['IOR'].default_value = 1.5
    cyl('turntable', (cx, MW.y - .005, z0 + th + .012), .13, .006, tt, verts=64)
    plate_top = z0 + th + .016
    # contents
    cer = M('plate', (.93, .92, .88), .2, coat=.6)
    if inside in ('fork', 'food'):
        cyl('dish', (cx, MW.y - .005, plate_top + .004), .1, .008, cer, verts=64)
        cyl('dishrim', (cx, MW.y - .005, plate_top + .01), .1, .004, M('dishrim', (.2, .35, .55), .3, coat=.5), verts=64)
        sphere('rice', (cx + .02, MW.y + .01, plate_top + .012), .055, M('rice', (.92, .88, .78), .7), (1, .9, .35))
        sphere('sauce', (cx - .03, MW.y - .02, plate_top + .012), .045, M('curry', (.62, .3, .07), .35), (1.1, .8, .32))
        rr = random.Random(2)
        for k in range(9):
            sphere(f'pea{k}', (cx - .06 + rr.uniform(-.02, .03), MW.y - .04 + rr.uniform(-.02, .03), plate_top + .02), .007, M('pea', (.25, .55, .1), .4), seg=12)
        if inside == 'fork':
            fork(Vector((cx + .035, MW.y - .05, plate_top + .013)), math.radians(-30))
    elif inside == 'grapes':
        cyl('saucer', (cx, MW.y - .005, plate_top + .003), .07, .006, cer, verts=64)
        g = grape_mat()
        sphere('grape1', (cx - .0128, MW.y - .01, plate_top + .019), .0135, g, (.95, 1, 1.22), 48)
        sphere('grape2', (cx + .0128, MW.y - .01, plate_top + .019), .0135, g, (.95, 1, 1.18), 48); g2 = bpy.context.object; g2.rotation_euler = (0, .25, .5)
        cyl('stem', (cx - .016, MW.y - .012, plate_top + .034), .0016, .006, M('stem', (.25, .22, .1), .8), verts=8)
    # door: frame + mesh window. Hinged on the left; open = swung 100 deg toward the camera
    dmat = mesh_glass(); frame = M('doorframe', (.05, .055, .06), .3, .5, .4)
    door = kit.link(bpy.data.objects.new('door', None)); door.location = (x0, yf - .004, MW.z)
    parts = [box('door_frame_t', (cw / 2, 0, MW_H / 2 - .02), (cw, .02, .04), frame, .004), box('door_frame_b', (cw / 2, 0, -MW_H / 2 + .02), (cw, .02, .04), frame, .004),
             box('door_frame_l', (.02, 0, 0), (.04, .02, MW_H), frame, .004), box('door_frame_r', (cw - .02, 0, 0), (.04, .02, MW_H), frame, .004),
             box('door_win', (cw / 2, 0, 0), (cw - .08, .004, MW_H - .08), dmat, 0)]
    for p in parts: p.parent = door
    if door_open: door.rotation_euler = (0, 0, math.radians(-100))
    # control panel (right): display, keypad, start button, door-release button
    px = x0 + cw + (MW_W - cw) / 2
    box('panel', (px, yf - .003, MW.z), (MW_W - cw - .01, .006, MW_H - .02), M('panelglass', (.015, .015, .018), .15, coat=1), .003)
    box('display', (px, yf - .0065, MW.z + .09), (.1, .002, .035), M('lcd', (.0, .02, .015), .1, coat=1), 0)
    if display:
        label3d('digits', display, (px, yf - .0085, MW.z + .09), .026, kit.mat_emit('led', (.2, 1, .55), 18))
    key = M('key', (.25, .27, .3), .4)
    for r in range(4):
        for cc in range(3):
            box(f'k{r}{cc}', (px - .03 + cc * .03, yf - .007, MW.z + .04 - r * .028), (.022, .004, .018), key, .002)
    box('start', (px, yf - .007, MW.z - .085), (.08, .004, .022), M('startkey', (.1, .45, .2), .4), .003)
    box('release', (px, yf - .007, MW.z - .113), (.08, .004, .016), M('relkey', (.6, .6, .62), .3, .8), .003)
    for x in (x0 + .05, x0 + MW_W - .05):
        for y in (yf + .03, MW.y + MW_D / 2 - .03): cyl('foot', (x, y, z0 - .006), .012, .012, M('foot', (.02, .02, .02), .8))
    return Vector((cx, MW.y - .005, plate_top))

def fork(loc, yaw):
    steel = M('steel', (.82, .82, .84), .18, 1.0)
    f = kit.link(bpy.data.objects.new('fork', None)); f.location = loc; f.rotation_euler = (math.radians(-3), 0, yaw)
    hdl = box('fork_handle', (0, -.06, 0), (.012, .1, .004), steel, .0015); hdl.parent = f
    nk = box('fork_neck', (0, -.004, 0), (.016, .016, .003), steel, .001); nk.parent = f
    for k in range(4):   # four sharp tines
        t = box(f'tine{k}', (-.0075 + k * .005, .022, 0), (.0024, .04, .0022), steel, .0006); t.parent = f
        bpy.ops.mesh.primitive_cone_add(radius1=.0013, depth=.006, location=(-.0075 + k * .005, .045, 0), rotation=(-math.pi / 2, 0, 0), vertices=8)
        tip = bpy.context.object; tip.data.materials.append(steel); tip.parent = f
    return f

def grape_mat():
    m = bpy.data.materials.new('grape'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.16, .3, .035, 1); bs.inputs['Roughness'].default_value = .14; bs.inputs['Subsurface Weight'].default_value = .5
    bs.inputs['Subsurface Radius'].default_value = (.6, 1, .3); bs.inputs['Coat Weight'].default_value = .4; bs.inputs['Coat Roughness'].default_value = .5
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300; L.new(tc.outputs['Object'], nz.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .08; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def kitchen():
    """midnight kitchen: counter (granite top, dark-blue cabinets) along the back wall at y = .3, tiled backsplash, upper cabinets,
    a range hood lamp, a window with a cold blue night outside, the fridge on the left, a doorway with hall light on the right"""
    flat_world((.006, .009, .016), 1.0)
    box('floor', (0, -1, -.01), (8, 8, .02), M('floorvinyl', (.12, .1, .09), .45), 0)
    wall = M('wall', (.09, .13, .17), .85)
    box('backwall', (0, .5, 1.5), (8, .05, 3), wall, 0)
    box('sidewall', (-2.2, -1, 1.5), (.05, 4, 3), wall, 0)
    cab = M('cabinet', (.06, .13, .22), .4, coat=.3); top = granite(); steel = M('handle', (.75, .75, .78), .2, 1)
    box('counter_body', (0, .2, .27), (4.2, .56, .54), cab, .01)
    box('countertop', (0, .17, .565), (4.3, .64, .05), top, .006)
    for k in range(7):
        x = -1.8 + k * .6
        box(f'cabdoor{k}', (x, -.085, .27), (.56, .01, .48), cab, .008); box(f'cabh{k}', (x + .2, -.095, .4), (.012, .012, .1), steel, .003)
    box('splash', (0, .47, .85), (4.2, .02, .5), tile_mat(), 0)
    for k in range(5):
        x = -1.6 + k * .8
        if abs(x) < .5: continue
        box(f'upper{k}', (x, .33, 1.38), (.76, .3, .55), cab, .01)
    # range hood above the stove (right), its lamp is the warm key on the counter
    box('hood', (1.0, .3, 1.25), (.7, .36, .12), M('hoodsteel', (.55, .56, .58), .3, 1), .01)
    box('hoodlamp', (1.0, .3, 1.185), (.2, .1, .004), kit.mat_emit('hoodlamp', (1, .7, .4), 12), 0)
    for x in (.8, 1.2): cyl(f'burner{x}', (x, .2, .595), .07, .012, M('burner', (.02, .02, .02), .5))
    # window above the sink area (left of microwave) with a moonlit night
    box('winframe', (-.95, .46, 1.3), (.72, .04, .62), M('winframe', (.6, .6, .58), .5), .01)
    box('winsky', (-.95, .44, 1.3), (.64, .01, .54), kit.mat_emit('nightsky', (.08, .16, .35), 1.2), 0)
    rr = random.Random(9)
    for k in range(10): box(f'star{k}', (-1.24 + rr.random() * .58, .435, 1.1 + rr.random() * .45), (.006, .002, .006), kit.mat_emit('star', (1, 1, 1), 20), 0)
    box('mullion', (-.95, .43, 1.3), (.02, .02, .54), M('winframe', (.6, .6, .58), .5), 0)
    # fridge left, a fruit bowl with grapes on the counter
    box('fridge', (-1.85, .1, .85), (.6, .7, 1.7), M('fridge', (.6, .62, .62), .3, .3, .4), .03)
    g = grape_mat(); cyl('fruitbowl', (-.55, .12, .62), .1, .05, M('fruitbowl', (.75, .3, .1), .3, coat=.5))
    for k in range(14):
        a = k * 2.4; r = .06 * math.sqrt(k / 14)
        sphere(f'bg{k}', (-.55 + r * math.cos(a), .12 + r * math.sin(a), .655 + .012 * (k % 3)), .016, g, (1, 1, 1.1), 16)
    # hall doorway light spilling in from the right
    area('hall', (2.4, -1.2, 1.4), (1, -.5, .8), 45, (1, .75, .5), 1.2)
    area('moon', (-1.0, 1.6, 1.6), (0, -.6, .7), 22, (.4, .55, 1), 1.5)
    area('hoodkey', (1.0, .25, 1.17), (.3, .1, .6), 25, (1, .7, .4), .25)

def mw_glow():
    """warm light pouring out of the running microwave's door into the dark kitchen"""
    area('mwglow', (MW.x - .05, MW.y - MW_D / 2 - .05, MW.z), (MW.x - .05, -2, MW.z - .2), 18, (1, .75, .4), .25)

def kitchen_plate():
    run = name not in ('door_open',)
    kitchen()
    MW.y = .2
    if name == 'wide':
        microwave('fork', '1:00', lit=True); mw_glow()
        cast({'leo': dict(loc=(-.42, -.3, 0), expr='smirk', rot=(0, 0, 75), arms={'arm_l': (-75, 0, -30)}),
              'mia': dict(loc=(-1.1, -.75, 0), expr='neutral', rot=(0, 0, 45)),
              'kai': dict(loc=(-.85, -1.2, 0), expr='bored', rot=(0, 0, 40))})
        area('fill', (1.5, -2.5, 1.6), (0, -.5, .7), 10, (.5, .6, 1), 2.5)
        cam((.95, -2.45, .95), (-.35, -.4, .66), 30, 5.6, 2.3)
    elif name == 'front':
        microwave('fork', '0:40', lit=True); mw_glow()
        area('fill', (.4, -1.2, 1.0), (MW.x, MW.y, MW.z), 6, (.5, .6, 1), .8)
        cam((MW.x + .14, MW.y - .95, MW.z + .1), (MW.x - .03, MW.y, MW.z), 45, 4.0)
    elif name == 'display':
        microwave('fork', '', lit=True)
        px = MW.x - MW_W / 2 + MW_W * .72 + MW_W * .14
        area('fill', (px + .2, MW.y - .6, MW.z + .3), (px, MW.y, MW.z), 4, (.5, .6, 1), .5)
        cam((px, MW.y - .36, MW.z + .09), (px, MW.y, MW.z + .09), 50, 2.8, .17)
    elif name in ('fork_macro', 'grapes_macro'):
        p = microwave('fork' if name == 'fork_macro' else 'grapes', '0:40', lit=True)
        # camera inside the door plane looking at the dish (door glass hidden for this macro)
        for o in bpy.data.objects:
            if o.name.startswith('door_win'): o.hide_render = True
        if name == 'fork_macro':
            cam((p.x - .03, p.y - .27, p.z + .12), (p.x + .015, p.y - .02, p.z + .015), 38, 5.6)
        else:
            cam((p.x + .0, p.y - .15, p.z + .06), (p.x, p.y - .01, p.z + .018), 50, 4.0)
    elif name == 'door_open':
        microwave('grapes', '0:10', door_open=True, lit=True)
        cast({'kai': dict(loc=(-.55, -.45, 0), expr='angry', rot=(0, 0, 60), arms={'arm_l': (-80, 0, -20)}),
              'leo': dict(loc=(.5, -.6, 0), expr='worried', rot=(0, 0, -20), arms={'arm_l': (-150, 0, -40), 'arm_r': (-150, 0, 40)})})
        area('fill', (.3, -2.6, 1.5), (0, -.3, .7), 40, (.5, .6, 1), 2)
        cam((.05, -2.2, .95), (0, -.15, .72), 32, 4.0, 2.1)
    elif name.startswith('cu_'):
        microwave('fork', '0:40', lit=True); mw_glow()
        who = name.split('_')[1]; var = name.split('_')[2] if name.count('_') > 1 else ''
        ex = {('leo', ''): 'smirk', ('leo', 'scared'): 'scared', ('mia', ''): 'scared', ('kai', ''): 'angry', ('kai', 'smirk'): 'smirk'}[(who, var)]
        arms = {'leo': {'arm_r': (-60, 0, 30)}, 'mia': {'arm_r': (-110, 0, 25), 'arm_l': (-20, 0, -10)}, 'kai': {'arm_r': (-90, 0, 20)}}[who]
        if var == 'scared': arms = {'arm_l': (-150, 0, -45), 'arm_r': (-150, 0, 45)}
        if var == 'smirk': arms = {'arm_l': (-20, 0, -40), 'arm_r': (-20, 0, 40)}
        loc = {'leo': (-.2, -.5, 0), 'mia': (-.75, -.9, 0), 'kai': (.55, -.9, 0)}[who]
        yaw = {'leo': -20, 'mia': -35, 'kai': -8}[who]
        cast({who: dict(loc=loc, expr=ex, rot=(0, 0, yaw), arms=arms)})
        area('key', (loc[0] - .9, loc[1] - 1.3, 1.4), (loc[0], loc[1], .8), 35, (1, .72, .5), 1.0)
        area('rim', (loc[0] + .8, loc[1] + .9, 1.3), (loc[0], loc[1], .85), 40, (.45, .6, 1), 1.0)
        cam((loc[0] - .15, loc[1] - 1.3, .85), (loc[0], loc[1], .8), 50, 2.0)

def lab_plate():
    """1940s radar lab (illustration): workbench, a cavity magnetron (copper block with cooling fins + horseshoe magnet),
    an oscilloscope, cables, a candy bar melting on its paper wrapper, a warm desk lamp"""
    flat_world((.01, .012, .015), 1.0)
    box('floor', (0, 0, -.01), (6, 6, .02), M('labfloor', (.1, .09, .08), .6), 0)
    box('wall', (0, .7, 1.5), (6, .05, 3), M('labwall', (.12, .16, .14), .8), 0)
    wood = M('bench', (.28, .16, .08), .5, coat=.3)
    box('benchtop', (0, .2, .8), (2.0, .8, .05), wood, .01)
    for x in (-.9, .9):
        for y in (-.1, .5): box('bleg', (x, y, .4), (.06, .06, .8), wood, .005)
    cu = M('copper', (.85, .45, .3), .25, 1.0)
    cyl('mag_block', (0, .25, .9), .08, .1, cu, rot=(math.pi / 2, 0, 0))
    for k in range(9): cyl(f'fin{k}', (0, .25 - .045 + k * .011, .9), .13, .003, cu, rot=(math.pi / 2, 0, 0))
    magnet = M('magnet', (.55, .05, .05), .4, .3)
    box('mag_l', (-.16, .25, .95), (.05, .12, .3), magnet, .01); box('mag_r', (.16, .25, .95), (.05, .12, .3), magnet, .01)
    box('mag_t', (0, .25, 1.09), (.37, .12, .05), magnet, .01)
    cyl('antenna', (0, .1, .9), .012, .12, cu, rot=(math.pi / 2, 0, 0))
    box('scope', (.65, .4, .97), (.36, .3, .3), M('scope', (.15, .17, .14), .5), .02)
    cyl('scope_screen', (.65, .245, .99), .09, .01, kit.mat_emit('scr', (.3, 1, .5), 2.0), rot=(math.pi / 2, 0, 0))
    for k in range(4): cyl(f'knob{k}', (.55 + k * .06, .245, .88), .015, .02, M('knob', (.05, .05, .05), .4), rot=(math.pi / 2, 0, 0))
    # candy bar: paper wrapper flat on the bench, a slumped, glossy chocolate bar
    box('wrapper', (-.45, -.02, .827), (.24, .1, .002), M('wrapper', (.75, .7, .55), .7), 0)
    choc = M('choc', (.12, .05, .02), .15, coat=.6)
    bpy.ops.mesh.primitive_cube_add(location=(-.45, -.02, .838)); b = bpy.context.object; b.scale = (.1, .035, .012); b.data.materials.append(choc)
    sd = b.modifiers.new('s', 'SUBSURF'); sd.levels = 3; sd.render_levels = 3
    bpy.ops.object.shade_smooth()
    sphere('drip', (-.36, -.06, .83), .02, choc, (1.6, 1.2, .25))
    # lamp
    rod = cyl('lamparm', (-.75, .45, 1.1), .012, .6, M('lamp', (.08, .2, .12), .4, .3))
    box('lamphead', (-.6, .3, 1.38), (.18, .14, .1), M('lamp', (.08, .2, .12), .4, .3), .02, rot=(.5, 0, .4))
    point('lampbulb', (-.55, .25, 1.3), 40, (1, .7, .4), .05)
    area('rim', (.8, 1.2, 1.8), (0, .2, .9), 60, (.4, .6, 1), 1.5); area('fill', (0, -2.5, 1.5), (0, .2, .85), 25, (1, .85, .7), 2)
    cam((-.08, -.78, 1.28), (-.22, .1, .86), 30, 4.0, .95)

def radarange_plate():
    """scale comparison (illustration): a 1947-style floor-standing microwave cabinet (~1.75 m tall, steel, a small door
    and dials) beside the 1.8 m astronaut (real human height) and a modern countertop microwave on a stand"""
    flat_world((.01, .014, .02), 1.0)
    box('floor', (0, 0, -.01), (10, 10, .02), M('museumfloor', (.08, .08, .085), .3), 0)
    box('wall', (0, 1.2, 2), (10, .05, 4), M('museumwall', (.07, .1, .13), .85), 0)
    steel = M('rr_steel', (.55, .57, .6), .3, .9)
    box('rr_body', (-.7, .3, .875), (.75, .7, 1.75), steel, .04)
    box('rr_door', (-.7, -.06, 1.05), (.5, .02, .35), M('rr_door', (.2, .22, .25), .3, .7), .02)
    box('rr_win', (-.7, -.075, 1.05), (.36, .005, .22), M('rr_win', (.03, .03, .035), .1), 0)
    for k in range(4): cyl(f'dial{k}', (-.88 + k * .12, -.07, 1.42), .03, .03, M('dial', (.1, .1, .1), .3), rot=(math.pi / 2, 0, 0))
    for k in range(8): box(f'vent{k}', (-.7, -.06, .35 + k * .05), (.5, .01, .015), M('vent', (.2, .2, .22), .4, .8), .003)
    box('rr_plate', (-.7, -.058, 1.6), (.3, .005, .06), M('brass', (.8, .6, .25), .3, 1), .005)
    a = kit.scale_ref(1.8, loc=(.55, .2, 0))
    box('stand', (1.75, .3, .45), (.5, .4, .9), M('stand', (.12, .12, .13), .5), .01)
    MW.x, MW.y, MW.z = 1.75, .3, .9 + .145
    microwave('food', '', lit=False)
    area('spot1', (-.45, -1.8, 3.0), (-.45, .3, .9), 220, (1, .85, .65), 1.2); area('spot2', (1.1, -1.8, 3.0), (1.1, .3, .9), 160, (1, .85, .65), 1.2)
    area('rim', (0, 1.0, 2.5), (0, 0, 1), 80, (.4, .6, 1), 2)
    cam((.5, -4.4, 1.0), (.5, 0, .92), 27, 8.0)

if name == 'lab': lab_plate()
elif name == 'radarange': radarange_plate()
else: kitchen_plate()
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
