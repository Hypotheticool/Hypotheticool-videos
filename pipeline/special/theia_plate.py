"""What if a planet the size of Mars hit Earth? One Cycles still per plate (animated in 2D by theia_anim.py).
python3 theia_plate.py <plate> [res_scale] -> theia/plates/<plate>.png (+ <plate>.txt with projected 2D points, 0..1)
Real maps: Earth (Blue Marble-based), Moon (LRO), Mars (Solar System Scope, CC BY 4.0). The impactor ("Theia") has no known look:
a dark rocky world built from the lunar map, tinted brown -> labeled ILLUSTRATION in the video.
True relative sizes where shown together: Earth 6,371 km, Mars 3,390 km, Moon 1,737 km radius.
plates: contact (the hook: the impactor ploughing into Earth, molten splash), approach (impactor closing on Earth, wide),
  size (Earth, Mars, Moon in a row, to scale), ocean (Earth's Pacific close-up), molten (glowing molten Earth + debris disk),
  magma (surface of a magma ocean under a red sky), young (the young molten Earth and Theia closing in),
  earthmoon (real Earth and Moon), cut (Earth cutaway: mantle, core, two LLVP blobs under Africa and the Pacific), night (Moon over a dark ridge)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
PLATE = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/theia/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 32)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 4
R = math.radians; PTS = {}
RE, RM, RL = 1.0, 3390 / 6371, 1737 / 6371     # true radii, Earth = 1

def cam(loc, look, lens, fstop=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop: c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    c.data.clip_end = 5000; return c
def proj(c, p):
    bpy.context.view_layer.update(); v = world_to_camera_view(sc, c, Vector(p)); return round(v.x, 4), round(1 - v.y, 4)
def emit_mat(nm, col, k):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = k; L.new(e.outputs[0], o.inputs[0]); return m

def mat_impactor(nm='theia', heat=0.0):
    """dark brown rocky world from the lunar map (tinted), optional glowing leading face"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    uv = N.new('ShaderNodeTexCoord'); t = kit._img(N, 'moon.jpg', vec=uv.outputs['UV'], L=L)
    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 1.0
    L.new(t.outputs['Color'], mx.inputs[1]); mx.inputs[2].default_value = (.4, .27, .19, 1); L.new(mx.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .95
    bw = N.new('ShaderNodeRGBToBW'); L.new(t.outputs['Color'], bw.inputs[0]); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4
    L.new(bw.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if heat > 0:
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .25
        b.inputs['Emission Color'].default_value = (1, .35, .06, 1); ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = heat
        L.new(lw.outputs['Fresnel'], ms.inputs[0]); L.new(ms.outputs[0], b.inputs['Emission Strength'])
    L.new(b.outputs[0], o.inputs[0]); return m

def impactor(loc, r, heat=0.0, rot=(0, 0, 0)):
    s = kit._sphere(r); s.location = loc; s.rotation_euler = rot; s.data.materials.append(mat_impactor(heat=heat)); return s

def mat_molten(nm='molten', glow=6.0, crust=.6, scale=7.0, cover=0.0):
    """molten planet: glowing orange-yellow melt with drifting dark crust plates (voronoi), hot cracks between them"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5; nz.inputs['Detail'].default_value = 10
    L.new(tc.outputs['Object'], nz.inputs[0])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = scale
    vm = N.new('ShaderNodeVectorMath'); vm.operation = 'ADD'; L.new(tc.outputs['Object'], vm.inputs[0]); L.new(nz.outputs['Color'], vm.inputs[1]); vm.inputs[1].default_value = (0, 0, 0)
    L.new(vm.outputs[0], vo.inputs['Vector'])
    cr = N.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = .02; cr.inputs['From Max'].default_value = .09; L.new(vo.outputs['Distance'], cr.inputs['Value'])  # 0 at cracks, 1 on plates
    cv = N.new('ShaderNodeMapRange'); cv.inputs['From Min'].default_value = .45 - cover; cv.inputs['From Max'].default_value = .62 - cover; L.new(nz.outputs['Fac'], cv.inputs['Value'])   # where crust exists
    cm = N.new('ShaderNodeMath'); cm.operation = 'MULTIPLY'; L.new(cr.outputs[0], cm.inputs[0]); L.new(cv.outputs[0], cm.inputs[1])
    ck = N.new('ShaderNodeMath'); ck.operation = 'MULTIPLY'; ck.inputs[1].default_value = crust; L.new(cm.outputs[0], ck.inputs[0])
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(ck.outputs[0], inv.inputs[1])
    hot = N.new('ShaderNodeValToRGB'); hot.color_ramp.elements[0].color = (.9, .07, .004, 1); hot.color_ramp.elements[1].color = (1, .38, .05, 1); L.new(nz.outputs['Fac'], hot.inputs['Fac'])
    b.inputs['Base Color'].default_value = (.05, .03, .025, 1); b.inputs['Roughness'].default_value = .7
    L.new(hot.outputs[0], b.inputs['Emission Color'])
    es = N.new('ShaderNodeMath'); es.operation = 'MULTIPLY'; es.inputs[1].default_value = glow; L.new(inv.outputs[0], es.inputs[0]); L.new(es.outputs[0], b.inputs['Emission Strength'])
    L.new(b.outputs[0], o.inputs[0]); return m

def spray(origin, normal, n, rmin, rmax, spread, dist, seed=1, col=(1, .45, .1), k=14):
    """molten droplets thrown out of the impact site (emissive spheres in a cone around `normal`)"""
    rr = random.Random(seed); nrm = Vector(normal).normalized(); mats = [emit_mat(f'drop{i}', (1, .12 + .1 * i, .01 + .02 * i), k * (1 + i * .3)) for i in range(3)]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); proto = bpy.context.object; proto.location = (0, 0, -999)
    for i in range(n):
        d = (nrm + Vector((rr.gauss(0, spread), rr.gauss(0, spread), rr.gauss(0, spread)))).normalized()
        o = bpy.data.objects.new(f'dp{i}', proto.data.copy()); kit.link(o); o.data.materials.append(mats[i % 3])
        r = rr.uniform(rmin, rmax) * (1 - .5 * rr.random()); o.scale = (r, r, r * rr.uniform(1, 2.5))
        o.location = Vector(origin) + d * dist * rr.random() ** .7
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()

def disk(r0, r1, k=3.0, tilt=0.0, seed=2):
    """debris disk: glowing clumpy annulus of hot rock vapor + rubble"""
    ob = kit.link(kit.annulus('debris', r0, r1, 256, 32)); ob.rotation_euler = (R(tilt), 0, 0)
    m = bpy.data.materials.new('debrism'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5; nz.inputs['Detail'].default_value = 12; L.new(tc.outputs['Object'], nz.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
    rad = N.new('ShaderNodeMapRange'); rad.inputs['From Min'].default_value = r0; rad.inputs['From Max'].default_value = r1; L.new(ln.outputs['Value'], rad.inputs['Value'])
    fall = N.new('ShaderNodeFloatCurve') if False else N.new('ShaderNodeMath'); fall.operation = 'SINE'
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = math.pi; L.new(rad.outputs[0], mul.inputs[0]); L.new(mul.outputs[0], fall.inputs[0])
    den = N.new('ShaderNodeMapRange'); den.inputs['From Min'].default_value = .38; den.inputs['From Max'].default_value = .7; L.new(nz.outputs['Fac'], den.inputs['Value'])
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; L.new(den.outputs[0], a.inputs[0]); L.new(fall.outputs[0], a.inputs[1])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (1, .1, .01, 1); ramp.color_ramp.elements[1].color = (1, .42, .08, 1); L.new(rad.outputs[0], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = 0; ramp.color_ramp.elements[1].position = 1
    inv = N.new('ShaderNodeInvert'); L.new(rad.outputs[0], inv.inputs['Color']); L.new(inv.outputs[0], ramp.inputs['Fac'])
    e = N.new('ShaderNodeEmission'); L.new(ramp.outputs[0], e.inputs['Color']); e.inputs['Strength'].default_value = k
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); L.new(a.outputs[0], mx.inputs['Fac'])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); ob.data.materials.append(m)
    rr = random.Random(seed); proto = kit._sphere(1, 12, 6); proto.location = (0, 0, -999); rock = mat_impactor('rubble', heat=1)
    proto.data.materials.append(rock)
    for i in range(110):     # rubble clumps in the disk
        ang = rr.uniform(0, 2 * math.pi); rad_ = rr.uniform(r0 * 1.05, r1 * .95); s = rr.uniform(.003, .014) * (r1 - r0)
        o = bpy.data.objects.new(f'rb{i}', proto.data); kit.link(o); o.scale = (s, s * rr.uniform(.6, 1), s * rr.uniform(.5, 1))
        v = Matrix.Rotation(R(tilt), 4, 'X') @ Vector((rad_ * math.cos(ang), rad_ * math.sin(ang), rr.gauss(0, .01)))
        o.location = v
    return ob

def bisect_keep(ob, plane_co, plane_no):
    """cut a mesh object with a world-space plane, keep the side the normal points to, cap the hole"""
    bpy.context.view_layer.update(); mw = ob.matrix_world; inv = mw.inverted()
    co = inv @ Vector(plane_co); no = (inv.to_3x3().transposed().inverted() @ Vector(plane_no)) if False else (mw.to_3x3().transposed() @ Vector(plane_no)).normalized()
    bm = bmesh.new(); bm.from_mesh(ob.data)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
    cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if cut: bmesh.ops.holes_fill(bm, edges=cut, sides=0)
    bm.to_mesh(ob.data); bm.free()

# ============================================================== plates
if PLATE == 'contact':      # the hook: impactor ploughing into Earth, white-hot splash, extreme close
    sun = Vector((-.2, -.55, .8)).normalized(); kit.world(strength=.3); kit.sun_lamp(sun, 3.5)
    Re = 6.0; er, spin = kit.earth(Re, sun, tilt_deg=0, clouds=True, atmo=True, face_lon=-40)
    d = Vector((.55, -.35, .76)).normalized(); Ri = Re * RM
    imp = impactor(tuple(d * (Re + Ri * .55)), Ri, heat=4)
    cp = d * Re * 1.0
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32, location=tuple(cp)); g = bpy.context.object; g.scale = (2.3, 2.3, 1.0)
    g.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); g.data.materials.append(mat_molten('contactglow', glow=3, crust=.4, scale=4))
    li = bpy.data.lights.new('hot', 'POINT'); li.energy = 8e3; li.color = (1, .4, .1); li.shadow_soft_size = 2; kit.link(bpy.data.objects.new('h', li)).location = tuple(cp + d * 1.2)
    tang = d.cross(Vector((0, 0, 1))).normalized()
    spray(tuple(cp), tuple((d + tang * .9).normalized()), 260, .015, .1, .35, 7.0, seed=3, k=2.5)
    spray(tuple(cp), tuple((d - tang * .9).normalized()), 200, .015, .09, .35, 6.0, seed=5, k=2.5)
    kit.volume_cloud(tuple(cp + d * 1.0), (3.5, 3.5, 2.0), density=.25, kind='smoke')
    PTS['contact'] = tuple(cp); PTS['imp'] = tuple(imp.location)
    c = cam(tuple(cp + Vector((-3.2, -8.5, -2.2))), tuple(cp + Vector((0, 0, .8))), 30)
elif PLATE == 'approach':
    sun = Vector((1, -.35, .25)).normalized(); kit.world(strength=.45); kit.sun_lamp(sun, 4.0)
    er, spin = kit.earth(2.0, sun, tilt_deg=23.4, clouds=True, atmo=True, face_lon=-40)
    imp = impactor((2.5, .8, 2.9), 2.0 * RM, heat=0)
    PTS['earth'] = (0, 0, 0); PTS['imp'] = tuple(imp.location); PTS['eR'] = (2.0, 0, 0)
    c = cam((-1.6, -8.5, 1.0), (1.0, 2.0, .9), 30)
elif PLATE == 'size':
    sun = Vector((-.35, -1, .3)).normalized(); kit.world(strength=.35); kit.sun_lamp(sun, 4.5)
    er, spin = kit.earth(RE, sun, tilt_deg=23.4, clouds=True, atmo=True, face_lon=-60); er.location = (0, 0, 1.3)
    mr, ms, mm = kit.planet('mars', RM, 25.2, face_lon=-60); mr.location = (-.22, 0, -.55)
    lr = kit.moon(RL); lr.location = (.62, 0, -1.25)
    PTS['earth'] = (0, 0, 1.3); PTS['mars'] = (-.22, 0, -.55); PTS['moon'] = (.62, 0, -1.25)
    PTS['eTop'] = (0, 0, 2.3); PTS['mTop'] = (-.22, 0, -.55 + RM); PTS['lTop'] = (.62, 0, -1.25 + RL)
    PTS['eL'] = (-1, 0, 1.3); PTS['eR'] = (1, 0, 1.3); PTS['mL'] = (-.22 - RM, 0, -.55); PTS['mR'] = (-.22 + RM, 0, -.55)
    PTS['lL'] = (.62 - RL, 0, -1.25); PTS['lR'] = (.62 + RL, 0, -1.25)
    c = cam((0, -21, .4), (0, 0, .4), 128)
elif PLATE == 'ocean':
    sun = Vector((.9, -.6, .35)).normalized(); kit.world(strength=.35); kit.sun_lamp(sun, 4.0)
    er, spin = kit.earth(2.0, sun, tilt_deg=0, clouds=True, atmo=True, face_lon=-150)
    PTS['center'] = (0, 0, 0); PTS['top'] = (0, 0, 2.0); PTS['right'] = (2.0, 0, 0)
    c = cam((0, -6.2, .9), (0, 0, .25), 38)
elif PLATE == 'molten':     # molten Earth + debris disk (after the impact)
    kit.world(strength=.3); kit.sun_lamp(Vector((1, -.4, .3)).normalized(), 1.5)
    s = kit._sphere(1.0); s.data.materials.append(mat_molten('m1', glow=1.0, crust=.85))
    a = kit._sphere(1.04, 96, 48); a.data.materials.append(emit_mat('haze', (1, .35, .1), .0)); a.hide_render = True
    disk(1.35, 4.2, k=.8, tilt=0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1); mn = bpy.context.object; mn.scale = (.17, .17, .17); mn.location = (3.0, 1.2, 0)
    mn.data.materials.append(mat_molten('m2', glow=1.2, crust=.85, scale=5)); [setattr(p, 'use_smooth', True) for p in mn.data.polygons]
    PTS['center'] = (0, 0, 0); PTS['right'] = (1, 0, 0); PTS['moonlet'] = (3.0, 1.2, 0); PTS['diskR'] = (4.2, 0, 0)
    c = cam((-1.2, -7.4, 2.9), (.5, .2, -.2), 30)
elif PLATE == 'magma':
    w = bpy.data.worlds.new('sky'); sc.world = w; nt, N, L = kit.nodes(w); o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .5; mr.inputs['From Max'].default_value = .62; L.new(sep.outputs['Z'], mr.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (.32, .045, .008, 1); mx.inputs[2].default_value = (.015, .004, .004, 1)
    L.new(mx.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = .7; L.new(bg.outputs[0], o.inputs['Surface'])
    ter = kit.terrain(size=60, height=1.2, scale=4, kind='lava', seed=8, res=8); ter.data.materials.clear(); ter.data.materials.append(mat_molten('ground', glow=1.0, crust=.95, scale=2.2, cover=.25))
    for k, (x, y) in enumerate([(-6, 12), (5, 16), (0, 24), (-12, 26), (10, 9)]):
        li = bpy.data.lights.new(f'g{k}', 'POINT'); li.energy = 3e4; li.color = (1, .4, .1); li.shadow_soft_size = 4
        kit.link(bpy.data.objects.new(f'g{k}', li)).location = (x, y, 1.5)
    kit.volume_cloud((0, 22, 6), (40, 14, 4), density=.05, kind='smoke')
    PTS['horizon'] = (0, 40, 1)
    c = cam((0, -5, 1.7), (0, 25, 1.2), 24)
elif PLATE == 'young':      # Theia closing on the young Earth (no oceans yet; dark, partly molten crust)
    sun = Vector((.9, -.45, .3)).normalized(); kit.world(strength=.45); kit.sun_lamp(sun, 4.0)
    s = kit._sphere(2.0); s.data.materials.append(mat_molten('young', glow=.9, crust=.97, scale=6, cover=.5))
    imp = impactor((-2.5, .3, 2.4), 2.0 * RM * 1.0, heat=0)
    PTS['earth'] = (0, 0, 0); PTS['imp'] = (-2.5, .3, 2.4)
    c = cam((2.2, -8.0, -.6), (-.7, 1.0, .9), 30)
elif PLATE == 'earthmoon':
    sun = Vector((1, -.5, .25)).normalized(); kit.world(strength=.45); kit.sun_lamp(sun, 4.0)
    er, spin = kit.earth(1.6, sun, tilt_deg=23.4, clouds=True, atmo=True, face_lon=15); er.location = (-.6, 3.0, -.9)
    lr = kit.moon(1.6 * RL * 1.0); lr.location = (.75, -1.6, .95)
    PTS['earth'] = (-.6, 3.0, -.9); PTS['moon'] = (.75, -1.6, .95)
    c = cam((0, -9.5, .3), (.1, 0, .1), 48)
elif PLATE == 'cut':        # Earth cutaway through Africa (lon 15) and the Pacific (lon -165): the two LLVP "blobs" on the core
    sun = Vector((-1, -.7, .6)).normalized(); kit.world(strength=.3); kit.sun_lamp(sun, 3.0)
    er, spin = kit.earth(1.0, sun, tilt_deg=0, clouds=False, atmo=False, face_lon=-75)    # lon 15 -> +X, lon -165 -> -X
    eob = [o for o in bpy.data.objects if o.name == 'earth'][0]; bisect_keep(eob, (0, 0, 0), (0, 1, 0))
    def layer(nm, r, col, k):
        o = kit._sphere(r, 128, 64); o.name = nm; m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); out = N.new('ShaderNodeOutputMaterial')
        b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = .6
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = k
        tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 12; L.new(tc.outputs['Object'], nz.inputs[0])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .3; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
        L.new(b.outputs[0], out.inputs[0]); o.data.materials.append(m); bisect_keep(o, (0, -.002 * (2 - r), 0), (0, 1, 0)); return o
    layer('mantle', .975, (.45, .1, .03), .25); layer('outercore', 3480 / 6371, (.95, .33, .03), .8); layer('innercore', 1220 / 6371, (1, .62, .15), 1.4)
    blobm = bpy.data.materials.new('blob'); nt, N, L = kit.nodes(blobm); out = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (.35, .01, .12, 1); b.inputs['Emission Color'].default_value = (.7, .01, .22, 1); b.inputs['Emission Strength'].default_value = .5
    L.new(b.outputs[0], out.inputs[0])
    for nm, sgn in (('africa', 1), ('pacific', -1)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32); bl = bpy.context.object; bl.name = 'blob_' + nm
        bl.scale = (.17, .2, .3); bl.location = (sgn * (.546 + .09), -.003, .05 * sgn); bl.rotation_euler = (0, R(-90 * sgn + 10), 0)
        tx = bpy.data.textures.new('bt' + nm, 'CLOUDS'); tx.noise_scale = .35; dm = bl.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = .25
        bpy.context.view_layer.objects.active = bl; bpy.ops.object.modifier_apply(modifier='d'); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        bl.data.materials.append(blobm); [setattr(p, 'use_smooth', True) for p in bl.data.polygons]; bisect_keep(bl, (0, -.0026, 0), (0, 1, 0))
        PTS[nm] = (sgn * .64, -.01, .05 * sgn)
    PTS['center'] = (0, 0, 0); PTS['core'] = (0, -.01, -.42); PTS['africaSurf'] = (1, 0, 0); PTS['pacificSurf'] = (-1, 0, 0); PTS['top'] = (0, 0, 1)
    c = cam((-2.6, -3.4, 1.4), (-.05, .2, 0), 40)
elif PLATE == 'night':
    w = bpy.data.worlds.new('nsky'); sc.world = w; nt, N, L = kit.nodes(w); o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .48; mr.inputs['From Max'].default_value = .62; L.new(sep.outputs['Z'], mr.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (.012, .022, .045, 1); mx.inputs[2].default_value = (.002, .004, .01, 1)
    L.new(mx.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0; L.new(bg.outputs[0], o.inputs['Surface'])
    lr = kit.moon(15.0); lr.location = (6, 260, 52)
    kit.sun_lamp(Vector((-.3, -1, .25)).normalized(), 3.0)
    moonlight = kit.sun_lamp(Vector((0, -1, .35)).normalized(), .25, (.6, .7, 1))
    ter = kit.terrain(size=120, height=4.5, scale=3, kind='rock', seed=12, res=8); ter.location = (0, 60, -1.5); ter.data.materials.clear(); ter.data.materials.append(kit.mat_principled('dark', (.003, .0035, .005), .9))
    rr = random.Random(4); bark = kit.mat_principled('pine', (.01, .015, .012), .8)
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=.9, depth=4.5); cone = bpy.context.object; cone.data.materials.append(bark); cone.location = (0, 0, -100)
    for k in range(240):
        x = rr.uniform(-40, 40); y = rr.uniform(25, 80); s_ = rr.uniform(.6, 1.4)
        t = bpy.data.objects.new(f'p{k}', cone.data); kit.link(t); t.location = (x, y, 1.2 + 2 * s_); t.scale = (s_, s_, s_)
    PTS['moon'] = (6, 260, 52)
    c = cam((0, -4, 1.0), (1.4, 100, 18), 62)
else: sys.exit('unknown plate ' + PLATE)

if PTS:
    with open(f'{OUT}/{PLATE}.txt', 'w') as f:
        for k, p in PTS.items(): x, y = proj(c, p); f.write(f'{k} {x} {y}\n')
sc.render.filepath = f'{OUT}/{PLATE}.png'; bpy.ops.render.render(write_still=True); print('ok', PLATE)
