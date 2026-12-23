# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel, FIRST STAGE of the build chain (replaces ../build_mq25.py and ../add_gear.py).
blender -b -P build_mq25_r.py -- --out DIR [--write-lights] [--force]        (no input file)
Writes DIR/mq25.blend, DIR/mq25_navy_tps.png (gray placeholder, livery_r.py replaces it), DIR/lights_mq25_r.json,
DIR/contract_amend.json (for check_contract.py --amend; --baked-hose: the 0.38 arguments 950-952 are then REQUIRED, else only allowed). --write-lights also refreshes lights_mq25_r.json beside this script.
SAVED STATE: frame 200 = gear DOWN, wings SPREAD at every frame: the fold actions (argument 8) are taken OFF here and put on by
fold_parent_r.py, the stage before finish_r.py. So every stage between may pose the aircraft at frame 200. R4: the carrier actions (struts, steering, wheels,
launch bar, hook) likewise: OFF here = parked legs, bar up, hook stowed at every frame (carrier_r.py). DIR/anim_keys.json = the keys of EVERY action, taken
here with all of them on, for edm_check_keys.py / edm_restore_keys.py.
--force: save even when check_scene fails. Missing part modules are skipped with a loud warning. Chain: NOTES-assembly.md."""
import sys, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector
import rlib as R, layout as L, lightpos_r as LP, part_wing_tail as PW, carrier_r as CR

CELLS = ('CREW_1', 'FUSELAGE_TOP', 'ENGINE', 'WING_L', 'WING_R')
OUTER_CELLS = {'WING_L_fold_collision': 'L', 'WING_R_fold_collision': 'R'}     # outer halves; fold_parent_r.py renames them WING_L.001 / WING_R.001 = EDM name WING_L / WING_R
GEAR_CELLS = ('FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX')
FOLD_Y = PW.FOLD_Y                                                    # fold line, |y|
FAMILIES = ('gear', 'fuselage', 'wing_tail', 'store', 'hook')               # gear first: it supplies the cutters for the body
WARN = []


def warn(t): WARN.append(t); print('\n'+'!'*100+'\n!!! '+t+'\n'+'!'*100+'\n', flush=True)
def die(t): print('BUILD ERROR', t); sys.stdout.flush(); os._exit(3)     # an exception leaves blender -b with exit code 0


def mark(obj, kind):                                                # as ../drone_common.mark
    if hasattr(obj, 'EDMProps'): obj.EDMProps.SPECIAL_TYPE = kind
    else: obj['EDMProps'] = {'SPECIAL_TYPE': {'COLLISION_SHELL': 4, 'CONNECTOR': 5}[kind]}


def airframe_material(out):
    """Principled + Image Texture (image mq25_navy_tps) into Base Color + UV Map node UVMap (OLD-CHAIN-INTERFACE.md section 1)"""
    img = bpy.data.images.new('mq25_navy_tps', 64, 64, alpha=False); img.colorspace_settings.name = 'sRGB'
    img.pixels.foreach_set([146/255, 151/255, 153/255, 1.0]*(64*64)); img.file_format = 'PNG'; img.filepath_raw = os.path.join(out, 'mq25_navy_tps.png'); img.save()
    m = R.material('Airframe', (.28, .31, .32), .6); t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    i = t.nodes.new('ShaderNodeTexImage'); i.image = img; i.location = (-420, 260)
    u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; u.location = (-650, 260)
    t.links.new(u.outputs['UV'], i.inputs['Vector']); t.links.new(i.outputs['Color'], p.inputs['Base Color']); return m


def connector(name, pos):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location = pos; o.empty_display_size = .07; mark(o, 'CONNECTOR'); return o


# ------------------------------------------------------------------ collision cells
def shell(name, rings, mat):
    """low closed hull through equal rings of points -> collision cell"""
    b = R.new(); R.loft(b, [[Vector(p) for p in r] for r in rings], cap0='flat', cap1='flat'); bmesh.ops.triangulate(b, faces=list(b.faces)); R.fix_outward(b)
    if any(len(e.link_faces) != 2 for e in b.edges) or b.calc_volume(signed=True) <= 0: die(f'collision cell {name} is not a closed outward solid')
    b.loops.layers.uv.verify(); me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.uv_layers[0].name = 'UVMap'
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    o.display_type = 'WIRE'; o.hide_render = True; mark(o, 'COLLISION_SHELL'); return o


def cells(mat):
    """Body: a six-sided tube (flat keel, chine, flat crown) through measured sections; same cuts at X 3.875 and -4.65 as 0.37.
    Wings: one tapered box each along the real chord plane, cut at the fold line; the outer box rides on the fold pivot."""
    S = LP.Skin(LP.BODY)
    def sec(X):
        z = lambda y, d: S.t.ray_cast(Vector((X, y, 4*d)), Vector((0, 0, -d)))[0]
        a, c = .02, 3.0
        for _ in range(24):
            m = (a+c)/2
            if z(m, 1) is None: c = m
            else: a = m
        zc = z(a-.003, 1).z; top = max(z(y*a, 1).z for y in (.15, .35, .5, .55)); bot = min(z(y*a, -1).z for y in (.01, .3, .5)); k = min(.60, .55*a)
        return [(X, k, bot), (X, a, zc), (X, .55*a, top), (X, -.55*a, top), (X, -a, zc), (X, -k, bot)]
    n, t = L.NOSE_X-.02, L.TAIL_X+.17
    out = [shell('CREW_1', [sec(x) for x in (n, 6.0, 3.875)], mat), shell('FUSELAGE_TOP', [sec(x) for x in (3.875, -.4, -4.65)], mat), shell('ENGINE', [sec(x) for x in (-4.65, -6.3, t)], mat)]
    def rib(y):
        le, c, z, tc = L.wing_at(y); h = c*tc*.42; return [(le-.02*c, y, z-h*.6), (le-.02*c, y, z+h), (le-.97*c, y, z+h*.5), (le-.97*c, y, z-h*.5)]
    for name, s in (('WING_L', 1), ('WING_R', -1)):
        a, b = (shell(n, [[(x, s*y, z) for x, y, z in rib(q)] for q in ys], mat) for n, ys in ((name, (2.0, FOLD_Y)), (name+'_fold_collision', (FOLD_Y, L.HALF_SPAN-.02))))
        LP.ride(b, name[-1]); out += [a, b]
    return out


# ------------------------------------------------------------------ R4 carrier round: contract numbers
def edm_nodes_of(arg):
    """{EDM node: 'rot' | 'pos'} of the carrier actions on one argument"""
    N = {('ar_' if ch == 'rot' else 'al_')+n: 'rot' if ch == 'rot' else 'pos' for n, (a, _, ch, _) in CR.PG.carrier_specs().items() if a == arg}
    if arg == L.ARG_HOOK: N.update({'ar_'+n: 'rot' for n in CR.PH.NODES})          # R5: arm and four bay doors
    return N


def hook_turns():
    """argument 25 from layout.HOOK alone, not from the scene: arm, right doors, left doors (they carry the seam seals and start later)"""
    h = L.HOOK; by, lag, d = h['doors_by'], h['door_lag'], h['door_deg']; r = [(-1, 0), (0, 0), (by-lag, d), (1, d)]; l = [(-1, 0), (lag, 0), (by, -d), (1, -d)]; p = 'ar_mq25_hook_doorpivot_'
    return {'ar_'+CR.HOOK_PIVOT: [(-1, 0), (h['arm_from'], 0), (1, -h['swing_deg'])], p+'R': r, p+'FR': r, p+'L': l, p+'FL': l}


TURBINE_ARGS = dict(gear=0, strut=L.ARG_STRUT['right'], fold=PW.WING_FOLD_ARG)
TURBINE_VIS = dict(strut=['v_mq25_store_turbine', 'v_mq25_store_turbine_air'], fold=['v_mq25_store_turbine_cold', 'v_mq25_store_turbine_unfolded'])      # EDM visibility nodes; nothing else may be shown or hidden by these two
TURBINE_ACTS = {'': 'strut', '_spin': 'gear', '_blur': 'gear', '_air': 'strut', '_cold': 'fold', '_unfolded': 'fold', '_blur_air': 'gear'}      # mq25_store_turbine<name>: argument that shows or hides it


def carrier_args():
    """added_args of A11; turn = one whole turn, sweep = [deg at the first key, deg at 0, deg at 1] of a plain turn;
    turns = {node: [(argument value, deg)]}, straight between (R5: hook and its four bay doors). A file of R4 has a sweep on 25, one of R5 turns: the checker follows the file"""
    A = {}
    for a in (*L.ARG_STRUT.values(), L.ARG_STEER, L.ARG_HOOK, L.ARG_LAUNCH_BAR, *L.ARG_WHEEL.values()): A[str(a)] = dict(carrier=True, nodes=edm_nodes_of(a), lo=-1 if a == L.ARG_STEER else 0, amendment='A11')
    for a in L.ARG_WHEEL.values(): A[str(a)].update(deg=360, node=next(iter(A[str(a)]['nodes'])))
    s = CR.PG.STEER_DEG; A[str(L.ARG_STEER)]['sweep'] = [-s, 0, s]; A[str(L.ARG_HOOK)]['turns'] = hook_turns(); A[str(L.ARG_LAUNCH_BAR)]['turns'] = {'ar_mq25_gearlaunchbar_N': CR.PG.BAR['curve']}      # R6: a curve, 22 keys
    A[str(TURBINE_ARGS['strut'])]['vis'] = TURBINE_VIS['strut']; return A


def fin_args():
    """{side: arguments that turn that fin}, read from part_tail_cs: what the strips on the fins ride on (C41)"""
    import part_tail_cs as T
    return {k: sorted({int(nm.split('_')[0]) for _, nm, _ in T.specs() if nm.endswith('_'+s)}) for s, k in (('R', 'right'), ('L', 'left'))}


def surface_args():
    """added_args of A18: fins (part_tail_cs) and, once the wing part has them, flaps, ailerons, elevons, spoilers. One argument may turn nodes of both."""
    if not hasattr(PW, 'fin_pivots'): return {}                     # R6: no moving surfaces
    import part_tail_cs as T
    A = PW.surface_contract() if hasattr(PW, 'surface_contract') else {}
    for p, nm, deg in T.specs():
        s = A.setdefault(nm.split('_')[0], dict(carrier=True, nodes={}, lo=-1, turns={}, amendment='A18')); s['lo'] = -1; s['nodes']['ar_'+p.name] = 'rot'; s['turns']['ar_'+p.name] = [(-1, -deg), (0, 0), (1, deg)]
    return A


def carrier_contract():
    """A12-A14, A17. Every number from layout.py; positions in Blender axes. launch bar tip = where the pin, the length and the height in layout put it."""
    b = L.LAUNCH_BAR; p, z, up = b['pin'], L.GROUND_Z+b['connected_height'], math.radians(b['up']); st = L.ARG_STRUT; n, r, l = 0, L.GEAR_MAIN['arg_right'], L.GEAR_MAIN['arg_left']
    return dict(parked={str(st['nose']): L.GEAR_PARKED['nose'], str(st['right']): L.GEAR_PARKED['main'], str(st['left']): L.GEAR_PARKED['main']}, strokes=L.GEAR_STROKES, ground=L.GROUND_Z, bar_connected=L.LAUNCH_BAR_CONNECTED, steer_deg=CR.PG.STEER_DEG,
                hook=dict(joint=L.HOOK['joint'], point=[L.HOOK['point_stowed'], L.HOOK['point_down']]), holdback=L.HOLDBACK,
                bar_tip=[[p[0]+b['length']*math.cos(up), 0, p[2]+b['length']*math.sin(up)], [p[0]+math.sqrt(b['length']**2-(p[2]-z)**2), 0, z]],       # at 0, at bar_connected
                connector_args=dict(hook_joint=[], hook_point=[L.ARG_HOOK], launch_bar_point=[n, st['nose'], L.ARG_STEER, L.ARG_LAUNCH_BAR], holdback_bar_point=[n, st['nose'], L.ARG_STEER]),
                shell_args=dict(HOOK=[L.ARG_HOOK], LAUNCH_BAR=[n, st['nose'], L.ARG_STEER, L.ARG_LAUNCH_BAR], WHEEL_F=[n, st['nose'], L.ARG_STEER], WHEEL_R=[r, st['right']], WHEEL_L=[l, st['left']]))


def carrier_nodes(bad):
    """what the exporter must find: connectors on their nodes, shells on theirs, no parent-inverse anywhere"""
    D = bpy.data.objects; want = dict(hook_joint=None, hook_point=CR.HOOK_PIVOT, launch_bar_point='mq25_gearlaunchbar_N', holdback_bar_point='mq25_gearstrut_N', HOOK=CR.HOOK_PIVOT, **{n: q[0] for n, q in CR.cell_corners().items()})
    for n, p in want.items():
        o = D.get(n)
        if not o or (o.parent and o.parent.name) != p: die(f'{n}: parent {o and o.parent and o.parent.name}, want {p}')
    for o in D:
        if any(abs(o.matrix_parent_inverse[i][j]-(i == j)) > 1e-7 for i in range(4) for j in range(4)): die(f'{o.name}: parent-inverse is not the identity, the exporter ignores it')
    if CR.state(): bad('carrier actions are ON in the saved scene')


# ------------------------------------------------------------------ parts
def build_parts(mat):
    ctx = {}; mods = {}
    for f in FAMILIES:
        if not os.path.exists(os.path.join(HERE, f'part_{f}.py')): warn(f'part_{f}.py DOES NOT EXIST: the aircraft is built WITHOUT its {f}'); continue
        try: mods[f] = __import__('part_'+f)
        except Exception: traceback.print_exc(); warn(f'part_{f}.py does not import: built WITHOUT {f}')
    if 'gear' in mods:
        c = getattr(mods['gear'], 'cut_wells', None)                 # callable(body bmesh)
        if c is None: warn('part_gear.py has no cut_wells(): the wells are NOT cut')
        else: ctx['body_cutters'] = [c]
    if 'fuselage' in mods: ctx['body_skin'] = mods['fuselage'].skin()     # the uncut outer body: wing and fin roots are ray-cast onto it
    for f in ('fuselage', 'wing_tail', 'store', 'gear', 'hook'):
        if f not in mods: continue
        before = set(bpy.data.objects)
        try: mods[f].build(mat, ctx)
        except Exception as e:
            traceback.print_exc()
            for o in set(bpy.data.objects)-before: bpy.data.objects.remove(o, do_unlink=True)
            if f == 'fuselage' and ctx.get('body_cutters'):
                warn(f'fuselage with the gear cutters failed ({e}): rebuilt WITHOUT wells'); ctx['body_cutters'] = []; mods[f].build(mat, ctx); continue
            mods.pop(f); warn(f'part_{f}.build failed ({type(e).__name__}: {e}): built WITHOUT {f}')
    if 'body_skin' in ctx: ctx['body_skin'].free()
    return mods


def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)


def table():
    fam = {}
    for o in bpy.data.objects:
        if R.is_visual(o): fam.setdefault(next((f for f in L.BUDGET if o.name.startswith(f'mq25_{f}_')), 'OTHER'), []).append(tris(o))
    print(f'\n{"family":12}{"objects":>8}{"triangles":>11}{"budget":>9}')
    for f in list(L.BUDGET)+['OTHER']:
        t = fam.get(f, []); b = L.BUDGET.get(f, 0)
        if not t and f in ('OTHER', 'lights'): continue
        print(f'{f:12}{len(t):8}{sum(t):11}{b:9}  {"" if sum(t) <= b else "OVER BUDGET"}{"" if t else "MISSING"}')
        if sum(t) > b: warn(f'{f}: {sum(t)} triangles, budget {b}')
    print(f'{"total":12}{sum(map(len, fam.values())):8}{sum(map(sum, fam.values())):11}{sum(L.BUDGET.values()):9}')
    sh = [o for o in bpy.data.objects if o.name in (*CELLS, *OUTER_CELLS, *GEAR_CELLS, *CR.CELLS)]; n = sum(tris(o) for o in sh if o.name not in (*GEAR_CELLS, *CR.CELLS))
    print(f'collision cells {[(o.name, tris(o)) for o in sh]}')
    if n >= 200: die(f'{n} triangles in the five airframe cells (limit 200)')
    miss = [c for c in (*CELLS, *OUTER_CELLS, *GEAR_CELLS, *CR.CELLS) if c not in bpy.data.objects]
    if miss: warn(f'collision cells missing: {miss}')


def main():
    A = sys.argv[sys.argv.index('--')+1:]; out = os.path.abspath(A[A.index('--out')+1]); os.makedirs(out, exist_ok=True)
    R.clear_scene()                                                 # datablocks only: no factory reset, the ED exporter stays enabled
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200; sc.frame_set(200)      # frame 200 = every argument +1 = gear down
    mat = airframe_material(out); mods = build_parts(mat)
    if 'fuselage' not in mods or 'wing_tail' not in mods: die('no fuselage or no wing_tail: nothing to hang the lights and cells on')
    if 'gear' not in mods or 'hook' not in mods: die('no gear or no hook: R4 needs both')
    CR.actions(False); PW.fold_actions(False)      # before anything is measured: frame 200 would fold the wings and deflect the fins
    sc.frame_set(200); bpy.context.view_layer.update(); P = LP.points(); bano = LP.connectors(P); fake = LP.fake_lights(P)
    fixed = dict(Engine_1=L.ENGINE_1, REFUEL_DROGUE=L.REFUEL_DROGUE, Pylon1=L.PYLON1)
    PW.fold_actions(False)                                          # wings spread at every frame, see SAVED STATE above
    for n, p in {**bano, **fixed}.items():
        c = connector(n, p)
        if n in LP.RIDERS: LP.ride(c, LP.RIDERS[n])
    cells(mat); CR.cells(mat, shell)
    for n in GEAR_CELLS:                                            # the gear cells come without a material slot
        if n in bpy.data.objects and not bpy.data.objects[n].data.materials: bpy.data.objects[n].data.materials.append(mat)
    for o in bpy.data.objects:                                      # what the later stages and the exporter count on
        if o.type == 'MESH' and [m.name for m in o.data.materials if m] != ['TurbineBlur' if o.name.startswith('mq25_store_turbine_blur') else 'Airframe']: die(f'{o.name}: materials {[m and m.name for m in o.data.materials]}, want Airframe alone (TurbineBlur on the two discs)')
        if o.name.startswith(('mq25_hose', 'mq25_basket', 'mq25_lamp_', 'mq25_swing4')) or o.name == 'Drogue1': die(f'{o.name}: that name belongs to add_drogue.py')
    carrier_nodes(warn)
    piv, tur = (bpy.data.objects.get('mq25_store_turbine'+s) for s in ('_pivot', ''))         # amendment A6
    ad = piv and piv.animation_data
    if not (tur and piv and tur.parent == piv and ad and ad.action and ad.action.name == '448_store_turbine'): warn('store turbine (A6): mq25_store_turbine on mq25_store_turbine_pivot with action 448_store_turbine is NOT there')
    act = lambda n: (lambda o: o and o.animation_data and o.animation_data.action and o.animation_data.action.name)(bpy.data.objects.get(n))
    hub = bpy.data.objects.get('mq25_store_turbine_hub')
    if not (hub and hub.parent == piv): warn('store turbine: the hub is not on its pivot')
    lost = [f'{TURBINE_ARGS[a]}_store_turbine{n}' for n, a in TURBINE_ACTS.items() if act('mq25_store_turbine'+n) != f'{TURBINE_ARGS[a]}_store_turbine{n}']; par = lambda n: (lambda o: o and o.parent and o.parent.name)(bpy.data.objects.get('mq25_store_turbine'+n))
    if lost or [par(n) for n in ('_air', '_cold', '_unfolded', '_blur_air')] != ['mq25_store_turbine'+n for n in ('_pivot', '_air', '_air', '_unfolded')]: die(f'store turbine (R6, who shows when): actions {lost} missing or a gate hangs wrong')
    spin, spiv = (bpy.data.objects.get('mq25_store_turbine_spin'+s) for s in ('', '_pivot'))   # amendment A10: flight blades turn on argument 41
    if not (spin and spiv and spin.parent == spiv and act('mq25_store_turbine_spin') == '0_store_turbine_spin' and act('mq25_store_turbine_spin_pivot') == '41_store_turbine_spin'): warn('store turbine spin (A10): mq25_store_turbine_spin on mq25_store_turbine_spin_pivot with actions 0_store_turbine_spin / 41_store_turbine_spin is NOT there')
    v = LP.Skin(LP.BODY).V; x0, x1 = min(p.x for p in v), max(p.x for p in v); r4 = lambda p: [round(c, 4) for c in p]
    amend = dict(axes='Blender: x forward, y left, z up, meters. EDM = (x, z, -y)', missing_families=[f for f in FAMILIES if f not in mods],
                 connectors={n: dict(old=list(LP.OLD_BANO[n]), new=r4(p)) for n, p in bano.items()},
                 fake_lights={f['name']: dict(old=list(LP.OLD_FAKE[f['name']]), new=f['pos']) for f in fake},
                 tires=dict(nose=dict(dia=L.GEAR_NOSE['tire_dia'], width=L.GEAR_NOSE['tire_width'], y_offsets=[-L.GEAR_NOSE['twin_spacing']/2, L.GEAR_NOSE['twin_spacing']/2]),
                            main=dict(dia=L.GEAR_MAIN['tire_dia'], width=L.GEAR_MAIN['tire_width'], y_offsets=[0.0])),
                 added_args={'448': dict(node='ar_mq25_store_turbine_pivot', deg=360, amendment='A6'),
                             '41': dict(node='ar_mq25_store_turbine_spin_pivot', deg=4320, amendment='A10'), **carrier_args(), **surface_args(),
                             str(PW.WING_FOLD_ARG): dict(fold=True, nodes=['ar_'+p.name for p in PW.fold_pivots()], deg=PW.FOLD['deg'], vis=TURBINE_VIS['fold'], amendment='A7')},
                 **(dict(fins=fin_args()) if hasattr(PW, 'fin_pivots') else {}), turbine=TURBINE_ARGS,
                 fold=dict(arg=PW.WING_FOLD_ARG, y=round(FOLD_Y, 4), connectors=[n for n in bano if n in LP.RIDERS], fake_lights=[f['name'] for f in fake if f['name'] in LP.RIDERS], shells=[n[:6] for n in OUTER_CELLS]),
                 carrier=carrier_contract(),
                 extra_materials={'TurbineBlur': dict(max_triangles=100, texture='mq25_turbine_blur', amendment='A8')},
                 baked_hose=dict(args={'950': 'slinky', '951': 'droop', '952': 'whip'}, required='--baked-hose' in sys.argv, amendment='A9'),
                 skin_x=[round(x0, 4), round(x1, 4)], skin_length=round(x1-x0, 4), probes=dict(yz=[[y, -.004] for y in (-.30, 0, .30)], radius=.03, max_x=round(L.NOSE_X+.31, 3)))
    json.dump(amend, open(os.path.join(out, 'contract_amend.json'), 'w'), indent=1)
    txt = json.dumps(fake, indent=1)+'\n'; kept = os.path.join(HERE, 'lights_mq25_r.json')
    open(os.path.join(out, 'lights_mq25_r.json'), 'w').write(txt)
    if '--write-lights' in A: open(kept, 'w').write(txt)
    old = {f['name']: f['pos'] for f in json.load(open(kept))} if os.path.exists(kept) else {}
    if any(max(abs(a-b) for a, b in zip(old.get(f['name'], (9, 9, 9)), f['pos'])) > .001 for f in fake): warn('lights_mq25_r.json beside the script does not fit this skin: use DIR/lights_mq25_r.json, or run with --write-lights')
    for n, p in {**bano, **fixed}.items(): print(f'connector {n:14} {tuple(round(c, 3) for c in p)}' + (f'   was {LP.OLD_BANO[n]}' if n in bano else '   fixed'))
    CR.actions(True); PW.fold_actions(True); T = CR.write_keys(os.path.join(out, 'anim_keys.json')); CR.actions(False); PW.fold_actions(False); sc.frame_set(200)
    print(f'anim_keys.json: {len(T)} moving nodes, {sum(len(t["keys"]) > 2 for t in T)} with more than two keys, {sum(len(t["keys"]) for t in T)} keys')
    print('skin X %.3f .. %.3f, length %.3f' % (x0, x1, x1-x0)); table()
    for p, sg in zip(PW.fold_pivots(), (1, -1)):                    # folded by hand once: the check must hold there too
        p.rotation_euler = (0, sg*math.radians(PW.FOLD['deg']), 0)
    bpy.context.view_layer.update(); bad = [r for r in R.check_scene(raises=False) if r['errors']]
    if bad and '--force' not in A: die('folded: '+str([(r['name'], r['errors']) for r in bad]))
    PW.fold_actions(False); print('folded: check_scene', len(bad), 'failing; now spread:')
    try: R.check_scene()
    except R.RlibError as e:
        if '--force' not in A: die(str(e))
        warn('SAVED WITH ERRORS (--force): '+str(e))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'mq25.blend'), relative_remap=True)
    print(f'\nBUILD {"with " + str(len(WARN)) + " WARNING(S):" if WARN else "clean"}', *WARN, sep='\n  '); sys.stdout.flush()


if __name__ == '__main__':
    try: main()
    except Exception as e: traceback.print_exc(); die(repr(e))
