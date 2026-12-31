"""Compare with direct evaluation and an independent integer boundary search."""

import importlib.util
import operator
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def by_search(p):
    """Find both transitions of each predicate by monotone bisection."""
    n = p["n"]
    if n == 0:
        return 0
    cuts = {0, n}
    for a, b, c, compare in (
        (p["curve"], p["trend"], p["rush_c"], operator.gt),
        (p["curve"], p["trend"], p["busy_c"], operator.ge),
        (p["delay_a"], p["delay_b"], p["delay_c"], operator.le),
    ):
        def active(x):
            return compare((a * x + b) * x + c, 0)

        peak = (-b) // (2 * a)
        assert 0 <= peak < n and active(peak)
        for outside in (-1, n):
            inside = peak
            while abs(inside - outside) > 1:
                mid = (inside + outside) // 2
                if active(mid):
                    inside = mid
                else:
                    outside = mid
            cuts.add(max(inside, outside))

    points = sorted(cuts)
    result = 0
    for x, stop in zip(points, points[1:]):
        score = (p["curve"] * x + p["trend"]) * x
        if score + p["rush_c"] > 0:
            rate = p["rush"]
        elif score + p["busy_c"] >= 0:
            rate = p["busy"]
        else:
            rate = p["usual"]
        cover = p["cover"]
        if (p["delay_a"] * x + p["delay_b"]) * x + p["delay_c"] <= 0:
            cover += p["extra"]
        result += (stop - x) * cover * rate
    return result


def verify(params):
    original = params.copy()
    actual = solve(params)
    assert params == original
    assert type(actual) is int
    assert actual == by_search(params)
    return actual


def check_edges(app):
    # A 100-week season with 11 rush, 30 busy and 59 usual weeks.
    base = app.generate(0, 100)
    base.update(usual=10, busy=15, rush=25, cover=2, extra=1,
                trend=100, busy_c=20**2 - 50**2, rush_c=6**2 - 50**2)
    for first, last, additional in (
        (27, 30, 45), (30, 32, 45), (40, 44, 75), (44, 46, 65),
        (47, 53, 175), (55, 57, 55), (70, 74, 55), (71, 73, 30),
    ):
        for lo, hi in ((first, last), (100 - last, 100 - first)):
            p = dict(base, delay_b=-(lo + hi), delay_c=lo * hi)
            assert verify(p) == 2 * 1315 + additional
            assert verify(dict(p, extra=2)) == 2 * (1315 + additional)

    # Widest slowdown against the narrowest rush tier, at either boundary.
    for n in (17, 33, 34, 99, 101, 10**15 - 1, 10**15):
        center = n // 2
        radius = 1 + 3 * n // 100
        for percent in (44, 47, 50, 53):
            lo = percent * n // 100
            hi = lo + 6 * n // 100
            p = dict(base, n=n, trend=2 * center,
                     busy_c=(n // 5)**2 - center**2,
                     rush_c=radius**2 - center**2,
                     delay_b=-(lo + hi), delay_c=lo * hi)
            verify(p)


def main(path):
    spec = importlib.util.spec_from_file_location("assigned_calendar", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in range(12):
        for n in range(48):
            p = app.generate(seed, n)
            actual = verify(p)
            expected = app.direct(p)
            assert type(expected) is int and actual == expected, (seed, n)
    for seed in range(32):
        for n in (97, 251, 4097, (1 << 49) + 1, 10**15 - 37, 10**15 - 1, 10**15):
            p = app.generate(seed, n)
            verify(p)
            low, mid, high = (solve(dict(p, cover=k)) for k in (1, 2, 3))
            assert high - mid == mid - low > 0
    check_edges(app)
    print("Passed 576 direct comparisons and independent boundary checks.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py file as the only argument.")
    main(sys.argv[1])
