<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Task: one more drone model for the same DCS World game-mod pipeline: MQ-25 Stingray (carrier tanker drone)

Read drone_common.py, build_kaman22.py and build_mohajer6.py in this directory and build `build_mq25.py`, name `mq25`,
EXACTLY the same way (import from drone_common / wave2_wing helpers as useful; geometry(mat) returns (None, collision);
`build(name, base_rgb, budget, geometry, tip, tail, engine, extra)` at the bottom). Axes: Blender +X forward, +Z up,
-Y right; meters; origin near the CG. Every mesh manifold. Public approximate dimensions; stylized is fine (game asset).

MQ-25 Stingray: length ~15.5 m, wingspan ~22.9 m, height ~3 m. Blended, wide, flat-sided fuselage (~2 m wide, slab
sides) with a pointed nose; a flush dorsal engine intake on top just behind the nose (~25% length); one turbofan buried
in the rear fuselage exhausting through a flat/rounded nozzle at the tail; straight-ish, slightly swept, high-aspect wing
mounted LOW on the fuselage at ~45-55% length, with small winglets optional; a V-tail (ruddervators, ~35-40 deg from
horizontal) at the rear; fixed tricycle gear (simple struts + wheels like the Kaman-22), a small tailhook under the tail.
REFUELING STORE: an aerial refueling pod (cylinder ~3.6 m long, ~0.6 m diameter, pointed front, open rear ring) hung
under the LEFT wing (+Y side, about 3.5 m from the centerline). Add connector empties via `extra`:
`REFUEL_DROGUE` at the rear end of that pod, `Pylon1` at the pod's attach point. No propeller (rotor None); Engine_1 at
the nozzle. Budget 6000 tris. Color: Navy light gray #a9adb0 with a slightly darker underside if the helpers allow.

Write NOTES-MQ25.md: dimensions used, the pod position (x, y, z in Blender axes) and the REFUEL_DROGUE position, triangle
count. Do not modify existing files. No network; bpy + bmesh + math only. You cannot run Blender: write carefully.
