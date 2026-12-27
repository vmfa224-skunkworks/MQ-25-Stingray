#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""How stock AI tankers fly pattern and approach, from Tacview recordings already on this machine (read only).
Speed = from position differences (ground speed; wind not removed). Output -> ai_landings.out"""
import zipfile,re,glob,math,sys
P=sys.argv[1:]                      # Tacview recordings (.acmi)
want=re.compile(r'Name=(S-3B Tanker|KC130|KC-135|KC135MPRS|C-130J-30|E-2C)[,\n\r]')
for p in P:
    c=glob.glob(p,recursive=True)
    if not c: print('missing',p); continue
    f=c[0]; h=(lambda z:z.open(z.namelist()[0]))(zipfile.ZipFile(f)) if zipfile.is_zipfile(f) else open(f,'rb')
    t=0;n={};pos={};tr={};nb=set();la=lo=0
    for l in h:
        if l[:1]==b'#': t=float(l[1:]); continue
        if l.split(b',',1)[0] not in nb and b'Name=' not in l and l[:2]!=b'0,': continue
        l=l.decode('utf8','replace')
        if l.startswith('0,'):
            m=re.search(r'ReferenceLatitude=([-\d.]+)',l); la=float(m.group(1)) if m else la
            m=re.search(r'ReferenceLongitude=([-\d.]+)',l); lo=float(m.group(1)) if m else lo
        i=l.split(',',1)[0]
        if 'Name=' in l:
            m=want.search(l)
            if m: n[i]=m.group(1); nb.add(i.encode()); pos[i]=[None]*3; tr[i]=[]
        if i in n:
            m=re.search(r'T=([^,\n\r]*)',l)
            if m:
                a=m.group(1).split('|')
                for k in range(3):
                    if len(a)>k and a[k]: pos[i][k]=float(a[k])
                if None not in pos[i] and (not tr[i] or t-tr[i][-1][0]>=4): tr[i].append((t,*pos[i]))
    sys.stdout.flush(); print('\n==',f.split('/')[-1],'reflat',la)
    for i,x in tr.items():
        s=[]
        for u,v in zip(x,x[1:]):
            dt=v[0]-u[0]
            if dt>12: continue
            dy=(v[2]-u[2])*111320; dx=(v[1]-u[1])*111320*math.cos(math.radians(la+v[2]))
            s.append((v[0],math.sqrt(dx*dx+dy*dy+(v[3]-u[3])**2)/dt,v[3],(v[3]-u[3])/dt))
        if not s: continue
        top=max(q[2] for q in s); end=s[-1]
        itop=max(k for k,q in enumerate(s) if q[2]>top-100)
        d=s[itop:]
        print(f'{n[i]:12s} {i} n={len(s)} t {s[0][0]:.0f}-{end[0]:.0f} first alt {s[0][2]:.0f} spd {s[0][1]:.0f}; top {top:.0f}; last alt {end[2]:.0f} spd {end[1]:.0f}')
        if end[2]<1200 and top>1500 and len(d)>10:
            step=max(1,len(d)//45)
            print('    '+' | '.join(f'{q[0]:.0f}s {q[1]:.0f}m/s {q[2]:.0f}m' for q in d[-600::step]))
