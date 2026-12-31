"""Verify the specialist using the supplied generator and independent sums."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("assigned_battery_workload", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python workload module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def per_tick(horizon, events):
    # Sum active records independently at each small tick.
    assert horizon <= 720
    counts = {}
    for tick in range(horizon):
        watts = sum(w for a, b, w in events if a <= tick < b)
        counts[watts] = counts.get(watts, 0) + 1
    return tuple(sorted(counts.items()))


def by_coverage(horizon, events):
    # Recompute each band from all events, without endpoint deltas or fusion.
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.update((a, b))
    edges = sorted(cuts)
    totals = {}
    for left, right in zip(edges, edges[1:]):
        watts = sum(w for a, b, w in events if a <= left and b >= right)
        totals[watts] = totals.get(watts, 0) + (right - left)
    return tuple(sorted(totals.items()))


def verify(horizon, events, expected):
    result = solve(horizon, events)
    assert type(result) is tuple
    prev = None
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        watts, ticks = pair
        assert type(watts) is int and type(ticks) is int
        assert ticks > 0 and (prev is None or watts > prev)
        prev = watts
    assert sum(d for _, d in result) == horizon
    assert sum(w * d for w, d in result) == sum((b - a) * w for a, b, w in events)
    assert result == expected, (horizon, events[:6], result[:6], expected[:6])


def hand_examples():
    # A wireless link docks immediately. A second issue overlaps the fast
    # phase for thirty minutes and exactly cancels the entire slow phase.
    events = ((0, 150, 12), (150, 210, -24), (210, 240, -12), (180, 290, 12))
    expected = ((-24, 30), (-12, 30), (0, 460), (12, 200))
    verify(720, events, expected)
    verify(720, tuple(reversed(events)), expected)
    # The event budget ends at the switch, before the slow phase.
    verify(720, events[:2], ((-24, 60), (0, 510), (12, 150)))
    # Two late issues run right through closing time.
    verify(720, ((550, 720, 12), (565, 720, 12)), ((0, 550), (12, 15), (24, 155)))
    # An overnight charger overlaps the new issue at the start.
    verify(720, ((0, 60, -24), (60, 90, -12), (0, 150, 12)),
           ((-12, 60), (0, 600), (12, 60)))


def main(workload):
    hand_examples()
    trials = 0
    for seed in (0, 1, 2, 13, 93, 104729):
        for n in (0, 1, 2, 3, 4, 7, 13, 32, 48):
            for h in (0, 1, 2, 3, 6, 23, 24, 39, 40, 47, 48, 191, 192, 193, 720):
                horizon, events = workload.generate(seed, n, h)
                assert horizon == h and len(events) == n
                expected = per_tick(horizon, events)
                assert workload.direct(horizon, events) == expected
                verify(horizon, events, expected)
                trials += 1

    sparse = (
        (41, 2, 10**15),
        (79, 3, 10**15 - 1),
        (211, 31, 10**14 + 37),
        (431, 48, (1 << 49) + 13),
        (1901, 109, (1 << 48) - 1),
        (7481, 287, 10**15),
    )
    for seed, n, h in sparse:
        horizon, events = workload.generate(seed, n, h)
        assert horizon == h and len(events) == n
        verify(horizon, events, by_coverage(horizon, events))
    print("Passed", trials, "small jobs,", len(sparse), "large-horizon jobs and five hand cases")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the designated workload module as the only argument")
    main(load_workload(sys.argv[1]))
