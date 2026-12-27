# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Folded aircraft through the cameras of the owner's photos 05 and 14, photo | model. Needs a blend with the fold actions ON (after fold_parent_r.py, or
part_wing_tail.fold_actions(True) on a copy) and its textures.
blender -b FILE.blend -P fold_pairs.py -- OUTDIR NAMEPATTERN        NAMEPATTERN e.g. r8_paint_owner%s_pair.png -> two pictures
fold_cams.json: R rows = camera right, down, forward in model axes, o = camera place, f = focal length in pixels of wh. Refitted 2026-12-23 on 10 and 12
points read off the earlier fitted renders (fold_owner05_pair, fold_owner14_pair): 2.0 and 2.9 px rms at 1576 px width."""
import sys, os, json, subprocess
H = os.path.dirname(os.path.abspath(__file__)); out, name = sys.argv[sys.argv.index('--')+1:][:2]; REN = os.path.join(H, '..', '..', 'render_r.py')
sys.argv = [sys.argv[0], '--', '--out', out, '--views', 'none']; g = {'__name__': 'rr', '__file__': REN}; exec(compile(open(REN).read(), 'render_r', 'exec'), g)
import bpy; from mathutils import Matrix, Vector
PIC = {'05': '05_t1_ground_wings_folded_store.webp', '14': '14_t1_deck_nose_on_wings_folded.png'}; r = bpy.context.scene.render
for c, d in json.load(open(os.path.join(H, 'fold_cams.json'))).items():
    x, y, z = (Vector(v) for v in d['R']); cam = g['cam']; cam.matrix_world = Matrix.Translation(Vector(d['o'])) @ Matrix((x, -y, -z)).transposed().to_4x4(); w, h = d['wh']
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.lens = d['f']*36/w; r.resolution_x, r.resolution_y = w, h; g['pose']({0: 1., 3: 1., 5: 1., 8: 1., 72: 1.}); f = os.path.join(out, f'_m{c}.png'); r.filepath = f; bpy.ops.render.render(write_still=True)
    P = "import sys;from PIL import Image;p,m,o=sys.argv[1:];m=Image.open(m).convert('RGB');p=Image.open(p).convert('RGB').resize(m.size,3);C=Image.new('RGB',(2*m.width+10,m.height));C.paste(p,(0,0));C.paste(m,(m.width+10,0));C.save(o)"
    subprocess.run(['python3', '-c', P, os.path.join(H, '..', 'owner', PIC[c]), f, os.path.join(out, name % c)], check=True); os.remove(f); print('VIEW pair', c)
