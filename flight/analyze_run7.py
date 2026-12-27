#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Run 7 (AI C-2A and S-3B Tanker, both landed) analyzed like run 5, plus the search for the AI's speed rule. -> analyze_run7.out"""
import csv,math,itertools
import numpy as np
g=9.80665;R0=1.225
A={'C2A':dict(u='N',S=65.03,cy0=0,cya=.117,cym=1.2,cyf=1.,cx0=.022,b=.0397,cg=.015,cf=.05,aoa=.14,fm=1.,vl=53.,vt=53.,cas=43.,mn=22405,mx=27216,me=15307,vopt=133.3,ald=30,vy=12),
   'S3B':dict(u='S',S=55.55,cy0=0,cya=.117,cym=1.4,cyf=1.6,cx0=.024,b=.0525,cg=.012,cf=.06,aoa=.14,fm=.655,vl=52.8,vt=60.,cas=54.,mn=19278,mx=23831,me=12088,vopt=180.,ald=20,vy=8),
   'MQ25':dict(S=45.,cy0=.2,cya=.08,cym=1.2,cyf=0.,cx0=.022,b=.04,cg=0,cf=0,aoa=3/57.3,fm=0,vl=70.,vt=70.,cas=600.,mn=14000,mx=20000,me=9000,vopt=175.,ald=20,vy=15)}
D={}
for r in csv.DictReader(open('run7_1hz.csv')): D.setdefault(r['u'],[]).append({k:(float(v) if k not in('u','phase') else v) for k,v in r.items()})
def win(n,a,b): return [r for r in D[A[n]['u']] if a<=r['t']<=b]
def CL(n,m,v): return 2*m*g/(R0*v*v*A[n]['S'])
deg=math.degrees
print('1. STEADY LEGS (n = load factor from bank is not removed). CL = weight/(qS); alpha_file = from the file lift curve; alpha_log = logged')
print(' type  t          leg                      ias    ias drift  mass    CL   a_file  a_log   path deg  gear flap')
for n,a,b,l in (('C2A',800,960,'route 400 km/h'),('C2A',1050,1078,'slow, clean, descending'),('C2A',1034,1048,'same, in the turn'),('C2A',1096,1108,'600 m level, gear+flaps'),('C2A',1130,1233,'final'),
 ('S3B',1080,1240,'route 400 km/h'),('S3B',1368,1396,'level 1,290 m, clean'),('S3B',1466,1482,'descending, clean, unsteady'),('S3B',1516,1526,'600 m level, gear+flaps'),('S3B',1535,1665,'final')):
    w=win(n,a,b); f=lambda k:np.mean([r[k] for r in w]); P=A[n]; v=f('ias'); m=f('mass'); cl=CL(n,m,v)*(math.cos(math.radians(3)) if l=='final' else 1)
    af=(cl-P['cy0']-P['cyf']*f('9'))/P['cya']
    print(f" {n:4s} {a}-{b:<5d} {l:28s} {v:6.2f} {w[-1]['ias']-w[0]['ias']:+6.2f} {m:8.0f} {cl:6.3f} {af:6.2f} {f('aoa'):6.2f} {deg(math.asin(f('vy')/f('tas'))):7.2f} {f('0'):5.1f} {f('9'):4.1f}")
print('\n2. FLAPS: actual CL (weight x load factor) against the file, with flaps, near lift-off')
for n,ts in (('C2A',(459,460,461,462)),('S3B',(822,823,824,825))):
    d={r['t']:r for r in D[A[n]['u']]}; P=A[n]
    for t in ts:
        r=d[t]; dv=(d[t+1]['vy']-d[t-1]['vy'])/2; gam=math.asin(r['vy']/r['tas']); nz=math.cos(gam)+dv/g*math.cos(gam)
        print(f"  {n} t={t}: CL {CL(n,r['mass'],r['ias'])*nz:.2f} at alpha {r['aoa']:.2f}, flap {r['9']:.2f}; file line gives {P['cya']*r['aoa']+P['cyf']*r['9']:.2f}; clean Cymax {P['cym']}")
print('\n3. TAKE-OFF')
for n,a,b in (('C2A',450,475),('S3B',809,845)):
    P=A[n]; w=win(n,a,b); m=w[0]['mass']; clt=P['cy0']+P['cya']*deg(P['aoa'])+P['cyf']*P['fm']; vp=math.sqrt(2*m*g/(R0*P['S']*clt))
    roll=next(r for r in w if r['ias']>30 and r['aoa']>min(x['aoa'] for x in w if x['ias']<r['ias']+.1 and x['ias']>20)+1.5); off=next(r for r in w if r['vy']>1)
    print(f"  {n}: predicted lift=weight at AOA_take_off with flaps {P['fm']}: {vp:.1f} IAS; nose starts up about {roll['ias']:.0f} ({roll['ias']/vp:.2f} x), climbing at {off['ias']:.1f} ({off['ias']/vp:.2f} x), alpha there {off['aoa']:.1f}, max pitch {max(r['pitch'] for r in w[:20]):.1f}; AOA_take_off {deg(P['aoa']):.1f}; V_take_off {P['vt']}")
print('  MQ25 (run 5 / bench): predicted 103.2 TAS; nose up 97 (0.94 x), off 110-112 (1.07 x); V_take_off 70')
print('\n4. DECELERATION, energy form (dV/dt + g vy/V), measured vs file drag at zero thrust')
for n,a,b,l in (('C2A',1000,1024,'clean, level'),('S3B',1440,1460,'clean, near level, turning'),('C2A',1112,1117,'gear+flaps, level'),('S3B',1509,1516,'gear+flaps, turning'),('C2A',1235,1241,'flare'),('S3B',1667,1675,'flare')):
    w=win(n,a,b); t=[r['t'] for r in w]; acc=np.polyfit(t,[r['tas'] for r in w],1)[0]; V=np.mean([r['tas'] for r in w]); vy=np.mean([r['vy'] for r in w]); P=A[n]; m=w[0]['mass']; cl=CL(n,m,np.mean([r['ias'] for r in w])); c=P['cx0']+P['b']*cl*cl+P['cg']*w[0]['0']+P['cf']*w[-1]['9']
    print(f"  {n} {a}-{b} {l:27s}: dV/dt {acc:+.2f}, energy {acc+g*vy/V:+.2f}, idle model {-c/cl*g:+.2f} m/s2")
print('  MQ25 run 5, level slowing leg: -0.027 against idle model -0.78')
print('\n5. FINAL: start and touchdown')
TD={}
for n,t0,td in (('C2A',1126,1243.03),('S3B',1530,1675.96)):
    r=min(D[A[n]['u']],key=lambda r:abs(r['t']-t0)); e=min(D[A[n]['u']],key=lambda r:abs(r['t']-td)); TD[n]=e['ias']
    print(f"  {n}: slope starts t={t0} at {r['alt']-161:.0f} m above the runway, {r['dist']/1000:.1f} km from the airport point; touchdown {e['ias']:.1f} IAS")
print('  MQ25: levelled at the same 603 m above sea level, gear and flaps down, never left it on final')
print('\n6. RULE SEARCH. k = flown IAS / reference speed. A rule must give the same k for every aircraft.')
OBS={'slow clean (before/at first descent)':dict(C2A=(82.38,18993),S3B=(np.mean([r['ias'] for r in win('S3B',1466,1482)]),15771),MQ25=(123.15,12650)),
     'final':dict(C2A=(73.63,18945),S3B=(58.87,15747)),'touchdown':dict(C2A=(TD['C2A'],18910),S3B=(TD['S3B'],15725))}
def refs(n,m):
    P=A[n]; v=lambda c: math.sqrt(2*m*g/(R0*P['S']*c)); at=P['cy0']+P['cya']*deg(P['aoa'])
    o={'V_land':P['vl'],'V_take_off':P['vt'],'CAS_min':P['cas'],'V_opt':P['vopt'],'stall clean':v(P['cym']),'stall full flap':v(P['cym']+P['cyf']),'stall take-off flap':v(P['cym']+P['cyf']*P['fm']),
      'AOA_take_off clean':v(at),'AOA_take_off full flap':v(at+P['cyf']),'AOA_take_off t/o flap':v(at+P['cyf']*P['fm']),'min-drag clean':v(math.sqrt(P['cx0']/P['b'])),'min-drag dirty':v(math.sqrt((P['cx0']+P['cg']+P['cf'])/P['b'])),'fixed alpha/CL (wing loading only)':v(1)}
    for k in('vl','vt','cas'):
        for q in('mn','mx','me'): o[f"{dict(vl='V_land',vt='V_take_off',cas='CAS_min')[k]}*sqrt(m/{dict(mn='M_nominal',mx='M_max',me='M_empty')[q]})"]=P[k]*math.sqrt(m/P[q])
    return o
for stage,ob in OBS.items():
    T=[]
    for name in refs('C2A',1):
        ks={n:v/refs(n,m)[name] for n,(v,m) in ob.items()}; x=list(ks.values()); T.append((max(x)/min(x)-1,name,ks))
    print(f' {stage}: '+', '.join(f'{n} {v:.1f} m/s at {m:.0f} kg (CL {CL(n,m,v):.3f})' for n,(v,m) in ob.items()))
    for s,name,ks in sorted(T): print(f"   spread {100*s:6.1f}%  {name:36s} "+'  '.join(f'{n} {k:.3f}' for n,k in ks.items()))
print(f"  touchdown/final: C2A {TD['C2A']/73.63:.3f}, S3B {TD['S3B']/58.87:.3f}")
