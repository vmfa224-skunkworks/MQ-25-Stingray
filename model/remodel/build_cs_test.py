# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Scratch runner for the moving control surfaces: build_mq25_r.py with part_wing_tail_cs.py in place of part_wing_tail.py, no stock file touched.
blender -b --python-exit-code 1 -P build_cs_test.py -- --out out_cs/build [other options of build_mq25_r.py]
The moving fins are in: part_wing_tail_cs.py applies part_tail_cs itself, like the stock file since 14:47.
Also adds arguments 9, 10, 11, 12, 15-18, 21 to DIR/contract_amend.json. out/mq25.blend is saved as the build saves it: every action of the wing OFF."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import part_wing_tail_cs as PW
sys.modules['part_wing_tail'] = PW                                  # every module of the chain that says `import part_wing_tail` gets this one
import layout, layout_cs; layout.BUDGET['wing_tail'] = layout_cs.BUDGET_WING_TAIL_CS
# 2026-12-23: the store worker's part_store.py has a second blur disc that build_mq25_r.py does not know yet; no effect once it does
_p = os.path.join(HERE, 'build_mq25_r.py'); _s = open(_p).read().replace("o.name == 'mq25_store_turbine_blur' else", "o.name.startswith('mq25_store_turbine_blur') else")
B = type(sys)('build_mq25_r'); B.__file__ = _p; sys.modules['build_mq25_r'] = B; exec(compile(_s, _p, 'exec'), B.__dict__)
_dump = json.dump


def dump(obj, f, **k):
    if isinstance(obj, dict) and 'added_args' in obj: obj['added_args'].update(PW.surface_contract())
    return _dump(obj, f, **k)


json.dump = dump
if __name__ == '__main__':
    try: B.main()
    except Exception as e:
        import traceback; traceback.print_exc(); B.die(repr(e))
