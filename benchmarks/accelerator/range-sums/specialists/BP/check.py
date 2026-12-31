"""Compare direct pixel visits, polynomial interpolation and pivot geometry."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("sprite_workload", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def interpolate(workload, bounds, expr):
    # With the pivot fixed, a quadratic per pixel gives a cubic per row
    # and at most a quartic in height. Two extra samples check the degree.
    height = bounds[0][0]
    values = [workload.direct(((k,), bounds[1]), expr) for k in range(7)]
    result = 0
    for degree in range(5):
        result += comb(height, degree) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return result


def from_radius(bounds, expr):
    # The squared chord of a quarter turn is twice the squared radius.
    # Double all coordinates to keep the pixel centres integral.
    n = bounds[0][0]
    a, b = expr[1][1][1], expr[2][1][1]
    twice_px, twice_py = a + 1 - b, a + 1 + b
    s1 = n * (n - 1) // 2
    s2 = n * (n - 1) * (2 * n - 1) // 6
    s3 = s1 * s1

    def axis(twice_pivot):
        # Sum squared distances on this axis, then weight each by its index.
        c = 1 - twice_pivot
        plain = 4 * s2 + 4 * c * s1 + c * c * n
        weighted = 4 * s3 + 4 * c * s2 + c * c * s1
        return plain, weighted

    x, ix = axis(twice_px)
    y, iy = axis(twice_py)
    # Column i has n-i pixels. Row i has i+1 pixels.
    twice_score = n * x - ix + y + iy
    result = twice_score // 2
    assert 2 * result == twice_score
    return result


def main(path):
    workload = load_workload(path)
    rng = Random(82643)
    small = [(seed, n) for seed in (None, -7, 0, 1, 97) for n in (0, 1)]
    small.extend((rng.randrange(-10**8, 10**8), rng.randrange(33)) for _ in range(256))
    for seed, n in small:
        bounds, expr = workload.generate(seed, n)
        answer = solve(bounds, expr)
        expected = workload.direct(bounds, expr)
        assert type(answer) is int and answer == expected, (seed, n, answer, expected)
        assert from_radius(bounds, expr) == expected

    for seed, n in (
        (None, 10**15),
        (-901, 10**15 - 1),
        (28, 10**13 + 41),
        (7003, 10**12),
    ):
        bounds, expr = workload.generate(seed, n)
        answer = solve(bounds, expr)
        expected = interpolate(workload, bounds, expr)
        assert type(answer) is int and answer == expected, (seed, n, answer, expected)
        assert answer == from_radius(bounds, expr)
        assert answer > 2**63


if __name__ == "__main__":
    main(sys.argv[1])
