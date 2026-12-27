# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, family `gear`: legs, wheels, folding braces, launch bar, wells, doors, animation (args 0 / 3 / 5), gear cells.
blender -b -P part_gear.py -- --out DIR [--with fuselage,wing_tail,store] [--check] [--force]   -> DIR/gear.blend + check_scene
API: cut_wells(body_bm) = the ctx['body_cutters'] callable; build(mat, ctx) (ctx['body_skin'] = bmesh, else part_fuselage.skin()).
Modeled gear DOWN, doors CLOSED. Every moving part hangs on an empty that turns about its own local Y (one Euler channel, so
Blender, the exporter and DCS interpolate alike). Skew hinge lines get a static parent empty `*_frame` that carries the
direction; parent-inverse matrices stay identity and all mesh vertices are in the pivot's space (make_object(parent=, pivot=)).
R4 carrier arguments: struts 1 / 4 / 6, steering 2, wheels 101-103, launch bar 85 (carrier_specs). Their actions are OFF after build(): the
legs then stand in the parked pose at every frame, so the paint stages may use frame 200. carrier_actions(True) before the export puts them on."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import rlib as R
import layout as L

V = Vector; DN = V((0, 0, -1)); GN, GM = L.GEAR_NOSE, L.GEAR_MAIN
# ------------------------------------------------------------------ numbers
NH = V((GN['X'], 0, -.06)); NA = V((GN['X'], 0, GN['axle_Z'])); N_UP = 90.0            # nose hinge, axle, fold angle about +Y
MH = V((-.86, 1.15, .028)); MF = V((GM['X'], 1.255, GM['axle_Z'])); MW = V((GM['X'], GM['y'], GM['axle_Z']))   # hinge, foot, wheel
M_AXIS = V((-.7158, .6496, -.2563)).normalized(); M_UP = 100.0                         # aft + inboard fold, wheel ends flat
NWELL = dict(x0=4.915, xm=4.815, x1=3.19, y=.365); MWELL = dict(x0=-.72, x1=-2.39, y0=.30, ym=.86, y1=1.42)
N_CEIL = [(0, .40)]; M_CEIL = [(.30, -.128), (.36, -.104), (.42, -.064), (.53, .06), (.58, .46), (1.42, .46)]     # ceiling z over |y| (stays under the inlet duct)
DOOR_T, GAP, LAP, HINGE_DROP = .018, .004, .002, .004
_lb = L.LAUNCH_BAR; BAR = dict(base=V(_lb['pin']), len=_lb['length'], up=_lb['up'], fold=-65.0)      # photos: tip forward and UP; fold = onto the leg in the bay
_bt = lambda h: _lb['up']+math.degrees(math.asin((_lb['pin'][2]-L.GROUND_Z-h)/_lb['length'])); BAR['connected'] = _bt(_lb['connected_height']); BAR['turn'] = _bt(_lb['heights'][1.0])
_bf = R.table([(0, 0), (.35, .66*_bt(_lb['heights'][.70]))]+[(a, _bt(h)) for a, h in sorted(_lb['heights'].items())], 'pchip')        # swings down fast, then settles: 0.70 .. 1.0 moves the head by 48 mm only
BAR['curve'] = [(-1.0, 0.0), (0.0, 0.0)]+[(k/20, float(_bf(k/20)[0])) for k in range(1, 21)]                                       # (argument 85, deg)
SHRINK_BY = 40                                        # retraction pulls the strut in by `normal` over argument 1 .. 0.40 (the bay is cut for the parked length)
STEER_DEG = math.degrees(math.atan(L.TAND_GEAR_MAX))
DOORS = {  # name: (arg, outline corners (x, y) hinge edge first, opening deg)
    'NL': (0, [(NWELL['xm']+LAP, NWELL['y']), (NWELL['x1'], NWELL['y']), (NWELL['x1'], -LAP), (NWELL['xm']+LAP, -LAP)], 96),
    'NF': (0, [(NWELL['x0'], -NWELL['y']), (NWELL['x0'], NWELL['y']), (NWELL['xm']-LAP, NWELL['y']), (NWELL['xm']-LAP, -NWELL['y'])], 100),
    'LO': (5, [(MWELL['x0'], MWELL['y1']), (MWELL['x1'], MWELL['y1']), (MWELL['x1'], MWELL['ym']-LAP), (MWELL['x0'], MWELL['ym']-LAP)], 98),
    'LI': (5, [(MWELL['x0'], MWELL['y0']), (MWELL['x1'], MWELL['y0']), (MWELL['x1'], MWELL['ym']+LAP), (MWELL['x0'], MWELL['ym']+LAP)], 82)}
OPEN_BY = 12                                          # doors fully open 0.12 after the leg starts (arg units / 100)


def rot(axis, deg): return Matrix.Rotation(math.radians(deg), 4, axis)
def mir(v): return V((v.x, -v.y, v.z))
def mir_axis(a): return V((-a.x, a.y, -a.z))          # same angle, mirrored motion


# ------------------------------------------------------------------ wells
def _facets(bm, outline):
    """Split the skin quads under an outline along the diagonal Blender shades them with, BEFORE cutting: body edge and door are then
    pieces of the same flat triangles, and the skin's normals carry over exactly (no step across the gap)."""
    pl = R._prism(outline, DN); f = [f for f in bm.faces if len(f.verts) > 3 and f.normal.z < -.05 and f.calc_center_median().z < .25 and R._clip_area(f, pl) > 1e-9]
    if f: bmesh.ops.triangulate(bm, faces=f, quad_method='FIXED', ngon_method='BEAUTY'); bm.normal_update()


def _pocket(bm, outline, ceil):
    """rlib.cut_well with a ceiling z(|y|) given as a polyline, and blind to faces above Z 0.25 (the duct roof also faces down)."""
    _facets(bm, outline); got = R._imprint(bm, R._prism(outline, DN), lambda f: f.normal.z < -.05 and f.calc_center_median().z < .25)
    sg = 1 if sum(p[1] for p in outline) >= 0 else -1
    for y, _ in ceil[1:-1]:
        g = list({e for f in got for e in f.edges})+list({v for f in got for v in f.verts})+got
        r = bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=(0, sg*y, 0), plane_no=(0, 1, 0))
        got = [f for f in r['geom'] if isinstance(f, bmesh.types.BMFace) and f.is_valid]
        got = list({f for f in got})
    lp = R._loops(R._rim(got))
    if len(lp) != 1: raise R.RlibError('gear well: outline leaves the skin')
    rim = lp[0]; zf = R.table([(y, z) for y, z in ceil], 'linear') if len(ceil) > 1 else None
    def z(y):
        if zf is None: return ceil[0][1]
        q = zf(abs(y)); return q[0] if hasattr(q, '__len__') else q
    nv = {v: bm.verts.new((v.co.x, v.co.y, z(v.co.y))) for v in rim}; F = []
    bmesh.ops.delete(bm, geom=got, context='FACES')
    ys = [y for y, _ in ceil] if len(ceil) > 1 else [-9, 9]
    if len(ceil) > 1: ys[0] -= 1; ys[-1] += 1
    for a, b in zip(ys, ys[1:]):                       # one flat face per ceiling strip, in rim order
        k = (lambda v: a-1e-5 <= abs(v.co.y) <= b+1e-5) if len(ceil) > 1 else (lambda v: True)
        R._face(bm, [nv[v] for v in rim if k(v)], F)
    for i in range(len(rim)):
        a, b = rim[i], rim[(i+1) % len(rim)]; R._face(bm, (a, b, nv[b], nv[a]), F)
        R._flag(bm, a, b, True, True); R._flag(bm, nv[a], nv[b], True, True)
    P = [V(p) for p in outline]
    for v in rim:
        if any(((v.co-p).xy).length < 1e-3 for p in P): R._flag(bm, v, nv[v], True, True)
    R.fix_outward(bm)


def well_outlines():
    n, m = NWELL, MWELL; r = lambda x0, x1, a, b: [V((x0, a, 0)), V((x0, b, 0)), V((x1, b, 0)), V((x1, a, 0))]
    return [(r(n['x0'], n['x1'], -n['y'], n['y']), N_CEIL), (r(m['x0'], m['x1'], m['y0'], m['y1']), M_CEIL),
            (r(m['x0'], m['x1'], -m['y0'], -m['y1']), M_CEIL)]


def cut_wells(bm):
    for o, c in well_outlines(): _pocket(bm, o, c)


# ------------------------------------------------------------------ small shapes (all closed)
def bar(b, p, q, w, t, up, w1=None, t1=None):
    """tapered flat link p -> q: w across, t along `up`"""
    R.sweep(b, [p, q], R.rounded_poly([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], .16, 1), up=up, scale=[(w, t), (w1 or w, t1 or t)])


def pin(b, c, ax, h, r, seg=6):
    ax = V(ax).normalized(); R.revolve(b, [(-h, 0), (-h, r), (h, r), (h, 0)], seg, c, ax)


def turned(b, o, d, prof, seg=20): R.revolve(b, [(prof[0][0], 0)]+prof+[(prof[-1][0], 0)], seg, o, d)


def tire(b, c, dia, w, rim, seg):
    """lighter than rlib.tire (18 points against 26): sidewall, crowned tread with two V grooves; the crown is exactly on the diameter"""
    r = dia/2; h = w/2; H = r-rim; tw = h*.74; crown = lambda s: r-.055*H*(s/tw)**2
    side = [(-h*.72, rim), (-h*.95, rim+.24*H), (-h, rim+.50*H), (-h*.95, rim+.74*H), (-h*.86, rim+.89*H), (-tw, crown(tw))]
    g = [p for q in (-.42*tw, .42*tw) for p in ((q-.007, crown(q-.007)), (q, crown(q)-.009), (q+.007, crown(q+.007)))]
    R.revolve(b, side+g[:3]+[(0, r)]+g[3:]+[(-s, q) for s, q in side[::-1]], seg, c, (0, 1, 0), closed=True, sharp_deg=40, seam_deg=200)


def nose_hub(b, c, out):
    """dished disc with an axle nut; out = +-1 outboard side"""
    p = [(-.055, 0), (-.055, .06), (-.02, .075), (-.02, .125), (-.066, .150), (-.066, .163), (.066, .163), (.062, .148), (.020, .118), (.012, .070), (.030, .052), (.062, .040), (.062, 0)]
    R.revolve(b, p, 22, c, (0, out, 0)); pin(b, c+V((0, out*.066, 0)), (0, 1, 0), .012, .020, 6)


def main_hub(b, c, out):
    p = [(-.05, 0), (-.05, .180), (-.120, .186), (-.120, .207), (.120, .207), (.116, .186), (.085, .176), (.072, .160), (.082, .150), (.078, .078), (.098, .058), (.098, 0)]
    R.revolve(b, p, 24, c, (0, out, 0))
    for k in range(6):                                 # six lightening holes: ring bosses
        a = math.tau*(k+.5)/6; o = c+V((.118*math.cos(a), out*.078, .118*math.sin(a)))
        R.revolve(b, [(0, .031), (.012, .029), (.012, .021), (-.004, .021)][::-1], 8, o, (0, out, 0), closed=True)
    pin(b, c+V((0, out*.10, 0)), (0, 1, 0), .012, .026, 6)


def lamp(b, c, r, fwd=V((1, 0, 0))):
    turned(b, c, fwd, [(-.055, r*.45), (-.03, r*.8), (.0, r), (.022, r*1.04), (.022, r*.90), (.012, r*.86), (.016, r*.4)], 12)


def yoke(b, p, d, up, w, h, l):
    """lug block at p along d"""
    d = V(d).normalized(); bar(b, p-d*l/2, p+d*l/2, w, h, up)


# ------------------------------------------------------------------ nose leg (world, gear down)
class Scissor:
    """Torque links U - K - l0 of equal length l; U fixed, l0 slides along `up`. ang(s) = turn (deg) of the upper / lower link about n against the parked pose"""
    def __init__(s, U, l0, up, side, l):
        s.U, s.L0, s.up, s.l = V(U), V(l0), V(up).normalized(), l; side = V(side); s.n = s.up.cross(side).normalized(); s.side = side
        s.K0 = s.K(0)

    def K(s, t):
        q = s.L0+s.up*t; v = q-s.U; d = v.length
        if d >= 2*s.l: raise R.RlibError(f'torque links too short: {d:.3f} m apart, links 2 x {s.l}')
        h = v.cross(s.n).normalized(); h = h if h.dot(s.side) > 0 else -h; return s.U+v/2+h*math.sqrt(s.l**2-d*d/4)

    def ang(s, t):
        g = lambda u, v: math.degrees(math.atan2(s.n.dot(u.cross(v)), u.dot(v))); k = s.K(t); return g(s.K0-s.U, k-s.U), g(s.K0-s.L0, k-s.L0-s.up*t)

    def meshes(s, w, t, hose):
        """(upper, lower) link, tapered to the knee; hose = side offset of the line clipped to them"""
        o = []
        for p, q, e in ((s.U, s.K0, 1.0), (s.L0, s.K0, .94)):
            b = R.new(); d = (q-p).normalized(); f = d.cross(s.n); f = f if f.dot(s.side) > 0 else -f; bar(b, p, q, w*e, t, f, w*.46, t*.8)
            pin(b, p, s.n, w*e*.60, t*.72)
            if e == 1: pin(b, q, s.n, w*.37, t*.62)
            R.tube(b, [p+d*.03+f*(t*.5+.006)+s.n*hose, q-d*.02+f*(t*.4+.006)+s.n*hose*.35], .0075, 4); o.append(b)
        return o


def nose_leg():
    """dict of bmeshes, one per moving group: leg (fixed), steer (turns), strut + chrome (turn and slide), tire + hub (roll)"""
    b, st, sl, c, t, hb = (R.new() for _ in range(6)); H, A = NH, NA; x = H.x; P = lambda dx, y, z: V((x+dx, y, z)); Y = (0, 1, 0)
    turned(b, H, DN, [(-.075, .062), (.05, .074), (.30, .074), (.31, .084), (.37, .084), (.38, .074), (.52, .074), (.53, .092), (.60, .092), (.605, .080), (.636, .080)], 20)
    turned(st, H, DN, [(.628, .076), (.641, .100), (.74, .100), (.77, .062)], 20)        # steering collar
    turned(c, P(0, 0, -.55), DN, [(0, .046), (.55, .046)], 20)                          # chrome piston, long enough for the extended strut
    R.revolve(b, [(-.335, 0), (-.335, .034), (-.10, .034), (-.10, .055), (.10, .055), (.10, .034), (.335, .034), (.335, 0)], 16, H, Y)   # trunnion
    turned(sl, A+V((0, 0, .155)), DN, [(0, .052), (.012, .060), (.14, .063), (.215, .040)], 16)                 # axle fork block
    turned(sl, A-V((0, .262, 0)), Y, [(0, .034), (.13, .034), (.145, .048), (.379, .048), (.394, .034), (.524, .034)], 12)
    tw = GN['twin_spacing']/2
    for s in (1, -1):
        w = A+V((0, s*tw, 0)); tire(t, w, GN['tire_dia'], GN['tire_width'], .160, 32); nose_hub(hb, w, s)
        for k in range(5): a = math.tau*k/5; pin(hb, w+V((.095*math.cos(a), s*.020, .095*math.sin(a))), Y, .014, .013, 6)      # wheel bolts: the turning shows
        pin(hb, w+V((.135*math.cos(.6), s*.045, .135*math.sin(.6))), Y, .026, .008, 5)   # valve
    # steering unit: cylinders left and right above the collar, block in front
    for s in (1, -1):
        turned(b, P(-.075, s*.105, -.585), (1, 0, 0), [(0, .034), (.13, .034), (.135, .018), (.185, .018)], 10)
        yoke(b, P(.0, s*.09, -.635), (1, 0, 0), (0, 0, 1), .05, .05, .11)
        bar(b, P(.02, s*.052, -.15), P(.0, s*.075, -.50), .030, .034, (0, 1, 0), .022, .026)
    R.box(b, P(.085, 0, -.50), (.075, .13, .13), .018, 2); R.box(b, P(-.085, 0, -.32), (.07, .11, .12), .018, 2)
    # launch bar bracket on the sliding part: two plates from the fork block up to the hinge pin, ahead of the collar at every stroke; holdback arm aft
    q = BAR['base']
    for s in (1, -1):
        bar(sl, P(.030, s*.040, -1.045), P(.143, s*.048, -.925), .070, .020, Y, .052, .020); bar(sl, P(.140, s*.048, -.940), q+V((0, s*.048, .008)), .050, .020, Y, .044, .020)
    bar(sl, P(.115, -.045, -.955), P(.115, .045, -.955), .03, .03, (0, 0, 1)); pin(sl, q, Y, .070, .018, 8)
    h = V(L.HOLDBACK); bar(sl, V((x-.03, 0, h.z)), h, .060, .058, (0, 0, 1), .034, .044); pin(sl, h, Y, .036, .024, 8)
    # taxi light on the left of the leg, small valve block right, lines
    lamp(b, P(.045, .150, -.44), .055); bar(b, P(.0, .06, -.44), P(.0, .135, -.44), .035, .025, (0, 0, 1))
    R.box(b, P(.02, -.115, -.42), (.09, .055, .09), .012, 1)
    R.tube(b, [P(.05, -.125, -.38), P(.075, -.135, -.50), P(.085, -.100, -.615), P(.070, -.050, -.640)], .0085, 4, bend=.03, bend_seg=1)
    R.tube(b, [P(-.07, .05, -.05), P(-.095, .055, -.45), P(-.110, .045, -.60), P(-.070, .040, -.645)], .0085, 4, bend=.03, bend_seg=1)
    return dict(leg=b, steer=st, strut=sl, chrome=c, tire=t, hub=hb)


N_LINK = Scissor((NH.x-.085, 0, -.735), (NH.x-.055, 0, -1.075), (0, 0, 1), (-1, 0, 0), .285)      # aft, as in the photos


def launch_bar():
    """(bar, dark band): yoke straddling the strut's bracket, I-section shank (62 mm deep, 46 wide at the root), flared neck, T-head 0.20 m wide with rounded lugs"""
    b, k = R.new(), R.new(); q = BAR['base']; a = math.radians(BAR['up']); d = V((math.cos(a), 0, math.sin(a))); n = V((-d.z, 0, d.x)); l = BAR['len']; Y = V((0, 1, 0))
    for s in (1, -1):                                  # yoke: two cheeks outside the bracket plates, round eyes on the pin
        e = Y*(s*.071); pin(b, q+e, Y, .010, .031, 14); bar(b, q+e, q+d*.085+e, .058, .018, Y, .060, .018); bar(b, q+d*.070+e, q+d*.150+Y*(s*.018), .060, .020, Y, .058, .024)
    bar(b, q+d*.105, q+d*.165, .070, .056, n, .050, .060)                               # crotch of the yoke
    I = [(-.5, -.5), (.5, -.5), (.5, -.26), (.27, -.17), (.27, .17), (.5, .26), (.5, .5), (-.5, .5), (-.5, .26), (-.27, .17), (-.27, -.17), (-.5, -.26)]
    R.sweep(b, [q+d*.13, q+d*l*.93], I, up=n, scale=[(.046, .062), (.040, .052)])
    bar(b, q+d*l*.84, q+d*l*.92, .042, .054, n, .072, .052); bar(b, q+d*l*.915, q+d*(l+.004), .072, .052, n, .130, .044)      # neck, flaring into the head
    R.revolve(b, [(-.100, 0), (-.100, .016), (-.095, .025), (-.084, .030), (-.066, .030), (-.052, .024), (.052, .024), (.066, .030), (.084, .030), (.095, .025), (.100, .016), (.100, 0)], 14, q+d*l, Y)
    bar(k, q+d*l*.68, q+d*l*.80, .0465, .0590, n, .0450, .0570); return b, k


# ------------------------------------------------------------------ left main leg (world, gear down)
_md = (MF-MH).normalized(); _mf = (V((1, 0, 0))-_md*_md.x).normalized(); M_LEN = (MF-MH).length
M_LINK = Scissor(MH+_md*.575+_mf*.10, MH+_md*(M_LEN-.085)+_mf*.062, -_md, _mf, .345)               # front, as in the photos


def main_leg():
    """dict of bmeshes, one per moving group: leg (fixed), strut + chrome (slide), tire + hub (roll)"""
    b, sl, c, t, hb = (R.new() for _ in range(5)); d, fw, ln = _md, _mf, M_LEN; lat = d.cross(fw)
    if lat.y < 0: lat = -lat
    P = lambda s, f=0, o=0: MH+d*s+fw*f+lat*o; Y = V((0, 1, 0))
    turned(b, MH, d, [(-.075, .064), (.06, .080), (.28, .080), (.29, .090), (.35, .090), (.36, .080), (.52, .080), (.53, .096),
                      (.60, .096), (.612, .084), (.645, .084), (.650, .060)], 20)
    turned(c, P(.35), d, [(0, .053), (ln-.35-.05, .053)], 20)
    a = M_AXIS; R.revolve(b, [(-.115, 0), (-.115, .040), (-.09, .050), (.09, .050), (.115, .040), (.115, 0)], 16, MH, a)   # hinge barrel
    turned(sl, P(ln-.17), d, [(0, .058), (.012, .068), (.12, .070), (.235, .050)], 16)                         # axle fitting
    # axle, brake stack in the wheel's inboard side (both stand still), wheel
    turned(sl, V((MF.x, 1.215, MF.z)), Y, [(0, .048), (.265, .048)], 14)
    turned(sl, V((MF.x, 1.318, MF.z)), Y, [(0, .100), (.008, .135), (.022, .135), (.024, .158), (.12, .158)], 16)
    for k in range(6):
        g = math.tau*k/6; pin(sl, V((MF.x+.105*math.cos(g), 1.316, MF.z+.105*math.sin(g))), Y, .018, .022, 6)
    tire(t, MW, GM['tire_dia'], GM['tire_width'], .200, 36); main_hub(hb, MW, 1); pin(hb, MW+V((.163*math.cos(.2), .085, .163*math.sin(.2))), Y, .028, .008, 5)
    # upper leg: web to the hinge, landing light, brake line down to the collar; short line from the fitting to the brake
    bar(b, P(.03, -.02, -.085), P(.33, -.02, -.055), .10, .030, lat, .06, .025); bar(b, P(.02, .055, .0), P(.30, .075, .0), .07, .04, fw, .045, .025)
    lamp(b, P(.38, .135, -.055), .048); bar(b, P(.38, .06, -.02), P(.38, .10, -.055), .03, .025, d)
    R.tube(b, [P(.02, .075, .055), P(.30, .098, .062), P(.50, .110, .070), P(.56, .085, .060)], .0085, 4, bend=.04, bend_seg=1)
    R.tube(b, [P(.05, -.06, .06), P(.45, -.085, .058), P(.55, -.098, .045), P(.59, -.080, .040)], .0075, 4, bend=.04, bend_seg=1)
    R.tube(sl, [P(ln-.06, .055, .02), P(ln-.04, .10, .045), V((MF.x+.09, 1.30, MF.z+.10)), V((MF.x+.09, 1.33, MF.z+.05))], .0085, 4, bend=.03, bend_seg=1)
    return dict(leg=b, strut=sl, chrome=c, tire=t, hub=hb)


# ------------------------------------------------------------------ folding brace (two links, exact planar linkage)
class Brace:
    """B0 = lug on the leg (gear down), A = body anchor; both pins parallel to the leg's hinge axis. Straight when down, folds flat."""
    def __init__(s, H, axis, up, B0, A, side, flat=.955):
        a = V(axis).normalized(); A = V(A); A += a*((V(B0)-A).dot(a)); s.H, s.a, s.up, s.B0, s.A = V(H), a, up, V(B0), A
        D = (s.B(1)-A).length; d = (s.B(0)-A).length; s.l1, s.l2 = (D*1.0004-d*flat)/2, (D*1.0004+d*flat)/2; s.side = side
        s.K0 = s.K(1); s.keys = []; pa = pb = 0
        for i in range(20, -1, -1):
            t = i/20; al = s._ang(s.K0-A, s.K(t)-A, pa); be = s._ang(s.K0-s.B0, s.K(t)-s.B(t), pb); pa, pb = al, be
            s.keys.append((t, al, be-s.th(t)))
        s.keys.reverse()

    def th(s, t): return s.up*(1-t)
    def B(s, t): return s.H+rot(s.a, s.th(t)) @ (s.B0-s.H)

    def K(s, t):
        B = s.B(t); v = B-s.A; d = v.length; e = v/d; x = (s.l1**2-s.l2**2+d*d)/(2*d); h = math.sqrt(max(s.l1**2-x*x, 0)); return s.A+e*x+s.a.cross(e)*(s.side*h)

    def _ang(s, u, v, near):
        g = math.degrees(math.atan2(s.a.dot(u.cross(v)), u.dot(v))); return g+360*round((near-g)/360)


def brace_links(br, w, t):
    """(upper, lower) link bmeshes, gear down"""
    A, K, B, a = br.A, br.K0, br.B0, br.a; o = []; n = (K-A).cross(a).normalized()
    u = R.new(); m = A.lerp(K, .5); bar(u, A, m, w, t, n, w*.8, t*1.15); bar(u, m-(m-A)*.02, K, w*.8, t*1.15, n, w*.95, t); pin(u, A, a, w*.62, t*.62); pin(u, K, a, w*.66, t*.60)
    l = R.new(); g = a*(w*.36)
    for s in (1, -1): bar(l, K+g*s, B+g*s*.8, w*.22, t*1.05, n, w*.24, t*.95)
    for f in (.25, .6): q = K.lerp(B, f); bar(l, q-g, q+g, t*.7, t*.5, n)
    pin(l, B, a, w*.60, t*.62); return u, l


N_BRACE = Brace(NH, (0, 1, 0), N_UP, NH+V((-.105, 0, -.47)), NH+V((-.66, 0, .165)), 1)
_fold = (rot(M_AXIS, M_UP) @ (MF-MH)).normalized()    # where the leg points when folded
_sd = M_AXIS.cross(_fold); _sd = _sd if _sd.z > 0 else -_sd
_d = (MF-MH).normalized()
M_BRACE = Brace(MH, M_AXIS, M_UP, MH+_d*.42+(_fold-_d*_fold.dot(_d)).normalized()*.10, MH+_fold*.62+_sd*.20, 1)


# ------------------------------------------------------------------ rig
PENDING = []


def frame(o, axis):
    y = V(axis).normalized(); x = V((1, 0, 0)); x = (x-y*x.dot(y)); x = x if x.length > .1 else V((0, 0, 1))-y*y.z; x.normalize()
    M = Matrix((x, y, x.cross(y))).transposed().to_4x4(); M.translation = o; return M


def _empty(name, parent, basis):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.empty_display_size = .15; o.rotation_mode = 'XYZ'
    o.parent = parent; o.matrix_basis = basis; return o


def _fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []


def pivot(tag, arg, act, M, keys, parent=None):
    """animated empty mq25_<tag> turning about its local Y; M = world frame in the modeled pose; keys = [(frame, deg)]"""
    bpy.context.view_layer.update(); B = parent.matrix_world.inverted() @ M if parent else M.copy(); nm = 'mq25_'+tag
    if (B.to_3x3()-Matrix.Identity(3)).median_scale > 1e-9 or max(abs(B[i][j]-(i == j)) for i in range(3) for j in range(3)) > 1e-7:
        parent = _empty(nm+'_frame', parent, B); B = Matrix()
    o = _empty(nm, parent, Matrix.Translation(B.translation)); PENDING.append((o, arg, act, keys)); bpy.context.view_layer.update(); return o


# ------------------------------------------------------------------ R4 carrier arguments
def carrier_specs():
    """{empty: (argument, action, channel, [(frame, value)])}. channel 'rot' = deg about local Y, 'loc' = m along local Y; 0 = the parked pose.
    Pure numbers from this module, so a later stage can call carrier_actions() on a reopened file."""
    S = {}
    S['mq25_gearsteer_N'] = (L.ARG_STEER, 'steer_N', 'rot', [(0, -STEER_DEG), (100, 0), (200, STEER_DEG)])      # +1 = LEFT
    S['mq25_gearlaunchbar_N'] = (L.ARG_LAUNCH_BAR, 'launch_bar', 'rot', [(round(100+100*a), g) for a, g in BAR['curve']])
    for leg, arg, key, sc in (('N', GN['arg'], 'nose', N_LINK), ('L', GM['arg_left'], 'left', M_LINK), ('R', GM['arg_right'], 'right', M_LINK)):
        k_ = L.GEAR_STROKES['nose' if leg == 'N' else 'main']; rv, nm = (k_[q]/sc.up.z for q in ('reversal', 'normal')); st = L.ARG_STRUT[key]     # strokes are vertical: longer along a leaning leg
        S['mq25_gearstrut_'+leg] = (st, 'strut_'+leg, 'loc', [(0, -nm), (100, -nm), (200, rv-nm)])
        S['mq25_gearshrink_'+leg] = (arg, 'shrink_'+leg, 'loc', [(0, nm), (100, nm), (100+SHRINK_BY, nm), (200, 0)])
        S['mq25_gearwheel_'+leg] = (L.ARG_WHEEL[key], 'wheel_'+leg, 'rot', [(0, 0)]+[(100+25*k, 90*k) for k in range(5)])
        for j, tag in ((0, 'A'), (1, 'B')):            # torque links: the two slides never act together (struts are extended while the gear moves)
            f = lambda s: sc.ang(s)[j]
            S[f'mq25_gearlink{tag}_{leg}'] = (st, f'link{tag}_{leg}', 'rot', [(0, f(-nm))]+[(100+5*k, f(-nm+rv*k/20)) for k in range(21)])
            S[f'mq25_gearlink{tag}up_{leg}'] = (arg, f'link{tag}up_{leg}', 'rot', [(0, f(0)-f(-nm)), (100, f(0)-f(-nm))]+[(100+SHRINK_BY+5*k, f(-nm*k/12)-f(-nm)) for k in range(13)])
    return S


def carrier_actions(on):
    """on: (re)key all R4 arguments (needed before the export; every argument then follows the scene's frame). off: parked legs, bar up, wheels straight
    at every frame, for the stages that pose the aircraft at frame 200."""
    for nm, (arg, act, ch, keys) in carrier_specs().items():
        o = bpy.data.objects[nm]; o.animation_data_clear(); an = f'{arg}_{act}'
        if an in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[an])
        if ch == 'rot': o.rotation_euler = (0, 0, 0)
        else: o.location = (0, 0, 0)
        if on: _key(o, arg, act, keys, ch)
    bpy.context.scene.frame_set(bpy.context.scene.frame_current); bpy.context.view_layer.update()


def slot(tag, M, parent):
    """un-keyed empty mq25_<tag> for carrier_specs(); M = world frame (moves about / along its Y)"""
    bpy.context.view_layer.update(); B = parent.matrix_world.inverted() @ M; nm = 'mq25_'+tag
    if max(abs(B[i][j]-(i == j)) for i in range(4) for j in range(4)) > 1e-6: parent = _empty(nm+'_frame', parent, B)
    o = _empty(nm, parent, Matrix()); bpy.context.view_layer.update(); return o


def connector(name, parent, M):
    o = _empty(name, parent, parent.matrix_world.inverted() @ M); o.empty_display_size = .07
    if hasattr(o, 'EDMProps'): o.EDMProps.SPECIAL_TYPE = 'CONNECTOR'
    else: o['EDMProps'] = {'SPECIAL_TYPE': 5}
    if o.name != name: raise R.RlibError(f'{name} exists already')
    return o


def key_all():
    """Keys go in only when every mesh hangs on its pivot: an update with keys present would pose the pivots at the scene's frame."""
    while PENDING: _key(*PENDING.pop(0))
    bpy.context.scene.frame_set(200)


def _key(o, arg, act, keys, ch='rot'):
    o.animation_data_create()
    for f, a in keys:
        if ch == 'rot': o.rotation_euler = (0, math.radians(a), 0); o.keyframe_insert(data_path='rotation_euler', frame=f)
        else: o.location = (0, a, 0); o.keyframe_insert(data_path='location', frame=f)
    o.animation_data.action.name = f'{arg}_{act}'
    if o.animation_data.action.name != f'{arg}_{act}': raise R.RlibError(f'action name {arg}_{act} taken')
    for c in _fcurves(o.animation_data):
        for k in c.keyframe_points: k.interpolation = 'LINEAR'


def _obj(name, b, mat, piv, deg=40): return R.make_object('mq25_gear_'+name, b, mat, parent=piv, pivot=piv.matrix_world.copy() if piv else None, sharp_deg=deg)


def cell(name, piv, pts):
    """collision box from 8 world corners ordered x, y, z low/high; vertices in the pivot's space"""
    I = piv.matrix_world.inverted(); b = R.new(); vs = [b.verts.new(I @ p) for p in pts]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): b.faces.new([vs[i] for i in f])
    bmesh.ops.triangulate(b, faces=list(b.faces)); R.fix_outward(b); me = bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = piv; o.display_type = 'WIRE'; o.hide_render = True
    if hasattr(o, 'EDMProps'): o.EDMProps.SPECIAL_TYPE = 'COLLISION_SHELL'
    else: o['EDMProps'] = {'SPECIAL_TYPE': 4}
    if o.name != name or me.name != name: raise R.RlibError(f'{name} exists already')
    return o


# ------------------------------------------------------------------ doors
def door(skin, name, outline, deg):
    """(bmesh, frame matrix, signed opening angle): solid door + stiffeners on the inner skin"""
    O = [V((x, y, 0)) for x, y in outline]; src = skin.copy(); _facets(src, O); b, h = R.cut_door(src, O, DN, DOOR_T, GAP, hinge_edge=0, bevel=.003); src.free(); t = R.bvh(skin)
    iv = {v for v in b.verts if t.find_nearest(v.co)[3] > .008}      # inner skin and rim walls do not need the outer face's cuts
    for v in iv:                                                    # interior points were moved in along the sloping normal: keep them off the rim, or they stand in the gap
        if all(e.other_vert(v) in iv for e in v.link_edges):
            for o, pn in R._prism(O, DN, GAP):
                k = (v.co-o).dot(pn)+.010
                if k > 0: v.co -= pn*k
    bmesh.ops.dissolve_limit(b, angle_limit=math.radians(0.4), use_dissolve_boundaries=False, verts=list(iv), edges=[e for e in b.edges if e.verts[0] in iv or e.verts[1] in iv], delimit={'SHARP'}); b.normal_update()
    c = sum(O, V())/4; inn = lambda p, up: t.ray_cast(V((p.x, p.y, -5)), V((0, 0, 1)))[0]+V((0, 0, up))
    def rib(p, q, w, n):                               # raised strip following the inner skin
        m = p.lerp(q, .5); nr = -t.ray_cast(V((m.x, m.y, -5)), V((0, 0, 1)))[1]     # square to the sloping skin, or the strip pokes through
        R.sweep(b, [inn(p.lerp(q, i/n), DOOR_T+.004) for i in range(n+1)], [(-.5, -.8), (.5, -.8), (.36, .55), (-.36, .55)], up=nr if nr.z > 0 else -nr, scale=[(w, .014)]*(n+1))
    I = [p.lerp(c, 0) for p in O]; e = [(I[(i+1) % 4]-I[i]).normalized() for i in range(4)]; big = name[0] != 'N'
    m = .055 if big else .045; J = [I[i]+e[i]*m-e[i-1]*m for i in range(4)]; w = .045 if big else .034
    if name != 'NF':
        n = [2, 2, 2, 2] if name[0] == 'N' else [2, 4, 2, 4]
        for i in range(4): rib(J[i], J[(i+1) % 4], w, n[i])
        for f in ((.33, .66) if big else (.3, .55, .8)): rib(J[0].lerp(J[1], f), J[3].lerp(J[2], f), w*.8, 2)
        for f in (.14, .86):                           # hinge arms
            p = O[0].lerp(O[1], f); q = p.lerp(O[3].lerp(O[2], f), .45); u = inn(p.lerp(q, .30), DOOR_T+(.030 if big else .020)); bar(b, u, inn(q, DOOR_T+.004), .035, .034, (0, 0, 1), .028, .012); pin(b, u, O[1]-O[0], .030, .017 if big else .013, 6)
    # hinge line: straight, HINGE_DROP outside the lowest skin along the hinge edge (the belly is curved, the line is not), so the open door
    # hangs just clear of the body. The pivot alone moves: closed = 0 deg = unchanged.
    y = [t.ray_cast(V((p.x, p.y, -5)), V((0, 0, 1)))[0] for p in (O[0].lerp(c, .004), O[1].lerp(c, .004))]; a = (y[1]-y[0]).normalized()
    n = inn(O[0].lerp(O[1], .5).lerp(c, .004), 0)-inn(O[0].lerp(O[1], .5).lerp(c, .10), 0); n = a.cross(n).normalized(); n = n if n.z < 0 else -n    # outward, square to the line
    sag = max((inn(O[0].lerp(O[1], k/24).lerp(c, .004), 0)-y[0]).dot(n) for k in range(25))
    M = frame(y[0]+n*(max(sag, 0)+HINGE_DROP), a); g = M.inverted() @ inn(c, 0); sg = min((1, -1), key=lambda s: (M @ (rot('Y', s*20) @ g)).z)
    return b, M, sg*deg


def seal(skin, p, q, side, n, foot=-.002, lift=.005, back=.015, over=.0095, top=.0055):
    """dark strip behind a door-to-door seam p -> q: three-sided, 27 mm wide, its foot sunk 2 mm (`foot`) into the inner face of the door it hangs on
    (away from `side`), 5 mm clear of the other door's inner face. Follows the skin with n straight pieces."""
    t = R.bvh(skin); b = R.new(); rg = []
    for i in range(n+1):
        c = V(p).lerp(V(q), i/n); g = []
        for u, v in ((-back, foot), (over, lift), (0, top)):
            h, nr, _, _ = t.ray_cast(V((c.x+side[0]*u, c.y+side[1]*u, -5)), V((0, 0, 1))); g.append(h+V((0, 0, DOOR_T/abs(nr.z)+v)))
        rg.append(g)
    R.loft(b, rg, sharp=(0, 1, 2)); return b


def ledge(skin, pts, reach=.024, h=.0075):
    """fixed dark ledge all round a well, behind the door-to-body gap: closed ring, three-sided, sunk 5 mm into the well wall, `h` (at the wall
    8.5 mm less: no light strip of wall under it) above the closed doors' inner faces (doors only ever turn down, away from it). pts = corners (and points between) in order; convex"""
    t = R.bvh(skin); c = sum((V(p) for p in pts), V())/len(pts); P = [V(p) for p in pts]; n = len(P); b = R.new(); rg = []
    for i in range(n):
        d = [(P[k]-P[k-1]).normalized() for k in (i, (i+1) % n)]; a, e = (V((-q.y, q.x, 0)) for q in d)
        a, e = (q if q.dot(c-P[i]) > 0 else -q for q in (a, e)); m = (a+e)/(1+a.dot(e)); g = []           # miter
        for u, v in ((-.005, h-.0085), (reach, h), (-.005, h+.012)):
            p = P[i]+m*u; f, nr, _, _ = t.ray_cast(V((p.x, p.y, -5)), V((0, 0, 1))); g.append(b.verts.new(f+V((0, 0, DOOR_T/abs(nr.z)+v))))
        rg.append(g)
    F = []
    for i in range(n):
        for k in range(3): R._face(b, (rg[i][k], rg[i][(k+1) % 3], rg[(i+1) % n][(k+1) % 3], rg[(i+1) % n][k]), F); R._flag(b, rg[i][k], rg[(i+1) % n][k], True, True)
    R._flag(b, rg[0][0], rg[0][1], False, True); R.fix_outward(b); return b


def door_keys(a): return [(0, 0), (100, 0), (100+OPEN_BY, a), (200, a)]


def well_ribs(skin):
    """frames and rails in the wells, buried in walls and ceiling; also the hinge brackets the legs hang on"""
    def plank(bm, p, q, w, h, up, w1=None, h1=None): R.sweep(bm, [p, q], R.rect(1, 1), up=up, scale=[(w, h), (w1 or w, h1 or h)], sharp=range(4))
    b = R.new(); n = NWELL; y = n['y']; t = R.bvh(skin); low = lambda x, y: t.ray_cast(V((x, y, -5)), V((0, 0, 1)))[0].z
    def beam(p, q, w, h, up=(0, 0, 1)): plank(b, V(p), V(q), w, h, up)
    zc = N_CEIL[0][1]
    for x in (4.40, 3.95, 3.50): beam((x, -y-.02, zc), (x, y+.02, zc), .035, .09)
    for s in (1, -1):
        for x in (4.40, 3.95, 3.50): beam((x, s*y, low(x, y)+.06), (x, s*y, zc), .030, .044, (0, 1, 0))
        beam((n['x0'], s*y, .05), (n['x1'], s*y, .05), .036, .030); R.box(b, V((NH.x, s*(y-.012), NH.z+.02)), (.17, .06, .17), .03, 2)
    A = N_BRACE.A
    for s in (1, -1): plank(b, A+V((0, s*.055, -.03)), V((A.x, s*.055, zc+.02)), .10, .022, (0, 1, 0), .15, .022)
    m = MWELL; r = R.new(); yo = m['y1']; zc = M_CEIL[-1][1]
    for x in (-1.10, -1.55, -2.0):
        plank(r, V((x, yo, low(x, yo)+.07)), V((x, yo, zc)), .035, .05, (0, 1, 0)); plank(r, V((x, .84, zc)), V((x, yo+.01, zc)), .035, .10, (0, 0, 1))
    for x in (m['x1'],): 
        for yy in (.95, 1.2): plank(r, V((x, yy, low(x, yy)+.08)), V((x, yy, zc)), .035, .05, (1, 0, 0))
    plank(r, V((m['x0'], yo, .16)), V((m['x1'], yo, .16)), .03, .04, (0, 0, 1)); plank(r, V((m['x1'], .78, .24)), V((m['x1'], yo, .24)), .03, .04, (0, 0, 1))
    for s in (1, -1): e = MH+M_AXIS*(s*.135); plank(r, e+V((0, 0, -.06)), V((e.x, e.y, zc+.02)), .13, .035, M_AXIS, .20, .05)
    e = M_BRACE.A
    for s in (1, -1): q = e+M_AXIS*(s*.058); plank(r, q+V((0, 0, -.03)), V((q.x, q.y, zc+.02)), .07, .020, M_AXIS, .12, .02)
    k = R.mirrored(r); R.join(b, r); R.join(b, k); return b


# ------------------------------------------------------------------ build
def build(mat, ctx=None):
    ctx = ctx or {}; skin = ctx.get('body_skin'); own = skin is None
    if own: import part_fuselage; skin = part_fuselage.skin()
    out = []; add = lambda *a, **k: out.append(_obj(*a, **k)) or out[-1]
    def lower(leg, p, top, parts, sc, mirror=False):
        """sliding and rolling half of a leg: top (steering, or the leg pivot p) > shrink (0/3/5) > strut (1/4/6) > wheel; torque links; returns the strut empty"""
        m = mir if mirror else V; F = frame(m(NH if leg == 'N' else MH), m(sc.up)); ax = mir_axis(sc.n) if mirror else sc.n
        q = slot('gearstrut_'+leg, F, slot('gearshrink_'+leg, F, top)); w = slot('gearwheel_'+leg, Matrix.Translation(m(NA if leg == 'N' else MW)), q)
        add('strut'+leg, parts['strut'], mat, q); add('chrome'+leg, parts['chrome'], mat, q); add(f'tire{leg}_dark', parts['tire'], mat, w, 50); add('hub'+leg, parts['hub'], mat, w)
        for tag, nm, o, par, b in (('A', 'up', sc.U, top, parts['link'][0]), ('B', 'low', sc.L0, q, parts['link'][1])):
            f = frame(m(o), ax); add(f'link{leg}_{nm}', b, mat, slot(f'gearlink{tag}_{leg}', f, slot(f'gearlink{tag}up_{leg}', f, par)))
        return q
    # nose
    pN = pivot('gearpivot_N', 0, 'gear_N', Matrix.Translation(NH), [(0, N_UP), (100, N_UP), (200, 0)]); parts = nose_leg(); parts['link'] = N_LINK.meshes(.115, .034, .030)
    add('legN', parts['leg'], mat, pN); ps = slot('gearsteer_N', frame(NH, (0, 0, 1)), pN); add('steerN', parts['steer'], mat, ps); qN = lower('N', pN, ps, parts, N_LINK)
    B = Matrix.Translation(BAR['base']); pb = pivot('gearbar_N', 0, 'gear_bar', B, [(0, BAR['fold']), (100, BAR['fold']), (200, 0)], qN)
    lb = slot('gearlaunchbar_N', B, pb); b, k = launch_bar(); add('launchbar', b, mat, lb); add('launchbar_band_dark', k, mat, lb)
    a = math.radians(BAR['up']); tip = BAR['base']+V((math.cos(a), 0, math.sin(a)))*BAR['len']         # connector axes = aircraft axes when the bar is in the shuttle
    connector('launch_bar_point', lb, Matrix.Translation(tip) @ rot('Y', -BAR['connected'])); connector('holdback_bar_point', qN, Matrix.Translation(V(L.HOLDBACK)))
    fr = lambda ks, j: [(0, ks[0][j])]+[(100+100*k[0], k[j]) for k in ks]
    def braces(tag, arg, br, piv, w, t, mirror=False):
        u, l = brace_links(br, w, t); a, A, B = br.a, br.A, br.B0
        if mirror: um, lm = R.mirrored(u), R.mirrored(l); u.free(); l.free(); u, l, a, A, B = um, lm, mir_axis(a), mir(A), mir(B)
        add(f'brace{tag}_up', u, mat, pivot(f'gearbraceA_{tag}', arg, f'gear_braceA{tag}', frame(A, a), fr(br.keys, 1)))
        add(f'brace{tag}_low', l, mat, pivot(f'gearbraceB_{tag}', arg, f'gear_braceB{tag}', frame(B, a), fr(br.keys, 2), piv))
    braces('N', 0, N_BRACE, pN, .125, .045)
    # mains
    for s, arg in (('L', GM['arg_left']), ('R', GM['arg_right'])):
        parts = main_leg(); H, a = MH, M_AXIS; parts['link'] = M_LINK.meshes(.115, .036, .032)
        if s == 'R':
            def flip(p): q = R.mirrored(p); p.free(); return q
            parts = {k: [flip(x) for x in p] if k == 'link' else flip(p) for k, p in parts.items()}; H, a = mir(MH), mir_axis(M_AXIS)
        p = pivot(f'gearpivot_{s}', arg, f'gear_{s}', frame(H, a), [(0, M_UP), (100, M_UP), (200, 0)])
        add('leg'+s, parts['leg'], mat, p); lower(s, p, p, parts, M_LINK, s == 'R'); braces(s, arg, M_BRACE, p, .115, .045, s == 'R')
        d = (MF-MH).normalized(); w = d.cross(V((1, 0, 0))).normalized(); w = w if w.y > 0 else -w; ln = (MF-MH).length
        P = [MH+V((dx, 0, 0))+w*k+d*z for dx in (-.24, .16) for k in (-.13, .13) for z in (0, ln+.10)]
        cell({'L': 'LEFT_GEAR_BOX', 'R': 'RIGHT_GEAR_BOX'}[s], p, P if s == 'L' else [mir(v) for v in P])
    cell('FRONT_GEAR_BOX', pN, [V((x, y, z)) for x in (NH.x-.2, NH.x+.2) for y in (-.18, .18) for z in (-1.25, NH.z)])      # the boxes do not slide: they stay clear of the ground at full compression
    # doors
    dp = {}
    for nm, (arg, o, deg) in DOORS.items():
        for m in ((0,) if nm == 'NF' else (0, 1)):
            tag = nm if not m else nm.replace('L', 'R'); ar = arg if not m or arg == 0 else GM['arg_right']
            b, M, a = door(skin, nm, [(x, -y) for x, y in o] if m else o, deg)      # cut from its own side of the skin: the diagonals are not mirrored
            dp[tag] = pivot('geardoor_'+tag, ar, 'door_'+tag, M, door_keys(a)); ob = add('door'+tag, b, mat, dp[tag]); R.normals_from(ob, skin)
    # seals: nobody looks past the door edges into the white wells. The nose cross seam is closed by a fixed strip between the well walls: the doors
    # on its two sides turn about lines square to each other, so a strip on either one would cut through the other
    n, m = NWELL, MWELL; add('sealN_dark', seal(skin, (n['xm']-.010, 0, 0), (n['x1']+.0185, 0, 0), (0, -1), 2), mat, dp['NL'])
    for s, y in (('L', 1), ('R', -1)): add(f'seal{s}_dark', seal(skin, (m['x0']-.0185, y*m['ym'], 0), (m['x1']+.0185, y*m['ym'], 0), (0, y), 2), mat, dp[s+'I'])
    add('sealF_dark', seal(skin, (n['xm'], -n['y']-.006, 0), (n['xm'], n['y']+.006, 0), (1, 0), 4, .014, .004, .023, .012, .0105), mat, None)
    x0, x1, y = n['x0'], n['x1'], n['y']; b = ledge(skin, [(x0, -y, 0), (x0, 0, 0), (x0, y, 0), (x1, y, 0), (x1, 0, 0), (x1, -y, 0)])
    for s in (1, -1):
        k = [m['y0'], .60, m['ym'], 1.12, m['y1']]; R.join(b, ledge(skin, [(m['x0'], s*v, 0) for v in k]+[(m['x1'], s*v, 0) for v in k[::-1]]))
    add('sealB_dark', b, mat, None)
    add('wells', well_ribs(skin), mat, None)
    if own: skin.free()
    key_all(); carrier_actions(bool(ctx.get('carrier_actions'))); return out


# ------------------------------------------------------------------ checks
POSER = []


def posed(gear, **a):
    """pose by argument value: gear = 0 / 3 / 5 together; a1=, a2= ... the others. Struts default to 0 while the gear moves and to parked with the gear down"""
    if not POSER:
        for o in bpy.data.objects:
            ad = o.animation_data
            if ad and ad.action and o.name.startswith('mq25_gear'): POSER.append((o, int(ad.action.name.split('_')[0]), [(c.data_path, c.array_index, c) for c in _fcurves(ad)])); ad.action = None
    p = L.GEAR_PARKED; v = {0: gear, 3: gear, 5: gear}; v.update({1: p['nose'], 4: p['main'], 6: p['main']} if gear == 1 else {}); v.update({int(k[1:]): x for k, x in a.items()})
    for o, arg, fc in POSER:
        for path, i, c in fc: getattr(o, path)[i] = c.evaluate(100+100*v.get(arg, 0))
    bpy.context.view_layer.update()


def world_bm(o): b = R.new(); b.from_mesh(o.data); b.transform(o.matrix_world); b.normal_update(); return b


def check_carrier(say, tb):
    """R4 arguments, gear down. tb = body with wells"""
    D = bpy.data.objects; G = lambda n: D['mq25_gear_'+n]; W = lambda o: [o.matrix_world @ p.co for p in o.data.vertices]; lo = lambda n: min(p.z for p in W(G(n)))
    pk = L.GEAR_PARKED; st = {'N': (1, 'nose'), 'R': (4, 'main'), 'L': (6, 'main')}; vis = [o for o in D if o.type == 'MESH' and o.name.startswith('mq25_') and not o.name.startswith('mq25_fuselage_body')]
    for leg, (arg, k) in st.items():
        z = {}
        for t in (0, pk[k], 1): posed(1, **{f'a{arg}': t}); z[t] = lo(f'tire{leg}_dark')
        w = L.GEAR_WHEEL_Z[k]; ok = all(abs(a-b) < 5e-4 for a, b in zip(z.values(), (w['extended'], w['parked'], w['compressed'])))
        say(ok, f'strut {leg} (argument {arg}): wheel bottom Z ' + ', '.join(f'{t:.4f} -> {q:.4f}' for t, q in z.items()) + f'; tire diameter {max(p.z for p in W(G(f"tire{leg}_dark")))-z[1]:.3f}')
        d = {}
        for t in (0, .25): posed(1, **{f'a{L.ARG_WHEEL[dict(N="nose", R="right", L="left")[leg]]}': t}); d[t] = W(G('hub'+leg)); c = G('hub'+leg).matrix_world.translation.copy()
        i = max(range(len(d[0])), key=lambda i: d[0][i].z); say(d[.25][i].x-c.x > .9*(d[0][i].z-c.z), f'wheel {leg}: the top of the hub goes forward by {d[.25][i].x-d[0][i].x:.3f} m at a quarter turn')
    a = []
    for t in (-1, 0, 1): posed(1, a2=t); f = D['mq25_gearwheel_N'].matrix_world.to_3x3() @ V((1, 0, 0)); a.append(math.degrees(math.atan2(f.y, f.x)))
    say(abs(a[0]+STEER_DEG) < .01 and abs(a[1]) < .01 and abs(a[2]-STEER_DEG) < .01, 'steering -1 / 0 / 1: nose wheel %.1f / %.1f / %.1f deg (positive = left)' % tuple(a))
    T, H = D['launch_bar_point'], D['holdback_bar_point']
    for t in (0, L.LAUNCH_BAR_HOLD, L.LAUNCH_BAR_CONNECTED, 1):
        for s in (0, pk['nose'], 1):
            posed(1, a85=t, a1=s); p = T.matrix_world.translation; g = lo('tireN_dark'); bz = min(lo('launchbar'), lo('launchbar_band_dark')); ok = bz-g > .035
            if t == L.LAUNCH_BAR_CONNECTED: ok = ok and abs(p.z-g-L.LAUNCH_BAR['connected_height']) < 1e-3
            say(ok, f'launch bar {t:.2f}, strut {s:.2f}: point {p.x-GN["X"]:+.3f} m ahead, {p.z-g:.3f} m over the wheel bottom (Z {p.z:.3f}); lowest metal {bz-g:.3f} m over it')
    # the game's own poses (server run 12): height over the DECK, which stands at the measured pitch under the aircraft (nose wheel contact = pivot)
    tb_ = lambda: min(R.bvh(world_bm(G('tireN_dark'))).find_nearest(q)[3] for q in W(G('launchbar'))+W(G('launchbar_band_dark')))
    for nm, t, s, pit in (('bar down', 1.0, pk['nose'], 0), ('bar down, squat', 1.0, 1, -1.03), ('connected', .80, pk['nose'], 0), ('connected, squat', .80, 1, -1.03), ('hold', .729, 1, -1.03), ('hold, parked strut', .729, pk['nose'], 0),
                          ('stroke start', .723, 1, -1.15), ('stroke', .745, .904, -.73)):
        posed(1, a85=t, a1=s); g = lo('tireN_dark'); sl = math.tan(math.radians(-pit)); up = lambda q: q.z-g-(q.x-GN['X'])*sl; p = T.matrix_world.translation; h = up(p)
        bz = min(up(q) for q in W(G('launchbar'))+W(G('launchbar_band_dark'))); d = tb_(); want = (.05, .10) if t == 1 else (.09, .15)
        say(bz > .02 and d > .03 and want[0] < h < want[1], f'game pose {nm}: 85 = {t:.3f}, strut {s:.3f}, pitch {pit:+.2f}: T-head {p.x-GN["X"]:+.3f} m ahead, {h:.3f} m over the deck, lowest metal {bz:.3f} m, tires {d*1000:.0f} mm away')
    posed(1); p = H.matrix_world.translation; say(T.parent.name == 'mq25_gearlaunchbar_N' and H.parent.name == 'mq25_gearstrut_N', f'connectors: launch_bar_point on {T.parent.name}, holdback_bar_point on {H.parent.name} at {p.x-GN["X"]:+.3f} m, {p.z-L.GROUND_Z:.3f} m over the ground')
    # contact between parts that move against each other; `joint` pairs share a pin or slide in each other by design
    J = set()
    for q in 'NLR': J |= {(f'leg{q}', f'chrome{q}'), (f'strut{q}', f'chrome{q}'), (f'strut{q}', f'link{q}_low'), (f'chrome{q}', f'link{q}_low'), (f'link{q}_up', f'link{q}_low'), (f'leg{q}', f'link{q}_up'), (f'strut{q}', f'hub{q}'), (f'strut{q}', f'tire{q}_dark'), (f'hub{q}', f'tire{q}_dark'), (f'leg{q}', f'brace{q}_low'), (f'brace{q}_up', f'brace{q}_low'), (f'brace{q}_up', 'wells'), (f'leg{q}', 'wells')}
    J |= {('steerN', 'legN'), ('steerN', 'chromeN'), ('steerN', 'linkN_up'), ('strutN', 'launchbar'), ('launchbar', 'launchbar_band_dark')}
    hits = {}; poses = [dict(a1=s, a4=s, a6=s, a2=t, a85=u) for s in (0, pk['nose'], 1) for t in (-1, -.8, -.4, 0, .4, .8, 1) for u in (0, .4, .729, .8, 1)]
    mov = ('strut', 'chrome', 'tire', 'hub', 'link', 'steer', 'launchbar')
    for k in poses:
        posed(1, **k); B = [(o.name[10:] if o.name.startswith('mq25_gear_') else o.name, o, R.bvh(world_bm(o))) for o in vis]
        for i, (n, o, t) in enumerate(B):
            if not n.startswith(mov): continue
            if t.overlap(tb): hits.setdefault((n, 'BODY'), []).append((k, 0))
            for j, (m, q, u) in enumerate(B):
                if m == n or m.startswith(mov) and j < i or (n, m) in J or (m, n) in J: continue
                ov = t.overlap(u)
                if ov: hits.setdefault((n, m), []).append((k, len(ov)))
    known = {p: v for p, v in hits.items() if p[0].startswith('launchbar') and p[1] in ('doorNL', 'doorNR', 'sealN_dark') and all(abs(k['a2']) == 1 for k, _ in v)}      # bar at full lock against the open side door: clear up to 60 deg
    for p, v in known.items(): hits.pop(p); print(f'NOTE known contact at full steering lock (75 deg), none at 60 deg: {p[0]} x {p[1]} in {len(v)} poses, bar at {sorted({k["a85"] for k, _ in v})}')
    say(not hits, f'carrier arguments: {len(hits)} pairs touch in {len(poses)} poses (struts 0 / parked / 1, steering -1..1, bar 0..1)')
    for (a, b), v in sorted(hits.items()): print(f'  touch: {a} x {b} in {len(v)} poses, e.g. ' + '; '.join('strut %.2f steer %+.2f bar %.1f' % (k['a1'], k['a2'], k['a85']) for k, _ in v[:6]))
    posed(1)


def check():
    """fold, clearances, wheel contact; needs the scene of build(). Prints; returns the number of failures"""
    import part_fuselage; bad = 0; sk = part_fuselage.skin(); ts = R.bvh(sk); bo = part_fuselage.body_bm([cut_wells])[0]; tb = R.bvh(bo)
    legs = [o for o in bpy.data.objects if o.name.startswith('mq25_gear_') and o.type == 'MESH' and 'door' not in o.name and 'wells' not in o.name and 'seal' not in o.name]
    doors = [o for o in bpy.data.objects if o.name.startswith('mq25_gear_door')]; low = lambda p: ts.ray_cast(V((p.x, p.y, -5)), V((0, 0, 1)))[0]
    def say(ok, s): nonlocal bad; bad += not ok; print(('PASS ' if ok else 'FAIL ')+s)
    seals = [o for o in bpy.data.objects if o.name.startswith('mq25_gear_seal')]
    posed(1)
    for nm, w in (('N', NA), ('L', MW), ('R', mir(MW))):
        v = [o.matrix_world @ p.co for o in [bpy.data.objects[f'mq25_gear_tire{nm}_dark']] for p in o.data.vertices]; z = min(p.z for p in v); q = [p for p in v if p.z < z+.002]
        c = sum(q, V())/len(q); say(abs(z-L.GROUND_Z) < 5e-4 and abs(c.x-w.x) < .005 and abs(c.y-w.y) < .005, f'tire {nm} bottom X {c.x:.3f} y {c.y:.3f} Z {z:.4f}')
    z = min((o.matrix_world @ p.co).z for o in legs+doors for p in o.data.vertices); say(z > L.GROUND_Z-1e-3, f'lowest gear vertex {z:.4f}')
    for n in ('FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX'):
        o = bpy.data.objects[n]; v = [o.matrix_world @ p.co for p in o.data.vertices]
        say(min(p.z for p in v) >= -1.41, f'{n} down  x {min(p.x for p in v):.2f}..{max(p.x for p in v):.2f} y {min(p.y for p in v):.2f}..{max(p.y for p in v):.2f} z {min(p.z for p in v):.3f}..{max(p.z for p in v):.2f}')
    posed(0)
    dv = [(o, R.bvh(world_bm(o))) for o in doors]
    for o in legs+[bpy.data.objects[n] for n in ('FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX')]:   # vertices + face centers
        W = o.matrix_world; P = [W @ p.co for p in o.data.vertices]+[W @ f.center for f in o.data.polygons]; m = 9; wh = None; ob = R.bvh(world_bm(o)).overlap(tb)
        for p in P:
            h = low(p); up = ts.ray_cast(V((p.x, p.y, 5)), DN)[0]; c = -1 if h is None or not h.z < p.z < up.z else ts.find_nearest(p)[3]
            if c < m: m, wh = c, p
        dd = min(((t.find_nearest(p)[3], d.name) for d, t in dv for p in P), default=(9, ''))
        ov = [d.name[10:] for d, t in dv if t.overlap(R.bvh(world_bm(o)))]; cellb = o.name.endswith('BOX')
        say(m > 0 and (cellb or not ov and not ob), f'folded {o.name[10:] if not cellb else o.name:14} inside the skin by >= {m*1000:.0f} mm at ({wh.x:.2f},{wh.y:.2f},{wh.z:.2f}); nearest door {dd[0]*1000:.0f} mm {dd[1][10:]}, touches {ov or "none"}; well walls: {"TOUCH" if ob else "clear"}')
    for o in doors:                                    # flush
        W = o.matrix_world; d = [ts.find_nearest(W @ p.co)[3] for p in o.data.vertices]; g = [x for x in d if x < .002]; say(len(g) > 8 and max(g) < 5e-4, f'closed {o.name[10:]}: {len(g)} outer vertices on the skin, max off {max(g)*1000:.2f} mm')
    un = part_fuselage.body_bm()[0]; tu = R.bvh(un); m = 9; wh = None    # wells against the duct: the pocket must stay inside solid body
    for f in bo.faces:
        c = f.calc_center_median()
        if f.calc_area() < 1e-6 or not -2.45 < c.x < 5 or tu.find_nearest(c)[3] < .003: continue      # an old face, cut or triangulated anew
        for p in [c]+[c.lerp(v.co, .98) for v in f.verts]:
            d = tu.find_nearest(p)[3]; n = tu.ray_cast(p, V((.013, .021, 1)))[1]; d = d if n and n.z > 0 else -d     # up-ray leaves the solid = p inside
            if d < m and low(p).z+.03 < p.z < .47: m, wh = d, p
    un.free(); say(m > .005, f'wells keep {m*1000:.0f} mm of body to the duct / skin at ({wh.x:.2f},{wh.y:.2f},{wh.z:.2f})')
    for n in ('mq25_fuselage_duct_dark', 'mq25_wing_tail_wingL', 'mq25_wing_tail_wingR'):   # nothing of another family stands in a well
        o = bpy.data.objects.get(n)
        if not o: continue
        w = world_bm(o); pts = [v.co.copy() for v in w.verts]+[f.calc_center_median() for f in w.faces]+[a.co.lerp(b.co, k/6) for a, b in (e.verts for e in w.edges) for k in range(1, 6)]; w.free(); c = 0
        for p in pts:
            for o_, ce in well_outlines():
                ys = sorted(q.y for q in o_); xs = sorted(q.x for q in o_)
                if xs[0] < p.x < xs[-1] and ys[0] < p.y < ys[-1]:
                    a = abs(p.y); z = ce[0][1] if len(ce) == 1 else next(z0+(z1-z0)*(a-y0)/(y1-y0) for (y0, z0), (y1, z1) in zip(ce, ce[1:]) if a <= y1+1e-9)
                    h = low(p); c += h is not None and h.z < p.z < z+.004
        say(c == 0, f'{n}: {c} of {len(pts)} sample points inside a well')
    posed(0); T = [(R.bvh(world_bm(o)), o.name[10:]) for o in doors+seals]+[(tb, 'body')]; thru = tot = 0; n_, m_ = NWELL, MWELL; wh = None      # light through a door-to-door seam
    sd = lambda x0, x1, y0, y1: [((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)), ((x0, y0), (x1, y0)), ((x0, y1), (x1, y1))]; h_ = GAP/2       # every gap: door to door, door to body
    for p, q in [((n_['xm'], 0), (n_['x1'], 0)), ((n_['xm'], -n_['y']), (n_['xm'], n_['y']))]+[((m_['x0'], s*m_['ym']), (m_['x1'], s*m_['ym'])) for s in (1, -1)]+\
            sd(n_['x0']-h_, n_['x1']+h_, -n_['y']+h_, n_['y']-h_)+[g for s in (1, -1) for g in sd(m_['x0']-h_, m_['x1']+h_, s*(m_['y0']+h_), s*(m_['y1']-h_))]:
        ln = math.hypot(q[0]-p[0], q[1]-p[1]); w = V((q[1]-p[1], p[0]-q[0], 0))/ln*.0014; N = int(ln/.006)
        for i in range(N+1):
            for off in (-1, 0, 1):
                x, y = (p[k]+(q[k]-p[k])*i/N+w[k]*off for k in (0, 1)); a = low(V((x, y, 0)))
                for tl in (0, 6, 12, 18, 25, 32, 40):
                    for az in range(0, 360, 30 if tl else 360):
                        d = V((math.sin(math.radians(tl))*math.cos(math.radians(az)), math.sin(math.radians(tl))*math.sin(math.radians(az)), math.cos(math.radians(tl)))); h = [(k[0], nm, k[1]) for t, nm in T for k in (t.ray_cast(a-d*.3, d),) if k[0]]
                        tot += 1; z, nm, nr = min(h, key=lambda v: (v[0]-a+d*.3).length) if h else (None, '', None)
                        dp = 9 if z is None else ts.find_nearest(z)[3]; bad_ = z is None or nm == 'body' and dp > .030 or 'door' in nm and dp > .003 and nr.z < -.5      # painted dark: seals, door edges, well walls to 30 mm deep
                        if bad_: thru += 1; wh = wh or []; wh.append((round(x, 3), round(y, 3), tl, az, nm, round(dp, 3)))
    say(thru == 0, f'gaps: {thru} of {tot} rays from below get into a well {wh[::max(1, len(wh)//12)] if wh else ""}')
    posed(1)
    for o in doors:
        w = world_bm(o); P = [v.co.copy() for v in w.verts]+[a.co.lerp(b.co, k/8) for a, b in (e.verts for e in w.edges) for k in range(1, 8)]; w.free()
        d = min(tb.find_nearest(p)[3] for p in P); say(d > .002 and not R.bvh(world_bm(o)).overlap(tb), f'open {o.name[10:]}: {d*1000:.1f} mm clear of the body skin')
    # swing: collisions between moving parts, and with the body outside the wells
    hits = {}
    others = [(o, R.bvh(world_bm(o))) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('mq25_wing', 'mq25_store', 'mq25_fuselage', 'mq25_gear_wells')) and o.name != 'mq25_fuselage_body']
    for i in list(range(0, 16))+list(range(16, 101, 4)):
        posed(i/100); T = [(o, R.bvh(world_bm(o))) for o in legs+doors+seals]
        for k, (o, t) in enumerate(T):
            if not o.name[10:].startswith(('sealF', 'sealB')) and t.overlap(tb): hits.setdefault((o.name[10:], 'BODY'), []).append(i)
            for q, u in others:
                if ('door' in o.name or 'seal' in o.name and not o.name[10:].startswith(('sealF', 'sealB')) or 'wells' not in q.name) and t.overlap(u): hits.setdefault((o.name[10:], q.name), []).append(i)
            for q, u in T[k+1:]:
                a, b = o.name[10:], q.name[10:]
                if any(w in a+b for w in ('door', 'seal')) and not ('seal' in b and q.parent and q.parent == o.parent) and not ('sealF' in a+b and 'sealB' in a+b) and t.overlap(u): hits.setdefault((a, b), []).append(i)
    say(not hits, f'swing 0..1: {len(hits)} pairs touch')
    for (a, b), v in sorted(hits.items()): print(f'  swing: {a} x {b} at arg {[x/100 for x in v]}')
    posed(1); check_carrier(say, tb); sk.free(); bo.free(); return bad


def main():
    A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d
    out = os.path.abspath(opt('--out')); os.makedirs(out, exist_ok=True); R.clear_scene(); mat = R.material('Airframe'); fams = [f for f in opt('--with', '').split(',') if f]
    build(mat)
    for f in fams: __import__('part_'+f).build(mat, {'body_cutters': [cut_wells]} if f == 'fuselage' else {})
    rows = R.check_scene(raises='--force' not in A); t = sum(r['tris'] for r in rows if r['name'].startswith('mq25_gear_')); print('GEAR triangles', t, 'budget', L.BUDGET['gear'])
    if t > L.BUDGET['gear'] and '--force' not in A: raise R.RlibError('over budget')
    print('braces: nose links %.3f / %.3f, main %.3f / %.3f' % (N_BRACE.l1, N_BRACE.l2, M_BRACE.l1, M_BRACE.l2))
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200; sc.frame_set(200)
    carrier_actions(True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'gear.blend'))       # saved WITH the R4 actions: pose it by argument (render_r.py --args), not by frame
    n = check() if '--check' in A else 0; print('CHECK failures', n)
    if n and '--force' not in A: raise R.RlibError(f'{n} gear checks failed')


if __name__ == '__main__': main()
