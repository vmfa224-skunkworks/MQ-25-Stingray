# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, family wing_tail: both wings (root fairing, fold knuckle, flaps, ailerons) and both V-tail panels.
CS version (NOTES-control-surfaces.md): moving flaps (arguments 9 / 10), ailerons (11 / 12) and spoilers (21) on the outer panels; replaces part_wing_tail.py.
blender -b -P part_wing_tail_cs.py -- --out DIR [--check] [--with fuselage,gear,store]   -> DIR/wing_tail.blend + check_scene; --check: sweeps and light test
Every rib is a ring at constant y (streamwise). The root fairings are a smooth union of the panel with the REAL body skin,
read by ray casts, so they fit whichever fuselage is present: ctx['body_skin'] (bmesh) or part_fuselage.skin()."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from math import sin, cos, pi, sqrt
from mathutils import Vector, Matrix
import rlib as R, layout_cs as L

TE_WING, TE_FIN = 0.008, 0.006          # trailing-edge thickness, m
GAP, SIDE_GAP, NOSE = 0.007, 0.0035, 0.80   # slot at the skin, half of the side slot, nose radius / half thickness
N_WING, N_FIN = 24, 18                  # points per airfoil side
KNUCKLE = dict(y=4.42, inb=0.52, out=0.58, h=0.130, fwd=0.010)   # crown y, half widths in / out, height, bulge ahead of the LE (photos: LE almost straight)
FOLD_Y = 4.42                           # |y| of the fold line: camera fit of five photos (4.41 +-0.02); on the crest of the knuckle
GROOVE = dict(y=FOLD_Y, w=0.006, d=0.008)   # the fold line itself, a thin groove
WING_FOLD_ARG = 8                       # THE place to change the draw argument of the wing fold (0 = spread, 1 = folded)
FOLD_PIVOT = dict(L='mq25_wing_tail_fold_L', R='mq25_wing_tail_fold_R')     # what rides on the outer panels is parented to these
FOLD_OUTER = dict(L='mq25_wing_tail_outerL', R='mq25_wing_tail_outerR')     # the panels; the wingtips are on them
# Hinge and angle: camera fit of five photos with folded wings (NOTES-wing_tail.md). The hinge lines of both wings are turned the SAME way
# (nose end to the right), so the left panel swings aft and the right one forward: they cross one behind the other.
FOLD = dict(X=-1.0, yaw=-4.65, deg=158.6, lift=.002, pocket={-1: .050, 1: .165}, rim=.020)   # pocket: depth of the open ends, inner part / outer panel
FIN_SLOPE = 0.334                       # 18.5 deg: least-squares of layout's four fin corners with the tip fixed
RUD_Y = (1.86, 4.58)
WING_THIN, FIN_THIN = 0.18, 0.35       # extra t/c taper root -> tip: the photos show almost flat tips (dvids_9641126)
smooth = lambda u: (lambda t: t*t*(3-2*t))(min(max(u, 0.0), 1.0))


# ------------------------------------------------------------------ the body, as a height field
class Body:
    def __init__(s, bm): s.t = R.bvh(bm); s.c = {}

    def top(s, x, y): h = s.t.ray_cast(Vector((x, y, 6)), Vector((0, 0, -1)))[0]; return h.z if h else None

    def bot(s, x, y): h = s.t.ray_cast(Vector((x, y, -6)), Vector((0, 0, 1)))[0]; return h.z if h else None

    def edge(s, x):
        """(half width, chine z, top slope, bottom slope) at station x"""
        k = round(x, 4)
        if k not in s.c:
            a, b = .3, 3.2
            for _ in range(22):
                m = (a+b)/2
                if s.top(x, m) is None: b = m
                else: a = m
            q = a-.004; zt, zb = s.top(x, q), s.bot(x, q)
            s.c[k] = (a, (zt+zb)/2, (s.top(x, q-.18)-zt)/.18, (zb-s.bot(x, q-.18))/.18)
        return s.c[k]

    def up(s, x, y):
        w, z, mt, _ = s.edge(x)
        return z-mt*(y-w) if y >= w-.004 else s.top(x, y)

    def lo(s, x, y):
        w, z, _, mb = s.edge(x)
        return z+mb*(y-w) if y >= w-.004 else s.bot(x, y)


def fillet(w, b, k, ret=None, sink=(.4, .55)):
    """Panel height w against body height b (both 'up'): smooth maximum outside, dipping under the skin once it has
    become the body surface, then falling back to the plain panel so nothing shows in a gear well."""
    d = b-w; h = max(k-abs(d), 0)/k; s = max(w, b)+h*h*k/4
    s -= .035*smooth((d-sink[0]*k)/max(sink[1]*k, .05))
    r0, r1 = ret or (max(k, .1), max(1.1*k, .3)); return s+(w-s)*smooth((d-r0)/r1)


# ------------------------------------------------------------------ panels
class Panel:
    """plan(y) -> (LE x, chord, z, foil); fairing: plan-view growth tables against distance outside the chine."""
    def __init__(s, body, plan, le_rows, te_rows, x_le, x_te, k_up, k_lo, foil, bump=None, fade=(.55, 1.15, .60, 1.0), te_drop=.32, te_ease=.12, y0=L.WING_BURY_Y, corner=None, thin=.62, sink=(.4, .55), nose=.22):
        s.b, s.plan, s.foil, s.kup, s.klo, s.bump = body, plan, foil, k_up, k_lo, bump; s.fade = fade; s.drop = te_drop; s.ease = te_ease; s.y0 = y0; s.anchor = None; s.corner = corner; s.thin = thin; s.sink = sink; s.nose = nose
        s.le, s.te = R.table(le_rows, 'pchip'), R.table(te_rows, 'pchip'); s.d0 = min(le_rows[-1][0], te_rows[-1][0])
        s.wle, s.wte = body.edge(x_le)[0], body.edge(x_te)[0]; s.reach = max(k_up*2.2, .5)

    def pt(s, i, n, u, v, yr, y):
        """vertex i of row yr, slid along the span to y: (x, z), fairing included"""
        px, pc, z, _ = s.plan(y); a, b = s.le(y-s.wle)[0], s.te(y-s.wte)[0]; near = y-min(s.wle, s.wte) < 1.25; tf = kf = 1.0; zl = zt = 0.0
        x = px+a-u*(pc+a+b)
        if near:                                            # the edges come down (or up) onto the chine line
            q = max(1-max((y-s.wle)/s.corner, 0), 0)**2 if s.corner else 1-smooth((y-s.wle)/.32); zl = s.off(y, 0, px+a, z)*q
            zt = s.off(y, 1, px-pc-b, z)*s.dq(y)*(yr > s.y0)
            tf = 1-.86*smooth((x-px)/s.thin)                # ahead of and behind the panel chord the fairing dies out
            kf = max((1-smooth((x-px+s.fade[0])/s.fade[1]))*(1-smooth((px-pc-x+s.fade[2])/s.fade[3])), .02)
        zz = z+v*pc*tf+zl*(1-u)**(4 if s.corner else 3)+zt*u**3
        if near and i != n and yr > s.y0:                   # the innermost ring is the plain panel: deep inside the body
            g = min(smooth(u/s.nose), smooth((1-u)/s.ease+.02))
            zz += g*(fillet(zz, s.b.up(x, y), s.kup*kf, None, s.sink)-zz) if i < n else -g*(fillet(-zz, -s.b.lo(x, y), s.klo*kf, (.13, .09))+zz)
        return x, zz

    def ring(s, y, inset=0.0):
        x0, c, z, tc = s.plan(y); f = s.foil(tc, c); n = len(f)//2; out = []
        for i, (u, v) in enumerate(f):
            yy = s.warp(y, i); x, zz = s.pt(i, n, u, v, y, yy)
            if s.bump: dx, dz = s.bump(yy, u, i <= n); x += dx; zz += dz
            out.append(Vector((x, yy, zz)))
        if inset:
            m = len(out); q = []
            for i, p in enumerate(out):
                o = out[m-1-i]; t = out[max(i-1, 0)]-out[min(i+1, m-1)]; nr = Vector((-t.z, 0, t.x)).normalized()
                if i == n: nr = Vector((-1, 0, 0))
                elif nr.dot(o-p) < 0: nr = -nr
                q.append(p+nr*(inset if i == n else min(inset, .33*(o-p).length)))
            out = q
        return out

    def off(s, y, te, x, z):
        """height of the chine above the panel edge; outside the body of a fin it keeps the value it has at the chine"""
        w = s.wte if te else s.wle
        if s.corner and y > w: px, pc, z, _ = s.plan(w); x = px-pc*te
        return s.b.edge(x)[1]-z

    def dq(s, y):
        t = (y-s.wte)/s.drop; return (1-min(max(t, 0), 1))**2 if s.corner else 1-smooth(t)     # fin: the edges reach the chine at an angle, no S-bend

    def warp(s, y, i):
        """Root only: rows of the grid run ALONG the line where the fairing comes out of the body instead of across it.
        Row y0a lies on that line at every chord station, the innermost row and row y1a stay where they are."""
        if not s.anchor or y >= s.y1a or y <= s.y0: return y
        A = s.anchor[i]; return s.y1a-(s.y1a-y)*(s.y1a-A)/(s.y1a-s.y0a) if y >= s.y0a else s.y0+(y-s.y0)*(A-s.y0)/(s.y0a-s.y0)

    def align(s, y0a, y1a, lim):
        x0, c, z, tc = s.plan(y0a); f = s.foil(tc, c); n = len(f)//2; A = []
        def out(i, y):                                      # height of the fairing over the body skin (> 0: visible)
            x, zz = s.pt(i, n, *f[i], y0a, y); w = s.b.edge(x)[0]
            if y >= w or i == n: return y-w
            return zz-s.b.up(x, y) if i < n else s.b.lo(x, y)-zz
        for i in range(len(f)):
            y = lim[1]
            while y > lim[0] and out(i, y) > 0: y -= .006
            lo, hi = y, y+.006
            for _ in range(18):
                m = (lo+hi)/2
                if out(i, m) > 0: hi = m
                else: lo = m
            A.append(min(max(lo, lim[0]), lim[1]))
        A[0] = A[-1] = min(A[0], A[-1]); s.anchor, s.y0a, s.y1a = A, y0a, y1a

    def half(s, y, x):
        """(mid z, half thickness) of the section at station x"""
        r = s.ring(y); n = len(r)//2

        def at(ch):
            for a, b in zip(ch, ch[1:]):
                if (a.x-x)*(b.x-x) <= 0: return a.z+(b.z-a.z)*(x-a.x)/((b.x-a.x) or 1)
        u, l = at(r[:n+1]), at(r[n:]); return (u+l)/2, (u-l)/2


def cove(w, h0, h1, y0, y1):
    """Turn the flat front wall of a slot into a round cove, the same ellipse as the nose of the surface in it."""
    aft = Vector((h1.y-h0.y, -(h1.x-h0.x), 0)).normalized(); aft = aft if aft.x < 0 else -aft
    w.normal_update()
    fr = [f for f in w.faces if f.normal.dot(aft) > .999 and all(abs((v.co-h0).dot(aft)) < 3e-4 and y0-1e-3 < v.co.y < y1+1e-3 for v in f.verts)]
    if len(fr) != 1: raise R.RlibError(f'cove: {len(fr)} front walls')
    V = list(fr[0].verts); lo, hi = min(v.co.y for v in V), max(v.co.y for v in V); mid = []
    for q in (lo, hi):
        e = [v.co.z for v in V if abs(v.co.y-q) < 1e-4]; mid.append((min(e)+max(e))/2)
    mz = lambda y: mid[0]+(mid[1]-mid[0])*(y-lo)/(hi-lo)
    U, D = (sorted((v for v in V if (v.co.z > mz(v.co.y)) == up), key=lambda v: v.co.y) for up in (True, False))
    w.faces.remove(fr[0]); G = []; seg = 8; sp = lambda v: v.co.y; F = []
    for v in U:
        a = v.co; b = R._on_chain(D, a.y, sp); m, h = (a+b)/2, (a-b)/2; r = h.length*NOSE
        G.append([v]+[w.verts.new(m+h*cos(pi*k/seg)+Vector((r*sin(pi*k/seg), 0, 0))) for k in range(1, seg)])
    for A, B in zip(G, G[1:]):
        for k in range(seg-1): R._face(w, (A[k], A[k+1], B[k+1], B[k]), F)
    last = [g[-1] for g in G]; i = j = 0
    while i < len(last)-1 or j < len(D)-1:
        if i < len(last)-1 and j < len(D)-1 and abs(sp(last[i+1])-sp(D[j+1])) < 1e-3:
            R._face(w, (last[i], D[j], D[j+1], last[i+1]), F); i += 1; j += 1
        elif j == len(D)-1 or (i < len(last)-1 and sp(last[i+1]) <= sp(D[j+1])): R._face(w, (last[i], D[j], last[i+1]), F); i += 1
        else: R._face(w, (last[i], D[j], D[j+1]), F); j += 1
    for g, d in ((G[0], D[0]), (G[-1], D[-1])):
        f0 = R._face_n(w, g+[d]); e = w.edges.get((g[0], d)); o = [f for f in e.link_faces if f is not f0]
        for a, b in zip(g, g[1:]+[d]): R._flag(w, a, b, True, True)
        if o: e.smooth = True; R.bmesh.utils.face_join([f0, o[0]])
    for ch in (U, D):
        for a, b in zip(ch, ch[1:]): R._flag(w, a, b, True, True)
    R.fix_outward(w)


def slots(w, pan, hx, spans, surfaces):
    """spans: slots cut into the panel w; surfaces: the solids that lie in them. hx(y) = X of the cut line."""
    src = w.copy(); out = []
    for y0, y1 in surfaces:
        c = src.copy(); P = [Vector((hx(y), y, pan.half(y, hx(y))[0])) for y in (y0, y1)]
        s, h = R.cut_control(c, y0, y1, *P, gap=GAP, side_gap=SIDE_GAP, nose=NOSE); c.free(); out.append((s, h))
    for y0, y1 in spans:
        y0, y1 = y0-SIDE_GAP, y1+SIDE_GAP; P = [Vector((hx(y)+GAP, y, pan.half(y, hx(y)+GAP)[0])) for y in (y0, y1)]
        s, _ = R.cut_control(w, y0, y1, *P, gap=0, side_gap=0, nose=0); s.free(); cove(w, *P, y0, y1)
    src.free(); return out


def tip_rings(pan, y, r=0.006):
    """Square tip with a tiny radius on the rim, so that the edge catches light."""
    A = pan.ring(y-r); B = pan.ring(y, inset=r*.8); return [A, B]


# ------------------------------------------------------------------ wing
def bump(y, u, upper):
    d = (y-KNUCKLE['y'])/(KNUCKLE['out'] if y > KNUCKLE['y'] else KNUCKLE['inb'])
    if abs(d) >= 1: return 0.0, 0.0
    g = .5+.5*cos(pi*d); dx = KNUCKLE['fwd']*g*max(1-abs(u)/.14, 0)**2
    if not upper or u <= 0: return dx, 0.0
    return dx, KNUCKLE['h']*g*smooth(u/.30)*(1-smooth((u-.42)/.58))     # one soft arch from the LE to the TE, no flat top, no corners


def wing_at(y):
    x, c, z, tc = L.wing_at(y); return x, c, z, tc*(1-WING_THIN*min(max((y-4.5)/6.95, 0), 1))


def wing(body):
    foil = lambda tc, c: R.supercritical(tc, .014, N_WING, TE_WING/c, xt=.38, le=1.05)
    le = [(.50, 0), (.34, .025), (.20, .10), (.10, .23), (.03, .42), (-.04, .70), (-.15, 1.10), (-.35, 1.45), (-.7, 1.6)]
    te = [(.45, 0), (.32, .004), (.20, .03), (.10, .10), (.03, .20), (-.04, .42), (-.15, .80), (-.35, 1.15), (-.7, 1.3)]
    p = Panel(body, wing_at, le, te, L.WING_ROOT['le_X'], L.WING_ROOT['le_X']-L.WING_ROOT['chord'], .30, .16, foil, bump)
    g, w, d = GROOVE['y'], GROOVE['w']/2, GROOVE['d']; k = KNUCKLE; e = p.wle; p.align(e-.12, 2.40, (1.62, 2.3))
    ys = [L.WING_BURY_Y, e-.43, e-.36, e-.29, e-.23, e-.17, e-.12, e-.075, e-.035, e, e+.035, e+.075, e+.12, e+.175, e+.24, e+.31, e+.39, e+.48, 2.75, 3.1, 3.5]
    ys += [3.80, 3.90, 3.97, 4.04, 4.11, 4.17, 4.23, 4.31, 4.36, 4.42, 4.48, 4.54, 4.60, 4.67, 4.74, 4.81, 4.89, 5.00, 5.35, 6.2, 7.0, 7.9, 8.8, 9.6, 10.4, 11.0, 11.25]
    st = [(y, 0) for y in ys if (y > L.WING_BURY_Y+.01 or y == L.WING_BURY_Y) and abs(y-g) > .02]+[(g-w, 0), (g-w+.0005, d), (g+w-.0005, d), (g+w, 0)]; st.sort()
    rings = [p.ring(y, i) for y, i in st]+tip_rings(p, L.HALF_SPAN); i0 = [y for y, _ in st].index(g-w)
    hx = lambda y: L.wing_at(y)[0]-L.HINGE_CHORD*L.wing_at(y)[1]
    b = R.new(); R.loft(b, rings, sharp=(0, -1), seam=(0, N_WING), sharp_rings=(i0, i0+1, i0+2, i0+3), cap0='flat', cap1='flat'); skin = b; hinges = []; parts = []
    # the wing is cut in the floor of the groove: the inner part keeps the floor, the outer panel starts at its far edge
    cut = p.ring(g+w-.0007, d); hz = max(v.z for v in p.ring(g))+FOLD['lift']
    for k in (-1, 1):
        rim = pocket(cut if k < 0 else rings[i0+2]); floor = pocket(p.ring(g+k*(FOLD['pocket'][k]+w), d)); b = R.new()
        if k < 0: R.loft(b, rings[:i0+2]+[cut, rim, floor], sharp=(0, -1), seam=(0, N_WING), sharp_rings=(i0, i0+1, i0+2, i0+3), cap0='flat', cap1='flat')
        else: R.loft(b, [floor, rim]+rings[i0+2:], sharp=(0, -1), seam=(0, N_WING), sharp_rings=(1, 2, 3), cap0='flat', cap1='flat')
        if k > 0: moving = spoilers(b, p)+flaperons(b, p, hx)            # closed solids of their own, not joined
        fittings(b, p, g, k, hz); parts.append(b)
        for v in b.verts:                                   # nothing of the joint may show through the skin
            if abs(v.co.y-g) > .25 or min(abs(v.co.y-y) for y, _ in st) < 1e-4: continue
            u, l = halves(p.ring(v.co.y))(v.co.x)
            if u is not None and l is not None and not l-1e-4 <= v.co.z <= u+1e-4: raise R.RlibError(f'fold joint: {tuple(v.co)} stands out of the skin {l:.4f}..{u:.4f}')
    hinges += [(n, h) for n, _, h in moving]; return parts, skin, hinges, Vector((FOLD['X'], g, hz)), moving


def halves(ring):
    """x -> (upper z, lower z) of an airfoil ring"""
    n = len(ring)//2
    def f(x):
        o = []
        for ch in (ring[:n+1], ring[n:]):
            o.append(next((a.z+(b.z-a.z)*(x-a.x)/((b.x-a.x) or 1) for a, b in zip(ch, ch[1:]) if (a.x-x)*(b.x-x) <= 0), None))
        return o
    return f


def pocket(ring):
    """airfoil ring -> the inside of the wall there: rim of the pocket at the cut, and its floor deeper in (the knuckle falls away outboard)"""
    f = halves(ring); n = len(ring)//2; a, b = ring[n].x-.035, ring[0].x+.10; x0, x1 = ring[n].x, ring[0].x; rim = []
    for i, p in enumerate(ring):
        x = a+(b-a)*(p.x-x0)/(x1-x0); u, l = f(x); m, h = (u+l)/2, (u-l)/2; q = h-min(FOLD['rim'], .45*h)
        t = abs(p.x-x0)/abs(x1-x0); q *= min(1, (max(t, 0)/.02)**.5)
        rim.append(Vector((x, p.y, m+(q if i < n else -q if i > n else 0))))
    return rim


def fittings(b, p, g, k, hz):
    """fold joint, simply. Outer panel: stiffeners on the floor of its pocket and three hinge lugs. Inner part: stiffeners, and the open truss that stands
    out of the end rib; spread, the truss lies inside the panel's pocket, and it stays nearer to the hinge line than the panel's lower skin"""
    q0 = halves(p.ring(g+k*FOLD['pocket'][k])); q1 = halves(p.ring(g)); f = lambda x: (min(q0(x)[0], q1(x)[0]), max(q0(x)[1], q1(x)[1])); x0, c, _, _ = L.wing_at(g); D = FOLD['pocket'][k]; y0 = g+k*(D+.004); y1 = y0-k*.040
    def solid(A, B):
        A, B = ([b.verts.new(q) for q in Q] for Q in (A, B)); n = len(A); F = [b.faces.new(A), b.faces.new(B[::-1])]
        for i in range(n): F.append(b.faces.new((A[i], B[i], B[(i+1) % n], A[(i+1) % n])))
        R.bmesh.ops.recalc_face_normals(b, faces=F)
        for e in {e for q in F for e in q.edges}: e.smooth = False; e.seam = True
    def plate(x, t, pts): solid(*([(x+s*t/2, y, z) for y, z in pts] for s in (-1, 1)))
    def bar(P, Q, t=.022):
        d = (Q-P).normalized(); u = d.cross(Vector((1, 0, 0)) if abs(d.x) < .7 else Vector((0, 0, 1))).normalized()*t/2; v = d.cross(u)
        solid(*([o+u+v, o+u-v, o-u-v, o-u+v] for o in (P, Q)))
    for i in range(6):                                      # stiffeners
        x = x0-c*(.10+.115*i); u, l = f(x); plate(x, .012, [(y0, l+.025), (y1+k*.012, l+.025), (y1+k*.030, (u+l)/2), (y1+k*.012, u-.025), (y0, u-.025)])
    X = [x0-c*t for t in (.215, .40, .585)]
    if k > 0:
        for x in X:                                         # lugs of the panel, beside the truss frames
            x -= .040; z = min(q1(x)[0], hz)-.014; a = q0(x)[0]-.014; plate(x, .030, [(y0, a-.050), (g+.006, z-.030), (g+.006, z), (y0, a)])
        return
    T, B, O = [], [], []
    for x in X:
        u, l = f(x); t = u-l; T.append(Vector((x, g+.004, min(u, hz)-.050))); B.append(Vector((x, g-.030, l+.036))); O.append(Vector((x, g+min(.12, .5*t), (u+l)/2+.01)))
    for a, q, o in zip(T, B, O): bar(a, o); bar(q, o); bar(a+Vector((0, -.050, 0)), a)
    for i in (0, 1): bar(O[i], O[i+1]); bar(O[i], B[i+1], .016); bar(O[i+1], T[i], .016)


# ------------------------------------------------------------------ V-tail
def fin_at(y):
    (x0, y0, _), (x1, y1, z1) = L.FIN_ROOT_LE, L.FIN_TIP_LE; (a0, b0, _), (a1, b1, _) = L.FIN_ROOT_TE, L.FIN_TIP_TE
    x = x0+(x1-x0)*(y-y0)/(y1-y0); return x, x-(a0+(a1-a0)*(y-b0)/(b1-b0)), z1-(y1-y)*FIN_SLOPE, L.FIN_TC*(1-FIN_THIN*min(max((y-1.7)/3, 0), 1))


def fin(body):
    foil = lambda tc, c: R.supercritical(tc, 0.0, N_FIN, TE_FIN/c, xt=.38, le=.9)
    le = [(.16, 0), (.10, .006), (.05, .02), (.01, .045), (-.03, .08), (-.08, .12), (-.20, .17), (-.45, .20), (-.9, .22)]
    te = [(.3, 0), (-.9, 0)]
    p = Panel(body, fin_at, le, te, L.FIN_ROOT_LE[0], L.FIN_ROOT_TE[0], .07, .10, foil, fade=(.40, .45, -.3, .5), te_drop=.70, te_ease=.34, y0=.86, corner=.80, thin=.34, sink=(.6, 1.0), nose=.30); e = p.wle
    p.align(1.50, e+.24, (.95, 1.72))
    ys = [.86, 1.0, 1.12, 1.21, 1.28, 1.335, 1.38, 1.415, 1.442, 1.464, 1.483, 1.50, 1.510, 1.521, 1.533, 1.547, 1.563, 1.582, 1.604, 1.63]
    ys += [e+.105, e+.145, e+.19, e+.24, e+.30, e+.38, 2.10, 2.32, 2.7, 3.4, 4.1, 4.62]
    b = R.new(); R.loft(b, [p.ring(y) for y in ys]+tip_rings(p, L.FIN_TIP_LE[1], .005), sharp=(0, -1), seam=(0, N_FIN), cap0='flat', cap1='flat')
    skin = b.copy(); hx = lambda y: fin_at(y)[0]-(1-L.RUDDERVATOR_CHORD)*fin_at(y)[1]
    s = slots(b, p, hx, [RUD_Y], [RUD_Y])
    for m, _ in s: R.join(b, m)
    return b, skin, [h for _, h in s]


def melt_normals(o, body_bm, reach=.07, soft=False):
    """Shade the fairing like the body where the two skins meet: vertex normals turn into the body's own as the fairing
    comes down to it, so the line where one solid enters the other is not visible."""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    b = body_bm.copy(); R.sharp_by_angle(b, 30); me = bpy.data.meshes.new('_b'); b.to_mesh(me); b.free(); me.calc_loop_triangles()
    V = [v.co.copy() for v in me.vertices]; N = [n.vector.copy() for n in me.corner_normals]
    T = [(tuple(t.vertices), tuple(t.loops)) for t in me.loop_triangles]; tr = BVHTree.FromPolygons(V, [t[0] for t in T])
    side = [t.normal.z > 0 for t in me.loop_triangles]; part = {k: [i for i, q in enumerate(side) if q == k] for k in (True, False)}; half = {k: BVHTree.FromPolygons(V, [T[i][0] for i in part[k]]) for k in part}
    m = o.data; out = [n.vector.copy() for n in m.corner_normals]; hit = 0
    for f in m.polygons:
        if min(abs(m.vertices[v].co.y) for v in f.vertices) > 3.0: continue
        for li in f.loop_indices:
            q = m.vertices[m.loops[li].vertex_index].co.lerp(f.center, 0 if soft else .002); up = out[li].z > 0; loc, fn, i, d = (half[up] if soft else tr).find_nearest(q, 1.0); i = part[up][i] if soft and loc is not None else i
            if loc is None or not soft and f.normal.dot(fn) < .55: continue
            d = (q-loc).dot(fn); d = max(d, 0)+(q-loc-fn*d).length; w = (1-smooth((d-.004)/reach))*(smooth((abs(out[li].z)-.35)/.5) if soft else 1)
            if w <= 0: continue
            k = poly_3d_calc([V[j] for j in T[i][0]], loc); n = sum((N[l]*c for l, c in zip(T[i][1], k)), Vector()).normalized()
            out[li] = out[li].lerp(n, w).normalized(); hit += 1
    m.normals_split_custom_set(out); m.update(); bpy.data.meshes.remove(me); return hit


def mirror_normals(a, b):
    """b is the mirror image of a (same vertex and face numbers): give it a's normals, mirrored, so both sides shade the same"""
    A, B = a.data, b.data; N = [n.vector.copy() for n in A.corner_normals]; out = [None]*len(B.loops)
    for p, q in zip(A.polygons, B.polygons):
        d = {A.loops[i].vertex_index: N[i] for i in p.loop_indices}
        for i in q.loop_indices: n = d[B.loops[i].vertex_index]; out[i] = Vector((n.x, -n.y, n.z))
    B.normals_split_custom_set(out); B.update()


def body_skin(ctx=None):
    """the closed outer body (bmesh, freed by the caller unless it came in through ctx)"""
    if ctx and ctx.get('body_skin'): return ctx['body_skin']
    import part_fuselage; return part_fuselage.skin()


def build(mat, ctx=None):
    """-> [wingL, wingR, outerL, outerR, spoiler_in/out, flaperon_in/out L R, finL, finR]; the ruddervators are closed shells inside the fins. outer* hang on the
    fold pivots, spoilers and flaperons on their own pivots on them: pose the scene at frame 100 (or call fold_actions(False)) for the spread wing."""
    bm = body_skin(ctx); body = Body(bm); out = []
    for name, f in (('wing', wing), ('fin', fin)):
        b, skin, hinges, *H = f(body); moving = H.pop() if name == 'wing' else []; parts = [(name, b)] if name == 'fin' else [('wing', b[0]), ('outer', b[1])]
        for n, b in parts:
            keep = {e for e in b.edges if not e.smooth}; R.sharp_by_angle(b, 38)
            if name == 'fin':                               # the root fairing is one smooth skin up to the trailing edge, the nose is round all the way out
                for e in b.edges:
                    q = max(abs(v.co.y) for v in e.verts)
                    if e not in keep and (q < 1.80 or q < 4.6 and all(v.co.x > fin_at(abs(v.co.y))[0]-.10 for v in e.verts)): e.smooth = True
            A = R.make_object(f'mq25_wing_tail_{n}L', b, mat, free=False); R.normals_from(A, skin)
            if n != 'outer': melt_normals(A, bm, .11 if name == 'fin' else .07, name == 'fin')
            m = R.mirrored(b); B = R.make_object(f'mq25_wing_tail_{n}R', m, mat); mirror_normals(A, B); out += [A, B]; b.free()
            if n == 'outer':
                for o, s, h in ((A, 'L', H[0]), (B, 'R', Vector((H[0].x, -H[0].y, H[0].z)))): hang(o, s, h)
        for n, b, h in moving:                              # after the outer panels: their fold pivots exist now
            R.sharp_by_angle(b, 38); A = R.make_object(f'mq25_wing_tail_{n}L', b, mat, free=False); R.normals_from(A, skin)
            if n.startswith('flaperon'): nose_normals(A, h)
            m = R.mirrored(b); B = R.make_object(f'mq25_wing_tail_{n}R', m, mat); mirror_normals(A, B); b.free(); out += [A, B]
            for o, s in ((A, 'L'), (B, 'R')): hang_surface(o, n, s, h)
        for h in hinges: print('  hinge', name, h)
        skin.free()
    fold_actions(True)
    if not (ctx and ctx.get('body_skin')): bm.free()
    return out


# ------------------------------------------------------------------ wing fold
def fold_pivots(): return [bpy.data.objects[FOLD_PIVOT[s]] for s in 'LR']


def hang(o, side, h):
    """outer panel -> child of its pivot. mq25_wing_tail_fold_<s>_frame (static: hinge point and direction) > mq25_wing_tail_fold_<s> (turns
    about its own Y, one Euler channel) > the panel, mesh in the pivot's space, no parent-inverse: as in part_gear.py"""
    a = math.radians(FOLD['yaw']); y = Vector((cos(a), sin(a), 0)); z = Vector((0, 0, 1)); x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = h; par = None
    for n, B in (('_frame', M), ('', Matrix())):
        e = bpy.data.objects.new(FOLD_PIVOT[side]+n, None); bpy.context.scene.collection.objects.link(e); e.empty_display_size = .15
        e.rotation_mode = 'XYZ'; e.parent = par; e.matrix_basis = B; par = e
    m = o.data; W = [n.vector.copy() for n in m.corner_normals]; m.transform(M.inverted()); Q = M.to_3x3().inverted()
    m.normals_split_custom_set([(Q @ n).normalized() for n in W]); m.update(); o.parent = par; o.matrix_basis = Matrix(); bpy.context.view_layer.update()


def fold_actions(on):
    """on: (re)key the two pivots, frame = 100 + 100 x argument, 0 = spread. off: take the actions away, wings spread at every frame (for stages
    that pose the aircraft at frame 200 = every argument 1); call with True again before the export. The control surfaces go with it (surface_actions)."""
    surface_actions(on)
    for p, sg in zip(fold_pivots(), (1, -1)):
        nm = f'{WING_FOLD_ARG}_wing_fold_{p.name[-1]}'; p.animation_data_clear(); p.rotation_euler = (0, 0, 0)
        if nm in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[nm])
        if not on: continue
        for f in (0, *range(100, 201, 10)): p.rotation_euler = (0, sg*math.radians(FOLD['deg'])*max(f-100, 0)/100, 0); p.keyframe_insert(data_path='rotation_euler', frame=f)
        ad = p.animation_data; ad.action.name = nm
        if hasattr(ad.action, 'fcurves'): fc = ad.action.fcurves
        else:
            from bpy_extras import anim_utils
            fc = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves
        for c in fc:
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
    bpy.context.scene.frame_set(bpy.context.scene.frame_current); bpy.context.view_layer.update()


# ------------------------------------------------------------------ moving surfaces of the outer panels (NOTES-control-surfaces.md)
CS_GAP = .005                           # slit at the ends of a flaperon and between the two
LIP_UP, LIP_LO = 20.0, 32.0             # wing lips over the round nose: degrees ahead of the point right above / below the hinge. A lip is touched at twice
                                        # its angle: 40 deg of up travel (used: aileron 20), 64 of down travel (used: flap 30 + aileron 20)
SP = dict(thick=.010, gap=.003, split=.004, depth=.030, bevel=.0185, rib=.011)   # spoiler: plate, slit, slit between the pair, bay depth, front edge cut back (> thick x tan 60)
SURF = dict(flap_in=('flaperon_in', L.ARG_FLAP, 'flap_{}_in', (0, 0, -L.FLAP_DEG)), flap_out=('flaperon_out', L.ARG_FLAP, 'flap_{}_out', (0, 0, -L.FLAP_DEG)),
            aileron=('flaperon_out', L.ARG_AILERON, 'aileron_{}', (-L.AILERON_DEG, 0, L.AILERON_DEG)),
            spoiler_in=('spoiler_in', dict(L=L.ARG_BRAKE, R=L.ARG_BRAKE), 'spoiler_{}_in', (0, 0, L.SPOILER_DEG)), spoiler_out=('spoiler_out', dict(L=L.ARG_BRAKE, R=L.ARG_BRAKE), 'spoiler_{}_out', (0, 0, L.SPOILER_DEG)))
# pivot -> (mesh, argument per side, action, degrees at argument -1 / 0 / 1, + = trailing edge UP on both sides, about the pivot's local Y)


class Axes:
    """hinge line A -> B with its own frame: S along it (outboard), F forward, T up; all side cuts are square to S, so nothing shifts sideways when it turns"""
    def __init__(s, A, B): s.A = A; s.S = (B-A).normalized(); s.F = (Vector((1, 0, 0))-s.S*s.S.x).normalized(); s.T = s.F.cross(s.S); s.len = (B-A).length
    def at(s, q, f=0.0, t=0.0): return s.A+s.S*q+s.F*f+s.T*t
    def to(s, p): d = p-s.A; return d.dot(s.S), d.dot(s.F), d.dot(s.T)
    def hinge(s, q0, q1): return R.Hinge(s.at(q0), s.at(q1))


def skin_at(pan, x, y, up):
    m, h = pan.half(y, x); return Vector((x, y, m+h if up else m-h))


def prism(b, ax, P, q0, q1):
    """closed prism: outline P [(forward, up)] from q0 to q1 along the hinge line"""
    A, B = ([b.verts.new(ax.at(q, f, t)) for f, t in P] for q in (q0, q1)); n = len(P); F = [b.faces.new(A), b.faces.new(B[::-1])]+[b.faces.new((A[i], B[i], B[(i+1) % n], A[(i+1) % n])) for i in range(n)]
    R.bmesh.ops.recalc_face_normals(b, faces=F)
    for e in {e for f in F for e in f.edges}: e.smooth = False; e.seam = True


def end_seal(b, pan, ax, q, d, out):
    """thin plate on the end face of a flaperon at q, inside the airfoil outline: fills the slit but .6 mm, so no light falls through it"""
    y = (ax.at(q)).y; o = ax.at(q); x0 = o.x; te = pan.ring(y); xt = (te[0].x+te[-1].x)/2+.002; up, lo = [], []
    for x, k in ((x0, .75), ((x0+xt)/2, .75), (xt, .70)):
        m, h = pan.half(y, x); _, f, t = ax.to(Vector((x, y, m))); up.append((f, t+k*h)); lo.append((f, t-k*h))
    prism(b, ax, [(.70*pan.half(y, x0)[1], 0)]+up+lo[::-1], q-d*.0015, q+d*(out-.0006))


def flaperons(w, pan, hx):
    """two trailing-edge panels with a full round nose about ONE hinge line, and the slot for them in the wing w. The nose is a half circle about the hinge, so it
    fills the slot at every angle; the cove follows it and the wing's lips reach over it."""
    P = [Vector((hx(y), y, pan.half(y, hx(y))[0])) for y in (L.FLAPERON_IN[0], L.FLAPERON_OUT[1])]; ax = Axes(*P); s0 = ax.A.dot(ax.S); m = ax.len*(L.FLAPERON_IN[1]-L.FLAPERON_IN[0])/(L.FLAPERON_OUT[1]-L.FLAPERON_IN[0]); out = []; g = CS_GAP
    for n, a, z, seals in (('flaperon_in', g, m-g/2, (-1, 1)), ('flaperon_out', m+g/2, ax.len-g, (1,))):
        c = w.copy(); s, _ = R.cut_control(c, s0+a, s0+z, *P, gap=.01, side_gap=0, nose=1.0, normal=tuple(ax.S)); c.free()
        for d in seals: end_seal(s, pan, ax, a if d < 0 else z, d, g)
        out.append((n, s, ax.hinge(a, z)))
    # the slot: side planes square to the hinge, front plane through both lips (they aim at the point where the thickness runs out, so they lie in one plane)
    h = [pan.half(p.y, p.x)[1] for p in P]; tan = lambda a: math.tan(math.radians(a)); C = [ax.at(q, r*tan(a), t*r) for q, r in ((0, h[0]), (ax.len, h[1])) for t, a in ((1, LIP_UP), (-1, LIP_LO))]
    n = (C[2]-C[0]).cross(C[1]-C[0]).normalized(); n = n if n.x > 0 else -n
    if abs((C[3]-C[0]).dot(n)) > 1e-3: raise R.RlibError(f'slot front is not flat: {(C[3]-C[0]).dot(n):.5f}')
    pl = [(ax.at(0), -ax.S), (ax.at(ax.len), ax.S), (C[0], n)]; w.normal_update()
    got = R._imprint(w, pl, lambda f: True); R.bmesh.ops.delete(w, geom=got, context='FACES'); rim = [e for e in w.edges if e.is_boundary]
    on = lambda k: R._loops([e for e in rim if all(abs((v.co-pl[k][0]).dot(pl[k][1])) < 2e-5 for v in e.verts)])
    ch = sorted(on(2), key=lambda c: -max(ax.to(v.co)[2] for v in c))
    if len(ch) != 2: raise R.RlibError(f'slot front: {len(ch)} edges')
    q = lambda v: ax.to(v.co)[0]; U, D = (sorted(c, key=q) for c in ch); seg = 9; G = []; F = []
    for v in U:                                                 # cove: around the hinge from lip to lip, always outside the nose
        k = q(v); a, b = v.co, R._on_chain(D, k, lambda v: q(v)); (_, f0, t0), (_, f1, t1) = ax.to(a), ax.to(b); r0, r1 = math.hypot(f0, t0), math.hypot(f1, t1); a0, a1 = math.atan2(t0, f0), math.atan2(t1, f1)
        G.append([v]+[w.verts.new(ax.at(k, *(lambda r, a: (r*cos(a), r*sin(a)))(r0+(r1-r0)*i/seg, a0+(a1-a0)*i/seg))) for i in range(1, seg)])
    for A, B in zip(G, G[1:]):
        for i in range(seg-1): R._face(w, (A[i], A[i+1], B[i+1], B[i]), F)
    last = [r[-1] for r in G]; i = j = 0
    while i < len(last)-1 or j < len(D)-1:
        if i < len(last)-1 and j < len(D)-1 and abs(q(last[i+1])-q(D[j+1])) < 2e-3: R._face(w, (last[i], D[j], D[j+1], last[i+1]), F); i += 1; j += 1
        elif j == len(D)-1 or (i < len(last)-1 and q(last[i+1]) <= q(D[j+1])): R._face(w, (last[i], D[j], last[i+1]), F); i += 1
        else: R._face(w, (last[i], D[j], D[j+1]), F); j += 1
    for c in (U, D):
        for a, b in zip(c, c[1:]): R._flag(w, a, b, True, True)
    for g_, d in ((G[0], D[0]), (G[-1], D[-1])):                # end walls: skin outline of the plane + the end of the cove
        k = 0 if g_ is G[0] else 1; c = on(k); arc = g_[1:]+[d]
        if len(c) == 2: c = [c[0]+(c[1] if (c[0][-1].co-c[1][0].co).length < (c[0][-1].co-c[1][-1].co).length else c[1][::-1])]
        c = c[0]; c = c if c[-1] is g_[0] else c[::-1]
        if c[-1] is not g_[0] or c[0] is not d: raise R.RlibError('slot end wall: outline does not meet the cove')
        ring = c+arc[:-1]; R._face(w, ring, F)
        for a, b in zip(ring, ring[1:]+ring[:1]): R._flag(w, a, b, True, True)
    if any(e.is_boundary for e in w.edges): raise R.RlibError('slot did not close')
    R.fix_outward(w); return out


def spoilers(w, pan):
    """one shallow bay in the upper skin, closed at the bottom, with two plates in it, hinged at the upper front edge. The front edge of a plate is cut back so
    that it stands upright, clear of the bay's front wall, when open."""
    xs = lambda y, c: L.wing_at(y)[0]-c*L.wing_at(y)[1]; c0, c1 = L.SPOILER_CHORD; (ya, ym), (_, yb) = L.SPOILERS
    P = [skin_at(pan, xs(y, c0), y, True) for y in (ya, yb)]; ax = Axes(*P); wd = [L.wing_at(y)[1]*(c1-c0) for y in (ya, yb)]; W = lambda q: wd[0]+(wd[1]-wd[0])*q/ax.len
    box = lambda a, b: [ax.at(a), ax.at(b), ax.at(b, -W(b)), ax.at(a, -W(a))]; src = w.copy(); d = tuple(ax.T); m = ax.len*(ym-ya)/(yb-ya); k = SP['split']/2-SP['gap']; out = []
    R.cut_well(w, box(0, ax.len), d, SP['depth'], floor='offset')
    for n, a, b in (('spoiler_in', 0, m-k), ('spoiler_out', m+k, ax.len)):
        s, _ = R.cut_door(src, box(a, b), d, SP['thick'], SP['gap']); s.normal_update()
        for v in s.verts:                                       # lower front edge
            _, f, _ = ax.to(v.co)
            if abs(f+SP['gap']) < 1e-4 and all(g.normal.dot(ax.T) < .5 for g in v.link_faces): v.co -= ax.F*SP['bevel']
        y = [ax.at(q).y for q in (a, b)]; h = Axes(*(skin_at(pan, xs(t, c0), t, True) for t in y)); h.F = ax.F; tp = R.bvh(s); L_ = b-a
        for i in range(5):                                      # stiffeners under the plate, seen when it stands up
            q = a+L_*(.06+.22*i); g = -W(q); f = [-.030, g*.5, g+.030]; low = [ax.to(tp.ray_cast(ax.at(q, x, -.5), ax.T)[0])[2] for x in f]
            prism(s, ax, [(x, t+.003) for x, t in zip(f, low)]+[(x, t-r) for x, t, r in zip(f[::-1], low[::-1], (.003, SP['rib'], .003))], q-.006, q+.006)
        # the hinge: on the upper front edge of this plate, square to its end cuts
        fr = [ax.to(v.co) for v in s.verts if abs(ax.to(v.co)[1]+SP['gap']) < 1e-4]; t = max(fr, key=lambda p: p[0])[2], min(fr, key=lambda p: p[0])[2]
        out.append((n, s, R.Hinge(ax.at(a, -SP['gap'], (t[0]+t[1])/2), ax.at(b, -SP['gap'], (t[0]+t[1])/2))))
    src.free(); return out


def nose_normals(o, h):
    """round nose: normals straight out from the hinge line; where it runs into the skin it takes the skin's normal, so no line shows there"""
    m = o.data; N = [n.vector.copy() for n in m.corner_normals]; F = (Vector((1, 0, 0))-h.axis*h.axis.x).normalized(); nose = set(); skin = {}
    ff = lambda v: (m.vertices[v].co-h.p0).dot(F)
    for p in m.polygons:
        if abs(p.normal.dot(h.axis)) > .5: continue
        if min(ff(v) for v in p.vertices) > -3e-4 and len(p.vertices) < 5 and p.area > 1e-5: nose.add(p.index)
        else:
            for l in p.loop_indices: skin.setdefault(m.loops[l].vertex_index, N[l])
    for i in nose:
        if any(m.edges[m.loops[l].edge_index].use_edge_sharp for l in m.polygons[i].loop_indices) and len(m.polygons[i].vertices) == 4 and m.polygons[i].area < 1e-4: continue
        for l in m.polygons[i].loop_indices:
            v = m.loops[l].vertex_index; d = m.vertices[v].co-h.p0; d -= h.axis*d.dot(h.axis)
            N[l] = skin[v] if v in skin and abs(ff(v)) < 3e-4 else d.normalized()
    m.normals_split_custom_set(N); m.update()


def pivot_name(p, side): return f'mq25_wing_tail_{p}_{side}'
def surface_pivots(): return [(bpy.data.objects[pivot_name(p, s)], a[s], f'{a[s]}_{act.format(s)}', deg) for p, (_, a, act, deg) in SURF.items() for s in 'LR']


def hang_surface(o, mesh, side, h):
    """fold pivot > <pivot>_frame (static, local Y on the hinge line toward +Y) > one empty per argument, each turning about its own Y > mesh in that space.
    No parent-inverse, as hang(). The aileron turns on the flap's pivot, about the same axis: the two angles add."""
    p, a = h.p0.copy(), h.axis.copy()
    if side == 'R': p.y = -p.y; a = Vector((-a.x, a.y, -a.z))
    M = R.Hinge(p, p+a).matrix(); par = bpy.data.objects[FOLD_PIVOT[side]]; names = [n for n, v in SURF.items() if v[0] == mesh]
    for i, n in enumerate([names[0]+'_frame']+names):
        nm = pivot_name(names[0], side)+'_frame' if i == 0 else pivot_name(n, side); e = bpy.data.objects.new(nm, None); bpy.context.scene.collection.objects.link(e); e.empty_display_size = .10
        e.rotation_mode = 'XYZ'; e.parent = par; e.matrix_basis = par.parent.matrix_basis.inverted() @ M if i == 0 else Matrix(); par = e     # the fold pivot itself is at 0
    m = o.data; W = [n.vector.copy() for n in m.corner_normals]; m.transform(M.inverted()); Q = M.to_3x3().inverted()
    m.normals_split_custom_set([(Q @ n).normalized() for n in W]); m.update(); o.parent = par; o.matrix_basis = Matrix(); bpy.context.view_layer.update()


def surface_actions(on):
    """on: key every surface pivot, frame = 100 + 100 x argument, straight lines. off: actions away, all surfaces neutral at every frame. fold_actions() calls this."""
    for p, arg, nm, deg in surface_pivots():
        p.animation_data_clear(); p.rotation_euler = (0, 0, 0)
        if nm in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[nm])
        if not on: continue
        for f, d in zip((0, 100, 200), deg): p.rotation_euler = (0, math.radians(d), 0); p.keyframe_insert(data_path='rotation_euler', frame=f)
        ad = p.animation_data; ad.action.name = nm
        if hasattr(ad.action, 'fcurves'): fc = ad.action.fcurves
        else:
            from bpy_extras import anim_utils
            fc = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves
        for c in fc:
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
    bpy.context.scene.frame_set(bpy.context.scene.frame_current); bpy.context.view_layer.update()


def surface_pose(args, fold=0.0):
    """pose by hand (actions must be off): args = {argument: value}, fold 0..1"""
    for p, sg in zip(fold_pivots(), (1, -1)): p.rotation_euler = (0, sg*math.radians(FOLD['deg'])*fold, 0)
    for p, arg, _, (lo, _, hi) in surface_pivots(): v = args.get(arg, 0.0); p.rotation_euler = (0, math.radians(hi*v if v > 0 else -lo*v), 0)
    bpy.context.view_layer.update()


def surface_contract():
    """for contract_amend.json added_args: the form check_contract.check_carrier_arg reads (turns = [(argument, deg)] about local +Y, + = trailing edge up).
    With part_tail_cs applied to this module the fins' nodes are in it too: an argument that turns both (11 / 12) lists both. Use it whole."""
    A = {}
    T = sys.modules['part_tail_cs'].specs() if globals().get('_fin_before_tail_cs') else []
    for p, arg, nm, (lo, z, hi) in surface_pivots()+[(p, int(nm.split('_')[0]), nm, (-d, 0, d)) for p, nm, d in T]:
        s = A.setdefault(str(arg), dict(carrier=True, nodes={}, lo=0 if lo == 0 else -1, turns={}, amendment='A18')); s['nodes']['ar_'+p.name] = 'rot'; s['turns']['ar_'+p.name] = [(-1, lo), (0, z), (1, hi)]
    return A


# ------------------------------------------------------------------ --check of the moving surfaces
def check_surfaces(others=()):
    """sweeps of every surface alone and together (touching = triangles crossing), least clearance, folded clearance, and light through the hinge gaps"""
    from mathutils.bvhtree import BVHTree
    D = bpy.data.objects; bad = []; fold_actions(False); N = ('outer', 'wing', 'spoiler_in', 'spoiler_out', 'flaperon_in', 'flaperon_out')
    def tree(o): M = o.matrix_world; V = [M @ v.co for v in o.data.vertices]; o.data.calc_loop_triangles(); return BVHTree.FromPolygons(V, [tuple(t.vertices) for t in o.data.loop_triangles]), V
    def sample(o):
        M = o.matrix_world; P = [M @ v.co for v in o.data.vertices]
        for e in o.data.edges:
            a, b = (P[i] for i in e.vertices); n = int((a-b).length/.03); P += [a.lerp(b, k/n) for k in range(1, n)]
        return P
    st = lambda n: [i/n for i in range(n+1)]; poses = [dict(f=f, a=0, s=0) for f in st(20)]+[dict(f=f, a=a/10, s=0) for f in (0, .25, .5, .75, 1) for a in range(-10, 11)]+[dict(f=f, a=a, s=s) for s in st(12) for f in (0, 1) for a in (-1, 0, 1)]
    least = {}; hits = {}
    for sd in 'LR':
        T0 = {}; mv = [n for n in N if n not in ('outer', 'wing')]
        for q in poses:
            surface_pose({L.ARG_FLAP[sd]: q['f'], L.ARG_AILERON[sd]: q['a'], L.ARG_BRAKE: q['s']}); T = {n: tree(D[f'mq25_wing_tail_{n}{sd}'])[0] for n in N}
            for i, a in enumerate(N):
                for b in N[i+1:]:
                    if a+b != 'outerwing' and T[a].overlap(T[b]): hits.setdefault((a, b, sd), []).append(tuple(q.values()))
            if sd == 'L' and (q['a'], q['s']) in ((0, 0), (-1, 0), (1, 0), (0, 1)):
                for n in mv: d = min(T['outer'].find_nearest(p)[3] for p in sample(D[f'mq25_wing_tail_{n}L'])[::2]); least[n] = min(least.get(n, (9,)), (d, tuple(q.values())))
    for k, v in hits.items(): bad.append(f'{k} touch at (flap, aileron, brake) {v[:4]} ({len(v)} poses)')
    print(f'CHECK sweep: {len(poses)} poses per side, touching: {sorted(hits) or "none"}; least clearance to the outer panel (m): ' + ', '.join(f'{n} {d:.4f} at {q}' for n, (d, q) in least.items()))
    # light: lines through the gap at the lips and through the end slits; a leak = nothing hit although the line passes under the hinge line
    surface_pose({}); h = D[pivot_name('flap_in', 'L')].matrix_world.copy(); leak = {}; tot = 0; A = h.translation.copy(); S, F, T_ = (h.to_3x3().col[i] for i in (1, 0, 2))
    outer = tree(D['mq25_wing_tail_outerL'])[0]; q1 = (D[pivot_name('flap_out', 'L')].matrix_world.translation-A).dot(S)
    ends = (-CS_GAP, q1-CS_GAP, (Vector((A.x, L.FLAPERON_OUT[1], 0))-Vector((A.x, A.y, 0))).y/S.y-CS_GAP)            # where the three end slits start
    def mid(q, x):                                              # height of the middle of the flaperon beside that slit, x behind the hinge
        o = A+S*(q+(.03 if q < 0 else -.03))-F*x; t = [t for n in ('flaperon_in', 'flaperon_out') for t in [tree(D[f'mq25_wing_tail_{n}L'])[0]] if t.ray_cast(o+T_, -T_)[0]][0]
        return sum((t.ray_cast(o+T_*k, -T_*k)[0]-A).dot(T_) for k in (1, -1))/2
    rad = lambda q: (lambda p: outer.find_nearest(p)[3])(A+S*q)
    for q_, tag in [((f, a), 'gap') for f in (0, .25, .5, .75, 1) for a in (-1, 0, 1)]+[((0, 0), 'slit')]:
        surface_pose({L.ARG_FLAP['L']: q_[0], L.ARG_AILERON['L']: q_[1]}); tr = [tree(D[f'mq25_wing_tail_{n}L'])[0] for n in N if n != 'wing']
        free = lambda o, d: all(t.ray_cast(o, d)[0] is None for t in tr)
        dirs = [(math.radians(e), math.radians(z)) for e in range(10, 171, 8) for z in (-60, -40, -20, -5, 0, 5, 20, 40, 60)]
        if tag == 'gap': pts = [(A+S*q+F*(r*1.02*sin(math.radians(a)))+T_*(sg*r*1.02*cos(math.radians(a))), sg) for q in [.05+.1*i for i in range(50)] for r in [rad(q)*.985] for a in (4, 10, 16, 24) for sg in (1, -1)]
        else: pts = [(A+S*q-F*x+T_*mid(q_e, x), 0) for q_e in ends for x in (-.01, 0, *(k*(L.wing_at(A.y+q_e)[1]*(1-L.HINGE_CHORD)-.012) for k in (.1, .25, .4, .55, .7, .85, 1))) for q in (q_e+.001, q_e+.0025, q_e+.004)]
        for o, sg in pts:
            for e, z in dirs:
                d = (F*cos(e)+T_*sin(e))*cos(z)+S*sin(z)
                if tag == 'slit' and abs(z) > .1: continue
                tot += 1
                if free(o, d) and free(o, -d):
                    p = o-A; f, t = p.dot(F), p.dot(T_); df, dt = d.dot(F), d.dot(T_); at = t-f*dt/df if abs(df) > 1e-6 else 0      # height of the line where it crosses the hinge line
                    if tag == 'gap' and at*sg > .9*rad((o-A).dot(S)): continue                       # passes over the round nose on the side it came from
                    leak.setdefault((tag, q_), []).append((tuple(round(c, 3) for c in o), round(math.degrees(e)), round(math.degrees(z))))
    for k, v in leak.items(): bad.append(f'light through the {k[0]} at flap, aileron {k[1]}: {len(v)} lines, first {v[0]}')
    print(f'CHECK light: {tot} lines through the hinge gaps and end slits, {sum(map(len, leak.values()))} pass')
    # folded: the outer panels with their surfaces against everything that does not fold
    mine = lambda s: [D[f'mq25_wing_tail_{n}{s}'] for n in N if n != 'wing']; rest = [o for o in D if R.is_visual(o) and o.name.startswith('mq25_') and o not in mine('L')+mine('R')]; T = [(o.name, tree(o)[0]) for o in rest]
    for tag, args, fs in (('neutral', {}, (.25, .5, .75, 1)), ('flaps 1', {9: 1, 10: 1}, (.05, .1, .15, .2, .25, .3, .5, .75, 1)), ('flaps 1, aileron -1, brake 1', {9: 1, 10: 1, 11: -1, 12: -1, 21: 1}, (.05, .15, .3, .5, .75, 1))):
        w = {}
        for fo in fs:
            surface_pose(args, fo); X = {s: [tree(o)[0] for o in mine(s)] for s in 'LR'}; Pn = {s: [p for o in mine(s) for p in sample(o)[::3]] for s in 'LR'}
            for p in Pn['L']:
                for t in X['R']: w['other panel'] = min(w.get('other panel', (9,)), (t.find_nearest(p)[3], fo))
            for n, t in T:
                g = n.split('_')[1] if 'wing_tail' not in n else 'fins' if 'fin' in n else 'inner wing'
                if g == 'inner wing': continue                                           # the joint: checked in R3, unchanged
                for s in 'LR': w[g] = min(w.get(g, (9,)), (min(t.find_nearest(p)[3] for p in Pn[s][::4]), fo))
            for s in 'LR':                                                              # the moving surfaces against the inner wing
                for o in mine(s)[1:]:
                    for n, t in T:
                        if 'tail_wing' in n: w['surfaces to inner wing'] = min(w.get('surfaces to inner wing', (9,)), (min(t.find_nearest(p)[3] for p in sample(o)[::6]), fo))
        print(f'CHECK fold, {tag}: ' + ', '.join(f'{k} {v[0]:.3f} m at {v[1]}' for k, v in sorted(w.items())))
        if min(v[0] for v in w.values()) < .05 and True: bad.append(f'fold, {tag}: {w}')
    surface_pose({}); fold_actions(True); return bad


def report(objs):
    from mathutils.bvhtree import BVHTree
    o = objs[0]; bpy.context.scene.frame_set(100); bpy.context.view_layer.update(); t = BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    print('wing lower / upper Z at y 3.5')
    for i in range(12):
        x = .5-.25*i if i < 11 else -2.2; a = t.ray_cast(Vector((x, 3.5, -5)), Vector((0, 0, 1)))[0]; b = t.ray_cast(Vector((x, 3.5, 5)), Vector((0, 0, -1)))[0]
        print('  X %+.2f  %s' % (x, 'off the wing' if a is None else '%.3f  %.3f' % (a.z, b.z)))
    for n, k in ((2, 'wing'), (4, 'fin')):
        T = [objs[n].matrix_world @ v.co for v in objs[n].data.vertices]; m = max(v.y for v in T); T = [v for v in T if v.y > m-.02]
        print('  %s tip y %.3f  LE %s  TE %s' % (k, m, tuple(round(c, 3) for c in max(T, key=lambda v: v.x)), tuple(round(c, 3) for c in min(T, key=lambda v: v.x))))


import part_tail_cs; part_tail_cs.apply(sys.modules[__name__])      # R6: all-moving fins (NOTES-tail-cs.md); fold_actions() switches them too


if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--')+1:]; out = A[A.index('--out')+1]; os.makedirs(out, exist_ok=True); R.clear_scene()
    M = R.material('Airframe'); ob = build(M); report([bpy.data.objects['mq25_wing_tail_'+n] for n in ('wingL', 'wingR', 'outerL', 'outerR', 'finL', 'finR')]); print('fold: hinge', *('%s %s' % (p.parent.name, tuple(round(c, 3) for c in p.matrix_world.translation)) for p in fold_pivots()))
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200
    for f in (200, 100): sc.frame_set(f); print('frame', f, 'folded' if f == 200 else 'spread'); R.check_scene(budget=L.BUDGET_WING_TAIL_CS)
    for fam in (A[A.index('--with')+1].split(',') if '--with' in A else []): __import__('part_'+fam).build(M, {})
    if '--check' in A: bad = check_surfaces(); print('CHECK', 'FAILED: '+'; '.join(bad) if bad else 'ok')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), 'wing_tail.blend'))
