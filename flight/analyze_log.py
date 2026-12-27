#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Question 3: what the logs say about the present MQ-25 numbers. Reads only; output -> analyze_log.out"""
import re, math, csv
import numpy as np
g=9.80665; S=45.; CY0,CYA,CX0,B=.2,.08,.022,.04
def rho(h): return 1.225*(1-2.25577e-5*h)**4.2559
def a(h): return math.sqrt(1.4*287.05*(288.15-.0065*h))
LAP=[(0,1),(.3,.86),(.5,.80),(.7,.76),(.9,.62),(1.1,.4)]
RISE=[(0,1),(.5,1),(.7,1.05),(.8,1.3),(.9,2.2),(1,4)]
f=lambda T,x: np.interp(x,[r[0] for r in T],[r[1] for r in T])
Tmax=lambda V,h: 44500*f(LAP,V/a(h))-2600*h/1000
D=lambda V,h,m,n=1: (lambda q: q*S*(CX0*f(RISE,V/a(h))+B*(n*m*g/(q*S))**2))(.5*rho(h)*V*V)
# ---------- A. runway bench 2026-12-19 (same numbers: V224_T_MQ25G0), has pitch, vy, fuel
R=[]
for l in open(sys.argv[1]):
    if 'type=V224_T_MQ25G0' not in l: continue
    d=dict(re.findall(r'(\w+)=(-?[\d.]+)',l.split('type=')[1])); R.append({k:float(v) for k,v in d.items()})
R=[r for r in R if 'gs' in r and 'fuel' in r and 'pitch' in r and 'y' in r and 'vy' in r and 'ground' in r and 'roll' in r and 't' in r]
R=[r for i,r in enumerate(R) if i==0 or r['t']>R[i-1]['t']]
seen={}; [seen.setdefault(r['t'],r) for r in R]; R=[seen[t] for t in sorted(seen)]
print('A. BENCH G0 (gs in kt, fuel = fraction of 6800 kg, M_empty 9000)')
print(' A1 lift law, wings level (|roll|<1), airborne, vy settled: CL needed vs Cy0+Cya*(pitch-gamma)')
X=[];Y=[]
for r in R:
    V=math.hypot(r['gs']*.514444,r['vy']); 
    if r['gs']>215 and abs(r['roll'])<.5 and r['gs']<304 and r['y']-r['ground']>8:
        m=9000+6800*r['fuel']; gam=math.degrees(math.asin(r['vy']/V)); al=r['pitch']-gam
        cl=m*g/(.5*rho(r['y'])*V*V*S); X.append(al);Y.append(cl)
        if len(X)%6==1: print(f"   t={r['t']:.1f} V={V:.1f} gamma={gam:.2f} alpha={al:.2f} CLneed={cl:.3f} model={CY0+CYA*al:.3f}")
k,c=np.polyfit(X,Y,1); print(f'   fit over {len(X)} samples: CL = {c:.3f} + {k:.4f}*alpha   (file: 0.2 + 0.08*alpha)')
print(' A2 full-power energy check, climb: (T-D)/m from dV/dt+g*vy/V vs model at MAX thrust')
for t0,t1 in ((206,222),(238,248),(252,260)):
    p=[r for r in R if t0<=r['t']<=t1]; V=[math.hypot(r['gs']*.514444,r['vy']) for r in p]; t=[r['t'] for r in p]
    acc=np.polyfit(t,V,1)[0]; Vm=np.mean(V); vy=np.mean([r['vy'] for r in p]); h=np.mean([r['y'] for r in p]); m=9000+6800*np.mean([r['fuel'] for r in p])
    ground=t1<225; d=(.5*rho(h)*Vm**2*S*(CX0+B*CY0**2)) if ground else D(Vm,h,m)
    print(f'   t {t0}-{t1}: V {Vm:.0f} m/s measured {acc+g*vy/Vm:.2f} m/s2, model {(Tmax(Vm,h)-d)/m:.2f}')
p=[r for r in R if 204<=r['t']<=370]; dm=6800*(p[0]['fuel']-p[-1]['fuel']); dt=p[-1]['t']-p[0]['t']
imp=sum(Tmax(math.hypot(r['gs']*.514444,r['vy']),r['y'])*dt/len(p) for r in p)
SFC=dm/imp; print(f' A3 fuel: {dm:.0f} kg in {dt:.0f} s = {dm/dt:.2f} kg/s; if at max thrust all the time -> {SFC:.2e} kg/N/s = {SFC*3600*g:.2f} kg/kgf/h (upper leg may be throttled: lower bound)')
# ---------- B. run5
W=[(float(r[0]),r[1],float(r[2]),float(r[3]),float(r[4]),float(r[5])) for r in csv.reader(open('run5_1hz.csv'))]
T=np.array([w[0] for w in W]);V=np.array([w[2] for w in W]);H=np.array([w[3] for w in W])
M=np.empty(len(W)); m=13000.
for i in range(len(W)):
    dt_=1 if i==0 else T[i]-T[i-1]
    h=min(H[i]+(0 if H[i]>1 else 0)+170,2000) if H[i]<50 else H[i]
    if W[i][1] in('parked-cold','started'): th=0
    elif W[i][1]=='taxi': th=1500      # assumption
    elif T[i]<488: th=Tmax(V[i],h)
    else: th=D(V[i],h,m)
    m-=th*SFC*dt_; M[i]=m
at=lambda t:int(np.argmin(abs(T-t)))
print('\nB. RUN 5 (height over the sea = agl; elsewhere marked). Mass integrated from A3 fuel rate (inference, +-150 kg)')
print(' B1 steady legs')
print('   t      V    ASL   mass    CL   alpha   D(kN)  Tmax(kN)')
for t,h,n in ((560,1700,'route 400 km/h'),(1110,1192,'tanker of leg 2'),(1200,1201,'slowing leg start'),(1560,1203,'slowing leg end'),(1598,1182,'landing logic takes over'),(1700,603,'pattern clean'),(1780,603,'flaps'),(1850,603,'flaps+gear'),(1950,603,'flaps+gear'),(2170,603,'2nd try flaps+gear')):
    i=at(t); q=.5*rho(h)*V[i]**2; cl=M[i]*g/(q*S)
    print(f'   {t:5d} {V[i]:6.1f} {h:5d} {M[i]:7.0f} {cl:.3f} {(cl-CY0)/CYA:5.2f} {D(V[i],h,M[i])/1e3:6.1f} {Tmax(V[i],h)/1e3:6.1f}  {n}')
print(' B2 slowing leg 1140-1583 s, constant height: is it a power-off (or fixed-throttle) deceleration?')
s=(T>1140)&(T<1583)
for t0 in range(1140,1580,110):
    q=(T>=t0)&(T<t0+110); print(f'   {t0}-{t0+110}: dV/dt = {np.polyfit(T[q],V[q],1)[0]:.4f} m/s2')
i=at(1200); print(f'   idle thrust 0 would give -{D(V[i],1201,M[i])/M[i]:.2f} m/s2; fixed throttle: time constant m/(dD/dV) = {M[i]/((D(V[i]+1,1201,M[i])-D(V[i]-1,1201,M[i]))/2):.0f} s -> decay would halve every {math.log(2)*M[i]/((D(V[i]+1,1201,M[i])-D(V[i]-1,1201,M[i]))/2):.0f} s; measured rate does not decay')
print(' B3 best deceleration really seen: total (dV/dt + g*sin gamma) = -(D-T)/m')
for t0,t1,n in ((493,501,'level-off at 1,500 m, over land/coast, height from agl'),(1602,1617,'start of descent over sea'),(1631,1642,'descent, agl over land'),(1657,1665,'')):
    q=(T>=t0)&(T<=t1); acc=np.polyfit(T[q],V[q],1)[0]; vy=np.polyfit(T[q],H[q],1)[0]; vm=V[q].mean(); hm=H[q].mean(); j=at((t0+t1)/2)
    print(f'   {t0}-{t1}: dV/dt {acc:+.2f} vy {vy:+.1f} -> (T-D)/m = {acc+g*vy/vm:+.2f} m/s2; idle T=0 model {-D(vm,hm,M[j])/M[j]:+.2f}   {n}')
print(' B4 approach speed law: E = V*sqrt(rho/1.225) and K = E^2/m  (constant K = constant lift coefficient)')
for t,h in ((1595,1190.6),(1600,1174.8),(1605,1153.5),(1610,1128.2),(1617,1088.4),(1700,603),(1800,603),(1950,603),(2060,603),(2170,603)):
    i=at(t); E=V[i]*math.sqrt(rho(h)/1.225); print(f'   t={t} V={V[i]:.1f} h={h:.0f} EAS={E:.2f} m/s ({E*1.94384:.1f} kt) mass={M[i]:.0f} CL={M[i]*g/(.5*1.225*E*E*S):.4f}')
i=at(1700); cl=M[i]*g/(.5*rho(603)*V[i]**2*S)
vs=math.sqrt(2*M[i]*g/(rho(603)*S*1.2)); v3=math.sqrt(2*M[i]*g/(rho(603)*S*(CY0+CYA*3)))
print(f'   hypotheses for the chosen speed at t=1700: V/Vs(Cymax 1.2) = {V[i]/vs:.3f}; V/V(alpha = AOA_take_off 3 deg) = {V[i]/v3:.3f}; V/V_land = {V[i]/70:.3f}')
print(' B5 take-off: V where lift = weight at alpha 3 deg')
m=12950; print(f'   {math.sqrt(2*m*g/(rho(170)*S*(CY0+CYA*3))):.1f} m/s predicted; bench rotation starts near 189 kt = 97.2, weight off wheels 213-215 kt = 110; run5 112.2 m/s; V_take_off = 70')
q=(T>=403)&(T<=436); print(f'   run5 roll: {np.polyfit(T[(T>=403)&(T<=412)],V[(T>=403)&(T<=412)],1)[0]:.2f} m/s2 early; distance 401-437 s = {np.trapezoid(V[(T>=399)&(T<=437)],T[(T>=399)&(T<=437)]):.0f} m')
