"""Story Short: Leo mixed two cleaners. One Cycles still per plate (animated in 2D by bleach_anim.py).
python3 bleach_plate.py <plate> [res_scale]  -> bleach/plates/<plate>.png
Bathroom at dusk (teal tiles, warm vanity lamp, cold blue window): wide, bowl (macro: bleach pouring into the toilet bowl),
bottles (product shot: bleach jug, toilet-bowl cleaner, glass cleaner; generic labels), cu_leo, cu_leo_scared, cu_mia, cu_kai,
window (Kai throwing the window open), sink (under-sink cabinet open with the bottles). Other: lungs (BodyParts3D trachea,
bronchi + lung lobes), trench (WWI trench at dawn: sandbags, duckboards, wire posts; the gas cloud is drawn in 2D)."""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
kit.CAST['kai']['hair_c'] = (.2, .065, .015)
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
OUT = '/home/claude/b3d/bleach/plates'; os.makedirs(OUT, exist_ok=True)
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
    br.inputs['Color1'].default_value = (.55, .62, .64, 1); br.inputs['Color2'].default_value = (.5, .58, .6, 1); br.inputs['Mortar'].default_value = (.15, .16, .17, 1)
    br.inputs['Mortar Size'].default_value = .015; br.offset = .5
    L.new(tc.outputs['Object'], br.inputs[0]); L.new(br.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .2
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .3; L.new(br.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m


def tiles(nm, c1, c2, scale=9, mortar=(.12, .13, .14), rough=.18):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = scale
    br.inputs['Color1'].default_value = (*c1, 1); br.inputs['Color2'].default_value = (*c2, 1); br.inputs['Mortar'].default_value = (*mortar, 1)
    br.inputs['Mortar Size'].default_value = .02; br.offset = 0; br.squash = 1.0; br.inputs['Brick Width'].default_value = .5; br.inputs['Row Height'].default_value = .5
    L.new(tc.outputs['Object'], br.inputs[0]); L.new(br.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(br.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def label_mat(nm, bg, fg):
    """a printed bottle label: solid color, drawn by Python into an image texture (generic words only, no brands)"""
    import numpy as np
    w, h = 512, 512; img = bpy.data.images.new(nm, w, h); px = np.zeros((h, w, 4), np.float32); px[...] = (*bg, 1)
    px[int(h * .78):int(h * .84), :, :3] = fg; px[int(h * .16):int(h * .2), :, :3] = fg
    img.pixels = px.ravel()
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tx = N.new('ShaderNodeTexImage'); tx.image = img; L.new(tx.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .35
    bs.inputs['Coat Weight'].default_value = .4; L.new(bs.outputs[0], o.inputs[0]); return m

PLASTIC = {}
def plastic(nm, col, rough=.3, trans=0.0):
    if nm not in PLASTIC:
        m = M(nm, col, rough, 0, .5)
        if trans: b = m.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = 1.45
        PLASTIC[nm] = m
    return PLASTIC[nm]

def bleach_jug(loc, rot=(0, 0, 0), s=1.0, pour=False):
    """a 1-gallon style bleach jug: white HDPE body, a handle, a blue cap, a red-and-blue label that says BLEACH (generic)"""
    root = kit.link(bpy.data.objects.new('jug', None)); root.location = loc; root.rotation_euler = rot; root.scale = (s, s, s)
    wh = plastic('hdpe', (.86, .87, .86), .35)
    b = box('jug_body', (0, 0, .13), (.15, .1, .26), wh, .03); b.parent = root
    sd = b.modifiers.new('s', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
    n = cyl('jug_neck', (.035, 0, .285), .022, .04, wh); n.parent = root
    c = cyl('jug_cap', (.035, 0, .31), .025, .025, plastic('capblue', (.05, .18, .6), .3)); c.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=.045, minor_radius=.014, location=(-.04, 0, .25), rotation=(math.pi / 2, 0, 0)); h = bpy.context.object
    h.data.materials.append(wh); h.parent = root; bpy.ops.object.shade_smooth()
    lb = box('jug_label', (0, -.0515, .12), (.12, .004, .12), label_mat('lab_bleach', (.92, .92, .95), (.75, .08, .08)), .002); lb.parent = root
    t = label3d('jug_word', 'BLEACH', (0, -.055, .125), .032, M('ink_blue', (.03, .12, .55), .4)); t.parent = root
    t2 = label3d('jug_word2', 'REGULAR', (0, -.055, .095), .014, M('ink_red', (.7, .05, .05), .4)); t2.parent = root
    return root

def bowl_cleaner(loc, rot=(0, 0, 0), s=1.0):
    """toilet-bowl cleaner: translucent blue bottle with the angled neck, white cap, label with TOILET BOWL CLEANER (generic)"""
    root = kit.link(bpy.data.objects.new('tbc', None)); root.location = loc; root.rotation_euler = rot; root.scale = (s, s, s)
    bl = plastic('tbc_blue', (.1, .35, .85), .15, .35)
    b = cyl('tbc_body', (0, 0, .11), .045, .22, bl); b.scale = (1.25, .8, 1); b.parent = root
    bpy.ops.mesh.primitive_cone_add(radius1=.03, radius2=.012, depth=.09, location=(.03, 0, .25), rotation=(0, math.radians(35), 0)); nk = bpy.context.object
    nk.data.materials.append(bl); nk.parent = root; bpy.ops.object.shade_smooth()
    cp = cyl('tbc_cap', (.058, 0, .286), .013, .03, plastic('capwhite', (.9, .9, .9), .3), rot=(0, math.radians(35), 0)); cp.parent = root
    lb = box('tbc_label', (0, -.037, .1), (.09, .003, .11), label_mat('lab_tbc', (.95, .95, .95), (.05, .3, .8)), .002); lb.parent = root
    t = label3d('tbc_w1', 'TOILET BOWL', (0, -.04, .115), .014, M('ink_blue', (.03, .12, .55), .4)); t.parent = root
    t2 = label3d('tbc_w2', 'CLEANER', (0, -.04, .095), .016, M('ink_blue', (.03, .12, .55), .4)); t2.parent = root
    return root

def glass_cleaner(loc, rot=(0, 0, 0), s=1.0):
    """spray bottle of blue glass cleaner with a white trigger head, label GLASS CLEANER (generic)"""
    root = kit.link(bpy.data.objects.new('gc', None)); root.location = loc; root.rotation_euler = rot; root.scale = (s, s, s)
    gl = plastic('gc_body', (.25, .6, .95), .05, .8)
    b = cyl('gc_body', (0, 0, .1), .04, .2, gl); b.scale = (1.1, .75, 1); b.parent = root
    n = cyl('gc_neck', (0, 0, .215), .018, .03, gl); n.parent = root
    wh = plastic('capwhite', (.9, .9, .9), .3)
    h = box('gc_head', (.01, 0, .25), (.07, .035, .04), wh, .01); h.parent = root
    nz = box('gc_nozzle', (.05, 0, .255), (.025, .02, .02), wh, .004); nz.parent = root
    tr = box('gc_trig', (.03, 0, .215), (.012, .02, .05), wh, .004); tr.parent = root
    lb = box('gc_label', (0, -.031, .09), (.07, .003, .09), label_mat('lab_gc', (.95, .95, .95), (.1, .5, .85)), .002); lb.parent = root
    t = label3d('gc_w1', 'GLASS', (0, -.034, .1), .016, M('ink_blue', (.03, .12, .55), .4)); t.parent = root
    t2 = label3d('gc_w2', 'CLEANER', (0, -.034, .08), .013, M('ink_blue', (.03, .12, .55), .4)); t2.parent = root
    return root

def toilet(loc, yaw=0.0, lid_up=True, water_col=(.25, .55, .75), foam=False):
    """white porcelain toilet (cartoon-scaled to the ~1.15 m cast): bowl (bisected sphere + solidify), rim, pedestal, tank, seat ring, raised lid"""
    import bmesh
    root = kit.link(bpy.data.objects.new('toilet', None)); root.location = loc; root.rotation_euler = (0, 0, yaw)
    por = M('porcelain', (.93, .93, .91), .08, 0, .8)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32, location=(0, 0, 0)); bw = bpy.context.object; bw.name = 'bowl'
    bm = bmesh.new(); bm.from_mesh(bw.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_outer=True); bm.to_mesh(bw.data); bm.free()
    bw.scale = (.17, .21, .2); bw.location = (0, -.04, .36); bw.parent = root
    so = bw.modifiers.new('so', 'SOLIDIFY'); so.thickness = .1; bw.data.materials.append(por); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.09, location=(0, -.04, .37)); rim = bpy.context.object; rim.scale = (.175, .215, .25)
    rim.data.materials.append(por); rim.parent = root; bpy.ops.object.shade_smooth()
    p = cyl('pedestal', (0, .0, .1), .1, .3, por); p.scale = (1, 1.3, 1); p.parent = root
    # water inside the bowl (tinted by the cleaner) + optional foam bubbles
    wm = bpy.data.materials.new('bowlwater'); wm.use_nodes = True; bs = wm.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*water_col, 1); bs.inputs['Roughness'].default_value = .02; bs.inputs['Transmission Weight'].default_value = .6; bs.inputs['IOR'].default_value = 1.333
    wt = cyl('water', (0, -.02, .27), 1, .004, wm); wt.scale = (.12, .14, 1); wt.parent = root
    if foam:
        fm = M('foam', (.9, .95, .85), .3, 0, .2); rr = random.Random(5)
        for k in range(70):
            a = rr.random() * 6.283; r = math.sqrt(rr.random())
            s_ = sphere(f'bub{k}', (.11 * r * math.cos(a), -.02 + .13 * r * math.sin(a), .275), .006 + .012 * rr.random(), fm, seg=12); s_.parent = root
    # tank + flush handle
    t = box('tank', (0, .2, .58), (.36, .14, .36), por, .03); t.parent = root
    tl = box('tanklid', (0, .2, .775), (.38, .16, .03), por, .012); tl.parent = root
    hd = box('flush', (-.15, .125, .7), (.06, .015, .015), M('chrome', (.8, .8, .82), .1, 1), .004); hd.parent = root
    # seat ring + raised lid
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.12, location=(0, -.05, .405)); seat = bpy.context.object; seat.scale = (.17, .2, .12)
    seat.data.materials.append(por); seat.parent = root; bpy.ops.object.shade_smooth()
    if lid_up:
        ld = box('lid', (0, .135, .55), (.32, .02, .36), por, .04); ld.rotation_euler = (math.radians(-8), 0, 0); ld.parent = root
    return root

# ------------------------------------------------------------------ the bathroom (back wall at y = .5, right wall/door at x = 1.4)
def bathroom(window=True, door_light=True):
    flat_world((.006, .009, .016), 1.0)
    box('floor', (0, -1, -.01), (6, 6, .02), tiles('floortile', (.16, .17, .18), (.14, .15, .16), 6, (.05, .05, .05), .25), 0)
    wt = tiles('walltile', (.08, .42, .46), (.07, .37, .41), 14)
    paint = M('paint', (.08, .12, .16), .85)
    box('backwall_lo', (0, .52, .55), (6, .04, 1.1), wt, 0); box('backwall_hi', (0, .52, 1.9), (6, .04, 1.6), paint, 0)
    box('sidewall_lo', (-1.4, -1, .55), (.04, 4, 1.1), wt, 0); box('sidewall_hi', (-1.4, -1, 1.9), (.04, 4, 1.6), paint, 0)
    box('trim', (0, .5, 1.11), (6, .03, .03), M('trim', (.85, .85, .82), .3), 0)
    # window on the back wall (left of the toilet): cold blue dusk
    if window:
        box('winframe', (-.75, .5, 1.45), (.6, .05, .6), M('winframe', (.82, .82, .8), .4), .01)
        box('winsky', (-.75, .47, 1.45), (.52, .01, .52), kit.mat_emit('dusk', (.08, .14, .32), .7), 0)
        box('winbar', (-.75, .462, 1.45), (.52, .02, .025), M('winframe', (.82, .82, .8), .4), 0)
        area('winlight', (-.75, .9, 1.5), (-.2, -.6, .4), 30, (.45, .6, 1), .6)
    # vanity on the right: cabinet, sink, mirror, warm lamp above the mirror
    cab = M('vanity', (.1, .2, .26), .4, 0, .3)
    box('vanity', (.95, .3, .35), (.7, .42, .7), cab, .01)
    box('vtop', (.95, .28, .715), (.74, .46, .04), M('vtop', (.85, .85, .83), .15, 0, .5), .005)
    box('mirror', (.95, .495, 1.35), (.6, .01, .7), M('mirror', (.7, .75, .78), .02, 1.0), 0)
    box('lampbar', (.95, .47, 1.75), (.5, .06, .06), kit.mat_emit('lampbar', (1, .72, .42), 9), .01)
    area('vanitykey', (.95, .2, 1.72), (.3, -.4, .6), 45, (1, .72, .45), .8)
    # towel on a bar, a small plant
    box('towelbar', (-.2, .48, 1.2), (.4, .02, .02), M('chrome', (.8, .8, .82), .1, 1), .004)
    box('towel', (-.2, .47, 1.02), (.3, .02, .36), M('towel', (.75, .45, .2), .9), .01)
    if door_light: area('hall', (1.9, -1.6, 1.4), (.5, -.3, .8), 40, (1, .75, .5), 1.2)

def cast_spec(spec):
    out = cast(spec)
    return out

def hold(parts, arm, obj, off=(0, 0, -.26)):
    obj.parent = parts[arm]; obj.location = off

def plate_bath():
    bathroom()
    if name == 'wide':
        toilet((0, .15, 0), foam=False)
        c = cast({'leo': dict(loc=(-.45, -.25, 0), h=1.15, expr='smirk', rot=(0, 0, 70), arms={'arm_r': (-100, 0, 40), 'arm_l': (-60, 0, -30)}),
                  'mia': dict(loc=(.6, -.3, 0), h=1.15, expr='worried', rot=(0, 0, -55))})
        j = bleach_jug((0, 0, 0), (0, math.radians(110), 0), .9); hold(c['leo'][1], 'arm_r', j, (0, -.05, -.3))
        tb = bowl_cleaner((.2, .2, .82), (0, 0, .4), .9)
        area('fill', (-.5, -2.6, 1.5), (0, 0, .5), 14, (.5, .6, 1), 2.5)
        cam((.45, -2.3, 1.05), (-.1, .0, .55), 30, 5.6, 2.3)
    elif name == 'bowl':
        toilet((0, .15, 0), water_col=(.15, .45, .8), foam=False)
        j = bleach_jug((.06, .0, .62), (math.radians(-10), math.radians(115), math.radians(10)), 1.0)
        # the pour: a thin curved stream from the jug's neck into the water
        sm = bpy.data.materials.new('stream'); sm.use_nodes = True; b = sm.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (.95, .97, .9, 1); b.inputs['Transmission Weight'].default_value = .5; b.inputs['Roughness'].default_value = .05
        b.inputs['Transmission Weight'].default_value = .85; b.inputs['Alpha'].default_value = .6
        area('key', (.6, -.5, 1.3), (0, .1, .3), 40, (1, .78, .55), .8)
        area('rim', (-.6, .6, 1.0), (0, .1, .3), 25, (.45, .6, 1), .8)
        cam((.05, -.42, .82), (0, .1, .28), 32, 3.2, .7)
    elif name == 'bottles':
        toilet((0, .15, 0), foam=False)
        bleach_jug((-.12, -.3, 0), (0, 0, math.radians(20)), 1.2)
        bowl_cleaner((.09, -.34, 0), (0, 0, math.radians(-15)), 1.3)
        glass_cleaner((.27, -.3, 0), (0, 0, math.radians(-25)), 1.2)
        area('key', (-.7, -1.2, 1.0), (0, -.3, .15), 30, (1, .75, .5), .8)
        area('rim', (.6, .2, .9), (0, -.3, .15), 30, (.45, .6, 1), .8)
        cam((.05, -1.45, .34), (.07, -.3, .17), 34, 3.5, 1.15)
    elif name == 'window':
        c = cast({'kai': dict(loc=(-.75, .22, 0), h=1.15, expr='angry', rot=(0, 0, 170), arms={'arm_r': (-170, 0, 15), 'arm_l': (-170, 0, -15)}),
                  'leo': dict(loc=(.3, -.55, 0), h=1.15, expr='scared', rot=(0, 0, 20), arms={'arm_l': (-120, 0, -10), 'arm_r': (-110, 0, 30)})})
        toilet((.15, .15, 0))
        area('fill', (.4, -2.4, 1.5), (-.4, 0, .9), 16, (.5, .6, 1), 2)
        cam((.1, -2.1, 1.05), (-.35, .1, 1.05), 30, 5.6, 2.2)
    elif name == 'sink':
        # under-sink cabinet doors open with the bottles inside (the loop shot)
        for o in [o for o in bpy.data.objects if o.name == 'vanity']: bpy.data.objects.remove(o)
        cab = M('vanity2', (.1, .2, .26), .4, 0, .3); inside = M('cabin', (.04, .06, .07), .8)
        box('cab_back', (.95, .48, .35), (.7, .02, .7), inside, 0); box('cab_l', (.61, .3, .35), (.02, .42, .7), cab, .003); box('cab_r', (1.29, .3, .35), (.02, .42, .7), cab, .003)
        box('cab_bot', (.95, .3, .02), (.7, .42, .04), inside, 0); box('cab_top', (.95, .3, .68), (.7, .42, .04), cab, 0)
        d1 = box('door_l', (.53, -.05, .35), (.02, .34, .64), cab, .006); d1.rotation_euler = (0, 0, math.radians(15))
        d2 = box('door_r', (1.37, -.05, .35), (.02, .34, .64), cab, .006); d2.rotation_euler = (0, 0, math.radians(-15))
        cyl('pipe', (.95, .42, .4), .02, .5, M('chrome', (.8, .8, .82), .1, 1))
        bleach_jug((.75, .3, .04), (0, 0, math.radians(20)), 1.0); bowl_cleaner((1.0, .28, .04), (0, 0, math.radians(-10)), 1.0); glass_cleaner((1.18, .3, .04), (0, 0, 0), 1.0)
        point('cabglow', (.95, .1, .45), 6, (1, .75, .5), .1)
        area('fill', (.95, -1.4, .9), (.95, .3, .3), 20, (.5, .6, 1), 1.5)
        cam((.95, -1.05, .42), (.95, .3, .27), 30, 3.5, 1.3)
    elif name.startswith('cu_'):
        who = name.split('_')[1]; var = name.split('_')[2] if name.count('_') > 1 else ''
        ex = {('leo', ''): 'smirk', ('leo', 'scared'): 'scared', ('mia', ''): 'scared', ('kai', ''): 'angry'}[(who, var)]
        arms = {'leo': {'arm_r': (-100, 0, 40)}, 'mia': {'arm_r': (-120, 0, 25), 'arm_l': (-30, 0, -10)}, 'kai': {'arm_r': (-130, 0, 20)}}[who]
        if var == 'scared': arms = {'arm_l': (-125, 0, -55), 'arm_r': (-125, 0, 55)}
        loc = {'leo': (-.3, -.4, 0), 'mia': (1.0, -1.0, 0), 'kai': (-.6, -.6, 0)}[who]
        yaw = {'leo': -15, 'mia': -30, 'kai': 10}[who]
        c = cast({who: dict(loc=loc, h=1.15, expr=ex, rot=(0, 0, yaw), arms=arms)})
        if who == 'leo' and not var:
            j = bleach_jug((0, 0, 0), (0, math.radians(100), 0), .9); hold(c['leo'][1], 'arm_r', j, (0, -.05, -.3))
        toilet((.3, .15, 0))
        area('key', (loc[0] - .9, loc[1] - 1.3, 1.5), (loc[0], loc[1], .9), 35, (1, .72, .5), 1.0)
        area('rim', (loc[0] + .8, loc[1] + .9, 1.4), (loc[0], loc[1], .95), 45, (.45, .6, 1), 1.0)
        cam((loc[0] - .15, loc[1] - 1.35, .97), (loc[0], loc[1], .93), 50, 2.0)

def plate_lungs():
    flat_world((.004, .006, .012), 1.0)
    a = kit.anatomy('lobe of .* lung', 'middle lobe of lung', 'trachea', 'bronchus', size=1.6)
    a.location = (0, 0, 0); a.rotation_euler = (0, 0, 0)
    area('key', (-1.5, -2.2, 1.5), (0, 0, 0), 120, (1, .8, .65), 2)
    area('rim', (1.6, 1.5, 1.2), (0, 0, 0), 160, (.4, .6, 1), 2)
    area('fill', (0, -2.5, -1), (0, 0, 0), 25, (.5, .6, 1), 3)
    cam((0, -3.7, -.12), (0, 0, -.12), 50, 8.0)

def plate_trench():
    """WWI trench at dawn (illustration): a muddy zig of earth walls with sandbag parapets, wooden revetment and duckboards,
    wire posts on the top, a low sun behind haze. No people."""
    kit.sky(sun_elevation=2.5, sun_rotation=180, strength=.22, sun_lamp_energy=2.5)
    mud = kit.mat_pbr('sand', 'mud'); mud.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.16, .11, .07, 1)
    wood = kit.mat_pbr('wood', 'planks'); wood.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .07, .04, 1)
    sand = M('sandbag', (.2, .17, .11), .95)
    # floor + two walls
    box('tfloor', (0, 10, -.02), (1.2, 28, .04), mud, 0)
    for k in range(44): box(f'duck{k}', (0, -1 + k * .5, .02), (.6, .4, .03), wood, .004)
    for sx in (-1, 1):
        box(f'wall{sx}', (sx * .75, 10, .8), (.3, 28, 1.7), mud, 0)
        for k in range(50):
            box(f'post{sx}{k}', (sx * .6, -1 + k * .45, .75), (.05, .05, 1.5), wood, .005)
            box(f'plank{sx}{k}', (sx * .61, -1 + k * .45, .35 + (k % 3) * .3), (.02, .44, .22), wood, .004)
        rr = random.Random(3 if sx > 0 else 4)
        for row in range(2):
            for k in range(56):
                sb = box(f'sb{sx}{row}{k}', (sx * (.75 + rr.uniform(-.05, .05)), -1 + k * .45 + row * .2, 1.72 + row * .17), (.3, .42, .16), sand, .05)
                sb.rotation_euler = (rr.uniform(-.1, .1), rr.uniform(-.1, .1), rr.uniform(-.15, .15))
    # wire posts beyond the parapet
    for k in range(8): box(f'wire{k}', (-1.6 + (k % 2) * 3.2, 1 + k * 1.2, 2.2), (.04, .04, .9), wood, 0)
    box('field_l', (-8.4, 6, 1.62), (15, 30, .05), mud, 0); box('field_r', (8.4, 6, 1.62), (15, 30, .05), mud, 0); box('field_far', (0, 14, 1.62), (2, 4, .05), mud, 0)
    kit.volume_cloud((0, 7, 2.2), (6, 3, 1.4), density=.25, color=(.75, .78, .62), kind='fog', seed=2)
    area('fill', (0, -3, 2.5), (0, 2, .8), 40, (.5, .58, .8), 3)
    area('warm', (0, 12, 2.5), (0, 0, .5), 260, (1, .62, .35), 3)
    cam((.1, -1.6, 1.05), (0, 4, 1.55), 24, 8.0)

if name == 'lungs': plate_lungs()
elif name == 'trench': plate_trench()
else: plate_bath()
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
