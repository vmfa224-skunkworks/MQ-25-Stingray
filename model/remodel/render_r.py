# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Fixed-camera review renders of the MQ-25 (old model, remodel or single parts), back faces culled like DCS.
blender -b FILE.blend -P render_r.py -- --out DIR [--tag r1] [--views all|name,name] [--png LIVERY.png]
   [--drogue-png F.png] [--args "0=1,3=1,5=1,42=1"] [--clay] [--wire] [--only prefix,prefix] [--hide prefix,prefix]
   [--cam "name=x,y,z:tx,ty,tz:lens"] [--res 1600x900] [--engine EEVEE|WORKBENCH|CYCLES] [--samples 16]
Files: DIR/[tag_]view.png. --args are DCS draw arguments laid over each view's own (gear down in the gear views and front34,
up elsewhere; hose stowed, 72 = 1). --clay = gray + cavity, --wire = dark mesh lines on top, --cam adds a camera (with
--views none: only that one), view `demo` = whole scene from its bounding box, front left above.
Engine: EEVEE runs headless on the Linux box's integrated GPU, about 2 s a view. Runs in Blender 4.5 and 5.x."""
import sys, os, math, time, bpy
from mathutils import Vector
A = sys.argv[sys.argv.index('--')+1:]
def opt(k, d=None): return A[A.index(k)+1] if k in A else d
out = opt('--out'); tag = opt('--tag'); os.makedirs(out, exist_ok=True); sc = bpy.context.scene
RES = tuple(int(v) for v in opt('--res', '1600x900').split('x'))
CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX', 'HOOK', 'WHEEL_F', 'WHEEL_L', 'WHEEL_R', 'LAUNCH_BAR'}
UP = {0: 0.0, 3: 0.0, 5: 0.0, 72: 1.0}; DOWN = {0: 1.0, 3: 1.0, 5: 1.0, 1: 2/3, 4: 2/3, 6: 2/3}     # struts parked (layout.GEAR_PARKED); models before R4 have no 1 / 4 / 6
# The store point is a CONSTANT, not read from the file, so old and new are always shot from the same place.
S = Vector((-1.8, 3.5, -.84))
V = {  # name: (camera, target, lens mm on a 36 mm sensor, args)
    'receiver': (S+Vector((-25, 3, -4)), S, 52, {}),
    'receiver_close': (S+Vector((-12, 1.44, -1.92)), S, 32, {}),
    'front34': ((17, 13, 4.5), (.6, 1.2, -.2), 38, DOWN),
    'rear34_left_low': ((-17, 12, -4.5), (-1.2, 1.0, 0), 38, {}),
    'side_left': ((0, 34, 0), (0, 0, 0), 70, {}),
    'top': ((-.1, 0, 40), (-.1, 0, 0), 49, {}),
    'underside': ((-.1, 0, -40), (-.1, 0, 0), 49, {}),
    'gear_nose': ((8.0, 2.8, -1.05), (4.6, 0, -.75), 42, DOWN),
    'gear_main_left': ((2.9, 2.5, -1.15), (-1.0, 1.35, -.75), 38, DOWN),
    'store_close': ((-4.9, 6.3, -2.0), (-.2, 3.5, -.65), 38, {}),
    'inlet': ((7.2, 2.2, 2.7), (2.6, 0, .55), 42, {}),
    'nozzle_tail': ((-12.0, 2.6, 1.1), (-6.4, 0, .45), 38, {}),
}

# ---- images: the blends hold PC paths; look beside the blend and beside --png
png = opt('--png'); dpng = opt('--drogue-png'); here = os.path.dirname(bpy.data.filepath)
for im in bpy.data.images:
    if im.source != 'FILE' or im.packed_file: continue
    base = im.filepath.replace('\\', '/').rsplit('/', 1)[-1]
    c = [dpng] if dpng and 'drogue' in im.name else []
    c += [os.path.join(d, base) for d in (here, os.path.dirname(os.path.abspath(png)) if png else here)]
    c = [f for f in c if f and os.path.exists(f)]
    if c: im.filepath = os.path.abspath(c[0]); im.reload()
    elif not os.path.exists(bpy.path.abspath(im.filepath)): print('MISSING IMAGE', im.name, im.filepath)
if png:
    m = bpy.data.materials.get('Airframe')
    if not m: raise SystemExit('--png: no material "Airframe" in this file')
    T = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE']
    b = [n for n in T if any('Color' in l.to_socket.name and 'ormal' not in l.to_node.name for l in n.outputs['Color'].links)] or T
    if not b: raise SystemExit('--png: material "Airframe" has no image node')
    b[0].image = bpy.data.images.load(os.path.abspath(png))

# ---- DCS arguments (action '<arg>_name', frame 100 + 100 * value), as render_chain37.py
def _fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []
ACT = {}
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and ad.action:
        n = ad.action.name.split('_')[0]
        if n.isdigit(): ACT[o.name] = (int(n), [(f.data_path, f.array_index, f) for f in _fcurves(ad)]); ad.action = None
OBJ = [o for o in bpy.data.objects]; only = tuple(filter(None, opt('--only', '').split(','))); hide = tuple(filter(None, opt('--hide', '').split(',')))
BASE = {o.name: o.type == 'MESH' and (o.name.split('.')[0] in CELLS or o.name.endswith('_collision') or not o.data.polygons
        or bool(only) and not o.name.startswith(only) or bool(hide) and o.name.startswith(hide)) for o in OBJ}
WIRES = []
def pose(args):
    for o in OBJ: o.hide_render = BASE[o.name]
    off = []
    for name, (arg, fcs) in ACT.items():
        o = bpy.data.objects[name]; f = 100+100*args.get(arg, 0.0)
        for p, i, fc in fcs:
            v = fc.evaluate(f)
            if p == 'VISIBLE':
                if v < .5: off.append(o)
                continue
            q = getattr(o, p)
            if hasattr(q, '__setitem__'): q[i] = v
            else: setattr(o, p, v)
    for o in off:
        for c in [o]+list(o.children_recursive): c.hide_render = True
    for w, o in WIRES: w.hide_render = o.hide_render
    bpy.context.view_layer.update()

# ---- materials: culling on; clay = one gray with ambient-occlusion cavity
for m in bpy.data.materials: m.use_backface_culling = True
def flat(name, col, clay):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; m.diffuse_color = (*col, 1)
    t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Roughness'].default_value = .42 if clay else 1
    if clay:
        a = t.nodes.new('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = .12; a.inputs['Color'].default_value = (*col, 1)
        t.links.new(a.outputs['Color'], p.inputs['Base Color'])
    return m
if '--clay' in A:
    g = flat('_clay', (.23, .23, .23), True)
    for o in OBJ:
        if o.type != 'MESH' or BASE[o.name]: continue
        if o.data.users > 1: o.data = o.data.copy()
        o.data.materials.clear(); o.data.materials.append(g)
if '--wire' in A:
    k = flat('_wire', (.01, .01, .012), False)
    for o in OBJ:
        if o.type != 'MESH' or BASE[o.name]: continue
        w = bpy.data.objects.new('_w_'+o.name, o.data.copy()); w.data.materials.clear(); w.data.materials.append(k); sc.collection.objects.link(w)
        w.parent = o; md = w.modifiers.new('w', 'WIREFRAME'); md.use_even_offset = False; md.offset = 0; WIRES.append((w, o))

# ---- engine, light, camera
E = opt('--engine', 'EEVEE').upper(); r = sc.render
if E == 'CYCLES':
    r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt('--samples', '16')); sc.cycles.use_denoising = False
    print('NOTE: Cycles ignores back-face culling; use EEVEE to judge normals')
elif E == 'WORKBENCH': r.engine = 'BLENDER_WORKBENCH'; sc.display.shading.show_backface_culling = True; sc.display.shading.show_cavity = True
else:
    r.engine = 'BLENDER_EEVEE_NEXT' if bpy.app.version < (5, 0, 0) else 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = int(opt('--samples', '32'))
r.resolution_x, r.resolution_y = RES; r.resolution_percentage = 100; r.image_settings.file_format = 'PNG'; r.film_transparent = False
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
w = bpy.data.worlds.new('_sky'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = next(n for n in t.nodes if n.type == 'BACKGROUND')
tc = t.nodes.new('ShaderNodeTexCoord'); sx = t.nodes.new('ShaderNodeSeparateXYZ'); mr = t.nodes.new('ShaderNodeMapRange'); cr = t.nodes.new('ShaderNodeValToRGB')
mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
cr.color_ramp.elements[0].color = (.20, .22, .24, 1); cr.color_ramp.elements[1].color = (.16, .27, .46, 1)
e = cr.color_ramp.elements.new(.5); e.color = (.42, .48, .55, 1)
t.links.new(tc.outputs['Generated'], sx.inputs[0]); t.links.new(sx.outputs['Z'], mr.inputs['Value']); t.links.new(mr.outputs[0], cr.inputs[0]); t.links.new(cr.outputs[0], bg.inputs['Color'])
bg.inputs['Strength'].default_value = .75
for o in list(bpy.data.objects):
    if o.type == 'LIGHT': o.hide_render = True
def sun(d, e, shadow):      # d = direction the light travels
    s = bpy.data.objects.new('_sun', bpy.data.lights.new('_sun', 'SUN')); s.data.energy = e; s.data.angle = .02; s.data.use_shadow = shadow
    s.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(s)
sun((-.45, -.55, -.75), 4.2, True); sun((.6, -.35, .5), 1.1, False); sun((-.5, .6, .3), .25, False)
cam = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.clip_start = .05; cam.data.clip_end = 500
extra = {}
for i, a in enumerate(A):
    if a == '--args': extra.update({int(k): float(v) for k, v in (p.split('=') for p in A[i+1].split(',') if p)})
names = opt('--views', 'all'); names = list(V) if names == 'all' else [] if names == 'none' else names.split(',')
for i, a in enumerate(A):
    if a == '--cam':
        n, s = A[i+1].split('='); c, tg, l = s.split(':'); V[n] = (tuple(map(float, c.split(','))), tuple(map(float, tg.split(','))), float(l), {}); names.append(n)
if 'demo' in names:
    pose({**UP, **extra}); P = [o.matrix_world @ Vector(c) for o in OBJ if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    lo, hi = (Vector([f(p[k] for p in P) for k in range(3)]) for f in (min, max)); R = (hi-lo).length/2
    V['demo'] = ((lo+hi)/2+Vector((.75, .45, .5)).normalized()*R*3.0, (lo+hi)/2, 50, {})
bad = [n for n in names if n not in V]
if bad: raise SystemExit(f'unknown views {bad}; have {list(V)}')
for n in names:
    loc, tg, lens, a = V[n]; loc, tg = Vector(loc), Vector(tg); t0 = time.time(); pose({**UP, **a, **extra})
    d = tg-loc; cam.location = loc; cam.data.lens = lens
    # straight down / up: nose at the top of the picture, span across the 16:9 frame
    if abs(d.normalized().z) > .999:
        cam.rotation_euler = (0, 0, -math.pi/2) if d.z < 0 else (math.pi, 0, math.pi/2)
    else: cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    for wo, _ in WIRES: wo.modifiers['w'].thickness = max(.0006, d.length*36/lens/RES[0]*.9)
    r.filepath = os.path.join(os.path.abspath(out), (tag+'_' if tag else '')+n+'.png'); bpy.ops.render.render(write_still=True)
    print(f'VIEW {n} {time.time()-t0:.1f} s', flush=True)
