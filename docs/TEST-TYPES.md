<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Aircraft type names used in the notes

DCS keys an aircraft on its model file, so every test variant had its own type name and its own copy of the model.

| Type | What it is |
|---|---|
| `V224_MQ25` | the name in every released package |
| `V224_MQ25LA` | first landing test: all revised flight numbers |
| `V224_MQ25LB` | landing test control: old numbers, only `CAS_min` 45 |
| `V224_MQ25C` / `CH` | R4 (hook, launch bar, struts, carrier Lua); take-off flaps 1.0 / 0.5 |
| `V224_MQ25LC` | R4 with `cy_flap` 0.50 and 12 degrees take-off angle; not flown as far as the log says |
| `V224_MQ25D` / `DH` | R5 (hook in a belly bay); take-off flaps 1.0 / 0.5 |
| `V224_MQ25F` | R5 with every likely fix for the client hang, lights off |
| `V224_MQ25G` | F with the lights on |
| `V224_MQ25H` | G with 45 degrees of bank; the definition of 0.30 |
| `V224_MQ25J` | H with the speed brake; the definition of 0.32 and 0.33 |
| `V224_MQ25K` / `KJ` | R6 (hook raised, launch bar on the shuttle, turbine states) without / with the speed brake |
| `V224_MQ25M` / `MN` | R7 (moving surfaces; model of 0.32) with / without the speed brake |
| `V224_MQ25Q` | R8 (model of 0.33); not flown so far |
| `V224_MQ25N` / `P` | the hose project's test types (not here) |

In test missions the groups are `GROUND N` (first MQ-25), `GROUND T` (second) and `GROUND S` (control aircraft or second type).

## Rounds and versions

| Round | What | Version |
|---|---|---|
| R1 to R3 | new airframe, paint, wing fold | not released |
| R4, R5 | carrier parts; hook in a belly bay | 0.30 = R5 model with the client hang fix |
| R6 | raised hook, launch bar, turbine states | 0.31, never published |
| R7 | moving control surfaces, speed brake | 0.32 |
| R8 | fins without roll input, whole hook stencil | 0.33; **1.0** and **1.0.1** are the same aircraft with new package names and texts |
