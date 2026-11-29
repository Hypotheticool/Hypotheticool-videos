"""WYR: swim with a great white shark or a hippo? One Cycles still per plate (animated in 2D by hippo_anim.py).
python3 hippo_plate.py <plate> [res_scale]  -> hippo/plates/<plate>.png
River plates (kit.hippo, murky green-brown water): lunge (HOOK: hippo underwater, jaws thrown wide, toward camera),
  walk (galloping along the riverbed, side view), surface (only eyes/ears/nostrils above a golden-hour river),
  canoe (a canoe gliding past a half-hidden hippo, backlit), burst (hippo erupting from the water, mouth open, beside the canoe)
Ocean plates (kit.great_white, clear blue water): shark_side (cruising, 3/4 view), shark_front (head-on, jaws open),
  shark_below (looking up from below: a swimmer at the bright surface, the shark rising underneath)"""
import sys, math, os
sys.path.insert(0, '/home/claude/b3d')
import bpy, kit
from mathutils import Vector
name = sys.argv[1]; S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.75
OUT = '/home/claude/b3d/hippo/plates'; os.makedirs(OUT, exist_ok=True)
W, H = int(1080 * S), int(1920 * S)
sc = kit.reset(res=(W, H), samples=int(os.environ.get('SAMPLES', 40)))
sc.cycles.adaptive_threshold = 0.03; sc.cycles.max_bounces = 5; sc.cycles.transmission_bounces = 4

def sea_world(top=(.12, .42, .5), bottom=(.0, .02, .035), strength=1.0):
    """underwater ambient: bright toward the surface, near-black below (gradient on the view direction's Z)"""
    w = bpy.data.worlds.new('sea'); sc.world = w; nt, N, L = kit.nodes(w)
    o = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .35; mr.inputs['From Max'].default_value = .9
    L.new(sep.outputs['Z'], mr.inputs[0]); mx = N.new('ShaderNodeMixRGB'); L.new(mr.outputs[0], mx.inputs['Fac'])
    mx.inputs[1].default_value = (*bottom, 1); mx.inputs[2].default_value = (*top, 1); L.new(mx.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength; L.new(bg.outputs[0], o.inputs['Surface'])

def water_volume(loc, size, density=.012, color=(.35, .75, .8), absorb=(.1, .45, .5)):
    bpy.ops.mesh.primitive_cube_add(location=loc); v = bpy.context.object; v.scale = size; v.name = 'watervol'
    m = bpy.data.materials.new('wv'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); pv = N.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (*color, 1); pv.inputs['Density'].default_value = density; pv.inputs['Absorption Color'].default_value = (*absorb, 1)
    pv.inputs['Anisotropy'].default_value = .6; L.new(pv.outputs[0], o.inputs['Volume']); v.data.materials.append(m)
    sc.cycles.volume_step_rate = 6.0; sc.cycles.volume_bounces = 0; return v

def area(nm, loc, aim, energy, color=(1, 1, 1), size=4.0):
    li = bpy.data.lights.new(nm, 'AREA'); li.energy = energy; li.color = color; li.size = size
    o = kit.link(bpy.data.objects.new(nm, li)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def cam(loc, look, lens, fstop=None, focus=None):
    c, t = kit.camera(loc, look, lens=lens)
    if fstop:
        c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or (Vector(loc) - Vector(look)).length; c.data.dof.aperture_fstop = fstop
    return c

def riverbed(z=0.0):
    ter = kit.terrain(size=80, height=.5, scale=5, kind='mud', seed=4, res=7); ter.location = (0, 0, z - .1); return ter

def place(obj, loc, yaw=0.0, pitch=0.0, roll=0.0):
    obj.location = loc; obj.rotation_euler = (math.radians(roll), math.radians(pitch), math.radians(yaw))

def river_surface(z=0.0, wind=2.5):
    """slow river: dark, glossy, gently rippled (bump only), reflecting the golden sky"""
    bpy.ops.mesh.primitive_plane_add(size=400); w = bpy.context.object; w.location = (0, 0, z)
    m = bpy.data.materials.new('river'); nt, N, L = kit.nodes(m); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (.025, .035, .018, 1); b.inputs['Roughness'].default_value = .04; b.inputs['IOR'].default_value = 1.333
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .9; nz.inputs['Detail'].default_value = 4
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 3, 1); L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], nz.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25 * wind / 2.5; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    L.new(b.outputs[0], o.inputs[0]); w.data.materials.append(m); return w

def bank(y=40, x=0, kind='grass'):
    t = kit.terrain(size=160, height=5, scale=3, kind=kind, seed=9, res=7); t.location = (x, y + 70, -1.0); return t

def canoe(loc, yaw=0.0, col=(.2, .42, .3)):
    k = kit.mat_principled('canoe', col, .35, coat=.5)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24); c = bpy.context.object; c.scale = (2.6, .42, .28); c.location = loc
    c.rotation_euler = (0, 0, math.radians(yaw)); c.data.materials.append(k); kit.smooth(c, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24); i = bpy.context.object; i.scale = (2.45, .36, .2); i.location = (loc[0], loc[1], loc[2] + .1)
    i.rotation_euler = c.rotation_euler; i.data.materials.append(kit.mat_principled('canoe_in', (.05, .06, .05), .6))
    return c

def paddler(loc, yaw=0.0, arms='paddle'):
    """a generic backlit paddler (illustration, not a likeness): dark clothes, hat, holding a paddle"""
    kit.CAST['guide'] = dict(hair='beanie', hair_c=(.25, .2, .12), shirt=(.25, .28, .2), stripe=None, pants=(.12, .12, .1), voice='am_puck')
    root, parts = kit.character('guide', loc=loc, height=1.1)
    parts['face_mat'].node_tree.nodes['expr'].outputs[0].default_value = kit.EXPRS.index('scared' if arms == 'up' else 'neutral')
    if arms == 'up':
        parts['arm_l'].rotation_euler = (0, math.radians(-150), 0); parts['arm_r'].rotation_euler = (0, math.radians(145), 0)
    else:
        parts['arm_l'].rotation_euler = (math.radians(-70), math.radians(-20), 0); parts['arm_r'].rotation_euler = (math.radians(-60), math.radians(25), 0)
    root.rotation_euler = (0, 0, math.radians(yaw))
    pm = kit.mat_principled('paddle', (.4, .28, .15), .6)
    bpy.ops.mesh.primitive_cylinder_add(radius=.025, depth=1.6); p = bpy.context.object; p.parent = root; p.location = (.35, -.3, .75)
    p.rotation_euler = (math.radians(70), 0, math.radians(20)); p.data.materials.append(pm)
    return root

RIVER_TOP, RIVER_BOT = (.06, .11, .045), (.004, .008, .003)      # murky green-brown river water

# ------------------------------------------------------------------ plates
if name == 'lunge':      # HOOK: underwater, hippo jaws thrown wide, 3/4 view so the whole head and body read
    sea_world(RIVER_TOP, RIVER_BOT, .8); riverbed(0)
    hp, info = kit.hippo(gape_deg=100, head_up=42, stride=.6); place(hp, (0, 0, .15), yaw=-38)
    kit.sun_lamp((.25, .2, 1), 1.3, (1, .95, .75)); area('fill', (3.5, -5, 3), (1.6, -1.2, 1.6), 700, (.7, .85, .5), 5)
    area('rim', (-3, 4, 4), (0, 0, 1.5), 1400, (.9, .8, .5), 6)
    area('mouth', (3.2, -3.6, 2.4), (1.9, -1.4, 1.9), 420, (1, .85, .6), 2)
    water_volume((0, 0, 2), (40, 40, 6), .08, (.06, .1, .04), (.15, .25, .07))
    cam((3.9, -5.6, .9), (1.2, -.9, 1.55), 24, 4.5)

elif name == 'walk':     # galloping along the riverbed, side view, bubbles added in 2D
    sea_world(RIVER_TOP, RIVER_BOT, 1.0); riverbed(0)
    hp, info = kit.hippo(stride=.9, head_up=-6); place(hp, (0, 0, .2), yaw=8, pitch=-6)
    kit.sun_lamp((.1, .3, 1), 2.2, (1, .95, .75)); area('fill', (0, -8, 2), (0, 0, 1), 900, (.6, .8, .5), 8)
    water_volume((0, 0, 2), (40, 40, 6), .08, (.12, .19, .08), (.15, .25, .07))
    cam((.9, -7.0, 1.2), (.5, 0, 1.05), 24)

elif name in ('surface', 'canoe', 'burst'):
    kit.sky(sun_elevation=7, sun_rotation=250, strength=.12, sun_lamp_energy=3.4)
    river_surface(0, 2.0); bank(30, 0)
    if name == 'surface':      # only eyes, ears and nostrils above the water
        hp, info = kit.hippo(head_up=6); place(hp, (0, 0, -1.8), yaw=-75, pitch=-12)
        h2, _ = kit.hippo(name='hippo2', head_up=0); place(h2, (-4.5, 7, -1.75), yaw=-20)
        cam((1.0, -4.6, .3), (.3, -1.6, .25), 40, 2.8)
    elif name == 'canoe':      # canoe gliding past; the hippo's head just breaking the surface behind it
        canoe((0, 2.0, .12), yaw=8); paddler((-.4, 2.0, -.15), yaw=-90)
        hp, info = kit.hippo(head_up=8); place(hp, (2.4, 5.0, -1.55), yaw=-150)
        cam((2.6, -4.6, 1.7), (1.1, 3.0, .3), 30)
    else:                      # the hippo explodes up beside the canoe, jaws open
        canoe((1.7, 1.4, .1), yaw=-15); paddler((1.5, 1.45, -.15), yaw=-60, arms='up')
        hp, info = kit.hippo(gape_deg=88, head_up=50); place(hp, (-2.4, 3.0, -1.25), yaw=-12, pitch=-28)
        cam((-.2, -4.2, .5), (-.3, 2.2, 1.3), 24)

elif name in ('shark_side', 'shark_front', 'shark_below'):
    sea_world((.12, .45, .62), (.0, .02, .05), 1.0)
    if name == 'shark_side':
        sk, info = kit.great_white(5.0, gape_deg=4); place(sk, (0, 0, 0), yaw=-28, roll=-6, pitch=-4)
        kit.sun_lamp((.2, .3, 1), 4.5, (.9, 1, 1)); area('under', (0, -6, -6), (0, 0, 0), 1500, (.3, .6, .8), 10)
        water_volume((0, 0, 0), (60, 60, 30), .014, (.35, .7, .85), (.1, .4, .6))
        cam((-.8, -10.5, .6), (-.2, 0, -.1), 30)
    elif name == 'shark_front':
        sk, info = kit.great_white(5.0, gape_deg=30); place(sk, (0, 0, 0), yaw=-100, pitch=6)
        kit.sun_lamp((.2, .3, 1), 4.5, (.9, 1, 1)); area('fill', (1, -6, 1), (0, -1.5, 0), 900, (.5, .8, .9), 4)
        water_volume((0, 0, 0), (60, 60, 30), .014, (.35, .7, .85), (.1, .4, .6))
        cam((.6, -7.2, -.7), (-.15, -1.8, .1), 30, 3.2)
    else:                      # looking up: a swimmer at the bright surface, the shark rising beneath
        sea_world((.12, .42, .56), (.0, .015, .04), .6)
        kit.CAST['swimmer'] = dict(hair='bob', hair_c=(.1, .07, .05), shirt=(.05, .05, .06), stripe=None, pants=(.05, .05, .06), voice='am_puck')
        sw, sp = kit.character('swimmer', loc=(0, 0, -.35), height=1.7)
        sp['arm_l'].rotation_euler = (0, math.radians(-100), 0); sp['arm_r'].rotation_euler = (0, math.radians(100), 0)
        sp['leg_l'].rotation_euler = (0, math.radians(-15), 0); sp['leg_r'].rotation_euler = (0, math.radians(15), 0)
        sw.rotation_euler = (math.radians(-90), 0, math.radians(20))
        sk, info = kit.great_white(5.0, gape_deg=0); place(sk, (-1.2, .6, -4.2), yaw=60, pitch=-30)
        kit.sun_lamp((.1, .2, 1), 3.0, (1, 1, .95))
        water_volume((0, 0, -15), (60, 60, 14.9), .01, (.2, .5, .65), (.1, .4, .6))
        cam((.9, -1.2, -9.5), (.1, .2, 0), 26)

sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('ok', name)
