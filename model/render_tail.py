# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Tail close-ups, port and starboard (owner 12-16: "Let me see the port and starboard side view of the tail art?").
Run: blender -b DIR/mq25.blend -P render_tail.py -- --out DIR --png LIVERY.png"""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; g = lambda k: a[a.index(k) + 1]
out, png = g('--out').rstrip('/\\'), g('--png')
mat = bpy.data.materials['Airframe']; tex = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE'); tex.image = bpy.data.images.load(png)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.frame_set(200)
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.52, 0.62, 1)
for rot in ((40, -25, 30), (40, 25, -150)):            # two suns so both sides are lit
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy = 3.0
    s.rotation_euler = tuple(math.radians(v) for v in rot); sc.collection.objects.link(s)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = 50; sc.collection.objects.link(cam); sc.camera = cam
for o in bpy.data.objects:
    if o.type == 'MESH' and (o.name in {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX'} or o.name.endswith('_collision')): o.hide_render = True
T = Vector((-6.55, 0, 0.75))
for vn, d in (('tail_port', (0.15, 1, 0.0)), ('tail_starboard', (0.15, -1, 0.0)), ('tail_port_low', (0.2, 1, -0.45)), ('tail_starboard_low', (0.2, -1, -0.45))):
    cam.location = T + Vector(d).normalized() * 7.5
    cam.rotation_euler = (T - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/mq25_{vn}.png'; bpy.ops.render.render(write_still=True); print('RENDER', sc.render.filepath)
