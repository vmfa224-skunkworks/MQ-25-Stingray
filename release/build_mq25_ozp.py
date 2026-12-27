# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Separate OMM pack for the MQ-25 Stingray TEST (owner 2026-12-16: "Make the mq25 a separate mod pack please").
Own plugin (V224 MQ-25 TEST), own folder Mods/aircraft/V224_MQ25 — installs alongside V224_Drones (no shared types).
Built from mod/V224_Drones/entry.lua: header + template kept, every drone except V224_MQ25 removed."""
import re, sys, zipfile, shutil
from pathlib import Path
K = Path(__file__).resolve().parent; SRC = K.parent / 'mod' / 'V224_Drones'
VER = sys.argv[1]
# 2026-12-22 (0.22): optional --edm PATH (build from a model that is not in mod/, so mod/ keeps the published shape) and
# --info TEXT / --status TEXT (entry.lua info line / text put in front of the pack description). Without them: as before.
_o = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
EDM, INFO, STATUS = _o('--edm'), _o('--info'), _o('--status')
INSTALL = 'V224_MQ25_TEST_224'; NAME = f'V224_MQ-25_Stingray_TEST_v{VER}'
entry = (SRC / 'entry.lua').read_text()
lines = entry.split('\n'); out = []; i = 0
while i < len(lines):
    l = lines[i]
    if re.match(r"^from\((SHAHED|MOH), ", l): i += 1; continue
    if re.match(r"^(drone\{|local (SHAHED|MOH) = \{)", l) and "name = 'V224_MQ25'" not in l:
        depth = l.count('{') - l.count('}'); i += 1
        while depth > 0 and i < len(lines): depth += lines[i].count('{') - lines[i].count('}'); i += 1
        continue
    if re.match(r"^drone\(MOH\)|^local function from\(", l):
        if l.startswith('local function from('):
            while i < len(lines) and lines[i] != 'end': i += 1
        i += 1; continue
    out.append(l); i += 1
entry = '\n'.join(out)
entry = re.sub(r'declare_plugin\("V224 Drones",', 'declare_plugin("V224 MQ-25 TEST",', entry, 1)
entry = entry.replace('displayName   = _("V224 Drones")', 'displayName   = _("V224 MQ-25 Stingray (TEST)")')
entry = entry.replace('shortName     = "V224 Drones"', 'shortName     = "V224 MQ-25 TEST"')
entry = re.sub(r'version       = "[^"]+"', f'version       = "{VER}"', entry, 1)
entry = re.sub(r'info          = _\("[^"]*"\)', ('info          = _("%s")' % INFO) if INFO else 'info          = _("MQ-25 Stingray AI tanker - TEST: old open drogue back with the coupling fixed (was inside out), hose inside the coupling, distant lights smaller (0.21).")', entry, 1)
assert entry.count("drone{ name = '") == 1 and "V224_MQ25'" in entry, 'expected exactly the MQ-25'
desc = ("VMFA-224 TEST: MQ-25 Stingray AI tanker drone (probe-and-drogue buddy store, hose + basket simulated by DCS). "
        "STATUS (0.21): model 0.35 - the 0.33 open spoked drogue look is back (owner preferred it to 0.34's canopy), and its centre coupling is no longer built inside out (from behind you saw through it to an off-centre silver cap); all basket parts concentric and the basket lined up with the hose (0.35b: hose met the coupling 32 mm off center). Hose fix, reel take-up (single player; multiplayer clients may not get the hose argument) and light sizes from 0.34 kept. 0.20: model 0.34 - new Navy-style drogue (fabric canopy, 24 struts, MA-4 style coupling, new texture); hose tip stays inside the coupling at every hose position (0.27-0.33 poked out the back of the coupling whenever the hose was not fully trailed); hose take-up: when the receiver pushes the basket in, the hose slides into the store like a reel; light sprites use ED Hornet-style minimum sizes (4.6 px nav, 8 px strobes, out to 10 km; was 11 / 20 px to 20 km) so distant lights are no longer big blobs. 0.19: model 0.33 adds the three landing-gear damage cells the Lua already declared (DCS logged \"No cell for property records FRONT_GEAR_BOX GEAR_L GEAR_R\" + \"Corrupt damage model\" for V224_MQ25); 0.18: tail strobe light source removed (lit the exhaust tube); lights a third below 0.16 (owner: overdone) - luminance 133-167, 20 px minimum size, 20 km (0.20: 4.6 / 8 px, 10 km); strobes + top beacon steady and brighter (DCS never flashes them for AI), brighter white tail/rear lights; red top beacon; red/green visible from the front only, white rear lights at the wingtips; beacons and strobes keep a dim steady glow; no dynamic light at the tail (bled into the nozzle); slimes saturated green (were pale); listed under USA in the Mission Editor (was red: Iran/Russia only); nav lights + slimes always on and self-lit (were dark at night), ED-style fake-light sprites at every light, white tail light moved to the tail centerline, strobes flash on DCS's switch; hose stays in the basket while plugged/reeling; aft-facing store lamps (amber ready / green fuel flowing); nav lights, strobes, formation slimes; submerged intake + blade antenna; real-shape V-tail fins with AAR Buffet nose art; gear strut/damage fix for runway starts; hook removed. Navy Tactical Paint Scheme with panel lines, fasteners, shading + weathering, official-geometry low-vis insignia, USN stencil markings (WK / 501) default + plain gray + orange test liveries; players plug and take fuel at 250+ KIAS; drogue tucks into the store when reeled in (hose hidden); store amber/green lamps (arg 72, KA-6D style); nav lights + strobes; retractable gear; 4096 liveries. AI receivers not re-tested - for testing only. Liveries: Navy TPS low-vis "
        "(default), plain Navy gray, Navy test orange. Separate from V224_Drones (no shared files). Install to Saved Games\\DCS.")
if STATUS: desc = STATUS + ' ' + desc
B = K / 'out' / NAME; shutil.rmtree(B, ignore_errors=True)
dst = B / INSTALL / 'Mods' / 'aircraft' / 'V224_MQ25'
(dst / 'Shapes').mkdir(parents=True); (dst / 'Textures').mkdir(); (dst / 'Liveries').mkdir()
shutil.copy(EDM or (SRC / 'Shapes' / 'mq25.edm'), dst / 'Shapes' / 'mq25.edm')
shutil.copy(SRC / 'Textures' / 'mq25_navy_tps.dds', dst / 'Textures')   # 0.7: default = Navy TPS (navy_gray moved to its livery folder)
shutil.copy(SRC / 'Textures' / 'mq25_drogue.dds', dst / 'Textures')
shutil.copy(SRC / 'Textures' / 'v224_fakelight.dds', dst / 'Textures')   # 0.11: fake light sprites (model 0.28)   # 0.3: hose + basket material 'Drogue', every livery
shutil.copytree(SRC / 'Liveries' / 'V224_MQ25', dst / 'Liveries' / 'V224_MQ25')
(dst / 'entry.lua').write_text(entry)
(B / 'modpack.xml').write_text('<Open_Mod_Manager_Package>\n\t<install>%s</install>\n\t<category>Generic</category>\n\t<description>%s</description>\n</Open_Mod_Manager_Package>\n'
    % (INSTALL, desc.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')))
(B / 'readme.md').write_text('# V224 MQ-25 Stingray TEST v%s\n\n%s\n' % (VER, desc))
th = K.parent / 'model' / 'out' / 'mq25_v27' / 'mq25_navy_tps_left34.png'
if th.exists():
    from PIL import Image
    im = Image.open(th).convert('RGB'); im.thumbnail((512, 512)); im.save(B / 'thumbnail.png')
ozp = K / 'out' / f'{NAME}.ozp'
if ozp.exists(): ozp.unlink()
with zipfile.ZipFile(ozp, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted(B.rglob('*')):
        rel = p.relative_to(B).as_posix()
        if p.is_dir(): z.write(p, rel + '/')
        else: z.write(p, rel, compress_type=zipfile.ZIP_STORED if p.suffix == '.dds' else zipfile.ZIP_DEFLATED)
print(ozp, ozp.stat().st_size)
