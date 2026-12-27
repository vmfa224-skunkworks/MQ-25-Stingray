# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 0.23 retractable undercarriage (owner 12-16: "a retractable under carriage"). Run after add_drogue.py:
  blender -b DIR/mq25.blend -P add_gear.py -- --out DIR
DCS gear args, checked on ED's F/A-18C model (2026-12-16): 0 = nose, 3 = right main, 5 = left main; 1 = DOWN, 0 = UP.
ED exporter: frame f -> arg f/100 - 1, so keys at frame 100 (arg 0) = retracted, frame 200 (arg 1) = down.
Nose folds aft (+90 deg about the lateral axis) into the nose; mains fold inward under the fuselage, each ending
roughly level at the strut-top height. Hinge = strut top from build_mq25.undercarriage."""
import sys, math, bpy
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]; out = args[args.index('--out') + 1].rstrip('/\\')
LEGS = {  # side: (arg, hinge, axis, retracted angle)
    'N': (0, Vector((4.65 - .16, 0, -.29)), 1, None),
    'R': (3, Vector((-.94 - .16, .48 * -1.48, -.29)), 0, None),
    'L': (5, Vector((-.94 - .16, .48 * 1.48, -.29)), 0, None),
}
def retract_angle(side, hinge):
    if side == 'N':                                                 # strut leans: fold until the wheel is LEVEL aft
        d = Vector((4.65, 0, -1.46 + .21)) - hinge                   # (90 deg left it 7 cm out of the belly, 0.23 check)
        return math.pi / 2 + math.atan2(d.x, -d.z)
    hub = Vector((-.94, 1.48 if side == 'L' else -1.48, -1.46 + .3))
    d = hub - hinge; ang = math.atan2(d.z, d.y)                     # in the Y-Z plane
    target = math.pi if side == 'L' else 0.0                        # end pointing inboard, level
    a = target - ang
    if side == 'L': a = a - 2 * math.pi if a > 0 else a              # swing down-and-in, never up through the wing
    return a
for side, (arg, hinge, axis, _) in LEGS.items():
    piv = bpy.data.objects.new(f'mq25_gearpivot_{side}', None); bpy.context.scene.collection.objects.link(piv)
    piv.location = hinge; piv.rotation_mode = 'XYZ'
    for name in (f'mq25_gear{side}', f'mq25_dark_tyre{side}'):
        ob = bpy.data.objects[name]
        for v in ob.data.vertices: v.co -= hinge                    # exporter ignores parent-inverse: move verts
        ob.parent = piv; ob.matrix_parent_inverse.identity(); ob.location = (0, 0, 0)
    a = retract_angle(side, hinge)
    up = [0, 0, 0]; up[axis] = a
    piv.animation_data_create()
    for f, rot in ((0, up), (100, up), (200, [0, 0, 0])):
        piv.rotation_euler = rot; piv.keyframe_insert(data_path='rotation_euler', frame=f)
    act = piv.animation_data.action; act.name = f'{arg}_gear_{side}'
    for c in act.fcurves:
        for kp in c.keyframe_points: kp.interpolation = 'LINEAR'
    print(f'GEAR {side}: arg {arg}, hinge {tuple(round(c, 2) for c in hinge)}, retract {math.degrees(a):.1f} deg about {"XYZ"[axis]}')
    # 0.33 (owner 12-19 "fix the mq25 model so it doesn't spam the logs"): DCS logged "No cell for property records
    # FRONT_GEAR_BOX GEAR_L GEAR_R" + "Corrupt damage model" - entry.lua (0.27) declares the three gear cells but the
    # model had only the five airframe shells. Collision shell per leg, named as the Lua cell, parented to the leg's
    # pivot so it retracts with the gear (ED's MQ-9 collision model: gear shells on the gear animation nodes).
    # Box = strut + tyre, gear DOWN, stopping ~0.1 m above the tyre bottom (z -1.46); folded it stays inside the belly.
    x0, x1, y0, y1 = {'N': (4.40, 4.90, -.15, .15), 'L': (-1.30, -.62, .62, 1.64), 'R': (-1.30, -.62, -1.64, -.62)}[side]
    z0, z1 = -1.36, -.29
    cell = {'N': 'FRONT_GEAR_BOX', 'L': 'LEFT_GEAR_BOX', 'R': 'RIGHT_GEAR_BOX'}[side]
    vs = [Vector((x, y, z)) - hinge for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    if side != 'N':   # mains are splayed: an axis box would hang 0.37 m under the belly when folded -> box along the leg
        hub = Vector((-.94, 1.48 if side == 'L' else -1.48, -1.46 + .3)); d = hub - hinge
        u = Vector((0, d.y, d.z)).normalized(); w = Vector((0, -u.z, u.y)); L = Vector((0, d.y, d.z)).length
        vs = [Vector((x - hinge.x, 0, 0)) + a * u + b * w for x in (x0, x1) for a in (-.05, L + .1) for b in (-.2, .2)]
        assert min((v + hinge).z for v in vs) > -1.40, 'gear cell box reaches the ground'
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(cell); me.from_pydata([tuple(v) for v in vs], [], fs); me.update()
    sh = bpy.data.objects.new(cell, me); bpy.context.scene.collection.objects.link(sh)
    sh.parent = piv; sh.matrix_parent_inverse.identity(); sh.location = (0, 0, 0)
    sh.display_type = 'WIRE'; sh.hide_render = True
    if hasattr(sh, 'EDMProps'): sh.EDMProps.SPECIAL_TYPE = 'COLLISION_SHELL'
    else: sh['EDMProps'] = {'SPECIAL_TYPE': 4}
    assert sh.name == cell, sh.name
    lo = [round(min((v + hinge)[k] for v in vs), 2) for k in range(3)]; hi = [round(max((v + hinge)[k] for v in vs), 2) for k in range(3)]
    print(f'GEAR CELL {cell}: collision shell on arg {arg}, gear-down box {lo}..{hi}')
if 'mq25_hook' in bpy.data.objects:   # 0.27c: the hook was ditched (owner 12-16); this only runs if build_mq25.HOOK = True
    # 0.27 arresting hook on arg 25 (ED F/A-18C: 0 = stowed, 1 = down). Modelled DOWN; stowed = swung up 20 deg about the
    # lateral axis at the shank's pivot, tucking the shank under the tail (an F/A-18-style externally stowed hook).
    HP = Vector((-5.70, 0, -0.18))
    hp = bpy.data.objects.new('mq25_hookpivot', None); bpy.context.scene.collection.objects.link(hp); hp.location = HP; hp.rotation_mode = 'XYZ'
    hk = bpy.data.objects['mq25_hook']
    for v in hk.data.vertices: v.co -= HP
    hk.parent = hp; hk.matrix_parent_inverse.identity(); hk.location = (0, 0, 0)
    hp.animation_data_create()
    for f, a in ((0, 20), (100, 20), (200, 0)):
        hp.rotation_euler = (0, math.radians(a), 0); hp.keyframe_insert(data_path='rotation_euler', frame=f)
    act = hp.animation_data.action; act.name = '25_hook'
    for c in act.fcurves:
        for kp in c.keyframe_points: kp.interpolation = 'LINEAR'
    print('HOOK: arg 25, pivot', tuple(HP), 'stowed +20 deg')
bpy.context.scene.frame_set(200)
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/mq25.blend', relative_remap=True)
print('GEAR added')
