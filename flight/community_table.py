#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Tabulate landing-relevant fields of the community AI aircraft (text parse only, nothing executed)."""
import re,glob,os,math
F='M_empty M_nominal M_max wing_area V_take_off V_land CAS_min AOA_take_off flaps_maneuver has_speedbrake Cy0 cx_gear cx_flap cy_flap cx_brk MinRUD Nmg tand_gear_max nose_gear_amortizer_reversal_stroke nose_gear_amortizer_normal_weight_stroke main_gear_amortizer_reversal_stroke main_gear_amortizer_normal_weight_stroke'.split()
def strip(s):
    s=re.sub(r'--\[\[.*?\]\]','',s,flags=re.S); return re.sub(r'--[^\n]*','',s)
def ev(x):
    x=x.strip().rstrip(',').strip()
    m=re.fullmatch(r'math\.rad\(([\d.]+)\)',x)
    if m: return f'{math.radians(float(m[1])):.3f}'
    if re.fullmatch(r'[-\d.\s/*()]+',x):
        a=re.findall(r'[-\d.]+',x)
        if '/' in x and len(a)==2: return f'{float(a[0])/float(a[1]):.3f}'
    return x
rows=[]
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),'community_mods_from_pc','**','*.lua'),recursive=True)):
    s=strip(open(f,errors='replace').read())
    if 'SFM_Data' not in s: continue
    r={}
    for k in F:
        m=re.search(r'(?<!\w)'+k+r'\s*=\s*([^\n,]+)',s); r[k]=ev(m[1]) if m else '-'
    t=re.search(r'aerodynamics.*?table_data\s*=\s*\{(.*?)\}\s*,?\s*\}',s,re.S)
    r['row']=[ [x.strip() for x in q.split(',')] for q in re.findall(r'\{([^{}]*\d[^{}]*)\}',t[1]+'}')][:3] if t else []
    rows.append((os.path.basename(f)[:-4],r))
print('| type | '+' | '.join(F)+' | Cymax@low M | CL at V_land, M_nominal | V_land/Vs(Cymax+cy_flap) |'); 
for n,r in rows:
    try:
        cm=float(r['row'][1][7]); 
        cl=2*float(r['M_nominal'])*9.807/(1.225*float(r['V_land'])**2*float(r['wing_area'])); vs=math.sqrt(cl/(cm+float(r['cy_flap'])))
        e=f'{cm} | {cl:.2f} | {1/vs:.2f}'
    except Exception as x: e=f'? {r["row"][:2]}'
    print('| '+n+' | '+' | '.join(r[k][:16] for k in F)+' | '+e+' |')
