<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# NOTES hook: arresting hook in a belly bay with doors (R5, "Fix it"; R6 hangs less low, 2026-12-23)

`part_hook.py`: 12 meshes, 2,560 triangles, 5 moving nodes, all on argument 25. Numbers: `layout.HOOK`. The bay is cut by `part_hook.cut_bay`, which `part_fuselage.build` always calls after
the gear wells (body 23,218 triangles with it). `--check` runs alone; on the built aircraft: open DIR/mq25.blend, `part_hook.animate(True)`, `part_hook.check()`.

| Object | What |
|---|---|
| `mq25_hook_arm`, `mq25_hook_shoe` | the R4 stout straight arm and broad toe (toe 140 mm wide, was 150), on `mq25_hook_pivot`, action `25_hook` |
| `mq25_hook_door_FL / _FR` | front pair, X -5.045 .. -5.950; nodes `mq25_hook_doorpivot_*`, actions `25_hook_door_*`, static parents `*_frame` carry the hinge direction |
| `mq25_hook_door_L / _R` | aft pair, X -5.950 .. -7.270 |
| `mq25_hook_bay` | fixed: fork, pin, wall frames, ceiling beams. The bay's walls and ceiling themselves belong to `mq25_fuselage_body` |
| `mq25_hook_seal*_dark` | FL, L (lengthwise seam) and XL, XR (cross seam) on the doors; B = fixed ledge round the opening |

**Four doors, not two.** The belly bends 17 deg along the bay; one straight hinge line would stand about 0.1 m off the skin and swing the door ends into the shoe. The real one also has a short
front pair and a long aft pair (`ref/web2/pax_adn_tail.webp`). The lengthwise seam is 8 mm wide (gear 4): the door ends swing inward before they drop.

| Argument 25 | 0 | .03 | .10 | .12 | .15 | 1 |
|---|---|---|---|---|---|---|
| right doors, deg | 0 | 27 | 90 | 108 | 108 | 108 |
| left doors (carry the seam seals), deg | 0 | 0 | 63 | 81 | 108 | 108 |
| arm, deg | 0 | 0 | 0 | 1.3 | 3.3 | 59 |

Bay 2.225 m long, 0.340 wide; depth 0.159 front, 0.300 at X -6.2, 0.237 at the shoe, 0.185 aft. Least wall 55 mm (to the nozzle floor, X -7.21), 61 mm to the nozzle liner, 0.69 m to the fins.
Photo estimate of the real bay: X -5.35 .. -7.35, +-0.2 m; ours starts 0.3 m further forward because the arm is longer (2.03 m) for the reach. Arm length, sections, toe, door angle: chosen, not measured.

## R6: why the hook comes down only 59 deg
Owner, watching R5 on a ship approach: "hook hangs down too low like its way below the gear". R5's 76 deg was sized for a nose-down approach. Measured on our type (server): +3.6 .. +3.9 deg in the
groove with struts extended, +8.5 at the touch; the hook is down for the whole pattern. `DOWN_DEG` 76 -> 59: `hook_point` down (-6.608, 0, -1.843), was (-6.127, 0, -2.207); 44.4 deg below level, was 61.4.
Stowed hook, bay, doors and timing unchanged. Limits in `REACH`: 0.45 .. 0.55 m at +3.7, at least 0.25 at +1.5, struts extended. Cost: no reach left when flown nose down (-2 deg: 55 mm ABOVE the wheels).
Also fixed: slivers at door corners where a body skin edge grazes the corner (`_clean_corners`), seen at the front outboard corner of the left aft door.

## Reach, strike, doors
`hook_point` under the main wheels' ground plane, m (extended = approach and first touch):

| Pitch, deg | -2 | 0 | +1.5 | +3.7 | +6 | +8.5 |
|---|---|---|---|---|---|---|
| extended | -0.055 | 0.143 | 0.292 | 0.508 | 0.733 | 0.975 |
| parked | 0.185 | 0.383 | 0.532 | 0.748 | 0.972 | 1.213 |

Strike stowed, main struts extended / parked / compressed: body skin and closed doors 14.7 / 12.0 / 10.7 deg. First to touch are belly blades, not the hook: 13.6 / 11.0 / 8.9.
Open doors, lowest edge over the ground: 0.75 m parked level, 0.16 parked at 8 deg, 0.197 at +6 with struts fully compressed, 0.040 at +8 compressed.

## Paint
Bay walls, ceiling, `mq25_hook_bay`, door insides, arm: white. Door outsides: belly skin. Shoe: bare dark steel. Gaps dark as at the gear doors. No bands on the arm (no photo shows any).
Stencil "DANGER ARRESTING HOOK" with a down arrow at x_ref 14.8, both lower sides (dvids_9641126, pax_adn_tail).

Pictures (flat test colors): `(status page)/img/r5_hook_*.png`, overview `r5_hook_sheet.png`; R6 `r6_hook_*.png`, against R5 `r6_hook_compare_r5.png`.
