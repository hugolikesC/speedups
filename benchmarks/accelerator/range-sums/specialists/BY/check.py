"""Compare the specialist with physical cables, differences and block sums."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_model(path):
    spec = importlib.util.spec_from_file_location("cable_model", path)
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    return model


def block_stats(n):
    """Return index sum, pair count and total spacing in panel steps."""
    if n < 2:
        return 0, 0, 0
    h = n // 2
    indices, pairs, steps = block_stats(h)
    # Place two copies side by side. For each of h*h cross pairs the
    # displacement is h+j-i. The j and i contributions cancel in the sum.
    indices = 2 * indices + h * h
    pairs = 2 * pairs + h * h
    steps = 2 * steps + h * h * h
    if 2 * h < n:
        # Append one position to the right of the doubled block.
        end = 2 * h
        steps += end * end - indices
        pairs += end
        indices += end
    return indices, pairs, steps


def block_total(bounds, expr):
    tiers = bounds[0][0]
    panels = bounds[1][0]
    _, vertical, horizontal = expr
    _, ends, drop = vertical
    level_sum = block_stats(tiers)[0]
    _, pairs, steps = block_stats(panels)
    leads = ends * (tiers * drop[1] + level_sum * drop[2][1])
    return pairs * leads + tiers * steps * horizontal[1]


def differences(model, seed, expr):
    # For fixed pitches, summing an affine length over three affine ranges
    # gives a polynomial of degree at most four. Record its Newton coefficients.
    values = []
    for n in range(5):
        shape, formula = model.generate(seed, n)
        assert formula == expr and shape == ((n,), (n, 0), (0, 0, 1))
        values.append(model.direct(shape, formula))
    leading = []
    while values:
        leading.append(values[0])
        values = [b - a for a, b in zip(values, values[1:])]
    return leading


def extrapolate(leading, n):
    return sum(value * comb(n, degree) for degree, value in enumerate(leading))


def check(model):
    # At zero seed the two tiers need one cable each. Their lengths are
    # 2*200 + 450 and 2*300 + 450 millimetres.
    assert solve(*model.generate(0, 2)) == 1900
    rng = Random(4257)
    small = 0
    for _ in range(96):
        seed = rng.randrange(-10**9, 10**9)
        for n in (0, 1, rng.randrange(2, 11), rng.randrange(11, 20)):
            args = model.generate(seed, n)
            expected = model.direct(*args)
            actual = solve(*args)
            assert type(actual) is int and actual == expected, (seed, n)
            assert block_total(*args) == expected, (seed, n)
            small += 1

    huge = 0
    for seed in (0, 1, -17, 529, 987654321):
        expr = model.generate(seed, 0)[1]
        leading = differences(model, seed, expr)
        for n in (5, 8, 13):
            assert extrapolate(leading, n) == model.direct(*model.generate(seed, n))
        for n in (10**12, 10**12 - 1, 2**39 + 27, 10**9 + 7):
            shape, formula = model.generate(seed, n)
            assert formula == expr and shape == ((n,), (n, 0), (0, 0, 1))
            expected = extrapolate(leading, n)
            assert block_total(shape, formula) == expected, (seed, n)
            actual = solve(shape, formula)
            assert type(actual) is int and actual == expected, (seed, n)
            huge += 1
    print("Verified", small, "small cases and", huge, "huge cases")


if __name__ == "__main__":
    check(load_model(sys.argv[1]))
