# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Proper UVs + livery bakes for a built drone .blend (2026-12-16, owner: "we need to figure out liveries and better meshes").
Run:  blender -b DIR/<name>.blend -P livery_bake.py -- --out DIR --name <name> [--size 2048]
1. UV: every visual mesh unwrapped together (Smart UV Project) and packed into ONE shared 0..1 atlas ('UVMap').
2. UV triangles go in <name>_uvinfo.json; the UV guide PNG is drawn from them off-Blender (uv_guide.py) since
   Blender's own UV-layout export needs a GPU and fails in background mode.
3. <name>_uvinfo.json: per object, its UV bounding box and the UV direction of the object's +X (forward) and +Z (up),
   so markings can be drawn upright on fins/fuselage by a 2-D tool later.
4. One baked diffuse PNG per livery recipe (<name>_<livery>.png): base color, darker underside, optional camo blotches,
   all computed from world position/normal and baked to the atlas (Cycles, DIFFUSE color only = no lighting baked in).
5. Saves <name>.blend with the new UVs and the FIRST livery on the material (finish_shahed.py renders + exports it)."""
import sys, json, math, bpy, bmesh
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
out = args[args.index('--out') + 1].rstrip('/\\')
name = args[args.index('--name') + 1]
size = int(args[args.index('--size') + 1]) if '--size' in args else 2048

CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R'}
RECIPES = {
    # name: base, underside, camo [(color, scale, threshold)] or []
    'iran_gray':  dict(base=(138, 143, 147), under=(160, 166, 170), camo=[]),
    'geran_black': dict(base=(30, 31, 33), under=(38, 39, 42), camo=[]),
    'desert':     dict(base=(176, 160, 128), under=(196, 186, 160), camo=[((140, 120, 88), 2.2, 0.55), ((110, 98, 74), 3.5, 0.62)]),
    'navy_gray':  dict(base=(155, 162, 168), under=(185, 190, 194), camo=[]),
    'forest':     dict(base=(92, 104, 78), under=(150, 158, 150), camo=[((58, 66, 48), 2.0, 0.55), ((120, 112, 84), 3.0, 0.6)]),
    # 2026-12-16 fleet v2
    'iran_light_gray': dict(base=(178, 182, 184), under=(196, 199, 201), camo=[]),
    'houthi_sand': dict(base=(186, 168, 132), under=(204, 192, 166), camo=[]),
    'ru_dark_gray': dict(base=(62, 66, 71), under=(78, 82, 88), camo=[]),
    'pla_gray':   dict(base=(112, 119, 125), under=(130, 136, 141), camo=[]),
    # MQ-25 test: Navy gray with high-visibility orange outer wings (|y| > tips[1] m)
    # MQ-25 2026-12-16 (owner: "make me a nice navy grey livery"): US Navy Tactical Paint Scheme, FS 36320 Dark Ghost
    # Gray upper / FS 36375 Light Ghost Gray lower (sRGB approximations), low-vis markings via decals/mq25.json
    'navy_tps':   dict(base=(99, 107, 114), under=(146, 151, 153), camo=[]),
    'navy_test_orange': dict(base=(155, 162, 168), under=(185, 190, 194), camo=[], tips=((224, 92, 28), 7.0)),
}
DARK = (34, 35, 37)   # objects named *_dark* / *_prop* / *vents* bake in this color (tyres, intakes, nozzles, props)
DECALS = json.load(open(args[args.index('--decals') + 1])) if '--decals' in args else []
KEEP_UV = '--keep-uv' in args   # bake onto the existing UVs (an .edm already exported from this .blend keeps matching)
LIVERIES = [l for l in (args[args.index('--liveries') + 1].split(',') if '--liveries' in args else ['iran_gray', 'geran_black'])]

vis = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in CELLS and not o.name.endswith('_collision')]
print('LIVERY visual objects', [o.name for o in vis])

# only the Airframe-material meshes take part (MQ-25 hose/basket etc. keep their own materials)
vis = [o for o in vis if any(s.material and s.material.name == 'Airframe' for s in o.material_slots)
       and (o.data.uv_layers or not KEEP_UV)
       and not any(k in o.name for k in (args[args.index('--skip') + 1].split(',') if '--skip' in args else []))]
for o in vis:
    o['liv_dark'] = 1.0 if any(k in o.name for k in ('_dark', '_prop', 'vents')) else 0.0

# ---------- 1. shared UV atlas ----------
if not KEEP_UV:
    for o in bpy.data.objects: o.select_set(False)
    for o in vis:
        o.select_set(True)
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active = vis[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.006, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=0.006)
    bpy.ops.object.mode_set(mode='OBJECT')

# ---------- 2. uv info for markings ----------
info = {}
for o in vis:
    me = o.data; uvl = me.uv_layers.active.data
    us = [d.uv for d in uvl]
    if not us: continue
    box = [min(u.x for u in us), min(u.y for u in us), max(u.x for u in us), max(u.y for u in us)]
    # UV direction of local +X and +Z, averaged over faces (least squares per triangle)
    ax = Vector((0, 0)); az = Vector((0, 0)); n = 0
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        p = [me.vertices[v].co for v in tri.vertices]; t = [uvl[l].uv for l in tri.loops]
        e1, e2 = p[1] - p[0], p[2] - p[0]; f1, f2 = t[1] - t[0], t[2] - t[0]
        # solve [e1 e2] coefficients for X and Z unit vectors projected on the triangle plane
        for axis, acc in ((Vector((1, 0, 0)), 'x'), (Vector((0, 0, 1)), 'z')):
            g11, g12, g22 = e1.dot(e1), e1.dot(e2), e2.dot(e2)
            det = g11 * g22 - g12 * g12
            if abs(det) < 1e-12: continue
            b1, b2 = axis.dot(e1), axis.dot(e2)
            a = (b1 * g22 - b2 * g12) / det; b = (b2 * g11 - b1 * g12) / det
            d = f1 * a + f2 * b
            if acc == 'x': ax += d
            else: az += d
        n += 1
    info[o.name] = dict(uv_box=box, uv_dir_x=[ax.x, ax.y], uv_dir_z=[az.x, az.y],
                        world_box=[list(o.matrix_world @ Vector(c)) for c in (o.bound_box[0], o.bound_box[6])])
tris = []
for o in vis:
    me = o.data; uvl = me.uv_layers.active.data; me.calc_loop_triangles()
    tris += [[[round(uvl[l].uv.x, 5), round(uvl[l].uv.y, 5)] for l in t.loops] for t in me.loop_triangles]
json.dump(dict(name=name, size=size, objects=info, uv_tris=tris), open(f'{out}/{name}_uvinfo.json', 'w'), indent=1)

# ---------- 3. bake material ----------
mat = bpy.data.materials['Airframe']
tree = mat.node_tree; N = tree.nodes; L = tree.links
shader = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
for l in list(shader.inputs['Base Color'].links): L.remove(l)
geo = N.new('ShaderNodeNewGeometry')
sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sep.inputs['Vector'])
under = N.new('ShaderNodeMapRange'); L.new(sep.outputs['Z'], under.inputs['Value'])
under.inputs['From Min'].default_value = -0.35; under.inputs['From Max'].default_value = -0.15
under.inputs['To Min'].default_value = 1.0; under.inputs['To Max'].default_value = 0.0
base_rgb = N.new('ShaderNodeRGB'); under_rgb = N.new('ShaderNodeRGB')
mix_under = N.new('ShaderNodeMix'); mix_under.data_type = 'RGBA'
L.new(under.outputs['Result'], mix_under.inputs['Factor'])
L.new(base_rgb.outputs['Color'], mix_under.inputs['A']); L.new(under_rgb.outputs['Color'], mix_under.inputs['B'])
camo_nodes = []
last = mix_under
for i in range(2):
    noise = N.new('ShaderNodeTexNoise'); L.new(geo.outputs['Position'], noise.inputs['Vector'])
    noise.inputs['Detail'].default_value = 2.0
    ramp = N.new('ShaderNodeValToRGB'); L.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    ramp.color_ramp.interpolation = 'CONSTANT'
    col = N.new('ShaderNodeRGB')
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    L.new(ramp.outputs['Color'], mx.inputs['Factor']); L.new(last.outputs['Result'], mx.inputs['A']); L.new(col.outputs['Color'], mx.inputs['B'])
    camo_nodes.append((noise, ramp, col, mx)); last = mx
# wingtip band: |world Y| > ymin -> tip color
tpos = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], tpos.inputs['Vector'])
tabs = N.new('ShaderNodeMath'); tabs.operation = 'ABSOLUTE'; L.new(tpos.outputs['Y'], tabs.inputs[0])
tgt = N.new('ShaderNodeMath'); tgt.operation = 'GREATER_THAN'; L.new(tabs.outputs[0], tgt.inputs[0])
tcol = N.new('ShaderNodeRGB')
tmx = N.new('ShaderNodeMix'); tmx.data_type = 'RGBA'
L.new(tgt.outputs[0], tmx.inputs['Factor']); L.new(last.outputs['Result'], tmx.inputs['A']); L.new(tcol.outputs['Color'], tmx.inputs['B'])
last = tmx
# dark parts (per-object property liv_dark)
dattr = N.new('ShaderNodeAttribute'); dattr.attribute_type = 'OBJECT'; dattr.attribute_name = 'liv_dark'
dcol = N.new('ShaderNodeRGB')
dmx = N.new('ShaderNodeMix'); dmx.data_type = 'RGBA'
L.new(dattr.outputs['Fac'], dmx.inputs['Factor']); L.new(last.outputs['Result'], dmx.inputs['A']); L.new(dcol.outputs['Color'], dmx.inputs['B'])
last = dmx
extra_nodes = [tpos, tabs, tgt, tcol, tmx, dattr, dcol, dmx]
# decals: images projected sideways (world Y) onto the left (+Y) / right (-Y) side, nose->tail reading order
decal_nodes = []
for i in range(len(DECALS)):
    dpos = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], dpos.inputs['Vector'])
    u = N.new('ShaderNodeMath'); u.operation = 'MULTIPLY_ADD'   # u = x*a + b
    v = N.new('ShaderNodeMath'); v.operation = 'MULTIPLY_ADD'   # v = z*c + d
    # 2026-12-16 (MQ-25 navy_tps): proj 'top'/'bottom' = projected along world Z onto upward/downward faces (wing
    # insignia): u from Y (span), v from X (nose up in the image). 'side' (default) unchanged: u from X, v from Z.
    proj = DECALS[i].get('proj', 'side')
    if proj == 'side':
        L.new(dpos.outputs['X'], u.inputs[0]); L.new(dpos.outputs['Z'], v.inputs[0])
    else:
        L.new(dpos.outputs['Y'], u.inputs[0]); L.new(dpos.outputs['X'], v.inputs[0])
    comb = N.new('ShaderNodeCombineXYZ'); L.new(u.outputs[0], comb.inputs['X']); L.new(v.outputs[0], comb.inputs['Y'])
    img = N.new('ShaderNodeTexImage'); img.extension = 'CLIP'; L.new(comb.outputs['Vector'], img.inputs['Vector'])
    side = N.new('ShaderNodeMath'); side.operation = 'MULTIPLY'          # side*y (top/bottom: side*z)
    L.new(dpos.outputs['Y' if proj == 'side' else 'Z'], side.inputs[0])
    gate = N.new('ShaderNodeMath'); gate.operation = 'GREATER_THAN'; L.new(side.outputs[0], gate.inputs[0])
    nside = N.new('ShaderNodeMath'); nside.operation = 'MULTIPLY'; L.new(sep.outputs['Y' if proj == 'side' else 'Z'], nside.inputs[0])
    ngate = N.new('ShaderNodeMath'); ngate.operation = 'GREATER_THAN'; L.new(nside.outputs[0], ngate.inputs[0]); ngate.inputs[1].default_value = 0.4
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(img.outputs['Alpha'], m1.inputs[0]); L.new(gate.outputs[0], m1.inputs[1])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(m1.outputs[0], m2.inputs[0]); L.new(ngate.outputs[0], m2.inputs[1])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    L.new(m2.outputs[0], mx.inputs['Factor']); L.new(last.outputs['Result'], mx.inputs['A']); L.new(img.outputs['Color'], mx.inputs['B'])
    decal_nodes.append(dict(u=u, v=v, img=img, side=side, gate=gate, nside=nside, mix=mx, all=[dpos, u, v, comb, img, side, gate, nside, ngate, m1, m2, mx]))
    last = mx
L.new(last.outputs['Result'], shader.inputs['Base Color'])
target = N.new('ShaderNodeTexImage')
old_tex = next((n for n in N if n.type == 'TEX_IMAGE' and n != target), None)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 4
sc.cycles.device = 'CPU'
sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
sc.render.bake.margin = 8

def srgb(c): return [((v / 255.0) ** 2.2) for v in c] + [1.0]

first_img = None
for liv in LIVERIES:
    r = RECIPES[liv]
    base_rgb.outputs['Color'].default_value = srgb(r['base'])
    under_rgb.outputs['Color'].default_value = srgb(r['under'])
    dcol.outputs['Color'].default_value = srgb(DARK)
    if 'tips' in r:
        tcol.outputs['Color'].default_value = srgb(r['tips'][0]); tgt.inputs[1].default_value = r['tips'][1]
    else:
        tgt.inputs[1].default_value = 1e9
    for i, (noise, ramp, col, mx) in enumerate(camo_nodes):
        if i < len(r['camo']):
            c, scale, thr = r['camo'][i]
            noise.inputs['Scale'].default_value = scale
            ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
            ramp.color_ramp.elements[1].position = thr; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
            col.outputs['Color'].default_value = srgb(c)
            mx.inputs['Factor'].default_value = 0
        else:
            ramp.color_ramp.elements[1].color = (0, 0, 0, 1); ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    for i, dn in enumerate(decal_nodes):
        dd = DECALS[i]; on = dd['livery'] == liv
        proj = dd.get('proj', 'side')
        if proj == 'side':
            sgn = dd['side']
            # left side (+Y) reads nose->tail = -X to the right; right side (-Y) = +X to the right
            a = (-1.0 if sgn > 0 else 1.0) / dd['w']; dn['u'].inputs[1].default_value = a; dn['u'].inputs[2].default_value = 0.5 - a * dd['cx']
            c = 1.0 / dd['h']; dn['v'].inputs[1].default_value = c; dn['v'].inputs[2].default_value = 0.5 - c * dd['cz']
        else:
            # seen from above, nose up: image right = aircraft right (-Y); from below, image right = +Y
            sgn = 1 if proj == 'top' else -1
            a = (-1.0 if sgn > 0 else 1.0) / dd['w']; dn['u'].inputs[1].default_value = a; dn['u'].inputs[2].default_value = 0.5 - a * dd['cy']
            c = 1.0 / dd['h']; dn['v'].inputs[1].default_value = c; dn['v'].inputs[2].default_value = 0.5 - c * dd['cx']
        dn['side'].inputs[1].default_value = sgn; dn['nside'].inputs[1].default_value = sgn
        dn['gate'].inputs[1].default_value = dd.get('ymin', dd.get('zmin', 0.0)) if on else 1e9
        if on and dn['img'].image is None or (on and dn['img'].image.filepath != dd['img']):
            dn['img'].image = bpy.data.images.load(dd['img'], check_existing=True)
    img = bpy.data.images.new(f'{name}_{liv}', size, size, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    target.image = img
    for n in N: n.select = False
    target.select = True; N.active = target
    for o in bpy.data.objects: o.select_set(False)
    for o in vis: o.select_set(True)
    bpy.context.view_layer.objects.active = vis[0]
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=True, margin=8)
    img.filepath_raw = f'{out}/{name}_{liv}.png'; img.file_format = 'PNG'; img.save()
    print('LIVERY baked', img.filepath_raw)
    if first_img is None: first_img = img

# ---------- 4. material back to a plain image texture (what the EDM exporter + previews expect) ----------
for n in [geo, sep, under, base_rgb, under_rgb, target] + extra_nodes + [x for t in camo_nodes for x in t] + [x for dn in decal_nodes for x in dn['all']]:
    N.remove(n)
tex = old_tex or N.new('ShaderNodeTexImage')
tex.image = first_img
uvn = next((n for n in N if n.type == 'UVMAP'), None)
if uvn and not KEEP_UV: uvn.uv_map = vis[0].data.uv_layers.active.name
L.new(tex.outputs['Color'], shader.inputs['Base Color'])
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}.blend', relative_remap=True)
print('LIVERY done', name, LIVERIES)
