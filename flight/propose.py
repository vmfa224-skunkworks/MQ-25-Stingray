#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""MQ-25 proposed flight numbers: what they predict, next to the present ones. Output -> propose.out
Assumed DCS lift law with flaps: CL = Cy0 + Cya*alpha + cy_flap*flap, limit Cymax + cy_flap*flap (additive limit = inference); drag CD = Cx0 + B*CL^2 + B4*CL^4 + gear + flap."""
import math
import numpy as np
g=9.80665;S=45.
def rho(h): return 1.225*(1-2.25577e-5*h)**4.2559
def snd(h): return math.sqrt(1.4*287.05*(288.15-.0065*h))
LAP=[(0,1),(.3,.86),(.5,.80),(.7,.76),(.9,.62),(1.1,.4)]
RISE=[(0,1),(.5,1),(.7,1.05),(.8,1.3),(.9,2.2),(1,4)]
f=lambda T,x: np.interp(x,[r[0] for r in T],[r[1] for r in T])
OLD=dict(n='present',cy0=.2,cya=.08,cym=1.2,b=.04,gear=0,flap=0,cyf=0,brk=0,aoa=3,fm=0,vland=70)
NEW=dict(n='revised',cy0=.2,cya=.09,cym=1.40,b=.04,gear=.020,flap=.060,cyf=.90,brk=0,aoa=8,fm=.5,vland=52)
def cd(P,cl,M=0,gear=0,fl=0): return .022*f(RISE,M)+P['b']*cl**2+.0001*cl**4+gear*P['gear']+fl*P['flap']
def T(V,h): return 44500*f(LAP,V/snd(h))-2600*h/1000
def vs(P,m,h=0,fl=0): return math.sqrt(2*m*g/(rho(h)*S*(P['cym']+P['cyf']*fl)))
kt=1.94384
for P in (OLD,NEW):
    print(f"\n===== {P['n']} =====  {P}")
    print('stall (sea level): mass  clean  half  full flaps [kt] | V_land/Vs full')
    for m in (10500,12500,14000,15800,20000): print(f"  {m:6d} {vs(P,m)*kt:6.0f} {vs(P,m,0,.5)*kt:6.0f} {vs(P,m,0,1)*kt:6.0f}   {P['vland']/vs(P,m,0,1):.2f}  (if flaps do NOT raise the limit: {P['vland']/vs(P,m):.2f})")
    print('approach, gear+full flaps, 3 deg glide, sea level: mass V[kt] CL alpha  D[kN] thrust needed[kN] L/D')
    for m in (10500,12500,14000):
        for V in (P['vland'],):
            q=.5*1.225*V*V*S; cl=m*g*math.cos(math.radians(3))/q; al=(cl-P['cy0']-P['cyf'])/P['cya']; D=q*cd(P,cl,V/340,1,1)
            print(f"  {m:6d} {V*kt:5.0f} {cl:.2f} {al:5.1f} {D/1e3:5.1f} {(D-m*g*math.sin(math.radians(3)))/1e3:5.1f} {cl/(D/q):.1f}")
    print('deceleration level, idle thrust 0, 600 m, 12,500 kg, gear+flaps down: from 245 kt TAS (126 m/s)')
    for gear,fl in ((0,0),(1,1)):
        V=126.;t=x=0;out=[]
        marks=[100,80,70,65]
        while V>62 and t<900:
            q=.5*rho(600)*V*V*S; a=q*cd(P,12500*g/q,V/338,gear,fl)/12500
            if t==0: a0=a
            V-=a*.1;t+=.1;x+=V*.1
            while marks and V<=marks[0]: out.append(f'{marks[0]} m/s {t:.0f} s'); marks.pop(0)
        print(f"  gear {gear} flaps {fl}: first {a0:.2f} m/s2; "+', '.join(out)+f'; 62 m/s after {t:.0f} s, {x/1852:.1f} nm'+('  (below clean stall: not flyable)' if vs(P,12500,600,fl)>62 else ''))
    print('steepest steady descent at idle, 12,500 kg:', ', '.join(f"{lab} {V*kt:.0f} kt {math.degrees(math.asin(cd(P,12500*g/(.5*1.225*V*V*S),V/340,c,c)*.5*1.225*V*V*S/(12500*g))):.1f} deg" for lab,V,c in (('clean',126,0),('gear+flaps',126,1),('gear+flaps',P['vland'],1))))
    print('take-off, runway, field 170 m, flaps =',P['fm'])
    for m in (13000,15800,20000):
        cl=P['cy0']+P['cya']*P['aoa']+P['cyf']*P['fm']; vl=math.sqrt(2*m*g/(rho(170)*S*cl)); V=0.;x=t=0
        while V<vl:
            q=.5*rho(170)*V*V*S; clg=P['cy0']+P['cyf']*P['fm']; a=(T(V,170)-q*cd(P,clg,V/340,1,P['fm'])-.02*(m*g-min(q*clg,m*g)))/m; V+=a*.02;t+=.02;x+=V*.02
        print(f"  {m:6d} kg: lift=weight at alpha {P['aoa']}: CL {cl:.2f}, {vl:.1f} m/s = {vl*kt:.0f} kt, roll {x:.0f} m, {t:.0f} s; margin over stall {vl/vs(P,m,170,P['fm']):.2f}")
    print('OLD v1 hypotheses, both rejected by run 7, 12,500 kg at 600 m ASL: 2.015*Vs(clean Cymax) =',round(2.015*vs(P,12500,600)*kt),'kt TAS;  1.22*V(alpha=AOA_take_off, clean) =',round(1.22*math.sqrt(2*12500*g/(rho(600)*S*(P['cy0']+P['cya']*P['aoa'])))*kt),'kt TAS')
    print('cruise at 6 km: KIAS(EAS) mass alpha  D[kN] Tmax[kN] | level top speed, climb')
    for m in (14000,18000):
        for k in (190,250,300):
            E=k/kt; V=E*math.sqrt(1.225/rho(6000)); q=.5*1.225*E*E*S; cl=m*g/q; D=q*cd(P,cl,V/snd(6000)); print(f"  {k} {m} {(cl-P['cy0'])/P['cya']:5.1f} {D/1e3:5.1f} {T(V,6000)/1e3:5.1f}  M{V/snd(6000):.2f}")
        for h in (0,6000):
            best=(0,0); top=0
            for V in np.arange(70,280,.5):
                q=.5*rho(h)*V*V*S; cl=m*g/q
                if cl>P['cym']: continue
                ex=T(V,h)-q*cd(P,cl,V/snd(h))
                if ex>=0: top=V
                if ex*V/(m*g)>best[0]: best=(ex*V/(m*g),V)
            print(f"  {m} kg, {h} m: top level {top:.0f} m/s = {top*math.sqrt(rho(h)/1.225)*kt:.0f} KEAS M{top/snd(h):.2f} (Lua cap v_max 250, mach_max 0.78); best climb {best[0]:.0f} m/s at {best[1]:.0f} m/s (Vy_max caps the AI at 15)")
    print('go-around, gear+full flaps, V_land, 12,500 kg:', end=' ')
    V=P['vland'];q=.5*1.225*V*V*S;cl=12500*g/q; print(f"climb {(T(V,0)-q*cd(P,cl,V/340,1,1))*V/(12500*g):.1f} m/s")
    print('catapult end speed needed (1.1 Vs, take-off flaps), 15,800 / 20,000 kg:', ' / '.join(f'{1.1*vs(P,m,0,P["fm"])*kt:.0f} kt' for m in (15800,20000)))
print('\n===== final approach: can it slow down on the 3 deg slope? idle thrust 0, start 126.7 m/s TAS, 415 m above the field, 12,500 kg, gear+flaps down =====')
for P in (OLD,NEW):
    V=126.7;h=415.;t=0
    while h>15 and V>P['vland']:
        q=.5*rho(h+190)*V*V*S; V-=(q*cd(P,12500*g/q,V/338,1,1)/12500-g*math.sin(math.radians(3)))*.05; h-=V*math.sin(math.radians(3))*.05;t+=.05
    print(f"  {P['n']}: after {t:.0f} s, height {h:.0f} m, speed {V:.0f} m/s = {V*kt:.0f} kt (V_land {P['vland']*kt:.0f} kt)")
print('  height at which present numbers would have to start slowing on the slope to reach 70 m/s at 15 m:',end=' ')
V=70.;h=15.
while V<126.7:
    q=.5*rho(h+190)*V*V*S; V+=(q*cd(OLD,12500*g/q,V/338,1,1)/12500-g*math.sin(math.radians(3)))*.05; h+=V*math.sin(math.radians(3))*.05
print(f'{h:.0f} m = {h/math.tan(math.radians(3))/1852:.1f} nm')
print('\n===== what the AI would fly (run 7 ratios, C-2A and S-3B): final 1.51-1.60 x full-flap stall, touchdown 1.34-1.39 x; V_land reading: final 1.115-1.39 x V_land, touchdown 0.985-1.21 x =====')
for P in (OLD,NEW):
    print(' ',P['n'],'V_land band: final %.0f-%.0f kt, touchdown %.0f-%.0f kt'%tuple(P['vland']*kt*x for x in (1.115,1.39,.985,1.21)))
    for m in (10500,11500,12500,14000,15800):
        s=vs(P,m,0,1); f_=1.555*s; q=.5*1.225*f_**2*S; cl=m*g*math.cos(math.radians(3))/q; al=(cl-P['cy0']-P['cyf'])/P['cya']; D=q*cd(P,cl,f_/340,1,1)
        print(f"   {m} kg: stall {s*kt:4.0f} | final {1.51*s*kt:4.0f}-{1.60*s*kt:4.0f} kt, alpha {al:5.1f}, pitch {al-3:5.1f}, thrust {(D-m*g*math.sin(math.radians(3)))/1e3:5.1f} kN | touchdown {1.34*s*kt:4.0f}-{1.39*s*kt:4.0f} kt | worst case touchdown 0.985 V_land = {.985*P['vland']/s:.2f} x stall")
    V=126.7;h=443.;t=0;Vf=1.555*vs(P,12500,0,1)
    while h>15 and V>Vf:
        q=.5*rho(h+161)*V*V*S; V-=(q*cd(P,12500*g/q,V/338,1,1)/12500-g*math.sin(math.radians(3)))*.05; h-=V*math.sin(math.radians(3))*.05;t+=.05
    print(f"   from 126.7 m/s at the slope start (443 m), idle: {t:.0f} s later {V:.0f} m/s at {h:.0f} m (target final {Vf:.0f} m/s)")
    for m in (13000,15800):
        v=math.sqrt(2*m*g/(1.225*S*(P['cy0']+P['cya']*P['aoa']+P['cyf']*P['fm']))); print(f"   take-off {m} kg: nose up near {.92*v*kt:.0f} kt, climbing {1.07*v*kt:.0f}-{1.2*v*kt:.0f} kt (run 5/7 ratios)")
