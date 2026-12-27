#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""OMM pack for the REMODELED MQ-25 (usage and refusals: NOTES-package.md).
python3 build_mq25_r_ozp.py R4 --src DIR [--edm PATH] [--variant NAME] [--thumb PNG] [--entry auto|r3|r4] [--entry-only FILE]
python3 build_mq25_r_ozp.py v0.33 --release --src DIR --thumb PNG      the member package V224_MQ-25_Stingray_TEST_v0.33: only on the owner's word (NOTES-package.md)
The entry.lua text comes from entry_r4.py."""
import argparse, difflib, hashlib, re, shutil, subprocess, sys, tempfile, zipfile, struct
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entry_r4, eval_entry, release_text

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'mod' / 'V224_Drones'
OUT = ROOT / 'release' / 'out'
INSTALL = 'V224_MQ25_TEST_224'          # same as the current test package: OMM replaces it
MARKER = '.remodel_packer'
R4_FIELDS = {'V_take_off', 'V_land', 'CAS_min', 'AOA_take_off', 'flaps_maneuver', 'SFM_Data', 'nose_gear_pos', 'main_gear_pos', 'nose_gear_wheel_diameter', 'main_gear_wheel_diameter', 'tand_gear_max', 'Damage',
             'nose_gear_amortizer_direct_stroke', 'nose_gear_amortizer_reversal_stroke', 'nose_gear_amortizer_normal_weight_stroke',
             'main_gear_amortizer_direct_stroke', 'main_gear_amortizer_reversal_stroke', 'main_gear_amortizer_normal_weight_stroke',
             'bank_angle_max', 'has_speedbrake', 'LandRWCategories', 'TakeOffRWCategories', 'launch_bar_connected_arg_value', 'wing_type', 'mechanimations', 'net_animation',
             'engines_nozzles', 'fires_pos', 'crew_members', 'wing_tip_pos', 'HumanRadio', 'shape_table_data'}
LIVERIES = ('navy_tps', 'navy_gray', 'navy_test_orange')


def die(msg):
    sys.exit('ERROR: ' + msg)


# The entry.lua cut-down and every change to the PACKAGED entry.lua (R3 fold and static, R4 carrier round) live in entry_r4.py; mod/V224_Drones/entry.lua is never written.


def lua_parses(data):
    """(ok, how). luac -p (Lua 5.1, the game's version) when there is one, else a bracket and quote balance check"""
    exe = next((e for e in ('luac5.1', 'luac') if shutil.which(e)), None)
    if exe:
        with tempfile.NamedTemporaryFile(suffix='.lua') as t:
            t.write(data); t.flush(); r = subprocess.run([exe, '-p', t.name], capture_output=True, text=True)
        return r.returncode == 0, f'{exe} -p' + (': '+r.stderr.strip() if r.returncode else '')
    code = re.sub(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|--[^\n]*', '', data.decode('utf-8'))
    return all(code.count(a) == code.count(b) for a, b in ('{}', '()', '[]')) and not set(code) & set('"\''), 'NO luac here: bracket and quote balance only'


def model_names(path):
    """(connector names, collision shell names) of an EDM"""
    for p in (ROOT / 'model', Path(__import__('os').environ.get('EDMREAD_DIR', '.'))):
        if str(p) not in sys.path: sys.path.append(str(p))
    try:
        import edmtol
    except ImportError:                              # no EDM reader: look for the names as the file stores them (length + text)
        print('no edmread.py: connector and shell names found by searching the EDM')
        d = Path(path).read_bytes(); has = lambda n: struct.pack('<I', len(n)) + n.encode() in d
        return [n for n in ('hook_point', 'hook_joint', 'launch_bar_point', 'holdback_bar_point') if has(n)], [n for n in entry_r4.SHELL_CELLS if has(n)]
    e = edmtol.parse(str(path)); return [c.name for c in e.groups.get('CONNECTORS', [])], [m.name for m in e.groups.get('SHELL_NODES', [])]


def choose_entry(asked, model):
    """('r3' or 'r4', with the hook / launch bar / wheel damage cells or not), from what the model has"""
    conn, shells = model_names(model)
    need = {'hook_point', 'hook_joint', 'launch_bar_point', 'holdback_bar_point'}; have = need & set(conn)
    if have and have != need: die(f'{model}: carrier connectors incomplete, missing {sorted(need - have)}')
    rnd = asked if asked != 'auto' else 'r4' if have else 'r3'
    if rnd == 'r4' and not have: die(f'--entry r4: {model} has no carrier connectors {sorted(need)}; for a Lua-only test use entry_r4.py --test-type')
    if rnd == 'r3' and have: die(f'--entry r3: {model} has the carrier connectors, it wants the R4 entry')
    cells = set(entry_r4.SHELL_CELLS); got = cells & set(shells)
    if rnd == 'r4' and got and got != cells: die(f'{model}: collision shells incomplete, missing {sorted(cells - got)} (a damage cell without its shell = "Corrupt damage model")')
    return rnd, rnd == 'r4' and bool(got)


def entry_r4_unheader(entry):
    """a packaged text back to the header words of the mod's file, which entry_r4.header() looks for"""
    for a, b in (('declare_plugin("V224 MQ-25 TEST",', 'declare_plugin("V224 Drones",'), ('displayName   = _("V224 MQ-25 Stingray (TEST)")', 'displayName   = _("V224 Drones")'), ('shortName     = "V224 MQ-25 TEST"', 'shortName     = "V224 Drones"')):
        if entry.count(a) != 1: die(f'packaged entry: {entry.count(a)} x {a}')
        entry = entry.replace(a, b)
    return entry


def refuel_lines(data):
    return [l for l in data.split(b'\n') if b'refueling_points' in l]


def source_refuel_line(data):
    """The refueling_points line inside the V224_MQ25 drone block of the mod's entry.lua."""
    start = data.index(b"drone{ name = 'V224_MQ25'")
    return refuel_lines(data[start:])[0]


def main():
    ap = argparse.ArgumentParser(description='Pack the remodeled MQ-25 test package (.ozp).')
    ap.add_argument('ver')
    ap.add_argument('--src', required=True, type=Path, help='build output folder with mq25.edm and dds/')
    ap.add_argument('--edm', type=Path, help='use this model instead of DIR/mq25.edm')
    ap.add_argument('--variant', default='', help='suffix for the package name, e.g. _tangents')
    ap.add_argument('--thumb', type=Path, help='PNG for thumbnail.png')
    ap.add_argument('--entry', choices=('auto', 'r3', 'r4'), default='auto', help='which entry.lua; auto = r4 when the model has the carrier connectors')
    ap.add_argument('--entry-only', type=Path, metavar='FILE', help='write only the packaged entry.lua to FILE and stop: no package')
    ap.add_argument('--release', action='store_true', help='member package: ver = vN.NN, name V224_MQ-25_Stingray_TEST_<ver>, plain EDM')
    a = ap.parse_args()

    for label, s in (('version', a.ver), ('--variant', a.variant)):
        if not re.fullmatch(r'[A-Za-z0-9._-]*', s): die(f'{label} {s!r}: only letters, digits, . _ - are allowed')
    if not a.ver: die('version is empty')
    name = f'V224_MQ-25_Stingray_REMODEL_TEST_{a.ver}{a.variant}'
    if a.release:
        if not re.fullmatch(r'v\d+\.\d+', a.ver): die(f'--release: version {a.ver!r}, want the form v0.30')
        if a.ver not in release_text.TEXT: die(f'--release: write the text of {a.ver} in release_text.py first')
        if a.variant or a.edm: die('--release: the plain DIR/mq25.edm only, no --edm and no --variant')
        core = 'V224_MQ-25_Stingray_TEST'; old = [tuple(map(int, m.groups())) for p in OUT.glob(core + '_v*.ozp') if (m := re.fullmatch(re.escape(core) + r'_v(\d+)\.(\d+)\.ozp', p.name))]; mine = tuple(map(int, a.ver[1:].split('.')))
        if any(v > mine for v in old): die(f'--release: {a.ver} is older than v{".".join(map(str, max(old)))} in {OUT}: Open Mod Manager would offer no update')
        if not (a.thumb or a.entry_only): die('--release needs --thumb PNG (members see it in Open Mod Manager)')
        name = f'{core}_{a.ver}'
    elif 'REMODEL_TEST' not in name: die(f'name {name} does not contain REMODEL_TEST')

    model = a.edm or a.src / 'mq25.edm'
    dds = a.src / 'dds'
    if not model.is_file(): die(f'missing input file(s):\n  {model}')
    has = model.read_bytes(); fold, blur, spin = b'ar_mq25_wing_tail_fold_L' in has, b'mq25_turbine_blur' in has, b'ar_mq25_store_turbine_spin_pivot' in has      # what this model needs around it
    folded = next((p for p in (model.parent / 'mq25_folded.edm', a.src / 'mq25_folded.edm') if p.is_file()), None)       # beside --edm first (tan/)
    rnd, cells = choose_entry(a.entry, model); surf = b'ar_mq25_wing_tail_flap_in_L' in has; crnd = a.ver[:2] if re.fullmatch(r'R[4-8]([^0-9].*)?', a.ver) else 'R8' if surf else 'R6'       # every round keeps its own text
    if rnd == 'r4' and surf != (crnd in ('R7', 'R8')): die(f'{model} has {"" if surf else "no "}moving wing surfaces, the {crnd} entry is for a model {"with" if crnd in ("R7", "R8") else "without"} them')
    src_entry = (MOD / 'entry.lua').read_bytes()
    plain, entry = entry_r4.packaged_entry(src_entry.decode('utf-8'), a.ver, rnd, fold, bool(folded), cells, crnd)
    if a.release:                                    # version 0.30 in the plugin, a line a member can read; the rest is the R6 text byte for byte
        if rnd != 'r4' or crnd not in ('R6', 'R7', 'R8') or not cells or not folded or not fold: die('--release: the model is not a complete R6 or R7 model (carrier connectors, five cells, wing fold, folded static)')
        entry = entry_r4.header(entry_r4_unheader(entry), 'V224 MQ-25 TEST', release_text.display(a.ver), a.ver[1:], release_text.INFO.format(n=a.ver[1:]))      # the plugin name stays: saved missions may refer to it
    todo = entry_r4.defaults_used() if rnd == 'r4' and crnd == 'R8' else []
    net = rnd == 'r4' and crnd in ('R6', 'R7', 'R8')                                    # R6 and later
    if rnd == 'r4': print(f'entry text of round {crnd}' + (' (frozen, WITHOUT the client hang fix)' if crnd in ('R4', 'R5') else ', with the client hang fix' + (' and the speed brake' if crnd in ('R7', 'R8') else '')))
    for w in todo: print('WARNING', w)
    if a.entry_only:
        if (ROOT / 'mod') in a.entry_only.resolve().parents or OUT in a.entry_only.resolve().parents: die('--entry-only: not into mod/ or release/out/')
        a.entry_only.write_bytes(entry.encode('utf-8')); print(f'entry {rnd}, carrier damage cells {cells}: {a.entry_only}'); return
    if todo: die('an R4 package needs the as-built gear numbers in layout.py (GEAR_STROKES, WHEEL_DIAMETER)')
    # path in the package (under the aircraft folder) -> source file
    files = {'Shapes/mq25.edm': model,
             'Textures/mq25_navy_tps.dds': dds / 'mq25_navy_tps.dds',
             'Textures/mq25_nm.dds': dds / 'mq25_nm.dds',
             'Textures/mq25_roughmet.dds': dds / 'mq25_roughmet.dds'}
    if blur: files['Textures/mq25_turbine_blur.dds'] = dds / 'mq25_turbine_blur.dds'
    if folded: files['Shapes/mq25_folded.edm'] = folded
    shared = []
    for n in ('mq25_drogue.dds', 'v224_fakelight.dds'):
        p = dds / n if (dds / n).is_file() else MOD / 'Textures' / n
        files[f'Textures/{n}'] = p; shared.append((n, p))
    for n in LIVERIES:
        files[f'Liveries/V224_MQ25/{n}/description.lua'] = MOD / 'Liveries' / 'V224_MQ25' / n / 'description.lua'
        if n != 'navy_tps':
            files[f'Liveries/V224_MQ25/{n}/mq25_{n}.dds'] = dds / f'mq25_{n}.dds'
    needed = list(files.values()) + [MOD / 'entry.lua'] + ([a.thumb] if a.thumb else [])
    missing = [str(p) for p in needed if not p.is_file()]
    if missing: die('missing input file(s):\n  ' + '\n  '.join(missing))

    B = OUT / name; ozp = OUT / f'{name}.ozp'
    ours = not B.is_symlink() and B.is_dir() and (B / MARKER).is_file()
    if not ours:
        for p in (B, ozp):
            if p.exists() or p.is_symlink():
                die(f'{p} already exists and {B / MARKER} is not there: not made by this script, refusing to overwrite')
    if ozp.is_symlink() or (ozp.exists() and not ozp.is_file()): die(f'{ozp} is not a regular file, refusing')

    diff = ''.join(difflib.unified_diff(plain.splitlines(True), entry.splitlines(True), 'entry.lua (mod, cut down to the MQ-25)', f'entry.lua (packaged, {a.ver})'))
    if entry.count("drone{ name = '") != 1 or "V224_MQ25'" not in entry: die('expected exactly the MQ-25 in entry.lua')

    desc = (f'VMFA-224 TEST: MQ-25 Stingray remodel {a.ver}. New airframe: real fuselage, wing, V-tail, gear with wells '
            'and doors, refueling store; hose, basket, refueling point and behavior unchanged from model 0.37. '
            + ('The hose has the baked shapes of model 0.38 (arguments 950-952), straight as long as nothing drives them; '
               + ('the entry is prepared for a server-side hose animation (net_animation), which is not in this package and off by default. ' if net else 'this package has no net_animation line. ') if b'ar_mq25_hose_j7slinky' in has else '')
            + ('Folding wings on draw argument 8. ' if fold else '') + ('Extra static object for land: MQ-25 wings folded (Static > Structures). ' if folded else '') +
            ('The store turbine spins in flight (argument 41). ' if spin else '') +
            ('Carrier fields (catapult, arresting gear), launch bar on argument 85, hook on 25, struts and steering, revised flight numbers. ' if rnd == 'r4' else '') +
            ('Flaps, ailerons and fins move. ' if b'ar_mq25_wing_tail_flap_in_L' in has else '') +
            ('The hook stows in a belly bay with doors. ' if b'ar_mq25_hook_doorpivot_L' in has else '') +
            'Replaces the MQ-25 TEST package (do not enable both).')
    readme = f'# V224 MQ-25 Stingray REMODEL TEST {a.ver}\n\n{desc}\n'
    if a.release: desc = ' '.join(release_text.TEXT[a.ver]); readme = f'# V224 MQ-25 Stingray {a.ver}\n\n' + '\n\n'.join(release_text.TEXT[a.ver]) + '\n'
    if ours:
        shutil.rmtree(B)
        ozp.unlink(missing_ok=True)
    B.mkdir(parents=True)
    (B / MARKER).write_text('made by model/remodel/build_mq25_r_ozp.py\n')
    dst = B / INSTALL / 'Mods' / 'aircraft' / 'V224_MQ25'
    for rel, p in files.items():
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst / rel)
    (dst / 'entry.lua').write_bytes(entry.encode('utf-8'))
    xml = desc.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    (B / 'modpack.xml').write_text('<Open_Mod_Manager_Package>\n\t<install>%s</install>\n\t<category>Generic</category>\n'
                                   '\t<description>%s</description>\n</Open_Mod_Manager_Package>\n' % (INSTALL, xml))
    (B / 'readme.md').write_text(readme)
    if a.thumb:
        from PIL import Image
        im = Image.open(a.thumb).convert('RGB'); im.thumbnail((512, 512)); im.save(B / 'thumbnail.png')

    with zipfile.ZipFile(ozp, 'x', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(B.rglob('*')):
            rel = p.relative_to(B).as_posix()
            if rel == MARKER: continue
            if p.is_dir(): z.write(p, rel + '/')
            else: z.write(p, rel, compress_type=zipfile.ZIP_STORED if p.suffix == '.dds' else zipfile.ZIP_DEFLATED)

    # verify from the zip itself
    base = f'{INSTALL}/Mods/aircraft/V224_MQ25/'
    with zipfile.ZipFile(ozp) as z:
        bad = z.testzip()
        packed = z.read(base + 'entry.lua')
        lost = [l for l in difflib.ndiff(plain.splitlines(), packed.decode('utf-8').splitlines()) if l[0] == '-']
        if rnd == 'r3': only_ours = ('entry.lua = the mod\'s, cut down, plus only the added lines of entry_r3.diff', not lost)
        else:                                            # R4 changes lines: compare what the file DECLARES
            was, now = (eval_entry.load(x)['types'] for x in (plain, packed)); part = {k.split('.')[0] for k in eval_entry.diff(was['V224_MQ25'], now['V224_MQ25'])}
            only_ours = (f'entry.lua = the R4 text; the MQ-25 differs from the mod\'s only in {len(part)} known fields', packed == entry.encode('utf-8') and part <= R4_FIELDS)
        checks = {
            'zip CRCs': bad is None,
            "exactly one drone{ name = '": packed.count(b"drone{ name = '") == 1,
            'entry.lua contains V224_MQ25': b'V224_MQ25' in packed,
            'refueling_points line identical to the mod': refuel_lines(packed) == [source_refuel_line(src_entry)],
            only_ours[0]: only_ours[1],
            f'carrier fields: {rnd == "r4"}, damage cells for hook, bar, wheels: {cells}, as the model has them': (b'LaunchBar' in packed) == (rnd == 'r4') and (b'"LAUNCH_BAR"' in packed) == cells,
            ('net_animation is exactly {72, 950, 951, 952}, and the model has the baked hose' if net else 'no net_animation'):
                (re.findall(rb'net_animation = ([^\n]*?\}),', packed) == [b'{72, 950, 951, 952}'] and packed.count(b'net_animation') == 1 and b'ar_mq25_hose_j7slinky' in has) if net else b'net_animation' not in packed,
            f'release: display name and version say {a.ver[1:]}': not a.release or (f'"{release_text.display(a.ver)}"'.encode() in packed and f'version       = "{a.ver[1:]}"'.encode() in packed),
            f'release: no roll input on the fins from 0.33 on': not a.release or mine < (0, 33) or b'taileron' not in has,
            f'release: no working name in what members read, no DLL or script: {a.release}': not a.release or not (b'REMODEL' in packed or 'REMODEL' in desc or any(n.lower().endswith(('.dll', '.exe')) or n.endswith('.lua') and not n.endswith(('entry.lua', 'description.lua')) for n in z.namelist())),
            f'nothing of ours named in what is public (entry.lua, description, readme, liveries, models): {crnd}': crnd != 'R8' or not any(entry_r4.PRIVATE.search(t) for t in [packed.decode('utf-8'), desc, readme]+[z.read(n).decode('utf-8', 'replace') for n in z.namelist() if n.endswith('.lua')])
                and not any(w in z.read(n) for n in z.namelist() if n.endswith('.edm') for w in (b'/home/', b'192.168.', b'E:/Blender', b'E:\\Blender', b'C:\\Users')),
            f'entry.lua parses ({lua_parses(packed)[1]})': lua_parses(packed)[0],
            f'wing fold in entry.lua: {fold}, as the model has it': (b'FoldableWings' in packed) == fold,
            f'folded static: {bool(folded)}, declared and shipped': (b'"V224_MQ25_folded"' in packed) == bool(folded) == (base + 'Shapes/mq25_folded.edm' in z.namelist()),
            f'Shapes/mq25.edm identical to {model}': z.read(base + 'Shapes/mq25.edm') == model.read_bytes(),
        }
        members = [(i.file_size, i.filename) for i in z.infolist() if not i.is_dir()]

    if diff: (a.src / f'entry_{rnd}.diff').write_text(diff); print(f'--- {a.src / f"entry_{rnd}.diff"}\n{diff}---\n')
    else: print('entry.lua: no R3 lines (model without wing fold, no mq25_folded.edm)')
    if folded: print(f'mq25_folded.edm: from {folded}')
    for n, p in shared:
        print(f'{n}: from {p}')
    print(f'\n{"bytes":>12}  file')
    for size, f in members:
        print(f'{size:>12}  {f}')
    print(f'{sum(s for s, _ in members):>12}  total unpacked ({len(members)} files)')
    print(f'{ozp.stat().st_size:>12}  {ozp}')
    print(f'SHA-256  {hashlib.sha256(ozp.read_bytes()).hexdigest()}\n')
    for k, ok in checks.items():
        print(f'{"ok  " if ok else "FAIL"}  {k}')
    if not all(checks.values()): die('verification failed, do not ship this package')


if __name__ == '__main__':
    main()
