# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel R3: the FOLDED STATIC for land (SCOPE-CARRIER.md section C). Runs on the FINAL blend of the aircraft build (after fold_parent_r.py;
finish_r.py leaves DIR/mq25.blend as it was), so UVs and textures are the aircraft's own. Never rebuild for it: the UV packing differs from run to run.
blender -b DIR/mq25.blend -P static_r.py -- --out DIR [--name mq25_folded]      -> DIR/mq25_folded.blend, DIR/mq25_folded.json
then the export, with the aircraft's exporter settings:   blender -b DIR/mq25_folded.blend -P finish_r.py -- --out DIR --name mq25_folded
1. every action '<arg>_name' is evaluated at POSE (all other arguments 0) and removed; what an argument hides in that pose is deleted with its
   children: hose, lamps that are off, blur disc. Kept: basket stowed in the store's cup, turbine blades, lit lenses and strips.
2. fake-light sprites, connectors and all empties go: a parked static has no light logic, no exhaust and no pylon.
3. every mesh is moved into world space, no parents left; the aircraft's collision cells, posed the same way, become plain shells.
4. the model is LIFTED so that the tires stand on Z 0: DCS puts the origin of a ground object on the ground (ED trucks and guns: lowest y = 0.00),
   while the aircraft's origin is 1.46 m above it.
Exit 3 on any error, nothing saved then. Runs in Blender 4.5 and 5.x, with or without ED's add-on."""
import sys, os, json, bpy
import numpy as np
from mathutils import Matrix
A = sys.argv[sys.argv.index('--')+1:]; out = os.path.abspath(A[A.index('--out')+1]); name = A[A.index('--name')+1] if '--name' in A else 'mq25_folded'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L
# gear down, doors open, wings folded; struts at the PARKED value (argument 0 would hang the legs 0.2 m low), wheels straight, hook and launch bar stowed;
# 42 = 0 hose stowed, 72 = 0 lamps off
POSE = {0: 1.0, 3: 1.0, 5: 1.0, 8: 1.0, 1: L.GEAR_PARKED['nose'], 4: L.GEAR_PARKED['main'], 6: L.GEAR_PARKED['main'], 2: 0.0, 25: 0.0, 85: 0.0}      # every argument not named here is 0 too: moving surfaces of R7 neutral
CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX', 'HOOK', 'WHEEL_F', 'WHEEL_L', 'WHEEL_R', 'LAUNCH_BAR'}
MATS = {'Airframe', 'Drogue', 'DrogueGlow'}


def die(t): print('STATIC ERROR', t); sys.stdout.flush(); os._exit(3)      # an exception leaves blender -b with exit code 0


def fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []


def pose():
    """-> names hidden at POSE. Leaves no animation on any object."""
    seen, off = set(), set()
    for o in bpy.data.objects:
        ad = o.animation_data
        if not ad: continue
        if ad.nla_tracks or ad.drivers: die(f'{o.name}: NLA tracks or drivers')
        if ad.action:
            n = ad.action.name.split('_')[0]
            if not n.isdigit(): die(f'{o.name}: action {ad.action.name} has no argument number')
            arg = int(n); seen.add(arg); V = [(c.data_path, c.array_index, c.evaluate(100+100*POSE.get(arg, 0.0))) for c in fcurves(ad)]; o.animation_data_clear()
            for p, i, v in V:
                if p == 'VISIBLE':
                    if v < .5: off.add(o.name)
                elif p.startswith('EDMProps'): pass                  # brightness of a sprite; the sprites go
                elif p in ('location', 'rotation_euler', 'rotation_quaternion', 'scale'): getattr(o, p)[i] = v
                else: die(f'{o.name}: animated {p}')
        o.animation_data_clear()
    miss = [a for a in POSE if a not in seen]
    if miss: die(f'no action for argument {miss}: run on the final blend, after fold_parent_r.py')
    bpy.context.view_layer.update(); print('STATIC arguments removed:', sorted(seen)); return off


def corner_normals(me):
    n = np.empty(len(me.loops)*3, np.float32); me.loops.foreach_get('normal', n); return n.reshape(-1, 3)


def bake(o, M):
    """mesh data into world space (shading normals must turn with it), object left at the origin"""
    if o.modifiers or o.data.shape_keys: die(f'{o.name}: modifiers or shape keys')
    if o.data.users > 1: o.data = o.data.copy()
    me = o.data; R3 = M.to_3x3()
    if R3.determinant() <= 0: die(f'{o.name}: mirrored matrix, would export inside out')
    a = corner_normals(me) @ np.array(R3.inverted()); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
    me.transform(M); me.update(); b = corner_normals(me); worst = float(np.degrees(np.arccos(np.clip((a*b).sum(1), -1, 1))).max())
    o.parent = None; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix(); return worst


def points(o): v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def box(objs): P = np.concatenate([points(o) for o in objs]); return P.min(0).astype(float), P.max(0).astype(float)


def main():
    off = pose(); D = bpy.data.objects
    for n in list(off): off |= {c.name for c in D[n].children_recursive}
    is_cell = lambda o: o.name.split('.')[0] in CELLS or o.name.endswith('_collision')
    mesh = [o for o in D if o.type == 'MESH' and len(o.data.polygons) and o.name not in off]
    cells = [o for o in mesh if is_cell(o)]; vis = [o for o in mesh if not is_cell(o)]; keep = {o.name for o in mesh}
    for s in 'LR':
        if len([o for o in cells if o.name.startswith('WING_'+s)]) != 2: die(f'WING_{s}: want an inner and an outer cell (fold_parent_r.py)')
    W = {n: D[n].matrix_world.copy() for n in keep}; worst = max((bake(D[n], W[n]), n) for n in sorted(keep))
    if worst[0] > .1: die(f'shading normals of {worst[1]} moved by {worst[0]:.3f} deg')
    gone = sorted(o.name for o in D if o.name not in keep)
    for n in gone: D.remove(D[n], do_unlink=True)
    tires = [o for o in vis if o.name.startswith('mq25_gear_tire')]
    if len(tires) != 3: die(f'{len(tires)} tire objects, want 3')
    low = [box([o])[0][2] for o in tires]; z0 = box(vis)[0][2]
    if max(low)-min(low) > .005 or min(low)-z0 > .001: die(f'tires at Z {np.round(low, 4)}, lowest vertex {z0:.4f}: the aircraft does not stand on its tires')
    for o in mesh: o.data.transform(Matrix.Translation((0, 0, -z0))); o.data.update()
    for i, o in enumerate(sorted(cells, key=lambda o: o.name)): o.name = f'mq25_folded_{i}_{o.name.replace(".", "_").replace("_collision", "")}_collision'
    for o in vis: o.display_type = 'TEXTURED'; o.hide_render = False
    for o in cells: o.hide_render = True
    lo, hi = box(vis); cl, ch = box(cells); T = {}; TX = {}
    if (cl < lo-.05).any() or (ch > hi+.05).any(): die(f'cells {cl.round(2)}..{ch.round(2)} stick out of the skin box {lo.round(2)}..{hi.round(2)}')
    for o in vis:
        m = [s.material.name for s in o.material_slots if s.material]
        if len(m) != 1 or m[0] not in MATS: die(f'{o.name}: materials {m}, allowed {sorted(MATS)}')
        o.data.calc_loop_triangles(); T[m[0]] = T.get(m[0], 0)+len(o.data.loop_triangles)
    for b in (bpy.data.materials, bpy.data.meshes): [b.remove(x) for x in list(b) if not x.users]
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    left = [o.name for o in D if o.animation_data or o.parent or o.type != 'MESH']
    if left: die(f'still animated, parented or not a mesh: {left}')
    for m in bpy.data.materials:
        if m.animation_data or (m.node_tree and m.node_tree.animation_data): die(f'material {m.name} is animated')
        TX[m.name] = sorted(n.image.name for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    J = dict(pose=POSE, lift=round(-float(z0), 5), length=round(hi[0]-lo[0], 3), width=round(hi[1]-lo[1], 3), height=round(hi[2]-lo[2], 3), lo=lo.round(4).tolist(), hi=hi.round(4).tolist(),
             triangles=T, objects=len(vis), shells=len(cells), textures=TX, normals_max_deg=round(worst[0], 4))
    json.dump(J, open(f'{out}/{name}.json', 'w'), indent=1); bpy.context.scene.frame_set(100)
    print('STATIC removed', len(gone), 'objects; hidden in this pose:', len(off)); print('STATIC kept', sorted(o.name for o in vis))
    print(f'STATIC folded: width {J["width"]} m, height {J["height"]} m, length {J["length"]} m, lifted {J["lift"]} m; {len(vis)} objects, triangles {T} = {sum(T.values())}, {len(cells)} shells')
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}.blend', relative_remap=True); print('STATIC saved', f'{name}.blend')


if __name__ == '__main__':
    try: main()
    except Exception as e:
        import traceback; traceback.print_exc(); die(repr(e))
