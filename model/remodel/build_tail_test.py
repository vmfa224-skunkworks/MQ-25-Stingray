# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Scratch runner for part_tail_cs.py: the stock first build stage with the all-moving fins patched in. Nothing of the chain is changed.
blender -b -P build_tail_test.py -- --out DIR [--part MODULE] [--check] [build_mq25_r.py options]
--part part_wing_tail_cs: the wing worker's copy instead of the stock part (it then stands in for part_wing_tail everywhere)
--check: tail checks after the build (tail_check.py)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = sys.argv; name = A[A.index('--part')+1] if '--part' in A else 'part_wing_tail'
W = __import__(name); sys.modules['part_wing_tail'] = W
import part_tail_cs as T; T.apply(W)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_mq25_r.py')).read()
# 2026-12-23 14:26: the store worker's part_store.py has a second blur disc that the build stage does not know yet; no effect once it does
src = src.replace("o.name == 'mq25_store_turbine_blur' else", "o.name.startswith('mq25_store_turbine_blur') else")
B = type(sys)('build_mq25_r'); B.__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_mq25_r.py'); sys.modules['build_mq25_r'] = B
exec(compile(src, B.__file__, 'exec'), B.__dict__); B.main()
if '--check' in A: import tail_check; tail_check.main()
