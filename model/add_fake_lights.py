# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""EDM fake omni lights ('patch lights', ED's BANO sprites) at light positions, brightness on the light's arg.
blender -b X.blend -P add_fake_lights.py -- --lights LIGHTS.json --tex v224_fakelight.png --save OUT.blend
LIGHTS.json = [{"name":..., "pos":[x,y,z] (Blender axes), "color":"red|green|white|amber", "arg":190, "size":0.6,
               "luminance": 8}, ...]. Brightness 0 at arg 0, 1 at arg >= 0.05 (DCS sets nav args to 1, strobe args flash)."""
import sys, json, bpy, bmesh
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
LIGHTS = json.load(open(a[a.index('--lights') + 1])); TEX = a[a.index('--tex') + 1]; SAVE = a[a.index('--save') + 1]
from materials.materials import build_material_descriptions
from materials.material_fake_omni import OmniFakeLightsMaterial
from materials.material_fake_spot import SpotFakeLightsMaterial
import math
from edm_materials import strap_shader_group
U = {'red': 0, 'green': 1, 'white': 2, 'amber': 3}
STEM = TEX.replace('\\', '/').rsplit('/', 1)[-1].rsplit('.', 1)[0]
# the published source .blend has placeholder materials and the image already: drop them, or the new ones get a '.001' name
for m in [m for m in bpy.data.materials if m.name.startswith('v224_fake')]: bpy.data.materials.remove(m)
if STEM in bpy.data.images: bpy.data.images.remove(bpy.data.images[STEM])
img = bpy.data.images.load(TEX); img.name = STEM
mats = {}
# 0.34 (owner 12-19 "the lights are still too bright for far away"): the minimum on-screen size was the culprit - a 0.55-1.26 m
# sprite is only 1-2 px at 1 km, so from ~100 m out every light was drawn at its 11 / 20 px floor (0.16: 30 px) out to 20 km.
# Now ED's F/A-18C numbers (the only ED aircraft in our reference set with fake lights; MQ-9, KC-130, KC-135, KA-6D have none):
# spots 4.6 px floor / 10 km; omni (strobes, beacon) 8 px / 10 km (ED omni 20 px but at luminance 50, ours 167). Luminance
# (close-up brightness, owner 12-18 "a third below") unchanged. Per light override: "minpx", "maxdist" in the json.
MINPX_SPOT, MINPX_OMNI, MAXDIST = 4.6, 8.0, 10000.0
def material(lum, spot=None, minpx=None, maxdist=None):
    """spot = (inner, outer) cone degrees for a directional fake spot (Light_Dir child sets the direction), else omni."""
    minpx = minpx if minpx is not None else (MINPX_SPOT if spot else MINPX_OMNI); maxdist = maxdist if maxdist is not None else MAXDIST
    key = (lum, spot, minpx, maxdist)
    if key in mats: return mats[key]
    cls = SpotFakeLightsMaterial if spot else OmniFakeLightsMaterial
    m = bpy.data.materials.new(f'v224_fake{"spot" if spot else "light"}_{lum}_{spot[1] if spot else 0}'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    g = nt.nodes.new(type=cls.node_group_name)
    strap_shader_group(g, build_material_descriptions()[cls.name])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    nt.links.new(t.outputs['Color'], g.inputs['Emissive'])
    # 12-18 (owner: "way too dim"): ED's own F/A-18C fake lights = luminance 50, omni min size 20 px / max 20 km,
    # spots min 4.6-15 px / 10 km, shiftToCamera 0 (read from fa-18c.edm materials with edmread)
    g.inputs['Luminance'].default_value = lum; g.inputs['MinSizePixels'].default_value = minpx   # 0.28-0.33: 11 spot / 20 omni (0.16: 16 / 30)
    g.inputs['MaxDistance'].default_value = maxdist; g.inputs['ShiftToCamera'].default_value = 0.0   # 0.28-0.33: 20 km
    if spot: g.inputs['Inner Angle'].default_value = spot[0]; g.inputs['Outer Angle'].default_value = spot[1]
    nt.links.new(g.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    mats[key] = m; return m
for L in LIGHTS:   # run again on a .blend that already has the lights (the published source files): replace them
    for n in ('Light_Dir_' + L['name'], L['name']):
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    me = bpy.data.meshes.new(L['name']); bm = bmesh.new(); bm.verts.new(Vector(L['pos'])); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(L['name'], me); bpy.context.scene.collection.objects.link(ob)
    spot = tuple(L['cone']) if 'yaw' in L else None
    me.materials.append(material(float(L.get('luminance', 8)), spot, L.get('minpx'), L.get('maxdist')))
    if spot:   # direction = child empty 'Light_Dir...': its local +X, yawed (deg, + = to the left) about Z
        d = bpy.data.objects.new('Light_Dir_' + L['name'], None); bpy.context.scene.collection.objects.link(d)
        d.parent = ob; d.location = Vector(L['pos']); d.rotation_euler = (0, 0, math.radians(L['yaw']))
    p = ob.EDMProps; p.SPECIAL_TYPE = 'FAKE_LIGHT'; p.SURFACE_MODE = False; p.TWO_SIDED = False
    u0 = U[L['color']] * 0.25; p.UV_LB = (u0 + .005, 0.0); p.UV_RT = (u0 + .245, 1.0); p.SIZE = float(L.get('size', 0.6))
    if L.get('arg') is not None:                                  # no arg = steady, always on (owner 12-18)
        ob.animation_data_create()
        for f, v in ((100, 0.0), (105, 1.0), (200, 1.0)):        # arg = frame/100 - 1
            p.ANIMATED_BRIGHTNESS = v; ob.keyframe_insert(data_path='EDMProps.ANIMATED_BRIGHTNESS', frame=f)
        ob.animation_data.action.name = f"{L['arg']}_{L['name']}"
    print('FAKELIGHT', L['name'], L['color'], L.get('arg'), tuple(round(c, 2) for c in L['pos']), 'minpx', me.materials[0].name)
bpy.ops.wm.save_as_mainfile(filepath=SAVE)
