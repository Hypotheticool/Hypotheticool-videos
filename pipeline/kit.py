"""Hypotheticool 3D kit (Blender/Cycles): world, black hole, astronaut, lights, camera helpers."""
import bpy, math, bmesh
from mathutils import Vector

def reset(res=(720, 1280), fps=24, samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.fps = fps
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2
    sc.cycles.use_adaptive_sampling = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.film_transparent = False
    return sc

def nodes(mat):
    mat.use_nodes = True; nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return nt, nt.nodes, nt.links

# ------------------------------------------------------------------ world: stars + faint nebula
def world_procedural():
    sc = bpy.context.scene; w = bpy.data.worlds.new('space'); sc.world = w
    nt, N, L = nodes(w)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground')
    tc = N.new('ShaderNodeTexCoord')
    vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 420
    L.new(tc.outputs['Generated'], vor.inputs['Vector'])
    st = N.new('ShaderNodeMapRange'); st.inputs['From Min'].default_value = 0.0; st.inputs['From Max'].default_value = 0.035
    st.inputs['To Min'].default_value = 18.0; st.inputs['To Max'].default_value = 0.0; st.clamp = True
    L.new(vor.outputs['Distance'], st.inputs['Value'])
    vor2 = N.new('ShaderNodeTexVoronoi'); vor2.inputs['Scale'].default_value = 90
    L.new(tc.outputs['Generated'], vor2.inputs['Vector'])
    st2 = N.new('ShaderNodeMapRange'); st2.inputs['From Min'].default_value = 0.0; st2.inputs['From Max'].default_value = 0.02
    st2.inputs['To Min'].default_value = 14.0; st2.inputs['To Max'].default_value = 0.0; st2.clamp = True
    L.new(vor2.outputs['Distance'], st2.inputs['Value'])
    gate = N.new('ShaderNodeMath'); gate.operation = 'GREATER_THAN'; gate.inputs[1].default_value = 0.93
    L.new(vor2.outputs['Color'], gate.inputs[0])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(st2.outputs[0], m2.inputs[0]); L.new(gate.outputs[0], m2.inputs[1])
    stars = N.new('ShaderNodeMath'); stars.operation = 'ADD'; L.new(st.outputs[0], stars.inputs[0]); L.new(m2.outputs[0], stars.inputs[1])
    neb = N.new('ShaderNodeTexNoise'); neb.inputs['Scale'].default_value = 2.2; neb.inputs['Detail'].default_value = 8
    L.new(tc.outputs['Generated'], neb.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); r = ramp.color_ramp
    r.elements[0].position = .45; r.elements[0].color = (0.002, 0.002, 0.008, 1)
    r.elements[1].position = .75; r.elements[1].color = (0.09, 0.02, 0.16, 1)
    e = r.elements.new(.62); e.color = (0.01, 0.02, 0.06, 1)
    L.new(neb.outputs['Fac'], ramp.inputs['Fac'])
    starcol = N.new('ShaderNodeMixRGB'); starcol.blend_type = 'ADD'; starcol.inputs['Fac'].default_value = 1
    L.new(ramp.outputs['Color'], starcol.inputs[1])
    sv = N.new('ShaderNodeCombineColor'); [L.new(stars.outputs[0], sv.inputs[i]) for i in range(3)]
    L.new(sv.outputs[0], starcol.inputs[2])
    L.new(starcol.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
    L.new(bg.outputs[0], out.inputs['Surface'])

# ------------------------------------------------------------------ materials
def mat_principled(name, color, rough=.4, metal=0.0, coat=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_str
    return m

def mat_emit(name, color, strength):
    m = bpy.data.materials.new(name); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    L.new(e.outputs[0], o.inputs[0]); return m

def mat_disk(name='disk', strength=4.0, r_in=1.35, r_out=4.2, R=1.0):
    """accretion disk: polar streaks, white-hot inside -> orange -> red outside, alpha falloff"""
    m = bpy.data.materials.new(name); nt, N, L = nodes(m)
    m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    vl0 = N.new('ShaderNodeVectorMath'); vl0.operation = 'LENGTH'; L.new(tc.outputs['Object'], vl0.inputs[0])
    vl = N.new('ShaderNodeMath'); vl.operation = 'DIVIDE'; vl.inputs[1].default_value = R; L.new(vl0.outputs['Value'], vl.inputs[0])
    ang = N.new('ShaderNodeMath'); ang.operation = 'ARCTAN2'; L.new(sep.outputs['Y'], ang.inputs[0]); L.new(sep.outputs['X'], ang.inputs[1])
    comb = N.new('ShaderNodeCombineXYZ')
    rs = N.new('ShaderNodeMath'); rs.operation = 'MULTIPLY'; rs.inputs[1].default_value = 9.0; L.new(vl.outputs[0], rs.inputs[0])
    an = N.new('ShaderNodeMath'); an.operation = 'MULTIPLY'; an.inputs[1].default_value = 1.2; L.new(ang.outputs[0], an.inputs[0])
    L.new(rs.outputs[0], comb.inputs['X']); L.new(an.outputs[0], comb.inputs['Y'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = .62
    L.new(comb.outputs[0], nz.inputs['Vector'])
    # radial profile
    rr = N.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = r_in; rr.inputs['From Max'].default_value = r_out
    L.new(vl.outputs[0], rr.inputs['Value'])
    cr = N.new('ShaderNodeValToRGB'); c = cr.color_ramp
    c.elements[0].position = 0; c.elements[0].color = (1.0, 0.8, 0.45, 1)
    c.elements[1].position = 1; c.elements[1].color = (0.35, 0.04, 0.0, 1)
    e = c.elements.new(.25); e.color = (1.0, 0.35, 0.04, 1)
    L.new(rr.outputs[0], cr.inputs['Fac'])
    fall = N.new('ShaderNodeValToRGB'); f = fall.color_ramp
    f.elements[0].position = 0; f.elements[0].color = (0, 0, 0, 1)
    f.elements[1].position = 1; f.elements[1].color = (0, 0, 0, 1)
    e1 = f.elements.new(.04); e1.color = (1, 1, 1, 1); e2 = f.elements.new(.35); e2.color = (.55, .55, .55, 1)
    L.new(rr.outputs[0], fall.inputs['Fac'])
    tex = N.new('ShaderNodeMath'); tex.operation = 'POWER'; tex.inputs[1].default_value = 2.2; L.new(nz.outputs['Fac'], tex.inputs[0])
    tx2 = N.new('ShaderNodeMath'); tx2.operation = 'MULTIPLY'; tx2.inputs[1].default_value = 3.0; L.new(tex.outputs[0], tx2.inputs[0])
    amt = N.new('ShaderNodeMath'); amt.operation = 'MULTIPLY'; L.new(tx2.outputs[0], amt.inputs[0]); L.new(fall.outputs['Color'], amt.inputs[1])
    em = N.new('ShaderNodeEmission'); L.new(cr.outputs['Color'], em.inputs['Color'])
    st = N.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = strength; L.new(amt.outputs[0], st.inputs[0])
    L.new(st.outputs[0], em.inputs['Strength'])
    tr = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    cl = N.new('ShaderNodeMath'); cl.operation = 'MINIMUM'; cl.inputs[1].default_value = 1.0; L.new(amt.outputs[0], cl.inputs[0])
    L.new(cl.outputs[0], mix.inputs['Fac']); L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], o.inputs[0])
    return m

# ------------------------------------------------------------------ objects
def link(obj, parent=None):
    if obj.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(obj)
    if parent: obj.parent = parent
    return obj

def smooth(obj, sub=2, bevel=0.0):
    if bevel:
        b = obj.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 4
    s = obj.modifiers.new('sub', 'SUBSURF'); s.levels = sub; s.render_levels = sub
    for p in obj.data.polygons: p.use_smooth = True
    return obj

def annulus(name, r0, r1, seg=256, rings=24):
    mesh = bpy.data.meshes.new(name); bm = bmesh.new()
    verts = [[bm.verts.new((math.cos(2 * math.pi * i / seg) * (r0 + (r1 - r0) * j / rings),
                             math.sin(2 * math.pi * i / seg) * (r0 + (r1 - r0) * j / rings), 0)) for i in range(seg)] for j in range(rings + 1)]
    for j in range(rings):
        for i in range(seg):
            bm.faces.new((verts[j][i], verts[j][(i + 1) % seg], verts[j + 1][(i + 1) % seg], verts[j + 1][i]))
    bm.to_mesh(mesh); bm.free(); return bpy.data.objects.new(name, mesh)

def black_hole(loc=(0, 0, 0), R=1.0, cam=None, tilt_deg=8):
    root = bpy.data.objects.new('BH', None); link(root); root.location = loc
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=96, ring_count=48); s = bpy.context.object
    s.data.materials.append(mat_emit('void', (0, 0, 0), 0.0)); smooth(s, 1); s.parent = root
    disk = link(annulus('disk', R * 1.35, R * 4.4), root); disk.data.materials.append(mat_disk(R=R))
    disk.rotation_euler = (math.radians(tilt_deg), 0, 0)
    # lensed image of the disk's far side: a ring standing up behind the hole, always facing the camera
    halo_root = bpy.data.objects.new('halo_root', None); link(halo_root, root)
    halo = link(annulus('halo', R * 1.04, R * 1.5, 256, 16), halo_root); halo.data.materials.append(mat_disk('halo_m', 3.5, r_in=1.04, r_out=1.9, R=R))
    halo.rotation_euler = (math.radians(90), 0, 0); halo.location = (0, R * 0.25, 0)
    halo.scale = (1.0, 1, 1.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=R * 1.03, minor_radius=R * .005, major_segments=192, minor_segments=8)
    ring = bpy.context.object; ring.data.materials.append(mat_emit('photon', (1, .6, .3), 5)); ring.parent = halo_root
    ring.rotation_euler = (math.radians(90), 0, 0)
    if cam:
        c = halo_root.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_NEGATIVE_Y'; c.up_axis = 'UP_Z'
    # warm light the disk casts on nearby things
    li = bpy.data.lights.new('diskglow', 'POINT'); li.energy = 3500 * R * R; li.color = (1, .55, .2); li.shadow_soft_size = R * 2
    link(bpy.data.objects.new('diskglow', li), root)
    return root, disk

def astronaut(name='astro'):
    root = bpy.data.objects.new(name, None); link(root)
    white = mat_principled('suit', (.88, .89, .93), rough=.45, coat=.3)
    grey = mat_principled('suitgrey', (.35, .37, .45), rough=.5)
    visor = mat_principled('visor', (1, .62, .18), rough=.08, metal=1)
    dark = mat_principled('dark', (.04, .05, .09), rough=.35)
    def add(obj, mat, sub=2, bev=0):
        obj.data.materials.append(mat); smooth(obj, sub, bev); obj.parent = root; return obj
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); t = bpy.context.object; t.scale = (.7, .5, .68); add(t, white, 2, .2)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .36, .08)); b = bpy.context.object; b.scale = (.6, .28, .66); add(b, grey, 2, .1)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.25, .05)); p = bpy.context.object; p.scale = (.34, .06, .2); add(p, dark, 1, .03)
    for i, col in enumerate([(1, .2, .25), (1, .8, .1), (.2, 1, .5)]):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(-.09 + i * .09, -.29, .08)); bt = bpy.context.object
        bt.data.materials.append(mat_emit(f'btn{i}', col, 12)); bt.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.43, location=(0, 0, .74), segments=64, ring_count=32); h = bpy.context.object; add(h, white, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.3, location=(0, -.27, .77), segments=64, ring_count=32); v = bpy.context.object
    v.scale = (1.12, .55, .82); add(v, visor, 1)
    bpy.ops.mesh.primitive_torus_add(major_radius=.4, minor_radius=.05, location=(0, 0, .36)); nk = bpy.context.object; add(nk, grey, 1)
    limbs = {}
    for side in (-1, 1):
        sh = bpy.data.objects.new(f'arm{side}', None); link(sh, root); sh.location = (side * .44, 0, .24)
        bpy.ops.mesh.primitive_cylinder_add(radius=.14, depth=.52, location=(0, 0, -.26)); a = bpy.context.object
        a.data.materials.append(white); smooth(a, 2, .05); a.parent = sh
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.15, location=(0, 0, -.56)); g = bpy.context.object; g.data.materials.append(grey); smooth(g, 1); g.parent = sh
        sh.rotation_euler = (0, -side * math.radians(32), 0); limbs[f'arm{side}'] = sh
        hp = bpy.data.objects.new(f'leg{side}', None); link(hp, root); hp.location = (side * .2, 0, -.36)
        bpy.ops.mesh.primitive_cylinder_add(radius=.17, depth=.44, location=(0, 0, -.22)); l = bpy.context.object
        l.data.materials.append(white); smooth(l, 2, .05); l.parent = hp
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.05, -.5)); bo = bpy.context.object; bo.scale = (.32, .42, .18)
        bo.data.materials.append(grey); smooth(bo, 2, .06); bo.parent = hp
        hp.rotation_euler = (0, -side * math.radians(7), 0); limbs[f'leg{side}'] = hp
    return root, limbs

def camera(loc, look_at, lens=32, dof=None):
    cam = bpy.data.cameras.new('cam'); cam.lens = lens
    co = link(bpy.data.objects.new('cam', cam)); co.location = loc
    tgt = link(bpy.data.objects.new('cam_tgt', None)); tgt.location = look_at
    c = co.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    if dof:
        cam.dof.use_dof = True; cam.dof.focus_object = dof[0]; cam.dof.aperture_fstop = dof[1]
    bpy.context.scene.camera = co
    return co, tgt

def key(obj, frame, **kw):
    for k, v in kw.items():
        setattr(obj, k, v); obj.keyframe_insert(data_path=k, frame=frame)

def rim_lights(target=(0, 0, 0)):
    for name, loc, col, en in [('rim_blue', (-4, 3, 3), (.4, .6, 1), 600), ('fill', (3, -5, 2), (.8, .85, 1), 120)]:
        li = bpy.data.lights.new(name, 'AREA'); li.energy = en; li.color = col; li.size = 3
        o = link(bpy.data.objects.new(name, li)); o.location = loc
        c = o.constraints.new('TRACK_TO'); t = bpy.data.objects.new(name + '_t', None); link(t); t.location = target
        c.target = t; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'

# ------------------------------------------------------------------ planets
def _noise(N, L, vec, scale, detail=8, rough=.55):
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    nz.inputs['Roughness'].default_value = rough; L.new(vec, nz.inputs['Vector']); return nz

def mat_earth(sun_dir=(1, 0, 0)):
    """procedural Earth: oceans, continents, ice caps (animatable), city lights on the night side, warmth tint (animatable)"""
    m = bpy.data.materials.new('earth'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); bs = N.new('ShaderNodeBsdfPrincipled')
    land_n = _noise(N, L, tc.outputs['Object'], 1.25, 7, .58)
    landm = N.new('ShaderNodeMapRange'); landm.inputs['From Min'].default_value = .52; landm.inputs['From Max'].default_value = .54
    L.new(land_n.outputs['Fac'], landm.inputs['Value'])
    lc = N.new('ShaderNodeValToRGB'); r = lc.color_ramp
    r.elements[0].position = .5; r.elements[0].color = (.05, .16, .03, 1); r.elements[1].position = .68; r.elements[1].color = (.42, .3, .14, 1)
    e = r.elements.new(.58); e.color = (.12, .24, .05, 1)
    L.new(land_n.outputs['Fac'], lc.inputs['Fac'])
    oc = N.new('ShaderNodeValToRGB'); r2 = oc.color_ramp
    r2.elements[0].position = .35; r2.elements[0].color = (.003, .02, .09, 1); r2.elements[1].position = .53; r2.elements[1].color = (.01, .09, .22, 1)
    L.new(land_n.outputs['Fac'], oc.inputs['Fac'])
    warm = N.new('ShaderNodeMixRGB'); warm.name = 'warm'; warm.blend_type = 'MIX'; warm.inputs['Fac'].default_value = 0.0
    L.new(lc.outputs['Color'], warm.inputs[1]); warm.inputs[2].default_value = (.55, .22, .05, 1)
    surf = N.new('ShaderNodeMixRGB'); L.new(landm.outputs[0], surf.inputs['Fac']); L.new(oc.outputs['Color'], surf.inputs[1]); L.new(warm.outputs[0], surf.inputs[2])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    zc = N.new('ShaderNodeMath'); zc.operation = 'SUBTRACT'; zc.inputs[1].default_value = .5; L.new(sep.outputs['Z'], zc.inputs[0])
    za = N.new('ShaderNodeMath'); za.operation = 'ABSOLUTE'; L.new(zc.outputs[0], za.inputs[0])
    wob = _noise(N, L, tc.outputs['Object'], 4, 4)
    wb = N.new('ShaderNodeMath'); wb.operation = 'MULTIPLY_ADD'; wb.inputs[1].default_value = .06; L.new(wob.outputs['Fac'], wb.inputs[0]); L.new(za.outputs[0], wb.inputs[2])
    ice = N.new('ShaderNodeMath'); ice.name = 'ice'; ice.operation = 'GREATER_THAN'; ice.inputs[1].default_value = .43
    L.new(wb.outputs[0], ice.inputs[0])
    withice = N.new('ShaderNodeMixRGB'); L.new(ice.outputs[0], withice.inputs['Fac']); L.new(surf.outputs[0], withice.inputs[1]); withice.inputs[2].default_value = (.85, .9, .95, 1)
    L.new(withice.outputs[0], bs.inputs['Base Color'])
    rough = N.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = .25; rough.inputs['To Max'].default_value = .85
    L.new(landm.outputs[0], rough.inputs['Value']); L.new(rough.outputs[0], bs.inputs['Roughness'])
    # night-side city lights
    geo = N.new('ShaderNodeNewGeometry'); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    L.new(geo.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = sun_dir
    night = N.new('ShaderNodeMapRange'); night.inputs['From Min'].default_value = 0.05; night.inputs['From Max'].default_value = -0.2
    L.new(dot.outputs['Value'], night.inputs['Value'])
    city = _noise(N, L, tc.outputs['Object'], 38, 2)
    cm = N.new('ShaderNodeMapRange'); cm.inputs['From Min'].default_value = .6; cm.inputs['From Max'].default_value = .72; L.new(city.outputs['Fac'], cm.inputs['Value'])
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(cm.outputs[0], m1.inputs[0]); L.new(landm.outputs[0], m1.inputs[1])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(m1.outputs[0], m2.inputs[0]); L.new(night.outputs[0], m2.inputs[1])
    m3 = N.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 3.0; L.new(m2.outputs[0], m3.inputs[0])
    bs.inputs['Emission Color'].default_value = (1, .7, .35, 1); L.new(m3.outputs[0], bs.inputs['Emission Strength'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def mat_clouds():
    m = bpy.data.materials.new('clouds'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord')
    nz = _noise(N, L, tc.outputs['Object'], 3.2, 6, .6)
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .6; mr.inputs['From Max'].default_value = .74; L.new(nz.outputs['Fac'], mr.inputs['Value'])
    d = N.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (1, 1, 1, 1); tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(mr.outputs[0], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(d.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); return m

def mat_atmo(color=(.25, .55, 1), strength=1.4):
    m = bpy.data.materials.new('atmo'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .2
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; L.new(lw.outputs['Facing'], pw.inputs[0])
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(pw.outputs[0], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); return m

def earth_procedural(R=2.0, sun_dir=(1, 0, 0), tilt_deg=23.4, axis=False, clouds=True, atmo=True):
    """returns (tilt_root, spin) ; animate spin.rotation_euler.z for rotation, tilt_root.rotation_euler.y for tilt"""
    root = link(bpy.data.objects.new('earth_tilt', None)); root.rotation_euler = (0, math.radians(tilt_deg), 0)
    spin = link(bpy.data.objects.new('earth_spin', None), root)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=128, ring_count=64); e = bpy.context.object
    e.data.materials.append(mat_earth(sun_dir)); smooth(e, 0); e.parent = spin
    if clouds:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R * 1.015, segments=96, ring_count=48); c = bpy.context.object
        c.data.materials.append(mat_clouds()); smooth(c, 0); c.parent = spin; c.rotation_euler = (0, 0, .7)
    for ob in [o for o in spin.children]:          # keep feature sizes the same for any planet radius
        for n in ob.active_material.node_tree.nodes:
            if n.type == 'TEX_NOISE': n.inputs['Scale'].default_value *= 2.0 / R
    if atmo:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R * 1.05, segments=96, ring_count=48); a = bpy.context.object
        a.data.materials.append(mat_atmo()); smooth(a, 0); a.parent = root
    if axis:
        bpy.ops.mesh.primitive_cylinder_add(radius=R * .018, depth=R * 3.2); ax = bpy.context.object
        ax.data.materials.append(mat_emit('axis', (1, .9, .5), 6)); ax.parent = root
    return root, spin

def moon_procedural(R=.55):
    m = bpy.data.materials.new('moon'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); bs = N.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = .95
    mar = _noise(N, L, tc.outputs['Object'], 1.6, 6)
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .45; cr.color_ramp.elements[0].color = (.1, .1, .11, 1)
    cr.color_ramp.elements[1].position = .6; cr.color_ramp.elements[1].color = (.36, .36, .35, 1); L.new(mar.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], bs.inputs['Base Color'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 9; L.new(tc.outputs['Object'], vo.inputs['Vector'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .5; L.new(vo.outputs['Distance'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=96, ring_count=48); mo = bpy.context.object
    mo.data.materials.append(m); smooth(mo, 0); return mo

def sun_lamp(direction=(1, 0, 0), energy=4.0, color=(1, .96, .9)):
    li = bpy.data.lights.new('sun', 'SUN'); li.energy = energy; li.color = color; li.angle = math.radians(1.5)
    o = link(bpy.data.objects.new('sun', li))
    o.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler() if False else (Vector((0, 0, 0)) - Vector(direction)).to_track_quat('-Z', 'Y').to_euler()
    return o


# ------------------------------------------------------------------ spacecraft
def mat_panel(name='solarcell', color=(.05, .1, .35)):
    m = bpy.data.materials.new(name); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled'); tc = N.new('ShaderNodeTexCoord')
    br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 6; br.inputs['Mortar Size'].default_value = .02
    br.inputs['Color1'].default_value = (*color, 1); br.inputs['Color2'].default_value = tuple(c * 1.4 for c in color) + (1,)
    br.inputs['Mortar'].default_value = (.7, .7, .75, 1)
    L.new(tc.outputs['UV'], br.inputs['Vector']); L.new(br.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Metallic'].default_value = .3; bs.inputs['Roughness'].default_value = .3
    L.new(bs.outputs[0], o.inputs[0]); return m

def mat_foil(name='foil', color=(.85, .86, .88), rough=.3):
    m = bpy.data.materials.new(name); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled'); tc = N.new('ShaderNodeTexCoord')
    bs.inputs['Base Color'].default_value = (*color, 1); bs.inputs['Metallic'].default_value = .55; bs.inputs['Roughness'].default_value = rough
    nz = _noise(N, L, tc.outputs['Object'], 9, 3); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal']); L.new(bs.outputs[0], o.inputs[0]); return m

def hubble_procedural(name='hubble'):
    """Hubble-like telescope along +X, ~3.3 units long (1 unit ~ 4 m). Returns root; parts dict for animation."""
    root = link(bpy.data.objects.new(name, None)); parts = {}
    foil, white, dark = mat_foil('hst_foil'), mat_principled('hst_white', (.82, .83, .85), .55), mat_principled('hst_dark', (.03, .03, .04), .4)
    def add(o, m, sub=1, bev=0): o.data.materials.append(m); smooth(o, sub, bev); o.parent = root; return o
    bpy.ops.mesh.primitive_cylinder_add(radius=.56, depth=1.25, location=(-1.0, 0, 0), rotation=(0, math.radians(90), 0), vertices=48)
    add(bpy.context.object, foil, 1, .03)
    bpy.ops.mesh.primitive_cylinder_add(radius=.5, depth=2.05, location=(.62, 0, 0), rotation=(0, math.radians(90), 0), vertices=48)
    add(bpy.context.object, white, 1, .02)
    for x in (-.4, .3, 1.0):
        bpy.ops.mesh.primitive_torus_add(major_radius=.5, minor_radius=.015, location=(x, 0, 0), rotation=(0, math.radians(90), 0)); add(bpy.context.object, dark, 0)
    bpy.ops.mesh.primitive_cylinder_add(radius=.47, depth=.04, location=(1.65, 0, 0), rotation=(0, math.radians(90), 0), vertices=48)
    add(bpy.context.object, dark, 0)
    door = link(bpy.data.objects.new('door_hinge', None), root); door.location = (1.66, 0, .5)
    bpy.ops.mesh.primitive_cylinder_add(radius=.5, depth=.04, location=(0, 0, -.5), rotation=(0, math.radians(90), 0), vertices=48)
    d = bpy.context.object; d.data.materials.append(foil); d.parent = door; door.rotation_euler = (0, math.radians(-100), 0)
    panel = mat_panel('hst_cells', (.1, .2, .62))
    for side in (1, -1):
        boom = link(bpy.data.objects.new(f'array{side}', None), root); boom.location = (-.9, side * .58, 0)
        bpy.ops.mesh.primitive_cylinder_add(radius=.025, depth=.35, location=(0, side * .17, 0), rotation=(math.radians(90), 0, 0)); bm = bpy.context.object; bm.data.materials.append(foil); bm.parent = boom
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, side * 1.25, 0)); p = bpy.context.object
        p.scale = (.65, 1.8, 1); p.data.materials.append(panel); p.parent = boom
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, side * 1.25, -.008)); fr = bpy.context.object; fr.scale = (.68, 1.83, .012)
        fr.data.materials.append(dark); fr.parent = boom
        boom.rotation_euler = (0, math.radians(65), 0); parts[f'array{side}'] = boom
    for z in (1, -1):
        bpy.ops.mesh.primitive_cylinder_add(radius=.02, depth=.6, location=(.1, 0, z * .78)); add(bpy.context.object, foil, 0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.22, location=(.1, 0, z * 1.1), segments=24, ring_count=12); dish = bpy.context.object
        dish.scale = (1, 1, .3); add(dish, white, 0)
    parts['door'] = door
    return root, parts

def school_bus(name='bus'):
    root = link(bpy.data.objects.new(name, None))
    yel = mat_principled('bus_yellow', (1, .62, .02), .35, coat=.6); blk = mat_principled('bus_black', (.02, .02, .02), .5); win = mat_principled('bus_glass', (.1, .15, .2), .05, metal=.3)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .55)); b = bpy.context.object; b.scale = (3.3, .62, .75); b.data.materials.append(yel); smooth(b, 2, .08); b.parent = root
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-.15, 0, .72)); w = bpy.context.object; w.scale = (2.7, .64, .22); w.data.materials.append(win); smooth(w, 1, .03); w.parent = root
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .3)); s = bpy.context.object; s.scale = (3.32, .64, .04); s.data.materials.append(blk); s.parent = root
    for x in (-1.1, 1.1):
        for y in (-.31, .31):
            bpy.ops.mesh.primitive_cylinder_add(radius=.2, depth=.14, location=(x, y, .18), rotation=(math.radians(90), 0, 0)); t = bpy.context.object; t.data.materials.append(blk); t.parent = root
    return root

def servicer(name='servicer'):
    root = link(bpy.data.objects.new(name, None))
    gold = mat_foil('gold_foil', (1, .62, .2), .35); cells = mat_panel('srv_cells', (.05, .08, .25)); grey = mat_principled('srv_grey', (.5, .52, .58), .4, metal=.6)
    bpy.ops.mesh.primitive_cube_add(size=1); b = bpy.context.object; b.scale = (.7, .6, .6); b.data.materials.append(gold); smooth(b, 1, .03); b.parent = root
    for side in (1, -1):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, side * 1.0, 0)); p = bpy.context.object; p.scale = (.5, 1.1, 1); p.rotation_euler = (math.radians(90), 0, 0)
        p.data.materials.append(cells); p.parent = root
    bpy.ops.mesh.primitive_cylinder_add(radius=.06, depth=.6, location=(.6, 0, 0), rotation=(0, math.radians(90), 0)); a = bpy.context.object; a.data.materials.append(grey); a.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=.12, minor_radius=.03, location=(.92, 0, 0), rotation=(0, math.radians(90), 0)); r = bpy.context.object; r.data.materials.append(grey); r.parent = root
    bpy.ops.mesh.primitive_cone_add(radius1=.15, depth=.3, location=(-.48, 0, 0), rotation=(0, math.radians(-90), 0)); n = bpy.context.object; n.data.materials.append(grey); n.parent = root
    return root

def fireball(parent, length=3.0, radius=.9, strength=10.0, name='plasma'):
    """glowing reentry plasma sheath + trail around an object; trail extends along +Z of `parent`. 'plasma_fade' node scales it (0..1)"""
    m = bpy.data.materials.new(name); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .45
    tc = N.new('ShaderNodeTexCoord'); nz = _noise(N, L, tc.outputs['Object'], 4.0, 4)
    rim = N.new('ShaderNodeMath'); rim.operation = 'POWER'; rim.inputs[1].default_value = 1.6; L.new(lw.outputs['Facing'], rim.inputs[0])
    nzm = N.new('ShaderNodeMapRange'); nzm.inputs['To Min'].default_value = .35; nzm.inputs['To Max'].default_value = 1.0; L.new(nz.outputs['Fac'], nzm.inputs['Value'])
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; L.new(rim.outputs[0], a.inputs[0]); L.new(nzm.outputs[0], a.inputs[1])
    fm = N.new('ShaderNodeMath'); fm.name = 'plasma_fade'; fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = 1.0; L.new(a.outputs[0], fm.inputs[0])
    cl = N.new('ShaderNodeClamp'); L.new(fm.outputs[0], cl.inputs['Value'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (1, .06, .0, 1); ramp.color_ramp.elements[1].color = (1, .32, .02, 1)
    L.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    e = N.new('ShaderNodeEmission'); L.new(ramp.outputs['Color'], e.inputs['Color']); e.inputs['Strength'].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(cl.outputs[0], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=48, ring_count=24); s = bpy.context.object; s.scale = (1, 1, length / radius * .5)
    s.location = (0, 0, length * .3); s.data.materials.append(m); smooth(s, 0); s.parent = parent
    return s, m


# ================================================================== REAL-DATA ASSETS (accuracy upgrade)
# Planet maps: Solar System Scope textures (CC BY 4.0, built from NASA mission data) in pipeline/assets/textures.
# Spacecraft: NASA-3D-Resources glTF models (github.com/nasa/NASA-3D-Resources, free for non-commercial and commercial use
# under NASA media guidelines), downloaded on demand. Credit line for video descriptions is in pipeline/assets/CREDITS.md.
import os, sys, urllib.parse, urllib.request
_HERE = os.path.dirname(os.path.abspath(__file__))
_TEX_DIRS = [os.path.join(_HERE, 'assets', 'textures'), '/home/claude/hypotheticool-videos/pipeline/assets/textures',
             '/home/claude/b3d/assets/textures']
NASA_CACHE = '/home/claude/nasa_cache'

def tex_path(name):
    for d in _TEX_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p): return p
    raise FileNotFoundError(f'texture {name} not found in {_TEX_DIRS} (clone the repo: pipeline/assets/textures)')

def _img(N, name, noncolor=False, vec=None, L=None, ext='REPEAT'):
    t = N.new('ShaderNodeTexImage'); im = bpy.data.images.load(tex_path(name), check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    t.image = im; t.interpolation = 'Cubic'; t.extension = ext
    if vec is not None: L.new(vec, t.inputs['Vector'])
    return t

def _sun_factor(N, L, sun_dir, lo, hi):
    """0..1 ramp on the dot(normal, sun) — use lo>hi for the night side"""
    geo = N.new('ShaderNodeNewGeometry'); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    L.new(geo.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = Vector(sun_dir).normalized()
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    L.new(dot.outputs['Value'], mr.inputs['Value']); return mr

def mat_earth_real(sun_dir=(1, 0, 0), lights=2.2):
    """Real Earth: NASA Blue Marble-based day map, ocean glint from the specular map, terrain normal map,
    real city lights (Black Marble-based) only on the night side. Keeps the animatable nodes 'warm' and 'ice'."""
    m = bpy.data.materials.new('earth'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled'); uv = N.new('ShaderNodeTexCoord')
    day = _img(N, 'earth_day.jpg', vec=uv.outputs['UV'], L=L)
    spec = _img(N, 'earth_specular.jpg', True, uv.outputs['UV'], L)
    nrm = _img(N, 'earth_normal.jpg', True, uv.outputs['UV'], L)
    night = _img(N, 'earth_night.jpg', vec=uv.outputs['UV'], L=L)
    warm = N.new('ShaderNodeMixRGB'); warm.name = 'warm'; warm.inputs['Fac'].default_value = 0.0
    L.new(day.outputs['Color'], warm.inputs[1]); warm.inputs[2].default_value = (.55, .22, .05, 1)
    sep = N.new('ShaderNodeSeparateXYZ'); gen = N.new('ShaderNodeTexCoord'); L.new(gen.outputs['Generated'], sep.inputs[0])
    zc = N.new('ShaderNodeMath'); zc.operation = 'SUBTRACT'; zc.inputs[1].default_value = .5; L.new(sep.outputs['Z'], zc.inputs[0])
    za = N.new('ShaderNodeMath'); za.operation = 'ABSOLUTE'; L.new(zc.outputs[0], za.inputs[0])
    ice = N.new('ShaderNodeMath'); ice.name = 'ice'; ice.operation = 'GREATER_THAN'; ice.inputs[1].default_value = 1.0  # >0.5 = no extra ice
    L.new(za.outputs[0], ice.inputs[0])
    withice = N.new('ShaderNodeMixRGB'); L.new(ice.outputs[0], withice.inputs['Fac']); L.new(warm.outputs[0], withice.inputs[1])
    withice.inputs[2].default_value = (.85, .9, .95, 1); L.new(withice.outputs[0], bs.inputs['Base Color'])
    rough = N.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = .82; rough.inputs['To Max'].default_value = .32
    L.new(spec.outputs['Color'], rough.inputs['Value']); L.new(rough.outputs[0], bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value = .6
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .6; L.new(nrm.outputs['Color'], nm.inputs['Color'])
    L.new(nm.outputs['Normal'], bs.inputs['Normal'])
    nightf = _sun_factor(N, L, sun_dir, .08, -.18)
    em = N.new('ShaderNodeMixRGB'); em.blend_type = 'MULTIPLY'; em.inputs['Fac'].default_value = 1
    L.new(night.outputs['Color'], em.inputs[1]); em.inputs[2].default_value = (1, .78, .5, 1)
    L.new(em.outputs[0], bs.inputs['Emission Color'])
    es = N.new('ShaderNodeMath'); es.operation = 'MULTIPLY'; es.inputs[1].default_value = lights; L.new(nightf.outputs[0], es.inputs[0])
    L.new(es.outputs[0], bs.inputs['Emission Strength'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def mat_clouds_real(sun_dir=(1, 0, 0)):
    m = bpy.data.materials.new('clouds'); nt, N, L = nodes(m); m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None
    o = N.new('ShaderNodeOutputMaterial'); uv = N.new('ShaderNodeTexCoord')
    c = _img(N, 'earth_clouds.jpg', True, uv.outputs['UV'], L)
    g = N.new('ShaderNodeMath'); g.operation = 'POWER'; g.inputs[1].default_value = 1.4; L.new(c.outputs['Color'], g.inputs[0])
    d = N.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (1, 1, 1, 1)
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(g.outputs[0], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(d.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); return m

def mat_atmo_real(sun_dir=(1, 0, 0), color=(.3, .58, 1), strength=2.2):
    """thin blue limb glow, bright on the day side and fading into the night side (like real photos from orbit)"""
    m = bpy.data.materials.new('atmo'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .25
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 4.0; L.new(lw.outputs['Facing'], pw.inputs[0])
    dayf = _sun_factor(N, L, sun_dir, -.35, .25)
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(pw.outputs[0], mul.inputs[0]); L.new(dayf.outputs[0], mul.inputs[1])
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(mul.outputs[0], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); return m

def _sphere(R, seg=192, rings=96):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=seg, ring_count=rings); s = bpy.context.object
    smooth(s, 0); return s

def earth(R=2.0, sun_dir=(1, 0, 0), tilt_deg=23.4, axis=False, clouds=True, atmo=True, real=True, face_lon=-80.0):
    """Real-data Earth. returns (tilt_root, spin); animate spin.rotation_euler.z to rotate.
    face_lon = longitude (deg, east +) that faces the -Y direction (the default camera side) at rotation 0,
    e.g. -80 shows the Americas, 15 Europe/Africa, 100 Asia."""
    if not real: return earth_procedural(R, sun_dir, tilt_deg, axis, clouds, atmo)
    root = link(bpy.data.objects.new('earth_tilt', None)); root.rotation_euler = (0, math.radians(tilt_deg), 0)
    spin = link(bpy.data.objects.new('earth_spin', None), root)
    e = _sphere(R); e.name = 'earth'; e.data.materials.append(mat_earth_real(sun_dir)); e.parent = spin
    e.rotation_euler = (0, 0, math.radians(-90 - face_lon))
    if clouds:
        c = _sphere(R * 1.006, 128, 64); c.name = 'clouds'; c.data.materials.append(mat_clouds_real(sun_dir)); c.parent = spin
        c.rotation_euler = (0, 0, math.radians(-90 - face_lon))
    if atmo:
        a = _sphere(R * 1.035, 128, 64); a.name = 'atmo'; a.data.materials.append(mat_atmo_real(sun_dir)); a.parent = root
        a.visible_shadow = False
    if axis:
        bpy.ops.mesh.primitive_cylinder_add(radius=R * .018, depth=R * 3.2); ax = bpy.context.object
        ax.data.materials.append(mat_emit('axis', (1, .9, .5), 6)); ax.parent = root
    return root, spin

PLANETS = {   # name: (texture, roughness, bump strength)
    'moon': ('moon.jpg', .95, .35), 'mars': ('mars.jpg', .9, .25), 'mercury': ('mercury.jpg', .95, .3),
    'venus_surface': ('venus_surface.jpg', .9, .15), 'jupiter': ('jupiter.jpg', .8, 0), 'saturn': ('saturn.jpg', .8, 0),
    'uranus': ('uranus.jpg', .7, 0), 'neptune': ('neptune.jpg', .7, 0)}

def planet(name, R=1.0, tilt_deg=0.0, rings=None, face_lon=0.0):
    """textured real-data planet/moon. returns (tilt_root, spin, mesh). Saturn gets its rings automatically.
    Real axial tilts: Mercury 0.03, Venus 177, Earth 23.4, Mars 25.2, Jupiter 3.1, Saturn 26.7, Uranus 97.8, Neptune 28.3 (deg)."""
    texn, rough, bump = PLANETS[name]
    m = bpy.data.materials.new(name); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled'); uv = N.new('ShaderNodeTexCoord')
    t = _img(N, texn, vec=uv.outputs['UV'], L=L); L.new(t.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough; bs.inputs['Specular IOR Level'].default_value = .2
    if bump:
        bw = N.new('ShaderNodeRGBToBW'); L.new(t.outputs['Color'], bw.inputs[0])
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .02 * R
        L.new(bw.outputs[0], b.inputs['Height']); L.new(b.outputs['Normal'], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0])
    root = link(bpy.data.objects.new(f'{name}_tilt', None)); root.rotation_euler = (0, math.radians(tilt_deg), 0)
    spin = link(bpy.data.objects.new(f'{name}_spin', None), root)
    s = _sphere(R); s.name = name; s.data.materials.append(m); s.parent = spin; s.rotation_euler = (0, 0, math.radians(-90 - face_lon))
    if rings or (rings is None and name == 'saturn'): saturn_rings(R, root)
    return root, spin, s

def saturn_rings(R, parent):
    """real ring brightness/transparency profile (C ring to A ring incl. the Cassini Division), 1.24–2.27 Saturn radii"""
    r0, r1 = 1.24 * R, 2.27 * R
    ob = link(annulus('rings', r0, r1, 256, 8)); ob.parent = parent
    m = bpy.data.materials.new('rings'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord')
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
    u = N.new('ShaderNodeMapRange'); u.inputs['From Min'].default_value = r0; u.inputs['From Max'].default_value = r1; L.new(ln.outputs['Value'], u.inputs['Value'])
    cx = N.new('ShaderNodeCombineXYZ'); L.new(u.outputs[0], cx.inputs['X']); cx.inputs['Y'].default_value = .5
    t = _img(N, 'saturn_ring.png', vec=cx.outputs[0], L=L, ext='EXTEND')
    d = N.new('ShaderNodeBsdfDiffuse'); L.new(t.outputs['Color'], d.inputs['Color'])
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(t.outputs['Alpha'], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(d.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    ob.data.materials.append(m); return ob

def moon(R=.55, real=True, face_lon=0.0):
    """real LRO-based Moon map (near side faces -Y by default, as seen from Earth)"""
    if not real: return moon_procedural(R)
    root, spin, s = planet('moon', R, 6.7, face_lon=face_lon)
    return root

def sun_sphere(R=1.0, strength=12.0):
    m = bpy.data.materials.new('sun_surface'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); uv = N.new('ShaderNodeTexCoord'); t = _img(N, 'sun.jpg', vec=uv.outputs['UV'], L=L)
    e = N.new('ShaderNodeEmission'); e.inputs['Strength'].default_value = strength; L.new(t.outputs['Color'], e.inputs['Color']); L.new(e.outputs[0], o.inputs[0])
    s = _sphere(R, 128, 64); s.name = 'sun_body'; s.data.materials.append(m); return s

def world(real=True, strength=.55, rot_deg=(0, 0, 0)):
    """real night sky: ESO/Gaia-style Milky Way star map (equirectangular). rot_deg rotates the sky."""
    if not real: return world_procedural()
    sc = bpy.context.scene; w = bpy.data.worlds.new('space'); sc.world = w; nt, N, L = nodes(w)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = tuple(math.radians(a) for a in rot_deg); L.new(tc.outputs['Generated'], mp.inputs['Vector'])
    env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(tex_path('stars_milky_way.jpg'), check_existing=True)
    L.new(mp.outputs[0], env.inputs['Vector'])
    gm = N.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = 1.6; L.new(env.outputs['Color'], gm.inputs['Color'])   # deep blacks, crisp stars
    L.new(gm.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], out.inputs['Surface'])

def nasa_model(name, size=3.0, align='X'):
    """Import an official NASA 3D model by folder name (see pipeline/assets/nasa_models.txt, e.g. 'Hubble Space Telescope (B)',
    'International Space Station (ISS) (B)', 'James Webb Space Telescope (A)', 'Voyager Probe (A)', 'Apollo Lunar Module',
    'Saturn V', 'Space Shuttle (A)', 'Cassini-Huygens (A)', 'Parker Solar Probe', 'Juno (A)', 'Mars 2020 Perseverance Rover').
    Downloads to NASA_CACHE once. Returns an empty that holds the model, centered, longest side = size, longest axis along `align`."""
    os.makedirs(NASA_CACHE, exist_ok=True)
    catalog = [l.strip() for l in open(os.path.join(os.path.dirname(tex_path('earth_day.jpg')), '..', 'nasa_models.txt'))]
    rel = next((c for c in catalog if c.split('/')[0] == name and c.endswith('.glb') and c.split('/')[1].startswith(name.split(' (')[0])), None) \
        or next((c for c in catalog if c.split('/')[0] == name), None)
    if not rel: raise ValueError(f'unknown NASA model {name}')
    path = os.path.join(NASA_CACHE, rel.replace('/', '__'))
    if not os.path.exists(path):
        url = 'https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/' + urllib.parse.quote('3D Models/' + rel)
        tmp = path + '.part'; urllib.request.urlretrieve(url, tmp); os.replace(tmp, path)
    plain = path[:-4] + '.plain.glb'
    if not os.path.exists(plain):     # pip bpy has no Draco bridge: decode once with DracoPy (pip install DracoPy pygltflib)
        sys.path.insert(0, _HERE); import undraco; undraco.undraco(path, plain + '.part'); os.replace(plain + '.part', plain)
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=plain)
    new = [o for o in bpy.data.objects if o not in before]
    root = link(bpy.data.objects.new(name.split(' (')[0].replace(' ', '_') + '_root', None))
    holder = link(bpy.data.objects.new('holder', None), root)
    for o in new:
        if o.parent is None: o.parent = holder
    bpy.context.view_layer.update()
    import numpy as np                 # robust bounds: ignore stray far-off parts some NASA files include
    P = []
    for o in new:
        if o.type != 'MESH' or not len(o.data.vertices): continue
        co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        if len(co) > 4000: co = co[np.linspace(0, len(co) - 1, 4000).astype(int)]
        M = np.array(o.matrix_world); P.append(co @ M[:3, :3].T + M[:3, 3])
    P = np.concatenate(P); lo = Vector(np.percentile(P, 1, 0)); hi = Vector(np.percentile(P, 99, 0))
    ext = hi - lo; k = size / max(ext); ctr = (lo + hi) / 2
    holder.location = -ctr * k; holder.scale = (k, k, k)
    longest = max(range(3), key=lambda i: ext[i]); want = 'XYZ'.index(align)
    if longest != want:   # rotate the longest axis onto the wanted one
        rot = {(0, 1): (0, 0, 90), (1, 0): (0, 0, -90), (2, 0): (0, -90, 0), (0, 2): (0, 90, 0), (1, 2): (-90, 0, 0), (2, 1): (90, 0, 0)}[(longest, want)]
        root.rotation_euler = tuple(math.radians(a) for a in rot)
        outer = link(bpy.data.objects.new(root.name + '_o', None)); root.parent = outer; root = outer
    for o in new:
        if o.type == 'MESH':
            for s in o.material_slots:
                if s.material and s.material.use_nodes:
                    b = s.material.node_tree.nodes.get('Principled BSDF')
                    if not b: continue
                    if b.inputs['Roughness'].default_value > .95: b.inputs['Roughness'].default_value = .55
                    if not b.inputs['Metallic'].is_linked and b.inputs['Metallic'].default_value > .5:   # pure metal reflects black space -> looks black
                        b.inputs['Metallic'].default_value = .35; b.inputs['Roughness'].default_value = max(.35, b.inputs['Roughness'].default_value)
    return root

def materials_of(root):
    """all materials under a model root (e.g. to make a NASA model glow hot during reentry)"""
    out = set(); stack = [root]
    while stack:
        o = stack.pop(); stack += list(o.children)
        if o.type == 'MESH': out |= {s.material for s in o.material_slots if s.material}
    return list(out)

def heat_glow(root, frames_strengths, color=(1, .35, .05)):
    """keyframe an emissive glow on every material of a model: frames_strengths = [(frame, strength), ...]"""
    for m in materials_of(root):
        b = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
        if not b: continue
        b.inputs['Emission Color'].default_value = (*color, 1)
        for f, s in frames_strengths:
            b.inputs['Emission Strength'].default_value = s; b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)


def hubble(name='hubble', real=True, size=3.3):
    """official NASA Hubble model (default) along +X; returns (root, parts). parts holds empties 'door', 'array1', 'array-1'
    for script compatibility (the NASA model is one rigid piece). real=False gives the old stylized one."""
    if not real: return hubble_procedural(name)
    root = nasa_model('Hubble Space Telescope (A)', size, 'X'); root.name = name
    parts = {k: link(bpy.data.objects.new(k, None), root) for k in ('door', 'array1', 'array-1')}
    return root, parts


# ================================================================== REALISM TOOLKIT FOR NON-SPACE TOPICS
# Same standard as space shots: real data where it exists, physically based everything else.

def sky(sun_elevation=35.0, sun_rotation=200.0, strength=.12, air=1.0, dust=1.0, ozone=1.0, sun_lamp_energy=4.0):
    """Physically based daylight: Blender's Nishita atmosphere model + a matching sun lamp (same direction).
    sun_elevation in degrees above horizon (0-5 = sunrise/sunset glow, negative = twilight), rotation = compass heading."""
    sc = bpy.context.scene; w = bpy.data.worlds.new('sky'); sc.world = w; nt, N, L = nodes(w)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); st = N.new('ShaderNodeTexSky')
    st.sky_type = 'NISHITA' if 'NISHITA' in [i.identifier for i in st.bl_rna.properties['sky_type'].enum_items] else st.sky_type
    for k, v in (('sun_elevation', math.radians(sun_elevation)), ('sun_rotation', math.radians(sun_rotation)),
                 ('air_density', air), ('dust_density', dust), ('ozone_density', ozone), ('sun_disc', True)):
        if hasattr(st, k): setattr(st, k, v)
    L.new(st.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], out.inputs['Surface'])
    el, az = math.radians(sun_elevation), math.radians(sun_rotation)
    d = (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))   # direction toward the sun
    warm = (1, .62, .38) if sun_elevation < 8 else (1, .96, .9)
    return sun_lamp(d, sun_lamp_energy if sun_elevation > 0 else .2, warm)

def mat_water(name='water', deep=(.0, .06, .09), clarity=6.0):
    """real water: IOR 1.333, glossy surface, depth absorption (blue-green), for oceans, lakes, drops"""
    m = bpy.data.materials.new(name); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeBsdfGlass'); g.inputs['IOR'].default_value = 1.333; g.inputs['Roughness'].default_value = .02
    g.inputs['Color'].default_value = (.9, .97, 1, 1)
    v = N.new('ShaderNodeVolumeAbsorption'); v.inputs['Color'].default_value = (*deep, 1); v.inputs['Density'].default_value = 1 / clarity
    L.new(g.outputs[0], o.inputs['Surface']); L.new(v.outputs[0], o.inputs['Volume']); return m

def ocean(size=60.0, wave_scale=1.2, wind=12.0, time_frames=None, choppy=1.2, foam=True, resolution=12):
    """Blender's spectral ocean simulation (Phillips/JONSWAP-style spectrum): real wave shapes, whitecaps from wind speed (m/s).
    time_frames=(f0, f1) animates it. Returns the ocean object (use with sky() for daylight)."""
    bpy.ops.mesh.primitive_plane_add(size=2); ob = bpy.context.object; ob.name = 'ocean'
    md = ob.modifiers.new('Ocean', 'OCEAN'); md.geometry_mode = 'GENERATE'; md.size = 1.0; md.spatial_size = int(size); md.wave_scale = wave_scale
    md.repeat_x = md.repeat_y = 2
    md.wind_velocity = wind; md.choppiness = choppy; md.resolution = resolution
    if hasattr(md, 'spectrum'): md.spectrum = 'PHILLIPS'
    if foam: md.use_foam = True; md.foam_layer_name = 'foam'; md.foam_coverage = .25
    if time_frames:
        f0, f1 = time_frames; md.time = 1.0; md.keyframe_insert('time', frame=f0); md.time = 1.0 + (f1 - f0) / 24; md.keyframe_insert('time', frame=f1)
        for fc in (ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, 'fcurves') else []):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    m = bpy.data.materials.new('sea'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.0, .045, .07, 1); bs.inputs['Roughness'].default_value = .04; bs.inputs['IOR'].default_value = 1.333
    bs.inputs['Transmission Weight'].default_value = .0
    if foam:
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'foam'
        fm = N.new('ShaderNodeMapRange'); fm.inputs['From Min'].default_value = .35; fm.inputs['From Max'].default_value = .9; L.new(at.outputs['Fac'], fm.inputs['Value'])
        mix = N.new('ShaderNodeMixRGB'); L.new(fm.outputs[0], mix.inputs['Fac']); mix.inputs[1].default_value = (.0, .045, .07, 1); mix.inputs[2].default_value = (.85, .88, .9, 1)
        L.new(mix.outputs[0], bs.inputs['Base Color'])
        rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .04; rr.inputs['To Max'].default_value = .7; L.new(fm.outputs[0], rr.inputs['Value']); L.new(rr.outputs[0], bs.inputs['Roughness'])
    L.new(bs.outputs[0], o.inputs[0]); ob.data.materials.append(m); smooth(ob, 0)
    return ob

def terrain(size=40.0, height=6.0, scale=3.0, detail=12, kind='rock', seed=0, res=7):
    """detailed displaced landscape (fractal ridges + erosion-like detail) with a physically based material:
    kind = 'rock' | 'desert' | 'snow' | 'grass' | 'lava' | 'volcanic' | 'ice' | 'mud'"""
    bpy.ops.mesh.primitive_plane_add(size=size); ob = bpy.context.object; ob.name = f'terrain_{kind}'
    sub = ob.modifiers.new('sub', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = res; sub.render_levels = res
    tx = bpy.data.textures.new('ter', 'MUSGRAVE') if hasattr(bpy.types, 'MusgraveTexture') else bpy.data.textures.new('ter', 'CLOUDS')
    if hasattr(tx, 'noise_scale'): tx.noise_scale = size / (scale * 2.5)   # big smooth landforms; fine detail comes from the material
    if hasattr(tx, 'noise_depth'): tx.noise_depth = min(detail, 6)
    disp = ob.modifiers.new('disp', 'DISPLACE'); disp.texture = tx; disp.strength = height; disp.mid_level = .5; disp.texture_coords = 'LOCAL'
    if hasattr(tx, 'noise_basis'): tx.noise_basis = 'BLENDER_ORIGINAL'
    ob.location.z = -height * .1
    pal = {'rock': ((.18, .16, .14), (.42, .38, .33), .85), 'desert': ((.55, .36, .2), (.8, .6, .38), .9), 'snow': ((.75, .78, .82), (.95, .97, 1), .45),
           'grass': ((.08, .16, .04), (.22, .3, .1), .8), 'lava': ((.03, .02, .02), (.12, .08, .06), .7), 'volcanic': ((.05, .04, .04), (.2, .17, .15), .9),
           'ice': ((.55, .72, .82), (.85, .93, .98), .15), 'mud': ((.12, .08, .05), (.28, .2, .13), .6)}[kind]
    m = bpy.data.materials.new(kind); nt, N, L = nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled'); tc = N.new('ShaderNodeTexCoord')
    n1 = _noise(N, L, tc.outputs['Object'], 6.0, 15, .62); n2 = _noise(N, L, tc.outputs['Object'], 60.0, 8, .55)
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*pal[0], 1); cr.color_ramp.elements[1].color = (*pal[1], 1)
    L.new(n1.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = pal[2]
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal'])
    if kind == 'lava':   # glowing cracks
        cr2 = N.new('ShaderNodeTexVoronoi'); cr2.feature = 'DISTANCE_TO_EDGE'; cr2.inputs['Scale'].default_value = 3; L.new(tc.outputs['Object'], cr2.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .04; mr.inputs['From Max'].default_value = 0; L.new(cr2.outputs['Distance'], mr.inputs['Value'])
        bs.inputs['Emission Color'].default_value = (1, .3, .03, 1); ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = 25
        L.new(mr.outputs[0], ms.inputs[0]); L.new(ms.outputs[0], bs.inputs['Emission Strength'])
    if kind in ('snow', 'ice'): bs.inputs['Subsurface Weight'].default_value = .3
    L.new(bs.outputs[0], o.inputs[0]); ob.data.materials.append(m); smooth(ob, 0); return ob

def mat_pbr(kind, name=None):
    """physically based material presets with real optical values:
    skin, bone, blood, muscle, organ, glass (IOR 1.5), diamond (2.42), ice (1.31), water (1.333), gold, silver, copper, iron, steel,
    aluminium, rust, concrete, wood, plastic, rubber, fur_brown, feathers, leaf, bark, sand, rock, snow, lava, magma"""
    P = {'skin': dict(c=(.8, .55, .45), r=.45, ss=.35, ssr=(1, .35, .2)), 'bone': dict(c=(.86, .82, .72), r=.6, ss=.1),
         'blood': dict(c=(.35, .0, .01), r=.15, ss=.2), 'muscle': dict(c=(.55, .1, .1), r=.4, ss=.3, ssr=(1, .2, .2)),
         'organ': dict(c=(.55, .2, .2), r=.3, ss=.4, ssr=(1, .3, .3)), 'glass': dict(c=(1, 1, 1), r=0, tr=1, ior=1.5),
         'diamond': dict(c=(1, 1, 1), r=0, tr=1, ior=2.42), 'ice': dict(c=(.85, .95, 1), r=.05, tr=.9, ior=1.31),
         'water': dict(c=(.9, .97, 1), r=.0, tr=1, ior=1.333), 'gold': dict(c=(1.0, .77, .34), r=.2, me=1), 'silver': dict(c=(.97, .96, .91), r=.15, me=1),
         'copper': dict(c=(.95, .64, .54), r=.25, me=1), 'iron': dict(c=(.56, .57, .58), r=.4, me=1), 'steel': dict(c=(.63, .62, .6), r=.3, me=1),
         'aluminium': dict(c=(.91, .92, .92), r=.3, me=1), 'rust': dict(c=(.42, .17, .06), r=.85), 'concrete': dict(c=(.5, .5, .48), r=.9),
         'wood': dict(c=(.35, .2, .1), r=.6), 'plastic': dict(c=(.8, .8, .8), r=.35), 'rubber': dict(c=(.03, .03, .03), r=.8),
         'fur_brown': dict(c=(.3, .18, .09), r=.7, sh=1), 'feathers': dict(c=(.7, .7, .68), r=.6, sh=.6), 'leaf': dict(c=(.12, .3, .05), r=.5, ss=.2, ssr=(.4, 1, .2)),
         'bark': dict(c=(.18, .12, .08), r=.9), 'sand': dict(c=(.76, .6, .42), r=.95), 'rock': dict(c=(.35, .32, .3), r=.85), 'snow': dict(c=(.95, .96, 1), r=.5, ss=.4, ssr=(.8, .9, 1)),
         'lava': dict(c=(.05, .02, .01), r=.6, em=(1, .28, .03), es=12), 'magma': dict(c=(1, .35, .05), r=.4, em=(1, .4, .05), es=30)}[kind]
    m = bpy.data.materials.new(name or kind); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*P['c'], 1); b.inputs['Roughness'].default_value = P['r']
    b.inputs['Metallic'].default_value = P.get('me', 0)
    if 'tr' in P: b.inputs['Transmission Weight'].default_value = P['tr']; b.inputs['IOR'].default_value = P['ior']
    if 'ss' in P:
        b.inputs['Subsurface Weight'].default_value = P['ss']
        if 'ssr' in P: b.inputs['Subsurface Radius'].default_value = P['ssr']
    if 'sh' in P: b.inputs['Sheen Weight'].default_value = P['sh']
    if 'em' in P: b.inputs['Emission Color'].default_value = (*P['em'], 1); b.inputs['Emission Strength'].default_value = P['es']
    return m

def volume_cloud(loc=(0, 0, 0), size=(4, 4, 2), density=3.0, color=(1, 1, 1), kind='cloud', seed=0):
    """volumetric cloud / smoke / ash / fog / storm cell (real light scattering, not a flat card).
    kind = 'cloud' | 'storm' | 'smoke' | 'ash' | 'fog' | 'steam' | 'dust'"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=loc); ob = bpy.context.object; ob.scale = size; ob.name = kind
    pre = {'cloud': ((1, 1, 1), .0, 2.5), 'storm': ((.35, .37, .42), .0, 4.0), 'smoke': ((.25, .24, .23), .0, 2.0), 'ash': ((.18, .16, .15), .0, 5.0),
           'fog': ((.85, .88, .9), .0, .35), 'steam': ((1, 1, 1), .0, 1.2), 'dust': ((.7, .55, .38), .0, 1.5)}[kind]
    m = bpy.data.materials.new(kind); nt, N, L = nodes(m); o = N.new('ShaderNodeOutputMaterial'); pv = N.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (*(color if color != (1, 1, 1) else pre[0]), 1); pv.inputs['Anisotropy'].default_value = .4
    tc = N.new('ShaderNodeTexCoord'); nz = _noise(N, L, tc.outputs['Object'], 2.2, 10, .62); [setattr(i, 'default_value', seed) for i in nz.inputs if i.name == 'W']
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
    fall = N.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 1.0; fall.inputs['From Max'].default_value = .35; L.new(ln.outputs['Value'], fall.inputs['Value'])
    sh = N.new('ShaderNodeMath'); sh.operation = 'MULTIPLY'; L.new(nz.outputs['Fac'], sh.inputs[0]); L.new(fall.outputs[0], sh.inputs[1])
    th = N.new('ShaderNodeMapRange'); th.inputs['From Min'].default_value = .28; th.inputs['From Max'].default_value = .55; th.inputs['To Max'].default_value = density * pre[2]
    L.new(sh.outputs[0], th.inputs['Value']); L.new(th.outputs[0], pv.inputs['Density']); L.new(pv.outputs[0], o.inputs['Volume'])
    ob.data.materials.append(m); return ob

ANATOMY_COLORS = [   # (regex, material kind, base color) – textbook/real tissue colors
    (r'skin', 'skin', (.8, .55, .45)), (r'bone|femur|tibia|fibula|humerus|radius|ulna|vertebra|rib|sternum|skull|cranial|mandible|maxilla|clavicle|scapula|pelvis|hip bone|sacrum|patella|carpal|tarsal|phalan|metacarp|metatars', 'bone', (.86, .82, .72)),
    (r'heart|myocard|ventricle|atrium', 'organ', (.55, .12, .1)), (r'aorta|artery|arterial', 'organ', (.7, .08, .06)), (r'vein|vena', 'organ', (.18, .2, .45)),
    (r'lung|bronch|trachea', 'organ', (.85, .55, .55)), (r'liver', 'organ', (.42, .12, .08)), (r'kidney', 'organ', (.45, .15, .1)),
    (r'brain|cerebr|cortex|gyrus|lobule|pons|medulla|thalamus|cerebell|midbrain|hindbrain', 'organ', (.85, .7, .65)), (r'spleen', 'organ', (.38, .1, .15)),
    (r'stomach|intestin|colon|duoden|jejun|ileum|esophag|rectum', 'organ', (.8, .5, .45)), (r'muscle|tendon', 'muscle', (.55, .1, .1)),
    (r'eye', 'organ', (.95, .95, .95)), (r'nerve|spinal cord', 'organ', (.95, .9, .6)), (r'cartilage|disc', 'bone', (.75, .8, .82)), (r'.', 'organ', (.7, .45, .4))]

def anatomy(*patterns, size=None, smooth_sub=0):
    """Real human anatomy from BodyParts3D (scanned/segmented reference male, CC BY-SA 2.1 JP — credit required).
    patterns: regexes matched against part names in assets/anatomy_parts.txt, e.g. anatomy('wall of heart', 'aorta'),
    anatomy('lobe of .* lung'), anatomy('femur'). Real proportions (mm -> m). Returns an empty holding all parts;
    size=<units> rescales so the whole group's longest side = size. Downloads parts once to NASA_CACHE/anatomy."""
    import re, numpy as np
    cat = [l.rstrip('\n').split('\t') for l in open(os.path.join(os.path.dirname(tex_path('earth_day.jpg')), '..', 'anatomy_parts.txt'))]
    picks = [(fid, nm) for fid, nm in cat if any(re.search(p, nm, re.I) for p in patterns)]
    if not picks: raise ValueError(f'no anatomy part matches {patterns}')
    cdir = os.path.join(NASA_CACHE, 'anatomy'); os.makedirs(cdir, exist_ok=True)
    root = link(bpy.data.objects.new('anatomy', None)); holder = link(bpy.data.objects.new('anatomy_holder', None), root)
    mats = {}
    for fid, nm in picks:
        p = os.path.join(cdir, fid + '.stl')
        if not os.path.exists(p):
            urllib.request.urlretrieve(f'https://raw.githubusercontent.com/Kevin-Mattheus-Moerman/BodyParts3D/HEAD/assets/BodyParts3D_data/stl/{fid}.stl', p + '.part'); os.replace(p + '.part', p)
        bpy.ops.wm.stl_import(filepath=p); ob = bpy.context.selected_objects[0]; ob.name = nm[:60]; ob.parent = holder; ob.scale = (.001, .001, .001)
        for rx, kind, col in ANATOMY_COLORS:
            if re.search(rx, nm, re.I):
                key = (kind, col)
                if key not in mats: mats[key] = mat_pbr(kind, f'anat_{kind}_{len(mats)}'); mats[key].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*col, 1)
                ob.data.materials.append(mats[key]); break
        smooth(ob, smooth_sub)
    bpy.context.view_layer.update()
    P = np.array([ob.matrix_world @ Vector(c) for ob in holder.children for c in ob.bound_box])
    lo, hi = P.min(0), P.max(0); ctr = (lo + hi) / 2; k = (size / max(hi - lo)) if size else 1.0
    holder.location = Vector(-ctr * k); holder.scale = (k, k, k)
    return root

def scale_ref(height_m=1.8, loc=(0, 0, 0)):
    """the white astronaut mascot scaled to a real person's height, for honest size comparisons"""
    root, limbs = astronaut(); bpy.context.view_layer.update()
    pts = [root.matrix_world @ Vector(c) for o in root.children_recursive if o.type == 'MESH' for c in o.bound_box]
    h = max(p.z for p in pts) - min(p.z for p in pts); s = height_m / h if h else 1
    root.scale = (s, s, s); root.location = loc; return root, limbs


def latlon(lat, lon, R, face_lon=-80.0, h=0.0):
    """position of a real latitude/longitude on kit.earth(R, face_lon=...) in the earth's SPIN frame
    (parent objects to the returned `spin` empty, or use with tilt_deg=0 and no spin rotation). h = height above surface."""
    la, lo = math.radians(lat), math.radians(lon - 90 - face_lon)
    return Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))) * (R + h)

def geo_path(points, R, face_lon=-80.0, h=0.004, width=0.012, color=(1, .78, .25), strength=8.0, name='route', steps=24):
    """glowing route along real lat/lon waypoints, hugging the globe (great-circle interpolation between waypoints).
    Animate obj.data.bevel_factor_end 0->1 to draw it."""
    pts = []
    for (a1, o1), (a2, o2) in zip(points[:-1], points[1:]):
        p1, p2 = latlon(a1, o1, 1, face_lon), latlon(a2, o2, 1, face_lon)
        for k in range(steps):
            t = k / steps; v = p1.slerp(p2, t) if hasattr(p1, 'slerp') else (p1 * (1 - t) + p2 * t)
            pts.append(v.normalized() * (R + h))
    pts.append(latlon(*points[-1], R, face_lon, h))
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = width; cu.bevel_resolution = 3
    cu.use_fill_caps = True; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (v.x, v.y, v.z, 1)
    ob = link(bpy.data.objects.new(name, cu)); ob.data.materials.append(mat_emit(name + '_m', color, strength)); return ob


# ================================================================== CARTOON CAST (story style like the user's 2nd reference)
# Recurring characters: big round heads with expressive faces, simple stick bodies, bold colored clothes.
# Faces are textures from faces.py (assets/faces/<expr>.png): neutral, surprised, worried, smirk, happy, angry, scared, bored.
CAST = {   # name: hair style, hair color, shirt color, stripe color (or None), pants color, voice for dialogue
    'kai':  dict(hair='spiky', hair_c=(.28, .12, .05), shirt=(.32, .38, .12), stripe=None, pants=(.08, .08, .09), voice='am_michael'),
    'leo':  dict(hair='curly', hair_c=(.85, .35, .07), shirt=(.95, .7, .1), stripe=(.08, .07, .06), pants=(.08, .08, .09), voice='am_echo'),
    'mia':  dict(hair='bob', hair_c=(.15, .08, .05), shirt=(.75, .15, .2), stripe=None, pants=(.1, .12, .25), voice='af_heart'),
    'nora': dict(hair='beanie', hair_c=(.9, .25, .08), shirt=(.2, .45, .75), stripe=(.95, .95, .95), pants=(.15, .15, .15), voice='af_nova'),
}
EXPRS = ['neutral', 'surprised', 'worried', 'smirk', 'happy', 'angry', 'scared', 'bored']

def _face_mat(name):
    """head material holding all expressions; switch with set_expr(char, frame, 'surprised')"""
    m = bpy.data.materials.new(f'{name}_face'); nt, N, L = nodes(m)
    o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = .55
    bs.inputs['Subsurface Weight'].default_value = .08
    uv = N.new('ShaderNodeTexCoord'); val = N.new('ShaderNodeValue'); val.name = 'expr'; val.outputs[0].default_value = 0
    prev = None
    for k, ex in enumerate(EXPRS):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(os.path.dirname(tex_path('earth_day.jpg')), '..', 'faces', f'{ex}.png'), check_existing=True)
        L.new(uv.outputs['UV'], t.inputs['Vector'])
        if prev is None: prev = t.outputs['Color']; continue
        cmp = N.new('ShaderNodeMath'); cmp.operation = 'COMPARE'; cmp.inputs[1].default_value = k; cmp.inputs[2].default_value = .5
        L.new(val.outputs[0], cmp.inputs[0])
        mx = N.new('ShaderNodeMixRGB'); L.new(cmp.outputs[0], mx.inputs['Fac']); L.new(prev, mx.inputs[1]); L.new(t.outputs['Color'], mx.inputs[2]); prev = mx.outputs[0]
    L.new(prev, bs.inputs['Base Color']); L.new(bs.outputs[0], o.inputs[0]); return m

def _cloth(name, color, stripe=None, scale=9.0):
    m = bpy.data.materials.new(name); nt, N, L = nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .8; bs.inputs['Sheen Weight'].default_value = .4
    if stripe:
        tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = scale
        L.new(tc.outputs['Object'], wv.inputs['Vector']); st = N.new('ShaderNodeMath'); st.operation = 'GREATER_THAN'; st.inputs[1].default_value = .5
        L.new(wv.outputs['Fac'], st.inputs[0]); mx = N.new('ShaderNodeMixRGB'); L.new(st.outputs[0], mx.inputs['Fac'])
        mx.inputs[1].default_value = (*color, 1); mx.inputs[2].default_value = (*stripe, 1); L.new(mx.outputs[0], bs.inputs['Base Color'])
    else: bs.inputs['Base Color'].default_value = (*color, 1)
    L.new(bs.outputs[0], o.inputs[0]); return m

def character(who='kai', loc=(0, 0, 0), height=1.0):
    """a cartoon cast member (head ~ 0.45 of the height, like the reference). returns (root, parts):
    parts = head, face_mat, arm_l, arm_r, leg_l, leg_r, body. Pose arms with rotation_euler on the arm empties (pivot at the shoulder)."""
    c = CAST[who]; root = link(bpy.data.objects.new(f'{who}', None)); root.location = loc; root.scale = (height, height, height)
    ink = mat_principled(f'{who}_ink', (.03, .03, .035), .6)
    # body
    bpy.ops.mesh.primitive_cylinder_add(radius=.12, depth=.32, location=(0, 0, .42)); body = bpy.context.object; body.parent = root
    bev = body.modifiers.new('b', 'BEVEL'); bev.width = .05; bev.segments = 6; body.data.materials.append(_cloth(f'{who}_shirt', c['shirt'], c['stripe'])); smooth(body, 1)
    bpy.ops.mesh.primitive_cylinder_add(radius=.115, depth=.08, location=(0, 0, .24)); hip = bpy.context.object; hip.parent = root; hip.data.materials.append(mat_principled(f'{who}_pants', c['pants'], .7))
    # legs and arms: thin dark sticks (pivot empties so they can swing)
    parts = {'body': body}
    for side, nm in ((-1, 'leg_l'), (1, 'leg_r')):
        piv = link(bpy.data.objects.new(f'{who}_{nm}', None), root); piv.location = (side * .055, 0, .22)
        bpy.ops.mesh.primitive_cylinder_add(radius=.018, depth=.22, location=(0, 0, -.11)); lg = bpy.context.object; lg.parent = piv; lg.data.materials.append(ink)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.04, location=(side * .01, -.02, -.23)); ft = bpy.context.object; ft.scale = (1, 1.6, .6); ft.parent = piv; ft.data.materials.append(ink)
        parts[nm] = piv
    for side, nm in ((-1, 'arm_l'), (1, 'arm_r')):
        piv = link(bpy.data.objects.new(f'{who}_{nm}', None), root); piv.location = (side * .125, 0, .55)
        bpy.ops.mesh.primitive_cylinder_add(radius=.016, depth=.24, location=(0, 0, -.12)); ar = bpy.context.object; ar.parent = piv; ar.data.materials.append(ink)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.03, location=(0, 0, -.25)); hd = bpy.context.object; hd.parent = piv; hd.data.materials.append(ink)
        piv.rotation_euler = (0, side * math.radians(12), 0); parts[nm] = piv
    # neck + big head with the face texture
    bpy.ops.mesh.primitive_cylinder_add(radius=.025, depth=.06, location=(0, 0, .6)); nk = bpy.context.object; nk.parent = root; nk.data.materials.append(ink)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.22, segments=64, ring_count=32, location=(0, 0, .8)); head = bpy.context.object; head.parent = root
    head.scale = (1, .95, .92); head.rotation_euler = (0, 0, math.radians(-90)); fm = _face_mat(who); head.data.materials.append(fm); smooth(head, 1); parts['head'] = head; parts['face_mat'] = fm
    # hair
    hm = mat_principled(f'{who}_hair', c['hair_c'], .75)
    if c['hair'] == 'curly':
        for k in range(26):
            a = k / 26 * 2 * math.pi; z = .93 + .06 * math.sin(3 * a)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.06, location=(.17 * math.cos(a), .14 * math.sin(a) + .03, z)); b = bpy.context.object; b.parent = root; b.data.materials.append(hm)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.2, location=(0, .03, .9)); cap = bpy.context.object; cap.scale = (1, 1, .55); cap.parent = root; cap.data.materials.append(hm)
    elif c['hair'] == 'spiky':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.215, location=(0, .03, .86)); cap = bpy.context.object; cap.scale = (1.02, 1, .62); cap.parent = root; cap.data.materials.append(hm)
        for k in range(9):
            a = math.radians(-70 + k * 17.5); bpy.ops.mesh.primitive_cone_add(radius1=.05, depth=.14, location=(.15 * math.sin(a), .05 + .06 * math.cos(a), .99))
            sp = bpy.context.object; sp.rotation_euler = (math.radians(-25), math.radians(35 * math.sin(a)), 0); sp.parent = root; sp.data.materials.append(hm)
    elif c['hair'] == 'beanie':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.225, location=(0, .02, .88)); cap = bpy.context.object; cap.scale = (1, 1, .7); cap.parent = root
        cap.data.materials.append(_cloth(f'{who}_beanie', c['hair_c'], (min(1, c['hair_c'][0] * .8), c['hair_c'][1] * .8, c['hair_c'][2] * .8), 28))
    else:   # bob
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.235, location=(0, .04, .82)); cap = bpy.context.object; cap.scale = (1.02, 1, .85); cap.parent = root; cap.data.materials.append(hm)
    for o in (cap,): smooth(o, 1)
    return root, parts

def set_expr(parts, frame, expr):
    """switch a character's face at a frame (instant, like the reference's quick reaction cuts)"""
    v = parts['face_mat'].node_tree.nodes['expr'].outputs[0]; v.default_value = EXPRS.index(expr); v.keyframe_insert('default_value', frame=frame)
    for fc in getattr(parts['face_mat'].node_tree.animation_data.action, 'fcurves', []):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def talk(parts, f0, f1, amp=6):
    """small head bobs while a character speaks"""
    h = parts['head']; base = tuple(h.rotation_euler)
    for k, f in enumerate(range(f0, f1, 5)): h.rotation_euler = (base[0] + math.radians(amp * (k % 2)), base[1], base[2] + math.radians(amp * .5 * ((k + 1) % 2))); h.keyframe_insert('rotation_euler', frame=f)
    h.rotation_euler = base; h.keyframe_insert('rotation_euler', frame=f1)

# ---------------------------------------------------------------- humpback whale (procedural, reusable)
def _loft(name, ts, xs, hs_up, hs_lo, ws, zc, th0, th1, nseg=40, cap0=False, cap1=False):
    """surface of elliptical cross-sections along X. ring k at x=xs[k]: y = w cos(th), z = zc + (h_up if sin>0 else h_lo) sin(th), th in [th0, th1]"""
    import bmesh as _bm
    me = bpy.data.meshes.new(name); bm = _bm.new(); rings = []
    for k in range(len(ts)):
        ring = []
        for j in range(nseg + 1):
            th = th0 + (th1 - th0) * j / nseg; s = math.sin(th); hz = hs_up[k] if s >= 0 else hs_lo[k]
            ring.append(bm.verts.new((xs[k], ws[k] * math.cos(th), zc[k] + hz * s)))
        rings.append(ring)
    full = abs((th1 - th0) - 2 * math.pi) < 1e-6
    for k in range(len(rings) - 1):
        for j in range(nseg if not full else nseg):
            a, b = rings[k][j], rings[k][j + 1]; c, d = rings[k + 1][j + 1], rings[k + 1][j]
            if len({a, b, c, d}) == 4: bm.faces.new((a, b, c, d))
    if full: _bm.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me); bm.free(); ob = link(bpy.data.objects.new(name, me))
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def mat_whale_skin(name='whale_skin', top=(.025, .03, .036), belly=(.55, .57, .6), belly_z=-1.1, mottle=.5):
    """humpback skin: near-black back, pale mottled belly/throat, fine wrinkles; uses object-local Z (normalized by the whale height)"""
    m = bpy.data.materials.new(name); nt, N, L = nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .5; bs.inputs['Coat Weight'].default_value = .12; bs.inputs['Coat Roughness'].default_value = .3
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nz.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = mottle; L.new(sep.outputs['Z'], ad.inputs[2])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = belly_z + mottle * .5 + .08; mr.inputs['From Max'].default_value = belly_z + mottle * .5 - .12
    L.new(ad.outputs[0], mr.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (*top, 1); mx.inputs[2].default_value = (*belly, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 40; n2.inputs['Detail'].default_value = 10; L.new(tc.outputs['Object'], n2.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .18; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def mat_pleats(name='whale_pleats', base=(.7, .7, .7), groove=(.12, .1, .1), stripes=26.0):
    """ventral throat grooves: pale skin with dark longitudinal grooves (run chin to navel), stripes across local Y"""
    m = bpy.data.materials.new(name); nt, N, L = nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .4; bs.inputs['Coat Weight'].default_value = .3
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = stripes; wv.inputs['Distortion'].default_value = 1.5; wv.inputs['Detail'].default_value = 2
    L.new(tc.outputs['Object'], wv.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .75; mr.inputs['From Max'].default_value = .95; L.new(wv.outputs['Fac'], mr.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; L.new(tc.outputs['Object'], nz.inputs[0])
    m1 = N.new('ShaderNodeMixRGB'); L.new(nz.outputs['Fac'], m1.inputs['Fac']); m1.inputs[1].default_value = (*base, 1); m1.inputs[2].default_value = (base[0] * .55, base[1] * .55, base[2] * .58, 1)
    mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac']); L.new(m1.outputs[0], mx.inputs[1]); mx.inputs[2].default_value = (*groove, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.invert = True; L.new(mr.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def humpback(length=14.0, gape_deg=0.0, pouch=0.0, name='humpback', seed=3, skin_top=(.025, .03, .036)):
    """humpback whale (Megaptera novaeangliae) built to real proportions: body ~L, pectoral fins ~1/3 L with white undersides and
    scalloped leading edges, knobby tubercles on the rostrum and lower jaw, small dorsal fin on a hump at ~2/3 back, wide flukes,
    ventral throat grooves. gape_deg opens the lower jaw (lunge feeding, up to ~80 deg); pouch (0-1) balloons the throat with engulfed water.
    The whale points along +X, centered at the origin. Returns (root, info) with info['mouth'] = mouth center (world)."""
    import random as _r
    rnd = _r.Random(seed); Lm = length
    root = link(bpy.data.objects.new(name, None))
    skin = mat_whale_skin(f'{name}_skin', top=skin_top); pleat = mat_pleats(f'{name}_pleats')
    white = mat_principled(f'{name}_white', (.78, .8, .82), .4, coat=.3)
    inner = mat_principled(f'{name}_mouth', (.32, .1, .1), .55); palate = mat_principled(f'{name}_palate', (.06, .05, .05), .6)
    baleen = mat_principled(f'{name}_baleen', (.04, .035, .03), .7)
    # profile keys: t from tail (0) to snout (1): (t, half-height, half-width)
    K = [(0.0, .01, .006), (.06, .028, .012), (.14, .045, .026), (.24, .072, .055), (.36, .102, .09), (.48, .122, .112), (.6, .13, .118),
         (.7, .124, .114), (.78, .11, .104), (.86, .088, .088), (.93, .06, .068), (.98, .03, .045), (1.0, .01, .028)]
    def prof(t):
        for (t0, h0, w0), (t1, h1, w1) in zip(K, K[1:]):
            if t <= t1: u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); return h0 + (h1 - h0) * u, w0 + (w1 - w0) * u
        return K[-1][1], K[-1][2]
    TH = .72   # jaw hinge (corner of the mouth, just in front of the eye)
    def xs_(t): return (t - .5) * Lm
    def zc_(t): return Lm * (-.012 * max(0, (t - .6) / .4) ** 2)
    def pouchf(t): return 1 + pouch * 1.3 * math.sin(math.pi * min(1, max(0, (t - .42) / (.96 - .42)))) ** .8
    # rear body (closed ring)
    tsb = [i / 60 * TH for i in range(61)]
    hb = [prof(t)[0] * Lm for t in tsb]; wb = [prof(t)[1] * Lm for t in tsb]
    body = _loft(f'{name}_body', tsb, [xs_(t) for t in tsb], hb, [h * (pouchf(t) if t > .42 else 1) for t, h in zip(tsb, hb)], wb, [zc_(t) for t in tsb], 0, 2 * math.pi, 48)
    body.data.materials.append(skin); body.parent = root
    # throat grooves on the rear belly (a slightly larger lower shell)
    tsp = [t for t in tsb if t >= .44]
    pl = _loft(f'{name}_pleats_rear', tsp, [xs_(t) for t in tsp], [0] * len(tsp), [prof(t)[0] * Lm * pouchf(t) * 1.006 for t in tsp], [prof(t)[1] * Lm * .93 for t in tsp], [zc_(t) for t in tsp], math.pi * 1.18, math.pi * 1.82, 24)
    pl.data.materials.append(pleat); pl.parent = root
    # cap the throat behind the hinge (dark gullet seen through an open mouth)
    hx = xs_(TH); hz = zc_(TH)
    # upper jaw (rostrum): top half + flat palate
    tsu = [TH + i / 30 * (1 - TH) for i in range(31)]
    hu = [prof(t)[0] * Lm * (.62 + .38 * (1 - (t - TH) / (1 - TH))) for t in tsu]; wu = [prof(t)[1] * Lm for t in tsu]
    up = _loft(f'{name}_upper', tsu, [xs_(t) for t in tsu], hu, hu, wu, [zc_(t) for t in tsu], 0, math.pi, 32)
    up.data.materials.append(skin); up.parent = root
    sol = up.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = Lm * .006; sol.material_offset = 1; up.data.materials.append(palate)
    # lower jaw: bottom half (bowl), hinged at (hx, hz); grooves on its underside
    tsl = tsu; hl = [prof(t)[0] * Lm * pouchf(t) for t in tsl]; wl = [prof(t)[1] * Lm * 1.02 for t in tsl]
    jaw = link(bpy.data.objects.new(f'{name}_jawpivot', None), root); jaw.location = (hx, 0, hz)
    lo = _loft(f'{name}_lower', tsl, [xs_(t) - hx for t in tsl], hl, hl, wl, [zc_(t) - hz for t in tsl], math.pi, 2 * math.pi, 32)
    lo.data.materials.append(pleat); lo.parent = jaw
    sol2 = lo.modifiers.new('sol', 'SOLIDIFY'); sol2.thickness = Lm * .006; sol2.material_offset = 1; lo.data.materials.append(inner)
    # tongue (soft pink mound inside the lower jaw)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16); tg = bpy.context.object; tg.parent = jaw
    tg.location = (Lm * .1, 0, -prof(.8)[0] * Lm * pouchf(.8) * .55); tg.scale = (Lm * .1, Lm * .065, Lm * .03); tg.data.materials.append(inner); smooth(tg, 1)
    jaw.rotation_euler = (0, math.radians(gape_deg), 0)
    # gullet cap
    bpy.ops.mesh.primitive_circle_add(vertices=48, fill_type='NGON', radius=1); cp = bpy.context.object; cp.parent = root
    cp.location = (hx - Lm * .005, 0, hz); cp.rotation_euler = (0, math.radians(90), 0); cp.scale = (prof(TH)[0] * Lm * .98, prof(TH)[1] * Lm * .98, 1)
    cp.data.materials.append(mat_principled(f'{name}_gullet', (.02, .008, .008), .8))
    # baleen: dark fringed plates hanging from both sides of the upper jaw
    for side in (-1, 1):
        for i in range(34):
            t = TH + .015 + (1 - TH - .05) * i / 33; ww = prof(t)[1] * Lm * .9; ln = prof(t)[0] * Lm * (.55 if gape_deg > 5 else .3)
            bpy.ops.mesh.primitive_cube_add(size=1); b = bpy.context.object; b.parent = root
            b.location = (xs_(t), side * ww, zc_(t) - ln * .5); b.scale = (Lm * .006, Lm * .004, ln); b.rotation_euler = (side * .12, 0, 0)
            b.data.materials.append(baleen)
    # tubercles (knobs) on the rostrum and the chin
    tub = mat_principled(f'{name}_tub', tuple(v * 1.2 for v in skin_top), .55)
    for i in range(46):
        t = TH + .04 + (1 - TH - .06) * rnd.random(); h_, w_ = prof(t); th = math.radians(rnd.uniform(25, 155))
        r = Lm * rnd.uniform(.004, .007); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=r); k = bpy.context.object; k.parent = root
        hh = h_ * Lm * (.62 + .38 * (1 - (t - TH) / (1 - TH))); k.location = (xs_(t), w_ * Lm * math.cos(th), zc_(t) + hh * math.sin(th)); k.data.materials.append(tub)
    for i in range(10):   # knobs on the chin tip (move with the jaw)
        t = .93 + .06 * rnd.random(); th = math.radians(rnd.uniform(220, 320)); h_, w_ = prof(t)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=Lm * .006); k = bpy.context.object; k.parent = jaw
        k.location = (xs_(t) - hx, w_ * Lm * math.cos(th), zc_(t) - hz + h_ * Lm * pouchf(t) * math.sin(th)); k.data.materials.append(tub)
    # pectoral fins: ~1/3 of body length, mostly white, bumpy leading edge, swept back and down
    for side in (-1, 1):
        piv = link(bpy.data.objects.new(f'{name}_fin{side}', None), root); piv.location = (xs_(.66), side * prof(.66)[1] * Lm * .8, zc_(.66) - prof(.66)[0] * Lm * .45)
        fl = Lm * .32
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24); f = bpy.context.object; f.parent = piv
        f.scale = (Lm * .035, fl / 2, Lm * .007); f.location = (0, side * fl / 2, 0); f.data.materials.append(white); smooth(f, 1)
        for j in range(9):   # scalloped bumps along the leading edge
            yy = fl * (.12 + .8 * j / 8); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=Lm * .0065 * (1 - .4 * j / 8))
            b = bpy.context.object; b.parent = piv; b.location = (Lm * .033 * math.sqrt(max(0, 1 - ((yy - fl / 2) / (fl / 2)) ** 2)), side * yy, 0); b.data.materials.append(white)
        piv.rotation_euler = (side * math.radians(-28), math.radians(8), side * math.radians(-38))
    # dorsal fin on a hump
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=Lm * .03, depth=Lm * .035); d = bpy.context.object; d.parent = root
    d.location = (xs_(.33), 0, zc_(.33) + prof(.33)[0] * Lm * .95); d.scale = (1.6, .35, 1); d.rotation_euler = (0, math.radians(-35), 0); d.data.materials.append(skin); smooth(d, 1)
    # flukes: two swept lobes, white-patterned underside (dark top)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20); fk = bpy.context.object; fk.parent = root
        fk.scale = (Lm * .045, Lm * .14, Lm * .006); fk.location = (xs_(.01) - Lm * .02, side * Lm * .12, zc_(0)); fk.rotation_euler = (0, 0, side * math.radians(-28))
        fk.data.materials.append(skin); smooth(fk, 1)
    # eye
    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=Lm * .006); e = bpy.context.object; e.parent = root
        e.location = (xs_(TH - .015), side * prof(TH)[1] * Lm * .99, zc_(TH) - prof(TH)[0] * Lm * .15); e.data.materials.append(mat_principled(f'{name}_eye', (.01, .01, .01), .1, coat=1))
    for o in (body, pl, up, lo): smooth(o, 1)
    bpy.context.view_layer.update()
    mouth = root.matrix_world @ Vector((xs_(.88), 0, zc_(.88)))
    return root, {'mouth': mouth, 'hinge': (hx, hz), 'jaw': jaw}

# ------------------------------------------------------------------ animals: great white shark + hippopotamus (stylized, real proportions)
def _fin(name, pts, thick, parent=None, mat=None, sub=2):
    """a flat fin from a 2D outline [(x, z), ...] in the XZ plane, given thickness (Y), smoothed"""
    import bmesh as _bm
    me = bpy.data.meshes.new(name); bm = _bm.new(); vs = [bm.verts.new((x, 0, z)) for x, z in pts]; f = bm.faces.new(vs)
    r = _bm.ops.extrude_face_region(bm, geom=[f]); nv = [g for g in r['geom'] if isinstance(g, _bm.types.BMVert)]
    _bm.ops.translate(bm, verts=nv, vec=(0, thick, 0)); _bm.ops.translate(bm, verts=bm.verts, vec=(0, -thick / 2, 0))
    _bm.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me), parent)
    if mat: ob.data.materials.append(mat)
    smooth(ob, sub); return ob

def great_white(length=5.0, gape_deg=0.0, name='gws', seed=5):
    """great white shark (Carcharodon carcharias) to real proportions: conical snout, deepest under the first dorsal fin,
    big triangular first dorsal, long falcate pectorals, 5 gill slits, keeled tail stalk, near-symmetric crescent tail,
    small 2nd dorsal/anal/pelvic fins, black eye, sharp grey-over-white countershading line, underslung mouth whose lower jaw
    opens by gape_deg, rows of white triangular teeth. Points along +X, centered at the origin. Returns (root, info)."""
    import random as _r
    rnd = _r.Random(seed); Lm = length; root = link(bpy.data.objects.new(name, None))
    skin = mat_whale_skin(f'{name}_skin', top=(.16, .18, .2), belly=(.86, .87, .87), belly_z=-.03 * Lm, mottle=.06 * Lm)
    skinj = mat_whale_skin(f'{name}_skinj', top=(.16, .18, .2), belly=(.86, .87, .87), belly_z=.03 * Lm, mottle=.02 * Lm)
    finm = mat_principled(f'{name}_fin', (.13, .15, .17), .45, coat=.2)
    gum = mat_principled(f'{name}_gum', (.45, .12, .13), .45, coat=.3); cav = mat_principled(f'{name}_cav', (.08, .015, .02), .7)
    tooth = mat_principled(f'{name}_tooth', (.92, .9, .84), .3, coat=.5)
    K = [(0.0, .016, .012), (.08, .028, .022), (.2, .055, .044), (.34, .085, .068), (.48, .103, .083), (.58, .106, .086),
         (.7, .098, .082), (.8, .082, .072), (.88, .062, .058), (.94, .042, .04), (.98, .022, .022), (1.0, .006, .006)]
    def prof(t):
        for (t0, h0, w0), (t1, h1, w1) in zip(K, K[1:]):
            if t <= t1: u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); return h0 + (h1 - h0) * u, w0 + (w1 - w0) * u
        return K[-1][1], K[-1][2]
    xs_ = lambda t: (t - .5) * Lm
    zc_ = lambda t: Lm * .012 * max(0, (t - .75) / .25) ** 1.5      # snout tip slightly up
    TH, JT, A = .80, .935, .42     # jaw hinge, lower-jaw tip, split angle below the midline (rad)
    tsb = [i / 50 * TH for i in range(51)]
    body = _loft(f'{name}_body', tsb, [xs_(t) for t in tsb], [prof(t)[0] * Lm for t in tsb], [prof(t)[0] * Lm for t in tsb],
                 [prof(t)[1] * Lm for t in tsb], [zc_(t) for t in tsb], 0, 2 * math.pi, 48)
    body.data.materials.append(skin); body.parent = root
    tsu = [TH + i / 30 * (1 - TH) for i in range(31)]
    up = _loft(f'{name}_head', tsu, [xs_(t) for t in tsu], [prof(t)[0] * Lm for t in tsu], [prof(t)[0] * Lm for t in tsu],
               [prof(t)[1] * Lm for t in tsu], [zc_(t) for t in tsu], -A, math.pi + A, 40)
    up.data.materials.append(skin); up.parent = root
    s1 = up.modifiers.new('sol', 'SOLIDIFY'); s1.thickness = Lm * .004; s1.material_offset = 1; up.data.materials.append(gum)
    tsn = [JT + i / 10 * (1 - JT) for i in range(11)]     # underside of the overhanging snout
    sn = _loft(f'{name}_snoutlo', tsn, [xs_(t) for t in tsn], [prof(t)[0] * Lm for t in tsn], [prof(t)[0] * Lm for t in tsn],
               [prof(t)[1] * Lm for t in tsn], [zc_(t) for t in tsn], math.pi + A - .05, 2 * math.pi - A + .05, 16)
    sn.data.materials.append(skin); sn.parent = root
    hx, hz = xs_(TH), zc_(TH) - prof(TH)[0] * Lm * .35
    jaw = link(bpy.data.objects.new(f'{name}_jaw', None), root); jaw.location = (hx, 0, hz)
    tsl = [TH + i / 24 * (JT - TH) for i in range(25)]
    lo = _loft(f'{name}_lower', tsl, [xs_(t) - hx for t in tsl], [prof(t)[0] * Lm * .98 for t in tsl], [prof(t)[0] * Lm * .98 for t in tsl],
               [prof(t)[1] * Lm * .97 for t in tsl], [zc_(t) - hz for t in tsl], math.pi + A - .08, 2 * math.pi - A + .08, 24)
    lo.data.materials.append(skinj); lo.parent = jaw
    s2 = lo.modifiers.new('sol', 'SOLIDIFY'); s2.thickness = Lm * .004; s2.material_offset = 1; lo.data.materials.append(gum)
    # dark throat cavity behind the teeth
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16); cv = bpy.context.object; cv.parent = root
    cv.location = (xs_(.84), 0, zc_(.84) - prof(.84)[0] * Lm * .15); cv.scale = (Lm * .06, prof(.84)[1] * Lm * .85, prof(.84)[0] * Lm * .6); cv.data.materials.append(cav)
    jaw.rotation_euler = (0, math.radians(gape_deg), 0)
    # teeth: triangles along the upper rim (point down) and the lower rim (point up)
    def tri(loc, size, down, par):
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=size * .45, depth=size, location=loc); t_ = bpy.context.object
        t_.scale = (1, .35, 1); t_.rotation_euler = (math.pi if down else 0, 0, 0); t_.parent = par; t_.data.materials.append(tooth); return t_
    rim = lambda t, th, k=1.0: (xs_(t), prof(t)[1] * Lm * k * math.cos(th), zc_(t) + prof(t)[0] * Lm * k * math.sin(th))
    n = 13
    for i in range(n):          # upper: both side rims then the front arc under the snout
        t = TH + .03 + (JT - TH - .03) * i / (n - 1); sz = Lm * (.012 + .008 * i / (n - 1))
        for th in (-A, math.pi + A):
            x, y, z = rim(t, th, .96); tri((x, y, z - sz * .45), sz, True, root)
    for j in range(9):
        th = math.pi + A + (math.pi - 2 * A) * (j + .5) / 9; x, y, z = rim(JT, th, .93); tri((x, y, z - Lm * .011), Lm * .022, True, root)
    for i in range(n):          # lower jaw teeth (narrower, pointing up), parented to the jaw
        t = TH + .04 + (JT - TH - .05) * i / (n - 1); sz = Lm * (.01 + .007 * i / (n - 1))
        for th in (math.pi + A - .08, 2 * math.pi - A + .08):
            x, y, z = rim(t, th, .94); tri((x - hx, y, z - hz + sz * .45), sz, False, jaw)
    for j in range(7):
        th = math.pi + A + (math.pi - 2 * A) * (j + .5) / 7; x, y, z = rim(JT - .004, th, .9); tri((x - hx, y, z - hz + Lm * .009), Lm * .018, False, jaw)
    # fins (outline in XZ; local origin at the fin root)
    h58 = prof(.58)[0] * Lm
    d1 = _fin(f'{name}_dorsal', [(Lm * .1, 0), (Lm * .02, Lm * .07), (-Lm * .04, Lm * .125), (-Lm * .055, Lm * .12), (-Lm * .045, Lm * .06), (-Lm * .07, 0)], Lm * .012, root, finm)
    d1.location = (xs_(.6), 0, zc_(.6) + h58 * .9)
    d2 = _fin(f'{name}_dorsal2', [(Lm * .015, 0), (-Lm * .01, Lm * .025), (-Lm * .02, 0)], Lm * .006, root, finm); d2.location = (xs_(.17), 0, prof(.17)[0] * Lm * .9)
    an = _fin(f'{name}_anal', [(Lm * .015, 0), (-Lm * .012, -Lm * .022), (-Lm * .02, 0)], Lm * .006, root, finm); an.location = (xs_(.16), 0, -prof(.16)[0] * Lm * .9)
    # crescent tail: two near-equal lobes (upper a bit longer)
    cf = _fin(f'{name}_caudal', [(Lm * .03, Lm * .01), (-Lm * .07, Lm * .2), (-Lm * .1, Lm * .2), (-Lm * .045, Lm * .04), (-Lm * .045, -Lm * .03),
                                 (-Lm * .085, -Lm * .16), (-Lm * .06, -Lm * .165), (Lm * .03, -Lm * .01)], Lm * .01, root, finm)
    cf.location = (xs_(0) + Lm * .01, 0, 0)
    for side in (-1, 1):
        piv = link(bpy.data.objects.new(f'{name}_pec{side}', None), root)
        piv.location = (xs_(.7), side * prof(.7)[1] * Lm * .75, -prof(.7)[0] * Lm * .55)
        pf = _fin(f'{name}_pecf{side}', [(Lm * .05, 0), (-Lm * .02, -Lm * .19), (-Lm * .055, -Lm * .2), (-Lm * .035, -Lm * .09), (-Lm * .04, 0)], Lm * .012, piv, finm)
        piv.rotation_euler = (side * math.radians(62), math.radians(-10), side * math.radians(-12))
        pv = link(bpy.data.objects.new(f'{name}_pel{side}', None), root); pv.location = (xs_(.33), side * prof(.33)[1] * Lm * .6, -prof(.33)[0] * Lm * .8)
        _fin(f'{name}_pelf{side}', [(Lm * .02, 0), (-Lm * .02, -Lm * .04), (-Lm * .035, -Lm * .035), (-Lm * .02, 0)], Lm * .007, pv, finm)
        pv.rotation_euler = (side * math.radians(50), 0, 0)
        # caudal keel
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); kl = bpy.context.object; kl.parent = root
        kl.location = (xs_(.06), side * prof(.06)[1] * Lm * .9, 0); kl.scale = (Lm * .05, Lm * .006, Lm * .008); kl.data.materials.append(skin)
        # 5 gill slits (dark curved lines ahead of the pectoral fin)
        for g in range(5):
            t = .73 + g * .016; hh = prof(t)[0] * Lm; ww = prof(t)[1] * Lm
            bpy.ops.mesh.primitive_cube_add(size=1); gs = bpy.context.object; gs.parent = root
            gs.location = (xs_(t), side * ww * .985, zc_(t) - hh * .05); gs.scale = (Lm * .0035, Lm * .002, hh * 1.05); gs.rotation_euler = (side * math.radians(-8), math.radians(8), 0)
            gs.data.materials.append(cav); smooth(gs, 1)
        # eye: black, round, no visible white
        t = .905; hh = prof(t)[0] * Lm; ww = prof(t)[1] * Lm
        bpy.ops.mesh.primitive_uv_sphere_add(radius=Lm * .0075); e = bpy.context.object; e.parent = root
        e.location = (xs_(t), side * ww * .93, zc_(t) + hh * .28); e.data.materials.append(mat_principled(f'{name}_eye', (.005, .005, .006), .05, coat=1))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=Lm * .002); nb = bpy.context.object; nb.parent = root   # nostril
        nb.location = (xs_(.97), side * prof(.97)[1] * Lm * .7, zc_(.97) - prof(.97)[0] * Lm * .55); nb.data.materials.append(cav)
    for o in (body, up, lo, sn): smooth(o, 1)
    bpy.context.view_layer.update()
    return root, {'mouth': root.matrix_world @ Vector((xs_(.88), 0, zc_(.88) - prof(.88)[0] * Lm * .4)), 'jaw': jaw}

def hippo(gape_deg=0.0, name='hippo', stride=0.0, submerge=None, wet=True, head_up=0.0):
    """common hippopotamus (Hippopotamus amphibius), adult male to scale (~3.9 m nose to tail, ~1.5 m at the shoulder):
    barrel body on short legs (4 toes), massive head with a broad muzzle, eyes/ears/nostrils high on the head, jaws that open up to
    ~150 deg (gape_deg), huge curved lower canines (tusks), forward-pointing lower incisors, smaller upper canines, pink mouth.
    Grey-brown skin with pinkish tones around the eyes, ears, mouth and underside. Faces +X, feet on z=0. stride (-1..1) swings the legs.
    Returns (root, info)."""
    root = link(bpy.data.objects.new(name, None))
    skin = mat_whale_skin(f'{name}_skin', top=(.075, .06, .062), belly=(.3, .17, .16), belly_z=.55, mottle=.18)
    skinh = mat_whale_skin(f'{name}_skinh', top=(.08, .065, .066), belly=(.34, .19, .18), belly_z=.86, mottle=.12)
    skinj = mat_whale_skin(f'{name}_skinj', top=(.34, .19, .18), belly=(.12, .09, .09), belly_z=-.2, mottle=.08)
    for m in (skin, skinh, skinj):
        b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Roughness'].default_value = .32 if wet else .6; b.inputs['Coat Weight'].default_value = .45 if wet else .1
    skinl = mat_whale_skin(f'{name}_skinl', top=(.085, .068, .068), belly=(.2, .13, .13), belly_z=-.4, mottle=.1)
    skint = mat_principled(f'{name}_skint', (.08, .064, .064), .35 if wet else .6, coat=.45 if wet else .1)
    mouth = mat_pbr('organ', f'{name}_mouth'); mouth.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.62, .25, .27, 1)
    ivory = mat_principled(f'{name}_ivory', (.88, .82, .68), .35, coat=.4); dark = mat_principled(f'{name}_dark', (.02, .015, .015), .2, coat=1)
    # body: (x, half-height up, half-height down, half-width, center z)
    B = [(-1.95, .1, .1, .1, 1.0), (-1.85, .44, .46, .44, 1.0), (-1.6, .58, .66, .62, 1.0), (-1.0, .62, .74, .7, 1.0), (-.2, .62, .76, .74, 1.0),
         (.6, .63, .74, .72, 1.03), (1.15, .6, .66, .64, 1.07), (1.5, .52, .54, .54, 1.1), (1.72, .5, .5, .5, 1.1)]
    body = _loft(f'{name}_body', list(range(len(B))), [b[0] for b in B], [b[1] for b in B], [b[2] for b in B], [b[3] for b in B], [b[4] for b in B], 0, 2 * math.pi, 48)
    body.data.materials.append(skin); body.parent = root
    # head: (x, up, down, width, zc)
    Hd = [(1.6, .5, .48, .5, 1.1), (1.85, .46, .42, .47, 1.08), (2.05, .38, .36, .39, 1.0), (2.25, .34, .32, .37, .95), (2.45, .38, .33, .47, .92),
          (2.62, .37, .32, .48, .9), (2.76, .28, .26, .43, .9), (2.84, .12, .12, .27, .9), (2.86, .02, .02, .1, .9)]
    _before = set(bpy.data.objects)
    up = _loft(f'{name}_upper', list(range(len(Hd))), [h[0] for h in Hd], [h[1] for h in Hd], [h[1] for h in Hd], [h[3] for h in Hd], [h[4] for h in Hd], -.05, math.pi + .05, 40)
    up.data.materials.append(skinh); up.parent = root
    s1 = up.modifiers.new('sol', 'SOLIDIFY'); s1.thickness = .03; s1.material_offset = 1; up.data.materials.append(mouth)
    hx, hz = 1.8, 1.05
    jaw = link(bpy.data.objects.new(f'{name}_jaw', None), root); jaw.location = (hx, 0, hz)
    lo = _loft(f'{name}_lower', list(range(len(Hd))), [h[0] - hx for h in Hd], [h[2] for h in Hd], [h[2] for h in Hd], [h[3] * .98 for h in Hd], [h[4] - hz for h in Hd], math.pi - .05, 2 * math.pi + .05, 40)
    lo.data.materials.append(skinj); lo.parent = jaw
    s2 = lo.modifiers.new('sol', 'SOLIDIFY'); s2.thickness = .03; s2.material_offset = 1; lo.data.materials.append(mouth)
    # tongue + throat
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16); tg = bpy.context.object; tg.parent = jaw
    tg.location = (.45, 0, -.2); tg.scale = (.45, .28, .1); tg.data.materials.append(mouth); smooth(tg, 1)
    bpy.ops.mesh.primitive_circle_add(vertices=40, fill_type='NGON', radius=1); cp = bpy.context.object; cp.parent = root
    cp.location = (1.66, 0, 1.08); cp.rotation_euler = (0, math.radians(90), 0); cp.scale = (.45, .45, 1); cp.data.materials.append(mat_principled(f'{name}_gullet', (.12, .02, .03), .8))
    def tusk(par, loc, length, r, rot, curve=.35):
        """a curved tooth: tapered cylinder bent with a SimpleDeform"""
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r, radius2=r * .12, depth=length, end_fill_type='NGON'); t_ = bpy.context.object
        for v in t_.data.vertices: v.co.z += length / 2
        bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
        sd = t_.modifiers.new('bend', 'SIMPLE_DEFORM'); sd.deform_method = 'BEND'; sd.angle = curve; sd.deform_axis = 'Y'
        t_.location = loc; t_.rotation_euler = tuple(math.radians(a) for a in rot); t_.parent = par; t_.data.materials.append(ivory); smooth(t_, 1); return t_
    for side in (-1, 1):
        tusk(jaw, (.72, side * .38, -.12), .5 if gape_deg > 20 else .2, .085, (side * -12, -18, 0), .6)   # closed: hidden behind the lips            # lower canines: up, outward, curving back
        tusk(jaw, (.98, side * .12, -.16), .26, .032, (0, 72, side * 8), .1)               # lower incisors: forward
        tusk(jaw, (.93, side * .25, -.16), .22, .03, (0, 66, side * 15), .1)
        tusk(root, (2.55, side * .4, .9), .16, .04, (180 + side * 8, 15, 0), .3)      # upper canines: down
        # eyes on raised turrets, ears, nostrils
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.11); tr = bpy.context.object; tr.parent = root
        tr.location = (2.0, side * .27, 1.4); tr.scale = (1, .8, .75); tr.data.materials.append(skint); smooth(tr, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.045); e = bpy.context.object; e.parent = root
        e.location = (2.06, side * .33, 1.44); e.data.materials.append(dark)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.055); ea = bpy.context.object; ea.parent = root
        ea.location = (1.78, side * .24, 1.6); ea.scale = (.5, .6, 1.1); ea.rotation_euler = (side * math.radians(-25), 0, 0); ea.data.materials.append(skint); smooth(ea, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.07); nb = bpy.context.object; nb.parent = root
        nb.location = (2.66, side * .14, 1.25); nb.scale = (1.2, .8, .5); nb.data.materials.append(skint); smooth(nb, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.03); ns = bpy.context.object; ns.parent = root
        ns.location = (2.7, side * .14, 1.285); ns.scale = (1.2, .6, .4); ns.data.materials.append(dark)
    bpy.context.view_layer.update(); head = link(bpy.data.objects.new(f'{name}_head', None), root); head.location = (1.6, 0, 1.05)
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - _before:
        if o.parent == root and o is not head:
            mw = o.matrix_world.copy(); o.parent = head; o.matrix_world = mw
    head.scale = (1.2, 1.22, 1.22); head.rotation_euler = (0, math.radians(-head_up), 0)
    # legs: short pillars on pivots at the hip/shoulder, broad feet with 4 toes each
    legs = []
    for k, (lx, ly, ph) in enumerate(((1.15, .38, 0), (1.15, -.38, 1), (-1.35, .4, 1), (-1.35, -.4, 0))):
        piv = link(bpy.data.objects.new(f'{name}_leg{k}', None), root); piv.location = (lx, ly, .85)
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.25, depth=.85); lg = bpy.context.object; lg.parent = piv; lg.location = (0, 0, -.42)
        lg.scale = (1, .95, 1); lg.data.materials.append(skinl); smooth(lg, 1, .04)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.28); ft = bpy.context.object; ft.parent = piv; ft.location = (.03, 0, -.8); ft.scale = (1.05, 1, .35)
        ft.data.materials.append(skinl); smooth(ft, 1)
        for q in range(4):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.06); toe = bpy.context.object; toe.parent = piv
            a = math.radians(-55 + q * 37); toe.location = (.03 + .26 * math.cos(a), .24 * math.sin(a), -.82); toe.scale = (1, .9, .7); toe.data.materials.append(ivory)
        sw = stride * (1 if ph else -1); piv.rotation_euler = (0, math.radians(-28 * sw), 0); legs.append(piv)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.12); tl = bpy.context.object; tl.parent = root
    tl.location = (-1.98, 0, 1.15); tl.scale = (1.4, .35, .6); tl.rotation_euler = (0, math.radians(30), 0); tl.data.materials.append(skint); smooth(tl, 1)
    jaw.rotation_euler = (0, math.radians(gape_deg), 0)
    for o in (body, up, lo): smooth(o, 1)
    bpy.context.view_layer.update()
    return root, {'jaw': jaw, 'legs': legs, 'mouth': root.matrix_world @ Vector((2.45, 0, .92))}

# ---------------------------------------------------------------- bears (procedural, reusable): grizzly / brown bear and American black bear
def mat_bear_hair(name, melanin=.8, tip_melanin=.55, redness=.6, rough=.35, random=.25):
    """Principled Hair (melanin model) whose tips get lighter (grizzled silver-tipped guard hairs on a grizzly)"""
    m = bpy.data.materials.new(name); nt, N, L = nodes(m); o = N.new('ShaderNodeOutputMaterial')
    h = N.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    h.inputs['Melanin Redness'].default_value = redness; h.inputs['Roughness'].default_value = rough; h.inputs['Random Color'].default_value = random
    h.inputs['Random Roughness'].default_value = .2
    hi = N.new('ShaderNodeHairInfo'); mr = N.new('ShaderNodeMapRange'); L.new(hi.outputs['Intercept'], mr.inputs['Value'])
    mr.inputs['From Min'].default_value = .55; mr.inputs['From Max'].default_value = 1.0; mr.inputs['To Min'].default_value = melanin; mr.inputs['To Max'].default_value = tip_melanin
    L.new(mr.outputs[0], h.inputs['Melanin']); L.new(h.outputs[0], o.inputs['Surface']); return m

def _bear_fur(ob, hmat, count, length, align=(-.55, 0, -.25), seed=0, children=22, clump=.25):
    """static particle hair combed toward the tail and down (object_align_factor), clumped children for a furry silhouette"""
    ob.data.materials.append(hmat); slot = len(ob.data.materials)
    ps = ob.modifiers.new('fur', 'PARTICLE_SYSTEM'); s = ps.particle_system.settings; ps.particle_system.seed = seed
    s.type = 'HAIR'; s.use_advanced_hair = True; s.count = count; s.emit_from = 'FACE'; s.use_emit_random = True
    f_ = length / 2.0; s.normal_factor = f_; s.object_align_factor = tuple(a * f_ for a in align); s.material = slot
    s.child_type = 'INTERPOLATED'; s.rendered_child_count = children; s.child_length = .85; s.child_length_threshold = .3
    s.clump_factor = clump; s.roughness_1 = .012; s.roughness_2 = .02; s.roughness_endpoint = .01; s.kink = 'NO'
    s.root_radius = .9; s.tip_radius = .0; s.radius_scale = .0025; s.display_step = 3; s.render_step = 3; s.hair_step = 4
    return ps

def bear(kind='grizzly', pose='stand', gape=0.0, name=None, fur=True, head_yaw=0.0, head_pitch=0.0, stride=0.0, scale=1.0, fur_mul=1.0):
    """an adult bear at real size (1 unit = 1 m), facing +X, feet on z=0.
    kind='grizzly' (Ursus arctos): ~2.0 m nose to tail, ~1 m at the shoulder hump, dished (concave) face, short round ears, long pale
      front claws (~5-10 cm), brown fur with silver/blond-tipped guard hairs.
    kind='black' (Ursus americanus): smaller (~1.6 m), no hump (rump as high as the shoulders), straight 'Roman' profile, taller pointed ears,
      short dark curved claws, black fur with a tan muzzle.
    pose: 'stand' (all fours), 'gallop' (charging, front legs reaching, back legs pushing), 'climb' (body up a vertical trunk at +X),
      'sniff' (head low). gape 0..1 opens the jaw. Returns (root, info dict with 'head', 'jaw', 'nose' world point, 'eye')."""
    G = kind == 'grizzly'; nm = name or kind
    root = link(bpy.data.objects.new(nm, None)); k_ = .82 if not G else 1.0
    base = (.13, .075, .04) if G else (.012, .011, .011)
    skin = mat_principled(f'{nm}_skin', base, .8)
    hm = mat_bear_hair(f'{nm}_hair', .86, .45, .55, .38, .3) if G else mat_bear_hair(f'{nm}_hair', 1.0, .92, .3, .3, .1)
    hm_face = mat_bear_hair(f'{nm}_hairf', .84, .5, .55, .4, .25) if G else mat_bear_hair(f'{nm}_hairf', 1.0, .9, .3, .3, .1)
    hm_muz = mat_bear_hair(f'{nm}_hairm', .8, .5, .55, .4, .2) if G else mat_bear_hair(f'{nm}_hairm', .5, .42, .85, .45, .15)   # black bear: tan muzzle
    muzzle = mat_principled(f'{nm}_muz', (.1, .06, .035) if G else (.28, .17, .08), .7)
    dark = mat_principled(f'{nm}_dark', (.006, .005, .005), .45, coat=.15)
    claw = mat_principled(f'{nm}_claw', (.55, .47, .36) if G else (.03, .025, .02), .35, coat=.4)
    gum = mat_pbr('organ', f'{nm}_mouth'); gum.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.42, .12, .13, 1)
    tooth = mat_principled(f'{nm}_tooth', (.85, .8, .68), .35, coat=.3)
    # ---- body loft: (x, half-height up, down, half-width, center z)
    if G: B = [(-0.9, 0.04, 0.04, 0.04, 0.82), (-0.84, 0.2, 0.2, 0.22, 0.82), (-0.68, 0.25, 0.25, 0.31, 0.8), (-0.38, 0.25, 0.26, 0.34, 0.81), (-0.04, 0.27, 0.26, 0.35, 0.83),
               (0.22, 0.36, 0.26, 0.33, 0.84), (0.42, 0.33, 0.24, 0.28, 0.87), (0.56, 0.23, 0.19, 0.2, 0.91), (0.66, 0.18, 0.16, 0.17, 0.92)]
    else: B = [(-0.76, 0.04, 0.04, 0.04, 0.76), (-0.7, 0.2, 0.19, 0.2, 0.76), (-0.56, 0.25, 0.23, 0.26, 0.75), (-0.28, 0.24, 0.24, 0.28, 0.75), (0.0, 0.23, 0.24, 0.28, 0.75),
               (0.24, 0.23, 0.23, 0.26, 0.76), (0.4, 0.21, 0.2, 0.21, 0.78), (0.52, 0.16, 0.16, 0.15, 0.81), (0.6, 0.13, 0.13, 0.13, 0.82)]
    body = _loft(f'{nm}_body', list(range(len(B))), [b[0] for b in B], [b[1] for b in B], [b[2] for b in B], [b[3] for b in B], [b[4] for b in B], 0, 2 * math.pi, 40)
    body.data.materials.append(skin); body.parent = root
    # ---- head (pivot at the neck end), upper part + lower jaw
    hx, hz = B[-1][0] - .1, B[-1][4] + (.04 if G else .05)
    head = link(bpy.data.objects.new(f'{nm}_head', None), root); head.location = (hx, 0, hz)
    if G: Hd = [(0, .19, .15, .2, 0), (.08, .23, .15, .24, .03), (.16, .2, .14, .21, .02), (.22, .13, .12, .14, -.03), (.28, .105, .1, .11, -.045),
                (.33, .095, .09, .095, -.05), (.36, .05, .05, .06, -.05), (.37, .012, .012, .02, -.05)]
    else: Hd = [(0, .15, .13, .16, 0), (.09, .17, .13, .18, .02), (.17, .145, .12, .15, 0), (.25, .11, .105, .11, -.015), (.32, .09, .088, .088, -.03),
                (.38, .078, .074, .076, -.04), (.42, .045, .045, .05, -.045), (.432, .012, .012, .014, -.045)]
    up = _loft(f'{nm}_upper', list(range(len(Hd))), [h[0] for h in Hd], [h[1] for h in Hd], [h[1] for h in Hd], [h[3] for h in Hd], [h[4] for h in Hd], -.08, math.pi + .08, 32)
    up.data.materials.append(skin); up.parent = head; _outward(up)
    jx = .12; jaw = link(bpy.data.objects.new(f'{nm}_jaw', None), head); jaw.location = (jx, 0, -.02)
    lo = _loft(f'{nm}_lower', list(range(len(Hd))), [h[0] - jx for h in Hd], [h[2] * .9 for h in Hd], [h[2] * .9 for h in Hd], [h[3] * .9 for h in Hd], [h[4] + .02 for h in Hd],
               math.pi - .08, 2 * math.pi + .08, 32)
    lo.data.materials.append(skin); lo.parent = jaw; _outward(lo)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1); mi = bpy.context.object; mi.parent = head
    mi.location = (Hd[2][0], 0, Hd[2][4] - .03); mi.scale = (.13, Hd[2][3] * .7, .03 + .05 * gape); mi.data.materials.append(gum)
    tip = Hd[-2]
    def tooth_(par, loc, ln, r, down=True):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=r, radius2=r * .15, depth=ln); t = bpy.context.object; t.parent = par
        t.location = loc; t.rotation_euler = (math.pi if down else 0, 0, 0); t.data.materials.append(tooth); return t
    for sd in (-1, 1):
        tooth_(head, (tip[0] - .03, sd * tip[3] * .62, tip[4] - .055), .05, .011)                   # upper canines
        tooth_(jaw, (tip[0] - jx - .045, sd * tip[3] * .55, tip[4] + .02 - .035), .04, .01, False)   # lower canines
        for q in range(3): tooth_(head, (tip[0] - .09 - q * .035, sd * tip[3] * .8, tip[4] - .05), .02, .008)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=.08); tg = bpy.context.object; tg.parent = jaw
    tg.location = (.15, 0, -.035); tg.scale = (1.6, .7, .3); tg.data.materials.append(gum)
    # nose pad, eyes, ears, muzzle
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.045); ns = bpy.context.object; ns.parent = head
    ns.location = (Hd[-1][0] - .005, 0, Hd[-1][4] + .02); ns.scale = (.8, 1.1, .8); ns.data.materials.append(dark); smooth(ns, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=.085); mz = bpy.context.object; mz.parent = head
    mz.location = (Hd[-4][0] + .02, 0, Hd[-4][4] - .01); mz.scale = (1.25, .92, .85); mz.data.materials.append(muzzle); smooth(mz, 1)
    eyes = []
    for sd in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.022); e = bpy.context.object; e.parent = head
        e.location = (.18 if G else .2, sd * (.11 if G else .1), .1 if G else .08); e.data.materials.append(dark); eyes.append(e)
        if G: bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=.055)
        else: bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=.06)
        ea = bpy.context.object; ea.parent = head
        ea.location = (.04, sd * (.16 if G else .11), .24 if G else .19); ea.scale = (.55, 1.15, 1.05 if G else 1.35)
        ea.rotation_euler = (sd * math.radians(-25 if G else -12), 0, 0); ea.data.materials.append(skin); smooth(ea, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.035); ei = bpy.context.object; ei.parent = ea; ei.location = (.03, 0, 0); ei.scale = (.4, .7, .75)
        ei.data.materials.append(dark)
    jaw.rotation_euler = (0, math.radians(38 * gape), 0)
    # ---- legs: (name, hip/shoulder pivot, upper length, lower length, radius top, radius bottom, front?)
    legs = {}
    fr = (.36 if G else .32); bk = (-.66 if G else -.56)
    for key_, lx, ly, front in (('fl', fr, .2, True), ('fr', fr, -.2, True), ('bl', bk, .2, False), ('br', bk, -.2, False)):
        pz = (.86 if G else .78) if front else (.8 if G else .74)
        piv = link(bpy.data.objects.new(f'{nm}_{key_}', None), root); piv.location = (lx, ly * k_, pz)
        L1, L2 = (pz * .5, pz * .5)
        r0 = (.12 if G else .1) if front else (.15 if G else .12)
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r0 * .75, radius2=r0, depth=L1); u = bpy.context.object; u.parent = piv; u.location = (0, 0, -L1 / 2)
        u.data.materials.append(skin); smooth(u, 1)
        knee = link(bpy.data.objects.new(f'{nm}_{key_}_k', None), piv); knee.location = (0, 0, -L1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r0 * .78); kj = bpy.context.object; kj.parent = knee; kj.data.materials.append(skin); smooth(kj, 1)
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r0 * .62, radius2=r0 * .75, depth=L2); lw = bpy.context.object; lw.parent = knee; lw.location = (0, 0, -L2 / 2)
        lw.data.materials.append(skin); smooth(lw, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=r0 * .72); pw = bpy.context.object; pw.parent = knee
        pw.location = (.03 if front else .07, 0, -L2 + .02); pw.scale = (1.4 if front else 2.0, 1.05, .45); pw.data.materials.append(skin); smooth(pw, 1)
        if front:
            for q in range(5):
                a = math.radians(-40 + q * 20); cl = .09 if G else .035
                bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.012, radius2=.002, depth=cl); c_ = bpy.context.object; c_.parent = knee
                c_.location = (.03 + r0 * .95 + cl * .4, r0 * .55 * math.sin(a), -L2 + .0); c_.rotation_euler = (0, math.radians(100 if G else 125), 0)
                sd_ = c_.modifiers.new('bend', 'SIMPLE_DEFORM'); sd_.deform_method = 'BEND'; sd_.angle = .5 if G else 1.1; sd_.deform_axis = 'Y'
                c_.data.materials.append(claw)
        legs[key_] = (piv, knee, (u, lw, pw))
    # tail stub
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.05); tl = bpy.context.object; tl.parent = root; tl.location = (B[0][0] + .02, 0, B[0][4] + .1); tl.data.materials.append(skin)
    # ---- pose
    R = math.radians
    def leg(k, a, b): legs[k][0].rotation_euler = (0, R(a), 0); legs[k][1].rotation_euler = (0, R(b), 0)
    if pose == 'stand':
        s = stride; leg('fl', -12 * s, 8 * s); leg('fr', 12 * s, -4 * s); leg('bl', 14 * s, -6 * s); leg('br', -14 * s, 10 * s)
    elif pose == 'gallop':   # charging: front legs reaching forward, back legs pushing, body pitched slightly down at the front
        leg('fl', -38, 22); leg('fr', -8, 28); leg('bl', 22, -18); leg('br', 42, -32); root.rotation_euler = (0, R(6), 0); head_pitch = head_pitch + 14
    elif pose == 'sniff':
        leg('fl', -8, 8); leg('fr', 6, -4); leg('bl', 4, 0); leg('br', -6, 6); head_pitch = head_pitch - 38
    elif pose == 'climb':   # body vertical against a trunk at +X; forelegs hugging up, hind legs pushing
        root.rotation_euler = (0, R(-82), 0); leg('fl', -150, 40); leg('fr', -120, 60); leg('bl', -70, 50); leg('br', -40, 60); head_pitch = head_pitch + 50
        for k in ('fl', 'fr'): legs[k][0].rotation_euler = (R(25 if k == 'fl' else -25), R(-150 if k == 'fl' else -120), 0)
    head.rotation_euler = (0, R(-head_pitch), R(head_yaw))
    if fur:
        n = fur_mul; ln = .05 if G else .042
        _bear_fur(body, hm, int(5200 * n), ln * 1.2, (-.9, 0, -.2), 1, clump=.3)
        _bear_fur(up, hm_face, int(1300 * n), ln * .38, (-1.2, 0, .2), 2, clump=.15)
        _bear_fur(lo, hm_face, int(500 * n), ln * .45, (-.7, 0, -.3), 3, clump=.15)
        for k, (piv, knee, ms) in legs.items():
            for j, m_ in enumerate(ms[:2]): _bear_fur(m_, hm, int(700 * n), ln * .55, (0, 0, -1.2), 10 + j, clump=.35)
        _bear_fur(mz, hm_muz, int(400 * n), ln * .25, (.6, 0, -.3), 20, clump=.1)
        for o in eyes: pass
    for o in (body, up, lo): smooth(o, 1)
    root.scale = (scale, scale, scale)
    bpy.context.view_layer.update()
    nose_w = ns.matrix_world.translation.copy(); eye_w = eyes[0].matrix_world.translation.copy()
    return root, {'head': head, 'jaw': jaw, 'legs': legs, 'nose': nose_w, 'eye': eye_w}

def _outward(ob, center_offset=(0, 0, 0)):
    """flip faces whose normal points toward the mesh centroid (open lofts)"""
    from mathutils import Vector as _V
    me = ob.data; c = sum((v.co for v in me.vertices), _V()) / max(1, len(me.vertices)) + _V(center_offset)
    for p in me.polygons:
        if p.normal.dot(p.center - c) < 0: p.flip()
    me.update()

# ---------------------------------------------------------------- cougar (mountain lion) and gray wolf (procedural, reusable), with a gait animator
def mat_pelt(name, top, belly, z0, z1, tip=None, redness=.6, rough=.38, random=.2, axis='Z'):
    """Principled Hair (melanin): melanin goes from `belly` (below object-local z0) to `top` (above z1) -> pale belly, darker back.
    tip: melanin of the hair tips (grizzled agouti guard hairs on a wolf)"""
    m = bpy.data.materials.new(name); nt, N, L = nodes(m); o = N.new('ShaderNodeOutputMaterial')
    h = N.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    h.inputs['Melanin Redness'].default_value = redness; h.inputs['Roughness'].default_value = rough; h.inputs['Random Color'].default_value = random
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; L.new(tc.outputs['Object'], nz.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = .06; L.new(sp.outputs[axis], ad.inputs[2])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1
    mr.inputs['To Min'].default_value = belly; mr.inputs['To Max'].default_value = top; L.new(ad.outputs[0], mr.inputs[0])
    if tip is None: L.new(mr.outputs[0], h.inputs['Melanin'])
    else:
        hi = N.new('ShaderNodeHairInfo'); mt = N.new('ShaderNodeMapRange'); L.new(hi.outputs['Intercept'], mt.inputs['Value'])
        mt.inputs['From Min'].default_value = .6; mt.inputs['From Max'].default_value = .95
        mx = N.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; L.new(mt.outputs[0], mx.inputs['Factor']); L.new(mr.outputs[0], mx.inputs['A']); mx.inputs['B'].default_value = tip
        L.new(mx.outputs['Result'], h.inputs['Melanin'])
    L.new(h.outputs[0], o.inputs['Surface']); return m

def mat_pelt_rgb(name, top, belly, z0, z1, tip=None, rough=.4, random=.25):
    """Principled Hair with direct colouring (true greys a melanin model can't make): colour goes belly -> top over object-local z0..z1,
    hair tips blend toward `tip` (grizzled agouti banding of a gray wolf)"""
    m = bpy.data.materials.new(name); nt, N, L = nodes(m); o = N.new('ShaderNodeOutputMaterial')
    h = N.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'COLOR'; h.inputs['Roughness'].default_value = rough
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; L.new(tc.outputs['Object'], nz.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = .08; L.new(sp.outputs['Z'], ad.inputs[2])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1; L.new(ad.outputs[0], mr.inputs[0])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*belly, 1); cr.color_ramp.elements[1].color = (*top, 1); L.new(mr.outputs[0], cr.inputs[0])
    hi = N.new('ShaderNodeHairInfo'); rr = N.new('ShaderNodeMapRange'); L.new(hi.outputs['Random'], rr.inputs['Value']); rr.inputs['To Min'].default_value = 1 - random; rr.inputs['To Max'].default_value = 1 + random
    col = cr.outputs[0]
    if tip is not None:
        mt = N.new('ShaderNodeMapRange'); L.new(hi.outputs['Intercept'], mt.inputs['Value']); mt.inputs['From Min'].default_value = .7; mt.inputs['From Max'].default_value = .97
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(mt.outputs[0], mx.inputs[0]); L.new(cr.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*tip, 1); col = mx.outputs[2]
    mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.0; L.new(col, mu.inputs[6]); L.new(rr.outputs[0], mu.inputs[7])
    L.new(mu.outputs[2], h.inputs['Color']); L.new(h.outputs[0], o.inputs['Surface']); return m

def _seg(par, ln, r0, r1, mat, loc=(0, 0, 0)):
    """a limb segment hanging down -Z from its parent pivot, with a ball at the end (joint)"""
    bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=r1, radius2=r0, depth=ln); s = bpy.context.object; s.parent = par; s.location = (loc[0], loc[1], loc[2] - ln / 2)
    s.data.materials.append(mat); smooth(s, 1)
    return s

def predator(kind='cougar', name=None, fur=True, fur_mul=1.0, gape=0.0, scale=1.0):
    """adult animal at real size (1 unit = 1 m), facing +X, feet on z=0.
    kind='cougar' (Puma concolor, adult male): ~2.4 m nose to tail tip, about a third of it tail (NPS), ~0.7 m at the shoulder; small round head,
      short muzzle, small rounded ears with black backs, tan-brown unspotted coat, whitish muzzle/throat/belly/inner legs, black whisker patches,
      long heavy tail with a black tip (CPW, NPS).
    kind='wolf' (Canis lupus, gray wolf): ~1.7 m nose to tail tip, ~0.8 m at the shoulder; long legs, deep narrow chest, long muzzle,
      tall pointed ears, bushy tail carried low, grizzled grey coat (dark saddle, pale legs/belly/cheeks), amber eyes.
    Returns (root, info): info keys 'body' (spine empty: tilt it), 'head', 'neck', 'jaw', 'tail' (list of tail empties), 'legs'
    {fl,fr,bl,br: [pivot, joint1, joint2]}, 'rest' (rest angles), 'eyes', 'kind'."""
    C = kind == 'cougar'; nm = name or kind
    root = link(bpy.data.objects.new(nm, None)); R = math.radians
    if C:
        skin = mat_principled(f'{nm}_skin', (.26, .15, .07), .8)
        pelt = mat_pelt(f'{nm}_pelt', .55, .1, -.11, .05, None, .62, .36, .12)
        pelt_l = mat_pelt(f'{nm}_peltl', .36, .36, 0, 1, None, .6, .36, .12)
        pelt_h = mat_pelt(f'{nm}_pelth', .46, .25, -.05, .06, None, .55, .36, .1)
        white_h = mat_pelt(f'{nm}_white', .1, .06, 0, 1, None, .4, .4, .05)
        dark_h = mat_pelt(f'{nm}_darkh', 1.0, 1.0, 0, 1, None, .3, .4, .05)
        light = mat_principled(f'{nm}_light', (.62, .56, .48), .75); nose = mat_principled(f'{nm}_nose', (.28, .13, .11), .55, coat=.1)
        iris = (.55, .3, .03)
    else:
        skin = mat_principled(f'{nm}_skin', (.13, .12, .11), .8)
        pelt = mat_pelt_rgb(f'{nm}_pelt', (.03, .028, .026), (.36, .33, .29), -.12, .06, (.3, .285, .26))
        pelt_l = mat_pelt_rgb(f'{nm}_peltl', (.28, .23, .17), (.4, .35, .28), -.1, .1, (.42, .38, .32))
        pelt_h = mat_pelt_rgb(f'{nm}_pelth', (.06, .055, .05), (.45, .42, .38), -.05, .06, (.3, .28, .26))
        white_h = mat_pelt_rgb(f'{nm}_white', (.62, .6, .56), (.62, .6, .56), 0, 1)
        dark_h = mat_pelt_rgb(f'{nm}_darkh', (.02, .02, .02), (.02, .02, .02), 0, 1, (.3, .28, .25))
        light = mat_principled(f'{nm}_light', (.62, .6, .57), .7); nose = mat_principled(f'{nm}_nose', (.015, .012, .012), .5, coat=.15)
        iris = (.6, .38, .04)
    dark = mat_principled(f'{nm}_dark', (.01, .008, .008), .4, coat=.2); earm = mat_principled(f'{nm}_ear', (.025, .02, .018), .85); padm = mat_principled(f'{nm}_pad', (.5, .42, .34) if C else (.4, .37, .33), .8); lidm = mat_principled(f'{nm}_lid', (.1, .05, .025) if C else (.05, .045, .04), .8)
    eye_m = mat_principled(f'{nm}_eye', iris, .15, coat=.6, emit=iris, emit_str=.12)
    gum = mat_principled(f'{nm}_gum', (.16, .03, .04), .35, coat=.4); tooth = mat_principled(f'{nm}_tooth', (.9, .86, .76), .3, coat=.4)
    # spine empty: everything hangs on it so the whole torso can pitch/roll (pounce, gallop flex)
    hipz, shz = (.64, .62) if C else (.70, .74)
    spine = link(bpy.data.objects.new(f'{nm}_spine', None), root); spine.location = (0, 0, hipz)
    if C: B = [(-.68, .02, .02, .02, .6), (-.64, .11, .11, .1, .6), (-.52, .15, .15, .125, .59), (-.3, .14, .15, .12, .56), (-.05, .14, .16, .115, .55),
               (.2, .16, .18, .12, .56), (.36, .16, .18, .115, .58), (.46, .13, .13, .095, .62), (.52, .1, .09, .08, .66), (.56, .02, .02, .02, .68)]
    else: B = [(-.6, .02, .02, .02, .7), (-.56, .1, .11, .09, .7), (-.44, .13, .14, .105, .69), (-.2, .12, .15, .1, .67), (.05, .14, .2, .105, .68),
               (.25, .15, .23, .11, .71), (.38, .14, .19, .1, .74), (.47, .1, .1, .08, .79), (.52, .07, .07, .06, .83), (.55, .02, .02, .02, .85)]
    body = _loft(f'{nm}_body', list(range(len(B))), [b[0] for b in B], [b[1] for b in B], [b[2] for b in B], [b[3] for b in B], [b[4] - hipz for b in B], 0, 2 * math.pi, 36)
    body.data.materials.append(skin); body.parent = spine; smooth(body, 1)
    # neck + head
    neck = link(bpy.data.objects.new(f'{nm}_neck', None), spine); neck.location = (B[-3][0], 0, B[-3][4] - hipz)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1); nkm = bpy.context.object; nkm.parent = neck
    nkm.location = ((.09, 0, .03) if C else (.1, 0, .04)); nkm.scale = ((.15, .085, .1) if C else (.17, .075, .1)); nkm.rotation_euler = (0, math.radians(-25 if C else -32), 0)
    nkm.data.materials.append(skin); smooth(nkm, 1)
    head = link(bpy.data.objects.new(f'{nm}_head', None), neck); head.location = ((.19, 0, .1) if C else (.2, 0, .13)); head.scale = ((1.15,) * 3 if C else (1.05,) * 3)
    if C: Hd = [(-.04, .07, .06, .065, 0), (0, .095, .085, .1, .01), (.06, .1, .085, .1, .01), (.11, .08, .07, .08, -.005), (.142, .058, .052, .06, -.022),
                (.162, .044, .04, .048, -.027), (.174, .022, .02, .027, -.029), (.178, .005, .005, .008, -.029)]
    else: Hd = [(-.05, .07, .07, .065, 0), (0, .095, .085, .09, .01), (.06, .09, .075, .085, 0), (.11, .06, .055, .055, -.03), (.18, .045, .04, .038, -.045),
                (.24, .035, .03, .03, -.05), (.27, .022, .02, .02, -.05), (.28, .005, .005, .006, -.05)]
    up = _loft(f'{nm}_upper', list(range(len(Hd))), [h[0] for h in Hd], [h[1] for h in Hd], [h[1] for h in Hd], [h[3] for h in Hd], [h[4] for h in Hd], -.1, math.pi + .1, 28)
    up.data.materials.append(skin); up.parent = head; _outward(up); smooth(up, 1)
    jx = .03 if C else .05
    jaw = link(bpy.data.objects.new(f'{nm}_jaw', None), head); jaw.location = (jx, 0, -.015)
    lo = _loft(f'{nm}_lower', list(range(len(Hd))), [h[0] - jx for h in Hd], [h[2] * .8 for h in Hd], [h[2] * .8 for h in Hd], [h[3] * .85 for h in Hd], [h[4] + .015 for h in Hd],
               math.pi - .1, 2 * math.pi + .1, 28)
    lo.data.materials.append(skin); lo.parent = jaw; _outward(lo); smooth(lo, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1); mi = bpy.context.object; mi.parent = head
    mi.location = (Hd[3][0], 0, Hd[3][4] - .025); mi.scale = ((Hd[-2][0] - Hd[2][0]) * .8, Hd[3][3] * .6, .01 + .012 * gape); mi.data.materials.append(gum)
    tip = Hd[-3]
    def tooth_(par, loc, ln, r, down=True):
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=r, radius2=r * .12, depth=ln); t = bpy.context.object; t.parent = par
        t.location = loc; t.rotation_euler = (math.pi if down else 0, 0, 0); t.data.materials.append(tooth); return t
    for sd in (-1, 1):
        tooth_(head, (tip[0] - .012, sd * (tip[3] * .95 + .005), tip[4] - .04), .03 if C else .028, .0065)
        tooth_(jaw, (tip[0] - jx - .03, sd * (tip[3] * .8 + .003), tip[4] - .012), .024 if C else .022, .0055, False)
    # nose, eyes (round pupils), ears, muzzle pads
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=.022 if C else .024); ns = bpy.context.object; ns.parent = head
    ns.location = (Hd[-1][0] - .008, 0, Hd[-1][4] + .01); ns.scale = ((.55, .95, .6) if C else (.7, 1.0, .75)); ns.data.materials.append(nose); smooth(ns, 1)
    eyes = []
    for sd in (-1, 1):
        ex, ey, ez = ((.12, .047, .05) if C else (.1, .046, .033))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=.021 if C else .015); e = bpy.context.object; e.parent = head
        e.location = (ex, sd * ey, ez); e.scale = (.55, 1, .8); e.rotation_euler = (0, math.radians(-10), sd * math.radians(-28 if C else -38)); e.data.materials.append(eye_m); eyes.append(e)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.009 if C else .006); pu = bpy.context.object; pu.parent = e
        pu.location = (.02 if C else .015, 0, 0); pu.scale = (.45, 1, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1); lid = bpy.context.object; lid.parent = head   # heavy upper lid -> a hunter's stare
        lid.location = (ex - .002, sd * ey, ez + (.009 if C else .007)); lid.scale = ((.013, .024, .012) if C else (.011, .018, .01))
        lid.rotation_euler = (sd * math.radians(-22), math.radians(-12), sd * math.radians(-28 if C else -38)); lid.data.materials.append(lidm); smooth(lid, 1)
        if fur: _bear_fur(lid, pelt_h, 60, .005, (-1, 0, .2), 70 + (sd > 0), children=6, clump=.1); pu.data.materials.append(dark)
        # ear: rounded (cougar) or tall pointed (wolf); outer shell + pale inner
        if C:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.05); ea = bpy.context.object; ea.scale = (.3, .85, 1.05)
            ea.location = (.005, sd * .06, .1); ea.rotation_euler = (sd * R(-22), R(-8), sd * R(15))
        else:
            bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=.042, radius2=.004, depth=.11); ea = bpy.context.object; ea.scale = (.45, 1, 1)
            ea.location = (-.005, sd * .055, .11); ea.rotation_euler = (sd * R(-18), R(-8), 0)
        ea.parent = head; ea.data.materials.append(earm if C else skin); smooth(ea, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.03); ei = bpy.context.object; ei.parent = ea
        ei.location = (.017 if C else .012, 0, -.004 if C else -.02); ei.scale = (.3, .7, .75 if C else 1.1); ei.data.materials.append(light)
        # muzzle pad (white on a cougar, with the black whisker patch behind it)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.021); mp = bpy.context.object; mp.parent = head
        mp.location = (Hd[-3][0] - .008, sd * .017, Hd[-3][4] - .014); mp.scale = (.8, .75, .55); mp.data.materials.append(padm); smooth(mp, 1)
        if C:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.022); wp = bpy.context.object; wp.parent = head
            wp.location = (Hd[-4][0] + .005, sd * .043, Hd[-4][4] - .01); wp.scale = (.7, .5, .9); wp.data.materials.append(dark)
            for q in range(4):   # whiskers
                bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=.0007, depth=.1); wk = bpy.context.object; wk.parent = head
                wk.location = (Hd[-3][0] - .03, sd * .085, Hd[-3][4] - .01 - q * .005); wk.rotation_euler = (R(90 + sd * (8 - q * 4)), 0, R(sd * (-18 + q * 6)))
                wk.data.materials.append(light)
    # tail: chain of empties so it can sway/curl
    tail = []; tp = spine; nt_ = 7 if C else 5; tl = (.8 if C else .45) / nt_
    for k in range(nt_):
        e = link(bpy.data.objects.new(f'{nm}_tail{k}', None), tp); e.location = ((B[0][0] + .04, 0, B[0][4] - hipz + .02) if k == 0 else (0, 0, -tl)); tail.append(e)
        r0 = (.045 - k * .002) if C else (.05 + .012 * min(k, 3)); r1 = r0 * .95
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=7, radius=1); s = bpy.context.object; s.parent = e; s.location = (0, 0, -tl / 2)
        s.scale = (r0, r0, tl * .78); s.data.materials.append(dark if (C and k == nt_ - 1) else skin); smooth(s, 1)
        if fur:
            hm = dark_h if (C and k == nt_ - 1) else (dark_h if (not C and k == nt_ - 1) else pelt_l)
            _bear_fur(s, hm, int((260 if C else 700) * fur_mul), (.02 if C else .085), (0, 0, -1.5), 40 + k, children=10 if C else 18, clump=.3)
        tp = e
    rest_tail = [((0, R(115), 0) if k == 0 else (0, R(-10 if C else 5), 0)) for k in range(nt_)]
    if C: rest_tail[-1] = (0, R(-40), 0); rest_tail[-2] = (0, R(-30), 0)
    for e, r in zip(tail, rest_tail): e.rotation_euler = r
    # legs: pivot -> joint1 -> joint2, each segment hanging -Z; rest angles are absolute pitch per segment
    if C: FL = (.2, .241, .07, .03); HL = (.232, .232, .17, .03); fx, bx, wy = .34, -.47, .1
    else: FL = (.22, .3775, .08, .035); HL = (.257, .257, .2, .035); fx, bx, wy = .33, -.42, .085
    legs = {}; rest = {}
    for key_, lx, ly, front in (('fl', fx, wy, True), ('fr', fx, -wy, True), ('bl', bx, wy, False), ('br', bx, -wy, False)):
        Ls = FL if front else HL; pz = (shz if front else hipz)
        piv = link(bpy.data.objects.new(f'{nm}_{key_}', None), spine); piv.location = (lx, ly, pz - hipz)
        r0 = (.065 if C else .05) if front else (.075 if C else .058)
        _seg(piv, Ls[0], r0, r0 * .72, skin)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1); mus = bpy.context.object; mus.parent = piv   # scapula / thigh muscle mass
        mus.location = ((0, 0, -.02) if front else (-.01, 0, -.04)); mus.scale = (((.085, .06, .15) if C else (.075, .05, .14)) if front else ((.12, .075, .17) if C else (.1, .06, .16)))
        mus.data.materials.append(skin); smooth(mus, 1)
        j1 = link(bpy.data.objects.new(f'{nm}_{key_}1', None), piv); j1.location = (0, 0, -Ls[0])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=7, radius=r0 * .74); jb = bpy.context.object; jb.parent = j1; jb.data.materials.append(skin); smooth(jb, 1)
        _seg(j1, Ls[1], r0 * .66, r0 * .5, skin)
        j2 = link(bpy.data.objects.new(f'{nm}_{key_}2', None), j1); j2.location = (0, 0, -Ls[1])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=7, radius=r0 * .52); jb2 = bpy.context.object; jb2.parent = j2; jb2.data.materials.append(skin); smooth(jb2, 1)
        _seg(j2, Ls[2], r0 * .48, r0 * .44, skin)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1); pw = bpy.context.object; pw.parent = j2
        pw.location = (.02, 0, -Ls[2] - .005); pw.scale = ((.055 if C else .045), (.045 if C else .035), .025); pw.data.materials.append(light if C else skin); smooth(pw, 1)
        legs[key_] = [piv, j1, j2]
        A = (15, 0, -20) if front else (-25, 25, 0)
        rest[key_] = (R(A[0]), R(A[1] - A[0]), R(A[2] - A[1]))
        piv.rotation_euler = (0, rest[key_][0], 0); j1.rotation_euler = (0, rest[key_][1], 0); j2.rotation_euler = (0, rest[key_][2], 0)
        if fur:
            _bear_fur(mus, pelt, int((900 if C else 900) * fur_mul), (.02 if C else .05), (-.6, 0, -1.0), 60 + len(legs), children=14, clump=.3)
            for m_, ch in enumerate([c for c in piv.children_recursive if c.type == 'MESH' and c is not pw and c is not mus]):
                _bear_fur(ch, pelt_l, int((350 if C else 600) * fur_mul), (.016 if C else .03) * (1.2 if m_ == 0 else .8), (0, 0, -1.2), 50 + m_ + len(legs) * 3, children=12, clump=.3)
    neck.rotation_euler = (0, R(-10 if C else -20), 0); head.rotation_euler = (0, R(15 if C else 22), 0)
    jaw.rotation_euler = (0, R(40 * gape), 0)
    if fur:
        n = fur_mul
        _bear_fur(body, pelt, int((5000 if C else 6500) * n), (.022 if C else .045), (-1.2, 0, -.3), 1, children=16, clump=.25)
        _bear_fur(up, pelt_h, int((900 if C else 1300) * n), (.007 if C else .018), (-1.6, 0, .2), 2, children=12, clump=.1)
        _bear_fur(lo, white_h, int(300 * n), (.006 if C else .015), (-.9, 0, -.4), 3, children=10, clump=.1)
        _bear_fur(nkm, pelt, int((900 if C else 1200) * n), (.02 if C else .055), (-1.2, 0, -.3), 7, children=14, clump=.25)
        if not C:   # ruff: longer hair around the neck and cheeks
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1); rf = bpy.context.object; rf.parent = neck
            rf.location = (.03, 0, -.02); rf.scale = (.1, .11, .13); rf.data.materials.append(skin)
            _bear_fur(rf, pelt_h, int(1400 * n), .075, (-1.0, 0, -.5), 5, children=16, clump=.3)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1); th = bpy.context.object; th.parent = neck
            th.location = (.06, 0, -.07); th.scale = (.07, .07, .07); th.data.materials.append(light)   # whitish throat
            _bear_fur(th, white_h, int(500 * n), .018, (-.6, 0, -.6), 6, children=10, clump=.2)
    root.scale = (scale, scale, scale); bpy.context.view_layer.update()
    return root, {'body': spine, 'head': head, 'neck': neck, 'jaw': jaw, 'tail': tail, 'tail_rest': rest_tail, 'legs': legs, 'rest': rest,
                  'eyes': eyes, 'kind': kind, 'hipz': hipz, 'mats': {'pelt': pelt, 'skin': skin}}

GAITS = {   # phase offsets per leg (fraction of a stride), stride period in frames @24 fps, swing amplitude (deg), body bob (m)
    'walk':   dict(off={'bl': 0, 'fl': .25, 'br': .5, 'fr': .75}, period=26, amp=22, bob=.012),
    'stalk':  dict(off={'bl': 0, 'fl': .25, 'br': .5, 'fr': .75}, period=40, amp=16, bob=.006),
    'trot':   dict(off={'fl': 0, 'br': 0, 'fr': .5, 'bl': .5}, period=16, amp=30, bob=.02),
    'gallop': dict(off={'bl': 0, 'br': .1, 'fl': .5, 'fr': .6}, period=11, amp=48, bob=.05),
}
def _kp(o, path, f, val):
    setattr(o, path, val); o.keyframe_insert(path, frame=f)

def gait(info, f0, f1, kind='walk', step=1, crouch=0.0, head_pitch=0.0, head_yaw=0.0, tail_amp=8.0, phase0=0.0, speed=1.0):
    """key a cyclic gait on the legs + spine bob/pitch + tail sway between frames f0..f1 (move the root yourself along a path).
    crouch 0..1 bends all legs and lowers the body (stalking low). head_pitch/yaw in degrees."""
    G = GAITS[kind]; R = math.radians; per = G['period'] / max(speed, .05)
    hz = info['hipz']; sp = info['body']
    for f in range(f0, f1 + 1, step):
        ph = phase0 + (f - f0) / per
        for k, (piv, j1, j2) in info['legs'].items():
            a = 2 * math.pi * (ph + G['off'][k]); r = info['rest'][k]; front = k[0] == 'f'
            sw = G['amp'] * math.sin(a); lift = max(0.0, math.sin(a + math.pi / 2))   # lift during the forward swing
            c_ = crouch * (28 if front else 32)
            if front:
                _kp(piv, 'rotation_euler', f, (0, r[0] + R(-sw + c_), 0)); _kp(j1, 'rotation_euler', f, (0, r[1] + R(-c_ * 1.6 - 0 * lift), 0))
                _kp(j2, 'rotation_euler', f, (0, r[2] + R(55 * lift + c_ * .6), 0))
            else:
                _kp(piv, 'rotation_euler', f, (0, r[0] + R(-sw - c_), 0)); _kp(j1, 'rotation_euler', f, (0, r[1] + R(45 * lift + c_ * 2.0), 0))
                _kp(j2, 'rotation_euler', f, (0, r[2] + R(-30 * lift - c_ * 1.1), 0))
        bob = G['bob'] * math.sin(4 * math.pi * ph); pitch = (6 * math.sin(2 * math.pi * ph) if kind == 'gallop' else 1.2 * math.sin(4 * math.pi * ph))
        _kp(sp, 'location', f, (0, 0, hz + bob - crouch * .17)); _kp(sp, 'rotation_euler', f, (R(1.5 * math.sin(2 * math.pi * ph)), R(pitch + crouch * 2), 0))
        _kp(info['neck'], 'rotation_euler', f, (0, R(-10 - head_pitch * .5 + crouch * 18), R(head_yaw * .5)))
        _kp(info['head'], 'rotation_euler', f, (0, R(15 + head_pitch * .5 - crouch * 6 + 2 * math.sin(4 * math.pi * ph)), R(head_yaw * .5)))
        for k, e in enumerate(info['tail']):
            rx, ry, rz = info['tail_rest'][k]
            _kp(e, 'rotation_euler', f, (rx + R(tail_amp * math.sin(2 * math.pi * ph * .5 - k * .6)), ry + (R(-crouch * 8) if k == 0 else 0), rz))

def pose_key(info, f, legs=None, spine=None, spine_z=None, neck=None, head=None, jaw=None, tail=None):
    """key an explicit pose (degrees, relative to the rest pose for legs: {'fl': (a, b, c), ...}); spine = (roll, pitch) deg"""
    R = math.radians
    for k, v in (legs or {}).items():
        r = info['rest'][k]
        for o, rr, d in zip(info['legs'][k], r, v): _kp(o, 'rotation_euler', f, (0, rr + R(d), 0))
    if spine is not None: _kp(info['body'], 'rotation_euler', f, (R(spine[0]), R(spine[1]), 0))
    if spine_z is not None: _kp(info['body'], 'location', f, (0, 0, spine_z))
    if neck is not None: _kp(info['neck'], 'rotation_euler', f, (0, R(neck[0]), R(neck[1])))
    if head is not None: _kp(info['head'], 'rotation_euler', f, (0, R(head[0]), R(head[1])))
    if jaw is not None: _kp(info['jaw'], 'rotation_euler', f, (0, R(jaw), 0))
    if tail is not None:
        for k, e in enumerate(info['tail']):
            rx, ry, rz = info['tail_rest'][k]; _kp(e, 'rotation_euler', f, (rx, ry + R(tail[k] if k < len(tail) else 0), rz))
