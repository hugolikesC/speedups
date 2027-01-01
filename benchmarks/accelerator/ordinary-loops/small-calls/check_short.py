"""Compare early exits with full recognition and ordinary Python."""
from collections import Counter
from functools import partial
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[2]
sys.path[:0] = [str(ROOT),str(BASE),str(BASE / "combinations")]
from release040.accelerator import Accelerator
from release040.loops import _FOR, _short, _plan, loop_method
from release039.loops import loop_method as previous
from check_series import capture, NAMES


def check():
    import opcode
    assert _FOR in (None,opcode.opmap["FOR_ITER"])
    engine = Accelerator(verify=True)
    total = Counter()
    for family in ("small-calls/cases","combinations/cases","combinations/review",
                   "routes/cases","expressions/cases","remainders/cases"):
        counts = Counter()
        for key in NAMES:
            path = BASE/family/key/"cases.py"
            tests = list(runpy.run_path(str(path))["cases"]())
            if family == "small-calls/cases":
                assert 12 <= len(tests) <= 20, (key,len(tests))
            for i,(f,args,kwargs) in enumerate(tests):
                label = family,key,i,f.__name__
                old = previous(f,*args,**kwargs)
                assert loop_method(f,*args,**kwargs) == old, label
                plan = _plan(f,args,kwargs)
                request = plan.prepare(f,args,kwargs) if plan is not None else None
                new = request[0] if request is not None else "original"
                assert old == new, (label,old,new)
                outcome = capture(f,args,kwargs)
                answer = capture(partial(engine.run_loop,f),args,kwargs)
                assert outcome == answer, (label,outcome,answer)
                counts["checked"] += 1
                if outcome[0][0] == "error":
                    counts["errors"] += 1
                if new != "original":
                    counts["used"] += 1
                elif ("range" in f.__code__.co_names
                      and all(x in ("range","sum","len","divmod","min") for x in f.__code__.co_names)
                      and _short(f,args,kwargs)):
                    counts["early"] += 1
        print(family,dict(counts),flush=True)
        total.update(counts)
    print("Combined",sys.version_info[:2],dict(total),flush=True)
    return total


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
