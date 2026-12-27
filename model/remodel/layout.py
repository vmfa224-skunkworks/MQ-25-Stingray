# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 remodel: the ONE file of shared numbers (orchestrator, 2026-12-22). Pure Python, no bpy: importable anywhere.

Model axes (Blender): +X forward, +Y LEFT, +Z up, meters. Reference-sheet axes (ref/REFERENCE.md): x aft of the nose apex,
z up from the nose apex. Datum chosen here:   X = 7.75 - x_ref      Z = z_ref      (nose apex at (7.75, 0, 0))
The photo fit put the static ground 1.57 m below the apex; the mod's ground is fixed at Z = -1.46 (CONTRACT C42-C45), so
the aircraft sits 0.11 m lower on its gear than the fit (inside the fit's +-0.2 m). Do not "correct" this.

Rules: FIXED = from CONTRACT.md, never change. REAL = measured/published (ref/REFERENCE.md), change only through the
orchestrator. A part builder imports this file and never re-types one of these numbers.
"""
from bisect import bisect_right

# ------------------------------------------------------------------ frame
NOSE_X, TAIL_X = 7.75, -7.75          # FIXED length 15.5 (C04). Aftmost skin = nozzle lip. Nose probes may stick 0.30 ahead.
GROUND_Z = -1.46                      # FIXED (C42-C45): wheel bottoms, nothing lower with gear down
HALF_SPAN = 11.45                     # FIXED (C05): wingtip skin at y = +-11.45
TOP_Z_MAX = 1.56                      # C06: height 3.0 +-0.10 -> no skin above Z 1.64; antennas may reach 1.64


def X(x_ref):
    """reference x (aft of nose apex) -> model X"""
    return NOSE_X - x_ref


def _interp(table, x):
    xs = [p[0] for p in table]
    if x <= xs[0]: return table[0][1]
    if x >= xs[-1]: return table[-1][1]
    i = bisect_right(xs, x)
    (x0, v0), (x1, v1) = table[i - 1], table[i]
    return v0 + (v1 - v0) * (x - x0) / (x1 - x0)


# ------------------------------------------------------------------ fuselage (REAL; x_ref stations, +-0.15 m, z +-0.2 m)
# Control values, NOT the final loft: fit smooth curves through them (they came from photos, they are not fair curves).
CHINE_HALF_WIDTH = [(0, 0), (0.5, 0.40), (1, 0.65), (2, 1.00), (3, 1.25), (4, 1.45), (5, 1.70), (6, 1.85), (7.5, 2.05),
                    (9.5, 2.10), (11, 2.00), (12.5, 1.80), (14, 1.45), (15.2, 1.05), (15.5, 0.95)]
TOP_Z = [(0, 0), (0.4, .11), (1.0, .35), (1.7, .59), (2.5, .77), (3.6, .95), (4.5, 1.11), (5.5, 1.24), (6.8, 1.34),
         (9.4, 1.50), (10.7, 1.51), (11.9, 1.50), (12.9, 1.43), (13.6, 1.32), (14.6, 1.00), (15.3, .71), (15.5, .64)]
BELLY_Z = [(0, 0), (0.4, -.14), (1.0, -.29), (1.7, -.42), (2.5, -.46), (3.6, -.48), (4.5, -.47), (5.5, -.46), (6.8, -.44),
           (9.4, -.50), (10.7, -.54), (11.9, -.60), (12.9, -.50), (13.6, -.38), (14.6, -.09), (15.3, .03), (15.5, .05)]
CHINE_Z = [(0, 0), (0.4, -.02), (1.0, .00), (1.7, .03), (2.5, .06), (3.6, .10), (4.5, .14), (5.5, .18), (6.8, .22),
           (9.4, .27), (10.7, .29), (11.9, .29), (12.9, .28), (13.6, .27), (14.6, .28), (15.3, .31), (15.5, .32)]
# (the last belly/top values were lowered 0.10 against the sheet so the fixed nozzle point lies inside the nozzle: see NOZZLE)


def body(x_ref):
    """(chine half-width, top z, belly z, chine z) of the photo fit at a reference station"""
    return (_interp(CHINE_HALF_WIDTH, x_ref), _interp(TOP_Z, x_ref), _interp(BELLY_Z, x_ref), _interp(CHINE_Z, x_ref))


BELLY_FLAT_HALF_WIDTH = 0.60          # REAL: flat keel about 1.2 m wide between two sloped facets (20-25 deg), from x_ref 4 aft
NOSE_PROBES = dict(count=3, length=0.30, x_ref=0.0)          # REAL, thin (r 0.012), orange nose cap to x_ref 1.1 is paint
NOSE_SLOT = dict(x_ref=1.8, width=0.55)                      # REAL small flush intake on the upper nose
TURRET = dict(x_ref=1.5, dia=0.37, z=-0.50)                  # REAL belly sensor ball (centerline)

# dorsal inlet (REAL, med confidence): a trough sunk into the crown, shallow rounded start, deepening aft to a wide
# rounded-rectangle mouth under a thin lip; thin raised frame around it; dark duct behind the lip
INLET = dict(x_start=5.7, x_surround=4.8, x_lip=8.15, width=1.20, depth_at_lip=0.45, frame=0.04)

# nozzle (FIXED point + REAL shape). Engine_1 / Lua nozzle = (-7.62, 0, 0.12) must lie INSIDE the opening, so the opening
# spans Z 0.05..0.62 (sheet: 0.15..0.73, +-0.2). Flat slot, dark inside, top edge slightly forward of the bottom edge.
NOZZLE = dict(point=(-7.62, 0.0, 0.12), lip_X=TAIL_X, z0=0.05, z1=0.62, width=1.15, recess=0.9)
# AS BUILT (part_fuselage.py, NOTES-fuselage.md, accepted 22:06): the opening is a trapezoid nearly the full tail width
# (about 1.8 m at the chine, 1.2 m at the top); the nose is a flat chisel edge 0.80 m wide with the three probes at
# y 0 and +-0.30; the crown runs 0.03..0.12 m below TOP_Z aft of x_ref 6.8. The body skin itself = part_fuselage.skin().

# ------------------------------------------------------------------ wing (REAL planform; FIXED tip y)
WING_ROOT = dict(y=2.25, le_X=X(7.70), chord=2.05, z=0.35, tc=0.14)     # where the wing leaves the body, on the chine line
WING_TIP = dict(y=HALF_SPAN, le_X=X(8.85), chord=0.85, tc=0.10)         # square, streamwise tip, no winglet
WING_DIHEDRAL_DEG = 4.5               # REAL: 3-4 static, 5 in flight; receivers see it flying
WING_TIP['z'] = WING_ROOT['z'] + (WING_TIP['y'] - WING_ROOT['y']) * 0.0787
WING_BURY_Y = 1.55                    # the wing solid (root fairing) runs inboard to here, inside the body
FOLD = dict(y0=4.20, y1=4.50)         # REAL hinge fairing ("knuckle") bulging above and a little ahead of the LE. NO fold animation
HINGE_CHORD = 0.73                    # REAL (low confidence): flap / aileron hinge line
FLAP_IN = (2.45, 4.15)                # y ranges; REAL estimates +-0.5
FLAP_OUT = (4.60, 7.80)
AILERON = (7.80, 11.00)
# no spoilers visible in any picture: none cut in (panel lines only, in the texture)


def wing_at(y):
    """(le_X, chord, chord-plane z, t/c) on the straight-tapered wing at |y| between root and tip"""
    t = (abs(y) - WING_ROOT['y']) / (WING_TIP['y'] - WING_ROOT['y'])
    f = lambda k: WING_ROOT[k] + (WING_TIP[k] - WING_ROOT[k]) * t
    return f('le_X'), f('chord'), f('z'), f('tc')


# ------------------------------------------------------------------ V-tail (REAL): two flat panels, 18 deg above horizontal
FIN_ROOT_LE = (X(13.6), 1.70, 0.30)   # model (X, |y|, Z); root lies on the tapering aft body side at chine height
# AS BUILT body: at Z 0.41 the skin is at |y| 1.44 (x_ref 13.6) and 1.01 (x_ref 15.0): the fin solid must run INBOARD of
# these root points to bury (>= 30 mm inside the skin all along the root).
FIN_ROOT_TE = (X(15.0), 1.05, 0.41)
FIN_TIP_LE = (X(13.8), 4.70, 1.45)    # square tip, constant-chord look, almost no sweep
FIN_TIP_TE = (X(15.15), 4.70, 1.45)
FIN_TC = 0.09
RUDDERVATOR_CHORD = 0.30              # rear 30 % of the chord, nearly full span

# ------------------------------------------------------------------ landing gear (FIXED contact points; REAL wheel sizes)
# CONTRACT: wheel BOTTOMS at Z = -1.46 under these X / y. The Lua's wheel diameters (0.42 / 0.60) are smaller than the
# real tires; the orchestrator's amendment A2 uses the real sizes and keeps the bottoms and the X / y.
GEAR_NOSE = dict(X=4.65, y=0.0, tire_dia=0.60, tire_width=0.17, twin_spacing=0.42, arg=0)
GEAR_MAIN = dict(X=-0.94, y=1.48, tire_dia=0.80, tire_width=0.26, arg_left=5, arg_right=3)
for _g in (GEAR_NOSE, GEAR_MAIN): _g['axle_Z'] = GROUND_Z + _g['tire_dia'] / 2
# The real aircraft: nose axle at X 5.20, mains at X -1.75, y +-1.85 (out at the body/wing-root junction). Ours are the
# mod's numbers: the mains come out of the belly facets inboard of the chine. Sense: arg = 1 gear DOWN, 0 UP (C21-C23).

# ------------------------------------------------------------------ refueling store (FIXED axis and exit; REAL size)
STORE = dict(y=3.50, z=-0.84, lip_X=-1.80, lip_r=0.270, cup_mouth_r=0.226, cup_bottom_X=-1.55, cup_r=0.214,   # C46-C47
             length=5.16, max_dia=0.787)                                                                        # Cobham 31-301
STORE['nose_X'] = STORE['lip_X'] + STORE['length']
# The real store hangs at y 2.8, 1.45 m further aft and 0.24 m higher. The hose rig and the Lua refueling point depend on
# the mod's numbers, so they stay; the pylon reaches forward and down from the wing to the store's lugs.
PYLON1 = (0.20, 3.50, -0.54)          # FIXED connector Pylon1 (C15): keep it at this point (it is not on the new store top)
REFUEL_DROGUE = (-1.80, 3.50, -0.84)  # FIXED connector (C14) = store exit
HOSE_LINE_CLEAR = 0.40                # C49: no airframe vertex within 0.40 m of the line from the lip to (-16.0, 3.5, -1.75)

# ------------------------------------------------------------------ other fixed connectors
ENGINE_1 = NOZZLE['point']            # FIXED (C13, C19)
# Light connectors BANO_1..5 and the fake lights FOLLOW THE NEW SKIN (amendment A1): the assembly stage places them.
# Old positions for the record: BANO_1/2 (-0.53, +-11.45, 0.09), BANO_3 (-7.62, 0, 0.36), BANO_4 (-0.50, 0, -0.66),
# BANO_5 (-2.00, 0, 0.67). Keep the X of BANO_4 (-0.50) and BANO_5 (-2.00); only Z moves to the skin.

# ------------------------------------------------------------------ triangle budget (visual, airframe only; hose rig excluded)
BUDGET = dict(fuselage=28000, wing_tail=23500, gear=20500, store=9500, lights=1400, hook=2800)   # R4: gear +2,400 (launch bar, strut/steer nodes), hook new; R5: hook 1,500 -> 2,800 (bay walls and two doors); R6: wing_tail 20,000 -> 23,500 (moving fins and wing surfaces)   # about 76,000

if __name__ == '__main__':
    for xr in (0, 1, 2.3, 4.7, 7, 9.3, 11.7, 14, 15.5):
        print('x_ref %5.2f  X %6.2f  half-width %.2f  top %.2f  belly %.2f  chine %.2f' % ((xr, X(xr)) + body(xr)))
    print('wing tip', wing_at(HALF_SPAN), 'store nose X', STORE['nose_X'], 'axles', GEAR_NOSE['axle_Z'], GEAR_MAIN['axle_Z'])


# ---- AS BUILT, fuselage second pass (2026-12-22 ~23:25, after the owner's "does it really have that banana shape?") ----
# Measured against 67 more photos (ref/DATUM.md): outline and level line were right; the tail and the section were not.
# These supersede the NOZZLE dict's z0/z1/width and the earlier AS BUILT nozzle/crown comments above.
#   Nozzle slot: Z 0.29 .. 0.61, half-width 0.83 (floor) / 0.69 (top), X -7.75 bottom edge / -7.63 top edge, 1.0 m deep.
#   The mod's exhaust point NOZZLE['point'] = (-7.62, 0, 0.12) and connector Engine_1 are UNCHANGED and now lie BELOW the
#   lower lip, outside the skin (orchestrator decision; kept disagreement, real center is about Z 0.42).
#   Crown at x_ref 8 / 10 / 12 / 13 / 14 / 15 / 15.5 : 1.38 / 1.44 / 1.42 / 1.35 / 1.18 / 0.86 / 0.64
#   Belly at the same stations                      : -0.46 / -0.48 / -0.53 / -0.51 / -0.32 / +0.04 / +0.26
#   Chine Z at x_ref 13.6 / 15 / 15.5 : 0.28 / 0.29 / 0.30 ; half-width there : 1.55 / 1.14 / 0.97
#   Body |y| at the fin root (Z 0.41): 1.33 at X -5.85, 1.20 at X -6.35, 0.95 at X -7.25
#   Body |y| at the wing root (Z 0.30): 1.93 at X 0.8, 2.08 at X -0.8
#   Section: crowned center deck, tight shoulder crease, flat side facet, narrow chine flare (side decals must sit on
#   the flat facet: see NOTES-fuselage.md "For the paint stage").
#   Inlet mouth: trapezoid, half-width 0.33 front / 0.61 near the lip. Duct |y| <= 0.52.
#   Gear budget raised 18,000 -> 18,100: the doors are cut from the new skin and came out at 18,016.

# R2 (2026-12-23 00:30, owner: "no lets keep working on it"): lights budget 1,000 -> 1,400 so the nav / strobe lenses can be
# rounder (outside review: lenses look polygonal close up). R2 scope: astra_review/TRIAGE.md rows marked R2.

# R3 (2026-12-23 ~02:50): store budget 9,000 -> 9,500 for a second turbine blade set that spins on argument 41 in flight.
# Evidence (hose job, server trace, the Linux box (hose project)/mp-probe/runs/argtrace-air.txt): on our AI type argument 41 =
# frac(0.2 x mission time + 0.004), a 5.000 s sawtooth, same on every aircraft; 448 is never driven. Not yet seen on a
# client or on the ground.


# ---------------------------------------------------------------------------------------------------------------------
# R4 CARRIER ROUND (orchestrator, 2026-12-23; owner: "I want you to enhance the mq25 with what is required")
# New draw arguments, game conventions (SCOPE-CARRIER.md section B):
#   1 / 4 / 6   nose / RIGHT main / LEFT main strut compression, 0 = fully extended (in the air) .. 1 = fully compressed.
#               Measured on our type (run 5): parked value = normal_weight_stroke / reversal_stroke (0.06 / 0.15 = 0.40).
#   2           nose wheel steering, -1 .. 1 = -max .. +max angle, max = atan(tand_gear_max)
#   101 / 102 / 103   wheel rotation (nose / mains), one turn over 0 .. 1
#   25          arresting hook, 0 = stowed, 1 = down
#   85          launch bar, 0 = stowed, 1 = fully down, LAUNCH_BAR_CONNECTED = in the catapult shuttle
# Workers: put your AS BUILT numbers below this block, in your own named block. The Lua patch reads them from here.
ARG_STRUT = dict(nose=1, right=4, left=6); ARG_STEER = 2; ARG_WHEEL = dict(nose=101, right=102, left=103)
ARG_HOOK = 25; ARG_LAUNCH_BAR = 85; LAUNCH_BAR_CONNECTED = 0.80
TAND_GEAR_MAX = 3.73          # 75 deg nose wheel, as the stock carrier aircraft and the community C-2A

# ---- AS BUILT, hook (part_hook.py, R6, 2026-12-23: in a bay with doors since R5; R6 = hangs less low, owner: "way below the gear") ---- details NOTES-hook.md
#   all on argument 25: right doors open 0 .. 0.12, left doors 0.03 .. 0.15, arm 0.10 .. 1 (59 deg; R5: 76), doors stay open. Closed = nothing below the skin.
#   hook_point under the main wheels' ground plane at pitch -2 / 0 / +1.5 / +3.7 / +6 / +8.5, struts EXTENDED (approach and first touch):
#   -0.055 / 0.143 / 0.292 / 0.508 / 0.733 / 0.975 m; parked: 0.185 / 0.383 / 0.532 / 0.748 / 0.972 / 1.213. strike_deg = the body itself there, struts parked.
HOOK = dict(joint=(-5.150, 0.0, -0.4157), point_stowed=(-7.1248, 0.0, 0.0989), point_down=(-6.6083, 0.0, -1.8434), swing_deg=59.0, length=2.041, strike_deg=12.05,
            doors_by=.15, arm_from=.10, door_lag=.03, door_deg=108.0,
            bay=dict(x0=-5.045, x_split=-5.950, x1=-7.270, half_width=.170, ceiling=[(-5.045, -.363), (-7.160, .235), (-7.270, .235)]),     # ceiling (X, Z)
            hinges=dict(aft=[(-5.963, .170, -.431), (-7.280, .170, .018)], front=[(-5.052, .170, -.544), (-5.951, .170, -.422)]))               # left; right = -y


# ---- AS BUILT, gear (part_gear.py, R4; NOTES-gear.md) -----------------------------------------------------------------
# Strokes in meters of VERTICAL wheel travel (the main legs lean 7 deg; part_gear lengthens their slide to match). Modeled pose = PARKED.
# Game convention (measured by the Lua worker): nose_gear_pos / main_gear_pos = wheel bottom with the strut fully extended = -(1.46 + normal).
# Steering: +1 = nose wheel to the LEFT (measured in ED's F/A-18C, MQ-9, KC-135, KC-130 models). 102 = right, 103 = left (same F/A-18C, MQ-9).
GEAR_STROKES = dict(nose=dict(reversal=.30, normal=.20), main=dict(reversal=.36, normal=.24))
GEAR_PARKED = {k: v['normal']/v['reversal'] for k, v in GEAR_STROKES.items()}      # draw argument value of the parked aircraft: 0.667 on both
GEAR_WHEEL_Z = {k: dict(extended=GROUND_Z-v['normal'], parked=GROUND_Z, compressed=GROUND_Z+v['reversal']-v['normal']) for k, v in GEAR_STROKES.items()}
#   leg    reversal  normal  parked arg   wheel bottom Z at 0 / parked / 1
#   nose   0.30      0.20    0.6667       -1.66 / -1.46 / -1.36
#   main   0.36      0.24    0.6667       -1.70 / -1.46 / -1.34
WHEEL_DIAMETER = dict(nose=GEAR_NOSE['tire_dia'], main=GEAR_MAIN['tire_dia'])      # outer tire diameters as built: 0.60 / 0.80
# Launch bar at the parked strut, model axes: hinge pin, bar length pin to T-head center, angle above horizontal at argument 85 = 0,
# height of the T-head center over the ground at LAUNCH_BAR_CONNECTED. Holdback fitting: (X, y, Z) at the parked strut.
# R6 (owner's video 2026-12-23: the T-head hovered 0.14 m over the shuttle): the head now follows a curve, not a straight turn. `heights` = T-head center
# over the wheel bottom at argument 85. The game holds 1.0 (bar down), 0.80 (connected), then 0.72 .. 0.745 with the strut compressed (server run 12);
# the shuttle's top is about 0.12 m over the deck, its front edge about 0.72 m ahead of the nose wheel contact point.
LAUNCH_BAR = dict(pin=(GEAR_NOSE['X']+.150, 0.0, -.80), length=.755, up=14.5, connected_height=.120, heights={.70: .138, .80: .120, 1.0: .090})
LAUNCH_BAR_HOLD = .729        # measured, not a setting: argument 85 on the catapult, strut argument 1 = 1.0, pitch -1.03 deg
HOLDBACK = (GEAR_NOSE['X']-.240, 0.0, -1.170)
