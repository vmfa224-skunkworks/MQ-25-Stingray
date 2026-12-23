# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Read the shading test objects back from the EDM (r0_setup.py): which Blender corner normals survive, vertex splits, tangent basis.
uv run --with numpy python check_shading_r0.py mq25_shading_test.edm tests.json"""
import sys, json; sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent), str(Path.home()/'projects/model-bench')]
import edmtol, edmread
e = edmtol.parse(sys.argv[1]); J = json.load(open(sys.argv[2])); W, _ = edmread.world(e, {})
uq = lambda a, d=4: len(np.unique(np.round(a, d) + 0., axis=0))
C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)              # Blender -> EDM: (x, z, -y)
V, NN, TT, BB, UV, TRI = [], [], [], [], [], []; base = 0
for m in e.groups['RENDER_NODES']:
    if m.v is None or m.v.shape[1] != 15: continue
    par = np.array([p[0] for p in m.parents]); pv = par[np.rint(m.v[:, 3]).astype(int)] if len(par) > 1 else np.full(len(m.v), par[0])
    M = np.array([W[p] for p in pv]); f = lambda a: np.einsum('nij,nj->ni', M[:, :3, :3], a.astype(float))
    V.append(f(m.v[:, :3]) + M[:, :3, 3]); NN.append(f(m.v[:, 4:7])); TT.append(f(m.v[:, 7:10])); BB.append(f(m.v[:, 10:13])); UV.append(m.v[:, 13:15].astype(float))
    TRI.append(m.idx.reshape(-1, 3) + base); base += len(m.v)
V, NN, TT, BB, UV, TRI = map(np.concatenate, (V, NN, TT, BB, UV, TRI))
air = V[:, 0] < 50; nan = lambda a: int((~np.isfinite(a)).any(1).sum())
print(f'all: verts {len(V)}, NaN/inf normals {nan(NN)}, tangents {nan(TT)}, binormals {nan(BB)}; 0.37 airframe zero-length tangents {int((np.linalg.norm(TT[air],axis=1)<.5).sum())}')
print(f'{"object":22} mesh_v loops | corners pos+n+uv  EDM_v | normal err deg (max) | winding vs normal | tangent')
for i, (k, t) in enumerate(J.items()):
    M = np.array(t['matrix']); P = np.array(t['pos'])@M[:3, :3].T + M[:3, 3]; N = np.array(t['nrm'])@np.linalg.inv(M[:3, :3]); N /= np.linalg.norm(N, axis=1, keepdims=True)
    P, N = P@C.T, N@C.T; uv = np.array(t['uv'])*[1, -1]
    s = np.abs(V[:, 0] - (100+10*i)) < 4; Vi, Ni, Ti, Bi, Ui = V[s], NN[s], TT[s], BB[s], UV[s]
    # nearest EDM vertex for each Blender corner: same position and UV, then best normal
    err = []
    for p, n, u in zip(P, N, uv):
        c = (np.abs(Vi-p).max(1) < 1e-3)
        cu = c & (np.abs(Ui-u).max(1) < 1e-3); c = cu if cu.any() else c
        err.append(np.degrees(np.arccos(np.clip((Ni[c]@n).max(), -1, 1))) if c.any() else 999)
    T = TRI[s[TRI[:, 0]]]; g = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); w = (g*NN[T].mean(1)).sum(1)
    outw = V[T].mean(1) - np.array([100+10*i, 0, 0]); outw = (g*outw).sum(1); big = np.linalg.norm(g, axis=1) > 1e-5; w, outw = w[big], outw[big]    # zero-area slivers from the bisect cut do not count
    # expected tangent per triangle (dP/du, u right) and handedness
    e1, e2 = V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]; d1, d2 = UV[T[:, 1]]-UV[T[:, 0]], UV[T[:, 2]]-UV[T[:, 0]]
    det = d1[:, 0]*d2[:, 1]-d1[:, 1]*d2[:, 0]; ok = np.abs(det) > 1e-9; msg = 'UV degenerate'
    if ok.any():
        du = (e1*d2[:, 1:2]-e2*d1[:, 1:2])[ok]/det[ok, None]; dv = (e2*d1[:, 0:1]-e1*d2[:, 0:1])[ok]/det[ok, None]
        un = lambda a: a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
        ct = (un(du)[:, None]*un(TT[T[ok]])).sum(2); cb = (un(dv)[:, None]*un(BB[T[ok]])).sum(2)
        msg = f'T.dP/du {ct.min():+.2f}..{ct.max():+.2f}  B.dP/dv(EDM v, down) {cb.min():+.2f}..{cb.max():+.2f}  |T| {np.linalg.norm(Ti,axis=1).min():.2f}..{np.linalg.norm(Ti,axis=1).max():.2f}'
        h = np.sign((np.cross(Ni, Ti)*Bi).sum(1)); msg += f'  handed +{int((h>0).sum())}/-{int((h<0).sum())}  T.N max {np.abs((un(Ni)*un(Ti)).sum(1)).max():.3f}'
    else: msg += f' |T| {np.linalg.norm(Ti,axis=1).min():.2f}..{np.linalg.norm(Ti,axis=1).max():.2f} NaN {nan(Ti)} sample T {Ti[0].round(3)} B {Bi[0].round(3)}'
    print(f'{k:22} {t["verts"]:5} {t["loops"]:5} | {uq(np.c_[P,N,uv],3):5} ({uq(np.c_[P,N],3)} pos+n) {len(Vi):5} tris {len(T)}/{t["tris"]} | max {max(err):.3f} mean {np.mean(err):.3f} | agree {int((w>0).sum())}/{len(w)} outward {int((outw>0).sum())}/{len(w)} | {msg}')
