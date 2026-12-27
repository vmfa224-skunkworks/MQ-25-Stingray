# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Texts of the member packages (build_mq25_r_ozp.py --release). One entry per published version; the packer refuses a version that has none.
Lines are joined for modpack.xml and keep their paragraphs in readme.md. {n} = 0.31. American spelling, plain words, only what has been tested."""
DISPLAY = 'V224 MQ-25 Stingray {n}'                # up to 0.32
DISPLAY_33 = 'MQ-25 Stingray {n}'                  # from 0.33


def display(ver): n = ver[1:]; return (DISPLAY if tuple(map(int, n.split('.'))) < (0, 33) else DISPLAY_33).format(n=n)


INFO = 'MQ-25 Stingray {n}: AI tanker with folding wings, carrier launch and arrested landing, runway operations; normal hose and basket.'
RULES = 'RULES: Servers and players must run the same version. Restart DCS after updating.'
INSTALL = ('INSTALL: Saved Games channel. Remove any V224_MQ-25 test package with another name first: only one package with this aircraft may be enabled. '
           'The package name keeps TEST so Open Mod Manager can update the earlier one; this is the release.')
TEXT = {
    'v0.31': ['VMFA-224 MQ-25 Stingray AI tanker v0.31. Update of 0.30.',
              RULES,
              'NEW SINCE 0.30: The arresting hook now hangs about half a meter below the wheels on approach; before, it was most of a meter. '
              'The launch bar head sits on the catapult shuttle instead of above it. '
              'The turbine on the refueling store shows as spinning whenever the aircraft is in the air, gear up or down. '
              '"DANGER ARRESTING HOOK" stencil. Small fix at a hook door corner.',
              'KEPT FROM 0.30: The new airframe with folding wings, hook bay and launch bar, and the extra static object with folded wings (Static > Structures). '
              'Runway and carrier operations: catapult launch and arrested landing. '
              'The fix for the DCS freeze on players\' PCs when an MQ-25 was near the ground. '
              'It banks up to 45 degrees in turns, like the stock S-3B tanker; with a receiver plugged in, the game holds it to gentle turns. '
              'Aircraft name V224_MQ25 and the liveries, so missions keep working. '
              'Normal hose and basket: prepared for a server-side hose animation, off by default; no DLL, hook or driver is in the package.',
              'STILL TO COME: The control surfaces do not move yet.',
              'TESTED, with the 0.30 model and the same flight definition: AI on a dedicated server (runway takeoff and landing, catapult launch up to full fuel, '
              'arrested landings at 12 to 14 metric tons, an AI Hornet refueling), and by day in single player. '
              'NOT YET TESTED: at night, or watched by a player in multiplayer.',
              INSTALL],
    'v0.32': ['VMFA-224 MQ-25 Stingray AI tanker v0.32. Update of 0.31.',
              RULES,
              'NEW SINCE 0.31: The control surfaces move. Flaps and ailerons on the wing. The tail fins turn as a whole, in pitch, yaw and roll. '
              'Spoilers rise when the aircraft brakes in the pattern and on landing. '
              'The wing trailing edge now has the layout of the real aircraft: two panels on each side outboard of the fold, no inboard flap. '
              'The flight definition has a speed brake: the tanker joins the carrier pattern without an extra circle and stops shorter on the runway.',
              'KEPT FROM 0.31: The raised hook, the launch bar on the shuttle and the store turbine that spins whenever the aircraft is in the air. '
              'Folding wings, hook bay, and the extra static object with folded wings (Static > Structures). '
              'Runway and carrier operations: catapult launch and arrested landing. '
              'The fix for the DCS freeze on players\' PCs when an MQ-25 was near the ground. '
              'Banks up to 45 degrees in turns; with a receiver plugged in, the game holds it to gentle turns. '
              'Aircraft name V224_MQ25 and the liveries, so missions keep working. '
              'Normal hose and basket: prepared for a server-side hose animation, off by default; no DLL, hook or driver is in the package.',
              'TESTED, with the 0.30 model and the speed brake of this version: AI on a dedicated server, runway takeoff and landing, and an arrested landing on the first pass. '
              'NOT YET TESTED: this model has not been flown in the game yet, so nobody has seen the moving surfaces there. Also not at night, or watched by a player in multiplayer.',
              INSTALL],
    'v0.33': ['VMFA-224 MQ-25 Stingray AI tanker v0.33. Update of 0.32.',
              RULES,
              'NEW SINCE 0.32: The tail fins move in pitch and yaw only; they no longer move when the aircraft rolls. The border of the "DANGER ARRESTING HOOK" stencil is whole.',
              'KEPT FROM 0.32: Moving flaps, ailerons, tail fins and spoilers, and the speed brake. The raised hook, the launch bar on the shuttle and the store turbine that spins whenever the aircraft is in the air. '
              'Folding wings, hook bay, and the extra static object with folded wings (Static > Structures). '
              'Runway and carrier operations: catapult launch and arrested landing. '
              'The fix for the DCS freeze on players\' PCs when an MQ-25 was near the ground. '
              'Banks up to 45 degrees in turns; with a receiver plugged in, the game holds it to gentle turns. '
              'Aircraft name V224_MQ25 and the liveries, so missions keep working. '
              'Normal hose and basket: prepared for a server-side hose animation, off by default; no DLL, hook or driver is in the package.',
              'TESTED, with the 0.32 model and the same flight definition: flown by a player in single player, and an arrested landing by the AI on a dedicated server (first pass, wire 2, with the speed brake). '
              'NOT YET TESTED: this exact model has not flown yet. It differs from 0.32 only in the tail fins and the stencil. Also not at night, or watched by a player in multiplayer.',
              INSTALL],
}
