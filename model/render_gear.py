# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Gear + cockpit check renders: gear DOWN (frame 200) and UP (frame 100). blender -b kc135.blend -P render_gear.py -- --out DIR"""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[a.index('--out') + 1].rstrip('/\\')
sc = bpy.context.scene
for o in bpy.data.objects:
    if o.name.startswith(('COCKPIT', 'FUSELAGE', 'TAIL_', 'WING_', 'ENGINE_', 'FIN_', 'STABIL')): o.hide_render = True
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = 1200, 800
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.52, 0.64, 1)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4
sun.rotation_euler = (math.radians(35), math.radians(-20), math.radians(40)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def shot(tag, pos, tgt, lens=35):
    cam.location = pos; cam.data.lens = lens; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUT}/gear_{tag}.png'; bpy.ops.render.render(write_still=True); print('RENDER', tag)
for f, st in ((200, 'down'), (100, 'up')):
    sc.frame_set(f)
    shot(f'main_{st}', Vector((4, -12, -5)), Vector((-2.3, 0, -1.8)))
    shot(f'nose_{st}', Vector((16, -8, -3.5)), Vector((11.6, 0, -2.2)))
sc.frame_set(100)
shot('cockpit', Vector((19.5, -4.0, 1.4)), Vector((14.5, 0, 0.6)), 40)
