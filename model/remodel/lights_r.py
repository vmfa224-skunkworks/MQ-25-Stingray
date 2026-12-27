# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel: lens and formation-strip geometry on the new skin (replaces ../add_lights.py, same place in the chain: after
add_drogue.py, whose material `Drogue` it copies to `DrogueGlow`; before add_fake_lights.py).
blender -b DIR/mq25.blend -P lights_r.py -- --out DIR
Everything is always on, as in 0.37 (no argument). Lens colors and swatches as add_lights.py, places from lightpos_r.py, sizes in LENS.
Formation strips: Hornet-style cells with a dark line around each (NOTES-slimes.md). Their picture is painted here into a part of
mq25_drogue.png that nothing else uses, and DIR/mq25_drogue.png is written again: make the DDS from THAT file, after this stage."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
import rlib as R, layout as L, lightpos_r as LP, part_wing_tail as PW

V = dict(red=.475, white=.615, green=.895, rim=.02)                           # swatch rows of mq25_drogue at u 0.76
# strip cells in mq25_drogue: (u0, v0, u1, v1), v up = along the strip. u .64 .. .76 has been unused since 0.35
U0, U1 = .665, .7236
CELL = dict(root=(U0, .500, U1, .827), fin=(U0, .500, U1, .827), tip=(U0, .200, U1, .394))
PANEL, FRAME = (108, 162, 80), (26, 29, 27)                         # one color must serve as day panel AND as glow: base and emissive share the map
LINE, WIDTH, PAD = .004, .050, 36                                    # dark line at each cell edge, m (two meet = 8 mm); reference width; px of padding
LIP = .0015                                                          # glass edge = top of the bezel, over the skin
# half length, half width, height of the glass; bezel (width, depth): on a flat skin the visible part is width x LIP / (LIP + depth); sides; glass rings.
# Sizes = R1's, do not shrink: the owner 2026-12-23, "What I meant was [looks] like r1 not copied", "We should be improving" (NOTES-slimes.md 7)
_n = ((.056, .024, .032), (-.0005, .006), 22, (32, 62)); _w = _b = (.0110, .004)
LENS = dict(nav_red=(*_n, 'red'), nav_green=(*_n, 'green'), nav_white=((.042, .035, .0245), _w, 16, (32, 62), 'white'), strobe_tail=((.036, .030, .018), _w, 16, (32, 62), 'white'),
            strobe_belly=((.065, .065, .020), _b, 20, (32, 62), 'white'), beacon_top=((.060, .060, .0225), _b, 20, (24, 47, 69), 'red'))


def paint(im, path):
    """the two cell pictures, in place; every other pixel keeps its value"""
    S = im.size[0]; a = np.empty(S*S*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(S, S, 4); rng = np.random.default_rng(25)
    for u0, v0, u1, v1 in sorted(set(CELL.values())):
        x0, x1, y0, y1 = (int(round(q*S)) for q in (u0, u1, v0, v1)); w, h = x1-x0, y1-y0; e = LINE/WIDTH*w
        x, y = np.meshgrid(np.arange(w)+.5, np.arange(h)+.5); d = np.minimum(np.minimum(x, w-x), np.minimum(y, h-y)); t = np.clip(d-e+.5, 0, 1)[..., None]
        n = rng.normal(0, 1, (h//24+2, w//24+2)); n = n[np.minimum((y/24).astype(int), n.shape[0]-1), np.minimum((x/24).astype(int), n.shape[1]-1)]
        for _ in range(3): n = (n+np.roll(n, 8, 0)+np.roll(n, -8, 0)+np.roll(n, 8, 1)+np.roll(n, -8, 1))/5                   # faint uneven aging
        col = np.array(FRAME)*(1-t)+np.array(PANEL)*(1-.05*np.clip(np.abs(n), 0, 1)[..., None])*t
        a[y0-PAD:y1+PAD, x0-PAD:x1+PAD, :3] = (col.reshape(-1, 3).mean(0)/255).astype(np.float32); a[y0:y1, x0:x1, :3] = np.round(col)/255
    im.pixels.foreach_set(a.ravel()); im.update(); im.filepath_raw = path; im.file_format = 'PNG'; im.save()


def lens(name, p, n, along, size, rim, seg, arcs, key, mat):
    """dome in a thin fitting: size = (half length, half width, height over the skin) of the glass, m; rim = (width, depth) of the sloping
    bezel from the glass edge down into the skin; arcs = angles (deg) of the glass rings between edge and top"""
    b = R.new(); n = n.normalized(); u = (along-n*along.dot(n)).normalized(); v = n.cross(u); a, c, h = size; rings = []; e, d = rim
    for g, w, z in ((e, 1, -d), (0, 1, LIP), *((0, math.cos(math.radians(t)), LIP+(h-LIP)*math.sin(math.radians(t))) for t in arcs)):
        rings.append([b.verts.new(p+n*z+u*((a+g)*w*math.cos(math.tau*i/seg))+v*((c+g)*w*math.sin(math.tau*i/seg))) for i in range(seg)])
    top, foot, dark = b.verts.new(p+n*h), b.verts.new(p-n*d), set()              # foot = fan: rlib.check_object misjudges one big polygon here
    for i in range(seg):
        j = (i+1) % seg; q = [b.faces.new((x[i], x[j], y[j], y[i])) for x, y in zip(rings, rings[1:])]; dark.update((q[0], b.faces.new((rings[0][j], rings[0][i], foot)))); b.faces.new((rings[-1][i], rings[-1][j], top))
        for r in rings[:2]: b.edges.get((r[i], r[j])).smooth = False                                     # glass smooth to the top, its edge crisp
    R.fix_outward(b); uv = b.loops.layers.uv.new('UVMap')
    for f in b.faces:
        for l in f.loops: l[uv].uv = (.76, V['rim' if f in dark else key])
    return R.make_object(name, b, mat)


def strip(name, rows, mat, k, up=.004, down=.008):
    """ribbon 4 mm proud of the skin, closed underneath, two rows of faces per cell; each cell shows the whole cell picture, the edges its dark line"""
    b = R.new(); T = [[b.verts.new(p+n*up) for p, n in r] for r in rows]; B = [[b.verts.new(p-n*down) for p, n in r] for r in rows]; m = len(rows[0]); at = {}
    for i, r in enumerate(T):
        for j, v in enumerate(r): at[v] = (i, j/(m-1))
    top = {}
    for i in range(len(rows)-1):
        for j in range(m-1): top[b.faces.new((T[i][j], T[i][j+1], T[i+1][j+1], T[i+1][j]))] = i; b.faces.new((B[i][j], B[i+1][j], B[i+1][j+1], B[i][j+1]))
        for j in (0, m-1): b.faces.new((T[i][j], T[i+1][j], B[i+1][j], B[i][j]))
    for i in (0, len(rows)-1):
        for j in range(m-1): b.faces.new((T[i][j], T[i][j+1], B[i][j+1], B[i][j]))
    R.fix_outward(b); uv = b.loops.layers.uv.new('UVMap'); u0, v0, u1, v1 = CELL[k]
    for f in b.faces:
        for l in f.loops:
            if f in top: i, s = at[l.vert]; l[uv].uv = (u0+(u1-u0)*s, v0+(v1-v0)*(i-top[f]//2*2)/2)
            else: l[uv].uv = (u0+.0015, (v0+v1)/2)
    return R.make_object(name, b, mat, sharp_deg=50)


def main():
    A = sys.argv[sys.argv.index('--')+1:]; out = os.path.abspath(A[A.index('--out')+1]); src = bpy.data.materials.get('Drogue')
    if not src: print('LIGHTS ERROR no material Drogue: run add_drogue.py first'); sys.stdout.flush(); os._exit(3)
    im = next(n.image for n in src.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image); paint(im, os.path.join(out, 'mq25_drogue.png'))
    PW.fold_actions(False)                                                   # fins neutral, wings spread: places are measured
    glow = src.copy(); glow.name = 'DrogueGlow'; P = LP.points(); fwd, made = Vector((1, 0, 0)), []
    for name, (size, rim, seg, arcs, c) in LENS.items(): made.append(lens(f'mq25_lights_{name}_on', P[name][0], P[name][1], fwd, size, rim, seg, arcs, c, glow))
    for k, rows in LP.strips().items():
        for s, side in ((1, 'L'), (-1, 'R')):
            q = rows if s > 0 else [[(LP.mir(p), LP.mir(n)) for p, n in r] for r in rows]; made.append(strip(f'mq25_lights_slime_{k}{side}_on', q, glow, k))
            m = len(q)//2; c, n = q[m][1]; d = (q[-1][1][0]-q[0][1][0]).normalized(); f3 = lambda v: '('+', '.join(f'{t:.3f}' for t in v)+')'
            size = sum((q[i+1][1][0]-q[i][1][0]).length for i in range(len(q)-1)), (q[m][2][0]-q[m][0][0]).length
            bow = max(abs((p-c).dot(n)-(p-c).dot(d)*d.dot(n)) for r in q for p, _ in r)
            print(f'STRIP {k+side:6} center {f3(c)} direction {f3(d)} normal {f3(n)} length {size[0]:.3f} width {size[1]:.4f} cells {LP.SLIME[k]["cells"]} out of flat {bow*1000:.1f} mm')
    rows = [R.check_object(o) for o in made]; t = sum(r['tris'] for r in rows)
    for o, r in zip(made, rows):
        c = sum((v.co for v in o.data.vertices), Vector())/len(o.data.vertices); side = LP.RIDERS.get(o.name[12:-3])
        if o.name[12:-3] in ('slime_finL', 'slime_finR') and hasattr(PW, 'ride_fin'): PW.ride_fin(o, o.name[-4])      # R7: the fin strips turn with the fins
        if side: LP.ride(o, side)                                                         # tip lens and tip strip go up with the folding wing
        print(f'LIGHT {o.name:32} {r["tris"]:4} tris  at ({c.x:.3f}, {c.y:.3f}, {c.z:.3f})' + (f'  on the folding panel {side}' if side else ''))
    if t > L.BUDGET['lights']: print(f'LIGHTS WARNING {t} triangles > budget {L.BUDGET["lights"]}')
    print('LIGHTS', len(made), 'objects,', t, 'triangles, all steady, material DrogueGlow'); bpy.context.scene.frame_set(200)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'mq25.blend'), relative_remap=True)


if __name__ == '__main__':
    try: main()
    except Exception as e:
        import traceback; traceback.print_exc(); print('LIGHTS ERROR', e); sys.stdout.flush(); os._exit(3)
