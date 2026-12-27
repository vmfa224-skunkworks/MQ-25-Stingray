# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
# Photo camera fit (bundle adjustment) behind REFERENCE.md. Landmarks: x aft of nose, y negative = LEFT wing here, z up, m.
import numpy as np
S=11.43
cams={ # az(deg from nose toward left), el, image (w,h)
'side':(88,-5,(2000,1265)),'high':(70,22,(1999,1333)),'to':(-50,-5,(1920,1128)),
'f35':(105,20,(1920,1372)),'front':(0,3,(1920,1095)),'deck':(90,48,(732,419))}
obs={
'side':{'N':(239,581),'WLE+':(1019,366),'WTE+':(1116,370),'FLE+':(1576,482),'FTE+':(1722,482),'NZ':(1735,624),'NW':(466,771),'MW+':(1133,802),'MW-':(1159,848),'PH+':(775,668),'PT+':(1287,671),'RL+':(975,578),'MA':(1457,508),'TU':(379,628),'FRT+':(1700,636)},
'high':{'N':(504,689),'WLE-':(872,358),'WTE-':(921,357),'WLE+':(1197,903),'WTE+':(1253,902),'FLE-':(1241,490),'FTE-':(1321,488),'FLE+':(1386,714),'FTE+':(1467,705),'NW':(649,791),'MW+':(1079,825),'PH+':(878,793),'PT+':(1187,765),'MA':(1237,584),'RL+':(987,704),'FK+':(1053,757)},
'to':{'N':(1650,489),'WLE-':(258,438),'WTE-':(202,448),'FLE-':(267,514),'FTE-':(182,521),'NW':(1453,702),'MW-':(792,779),'MW+':(1008,790),'PH+':(1338,652),'RL-':(921,552),'FK-':(750,525)},
'f35':{'N':(211,398),'WLE-':(722,313),'WTE-':(750,315),'WLE+':(440,478),'WTE+':(472,481),'FLE-':(861,367),'FTE-':(909,370),'PH+':(420,479),'PT+':(649,484),'NZ':(878,435),'RL+':(511,434)},
'front':{'N':(1024,435),'FM+':(1880,220),'FM-':(359,221),'NWg':(1043,721),'MWg+':(1412,678),'MWg-':(772,676),'FK+':(1859,354),'FK-':(302,354)},
'deck':{'N':(23,266),'WLE-':(363,114),'WTE-':(386,114),'FLE-':(496,164),'FTE-':(540,164),'FLE+':(573,342),'RL+':(273,290),'RT+':(357,291),'RL-':(310,207),'RT-':(374,207),'FK+':(270,330),'FK-':(325,183)},
}
init={'N':(0,0,0),'WLE':(9,S,0),'WTE':(10,S,0),'FLE':(13,4,1.8),'FTE':(14.8,4,1.8),'FRT':(14.5,1,0),'NZ':(15.3,0,-.2),'NW':(2.6,0,-2.2),'MW':(9,2.3,-2.4),
'NWg':(2.6,0,-2),'MWg':(9,2.3,-2),'PH':(5.5,3,-1.2),'PT':(10.6,3,-1.2),'RL':(6.5,2.4,-.1),'RT':(9.5,2.4,-.1),'MA':(12,0,1),'TU':(1.6,0,-.6),'FK':(8,6,0),'FM':(14,4,1.8)}

obs['high'].update({'INC+':(998,624),'INC-':(980,588),'INF+':(839,632),'INF-':(831,608),'FRL+':(1323,693)})
obs['deck'].update({'INC+':(304,231),'INC-':(308,210),'INF+':(218,239),'INF-':(223,220)})
obs['side'].update({'FRL+':(1560,632)})
obs['to'].update({'FRL-':(467,625)})
init.update({'INC':(7,.8,.9),'INF':(4.8,.8,.8),'FRL':(13.2,1.5,.4)})
cams.update({'o10':(103,8,(800,505)),'o19':(103,8,(1024,683)),'o11':(100,-8,(739,415)),'pax':(60,-2,(2000,1125))})
obs['o10']={'N':(50,315),'WLE-':(600,250),'WTE-':(634,250),'FLE+':(474,286),'FTE+':(537,285),'FRL+':(533,327),'FRT+':(597,328),'FLE-':(668,260),'FTE-':(723,260),'RT+':(366,322),'PH+':(195,366),'PT+':(407,361),'NU+':(628,315.5),'NU-':(659,311),'NL+':(627,326),'NL-':(664.5,320.5),'MA':(519,259.5),'AT':(496,253)}
obs['o19']={'N':(78,294),'WLE+':(214,296),'WLE-':(795,266),'WTE-':(838,272),'FLE+':(634,306),'FTE+':(703,309),'FRL+':(697,361),'FRT+':(770,368),'FLE-':(869,294),'FTE-':(937,296),'RT+':(507,338),'NU+':(806,358),'NL+':(803,371),'NU-':(846,355.5),'NL-':(852,369),'MW+':(479,451),'MW-':(581,444),'NW':(197,405)}
obs['o11']={'N':(31,226),'WLE+':(50,119),'WTE+':(88,118),'FLE+':(459,147),'FTE+':(523,143),'FRL+':(522,219),'FRT+':(587,217),'FTE-':(718,189),'RL+':(262,210),'RT+':(356,211),'PH+':(174,255),'PT+':(383,239),'NU+':(617,208),'NL+':(615,218),'NU-':(650,214),'NL-':(656,226)}
obs['pax']={'N':(325,609),'PH+':(953,690),'MA':(1245,453),'AT':(1198,442),'NWg':(527,769),'MWg+':(1180,761),'MWg-':(905,760),'RL+':(1100,583),'NL+':(1538,590)}
obs['side']['AT']=(1395,494)
init.update({'NU':(15.3,.6,.7),'NL':(15.5,.9,.2),'AT':(11.7,0,1.75)})
center={'N','NZ','NW','NWg','MA','TU','AT'}
names=sorted({k.rstrip('+-') for o in obs.values() for k in o})
def rod(r):
    t=np.linalg.norm(r)
    if t<1e-12: return np.eye(3)
    k=r/t;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def lookR(az,el):
    a,e=np.radians(az),np.radians(el)
    c=np.array([-np.cos(a)*np.cos(e),-np.sin(a)*np.cos(e),np.sin(e)]) # dir to camera
    f=-c; up=np.array([0,0,1.]); r=np.cross(f,up);r/=np.linalg.norm(r); d=np.cross(f,r)
    return np.array([r,d,f])
ck=list(cams)
idx={n:i for i,n in enumerate(names)}
def unpack(p):
    C=p[:len(ck)*7].reshape(-1,7);P=p[len(ck)*7:].reshape(-1,3);return C,P
def point(P,k):
    n=k.rstrip('+-');X=P[idx[n]].copy()
    if n in center: X[1]=0
    elif k[-1]=='-': X[1]=-X[1]
    return X
base={c:lookR(*cams[c][:2]) for c in ck}
def proj(c,cp,X):
    R=rod(cp[:3])@base[c]; Q=R@(X-np.array([7.5,0,0]))+cp[3:6]; f=np.exp(cp[6]); w,h=cams[c][2]
    return f*Q[:2]/Q[2]+np.array([w/2,h/2])
def res(p,cl=None):
    C,P=unpack(p);r=[]
    for i,c in enumerate(ck):
        if cl and c!=cl: continue
        sc=1920/cams[c][2][0]
        for k,uv in obs[c].items():
            e=(proj(c,C[i],point(P,k))-uv)*sc/8
            r+=list(np.sign(e)*np.sqrt(2*(np.sqrt(1+e*e)-1)))
        r.append((C[i][6]-np.log(f0[c]))/(1.0))
        R=rod(C[i][:3])@base[c]; cc=-R.T@C[i][3:6]+np.array([7.5,0,0])-np.array([7.5,0,0]); d=cc/np.linalg.norm(cc)
        r.append((np.degrees(np.arcsin(d[2]))-cams[c][1])/15); r+=list((d-lookR(*cams[c][:2])[2]*-1)*2)
    if not cl:
        N=P[idx['N']]; r+=list(N*50)
        g=lambda n:P[idx[n]]
        r.append(((g('FLE')[2]+g('FTE')[2])/2-1.40)*30)
        r.append((g('NL')[0]-15.45)*30)
        r+=[(g('MWg')[0]-g('MW')[0])*10,(g('NWg')[0]-g('NW')[0])*10]
        r+=list((g('FM')-(g('FLE')+g('FTE'))/2)*6)
        for n in ('WLE','WTE'): r.append((P[idx[n]][1]+S)*30)
        # weak shape priors
        for n,v in init.items():
            if n in idx: r+=list((P[idx[n]]-v)*np.array([.08,.15,.15]))
        r.append((P[idx['FLE']][2]-P[idx['FTE']][2])*4); r.append((P[idx['WLE']][2]-P[idx['WTE']][2])*4)
    return np.array(r)
def lm(p,free,fun,it=60):
    lam=1e-2;r=fun(p)
    for _ in range(it):
        J=np.zeros((len(r),len(free)))
        for j,q in enumerate(free):
            d=np.zeros_like(p);d[q]=1e-6;J[:,j]=(fun(p+d)-r)/1e-6
        A=J.T@J;g=J.T@r
        while True:
            s=np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-6),-g);q=p.copy();q[free]+=s;r2=fun(q)
            if r2@r2<r@r: p,r=q,r2;lam/=3;break
            lam*=5
            if lam>1e8: return p,r
    return p,r
for n in init: init[n]=(init[n][0],-init[n][1],init[n][2])
P0=np.array([init[n] for n in names],float)
f0={c:(1500 if c=='deck' else 4000) for c in ck}
rng=np.random.default_rng(1)
C0=np.zeros((len(ck),7))
for i,c in enumerate(ck):
    pts=np.array([obs[c][k] for k in obs[c]]); span=np.ptp(pts,axis=0).max()
    best=None
    for t in range(8):
        cp=np.zeros(7); cp[:3]=rng.normal(0,.15 if t else 0,3); cp[6]=np.log(f0[c]*np.exp(rng.normal(0,.5 if t else 0)))
        ext={'side':16,'high':20,'to':20,'f35':18,'front':9,'deck':17,'o10':17,'o11':16,'o19':17,'pax':12}[c]
        cp[5]=np.exp(cp[6])*ext/span
        p=np.concatenate([np.tile(cp,(len(ck),1)).ravel(),P0.ravel()])
        free=list(range(i*7,i*7+7))
        p,r=lm(p,free,lambda q:res(q,c),40)
        if best is None or r@r<best[0]: best=(r@r,p[i*7:i*7+7].copy())
    C0[i]=best[1]; print(c,'init cost',round(best[0],1))
p=np.concatenate([C0.ravel(),P0.ravel()])
p,r=lm(p,list(range(len(p))),res,60)
C,P=unpack(p)
print('cost',r@r)
for i,c in enumerate(ck):
    R=rod(C[i][:3])@base[c]; cc=-R.T@C[i][3:6]; d=cc/np.linalg.norm(cc)
    e=[np.linalg.norm(proj(c,C[i],point(P,k))-uv) for k,uv in obs[c].items()]
    w=max(obs[c],key=lambda k:np.linalg.norm(proj(c,C[i],point(P,k))-obs[c][k]))
    print(c,'az %.0f el %.0f dist %.0f f %.0f rms %.1f worst %s %.0f'%(np.degrees(np.arctan2(-d[1],-d[0])),np.degrees(np.arcsin(d[2])),np.linalg.norm(cc),np.exp(C[i][6]),np.sqrt(np.mean(np.square(e))),w,max(e)))
for n in names: print(n,np.round(P[idx[n]],2))

import json,sys
out={}
for i,c in enumerate(ck):
    R=rod(C[i][:3])@base[c]; out[c]=dict(R=R.tolist(),t=C[i][3:6].tolist(),f=float(np.exp(C[i][6])),wh=list(cams[c][2]),rms=float(np.sqrt(np.mean([np.sum((proj(c,C[i],point(P,k))-uv)**2) for k,uv in obs[c].items()]))))
json.dump(dict(cams=out,P={n:P[idx[n]].tolist() for n in names},obs=obs),open(sys.argv[1],'w'))
