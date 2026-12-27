# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Add a trailing refueling hose + basket to the MQ-25 (2026-12-16; 0.34 rebuild 2026-12-19). Blender axes: +X fwd, +Y left,
+Z up. Basket centre = DCS refueling point {-16.0, -1.75, -3.5} -> Blender (-16.0, +3.5, -1.75) = connector Drogue1 at arg 42 = 1.
Hose from the store tail (REFUEL_DROGUE empty) to the basket coupling.
Run: blender -b DIR/mq25.blend -P add_drogue.py -- --out DIR --drogue-png DIR/mq25_drogue.png"""
import sys, math, bpy, bmesh
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
ROLL = float(args[args.index('--roll') + 1]) if '--roll' in args else -90.0   # 0.21: -90 = A-6E Drogue1 axes (0.17-0.20 were built with --roll -90)
out = args[args.index('--out') + 1].rstrip('/\\')
# 0.21 (owner 12-16 "we need better textures on the hose and drogue"): hose + basket get their OWN material 'Drogue' with
# texture mq25_drogue (Textures/, same under every livery; liveries only swap 'Airframe'). Layout = drogue_texture.py (0.34):
# hose u .02-.23 | coupling u .27-.48 | canopy outside u .52-.73 v .30-.90, rim v .90-1, throat v 0-.28 |
# lamp + lens swatches u .752-.768 (add_lights.py) | canopy inside u .77-.98 v 0-.48, struts v .52-1.
DROGUE_PNG = args[args.index('--drogue-png') + 1] if '--drogue-png' in args else None
mat = bpy.data.materials.new('Drogue'); mat.use_nodes = True
_nt = mat.node_tree; _bsdf = next(n for n in _nt.nodes if n.type == 'BSDF_PRINCIPLED')
_tex = _nt.nodes.new('ShaderNodeTexImage')
if DROGUE_PNG:
    _img = bpy.data.images.load(DROGUE_PNG); _img.name = 'mq25_drogue'; _tex.image = _img
_nt.links.new(_tex.outputs['Color'], _bsdf.inputs['Base Color']); _bsdf.inputs['Roughness'].default_value = 0.6
start = bpy.data.objects['REFUEL_DROGUE'].location.copy() if 'REFUEL_DROGUE' in bpy.data.objects else Vector((-1.8, 3.5, -0.84))
end = Vector((-16.0, 3.5, -1.75))
DIR = (end - start).normalized(); L = (end - start).length          # hose line, 14.23 m
def new_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); return o

# ---------------- basket (0.34, owner 12-19 "look at the basket details texture"; screenshot: 0.23-0.33 open spoked basket
# read like a bicycle wheel and let the hose show through it). Now a Navy-style drogue (31-301 buddy store / MA-4 coupling):
# silver hose swivel + dark coupling body + polished reception throat; 24 flat struts; a fabric canopy over the outer 70 %
# of the struts (two-sided, panels billow between the struts); dark rim band. Origin = basket point = Drogue1 (unchanged).
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
def P(x, r, ang): return end + Vector((x, math.cos(ang) * r, math.sin(ang) * r))
def quad(vs, uvs):
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, uvs): lp[uvl].uv = uv
    return f
def band(prof, seg, u0, uw, vs):
    """rings [(x, r)...] around the axis, faces between consecutive rings; UV u = segment, v = vs[ring]."""
    R = [[bm.verts.new(P(x, r, math.tau * k / seg)) for k in range(seg)] for x, r in prof]
    for a in range(len(R) - 1):
        for k in range(seg):
            k1 = (k + 1) % seg; ua, ub = u0 + uw * k / seg, u0 + uw * (k + 1) / seg
            quad((R[a][k], R[a][k1], R[a + 1][k1], R[a + 1][k]), ((ua, vs[a]), (ub, vs[a]), (ub, vs[a + 1]), (ua, vs[a + 1])))
    return R
# coupling (x = metres forward of the basket point): swivel nose .50-.38 (silver, r .068-.078 so the 3.7 deg hose line stays
# inside it), body .38-.03 (dark), flange, throat
COUP = [(0.50, 0.068), (0.47, 0.076), (0.40, 0.078), (0.385, 0.090), (0.33, 0.102), (0.22, 0.113), (0.09, 0.122),
        (0.045, 0.138), (0.0, 0.138), (0.0, 0.092), (0.02, 0.078), (0.14, 0.062)]
CV = [0.0, 0.05, 0.13, 0.17, 0.25, 0.38, 0.52, 0.62, 0.70, 0.78, 0.86, 1.0]
C = band(COUP, 32, 0.27, 0.21, CV)
f = bm.faces.new(list(reversed(C[0])))
for lp in f.loops: lp[uvl].uv = (0.30, 0.02)            # nose cap: silver
# 0.35 (owner 12-19 on TEST 0.20: "if you look into the drouge things arenot lined up"): the throat bottom was built facing
# FORWARD, so from behind DCS culled it and you looked through the hollow coupling at the silver nose cap and the hose end,
# both off-centre (the hose comes in 3.7 deg off the axis). Now it faces aft (toward the probe) and is dark.
f = bm.faces.new(list(reversed(C[-1])))
for lp in f.loops: lp[uvl].uv = (0.62, 0.02)            # throat bottom: dark, faces aft
# 0.35 (owner: "i like the old drogue better"): back to the 0.23-0.33 OPEN basket - 32 thin light spokes from the hub to a
# tan canvas ring (Navy S-3B ARS photo, Commons 2004). Same axis + centre as the coupling (end, world X): concentric.
def band_closed(prof, seg, u0, uw, vs):
    R = [[bm.verts.new(P(x, r, math.tau * k / seg)) for k in range(seg)] for x, r in prof]
    for a in range(len(R)):
        b = (a + 1) % len(R); va, vb = vs[a], (vs[b] if b else vs[-1] + (vs[-1] - vs[-2]))
        for k in range(seg):
            k1 = (k + 1) % seg; ua, ub = u0 + uw * k / seg, u0 + uw * (k + 1) / seg
            quad((R[a][k], R[a][k1], R[b][k1], R[b][k]), ((ua, va), (ub, va), (ub, vb), (ua, vb)))
NS = 32
for k in range(NS):
    a = math.tau * (k + 0.5) / NS
    p0, p1 = P(-0.02, 0.125, a), P(-0.55, 0.355, a)
    ax = (p1 - p0).normalized(); s1 = Vector((0, -math.sin(a), math.cos(a))); s2 = ax.cross(s1).normalized()
    h = 0.006; corners = [s1 * h + s2 * h, -s1 * h + s2 * h, -s1 * h - s2 * h, s1 * h - s2 * h]
    A = [bm.verts.new(p0 + c) for c in corners]; B = [bm.verts.new(p1 + c) for c in corners]
    for m in range(4):
        m1 = (m + 1) % 4
        quad((A[m], A[m1], B[m1], B[m]), ((0.80, 0.55), (0.95, 0.55), (0.95, 0.95), (0.80, 0.95)))
    quad(A, [(0.85, 0.6)] * 4); quad(B, [(0.85, 0.6)] * 4)    # 0.35: end caps (closed box, so the normals can be made outward)
# canvas ring: closed band (outer lip, trailing edge, inner face) at the open end, 32 panels = 32 spokes (0.23 geometry)
band_closed([(-0.52, 0.360), (-0.67, 0.385), (-0.67, 0.345), (-0.52, 0.335)], NS, 0.77, 0.21, [0.0, 0.2, 0.3, 0.45])
# 0.35: every basket part is a closed solid - make all faces point OUT of their solid. 0.23-0.34 had the coupling built
# inside out (84 % of its faces pointing inward, nose cap facing aft, throat bottom facing forward): DCS culls back faces,
# so from behind you saw into the coupling at its far wall and the silver nose cap, off-centre with the view angle.
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
o = new_obj('mq25_basket', bm)

# ---------------- hose (0.34, owner 12-19 "the hose protrudes through the basket" + "hose take up isn't animated").
# Straight along the store->basket line (local +X = DIR). Its tip now ends INSIDE the coupling's swivel nose, 0.38 m ahead of
# the basket point (0.27-0.33 ended at the basket point, i.e. in the reception throat, and the open spokes showed it).
# Take-up like a reel (ED KA-6D telescopes 6 hose bones on arg 42): for 42 = 0.8..1 the hose SLIDES into the store
# (bands move into the store as the receiver pushes the basket forward, 2.85 m of travel); below 0.8 (paying out / stowing)
# it scales. The part that slid in is cut into short pieces that vanish (EDM visibility on 42) once inside the store, so no
# hose ever sticks out of the store when DCS swings the hose on 43/44.
HR, SEG = 0.035, 12
TB = 0.38                       # tip ahead of the basket point (inside the coupling nose)
LH = L - TB                     # local x of the tip (arg 42 = 1)
DISK = -0.26                    # store's dark cup bottom (0.26 m inside the store lip), hose local x
HID = -0.76                     # hose kept no deeper than this inside the store
X0H = 0.2 * L + HID             # main piece starts here (2.09 m): at 42 = 0.8 its front sits at HID
NP = 6; PL = (X0H - HID) / NP   # 6 pieces of 0.475 m between HID and X0H
VT = lambda x: (x - HID) / (LH - HID)    # texture v along the whole hose
def tube(name, x0, x1, nseg, off=0.0):
    """off (0.36 chain): vertices are written at x - off (the piece's joint frame); UV v still from the hose-local x."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); rings = []
    xs = [x0 + (x1 - x0) * i / nseg for i in range(nseg + 1)]
    for x in xs: rings.append([bm.verts.new((x - off, math.cos(k * math.tau / SEG) * HR, math.sin(k * math.tau / SEG) * HR)) for k in range(SEG)])
    for i in range(nseg):
        for k in range(SEG):
            k1 = (k + 1) % SEG; ua, ub = 0.02 + 0.21 * k / SEG, 0.02 + 0.21 * (k + 1) / SEG
            f = bm.faces.new((rings[i][k], rings[i][k1], rings[i + 1][k1], rings[i + 1][k]))
            for lp, uv in zip(f.loops, ((ua, VT(xs[i])), (ub, VT(xs[i])), (ub, VT(xs[i + 1])), (ua, VT(xs[i + 1])))): lp[uvl].uv = uv
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(list(reversed(ring)) if rev else ring)
        for lp in f.loops: lp[uvl].uv = (0.03, 0.5)
    return new_obj(name, bm)
hose = bpy.data.objects.new('mq25_hose', None); bpy.context.scene.collection.objects.link(hose); hose.empty_display_size = 0.3
# 0.36 (--chain): the trailing hose becomes 8 rigid segments on a joint chain (built near the end of this script); without
# --chain this script builds 0.35b exactly as before.
CHAIN = '--chain' in args
# 0.37: --segments N (default 8 = 0.36 exactly). Joint j (1..N) args 900+2(j-1) / 901+2(j-1); payout arg = 900 + 2N
# (N = 8 -> 916 as 0.36, N = 24 -> 948).
NJ = int(args[args.index('--segments') + 1]) if '--segments' in args else 8
PAY = 900 + 2 * NJ
# 0.38: --bake hose_bake.json (with --chain --segments 24): baked shape sequences, one draw arg each (slinky 950, droop 951,
# whip 952). Per table: keys (arg values), joints[j][k] = joint j up/down in 900-arg units (1 = 30 deg, + = up), pay[k] in
# 948 units (1 = 0.5 m). Each joint with a non-zero column gets one extra empty per arg between its 'a' (up/down) and 'b'
# (left/right) empties: all of them turn about the same local axis at the same point, so the up/down angles add EXACTLY
# (rotations about one axis commute) and left/right still comes after the summed up/down, as in 0.37. Payout: one extra
# empty per arg under mq25_hose_payout (translations add exactly). Every table is zero at key 0: all new args 0 = 0.37.
BAKE = None
if '--bake' in args:
    import json as _json
    BAKE = _json.load(open(args[args.index('--bake') + 1]))['tables']
    assert all(len(t['joints']) == NJ for t in BAKE), 'bake table joint count != --segments'
    assert all(abs(v) < 1e-12 for t in BAKE for v in [t['pay'][0]] + [c[0] for c in t['joints']]) and all(t['keys'][0] == 0 for t in BAKE), 'bake tables must be zero at key 0'
if not CHAIN:
    main = tube('mq25_hose_main', X0H, LH, 24); main.parent = hose; main.matrix_parent_inverse.identity()
pieces = []
for i in (range(NP) if not CHAIN else ()):
    pc = tube(f'mq25_hose_reel{i}', HID + PL * i, HID + PL * (i + 1), 2); pc.parent = hose; pc.matrix_parent_inverse.identity(); pieces.append(pc)
basket = o
def pivot_at(ob, p):
    me = ob.data
    for v in me.vertices: v.co -= p
    ob.location = p
pivot_at(basket, end)
# 0.35b (owner 12-19 on the side render: "why is the tube off center?"): the hose runs along the store->basket line, 3.67 deg
# nose-up of the basket's X axis, so at the coupling nose it sat 32 mm above the coupling axis. The basket MESH (not the object,
# not Drogue1 - its position and axes stay as tanking was tuned) is now pitched onto the hose line: hose and coupling coaxial.
# Hose + basket share the swing pivots and the basket travels along the same line, so this holds at every 42 >= 0.1 / 43 / 44.
_al = Vector((1, 0, 0)).rotation_difference(-DIR).to_matrix()
for v in basket.data.vertices: v.co = _al @ v.co
basket.data.update()
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200   # 0.16: ED exporter maps frame f -> arg f/100-1; keys at 100..200 = arg 0..1 (A-6E: 0 stowed, 1 trailed)
def fcurves(ad):
    """the F-curves of an object's action: Blender 4.5 has Action.fcurves, Blender 5 only slotted actions"""
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    return list(anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves)
def anim(ob, arg, frames):
    ob.animation_data_create()
    for f, kw in frames:
        for k, v in kw.items(): setattr(ob, k, v); ob.keyframe_insert(data_path=k, frame=f)
    act = ob.animation_data.action; act.name = f'{arg}_drogue'
    for c in fcurves(ob.animation_data):
        for kp in c.keyframe_points: kp.interpolation = 'LINEAR'
from mathutils import Vector as V
# 0.17: hose + basket swing on a two-level pivot at the store tail, like the A-6E (Bone223: arg 43 -0.85..1 vertical,
# arg 44 -1..1 lateral). DCS's hose sim drives 43/44 to place the basket.
def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc
    if parent is not None: e.parent = parent; e.matrix_parent_inverse.identity()
    return e
p43 = empty('mq25_swing43', start.copy())
p44 = empty('mq25_swing44', (0, 0, 0), p43)
basket.parent = p44; basket.matrix_parent_inverse.identity(); basket.location = end - start
hose.parent = p44; hose.matrix_parent_inverse.identity(); hose.location = (0, 0, 0)
if CHAIN:
    # 0.36: arg 916 = payout, moves the whole hose (reel pieces + chain, not the basket) aft along the hose line, 0.5 m at 1.
    # Sits above the hose node, so the 42 scale (below 42 = 0.8) does not scale it.
    pay = empty('mq25_hose_payout', (0, 0, 0), p44); pay.empty_display_size = 0.2
    anim(pay, PAY, [(100, dict(location=V((0, 0, 0)))), (200, dict(location=DIR * 0.5))])
    for t in (BAKE or ()):   # 0.38 baked payout: slide pay[k] x 0.5 m along the hose line, stacked under 948
        bp = empty(f"mq25_hose_payout_{t['name']}", (0, 0, 0), pay); bp.empty_display_size = 0.15
        anim(bp, t['arg'], [(100 + 100 * kv, dict(location=DIR * 0.5 * pv)) for kv, pv in zip(t['keys'], t['pay'])]); pay = bp
        print('BAKE payout', t['name'], 'arg', t['arg'], len(t['keys']), 'keys, max', round(max(t['pay']) * 0.5, 4), 'm')
    hose.parent = pay; hose.matrix_parent_inverse.identity()
hose.rotation_mode = 'XYZ'; hose.rotation_euler = DIR.to_track_quat('X', 'Z').to_euler()
# basket distance along the hose line and size at arg a (its keys below: 0 -> 0.35 m into the store at 0.6 size, 0.1 -> 0.1 L)
def bdist(a):
    if a >= 0.1: return a * L, 1.0
    t = a / 0.1; return (0.35 * DIR.x) * (1 - t) + 0.1 * L * t, 0.6 + 0.4 * t       # stowed spot (0.35 m fwd) projected on the line
def hose_pose(a):
    """(translation along DIR, scale along DIR) so the tip sits TB*size ahead of the basket and nothing goes past HID."""
    if a >= 0.8: return (a - 1) * L, 1.0
    b, s_b = bdist(a); s = max(0.01, (b - TB * s_b - HID) / (LH - X0H)); return HID - X0H * s, s
keys = []
for a in (0.0, 0.04, 0.1, 0.8, 1.0):
    tx, s = hose_pose(a); keys.append((int(round(100 + 100 * a)), dict(location=DIR * tx, scale=V((s, 1, 1)))))
anim(hose, 42, keys)
# 0.24 (owner 12-16 "why does it have that weird loop?"): hose hidden below arg 42 = 0.04 (inside the store, like a real reel)
if not hasattr(bpy.types.Object, 'VISIBLE'): bpy.types.Object.VISIBLE = bpy.props.BoolProperty(default=True)      # machine without the ED add-on
for f, v in ((0, False), (103, False), (104, True), (200, True)):
    hose.VISIBLE = v; hose.keyframe_insert(data_path='VISIBLE', frame=f)
for c in fcurves(hose.animation_data):
    if c.data_path == 'VISIBLE':
        for kp in c.keyframe_points: kp.interpolation = 'CONSTANT'
# reel pieces: visible once any of the piece is out past the store's cup bottom (rounded down: shows a little early, inside)
for i, pc in enumerate(pieces):
    aft = HID + PL * (i + 1)
    a_on = 1 - (aft - DISK) / L; f_on = max(181, int(math.floor(100 + 100 * a_on)))
    pc.animation_data_create()
    for f, v in ((0, False), (f_on - 1, False), (f_on, True), (200, True)):
        pc.VISIBLE = v; pc.keyframe_insert(data_path='VISIBLE', frame=f)
    pc.animation_data.action.name = f'42_{pc.name}'
    for c in fcurves(pc.animation_data):
        for kp in c.keyframe_points: kp.interpolation = 'CONSTANT'
    print('REEL piece', i, 'x', round(aft - PL, 2), '..', round(aft, 2), 'visible from 42 =', (f_on - 100) / 100)
print('HOSE keys', [(f, round(kw['location'].length, 3), round(kw['scale'].x, 3)) for f, kw in keys])
# 0.18: more travel than the rest point (S-3B rests at 42=0.94; ours clamped at 1.00 and dropped contact after 2 s).
TRAVEL = 1.0   # 0.19: back to 1.0 — 0.18 (1.18) made it worse: DCS trails the hose to 42=1.00 regardless, putting the basket 2.5 m past the Lua point (no contact at all)
# 0.24: stowed (arg 42 = 0) the basket folds to 0.6 size (ring r 0.23 < store tail r 0.27) and sits 0.35 m forward,
# tucked into the store's tail cone instead of a big ring hanging off the back. From arg 0.1 to 1 the path is exactly
# the 0.17-0.23 one (the contact geometry DCS was tuned on is unchanged).
anim(basket, 42, [(100, dict(location=V((0.35, 0, 0)), scale=V((0.6, 0.6, 0.6)))),
                  (110, dict(location=(end - start) * TRAVEL * 0.1, scale=V((1, 1, 1)))),
                  (200, dict(location=(end - start) * TRAVEL, scale=V((1, 1, 1))))])
SW = math.radians(10)   # 0.20: ED drogues (A-6E, KC-130) swing 10 deg per unit of 43/44; 18 made the basket slide off the probe
anim(p43, 43, [(0, dict(rotation_euler=V((0, -SW, 0)))), (100, dict(rotation_euler=V((0, 0, 0)))), (200, dict(rotation_euler=V((0, SW, 0))))])   # pitch (Y)
anim(p44, 44, [(0, dict(rotation_euler=V((0, 0, -SW)))), (200, dict(rotation_euler=V((0, 0, SW))))])                                            # yaw (Z)
# 0.14: the A-6E (KA-6D) model has a connector named 'Drogue1' (alongside PNT_REFUEL_PROBE / REFUELING_PROBE):
# DCS most likely finds the basket through it. Put 'Drogue1' at the basket (= the Lua refueling point).
d1 = bpy.data.objects.new('Drogue1', None); bpy.context.scene.collection.objects.link(d1)
d1.location = end.copy(); d1.empty_display_size = 0.2
try:
    d1.EDMProps.SPECIAL_TYPE = 'CONNECTOR'
except Exception:
    d1['EDMProps'] = {'SPECIAL_TYPE': 5}
d1.parent = basket; d1.matrix_parent_inverse.identity(); d1.location = (0, 0, 0); d1.rotation_euler = (math.radians(ROLL), 0, 0)   # 0.16: roll like the A-6E connector   # 0.15: local zero (exporter ignores parent-inverse)
# 0.23 store signal lamps (owner 12-16 "lights on the pod to show when fuel is flowing"). Same convention as the
# KA-6D (HB_A-6E.edm, D-704 store): arg 72 - 'Amber_On' visible 0.6..0.95 (ready), 'Green_on' visible >= 1.0 (fuel
# flowing); the OFF glass is always there. Whether DCS drives 72 on OUR tanker is checked by plug test 0.3 (logs arg 72).
# Exporter: object action '<arg>_...' keying the VISIBLE property = an EDM visibility node (visibility_animation.py).
POD_TAIL = Vector((start.x - 0.015, start.y, start.z))   # 0.27: ON the store's aft rim, facing aft (owner: "the lights on the pod should face aft")
def lamp(name, off, r, uv):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=r)
    for v in bm.verts: v.co = v.co * Vector((0.35, 1, 1)) + POD_TAIL + off   # flat lens, its face looking aft
    for f in bm.faces:
        for lp in f.loops: lp[uvl].uv = uv
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat)
    return ob
def vis_keys(ob, arg, keys):
    ob.animation_data_create()
    for f, v in keys: ob.VISIBLE = v; ob.keyframe_insert(data_path='VISIBLE', frame=f)
    act = ob.animation_data.action; act.name = f'{arg}_{ob.name}'
    for c in fcurves(ob.animation_data):
        for kp in c.keyframe_points: kp.interpolation = 'CONSTANT'
A_OFF, G_OFF = Vector((0, 0.17, 0.17)), Vector((0, -0.17, 0.17))   # 0.27: aft rim (r 0.24, between the 0.226 cup and 0.27 lip), upper left = amber, upper right = green
lamp('mq25_lamp_amber_off', A_OFF, 0.035, (0.76, 0.175)); lamp('mq25_lamp_green_off', G_OFF, 0.035, (0.76, 0.375))
# 0.27 (watch 0.2 log, 12-16): DCS drives 72 on OUR type as on/off - 1 = hose trailed + ready, 0 = receiver plugged
# (fuel flowing, all of t=406-590) or hose stowed. KA-6D's 0.6-0.95 / 1.0 ranges made green show while WAITING.
# Now: amber = 72 on (ready). Green = 72 off AND hose pushed in by a receiver (42 in 0.6..0.97): nested visibility
# (parent empty keyed on 72, lamp keyed on 42); may flash ~4 s while the hose pays out through that range.
vis_keys(lamp('mq25_lamp_amber_on', A_OFF, 0.040, (0.76, 0.075)), 72, [(0, False), (189, False), (190, True), (200, True)])
gate = bpy.data.objects.new('mq25_lamp_green_gate', None); bpy.context.scene.collection.objects.link(gate)
vis_keys(gate, 72, [(0, False), (99, False), (100, True), (110, True), (111, False)])            # 72 in 0..0.1
gl = lamp('mq25_lamp_green_on', G_OFF, 0.040, (0.76, 0.275)); gl.parent = gate; gl.matrix_parent_inverse.identity()
vis_keys(gl, 42, [(0, False), (159, False), (160, True), (197, True), (198, False)])               # 42 in 0.6..0.97
print('LAMPS added: amber = arg 72 on (ready); green = 72 off and 42 0.6-0.97 (fuel flowing)')
if CHAIN:
    # ---------------- 0.36 hose chain (2026-12-22, for an outside driver that bends the hose by writing args).
    # Joint j (1..8) at hose-local x = (j-1) * LH/8 (x = 0 is the hose point at the store-exit pivot when 42 = 1; segment 8
    # ends at the tip). Joint j = two empties: 'a' turns on arg 900+2(j-1) (up/down, same sense as +43 = basket UP),
    # child 'b' on 901+2(j-1) (left/right, same sense as +44 = toward the right wing). 30 deg per unit, keys -1..+1.
    # Hose local frame: +X = aft along DIR, +Y = Blender -Y (right), +Z = up-ish; so 'a' = -angle about local Y, 'b' = +angle
    # about local Z. All values 0 = today's straight hose (same tube, same rings' UVs; extra cuts at the joints only).
    JA = math.radians(30)
    XJ = [j * LH / NJ for j in range(NJ)]
    JB = []; par = hose; NBAKE = [0]
    for j in range(NJ):
        ja = empty(f'mq25_hose_j{j + 1}a', (XJ[j] - (XJ[j - 1] if j else 0.0), 0, 0), par); ja.rotation_mode = 'XYZ'
        anim(ja, 900 + 2 * j, [(0, dict(rotation_euler=V((0, JA, 0)))), (100, dict(rotation_euler=V((0, 0, 0)))), (200, dict(rotation_euler=V((0, -JA, 0))))])
        jpar = ja
        for t in (BAKE or ()):   # 0.38 baked up/down, same axis and sense as 'a' (900-arg units)
            col = t['joints'][j]
            if not any(abs(v) > 0 for v in col): continue
            jx = empty(f"mq25_hose_j{j + 1}{t['name']}", (0, 0, 0), jpar); jx.rotation_mode = 'XYZ'; jx.empty_display_size = 0.05
            anim(jx, t['arg'], [(100 + 100 * kv, dict(rotation_euler=V((0, -JA * v, 0)))) for kv, v in zip(t['keys'], col)]); jpar = jx
            NBAKE[0] += 1
        jb = empty(f'mq25_hose_j{j + 1}b', (0, 0, 0), jpar); jb.rotation_mode = 'XYZ'
        anim(jb, 901 + 2 * j, [(0, dict(rotation_euler=V((0, 0, -JA)))), (100, dict(rotation_euler=V((0, 0, 0)))), (200, dict(rotation_euler=V((0, 0, JA))))])
        ja.empty_display_size = jb.empty_display_size = 0.08; JB.append(jb); par = jb
    def seg_of(x): return -1 if x < -1e-9 else max(k for k in range(NJ) if XJ[k] <= x + 1e-9)
    def node_of(j): return hose if j < 0 else JB[j]
    def off_of(j): return 0.0 if j < 0 else XJ[j]
    def split(x0, x1):
        pts = [x0] + [x for x in XJ if x0 + 1e-6 < x < x1 - 1e-6] + [x1]
        return [(a, b, seg_of(a)) for a, b in zip(pts, pts[1:])]
    gates = {}
    def gate(j):     # 916 > 0 gate (visible from 916 = 0.01) under segment node j, for the payout fill pieces
        if j not in gates:
            g = empty(f'mq25_hose_paygate{j + 1}', (0, 0, 0), node_of(j)); g.empty_display_size = 0.05
            vis_keys(g, PAY, [(0, False), (100, False), (101, True), (200, True)]); gates[j] = g
        return gates[j]
    def place(name, x0, x1, nseg, parent, off, keys):
        ob = tube(name, x0, x1, nseg, off); ob.parent = parent; ob.matrix_parent_inverse.identity()
        if keys: vis_keys(ob, 42, keys)
        return ob
    # main piece (always drawn with the hose), cut at the joints, ring spacing <= the old 0.49 m
    for a, b, j in split(X0H, LH):
        place(f'mq25_hose_main_s{j + 1}', a, b, max(1, math.ceil((b - a) / ((LH - X0H) / 24) - 1e-6)), node_of(j), off_of(j), None)
    # reel pieces: exactly today's 6 pieces and visibility, cut at the joints
    f_on_of = []
    for i in range(NP):
        aft = HID + PL * (i + 1); a_on = 1 - (aft - DISK) / L; f_on = max(181, int(math.floor(100 + 100 * a_on))); f_on_of.append(f_on)
        keys = [(0, False), (f_on - 1, False), (f_on, True), (200, True)]
        for a, b, j in split(HID + PL * i, aft):
            place(f'mq25_hose_reel{i}_s{j + 1}', a, b, 2, node_of(j), off_of(j), keys)
        print('REEL piece', i, 'x', round(aft - PL, 2), '..', round(aft, 2), 'visible from 42 =', (f_on - 100) / 100)
    # payout fill (only while 916 > 0): today a reel piece vanishes once its aft end is 0.26 m inside the lip, so the
    # front of the drawn hose can sit as little as 0.26 m inside; paying out 0.5 m would then open a gap at the lip. Half
    # pieces (0.24 m) stay drawn until their aft end is 0.5 m inside, but only while 916 > 0 and only where today's piece is
    # hidden: at 916 = 0 the drawn set is exactly today's; deepest drawn hose 0.74 m inside (today 0.735 m).
    TFILL = -0.5
    for k in range(2 * NP):
        i = k // 2; aft = HID + PL / 2 * (k + 1)
        f_b = max(181, int(math.floor(100 + 100 * (1 - (aft - TFILL) / L)))); f_old = f_on_of[i]
        if f_b >= f_old: continue
        keys = [(0, False), (f_b - 1, False), (f_b, True), (f_old - 1, True), (f_old, False), (200, False)]
        for a, b, j in split(aft - PL / 2, aft):
            place(f'mq25_hose_fill{k}_s{j + 1}', a, b, 1, gate(j), off_of(j), keys)
        print('FILL half', k, 'x', round(aft - PL / 2, 3), '..', round(aft, 3), 'drawn (916 > 0) for 42 in', (f_b - 100) / 100, '..', (f_old - 1 - 100) / 100)
    # joint balls: sphere r 0.99 HR at every joint (12 around, aligned with the tube's 12 vertices, so at rest it sits
    # inside the tube and is never seen); when a joint bends it closes the wedge between the two tube ends.
    RS = 0.99 * HR
    for j in range(NJ):
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); NT = 8
        top = bm.verts.new((RS, 0, 0)); bot = bm.verts.new((-RS, 0, 0))
        R = [[bm.verts.new((RS * math.cos(math.pi * t / NT), RS * math.sin(math.pi * t / NT) * math.cos(k * math.tau / SEG),
                            RS * math.sin(math.pi * t / NT) * math.sin(k * math.tau / SEG))) for k in range(SEG)] for t in range(1, NT)]
        fs = []
        for k in range(SEG):
            k1 = (k + 1) % SEG; fs.append(bm.faces.new((top, R[0][k], R[0][k1]))); fs.append(bm.faces.new((bot, R[-1][k1], R[-1][k])))
            for t in range(NT - 2): fs.append(bm.faces.new((R[t][k], R[t + 1][k], R[t + 1][k1], R[t][k1])))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            for lp in f.loops: lp[uvl].uv = (0.02 + 0.21 * (math.atan2(lp.vert.co.z, lp.vert.co.y) % math.tau) / math.tau, VT(XJ[j]))
        ob = new_obj(f'mq25_hose_ball{j + 1}', bm); ob.parent = JB[j]; ob.matrix_parent_inverse.identity()
        if XJ[j] < X0H:
            i = int((XJ[j] - HID) // PL); vis_keys(ob, 42, [(0, False), (f_on_of[i] - 1, False), (f_on_of[i], True), (200, True)])
    print('CHAIN baked joint nodes', NBAKE[0], 'segments', NJ, 'payout arg', PAY, 'joints x', [round(x, 4) for x in XJ], 'LH', round(LH, 4), 'L', round(L, 4), 'pivot', tuple(round(v, 4) for v in start),
          'DIR', tuple(round(v, 5) for v in DIR))
sc.frame_set(200)
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/mq25.blend', relative_remap=True)
print('DROGUE added: hose', tuple(round(v, 2) for v in start), '->', tuple(round(v, 2) for v in end))
