#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel contract checker. Line IDs (C01..) = CONTRACT.md in this folder.

Usage: python3 check_contract.py NEW.edm [OLD.edm] [--amend contract_amend.json]   (OLD default: ../out/mq25_v37/mq25.edm = model 0.37)
--amend (file written by build_mq25_r.py) checks the lines amended in CONTRACT.md (what a file does not list is not amended) against the NEW expected values: A1 = C08-C12
connector positions and C40 fake light positions, A2 = C42-C44 real tire sizes on the unchanged wheel bottoms, A3 = C04 length on
the skin without the nose probes, A6 = C20 one added argument (448, store turbine) with its rotation node, A7 = wing fold on
argument 8 (C20, C08/C09 connectors, C30/C31 the two outer wing shells, C40 the four tip fake lights, C41 tip lenses, all riding on it), A8 = C38 one
small extra material (TurbineBlur), A9 = C20 the baked hose arguments 950-952 of model 0.38, A10 = C20 the turbine's flight blades on argument 41 (12 turns). Everything else is checked exactly as without it.
R4 (A11-A14, A17; the amend file has a `carrier` block): nine more arguments, four more connectors, five more shells (all or none), the ground checks at the
PARKED strut value; the Lua's gear numbers come from entry_r4.numbers(), not from the mod's file. New lines: C54 struts, C55 hook point, C56 launch bar and
holdback, C57 steering, C58 wheels, C59 shells over the strut travel, C60 pose of the ground checks. NEW may be a .pkl of blend_model.py: then C35-C37, C39, C40 cannot pass.
Exit 0 = no FAIL, 1 = at least one FAIL. PASS/FAIL = machine-checked; INFO = expected to change with the new shape.
EDM axes: x forward, y up, z right.  Blender axes: x forward, y left, z up  ->  EDM = (bx, bz, -by).
Expected values come from OLD.edm and from mod/V224_Drones/entry.lua (V224_MQ25 block); read-only on both."""
import sys, re, json, math, struct, itertools, collections
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, __import__('os').environ.get('EDMREAD_DIR', '.'))
import edmtol, edmread

GEAR_ARGS = (0, 3, 5)
HOSE_ARGS = {42, 43, 44, 72} | set(range(900, 949)) | {950, 951, 952}   # 950-952: baked shapes of 0.38
FOLD_ARG = 8                                         # A7; no node of 0.37 / R1 / R2 is keyed on it
SHELLS = ['CREW_1', 'FUSELAGE_TOP', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX']
CELL_ARG = {'FRONT_GEAR_BOX': 0, 'RIGHT_GEAR_BOX': 3, 'LEFT_GEAR_BOX': 5}
TOL_POS, TOL_DEG = 0.001, 0.01                       # connectors: 1 mm / 0.01 deg
TOL_LEN, TOL_SPAN, TOL_HGT = 0.15, 0.15, 0.10        # Lua bounds (CONTRACT C04-C06)

_fake = []                                           # (type, offset) of fake-light nodes, filled while parsing
_rr = edmtol.rr
def _record(r, t):
    if 'Fake' in t: _fake.append((t, r.o))
    return _rr(r, t)
edmtol.rr = _record


def parse(path):
    """an EDM, or the pickle blend_model.py makes of a blend"""
    if Path(path).suffix != '.pkl': return edmtol.parse(str(path))
    import pickle
    return pickle.load(open(path, 'rb'))


class Model:
    def __init__(s, path):
        _fake.clear()
        s.path = Path(path); s.e = e = parse(path)
        s.render = [m for m in e.groups['RENDER_NODES'] if m.v is not None]
        s.mats = e.root.materials
        s.conn = {m.name: m for m in e.groups.get('CONNECTORS', [])}
        s.shells = {}                                # name -> first shell; a second one of the same name -> s.shells2 (A7: outer wing)
        s.shells2 = {}
        for m in e.groups.get('SHELL_NODES', []): (s.shells2 if m.name in s.shells else s.shells)[m.name] = m
        s.args = collections.defaultdict(list)       # arg -> [(node, kind, keys)]
        for n in e.nodes:
            for kind in ('posData', 'rotData'):
                for a, keys in getattr(n, kind, []) or []: s.args[a].append((n, kind, keys))
            for a, (k1, k2) in getattr(n, 'scaleData', []) or []: s.args[a].append((n, 'scaleData', k2 or k1))
            for a, rng in getattr(n, 'vis', []) or []: s.args[a].append((n, 'vis', rng))
        s.node_args = [set() for _ in e.nodes]       # args on the node or any ancestor
        for i in range(len(e.nodes)):
            j = i
            while j is not None:
                n = e.nodes[j]
                for kind in ('posData', 'rotData', 'scaleData', 'vis'):
                    s.node_args[i].update(a for a, *_ in getattr(n, kind, []) or [])
                j = None if n.parent == j else n.parent
        s._W = {}
        s.fake = s._read_fake() if s.path.suffix != '.pkl' else []

    def world(s, args):
        k = tuple(sorted(args.items()))
        if k not in s._W: s._W[k] = edmread.world(s.e, args)
        return s._W[k]

    def verts(s, args, material=None, visible=True):
        """posed render vertices -> (Nx3 world points, N node ids). material = material NAME."""
        W, vis = s.world(args); P, I = [], []
        for m in s.render:
            if material and s.mats[m.material].get('NAME') != material: continue
            if len(m.parents) > 1:
                pv = np.rint(m.v[:, 3]).astype(int); groups = [(q[0], pv == k) for k, q in enumerate(m.parents)]
            else:
                groups = [(m.parents[0][0], np.ones(len(m.v), bool))]
            used = np.zeros(len(m.v), bool); used[m.idx] = True
            for node, sel in groups:
                sel = sel & used
                if not sel.any() or (visible and not vis[node]): continue
                V = m.v[sel, :3].astype(float)
                P.append((np.c_[V, np.ones(len(V))] @ W[node].T)[:, :3]); I.append(np.full(len(V), node))
        if not P: return np.zeros((0, 3)), np.zeros(0, int)
        return np.concatenate(P), np.concatenate(I)

    def tris(s): return sum(len(m.idx) // 3 for m in s.render)

    def _read_fake(s):
        d = s.path.read_bytes(); r = edmread.R(d)
        sz = struct.unpack_from('<I', d, 5)[0]; r.strings = [x.decode('cp1251', 'replace') for x in d[9:9 + sz].split(b'\0')]
        out = []
        for t, at in list(_fake):
            r.o = at; edmread.read_base(r, t)
            r.u32(); mat = r.u32(); c = r.u32(); spot = 'Spot' in t
            # parent list, as in a RenderNode: one parent = (node, i32); several = (node, 2 x i32) as far as known. Spots carry 20 bytes per entry.
            # Which layout a merged node really has is settled by what follows: a sane light count and sane first position.
            for stride in ((20, 24, 12) if spot else (8, 12, 20)):
                at2 = r.o + stride * c; n = struct.unpack_from('<I', d, at2)[0]; par = [struct.unpack_from('<I', d, r.o + stride * k)[0] for k in range(c)]
                p0 = struct.unpack_from('<3d', d, at2 + 4)
                if 0 < n < 100 and all(abs(x) < 50 and x == x for x in p0) and all(k < len(s.e.nodes) for k in par): break
            else: raise ValueError(f'{t}: parent list of {c} not understood')
            r.o = at2 + 4; group = []
            for _ in range(n):
                start = r.o; p = np.array(r.f('<3d')); f = r.f('<5f'); r.o = start + (65 if spot else 48)
                group.append(dict(kind='spot' if spot else 'omni', raw=p, u=round(f[0], 3), size=round(f[4], 3), dir=None, mat=mat if spot else None, parents=par))
            for g in group:
                if spot: g['rawdir'] = np.array(r.f('<3f'))
                g['at'] = []                         # (node, world position, world direction) at rest for every possible parent
                for k in par:
                    W = s.world({})[0][k]; R = W[:3, :3] / np.linalg.norm(W[:3, :3], axis=0)
                    g['at'].append((k, (W @ np.r_[g['raw'], 1])[:3], R @ g['rawdir'] if spot else None))
                g['node'], g['pos'], g['dir'] = g['at'][0]
            out += group
        return out


# ---------------------------------------------------------------- reporting
FAILS = []
def line(cid, ok, text):
    ok = None if ok is None else bool(ok)            # a numpy False is not False
    tag = 'INFO' if ok is None else ('PASS' if ok else 'FAIL')
    if ok is False: FAILS.append(cid)
    print(f'{cid} {tag}  {text}')
def guard(cid, fn):
    try: fn()
    except Exception as ex: line(cid, False, f'check could not run: {type(ex).__name__}: {ex}')
def r3(v): return '(' + ', '.join(f'{x:.3f}' for x in v) + ')'


def lua_block():
    t = (REPO / 'mod' / 'V224_Drones' / 'entry.lua').read_text()
    i = t.index("drone{ name = 'V224_MQ25'"); b = t[i:t.index("drone{ name = 'V224_T_MQ25B'", i)]
    b = re.sub(r'--[^\n]*', '', b)
    num = lambda k: float(re.search(r'\b%s\s*=\s*(-?[\d.]+)' % k, b).group(1))
    vec = lambda k: [float(x) for x in re.search(r'\b%s\s*=\s*\{([^{}]*)\}' % k, b).group(1).split(',')]
    L = {k: num(k) for k in ('length', 'span', 'height', 'nose_wheel', 'main_wheel')}
    L.update({k: vec(k) for k in ('nose_gear', 'main_gear', 'nozzle')})
    L['refuel'] = [float(x) for x in re.search(r'refueling_points\s*=\s*\{.*?pos\s*=\s*\{([^{}]*)\}', b, re.S).group(1).split(',')]
    L['shape'] = re.search(r"shape\s*=\s*'(\w+)'", b).group(1)
    return L


def basis(M):
    R = M[:3, :3]; s = np.linalg.norm(R, axis=0); return R / np.where(s == 0, 1, s), s
def angle(A, B):
    R = A.T @ B
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return math.degrees(math.atan2(np.linalg.norm(v) / 2, (np.trace(R) - 1) / 2))

POSES = [('rest', {}), ('gear down', {0: 1, 3: 1, 5: 1}), ('42=0.04', {42: 0.04}), ('42=0.5', {42: 0.5}), ('42=0.9', {42: 0.9}),
         ('42=1', {42: 1}), ('42=1 43=+1', {42: 1, 43: 1}), ('42=1 43=-1', {42: 1, 43: -1}), ('42=1 44=+1', {42: 1, 44: 1}),
         ('42=1 44=-1', {42: 1, 44: -1}), ('42=1 43=+1 44=-1', {42: 1, 43: 1, 44: -1}), ('72=1 42=0.8', {72: 1, 42: 0.8}),
         ('42=1 948=1', {42: 1, 948: 1}), ('42=1 900..947=0.3', {42: 1, **{a: 0.3 for a in range(900, 948)}})]


def connector_world(m, name, args):
    W, _ = m.world(args); return W[m.conn[name].parents[0][0]]

def chain_sig(m, i):
    out = []
    while i is not None:
        n = m.e.nodes[i]
        a = tuple(sorted((k, x) for k in ('posData', 'rotData', 'scaleData', 'vis') for x, *_ in getattr(n, k, []) or []))
        if a: out.append((n.name, a))
        i = None if n.parent == i else n.parent
    return tuple(out)


BAKED_NODE = re.compile(r'^a[rl]_mq25_hose_(j\d+|payout_)(slinky|droop|whip)$')


def hose_nodes(m):
    """signature of every node that lives under a hose argument: key = (names to root, type, anim kinds+args)"""
    out = collections.defaultdict(list)
    for i, n in enumerate(m.e.nodes):
        if not (m.node_args[i] & HOSE_ARGS): continue
        path, j = [], i
        while j is not None:
            nm = m.e.nodes[j].name or ''
            if not BAKED_NODE.match(nm): path.append(nm)     # inserted baked-shape nodes (A9) do not count in the path
            j = None if m.e.nodes[j].parent == j else m.e.nodes[j].parent
        if BAKED_NODE.match(n.name or ''): continue          # they are checked by C20 (check_baked)
        nums, shape = [], []
        for k in ('bmat', 'pos', 'q1', 'scale'):
            if hasattr(n, k): nums += list(np.ravel(getattr(n, k)))
        for k in ('posData', 'rotData', 'scaleData', 'vis'):
            for a, data in getattr(n, k, []) or []:
                if k == 'scaleData': data = data[1] or data[0]
                shape.append((k, a, len(data)))
                for key in data:
                    nums += [key[0], key[1]] if k == 'vis' else [key[0], *np.ravel(key[1])]
        out[(tuple(path), n.type, tuple(shape))].append(np.nan_to_num(np.array(nums, float), posinf=1e30, neginf=-1e30))
    for v in out.values(): v.sort(key=lambda a: tuple(np.round(a, 3)))
    return out


def nearest(A, B, window=0.02):
    """for each point of A the distance to the nearest point of B, capped at window (x-sorted sweep; no scipy here)"""
    out = np.full(len(A), float(window))
    if not len(A) or not len(B): return out
    A = np.asarray(A); B = np.unique(np.round(B, 6), axis=0); B = B[np.argsort(B[:, 0], kind='stable')]
    U, inv = np.unique(np.round(A, 6), axis=0, return_inverse=True)      # sorted by x first
    res = np.full(len(U), float(window))
    for i in range(0, len(U), 64):
        a = U[i:i + 64]
        lo, hi = np.searchsorted(B[:, 0], [a[:, 0].min() - window, a[:, 0].max() + window])
        if hi <= lo: continue
        d = a[:, None, :] - B[None, lo:hi, :]
        res[i:i + 64] = np.minimum(res[i:i + 64], np.sqrt((d * d).sum(2).min(1)))
    return res[np.ravel(inv)]


def check_spin(m, a, spec):
    """A6 (448, one turn) and A10 (41, 12 turns): argument a turns exactly one node, about one axis, steadily, spec['deg'] degrees in total over 0..1.
    A key list thinned by the exporter fails: a step of 180 deg has no direction, a larger one runs backward (edm_restore_turbine_keys.py repairs it)"""; am = spec.get('amendment', 'A6')
    A = m.args.get(a, []); names = [n.name for n, _, _ in A]
    if len(A) != 1 or A[0][1] != 'rotData' or names[0] != spec['node']: return False, f'arg {a} ({am}): want one rotation on {spec["node"]}, got {[(n.name, k) for n, k, _ in A]}'
    keys = A[0][2]; f = [k[0] for k in keys]; q = lambda x: np.array(edmread.interp(keys, x, edmread.qslerp), float)[:4]
    if f[0] > 1e-4 or f[-1] < 1 - 1e-4: return False, f'arg {a} ({am}): keys {f[0]:.2f}..{f[-1]:.2f} do not cover 0..1'
    X = sorted({0.0, 1.0} | {x for x in f if 0 < x < 1}); Q = [q(x) for x in X]; Q = [x / np.linalg.norm(x) for x in Q]
    for i in range(1, len(Q)):
        if Q[i] @ Q[i - 1] < 0: Q[i] = -Q[i]
    step = [2 * math.degrees(math.acos(min(1.0, float(x @ y)))) for x, y in zip(Q, Q[1:])]; cum = np.r_[0, np.cumsum(step)]
    # one steady turn about one axis = a great circle: the angle from the start is the sum of the steps
    back = any(abs(float(Q[0] @ x) - math.cos(math.radians(c) / 2)) > 2e-3 for x, c in zip(Q, cum))
    late = max(abs(c - spec['deg'] * x) for x, c in zip(X, cum))              # steady: the angle at every key follows the argument
    ok = abs(sum(step) - spec['deg']) <= 1.0 and max(step) < 179 and not back and late <= 1.0
    return ok, f'arg {a} ({am}) turns {names[0]} by {sum(step):.1f} deg over 0..1 in {len(step)} steps of at most {max(step):.0f} deg (want {spec["deg"]}, every step < 180){" and REVERSES or wobbles" if back else ""}{f"; NOT STEADY, off by {late:.0f} deg" if late > 1 else ""}; keys {f[0]:.2f}..{f[-1]:.2f}'


def tire_fits(P, want, off, T):
    """A2: in the tire's own slice nothing sticks out below the circle of the wanted diameter, and the tread follows that circle at
    least 55 deg to both sides of the contact point (a smaller tire on the same contact point leaves it after about 25 deg)"""
    R_ = T['dia'] / 2; ax = want[1] + R_
    s = P[(np.abs(P[:, 2] - want[2] - off) <= T['width'] / 2 + 0.005) & (P[:, 1] <= ax - 0.3 * R_) & (np.abs(P[:, 0] - want[0]) <= 1.5 * R_)]
    if not len(s): return False, 'no tire there'
    r = np.hypot(s[:, 0] - want[0], s[:, 1] - ax); th = np.degrees(np.arctan2(s[:, 0] - want[0], ax - s[:, 1]))[np.abs(r - R_) <= 0.01]
    if not len(th): return False, 'no tread on the circle'
    return bool(th.min() <= -55 and th.max() >= 55), f'tread on the circle from {th.min():.0f} to {th.max():+.0f} deg'


BAKE_FILE = Path(__import__('os').environ.get('HOSE_BAKE', 'hose_bake.json'))
def check_baked(m, a, table, bake=None):
    """A9 (from the hose job's check_contract_r1h38.py): baked hose shape argument a = nodes ar_mq25_hose_j<j><table> for every non-zero joint column
    of the bake file + al_mq25_hose_payout_<table>, every one with the table's keys"""
    T = next(t for t in json.loads(Path(bake or BAKE_FILE).read_text())['tables'] if t['name'] == table and t['arg'] == a); kt = T['keys']
    want = {f"ar_mq25_hose_j{j + 1}{table}" for j in range(len(T['joints'])) if any(abs(v) > 0 for v in T['joints'][j])} | {f"al_mq25_hose_payout_{table}"}
    A = m.args.get(a, []); got = {n.name for n, _, _ in A}
    kinds = {(n.name.startswith('ar_') and k == 'rotData') or (n.name.startswith('al_') and k == 'posData') for n, k, _ in A}
    badkeys = [n.name for n, _, keys in A if len(keys) != len(kt) or max(abs(x[0] - y) for x, y in zip(keys, kt)) > 1e-5]
    return got == want and kinds == {True} and not badkeys, (f"arg {a} ({table}, baked): {len(A)} animated nodes (want {len(want)}: {len(want) - 1} joints + payout), missing "
            f"{sorted(want - got)[:3] or 'none'}, extra {sorted(got - want)[:3] or 'none'}, nodes without all {len(kt)} table keys {len(badkeys)}")


def vis_nodes(A, spec):
    """nodes an argument shows or hides, beside those it moves: exactly the ones the build lists (R6: turbine states on 4 and 8), none in older files"""
    got, want = sorted(n.name for n, k, _ in A if k == 'vis'), sorted(spec.get('vis', [])); return [] if got == want else [f'visibility nodes {got}, want {want}']


def check_fold(m, a, spec):
    """A7: argument a turns exactly the two fold pivots, 0 = spread (also below 0), 1 = folded by spec['deg'], one steady turn each"""
    A = m.args.get(a, []); bad = vis_nodes(A, spec); A = [x for x in A if x[1] != 'vis']; got = sorted(n.name for n, _, _ in A); txt = []
    if got != sorted(spec['nodes']) or any(k != 'rotData' for _, k, _ in A): return False, f'arg {a} (A7 wing fold): want one rotation on each of {spec["nodes"]}, got {[(n.name, k) for n, k, _ in A]}'
    for n, _, keys in A:
        q = lambda x: np.array(edmread.interp(keys, x, edmread.qslerp), float)[:4]
        if keys[0][0] > 1e-4 or keys[-1][0] < 1 - 1e-4: bad.append(f'{n.name} keys {keys[0][0]:.2f}..{keys[-1][0]:.2f} do not cover 0..1')
        turn = lambda x, y: 2 * math.degrees(math.acos(min(1.0, abs(float(q(x) @ q(y)) / np.linalg.norm(q(x)) / np.linalg.norm(q(y))))))
        half = [turn(i / 10, (i + 1) / 10) for i in range(10)]; tot = turn(0, 1); txt.append(f'{n.name} {sum(half):.1f} deg')
        if turn(-1, 0) > .01: bad.append(f'{n.name} is not spread at -1')
        if abs(tot - spec['deg']) > .1 or abs(sum(half) - tot) > .1: bad.append(f'{n.name} turns {tot:.1f} / {sum(half):.1f} deg, want {spec["deg"]}')
    P0, P1 = m.verts({a: 0})[0], m.verts({a: 1})[0]; w0, w1 = np.ptp(P0[:, 2]), np.ptp(P1[:, 2])
    if not (w0 > 22 and w1 < 10.5 and P1[:, 1].max() > 2.5): bad.append('the panels do not fold up over the body')
    return not bad, f'arg {a} (A7 wing fold): ' + ', '.join(txt) + f'; 0 = spread {w0:.2f} m wide, 1 = folded {w1:.2f} m wide, top y {P1[:, 1].max():.2f}' + ('; ' + '; '.join(bad) if bad else '')


def turn_table(keys, X):
    """running angle (deg, sign from the first moving step about its own axis) at the argument values X, and the axis"""
    q = lambda x: (lambda v: v/np.linalg.norm(v))(np.array(edmread.interp(keys, x, edmread.qslerp), float)[:4]); Q = [q(x) for x in X]; ax = None; out = [0.0]
    for a, b in zip(Q, Q[1:]):
        w = np.array([a[0]*b[0]+a[1:]@b[1:], *(a[0]*b[1:]-b[0]*a[1:]-np.cross(a[1:], b[1:]))]); w = -w if w[0] < 0 else w; s = np.linalg.norm(w[1:]); g = math.degrees(2*math.atan2(s, w[0]))
        if s > 1e-6 and ax is None: ax = w[1:]/s
        out.append(out[-1]+(0 if s <= 1e-6 else g*np.sign(w[1:]@ax)))
    return np.array(out), ax


def check_carrier_arg(m, a, spec):
    """A11: argument a moves exactly the nodes of the build, all keys from lo (or below) to 1; a plain turn has the wanted angles (sign about local +Y)"""
    A = m.args.get(a, []); seen = vis_nodes(A, spec); A = [x for x in A if x[1] != 'vis']; got = {n.name: 'rot' if k == 'rotData' else 'pos' if k == 'posData' else k for n, k, _ in A}; bad = [] if got == spec['nodes'] and len(A) == len(got) else [f'nodes {got}, want {spec["nodes"]}']
    bad += seen
    for n, k, keys in A:
        if keys[0][0] > spec['lo']+1e-4 or keys[-1][0] < 1-1e-4: bad.append(f'{n.name} keys {keys[0][0]:.2f}..{keys[-1][0]:.2f} do not cover {spec["lo"]}..1')
    txt = ''
    if 'sweep' in spec and A and A[0][1] == 'rotData':
        X = np.linspace(-1, 1, 81); t, ax = turn_table(A[0][2], X); t = t if ax is None or ax[1] > 0 else -t; t = t-t[40]; g = [t[0], t[40], t[80]]; txt = '; turns to %.2f / %.2f / %.2f deg at -1 / 0 / 1' % tuple(g)
        if ax is None or abs(abs(ax[1])-1) > 1e-4 or max(abs(x-y) for x, y in zip(g, spec['sweep'])) > .05: bad.append(f'want {[round(x, 2) for x in spec["sweep"]]} about the local Y axis')
        w = np.interp(X, [-1, 0, 1], spec['sweep']); late = np.abs(t-w).max()
        if late > .1: bad.append(f'not steady: off by {late:.2f} deg')
    for n, k, keys in A if 'turns' in spec else ():
        T = spec['turns'].get(n.name)
        if k != 'rotData' or not T: continue                 # the node set is judged above
        X = np.linspace(-1, 1, 401); t, ax = turn_table(keys, X); t = t if ax is None or ax[1] > 0 else -t; t = t-t[200]; w = np.interp(X, *zip(*T)); late = float(np.abs(t-w).max())
        txt += f'; {n.name[8:]} ' + ' '.join(f'{np.interp(x, X, t):.1f}@{x:g}' for x, _ in T[1:])
        if ax is None or abs(abs(ax[1])-1) > 1e-4 or late > .1: bad.append(f'{n.name}: want {T} about the local Y axis, off by {late:.2f} deg')
    return not bad, f'arg {a} (A11 carrier): {len(A)} moving nodes{txt}' + ('; ' + '; '.join(bad) if bad else '')


def edm(p): return np.array([p[0], p[2], -p[1]], float)          # Blender -> EDM axes


def main():
    argv = sys.argv[1:]; AM = None
    if '--amend' in argv:
        i = argv.index('--amend')
        if i + 1 >= len(argv): sys.exit(__doc__)
        AM = json.loads(Path(argv[i + 1]).read_text()); print(f'AMENDED by {argv[i + 1]} (CONTRACT.md A1-A10, as far as the file lists them)'); del argv[i:i + 2]
    if not argv: sys.exit(__doc__)
    new_p = argv[0]; old_p = argv[1] if len(argv) > 1 else str(HERE.parent / 'out' / 'mq25_v37' / 'mq25.edm')
    N, O, L = Model(new_p), Model(old_p), lua_block(); K = AM.get('carrier') if AM else None
    print(f'NEW {new_p}\nOLD {old_p}\n')
    down = {0: 1, 3: 1, 5: 1}; ground = L['main_gear'][1] - L['main_wheel'] / 2; carrier_args = set()
    if K:                                            # A13: everything about the ground is measured with the struts at the parked value; the Lua points are the extended wheel bottoms
        import entry_r4
        E = entry_r4.numbers(); down.update({int(a): v for a, v in K['parked'].items()}); carrier_args = {int(a) for a, v in AM['added_args'].items() if v.get('carrier')}; ground = K['ground']
        same = all(abs(E['strokes'][g][s] - K['strokes'][g][s]) < 1e-9 for g in ('nose', 'main') for s in ('reversal', 'normal')) and abs(E['ground'] - ground) < 1e-9 and abs(E['bar'] - K['bar_connected']) < 1e-9 and all(abs(E['wheels'][g] - AM['tires'][g]['dia']) < 1e-9 for g in ('nose', 'main'))
        for g, w in (('nose', 'nose_wheel'), ('main', 'main_wheel')): L[w] = E['wheels'][g]; L[g + '_gear'] = [E[g][0], ground + L[w] / 2, E[g][2]]
        line('C60', same, f'ground checks (C32, C42-C45) at the parked struts {({int(a): round(v, 4) for a, v in K["parked"].items()})} (A13); strokes, tire diameters, bar value of this build = layout.py now (entry_r4.numbers(), from {E["strokes_from"]}){"" if same else ": DIFFERENT, layout.py has changed since the build"}')

    line('C01', Path(new_p).name == L['shape'] + '.edm', f'file name {Path(new_p).name} (Lua shape = {L["shape"]!r})')
    pts, _ = N.verts(down); old_pts, _ = O.verts(down)
    lo, hi, olo, ohi = pts.min(0), pts.max(0), old_pts.min(0), old_pts.max(0)
    line('C02', abs(lo[2] + hi[2]) <= 0.02, f'left/right symmetric extent about z = 0: z {lo[2]:.3f} .. {hi[2]:.3f}')
    for cid, name, k, lua, tol in (('C04', 'length', 0, L['length'], TOL_LEN), ('C05', 'span', 2, L['span'], TOL_SPAN), ('C06', 'height (gear down)', 1, L['height'], TOL_HGT)):
        v = hi[k] - lo[k]
        if AM and cid == 'C04':                      # A3: vertices of the thin nose probes do not count
            pr = AM['probes']; probe = np.zeros(len(pts), bool)
            for y, z in pr['yz']: probe |= (pts[:, 0] > L['length'] / 2 - 0.25) & (np.hypot(pts[:, 2] + y, pts[:, 1] - z) <= pr['radius'])
            skin = pts[~probe]; v = skin[:, 0].max() - skin[:, 0].min(); tip = pts[probe, 0].max(initial=-99)
            ok = abs(v - lua) <= tol and abs(v - AM['skin_length']) <= 0.02 and tip <= pr['max_x']
            line(cid, ok, f'length on the skin, probes left out (A3) {v:.3f} m, Lua {lua} +/- {tol}, built {AM["skin_length"]:.3f}; {int(probe.sum())} probe vertices reach x {tip:.3f} (limit {pr["max_x"]}); overall {hi[k] - lo[k]:.3f}')
            continue
        line(cid, abs(v - lua) <= tol, f'{name} {v:.3f} m, Lua {lua} +/- {tol} (old {ohi[k] - olo[k]:.3f})')
    line('C07', None, f'bounds gear down new {r3(lo)}..{r3(hi)} | old {r3(olo)}..{r3(ohi)}')

    # ---- connectors C08..C16
    order = ['BANO_1', 'BANO_2', 'BANO_3', 'BANO_4', 'BANO_5', 'Engine_1', 'REFUEL_DROGUE', 'Pylon1', 'Drogue1']
    for i, name in enumerate(order):
        cid = f'C{8 + i:02d}'
        def fn(name=name, cid=cid):
            if name not in N.conn: return line(cid, False, f'connector {name} MISSING')
            worst_p = worst_a = worst_s = 0.0; where = ''
            want = edm(AM['connectors'][name]['new']) if AM and name in AM['connectors'] else None      # A1
            for pname, a in POSES:
                A, B = connector_world(N, name, a), connector_world(O, name, a)
                (Ra, sa), (Rb, sb) = basis(A), basis(B)
                dp, da, ds = float(np.linalg.norm(A[:3, 3] - (B[:3, 3] if want is None else want))), angle(Rb, Ra), float(np.abs(sa - sb).max())
                if dp > worst_p: where = pname
                worst_p, worst_a, worst_s = max(worst_p, dp), max(worst_a, da), max(worst_s, ds)
            pn, po = chain_sig(N, N.conn[name].parents[0][0]), chain_sig(O, O.conn[name].parents[0][0])
            fold = bool(AM) and name in AM.get('fold', {}).get('connectors', [])        # A7: rides on the outer wing panel; the poses above leave the fold at 0
            chain_ok = pn == po if not fold else [a for _, a in pn] == [(('rotData', AM['fold']['arg']),)]
            ok = worst_p <= TOL_POS and worst_a <= TOL_DEG and worst_s <= 1e-4 and chain_ok
            p = connector_world(N, name, {})[:3, 3]
            line(cid, ok, f'{name} at rest {r3(p)}; over {len(POSES)} poses dpos {worst_p * 1000:.2f} mm{" (" + where + ")" if worst_p > TOL_POS else ""}, '
                          f'daxes {worst_a:.4f} deg, dscale {worst_s:.5f}, parent chain {("on the fold pivot " + pn[0][0] + " as amended (A7)") if fold and chain_ok else "same" if pn == po else "DIFFERENT " + str([x[0] for x in pn])}'
                          + ('' if want is None else f' | amended (A1): expected {r3(want)}, was {r3(connector_world(O, name, {})[:3, 3])}'))
        guard(cid, fn)
    miss, extra = sorted(set(O.conn) - set(N.conn)), sorted(set(N.conn) - set(O.conn))
    if K: miss += [c for c in K['connector_args'] if c not in N.conn]; extra = [c for c in extra if c not in K['connector_args']]
    line('C17', not miss and not (K and extra), f'connector set: {len(N.conn)} (old {len(O.conn)}{f" + 4 of the carrier round (A12)" if K else ""}), missing {miss or "none"}, extra {extra or "none"}')
    for name, want in (K['connector_args'] if K else {}).items():
        def fn(name=name, want=want):
            got = N.node_args[N.conn[name].parents[0][0]]; stay = [a for a in sorted(carrier_args) if np.abs(connector_world(N, name, {**down, a: 1}) - connector_world(N, name, {**down, a: 0})).max() > 1e-6]
            line('C17', got == set(want) and set(stay) == set(want) & carrier_args, f'{name}: parents move with arguments {sorted(got)} (want {sorted(want)}); of the carrier arguments it follows {stay}')
        guard('C17', fn)
    if K:
        w = max((float(np.abs(connector_world(N, c, {a: v}) - connector_world(N, c, {})).max()), c, a) for c in order if c in N.conn for a in carrier_args for v in (-1, 1)); line('C17', w[0] < 1e-9, f'the 9 old connectors do not move with any of {sorted(carrier_args)}: worst {w[0]:.1e} ({w[1]}, argument {w[2]})')

    def c18():
        for pname, a in (('42=1', {42: 1}),):
            p = connector_world(N, 'Drogue1', a)[:3, 3]; d = float(np.linalg.norm(p - L['refuel']))
            line('C18', d <= 0.005, f'Drogue1 at {pname} {r3(p)} vs Lua refueling_points {L["refuel"]}: {d * 1000:.2f} mm (limit 5 mm)')
    guard('C18', c18)
    def c19():
        p = connector_world(N, 'Engine_1', {})[:3, 3]; d = float(np.linalg.norm(p - L['nozzle']))
        line('C19', d <= 0.005, f'Engine_1 {r3(p)} vs Lua nozzle {L["nozzle"]}: {d * 1000:.2f} mm')
    guard('C19', c19)

    # ---- arguments
    na, oa = set(N.args), set(O.args)
    added = {int(a): v for a, v in AM.get('added_args', {}).items()} if AM else {}                    # A6
    baked = {int(a): v for a, v in AM.get('baked_hose', {}).get('args', {}).items()} if AM else {}       # A9
    baked.update({a: v['table'] for a, v in added.items() if v.get('baked')}); need = [a for a, v in added.items() if v.get('baked')] or (list(baked) if baked and AM['baked_hose']['required'] else [])
    if need or na & set(baked): added.update({a: added.get(a, {'baked': True, 'table': v}) for a, v in baked.items()})      # one of them there = all of them must be
    elif baked: line('C20', None, f'NO baked hose in this model: arguments {sorted(baked)} (0.38, A9) are allowed but absent')
    oa = oa | set(added)
    miss, extra = sorted(oa - na), sorted(na - oa)
    chain_miss = [a for a in miss if 900 <= a <= 948]
    msg = f'argument list: {len(na)} args (old {len(O.args)}{f" + amended ({', '.join(sorted({v.get('amendment', 'A9') for v in added.values()}, key=lambda x: int(x[1:])))}) {sorted(added)}" if added else ""}), missing {miss or "none"}, extra {extra or "none"}'
    if chain_miss: msg += f'\n          HOSE CHAIN ARGUMENTS MISSING: {len(chain_miss)} of 49 (900-947 joints + 948 payout) - this model has no hose chain'
    line('C20', not miss and not extra, msg)
    for a, spec in sorted(added.items()):
        fn = (lambda a=a, s=spec: check_baked(N, a, s['table'], s.get('bake'))) if spec.get('baked') else (lambda a=a, s=spec: check_fold(N, a, s)) if spec.get('fold') else (lambda a=a, s=spec: check_carrier_arg(N, a, s)) if spec.get('carrier') else (lambda a=a, s=spec: check_spin(N, a, s))
        guard('C20', lambda fn=fn: line('C20', *fn()))
        if spec.get('carrier') and spec.get('deg'): guard('C20', lambda a=a, s=spec: line('C20', *check_spin(N, a, s)))      # wheels: a thinned list has no direction

    for cid, a, label in (('C21', 0, 'nose'), ('C22', 3, 'right main'), ('C23', 5, 'left main')):
        def fn(cid=cid, a=a, label=label):
            anim = [x for x in N.args.get(a, []) if x[1] != 'vis']
            if not anim: return line(cid, False, f'arg {a} ({label} gear): no animation')
            bad = []
            for n, kind, keys in anim:
                f = [k[0] for k in keys]
                if abs(f[0] + 1) > 1e-4 or abs(f[-1] - 1) > 1e-4: bad.append(f'{n.name} key range {f[0]:.2f}..{f[-1]:.2f}')
                lerp = edmread.qslerp if kind == 'rotData' else (lambda x, y, t: np.array(x) + (np.array(y) - np.array(x)) * t)
                v = [np.array(edmread.interp(keys, q, lerp), float)[:4] for q in (-1, 0)]
                if not np.allclose(v[0], v[1], atol=1e-3): bad.append(f'{n.name} value differs between arg -1 and 0')
            def cen(val):
                g = {**down, 0: val, 3: val, 5: val}; P, I = N.verts(g)
                sel = np.array([a in N.node_args[i] for i in I]); return P[sel].mean(0), len(P[sel])
            (up, nu), (dn, nd) = cen(0), cen(1)
            d = up - dn; side = {0: 0, 3: 1, 5: -1}[a]
            rose = d[1] > 0.2
            if not rose: bad.append('geometry does not rise from arg 1 (down) to arg 0 (up)')
            if side and not abs(dn[2] - side * abs(dn[2])) < 1e-6: bad.append(f'arg {a} is on the wrong side (z {dn[2]:.2f})')
            line(cid, not bad, f'arg {a} = {label} gear, 1 = down, 0 = up; {len(anim)} animated node(s); arg 0 minus arg 1 centroid '
                               f'(fwd {d[0]:+.2f}, up {d[1]:+.2f}, right {d[2]:+.2f}) m' + ('; ' + '; '.join(bad) if bad else ''))
        guard(cid, fn)

    # ---- hose rig
    HN, HO = hose_nodes(N), hose_nodes(O)
    def sub(d, lo_, hi_): return {k: v for k, v in d.items() if any(lo_ <= a <= hi_ for _, a, _n in k[2])}
    def cmp_nodes(cid, lo_, hi_, what, src_n, src_o):
        a, b = sub(src_n, lo_, hi_), sub(src_o, lo_, hi_)
        miss = set(b) - set(a); extra = set(a) - set(b); diff = []
        for k in set(a) & set(b):
            if len(a[k]) != len(b[k]) or any(x.shape != y.shape or not np.allclose(x, y, atol=1e-4, rtol=0) for x, y in zip(a[k], b[k])): diff.append(k[0][0])
        cnt = sum(map(len, b.values()))
        line(cid, bool(b) and not miss and not extra and not diff, f'{what}: {sum(map(len, a.values()))} animated nodes (old {cnt}), missing {len(miss)}, extra {len(extra)}, '
             f'keys/base transform different {len(diff)}' + (f' e.g. {sorted(k[0][0] for k in miss)[:4] or diff[:4]}' if miss or diff else ''))
    guard('C24', lambda: cmp_nodes('C24', 42, 44, 'args 42/43/44 (hose trail, pitch, yaw)', HN, HO))
    guard('C25', lambda: cmp_nodes('C25', 72, 72, 'arg 72 (store lamps)', HN, HO))
    guard('C26', lambda: cmp_nodes('C26', 900, 947, 'args 900-947 (24 hose joints)', HN, HO))
    guard('C27', lambda: cmp_nodes('C27', 948, 948, 'arg 948 (payout)', HN, HO))
    def c28():
        worst, wp, ncnt = 0.0, '', 0
        for pname, a in POSES:
            P, I = N.verts(a, 'Drogue'); Q, J = O.verts(a, 'Drogue')
            P2 = P[[bool(N.node_args[i] & HOSE_ARGS) for i in I]] if len(P) else P
            Q2 = Q[[bool(O.node_args[i] & HOSE_ARGS) for i in J]] if len(Q) else Q
            d = max(nearest(P2, Q2).max(initial=0), nearest(Q2, P2).max(initial=0),
                    nearest(Q[[not (O.node_args[i] & HOSE_ARGS) for i in J]], P).max(initial=0))   # old static lamp glass must still be there
            ncnt = max(ncnt, len(Q2))
            if d > worst: worst, wp = float(d), pname
        line('C28', worst <= TOL_POS, f'hose/basket/lamp geometry (material Drogue) over {len(POSES)} poses: worst vertex mismatch {worst * 1000:.2f} mm (capped at 20 mm)'
             + (f' at {wp}' if worst > TOL_POS else f' ({ncnt} vertices)'))
    guard('C28', c28)
    def c29():
        W, _ = N.world({42: 1}); i = next(n.idx for n in N.e.nodes if n.name == 'ar_mq25_swing43'); p = W[i][:3, 3]
        line('C29', float(np.linalg.norm(p - [-1.8, -0.84, -3.5])) <= TOL_POS, f'store-exit pivot (ar_mq25_swing43) {r3(p)} vs (-1.800, -0.840, -3.500)')
    guard('C29', c29)

    # ---- shells
    names = [m.name for m in N.e.groups.get('SHELL_NODES', [])]
    twice = AM.get('fold', {}).get('shells', []) if AM else []                     # A7: outer half of each wing cell = a second shell of the same name
    five = sorted(K['shell_args']) if K else []; five = five if set(five) & set(names) else []      # A17: the complete set or none
    if K and not five: line('C30', None, 'none of the five carrier cells (A17): pack without the Lua damage cells')
    line('C30', sorted(names) == sorted(SHELLS + twice + five), f'collision shells ({len(names)}): {names}; missing {sorted(set(SHELLS) - set(names)) or "none"}, extra {sorted(set(names) - set(SHELLS) - set(five)) or "none"}' + (f'; carrier cells (A17) {five}' if five else '') + (f'; amended (A7): {twice} twice' if twice else ''))
    def c31():
        bad = []
        for s in SHELLS:
            if s not in N.shells: bad.append(s + ' missing'); continue
            got = N.node_args[N.shells[s].parents[0][0]]; want = {CELL_ARG[s]} if s in CELL_ARG else set()
            if got != want: bad.append(f'{s} moves with args {sorted(got)} (want {sorted(want)})')
        for s in five:
            got = N.node_args[N.shells[s].parents[0][0]] if s in N.shells else None
            if got != set(K['shell_args'][s]): bad.append(f'{s} moves with args {got and sorted(got)} (want {sorted(K["shell_args"][s])})')
        for s in twice:                              # one of the two stays with the wing root, the other rides on the fold
            got = [N.node_args[q[s].parents[0][0]] for q in (N.shells, N.shells2) if s in q]
            if sorted(map(sorted, got)) != [[], [AM['fold']['arg']]]: bad.append(f'{s} pair moves with args {got}, want one static, one on {AM["fold"]["arg"]}')
        bad = [b for b in bad if not any(b.startswith(s + ' moves with') for s in twice)]
        line('C31', not bad, 'shell parents: five airframe cells static, gear cells on args 0 (FRONT) / 3 (RIGHT) / 5 (LEFT)' + (f'; {twice}: inner half static, outer half on arg {AM["fold"]["arg"]} (A7)' if twice else '') + ('; ' + '; '.join(bad) if bad else ''))
    guard('C31', c31)
    def shell_box(m, s, args, second=False):
        W, _ = m.world(args); sh = (m.shells2 if second else m.shells)[s]
        P = (np.c_[sh.v[:, :3], np.ones(len(sh.v))] @ W[sh.parents[0][0]].T)[:, :3]; return P.min(0), P.max(0)
    def c32():
        floor = ground if K else min(L['nose_gear'][1] - L['nose_wheel'] / 2, L['main_gear'][1] - L['main_wheel'] / 2)
        low = {s: shell_box(N, s, down)[0][1] for s in N.shells}; low.update({s + ' (second)': shell_box(N, s, down, True)[0][1] for s in N.shells2})
        s = min(low, key=low.get)
        line('C32', low[s] >= floor + 0.05, f'no collision shell reaches the ground: lowest {s} y {low[s]:.3f}, wheel bottom {floor:.3f} (need >= 0.05 m above)')
    guard('C32', c32)
    for s in five: a = shell_box(N, s, down); line('C33', None, f'{s:15s} box (parked, new in R4) {r3(a[0])}..{r3(a[1])}')
    for s in SHELLS:
        if s in N.shells and s in O.shells:
            a, b = shell_box(N, s, down), shell_box(O, s, down)
            line('C33', None, f'{s:15s} box (gear down) new {r3(a[0])}..{r3(a[1])} | old {r3(b[0])}..{r3(b[1])}')
        if s in N.shells2: a = shell_box(N, s, down, True); line('C33', None, f'{s:15s} second box, spread {r3(a[0])}..{r3(a[1])}')

    # ---- materials
    def tex(m, name): return [sorted(mm.get('TEXTURES', [])) for mm in m.mats if mm.get('NAME') == name]
    used = {N.mats[r.material].get('NAME') for r in N.render}
    def c34():
        t = tex(N, 'Airframe'); slots = dict(t[0]) if len(t) == 1 else {}
        line('C34', slots.get(0) == 'mq25_navy_tps' and 'Airframe' in used and [m.get('MATERIAL_NAME') for m in N.mats if m.get('NAME') == 'Airframe'] == ['def_material'],
             f'material Airframe (def_material), slot 0 = mq25_navy_tps (liveries swap it): {t}; old {tex(O, "Airframe")} (more slots = normal/RoughMet = allowed)')
    guard('C34', c34)
    for cid, name in (('C35', 'Drogue'), ('C36', 'DrogueGlow')):
        def fn(cid=cid, name=name):
            a, b = tex(N, name), tex(O, name)
            u = lambda m: [mm.get('UNIFORMS', {}).get('selfIlluminationValue') for mm in m.mats if mm.get('NAME') == name]
            line(cid, a == b and name in used and u(N) == u(O), f'material {name}: textures {a} (old {b}), self-illumination {u(N)}')
        guard(cid, fn)
    def fm(m): return sorted((mm.get('MATERIAL_NAME'), str(mm.get('TEXTURES')), str(sorted(mm.get('UNIFORMS', {}).items()))) for mm in m.mats if 'fake' in mm.get('MATERIAL_NAME', ''))
    line('C37', fm(N) == fm(O), f'fake-light materials (sprite texture v224_fakelight, size/distance/cone/luminance): {len(fm(N))} (old {len(fm(O))}), {"identical" if fm(N) == fm(O) else "DIFFERENT"}')
    others = sorted({mm.get('NAME') or mm.get('MATERIAL_NAME') for mm in N.mats} - {'Airframe', 'Drogue', 'DrogueGlow', ''} - {m for m in [''] if m})
    others = [x for x in others if 'fake' not in x]
    more = AM.get('extra_materials', {}) if AM else {}; small = {k: sum(len(r.idx) // 3 for r in N.render if N.mats[r.material].get('NAME') == k) for k in others if k in more}      # A8
    big = [k for k, v in small.items() if v > more[k]['max_triangles'] or {x for _, x in dict.fromkeys(q for l in tex(N, k) for q in l)} != {more[k]['texture']}]
    others = [x for x in others if x not in small or x in big]
    if more and not small: line('C38', None, f'extra material(s) {sorted(more)} allowed (A8) but absent')
    line('C38', not others, f'no further materials (liveries and the package copy only the listed textures): extra {others or "none"}' + (f'; amended (A8): {small} triangles' if small else ''))
    for k in small:                                  # an opaque disc would hide the blades' place for good
        bl = [mm.get('BLENDING') for mm in N.mats if mm.get('NAME') == k]; line('C38', bl == [1], f'material {k}: BLENDING {bl} (want [1] = alpha)')

    # ---- lights
    key = lambda f: (f['kind'], f['u'], f['size'])
    ck, co = collections.Counter(map(key, N.fake)), collections.Counter(map(key, O.fake))
    line('C39', ck == co, f'fake lights: {len(N.fake)} (old {len(O.fake)}), kind/color/size set {"identical" if ck == co else "DIFFERENT " + str(sorted((ck - co).items())) + " vs " + str(sorted((co - ck).items()))}')
    def pairs():
        left = list(N.fake)
        for o in O.fake:
            c = [n for n in left if key(n) == key(o)]
            if not c: yield o, None; continue
            n = min(c, key=lambda n: np.linalg.norm(n['pos'] - o['pos'])); left = [q for q in left if q is not n]; yield o, n
    def c40_amended():                               # A1: every light at its new place, same direction as its 0.37 counterpart
        bad = []; worst = 0.0; left = list(N.fake); txt = []
        for name, p in AM['fake_lights'].items():
            o = min(O.fake, key=lambda f: np.linalg.norm(f['pos'] - edm(p['old']))); w = edm(p['new'])
            if np.linalg.norm(o['pos'] - edm(p['old'])) > TOL_POS: bad.append(f'{name}: no 0.37 light at its old position'); continue
            c = [n for n in left if key(n) == key(o)]
            if not c: bad.append(f'{name}: missing'); continue
            rides = AM['fold']['arg'] if name in AM.get('fold', {}).get('fake_lights', []) else None           # A7
            for q in c: q['node'], q['pos'], q['dir'] = min(q['at'], key=lambda k: np.linalg.norm(k[1] - w))   # merged light nodes: the parent that fits
            n = min(c, key=lambda n: np.linalg.norm(n['pos'] - w)); left = [q for q in left if q is not n]; d = float(np.linalg.norm(n['pos'] - w)); worst = max(worst, d)
            if N.node_args[n['node']] != ({rides} if rides is not None else set()): bad.append(f'{name}: moves with args {sorted(N.node_args[n["node"]])}, want {[rides] if rides is not None else "none"}')
            txt.append(f'{name} {r3(o["pos"])}->{r3(n["pos"])}')
            if o['dir'] is not None and np.abs(n['dir'] - o['dir']).max() > 1e-3: bad.append(f'{name}: direction {r3(n["dir"])} != {r3(o["dir"])}')
        line('C40', not bad and not left and worst <= TOL_POS, f'fake lights at the amended places (A1): worst {worst * 1000:.2f} mm (limit 1 mm), {len(left)} unexpected, directions ' + ('same' if not bad else '; '.join(bad)))
        line('C40', None, 'moved fake lights: ' + ', '.join(txt))
    def c40():
        if AM: return c40_amended()
        worst = 0.0; moved = []; bad = []
        for o, n in pairs():
            if n is None: bad.append(f'no partner for light at {r3(o["pos"])}'); continue
            d = float(np.linalg.norm(n['pos'] - o['pos'])); worst = max(worst, d)
            if d > TOL_POS: moved.append(f'{r3(o["pos"])}->{r3(n["pos"])}')
            if o['dir'] is not None and np.abs(n['dir'] - o['dir']).max() > 1e-3: bad.append(f'direction at {r3(o["pos"])} {r3(n["dir"])} != {r3(o["dir"])}')
        line('C40', not bad and worst <= 0.15, f'fake light positions: largest move {worst * 1000:.1f} mm (limit 150 mm), directions ' + ('same' if not bad else '; '.join(bad)))
        if moved: line('C40', None, 'moved fake lights: ' + ', '.join(moved))
    guard('C40', c40)
    def c41_fins():                                  # A7 + A18: tip lenses and strips on the fold, fin strips on the fins, the rest fixed
        P, I = N.verts({}, 'DrogueGlow'); Q, _ = O.verts({}, 'DrogueGlow'); R_, L_, T_ = frozenset(AM['fins']['right']), frozenset(AM['fins']['left']), frozenset({AM['fold']['arg']}); S = [frozenset(N.node_args[i]) for i in I]; n = collections.Counter(S)
        tip = np.abs(P[:, 2]) > 11; good = set(n) == {frozenset(), T_, R_, L_} and all((s == T_) == bool(t) for s, t in zip(S, tip)) and all(p[2] > 1.5 and p[0] < -5 for p, s in zip(P, S) if s == R_) and all(p[2] < -1.5 and p[0] < -5 for p, s in zip(P, S) if s == L_)
        line('C41', good, f'glowing lens/slime geometry (material DrogueGlow), always on: {len(P)} vertices (old {len(Q)}): {n[frozenset()]} fixed, {n[T_]} on the fold (A7), fin strips {n[R_]} right on {sorted(R_)}, {n[L_]} left on {sorted(L_)} (A18)')
    def c41():
        P, I = N.verts({}, 'DrogueGlow'); Q, _ = O.verts({}, 'DrogueGlow')
        ride = {AM['fold']['arg']} if AM and 'fold' in AM else set(); tips = np.array([bool(N.node_args[i]) for i in I])      # A7: only the tip lenses and strips
        static = len(I) > 0 and not any(N.node_args[i] - ride for i in I) and bool((np.abs(P[tips, 2]) > 11).all()) and (not ride or (tips == (np.abs(P[:, 2]) > 11)).all())
        line('C41', static, f'glowing lens/slime geometry (material DrogueGlow) exists and is always on (no argument{", tip lenses and strips ride on the fold (A7)" if ride else ""}): {len(P)} vertices (old {len(Q)})')
    guard('C41', c41 if not (AM and 'fins' in AM) else c41_fins)
    def c61():                                       # R6: who shows when (NOTES-store.md); hub always
        g, s, f = (AM['turbine'][k] for k in ('gear', 'strut', 'fold')); T = [n for n in N.e.nodes if (n.name or '').startswith('v_mq25_store_turbine')]; bad = []
        for what, q, want in (('on the wheels', {g: 1, s: K['parked'][str(s)], f: 0}, ''), ('on the wheels, folded', {g: 1, s: K['parked'][str(s)], f: 1}, ''), ('on the wheels, compressed', {g: 1, s: 1}, ''), ('parked cold, folded', {g: 1, s: 0, f: 1}, '_cold'),
                              ('in the air, gear down', {g: 1, s: 0, f: 0}, '_blur_air'), ('in the air, gear up', {g: 0, s: 0, f: 0}, '_spin _blur'), ('gear half way up', {g: .4, s: 0, f: 0}, '_spin _blur')):
            W, vis = N.world(q); leaf = {n.name[len('v_mq25_store_turbine'):] for n in T if vis[n.idx]}-{'_air', '_unfolded'}; w = {''} if want == '' else set(want.split())
            if leaf != w: bad.append(f'{what}: shows {sorted(leaf)}, want {sorted(w)}')
        line('C61', not bad and len(T) == 7, f'store turbine: {len(T)} visibility nodes; exactly one of still / cold / dense disc / turning blades with veil in each of 7 states' + ('; ' + '; '.join(bad) if bad else ''))
    if AM and 'turbine' in AM: guard('C61', c61)

    # ---- gear contact
    for cid, label, pos, dia, cell, sgn in (('C42', 'nose', L['nose_gear'], L['nose_wheel'], 'FRONT_GEAR_BOX', 0),
                                            ('C43', 'right main', L['main_gear'], L['main_wheel'], 'RIGHT_GEAR_BOX', 1),
                                            ('C44', 'left main', L['main_gear'], L['main_wheel'], 'LEFT_GEAR_BOX', -1)):
        def fn(cid=cid, label=label, pos=pos, dia=dia, cell=cell, sgn=sgn):
            a = CELL_ARG[cell]; P, I = N.verts(down); P = P[[a in N.node_args[i] for i in I]]
            bottom = P[:, 1].min(); low = P[P[:, 1] < bottom + 0.005]
            x = low[:, 0].mean(); z = (low[:, 2].min() + low[:, 2].max()) / 2
            want = (pos[0], pos[1] - dia / 2, sgn * pos[2])
            ok = abs(bottom - want[1]) <= 0.01 and abs(x - want[0]) <= 0.02 and abs(z - want[2]) <= 0.02
            if AM:                                   # A2: real tires stand on the same contact points; measured in the tire's own slice
                T = AM['tires']['nose' if a == 0 else 'main']; R_ = T['dia'] / 2; ax = want[1] + R_; txt = []
                for off in T['y_offsets']:
                    good, s_ = tire_fits(P, want, off, T); txt.append(s_); ok = ok and good
                return line(cid, ok, f'{label} wheel contact (x {x:.3f}, y {bottom:.3f}, z {z:+.3f}) vs unchanged contact point (x {want[0]:.3f}, y {want[1]:.3f}, z {want[2]:+.3f}); '
                                     f'amended (A2): tire {T["dia"]:.2f} m: {" / ".join(txt)} (want 55 both ways) about an axle at y {ax:.3f}, {(ax - pos[1]) * 1000:.0f} mm above the Lua number')
            line(cid, ok, f'{label} wheel contact (x {x:.3f}, y {bottom:.3f}, z {z:+.3f}) vs Lua axle - radius (x {want[0]:.3f}, y {want[1]:.3f}, z {want[2]:+.3f}); tol x/z 20 mm, y 10 mm')
        guard(cid, fn)
    floor = ground
    line('C45', abs(lo[1] - floor) <= 0.01, f'lowest visible point gear down {lo[1]:.3f} = wheel bottom {floor:.3f} +/- 0.01 (nothing hangs below the tyres)')

    # ---- R4: struts, hook, launch bar, steering, wheels (A11-A14)
    def part(args, *need):
        """vertices whose node moves with all the arguments in need"""
        P, I = N.verts(args); S = set(need); ok = {i for i in set(I.tolist()) if S <= N.node_args[i]}; return P[[i in ok for i in I]]
    def c54():
        for g, s, w, lab in (('nose', '1', 101, 'nose'), ('main', '4', 102, 'right main'), ('main', '6', 103, 'left main')):
            a = int(s); st = K['strokes'][g]; X = (0, .2, .4, K['parked'][s], .8, 1); T = [part({**down, a: x}, w) for x in X]; z = [t[:, 1].min() for t in T]; want = [ground - st['normal'] + st['reversal'] * x for x in X]
            off = max(abs(p - q) for p, q in zip(z, want)); side = max(np.abs(t.mean(0) - T[0].mean(0))[[0, 2]].max() for t in T); lua = E[g][1]
            line('C54', off <= .002 and side <= (.005 if g == 'nose' else .05) and abs(z[0] - lua) <= .002, f'strut {a} ({lab}): wheel bottom y {z[0]:.3f} at 0, {z[3]:.3f} parked ({X[3]:.3f}), {z[5]:.3f} at 1 (want {want[0]:.3f} / {want[3]:.3f} / {want[5]:.3f}); worst of 6 values {off * 1000:.1f} mm; Lua point (extended) {lua:.3f}; sideways {side * 1000:.1f} mm')
    def c55():
        for x, w in zip((0, 1), K['hook']['point']): p = connector_world(N, 'hook_point', {**down, 25: x})[:3, 3]; d = float(np.linalg.norm(p - edm(w))); line('C55', d <= .002, f'hook_point at argument 25 = {x}: {r3(p)}, layout {r3(edm(w))}: {d * 1000:.2f} mm')
        j = connector_world(N, 'hook_joint', down)[:3, 3]; d = float(np.linalg.norm(j - edm(K['hook']['joint']))); q = [float(np.linalg.norm(connector_world(N, 'hook_point', {25: x})[:3, 3] - j)) for x in (0, .25, .5, .75, 1)]
        line('C55', d <= .002 and np.ptp(q) <= .001, f'hook_joint {r3(j)}: {d * 1000:.2f} mm from layout; hook_point keeps {q[0]:.3f} m from it over the swing (within {np.ptp(q) * 1000:.2f} mm)')
    def c56():
        for x, w in zip((0, K['bar_connected']), K['bar_tip']): p = connector_world(N, 'launch_bar_point', {**down, 85: x})[:3, 3]; d = float(np.linalg.norm(p - edm(w))); line('C56', d <= .002, f'launch_bar_point at 85 = {x}, strut parked: {r3(p)}, {p[1] - ground:.3f} m over the ground, layout {r3(edm(w))}: {d * 1000:.2f} mm')
        p = connector_world(N, 'holdback_bar_point', down)[:3, 3]; d = float(np.linalg.norm(p - edm(K['holdback']))); line('C56', d <= .002, f'holdback_bar_point, strut parked: {r3(p)}, layout {r3(edm(K["holdback"]))}: {d * 1000:.2f} mm')
        P = part({**down, 85: 1}, 85)[:, 1].min(); line('C56', P >= ground + .05, f'launch bar fully down: lowest metal {P - ground:.3f} m over the ground (need 0.05)')
    def c57():
        i = N.args[2][0][0].idx; f = lambda x: N.world({**down, 2: x})[0][i]; M = [f(x)[:3, :3] @ np.linalg.inv(f(0)[:3, :3]) @ np.array([1., 0, 0]) for x in (-1, 1)]; g = [math.degrees(math.atan2(-v[2], v[0])) for v in M]      # EDM z = right
        line('C57', abs(g[0] + K['steer_deg']) < .05 and abs(g[1] - K['steer_deg']) < .05, f'steering -1 / +1 points the nose wheel {g[0]:.1f} / {g[1]:.1f} deg (positive = LEFT, want {K["steer_deg"]:.1f})')
    def c58():
        for a in (101, 102, 103):
            i = N.args[a][0][0].idx; W = [N.world({**down, a: x})[0][i] for x in (0, .1, .25)]; c = W[0][:3, 3]; top = np.linalg.inv(W[0]) @ np.r_[c + [0, .1, 0], 1]; v = [(w @ top)[:3] - c for w in W[1:]]
            line('C58', v[0][0] > .05 and v[1][0] > .098, f'argument {a} rising: the top of the wheel goes forward ({v[0][0] / .1:+.2f} r at 0.1, {v[1][0] / .1:+.2f} r at 0.25)')
    def c59():
        st = {0: 'nose', 3: 'main', 5: 'main'}
        for lab, x in (('parked', None), ('full compression', 1.0)):
            q = {**down, **({int(a): x for a in K['parked']} if x else {})}; g = max(ground - K['strokes'][k]['normal'] + K['strokes'][k]['reversal'] for k in st.values()) if x else ground
            low = {s: shell_box(N, s, q)[0][1] - g for s in N.shells}; low['LAUNCH_BAR (85 = 1)'] = shell_box(N, 'LAUNCH_BAR', {**q, 85: 1})[0][1] - g; s = sorted(low, key=low.get)[:4]
            line('C59', low[s[0]] >= .05, f'shells over the ground, {lab}, highest ground of the three wheels: ' + ', '.join(f'{k} {low[k]:.3f}' for k in s) + ' m (need 0.05)')
        a = shell_box(N, 'HOOK', {**down, 25: 0}); b = shell_box(N, 'HOOK', {**down, 25: 1}); line('C59', b[0][1] < a[0][1] - 1, f'HOOK shell swings down with 25: lowest y {a[0][1]:.3f} -> {b[0][1]:.3f}')
    if K:
        for cid, fn in (('C54', c54), ('C55', c55), ('C56', c56), ('C57', c57), ('C58', c58), *((('C59', c59),) if five else ())): guard(cid, fn)

    # ---- store (airframe side of the hose rig)
    def static_airframe():
        P, I = N.verts({}, 'Airframe'); return P[[not N.node_args[i] - {FOLD_ARG} for i in I]]   # the outer wing counts, spread
    def c46():
        P = static_airframe(); r = np.hypot(P[:, 1] + 0.84, P[:, 2] + 3.5); near = (r <= 0.33) & (P[:, 0] > -2.3) & (P[:, 0] < -1.5)
        xl = P[near, 0].min(); ring = r[near & (P[:, 0] < xl + 0.005)]
        line('C46', abs(xl + 1.8) <= 0.005 and 0.25 <= ring.max() <= 0.275, f'store aft lip: x {xl:.3f} (want -1.800 +/- 0.005), outer radius {ring.max():.3f} (0.25..0.275) about axis y -0.84, z -3.5')
        bore = r[near & (P[:, 0] < -1.57)]
        cup = ((P[:, 0] >= -1.57) & (P[:, 0] <= -1.50) & (r >= 0.15) & (r <= 0.26)).any()
        line('C47', bool(cup) and bore.min() >= 0.20, f'store aft cup: bottom 0.23..0.30 m inside the lip {"present" if cup else "MISSING"}, smallest radius in the mouth {bore.min():.3f} m (>= 0.20: hose, stowed basket)')
        xs = P[(r <= 0.33) & (P[:, 0] > -2) & (P[:, 0] < 3.4), 0]
        line('C48', None, f'store body x {xs.min():.3f} .. {xs.max():.3f} (old store -1.800 .. 1.800)')
    guard('C46', c46)
    def c49():
        P = static_airframe(); a = np.array([-1.81, -0.842, -3.5]); b = np.array(L['refuel'], float); u = b - a
        t = np.clip((P - a) @ u / (u @ u), 0, 1); d = np.linalg.norm(P - a - np.outer(t, u), axis=1); d = d[P[:, 0] < -1.81]
        md = float(d.min()) if len(d) else 99.0
        line('C49', md >= 0.40, f'airframe clear of the straight hose line aft of the store: closest vertex {md:.3f} m (>= 0.40)')
        worst = 2.0
        Q = P[P[:, 0] < -1.9][:, :3]
        for a43, a44 in itertools.product((-1, 1), (-1, 1)):
            H, I = N.verts({42: 1, 43: a43, 44: a44}, 'Drogue'); H = H[[43 in N.node_args[i] for i in I]]
            H = H[(H[:, 0] < -1.9) & (H[:, 0] > -8.5)]
            worst = min(worst, float(nearest(H, Q, 2.0).min(initial=2.0)))
        line('C49', None, f'closest hose vertex to an airframe vertex at full 43/44 swing: {worst:.3f} m (vertex to vertex, coarse)')
    guard('C49', c49)

    # ---- liveries and texture names
    def c50():
        mats = set()
        for p in sorted((REPO / 'mod' / 'V224_Drones' / 'Liveries' / 'V224_MQ25').glob('*/description.lua')):
            mats |= set(re.findall(r'\{\s*"([^"]+)"\s*,\s*\d+\s*,\s*"[^"]+"', p.read_text()))
        have = {m.get('NAME') for m in N.mats}
        line('C50', bool(mats) and mats <= have, f'materials named by the three liveries {sorted(mats)} exist in the model')
    guard('C50', c50)
    def c51():
        names = {t for m in N.mats for _, t in m.get('TEXTURES', [])}
        base = {'mq25_navy_tps', 'mq25_drogue', 'v224_fakelight'}
        have = {p.stem for p in (REPO / 'mod' / 'V224_Drones' / 'Textures').glob('*.dds')}
        extra = sorted(names - base)
        line('C51', base <= names and base <= have, f'base textures {sorted(base)} referenced and present in mod/Textures')
        if extra: line('C51', None, f'NEW texture names {extra}: must be added to release/build_mq25_ozp.py (it copies files by name)')
    guard('C51', c51)

    # ---- sizes
    lods = sum(n.type == 'model::LodNode' for n in N.e.nodes)
    mt = lambda m: {(mm.get('NAME') or mm.get('MATERIAL_NAME')): sum(len(r.idx) // 3 for r in m.render if r.material == i) for i, mm in enumerate(m.mats)}
    line('C52', None, f'triangles {N.tris()} (old {O.tris()}); render nodes {len(N.render)} (old {len(O.render)}); transform nodes {len(N.e.nodes)} (old {len(O.e.nodes)}); LOD nodes {lods}; file {N.path.stat().st_size} B (old {O.path.stat().st_size})')
    line('C52', None, f'triangles by material new {mt(N)} | old {mt(O)}')

    print(f'\n{"FAIL" if FAILS else "PASS"}: {len(set(FAILS))} contract line(s) failed {sorted(set(FAILS)) if FAILS else ""}')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
