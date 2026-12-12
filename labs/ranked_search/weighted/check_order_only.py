#!/usr/bin/env python3
"""Independent deterministic search, canonical tie, API and snapshot checks."""
import argparse
from fractions import Fraction as F
from itertools import permutations, product
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def require(ok, what):
    if not ok:
        raise AssertionError(what)


def ends(p, order):
    times = [0]*len(p)
    total = 0
    for i in order:
        total += p[i]
        times[i] = total
    return times


def exact(p, orders, cap):
    # Brute force the minimum over feasible permutations. Once the factor is
    # known, sort the first labeled event of every ID with exact Fractions.
    f = ends(p, orders[0])
    d = tuple(map(min, zip(*(ends(p, seq) for seq in orders))))
    optimum = None
    for seq in permutations(range(len(p))):
        c = ends(p, seq)
        if all(t <= cap*u for t, u in zip(c, f)):
            factor = max((F(t, u) for t, u in zip(c, d)), default=F(1))
            if optimum is None or factor < optimum:
                optimum = factor
    keys = [min((cap*u, 0, i), (optimum*v, 1, i)) for i, (u, v) in enumerate(zip(f, d))]
    return optimum, tuple(i for _, _, i in sorted(keys))


def reject(call, *args):
    try:
        call(*args)
    except Exception as exc:
        return type(exc), str(exc)
    raise AssertionError("invalid data accepted")


def main(repo):
    sys.path[:0] = [str(HERE), str(repo.resolve()/"labs/ranked_search/weighted")]
    import guarded
    import order_only as module
    require(Path(module.__file__).resolve().parent == HERE, "wrong planner source")
    plan, prepare = module.plan, module.prepare
    count = exhaustive = 0

    def run(p, orders, caps):
        nonlocal count, exhaustive
        prepared = prepare(iter(p), map(iter, orders))
        for cap in caps:
            full = guarded.protect(p, orders, cap)
            expected = (full.deterministic, full.order)
            got = plan(iter(p), map(iter, orders), cap)
            require(type(got) is tuple and type(got[0]) is F and type(got[1]) is tuple,
                    "output type")
            require(got == prepared.plan(cap) == expected, ("mismatch", p, orders, cap))
            if len(p) <= 6:
                require(got == exact(p, orders, cap), ("brute force", p, orders, cap))
                exhaustive += 1
            count += 1

    run((), [()], (1, F(11, 10)))
    for n in range(1, 4):
        ids = tuple(permutations(range(n)))
        for p in product((1, 2, 3), repeat=n):
            for family in product(ids, repeat=2):
                run(p, family, (1, F(11, 10), F(3, 2), 2, 3))
    rng = Random(341729)
    for n in (4, 5, 6, 17, 128, 338):
        for _ in range(10 if n <= 6 else 2):
            p = [rng.randrange(1, 400) for _ in range(n)]
            orders = [rng.sample(range(n), n) for _ in range(rng.randrange(1, 9))]
            run(p, orders, (1, F(11, 10), F(rng.randrange(100, 301), 100), 15))

    eps = F(1, 2**301)
    for p, family, point in (((3, 1), ((0, 1), (1, 0)), F(4, 3)),
                             ((1, 1), ((1, 0), (0, 1)), F(2)),
                             ((1, 1, 1, 2), ((0, 1, 3, 2), (1, 0, 2, 3)), F(3, 2))):
        run(p, family, (point-eps, point, point+eps, 10**101))
        run(tuple((2**97+1)*x for x in p), family, (point-eps, point, point+eps))
    require(plan([1, 1], [[1, 0], [0, 1]], 2) == (F(2), (1, 0)), "favorite event tie")
    require(plan([1, 1], [[1, 0], [0, 1]], 2+eps) == (F(2), (0, 1)), "strictly later")
    require(plan([1, 1, 1, 2], [[0, 1, 3, 2], [1, 0, 2, 3]], F(3, 2))
            == (F(2), (0, 1, 3, 2)), "internal deadline tie")

    p, family = [3, 1, 4], [[1, 2, 0], [0, 2, 1]]
    prepared = prepare(p, family)
    old = guarded.protect(p, family)
    expected = old.deterministic, old.order
    with patch.object(guarded, "_expected", side_effect=AssertionError("computed lottery")), \
         patch.object(guarded, "_assemble", side_effect=AssertionError("assembled lottery")):
        require(plan(p, family) == prepared.plan() == expected, "default cap")
        p.clear()
        family[0].reverse()
        family.clear()
        require(prepared.plan() == expected, "snapshot changed")

    for bad in (([], []), ([0], [[0]]), ([-1], [[0]]), ([True], [[0]]),
                ([1.0], [[0]]), ([1], [[]]), ([1], [[0], [1]]),
                ([1, 2], [[0, 0]]), ([1], [[False]]), ([1], [[-1]])):
        require(reject(plan, *bad) == reject(prepare, *bad) == reject(guarded.protect, *bad),
                "input error differs")
    for cap in (False, True, None, 0, -1, 1.0, "1", F(2, 3)):
        args = [1], [[0]], cap
        require(reject(plan, *args) == reject(prepared.plan, cap) == reject(guarded.protect, *args),
                "cap error differs")
    print(f"PASS {count} comparisons to protect, {exhaustive} exact brute-force checks, "
          "tie boundaries, default, validation and immutable snapshots")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[2])
    main(parser.parse_args().repo)
