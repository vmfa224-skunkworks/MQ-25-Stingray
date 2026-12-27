# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""python3 size_table_r.py LABEL=F.edm ...     size table of exported EDMs (Markdown): triangles by material, nodes, vertices, bytes"""
import sys; sys.dont_write_bytecode = True
import os, collections, check_contract as C
print('| Model | Triangles | Airframe | Drogue (hose rig) | DrogueGlow | TurbineBlur | Vertices | Render nodes | All nodes | Shells | Arguments | MB |\n|'+'---|'*12)
for a in sys.argv[1:]:
    k, f = a.split('=', 1)
    if not os.path.exists(f): print(f'| {k} | no file {f} |'); continue
    m = C.Model(f); t = collections.Counter()
    for r in m.render: t[m.mats[r.material].get('NAME')] += len(r.idx)//3
    print(f'| {k} | {sum(t.values()):,} | '+' | '.join(f'{t[n]:,}' for n in ('Airframe', 'Drogue', 'DrogueGlow', 'TurbineBlur'))+f' | {sum(len(r.v) for r in m.render):,} | {len(m.render)} | {len(m.e.nodes)} | {len(m.e.groups.get("SHELL_NODES", []))} | {len(m.args)} | {os.path.getsize(f)/1e6:.2f} |')
