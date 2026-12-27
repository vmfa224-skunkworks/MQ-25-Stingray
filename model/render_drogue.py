# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Drogue-TRAILED views (gear up): top / port side / rear orthographic, rear 3/4, and receiver-pilot eye views.
Gear and swing args at 0 (frame 100); arg 42 (hose + basket) = 1.0 fully trailed, arg 72 = 1 (store lamp amber = ready).
Pilot eye = Hornet-ish: probe on the right, eye ~0.9 m left of / 0.5 m above the probe tip. Preview only, nothing saved.
Run: blender -b DIR/mq25.blend -P render_drogue.py -- --out DIR --png LIVERY.png"""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; g = lambda k: a[a.index(k) + 1]
out, png = g('--out').rstrip('/\\'), g('--png')
mat = bpy.data.materials['Airframe']; tex = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE'); tex.image = bpy.data.images.load(png)
sc = bpy.context.scene; sc.frame_set(100)
# freeze arg 42 / 72 actions at their arg-1 pose (frame 200), then drop the animation so the scene frame cannot move them
for o in bpy.data.objects:
    ad = o.animation_data
    if not (ad and ad.action and ad.action.name.split('_')[0] in ('42', '72')): continue
    vals = [(fc.data_path, fc.array_index, fc.evaluate(200)) for fc in ad.action.fcurves]
    o.animation_data_clear()
    for p, i, v in vals:
        prop = getattr(o, p)
        if hasattr(prop, '__setitem__') and not isinstance(prop, (bool, int, float)): prop[i] = v
        else: setattr(o, p, bool(v) if isinstance(prop, bool) else v)
    if 'VISIBLE' in o.keys() and not o['VISIBLE']:            # EDM visibility node: hidden at this arg -> hide it and its children
        for c in [o] + list(o.children_recursive): c.hide_render = True
    print('POSE', o.name, [(p, i, round(v, 3)) for p, i, v in vals][:4])
bpy.context.view_layer.update()
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.film_transparent = True
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.52, 0.62, 1)
for rot, e in (((40, -25, 30), 3.5), ((40, 25, -150), 2.0), ((180, 0, 0), 1.2)):
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy = e
    s.rotation_euler = tuple(math.radians(v) for v in rot); sc.collection.objects.link(s)
CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX'}   # 0.33: MQ-25 gear cells
for o in bpy.data.objects:
    if o.type == 'MESH' and (o.name in CELLS or o.name.endswith('_collision')): o.hide_render = True
vis = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
pts = [o.matrix_world @ v.co for o in vis for v in o.data.vertices]
lo = Vector(tuple(min(p[k] for p in pts) for k in range(3))); hi = Vector(tuple(max(p[k] for p in pts) for k in range(3)))
C = (lo + hi) / 2; ext = hi - lo; print('EXTENT', tuple(round(v, 2) for v in ext))
B = bpy.data.objects['Drogue1'].matrix_world.translation.copy(); print('BASKET', tuple(round(v, 2) for v in B))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
R = max(ext) * 3
def render(tag):
    sc.render.filepath = f'{out}/mq25_dg_{tag}.png'; bpy.ops.render.render(write_still=True); print('RENDER', sc.render.filepath)
def ortho(tag, d):
    asp = sc.render.resolution_x / sc.render.resolution_y
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = (max(ext.y, ext.x * asp) if tag == 'top' else max(ext)) * 1.06; cam.data.clip_end = R * 4
    cam.location = C + Vector(d).normalized() * R
    cam.rotation_euler = (0, 0, math.radians(-90)) if tag == 'top' else (C - cam.location).to_track_quat('-Z', 'Y').to_euler()
    render(tag)
def persp(tag, loc, tgt, lens, sky=False):
    sc.render.film_transparent = not sky
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.clip_start = 0.05; cam.data.clip_end = 2000
    cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    render(tag)
ortho('top', (0, 0, 1)); ortho('side', (0, 1, 0)); ortho('rear', (-1, 0, 0))
persp('rear34', C + Vector((-1.0, 0.75, 0.35)).normalized() * max(ext) * 2.0, C, 50)
# receiver pilot eye (Blender +X fwd, +Y left, +Z up): probe tip in the basket = contact; ~5 m further aft = pre-contact
for tag, aft in (('pilot_precontact', 8.0), ('pilot_contact', 3.0)):
    eye = B + Vector((-aft, 0.9, 0.5))
    persp(tag, eye, B + Vector((6.0, 0.0, 1.2)), 22, sky=True)      # ~78 deg wide, looking up the hose at the tanker
