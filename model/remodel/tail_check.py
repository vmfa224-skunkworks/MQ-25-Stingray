# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Checks for the all-moving fins (part_tail_cs.py), on a built scene with or without the fin actions.
blender -b DIR/mq25.blend -P tail_check.py [-- --old out_r5/mq25.blend] ; exit 3 on any failure. Also run by build_tail_test.py --check."""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import rlib as R, layout as L, part_wing_tail as PW, part_tail_cs as T, carrier_r as CR

BAD = []
def ok(c, t): print(('  ok    ' if c else '  FAIL  ')+t); BAD.append(t) if not c else None


def tree(objs):
    P, F = [], []
    for o in objs:
        k = len(P); M = o.matrix_world; P += [M @ v.co for v in o.data.vertices]; o.data.calc_loop_triangles(); F += [tuple(i+k for i in t.vertices) for t in o.data.loop_triangles]
    return BVHTree.FromPolygons(P, F), P


def samples(o, step=.04):
    M = o.matrix_world; Q = [M @ v.co for v in o.data.vertices]; S = list(Q)
    for e in o.data.edges:
        a, b = (Q[i] for i in e.vertices); n = int((b-a).length/step); S += [a.lerp(b, k/(n+1)) for k in range(1, n+1)]
    return S


def gap(tr, pts): return min((tr.find_nearest(p)[3], tuple(round(c, 2) for c in p)) for p in pts)


def main():
    A = sys.argv; D = bpy.data.objects; T.apply(PW); PW.fold_actions(True); sc = bpy.context.scene; sc.frame_set(100)
    fin, root = ({s: D[n[s]] for s in 'LR'} for n in (T.FIN, T.ROOT))
    print('\nTAIL 1. nodes, actions, keys')
    for s in 'LR':
        c = [fin[s], D[T.RUD[s]], D[T.ELEV[s]], D[T.FRAME[s]]]; ok(all(a.parent == b for a, b in zip(c, c[1:])) and c[-1].parent is None, ' < '.join(o.name for o in c))
        ok(all(abs(o.matrix_parent_inverse[i][j]-(i == j)) < 1e-7 for o in c for i in range(4) for j in range(4)), f'{s}: parent-inverse identity'); ok(root[s].parent is None, root[s].name+' fixed')
    K = {t['node']: t for t in CR.key_table() if t['argument'] in (11, 12, 15, 16, 17, 18)}
    for p, nm, deg in T.specs(): k = K['ar_'+p.name]; ok(p.animation_data.action.name == nm and k['argument'] == int(nm.split('_')[0]) and [q[0] for q in k['keys']] == [-1, 0, 1] and all(abs(q[1]-w) < 1e-5 for q, w in zip(k['keys'], (-deg, 0, deg))) and k['axis'] == [0, 1, 0], f'{nm:16} on {k["node"]}: keys {k["keys"]}')
    P = CR.Poser(); GD = {0: 1, 3: 1, 5: 1, 1: 2/3, 4: 2/3, 6: 2/3}
    print('TAIL 2. measured motion of the trailing edge at the tip (y left, z up, m)')
    te = {}
    for s in 'LR': m = max(v.co.y*(1 if s == 'L' else -1) for v in fin[s].data.vertices); e = [i for i, v in enumerate(fin[s].data.vertices) if v.co.y*(1 if s == 'L' else -1) > m-.01]; te[s] = min(e, key=lambda i: fin[s].data.vertices[i].co.x)
    at = lambda s: fin[s].matrix_world @ fin[s].data.vertices[te[s]].co
    P({}); z = {s: at(s) for s in 'LR'}
    want = {(15, 'R'): 1, (16, 'L'): 1, (17, 'R'): 1, (18, 'L'): -1}
    for a, s, n in ((15, 'R', 'elevator right'), (16, 'L', 'elevator left'), (17, 'R', 'rudder right'), (18, 'L', 'rudder left')):
        for v in (1, -1):
            P({a: v}); d = {q: at(q)-z[q] for q in 'LR'}; o = 'L' if s == 'R' else 'R'; m = d[s]
            good = m.z*v*want[a, s] > 0 and d[o].length < 1e-6 and (m.y*v > 0 if a in (17, 18) else (m.y > 0) == ((s == 'R') == (v > 0)))
            ok(good, f'arg {a} ({n}) = {v:+d}: {"right" if s == "R" else "left"} fin, trailing edge {"UP" if m.z > 0 else "DOWN"} {abs(m.z):.3f} and to the {"LEFT" if m.y > 0 else "RIGHT"} {abs(m.y):.3f}; other fin still')
    P({15: .5, 17: -.25, 16: .5, 18: -.25}); r, l = T.angles(.5, .5, -.25, -.25)
    for s, w in (('R', r), ('L', l)):
        q = (D[T.FRAME[s]].matrix_world.inverted() @ fin[s].matrix_world).to_euler(); ok(abs(math.degrees(q.y)-w) < 1e-3, f'mixed 15 = 16 = +0.5, 17 = 18 = -0.25: {s} fin {math.degrees(q.y):.2f} deg, formula {w:.2f}')
    P({15: .02, 16: .02, 17: 1, 18: 1}); d = {q: at(q)-z[q] for q in 'LR'}; ok(d['L'].y > .05 and d['R'].y > .05 and d['L'].z*d['R'].z < 0, f'left taxi turn, 17 = 18 = +1, 15 = 16 = +0.02: both trailing edges to the LEFT (left fin {d["L"].y:.3f}, right fin {d["R"].y:.3f}), one down {d["L"].z:.3f}, one up {d["R"].z:.3f}')
    P({17: -1, 18: -1}); d = {q: at(q)-z[q] for q in 'LR'}; ok(d['L'].y < -.05 and d['R'].y < -.05 and d['L'].z*d['R'].z < 0, 'right taxi turn, 17 = 18 = -1: both trailing edges to the RIGHT')
    P({11: 1, 12: -1}); ok(all((at(q)-z[q]).length < 1e-6 for q in 'LR') and not any('fin_' in o.name or 'tail_fin' in o.name or 'taileron' in o.name or 'tail_elevator' in o.name or 'tail_rudder' in o.name for o, arg, *_ in P.a if arg in (11, 12)), 'roll, 11 = +1, 12 = -1: both fins still, no fin node on 11 / 12')
    print('TAIL 3. closed solids at neutral and at the extremes')
    for args in ({}, {15: 1, 16: 1, 17: 1, 18: -1}, {15: -1, 16: -1, 17: -1, 18: 1}):
        P(args); e = [x for o in (*fin.values(), *root.values()) for x in R.check_object(o, raises=False)['errors']]; ok(not e, f'{args or "neutral"}: {e or "manifold, outward, no zero faces"}')
    print('TAIL 4. root: is there a way to see through or into it?')
    c, a = T.axis(PW); body = D['mq25_fuselage_body']; import random; rnd = random.Random(4); P({}); n = PW.N_FIN
    ring = [v for v in (root['L'].matrix_world @ v.co for v in root['L'].data.vertices) if abs((v-c).dot(a)+T.GAP/2) < 1e-5]; u = (V((1, 0, 0))-a*a.x).normalized(); w = a.cross(u)
    for ang in (0, 11, -11, 25, -25, 37, -37):
        P({15: 0, 16: 0}); D[T.ELEV['L']].rotation_euler = (0, math.radians(ang), 0); bpy.context.view_layer.update(); tr, _ = tree([fin['L'], root['L'], body]); thru = back = tot = 0; worst = 0
        inside = []
        while len(inside) < 60:                                                 # points in the middle of the gap, a rib on either side of them
            p, q = rnd.choice(ring), rnd.choice(ring); p = p.lerp(q, rnd.uniform(.05, .95))+a*T.GAP/2; h = [tr.ray_cast(p, x) for x in (a, -a)]
            if all(k[0] is not None and k[3] < T.GAP for k in h): inside.append(p)
        for p in inside:
            for _ in range(200):
                d = V([rnd.gauss(0, 1) for _ in range(3)]).normalized(); h = [tr.ray_cast(p+a*0, x) for x in (d, -d)]; tot += 1
                if h[0][0] is None and h[1][0] is None: thru += 1; worst = max(worst, math.degrees(math.asin(min(1, abs(d.dot(a))))))
        for _ in range(20000):                                                  # rays from outside at the root: the first face met must look at the viewer
            t = c+V((rnd.uniform(-1, .5), rnd.uniform(-.35, .25), rnd.uniform(-.7, .7))); d = V([rnd.gauss(0, 1) for _ in range(3)]).normalized(); h = tr.ray_cast(t-d*30, d)
            if h[0] is not None and h[1].dot(d) > 1e-4: back += 1
        ok(thru/tot < .02 and back == 0, f'left fin {ang:+3d} deg: {thru} of {tot} sight lines through the {T.GAP*1000:.1f} mm gap (all within {worst:.1f} deg of the cut plane); {back} back faces first in 20,000 rays')
    print('TAIL 5. clearance over the whole range (combined angle -37 .. +37 in 3 deg steps and at both ends = every mix of the two arguments), m')
    mx = T.E_DEG+T.R_DEG; vis = [o for o in D if R.is_visual(o)]; own = {o.name for o in (*fin.values(), *root.values())}
    outer = [o for o in vis if o.name.startswith(('mq25_wing_tail_outer', 'mq25_wing_tail_flaperon', 'mq25_wing_tail_spoiler'))]      # with the moving surfaces, if the part has them
    def pose(ang, args):                                                        # both fins at the same trailing-edge-up angle
        e = ang/mx; P({**args, 15: e, 16: e, 17: e, 18: -e})
    grid = [-mx+3*k for k in range(int(2*mx/3)+1)]+[mx]; res = {}; S = {s: samples(fin[s]) for s in 'LR'}; F0 = {}
    P({}); inv = {s: fin[s].matrix_world.inverted() for s in 'LR'}; loc = {s: [inv[s] @ p for p in S[s]] for s in 'LR'}
    groups = lambda: {'fuselage body': [body], 'nozzle': [D['mq25_fuselage_nozzle_dark']], 'antennas': [D['mq25_fuselage_antennas_dark']], 'hook and its doors': [o for o in vis if o.name.startswith('mq25_hook')], 'gear': [o for o in vis if o.name.startswith('mq25_gear')],
                      'outer wing panels': outer, 'inner wings': [D['mq25_wing_tail_wing'+s] for s in 'LR'], 'store': [o for o in vis if o.name.startswith('mq25_store')]}
    for f in [k/10 for k in range(11)]:
        for hook in ((0, 1) if f == 0 else (0,)):
            P({**GD, 8: f, 25: hook}); G = {k: tree(v) for k, v in groups().items()}
            for ang in grid:
                pose(ang, {**GD, 8: f, 25: hook})
                for s in 'LR':
                    pts = [fin[s].matrix_world @ q for q in loc[s]]; bt = tree([fin[s]])[0]
                    for k, (t, pp) in G.items():
                        if f and k not in ('outer wing panels',): continue
                        d, w = gap(t, pts); near = [p for p in pp if (p-pts[0]).length < 6]
                        if near: d, w = min((d, w), gap(bt, near))
                        if t.overlap(bt): d = 0.0
                        if d < res.get(k, (9,))[0]: res[k] = (d, w, s, ang, f, hook)
    for ang in grid:
        pose(ang, GD); t = {s: tree([fin[s]])[0] for s in 'LR'}; d = gap(t['R'], [fin['L'].matrix_world @ q for q in loc['L']]); res['fin to fin'] = min(res.get('fin to fin', (9,)), (*d, 'L', ang, 0, 0))
        for s in 'LR':
            rt = tree([root[s]])[0]; x = len(rt.overlap(t[s])); d = gap(rt, [fin[s].matrix_world @ q for q in loc[s]]); res['own fixed root'] = min(res.get('own fixed root', (9,)), (0.0 if x else d[0], d[1], s, ang, 0, 0))
    for k, (d, w, s, ang, f, hook) in res.items(): ok(d > (.0012 if k == 'own fixed root' else .02), f'{k:20} {d:.4f} at {w}, fin {s} at {ang:+.0f} deg, fold {f}, hook {hook}')
    def least(cases, folds, what):                                              # the pairs the server run showed: left = right argument on both fins
        m = (9,)
        for f in folds:
            for e, r, l, fl in cases:
                P({**GD, 8: f, 9: fl, 10: fl, 21: fl, 11: l, 12: -l}); t = tree(outer)[0]; P({**GD, 8: f, 9: fl, 10: fl, 21: fl, 15: e, 16: e, 17: r, 18: r, 11: l, 12: -l}); m = min(m, *((*gap(t, [fin[s].matrix_world @ q for q in loc[s]]), s, e, r, l, f) for s in 'LR'))
                q = tree([fin['R']])[0].overlap(tree([fin['L'], body])[0]); BAD.append('fin crosses') if q else None
        ok(m[0] > .5, f'{what}: least distance to the outer wing panels {m[0]:.3f} at {m[1]}, fin {m[2]}, elevator {m[3]:+.2f}, rudder {m[4]:+.2f}, aileron {m[5]:+.2f}, fold {m[6]}')
    least([(e, r, 0, fl) for e in (-.3, 0, .3) for r in (-1, 0, 1) for fl in (0, 1)], [k/10 for k in range(11)], 'ground, elevator +-0.3 with rudder +-1, flaps and spoilers 0 / 1, fold 0 .. 1')
    least([(e, r, l, 0) for e in (-.8, 0, .8) for r in (-.45, 0, .45) for l in (-.55, 0, .55)], [0], 'air, elevator +-0.8 with rudder +-0.45 and aileron +-0.55 (wing only), spread')
    P({}); P.restore()
    old = A[A.index('--old')+1] if '--old' in A else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out_r5', 'mq25.blend')
    print('TAIL 6. against the old fin at neutral'); sc.frame_set(100)
    with bpy.data.libraries.load(old) as (src, dst): dst.meshes = [m for m in src.meshes if m == 'mq25_wing_tail_finL']
    me = dst.meshes[0]; tr, _ = tree([fin['L'], root['L']]); bt, _ = tree([body]); x = []
    for v in me.vertices:
        ch = PW.fin_at(v.co.y); f = (ch[0]-v.co.x)/ch[1]
        if .62 < f < .80 or 1.85 < v.co.y < 1.87 or 4.57 < v.co.y < 4.59 or v.co.y < 1.2: continue    # the old slots; the part deep in the body
        q, k = v.co.copy(), 0
        while (h := bt.ray_cast(q, V((0, 0, 1))))[0] is not None: k += 1; q = h[0]+V((0, 0, 1e-4))
        if k % 2: continue                                                      # inside the body: never seen
        x.append((tr.find_nearest(v.co)[3], tuple(round(c, 2) for c in v.co)))
    m = max(x); ok(m[0] < .003, f'{len(x)} old skin vertices: farthest {m[0]*1000:.2f} mm off the new skin at {m[1]}, mean {sum(q[0] for q in x)/len(x)*1000:.3f} mm'); bpy.data.meshes.remove(me)
    print('TAIL 7. formation strips ride on the fins (made here with lightpos_r / lights_r, thrown away again)'); PW.fold_actions(False); import lightpos_r as LP, lights_r as LR; rows = LP.strips()['fin']
    with bpy.data.libraries.load(old) as (src, dst): dst.meshes = [m for m in src.meshes if m == 'mq25_lights_slime_finL_on']
    was = dst.meshes[0]; mid = lambda o: o.matrix_world @ (sum((v.co for v in o.data.vertices), V())/len(o.data.vertices)); st = {}
    for s, q in (('L', rows), ('R', [[(LP.mir(p), LP.mir(n)) for p, n in r] for r in rows])): st[s] = LR.strip(f'mq25_lights_slime_fin{s}_test', q, bpy.data.materials['Airframe'], 'fin'); m0 = mid(st[s]); T.ride_fin(st[s], s); ok((mid(st[s])-m0).length < 1e-5, f'{st[s].name} on {st[s].parent.name}, not moved at neutral, center {tuple(round(c, 3) for c in m0)}')
    m = sum((v.co for v in was.vertices), V())/len(was.vertices); ok((m-mid(st['L'])).length < .001, f'left strip {(m-mid(st["L"])).length*1000:.2f} mm from its place in the old model')
    PW.fold_actions(True); P = CR.Poser(); h = {}
    for ang in (0, 37, -37): e = ang/mx; P({15: e, 16: e, 17: e, 18: -e}); h[ang] = [max(abs(tree([fin[s]])[0].find_nearest(st[s].matrix_world @ v.co)[3]) for v in st[s].data.vertices) for s in 'LR']
    ok(all(abs(a-b) < 1e-5 for k in h.values() for a, b in zip(k, h[0])), f'distance strip to fin skin the same at 0 / +37 / -37 deg: {h[0][0]*1000:.2f} mm at most'); P.restore()
    for o in st.values(): bpy.data.meshes.remove(o.data)
    bpy.data.meshes.remove(was); t = {o.name: (o.data.calc_loop_triangles(), len(o.data.loop_triangles))[1] for o in (*fin.values(), *root.values())}; print('triangles', t, 'sum', sum(t.values()), 'old 5800')
    PW.fold_actions(False); print(f'\nTAIL {"FAILED: "+str(len(BAD)) if BAD else "all checks passed"}'); sys.stdout.flush()
    if BAD: os._exit(3)


if __name__ == '__main__': main()
