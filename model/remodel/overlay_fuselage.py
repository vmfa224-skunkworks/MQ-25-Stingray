# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Draw a model's outline and sharp edges over the reference photos through the cameras of ref/camera_fit.py.
blender -b F.blend -P overlay_fuselage.py -- OUTDIR [prefix]    (needs OUTDIR/photo_cams.json; writes edges, then overlay_*.png)
python3 is called for the pictures (PIL)."""
import sys, json, os, subprocess
if 'bpy' in sys.modules or sys.argv[0].endswith('blender'):
    import bpy, numpy as np
    out = sys.argv[sys.argv.index('--')+1]; pre = (sys.argv[sys.argv.index('--')+2:] or ['mq25_'])[0]; cams = json.load(open(out+'/photo_cams.json')); res = {c: [] for c in cams}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith(pre) or 'duct' in o.name or 'nozzle' in o.name: continue
        me = o.data; M = np.array(o.matrix_world); v = np.array([p.co for p in me.vertices])@M[:3, :3].T+M[:3, 3]
        X = np.c_[7.75-v[:, 0], -v[:, 1], v[:, 2]]; e2f = {}
        fn = np.array([p.normal for p in me.polygons])@M[:3, :3].T; fc = np.array([v[p.vertices[0]] for p in me.polygons])
        for p in me.polygons:
            for k in p.edge_keys: e2f.setdefault(k, []).append(p.index)
        sharp = {tuple(sorted(e.vertices)) for e in me.edges if e.use_edge_sharp}
        for c, d in cams.items():
            A = np.array(d['R']); t = np.array(d['t']); Q = (X-[7.5, 0, 0])@A.T+t; P = d['f']*Q[:, :2]/Q[:, 2:]+np.array(d['wh'])/2
            cc = -A.T@t+[7.5, 0, 0]; cm = np.array([7.75-cc[0], -cc[1], cc[2]]); fr = ((cm-fc)*fn).sum(1) > 0
            for k, f in e2f.items():
                if len(f) != 2: continue
                s = fr[f[0]] != fr[f[1]]
                if s or (k in sharp and fr[f[0]]): res[c].append([*P[k[0]].tolist(), *P[k[1]].tolist(), int(s)])
    json.dump(res, open(out+'/edges.json', 'w')); subprocess.run(['/usr/bin/python3', __file__, out], check=True)
else:
    from PIL import Image, ImageDraw
    out = sys.argv[1]; E = json.load(open(out+'/edges.json')); R = os.path.dirname(os.path.abspath(__file__))+'/ref/'
    F = {'side': ('img/dvids_9641126.jpg', (190, 440, 1790, 780)), 'high': ('img/dvids_9693925.jpg', (480, 540, 1500, 760)), 'to': ('img/commons_t1_takeoff.jpg', (340, 420, 1720, 730)),
         'f35': ('img/commons_t1_refuel_f35c.jpg', (190, 340, 930, 500)), 'front': ('img/commons_stingray.jpg', (640, 60, 1440, 560)), 'deck': ('owner/01_t1_deck_top_view.webp', (0, 180, 600, 320))}
    for c, (f, box) in F.items():
        im = Image.open(R+f).convert('RGB').crop(box); s = 1900/im.width; im = im.resize((1900, int(im.height*s)), Image.LANCZOS); d = ImageDraw.Draw(im)
        for x0, y0, x1, y1, k in E[c]: d.line([((x0-box[0])*s, (y0-box[1])*s), ((x1-box[0])*s, (y1-box[1])*s)], fill=(255, 0, 255) if k else (0, 255, 255), width=2)
        im.save(f'{out}/overlay_{c}.png')
