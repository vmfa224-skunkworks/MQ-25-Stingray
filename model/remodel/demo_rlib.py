# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Throwaway proof of rlib: 6 m wing panel (flap + aileron + spoiler), 3 m chined body with a gear well and two doors, wheel,
brace. Run: blender -b -P demo_rlib.py -- --out DIR      (writes DIR/demo.blend; then render_r.py --views demo --clay)"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rlib as R
from mathutils import Vector
out = sys.argv[sys.argv.index('--out')+1]; os.makedirs(out, exist_ok=True)
R.clear_scene(); G = R.material('demo_gray'); D = R.material('demo_dark', (.05, .05, .05)); K = R.material('demo_tire', (.03, .03, .03))

# ---- wing: control stations (y, leading edge x, z, chord, thickness scale, twist) -> table -> rings
T = R.table([(1.2, .60, 0, 2.2, 1.05, 1), (3.0, .25, .05, 1.8, 1, .5), (7.2, -.60, .18, 1.1, .85, -1.5)], 'pchip')
foil = R.supercritical(.13, .015, n=20, te=.004, brk=(.70,))
def ring(y): x, z, c, t, tw = T(y); return R.place_airfoil(foil, (x, y, z), c, tw, t)
def at(y, f): x, z, c, *_ = T(y); return Vector((x-f*c, y, z))                     # point on the chord line
ys = R.spread(1.2, 7.2, 20)
w = R.new(); R.loft(w, [ring(y) for y in ys], sharp=(0, -1), seam=(0,), cap0='flat', cap1='tip', cap_seg=5)
skin = w.copy()                                                                    # keep the uncut skin for the normals
flap, hf = R.cut_control(w, 1.6, 4.0, at(1.6, .70), at(4.0, .70))
ail, ha = R.cut_control(w, 4.15, 6.9, at(4.15, .72), at(6.9, .72))
sp, hs = R.cut_spoiler(w, [at(2.0, .52), at(3.7, .52), at(3.7, .65), at(2.0, .65)], hinge_edge=0)
for nm, b, h in (('panel', w, None), ('flap', flap, hf), ('aileron', ail, ha), ('spoiler', sp, hs)):
    o = R.make_object('mq25_wing_'+nm, b, G, pivot=h.matrix() if h else None, sharp_deg=40); R.normals_from(o, skin)
    if h: print(nm, h)
for nm, a in (('flap', -25), ('aileron', 10), ('spoiler', 35)):                    # rotation about local Y = hinge, + = TE up
    o = bpy.data.objects['mq25_wing_'+nm]; o.matrix_basis = o.matrix_basis @ R.Matrix.Rotation(math.radians(a), 4, 'Y')

# ---- body: parameters per station (x, half width, top h, bottom h, side exponent) -> 40 rings, 64 points
B = R.table([(1.5, .55, .30, .28, 1.05), (.6, .82, .50, .42, 1.1), (-.5, .95, .60, .50, 1.15), (-1.5, .90, .52, .44, 1.2)])
def sec(x): hw, t, b, n = B(x); return [Vector((x, y-3.0, z)) for y, z in R.hull_section(hw, (t, 2.2, n), (b, 4, n), 64)]
b = R.new(); R.loft(b, [sec(x) for x in R.spread(1.5, -1.5, 36)], sharp=(16, 48), seam=(0, 16, 48), cap0='round', cap_depth=.5, cap_seg=8)
bskin = b.copy(); dn = (0, 0, -1); wl = [(.5, -3.3, 0), (.5, -2.7, 0), (-.6, -2.7, 0), (-.6, -3.3, 0)]
for f in R.cut_well(b, wl, dn, .35): f.material_index = 1
o = R.make_object('mq25_fuselage_body', b, [G, D], sharp_deg=40); R.normals_from(o, bskin)
for s, y0, y1 in (('L', -3.0, -2.7), ('R', -3.0, -3.3)):
    d, h = R.cut_door(bskin, [(.5, y1, 0), (-.6, y1, 0), (-.6, y0, 0), (.5, y0, 0)], dn, .025, .004, hinge_edge=0, bevel=.01)
    o = R.make_object('mq25_gear_door'+s, d, G, pivot=h.matrix(), sharp_deg=40); R.normals_from(o, bskin); print('door', s, h)
    o.matrix_basis = o.matrix_basis @ R.Matrix.Rotation(math.radians(-80 if s == 'L' else 80), 4, 'Y')

# ---- wheel, strut, brace with a bend
t = R.new(); R.tire(t, (0, -3, -1.3), .38, .24, .20); R.make_object('mq25_gear_tire', t, K)
h = R.new(); R.hub(h, (0, -3, -1.3), .20, .24); R.make_object('mq25_gear_hub', h, G)
s = R.new(); R.revolve(s, [(0, .06), (.55, .06), (.56, .04), (1.0, .04)], 20, (0, -2.8, -.2), (0, 0, -1))
R.tube(s, [(0, -2.8, -1.2), (0, -2.8, -1.3), (0, -3.1, -1.3)], .035, 12, bend=.04)
R.tube(s, [(.45, -2.95, -.2), (.2, -2.85, -.7), (.03, -2.8, -.9)], .02, 10, bend=.1); R.make_object('mq25_gear_strut', s, G)
p = R.new(); R.sweep(p, [(0, 4, -.05), (-.1, 4, -.5)], R.rounded_poly([(-.07, -.5), (.07, -.5), (.07, .4), (0, .6), (-.07, .4)], .04, 4), up=(1, 0, 0), scale=[1, .8])
R.make_object('mq25_store_pylon', p, G, sharp_deg=40)
R.check_scene()
bpy.ops.wm.save_as_mainfile(filepath=out+'/demo.blend')
