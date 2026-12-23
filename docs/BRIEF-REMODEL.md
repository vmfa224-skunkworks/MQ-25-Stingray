<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 Stingray: remodel the airframe (brief, 2026-12-22)

Excerpt: the two technical sections. The rest was about sessions and machines.

## What must not change (this is what makes it a working tanker today)
Measure these on the current EDM before modelling (`$EDMREAD_DIR/edmread.py model/out/mq25_v37/mq25.edm`, and `mod/V224_Drones/entry.lua` block `V224_MQ25`) and write the list to `model/remodel/CONTRACT.md`; the remodel's EDM must reproduce it:
- origin and axes; length 15.5 m, span 22.9 m, height 3.0 m as the Lua declares;
- every connector by name and position (`REFUEL_DROGUE`, `Pylon1`, `Engine_1`, lights, any other), the refueling point the Lua uses (`pos = {-16.0, -1.75, -3.5}` = basket center);
- the store position and the store-exit point the hose pivots hang from; the whole 42 / 43 / 44 hose rig, the joint values 900 to 947 and payout 948, Drogue1: identical, proven with `model/check_chain37.py <new> <old>` passing unchanged;
- every animation value already in the model (gear 0 / 3 / 5, wing fold, lights, whatever the read-back lists) with the same ranges and senses;
- collision shells: same names and count (five airframe cells plus FRONT / LEFT / RIGHT_GEAR_BOX), resized to the new shape;
- gear contact: wheels on the ground where the Lua's gear positions say (project notes, ground-freeze line: TEST 0.19 sat 0.30 m low; the open ground-freeze item is not yours to fix, but do not make it worse, and record your wheel-bottom heights);
- the three liveries by name (`navy_tps`, `navy_gray`, `navy_test_orange`), the texture file names the mod loads, the EDM name `mq25.edm`.
If the real aircraft disagrees with a number in this list (for example where the refueling store hangs), keep the mod's number and write the disagreement down for the owner; do not move it.

## What to build
The real Boeing MQ-25 from public photos and public figures only (search the web; save a reference sheet with sources to `model/remodel/ref/`): the chined, flat-bottomed fuselage with its flush dorsal inlet, the nozzle, the high-aspect folding wing with flaps, ailerons and spoilers cut in, the V-tail, nose gear with launch bar and twin wheels, main gear, gear doors and wells, tailhook, the sensor turret, antennas, formation and position lights, and the aerial refueling store on its pylon under the left wing.
- Where it is seen from: a receiver pilot sits 15 to 30 m behind and below the left wing for minutes. Left wing underside, pylon, store, aft fuselage, tail and the gear doors come first.
- Geometry budget: about 80,000 triangles for the airframe (today 4,048), spent on silhouettes: round sections that are round at close range, real thickness on trailing edges and doors, no faceted leading edges. Report triangles, objects and draw calls against 0.37 (13,496 triangles, 28 render nodes). If the mod already has a level-of-detail scheme, feed it; if not, say what one would cost instead of building it.
- Surface: a real UV layout, 4096 livery atlas with panel lines, fasteners and restrained fleet wear; normal map and RoughMet (R = AO, G = roughness, B = metallic) through the existing `livery_bake.py` / `detail_bake.py` path or a replacement you prove. Normals outward everywhere (DCS hides back faces: the coupling was built inside out from 0.23 until 0.35 found it).
- Every part built by script, as today. No hand editing.

