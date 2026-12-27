# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, control surfaces stage 2: the two canted fins as ALL-MOVING surfaces (NOTES-tail-cs.md, SCOPE-CONTROL-SURFACES.md).
import part_tail_cs; part_tail_cs.apply(module)      module = part_wing_tail or a copy of it with the same fin functions
apply() replaces module.fin and wraps module.build and module.fold_actions; it adds module.fin_actions(on) and module.fin_pivots(). Nothing else is touched.
Skin at neutral = the old one, except: no ruddervator, and a cut around the root. The cut lies in a plane square to the pivot axis, so the fin's root rib
turns IN that plane, 1.5 mm from the end rib of the fixed root: no hole and no contact at any angle. Both rims have a small chamfer = the visible line.
Chain per fin, all turning about the same axis (local Y, pointing to the LEFT wing side on both fins, so a positive turn = trailing edge up):
  mq25_wing_tail_fin_<s>_frame (static) > mq25_wing_tail_elevator_<s> (15 R / 16 L) > mq25_wing_tail_rudder_<s> (17 R / 18 L) > mq25_wing_tail_fin<s> (mesh)
  angle, trailing edge up:  right = E x arg15 + R x arg17,  left = E x arg16 - R x arg18.  No roll input: tried and dropped by the owner 2026-12-23
fold_actions(False) also takes the fin actions off (fins neutral at every frame), fold_actions(True) keys them: every stage that already switches the fold
gets the fins for free. Frame = 100 + 100 x argument, 0 .. 200."""
import math
import bpy
from mathutils import Vector, Matrix
import rlib as R, layout as L

ARG_ELEVATOR, ARG_RUDDER = dict(R=15, L=16), dict(R=17, L=18)
E_DEG, R_DEG = 22.0, 15.0            # degrees at argument 1; R small: the rudder argument goes to +-1 with every taxi turn (server run 14), wings folded
PIVOT_CHORD = 0.33                   # pivot axis, fraction of the chord from the leading edge (web2/pax_adn_tail, see the notes)
CUT_Y = 1.60                         # |y| where the axis goes through the cut
GAP, CHAMFER = 0.0015, 0.004         # between the two ribs; rim of both, m
ROOT = dict(L='mq25_wing_tail_finrootL', R='mq25_wing_tail_finrootR')      # fixed root
FIN = dict(L='mq25_wing_tail_finL', R='mq25_wing_tail_finR')               # moving fin
FRAME = {s: f'mq25_wing_tail_fin_{s}_frame' for s in 'LR'}
ELEV = {s: f'mq25_wing_tail_elevator_{s}' for s in 'LR'}
RUD = {s: f'mq25_wing_tail_rudder_{s}' for s in 'LR'}                      # innermost: what rides on a fin is parented to this one and follows both


def axis(W):
    """left fin: (point on the axis in the cut plane, unit direction toward the tip)"""
    P = []
    for y in (CUT_Y, L.FIN_TIP_LE[1]): x, c, z, _ = W.fin_at(y); P.append(Vector((x-PIVOT_CHORD*c, y, z)))
    return P[0], (P[1]-P[0]).normalized()


def angles(e_r=0, e_l=0, r_r=0, r_l=0):
    """arguments 15, 16, 17, 18 -> degrees, trailing edge up (right, left)"""
    return E_DEG*e_r+R_DEG*r_r, E_DEG*e_l-R_DEG*r_l


def fin_solids(W, body):
    """left side -> (fixed root bmesh, moving fin bmesh, uncut skin bmesh). The panel, its fairing tables and its rows are those of module.fin, caught there."""
    got = {}; P0, S0 = W.Panel, W.slots
    class Catch(P0):
        def __init__(s, *a, **k): P0.__init__(s, *a, **k); got['p'] = s
    def no_slots(w, *a): return []
    W.Panel, W.slots = Catch, no_slots
    try: b, skin, _ = W._fin_before_tail_cs(body)
    finally: W.Panel, W.slots = P0, S0
    b.free(); p = got['p']; n = W.N_FIN; c, a = axis(W); f = p.foil(W.fin_at(CUT_Y)[3], W.fin_at(CUT_Y)[1])
    if p.anchor is None: raise R.RlibError('fin: the root rows are not aligned to the body')
    def at(i, y, yr=CUT_Y): x, z = p.pt(i, n, *f[i], yr, y); return Vector((x, y, z))
    def on_plane(d):
        """airfoil ring on the skin, d meters outboard of the axis point, square to the axis: span position and point of every chord station"""
        out = []
        for i in range(len(f)):
            lo, hi = p.anchor[i], 2.4
            if (at(i, lo)-c).dot(a) > d: raise R.RlibError(f'fin cut: chord station {i} is still inside the body')
            for _ in range(48):
                m = (lo+hi)/2
                if (at(i, m)-c).dot(a) > d: hi = m
                else: lo = m
            out.append((lo+hi)/2)
        return out, [at(i, y) for i, y in enumerate(out)]
    def rim(d):
        """the ring in plane d, CHAMFER inside the skin (thin places: a third of the thickness)"""
        Q = on_plane(d)[1]; m = len(Q); o = []
        for i, q in enumerate(Q):
            t = Q[max(i-1, 0)]-Q[min(i+1, m-1)]; nr = t.cross(a).normalized(); k = Q[m-1-i]
            if i == n: nr = (Q[n-3]+Q[n+3]-2*q); nr = (nr-a*nr.dot(a)).normalized(); o.append(q+nr*CHAMFER); continue
            if nr.dot(k-q) < 0: nr = -nr
            o.append(q+nr*min(CHAMFER, .33*(k-q).length))
        return o
    g = GAP/2; Y0, r0 = on_plane(-g-CHAMFER); Y1, r1 = on_plane(g+CHAMFER)
    # fixed root: the old rows up to the line where the fairing comes out of the body, then rows that turn from that line into the cut plane
    ys = [.86, 1.0, 1.12, 1.21, 1.28, 1.335, 1.38, 1.415, 1.442, 1.464, 1.483, 1.50]
    A = p.anchor; root = [p.ring(y) for y in ys]+[[at(i, u+(v-u)*t) for i, (u, v) in enumerate(zip(A, Y0))] for t in (.035, .075, .12, .17, .23, .30, .39, .50, .64, .82)]+[r0, rim(-g)]
    b = R.new(); R.loft(b, root, sharp=(0, -1), seam=(0, n), sharp_rings=(-2,), cap0='flat', cap1='flat')
    # moving fin: rows from the cut plane to a straight chordwise row, then the old ones
    y2 = 2.10; Y = lambda t: [u+(y2-u)*t for u in Y1]
    fin = [rim(g), r1]+[[at(i, y) for i, y in enumerate(Y(t))] for t in (.10, .22, .36, .52, .74)]+[p.ring(y) for y in (y2, 2.32, 2.7, 3.4, 4.1, 4.62)]+W.tip_rings(p, L.FIN_TIP_LE[1], .005)
    m = R.new(); R.loft(m, fin, sharp=(0, -1), seam=(0, n), sharp_rings=(1,), cap0='flat', cap1='flat')
    return b, m, skin


def make_root(W, b, skin, body_bm, mat):
    """fixed root on both sides, marked and shaded exactly as build() does the fin"""
    keep = {e for e in b.edges if not e.smooth}; R.sharp_by_angle(b, 38)
    for e in b.edges:
        if e not in keep: e.smooth = True
    o = R.make_object(ROOT['L'], b, mat, free=False); R.normals_from(o, skin); W.melt_normals(o, body_bm, .11, True)
    m = R.mirrored(b); q = R.make_object(ROOT['R'], m, mat); W.mirror_normals(o, q); b.free(); return [o, q]


def hang_fin(W, side):
    """fin mesh into the space of its two pivots; no parent-inverse anywhere (the exporter ignores it)"""
    c, a = axis(W); y = a if side == 'L' else Vector((-a.x, a.y, -a.z)); c = c if side == 'L' else Vector((c.x, -c.y, c.z))
    x = Vector((1, 0, 0)); x = (x-y*x.dot(y)).normalized(); z = x.cross(y); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = c; par = None
    for n, B in ((FRAME[side], M), (ELEV[side], Matrix()), (RUD[side], Matrix())):
        if n in bpy.data.objects: raise R.RlibError(f'{n} exists already')
        e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.empty_display_size = .15; e.rotation_mode = 'XYZ'; e.parent = par; e.matrix_basis = B; par = e
    o = bpy.data.objects[FIN[side]]; m = o.data; N = [n.vector.copy() for n in m.corner_normals]; m.transform(M.inverted()); Q = M.to_3x3().inverted()
    m.normals_split_custom_set([(Q @ n).normalized() for n in N]); m.update(); o.parent = par; o.matrix_basis = Matrix(); bpy.context.view_layer.update()


def specs():
    """(pivot, action name, degrees at argument 1)."""
    return [(bpy.data.objects[n[s]], f'{arg[s]}_{k}_{s}', d*(-1 if k == 'rudder' and s == 'L' else 1)) for k, n, arg, d in (('elevator', ELEV, ARG_ELEVATOR, E_DEG), ('rudder', RUD, ARG_RUDDER, R_DEG)) for s in 'RL']


def fin_pivots(): return {s: bpy.data.objects[RUD[s]] for s in 'LR'}


def fin_actions(on):
    """on: key the four pivots (three linear keys: -1, 0, +1). off: actions away, fins neutral at every frame."""
    if any(RUD[s] not in bpy.data.objects for s in 'LR'): return                    # called from inside build(), before the fins hang
    for p, nm, deg in specs():
        p.animation_data_clear(); p.rotation_euler = (0, 0, 0)
        if nm in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[nm])
        if not on: continue
        for f in (0, 100, 200): p.rotation_euler = (0, math.radians(deg)*(f-100)/100, 0); p.keyframe_insert(data_path='rotation_euler', frame=f)
        ad = p.animation_data; ad.action.name = nm
        if hasattr(ad.action, 'fcurves'): fc = ad.action.fcurves
        else:
            from bpy_extras import anim_utils
            fc = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves
        for q in fc:
            for k in q.keyframe_points: k.interpolation = 'LINEAR'
    bpy.context.scene.frame_set(bpy.context.scene.frame_current); bpy.context.view_layer.update()


def ride_fin(o, side):
    """hang an object, modeled in world space with the fins NEUTRAL, on a fin (formation strips): as lightpos_r.ride for the wing tips"""
    p = bpy.data.objects[RUD[side]]; Q = bpy.data.objects[FRAME[side]].matrix_world.inverted()
    if max(abs(v) for n in (ELEV, RUD) for v in bpy.data.objects[n[side]].rotation_euler) > 1e-9: raise RuntimeError('ride_fin: the fins are not neutral, call fin_actions(False) first')
    if o.type == 'MESH':
        if any(abs(o.matrix_world[i][j]-(i == j)) > 1e-6 for i in range(4) for j in range(4)): raise RuntimeError(f'ride_fin: {o.name} has a transform of its own')
        m = o.data; N = [n.vector.copy() for n in m.corner_normals]; T = Q.to_3x3(); m.transform(Q); m.normals_split_custom_set([(T @ n).normalized() for n in N]); m.update()
        for c in o.children: c.matrix_basis = Q @ c.matrix_basis
    else: o.matrix_basis = Q @ o.matrix_basis
    o.parent = p; o.matrix_parent_inverse.identity(); bpy.context.view_layer.update()


def apply(W):
    """patch the module W; safe to call twice"""
    if getattr(W, '_fin_before_tail_cs', None): return W
    W._fin_before_tail_cs = W.fin; build0, fold0 = W.build, W.fold_actions; hold = {}
    def fin(body):
        root, m, skin = fin_solids(W, body); hold['root'] = root; hold['skin'] = skin.copy(); return m, skin, []
    def fold_actions(on): fold0(on); fin_actions(on)
    def build(mat, ctx=None):
        own = not (ctx and ctx.get('body_skin')); bm = W.body_skin(ctx); out = build0(mat, dict(ctx or {}, body_skin=bm)); out += make_root(W, hold.pop('root'), hold['skin'], bm, mat); hold.pop('skin').free()
        for s in 'LR': hang_fin(W, s)
        if own: bm.free()
        fin_actions(True); return out
    W.fin, W.build, W.fold_actions, W.fin_actions, W.fin_pivots, W.ride_fin = fin, build, fold_actions, fin_actions, fin_pivots, ride_fin; return W
