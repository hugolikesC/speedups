"""Compare the clip specialist with tiny loops and two exact large checks."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("clip_workload", path)
    assert spec is not None and spec.loader is not None
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    return workload


def check_small(workload):
    rng = Random(608235)
    # The seed cycles through four rates, four grids, three sample widths
    # independently for each track, and two room channel counts.
    profiles = 4 * 4 * 3 * 3 * 2
    for profile in range(profiles):
        seed = profile + profiles * rng.randrange(-10**9, 10**9)
        for n in (0, 1, rng.randrange(2, 17)):
            bounds, expr = workload.generate(seed, n)
            want = workload.direct(bounds, expr)
            got = solve(bounds, expr)
            assert type(got) is int and got == want, (seed, n, got, want)


def counted_intervals(n):
    # For one track, mark a duration i and a missing interval j with
    # 1 <= i < j <= k. The other duration is one of those two endpoints
    # or a third distinct point. Sum the counts over k by adding a last
    # point k+1 to each ordered set.
    return 2 * comb(n + 1, 3) + 3 * comb(n + 1, 4)


def from_direct_samples(workload, seed, n, bounds, expr):
    # Increasing the reference size adds a square of choices with linear
    # padding, hence a cubic increment and a total of degree at most four.
    samples = []
    for size in range(6):
        tiny, formula = workload.generate(seed, size)
        assert tiny[1:] == bounds[1:] and formula == expr
        samples.append(workload.direct(tiny, formula))
    value = 0
    weight = 1
    for order in range(5):
        value += weight * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
        weight = weight * (n - order) // (order + 1)
    assert samples == [0]
    return value


def check_large(workload):
    for seed, n in ((287, 10**12), (5, 10**12 - 17), (-417, 10**11 + 93)):
        bounds, expr = workload.generate(seed, n)
        by_count = counted_intervals(n) * (expr[1][1] + expr[2][1])
        by_samples = from_direct_samples(workload, seed, n, bounds, expr)
        got = solve(bounds, expr)
        assert type(got) is int and got == by_count == by_samples, (
            seed, n, got, by_count, by_samples
        )


if __name__ == "__main__":
    application = load_workload(sys.argv[1])
    check_small(application)
    check_large(application)
