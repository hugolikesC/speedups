"""Cross-check all 24 rounded-line algorithms and the independent interpolation model."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model


def methods():
    return {k: model.load("methods", k).solve for k in model.NAMES}


def powers(i, sign=1):
    return tuple(int(j == i)*sign for j in range(10))


def assorted():
    rng = Random(801446)
    m = model.LIMIT
    for i in range(2400):
        n = (0, 1, 2, 3, 6, 9, 17, 194, 512, 199999, 200000, 10**9, 10**15 - 1, 10**15)[i % 14]
        d = rng.choice((1, 2, 3, 19, m, m-1, rng.randint(4, m)))
        a = rng.choice((0, -1, 1, m, -m, -d, d, d-1, 1-d, rng.randint(-m, m)))
        b = rng.choice((0, -1, 1, m, -m, -d, d, d-1, 1-d, rng.randint(-m, m)))
        if i % 5 == 0:
            c = powers((i//5) % 10, rng.choice((-1000000, 1000000)))
        elif i % 5 == 1:
            c = tuple(rng.choice((-1, 0, 1)) for _ in range(10))
        else:
            c = tuple(rng.randint(-10**6, 10**6) for _ in range(10))
        yield n, a, b, d, c
    for i in range(720):
        n = rng.choice((rng.randint(1, 250), rng.randrange(10**12, m)))
        if i % 2:
            # Two nearby, nontrivial rational slopes.
            a, d = rng.choice(((806515533049393, 498454011879264),
                               (295764416920441, 478544560574293)))
        else:
            a, d = rng.randint(1, m), rng.randint(1, m)
        a *= rng.choice((-1, 1))
        b = rng.randint(-m, m)
        c = powers(i % 10) if i % 3 == 0 else tuple(rng.randint(-91, 91) for _ in range(10))
        yield n, a, b, d, c


def batches(kind):
    if kind == "synthetic":
        for p in assorted():
            yield p, None
    elif kind == "manual":
        for team in model.NAMES:
            cases = model.load("stress", team).cases()
            assert len(cases) == len({v[0] for v in cases}) == 4
            for label, p, want in cases:
                yield p, want
    else:
        for t, team in enumerate(model.NAMES):
            app = model.load(kind, team)
            for n in (0, 1, 8, 73, 1891, 200000, 10**15):
                for seed in (0, 1, 772314+t):
                    p = app.generate(seed, n)
                    assert type(p) is tuple and p[0] == n and p == app.generate(seed, n)
                    model.validate(*p)
                    yield p, app.direct(*p) if n <= 1891 else None


def check(kind, solvers):
    count = 0
    for i, (p, expected) in enumerate(batches(kind)):
        model.validate(*p)
        want = model.oracle(*p)
        if expected is not None:
            assert type(expected) is int and want == expected, (kind, i, p, expected, want)
        if p[0] <= 256:
            assert want == model.direct(*p), (kind, i, p)
        for code, solve in solvers.items():
            got = solve(*p)
            assert type(got) is int and got == want, (code, kind, i, p, want, got)
        count += 1
    assert count == {"synthetic": 3120, "manual": 96}.get(kind, 504)
    print("Passed", kind, count, "cases per method", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    groups = ("synthetic", "applications", "transfer", "manual")
    p.add_argument("--group", choices=groups)
    opts = p.parse_args()
    solvers = methods()
    for g in [opts.group] if opts.group else groups:
        check(g, solvers)
