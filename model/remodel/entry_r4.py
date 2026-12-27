#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""R4 (carrier round): the ONE place that turns the mod's entry.lua text into the R4 text, MQ-25 only. NOTHING here writes the mod's file.
Every number has its reason in NOTES-lua.md. Three uses:
  (a) build_mq25_r_ozp.py imports packaged_entry() for the packaged copy (R3 and R4);
  (b) python3 entry_r4.py --diff [--shells] [--static]      unified diff against mod/V224_Drones/entry.lua, for the owner to approve;
  (c) python3 entry_r4.py --test-type NAME --shape SHAPE [--only KEY=VALUE ...] [--base r4|today] [--textures] [--liveries] [--shells] [--round R8|R7|R6|R5|R4] [--out FILE]
      a stand-alone plugin entry with one renamed copy of the MQ-25 (test server).
      KEY = a key of FLIGHT (cymax, v_land ...) or a DCS field of the finished type, dotted for inner ones (CAS_min, SFM_Data.aerodynamics.cx_gear,
      LandRWCategories, mechanimations.LaunchBar). VALUE = a Lua expression; nil removes the field; +KEY=VALUE adds one that is not there.
Rounds: the default is R6 (client hang fix and net_animation in). R7 = R6 + the speed brake (moves the spoilers). R8 = the R7 without the roll on the fins, live: FLIGHT and layout.py
as they are now (= R7's text). R4 to R7 are FROZEN in ROUNDS: their packages and server types rebuild unchanged.
Checks: eval_entry.py --prove."""
import argparse, difflib, importlib, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOD_ENTRY = ROOT / 'mod' / 'V224_Drones' / 'entry.lua'

# ------------------------------------------------------------------ numbers (values are Lua source text or numbers)
# Flight numbers: flight/FLIGHT-MODEL.md section 5 (revised). Flown once, run 8 (test type V224_MQ25LA): took off and landed.
FLIGHT = {
    'v_to': 60,               # V_take_off, m/s (was 70)
    'v_land': 52,             # V_land, m/s (was 70)
    'cas_min': 45,            # CAS_min, m/s (was 600)
    'aoa_to': 'math.rad(8)',  # AOA_take_off, rad (was 3 deg)
    'flaps_maneuver': 1.0,    # (was 0; 0.5 flown in run 8; 1.0 since 12-23 for the catapult: FLIGHT-MODEL.md section 3C)
    'cx_gear': 0.020,         # (was 0)
    'cx_flap': 0.060,         # (was 0)
    'cy_flap': 0.90,          # (was 0)
    'cya': 0.09,              # lift per degree (was 0.08)
    'cymax': 1.40,            # clean lift limit (was 1.2)
    'nmg': 60,                # idle rpm, % (was 40)
    'bank': 45,               # bank_angle_max, deg (was 30). H trapped on its first arrival with 45; the stock S-3B Tanker rolls to 45 on the same tanker legs (orchestrator, 12-23)
    'has_speedbrake': 'true',    # R7 (false in R6, whose model has no spoilers): argument 21 moves with it, measured on test type V224_MQ25J 12-23. The real aircraft has spoilers: SCOPE-CONTROL-SURFACES.md
    'cx_brk': 0.05,           # added drag, brake fully open (as J; 0 in R6)
}
# R4 and R5 as built on 2026-12-23: numbers written out, so that later changes above or in layout.py do not reach them. No hang fix. Same values for both rounds.
_R45 = dict(hangfix=False, flight={'v_to': 60, 'v_land': 52, 'cas_min': 45, 'aoa_to': 'math.rad(8)', 'flaps_maneuver': 1.0, 'cx_gear': 0.020, 'cx_flap': 0.060, 'cy_flap': 0.90,
                                   'cya': 0.09, 'cymax': 1.40, 'nmg': 60},
            numbers=dict(strokes={'nose': dict(direct=0.0, reversal=.30, normal=.20), 'main': dict(direct=0.0, reversal=.36, normal=.24)}, strokes_from='frozen R4 / R5', bar=0.80, tand=3.73,
                         wheels={'nose': 0.60, 'main': 0.80}, wheels_from='frozen R4 / R5', ground=-1.46, nose=(4.65, -1.66, 0.0), main=(-0.94, -1.70, 1.48)))
_R6 = dict(_R45, hangfix=True, flight=dict(_R45['flight'], bank=45, has_speedbrake='false', cx_brk=0))      # R6 as exported 2026-12-23: hang fix, bank 45, no speed brake; gear numbers as R4 / R5
_R7 = dict(_R6, flight=dict(_R6['flight'], has_speedbrake='true', cx_brk=0.05))      # R7 as exported 2026-12-23: R6 + the speed brake
ROUNDS = {'R4': _R45, 'R5': _R45, 'R6': _R6, 'R7': _R7, 'R8': None}                 # None = live: FLIGHT, layout.py, hang fix
STROKES_DEFAULT = {'direct': 0.0, 'reversal': 0.25, 'normal': 0.10}      # meters, positive here; used while layout.GEAR_STROKES does not exist
WHEEL_DEFAULT = {'nose': 0.42, 'main': 0.60}                              # today's Lua; used while layout.WHEEL_DIAMETER does not exist
# Client hang fix (flight/CLIENT-HANG.md; V224_MQ25F ran clean on his PC 2026-12-23). Lua source text of the finished DCS fields. Which one cures it is not known: keep all.
HANGFIX = {
    'engines_nozzles': '{ {pos = {-7.62, 0.12, 0}, elevation = 0, diameter = 0.9, exhaust_length_ab = 8.629, exhaust_length_ab_K = 0.76, smokiness_level = 0.02, engine_number = 1} }',
    'fires_pos': '{ {-0.5, 0.4, 0}, {-1.0, 0.45, 3.0}, {-1.0, 0.45, -3.0}, {-1.0, 0.5, 4.0}, {-1.0, 0.5, -4.0}, {-1.2, 0.8, 8.0}, {-1.2, 0.8, -8.0}, {-6.5, 0.4, 0.5}, {-6.5, 0.4, -0.5}, {-7.0, 0.4, 0.5}, {-7.0, 0.4, -0.5} }',
    'crew_members': '{ {ejection_seat_name = 0, drop_canopy_name = 0, pos = {5.8, 0.26, 0}, ejection_order = 1} }',
    'wing_tip_pos': '{-1.2, 1.07, 11.5}',
    'HumanRadio': '{frequency = 127.5, editable = true, minFrequency = 100.0, maxFrequency = 156.0, modulation = MODULATION_AM}',
}
# Sent to multiplayer clients (released by the hose session on the owner's word, 12-23): 72 store lamps, 950 slinky phase, 951 droop, 952 whip phase.
# NEVER 42, 43, 44 (the game drives them; listing them made the basket jitter), and no gear, carrier or control-surface argument: NOTES-lua.md.
NET_ANIMATION = (72, 950, 951, 952)
WRECK_FIRE = '{300, 2}'                                                  # shape_table_data[1].fire: seconds, size m (MQ-9, S-3B)
LAND_CATEGORIES = ('AircraftCarrier With Arresting Gear', 'AircraftCarrier')
TAKEOFF_CATEGORIES = ('AircraftCarrier With Catapult',)
BAR_TIMES = {'extend': 3.0, 'stage': 2.5, 'retract': 3.0, 'settle': 1.0, 'lift': 0.2}         # seconds
SHELL_CELLS = {'HOOK': 3, 'LAUNCH_BAR': 3, 'WHEEL_F': 3, 'WHEEL_L': 3, 'WHEEL_R': 3}         # name -> critical_damage; only with --shells


def die(msg): sys.exit('ERROR: ' + msg)


def num(v):
    """a number as Lua source, never '-0'"""
    if isinstance(v, str): return v
    s = f'{float(v):.6g}'
    return '0' if s == '-0' else s


def _layout():
    """layout.py, read again at every call: other workers append to it"""
    if str(HERE) not in sys.path: sys.path.insert(0, str(HERE))
    import layout
    return importlib.reload(layout)


def strokes():
    """({'nose': {'direct','reversal','normal'}, 'main': {...}} in meters, positive = travel up, source text). Accepts nested or flat key names, either sign."""
    raw = getattr(_layout(), 'GEAR_STROKES', None)
    out = {g: dict(STROKES_DEFAULT) for g in ('nose', 'main')}
    if raw is None: return out, 'DEFAULT of entry_r4.py: layout.GEAR_STROKES does not exist yet'
    flat = {}
    for k, v in raw.items():
        if isinstance(v, dict): flat.update({f'{k}_{q}': x for q, x in v.items()})
        else: flat[str(k)] = v
    seen = set()
    for k, v in flat.items():
        g = [x for x in ('nose', 'main') if x in k.lower()]
        q = [x for x in ('direct', 'rev', 'norm') if x in k.lower()]
        if len(g) != 1 or len(q) != 1 or isinstance(v, bool) or not isinstance(v, (int, float)): die(f'layout.GEAR_STROKES: cannot read {k!r} = {v!r} (want nose/main x direct/reversal/normal, meters)')
        name = {'direct': 'direct', 'rev': 'reversal', 'norm': 'normal'}[q[0]]
        if (g[0], name) in seen: die(f'layout.GEAR_STROKES gives {g[0]} {name} twice')
        seen.add((g[0], name)); out[g[0]][name] = abs(float(v))
    miss = [f'{g} {q}' for g in ('nose', 'main') for q in ('reversal', 'normal') if (g, q) not in seen]
    if miss: die(f'layout.GEAR_STROKES lacks {miss}')
    for g, s in out.items():
        if not 0 < s['normal'] < s['reversal'] <= 1.0: die(f'{g} strokes {s}: want 0 < normal < reversal <= 1 m')
    return out, 'layout.GEAR_STROKES'


def wheels():
    """({'nose': d, 'main': d} meters, source text)"""
    raw = getattr(_layout(), 'WHEEL_DIAMETER', None)
    if raw is None: return dict(WHEEL_DEFAULT), "DEFAULT of entry_r4.py (today's 0.42 / 0.60): layout.WHEEL_DIAMETER does not exist yet"
    if set(raw) != {'nose', 'main'} or not all(isinstance(v, (int, float)) and 0.2 <= v <= 1.5 for v in raw.values()): die(f'layout.WHEEL_DIAMETER: want dict(nose=, main=) in meters, got {raw!r}')
    return {k: float(v) for k, v in raw.items()}, 'layout.WHEEL_DIAMETER'


def defaults_used():
    """warnings: numbers that are still our defaults because layout.py does not have them"""
    return [f'{n}: {t}' for n, t in (('gear strokes', strokes()[1]), ('wheel diameters', wheels()[1])) if t.startswith('DEFAULT')]


def parked_attitude(nose_pos, main_pos, nose_normal, main_normal):
    """(pitch deg nose up, height of the origin above the ground m) that DCS gives a parked aircraft. pos = {x, y, z} as in the Lua, strokes as in the Lua (negative).
    Measured rule: each point sits its normal-weight stroke lower than the strut-extended wheel bottom. NOTES-lua.md "What *_gear_pos means"."""
    hn, hm = -nose_pos[1] + nose_normal, -main_pos[1] + main_normal
    slope = (hn - hm) / (nose_pos[0] - main_pos[0]); a = math.atan(slope)
    return math.degrees(a), (hm - main_pos[0] * slope) * math.cos(a)


def round_data(rnd):
    """(flight numbers, hang fix yes / no) of a round"""
    if rnd not in ROUNDS: die(f'round {rnd!r}: want one of {", ".join(ROUNDS)}')
    return (FLIGHT, True) if ROUNDS[rnd] is None else (ROUNDS[rnd]['flight'], ROUNDS[rnd]['hangfix'])


def numbers(rnd='R8'):
    """everything that comes from layout.py, checked (R4 to R7: the frozen numbers)"""
    round_data(rnd)
    if ROUNDS[rnd] is not None: return ROUNDS[rnd]['numbers']
    L = _layout(); s, src = strokes(); w, wsrc = wheels()
    if not 0 < L.LAUNCH_BAR_CONNECTED < 1: die('layout.LAUNCH_BAR_CONNECTED must lie between 0 and 1')
    if (L.ARG_LAUNCH_BAR, L.ARG_HOOK) != (85, 25): die('layout: launch bar / hook arguments are not 85 / 25')
    # DCS positions {forward, up, right}: the wheel bottom with the strut fully EXTENDED. The model's wheel bottoms are on GROUND_Z at the PARKED strut
    # value (orchestrator, 2026-12-23), so each point lies its own normal-weight stroke below GROUND_Z. NOTES-lua.md "What *_gear_pos means".
    return dict(strokes=s, strokes_from=src, bar=L.LAUNCH_BAR_CONNECTED, tand=L.TAND_GEAR_MAX, wheels=w, wheels_from=wsrc, ground=L.GROUND_Z,
                nose=(L.GEAR_NOSE['X'], L.GROUND_Z - s['nose']['normal'], L.GEAR_NOSE['y']), main=(L.GEAR_MAIN['X'], L.GROUND_Z - s['main']['normal'], L.GEAR_MAIN['y']))


# ------------------------------------------------------------------ text edits
def rep(s, a, b, n=1):
    if s.count(a) != n: die(f'entry.lua: expected {n} x {a[:90]!r}, found {s.count(a)}: the mod file changed, look before patching')
    return s.replace(a, b)


BLOCK = "drone{ name = 'V224_MQ25', "
TEMPLATE_HEAD = 'local function drone(d)\n'

# shared template drone(d): per-type overrides, the old value stays as the default (hunks 1-5 = flight/proposed_mq25.diff.txt, unchanged)
TEMPLATE = [
    ('d.fuel_rate, CAS_min = 600,', 'd.fuel_rate, CAS_min = d.cas_min or 600,'),
    ('V_take_off = d.v_to or 30, V_land = d.v_to or 30,', 'V_take_off = d.v_to or 30, V_land = d.v_land or d.v_to or 30,'),
    ('AOA_take_off = 3 / 57.3,', 'AOA_take_off = d.aoa_to or 3 / 57.3,'),
    ('flaps_maneuver = 0, range', 'flaps_maneuver = d.flaps_maneuver or 0, range'),
    ('cx_gear = 0, cx_flap = 0, cy_flap = 0, cx_brk = 0,', 'cx_gear = d.cx_gear or 0, cx_flap = d.cx_flap or 0, cy_flap = d.cy_flap or 0, cx_brk = d.cx_brk or 0,'),
    ('d.cx0 * r[2], 0.08, d.b, 0.0001, 1, 20, 1.2} end', 'd.cx0 * r[2], d.cya or 0.08, d.b, 0.0001, 1, 20, d.cymax or 1.2} end'),
    ('Nmg = 40, MinRUD = 0,', 'Nmg = d.nmg or 40, MinRUD = 0,'),
    # gear: d.strokes = {nose = {direct, reversal, normal}, main = {...}}, Lua signs. The main normal-weight stroke stays absent (nil) for every other type.
    ('nose_gear_amortizer_direct_stroke = 0, nose_gear_amortizer_reversal_stroke = d.gear_strokes and -0.15 or 0,',
     'nose_gear_amortizer_direct_stroke = d.strokes and d.strokes.nose.direct or 0, nose_gear_amortizer_reversal_stroke = d.strokes and d.strokes.nose.reversal or d.gear_strokes and -0.15 or 0,'),
    ('main_gear_amortizer_direct_stroke = 0, main_gear_amortizer_reversal_stroke = d.gear_strokes and -0.12 or 0,',
     'main_gear_amortizer_direct_stroke = d.strokes and d.strokes.main.direct or 0, main_gear_amortizer_reversal_stroke = d.strokes and d.strokes.main.reversal or d.gear_strokes and -0.12 or 0,'),
    ('nose_gear_amortizer_normal_weight_stroke = d.gear_strokes and -0.06 or 0, tand_gear_max = 0.577,',
     'nose_gear_amortizer_normal_weight_stroke = d.strokes and d.strokes.nose.normal or d.gear_strokes and -0.06 or 0, tand_gear_max = d.tand_gear_max or 0.577,\n'
     '\t\tmain_gear_amortizer_normal_weight_stroke = d.strokes and d.strokes.main.normal or nil,   -- R4: never set before; without it DCS leaves the main struts (arguments 4 / 6) at 0'),
]
TEMPLATE_R6 = [       # not in R4 / R5
    ('positioning = "BYNORMAL"; drawonmap = true;', 'positioning = "BYNORMAL"; drawonmap = true; fire = d.wreck_fire;'),   # nil = absent, as today, for every other type
    ('has_speedbrake = false,', 'has_speedbrake = d.has_speedbrake or false,'),
]
CELLS_AT = '\t\tDamage = verbose_to_dmg_properties(d.gear_strokes and {'
FOLD_AT = "\textra = {\n"
STATIC_AT = "\nplugin_done()"


# ---- R3 (moved here from build_mq25_r_ozp.py unchanged; the R3 package must stay byte-identical)
# (a) wing fold. Pattern = ED's S-3B, CoreMods/tech/HeavyMetalCore/Database/Aircraft/S-3B.lua l.130 (wing_type = FOLDED_WING) and l.261-264 (FoldableWings
# on argument 8, 6 / 30 s); CoreMods/aircraft/A-6E/Entry/A-6E.lua has the same, l.134 and l.533-537, with 10 / 20 s. Times 8 / 20 s: SCOPE-CARRIER.md stage 1.
# The lines go into `extra`, which drone() copies over its own fields, so they replace the template's wing_type = 0 for this type alone.
FOLD_LUA = '''\t\t-- remodel R3: folding wings, draw argument 8 (0 = spread, 1 = folded), as ED's S-3B.lua l.130 and l.261-264
\t\twing_type = FOLDED_WING,
\t\tmechanimations = {
\t\t\tFoldableWings = {
\t\t\t\t{Transition = {"Retract", "Extend"}, Sequence = {{C = {{"Arg", 8, "to", 0.0, "in", 8.0}}}}, Flags = {"Reversible"}},
\t\t\t\t{Transition = {"Extend", "Retract"}, Sequence = {{C = {{"Arg", 8, "to", 1.0, "in", 20.0}}}}, Flags = {"Reversible", "StepsBackwards"}},
\t\t\t},
\t\t},
'''
# (b) folded static with its own model. Pattern = CoreMods/tech/SouthAtlanticAssets/Entries/Static/farphides.lua l.1-29 (add_static). An aircraft plugin may
# declare one: CoreMods/aircraft/AJS37/entry.lua l.26 runs Entry/HBFARP.lua, which calls add_surface_unit (l.27, 59), before plugin_done() (l.28).
STATIC_LUA = '''
-- remodel R3: MQ-25 with folded wings as a static object for land (Static > Structures), own model mq25_folded.edm, as ED's farphides.lua l.1-29
do
\tlocal f = { ShapeName = "mq25_folded", Name = "V224_MQ25_folded", DisplayName = _("[V224] MQ-25 wings folded (static)"), Rate = 3, Life = 20 }
\tf.shape_table_data = {{ file = f.ShapeName, life = f.Life, username = f.Name, desrt = "self", classname = "lLandVehicle", positioning = "BYNORMAL" }}
\tf.isPutToWater = false
\tf.mapclasskey = "P0091000076"
\tf.attribute = {wsType_Static, wsType_Standing}
\tf.category = 'Fortification'
\tadd_surface_unit(f)
\tGT = nil
end
'''


def _clean(entry):
    if 'mechanimations' in entry or 'net_animation' in entry or 'add_surface_unit' in entry or 'RWCategories' in entry:
        die('the mod entry.lua already has mechanimations, net_animation, add_surface_unit or RWCategories: look at it before patching')


def _block(e):
    """(start, end) of the V224_MQ25 drone block"""
    if e.count(BLOCK) != 1: die('want exactly one V224_MQ25 block')
    i = e.index(BLOCK); j = e.find('\n\t} }\n', i)
    if j < 0 or e.find('\ndrone{', i, j) >= 0: die('the V224_MQ25 block does not end as expected')
    return i, j + len('\n\t} }\n')


def add_to_extra(e, lua):
    i, j = _block(e); b = e[i:j]
    if b.count(FOLD_AT) != 1: die('the V224_MQ25 block has no single `extra = {` line')
    return e[:i] + b.replace(FOLD_AT, FOLD_AT + lua) + e[j:]


def add_static(e):
    if e.count(STATIC_AT) != 1: die('want exactly one plugin_done()')
    return e.replace(STATIC_AT, STATIC_LUA + STATIC_AT)


def patch_r3(entry, fold, static):
    """insert the R3 lines; nothing that is there is changed"""
    _clean(entry)
    if fold: entry = add_to_extra(entry, FOLD_LUA)
    return add_static(entry) if static else entry


# ---- R4
def carrier_lua(N, hangfix):
    """carrier lines for `extra`; hangfix (R6 on): also the hang fix and net_animation"""
    c = num(N['bar']); t = {k: f'{v:.1f}' for k, v in BAR_TIMES.items()}
    cats = lambda names: '{ ' + ', '.join(f'{{Name = "{n}"}}' for n in names) + ' }'
    fold = FOLD_LUA.split('\t\tmechanimations = {\n')[1]                     # the R3 FoldableWings block and the closing line of mechanimations
    assert fold.endswith('\t\t},\n')
    fix = '\t\t-- client hang fix (flight/CLIENT-HANG.md): real values where the template has zeros, a point at the origin or nothing\n' + ''.join(f'\t\t{k} = {v},\n' for k, v in HANGFIX.items()) if hangfix else ''
    net = f'\t\tnet_animation = {{{", ".join(map(str, NET_ANIMATION))}}},   -- store lamps, baked hose shapes; never list 42, 43, 44\n' if hangfix else ''
    return fix + f'''\t\t-- remodel R4: carrier fields. Where they come from: model/remodel/NOTES-lua.md. The hook needs no Lua (draw argument 25, no stock file declares it).
\t\tLandRWCategories = {cats(LAND_CATEGORIES)},
\t\tTakeOffRWCategories = {cats(TAKEOFF_CATEGORIES)},
\t\tlaunch_bar_connected_arg_value = {c},   -- draw argument 85 in the catapult shuttle; 0 = bar stowed, 1 = fully down
\t\twing_type = FOLDED_WING or 2,             -- draw argument 8, 0 = spread, 1 = folded; ED's exported S-3B and E-2C tables show 2
\t\tmechanimations = {{
{fold[:-len(chr(9)*2 + '},' + chr(10))]}\t\t\tLaunchBar = {{   -- the six moves of ED's S-3B and E-2C, the times are ours
\t\t\t\t{{Transition = {{"Retract", "Extend"}}, Sequence = {{{{C = {{{{"ChangeDriveTo", "HydraulicGravityAssisted"}}, {{"VelType", 3}}, {{"Arg", 85, "to", 1.0, "in", {t['extend']}}}}}}}}}}},
\t\t\t\t{{Transition = {{"Retract", "Stage"}},  Sequence = {{{{C = {{{{"ChangeDriveTo", "HydraulicGravityAssisted"}}, {{"VelType", 3}}, {{"Arg", 85, "to", {c}, "in", {t['stage']}}}}}}}}}}},
\t\t\t\t{{Transition = {{"Any", "Retract"}},    Sequence = {{{{C = {{{{"ChangeDriveTo", "Hydraulic"}}, {{"VelType", 2}}, {{"Arg", 85, "to", 0.0, "in", {t['retract']}}}}}}}}}}},
\t\t\t\t{{Transition = {{"Extend", "Stage"}},   Sequence = {{{{C = {{{{"ChangeDriveTo", "Mechanical"}}, {{"Arg", 85, "from", 1.0, "to", {c}, "in", {t['settle']}}}}}}}}}}},
\t\t\t\t{{Transition = {{"Stage", "Pull"}},     Sequence = {{{{C = {{{{"ChangeDriveTo", "Mechanical"}}, {{"Arg", 85, "from", {c}, "to", {c}, "in", 1.0}}}}}}}}}},
\t\t\t\t{{Transition = {{"Stage", "Extend"}},   Sequence = {{{{C = {{{{"ChangeDriveTo", "Mechanical"}}, {{"Arg", 85, "from", {c}, "to", 1.0, "in", {t['lift']}}}}}}}}}}},
\t\t\t}},
\t\t}},
''' + net


# R8 and later are public: no machine, server or home path of ours in the text. Comments are rewritten, never code; what is left then stops the build.
PRIVATE = re.compile(r'/home/|~/|192\.168\.|[\w.+-]+@[\w-]+\.\w', re.I)          # add the names of your own machines here
SCRUB = [(re.compile(r'(?:/home/\w+|~)/[\w./-]*'), 'the project folder')]
_TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|--[^\n]*')       # a string is stepped over, so a -- inside one is not a comment


def scrub(text):
    """the text with private names taken out of its comments; strings and code stay as they are"""
    def one(m):
        c = m[0]
        if not c.startswith('--'): return c
        for a, b in SCRUB: c = c.replace(a, b) if isinstance(a, str) else a.sub(b, c)
        return c
    out = _TOKEN.sub(one, text); guard(out, 'the entry.lua text'); return out


def guard(text, what):
    hit = [(text.count('\n', 0, m.start())+1, m[0]) for m in PRIVATE.finditer(text)]
    if hit: die(f'{what} names something of ours (line, word): {hit[:5]}')


def apply_r4(src, shells=False, static=False, rnd='R6'):
    """the mod's entry.lua text (whole, or cut down to the MQ-25) -> the text of a carrier round (R4, R5, R6)"""
    _clean(src); N = numbers(rnd); flight, hangfix = round_data(rnd); e = src
    a, b = e.index(TEMPLATE_HEAD), e.index('\n\tadd_aircraft(t)\nend\n'); T = e[a:b]
    for old, new in TEMPLATE + (TEMPLATE_R6 if hangfix else []): T = rep(T, old, new)
    if shells:
        T = rep(T, CELLS_AT, '\t\tDamage = verbose_to_dmg_properties(d.carrier_cells and {   -- R4: the gear types\' cells + hook, launch bar, wheels; the model must have shells of the same names\n@@CELLS@@\n\t\t} or d.gear_strokes and {')
        i = T.index('or d.gear_strokes and {'); i = T.index('\n', i) + 1; j = T.index('\n\t\t} or {', i)
        T = rep(T, '@@CELLS@@', T[i:j] + '\n\t\t\t\t' + ', '.join(f'["{k}"] = {{critical_damage = {v}}}' for k, v in SHELL_CELLS.items()) + ',')
    e = e[:a] + T + e[b:]

    i, j = _block(e); B = e[i:j]
    F = {k: num(v) for k, v in flight.items()}
    BRAKE = f"\n\thas_speedbrake = {F['has_speedbrake']}, cx_brk = {F['cx_brk']}," if 'cx_brk' in F else ''
    B = rep(B, 'bank = 30, v_to = 70,\n', f"""bank = {F.get('bank', 30)}, v_to = {F['v_to']},
\t-- R4 landing and carrier numbers (flight/FLIGHT-MODEL.md section 5): speeds m/s, coefficients on the 45 m2 reference area
\t{', '.join(f'{k} = {F[k]}' for k in ('v_land', 'cas_min', 'aoa_to', 'flaps_maneuver'))},
\t{', '.join(f'{k} = {F[k]}' for k in ('cx_gear', 'cx_flap', 'cy_flap', 'cya', 'cymax', 'nmg'))},{BRAKE}
""")
    pos = lambda p: '{' + ', '.join(num(x) for x in p) + '}'
    g = lambda s: '{' + ', '.join(f'{k} = {num(-s[k])}' for k in ('direct', 'reversal', 'normal')) + '}'
    fire = f'\n\twreck_fire = {WRECK_FIRE},' if hangfix else ''
    m = re.search(r'nose_gear = \{4\.65, -1\.25, 0\}, main_gear = \{-0\.94, -1\.16, 1\.48\}, nose_wheel = 0\.42, main_wheel = 0\.60, gear_strokes = true,[^\n]*\n', B)
    if not m: die('the V224_MQ25 gear line is not what it was')
    B = B[:m.start()] + f"""nose_wheel = {num(N['wheels']['nose'])}, main_wheel = {num(N['wheels']['main'])}, gear_strokes = true,
\t-- R4: wheel BOTTOMS with the struts fully extended (was: wheel axles) = 1.46 + normal-weight stroke; DCS parks the aircraft that stroke lower, so the origin stands 1.46 m up. Strokes in m, negative = up.
\tnose_gear = {pos(N['nose'])}, main_gear = {pos(N['main'])}, tand_gear_max = {num(N['tand'])},
\tstrokes = {{ nose = {g(N['strokes']['nose'])}, main = {g(N['strokes']['main'])} }},{' carrier_cells = true,' if shells else ''}{fire}
""" + B[m.end():]
    e = add_to_extra(e[:i] + B + e[j:], carrier_lua(N, hangfix)); e = add_static(e) if static else e
    return scrub(e) if ROUNDS[rnd] is None else e                    # the frozen rounds stay as they were exported


# ------------------------------------------------------------------ the packaged copy (cut-down copied from release/build_mq25_ozp.py)
def make_entry(src, ver):
    lines = src.split('\n'); out = []; i = 0
    while i < len(lines):
        l = lines[i]
        if re.match(r"^from\((SHAHED|MOH), ", l): i += 1; continue
        if re.match(r"^(drone\{|local (SHAHED|MOH) = \{)", l) and "name = 'V224_MQ25'" not in l:
            depth = l.count('{') - l.count('}'); i += 1
            while depth > 0 and i < len(lines): depth += lines[i].count('{') - lines[i].count('}'); i += 1
            continue
        if re.match(r"^drone\(MOH\)|^local function from\(", l):
            if l.startswith('local function from('):
                while i < len(lines) and lines[i].rstrip() != 'end': i += 1
            i += 1; continue
        out.append(l); i += 1
    entry = '\n'.join(out)
    info = (f'MQ-25 Stingray AI tanker - REMODEL TEST {ver}: new airframe model (real shape, landing gear with doors, '
            'Cobham store), same hose and refueling behavior')
    return header(entry, 'V224 MQ-25 TEST', 'V224 MQ-25 Stingray (TEST)', ver, info)


def header(entry, plugin, display, ver, info):
    for pat, new in (
            (r'declare_plugin\("V224 Drones",', f'declare_plugin("{plugin}",'),
            (r'displayName   = _\("V224 Drones"\)', f'displayName   = _("{display}")'),
            (r'shortName     = "V224 Drones"', f'shortName     = "{plugin}"'),
            (r'version       = "[^"]+"', f'version       = "{ver}"'),
            (r'info          = _\("[^"]*"\)', f'info          = _("{info}")')):
        entry, n = re.subn(pat, lambda m: new, entry, count=1)
        if n != 1: die(f'mod entry.lua: nothing matches {pat!r}')
    return entry


def packaged_entry(src, ver, rnd, fold, static, shells=False, carrier_round='R6'):
    """(plain cut-down, packaged text). rnd 'r3' = as the R3 package was made; 'r4' = the text of a carrier round (R4, R5, R6)"""
    plain = make_entry(src, ver)
    if rnd == 'r3':
        if shells: die('the hook / launch bar / wheel cells belong to R4')
        return plain, patch_r3(plain, fold, static)
    if not fold: die('R4 without a folding wing: the model has no ar_mq25_wing_tail_fold_L')
    return plain, apply_r4(plain, shells, static, carrier_round)


# ------------------------------------------------------------------ stand-alone test type
def test_type(src, name, shape, only=(), base='r4', shells=False, textures=False, liveries=False, rnd='R6'):
    if not re.fullmatch(r'V224_[A-Za-z0-9_]+', name) or name == 'V224_MQ25': die('--test-type: a name of its own, V224_ + letters, digits, _')
    if not re.fullmatch(r'[a-z0-9_]+', shape) or shape in ('mq25', 'mq25_folded'): die('--shape: lower case letters, digits, _; not mq25 (DCS keys aircraft data on the shape file)')
    e = apply_r4(src, shells, rnd=rnd) if base == 'r4' else src
    e = make_entry(e, '0.1-test'); lines, block = [], []
    keys = set(round_data(rnd)[0]) if base == 'r4' else set()
    for o in only:
        k, eq, v = o.partition('='); k = k.strip(); v = v.strip(); add = k.startswith('+'); k = k[add:]
        if not eq or not v or '\n' in v or not re.fullmatch(r'[A-Za-z_]\w*(\.\w+)*', k): die(f'--only {o!r}: want KEY=VALUE')
        if k in keys and not add:
            if v == 'nil': die(f'--only {o!r}: use the DCS field name with nil')
            block.append((k, v)); continue
        path = ''.join(f'[{p}]' if p.isdigit() else f'["{p}"]' for p in k.split('.'))
        # a field that is not there is a typing error, unless +KEY says it is new on purpose
        lines.append(('' if add else f'\tassert(t{path} ~= nil, "--only {k}: this type has no such field"); ').lstrip('\t').join(('\t', f't{path} = {v}')))
    i, j = _block(e); B = e[i:j]
    B = rep(B, BLOCK + "display = '[V224] MQ-25 Stingray (tanker)', shape = 'mq25',", f"drone{{ name = '{name}', display = '[V224 TEST] {name}', shape = '{shape}',")
    for k, v in block:
        B, n = re.subn(rf'(?<![\w.]){k} = (?:math\.rad\([^)]*\)|[^,\n]+),', lambda m: f'{k} = {v},', B)
        if n != 1: die(f'--only {k}: found {n} times in the block')
    e = e[:i] + B + e[j:]
    if lines: e = rep(e, '\n\tadd_aircraft(t)\nend\n', '\n\t-- --only overrides of this test type\n' + '\n'.join(lines) + '\n\tadd_aircraft(t)\nend\n')
    note = f'TEST ONLY: one renamed copy of the MQ-25 ({name}, {"R4 numbers" if base == "r4" else "today numbers"}). Delete this folder after the run.'
    for pat, new in ((r'declare_plugin\("[^"]*"', f'declare_plugin("{name} TEST"'), (r'displayName   = _\("[^"]*"\)', f'displayName   = _("{name} TEST")'),
                     (r'shortName     = "[^"]*"', f'shortName     = "{name} TEST"'), (r'info          = _\("[^"]*"\)', f'info          = _("{note}")')):
        e, n = re.subn(pat, lambda m: new, e, count=1)
        if n != 1: die(f'test type: nothing matches {pat!r}')
    if not textures:       # as the hose session's landing test: a server draws nothing
        e = rep(e, 'mount_vfs_texture_path(current_mod_path .. "/Textures")\n', '')
    if len(re.findall(r'mount_vfs_liveries_path\([^\n]*\n', e)) != 1: die('test type: no livery mount line')
    if not liveries: e = re.sub(r'mount_vfs_liveries_path\([^\n]*\n', '', e)      # liveries are keyed on the type name; a server needs none
    return f'-- {name}: {note}\n-- Built by model/remodel/entry_r4.py --test-type; base {base}, shape {shape}.edm, --only {list(only) or "nothing"}\n' + e


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument('--diff', action='store_true'); what.add_argument('--text', action='store_true', help='the whole R4 text'); what.add_argument('--test-type', metavar='NAME')
    ap.add_argument('--shape'); ap.add_argument('--only', nargs='+', action='extend', default=[], metavar='KEY=VALUE')
    ap.add_argument('--base', choices=('r4', 'today'), default='r4'); ap.add_argument('--textures', action='store_true', help='keep the Textures mount (for a client)')
    ap.add_argument('--liveries', action='store_true', help='keep the Liveries mount (for a client; folders Liveries/<NAME>/<livery>)')
    ap.add_argument('--shells', action='store_true', help='damage cells ' + ', '.join(SHELL_CELLS) + ': only with a model that has those collision shells')
    ap.add_argument('--static', action='store_true', help='with --diff / --text: also the folded static (needs Shapes/mq25_folded.edm)')
    ap.add_argument('--round', choices=tuple(ROUNDS), default='R6', help='R8 = now; R7 = frozen, the same text; R6 = frozen as exported (default); R4 / R5 = frozen, without the client hang fix')
    ap.add_argument('--out', type=Path)
    a = ap.parse_args(); src = MOD_ENTRY.read_bytes().decode('utf-8')
    if a.test_type:
        if not a.shape: die('--test-type needs --shape')
        if a.static: die('--static does not go with --test-type')
        if a.base == 'today' and a.shells: die('--shells needs --base r4')
        out = test_type(src, a.test_type, a.shape, a.only, a.base, a.shells, a.textures, a.liveries, a.round)
    else:
        if a.only or a.shape: die('--only and --shape belong to --test-type')
        out = apply_r4(src, a.shells, a.static, a.round)
        if a.diff: out = ''.join(difflib.unified_diff(src.splitlines(True), out.splitlines(True), 'a/mod/V224_Drones/entry.lua', 'b/mod/V224_Drones/entry.lua'))
    if a.base == 'r4' and a.round == 'R8':
        for w in defaults_used(): print('WARNING', w, file=sys.stderr)
    if a.out:
        if (ROOT / 'mod') in a.out.resolve().parents: die('never into mod/')
        a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_bytes(out.encode('utf-8')); print('wrote', a.out, file=sys.stderr)
    else: sys.stdout.write(out)


if __name__ == '__main__': main()
