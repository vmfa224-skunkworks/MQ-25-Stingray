# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""rlib: script-only modelling helpers for the MQ-25 remodel (Blender 4.5 and 5.2; bpy, bmesh, mathutils, math only).

Axes: +X forward, +Y left, +Z up, meters. Every builder adds one CLOSED shell with outward normals to a bmesh you own
(`bm = rlib.new()`), several shells may share a bmesh. No modifiers, no booleans, no unwrap. See RLIB.md.
"""
import bpy, bmesh, math, re
from math import sin, cos, tan, pi, tau, hypot, atan2, radians, degrees, sqrt
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal as _poly_normal, tessellate_polygon

EPS = 1e-5          # "on the plane" tolerance for cuts, m
NAME_RE = re.compile(r'^mq25_[a-z][A-Za-z0-9]*(_[A-Za-z0-9]+)*$')


class RlibError(Exception):
    pass


def new():
    return bmesh.new()


# ---------------------------------------------------------------- 1. interpolation
def _tangents(t, v, kind):
    n = len(t); d = [(v[i+1]-v[i])/(t[i+1]-t[i]) for i in range(n-1)]
    if n == 2 or kind == 'linear': return None if kind == 'linear' else [d[0], d[0]]
    h = [t[i+1]-t[i] for i in range(n-1)]
    if kind == 'cubic':                                     # C2 spline, not-a-knot-ish natural ends (Thomas algorithm)
        a, b, c, r = [0.0]*n, [0.0]*n, [0.0]*n, [0.0]*n
        b[0], c[0], r[0] = 2.0, 1.0, 3*d[0]; a[-1], b[-1], r[-1] = 1.0, 2.0, 3*d[-1]
        for i in range(1, n-1):
            a[i], b[i], c[i] = h[i], 2*(h[i-1]+h[i]), h[i-1]; r[i] = 3*(h[i]*d[i-1]+h[i-1]*d[i])
        for i in range(1, n):
            w = a[i]/b[i-1]; b[i] -= w*c[i-1]; r[i] -= w*r[i-1]
        m = [0.0]*n; m[-1] = r[-1]/b[-1]
        for i in range(n-2, -1, -1): m[i] = (r[i]-c[i]*m[i+1])/b[i]
        return m
    m = [0.0]*n
    for i in range(1, n-1):
        if kind == 'catmull': m[i] = (h[i]*d[i-1]+h[i-1]*d[i])/(h[i-1]+h[i])       # nonuniform Catmull-Rom
        elif kind == 'pchip':                                                    # monotone: never overshoots
            if d[i-1]*d[i] > 0:
                w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]; m[i] = (w1+w2)/(w1/d[i-1]+w2/d[i])
        else: raise RlibError(f'unknown interpolation {kind!r}')
    m[0], m[-1] = (3*d[0]-m[1])/2, (3*d[-1]-m[-2])/2
    if kind == 'pchip':
        for e, k in ((0, 0), (-1, -1)):
            if m[e]*d[k] <= 0: m[e] = 0.0
            elif abs(m[e]) > 3*abs(d[k]): m[e] = 3*d[k]
    return m


def spline(ts, vs, kind='catmull', breaks=()):
    """Return f(t) through (ts, vs). kind: linear | catmull | pchip (no overshoot) | cubic (C2, best highlights, may
    overshoot). breaks = t values (must be in ts) where the slope may jump. Clamped outside the range."""
    ts, vs = list(ts), list(vs)
    if ts[0] > ts[-1]: ts.reverse(); vs.reverse()
    if any(b <= a for a, b in zip(ts, ts[1:])): raise RlibError(f'spline: stations not strictly monotonic: {ts}')
    cut = [0]+[i for i in range(1, len(ts)-1) if any(abs(ts[i]-b) < 1e-9 for b in breaks)]+[len(ts)-1]
    segs = [(a, b, _tangents(ts[a:b+1], vs[a:b+1], kind)) for a, b in zip(cut, cut[1:])]

    def f(t):
        t = min(max(t, ts[0]), ts[-1])
        for a, b, m in segs:
            if t <= ts[b]: break
        i = a
        while i < b-1 and t > ts[i+1]: i += 1
        h = ts[i+1]-ts[i]; u = (t-ts[i])/h
        if m is None: return vs[i]*(1-u)+vs[i+1]*u
        m0, m1 = m[i-a], m[i-a+1]
        return ((2*u**3-3*u*u+1)*vs[i]+(u**3-2*u*u+u)*h*m0+(3*u*u-2*u**3)*vs[i+1]+(u**3-u*u)*h*m1)
    return f


def table(rows, kind='catmull', breaks=()):
    """rows = [(x, a, b, c...), ...] control stations -> f(x) = [a, b, c...] interpolated. Lofting PARAMETERS (width,
    height, exponents) this way is cleaner than interpolating rings: 8 rows give any number of exact sections."""
    fs = [spline([r[0] for r in rows], [r[k] for r in rows], kind, breaks) for k in range(1, len(rows[0]))]
    return lambda x: [f(x) for f in fs]


def spread(a, b, n, ends='even', keep=()):
    """n+1 values from a to b. ends: even | both | start | end (cosine clustering toward that end). `keep` values are
    snapped in (the nearest sample moves there), so breaks, doors and hinge ribs land on a ring."""
    s = {'even': lambda u: u, 'both': lambda u: (1-cos(pi*u))/2, 'start': lambda u: 1-cos(pi*u/2),
         'end': lambda u: sin(pi*u/2)}[ends]
    out = [a+(b-a)*s(i/n) for i in range(n+1)]; used = {0, n}
    for k in keep:
        if any(abs(out[i]-k) < 1e-9 for i in used): continue
        i = min((i for i in range(n+1) if i not in used), key=lambda i: abs(out[i]-k)); out[i] = k; used.add(i)
    return sorted(out, reverse=a > b)


# ---------------------------------------------------------------- 2. sections (2D point lists, counterclockwise)
def resample(pts, n, closed=False, keep=(), curv=0.0):
    """Resample a 2D/3D polyline to n points by arc length. keep = indices of input points that must survive (corners);
    points are shared out between them by length. curv > 0 pulls points into bends (0.3 is good for flat-bottomed
    sections: weight = length + curv * turn angle * total length / 2pi). Open: ends always survive."""
    P = [Vector(p) for p in pts]; N = len(P)
    if closed:
        keep = sorted(set(keep) or {0}); P = P[keep[0]:]+P[:keep[0]]+[P[keep[0]]]
        ks = [k-keep[0] for k in keep]+[N]; total = n
    else: ks = sorted(set(keep) | {0, N-1}); total = n-1
    L = sum((b-a).length for a, b in zip(P, P[1:])); W = [0.0]
    for i in range(1, len(P)):
        e = P[i]-P[i-1]; w = e.length
        if curv:
            for j in (i-1, i):
                if 0 < j < len(P)-1 and j not in ks:
                    a, b = P[j]-P[j-1], P[j+1]-P[j]
                    if a.length > 1e-12 and b.length > 1e-12: w += .5*curv*a.angle(b)*L/tau
        W.append(W[-1]+w)
    spans = [W[b]-W[a] for a, b in zip(ks, ks[1:])]
    if total < len(spans): raise RlibError(f'resample: {n} points cannot keep {len(ks)} corners')
    cnt = [max(1, round(total*s/sum(spans))) for s in spans]
    while sum(cnt) != total:                                   # largest-error correction
        d = 1 if sum(cnt) < total else -1
        i = max((i for i in range(len(cnt)) if cnt[i]+d >= 1), key=lambda i: d*(total*spans[i]/sum(spans)-cnt[i]))
        cnt[i] += d
    out = []
    for (a, b), c in zip(zip(ks, ks[1:]), cnt):
        i = a
        for k in range(c):
            w = W[a]+(W[b]-W[a])*k/c
            while i < b-1 and W[i+1] < w: i += 1
            u = (w-W[i])/max(W[i+1]-W[i], 1e-15); out.append(P[i].lerp(P[i+1], u))
    return out if closed else out+[P[-1]]


def hull_section(w, top, bot, count=48, zc=0.0, curv=0.25):
    """Fuselage section, half width w, chine at height zc. top / bot = (h, m, n): |y/w|^m + |z/h|^n = 1 above / below the
    chine. n = 2 rounds the side into the chine (vertical there: no chine), n = 1 gives a CRISP chine with slope
    h*m/w, n between is softer; m = 2 round crown, m = 4..6 flat deck or flat belly.
    Point order (count divisible by 4): 0 belly center, count/4 LEFT chine (+Y), count/2 top center, 3*count/4 right chine.
    Same index = same feature at every station, so seam=[0], sharp=[count//4, 3*count//4]."""
    if count % 4: raise RlibError('hull_section: count must be divisible by 4')
    q = count//4

    def quarter(h, m, n):                                       # from chine (w, 0) to crown (0, h)
        raw = []
        for i in range(241):
            a = pi/2*i/240; raw.append((w*sin(pi/2-a)**(2/m), h*sin(a)**(2/n)))
        return [(p.x, p.y) for p in resample([(x, y) for x, y in raw], q+1, curv=curv)]
    T, B = quarter(*top), quarter(*bot)
    r = [(y, zc-z) for y, z in reversed(B)]+[(y, zc+z) for y, z in T[1:]]      # belly center -> left chine -> top
    return [Vector(p) for p in r+[(-y, z) for y, z in r[-2:0:-1]]]


def superellipse(ry, rz, n=2.5, count=32, n_bot=None, zc=0.0):
    """Rounded section (no chine). n = 2 ellipse, 4..8 rounded rectangle. Same point order as hull_section."""
    b = n_bot or n
    return hull_section(ry, (rz, n, n), (rz, b, b), count, zc)


def rounded_poly(pts, r, seg=4):
    """Polygon (counterclockwise) with filleted corners; r = one radius or one per corner (0 = keep sharp).
    Every corner with r > 0 gives seg+1 points, so equal inputs loft together."""
    P = [Vector(p) for p in pts]; n = len(P); rr = r if hasattr(r, '__len__') else [r]*n; out = []
    for i in range(n):
        a, b, c = P[i-1], P[i], P[(i+1) % n]
        if rr[i] <= 0: out.append(b); continue
        u, v = (a-b).normalized(), (c-b).normalized(); half = u.angle(v)/2
        d = min(rr[i]/tan(half), .499*(a-b).length, .499*(c-b).length); R = d*tan(half)
        o = b+(u+v).normalized()*(R/sin(half)); s, e = b+u*d-o, b+v*d-o; ang = s.angle(e)
        for k in range(seg+1):
            t = k/seg; out.append(o+(s*sin((1-t)*ang)+e*sin(t*ang))/sin(ang) if ang > 1e-6 else b)
    return out


def rect(w, h, r=0.0, seg=3, c=(0, 0)):
    x, y = c
    return rounded_poly([(x-w/2, y-h/2), (x+w/2, y-h/2), (x+w/2, y+h/2), (x-w/2, y+h/2)], r, seg)


def circle(r, n=16, ry=None):
    return [Vector((r*cos(tau*i/n), (ry or r)*sin(tau*i/n))) for i in range(n)]


# airfoils: list of (f, z): f = chord fraction 0 at LE, 1 at TE; z in chords. Order: upper TE -> LE -> lower TE.
def _fractions(n, brk):
    """n+1 chord fractions 0..1, cosine-spaced at the nose and tighter at the TE, with every value in brk exactly hit."""
    f = [.5*(1-cos(pi*(i/n)))*.55+.45*(i/n)**1.5 for i in range(n+1)]; used = {0, n}
    for b in brk:
        i = min((i for i in range(1, n) if i not in used), key=lambda i: abs(f[i]-b)); f[i] = b; used.add(i)
    return sorted(f)


def _airfoil(thick, camber, n, te, brk):
    f = _fractions(n, brk); up, lo = [], []
    for x in f:
        t = max(thick(x), te/2 if x == 1 else 0); c = camber(x); d = (camber(min(x+1e-4, 1))-camber(max(x-1e-4, 0)))/(
            min(x+1e-4, 1)-max(x-1e-4, 0)); a = 0 if x in brk or x == 1 else math.atan(d)   # breaks keep their exact fraction
        up.append((x-t*sin(a), c+t*cos(a))); lo.append((x+t*sin(a), c-t*cos(a)))
    return [Vector(p) for p in up[::-1]+lo[1:]]


def naca4(code='2412', n=20, te=0.003, brk=()):
    """NACA 4-digit, 2n+1 points, closed with a flat trailing edge of thickness te (chords; ~3-5 mm in real size)."""
    m, p, t = int(code[0])/100, int(code[1])/10, int(code[2:])/100

    def th(x):
        y = 5*t*(.2969*sqrt(x)-.1260*x-.3516*x*x+.2843*x**3-.1036*x**4); return y+x*te/2

    def cb(x):
        if m == 0: return 0.0
        return m/p**2*(2*p*x-x*x) if x < p else m/(1-p)**2*(1-2*p+2*p*x-x*x)
    return _airfoil(th, cb, n, te, brk)


def supercritical(t=0.13, camber=0.018, n=20, te=0.004, xt=0.40, le=1.0, brk=()):
    """Supercritical-looking section: blunt nose (le scales the radius), max thickness t at xt, flat top, aft-loaded
    camber (cusp under the trailing edge), closed flat trailing edge of thickness te."""
    a0 = 1.55*t*sqrt(le)                                       # half thickness = a0 sqrt x + a1 x + a2 x2 + a3 x3 + a4 x4
    M = Matrix([[xt, xt**2, xt**3, xt**4], [1, 2*xt, 3*xt**2, 4*xt**3], [1, 1, 1, 1], [1, 2, 3, 4]])
    a = M.inverted() @ Vector((t/2-a0*sqrt(xt), -a0/(2*sqrt(xt)), te/2-a0, -t*.62-a0/2))
    th = lambda x: a0*sqrt(x)+a[0]*x+a[1]*x*x+a[2]*x**3+a[3]*x**4
    cb = lambda x: camber*(x**3*(1-x)/.10547-.35*sin(pi*x)*(1-x))
    return _airfoil(th, cb, n, te, brk)


def place_airfoil(foil, le, chord, twist=0.0, tscale=1.0, up=(0, 0, 1)):
    """Airfoil -> 3D ring. le = leading-edge point, chord runs aft (-X), twist deg + = nose up about the leading edge.
    up = thickness direction: (0,0,1) wing; for a V-tail canted c deg on the left side use (0, -sin c, cos c)."""
    a = radians(twist); le, up = Vector(le), Vector(up).normalized(); aft = Vector((-1, 0, 0))
    d = aft*cos(a)-up*sin(a); u = up*cos(a)+aft*sin(a)
    return [le+d*(f*chord)+u*(z*chord*tscale) for f, z in foil]


# ---------------------------------------------------------------- 3. lofts
class Loft:
    """rings = list of BMVert rings, end0 / end1 = boundary vert loops of open ends (None when capped), faces = all faces."""
    def __init__(s): s.rings, s.faces, s.end0, s.end1 = [], [], None, None


def _face(bm, vs, out):
    u = []
    for v in vs:
        if v not in u: u.append(v)
    if len(u) >= 3:
        f = bm.faces.new(u); f.smooth = True; out.append(f)


def _flag(bm, a, b, sharp=False, seam=False):
    e = bm.edges.get((a, b)) if a is not b else None
    if e:
        if sharp: e.smooth = False
        if seam: e.seam = True


def _outward(bm, faces, closed):
    """Turn the whole shell outward: by signed volume when closed; open shells: away from the axis through ring centers."""
    if closed: v = _volume(faces)
    else:
        c = sum((f.calc_center_median() for f in faces), Vector())/len(faces)
        v = sum(f.normal.dot(f.calc_center_median()-c)*f.calc_area() for f in faces)
    if v < 0: bmesh.ops.reverse_faces(bm, faces=faces)


def _volume(faces):
    o = faces[0].verts[0].co; v = 0.0
    for f in faces:
        p = [x.co-o for x in f.verts]
        for i in range(1, len(p)-1): v += p[0].dot(p[i].cross(p[i+1]))
    return v/6


def rings_between(stations, n, kind='catmull', keep=(), breaks=(), ends='even', at=None):
    """stations = [(t, ring3d), ...] with equal point counts -> n+1 rings splined point by point (`at` = explicit t list).
    All control t values in `breaks` get a ring. t = any monotonic station value (usually x or y)."""
    ts = [t for t, _ in stations]; m = {len(r) for _, r in stations}
    if len(m) != 1: raise RlibError(f'rings_between: point counts differ {sorted(m)}')
    m = m.pop(); f = [[spline(ts, [r[i][k] for _, r in stations], kind, breaks) for k in range(3)] for i in range(m)]
    at = at or spread(ts[0], ts[-1], n, ends, tuple(keep)+tuple(breaks))
    return [[Vector((g[0](t), g[1](t), g[2](t))) for g in f] for t in at]


def loft(bm, rings, sharp=(), seam=(0,), sharp_rings=(), seam_rings=(), cap0='flat', cap1='flat', cap_depth=None,
         cap_seg=4, closed=True):
    """Quad skin through 3D rings (equal counts). sharp / seam = point indices whose lengthwise edges are marked;
    *_rings = ring indices whose crosswise edges are marked (-1 = last).
    caps: flat (n-gon, sharp rim) | round (elliptic dome, cap_depth m deep) | tip (wingtip: airfoil rolls over its own
    camber line; airfoil rings only) | point (fan to the center) | open (boundary loop returned in end0 / end1).
    closed=False: the section itself is an open strip (then the result is an open shell: flag it in check_object)."""
    L = Loft(); n = len(rings[0]); nr = len(rings)
    if any(len(r) != n for r in rings): raise RlibError(f'loft: ring sizes differ {[len(r) for r in rings]}')
    L.rings = [[bm.verts.new(p) for p in r] for r in rings]; F = L.faces
    for A, B in zip(L.rings, L.rings[1:]):
        for i in range(n if closed else n-1):
            j = (i+1) % n; _face(bm, (A[i], A[j], B[j], B[i]), F)
        for i in sharp: _flag(bm, A[i % n], B[i % n], sharp=True)
        for i in seam: _flag(bm, A[i % n], B[i % n], seam=True)
    for which, sh in ((sharp_rings, 1), (seam_rings, 0)):
        for k in which:
            R = L.rings[k]
            for i in range(n if closed else n-1): _flag(bm, R[i], R[(i+1) % n], bool(sh), not sh)
    is_closed = closed
    for end, kind in ((0, cap0), (1, cap1)):
        R = L.rings[-1 if end else 0]; Q = L.rings[-2 if end else 1]
        if kind == 'open' or not closed:
            is_closed = False
            if end: L.end1 = R
            else: L.end0 = R
            continue
        c = sum((v.co for v in R), Vector())/n; q = sum((v.co for v in Q), Vector())/n
        nrm = _poly_normal([v.co for v in R]); nrm = nrm if nrm.dot(c-q) > 0 else -nrm
        order = (lambda s: s) if end else (lambda s: s[::-1])
        if kind == 'flat': _face(bm, order(R), F)
        elif kind == 'point':
            p = bm.verts.new(c+nrm*(cap_depth or 0))
            for i in range(n): _face(bm, order((R[i], R[(i+1) % n], p)), F)
        elif kind in ('round', 'tip'):
            prev = R; ks = [k/cap_seg*pi/2 for k in range(1, cap_seg+1)]; ref = [v.co.copy() for v in R]
            if kind == 'tip' and n % 2 == 0: raise RlibError('tip cap needs an odd airfoil ring (LE = middle point)')
            for a in ks:
                last = a == ks[-1]
                if kind == 'round':
                    d = cap_depth if cap_depth is not None else max((p-c).length for p in ref)*.3
                    row = [bm.verts.new(c+nrm*d)]*n if last else [bm.verts.new(c+(p-c)*cos(a)+nrm*d*sin(a)) for p in ref]
                else:
                    row = []
                    for i, p in enumerate(ref):
                        o = ref[n-1-i]; mid = (p+o)/2; h = (p-o).length/2
                        if last and i > n//2: row.append(row[n-1-i]); continue
                        if i == n//2: row.append(R[i]); continue
                        d = h*(cap_depth or 1.0); row.append(bm.verts.new(mid+(p-mid)*cos(a)+nrm*d*sin(a)))
                for i in range(n):
                    j = (i+1) % n; _face(bm, order((prev[i], prev[j], row[j], row[i])), F)
                if kind == 'tip': _flag(bm, prev[0], row[0], sharp=True); _flag(bm, prev[-1], row[-1], sharp=True)
                prev = row
        else: raise RlibError(f'loft: unknown cap {kind!r}')
        for i in range(n): _flag(bm, R[i], R[(i+1) % n], sharp=kind in ('flat',), seam=True)
    bm.normal_update(); _outward(bm, F, is_closed); bm.normal_update()
    return L


def _frames(path, up):
    P = [Vector(p) for p in path]; T = []
    for i in range(len(P)):
        a = (P[i]-P[i-1]).normalized() if i else None; b = (P[i+1]-P[i]).normalized() if i < len(P)-1 else None
        T.append(((a or b)+(b or a)).normalized())
    u = Vector(up) if up else (Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0)))
    out = []; u = (u-T[0]*u.dot(T[0])).normalized()
    for i, t in enumerate(T):
        if i: u = T[i-1].rotation_difference(t) @ u; u = (u-t*u.dot(t)).normalized()
        out.append((P[i], u.cross(t), u, t))
    return out


def sweep(bm, path, section, up=None, scale=None, sharp=(), seam=(0,), **kw):
    """Sweep a 2D section (a, b) along a 3D path: b axis = `up` (parallel-transported), a axis = up x tangent.
    scale = one (sa, sb) or number per path point. For pylons, struts, hook, ducts. Other arguments as loft()."""
    fr = _frames(path, up); R = []; P = [f[0] for f in fr]
    for i, (p, s, u, t) in enumerate(fr):
        k = scale[i] if scale else 1.0; ka, kb = k if hasattr(k, '__len__') else (k, k)
        R.append([p+s*(a*ka)+u*(b*kb) for a, b in section])
    return loft(bm, R, sharp=sharp, seam=seam, **kw)


def fillet_path(pts, r, seg=5):
    """Round the inner corners of a 3D polyline with bend radius r (for brake lines, braces, cables)."""
    P = [Vector(p) for p in pts]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = (a-b).normalized(), (c-b).normalized(); half = u.angle(v)/2
        if r <= 0 or half > pi/2-.02: out.append(b); continue
        d = min(r/tan(half), .45*(a-b).length, .45*(c-b).length); R = d*tan(half)
        o = b+(u+v).normalized()*(R/sin(half)); s, e = b+u*d-o, b+v*d-o; g = s.angle(e)
        out += [o+(s*sin((1-k/seg)*g)+e*sin(k/seg*g))/sin(g) for k in range(seg+1)]
    return out+[P[-1]]


def tube(bm, pts, r, sides=10, bend=0.0, bend_seg=5, **kw):
    """Round tube along a polyline, r = radius or list per point (list only with bend=0)."""
    if hasattr(r, '__len__') and bend: raise RlibError('tube: radius list needs bend=0')
    path = fillet_path(pts, bend, bend_seg) if bend else pts
    return sweep(bm, path, circle(1.0, sides), scale=r if hasattr(r, '__len__') else [r]*len(path), **kw)


def revolve(bm, profile, seg=32, origin=(0, 0, 0), axis=(1, 0, 0), closed=False, sharp_deg=30.0, seam_deg=60.0):
    """Body of revolution. profile = [(s, r), ...], s along axis from origin; r = 0 only at the ends (makes a pole); an open
    profile that ends at r > 0 is closed with a flat disc. closed=True: the profile is a loop (tire, ring, lip).
    Profile corners sharper than sharp_deg become sharp edges, sharper than seam_deg also seams, plus one meridian seam."""
    ax = Vector(axis).normalized(); o = Vector(origin); u = ax.orthogonal().normalized()
    if abs(ax.z) < .9: u = (Vector((0, 0, -1))+ax*ax.z).normalized()        # meridian seam at the bottom
    w = ax.cross(u); P = [Vector(p) for p in profile]; F = []; rows = []; m = len(P)
    for s, r in P:
        if r <= 1e-9: rows.append([bm.verts.new(o+ax*s)]*seg)
        else: rows.append([bm.verts.new(o+ax*s+(u*cos(tau*i/seg)+w*sin(tau*i/seg))*r) for i in range(seg)])
    for k in range(m if closed else m-1):
        A, B = rows[k], rows[(k+1) % m]
        for i in range(seg): _face(bm, (A[i], A[(i+1) % seg], B[(i+1) % seg], B[i]), F)
        _flag(bm, A[0], B[0], seam=True)
    for k in range(m):
        R = rows[k]
        if R[0] is R[1]: continue
        end = not closed and k in (0, m-1)
        if end: _face(bm, R[::-1] if k == 0 else R, F); ang = 180
        else:
            a, b = P[k]-P[k-1], P[(k+1) % m]-P[k]; ang = degrees(a.angle(b)) if a.length and b.length else 0
        for i in range(seg): _flag(bm, R[i], R[(i+1) % seg], ang > sharp_deg, ang > seam_deg)
    bmesh.ops.recalc_face_normals(bm, faces=F); bm.normal_update(); _outward(bm, F, True); bm.normal_update()
    return F


def tire(bm, center, radius, width, rim, axis=(0, 1, 0), grooves=3, groove_w=0.012, groove_d=0.008, seg=40, shoulder=0.22):
    """Aircraft tire: round sidewalls, slightly crowned tread with circumferential grooves, open bore of radius `rim`."""
    h = width/2; H = radius-rim; sh = shoulder*H; tw = h*.74; P = []
    P += [(-h*.70, rim), (-h*.86, rim+.10*H), (-h*.98, rim+.32*H), (-h, rim+.50*H), (-h*.97, rim+.68*H), (-h*.88, rim+.86*H)]
    crown = lambda s: radius-sh*.25*(s/tw)**2
    P.append((-tw, crown(tw)))
    for g in range(grooves):
        c = tw*(2*(g+1)/(grooves+1)-1); e = groove_w/2
        P += [(c-e, crown(c)), (c-e*.6, crown(c)-groove_d), (c+e*.6, crown(c)-groove_d), (c+e, crown(c))]
    P.append((tw, crown(tw))); P += [(-s, r) for s, r in P[5::-1]]
    return revolve(bm, P, seg, center, axis, closed=True, sharp_deg=40, seam_deg=200)


def hub(bm, center, rim, width, axis=(0, 1, 0), dish=0.35, seg=32, bore=0.25):
    """Simple closed wheel: rim flange, dished web, raised axle boss, same on both sides. Slightly larger than the tire
    bore on purpose, so that the parts interpenetrate instead of touching."""
    h = width/2; r = rim*1.01; d = h*dish
    half = [(h*.55, 0), (h*.55, r*bore*.8), (h*.50, r*bore), (h-d-h*.25, r*bore*1.05), (h-d-h*.25, r*.62), (h*.66, r*.86),
            (h*.78, r*.90), (h*.78, r*1.06), (h*.70, r*1.08), (h*.64, r)]
    return revolve(bm, half+[(-s, q) for s, q in half[::-1]], seg, center, axis)


def box(bm, center, size, r=0.0, seg=2):
    """Box (x, y, z sizes); r rounds the four edges parallel to X."""
    c = Vector(center); x, y, z = size
    ring = lambda s: [c+Vector((s*x/2, a, b)) for a, b in rect(y, z, r, seg)]
    return loft(bm, [ring(-1), ring(1)], sharp=() if r else range(4))


def bridge(bm, A, B, sharp=False):
    """Quads between two open vert loops of equal count (nearest start, best direction): joins open lofts. Call
    fix_outward(bm) afterwards when everything is closed."""
    n = len(A)
    if n != len(B): raise RlibError(f'bridge: {n} != {len(B)}')
    best = min(((sum((A[i].co-B[(s+d*i) % n].co).length for i in range(n)), s, d) for s in range(n) for d in (1, -1)))
    _, s, d = best; F = []; C = [B[(s+d*i) % n] for i in range(n)]
    for i in range(n): _face(bm, (A[i], A[(i+1) % n], C[(i+1) % n], C[i]), F)
    if sharp:
        for R in (A, C):
            for i in range(n): _flag(bm, R[i], R[(i+1) % n], True, True)
    return F


def fix_outward(bm):
    """Make winding consistent and outward for every connected closed shell."""
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for s in shells(bm):
        if all(e.is_manifold for f in s for e in f.edges) and _volume(s) < 0: bmesh.ops.reverse_faces(bm, faces=s)
    bm.normal_update()


def join(bm, other, free=True):
    """Append another bmesh as extra shells (parts may interpenetrate: that is fine and cheaper than a boolean)."""
    me = bpy.data.meshes.new('_join'); other.to_mesh(me); bm.from_mesh(me); bpy.data.meshes.remove(me)
    if free: other.free()
    bm.normal_update()
    return bm


def mirrored(bm):
    """New bmesh mirrored to the other side (y -> -y), normals still outward."""
    b = bm.copy(); bmesh.ops.scale(b, vec=(1, -1, 1), verts=list(b.verts)); bmesh.ops.reverse_faces(b, faces=list(b.faces))
    b.normal_update(); return b


def transform(bm, matrix):
    bmesh.ops.transform(bm, matrix=matrix, verts=list(bm.verts)); bm.normal_update(); return bm


def bvh(bm):
    bm.verts.ensure_lookup_table(); return BVHTree.FromBMesh(bm)


def project_ring(ring, tree, direction, offset=0.0):
    """Drop ring points along `direction` onto a surface (tree = bvh(body)); offset + = stop short, - = sink in. For root
    fairings and pylon feet: loft [wing ring, project_ring(scaled ring, tree, d, -0.02)] so the foot follows the body."""
    d = Vector(direction).normalized(); out = []
    for p in ring:
        p = Vector(p); h = tree.ray_cast(p-d*.001, d)[0]
        if h is None: raise RlibError(f'project_ring: no surface from {tuple(round(c, 3) for c in p)} along {tuple(d)}')
        out.append(h-d*offset)
    return out


# ---------------------------------------------------------------- 4. cutting (planes = [(point, outward normal)], convex region)
class Hinge:
    """Hinge line: p0, p1 (world), axis (unit p0 -> p1), mid; .matrix() = pivot frame with local Y on the hinge line."""
    def __init__(s, p0, p1): s.p0, s.p1 = Vector(p0), Vector(p1); s.axis = (s.p1-s.p0).normalized(); s.mid = (s.p0+s.p1)/2

    def matrix(s, x=(1, 0, 0)):
        y = s.axis; X = Vector(x); X = (X-y*X.dot(y)).normalized()
        return Matrix.Translation(s.p0) @ Matrix((X, y, X.cross(y))).transposed().to_4x4()

    def __repr__(s): return f'Hinge({tuple(round(c, 4) for c in s.p0)} -> {tuple(round(c, 4) for c in s.p1)})'


def _clip_area(poly, planes):
    p = [v.co.copy() for v in poly.verts]
    for o, n in planes:
        q = []
        for a, b in zip(p, p[1:]+p[:1]):
            da, db = (a-o).dot(n), (b-o).dot(n)
            if da <= 0: q.append(a)
            if da*db < 0: q.append(a.lerp(b, da/(da-db)))
        p = q
        if len(p) < 3: return 0.0
    return sum(((p[i]-p[0]).cross(p[i+1]-p[0]) for i in range(1, len(p)-1)), Vector()).length/2


def _snap(verts, o, n, tol=3e-4):
    """Verts closer than 0.3 mm to a cut plane move onto it: no slivers, no ambiguous edges."""
    for v in verts:
        d = (v.co-o).dot(n)
        if d and abs(d) < tol: v.co -= n*d


def _imprint(bm, planes, accept):
    """Cut the outline of a convex region into the skin (only faces it touches); return the faces inside."""
    for o, n in planes:
        bm.normal_update()
        fs = [f for f in bm.faces if accept(f) and _clip_area(f, planes) > 1e-9]
        _snap({v for f in fs for v in f.verts}, o, n)
        geom = list({e for f in fs for e in f.edges})+list({v for f in fs for v in f.verts})+fs
        bmesh.ops.bisect_plane(bm, geom=geom, dist=EPS, plane_co=o, plane_no=n)
    bm.normal_update()
    ins = lambda f: all((v.co-o).dot(n) < 20*EPS for v in f.verts for o, n in planes)
    got = [f for f in bm.faces if accept(f) and ins(f) and _clip_area(f, planes) > 1e-10]
    if not got: raise RlibError('cut: the outline does not touch the surface')
    for f in list(bm.faces): f.smooth = True
    return got


def _loops(edges):
    """Ordered vert loops / chains from an edge set."""
    adj = {}
    for e in edges:
        a, b = e.verts; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    bad = [v for v, l in adj.items() if len(l) > 2]
    if bad: raise RlibError(f'cut: outline touches itself at {tuple(round(c, 3) for c in bad[0].co)}')
    left = set(adj); out = []
    while left:
        s = next((v for v in left if len(adj[v]) == 1), None) or next(iter(left)); ch = [s]; left.discard(s)
        while True:
            nx = next((v for v in adj[ch[-1]] if v in left), None)
            if nx is None: break
            ch.append(nx); left.discard(nx)
        out.append(ch)
    return out


def cut_control(bm, y0, y1, hinge0, hinge1, gap=0.008, side_gap=0.006, nose=0.8, nose_seg=4, normal=None):
    """Cut a trailing-edge surface (flap, aileron, ruddervator) out of a CLOSED wing bmesh. Returns (surface bmesh, Hinge).
    y0 < y1 = side cuts (planes at constant y; pass normal=(span direction) for side cuts square to a canted tail: then
    y0 / y1 are distances along it). hinge0 / hinge1 = (x, y, z) points of the cut line at y0 / y1: the cut is the plane
    through that line and the thickness direction. The wing keeps one closed solid with a real slot; the surface is its
    own closed solid with a rounded nose (nose = nose radius / local half thickness; 0 = flat) and `gap` to the slot."""
    S = Vector(normal or (0, 1, 0)).normalized(); h0, h1 = Vector(hinge0), Vector(hinge1); X = Vector((-1, 0, 0))
    line = (h1-h0).normalized(); thick = X.cross(S).normalized(); aftn = thick.cross(line).normalized()
    if aftn.dot(X) < 0: aftn = -aftn
    inside = lambda grow, shift: [(S*(y0-grow), -S), (S*(y1+grow), S), (h0+X*shift, -aftn)]
    # movable part: exact piece of the solid, planes first, then caps
    s = bm.copy()
    for o, n in inside(-side_gap, 0):
        _snap(s.verts, o, n); bm2 = list(s.verts)+list(s.edges)+list(s.faces)
        r = bmesh.ops.bisect_plane(s, geom=bm2, dist=EPS, plane_co=o, plane_no=n, clear_outer=True)
        ed = [e for e in s.edges if e.is_boundary]
        for ch in _loops(ed): F = []; _face(s, ch, F)
        for e in ed: e.smooth = False; e.seam = True
    s.normal_update(); fix_outward(s)
    if len(s.faces) < 5: raise RlibError('cut_control: nothing left in the cut region')
    front = [f for f in s.faces if f.normal.dot(aftn) < -.99 and all(abs((v.co-h0).dot(aftn)) < 20*EPS for v in f.verts)]
    if not front: raise RlibError('cut_control: hinge line does not pass through the wing')
    fv = {v for f in front for v in f.verts}
    span = lambda v: v.co.dot(S); zz = lambda v: (v.co-h0).dot(thick)

    def halves(vs):                                             # split into upper / lower chains ordered along the span
        lo, hi = min(map(span, vs)), max(map(span, vs)); mids = []
        for q in (lo, hi):
            e = [v for v in vs if abs(span(v)-q) < 1e-3]; mids.append((q, (min(map(zz, e))+max(map(zz, e)))/2))
        (a, za), (b, zb) = mids; mid = lambda v: za+(zb-za)*(span(v)-a)/(b-a)
        return [sorted((v for v in vs if (zz(v) > mid(v)) == up), key=span) for up in (True, False)]
    U, D = halves(fv); at = lambda ch, q: _on_chain(ch, q, span)
    p = [(at(U, q)+at(D, q))/2 for q in (span(U[0]), span(U[-1]))]; hinge = Hinge(*p)
    tmax = max((at(U, span(v))-at(D, span(v))).length/2 for v in U)
    if nose > 0:                                                # replace the flat front with a rounded nose
        bmesh.ops.delete(s, geom=front, context='FACES_ONLY')
        rows = []
        for q in (span(v) for v in U):
            a, b = at(U, q), at(D, q); m = (a+b)/2; h = (a-b)/2; r = h.length*nose
            rows.append([m+h*cos(pi*k/(2*nose_seg))-X*(r*sin(pi*k/(2*nose_seg))) for k in range(1, 2*nose_seg)])
        G = [[u]+[s.verts.new(c) for c in row] for u, row in zip(U, rows)]; F = []
        for A, B in zip(G, G[1:]):
            for k in range(len(A)-1): _face(s, (A[k], A[k+1], B[k+1], B[k]), F)
        last = [g[-1] for g in G]; i = j = 0                    # stitch last nose row to the lower chain (counts may differ)
        while i < len(last)-1 or j < len(D)-1:
            if j == len(D)-1 or (i < len(last)-1 and span(last[i+1]) <= span(D[j+1])+1e-6):
                if i < len(last)-1 and j < len(D)-1 and abs(span(last[i+1])-span(D[j+1])) < 1e-3:
                    _face(s, (last[i], D[j], D[j+1], last[i+1]), F); i += 1; j += 1
                else: _face(s, (last[i], D[j], last[i+1]), F); i += 1
            else: _face(s, (last[i], D[j], D[j+1]), F); j += 1
        for g, d in ((G[0], D[0]), (G[-1], D[-1])):             # side walls: merge the nose half disc into the side face
            f0 = _face_n(s, g+[d]); e = s.edges.get((g[0], d)); other = [f for f in e.link_faces if f is not f0]
            for a, b in zip(g, g[1:]+[d]): _flag(s, a, b, True, True)
            if other: e.smooth = True; bmesh.utils.face_join([f0, other[0]])
        for ch in (U, D):                                       # the skin runs smoothly into the nose
            for a, b in zip(ch, ch[1:]): _flag_clear(s, a, b)
        fix_outward(s)
    # slot in the wing
    pl = inside(0, -(tmax*nose+gap)); accept = lambda f: True
    got = _imprint(bm, pl, accept); keep = {v for f in got for v in f.verts}
    bmesh.ops.delete(bm, geom=got, context='FACES'); rim = [e for e in bm.edges if e.is_boundary]
    tris = []
    ends = {}
    for k, (o, n) in enumerate(pl):
        on = [e for e in rim if all(abs((v.co-o).dot(n)) < 20*EPS for v in e.verts)]
        if not on: raise RlibError(f'cut_control: side plane {k} misses the wing (check y0 / y1 / hinge points)')
        tris.append(_loops(on))
    for chs in tris:
        if len(chs) == 1: ring = chs[0]
        elif len(chs) == 2:
            a, b = chs; ring = a+(b if (a[-1].co-b[0].co).length < (a[-1].co-b[-1].co).length else b[::-1])
        else: raise RlibError('cut_control: cut outline is broken up; add a wing ring near the side cuts')
        F = []; _face(bm, ring, F)
        for a, b in zip(ring, ring[1:]+ring[:1]): _flag(bm, a, b, True, True)
    if any(e.is_boundary for e in bm.edges): raise RlibError('cut_control: slot did not close')
    fix_outward(bm)
    return s, hinge


def _face_n(bm, vs):
    f = bm.faces.new(vs); f.smooth = True; return f


def _flag_clear(bm, a, b):
    e = bm.edges.get((a, b))
    if e: e.smooth = True; e.seam = False


def _on_chain(ch, q, span):
    if q <= span(ch[0]): return ch[0].co.copy()
    for a, b in zip(ch, ch[1:]):
        if q <= span(b): return a.co.lerp(b.co, (q-span(a))/max(span(b)-span(a), 1e-12))
    return ch[-1].co.copy()


def _prism(outline, direction, inset=0.0):
    """Convex outline (3D points; the coordinate along `direction` is ignored) -> side planes, moved inward by inset."""
    d = Vector(direction).normalized(); P = [Vector(p) for p in outline]; P = [p-d*p.dot(d) for p in P]
    c = sum(P, Vector())/len(P); out = []
    for a, b in zip(P, P[1:]+P[:1]):
        n = (b-a).cross(d).normalized(); n = n if n.dot(a-c) > 0 else -n; out.append((a-n*inset, n))
    if any((p-o).dot(n) > 1e-6 for p in P for o, n in _planes0(P, d, c)): raise RlibError('cut outline must be convex')
    return out


def _planes0(P, d, c):
    for a, b in zip(P, P[1:]+P[:1]):
        n = (b-a).cross(d).normalized(); yield a, (n if n.dot(a-c) > 0 else -n)


def _rim(faces):
    s = set(faces); return [e for f in faces for e in f.edges if sum(g in s for g in e.link_faces) == 1]


def cut_well(bm, outline, direction, depth, taper=0.0, floor='flat'):
    """Closed pocket in a closed shell: gear well, spoiler or panel recess. outline = convex polygon seen along `direction`
    (outward: (0,0,-1) for a belly, (0,0,1) for a wing's top); only skin facing `direction` is cut.
    floor 'flat': plane `depth` inside the highest rim point; 'offset': the removed skin moved in by depth (shallow
    pockets: spoilers, panels). taper = floor shrink (0..1). Returns the floor faces (give them a dark material index)."""
    d = Vector(direction).normalized(); got = _imprint(bm, _prism(outline, d), lambda f: f.normal.dot(d) > .05)
    lp = _loops(_rim(got)); F = []
    if len(lp) != 1: raise RlibError('cut_well: outline leaves the surface or touches another opening')
    R = lp[0]
    if floor == 'offset':
        vs = {v for f in got for v in f.verts}; nv = {v: bm.verts.new(v.co-d*depth) for v in vs}
        for f in got: _face(bm, [nv[v] for v in f.verts], F)
    else:
        top = min(v.co.dot(d) for v in R)-depth
        nv = {v: bm.verts.new(v.co+d*(top-v.co.dot(d))) for v in R}; _face(bm, [nv[v] for v in R], F)
    if taper:
        c = sum((v.co for v in nv.values()), Vector())/len(nv)
        for v in nv.values(): w = v.co-c; w -= d*w.dot(d); v.co -= w*taper
    fl = list(F); bmesh.ops.delete(bm, geom=got, context='FACES')
    for i in range(len(R)):
        a, b = R[i], R[(i+1) % len(R)]; _face(bm, (a, b, nv[b], nv[a]), F); _flag(bm, a, b, True, True); _flag(bm, nv[a], nv[b], True, True)
    P = [Vector(p) for p in outline]                            # vertical corner edges are sharp too
    for v in R:
        if any(((v.co-p)-d*(v.co-p).dot(d)).length < 1e-3 for p in P): _flag(bm, v, nv[v], True, True)
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); fix_outward(bm)
    return fl


def cut_door(src, outline, direction, thick=0.02, gap=0.004, hinge_edge=None, bevel=0.0):
    """Door / panel that fits cut_well(outline): exact copy of the skin inside the outline shrunk by gap, given real
    thickness (outer skin + inner skin + edges). src = a copy of the shell made BEFORE cut_well (`skin = bm.copy()`).
    For two leaves over one well call it twice with half outlines. hinge_edge = i: outline edge i -> i+1 is the hinge.
    bevel > 0: inner skin shrinks by that much. Returns (door bmesh, Hinge or None)."""
    d = Vector(direction).normalized(); s = src.copy(); pl = _prism(outline, d, gap)
    got = _imprint(s, pl, lambda f: f.normal.dot(d) > .05); g = set(got)
    bmesh.ops.delete(s, geom=[f for f in s.faces if f not in g], context='FACES'); s.normal_update()
    skin = list(s.faces); lp = _loops([e for e in s.edges if e.is_boundary])
    if len(lp) != 1: raise RlibError('cut_door: outline leaves the surface')
    R = lp[0]; F = []; nv = {}; rim = set(R)
    for v in list(s.verts):
        n = v.normal.copy()
        if v in rim:                                            # stay inside the outline: move straight in, sheared
            n = d*(1/max(d.dot(n), .4))
        q = v.co-n*thick
        if bevel and v in rim:
            for o, pn in pl:
                if abs((v.co-o).dot(pn)) < 20*EPS: q -= pn*bevel
        nv[v] = q
    nv = {v: s.verts.new(q) for v, q in nv.items()}
    sh = [(e.verts[0], e.verts[1]) for e in s.edges if not e.smooth]
    for f in skin: _face(s, [nv[v] for v in reversed(f.verts)], F)
    for a, b in sh: _flag(s, nv[a], nv[b], True)
    for i in range(len(R)):
        a, b = R[i], R[(i+1) % len(R)]; _face(s, (a, b, nv[b], nv[a]), F)
        _flag(s, a, b, True, True); _flag(s, nv[a], nv[b], True, True)
    for v in R:
        if sum(abs((v.co-o).dot(n)) < 20*EPS for o, n in pl) >= 2: _flag(s, v, nv[v], True, True)
    fix_outward(s); h = None
    if hinge_edge is not None:
        t = bvh(src); a, b = Vector(outline[hinge_edge]), Vector(outline[(hinge_edge+1) % len(outline)]); pts = []
        c = sum((Vector(p) for p in outline), Vector())/len(outline)
        for p in (a, b):
            p = p.lerp(c, .002); base = p-d*p.dot(d)
            hit = t.ray_cast(base+d*50, -d)[0]
            if hit is None: raise RlibError('cut_door: hinge edge is off the surface')
            pts.append(hit)
        h = Hinge(*pts)
    return s, h


def cut_spoiler(bm, outline, thick=0.012, gap=0.004, depth=0.03, direction=(0, 0, 1), hinge_edge=0):
    """Upper-surface spoiler: shallow pocket in the wing + separate solid panel. Returns (panel bmesh, Hinge)."""
    skin = bm.copy(); cut_well(bm, outline, direction, depth, floor='offset')
    r = cut_door(skin, outline, direction, thick, gap, hinge_edge); skin.free(); return r


# ---------------------------------------------------------------- 5. shading, objects
def sharp_by_angle(bm, deg=35.0):
    """Mark edges sharper than deg (adds to explicit marks, never removes). This replaces auto smooth / Smooth by Angle."""
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > radians(deg): e.smooth = False


def material(name, color=(.55, .57, .59), rough=.6, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; m.diffuse_color = (*color, 1)
    s = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    s.inputs['Base Color'].default_value = (*color, 1); s.inputs['Roughness'].default_value = rough
    s.inputs['Metallic'].default_value = metal; return m


def make_object(name, bm, mat=None, parent=None, pivot=None, sharp_deg=None, free=True):
    """bmesh -> linked object, all faces smooth, sharp edges as marked (+ sharp_by_angle when sharp_deg is given).
    pivot = Vector or Matrix (Hinge.matrix()): the object's origin / frame; the mesh stays where it was in the world.
    parent: kept in place (world transform unchanged). mat = material or list (face.material_index)."""
    if not NAME_RE.match(name): raise RlibError(f'object name {name!r} breaks the rule mq25_<family>_<part>')
    if name in bpy.data.objects: raise RlibError(f'object {name!r} exists already')
    if sharp_deg: sharp_by_angle(bm, sharp_deg)
    for f in bm.faces: f.smooth = True
    M = Matrix() if pivot is None else pivot.copy() if isinstance(pivot, Matrix) else Matrix.Translation(pivot)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); me.transform(M.inverted()); me.update()
    if free: bm.free()
    for m in (mat if isinstance(mat, (list, tuple)) else [mat] if mat else []): me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent:
        bpy.context.view_layer.update(); o.parent = parent; M = parent.matrix_world.inverted() @ M
    o.matrix_basis = M; bpy.context.view_layer.update()
    return o


def normals_from(obj, src, max_dist=0.002, max_deg=25.0):
    """Give obj the smooth normals of the uncut skin `src` (bmesh kept from before the cuts) wherever obj still lies on it:
    no shading step around closed doors, spoilers and slots. Call after make_object. Custom split normals: exported."""
    me = bpy.data.meshes.new('_src'); src.to_mesh(me); me.calc_loop_triangles(); T = [tuple(t.vertices) for t in me.loop_triangles]
    V = [v.co.copy() for v in me.vertices]; N = [n.vector.copy() for n in me.corner_normals]; Lp = [tuple(t.loops) for t in me.loop_triangles]
    tree = BVHTree.FromPolygons(V, T); m = obj.data; W = obj.matrix_world; R = W.to_3x3(); Ri = R.inverted()
    out = [n.vector.copy() for n in m.corner_normals]; lim = cos(radians(max_deg)); hit = 0
    from mathutils.interpolate import poly_3d_calc
    for p in m.polygons:
        pn = (R @ p.normal).normalized(); c = W @ p.center
        for li in p.loop_indices:
            q = W @ m.vertices[m.loops[li].vertex_index].co; q = q.lerp(c, .001)
            loc, _, i, dist = tree.find_nearest(q, max_dist)
            if loc is None: continue
            w = poly_3d_calc([V[k] for k in T[i]], loc); n = sum((N[l]*k for l, k in zip(Lp[i], w)), Vector())
            if n.length < .1: continue
            n.normalize()
            if n.dot(pn) > lim: out[li] = (Ri @ n).normalized(); hit += 1
    m.normals_split_custom_set(out); m.update(); bpy.data.meshes.remove(me); return hit


# ---------------------------------------------------------------- 6. checks
def shells(bm):
    left = set(bm.faces); out = []
    while left:
        st = [left.pop()]; s = []
        while st:
            f = st.pop(); s.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left: left.discard(g); st.append(g)
        out.append(s)
    return out


def _inside_out(faces, samples=400):
    """Share (by count) of sampled faces whose outside is really inside: parity of ray hits against their own shell."""
    vs = {}; T = []
    for f in faces:                                             # real triangulation: quads of a loft are not flat
        P = [v.co for v in f.verts]; ix = [vs.setdefault(v, len(vs)) for v in f.verts]
        if len(P) == 4: T += [(ix[0], ix[1], ix[2]), (ix[0], ix[2], ix[3])]
        elif len(P) == 3: T.append(tuple(ix))
        else: T += [tuple(ix[i] for i in t) for t in tessellate_polygon([P])]
    V = [v.co.copy() for v in vs]; tree = BVHTree.FromPolygons(V, T); step = max(1, len(T)//samples); bad = n = 0; where = None
    jit = Vector((.0131, .0237, .0173)); fn = {}
    for f in faces:
        for v in f.verts: fn[vs[v]] = fn.get(vs[v], Vector())+f.normal
    for t in T[::step]:
        a, b, c = (V[i] for i in t); m = (b-a).cross(c-a)
        if m.length < 2e-7: continue
        m.normalize()
        if len(T) and m.dot(fn[t[0]]+fn[t[1]]+fn[t[2]]) < 0: m = -m      # tessellate_polygon does not keep the winding
        p = (a+b+c)/3+m*2e-5; d = (m+jit).normalized(); k = 0; n += 1
        while k < 200:
            h = tree.ray_cast(p, d)[0]
            if h is None: break
            k += 1; p = h+d*2e-5
        if k % 2: bad += 1; where = where or (a+b+c)/3
    return (bad/n if n else 0.0), where


def check_object(obj, open_ok=False, outward=None, doubles=1e-5, raises=True):
    """Raise RlibError with every problem found: loose parts, edges not shared by exactly 2 faces, inconsistent winding,
    zero-area faces, doubles, shells with volume <= 0 (inside out), locally inverted skin (ray test), leftover modifiers or
    scale. open_ok=True for deliberate open shells: boundary edges are allowed and `outward` (a point the shell must face
    AWAY from, world; default the object's centroid) is tested instead. Returns a dict of numbers."""
    me = obj.data; bm = bmesh.new(); bm.from_mesh(me); bm.transform(obj.matrix_world)
    if obj.matrix_world.determinant() < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update(); E = []; at = lambda v: '(%.3f, %.3f, %.3f)' % tuple(v)
    mid = lambda e: at((e.verts[0].co+e.verts[1].co)/2)
    if not bm.faces: E.append('no faces')
    if obj.modifiers: E.append(f'has modifiers {[m.name for m in obj.modifiers]} (exporter would evaluate them: apply)')
    if any(abs(s-1) > 1e-5 for s in obj.matrix_world.to_scale()): E.append('scale is not 1')
    if any(c != c or abs(c) > 1e4 for v in bm.verts for c in v.co): E.append('NaN / huge coordinates')
    l = [v for v in bm.verts if not v.link_faces]
    if l: E.append(f'{len(l)} loose verts')
    b = [e for e in bm.edges if len(e.link_faces) < 2]; x = [e for e in bm.edges if len(e.link_faces) > 2]
    if b and not open_ok: E.append(f'{len(b)} open edges (hole), first at {mid(b[0])}')
    if x: E.append(f'{len(x)} edges with 3+ faces, first at {mid(x[0])}')
    w = [e for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous]
    if w: E.append(f'{len(w)} edges with flipped neighbours, first at {mid(w[0])}')
    z = [f for f in bm.faces if f.calc_area() < 1e-9]
    if z: E.append(f'{len(z)} zero-area faces, first at {at(z[0].calc_center_median())}')
    warn = []; S = shells(bm) if not x else []
    for s in S:                                                 # doubles inside one shell only: separate shells may touch
        vs = list({v for f in s for v in f.verts}); r = bmesh.ops.find_doubles(bm, verts=vs, dist=doubles)['targetmap']
        if r: E.append(f'{len(r)} doubled verts, first at {at(next(iter(r)).co)}')
    for s in S:
        c = at(sum((f.calc_center_median() for f in s), Vector())/len(s))
        if any(len(e.link_faces) < 2 for f in s for e in f.edges):
            if not open_ok: continue
            o = Vector(outward) if outward is not None else sum((f.calc_center_median() for f in s), Vector())/len(s)
            k = sum(f.calc_area()*(1 if f.normal.dot(f.calc_center_median()-o) > 0 else -1) for f in s)
            if k <= 0: E.append(f'open shell near {c} faces inward')
        else:
            v = _volume(s)
            if v <= 1e-12: E.append(f'shell near {c} is inside out or flat (signed volume {v:.2e})')
            elif not w:
                q, p = _inside_out(s)
                if q > .05: E.append(f'{q:.0%} of the shell near {c} is locally inside out / self-crossing, first at {at(p)}')
                elif q > 0: warn.append(f'{q:.1%} self-crossing near {at(p)}')
    me.calc_loop_triangles(); tris = len(me.loop_triangles)
    r = dict(name=obj.name, tris=tris, verts=len(me.vertices), shells=len(S), open=len(b), warn=warn,
             sharp=sum(not e.smooth for e in bm.edges), volume=sum(_volume(s) for s in S) if not b else None, errors=E)
    bm.free()
    if E and raises: raise RlibError(f'check_object {obj.name}: '+'; '.join(E))
    return r


SHELL_NAMES = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX', 'HOOK', 'WHEEL_F', 'WHEEL_L', 'WHEEL_R', 'LAUNCH_BAR'}


def is_visual(o):
    if o.type != 'MESH' or o.name.split('.')[0] in SHELL_NAMES or o.name.endswith('_collision') or not len(o.data.polygons): return False
    return True


def check_scene(open_ok=(), prefix='mq25_', raises=True, budget=None):
    """check_object over every visual mesh (not collision shells, not light points). open_ok = names (or {name: point})
    of deliberate open shells. Prints the table, then raises once with all failures."""
    rows = [check_object(o, o.name in open_ok, open_ok.get(o.name) if isinstance(open_ok, dict) else None, raises=False)
            for o in sorted(bpy.data.objects, key=lambda o: o.name) if is_visual(o) and o.name.startswith(prefix)]
    print(f'{"object":34} {"tris":>7} {"verts":>7} {"shells":>6} {"sharp":>6} {"volume m3":>10}  state')
    for r in rows:
        v = '-' if r['volume'] is None else f'{r["volume"]:.4f}'
        st = 'FAIL '+'; '.join(r['errors']) if r['errors'] else 'ok'+(' (open)' if r['open'] else '')+(' warn '+'; '.join(r['warn']) if r['warn'] else '')
        print(f'{r["name"]:34} {r["tris"]:7} {r["verts"]:7} {r["shells"]:6} {r["sharp"]:6} {v:>10}  {st}')
    t = sum(r['tris'] for r in rows); bad = [r for r in rows if r['errors']]
    print(f'TOTAL {len(rows)} objects, {t} triangles, {len(bad)} failing')
    if budget and t > budget: bad.append(dict(name='scene', errors=[f'{t} triangles > budget {budget}']))
    if bad and raises: raise RlibError('check_scene: '+' | '.join(f'{r["name"]}: '+'; '.join(r['errors']) for r in bad))
    return rows


def clear_scene():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.actions, bpy.data.cameras, bpy.data.lights):
        for d in list(c): c.remove(d)
