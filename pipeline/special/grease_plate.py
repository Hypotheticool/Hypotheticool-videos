"""Story Short: Leo threw water on a grease fire. One Cycles still per plate (animated in 2D by grease_anim.py: smoke, flames,
the fireball, cross-sections). python3 grease_plate.py <plate> [res_scale] -> grease/plates/<plate>.png (+ .txt with 2D points)
Kitchen at night (the micro_plate.py kitchen: dark-blue cabinets, granite, hood lamp) with a 4-burner cooktop on the right:
  wide (Leo at the stove holding a glass of water, Mia + Kai behind), away (the pan alone on the burner, Leo walking off with his phone),
  pan (macro: steel frying pan with shimmering oil on a lit gas burner), lid (macro: the same pan with a lid on, burner off),
  knob (control knob close-up, turned to OFF), cu_leo (glass of water, determined), cu_leo_scared (frame 1), cu_mia, cu_kai"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from bpy_extras.object_utils import world_to_camera_view
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/grease/plates'; os.makedirs(OUT, exist_ok=True)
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


def tile_mat():
    m = bpy.data.materials.new('tiles'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 9
    br.inputs['Color1'].default_value = (.26, .3, .32, 1); br.inputs['Color2'].default_value = (.23, .27, .29, 1); br.inputs['Mortar'].default_value = (.15, .16, .17, 1)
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

# ------------------------------------------------------------------ cooktop, pan, lid, glass, phone
R = math.radians
TOP = .59                      # countertop surface
PAN = Vector((.78, .06, TOP + .03))   # pan bottom center (on the front-left burner grate)
PTS = {}

def cooktop(burner_on=True):
    for o in [o for o in bpy.data.objects if o.name.startswith('burner')]: bpy.data.objects.remove(o)
    box('cooktop', (1.0, .17, TOP + .004), (.76, .52, .008), M('ceramic', (.01, .01, .012), .08, 0, 1), .004)
    iron = M('castiron', (.035, .033, .03), .55, .3)
    for (bx, by) in ((.78, .06), (1.22, .06), (.78, .3), (1.22, .3)):
        cyl(f'cap{bx}{by}', (bx, by, TOP + .016), .035, .016, M('brass', (.18, .14, .08), .3, .8))
        for k in range(4):   # grate fingers
            a = k * math.pi / 2 + math.pi / 4
            g = box(f'gr{bx}{by}{k}', (bx + .07 * math.cos(a), by + .07 * math.sin(a), TOP + .022), (.11, .014, .012), iron, .003)
            g.rotation_euler = (0, 0, a)
        bpy.ops.mesh.primitive_torus_add(major_radius=.12, minor_radius=.007, location=(bx, by, TOP + .025)); t = bpy.context.object
        t.data.materials.append(iron); bpy.ops.object.shade_smooth()
    if burner_on:   # blue gas flame ring under the pan
        bpy.ops.mesh.primitive_torus_add(major_radius=.042, minor_radius=.008, location=(PAN.x, PAN.y, TOP + .022)); f = bpy.context.object
        f.data.materials.append(kit.mat_emit('gasflame', (.25, .45, 1), 30))
        point('gasglow', (PAN.x, PAN.y, TOP + .02), 3, (.4, .55, 1), .04)
    # control knobs on a steel strip along the counter front
    box('knobstrip', (1.0, -.098, .47), (.76, .012, .09), M('strip', (.6, .6, .62), .25, 1), .004)
    for k, x in enumerate((.76, .9, 1.1, 1.24)):
        kn = cyl(f'knob{k}', (x, -.112, .47), .026, .026, M('knob', (.08, .08, .09), .35, .3), rot=(R(90), 0, 0))
        tick = box(f'tick{k}', (x, -.126, .47 + .016), (.006, .004, .018), M('tickw', (.95, .95, .95), .4), 0)

def frying_pan(loc, oil=True, lid=False):
    import bmesh
    dark = M('nonstick', (.02, .02, .022), .3, .2, .3); steel = M('pansteel', (.7, .7, .72), .2, 1)
    bpy.ops.mesh.primitive_cone_add(radius1=.115, radius2=.145, depth=.05, vertices=96, location=(loc.x, loc.y, loc.z + .025)); p = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(p.data)
    top = [f for f in bm.faces if f.calc_center_median().z > .02]; bmesh.ops.delete(bm, geom=top, context='FACES'); bm.to_mesh(p.data); bm.free()
    so = p.modifiers.new('so', 'SOLIDIFY'); so.thickness = .006; p.data.materials.append(dark); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=.145, minor_radius=.004, location=(loc.x, loc.y, loc.z + .05)); rim = bpy.context.object
    rim.data.materials.append(steel); bpy.ops.object.shade_smooth()
    hd = box('handle', (loc.x - .24, loc.y, loc.z + .045), (.2, .03, .02), M('handlebk', (.03, .03, .03), .5), .008)
    hd.rotation_euler = (0, R(-8), 0)
    if oil:
        om = bpy.data.materials.new('oil'); om.use_nodes = True; b = om.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (.32, .17, .02, 1); b.inputs['Roughness'].default_value = .02; b.inputs['Coat Weight'].default_value = 1; b.inputs['Metallic'].default_value = .3
        b.inputs['Emission Color'].default_value = (1, .4, .05, 1); b.inputs['Emission Strength'].default_value = .08
        o = cyl('oilsurf', (loc.x, loc.y, loc.z + .016), .121, .004, om, verts=96)
        tc = om.node_tree.nodes; nz = tc.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60
        bp = tc.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .15
        om.node_tree.links.new(nz.outputs['Fac'], bp.inputs['Height']); om.node_tree.links.new(bp.outputs[0], b.inputs['Normal'])
    if lid:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=96, ring_count=48, location=(loc.x, loc.y, loc.z + .05)); d = bpy.context.object
        bm = bmesh.new(); bm.from_mesh(d.data)
        low = [v for v in bm.verts if v.co.z < -.001]; bmesh.ops.delete(bm, geom=low, context='VERTS'); bm.to_mesh(d.data); bm.free()
        d.scale = (.15, .15, .055); d.data.materials.append(steel); bpy.ops.object.shade_smooth()
        so = d.modifiers.new('so', 'SOLIDIFY'); so.thickness = .03
        cyl('lidknob', (loc.x, loc.y, loc.z + .112), .02, .022, M('knobbk', (.03, .03, .03), .4))
    PTS['pan'] = (loc.x, loc.y, loc.z + .03); PTS['pantop'] = (loc.x, loc.y, loc.z + .05)

def glass_of_water(parent, off=(0, 0, -.28)):
    gm = bpy.data.materials.new('glass'); gm.use_nodes = True; b = gm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.95, .98, 1, 1); b.inputs['Transmission Weight'].default_value = 1; b.inputs['Roughness'].default_value = .02; b.inputs['IOR'].default_value = 1.5
    root = kit.link(bpy.data.objects.new('glassroot', None)); root.parent = parent; root.location = off
    g = cyl('glass', (0, 0, 0), .045, .13, gm); g.parent = root
    so = g.modifiers.new('so', 'SOLIDIFY'); so.thickness = .003
    wm = bpy.data.materials.new('water'); wm.use_nodes = True; b = wm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.3, .7, 1, 1); b.inputs['Transmission Weight'].default_value = .5; b.inputs['Emission Color'].default_value = (.3, .6, 1, 1); b.inputs['Emission Strength'].default_value = .6; b.inputs['Roughness'].default_value = .02; b.inputs['IOR'].default_value = 1.333
    w = cyl('water', (0, 0, -.012), .041, .1, wm); w.parent = root
    return root

def phone_in(parent, off=(0, -.02, -.28)):
    ph = box('phone', (0, 0, 0), (.06, .009, .12), M('phb', (.02, .02, .025), .25, .6), .004); ph.parent = parent; ph.location = off
    s = box('scr', (0, -.0052, 0), (.054, .001, .11), kit.mat_emit('phscr', (.35, .6, 1), 2.5), 0); s.parent = ph
    return ph

def proj(c, p):
    v = world_to_camera_view(sc, c, Vector(p)); return (round(v.x, 4), round(1 - v.y, 4))

def scene_kitchen():
    kitchen()
    lid = name in ('lid', 'knob')
    cooktop(burner_on=not lid)
    frying_pan(PAN, oil=True, lid=lid)
    c = None
    if name == 'wide':
        r = cast({'leo': dict(loc=(.42, -.42, 0), expr='angry', rot=(0, 0, 35), arms={'arm_r': (-100, 0, 20), 'arm_l': (-20, 0, -15)}),
                  'mia': dict(loc=(.0, -.95, 0), expr='worried', rot=(0, 0, 25)),
                  'kai': dict(loc=(-.2, -.45, 0), expr='surprised', rot=(0, 0, 30))})
        glass_of_water(r['leo'][1]['arm_r'])
        PTS['leo'] = (.42, -.42, .8)
        area('fill', (.9, -2.6, 1.6), (0, -.4, .7), 12, (.5, .6, 1), 2.5)
        point('stovewarm', (PAN.x, PAN.y - .05, TOP + .25), 8, (1, .55, .2), .1)
        c = cam((.05, -1.95, .95), (.45, -.25, .68), 28, 5.6, 1.75)
    elif name == 'away':
        r = cast({'leo': dict(loc=(-.35, -.85, 0), expr='happy', rot=(0, 0, -15), arms={'arm_r': (-75, 0, 25)})})
        phone_in(r['leo'][1]['arm_r'])
        area('fill', (.9, -2.6, 1.6), (0, -.4, .7), 12, (.5, .6, 1), 2.5)
        c = cam((.05, -2.3, 1.0), (.15, -.3, .66), 26, 5.6, 1.9)
    elif name == 'pan':
        area('key', (PAN.x - .5, PAN.y - .6, 1.2), (PAN.x, PAN.y, PAN.z), 30, (1, .75, .5), .6)
        area('rim', (PAN.x + .5, PAN.y + .5, 1.0), (PAN.x, PAN.y, PAN.z), 25, (.45, .6, 1), .6)
        c = cam((PAN.x + .06, PAN.y - .6, PAN.z + .34), (PAN.x, PAN.y, PAN.z + .12), 36, 4.0)
    elif name == 'lid':
        area('key', (PAN.x - .5, PAN.y - .6, 1.2), (PAN.x, PAN.y, PAN.z), 30, (1, .75, .5), .6)
        area('rim', (PAN.x + .5, PAN.y + .5, 1.0), (PAN.x, PAN.y, PAN.z), 25, (.45, .6, 1), .6)
        c = cam((PAN.x + .12, PAN.y - .62, PAN.z + .32), (PAN.x - .05, PAN.y, PAN.z + .12), 34, 4.0)
    elif name == 'knob':
        area('key', (.6, -.8, .9), (.9, -.11, .47), 25, (1, .75, .5), .6)
        area('rim', (1.4, -.5, .8), (.9, -.11, .47), 10, (.45, .6, 1), .6)
        PTS['knob'] = (.76, -.125, .47)
        c = cam((.82, -.48, .55), (.78, -.11, .47), 45, 3.2)
    elif name.startswith('cu_'):
        who = name.split('_')[1]; var = name.split('_')[2] if name.count('_') > 1 else ''
        ex = {('leo', ''): 'angry', ('leo', 'scared'): 'scared', ('mia', ''): 'scared', ('kai', ''): 'surprised'}[(who, var)]
        arms = {'leo': {'arm_r': (-100, 0, 20)}, 'mia': {'arm_r': (-120, 0, 25), 'arm_l': (-30, 0, -10)}, 'kai': {'arm_l': (-130, 0, -30), 'arm_r': (-130, 0, 30)}}[who]
        if var == 'scared': arms = {'arm_l': (-150, 0, -45), 'arm_r': (-150, 0, 45)}
        loc = {'leo': (.35, -.55, 0), 'mia': (-.3, -.85, 0), 'kai': (-.6, -.7, 0)}[who]
        yaw = {'leo': 25, 'mia': 30, 'kai': 30}[who]
        r = cast({who: dict(loc=loc, expr=ex, rot=(0, 0, yaw), arms=arms)})
        if who == 'leo' and not var: glass_of_water(r['leo'][1]['arm_r'])
        if var == 'scared' or who in ('mia', 'kai'):   # firelight: a hot orange light from the stove side
            point('fire', (loc[0] + .35, loc[1] - .25, .75), 400 if var else 150, (1, .42, .1), .45)
        area('key', (loc[0] - .9, loc[1] - 1.3, 1.4), (loc[0], loc[1], .8), 28, (1, .72, .5), 1.0)
        area('rim', (loc[0] + .8, loc[1] + .9, 1.3), (loc[0], loc[1], .85), 40, (.45, .6, 1), 1.0)
        c = cam((loc[0] - .12, loc[1] - 1.25, .85), (loc[0], loc[1], .8), 50, 2.0)
        PTS['face'] = (loc[0], loc[1], .8)
    return c

c = scene_kitchen()
bpy.context.view_layer.update()
with open(f'{OUT}/{name}.txt', 'w') as f:
    for k, p in PTS.items(): f.write(f'{k} {proj(c, p)[0]} {proj(c, p)[1]}\n')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
