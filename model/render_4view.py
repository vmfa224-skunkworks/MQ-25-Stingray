# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Gear-UP four-view (top / side / front orthographic + 3/4 perspective) of a built drone .blend (preview only, nothing saved).
Frame 100 = every arg 0: gear retracted, hose stowed. The stowed hose is hidden as DCS hides it (arg 42 < 0.04).
Run: blender -b DIR/mq25.blend -P render_4view.py -- --out DIR --png LIVERY.png"""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; g = lambda k: a[a.index(k) + 1]
out, png = g('--out').rstrip('/\\'), g('--png')
mat = bpy.data.materials['Airframe']; tex = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE'); tex.image = bpy.data.images.load(png)
sc = bpy.context.scene; sc.frame_set(100)
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.film_transparent = True
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.52, 0.62, 1)
for rot, e in (((40, -25, 30), 3.5), ((40, 25, -150), 2.0), ((180, 0, 0), 1.2)):
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy = e
    s.rotation_euler = tuple(math.radians(v) for v in rot); sc.collection.objects.link(s)
CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX'}   # 0.33: MQ-25 gear cells
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if o.name in CELLS or o.name.endswith('_collision') or 'hose' in o.name.lower(): o.hide_render = True
    print('OBJ', o.name, 'hidden' if o.hide_render else 'shown')
vis = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
pts = [o.matrix_world @ v.co for o in vis for v in o.data.vertices]
lo = Vector(tuple(min(p[k] for p in pts) for k in range(3))); hi = Vector(tuple(max(p[k] for p in pts) for k in range(3)))
C = (lo + hi) / 2; ext = hi - lo; print('EXTENT', tuple(round(v, 2) for v in ext))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
R = max(ext) * 3
def shot(tag, d, ortho):
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    cam.data.ortho_scale = max(ext) * 1.08; cam.data.lens = 50; cam.data.clip_end = R * 4
    cam.location = C + Vector(d).normalized() * R
    cam.rotation_euler = (0, 0, math.radians(-90)) if tag == 'top' else (C - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if not ortho: cam.location = C + Vector(d).normalized() * max(ext) * 2.0
    sc.render.filepath = f'{out}/mq25_4v_{tag}.png'; bpy.ops.render.render(write_still=True); print('RENDER', sc.render.filepath)
shot('top', (0, 0, 1), True)            # nose up the page
shot('side', (0, 1, 0), True)             # port side
shot('front', (1, 0, 0), True)
shot('persp', (0.7, 1.0, 0.45), False)
