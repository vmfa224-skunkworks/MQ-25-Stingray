# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""0.35 drogue review renders (backface culling ON like DCS; was render_drogue34.py) (owner 12-19: basket detail, hose through the basket, hose take-up). Poses the model at given
DCS args by evaluating every '<arg>_...' action at frame 100 + 100*value (exporter: arg = frame/100 - 1), honours EDM
VISIBLE keys (hidden object + children), then renders receiver-eye, close-up, swing and reel views. Nothing saved.
Run: blender -b DIR/mq25.blend -P render_drogue34.py -- --out DIR --png LIVERY.png"""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; g = lambda k: a[a.index(k) + 1]
out, png = g('--out').rstrip('/\\'), g('--png')
mat = bpy.data.materials['Airframe']; tex = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE'); tex.image = bpy.data.images.load(png)
sc = bpy.context.scene
ACT = {}
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and ad.action:
        try: ACT[o.name] = (int(ad.action.name.split('_')[0]), [(fc.data_path, fc.array_index, fc) for fc in ad.action.fcurves])
        except ValueError: pass
for o in list(ACT): bpy.data.objects[o].animation_data.action = None
def pose(args):
    for o in bpy.data.objects: o.hide_render = o.get('_hid', False)
    hidden = []
    for name, (arg, fcs) in ACT.items():
        o = bpy.data.objects[name]; f = 100 + 100 * args.get(arg, 0.0)
        for p, i, fc in fcs:
            v = fc.evaluate(f)
            if p == 'VISIBLE':
                if v < 0.5: hidden.append(o)
                continue
            prop = getattr(o, p)
            if hasattr(prop, '__setitem__'): prop[i] = v
            else: setattr(o, p, v)
    for o in hidden:
        for c in [o] + list(o.children_recursive): c.hide_render = True
    bpy.context.view_layer.update()
CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX'}
for o in bpy.data.objects:
    if o.type == 'MESH' and (o.name in CELLS or o.name.endswith('_collision')): o['_hid'] = True
GEAR_UP = {0: 0.0, 3: 0.0, 5: 0.0, 72: 1.0}
for m in bpy.data.materials:      # 0.35: DCS culls back faces - so must the review renders (0.34 renders hid an inside-out coupling)
    m.use_backface_culling = True
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = 1400, 900
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.52, 0.66, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
for rot, e in (((40, -25, 30), 3.5), ((40, 25, -150), 2.0), ((180, 0, 0), 1.0)):
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy = e
    s.rotation_euler = tuple(math.radians(v) for v in rot); sc.collection.objects.link(s)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.02; cam.data.clip_end = 3000
def shot(tag, args, loc, tgt, lens):
    pose({**GEAR_UP, **args})
    D = bpy.data.objects['Drogue1'].matrix_world.translation.copy()
    L = loc(D) if callable(loc) else Vector(loc); T = tgt(D) if callable(tgt) else Vector(tgt)
    cam.data.lens = lens; cam.location = L; cam.rotation_euler = (T - L).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/mq25_v35_{tag}.png'; bpy.ops.render.render(write_still=True)
    print('RENDER', tag, 'Drogue1', tuple(round(v, 3) for v in D), 'args', args)
# receiver eye (Hornet-ish: probe right, eye 0.9 m left / 0.5 m above the probe tip); Blender +X fwd, +Y left, +Z up
eye = lambda aft: (lambda D: D + Vector((-aft, 0.9, 0.5)))
up_hose = lambda D: D + Vector((6.0, 0.0, 1.2))
shot('pilot_precontact_42-1.00', {42: 1.0}, eye(8.0), up_hose, 22)
shot('pilot_contact_42-0.93', {42: 0.93}, eye(2.2), up_hose, 22)
# 0.35 alignment check: camera ON the basket axis, 3 m behind, at several poses (everything must be concentric)
def on_axis(tag, args, back=3.0, lens=50):
    pose({**GEAR_UP, **args}); b = bpy.data.objects['mq25_basket']; ax = (b.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    D = b.matrix_world.translation.copy(); cam.data.lens = lens; cam.location = D - ax * back
    cam.rotation_euler = ax.to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{out}/mq25_v35_{tag}.png'
    bpy.ops.render.render(write_still=True); print('RENDER', tag, args)
on_axis('axis_42-1.00', {42: 1.0}); on_axis('axis_42-0.93', {42: 0.93}); on_axis('axis_43+1_44-1_42-0.90', {42: 0.9, 43: 1, 44: -1})
on_axis('axis_43-1_44+1_42-0.90', {42: 0.9, 43: -1, 44: 1}); on_axis('axis_close_42-1.00', {42: 1.0}, back=1.2, lens=35)
# owner's 0.20 screenshot angle: a little below and left of the basket, ~9 m back
shot('owner_view_precontact_42-1.00', {42: 1.0}, lambda D: D + Vector((-9.0, 0.8, -0.9)), lambda D: D + Vector((2.0, -0.2, 0.35)), 30)
shot('owner_view_contact_42-0.93', {42: 0.93}, lambda D: D + Vector((-5.0, 0.6, -0.8)), lambda D: D + Vector((2.0, -0.2, 0.4)), 30)
# basket close-ups: from behind / below-left (owner's screenshot angle) and the side
shot('basket_rear_42-1.00', {42: 1.0}, lambda D: D + Vector((-2.6, 0.9, -0.6)), lambda D: D + Vector((0.2, 0, 0)), 35)
shot('basket_rear_42-0.93', {42: 0.93}, lambda D: D + Vector((-2.6, 0.9, -0.6)), lambda D: D + Vector((0.2, 0, 0)), 35)
shot('basket_side_42-1.00', {42: 1.0}, lambda D: D + Vector((0.2, 2.4, 0.15)), lambda D: D + Vector((0.2, 0, 0)), 50)
# swing extremes (43 pitch, 44 yaw at +-1), hose + basket from the rear quarter
for s43, s44 in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
    shot(f'swing_43{s43:+d}_44{s44:+d}_42-0.80', {42: 0.8, 43: s43, 44: s44}, lambda D: D + Vector((-3.0, 1.4, 0.6)), lambda D: D + Vector((0.6, 0, 0)), 35)
# reel: store tail + hose, side view, as the receiver pushes the hose in (42 = 1.0 -> 0.8) and at the stowed end
store = bpy.data.objects['REFUEL_DROGUE'].matrix_world.translation.copy() if 'REFUEL_DROGUE' in bpy.data.objects else Vector((-1.8, 3.5, -0.84))
for v in (1.0, 0.93, 0.86, 0.8, 0.05):
    shot(f'reel_store_42-{v:.2f}', {42: v}, store + Vector((-1.3, 2.6, -0.45)), store + Vector((-0.7, 0, -0.08)), 35)
shot('trail_side_42-1.00', {42: 1.0}, store + Vector((-7.5, 16.0, -1.0)), store + Vector((-7.5, 0, -0.6)), 35)
shot('trail_side_42-0.85', {42: 0.85}, store + Vector((-7.5, 16.0, -1.0)), store + Vector((-7.5, 0, -0.6)), 35)
