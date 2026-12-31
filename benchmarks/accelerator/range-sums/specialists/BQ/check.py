"""Compare with literal grids, sums over split positions and finite differences."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_app(path):
    spec = importlib.util.spec_from_file_location("chapter_application", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def by_split(bounds, expr):
    n = bounds[0][0]
    if n < 2:
        return 0
    # At split p the earlier lengths run from 1 to p and the later
    # lengths from 1 to n-p. Twice each side's sum is quadratic in p.
    a, q = expr[1][1], expr[1][2][1]
    b, g = expr[2][1], expr[2][2][1]
    left = (0, 2 * a + q, q)
    right = (n * (g * n + g + 2 * b), -2 * g * n - g - 2 * b, g)
    # Ordinary sums of powers p**0 through p**4, for 1 <= p < n.
    t = n * (n - 1) // 2
    squares = (n - 1) * n * (2 * n - 1) // 6
    fourth = (n - 1) * n * (2 * n - 1) * (3 * n * n - 3 * n - 1) // 30
    powers = (n - 1, t, squares, t * t, fourth)
    value = sum(c * d * powers[i + j] for i, c in enumerate(left)
                for j, d in enumerate(right))
    assert value % 4 == 0
    return value // 4


def by_differences(app, seed, n, expr):
    # The integrand has degree two and three affine sums raise the
    # degree by at most three. Sample two extra sizes as a check.
    values = []
    for size in range(8):
        bounds, template = app.generate(seed, size)
        assert template == expr
        values.append(app.direct(bounds, template))
    result = 0
    for order in range(6):
        result += values[0] * comb(n, order)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return result


def check(app):
    rng = Random(574832)
    templates = set()
    trials = [(rng.randint(-10**16, 10**16), rng.randint(0, 24)) for _ in range(240)]
    trials.extend((seed, n) for seed in (0, -37, 1, 2**90) for n in range(4))
    for seed, n in trials:
        bounds, expr = app.generate(seed, n)
        templates.add(expr)
        value = solve(bounds, expr)
        assert type(value) is int
        assert value == app.direct(bounds, expr) == by_split(bounds, expr), (seed, n)
    assert len(templates) > 1
    huge = ((0, 10**12), (137, 10**12 - 1),
            (-451, 2**39 + 17), (2**100 + 3, 887_661_002_579))
    for seed, n in huge:
        bounds, expr = app.generate(seed, n)
        value = solve(bounds, expr)
        assert type(value) is int
        assert value == by_split(bounds, expr) == by_differences(app, seed, n, expr)
    print("Direct comparisons", len(trials))
    print("Large cases checked both ways", len(huge))


if __name__ == "__main__":
    check(load_app(sys.argv[1]))
