# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Tolerant edmread wrapper: resyncs after Fake*LightsNode (edmread's FakeSpot layout is wrong for our exporter)."""
import sys, struct
sys.path.insert(0, __import__('os').environ.get('EDMREAD_DIR', '.'))
try:
    import edmread
except ImportError:
    raise ImportError('edmread.py (our EDM reader) is not part of this repository; see NOTICE.md. Set EDMREAD_DIR if you have it.')
orig = edmread.read_render
def rr(r, t):
    if t not in ('model::FakeSpotLightsNode', 'model::FakeOmniLightsNode'):
        return orig(r, t)
    n = edmread.read_base(r, t)
    m = edmread.Mesh(); m.name = n.name; m.type = t; m.props = n.props; m.parents = []; m.v = m.idx = m.bones = None
    ok = {i for i, s in enumerate(r.strings) if s in ('model::RenderNode','model::SkinNode','model::FakeOmniLightsNode','model::FakeSpotLightsNode','model::FakeALSNode','model::ShellNode','model::SegmentsNode','model::Connector','model::LightNode')}
    keys = {i for i, s in enumerate(r.strings) if s in ('CONNECTORS', 'SHELL_NODES', 'LIGHT_NODES', 'RENDER_NODES')}
    o = r.o
    while o < len(r.d) - 4:
        v = struct.unpack_from('<I', r.d, o)[0]
        if v in ok:
            # the previous u32 should be... just try: peek that it's a plausible next node (base name string valid)
            r.o = o; break
        if v in keys and o >= 4:
            r.o = o; m._group_end = True; break
        o += 1
    return m
edmread.read_render = rr
# patch parse loop to handle resync to a group key: simpler = re-implement groups loop
def parse(path):
    d = open(path, 'rb').read(); r = edmread.R(d)
    r.o = 5; sz = r.u32(); r.strings = [x.decode('cp1251', 'replace') for x in d[r.o:r.o+sz].split(b'\0')]; r.o += sz
    for _ in range(2):
        for _ in range(r.u32()): r.sstr(); r.u32()
    e = edmread.Edm(); e.path = path; e.root = edmread.read_named(r)
    nn = r.u32(); e.nodes = []
    for i in range(nn):
        n = edmread.read_named(r); n.idx = i; e.nodes.append(n)
    par = r.arr('<i4', nn)
    for n, p in zip(e.nodes, par): n.parent = int(p) if p >= 0 else None
    e.groups = {}
    ng = r.u32(); g = 0
    while g < ng:
        key = r.sstr(); lst = []; cnt = r.u32(); k = 0
        while k < cnt:
            t = r.sstr(); m = rr(r, t); lst.append(m); k += 1
            if getattr(m, '_group_end', False): break
        e.groups[key] = lst; g += 1
    e.end = r.o; e.size = len(d); e.complete = (r.o == len(d))
    return e
if __name__ == '__main__':
    e = parse(sys.argv[1])
    print('complete', e.complete)
    for g, lst in e.groups.items():
        if g in ('SHELL_NODES', 'CONNECTORS'):
            for m in lst:
                ex = ''
                if m.v is not None:
                    P = m.v[:, :3]; ex = 'local bbox %s..%s parent node %s' % (P.min(0).round(2), P.max(0).round(2), m.parents[0][0] if m.parents else None)
                print(g, m.type.split('::')[1], m.name, ex)
        else:
            print(g, len(lst))
