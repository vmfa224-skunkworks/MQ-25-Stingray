#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Run 9 (carrier controls) re-analysis and MQ-25 R4 launch / trap predictions. -> analyze_run9.out"""
from r9io import *
import numpy as np
g=9.80665;R0=1.225;kt=1.94384;rad=math.radians;deg=math.degrees
D=W();Fa=F()
A={'GROUND N':dict(n='C2A',S=65.03,cy0=0,cya=.117,cym=1.2,cyf=1.,vl=53.,cas=43.,at=8.02),'GROUND S':dict(n='S3B',S=55.55,cy0=0,cya=.117,cym=1.4,cyf=1.6,vl=52.8,cas=54.,at=8.02)}
print('1. FLAP LIFT AGAINST SPEED: (weight x load factor)/(qS) - Cy0 - Cya*alpha, flaps full, gear pattern')
Q={}
for u,p in A.items():
    by={r['t']:r for r in D[u]}; X=[]
    for r in D[u]:
        a,b=by.get(r['t']-1),by.get(r['t']+1)
        if r['9']<.99 or r['alt']<30 or r['ias']<35 or not a or not b: continue
        vd=(b['vy']-a['vy'])/2; gam=math.asin(r['vy']/r['tas']); nz=(math.cos(gam)+vd/g)/math.cos(rad(r['bank']))
        if abs(vd)>.3: continue
        X.append((r['ias'],2*r['mass']*g*nz/(R0*r['ias']**2*p['S'])-p['cya']*r['aoa']-p['cy0'],r['aoa']))
    X=np.array(X); Q[u]=X; print(' ',p['n'],f"n={len(X)} ias {X[:,0].min():.1f}-{X[:,0].max():.1f}, alpha up to {X[:,2].max():.1f}")
    for lo,hi in ((43,44.5),(44.5,45),(45,46),(46,48),(48,51),(51,54),(54,56),(56,62),(62,120)):
        s=X[(X[:,0]>=lo)&(X[:,0]<hi)]
        if len(s): v=s[:,0].mean(); print(f"     ias {v:5.1f}: flap lift {s[:,1].mean():.3f} (n {len(s)}); cy_flap x min(1,(V/V_land)^2) = {p['cyf']*min(1,(v/p['vl'])**2):.3f}; with CAS_min instead {p['cyf']*min(1,(v/p['cas'])**2):.3f}")
X=Q['GROUND S']; s=X[X[:,0]<51]
best=min(((np.sqrt(np.mean((s[:,1]-1.6*(s[:,0]/v0)**e)**2)),v0,e) for v0 in np.arange(48,62,.1) for e in np.arange(.5,4.1,.1)))
b2=min(((np.sqrt(np.mean((s[:,1]-1.6*(s[:,0]/v0)**2)**2)),v0) for v0 in np.arange(48,62,.05)))
print(f"  S3B below 51 m/s: free fit exponent {best[2]:.1f}, V0 {best[1]:.1f} (rms {best[0]:.3f}); exponent fixed 2: V0 {b2[1]:.2f} (rms {b2[0]:.3f}); V_land 52.8, CAS_min 54, V_take_off 60")
def flap(V,cyf,vl): return cyf*min(1,(V/vl)**2)
def vstall(m,S,cym,cyf,vl):
    V=80.
    while .5*R0*V*V*S*(cym+flap(V,cyf,vl))>m*g: V-=.02
    return V
print('\n2. GROOVE, 20 to 3 s before the end (5 Hz lines) and level downwind')
end={'GROUND N':1350.9,'GROUND S':1717.5}
for u,p in A.items():
    q=[r for r in Fa[u] if end[u]-20<=r['t']<=end[u]-3 and r['air']==1]; m=[r for r in D[u] if r['t']<=end[u]][-5]['mass']; f=lambda k:np.mean([r[k] for r in q]); v=f('ias')
    naive=math.sqrt(2*m*g/(R0*p['S']*(p['cym']+p['cyf']))); tr=vstall(m,p['S'],p['cym'],p['cyf'],p['vl']); vat=math.sqrt(2*m*g/(R0*p['S']*(p['cya']*p['at']+p['cyf'])))
    clo=f('rs'); print(f"  {p['n']} m {m:.0f}: ias {v:.1f} ({v*kt:.0f} kt) aoa {f('aoa'):.2f} pitch {f('pitch'):.2f} sink {-f('vy'):.2f} | k naive full-flap stall {v/naive:.3f}, k stall with the flap law {v/tr:.3f} ({tr*kt:.0f} kt), k AOA_take_off+flap {v/vat:.3f}, k V_land {v/p['vl']:.3f}; air path {deg(math.asin(f('vy')/f('gs'))):.2f}")
print('\n3. CATAPULT')
for u,a,b in (('GROUND N',258.7,262.5),('GROUND S',581.1,584.9)):
    p=A[u]; q=[r for r in Fa[u] if a<=r['t']<=b]; acc=np.polyfit([r['t'] for r in q],[r['rs'] for r in q],1)[0]; print(f"  {p['n']}: acceleration {acc:.2f} m/s2, last deck speed {q[-1]['rs']:.1f}, stroke distance {q[-1]['rx']-q[0]['rx']:.0f} m")
    m=[r for r in D[u] if r['t']<=b][-1]['mass']; fl=[r for r in D[u] if r['t']<=b][-1]['9']
    w=[r for r in Fa[u] if b<r['t']<=b+8]; h0=w[0]['rh']
    print('    after the bow: t, ias, alpha, file L/W, height change, vy')
    for r in w[:16]+w[16::5]: print(f"     {r['t']-b:4.1f} {r['ias']:5.1f} {r['aoa']:5.2f}  {(.5*R0*r['ias']**2*p['S']*(p['cya']*r['aoa']+p['cyf']*fl))/(m*g):.2f} {r['rh']-h0:+6.2f} {r['vy']:+.2f}")
    p['shot']=(m,fl,w)
print('\n4. LAUNCH MODEL: alpha ramps from the deck value to alpha_max in 1.4 s, thrust table, flap law; then alpha held unless the climb exceeds 3 deg')
LAP=[(0,1),(.3,.86),(.5,.80),(.7,.76)]
def fly(m,wod,fl,am,S=45.,cy0=.2,cya=.09,cyf=.9,vl=52.,T0=44500,cx0=.022,b=.04,cg=.02,cf=.06,rs=48.4,a0=.5):
    V=(rs+wod/kt)*.989; vy=0;h=0;lo=0;t=0
    while t<12:
        gam=vy/V; a=a0+(am-a0)*min(1,t/1.4)
        if gam>rad(3): a=min(a,max(0,(2*m*g/(R0*V*V*S)-cy0-flap(V,cyf*fl,vl))/cya))
        cl=cy0+cya*a+flap(V,cyf*fl,vl); q=.5*R0*V*V*S; th=T0*np.interp(V/340,[x[0] for x in LAP],[x[1] for x in LAP]); d=q*(cx0+b*cl*cl+cg+cf*fl)
        V+=((th*math.cos(rad(a))-d)/m-g*gam)*.02; vy+=((q*cl+th*math.sin(rad(a)))/m-g)*.02; h+=vy*.02; lo=min(lo,h); t+=.02
    return lo,h
def need(m,wod,fl,vl=52.):
    V=(48.4+wod/kt)*.989; return (2*m*g/(R0*V*V*45)-.2-flap(V,.9*fl,vl))/.09
for fl in (.5,1.):
    print(f'  flaps_maneuver {fl}: heaviest launch, kg. no-sink = lift equals weight at the bow speed; "2 m" = model, loses at most 2 m of the 20 m deck height')
    for wod in (0,15,25,30):
        V=(48.4+wod/kt)*.989; o=[]
        for am in (3.6,5.,8.):
            st=.5*R0*V*V*45*(.2+.09*am+flap(V,.9*fl,52))/g
            m=8000
            while m<26000 and fly(m,wod,fl,am)[0]>-2: m+=50
            o.append(f'alpha {am}: no-sink {st:6.0f}, 2 m {m:6.0f}')
        print(f'   {wod:2d} kt over deck, bow {V*kt:.0f} kt IAS | '+' | '.join(o))
    for m in (12500,14000,15800,20000):
        print(f'   {m} kg: '+'; '.join(f"{w_} kt: alpha for lift=weight {need(m,w_,fl):.1f}, loses {-fly(m,w_,fl,8)[0]:.1f} m at alpha 8" for w_ in (0,15,25,30))+f"; bow at 25 kt = {(48.4+25/kt)*.989/vstall(m,45,1.4,.9*fl,52):.2f} x stall")
print('\n  runway cost of flaps_maneuver 1.0 (field 170 m)')
for fl in (.5,1.):
    for m in (13000,15800):
        cl=.2+.72+.9*fl; v=math.sqrt(2*m*g/(R0*45*cl)); V=x=0.
        while V<1.08*v/.99:
            q=.5*R0*V*V*45; cg_=.2+flap(V,.9*fl,52); L=min(q*cg_,m*g); V+=(44500*np.interp(V/340,[0,.3],[1,.86])-q*(.022+.04*cg_**2+.02+.06*fl)-.02*(m*g-L))/m*.02; x+=V*.02
        q=.5*R0*(1.08*v)**2*45; clc=m*g/q; print(f"   flaps {fl} {m} kg: lift=weight {v*kt:.0f} kt, climbing about {1.08*v*kt:.0f} kt ({1.08*v/vstall(m,45,1.4,.9*fl,52):.2f} x stall), roll {x:.0f} m, climb available {(44500*.87-q*(.022+.04*clc**2+.02+.06*fl))*1.08*v/(m*g):.1f} m/s")
print('\n5. TRAP, R4 numbers, 25 kt over the deck. ship rule: 1.155 to 1.20 x naive full-flap stall; air path 2.9 deg')
def hook(th): s,c=math.sin(rad(th)),math.cos(rad(th)); return (-6.308+.94)*s+(-2.163+1.46)*c, 3.84+1.46-6.308*s-2.163*c, 3.84+1.46-.94*s-1.46*c
for m in (10500,12500,14000,15800):
    n=math.sqrt(2*m*g/(R0*45*2.3)); tr=vstall(m,45,1.4,.9,52.); 
    for k in (1.155,1.20):
        V=k*n; F_=flap(V,.9,52.); cl=2*m*g*math.cos(rad(2.9))/(R0*V*V*45); al=(cl-.2-F_)/.09; pi=al-2.9; q=.5*R0*V*V*45; dr=q*(.022+.04*cl*cl+.08); h=hook(pi); h2=hook(pi+4.5)
        ga=(44500*np.interp(V/340,[0,.3],[1,.86])-q*(.102+.04*(m*g/q)**2))*V/(m*g)
        print(f"  {m} k={k}: {V*kt:.0f} kt ({V:.1f}) alpha {al:.1f} pitch {pi:+.1f}; {V/tr:.2f} x true stall, lift in hand {(1.4+F_)/cl:.2f} g; thrust {(dr-m*g*math.sin(rad(2.9)))/1e3:.0f} kN; over deck {V/.989-12.86:.1f} m/s; bolter climb {ga:.1f} m/s | hook below main wheels {-h[0]:.2f} m, hook over ramp {h[1]:.2f}, wheels over ramp {h[2]:.2f} | flare +4.5 deg: hook {-h2[0]:.2f} below")
print('  V_land lowered to 46 (flap law moves): 10,500 kg k=1.155 alpha', round((2*10500*g/(R0*45*(1.155*math.sqrt(2*10500*g/(R0*45*2.3)))**2)-.2-.9)/.09,1))
print('\n6. RUN 8 CHECK of the flap law: LA rolling with the nose up below V_land (52)')
for r in csv.DictReader(open('run8_1hz.csv')):
    if r['u']=='N' and 1266<=float(r['t'])<=1271: v,a,m=float(r['ias']),float(r['aoa']),float(r['mass']); q=.5*R0*v*v*45/(m*g); print(f"  t={r['t']} ias {v:.1f} L/W plain {q*(1.1+.09*a):.3f}, with flap law {q*(.2+.09*a+flap(v,.9,52)):.3f}")
print('\n7. LAUNCH MODEL CHECK on the controls (alpha_max = what they used)')
S3=dict(S=55.55,cy0=0,cya=.117,cyf=1.6,vl=52.8,T0=78000,cx0=.024,b=.0525,cg=.012,cf=.06); C2=dict(S=65.03,cy0=0,cya=.117,cyf=1.,vl=53.,T0=80000,cx0=.022,b=.0397,cg=.015,cf=.05,a0=-1.1)
print(f"  S3B model loses {-fly(16050,25,.655,3.4,**S3)[0]:.2f} m, logged 0.04; C2A model loses {-fly(19240,25,1.,3.6,**C2)[0]:.2f} m, logged 0.10")
print('\n8. FULL-FLAP STALL WITH THE FLAP LAW, R4 numbers')
for m in (10500,12500,14000,15800): n=math.sqrt(2*m*g/(R0*45*2.3)); tr=vstall(m,45,1.4,.9,52.); print(f"  {m}: naive {n*kt:.0f} kt, with flap law {tr*kt:.0f} kt; runway touchdown 1.26 x naive = {1.26*n/tr:.2f} x")
