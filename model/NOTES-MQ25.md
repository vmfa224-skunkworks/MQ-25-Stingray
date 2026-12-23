<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 Stingray

The stylized model measures 15.50 m long, 22.90 m across the wings and
3.03 m high with fixed gear. Maximum fuselage width is 2.12 m.
The V-tail rises about 37° from horizontal.

Coordinates are in metres relative to the model origin near the CG.
Blender +X points forward, +Y left and +Z up.

| Feature | X | Y | Z |
| --- | ---: | ---: | ---: |
| Left refueling pod midpoint | 0.00 | 3.50 | -0.84 |
| Pylon1 at pod top | 0.20 | 3.50 | -0.54 |
| REFUEL_DROGUE at rear ring center | -1.80 | 3.50 | -0.84 |
| Engine_1 at nozzle center | -7.75 | 0.00 | 0.12 |

The pod is 3.60 m long and 0.60 m in maximum diameter. Its rear lip
turns inward to a recessed dark face so the mesh stays closed.

## Geometry checks

The visual meshes total **4,048 triangles** against a budget of 6,000.
The default five collision boxes add 60 triangles. The alternate single
shell has 132 triangles.

An offline Python check counted triangles as the sum of face vertex counts
minus two per face, measured the visual bounds and confirmed two incident
faces per edge for the visual meshes and single shell. Blender was not run,
so Blender's manifold assertions, final triangulation and appearance remain
unverified.
