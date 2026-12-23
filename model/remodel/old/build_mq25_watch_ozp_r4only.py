#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""CLIENT package of the R4 server test types V224_MQ25C / V224_MQ25CH, to watch server runs. TEST, removed afterwards. No arguments.
    python3 build_mq25_watch_ozp.py            -> release/out/V224_MQ-25_Stingray_REMODEL_TEST_R4_watch(.ozp)
Type definitions = out_r4/servertest/<TYPE>/entry.lua plus the two mount lines a client needs (checked). EDM = byte copy of the server's.
Textures: his PC may have the older V224_MQ25 mod, which uses the SAME texture names (mq25_navy_tps, mq25_drogue ...) with other paint. So every slot of
a named material ships under a name of its own (mq25_r4w_*) and each livery redirects every slot to it: the method of the hose session's make_mod4.py.
Only v224_fakelight keeps its name (its materials have no name, a livery cannot reach them); it must equal the file of the older packages.
Each plugin has its own Textures copy (same names, same bytes), so neither depends on the other."""
import difflib, hashlib, importlib.util, re, shutil, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import build_mq25_r_ozp as P, entry_r4, eval_entry

B4, SRV = HERE / 'out_r4', HERE / 'out_r4' / 'servertest'
NAME, INSTALL, EDM_MD5 = 'V224_MQ-25_Stingray_REMODEL_TEST_R4_watch', 'V224_MQ25_R4_WATCH_TEST_224', '2028e2d4a1d4af4e0f894282ec3a7b50'
TYPES = {'V224_MQ25C': ('mq25c', []), 'V224_MQ25CH': ('mq25ch', ['flaps_maneuver=0.5'])}
# 'default' = the same paint as navy_tps, for a mission that names no livery
LIVERIES = {'default': ('mq25_navy_tps', 'R4 watch - default (Tactical Paint Scheme)'), 'navy_tps': ('mq25_navy_tps', 'R4 watch - US Navy Tactical Paint Scheme, low-vis WK 501'),
            'navy_gray': ('mq25_navy_gray', 'R4 watch - US Navy plain gray, no markings'), 'navy_test_orange': ('mq25_navy_test_orange', 'R4 watch - US Navy test, high-vis orange wingtips')}
MOUNTS = ['mount_vfs_texture_path(current_mod_path .. "/Textures")', 'mount_vfs_liveries_path(current_mod_path .. "/Liveries")']
md5 = lambda b: hashlib.md5(b).hexdigest()
uniq = lambda n: 'mq25_r4w_' + n.removeprefix('mq25_')


def main():
    checks = {}; src = entry_r4.MOD_ENTRY.read_bytes().decode('utf-8'); model = (B4 / 'mq25.edm').read_bytes()
    if md5(model) != EDM_MD5: P.die('out_r4/mq25.edm is not the server\'s model')
    P.model_names(B4 / 'mq25.edm'); import edmtol
    slots, ship = [], {}
    for m in edmtol.parse(str(B4 / 'mq25.edm')).root.materials:
        for slot, tex in m.get('TEXTURES') or []:
            if 'fake' in m.get('MATERIAL_NAME', ''): ship[tex] = tex
            else: slots.append((m['NAME'], slot, tex)); ship[uniq(tex)] = tex
    for tex, _ in LIVERIES.values(): ship[uniq(tex)] = tex
    if [k for k, v in ship.items() if k == v] != ['v224_fakelight']: P.die(f'unexpected textures without a named material: {ship}')

    files = {}                                                   # path in the zip -> bytes
    for typ, (shape, only) in TYPES.items():
        d = f'{INSTALL}/Mods/aircraft/{typ}/'
        server = (SRV / typ / 'entry.lua').read_bytes().decode('utf-8')
        client = entry_r4.test_type(src, typ, shape, only, 'r4', True, True, True)
        print(''.join(difflib.unified_diff(server.splitlines(True), client.splitlines(True), f'server {typ}/entry.lua', f'client {typ}/entry.lua')))
        files[d + 'entry.lua'] = client.encode('utf-8'); files[f'{d}Shapes/{shape}.edm'] = model
        for new, old in sorted(ship.items()): files[f'{d}Textures/{new}.dds'] = (B4 / 'dds' / f'{old}.dds').read_bytes()
        for folder, (diffuse, label) in LIVERIES.items():
            rows = ''.join(f'\t{{"{m}", {s}, "{uniq(diffuse if (m, s) == ("Airframe", 0) else t)}", true}};\n' for m, s, t in slots)
            files[f'{d}Liveries/{typ}/{folder}/description.lua'] = (f'-- {typ}: every texture slot points at a file of this package only (Textures/mq25_r4w_*), built by build_mq25_watch_ozp.py\n'
                                                                  f'livery = {{\n{rows}}}\nname = "{label}"\n').encode()
    desc = ('TEST, for WATCHING SERVER RUNS ONLY. Client copy of the two MQ-25 R4 test types the test server flies: V224_MQ25C and V224_MQ25CH. '
            'Install into Saved Games before joining, remove after the tests. AI only, nothing to fly. It does not contain or replace the V224_MQ25 tanker.')
    files['modpack.xml'] = ('<Open_Mod_Manager_Package>\n\t<install>%s</install>\n\t<category>Generic</category>\n\t<description>%s</description>\n</Open_Mod_Manager_Package>\n' % (INSTALL, desc)).encode()
    files['readme.md'] = (f'# V224 MQ-25 R4 WATCH (TEST, remove afterwards)\n\n{desc}\n\n- Open Mod Manager: Saved Games channel. DCS must be closed.\n'
                          f'- By hand: copy the two folders from `{INSTALL}/Mods/aircraft/` into `Saved Games/DCS/Mods/aircraft/`.\n'
                          '- Remove: uninstall it in Open Mod Manager, or delete those two folders. Close DCS first.\n').encode()

    out, ozp = P.OUT / NAME, P.OUT / f'{NAME}.ozp'
    if (out.exists() or ozp.exists()) and not (out / P.MARKER).is_file(): P.die(f'{out} exists and is not ours')
    if out.exists(): shutil.rmtree(out); ozp.unlink(missing_ok=True)
    out.mkdir(); (out / P.MARKER).write_text('made by model/remodel/build_mq25_watch_ozp.py\n')
    for rel, b in files.items(): (out / rel).parent.mkdir(parents=True, exist_ok=True); (out / rel).write_bytes(b)
    with zipfile.ZipFile(ozp, 'x', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(out.rglob('*')):
            rel = p.relative_to(out).as_posix()
            if rel == P.MARKER: continue
            if p.is_dir(): z.write(p, rel + '/')
            else: z.write(p, rel, compress_type=zipfile.ZIP_STORED if p.suffix == '.dds' else zipfile.ZIP_DEFLATED)

    # ---- everything below reads the zip
    with zipfile.ZipFile(ozp) as z:
        checks['zip CRCs'] = z.testzip() is None
        got = {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}; sizes = {i.filename: i.file_size for i in z.infolist() if not i.is_dir()}
    checks['zip content = the intended files, nothing else'] = got == files
    for typ, (shape, only) in TYPES.items():
        d = f'{INSTALL}/Mods/aircraft/{typ}/'; c = got[d + 'entry.lua'].decode(); s = (SRV / typ / 'entry.lua').read_bytes().decode()
        dl = [l for l in difflib.ndiff(s.splitlines(), c.splitlines()) if l[0] in '+-']
        checks[f'{typ}: entry = server entry + the two mount lines, no other line'] = [l[2:].split('   --')[0] for l in dl] == MOUNTS and all(l[0] == '+' for l in dl)
        es, ec = eval_entry.load(s), eval_entry.load(c)
        checks[f'{typ}: every declared field identical to the server ({len(ec["types"][typ])} values), one type, same plugin name'] = es['types'] == ec['types'] and ec['order'] == [typ] and es['plugin'] == ec['plugin']
        checks[f'{typ}: parses ({P.lua_parses(c.encode())[1]}), no net_animation, no static'] = P.lua_parses(c.encode())[0] and 'net_animation' not in c and 'add_surface_unit' not in c
        e = got[f'{d}Shapes/{shape}.edm']; checks[f'{typ}: Shapes/{shape}.edm = the server\'s, md5 {md5(e)}'] = e == (SRV / typ / 'Shapes' / f'{shape}.edm').read_bytes() and md5(e) == EDM_MD5 and ec['types'][typ]['Shape'] == f'"{shape}"'
        for folder in LIVERIES:
            t = got[f'{d}Liveries/{typ}/{folder}/description.lua'].decode(); rows = re.findall(r'\{"(\w+)", (\d+), "(\w+)", true\}', t)
            checks[f'{typ}: livery {folder}: {len(rows)} slots = all of the model\'s, every file shipped'] = [(m, int(q)) for m, q, _ in rows] == [(m, q) for m, q, _ in slots] and all(f'{d}Textures/{x}.dds' in got for *_, x in rows) and P.lua_parses(t.encode())[0]
        checks[f'{typ}: textures byte-identical to out_r4/dds'] = all(got[f'{d}Textures/{n}.dds'] == (B4 / 'dds' / f'{o}.dds').read_bytes() for n, o in ship.items())
    fl = got[f'{INSTALL}/Mods/aircraft/V224_MQ25C/Textures/v224_fakelight.dds']
    older = [p for v in ('TEST_v0.21', 'TEST_v0.22', 'REMODEL_TEST_R4') for p in (P.OUT / f'V224_MQ-25_Stingray_{v}').rglob('v224_fakelight.dds')] + [P.MOD / 'Textures' / 'v224_fakelight.dds']
    checks[f'v224_fakelight.dds = the file in {len(older)} other packages (v0.21, v0.22, R4, V224_Drones)'] = len(older) == 4 and all(p.read_bytes() == fl for p in older)
    names = {p.name.lower() for p in P.OUT.rglob('*.dds') if out not in p.parents} | {p.name.lower() for p in P.MOD.rglob('*.dds')}
    checks['no other package in release/out or mod uses our mq25_r4w_ texture names'] = not {f'{n}.dds' for n in ship if n != 'v224_fakelight'} & names
    spec = importlib.util.spec_from_file_location('omx', Path.home() / 'projects/mods-v224/live/omx.py'); omx = importlib.util.module_from_spec(spec); spec.loader.exec_module(omx)
    try: r = omx.validate_package(str(ozp), NAME); checks[f'omx validate_package: {r}'] = not r['flagged']
    except omx.Fail as x: checks[f'omx validate_package: {x}'] = False
    for f, n in sizes.items(): print(f'{n:>12}  {f}')
    print(f'{sum(sizes.values()):>12}  unpacked, {len(sizes)} files\n{ozp.stat().st_size:>12}  {ozp}\nSHA-256  {hashlib.sha256(ozp.read_bytes()).hexdigest()}\n')
    for k, ok in checks.items(): print('ok   ' if ok else 'FAIL ', k)
    if not all(checks.values()): P.die('do not hand this package over')


if __name__ == '__main__': main()
