"""Compare the shortcut with the workload, station counts and differences."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def by_positions(bounds, expr):
    # Leg i occurs in (i+1)(n-i) trips. The station preceding that leg
    # is an intermediate stop on i(n-i) trips. Expand both quadratics
    # and weight the former by the individual leg time.
    n = bounds[0][0]
    initial = expr[1][2][1]
    increment = 2 * expr[1][2][2][1]
    dwell = expr[2][1]
    linear = n * (n - 1) // 2
    squares = n * (n - 1) * (2 * n - 1) // 6
    cubes = linear * linear
    legs = n * n + (n - 1) * linear - squares
    weighted = n * linear + (n - 1) * squares - cubes
    stops = n * linear - squares
    return initial * legs + increment * weighted + dwell * stops


def by_differences(workload, seed, n, expr):
    # The ride polynomial has degree two. Each nested sum increases
    # degree by at most one, so five samples determine the whole sequence.
    values = []
    for size in range(8):
        job = workload.generate(seed, size)
        assert job[1] == expr
        values.append(workload.direct(*job))
    differences = []
    for _ in range(5):
        differences.append(values[0])
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0, 0]
    return sum(delta * comb(n, k) for k, delta in enumerate(differences))


def verify(workload):
    rng = Random(348127)
    for _ in range(240):
        seed = rng.randint(-(1 << 72), 1 << 72)
        for n in (0, 1, rng.randint(2, 32)):
            job = workload.generate(seed, n)
            result = solve(*job)
            assert type(result) is int
            assert result == workload.direct(*job) == by_positions(*job), (seed, n)
    # Cover every combination of the generator's three coefficient fields.
    for seed in range(256):
        job = workload.generate(seed, 5)
        assert solve(*job) == workload.direct(*job)
    for seed, n in ((0, 10**12), (255, 10**12 - 1), (-173, 709312486533)):
        bounds, expr = workload.generate(seed, n)
        result = solve(bounds, expr)
        assert type(result) is int
        assert result == by_positions(bounds, expr) == by_differences(workload, seed, n, expr)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("train_workload", sys.argv[1])
    application = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(application)
    verify(application)
    print("Passed 720 small checks, all 256 profiles and three large dual checks.")
