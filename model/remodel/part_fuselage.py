# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, family `fuselage`: body loft with chine, dorsal inlet, slot nozzle, sensors, probes, antennas.
blender -b -P part_fuselage.py -- --out DIR [--with wing_tail,gear] [--selftest]   -> DIR/fuselage.blend + check_scene
API: skin() -> bmesh (closed outer body, no inlet / nozzle pocket); build(mat, ctx) with ctx['body_cutters'] = [f(bm)].
How: the upper section is a slab: crowned deck, shoulder fillet, flat side facet, narrow chine flare (corner points and fillet
lengths are FAIRED functions of x); the lower one a clamped cubic B-spline. A mesh column keeps its feature (rim, shoulder,
flare) from nose to tail, so lengthwise lines are fair. x below = x_ref (aft of the nose apex)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from mathutils import Vector
import rlib as R
import layout as L

KI, KR, KD, KS, KF, KE, KL = 10, 4, 1, 7, 4, 3, 13       # quads per half: inlet, its rounded rim, deck, shoulder, side, flare, lower
HALF = KI+KR+KD+KS+KF+KE+KL; N = 2*HALF              # ring: 0 = keel center, KL = left chine, HALF = crown
I_CH = KL; I_RIM = HALF-KI; I_OUT = I_RIM-KR         # inner edge of the inlet rim (mouth), outer edge of its roll
XL, XS = L.INLET['x_lip'], 5.45
LIP_R, LIP_L, LIP_T, LIP_PROUD = .10, .20, .19, .03 # roll depth of rim and lip, its length on the lip, lip thickness, lip above the crown


# ------------------------------------------------------------------ fair curves
class Fair:
    """Penalized least squares (third difference) through control values: smooth curvature, ends pinned."""
    DX = .05

    def __init__(s, pts, lam=1.0, pins=()):
        n = int(round(15.5/s.DX))+1; A = np.zeros((n, n)); b = np.zeros(n)
        last = len(pts)-1
        for k, (x, v) in enumerate(pts):
            i = min(int(x/s.DX), n-2); u = x/s.DX-i; r = np.zeros(n); r[i] = 1-u; r[i+1] = u
            w = 1e4 if k in (0, last) or x in pins else 1.0; A += w*np.outer(r, r); b += w*v*r
        D = np.diff(np.eye(n), 3, axis=0)/s.DX**3; A += lam*s.DX*D.T@D; s.v = np.linalg.solve(A, b)

    def __call__(s, x):                              # Catmull-Rom on the fine grid (C1; the grid itself is C2-smooth)
        v = s.v; t = min(max(x/s.DX, 0), len(v)-1); i = min(int(t), len(v)-2); u = t-i
        a, b = v[i], v[i+1]; m0 = (v[i+1]-v[i-1])/2 if i else b-a; m1 = (v[i+2]-v[i])/2 if i+2 < len(v) else b-a
        return float((2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*m0+(3*u*u-2*u**3)*b+(u**3-u*u)*m1)


def _swap(tab, new, lo, hi): return sorted([p for p in tab if not lo <= p[0] <= hi]+new)


# The nose is a flat chisel about 0.8 m wide (three probes side by side in it: hangarbay, owner 05/06, dvids_9693925).
W_ = Fair(_swap(_swap(L.CHINE_HALF_WIDTH, [(0, .40), (.5, .53), (1, .70)], 0, 1), [(15.2, 1.05), (15.5, .97)], 15.2, 15.5), .3)
# Crown and belly aft of x 9 = ref/DATUM.md section 4 (photo cameras); belly at 14.5 smoothed.
TOP_ = Fair(_swap(_swap(L.TOP_Z, [(0, .012), (.4, .10)], 0, .4),
                  [(6.8, 1.31), (8.2, 1.39), (9.4, 1.43), (10, 1.44), (11, 1.435), (12, 1.42), (13, 1.345), (13.5, 1.28), (14, 1.18), (14.5, 1.04), (15, .86), (15.5, .64)], 6.8, 15.5), .01)
BEL_ = Fair(_swap(_swap(L.BELLY_Z, [(0, -.018)], 0, 0),
                  [(9.2, -.48), (10, -.475), (11, -.49), (12, -.53), (13, -.505), (13.5, -.445), (14, -.33), (14.5, -.155), (15, .055), (15.5, .255)], 9.2, 15.5), .01)
CHI_ = Fair(_swap([(x, z+.03*(4 < x < 12)) for x, z in L.CHINE_Z], [(13.6, .28), (14.6, .285), (15.5, .30)], 13.6, 15.5), .1)

UP = [  # x   shoulder y, drop below the crown;  side foot: in from the chine, up from it;  fillet lengths shoulder, foot
    (0.0,  .30, .002,   .035, .003,   .03, .012),
    (0.6,  .33, .020,   .080, .025,   .11, .03),
    (1.1,  .385, .035,  .125, .060,   .17, .05),
    (2.0,  .45, .045,   .190, .110,   .21, .07),
    (3.0,  .53, .050,   .220, .140,   .24, .08),
    (4.0,  .63, .055,   .230, .155,   .27, .08),
    (5.5,  .79, .068,   .230, .160,   .33, .08),
    (7.0,  .92, .080,   .220, .160,   .38, .08),
    (8.5, 1.01, .090,   .205, .160,   .40, .08),
    (10., 1.02, .092,   .195, .150,   .36, .07),
    (11.5, .98, .088,   .190, .130,   .30, .07),
    (13.0, .90, .075,   .195, .100,   .23, .06),
    (14.2, .83, .055,   .190, .070,   .17, .05),
    (15.5, .74, .022,   .120, .035,   .07, .03)]
UPF = [Fair([(r[0], r[k]) for r in UP], .1) for k in range(1, 7)]
KEEL = Fair([(0, .34), (.7, .22), (1.4, .15), (2.5, .38), (4, .58), (6, .62), (8.6, .76), (10.2, .78), (12, .68), (14, .74), (15.5, .80)], .05)
MOUTH_ = Fair([(0, .10), (2, .17), (4, .235), (5.0, .285), (5.6, .33), (6.4, .42), (7.3, .52), (8.15, .61), (8.6, .63), (9.5, .62), (12, .55),
              (14, .47), (15.5, .42)], .01)          # half-width of the inlet opening: a trapezoid, 0.65 m in front, 1.22 m at the lip
ROLL = Fair([(0, .06), (2, .10), (5, .17), (6.5, .22), (8.2, .25), (10, .22), (15.5, .10)], .1)      # width of its rounded collar


def MOUTH(x):
    """half-width of the inlet opening, its rear corners rounded"""
    u = min(max((x-XL+.17)/.17, 0), 1); return MOUTH_(x)-.10*(1-math.sqrt(1-min(u, .985)**2))*(1-ss(XL, XL+.45, x))


def _bspline(P, t):
    """clamped uniform cubic B-spline, t 0..1 (de Boor)"""
    n = len(P); k = 3; m = n-k; T = [0]*3+[i/m for i in range(m+1)]+[1]*3
    t = min(max(t, 0), 1); j = min(int(t*m), m-1)+k; d = [P[i] for i in range(j-k, j+1)]
    for r in range(1, k+1):
        for i in range(k, r-1, -1):
            a = (t-T[i+j-k])/(T[i+1+j-r]-T[i+j-k]); d[i] = (d[i-1][0]*(1-a)+d[i][0]*a, d[i-1][1]*(1-a)+d[i][1]*a)
    return d[k]


class Bez:
    """quadratic fillet a -> c with corner b, as a graph over y (y falls from a to c)"""
    def __init__(s, a, b, c): s.a, s.b, s.c = a, b, c
    def at(s, t): return tuple(s.a[k]*(1-t)**2+2*s.b[k]*t*(1-t)+s.c[k]*t*t for k in (0, 1))
    def t_of(s, y):
        lo, hi = 0., 1.
        for _ in range(40):
            m = (lo+hi)/2
            if s.at(m)[0] > y: lo = m
            else: hi = m
        return (lo+hi)/2


class Sec:
    """Section at x: z_at(y) upper skin, low(t) lower skin (0 chine, 1 keel); w, zc, zt, zb = half-width, chine, crown, belly"""
    def __init__(s, x):
        s.w, s.zc, s.zt, s.zb = W_(x), CHI_(x), TOP_(x), BEL_(x); ys, dr, fi, fu, ds, df = (f(x) for f in UPF)
        s.ys, s.cr = ys, dr; S = (ys, s.zt-dr); F = (s.w-fi, s.zc+fu); C = (s.w, s.zc)
        lerp = lambda p, q, d: tuple(p[k]+(q[k]-p[k])*d/math.hypot(q[0]-p[0], q[1]-p[1]) for k in (0, 1))
        a = lerp(S, F, ds); y1 = ys-ds; z1 = s.deck(y1); m1 = -2*dr*y1/ys**2; m2 = (F[1]-S[1])/(F[0]-S[0])
        yi = (S[1]-z1+m1*y1-m2*S[0])/(m1-m2); s.sh = Bez(a, (yi, z1+m1*(yi-y1)), (y1, z1))       # tangent to deck and side
        s.fl = Bez(lerp(F, C, df), F, lerp(F, S, df)); s.F, s.C = F, C
        k = min(KEEL(x)/s.w, .85); g = 1-k
        B = [(1, 0), (1-.30*g, .335), (1-.68*g, .73), (k+.04*g, .985), (k*.55, 1), (0, 1)]
        s.B = [(y*s.w, s.zc-v*(s.zc-s.zb)) for y, v in B]

    def deck(s, y): return s.zt-s.cr*(y/s.ys)**2
    def low(s, t): return _bspline(s.B, t)

    def z_at(s, y):
        y = abs(y); ln = lambda p, q: p[1]+(q[1]-p[1])*(y-p[0])/(q[0]-p[0])
        if y <= s.sh.c[0]: return s.deck(y)
        if y < s.sh.a[0]: return s.sh.at(s.sh.t_of(y))[1]
        if y <= s.fl.c[0]: return ln(s.sh.a, s.fl.c)
        if y < s.fl.a[0]: return s.fl.at(s.fl.t_of(y))[1]
        return ln(s.fl.a, s.C)


def ss(a, b, x): u = min(max((x-a)/(b-a), 0), 1); return u*u*u*(u*(6*u-15)+10)


def _shear(x, y, z, s):
    """nose edge bows back a little at its corners; the nozzle's top edge sits 0.12 forward of the bottom edge"""
    d = .07*(abs(y)/W_(0))**2.5*(1-ss(0, .9, x)) if x < .9 else 0
    if x > 13.5: d -= .12*ss(13.5, 15.5, x)*min(max((z-s.zc)/(s.zt-s.zc), 0), 1.0)
    return x+d


def _proud(x): return LIP_PROUD*ss(7.0, XL, x)*(1-ss(XL+.15, XL+1.3, x))


def trough_depth(x): return (L.INLET['depth_at_lip']+.08)*ss(XS+.1, 7.1, x)


def _roll(x, a):
    """how far the rounded collar of the inlet lies below the skin; a = 0 at its outer edge, 1 at the opening"""
    D = trough_depth(x); b = min(max((XL+LIP_L-x)/LIP_L, 0), 1)
    return LIP_R*(1-math.exp(-D/LIP_R*1.2))*(1-math.sqrt(max(1-(a*b)**2, 0)))


def ring(x, frame=True):
    """left half from keel center to crown center, then mirrored: N points (model axes). frame: with the inlet's rounded collar"""
    s = Sec(x); H = [s.low(1-i/KL) for i in range(KL)]; at = lambda y: (y, s.z_at(y)); yi = MOUTH(x); yo = yi+ROLL(x)
    H += [s.C]+[s.fl.at(i/(KE-1)) for i in range(KE)]                              # chine, flare fillet
    y0, y1 = s.fl.c[0], s.sh.a[0]; H += [at(y0+(y1-y0)*i/KF) for i in range(1, KF)]    # side facet
    t1 = min(1, s.sh.t_of(yo+.035)) if s.sh.c[0] < yo+.035 else 1; H += [s.sh.at(t1*i/KS) for i in range(KS+1)]     # shoulder
    a, b = H[-1][0], yo; H += [at(a+(b-a)*i/KD) for i in range(1, KD)]
    P = _proud(x) if frame else 0; lift = lambda y: P*(1-min(abs(y)/(yo+.03), 1)**4)
    for i in range(KR+1):                                                          # rounded collar
        u = math.sin(i/KR*math.pi/2); y = yo+(yi-yo)*u; H.append((y, s.z_at(y)+lift(y)-(_roll(x, u) if frame else 0)))
    q = ss(5.0, 5.7, x)*(1-ss(8.6, 10.2, x))
    for i in range(1, KI+1):                                                       # crown columns: even, or bunched at the trough wall
        a = 1-i/KI; y = yi*((1-q)*a+q*math.sin(a*math.pi/2)**.62)
        H.append((y, s.z_at(y)+lift(y)-(_roll(x, 1) if frame and x >= XL-1e-6 else 0)))
    pts = [(y, z) for y, z in H]+[(-y, z) for y, z in H[-2:0:-1]]
    return [Vector((L.X(_shear(x, y, z, s)), y, z)) for y, z in pts]


def stations():
    out = [0, .03, .08, .16, .28, .42, .58, .76, .95, 1.15, 1.38, 1.62, 1.88, 2.16, 2.46, 2.78, 3.12, 3.46, 3.80, 4.14, 4.46, 4.76, 5.04]
    out += [5.04+(XL-5.04)*i/25 for i in range(1, 24)]
    out += [XL-d for d in (.17, .125, .085, .05, .025, .008, 0)]+[XL+LIP_L*u for u in (.12, .32, .62, 1)]+[XL+d for d in (.25, .33, .42, .58, .78, 1.02)]
    x = out[-1]; m = 17; out += [x+(13.4-x)*i/m for i in range(1, m+1)]
    out += [13.4+(15.38-13.4)*i/11 for i in range(1, 12)]+[15.46, 15.5]
    return out


def skin(frame=False):
    """Closed outer body: nose cap to a flat cap at the nozzle lip, no inlet, no nozzle pocket. For wells, doors, feet."""
    b = R.new(); R.loft(b, [ring(x, frame) for x in stations()], sharp=(I_CH, N-I_CH), seam=(0, I_CH, N-I_CH)); return b


# ------------------------------------------------------------------ inlet
def trough(x, base):
    """the 2*KI+1 points from the left inner rim over the floor to the right one. base = crown points of the ring (left -> right)"""
    D = trough_depth(x); m = 1.0+1.3*ss(XS, XS+1.5, x); out = []; dr = _roll(x, 1); P = _proud(x); yo = MOUTH(x)+ROLL(x)
    for i, p in enumerate(base):
        f = math.cos((i/(2*KI)-.5)*math.pi)**(2/m) if 0 < i < 2*KI else 0
        z = p.z+(dr if x >= XL-1e-6 else 0)-P*(1-min(abs(p.y)/(yo+.03), 1)**4)         # the plain crown
        top = p.z if x >= XL-1e-6 or i in (0, 2*KI) else p.z-dr; out.append(Vector((p.x, p.y, top+(z-D-top)*f)))
    return out


def duct_rows(base, floor0):
    """rows of closed loops behind the mouth: U part (rim, floor, rim) + roof (right -> left, without the rims).
    base = nose line of the lip (LIP_R below the crown), floor0 = trough points there."""
    rows = []; W = base[0].y; n = 2*KI; lp = []              # (aft of the lip, roof drop, floor drop, half width)
    for k in range(1, 6): a = math.pi/2*k/5; lp.append((LIP_L*.9*(1-math.cos(a)), (LIP_T-LIP_R)*math.sin(a), .008*k/5, W))
    lp += [(.18, LIP_T-LIP_R+.02, .02, W), (.40, .15, .10, W*.98), (.70, .29, .30, W*.93),
           (1.05, .55, .62, W*.86), (1.45, .87, .86, W*.80), (1.85, 1.07, .99, W*.78)]
    for dx, drop, dz, w in lp:
        U = []; T = []
        for i, p in enumerate(base):
            y = p.y*w/W; zt = p.z-drop; zf = floor0[KI].z-dz; f = math.cos((i/n-.5)*math.pi)**(2/2.3) if 0 < i < n else 0
            U.append(Vector((p.x-dx, y, zt+(zf-zt)*f))); T.append(Vector((p.x-dx, y, zt)))
        rows.append(U+T[-2:0:-1])
    return rows


def _cup(loops, name, mat, g0=.024, g1=.010):
    """dark liner: closed double-walled cup standing just inside a pocket; loops run from the mouth to the bottom"""
    def shrink(l, g):                                        # scale about the loop's middle: no crossing where points bunch at the corners
        ys, zs = [p.y for p in l], [p.z for p in l]; my, mz = (max(ys)+min(ys))/2, (max(zs)+min(zs))/2
        ky, kz = 1-2*g/(max(ys)-min(ys)), 1-2*g/(max(zs)-min(zs)); return [Vector((p.x, my+(p.y-my)*ky, mz+(p.z-mz)*kz)) for p in l]
    inner = [shrink(l, g0) for l in loops]; outer = [shrink(l, g1) for l in loops]
    dx = (loops[-1][0].x-loops[-2][0].x); dx /= abs(dx)
    outer[-1] = [p-Vector((dx*.004, 0, 0)) for p in outer[-1]]; inner[-1] = [p-Vector((dx*.012, 0, 0)) for p in inner[-1]]
    b = R.new(); R.loft(b, outer[::-1]+inner, cap0='flat', cap1='flat'); return R.make_object(name, b, mat, sharp_deg=50)


# ------------------------------------------------------------------ nozzle
def nozzle_loops(last):
    """low wide trapezoid slot above the chine line: the section's upper part inside a lip 35 mm thick, then the tunnel forward.
    The chine runs past the slot's lower corners as two small points, as on the real aircraft."""
    zs = [p.z for p in last]; zc, zt = last[I_CH].z, max(zs); z0, z1 = zc+.004, zt-.034; w = last[I_CH].y; lip = []
    A, B = last[I_CH+KE], last[I_CH+KE+KF]; line = lambda z: A.y+(B.y-A.y)*(z-A.z)/(B.z-A.z); wl = line(zc)     # side facet run down to the floor
    for i, p in enumerate(last):
        a = abs(p.y); sy = 1 if p.y >= 0 else -1
        if I_CH <= i <= N-I_CH: v = (p.z-zc)/(zt-zc); q = Vector((p.x, sy*min(a, line(p.z))*(1-.035/wl), z0+(z1-z0)*v))
        else: q = Vector((p.x, p.y/w*(wl-.035), z0-.012*(1-(a/w)**4)))
        lip.append(q)
    c = (z0+z1)/2; rows = [lip]
    for d, sy, sz in ((.015, 1, 1), (.30, 1, 1), (.65, 1, 1), (1.0, 1, 1)):
        rows.append([Vector((p.x+d, p.y*sy, c+(p.z-c)*sz)) for p in lip])
    return rows


# ------------------------------------------------------------------ body
def body_bm(cutters=()):
    xs = stations(); b = R.new(); rings = [ring(x) for x in xs]; i1 = min(range(len(xs)), key=lambda i: abs(xs[i]-XL))
    i0 = max(i for i, x in enumerate(xs) if x <= XS); crown = lambda r: r[I_RIM:I_RIM+2*KI+1]
    for i in range(i0+1, i1): rings[i][I_RIM:I_RIM+2*KI+1] = trough(xs[i], crown(rings[i]))
    base = crown(rings[i1]); floor0 = trough(XL, base)
    lf = R.loft(b, rings, sharp=(I_CH, N-I_CH), seam=(0, I_CH, N-I_CH), cap1='open')
    b.faces.ensure_lookup_table(); V = lf.rings
    # open the mouth: the faces that climb from the last trough ring to the lip row are replaced by floor + duct
    for j in range(I_RIM, I_RIM+2*KI):
        f = b.faces.get((V[i1-1][j], V[i1-1][j+1], V[i1][j+1], V[i1][j])); b.faces.remove(f)
    F = []; lipv = V[i1][I_RIM:I_RIM+2*KI+1]; pre = V[i1-1][I_RIM:I_RIM+2*KI+1]
    fl = [lipv[0]]+[b.verts.new(p) for p in floor0[1:-1]]+[lipv[-1]]
    for j in range(2*KI): R._face(b, (pre[j], pre[j+1], fl[j+1], fl[j]), F)
    loop = fl+lipv[-2:0:-1]; rows = duct_rows(base, floor0)
    prev = loop
    for r in rows:
        cur = [b.verts.new(p) for p in r]; n = len(cur)
        for j in range(n): R._face(b, (prev[j], prev[(j+1) % n], cur[(j+1) % n], cur[j]), F)
        prev = cur
    R._face(b, prev, F)
    for e in [e for e in b.edges if not e.link_faces]: b.edges.remove(e)
    # nozzle
    nz = nozzle_loops(rings[-1]); prev = V[-1]; prevs = [prev]
    for r in nz:
        cur = [b.verts.new(p) for p in r]
        for j in range(N): R._face(b, (prev[j], prev[(j+1) % N], cur[(j+1) % N], cur[j]), F)
        prev = cur; prevs.append(cur)
    R._face(b, prev, F)
    for q in prevs[:2]:
        for j in range(N): R._flag(b, q[j], q[(j+1) % N], True, True)
    R.fix_outward(b)
    for c in cutters: c(b)
    return b, rows, nz


# ------------------------------------------------------------------ small parts
def _blade(b, x, z0, h, chord, tip, rake, t=.018, y=0, up=1):
    """swept antenna blade standing on the skin (z0 already buried)"""
    foil = [(0, 0), (.12, .7), (.35, 1), (.7, .75), (1, .08), (1, -.08), (.7, -.75), (.35, -1), (.12, -.7)]
    rg = lambda z, xo, c, k: [Vector((L.X(x+xo+f*c), y+v*t*k/2, z)) for f, v in foil]
    R.loft(b, [rg(z0, 0, chord, 1), rg(z0+up*h*.96, rake*.96, tip, .8), rg(z0+up*h, rake+tip*.05, tip*.88, .4)], sharp=(0,))


def small_parts(mat):
    out = []
    tz = lambda x: Sec(x).zt; bz = lambda x: Sec(x).zb
    # probes: three in the chisel edge
    b = R.new()
    for y in (-.30, 0, .30):
        x0 = L.X(.07*(abs(y)/W_(0))**2.5)
        R.revolve(b, [(-.16, 0), (-.15, .016), (.02, .022), (.05, .017), (.17, .0125), (.262, .0115), (.30, .0)], 12, (x0, y, -.004), (1, 0, 0))
    out.append(R.make_object('mq25_fuselage_probes', b, mat, sharp_deg=40))
    # sensor ball: painted collar + dark ball
    T = L.TURRET; b = R.new(); X0 = L.X(T['x_ref']); zs = bz(T['x_ref']); r = T['dia']/2; zc = zs+.065
    R.revolve(b, [(-.10, .0), (-.10, r+.030), (-.012, r+.030), (-.002, r+.018), (-.002, 0)], 40, (X0, 0, zs+.02), (.19, 0, -1))
    out.append(R.make_object('mq25_fuselage_turret_collar', b, mat, sharp_deg=35))
    b = R.new(); R.revolve(b, [(-r*math.cos(math.pi*i/14), r*math.sin(math.pi*i/14)) for i in range(15)], 32, (X0, 0, zc), (0, 1, 0))
    out.append(R.make_object('mq25_fuselage_turret_dark', b, mat, sharp_deg=60))
    # flush slot on the upper nose: a dark crescent under a low brow
    S = L.NOSE_SLOT; xs = S['x_ref']+.22; hw = S['width']/2+.03; b = R.new(); d = R.new(); n = 16; br, dk = [], []
    for i in range(n+1):
        y = -hw+2*hw*i/n; k = max(1-(y/hw)**2, 0); h = .004+.056*k**.8
        P = lambda dx, up: Vector((L.X(xs+dx), y, Sec(xs+dx).z_at(y)+up))
        f = .06*(1-k)                                        # brow curves aft toward its ends
        br.append([P(.30, -.03), P(.05+f, -.03), P(.005+f, h-.010*k), P(.012+f, h), P(.10+f, h*.8), P(.30, -.002)])
        dk.append([P(.035+f, -.02), P(-.004+f, -.02), P(-.004+f, .003), P(.035+f, h-.008*k+.002)])
    R.loft(b, br); R.loft(d, dk)
    out.append(R.make_object('mq25_fuselage_noseslot', b, mat, sharp_deg=35)); out.append(R.make_object('mq25_fuselage_noseslot_dark', d, mat, sharp_deg=35))
    # top blade, mushroom, belly blades
    b = R.new(); TOP = 1.622                                 # nothing above Z 1.63 (C06)
    _blade(b, 11.60, tz(11.67)-.04, TOP-tz(11.75)+.04, .20, .13, .12, .022)
    x = 12.52; z = tz(x)-.05; h = TOP-z                      # disc antenna on a swept faired stalk (owner 10: 0.46 m disc)
    foil = [(0, 0), (.10, .62), (.30, 1), (.65, .8), (1, .1), (1, -.1), (.65, -.8), (.30, -1), (.10, -.62)]
    st = lambda u, c, t, xo: [Vector((L.X(x+xo+(f-.5)*c), v*t/2, z+h*u)) for f, v in foil]
    R.loft(b, [st(0, .34, .11, -.09), st(.35, .24, .085, -.045), st(.65, .20, .08, -.01), st(.87, .25, .12, 0)], sharp=(0,))
    R.revolve(b, [(h*.84, 0), (h*.86, .12), (h*.92, .215), (h*.955, .23), (h*.985, .222), (h, .19), (h, 0)], 32, (L.X(x), 0, z), (0, 0, 1))
    # belly: one large blade, a small one behind it, one by the wing trailing edge, the small tail one (owner 10, 11)
    _blade(b, 11.70, bz(11.78)+.04, .35, .19, .12, .15, .024, up=-1); _blade(b, 12.52, bz(12.56)+.03, .16, .10, .06, .07, .018, up=-1)
    _blade(b, 9.93, bz(9.97)+.03, .25, .14, .09, .09, .020, up=-1); _blade(b, 14.22, bz(14.26)+.05, .16, .09, .06, .07, .018, y=-.33, up=-1)
    R.revolve(b, [(-.05, 0), (-.05, .075), (.10, .075), (.135, .055), (.15, 0)], 16, (L.X(5.2), 0, bz(5.2)), (0, 0, -1))
    for y in (-.27, .03):                                    # two flush grilles on the aft deck (owner 10, 15): plates 3 mm proud
        for k in range(3):
            y0 = y+.085*k; q = [(14.26, y0), (14.72, y0), (14.72, y0+.055), (14.26, y0+.055)]; P = []
            for up in (-.02, .003): P.append([Vector((L.X(_shear(a, c, Sec(a).z_at(c), Sec(a))), c, Sec(a).z_at(c)+up)) for a, c in [(q[0][0]+(q[1][0]-q[0][0])*i/6, q[0][1]) for i in range(7)]+[(q[1][0]-(q[1][0]-q[0][0])*i/6, q[2][1]) for i in range(7)]])
            R.loft(b, P)
    out.append(R.make_object('mq25_fuselage_antennas_dark', b, mat, sharp_deg=40))
    return out


def build(mat, ctx=None):
    ctx = dict(ctx or {}); import part_hook; ctx['body_cutters'] = [*ctx.get('body_cutters', ()), part_hook.cut_bay]      # R5: the hook bay is always cut, after the gear wells
    b, duct, nz = body_bm(ctx['body_cutters'])
    out = [R.make_object('mq25_fuselage_body', b, mat, sharp_deg=32)]
    if ctx.get('body_cutters'):                              # without the skin's flat tail cap: its normal must not reach the nozzle lip
        s = skin(True); bmesh.ops.delete(s, geom=[f for f in s.faces if f.normal.x < -.9 and f.calc_center_median().x < L.TAIL_X+.25], context='FACES_ONLY')
        R.normals_from(out[0], s); s.free()
    out.append(_cup(duct[5:], 'mq25_fuselage_duct_dark', mat, .012, .004)); out.append(_cup(nz[1:], 'mq25_fuselage_nozzle_dark', mat, .011, .004))
    return out+small_parts(mat)


# ------------------------------------------------------------------ self test cutter + main
TEST_OUTLINE = [(L.X(2.2), .22, 0), (L.X(2.2), -.22, 0), (L.X(3.4), -.22, 0), (L.X(3.4), .22, 0)]


def test_cutter(bm): R.cut_well(bm, TEST_OUTLINE, (0, 0, -1), .35)


def main():
    A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d
    out = opt('--out'); os.makedirs(out, exist_ok=True); R.clear_scene(); mat = R.material('Airframe'); ctx = {}
    if '--selftest' in A:
        ctx['body_cutters'] = [test_cutter]; s = skin(); d, h = R.cut_door(s, TEST_OUTLINE, (0, 0, -1), .02, .004, hinge_edge=3)
        o = R.make_object('mq25_fuselage_testdoor', d, mat, pivot=h.matrix(), sharp_deg=40); s.free()
        o.matrix_basis = o.matrix_basis @ R.Matrix.Rotation(math.radians(80), 4, 'Y'); print('test door', h)
    build(mat, ctx)
    if '--preview' in A:                                     # gray body, dark liners: for looking only (render without --clay)
        dk = R.material('preview_dark', (.012, .012, .014), .9); mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.27, .30, .33, 1)
        for o in bpy.data.objects:
            if '_dark' in o.name: o.data.materials.clear(); o.data.materials.append(dk)
    for f in filter(None, opt('--with', '').split(',')): __import__('part_'+f).build(mat, {})
    R.check_scene(budget=L.BUDGET['fuselage'] if '--with' not in A else None, raises='--force' not in A)
    o = bpy.data.objects['mq25_fuselage_body']; v = [p.co for p in o.data.vertices]
    print('body X %.3f..%.3f  y %.3f..%.3f  Z %.3f..%.3f' % tuple(f(p[k] for p in v) for k in range(3) for f in (min, max)))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), ('selftest' if ctx else 'fuselage')+'.blend'))


if __name__ == '__main__': main()
