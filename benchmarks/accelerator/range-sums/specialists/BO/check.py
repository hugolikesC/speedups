"""Check literal tray loops and two independent large-size identities."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(filename):
    spec = importlib.util.spec_from_file_location("tray_workload", filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def interpolate(workload, seed, n, expr):
    # The summand has total degree three. Each of the three ordinary sums
    # raises the degree by at most one. Evaluate the degree-six Lagrange
    # interpolant from literal sums for catalogue sizes 0 through 6.
    assert n > 6
    total = 0
    for size in range(7):
        bounds, small = workload.generate(seed, size)
        assert small == expr
        weight = (-1)**(6 - size) * comb(n, size) * comb(n - size - 1, 6 - size)
        total += weight * workload.direct(bounds, small)
    return total


def volume(tree, point):
    if type(tree) is int:
        return tree
    if tree[0] == "var":
        return point[tree[1]]
    op, left, right = tree
    a, b = volume(left, point), volume(right, point)
    if op == "+":
        return a + b
    assert op == "*"
    return a * b


def by_marked_sizes(n, expr):
    # Reflection in 0..k-1 pairs each choice with one whose two indices
    # complete the sum 2(k-1). Thus the sample pair (k-1, 0) has exactly
    # the mean volume. Its dependence on k is cubic.
    values = [volume(expr, (k, k - 1, 0)) for k in range(2, 6)]
    total = 0
    for j in range(4):
        # In the Newton basis C(k-2,j), mark j further smaller sizes
        # besides the two chosen trays. From j+3 distinct sizes the
        # largest is fixed and any two of the other j+2 are trays.
        total += values[0] * comb(j + 2, 2) * comb(n, j + 3)
        values = [b - a for a, b in zip(values, values[1:])]
    return total


def main():
    workload = load_workload(sys.argv[1])
    rng = Random(84271)
    for n in range(16):
        for _ in range(16):
            seed = rng.randrange(-16384, 16384)
            bounds, expr = workload.generate(seed, n)
            assert bounds == ((n,), (0, 1), (0, 0, 1))
            expected = workload.direct(bounds, expr)
            actual = solve(bounds, expr)
            assert type(actual) is int and actual == expected, (seed, n, actual, expected)
            assert by_marked_sizes(n, expr) == expected
            if n > 6:
                assert interpolate(workload, seed, n, expr) == expected

    for seed, n in ((0, 10**15), (16383, 10**15 - 1),
                    (-1957, 10**12 + 31), (6354, 10**14 + 13)):
        bounds, expr = workload.generate(seed, n)
        interpolated = interpolate(workload, seed, n, expr)
        counted = by_marked_sizes(n, expr)
        assert interpolated == counted, (seed, n, interpolated, counted)
        actual = solve(bounds, expr)
        assert type(actual) is int and actual == counted, (seed, n, actual, counted)


if __name__ == "__main__":
    main()
