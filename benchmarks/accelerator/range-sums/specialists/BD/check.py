"""Compare with direct replay, finite differences and counts by clip length."""

import importlib.util
from math import comb
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def compare_small(app, seed, n):
    bounds, expr = app.generate(seed, n)
    got = solve(bounds, expr)
    assert type(got) is int and got == app.direct(bounds, expr), (seed, n)


def compare_huge(app, seed, n):
    bounds, expr = app.generate(seed, n)
    actual = solve(bounds, expr)
    assert type(actual) is int

    # One more end mark adds a sum of squares, a cubic in the old size.
    # Five literal samples therefore determine the quartic total.
    samples = []
    for size in range(8):
        shape, rule = app.generate(seed, size)
        assert shape == ((size,), (0, 1)) and rule == expr
        samples.append(app.direct(shape, rule))
    differences = samples
    prediction = 0
    for order in range(5):
        prediction += differences[0] * comb(n, order)
        differences = [b - a for a, b in zip(differences, differences[1:])]
    assert differences == [0, 0, 0]
    assert actual == prediction, (seed, n)

    # A gap of k intervals has k ordered equal pairs of intervals and
    # twice C(k, 2) ordered unequal pairs. Sum over n-k clips of each gap
    # by applying the hockey-stick identity twice.
    interval_pairs = comb(n + 1, 3) + 2 * comb(n + 1, 4)
    assert actual == interval_pairs * expr[2][1]**2, (seed, n)


def main():
    spec = importlib.util.spec_from_file_location("archive", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    rng = Random(448231)
    for _ in range(240):
        compare_small(app, rng.randrange(-10**18, 10**18), rng.randrange(32))
    for seed in range(-50, 50):
        for n in (0, 1, 2):
            compare_small(app, seed, n)
    for seed, n in ((0, 10**12), (-49, 10**12 - 1),
                    (49, 987654321013), (-2**60, 2**39 + 23)):
        compare_huge(app, seed, n)
    print("Verified 540 small cases and four huge cases with two independent checks")


if __name__ == "__main__":
    main()
