# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
import re,glob
from collections import defaultdict
def load(path=None,tag='HGS W '):
    p=path or sorted(glob.glob(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'servertest', 'runs', 'run12', '*.log')),key=lambda x:('partial' in x,x))[0]
    L=open(p,errors='replace').read().splitlines(); i=max(k for k,l in enumerate(L) if 'groundscan running' in l); D=defaultdict(list); E=[]
    for l in L[i:]:
        if tag in l:
            d={}
            for x in l.split(tag)[1].replace('u=GROUND ','u=').split():
                if '=' in x:
                    k,v=x.split('=',1)
                    try: d[k]=float(v)
                    except ValueError: d[k]=v
            D[d.get('u','')].append(d)
        elif 'HGS ' in l and 'HB' not in l and 'HGS W' not in l and 'HGS F' not in l and 'HGS S' not in l: E.append(l[24:])
    return D,E,p
