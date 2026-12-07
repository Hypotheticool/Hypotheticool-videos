"""Story Short: Leo's front tire blows out at 70 mph. FULLY ANIMATED 3D (moving cameras + moving car/cast/props, motion blur, DOF).
python3 blowout3d.py <set> [line ...]     sets: road | pedals | dash | tire       -> /home/claude/b3d/blowout/s<line>/f_####.png
Each line (narration line) has 1-3 sub-shots; a sub-shot belongs to one set. Frames follow compose.py's numbering:
frame f  <->  scene time t = (f-1)/24 - 0.35 (XF);  NF = ceil((dur + 0.75) * 24).
Golden-hour two-lane highway (pines, guardrail, long shadows), the red cartoon sedan with Leo driving and Mia riding shotgun."""
import sys, math, os, json, random, time
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector, Euler
HERE = '/home/claude/hypotheticool-videos/pipeline/special'
ROOT = '/home/claude/b3d/blowout'; CFG = json.load(open(f'{ROOT}/topic.json')); DURS = CFG['durs']
FPS = 24; XF = .35
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 8))
SET = sys.argv[1]; ONLY = [int(a) for a in sys.argv[2:] if a.lstrip('-').isdigit()]
PREVIEW = os.environ.get('PREVIEW')   # "line:frame" renders one still into ROOT/preview/
sc = kit.reset(res=(RX, RY), samples=SAMPLES)
sc.cycles.adaptive_threshold = .05; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 8
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
if os.environ.get('FREESTYLE', '0') == '1':
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 1.4 * RX / 1080 * 1.5
    ls = sc.view_layers[0].freestyle_settings.linesets
    if not ls: ls.new('ink')
    if ls[0].linestyle is None: ls[0].linestyle = bpy.data.linestyles.new('ink')
    ls[0].linestyle.color = (.04, .03, .03); ls[0].select_by_visibility = True
random.seed(3)
_s = open(f'{HERE}/sink_plate.py').read(); exec(_s[_s.index('def area('):_s.index('# ------------------------------------------------------------------ the lake set')])
_b = open(f'{HERE}/brk_plate.py').read()
exec(_b[_b.index('def night_sky('):_b.index('def occupants(')])
exec(_b[_b.index('def hazards('):_b.index('# ------------------------------------------------------------------ plates')])

def fr(t):  # scene time -> frame number
    return int(round((t + XF) * FPS)) + 1
def NF(i): return int(math.ceil((DURS[i] + .75) * FPS))
V = 31.0     # 70 mph in m/s (1 unit = 1 m)

def all_fc(act):
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    out = []
    for L in act.layers:
        for st in L.strips:
            for cb in st.channelbags: out += list(cb.fcurves)
    return out

def key(obj, path, f, val, interp='BEZIER'):
    setattr(obj, path, val); obj.keyframe_insert(path, frame=f)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in all_fc(ad.action):
            for kp in fc.keyframe_points:
                if kp.co[0] == f: kp.interpolation = interp

def clear_anim(objs):
    for o in objs:
        if o and o.animation_data: o.animation_data_clear()

def look_cam(nm, lens, fstop=None):
    c = bpy.data.cameras.new(nm); c.lens = lens; c.clip_start = .02; c.clip_end = 2000
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop
    o = kit.link(bpy.data.objects.new(nm, c)); t = kit.link(bpy.data.objects.new(nm + '_t', None))
    con = o.constraints.new('TRACK_TO'); con.target = t; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    if fstop: c.dof.focus_object = t
    return o, t

SHOTS = []   # (line, t0, t1, set, fn)
def shot(line, t0, t1, set_):
    def deco(fn): SHOTS.append((line, t0, t1, set_, fn)); return fn
    return deco

# =================================================================== ROAD SET
if SET == 'road':
    kit.sky(sun_elevation=6, sun_rotation=250, strength=.16, sun_lamp_energy=4.2)   # low golden-hour sun from the west-southwest
    highway(length=520, y0=-110, rail=True, pines=150)
    for o in [o for o in bpy.data.objects if o.name.startswith('haze')]: bpy.data.objects.remove(o)   # big volume = slow; skip
    for k in range(30):   # warm roadside grass tufts / scrub for texture
        x = random.choice((-1, 1)) * random.uniform(3.4, 8); y = random.uniform(-100, 400)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(.3, .8), location=(x, y, .25), subdivisions=2); o = bpy.context.object
        o.scale = (1, 1.4, .5); o.data.materials.append(M('scrub', (.09, .07, .02), .9))
    root, ppl = car((0, 0, 0), (0, 0, 0), lights=False, occupants={'leo': dict(loc=(-.38, .02, .3), seated=True, expr='neutral', **DRIVE),
                                                                     'mia': dict(loc=(.38, .02, .3), seated=True, expr='happy')})
    leo, mia = ppl['leo'][1], ppl['mia'][1]
    sw = [o for o in bpy.data.objects if o.name.startswith('Torus')][0]; sw.rotation_mode = 'ZYX'
    tires = {n: bpy.data.objects[n] for n in bpy.data.objects.keys() if n.startswith('tire') or n.startswith('hub')}
    for o in tires.values(): o.rotation_mode = 'ZYX'
    FL = tires['tire-0.741.1']   # front-left tire (blows)
    point('cabfill', (0, .3, 1.25), 18, (1, .78, .55), .2).parent = root; point('cabfill2', (0, 1.0, 1.1), 10, (.6, .75, 1), .2).parent = root
    # hazard lamps (hidden until line 10), shreds of tread
    hz = []
    amb = kit.mat_emit('hazardblink', (1, .5, .05), 0)
    for x in (-.72, .72):
        for y, z in ((1.75, .5), (-1.75, .52)): hz.append(box(f'hz{x}{y}', (x, y * 1.002, z), (.14, .05, .08), amb, .01, parent=root))
    rub = M('tread', (.02, .02, .022), .8)
    shreds = []
    for k in range(26):
        s = box(f'shred{k}', (0, -500, 0), (random.uniform(.12, .38), random.uniform(.06, .16), .03), rub if k % 3 else M('treadgrey', (.12, .12, .13), .7), .006); shreds.append(s)
    dust_m = bpy.data.materials.new('dustpuff'); nt, N, L = kit.nodes(dust_m); o_ = N.new('ShaderNodeOutputMaterial'); vs = N.new('ShaderNodeVolumeScatter')
    vs.inputs['Color'].default_value = (.95, .92, .88, 1); vs.inputs['Density'].default_value = 4.0; L.new(vs.outputs[0], o_.inputs['Volume'])
    puffs = []
    for k in range(5):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=.3, location=(0, -500, 0), subdivisions=3); p = bpy.context.object; p.data.materials.append(dust_m); puffs.append(p)
    ghost_root, _ = car((40, 0, 0), (0, 0, 0), lights=False, occupants=None, interior=False)   # the "what if you slam the brakes" car
    gpaint = M('ghostpaint', (.3, .32, .36), .4)
    for o in ghost_root.children_recursive:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('paint'): o.data.materials[0] = gpaint
    ghost_root.location = (0, -900, 0)
    def drive(f0, f1, y0, v0, v1, x=lambda u: 0.0, yaw=lambda u: 0.0, roll=lambda u: 0.0):
        """car along +Y from y0, speed v0 -> v1 (m/s) over frames f0..f1, lateral x(u), yaw/roll (deg)(u), u in 0..1; wheels spin to match"""
        n = f1 - f0; y = y0; ang = 0.0
        for k in range(0, n + 1, 2):
            u = k / max(n, 1); f = f0 + k; v = v0 + (v1 - v0) * u
            key(root, 'location', f, (x(u), y, 0)); key(root, 'rotation_euler', f, (math.radians(roll(u) * .3), math.radians(roll(u)), math.radians(yaw(u))))
            for nm, o in tires.items():
                r0 = o.rotation_euler; key(o, 'rotation_euler', f, (0, math.pi / 2, -ang if nm.startswith('tire') or nm.startswith('hub') else 0))
            y += v * 2 / FPS; ang += v * 2 / FPS / .3
        return y
    def car_pt(f, local):
        sc.frame_set(f); bpy.context.view_layer.update(); return root.matrix_world @ Vector(local)
    def burst(fb):
        """front-left tire bursts at frame fb: tread shreds fly out/back, dust puffs, the tire flattens + wobbles"""
        p = car_pt(fb, (-.74, 1.1, .3)); r = random.Random(5)
        for s in shreds:
            key(s, 'location', fb - 1, (p.x, p.y - 500, p.z), 'CONSTANT')
            v = Vector((r.uniform(-8, -2), V * .95 + r.uniform(-7, 2), r.uniform(2.5, 7)))
            for k in range(0, 40, 2):
                t = k / FPS; key(s, 'location', fb + k, (p.x + v.x * t, p.y + v.y * t, max(.02, p.z + v.z * t - 4.9 * t * t)))
                key(s, 'rotation_euler', fb + k, (r.uniform(0, 9) * t * 3, r.uniform(0, 9) * t * 3, r.uniform(0, 9) * t * 3))
        for k, pf in enumerate(puffs):
            key(pf, 'location', fb - 1, (0, -500, 0), 'CONSTANT'); key(pf, 'scale', fb, (.3, .3, .3))
            key(pf, 'location', fb, (p.x - .2, p.y - k * .6, .3)); key(pf, 'location', fb + 24, (p.x - 1.2 - k * .3, p.y - 4 - k * 1.5, .9))
            key(pf, 'scale', fb + 24, (2.2, 2.2, 1.6))
        key(FL, 'scale', fb - 1, (1, 1, 1), 'CONSTANT'); key(FL, 'scale', fb, (1, .75, 1.2))
        fl = bpy.data.lights.get('burstflash') or bpy.data.lights.new('burstflash', 'POINT'); fo = bpy.data.objects.get('burstflash') or kit.link(bpy.data.objects.new('burstflash', fl))
        fo.location = (p.x - .4, p.y, p.z); fo.keyframe_insert('location', frame=fb)
        fl.energy = 0; fl.keyframe_insert('energy', frame=fb - 1); fl.energy = 450; fl.keyframe_insert('energy', frame=fb); fl.energy = 0; fl.keyframe_insert('energy', frame=fb + 4); fl.color = (1, .85, .6)
    def flat_tire(f0, f1):
        key(FL, 'scale', f0, (1, .75, 1.2))
    def hazards_on(f0, f1):
        e = amb.node_tree.nodes.get('Emission')
        s = e.inputs['Strength']
        for f in range(f0, f1 + 1, 12):
            s.default_value = 40; s.keyframe_insert('default_value', frame=f); s.default_value = 0; s.keyframe_insert('default_value', frame=f + 6)
        for fc in all_fc(amb.node_tree.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    cams = {}
    def camr(nm, lens, loc, look, fstop=None, parent_car=True):
        """camera + look target, both parented to the car (moves with it) unless parent_car=False"""
        if nm not in cams: cams[nm] = look_cam(nm, lens, fstop)
        c, t = cams[nm]; c.data.lens = lens
        if parent_car: c.parent = root; t.parent = root
        c.location = loc; t.location = look; return c, t

    # ---------------- line 0 (4.93 s): BANG. frame 1 = the front tire exploding, low, filling the frame
    @shot(0, -XF, 1.55, 'road')
    def s0a(f0, f1):
        y = drive(f0, f1 + 2, 0, V, V * .97, x=lambda u: -.25 * u, yaw=lambda u: 5 * math.sin(u * 7) * u, roll=lambda u: -3 * min(1, u * 6))
        burst(f0 - 1); c, t = camr('c0a', 16, (-1.7, 2.3, .28), (-.74, 1.0, .4), fstop=3.5)
        key(c, 'location', f0, (-1.55, 2.1, .26)); key(c, 'location', f1, (-2.2, 3.2, .5))
        return c
    @shot(0, 1.55, 3.3, 'road')
    def s0b(f0, f1):
        drive(f0, f1, 120, V * .97, V * .94, x=lambda u: -.6 * math.sin(u * 3), yaw=lambda u: -6 * math.sin(u * 5), roll=lambda u: 2 * math.sin(u * 6))
        flat_tire(f0, f1); c, t = camr('c0b', 28, (2.4, -9, 2.2), (-.2, 2, .6))
        key(c, 'location', f0, (3.0, -10, 2.4)); key(c, 'location', f1, (1.6, -8, 1.8)); return c
    @shot(0, 3.3, DURS[0] + .4, 'road')
    def s0c(f0, f1):
        drive(f0, f1, 0, V * .94, V * .93, yaw=lambda u: 3 * math.sin(u * 9))
        kit.set_expr(leo, f0, 'scared'); c, t = camr('c0c', 32, (-.45, .95, .95), (-.4, .0, .9), fstop=2.2)
        key(c, 'location', f0, (-.5, 1.05, .98)); key(c, 'location', f1, (-.45, .85, .94)); return c
    # ---------------- line 1 (3.0 s): the car yanks toward the blown (left) tire: drone + wheel jerk
    @shot(1, -XF, 1.5, 'road')
    def s1a(f0, f1):
        drive(f0, f1, 100, V * .93, V * .92, x=lambda u: -1.6 * math.sin(u * 1.6), yaw=lambda u: -9 * math.sin(u * 3.2))
        flat_tire(f0, f1); c, t = camr('c1a', 24, (1.5, -6, 14), (0, 3, 0)); return c
    @shot(1, 1.5, DURS[1] + .4, 'road')
    def s1b(f0, f1):
        drive(f0, f1, 0, V * .92, V * .91, x=lambda u: -1.0, yaw=lambda u: -4 + 4 * u)
        flat_tire(f0, f1); kit.set_expr(leo, f0, 'scared')
        c, t = camr('c1b', 24, (2.4, 7.0, .55), (-.3, 0, .6)); key(c, 'location', f0, (2.8, 8.0, .5)); key(c, 'location', f1, (2.0, 6.2, .65)); return c
    # ---------------- line 2 (3.2 s): instinct: slam the brakes -> Leo's terrified face, push in
    @shot(2, -XF, DURS[2] + .4, 'road')
    def s2(f0, f1):
        drive(f0, f1, 0, V * .91, V * .9, x=lambda u: -1.0, yaw=lambda u: 2 * math.sin(u * 8))
        kit.set_expr(leo, f0, 'scared'); c, t = camr('c2', 40, (-.42, 1.15, 1.0), (-.38, .02, .95), fstop=2.0)
        key(c, 'location', f0, (-.42, 1.25, 1.02)); key(c, 'location', f1, (-.4, .82, .97)); return c
    # ---------------- line 3 (2.0 s): Mia: "Leo, don't brake!"
    @shot(3, -XF, DURS[3] + .4, 'road')
    def s3(f0, f1):
        drive(f0, f1, 0, V * .9, V * .9, x=lambda u: -1.0)
        kit.set_expr(mia, f0, 'scared'); kit.talk(mia, f0 + 6, f1 - 4, amp=10)
        for k, a in enumerate((-70, -110, -95)): mia['arm_l'].rotation_euler = (math.radians(a), 0, math.radians(-30)); mia['arm_l'].keyframe_insert('rotation_euler', frame=f0 + k * 10)
        c, t = camr('c3', 30, (.15, 1.1, 1.0), (.38, .02, .95), fstop=2.0)
        key(c, 'location', f0, (.1, 1.2, 1.0)); key(c, 'location', f1, (.2, .95, .98)); return c
    # ---------------- line 4 (2.6 s): what slamming the brakes does: the grey "what if" car spins out (top down)
    @shot(4, -XF, DURS[4] + .4, 'road')
    def s4(f0, f1):
        n = f1 - f0
        c, t = camr('c4', 30, (0, 290, 26), (-1.5, 307, 0), parent_car=False)
        for k in range(0, n + 1):
            u = k / n; yy = 300 + 22 * k / FPS - 6 * u * u * u
            key(root, 'location', f0 + k, (-.8 - 3 * u * u, yy, 0))
            key(root, 'rotation_euler', f0 + k, (0, 0, math.radians(-330 * (u ** 1.6))))
            key(c, 'location', f0 + k, (-1 - u, yy - 4 + 3 * u, 22 - 2 * u)); key(t, 'location', f0 + k, (-1.5 - u, yy + 1, 0))
        return c
    # ---------------- line 5 (3.6 s): both hands on the wheel, steer straight -> low front, car tracking straight
    @shot(5, -XF, 1.7, 'road')
    def s5a(f0, f1):
        drive(f0, f1, 0, V * .9, V * .89, x=lambda u: -1.0 + .6 * u)
        for k, a in enumerate((-15, -6, 0)): key(sw, 'rotation_euler', f0 + k * 12, (math.radians(70), 0, math.radians(a)))
        kit.set_expr(leo, f0, 'worried'); c, t = camr('c5a', 40, (-.3, 6.0, 1.25), (-.38, .3, 1.05), fstop=4.0)
        key(c, 'location', f0, (-.1, 6.5, 1.3)); key(c, 'location', f1, (-.4, 5.2, 1.2)); return c
    @shot(5, 1.7, DURS[5] + .4, 'road')
    def s5b(f0, f1):
        drive(f0, f1, 150, V * .89, V * .88, x=lambda u: -.4 + .4 * u)
        flat_tire(f0, f1); c, t = camr('c5b', 22, (-1.2, 7.5, .45), (0, 0, .7))
        key(c, 'location', f0, (-1.6, 8.5, .4)); key(c, 'location', f1, (-.8, 6.5, .55)); return c
    # ---------------- line 6 tail: the car settles, tracking straight (chase, low)
    @shot(6, 1.9, DURS[6] + .4, 'road')
    def s6b(f0, f1):
        drive(f0, f1, 0, V * .88, V * .87, x=lambda u: .15 * math.sin(u * 4), yaw=lambda u: 1.5 * math.sin(u * 5) * (1 - u)); flat_tire(f0, f1)
        c, t = camr('c6b', 24, (1.2, -7.5, 1.1), (0, 2, .6)); key(c, 'location', f0, (1.6, -8.5, 1.3)); key(c, 'location', f1, (.9, -6.8, .95)); return c
    # ---------------- line 7 (2.8 s): stable, side tracking shot, low sun flaring
    @shot(7, -XF, DURS[7] + .4, 'road')
    def s7(f0, f1):
        drive(f0, f1, -50, V * .86, V * .82); flat_tire(f0, f1)
        c, t = camr('c7', 26, (-6.5, 1.5, 1.4), (0, .2, .7)); key(c, 'location', f0, (-6.8, 2.5, 1.2)); key(c, 'location', f1, (-6.0, -.5, 1.6)); return c
    # ---------------- line 8 (3.6 s): ease off, coast: high chase cam, car slowing
    @shot(8, 1.6, DURS[8] + .4, 'road')
    def s8b(f0, f1):
        drive(f0, f1, -60, V * .72, V * .52); flat_tire(f0, f1)
        c, t = camr('c8', 28, (1.5, -11, 4.5), (0, 3, .5)); key(c, 'location', f0, (1.5, -11, 4.5)); key(c, 'location', f1, (2.2, -9, 3.2)); return c
    # ---------------- line 9 (3.9 s): below 30, brake gently: car slowing, nose dips slightly
    @shot(9, 1.8, DURS[9] + .4, 'road')
    def s9b(f0, f1):
        drive(f0, f1, 40, 13.4, 6.0, roll=lambda u: 0, yaw=lambda u: 0); flat_tire(f0, f1)
        for k in range(0, f1 - f0, 6): key(root, 'rotation_euler', f0 + k, (math.radians(-1.2), 0, 0))
        c, t = camr('c9', 24, (3.2, 6.5, 1.0), (0, 0, .6)); key(c, 'location', f0, (3.6, 7.5, .9)); key(c, 'location', f1, (2.8, 5.2, 1.1)); return c
    # ---------------- line 10 (3.1 s): hazards on, ease onto the shoulder
    @shot(10, 1.3, DURS[10] + .4, 'road')
    def s10b(f0, f1):
        drive(f0, f1, 120, 6.0, 0.3, x=lambda u: 4.2 * (u * u * (3 - 2 * u)), yaw=lambda u: 14 * math.sin(math.pi * u))
        flat_tire(f0, f1); hazards_on(f0, f1 + 40)
        c, t = camr('c10', 26, (-2.5, -12, 2.2), (2.5, 4, .5), parent_car=False)
        def wp(f):  # world-fixed camera that trails the slowing car
            return car_pt(f, (0, 0, 0))
        p0 = wp(f0); p1 = wp(f1)
        key(c, 'location', f0, (p0.x - 2.5, p0.y - 12, 2.4)); key(c, 'location', f1, (p1.x - 2.0, p1.y - 8, 1.8))
        key(t, 'location', f0, (p0.x, p0.y + 2, .6)); key(t, 'location', f1, (p1.x, p1.y + 1, .6)); return c
    # ---------------- line 11 (5.0 s): stopped on the shoulder, relief; crane up to the empty highway + tread on the road
    @shot(11, -XF, 2.3, 'road')
    def s11a(f0, f1):
        key(root, 'location', f0, (4.2, 150, 0)); key(root, 'rotation_euler', f0, (0, 0, 0)); flat_tire(f0, f1); hazards_on(f0, f1)
        kit.set_expr(leo, f0, 'worried'); kit.set_expr(leo, f0 + 20, 'happy'); kit.set_expr(mia, f0, 'worried'); kit.set_expr(mia, f0 + 28, 'happy')
        h = leo['head']; key(h, 'rotation_euler', f0, (0, 0, 0)); key(h, 'rotation_euler', f0 + 18, (math.radians(-12), 0, 0)); key(h, 'rotation_euler', f1, (math.radians(4), 0, 0))
        c, t = camr('c11a', 45, (-.05, 4.2, 1.3), (-.05, .1, 1.05), fstop=4.0); key(c, 'location', f0, (-.3, 4.6, 1.35)); key(c, 'location', f1, (.1, 3.8, 1.25)); return c
    @shot(11, 2.3, DURS[11] + .4, 'road')
    def s11b(f0, f1):
        key(root, 'location', f0, (4.2, 150, 0)); flat_tire(f0, f1); hazards_on(f0, f1)
        r = random.Random(9)
        for k, s in enumerate(shreds):
            s.location = (r.uniform(-2.5, 1.5), r.uniform(60, 140), .03); s.rotation_euler = (0, 0, r.uniform(0, 6)); s.keyframe_insert('location', frame=f0)
        c, t = camr('c11b', 20, (1.5, 130, 3), (3.5, 150, .5), parent_car=False)
        key(c, 'location', f0, (1.0, 132, 2.0)); key(c, 'location', f1, (-1.0, 118, 13.0)); key(t, 'location', f0, (3.8, 150, .5)); key(t, 'location', f1, (1.5, 150, 0)); return c
    # ---------------- line 13 tail (loop back into BANG): low on the front tire again, rolling at speed
    @shot(13, 2.3, DURS[13] + .4, 'road')
    def s13b(f0, f1):
        drive(f0, f1, 0, V, V); c, t = camr('c13b', 18, (-2.4, 3.6, .55), (-.7, 1.0, .35), fstop=2.8)
        key(c, 'location', f0, (-2.6, 4.4, .7)); key(c, 'location', f1, (-2.1, 2.7, .37)); return c

    # ---------------- line 6 head: Leo, jaw set, eases a little gas on (from the passenger side)
    @shot(6, -XF, 1.9, 'road')
    def s6a(f0, f1):
        drive(f0, f1, 0, V * .89, V * .88); kit.set_expr(leo, f0, 'worried'); kit.set_expr(leo, f0 + 22, 'smirk')
        c, t = camr('c6a', 50, (-.9, 4.4, 1.3), (-.38, .2, 1.05), fstop=4.0); key(c, 'location', f0, (-1.0, 4.8, 1.32)); key(c, 'location', f1, (-.6, 3.9, 1.22)); return c
    # ---------------- line 8 head: from the back seat, the road ahead, the car coasting
    @shot(8, -XF, 1.6, 'road')
    def s8a(f0, f1):
        drive(f0, f1, 0, V * .8, V * .72); kit.set_expr(leo, f0, 'worried'); kit.set_expr(mia, f0, 'worried')
        c, t = camr('c8a', 22, (0, -1.05, 1.2), (0, 3, .9), fstop=4); key(c, 'location', f0, (0, -1.1, 1.22)); key(c, 'location', f1, (0, -.95, 1.18)); return c
    # ---------------- line 9 head: side tracking, the car slowing down, pines slowing behind it
    @shot(9, -XF, 1.8, 'road')
    def s9a(f0, f1):
        drive(f0, f1, -40, 17, 13.4); flat_tire(f0, f1)
        c, t = camr('c9a', 30, (6.5, .5, 1.1), (0, .3, .6)); key(c, 'location', f0, (6.8, 1.5, 1.0)); key(c, 'location', f1, (6.2, -.5, 1.2)); return c
    # ---------------- line 10 head: hazards blinking, low behind the car
    @shot(10, -XF, 1.3, 'road')
    def s10a(f0, f1):
        drive(f0, f1, 90, 6.5, 6.0, x=lambda u: .3 * u); flat_tire(f0, f1); hazards_on(f0, f1 + 2)
        c, t = camr('c10a', 30, (.9, -4.2, .55), (-.2, -1.7, .55), fstop=2.8); key(c, 'location', f0, (1.1, -4.6, .5)); key(c, 'location', f1, (.8, -3.8, .6)); return c
    # ---------------- line 12: on the shoulder, low on the shredded front tire, slow push in
    @shot(12, -XF, DURS[12] + .4, 'road')
    def s12(f0, f1):
        key(root, 'location', f0, (4.2, 150, 0)); flat_tire(f0, f1); hazards_on(f0, f1)
        r = random.Random(4)
        for k, s_ in enumerate(shreds[:10]):
            s_.location = (4.2 - .74 - r.uniform(.3, 1.6), 150 + r.uniform(-1, 3), .03); s_.rotation_euler = (0, 0, r.uniform(0, 6)); s_.keyframe_insert('location', frame=f0)
        c, t = camr('c12', 26, (2.0, 153.5, .35), (3.46, 151.1, .3), fstop=2.4, parent_car=False)
        key(c, 'location', f0, (1.6, 154.2, .4)); key(c, 'location', f1, (2.4, 152.9, .32)); key(t, 'location', f0, (3.46, 151.1, .3)); return c
    # ---------------- line 13 head: orbit the stopped car in the low sun, hazards blinking
    @shot(13, -XF, 2.3, 'road')
    def s13a(f0, f1):
        key(root, 'location', f0, (4.2, 150, 0)); flat_tire(f0, f1); hazards_on(f0, f1); kit.set_expr(leo, f0, 'happy'); kit.set_expr(mia, f0, 'happy')
        c, t = camr('c13a', 24, (0, 0, 0), (4.2, 150, .7), parent_car=False)
        for k in range(0, f1 - f0 + 1, 2):
            a = math.radians(200 + 50 * k / (f1 - f0)); key(c, 'location', f0 + k, (4.2 + 7 * math.cos(a), 150 + 7 * math.sin(a), 1.6))
        key(t, 'location', f0, (4.2, 150, .7)); return c
    def reset_state():
        clear_anim([root, ghost_root, sw, FL, *shreds, *puffs, *tires.values(), leo['head'], mia['head'], mia['arm_l'], *[c for c, t in cams.values()], *[t for c, t in cams.values()]])
        for nm in ('face_mat',):
            for p in (leo, mia):
                nt_ = p[nm].node_tree
                if nt_.animation_data: nt_.animation_data_clear()
        if amb.node_tree.animation_data: amb.node_tree.animation_data_clear()
        amb.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0
        FL.scale = (1, 1, 1); sw.rotation_euler = (math.radians(70), 0, 0); root.location = (0, 0, 0); root.rotation_euler = (0, 0, 0)
        for s in shreds: s.location = (0, -500, 0)
        for p in puffs: p.location = (0, -500, 0); p.scale = (1, 1, 1)
        kit.set_expr(leo, 1, 'scared'); kit.set_expr(mia, 1, 'worried')

# =================================================================== PEDALS SET (footwell, the sneaker on the pedals)
if SET == 'pedals':
    kit.world(strength=.02) if hasattr(kit, 'world') else None
    footwell('flat')
    sole = M('sole', (.9, .9, .88), .6); upper = M('upper', (.08, .25, .6), .55); lace = M('lace', (.95, .95, .95), .5)
    shoe = kit.link(bpy.data.objects.new('shoe', None))
    s1 = box('sole', (0, 0, 0), (.13, .34, .04), sole, .02, parent=shoe); s2 = box('up', (0, -.03, .06), (.12, .26, .09), upper, .04, parent=shoe)
    s3 = box('toe', (0, .1, .035), (.12, .12, .06), upper, .04, parent=shoe); box('lace', (0, .02, .11), (.06, .12, .01), lace, .005, parent=shoe)
    leg = cyl('shin', (0, -.14, .26), .05, .42, M('jeans', (.08, .12, .25), .8), parent=shoe); leg.rotation_euler = (math.radians(-35), 0, 0)
    sun = kit.sun_lamp((-.3, -.6, .7), 1.5, (1, .75, .5)) if hasattr(kit, 'sun_lamp') else None
    camo = look_cam('cped', 26, 3.2)
    GAS, BRK = (.2, .32, .37), (-.18, .3, .44)
    def foot(f, where, press=0.0):
        x, y, z = where; key(shoe, 'location', f, (x, y - .12 - .03 * press, z - .05 - .05 * press)); key(shoe, 'rotation_euler', f, (math.radians(55 + 8 * press), 0, 0))
    def pcam(f0, f1, a, b):
        c, t = camo; key(c, 'location', f0, a); key(c, 'location', f1, b); key(t, 'location', f0, (0, .35, .32)); return c
    @shot(2, 1.5, DURS[2] + .4, 'pedals')   # (unused cut slot reserved; line 2 is the face shot)
    def p2(f0, f1): return None
    @shot(6, -XF, 1.9, 'pedals')
    def p6(f0, f1):
        foot(f0, (.2, .0, .2)); foot(f0 + 14, GAS, 0); foot(f0 + 26, GAS, .5); foot(f1, GAS, .45)
        return pcam(f0, f1, (.9, -.55, .55), (.75, -.25, .45))
    @shot(8, -XF, 1.6, 'pedals')
    def p8(f0, f1):
        foot(f0, GAS, .45); foot(f0 + 18, GAS, 0); foot(f1, (.2, .05, .28), 0)
        return pcam(f0, f1, (.8, -.4, .5), (.95, -.6, .62))
    @shot(9, -XF, 1.8, 'pedals')
    def p9(f0, f1):
        foot(f0, (.05, .0, .3)); foot(f0 + 14, BRK, 0); foot(f0 + 30, BRK, .35); foot(f1, BRK, .4)
        return pcam(f0, f1, (-.75, -.5, .55), (-.6, -.25, .48))
    def reset_state(): clear_anim([shoe, *camo])

# =================================================================== DASH SET (hazard button)
if SET == 'dash':
    dashm = M('dashb', (.04, .045, .055), .55); red = M('hzbtn', (.5, .03, .03), .35)
    box('dashpanel', (0, 0, 0), (1.6, .3, .5), dashm, .05)
    for x in (-.45, .45):   # air vents
        box(f'vent{x}', (x, -.16, .05), (.3, .02, .12), M('vent', (.01, .01, .012), .6), .02)
        for k in range(4): box(f'slat{x}{k}', (x, -.175, .0 + k * .03), (.28, .01, .006), M('slat', (.15, .15, .16), .3, .8), 0)
    btn = box('btn', (0, -.17, .02), (.13, .05, .13), red, .025)
    tri = kit.mat_emit('triglow', (1, .3, .2), 0)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=.045, depth=.01, location=(0, -.198, .02), rotation=(math.radians(90), 0, 0)); tr = bpy.context.object; tr.data.materials.append(tri)
    finger = cyl('finger', (0, -.5, .05), .03, .26, M('skin', (.95, .72, .55), .5), rot=(math.radians(90), 0, 0))
    kit.sky(sun_elevation=6, sun_rotation=250, strength=.1, sun_lamp_energy=2.5)
    area('kd', (.6, -1.2, .8), (0, -.17, .02), 60, (1, .7, .45), 1.0)
    camo = look_cam('cdash', 40, 2.2)
    @shot(10, -XF, 1.3, 'dash')
    def d10(f0, f1):
        key(finger, 'location', f0, (.05, -.55, .02)); key(finger, 'location', f0 + 12, (0, -.33, .02)); key(finger, 'location', f0 + 15, (0, -.315, .02))
        key(btn, 'location', f0 + 12, (0, -.17, .02)); key(btn, 'location', f0 + 15, (0, -.15, .02)); key(finger, 'location', f1, (.02, -.4, .03))
        e = tri.node_tree.nodes['Emission'].inputs['Strength']
        for f in range(f0 + 15, f1 + 2, 12):
            e.default_value = 60; e.keyframe_insert('default_value', frame=f); e.default_value = 2; e.keyframe_insert('default_value', frame=f + 6)
        c, t = camo; key(c, 'location', f0, (.35, -.75, .22)); key(c, 'location', f1, (.15, -.55, .1)); key(t, 'location', f0, (0, -.17, .02)); return c
    def reset_state(): clear_anim([finger, btn, *camo])

# =================================================================== TIRE SET (macro: underinflated tire overheating, the pressure gauge)
if SET == 'tire':
    kit.sky(sun_elevation=8, sun_rotation=250, strength=.14, sun_lamp_energy=4.0)
    box('ground', (0, 0, -.02), (40, 400, .04), asphalt_mat(), 0)
    for k in range(80): box(f'lane{k}', (-1.5, -100 + k * 5, .005), (.12, 2.6, .01), kit.mat_emit('wl', (.9, .9, .9), .4), 0)
    wheel = kit.link(bpy.data.objects.new('wheel', None)); wheel.rotation_mode = 'ZYX'
    heat = bpy.data.materials.new('tirehot'); nt, N, L = kit.nodes(heat); o_ = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.02, .02, .022, 1); bs.inputs['Roughness'].default_value = .8
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1, .25, .03, 1); em.inputs['Strength'].default_value = 6
    mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0; L.new(bs.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o_.inputs[0])
    bpy.ops.mesh.primitive_torus_add(major_radius=.24, minor_radius=.11, major_segments=72, minor_segments=24, location=(0, 0, .35), rotation=(0, math.pi / 2, 0))
    tire = bpy.context.object; tire.data.materials.append(heat); bpy.ops.object.shade_smooth(); tire.parent = wheel
    for k in range(36):   # tread blocks
        a = k / 36 * 2 * math.pi; b = box(f'tb{k}', (0, .345 * math.sin(a), .35 + .345 * math.cos(a)), (.2, .05, .03), heat, .006, rot=(-a, 0, 0)); b.parent = wheel
    rim = cyl('rim', (.02, 0, .35), .19, .2, M('rim', (.7, .72, .75), .25, 1.0), rot=(0, math.pi / 2, 0)); rim.parent = wheel
    for k in range(5):
        a = k / 5 * 2 * math.pi; sp = box(f'spoke{k}', (.13, .09 * math.sin(a), .35 + .09 * math.cos(a)), (.03, .05, .16), M('spk', (.5, .52, .55), .3, 1.0), .01, rot=(-a, 0, 0)); sp.parent = wheel
    valve = cyl('valve', (.13, .0, .35 + .17), .012, .07, M('valve', (.05, .05, .05), .5), rot=(0, math.pi / 2, 0)); valve.parent = wheel
    gauge = kit.link(bpy.data.objects.new('gauge', None))
    cyl('gbody', (0, 0, 0), .022, .16, M('gchrome', (.85, .86, .88), .15, 1.0), rot=(0, math.pi / 2, 0)).parent = gauge
    stick = cyl('gstick', (.09, 0, 0), .012, .12, M('gstick', (.95, .95, .9), .4), rot=(0, math.pi / 2, 0)); stick.parent = gauge
    for k in range(6): box(f'tick{k}', (.07 + k * .018, 0, .013), (.003, .01, .004), M('ink', (.02, .02, .02), .5), 0).parent = stick
    camo = look_cam('ctire', 30, 2.0)
    @shot(12, -XF, DURS[12] + .4, 'tire')
    def t12(f0, f1):
        n = f1 - f0
        for k in range(0, n + 1, 2):
            u = k / n; key(wheel, 'location', f0 + k, (0, 18 * k / FPS, 0)); key(wheel, 'rotation_euler', f0 + k, (-(18 * k / FPS) / .35, 0, 0))
            key(tire, 'scale', f0 + k, (1 + .12 * u, 1, 1 - .18 * u))   # squashed, flexing more and more
        m = mx.inputs[0]
        for f, v in ((f0, 0.0), (f0 + int(n * .45), 0.05), (f0 + int(n * .8), .45), (f1, .9)): m.default_value = v; m.keyframe_insert('default_value', frame=f)
        c, t = camo; key(c, 'location', f0, (-1.6, -1.2, .45)); key(c, 'location', f1, (-1.0, 18 * n / FPS - .8, .4))
        key(t, 'location', f0, (0, 0, .3)); key(t, 'location', f1, (0, 18 * n / FPS, .3)); return c
    @shot(13, -XF, 2.3, 'tire')
    def t13(f0, f1):
        wheel.location = (0, 0, 0); wheel.rotation_euler = (math.radians(-90), 0, 0); wheel.keyframe_insert('location', frame=f0); wheel.keyframe_insert('rotation_euler', frame=f0)
        key(tire, 'scale', f0, (1, 1, 1)); mx.inputs[0].default_value = 0; mx.inputs[0].keyframe_insert('default_value', frame=f0)
        vp = Vector((.2, 0, .35))   # valve tip after the wheel rotation: on the side, at hub height
        valve.location = (.13, 0, .35 + .17)
        key(gauge, 'location', f0, (.55, -.03, .7)); key(gauge, 'location', f0 + 16, (.27, -.17, .35)); key(gauge, 'rotation_euler', f0, (0, 0, 0))
        key(stick, 'location', f0 + 16, (.09, 0, 0)); key(stick, 'location', f0 + 26, (.16, 0, 0))
        c, t = camo; key(c, 'location', f0, (.7, -.7, .55)); key(c, 'location', f1, (.55, -.5, .42)); key(t, 'location', f0, (.25, -.12, .37)); return c
    def reset_state(): clear_anim([wheel, tire, gauge, stick, *camo])

# =================================================================== render
PV = [tuple(int(v) for v in p.split(':')) for p in PREVIEW.split(',')] if PREVIEW else []
for (line, t0, t1, set_, fn) in SHOTS:
    if set_ != SET or (ONLY and line not in ONLY) or line >= len(DURS): continue
    f0 = max(1, fr(t0)); f1 = min(NF(line), fr(t1) - 1 if t1 < DURS[line] + .35 else NF(line))
    if PREVIEW:
        fps_ = [fp for (l_, fp) in PV if l_ == line and f0 <= fp <= f1]
        if not fps_: continue
    if f1 < f0: continue
    T_ = time.time(); reset_state(); c = fn(f0, f1)
    if c is None: continue
    sc.camera = c
    if PREVIEW:
        os.makedirs(f'{ROOT}/preview', exist_ok=True)
        for fp in fps_:
            t_ = time.time(); sc.frame_set(fp); sc.render.filepath = f'{ROOT}/preview/s{line}_{fp:04d}.png'
            bpy.ops.render.render(write_still=True); print('preview', line, fp, round(time.time() - t_, 1), flush=True)
        continue
    os.makedirs(f'{ROOT}/s{line}', exist_ok=True)
    sc.frame_start, sc.frame_end = f0, f1; sc.frame_step = int(os.environ.get('STEP', 2)); sc.render.filepath = f'{ROOT}/s{line}/f_'
    bpy.ops.render.render(animation=True)
    import shutil
    last = None
    for f in range(f0, f1 + 1):   # cartoon "on twos": hold each rendered frame for 2 frames
        p = f'{ROOT}/s{line}/f_{f:04d}.png'
        if (f - f0) % sc.frame_step == 0 and os.path.exists(p): last = p
        elif last: shutil.copy(last, p)
    print('rendered', line, fn.__name__, f0, f1, round(time.time() - T_, 1), flush=True)
