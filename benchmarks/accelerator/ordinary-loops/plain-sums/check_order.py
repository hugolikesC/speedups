"""Check matched origins and require the identical calculation on both readers."""
from collections import Counter
from functools import partial
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[2]
sys.path[:0] = [str(ROOT), str(BASE), str(BASE / "combinations")]
from release042.accelerator import Accelerator
from release042.loops import _plan, loop_method, accelerate
from release041.accelerator import Accelerator as Earlier
from release041.loops import loop_method as previous
from check_series import capture, NAMES

SEEDS = (3101241, 4024133)
ORIGINS = ("near", "distant")


def load(key):
    folder = HERE / "applications" / key
    return folder, runpy.run_path(str(folder / "workload.py"))


def pair(app, seed, size):
    args = [app["generate"](seed,size,distant) for distant in (False,True)]
    near,far = args
    assert type(near) is tuple and type(far) is tuple and len(near) == len(far)
    assert all(type(x) is int for x in near+far)
    changes = [b-a for a,b in zip(near,far) if b != a]
    assert changes == [10**10,10**10], (seed,size,changes)
    return args


def route(f,args,kw):
    first = previous(f,*args,**kw)
    current = loop_method(f,*args,**kw)
    p = _plan(f,args,kw)
    r = p.prepare(f,args,kw) if p is not None else None
    assert first == current == (r[0] if r else "original"), (f.__name__,first,current)
    return current


def isolated():
    # Run first in a new interpreter. Do not inspect a method or import
    # the other implementation of the arithmetic before this check.
    prohibited = {"release042."+name for name in
                  ("formula","_formula_reference","_formula_fast","_formula_common")}
    assert not (prohibited & sys.modules.keys())
    for i,key in enumerate(NAMES):
        _, app = load(key)
        args = pair(app,SEEDS[0]+i,1000)[1]
        assert Accelerator().run_loop(app["total"],*args) == app["check"](*args)
        assert "release042._loop_powers" in sys.modules
        assert not (prohibited & sys.modules.keys()), key
    print("Checked 24 distant jobs without loading the general formula readers",flush=True)


def check():
    engine = Accelerator(verify=True)
    methods = Counter()
    for i,key in enumerate(NAMES):
        _,app = load(key)
        fn = app["total"]
        for seed in (0,1,*SEEDS):
            for size in (0,1,8,384,385,1000):
                near,far = pair(app,seed+i,size)
                for origin,args in zip(ORIGINS,(near,far)):
                    selected = route(fn,args,{})
                    if size == 1000:
                        assert selected in (("rounded","grid") if origin == "near" else ("powers",))
                    methods[selected] += 1
                    answer = fn(*args)
                    assert type(answer) is int and answer == app["check"](*args)
                    assert engine.run_loop(fn,*args) == answer == Earlier().run_loop(fn,*args)
    assert sum(methods.values()) == 1152
    print("New examples",dict(methods),flush=True)
    cases = Counter()
    for group in ("power-sums/cases", "small-calls/cases", "combinations/cases",
                  "combinations/review", "routes/cases", "expressions/cases", "remainders/cases"):
        for key in NAMES:
            path = BASE / group / key / "cases.py"
            for fn,args,kw in runpy.run_path(str(path))["cases"]():
                method = route(fn,args,kw)
                expected = capture(fn,args,kw)
                assert capture(partial(engine.run_loop,fn),args,kw) == expected
                assert capture(accelerate(fn),args,kw) == expected
                cases[method] += 1
    assert sum(cases.values()) == 4732 and cases["powers"] == 149 and cases["original"] == 3963
    print("Earlier cases",dict(cases),flush=True)
    giant = Counter()
    for key in NAMES:
        path = BASE / "small-calls" / "witnesses" / key / "witnesses.py"
        for fn,args,kw,want in runpy.run_path(str(path))["witnesses"]():
            selected = route(fn,args,kw)
            assert selected != "original"
            assert engine.run_loop(fn,*args,**kw) == want
            giant[selected] += 1
        folder = BASE / "power-sums" / "applications" / key
        app = runpy.run_path(str(folder / "workload.py"))
        reference = runpy.run_path(str(folder / "specialist.py"))["total"]
        for seed in (0,1,313314,8331950,11501739):
            for size in (10**12+17,10**13):
                args = app["generate"](seed+NAMES.index(key),size)
                selected = route(app["total"],args,{})
                assert selected == "powers"
                assert engine.run_loop(app["total"],*args) == reference(*args)
                giant[selected] += 1
    assert sum(giant.values()) == 418 and giant["powers"] == 262
    print("Earlier large answers",dict(giant),flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    isolated()
    check()
