# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel R4: the carrier arguments as ONE switch for the build chain, the five new collision cells, and the key table of every action.
Arguments: 1 / 4 / 6 struts, 2 steering, 85 launch bar, 101-103 wheels, shrink and link nodes on 0 / 3 / 5 (part_gear.carrier_actions), 25 hook (part_hook).
actions(False): legs parked, steering 0, bar 0, hook stowed at EVERY frame = the state of all paint and light stages, which pose at frames 100 / 200.
actions(True):  what the exporter must see; frame 100 is then strut argument 0 = legs hanging 0.20 / 0.24 m low, NOT the parked pose. fold_parent_r.py does it.
Never save a blend for a paint stage with them on: at frame 200 the hook is down, the gear compressed and steered 75 degrees."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V
import layout as L, part_gear as PG, part_hook as PH

HOOK_PIVOT = 'mq25_hook_pivot'
CONNECTORS = ('hook_joint', 'hook_point', 'launch_bar_point', 'holdback_bar_point')
CELLS = ('HOOK', 'WHEEL_F', 'WHEEL_L', 'WHEEL_R', 'LAUNCH_BAR')          # a complete set or none (A17)
PARKED = {0: 1.0, 3: 1.0, 5: 1.0, 1: L.GEAR_PARKED['nose'], 4: L.GEAR_PARKED['main'], 6: L.GEAR_PARKED['main'], 2: 0.0, 25: 0.0, 85: 0.0, 101: 0.0, 102: 0.0, 103: 0.0}


def fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []


def objects(): return [*PG.carrier_specs(), *PH.NODES]                    # R5: hook pivot and the four bay doors


def state():
    """True = all on, False = all off; a mixture is an error"""
    on = {n: bool(bpy.data.objects[n].animation_data and bpy.data.objects[n].animation_data.action) for n in objects()}
    if len(set(on.values())) > 1: raise RuntimeError(f'carrier actions half on: {[n for n, v in on.items() if v]} on, the rest off')
    return next(iter(on.values()))


def actions(on):
    PH.animate(on)                                                       # off = hook stowed, bay doors closed
    PG.carrier_actions(on)                                               # ends with a frame_set: poses the hook too
    if state() != on: raise RuntimeError(f'carrier actions did not switch {"on" if on else "off"}')


# ------------------------------------------------------------------ collision cells
def cell_corners():
    """{name: (node, 8 world corners x, y, z low / high)} in the parked pose, bar and hook stowed; inside the meshes' outlines, clear of the ground.
    Wheels: the middle of the tire, on the strut (not on the wheel: a box must not roll). Bar: from behind the T-head to near the pin, along the bar; its underside is
    only 5 mm below the center line, so that it stays 0.05 m off the ground at 85 = 1 with the struts fully compressed (R6: the head hangs lower)."""
    n, m = L.GEAR_NOSE, L.GEAR_MAIN; q = {}
    box = lambda x, y, z: [V((a, b, c)) for a in x for b in y for c in z]
    r = n['tire_dia']/2; w = n['twin_spacing']/2+n['tire_width']/2-.01; k = r*.72; q['WHEEL_F'] = ('mq25_gearstrut_N', box((n['X']-k, n['X']+k), (-w, w), (n['axle_Z']-r+.08, n['axle_Z']+k)))
    r = m['tire_dia']/2; w = m['tire_width']/2-.01; k = r*.72
    for s, sg in (('L', 1), ('R', -1)): q['WHEEL_'+s] = ('mq25_gearstrut_'+s, box((m['X']-k, m['X']+k), sorted((sg*m['y']-w, sg*m['y']+w)), (m['axle_Z']-r+.08, m['axle_Z']+k)))
    a = math.radians(L.LAUNCH_BAR['up']); d, u, p = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a))), V(L.LAUNCH_BAR['pin'])
    q['LAUNCH_BAR'] = ('mq25_gearlaunchbar_N', [p+d*x+V((0, y, 0))+u*z for x in (.05, L.LAUNCH_BAR['length']+.02) for y in (-.105, .105) for z in (-.005, .03)]); return q


def cells(mat, shell):
    """shell = build_mq25_r.shell. Call with the actions OFF (parked pose)."""
    D = bpy.data.objects; out = []; bpy.context.view_layer.update()
    for n, (node, P) in cell_corners().items(): o = PG.cell(n, D[node], P); o.data.materials.append(mat); out.append(o)
    o = shell('HOOK', PH.shell_points(), mat); o.parent = D[HOOK_PIVOT]; o.matrix_parent_inverse.identity(); out.append(o); bpy.context.view_layer.update(); return out


# ------------------------------------------------------------------ posing by argument (scene actions, interpolation as in the EDM: linear)
class Poser:
    """takes every action off its object and poses by argument value; restore() puts them back"""
    def __init__(s):
        s.a = []
        for o in bpy.data.objects:
            ad = o.animation_data
            if ad and ad.action and ad.action.name.split('_')[0].isdigit(): s.a.append((o, int(ad.action.name.split('_')[0]), [(c.data_path, c.array_index, c) for c in fcurves(ad)], ad.action, getattr(ad, 'action_slot', None))); ad.action = None
    def __call__(s, args):
        for o, arg, fc, *_ in s.a:
            for p, i, c in fc:
                if p in ('location', 'rotation_euler', 'scale'): getattr(o, p)[i] = c.evaluate(100+100*args.get(arg, 0.0))
        bpy.context.view_layer.update()
    def restore(s):
        for o, _, _, act, slot in s.a:
            o.animation_data.action = act
            if slot is not None and o.animation_data.action_slot is None: o.animation_data.action_slot = slot
        bpy.context.scene.frame_set(bpy.context.scene.frame_current); bpy.context.view_layer.update()


# ------------------------------------------------------------------ the keys of every action, for edm_check_keys.py / edm_restore_keys.py
def key_table(only=None):
    """one entry per moving object: EDM node name, argument, 'rot' (deg about a local axis) or 'pos' (m along it), keys [(argument value, number)].
    A node's own axes are the same in Blender and in the EDM (the exporter puts the axis change into the base matrix). Visibility is left out: no keys to thin.
    only = EDM node names: the hose rig, added after the build, has its own table and repair (../edm_restore_keys38.py)."""
    T = []
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        ad = o.animation_data
        if not ad or not ad.action or not ad.action.name.split('_')[0].isdigit(): continue
        if only is None and o.name.startswith(('mq25_hose', 'mq25_basket', 'mq25_swing4')): continue      # the hose rig: two channels at once, keys of its own
        if only is not None and not {'ar_'+o.name, 'al_'+o.name} & set(only): continue
        by = {}
        for c in fcurves(ad): by.setdefault(c.data_path, {})[c.array_index] = c
        for path, kind, pre in (('rotation_euler', 'rot', 'ar_'), ('location', 'pos', 'al_')):
            F = by.get(path)
            if not F: continue
            fr = sorted({k.co[0] for c in F.values() for k in c.keyframe_points}); val = {i: [c.evaluate(f) for f in fr] for i, c in F.items()}; mv = [i for i, v in val.items() if max(v)-min(v) > 1e-9]
            if len(mv) != 1 or any(abs(x) > 1e-7 for i, v in val.items() if i != mv[0] for x in v): raise RuntimeError(f'{o.name}: {path} moves on {len(mv)} channels, want one with the others at 0')
            if any(k.interpolation != 'LINEAR' for c in F.values() for k in c.keyframe_points): raise RuntimeError(f'{o.name}: keys are not linear')
            T.append(dict(node=pre+o.name, argument=int(ad.action.name.split('_')[0]), kind=kind, axis=[float(i == mv[0]) for i in range(3)],
                          keys=[[round((f-100)/100, 9), round(math.degrees(v) if kind == 'rot' else v, 9)] for f, v in zip(fr, val[mv[0]])]))
    return T


def write_keys(path):
    T = key_table(); json.dump(dict(note='keys = [argument value, degrees or meters along the node axis]; key time in the EDM = float32(100 + 100 * value) / 100 - 1', nodes=T), open(path, 'w'), indent=0); return T
