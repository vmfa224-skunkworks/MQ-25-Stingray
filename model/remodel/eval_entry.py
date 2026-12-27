#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Load an aircraft entry.lua with stub DCS functions (Lua 5.1, the game's version) and print every declared type, every field, sorted.
  python3 eval_entry.py FILE [--type NAME]        the dump
  python3 eval_entry.py --compare A B             fields that differ, per type (exit 1 when something differs)
  python3 eval_entry.py --prove [--out DIR]       the R4 proof: (a) loads, (b) other types identical, (c) MQ-25 changes = the intended list, (p) parked attitude, (d) test types,
                                                  (r) the frozen R4 / R5 texts and the default = V224_MQ25H,
                                                  (e) packaged copy: R3 byte-identical to the shipped R3 package, R4 = the same MQ-25 as (c)
A name the file uses and the stubs do not define evaluates to its own name (as LOOK_BAD -> "LOOK_BAD"). This is not DCS: it proves the text, not the behavior."""
import argparse, math, re, subprocess, sys, tempfile
from pathlib import Path

LUA = r'''
local unknown = {}
setmetatable(_G, {__index = function(_, k) if NIL and NIL[k] then return nil end unknown[k] = true return k end})
NIL = {}; for k in (arg[2] or ''):gmatch('[^,]+') do NIL[k] = true end
rawset(_G, '_', function(s) return s end)
declare_plugin = function(n, t) print('PLUGIN\t' .. n) end; plugin_done = function() print('DONE\t1') end
mount_vfs_model_path = function(p) print('MOUNT\tmodel ' .. p) end; mount_vfs_texture_path = function(p) print('MOUNT\ttexture ' .. p) end
mount_vfs_liveries_path = function(p) print('MOUNT\tliveries ' .. p) end
aircraft_task = function(x) return {task = x} end; verbose_to_dmg_properties = function(t) return t end
makeAirplaneCanopyGeometry = function(...) return {...} end; pylon = function(...) return {...} end
current_mod_path = 'MODPATH'
local function key(k) return (type(k) == 'number' and string.format('%05d', k) or tostring(k)) end
local function dump(name, path, v)
  if type(v) == 'table' then
    local ks = {} for k in pairs(v) do ks[#ks + 1] = k end
    table.sort(ks, function(a, b) return key(a) < key(b) end)
    if #ks == 0 then print('F\t' .. name .. '\t' .. path .. '\t{}') end
    for _, k in ipairs(ks) do dump(name, path == '' and tostring(k) or path .. '.' .. tostring(k), v[k]) end
  else
    local s = type(v) == 'number' and string.format('%.15g', v) or type(v) == 'string' and string.format('%q', v):gsub('\n', 'n') or tostring(v)
    print('F\t' .. name .. '\t' .. path .. '\t' .. s)
  end
end
add_aircraft = function(t) print('TYPE\t' .. t.Name) dump(t.Name, '', t) end
add_surface_unit = function(t) print('TYPE\tstatic:' .. t.Name) dump('static:' .. t.Name, '', t) end
dofile(arg[1])
for k in pairs(unknown) do print('GLOBAL\t' .. k) end
'''


def load(text, undefined=()):
    """dict(types={name: {path: value}}, order=[names], plugin, done, mounts, globals); ValueError when the file does not load"""
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'eval.lua').write_text(LUA); f = Path(d) / 'entry.lua'
        f.write_bytes(text if isinstance(text, bytes) else text.encode('utf-8'))
        r = subprocess.run(['lua5.1', f'{d}/eval.lua', str(f), ','.join(undefined)], capture_output=True, text=True)
    if r.returncode: raise ValueError(r.stderr.strip().replace(d + '/', ''))
    o = dict(types={}, order=[], plugin=[], done=0, mounts=[], globals=[])
    for l in r.stdout.splitlines():
        k, _, rest = l.partition('\t')
        if k == 'TYPE':
            if rest in o['types']: raise ValueError(f'type {rest} declared twice')
            o['types'][rest] = {}; o['order'].append(rest)
        elif k == 'F': n, p, v = rest.split('\t', 2); o['types'][n][p] = v
        elif k == 'PLUGIN': o['plugin'].append(rest)
        elif k == 'DONE': o['done'] += 1
        elif k == 'MOUNT': o['mounts'].append(rest)
        elif k == 'GLOBAL': o['globals'].append(rest)
    o['globals'].sort()
    if len(o['plugin']) != 1 or o['done'] != 1: raise ValueError('want one declare_plugin and one plugin_done')
    return o


def diff(a, b):
    """{path: (old or None, new or None)}"""
    return {p: (a.get(p), b.get(p)) for p in sorted(set(a) | set(b)) if a.get(p) != b.get(p)}


def show(d, w=62):
    for p, (o, n) in d.items(): print(f'    {p:{w}} {"(absent)" if o is None else o:>18} -> {"(absent)" if n is None else n}')


def prove(outdir=None):
    import entry_r4 as R
    src = R.MOD_ENTRY.read_bytes().decode('utf-8'); bad = []; N = R.numbers("R6")
    def check(ok, text):
        print(('ok    ' if ok else 'FAIL  ') + text)
        if not ok: bad.append(text)
    keep = lambda name, text: outdir and (outdir.mkdir(parents=True, exist_ok=True), (outdir / name).write_text(text))
    print(f'mod file {R.MOD_ENTRY}\ngear strokes: {N["strokes_from"]} {N["strokes"]}\nlaunch bar connected {N["bar"]}, tand_gear_max {N["tand"]}, gear points {N["nose"]} {N["main"]}\nwheel diameters: {N["wheels_from"]} {N["wheels"]}\n')
    for w in R.defaults_used(): print('WARNING', w)
    M = load(src)

    # ---- intended result, written from the numbers, independent of the patched text
    f = lambda v: f'{v:.15g}'
    want = {'V_take_off': 60, 'V_land': 52, 'CAS_min': 45, 'AOA_take_off': math.radians(8), 'flaps_maneuver': 0.5}
    F = R.round_data("R6")[0]; want.update(V_take_off=F['v_to'], V_land=F['v_land'], CAS_min=F['cas_min'], flaps_maneuver=F['flaps_maneuver'], bank_angle_max=F['bank'], has_speedbrake=str(F['has_speedbrake']))
    if F['aoa_to'] != 'math.rad(8)': want['AOA_take_off'] = None                    # any other angle: only "changed" is checked
    aero, eng = 'SFM_Data.aerodynamics.', 'SFM_Data.engine.'
    want.update({aero + k: F[k] for k in ('cx_gear', 'cx_flap', 'cy_flap', 'cx_brk')}); want[eng + 'Nmg'] = F['nmg']
    for i in range(1, 7): want[f'{aero}table_data.{i}.3'] = F['cya']; want[f'{aero}table_data.{i}.8'] = F['cymax']
    for g in ('nose', 'main'):
        s = N['strokes'][g]; want[f'{g}_gear_pos.2'] = -(1.46 + s['normal']); want[f'{g}_gear_wheel_diameter'] = N['wheels'][g]
        want[f'{g}_gear_amortizer_reversal_stroke'] = -s['reversal']; want[f'{g}_gear_amortizer_normal_weight_stroke'] = -s['normal']
        if s['direct']: want[f'{g}_gear_amortizer_direct_stroke'] = -s['direct']
    want['tand_gear_max'] = N['tand']; want['launch_bar_connected_arg_value'] = N['bar']; want['wing_type'] = '"FOLDED_WING"'
    for fld, names in (('LandRWCategories', R.LAND_CATEGORIES), ('TakeOffRWCategories', R.TAKEOFF_CATEGORIES)):
        want.update({f'{fld}.{i}.Name': f'"{n}"' for i, n in enumerate(names, 1)})
    # client hang fix, typed here on purpose and not read from entry_r4.HANGFIX
    flat = lambda p, v: {p: v} if not isinstance(v, (list, dict)) else {k: x for q, w in (v.items() if isinstance(v, dict) else enumerate(v, 1)) for k, x in flat(f'{p}.{q}', w).items()}
    want.update(flat('engines_nozzles', [dict(diameter=0.9, exhaust_length_ab=8.629, exhaust_length_ab_K=0.76, smokiness_level=0.02)]))
    want.update(flat('fires_pos', [[-.5, .4, 0], [-1, .45, 3], [-1, .45, -3], [-1, .5, 4], [-1, .5, -4], [-1.2, .8, 8], [-1.2, .8, -8], [-6.5, .4, .5], [-6.5, .4, -.5], [-7, .4, .5], [-7, .4, -.5]]))
    want.update(flat('crew_members', [dict(ejection_seat_name=0, drop_canopy_name=0, pos=[5.8, .26, 0], ejection_order=1)])); want['crew_members'] = None      # was {}, printed as one value
    want.update(flat('wing_tip_pos', [-1.2, 1.07, 11.5])); want.update(flat('shape_table_data.1.fire', [300, 2]))
    want.update(flat('HumanRadio', dict(frequency=127.5, editable='true', minFrequency=100, maxFrequency=156, modulation='"MODULATION_AM"')))
    want.update(flat('net_animation', [72, 950, 951, 952]))                        # 42, 43, 44 must never be here
    old = M['types']['V224_MQ25']
    want = {k: v if isinstance(v, str) or v is None else f(v) for k, v in want.items()}
    want = {k: v for k, v in want.items() if v is None or old.get(k) != v}           # a value equal to today's is no change

    results = {}
    for shells in (False, True):
        for static in (False, True):
            tag = f'shells {"on" if shells else "off"}, static {"on" if static else "off"}'
            text = R.apply_r4(src, shells, static); r = load(text); results[shells, static] = r
            check(True, f'(a) R4 text loads [{tag}]: {len(r["types"])} types')
            if not shells and not static: keep('entry_r4_full.lua', text)
            others = [t for t in M['order'] if t != 'V224_MQ25']
            ch = [t for t in others if M['types'][t] != r['types'].get(t)]; new = [t for t in r['order'] if t not in M['types']]
            check(not ch and new == (['static:V224_MQ25_folded'] if static else []) and [t for t in r['order'] if t in M['types']] == M['order'],
                  f'(b) {len(others)} other types identical, same order; changed {ch or "none"}, new {new or "none"}')
            d = diff(old, r['types']['V224_MQ25'])
            w = dict(want)
            if shells: w.update({f'Damage.{k}.critical_damage': str(v) for k, v in R.SHELL_CELLS.items()})
            mech = {k for k in d if k.startswith('mechanimations.')}; got = {k: v for k, v in d.items() if k not in mech}
            wrong = sorted(k for k in set(got) | set(w) if k not in got or k not in w or (w[k] is not None and got[k][1] != w[k]))
            check(not wrong, f'(c) V224_MQ25: {len(got)} changed values = the intended {len(w)}, plus the mechanimations table ({len(mech)} values); wrong {wrong or "none"}')
            check({k.split('.')[1] for k in mech} == {'FoldableWings', 'LaunchBar'} and all(d[k][0] is None for k in mech), '    mechanimations holds FoldableWings and LaunchBar only, and is new')
            if not shells and not static: first = (got, mech, d)
    got, mech, d = first
    print('\n    (c) every changed value of V224_MQ25 (shells off), mechanimations summarized below'); show(got)
    T = results[False, False]['types']['V224_MQ25']; bar = {}
    for k in sorted(mech): bar.setdefault(tuple(k.split('.')[1:3]), []).append(T[k].strip('"') if not k.endswith('Flags') else '')
    for (n, i) in bar:
        tr = [T[f'mechanimations.{n}.{i}.Transition.{q}'].strip('"') for q in (1, 2)]
        ops = []; q = 1; base = f'mechanimations.{n}.{i}.Sequence.1.C.'
        while f'{base}{q}.1' in T:
            row = []; z = 1
            while f'{base}{q}.{z}' in T: row.append(T[f'{base}{q}.{z}'].strip('"')); z += 1
            ops.append(' '.join(row)); q += 1
        print(f'    {n:14} {tr[0]:>8} -> {tr[1]:8} {"; ".join(ops)}')
    print()

    u = load(R.apply_r4(src), undefined=('FOLDED_WING',))['types']['V224_MQ25']
    check(u['wing_type'] == '2', 'wing_type is 2 when the game does not define FOLDED_WING')
    extra = sorted(set(results[False, False]['globals']) - set(M['globals'])); check(extra == ['FOLDED_WING', 'MODULATION_AM'], f'game names used by the R4 text and not by the mod file: {extra}')

    # ---- (p) parked attitude: the rule against three logged aircraft, then ours from the DECLARED fields
    print()
    for who, args, lp, lh, tol in (('S-3B Tanker', ((4.819, -2.48294, 0), (-1.023, -2.25417, 1.8614), -.4289, -.4021), 1.98, 1.89, .01),
                                   ('C-2A', ((6.01, -2.00, 0), (-.90, -2.15, 3.141), -.10, -.12), -1.08, 2.0, .05), ('MQ-25 today', ((4.65, -1.25, 0), (-.94, -1.16, 1.48), -.06, 0), .31, 1.2, .05)):
        pi, h = R.parked_attitude(*args); check(abs(pi - lp) < .01 and abs(h - lh) <= tol + 1e-9, f'(p) rule on {who}: {pi:.2f} deg, {h:.3f} m; logged {lp:.2f} deg, {lh} m')
    P = lambda t, g: tuple(float(t[f'{g}_gear_pos.{i}']) for i in (1, 2, 3)); Q = lambda t, g: float(t[f'{g}_gear_amortizer_normal_weight_stroke'])
    for label, t in (('R4 MQ-25', results[False, False]['types']['V224_MQ25']),):
        pi, h = R.parked_attitude(P(t, 'nose'), P(t, 'main'), Q(t, 'nose'), Q(t, 'main')); sn, sm = N['strokes']['nose']['normal'], N['strokes']['main']['normal']
        # both wheel bottoms on y -1.46 when parked: the difference of the two points must be exactly the difference of the two strokes, so pitch 0
        imp = math.degrees(math.atan(((-P(t, 'nose')[1] - sn) - (-P(t, 'main')[1] - sm)) / (P(t, 'nose')[0] - P(t, 'main')[0])))
        check(abs(h - 1.46) <= .01 and abs(pi - imp) < .01 and abs(pi) < .01, f'(p) {label} parked: pitch {pi:.3f} deg (implied by strokes {sn} / {sm}: {imp:.3f}), origin {h:.3f} m above the ground (want 0 deg, 1.46 +-0.01 m)')
        for g, s in N['strokes'].items(): print(f'      {g}: parked strut argument {s["normal"] / s["reversal"]:.3f}, wheel bottom extended {P(t, g)[1]:.3f}, parked {P(t, g)[1] + s["normal"]:.3f}, fully compressed {P(t, g)[1] + s["reversal"]:.3f}')
    print()

    # ---- (d) test types
    R4 = results[False, False]['types']['V224_MQ25']; ident = {'Name', 'DisplayName', 'Shape', 'shape_table_data.1.file', 'shape_table_data.1.username'}
    cases = [('V224_MQ25T1', 'mq25t1', [], 'r4', {}), ('V224_MQ25T2', 'mq25t2', ['cymax=1.3', 'aoa_to=math.rad(7)', 'V_land=55', 'SFM_Data.aerodynamics.cx_gear=0.03', 'LandRWCategories.2=nil', 'mechanimations.LaunchBar=nil'], 'r4', None),
             ('V224_MQ25T3', 'mq25t3', ['CAS_min=45', '+TakeOffRWCategories={{Name="AircraftCarrier With Catapult"}}'], 'today', {'CAS_min', 'TakeOffRWCategories.1.Name'})]
    for name, shape, only, base, exp in cases:
        text = R.test_type(src, name, shape, only, base); r = load(text); keep(f'entry_{name}.lua', text)
        ref = R4 if base == 'r4' else old; dd = diff(ref, r['types'].get(name, {})); rest = {k for k in dd if k not in ident}
        if exp is None: exp = {'AOA_take_off', 'V_land', aero + 'cx_gear', 'LandRWCategories.2.Name'} | {f'{aero}table_data.{i}.8' for i in range(1, 7)} | {k for k in R4 if k.startswith('mechanimations.LaunchBar.')}
        check(r['order'] == [name] and rest == set(exp) and ident <= set(dd), f'(d) test type {name} (base {base}, --only {only or "nothing"}): alone in its plugin "{r["plugin"][0]}", differs in name / shape and {len(rest)} value(s), as asked')
        if 0 < len(rest) < 5: show({k: dd[k] for k in rest})
    r = load(R.test_type(src, 'V224_MQ25T4', 'mq25t4', [], 'r4', shells=True))
    check(diff(results[True, False]['types']['V224_MQ25'], r['types']['V224_MQ25T4']).keys() == ident, '(d) test type with --shells = the R4 MQ-25 with shells, renamed')
    for label, args in (('unknown field', ('V224_MQ25X', 'mq25x', ['V_lnd=50'])), ):
        try: load(R.test_type(src, *args)); check(False, f'(d) {label} is refused')
        except ValueError as x: check('no such field' in str(x), f'(d) {label} is refused')

    # ---- (r) rounds
    for rd, typ, shape, only in (('R4', 'V224_MQ25C', 'mq25c', []), ('R4', 'V224_MQ25CH', 'mq25ch', ['flaps_maneuver=0.5']), ('R5', 'V224_MQ25D', 'mq25d', []), ('R5', 'V224_MQ25DH', 'mq25dh', ['flaps_maneuver=0.5'])):
        p = R.HERE / f'out_{rd.lower()}/servertest/{typ}/entry.lua'
        check(R.test_type(src, typ, shape, only, 'r4', True, rnd=rd).encode() == p.read_bytes(), f'(r) round {rd}: {typ} byte-identical to {p.relative_to(R.ROOT)}')
    H = load((R.ROOT / 'flight/hangfix/servertype/V224_MQ25H/entry.lua').read_bytes())['types']['V224_MQ25H']; mine = load(R.test_type(src, 'V224_MQ25H', 'mq25h', [], 'r4', True))['types']['V224_MQ25H']
    d = diff(H, mine); net = {k: d.pop(k)[1] for k in list(d) if k.startswith('net_animation')}
    check(not d and list(net.values()) == ['72', '950', '951', '952'], f'(r) default R6 test type against V224_MQ25H as flown (hang fix, lights on, bank 45): {len(mine)} values, differs in {d or "nothing but net_animation"}')
    text = R.test_type(src, 'V224_MQ25J', 'mq25j', ['has_speedbrake=true', 'cx_brk=0.05', 'bank=45'], 'r4', True); J = load((R.ROOT / 'flight/hangfix/servertype/V224_MQ25J/entry.lua').read_bytes())['types']['V224_MQ25J']
    check(all(k.startswith('net_animation') for k in diff(J, load(text)['types']['V224_MQ25J'])), '(r) FLIGHT keys has_speedbrake / cx_brk give V224_MQ25J (but for net_animation)')

    import hashlib
    for what, text, md in (('packaged R6 entry', R.packaged_entry(src, 'R6', 'r4', True, True, True, 'R6')[1], '2892026ad683687c9040f4b058730cc0'), ('whole R6 text', R.apply_r4(src, True, True, 'R6'), '570c02e06d44192cea5fd5e31a894f5f')):
        check(hashlib.md5(text.encode()).hexdigest() == md, f'(r) {what} byte-identical to the one of the R6 export (md5 {md[:8]})')
    for what, text, md in (('packaged R7 entry', R.packaged_entry(src, 'R7', 'r4', True, True, True, 'R7')[1], '29d8a02a9bf6eec43bb89bee424419ed'), ('whole R7 text', R.apply_r4(src, True, True, 'R7'), 'e8f303a3a1c8390a803f29a439977e8a')):
        check(hashlib.md5(text.encode()).hexdigest() == md, f'(r) {what} byte-identical to the one of the R7 export (md5 {md[:8]})')
    a, b = R.apply_r4(src, True, True, 'R7'), R.apply_r4(src, True, True, 'R8'); d = [(x, y) for x, y in zip(a.split('\n'), b.split('\n')) if x != y]; la, lb = load(a), load(b)
    check(a.count('\n') == b.count('\n') and all(x.lstrip().startswith('--') for x, _ in d) and not diff(la['types']['V224_MQ25'], lb['types']['V224_MQ25']) and la == lb, f'(r) R8 text against R7: {len(d)} comment lines differ, 0 values, every type')
    check(not R.PRIVATE.search(b), '(r) R8 text: no machine, server, home path, address or email')
    six, seven = (load(R.packaged_entry(src, 'R7', 'r4', True, True, True, v)[1])['types']['V224_MQ25'] for v in ('R6', 'R7')); d = diff(six, seven)
    check(len(d) == 2 and any('has_speedbrake' in k and v[1] == 'true' for k, v in d.items()) and any('cx_brk' in k for k in d), f'(r) R7 against R6: exactly the speed brake: {d}')

    # ---- (e) packaged copies
    for v in ('R3', 'R3_tangents'):
        p = R.ROOT / f'release/out/V224_MQ-25_Stingray_REMODEL_TEST_{v}/V224_MQ25_TEST_224/Mods/aircraft/V224_MQ25/entry.lua'
        if p.is_file(): check(R.packaged_entry(src, 'R3', 'r3', True, True)[1].encode('utf-8') == p.read_bytes(), f'(e) packaged R3 entry byte-identical to {p.relative_to(R.ROOT)}')
        else: print(f'SKIP  (e) {p} is not there')
    for v in ('R4', 'R4_tangents', 'R5', 'R5_tangents'):
        p = R.ROOT / f'release/out/V224_MQ-25_Stingray_REMODEL_TEST_{v}/V224_MQ25_TEST_224/Mods/aircraft/V224_MQ25/entry.lua'
        if p.is_file(): check(R.packaged_entry(src, v[:2], 'r4', True, True, True, v[:2])[1].encode('utf-8') == p.read_bytes(), f'(e) packaged {v[:2]} entry byte-identical to {p.relative_to(R.ROOT)}')
        else: print(f'SKIP  (e) {p} is not there')
    text = R.packaged_entry(src, 'R6', 'r4', True, True, True)[1]; r = load(text); keep('entry_R6_packaged_shells.lua', text)
    check(r['order'] == ['V224_MQ25', 'static:V224_MQ25_folded'] and r['types']['V224_MQ25'] == results[True, True]['types']['V224_MQ25'], '(e) packaged R6 entry: the same MQ-25 as the whole R6 text, plus the folded static, nothing else')
    nets = re.findall(r'^\s*net_animation = (.*?),\s*(?:--.*)?$', text, re.M)
    check(nets == ['{72, 950, 951, 952}'] and text.count('net_animation') == 1, f'(e) R6: one net_animation line, exactly {nets}')
    check(all('net_animation' not in R.packaged_entry(src, v, 'r3' if v == 'R3' else 'r4', True, True, v != 'R3', v if v != 'R3' else 'R6')[1] for v in ('R3', 'R4', 'R5')), '(e) R3, R4, R5: no net_animation')
    print(f'\n{"ALL OK" if not bad else str(len(bad)) + " FAILED"}'); return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file', nargs='?', type=Path); ap.add_argument('--type'); ap.add_argument('--compare', nargs=2, type=Path); ap.add_argument('--prove', action='store_true'); ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    if a.prove: sys.exit(not prove(a.out))
    if a.compare:
        A, B = (load(p.read_bytes())['types'] for p in a.compare); n = 0
        for t in sorted(set(A) | set(B)):
            d = diff(A.get(t, {}), B.get(t, {})); n += len(d)
            if d: print(f'{t}: {len(d)} values differ'); show(d)
        print(f'{n} values differ'); sys.exit(n > 0)
    if not a.file: ap.error('a file, --compare or --prove')
    r = load(a.file.read_bytes()); print('plugin', r['plugin'][0], '| mounts', r['mounts'], '| game names used:', ' '.join(r['globals']))
    for t in r['order']:
        if a.type in (None, t): print(f'\n== {t}'); [print(f'{p} = {v}') for p, v in r['types'][t].items()]


if __name__ == '__main__': main()
