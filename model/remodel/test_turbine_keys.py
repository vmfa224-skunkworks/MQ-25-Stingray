# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Test of the turbine key tools and of contract line C20 / A10, without an export that has the part.
python3 test_turbine_keys.py AIRCRAFT.edm AMEND.json turbine_keys.json SCRATCH_DIR
From an EDM WITHOUT the flight blades: its 448 node is renamed to the A10 node and given the 49 keys on argument 41. Then keys are taken out the way
ED's exporter does. Expected: full list = everything passes; ANY thinned list = key check and contract line C20 FAIL; after the repair = passes again."""
import sys, os, json, struct, random, subprocess
sys.dont_write_bytecode = True
import edm_restore_turbine_keys as T
src, am, tab, X = sys.argv[1:]; HERE = os.path.dirname(os.path.abspath(__file__)); K, arg, name, ax = T.table(tab); d = open(src, 'rb').read(); OLD = 'ar_mq25_store_turbine_pivot'
if name.encode() in d: sys.exit(f'{src} has {name} already: use an older export')
lp = lambda t: struct.pack('<I', len(t))+t.encode(); assert d.count(lp(OLD)) == 1; d = d.replace(lp(OLD), lp(name))
n, _, a0, s1 = next(x for x in T.spans(d) if x[0].name == name); base = a0+240; assert d[base:s1] == T.enc(n)
def model(keep, bend=None):
    k = [(t+(bend or 0)*(0 < i < 48), T.quat(a, ax)) for i, (t, a) in enumerate(K) if i in keep]; n.rotData = [(arg, k)]; return d[:base]+T.enc(n)+d[s1:]
A = json.load(open(am)); A['added_args'].pop('448'); A['added_args']['41'] = dict(node=name, deg=4320, amendment='A10'); os.makedirs(X, exist_ok=True); aj = f'{X}/amend.json'; json.dump(A, open(aj, 'w'))
run = lambda *a: (lambda r: (r.returncode, r.stdout+r.stderr))(subprocess.run([sys.executable, *a], cwd=HERE, capture_output=True, text=True))
R = random.Random(41); al = set(range(49)); rnd = lambda k: {0, 48} | set(R.sample(range(1, 48), k-2)); bad = 0
CASES = [('all 49 keys', al), ('1 key dropped', al-{7}), ('2 neighbors dropped', al-{7, 8}), ('3 neighbors dropped', al-{7, 8, 9}), ('4 neighbors = a whole turn dropped', al-set(range(20, 24))), ('26 random keys left', rnd(26)), ('13 whole turns left', set(range(0, 49, 4))), ('ends only', {0, 48})]
print(f'{"case":36}{"keys":>5} {"key check":>10} {"T6 max err":>11} {"contract":>9} {"C20 A10":>8} | after repair: {"keys":>4} {"key check":>10} {"T6 max err":>11} {"contract":>9} {"= full file":>12}')
full = model(al); f, g = f'{X}/mq25.edm', f'{X}/fix/mq25.edm'; os.makedirs(X+'/fix', exist_ok=True)
def look(p):
    c, t = run('edm_check_turbine_keys.py', p, tab); e = t.split('largest error ')[1].split(' deg')[0]; m = t.split('T2 ')[1].split(' keys')[0]; c2, t2 = run('check_contract.py', p, '--amend', aj); l = next(x for x in t2.splitlines() if 'arg 41 (A10)' in x)
    return c, e, m, c2, l
for lab, keep in CASES:
    open(f, 'wb').write(model(keep)); c, e, m, c2, l = look(f); r, t = run('edm_restore_turbine_keys.py', f, g, tab)
    if r: print(lab, 'REPAIR FAILED', t); bad += 1; continue
    k, e1, m1, k2, l1 = look(g); same = open(g, 'rb').read() == full; good = lab.startswith('all'); ok = (c == 0) == good and (c2 == 0) == good and (' PASS ' in l) == good and k == k2 == 0 and same; bad += not ok
    P = lambda c: 'FAIL' if c else 'pass'
    print(f'{lab:36}{m:>5} {P(c):>10} {e:>11} {P(c2):>9} {"pass" if " PASS " in l else "FAIL":>8} |               {m1:>4} {P(k):>10} {e1:>11} {P(k2):>9} {str(same):>12}  {"" if ok else "<- NOT AS EXPECTED"}')
    if lab in ('all 49 keys', '26 random keys left'): print('     ', l[:230]); print('     ', t.strip()[:300])
open(f, 'wb').write(model(al, .003)); c, e, *_ , l = look(f); r, t = run('edm_restore_turbine_keys.py', f, X+'/no.edm', tab)
ok = c == 1 and ' FAIL ' in l and r != 0 and not os.path.exists(X+'/no.edm'); bad += not ok; print('keys shifted by 0.003: key check', 'FAIL' if c else 'pass', '| repair refused:', t.strip()[:160], '|', l[10:].strip()[:60], '' if ok else '<- NOT AS EXPECTED')
for p in (f, g, aj): os.remove(p)
print('TURBINE KEY TEST', f'FAILED: {bad}' if bad else 'ok'); sys.exit(bool(bad))
