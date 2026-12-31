"""Compare small payrolls directly and large ones by monotone subdivision."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def by_subdivision(n, expr):
    if n == 0:
        return 0
    _, wages, bonus = expr
    opening = wages[1][1]
    initial_load = opening + bonus[3]
    initial = opening * initial_load
    stretch = initial - bonus[4]
    target = initial - bonus[6][4]

    def cartons(x):
        return (opening + x) * (initial_load - x)

    # Find the first maximum by comparing neighboring shifts.
    lo, hi = 0, n - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if cartons(mid) < cartons(mid + 1):
            lo = mid + 1
        else:
            hi = mid
    peak = lo

    def shift(x):
        volume = cartons(x)
        pay = (opening + x) * wages[2]
        if volume >= stretch:
            premium = bonus[5]
            return 2, pay + premium[1] + (opening + x) * premium[2][2]
        if volume > target:
            return 1, pay + bonus[6][5]
        return 0, pay

    def subtotal(first, last):
        if first > last:
            return 0
        tier_a, pay_a = shift(first)
        tier_b, pay_b = shift(last)
        if tier_a == tier_b:
            # On one slope all intervening shifts have this same tier.
            return (pay_a + pay_b) * (last - first + 1) // 2
        mid = (first + last) // 2
        return subtotal(first, mid) + subtotal(mid + 1, last)

    return subtotal(0, peak) + subtotal(peak + 1, n - 1)


def main():
    spec = importlib.util.spec_from_file_location("packing_run", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    seeds = (-7, 0, 19, 2**65 + 9)
    equalities = set()
    trends = set()
    small = large = 0
    for n in (*range(91), 137, 259, 511):
        # A zero or negative trend is possible only on very short runs.
        for base in (range(64) if 2 <= n <= 5 else seeds):
            seed = base + 101 * n
            size, expr = workload.generate(seed, n)
            assert size == n
            want = workload.direct(n, expr)
            actual = solve(n, expr)
            assert type(actual) is int and actual == want, (seed, n, actual, want)
            assert by_subdivision(n, expr) == want, (seed, n)
            stretch = expr[2]
            if n > 1:
                trends.add((stretch[3] > 0) - (stretch[3] < 0))
            for rule in (stretch, stretch[6]):
                if any(x * (rule[3] - x) + rule[4] == 0 for x in range(n)):
                    equalities.add(rule[1])
            small += 1
    assert equalities == {">", ">="}, equalities
    assert trends == {-1, 0, 1}, trends
    for seed in seeds:
        for n in (10**6, 10**9 + 7, 2**47 - 1, 10**15 - 1, 10**15):
            size, expr = workload.generate(seed, n)
            assert size == n
            actual = solve(n, expr)
            want = by_subdivision(n, expr)
            assert type(actual) is int and actual == want, (seed, n, actual, want)
            large += 1
    print(f"Verified {small} direct comparisons and {large} large payrolls")


if __name__ == "__main__":
    main()
