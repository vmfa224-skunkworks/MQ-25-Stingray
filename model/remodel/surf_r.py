# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Shared tools of the three surface stages (uv_r, livery_r, detail_r). Numpy + Blender only; runs in 4.5 and 5.x, CPU, no bakes
except the ambient occlusion (detail_r). Everything works from object names, world positions, islands and seams, never indices.
Pose: frame 200 (every argument 1: gear DOWN, doors open) with the wings SPREAD and the carrier actions OFF (legs parked, wheels straight, launch bar
and hook stowed: carrier_r.py); all positions in WORLD space (the outer wing panels are
modeled in the space of their fold pivots: always go through Part, never through the raw vertices).
How the textures are made: every UV triangle is rasterized once (Raster), which gives each covered texel its triangle and
barycentric weights; colors are then computed per texel from world position, so markings and lines do not care about islands."""
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import layout as L, part_wing_tail as PW, carrier_r as CR

CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX', 'HOOK', 'WHEEL_F', 'WHEEL_L', 'WHEEL_R', 'LAUNCH_BAR'}
LIVERIES = ('navy_tps', 'navy_gray', 'navy_test_orange')          # first = the material's image
T0 = time.time()


def say(*a): print('SURF %6.1f s ' % (time.time()-T0), *a, flush=True)
def die(t): print('SURF ERROR', t); sys.stdout.flush(); os._exit(3)     # an exception leaves blender -b with exit code 0
def args(): return sys.argv[sys.argv.index('--')+1:]
def opt(k, d=None): A = args(); return A[A.index(k)+1] if k in A else d


FOLDED = []                                                        # fold actions found on: put back by save_blend
CARRIER = []                                                       # the same for the carrier actions


def fold(v):
    """pose both wing folds by hand, 0 = spread, 1 = folded; the fold actions must be off"""
    for p, sg in zip(PW.fold_pivots(), (1, -1)): p.rotation_euler = (0, sg*math.radians(PW.FOLD['deg'])*v, 0)
    bpy.context.view_layer.update()


def visual():
    """painted meshes in name order (material Airframe, no collision cells, not the turbine's blur disc: it has a material of its own)"""
    if any(p.animation_data and p.animation_data.action for p in PW.fold_pivots()): say('fold actions are on: taken off while painting, put back at the save'); FOLDED.append(1); PW.fold_actions(False)
    if CR.state(): say('carrier actions are on: taken off while painting, put back at the save'); CARRIER.append(1); CR.actions(False)
    fold(0)
    bpy.context.scene.frame_set(200); bpy.context.view_layer.update()
    parked()
    v = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in CELLS and not o.name.endswith('_collision') and any(s.material and s.material.name == 'Airframe' for s in o.material_slots)]
    if not v: die('no mesh with material Airframe')
    return sorted(v, key=lambda o: o.name)


def parked():
    """the pose every paint stage works in; a wrong one would bake wrong shadows without a word (R2)"""
    D = bpy.data.objects; z = [min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in (D[f'mq25_gear_tire{s}_dark'] for s in 'NLR')]; h = D['hook_point'].matrix_world.translation
    if max(abs(q-L.GROUND_Z) for q in z) > 1e-3 or (h-Vector(L.HOOK['point_stowed'])).length > .002 or any(max(map(abs, D[n].rotation_euler)) > 1e-6 for n in CR.PH.NODES): die(f'not the parked pose: tires at Z {z}, hook_point {tuple(h)}')
    say('pose: tires at Z %.4f / %.4f / %.4f, hook stowed, bay doors closed, wings spread' % tuple(z))


class Part:
    """one object as arrays in world space"""
    def __init__(s, o):
        s.o, s.name, me = o, o.name, o.data; M = np.array(o.matrix_world); n = len(me.vertices); c = np.empty(n*3); me.vertices.foreach_get('co', c)
        s.V = c.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; me.calc_loop_triangles(); k = len(me.loop_triangles)
        a = np.empty(k*3, np.int32); me.loop_triangles.foreach_get('vertices', a); s.tv = a.reshape(-1, 3)
        a = np.empty(k*3, np.int32); me.loop_triangles.foreach_get('loops', a); s.tl = a.reshape(-1, 3)
        s.tf = np.empty(k, np.int32); me.loop_triangles.foreach_get('polygon_index', s.tf); s.nf = len(me.polygons)
        a = np.empty(len(me.loops)*3, np.float32); me.corner_normals.foreach_get('vector', a); s.N = a.reshape(-1, 3)@np.linalg.inv(M[:3, :3])
        p = s.V[s.tv]; cr = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]); s.ta = np.linalg.norm(cr, axis=1)/2; s.tn = cr/np.maximum(s.ta*2, 1e-15)[:, None]
        w = np.bincount(s.tf, s.ta, s.nf); s.fa = w; q = np.maximum(w, 1e-15)[:, None]
        s.fn = np.stack([np.bincount(s.tf, s.tn[:, i]*s.ta, s.nf) for i in range(3)], 1)/q; s.fc = np.stack([np.bincount(s.tf, p[:, :, i].mean(1)*s.ta, s.nf) for i in range(3)], 1)/q
        s.fn /= np.maximum(np.linalg.norm(s.fn, axis=1), 1e-9)[:, None]

    def uv(s):
        u = s.o.data.uv_layers.get('UVMap'); a = np.empty(len(s.o.data.loops)*2, np.float32); u.data.foreach_get('uv', a); return a.reshape(-1, 2).astype(np.float64)

    def set_uv(s, a): s.o.data.uv_layers['UVMap'].data.foreach_set('uv', a.astype(np.float32).ravel()); s.o.data.update()

    def bvh(s): return BVHTree.FromPolygons([Vector(v) for v in s.V], [tuple(int(i) for i in t) for t in s.tv])

    def comps(s, cut):
        """face -> component; edges for which cut(edge index) is set separate faces"""
        me = s.o.data; ef = {}
        for f in me.polygons:
            for e in f.loop_indices: ef.setdefault(me.loops[e].edge_index, []).append(f.index)
        up = list(range(s.nf))
        def find(i):
            while up[i] != i: up[i] = up[up[i]]; i = up[i]
            return i
        for e, fs in ef.items():
            if not cut[e]:
                for g in fs[1:]: up[find(fs[0])] = find(g)
        _, out = np.unique([find(i) for i in range(s.nf)], return_inverse=True); return out

    def seams(s): a = np.zeros(len(s.o.data.edges), bool); s.o.data.edges.foreach_get('use_seam', a); return a
    def shells(s): return s.comps(np.zeros(len(s.o.data.edges), bool))

    def singular(s, uv):
        """per triangle: (largest, smallest) UV scale, UV units per meter, and d(world)/dU, d(world)/dV"""
        p = s.V[s.tv]; q = uv[s.tl]; e1, e2 = p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]; f1, f2 = q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]
        det = f1[:, 0]*f2[:, 1]-f1[:, 1]*f2[:, 0]; d = np.where(np.abs(det) < 1e-18, 1e-18, det)[:, None]
        Pu = (e1*f2[:, 1:2]-e2*f1[:, 1:2])/d; Pv = (e2*f1[:, 0:1]-e1*f2[:, 0:1])/d
        a, b, c = (Pu*Pu).sum(1), (Pu*Pv).sum(1), (Pv*Pv).sum(1); r = np.sqrt(((a-c)/2)**2+b*b); hi, lo = np.sqrt((a+c)/2+r), np.sqrt(np.maximum((a+c)/2-r, 1e-30))
        return 1/lo, 1/hi, Pu, Pv, det


# ------------------------------------------------------------------ what each face is
def chine(body):
    """X -> z of the chine edge, read from the body mesh itself: at each station the vertex farthest out"""
    V = body.V; V = V[(V[:, 0] < L.NOSE_X-.001) & (V[:, 0] > L.TAIL_X+.001) & (V[:, 1] > 0)]; order = np.argsort(-V[:, 1])
    W = V[order]; keys = np.round(W[:, 0], 2); _, i = np.unique(keys, return_index=True); W = W[i]
    env = np.interp(W[:, 0], *zip(*sorted((L.X(x), w) for x, w in L.CHINE_HALF_WIDTH))); W = W[W[:, 1] > env-.12]       # drop well rims and other inner points
    x, y, z = W.T; keep = np.ones(len(x), bool)
    for _ in range(3): keep &= y > np.convolve(np.pad(np.where(keep, y, np.interp(x, x[keep], y[keep])), 3, 'edge'), np.ones(7)/7, 'valid')-.03
    return x[keep], z[keep]


def facet(x):
    """world X (array) -> (lowest, highest Z) of the flat side facet: side art and side panels must lie between them"""
    import part_fuselage as F
    q = np.linspace(-7.6, 7.4, 151); a = np.array([(s.fl.c[1], s.sh.a[1]) for s in (F.Sec(L.X(0)-v) for v in q)]); return np.interp(x, q, a[:, 0]), np.interp(x, q, a[:, 1])


def body_inside(body):
    """distance of each body face below the uncut outer skin (wells, inlet and nozzle pockets)"""
    import part_fuselage as F, rlib as R
    b = F.skin(True); t = R.bvh(b); b.free(); d = np.empty(body.nf)
    for i, c in enumerate(body.fc):
        p, n, _, _ = t.find_nearest(Vector(c)); d[i] = -(Vector(c)-p).dot(n)
    return d


def is_wing(n): return n.startswith(('mq25_wing_tail_wing', 'mq25_wing_tail_outer'))      # inner part and folding panel


def fold_joint(p):
    """wing parts: per face 0 = skin, 1 = the fold groove (lip to floor: the thin line of the spread wing), 2 = surfaces of the open joint (end rib,
    pocket, stiffeners, lugs, truss). The skin ends at the ring of edges on the lip of the groove."""
    g, w = PW.FOLD_Y, PW.GROOVE['w']/2; ay = np.abs(p.V[:, 1]); lab = np.zeros(p.nf, int); lip = np.abs(ay-(g+(w if 'outer' in p.name else -w))) < 1e-4
    e = np.empty(len(p.o.data.edges)*2, np.int32); p.o.data.edges.foreach_get('vertices', e); c = p.comps(lip[e.reshape(-1, 2)].all(1)); T = ay[p.tv]
    lo, hi = np.full(c.max()+1, 9.), np.zeros(c.max()+1); np.minimum.at(lo, c[p.tf], T.min(1)); np.maximum.at(hi, c[p.tf], T.max(1))
    lab[((lo > g-PW.FOLD['pocket'][-1]-.010) & (hi < g+PW.FOLD['pocket'][1]+.008))[c]] = 2
    a, b = np.full(p.nf, 9.), np.zeros(p.nf); np.minimum.at(a, p.tf, T.min(1)); np.maximum.at(b, p.tf, T.max(1)); lab[(lab == 2) & (a > g-w-1e-4) & (b < g+w+1e-4) & (b-a > 3e-4)] = 1
    if not (lab == 1).any() or not (lab == 2).any(): die(f'{p.name}: fold groove or joint surfaces not found')
    return lab


def is_surface(n): return n.startswith(('mq25_wing_tail_flaperon', 'mq25_wing_tail_spoiler'))      # R6: moving panels of the outer wing (NOTES-control-surfaces.md)


def surface_frame(tag, side):
    """world -> hinge space (x forward, y along the hinge line, z up) of a surface of the outer wing"""
    return np.array(bpy.data.objects[f'mq25_wing_tail_{tag}_{side}_frame'].matrix_world.inverted())


def surface_kinds(p, kind):
    """R6: what shows when the surfaces move. Outer panel: cove around the flaperon noses = DARK, spoiler bay = BAY. Flaperon: end plates = DARK, rest skin.
    Spoiler: upper side = skin, the rest WHITE. -> (gap per face 0..1 = edge seen through the slit of the closed spoiler, faces that are in sight only when open)"""
    n, s = p.name, p.name[-1]; gap = np.zeros(p.nf); seen = np.zeros(p.nf, bool); loc = lambda M, v, w=1: v@M[:3, :3].T+M[:3, 3]*w; y = np.abs(p.fc[:, 1]); I = PW.L
    if 'outer' in n:
        M = surface_frame('flap_in', s); c, m = loc(M, p.fc), loc(M, p.fn, 0); r = np.hypot(c[:, 0], c[:, 2]); inward = -(c[:, 0]*m[:, 0]+c[:, 2]*m[:, 2])/np.maximum(r, 1e-9)
        cove = (r < .09) & (c[:, 0] > -.012) & (y > I.FLAPERON_IN[0]-.03) & (y < I.FLAPERON_OUT[1]+.03) & (inward > .6); ends = (np.abs(m[:, 1]) > .95) & (c[:, 0] < .06) & (y > I.FLAPERON_IN[0]-.03) & (y < I.FLAPERON_OUT[1]+.03) & (c[:, 0] > -.6)
        M = surface_frame('spoiler_in', s); v = loc(M, p.V); isl = p.comps(p.seams()); k = isl.max()+1; f = isl[p.tf]; lo = np.full((k, 3), 9.); hi = np.full((k, 3), -9.); T = v[p.tv]
        for a in range(3): np.minimum.at(lo[:, a], f, T[:, :, a].min(1)); np.maximum.at(hi[:, a], f, T[:, :, a].max(1))
        yy = np.abs(p.V[:, 1])[p.tv]; yl = np.full(k, 99.); yh = np.zeros(k); np.minimum.at(yl, f, yy.min(1)); np.maximum.at(yh, f, yy.max(1))
        bay = ((hi[:, 0] < .02) & (lo[:, 0] > -.40) & (yl > I.SPOILERS[0][0]-.03) & (yh < I.SPOILERS[1][1]+.03) & (hi[:, 2] < .02) & (lo[:, 2] > -.08) & (lo[:, 2] < -.02))[isl]
        if not cove.any() or not bay.any(): die(f'{n}: cove ({cove.sum()}) or spoiler bay ({bay.sum()} faces) not found')
        kind[cove] = DARK; kind[bay] = BAY; seen = cove | bay | ends; say(f'{n}: cove {p.fa[cove].sum():.3f} m2, spoiler bay {p.fa[bay].sum():.3f} m2, slot ends {p.fa[ends].sum():.4f} m2')
    elif 'flaperon' in n: sh = p.shells(); kind[sh != np.argmax(np.bincount(sh, p.fa))] = DARK; seen[:] = True
    else:
        M = surface_frame('spoiler_'+n[len('mq25_wing_tail_spoiler_'):-1], s); c, m = loc(M, p.fc), loc(M, p.fn, 0); top = m[:, 2] > .8; sh = p.shells(); top &= sh == np.argmax(np.bincount(sh, p.fa)); kind[~top] = WHITE
        gap[~top & (np.abs(m[:, 2]) < .75) & (sh == np.argmax(np.bincount(sh, p.fa)))] = 1; seen[:] = True
        if not .8 < p.fa[top].sum()/(p.fa[sh == np.argmax(np.bincount(sh, p.fa))].sum()/2) < 1.2: die(f'{n}: upper side not found ({p.fa[top].sum():.3f} m2)')
    return gap, seen


VERTICAL = .05                                                     # |normal Z| of a face that counts as vertical (rounding must never decide its color)
TWIN = {'mq25_store_turbine_spin': 'mq25_store_turbine', 'mq25_store_turbine_cold': 'mq25_store_turbine'}      # the same blades (turned 45 deg / in the same place), never shown together: painted alike, blind to each other
def twins(a, b): return a != b and TWIN.get(a, a) == TWIN.get(b, b)
SKIN, WHITE, DARK, METAL, LIP, STEEL, BAY = 0, 1, 2, 3, 4, 5, 6            # BAY = spoiler bay: livery color, shaded, no markings; SKIN = livery color; WHITE = gear bays, legs, door insides, hook arm; STEEL = hook shoe
BAY_PARTS = ('mq25_gear_wells', 'mq25_hook_bay')                   # fixed ribs and fittings in the wells and the hook bay
HOOK_SEEN = ('mq25_hook_arm', 'mq25_hook_shoe', 'mq25_hook_door_')  # shut away in the pose of the paint stages, in plain sight when the bay is open


def hook_open(v):
    """pose the hook by hand, 0 = stowed and doors closed (every stage), 1 = doors open, arm down (AO of what is inside); its actions must be off"""
    D = bpy.data.objects; D[CR.HOOK_PIVOT].rotation_euler = (0, -math.radians(CR.PH.DOWN_DEG)*v, 0)
    for n in CR.PH.DOOR_PIVOTS: D[n].rotation_euler = (0, math.radians(D[n]['open_deg'])*v, 0)
    bpy.context.view_layer.update()


def classify(parts):
    """name -> dict(kind per face, under per face [1 = lower color], well per face [bool]). Position and islands decide, not normals."""
    import part_fuselage as F, rlib as R
    by = {p.name: p for p in parts}; body = by['mq25_fuselage_body']; cx, cz = chine(body); out = {}; b = F.skin(True); hull = R.bvh(b); b.free()
    for p in parts:
        n = p.name; q = outer = gap = joint = None; kind = np.zeros(p.nf, int); under = np.zeros(p.nf); well = np.zeros(p.nf, bool); zc = np.interp(p.fc[:, 0], cx, cz); seen = np.zeros(p.nf, bool)
        if '_dark' in n: kind[:] = DARK
        elif n == 'mq25_fuselage_body':
            # the chine is a marked seam from nose to tail: every piece between seams is wholly above or below it (vote); walls by height
            isl = p.comps(p.seams()); q = (np.bincount(isl, p.fa*p.fn[:, 2])/np.maximum(np.bincount(isl, p.fa), 1e-12))[isl]
            under = np.where(np.abs(q) > .15, q < 0, p.fc[:, 2] < zc).astype(float); d = body_inside(p); x, y, z = p.fc.T
            well = (d > .012) & (z < zc+.32) & (x > -6.3) & (x < 6.5)
            hk = L.HOOK['bay']; well |= (d > .012) & (np.abs(y) < hk['half_width']+.010) & (x < hk['x0']+.010) & (x > hk['x1']-.010) & (z < hk['ceiling'][-1][1]+.025)      # hook bay (R5); the nozzle floor starts 55 mm above its ceiling
            kind[(x < L.TAIL_X+.16) & (p.fn[:, 0] < -.6)] = LIP          # pale edge around the nozzle slot (owner 12)
            kind[well] = WHITE                                       # takes in the duct pocket low in the body too: behind its dark liner, never seen
        elif n.startswith('mq25_wing_tail'):                       # by island: the seam runs along the leading and trailing edge
            joint = fold_joint(p) if is_wing(n) else np.zeros(p.nf, int); fa = p.fa*(joint == 0)
            isl = p.comps(p.seams()); q = np.bincount(isl, fa*p.fn[:, 2])/np.maximum(np.bincount(isl, fa), 1e-12); kind[joint == 2] = WHITE
            under = np.where((np.abs(q[isl]) > .15) & (joint == 0), q[isl] < 0, p.fn[:, 2] < np.where(joint == 1, -.01, -VERTICAL)).astype(float)      # wing tip, slot ends: upper color
            if hasattr(PW, 'SURF') and (is_surface(n) or 'outer' in n):
                e, seen = surface_kinds(p, kind); under[kind == BAY] = 0; gap = e[p.tf][:, None]*np.ones((1, 3)) if e.any() else None
        elif n.startswith('mq25_store'): under[:] = 1
        elif n.startswith('mq25_fuselage'): under[:] = np.average(p.fc[:, 2]-zc, weights=p.fa) < -.05     # small parts: one color each (probes, slot, turret collar)
        elif 'door' in n:                                           # outside and rim of the closed door = skin (no pale outline in flight), the rest is the white inside
            kind[:] = WHITE; sh = p.shells(); big = np.argmax(np.bincount(sh, p.fa)); sc = bpy.context.scene
            sc.frame_set(100); bpy.context.view_layer.update(); q = Part(p.o); sc.frame_set(200); bpy.context.view_layer.update()
            o = (sh == big) & (q.fn[:, 2] < .3); kind[o] = SKIN; under[:] = 1
            near = [hull.find_nearest(Vector(c)) for c in q.fc]; outer = np.array([h[3] < .001 and abs(h[1].dot(Vector(m))) > math.cos(math.radians(15)) for h, m in zip(near, q.fn)]) & o
            edge = (sh == big) & ~outer & np.array([h[3] < .0195 and abs(h[1].dot(Vector(m))) < .6 for h, m in zip(near, q.fn)]); gap = edge[p.tf][:, None]*np.ones((1, 3))     # the door's own edge, seen through the closed gap
        elif 'chrome' in n or 'piston' in n: kind[:] = METAL
        elif n == 'mq25_hook_shoe': kind[:] = STEEL                     # bare, worn steel; no bands on the arm: no photo shows any (NOTES-hook.md)
        elif n.startswith(('mq25_gear', 'mq25_hook')): kind[:] = WHITE
        if n.endswith('_body') and n.startswith('mq25_fuselage') or n in BAY_PARTS:                       # well walls: dark from the skin to GAP_DEEP below it, by depth of the texel
            if n in BAY_PARTS: wall = np.ones(p.nf, bool)
            else: wall = kind == WHITE
            v = np.unique(p.tv[wall[p.tf]]); dep = np.full(len(p.V), 9.); dep[v] = [hull.find_nearest(Vector(c))[3] for c in p.V[v]]; gap = np.where(wall[p.tf][:, None], dep[p.tv], 9.); gap = ('depth', gap)
        out[n] = dict(kind=kind, under=under, well=well, closed=q if 'door' in n else None, outer=outer, gap=gap, joint=joint, seen=seen)      # joint: wings and fins only; doors: Part at frame 100; faces lying on the closed skin
    for p in parts:                                                # right wing and fin = mirror image of the left, face by face: same color by construction
        if not (p.name.startswith('mq25_wing_tail') and p.name.endswith('R')): continue
        q = by[p.name[:-1]+'L']
        if q.nf != p.nf or np.abs(q.fc*[1, -1, 1]-p.fc).max() > 1e-3: die(f'{p.name} is not the mirror image of {q.name}')
        for k in ('kind', 'under', 'joint'): out[p.name][k] = out[q.name][k].copy()
    return out


GAP_DEEP = .030                                                    # m below the skin


def in_gap(c, t, w, px):
    """0..1 per texel: surface seen through the gap of a closed gear door (door edge, first GAP_DEEP of the well wall): gets the dark gap color"""
    g = c['gap']
    if g is None: return np.zeros(len(t))
    if isinstance(g, tuple): return np.clip((GAP_DEEP-(g[1][t]*w).sum(1))/px+.5, 0, 1)
    return g[t][:, 0]


# ------------------------------------------------------------------ texels
class Raster:
    """covered texels of the atlas: pix (flat index), tri (global triangle), bary; twice = texels hit by two triangles' interiors"""
    def __init__(s, parts, S):
        s.S = S; s.parts = parts; s.off = np.cumsum([0]+[len(p.tv) for p in parts]); own = np.full(S*S, -1, np.int32); s.twice = 0; s.pairs = {}; bw = np.zeros((S*S, 2), np.float32)
        base = 0
        for p in parts:
            T = p.uv()[p.tl]*S-.5; lo = np.maximum(np.ceil(T.min(1)-1e-6).astype(int), 0); hi = np.minimum(np.floor(T.max(1)+1e-6).astype(int), S-1)
            A = T[:, 0]; e1, e2 = T[:, 1]-A, T[:, 2]-A; D = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]
            for t in np.nonzero((hi >= lo).all(1) & (np.abs(D) > 1e-12))[0]:
                x = np.arange(lo[t, 0], hi[t, 0]+1); y = np.arange(lo[t, 1], hi[t, 1]+1)[:, None]; dx, dy = x-A[t, 0], y-A[t, 1]
                b = (dx*e2[t, 1]-dy*e2[t, 0])/D[t]; c = (dy*e1[t, 0]-dx*e1[t, 1])/D[t]; m = (b >= -1e-7) & (c >= -1e-7) & (b+c <= 1+1e-7)
                if not m.any(): continue
                i = (y*S+x)[m]; bb, cc = b[m], c[m]; old = own[i] >= 0
                if old.any():
                    q = old & (bb > .02) & (cc > .02) & (bb+cc < .98); s.twice += int(q.sum())
                    for k in own[i[q]]: k = (parts[np.searchsorted(s.off, k, 'right')-1].name, p.name); s.pairs[k] = s.pairs.get(k, 0)+1
                own[i] = base+t; bw[i, 0] = bb; bw[i, 1] = cc
            base += len(p.tv)
        s.own = own; s.pix = np.nonzero(own >= 0)[0]; s.tri = own[s.pix]; s.b = bw[s.pix]; s.part = np.searchsorted(s.off, s.tri, 'right')-1

    def slices(s):
        """(part, selection of covered texels, local triangle, weights of the three corners)"""
        for k, p in enumerate(s.parts):
            m = np.nonzero(s.part == k)[0]
            if len(m): b = s.b[m]; yield p, m, s.tri[m]-s.off[k], np.column_stack((1-b[:, 0]-b[:, 1], b))

    def pos(s, p, t, w): return np.einsum('ij,ijk->ik', w, p.V[p.tv[t]])
    def nrm(s, p, t, w): n = np.einsum('ij,ijk->ik', w, p.N[p.tl[t]]); return n/np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


def grow(own, S, steps):
    """nearest covered texel for the empty ones, `steps` texels far (4-neighbors): returns the source index image"""
    src = np.where(own >= 0, np.arange(S*S), -1).reshape(S, S)
    for k in range(steps):
        new = src.copy()
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            r = np.roll(src, d, ax); e = [slice(None)]*2; e[ax] = 0 if d == 1 else -1; r[tuple(e)] = -1
            new = np.where((new < 0) & (r >= 0), r, new)
        src = new
    return src.ravel()


def save_png(path, name, rgb, S, noncolor=False):
    """rgb: S*S x 3, 0..1 as stored in the file. Replaces the image datablock `name` in place."""
    old = bpy.data.images.get(name); im = bpy.data.images.new('_new', S, S, alpha=False)
    if old: old.user_remap(im); bpy.data.images.remove(old)
    im.name = name
    im.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    a = np.ones((S*S, 4), np.float32); a[:, :3] = np.clip(rgb, 0, 1); im.pixels.foreach_set(a.ravel()); im.update()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); return im


def load_png(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)


def save_blend(out):
    fold(0)
    if FOLDED: PW.fold_actions(True)
    if CARRIER: CR.actions(True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), 'mq25.blend'), relative_remap=True)


def cycles_device():
    """CPU; with --gpu the graphics card through OPTIX or CUDA when Cycles finds one, else CPU with a printed line"""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    if '--gpu' not in args(): say('Cycles device: CPU'); return 'CPU'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA'):
            try: pr.compute_device_type = kind
            except TypeError: continue
            if hasattr(pr, 'refresh_devices'): pr.refresh_devices()
            else: pr.get_devices()
            hit = [d for d in pr.devices if d.type == kind]
            if hit:
                for d in pr.devices: d.use = d.type == kind
                sc.cycles.device = 'GPU'; say('Cycles device:', kind, [d.name for d in hit]); return kind
    except Exception as e: say('GPU setup failed:', repr(e))
    say('Cycles device: --gpu asked, no OPTIX or CUDA device found: CPU'); return 'CPU'
