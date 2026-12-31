"""Validate small crop sheets directly and large collections in two ways."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("crop_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def differences(direct, bounds, expr):
    # The summand is quadratic. Summing over two affine ranges gives a
    # polynomial in n of degree at most four, with the same fixed expr.
    n = bounds[0][0]
    samples = [direct(((m,), bounds[1]), expr) for m in range(7)]
    total = 0
    for k in range(5):
        total += comb(n, k) * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0, 0]
    return total


def geometry(n, pixel_bytes, gutter):
    # Work with odd side lengths h, whose outer radius is (h-1)/2.
    sides = n**2
    squares = n * (4*n**2 - 1) // 3
    cubes = n**2 * (2*n**2 - 1)
    # The larger square and the gutter occur once per smaller crop.
    left_area = (cubes - squares) // 2
    gutter_area = gutter * ((squares - sides) // 2)
    # The right rectangle has area h_i*h_j once for each unordered pair.
    right_area = (sides**2 - squares) // 2
    return pixel_bytes * (left_area + right_area + gutter_area)


def main():
    workload = load_workload(sys.argv[1])
    rng = Random(42817)
    profiles = {}
    small = huge = 0
    for _ in range(320):
        seed = rng.randint(-1000000, 1000000)
        n = rng.randrange(49)
        bounds, expr = workload.generate(seed, n)
        profile = (expr[1], expr[2][2][2])
        profiles.setdefault(profile, seed)
        actual = solve(bounds, expr)
        assert type(actual) is int
        assert actual == workload.direct(bounds, expr) == geometry(n, *profile)
        small += 1

    assert set(profiles) == {(b, g) for b in (3, 4, 6, 8) for g in (1, 2, 4, 8)}
    for profile, seed in profiles.items():
        for n in (0, 1, 2):
            job = workload.generate(seed, n)
            result = solve(*job)
            assert type(result) is int and result == workload.direct(*job)
            small += 1
        for n in (10**12 - 1, 10**12):
            bounds, expr = workload.generate(seed, n)
            assert bounds == ((n,), (0, 1))
            result = solve(bounds, expr)
            assert type(result) is int and result == geometry(n, *profile)
            assert result == differences(workload.direct, bounds, expr)
            huge += 1
    print("Verified", small, "direct comparisons and", huge, "large cases by both identities.")


if __name__ == "__main__":
    main()
