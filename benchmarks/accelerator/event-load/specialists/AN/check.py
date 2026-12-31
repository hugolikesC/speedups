"""Check both sampling resolutions and bounded-disorder cutoffs."""

import importlib.util
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from specialist import solve


def per_tick(horizon, events):
    assert horizon <= 100
    histogram = Counter(sum(w for a, b, w in events if a <= t < b)
                        for t in range(horizon))
    return tuple(sorted(histogram.items()))


def per_span(horizon, events):
    # Recompute coverage independently for each interval between cut points.
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.update((a, b))
    cuts = sorted(cuts)
    counts = Counter()
    for left, right in zip(cuts, cuts[1:]):
        counts[sum(w for a, b, w in events if a <= left and b >= right)] += right - left
    return tuple(sorted(counts.items()))


def global_reference(horizon, events):
    # One global list of individual transitions, kept even for equal times.
    points = [(a, w) for a, b, w in events]
    points.extend((b, -w) for a, b, w in events)
    counts = Counter()
    total = prev = 0
    for t, delta in sorted(points):
        if t > prev:
            counts[total] += t - prev
        prev = t
        total += delta
    assert total == 0
    if prev < horizon:
        counts[0] += horizon - prev
    return tuple(sorted(counts.items()))


def validate(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple and result == expected, (horizon, len(events))
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(value) is int for value in pair) and pair[1] > 0
    assert sum(duration for _, duration in result) == horizon
    assert sum(v*d for v, d in result) == sum(w*(b-a) for a, b, w in events)


def check(workload):
    trials = 0
    for seed in (0, 7, 31, 492, -13):
        for n in (0, 1, 2, 5, 11, 19, 35, 73):
            for horizon in (0, 1, 2, 9, 32, 99):
                args = workload.generate(seed, n, horizon)
                expected = per_tick(*args)
                assert workload.direct(*args) == expected
                validate(*args, expected)
                trials += 1

    for seed, n, h in ((3, 11, 10**15), (71, 89, 10**15 - 99),
                       (9, 73, 2**48), (25, 168, 10**14 + 1)):
        args = workload.generate(seed, n, h)
        validate(*args, per_span(*args))

    for n, h in ((4096, 4096), (4097, 4097), (8197, 10**15)):
        _, events = workload.generate(286, n, h)
        # Check the stop against every subsequent start beyond the bound.
        earliest = h
        for i in range(n - 169, -1, -1):
            earliest = min(earliest, events[i + 168][0])
            assert events[i][1] <= earliest
        expected = global_reference(h, events)
        validate(h, events, expected)
        validate(h, tuple(reversed(events)), expected)

    hand = ((2, 8, 7), (5, 8, -7), (8, 11, -7), (11, 14, 4), (10, 10, 13))
    validate(21, hand, ((-7, 3), (0, 12), (4, 3), (7, 3)))
    h = 10**15
    validate(h, ((1, h-1, 11), (1, h-1, -11), (5, 6, 5), (h, h, -9)),
             ((0, h-1), (5, 1)))
    # The cutoff is exactly tick four. A transfer in the next block
    # starts at that same tick and must not create a transient level.
    tied = ((0, 0, 3),) * (4096 - 168) + ((1, 4, 5),) + ((3, 4, 2),) * 167 + ((4, 11, 5),)
    validate(h, tied, ((0, h-10), (5, 9), (339, 1)))
    # An arbitrarily displaced late record exercises the global fallback.
    out_of_order = ((100, 110, 4),) * 4096 + ((0, 25, -7),)
    validate(h, out_of_order, ((-7, 25), (0, h-35), (16384, 10)))
    print(trials, "tiny trials passed along with sparse, block and cancellation cases")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the designated workload.py as the only argument")
    spec = importlib.util.spec_from_file_location("assigned_workflow", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
