# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""RESULT NOT USED for the pivot (see NOTES-tail-cs.md): too sensitive to where our fins sit. The camera (chL left out: it is the nozzle lip) is good to 1.7 px.
Pivot of the all-moving fins from web2/nimitz_2.jpg (T1 on USS Nimitz, both fins turned trailing edge down). numpy only.
1. camera from body points (model geometry). 2. pivot chord fraction p and both fin angles from the fin corners, given that camera (camera free too, body points weighted).
3. independent of the angles: in the cut plane the fixed stub's trailing corner S and the turned fin's trailing corner T lie at the same distance from the pivot."""
import numpy as np, math
B = {'nose': ((7.75, 0, 0), (2955, 1283)), 'wtLE': ((-1.10, -11.45, 1.07), (3511, 1429)), 'wtTE': ((-1.95, -11.45, 1.07), (3480, 1442)), 'nzTL': ((-7.63, .69, .61), (2243, 1396)),
     'nzTR': ((-7.63, -.69, .61), (2359, 1413)), 'chR': ((-7.75, -.97, .30), (2374, 1449)), 'chL': ((-7.75, .97, .30), (2201, 1418))}
OBS = {'L': dict(tLE=(2048, 1262), tTE=(1973, 1329), rTE=(2191, 1446), sTE=(2203, 1404)), 'R': dict(tLE=(2735, 1364), tTE=(2694, 1431), rTE=(2452, 1481), sTE=(2441, 1441))}
def fin_at(y): x = -5.85-.2*(y-1.70)/3; te = -7.25-.15*(y-1.05)/3.65; return x, x-te, 1.45-(4.7-y)*.334
def rot(v): a = np.linalg.norm(v); k = v/a if a else v; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
az, el = math.radians(-118), math.radians(16)                                     # start: behind, right, above
def start():
    d = np.array([math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)]); z = -d; x = np.cross(z, [0, 0, 1]); x /= np.linalg.norm(x); return np.array([x, np.cross(z, x), z])
R0 = start()
def cam(q, X): Y = (rot(q[:3])@R0@np.asarray(X, float).T).T+np.array([q[3], q[4], q[5]*100]); return q[6]*1e4*Y[:, :2]/Y[:, 2:]+np.array([1845, 1230])
def corners(s, p, d, ycut):
    P = lambda y, f: np.array([fin_at(y)[0]-f*fin_at(y)[1], y, fin_at(y)[2]]); c, t = P(ycut, p), P(4.7, p); a = (t-c)/np.linalg.norm(t-c); T = rot(a*math.radians(-d)) if True else 0
    turn = lambda v: c+T@(v-c); m = np.array([1, 1 if s == 'L' else -1, 1]); return {'tLE': turn(P(4.7, 0))*m, 'tTE': turn(P(4.7, 1))*m, 'rTE': turn(P(ycut-.06, 1))*m, 'sTE': P(ycut-.06, 1)*m}
def resid(q, free, w, drop=()):
    r = []; b = [k for k in B if k not in drop]; r += list(((cam(q, [B[k][0] for k in b])-np.array([B[k][1] for k in b]))*w).ravel())
    if free:
        for s, d in (('L', q[8]), ('R', q[9])):
            C = corners(s, q[7], d*10, q[10]); K = [k for k in OBS[s] if s+k not in drop]; r += list((cam(q, [C[k] for k in K])-np.array([OBS[s][k] for k in K])).ravel())
        r.append((q[10]-1.45)/.02)
    return np.array(r)
def lm(f, q, n=300):
    l = 1e-2; r = f(q); 
    for _ in range(n):
        J = np.array([(f(q+np.eye(len(q))[i]*1e-6)-r)/1e-6 for i in range(len(q))]).T; H = J.T@J; g = J.T@r; st = np.linalg.solve(H+l*np.diag(np.diag(H)+1e-12), -g); r2 = f(q+st)
        if r2@r2 < r@r: q, r, l = q+st, r2, l/3
        else: l *= 4
        if l > 1e12: break
    return q, r, J
if __name__ == '__main__':
    q, r, _ = lm(lambda q: resid(q, False, 1), np.array([0, 0, 0, 0, 0, .9, .33])); print('camera from body points: px', dict(zip(B, np.round(r.reshape(-1, 2), 1).tolist())), 'distance %.0f m' % (q[5]*100))
    for w in (1, .5):
        for drop in ((), ('RsTE', 'LsTE'), ('wtLE', 'wtTE'), ('LrTE', 'RrTE'), ('chL', 'chR')):
            f = lambda q: resid(q, True, w, drop); Q, r, J = lm(f, np.array([*q, .33, 3, 3, 1.45])); C = np.linalg.pinv(J.T@J)*(r@r)/max(len(r)-11, 1)
            print(f'weight {w} without {drop}: pivot {Q[7]:.3f} +-{C[7,7]**.5:.3f}  angles L {Q[8]*10:.1f} R {Q[9]*10:.1f}  rms {math.sqrt(r@r/len(r)):.2f} px')
    Q, r, J = lm(lambda q: resid(q, True, .5), np.array([*q, .33, 3, 3, 1.45])); print('residual', np.round(r[:-1].reshape(-1, 2), 1).tolist())
