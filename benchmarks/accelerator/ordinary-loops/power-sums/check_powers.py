"""Compare exact loop answers with separate reference implementations."""
from collections import Counter
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[2]
sys.path[:0] = [str(ROOT), str(BASE)]
from release040.loops import loop_method as previous
from release040.accelerator import Accelerator as Earlier
from release041.loops import _plan, _evaluate, loop_method, accelerate
from release041.accelerator import Accelerator

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SEEDS = (8331950, 11501739)
HUGE = 10**12 + 17


def route(f, args, kwargs):
    # Check the single-use decision without ever invoking a declined giant loop.
    plan = _plan(f, args, kwargs)
    request = plan.prepare(f, args, kwargs) if plan is not None else None
    method = "original" if request is None else request[0]
    assert method == loop_method(f, *args, **kwargs)
    return method


def witnesses():
    tally = Counter()
    for key in NAMES:
        path = BASE / "small-calls" / "witnesses" / key / "witnesses.py"
        for f, args, kwargs, want in runpy.run_path(str(path))["witnesses"]():
            old = previous(f, *args, **kwargs)
            new = route(f, args, kwargs)
            assert new == ("powers" if old == "original" else old)
            # Never enter a fallback on an enormous example.
            plan = _plan(f, args, kwargs)
            request = plan.prepare(f, args, kwargs)
            assert request and request[0] == new
            assert plan.initial + _evaluate(request) == want == plan.initial + _evaluate(request, True)
            tally[old, new] += 1
    assert tally == {("original","powers"):22, ("grid","grid"):47,
                     ("rounded","rounded"):101, ("rate","rate"):8}
    print("Large cases", dict(tally), flush=True)
    return tally


def load(key):
    folder = HERE / "applications" / key
    app = runpy.run_path(str(folder / "workload.py"))
    specialist = runpy.run_path(str(folder / "specialist.py"))["total"]
    return folder, app, specialist


def check():
    witnesses()
    engine = Accelerator(verify=True)
    seen = Counter()
    for k, key in enumerate(NAMES):
        _, app, specialist = load(key)
        f = app["total"]
        wrapped = accelerate(f)
        for seed in (*SEEDS, 0, 1, 313314):
            for size in (0,1,2,3,7,8,17,383,384,385,400,625,1000,HUGE,10**13):
                args = app["generate"](seed+k, size)
                assert type(args) is tuple and all(type(x) is int and abs(x) <= 10**15 for x in args)
                assert args == app["generate"](seed+k, size)
                want = specialist(*args)
                assert type(want) is int
                method = route(f, args, {})
                old = previous(f, *args)
                if size <= 1000:
                    assert f(*args) == want == app["check"](*args), (key, seed, size)
                    assert Earlier().run_loop(f, *args) == want
                    seen["small"] += 1
                else:
                    assert method != "original" and loop_method(wrapped, *args) == method
                    seen["large"] += 1
                got = engine.run_loop(f, *args)
                assert type(got) is int and got == want == wrapped(*args), (key, seed, size)
                assert old == method or (old == "original" and method == "powers")
                seen[method] += 1
    assert seen["small"] == 1560 and seen["large"] == 240
    print("Applications", dict(seen), flush=True)
    return seen


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
