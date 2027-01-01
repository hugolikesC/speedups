"""Compare shifted clock counts against supplied answers, literal loops and a second derivation."""
from collections import Counter
from random import Random
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[4])]
from check_series import NAMES
from speedups._clock_totals import equal, _window
from release039.loops import accelerate, loop_method
from release039.accelerator import Accelerator


def regular(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def opposite(n, a, b, m, u, v):
    return sum(((i - v) // b) % m != ((u + i) // a) % m for i in range(n))


def supplied():
    seen = set()
    counts = Counter()
    engine = Accelerator(verify=True)
    for key in NAMES:
        app = runpy.run_path(str(HERE / "examples" / key / "examples.py"))
        fn = app["total"]
        fast = accelerate(fn)
        items = list(app["examples"]())
        assert 8 <= len(items) <= 16 and len(items) == len(set(items)), key
        assert sum(t[0] > 10**11 for t in items) >= 4 and sum(t[0] <= 2000 for t in items) >= 3, key
        assert any(t[4] or t[5] for t in items)
        for i, row in enumerate(items):
            assert type(row) is tuple and len(row) == 7 and all(type(v) is int for v in row)
            n, a, b, m, u, v, want = row
            assert 0 <= want <= n <= 10**15 and 1 <= min(a,b,m) and max(a,b,m,abs(u),abs(v)) <= 10**15
            params = row[:-1]
            seen.add(params)
            shifted = (n,a,b,m,u,-v)
            if n <= 2000:
                assert fn(*params) == regular(*params) == want, (key,i,row)
                counts["literal"] += 1
            if n > 10**11:
                counts["huge"] += 1
            if n > 384:
                assert loop_method(fast,*params) == loop_method(opposite,*shifted) == "clocks", (key,i,row)
                counts["eligible"] += 1
            actual = fast(*params)
            checked = engine.run_loop(fn,*params)
            other = engine.run_loop(opposite,*shifted)
            assert actual == checked == want == n-other, (key,i,row,actual,checked,other)
            counts["calls"] += 1
    counts["distinct"] = len(seen)
    print("Independent examples", dict(counts), flush=True)
    return counts


def randomized():
    rng = Random(61298348)
    for _ in range(24000):
        n,a,b,m,u,v = (rng.randrange(300), rng.randint(1,40), rng.randint(1,55),
                       rng.randint(1,50), rng.randint(-300000,300000), rng.randint(-300000,300000))
        params = n,a,b,m,u,v
        expected = regular(*params)
        assert equal(*params,False) == expected == equal(*params,True) == _window(*params), params
    print("Checked 24,000 small counts against literal loops", flush=True)
    for _ in range(400):
        a,b,m,u,v = (rng.randint(1,10**10), rng.randint(1,10**10), rng.randint(1,10**7),
                     rng.randint(-10**15,10**15), rng.randint(-10**15,10**15))
        n = rng.randint(10**14,10**15)
        params = n,a,b,m,u,v
        answer = equal(*params,False)
        assert 0 <= answer <= n and answer == equal(*params,True) == _window(n,b,a,m,v,u), params
    print("Checked 400 large counts in both orientations and against a separate calculation", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    supplied()
    randomized()
