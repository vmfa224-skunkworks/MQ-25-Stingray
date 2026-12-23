<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Outside review of the R1 final renders (gpt-6.3-astra, read-only, 2026-12-23 00:2x) and the orchestrator's triage

Input: 13 renders made from the exported R1 model (`out_r1/final/`) + 4 public photos. Brief: `PROMPT.txt`. Full text:
`astra-review.txt`. The reviewer saw no holes, inside-out faces, detached parts or exposed interiors, and no mirrored text.
Nothing below was changed in R1; the "R2" rows are candidates for a next round, after the owner has flown R1.

| # | Finding (reviewer's confidence) | Triage | Why |
|---|---|---|---|
| 6 | Closed gear doors read as lighter rectangles / shallow dents from below (high) | **R2, first** | Real: visible in `final/underside.png` and the receiver views. Doors were baked for shadow separately from the belly. Fix = one shading/normal and AO match between closed doors and belly (`part_gear.py` door normals, `detail_r.py` AO), no shape change |
| 10 | Oval inspection covers cross panel lines under both wings (high) | **R2** | Real, small. Paint only (`detail_r.py`) |
| 9 | Nav lenses and store lamps look polygonal close up (high) | R2, low | Lenses: lights budget is 996 of 1,000 triangles, raise it. Store lamps belong to the hose stage (not this job's file) |
| 7 | Exhaust interior reads as a shallow box (high) | R2, low | Liner is 1.0 m deep and dark; a darker floor gradient in paint would do. Look in the game first: the engine glow/heat effect sits there |
| 8 | Dark bands beside the wing-fold fairings (medium) | R2, look in game | Could be the knuckle's real shading; check split normals at the fold |
| 5 | Nose sensor ball has no recess/bezel (medium) | R2, low | Detail; paint a bezel or add a small ring |
| 1 | Store too cylindrical toward the outlet (high) | **Not a fault of R1: kept** | The exit ring radius 0.27 m is fixed by the hose rig (contract C46/C47); the real collar is about 0.19 m. Already in CONTRACT.md's kept table |
| 4 | Pylon reads as a long thin blade (medium) | **Kept** | Follows from the store's fixed position (owner's pick: keep for R1; move is on circle-back) |
| 2 | Thin projecting shelf under the exhaust; real stern looks deeper (medium) | **Rejected** | Measured against four fitted photos after the second fuselage pass: belly and top within 0.03 m mean, 0.08 m worst at the tail (ref/DATUM.md, NOTES-fuselage.md). The reviewer compared with one approach photo by eye |
| 3 | Lower red anti-collision light missing between the aft belly antennas (high) | **Kept** | The belly strobe exists but sits at the mod's fixed X -0.50 (connector BANO_4, contract A1); the real one is further aft. Moving it = Lua/connector change |
| 11 | Fuselage formation strip under NAVY; the Navy airframe has two short strips further forward (medium) | **Rejected** | Owner's layout (2026-12-16 "Move to wing root"; 2026-12-22 "the slimes are wrong ... look at the hornet") |
| 12 | Pin-up art mirrored between sides | **Rejected** | Intended: owner approved the mirrored starboard art on the old model (2026-12-16) |
