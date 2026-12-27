#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Run 12 (R5 deck, type D) recovery against the run 9 controls; break simulation; run 11 landing ratios. -> analyze_run12.out"""
import math,sys
import numpy as np
from r9io import W
from r12io import load
g=9.80665;R0=1.225;kt=1.94384;rad=math.radians
C=W(); D,E,p=load(); print('run 12 log:',p.split('/')[-1],'last line t =',D['N'][-1]['t'])
A={'C2A':C['GROUND N'],'S3B':C['GROUND S'],'D':D['N']}
def turns(q,minb=12):
    o=[];cur=[]
    for r in q:
        if abs(r['bank'])>minb: cur.append(r)
        else:
            if len(cur)>5:o.append(cur)
            cur=[]
    if len(cur)>5:o.append(cur)
    return o
rng={'C2A':(900,1351),'S3B':(1230,1717),'D':(836,D['N'][-1]['t'])}
print('\n1. TURNS in the recovery (radius = TAS / turn rate)')
for n,q in A.items():
    a,b=rng[n]; q=[r for r in q if a<=r['t']<=b]
    print(f"  {n}: largest bank {max(abs(r['bank']) for r in q):.0f}")
    for c in turns(q):
        dh=sum(((y['hdg']-x['hdg']+540)%360)-180 for x,y in zip(c,c[1:])); dt=c[-1]['t']-c[0]['t']; v=np.mean([r['tas'] for r in c]); w=abs(rad(dh)/dt) if dt else 0
        print(f"     t {c[0]['t']:.0f}-{c[-1]['t']:.0f}: {c[0]['ias']*kt:.0f}->{c[-1]['ias']*kt:.0f} kt, mean bank {np.mean([abs(r['bank']) for r in c]):.0f}, heading change {dh:.0f}, radius {v/w/1000 if w else 0:.2f} km, rx {c[0]['rx']:.0f}->{c[-1]['rx']:.0f}, rz {c[0]['rz']:.0f}->{c[-1]['rz']:.0f}, gear {c[0]['0']:.0f}->{c[-1]['0']:.0f}, flap {c[0]['9']:.1f}->{c[-1]['9']:.1f}")
print('\n2. SPEED LOSS (10 s windows, energy form dV/dt + g vy/V), and state')
for n,wins in {'C2A':((1008,1018),(1020,1040),(1096,1110),(1208,1218)),'S3B':((1274,1284),(1535,1545),(1545,1555)),'D':((950,960),(960,970),(975,985),(985,995),(995,1003))}.items():
    for a,b in wins:
        q=[r for r in A[n] if a<=r['t']<=b]; acc=np.polyfit([r['t'] for r in q],[r['tas'] for r in q],1)[0]; e=acc+g*np.mean([r['vy']/r['tas'] for r in q]); print(f"  {n} t {a}-{b}: {q[0]['ias']*kt:.0f}->{q[-1]['ias']*kt:.0f} kt, {e:+.2f} m/s2, bank {np.mean([r['bank'] for r in q]):.0f}, gear {q[-1]['0']:.1f} flap {q[-1]['9']:.1f} brake {q[-1]['21']:.1f}")
print('\n3. ARRIVAL AND POSITIONS')
for n,q in A.items():
    a,b=rng[n]; q=[r for r in q if a<=r['t']<=b]; x=[(s,r) for s,r in zip(q,q[1:]) if s['rx']<0<=r['rx']]
    print(f"  {n}: fastest {max(r['ias'] for r in q)*kt:.0f} kt")
    for s,r in x: print(f"     crosses the ship t={r['t']:.0f}: {r['ias']*kt:.0f} kt, alt {r['alt']:.0f}, rz {r['rz']:.0f}, heading off the ship {((r['hdg']-238.6+540)%360)-180:.0f}, bank {r['bank']:.0f}")
    dn=[r for r in q if abs(((r['hdg']-58.6+540)%360)-180)<6 and abs(r['bank'])<5 and abs(r['rx'])<300]
    if dn: print(f"     downwind abeam: {abs(np.mean([r['rz'] for r in dn])):.0f} m, {np.mean([r['ias'] for r in dn])*kt:.0f} kt, alt {np.mean([r['alt'] for r in dn]):.0f}, alpha {np.mean([r['aoa'] for r in dn]):.1f}")
print('\n4. WHERE THE 4.36 km CAME FROM (D)')
at=lambda t:min(A['D'],key=lambda r:abs(r['t']-t))
a,b,c,d=at(958),at(1000),at(1034),at(1118); print(f"  beside the ship rz {a['rz']:.0f}; at roll-in rz {b['rz']:.0f}, rx {b['rx']:.0f}; after the turn rz {c['rz']:.0f} (turn {b['rz']-c['rz']:.0f} m wide); flaps up at rx {d['rx']:.0f}")
fl=[(x['t'],x['9'],y['9'],y['rx']) for x,y in zip(A['D'],A['D'][1:]) if x['t']>1000 and x['9']!=y['9']]; print('  flap moves after t=1000:',fl[:3],'...',fl[-1:] )
print('\n5. RADIUS A BANK LIMIT ALLOWS: speed at which a level turn is 1.27 km wide')
for bk in (30,35,40,45): v=math.sqrt(635*g*math.tan(rad(bk))); print(f"  {bk} deg: {v*.989*kt:.0f} kt; turn width at 245 kt {2*(127.4**2)/(g*math.tan(rad(bk)))/1000:.1f} km, at 294 kt {2*(153**2)/(g*math.tan(rad(bk)))/1000:.1f} km; load {1/math.cos(rad(bk)):.2f} g")
print('\n6. BREAK SIMULATION, 12,260 kg, level 180 deg turn, idle thrust 1.7 kN; flaps start with the roll, gear when below 200 kt')
def brk(v0,bank,brake=0.,m=12260.,cxb=.05,S=45.,cx0=.022,B=.04,cg=.02,cf=.06,cyf=.9,cy0=.2,cya=.09,vend=53.5,geark=200.,fd=5.):
    V=v0/.989;h=t=y=0.;gr=fl=0.;amax=0
    while h<math.pi and t<200:
        fl=min(1,fl+.02/fd); gr=min(1,gr+(.02/6 if V*.989*kt<geark else 0)); q=.5*R0*(V*.989)**2*S; n=1/math.cos(rad(bank)); cl=n*m*g/q
        amax=max(amax,(cl-cy0-cyf*fl*min(1,(V*.989/52)**2))/cya); a=(q*(cx0+B*cl*cl+cg*gr+cf*fl+cxb*brake)-1700)/m
        if V*.989>vend: V-=a*.02
        y+=V*math.sin(h)*.02; h+=g*math.tan(rad(bank))/V*.02; t+=.02
    return y,V*.989*kt,t,amax
for lab,bk,br in (('D as flown (30)',30,0),('45 deg',45,0),('45 deg + brake 0.05',45,1),('30 deg + brake 0.05',30,1)):
    print(f"  {lab:22s} "+' | '.join(f"from {v} kt: {brk(v/kt,bk,br)[0]/1000:.2f} km wide, ends {brk(v/kt,bk,br)[1]:.0f} kt, {brk(v/kt,bk,br)[2]:.0f} s, alpha max {brk(v/kt,bk,br)[3]:.0f}" for v in (147,245,294)))
y=brk(245/kt,45,1,m=15590.,cxb=.06,S=55.55,cx0=.024,B=.0525,cg=.012,cf=.06,cyf=1.6,cy0=0,cya=.117,vend=45,geark=120); print(f"  model check, S-3B from 245 kt with brake: {y[0]/1000:.2f} km wide (flown: 1.4), ends {y[1]:.0f} kt")
print('\n7. MARGINS at 45 deg of bank (1.41 g), R5 numbers')
for m in (12500,14000,15800):
    vc=math.sqrt(2*m*g/(R0*45*1.4)); vf=math.sqrt(2*m*g/(R0*45*2.3)); print(f"  {m} kg: clean stall in the turn {vc*1.189*kt:.0f} kt, gear+flaps {vf*1.189*kt:.0f} kt; runway slow clean speed about {1.74*vf*kt:.0f} kt; downwind {1.22*vf*kt:.0f} kt")
print('\n8. LANDING RATIOS, final / full-flap stall (R4/R5/LA numbers)')
for n,m,f,td in (('LA run 8, t/o flap 0.5',12751,64.3,56.0),('LA run 10, 0.5',10490,57.4,49.9),('C run 11, 1.0',12747,63.4,55.2),('C heavy run 11, 1.0',15459,69.9,60.9),('CH run 11, 0.5',12747,67.5,58.7)):
    s=math.sqrt(2*m*g/(R0*45*2.3)); al=(2*m*g/(R0*td*td*45)-1.1)/.09; print(f"  {n:24s} {f/s:.3f}, touchdown {td/s:.3f}, td/final {td/f:.3f}; alpha to carry the weight at touchdown {al:.1f}")
