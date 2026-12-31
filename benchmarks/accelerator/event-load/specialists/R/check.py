"""Check daily staffing totals against a global endpoint ordering."""

import importlib.util
import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def reference(horizon, events):
    actions = [(horizon, 0)]
    for start, stop, crew in events:
        actions.append((start, crew))
        actions.append((stop, -crew))
    actions.sort()
    totals = {}
    previous = level = 0
    for time, change in actions:
        if time > previous:
            totals[level] = totals.get(level, 0) + time - previous
        level += change
        previous = time
    assert level == 0
    return tuple(sorted(totals.items()))


def verify(horizon, events):
    answer = solve(horizon, events)
    assert type(answer) is tuple
    for row in answer:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int and row[1] > 0
    assert sum(width for _, width in answer) == horizon
    assert sum(level * width for level, width in answer) == sum(
        (b - a) * w for a, b, w in events
    )
    assert answer == reference(horizon, events), (horizon, len(events))
    return answer


def run(workload):
    rng = Random(591)
    for seed in range(256):
        n = rng.randrange(50) if seed % 2 else rng.randrange(133, 165)
        horizon = rng.randrange(201)
        args = workload.generate(seed, n, horizon)
        assert verify(*args) == workload.direct(*args)

    for n in (0, 1, 2, 3, 143, 144, 145, 287, 288, 289, 431, 432, 433):
        for h in (0, 1, 7, 1440, 4320):
            args = workload.generate(127, n, h)
            assert verify(*args) == workload.direct(*args)

    cancelled = False
    for seed, n, horizon in (
        (13, 144, 10**15),
        (20, 145, 10**15 - 1),
        (37, 286, 2**48 + 7),
        (58, 433, 10**13 + 17),
        (90, 1234, 10**15),
    ):
        h, events = workload.generate(seed, n, horizon)
        result = verify(h, events)
        cancelled |= any(w < 0 and (a, b, -w) in events for a, b, w in events)
        # Reversing several rosters forces the chronological fallback.
        assert verify(h, events[::-1]) == result
    assert cancelled

    h = 10**15
    tied = ((1, h - 3, 4), (100, h - 4, 2), (100, h - 4, -2),
            (h - 3, h, 1), (h - 3, h - 3, -3))
    assert verify(h, tied) == ((0, 1), (1, 3), (4, h - 4))
    assert verify(8, ((1, 5, 3), (4, 7, -4))) == ((-4, 2), (-1, 1), (0, 2), (3, 3))
    verify(h, ((0, h, 4),) * 144 + ((1, h, -2),))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the workload.py file as the only argument.")
    spec = importlib.util.spec_from_file_location("ferry_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    run(workload)
    print("Ferry staffing checks passed.")
