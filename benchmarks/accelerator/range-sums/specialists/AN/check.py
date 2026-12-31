"""Small direct comparisons and two independent large-size calculations."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("gallery_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_differences(workload, seed, n):
    # The direct sum is quartic at most. Each of the three affine
    # summation limits raises polynomial degree by at most one.
    samples = []
    huge_bounds, fixed = workload.generate(seed, n)
    for size in range(6):
        bounds, expr = workload.generate(seed, size)
        assert bounds[1:] == huge_bounds[1:] and expr == fixed
        samples.append(workload.direct(bounds, expr))
    answer = 0
    for degree in range(5):
        answer += comb(n, degree) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0]
    return answer


def cut(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    a, b = cut(left, point), cut(right, point)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def by_tiers(n, expr):
    # Recover each spacing from consecutive physical lamp positions.
    first = cut(expr, (0, 0, 0))
    down = cut(expr, (1, 0, 0))
    front = cut(expr, (1, 1, 0))
    side = cut(expr, (1, 1, 1))

    # For a fixed tier t, let q=(t+1)(t+2). There are q/2 lamps.
    # Their row indices sum to t*q/3 and lamp indices to t*q/6.
    s1 = n * (n - 1) // 2
    s2 = n * (n - 1) * (2 * n - 1) // 6
    s3 = s1 * s1
    sum_q = s2 + 3 * s1 + 2 * n
    sum_tq = s3 + 3 * s2 + 2 * s1
    return (
        first * (sum_q // 2)
        + (down - first) * (sum_tq // 2)
        + (front - down) * (sum_tq // 3)
        + (side - front) * (sum_tq // 6)
    )


def main():
    workload = load_workload(sys.argv[1])
    rng = Random(420631)
    for _ in range(96):
        for n in (0, 1, rng.randrange(2, 10), rng.randrange(10, 21)):
            seed = rng.randrange(1 << 32)
            bounds, expr = workload.generate(seed, n)
            expected = workload.direct(bounds, expr)
            actual = solve(bounds, expr)
            assert type(actual) is int and actual == expected, (seed, n)

    assert solve(*workload.generate(0, 2)) == 1005
    for seed, n in ((0, 10**12), (3107, 10**15 - 1), (986031, 10**15)):
        bounds, expr = workload.generate(seed, n)
        expected = by_differences(workload, seed, n)
        assert expected == by_tiers(n, expr), (seed, n)
        actual = solve(bounds, expr)
        assert type(actual) is int and actual == expected, (seed, n)


if __name__ == "__main__":
    main()
