<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Level line and side curvature of the MQ-25 body (2026-12-22)

**Verdict: A, with a local tail correction.** The body shape and the level line are right as built. Do not rotate the airframe.
The arched back, the drooped nose and the upswept aft belly are real. Only the last 2.5 m differs: our lower nozzle lip is 0.15 to 0.3 m
too low and the aft belly is up to 0.1 m off. The real aft belly kicks up MORE than ours.

Frame: x = m aft of the nose apex (X = 7.75 - x), z = up from the apex, pitch + = nose up. Zero pitch = layout.py X axis.
By the brief's other definition (nose apex to nozzle-lip center) the axis rises aft: real 1.6 deg (lip center z 0.43), ours 1.2 deg (z 0.33).

## Method
- `web2/datum_fit.py`: bundle fit of 10 photos (the 6 of camera_fit.py + owner 10, 11, 19 + Pax River ground), one set of 3D landmarks. Added
  constraints: length 15.5 m, mean fin-tip z 1.40 (ties the frame to layout.py). Result: `web2/datum_fit.json`.
- `web2/ground_fit.py`: camera from airframe landmarks only, then the ground plane through the three tire contact points.
- `web2/compare.py`: our mesh (build 22:49) projected through each camera, measured against hand-traced outlines (`web2/gaps.json`).
- A rigid camera can absorb rotation but not curvature, so the outline test checks shape and the ground / horizon test checks level.

## 1. Pitch against real level
| Photo | Level evidence | Body pitch | Uncertainty | Fit rms (image width) |
|---|---|---|---|---|
| pax_10171805, EDM, runway, store on | 3 tire contacts | -0.1 | +-0.7 | 7 px (2000) |
| pax_adn_runway, same event | 3 tire contacts | 0.0 | +-0.8 | 4 px (1500) |
| commons_t1_deck1, T1 on the Bush, wings folded | 3 tire contacts | +1.1 to +1.4 | +-0.8 | 5 to 6 px (1920) |
| owner 19, T1 at lift-off | runway edges (0.56 to 0.77 deg in the image) | +6.9 | +-1 | 2 px (1024) |
| owner 10, EDM cruise | haze horizon, tilted 2.7 deg in the image | +3.7 to +4.1 | see below | 2 px (800) |
| owner 10, same | ground texture, 0 deg tilt | +1.3 to +1.7 | see below | |

- On its gear: level to about 1 deg nose-up. Never nose-down.
- Cruise: nose-up, somewhere in +1 to +4 deg. The two level cues inside owner 10 disagree by 2.7 deg, so no tighter number is honest.
- dvids_9641126 (the original fit photo) has no level reference. Refueling pitch was not measured: no side photo with a receiver was fitted.
- Uncertainties are judgment (click noise alone gives 0.1 to 0.3 deg; the rest is landmark error and unequal oleo compression).

## 2. Outline: photo minus our model (m, + = photo higher)
| Photo | upper line rms / max (x) | chine rms / max (x) | belly rms / max (x) |
|---|---|---|---|
| dvids_9641126 | 0.03 / -0.05 (0.4) | 0.02 / -0.04 (5.8) | 0.06 / +0.21 (15.5) |
| owner 10 | 0.03 / +0.08 (14.7) | 0.01 / +0.02 (13.5) | 0.10 / +0.28 (15.5) |
| owner 11 | 0.05 / -0.09 (1.0) | 0.02 / +0.03 (13.5) | 0.07 / +0.17 (15.5) |
| owner 19 | 0.04 / +0.11 (14.4) | 0.02 / +0.04 (3.2) | 0.07 / +0.17 (15.5) |
| owner 12 (camera fit rms 5 px) | 0.04 / +0.09 (14.9) | 0.07 / +0.11 (2.6) | 0.12 / +0.18 (0.7) |
| commons_t1_deck1 | 0.03 / +0.05 (0.8) | 0.07 / +0.11 (1.3) | 0.07 / +0.11 (0.7) |

Station table. "gap" = mean of the four best side views (dvids, owner 10, 11, 19). Layout = layout.py; built = our mesh.
| x | TOP layout / built / gap | CHINE layout / gap | BELLY layout / built / gap |
|---|---|---|---|
| 1 | 0.35 / 0.34 / -0.03 | 0.00 / +0.03 | -0.29 / -0.29 / +0.04 |
| 2 | 0.66 / 0.66 / -0.02 | 0.04 / +0.03 | -0.43 / -0.44 / +0.01 |
| 4 | 1.02 / 1.03 / -0.02 | 0.12 / -0.01 | -0.48 / -0.47 / +0.04 |
| 6 | 1.28 / 1.25 / -0.02 | 0.20 / -0.02 | -0.45 / -0.45 / +0.02 |
| 8 | 1.41 / 1.37 / -0.03 | 0.24 / 0.00 | -0.47 / -0.46 / +0.01 |
| 10 | 1.50 / 1.44 / +0.02 | 0.28 / -0.01 | -0.52 / -0.52 / +0.07 |
| 11 | 1.51 / 1.44 / 0.00 | 0.29 / -0.01 | -0.56 / -0.57 / +0.08 |
| 12 | 1.49 / 1.42 / 0.00 | 0.29 / -0.01 | -0.59 / -0.59 / +0.06 |
| 13 | 1.41 / 1.33 / +0.01 | 0.28 / +0.01 | -0.48 / -0.49 / -0.02 |
| 13.5 | 1.34 / 1.25 / +0.03 | 0.27 / +0.02 | -0.40 / -0.39 / -0.06 |
| 14 | 1.19 / 1.13 / +0.05 | 0.27 / +0.02 | -0.26 / -0.26 / -0.07 |
| 15 | 0.83 / 0.83 / +0.03 | 0.30 / - | -0.02 / -0.04 / +0.10 |
| 15.4 to 15.5 | 0.68 / 0.64 / 0.00 | 0.32 / - | 0.04 / 0.02 / +0.15 to +0.28 |

The chine gap is against the built mesh, which sits within 0.03 m of layout except aft of x 14.5. No gap has a slope along the length, so there is
no rotation error between shape and frame (under about 0.2 deg).

Side-shape numbers (built; the photos agree within 0.03 m at the back): back 1.44 m above the nose tip = 9 % of length; highest point x 9.9 = 64 %
of length; upper line falls 0.8 m from there to the nozzle; chine rises 0.3 m from the nose to x 10-12, then stays within 0.1 m.

## 3. Why our level render looks more bent than the photos
- Real pictures in flight show the body nose-up (+1 to +4 deg cruise, +7 at lift-off). That hides the droop. Our render is at 0 deg.
- Same camera, same pitch: the outlines coincide (pairs and overlays). Owner 11 and 19 look straighter because of camera and pitch, not because of shape.
- Our lower nozzle lip hangs low and the paint has little contrast at the chine; on the real aircraft the straight, sharp chine carries the eye.

**Owner 13 (artwork, nose to tail line matched to ours):** the drawing's back is higher than ours (1.61 against 1.43 m at x 9 to 11), so MORE arched; its belly is
flatter aft (-0.39 against -0.59 at x 11.4). The photographs give about 1.44 and -0.49. On the back they agree with our model; on the aft belly they
lie about halfway. The drawing has the same upswept tail (lip about 0.5 m above the nose).

Orchestrator's four eye readings of owner 10: (1) nose tip and nozzle at the same height: true in the picture; in the body frame the lip center is
0.43 m higher, nose-up pitch and the view cancel it. (2) Back highest mid-body, falling aft: confirmed, 64 % of length. (3) Belly sweeps up to
the nozzle: confirmed. (4) Raked nozzle face: not confirmed. Upper corners x 15.39, lower 15.45: 0.06 m, inside the error. The slant is the
trapezoid (half-width 0.79 at the top, 0.99 at the bottom) seen from the side.

## 4. Local tail correction
| x | 10 | 11 | 12 | 13 | 13.5 | 14 | 14.5 | 15 | 15.5 |
|---|---|---|---|---|---|---|---|---|---|
| BELLY_Z from the photos | -0.45 | -0.49 | -0.53 | -0.51 | -0.45 | -0.33 | -0.20 | +0.06 | +0.22 to +0.32 |
| TOP_Z from the photos | 1.46 | 1.44 | 1.42 | 1.34 | 1.28 | 1.18 | 1.05 | 0.86 | 0.64 |

(+-0.08 m; the 14.5 values are interpolated on our side.)
| Fixed point | Effect |
|---|---|
| Nozzle point (-7.62, 0, 0.12) | **Conflict.** With the real lip the skin there is at about Z 0.19 or higher, so the point falls 0.07 to 0.2 m below the belly, outside the nozzle |
| Tail lip X -7.75, nose X 7.75, ground -1.46, wheels, Pylon1, store exit | not touched |

Recommendation: take the table forward of x 14.5; raise the lower lip only from Z 0.02 to about 0.08, which keeps the point inside. The full
correction needs the nozzle point raised to about Z 0.40 (Lua + Engine_1), which is a contract change. None of it has to hold the export.

## 5. What else is wrong, most visible first
| # | Item | Real | Ours | Photos |
|---|---|---|---|---|
| 1 | Nozzle opening | low wide trapezoid slot, 0.2 to 0.4 m high, flat bottom edge ending in two side points | 0.62 m high, reads as a deep five-sided box | edm_taxi_4, pax_adn_tail, owner 12, 10, 15 |
| 2 | Store and pylon (FIXED) | y 2.6 to 2.7, tail at x 11.05, axis nose-down about 4 deg to the body, short pylon | y 3.5, 1.5 m further forward and lower, long raked pylon | owner 10, 12, pax_10171805 |
| 3 | Dorsal inlet | trapezoid opening, narrow in front, wide behind, wide smooth collar; a separate outlined surround | parallel-sided trough, looks like an open hole from the side | edm_taxi_5, boe_pax_hero |
| 4 | Two-tone at the chine | dark belly on T1 and in shade, hard line nose to tail | weak contrast, chine reads soft | owner 11, pax_10171805 |
| 5 | Upper body section | flat center deck from the nose slot to the inlet, distinct shoulder, near-flat sides | more evenly round | edm_taxi_5, twz18_boeing-mq-25-1, owner 14, 18 |
| 6 | Gear (FIXED) | contacts x 2.5 / 9.4, track about 3.7 m, ground z -1.6 to -1.7 | x 3.10 / 8.69, track 2.96, ground -1.46: sits 0.1 to 0.2 m low | pax_10171805, owner 16 |
| 7 | Wing-root fairing | long bright fillet on the upper surface, ahead of and behind the root | smaller | owner 19, 12 |
| 8 | Top antennas | mushroom taller (z about 1.64 at its top) and further from the skin; T1 has no mushroom, a flat disc instead | low mushroom | owner 10, 12 |
| 9 | Aft belly blades | one large blade at x about 12, a small one behind, one more near the wing trailing edge | two equal blades | owner 10, 11 |
| 10 | Aft deck | one flush oval recess and one grille ahead of the nozzle (EDM); "BEWARE OF BLAST" placard beside it | plain | owner 10, pax_adn_tail |
| 11 | Hook | the EDM HAS a hook in a belly bay with two doors (open on the ground) | none, owner's decision of 2026-12-16 | pax_adn_tail, nn_U.S... |

Agreeing with ours: fin tips 9.4 m apart in owner 16 (ours 9.40); dihedral 5 +-1 deg (ours 4.5); fin and wing outlines in all overlays; nose blade
about 0.7 to 0.8 m wide. Track / span in owner 16 = 0.166 (3.8 m); ours 0.13. Owner 14 and 18 add nothing beyond 09.

Right-side markings on the gray EDM (boe_pax_hero = owner 17 in high resolution), x aft of the nose:
| Marking | Real | Our navy_tps, right side |
|---|---|---|
| Star insignia, small, outline | 3.0 | about 10.5, larger |
| Modex | none visible | "501" at 2.6 |
| "2026" | 10.1 | none |
| US flag, 1.0 m, color | 11.0 | none (the art is at 12.3) |
| NAVY, gray, 1.1 m | 12.6 | 5.9, white |
| "250" badge on the deck | 13.9 | none |
| MQ-25A / 170662, below the chine aft | yes (pax_adn_tail) | yes, x about 12.2 |

## 6. Files
`web2/`: 67 photos, SOURCES.md, web2_contact.jpg, scripts, `datum_*_overlay.png`. Status page img/: `datum_*_pair.png`, `datum_*_overlay.png`, web2_contact.jpg.

## 7. Not established
- Cruise pitch better than +1 to +4 deg; refueling pitch against a receiver.
- Owner 17's fit is loose (6 px of 495, about 0.2 m): the outlines look equally straight, but it is not used for numbers.
- Owner 15 was not measured (335 px, no usable landmarks). From the fits: lowest belly about 1.1 m and lower nozzle lip about 1.9 m above the ground.
- Items 3, 5, 7, 8, 9 of section 5 are read by eye. T1 and EDM are assumed to share the outer mold line; the outlines agree within the table's error.
- DVIDS, navy.mil and usni.org refused automated access; no official three-view drawing was found.
