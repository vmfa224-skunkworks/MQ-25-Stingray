# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Where the MQ-25's lights sit on the NEW skin (contract amendment A1), found by ray casts on the built airframe.
Used by build_mq25_r.py (connectors BANO_1..5, contract_amend.json, lights_mq25_r.json) and lights_r.py (lens geometry), so
the three always agree. Blender axes: +X forward, +Y left, +Z up.
Wing fold (R3): every place is the SPREAD one whatever the scene's frame or the fold actions: the outer panel is read through its pivot's static
frame. ride() hangs a part on the folding panel."""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import layout as L, part_wing_tail as PW

BODY, WING, FIN = 'mq25_fuselage_body', PW.FOLD_OUTER['L'], 'mq25_wing_tail_finL'     # WING = the folding panel, it carries the tip
RIDERS = dict(BANO_1='L', BANO_2='R', nav_red='L', nav_green='R', slime_tipL='L', slime_tipR='R', mq25_fl_red='L', mq25_fl_rear_l='L',
              mq25_fl_green='R', mq25_fl_rear_r='R')                     # what sits on the outer panels, by connector / lens / strip / fake light name
PROUD = 0.020           # connectors stand this far off the skin
FAKE_PROUD = 0.050      # fake lights: as far as on 0.37, clear of the lens so the sprite is never buried
NAV_AFT = 0.10          # nav lens this far aft of the tip leading edge (the tip is about 45 mm thick there)
UP, DOWN = Vector((0, 0, 1)), Vector((0, 0, -1))
OLD_BANO = dict(BANO_1=(-.53, 11.45, .09), BANO_2=(-.53, -11.45, .09), BANO_3=(-7.62, 0, .36), BANO_4=(-.50, 0, -.66), BANO_5=(-2.0, 0, .67))
OLD_FAKE = dict(mq25_fl_red=(-.53, 11.5, .09), mq25_fl_green=(-.53, -11.5, .09), mq25_fl_rear_l=(-.60, 11.5, .09), mq25_fl_rear_r=(-.60, -11.5, .09),
                mq25_fl_white=(-7.66, 0, .36), mq25_fl_strobe_tail=(-7.44, 0, .40), mq25_fl_strobe_belly=(-.50, 0, -.68), mq25_fl_beacon_top=(-2.0, 0, .69))
# everything but the position is copied from ../lights_mq25.json (0.37)
_nav = dict(size=.55, luminance=133, cone=[45, 62]); _tail = dict(color='white', size=.68, luminance=133, yaw=180, cone=[55, 72])
FAKE = [('mq25_fl_red', dict(color='red', yaw=55, **_nav)), ('mq25_fl_green', dict(color='green', yaw=-55, **_nav)),
        ('mq25_fl_rear_l', _tail), ('mq25_fl_rear_r', _tail), ('mq25_fl_white', _tail),
        ('mq25_fl_strobe_tail', dict(color='white', size=1.26, luminance=167)), ('mq25_fl_strobe_belly', dict(color='white', size=1.26, luminance=167)),
        ('mq25_fl_beacon_top', dict(color='red', size=1.12, luminance=167))]


def pivot(side): return PW.fold_pivots()['LR'.index(side)]


def spread(side):
    """world matrix of the fold pivot with the wing spread (= its static frame: the pivot turns by 0 there)"""
    p = pivot(side); f = p.parent; M = f.matrix_basis.copy()
    if f.parent or any(abs(M[i][j]-f.matrix_world[i][j]) > 1e-6 for i in range(4) for j in range(4)) or p.location.length > 1e-9: raise RuntimeError(f'lightpos: {p.name} is not a plain turn inside a static frame')
    return M


def ride(o, side):
    """hang an object, modeled in world space at spread, on the folding panel: mesh into the pivot's space, or the empty's own matrix; parent-inverse
    stays identity (the exporter ignores it). Children of o move along."""
    Q = spread(side).inverted()
    if o.type == 'MESH':
        for r in o.matrix_basis:
            if abs(sum(abs(c) for c in r)-1) > 1e-6: raise RuntimeError(f'ride: {o.name} has a transform of its own')
        o.data.transform(Q); o.data.update()
        for c in o.children: c.matrix_basis = Q @ c.matrix_basis
    else: o.matrix_basis = Q @ o.matrix_basis
    o.parent = pivot(side); o.matrix_parent_inverse.identity(); bpy.context.view_layer.update()


class Skin:
    def __init__(s, name):
        o = bpy.data.objects[name]; me = o.data; q = o.parent
        M = spread(q.name[-1]) @ o.matrix_basis if q and q in PW.fold_pivots() else o.matrix_world
        s.name = name; s.V = [M @ v.co for v in me.vertices]; s.t = BVHTree.FromPolygons(s.V, [tuple(p.vertices) for p in me.polygons])

    def hit(s, origin, direction):
        """(point, outward normal) of the first skin met"""
        p, n, _, _ = s.t.ray_cast(Vector(origin), Vector(direction))
        if p is None: raise RuntimeError(f'lightpos: ray from {tuple(origin)} along {tuple(direction)} misses {s.name}')
        return p, n if n.dot(Vector(direction)) < 0 else -n


def mir(v): return Vector((v.x, -v.y, v.z))


def points():
    """name -> (skin point, normal) for the six lenses"""
    body, wing = Skin(BODY), Skin(WING); P = {}
    tip = max(v.y for v in wing.V); T = [v for v in wing.V if v.y > tip-.03]
    x = max(v.x for v in T)-NAV_AFT; near = [v.z for v in T if abs(v.x-x) < .06]
    p, _ = wing.hit((x, tip+1, (min(near)+max(near))/2), (0, -1, 0)); P['nav_red'] = (p, Vector((0, 1, 0)))
    P['nav_green'] = (mir(p), Vector((0, -1, 0)))
    x = L.TAIL_X                                            # nozzle top edge: first X (going forward) with a deck under the ray
    while body.t.ray_cast(Vector((x, .003, 3)), DOWN)[0] is None or body.hit((x, .003, 3), DOWN)[0].z < .45: x += .01
    P['nav_white'] = body.hit((x+.11, .003, 3), DOWN); P['strobe_tail'] = body.hit((x+.29, .003, 3), DOWN)
    P['strobe_belly'] = body.hit((-.50, .003, -3), UP); P['beacon_top'] = body.hit((-2.0, .003, 3), DOWN)
    for k in ('nav_white', 'strobe_tail', 'strobe_belly', 'beacon_top'):
        q, n = P[k]; P[k] = (Vector((q.x, 0, q.z)), Vector((n.x, 0, n.z)).normalized())
    return P


def connectors(P):
    """BANO_n -> position, 20 mm proud. BANO_4 / BANO_5 keep their X (A1): there the offset is vertical."""
    o = lambda k: P[k][0]+P[k][1]*PROUD
    return dict(BANO_1=o('nav_red'), BANO_2=o('nav_green'), BANO_3=o('nav_white'), BANO_4=P['strobe_belly'][0]+DOWN*PROUD, BANO_5=P['beacon_top'][0]+UP*PROUD)


def fake_lights(P):
    """the list add_fake_lights.py reads"""
    o = lambda k, d=(0, 0, 0): P[k][0]+P[k][1]*FAKE_PROUD+Vector(d)
    pos = dict(mq25_fl_red=o('nav_red'), mq25_fl_green=o('nav_green'), mq25_fl_rear_l=o('nav_red', (-.07, 0, 0)), mq25_fl_rear_r=o('nav_green', (-.07, 0, 0)),
               mq25_fl_white=o('nav_white'), mq25_fl_strobe_tail=o('strobe_tail'), mq25_fl_strobe_belly=P['strobe_belly'][0]+DOWN*FAKE_PROUD,
               mq25_fl_beacon_top=P['beacon_top'][0]+UP*FAKE_PROUD)
    return [dict(name=n, pos=[round(c, 4) for c in pos[n]], **k) for n, k in FAKE]


# ------------------------------------------------------------------ formation strips ("slimes"), Hornet-style (NOTES-slimes.md)
# Sizes = ED's F/A-18C strips x 15.5 / 17.06 (the two lengths). Layout = the owner's of 2026-12-16: fuselage side ahead of the wing
# root along the chine, outboard (= lower) fin face along the span, wingtip edge.
SLIME = dict(root=dict(x=1.170, length=.835, width=.050, cells=3, above_chine=.100),
             fin=dict(y=2.90, chord=.55, length=.817, width=.049, cells=3),            # chord station of the Hornet's fin strip
             tip=dict(x=-1.4875, length=.285, width=.043, cells=2))


def strips():
    """name -> rows of (point, normal) across a ribbon lying on the skin (left side), two rows per cell; row i / 2 = cell number"""
    body, wing, fin = Skin(BODY), Skin(WING), Skin(FIN); out = {}
    def rows(k, f):                                                                                          # second pass: exact length on the skin
        q = SLIME[k]; n = q['cells']*2; g = 1
        for _ in range(2):
            r = [[f((i/n-.5)*g, s*q['width']/2) for s in (-1, 0, 1)] for i in range(n+1)]; g *= q['length']/sum((b[1][0]-a[1][0]).length for a, b in zip(r, r[1:]))
        c, m = r[n//2][1]; d = (r[-1][1][0]-r[0][1][0]).normalized(); bow = max(abs((p-c).dot(m)-(p-c).dot(d)*d.dot(m)) for a in r for p, _ in a)
        if bow > .008: raise RuntimeError(f'lightpos: strip {k} does not lie on one smooth face ({bow*1000:.0f} mm out of flat)')
        out[k] = r
    r = SLIME['root']; x0, x1 = r['x']+r['length']/2, r['x']-r['length']/2                                   # straight, parallel to the chine
    def edge(x): return max((q[0].y, z) for z in [.15+.002*i for i in range(100)] for q in [body.t.ray_cast(Vector((x, 4, z)), Vector((0, -1, 0)))] if q[0])[1]
    za, zb = edge(x0)+r['above_chine'], edge(x1)+r['above_chine']
    def root(t, w):
        x = r['x']-t*r['length']; z = za+(zb-za)*(t+.5); n = body.hit((x, 4, z), (0, -1, 0))[1]
        return body.hit((x, 4, z+w*(n.y*n.y/(n.y*n.y+n.z*n.z))**.5), (0, -1, 0))                            # w measured on the sloping skin
    rows('root', root)
    f = SLIME['fin']; (xl, yl, zl), (xm, ym, zm), (a0, b0, _), (a1, b1, _) = L.FIN_ROOT_LE, L.FIN_TIP_LE, L.FIN_ROOT_TE, L.FIN_TIP_TE
    def mid(y): le = xl+(xm-xl)*(y-yl)/(ym-yl); return le-f['chord']*(le-(a0+(a1-a0)*(y-b0)/(b1-b0)))
    dy = f['length']/(1+((zm-zl)/(ym-yl))**2+(mid(3)-mid(2))**2)**.5                                         # y per strip length along the span
    rows('fin', lambda t, w: fin.hit((mid(f['y']+t*dy)-w, f['y']+t*dy, -9), (0, 0, 1)))
    q = SLIME['tip']; T = [wing.hit((q['x']-t*q['length'], L.HALF_SPAN-.012, h), (0, 0, d))[0].z for t in (-.5, .5) for h, d in ((9, -1), (-9, 1))]
    ca, cb = (T[0]+T[1])/2, (T[2]+T[3])/2                                                                    # middle of the tip edge at both ends
    rows('tip', lambda t, w: (wing.hit((q['x']-t*q['length'], 13, ca+(cb-ca)*(t+.5)+w), (0, -1, 0))[0], Vector((0, 1, 0))))
    return out
