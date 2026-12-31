"""Compare literal playback, finite differences and concatenated queues."""

import importlib.util
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def by_differences(direct, bounds, expr):
    # The next endpoint adds a quadratic number of milliseconds, so
    # the accumulated duration is cubic in the number of blocks.
    n = bounds[0][0]
    values = [direct(((size,), bounds[1]), expr) for size in range(6)]
    result = 0
    for degree in range(4):
        result += values[0] * comb(n, degree)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return result


def by_concatenation(n, spacing, lead):
    # Prefixes and suffixes have equal total sound duration, without leads.
    size = sound = queue = 0
    for bit in bin(n)[2:]:
        # Double the recording. Each old suffix pairs with each old prefix.
        crossing = 2 * size * sound + size * size * lead
        queue = 2 * queue + crossing
        sound = 2 * sound + size * size * spacing
        size *= 2
        if bit == "1":
            # A single appended block adds exactly the new suffixes.
            size += 1
            sound += size * spacing
            queue += sound + size * lead
    assert size == n
    return queue


def check(workload):
    rng = Random(4217)
    small = [(rng.randrange(10**9), rng.randrange(33)) for _ in range(256)]
    small.extend((seed, n) for seed in range(30) for n in (0, 1, 2))
    for seed, n in small:
        bounds, expr = workload.generate(seed, n)
        answer = solve(bounds, expr)
        assert type(answer) is int
        assert answer == workload.direct(bounds, expr), (seed, n)
        assert answer == by_concatenation(n, expr[1][2], expr[2]), (seed, n)

    presets = set()
    for seed in range(30):
        for n in (10**12 + 1, 10**15 - 1, 10**15):
            bounds, expr = workload.generate(seed, n)
            presets.add((expr[1][2], expr[2]))
            answer = solve(bounds, expr)
            assert type(answer) is int
            assert answer == by_differences(workload.direct, bounds, expr), (seed, n)
            assert answer == by_concatenation(n, expr[1][2], expr[2]), (seed, n)
    assert len(presets) == 30


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("cue_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
