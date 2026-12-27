# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Stand-in for an export on a machine WITHOUT ED's exporter: the final aircraft blend as the node tree, meshes, connectors and shells the exporter would write
(its rules: animation.py, export_connectors.py, export_collision.py), pickled for check_contract.py / edm_check_keys.py, which take the .pkl where they take
an .edm. It proves parents, arguments, keys and geometry of the BLEND. It does not prove the export: materials, lights and thinned keys are not in it.
blender -b DIR/mq25.blend -P blend_model.py -- --out DIR/mq25.pkl [--thin N]       --thin N: keep only every Nth inner key of the carrier actions (a test)"""
import sys, os, pickle, math
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..'), __import__('os').environ.get('EDMREAD_DIR', '.')]; sys.dont_write_bytecode = True
import bpy, numpy as np, edmread, edmtol
from mathutils import Matrix, Euler
import carrier_r as CR, rlib as R
A = sys.argv[sys.argv.index('--')+1:]; out = A[A.index('--out')+1]; thin = int(A[A.index('--thin')+1]) if '--thin' in A else 0
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))); bpy.context.scene.frame_set(10); bpy.context.view_layer.update()
N, G, bag = [], dict(CONNECTORS=[], SHELL_NODES=[], RENDER_NODES=[]), {}
root = edmread.Node('model::Node', ''); root.parent = None; root.idx = 0; N.append(root)


def add(t, name, parent, **k):
    n = edmread.Node('model::'+t, name); n.parent = parent; n.idx = len(N); n.__dict__.update(k); N.append(n); return n.idx


def ar(M): return np.array([list(r) for r in M], float)
def anim(kind, name, parent, M, arg, keys): return add(kind, name, parent, bmat=ar(M), pos=np.zeros(3), q1=(1, 0, 0, 0), q2=(1, 0, 0, 0), scale=np.ones(3), posData=[(arg, keys)] if 'Pos' in kind else [], rotData=[(arg, keys)] if 'Rot' in kind else [], scaleData=[(arg, ([], keys))] if 'Scale' in kind else [])


def mesh(o):
    me = o.data; me.calc_loop_triangles(); k = len(me.loop_triangles); V = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', V); T = np.empty(k*3, int); me.loop_triangles.foreach_get('vertices', T); L = np.empty(k*3, int); me.loop_triangles.foreach_get('loops', L)
    n = np.empty(len(me.loops)*3, np.float32); me.corner_normals.foreach_get('vector', n); uv = me.uv_layers.get('UVMap'); q = np.zeros(len(me.loops)*2, np.float32)
    if uv: uv.data.foreach_get('uv', q)
    return np.column_stack((V.reshape(-1, 3)[T], np.zeros(k*3), n.reshape(-1, 3)[L], q.reshape(-1, 2)[L]*[1, -1])).astype(np.float32)


def go(o, parent):
    ad = o.animation_data; p = parent; top = C if p == 0 else Matrix(); M = top @ o.matrix_local
    F = {}
    if ad and ad.action:
        arg = int(ad.action.name.split('_')[0])
        for c in CR.fcurves(ad): F.setdefault(c.data_path, {})[c.array_index] = c
    if 'VISIBLE' in F:                                                 # the exporter puts the visibility node above the moving ones
        c = F['VISIBLE'][0]; on = [f for f in range(0, 201) if c.evaluate(f) > .5]; run = []
        for f in on: run = run[:-1]+[(run[-1][0], f)] if run and run[-1][1] == f-1 else run+[(f, f)]
        p = add('ArgVisibilityNode', 'v_'+o.name, p, vis=[(arg, [(-1e9 if a == 0 else round(a/100-1, 6), 1e9 if b == 200 else round((b+1)/100-1, 6)) for a, b in run])])
    move = [k for k in ('location', 'rotation_euler', 'scale') if k in F]
    if move:
        M = top @ o.matrix_local @ o.matrix_basis.inverted(); loc, rot, sca = o.matrix_basis.decompose()
        def keys(path, base):
            fr = sorted({k.co[0] for c in F[path].values() for k in c.keyframe_points})
            if thin and o.name in CR.objects(): fr = fr[:2]+fr[2:-1][thin-1::thin]+fr[-1:]
            return [(f/100-1, tuple(F[path][i].evaluate(f) if i in F[path] else base[i] for i in range(3))) for f in fr]
        if 'location' in move: p = anim('ArgPositionNode', 'al_'+o.name, p, M, arg, [(t, np.array(v)) for t, v in keys('location', loc)]); M = Matrix()
        else: M = M @ Matrix.Translation(loc)
        if 'rotation_euler' in move: p = anim('ArgRotationNode', 'ar_'+o.name, p, M, arg, [(t, tuple(Euler(v).to_quaternion())) for t, v in keys('rotation_euler', rot.to_euler())]); M = Matrix()
        else: M = M @ rot.to_matrix().to_4x4()
        if 'scale' in move: p = anim('ArgScaleNode', 'as_'+o.name, p, M, arg, keys('scale', sca)); M = Matrix()
        else: M = M @ Matrix.Diagonal((*sca, 1))
    if max(abs(M[i][j]-(i == j)) for i in range(4) for j in range(4)) > 1e-12: p = add('TransformNode', '', p, matrix=ar(M))
    if o.type == 'EMPTY' and (getattr(getattr(o, 'EDMProps', None), 'SPECIAL_TYPE', 0) == 'CONNECTOR' or dict(o.get('EDMProps', {})).get('SPECIAL_TYPE') == 5):
        m = edmread.Mesh(); m.name = o.name; m.type = 'model::Connector'; m.v = m.idx = None; m.parents = [(add('TransformNode', 'Connector Transform', p, matrix=ar(Matrix.Rotation(math.radians(90), 4, 'X'))), None, -1)]; G['CONNECTORS'].append(m)
    elif o.type == 'MESH' and len(o.data.polygons):
        v = mesh(o)
        if o.name.split('.')[0] not in R.SHELL_NAMES and R.is_visual(o): bag.setdefault(o.data.materials[0].name, []).append((p, v))
        else:
            m = edmread.Mesh(); m.name = o.name.split('.')[0]; m.type = 'model::ShellNode'; m.material = -1; m.parents = [(p, None, -1)]; m.v = v; m.idx = np.arange(len(v)); G['SHELL_NODES'].append(m)
    for c in sorted(o.children, key=lambda q: q.name): go(c, p)


for o in sorted((o for o in bpy.data.objects if not o.parent), key=lambda o: o.name): go(o, 0)
mats = []
for k, L in bag.items():
    par = sorted({p for p, _ in L}); V = []
    for p, v in L: v = v.copy(); v[:, 3] = par.index(p) if len(par) > 1 else 0; V.append(v)
    m = edmread.Mesh(); m.name = k; m.type = 'model::RenderNode'; m.material = len(mats); m.parents = [(p, 0, 0) for p in par] if len(par) > 1 else [(par[0], None, -1)]; m.v = np.concatenate(V); m.idx = np.arange(len(m.v)); G['RENDER_NODES'].append(m)
    nt = bpy.data.materials[k].node_tree; T = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image]; T.sort(key=lambda n: (n.name == 'ROUGHMET')*2+(n.name == 'NM')); mats.append(dict(NAME=k, MATERIAL_NAME='def_material', TEXTURES=[(i, n.image.name.split('.')[0]) for i, n in enumerate(T)], BLENDING=1 if m.name == 'TurbineBlur' else 0, UNIFORMS={}))
e = edmread.Edm(); e.path = out; e.root = edmread.Node('model::RootNode', ''); e.root.materials = mats; e.nodes = N; e.groups = G; pickle.dump(e, open(out, 'wb'))
print(f'BLENDMODEL {len(N)} nodes, {len(G["CONNECTORS"])} connectors, {len(G["SHELL_NODES"])} shells, render nodes merged by material {[(m.name, len(m.parents)) for m in G["RENDER_NODES"]]}')
