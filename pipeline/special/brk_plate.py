"""WYR: would you rather your brakes fail or your gas pedal get stuck? One Cycles still per plate (animated in 2D by brk_anim.py).
python3 brk_plate.py <plate> [res_scale]  -> wyrbrake/plates/<plate>.png
Night mountain highway (wet asphalt, guardrail, pines, moonlight), the cartoon sedan from sink_plate.py with Leo driving and Kai riding:
  front (low 3/4 front, headlights at the camera: hook), rear (chase cam, tail lights, road curving downhill), scrape (car's right side against
  the guardrail), shoulder (stopped on the shoulder, hazards on), int_back (from the back seat, road ahead in the headlights),
  cu_leo (Leo at the wheel), cu_kai (Kai in the passenger seat)
Cockpit close-ups: pedals (footwell: brake + gas pedal, floor mat flat), pedals_mat (mat slid forward and bunched over the gas pedal),
  shifter (P R N D gear selector), button (ENGINE START STOP button), handbrake (parking brake lever), key (key in the ignition)"""
import sys, math, os, random
sys.path.insert(0, '/home/claude/b3d')
import bpy, bmesh, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
OUT = '/home/claude/b3d/wyrbrake/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 36)))
sc.cycles.adaptive_threshold = 0.04; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 6; sc.cycles.transparent_max_bounces = 12
random.seed(4)

# reuse the helpers + cartoon sedan + cast seating from the lake story (sink_plate.py), unchanged
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sink_plate.py')).read()
exec(_src[_src.index('def area('):_src.index('# ------------------------------------------------------------------ the lake set')])

def night_sky():
    w = bpy.data.worlds.new('night'); sc.world = w; nt, N, L = kit.nodes(w)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0]); cr = N.new('ShaderNodeValToRGB'); L.new(sep.outputs['Z'], cr.inputs['Fac'])
    cr.color_ramp.elements[0].position = .0; cr.color_ramp.elements[0].color = (.035, .05, .08, 1)
    cr.color_ramp.elements[1].position = .35; cr.color_ramp.elements[1].color = (.002, .005, .014, 1)
    L.new(cr.outputs['Color'], bg.inputs['Color']); L.new(bg.outputs[0], out.inputs['Surface'])
    kit.sun_lamp((-.45, .55, .5), .9, (.55, .7, 1.0))   # moonlight

def asphalt_mat():
    m = bpy.data.materials.new('wetroad'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.03, .032, .036, 1)
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .35; nz.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .4; mr.inputs['From Max'].default_value = .6
    mr.inputs['To Min'].default_value = .06; mr.inputs['To Max'].default_value = .45; L.new(nz.outputs['Fac'], mr.inputs[0]); L.new(mr.outputs[0], bs.inputs['Roughness'])   # wet patches
    gr = N.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 60; L.new(tc.outputs['Object'], gr.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; L.new(gr.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    L.new(bs.outputs[0], o.inputs[0]); return m

ROAD_W = 5.6   # two 2.8 m lanes (cast-scale world: the cast is ~1 m tall, the sedan 3.5 m long)
def highway(length=260, y0=-60, rail=True, pines=60, curve=0.0):
    """a two-lane mountain road running along +Y: wet asphalt, dashed yellow centre line, white edge lines, a W-beam guardrail on the right
    (drop-off side), grass verge + pines on the left (hillside), distant ridge silhouettes. curve bends it right far ahead (x = curve*(y/100)^2)"""
    asph = asphalt_mat(); paint_y = kit.mat_emit('yline', (1, .75, .2), .5); paint_w = kit.mat_emit('wline', (.9, .9, .9), .45)
    xc = lambda y: curve * max(0, y / 100) ** 2
    seg = 4.0; ys = [y0 + k * seg for k in range(int(length / seg))]
    steel = M('rail', (.55, .57, .6), .35, 1.0); post = M('rpost', (.3, .31, .33), .5, .8)
    grass = M('verge', (.02, .035, .02), .9); dirt = M('drop', (.015, .018, .02), .95)
    for y in ys:
        a = math.atan2(xc(y + seg) - xc(y), seg)
        box(f'r{y}', (xc(y + seg / 2), y + seg / 2, 0), (ROAD_W + 2.4, seg + .05, .04), asph, 0, rot=(0, 0, -a))
        if int((y - y0) / seg) % 2 == 0: box(f'c{y}', (xc(y + seg / 2), y + seg / 2, .025), (.12, seg * .55, .01), paint_y, 0, rot=(0, 0, -a))
        for sx in (-ROAD_W / 2, ROAD_W / 2): box(f'e{y}{sx}', (xc(y + seg / 2) + sx, y + seg / 2, .025), (.1, seg + .05, .01), paint_w, 0, rot=(0, 0, -a))
        box(f'g{y}', (xc(y + seg / 2) - ROAD_W / 2 - 9, y + seg / 2, .3), (14, seg + .05, .6), grass, 0, rot=(math.radians(-1), math.radians(6), -a))
        box(f'd{y}', (xc(y + seg / 2) + ROAD_W / 2 + 12, y + seg / 2, -3.5), (20, seg + .05, .3), dirt, 0, rot=(0, math.radians(14), -a))
        if rail:
            rx = xc(y + seg / 2) + ROAD_W / 2 + 1.05
            box(f'b{y}', (rx, y + seg / 2, .62), (.08, seg + .02, .3), steel, .02, rot=(0, 0, -a))
            box(f'b2{y}', (rx - .03, y + seg / 2, .62), (.04, seg + .02, .08), M('railgroove', (.25, .26, .28), .4, 1.0), 0, rot=(0, 0, -a))
            box(f'p{y}', (rx + .12, y, .38), (.12, .12, .76), post, .01)
            if int((y - y0) / seg) % 3 == 0: box(f'refl{y}', (rx - .05, y, .66), (.02, .08, .08), kit.mat_emit('refl', (1, .55, .15), 3), 0)
    pm = bpy.data.materials.new('pinesnow'); nt, N, L = kit.nodes(pm); o = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeBsdfPrincipled')   # snow-free dark green pines
    g.inputs['Base Color'].default_value = (.012, .035, .022, 1); g.inputs['Roughness'].default_value = .85; L.new(g.outputs[0], o.inputs[0])
    r = random.Random(7)
    for k in range(pines):   # hillside pines (left) + a few below the drop (right)
        y = r.uniform(y0, y0 + length); left = r.random() < .8
        x = xc(y) + (-ROAD_W / 2 - r.uniform(3, 16) if left else ROAD_W / 2 + r.uniform(6, 20)); z = .5 if left else -3.2
        pine((x, y, z), r.uniform(5, 10), k + 50)
    for k in range(3):   # distant ridges
        ter = kit.terrain(size=400, height=45 + 15 * k, scale=1.0, kind='rock', seed=k + 2, res=6); ter.location = (-80 + 80 * k, y0 + length + 220 + 60 * k, -20)
        for mm in ter.data.materials:
            bs = [n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
            if bs: bs[0].inputs['Base Color'].default_value = (.01, .014, .02, 1)
    haze(.006, (0, y0 + length / 2, 6), (60, length / 2, 7), (.75, .82, 1))

DRIVE = dict(arms={'arm_l': (-75, 0, -12), 'arm_r': (-75, 0, 12)})
def occupants(leo='scared', kai='scared', **kw):
    """Leo (the jumpy one) drives, Kai (calm, skeptical) rides shotgun; no back-seat passenger"""
    d = {'leo': dict(loc=(-.38, .02, .3), seated=True, expr=leo, **DRIVE), 'kai': dict(loc=(.38, .02, .3), seated=True, expr=kai)}
    for who, o in kw.items(): d[who].update(o)
    return d

def hazards(root):
    amb = kit.mat_emit('hazard', (1, .5, .05), 40)
    for x in (-.72, .72):
        for y, z in ((1.75, .5), (-1.75, .52)):
            o = box(f'hz{x}{y}', (x, y, z), (.14, .05, .08), amb, .01, parent=root)
    for y in (2.2, -2.3): point(f'hzl{y}', (0, y, .5), 25, (1, .5, .08), .2)

def ext_lights(target, key_from=(-5, -6, 4), rim_from=(5, 6, 3), k=1.0):
    area('key', key_from, target, 260 * k, (1, .62, .35), 4); area('rim', rim_from, target, 240 * k, (.4, .6, 1), 4)

def footwell(mat_state='flat'):
    """driver's footwell, real layout: wide brake pedal (left) and a tall, narrow gas pedal (right), both hanging from the top (pedal box);
    firewall + carpeted floor, a rubber floor mat with raised edges. mat_state='bunched': mat slid forward, front edge folded up under the gas pedal"""
    carpet = M('carpet2', (.035, .035, .04), .95); rubber = M('mat', (.012, .012, .014), .7); metal = M('pedalarm', (.18, .18, .2), .4, .9)
    pad = M('pad', (.03, .03, .032), .6); trimm = M('trim2', (.05, .05, .06), .6)
    box('floor', (0, 0, 0), (1.4, 1.6, .04), carpet, 0)
    box('firewall', (0, .78, .35), (1.4, .06, .8), carpet, 0, rot=(math.radians(-35), 0, 0))
    box('tunnel', (.62, 0, .18), (.25, 1.6, .36), trimm, .05)
    box('dashlow', (0, .55, .82), (1.4, .4, .14), trimm, .04)
    for x, w_, h_, nm in ((-.18, .22, .16, 'brake'), (.2, .1, .28, 'gas')):
        top = .78; bot = .30 if nm == 'gas' else .38
        arm = box(f'{nm}arm', (x, .52, (top + bot + h_ / 2) / 2), (.03, .03, top - bot), metal, .005, rot=(math.radians(18), 0, 0))
        p = box(f'{nm}pad', (x, .45, bot), (w_, .035, h_), pad, .012, rot=(math.radians(25), 0, 0))
        for k in range(5 if nm == 'brake' else 8):   # rubber ribs
            box(f'{nm}rib{k}', (x, .43, bot - h_ / 2 + (k + .5) * h_ / (5 if nm == 'brake' else 8)), (w_ * .86, .01, .008), M('rib', (.07, .07, .075), .5), 0, rot=(math.radians(25), 0, 0))
    if mat_state == 'flat':
        m = box('floormat', (0, -.05, .035), (.9, 1.1, .02), rubber, .02)
        for x in (-.45, .45): box(f'lip{x}', (x, -.05, .05), (.03, 1.1, .05), rubber, .01)
    else:   # slid forward ~15 cm and folded up at the front, its edge jammed over the bottom of the gas pedal
        box('floormat', (0, .05, .035), (.9, .9, .02), rubber, .02)
        bpy.ops.mesh.primitive_cylinder_add(radius=.09, depth=.9, location=(0, .52, .12), rotation=(0, math.pi / 2, 0), vertices=32)
        roll = bpy.context.object; roll.scale = (1, 1.0, 1.4); roll.data.materials.append(rubber); bpy.ops.object.shade_smooth()
        box('flap', (.12, .5, .27), (.48, .04, .2), rubber, .02, rot=(math.radians(-25), 0, math.radians(4)))
    point('footlight', (.1, -.3, .7), 20, (1, .62, .3), .1); point('blue', (-.5, .3, .9), 10, (.4, .6, 1), .1)
    area('fill', (-.3, -1.0, 1.0), (0, .4, .3), 110, (.9, .7, .5), 1.0); area('fillb', (.8, -.2, .6), (0, .45, .25), 40, (.4, .6, 1), .8)

def txt(s, loc, size, mat, rot=(math.radians(90), 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot); t = bpy.context.object; t.data.body = s; t.data.size = size
    t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.extrude = .002; t.data.materials.append(mat); return t

def console(kind):
    trimm = M('console', (.04, .042, .05), .5); leather = M('leather', (.06, .05, .045), .7); chrome = M('chrome2', (.8, .8, .82), .15, 1.0)
    glow = kit.mat_emit('glyph', (.95, .95, 1.0), 3.0); amber = kit.mat_emit('amberglyph', (1, .55, .15), 4.0)
    if kind == 'shifter':
        box('cons', (0, 0, .3), (.5, 1.2, .6), trimm, .06)
        box('gate', (0, .05, .61), (.3, .5, .02), M('gateplate', (.02, .02, .025), .3), .01)
        box('slot', (0, .05, .62), (.03, .36, .01), M('slot', (0, 0, 0), .9), 0)
        for k, l in enumerate('PRND'): txt(l, (.1, .22 - k * .1, .625), .06, amber if l == 'N' else glow, rot=(0, 0, 0))
        cyl('stick', (0, -.05, .78), .018, .34, chrome)
        bpy.ops.mesh.primitive_uv_sphere_add(location=(0, -.05, .97), segments=32, ring_count=16); kn = bpy.context.object; kn.scale = (.07, .09, .06)
        kn.data.materials.append(leather); bpy.ops.object.shade_smooth()
        box('boot', (0, -.05, .64), (.12, .12, .06), leather, .03)
        point('cabin', (-.4, -.5, 1.3), 30, (1, .62, .3), .2); point('blue', (.5, .5, 1.2), 15, (.4, .6, 1), .2)
        cam((.35, -.55, 1.15), (0, .03, .7), 38, 2.0)
    elif kind == 'button':
        box('dashp', (0, 0, 0), (1.2, .1, .8), trimm, .03, rot=(0, 0, 0))
        cyl('ring', (0, -.06, 0), .12, .03, chrome, rot=(math.radians(90), 0, 0), verts=64)
        cyl('face', (0, -.08, 0), .1, .02, M('btn', (.02, .02, .022), .25), rot=(math.radians(90), 0, 0), verts=64)
        bpy.ops.mesh.primitive_torus_add(major_radius=.094, minor_radius=.004, location=(0, -.092, 0), rotation=(math.radians(90), 0, 0)); tr = bpy.context.object; tr.data.materials.append(amber)
        txt('ENGINE', (0, -.092, .035), .028, glow); txt('START', (0, -.092, -.005), .036, glow); txt('STOP', (0, -.092, -.045), .036, glow)
        point('cabin', (-.5, -.8, .5), 15, (1, .62, .3), .2); point('blue', (.6, -.6, .4), 8, (.4, .6, 1), .2)
        cam((.12, -.75, .08), (0, -.08, 0), 70, 2.0)
    elif kind == 'handbrake':
        box('cons', (0, 0, .3), (.5, 1.4, .6), trimm, .06)
        box('slotb', (0, -.1, .61), (.08, .5, .01), M('slot2', (0, 0, 0), .9), 0)
        lev = kit.link(bpy.data.objects.new('lever', None)); lev.location = (0, .1, .62); lev.rotation_euler = (math.radians(-20), 0, 0)
        box('lev', (0, -.32, .02), (.075, .62, .075), M('levgrip', (.16, .12, .09), .55), .03, parent=lev); box('levcap', (0, -.05, .02), (.085, .12, .085), chrome, .02, parent=lev)
        cyl('relbtn', (0, -.64, .02), .025, .04, chrome, rot=(math.radians(90), 0, 0), parent=lev)
        for x in (-.38, .38): box(f'seat{x}', (x, -.2, .55), (.4, .7, .25), M('seatc', (.06, .065, .075), .8), .08)
        point('cabin', (-.4, -.7, 1.3), 60, (1, .62, .3), .2); point('blue', (.5, .5, 1.2), 30, (.4, .6, 1), .2)
        cam((.5, -1.0, .95), (0, -.25, .72), 34, 2.2)
    elif kind == 'key':
        cyl('column', (0, 0, 0), .16, .9, trimm, rot=(math.radians(90 - 22), 0, 0), verts=48)
        cyl('ign', (.17, -.25, .1), .045, .05, chrome, rot=(0, math.radians(90), 0), verts=48)
        cyl('ignface', (.195, -.25, .1), .035, .01, M('ignf', (.05, .05, .055), .3), rot=(0, math.radians(90), 0), verts=48)
        key = kit.link(bpy.data.objects.new('key', None)); key.location = (.2, -.25, .1); key.rotation_euler = (math.radians(30), 0, 0)
        box('blade', (.04, 0, 0), (.08, .012, .03), chrome, .002, parent=key)
        box('fob', (.13, 0, 0), (.11, .03, .07), M('fob', (.02, .02, .02), .4), .015, parent=key)
        for k, (l, a) in enumerate((('LOCK', 60), ('ACC', 20), ('ON', -20))):
            t = txt(l, (.198, -.25 + .075 * math.cos(math.radians(a + 90)), .1 + .075 * math.sin(math.radians(a + 90))), .018, amber if l == 'ACC' else glow, rot=(0, math.radians(90), 0))
        bpy.ops.mesh.primitive_torus_add(major_radius=.55, minor_radius=.035, location=(-.05, -.75, .38), rotation=(math.radians(68), 0, 0)); sw = bpy.context.object; sw.data.materials.append(leather)
        point('cabin', (.6, -.8, .6), 20, (1, .62, .3), .2); point('blue', (.4, .3, .6), 8, (.4, .6, 1), .2)
        cam((.65, -.5, .22), (.19, -.25, .1), 55, 1.6)

# ------------------------------------------------------------------ plates
if name in ('front', 'rear', 'scrape', 'shoulder', 'int_back', 'cu_leo', 'cu_kai'):
    night_sky()
    if name == 'front':      # hook: the car charging at the camera on a wet night road, headlights blazing
        highway(260, -80, curve=0)
        root, _ = car((-1.4, 0, 0), (0, 0, 0), occupants=occupants())
        ext_lights((-1.4, 0, .7), (-5, 8, 4), (4, -6, 3), .8)
        cam((-.5, 4.6, .38), (-1.4, .2, .8), 24, 4.0)
    elif name == 'rear':     # chase cam: tail lights, the road dropping away and curving right ahead
        highway(300, -40, curve=14)
        car((-1.4, 0, 0), (0, 0, 0), occupants=occupants())
        ext_lights((-1.4, 0, .7), (-4, -6, 4), (3, 6, 3), .8)
        cam((-1.0, -7.5, 2.0), (-1.4, 6, .5), 30)
    elif name == 'scrape':   # the car's right side pressed against the guardrail (shallow angle), from just outside the rail
        highway(240, -60)
        car((ROAD_W / 2 - .05, 0, 0), (0, 0, 4), occupants=occupants())
        ext_lights((2.6, 0, .7), (6, -6, 3), (-3, 6, 3), 1.0)
        cam((ROAD_W / 2 + 4.2, -5.0, 1.1), (ROAD_W / 2 - .2, .5, .6), 30, 5.6)
    elif name == 'shoulder': # safe: stopped on the shoulder, hazards blinking
        highway(240, -60)
        root, _ = car((ROAD_W / 2 - .2, 0, 0), (0, 0, 2), occupants=occupants(leo='happy', kai='smirk'))
        hazards(root)
        ext_lights((2.5, 0, .7), (-4, -6, 4), (5, 5, 3), .8)
        cam((-1.8, -6.5, 1.5), (2.4, .2, .7), 30, 5.6)
    else:
        highway(300, -40, curve=8)
        occ = occupants()
        if name == 'cu_kai': occ['leo']['rot'] = (0, 0, -10)
        car((0, 0, 0), (0, 0, 0), occupants=occ)
        point('dome', (0, -.4, 1.38), 4, (1, .72, .45), .15); point('dashglow', (0, .55, .95), 10, (1, .6, .3), .1)
        area('moon', (-3, -2, 3), (0, 0, 1), 150, (.45, .6, 1), 3)
        if name == 'int_back': cam((.0, -1.2, 1.34), (-.05, 5, .78), 22)
        elif name == 'cu_leo': cam((.05, .62, 1.13), (-.38, 0, 1.05), 26, 2.8)
        else: cam((-.05, .62, 1.13), (.38, 0, 1.05), 26, 2.8)
elif name in ('pedals', 'pedals_mat'):
    w = bpy.data.worlds.new('w'); sc.world = w; nt, N, L = kit.nodes(w); bg = N.new('ShaderNodeBackground'); o = N.new('ShaderNodeOutputWorld')
    bg.inputs['Color'].default_value = (.01, .012, .02, 1); L.new(bg.outputs[0], o.inputs[0])
    footwell('flat' if name == 'pedals' else 'bunched')
    cam((-.62, -.42, .5), (.06, .45, .26), 28, 2.4)
else:
    w = bpy.data.worlds.new('w'); sc.world = w; nt, N, L = kit.nodes(w); bg = N.new('ShaderNodeBackground'); o = N.new('ShaderNodeOutputWorld')
    bg.inputs['Color'].default_value = (.01, .012, .02, 1); L.new(bg.outputs[0], o.inputs[0])
    console(name)

sc.render.filepath = f'{OUT}/{name}.png'
bpy.ops.render.render(write_still=True)
print('WROTE', sc.render.filepath)
