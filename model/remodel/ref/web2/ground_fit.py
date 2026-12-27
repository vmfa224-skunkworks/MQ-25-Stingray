# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""One-camera fits with the 3D landmarks of datum_fit.json held fixed, then the ground plane through the three wheel contact points.
Contact points are NOT used in the fit. usage: ground_fit.py datum_fit.json [--save]"""
import sys,json,numpy as np
sys.argv=[sys.argv[0]]+sys.argv[1:]
J=json.load(open(sys.argv[1]));P={k:np.array(v) for k,v in J['P'].items()}
def rod(r):
    t=np.linalg.norm(r)
    if t<1e-12: return np.eye(3)
    k=r/t;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def lookR(az,el):
    a,e=np.radians(az),np.radians(el);c=np.array([-np.cos(a)*np.cos(e),-np.sin(a)*np.cos(e),np.sin(e)]);f=-c
    r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);return np.array([r,np.cross(f,r),f])
def pt(k):
    X=P[k.rstrip('+-')].copy()
    if k in('N','MA','AT','NW','NWg','NZ','TU'): X[1]=0
    elif k[-1]=='-': X[1]=-X[1]
    return X
G={'pax1':((50,-1),(2000,1125),4000,{'N':(325,609),'PH+':(953,690),'MA':(1245,453),'AT':(1198,442),'RL+':(1100,583),'NL+':(1538,590)},dict(N=(515,794),near=(1170,798,-1.79),far=(903,797,1.79),axle={'NWg':(527,769),'MWg+':(1180,761),'MWg-':(905,760)})),
 'pax2':((50,-1),(1500,1000),4000,{'N':(487.5,590),'PH+':(842.5,636.5),'MA':(1000,501.5),'AT':(973.5,495),'RL+':(920,573.5),'NL+':(1165,578.5)},dict(N=(590,694.5),near=(959,697.5,-1.79),far=(806.5,696,1.79),axle={'NWg':(590,679),'MWg+':(959,674.5),'MWg-':(806.5,673.5)})),
 'deck1':((-75,-1),(1920,1372),2500,{'N':(1838,915),'FTE-':(525,876),'FLE-':(601,873),'FRL-':(775,964),'RL-':(1115,931),'PH+':(1433,1018)},dict(N=(1614,1088),near=(1005,1096,1.79),far=(1165,1087,-1.79),axle={'NWg':(1614,1063),'MWg-':(1003,1073),'MWg+':(1155,1066)}))}
A={'o12':((115,20),(1280,720),2500,{'N':(103,251),'WLE+':(110,285),'WLE-':(1047,195.5),'WTE-':(1097,202),'FLE+':(720,285),'FTE+':(800,291),'FRL+':(823,346),'FRT+':(920,359),'FLE-':(1087,242),'FTE-':(1172,253),'NU+':(962,333),'NL+':(962,360),'NU-':(1024,326),'NL-':(1041,350),'PH+':(316,361),'PT+':(617,382)}),
 'o17':((-90,40),(495,619),2000,{'N':(458,322.5),'WTE-':(248,402),'WLE-':(273.5,402),'WLE+':(202.5,199),'WTE+':(178.5,199),'FLE+':(82,255),'FTE+':(41.5,255),'RL-':(273.5,337.5),'RT-':(213.5,339),'NL-':(50.5,340),'MA':(132.5,287.5),'AT':(152.5,285)})}
G0=dict(G)
for k,v in A.items(): G[k]=v+(None,)
def run(name,usegear,jit=None,rng=None):
    (az,el),(w,h),f0,ob,gr=G[name];ob=dict(ob)
    if usegear: ob.update({k:v for k,v in gr['axle'].items()})
    if jit: ob={k:tuple(np.array(v)+rng.normal(0,jit,2)) for k,v in ob.items()}
    X=np.array([pt(k) for k in ob]);U=np.array(list(ob.values()));R0=lookR(az,el)
    def prj(p,X): Q=(X-[7.5,0,0])@(rod(p[:3])@R0).T+p[3:6];return np.exp(p[6])*Q[:,:2]/Q[:,2:]+[w/2,h/2]
    def res(p): 
        e=((prj(p,X)-U)/3).ravel();return np.r_[e,(p[6]-np.log(f0))/1.0]
    p=np.zeros(7);p[6]=np.log(f0);sp=np.ptp(U,axis=0).max();p[5]=f0*12/sp;p[3:5]=(U.mean(0)-[w/2,h/2])/f0*p[5]
    lam=1e-2;r=res(p)
    for _ in range(300):
        Jm=np.array([(res(p+d)-r)/1e-6 for d in np.eye(7)*1e-6]).T;A=Jm.T@Jm;g=Jm.T@r
        while lam<1e9:
            q=p+np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-9),-g);r2=res(q)
            if r2@r2<r@r: ok=r@r-r2@r2>1e-10;p,r=q,r2;lam/=3;break
            lam*=5
        else: break
        if not ok: break
    R=rod(p[:3])@R0;o=-R.T@p[3:6]+[7.5,0,0]
    rms=np.sqrt((((prj(p,X)-U))**2).sum(1).mean());cd=(o-[7.5,0,0])/np.linalg.norm(o-[7.5,0,0])
    if gr is None: return dict(R=R.tolist(),t=p[3:6].tolist(),f=float(np.exp(p[6])),wh=[w,h],rms=float(rms),az=float(np.degrees(np.arctan2(-cd[1],-cd[0]))),el=float(np.degrees(np.arcsin(cd[2]))),worst={k:np.round(e,1).tolist() for k,e in zip(ob,prj(p,X)-U)})
    def on(uv,y): d=R.T@np.array([(uv[0]-w/2)/np.exp(p[6]),(uv[1]-h/2)/np.exp(p[6]),1]);return o+(y-o[1])/d[1]*d
    a=on(gr['N'],0);b=on(gr['near'][:2],gr['near'][2]);c=on(gr['far'][:2],gr['far'][2])
    n=np.cross(b-a,c-a);n*=np.sign(n[2]);n/=np.linalg.norm(n)
    rms=np.sqrt((((prj(p,X)-U))**2).sum(1).mean());cd=(o-[7.5,0,0])/np.linalg.norm(o-[7.5,0,0])
    return dict(R=R.tolist(),t=p[3:6].tolist(),f=float(np.exp(p[6])),wh=[w,h],rms=float(rms),pitch=float(np.degrees(np.arcsin(-n[0]))),bank=float(np.degrees(np.arctan2(-n[1],n[2]))),z=[float(v[2]) for v in(a,b,c)],x=[float(v[0]) for v in(a,b,c)],az=float(np.degrees(np.arctan2(-cd[1],-cd[0]))),el=float(np.degrees(np.arcsin(cd[2]))))
if __name__=='__main__':
    rng=np.random.default_rng(3);sv={}
    for n in A:
        d=run(n,False);print(n,'az %.0f el %.0f f %.0f rms %.1f'%(d['az'],d['el'],d['f'],d['rms']),d.pop('worst'));sv[n]=d
    for n in G0:
        for ug in(False,True):
            d=run(n,ug);js=[run(n,ug,3,rng)['pitch'] for _ in range(20)]
            print(n,'axles in fit' if ug else 'no gear in fit','az %.0f el %.1f f %.0f rms %.1f | pitch %.2f (3 px click noise sd %.2f) bank %.2f | contact z nose %.2f near %.2f far %.2f | x %s'%(d['az'],d['el'],d['f'],d['rms'],d['pitch'],np.std(js),d['bank'],*d['z'],np.round(d['x'],2)))
            sv[n]=d
    if '--save' in sys.argv: J['cams'].update(sv);json.dump(J,open(sys.argv[1],'w'))
