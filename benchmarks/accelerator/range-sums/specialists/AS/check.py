"""Check the specialist with small draws and two large-size references."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("inlay_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ring_sums(bounds, expr):
    # Keep the original coordinates. On ring r the area at slot j is
    # w*(h+dy*r) + (dx*(h+dy*r)-w*dy)*j - dx*dy*j*j.
    (n,), (first, growth) = bounds
    assert first == growth == 1
    width, height = expr[2][1:]
    w, dx = width[1], width[2][1]
    h, dy = height[1], height[2][1]

    # Sums of r, r squared and r cubed over all n rings.
    a = n * (n - 1) // 2
    b = n * (n - 1) * (2 * n - 1) // 6
    c = a * a
    # Slot weights for one ring are r+1, r*(r+1)/2 and r*(r+1)*(2*r+1)/6.
    constant = w * (h * (n + a) + dy * (a + b))
    linear = ((dx * h - w * dy) * (a + b) + dx * dy * (b + c)) // 2
    quadratic = dx * dy * (a + 3 * b + 2 * c) // 6
    return expr[1] * (constant + linear - quadratic)


def extrapolate(workload, seed, bounds, expr):
    # Direct drawing at sizes 0 through 4 determines a quartic. Sizes 5
    # and 6 check that both fifth differences vanish for this style.
    values = []
    for size in range(7):
        small, style = workload.generate(seed, size)
        assert style == expr and small == ((size,), bounds[1])
        values.append(workload.direct(small, style))
    total = 0
    for order in range(5):
        total += values[0] * comb(bounds[0][0], order)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return total


def check_styles(workload):
    # Cover all 672 parameter combinations. Test both short paths and
    # five distinct sizes on the degree-four branch for each style.
    ring, slot = ("var", 0), ("var", 1)
    options = (range(2, 9), range(3, 11), range(1, 5), range(1, 4))
    for w, h, dx, dy in product(*options):
        width = ("+", w, ("*", dx, slot))
        height = ("+", h, ("*", dy, ("-", ring, slot)))
        expr = ("*", 4, ("*", width, height))
        for n in range(7):
            bounds = ((n,), (1, 1))
            got = solve(bounds, expr)
            assert type(got) is int and got == workload.direct(bounds, expr), (n, expr)


def main():
    workload = load_workload(sys.argv[1])
    check_styles(workload)
    rng = Random(420031)
    sizes = [0, 1] * 16 + [rng.randint(2, 32) for _ in range(256)]
    for n in sizes:
        seed = rng.randrange(1 << 48)
        bounds, expr = workload.generate(seed, n)
        expected = workload.direct(bounds, expr)
        got = solve(bounds, expr)
        assert type(got) is int
        assert got == expected == ring_sums(bounds, expr), (seed, n, got, expected)

    for seed, n in ((0, 10**15), (137, 10**12 + 39), (2026, 10**15 - 1)):
        bounds, expr = workload.generate(seed, n)
        expected = extrapolate(workload, seed, bounds, expr)
        assert expected == ring_sums(bounds, expr)
        got = solve(bounds, expr)
        assert type(got) is int and got == expected, (seed, n, got, expected)


if __name__ == "__main__":
    main()
