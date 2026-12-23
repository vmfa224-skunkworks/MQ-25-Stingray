<!-- SPDX-License-Identifier: GPL-3.0-only | Copyright (C) 2026 VMFA-224 Skunkworks contributors -->
# Aircraft type names used in the notes

DCS keys an aircraft on its model file, so every test variant had its own type name and its own copy of the model.

| Type | What it is |
|---|---|
| `V224_MQ25` | the released name |
| `V224_MQ25LA` | first landing test: all revised flight numbers |
| `V224_MQ25LB` | landing test control: old numbers, only `CAS_min` 45 |
| `V224_MQ25C` / `CH` | R4 (hook, launch bar, struts, carrier Lua); take-off flaps 1.0 / 0.5 |
| `V224_MQ25LC` | R4 with `cy_flap` 0.50 and 12 degrees take-off angle; not flown as far as the log says |
| `V224_MQ25D` / `DH` | R5 (hook in a belly bay); take-off flaps 1.0 / 0.5 |
| `V224_MQ25F` | R5 with every likely fix for the client hang, lights off |
| `V224_MQ25G` | F with the lights on |
| `V224_MQ25H` | G with 45 degrees of bank; the base of the R6 definition |
| `V224_MQ25J` | H with a speed brake |
| `V224_MQ25N` / `P` | the hose project's test types (not here) |

In test missions the groups are `GROUND N` (first MQ-25), `GROUND T` (second) and `GROUND S` (control aircraft or second type).
