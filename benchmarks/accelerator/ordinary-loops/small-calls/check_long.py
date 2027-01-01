"""Only run arithmetic on a large witness after both versions select a shortcut."""
from collections import Counter
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_short import NAMES, _plan, _short, previous
from release040.loops import _evaluate


def check():
    counts = Counter()
    for key in NAMES:
        app = runpy.run_path(str(HERE/"witnesses"/key/"witnesses.py"))
        items = list(app["witnesses"]())
        assert 4 <= len(items) <= 8, (key,len(items))
        for i,(f,args,kwargs,want) in enumerate(items):
            assert type(args) is tuple and type(kwargs) is dict and type(want) is int
            label = key,i,f.__name__
            old = previous(f,*args,**kwargs)
            plan = _plan(f,args,kwargs)
            request = plan.prepare(f,args,kwargs) if plan is not None else None
            assert not _short(f,args,kwargs), label
            if old == "original":
                assert request is None, label
                counts["declined"] += 1
                continue
            assert request is not None and request[0] == old, label
            actual = plan.initial + _evaluate(request)
            other = plan.initial + _evaluate(request, True)
            assert actual == want == other, (label,actual,want,other)
            counts[old] += 1
            counts["checked"] += 1
    assert counts == dict(checked=156, rounded=101, grid=47, rate=8, declined=22)
    print("Large witnesses",dict(counts),flush=True)
    return counts


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
