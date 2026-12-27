# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Wing and tail part, chosen by round (2026-12-23). Every module of the chain says `import part_wing_tail` and gets the right one:
  part_wing_tail_r5.py   the R5 file byte for byte, nothing moves but the fold = R6 (release candidate). The R6 push sends it to the PC under this file's name.
  part_wing_tail_cs.py   the moving surfaces of wing and tail (with layout_cs.py, part_tail_cs.py) = R8 (R7 only from snap_r7/: its fins had a roll input)
Which: with an aircraft in the scene, what that aircraft has. In an empty scene (the build): environment variable MQ25_ROUND = R6 or R8, else R6."""
import sys, os
import bpy


def _choose():
    D = bpy.data.objects
    if 'mq25_wing_tail_outerL' in D: return 'part_wing_tail_cs' if 'mq25_wing_tail_flap_in_L' in D or 'mq25_wing_tail_rudder_L' in D else 'part_wing_tail_r5'
    r = os.environ.get('MQ25_ROUND') or 'R6'
    if r not in ('R6', 'R8'): raise RuntimeError(f'part_wing_tail: round {r!r}, want R6 or R8 (R7: snap_r7/)')
    return dict(R6='part_wing_tail_r5', R8='part_wing_tail_cs')[r]


_name = _choose(); print('WING PART', _name, flush=True); sys.modules[__name__] = __import__(_name)
