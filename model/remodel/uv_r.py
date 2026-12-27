# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, surface stage 1: UV layout, one 0..1 atlas, layer `UVMap`.
blender -b DIR/mq25.blend -P uv_r.py -- --out DIR [--size 4096]        -> DIR/mq25.blend, DIR/uv_report.json
Marked seams + seams where the weight class changes + seams by angle where an island stretches; equal texel density times weight."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
import layout as L, surf_r as S, part_wing_tail as PW

AFT_X = -2.45                       # body behind the main wells = "aft fuselage" (weight 1.5)
PAD = 8                             # texels between islands at 4096
BAD = dict(aniso=1.30, area=1.45)   # 95th percentile stretch an island may have before it is cut again
W_SEE, W_HID = 1.5, 0.5


def weights(parts, cls):
    """per face 0.5 / 1 / 1.5"""
    trees = {p.name: p.bvh() for p in parts}; box = {p.name: (p.V.min(0), p.V.max(0)) for p in parts}; out = {}; d = Vector((.31, .17, .935)).normalized()
    def inside(tree, q):
        o = Vector(q); n = 0
        for _ in range(60):
            h, nr, _, _ = tree.ray_cast(o, d)
            if h is None: break
            n += 1 if nr.dot(d) > 0 else -1; o = h+d*1e-5
        return n > 0
    for p in parts:
        n = p.name; w = np.ones(p.nf); c = cls[n]
        if n.startswith('mq25_store') or 'door' in n or n == 'mq25_fuselage_nozzle_dark': w[:] = W_SEE
        if n in ('mq25_wing_tail_wingL', PW.FOLD_OUTER['L']) or 'fin' in n or S.is_surface(n) and n.endswith('L'): w[c['under'] > .5] = W_SEE
        if n == 'mq25_fuselage_body': w[p.fc[:, 0] < AFT_X] = W_SEE
        hid = c['well'] | (n in (*S.BAY_PARTS, 'mq25_fuselage_duct_dark'))
        me = p.o.data; near = [q for q in parts if q is not p and not S.twins(n, q.name) and (box[q.name][0] < box[n][1]).all() and (box[q.name][1] > box[n][0]).all()]
        for i, f in enumerate(me.polygons):
            if hid[i]: continue
            fc, fn = p.fc[i], p.fn[i]
            for q in near:                                          # wholly inside another solid
                lo, hi = box[q.name]
                if (fc < lo).any() or (fc > hi).any(): continue
                if inside(trees[q.name], fc+fn*.002) and all(inside(trees[q.name], p.V[v]*.98+fc*.02) for v in f.vertices): hid[i] = True; break
            if hid[i]: continue
            v0 = Vector(p.V[f.vertices[0]]-fc).normalized(); m = Vector(fn); v1 = m.cross(v0); o = Vector(fc)+m*.001; ok = True     # faces another wall at once (backs of liners)
            for r in (m, (m+v0*.7).normalized(), (m-v0*.7).normalized(), (m+v1*.7).normalized(), (m-v1*.7).normalized()):
                if not any(trees[q.name].ray_cast(o, r, .06)[0] for q in near+[p]): ok = False; break
            hid[i] = ok
        if n.startswith(S.HOOK_SEEN): hid[:] = False                # doors 14 mm from the stowed hook, arm near the ceiling: in plain sight when open
        if 'tail_fin' in n and hasattr(PW, 'fin_pivots'):                                         # R6: root ribs, 1.5 mm from each other at neutral, in sight when the fin turns
            import part_tail_cs as T; co, ax = T.axis(PW); sd = np.array([1, -1 if n.endswith('R') else 1, 1]); hid[(np.abs(((p.fc*sd-np.array(co))@np.array(ax))) < .006) & (np.abs((p.fn*sd)@np.array(ax)) > .9)] = False
        hid[c['seen']] = False                                      # R6: bay, cove, noses, end faces, undersides: shut away here, in sight when the surfaces move
        if c['joint'] is not None: hid[c['joint'] > 0] = False; w[c['joint'] > 0] = 1        # in plain sight when the wing is folded
        w[hid] = W_HID; out[n] = w
    return out


def tidy(p, w):
    """no confetti: inside an island, patches of one weight smaller than 0.05 m2 or 6 % take the island's main weight; the rest get a seam"""
    me = p.o.data; cut = p.seams(); ef = np.full((len(me.edges), 2), -1); isl = p.comps(cut); w = w.copy()
    for f in me.polygons:
        for li in f.loop_indices: e = me.loops[li].edge_index; ef[e][0 if ef[e][0] < 0 else 1] = f.index
    both = ef[:, 1] >= 0; ia = np.bincount(isl, p.fa)
    for _ in range(3):
        c2 = cut.copy(); c2[both] |= w[ef[both, 0]] != w[ef[both, 1]]; g = p.comps(c2); ga = np.bincount(g, p.fa)
        main = np.zeros(len(ia))
        for k in range(len(ia)): m = isl == k; u = np.unique(w[m]); main[k] = u[np.argmax([p.fa[m & (w == q)].sum() for q in u])]
        small = (ga[g] < .05) | (ga[g] < .06*ia[isl]); w = np.where(small, main[isl], w)
    c2 = cut.copy(); c2[both] |= w[ef[both, 0]] != w[ef[both, 1]]; me.edges.foreach_set('use_seam', c2); return w, int(c2.sum()-cut.sum())


def border(p, lab):
    """seams where skin, fold groove and joint surfaces meet: they are colored and baked differently, no texel may hold two of them"""
    me = p.o.data; s = p.seams(); f1 = {}
    for f in me.polygons:
        for li in f.loop_indices:
            e = me.loops[li].edge_index; g = f1.setdefault(e, f.index)
            if lab[g] != lab[f.index]: s[e] = True
    me.edges.foreach_set('use_seam', s)


def unwrap(parts):
    for o in bpy.data.objects: o.select_set(False)
    for p in parts: p.o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0].o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, correct_aspect=False, margin=0); bpy.ops.object.mode_set(mode='OBJECT')


def stretch(p, isl, uv):
    """per island (95th percentile anisotropy, 95 / 5 percentile area scale, flipped share)"""
    a, b, _, _, det = p.singular(uv); it = isl[p.tf]; out = {}
    for k in np.unique(it):
        m = (it == k) & (p.ta > 1e-9)
        if not m.any(): out[k] = (1, 1, 0); continue
        def pc(v, w, q): o = np.argsort(v); c = np.cumsum(w[o]); return v[o][min(np.searchsorted(c, q*c[-1]), len(o)-1)]
        an, ar, w = a[m]/np.maximum(b[m], 1e-12), a[m]*b[m], p.ta[m]; s = np.sign(np.sum(det[m])); out[k] = (pc(an, w, .95), math.sqrt(pc(ar, w, .95)/max(pc(ar, w, .05), 1e-12)), float(w[det[m]*s < 0].sum()/w.sum()))
    return out


def recut(p, isl, bad, ang):
    """seams by rule inside the islands `bad`: edges that fold more than `ang` degrees"""
    me = p.o.data; s = p.seams(); f2 = {}; n0 = s.sum()
    for f in me.polygons:
        if isl[f.index] in bad:
            for li in f.loop_indices: f2.setdefault(me.loops[li].edge_index, []).append(f.index)
    for e, fs in f2.items():
        if len(fs) == 2 and np.dot(p.fn[fs[0]], p.fn[fs[1]]) < math.cos(math.radians(ang)): s[e] = True
    me.edges.foreach_set('use_seam', s); return int(s.sum()-n0)


def charts(p, isl, bad):
    """last resort for what is still stretched: faces grouped by the nearest of 6 axis directions of the island's own frame"""
    me = p.o.data; s = p.seams(); lab = np.full(p.nf, -1)
    for k in bad:
        m = isl == k; C = (p.fn[m]*p.fa[m][:, None]).T@p.fn[m]; _, E = np.linalg.eigh(C); d = p.fn[m]@E; j = np.argmax(np.abs(d), 1); lab[m] = 2*j+(d[np.arange(len(j)), j] > 0)
    f2 = {}
    for f in me.polygons:
        if lab[f.index] >= 0:
            for li in f.loop_indices: f2.setdefault(me.loops[li].edge_index, []).append(f.index)
    for e, fs in f2.items():
        if len(fs) == 2 and lab[fs[0]] != lab[fs[1]]: s[e] = True
    me.edges.foreach_set('use_seam', s)


def lay(p, isl, w, uv):
    """scale islands to world size x weight and turn them so that aircraft X runs along U or V (else the tightest box)"""
    it = isl[p.tf]; _, _, Pu, Pv, det = p.singular(uv); lf = np.empty(len(p.o.data.loops), int); lf[p.tl.ravel()] = np.repeat(it, 3)
    for k in np.unique(it):
        m = it == k; A = p.ta[m].sum(); a = np.abs(det[m]).sum()/2; li = lf == k; q = uv[li]
        if a < 1e-14: S.die(f'{p.name}: island without UV area')
        s = math.sqrt(A/a)*w[isl == k][0]; gx = np.array([(Pu[m, 0]*np.abs(det[m])).sum(), (Pv[m, 0]*np.abs(det[m])).sum()]); g = np.linalg.norm(gx)/np.abs(det[m]).sum()*math.sqrt(a/A)
        if g > .5: th = -math.atan2(gx[1], gx[0])
        else:
            best = None
            for d in range(0, 90, 3):
                r = math.radians(d); R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]]); e = np.ptp(q@R.T, axis=0); best = min(best or (9e9, 0), (e[0]*e[1], r))
            th = best[1]
        R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]); uv[li] = (q-q.mean(0))@R.T*s*.02
    return uv


def main():
    out = S.opt('--out'); size = int(S.opt('--size', 4096)); vis = S.visual()
    for o in vis:
        if o.data.users > 1: S.die(f'{o.name}: shared mesh data')
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap'); o.data.uv_layers.active = o.data.uv_layers['UVMap']
    parts = [S.Part(o) for o in vis]; cls = S.classify(parts); S.say('objects', len(parts)); W = weights(parts, cls); S.say('weights')
    marked = sum(p.seams().sum() for p in parts)
    for p in parts:
        if S.is_wing(p.name) or S.is_surface(p.name): c = cls[p.name]; border(p, c['kind']*10+(c['joint'] if c['joint'] is not None else 0))
    for p in parts: W[p.name], _ = tidy(p, W[p.name])
    first = None; cuts = []
    for step, ang in enumerate((55, 35, 22, None, 0)):
        unwrap(parts); left = 0; worst = []
        for p in parts:
            isl = p.comps(p.seams()); st = stretch(p, isl, p.uv()); ar = np.bincount(isl, p.fa)
            bad = [k for k, (an, a, fl) in st.items() if an > BAD['aniso'] or a > BAD['area'] or fl > .001]; left += len(bad)
            worst += [(round(float(st[k][0]), 2), round(float(st[k][1]), 2), round(float(st[k][2]), 3), round(float(ar[k]), 3), p.name) for k in bad]
            if bad and ang: recut(p, isl, bad, ang)
            elif bad and ang is None: charts(p, isl, bad)
        cuts.append(left); worst.sort(key=lambda w: -w[3]); S.say('unwrap pass', step, 'stretched islands', left, worst[:8])
        first = first or worst[:12]
        if not left: break
    n_isl = 0
    for p in parts: isl = p.comps(p.seams()); n_isl += isl.max()+1; p.set_uv(lay(p, isl, W[p.name], p.uv()))
    for p in parts: p.o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=(PAD+1.5)/4096, shape_method='CONCAVE', merge_overlap=False)
    bpy.ops.object.mode_set(mode='OBJECT'); S.say('packed', n_isl, 'islands')
    # ---- measure
    R = S.Raster(parts, size); S.say('raster'); ids = np.full(size*size, -1, np.int32); base = 0; tot = {}; An = []; Ar = []; Wt = []; umin, umax = 9, -9
    for p, m, t, w in R.slices():
        isl = p.comps(p.seams()); ids[R.pix[m]] = base+isl[p.tf[t]]; base += isl.max()+1
    for p in parts:
        uv = p.uv(); umin, umax = min(umin, uv.min()), max(umax, uv.max()); a, b, *_ = p.singular(uv); ok = p.ta > 1e-9; g = np.sqrt(a*b)*size; f = W[p.name][p.tf]; An.append((a/b)[ok]); Ar.append((g/f)[ok]); Wt.append(p.ta[ok])
        for q in (.5, 1, 1.5):
            k = ok & (f == q); x = tot.setdefault(q, [0, 0]); x[0] += p.ta[k].sum(); x[1] += (g*p.ta)[k].sum()
    An, Ar, Wt = map(np.concatenate, (An, Ar, Wt)); pc = lambda v, q: float(v[np.argsort(v)][np.searchsorted(np.cumsum(Wt[np.argsort(v)]), q*Wt.sum())])
    I = ids.reshape(size, size); r = round(PAD*size/4096); touch = 0                                  # smallest gap: texels of another island within PAD
    for dy in range(0, r+1):
        for dx in range(-r, r+1):
            if (dy, dx) <= (0, 0) or dx*dx+dy*dy >= r*r: continue
            A = I[:size-dy, max(0, -dx):size-max(0, dx)]; B = I[dy:, max(0, dx):size+min(0, dx)]; touch += int(((A >= 0) & (B >= 0) & (A != B)).sum())
    rep = dict(size=size, islands=int(n_isl), objects=len(parts), triangles=int(R.off[-1]), seams_marked=int(marked), seams_final=int(sum(p.seams().sum() for p in parts)), fill=round(len(R.pix)/size**2, 4),
               texels_per_meter={str(q): round(v[1]/v[0], 1) for q, v in tot.items() if v[0]}, area_m2={str(q): round(v[0], 1) for q, v in tot.items()}, uv_range=[round(float(umin), 5), round(float(umax), 5)],
               stretch_aniso=dict(p50=round(pc(An, .5), 3), p95=round(pc(An, .95), 3), p99=round(pc(An, .99), 3)), density_p5_p95=[round(pc(Ar, .05), 1), round(pc(Ar, .95), 1)],
               overlap_texels=R.twice, overlap_objects={f'{a} / {b}': k for (a, b), k in R.pairs.items()}, texel_pairs_closer_than_pad=touch, stretched_islands_per_pass=cuts, worst_first_pass=first)
    json.dump(rep, open(os.path.join(out, 'uv_report.json'), 'w'), indent=1, default=float); print('UV REPORT', json.dumps(rep, default=float))
    if umin < 0 or umax > 1: S.die('UVs outside 0..1')
    S.save_blend(out); S.say('UV done')


if __name__ == '__main__':
    try: main()
    except Exception: import traceback; traceback.print_exc(); S.die('uv_r failed')
