<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# MQ-25 Stingray reference sheet (2026-12-22)

Pictures: `owner/01..09` (primary), `img/` (web, see `img/SOURCES.md`). Numbers marked **F** come from a multi-view photo fit
(`camera_fit.py`: 6 photos, one set of 3D landmarks, rms 3 to 6 px). Scale is set by the 75 ft span; the fit then gave, unforced,
length 15.47 m (published 15.54), store 5.14 m long (published 5.16), store 0.79 m dia (0.787), height about 3.05 m (2.99).
So F values are about +-0.15 m in x/y and +-0.2 m in z unless noted. E = estimated by eye.

**Coordinates here:** x = aft of the nose apex (probes excluded), y = lateral from centerline, z = up from the nose apex.
L = 15.54 m, B = 22.86 m, semispan s = 11.43 m. (Model axes are +X forward: X = x_origin - x.)

## Proportions table (read this first)

| Item | Value (m) | Fraction | Photo | Conf |
|---|---|---|---|---|
| Length, nose apex to nozzle lip (aftmost point) | 15.54 | 1.000 L | pub, F | high |
| Nose probes ahead of apex (3) | 0.28 to 0.35 | 0.02 L | dvids_9641126 | med |
| Span / folded span | 22.86 / 9.54 | B / 0.417 B | pub | high |
| Body max half-width at chine (at wing blend) | 2.05 +-0.2 | 0.13 L | owner09, high | med |
| Body depth max (belly -0.6 to top +1.5) | 2.1 | 0.135 L | side | med-high |
| Wing root x, LE / TE (at y 2.1 to 2.4) | 7.7 / 9.75 | 0.50 / 0.63 L | F | med |
| Wing tip x, LE / TE | 8.85 / 9.7 | 0.57 / 0.62 L | F | high |
| Root chord / tip chord | 2.05 / 0.85 | 0.132 / 0.055 L | F | med |
| Sweep LE / TE | 7 deg aft / 0 deg (straight) | | F | med-high |
| Dihedral | 3 to 4 deg static, 5 deg in flight | | owner09, F | med |
| Wing height (z of chord plane) root / tip | 0.35 / 1.17 | | F | med |
| Fold line, y | 4.2 to 4.5 (truss); folded half-span 4.77 | 0.37 to 0.41 s | F, pub | med-high |
| Fin tip LE / TE: x | 13.8 / 15.15 | 0.89 / 0.975 L | F | high |
| Fin tip: y, z | 4.7, 1.45 | 0.41 s | F | high |
| Fin root: LE (x,y,z) / TE | (13.6,1.7,0.30) / (15.0,1.05,0.41) | 0.875 to 0.965 L | F | med |
| Fin chord tip / root | 1.37 / 1.4 to 1.9 | | F, takeoff | med |
| Fin angle above horizontal | **18 deg** (very flat V) | | F, owner09 | high |
| Fin LE/TE sweep | nearly none, LE almost square to flow | | side | med |
| Fin exposed panel length | 3.3 | | F | med |
| Inlet recess, x start / lip | 5.7 (surround from 4.8) / 8.15 | 0.37 / 0.52 L | F | med |
| Inlet width / lip crest z | 1.0 to 1.3 / 1.3 to 1.5 | | F | med-low |
| Nose top slot (small flush intake), x / width | 1.8 / 0.55 | 0.115 L | owner09 | med |
| Sensor turret (belly, centerline; EDM) x / dia / z | 1.5 / 0.37 / -0.5 | 0.096 L | side | high |
| Nozzle: aft lip x, height, z range | 15.35 to 15.5, 0.55, +0.15 to +0.73 | 0.99 L | side | med |
| Nozzle width | 1.0 to 1.3 (flat rectangular/trapezoid) | | owner07/08 E | **low** |
| Nose gear axle x (twin wheels) | 2.55 | 0.165 L | F | high |
| Main gear axle x (single wheel) / track | 9.5 / 3.7 | 0.61 L / 0.16 B | F | high / med-high |
| Tire dia main / nose | 0.80 / 0.60 | | side | med-high |
| Static ground plane z | -1.57 | | F (owner09) | med |
| Belly above ground (lowest) | 0.95 to 1.05 | | F | med |
| Wing underside above ground at root | about 1.8 | | F | med |
| Height overall (ground to top of body) | 3.0 | 0.196 L | pub 2.99 | high |
| Store centerline y (LEFT wing) | 2.8 | **0.245 s** | F | high |
| Store nose / tail x | 5.85 / 11.0 | 0.376 / 0.708 L | F | high |
| Store axis z | -0.65 (+-0.2), level | | F | med |
| Pylon x extent at pod top (E) | 7.0 to 9.7, swept LE | | side, takeoff | med-low |
| Hook (stowed; "DANGER ARRESTING HOOK" stencil) x | 14.8 | 0.95 L | dvids_9641126 | med |

### Planform half-width of the body chine (mean of near/far edges in 3 views, +-0.25 m)

| x | 0 | 0.5 | 1 | 2 | 3 | 4 | 5 | 6 | 7.5 | 9.5 | 11 | 12.5 | 14 | 15.2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| half-width | 0 | 0.4 | 0.65 | 1.0 | 1.25 | 1.45 | 1.7 | 1.85 | 2.05 | 2.1 | 2.0 | 1.8 | 1.45 | 1.05 |

The nose apex is a flat, pointed, faceted spike (total plan angle 50 to 60 deg at the very tip, tapering to about 30 deg by x 3).
The edge is one long, gently convex line from nose to wing root. No LEX kink.

### Side profile (F, side camera, centerline)

| x | 0 | 0.4 | 1.0 | 1.7 | 2.5 | 3.6 | 4.5 | 5.5 | 6.8 | 9.4 | 10.7 | 11.9 | 12.9 | 13.6 | 14.6 | 15.3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| top z | 0 | .11 | .35 | .59 | .77 | .95 | 1.11 | 1.24 | 1.34 | 1.50 | 1.51 | 1.50 | 1.43 | 1.32 | ~1.0 | .71 |
| belly z | 0 | -.14 | -.29 | -.42 | -.46 | -.48 | -.47 | -.46 | -.44 | -.50 | -.54 | -.60 | -.50 | -.38 | -.09 | .15 |
| chine z | 0 | -.02 | .00 | .03 | .06 | .10 | .14 | .18 | .22 | .27 | .29 | .29 | .28 | .27 | .28 | .31 |

Nose half-angles in side view: top about 20 deg, bottom about 17 deg.

### Cross-sections (shape, from owner09, hangarbay nose-on, owner05)

Everywhere: a **sharp chine edge** splits the section. The top is much taller than the bottom.
| station | upper part | lower part |
|---|---|---|
| x 1 (0.06 L) | low pyramid, soft facets, flat-ish top | shallow V |
| x 2.3 (0.15 L) | broad dome, top radius large, sides slightly concave/flat running out to the chine | V with a narrow flat keel; nose gear bay |
| x 4.7 (0.30 L) | high rounded crown, shoulders straight and sloping about 25 to 30 deg down to chine | two sloped flat facets (about 20 to 25 deg) + flat bottom about 1.2 m wide |
| x 7 (0.45 L) | inlet trough cut into the crown (dark, with raised side walls and lip) | flat bottom, sloped sides |
| x 9.3 (0.60 L) | widest, shoulders blend concave into wing root; crown smooth | same; gear wells |
| x 11.7 (0.75 L) | smooth rounded hump, highest point | deepest belly (-0.6) |
| x 14 (0.90 L) | flattening deck between the fins | belly rises steeply to the nozzle |

## 1. Published figures

| Figure | Value | Source |
|---|---|---|
| Length | 51 ft (15.5 m) | NAVAIR / Navy fact file, via search text (navy.mil page returns 403 to fetch) |
| Span / folded | 75 ft / 31.3 ft | Boeing / Navy |
| Height / folded height | 9.8 ft / 15.7 ft | same |
| Engine | Rolls-Royce AE 3007N (fact file prints "AE3700N"), about 10,000 lbf | Rolls-Royce; one source says "more than 8,000" |
| MTOW | about 44,000 to 44,500 lb, **unverified** | secondary sites only |
| Store | Cobham 31-301: length 203.3 in (5.16 m), max dia 31 in (0.787 m), empty 800 lb, 300 US gal, 220 gal/min, lugs 30 in apart | brochure copy, slideshare.net/JerrySommerville/31301-buddy-store-datasheet |
| Hose length, tire sizes | **not found** | |
| First EDM (170662) flight | 2026-04-25 | Navy / DVIDS |

## 2. Details not in the table

- **Inlet:** single dorsal, flush. Seen from above: a trough starting as a shallow scoop (rounded front), deepening aft to a
  wide rounded-rectangle mouth whose lip stands only slightly proud of the crown. A thin frame/surround (lighter or outlined
  in black) runs around it. No separate splitter/diverter gap visible (serpentine duct, bump-less). From dead ahead only
  the thin raised rim shows on top.
- **Nozzle:** flat slot at the very tail, set between the deck above and the belly below, dark inside, slight bevel
  (top edge slightly forward of bottom). No round pipe visible. The top deck does not overhang it by much.
- **Wing:** leaves the body on the chine line ("low-mid": about 40% of body height up from the belly). Broad concave fairing at the
  root. A **bulged fold-hinge fairing** (knuckle) on each wing at y 4.2 to 4.5, bulging above and slightly ahead of the LE: very
  visible nose-on and from above. Tips are cut square, streamwise, **no winglets**. Folded, the outer panels go up and inboard and
  cross over the spine in an X; the hinge shows an open white truss on the inner stub (owner05, hangarbay).
- **Control surfaces (E, low confidence, +-0.05):** hinge line at 0.72 to 0.75 chord. Inboard flap y/s 0.20 to 0.37; outboard
  (folding panel) flap/flaperon 0.40 to 0.68; aileron 0.68 to 0.96. Ruddervator: rear 0.30 of fin chord, nearly full span.
  Spoilers: not seen. The long pale strip on the upper wing near 0.65 chord is a formation light strip / painted strip, not a gap.
- **V-tail:** two all-slab-looking, constant-chord panels with square tips, mounted low on the aft body sides at chine height.
- **Nose gear:** twin wheels, launch bar pointing forward-down (white with black-banded tip), diagonal drag brace aft-up, long
  oleo. Doors: two long side doors hanging open (hinged at the sides) plus a forward-strut door panel visible in side view
  (x 2.1 to 3.5). **Retraction direction not visible in any picture.**
- **Main gear:** single wheel each side, leg from the wing root/body junction, angled slightly outboard downward, torque link
  and side braces; per side one outer door (hinged outboard, large, white inside) and one inner door (hinged near the belly),
  both stay open on the ground. Stows into body side/root; direction not visible. In flight the oleo extends about 0.5 m.
- **Tailhook:** not visible on T1 or EDM. EDM carries the hook stencil on the lower aft left side. The owner removed the hook
  from the mod (see BRIEF / CONTRACT).
- **Antennas etc.:** top: one swept blade near x 11.7 and a disc-on-stalk ("mushroom") at x 12.4, both on the aft spine; flush
  round/rect panels at x 9 to 11. Belly: two dark blades at x 12 to 12.4 (about 0.3 m tall), a small blade about x 5, small one
  near the tail x 14.5. Three nose probes plus tiny side ports. Red anti-collision light under the aft belly (x 12.3); red
  position light inset near the left tip (also on lower surface). Formation light strips: two short horizontal strips on the
  forward fuselage side above the chine, one on each fin outer face, one long strip on each upper wing.
- **Store:** ogive nose with a small **2 to 4 blade ram-air turbine** on a hub; cylindrical mid-body with 2 to 3 dark bands (T1);
  boat-tail ending in a short open drogue tunnel (white slotted ring on EDM). Red "-7" near the nose. Deep faired pylon,
  short gap to wing. Status lights: not resolved in any picture.
- **Drop tank on right wing:** none in any picture seen. Store on LEFT wing only.

## 3. Paint and markings

- **T1 (N234MQ):** very clean. Light gray (slightly white) above the chine, **dark gray / near-black below the chine** (in-flight,
  2021; some later deck/ramp shots show a mid-gray underside). Orange nose cone (x < about 1.1), orange outer wing tip patches
  and TE surfaces, orange triangles on the outer/upper part of each fin. Black "BOEING" forward, small "MQ-25" at about x 4.5,
  "N234MQ" large on the aft side, tiny "EXPERIMENTAL".
- **Fleet-gray look (owner06, owner09):** overall light blue-gray, darker gray below the chine (06), orange nose on 06 only.
  On the upper nose sides, dark gray **stepped zig-zag stripe groups** (3 lines each side, owner09), "DANGER JET INTAKE"
  placards on the shoulders beside the inlet, small yellow ticks.
- **EDM 170662:** unpainted primer (green / yellow / dark green belly), white "NAVY", "MQ-25A 170662" aft, "FIRE PANEL" box.
  Use for shape only.
- Panel lines: sparse and fine, large access panels (rectangles with fastener rows) on the forward sides and belly; more
  rivet rows visible only on primer. Little wear; faint darkening around gear wells and aft of the nozzle at most. No walkway
  lines seen on the T1 wing.

## 4. What makes it read as an MQ-25 from behind, below, left

1. Very wide, flat-bellied, deep "whale/boat" body with one razor chine running nose to tail.
2. Long, slender, unswept-looking high-aspect wing (tips square) with almost straight trailing edge.
3. Two **very flat V-tails** (18 deg) with square tips at the extreme tail, no vertical fin, no horizontal stabilizer.
4. The big buddy store under the LEFT wing only, close inboard (0.245 s), with nose turbine; hose trailing from its tail.
5. Two-tone split at the chine: dark underside, light topsides.
6. Flat rectangular nozzle slot at the tail end, with the belly sweeping up to it.
7. Long pointed beak-like nose.
8. Orange nose/tip/fin patches (test scheme only).
9. Belly blade antennas and red beacon under the aft fuselage.
10. Wing fold knuckle bulges at about 0.38 semispan.

## 5. Uncertainties and disagreements

- Nozzle width, control-surface spans, inlet width, pylon shape: not measurable from these views. Values above are estimates.
- Body half-width: the views disagree by up to 0.3 m between x 2 and 8 (top silhouette vs chine confusion). Nose-on says 2.0 m
  half-width at the wing blend; do not go beyond 2.2.
- Fin root chord and exact root blend are approximate.
- T1 and EDM differ in small items (EDM has the nose turbine-ball sensor, hook stencil, top antennas may differ). Same outer mold line
  as far as the pictures show.
- Height datum: photo ground plane uses compressed struts at taxi weight; flight photos show the gear about 0.5 m lower.
- Owner 02 and 03 are renders: used for look only, not measured.
