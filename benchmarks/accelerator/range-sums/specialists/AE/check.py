"""Check the closed form by enumeration, interpolation and grouping by span."""

import importlib.util
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("timelapse_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def extrapolate(totals, n):
    # Three nested sums raise the degree of a quadratic to at most five.
    result = 0
    for k in range(6):
        result += totals[0] * comb(n, k)
        totals = [b - a for a, b in zip(totals, totals[1:])]
    return result


def by_span(n, expr):
    if n == 0:
        return 0
    # For a span s there are n-s placements and s-1 cuts. Across its cuts
    # the sum of the two lengths is s*(s-1), and of products is (s**3-s)/6.
    header = expr[1]
    stamps, grid = expr[2][1:]
    frames = grid[2][1][1]
    assert frames == grid[2][2][1]
    # Power sums over 1 <= s < n. The s=1 placement contributes zero.
    p0 = n - 1
    p1 = n * (n - 1) // 2
    p2 = (n - 1) * n * (2 * n - 1) // 6
    p3 = p1 * p1
    p4 = (n - 1) * n * (2 * n - 1) * (3 * n * n - 3 * n - 1) // 30
    # Sum (n-s)*s**k for k = 0, 1, 2, 3.
    w0, w1, w2, w3 = n * p0 - p1, n * p1 - p2, n * p2 - p3, n * p3 - p4
    return (header * (w1 - w0)
            + stamps[1] * frames * (w2 - w1)
            + grid[1] * frames**2 * ((w3 - w1) // 6))


def check(workload):
    rng = Random(72193)
    for i in range(256):
        seed = rng.getrandbits(32)
        n = i % 4 if i < 16 else rng.randrange(18)
        bounds, expr = workload.generate(seed, n)
        expected = workload.direct(bounds, expr)
        actual = solve(bounds, expr)
        assert type(actual) is int and actual == expected, (seed, n, actual, expected)
        assert by_span(n, expr) == expected, (seed, n)

    for _ in range(8):
        seed = rng.getrandbits(32)
        samples = [workload.generate(seed, n) for n in range(6)]
        totals = [workload.direct(*case) for case in samples]
        for n in (10**12 - 11, 10**15):
            bounds, expr = workload.generate(seed, n)
            assert all(e == expr for _, e in samples)
            expected = extrapolate(totals, n)
            assert by_span(n, expr) == expected, (seed, n)
            actual = solve(bounds, expr)
            assert type(actual) is int and actual == expected, (seed, n, actual, expected)
    print("Passed 256 small and 16 large cases with two large-case oracles.")


if __name__ == "__main__":
    check(load_workload(sys.argv[1]))
