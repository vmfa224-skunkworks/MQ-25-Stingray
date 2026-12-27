# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Render the model through the fitted photo cameras (datum_fit.json).
blender -b mq25.blend -P datum_render.py -- FIT.json OUTDIR --render_r PATH --png F.png --photos o10,o11 [--gear o19] [--width 1400]
Writes OUTDIR/r_<cam>.png (painted) and OUTDIR/m_<cam>.png (alpha of the whole aircraft), OUTDIR/edges.json (chine + body outline)."""
import sys,json,os,math
A0=sys.argv[sys.argv.index('--')+1:];fit,out=A0[:2]
def o_(k,d=None): return A0[A0.index(k)+1] if k in A0 else d
photos=o_('--photos').split(',');gear=o_('--gear','').split(',');W=int(o_('--width','1400'))
sys.argv=[sys.argv[0],'--','--out',out,'--views','none','--png',o_('--png')]
g={'__name__':'rr','__file__':o_('--render_r')};exec(compile(open(o_('--render_r')).read(),'render_r','exec'),g)
import bpy;from mathutils import Matrix,Vector
F=json.load(open(fit))['cams'];sc=bpy.context.scene;cam=g['cam'];r=sc.render
for c in photos:
    d=F[c];w,h=d['wh'];R=Matrix(d['R']);t=Vector(d['t'])
    S=Matrix(((-1,0,0),(0,-1,0),(0,0,1)))                       # body (x aft, y right, z up) -> model (X fwd, Y left, Z up)
    o=-(R.transposed()@t)+Vector((7.5,0,0));loc=S@o+Vector((7.75,0,0))
    ax=S@R.transposed()                                         # columns: camera right, down, forward in model axes
    M=Matrix((ax.col[0],-ax.col[1],-ax.col[2])).transposed()
    cam.matrix_world=Matrix.Translation(loc)@M.to_4x4();cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36;cam.data.lens=d['f']*36/w
    cam.data.clip_start=1;cam.data.clip_end=2000
    k=W/w;r.resolution_x=W;r.resolution_y=round(h*k);r.resolution_percentage=100
    g['pose']({**g['UP'],**(g['DOWN'] if c in gear else {})})
    r.film_transparent=False;r.filepath=f'{out}/r_{c}.png';bpy.ops.render.render(write_still=True)
    r.film_transparent=True;r.image_settings.color_mode='RGBA';r.filepath=f'{out}/m_{c}.png';bpy.ops.render.render(write_still=True)
    r.image_settings.color_mode='RGB';print('VIEW',c,flush=True)
