# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, family hook (R5): arresting hook in a belly bay with doors, on the centerline.
blender -b -P part_hook.py -- --out DIR [--with fuselage,gear,wing_tail,store] [--check] [--force]   -> DIR/hook.blend (saved WITH the actions)
As on the real aircraft (ref/web2/pax_adn_tail.webp): a long white bay, pin at its front end, two short doors in front and two long ones behind.
Stowed, nothing lies below the skin. cut_bay(body_bm) cuts the bay into the body: part_fuselage.build calls it after the gear wells.
All on argument 25: doors 0 .. DOORS_BY open, arm ARM_FROM .. 1 down, doors stay open. animate(on) puts every action on or takes it off
(off = stowed and closed at every frame, for the paint stages); build() leaves them on.
Connectors hook_joint (fixed) and hook_point (on mq25_hook_pivot). --check: see check(). Notes: NOTES-hook.md"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from math import radians, degrees, atan2, sin, cos, pi, hypot
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import rlib as R, layout as L, part_gear as PG

PIVOT_X, TIP_X = -5.15, -7.10         # pin; end of the arm (throat of the shoe), stowed
DOWN_DEG = 59.0                       # swing from stowed to down. R5 had 76, sized for a nose-down approach; the game flies the ship approach nose UP (R6)
DOORS_BY, ARM_FROM = .15, .10         # argument 25: doors fully open; arm starts
LAG = .03                             # the left doors, which carry the seam seals, start later; the right ones are open this much earlier
BAY = dict(x0=-5.045, xm=-5.95, x1=-7.270, y=.170)      # opening: front, seam between the door pairs, aft end, half-width
DOOR_DEG = 108.0
CLEAR = .044                          # stowed hook over the belly skin: door 18 mm, its stiffeners to 30, air
ROOF, SIDE = .024, .030               # bay ceiling over the arm; least air beside the shoe (check)
ARM_W, ARM_H = (.098, .076), (.114, .070)      # width and depth: (pin end, shoe end)
EYE_W, FORK_T = .060, .020            # tongue of the arm between the two fork plates; thickness of a plate
SHOE_W, THROAT = .140, (.008, .061)   # width of the toe; hook_point: along the arm / off its center line
PITCHES = (-2, 0, 1.5, 3.7, 6, 8.5)   # aircraft pitch, nose up positive; measured on our type: 3.6 .. 3.9 in the groove, 8.5 at the touch
REACH = ((3.7, .45, .55), (1.5, .25, 9))         # (pitch, least, most depth of hook_point under the main wheels' ground plane, struts EXTENDED as on the approach)


class Belly:
    """height and slope of the uncut belly skin"""
    def __init__(s, skin): s.t = R.bvh(skin)
    def z(s, x, y=0.0):
        h = s.t.ray_cast(V((x, y, -5)), V((0, 0, 1)))[0]
        if h is None: raise R.RlibError(f'hook: no belly skin at X {x:.3f} y {y:.3f}')
        return h.z
    def up(s, x): return cos(atan2(s.z(x+.02)-s.z(x-.02), .04))


def geometry(B):
    """stowed pose, world space: pin and arm end on one straight line, as low in the bay as the doors allow; d along the arm, n off its center line
    toward the skin (forward when down); ceil = [(x, z)] of the bay ceiling, front to aft"""
    r = ARM_H[0]/2; P = V((PIVOT_X, 0, max(B.z(PIVOT_X+r*cos(t))-r*sin(t) for t in (-pi*k/12 for k in range(13)))+CLEAR))
    def lay(rise):
        d = V((-1, 0, rise)).normalized(); n = V((-rise, 0, -1)).normalized(); e = P+d*((PIVOT_X-TIP_X)/-d.x)
        return d, n, e, min((lambda p: p.z-B.z(p.x))(e+d*a+n*c) for a, c in TOE)
    lo, hi = 0.0, .6
    for _ in range(40): m = (lo+hi)/2; lo, hi = (m, hi) if lay(m)[3] < CLEAR else (lo, m)
    d, n, e, _ = lay(hi); top = lambda x, h: P.z+(PIVOT_X-x)*hi+h/-d.x+ROOF; xe = TIP_X-.06
    return dict(pivot=P, end=e, d=d, n=n, rise=hi, length=(e-P).length, point=e+d*THROAT[0]+n*THROAT[1], ceil=[(BAY['x0'], top(BAY['x0'], r)), (xe, top(xe, .037)), (BAY['x1'], top(xe, .037))])


_G = None
def stowed():
    """geometry() on the plain skin, once per run"""
    global _G
    if _G is None:
        import part_fuselage; s = part_fuselage.skin(); _G = geometry(Belly(s)); s.free()
    return _G


def ceil_z(x):
    c = stowed()['ceil']; return next((z0+(z1-z0)*(x-x0)/(x1-x0) for (x0, z0), (x1, z1) in zip(c, c[1:]) if x >= x1-1e-9), c[-1][1])


def rect(x0, x1, a, b): return [V((x0, a, 0)), V((x1, a, 0)), V((x1, b, 0)), V((x0, b, 0))]       # hinge edge (y = a) first


def cut_bay(bm):
    """the pocket in the body, as part_gear._pocket but with a ceiling that follows the arm along X; faces above Z 0.2 are not looked at (nozzle)"""
    k, y = BAY, BAY['y']; O = rect(k['x0'], k['x1'], y, -y); C = stowed()['ceil']; ok = lambda f: f.normal.z < -.05 and f.calc_center_median().z < .2
    PG._facets(bm, O); got = R._imprint(bm, R._prism(O, PG.DN), ok)
    for x, _ in C[1:-1]:
        g = list({e for f in got for e in f.edges})+list({v for f in got for v in f.verts})+got
        got = [f for f in bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=(x, 0, 0), plane_no=(1, 0, 0))['geom'] if isinstance(f, bmesh.types.BMFace) and f.is_valid]
    lp = R._loops(R._rim(got))
    if len(lp) != 1: raise R.RlibError('hook bay: outline leaves the skin')
    rim = lp[0]; nv = {v: bm.verts.new((v.co.x, v.co.y, ceil_z(v.co.x))) for v in rim}; F = []; bmesh.ops.delete(bm, geom=got, context='FACES')
    for (a, _), (b, _) in zip(C, C[1:]): R._face(bm, [nv[v] for v in rim if b-1e-4 <= v.co.x <= a+1e-4], F)
    for i in range(len(rim)):
        a, b = rim[i], rim[(i+1) % len(rim)]; R._face(bm, (a, b, nv[b], nv[a]), F); R._flag(bm, a, b, True, True); R._flag(bm, nv[a], nv[b], True, True)
    for v in rim:
        if any((v.co-p).xy.length < 1e-3 for p in O): R._flag(bm, v, nv[v], True, True)
    R.fix_outward(bm)


# ------------------------------------------------------------------ parts
def arm(G):
    b = R.new(); p, d, ln = G['pivot'], G['d'], G['length']; sec = R.rounded_poly([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], .30, 3)
    lin = lambda t, a: t[0]+(t[1]-t[0])*a/ln; st = [(.020, EYE_W), (.105, EYE_W), (.150, .078), (.205, lin(ARM_W, .205)), (ln*.55, lin(ARM_W, ln*.55)), (ln-.10, lin(ARM_W, ln-.10))]
    R.sweep(b, [p+d*a for a, _ in st], sec, up=(0, 0, 1), scale=[(w, lin(ARM_H, a)*(.96 if a < .1 else 1)) for a, w in st], cap0='flat')
    w = EYE_W/2+.001; r = ARM_H[0]/2                                # eye on the pin
    R.revolve(b, [(-w, 0), (-w, r-.006), (-w+.006, r), (w-.006, r), (w, r-.006), (w, 0)], 24, p, (0, 1, 0))
    return b


TOE = [(-.050, -.036), (.055, -.036), (.092, -.022), (.112, .010), (.112, .055), (.098, .090), (.070, .110), (.030, .118), (-.004, .112), (-.018, .100),
       (-.014, .090), (.006, .084), (.020, .073), (.025, .060), (.018, .046), (.000, .038), (-.050, .037)]       # side view: along the arm / off its center line
def shoe(G):
    """hook point: a flared socket on the arm and a short broad toe; the wire runs into the throat, which opens toward the pin side"""
    e, d, n = G['end'], G['d'], G['n']; b = R.new(); sec = R.rounded_poly([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], .22, 2)
    R.sweep(b, [e+d*a for a in (-.235, -.215, -.12, -.020)], sec, up=(0, 0, 1), scale=[(.084, .078), (.094, .088), (.108, .086), (SHOE_W-.012, .068)])
    c = V((sum(p[0] for p in TOE), sum(p[1] for p in TOE)))/len(TOE); m = len(TOE); inner = []
    for i in range(m):                                              # outline moved 6 mm inward for the bevelled sides
        a, q, z = V(TOE[i-1]), V(TOE[i]), V(TOE[(i+1) % m]); t = (z-a).normalized(); inner.append(q+V((-t.y, t.x))*.006)
    w = SHOE_W/2; ring = lambda T, y: [e+d*q[0]+n*q[1]+V((0, y, 0)) for q in T]
    R.loft(b, [ring(inner, -w), ring(TOE, -w+.007), ring(TOE, w-.007), ring(inner, w)])
    return b


def fitting(B, G):
    """fixed white parts in the bay: fork and pin, frames on the walls, beams under the ceiling; all buried in the walls"""
    b = R.new(); p = G['pivot']; r = .048; y = EYE_W/2+.005; z = ceil_z(p.x)+.02
    side = [(p.x+.085, z), (p.x-.16, ceil_z(p.x-.16)+.02)]+[(p.x+r*cos(t), p.z+r*sin(t)) for t in (pi*(1.06+.88*k/7) for k in range(8))]
    for s in (1, -1): R.loft(b, [[V((x, s*v, q)) for x, q in side] for v in (y, y+FORK_T)])
    w = y+FORK_T+.012; R.revolve(b, [(-w, 0), (-w, .021), (-w+.004, .026), (w-.004, .026), (w, .021), (w, 0)], 14, p, (0, 1, 0))
    k = BAY['y']; plank = lambda q, o, sw, sh, up: R.sweep(b, [V(q), V(o)], R.rect(1, 1), up=up, scale=[(sw, sh)]*2, sharp=range(4))
    for x in (-5.42, -5.80, -6.18, -6.56, -6.90):
        for s in (1, -1): plank((x, s*k, B.z(x, k)+.062), (x, s*k, ceil_z(x)+.01), .030, .036, (0, 1, 0))
        if x > -6.6: plank((x, -k-.01, ceil_z(x)), (x, k+.01, ceil_z(x)), .030, .024, (0, 0, 1))
    return b


def _clean_corners(b, O):
    """a skin edge that grazes a door corner leaves slivers a millimeter or two wide there: weld every vertex within 2.5 mm of a corner vertex into it"""
    m = {}
    for x, y in O:
        near = [v for v in b.verts if hypot(v.co.x-x, v.co.y-y) < .012]
        for up in (0, 1):                                           # outer skin, inner skin: told apart by height
            z = min(v.co.z for v in near); g = [v for v in near if (v.co.z > z+.009) == bool(up)]
            if not g: raise R.RlibError(f'hook door: no corner at {x:.3f}, {y:.3f}')
            c = min(g, key=lambda v: hypot(v.co.x-x, v.co.y-y)); m.update({v: c for v in g if v is not c and (v.co-c.co).length < .0025})
    if m: bmesh.ops.weld_verts(b, targetmap=m); b.normal_update()
    return len(m)


def doors(skin):
    """[(tag, bmesh, hinge frame, signed opening angle)]: aft pair L, R and front pair FL, FR. Skin cut, thickness and hinge line = part_gear.door.
    The seam on the centerline is 8 mm wide, not 4: the belly is curved and the hinge line is straight, so the door ends swing inward 5 mm first."""
    B = Belly(skin); k, lap = BAY, PG.LAP; T = PG.DOOR_T; out = []
    for tag, xa, xb in (('F', k['x0'], k['xm']-lap), ('', k['xm']+lap, k['x1'])):
        for s, side in ((1, 'L'), (-1, 'R')):
            O = [(p.x, p.y) for p in rect(xa, xb, s*k['y'], 0)]; b, M, a = PG.door(skin, 'NF', O, DOOR_DEG); _clean_corners(b, O); ln = xa-xb; n = 3 if tag else 5
            inn = lambda x, y, up: V((x, y, B.z(x, y)+up))
            def rib(p, q, w, m): R.sweep(b, [inn(p[0]+(q[0]-p[0])*i/m, p[1]+(q[1]-p[1])*i/m, T+.003) for i in range(m+1)], [(-.5, -.8), (.5, -.8), (.36, .5), (-.36, .5)], up=(0, 0, 1), scale=[(w, .012)]*(m+1))
            for y in (.034, .128): rib((xa-.030, s*y), (xb+.030, s*y), .026, n)
            m = 3 if tag else 4
            for i in range(m+1): x = xa-.045-(ln-.09)*i/m; rib((x, s*.034), (x, s*.128), .024, 1)
            for f in ((.2, .8) if tag else (.12, .5, .88)):         # hinge arms
                x = xa-ln*f; u = inn(x, s*(k['y']-.040), T+.022); PG.bar(b, u, inn(x, s*.085, T+.004), .030, .026, (0, 0, 1), .024, .010); PG.pin(b, u, V((1, 0, 0)), .028, .011, 6)
            out.append((tag+side, b, M, a))
    return out


SEAL = dict(over=.013, top=.0075)
def seals(skin):
    """[(name, bmesh, door tag or None)], as in the gear bays: a strip behind each lengthwise seam on the left doors, one behind the cross seam on
    each aft door, a fixed ledge behind the door-to-body gap"""
    k = BAY; y = k['y']; xs = [k['x0']+(k['x1']-k['x0'])*i/9 for i in range(10)]
    out = [('sealFL_dark', PG.seal(skin, (k['x0']-.0185, 0, 0), (k['xm']+.0125, 0, 0), (0, -1), 3, **SEAL), 'FL'), ('sealL_dark', PG.seal(skin, (k['xm']-.004, 0, 0), (k['x1']+.0185, 0, 0), (0, -1), 5, **SEAL), 'L')]
    for s, t in ((1, 'L'), (-1, 'R')):
        b = PG.seal(skin, (k['xm'], s*(y-.0185), 0), (k['xm'], -.0175 if s < 0 else .001, 0), (1, 0), 1)
        if s > 0:                                                    # small plate where the four doors meet, 1.5 mm over the strips, moves with the left aft door
            B = Belly(skin); at = lambda x, y_, u: V((x, y_, B.z(x, y_)+PG.DOOR_T/B.up(x)+u)); xs_ = (k['xm']-.022, k['xm']+.022)
            R.loft(b, [[at(x, .022, .0090), at(x, -.036, .0090), at(x, -.036, .0125), at(x, .022, .0125)] for x in xs_])
        out.append((f'sealX{t}_dark', b, t))
    out.append(('sealB_dark', PG.ledge(skin, [(x, -y, 0) for x in xs]+[(xs[-1], 0, 0)]+[(x, y, 0) for x in xs[::-1]]+[(xs[0], 0, 0)], h=.0105), None)); return out


# ------------------------------------------------------------------ nodes and keys
def _empty(name, parent, world, size=.12):
    """axis-aligned empty; the parent (if any) must be axis-aligned too"""
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.empty_display_size = size; o.rotation_mode = 'XYZ'
    if o.name != name: raise R.RlibError(f'{name} exists already')
    o.parent = parent; o.location = world-(parent.matrix_world.translation if parent else V()); bpy.context.view_layer.update(); return o


def _connector(name, parent, world):                              # as build_mq25_r.connector / mark
    o = _empty(name, parent, world, .07)
    if hasattr(o, 'EDMProps'): o.EDMProps.SPECIAL_TYPE = 'CONNECTOR'
    else: o['EDMProps'] = {'SPECIAL_TYPE': 5}
    return o


def _fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []


ACTION = f'{L.ARG_HOOK}_hook'
TAGS = ('L', 'R', 'FL', 'FR')
DOOR_PIVOTS = tuple('mq25_hook_doorpivot_'+t for t in TAGS)
NODES = ('mq25_hook_pivot', *DOOR_PIVOTS)
def actions():
    """{node: (action name, [(frame, deg about its own Y)])}; frame 100 = argument 0, 200 = argument 1. The opening angle is kept on the node ('open_deg')"""
    f = lambda a: round(100+100*a); D = bpy.data.objects
    return {'mq25_hook_pivot': (ACTION, [(0, 0), (100, 0), (f(ARM_FROM), 0), (200, -DOWN_DEG)]),
            **{n: (f'{L.ARG_HOOK}_hook_door_{t}', [(0, 0), (100, 0), *([(f(LAG), 0), (f(DOORS_BY), D[n]['open_deg'])] if t[-1] == 'L' else [(f(DOORS_BY-LAG), D[n]['open_deg'])]), (200, D[n]['open_deg'])]) for n, t in zip(DOOR_PIVOTS, TAGS)}}


def animate(on):
    """every action of the hook on, or off (hook stowed, doors closed at every frame). Ends with a frame_set."""
    for n, (act, keys) in actions().items():
        o = bpy.data.objects[n]; o.animation_data_clear(); o.rotation_euler = (0, 0, 0)
        if act in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[act])
        if not on: continue
        for f, a in keys: o.rotation_euler = (0, radians(a), 0); o.keyframe_insert(data_path='rotation_euler', frame=f)
        o.animation_data.action.name = act
        if o.animation_data.action.name != act: raise R.RlibError(f'action name {act} taken')
        for c in PG._fcurves(o.animation_data):
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
    sc = bpy.context.scene; sc.frame_set(sc.frame_current); bpy.context.view_layer.update()


def shell_points(G=None):
    """HOOK collision shell in the space of mq25_hook_pivot (stowed): two rings of four, pin end and shoe end. For build_mq25_r.shell()."""
    G = G or stowed(); n, p = G['n'], G['pivot']; w = SHOE_W/2
    ring = lambda c, lo, hi: [c+n*k+V((0, y, 0))-p for y, k in ((-w, lo), (w, lo), (w, hi), (-w, hi))]
    return [ring(p, -.05, .058), ring(G['end']+G['d']*.112, -.034, .118)]


def build(mat, ctx=None):
    """-> meshes. ctx['body_skin'] = part_fuselage.skin() (uncut)."""
    skin = (ctx or {}).get('body_skin'); own = skin is None
    if own: import part_fuselage; skin = part_fuselage.skin()
    B = Belly(skin); G = stowed(); pv = _empty('mq25_hook_pivot', None, G['pivot']); piv = {}; out = []
    def mk(n, b, on=None, deg=38): o = R.make_object('mq25_hook_'+n, b, mat, parent=on, pivot=on.matrix_world.copy() if on else None, sharp_deg=deg); out.append(o); return o
    mk('arm', arm(G), pv); mk('shoe', shoe(G), pv); mk('bay', fitting(B, G))
    for t, b, M, a in doors(skin):
        fr = PG._empty(f'mq25_hook_doorpivot_{t}_frame', None, M); piv[t] = PG._empty('mq25_hook_doorpivot_'+t, fr, Matrix()); piv[t]['open_deg'] = a; bpy.context.view_layer.update()
        R.normals_from(mk('door_'+t, b, piv[t], 40), skin)
    for n, b, t in seals(skin): mk(n, b, piv.get(t))
    _connector('hook_joint', None, G['pivot']); _connector('hook_point', pv, G['point'])
    if own: skin.free()
    animate(True); return out


# ------------------------------------------------------------------ checks and stand-alone run
def posed(a): f = 100+100*a; bpy.context.scene.frame_set(int(f+1e-6), subframe=max(f-int(f+1e-6), 0)); bpy.context.view_layer.update()
def verts(o): return [o.matrix_world @ v.co for v in o.data.vertices]
def tree(o): return BVHTree.FromPolygons(verts(o), [tuple(p.vertices) for p in o.data.polygons])
AX, TIRE = L.GEAR_MAIN['X'], L.GEAR_MAIN['tire_dia']/2
STRUTS = [(k, L.GEAR_WHEEL_Z['main'][k]) for k in ('extended', 'parked', 'compressed')]
def height(p, deg, low=L.GROUND_Z):
    """over the ground plane tangent to the main tires (their bottom at Z = low when level) with the nose up by deg: strike_r4.py's method"""
    a = radians(deg); return (p.z-low-TIRE)*cos(a)-(AX-p.x)*sin(a)+TIRE
def strike(p, low):
    lo, hi = 0., 45.
    for _ in range(40): m = (lo+hi)/2; lo, hi = (m, hi) if height(p, m, low) > 0 else (lo, m)
    return hi


def samples(o, step=.03):
    M = o.matrix_world; q = verts(o); E = [(q[e.vertices[0]], q[e.vertices[1]]) for e in o.data.edges]
    return q+[a.lerp(b, i/k) for a, b in E for k in [int((a-b).length/step)+2] for i in range(1, k)]+[M @ p.center for p in o.data.polygons]


def check():
    """-> number of failures. Needs build() with the actions on; parts of other families are checked when they are in the scene"""
    import part_fuselage as F; bad = 0; D = bpy.data.objects; f0 = bpy.context.scene.frame_current; r3 = lambda p: tuple(round(c, 3) for c in p); G = stowed(); k = BAY
    def say(ok, t): nonlocal bad; bad += not ok; print(('PASS ' if ok else 'FAIL ')+t)
    skin = F.skin(); ts = R.bvh(skin); body = D.get('mq25_fuselage_body')
    if body: tb = tree(body)
    else: bm = F.body_bm([PG.cut_wells, cut_bay])[0]; tb = R.bvh(bm); bm.free()
    pre = lambda s: [o for o in D if o.name.startswith(s) and o.type == 'MESH']; mine = pre('mq25_hook_'); arm_ = [D['mq25_hook_arm'], D['mq25_hook_shoe']]; leaves = [D['mq25_hook_door_'+t] for t in TAGS]; bay = D['mq25_hook_bay']
    hung = {n: o for n, o in ((o.name, o) for o in mine) if '_seal' in n and o.parent}; ledge = D['mq25_hook_sealB_dark']; jt, pt = D['hook_joint'], D['hook_point']
    n = sum(len(p.vertices)-2 for o in mine for p in o.data.polygons); say(n <= L.BUDGET['hook'], f'triangles {n}, budget {L.BUDGET["hook"]}')
    posed(0); say(jt.parent is None and pt.parent == D['mq25_hook_pivot'], f'hook_joint {r3(jt.matrix_world.translation)}, hook_point stowed {r3(pt.matrix_world.translation)}; arm {G["length"]:.3f} m, {degrees(atan2(G["rise"], 1)):.1f} deg above level')
    # the bay in the body
    c = G['ceil']; dp = [ceil_z(x)-ts.ray_cast(V((x, 0, -5)), V((0, 0, 1)))[0].z for x in (k['x0'], -6.2, TIP_X, k['x1'])]
    print(f'     bay X {k["x0"]:.3f} .. {k["x1"]:.3f} = {k["x0"]-k["x1"]:.3f} m, width {2*k["y"]:.3f}, depth {dp[0]:.3f} front / {dp[1]:.3f} at X -6.2 / {dp[2]:.3f} at the shoe / {dp[3]:.3f} aft; ceiling Z {c[0][1]:.3f} .. {c[1][1]:.3f}')
    wall = 9; wh = None; y = k['y']
    P = [(V((x, s, ceil_z(x))), V((0, 0, 1))) for i in range(41) for x in [k['x0']+(k['x1']-k['x0'])*i/40] for s in (-y, -y/2, 0, y/2, y)]
    for i in range(41):
        x = k['x0']+(k['x1']-k['x0'])*i/40; z0 = ts.ray_cast(V((x, 0, -5)), V((0, 0, 1)))[0].z
        for u in (.2, .5, .8, 1): P += [(V((x, s*y, z0+(ceil_z(x)-z0)*u)), V((0, s, 0))) for s in (1, -1)]
    P += [(V((k['x1'], s, z)), V((-1, 0, 0))) for s in (-y, 0, y) for z in (.10, .15, .2, c[-1][1])]+[(V((k['x0'], s, z)), V((1, 0, 0))) for s in (-y, 0, y) for z in (-.45, -.35, c[0][1])]
    for p, d in P:                                                  # straight through the wall, and tilted: to the next surface of the body
        for q in (d, (d+V((-.6, 0, 0))).normalized(), (d+V((.6, 0, 0))).normalized(), (d+V((0, 0, .6))).normalized()):
            h = tb.ray_cast(p+q*.0015, q)
            if h[0] and h[3] < wall: wall, wh = h[3], (r3(p), r3(h[0]))
    say(wall > .02, f'least wall between the bay and the next surface of the body: {wall*1e3:.0f} mm, {wh}')
    for nm, os_ in (('nozzle and duct liners', pre('mq25_fuselage_nozzle')+pre('mq25_fuselage_duct')), ('fins', pre('mq25_wing_tail_fin'))):
        if not os_: print(f'     {nm}: not in this scene'); continue
        g = min(t.find_nearest(p)[3] for t in map(tree, os_) for p, _ in P); say(g > .02, f'bay walls to the {nm}: {g*1e3:.0f} mm')
    # stowed: everything inside the mold line; closed doors
    low = min((p.z-ts.ray_cast(V((p.x, p.y, -5)), V((0, 0, 1)))[0].z, o.name) for o in arm_ for p in samples(o)); say(low[0] > .018, f'stowed arm and shoe over the skin line, inside: least {low[0]*1e3:.0f} mm ({low[1]})')
    out = max(((p-h[0]).dot(h[1]), o.name) for o in mine for p in verts(o) for h in [ts.find_nearest(p)]); say(out[0] < .0008, f'closed: nothing outside the skin, worst {out[0]*1e3:.2f} mm ({out[1]})')
    # light into the closed bay, as part_gear.check does for the wells
    T = [(tree(o), o.name[10:]) for o in leaves+[ledge, *hung.values()]]+[(tb, 'body')]; thru = tot = 0; wh = []; h_ = PG.GAP/2; xa, xb, xm = k['x0']-h_, k['x1']+h_, k['xm']
    low_ = lambda x, y: ts.ray_cast(V((x, y, -5)), V((0, 0, 1)))[0]
    for p, q in (((xa, 0), (xb, 0)), ((xm, -y+h_), (xm, y-h_)), ((xa, y-h_), (xb, y-h_)), ((xa, h_-y), (xb, h_-y)), ((xa, -y+h_), (xa, y-h_)), ((xb, -y+h_), (xb, y-h_))):
        ln = hypot(q[0]-p[0], q[1]-p[1]); w = V((q[1]-p[1], p[0]-q[0]))/ln*.0014; N = int(ln/.006)
        for i in range(N+1):
            for off in (-1, 0, 1):
                a = low_(*(p[j]+(q[j]-p[j])*i/N+w[j]*off for j in (0, 1)))
                for tl in (0, 6, 12, 18, 25, 32, 40):
                    for az in range(0, 360, 30 if tl else 360):
                        d = V((sin(radians(tl))*cos(radians(az)), sin(radians(tl))*sin(radians(az)), cos(radians(tl)))); h = [(g[3], nm, g[0], g[1]) for t, nm in T for g in (t.ray_cast(a-d*.3, d),) if g[0]]; tot += 1
                        _, nm, z, nr = min(h, key=lambda v: v[0]) if h else (0, '', None, None); e = 9 if z is None else ts.find_nearest(z)[3]
                        if z is None or nm == 'body' and e > .030 or nm.startswith('door') and e > .003 and nr.z < -.5: thru += 1; wh.append((round(a.x, 3), round(a.y, 3), tl, az, nm))
    say(thru == 0, f'doors closed: {thru} of {tot} rays from below get into the bay {wh[::max(1, len(wh)//8)] if wh else ""}')
    # strike, stowed
    every = {o.name: verts(o) for o in D if o.type == 'MESH' and not o.hide_render and o.name.startswith('mq25_') and not o.name.startswith(('mq25_gear', 'mq25_hose', 'mq25_basket', 'mq25_store'))} if body else {o.name: verts(o) for o in mine}
    for lab, z in STRUTS:
        S_ = sorted((min((strike(p, z), p.x) for p in P if p.x < -3), n) for n, P in every.items() if any(p.x < -3 for p in P)); first = [f'{n[5:]} {a:.2f} (X {x:.2f})' for (a, x), n in S_[:4]]; hk = next(((a, n) for (a, x), n in S_ if 'hook' in n), None)
        print(f'     nose-up strike, main struts {lab}: '+', '.join(first)+f'; first of the hook family {hk[0]:.2f} ({hk[1][5:]})'); 
        if body: b_ = next(a for (a, x), n in S_ if n == 'mq25_fuselage_body'); say(hk[0] > b_-.12, f'  the closed hook bay strikes no sooner than the body itself ({b_:.2f})')
    # reach
    posed(1); q = pt.matrix_world.translation.copy(); print(f'     hook_point down {r3(q)}, pin to point {(q-G["pivot"]).length:.3f} m, {degrees(atan2(G["pivot"].z-q.z, G["pivot"].x-q.x)):.1f} deg below level')
    for lab, z in STRUTS[:2]: print(f'     depth under the main wheels, struts {lab:9} (m) at pitch: '+', '.join(f'{a:+g}: {-height(q, a, z):.3f}' for a in PITCHES))
    for a, lo, hi in REACH: h = -height(q, a, STRUTS[0][1]); say(lo <= h <= hi, f'down, struts extended, pitch {a:+g}: hook_point {h:.3f} m under the wheels, wanted {lo} or more'+(f', at most {hi}' if hi < 9 else ''))
    E = [(p, o.name[10:]) for o in leaves for p in verts(o)]
    for lab, z, a in (('parked, level', STRUTS[1][1], 0), ('parked, 8 deg nose-up', STRUTS[1][1], 8), ('compressed, level', STRUTS[2][1], 0), ('touchdown, compressed, +6', STRUTS[2][1], 6), ('compressed, +8', STRUTS[2][1], 8)):
        g, n = min((height(p, a, z), n) for p, n in E); say(g > .03, f'open doors, main struts {lab}: lowest edge {g:.3f} m over the ground ({n})')
    # swing 0 .. 1 in steps of 0.02
    others = {n: tree(o) for n, o in ((o.name, o) for o in D if o.type == 'MESH' and o.name.startswith(('mq25_fuselage_', 'mq25_wing_tail_', 'mq25_store_body', 'mq25_store_pylon')) and o.name != 'mq25_fuselage_body')}
    hits = {}; near = {}
    def pair(a, ta, b, tb_, i, pts): 
        if ta.overlap(tb_): hits.setdefault((a, b), []).append(i)
        g = min(tb_.find_nearest(p)[3] for p in pts); near[a, b] = min(near.get((a, b), (9, 0)), (g, i))
    for i in range(0, 101, 2):
        posed(i/100); t = {o.name: (tree(o), samples(o)) for o in [*arm_, *leaves, *hung.values()]}; gear = {o.name: tree(o) for o in pre('mq25_gear_')} if i % 20 == 0 else {}
        tbay, tl_ = tree(bay), tree(ledge)
        for a, (ta, pts) in t.items():
            seal = '_seal' in a
            if not (seal and i == 0): pair(a, ta, 'body', tb, i, pts)
            if not a.endswith('_arm'): pair(a, ta, 'bay fittings', tbay, i, pts)
            else:                                                       # the eye sits on the pin: the arm is looked at from 0.12 m behind it
                w = [p for p in pts if (p-G['pivot']).length > .12]; near[a, 'bay fittings'] = min(near.get((a, 'bay fittings'), (9, 0)), (min(tbay.find_nearest(p)[3] for p in w), i))
            pair(a, ta, 'ledge', tl_, i, pts)
            for n, u in [*others.items(), *gear.items()]: pair(a, ta, n, u, i, pts)
            for b, (tb2, _) in t.items():
                if a < b and not (D[a].parent == D[b].parent): pair(a, ta, b, tb2, i, pts)
    say(not hits, f'swing 0 .. 1 in steps of 0.02: {len(hits)} pairs touch')
    for (a, b), v in sorted(hits.items()): print(f'     touch: {a[10:]} x {b} at {[x/100 for x in v[:12]]}')
    def least(sa, sb): v = [(g, i, a, b) for (a, b), (g, i) in near.items() if sa(a) and sb(b) or sa(b) and sb(a)]; return min(v) if v else None
    isarm = lambda n: n in ('mq25_hook_arm', 'mq25_hook_shoe'); isdoor = lambda n: 'hook_door' in n
    for t_, sa, sb, lim in (('arm and shoe to the doors', isarm, isdoor, .008), ('arm and shoe to seals and ledge', isarm, lambda n: 'hook_seal' in n or n == 'ledge', .004), ('arm and shoe to the body', isarm, lambda n: n == 'body', .010), ('arm and shoe to the bay fittings', isarm, lambda n: n == 'bay fittings', .003),
                            ('doors to each other', isdoor, isdoor, .001), ('doors to the body', isdoor, lambda n: n == 'body', .0005), ('doors to the belly blades', isdoor, lambda n: 'antennas' in n, .02), ('hook and doors to the nozzle', lambda n: isarm(n) or isdoor(n), lambda n: 'nozzle' in n, .05),
                            ('hook and doors to the fins', lambda n: isarm(n) or isdoor(n), lambda n: 'wing_tail' in n, .05), ('hook and doors to the gear', lambda n: isarm(n) or isdoor(n), lambda n: 'gear' in n, .05)):
        v = least(sa, sb)
        if v: say(v[0] > lim, f'{t_}: least {v[0]*1e3:.0f} mm at {v[1]/100} ({v[2][10:]} / {v[3].replace("mq25_", "")})')
    posed(1)
    if body:
        g = min((tb.find_nearest(p)[3], o.name[10:]) for o in leaves for p in samples(o)); print(f'     open doors: {g[0]*1e3:.1f} mm clear of the body skin ({g[1]})')
    bpy.context.scene.frame_set(f0); skin.free(); return bad


def main():
    A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d
    out = os.path.abspath(opt('--out')); os.makedirs(out, exist_ok=True); R.clear_scene(); mat = R.material('Airframe'); fams = [f for f in opt('--with', '').split(',') if f]
    build(mat)
    for f in fams: __import__('part_'+f).build(mat, {'body_cutters': [PG.cut_wells]} if f == 'fuselage' and 'gear' in fams else {})
    R.check_scene(raises='--force' not in A); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200; sc.frame_set(100)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'hook.blend')); n = check() if '--check' in A else 0; print('CHECK failures', n)
    if n and '--force' not in A: raise R.RlibError(f'{n} hook checks failed')


if __name__ == '__main__': main()
