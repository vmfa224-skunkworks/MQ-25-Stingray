# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel: layout.py plus the numbers of the wing control surfaces (stages 1 and 3 of SCOPE-CONTROL-SURFACES.md). `import layout_cs as L` gives both.
Read from photos, +-0.3 m along the span and +-0.05 of the chord. |y| in meters, chord 0 = leading edge."""
from layout import *

HINGE_CHORD = 0.80                          # supersedes layout.HINGE_CHORD (0.73)
FLAPERON_IN, FLAPERON_OUT = (5.10, 7.60), (7.60, 10.20)     # supersede FLAP_IN (removed), FLAP_OUT, AILERON; all outboard of the fold
FLAP_DEG, AILERON_DEG = 30.0, 20.0          # argument 1: both panels down; outer panel up (added to the flap angle)
SPOILERS = ((5.10, 7.60), (7.60, 10.00))    # one bay, two panels per side
SPOILER_CHORD = (0.50, 0.70)                # hinge line at the front edge, rear edge
SPOILER_DEG = 60.0
ARG_FLAP = dict(R=9, L=10); ARG_AILERON = dict(R=11, L=12); ARG_BRAKE = 21       # flaps 0 up .. 1 down; aileron +1 = trailing edge UP; brake 0 flush .. 1 open
BUDGET_WING_TAIL_CS = 23500                 # whole family with moving fins; at R6 this goes into layout.BUDGET['wing_tail']
