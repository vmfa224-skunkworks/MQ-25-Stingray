# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Rebuild a viewable blend from an EXPORTED EDM (its triangles, winding, stored normals, UVs, posed at given arguments), so that render_r.py shows what the
game file contains, not what the source blend contains.
blender -b -P edm_to_blend.py -- --edm F.edm --mats FINAL.blend --out OUT.blend [--args "42=1,43=1"]
Materials (Principled versions) come from the pre-finish mq25.blend of the same build; textures are looked up beside it, then beside
this script (mq25_turbine_blur.png). Hidden nodes (visibility on an argument, e.g. blades / blur disc on 0) are left out for the given --args. A blend
of the folded static works the same: --edm mq25_folded.edm, no --args.
The flight blades turn on argument 41 (12 turns over 0..1): 41=0.01 is 43 deg, a turn one can see; an argument that is not named is 0."""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..'), __import__('os').environ.get('EDMREAD_DIR', '.')]
import bpy, numpy as np, edmtol, edmread
A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d
args = {int(k): float(v) for k, v in (p.split('=') for p in opt('--args', '').split(',') if p)}
bpy.ops.wm.read_factory_settings(use_empty=True); mb = os.path.abspath(opt('--mats'))
with bpy.data.libraries.load(mb) as (s, d): d.materials = [m for m in s.materials if m in ('Airframe', 'Drogue', 'DrogueGlow', 'TurbineBlur')]
for im in bpy.data.images:
    if im.source != 'FILE': continue
    f = next((f for f in (os.path.join(d, im.filepath.replace('\\', '/').rsplit('/', 1)[-1]) for d in (os.path.dirname(mb), H)) if os.path.exists(f)), None)
    if f: im.filepath = f
e = edmtol.parse(opt('--edm')); W, vis = edmread.world(e, args); B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); n = 0
for i, m in enumerate(e.groups['RENDER_NODES']):
    if m.v is None: continue
    mat = e.root.materials[m.material].get('NAME'); F = np.asarray(m.idx).reshape(-1, 3); pv = np.rint(m.v[:, 3]).astype(int) if len(m.parents) > 1 else np.zeros(len(m.v), int)
    for k, par in enumerate(m.parents):
        if not vis[par[0]]: continue
        T = F[(pv[F] == k).all(1)]
        if not len(T): continue
        u, inv = np.unique(T, return_inverse=True); T = inv.reshape(-1, 3); v = m.v[u].astype(float); M = W[par[0]]
        P = (np.c_[v[:, :3], np.ones(len(v))] @ M.T)[:, :3] @ B.T; N = v[:, 4:7] @ np.linalg.inv(M[:3, :3]) @ B.T; N /= np.linalg.norm(N, axis=1)[:, None]+1e-12
        name = f'edm_{i}_{mat}_{e.nodes[par[0]].name or "static"}'; me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], T.tolist())
        uv = me.uv_layers.new(name='UVMap'); L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); q = v[:, -2:]*[1, -1]
        uv.uv.foreach_set('vector', q[L].astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.normals_split_custom_set_from_vertices(N.tolist())
        me.materials.append(bpy.data.materials[mat]); bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me)); n += len(T)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--out'))); print('EDM2BLEND', n, 'triangles', args)
