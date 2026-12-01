"""Pick-a-scenario: a rip current is pulling you out. Swim to shore, swim sideways, float, or wave for help? One Cycles still per plate (rip_anim.py animates in 2D).
python3 rip_plate.py <plate> [res_scale] -> rip/plates/<plate>.png (+ .txt with projected 2D points)
Set: a surf beach in late-afternoon sun. 1 unit = 1 m; cast ~1 unit tall (cartoon). Shore runs along X; sand at -Y, sea at +Y.
Two surf lines (sandbar + shore break) of whitewater with a GAP at x in [-2.2, 2.2]: the rip channel (calm-looking, no breaking waves,
 a darker, foam-streaked tongue of water heading out past the sandbar), as NOAA/NWS describe how to spot one.
Plates: hook (Leo in the water, scared, arms up, the beach far behind), aerial (top-down: beach, surf lines, the gap; Leo in it),
  swim (Leo swimming hard toward shore), tired (Leo close-up, water at his chin), side (Leo swimming parallel to the beach),
  float (Leo floating on his back, calm), wave (Leo waving one arm at the lifeguard tower), tower (lifeguard tower + Nora with a rescue can),
  beach (wide shot from the sand: the surf, the calm-looking gap)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.75
OUT = '/home/claude/b3d/rip/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 40)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 2
PTS = {}

def M(nm, col, rough=.5, metal=0.0, coat=0.0):
    return kit.mat_principled(nm, col, rough=rough, metal=metal, coat=coat)
def area(nm, loc, aim, energy, color=(1, 1, 1), size=2.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; return o
def cam(loc, look, lens, fstop=None, focus=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop:
        c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c
def proj(c, p):
    bpy.context.view_layer.update(); v = world_to_camera_view(sc, c, Vector(p)); return (round(v.x, 4), round(1 - v.y, 4))
def box(nm, loc, scale, mat, bevel=.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = nm; o.scale = scale; o.data.materials.append(mat)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return o
def rod(nm, p0, p1, r, mat, verts=12):
    v = Vector(p1) - Vector(p0); mid = (Vector(p0) + Vector(p1)) / 2
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=v.length, location=mid, vertices=verts); o = bpy.context.object; o.name = nm
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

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
def sand_mat():
    m = bpy.data.materials.new('sand'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .95
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .35; nz.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], nz.inputs[0])
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    wet = N.new('ShaderNodeMapRange'); wet.inputs['From Min'].default_value = -2.0; wet.inputs['From Max'].default_value = -5.5; L.new(sep.outputs['Y'], wet.inputs[0])   # 1 = dry, 0 = wet near water
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.elements[0].color = (.62, .48, .32, 1); cr.elements[1].color = (.9, .76, .56, 1); L.new(nz.outputs['Fac'], ramp.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(wet.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (.26, .19, .12, 1); L.new(ramp.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], bs.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .25; rr.inputs['To Max'].default_value = .95; L.new(wet.outputs[0], rr.inputs[0]); L.new(rr.outputs[0], bs.inputs['Roughness'])
    fine = N.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 60; L.new(tc.outputs['Object'], fine.inputs[0])
    rip = N.new('ShaderNodeTexWave'); rip.inputs['Scale'].default_value = 1.6; rip.inputs['Distortion'].default_value = 6; L.new(tc.outputs['Object'], rip.inputs[0])
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'; L.new(fine.outputs['Fac'], add.inputs[0]); L.new(rip.outputs['Fac'], add.inputs[1])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; L.new(add.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def foam_mat(nm='foam', density=1.0, scale=1.4, stretch=(1, 4, 1)):
    """whitewater: bright, rough, broken into streaks and lace by stretched noise (alpha), so it reads as churning foam, not a white stripe.
    density ~ coverage (0-1+); stretch = noise mapping scale (x along shore, y across)"""
    m = bpy.data.materials.new(nm)
    if hasattr(m, 'blend_method'): m.blend_method = 'HASHED'
    nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.82, .87, .9, 1); bs.inputs['Roughness'].default_value = .75; bs.inputs['Subsurface Weight'].default_value = .2
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L.new(tc.outputs['Object'], mp.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 12; nz.inputs['Roughness'].default_value = .62; L.new(mp.outputs[0], nz.inputs[0])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE' if hasattr(vo, 'feature') else vo.feature; vo.inputs['Scale'].default_value = scale * 9; L.new(mp.outputs[0], vo.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], sep.inputs[0])
    e = N.new('ShaderNodeMath'); e.operation = 'PINGPONG'; e.inputs[1].default_value = .5; L.new(sep.outputs['Y'], e.inputs[0])      # 0 at band edges, .5 middle
    em = N.new('ShaderNodeMapRange'); em.inputs['From Max'].default_value = .5; em.inputs['To Min'].default_value = -.45; em.inputs['To Max'].default_value = .0; L.new(e.outputs[0], em.inputs[0])
    lace = N.new('ShaderNodeMapRange'); lace.inputs['From Min'].default_value = 0; lace.inputs['From Max'].default_value = .08; lace.inputs['To Min'].default_value = .25; lace.inputs['To Max'].default_value = 0; L.new(vo.outputs['Distance'], lace.inputs[0])
    sm = N.new('ShaderNodeMath'); sm.operation = 'ADD'; L.new(nz.outputs['Fac'], sm.inputs[0]); L.new(em.outputs[0], sm.inputs[1])
    sm2 = N.new('ShaderNodeMath'); sm2.operation = 'ADD'; L.new(sm.outputs[0], sm2.inputs[0]); L.new(lace.outputs[0], sm2.inputs[1])
    a = N.new('ShaderNodeMapRange'); a.inputs['From Min'].default_value = .62 - .14 * density; a.inputs['From Max'].default_value = .72 - .14 * density; L.new(sm2.outputs[0], a.inputs[0])
    L.new(a.outputs[0], bs.inputs['Alpha'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

def foam_band(nm, x0, x1, y, width, z=.05, mat=None, curl=0.0, seed=0):
    """a band of whitewater along the shore (x0..x1 at distance y), lumpy, slightly raised"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=max(8, int((x1 - x0) * 3)), y_subdivisions=8, size=1, location=((x0 + x1) / 2, y, z))
    o = bpy.context.object; o.name = nm; o.scale = (x1 - x0, width, 1)
    bpy.ops.object.transform_apply(scale=True)
    tx = bpy.data.textures.new(nm + 't', 'CLOUDS'); tx.noise_scale = .6
    d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = .12 + curl; d.mid_level = .3
    o.data.materials.append(mat or foam_mat(nm + 'm')); bpy.ops.object.shade_smooth(); return o

def lifeguard_tower(loc, yaw=0.0):
    """a typical US surf-beach lifeguard tower: a hut on 4 legs, ramp, railing, a red rescue flag"""
    x, y, z = loc; wood = M('twood', (.75, .7, .62), .7); hut = M('thut', (.58, .76, .86), .5); trim = M('ttrim', (.95, .93, .88), .5); red = M('tred', (.8, .08, .05), .5)
    root = kit.link(bpy.data.objects.new('tower', None)); root.location = loc; root.rotation_euler.z = math.radians(yaw)
    for sx in (-1, 1):
        for sy in (-1, 1): rod('leg', (sx * .9, sy * .9, 0), (sx * .8, sy * .8, 1.9), .07, wood).parent = root
    box('deck', (0, 0, 1.95), (1.25, 1.25, .06), wood).parent = root
    box('hut', (0, -.15, 2.55), (.9, .8, .6), hut, .03).parent = root
    box('roof', (0, -.15, 3.2), (1.15, 1.05, .07), trim, .03).parent = root
    box('win', (0, .66, 2.65), (.7, .02, .28), M('glass', (.05, .08, .1), .1)).parent = root
    for k in range(3): rod('rail', (-1.2 + k * 1.2, 1.2, 1.95), (-1.2 + k * 1.2, 1.2, 2.5), .025, trim).parent = root
    rod('railt', (-1.2, 1.2, 2.5), (1.2, 1.2, 2.5), .03, trim).parent = root
    ramp = box('ramp', (0, -2.4, .95), (.45, 1.5, .04), wood); ramp.rotation_euler.x = math.radians(-38); ramp.parent = root
    rod('pole', (1.1, .9, 3.2), (1.1, .9, 4.6), .025, trim).parent = root
    box('flag', (1.45, .9, 4.35), (.33, .015, .22), red).parent = root
    box('cross', (0, .69, 3.0), (.08, .01, .02), red).parent = root; box('cross2', (0, .69, 3.0), (.02, .01, .08), red).parent = root
    return root

def rescue_can(piv):
    """the red rescue can (torpedo buoy) lifeguards carry"""
    m = M('can', (.85, .06, .04), .35, coat=.5)
    bpy.ops.mesh.primitive_cylinder_add(radius=.035, depth=.26, location=(0, -.02, -.28), vertices=24); c = bpy.context.object; c.parent = piv; c.data.materials.append(m); bpy.ops.object.shade_smooth()
    for dz in (-.13, .13):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(0, -.02, -.28 + dz)); e = bpy.context.object; e.parent = piv; e.data.materials.append(m); bpy.ops.object.shade_smooth()
    return c

# ------------------------------------------------------------------ the beach set
GAP = 2.4         # half-width of the rip channel (m) between the sandbar breakers
def beach(sun_el=9.0, sun_rot=200.0, surf=True, water_detail=1.0, ripfoam=True, wave=1.0, props=True):
    kit.sky(sun_el, sun_rot, strength=.22, dust=2.2, sun_lamp_energy=3.2)
    SZ, REP, SCL = 10.0, 8, 2.0
    oc = kit.ocean(size=SZ, wave_scale=.28 * wave, wind=6, choppy=1.0, foam=False, resolution=int(11 + 3 * water_detail)); oc.scale = (SCL, SCL, 1)
    md = oc.modifiers['Ocean']; md.repeat_x = md.repeat_y = REP; span = SZ * REP * SCL
    oc.location = (-span / 2 + SZ * SCL / 2, -3 + SZ * SCL / 2, 0)
    sea = oc.data.materials[0]; N, L = sea.node_tree.nodes, sea.node_tree.links; bs = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 10
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 2.2, 1); L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], nz.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .05; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    bs.inputs['Base Color'].default_value = (.0, .07, .085, 1); bs.inputs['Roughness'].default_value = .08
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 2000 + 4, -.12)); far = bpy.context.object; far.data.materials.append(sea)
    # sand: a gentle slope rising out of the water toward -Y (dry sand far up the beach)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=120, size=1, location=(0, -98, 0)); sd = bpy.context.object; sd.name = 'sand'
    sd.scale = (400, 204, 1); bpy.ops.object.transform_apply(scale=True)
    for v in sd.data.vertices:
        y = v.co.y - 18 if False else v.co.y + (-18)
        yy = v.co.y + sd.location.y
        v.co.z = -.07 * (yy + 1.0) + .05 * min(max(0, -yy - 12), 14) ** 1.3 + .6 * min(max(0, -yy - 26), 6)
    tx = bpy.data.textures.new('dune', 'CLOUDS'); tx.noise_scale = 6; d = sd.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = .25
    sd.data.materials.append(sand_mat()); bpy.ops.object.shade_smooth()
    if surf:
        fm = foam_mat('foamA', 1.5, .9, (1, 3, 1))
        # outer breakers over the sandbar (~18 m out) with a gap = the rip channel
        foam_band('barL', -70, -GAP, 18.0, 3.6, .07, fm, .2); foam_band('barR', GAP, 70, 18.0, 3.6, .07, fm, .2)
        foam_band('barL2', -70, -GAP - .6, 15.4, 2.6, .05, foam_mat('foamB', .6, 1.2, (1, 3, 1))); foam_band('barR2', GAP + .6, 70, 15.4, 2.6, .05, foam_mat('foamB2', .6, 1.2, (1, 3, 1)))
        # shore break (continuous) and the swash
        foam_band('shore', -70, 70, 3.2, 2.4, .04, foam_mat('foamC', .9, 1.0, (1, 3, 1))); foam_band('swash', -70, 70, .8, 1.2, .03, foam_mat('foamD', .4, 1.6, (1, 2, 1)))
        if ripfoam:   # the rip's "tongue": a fan of patchy foam and churned, sandy, darker water streaming seaward through the gap
            for nm_, mat_, z_ in (('silt', None, .015), ('ripfoam', foam_mat('ripfoamm', .15, .7, (3, .5, 1)), .04)):
                bpy.ops.mesh.primitive_grid_add(x_subdivisions=30, y_subdivisions=60, size=1, location=(0, 14.5, z_)); sl = bpy.context.object; sl.name = nm_; sl.scale = (2 * GAP + .4, 23, 1)
                bpy.ops.object.transform_apply(scale=True)
                for v in sl.data.vertices: v.co.x *= .55 + .7 * (v.co.y + 11.5) / 23 + .12 * math.sin(v.co.y * .5)
                if mat_ is None:
                    m = bpy.data.materials.new('silt'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); tr = N.new('ShaderNodeBsdfTransparent'); df = N.new('ShaderNodeBsdfPrincipled')
                    df.inputs['Base Color'].default_value = (.09, .085, .055, 1); df.inputs['Roughness'].default_value = .1
                    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], sp.inputs[0])
                    e = N.new('ShaderNodeMath'); e.operation = 'PINGPONG'; e.inputs[1].default_value = .5; L.new(sp.outputs['X'], e.inputs[0])
                    fac = N.new('ShaderNodeMapRange'); fac.inputs['From Min'].default_value = 0; fac.inputs['From Max'].default_value = .5; fac.inputs['To Min'].default_value = .97; fac.inputs['To Max'].default_value = .62
                    L.new(e.outputs[0], fac.inputs[0])
                    mx = N.new('ShaderNodeMixShader'); L.new(fac.outputs[0], mx.inputs[0]); L.new(df.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
                    mat_ = m
                sl.data.materials.append(mat_)
        dune = M('dunegrass', (.36, .33, .2), .9)
        r0 = random.Random(9)
        for k in range(70):
            x = r0.uniform(-120, 120); y = r0.uniform(-30, -26)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x, y, 4.5 + .6 * (-26 - y))); g_ = bpy.context.object; g_.scale = (r0.uniform(1.5, 3), 1.2, r0.uniform(.4, .8)); g_.data.materials.append(dune)
        for k in range(16):
            x = -110 + k * 14 + r0.uniform(-3, 3); hh = r0.uniform(3, 7)
            box('house', (x * 1.6, -80, 7 + hh / 2), (r0.uniform(3, 5), 4, hh / 2), M(f'hs{k}', r0.choice([(.85, .8, .7), (.7, .78, .82), (.9, .75, .6), (.95, .93, .88)]), .7))
            box('roof', (x * 1.6, -80, 7 + hh + .3), (r0.uniform(3.4, 5.4), 4.4, .3), M('rf', (.35, .25, .22), .7))
        if props:   # beach umbrellas and towels (so it reads as a public beach)
            r = random.Random(4)
            for k in range(14):
                x = r.uniform(-34, 34); y = r.uniform(-16, -6)
                if abs(x) < 3 and y > -9: continue
                z = -.07 * (y + 1.0) + .05 * min(max(0, -y - 12), 14) ** 1.3
                col = r.choice([(.85, .12, .08), (.95, .7, .1), (.1, .35, .8), (.1, .6, .5), (.95, .95, .9)])
                rod('up', (x, y, z), (x + .2, y, z + 2.0), .025, M('upm', (.9, .9, .9), .4))
                bpy.ops.mesh.primitive_cone_add(radius1=1.1, depth=.45, location=(x + .2, y, z + 2.0), vertices=16); u = bpy.context.object; u.data.materials.append(M(f'um{k}', col, .6)); u.rotation_euler = (r.uniform(-.15, .15), r.uniform(-.15, .15), 0)
                box('towel', (x + r.uniform(-1, 1), y + 1.2, z + .02), (.45, .9, .01), M(f'tw{k}', r.choice([(.9, .3, .4), (.2, .6, .9), (.95, .85, .3)]), .9))
    return oc

def in_water(who, loc, expr, rot=(0, 0, 0), arms=None, depth=.5):
    """a cast member treading water: shoulders at the waterline"""
    lx, ly, _ = loc
    return cast({who: dict(loc=(lx, ly, -depth), expr=expr, rot=rot, arms=arms or {'arm_l': (-30, 0, -50), 'arm_r': (-30, 0, 50)},
                          legs={'leg_l': (20, 0, 0), 'leg_r': (-20, 0, 0)})})[who]

def splash_ring(loc, r=.35, nm='ring'):
    """a little foam ring where the body meets the water"""
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.05, location=loc); t = bpy.context.object; t.name = nm; t.scale = (1, 1, .35)
    t.data.materials.append(foam_mat(nm + 'm', .9, 4.0, (1, 1, 1))); return t

def plate():
    if name == 'hook':   # Leo in the rip channel, dragged seaward; camera further out to sea looking back at the beach
        beach(4, 215, wave=1.8)
        r, p = in_water('leo', (0, 24, 0), 'scared', rot=(10, 0, 180), arms={'arm_l': (-150, 0, -35), 'arm_r': (-160, 0, 40)})
        area('key', (-1.5, 26.5, 1.8), (0, 24, .3), 70, (1, .74, .5), 1.5); area('fill', (1.4, 26, .6), (0, 24, .3), 14, (.45, .62, 1), 1.5)
        area('rim', (0, 21.5, 1.4), (0, 24, .3), 60, (1, .7, .45), 1.5)
        c = cam((.45, 26.5, .38), (0, 23, .46), 42, 5.6, 2.5); PTS['face'] = proj(c, (0, 24, .3))
    elif name == 'aerial':
        beach(20, 200, water_detail=1.4, wave=1.3)
        r, p = in_water('leo', (0, 21, 0), 'scared', rot=(0, 0, 180), arms={'arm_l': (-150, 0, -35), 'arm_r': (-160, 0, 40)}); r.scale = (1.4, 1.4, 1.4)
        lifeguard_tower((9, -9, .6), 0)
        c = cam((0, 4, 48), (0, 12, 0), 24); PTS['leo'] = proj(c, (0, 21, .2)); PTS['gap'] = proj(c, (0, 18, 0)); PTS['shore'] = proj(c, (0, 2, 0))
        for k, (x, y) in enumerate(((-12, 18), (12, 18), (-8, 8), (8, 8), (0, 30), (-4, 26), (4, 26))): PTS[f'p{k}'] = proj(c, (x, y, 0))
    elif name == 'swim':   # Leo swimming hard toward the shore (from behind and to the side); the beach is ahead and not getting closer
        beach(7, 200)
        r, p = cast({'leo': dict(loc=(0, 22, -.18), expr='angry', rot=(75, 0, 0), arms={'arm_l': (-175, 0, -10), 'arm_r': (-20, 0, 15)}, legs={'leg_l': (25, 0, 0), 'leg_r': (-15, 0, 0)})})['leo']
        splash_ring((0, 22.2, .02), .45)
        area('key', (-2, 24.5, 2), (0, 22, .2), 70, (1, .74, .5), 2); area('fill', (2, 24, .8), (0, 22, .2), 12, (.45, .62, 1), 2)
        cam((.8, 23.9, .65), (-.05, 18, .2), 28, 5.6, 2.1)
    elif name == 'tired':   # close-up: exhausted, water at his chin
        beach(7, 200, ripfoam=True)
        r, p = in_water('leo', (0, 22, 0), 'worried', rot=(0, 0, 180), arms={'arm_l': (-60, 0, -60), 'arm_r': (-60, 0, 60)}, depth=.62)
        area('key', (-1.2, 23.6, 1.0), (0, 22, .22), 40, (1, .74, .5), 1.2); area('fill', (1.2, 23.4, .4), (0, 22, .2), 10, (.45, .62, 1), 1.2)
        area('rim', (0, 20.5, 1.0), (0, 22, .3), 40, (1, .7, .45), 1.2)
        c = cam((.1, 23.15, .22), (0, 22, .2), 45, 2.0); PTS['face'] = proj(c, (0, 22, .2))
    elif name == 'side':    # swimming parallel to the beach, seen from seaward: the beach behind him, he crosses the frame
        beach(7, 200)
        r, p = cast({'leo': dict(loc=(0, 20, -.18), expr='angry', rot=(75, 0, 90), arms={'arm_l': (-175, 0, -10), 'arm_r': (-20, 0, 15)}, legs={'leg_l': (25, 0, 0), 'leg_r': (-15, 0, 0)})})['leo']
        splash_ring((0, 20, .02), .45)
        area('key', (-1, 23, 2), (0, 20, .2), 60, (1, .74, .5), 2); area('fill', (2, 22, .8), (0, 20, .2), 12, (.45, .62, 1), 2)
        c = cam((.6, 24.5, 1.6), (0, 16, -.4), 30, 5.6, 4.5); PTS['leo'] = proj(c, (0, 20, .1))
    elif name == 'float':   # on his back, arms and legs spread, calm; from above
        beach(12, 200, ripfoam=False)
        r, p = cast({'leo': dict(loc=(0, 22, -.03), expr='neutral', rot=(-88, 0, 0), arms={'arm_l': (0, -100, 0), 'arm_r': (0, 100, 0)}, legs={'leg_l': (0, -25, 0), 'leg_r': (0, 25, 0)})})['leo']
        area('key', (-1.5, 21, 3), (0, 22.3, 0), 70, (1, .76, .52), 2); area('fill', (1.5, 23.5, 2), (0, 22.3, 0), 14, (.45, .62, 1), 2)
        c = cam((.15, 20.9, 2.2), (0, 22.35, 0), 32, 4.0); PTS['face'] = proj(c, (0, 22.8, .05))
    elif name == 'wave':    # upright, facing the shore, one arm waving high; the tower on the beach behind
        beach(7, 200)
        lifeguard_tower((3.5, -7, .55), 0)
        r, p = in_water('leo', (0, 20, 0), 'surprised', rot=(0, 0, 180), arms={'arm_l': (-60, 0, -60), 'arm_r': (-170, 0, 25)}, depth=.45)
        splash_ring((0, 20, .02), .3)
        area('key', (-1.5, 22.5, 2), (0, 20, .4), 60, (1, .74, .5), 1.5); area('fill', (1.5, 22, .8), (0, 20, .4), 12, (.45, .62, 1), 1.5)
        c = cam((.9, 22.6, .9), (.4, 10, .9), 26, 5.6, 2.6); PTS['face'] = proj(c, (0, 20, .35)); PTS['tower'] = proj(c, (3.5, -7, 3))
    elif name == 'tower':   # lifeguard (Nora) on the tower deck with a red rescue can, looking out to sea
        beach(7, 200)
        lifeguard_tower((0, 0, .1), 0)
        cs = cast({'nora': dict(loc=(.35, .95, 1.98), expr='surprised', rot=(0, 0, 180), arms={'arm_r': (-20, 0, 15), 'arm_l': (-100, 0, -10)})})
        rescue_can(cs['nora'][1]['arm_r'])
        area('key', (-3, 4, 4), (0, -.5, 2.6), 160, (1, .74, .5), 3); area('fill', (3, 3, 2), (0, -.5, 2.6), 30, (.45, .62, 1), 3)
        c = cam((2.0, 6.5, 2.0), (.2, .5, 2.6), 30, 5.6); PTS['nora'] = proj(c, (.35, .95, 2.8))
    elif name == 'beach':   # from the dry sand: the surf, and the calm-looking gap where the rip is
        beach(5, 200, water_detail=1.2)
        cs = cast({'kai': dict(loc=(-1.2, -6, .48), expr='neutral', rot=(0, 0, 200)), 'mia': dict(loc=(-.4, -6.4, .5), expr='neutral', rot=(0, 0, 170))})
        lifeguard_tower((9, -4, .3), -20)
        c = cam((-1.0, -11.5, 2.4), (0, 14, -.2), 26, 8.0, 7); PTS['gap'] = proj(c, (0, 18, 0)); PTS['tower'] = proj(c, (9, -4, 3))

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
if PTS: open(f'{OUT}/{name}.txt', 'w').write(''.join(f'{k} {x} {y}\n' for k, (x, y) in PTS.items()))
print('WROTE', sc.render.filepath)
