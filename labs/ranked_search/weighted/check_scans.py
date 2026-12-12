"""Independent guard-ratio and scan-bound checks, including a sharp family."""

import argparse
from fractions import Fraction as F
from itertools import permutations, product
from random import Random

from guarded import protect


def completions(p, order):
    times = [0] * len(p)
    total = 0
    for i in order:
        total += p[i]
        times[i] = total
    return times


def constraints(p, f, d, cap):
    # Each job is omitted, charged to the favorite, or charged to the best.
    for roles in product(range(3), repeat=len(p)):
        selected = {i for i, side in enumerate(roles) if side}
        best = {i for i in selected if roles[i] == 2}
        if not best:
            continue  # Favorite alone is always feasible.
        w = sum(p[i] for i in selected)
        g = (w*w + sum(p[i]**2 for i in selected)) // 2
        fixed = sum(p[i]*f[i] for i in selected - best)
        slope = sum(p[i]*d[i] for i in best)
        yield g - cap*fixed, slope, w, selected, best


def oracle(p, f, d, cap):
    """Exhaust all constraints. Cross-check jump count independently of merges."""
    lines = list(constraints(p, f, d, cap))
    expected = max(F(a, slope) for a, slope, *_ in lines)
    fixed = min(max(F(t, di) for t, di in zip(c, d))
                for order in permutations(range(len(p))) for c in [completions(p, order)]
                if all(t <= cap*fi for t, fi in zip(c, f)))
    x = F(1)
    passes = 1
    old = None
    while True:
        # First maximizing prefix, favorite on equality = least mass then least slope.
        a, slope, _, selected, best = max(
            lines, key=lambda row: (row[0] - x*row[1], -row[2], -row[1]))
        gap = a - slope*x
        if gap <= 0:
            break
        if old is not None:
            prev_gap, prev_slope, prev_selected, prev_best = old
            assert selected <= prev_selected and best < prev_best
            assert gap * prev_slope <= prev_gap * (prev_slope - slope)
        old = gap, slope, selected, best
        x = F(a, slope)
        passes += 1
        assert passes <= len(p)+1
    assert x == expected
    return fixed, expected, passes


def inspect(p, orders, cap):
    plan = protect(iter(p), (iter(row) for row in orders), cap)
    n = len(p)
    times = [completions(p, perm) for perm in orders]
    f = tuple(times[0])
    d = tuple(map(min, zip(*times)))
    assert plan.favorite == f and plan.best == d
    det, beta, steps = oracle(p, f, d, F(cap))
    lot = plan.lottery
    assert (plan.deterministic, lot.ratio, plan.passes) == (det, beta, steps)
    assert sorted(plan.order) == list(range(n))
    assert all(t <= min(det*di, cap*fi) for t, di, fi in zip(completions(p, plan.order), d, f))

    support = list(lot.support())
    assert len({o for _, o in support}) == len(support) <= n
    assert all(q > 0 and sorted(o) == list(range(n)) for q, o in support)
    assert sum(q for q, _ in support) == 1
    means = tuple(sum(q*completions(p, o)[i] for q, o in support) for i in range(n))
    limits = [min(cap*fi, beta*di) for fi, di in zip(f, d)]
    assert lot.expected == means and all(m <= u for m, u in zip(means, limits))
    assert max(m/di for m, di in zip(means, d)) == beta
    witness = set(lot.witness)
    assert any(beta*d[i] <= cap*f[i] for i in witness)
    w = sum(p[i] for i in witness)
    assert 2*sum(p[i]*limits[i] for i in witness) == w*w + sum(p[i]**2 for i in witness)
    return det, beta


def sharp(n):
    p = (1, 1, *(5 * 4**j for j in range(n-2)))
    ids = tuple(range(n))
    orders = tuple(ids[j:] + ids[:j] for j in ids)
    for cap, ratio, count in [(F(29, 20), F(31, 20), n+1), (F(3, 2), F(3, 2), n)]:
        answer = protect(p, orders, cap)
        assert answer.best == p and answer.deterministic == 2
        assert answer.lottery.ratio == ratio and answer.passes == count
        if n <= 6:
            assert inspect(p, orders, cap) == (2, ratio)


def boundaries():
    orders = ((0, 1), (1, 0))
    delta = F(1, 1 << 257)
    # The expected ratio flattens at 13/10. The deterministic plan switches at 4/3.
    for point in (F(1), F(13, 10), F(4, 3)):
        for cap in (point-delta, point, point+delta):
            if cap >= 1:
                assert inspect((3, 1), orders, cap) == (
                    4 if cap < F(4, 3) else F(4, 3), max(F(13, 10), 13 - 9*cap))
    assert inspect((3, 1), orders, 10**500) == (F(4, 3), F(13, 10))
    assert inspect((1,), ((0,),), F(1)) == (1, 1)
    empty = protect([], [[]], 1)
    assert empty.passes == 0 and empty.order == () and empty.lottery.ratio == 1
    for args in [([0], [[0]], 1), ([1], [], 1), ([1], [[]], 1), ([1, 2], [[1, 1]], 1),
                 ([1], [[0]], True), ([1], [[0]], F(9, 10)), ([1], [[0]], 1.0)]:
        try:
            protect(*args)
        except ValueError:
            continue
        raise AssertionError("Invalid input accepted")


def main(quick):
    boundaries()
    sizes = range(2, 17 if quick else 129)
    for n in sizes:
        sharp(n)
    tested = 0
    for p in product((1, 2), repeat=3):
        for other in permutations(range(3)):
            for cap in (1, F(11, 10), F(3, 2), 3):
                inspect(p, (tuple(range(3)), other), cap)
                tested += 1
    rng = Random(74261)
    for n in range(2, 5 if quick else 7):
        for _ in range(4 if quick else 22):
            p = [rng.randrange(1, 50) for _ in range(n)]
            orders = [rng.sample(range(n), n) for _ in range(rng.randrange(1, n+2))]
            cap = F(1) + F(rng.randrange(18), 20)
            a, b = inspect(p, orders, cap)
            scale = 2**97+1
            assert inspect([scale*w for w in p], orders, cap) == (a, b)
            tested += 2
    print(f"Passed boundary checks, {tested} generated cases and n+1 scans through n={sizes[-1]}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    main(parser.parse_args().quick)
