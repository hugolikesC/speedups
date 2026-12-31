"""Check short bills and independently locate all changes on long stays."""

from importlib.util import module_from_spec, spec_from_file_location
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from specialist import solve


def first_true(lo, hi, predicate):
    while lo < hi:
        mid = (lo + hi) // 2
        if predicate(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def reference(p):
    n = p["n"]
    if n == 0:
        return 0

    def polynomial(tag, x):
        return (p[tag + "a"] * x + p[tag + "b"]) * x + p[tag + "c"]

    def charge(x):
        total = p["crew_fee"] if polynomial("m", x) == 0 else 0
        if polynomial("g", x) >= 0:
            rate = p["base"] + p["rise"] * (x - p["grace"])
            if polynomial("r", x) > 0:
                rate = p["ceiling"]
            if polynomial("p", x) > 0:
                rate += p["extra"]
            total += p["wagons"] * rate
        return total

    # Find both changes of the concave forecast by bisection on either
    # side of its maximum. Split off both crew hours, even when they meet.
    peak = p["pb"] // (-2 * p["pa"])
    cuts = sorted({
        0, 1, n-1, n,
        first_true(0, n, lambda x: polynomial("g", x) >= 0),
        first_true(0, n, lambda x: polynomial("r", x) > 0),
        first_true(0, peak+1, lambda x: polynomial("p", x) > 0),
        first_true(peak, n, lambda x: polynomial("p", x) <= 0),
    })
    # Each span is affine. Opposite endpoints have a constant pair sum.
    total = 0
    for start, stop in zip(cuts, cuts[1:]):
        twice = (stop-start) * (charge(start) + charge(stop-1))
        assert twice % 2 == 0
        total += twice // 2
    return total


def verify(p, direct=None):
    original = p.copy()
    actual = solve(p)
    assert type(actual) is int and p == original
    assert actual == reference(p)
    if direct is not None:
        assert p["n"] <= 96
        assert actual == direct(p)
    return actual


def main(path):
    spec = spec_from_file_location("wagon_tariff", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)

    # The literal control is restricted to this fixed set of small sizes.
    for seed in range(-6, 12):
        for n in (0, 1, 2, 4, 5, 8, 12, 16, 17, 21, 31, 48, 63, 64, 65, 96):
            verify(workload.generate(seed, n), workload.direct)

    # Congestion covers hours 8 through 12. The rising fee either ties
    # its ceiling after twelve increments or crosses it between hours.
    for grace, surcharged in ((7, 5), (8, 5), (10, 3), (12, 1), (13, 0), (16, 0)):
        for ceiling in (128, 130):
            p = dict(n=21, wagons=10, grace=grace, base=80, rise=4, ceiling=ceiling,
                     extra=25, crew_fee=8000, ga=0, gb=1, gc=-grace, ra=0, rb=4,
                     rc=80-4*grace-ceiling, pa=-1, pb=20, pc=-91, ma=1, mb=-20, mc=0)
            total = verify(p, workload.direct)
            assert solve(dict(p, extra=26)) - total == 10 * surcharged
            if grace == 7:
                assert total == (32050 if ceiling == 128 else 32070)

    for n in (10**10 + 7, 2**48 - 1, 10**15 - 1, 10**15):
        for seed in (-101, 0, 17, 255, 98765):
            p = workload.generate(seed, n)
            amount = verify(p)
            assert solve(dict(p, crew_fee=p["crew_fee"] + 1)) == amount + 2
    print("All checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path")
    main(sys.argv[1])
