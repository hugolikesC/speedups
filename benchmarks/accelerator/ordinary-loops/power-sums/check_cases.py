"""Check source recognition, fallback and the optional arithmetic cross-check."""
from collections import Counter
from functools import partial
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_powers import Accelerator, BASE, NAMES, accelerate, previous, route
original_path = sys.path[:]
sys.path.insert(0,str(BASE / "combinations"))
from check_series import capture
sys.path[:] = original_path


def check():
    engine = Accelerator(verify=True)
    totals = Counter()
    for group in ("power-sums/cases", "small-calls/cases", "combinations/cases",
                  "combinations/review", "routes/cases", "expressions/cases", "remainders/cases"):
        counts = Counter()
        for key in NAMES:
            path = BASE / group / key / "cases.py"
            items = list(runpy.run_path(str(path))["cases"]())
            if group == "power-sums/cases":
                assert 12 <= len(items) <= 20
            for i,(fn,args,kw) in enumerate(items):
                label = group,key,i,fn.__name__
                expected = capture(fn,args,kw)
                old = previous(fn,*args,**kw)
                new = route(fn,args,kw)
                assert old == new or (old == "original" and new == "powers"), (label,old,new)
                assert capture(partial(engine.run_loop,fn),args,kw) == expected, label
                assert capture(accelerate(fn),args,kw) == expected, label
                counts["checked"] += 1
                if expected[0][0] == "error":
                    assert new == "original", label
                    counts["errors"] += 1
                if new == "powers":
                    counts["powers"] += 1
                elif new != "original":
                    counts["retained"] += 1
        print(group,dict(counts),flush=True)
        totals.update(counts)
    print("Overall",dict(totals),flush=True)
    return totals


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
