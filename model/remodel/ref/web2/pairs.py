# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""pairs.py FIT.json BODY.npz RENDERDIR OUTDIR : photo | model pairs, outline overlays"""
import sys,json,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import compare as K
fit,_,rd,out=sys.argv[1:5];F=json.load(open(fit))['cams'];K.F=F;H=os.path.dirname(os.path.abspath(__file__))+'/../'
S={'o10':('owner/10_level_flight_left_side_horizon.png',(20,190,760,430),'datum_owner10'),'o11':('owner/11_t1_flight_left_side_from_below.png',(5,85,735,315),'datum_owner11'),
'o12':('owner/12_t1_hose_trailed_left_above_behind.webp',(60,120,1240,480),'datum_owner12'),'o17':('owner/17_gray_mq25a_right_side_banked.png',(20,180,490,420),'datum_owner17'),
'o19':('owner/19_t1_liftoff_left_side_runway.webp',(40,200,980,580),'datum_owner19'),'deck1':('img/commons_t1_deck1.jpg',(500,740,1910,1130),'datum_deck_bush'),
'pax1':('web2/pax_10171805.jpg',(230,400,1970,830),'datum_pax_ground'),'side':('img/dvids_9641126.jpg',(180,330,1800,920),'datum_dvids9641126')}
ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20)
E=K.E
for c,(f,b,n) in S.items():
    if not os.path.exists(f'{rd}/r_{c}.png'): continue
    w,h=F[c]['wh'];im=Image.open(H+f).convert('RGB').resize((w,h),3);W=1100;k=W/(b[2]-b[0]);hh=round((b[3]-b[1])*k)
    crop=lambda q,box=b:q.crop(box).resize((W,hh),Image.LANCZOS)
    r=Image.open(f'{rd}/r_{c}.png').convert('RGB');m=Image.open(f'{rd}/m_{c}.png').split()[-1];q=r.width/w
    bb=tuple(round(v*q) for v in b);P=crop(im);M=r.crop(bb).resize((W,hh),3);A=m.crop(bb).resize((W,hh),3)
    C=Image.new('RGB',(2*W+10,hh+34),(18,18,20));C.paste(P,(0,34));C.paste(M,(W+10,34));d=ImageDraw.Draw(C)
    d.text((8,5),'PHOTO',font=ft,fill=(230,230,230));d.text((W+18,5),'OUR MODEL, same fitted camera',font=ft,fill=(230,230,230));C.save(f'{out}/{n}_pair.png')
    k2=1800/(b[2]-b[0]);O=im.crop(b).resize((1800,round((b[3]-b[1])*k2)),3);A=np.asarray(m.crop(bb).resize(O.size,3))>127
    ed=A^(np.asarray(Image.fromarray((A*255).astype('uint8')).filter(ImageFilter.MinFilter(5)))>127)
    a=np.array(O);a[ed]=(255,0,255);O=Image.fromarray(a);d=ImageDraw.Draw(O)
    CH=K.CH*[1,-1,1] if c in('deck1','o17') else K.CH;p,_=K.prj(c,CH);p=(p-[b[0],b[1]])*k2;d.line([tuple(v) for v in p],fill=(0,255,255),width=2)
    d.rectangle((0,0,760,28),fill=(18,18,20));d.text((6,3),'magenta = our model outline, cyan = our chine edge',font=ft,fill=(230,230,230));O.save(f'{out}/{n}_overlay.png');print(n)
