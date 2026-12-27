# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""R5: the hook bay in the ASSEMBLED aircraft.  blender -b DIR/mq25.blend -P check_hook_r5.py       (final blend; nothing is saved)
part_hook.check() on the built aircraft with only the hook's actions on (gear up at 0, down at 1, legs parked, wings spread): rays from below through every gap of the closed
doors, nothing outside the skin, argument 25 every 0.02: arm, shoe, doors, seals against body, bay, blades, nozzle, fins, gear, store and each other; reach; strike.
Then the same sweep against the gear with the gear DOWN and the struts at 0 / parked / 1. Exit 1 on a failure."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, carrier_r as CR, part_hook as PH, part_wing_tail as PW


def main():
    CR.actions(False); PW.fold_actions(False); PH.animate(True); bad = PH.check(); PH.animate(False); CR.actions(True); P = CR.Poser(); D = bpy.data.objects
    mine = [o for o in D if o.type == 'MESH' and o.name.startswith('mq25_hook_') and o.parent]; gear = [o for o in D if o.type == 'MESH' and o.name.startswith('mq25_gear_')]; least = (9, ''); hit = []
    for s in (0., CR.PARKED[4], 1.):
        P({**CR.PARKED, 1: s, 4: s, 6: s}); G = [(o.name, PH.tree(o)) for o in gear]
        for i in range(0, 101, 5):
            P({**CR.PARKED, 1: s, 4: s, 6: s, 25: i/100})
            for o in mine:
                t = PH.tree(o); v = PH.samples(o, .1)
                for n, g in G:
                    if t.overlap(g): hit.append((o.name, n, s, i/100))
                    least = min(least, (min(g.find_nearest(p)[3] for p in v), f'{o.name} / {n}'))
    bad += bool(hit); print(f'{"FAIL" if hit else "PASS"} gear down, struts 0 / parked / 1: hook and doors to the gear least {least[0]:.2f} m ({least[1]}) {hit[:4]}'); print('HOOK BAY', f'FAILED {bad}' if bad else 'ok'); sys.stdout.flush(); os._exit(bool(bad))


if __name__ == '__main__':
    try: main()
    except BaseException: import traceback; traceback.print_exc(); print('HOOK BAY FAILED: the check did not run to its end'); sys.stdout.flush(); os._exit(1)      # Blender would leave with 0
