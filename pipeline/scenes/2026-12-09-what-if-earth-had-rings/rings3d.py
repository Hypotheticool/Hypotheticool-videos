"""What-if Short: what if Earth had rings like Saturn? FULLY ANIMATED 3D (moving cameras + moving subjects, motion blur, DOF).
python3 rings3d.py [line ...]          -> /home/claude/b3d/rings/s<line>/f_####.png  (all lines if none given)
PREVIEW="line:frame,line:frame" python3 rings3d.py   -> stills in /home/claude/b3d/rings/preview/
Frames follow compose.py's numbering: frame f <-> scene time t = (f-1)/24 - 0.35 (XF);  NF = ceil((dur + 0.75) * 24).
Sets (one palette: dusk violet/indigo + warm gold ring light):
  TOWN  - a dressed street (houses, trees, lamps, parked cars, a moving car, birds, the cast looking up). The ring in its sky is REAL
          GEOMETRY: an annulus 1.2-1.85 Earth radii in Earth's equatorial plane, placed for the viewer's latitude (40 N), lit by the
          sun and shadowed by a hidden Earth-sized sphere (so Earth's shadow crosses it at night, and its sunlit arch glows at dusk).
  BEACH - the equator (0.5 N): the same ring seen almost edge-on = a thin bright line rising straight up from the horizon.
  SPACE - real-data Earth (kit.earth) + the ring (Saturn's real brightness profile, rocky tint), an asteroid that crosses the
          Roche limit and is torn into a stream of rubble that wraps into the ring; ring shadow on the winter hemisphere.
  GLOBE - 'ancient Earth' DIAGRAM globe (466 million years ago): +-30 deg band, 21 crater markers, land patches, ring, ice caps.
  ICE   - a barren frozen landscape under the arch (the ice age, no towns)."""
import sys, math, os, json, random, time
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit, bmesh
from mathutils import Vector, Euler, Matrix
ROOT = '/home/claude/b3d/rings'
CFG = json.load(open('/home/claude/hypotheticool-videos/pipeline/topics/2026-12-09-what-if-earth-had-rings.json')); DURS = CFG['durs']
FPS = 24; XF = .35
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 12))
ONLY = [int(a) for a in sys.argv[1:] if a.isdigit()]
SHOTSEL = os.environ.get('SHOTS')
PREVIEW = os.environ.get('PREVIEW')
sc = kit.reset(res=(RX, RY), samples=SAMPLES)
sc.cycles.adaptive_threshold = .06; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.transmission_bounces = 2
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.render.use_motion_blur = os.environ.get('MB', '1') == '1'; sc.render.motion_blur_shutter = .5
sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
sc.view_settings.look = 'AgX - Medium High Contrast'
random.seed(11)
RE = 6371000.0   # Earth radius in meters (ground sets are in meters)

def fr(t): return int(round((t + XF) * FPS)) + 1
def NF(i): return int(math.ceil((DURS[i] + .75) * FPS))
def T(line): return DURS[line] + .4

def all_fc(act):
    if act is None: return []
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    out = []
    for Ly in act.layers:
        for st in Ly.strips:
            for cb in st.channelbags: out += list(cb.fcurves)
    return out
def key(obj, path, f, val, interp='BEZIER'):
    setattr(obj, path, val); obj.keyframe_insert(path, frame=f)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in all_fc(ad.action):
            for kp in fc.keyframe_points:
                if kp.co[0] == f: kp.interpolation = interp
def keyv(sock, f, val):   # key a node socket default_value
    sock.default_value = val; sock.keyframe_insert('default_value', frame=f)
def clear_anim(o):
    if o is not None and o.animation_data: o.animation_data_clear()
def M(nm, col, rough=.5, metal=0.0, coat=0.0, emit=None, es=0.0): return kit.mat_principled(nm, col, rough, metal, coat, emit, es)
def bsdf(m): return m.node_tree.nodes['Principled BSDF'] if 'Principled BSDF' in m.node_tree.nodes else [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
def to_coll(objs, c):
    for o in objs:
        for ch in [o] + list(o.children_recursive):
            for uc in list(ch.users_collection): uc.objects.unlink(ch)
            c.objects.link(ch)
def new_objs(before): return [o for o in bpy.data.objects if o.name not in before]

# ------------------------------------------------------------------ camera rig
cd = bpy.data.cameras.new('cam'); CAM = kit.link(bpy.data.objects.new('cam', cd)); sc.camera = CAM
cd.clip_start = .05; cd.clip_end = 3e8; cd.sensor_width = 36
TGT = kit.link(bpy.data.objects.new('tgt', None))
tc_ = CAM.constraints.new('TRACK_TO'); tc_.target = TGT; tc_.track_axis = 'TRACK_NEGATIVE_Z'; tc_.up_axis = 'UP_Y'
def camk(f, loc, look, lens=None, interp='BEZIER'):
    key(CAM, 'location', f, Vector(loc), interp); key(TGT, 'location', f, Vector(look), interp)
    if lens: cd.lens = lens; cd.keyframe_insert('lens', frame=f)
def handheld(f0, f1, amp=.01, freq=1.0, seed=None):
    """organic camera drift: jitter the look-at point by amp x camera distance"""
    rnd = random.Random(seed if seed is not None else f0 * 7 + 3)
    step = max(3, int(6 / freq))
    for f in range(f0, f1 + 1, step):
        sc.frame_set(f); d = (TGT.location - CAM.location).length
        key(TGT, 'delta_location', f, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * amp * d)
def dof(fstop, obj=None, dist=None):
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    if obj is not None: cd.dof.focus_object = obj
    else: cd.dof.focus_object = None; cd.dof.focus_distance = dist
def shake(f, amp, n=8):
    rnd = random.Random(f)
    sc.frame_set(f); d = (TGT.location - CAM.location).length
    for k in range(n):
        key(TGT, 'delta_location', f + k, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * amp * d * (1 - k / n))
    key(TGT, 'delta_location', f + n, Vector((0, 0, 0)))

# ------------------------------------------------------------------ sun + worlds
SUN = kit.sun_lamp((0, -1, .2), 4.0, (1, .9, .75)); SUN.data.angle = math.radians(.6)
def set_sun(direction, energy, color=(1, .92, .8)):
    d = Vector(direction).normalized(); SUN.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    SUN.data.energy = energy; SUN.data.color = color
def sun_dir(elev, az):   # ground sets: north = +X, south = -X, west = +Y, east = -Y; az measured from south toward west
    el, a = math.radians(elev), math.radians(az); return (-math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))
def sky_world(name, elev, az, strength=.12, air=1.0, aer=1.0, ozone=1.0, night_stars=0.0, tint=None):
    w = bpy.data.worlds.new(name); nt, N, L = kit.nodes(w)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); st = N.new('ShaderNodeTexSky')
    st.sky_type = 'MULTIPLE_SCATTERING'; st.sun_elevation = math.radians(elev); st.sun_rotation = math.radians(az - 90)
    st.air_density = air; st.aerosol_density = aer; st.ozone_density = ozone; st.sun_disc = True
    col = st.outputs[0]
    if tint is not None:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        L.new(col, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); col = mx.outputs[2]
    if night_stars > 0:   # twilight / night: a dark indigo gradient + the real star map on top
        tc = N.new('ShaderNodeTexCoord'); env = N.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(kit.tex_path('stars_milky_way.jpg'), check_existing=True); L.new(tc.outputs['Generated'], env.inputs['Vector'])
        gm = N.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = 1.8; L.new(env.outputs['Color'], gm.inputs['Color'])
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 1; L.new(sep.outputs['Z'], mr.inputs[0])
        cr = N.new('ShaderNodeValToRGB'); L.new(mr.outputs[0], cr.inputs[0])
        cr.color_ramp.elements[0].color = (.05, .03, .09, 1); cr.color_ramp.elements[1].color = (.004, .006, .02, 1)
        add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = night_stars
        L.new(cr.outputs[0], add.inputs[6]); L.new(gm.outputs[0], add.inputs[7])
        add2 = N.new('ShaderNodeMix'); add2.data_type = 'RGBA'; add2.blend_type = 'ADD'; add2.inputs['Factor'].default_value = 1
        L.new(col, add2.inputs[6]); L.new(add.outputs[2], add2.inputs[7]); col = add2.outputs[2]
    L.new(col, bg.inputs['Color']); bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], out.inputs['Surface'])
    return w
W = {
    'dusk': sky_world('dusk', 1.5, 115, .16, air=1.3, aer=1.6, night_stars=.35),
    'day': sky_world('day', 62, 150, .10, air=1.0, aer=1.0),
    'night': sky_world('night', -16, 175, 1.6, night_stars=1.0, tint=(.6, .6, .9)),
    'winter': sky_world('winter', 9, 10, .11, air=1.2, aer=3.0),
    'equator': sky_world('equator', 30, 140, .085, air=1.3, aer=.4),
    'ice': sky_world('ice', 4, -20, .15, air=1.4, aer=2.0, night_stars=.2),
}
kit.world(strength=.5); W['space'] = sc.world

# ------------------------------------------------------------------ the ring material (one profile for every scale)
R0, R1 = 1.2, 1.85     # ring radii in Earth radii: above the atmosphere, inside the Roche limit (~1.86 R for a moon-like body)
def annulus_unit(name, seg=512, rings=16):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); vs = []
    for j in range(rings + 1):
        r = R0 + (R1 - R0) * j / rings; vs.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), 0)) for k in range(seg)])
    for j in range(rings):
        for k in range(seg): bm.faces.new((vs[j][k], vs[j][(k + 1) % seg], vs[j + 1][(k + 1) % seg], vs[j + 1][k]))
    bm.to_mesh(me); bm.free(); return kit.link(bpy.data.objects.new(name, me))
def ring_mat(name, bright=1.0, glow=0.0):
    """Saturn's real radial brightness/transparency profile (C ring..A ring with the Cassini Division) mapped onto 1.2-1.85 R,
    tinted rocky grey-tan (Earth's rings would be rock, not ice). 'build' (0..1) sweeps the ring into existence around its circle."""
    m = bpy.data.materials.new(name); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord')
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
    u = N.new('ShaderNodeMapRange'); u.inputs['From Min'].default_value = R0; u.inputs['From Max'].default_value = R1; L.new(ln.outputs['Value'], u.inputs['Value'])
    cx = N.new('ShaderNodeCombineXYZ'); L.new(u.outputs[0], cx.inputs['X']); cx.inputs['Y'].default_value = .5
    t = kit._img(N, 'saturn_ring.png', vec=cx.outputs[0], L=L, ext='EXTEND')
    # fine ringlets: high-frequency radial noise
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 60; wv.inputs['Distortion'].default_value = 2; wv.inputs['Detail'].default_value = 3
    L.new(tc.outputs['Object'], wv.inputs['Vector'])
    wr = N.new('ShaderNodeMapRange'); wr.inputs['To Min'].default_value = .75; wr.inputs['To Max'].default_value = 1.15; L.new(wv.outputs['Fac'], wr.inputs['Value'])
    tint = N.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1
    L.new(t.outputs['Color'], tint.inputs[6]); tint.inputs[7].default_value = (.92 * bright, .84 * bright, .72 * bright, 1)
    sat = N.new('ShaderNodeHueSaturation'); sat.inputs['Saturation'].default_value = .55; L.new(tint.outputs[2], sat.inputs['Color'])
    cm = N.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs['Factor'].default_value = 1
    L.new(sat.outputs['Color'], cm.inputs[6]); L.new(wr.outputs[0], cm.inputs[7])
    d = N.new('ShaderNodeBsdfDiffuse'); L.new(cm.outputs[2], d.inputs['Color'])
    trl = N.new('ShaderNodeBsdfTranslucent'); L.new(cm.outputs[2], trl.inputs['Color'])
    mx0 = N.new('ShaderNodeMixShader'); mx0.inputs['Fac'].default_value = .35; L.new(d.outputs[0], mx0.inputs[1]); L.new(trl.outputs[0], mx0.inputs[2])
    sh = mx0.outputs[0]
    if glow > 0:   # faint self-glow so the unlit side still reads at phone size (stand-in for light scattered through the ring)
        em = N.new('ShaderNodeEmission'); L.new(cm.outputs[2], em.inputs['Color']); gv = N.new('ShaderNodeValue'); gv.name = 'glowv'; gv.outputs[0].default_value = glow; L.new(gv.outputs[0], em.inputs['Strength'])
        ad = N.new('ShaderNodeAddShader'); L.new(sh, ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); sh = ad.outputs[0]
    # alpha = texture alpha x build sweep x opacity
    at = N.new('ShaderNodeMath'); at.operation = 'ARCTAN2'
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); L.new(sp.outputs['Y'], at.inputs[0]); L.new(sp.outputs['X'], at.inputs[1])
    an = N.new('ShaderNodeMapRange'); an.inputs['From Min'].default_value = -math.pi; an.inputs['From Max'].default_value = math.pi; L.new(at.outputs[0], an.inputs[0])
    bv = N.new('ShaderNodeValue'); bv.name = 'build'; bv.outputs[0].default_value = 1.2
    sw = N.new('ShaderNodeMapRange'); sw.inputs['From Min'].default_value = 0; sw.inputs['From Max'].default_value = .08; sw.clamp = True
    df = N.new('ShaderNodeMath'); df.operation = 'SUBTRACT'; L.new(bv.outputs[0], df.inputs[0]); L.new(an.outputs[0], df.inputs[1]); L.new(df.outputs[0], sw.inputs[0])
    ov = N.new('ShaderNodeValue'); ov.name = 'opacity'; ov.outputs[0].default_value = 1.0
    a1 = N.new('ShaderNodeMath'); a1.operation = 'MULTIPLY'; L.new(t.outputs['Alpha'], a1.inputs[0]); L.new(sw.outputs[0], a1.inputs[1])
    a2 = N.new('ShaderNodeMath'); a2.operation = 'MULTIPLY'; L.new(a1.outputs[0], a2.inputs[0]); L.new(ov.outputs[0], a2.inputs[1])
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(a2.outputs[0], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(sh, mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    m.use_backface_culling = False
    return m
RMAT_SKY = ring_mat('ring_sky', 1.9, glow=.03)
RMAT_SPACE = ring_mat('ring_space', 1.1, glow=.05)
RMAT_GLOBE = ring_mat('ring_globe', 1.1, glow=.06)

# ------------------------------------------------------------------ SKY RING (real geometry, meters)
C_SKY = coll('skyring')
RG = annulus_unit('ring_sky', 1024, 24); RG.data.materials.append(RMAT_SKY)
for p in RG.data.polygons: p.use_smooth = True
RG_SOL = RG.modifiers.new('sol', 'SOLIDIFY'); RG_SOL.thickness = 45000 / RE; RG_SOL.offset = 0; RG_SOL.show_render = False   # edge-on thickness for the equator view
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=256, ring_count=128); ESPH = bpy.context.object; ESPH.name = 'earth_shadow'
ESPH.scale = (RE, RE, RE); ESPH.location = (0, 0, -RE - 60)
ESPH.visible_camera = False; ESPH.visible_diffuse = False; ESPH.visible_glossy = False; ESPH.visible_transmission = False; ESPH.visible_volume_scatter = False
ESPH.data.materials.append(M('eshadow', (.1, .1, .1)))
to_coll([RG, ESPH], C_SKY)
def ring_lat(phi_deg):
    """place the ring for a viewer standing at the origin at latitude phi (x north, -y east, z up): the street points south (-X)"""
    phi = math.radians(phi_deg); RG.scale = (RE, RE, RE); RG.location = (0, 0, -RE)
    RG.rotation_euler = (0, math.pi / 2 - phi, 0)

# ------------------------------------------------------------------ TOWN set (meters)
C_TOWN = coll('town'); before = set(o.name for o in bpy.data.objects)
GRASS = kit.mat_principled('grass', (.09, .16, .05), .85); ASPH = kit.mat_principled('asphalt', (.05, .05, .055), .7)
SIDEW = kit.mat_principled('sidewalk', (.32, .31, .3), .85); WINM = kit.mat_principled('window', (.15, .12, .08), .2, emit=(1, .62, .3), emit_str=0.0)
WOOD = kit.mat_pbr('wood'); TRIM = M('trim', (.85, .83, .8), .6); DOOR = M('door', (.25, .08, .05), .5)
LEAF = kit.mat_pbr('leaf'); BARK = kit.mat_pbr('bark'); PINE = M('pine', (.03, .09, .04), .8)
SNOWM = kit.mat_pbr('snow')
def nz_mat(m, scale=40, amt=.25):   # break up flat colors with noise
    nt = m.node_tree; N, L = nt.nodes, nt.links; b = bsdf(m); base = tuple(b.inputs['Base Color'].default_value)
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz.inputs['Vector']); cr = N.new('ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], cr.inputs[0])
    cr.color_ramp.elements[0].color = tuple([c * (1 - amt) for c in base[:3]] + [1]); cr.color_ramp.elements[1].color = tuple([min(1, c * (1 + amt)) for c in base[:3]] + [1])
    L.new(cr.outputs[0], b.inputs['Base Color']); return cr
GRASS_CR = nz_mat(GRASS, 2, .35); nz_mat(ASPH, 8, .3); nz_mat(SIDEW, 3, .15)
bpy.ops.mesh.primitive_plane_add(size=1); g = bpy.context.object; g.scale = (1400, 1400, 1); g.data.materials.append(GRASS); GROUND = g
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, .02)); r = bpy.context.object; r.scale = (1400, 9, 1); r.data.materials.append(ASPH)
for s in (-1, 1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, s * 6.0, .08)); sw = bpy.context.object; sw.scale = (1400, 3.0, .16); sw.data.materials.append(SIDEW)
# lane dashes
DASH = M('dash', (.8, .7, .3), .5)
for k in range(-40, 41):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(k * 6, 0, .03)); d = bpy.context.object; d.scale = (2.5, .15, 1); d.data.materials.append(DASH)
HOUSE_COLS = [(.55, .32, .25), (.35, .42, .5), (.72, .66, .52), (.3, .38, .3), (.62, .55, .45), (.45, .3, .35), (.7, .72, .74), (.5, .45, .3)]
ROOF_COLS = [(.12, .1, .1), (.2, .12, .1), (.1, .12, .15), (.16, .15, .14)]
ROOFS = []
def house(x, y, face, w, d, h, ci, ri, chimney=False):
    """face = +1: front faces +Y (north side of a south row), -1: faces -Y"""
    wall = M(f'wall{ci}_{x:.0f}', HOUSE_COLS[ci % len(HOUSE_COLS)], .8); nz_mat(wall, 6, .12)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h / 2)); b = bpy.context.object; b.scale = (w, d, h); b.data.materials.append(wall)
    # gable roof: triangular prism along x
    rm = M(f'roof{ri}_{x:.0f}', ROOF_COLS[ri % len(ROOF_COLS)], .75); ROOFS.append(rm)
    me = bpy.data.meshes.new('roof'); bm = bmesh.new(); hw, hd, rh = w / 2 + .4, d / 2 + .5, h * .55
    vs = [bm.verts.new(v) for v in ((-hw, -hd, 0), (-hw, hd, 0), (-hw, 0, rh), (hw, -hd, 0), (hw, hd, 0), (hw, 0, rh))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)): bm.faces.new([vs[i] for i in f])
    bm.to_mesh(me); bm.free(); ro = kit.link(bpy.data.objects.new('roof', me)); ro.location = (x, y, h); ro.data.materials.append(rm)
    fy = y + face * (d / 2 + .02)
    for wx in (-w * .3, w * .3):   # windows with frames
        for wz in ((h * .3, h * .72) if h > 5 else (h * .45,)):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x + wx, fy, wz)); wi = bpy.context.object; wi.scale = (1.1, .06, 1.2); wi.data.materials.append(WINM)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x + wx, fy + face * .01, wz)); fr_ = bpy.context.object; fr_.scale = (1.3, .04, 1.4); fr_.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, fy, 1.05)); dr = bpy.context.object; dr.scale = (1.0, .08, 2.1); dr.data.materials.append(DOOR)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + face * (d / 2 + 1.0), .15)); po = bpy.context.object; po.scale = (w * .6, 2.0, .3); po.data.materials.append(WOOD)
    for px in (-w * .28, w * .28):
        bpy.ops.mesh.primitive_cylinder_add(radius=.08, depth=2.6, location=(x + px, y + face * (d / 2 + 1.8), 1.45)); pp = bpy.context.object; pp.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + face * (d / 2 + 1.0), 2.75)); pr = bpy.context.object; pr.scale = (w * .64, 2.2, .12); pr.data.materials.append(rm)
    if chimney:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + w * .3, y, h + rh * .8)); ch = bpy.context.object; ch.scale = (.8, .8, 2.0); ch.data.materials.append(M('brick', (.4, .15, .1), .9))
    # fence + mailbox
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x - w * .2, y + face * (d / 2 + 4.3), .5)); fe = bpy.context.object; fe.scale = (w * .55, .06, .9); fe.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=1.1, location=(x + w * .42, y + face * (d / 2 + 4.6), .55)); mb = bpy.context.object; mb.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + w * .42, y + face * (d / 2 + 4.6), 1.15)); mbb = bpy.context.object; mbb.scale = (.25, .45, .25); mbb.data.materials.append(M('mbox', (.1, .15, .35), .4, .6))
for k, x in enumerate(range(-90, 95, 15)):
    house(x + random.uniform(-1.5, 1.5), -20 - random.uniform(0, 3), +1, random.uniform(9, 12), random.uniform(8, 10), random.choice((5.5, 7.5)), k, k + 1, k % 3 == 0)
    house(x + 7 + random.uniform(-1.5, 1.5), 20 + random.uniform(0, 3), -1, random.uniform(9, 12), random.uniform(8, 10), random.choice((5.5, 7.5)), k + 3, k, k % 4 == 1)
TREES = []
def tree(x, y, s=1.0, pine=False):
    bpy.ops.mesh.primitive_cylinder_add(radius=.18 * s, depth=3 * s, location=(x, y, 1.5 * s)); tr_ = bpy.context.object; tr_.data.materials.append(BARK)
    if pine:
        for k in range(3):
            bpy.ops.mesh.primitive_cone_add(radius1=(2.2 - k * .5) * s, depth=3.2 * s, location=(x, y, (3.2 + k * 1.6) * s)); c = bpy.context.object; c.data.materials.append(PINE); TREES.append(c)
    else:
        for k in range(3):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=random.uniform(1.6, 2.4) * s, location=(x + random.uniform(-.8, .8) * s, y + random.uniform(-.8, .8) * s, (4.0 + random.uniform(0, 1.4)) * s))
            c = bpy.context.object; c.data.materials.append(LEAF); dm = c.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('lf', 'CLOUDS'); tx.noise_scale = .7; dm.texture = tx; dm.strength = .6
            TREES.append(c)
for k in range(-6, 7):
    tree(k * 14 + 5 + random.uniform(-2, 2), -11.5 + random.uniform(-.5, .5), random.uniform(.9, 1.3), pine=(k % 4 == 0))
    tree(k * 14 - 2 + random.uniform(-2, 2), 11.5 + random.uniform(-.5, .5), random.uniform(.9, 1.3), pine=(k % 3 == 1))
for k in range(40):   # backyard / distant trees for depth
    tree(random.uniform(-260, 260), random.choice((-1, 1)) * random.uniform(34, 120), random.uniform(1.2, 2.2), pine=random.random() < .4)
LAMPS = []; BULB = M('bulb', (1, .9, .7), .3, emit=(1, .72, .4), es=0.0)
for k in range(-5, 6):
    for s in (-1, 1):
        x = k * 22 + (11 if s > 0 else 0); y = s * 7.3
        bpy.ops.mesh.primitive_cylinder_add(radius=.08, depth=5.5, location=(x, y, 2.75)); p_ = bpy.context.object; p_.data.materials.append(M('pole', (.05, .05, .06), .4, .8))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.28, location=(x, y - s * .2, 5.5)); bl = bpy.context.object; bl.data.materials.append(BULB)
        li = bpy.data.lights.new('lamp', 'POINT'); li.energy = 0; li.color = (1, .7, .4); li.shadow_soft_size = .3
        lo = kit.link(bpy.data.objects.new('lamp', li)); lo.location = (x, y - s * .2, 5.2); LAMPS.append(lo)
CAR_COLS = [(.6, .05, .04), (.05, .15, .45), (.75, .75, .78), (.08, .08, .09), (.9, .6, .1)]
HEAD = M('headlight', (1, 1, .9), .2, emit=(1, .95, .8), es=0.0); TAIL = M('taillight', (.5, 0, 0), .3, emit=(1, .05, .02), es=0.0)
def car(x, y, yaw, ci):
    root = kit.link(bpy.data.objects.new('car', None)); root.location = (x, y, 0); root.rotation_euler = (0, 0, yaw)
    paint = M(f'paint{ci}', CAR_COLS[ci % len(CAR_COLS)], .25, .4, 1.0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .75)); b = bpy.context.object; b.scale = (4.3, 1.8, .7); b.parent = root
    bv = b.modifiers.new('b', 'BEVEL'); bv.width = .25; bv.segments = 4; b.data.materials.append(paint)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-.2, 0, 1.35)); cb = bpy.context.object; cb.scale = (2.3, 1.6, .6); cb.parent = root
    bv = cb.modifiers.new('b', 'BEVEL'); bv.width = .2; bv.segments = 4; cb.data.materials.append(M('glass_dark', (.02, .03, .04), .05, .2))
    for wx in (-1.35, 1.35):
        for wy in (-.9, .9):
            bpy.ops.mesh.primitive_cylinder_add(radius=.36, depth=.28, location=(wx, wy, .36), rotation=(math.pi / 2, 0, 0)); wh = bpy.context.object; wh.parent = root; wh.data.materials.append(kit.mat_pbr('rubber'))
    for hy in (-.6, .6):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.14, location=(2.15, hy, .8)); h_ = bpy.context.object; h_.scale = (.4, 1, .8); h_.parent = root; h_.data.materials.append(HEAD)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-2.16, hy, .85)); t_ = bpy.context.object; t_.scale = (.05, .35, .14); t_.parent = root; t_.data.materials.append(TAIL)
    return root
for k, x in enumerate((-48, -20, 14, 37, 66)): car(x, -3.0 if k % 2 else 3.0, 0 if k % 2 else math.pi, k)
DRIVER = car(-80, -2.2, 0, 4)   # the moving car (keyed per shot)
CARLIGHTS = []
for hy in (-.6, .6):
    li = bpy.data.lights.new('beam', 'SPOT'); li.energy = 0; li.spot_size = math.radians(50); li.color = (1, .92, .8)
    lo = kit.link(bpy.data.objects.new('beam', li)); lo.parent = DRIVER; lo.location = (2.3, hy, .8); lo.rotation_euler = (0, math.radians(-95), 0); CARLIGHTS.append(lo)
TOWN_OBJS = new_objs(before)
# the cast: Nora (brave one, red beanie) is our 'you'; neighbors on porches/sidewalk look up too
NORA, NP = kit.character('nora', (0, 0, 0), 1.65); MIA, MP = kit.character('mia', (3, 4.6, .16), 1.6)
KAI, KP = kit.character('kai', (-4, -6.2, .16), 1.7); LEO, LP = kit.character('leo', (6, -5.5, .16), 1.68)
CAST = [(NORA, NP), (MIA, MP), (KAI, KP), (LEO, LP)]
# birds: little dark V shapes that flap across the sky
BIRDS = []; BIRDM = M('bird', (.02, .02, .03), .8)
for k in range(9):
    me = bpy.data.meshes.new('bird'); bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((0, 0, 0), (-.3, .9, .15), (-.3, -.9, .15), (.35, 0, 0))]
    bm.faces.new((v[0], v[1], v[3])); bm.faces.new((v[0], v[3], v[2])); bm.to_mesh(me); bm.free()
    b = kit.link(bpy.data.objects.new('bird', me)); b.data.materials.append(BIRDM); b.scale = (.5, .5, .5)
    dr = b.driver_add('scale', 1).driver; dr.expression = f'0.5*(0.55+0.45*sin(frame*0.9+{k}))'
    BIRDS.append(b)
# snowflakes (winter) / dust motes: one mesh of tiny quads
def speck_cloud(n, span, r, name, col, stren):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for _ in range(n):
        c = Vector((random.uniform(-span[0], span[0]), random.uniform(-span[1], span[1]), random.uniform(-span[2], span[2])))
        rr = r * random.uniform(.5, 1.4)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rr, matrix=Matrix.Translation(c))
    bm.to_mesh(me); bm.free(); ob = kit.link(bpy.data.objects.new(name, me))
    ob.data.materials.append(M(name + 'm', col, .5, emit=col, es=stren)); return ob
SNOWF = speck_cloud(2500, (40, 40, 25), .035, 'snowflakes', (.9, .95, 1), .3)
to_coll(TOWN_OBJS + [o for o, _ in CAST] + BIRDS, C_TOWN)
C_SNOW = coll('snow'); to_coll([SNOWF], C_SNOW)

# ------------------------------------------------------------------ BEACH set (equator, meters)
C_BEACH = coll('beach'); before = set(o.name for o in bpy.data.objects)
SAND = kit.mat_pbr('sand'); bsdf(SAND).inputs['Base Color'].default_value = (.36, .26, .16, 1); nz_mat(SAND, 3, .15)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); sd = bpy.context.object; sd.scale = (3000, 3000, 1); sd.data.materials.append(SAND)
sub = sd.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 6; sub.render_levels = 6
tx = bpy.data.textures.new('dune', 'CLOUDS'); tx.noise_scale = 30; dp = sd.modifiers.new('d', 'DISPLACE'); dp.texture = tx; dp.strength = 1.2
SEA = bpy.data.materials.new('seawater'); nt, N, L = kit.nodes(SEA); o_ = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
bs.inputs['Base Color'].default_value = (.0, .05, .07, 1); bs.inputs['Roughness'].default_value = .06; bs.inputs['IOR'].default_value = 1.333
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs['Vector'])
drv = mp.inputs['Location'].driver_add('default_value', 0).driver; drv.expression = 'frame*0.04'
wvn = N.new('ShaderNodeTexWave'); wvn.inputs['Scale'].default_value = .08; wvn.inputs['Distortion'].default_value = 6; wvn.inputs['Detail'].default_value = 6
L.new(mp.outputs[0], wvn.inputs['Vector']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(wvn.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
L.new(bs.outputs[0], o_.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -60, .9)); sea = bpy.context.object; sea.scale = (4000, 2000, 1); sea.location = (0, -1045, .9); sea.data.materials.append(SEA)
# foam line
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -46, .95)); fo = bpy.context.object; fo.scale = (4000, 2.0, 1); fo.data.materials.append(M('foam', (.9, .93, .95), .6))
fd = fo.driver_add('location', 1).driver; fd.expression = '-46 + 1.2*sin(frame*0.08)'
PALMS = []; FROND = M('frond', (.08, .22, .05), .6); FROND.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .2
TRUNK = M('palmtrunk', (.35, .26, .16), .9)
def palm(x, y, h, lean, yaw):
    root = kit.link(bpy.data.objects.new('palm', None)); root.location = (x, y, 0); root.rotation_euler = (0, 0, yaw)
    sway = kit.link(bpy.data.objects.new('palm_sway', None), root)
    dr = sway.driver_add('rotation_euler', 0).driver; dr.expression = f'0.03*sin(frame*0.05+{x:.1f})'
    pts = [(lean * (k / 8) ** 1.6 * h * .35, 0, h * k / 8) for k in range(9)]
    cu = bpy.data.curves.new('trunk', 'CURVE'); cu.dimensions = '3D'; sp_ = cu.splines.new('POLY'); sp_.points.add(len(pts) - 1)
    for p_, c_ in zip(sp_.points, pts): p_.co = (*c_, 1)
    cu.bevel_depth = .22; cu.bevel_resolution = 3; tr_ = kit.link(bpy.data.objects.new('trunk', cu)); tr_.parent = sway; tr_.data.materials.append(TRUNK)
    top = Vector(pts[-1])
    for k in range(9):
        a = 2 * math.pi * k / 9
        me = bpy.data.meshes.new('frond'); bm = bmesh.new(); L_ = random.uniform(3.2, 4.4)
        prev = None
        for j in range(9):
            t = j / 8; px = L_ * t; pz = .8 * t - 2.2 * t * t; wdt = .55 * math.sin(math.pi * min(1, t * 1.1))
            a_ = bm.verts.new((px, -wdt, pz)); b_ = bm.verts.new((px, wdt, pz - .05))
            if prev: bm.faces.new((prev[0], prev[1], b_, a_))
            prev = (a_, b_)
        bm.to_mesh(me); bm.free(); fr_ = kit.link(bpy.data.objects.new('frond', me)); fr_.parent = sway; fr_.location = top; fr_.rotation_euler = (0, 0, a)
        fr_.data.materials.append(FROND); s_ = fr_.modifiers.new('s', 'SOLIDIFY'); s_.thickness = .03
        dd = fr_.driver_add('rotation_euler', 1).driver; dd.expression = f'0.06*sin(frame*0.11+{k + x:.1f})'
    PALMS.append(root)
for k in range(9):
    palm(random.uniform(-40, 40), random.uniform(-14, 18), random.uniform(7, 11), random.uniform(.4, 1.2), random.uniform(0, 6.3))
# stilt hut + boats
bpy.ops.mesh.primitive_cube_add(size=1, location=(16, 8, 2.6)); hut = bpy.context.object; hut.scale = (5, 4, 2.4); hut.data.materials.append(WOOD)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4.4, depth=2.4, location=(16, 8, 5.0), rotation=(0, 0, math.pi / 4)); ht = bpy.context.object; ht.scale = (1.2, 1, 1); ht.data.materials.append(M('thatch', (.45, .35, .18), .95))
for px, py in ((13.8, 6.3), (18.2, 6.3), (13.8, 9.7), (18.2, 9.7)):
    bpy.ops.mesh.primitive_cylinder_add(radius=.12, depth=1.4, location=(px, py, .7)); bpy.context.object.data.materials.append(WOOD)
BOATS = []
for k, (bx, by) in enumerate(((-18, -70), (26, -110), (-60, -160))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(bx, by, 1.0)); bt = bpy.context.object; bt.scale = (3.5, 1.0, .5); bt.data.materials.append(M(f'boat{k}', CAR_COLS[k], .5))
    bd = bt.driver_add('location', 2).driver; bd.expression = f'1.0+0.12*sin(frame*0.1+{k})'; BOATS.append(bt)
for k in range(6):
    palm(random.choice((-1, 1)) * random.uniform(4, 12), random.uniform(2, 9), random.uniform(6, 9), random.uniform(.6, 1.3), random.uniform(0, 6.3))
for k, (ux, uy) in enumerate(((-6, -12), (7, -16), (-14, -22))):
    bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=2.4, location=(ux, uy, 1.2)); bpy.context.object.data.materials.append(TRIM)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1.6, depth=.6, location=(ux, uy, 2.5)); bpy.context.object.data.materials.append(M(f'umb{k}', CAR_COLS[k + 1], .6))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(ux + 1, uy, .3)); tw = bpy.context.object; tw.scale = (1.8, .8, .05); tw.data.materials.append(M(f'towel{k}', CAR_COLS[(k + 3) % 5], .8))
for k in range(25):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(.3, 1.4), location=(random.uniform(-60, 60), random.uniform(-44, -30), .4)); rk = bpy.context.object
    rk.scale = (1, random.uniform(.6, 1.3), random.uniform(.4, .8)); rk.data.materials.append(kit.mat_pbr('rock'))
BEACH_OBJS = new_objs(before)
NORA_B, NBP = kit.character('nora', (0, 0, .3), 1.65)
to_coll(BEACH_OBJS + [NORA_B], C_BEACH)

# ------------------------------------------------------------------ ICE set (barren frozen land, meters)
C_ICE = coll('ice'); before = set(o.name for o in bpy.data.objects)
ter = kit.terrain(size=3000, height=24, scale=4, kind='snow', seed=2, res=7); ter.location.z = -16
for k in range(30):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=random.uniform(2, 9), location=(random.uniform(-500, -40), random.uniform(-200, 200), random.uniform(-2, 2)))
    rk = bpy.context.object; rk.scale = (1, random.uniform(.6, 1.4), random.uniform(.4, .9)); rk.data.materials.append(kit.mat_pbr('rock'))
    t2 = rk.modifiers.new('d', 'DISPLACE'); tx2 = bpy.data.textures.new('r', 'CLOUDS'); tx2.noise_scale = .8; t2.texture = tx2; t2.strength = 1.5
    sn = rk.copy(); sn.data = rk.data; kit.link(sn); sn.scale = (1.02 * rk.scale[0], 1.02 * rk.scale[1], .6 * rk.scale[2]); sn.location.z += rk.scale[2] * 1.5; sn.data.materials.append(SNOWM)
ICE_OBJS = new_objs(before); to_coll(ICE_OBJS, C_ICE)

# ------------------------------------------------------------------ SPACE set (Earth radius = 2 units)
C_SPACE = coll('space'); before = set(o.name for o in bpy.data.objects)
SUN_SPACE = Vector((-.6, -.5, .8)).normalized()
ER = 2.0
E_ROOT, E_SPIN = kit.earth(R=ER, sun_dir=tuple(SUN_SPACE), tilt_deg=23.4, face_lon=-20)
RS = annulus_unit('ring_space', 512, 16); RS.scale = (ER, ER, ER); RS.parent = E_ROOT; RS.data.materials.append(RMAT_SPACE)
# Roche limit marker: thin glowing dashed circle at 1.86 R (Space.com: a Moon-like body breaks up inside ~11,850 km)
ROCHE = kit.link(bpy.data.objects.new('roche', bpy.data.meshes.new('roche')))
bm = bmesh.new(); segs = 96
for k in range(segs):
    if k % 2: continue
    a0, a1 = 2 * math.pi * k / segs, 2 * math.pi * (k + 1) / segs
    v = [bm.verts.new((r * math.cos(a), r * math.sin(a), 0)) for a in (a0, a1) for r in (1.9 * ER, 1.92 * ER)]
    bm.faces.new((v[0], v[1], v[3], v[2]))
bm.to_mesh(ROCHE.data); bm.free(); ROCHE.parent = E_ROOT
RM_ = kit.mat_emit('roche', (1, .45, .2), 3.0); ROCHE.data.materials.append(RM_); ROCHE.visible_shadow = False
# rock meshes for asteroid + rubble
ROCKM = kit.mat_pbr('rock'); bsdf(ROCKM).inputs['Base Color'].default_value = (.32, .29, .26, 1); nz_mat(ROCKM, 20, .4)
ROCK_MESHES = []
for k in range(5):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); r_ = bpy.context.object
    r_.scale = (random.uniform(.7, 1.3), random.uniform(.6, 1.1), random.uniform(.5, 1.0)); bpy.ops.object.transform_apply(scale=True)
    dm = r_.modifiers.new('d', 'DISPLACE'); tx3 = bpy.data.textures.new(f'rk{k}', 'CLOUDS'); tx3.noise_scale = .5; dm.texture = tx3; dm.strength = .35
    bpy.context.view_layer.objects.active = r_; bpy.ops.object.modifier_apply(modifier='d')
    r_.data.materials.append(ROCKM); kit.smooth(r_, 0); ROCK_MESHES.append(r_.data); bpy.data.objects.remove(r_)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1); AST = bpy.context.object; AST.name = 'asteroid'
AST.scale = (1.3, .9, .8); dm = AST.modifiers.new('d', 'DISPLACE'); tx4 = bpy.data.textures.new('ast', 'CLOUDS'); tx4.noise_scale = .45; tx4.noise_depth = 4; dm.texture = tx4; dm.strength = .3
AST.data.materials.append(ROCKM); kit.smooth(AST, 0); AST.parent = E_ROOT
FRAG = []
for k in range(160):
    o = kit.link(bpy.data.objects.new(f'frag{k}', ROCK_MESHES[k % 5])); o.parent = E_ROOT; FRAG.append(o)
    o['seed'] = random.random(); o['sp'] = random.gauss(0, 1); o['rr'] = random.gauss(0, 1); o['zz'] = random.gauss(0, 1)
    o['sz'] = random.uniform(.25, 1.0) ** 1.5
# meteor streaks (glowing) for 'debris rained down'
METEORS = []; METM = kit.mat_emit('meteor', (1, .55, .25), 18)
for k in range(18):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=12, ring_count=8); mt = bpy.context.object; mt.scale = (.012, .012, .09); mt.data.materials.append(METM)
    mt.visible_shadow = False; METEORS.append(mt)
SPACE_OBJS = new_objs(before); to_coll(SPACE_OBJS, C_SPACE)
# dense rubble slab for the skim shot: rocks inside the ring plane at ~1.5 R, parented to the tilt root
C_SKIM = coll('skim'); before = set(o.name for o in bpy.data.objects)
SKIM = kit.link(bpy.data.objects.new('skim', None)); SKIM.parent = E_ROOT; SKIM.location = (1.5 * ER, 0, 0)
for k in range(420):
    o = kit.link(bpy.data.objects.new(f'sk{k}', ROCK_MESHES[k % 5])); o.parent = SKIM
    o.location = (random.uniform(-.25, .25), random.uniform(-.9, .9), random.gauss(0, .004))
    s_ = random.uniform(.002, .009) * (3 if random.random() < .06 else 1); o.scale = (s_, s_, s_)
    o.rotation_euler = (random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6))
    dr = o.driver_add('rotation_euler', 2).driver; dr.expression = f'{random.uniform(0, 6):.2f}+frame*{random.uniform(-.05, .05):.3f}'
SKIM_DUST = speck_cloud(3000, (.25, .9, .006), .0004, 'ringdust', (.8, .72, .6), .4); SKIM_DUST.parent = SKIM
to_coll(new_objs(before), C_SKIM)
# Saturn (real map + real ring profile) for line 1
C_SAT = coll('saturn'); before = set(o.name for o in bpy.data.objects)
S_ROOT, S_SPIN, S_MESH = kit.planet('saturn', R=2.0, tilt_deg=26.7)
S_ROOT.location = (0, 0, 0)
to_coll(new_objs(before), C_SAT)

# ------------------------------------------------------------------ GLOBE set: ancient-Earth DIAGRAM (466 million years ago)
C_GLOBE = coll('globe'); before = set(o.name for o in bpy.data.objects)
G_ROOT = kit.link(bpy.data.objects.new('globe_root', None)); G_ROOT.rotation_euler = (math.radians(12), 0, 0)
G_SPIN = kit.link(bpy.data.objects.new('globe_spin', None), G_ROOT)
CAPS = [(-150, 55, 26), (-40, 62, 22), (60, 52, 30), (150, 64, 22), (-100, -58, 24), (20, -55, 22), (120, -50, 20), (-140, -40, 12), (100, 40, 12)]
EQ = [(-112, 9, 13, 8), (-62, -10, 12, 7), (-18, 14, 10, 6)]
def dirv(lon, lat): lo, la = math.radians(lon), math.radians(lat); return Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)))
def globe_mat(name, lo, hi, rough, band=False):
    m = bpy.data.materials.new(name); nt, N, L = kit.nodes(m); o_ = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    lat = N.new('ShaderNodeMath'); lat.operation = 'ABSOLUTE'; L.new(sp.outputs['Z'], lat.inputs[0])   # |z| / R (R = 1 in object space)
    nzg = N.new('ShaderNodeTexNoise'); nzg.inputs['Scale'].default_value = 3.0; nzg.inputs['Detail'].default_value = 8; nzg.inputs['Roughness'].default_value = .6
    L.new(tc.outputs['Object'], nzg.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); L.new(nzg.outputs['Fac'], cr.inputs[0]); cr.color_ramp.elements[0].color = (*lo, 1); cr.color_ramp.elements[1].color = (*hi, 1)
    lv = N.new('ShaderNodeValue'); lv.name = 'land'; lv.outputs[0].default_value = 1.0
    icev = N.new('ShaderNodeValue'); icev.name = 'ice'; icev.outputs[0].default_value = .97     # ice reaches down to |z| > ice
    icem = N.new('ShaderNodeMath'); icem.operation = 'SUBTRACT'; L.new(lat.outputs[0], icem.inputs[0]); L.new(icev.outputs[0], icem.inputs[1])
    jit = N.new('ShaderNodeMath'); jit.operation = 'MULTIPLY_ADD'; L.new(nzg.outputs['Fac'], jit.inputs[0]); jit.inputs[1].default_value = .08; L.new(icem.outputs[0], jit.inputs[2])
    icef = N.new('ShaderNodeMapRange'); icef.inputs['From Min'].default_value = .02; icef.inputs['From Max'].default_value = .05; icef.clamp = True; L.new(jit.outputs[0], icef.inputs[0])
    mixi = N.new('ShaderNodeMix'); mixi.data_type = 'RGBA'; L.new(icef.outputs[0], mixi.inputs['Factor']); L.new(cr.outputs[0], mixi.inputs[6]); mixi.inputs[7].default_value = (.88, .94, 1, 1)
    # land mask: smooth noisy-edged caps (diagram continents)
    nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L.new(tc.outputs['Object'], nrm.inputs[0])
    nze = N.new('ShaderNodeTexNoise'); nze.inputs['Scale'].default_value = 4.0; nze.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nze.inputs['Vector'])
    acc = None
    for (clo, cla, ang) in CAPS + [(a, b, c) for a, b, c, _ in EQ]:
        dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(nrm.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = dirv(clo, cla)
        ac = N.new('ShaderNodeMath'); ac.operation = 'ARCCOSINE'; L.new(dt.outputs['Value'], ac.inputs[0])
        lim = N.new('ShaderNodeMath'); lim.operation = 'MULTIPLY_ADD'; L.new(nze.outputs['Fac'], lim.inputs[0]); lim.inputs[1].default_value = math.radians(ang) * .7; lim.inputs[2].default_value = math.radians(ang) * .65
        df = N.new('ShaderNodeMath'); df.operation = 'SUBTRACT'; L.new(lim.outputs[0], df.inputs[0]); L.new(ac.outputs[0], df.inputs[1])
        if acc is None: acc = df
        else: mxn = N.new('ShaderNodeMath'); mxn.operation = 'MAXIMUM'; L.new(acc.outputs[0], mxn.inputs[0]); L.new(df.outputs[0], mxn.inputs[1]); acc = mxn
    lm = N.new('ShaderNodeMapRange'); lm.inputs['From Min'].default_value = 0; lm.inputs['From Max'].default_value = .012; lm.clamp = True; L.new(acc.outputs[0], lm.inputs[0])
    lc = N.new('ShaderNodeValToRGB'); L.new(nzg.outputs['Fac'], lc.inputs[0]); lc.color_ramp.elements[0].color = (.24, .2, .13, 1); lc.color_ramp.elements[1].color = (.5, .42, .28, 1)
    ml = N.new('ShaderNodeMix'); ml.data_type = 'RGBA'; L.new(lm.outputs[0], ml.inputs['Factor']); L.new(cr.outputs[0], ml.inputs[6]); L.new(lc.outputs[0], ml.inputs[7])
    L.new(ml.outputs[2], mixi.inputs[6])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough; rr.inputs['To Max'].default_value = .85; L.new(lm.outputs[0], rr.inputs[0])
    L.new(mixi.outputs[2], bs.inputs['Base Color']); L.new(rr.outputs[0], bs.inputs['Roughness'])
    bandv = N.new('ShaderNodeValue'); bandv.name = 'band'; bandv.outputs[0].default_value = 0.0
    if band:   # +-30 deg band highlight (emission), keyed by 'band'
        bm_ = N.new('ShaderNodeMapRange'); bm_.inputs['From Min'].default_value = .5; bm_.inputs['From Max'].default_value = .47; bm_.clamp = True; L.new(lat.outputs[0], bm_.inputs[0])
        bmul = N.new('ShaderNodeMath'); bmul.operation = 'MULTIPLY'; L.new(bm_.outputs[0], bmul.inputs[0]); L.new(bandv.outputs[0], bmul.inputs[1])
        bs.inputs['Emission Color'].default_value = (1, .55, .15, 1); L.new(bmul.outputs[0], bs.inputs['Emission Strength'])
    L.new(bs.outputs[0], o_.inputs[0]); return m
GM = globe_mat('globe_ocean', (.01, .05, .13), (.02, .13, .24), .42, band=True)
GLM = GM
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=192, ring_count=96); GLOBE = bpy.context.object; GLOBE.name = 'globe'; kit.smooth(GLOBE, 0)
GLOBE.scale = (2, 2, 2); GLOBE.parent = G_SPIN; GLOBE.data.materials.append(GM)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=96, ring_count=48); GATM = bpy.context.object; GATM.scale = (2.07, 2.07, 2.07); GATM.parent = G_ROOT
GATM.data.materials.append(kit.mat_atmo_real(tuple(SUN_SPACE), (.35, .6, 1), 2.0)); GATM.visible_shadow = False
# +-30 deg latitude lines (glowing circles)
LATM = kit.mat_emit('latline', (1, .75, .3), 8.0); LATLINES = []
for s in (-1, 1):
    z = 2.0 * math.sin(math.radians(30)); r = 2.0 * math.cos(math.radians(30)) * 1.005
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.012, major_segments=192, minor_segments=8, location=(0, 0, s * z)); ln_ = bpy.context.object
    ln_.parent = G_SPIN; ln_.data.materials.append(LATM); ln_.visible_shadow = False; LATLINES.append(ln_)
CRATERS = []; CRM = kit.mat_emit('crater', (1, .38, .1), 0.0); CRM_N = [n for n in CRM.node_tree.nodes if n.type == 'EMISSION'][0]
rnd = random.Random(21)
for (glon, glat, a, n) in EQ:
    for j in range(n):
        lo_ = glon + rnd.uniform(-.55, .55) * a; la_ = max(-27, min(27, glat + rnd.uniform(-.55, .55) * a))
        p_ = dirv(lo_, la_) * 2.012
        bpy.ops.mesh.primitive_cylinder_add(radius=.055, depth=.012, vertices=24); c_ = bpy.context.object; c_.location = p_
        c_.rotation_euler = p_.to_track_quat('Z', 'Y').to_euler(); c_.parent = G_SPIN; c_.data.materials.append(CRM); c_.visible_shadow = False
        CRATERS.append(c_)
RA = annulus_unit('ring_globe', 512, 16); RA.scale = (2, 2, 2); RA.parent = G_ROOT; RA.data.materials.append(RMAT_GLOBE)
GLOBE_OBJS = new_objs(before); to_coll(GLOBE_OBJS, C_GLOBE)
print('craters', len(CRATERS), flush=True)

SETS = {'town': [C_TOWN, C_SKY], 'beach': [C_BEACH, C_SKY], 'ice': [C_ICE, C_SKY], 'space': [C_SPACE], 'skim': [C_SPACE, C_SKIM],
        'saturn': [C_SAT], 'globe': [C_GLOBE], 'globe_space': [C_GLOBE, C_SPACE]}
ALLC = [C_TOWN, C_SKY, C_BEACH, C_ICE, C_SPACE, C_SKIM, C_SAT, C_GLOBE, C_SNOW]
def use_set(name, extra=()):
    on = set(SETS[name]) | set(extra)
    for c in ALLC: c.hide_render = c not in on

# ------------------------------------------------------------------ state helpers
ANIMATED = [CAM, TGT, cd, DRIVER, E_SPIN, E_ROOT, AST, SKIM, S_SPIN, G_SPIN, G_ROOT, SNOWF, NORA, NORA_B] + FRAG + METEORS + BIRDS + [o for o, _ in CAST] + CRATERS + LATLINES
def mat_val(m, name): return m.node_tree.nodes[name].outputs[0]
def reset_state():
    for o in ANIMATED: clear_anim(o)
    for _, P in CAST + [(NORA_B, NBP)]:
        for k_ in ('head', 'arm_l', 'arm_r', 'leg_l', 'leg_r'): clear_anim(P[k_])
        P['head'].rotation_euler = (0, 0, math.radians(-90))
        P['arm_l'].rotation_euler = (0, -math.radians(12), 0); P['arm_r'].rotation_euler = (0, math.radians(12), 0)
    for m in (RMAT_SKY, RMAT_SPACE, RMAT_GLOBE, GM, CRM, WINM, BULB, HEAD, TAIL, GRASS) + tuple(ROOFS):
        if m.node_tree.animation_data: m.node_tree.animation_data_clear()
    for m in (RMAT_SKY, RMAT_SPACE, RMAT_GLOBE): mat_val(m, 'build').default_value = 1.2; mat_val(m, 'opacity').default_value = 1.0
    for m in (GM,): mat_val(m, 'band').default_value = 0.0; mat_val(m, 'ice').default_value = .97
    mat_val(RMAT_SKY, 'glowv').default_value = .03
    CRM_N.inputs['Strength'].default_value = 0.0
    for c_ in CRATERS: c_.hide_render = False
    for l_ in LATLINES: l_.hide_render = True
    cd.dof.use_dof = False; cd.lens = 30; CAM.parent = None; TGT.parent = None
    CAM.delta_location = (0, 0, 0); TGT.delta_location = (0, 0, 0)
    RG_SOL.show_render = False; ROCHE.hide_render = True; AST.hide_render = True; RS.hide_render = False; RA.hide_render = True
    for f_ in FRAG: f_.hide_render = True; f_.location = (0, 0, 1000)
    for m_ in METEORS: m_.hide_render = True
    for b in BIRDS: b.location = (0, 0, -100)
    lights(0, 0, 0)
    winter(False)
    DRIVER.location = (-300, -2.2, 0)
    SNOWF.location = (0, 0, -500)
    sc.cycles.samples = SAMPLES
def lights(win, lamp, car_):
    bsdf(WINM).inputs['Emission Strength'].default_value = win
    bsdf(BULB).inputs['Emission Strength'].default_value = lamp * 6
    for l_ in LAMPS: l_.data.energy = lamp * 300
    bsdf(HEAD).inputs['Emission Strength'].default_value = car_ * 20; bsdf(TAIL).inputs['Emission Strength'].default_value = car_ * 8
    for l_ in CARLIGHTS: l_.data.energy = car_ * 2500
def winter(on):
    if on:
        GRASS_CR.color_ramp.elements[0].color = (.75, .78, .85, 1); GRASS_CR.color_ramp.elements[1].color = (.95, .96, 1, 1)
        for m in ROOFS: bsdf(m).inputs['Base Color'].default_value = (.9, .92, .96, 1)
        bsdf(LEAF).inputs['Base Color'].default_value = (.75, .78, .8, 1)
    else:
        GRASS_CR.color_ramp.elements[0].color = (.06, .11, .035, 1); GRASS_CR.color_ramp.elements[1].color = (.12, .21, .07, 1)
        for i_, m in enumerate(ROOFS): bsdf(m).inputs['Base Color'].default_value = (*ROOF_COLS[i_ % len(ROOF_COLS)], 1)
        bsdf(LEAF).inputs['Base Color'].default_value = (.12, .3, .05, 1)
def place(o, loc, yaw=0.0): o.location = loc; o.rotation_euler = (0, 0, math.radians(yaw))
def look_up(P, f0, f1, pitch=-40, yaw=0.0, f_turn=None):
    """head tilts up to the sky (with anticipation and a small settle)"""
    h = P['head']; ft = f_turn or f0
    key(h, 'rotation_euler', ft, (0, math.radians(-5), math.radians(-90)))
    key(h, 'rotation_euler', ft + 9, (math.radians(yaw), math.radians(pitch - 5), math.radians(-90)))
    key(h, 'rotation_euler', ft + 14, (math.radians(yaw), math.radians(pitch), math.radians(-90)))
    key(h, 'rotation_euler', f1, (math.radians(yaw * .8), math.radians(pitch + 3), math.radians(-90)))
def point_up(P, f, side='arm_r'):
    a = P[side]; sgn = 1 if side == 'arm_r' else -1
    key(a, 'rotation_euler', f, (0, sgn * math.radians(12), 0)); key(a, 'rotation_euler', f + 6, (math.radians(-165), sgn * math.radians(5), 0))
    key(a, 'rotation_euler', f + 10, (math.radians(-150), sgn * math.radians(8), 0))
def point_back(P, f, side='arm_r'):
    a = P[side]; sgn = 1 if side == 'arm_r' else -1
    key(a, 'rotation_euler', f, (0, sgn * math.radians(12), 0)); key(a, 'rotation_euler', f + 6, (math.radians(160), sgn * math.radians(-10), 0))
    key(a, 'rotation_euler', f + 10, (math.radians(145), sgn * math.radians(-6), 0))
def walk(o, P, f0, f1, p0, p1, yaw):
    key(o, 'location', f0, Vector(p0), 'LINEAR'); key(o, 'location', f1, Vector(p1), 'LINEAR'); o.rotation_euler = (0, 0, math.radians(yaw))
    for f in range(f0, f1 + 1, 6):
        s = 1 if ((f - f0) // 6) % 2 else -1
        key(P['leg_l'], 'rotation_euler', f, (math.radians(25 * s), 0, 0)); key(P['leg_r'], 'rotation_euler', f, (math.radians(-25 * s), 0, 0))
        key(P['arm_l'], 'rotation_euler', f, (math.radians(-20 * s), -math.radians(12), 0)); key(P['arm_r'], 'rotation_euler', f, (math.radians(20 * s), math.radians(12), 0))
def birds(f0, f1, start, vel, spread=6.0):
    for k, b in enumerate(BIRDS):
        off = Vector((random.uniform(-spread, spread), random.uniform(-spread, spread) * .4, random.uniform(-spread, spread) * .5))
        key(b, 'location', f0, Vector(start) + off, 'LINEAR'); key(b, 'location', f1, Vector(start) + off + Vector(vel) * (f1 - f0) / 24, 'LINEAR')
        b.rotation_euler = (0, 0, math.atan2(vel[1], vel[0]))
def drive(f0, f1, x0, x1, y=-2.2):
    key(DRIVER, 'location', f0, Vector((x0, y, 0)), 'LINEAR'); key(DRIVER, 'location', f1, Vector((x1, y, 0)), 'LINEAR'); DRIVER.rotation_euler = (0, 0, 0 if x1 > x0 else math.pi)
def snow_follow(f0, f1, center, fall=3.0):
    key(SNOWF, 'location', f0, Vector(center) + Vector((0, 0, 4)), 'LINEAR'); key(SNOWF, 'location', f1, Vector(center) + Vector((1.2, 0, 4 - fall * (f1 - f0) / 24)), 'LINEAR')
# --- space helpers (coordinates in the Earth's equatorial frame = E_ROOT local)
def eq2world(p): return E_ROOT.matrix_world @ Vector(p)
def orbit_pt(r, a, z=0.0): return Vector((r * math.cos(a), r * math.sin(a), z))
def spin_earth(f0, f1, deg=6.0, spinobj=None):
    s = spinobj or E_SPIN; key(s, 'rotation_euler', f0, (0, 0, 0), 'LINEAR'); key(s, 'rotation_euler', f1, (0, 0, math.radians(deg) * (f1 - f0) / 48), 'LINEAR')
def rubble(f0, f1, a_start, a_rate, stretch0, stretch1, r=1.55 * ER, tilt_z=0.0, scale=.02, root=None, steps=6):
    """fragments travel along an orbit; their spread along the path grows from stretch0 to stretch1 (tidal stretching)"""
    for o in FRAG:
        o.hide_render = False
        if root is not None: o.parent = root
        s_ = o['sz'] * scale; o.scale = (s_, s_, s_)
        for j in range(steps + 1):
            u = j / steps; f = int(f0 + (f1 - f0) * u); st = stretch0 + (stretch1 - stretch0) * u
            a = a_start + a_rate * u + o['sp'] * st; rr = r + o['rr'] * st * .35 * r * .2; zz = tilt_z + o['zz'] * st * .05
            key(o, 'location', f, orbit_pt(rr, a, zz), 'LINEAR')
            key(o, 'rotation_euler', f, (o['seed'] * 6 + u * 4, o['seed'] * 3 + u * 3, u * 2), 'LINEAR')

SHOTS = []
def shot(name, line, t0, t1, setname, extra=()):
    def deco(fn): SHOTS.append((name, line, t0, t1, setname, extra, fn)); return fn
    return deco
LAT_TOWN = 20.0

# =================================================================== SHOTS
@shot('0a', 0, -XF, T(0), 'town')
def s0a(f0, f1):   # HOOK: dusk; low angle behind Nora; the ring's sunlit arch blazes across the violet sky; fast push-in + tilt up
    sc.world = W['dusk']; set_sun(sun_dir(1.5, 115), 3.0, (1, .55, .3)); ring_lat(LAT_TOWN); lights(4, 1, 1)
    place(NORA, (0, 0, 0), 128); look_up(NP, f0, f1, -12, yaw=8, f_turn=f0 - 12); point_back(NP, f0 - 8, 'arm_l'); kit.set_expr(NP, f0, 'surprised')
    place(MIA, (-5.0, -3.0, .0), -70); look_up(MP, f0, f1, -30, f_turn=f0 + 6)
    drive(f0, f1, -90, -60, -2.2); birds(f0, f1, (-120, 30, 40), (2, -14, 1))
    camk(f0, (1.7, 1.1, .45), (-30, -6, 16.0), 15); camk(f1, (1.3, .9, .55), (-30, -5, 18.0), 16)
    handheld(f0, f1, .006, 1.2)
@shot('1a', 1, -XF, 1.05, 'saturn')
def s1a(f0, f1):   # Saturn, real map + real ring profile, camera sweeping over the ring plane
    sc.world = W['space']; set_sun((-1, -.6, .25), 5.0, (1, .96, .9))
    key(S_SPIN, 'rotation_euler', f0, (0, 0, 0), 'LINEAR'); key(S_SPIN, 'rotation_euler', f1, (0, 0, math.radians(8)), 'LINEAR')
    camk(f0, (-5.5, -12.5, 5.4), (.3, 0, -.2), 30); camk(f1, (-3.5, -13.0, 4.4), (.3, 0, 0), 31)
    handheld(f0, f1, .003)
@shot('1b', 1, 1.05, T(1), 'space')
def s1b(f0, f1):   # ...Earth with the same kind of ring: slow dolly back, Earth turning
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0, (1, .96, .9)); spin_earth(f0, f1, 5)
    camk(f0, (-1.5, -6.6, 3.6), (0, 0, 0), 32); camk(f1, (-2.4, -8.2, 4.4), (0, 0, 0), 30)
    handheld(f0, f1, .003)
@shot('2a', 2, -XF, 2.1, 'space')
def s2a(f0, f1):   # an asteroid tumbles toward Earth and crosses the Roche-limit circle (not to scale)
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 5); ROCHE.hide_render = False; AST.hide_render = False; RS.hide_render = True
    AST.scale = (.13, .09, .08)
    key(AST, 'location', f0, orbit_pt(3.3 * ER, -1.95, .25), 'LINEAR'); key(AST, 'location', f1, orbit_pt(1.86 * ER, -1.42, .03), 'LINEAR')
    key(AST, 'rotation_euler', f0, (0, 0, 0), 'LINEAR'); key(AST, 'rotation_euler', f1, (1.4, .8, .6), 'LINEAR')
    sc.frame_set(f0); a0 = eq2world(orbit_pt(3.0 * ER, -1.9, .25)); sc.frame_set(f1); a1 = eq2world(orbit_pt(1.86 * ER, -1.42, .03))
    camk(f0, a0 + Vector((-.9, -1.6, .55)), a0 * .6, 26); camk(f1, a1 + Vector((-1.7, -2.4, .7)), a1 * .55, 26)
    handheld(f0, f1, .004)
@shot('2b', 2, 2.1, T(2), 'space')
def s2b(f0, f1):   # close: gravity tears it apart, the rubble stretches out along its orbit
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 5); RS.hide_render = True
    fb = f0 + 6; AST.hide_render = False; AST.scale = (.13, .09, .08)
    key(AST, 'location', f0, orbit_pt(1.84 * ER, -1.4, .02), 'LINEAR'); key(AST, 'location', fb, orbit_pt(1.82 * ER, -1.36, .02), 'LINEAR')
    key(AST, 'scale', fb - 1, Vector((.13, .09, .08))); key(AST, 'scale', fb, Vector((0, 0, 0)), 'CONSTANT')
    rubble(f0, f1, -1.36, .3, .004, .1, r=1.8 * ER, tilt_z=.02, scale=.05)
    for o in FRAG: key(o, 'scale', f0, Vector((0, 0, 0)), 'CONSTANT'); s_ = o['sz'] * .05; key(o, 'scale', fb, Vector((s_, s_, s_)), 'CONSTANT')
    for j, u in enumerate((0, .5, 1)):
        f = int(f0 + (f1 - f0) * u); c = eq2world(orbit_pt(1.8 * ER, -1.36 + .3 * u, .02))
        camk(f, c + Vector((.25 - .5 * u, -1.0 - .5 * u, .4 + .25 * u)), c + Vector((.0, .0, -.05)), 30 - 2 * u)
    shake(fb, .02, 8); dof(4.0, None, 1.2)
@shot('3a', 3, -XF, 2.15, 'space')
def s3a(f0, f1):   # wide: the rubble stream wraps all the way around and flattens into a ring
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 5)
    rubble(f0, f1, -.95, 2.2, .14, .9, r=1.55 * ER, scale=.02)
    b = mat_val(RMAT_SPACE, 'build'); keyv(b, f0, .08); keyv(b, f1, 1.15)
    camk(f0, (1.2, -5.6, 4.6), (0, 0, 0), 30); camk(f1, (-.6, -6.6, 3.6), (0, 0, 0), 31)
    handheld(f0, f1, .003)
@shot('3b', 3, 2.15, T(3), 'skim')
def s3b(f0, f1):   # skim just above the new ring: rubble rushing past, Earth huge alongside
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 5)
    CAM.parent = SKIM; TGT.parent = SKIM; mat_val(RMAT_SPACE, 'opacity').default_value = .55
    camk(f0, (.05, -.5, .03), (-.35, .1, -.02), 18, 'LINEAR'); camk(f1, (.04, -.95, .028), (-.35, -.3, -.02), 18, 'LINEAR')
    handheld(f0, f1, .004, 1.5); dof(5.6, None, .25)
@shot('4a', 4, -XF, 2.0, 'beach')
def s4a(f0, f1):   # EQUATOR: from the shore, the ring is edge-on: a thin bright line rising straight up from the horizon
    sc.world = W['equator']; set_sun(sun_dir(30, 140), 2.4, (1, .78, .55)); ring_lat(.5); RG_SOL.show_render = True; mat_val(RMAT_SKY, 'glowv').default_value = 4.0
    place(NORA_B, (1.8, -3.0, .5), 200); look_up(NBP, f0, f1, -35, f_turn=f0 + 4)
    camk(f0, (4.0, 6.0, 1.4), (-2, -60, 4), 18); camk(f1, (3.5, 4.5, 1.6), (-2, -60, 18), 18)
    handheld(f0, f1, .004)
@shot('4b', 4, 2.0, T(4), 'beach')
def s4b(f0, f1):   # low angle under the palms looking up the line toward the zenith
    sc.world = W['equator']; set_sun(sun_dir(30, 140), 2.4, (1, .78, .55)); ring_lat(.5); RG_SOL.show_render = True; mat_val(RMAT_SKY, 'glowv').default_value = 4.0
    place(NORA_B, (0, -2, .5), 180); look_up(NBP, f0, f1, -60, f_turn=f0); point_up(NBP, f0 + 8)
    camk(f0, (1.2, 1.5, .6), (-1, -8, 12), 15); camk(f1, (.8, 1.2, .5), (-.6, -5, 14), 15)
    handheld(f0, f1, .005); dof(4.0, None, 4.0)
@shot('5a', 5, -XF, 1.8, 'town')
def s5a(f0, f1):   # FARTHER NORTH, day: the arch spans the sky over the street; a car drives by, neighbors look up
    sc.world = W['day']; set_sun(sun_dir(62, 150), 4.0, (1, .96, .9)); ring_lat(LAT_TOWN); lights(0, 0, 0)
    place(KAI, (4, -6.2, .16), -100); look_up(KP, f0, f1, -30, f_turn=f0 - 6); place(LEO, (-2, 5.5, .16), -80); look_up(LP, f0, f1, -30, f_turn=f0 + 3)
    drive(f0, f1, 0, -35); birds(f0, f1, (-90, 40, 45), (2, -16, 1))
    camk(f0, (26, 3.5, 2.0), (-40, -2, 15), 15); camk(f1, (20, 2.5, 2.3), (-40, 2, 17), 15)
    handheld(f0, f1, .004)
@shot('5b', 5, 1.8, T(5), 'town')
def s5b(f0, f1):   # ...and at night: the arch glows over the lamp-lit street, cut by the dark band of Earth's shadow
    sc.world = W['night']; set_sun(sun_dir(-16, 175), 4.0, (1, .95, .9)); ring_lat(LAT_TOWN); lights(5, 1.2, 1)
    place(KAI, (4, -6.2, .16), -100); look_up(KP, f0, f1, -30); place(LEO, (-2, 5.5, .16), -80); look_up(LP, f0, f1, -30)
    drive(f0, f1, -60, -20, 2.2)
    camk(f0, (18, -3.5, 2.0), (-40, 3, 15), 15); camk(f1, (14, -2.5, 2.2), (-40, -1, 17), 15)
    handheld(f0, f1, .004)
@shot('6a', 6, -XF, 2.0, 'space')
def s6a(f0, f1):   # the ring's shadow lies across the winter (northern) hemisphere
    sc.world = W['space']; set_sun(SUN_SPACE, 5.5); spin_earth(f0, f1, 5)
    camk(f0, (-4.6, -3.6, 2.2), (0, 0, .5), 34); camk(f1, (-3.8, -4.6, 2.0), (0, 0, .55), 36)
    handheld(f0, f1, .003)
@shot('6b', 6, 2.0, T(6), 'town', (C_SNOW,))
def s6b(f0, f1):   # winter in town under the shadow band: snow falling, low sun glinting through the ring, Mia shivers
    sc.world = W['winter']; set_sun(sun_dir(9, 10), 2.6, (1, .8, .6)); ring_lat(LAT_TOWN); lights(2.5, .5, 0); winter(True)
    place(MIA, (0, -2.0, .16), -60); look_up(MP, f0, f1, -25); kit.set_expr(MP, f0, 'worried')
    for k_, f in enumerate(range(f0, f1, 3)): key(MIA, 'rotation_euler', f, (0, math.radians(1.5 * (-1) ** k_), math.radians(-60)))
    snow_follow(f0, f1, (-1, -1, 0), 2.0)
    camk(f0, (3.6, -3.4, 1.5), (-40, 2, 12), 18); camk(f1, (2.6, -3.0, 1.45), (-40, 3, 13), 19)
    handheld(f0, f1, .004); dof(4.0, MIA)
@shot('7a', 7, -XF, T(7), 'space')
def s7a(f0, f1):   # THE TWIST?: whip around the ringed Earth toward its night side, ring fading out (rewind)
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, -120)
    o = mat_val(RMAT_SPACE, 'opacity'); keyv(o, f0, 1.0); keyv(o, f1 - 4, .0)
    camk(f0, (-3.6, -6.0, 1.6), (0, 0, 0), 26); camk(f1, (4.4, -4.4, .9), (0, 0, 0), 34)
    shake(f0 + 2, .01, 6)
@shot('8a', 8, -XF, 2.1, 'globe')
def s8a(f0, f1):   # 466 million years ago: rocks streak in and hit near the equator of the ancient-Earth diagram
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 8, G_SPIN)
    for c_ in CRATERS: c_.hide_render = True
    hits = random.Random(3).sample(range(len(CRATERS)), 7)
    for k_, m_ in enumerate(METEORS[:7]):
        m_.hide_render = False; c_ = CRATERS[hits[k_]]; sc.frame_set(f0); fh = f0 + 6 + k_ * 5
        tgt = c_.matrix_world.translation.copy(); src = tgt + Vector((-1.2, -1.6, .9)) * 1.4
        key(m_, 'location', f0, src, 'LINEAR'); key(m_, 'location', fh, tgt, 'LINEAR'); key(m_, 'scale', fh, Vector((.012, .012, .09)), 'CONSTANT'); key(m_, 'scale', fh + 1, Vector((0, 0, 0)), 'CONSTANT')
        m_.rotation_euler = (tgt - src).to_track_quat('Z', 'Y').to_euler()
        c_.hide_render = False; key(c_, 'scale', f0, Vector((0, 0, 0)), 'CONSTANT'); key(c_, 'scale', fh, Vector((1, 1, 1)), 'CONSTANT')
    keyv(CRM_N.inputs['Strength'], f0, 8.0)
    camk(f0, (-2.6, -5.2, 1.6), (0, 0, .1), 30); camk(f1, (-1.9, -5.6, 1.3), (0, 0, .1), 32)
    handheld(f0, f1, .003)
@shot('8b', 8, 2.1, 4.3, 'globe')
def s8b(f0, f1):   # the 21 craters light up one by one
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 10, G_SPIN)
    for k_, c_ in enumerate(CRATERS):
        fp = f0 + 2 + k_ * 2; key(c_, 'scale', f0, Vector((0, 0, 0)), 'CONSTANT'); key(c_, 'scale', fp, Vector((1.6, 1.6, 1)), 'BEZIER'); key(c_, 'scale', fp + 4, Vector((1, 1, 1)))
    keyv(CRM_N.inputs['Strength'], f0, 10.0)
    camk(f0, (.6, -5.6, 1.0), (0, 0, 0), 30); camk(f1, (1.6, -5.0, 1.4), (0, 0, 0), 30)
    handheld(f0, f1, .003)
@shot('8c', 8, 4.3, T(8), 'globe')
def s8c(f0, f1):   # close orbit over a cluster of glowing craters
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 10, G_SPIN); keyv(CRM_N.inputs['Strength'], f0, 10.0)
    camk(f0, (-1.0, -3.6, 1.3), (-.4, -1.6, .5), 40); camk(f1, (-.2, -3.7, 1.2), (.1, -1.7, .4), 42)
    handheld(f0, f1, .003); dof(5.0, None, 2.2)
@shot('9a', 9, -XF, 2.4, 'globe')
def s9a(f0, f1):   # the +-30 deg band glows: every crater sits inside it
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 10, G_SPIN); keyv(CRM_N.inputs['Strength'], f0, 10.0)
    for l_ in LATLINES: l_.hide_render = False
    b = mat_val(GM, 'band'); keyv(b, f0, 0.0); keyv(b, f0 + 14, .05)
    camk(f0, (-4.2, -3.4, .6), (0, 0, 0), 30); camk(f1, (-5.0, -2.0, .8), (0, 0, 0), 30)
    handheld(f0, f1, .003)
@shot('9b', 9, 2.4, T(9), 'globe')
def s9b(f0, f1):   # tilt up toward the north: most of the land lies far from the band
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 10, G_SPIN); keyv(CRM_N.inputs['Strength'], f0, 10.0)
    for l_ in LATLINES: l_.hide_render = False
    mat_val(GM, 'band').default_value = .05
    camk(f0, (-.5, -5.4, 1.0), (0, 0, .4), 30); camk(f1, (-.3, -4.0, 3.6), (0, 0, .6), 30)
    handheld(f0, f1, .003)
@shot('10a', 10, -XF, 2.3, 'globe_space')
def s10a(f0, f1):   # an asteroid passes too close to the ancient Earth and comes apart
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 10, G_SPIN); keyv(CRM_N.inputs['Strength'], f0, 6.0)
    E_ROOT.location = (0, 0, 500)   # hide the modern Earth far away; rubble is re-parented to the globe frame
    fb = f0 + 18; AST.hide_render = False; AST.parent = G_ROOT; AST.scale = (.12, .085, .075)
    key(AST, 'location', f0, orbit_pt(3.0 * 2, -2.1, .2), 'LINEAR'); key(AST, 'location', fb, orbit_pt(1.82 * 2, -1.5, .02), 'LINEAR')
    key(AST, 'scale', fb - 1, Vector((.12, .085, .075))); key(AST, 'scale', fb, Vector((0, 0, 0)), 'CONSTANT')
    rubble(fb, f1, -1.5, .25, .004, .12, r=1.8 * 2, tilt_z=.02, scale=.045, root=G_ROOT)
    for o in FRAG: key(o, 'scale', f0, Vector((0, 0, 0)), 'CONSTANT'); s_ = o['sz'] * .045; key(o, 'scale', fb, Vector((s_, s_, s_)), 'CONSTANT')
    g2w = lambda v: G_ROOT.matrix_world @ Vector(v)
    pa = g2w(orbit_pt(4.6, -1.85, .12)); pb = g2w(orbit_pt(3.64, -1.5, .02)); pc = g2w(orbit_pt(3.6, -1.25, .02))
    camk(f0, pa + Vector((-.6, -2.6, .9)), pa * .85, 28); camk(fb, pb + Vector((-.3, -1.6, .6)), pb, 30); camk(f1, pc + Vector((-.6, -1.9, .7)), pc, 28)
    shake(fb, .015, 6); handheld(f0, f1, .003)
@shot('10b', 10, 2.3, 4.2, 'globe_space')
def s10b(f0, f1):   # the stream wraps into a ring around the ancient Earth
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 10, G_SPIN); keyv(CRM_N.inputs['Strength'], f0, 6.0)
    E_ROOT.location = (0, 0, 500); RA.hide_render = False
    rubble(f0, f1, -.9, 2.4, .2, 1.0, r=1.55 * 2, scale=.02, root=G_ROOT)
    b = mat_val(RMAT_GLOBE, 'build'); keyv(b, f0, .1); keyv(b, f1, 1.15)
    camk(f0, (2.0, -6.4, 2.6), (0, 0, 0), 26); camk(f1, (.6, -7.0, 1.8), (0, 0, 0), 26)
    handheld(f0, f1, .003)
@shot('10c', 10, 4.2, T(10), 'globe')
def s10c(f0, f1):   # the ringed ancient Earth turns: rubble slowly rains down on the equator
    sc.world = W['space']; set_sun(SUN_SPACE, 5.0); spin_earth(f0, f1, 10, G_SPIN); keyv(CRM_N.inputs['Strength'], f0, 6.0); RA.hide_render = False
    for k_, m_ in enumerate(METEORS[:6]):
        m_.hide_render = False; a = -1.9 + k_ * .35; src = orbit_pt(1.3 * 2, a, .0); dst = orbit_pt(2.0, a + .25, .05)
        sc.frame_set(f0); W_ = G_ROOT.matrix_world; s_w = W_ @ src; d_w = W_ @ dst; fh = f0 + 4 + k_ * 6
        key(m_, 'location', f0 + k_ * 6 - 6, s_w, 'LINEAR'); key(m_, 'location', fh, d_w, 'LINEAR'); key(m_, 'scale', fh, Vector((.01, .01, .06)), 'CONSTANT'); key(m_, 'scale', fh + 1, Vector((0, 0, 0)), 'CONSTANT')
        m_.rotation_euler = (d_w - s_w).to_track_quat('Z', 'Y').to_euler()
    camk(f0, (-2.2, -5.6, 1.4), (0, 0, 0), 30); camk(f1, (-3.4, -4.8, 1.0), (0, 0, 0), 30)
    handheld(f0, f1, .003)
@shot('11a', 11, -XF, 2.0, 'globe')
def s11a(f0, f1):   # the ring's shadow on the globe, ice caps creeping toward the equator
    sc.world = W['space']; set_sun(SUN_SPACE, 5.5); spin_earth(f0, f1, 10, G_SPIN); RA.hide_render = False; keyv(CRM_N.inputs['Strength'], f0, 3.0)
    ic = mat_val(GM, 'ice'); keyv(ic, f0, .9); keyv(ic, f1, .6)
    camk(f0, (-4.4, -3.6, 2.4), (0, 0, .3), 32); camk(f1, (-3.8, -4.4, 2.6), (0, 0, .4), 34)
    handheld(f0, f1, .003)
@shot('11b', 11, 2.0, T(11), 'ice')
def s11b(f0, f1):   # an ice-age landscape under the arch, snow blowing
    sc.world = W['ice']; set_sun(sun_dir(4, -20), 2.6, (1, .7, .45)); ring_lat(LAT_TOWN)
    use_set('ice', (C_SNOW,)); snow_follow(f0, f1, (0, -6, 2), 1.5)
    key(SNOWF, 'location', f1, SNOWF.location + Vector((6, 0, 0)), 'LINEAR')
    camk(f0, (6, 0, 3.0), (-60, 4, 14), 18); camk(f1, (2, -2, 3.6), (-60, 4, 18), 18)
    handheld(f0, f1, .004)
@shot('12a', 12, -XF, T(12), 'ice')
def s12a(f0, f1):   # LOOP: 'Back then,' - the ancient arch at dusk, camera rising to the frame-1 composition
    sc.world = W['dusk']; set_sun(sun_dir(1.5, 115), 3.0, (1, .55, .3)); ring_lat(LAT_TOWN)
    camk(f0, (2.4, 1.6, .4), (-30, -6, 12.0), 15); camk(f1, (1.7, 1.1, .45), (-30, -6, 16.0), 15)
    handheld(f0, f1, .005)

# =================================================================== render
META = {0: [{"type": "hook", "text": "EARTH MAY ONCE|HAVE HAD RINGS", "y": 0.075}],
        2: [{"type": "label", "text": "ROCHE LIMIT", "color": [255, 160, 90], "pos": [.5, .3], "from": .4, "to": 2.0},
            {"type": "label", "text": "not to scale", "color": [220, 220, 220], "pos": [.5, .9], "size": .55, "from": .2}],
        4: [{"type": "label", "text": "EQUATOR", "color": [255, 215, 120], "pos": [.5, .3], "from": .3}],
        5: [{"type": "label", "text": "20° NORTH", "color": [255, 215, 120], "pos": [.5, .3], "from": .3}],
        6: [{"type": "label", "text": "WINTER", "color": [170, 210, 255], "pos": [.5, .3], "from": 2.2}],
        8: [{"type": "datestamp", "text": "466 MILLION YEARS AGO"},
            {"type": "badge", "value": "21", "unit": "craters", "pos": [.5, .28], "from": 2.3},
            {"type": "label", "text": "diagram", "color": [220, 220, 220], "pos": [.5, .9], "size": .55, "from": .2}],
        9: [{"type": "label", "text": "30° FROM THE EQUATOR", "color": [255, 190, 90], "pos": [.5, .28], "from": .5, "to": 2.3},
            {"type": "badge", "value": "70%", "unit": "of land farther out", "pos": [.5, .28], "from": 2.5}],
        10: [{"type": "label", "text": "TENS OF MILLIONS OF YEARS", "color": [255, 215, 120], "pos": [.5, .28], "from": 2.6}],
        11: [{"type": "label", "text": "ICE AGE", "color": [170, 210, 255], "pos": [.5, .3], "from": .4}],
        12: [{"type": "cta"}]}
for i in range(len(DURS)):
    os.makedirs(f'{ROOT}/s{i}', exist_ok=True)
    json.dump({"frames": NF(i), "overlays": META.get(i, [])}, open(f'{ROOT}/s{i}/meta.json', 'w'))
PV = [tuple(int(v) for v in p.split(':')) for p in PREVIEW.split(',')] if PREVIEW else []
for (name, line, t0, t1, setname, extra, fn) in SHOTS:
    if (ONLY and line not in ONLY) or (SHOTSEL and name not in SHOTSEL.split(',')): continue
    f0 = max(1, fr(t0)); f1 = min(NF(line), fr(t1) - 1 if t1 < DURS[line] + .35 else NF(line))
    if PREVIEW:
        fps_ = [fp for (l_, fp) in PV if l_ == line and f0 <= fp <= f1]
        if not fps_: continue
    if f1 < f0: continue
    T_ = time.time(); reset_state(); E_ROOT.location = (0, 0, 0); AST.parent = E_ROOT
    for o in FRAG: o.parent = E_ROOT
    use_set(setname, extra); fn(f0, f1); sc.camera = CAM
    if PREVIEW:
        os.makedirs(f'{ROOT}/preview', exist_ok=True)
        for fp in fps_:
            t_ = time.time(); sc.frame_set(fp); sc.render.filepath = f'{ROOT}/preview/s{line}_{fp:04d}.png'
            bpy.ops.render.render(write_still=True); print('preview', name, line, fp, round(time.time() - t_, 1), flush=True)
        continue
    sc.frame_start, sc.frame_end = f0, f1; sc.frame_step = int(os.environ.get('STEP', 2)); sc.render.filepath = f'{ROOT}/s{line}/f_'
    sc.render.use_overwrite = os.environ.get('OVERWRITE', '0') == '1'
    bpy.ops.render.render(animation=True)
    import shutil
    last = None
    for f in range(f0, f1 + 1):   # hold each rendered frame for 2 frames (on twos)
        p = f'{ROOT}/s{line}/f_{f:04d}.png'
        if (f - f0) % sc.frame_step == 0 and os.path.exists(p): last = p
        elif last: shutil.copy(last, p)
    print('rendered', name, f0, f1, round(time.time() - T_, 1), flush=True)
