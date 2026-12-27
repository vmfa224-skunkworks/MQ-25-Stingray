# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, surface stage 2: base color of the three liveries on the atlas of uv_r.py.
blender -b DIR/mq25.blend -P livery_r.py -- --out DIR [--decals decals_mq25_r.json] [--art ../decals] [--size 4096] [--liveries a,b,c] [--gpu]
Writes DIR/base/mq25_<livery>.png (clean, input of detail_r.py) and DIR/mq25_<livery>.png (same, detail_r.py overwrites it), saves the blend with
mq25_navy_tps on the material. No bake: colors are computed per texel, --gpu is accepted and changes nothing.
Placement file: list of {livery, img (relative to --art), on (object name), proj side|top|bottom, side +1 left / -1 right, x, z | y, h, w}.
A decal is a flat stencil: its plane is laid on the mean skin normal under the art, so it is neither foreshortened nor stretched."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
import layout as L, surf_r as S

RECIPES = {'navy_tps': dict(base=(88, 97, 107), under=(171, 175, 176)), 'navy_gray': dict(base=(155, 162, 168), under=(185, 190, 194)),
           'navy_test_orange': dict(base=(155, 162, 168), under=(185, 190, 194), orange=(224, 92, 28))}      # gray and orange as ../livery_bake.py; navy_tps spread wider in pass 2 (owner 10)
COL_DARK, COL_WHITE, COL_METAL, COL_LIP = (34, 35, 37), (214, 216, 213), (188, 190, 192), (186, 186, 180); COL_STEEL = (92, 93, 95); COL_EDGE = (156, 159, 160); COL_GAP = (104, 107, 109); COL_SEAL = (62, 64, 66)      # door edges; first 30 mm of well wall; seal strips behind the door gaps
NOSE_CAP_X = L.X(1.10); WING_TOP_Y = 7.0; WING_LOW_TE_Y = 5.3; FIN_TE_SPAN = .25      # orange patches, read off owner 06, 07, 08


class Plane:
    """stencil plane on the skin: uv(P) -> meters right / up as the reader sees them, and a facing gate"""
    def __init__(s, part, proj, x, yz, side=1, w=.3, h=.3, tree=None):
        t = tree or part.bvh()
        if proj == 'side': o, d = (lambda a, b: Vector((x+a, 9*side, yz+b))), Vector((0, -side, 0))
        else: q = 1 if proj == 'top' else -1; o, d = (lambda a, b: Vector((x+b, yz+a, 9*q))), Vector((0, 0, -q))
        c, _, _, _ = t.ray_cast(o(0, 0), d)
        if c is None: raise ValueError(f'nothing under ({proj}, {x}, {yz})')
        N = Vector()
        for a in (-.4, -.2, 0, .2, .4):
            for b in (-.3, 0, .3):
                p, n, _, _ = t.ray_cast(o(a*w, b*h), d)
                if p is not None: N += n if n.dot(d) < 0 else -n
        n = N.normalized(); r = Vector((-side, 0, 0)) if proj == 'side' else Vector((0, -1 if proj == 'top' else 1, 0)); r = (r-n*r.dot(n)).normalized(); u = n.cross(r)
        s.c, s.n, s.r, s.u = (np.array(v) for v in (c, n, r, u))

    def uv(s, P): q = P-s.c; return q@s.r, q@s.u
    def ok(s, P, fn, depth=.6, lim=.3): return (np.abs((P-s.c)@s.n) < depth) & (fn@s.n > lim)


def art(path, tpm, w, cache={}):
    """premultiplied image, box-filtered to about the texel density of the skin"""
    if path not in cache: cache[path] = S.load_png(path)
    a = cache[path]; k = max(1, int(a.shape[1]/w/tpm/1.15)); a = a.copy(); a[..., :3] *= a[..., 3:]; H, W = a.shape[0]//k*k, a.shape[1]//k*k
    return a[:H, :W].reshape(H//k, k, W//k, k, 4).mean((1, 3))


def sample(a, u, v):
    """bilinear, transparent outside; u, v 0..1 from the lower left"""
    H, W = a.shape[:2]; a = np.pad(a, ((1, 1), (1, 1), (0, 0))); x, y = np.clip(u*W+.5, 0, W+.999), np.clip(v*H+.5, 0, H+.999); i, j = x.astype(int), y.astype(int); fx, fy = (x-i)[:, None], (y-j)[:, None]
    return (a[j, i]*(1-fx)+a[j, i+1]*fx)*(1-fy)+(a[j+1, i]*(1-fx)+a[j+1, i+1]*fx)*fy


def footprint(a):
    """premultiplied art -> same size, 1 inside the marking's outline (holes and open inside filled row- and column-wise)"""
    m = a[..., 3] > .3; f = lambda x, ax: np.maximum.accumulate(x, ax) & np.flip(np.maximum.accumulate(np.flip(x, ax), ax), ax); return np.repeat((f(m, 0) & f(m, 1)).astype(float)[..., None], 4, 2)


def orange(p, P, under, px):
    """0..1 mask of the test aircraft's orange"""
    x, y = P[:, 0], np.abs(P[:, 1]); soft = lambda d: np.clip(d/px+.5, 0, 1)
    if p.name.startswith('mq25_fuselage') and '_dark' not in p.name: return soft(x-NOSE_CAP_X)
    if S.is_wing(p.name) or S.is_surface(p.name):
        t = (y-L.WING_ROOT['y'])/(L.WING_TIP['y']-L.WING_ROOT['y']); f = (L.WING_ROOT['le_X']+(L.WING_TIP['le_X']-L.WING_ROOT['le_X'])*t-x)/(L.WING_ROOT['chord']+(L.WING_TIP['chord']-L.WING_ROOT['chord'])*t)
        low = soft(y-(L.HALF_SPAN-(L.HALF_SPAN-WING_LOW_TE_Y)*np.clip(f, 0, 1.05))); return np.where(under > .5, low, soft(y-WING_TOP_Y))
    if 'tail_fin' in p.name:
        (x0, y0, _), (x1, y1, _), (a0, b0, _), (a1, b1, _) = L.FIN_ROOT_LE, L.FIN_TIP_LE, L.FIN_ROOT_TE, L.FIN_TIP_TE
        le = x0+(x1-x0)*(y-y0)/(y1-y0); te = a0+(a1-a0)*(y-b0)/(b1-b0); f = np.clip((le-x)/(le-te), 0, 1); yb = y0+(y1-y0)*FIN_TE_SPAN; return soft(y-(y1-(y1-yb)*f))
    return np.zeros(len(P))


def main():
    here = os.path.dirname(os.path.abspath(__file__)); out = S.opt('--out'); size = int(S.opt('--size', 4096)); A = S.opt('--art', os.path.join(here, '..', 'decals'))
    dec = json.load(open(S.opt('--decals', os.path.join(here, 'decals_mq25_r.json')))); livs = S.opt('--liveries', ','.join(S.LIVERIES)).split(','); os.makedirs(os.path.join(out, 'base'), exist_ok=True)
    if '--gpu' in S.args(): S.say('--gpu: this stage does not bake, nothing to speed up')
    for d in dec:
        if not os.path.exists(os.path.join(A, d['img'])) and os.path.exists(os.path.join(here, d['img'])): d['img'] = os.path.join(here, d['img'])      # art of the remodel lies beside the scripts
        if not os.path.exists(os.path.join(A, d['img'])): S.die('no art file '+os.path.join(A, d['img']))
    parts = [S.Part(o) for o in S.visual()]; cls = S.classify(parts); R = S.Raster(parts, size); S.say('raster', len(R.pix)); src = S.grow(R.own, size, 16); have = src >= 0; S.say('margins')
    col = {l: np.zeros((len(R.pix), 3), np.float32) for l in livs}; mark = {l: np.zeros(len(R.pix), bool) for l in livs}; trees = {}
    for p, m, t, w in R.slices():
        P = R.pos(p, t, w); f = p.tf[t]; k, un = cls[p.name]['kind'][f], cls[p.name]['under'][f]; a, b, *_ = p.singular(p.uv()); g = np.sqrt(a*b)*size; px = 1/g[t]
        for l in livs:
            r = RECIPES[l]; c = np.where(un[:, None] > .5, np.array(r['under'], float), np.array(r['base'], float)); c = np.where((k == S.WHITE)[:, None], COL_WHITE, c); c = np.where((k == S.DARK)[:, None], COL_DARK, c); c = np.where((k == S.METAL)[:, None], COL_METAL, c); c = np.where((k == S.STEEL)[:, None], COL_STEEL, c); c = np.where((k == S.LIP)[:, None], COL_LIP, c)/255
            if 'orange' in r: o = (orange(p, P, un, px)*(k == S.SKIN))[:, None]; c = c*(1-o)+np.array(r['orange'])/255*o
            c = np.where((k == S.BAY)[:, None], c*.62, c); q = S.in_gap(cls[p.name], t, w, px)[:, None]; c = c*(1-q)+np.array(COL_EDGE if 'door' in p.name else np.array(r['base'])*.6 if 'spoiler' in p.name else COL_GAP)/255*q
            if 'seal' in p.name: c[:] = np.array(COL_SEAL)/255
            for d in dec:
                if d['livery'] != l or d['on'] != p.name: continue
                on = d.get('plane', p.name)                                              # a marking over two parts: its plane is laid on the first
                if on not in trees: trees[on] = next(o for o in parts if o.name == on).bvh()
                q = Plane(p, d.get('proj', 'side'), d['x'], d['z'] if d.get('proj', 'side') == 'side' else d['y'], d.get('side', 1), d['w'], d['h'], trees[on])
                near = (np.abs(P-q.c).max(1) < max(d['w'], d['h'])); i = np.nonzero(near & (k == S.SKIN))[0]; i = i[q.ok(P[i], p.tn[t[i]])]; u, v = q.uv(P[i]); s = (np.abs(u) < d['w']/2) & (np.abs(v) < d['h']/2); i, u, v = i[s], u[s], v[s]
                if not len(i): S.say('DECAL MISSES', d); continue
                s = sample(art(os.path.join(A, d['img']), np.median(g[t[i]]), d['w']), u/d['w']+.5, v/d['h']+.5); al = d.get('opacity', 1); c[i] = c[i]*(1-s[:, 3:]*al)+s[:, :3]*al
                mark[l][m[i]] |= sample(footprint(art(os.path.join(A, d['img']), np.median(g[t[i]]), d['w'])), u/d['w']+.5, v/d['h']+.5)[:, 0] > .5
                if p.name == 'mq25_fuselage_body' and d['z'] > .4: lo, hi = S.facet(P[i, 0]); q0 = s[:, 3] > .5; bad = q0 & ((P[i, 2] < lo-.005) | (P[i, 2] > hi+.005)); S.say('FACET %s side %+d x %.2f: %.1f %% of the art off the flat facet, margin %.3f m' % (os.path.basename(d['img']), d['side'], d['x'], 100*bad.sum()/max(q0.sum(), 1), np.minimum(P[i, 2]-lo, hi-P[i, 2])[q0].min()))
                S.say('decal', l, os.path.basename(d['img']), p.name, 'center', q.c.round(3), 'normal', q.n.round(2), 'covers %.0f %% of its plane' % (100*(1/g[t[i]]**2*(p.tn[t[i]]@q.n)).sum()/(d['w']*d['h'])))
            col[l][m] = c
    inv = np.full(size*size, -1, np.int32); inv[R.pix] = np.arange(len(R.pix)); full = inv[src]; bg = np.array([.45, .47, .48], np.float32)
    for l in livs:
        np.save(os.path.join(out, 'base', f'mark_{l}.npy'), mark[l])                    # where markings are: detail_r.py draws no panel line under them
        a = np.where(have[:, None], col[l][full], bg); im = S.save_png(os.path.join(out, 'base', f'mq25_{l}.png'), f'mq25_{l}', a, size); im.filepath_raw = os.path.join(out, f'mq25_{l}.png'); im.save(); S.say('livery', l)
        if l == livs[0]:
            nt = bpy.data.materials['Airframe'].node_tree; pb = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); lk = [x for x in pb.inputs['Base Color'].links]
            n = lk[0].from_node if lk and lk[0].from_node.type == 'TEX_IMAGE' else next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.name not in ('NM', 'ROUGHMET')); n.image = im
    S.save_blend(out); S.say('LIVERY done')


if __name__ == '__main__':
    try: main()
    except Exception: import traceback; traceback.print_exc(); S.die('livery_r failed')
