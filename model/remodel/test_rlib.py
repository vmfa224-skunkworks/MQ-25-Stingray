# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Self test of rlib: blender -b --python-exit-code 1 -P test_rlib.py    (about 10 s; prints ALL PASS)"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, rlib as R
from mathutils import Vector, Matrix
R.clear_scene(); k = [0]; res = []
def obj(b, pivot=None, **kw): k[0] += 1; return R.make_object(f'mq25_test_{k[0]}', b, None, pivot=pivot, **kw)
def ok(name, f):
    try: f(); res.append((name, None))
    except Exception as e: res.append((name, f'{type(e).__name__}: {e}'))
def must_fail(name, b, word):
    try: R.check_object(obj(b)); res.append((name, 'NOT DETECTED'))
    except R.RlibError as e: res.append((name, None if word in str(e) else f'wrong message: {e}'))
def cube(): b = R.new(); R.box(b, (1, 2, 3), (1, 1, 1)); return b
def cyl(): b = R.new(); R.loft(b, [[Vector((x, p.x, p.y)) for p in R.circle(1, 24)] for x in (0, 1, 2, 3)], cap0='round', cap1='flat'); return b

# checker must catch broken meshes
b = cyl(); bmesh.ops.reverse_faces(b, faces=list(b.faces)); must_fail('inside out', b, 'inside out')
b = cyl(); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[5]], context='FACES'); must_fail('hole', b, 'open edges')
b = cyl(); b.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(b, faces=[b.faces[5]]); must_fail('one flipped face', b, 'flipped')
b = cyl(); b.verts.new((9, 9, 9)); must_fail('loose vert', b, 'loose')
b = cyl(); b.faces.ensure_lookup_table(); r = bmesh.ops.inset_region(b, faces=[b.faces[5]], thickness=0); must_fail('zero-area / doubled', b, 'zero-area')
b = R.new(); R.loft(b, [[Vector((x, p.x*s, p.y)) for p in R.circle(1, 24)] for x, s in ((0, 1), (1, 1), (2, 1), (1.2, .5), (.8, .4))]); 
b2 = cyl(); [setattr(v, 'co', Vector((v.co.x, v.co.y*(-1 if v.co.x > 1.5 else 1), v.co.z))) for v in b2.verts]; must_fail('bow-tie loft', b2, 'inside out'); b.free()
b = cube(); bmesh.ops.delete(b, geom=list(b.faces)[:1], context='FACES')
ok('open shell flagged', lambda: R.check_object(obj(b), open_ok=True))
b = cube(); bmesh.ops.delete(b, geom=list(b.faces)[:1], context='FACES'); bmesh.ops.reverse_faces(b, faces=list(b.faces))
def f():
    try: R.check_object(obj(b), open_ok=True)
    except R.RlibError: return
    raise Exception('inward open shell NOT DETECTED')
ok('open shell inward', f)

# control-surface cuts over many wings
random.seed(3)
for t in range(120):
    def f():
        sw = random.uniform(-1.5, .2); c1 = random.uniform(.5, 1.6); dz = random.uniform(-.3, .5); tw = random.uniform(-3, 3)
        foil = random.choice([R.supercritical(random.uniform(.09, .15), .015, n=random.choice((14, 20, 28))), R.naca4('2412', n=16), R.naca4('0010', n=20)])
        w = R.new(); le = lambda y: Vector((sw*y/6, y, dz*y/6)); ch = lambda y: 1.8+(c1-1.8)*y/6
        n = random.choice((1, 6, 13, 24)); tw *= n > 1; R.loft(w, [R.place_airfoil(foil, le(y), ch(y), tw*y/6) for y in R.spread(0, 6, n)], sharp=(0, -1), cap1=random.choice(('flat', 'tip')))
        y0 = random.uniform(.2, 2.5); y1 = y0+random.uniform(.5, 3); q = random.uniform(.6, .82)
        p = lambda y: le(y)+Vector((-q*ch(y), 0, 0)); V0 = w.calc_volume()
        s, h = R.cut_control(w, y0, y1, p(y0), p(y1), nose=random.choice((0, .5, 1)))
        a, c = R.check_object(obj(w)), R.check_object(obj(s, h.matrix()))
        assert -.004*V0 < V0-a['volume']-c['volume'] < .06*V0, (n, V0, a['volume'], c['volume'])
    ok(f'cut_control {t}', f)

# canted V-tail with cuts square to the fin, both sides
def f():
    c = math.radians(42); S = Vector((0, math.cos(c), math.sin(c))); up = (0, -math.sin(c), math.cos(c)); foil = R.naca4('0009', 18)
    w = R.new(); le = lambda s: Vector((-5-.6*s, .4, .2))+S*s; o = Vector((0, .4, .2)).dot(S)
    R.loft(w, [R.place_airfoil(foil, le(s), 1.8-.25*s, up=up) for s in R.spread(0, 2.4, 10)], sharp=(0, -1), cap1='tip')
    p = lambda s: le(s)+Vector((-.68*(1.8-.25*s), 0, 0)); s, h = R.cut_control(w, o+.3, o+2.1, p(.3), p(2.1), normal=S)
    assert abs(h.axis.dot(S)) > .8; m = R.mirrored(s); [R.check_object(obj(x)) for x in (w, s, m)]
ok('V-tail ruddervator + mirror', f)

# doors on a chined body, random outlines, one leaf and two, also across the chine
for t in range(40):
    def f():
        b = R.new(); n = random.uniform(1, 1.6)
        R.loft(b, [[Vector((x, y, z)) for y, z in R.hull_section(1-.05*x*x, (.6, 2.2, n), (.5, 4, n), 64)] for x in R.spread(2, -2, random.choice((8, 30)))], sharp=(16, 48))
        s = b.copy(); a = random.uniform(-1.2, 0); q = random.uniform(-.55, 0); L = random.uniform(.4, 1.2); W = random.uniform(.2, .5); d = (0, 0, -1); k = random.uniform(0, .1)
        o = [(a, q, 0), (a+L, q+k, 0), (a+L, q+W+k, 0), (a, q+W, 0)]; m0, m1 = (a, q+W/2, 0), (a+L, q+W/2+k, 0)
        R.cut_well(b, o, d, .3); R.check_object(obj(b))
        for leaf in ([o[0], o[1], m1, m0], [m0, m1, o[2], o[3]]):
            D, h = R.cut_door(s, leaf, d, .02, .004, hinge_edge=0); assert R.check_object(obj(D, h.matrix()))['volume'] > .015*.004*.5
    ok(f'well + doors {t}', f)

# the rest
def f():
    b = cyl(); t = R.bvh(b); r = [Vector((1.5+.3*p.x, .3*p.y, 3)) for p in R.circle(1, 20)]; q = R.new()
    R.loft(q, [r, R.project_ring(r, t, (0, 0, -1), -.02)]); R.check_object(obj(q)); assert all(abs(v.co.z) < 3.01 for v in q.verts) if q.is_valid else 1
ok('project_ring', f)
def f():
    b = R.new(); c = lambda x, r: [Vector((x, p.x*r, p.y*r)) for p in R.circle(1, 20)]
    A = R.loft(b, [c(0, 1), c(1, 1)], cap1='open'); B = R.loft(b, [c(2, .7), c(3, .7)], cap0='open'); R.bridge(b, A.end1, B.end0); R.fix_outward(b); R.check_object(obj(b))
ok('open lofts + bridge', f)
def f():
    b = R.new(); R.tire(b, (0, 0, 0), .3, .2, .15); R.hub(b, (0, 0, 0), .15, .2); R.tube(b, [(1, 0, 0), (1, 0, 1), (1, 1, 1)], .03, bend=.1)
    R.revolve(b, [(0, 0), (.1, .2), (1, .3), (1.2, .25), (1.2, .2), (.9, .2)], origin=(3, 0, 0)); R.check_object(obj(b))
ok('tire hub tube revolve', f)
def f():
    f = R.table([(0, 1.), (1, 2.), (2, 2.), (5, 0.)], 'pchip'); assert max(f(i/20)[0] for i in range(101)) <= 2+1e-9
    for kd in ('linear', 'catmull', 'pchip', 'cubic'): g = R.table([(0, 1.), (1, 3.), (2, 2.)], kd); assert abs(g(1)[0]-3) < 1e-9
    r = R.hull_section(1, (.6, 2, 1), (.4, 4, 1), 48); assert abs(r[12].x-1) < 1e-6 and abs(r[12].y) < 1e-6 and abs(r[0].x)+abs(r[24].x) < 1e-6
ok('splines, section indices', f)
# what ED's exporter reads (mesh_builder.py: loops.foreach_get('normal')) = our corner normals incl. sharp edges and custom normals
def f():
    b = cyl(); s = b.copy(); o = obj(b); R.normals_from(o, s); m = o.data; n = [0.0]*(3*len(m.loops)); m.loops.foreach_get('normal', n)
    assert m.has_custom_normals and all((Vector(n[3*i:3*i+3])-c.vector).length < 1e-4 for i, c in enumerate(m.corner_normals))
    v = {}
    for l, c in zip(m.loops, m.corner_normals): v.setdefault(l.vertex_index, []).append(c.vector.copy())
    assert any((x-l[0]).length > .5 for l in v.values() for x in l), 'sharp rim lost'
ok('exporter normals', f)
bad = [r for r in res if r[1]]
for n, e in bad: print('FAIL', n, e)
print('Blender', bpy.app.version_string, len(res), 'tests', 'ALL PASS' if not bad else f'{len(bad)} FAILED')
if bad: raise SystemExit(1)
