# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, surface stage 3: panel lines, fasteners, light wear and ambient occlusion into the liveries; normal map; RoughMet.
blender -b DIR/mq25.blend -P detail_r.py -- --out DIR [--size 4096] [--liveries a,b,c] [--gpu] [--ao-samples 96]
Reads DIR/base/mq25_<livery>.png (livery_r.py), writes DIR/mq25_<livery>.png, mq25_nm.png (tangent space, DirectX: green DOWN),
mq25_roughmet.png (R = AO, G = roughness, B = metallic), adds the image nodes NM and ROUGHMET to `Airframe`, saves the blend. May be repeated.
The aircraft is very clean in the photos: few lines, thin, low contrast. All places in meters on the real shape (lists below)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
import layout as L, surf_r as S
from livery_r import Plane

LINE = .009                                          # panel line width, m
INK = .30; INK_FAST = .20                            # how much a line / a fastener darkens the paint
AO_REACH = .45; AO_INK = .30                         # m; darkening of the base color at full occlusion
# ---- body: frame joints (x_ref), rectangles / rounds on the skin: (proj, X, z or y, width, height, corner radius, fasteners)
FRAMES = ((1.10, 'ul'), (2.80, 'ul'), (9.55, 'u'), (10.45, 'l'), (12.75, 'l'), (13.30, 'u'), (14.95, 'ul'))      # u = above the chine, l = below
SIDE = [(5.50, .355, .50, .20, .03, 1), (3.35, .60, .80, .42, .05, 1)]                    # on the flat side facet (surf_r.facet)
TOP = [(4.15, 0, .60, .56, .05, 1), (3.35, 0, .60, .64, .05, 1), (-2.95, 0, .60, .42, .04, 1), (-3.55, .45, .22, .22, .11, 0), (-3.55, -.45, .22, .22, .11, 0)]
DECK_EDGE = (9.55, 13.30); COLLAR = (5.20, 8.65, .06)    # x_ref: deck panel edge along the shoulder; outline around the inlet collar, m outside it
OVAL = (-6.20, .17, .40)                             # recess ahead of the aft-deck grilles: X, half length, half width (owner 10, fitted camera)
BELLY = [(5.50, 0, .50, .60, .05, 1), (1.80, 0, .90, 1.10, .05, 1), (.25, .0, .95, 1.05, .05, 1), (-3.33, 0, .76, .90, .05, 1), 
         (1.60, 1.12, .46, 1.10, .05, 1), (-3.33, 1.20, .46, .90, .05, 1), (.30, 1.25, .20, .20, .10, 0), (-4.60, 1.05, .16, .16, .08, 0)]     # TOP / BELLY: width is across, height along X
BALL = (6.25, .225, .30)                             # sensor ball surround: X, dark gap to this radius, sloping recess to this one (dvids_9641126)
FOLD_CLEAR = (3.86, 5.04)                            # |y|: no painted lines or fasteners on the wing-fold hump
FOLD_LINE, FOLD_DEEP = .35, .30                      # wing fold: darkening of the groove (one thin line when spread), extra darkening of occluded corners in the open joint
import part_wing_tail as PW
MOVING = hasattr(PW, 'SURF')                         # R7: wing with moving panels
WING_SPARS = (.14, .60); WING_RIBS = (5.10, 7.60 if MOVING else 7.80, 11.15); SPOILER_Y = (5.05, 10.05); RIVETS = .75 if MOVING else .705; WING_OVALS = (5.35, 8.10, 9.0, 10.1)      # R6: the .60 spar line and the ribs stop at the spoilers (chord .50); rivets between spoiler and flaperon
STORE = [(1.10, .03, .24, .24, .12, 0), (3.30, .05, .25, .25, .125, 0), (2.55, .06, .36, .33, .04, 1), (4.33, -.21, .12, .07, .035, 0), (4.72, -.16, .12, .07, .035, 0)]   # NOTES-store.md: s, height over the axis


def ink(d, w, px):
    """coverage 0..1 of a line of width w at distance d, for a texel px wide"""
    return np.clip((np.maximum(w, 1.0*px)/2-np.abs(d))/px+.5, 0, 1)*np.minimum(1, w/px)


def dots(along, across, pitch, r, px):
    a = (along/pitch-np.floor(along/pitch)-.5)*pitch; d = np.hypot(a, across); return np.clip((r-d)/px+.5, 0, 1)


def panel(line, fast, q, P, fn, px, w, h, r, f):
    """rounded rectangle w (right) x h (up) on a stencil plane, with a fastener row 28 mm inside"""
    near = np.nonzero((np.abs(P-q.c).max(1) < math.hypot(w, h)*.75+.1))[0]; near = near[q.ok(P[near], fn[near], .4, .25)]
    if not len(near): return False
    u, v = q.uv(P[near]); a, b = np.abs(u)-w/2+r, np.abs(v)-h/2+r; d = np.hypot(np.maximum(a, 0), np.maximum(b, 0))+np.minimum(np.maximum(a, b), 0)-r; p = px[near]
    line[near] = np.maximum(line[near], ink(d, LINE, p))
    if f: along = np.where(a > b, v, u); fast[near] = np.maximum(fast[near], dots(along, d+.028, .070, .0045, p)*((a < -.02) | (b < -.02)))
    return True


def noise(P, scale, seed=0):
    q = P/np.array(scale)+seed*17.3; i = np.floor(q).astype(np.int64); f = q-i; f = f*f*(3-2*f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[:, 0]+dx)*73856093) ^ ((i[:, 1]+dy)*19349663) ^ ((i[:, 2]+dz)*83492791); h = (h ^ (h >> 13))*1274126177; h = ((h ^ (h >> 16)) & 0xFFFF)/65535.
                out = out+h*np.where(dx, f[:, 0], 1-f[:, 0])*np.where(dy, f[:, 1], 1-f[:, 1])*np.where(dz, f[:, 2], 1-f[:, 2])
    return out


def chordf(kind, x, ay):
    if kind == 'wing': (y0, x0, c0), (y1, x1, c1) = ((k['y'], k['le_X'], k['chord']) for k in (L.WING_ROOT, L.WING_TIP)); t = (ay-y0)/(y1-y0); c = c0+(c1-c0)*t; return (x0+(x1-x0)*t-x)/c, c
    (x0, y0, _), (x1, y1, _), (a0, b0, _), (a1, b1, _) = L.FIN_ROOT_LE, L.FIN_TIP_LE, L.FIN_ROOT_TE, L.FIN_TIP_TE
    le = x0+(x1-x0)*(ay-y0)/(y1-y0); c = le-(a0+(a1-a0)*(ay-b0)/(b1-b0)); return (le-x)/c, c


def detail(p, P, fn, un, k, px, ctx, own=True):
    """-> line, fastener, shade (darkening 0..1), wear (lightening) per texel"""
    n = len(P); line, fast, shade, wear, dent = (np.zeros(n) for _ in range(5)); x, y, z = P.T; ay = np.abs(y); skin = k == S.SKIN; low = un > .5; name = p.name; t = None; miss = []
    if name == 'mq25_fuselage_body':
        t = p.bvh(); xr = L.X(0)-x; slope = np.sqrt(np.maximum(1-fn[:, 0]**2, .2)); 
        h = L.HOOK['bay']; hookbay = (ay < h['half_width']+.02) & (x < h['x0']+.02) & (x > h['x1']-.02)      # the bay's doors carry no frame line (R5: the panel that was drawn here is the doors)
        for f, half in FRAMES:
            d = (xr-f)/slope; on = (('u' in half) & ~low | ('l' in half) & low & ~hookbay); line = np.maximum(line, ink(d, LINE, px)*on)
            if f in (2.80, 9.55, 10.45): fast = np.maximum(fast, dots(np.where(np.abs(fn[:, 2]) > .6, y, z), d-.030, .080, .0045, px)*on)
        G = ctx['shape']; at = lambda k: np.interp(xr, G[:, 0], G[:, k]); a, b, g = COLLAR
        line = np.maximum(line, ink(ay-at(1), LINE, px)*(~low)*(xr > DECK_EDGE[0])*(xr < DECK_EDGE[1]))
        e = np.maximum(ay-(at(2)+g), np.maximum(a-xr, xr-b)); line = np.maximum(line, ink(e, LINE, px)*(~low)*(fn[:, 2] > .3))      # outline of the inlet collar
        ox, ol, ow = OVAL; e = np.hypot((x-ox)/ol, y/ow); rim = (e-1)*ol/np.maximum(np.hypot((x-ox)/ol, y/ow*ol/ow)/np.maximum(e, 1e-6), .4); top = (~low) & (fn[:, 2] > .5); u = np.clip(-rim/.07, 0, 1)
        line = np.maximum(line, ink(rim, LINE, px)*top); dent = u*u*(3-2*u)*top; shade = np.maximum(shade, dent*(.20+.25*np.clip((x-ox)/ol*.5+.5, 0, 1)))       # darker toward its deep front end
        for s in (1, -1):
            for X, zz, w, h, r, f in SIDE: panel(line, fast, Plane(p, 'side', X, zz, s, w, h, t), P, fn, px, w, h, r, f) or miss.append((X, zz))
        for X, yy, w, h, r, f in TOP: panel(line, fast, Plane(p, 'top', X, yy, 1, w, h, t), P, fn, px, w, h, r, f)
        for X, yy, w, h, r, f in BELLY:
            for yy in ((yy, -yy) if yy else (0,)): panel(line, fast, Plane(p, 'bottom', X, yy, 1, w, h, t), P, fn, px, w, h, r, f)
        bx, r0, r1 = BALL; e = np.hypot((x-bx)/slope, y); q = low & (e < .5); u = np.clip((r1-e)/(r1-r0), 0, 1); dent = np.maximum(dent, u*u*(3-2*u)*q)
        shade = np.maximum(shade, (.30*u+.42*np.clip((r0-e)/np.maximum(2*px, .008)+.5, 0, 1))*q); line = np.maximum(line, ink(e-r1, LINE, px)*q); fast = np.maximum(fast, dots(np.arctan2(y, x-bx)*(r1+.028), e-r1-.028, .055, .0045, px)*q)
        shade = np.maximum(shade, .10*np.clip((-7.25-x)/.5, 0, 1)**1.5)
    elif S.is_wing(name) or 'tail_fin' in name:
        w = S.is_wing(name); f, c = chordf('wing' if w else 'fin', x, ay); flat = np.abs(fn[:, 2]) > .5
        if w:
            on = flat & (ay > 2.75) & (ay < 11.15) & ((ay < FOLD_CLEAR[0]) | (ay > FOLD_CLEAR[1])); on0 = on
            for s in WING_SPARS: d = (f-s)*c; on = on0 & ~(MOVING & (s > .5) & (ay > SPOILER_Y[0]) & (ay < SPOILER_Y[1])); line = np.maximum(line, ink(d, LINE, px)*on); fast = np.maximum(fast, dots(ay, d-.028, .080, .0045, px)*on)
            for r in WING_RIBS: line = np.maximum(line, ink(ay-r, LINE, px)*flat*(f > .14)*((f < (.495 if MOVING else .60)) | (r > 11)))
            fast = np.maximum(fast, dots(ay, (f-RIVETS)*c, .080, .0045, px)*flat*(ay > 2.5)*(ay < 11.0)*((ay < FOLD_CLEAR[0]) | (ay > FOLD_CLEAR[1])))
            for o in WING_OVALS:
                e = np.hypot((ay-o)/.15, (f-.37)*c/.085); line = np.maximum(line, ink((e-1)*.10, LINE, px)*flat*low)
        else:
            if hasattr(PW, 'fin_pivots'):                      # R7: the cut of the moving fin
                import part_tail_cs as T; co, ax = T.axis(PW); d = np.abs((P*[1, -1, 1]*(y[0] < 0)+P*(y[0] >= 0)-np.array(co))@np.array(ax)); shade = np.maximum(shade, .55*np.clip((.0035-d)/np.maximum(px, .0015)+.5, 0, 1)*(np.abs(fn@(np.array(ax)*[1, -1 if y[0] < 0 else 1, 1])) < .9))
            on = flat & (ay > 2.45) & (ay < 4.60); d = (f-.20)*c; line = np.maximum(line, ink(d, LINE, px)*on); fast = np.maximum(fast, dots(ay, d-.028, .080, .0045, px)*on); line = np.maximum(line, ink(ay-4.60, LINE, px)*flat)
        out = ay > (2.6 if w else 1.9); wear = np.clip(1-f/.018, 0, 1)*out*(.35+.65*noise(P, (.05, .09, .05)))*.055
    elif name == 'mq25_fuselage_turret_collar': shade[:] = .72
    elif name == 'mq25_store_body':
        t = p.bvh(); A = L.STORE
        for s in (1, -1):
            for q, h, w, hh, r, f in STORE: panel(line, fast, Plane(p, 'side', A['nose_X']-q, A['z']+h, s, w, hh, t), P, fn, px, w, hh, r, f)
        line = np.maximum(line, ink(y-A['y'], LINE, px)*(fn[:, 2] < -.8)*(x < .9)*(x > -1.5)*.6)
    elif name == 'mq25_store_pylon':
        u = np.clip((z+.412)/.852, 0, 1); le, te = 1.87+(-.30-1.87)*u, -.88+(-1.375+.88)*u; side = np.abs(fn[:, 1]) > .8
        for d in ((x-(le-.20*(le-te)))*.40, (x-(te+.17*(le-te)))*.87): line = np.maximum(line, ink(d, LINE, px)*side*(z > -.40)*(z < .30))
        fast = np.maximum(fast, dots(x, z+.36, .080, .0045, px)*side)
    if miss and own: S.say('panels off the skin', miss)
    return line*skin, fast*skin, shade*skin, wear*skin, dent*skin


def bake_ao(parts, size, samples):
    """three images: [0] gear down, ALL doors open (hook bay too, hook down: closed it would bake black inside), wings spread; [1] body and doors with the doors CLOSED and the legs away, for every outside face of
    both; [2] wings FOLDED, for the surfaces of the open fold joint"""
    vis = [p.o for p in parts]; sc = bpy.context.scene; S.cycles_device(); sc.cycles.samples = samples; out = []
    w = bpy.data.worlds.new('_ao'); old = sc.world; sc.world = w; w.light_settings.distance = AO_REACH; nt = bpy.data.materials['Airframe'].node_tree
    # body and wings / fins flow into each other: they must not shade each other, or every root gets a ragged dark line
    body = [o for o in vis if o.name == 'mq25_fuselage_body']; wt = [o for o in vis if o.name.startswith('mq25_wing_tail')]; rest = [o for o in vis if o not in body+wt]
    gear = [o for o in rest if o.name.startswith(('mq25_gear', 'mq25_hook')) and o.name not in S.BAY_PARTS];      # legs, hook, doors, seals: they move away, no shadow of them on the belly or in the open bays
    doors = [o for o in gear if 'door' in o.name]; legs = [o for o in gear if o not in doors]
    wings = [o for o in wt if S.is_wing(o.name)]; twins = [o for o in rest if o.name in S.TWIN]; once = [o for o in rest if o not in twins]      # flight, cold and still blades: each baked without the others
    fins, roots = ([o for o in wt if n in o.name] for n in ('_tail_fin', '_tail_finroot')); fins = [o for o in fins if o not in roots]; surf = [o for o in wt if S.is_surface(o.name)]; flaps, spoil = ([o for o in surf if n in o.name] for n in ('flaperon', 'spoiler')); wt0 = [o for o in wt if o not in fins+surf]      # R6: their root ribs almost touch
    alien = [o for o in bpy.data.objects if o.type == 'MESH' and o not in vis and not o.hide_render]
    for o in alien: o.hide_render = True                                             # nothing but painted parts may shade the bake
    S.say('not baked, not shading:', sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and o not in vis))
    for frame, folded, passes in ((200, 0, ((once, twins), *(([t], [o for o in rest if S.twins(t.name, o.name)]) for t in twins), (body, wt+gear), (wt0, body+gear+fins+surf), (fins, body+gear+roots), *((q, body+gear+[o for o in wt if o not in q]) for q in (flaps, spoil) if q))) , (100, 0, ((body+doors, wt+legs),)), (100, 1, ((wings, body+gear),))):
        S.fold(folded); sc.frame_set(frame); S.hook_open(frame == 200); bpy.context.view_layer.update(); im = bpy.data.images.new('_ao', size, size, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; n = nt.nodes.new('ShaderNodeTexImage'); n.image = im
        for q in nt.nodes: q.select = False
        n.select = True; nt.nodes.active = n
        for k, (now, off) in enumerate(passes):
            for o in bpy.data.objects: o.select_set(False)
            for o in off: o.hide_render = True
            for o in now: o.select_set(True)
            bpy.context.view_layer.objects.active = now[0]; bpy.ops.object.bake(type='AO', use_clear=k == 0, margin=2)
            for o in off: o.hide_render = False
        a = np.empty(size*size*4, np.float32); im.pixels.foreach_get(a); nt.nodes.remove(n); bpy.data.images.remove(im); out.append(a.reshape(size, size, 4)[..., 0])
    for o in alien: o.hide_render = False
    S.fold(0); S.hook_open(0); sc.frame_set(200); bpy.context.view_layer.update(); sc.world = old; bpy.data.worlds.remove(w); return out


def nodes(nm, rm):
    """NM and ROUGHMET image nodes (after the base color node), linked for renders; finish_r.py reads the node names"""
    nt = bpy.data.materials['Airframe'].node_tree; N, K = nt.nodes, nt.links; pb = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    for n in [n for n in N if n.name in ('NM', 'ROUGHMET') or n.name.startswith('R_')]: N.remove(n)
    uv = next((n for n in N if n.type == 'UVMAP'), None) or N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def new(kind, name, x, y): n = N.new(kind); n.name = n.label = name; n.location = (x, y); return n
    a, b = new('ShaderNodeTexImage', 'NM', -900, -350), new('ShaderNodeTexImage', 'ROUGHMET', -900, -50); a.image, b.image = nm, rm
    for n in (a, b): K.new(uv.outputs['UV'], n.inputs['Vector'])
    s = new('ShaderNodeSeparateColor', 'R_split_rm', -600, -50); K.new(b.outputs['Color'], s.inputs[0]); K.new(s.outputs[1], pb.inputs['Roughness']); K.new(s.outputs[2], pb.inputs['Metallic'])
    s = new('ShaderNodeSeparateColor', 'R_split_nm', -600, -350); i = new('ShaderNodeMath', 'R_green_up', -430, -350); i.operation = 'SUBTRACT'; i.inputs[0].default_value = 1; c = new('ShaderNodeCombineColor', 'R_join_nm', -260, -350); m = new('ShaderNodeNormalMap', 'R_normal', -90, -350); m.uv_map = 'UVMap'
    K.new(a.outputs['Color'], s.inputs[0]); K.new(s.outputs[1], i.inputs[1]); K.new(s.outputs[0], c.inputs[0]); K.new(i.outputs[0], c.inputs[1]); K.new(s.outputs[2], c.inputs[2]); K.new(c.outputs[0], m.inputs['Color']); K.new(m.outputs[0], pb.inputs['Normal'])


def main():
    out = S.opt('--out'); size = int(S.opt('--size', 4096)); livs = S.opt('--liveries', ','.join(S.LIVERIES)).split(','); base = {l: os.path.join(out, 'base', f'mq25_{l}.png') for l in livs}
    for b in base.values():
        if not os.path.exists(b): S.die('missing '+b+': run livery_r.py first')
    parts = [S.Part(o) for o in S.visual()]; cls = S.classify(parts); by = {p.name: p for p in parts}; body = by['mq25_fuselage_body']; 
    import part_fuselage as F; ctx = dict(shape=np.array([(v, F.Sec(v).sh.c[0], F.MOUTH_(v)+F.ROLL(v)) for v in np.linspace(0, 15.5, 156)]))
    half = size//2; ao = bake_ao(parts, half, int(S.opt('--ao-samples', 96))); S.say('AO baked', half)
    R = S.Raster(parts, size); S.say('raster'); src = S.grow(R.own, size, 16); have = src >= 0; n = len(R.pix); mult, add, H, rough, metal = np.ones(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32), np.full(n, .55, np.float32), np.zeros(n, np.float32); dens = np.ones(n, np.float32)
    row, colm = np.divmod(R.pix, size); fy, fx = (row+.5)/2-.5, (colm+.5)/2-.5; j, i = np.clip(np.floor(fy).astype(int), 0, half-2), np.clip(np.floor(fx).astype(int), 0, half-2); u, v = np.clip(fx-i, 0, 1), np.clip(fy-j, 0, 1)
    A, Ac, Af = (np.clip((a[j, i]*(1-u)+a[j, i+1]*u)*(1-v)+(a[j+1, i]*(1-u)+a[j+1, i+1]*u)*v, 0, 1).astype(np.float32) for a in ao); inks = np.ones(n, np.float32); marks = {}
    for l in livs:
        marks[l] = np.load(os.path.join(out, 'base', f'mark_{l}.npy'))
        if len(marks[l]) != n: S.die(f'mark_{l}.npy does not fit this atlas: run livery_r.py again at --size {size}')
    covered = np.any(list(marks.values()), 0)
    for p, m, t, w in R.slices():
        P = R.pos(by[S.TWIN.get(p.name, p.name)], t, w); f = p.tf[t]; fn = p.tn[t]; k, un = cls[p.name]['kind'][f], cls[p.name]['under'][f]; a, b, *_ = p.singular(p.uv()); px = 1/(np.sqrt(a*b)*size)[t]; shut = cls[p.name]['closed']; skin = (k == S.SKIN) | (k == S.LIP) if shut is None else cls[p.name]['outer'][f]; who = p
        if shut is not None: P = np.where(skin[:, None], R.pos(shut, t, w), P); fn = np.where(skin[:, None], shut.tn[t], fn); who = body     # a door's outside is painted as the piece of belly it is when closed
        if shut is not None or p is body: A[m] = np.where(skin, Ac[m], A[m])
        joint = np.zeros(len(P), int) if cls[p.name]['joint'] is None else cls[p.name]['joint'][f]; A[m] = np.where(joint == 2, Af[m], A[m])      # the open joint is seen folded
        line, fast, shade, wear, dent = detail(who, P, fn, un, k, px, ctx, who is p)
        if 'wing_tail' in p.name: r0 = 2.2 if S.is_wing(p.name) else 1.5; A[m] = 1-(1-A[m])*np.clip((np.abs(P[:, 1])-r0)/.3, 0, 1)   # roots run into the body without a tint step
        tone = 1+.022*(noise(P, (1.6, .45, .45))-.5)+.010*(noise(P, (.5, .10, .10), 1)-.5)                                    # hardly visible unevenness, drawn out along the airflow
        shade = np.where(joint == 1, FOLD_LINE, np.where(joint == 2, FOLD_DEEP*(1-A[m]), shade))
        inks[m] = (1-INK*line)*(1-INK_FAST*fast); mult[m] = (1-shade)*np.where(k == S.DARK, 1, tone); add[m] = wear; H[m] = (-.0012*line-.0005*fast)*~covered[m]-.014*dent; dens[m] = px
        r = .55+.05*(noise(P, (.9, .3, .3), 2)-.5)+.06*line+.10*shade-.8*wear; mt = np.zeros(len(P)); r = np.where(k == S.WHITE, .50, r); r = np.where(k == S.METAL, .22, r); mt[k == S.METAL] = 1; q = k == S.STEEL; r = np.where(q, .42+.10*noise(P, (.03, .03, .03), 3), r); mt[q] = .75; q = k == S.DARK; r = np.where(q, .75, r)
        if 'tire' in p.name: r[q] = .90
        if 'turret_dark' in p.name: r[q] = .12
        if 'nozzle_dark' in p.name:                                                                                          # soot: from dark metal at the lip to matt black at the back wall
            t0 = np.clip((P[:, 0]-L.TAIL_X-.02)/.95, 0, 1); s0 = (1-t0)**1.6; r = .55+.40*np.sqrt(t0); mt = .6*(1-t0)**3; mult[m] = .10+.80*s0; A[m] = np.minimum(A[m], .08+.92*s0)
        if p.name == 'mq25_fuselage_probes': r[:] = .35
        q = S.in_gap(cls[p.name], t, w, px); r = r*(1-q)+.80*q; A[m] = A[m]*(1-.25*q)                                      # closed door gaps: matt, dark
        rough[m], metal[m] = r, mt
    S.say('detail'); inv = np.full(size*size, -1, np.int32); inv[R.pix] = np.arange(n); full = np.where(have, inv[src], 0)
    print('DETAIL stats: mean AO %.3f, base color multiplier mean %.3f min %.3f' % (A.mean(), (mult*inks).mean(), (mult*inks).min()))
    mult *= 1-AO_INK*(1-A)**1.2
    for l in livs:
        a = S.load_png(base[l]); a = a.reshape(-1, 4)[:, :3]
        if len(a) != size*size: S.die(f'{base[l]} is not {size} x {size}')
        S.save_png(os.path.join(out, f'mq25_{l}.png'), f'mq25_{l}', np.where(have[:, None], a*(mult*np.where(marks[l], 1, inks))[full][:, None]+add[full][:, None], a), size); S.say('livery', l)
    I = np.where(have, H[full], 0).reshape(size, size); own = (R.own >= 0).reshape(size, size); gx, gy = np.zeros_like(I), np.zeros_like(I); gx[:, 1:-1] = (I[:, 2:]-I[:, :-2])/2; gy[1:-1] = (I[2:]-I[:-2])/2
    d = np.where(have, dens[full], 1).reshape(size, size); N = np.stack([-gx/d, gy/d, np.ones_like(I)], -1); N[~own] = (0, 0, 1); N /= np.linalg.norm(N, axis=-1, keepdims=True)     # image rows run up (+V): DirectX green = -(-dH/dV)
    nm = S.save_png(os.path.join(out, 'mq25_nm.png'), 'mq25_nm', N.reshape(-1, 3)*.5+.5, size, True); S.say('normal map')
    rm = np.where(have[:, None], np.column_stack((A, rough, metal))[full], np.array([1, .55, 0], np.float32)); rm = S.save_png(os.path.join(out, 'mq25_roughmet.png'), 'mq25_roughmet', rm, size, True); S.say('RoughMet')
    nodes(nm, rm); S.save_blend(out); S.say('DETAIL done')


if __name__ == '__main__':
    try: main()
    except Exception: import traceback; traceback.print_exc(); S.die('detail_r failed')
