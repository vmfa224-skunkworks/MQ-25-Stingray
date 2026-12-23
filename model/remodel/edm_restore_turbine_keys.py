# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel R3b (contract A10): put back the rotation keys of the flight turbine (argument 41) that ED's exporter drops.
python3 edm_restore_turbine_keys.py IN.edm OUT.edm turbine_keys.json       (run it after ../edm_restore_keys38.py, before check_contract.py)
Pattern: ../edm_restore_keys38.py (hose job). Rewrites ONLY the key list of the one node named in turbine_keys.json, with every key of that table;
every other byte is copied. Key time = float32(100 + 100 * value) / 100 - 1, as the exporter writes it. The quaternion of a key is
(cos a/2, axis * sin a/2) with the running angle a (0..4320 deg), so its sign carries on from key to key, as in the stock files (KC-135MPRS 448,
KC-130 407): neighbors are never more than 90 deg apart whether or not DCS picks the shorter way itself.
Self-checks: (1) re-encoding the node with its ORIGINAL keys gives the original bytes; (2) every kept key is a key of the table: time, axis, angle
(up to the sign of the quaternion); (3) in the output every other node is identical and the bytes before and after the key list are the input's.
Any failure: exit 1, no output file. Run on a file that lost nothing it puts 0 keys back."""
import sys, os, json, math, struct
sys.dont_write_bytecode = True
import numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), __import__('os').environ.get('EDMREAD_DIR', '.')]
import edmread, edmtol


def ktime(v): return float(np.float32(100.0+100.0*v))/100.0-1.0


def table(path):
    """[(key time, running angle in degrees)], argument, node name, unit axis in EDM axes"""
    T = json.load(open(path)); ax = np.array(T['axis_edm'], float)
    return [(ktime(v), float(a)) for v, a in T['keys']], T['argument'], T['node'], ax/np.linalg.norm(ax)


def quat(a, ax): h = math.radians(a)/2; return (math.cos(h), *(ax*math.sin(h)))


def spans(d):
    """[(node, first byte, first byte after its properties, end)], with the file's own reader"""
    r = edmread.R(d); r.o = 5; sz = r.u32(); r.strings = [x.decode('cp1251', 'replace') for x in d[r.o:r.o+sz].split(b'\0')]; r.o += sz
    for _ in range(2):
        if r.u32(): raise SystemExit('type index present: its counts would need updating')
    edmread.read_named(r); out = []
    for _ in range(r.u32()):
        s0 = r.o; r.sstr(); r.lstr(); r.u32(); edmread.read_props(r); a0 = r.o; r.o = s0; n = edmread.read_named(r); out.append((n, s0, a0, r.o))
    return out


def enc(n):
    """the animation lists of an Arg*Node, as stored after its 240 bytes of base data"""
    b = [struct.pack('<I', len(n.posData))]
    for a, K in n.posData: b.append(struct.pack('<II', a, len(K))); b += [struct.pack('<d3d', t, *v) for t, v in K]
    b.append(struct.pack('<I', len(n.rotData)))
    for a, K in n.rotData: b.append(struct.pack('<II', a, len(K))); b += [struct.pack('<d4d', t, q[1], q[2], q[3], q[0]) for t, q in K]
    b.append(struct.pack('<I', len(n.scaleData)))
    for a, (k1, k2) in n.scaleData:
        b.append(struct.pack('<II', a, len(k1))); b += [struct.pack('<d4d', t, *v) for t, v in k1]
        b.append(struct.pack('<I', len(k2))); b += [struct.pack('<d3d', t, *v) for t, v in k2]
    return b''.join(b)


def main():
    if len(sys.argv) != 4: sys.exit(__doc__)
    src, dst, tab = sys.argv[1:]; d = open(src, 'rb').read(); K, arg, name, ax = table(tab)
    if os.path.realpath(src) == os.path.realpath(dst): sys.exit('IN and OUT are the same file: the unrepaired file must stay')
    hit = [s for s in spans(d) if s[0].name == name]
    if len(hit) != 1: sys.exit(f'{len(hit)} nodes named {name}, want 1')
    n, _, a0, s1 = hit[0]; base = a0+240
    if not getattr(n, 'rotData', None) or len(n.rotData) != 1 or n.rotData[0][0] != arg or n.posData or n.scaleData: sys.exit(f'{name} ({n.type}): want one rotation on argument {arg} and nothing else')
    if d[base:s1] != enc(n): sys.exit(f'round trip: re-encoding {name} does not give its own bytes')
    kept = n.rotData[0][1]; wt = wq = 0.0
    for t, q in kept:
        k = min(K, key=lambda k: abs(k[0]-t)); wt = max(wt, abs(k[0]-t)); w = np.array(quat(k[1], ax)); q = np.array(q, float); wq = max(wq, min(np.abs(q-w).max(), np.abs(q+w).max()))
    if wt > 1e-6 or wq > 1e-5: sys.exit(f'the kept keys are not keys of {tab}: time off by {wt:.2e}, quaternion by {wq:.2e}')
    n.rotData = [(arg, [(t, quat(a, ax)) for t, a in K])]; new = enc(n); out = d[:base]+new+d[s1:]; tmp = dst+'.part'; open(tmp, 'wb').write(out)
    try:
        A, B = edmtol.parse(src), edmtol.parse(tmp); same = sum(repr(vars(x)) == repr(vars(y)) for x, y in zip(A.nodes, B.nodes) if x.name != name)
        ok = len(A.nodes) == len(B.nodes) and same == len(A.nodes)-1 and A.size-A.end == B.size-B.end and out[:base] == d[:base] and out[base+len(new):] == d[s1:] and spans(out)[A.nodes.index(next(x for x in A.nodes if x.name == name))][0].rotData == n.rotData
        ok = ok and all(len(A.groups[g]) == len(B.groups[g]) for g in A.groups)
        if not ok: sys.exit(f'self-check of the output failed ({same} of {len(A.nodes)-1} other nodes identical)')
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    print(f'RESTORED {name}: argument {arg}, {len(kept)} -> {len(K)} keys, {len(K)-len(kept)} put back; kept keys against the table: time {wt:.1e}, quaternion {wq:.1e}; '
          f'other nodes identical {same}/{len(A.nodes)-1}, bytes outside the key list identical; size {len(d):,} -> {len(out):,} B')


if __name__ == '__main__': main()
