# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Do the wingtip lights ride on the folding panels in the EXPORTED EDM?   python3 check_fold_lights.py F.edm --amend contract_amend.json --log pipe.log
Why: ED's exporter merges fake lights that share a material into one node (R2: 8 lights in 3 nodes); nobody knows whether it keeps each light's own
fold pivot then. Expected places = the `FOLD name spread (..) folded (..)` lines fold_parent_r.py wrote into the build log (Blender axes, 3 decimals).
Every fake light and BANO_1..5 is posed at argument 8 = 0 and 8 = 1 with the parent the file gives it: the riders must be at both logged places, the
others must not move. A merged node with several parents: the parent of a light is the index in its own record, else UNDECIDED.
Exit 0 = all ride, 1 = one does not (fallback: EXPORT-NOTES.md, "Tip lights"), 2 = no usable index."""
import sys, re, json, struct
sys.dont_write_bytecode = True
import numpy as np, check_contract as C
TOL = .002


def expected(log):
    v = r'\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)'; E = {}
    for m in re.finditer(r'^FOLD (\S+)\s+spread '+v+r'\s+folded '+v, open(log, errors='replace').read(), re.M): g = [float(x) for x in m.groups()[1:]]; E[m[1]] = C.edm(g[:3]), C.edm(g[3:])
    return E


def owners(m, group):
    """parent index of each light, from the light's own record: position 3 doubles, uv + size 5 floats, then a u32 = index into the node's parent list.
    Found on the first R3 export (2026-12-23): 0, 1, 2 there, 0 in every node with one parent. None = not a usable index."""
    d = m.path.read_bytes(); own = []
    for f in group:
        at = d.find(struct.pack('<3d', *f['raw'])); k = struct.unpack_from('<I', d, at+44)[0]
        if at < 0 or k >= len(f['parents']): return None
        own.append(k)
    return own


def run(m, am, E):
    """m: check_contract.Model"""
    A = am['fold']['arg']; bad = []; dunno = []; W0, W1 = m.world({})[0], m.world({A: 1.0})[0]; at = lambda W, k, p: (W[k] @ np.r_[p, 1])[:3]
    groups = {}
    for f in m.fake: groups.setdefault(id(f['parents']), []).append(f)
    free = []
    for g in groups.values():
        n, par = len(g), g[0]['parents']; own = [0]*n
        if len(par) > 1:
            own = owners(m, g)
            print(f'merged {g[0]["kind"]} node: {n} lights, {len(par)} parents {[m.e.nodes[k].name for k in par]}, parent index in the lights {own}')
        for i, f in enumerate(g): free.append((f, par if own is None else [par[own[i]]], own is None))
    for name, p in am['fake_lights'].items():
        rides = name in am['fold']['fake_lights']; w0, w1 = E[name] if rides else (C.edm(p['new']),)*2
        q, k, u, d0 = min(((f, k, u, float(np.linalg.norm(at(W0, k, f['raw'])-w0))) for f, ks, u in free for k in ks), key=lambda t: t[3])
        d1 = float(np.linalg.norm(at(W1, k, q['raw'])-w1)); ok = d0 <= TOL and d1 <= TOL
        if not ok: bad.append(name)
        elif u: dunno.append(name)
        free = [t for t in free if t[0] is not q]
        print(f'{"ok  " if ok else "FAIL"} {name:18} {"rides" if rides else "fixed"}  parent {m.e.nodes[k].name!r:36} off by {d0*1000:7.1f} mm spread, {d1*1000:9.1f} mm folded')
    for name in sorted(n for n in m.conn if n.startswith('BANO_')):
        k = m.conn[name].parents[0][0]; a, b = W0[k][:3, 3], W1[k][:3, 3]; w0, w1 = E.get(name, (a, a)); d = max(np.linalg.norm(a-w0), np.linalg.norm(b-w1)); ok = d <= TOL and (name in E) == (name in am['fold']['connectors'])
        if not ok: bad.append(name)
        print(f'{"ok  " if ok else "FAIL"} {name:18} {"rides" if name in E else "fixed"}  off by {d*1000:.1f} mm at worst')
    miss = [n for n in am['fold']['fake_lights'] if n not in E]
    if free or miss: bad.append(f'{len(free)} lights left over, {miss} not in the log')
    return bad, dunno


if __name__ == '__main__':
    a = sys.argv[1:]; am = json.load(open(a[a.index('--amend')+1])); E = expected(a[a.index('--log')+1])
    lost = [n for n in am['fold']['fake_lights'] if n not in E]
    if lost: sys.exit(f'FOLD LIGHTS no FOLD line for {lost} in the log')
    bad, dunno = run(C.Model(a[0]), am, E)
    print('FOLD LIGHTS', f'FAILED: {bad}' if bad else f'UNDECIDED: {dunno}: right only if the game gives each light the parent that fits' if dunno else 'all ride with the panels'); sys.exit(1 if bad else 2 if dunno else 0)
