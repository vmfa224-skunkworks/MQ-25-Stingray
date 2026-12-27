# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Where are the overlapping texels of uv_report.json?  blender -b F.blend -P find_uv_overlap.py      (same rule as surf_r.Raster: interiors of two triangles)
Prints one line per overlapping texel: the two objects, triangle centers with the gear up (frame 100), UV; plus the paint value there."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, rlib as R
S = 4096; bpy.context.scene.frame_set(100); bpy.context.view_layer.update(); own = np.full(S*S, -1, np.int32); UV, P, N = [], [], []; base = 0; hit = []
for o in sorted((o for o in bpy.data.objects if R.is_visual(o) and [m.name for m in o.data.materials if m] == ['Airframe']), key=lambda o: o.name):
    me = o.data; me.calc_loop_triangles(); M = np.array(o.matrix_world); uv = np.array([u.vector for u in me.uv_layers[0].uv]); co = np.array([v.co for v in me.vertices]) @ M[:3, :3].T+M[:3, 3]
    for t in me.loop_triangles: UV.append(uv[list(t.loops)]*S-.5); P.append(co[list(t.vertices)]); N.append(o.name)
UV = np.array(UV)
for t, (A, B, C) in enumerate(UV):
    lo = np.maximum(np.ceil(np.minimum(np.minimum(A, B), C)-1e-6).astype(int), 0); hi = np.minimum(np.floor(np.maximum(np.maximum(A, B), C)+1e-6).astype(int), S-1); e1, e2 = B-A, C-A; D = e1[0]*e2[1]-e1[1]*e2[0]
    if (hi < lo).any() or abs(D) < 1e-12: continue
    x = np.arange(lo[0], hi[0]+1); y = np.arange(lo[1], hi[1]+1)[:, None]; dx, dy = x-A[0], y-A[1]; b = (dx*e2[1]-dy*e2[0])/D; c = (dy*e1[0]-dx*e1[1])/D; m = (b >= -1e-7) & (c >= -1e-7) & (b+c <= 1+1e-7)
    if not m.any(): continue
    i = (y*S+x)[m]; bb, cc = b[m], c[m]; q = (own[i] >= 0) & (bb > .02) & (cc > .02) & (bb+cc < .98); hit += [(int(k), int(own[k]), t) for k in i[q]]; own[i] = t
im = bpy.data.images.load(os.path.join(os.path.dirname(bpy.data.filepath), 'mq25_navy_tps.png')); w = im.size[0]; a = np.empty(w*w*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(w, w, 4); a = a.repeat(S//w, 0).repeat(S//w, 1) if w < S else a     # a dry run at a smaller size
print('OVERLAP texels', len(hit)); import collections; print('OVERLAP by object pair', dict(collections.Counter((N[a_], N[b_]) for _, a_, b_ in hit)))
for k, t, u in hit:
    if 'sealB' in N[t] and 'sealB' in N[u]: continue
    v, x = divmod(k, S); area = lambda q: np.linalg.norm(np.cross(P[q][1]-P[q][0], P[q][2]-P[q][0]))/2*1e6
    print(f'OVERLAP {N[t]} / {N[u]} texel ({x},{v}) tri centers {P[t].mean(0).round(4)} / {P[u].mean(0).round(4)} areas mm2 {area(t):.1f} / {area(u):.1f} normals {np.cross(P[t][1]-P[t][0], P[t][2]-P[t][0]).round(6)} / {np.cross(P[u][1]-P[u][0], P[u][2]-P[u][0]).round(6)} paint {(a[v, x, :3]*255).round()}  3x3 min..max {(a[v-1:v+2, x-1:x+2, :3].min()*255).round()}..{(a[v-1:v+2, x-1:x+2, :3].max()*255).round()}')
