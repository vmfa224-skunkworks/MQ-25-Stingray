#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Run 8: LA (all revised) landed, LB (CAS_min only) did not. Predictions vs results, refit, roll-outs, LB. -> analyze_run8.out"""
import csv,math
import numpy as np
from collections import defaultdict
g=9.80665;R0=1.225;deg=math.degrees;kt=1.94384
P={'C2A':dict(S=65.03,cy0=0,cya=.117,cym=1.2,cyf=1.,cx0=.022,b=.0397,cg=.015,cf=.05,at=8.02,vl=53.,mn=22405),
   'S3B':dict(S=55.55,cy0=0,cya=.117,cym=1.4,cyf=1.6,cx0=.024,b=.0525,cg=.012,cf=.06,at=8.02,vl=52.8,mn=19278),
   'LA':dict(S=45.,cy0=.2,cya=.09,cym=1.4,cyf=.9,cx0=.022,b=.04,cg=.02,cf=.06,at=8.,vl=52.,mn=14000),
   'LB':dict(S=45.,cy0=.2,cya=.08,cym=1.2,cyf=0,cx0=.022,b=.04,cg=0,cf=0,at=3.,vl=70.,mn=14000)}
D=defaultdict(list)
for f,mp in (('run7_1hz.csv',{'N':'C2A','S':'S3B'}),('run8_1hz.csv',{'N':'LA','S':'LB'})):
    for r in csv.DictReader(open(f)): D[mp[r['u']]].append({k:float(v) for k,v in r.items() if k not in('u','phase') and v not in('','-')})
w=lambda n,a,b:[r for r in D[n] if a<=r['t']<=b]
mean=lambda q,k:float(np.mean([r[k] for r in q]))
CL=lambda n,m,v:2*m*g/(R0*v*v*P[n]['S'])
V=lambda n,m,c:math.sqrt(2*m*g/(R0*P[n]['S']*c))
at=lambda n,t:min(D[n],key=lambda r:abs(r['t']-t))
print('1. FUEL AND SPEED ON THE LB HOLDING LEG: speed falls exactly as sqrt(mass), i.e. constant lift coefficient while dumping fuel')
for t in (1350,1450,1550,1650,1750):
    r=at('LB',t); print(f"  t={t} mass {r['mass']:.0f} ias {r['ias']:.2f} CL {CL('LB',r['mass'],r['ias']):.4f} alpha log {r['aoa']:.2f} dV/dt {np.polyfit([x['t'] for x in w('LB',t-25,t+15)],[x['tas'] for x in w('LB',t-25,t+15)],1)[0]:.4f}")
a,b=at('LB',1310),at('LB',1770); print(f"  dump rate {(a['mass']-b['mass'])/(b['t']-a['t']):.2f} kg/s; ends at {at('LB',1800)['mass']:.0f} kg = {at('LB',1800)['fuel']*100:.1f}% fuel")
v0,v1=124.8,113.1; m0=12750; print(f"  RUN 5 slowing leg re-read: TAS {v0}->{v1} at constant CL means mass {m0} -> {m0*(v1/v0)**2:.0f} kg over 443 s = {(m0-m0*(v1/v0)**2)/443:.1f} kg/s: the same fuel dump. Run 5 masses after t=1140 in analyze_log.out are therefore about 2.2 t too high.")
print('\n2. APPROACH SPEEDS, all with logged mass'); obs={}
S={'C2A':((1050,1078),(1130,1233),1243.03),'S3B':((1466,1482),(1535,1665),1675.96),'LA':((1000,1040),(1140,1247),1259.85),'LB':((1830,1860),(1880,1914),None)}
for n,(c,f,td) in S.items():
    o={}
    q=w(n,*c); o['clean']=(mean(q,'ias'),mean(q,'mass')); q=w(n,*f); o['final']=(mean(q,'ias'),mean(q,'mass')); pf=mean(q,'pitch'),mean(q,'aoa'),deg(math.asin(mean(q,'vy')/mean(q,'tas')))
    if td: o['td']=({'C2A':64.11,'S3B':52.05,'LA':55.99}[n],at(n,td)['mass'])
    obs[n]=o; al=(CL(n,o['final'][1],o['final'][0])-P[n]['cy0']-P[n]['cyf'])/P[n]['cya']
    print(f"  {n:4s}"+''.join(f" {k} {v:.1f} m/s ({v*kt:.0f} kt) CL {CL(n,m,v):.3f};" for k,(v,m) in o.items())+f" final path {pf[2]:.1f}, pitch {pf[0]:.1f}, alpha log {pf[1]:.1f} file {al:.1f}")
print('  k = speed / reference speed');
def ref(n,m):
    p=P[n];A=p['cy0']+p['cya']*p['at']; return {'full-flap stall':V(n,m,p['cym']+p['cyf']),'AOA_take_off + full flap':V(n,m,A+p['cyf']),'AOA_take_off clean':V(n,m,A),'clean stall':V(n,m,p['cym']),'flap+Cy0 lift only':V(n,m,max(p['cy0']+p['cyf'],.01)),'V_land':p['vl'],'V_land*sqrt(m/M_nominal)':p['vl']*math.sqrt(m/p['mn'])}
for st in ('clean','final','td'):
    T=[]
    for name in ref('LA',1):
        k={n:o[st][0]/ref(n,o[st][1])[name] for n,o in obs.items() if st in o}; x=[v for n,v in k.items() if n!='LB']; y=list(k.values()); T.append((max(x)/min(x)-1,max(y)/min(y)-1,name,k))
    print(' ',st)
    for s3,s4,name,k in sorted(T): print(f"    {name:26s} landed 3: {100*s3:5.1f}%  with LB: {100*s4:6.1f}%  "+' '.join(f'{n} {v:.3f}' for n,v in k.items()))
print('  touchdown/final:',' '.join(f"{n} {obs[n]['td'][0]/obs[n]['final'][0]:.3f}" for n in('C2A','S3B','LA')))
print('\n3. DECELERATION, energy form, vs file drag at zero thrust')
for n,a,b,l in (('C2A',1000,1024,'clean level'),('LA',954,988,'clean level'),('LA',1107,1113,'gear+flaps level')):
    q=w(n,a,b); acc=np.polyfit([r['t'] for r in q],[r['tas'] for r in q],1)[0]; e=acc+g*mean(q,'vy')/mean(q,'tas'); p=P[n]; m=mean(q,'mass'); cl=CL(n,m,mean(q,'ias')); c=p['cx0']+p['b']*cl*cl+(p['cg']*q[0]['0']+p['cf']*q[0]['9']); mod=-c/cl*g
    print(f"  {n} {l}: measured {e:.2f}, model {mod:.2f} m/s2, implied residual thrust {(e-mod)*m/1000:.1f} kN")
print('\n4. ROLL-OUT. L/W = file lift at the logged alpha and flap / weight')
for n,td in (('C2A',1243.03),('S3B',1675.96),('LA',1259.85)):
    q=[r for r in D[n] if td<=r['t']<=td+40]; p=P[n]; s=0;last=td;pr=q[0]; d={}
    for r in q:
        s+=(r['tas']+pr['tas'])/2*(r['t']-last); last=r['t']; pr=r
        for lim in (50,40,30,22): 
            if r['tas']<=lim and lim not in d: d[lim]=(s,r['t']-td)
    print(f"  {n}: touchdown {q[0]['tas']:.1f} TAS; to 50/40/30/22 m/s: "+', '.join(f"{v[0]:.0f} m {v[1]:.0f} s" for v in d.values()))
    for r in q[:20]: print(f"     +{r['t']-td:4.1f}s tas {r['tas']:5.1f} pitch {r['pitch']:5.2f} strut1 {r.get('1',0):.2f} L/W {(p['cy0']+p['cya']*r['aoa']+p['cyf']*r['9'])/CL(n,r['mass'],r['ias']):.2f}")
    f=lambda a,b: np.polyfit([r['t'] for r in q if a<=r['t']-td<=b],[r['tas'] for r in q if a<=r['t']-td<=b],1)[0]
    A={'C2A':((0,10),(14,18)),'S3B':((0,5),(7,11)),'LA':((0,12),(15.5,19.5))}[n]; print(f"     decel wheels-light {f(*A[0]):.2f}, braking {f(*A[1]):.2f} m/s2")
print('\n5. LB LOW PASSES')
for a,b in ((1870,1925),(2150,2212),(2440,2500)):
    q=w('LB',a,b); lo=min(q,key=lambda r:r['agl']); s=[r for r in q if r['agl']>40 and r['vy']<-5]; print(f"  lowest {lo['agl']:.0f} m at t={lo['t']:.0f}, ias {lo['ias']:.1f}, mass {lo['mass']:.0f}; slope vy {mean(s,'vy'):.2f}, path {deg(math.asin(mean(s,'vy')/mean(s,'tas'))):.1f} deg, alpha {mean(s,'aoa'):.2f}, CL {CL('LB',lo['mass'],mean(s,'ias')):.3f}; max climb after {max(r['vy'] for r in w('LB',lo['t'],lo['t']+12)):.0f} m/s")
r=at('LB',1900); c=CL('LB',r['mass'],r['ias']); print(f"  zero-thrust level deceleration there {(.022+.04*c*c)/c*g:.2f} m/s2, but on the 3 deg slope only {(.022+.04*c*c)/c*g-g*math.sin(math.radians(3)):.2f}")
print('\n6. MARGINS, LA numbers, refit band: final 1.45-1.60 x full-flap stall (LA itself 1.45), touchdown 1.26-1.39 (LA 1.26)')
p=P['LA']; kf=obs['LA']['final'][0]/V('LA',obs['LA']['final'][1],2.3); kd=obs['LA']['td'][0]/V('LA',obs['LA']['td'][1],2.3)
for m in (10500,12500,14000,15800):
    s=V('LA',m,2.3); vf=kf*s; q=.5*R0*vf*vf*45; cl=m*g/q; al=(cl-1.1)/.09; D_=q*(.022+.04*cl*cl+.08)
    print(f"  {m}: stall {s*kt:.0f} | expected final {vf*kt:.0f} (band {1.45*s*kt:.0f}-{1.6*s*kt:.0f}) | touchdown {kd*s*kt:.0f} (band {1.26*s*kt:.0f}-{1.39*s*kt:.0f}) | fixed-speed case: final 125 kt = {64.35/s:.2f}, touchdown 109 kt = {56/s:.2f} x stall | thrust on final {(D_-m*g*math.sin(math.radians(3)))/1000:.1f} kN")
print('\n7. NOSE-UP APPROACH VARIANT (LC), if final follows AOA_take_off + flap lift with LA ratio')
kA=obs['LA']['final'][0]/V('LA',obs['LA']['final'][1],1.82)
for a_,cf_ in ((8,.9),(12,.5),(12,.55)):
    A=.2+.09*a_+cf_; vf=kA*V('LA',12500,A); cl=CL('LA',12500,vf); al=(cl-.2-cf_)/.09; s=V('LA',12500,1.4+cf_); vt=.871*vf
    s0=.2+cf_; kfl=kf*s; al2=(CL('LA',12500,kfl)-s0)/.09
    print(f"  AOA_take_off {a_}, cy_flap {cf_}: angle rule: final {vf*kt:.0f} kt, alpha {al:.1f}, pitch {al-3:.1f}, {vf/s:.2f} x stall, touchdown {vt*kt:.0f} kt {vt/s:.2f} x | stall rule: final {kfl*kt:.0f} kt, alpha {al2:.1f}, pitch {al2-3:.1f}")
