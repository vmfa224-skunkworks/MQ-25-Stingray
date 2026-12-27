#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Client mod folder V224_MQ25F, G, H or J (and its zip). python3 build_hangfix.py [F|G|H|J]. For G, H, J also the SERVER folder servertype/V224_MQ25x/ (entry and Shapes only). Writes only in flight/hangfix/.
The entry = the file build_entry.sh (F) or build_entry_G.sh (G: F with the lights left on; H: G + bank 45; J: H + speed brake) wrote; model and textures = round R5; textures under names of their own; layout as the watch packages."""
import difflib, hashlib, re, shutil, sys, zipfile
from pathlib import Path

K = Path(__file__).resolve().parent; REMODEL = K.parents[1] / 'model' / 'remodel'
sys.path.insert(0, str(REMODEL)); argv, sys.argv = sys.argv, ['build_mq25_watch_ozp.py', 'R5']
import build_mq25_watch_ozp as W, eval_entry
sys.argv = argv
V = argv[1] if len(argv) > 1 else 'F'
if V not in ('F', 'G', 'H', 'J'): sys.exit(__doc__)
P, TYP, SHAPE = W.P, f'V224_MQ25{V}', f'mq25{V.lower()}'
W.TAG = f'mq25_r5h{V.lower()}_'; ENTRY = K / {'F': 'entry.lua'}.get(V, f'entry_{V}.lua')
LIVERIES = {k: (t, n.replace('R5 watch', f'Hang test {V}')) for k, (t, n) in W.LIVERIES.items()}
# fields the variant is meant to change against V224_MQ25D (CLIENT-HANG.md section 4.2), besides name and shape
MEANT = {'engines_nozzles', 'fires_pos', 'crew_members', 'wing_tip_pos', 'shape_table_data', 'HumanRadio'} | ({'lights_data'} if V == 'F' else set()) | ({'bank_angle_max'} if V in 'HJ' else set()) | ({'has_speedbrake', 'SFM_Data'} if V == 'J' else set())
STEP = {'H': ('G', {'bank_angle_max': ('30', '45')}), 'J': ('H', {'has_speedbrake': ('false', 'true'), 'SFM_Data.aerodynamics.cx_brk': ('0', '0.05')})}      # against the variant before
IDENT = {'Name', 'DisplayName', 'Shape', 'shape_table_data.1.file', 'shape_table_data.1.username'}

checks = {}; model = (W.BLD / 'mq25.edm').read_bytes(); entry = ENTRY.read_bytes()
rnd, cells = P.choose_entry('auto', W.BLD / 'mq25.edm'); slots, ship = W.model_textures()
files = W.plugin_files(f'{TYP}/', TYP, SHAPE, entry.decode('utf-8'), model, slots, ship, LIVERIES, W.BLD / 'dds')
out, zp = K / TYP, K / f'{TYP}.zip'
shutil.rmtree(out, ignore_errors=True)
for rel, b in files.items(): (K / rel).parent.mkdir(parents=True, exist_ok=True); (K / rel).write_bytes(b)
zp.unlink(missing_ok=True)
with zipfile.ZipFile(zp, 'x', zipfile.ZIP_DEFLATED) as z:
    for rel, b in sorted(files.items()):
        i = zipfile.ZipInfo(rel, (2026, 12, 23, 0, 0, 0)); i.external_attr = 0o644 << 16                 # fixed time: the same input gives the same zip
        z.writestr(i, b, zipfile.ZIP_STORED if rel.endswith('.dds') else zipfile.ZIP_DEFLATED)

disk = {p.relative_to(K).as_posix(): p.read_bytes() for p in out.rglob('*') if p.is_file()}
with zipfile.ZipFile(zp) as z: checks['folder and zip = the intended files, nothing else'] = z.testzip() is None and {n: z.read(n) for n in z.namelist()} == files == disk
E = eval_entry.load(entry); F = E['types'][TYP]; D = eval_entry.load((W.SRV / 'V224_MQ25D' / 'entry.lua').read_bytes())['types']['V224_MQ25D']
d = eval_entry.diff(D, F); parts = {k.split('.')[0] for k in d if k not in IDENT}
checks['model md5 = R5'] = W.md5(disk[f'{TYP}/Shapes/{SHAPE}.edm']) == W.EDM_MD5
checks[f'entry: one type {TYP}, shape {SHAPE}, parses ({P.lua_parses(entry)[1]}), no net_animation, no static'] = E['order'] == [TYP] and F['Shape'] == f'"{SHAPE}"' and P.lua_parses(entry)[0] and b'net_animation' not in entry and b'add_surface_unit' not in entry
checks['entry mounts Shapes, Textures and Liveries'] = [m.split()[0] for m in E['mounts']] == ['model', 'texture', 'liveries']
shells = set(P.model_names(W.BLD / 'mq25.edm')[1]); dam = {k.split('.')[1] for k in F if k.startswith('Damage.')}
checks[f'R5 model fits an {rnd} entry with carrier cells; its {len(shells)} shell names = the {len(dam)} damage cells'] = rnd == 'r4' and cells and shells == dam
checks['against V224_MQ25D only the intended fields differ, and all of them do'] = parts == MEANT and {'shape_table_data.1.fire.1', 'shape_table_data.1.fire.2'} == {k for k in d if k.startswith('shape_table_data') and k not in IDENT}
for f in LIVERIES:
    t = disk[f'{TYP}/Liveries/{TYP}/{f}/description.lua'].decode(); rows = re.findall(r'\{"(\w+)", (\d+), "(\w+)", true\}', t)
    checks[f'livery {f}: {len(rows)} slots = all of the model\'s, every file is in Textures'] = [(m, int(q)) for m, q, _ in rows] == [(m, q) for m, q, _ in slots] and all(f'{TYP}/Textures/{x}.dds' in disk for *_, x in rows) and P.lua_parses(t.encode())[0]
other = [p for r in (P.OUT, P.MOD, Path.home() / 'projects/mq25-hose/mp-probe') for p in r.rglob('*.dds')]
mine = {f'{n}.dds' for n in ship}
other += [p for t in 'FGHJ' if t != V for p in (K / f'V224_MQ25{t}').rglob('*.dds')]
checks[f'no other MQ-25 package here uses our {W.TAG} names'] = not (mine - {'v224_fakelight.dds'}) & {p.name.lower() for p in other}
fl = {p for p in other if p.name == 'v224_fakelight.dds' and any(x in p.as_posix() for x in ('hangfix/', 'TEST_v0.21/', 'R4_watch/', 'R5_watch/', 'mod4/'))}
checks[f'v224_fakelight.dds (cannot be renamed) = the file in the {len(fl)} copies he has or may get'] = len(fl) >= 4 and all(p.read_bytes() == disk[f'{TYP}/Textures/v224_fakelight.dds'] for p in fl)

if V in STEP:
    b, meant = STEP[V]; g = eval_entry.diff(eval_entry.load((K / f'entry_{b}.lua').read_bytes())['types'][f'V224_MQ25{b}'], F); real = {k: v for k, v in g.items() if k not in IDENT}
    checks[f'against V224_MQ25{b} only {real} differs'] = real == meant
if V != 'F':
    srv = K / 'servertype' / TYP; (srv / 'Shapes').mkdir(parents=True, exist_ok=True); (srv / 'Shapes' / f'{SHAPE}.edm').write_bytes(model); se = (srv / 'entry.lua').read_bytes()
    dl = [l for l in difflib.ndiff(se.decode().splitlines(), entry.decode().splitlines()) if l[0] in '+-']; S = eval_entry.load(se)
    checks['server folder = entry.lua + the R5 model, nothing else'] = sorted(p.relative_to(srv).as_posix() for p in srv.rglob('*') if p.is_file()) == [f'Shapes/{SHAPE}.edm', 'entry.lua'] and W.md5((srv / 'Shapes' / f'{SHAPE}.edm').read_bytes()) == W.EDM_MD5
    checks[f'client entry = server entry + the two mount lines; all {len(F)} declared values identical'] = [l[2:].split('   --')[0] for l in dl] == W.MOUNTS and all(l[0] == '+' for l in dl) and S['types'] == E['types'] and S['plugin'] == E['plugin']
    print(f'server folder {srv}: entry.lua sha256 {hashlib.sha256(se).hexdigest()}, model sha256 {hashlib.sha256(model).hexdigest()}')
if V == 'G':
    f = eval_entry.load((K / 'entry.lua').read_bytes())['types']['V224_MQ25F']; g = eval_entry.diff(f, F); lit = {k for k in g if k not in IDENT}
    checks[f'against V224_MQ25F only lights_data differs ({len(lit)} values, all back as in D)'] = lit == {k for k in D if k.startswith('lights_data')} and all(F[k] == D[k] for k in lit)
    print(f'{TYP} against V224_MQ25F: {len(g)} values differ, {len(lit)} of them lights_data, the rest: {sorted(k for k in g if k in IDENT)}\n')
print(f'{TYP} against V224_MQ25D: {len(d)} values differ'); eval_entry.show(d)
print(); [print(f'{len(b):>12}  {n}') for n, b in sorted(disk.items())]
print(f'{sum(map(len, disk.values())):>12}  {len(disk)} files\n{zp.stat().st_size:>12}  {zp}\nSHA-256  {hashlib.sha256(zp.read_bytes()).hexdigest()}\n')
for k, ok in checks.items(): print('ok   ' if ok else 'FAIL ', k)
sys.exit(not all(checks.values()))
