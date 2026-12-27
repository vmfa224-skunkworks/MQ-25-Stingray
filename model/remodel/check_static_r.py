# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""The folded static mq25_folded.edm, against its report and the aircraft of the same build.
python3 check_static_r.py mq25_folded.edm --aircraft mq25.edm --report mq25_folded.json
S1 no arguments of any kind   S2 materials and textures = the aircraft's   S3 triangle counts   S4 stands on y 0, extents = report   S5 shells
S6 geometry = the aircraft posed at 0 = 3 = 5 = 8 = 1, lifted (every vertex, both ways)   S7 no connectors, no fake lights.  Exit 1 on a failure."""
import sys, json, collections
sys.dont_write_bytecode = True
import numpy as np, check_contract as C
BAD = []
def say(ok, k, t): print(('ok   ' if ok else 'FAIL ')+k+' '+t); BAD.extend([] if ok else [k])
def tris(m, args):
    """visible triangles per material name and their world points"""
    W, vis = m.world(args); n = collections.Counter(); P = []
    for r in m.render:
        F = np.asarray(r.idx).reshape(-1, 3); pv = np.rint(r.v[:, 3]).astype(int) if len(r.parents) > 1 else np.zeros(len(r.v), int); name = m.mats[r.material].get('NAME')
        for k, par in enumerate(r.parents):
            T = F[(pv[F] == k).all(1)]
            if not vis[par[0]] or not len(T): continue
            n[name] += len(T); V = r.v[np.unique(T), :3].astype(float); P.append((np.c_[V, np.ones(len(V))] @ W[par[0]].T)[:, :3])
    return n, np.concatenate(P)


def near(A, B, cap=.02):
    """largest distance from a point of A to the nearest of B, both reduced to 0.1 mm grid points; capped"""
    return float(C.nearest(np.unique(A.round(4), axis=0), B, cap).max())


def main():
    a = sys.argv[1:]; J = json.load(open(a[a.index('--report')+1])); S, N = C.Model(a[0]), C.Model(a[a.index('--aircraft')+1])
    e = S.e; strs = {n.type for n in e.nodes}; d = open(a[0], 'rb').read(); sz = int.from_bytes(d[5:9], 'little'); tab = d[9:9+sz].decode('cp1251', 'replace').split('\0')
    word = [s for s in tab if s.startswith(('model::Arg', 'model::Animated', 'model::Bone', 'model::Lod'))]
    say(not S.args and not word, 'S1', f'arguments {sorted(S.args) or "none"}, animated types in the string table {word or "none"}; node types {dict(collections.Counter(n.type for n in e.nodes))}')
    M = lambda m: {x['NAME']: (x.get('MATERIAL_NAME'), x.get('BLENDING'), sorted(x.get('TEXTURES', []))) for x in m.mats if x.get('NAME')}
    ms, mn = M(S), M(N); diff = [k for k in ms if ms[k] != mn.get(k)]
    say(not diff and set(ms) == set(J['triangles']), 'S2', f'materials {ms}' + (f' DIFFER from the aircraft: {diff}' if diff else ' = the aircraft\'s'))
    pose = {int(k): v for k, v in J['pose'].items()}; ns, P = tris(S, {}); na, Q = tris(N, pose)
    say(all(abs(ns[k]-v) <= max(12, .001*v) for k, v in J['triangles'].items()) and ns.keys() == na.keys() and all(abs(ns[k]-na[k]) <= 12 for k in ns), 'S3', f'triangles {dict(ns)}, blend {J["triangles"]}, aircraft in this pose {dict(na)} (the exporter drops slivers)')
    lo, hi = P.min(0), P.max(0); wl, wh = np.sort([C.edm(J['lo']), C.edm(J['hi'])], axis=0)
    say(abs(lo[1]) <= .002 and np.abs(np.r_[lo-wl, hi-wh]).max() <= .002, 'S4', f'FOLDED WIDTH {hi[2]-lo[2]:.3f} m, HEIGHT {hi[1]-lo[1]:.3f} m, length {hi[0]-lo[0]:.3f} m; lowest y {lo[1]:+.4f}')
    sh = e.groups.get('SHELL_NODES', []); W = S.world({})[0]; V = [(np.c_[m.v[:, :3], np.ones(len(m.v))] @ W[m.parents[0][0]].T)[:, :3] for m in sh]; v = np.concatenate(V) if V else np.zeros((1, 3))+99
    say(len(sh) == J['shells'] and (v.min(0) >= lo-.05).all() and (v.max(0) <= hi+.05).all(), 'S5', f'{len(sh)} shells, {sum(len(m.idx)//3 for m in sh)} triangles, {v.min(0).round(2)}..{v.max(0).round(2)}: {[m.name for m in sh]}')
    Q = Q+[0, J['lift'], 0]; d1, d2 = near(P, Q), near(Q, P); say(max(d1, d2) <= .001, 'S6', f'static against the posed aircraft: worst vertex {d1*1000:.2f} mm, back {d2*1000:.2f} mm')
    say(not S.conn and not S.fake, 'S7', f'connectors {sorted(S.conn) or "none"}, fake lights {len(S.fake)}')
    print(f'STATIC counts: {len(e.nodes)} nodes, {len(S.render)} render nodes, {sum(ns.values())} triangles, {sum(len(r.v) for r in S.render)} vertices, {len(d)} B'); print('STATIC', f'FAILED {BAD}' if BAD else 'ok'); sys.exit(bool(BAD))


if __name__ == '__main__': main()
