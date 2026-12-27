# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""R6 / R7: the moving surfaces, the launch bar and the closed gaps in the ASSEMBLED aircraft.  blender -b DIR/mq25.blend -P check_r6.py [-- --old out_r5/mq25.blend]   (final blend; nothing is saved)
A  part_wing_tail.check_surfaces(): flap, aileron, spoiler sweeps, light through hinge gaps and end slits, the folded panels with their surfaces against everything
B  tail_check.main(): nodes, senses, root gap light test, fins against everything over their range
C  on deck, wings folded and folding: rudder -1 / 0 / +1 with elevator -0.3 / 0 / +0.3, aileron -1 / 0 / +1 and both at full (45 degrees in all), every moving surface of wing and tail against everything that is not its own chain
D  launch bar at the poses the game uses: 85 = 0.73 / 0.80 / 1.0 with the nose strut at 0.667 and 1.0
Exit 1 on a failure. check_hook_r5.py covers the hook."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V
import carrier_r as CR, part_hook as PH, part_wing_tail as PW, layout as L, rlib as R


MOVE = hasattr(PW, 'fin_pivots')         # R7; an R6 aircraft has no moving surfaces: A and B are then left out, C is the plain fold


def deck(say):
    D = bpy.data.objects; CR.actions(True); PW.fold_actions(True); P = CR.Poser(); vis = [o for o in D if R.is_visual(o)]
    wing = [o for o in vis if o.name.startswith(('mq25_wing_tail_outer', 'mq25_wing_tail_flaperon', 'mq25_wing_tail_spoiler')) or o.name.startswith('mq25_lights_') and ('nav_red' in o.name or 'nav_green' in o.name or 'slime_tip' in o.name)]
    fins = [D['mq25_wing_tail_fin'+s] for s in 'LR']+[o for o in vis if 'slime_fin' in o.name]; rest = [o for o in vis if o not in wing+fins and not o.name.startswith(('mq25_wing_tail_wing', 'mq25_wing_tail_finroot'))]
    least = {}; hits = []; n = 0; PK = CR.PARKED
    for f in (0, .1, .2, .35, .5, .65, .8, .9, 1.):
        P({**PK, 8: f}); T0 = [(o.name, PH.tree(o)) for o in rest]
        for r in (-1, 0, 1) if MOVE else (0,):
            for e, a in ((-.3, 0), (0, 0), (.3, 0), (0, -1), (0, 1), (.3, 1), (-.3, -1), (1, 1), (-1, -1)) if MOVE else ((0, 0),):
                n += 1; P({**PK, 8: f, 15: e, 16: e, 17: r, 18: r, 11: a, 12: -a}); F = [(o.name, PH.tree(o), PH.samples(o, .12)) for o in fins if 'lights' not in o.name]; W = [(o.name, PH.tree(o)) for o in wing]
                for nm, t, pts in F:
                    for m, u in [*W, *T0]:
                        if 'slime_fin' in m or 'slime_fin' in nm: continue
                        if not MOVE and m == 'mq25_fuselage_body': continue      # a fixed fin runs into the body by design
                        if t.overlap(u): hits.append((nm, m, f, r, e, a))
                    d = min((min(u.find_nearest(p)[3] for p in pts[::3]), m) for m, u in W); least['fin to folding wing'] = min(least.get('fin to folding wing', (9,)), (*d, f, r, e, a))
                if r == 0 and e == 0:
                    for nm, u in W:
                        if 'flaperon' not in nm: continue
                        for m, t in T0:
                            if u.overlap(t): hits.append((nm, m, f, r, e, a))
    say(not hits, f'C folding on deck, {n} poses: fins and wing panels against everything: {len(hits)} contacts {hits[:3]}; ' + '; '.join(f'{k} least {v[0]:.3f} m ({v[1]}) at fold {v[2]}, rudder {v[3]}, elevator {v[4]}, aileron {v[5]}' for k, v in least.items()))
    # D
    bar = [D['mq25_gear_launchbar'], D['mq25_gear_launchbar_band_dark']]; other = [o for o in vis if o not in bar and not o.name.startswith(('mq25_gear_strutN', 'mq25_gear_chromeN')) and o.name.startswith(('mq25_gear', 'mq25_fuselage'))]
    for s in (L.GEAR_PARKED['nose'], 1.0):
        for v in (.73, .80, 1.0):
            P({**PK, 1: s, 85: v}); T = [(o.name, PH.tree(o)) for o in other]; g = min(p.z for p in PH.verts(D['mq25_gear_tireN_dark'])); z = min(p.z for o in bar for p in PH.verts(o))-g; tip = D['launch_bar_point'].matrix_world.translation
            hit = [n for o in bar for n, t in T if PH.tree(o).overlap(t)]; d = min((min(t.find_nearest(p)[3] for o in bar for p in PH.samples(o, .06)), n) for n, t in T)
            say(not hit and z > .03, f'D bar {v:.2f}, nose strut {s:.3f}: T-head center {tip.z-g:.3f} m over the deck, lowest metal {z:.3f}, {tip.x-L.GEAR_NOSE["X"]:.3f} m ahead of the wheel contact; nearest part {d[0]*1000:.0f} mm ({d[1]}) {hit or ""}')
    P.restore()


def main():
    bad = []
    def say(ok, t): print(('PASS ' if ok else 'FAIL ')+t, flush=True); bad.append(t[:60]) if not ok else None
    CR.actions(False); PW.fold_actions(False)
    if hasattr(PW, 'check_surfaces'): b = PW.check_surfaces(); say(not b, f'A wing surfaces: {b or "no contact, no light"}')
    deck(say); CR.actions(False); PW.fold_actions(False)
    if not MOVE: print('R6 SURFACES', f'FAILED {bad}' if bad else 'ok (no moving surfaces in this model)'); sys.stdout.flush(); os._exit(bool(bad))
    import tail_check; ex, os._exit = os._exit, lambda c: (_ for _ in ()).throw(RuntimeError(f'tail_check exit {c}'))      # it leaves the process itself on a failure
    try: tail_check.main(); say(not tail_check.BAD, 'B tail_check')
    except RuntimeError as e: say(False, f'B {e}: {tail_check.BAD}')
    finally: os._exit = ex
    print('R6 SURFACES', f'FAILED {bad}' if bad else 'ok'); sys.stdout.flush(); os._exit(bool(bad))


if __name__ == '__main__':
    try: main()
    except BaseException: import traceback; traceback.print_exc(); print('R6 SURFACES FAILED: the check did not run to its end'); sys.stdout.flush(); os._exit(1)
