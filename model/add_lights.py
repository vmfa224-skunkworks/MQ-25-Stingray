# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 0.27 visible lights (owner 12-16: "there were no port and starboard nav lights or a tail white light or a strobe"
/ "maybe put some slimes on the MQ25 too"). The Lua lights_data (ED MQ-9 pattern) only makes light sources; ED models
also carry lens geometry that the light's ARGUMENT switches. Here: an always-visible OFF lens/strip + a slightly larger
ON one shown while its arg > 0.05. Args = the Lua: nav 190 red L tip / 191 green R tip / 192 white tail, strobes 193
(right tail tip) / 194 (belly), formation 'slimes' 195 (nose sides + V-tail fins, Hornet-style) / 196 (wingtip edges), args like ED's MQ-9.
Material 'Drogue' (texture mq25_drogue, colour patches u .752-.768 from drogue_texture.py). Run after add_gear.py:
  blender -b DIR/mq25.blend -P add_lights.py -- --out DIR      Blender axes: +X fwd, +Y left, +Z up."""
import sys, math, bpy, bmesh
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]; out = args[args.index('--out') + 1].rstrip('/\\')
mat = bpy.data.materials['Drogue']
# 0.28: lit pieces use 'DrogueGlow' (same texture; finish_shahed links it to EDM Emissive too, so it glows at night)
glow = mat.copy(); glow.name = 'DrogueGlow'
UV = {'red_on': .475, 'red_off': .545, 'white_on': .615, 'white_off': .685, 'slime_on': .755, 'slime_off': .825,
      'green_on': .895, 'green_off': .965}
def mesh_obj(name, bm, uvkey, m=None):
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops: lp[uvl].uv = (0.76, UV[uvkey])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(m or (glow if uvkey.endswith('_on') else mat))
    return ob
def lens(name, c, r, uvkey, squash=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=r)
    for v in bm.verts: v.co = Vector(tuple(a * b for a, b in zip(v.co, squash))) + c
    return mesh_obj(name, bm, uvkey)
def strip(name, c, size, uvkey):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector(tuple(a * b for a, b in zip(v.co, size))) + c
    return mesh_obj(name, bm, uvkey)
def on_by_arg(ob, arg):
    ob.animation_data_create()
    for f, v in ((0, False), (104, False), (105, True), (200, True)):    # arg >= 0.05 (frame f -> arg f/100 - 1)
        ob.VISIBLE = v; ob.keyframe_insert(data_path='VISIBLE', frame=f)
    act = ob.animation_data.action; act.name = f'{arg}_{ob.name}'
    for cv in act.fcurves:
        for kp in cv.keyframe_points: kp.interpolation = 'CONSTANT'
def light(name, arg, c, r, col, squash=(1, 1, 1), steady=True):
    # 0.28: steady lights = one small glowing lens, always on (no arg); strobes keep the arg-switched ON lens
    if steady: lens(name + '_on', c, r, col + '_on', squash); return
    lens(name + '_off', c, r, col + '_off', squash); on_by_arg(lens(name + '_on', c, r * 1.15, col + '_on', squash), arg)
def slime(name, arg, c, size):
    strip(name + '_off', c, size, 'slime_off')
    on_by_arg(strip(name + '_on', c, tuple(s * 1.08 for s in size), 'slime_on'), arg)
TIP = Vector((-0.53, 11.47, 0.09)); TAIL_L = Vector((-7.68, 2.26, 1.53)); TAIL_R = Vector((-7.68, -2.26, 1.53))   # 0.27c fin tips
light('mq25_nav_red', 190, TIP, 0.04, 'red', (1.4, 0.8, 0.6))                       # port (left) wingtip
light('mq25_nav_green', 191, Vector((TIP.x, -TIP.y, TIP.z)), 0.04, 'green', (1.4, 0.8, 0.6))   # starboard
TAILC = Vector((-7.62, 0, 0.36))                                                     # 0.28: tail centerline above the nozzle
light('mq25_nav_white', 192, TAILC, 0.035, 'white', (1.2, 1, 0.7))
light('mq25_strobe_tail', 193, TAILC + Vector((0.18, 0, 0.02)), 0.03, 'white', (1.2, 1, 0.6))   # 12-18: steady (DCS never drives 193)
light('mq25_strobe_belly', 194, Vector((-0.5, 0, -0.615)), 0.05, 'white', (1.3, 1.3, 0.4))
light('mq25_beacon_top', 198, Vector((-2.0, 0, 0.655)), 0.05, 'red', (1.2, 1.2, 0.45))   # 0.29 (owner 12-18 'shouldnt we have a beacon'): red anti-collision on top
def ostrip(name, c, u, n, size, uvkey):
    """Oriented strip: length along u, width along n x u, thickness along n (the skin normal)."""
    u = u.normalized(); n = n.normalized(); v = n.cross(u).normalized()
    bm = bmesh.new()
    vs = [bm.verts.new(c + u * (a * size[0] / 2) + v * (b * size[1] / 2) + n * (d * size[2] / 2))
          for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[k] for k in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, uvkey)
def oslime(name, arg, c, u, n, size):
    # 0.28: slimes always on - one glowing strip (the arg-switched one never lit: plain material, dark at night)
    ostrip(name + '_on', c, u, n, size, 'slime_on')
# 0.27b (owner 12-16: "Slimes are in weird places" -> picked "Hornet-style"): F/A-18-like formation strips -
# angled strips on the forward fuselage sides + along the outboard face of each V-tail fin (arg 195), wingtip edges (196).
FIN_ROOT, FIN_TIP = Vector((-5.30, 0.41, 0.12)), Vector((-6.28, 2.24, 1.52))     # 10 % chord (just behind the LE, clear of the tail art)
for sg in (1, -1):
    m = Vector((1, sg, 1))
    # 0.27d (owner 12-16: "That front slime is kinda weird" -> "Move to wing root"): horizontal strip on each fuselage
    # side just ahead of the wing-root leading edge (x 2.35), along the chine, like a Hornet's LEX strip
    nose_c = Vector((3.05, sg * 1.006, 0.0))                                      # body half-width ~1.0 at x 3.05
    oslime(f'mq25_slime_nose{"L" if sg > 0 else "R"}', 195, nose_c, Vector((1, 0, 0)), Vector((0, sg, 0)), (0.70, 0.06, 0.012))
    r, t = Vector((FIN_ROOT.x, sg * FIN_ROOT.y, FIN_ROOT.z)), Vector((FIN_TIP.x, sg * FIN_TIP.y, FIN_TIP.z))
    span = t - r; n_out = Vector((0, sg * 0.61, -0.79))                           # outboard face normal of the canted fin
    # 0.27f (owner 12-16: "The art is clipped by the slime"): only the UPPER leading edge (66-97 % span), above the art
    fin_c = r + span * 0.815 + n_out * 0.04
    oslime(f'mq25_slime_fin{"L" if sg > 0 else "R"}', 195, fin_c, span, n_out, (span.length * 0.31, 0.07, 0.012))
    oslime(f'mq25_slime_tip{"L" if sg > 0 else "R"}', 196, Vector((-0.95, sg * 11.462, 0.09)), Vector((1, 0, 0)), Vector((0, sg, 0)), (0.70, 0.035, 0.010))
print('LIGHTS added (0.28): steady glowing nav 190/191/192 + slimes, arg strobes 193/194')
bpy.context.scene.frame_set(200)
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/mq25.blend', relative_remap=True)
