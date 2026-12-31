"""Check the strip formula by direct loops, finite differences and gap counts."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("strip_application", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def evaluate(node, later, earlier):
    if type(node) is int:
        return node
    if node[0] == "var":
        return (later, earlier)[node[1]]
    op, first, second = node
    x = evaluate(first, later, earlier)
    y = evaluate(second, later, earlier)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def by_gap(n, expr):
    # Recover the curvature from two consecutive unit gaps without
    # relying on the specialist's location of either literal.
    assert expr[0] == "*" and expr[1] == expr[2]
    first = evaluate(expr[1], 1, 0)
    second = evaluate(expr[1], 2, 1)
    bend = (second - first) // 2
    mid = first + (n - 2) * bend

    # For gap g there are m = n-g choices of the earlier mark j.
    # The miss is g times (mid + bend * (2*j - m + 1)).
    # The deviations sum to zero and their squares sum to 2*C(m+1,3).
    # Expand g squared as C(g,1) + 2*C(g,2) and sum by binomial convolution.
    uniform = comb(n + 1, 3) + 2 * comb(n + 1, 4)
    variation = 2 * (comb(n + 2, 5) + 2 * comb(n + 2, 6))
    return uniform * mid * mid + variation * bend * bend


def interpolate(samples, n):
    # The squared gap has degree four. Summing over each of the two
    # positions raises the degree by at most one, so seven values suffice.
    total = 0
    for order in range(len(samples)):
        total += comb(n, order) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    return total


def check_direct(app, seed, n):
    bounds, expr = app.generate(seed, n)
    assert bounds == ((n,), (0, 1))
    expected = app.direct(bounds, expr)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (seed, n, actual, expected)
    assert by_gap(n, expr) == expected, (seed, n)
    return expected


def check_large(app, seed, n):
    bounds, expr = app.generate(seed, n)
    assert bounds == ((n,), (0, 1))
    samples = []
    for size in range(9):
        small_bounds, small_expr = app.generate(seed, size)
        assert small_expr == expr and small_bounds == ((size,), (0, 1))
        samples.append(app.direct(small_bounds, small_expr))
    for size in (7, 8):
        assert interpolate(samples[:7], size) == samples[size], (seed, size)
    expected = interpolate(samples[:7], n)
    assert expected == by_gap(n, expr), (seed, n)
    actual = solve(bounds, expr)
    assert type(actual) is int and actual == expected, (seed, n, actual, expected)


def main():
    app = load_workload(sys.argv[1])
    rng = Random(349284)
    for index in range(256):
        seed = rng.getrandbits(32)
        check_direct(app, seed, rng.randrange(2, 40))
        if index < 32:
            for n in (0, 1):
                assert check_direct(app, seed, n) == 0

    large = (
        (0, 10**15),
        (1, 10**15 - 1),
        (2, 10**12 + 7),
        (7301, 10**14 + 42),
        (123456789, 10**15 - 317),
    )
    for seed, n in large:
        check_large(app, seed, n)
    print("Verified 320 small cases and five large cases by two independent methods")


if __name__ == "__main__":
    main()
