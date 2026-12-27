# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Open shahed136.blend, render preview pictures, switch the material to ED's EDM default shader, export shahed136.edm.
Run: blender -b DIR/shahed136.blend -P finish_shahed.py -- --out DIR"""
import sys, math, bpy
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
out = args[args.index('--out') + 1].rstrip('/\\')
name = args[args.index('--name') + 1] if '--name' in args else 'shahed136'
sc = bpy.context.scene

# ---------- preview renders (Principled material, before the EDM swap) ----------
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'BLENDER_WORKBENCH'):
    try:
        sc.render.engine = eng; break
    except TypeError:
        pass
print('PREVIEW engine', sc.render.engine)
sc.render.resolution_x, sc.render.resolution_y = 1280, 800
sc.render.film_transparent = False
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.52, 0.62, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 4; sun.rotation_euler = (math.radians(40), math.radians(-25), math.radians(30))
sc.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
CELLNAMES = {'FUSELAGE_TOP','CREW_1','ENGINE','WING_L','WING_R','FRONT_GEAR_BOX','LEFT_GEAR_BOX','RIGHT_GEAR_BOX'}   # 0.33: MQ-25 gear cells
shells = [o for o in bpy.data.objects if o.name.endswith('_collision') or o.name in CELLNAMES]
for o in shells: o.hide_render = True
coll = next((o for o in shells if o.name == 'FUSELAGE_TOP'), shells[0] if shells else None)
span = max(max(abs(v[k]) for o in bpy.data.objects if o.type == 'MESH' and o not in shells for v in o.bound_box) for k in range(3))
S = max(1.0, span / 1.75)   # camera distance scale: 1.0 for the Shahed size class
if coll: coll.hide_render = True
target = Vector((-0.1, 0, 0))
views = {'front34': (4.2, 3.4, 1.8), 'side': (0, 7.5, 0.3), 'top': (0.01, 0, 8.5),
         'under': (2.5, -3.5, -2.2), 'rear34': (-4.5, -3.0, 1.6)}
sc.frame_set(int(args[args.index('--frame') + 1]) if '--frame' in args else 10)   # 12-17: KC-135 renders at 200 (boom/gear down)
for vn, pos in views.items():
    cam.location = Vector(pos) * S
    d = target - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/{name}_preview_{vn}.png'
    bpy.ops.render.render(write_still=True)
    print('PREVIEW wrote', sc.render.filepath)
# collision shell picture (all damage cells, each its own color)
if shells:
    cols = [(1,.35,.05,1),(.9,.1,.1,1),(.2,.6,1,1),(.2,.9,.3,1),(.9,.9,.2,1)]
    tmp = []
    for i, o in enumerate(shells):
        m = bpy.data.materials.new('shell%d' % i); m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = cols[i % len(cols)]
        o.data.materials.clear(); o.data.materials.append(m); o.hide_render = False; tmp.append(m)
    cam.location = Vector(views['front34']) * S; cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/{name}_preview_collision.png'
    bpy.ops.render.render(write_still=True)
    for o in shells:
        o.data.materials.clear(); o.data.materials.append(bpy.data.materials['Airframe']); o.hide_render = True
    for m in tmp: bpy.data.materials.remove(m)
for o in (sun, cam):
    bpy.data.objects.remove(o, do_unlink=True)

# ---------- EDM material swap ----------
from materials.materials import build_material_descriptions
from materials.material_default import DefaultMaterial
from edm_materials import strap_shader_group
# 2026-12-16 (MQ-25 0.21): every textured material in use (was 'Airframe' only; the MQ-25 adds 'Drogue')
used = {s.material for o in bpy.data.objects if o.type == 'MESH' for s in o.material_slots if s.material}
for mat in sorted(used, key=lambda m: m.name != 'Airframe'):
    nt = mat.node_tree
    if nt is None or not any(n.type == 'TEX_IMAGE' for n in nt.nodes) or not any(n.type == 'BSDF_PRINCIPLED' for n in nt.nodes):
        continue
    # 12-17: the texture feeding Base Color (glTF materials also carry normal / metal-rough images)
    pb = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    lk = [l for l in nt.links if l.to_node == pb and l.to_socket.name == 'Base Color']
    src = lk[0].from_node if lk else None
    while src is not None and src.type != 'TEX_IMAGE' and src.inputs and any(i.is_linked for i in src.inputs):
        src = next(i.links[0].from_node for i in src.inputs if i.is_linked)
    tex = src if (src is not None and src.type == 'TEX_IMAGE') else next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    outn = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    for n in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
        nt.nodes.remove(n)
    edm = nt.nodes.new(type=DefaultMaterial.node_group_name)
    strap_shader_group(edm, build_material_descriptions()[DefaultMaterial.name])
    nt.links.new(tex.outputs['Color'], edm.inputs['Base Color'])
    if 'Glow' in mat.name:   # 2026-12-18: lights/slimes self-lit at night (EDM Default emissive = same texture)
        nt.links.new(tex.outputs['Color'], edm.inputs['Emissive']); edm.inputs['Emissive Value'].default_value = 6.7   # 12-18 owner: 'over did the lights 1/3 lower' (was 10)
        print('EDM glow material', mat.name)
    nt.links.new(edm.outputs[0], outn.inputs['Surface'])
    print('EDM material', mat.name, 'texture', tex.image.name if tex.image else None, 'inputs', [i.name for i in edm.inputs][:8])

# ---------- export ----------
prefs = bpy.context.preferences.addons['io_scene_edm'].preferences
prefs.run_viewer_flag = False            # never launch ModelViewer from a headless run
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}_edm.blend')
r = bpy.ops.edm.export(filepath=f'{out}/{name}.edm')
print('EDMEXPORT result', r)
