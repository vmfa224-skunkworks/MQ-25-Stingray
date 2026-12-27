# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, family store: the Cobham 31-301 refueling store and its pylon, LEFT wing only.
blender -b -P part_store.py -- --out DIR [--with wing_tail,fuselage] [--standin] [--paint]
                                    -> DIR/store.blend + check_scene + own checks
Store shape measured on ref/img/dvids_9641126.jpg (side view, 262 px/m after enlarging); s = meters aft of the turbine tip.
Turbine (R6), visibility only: still blades with weight on wheels (right main strut, argument 4) and on an aircraft parked cold (wings folded,
argument 8: its struts read 0 until DCS wakes it); gear up = blades that turn on argument 41 behind a faint blur disc; gear down in the air =
a dense disc alone, because no argument cycles there. build() also writes turbine_keys.json into --out: the key table the export side checks the EDM against.
The aft lip and cup are CONTRACT geometry (C46, C47). The pylon keeps the real pylon's place on the STORE (its bottom edge
runs s 1.49 .. 4.24); only its top is moved to the mod's wing, so it leans forward more than the real one."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from math import sin, cos, pi, hypot, radians, degrees
from mathutils import Vector, Euler
import rlib as R, layout as L

S = L.STORE; Y, Z, NOSE, LIP = S['y'], S['z'], S['nose_X'], S['lip_X']; RM = S['max_dia']/2
SEG = 48
sx = lambda s: NOSE-s
smooth = lambda u: (lambda t: t*t*(3-2*t))(min(max(u, 0.0), 1.0))

# ------------------------------------------------------------------ store
BODY = [(.285, .108), (.45, .172), (.66, .230), (1.03, .294), (1.45, .345), (1.90, .378), (2.40, RM), (2.75, RM), (3.25, .3905),
        (3.65, .381), (4.05, .364), (4.45, .339), (4.80, .309), (5.08, .279)]
_r = R.table(BODY, 'cubic')
def skin_r(s):
    v = _r(s); return min(v[0] if hasattr(v, '__len__') else v, RM)

JOINTS = [(.655, .011, .005), (.700, .007, .004), (1.77, .007, .004), (1.95, .007, .004), (3.65, .010, .005)]   # s, width, depth of the frame grooves
COLLAR = 5.075                        # groove ahead of the aft ring


def body(b):
    ss = [.285, .33, .40, .48, .57, .82, .97, 1.15, 1.35, 1.56, 2.18, 2.45, 2.75, 3.05, 3.35, 3.90, 4.13, 4.35, 4.56, 4.76, 4.93]
    P = [(s, skin_r(s)) for s in ss]
    for s, w, d in JOINTS:
        P += [(s-w/2, skin_r(s-w/2)), (s, skin_r(s)-d), (s+w/2, skin_r(s+w/2))]          # V grooves: 3 rings each
    c, q = COLLAR, S['lip_r']
    P += [(c-.006, skin_r(c-.006)), (c, .267), (c+.006, .2765)]
    P.sort()
    e = S['length']                   # X -1.80; then the rim, its rounded edges and the hidden seat of the dark liner
    m = S['cup_mouth_r']
    P += [(e-.0045, q), (e-.0012, q-.0012), (e, q-.0045), (e, m+.0045), (e-.0012, m+.0012), (e-.0045, m), (e-.014, m-.0003), (e-.016, .234),
          (e-.335, .234), (e-.335, 0)]
    R.revolve(b, P, SEG, (NOSE, Y, Z), (-1, 0, 0), sharp_deg=28)


def liner(b):
    """dark inside of the cup: own closed solid, its inner face is the contract surface (mouth 0.226 -> floor 0.214)"""
    e = S['length']; f = LIP-S['cup_bottom_X']                      # -0.25
    m, k = S['cup_mouth_r'], S['cup_r']; at = lambda d: m-.0007+(k-m)*d/.25
    # floor: flat ring at the contract depth, then a deeper hose well: the hose swings 10 deg about the lip, so nothing may stand
    # in the middle; the well (r 0.150 -> 0.130 at X -1.482) only opens room there. e+f = floor station (X -1.55)
    F = [(e-.318, 0), (e-.318, .130), (e-.312, .138), (e+f-.004, .150), (e+f, .156), (e+f, k-.006), (e+f+.006, at(.244)),
         (e-.0125, at(.0125)), (e-.0125, .240), (e-.328, .240), (e-.328, 0)]
    R.revolve(b, F, SEG, (NOSE, Y, Z), (-1, 0, 0), sharp_deg=28)


TURB = Vector((sx(.185), Y, Z))       # hub center = spin pivot, on the store axis
TURB_ARG = 448                        # CONTRACT A6: 0..1 = one turn


def hub(b):
    """blunt spinner and hub, solid in both states; turns with the blades (its shaft is on the body: shaft())"""
    H = [(0, .030), (.006, .038), (.045, .063), (.095, .092), (.115, .100), (.135, .104), (.235, .104), (.247, .098), (.252, .088), (.274, .088)]
    R.revolve(b, H, 28, (NOSE, Y, Z), (-1, 0, 0), sharp_deg=28)


BLADE = ((.085, .052, .024, 38), (.125, .058, .020, 41), (.150, .080, .017, 44), (.215, .086, .013, 52), (.272, .084, .010, 58), (.281, .074, .005, 59))
TIP_R = BLADE[-1][0]                   # radius, chord, thickness, twist from the axis (deg)


def blades(b, phase=8):
    """4 paddle blades; phase = angle of the first one from straight up (deg)"""
    foil = [(-.5, 0), (-.40, .17), (.05, .24), (.5, .03), (.5, -.03), (.05, -.135), (-.42, -.09)]      # R6: 7 points (was 11), pays for the third set
    for k in range(4):
        a = pi/2*k+radians(phase); u = Vector((0, sin(a), cos(a))); t = Vector((0, cos(a), -sin(a))); rings = []
        for r, c, th, tw in BLADE:
            w = radians(tw); d = Vector((-cos(w), 0, 0))+t*sin(w); n = Vector((sin(w), 0, 0))+t*cos(w); c0 = TURB+u*r
            rings.append([c0+d*(p*c)-n*(q*th*2) for p, q in foil])     # convex side toward +rotation: it windmills that way
        R.loft(b, rings, sharp=(3, 4), seam=(0,))


# ---- the turning blades (gear up). DCS runs argument 41 as frac(0.2 x mission time): 0..1 in 5.000 s, then it wraps
SPIN_ARG, SPIN_TURNS = 41, 12         # whole turns: no jump at the wrap. 2.4 turns/s = 14.4 deg per picture at 60 fps, 28.8 at 30 (four blades alias at 45)
SPIN_NODE = 'mq25_store_turbine_spin_pivot'
SPIN_KEYS = [(k/(4*SPIN_TURNS), 90*k) for k in range(4*SPIN_TURNS+1)]      # (argument, degrees): 49 keys, + about store-forward X, as on 448


def fly(o):
    """argument 41 on the pivot of the turning blades. Key frames are fractions (every 2.0833): the exporter takes frame / 100 - 1 as it is"""
    o.rotation_mode = 'XYZ'
    for v, a in SPIN_KEYS: o.rotation_euler = (radians(a), 0, 0); o.keyframe_insert(data_path='rotation_euler', frame=100+100*v)
    o.animation_data.action.name = f'{SPIN_ARG}_store_turbine_spin'
    for c in fcurves(o.animation_data):
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
    o.rotation_euler = (0, 0, 0)


def write_keys():
    """turbine_keys.json beside the build output (--out): the exporter's native core thins multi-key animations"""
    A = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if '--out' not in A: print('store: no --out, turbine_keys.json not written'); return
    out = os.path.abspath(A[A.index('--out')+1]); os.makedirs(out, exist_ok=True)
    d = dict(argument=SPIN_ARG, node='ar_'+SPIN_NODE, blender_object=SPIN_NODE, axis_edm=[1, 0, 0], axis_blender=[1, 0, 0], turns=SPIN_TURNS, interpolation='linear',
             note='keys = [argument value, angle in degrees about +X (right hand)]; in the EDM the key time is float32(100 + 100 * value) / 100 - 1', keys=[[v, a] for v, a in SPIN_KEYS])
    with open(os.path.join(out, 'turbine_keys.json'), 'w') as f: json.dump(d, f, indent=1)


# ---- the blur discs: two lenses of 48 triangles, one material TurbineBlur, one picture: left half = veil (gear up), right half = dense (gear down)
AIR_ARG, AIR_FRAME = L.ARG_STRUT['right'], 105      # right main strut: 0.000 in the air, over 0.05 only with weight on wheels
GEAR_ARG, FOLD_ARG, HALF_FRAME = L.GEAR_NOSE.get('arg', 0), 8, 150      # nose gear, wing fold (part_wing_tail.WING_FOLD_ARG): switch at 0.5
BLUR_PNG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mq25_turbine_blur.png')
BLUR_R, BLUR_HALF, BLUR_UV, BLUR_N = .292, .034, .300, 24        # disc radius, half thickness on the axis, radius at the edge of its half of the picture, sides


def paint_blur(path=BLUR_PNG, size=512):
    """RGBA, straight alpha, 2 x 1. LEFT, veil over the turning blades: alpha = share of the circle the four blades cover at each radius (chord x 4 /
    circumference), a faint darker ring at the tips, faint arcs and a four-fold beat; peak 0.20. RIGHT, the disc that stands alone: the same
    cover raised to 0.5, denser toward the hub, streaks drawn out along the arc, soft edge, a broad sheen; no four-fold beat, since this
    disc cannot turn and lobes would read as standing blades. Color never fades to black."""
    import numpy as np, zlib, struct
    c = (np.arange(size)+.5)/size*2-1; x, y = np.meshgrid(c, -c); r = np.hypot(x, y)*BLUR_UV; a = np.arctan2(y, x)
    s = lambda e0, e1: (lambda q: q*q*(3-2*q))(np.clip((r-e0)/(e1-e0), 0, 1))
    cover = 4*np.interp(r, [q[0] for q in BLADE], [q[1] for q in BLADE])/(2*pi*np.maximum(r, .13))
    arcs = sum(k*np.sin(2*pi*r/w+p) for w, k, p in ((.031, .035, .4), (.0173, .030, 2.1), (.0109, .020, 4.0)))
    beat = .20*np.cos(4*a+5*r)+.07*np.cos(8*a+1.3+10*r)+.03*np.cos(20*a+.7)
    ring = np.exp(-((r-(TIP_R-.013))/.010)**2)
    alpha = np.clip(.57*(cover*.95*(1+arcs+beat)+.055*ring), 0, .20)*(1-s(TIP_R-.007, TIP_R+.004))
    rgb = np.array([78, 81, 85.])*(1-ring[..., None]*.25)*(1-.3*(arcs+beat)[..., None]); veil = np.dstack([np.clip(rgb, 0, 255), alpha*255])
    # dense: noise in (radius, angle), long along the arc (few angle harmonics), fine across it (8 mm)
    rng = np.random.default_rng(6); n = 40; g = np.clip(r/BLUR_UV*(n-1), 0, n-1.001); i = g.astype(int); f = g-i; f = f*f*(3-2*f); streak = 0*r
    for k in range(6):
        A, B = rng.normal(size=(2, n))/(1+.35*k); streak += ((A[i]*(1-f)+A[i+1]*f)*np.cos(k*a)+(B[i]*(1-f)+B[i+1]*f)*np.sin(k*a))
    streak = np.clip(streak/streak[r < TIP_R].std(), -2.2, 2.2); sheen = np.cos(2*(a-.9))
    body = np.interp(r, (0, .10, .16, .22, .27, .30), (.50, .50, .46, .40, .34, .32))
    alpha = np.clip(body*(1+.11*streak+.10*sheen)+.03*ring, 0, .52)*(1-s(TIP_R-.030, TIP_R+.004))
    rgb = np.array([82, 85, 89.])*(1-.12*ring[..., None])*(1+(.10*streak+.24*sheen)[..., None]); dense = np.dstack([np.clip(rgb, 0, 255), alpha*255])
    im = np.hstack([veil, dense]).round().astype(np.uint8)
    raw = b''.join(b'\0'+row.tobytes() for row in im); ch = lambda k, d: struct.pack('>I', len(d))+k+d+struct.pack('>I', zlib.crc32(k+d))
    data = b'\x89PNG\r\n\x1a\n'+ch(b'IHDR', struct.pack('>IIBBBBB', 2*size, size, 8, 6, 0, 0, 0))+ch(b'sRGB', b'\0')+ch(b'IDAT', zlib.compress(raw, 9))+ch(b'IEND', b'')
    with open(path, 'wb') as f: f.write(data)


def blur_material():
    """Principled + Image Texture + UV Map like `Airframe`; the two edm_* properties say what the ED material must be set to"""
    if not os.path.exists(BLUR_PNG): paint_blur()
    m = R.material('TurbineBlur', (.46, .48, .49), .9); t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    if any(n.type == 'TEX_IMAGE' for n in t.nodes): return m
    img = bpy.data.images.load(BLUR_PNG); img.name = 'mq25_turbine_blur'; img.colorspace_settings.name = 'sRGB'; img.alpha_mode = 'STRAIGHT'
    i = t.nodes.new('ShaderNodeTexImage'); i.image = img; i.location = (-420, 260); u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; u.location = (-650, 260)
    t.links.new(u.outputs['UV'], i.inputs['Vector']); t.links.new(i.outputs['Color'], p.inputs['Base Color']); t.links.new(i.outputs['Alpha'], p.inputs['Alpha'])
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    m['edm_transparency'] = 'ALPHA_BLENDING'; m['edm_shadow_caster'] = 'SHADOW_CASTER_NO'; return m


def blur(b, half):
    """thin closed lens on the blade plane: one face toward every viewer, a sliver from the side; UV = the disc seen along the axis, in half 0 or 1 of the picture"""
    uv = b.loops.layers.uv.new('UVMap'); P = lambda k: TURB+Vector((0, sin(2*pi*k/BLUR_N), cos(2*pi*k/BLUR_N)))*BLUR_R
    rim = [b.verts.new(P(k)) for k in range(BLUR_N)]
    for sd in (1, -1):
        c = b.verts.new(TURB+Vector((sd*BLUR_HALF, 0, 0)))
        for k in range(BLUR_N):
            q = (rim[k], rim[(k+1) % BLUR_N]); b.faces.new((c, q[1], q[0]) if sd > 0 else (c, q[0], q[1]))
    b.normal_update()
    for f in b.faces:
        for l in f.loops: d = l.vert.co-TURB; l[uv].uv = ((half+.5+d.y/(2*BLUR_UV))/2, .5+d.z/(2*BLUR_UV))
    for e in b.edges: e.smooth = not (e.verts[0] in rim and e.verts[1] in rim)


def fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return ad.action.fcurves      # Blender 4.5
    from bpy_extras import anim_utils
    return anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves


def show(o, arg, at, low, high):
    """visibility on ONE argument, as add_drogue.py does it: `low` below frame `at` (= 100 + 100 * argument), `high` from it up. A second argument goes on a
    parent empty: the exporter writes a visibility node per object, nested like the objects (as v_mq25_lamp_green_on under v_mq25_lamp_green_gate). VISIBLE belongs to the ED add-on"""
    if not hasattr(bpy.types.Object, 'VISIBLE'): bpy.types.Object.VISIBLE = bpy.props.BoolProperty(default=True)      # machine without the add-on
    for f, v in ((0, low), (at-1, low), (at, high), (200, high)): o.VISIBLE = v; o.keyframe_insert(data_path='VISIBLE', frame=f)
    o.animation_data.action.name = f'{arg}_{o.name[5:]}'
    for c in fcurves(o.animation_data):
        for k in c.keyframe_points: k.interpolation = 'CONSTANT'


def gate(name, parent, arg, at, low, high):
    """empty at its parent's origin that shows or hides everything under it"""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.parent = parent; e.empty_display_size = .1
    show(e, arg, at, low, high); bpy.context.view_layer.update(); return e


def shaft(b):
    """static stub on the store's closed nose: fills the 11 mm gap behind the hub and ends inside it"""
    R.revolve(b, [(.250, 0), (.250, .074), (.32, .074), (.32, 0)], 20, (NOSE, Y, Z), (-1, 0, 0), sharp_deg=28)


def spin(o):
    """argument 448: frame = 100 + 100 * argument; 0 deg up to argument 0, then one full turn over 0..1, linear, loops"""
    o.rotation_mode = 'XYZ'
    for f, a in ((0, 0), (100, 0), (125, 90), (150, 180), (175, 270), (200, 360)):
        o.rotation_euler = (radians(a), 0, 0); o.keyframe_insert(data_path='rotation_euler', frame=f)
    o.animation_data.action.name = f'{TURB_ARG}_store_turbine'
    for c in fcurves(o.animation_data):
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
    o.rotation_euler = (0, 0, 0)


def tail_fairings(b):
    """two small housings on the boat-tail that carry add_drogue's signal lamps (45 deg up, left and right)"""
    for side in (1, -1):
        rings = []
        for x, top, w in ((-1.20, .300, .012), (-1.30, .303, .032), (-1.42, .3055, .046), (-1.55, .3055, .052), (-1.70, .3035, .054), (-1.780, .301, .054), (-1.788, .296, .050)):
            base = .250; pts = []
            for k in range(13):
                a = pi*k/12; r = base+(top-base)*sin(a)**.62; pts.append((w*cos(a), r))
            ring = []
            for lat, r in pts:
                f = radians(45)*side+lat/.27; ring.append(Vector((x, Y+sin(f)*r, Z+cos(f)*r)))
            rings.append(ring)
        R.loft(b, rings, sharp=(0, 12), seam=(0,), sharp_rings=(-2,))


# ------------------------------------------------------------------ pylon
WING_LOW = [(-2.0, .47), (-1.75, .436), (-1.50, .402), (-1.25, .363), (-1.00, .335), (-.75, .324), (-.50, .333), (-.25, .365), (-.12, .42)]
_wl = R.table(WING_LOW, 'pchip')
def wing_low(x, y):
    """lower wing skin near y 3.5 (measured on part_wing_tail.py 2026-12-22; check() compares it with the live wing)"""
    v = _wl(x); return (v[0] if hasattr(v, '__len__') else v)+(y-3.5)*.083


PYL = dict(z0=-.412, le0=sx(1.49), te0=sx(4.24), le1=-.30, te1=-1.375, h0=.092, h1=.076)


def outline(le, te, half, front, back, n=7):
    """engineered pylon section seen from above: round nose, tapered nose fairing, flat sides, tapered tail with a blunt edge"""
    c = le-te; up = []; rn = .011                                   # rn = nose radius
    for k in range(5):                                              # nose arc, 0 .. 78 deg
        a = radians(78)*k/4; up.append((le-rn*(1-cos(a)), rn*sin(a)))
    x0, y0 = up[-1]; x1 = le-front*c
    for k in range(1, n+1):                                         # to the flat: sine flank, tangent to the side
        u = k/n; up.append((x0+(x1-x0)*u, y0+(half-y0)*sin(pi/2*u)**.92))
    x2 = te+back*c; up += [(x1+(x2-x1)*.5, half), (x2, half)]
    for k in range(1, 6): u = k/5; up.append((x2+(te-x2)*u, half-(half-.005)*(1-cos(pi/2*u*.92))/(1-cos(pi/2*.92))))
    return up+[(x, -y) for x, y in up[:0:-1]]                       # starts at the nose, down the left side, back along the right


def offset(poly, d):
    if not d: return list(poly)
    n = len(poly); out = []
    for i, p in enumerate(poly):
        a, b = Vector(poly[i-1]), Vector(poly[(i+1) % n]); q = Vector(p)
        n1 = (q-a).normalized(); n2 = (b-q).normalized(); m = (Vector((n1.y, -n1.x))+Vector((n2.y, -n2.x))).normalized()
        out.append(tuple(q+m*(d*min(1/max(m.dot(Vector((n1.y, -n1.x))), .5), 1.6))))
    return out


def pylon(b):
    P = PYL; rings = []; lerp = lambda a, c, t: a+(c-a)*t
    # t = height fraction, flare = outward growth of the wing-foot fairing, sink = up into the wing
    H = [(0, -.007, 0), (.010, 0, 0), (.16, 0, 0), (.36, 0, 0), (.56, 0, 0), (.74, 0, 0), (.865, 0, 0)]
    RF = .055                                                       # fillet radius of the foot, m (quarter ellipse)
    for k in range(1, 7):
        a = pi/2*k/6; H.append((1-(.135)*(1-sin(a)), RF*(1-cos(a)), 0))
    H.append((1, RF, .055))

    def ring(t, fl):
        o = outline(lerp(P['le0'], P['le1'], t), lerp(P['te0'], P['te1'], t), lerp(P['h0'], P['h1'], t), lerp(.20, .30, t), lerp(.17, .26, t))
        if fl <= 0: return offset(o, fl)
        x0, x1 = o[0][0], min(p[0] for p in o); c = x0-x1           # the fillet dies out toward the nose and the tail edge
        w = lambda x: smooth((x0-x)/(.42*c))*(.12+.88*smooth((x-x1)/(.30*c)))
        return [tuple(Vector(p).lerp(Vector(q), w(p[0]))) for p, q in zip(o, offset(o, fl))]
    for t, fl, sink in H:                                           # heights aim at the point where each line meets the wing: straight edges
        rings.append([Vector((x, Y+y, lerp(P['z0'], wing_low(fx, Y+fy), t)+sink)) for (x, y), (fx, fy) in zip(ring(t, fl), ring(1, fl))])
    n = len(rings[0]); R.loft(b, rings, sharp=(), seam=(0, n//2), sharp_rings=(1,))


def store_top(x, phi=0.0):
    r = skin_r(NOSE-x); return Vector((x, Y+sin(phi)*r, Z+cos(phi)*r))


def rack(b):
    """what shows in the gap between pylon and store: two lug / hook blocks, the ejector foot, sway braces, the umbilical"""
    mid = sx(2.70); lug = .381                                      # lugs 30 in apart around the store's middle
    z0 = PYL['z0']
    for x, lx, w in ((mid+lug, .30, .105), (mid-lug, .30, .105), (mid, .15, .075)):
        lo = store_top(x).z-.040; hi = z0+.045
        R.box(b, (x, Y, (lo+hi)/2), (lx, w, hi-lo), r=.008, seg=1)
    phi = radians(27)
    for x in (mid+lug+.10, mid-lug-.10):
        for sd in (1, -1):
            p = store_top(x, phi*sd); n = Vector((0, sin(phi)*sd, cos(phi)))
            top = p+n*.082; root = Vector((x, Y+sd*.045, z0-.004)); q = p+n*.052
            sec = R.rounded_poly([(-.026, -.017), (.026, -.017), (.026, .017), (-.026, .017)], .007, 1)
            R.sweep(b, [root, Vector((x, Y+sd*.115, z0-.006)), q+n*.004, q+(q-root).normalized()*.022], sec, up=(0, 0, 1), scale=[1.15, 1.1, .92, .80])
            R.tube(b, [p-n*.012, top], .0115, 6)                   # jack screw
            R.revolve(b, [(-.030, 0), (-.030, .036), (.006, .036), (.014, .019), (.014, 0)], 12, p, n)   # swivel pad on the store
            R.revolve(b, [(0, 0), (0, .019), (.014, .019), (.014, 0)], 6, p+n*.070, n)                              # lock nut
    x = mid-lug-.42; p = store_top(x)                               # fuel / electric umbilical, aft of the rack
    R.tube(b, [p-Vector((0, 0, .035)), Vector((x-.01, Y, z0+.05))], .030, 14)
    R.revolve(b, [(-.035, 0), (-.035, .050), (.010, .050), (.010, 0)], 16, p, Vector((0, 0, 1)))


def build(mat, ctx=None):
    b = R.new(); body(b); shaft(b); tail_fairings(b)
    out = [R.make_object('mq25_store_body', b, mat)]
    b = R.new(); liner(b); out.append(R.make_object('mq25_store_cup_dark', b, mat))
    b = R.new(); pylon(b); R.sharp_by_angle(b, 40); rack(b); out.append(R.make_object('mq25_store_pylon', b, mat, sharp_deg=40))
    pv = bpy.data.objects.new('mq25_store_turbine_pivot', None); bpy.context.scene.collection.objects.link(pv)
    pv.location = TURB; pv.empty_display_size = .15; bpy.context.view_layer.update()
    b = R.new(); blades(b); out.append(R.make_object('mq25_store_turbine', b, mat, parent=pv, pivot=TURB))
    b = R.new(); hub(b); out.append(R.make_object('mq25_store_turbine_hub', b, mat, parent=pv, pivot=TURB)); spin(pv)
    b = R.new(); blur(b, 0); o = R.make_object('mq25_store_turbine_blur', b, blur_material()); out.append(o)
    show(out[3], AIR_ARG, AIR_FRAME, False, True); show(o, GEAR_ARG, HALF_FRAME, True, False)      # still blades with weight on wheels, veil with the gear up
    # the turning set is modeled 45 deg off the still one: the paint stages see both at once, and they must not coincide there
    ps = bpy.data.objects.new(SPIN_NODE, None); bpy.context.scene.collection.objects.link(ps); ps.location = TURB; ps.empty_display_size = .12; bpy.context.view_layer.update()
    b = R.new(); blades(b, 8+45); out.append(R.make_object('mq25_store_turbine_spin', b, mat, parent=ps, pivot=TURB)); fly(ps); show(out[6], GEAR_ARG, HALF_FRAME, True, False); write_keys()
    # struts unloaded: in the air, or parked cold (DCS leaves 1 / 4 / 6 at 0 until the aircraft wakes, wings folded all that time: runs 11 and 12)
    air = gate('mq25_store_turbine_air', pv, AIR_ARG, AIR_FRAME, True, False); flying = gate('mq25_store_turbine_unfolded', air, FOLD_ARG, HALF_FRAME, True, False)
    b = R.new(); blades(b); out.append(R.make_object('mq25_store_turbine_cold', b, mat, parent=air, pivot=TURB)); show(out[7], FOLD_ARG, HALF_FRAME, False, True)
    b = R.new(); blur(b, 1); d = R.make_object('mq25_store_turbine_blur_air', b, blur_material(), parent=flying, pivot=TURB); out.append(d); show(d, GEAR_ARG, HALF_FRAME, False, True)
    o.hide_render = d.hide_render = True                            # keeps them out of detail_r's AO bake; the exporter does not look at this flag
    return out                                                      # meshes only; the pivots and gates are parents


# ------------------------------------------------------------------ checks and stand-alone run
def tree(o):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])


def check(objs, wing=None):
    V = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]; r = lambda v: hypot(v.y-Y, v.z-Z); bad = []

    def say(ok, t):
        print(('ok   ' if ok else 'FAIL ')+t)
        if not ok: bad.append(t)
    near = [v for v in V if r(v) <= .33 and -2.3 < v.x < -1.5]; xl = min(v.x for v in near); ring = max(r(v) for v in near if v.x < xl+.005)
    say(abs(xl+1.8) <= .001 and abs(ring-.270) < .001, f'C46 lip X {xl:.4f} outer radius {ring:.4f}')
    say(min(r(v) for v in near if v.x < -1.57) >= .20 and any(-1.57 <= v.x <= -1.50 and .15 <= r(v) <= .26 for v in V), f'C47 mouth radius {min(r(v) for v in near if v.x < -1.57):.4f}')
    a, b = Vector((LIP, Y, Z)), Vector((-16, 3.5, -1.75)); d = b-a; aft = [v for v in V if v.x < LIP-.001]
    say(not aft, f'C49 nothing aft of the lip plane ({len(aft)} vertices)')
    # everything of ours except the store's own aft end, against the hose line
    P = [v for v in objs[2].data.vertices]; m = min((v.co-a-d*min(max((v.co-a).dot(d)/d.dot(d), 0), 1)).length for v in P)
    say(m >= .40, f'C49 pylon clear of the hose line: {m:.3f} m')
    # the free bore of the cup: rays inward from the axis; nothing nearer than the liner
    T = [tree(o) for o in objs]; low = 9
    for i in range(24):
        for k in range(1, 25):
            f = 2*pi*i/24; u = Vector((0, sin(f), cos(f))); o = Vector((LIP+.0098*k, Y, Z))
            low = min(low, min(h[3] for t in T for h in [t.ray_cast(o, u)] if h[0]))
    say(low >= .2125, f'cup bore free to radius {low:.4f}')
    x = [v.x for v in V]; say(abs(max(x)-min(x)-S['length']) < .002, f'store length {max(x)-min(x):.3f}, max dia {2*max(r(v.co) for v in objs[0].data.vertices if v.co.x < 3.0):.3f}')
    # turbine: local frame, spin clearance, exactly one turn
    o, hb, disc = objs[3:6]; sp, cold, dense = objs[6:9]; pv = o.parent; I = [abs(o.matrix_basis[i][j]-(i == j)) for i in range(4) for j in range(4)]+[abs(o.matrix_parent_inverse[i][j]-(i == j)) for i in range(4) for j in range(4)]
    say(max(I) < 1e-6 and (pv.matrix_world.translation-TURB).length < 1e-6, f'turbine local transform is identity, pivot {tuple(round(c, 4) for c in pv.matrix_world.translation)}')
    back = min(v.co.x for v in hb.data.vertices)+TURB.x; blade = min(min(v.co.x for v in o.data.vertices if hypot(v.co.y, v.co.z) > .11)+TURB.x, min((q.matrix_world @ v.co).x for q in (disc, dense) for v in q.data.vertices))
    say(back > sx(.285) and blade > sx(.285)+.03, f'turbine ahead of the store nose at every angle: hub by {(back-sx(.285))*1e3:.0f} mm, blades and disc by {(blade-sx(.285))*1e3:.0f} mm')
    sc = bpy.context.scene; f0 = sc.frame_current; ang = []
    for f in (0, 100, 112.5, 125, 150, 175, 200):
        sc.frame_set(int(f), subframe=f % 1); ang.append(round(degrees(pv.rotation_euler.x), 2))
    sc.frame_set(f0); say(ang == [0, 0, 45, 90, 180, 270, 360], f'{pv.animation_data.action.name}: degrees at frames 0 100 112.5 125 150 175 200 = {ang}')
    def seen(q, args):                                              # own switch and every switch above it, as DCS nests them
        while q:
            ad = q.animation_data; c = next((c for c in fcurves(ad) if c.data_path == 'VISIBLE'), None) if ad and ad.action else None
            if c and c.evaluate(100+100*args.get(int(ad.action.name.split('_')[0]), 0)) < .5: return False
            q = q.parent
        return True
    names = ('still', 'cold', 'spin', 'veil', 'dense'); Q = (o, cold, sp, disc, dense); wrong = []; n = 0
    for g in (-1, 0, .1, .49, .499, .5, .501, .6, 1):
        for w in (-1, 0, .02, .049, .05, .056, .4, 2/3, 1):
            for fo in (0, .3, .499, .5, 1):
                if g < .5 and (w >= .05 or fo >= .5): continue      # gear up on the ground or with the wings folded: does not occur
                got = {k for k, q in zip(names, Q) if seen(q, {0: g, 4: w, 8: fo})}; n += 1
                want = {'spin', 'veil'} if g < .5 else {'still'} if w >= .05 else {'cold'} if fo >= .5 else {'dense'}
                if got != want: wrong.append((g, w, fo, sorted(got)))
    say(not wrong and (AIR_ARG, GEAR_ARG, FOLD_ARG) == (4, 0, 8), f'who shows at {n} combinations of arguments 0 / 4 / 8: exactly one of still, cold, spin + veil, dense {wrong[:4] or ""}')
    A = [q.animation_data.action.name for q in (o, disc, sp, cold.parent, dense.parent, cold, dense)]; say(A == ['4_store_turbine', '0_store_turbine_blur', '0_store_turbine_spin', '4_store_turbine_air', '8_store_turbine_unfolded', '8_store_turbine_cold', '0_store_turbine_blur_air'], 'actions '+', '.join(A))
    I = max(abs(m[i][j]-(i == j)) for q in (cold, dense, cold.parent, dense.parent) for m in (q.matrix_basis, q.matrix_parent_inverse) for i in range(4) for j in range(4))
    say(I < 1e-6 and [tuple(v.co) for v in cold.data.vertices] == [tuple(v.co) for v in o.data.vertices], 'cold blades = still blades, gates and children sit on the pivot untransformed')
    ps = sp.parent; fc = [c for c in fcurves(ps.animation_data) if c.data_path == 'rotation_euler']; x = next(c for c in fc if c.array_index == 0); K = [tuple(k.co) for k in x.keyframe_points]
    et = max(abs(f/100-1-v) for (f, _), (v, _) in zip(K, SPIN_KEYS)); ea = max(abs(degrees(q)-w) for (_, q), (_, w) in zip(K, SPIN_KEYS))
    mid = max(abs(degrees(x.evaluate(100+100*(i+.5)/480))-360*SPIN_TURNS*(i+.5)/480) for i in range(480))
    say(len(K) == 4*SPIN_TURNS+1 and et < 1e-6 and ea < 1e-3 and mid < .01 and ps.name == SPIN_NODE and (ps.matrix_world.translation-TURB).length < 1e-6 and ps.rotation_euler[1] == ps.rotation_euler[2] == 0,
        f'{ps.animation_data.action.name}: {len(K)} keys, {SPIN_TURNS} turns, key time off by {et:.1e}, key angle by {ea:.1e} deg, between keys by {mid:.1e} deg')
    Q = [Euler((radians(w), 0, 0)).to_quaternion() for _, w in SPIN_KEYS]; say(all(p.dot(q) > .7 for p, q in zip(Q, Q[1:])), 'spin keys: neighboring quaternions on the same side (no short-way flip)')
    say(len({(round(hypot(v.co.y, v.co.z), 5), round(v.co.x, 5)) for v in sp.data.vertices} ^ {(round(hypot(v.co.y, v.co.z), 5), round(v.co.x, 5)) for v in o.data.vertices}) <= 8, 'turning blades = still blades, turned 45 deg')
    say(hb.parent == pv and hb.animation_data is None, 'hub: always visible, turns with the pivot')
    if wing:
        t = tree(wing); worst = 0; top = []; pyl = [v.co for v in objs[2].data.vertices if v.co.z > .2]
        for v in pyl:
            lo = t.ray_cast(Vector((v.x, v.y, -5)), Vector((0, 0, 1)))[0]; up = t.ray_cast(Vector((v.x, v.y, 5)), Vector((0, 0, -1)))[0]
            if lo is None: continue
            if v.z > lo.z-.03 and abs(lo.z-wing_low(v.x, v.y)) > worst: worst, wv = abs(lo.z-wing_low(v.x, v.y)), (round(v.x, 3), round(v.y, 3), round(lo.z, 3))
            if v.z > wing_low(v.x, v.y)+.04: top.append((v.z-lo.z, up.z-v.z))
        say(min(q[0] for q in top) >= .030 and min(q[1] for q in top) >= .010, f'pylon top buried {min(q[0] for q in top)*1e3:.0f}..{max(q[0] for q in top)*1e3:.0f} mm in the wing, {min(q[1] for q in top)*1e3:.0f} mm below its upper skin; wing_low table off by max {worst*1e3:.1f} mm at {wv}')
    if bad: raise R.RlibError('store: '+' | '.join(bad))


def standin_wing(mat):
    """STAND-IN from layout.py, context only, never exported"""
    b = R.new(); rings = []
    for y in (2.0, 2.6, 3.2, 3.8, 6, 9, L.HALF_SPAN):
        le, c, z, tc = L.wing_at(y); rings.append(R.place_airfoil(R.supercritical(tc, .01, 20), Vector((le, y, z)), c))
    R.loft(b, rings, sharp=(0, -1), cap0='flat', cap1='flat'); return R.make_object('mq25_standin_wing', b, mat, sharp_deg=40)


if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--')+1:]; out = A[A.index('--out')+1]; os.makedirs(out, exist_ok=True); R.clear_scene()
    if '--paint' in A: paint_blur()
    M = R.material('Airframe'); ob = build(M); R.check_scene(budget=L.BUDGET['store']); wing = None
    for fam in (A[A.index('--with')+1].split(',') if '--with' in A else []):
        try: __import__('part_'+fam).build(M, {})
        except Exception as e: print('CONTEXT', fam, 'did not build:', type(e).__name__, e)
    wing = bpy.data.objects.get('mq25_wing_tail_wingL')
    if '--standin' in A and not wing: standin_wing(M)
    check(ob, wing)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), 'store.blend'))
