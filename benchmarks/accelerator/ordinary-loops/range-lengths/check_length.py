"""Check exact sums given by a starting position and a length."""
from collections import Counter
from functools import partial
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[2]
sys.path[:0] = [str(ROOT), str(BASE), str(BASE / "combinations")]
from speedups.accelerator import Accelerator
from speedups.loops import _plan, loop_method, accelerate
from release042.accelerator import Accelerator as Earlier
from release042.loops import loop_method as previous
from check_series import capture, NAMES

SEEDS = (8531197, 5044378)
HUGE = 10**12 + 17


def route(f, args, kwargs):
    p = _plan(f,args,kwargs)
    result = p.prepare(f,args,kwargs) if p is not None else None
    method = result[0] if result is not None else "original"
    assert method == loop_method(f,*args,**kwargs)
    return method


def load(key):
    folder = HERE / "applications" / key
    app = runpy.run_path(str(folder/"workload.py"))
    return folder, app, app["check"]


def applications():
    methods = Counter()
    engine = Accelerator(verify=True)
    for i,key in enumerate(NAMES):
        _,app,specialist = load(key)
        fn = app["total"]
        saved = accelerate(fn)
        for seed in (0,1,*SEEDS):
            for n in (0,1,8,384,385,1000,2000,HUGE):
                args = app["generate"](seed+i,n)
                assert type(args) is tuple and all(type(v) is int and abs(v)<=10**15 for v in args)
                assert args == app["generate"](seed+i,n)
                expected = specialist(*args)
                assert type(expected) is int
                old = previous(fn,*args)
                method = route(fn,args,{})
                methods[n,old,method] += 1
                if n != HUGE:
                    assert expected == fn(*args) == Earlier().run_loop(fn,*args)
                elif method == "original":
                    print("Declined large job",key,seed,flush=True)
                    continue
                assert expected == engine.run_loop(fn,*args) == saved(*args), (key,seed,n)
    assert sum(methods.values()) == 768
    print("New methods",dict(methods),flush=True)
    return methods


def development():
    methods = Counter()
    changes = set()
    for i,key in enumerate(NAMES):
        folder = BASE / "plain-sums" / "transfer" / "applications" / key
        app = runpy.run_path(str(folder / "workload.py"))
        for seed in (4323419,7534196):
            for n in (1000,100000):
                args = app["generate"](seed+i,n)
                for role in ("total","check"):
                    fn = app[role]
                    old = previous(fn,*args)
                    new = route(fn,args,{})
                    methods[role,old,new] += 1
                    if old != new:
                        assert role == "check" and old == "original"
                        changes.add(key)
                    if n == 1000 or new != "original":
                        expected = app["total"](*args)
                        assert Accelerator(verify=True).run_loop(fn,*args) == expected == fn(*args)
    print("Earlier main and check functions",dict(methods),sorted(changes),flush=True)
    assert changes == {"D","AE","BP","BY","CJ"}
    assert methods["total","original","original"] == 96
    assert methods["check","original","original"] == 68
    assert methods["check","original","powers"] == 16 and methods["check","original","rounded"] == 4
    assert methods["check","counters","counters"] == methods["check","grid","grid"] == 4


def earlier():
    engine = Accelerator(verify=True)
    cases = Counter()
    for group in ("power-sums/cases","small-calls/cases","combinations/cases",
                  "combinations/review","routes/cases","expressions/cases","remainders/cases"):
        for key in NAMES:
            path = BASE / group / key / "cases.py"
            for fn,args,kw in runpy.run_path(str(path))["cases"]():
                method = route(fn,args,kw)
                old = previous(fn,*args,**kw)
                assert old == method or old == "original", (key,fn.__name__,old,method)
                expected = capture(fn,args,kw)
                if expected[0][0] == "error":
                    assert method == "original"
                assert capture(partial(engine.run_loop,fn),args,kw) == expected
                assert capture(accelerate(fn),args,kw) == expected
                cases[old,method] += 1
                if old != method:
                    print("Newly recognized",group,key,fn.__name__,method,flush=True)
    assert sum(cases.values()) == 4732
    assert {pair:k for pair,k in cases.items() if pair[0]!=pair[1]} == {
        ("original","powers"):1, ("original","rounded"):1}
    assert cases["original","original"] == 3961
    print("Earlier decisions",dict(cases),flush=True)
    giant = Counter()
    for key in NAMES:
        path = BASE / "small-calls" / "witnesses" / key / "witnesses.py"
        for fn,args,kw,want in runpy.run_path(str(path))["witnesses"]():
            selected = route(fn,args,kw)
            assert selected == previous(fn,*args,**kw) != "original"
            assert engine.run_loop(fn,*args,**kw) == want
            giant[selected] += 1
        folder = BASE / "power-sums" / "applications" / key
        app = runpy.run_path(str(folder / "workload.py"))
        reference = runpy.run_path(str(folder / "specialist.py"))["total"]
        for seed in (0,1,313314,8331950,11501739):
            for size in (10**12+17,10**13):
                args = app["generate"](seed+NAMES.index(key),size)
                selected = route(app["total"],args,{})
                assert selected == previous(app["total"],*args) == "powers"
                assert engine.run_loop(app["total"],*args) == reference(*args)
                giant[selected] += 1
    assert sum(giant.values()) == 418 and giant["powers"] == 262
    print("Earlier large answers",dict(giant),flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    applications()
    development()
    earlier()
