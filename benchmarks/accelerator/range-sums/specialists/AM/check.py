"""Compare with literal schedules, finite differences and pair reversal."""

import importlib.util
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("postcard_workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    return workload


def tiny(workload, seed, n):
    assert 0 <= n <= 32
    bounds, expr = workload.generate(seed, n)
    assert bounds == ((n,), (0, 1))
    expected = workload.direct(bounds, expr)
    answer = solve(bounds, expr)
    assert type(answer) is int and answer == expected, (seed, n, answer, expected)


def differences(workload, seed, n, expr):
    # Adding one run increases the total by a linear card count times
    # a quadratic waiting time. The fifth difference must vanish.
    values = []
    for size in range(7):
        bounds, small_expr = workload.generate(seed, size)
        assert bounds == ((size,), (0, 1)) and small_expr == expr
        values.append(workload.direct(bounds, small_expr))
    total = 0
    for degree in range(5):
        total += comb(n, degree) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return total


def reverse_pairs(n, expr):
    # Start with the entire rectangle, remove its diagonal, then distinguish
    # the two triangles by subtracting the contribution of a reversed pair.
    _, (_, a, (_, b, _)), (_, c, (_, d, _)) = expr
    indices = comb(n, 2)
    squares = n * (n - 1) * (2*n - 1) // 6
    rectangle = (n*a + b*indices) * (n*c + d*indices)
    diagonal = n*a*c + (a*d + b*c)*indices + b*d*squares
    # Every pair i > j has difference (bc-ad)(i-j). Counting all gaps
    # gives one triple j <= k < i for each unit of separation.
    imbalance = (b*c - a*d) * comb(n + 1, 3)
    twice = rectangle - diagonal + imbalance
    result = twice // 2
    assert result * 2 == twice
    return result


def main():
    workload = load_workload(sys.argv[1])
    rng = Random(385019)
    for _ in range(256):
        tiny(workload, rng.randrange(10**9), rng.randrange(33))
    for _ in range(12):
        seed = rng.randrange(10**9)
        tiny(workload, seed, 0)
        tiny(workload, seed, 1)

    for seed, size in ((0, 10**12), (17, 10**12 - 1), (93, 10**12 - 121),
                       (1357, 10**12 - 300003)):
        bounds, expr = workload.generate(seed, size)
        assert bounds == ((size,), (0, 1))
        from_samples = differences(workload, seed, size, expr)
        from_pairs = reverse_pairs(size, expr)
        actual = solve(bounds, expr)
        assert type(actual) is int and actual == from_samples == from_pairs
    print("Verified 280 small schedules and four huge schedules by two identities")


if __name__ == "__main__":
    main()
