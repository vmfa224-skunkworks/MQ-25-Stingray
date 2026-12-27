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
center={'N','NZ','NW','NWg','MA','TU'}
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
    for t in range(12):
        cp=np.zeros(7); cp[:3]=rng.normal(0,.15 if t else 0,3); cp[6]=np.log(f0[c]*np.exp(rng.normal(0,.5 if t else 0)))
        ext={'side':16,'high':20,'to':20,'f35':18,'front':9,'deck':17}[c]
        cp[5]=np.exp(cp[6])*ext/span
        p=np.concatenate([np.tile(cp,(len(ck),1)).ravel(),P0.ravel()])
        free=list(range(i*7,i*7+7))
        p,r=lm(p,free,lambda q:res(q,c),40)
        if best is None or r@r<best[0]: best=(r@r,p[i*7:i*7+7].copy())
    C0[i]=best[1]; print(c,'init cost',round(best[0],1))
p=np.concatenate([C0.ravel(),P0.ravel()])
p,r=lm(p,list(range(len(p))),res,150)
C,P=unpack(p)
print('cost',r@r)
for i,c in enumerate(ck):
    R=rod(C[i][:3])@base[c]; cc=-R.T@C[i][3:6]; d=cc/np.linalg.norm(cc)
    e=[np.linalg.norm(proj(c,C[i],point(P,k))-uv) for k,uv in obs[c].items()]
    w=max(obs[c],key=lambda k:np.linalg.norm(proj(c,C[i],point(P,k))-obs[c][k]))
    print(c,'az %.0f el %.0f dist %.0f f %.0f rms %.1f worst %s %.0f'%(np.degrees(np.arctan2(-d[1],-d[0])),np.degrees(np.arcsin(d[2])),np.linalg.norm(cc),np.exp(C[i][6]),np.sqrt(np.mean(np.square(e))),w,max(e)))
for n in names: print(n,np.round(P[idx[n]],2))


def ray(c,uv):
    C_,_=unpack(p);cp=C_[ck.index(c)];R=rod(cp[:3])@base[c];f=np.exp(cp[6]);w,h=cams[c][2]
    o=-R.T@cp[3:6]+np.array([7.5,0,0]); d=R.T@np.array([(uv[0]-w/2)/f,(uv[1]-h/2)/f,1]);return o,d
def onplane(c,uv,ax,val):
    o,d=ray(c,uv);t=(val-o[ax])/d[ax];return o+t*d
sd=lambda l:[(200+a/1.2,340+b/1.2) for a,b in l]
def prof(name,pts,y=0.):
    a=np.array([onplane('side',q,1,y) for q in sd(pts)]);print(name,' '.join('(%.2f,%.2f)'%(v[0],v[2]) for v in a));return a
prof('TOP',[(95,281),(160,258),(250,236),(350,222),(470,210),(580,200),(690,193),(850,192),(1150,196),(1300,205),(1450,217),(1560,233),(1640,252),(1840,338)])
prof('BOT',[(47,292),(95,310),(150,330),(200,345),(280,358),(450,375),(700,392),(850,400),(1300,445),(1400,462),(1500,464),(1600,458),(1700,440),(1750,425),(1852,402)])
ch=[(95,285),(250,286),(450,288),(700,290),(900,292),(1200,310),(1400,325),(1600,345),(1700,358),(1840,365)]
# chine: iterate width from high view, height from side view
hi=lambda l:[(470+a/1.8,340+b/1.8) for a,b in l]
near=hi([(125,658),(280,662),(450,668),(600,675),(800,684),(930,690),(1200,672),(1350,662),(1540,648),(1700,622)])
far=hi([(175,590),(260,562),(340,538),(440,514),(660,478)])
wx=np.array([0,3,8,12,15.5]);wv=np.array([0,1.2,2.1,1.9,1.1])
for it in range(6):
    A=np.array([onplane('side',q,1,-np.interp(onplane('side',q,1,-1.)[0],wx,wv)) for q in sd(ch)])
    zc=lambda x:np.interp(x,A[:,0],A[:,2])
    def solve(q,side):
        z=0.
        for k in range(8):
            v=onplane('high',q,2,z);z=zc(v[0])
        return v
    Nr=np.array([solve(q,-1) for q in near]);Fr=np.array([solve(q,1) for q in far])
    o=np.argsort(Nr[:,0]);wx=np.r_[0,Nr[o,0]];wv=np.r_[0,np.abs(Nr[o,1])]
print('CHINE_Z',' '.join('(%.2f,%.2f)'%(v[0],v[2]) for v in A))
print('NEAR(x,y)',' '.join('(%.2f,%.2f)'%(v[0],v[1]) for v in Nr))
print('FAR(x,y)',' '.join('(%.2f,%.2f)'%(v[0],v[1]) for v in Fr))
print('gear wheels', [np.round(onplane('side',q,1,y),2) for q,y in [((466,771),0),((1133,802),-1.95)]])
print('EXTRA')
for n,q,y in [('podnose',(775,668),-2.78),('podtail',(1287,671),-2.78),('podmid_top',(1000,631),-2.78),('podmid_bot',(1000,708),-2.78),('ant1',(1393,736),0),('ant2',(1433,736),0),('antTop',(1388,497),0),('mush',(1457,508),0),('blade_belly',(735,676),0),('slot',(415,551),0),('turbot',(379,640),0),('ngDoorF',(440,645),0),('ngDoorA',(570,660),0),('mgDoorTop',(1155,710),-1.5),('mgDoorBot',(1155,765),-1.5),('nozTop',(1733,620),0),('nozBot',(1745,678),0),('nose_probe',(212,588),0)]:
    v=onplane('side',q,1,y);print(n,np.round(v,2))
for n,q,x in [('chineR',(724,402),7.5),('chineL',(1432,402),7.5),('noseChineL',(1280,425),4.),('finTipL',(1874,210),14.4),('mwheel',(1412,678),9.5),('gndN',(1043,771),2.56),('gndM',(1412,744),9.5)]:
    print(n,np.round(onplane('front',q,0,x),2))
for n,q,x in [('wheelL',(1355,607),0)]:
    pass
print('DECK')
dk=lambda l:[(a/3,100+b/3) for a,b in l]
for nm,l in [('near',[(150,512),(250,523),(350,536),(500,553),(650,562),(800,568),(1250,572),(1400,565),(1520,560),(1700,553)]),('farN',[(150,463),(250,427),(350,402),(500,378),(650,358)])]:
    print(nm,[tuple(np.round(onplane('deck',q,2,0.15)[:2],2).tolist()) for q in dk(l)])
