# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
import csv,math,re
from collections import defaultdict
B=__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'servertest', 'runs', 'run9', '')
def W():
    D=defaultdict(list)
    for r in csv.DictReader(open(B+'run9_1hz.csv')): D[r['u']].append({k:(float(v) if k not in('u','phase') and v not in('','-') else v) for k,v in r.items()})
    return D
def F():
    D=defaultdict(list); on=False
    for l in open(B+'run9-serverA-carrierctl.log',errors='replace'):
        if 'groundscan running: mqscan' in l: on=True
        if not on or 'HGS F ' not in l: continue
        s=l.split('HGS F ')[1].replace('u=GROUND ','u='); d={}
        for x in s.split():
            if '=' in x:
                k,v=x.split('=',1)
                try: d[k]=float(v)
                except ValueError: d[k]=v
        D['GROUND '+d['u']].append(d)
    return D
