"""WYR: would you rather be charged by a moose or a grizzly? One Cycles still per plate (moose_anim.py animates in 2D).
python3 moose_plate.py <plate> [res_scale] -> moose/plates/<plate>.png (+ .txt with projected 2D points)
Reuses the dusk forest, cast helpers and bear_at() from bear_plate.py (exec'd unchanged); grizzly-only plates are rendered by bear_plate.py itself.
New here: moose(), a procedural bull moose (Alces alces) at real proportions x BS (= 0.57, so a cast member ~1 unit = one 1.75 m person):
  ~1.9 m at the shoulder hump (taller than a person), long pale lower legs, dark brown coat, long drooping head with the broad overhanging
  muzzle, a dewlap ('bell') under the throat, big mobile ears, and palmate antlers (~1.5 m spread) with tines along the palm edge.
Plates: hook (moose charging the low camera, head down, ears back), m_side (side profile, Leo beside it for scale), weigh (a moose beside three
  grizzlies, side view), ears_cu (head close-up: ears pinned back, neck hair up), kick (moose rearing, striking with its front hooves),
  m_run (Leo running away, moose charging behind), m_tree (Leo circling a big tree trunk, moose on the other side), m_walk (moose turning away)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'bear_plate.py')).read()
exec(_src[:_src.index('def plate():')])        # bpy, kit, forest(), cast(), area(), cam(), haze(), bear_at(), proj(), BS, PTS ...
OUT = '/home/claude/b3d/moose/plates'; os.makedirs(OUT, exist_ok=True)

def fur_mat(nm, col, bump=.35, scale=60):
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = .75; bs.inputs['Sheen Weight'].default_value = .25
    bs.inputs['Sheen Tint'].default_value = (.9, .75, .6, 1)
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    L.new(tc.outputs['Object'], nz.inputs[0]); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal']); L.new(bs.outputs[0], o.inputs[0]); return m

def leg_mat(nm):
    """dark coat on the upper leg fading to the pale grey-white lower legs (true moose 'stockings'), by object-local Z"""
    m = bpy.data.materials.new(nm); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .75; bs.inputs['Sheen Weight'].default_value = .5
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .15; mr.inputs['From Max'].default_value = -.15; L.new(sp.outputs['Z'], mr.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac']); mx.inputs[1].default_value = (.03, .02, .013, 1); mx.inputs[2].default_value = (.15, .13, .11, 1)
    L.new(mx.outputs[0], bs.inputs['Base Color']); L.new(bs.outputs[0], o.inputs[0]); return m

def antler_mat():
    m = bpy.data.materials.new('antler'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.12, .085, .05, 1); bs.inputs['Roughness'].default_value = .62; bs.inputs['Coat Weight'].default_value = .15
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 30; nz.inputs['Detail'].default_value = 10
    L.new(tc.outputs['Object'], nz.inputs[0]); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .7
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal']); L.new(bs.outputs[0], o.inputs[0]); return m

def moose(pose='stand', name='moose', head_pitch=0.0, head_yaw=0.0, ears_back=False, hackles=False, stride=0.0, fur=True, fur_mul=1.0):
    """bull moose at real size (1 unit = 1 m), facing +X, hooves on z=0. Returns (root, info: head, nose, eye world points)"""
    R = math.radians; root = kit.link(bpy.data.objects.new(name, None)); EARO = []; mn = None
    coat = fur_mat(f'{name}_coat', (.03, .019, .012)); face = fur_mat(f'{name}_face', (.028, .018, .011), .3, 80)
    legm = leg_mat(f'{name}_leg'); dark = M(f'{name}_dark', (.008, .006, .005), .35, coat=.3); hoofm = M(f'{name}_hoof', (.04, .035, .03), .45)
    eyem = M(f'{name}_eye', (.01, .008, .006), .08, coat=1)
    # body: rump (x<0) lower than the shoulder hump (x~0.6), deep barrel, belly ~1.0 m off the ground
    B = [(-1.06, .05, .05, .05, 1.47), (-1.0, .25, .3, .24, 1.42), (-.82, .32, .38, .32, 1.39), (-.42, .32, .42, .36, 1.37), (0.0, .36, .44, .38, 1.39),
         (.35, .45, .44, .36, 1.41), (.6, .49, .42, .3, 1.43), (.8, .4, .38, .24, 1.46), (.92, .28, .3, .19, 1.5)]
    body = kit._loft(f'{name}_body', list(range(len(B))), [b[0] for b in B], [b[1] for b in B], [b[2] for b in B], [b[3] for b in B], [b[4] for b in B], 0, 2 * math.pi, 40)
    body.data.materials.append(coat); body.parent = root
    # neck: short and thick, rising forward from the hump to the head
    Nk = [(.72, .3, .3, .2, 1.55), (.9, .27, .27, .18, 1.6), (1.05, .22, .22, .15, 1.66), (1.16, .17, .17, .13, 1.7)]
    neck = kit._loft(f'{name}_neck', list(range(len(Nk))), [n[0] for n in Nk], [n[1] for n in Nk], [n[2] for n in Nk], [n[3] for n in Nk], [n[4] for n in Nk], 0, 2 * math.pi, 32)
    neck.data.materials.append(coat); neck.parent = root
    # head (pivot at the poll), long and drooping: ~0.65 m to the bulbous, overhanging muzzle
    head = kit.link(bpy.data.objects.new(f'{name}_head', None), root); head.location = (1.14, 0, 1.74)
    Hd = [(0, .13, .13, .12, 0), (.1, .14, .13, .125, 0), (.24, .11, .11, .095, -.015), (.38, .095, .1, .085, -.025), (.5, .11, .115, .1, -.03),
          (.6, .1, .11, .095, -.035), (.66, .055, .06, .06, -.04), (.68, .012, .012, .015, -.04)]
    hd = kit._loft(f'{name}_hd', list(range(len(Hd))), [h[0] for h in Hd], [h[1] for h in Hd], [h[2] for h in Hd], [h[3] for h in Hd], [h[4] for h in Hd], 0, 2 * math.pi, 32)
    hd.data.materials.append(face); hd.parent = head
    for o in (body, neck, hd): kit.smooth(o, 1)
    # overhanging upper lip (the moose's prehensile 'nose')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1); lip = bpy.context.object; lip.parent = head
    lip.location = (.6, 0, -.07); lip.scale = (.1, .1, .085); lip.data.materials.append(face); kit.smooth(lip, 1)
    for sd in (-1, 1):   # nostrils, eyes, ears, antlers
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=1); nn = bpy.context.object; nn.parent = head
        nn.location = (.67, sd * .045, -.04); nn.scale = (.012, .016, .03); nn.rotation_euler = (sd * R(25), 0, 0); nn.data.materials.append(dark)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.024); e = bpy.context.object; e.parent = head
        e.location = (.2, sd * .1, .07); e.data.materials.append(eyem)
        ep = kit.link(bpy.data.objects.new(f'{name}_earp{sd}', None), head); ep.location = (.04, sd * .1, .12); EARO.append(ea_holder := ep)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1); ea = bpy.context.object; ea.parent = ep
        ea.location = (0, sd * .07, .08); ea.scale = (.045, .06, .15); ea.data.materials.append(face); kit.smooth(ea, 1)
        ep.rotation_euler = (sd * R(-70 if not ears_back else -95), R(75 if ears_back else 10), 0)   # back = pinned flat toward the neck
        if 'nose' not in locals(): pass
        # antler (head-local): a beam out of the skull, then a broad palm rising up and out at ~35 deg, tines along its outer rim
        am = antler_mat() if sd == -1 else bpy.data.materials['antler']
        th = R(38); ca, sa = math.cos(th), math.sin(th); base = Vector((-.03, sd * .1, .17))
        def P2H(x, yl, z):   # palm-local (x fore-aft, yl outward, z palm normal) -> head-local
            return base + Vector((x, sd * (yl * ca - z * sa), yl * sa + z * ca))
        rod(f'{name}_beam{sd}', (.0, sd * .06, .12), tuple(P2H(0, .05, 0)), .04, am, verts=12, r2=.034).parent = head
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1); pm = bpy.context.object
        pm.scale = (.2, .3, .028); bpy.ops.object.transform_apply(scale=True)
        for v in pm.data.vertices: v.co.z += .55 * (v.co.y / .3) ** 2 * .12 - .06 * (v.co.x / .2) ** 2   # cupped like a hand
        pm.location = tuple(P2H(0, .32, 0)); pm.rotation_euler = (sd * th, 0, 0); pm.parent = head; pm.data.materials.append(am); kit.smooth(pm, 1)
        for t in range(8):
            a = R(25 + t * 18.5)
            rp = Vector((.2 * math.cos(a), .32 + .3 * math.sin(a), .55 * math.sin(a) ** 2 * .12)); dl = Vector((.55 * math.cos(a), math.sin(a), 1.1)).normalized()
            ln = .1 + .05 * math.sin(a * 3)
            rod(f'{name}_tine{sd}{t}', tuple(P2H(*rp)), tuple(P2H(*(rp + dl * ln))), .02, am, verts=8, r2=.004).parent = head
    # dewlap ('bell') hanging under the throat
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1); bell = bpy.context.object; bell.parent = root
    bell.location = (1.04, 0, 1.36); bell.scale = (.06, .03, .17); bell.rotation_euler = (0, R(-12), 0); bell.data.materials.append(face); kit.smooth(bell, 1)
    # legs: long, dark above, pale below, cloven hooves
    legs = {}; kneem = M(f'{name}_knee', (.05, .04, .03), .7)
    for key_, lx, ly, front in (('fl', .6, .19, True), ('fr', .6, -.19, True), ('bl', -.74, .2, False), ('br', -.74, -.2, False)):
        pz = 1.2 if front else 1.25
        piv = kit.link(bpy.data.objects.new(f'{name}_{key_}', None), root); piv.location = (lx, ly, pz)
        L1, L2 = (.62, .56) if front else (.6, .63); r0 = .14 if front else .18
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r0 * .55, radius2=r0, depth=L1); u = bpy.context.object; u.parent = piv; u.location = (0, 0, -L1 / 2)
        u.data.materials.append(coat if front else coat); kit.smooth(u, 1)
        knee = kit.link(bpy.data.objects.new(f'{name}_{key_}_k', None), piv); knee.location = (0, 0, -L1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r0 * .44); kj = bpy.context.object; kj.parent = knee; kj.data.materials.append(kneem); kit.smooth(kj, 1)
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.045, radius2=r0 * .45, depth=L2); lw = bpy.context.object; lw.parent = knee; lw.location = (0, 0, -L2 / 2)
        lw.data.materials.append(legm); kit.smooth(lw, 1)
        for sd in (-1, 1):
            bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=.04, radius2=.025, depth=.09); hf = bpy.context.object; hf.parent = knee
            hf.location = (.025, sd * .024, -L2 - .01); hf.scale = (1.3, .6, 1); hf.data.materials.append(hoofm)
        legs[key_] = (piv, knee)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=1); tl = bpy.context.object; tl.parent = root
    tl.location = (-1.04, 0, 1.5); tl.scale = (.05, .04, .08); tl.data.materials.append(coat)
    def leg(k, a, b): legs[k][0].rotation_euler = (0, R(a), 0); legs[k][1].rotation_euler = (0, R(b), 0)
    hp = head_pitch
    if pose == 'stand':
        s = stride; leg('fl', -10 * s, 6 * s); leg('fr', 10 * s, -4 * s); leg('bl', 12 * s, -6 * s); leg('br', -12 * s, 8 * s); hp += 38
    elif pose == 'charge':   # running at you: front legs reaching, hinds driving, head low with the antlers forward
        leg('fl', -42, 30); leg('fr', -6, 36); leg('bl', 26, -24); leg('br', 44, -36); root.rotation_euler = (0, R(5), 0); hp += 62
    elif pose == 'rear':     # up on the hind legs, striking forward with the front hooves
        root.rotation_euler = (0, R(-30), 0); leg('fl', -85, 75); leg('fr', -60, 80); leg('bl', 22, 8); leg('br', 36, 0); hp += 20
    head.rotation_euler = (0, R(hp), R(head_yaw))
    if fur:   # short coarse hair for a soft silhouette, a long mane along the hump and neck (raised when angry)
        hm = kit.mat_bear_hair(f'{name}_hair', .95, .8, .6, .4, .2); n = fur_mul
        kit._bear_fur(body, hm, int(3200 * n), .035, (-.9, 0, -.2), 1, clump=.3)
        kit._bear_fur(neck, hm, int(900 * n), .04, (-.5, 0, -.4), 2, clump=.3)
        kit._bear_fur(hd, hm, int(700 * n), .015, (-1, 0, .2), 4, clump=.1)
        bpy.ops.mesh.primitive_cube_add(); mn = bpy.context.object; mn.parent = root
        mn.location = (.6, 0, 1.86); mn.scale = (.45, .05, .03); mn.rotation_euler = (0, R(-6), 0); mn.data.materials.append(coat)
        kit._bear_fur(mn, hm, int(900 * n), .07 if hackles else .05, (-.6, 0, .9) if hackles else (-.8, 0, .3), 3, clump=.5)
    bpy.context.view_layer.update()
    ears_w = [o.matrix_world @ Vector((0, 0, .12)) for o in EARO]; mane_w = mn.matrix_world.translation.copy() if mn else None
    return root, {'earo': EARO, 'mno': mn, 'head': head, 'nose': head.matrix_world @ Vector((.7, 0, -.05)), 'eye': head.matrix_world @ Vector((.2, .1, .07)), 'legs': legs}

def moose_at(pose, loc, yaw_deg, **kw):
    r, info = moose(pose, **kw); r.scale = (BS, BS, BS); r.location = (loc[0], loc[1], loc[2] + (.42 * BS if pose == 'rear' else 0))
    r.rotation_euler = (r.rotation_euler.x, r.rotation_euler.y, math.radians(yaw_deg)); bpy.context.view_layer.update()
    info['nose'] = info['head'].matrix_world @ Vector((.7, 0, -.05)); info['eye'] = info['head'].matrix_world @ Vector((.2, .1, .07))
    info['ears'] = [o.matrix_world @ Vector((0, 0, .12)) for o in info['earo']]; info['mane'] = info['mno'].matrix_world.translation.copy() if info['mno'] else None
    return r, info

def lights_dusk(target, key=60, rim=120):
    tx, ty, tz = target
    area('key', (tx + 1.2, ty - 1.6, tz + 1.2), target, key, (1, .7, .45), 2); area('rim', (tx - 1.0, ty + 2.6, tz + 1.2), target, rim, (1, .6, .32), 2)
    area('fill', (tx - 1.6, ty - 1.2, tz + .6), target, 8, (.4, .55, 1), 2)

def plate():
    if name == 'hook':   # frame 1: the moose charging straight at a low camera, head down, antlers wide, ears back
        forest('dusk', open_front=6)
        r, i = moose_at('charge', (0, 1.6, 0), -90, ears_back=True, hackles=True, head_pitch=-34)
        haze(.03, (0, 10, 3), (20, 20, 4), (1, .72, .5))
        area('rim', (-1.3, 3.4, 1.8), (0, 1.6, .8), 170, (1, .62, .32), 1.4); area('rim2', (1.4, 3.4, 1.6), (0, 1.6, .8), 130, (1, .55, .3), 1.4)
        area('key', (.7, -.3, 1.1), (0, 1.2, .8), 55, (1, .8, .58), 1.0); area('fill', (-.9, -.2, .7), (0, 1.2, .8), 14, (.45, .6, 1), 1.2)
        hc = i['head'].matrix_world.translation; nz_ = i['nose']; fc = (hc + nz_) / 2; cl = Vector((fc.x + .1, fc.y - .72, fc.z - .06))
        c = cam(tuple(cl), (fc.x, fc.y, fc.z + .1), 26, 2.8, (cl - fc).length); PTS['nose'] = proj(c, i['nose']); PTS['eye'] = proj(c, i['eye'])
    elif name == 'm_side':   # side profile with Leo for scale: the shoulder hump is above his head
        forest('dusk', open_front=4)
        r, i = moose_at('stand', (.45, 1.2, 0), 180, stride=.4, head_pitch=-8)
        cast({'leo': dict(loc=(-.75, 1.05, 0), expr='scared', rot=(0, 0, 20), arms={'arm_l': (-20, 0, -15), 'arm_r': (20, 0, 15)})})
        haze(.025, (0, 10, 3), (20, 20, 4), (1, .72, .5)); lights_dusk((0, 1.1, .7))
        c = cam((-.1, -2.3, .72), (-.1, 1.1, .66), 28, 5.6); PTS['nose'] = proj(c, i['nose'])
    elif name == 'weigh':    # one moose beside three grizzlies (weights: moose up to ~1,600 lb, 3-4x a grizzly, NPS)
        forest('dusk', open_front=5)
        moose_at('stand', (-1.05, 1.6, 0), 0, stride=.2, fur_mul=.7)
        for k, x in enumerate((.35, 1.0, 1.65)): bear_at('grizzly', 'stand', (x, 1.7 + .12 * (k % 2), 0), 0, stride=.3 * (k - 1), fur_mul=.6)
        haze(.02, (0, 10, 3), (20, 20, 4), (1, .72, .5)); lights_dusk((.2, 1.6, .6), 150, 160); area('top', (.2, .5, 3.0), (.2, 1.6, .4), 120, (1, .78, .55), 4)
        cam((-1.75, -1.45, 1.0), (.3, 1.65, .5), 30, 8.0)
    elif name == 'ears_cu':   # head close-up, ears pinned back, mane raised, staring at you
        forest('dusk', open_front=4)
        r, i = moose_at('stand', (0, 1.25, 0), -105, ears_back=True, hackles=True, head_pitch=-14)
        haze(.02, (0, 8, 3), (16, 16, 3.5), (1, .72, .5))
        hc = i['head'].matrix_world.translation
        area('key', (hc.x + .8, hc.y - 1.0, hc.z + .5), tuple(hc), 30, (1, .72, .48), 1.2); area('rim', (hc.x - .6, hc.y + 1.4, hc.z + .6), tuple(hc), 110, (1, .6, .32), 1.2)
        area('rim2', (hc.x + .9, hc.y + 1.2, hc.z + .3), tuple(hc), 70, (1, .6, .32), 1.2)
        cl = Vector((hc.x + .05, hc.y - 1.0, hc.z - .02)); c = cam(tuple(cl), (hc.x - .05, hc.y, hc.z + .02), 38, 2.4, (cl - hc).length); PTS['nose'] = proj(c, i['nose'])
        ex = [proj(c, e) for e in i['ears']]; PTS['earl'] = min(ex); PTS['mane'] = proj(c, i['mane'])
    elif name == 'kick':     # rearing, front hooves striking
        forest('dusk', open_front=4)
        r, i = moose_at('rear', (.4, 1.05, 0), 215, ears_back=True, hackles=True)
        cast({'leo': dict(loc=(-.55, .55, 0), expr='scared', rot=(0, 0, 70), arms={'arm_l': (-150, 0, -30), 'arm_r': (-150, 0, 30)}, legs={'leg_l': (15, 0, 0), 'leg_r': (-25, 0, 0)})})
        haze(.025, (0, 10, 3), (20, 20, 4), (1, .72, .5)); lights_dusk((.2, 1.0, 1.0), 60, 150)
        c = cam((-.1, -1.55, .72), (.12, 1.0, .82), 28, 4.0); bpy.context.view_layer.update()
        PTS['hoof'] = proj(c, i['legs']['fl'][1].matrix_world.translation); PTS['nose'] = proj(c, i['nose'])
    elif name == 'm_run':    # Leo running toward camera, moose charging behind him
        forest('dusk', open_front=3)
        cast({'leo': dict(loc=(-.35, .2, .05), expr='scared', rot=(-12, 0, -8), arms={'arm_l': (60, 0, -20), 'arm_r': (-70, 0, 20)}, legs={'leg_l': (50, 0, 0), 'leg_r': (-45, 0, 0)})})
        moose_at('charge', (.45, 1.35, 0), -108, ears_back=True, hackles=True)
        haze(.025, (0, 10, 3), (20, 20, 4), (1, .72, .5)); lights_dusk((0, 1.1, .7), 70, 120)
        cam((.2, -1.75, .72), (.08, 1.1, .68), 30, 4.0, 2.0)
    elif name == 'm_tree':   # Leo behind a big trunk, the moose on the far side: circling the tree
        forest('dusk', open_front=3)
        TR = (0, 1.0); cyl('bigtree', (TR[0], TR[1], 2.0), .3, 4.4, BARK, verts=40, r2=.2)
        for k in range(6): rod(f'root{k}', (TR[0], TR[1], .12), (TR[0] + .7 * math.cos(k * 1.1 + .4), TR[1] + .6 * math.sin(k * 1.1 + .4), -.06), .07, BARK, r2=.02)
        cast({'leo': dict(loc=(-.42, .7, 0), expr='worried', rot=(0, 0, -60), arms={'arm_l': (-60, 0, -20), 'arm_r': (-40, 0, 20)}, legs={'leg_l': (25, 0, 0), 'leg_r': (-25, 0, 0)})})
        moose_at('stand', (.8, 1.45, 0), 165, ears_back=True, stride=.6, head_pitch=10)
        haze(.025, (0, 10, 3), (20, 20, 4), (1, .72, .5)); lights_dusk((.2, 1.1, .8), 70, 130)
        cam((-.55, -1.9, 1.0), (.25, 1.15, .6), 28, 5.0)
    elif name.startswith('dbg'):   # model check: plain grey world, side or 3/4 view
        flat_world((.25, .25, .27), 1.0); kit.terrain(size=20, height=.01, kind='mud', seed=1)
        r, i = moose_at('charge' if 'c' in name else 'rear' if 'r' in name else 'stand', (0, 0, 0), 0, ears_back='c' in name, hackles='c' in name)
        area('key', (2, -3, 3), (0, 0, .7), 300, (1, 1, 1), 3)
        if '3' in name: cam((2.6, -2.6, 1.1), (0, 0, .7), 40)
        else: cam((0, -4.2, .8), (0, 0, .7), 40)
    elif name == 'm_walk':   # the moose gives up and walks off: it won't chase far
        forest('dusk', open_front=4)
        moose_at('stand', (.3, 2.2, 0), 30, stride=.8, head_pitch=-5)
        cast({'leo': dict(loc=(-.6, .4, 0), expr='happy', rot=(0, 0, 150), arms={'arm_l': (10, 0, -10), 'arm_r': (-10, 0, 10)})})
        haze(.025, (0, 10, 3), (20, 20, 4), (1, .72, .5)); lights_dusk((0, 1.6, .7), 50, 140)
        cam((-.9, -2.2, .9), (.1, 1.8, .6), 28, 5.6)

import time; _t0 = time.time(); plate(); print('BUILD', round(time.time() - _t0, 1), 's', len(bpy.data.objects), 'objects')
sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
if PTS: open(f'{OUT}/{name}.txt', 'w').write(''.join(f'{k} {x} {y}\n' for k, (x, y) in PTS.items()))
print('WROTE', sc.render.filepath)
