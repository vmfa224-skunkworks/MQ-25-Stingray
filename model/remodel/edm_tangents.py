# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Fill the tangent + binormal columns of an EDM that ED's Blender exporter left at zero (EXPORT-NOTES.md, section 3).
uv run --with numpy python edm_tangents.py IN.edm OUT.edm     in-place float patch: same size, only vertex columns 7..12 change
Convention measured on stock ED models: T = unit dP/du, B = unit dP/dv (EDM v = down), both perpendicular to the normal.
NOT proven in the game: nobody has compared a patched and an unpatched model in DCS yet."""
import sys; sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent), str(Path.home()/'projects/model-bench')]
import edmtol, edmread
src, dst = sys.argv[1:3]; assert Path(src).resolve() != Path(dst).resolve()
off = {}; rv = edmread.read_verts
def rec(r):
    o = r.o; v = rv(r); off[id(v)] = (o + 8, v); return v
edmread.read_verts = rec
e = edmtol.parse(src); d = bytearray(open(src, 'rb').read())
un = lambda a: a/np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-20)
tot = fall = weak = 0
for m in e.groups['RENDER_NODES']:
    if m.v is None: continue
    vf = e.root.materials[m.material]['VERTEX_FORMAT']
    if tuple(vf[:5]) != (4, 3, 3, 3, 2) or m.v.shape[1] != sum(vf): continue
    v = m.v.astype(float); assert np.abs(v[:, 7:13]).max() < 1e-6, 'tangents already present'
    P, N, U = v[:, :3], un(v[:, 4:7]), v[:, 13:15]; T = m.idx.reshape(-1, 3)
    # local frame per vertex; vertices of one triangle share their parent node, so local differences are valid
    e1, e2 = P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]; a, b = U[T[:, 1]]-U[T[:, 0]], U[T[:, 2]]-U[T[:, 0]]
    det = a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]; k = np.abs(det) > 1e-14
    area = np.linalg.norm(np.cross(e1, e2), axis=1)
    s = np.sign(det)[:, None]*area[:, None]
    du = un((e1*b[:, 1:]-e2*a[:, 1:])*np.sign(det)[:, None])*area[:, None]; dv = un((e2*a[:, :1]-e1*b[:, :1])*np.sign(det)[:, None])*area[:, None]
    A, B, H_, W = (np.zeros((len(v), n)) for n in (3, 3, 1, 1))
    hand = np.sign((np.cross(un(np.cross(e1, e2)), du)*dv).sum(1, keepdims=True))*area[:, None]
    for c in range(3):
        for dstv, x in ((A, du), (B, dv), (H_, hand), (W, area[:, None])): np.add.at(dstv, T[k, c], x[k])
    A -= N*(A*N).sum(1, keepdims=True); bad = np.linalg.norm(A, axis=1) < 1e-3*np.maximum(W[:, 0], 1e-12)
    ref = np.where(np.abs(N[:, :1]) < .9, [[1., 0, 0]], [[0., 1, 0]]); A[bad] = np.cross(N, ref)[bad]; A = un(A)
    h = np.where(H_ < 0, -1., 1.); bn = un(np.cross(N, A))*h
    weak += int((np.abs(H_) < .99*W).sum()); fall += int(bad.sum()); tot += len(v)
    o, arr = off[id(m.v)]; out = m.v.copy(); out[:, 7:10] = A; out[:, 10:13] = bn
    raw = out.astype('<f4').tobytes(); assert bytes(d[o:o+len(raw)]) == m.v.astype('<f4').tobytes(); d[o:o+len(raw)] = raw
Path(dst).parent.mkdir(parents=True, exist_ok=True); open(dst, 'wb').write(d)
print(f'tangents written: {tot} vertices; {fall} without usable UVs got an arbitrary perpendicular; {weak} shared by mirrored and unmirrored UV triangles')
