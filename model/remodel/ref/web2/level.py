# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Level line per photo from datum_fit.json. Body frame: x aft, y negative left, z up; pitch + = nose up."""
import json,sys,numpy as np
F=json.load(open(sys.argv[1]));C=F['cams'];P={k:np.array(v) for k,v in F['P'].items()}
def ray(c,uv):
    d=C[c];R=np.array(d['R']);t=np.array(d['t']);w,h=d['wh']
    return -R.T@t+[7.5,0,0],R.T@np.array([(uv[0]-w/2)/d['f'],(uv[1]-h/2)/d['f'],1])
def on(c,uv,ax,v):
    o,d=ray(c,uv);return o+(v-o[ax])/d[ax]*d
def up_from(c,roll,dep):
    """world up in body axes for a camera with image roll (deg, horizon rising right = +) and optical axis dep deg below horizontal"""
    r,e=np.radians(roll),np.radians(dep)
    u=np.array([np.sin(-r)*np.cos(e)*1.0, -np.cos(r)*np.cos(e), -np.sin(e)])   # camera axes: right, down, forward
    return np.array(C[c]['R']).T@u
def pr(c,roll,dep):
    u=up_from(c,roll,dep);u/=np.linalg.norm(u)
    # nose direction = -x ; pitch = angle of nose above horizontal ; bank = left wing (-y) up
    return np.degrees(np.arcsin(-u[0])),np.degrees(np.arctan2(-u[1],u[2]))
if __name__=='__main__':
    nz=(P['NL']+P['NU'])/2; print('nozzle centre z %.2f, nose apex -> nozzle line slope %.2f deg up aft'%(nz[2],np.degrees(np.arctan2(nz[2],nz[0]))))



    for c in('o10','o19'):
        for roll in (-.5,0,.5):
            print(c,'roll',roll,[(dep,)+tuple(round(float(v),2) for v in pr(c,roll,dep)) for dep in (0,2,4,6,8)])
    print('o19: runway edges in the photo rise to the right by 0.56..0.77 deg; pitch that puts the horizontal runway direction there')
    d=C['o19'];R=np.array(d['R'])
    for s in (.56,.67,.77):
        for yaw in (-3,0,3):
            f=lambda th:(lambda v:np.degrees(np.arctan2(-v[1],v[0])))(R@np.array([np.cos(np.radians(th))*np.cos(np.radians(yaw)),np.sin(np.radians(yaw)),np.sin(np.radians(th))]))
            a,b=-15,25
            for _ in range(50):
                m=(a+b)/2
                if (f(m)-s)*(f(a)-s)<=0:b=m
                else:a=m
            print('  slope %.2f crab %+d -> pitch %.1f'%(s,yaw,m))
    print('o10 haze horizon (roll 2.7):',[(dep,)+tuple(round(float(v),1) for v in pr('o10',2.7,dep)) for dep in (-.9,0)],'ground texture (roll 0):',[(dep,)+tuple(round(float(v),1) for v in pr('o10',0,dep)) for dep in (-.9,0)])
