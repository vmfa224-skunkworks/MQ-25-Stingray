# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Export proof (mq25_r0): add flat placeholder maps to 0.37's `Airframe`, save r0; add shading test objects, save r0s + JSON of what Blender has.
blender -b mq25.blend -P r0_setup.py -- --out DIR      -> DIR/r0/mq25.blend, DIR/r0s/mq25.blend, DIR/r0s/tests.json"""
import sys, os, json, math, bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index('--')+1:]; out = A[A.index('--out')+1]
os.makedirs(out + '/r0', exist_ok=True); os.makedirs(out + '/r0s', exist_ok=True)
mat = bpy.data.materials['Airframe']; nt = mat.node_tree
for nname, iname, col in (('NM', 'mq25_nm', (.5, .5, 1, 1)), ('ROUGHMET', 'mq25_roughmet', (1, .55, 0, 1))):
    im = bpy.data.images.new(iname, 64, 64, alpha=False); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.tile(np.array(col, np.float32), 64*64)); im.filepath_raw = f'{out}/{iname}.png'; im.file_format = 'PNG'; im.save()
    n = nt.nodes.new('ShaderNodeTexImage'); n.name = n.label = nname; n.image = im
bpy.ops.wm.save_as_mainfile(filepath=out + '/r0/mq25.blend')

# ---- what ED's node group does with the inputs (for the notes)
from materials.materials import build_material_descriptions
from materials.material_default import DefaultMaterial
from edm_materials import strap_shader_group
g = nt.nodes.new(type=DefaultMaterial.node_group_name); strap_shader_group(g, build_material_descriptions()[DefaultMaterial.name])
print('GROUP inputs', [(i.name, i.bl_idname, str(getattr(i, 'default_value', None))[:40]) for i in g.inputs])
print('GROUP outputs', [o.name for o in g.outputs])
for l in g.node_tree.links: print('GROUPLINK', l.from_node.name, '|', l.from_socket.name, '->', l.to_node.name, '|', l.to_socket.name)
nt.nodes.remove(g)

# ---- test objects, 10 m apart from x = 100, on `Airframe`
N = 16
def cyl(name, slot, uvmode='wrap'):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    a = [bm.verts.new((-1, math.cos(2*math.pi*i/N), math.sin(2*math.pi*i/N))) for i in range(N)]
    b = [bm.verts.new((1, v.co.y, v.co.z)) for v in a]
    for i in range(N):
        j = (i+1) % N; f = bm.faces.new((a[i], b[i], b[j], a[j]))
        for l, u in zip(f.loops, ((i/N, 0), (i/N, .5), ((i+1)/N, .5), ((i+1)/N, 0))): l[uv].uv = u if uvmode != 'point' else (.5, .5)
    for ring, cx in ((a, .25), (b[::-1], .75)):
        f = bm.faces.new(ring)
        for l in f.loops: l[uv].uv = (cx + .2*l.vert.co.y, .75 + .2*l.vert.co.z) if uvmode != 'point' else (.5, .5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for v in me.vertices: v.co.x += 100 + 10*slot
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def smooth(me, on=True): me.polygons.foreach_set('use_smooth', [on]*len(me.polygons)); me.update()
def sharp_rims(me):
    at = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
    at.data.foreach_set('value', [abs(me.vertices[e.vertices[0]].co.x - me.vertices[e.vertices[1]].co.x) < 1e-6 for e in me.edges]); me.update()
def custom(me):            # deliberately odd: every corner normal tilted 25 deg toward +X
    sharp_rims(me); me.update()
    ns = []
    for l in me.loops:
        n = Vector(l.normal); ns.append((n + Vector((math.tan(math.radians(25)), 0, 0))).normalized())
    me.normals_split_custom_set(ns); me.update()
T = {}
o = cyl('t0_flat', 0); smooth(o.data, False); T[o.name] = o
o = cyl('t1_smooth_nosharp', 1); smooth(o.data); T[o.name] = o
o = cyl('t2_smooth_sharprims', 2); smooth(o.data); sharp_rims(o.data); T[o.name] = o
o = cyl('t3_custom', 3); smooth(o.data); custom(o.data); T[o.name] = o
o = cyl('t4_mod_weighted', 4); smooth(o.data); sharp_rims(o.data); m = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.keep_sharp = True; T[o.name] = o
def half(me, c):           # keep y >= 0 (open half cylinder)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True)
    bm.to_mesh(me); bm.free(); me.update()
o = cyl('t5_mod_mirror', 5); smooth(o.data); half(o.data, 5); sharp_rims(o.data); m = o.modifiers.new('mi', 'MIRROR'); m.use_axis = (False, True, False); T[o.name] = o
# t6: mirrored half made as mesh data (y -> -y, faces reversed), joined: UVs of the right half overlap the left half's (handedness flips)
o = cyl('t6_data_mirror', 6); smooth(o.data); half(o.data, 6)
bm = bmesh.new(); bm.from_mesh(o.data); d = bmesh.ops.duplicate(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:])['geom']
for v in [v for v in d if isinstance(v, bmesh.types.BMVert)]: v.co.y = -v.co.y
bmesh.ops.reverse_faces(bm, faces=[f for f in d if isinstance(f, bmesh.types.BMFace)]); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
bm.to_mesh(o.data); bm.free(); sharp_rims(o.data); T[o.name] = o
# t7: object with scale y = -1, not applied (forbidden by the rules; shows why)
o = cyl('t7_negscale', 7); smooth(o.data); sharp_rims(o.data); half(o.data, 7); o.scale = (1, -1, 1); T[o.name] = o
o = cyl('t8_uvpoint', 8, 'point'); smooth(o.data); sharp_rims(o.data); T[o.name] = o
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); J = {}
for k, o in T.items():
    ev = o.evaluated_get(dg); me = ev.to_mesh(preserve_all_data_layers=True, depsgraph=dg); M = np.array(o.matrix_world)
    me.calc_loop_triangles(); L = len(me.loops)
    vi = np.empty(L, int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co)
    n = np.empty(L*3); me.loops.foreach_get('normal', n); uv = np.empty(L*2); me.uv_layers[0].uv.foreach_get('vector', uv)
    tri = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('loops', tri)
    ta = np.zeros(L*3); bs = np.zeros(L)
    try: me.calc_tangents(uvmap='UVMap'); me.loops.foreach_get('tangent', ta); me.loops.foreach_get('bitangent_sign', bs)
    except Exception as x: print('no tangents', k, x)
    J[k] = dict(verts=len(me.vertices), loops=L, tris=len(tri)//3, matrix=M.tolist(), pos=co.reshape(-1, 3)[vi].tolist(), nrm=n.reshape(-1, 3).tolist(), uv=uv.reshape(-1, 2).tolist(),
                tan=ta.reshape(-1, 3).tolist(), bsign=bs.tolist(), tri=tri.reshape(-1, 3).tolist())
    ev.to_mesh_clear()
    print('TEST', k, 'verts', J[k]['verts'], 'loops', L, 'tris', J[k]['tris'])
json.dump(J, open(out + '/r0s/tests.json', 'w'))
bpy.ops.wm.save_as_mainfile(filepath=out + '/r0s/mq25.blend')
print('SETUP done')
