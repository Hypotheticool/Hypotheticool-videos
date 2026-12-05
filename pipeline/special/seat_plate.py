"""Pick-a-scenario: your plane is going down, pick a seat (first class, over the wing, the back, an exit row). One Cycles still per plate
(seat_anim.py animates in 2D: shakes, emergency-light flicker, smoke, the seat-map diagrams, the 4-option grid).
Reuses the generic unbranded twin-jet cabin + exterior from jet_plate.py (exec'd up to its render section; quake_plate helpers).
python3 seat_plate.py <plate> [res_scale] -> seat/plates/<plate>.png (+ .txt with projected 2D points)
Plates: hook (extreme close-up: Leo scared, masks down, red emergency light), aisle (wide down the aisle, masks down, cast bracing),
dive (exterior: the jet nose-down over the clouds at sunset), first (first class at the front: wide leather seats, bulkhead, Kai),
wing (exterior from above-behind on the wing + over-wing window row), back (the last row from the rear galley, Leo + Mia),
exit (the over-wing exit door with its EXIT sign, Nora in the window seat beside it), exit_empty (the same exit-row window seat, empty)"""
import sys, os, math, random
JP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jet_plate.py')
_real = sys.argv[1]; sys.argv[1] = '__none__'        # run jet_plate's set-up only (no jet plate matches '__none__')
src = open(JP).read().split('\nif PTS:')[0]
exec(compile(src, JP, 'exec'))
name = PLATE = _real; sys.argv[1] = _real
OUT = '/home/claude/b3d/seat/plates'; os.makedirs(OUT, exist_ok=True)
PTS.clear(); c = None

def emergency(k=1.0):
    """red-orange emergency/alarm light + cold fill: the 'going down' look"""
    area('alarm', (-1.0, rowy(CAST_ROW - 1.6), 1.9), (1.0, rowy(CAST_ROW), .9), 700 * k, (1, .2, .08), 1.0)
    area('cold', (0, rowy(CAST_ROW - 4), 1.8), (0, rowy(CAST_ROW + 3), 1), 40, (.45, .6, 1), 3.0)
def first_class(rows=(0, 1)):
    """2+2 wide leather seats in the first rows + the front bulkhead with the cockpit door"""
    lea = M('leather', (.28, .05, .05), .38, 0, .3); fr = M('fcframe', (.25, .25, .27), .35, .7)
    for r in rows:
        yy = rowy(r) - .1
        for side in (-1, 1):
            for sx in (.68, 1.32):
                x = side * sx
                box('fcush', (x, yy, .45), (.58, .56, .14), lea, .05)
                box('fback', (x, yy + .3, .82), (.58, .13, .72), lea, .05, rot=(R(-10), 0, 0))
                box('fhead', (x, yy + .26, 1.13), (.42, .1, .18), lea, .05, rot=(R(-10), 0, 0))
                for dx in (-.32, .32): box('farm', (x + dx, yy + .02, .62), (.09, .54, .09), fr, .03)
    wallm = M('bulk', (.78, .78, .8), .45)
    yb = rowy(rows[0]) - 1.0
    box('bulkhead', (0, yb, 1.2), (3.8, .08, 2.6), wallm, .01)
    box('cockpitdoor', (0, yb + .05, 1.0), (.75, .04, 1.95), M('door', (.6, .62, .65), .35, .3), .02)
    box('doorwin', (0, yb + .08, 1.55), (.14, .02, .14), M('peep', (.02, .02, .03), .1), .01)
    point('galley', (0, yb + .5, 2.0), 30, (1, .8, .6), .3)
def rear_wall(r_last):
    yb = rowy(r_last) + 1.05
    box('galleywall', (0, yb, 1.2), (3.8, .08, 2.6), M('gw', (.7, .71, .74), .45), .01)
    for k in range(3): box('cart', (-.9 + k * .9, yb - .2, .55), (.4, .3, 1.0), M('cartm', (.55, .56, .6), .3, .8), .02)
def exit_door(r):
    """over-wing exit hatch on the LEFT wall at row r: grey door panel, red handle, lit EXIT sign above"""
    yy = rowy(r) + .1; ang = math.acos(min(1, (1.0 - CZ) / CR)); xx = -(CR * math.sin(ang) - .09)
    box('exitdoor', (xx, yy, .98), (.06, .62, 1.05), M('exitp', (.82, .83, .85), .45), .05, rot=(0, R(-8), 0))
    box('exitwin', (xx + .03, yy, 1.12), (.02, .3, .38), sky_mat('exwin', k=3.0), .06, rot=(0, R(-8), 0))
    box('handle', (xx + .06, yy, .82), (.05, .26, .06), M('red', (.75, .04, .03), .35), .02)
    box('handlecup', (xx + .045, yy, .82), (.02, .32, .12), M('hcup', (.15, .15, .16), .4), .02)
    sg = box('exitsign', (xx + .25, yy, 1.62), (.03, .36, .13), M('signb', (.05, .05, .05), .4), .01)
    bpy.ops.object.text_add(location=(xx + .27, yy, 1.62)); t = bpy.context.object; t.data.body = 'EXIT'
    t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = .11; t.data.extrude = .004
    t.rotation_euler = (R(90), 0, R(90)); t.data.materials.append(kit.mat_emit('exitred', (1, .08, .05), 25))
    point('exitglow', (xx + .4, yy, 1.62), 6, (1, .1, .06), .1)
    PTS['exit'] = (xx + .05, yy, 1.0); PTS['sign'] = (xx + .27, yy, 1.62)
    return yy

if PLATE in ('hook', 'aisle'):
    cabin(masks=True)
    emergency(1.3 if PLATE == 'hook' else 1.0)
    BR = {'arm_l': (-60, 0, 40), 'arm_r': (-60, 0, -40)}    # arms up, bracing
    UP = {'arm_l': (0, -150, 0), 'arm_r': (0, 150, 0)}       # hands thrown up in panic
    cs = cast_seated(('worried', 'scared', 'scared'), (BR, UP if PLATE == 'hook' else {'arm_l': (-100, 0, 30), 'arm_r': (-100, 0, -30)}, BR))
    if PLATE == 'hook':
        c = cam((1.12, rowy(CAST_ROW - 1.45), 1.3), (1.04, rowy(CAST_ROW), 1.12), 40, 2.2)
    else:
        c = cam((0.05, rowy(CAST_ROW - 3.2), 1.7), (.8, rowy(CAST_ROW + 1.0), .95), 24, 5.6)
elif PLATE == 'dive':
    kit.sky(sun_elevation=1.5, sun_rotation=250, strength=.35, sun_lamp_energy=5.0)
    cloud_deck(-70); j = jet(); j.rotation_euler = (R(-10), R(-17), R(-18))   # nose down ~17 degrees (nose = -X), banking
    bpy.context.view_layer.update()
    PTS['jet'] = tuple(j.matrix_world @ Vector((0, 0, 0))); PTS['nose'] = tuple(j.matrix_world @ Vector((-17, 0, 0)))
    PTS['eng'] = tuple(j.matrix_world @ Vector((4.5, -5.6, -1.85))); PTS['tail'] = tuple(j.matrix_world @ Vector((22, 0, 4)))
    c = cam((-12, -44, 4), (-2.0, 0, -1.5), 30); c.data.clip_end = 200000
elif PLATE == 'wing':
    kit.sky(sun_elevation=2, sun_rotation=240, strength=.4, sun_lamp_energy=5.0)
    cloud_deck(-70); j = jet(); j.rotation_euler = (0, R(2), R(15))
    bpy.context.view_layer.update()
    PTS['wing'] = tuple(j.matrix_world @ Vector((6.0, -7.0, -.8))); PTS['front'] = tuple(j.matrix_world @ Vector((-11, 0, 1)))
    PTS['back'] = tuple(j.matrix_world @ Vector((13, 0, 1))); PTS['mid'] = tuple(j.matrix_world @ Vector((2.5, 0, 1.2)))
    c = cam((28, -30, 16), (1.0, -2.5, -1.0), 32); c.data.clip_end = 200000
elif PLATE == 'first':
    cabin(rows=7, skip={(0, -1), (0, 1), (1, -1), (1, 1)}, masks=False)
    first_class()
    area('warm', (2.0, rowy(1), 1.4), (0, rowy(0), .8), 240, (1, .55, .3), 2.5)
    emergency(.8)
    root, parts = seated('kai', (.68, rowy(0) - .12, .32), 0, 1.12, 'scared', {'arm_l': (-60, 0, 40), 'arm_r': (-60, 0, -40)})
    PTS['kai'] = (.68, rowy(0) - .12, 1.2)
    c = cam((-.55, rowy(-.95), 1.55), (.75, rowy(.6), .9), 20, 4.0)
elif PLATE == 'back':
    RL = 8
    cabin(rows=RL + 1, masks=True)
    rear_wall(RL)
    emergency(.9)
    for who, sx, ex in (('leo', SEATX[1], 'scared'), ('mia', SEATX[2], 'worried')):
        root, parts = seated(who, (sx, rowy(RL) - .02, .3), 0, 1.08, ex, {'arm_l': (-60, 0, 40), 'arm_r': (-60, 0, -40)})
        PTS[who] = (sx, rowy(RL) - .02, 1.15)
    area('galleyl', (0, rowy(RL) + .7, 2.0), (1, rowy(RL), .8), 120, (1, .78, .55), 1.5)
    c = cam((-.15, rowy(RL - 2.6), 1.45), (1.05, rowy(RL), .95), 26, 4.0)
elif PLATE in ('exit', 'exit_empty'):
    ER = 4
    cabin(rows=8, skip={(ER, -1), (ER - 1, -1)}, masks=(PLATE == 'exit'))
    yy = exit_door(ER)
    sun_side() if PLATE == 'exit_empty' else emergency(1.0)
    seat(-SEATX[2] + .05, rowy(ER), fabric('seatc2', (.06, .12, .26)), M('seatf2', (.3, .31, .33), .35, .6))
    seat(-SEATX[1], rowy(ER), bpy.data.materials['seatc2'], bpy.data.materials['seatf2'])
    seat(-SEATX[0], rowy(ER), bpy.data.materials['seatc2'], bpy.data.materials['seatf2'])
    if PLATE == 'exit':
        root, parts = seated('nora', (-SEATX[2] + .05, rowy(ER) - .02, .3), 0, 1.08, 'worried', {'arm_l': (-110, 0, -20)})
        PTS['nora'] = (-SEATX[2] + .05, rowy(ER), 1.15)
    PTS['seat'] = (-SEATX[2] + .05, rowy(ER), .75)
    c = cam((.55, rowy(ER - 1.35), 1.3), (-1.3, rowy(ER) + .2, 1.0), 20, 4.0)

if PTS:
    bpy.context.view_layer.update()
    with open(f'{OUT}/{PLATE}.txt', 'w') as f:
        for k, p in PTS.items(): f.write(f'{k} {proj(c, p)[0]} {proj(c, p)[1]}\n')
sc.render.filepath = f'{OUT}/{PLATE}.png'; bpy.ops.render.render(write_still=True); print('ok', PLATE)
