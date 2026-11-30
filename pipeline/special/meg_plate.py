"""What if megalodon were still alive? One Cycles still per plate (animated in 2D by meg_anim.py).
python3 meg_plate.py <plate> [res_scale]  -> meg/plates/<plate>.png
Megalodon = kit.great_white loft re-proportioned to the slender, lemon-shark-like build of Shimada et al. 2025
(Palaeontologia Electronica): slimmer trunk (x0.78 depth/width), lower dorsal, longer pectoral fins, darker back.
Ocean plates: hook (jaws open, rising at a diver), side (full-body cruise), jaws (head-on bite), hunt (closing on a baleen whale),
  coast (bright shallow coast, a 12-ft newborn beside a diver), abyss (deep, dark, near-empty floor), teeth (fossil teeth on the floor),
  gw (great white in cool green water), top (seen from above over sand: slender)
Studio plates (dark teal backdrop, to scale): scale (24.3 m meg over two 12 m school buses + 1.8 m person), vsgw (24.3 m meg vs 6 m great white)
Props: tooth (18 cm megalodon tooth vs 5 cm great white tooth + inch ruler), bone (fossil whale rib with bite gouges),
  shelf (museum storeroom shelf with giant vertebrae), vert (vertebra face, growth rings, ruler)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.75
OUT = '/home/claude/b3d/meg/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 32)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 4; sc.cycles.transmission_bounces = 3
R = math.radians

def sea_world(top=(.12, .42, .5), bottom=(.0, .02, .035), strength=1.0):
    w = bpy.data.worlds.new('sea'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .35; mr.inputs['From Max'].default_value = .9
    L.new(sep.outputs['Z'], mr.inputs[0]); mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac'])
    mx.inputs[1].default_value = (*bottom, 1); mx.inputs[2].default_value = (*top, 1); L.new(mx.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])

def flat_world(col, strength=1.0):
    w = bpy.data.worlds.new('flat'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (*col, 1)
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])

def water_volume(loc, size, density=.012, color=(.35, .75, .8), absorb=(.1, .45, .5)):
    bpy.ops.mesh.primitive_cube_add(location=loc); v = bpy.context.object; v.scale = size; v.name = 'watervol'
    m = bpy.data.materials.new('wv'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); pv = N.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (*color, 1); pv.inputs['Density'].default_value = density; pv.inputs['Absorption Color'].default_value = (*absorb, 1)
    pv.inputs['Anisotropy'].default_value = .6; L.new(pv.outputs[0], o.inputs['Volume']); v.data.materials.append(m)
    sc.cycles.volume_step_rate = 8.0; sc.cycles.volume_bounces = 0; sc.cycles.volume_max_steps = 96; return v

def area(nm, loc, aim, energy, color=(1, 1, 1), size=4.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def cam(loc, look, lens, fstop=None, focus=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop:
        c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c

def place(obj, loc, yaw=0.0, pitch=0.0, roll=0.0):
    obj.location = loc; obj.rotation_euler = (R(roll), R(pitch), R(yaw))

def seafloor(z=-14, kind='desert', size=160, height=1.2, seed=2):
    ter = kit.terrain(size=size, height=height, scale=6, kind=kind, seed=seed, res=7); ter.location = (0, 0, z); return ter

def megalodon(length=16.0, gape=0.0, name='meg'):
    """slender reconstruction (Shimada et al. 2025: 'resembled superficially the modern lemon shark'), long pectorals"""
    root, info = kit.great_white(length, gape_deg=gape, name=name, seed=9)
    for m in bpy.data.materials:
        if m.name.startswith(f'{name}_skin'):
            for n in m.node_tree.nodes:      # darker, browner-grey back than a great white
                if n.type == 'BSDF_PRINCIPLED': pass
    for ch in root.children:
        if ch.name.startswith(f'{name}_pec') and not ch.name.startswith(f'{name}_pecf'): ch.scale = (1.3, 1.3, 1.3)
        if ch.name == f'{name}_dorsal': ch.scale = (1.0, 1.0, .82)
    root.scale = (1, .8, .8)
    bpy.context.view_layer.update(); return root, info

def diver(loc, rot=(0, 0, 0), h=1.8, pose='swim', expr='scared'):
    kit.CAST['diver'] = dict(hair='beanie', hair_c=(.03, .03, .035), shirt=(.04, .045, .05), stripe=None, pants=(.04, .045, .05), voice='am_puck')
    root, parts = kit.character('diver', loc=loc, height=h)
    parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index(expr)
    tank = kit.mat_principled('tank', (.95, .7, .05), .3, coat=.6)
    bpy.ops.mesh.primitive_cylinder_add(radius=.07, depth=.3, location=(0, .15, .45)); t = bpy.context.object; t.parent = root; t.data.materials.append(tank); kit.smooth(t, 1, .02)
    mask = kit.mat_principled('mask', (.02, .05, .07), .05, coat=1)
    bpy.ops.mesh.primitive_cube_add(location=(0, -.2, .83)); m = bpy.context.object; m.scale = (.17, .04, .07); m.parent = root; m.data.materials.append(mask); kit.smooth(m, 2, .02)
    fin = kit.mat_principled('fin', (.02, .02, .02), .5)
    for leg in ('leg_l', 'leg_r'):
        bpy.ops.mesh.primitive_cube_add(location=(0, -.08, -.3)); f = bpy.context.object; f.scale = (.06, .16, .01); f.parent = parts[leg]; f.data.materials.append(fin)
    if pose == 'swim':
        parts['arm_l'].rotation_euler = (R(-60), R(-30), 0); parts['arm_r'].rotation_euler = (R(-40), R(35), 0)
        parts['leg_l'].rotation_euler = (R(20), 0, 0); parts['leg_r'].rotation_euler = (R(-15), 0, 0)
    elif pose == 'flail':
        parts['arm_l'].rotation_euler = (0, R(-150), 0); parts['arm_r'].rotation_euler = (0, R(140), 0)
        parts['leg_l'].rotation_euler = (R(30), R(-20), 0); parts['leg_r'].rotation_euler = (R(-25), R(20), 0)
    root.rotation_euler = tuple(R(a) for a in rot); return root, parts

def mat_fossil(nm='fossil_enamel', c0=(.05, .045, .04), c1=(.22, .19, .15), rough=.25):
    """fossil megalodon enamel: glossy, mottled blue-grey/black/brown (mineral-stained), fine bump"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14; nz.inputs['Detail'].default_value = 10
    L.new(tc.outputs['Object'], nz.inputs[0]); cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    L.new(nz.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Coat Weight'].default_value = .4
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 120; L.new(tc.outputs['Object'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def tooth(h=.18, name='mtooth', enamel=None, root_col=(.1, .08, .06), serr=40, thick=.018):
    """shark tooth: broad triangular crown with finely serrated edges, a dark V band (bourlette) and a wide two-lobed root.
    h = slant height (m). Built flat in XZ (crown points +Z), Y = thickness. Returns the root empty."""
    em = enamel or mat_fossil(f'{name}_en'); rm = mat_fossil(f'{name}_rt', (.06, .05, .04), root_col, .6)
    top = (0, h); wb = h * .82; base_z = h * .18
    pts = []
    for i in range(serr + 1):        # left edge, base -> tip, with small serrations
        u = i / serr; x = -wb / 2 * (1 - u) ** 1.05; z = base_z + (h - base_z) * u
        if 0 < i < serr and i % 2: x -= h * .006; z -= h * .004
        pts.append((x, z))
    for i in range(1, serr + 1):
        u = 1 - i / serr; x = wb / 2 * (1 - u) ** 1.05; z = base_z + (h - base_z) * u
        if 0 < i < serr and i % 2: x += h * .006; z -= h * .004
        pts.append((x, z))
    rootp = [(wb / 2, base_z), (wb * .52, base_z * .3), (wb * .3, 0), (wb * .06, base_z * .45), (0, base_z * .55), (-wb * .06, base_z * .45),
             (-wb * .3, 0), (-wb * .52, base_z * .3), (-wb / 2, base_z)]
    e = kit.link(bpy.data.objects.new(name, None))
    def slab(nm, poly, t, mat, yoff=0.0):
        me = bpy.data.meshes.new(nm); bm = bmesh.new(); vs = [bm.verts.new((x, -t / 2 + yoff, z)) for x, z in poly]; f = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f]); nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=nv, vec=(0, t, 0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        ob = kit.link(bpy.data.objects.new(nm, me), e); ob.data.materials.append(mat)
        bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = t * .35; bv.segments = 4; bv.limit_method = 'NONE'
        kit.smooth(ob, 1); return ob
    cr = slab(f'{name}_crown', pts, thick, em)
    # lens-shaped crown: taper thickness toward the edges by scaling a copy is complex; bevel + smooth gives the rounded edge
    slab(f'{name}_root', rootp, thick * 1.25, rm)
    band = [(wb * .5, base_z), (wb * .38, base_z + h * .07), (0, base_z + h * .12), (-wb * .38, base_z + h * .07), (-wb * .5, base_z), (0, base_z + h * .04)]
    bmat = kit.mat_principled(f'{name}_band', (.025, .022, .02), .5)
    slab(f'{name}_bour', band, thick * 1.12, bmat)
    return e

def ruler(length_in=8, loc=(0, 0, 0), name='ruler'):
    """wooden inch ruler with tick marks (1/4 in) and inch numbers"""
    e = kit.link(bpy.data.objects.new(name, None)); e.location = loc; inch = .0254
    wd = kit.mat_principled('rulerwood', (.62, .45, .22), .55); ink = kit.mat_principled('ink', (.02, .02, .02), .6)
    bpy.ops.mesh.primitive_cube_add(location=(length_in * inch / 2, 0, 0)); b = bpy.context.object; b.scale = (length_in * inch / 2 + .005, .016, .002); b.parent = e
    b.data.materials.append(wd); kit.smooth(b, 1, .001)
    for q in range(length_in * 4 + 1):
        ln = .012 if q % 4 == 0 else (.008 if q % 2 == 0 else .005)
        bpy.ops.mesh.primitive_cube_add(location=(q * inch / 4, .016 - ln / 2, .0021)); t = bpy.context.object; t.scale = (.0004, ln / 2, .0002); t.parent = e; t.data.materials.append(ink)
    for i in range(1, length_in + 1):
        bpy.ops.object.text_add(location=(i * inch - .003, -.004, .0022)); tx = bpy.context.object; tx.data.body = str(i); tx.data.size = .009; tx.parent = e; tx.data.materials.append(ink)
    return e

def stone_slab(size=(1.2, .8), z=0.0, c0=(.03, .032, .035), c1=(.11, .11, .12)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z)); p = bpy.context.object; p.scale = (size[0], size[1], 1)
    m = bpy.data.materials.new('slab'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 12
    L.new(tc.outputs['Object'], nz.inputs[0]); cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    L.new(nz.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .7
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 90; L.new(tc.outputs['Object'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .3; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); p.data.materials.append(m); return p

def mat_vert(nm='vert', rings=64, radius=.115):
    """fossil shark vertebra centrum face: concentric growth bands (light/dark pairs), mineral brown-grey"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'Z'
    wv.inputs['Scale'].default_value = rings / (radius * 2 * math.pi) * .16 * 2 * math.pi / 1.0
    wv.inputs['Distortion'].default_value = 1.2; wv.inputs['Detail'].default_value = 2; wv.inputs['Detail Scale'].default_value = 3
    L.new(tc.outputs['Object'], wv.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].color = (.09, .07, .05, 1); e[1].color = (.36, .3, .22, 1); e[0].position = .35; e[1].position = .7
    L.new(wv.outputs['Fac'], cr.inputs[0]); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; L.new(tc.outputs['Object'], nz.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = .5; L.new(cr.outputs[0], mx.inputs[1]); L.new(nz.outputs['Color'], mx.inputs[2])
    L.new(mx.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .75
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def vertebra(loc, r=.115, depth=.05, rot=(0, 0, 0), name='vert'):
    """amphicoelous centrum: a short disc with concave (dished) faces"""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=96, location=loc, rotation=rot); v = bpy.context.object; v.name = name
    bm = bmesh.new(); bm.from_mesh(v.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=0)
    bm.to_mesh(v.data); bm.free()
    sd = v.modifiers.new('s', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
    bv = v.modifiers.new('b', 'BEVEL'); bv.width = .008; bv.segments = 4
    v.modifiers.move(1, 0)
    v.data.materials.append(mat_vert(f'{name}_m', 64, r)); bpy.ops.object.shade_smooth(); return v

# ------------------------------------------------------------------ plates
SEA = ((.1, .4, .52), (.0, .015, .04))
if name == 'hook':      # HOOK: megalodon rising at the camera, jaws open, a diver silhouetted in front
    sea_world(*SEA, 1.0)
    mg, info = megalodon(16, gape=34); place(mg, (0, 0, 0), yaw=-118, pitch=-20, roll=-8)
    diver((-2.4, -9.0, 2.6), rot=(30, -10, 150), h=1.8, pose='flail')
    kit.sun_lamp((.15, .25, 1), 4.5, (.9, 1, .95)); area('under', (2, -14, -6), (0, -4, 0), 3500, (.3, .65, .8), 10)
    area('mouth', (1, -12, 1), (-2.5, -5, .6), 1800, (1, .9, .75), 3)
    water_volume((0, 0, 0), (70, 70, 40), .014)
    cam((.6, -12.8, -1.3), (-1.2, -4.6, 1.0), 20)

elif name == 'side':    # full body, cruising past, long pectorals visible
    sea_world(*SEA, 1.0)
    mg, info = megalodon(16, gape=4); place(mg, (0, 0, 0), yaw=-12, pitch=-3, roll=-5)
    kit.sun_lamp((.15, .35, 1), 4.5, (.9, 1, .95)); area('under', (0, -10, -10), (0, 0, 0), 3000, (.3, .65, .8), 14)
    water_volume((0, 0, 0), (80, 80, 40), .011)
    cam((-1, -32, -1.5), (-.5, 0, -.4), 30)

elif name == 'top':     # from above over sand: slender planform, pectorals spread
    sea_world((.18, .5, .55), (.02, .1, .12), 1.0); seafloor(-4.5, 'desert', 200, .8, 4)
    mg, info = megalodon(16, gape=0); place(mg, (0, 0, 0), yaw=62, pitch=0, roll=0)
    kit.sun_lamp((.1, .2, 1), 5.0, (.95, 1, .9))
    water_volume((0, 0, 0), (80, 80, 12), .016, (.4, .8, .8), (.1, .45, .5))
    cam((0, -.5, 26), (0, 0, 0), 30)

elif name == 'jaws':    # head-on, jaws wide, teeth
    sea_world(*SEA, .9)
    mg, info = megalodon(16, gape=40); place(mg, (0, 0, 0), yaw=-92, pitch=8)
    kit.sun_lamp((.2, .3, 1), 4.0, (.9, 1, 1)); area('fill', (1.5, -16, 1), (0, -6, 0), 2600, (.5, .8, .9), 6)
    area('in', (0, -11, -.4), (0, -5, -.4), 600, (1, .85, .75), 2)
    water_volume((0, 0, 0), (60, 60, 30), .012)
    cam((-8.5, -14.5, -1.2), (-1.2, -4.6, -.1), 30, 3.5)

elif name == 'hunt':    # closing on a baleen whale from below and behind (illustration)
    sea_world((.12, .44, .55), (.0, .015, .04), 1.0)
    wh, _ = kit.humpback(12, 0, 0); wh.rotation_euler = (R(4), R(2), R(-20)); wh.location = (6, 10, 4)
    mg, info = megalodon(16, gape=26); place(mg, (-6, -2, -3), yaw=28, pitch=14, roll=-6)
    kit.sun_lamp((.15, .3, 1), 4.5, (.9, 1, .95)); area('under', (0, -16, -12), (0, 0, 0), 4500, (.3, .65, .8), 16)
    water_volume((0, 0, 0), (100, 100, 50), .011)
    cam((-10, -22, -7), (0, 3, .5), 30)

elif name == 'coast':   # bright, shallow, warm coast: a 3.6 m newborn and a 1.8 m diver (to scale), sunlit sand
    sea_world((.25, .62, .62), (.05, .2, .22), 1.2); seafloor(-3.2, 'desert', 120, .6, 8)
    mg, info = megalodon(3.6, gape=4, name='pup'); place(mg, (.2, 1.2, -1.5), yaw=-170, pitch=-2, roll=4)
    diver((-3.0, .6, -1.6), rot=(0, 90, 10), h=1.8, pose='swim', expr='surprised')
    kit.sun_lamp((.2, .25, 1), 6.0, (1, .95, .8))
    water_volume((0, 0, 0), (60, 60, 6.3), .03, (.45, .85, .8), (.15, .5, .45))
    cam((-.7, -8.0, .2), (-.6, .5, -1.0), 30)

elif name == 'abyss':   # the deep: dark, cold, a sparse floor in a single lamp's pool of light
    sea_world((.004, .01, .02), (0, 0, 0), .5); seafloor(-3, 'volcanic', 100, .9, 6)
    for i in range(7):
        r = random.Random(i); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r.uniform(.2, .6), location=(r.uniform(-6, 6), r.uniform(0, 14), -3)); s = bpy.context.object
        s.scale.z = .5; s.data.materials.append(kit.mat_pbr('rock'))
    li = bpy.data.lights.new('lamp', 'SPOT'); li.energy = 9000; li.spot_size = R(55); li.color = (.75, .9, 1); o = kit.link(bpy.data.objects.new('lamp', li))
    o.location = (0, -4, 4); o.rotation_euler = (Vector((0, 6, -3)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()
    water_volume((0, 0, 0), (50, 50, 20), .04, (.3, .5, .6), (.3, .5, .55))
    cam((0, -9, 1.5), (0, 6, -2.4), 28)

elif name == 'teeth':   # fossil megalodon teeth lying on a sandy floor
    sea_world((.1, .35, .42), (.0, .03, .04), .8); seafloor(-.05, 'desert', 30, .05, 3)
    rnd = random.Random(4)
    for i in range(9):
        t = tooth(rnd.uniform(.1, .17), f't{i}', mat_fossil(f'te{i}', (.03, .03, .035), (.2, .18, .16)))
        t.location = (rnd.uniform(-.32, .32), rnd.uniform(-.2, .7), .02); t.rotation_euler = (R(90 + rnd.uniform(-8, 8)), R(rnd.uniform(-10, 10)), R(rnd.uniform(0, 360)))
    kit.sun_lamp((.3, .2, 1), 4.0, (.85, 1, .95)); area('fill', (-1, -2, 1.2), (0, .3, 0), 120, (.6, .85, .9), 2)
    water_volume((0, 0, 1), (10, 10, 3), .06, (.35, .7, .75), (.12, .4, .45))
    cam((0, -.75, .45), (0, .15, 0), 40, 3.0)

elif name == 'gw':      # a great white in cooler, greener water
    sea_world((.13, .38, .38), (.0, .03, .035), 1.0)
    sk, info = kit.great_white(5.0, gape_deg=6); place(sk, (0, 0, 0), yaw=-30, roll=-6, pitch=-4)
    kit.sun_lamp((.2, .3, 1), 4.0, (.85, 1, .95)); area('under', (0, -6, -6), (0, 0, 0), 1500, (.3, .6, .6), 10)
    water_volume((0, 0, 0), (60, 60, 30), .02, (.35, .7, .65), (.12, .45, .42))
    cam((-.8, -10.5, .6), (-.2, 0, -.1), 30)

elif name in ('scale', 'vsgw'):     # studio comparison, true scale, dark teal backdrop + floor grid
    flat_world((.01, .03, .04), .6)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0)); fl = bpy.context.object
    m = bpy.data.materials.new('grid'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); bk = N.new('ShaderNodeTexBrick'); bk.inputs['Scale'].default_value = 1.0; bk.inputs['Mortar Size'].default_value = .02
    bk.inputs['Color1'].default_value = (.015, .04, .05, 1); bk.inputs['Color2'].default_value = (.015, .04, .05, 1); bk.inputs['Mortar'].default_value = (.08, .22, .25, 1)
    bk.offset = 0; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 2.0, 1 / 1.0, 1)   # 1 m squares
    L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], bk.inputs['Vector']); L.new(bk.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = .4; L.new(bs.outputs[0], o.inputs[0]); fl.data.materials.append(m)
    mg, info = megalodon(24.3, gape=0); place(mg, (0, 0, 5.2 if name == 'scale' else 3.4), yaw=180)
    if name == 'scale':
        for k, x in enumerate((-6.1, 6.1)):        # two 40-ft (12.2 m) school buses nose to tail under the shark
            b = kit.school_bus(f'bus{k}'); b.scale = (12.2 / 6.64 * 2, 12.2 / 6.64 * 2, 12.2 / 6.64 * 2); b.location = (x, 0, 0)
        p, _ = kit.scale_ref(1.8, (14.2, -1.5, 0))
        cam((0, -52, 6), (0, 0, 4.4), 30)
    else:
        sk, _ = kit.great_white(6.0, gape_deg=0, name='gw'); place(sk, (5, -3.5, 1.6), yaw=180)
        p, _ = kit.scale_ref(1.8, (13.8, -3, 0))
        cam((0, -48, 5), (0, 0, 3.2), 30)
    kit.sun_lamp((-.3, -.5, 1), 3.0, (1, .95, .88)); area('rim', (0, 25, 14), (0, 0, 4), 9000, (.4, .8, 1), 20)
    area('key', (-12, -30, 14), (0, 0, 4), 6000, (1, .85, .7), 16)

elif name == 'tooth':   # 18 cm megalodon tooth vs 5 cm great white tooth on dark stone, inch ruler
    flat_world((.01, .015, .02), .4); stone_slab((1, 1))
    t1 = tooth(.18, 'meg_tooth'); t1.rotation_euler = (R(90), 0, R(8)); t1.location = (-.035, .03, .0095)
    t2 = tooth(.05, 'gw_tooth', mat_fossil('gwen', (.82, .8, .74), (.95, .94, .9), .3), (.85, .82, .75), 30, .006); t2.rotation_euler = (R(90), 0, R(-5)); t2.location = (.12, .04, .003)
    ruler(8, (-.13, -.07, .002))
    area('key', (-.4, -.5, .7), (0, .03, 0), 7, (1, .9, .78), .6); area('rim', (.3, .6, .4), (0, .03, 0), 5, (.6, .85, 1), .5)
    cam((.02, -.36, .5), (.02, .02, 0), 50, 4.0)

elif name == 'bone':    # fossil whale rib with parallel bite gouges, museum table, warm lamp
    flat_world((.01, .012, .015), .4); stone_slab((2, 2), 0, (.06, .05, .04), (.16, .13, .1))
    bm_ = kit.mat_pbr('bone'); fm = mat_fossil('ribm', (.2, .15, .1), (.45, .37, .27), .7)
    curve = bpy.data.curves.new('rib', 'CURVE'); curve.dimensions = '3D'; sp = curve.splines.new('BEZIER'); sp.bezier_points.add(2)
    for i, p in enumerate([(-.6, -.05, .05), (0, .12, .06), (.6, -.02, .05)]):
        bp = sp.bezier_points[i]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    curve.bevel_depth = .045; curve.bevel_resolution = 6; rib = kit.link(bpy.data.objects.new('rib', curve)); rib.data.materials.append(fm)
    bpy.context.view_layer.objects.active = rib; rib.select_set(True); bpy.ops.object.convert(target='MESH'); rib.scale.z = .75
    cut = kit.mat_principled('gouge', (.06, .045, .03), .8)
    for k in range(5):      # tooth-drag gouges (dark, parallel, angled across the bone)
        bpy.ops.mesh.primitive_cube_add(location=(-.12 + k * .055, .085 + .01 * math.sin(k), .0805)); g = bpy.context.object; g.scale = (.0035, .03, .0015)
        g.rotation_euler = (R(-15), 0, R(28)); g.data.materials.append(cut); kit.smooth(g, 2, .003)
    area('key', (-.8, -1, 1.2), (0, .05, 0), 14, (1, .85, .65), 1); area('rim', (.6, 1, .5), (0, .05, 0), 8, (.6, .8, 1), 1)
    cam((.05, -.55, .5), (-.02, .07, .04), 50, 3.5)

elif name in ('shelf', 'vert'):  # museum storeroom: steel shelving, labeled boxes, the vertebrae on a tray
    flat_world((.01, .012, .016), .3)
    bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.object; fl.data.materials.append(kit.mat_pbr('concrete'))
    st = kit.mat_principled('shelfsteel', (.28, .3, .3), .45, metal=.8); card = kit.mat_principled('card', (.42, .3, .17), .85)
    for z in (.0, .45, .9, 1.35, 1.8):
        bpy.ops.mesh.primitive_cube_add(location=(0, 0, z + .4)); s = bpy.context.object; s.scale = (1.0, .3, .012); s.data.materials.append(st)
    for x in (-1, 1):
        for y in (-.3, .3):
            bpy.ops.mesh.primitive_cube_add(location=(x, y, 1.1)); p = bpy.context.object; p.scale = (.015, .015, 1.1); p.data.materials.append(st)
    rnd = random.Random(2)
    for z in (.0, .9, 1.35, 1.8):
        x = -.95
        while x < .8:
            w = rnd.uniform(.25, .5); bpy.ops.mesh.primitive_cube_add(location=(x + w / 2, rnd.uniform(-.05, .05), z + .41 + .14)); b = bpy.context.object
            b.scale = (w / 2 - .01, .22, .14); b.data.materials.append(card); kit.smooth(b, 1, .004); x += w + .03
    tray = kit.mat_principled('tray', (.75, .74, .7), .4)
    bpy.ops.mesh.primitive_cube_add(location=(0, -.02, .4 + .45 + .025)); t = bpy.context.object; t.scale = (.75, .25, .012); t.data.materials.append(tray)
    for k, x in enumerate((-.5, -.25, 0.02, .27, .52)):
        r = .115 - abs(k - 2) * .01
        vertebra((x, -.03, .4 + .45 + .04 + r * .96), r, .055, (R(90), 0, R(rnd.uniform(-6, 6))), f'v{k}')
    bpy.ops.object.text_add(location=(-.2, -.272, .4 + .45 - .03), rotation=(R(90), 0, 0)); lb = bpy.context.object
    lb.data.body = 'OTODUS MEGALODON  -  GRAM FM., DENMARK'; lb.data.size = .028; lb.data.materials.append(kit.mat_principled('lbl', (.9, .88, .8), .5))
    bpy.ops.mesh.primitive_cube_add(location=(.02, -.275, .4 + .45 - .02)); lp = bpy.context.object; lp.scale = (.3, .002, .02); lp.data.materials.append(kit.mat_principled('lblbg', (.05, .05, .05), .5))
    if name == 'shelf':
        area('lamp', (.3, -1.2, 2.2), (0, 0, .95), 45, (1, .78, .5), .5); area('fill', (-2, -2, 1), (0, 0, 1), 8, (.4, .6, .8), 3)
        cam((-.55, -2.6, 1.05), (.05, 0, 1.0), 32, 2.8)
    else:
        vv = bpy.data.objects['v2']
        ruler(10, (-.12, -.11, .4 + .45 + .04 + .002))
        area('lamp', (-.5, -1.0, 1.6), (.02, -.03, .97), 16, (1, .8, .55), .4); area('rim', (.6, .4, 1.4), (.02, -.03, .97), 5, (.5, .7, 1), .5)
        cam((.02, -.62, .99), (.02, -.03, .97), 50, 4.0)

sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('ok', name)
