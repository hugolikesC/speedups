"""Compare with short literal campaigns and independently bracket both crossings."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def polynomial(rule, x):
    _, _, a, b, c, _, _ = rule
    return a*x*x + b*x + c


def cost(expr, x):
    _, chamber, (_, shelves, rate) = expr
    heat = chamber[5] if polynomial(chamber, x) == 0 else chamber[6]
    count = shelves[5] if polynomial(shelves, x) >= 0 else shelves[6]
    unit = rate[5] if polynomial(rate, x) < 0 else rate[6]
    return heat + count * unit


def bracket(n, expr, coverage):
    if not n:
        return 0
    _, _, (_, shelves, rate) = expr
    change = -rate[4]
    cuts = {0, 1, n, change}
    # The concave load test rises to the middle and then falls.
    peak = n // 2
    if polynomial(shelves, peak) >= 0:
        lo, hi = -1, peak
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if polynomial(shelves, mid) < 0:
                lo = mid
            else:
                hi = mid
        first = hi
        lo, hi = peak, n
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if polynomial(shelves, mid) >= 0:
                lo = mid
            else:
                hi = mid
        stop = hi
        assert polynomial(shelves, first) >= 0 and polynomial(shelves, stop - 1) >= 0
        assert first == 0 or polynomial(shelves, first - 1) < 0
        assert stop == n or polynomial(shelves, stop) < 0
        cuts.update((first, stop))
        if polynomial(shelves, first) == 0:
            coverage.add("tie")
        if change < first:
            coverage.add("before")
        elif change > stop:
            coverage.add("after")
        elif change == first or change == stop:
            coverage.add("edge")
        else:
            coverage.add("inside")
    else:
        coverage.add("empty")

    # All three predicates have a fixed answer on each resulting interval.
    ordered = sorted(cuts)
    total = 0
    for start, end in zip(ordered, ordered[1:]):
        value = cost(expr, start)
        assert value == cost(expr, end - 1) == cost(expr, (start + end - 1) // 2)
        total += (end - start) * value
    return total


def main(workload):
    short = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 16, 17, 24, 32, 33, 67, 123)
    long = (10**12 + 1, 10**15 - 15, 10**15 - 1, 10**15)
    seeds = (*range(40), -485, 10**25)
    coverage = set()
    for seed in seeds:
        for n in short + long:
            size, expr = workload.generate(seed, n)
            assert size == n
            actual = solve(size, expr)
            assert type(actual) is int
            reference = bracket(size, expr, coverage)
            assert actual == reference, (seed, n, actual, reference)
            if n in short:
                assert actual == workload.direct(size, expr), (seed, n)
    assert coverage == {"tie", "before", "after", "inside", "edge", "empty"}
    print(f"Passed {len(seeds)*len(short)} short and {len(seeds)*len(long)} long checks.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path")
    spec = importlib.util.spec_from_file_location("kiln_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    main(workload)
