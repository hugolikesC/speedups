"""Cross-check all valid fast paths before comparing their speed."""
from collections import Counter
from pathlib import Path
from random import Random
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from reference import validate, loop, oracle, LIMIT, REL
from speedups.rounded import _solve as total

NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
FAMILIES = ("applications", "transfer")
WORK = {s: "workload.py" for s in FAMILIES}
WORK.update(specialists="specialist.py", experts="specialist.py", solvers="solver.py",
            cases="cases.py", probes="probes.py")


def load(folder, key):
    assert key in NAMES
    return runpy.run_path(str(HERE/folder/key/WORK[folder]))


def random_inputs(count=2304, seed=941725):
    rng = Random(seed)
    for i in range(count):
        n = (rng.choice((10**15, 10**12+17, 200000)) if i % 19 == 0
             else rng.choice((0, 1, 2, 3, 7, 19, 33, 128, rng.randint(0, 333))))
        d = rng.choice((1, 2, 3, 13, LIMIT, 101, rng.randint(1, LIMIT)))
        a = rng.choice((0, -d, d, 1, -1, d-1, 1-d, -LIMIT, LIMIT, rng.randint(-LIMIT, LIMIT)))
        b = rng.choice((-LIMIT, -d, -1, 0, 1, d, LIMIT, rng.randint(-LIMIT, LIMIT)))

        def tree(deg, levels):
            if not levels or rng.randrange(8) == 0:
                if deg and rng.randrange(3):
                    return rng.choice(("x", "y"))
                return rng.choice((-10000, -1, 0, 1, 10000, rng.randint(-100, 100)))
            op = rng.choice(("+", "-", "*", "*", "if", "if", "if"))
            left = rng.randint(0, deg) if op == "*" else deg
            right = deg-left if op == "*" else deg
            sub = tree(left, levels-1), tree(right, levels-1)
            if op != "if":
                return (op, *sub)
            var = rng.choice(("x", "y"))
            cmp = rng.choice(tuple(REL))
            x = rng.choice((0, n, max(0, n-1), n//2, rng.randint(0, n)))
            u = x if var == "x" else (a*x+b)//d
            u = max(-LIMIT, min(LIMIT, u))
            v = rng.choice((u, -u, 0, u//2))
            p, q, r = rng.choice(((1, -u-v, u*v), (-1, u+v, -u*v), (0, 1, -u),
                                 (0, -1, u), (0, 0, rng.randint(-1, 1)),
                                 (1, -2*u, u*u-1), (1, -2*u, min(LIMIT**2, u*u+1)),
                                 (LIMIT**2, -LIMIT**2, rng.randint(-9, 9))))
            return ("if", var, cmp, p, q, r, *sub)
        yield n, a, b, d, tree(3, rng.randint(1, 5))


def edges():
    # Exact node and depth limits. The coefficient product can grow much larger
    # than any single leaf. Include inactive branches and cancellation.
    polynomial = ("*", ("*", "y", "x"), "y")
    t = 10000
    for _ in range(4):
        t = ("*", t, t)
    deep = "y"
    for k in range(17):
        deep = ("if", "y", "==", 1, 2*k, k*k, k, deep)
    terms = [("if", "x" if i % 2 else "y", "!=", 1, -2*i, i*i, polynomial, i)
             for i in range(8)]
    while len(terms) > 1:
        terms = [("+", a, b) for a, b in zip(terms[::2], terms[1::2])]
    wide = terms[0]
    assert validate(0, 0, 0, 1, wide) == 63
    for _ in range(8):
        wide = ("+", wide, 10000)
    assert validate(0, 0, 0, 1, wide) == 79
    for expr in (0, 1, -1, "x", "y", ("*", ("*", t, t), polynomial), deep, wide):
        for n, a, b, d in ((0, -1, -1, 1), (19, -1, 0, 1), (257, 0, LIMIT, 7),
                           (LIMIT, -LIMIT, LIMIT, 1), (LIMIT, 1, -1, LIMIT),
                           (LIMIT, 295764416920441, -1, 478544560574293)):
            yield n, a, b, d, expr


def sample(probes=True):
    for family in FAMILIES:
        for index, key in enumerate(NAMES):
            app = load(family, key)
            for i, n in enumerate((0, 1, 2, 9, 35, 111, 330, 200000, 10**15)):
                seed = 42133+index*100+i
                job = app["generate"](seed, n)
                assert job == app["generate"](seed, n) and type(job) is tuple and job[0] == n
                validate(*job)
                want = oracle(*job)
                if n < 1000:
                    assert app["direct"](*job) == loop(*job) == want
                yield family, f"{key}/{i}", job, want

    for key in NAMES:
        cases = load("cases", key)["cases"]()
        assert len(cases) == 6
        for i, (tag, *args, want) in enumerate(cases):
            job = tuple(args)
            validate(*job)
            assert type(want) is int and oracle(*job) == want, (key, i, tag)
            if job[0] <= 10000:
                assert loop(*job) == want
            yield "cases", f"{key}/{i}", job, want

    for group, items in (("random", random_inputs()), ("edges", edges())):
        for i, job in enumerate(items):
            validate(*job)
            if job[0] <= 10000:
                want = loop(*job)
                if i % 11 == 0 or group == "edges":
                    assert want == oracle(*job)
            else:
                want = oracle(*job)
            yield group, str(i), job, want

    if probes:
        for key in NAMES:
            jobs = load("probes", key)["probes"]()
            assert type(jobs) is tuple and len(jobs) == 6
            for i, job in enumerate(jobs):
                validate(*job)
                want = oracle(*job)
                if job[0] <= 10000:
                    assert loop(*job) == want
                yield "probes", f"{key}/{i}", job, want


def check(probes=True, experts=True):
    if not __debug__:
        raise RuntimeError("enable assertions")
    funcs = {k: load("solvers", k)["solve"] for k in NAMES}
    fields = tuple(zip(FAMILIES, ("specialists", "experts")))[:2 if experts else 1]
    controls = {(f, k): load(folder, k)["solve"] for f, folder in fields for k in NAMES}
    counts, problems = Counter(), {}
    for folder, label, job, want in sample(probes):
        counts[folder] += 1
        focus = controls.get((folder, label.split("/")[0]))
        if focus:
            result = focus(*job, total)
            assert type(result) is int and result == want, (folder, label, result, want)
        for key, fn in funcs.items():
            if key in problems:
                continue
            try:
                got = fn(*job, total)
                if type(got) is int and got == want:
                    continue
                reason = "mismatch"
            except Exception as exc:
                reason = type(exc).__name__
            problems[key] = (folder, label, reason)
    return dict(counts), problems


if __name__ == "__main__":
    print(check())
