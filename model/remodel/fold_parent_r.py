# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel R3: hang the wingtip fake lights on the folding wing panels and switch the wing fold on. Runs after the unchanged
../add_fake_lights.py and directly before finish_r.py.
blender -b DIR/mq25.blend -P fold_parent_r.py -- --out DIR
1. mq25_fl_red / rear_l / green / rear_r (made in world space by add_fake_lights.py) -> children of the fold pivots, light point and the
   Light_Dir child in the pivot's space, parent-inverse identity.
2. outer wing cells WING_x_fold_collision -> object WING_x.001 (the exporter cuts the number: a second EDM shell named WING_x, on argument 8).
3. fold_actions(True): actions 8_wing_fold_L / _R. FROM HERE ON FRAME 200 = GEAR DOWN AND WINGS FOLDED; frame 100 = gear up, spread.
4. R4: carrier_r.actions(True): struts, steering, wheels, launch bar, hook. The keys of every action must then be those of DIR/anim_keys.json (the build's).
5. checks every rider at frame 100 and 200, the tires at frame 100 (folded: where they were with the actions off) and 200 (full compression), saves DIR/mq25.blend at frame 100. Safe to run twice. Exit 3 on any error, nothing saved then."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lightpos_r as LP, part_wing_tail as PW, carrier_r as CR, layout as L

CELLS = {'WING_L_fold_collision': 'WING_L.001', 'WING_R_fold_collision': 'WING_R.001'}


def die(t): print('FOLD ERROR', t); sys.stdout.flush(); os._exit(3)


def rider(o):
    n = o.name[len('mq25_lights_'):-3] if o.name.startswith('mq25_lights_') else o.name
    return LP.RIDERS.get(n) or (o.name[5] if o.name in CELLS or o.name in CELLS.values() else None)


def places():
    """world position of every rider (mesh: mean of the vertices), and the direction of the spots"""
    bpy.context.view_layer.update(); P = {}
    for o in bpy.data.objects:
        if not rider(o): continue
        P[o.name] = o.matrix_world @ (sum((v.co for v in o.data.vertices), Vector())/len(o.data.vertices)) if o.type == 'MESH' else o.matrix_world.translation.copy()
        for c in o.children: P[c.name] = (c.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    return P


def tires():
    """lowest and mean point of every tire"""
    bpy.context.view_layer.update(); P = {}
    for s in 'NLR': o = bpy.data.objects[f'mq25_gear_tire{s}_dark']; v = [o.matrix_world @ q.co for q in o.data.vertices]; P[s] = min(q.z for q in v), sum(v, Vector())/len(v)
    return P


def carrier(out, sc):
    CR.actions(False); sc.frame_set(100); up = tires(); sc.frame_set(200); dn = tires(); D = bpy.data.objects; hook = D['hook_point'].matrix_world.translation.copy()
    CR.actions(True); sc.frame_set(100); a = tires(); sc.frame_set(200); b = tires(); h = D['hook_point'].matrix_world.translation.copy(); sc.frame_set(100); s = max((a[k][1]-up[k][1]).length for k in a)
    if s > 1e-4: die(f'retracted wheels lie {s*1000:.2f} mm off the place the wells are cut for: shrink and strut do not cancel')
    for k, leg in (('N', 'nose'), ('L', 'main'), ('R', 'main')):
        w = L.GEAR_WHEEL_Z[leg]
        if abs(dn[k][0]-w['parked']) > 1e-3 or abs(b[k][0]-w['compressed']) > 1e-3: die(f'tire {k}: Z {dn[k][0]:.4f} parked, {b[k][0]:.4f} compressed, want {w}')
    if (hook-Vector(L.HOOK['point_stowed'])).length > .002 or (h-Vector(L.HOOK['point_down'])).length > .002: die(f'hook_point {tuple(hook)} stowed, {tuple(h)} down, want {L.HOOK}')
    want = {(t['node'], t['argument']): t['keys'] for t in json.load(open(os.path.join(out, 'anim_keys.json')))['nodes']}; got = {(t['node'], t['argument']): t['keys'] for t in CR.key_table({n for n, _ in want})}
    bad = [k for k in want if k not in got or len(got[k]) != len(want[k]) or any(abs(x-y) > 1e-5 for p, q in zip(got[k], want[k]) for x, y in zip(p, q))]
    if bad: die(f'the keys of {bad} are not those of anim_keys.json: build and blend do not belong together')
    print(f'FOLD carrier actions on: {len(want)} moving nodes with the keys of the build; tires parked {dn["N"][0]:.3f} / {dn["L"][0]:.3f}, retracted wheels within {s*1000:.3f} mm of the wells; hook_point stowed and down as in layout')


def main():
    A = sys.argv[sys.argv.index('--')+1:]; out = os.path.abspath(A[A.index('--out')+1]); sc = bpy.context.scene
    PW.fold_actions(False); old = places(); fl = [n for n in LP.RIDERS if n.startswith('mq25_fl_')]
    want = {**{n: s for n, s in LP.RIDERS.items() if not n.startswith(('nav', 'slime'))}, **{f'mq25_lights_{n}_on': s for n, s in LP.RIDERS.items() if n.startswith(('nav', 'slime'))}}
    if not hasattr(bpy.types.Object, 'EDMProps') and not any(n in bpy.data.objects for n in fl):   # no ED add-on: no fake lights to hang
        print('FOLD note: no light sprites (add_fake_lights.py needs the Eagle Dynamics add-on): folding without them')
        for n in fl: want.pop(n)
        fl = []
    miss = [n for n in want if n not in bpy.data.objects]
    if miss: die(f'missing {miss}: run lights_r.py and add_fake_lights.py first')
    for n in fl:
        o = bpy.data.objects[n]
        if o.parent is None: LP.ride(o, LP.RIDERS[n])
    for a, b in CELLS.items():
        if a in bpy.data.objects:
            if b in bpy.data.objects: die(f'{b} exists already')
            bpy.data.objects[a].name = b; old[b] = old.pop(a)
        if b not in bpy.data.objects or bpy.data.objects[b].name != b: die(f'no outer cell {b}')
        want[b] = b[5]
    new = places(); off = max((new[n]-old[n]).length for n in old)
    if set(new) != set(old) or off > 2e-5: die(f'riders moved by {off*1000:.3f} mm at spread, or the set changed')
    for n, s in want.items():
        o = bpy.data.objects[n]; I = o.matrix_parent_inverse
        if o.parent != LP.pivot(s) or any(abs(I[i][j]-(i == j)) > 1e-7 for i in range(4) for j in range(4)): die(f'{n} does not hang on {LP.pivot(s).name} with an identity parent-inverse')
    carrier_was = CR.state(); PW.fold_actions(True); carrier(out, sc)
    if carrier_was: print('FOLD note: the carrier actions were on already')
    sc.frame_set(100); a = places(); sc.frame_set(200); b = places(); sc.frame_set(100)
    if max((a[n]-old[n]).length for n in old) > 2e-5: die('frame 100 is not the spread wing')
    for n in sorted(want): print(f'FOLD {n:32} spread ({a[n].x:.3f}, {a[n].y:.3f}, {a[n].z:.3f})  folded ({b[n].x:.3f}, {b[n].y:.3f}, {b[n].z:.3f})')
    stuck = [n for n in want if (a[n]-b[n]).length < .5]
    if stuck: die(f'{stuck} do not move with the fold')
    for p in PW.fold_pivots(): print('FOLD', p.name, 'action', p.animation_data.action.name)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'mq25.blend'), relative_remap=True); print('FOLD ok:', len(want), 'riders, saved at frame 100')


if __name__ == '__main__':
    try: main()
    except Exception as e:
        import traceback; traceback.print_exc(); die(repr(e))
