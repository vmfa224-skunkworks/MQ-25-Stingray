# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 0.26 livery detail pass (owner 2026-12-16: "c'mon we can do better than that" / "find the real navy roudel thing
and all that"). Runs AFTER livery_bake.py (UVs fixed), BEFORE add_drogue/add_gear/finish:
  blender -b DIR/mq25.blend -P detail_bake.py -- --out DIR --name mq25 --liveries a,b,c [--size 4096]
1. Bakes, once, on the shared UV atlas: world position, world normal, part id (EMIT bakes, float) and ambient occlusion.
2. Computes in numpy per texel: panel lines + fastener rows + access panels (fuselage), spar/rib/hinge lines (wing,
   V-tail), store frames; grime streaks running aft, exhaust soot, leading-edge wear.
3. Multiplies it (and the AO) into every <name>_<livery>.png in place. Other drones never run this script.
Blender axes: +X forward, +Y left, +Z up (same as build_mq25.py)."""
import sys, math, bpy
import numpy as np
args = sys.argv[sys.argv.index('--') + 1:]
out = args[args.index('--out') + 1].rstrip('/\\'); name = args[args.index('--name') + 1]
LIVS = args[args.index('--liveries') + 1].split(',')
S = int(args[args.index('--size') + 1]) if '--size' in args else 4096
AO_S = S // 2
PARTS = {'body': 1, 'wing': 2, 'tail': 3, 'pod': 4}
vis = [o for o in bpy.data.objects if o.type == 'MESH' and any(s.material and s.material.name == 'Airframe' for s in o.material_slots)
       and not o.name.endswith('_collision') and o.data.uv_layers
       and o.name not in {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R'} and not o.hide_render]   # = livery_bake's set
for o in vis:
    o['liv_part'] = float(next((v for k, v in PARTS.items() if o.name == f'{name}_{k}'), 5 if 'gear' in o.name else (6 if '_dark' in o.name else 0)))
print('DETAIL objects', [(o.name, o['liv_part']) for o in vis])
mat = bpy.data.materials['Airframe']; nt = mat.node_tree; N, L = nt.nodes, nt.links
outn = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); shader_link = list(outn.inputs['Surface'].links)
prev_from = shader_link[0].from_socket if shader_link else None
geo = N.new('ShaderNodeNewGeometry'); attr = N.new('ShaderNodeAttribute'); attr.attribute_type = 'OBJECT'; attr.attribute_name = 'liv_part'
emi = N.new('ShaderNodeEmission'); tgt = N.new('ShaderNodeTexImage')
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.render.bake.margin = 6
def select_all():
    for o in bpy.data.objects: o.select_set(False)
    for o in vis: o.select_set(True)
    bpy.context.view_layer.objects.active = vis[0]
    for n in N: n.select = False
    tgt.select = True; N.active = tgt
def bake_emit(socket, label):
    img = bpy.data.images.new(f'_{label}', S, S, alpha=True, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
    tgt.image = img; L.new(socket, emi.inputs['Color']); L.new(emi.outputs[0], outn.inputs['Surface'])
    sc.cycles.samples = 1; select_all(); bpy.ops.object.bake(type='EMIT', use_clear=True, margin=6)
    a = np.empty(S * S * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(S, S, 4)
    print('DETAIL baked', label); return a
P = bake_emit(geo.outputs['Position'], 'pos'); Nn = bake_emit(geo.outputs['Normal'], 'nrm')
part = np.rint(bake_emit(attr.outputs['Fac'], 'part')[..., 0]).astype(np.int8)
covered = P[..., 3] > 0.5
# ambient occlusion at half size, upsampled
ao_img = bpy.data.images.new('_ao', AO_S, AO_S, alpha=False, float_buffer=True); ao_img.colorspace_settings.name = 'Non-Color'
tgt.image = ao_img; sc.cycles.samples = 48
if sc.world: sc.world.light_settings.distance = 1.2   # AO reach (m)
if prev_from: L.new(prev_from, outn.inputs['Surface'])
select_all(); bpy.ops.object.bake(type='AO', use_clear=True, margin=6)
ao = np.empty(AO_S * AO_S * 4, np.float32); ao_img.pixels.foreach_get(ao); ao = ao.reshape(AO_S, AO_S, 4)[..., 0]
ao = np.repeat(np.repeat(ao, S // AO_S, 0), S // AO_S, 1)
print('DETAIL baked ao', float(ao[covered].mean()))
for n in (geo, attr, emi, tgt): N.remove(n)
# ---------- procedural detail (numpy) ----------
x, y, z = P[..., 0], P[..., 1], P[..., 2]; nx, ny, nz = Nn[..., 0], Nn[..., 1], Nn[..., 2]; ay = np.abs(y)
def band(d, w):            # 1 at the line centre, 0 beyond w/2 (soft)
    return np.clip(1.0 - np.abs(d) / (w / 2), 0, 1)
def lines(coord, stations, w):
    m = np.zeros_like(coord)
    for s in stations: m = np.maximum(m, band(coord - s, w))
    return m
def dots(coord, pitch, duty=0.35):
    return ((coord / pitch) % 1.0 < duty).astype(np.float32)
def hashn(ix, iy, iz):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791); h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535.0
def vnoise(px, py, pz):    # trilinear value noise
    ix, iy, iz = np.floor(px).astype(np.int64), np.floor(py).astype(np.int64), np.floor(pz).astype(np.int64)
    fx, fy, fz = px - ix, py - iy, pz - iz; fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    acc = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                acc = acc + w * hashn(ix + dx, iy + dy, iz + dz)
    return acc
LW = 0.012   # panel line width (m)
D = np.zeros((S, S), np.float32)          # darken 0..1
W = np.zeros((S, S), np.float32)          # lighten (wear) 0..1
side = np.abs(ny) > 0.35
# fuselage: frames at the loft stations + mid frames, two longerons per side, access panels, fastener rows
body = part == 1
fr = [6.9, 5.9, 4.7, 3.9, 3.1, 1.7, 0.85, 0.0, -1.0, -2.0, -3.0, -4.0, -4.8, -5.6, -6.8]
Db = lines(x, fr, LW) * ((x < 7.3) & (x > -7.3))
Db = np.maximum(Db, lines(z, [0.40, -0.28], LW) * side * (np.abs(x) < 6.95))
Db = np.maximum(Db, band(y, LW) * (nz > 0.6) * (x < 6.0) * (x > -6.9))                      # top centre seam
Db = np.maximum(Db, 0.8 * band(y, LW) * (nz < -0.6) * (x < 6.5) * (x > -6.9))              # keel seam
PANELS = [(6.4, 5.3, -0.12, 0.30), (2.9, 1.95, 0.48, 0.62), (2.6, 1.1, -0.20, 0.30),
          (-1.3, -2.7, -0.22, 0.28), (-3.3, -4.6, -0.18, 0.26), (-5.0, -5.5, 0.05, 0.30)]   # side access doors (x0,x1,z0,z1)
for x0, x1, z0, z1 in PANELS:
    inx, inz = (x < x0) & (x > x1), (z > z0) & (z < z1)
    edge = np.maximum(band(x - x0, LW) * inz, band(x - x1, LW) * inz)
    edge = np.maximum(edge, np.maximum(band(z - z0, LW) * inx, band(z - z1, LW) * inx))
    Db = np.maximum(Db, edge * side)
    fz = np.maximum(band(np.abs(x - x0) - 0.03, 0.009), band(np.abs(x - x1) - 0.03, 0.009)) * inz * dots(z, 0.045)
    Db = np.maximum(Db, 0.7 * fz * side)
fast = lines(x, [f - 0.035 for f in fr] + [f + 0.035 for f in fr], 0.009) * (dots(z, 0.05) * side + dots(y, 0.05) * ~side)
Db = np.maximum(Db, 0.55 * fast * (np.abs(x) < 6.95))
D += Db * body
# wing: chord fraction f from the build_mq25 stations (span y, leading-edge x, chord)
WST = [(.45, 2.35, 5.1), (1.22, 1.87, 4.08), (2.3, 1.43, 3.26), (3.5, 1.19, 2.94), (8.2, .26, 2.02), (11.25, -.39, 1.32), (11.45, -.53, 1.06)]
def chordf(stations):
    ys, xl, ch = (np.array(c) for c in zip(*stations))
    xle = np.interp(ay, ys, xl); c = np.interp(ay, ys, ch); return (xle - x) / c, c
f, ch = chordf(WST)
wing = part == 2
Dw = np.maximum(band((f - 0.15) * ch, LW), band((f - 0.62) * ch, LW)) * (ay > 1.0) * (ay < 11.2)            # spars
Dw = np.maximum(Dw, 0.6 * np.maximum(band((f - 0.12) * ch, 0.008), band((f - 0.65) * ch, 0.008)) * dots(ay, 0.04) * (ay > 1.0) * (ay < 11.2))
ribs = np.arange(1.4, 11.0, 0.95)
Dw = np.maximum(Dw, 0.7 * lines(ay, ribs, LW) * (f > 0.15) * (f < 0.62))
cs = (ay > 2.4) & (ay < 10.6)
Dw = np.maximum(Dw, 1.2 * band((f - 0.74) * ch, 0.016) * cs)                                                     # hinge line
Dw = np.maximum(Dw, 1.2 * lines(ay, [2.4, 6.8, 10.6], 0.016) * (f > 0.74))                                          # flap/aileron cuts
Dw = np.maximum(Dw, 0.8 * band(ay - 11.0, LW))                                                                     # tip cap
D += Dw * wing
W += wing * np.clip(1 - f / 0.035, 0, 1) * (0.5 + 0.5 * vnoise(x * 9, y * 9, z * 9))                             # LE wear
# V-tail: same idea on its own stations; ruddervator hinge at 70 %
TST = [(.41, -5.10, 1.95), (.83, -5.33, 1.88), (2.19, -6.08, 1.62), (2.24, -6.12, 1.55)]   # 0.27c fins
ft, cht = chordf(TST)
tail = part == 3
rr = np.hypot(y, z - 0.12)                                                                  # span along the canted fin
Dt = np.maximum(band((ft - 0.70) * cht, 0.014) * (rr > 0.9), band((ft - 0.2) * cht, LW))
D += Dt * tail
W += tail * np.clip(1 - ft / 0.04, 0, 1) * 0.6
# store: frames
pod = part == 4
D += pod * lines(x, [0.95, 0.15, -0.6, -1.3], LW)
# grime: streaks running aft (stretched along X), stronger low down; exhaust soot behind the nozzle
streak = vnoise(x * 0.5, y * 4.5, z * 4.5) * 0.7 + vnoise(x * 1.5, y * 11, z * 11) * 0.3       # 0.26b: wider + softer (was wood grain)
grime = np.clip((streak - 0.5) * 1.4, 0, 1) * (0.04 + 0.06 * (nz < -0.2)) * ((part >= 1) & (part <= 4))
soot = body * np.clip((-6.6 - x) / 0.8, 0, 1) * np.clip(1 - np.abs(z - 0.12) / 0.45, 0, 1) * 0.55
soot += tail * np.clip((-5.8 - x) / 0.8, 0, 1) * 0.25
fluid = pod * np.clip(1 - np.abs(x + 1.55) / 0.5, 0, 1) * (nz < -0.3) * 0.18                                     # store belly stain
aof = 0.62 + 0.38 * np.clip(ao, 0, 1)
dmask = (part >= 1) & (part <= 4)
D = np.clip(D, 0, 1) * dmask; W = np.clip(W, 0, 1) * dmask
mult = (1 - 0.42 * D) * (1 - grime) * (1 - soot) * (1 - fluid) * np.where(covered, aof, 1.0)
add = 0.10 * W
print('DETAIL stats: lines %.3f grime %.3f soot %.3f ao %.3f' % (float(D[covered].mean()), float(grime[covered].mean()), float(soot[covered].mean()), float(aof[covered].mean())))
for liv in LIVS:
    p = f'{out}/{name}_{liv}.png'
    img = bpy.data.images.load(p, check_existing=False)
    if img.size[0] != S: print('DETAIL size mismatch', p, img.size[:]); continue
    a = np.empty(S * S * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(S, S, 4)
    for c in range(3): a[..., c] = np.clip(a[..., c] * mult + add, 0, 1)
    img.pixels.foreach_set(a.ravel()); img.filepath_raw = p; img.file_format = 'PNG'; img.save()
    print('DETAIL applied', p)
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}.blend', relative_remap=True)
print('DETAIL done')
