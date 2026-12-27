# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Remodel finish stage: (optional previews) -> ED Default material swap with normal map + RoughMet on `Airframe` -> EDM.
Run (PC, Blender 4.5.18 + io_scene_edm): blender -b DIR/mq25.blend -P finish_r.py -- --out DIR --name mq25
   [--previews]      finish_shahed.py's five preview views (no collision picture); default OFF, not run yet
   [--no-maps]       allow an Airframe without normal / RoughMet (default: missing map = stop, exit 3)
   [--check]         stop after the checks + material swap, write nothing
Derived from model/finish_shahed.py (unchanged there). Same result for every material except those in MAPS.

Input convention, material `Airframe` (Principled BSDF as before):
  base color  the Image Texture that feeds Principled `Base Color` (any node name)       image mq25_navy_tps  sRGB
  normal      an Image Texture whose NODE name is NM (node.name = 'NM')                  image mq25_nm        Non-Color
  RoughMet    an Image Texture whose NODE name is ROUGHMET                               image mq25_roughmet  Non-Color
  Fallback when no node has that name: the image name ends in _nm / _roughmet. The nodes may be linked to anything
  (Normal Map, Separate Color -> Principled for renders) or to nothing: only the image and the UV Map node count.
Transparent material (`TurbineBlur`): custom properties edm_transparency / edm_shadow_caster on the material, see blend_mode().
  The EDM texture name = IMAGE name without extension (exporter: stem of stem), so: no dots, no '.001'."""
import sys, os, math, bpy
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
out = args[args.index('--out') + 1].rstrip('/\\')
name = args[args.index('--name') + 1] if '--name' in args else 'mq25'
PREVIEWS, NOMAPS, CHECK = '--previews' in args, '--no-maps' in args, '--check' in args
MAPS = {'Airframe': (('NM', '_nm', 'Normal (Non-Color)'), ('ROUGHMET', '_roughmet', 'RoughMet (Non-Color)'))}
sc = bpy.context.scene
CELLNAMES = {'FUSELAGE_TOP','CREW_1','ENGINE','WING_L','WING_R','FRONT_GEAR_BOX','LEFT_GEAR_BOX','RIGHT_GEAR_BOX','HOOK','WHEEL_F','WHEEL_L','WHEEL_R','LAUNCH_BAR'}

def die(msg):
    print('FINISH ERROR', msg); sys.stdout.flush(); os._exit(3)      # a plain exception leaves blender -b with exit code 0

# ---------- state the exporter sees, as finish_shahed.py left it: shells carry `Airframe`, frame 10 (or --frame) ----------
shells = [o for o in bpy.data.objects if o.name.endswith('_collision') or o.name.split('.')[0] in CELLNAMES]     # WING_L.001 = outer wing cell (fold_parent_r.py)
for o in shells: o.hide_render = True
sc.frame_set(int(args[args.index('--frame') + 1]) if '--frame' in args else 10)

def previews():
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'BLENDER_WORKBENCH'):
        try:
            sc.render.engine = eng; break
        except TypeError:
            pass
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800; sc.render.film_transparent = False
    w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.52, 0.62, 1)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(-25), math.radians(30)); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
    S = max(1.0, max(abs(v[k]) for o in bpy.data.objects if o.type == 'MESH' and o not in shells for v in o.bound_box for k in range(3)) / 1.75)
    target = Vector((-0.1, 0, 0))
    for vn, pos in {'front34': (4.2, 3.4, 1.8), 'side': (0, 7.5, 0.3), 'top': (0.01, 0, 8.5), 'under': (2.5, -3.5, -2.2), 'rear34': (-4.5, -3.0, 1.6)}.items():
        cam.location = Vector(pos) * S; cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{out}/{name}_preview_{vn}.png'; bpy.ops.render.render(write_still=True)
    for o in (sun, cam): bpy.data.objects.remove(o, do_unlink=True)
if PREVIEWS and not CHECK: previews()
for o in shells:
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials['Airframe'])

# ---------- R4: the aircraft (not the static) must carry the carrier arguments, and the exporter reads actions, not custom flags ----------
if name == 'mq25' and bpy.data.objects.get('mq25_hook_pivot'):
    have = {int(o.animation_data.action.name.split('_')[0]) for o in bpy.data.objects if o.animation_data and o.animation_data.action and o.animation_data.action.name.split('_')[0].isdigit()}
    gone = {1, 2, 4, 6, 8, 25, 85, 101, 102, 103} - have
    if bpy.data.objects.get('mq25_wing_tail_rudder_L'): gone |= {15, 16, 17, 18} - have                      # R6: fins
    if bpy.data.objects.get('mq25_wing_tail_flap_in_L'): gone |= {9, 10, 11, 12, 21} - have                  # R6: flaps, ailerons, spoilers
    if gone: die(f'no action for argument {sorted(gone)}: run fold_parent_r.py before this stage')

# ---------- checks + map lookup (before the Principled node goes) ----------
def map_node(mat, node_name, suffix):
    T = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    n = next((n for n in T if n.name == node_name), None)
    return n or next((n for n in T if n.image.name.rsplit('.', 1)[0].endswith(suffix)), None)

found = {}
for mn, specs in MAPS.items():
    mat = bpy.data.materials.get(mn)
    if mat is None: die(f'no material {mn}')
    for node_name, suffix, socket in specs:
        n = map_node(mat, node_name, suffix)
        if n is None:
            if not NOMAPS: die(f'material {mn}: no Image Texture node "{node_name}" (nor an image named *{suffix}); --no-maps to export without')
            continue
        if n.image.colorspace_settings.name != 'Non-Color': die(f'image {n.image.name}: color space {n.image.colorspace_settings.name}, must be Non-Color')
        stem = n.image.name[:-4] if n.image.name.lower().endswith(('.png', '.dds', '.tga')) else n.image.name
        if '.' in stem: die(f'image name {n.image.name}: a dot in the name is cut by the exporter')
        found[(mn, socket)] = n
    # one UV layer set for all maps: the exporter falls back to uv_layers[0] when the image node has no UV Map node
    for o in bpy.data.objects:
        if o.type == 'MESH' and o not in shells and any(s.material == mat for s in o.material_slots):
            if not o.data.uv_layers: die(f'{o.name}: no UV layer')
            if any(p.material_index >= len(o.material_slots) for p in o.data.polygons): die(f'{o.name}: material index beyond its slots')

# ---------- EDM material swap (finish_shahed.py, plus the MAPS links) ----------
from materials.materials import build_material_descriptions
from materials.material_default import DefaultMaterial
from edm_materials import strap_shader_group
def blend_mode(mat, edm):
    """Custom properties edm_transparency / edm_shadow_caster of the material (TurbineBlur: ALPHA_BLENDING, SHADOW_CASTER_NO) -> ED node. A material
    without them is not touched (node default = OPAQUE, SHADOW_CASTER_YES, as always). The node's drop-downs are its enum properties `transparency` and
    `shadow_caster` (exporter: custom_shader_group.py:271-281); the exporter finds them by LABEL (utils.py:27 make_acro_map, the last enum with a
    label wins), so the property is looked up with that same function and read back through the exporter's own reader (material_default.py:135-139)."""
    want = {label: mat[key] for label, key in (('Transparency', 'edm_transparency'), ('Shadow Caster', 'edm_shadow_caster')) if key in mat}
    if not want: return
    from utils import make_acro_map
    props = make_acro_map(edm)
    for label, val in want.items():
        if label not in props: die(f'material {mat.name}: the ED node has no drop-down "{label}"')
        try: setattr(edm, props[label], val)
        except TypeError as ex: die(f'material {mat.name}: {label}: {ex}')
    v = DefaultMaterial(mat, edm).values; got = {'Transparency': v.blend_mode.value, 'Shadow Caster': v.shadow_caster.value}
    for label, val in want.items():
        if got[label] != val: die(f'material {mat.name}: {label} set to {val}, the exporter reads {got[label]}')
    print('EDM blend', mat.name, want)
used = {s.material for o in bpy.data.objects if o.type == 'MESH' for s in o.material_slots if s.material}
for mat in sorted(used, key=lambda m: m.name != 'Airframe'):
    nt = mat.node_tree
    if nt is None or not any(n.type == 'TEX_IMAGE' for n in nt.nodes) or not any(n.type == 'BSDF_PRINCIPLED' for n in nt.nodes):
        continue
    pb = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    lk = [l for l in nt.links if l.to_node == pb and l.to_socket.name == 'Base Color']
    src = lk[0].from_node if lk else None
    while src is not None and src.type != 'TEX_IMAGE' and src.inputs and any(i.is_linked for i in src.inputs):
        src = next(i.links[0].from_node for i in src.inputs if i.is_linked)
    maps = [n for (mn, _), n in found.items() if mn == mat.name]
    tex = src if (src is not None and src.type == 'TEX_IMAGE') else next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n not in maps)
    if tex in maps: die(f'material {mat.name}: Base Color is fed by the map image {tex.image.name}')
    outn = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    for n in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
        nt.nodes.remove(n)
    edm = nt.nodes.new(type=DefaultMaterial.node_group_name)
    strap_shader_group(edm, build_material_descriptions()[DefaultMaterial.name])
    nt.links.new(tex.outputs['Color'], edm.inputs['Base Color'])
    blend_mode(mat, edm)
    if 'Glow' in mat.name:
        nt.links.new(tex.outputs['Color'], edm.inputs['Emissive']); edm.inputs['Emissive Value'].default_value = 6.7
        print('EDM glow material', mat.name)
    for (mn, socket), n in found.items():
        if mn != mat.name: continue
        if not n.inputs['Vector'].is_linked and tex.inputs['Vector'].is_linked:      # same UV source as the base color
            nt.links.new(tex.inputs['Vector'].links[0].from_socket, n.inputs['Vector'])
        nt.links.new(n.outputs['Color'], edm.inputs[socket])
        print('EDM map', mat.name, socket, '<-', n.image.name)
    nt.links.new(edm.outputs[0], outn.inputs['Surface'])
    print('EDM material', mat.name, 'texture', tex.image.name if tex.image else None)
if CHECK: print('FINISH check ok'); sys.stdout.flush(); os._exit(0)

# ---------- export ----------
prefs = bpy.context.preferences.addons['io_scene_edm'].preferences
prefs.run_viewer_flag = False            # never launch ModelViewer from a headless run
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}_edm.blend')
edmf = f'{out}/{name}.edm'
if os.path.exists(edmf): os.remove(edmf)
try: r = bpy.ops.edm.export(filepath=edmf)
except Exception as ex: die('export: ' + repr(ex)[:1500])
print('EDMEXPORT result', r)
if not os.path.exists(edmf): die('no EDM written')
