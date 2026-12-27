# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Render a built drone .blend with a given livery PNG on the Airframe material (previews only, nothing saved).
Run: blender -b DIR/<name>.blend -P render_livery.py -- --out DIR --name NAME --png PATH --tag LIVERY"""
import sys, math, bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
g = lambda k: a[a.index(k) + 1]
out, name, png, tag = g('--out').rstrip('/\\'), g('--name'), g('--png'), g('--tag')
mat = bpy.data.materials['Airframe']
tex = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
tex.image = bpy.data.images.load(png)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 1280, 800
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.52, 0.62, 1)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4
sun.rotation_euler = (math.radians(40), math.radians(-25), math.radians(30)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX'}   # 0.33: MQ-25 gear cells
vis = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in CELLS and not o.name.endswith('_collision')]
for o in bpy.data.objects:
    if o.type == 'MESH' and o not in vis: o.hide_render = True
span = max(max(abs(v[k]) for o in vis for v in o.bound_box) for k in range(3))
S = span * (float(g('--dist')) if '--dist' in a else 2.6)   # camera distance in spans (3.4 for the big flying wings)
for vn, d in (('left34', (0.7, 1.0, 0.45)), ('right34', (0.7, -1.0, 0.45)), ('left', (0, 1, 0.05))):
    cam.location = Vector(d).normalized() * S
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/{name}_{tag}_{vn}.png'
    bpy.ops.render.render(write_still=True)
    print('RENDER', sc.render.filepath)
