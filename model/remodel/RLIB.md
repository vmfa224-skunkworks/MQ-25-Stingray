<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# rlib: how to use it (API in rlib.py docstrings; worked example demo_rlib.py; pictures out_demo/)

`import rlib as R`. You own a bmesh (`b = R.new()`), helpers add CLOSED, outward shells to it, `R.make_object` links it.
No modifiers, no booleans, no unwrap. Seams and sharp edges are already marked. +X forward, +Y left, +Z up, meters.

| Call | Does |
| --- | --- |
| `table(rows, kind, breaks)` -> `f(x)` | spline PARAMETERS (x, width, height, exponent ...) from ~8 stations. kind `catmull`, `pchip` (no overshoot), `cubic` (C2, best highlights), `linear`; `breaks` = allowed slope jumps |
| `spread(a, b, n, ends, keep)` | n+1 stations, clustered `start/end/both`, `keep` values hit exactly |
| `hull_section(w, top, bot, count, zc)` | chined section, top/bot = `(h, m, n)`: n = 1 crisp chine, n = 2 no chine, m = 2 round, m = 4..6 flat. Index 0 belly center, count/4 LEFT chine, count/2 top, 3*count/4 right chine |
| `superellipse`, `rounded_poly(pts, r, seg)`, `rect`, `circle`, `resample(pts, n, closed, keep, curv)` | other 2D sections |
| `naca4(code, n, te)`, `supercritical(t, camber, n, te)`, `place_airfoil(foil, le, chord, twist, tscale, up)` | airfoil ring, 2n+1 points: upper TE, LE (index n), lower TE; blunt closed TE |
| `loft(b, rings, sharp, seam, sharp_rings, cap0, cap1, cap_depth)` | quad skin; caps `flat round tip point open`; returns rings, end0/end1 loops |
| `rings_between(stations, n, kind, keep, breaks)` | splines whole rings instead of parameters |
| `sweep(b, path, section, up, scale)`, `tube(b, pts, r, sides, bend)`, `fillet_path` | pylon, strut, hook, lines |
| `revolve(b, [(s, r)...], seg, origin, axis, closed)`, `tire`, `hub`, `box` | round parts; r = 0 at an end = pole |
| `cut_control(wing, y0, y1, hinge0, hinge1, gap, side_gap, nose, normal)` -> `(bmesh, Hinge)` | flap, aileron, ruddervator: own solid with round nose; the wing gets a real slot |
| `cut_well(b, outline, direction, depth, floor)` -> floor faces | gear well / recess, body stays closed |
| `cut_door(skin, outline, direction, thick, gap, hinge_edge, bevel)` -> `(bmesh, Hinge)` | door solid; `skin = b.copy()` BEFORE cut_well; two calls = two leaves |
| `cut_spoiler(wing, outline, ...)` | pocket + panel in one call |
| `bridge`, `fix_outward`, `join`, `mirrored`, `transform`, `bvh`, `project_ring(ring, tree, dir, offset)` | joins; the last puts a fairing foot on the body |
| `make_object(name, b, mat, parent, pivot, sharp_deg)` | `pivot = hinge.matrix()`; name must be `mq25_<family>_<part>` |
| `normals_from(obj, skin)` | uncut skin's normals: no shading step around doors, slots, spoilers |
| `check_object(o, open_ok, outward)`, `check_scene(open_ok, budget)` | raises with every fault; prints the table |

Order for a wing: loft -> `skin = w.copy()` -> cut_control / cut_spoiler -> make_object(sharp_deg=40) -> normals_from(o, skin) -> check_scene.

## Gotchas
- `make_object` and `join` FREE the bmesh you pass (free=False keeps it).
- Hinge.matrix(): local Y runs p0 -> p1. For a surface cut with y0 < y1, a positive rotation about local Y = trailing edge UP.
  For doors the sign follows the outline direction: render it once open.
- hinge0 / hinge1 are points on the cut line (chord fraction ~0.70); the hinge returned is mid-thickness there. y0 < y1 always;
  the right wing: build the left one, then `R.mirrored(b)` (hinge: mirror p0, p1 yourself).
- Outlines must be convex and lie wholly on the skin. Verts within 0.3 mm of a cut plane snap onto it.
- Twisted wings: at least 6 spanwise rings (one long twisted quad is not flat). Put rings near side cuts with `spread(keep=)`.
- V-tail: `normal=` span direction of the fin; y0 / y1 are then distances along it from the ORIGIN (add `root.dot(normal)`).
- A `round` cap on a tapering loft shows a small neck: better run the table itself down to a tiny nose section.
- Wells: check depth against the other skin yourself; a self-crossing shell is caught only by sampling (> 5 % fails, less warns).
- check_object measures in world space, objects may be posed; separate shells in one object may interpenetrate.

## Normals and the exporter (`model/ed-exporter-src/io_scene_edm/mesh_builder.py`)
It reads `mesh.loops[].normal` = Blender's corner normals: smooth faces, sharp edges and custom split normals are all exported
(tested here on 5.2: loop normal == corner normal with custom normals present). Without modifiers it takes the mesh as it is, so
nothing here needs auto smooth or Smooth by Angle: `sharp_deg` marks edges instead. In the written file it splits vertices at
sharp edges and UV seams and merges identical corners (proven on the PC export, EXPORT-NOTES.md). Mirror mesh DATA
(`R.mirrored`), never leave a negative object scale: the exporter reverses the winding and the part turns invisible. It uses uv_layers[0]: unwrap before exporting.

## Renders
`${BLENDER:-blender} -b F.blend -P render_r.py -- --out DIR --clay [--wire] --views receiver,store_close`
EEVEE on the integrated GPU: 0.6-0.9 s a view, all 12 in 9 s (Cycles CPU, 16 samples: 10 s a view and no culling). Views: receiver
receiver_close front34 rear34_left_low side_left top underside gear_nose gear_main_left store_close inlet nozzle_tail, `demo`
(fits any scene). `--cam "n=x,y,z:tx,ty,tz:lens"` own camera, `--only mq25_wing` one family, `--args "3=1,42=1"`.
Compare: `python3 sheet.py out_old DIR out.png`. Self test: `blender -b --python-exit-code 1 -P test_rlib.py`.
